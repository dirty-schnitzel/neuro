"""IS A READING OF ticks.jsonl THE SAME AS ONE OF A KEPT REPLAY? The bot's hunt H4 read both ways over the 96,000 frames its replay holds (work\\20261227_171928_card#0\\track, stopped half way):
"R4" = the replay by the user's path (capload.Cap: our place by the tracker's rule with the keys, the shadow tracker's mobs; the casts = the MP falls, each dated to the first attack press up to
0.35 s before it; the hits = the HP falls), written as a user's pickle; "H4" cut to the same seconds.

    python tools/brain/stall_check.py          -> stalls/R4.pkl, the two readings side by side
"""
import pickle
import sys

import numpy as np

import stall_lib as Z
import capload

CAP = "20261227_171928_card#0"
capload.CACHE = Z.OUT / "tmp"


def build():
    c = capload.Cap(CAP)
    z = Z.load("H4")
    # one clock: the jump keys of both logs, paired by the best offset
    a = np.array([x[0] for x in c.pr["shift"]])
    b = np.array([x[0] for x in z.pr["shift"]])
    best = max(((np.abs(a[np.clip(np.searchsorted(a, b[b < 900] + o), 1, len(a) - 1)] - (b[b < 900] + o)) < 0.01).sum(), o) for o in np.arange(-6, 12, 0.005))
    o = best[1]
    i = np.clip(np.searchsorted(a, b[b < 1500] + o), 1, len(a) - 1)
    d = np.where(np.abs(a[i] - b[b < 1500] - o) < np.abs(a[i - 1] - b[b < 1500] - o), a[i], a[i - 1]) - b[b < 1500]
    o = float(np.median(d[np.abs(d - o) < 0.02]))
    print("offset (the replay's clock - the hunt's keys')", round(o, 4), "pairs", int((np.abs(d - o) < 0.02).sum()), "spread", np.percentile(d[np.abs(d - o) < 0.02] - o, [1, 99]).round(4))
    T = c.T - o
    pr = {k: [[x - o, (y if y is not None else x + 0.1) - o] for x, y in v] for k, v in c.pr.items()}
    casts, last, att = [], None, [x[0] for x in pr.get("space", [])]
    lastk = -9
    for i, m in enumerate(c.mp):
        if last is not None and m is not None and last - m in (16, 13, 12, 10):
            k = [t for t in att if T[i] - 0.45 <= t <= T[i] + 0.02 and t > lastk + 0.3]
            t = k[0] if k else T[i] - 0.21
            lastk = t
            casts.append(dict(t=float(t), sw=0.6, kind="?", f=0, tg=None, how="", need=1, key=bool(k)))
        last = m if m is not None else last
    hits, prev = [], None
    for i, h in enumerate(c.hp):
        if prev is not None and h is not None and h != prev:
            q = h - prev
            if (q < 0 and q != -30) or 0 < q < 160:
                hits.append(dict(t_hud=float(T[i]), size=float(abs(q))))
        prev = h if h is not None else prev
    ex, kills = None, []
    for i, e in enumerate(c.exp):
        if ex is not None and e is not None and e > ex:
            kills.append(dict(t=float(T[i]), exp=e - ex))
        ex = e if e is not None else ex
    n = len(T)
    pickle.dump(dict(T=T, me=c.me, pl=c.place, codes=dict(ROPE=c.ROPE, AIR=c.AIR, STAND=c.STAND), mobs=c.mobs, cam=c.cam, play=np.ones(n, bool), dt=np.diff(np.r_[T, T[-1]]), hits=hits, kills=kills, pr=pr, casts=casts),
                open(Z.LIVE.parent.parent / "stalls" / "R4.pkl", "wb"))
    print("frames", n, "t", T[0], T[-1], "casts", len(casts), "without a key", sum(not k["key"] for k in casts), "hits", len(hits))


class R(Z.S):
    def __init__(self):
        Z.B.MAP["R4"], Z.B.HOP["R4"] = 10003111, 91.0
        Z.B.OUT = Z.OUT
        Z.B.S.__init__(self, "R4")
        self.s, self.isbot = "R4", False
        self.rest = np.zeros(len(self.T), bool)
        self.dt = np.diff(np.r_[self.T, self.T[-1]])
        self.dt[self.dt > 0.25] = 0
        z = Z.load("H4")
        self.play = z.play[np.clip(np.searchsorted(z.T, self.T), 0, len(z.T) - 1)] & (self.T > z.T[0])
        self.min = float(self.dt[self.play].sum()) / 60
        self.lagv = Z.lag(self)
        self.lag = float(np.median(self.lagv))
        self.K = sorted((a + self.lag, b + self.lag, Z.ROLE[k]) for k, v in self.pr.items() if k in Z.ROLE for a, b in v)
        self._buffs()
        self.C = sorted((c["t"] + self.lag, 0.6, c["kind"], c) for c in self.casts)
        self.ct = np.array([c[0] for c in self.C])


def main():
    if not (Z.OUT / "R4.pkl").exists() or "build" in sys.argv:
        build()
    import stall_cycles as Y
    import stall_moments as M
    r, h = R(), Z.load("H4")
    end = r.T[-1]
    h.play &= h.T < end
    h.min = float(h.dt[h.play].sum()) / 60
    Z._have["R4"] = r
    print(f"minutes {r.min:.2f} {h.min:.2f}; lag {r.lag:.4f} (n {len(r.lagv)}) {h.lag:.4f}; casts {sum(r.inplay(c[0]) for c in r.C)} {sum(h.inplay(c[0]) and c[0] < end for c in h.C)}; hits {len(r.hits)} {sum(x['t'] < end for x in h.hits)}")
    gr, gh = M.grid(r), M.grid(h)
    print(f"{'s a minute':20s}{'R4':>8s}{'H4':>8s}")
    for k in M.NAMES[1:]:
        print(f"{k:20s}" + "".join(f"{60 * float(((g.c == k) & g.play).sum()) / g.play.sum():8.2f}" for g in (gr, gh)))
    print(f"{'DEAD':20s}" + "".join(f"{60 * float(g.dead.sum()) / g.play.sum():8.2f}" for g in (gr, gh)))
    for nm in ("rope's top", "another floor", "after a jump-shot", "swing's end, a mob there", "a mob comes into reach", "hit"):
        for s, z in (("R4", r), ("H4", h)):
            v = [M.answer(z, t) for t, i in M.events(z)[nm] if t < end - 3]
            v = [x for x in v if x["shoot"]]
            print(f"{nm:28s}{s} n {len(v):4d} | key {M.pc([x['key'] for x in v])} | cast {M.pc([x['cast'] for x in v])} | dead {np.mean([x['dead'] for x in v]):.3f} standing {np.mean([x['stand'] for x in v]):.3f}")
    for s, z in (("R4", r), ("H4", h)):
        q = Y.gaps(z)
        m = sum(x["cyc"] for x in q) / 60
        print(s, "gaps, s a minute:", {k: round(sum(x["gap"] for x in q if x["k"] == k) / m, 2) for k in Y.GROUPS}, "run p10 p50 p90", Y.pc([x["gap"] for x in q if x["k"] == "run"]))


if __name__ == "__main__":
    main()
