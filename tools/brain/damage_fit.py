"""PLAN-damage: THE STEP AWAY'S HABIT AND THE TOUCH PRICE, fitted together on the user's own choices (damage_proto's
Combat: timed + step + ends + tap), judged on the stretches kept apart. Reads only; no GPU, nothing pressed.

    python tools/brain/damage_fit.py      -> F:/dev/maple-corpus/work/utility-plan/damage/fit/fit.txt, recs.pkl

A CHOICE = a cast of the user's whose own shot was offered at its decision moment (replay_combat's), or a STEP AWAY of
theirs (damage/spacing's q3d rows) at which the prototype offered that step: its moment = STEP_S before the walk key's
down. A cast that ends a step is no choice between shots and a step (one step, then a cast): its step options are
dropped. u = (gain0 / rho - secs) / tau_s - price x touch + log habit; the step's habit = H beside the most usual
shot's 1: one number, the same for every character and map. Printed: the profile of each number, and the check that
says whether it is any good - the steps the model expects against the user's, a stretch at a time.
"""
import json
import math
import pickle
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import damage_proto as P  # noqa: E402
import replay_combat as rc  # noqa: E402
from neuro.brain.utility import style as styles  # noqa: E402

OUT = P.OUT.parent / "fit"
ON = ["timed", "step", "ends", "tap"]
STEP_S = 0.05


def rows(spec, style, hands):
    q = json.loads((P.OUT.parent / "spacing" / "v3" / "q3d.json").read_text(encoding="utf-8"))
    steps = sorted((r for r in q if r["spec"] == spec and r["cls"] == "step away"), key=lambda r: r["press"][0])
    ends = [r["t"] for r in steps]
    got, k = [], [0]
    real = rc.replay

    def replay(sp, st, h, on_tick, likeness=1.0, **kw):
        def both(t, brain):
            on_tick(t, brain)
            while k[0] < len(steps) and steps[k[0]]["press"][0] - STEP_S <= t:
                r, s, c = steps[k[0]], brain.situation, brain.combat
                k[0] += 1
                if t - (r["press"][0] - STEP_S) < 0.2:
                    got.append((r, s.rho, s.facing, [row(o) for o in c.opts if o.data["do"] in ("shot", "step")]))
        return real(sp, st, h, both, likeness, **kw)

    def row(o):
        d = o.data
        return {"do": d["do"], "side": d["side"], "gain0": d["gain0"] if d["do"] == "shot" else o.gain + 0.0, "touch": d["all"],
                "secs": o.secs, "habit": o.habit, "name": o.name}
    rc.replay = replay
    keep = {}
    dec = rc.choose

    def choose(opts, *a):                       # (called by decisions at each cast's moment: the options as they stand)
        keep["o"] = [row(o) for o in opts if o.data["do"] in ("shot", "step")]
        keep["rows"] = [(o.data["shot"].row if o.data["do"] == "shot" else "step") for o in opts if o.data["do"] in ("shot", "step")]
        all_.append((keep["o"], keep["rows"]))
        return dec(opts, *a)
    all_ = []
    rc.choose = choose
    try:
        casts, _ = rc.decisions(spec, style, hands)
    finally:
        rc.replay, rc.choose = real, dec
    out, n = [], 0
    order = sorted((r for r in casts if r.get("opts")), key=lambda r: r["t_dec"])
    for r, (o, names) in zip(order, all_):
        if not r["ok"] or r["kind"] not in rc.ROWS:
            continue
        me = next((i for i, (x, nm) in enumerate(zip(o, names)) if nm == rc.ROWS[r["kind"]] and x["side"] == r["f"]), None)
        if me is None:
            continue
        if any(abs(r["t"] - e) < 0.05 for e in ends):
            mine = o[me]
            o = [x for x in o if x["do"] == "shot"]
            me = o.index(mine)
        out.append(("shot", r["rho"], o, me))
    miss = 0
    for r, rho, _, o in got:
        side = -1 if r["f"] > 0 else 1
        me = next((i for i, x in enumerate(o) if x["do"] == "step" and x["side"] == side), None)
        if me is None:
            miss += 1
            continue
        out.append(("step", rho, o, me))
    print(f"{spec}: casts {sum(1 for x in out if x[0] == 'shot')}, steps {len(steps)}: seen {len(got)}, offered {len(got) - miss}", flush=True)
    return out


def ll(recs, tau, price, h, want=False, unit="one"):
    tot, exp = 0.0, 0.0
    for what, rho, o, me in recs:
        u = np.array([(x["gain0"] / max(rho, 1e-9) - x["secs"]) / tau - price * x["touch"][unit] + math.log(max(x["habit"] if x["do"] == "shot" else h, 1e-9))
                      for x in o])
        p = np.exp(u - u.max())
        p /= p.sum()
        tot += math.log(max(p[me], 1e-12))
        exp += sum(q for q, x in zip(p, o) if x["do"] == "step")
    return (tot, exp) if want else tot


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    P.install(ON, touch=0.0)         # (the gains without the touch: priced here)
    style, hands = styles.load("user"), rc.hands_lib()
    f = OUT / "recs.pkl"
    if f.exists():
        data = pickle.loads(f.read_bytes())
    else:
        data = {sp: rows(sp, style, hands) for sp in list(rc.FIT) + list(rc.GRADE)}
        f.write_bytes(pickle.dumps(data))
    lines = []
    say = lambda s: (lines.append(s), print(s, flush=True))     # noqa: E731
    TAU, PR = [2, 4, 6, 8, 12, 20], [0, 0.2, 0.33, 0.5, 0.7, 0.9, 1.2]
    H = [0.01, 0.02, 0.03, 0.05, 0.07, 0.1, 0.15, 0.2, 0.3, 0.5]
    PR = {"one": [0, .1, .2, .33, .5, .7, .9, 1.2, 1.6, 2.0], "left": [0, .05, .1, .15, .2, .3, .4, .5, .7, .9],
          "hp": [0, .2, .4, .6, .8, 1, 1.3, 1.6, 2, 2.5, 3], "lefthp": [0, .05, .1, .15, .2, .3, .4, .5, .7, .9, 1.2]}
    groups = {"fit": list(rc.FIT), "GRADE": list(rc.GRADE), "JJ2 fit": ["JJ2:1", "JJ2:3"], "JJ2 GRADE": ["JJ2:2"],
              "M1 M3": ["M1", "M3"], "M2 GRADE": ["M2"], "REF fit": [x for x in rc.FIT if x[:3] == "REF"], "REF GRADE": ["REF:3", "REF:6"]}
    pts = {}
    for u in P.UNITS[:1]:
        recs = [x for sp in rc.FIT for x in data[sp]]
        g = {(t, p, h): ll(recs, t, p, h, unit=u) for t in TAU for p in PR[u] for h in H}
        top = pts[u] = max(g, key=g.get)
        say(f"== unit {u}: the fit's point tau_s {top[0]}, price {top[1]}, H {top[2]}: LL {g[top]:.1f} (n {len(recs)})")
        for name, specs in groups.items():
            r = [x for sp in specs for x in data[sp]]
            pr = {p: max(ll(r, t, p, top[2], unit=u) for t in (4, 6, 8)) for p in PR[u]}
            b = max(pr, key=pr.get)
            say(f"   {name:10} n {len(r):4}: at the fit's point {ll(r, *top, unit=u):8.1f}; its own best price {b:g} ({pr[b]:.1f}); "
                + " ".join(f"{p:g}:{v - pr[b]:+.1f}" for p, v in pr.items()))
    best = pts["one"]
    say("steps a stretch, the user's (offered) against the model's expected at the fit's point:")
    for sp, recs in data.items():
        if recs:
            _, e = ll(recs, *best, want=True)
            say(f"  {sp:6} {'fit' if sp in rc.FIT else 'GRADE':5} {sum(x[0] == 'step' for x in recs):3} against {e:5.1f} in {len(recs)} choices; "
                f"a step offered beside the casts on {sum(any(o['do'] == 'step' for o in x[2]) for x in recs if x[0] == 'shot')}")
    (OUT / "fit.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
