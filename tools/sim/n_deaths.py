"""Letter n: the damage a mob took against its maxHP, and when it falls over. -> text + n/deaths.json

    python tools/sim/n_deaths.py JJ2 N5 ...
Only mobs of one kind whose every number stood alone (n_assign.py `alone`) and whose every cast of ours shows both its numbers.
  died      the die pose begins within 0.35 s of the mob's last number: TOTAL = all its numbers; BEFORE = without the last cast's two
  survived  the running sum after a cast (or a foreign number) the mob is still seen alive 0.5 s after
A mob with a fight we did not see whole (its HP bar already short) gives a TOTAL under maxHP.
"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
from n_lib import OUT, np, json
import collections
J = {}
for s in sys.argv[1:]:
    D = json.loads((OUT / f"stars_{s}.json").read_text(encoding="utf-8")); hp = {v["name"]: v["maxHP"] for v in D["KD"].values()}
    M = collections.defaultdict(list)
    for r in D["rows"]:
        if r["mob"] is not None: M[r["mob"]].append(r)
    died, lived, pose = collections.defaultdict(list), collections.defaultdict(list), [[], []]
    for m, q in M.items():
        q.sort(key=lambda r: r["t0"]); nm = q[0]["name"]
        if len({r["name"] for r in q}) > 1 or nm not in hp or not all(r["alone"] for r in q) or not all(r["both"] for r in q if r["cast"] is not None): continue
        l, run = q[-1], 0; dead = l["dying"]
        for i, r in enumerate(q):
            run += r["v"]
            if (dead is None or dead - r["t0"] > .5) and (i + 1 == len(q) or q[i + 1]["t0"] - r["t0"] > .3) and (dead is not None or i + 1 < len(q)): lived[nm].append((run, m))
        if dead is None or abs(dead - l["t0"]) > .35: continue
        died[nm].append((run, m, len(q)))
        if l["both"] and l["star"] == 2 and run >= hp[nm]: pose[run - l["v"] >= hp[nm]].append((dead - q[-2]["t0"], dead - l["t0"]))
    print("==", s)
    for nm in sorted(died):
        v = np.array([x[0] for x in died[nm]]); w = np.array([x[0] for x in lived[nm]] or [0]); h = hp[nm]
        print(f"  {nm} HP {h}: died {len(v)}, total min {v.min()} p5 {np.percentile(v, 5):.0f} p50 {np.median(v):.0f} p95 {np.percentile(v, 95):.0f} max {v.max()}, under HP {(v < h).sum()} {sorted(v[v < h].tolist())[:8]}, smallest at or over HP {sorted(v[v >= h].tolist())[:3]} | seen alive after a sum: n {len(lived[nm])}, the largest under HP {sorted(w[w < h].tolist())[-3:]}, at or over HP {[(x, m) for x, m in lived[nm] if x >= h][:6]}")
        J[f"{s} {nm}"] = dict(hp=h, died=v.tolist(), alive_after=w.tolist())
    for k, t in ((1, "the 1st star had already taken the last HP"), (0, "the 2nd star was needed")):
        if pose[k]: x = np.array(pose[k]); print(f"  die pose, {t}: n {len(x)}, after the 1st number p10/50/90 {np.round(np.percentile(x[:, 0], [10, 50, 90]), 3).tolist()}, after the 2nd {np.round(np.percentile(x[:, 1], [10, 50, 90]), 3).tolist()}, seen before the 2nd number by > 0.04 s: {(x[:, 1] < -.04).sum()}")
(OUT / "deaths.json").write_text(json.dumps(J), encoding="utf-8")
