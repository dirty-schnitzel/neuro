"""2b-2 offline, item `dying`: runs\\v2\\damage_d4's and damage_d6's ticks through THIS worktree's brain in open loop,
to see at each decision of the live run whether the brain (as the code stands) offers a shot at the mob the live run
shot at, and a step away from the mob the live run stepped from - with OUR STARS IN FLIGHT COUNTED (`trust` on), which
the step-2 open loop never does.

    python tools/brain/b2_dying_replay.py LABEL [--seen S]
-> F:\\dev\\maple-corpus\\work\\utility-plan\\step2b2\\offline\\dying\\replay_<LABEL>.txt / .json

THE LOOP: `damage_d6_replay.build()` (JenkinsJob2's profile, the style 'user', the hands' library, Humanizer off,
combat.live False, the lip on; `us.takeoff_lag_s` 0.025 as that replay) and, tick by tick, the run's tracked us + mobs
and its keys (so the casts, and the stars in flight, are the run's own); injected from the record as
`b2_walksaway_replay` / `damage_d6_replay` do: the terms approach / walk / step / turned. Added here:
  - each mob's HP METER: the last meter read over it so far (b2_dying_case.meter_reads: matched by place), None before
    (the live tracker keeps a mob's last read the same way);
  - on damage_d6 the HITS A KILL fact (`hits.<kind>.<attack>`, PLAN-utility 2b-1c, live since 2026-12-20): rebuilt from
    the run's own kills (b2_dying_case's: our casts at a mob up to the star whose effect was its death), published
    from the 3rd kill of a kind by track.measure.casts_a_kill; damage_d4 ran before 2b-1c: the style's table alone.
`--seen S` sets config Combat.flight_seen_s (the fix's; 0 = the hit line alone, as before the fix).
WHAT IS GRADED, at the decision tick of every live cast (casts.json act_t) and every live step away (dN_steps.json):
  shot offered  - a shot option whose target is the live cast's target (fidelity, and: does the fix take it away?)
  step offered  - a step option from the live step's mob
by the live outcome: the target / the step's mob seen dying within 0.5 s of the decision ("dies soon": a star of
ours was about to kill it) or not.
"""
import argparse
import bisect
import json
import pickle
import sys
from collections import Counter, defaultdict
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import b2_dying_case as case  # noqa: E402
import damage_d6_replay as m  # noqa: E402
from neuro.track.measure import casts_a_kill  # noqa: E402
from neuro.config import Events  # noqa: E402

V2 = Path("C:/Users/Yoav/dev/neuro/runs/v2")
OUT = case.OUT
SOON = 0.5
TRACE: dict = {}                                # run -> [t]: the brain's flights printed around them


def one(name, seen, say):
    a = V2 / name / "analyst"
    d = pickle.load(open(a / "ticks.pkl", "rb"))
    T = d["ticks"]
    TT = [t["t"] for t in T]
    at = lambda t: max(0, bisect.bisect_right(TT, t) - 1)       # noqa: E731
    casts = sorted(json.loads((a / "casts.json").read_text(encoding="utf-8")), key=lambda c: c["t"])
    steps = json.loads((a / (("d4" if name.endswith("4") else "d6") + "_steps.json")).read_text(encoding="utf-8"))
    cj = json.loads((OUT / "case.json").read_text(encoding="utf-8"))[name]
    surplus = {round(r["t"], 3): r for r in cj["rows"] if r.get("cls") in ("dying at key", "killed in flight")}
    kills = cj["kills"] if name.endswith("6") else []
    reads = case.meter_reads(T)
    onset = {}
    for t in T:
        for q in (t["track"] or {}).get("mobs") or []:
            if q[5] == "dying" and q[0] not in onset:
                onset[q[0]] = t["t"]
    want = defaultdict(list)                    # tick -> what to grade there
    for c in casts:
        if c.get("target") is not None:
            want[at(c["act_t"]) if abs(T[at(c["act_t"])]["t"] - c["act_t"]) < 0.01 else at(c["act_t"] + 0.01)].append(
                ("cast", c))
    for st in steps:
        want[st["tick"]].append(("step", st))

    b, graph = m.build(lip=True)
    c = b.combat
    c.cfg.flight_seen_s = seen
    assert c.trust
    keys = sorted(({"t": e["t"], "key": e["key"], "down": e["down"]} for e in d["keys"] if e.get("inj", True)),
                  key=lambda e: e["t"])
    kt = [e["t"] for e in keys]
    ev = Events()

    def node(x, y):
        best = min(((abs(float(graph.surface_y([int(n)], [x])[0]) - y), int(n)) for n in
                    [kk for kk, ii in graph.index.items() if ii < len(graph.left)]
                    if graph.left[graph.index[int(n)]] <= x <= graph.right[graph.index[int(n)]]), default=(99, 0))
        return best[1] if best[0] < 30 else 0

    k, last, floor, ki = 0, None, 0, 0
    hp_at = {mid: ([t for t, _ in v], [f for _, f in v]) for mid, v in reads.items()}
    done = defaultdict(list)
    rows, prev_terms, prev_choice = [], {}, None
    for i, tk in enumerate(T):
        t = tk["t"]
        k1 = bisect.bisect_right(kt, t)
        ks, k = keys[k:k1], k1
        tr = tk["track"]
        terms_now = tk["terms"] or {}
        while ki < len(kills) and kills[ki][0] <= t:        # the hits a kill fact, as the live measure published it
            _, kind, n = kills[ki]
            done[kind].append(n)
            if len(done[kind]) >= ev.hits_first and b.situation is not None:
                b.registry.put(f"hits.{kind}.{b.situation.f.attack}", casts_a_kill(done[kind], ev.hits_rank, ev.hits_window),
                               "casts a kill", "b2_dying_replay: the run's kills")
            ki += 1
        if prev_choice is not None:
            nm, side, face, tgt = prev_choice
            if face and side and side != face and tgt is not None and "shot" in nm and "backward" not in nm:
                c.turned.add(int(tgt))
            prev_choice = None
        ch = next((x for x in tk["choices"] if x[0] == "combat"), None)
        handed = any(x.get("act") in ("jump_shot", "ground_shot", "held_shot") for x in tk["acts"] or [])
        if ch is not None and ch[2] and handed:
            sd = 1 if ch[2].endswith("right") else -1 if ch[2].endswith("left") else 0
            prev_choice = (ch[2], sd, terms_now.get("facing") or 0, ch[4])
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

        def hp(mid):
            h = hp_at.get(mid)
            if not h:
                return None
            j = bisect.bisect_right(h[0], t) - 1
            return None if j < 0 else h[1][j]

        ms = [SimpleNamespace(id=q[0], kind=q[1], x=q[2], y=q[3], node=node(q[2], q[3]), state=q[5], seen=q[6],
                              hp=hp(q[0]), confirmed=True) for q in tr["mobs"]]
        ap = prev_terms.get("approach")
        c.approach = None if not ap else (int(ap[0]), float(ap[1]))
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
        b.step(t, us, ms, ks, [])
        prev_terms = terms_now
        if any(t0 - 1.2 <= t <= t0 + 0.1 for t0 in TRACE.get(name, ())):
            s = b.situation
            say(f"      trace {t:8.3f} casts {[round(v[0], 3) for v in s.casts]} flights "
                f"{[(round(f[0], 3), f[1], f[2]) for f in c.flights]} mobs "
                f"{[(q.id, q.state, q.hp, round(q.x)) for q in ms]} x {x}")
        if i not in want:
            continue
        opts = c.opts or []
        fly = c._flying()
        for what, e in want[i]:
            mid = e.get("target") if what == "cast" else e["mob"]
            on = onset.get(mid)
            soon = on is not None and 0 <= on - t <= SOON
            r = dict(what=what, t=round(t, 3), live_t=e.get("act_t", e.get("t")), mob=mid, dies_soon=soon,
                     onset_minus_t=None if on is None else round(on - t, 3), flying=fly.get(mid, 0),
                     surplus=surplus.get(round(e["t"], 3), {}).get("cause") if what == "cast" else None)
            if what == "cast":
                sh = [o for o in opts if o.data.get("target") == mid and "shot" in o.name]
                r["offered"] = bool(sh)
                r["gain0"] = None if not sh else round(max(o.data.get("gain0") or o.data.get("gain") or 0 for o in sh), 3)
            else:
                stp_o = [o for o in opts if o.data.get("do") in ("step", "cross") and o.data.get("target") == mid]
                r["offered"] = bool(stp_o)
                r["walked"] = e.get("walked")
            rows.append(r)

    def tab(sel, label):
        n = len(sel)
        off = sum(r["offered"] for r in sel)
        say(f"    {label:58} n {n:3}  offered {off:3}  not offered {n - off:3}")

    cs = [r for r in rows if r["what"] == "cast"]
    st = [r for r in rows if r["what"] == "step"]
    say(f"===== {name}: flight_seen_s {seen}; live casts with a target {len(cs)}, steps away {len(st)}")
    tab(cs, "casts: all")
    tab([r for r in cs if r["surplus"]], "casts: SURPLUS (dying2's), all")
    for cause in sorted({r["surplus"] for r in cs if r["surplus"]}):
        tab([r for r in cs if r["surplus"] == cause], f"   surplus {cause}")
    tab([r for r in cs if not r["surplus"] and r["dies_soon"]], "casts: not surplus, target dies within 0.5 s (the killers)")
    tab([r for r in cs if not r["surplus"] and not r["dies_soon"]], "casts: not surplus, target lives 0.5 s on")
    tab(st, "steps: all")
    tab([r for r in st if r["dies_soon"]], "steps: the mob dies within 0.5 s")
    tab([r for r in st if not r["dies_soon"]], "steps: the mob lives 0.5 s on")
    for r in cs:
        if r["surplus"] or (not r["offered"]):
            say(f"      cast {r['live_t']:8.3f} mob {r['mob']} offered {r['offered']} flying {r['flying']} gain0 {r['gain0']} "
                f"onset-t {r['onset_minus_t']} surplus {r['surplus']}")
    for r in st:
        if r["dies_soon"] or not r["offered"]:
            say(f"      step {r['live_t']:8.3f} mob {r['mob']} offered {r['offered']} flying {r['flying']} walked {r['walked']} "
                f"onset-t {r['onset_minus_t']}")
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("label")
    ap.add_argument("--seen", type=float, default=None, help="config Combat.flight_seen_s (default: the config's)")
    ap.add_argument("--trace", nargs="*", default=[], help="RUN:T ... the flights printed in the 1.2 s up to T")
    a = ap.parse_args()
    from neuro.config import Config
    seen = a.seen if a.seen is not None else getattr(Config().utility, "flight_seen_s", 0.0)
    for x in a.trace:
        r, tt = x.split(":")
        TRACE.setdefault(r, []).append(float(tt))
    lines = []
    say = lambda x: (lines.append(x), print(x, flush=True))     # noqa: E731
    res = {name: one(name, seen, say) for name in ("damage_d4", "damage_d6")}
    json.dump(res, open(OUT / f"replay_{a.label}.json", "w", encoding="utf-8"), indent=1, default=str)
    (OUT / f"replay_{a.label}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
