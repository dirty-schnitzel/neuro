"""Movement plan, G2: (1) when a jump key works again at a swing's end; (2) whether a cast on a rope holds the climb.

    python tools/nav/mv_g2_swingend.py [REF K1 K2 K3 ...]    -> G2/swingend.json

(1) Every jump key-down on a floor within 0.15 s of the end the model gives a swing (a throw; buffs apart): taken = air within 0.10 s of key + lag.
By the time from the press to that end (+ = still in the swing).
(2) Every buff key's cast (its MP fall seen) on a rope with up or down held from its start to 0.5 s after: how far we climbed in the 0.45 s,
against the climb speed x 0.45.
"""
import numpy as np

from mv_g2_lib import A, R, S, args, pc, save, track, txt

for s in args(("REF", "K1", "K2", "K3")):
    tr, e = track(s)
    c, T, pl = tr.c, tr.T, tr.place
    buffs = [t for v in c.buff.values() for t in v]
    out = {}
    for name in ("throw", "buff"):
        pins = [p for p in tr.pins if any(abs(p[0] - b) < 0.01 for b in buffs) == (name == "buff")]
        ends = np.array([p[1] for p in pins])
        rows = []
        for d, _ in c.pr["shift"]:
            if not len(ends):
                break
            k = int(np.argmin(abs(ends - d)))
            left = ends[k] - d
            i = c.at(d + tr.lag)
            if abs(left) > 0.15 or i + 8 >= tr.n or not (pl[i - 2:i] == S).all() or c.held(d, "down") or tr.pinned(d) and left < 0:
                continue
            rows.append((left, bool((pl[i:i + 7] == A).any())))
        tab = {}
        for a in np.arange(-0.10, 0.15, 0.02):
            z = [r[1] for r in rows if a <= r[0] < a + 0.02]
            tab[f"{a * 1000:+.0f}"] = [sum(z), len(z)]
        out[name] = tab
        print(s, name, "ms left of the swing at the press: [taken, presses]", tab)
    rope = []
    for b in buffs:
        i, j = c.at(b + tr.lag), c.at(b + tr.lag + 0.45)
        if j + 3 < tr.n and (pl[i:j] == R).all() and all(c.held(t, "up") or c.held(t, "down") for t in np.arange(b + 0.02, b + 0.45, 0.05)):
            rope.append(abs(tr.me[j, 1] - tr.me[i, 1]) / (tr.speeds(b)[1] * 0.45))
    casts = [p[0] for p in tr.pins if pl[c.at(p[0] + tr.lag)] == R]
    out["climbed, share of the full climb"] = pc(rope, 2)
    print(s, "a buff cast on a rope with a climb key held: climbed, share", txt(pc(rope, 2)), " swings the model starts on a rope", len(casts))
    save("swingend", s, out)
