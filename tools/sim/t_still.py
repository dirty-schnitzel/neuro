"""T: DOES HP COME BACK WHEN WE STAND STILL? Every stretch of 8 s or more with our feet within 2 px and HP under the maximum: where (stand / rope), the rises of HP in it (time from its start),
the keys pressed in it. And REF's level-up, the rises of +39..+60 HP and +6 MP. Kept replays only, one thread.

    python tools/sim/t_still.py       -> t/still.json"""
import os
for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_k] = "1"
import json  # noqa: E402
import sys  # noqa: E402

sys.path[:0] = ["tools/sim", "tools/brain", "tools/perc", "."]
import numpy as np  # noqa: E402
from t_regen import Cap, IDS, OUT, filled, steps  # noqa: E402

out = []
for s in [k for k in IDS if k != "M3"]:
    try:
        c = Cap(IDS[s])
    except Exception as e:  # noqa: BLE001
        print(s, repr(e)[:100])
        continue
    T, me = c.T, filled(c.T, c.me)
    H = steps(T, c.hp)
    i, n = 0, len(T)
    while i < n - 1:
        if not np.isfinite(me[i, 0]):
            i += 1
            continue
        j = i
        while j + 1 < n and np.isfinite(me[j + 1, 0]) and abs(me[j + 1] - me[i]).max() <= 2:
            j += 1
        if T[j] - T[i] >= 8 and c.hp[i] is not None and c.hp[i] < c.hp_max[i]:
            keys = [(round(p[0] - T[i], 1), k) for k, v in c.pr.items() for p in v if T[i] <= p[0] <= T[j]]
            up = [(round(z[0] - T[i], 2), z[1]) for z in H if T[i] - 0.1 <= z[0] <= T[j]]
            out.append(dict(s=s, t=float(T[i]), len=float(T[j] - T[i]), place=int(c.place[(i + j) // 2]), hp=c.hp[i], max=c.hp_max[i], hp_steps=up, keys=sorted(keys, key=str)[:12]))
        i = j + 1
    if s == "REF":
        for a, b in ((3508.5, 3511.5),):
            print("REF level-up", [(round(z[0], 2), z[1], z[2]) for z in H if a <= z[0] <= b], [(round(z[0], 2), z[1], z[2]) for z in steps(T, c.mp) if a <= z[0] <= b])
            q = np.flatnonzero((T > 3509) & (T < 3511))
            last = None
            for r in q:
                v = (c.hp[r], c.hp_max[r], c.mp[r], c.mp_max[r], c.exp[r])
                if v != last:
                    print("   ", round(float(T[r]), 2), v)
                    last = v
    if s in ("REF", "JJ2"):
        print(s, "HP rises of 5, 39, 50:", [(round(z[0], 2), z[1], z[2], [k for k, v in c.pr.items() for p in v if 0 <= z[0] - p[0] <= 1]) for z in H if z[1] in (5, 39, 50)])
        print(s, "MP +6:", [(round(z[0], 1), z[2]) for z in steps(T, c.mp) if z[1] == 6][:20])
for p in (0, 3, 1, -1):
    q = [r for r in out if r["place"] == p]
    print(f"place {p}: stretches {len(q)}, {sum(r['len'] for r in q):.0f} s; with a rise of 1-12: {sum(any(0 < u[1] <= 12 for u in r['hp_steps']) for r in q)}")
for r in out:
    if r["place"] != 3 or any(u[1] > 0 for u in r["hp_steps"]):
        print(r)
(OUT / "still.json").write_text(json.dumps(out, default=float), encoding="utf-8")
