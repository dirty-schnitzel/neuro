"""Rest brief, part S, question 1: WHAT TOUCHED US ON ROPES. Every second on a rope and every hit taken there.

    python tools/brain/rest_s_ropes.py     -> rest/s/ropes.json (tables), ropes_hits.json (one line a hit), a print

rope second   our place is a rope (the tracker's rule with our keys; mv_a_lib bridges gaps under 1 s).
hang / climb  hang = our feet moved <= 2 px up or down over the 0.25 s on each side of the frame; else climb.
below         feet's y - the rope's top (px; the floor on top is within ~1 px of it). above = the rope's foot - the feet's y.
touch time    the HUD shows a hit 0.45 s after the touch (the thrown hits' onset -> fall: `lag`). A rope hit = the place was a rope on
              60 % or more of the frames 0.57-0.37 s before the fall (the lag's p10-p90 is ~0.35-0.57), and no throw was seen
              there (a hit on a rope throws nobody). Its height, kind and hang / climb are read at fall - 0.45 s.
              `edge` = 1-59 % rope: listed apart (the last step onto the top, a grab).
who           the mob whose body box is nearest to ours (50 px over the feet, no width) in the 0.65-0.3 s before the fall.
              above = its feet are over ours by more than 8 px; same = within; below = under ours.
SP (JenkinsJob): the kept state holds no mobs, so no kind; HP falls under 26 are his skills' cost, left out.
JJ2, SP, REF, M1-M3: no pet. K1-K4: the pet's hidden hits are in (mv_i0_card.healed).
"""
import collections

from rest_s_lib import MCW, NAMES, OUT, json, load, names, np
from rest_s_mobs import info, mob
from neuro.track.graph import Graph

LIVE = ("live", "hit", "tentative")
LAG = 0.45
BELOW = [(-99, 0), (0, 20), (20, 40), (40, 50), (50, 57), (57, 65), (65, 100), (100, 200), (200, 999)]


def still(d):
    y, n = d["y"], len(d["y"])
    k = np.arange(n)
    a, b = y[np.maximum(k - 15, 0)], y[np.minimum(k + 15, n - 1)]
    return (np.abs(y - a) <= 2) & (np.abs(b - y) <= 2)


def boxgap(kind, mx, my, x, y, high=50):
    """(gap sideways, gap up / down) between the mob's body box (stand / move / fly) and ours; 0 = they overlap"""
    b = info(kind)["walk_box"] or (30, 50, 0)
    gx = max(0.0, abs(mx - x) - b[0])
    top, bot = my - b[1], my - b[2]
    return gx, max(0.0, (y - high) - bot, top - y)


def who(d, t):
    T, best = d["T"], None
    for i in range(np.searchsorted(T, t - 0.65), np.searchsorted(T, t - 0.3)):
        if not np.isfinite(d["x"][i]):
            continue
        for m in d["mobs"][i]:
            if m[5] in LIVE and m[2] is not None:
                g = boxgap(m[1], m[2], m[3], d["x"][i], d["y"][i])
                k = (round(g[0] + g[1], 1), abs(T[i] - (t - LAG)))
                if best is None or k < best[0]:
                    best = (k, m, g, i)
    return best


def onrope(d, t):
    T = d["T"]
    w = slice(np.searchsorted(T, t - 0.57), np.searchsorted(T, t - 0.37))
    r = d["pl"][w] == 3
    return float(r.mean()) if len(r) else 0.0


def real_hits(d):
    return [h for h in d["hits"] if d["s"] != "SP" or h["size"] >= 26]


def main():
    N = names()
    rows, tab, lags = [], {}, []
    for s in NAMES:
        d = load(s)
        T, g, st = d["T"], Graph.for_map(d["map"], MCW, edges=False), still(d)
        lags += [h["t"] - h["onset"] for h in d["hits"] if h["onset"]]
        r = np.flatnonzero(d["pl"] == 3)
        q = -1 - d["nd"][r].astype(int)
        ok = (q >= 0) & np.isfinite(d["y"][r])
        r, q = r[ok], q[ok]
        below, above = d["y"][r] - g.rope_top[q], g.rope_bottom[q] - d["y"][r]
        dt = np.minimum(np.append(np.diff(T), 1 / 60), 0.1)[r]
        c = dict(map=g.name, rope_s=float(dt.sum()), hang_s=float(dt[st[r]].sum()), climb_s=float(dt[~st[r]].sum()), hits=len(real_hits(d)))
        c["bands"] = {f"{a}..{b}": [float(dt[st[r] & (below >= a) & (below < b)].sum()), float(dt[~st[r] & (below >= a) & (below < b)].sum())] for a, b in BELOW}
        c["foot"] = {f"{a}..{b}": [float(dt[st[r] & (above >= a) & (above < b)].sum()), float(dt[~st[r] & (above >= a) & (above < b)].sum())]
                     for a, b in ((-99, 0), (0, 35), (35, 80), (80, 130), (130, 999))}
        tab[s] = c
        for h in real_hits(d):
            sh = onrope(d, h["t"])
            w0 = slice(np.searchsorted(T, h["t"] - 0.8), np.searchsorted(T, h["t"] - 0.2))
            if not (d["pl"][w0] == 3).any():
                continue
            i = min(np.searchsorted(T, h["t"] - LAG), len(T) - 1)
            k = np.flatnonzero(d["pl"][w0] == 3) + w0.start
            i = int(k[np.argmin(np.abs(k - i))])
            rp = -1 - int(d["nd"][i])
            thrown = h["onset"] is not None and d["pl"][min(np.searchsorted(T, h["onset"]), len(T) - 1)] != 3
            b = who(d, h["t"])
            row = dict(s=s, t=h["t"], size=h["size"], share=round(sh, 2), rope_hit=bool(sh >= 0.6), thrown=thrown, frame=i, rope=rp,
                       below=float(d["y"][i] - g.rope_top[rp]), above=float(g.rope_bottom[rp] - d["y"][i]), hang=bool(st[i]),
                       len=float(g.rope_bottom[rp] - g.rope_top[rp]))
            if b:
                (k, _), m, gap, j = b
                dy = m[3] - d["y"][j]
                row.update(kind=N[m[1]], dx=round(float(m[2] - d["x"][j])), dy=round(float(dy)), gap=[round(float(z)) for z in gap],
                           side="above" if dy < -8 else "below" if dy > 8 else "same")
            rows.append(row)
    for s, c in tab.items():
        z = [r for r in rows if r["s"] == s and r["rope_hit"]]
        c["rope_hits"], c["hang_hits"], c["edge"] = len(z), sum(r["hang"] for r in z), sum(r["s"] == s and not r["rope_hit"] for r in rows)
        print(f"{s:4s} {c['map']:26s} rope {c['rope_s']:6.0f} s = hang {c['hang_s']:6.0f} + climb {c['climb_s']:5.0f} | hits in all {c['hits']:3d}, on a rope "
              f"{len(z)} (hanging {c['hang_hits']}), edge {c['edge']}")
    print("lag", len(lags), np.round(np.percentile(lags, [0, 10, 50, 90, 100]), 2))
    print("\nbelow top   hang s  hits  /min | climb s  hits  /min")
    out = {}
    for a, b in BELOW:
        k = f"{a}..{b}"
        hs, cs = (sum(c["bands"][k][j] for c in tab.values()) for j in (0, 1))
        hh, ch = (sum(r["rope_hit"] and a <= r["below"] < b and r["hang"] == v for r in rows) for v in (True, False))
        out[k] = [hs, hh, cs, ch]
        print(f"{k:9s} {hs:8.0f} {hh:4d} {60 * hh / max(hs, 1):6.2f} | {cs:6.0f} {ch:4d} {60 * ch / max(cs, 1):6.2f}")
    print("over foot")
    for a, b in ((-99, 0), (0, 35), (35, 80), (80, 130), (130, 999)):
        k = f"{a}..{b}"
        hs, cs = (sum(c["foot"][k][j] for c in tab.values()) for j in (0, 1))
        hh, ch = (sum(r["rope_hit"] and a <= r["above"] < b and r["hang"] == v for r in rows) for v in (True, False))
        print(f"{k:9s} {hs:8.0f} {hh:4d} {60 * hh / max(hs, 1):6.2f} | {cs:6.0f} {ch:4d} {60 * ch / max(cs, 1):6.2f}")
    print()
    for r in rows:
        if r["rope_hit"] and (r["hang"] or r["below"] > 57 or r.get("side") != "above"):
            print("odd", {k: v for k, v in r.items() if k not in ("rope_hit",)})
    z = [r for r in rows if r["rope_hit"]]
    print(collections.Counter((r.get("kind"), r.get("side")) for r in z), len(z), "sheet of others: edge", sum(not r["rope_hit"] for r in rows))
    (OUT / "ropes.json").write_text(json.dumps(dict(captures=tab, bands=out, lag=[float(v) for v in np.percentile(lags, [0, 10, 50, 90, 100])]),
                                               indent=1, default=float), encoding="utf-8")
    (OUT / "ropes_hits.json").write_text(json.dumps(rows, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main()
