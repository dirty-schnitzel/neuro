"""2b-2 offline, item `approach`: a live run's approaches through THIS worktree's brain in open loop, with the distance
drawn for each approach as the live run drew it (BEFORE) and as the refitted pool would have drawn it at the same
quantile (AFTER) - where along the walk the first shot would be chosen.

    python tools/brain/b2_approach_replay.py RUN [RUN ...]
-> F:\\dev\\maple-corpus\\work\\utility-plan\\step2b2\\offline\\approach\\replay_<RUN>.txt / .json

THE LOOP: `damage_d6_replay.build()` (JenkinsJob2's profile, the style 'user', the hands' library, Humanizer off,
combat.live False, the lip on; `us.takeoff_lag_s` 0.025) and, tick by tick, the run's tracked us + mobs and its keys;
injected from the record's previous tick (as b2_dying_replay / b2_walksaway_replay): terms.approach / walk / step /
turned. The approaches are b2_approach_case.py's (a run of ticks with terms.approach and its walk key down).
THE DRAWN DISTANCE: BEFORE = the live one (terms.approach[1]); AFTER = the new pool at the same quantile u (u = where the
live distance sits in the OLD pool - the style file at `--old`, git's HEAD by default -, read back through the NEW one,
the style file as it is: Style.approach_R's interpolation both ways). What `take` keeps while an approach is under way
(nothing in open loop) is set as live: `passed` = the shot targets on offer at the approach's first tick, `priced` =
the approach option's touches there.
PER APPROACH, from its second tick to its last + 0.5 s: the first tick at which a choice is due (`decision_due`) and the
choice rule (humanizing off) takes a SHOT - its target, its kind, and the approach target's distance from us there
(its centre, in R = 329.8 px) - and the first tick a shot at the approach's target is on offer at all.
"""
import bisect
import json
import pickle
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import b2_approach_case as case  # noqa: E402
import damage_d6_replay as m  # noqa: E402

V2 = Path("C:/Users/Yoav/dev/neuro/runs/v2")
OUT = case.OUT
R = case.BOT_R


def pools(old_ref="HEAD"):
    root = HERE.parents[1]
    old = json.loads(subprocess.run(["git", "show", f"{old_ref}:styles/user.brain.json"], cwd=root, capture_output=True,
                                    text=True, encoding="utf-8", check=True).stdout)["combat"]["approach_R"]
    new = json.loads((root / "styles" / "user.brain.json").read_text(encoding="utf-8"))["combat"]["approach_R"]
    return np.asarray(old, float), np.asarray(new, float)


def remap(drawn, old, new):
    """The same quantile u in the new pool (Style.approach_R: interp of u x (n - 1) over the sorted pool)."""
    if drawn >= 1.0 - 1e-9 and old[-1] < 1.0:
        u = 1.0
    else:
        u = float(np.interp(drawn, old, np.linspace(0.0, 1.0, len(old))))
    return min(1.0, float(np.interp(u * (len(new) - 1), np.arange(len(new)), new))), u


def one(run, eps, drawn_of, say):
    d = pickle.load(open(V2 / run / "analyst" / "ticks.pkl", "rb"))
    T = d["ticks"]
    b, graph = m.build(lip=True)
    c = b.combat
    keys = sorted(({"t": e["t"], "key": e["key"], "down": e["down"]} for e in d["keys"] if e.get("inj", True)),
                  key=lambda e: e["t"])
    kt = [e["t"] for e in keys]

    def node(x, y):
        best = min(((abs(float(graph.surface_y([int(n)], [x])[0]) - y), int(n)) for n in
                    [kk for kk, ii in graph.index.items() if ii < len(graph.left)]
                    if graph.left[graph.index[int(n)]] <= x <= graph.right[graph.index[int(n)]]), default=(99, 0))
        return best[1] if best[0] < 30 else 0

    win = {}                                    # tick -> the episode under watch
    for e in eps:
        for i in range(e["i0"], len(T)):
            if T[i]["t"] > e["t1"] + 0.5:
                break
            win.setdefault(i, e)
    res = {id(e): {"first_shot": None, "first_offer": None} for e in eps}
    k, last, floor, prev_terms, cur = 0, None, 0, {}, None
    for i, tk in enumerate(T):
        t = tk["t"]
        k1 = bisect.bisect_right(kt, t)
        ks, k = keys[k:k1], k1
        tr = tk["track"]
        terms_now = tk["terms"] or {}
        if not tr or not tr.get("us"):
            prev_terms = terms_now
            continue
        x, y, place, face = tr["us"]
        vx = 0.0 if last is None or t - last[0] > 0.2 else (x - last[1]) / (t - last[0])
        last = (t, x)
        if place == "stand":
            floor = node(x, y) or floor
        us = {"seen": True, "x": x, "y": y, "place": place, "node": floor, "from_node": floor, "facing": face, "vx": vx,
              "hp": [tk["hp"], tk["hp_max"]], "mp": [tk["mp"], tk["mp_max"]], "exp": tk["exp"], "slots": {}}
        ms = [SimpleNamespace(id=q[0], kind=q[1], x=q[2], y=q[3], node=node(q[2], q[3]), state=q[5], seen=q[6], hp=None,
                              confirmed=True) for q in tr["mobs"]]
        ap = prev_terms.get("approach")
        c.approach = None if not ap else (int(ap[0]), drawn_of(run, int(ap[0]), float(ap[1])))
        c.walk = prev_terms.get("walk") or 0
        stp = prev_terms.get("step")
        if stp:
            if c.step is None or c.step["side"] != stp[0]:
                c.step = {"side": int(stp[0]), "x0": x, "px": float(stp[1]), "until": t + 3.0}
                c.stepped = True
        else:
            c.step = None
        if "turned" in prev_terms:
            c.turned = set(int(v) for v in prev_terms["turned"])
        e = win.get(i)
        if e is not None and e is not cur:      # the approach's first tick: what `take` would keep
            cur = e
            c.passed, c.priced = set(), 0
        b.step(t, us, ms, ks, [])
        prev_terms = terms_now
        if e is None:
            continue
        s = b.situation
        opts = c.opts or []
        if i == e["i0"]:
            c.passed = {o.data["target"] for o in opts if o.data.get("do") == "shot"}
            apo = next((o for o in opts if o.data.get("do") == "approach" and o.data.get("target") == e["mob"]), None)
            c.priced = apo.data["touch"] if apo is not None else 0
            continue
        r = res[id(e)]
        if s is None or s.x is None or not opts or r["first_shot"] is not None:
            continue
        kk = next((j for j, q in enumerate(s.mob_id) if int(q) == e["mob"]), None)
        dist = None if kk is None else round(abs(float(s.mob_x[kk]) - s.x) / R, 3)
        if r["first_offer"] is None and any(o.data.get("do") == "shot" and o.data.get("target") == e["mob"] for o in opts):
            r["first_offer"] = dict(t=round(t, 3), dist=dist)
        for o in opts:
            o.V = o.V if o.V is not None else 0.0
        if not c.decision_due(s):
            continue
        top = m.choose(opts, b.style.tau("combat", s.rho), b.style.kappa("combat"), 1.0, m.Humanizer(0.0, 1))
        if top.data.get("do") == "shot":
            r["first_shot"] = dict(t=round(t, 3), dist=dist, target=top.data.get("target"), name=top.name,
                                   live_walk_on=t <= e["t1"])
    return [dict(e, **res[id(e)]) for e in eps]


def main(runs):
    old, new = pools()
    lines = []
    say = lambda z: (lines.append(z), print(z, flush=True))     # noqa: E731
    say(f"pools: OLD n {len(old)} p10/50/90 {case.q3(old)}; NEW n {len(new)} {case.q3(new)}")
    out = {}
    for run in runs:
        rows = case.bot(run)
        d = pickle.load(open(V2 / run / "analyst" / "ticks.pkl", "rb"))
        TT = [x["t"] for x in d["ticks"]]
        eps = []
        for r in rows:
            i0 = bisect.bisect_left(TT, r["t0"] - 1e-6)
            nd, u = remap(r["drawn"], old, new)
            eps.append(dict(r, i0=i0, new_drawn=round(nd, 3), u=round(u, 3)))
        by = {(e["mob"], e["drawn"]): e for e in eps}
        res = {}
        for lab in ("before", "after"):
            def drawn_of(run_, mid, live, lab=lab):
                e = by.get((mid, round(live, 3)))
                if lab == "before" or e is None:
                    return live
                return e["new_drawn"]
            res[lab] = one(run, [dict(e) for e in eps], drawn_of, say)
        say(f"===== {run}: approaches {len(eps)}")
        for a_, b_ in zip(res["before"], res["after"]):
            fs0, fs1 = a_["first_shot"], b_["first_shot"]
            say(f"  {a_['t0']:7.2f}-{a_['t1']:7.2f} mob {a_['mob']:3} start {a_['start_edge_R']:.2f} R | drawn {a_['drawn']:.3f} "
                f"(u {a_['u']:.2f}) -> {a_['new_drawn']:.3f} | live first cast "
                + (f"{a_['dist_R']:.3f}" if 'dist_R' in a_ else "none ")
                + " | replay first shot BEFORE " + ("none" if not fs0 else f"{fs0['t']:.2f} {fs0['name']} @{fs0['target']} d {fs0['dist']}")
                + " AFTER " + ("none" if not fs1 else f"{fs1['t']:.2f} {fs1['name']} @{fs1['target']} d {fs1['dist']}"
                              + ("" if fs1['live_walk_on'] else " (past the live walk)")))
        out[run] = res
        for lab in ("before", "after"):
            at_t = [r["first_shot"]["dist"] for r in res[lab] if r["first_shot"] and r["first_shot"]["target"] == r["mob"]]
            other = sum(1 for r in res[lab] if r["first_shot"] and r["first_shot"]["target"] != r["mob"])
            say(f"  {lab:6}: first shot chosen at the approach's target {case.q(at_t)}; at another mob {other}; none "
                f"{sum(1 for r in res[lab] if not r['first_shot'])}")
    allb = [r["first_shot"]["dist"] for run in out for r in out[run]["before"] if r["first_shot"] and r["first_shot"]["target"] == r["mob"]]
    alla = [r["first_shot"]["dist"] for run in out for r in out[run]["after"] if r["first_shot"] and r["first_shot"]["target"] == r["mob"]]
    say(f"BOTH RUNS: first shot at the target, BEFORE {case.q(allb)}; AFTER {case.q(alla)}")
    tag = "_".join(runs)
    (OUT / f"replay_{tag}.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    (OUT / f"replay_{tag}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
