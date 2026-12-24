"""Movement plan, item 0, question 2: the delay between a key and its picture, a host capture against card captures, by
events whose physics is the same in both; and the frames against the clock.

    python tools/nav/mv_i0_lag.py            REF, M1, JJ2 (host), K1, K2 (card) -> I0/lag.json, prints

  jump fit    amend_move_lib.C.jumps: a parabola through the feet of a level jump; its crossing of the floor before the
              first air frame - the jump key's time (sub-frame)
  jump first  the first frame whose y is >= 2 px above the standing y - the key (one frame coarser)
  walk        still (x within 0.5 px, standing) for 0.25 s, no other walk / jump / attack / loot / buff key within 0.3 s before
              nor a swing: the walk key down held >= 0.2 s -> the first frame x is >= 1 px off, to the key's side
  stop        a walk key held >= 0.5 s released, no other key in -0.15 .. +0.4 s, standing all along, on level ground: the
              last frame x changes (the slide: speed / 800 px/s2 = 0.19 s is in it, in both)
  brake       the same releases: a line through x -0.25 .. 0.0 s before the release, a line's break: the first frame
              x is >= 1.5 px behind the line
"""
import bisect
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "brain"))
import mv_i0_card as I  # noqa: E402

I.register("K1", "K2", align=False)
from amend_move_lib import C, q  # noqa: E402

OTHER = ("space", "c", "z", "1", "2", "shift", "up", "down", "left", "right")


def events(c):
    T, x, y, pl = c.T, c.me[:, 0], c.me[:, 1], c.place
    out = {k: [] for k in ("jump fit", "jump first", "walk", "stop", "brake", "climb on", "climb off", "mp")}
    dn = sorted((a, k) for k in OTHER for a, _ in c.pr.get(k, []))
    dt = [a for a, _ in dn]
    casts = [t for t, _, _ in c.simulate()]

    def clean(a, b, but=None):
        return all(e == but for e in dn[bisect.bisect_left(dt, a):bisect.bisect_right(dt, b)])

    def swing(t):
        j = bisect.bisect_right(casts, t) - 1
        return j >= 0 and t - casts[j] < 0.85
    for j in c.jumps():
        if j.get("fit") and j["rms"] < 1.5 and j["to_fit"] > -0.02:
            out["jump fit"].append((j["t"], j["to_fit"]))
        if j.get("flat") and j["to_raw"] < 0.25:
            i = c.at(j["t"])
            k = i + 1
            while k < c.n - 1 and T[k] < j["t"] + 0.3 and not y[k] <= y[i] - 2:
                k += 1
            if y[k] <= y[i] - 2 and np.ptp(y[max(0, i - 6):i + 1]) == 0:
                out["jump first"].append((j["t"], T[k] - j["t"]))
    for key, s in (("left", -1), ("right", 1)):
        for a, b in c.pr.get(key, []):
            i = c.at(a)
            if b - a >= 0.2 and i > 45 and clean(a - 0.3, a + 0.1, (a, key)) and not swing(a) and (pl[i - 15:i + 12] == c.STAND).all() \
                    and np.ptp(x[i - 15:i + 1]) <= 0.5 and not any(c.held(a, k) for k in OTHER if k != key):
                k = i + 1
                while k < i + 25 and not (x[k] - x[i]) * s >= 1:
                    k += 1
                if k < i + 25:
                    out["walk"].append((a, T[k] - a))
            j = c.at(b)
            if b - a >= 0.5 and j + 40 < c.n and clean(b - 0.15, b + 0.4) and not swing(b) and (pl[j - 20:j + 32] == c.STAND).all() \
                    and np.ptp(y[j - 20:j + 32]) <= 1 and not any(c.held(b + 0.01, k) for k in OTHER):
                v = np.polyfit(T[j - 15:j + 1] - b, x[j - 15:j + 1], 1)
                if v[0] * s < 130:
                    continue                          # against a wall, still speeding up
                k = j + 31
                while x[k] == x[k - 1]:
                    k -= 1
                if k < j + 30:
                    out["stop"].append((b, T[k] - b))
                w = [m for m in range(j, j + 25) if (np.polyval(v, T[m] - b) - x[m]) * s >= 1.5]
                if w:
                    out["brake"].append((b, T[w[0]] - b))
    for key, s in (("up", -1), ("down", 1)):
        for a, b in c.pr.get(key, []):
            i, j = c.at(a), c.at(b)
            if i > 20 and b - a >= 0.12 and (pl[i - 12:i + 12] == c.ROPE).all() and np.ptp(y[i - 12:i + 1]) <= 0.5 \
                    and clean(a - 0.02, a + 0.15, (a, key)):
                k = i + 1
                while k < i + 25 and not (y[k] - y[i]) * s >= 1:
                    k += 1
                if k < i + 25:
                    out["climb on"].append((a, T[k] - a))
            if b - a >= 0.25 and j + 25 < c.n and (pl[j - 12:j + 22] == c.ROPE).all() and clean(b - 0.1, b + 0.25):
                k = j + 21
                while y[k] == y[k - 1]:
                    k -= 1
                if j < k < j + 20 and abs(y[j] - y[j - 10]) > 10:
                    out["climb off"].append((b, T[k] - b))
    out["mp"] = [(p["d"], p["fall"] - p["d"]) for p in c.press_casts() if p["fall"] is not None]
    for e in out.values():
        e.sort()
    return out


def main():
    res = {}
    for s in ("REF", "M1", "M2", "JJ2", "K1", "K2"):
        c = C(s)
        ev = events(c)
        d = np.diff(c.T) * 1000
        if s in ("K1", "K2"):
            z = np.array(ev["jump fit"])
            print(s, "jump fit, medians of 2 min, ms:", [(round(float(np.median(z[z[:, 0] // 120 == b, 1])) * 1000), int((z[:, 0] // 120 == b).sum()))
                                                    for b in range(int(c.T[-1] // 120) + 1) if (z[:, 0] // 120 == b).any()])
        res[s] = {k: q([v for _, v in e], 4) for k, e in ev.items()}
        res[s] = json.loads(json.dumps(res[s], default=float))
        res[s]["blocks"] = {k: [(int(b), len(w), round(float(np.median(w)), 4)) for b in range(int(c.T[-1] // 300) + 1)
                                for w in [[v for t, v in e if t // 300 == b]] if len(w) >= 3] for k, e in ev.items()}
        res[s]["drift ms an hour"] = {k: [round(float(z) * 3.6e6, 1) for z in (np.polyfit(*np.array(e).T, 1, cov=True)[0][0],
                                                                 np.polyfit(*np.array(e).T, 1, cov=True)[1][0, 0] ** .5)]
                                      for k, e in ev.items() if len(e) > 10}
        # the frames against the clock; the picture not changing while we surely move
        L, R = c.heldarr["left"], c.heldarr["right"]
        x, y = c.me[:, 0], c.me[:, 1]
        vx = np.full(c.n, np.nan)
        vx[6:-6] = (x[12:] - x[:-12]) / (c.T[12:] - c.T[:-12])
        full = (c.place == c.STAND) & (L ^ R) & (np.abs(vx) > 140) & (np.abs(vx) < 172)
        i = np.flatnonzero(full[1:] & full[:-1]) + 1
        dx = np.abs(x[i] - x[i - 1]) * 1.0
        sgn = (x[i] - x[i - 1]) * np.sign(vx[i])
        res[s]["frames"] = dict(gap_ms=q(d, 2), over_25ms=int((d > 25).sum()), over_50ms=int((d > 50).sum()), under_8ms=int((d < 8).sum()),
                                backwards=int((d <= 0).sum()), a_second=round(c.n / c.dur, 3), walking_frames=len(i),
                                same_x=round(float((dx == 0).mean()), 4), x_back=round(float((sgn < 0).mean()), 5),
                                step={int(k): round(float((dx == k).mean()), 4) for k in range(0, 9)},
                                over_8=round(float((dx > 8).mean()), 5))
        print("==", s)
        for k in ev:
            r = res[s][k]
            print(f"  {k:11s} n {r['n']}", {z: round(1000 * float(r.get(z) or 0)) for z in ("p10", "p25", "p50", "p75", "p90")}, "blocks",
                  [round(b[2] * 1000) for b in res[s]["blocks"][k]], "drift", res[s]["drift ms an hour"].get(k))
        print("  ", res[s]["frames"])
    (I.OUT / "lag.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main()
