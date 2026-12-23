"""Movement plan, item 0: THE CHECK OF A NEW CARD CAPTURE after it is registered - its delay by event (keys as recorded),
the frames against the clock, the pet's potions with their triggers, the hits put back, the buffs, the odd keys.

    python tools/brain/mv_i0_check.py K4        -> I0/check_K4.json, prints
"""
import json
import sys
from collections import Counter

import numpy as np

import mv_i0_card as I

s = (sys.argv[1:] or ["K4"])[0]
I.register(s)
from amend_move_lib import C, q  # noqa: E402
from capload import Cap  # noqa: E402

c, cp = C(s), Cap(I.CARD[s])
out = {"cap": I.CARD[s], "map": cp.stay["map"], "name": cp.stay["name"], "labels": cp.stay["labels"], "minutes": round(c.dur / 60, 2),
       "graph": dict(floors=sorted(int(i) for i in cp.g.ids if i > 0), ropes=len(cp.g.rope_x), spawns=dict(Counter(int(k) for k in cp.g.spawn_kind))),
       "keys": {str(k): len(v) for k, v in cp.pr.items()}, "odd keys": len(cp.odd_keys)}
out["offset"] = {k: v for k, v in json.loads((I.OUT / "delay.json").read_text(encoding="utf-8")).items() if k.startswith(s)}

# ---- the delay, with the keys as recorded (the module mv_i0_lag registers K1 and K2 unaligned: too late here, harmless)
from mv_i0_lag import events  # noqa: E402

I.ALIGN[0] = False
raw = Cap(I.CARD[s])
I.ALIGN[0] = True
d = C.__new__(C)
d.__dict__.update(c.__dict__)
d.place, d.node = raw.place, raw.node
d.pr = {a: sorted([x, y if y is not None else x + .1] for x, y in v) for a, v in raw.pr.items()}
d.heldarr = {a: d._held(a) for a in ("left", "right", "up", "down", "shift", "space")}
for n, v in events(d).items():
    z = q([1000 * b for _, b in v], 0)
    out["lag " + n] = [z.get(k) for k in ("n", "p10", "p50", "p90")] + [[round(float(np.median([b for a, b in v if a // 300 == m]) * 1000))
                                                                        for m in range(int(c.t1 // 300) + 1) if sum(a // 300 == m for a, _ in v) > 2]]
    if n == "jump fit" and len(v) > 10:
        w = np.array(v)
        p, cov = np.polyfit(w[:, 0], w[:, 1], 1, cov=True)
        out["drift ms an hour, sd"] = [round(float(p[0]) * 3.6e6, 1), round(float(cov[0, 0]) ** .5 * 3.6e6, 1)]
g = np.diff(c.T) * 1000
out["frame gaps ms"] = dict(p50=float(np.median(g)), max=float(g.max()), at=float(c.T[g.argmax()]), over_25=int((g > 25).sum()), backwards=int((g <= 0).sum()))

# ---- the potions
hd = getattr(c, "healed", None) or dict(refill={}, hidden=[], plain=[], alone=[])
out["slots drunk"] = {f"{k[0]} {k[1]}": len(v) for k, v in I.drunk(s).items()} if s not in ("K1", "K2") else {}
out["slot readings, first and last"] = {k: (str(v[0]), str(v[-1])) for k in {x[1] for x in I.slots(s)} for v in [[x[3] for x in I.slots(s) if x[1] == k]]}
out["HP refill"] = hd["refill"]
hits = [(float(z[1]), float(-z[2]), int(c.hp[z[3] - 1] + z[2])) for z in c.hpch if z[2] < 0 and z[2] != -30]
hid = {round(t, 3) for t, _, _ in hd["hidden"]}
after = {t for t, _ in hd["plain"]}
withp = [h for t, _, h in hits if round(t, 3) in hid or any(0 < p - t < 1 for p in after)]
none = [h for t, _, h in hits if not (round(t, 3) in hid or any(0 < p - t < 1 for p in after))]
mx = float(np.nanmax(c.hpmax))
out["hits"] = dict(all=len(hits), hidden=len(hd["hidden"]), plain_potion_after=len(after), potion_alone=len(hd["alone"]),
                   as_small_fall=sum(z[2] < 0 for z in hd["hidden"]), as_rise=sum(z[2] > 0 for z in hd["hidden"]),
                   sizes=sorted(int(h) for _, h, _ in hits), hidden_sizes=sorted(int(z[1]) for z in hd["hidden"]))
out["HP after a hit: highest with a potion, lowest without, share of max"] = (max(withp, default=None), min(none, default=None),
                                                                           round(max(withp, default=0) / mx, 3), round(min(none, default=0) / mx, 3))
out["HP before a potion alone"] = [int(c.hp[c.at(t) - 1]) for t, _ in hd["alone"]]
mr = [z for z in c.mpch if z[2] > 100]
full = max((z[2] for z in mr), key=[z[2] for z in mr].count, default=0)
out["MP rises"] = dict(Counter(int(z[2]) for z in mr))
out["MP before a refill"] = q([c.mp[z[3] - 1] for z in mr], 0)
out["casts, hidden in a refill"] = len(c.l7), sum(full - z[2] in c.l7sizes[:2] for z in mr)
out["HP, MP lowest; MP share p10 / p50"] = float(np.nanmin(c.hp)), float(np.nanmin(c.mp)), [round(float(v), 2) for v in np.nanpercentile(c.mp / c.mpmax, [10, 50])]
out["HP -30 with no MP -30 beside it"] = [round(z[1], 1) for z in c.hpch if z[2] == -30 and not any(abs(z[1] - y[1]) < .5 and -31 < y[2] < -26 for y in c.mpch)]
for k, size in (("1", 15), ("2", 30)):
    f = [z[1] for z in c.mpch if int(-z[2]) == size]
    out[f"key {k}: presses, casts"] = len(c.pr.get(k, [])), len(f)
kn = {"left", "right", "up", "down", "shift", "space", "1", "2"}
out["other keys at"] = {str(a): [round(p[0], 1) for p in b][:40] for a, b in c.pr.items() if a not in kn}
ex = np.array(cp.exp, float)
de = np.diff(ex)
out["EXP"] = dict(first=ex[0], last=ex[-1], steps=Counter(de[de != 0].astype(int).tolist()).most_common(12), falls=[(round(float(c.T[i + 1]), 1), de[i]) for i in np.flatnonzero(de < 0)])
out["maxima"] = sorted({(int(x), int(y)) for x, y in zip(c.hpmax[::50], c.mpmax[::50])})
out = json.loads(json.dumps(out, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
(I.OUT / f"check_{s}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
for k, v in out.items():
    print(k, "|", str(v)[:1100])
