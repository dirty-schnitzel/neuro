"""SEEN FIRST AS AN ORDER OR AS A WEIGHT? On the journeys of seven captures (the user has left; which floor next), the same habit read two ways.

    python tools/brain/cf_swamp_tier.py      -> careful/swamp/tier.json, prints

TIERS     the brain's: a floor with a live mob in view comes before every floor without; the habit ranks inside a tier (an unseen floor by log2 of its believed mobs, 0.05 at least)
OPEN      one list: the habit alone; `seen` = what a mob in view is worth in seconds of travel, an unseen floor competes by its way and its believed mobs (R's `believed`: the draft's belief)
Both fitted on K1 + K3t (`CF`: + CFt; `noK3`: K1 + K2 + N5, no Swamp in it) by the softmax of replay_where; a recording is graded with weights that have not seen it where it says "out".
OUT OF VIEW   the journeys to a floor with no mob in view while another floor had one: how many, and named right by each.
"""
import json

import numpy as np

import cf_swamp_where as S

NM = ("K1", "K2", "K3t", "CFt", "K4", "N5", "REF")


def data(s):
    out = []
    for r in S.rows(s):
        fl = sorted(r["feat"])
        if r["b"] not in fl:
            continue
        x = []
        for f in fl:
            z = r["feat"][f]
            n = z["n"]
            m = n if n else max(0.05, float(z["believed"]))
            x.append([-z["secs"], float(n > 0), np.log2(max(1, n)) if n else 0.0, 0.0 if n else np.log2(m), float(z["since"] < 15.0)])
        x = np.array(x)
        out.append((x, fl.index(r["b"]), r["a"], r["b"], fl))
    return out


def fit(R):
    """each capture weighs the same"""
    k = R[0][0][0].shape[1]
    w = np.zeros(k)
    w[0] = 1
    for _ in range(400):
        g, h = -1e-2 * w, -1e-2 * np.eye(k)
        for V in R:
            c = 100.0 / len(V)
            for x, y, *_ in V:
                p = x @ w
                p = np.exp(p - p.max())
                p /= p.sum()
                mu = p @ x
                g, h = g + c * (x[y] - mu), h - c * ((x.T * p) @ x - np.outer(mu, mu))
        st = np.linalg.solve(h, g)
        w = w - st * min(1.0, 1.0 / max(1e-9, abs(st).max()))
        if abs(st).max() < 1e-7:
            break
    return w


def first(x, w, tiers):
    u = x @ w
    if tiers and (x[:, 1] > 0).any():
        u = np.where(x[:, 1] > 0, u, -1e9)
    return int(np.argmax(u))


def main():
    D = {s: data(s) for s in NM}
    out = {}
    for name, on in (("K1+K3", ("K1", "K3t")), ("noSwamp", ("K1", "K2", "N5")), ("CF", ("K1", "K3t", "CFt")), ("K1", ("K1",)), ("noK4", ("K1", "K2", "K3t", "CFt", "N5"))):
        w = fit([D[s] for s in on])
        print(f"\n{name}: seconds {w[0]:.2f}; in s of travel: seen {w[1] / w[0]:.2f}, log2 seen {w[2] / w[0]:.2f}, log2 believed {w[3] / w[0]:.2f}, fresh {w[4] / w[0]:.2f}")
        for s in NM:
            V = D[s]
            t = [first(v[0], w, True) == v[1] for v in V]
            o = [first(v[0], w, False) == v[1] for v in V]
            un = [k for k, v in enumerate(V) if v[0][v[1], 1] == 0 and (v[0][:, 1] > 0).any()]
            se = [k for k, v in enumerate(V) if v[0][v[1], 1] > 0]
            d = [int(b) - int(a) for a, b in zip(t, o)]
            print(f"  {s:4}{'' if s in on else ' out':4} n {len(V):3}  tiers {100 * np.mean(t):5.1f}  open {100 * np.mean(o):5.1f}  (better {d.count(1)}, worse {d.count(-1)});  to an unseen floor past a seen one {len(un)} = {100 * len(un) / len(V):.0f} %: "
                  f"open right {sum(o[k] for k in un)}; to a seen one {len(se)}: tiers right {sum(t[k] for k in se)}, open {sum(o[k] for k in se)}")
            out[f"{name} {s}"] = dict(n=len(V), tiers=float(np.mean(t)), open=float(np.mean(o)), better=d.count(1), worse=d.count(-1), unseen=len(un))
    # where on the Swamp
    w = fit([D[s] for s in ("K1", "K3t")])
    for s in ("K3t", "CFt"):
        V = [v for v in D[s] if v[2] in (50, 96) and v[3] == 17]
        print(s, "from 50 / 96 to the ground", len(V), "a mob of the ground in view", sum(v[0][v[1], 1] > 0 for v in V), "another floor's in view", sum((np.delete(v[0][:, 1], v[1]) > 0).any() for v in V),
              "tiers right", sum(first(v[0], w, True) == v[1] for v in V), "open right", sum(first(v[0], w, False) == v[1] for v in V))
        V = [v for v in D[s] if v[2] in (50, 96) and v[3] != 17]
        print("     from 50 / 96 elsewhere", len(V), "tiers right", sum(first(v[0], w, True) == v[1] for v in V), "open right", sum(first(v[0], w, False) == v[1] for v in V))
    (S.W.SW / "tier.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
