"""PLAN-utility step 5 (Rest), measurement H: the list of the user's stops (2 s or more with no play key), one row each.

    python tools/brain/rest_h_stops.py              # cap_*.pkl (rest_h_load.py) -> <rest\\h>\\stops.json + stops.txt (one line a stop)

Definitions
  stop       a rest run of amend_rests of 2 s or more (hanging still on a rope with only up / down held counts as no key)
  place      where we were for most of it: stand / rope / air / unseen. A rope: `below_top` = feet - the rope's top, `above_foot` =
             the rope's foot - feet (px); `rope_share` = below_top / the rope's length
  shootable  a live mob (live / hit / tentative) within the reach sideways (400 px Beeperz, 300 JJ2, 250 Neuralz, 150 the
             spearman, whose number is a guess) and -130..+80 px of our feet standing, -100..+70 on a rope (a leap off it first)
  same       a live mob on the floor stood on; on a rope: within 150 px of it and from 60 px over its top to 60 px under its foot
  view       any live mob of the tracker (the whole screen)
  age_X      how long, at the first play key after the stop, X (shoot / same / view) had been true without a hole of over 0.5 s;
             0 = not true then. "came" = the age is 1.5 s or less and X was false for most of the stop before
  play_since / exp_since   seconds outside stops and EXP gained since the end of the previous stop of 10 s or more (or the start)
  group      stops with less than 10 s between them and no cast in between are one episode (`episode` = its first stop's number)
"""
import bisect
import collections
import json
import pickle
import sys
from pathlib import Path

import numpy as np

OUT = Path(r"F:\dev\maple-corpus\work\utility-plan\rest\h")
NAMES = ("REF", "K1", "K2", "K3", "K4", "N5", "JJ2", "M1", "M2", "M3", "SP")
LIVE = ("live", "hit", "tentative")
MODE = {"K4": "platform"}
BUFF_S = {"N5": 30.0}
PLAY = {"left", "right", "up", "down", "shift", "space", "z", "1", "2", "c", "home", "insert", "q", "w", "e"}


def load(s):
    with open(OUT / f"cap_{s}.pkl", "rb") as fh:
        c = pickle.load(fh)
    ok = ~np.isnan(c["x"])
    ix = np.maximum.accumulate(np.where(ok, np.arange(len(ok)), 0))
    c["lx"], c["ly"] = c["x"][ix], c["y"][ix]                  # last known feet
    for k in ("hp", "mp", "hpm", "mpm"):
        v = c[k]
        o = ~np.isnan(v)
        j = np.maximum.accumulate(np.where(o, np.arange(len(v)), 0))
        c[k] = v[j]
    c["ropeof"] = {r[0]: r for r in c["ropes"]}
    c["t6"] = c["T"][::6]
    flags(c)
    return c


def ix(c, t):
    return int(np.clip(np.searchsorted(c["T"], t), 0, len(c["T"]) - 1))


def near_flags(c, j):
    """(shoot, same, view) counts of live mobs at mob sample j"""
    i = min(j * 6, len(c["T"]) - 1)
    x, y, pl = c["lx"][i], c["ly"][i], c["pl"][i]
    rope = c["ropeof"].get(int(c["nd"][i])) if pl == c["P"]["ROPE"] else None
    lo, hi = (-100, 70) if pl != c["P"]["STAND"] else (-130, 80)
    sh = sa = vw = 0
    for m in c["mobs6"][j]:
        if m[5] not in LIVE:
            continue
        vw += 1
        sh += abs(m[2] - x) <= c["reach"] and lo <= m[3] - y <= hi
        sa += (abs(m[2] - rope[1]) <= 150 and rope[2] - 60 <= m[3] <= rope[3] + 60) if rope else m[4] == c["floor"][i]
    return sh, sa, vw


def flags(c):
    c["F"] = np.array([near_flags(c, j) for j in range(len(c["mobs6"]))], int)


def age(c, t1, col):
    j = min(np.searchsorted(c["t6"], t1), len(c["t6"]) - 1)
    f, hole, k, last = c["F"][:, col] > 0, 0, j, None
    if not f[max(0, j - 5):j + 1].any():
        return 0.0
    while k >= 0 and hole <= 5:
        if f[k]:
            last, hole = k, 0
        else:
            hole += 1
        k -= 1
    return round(float(t1 - c["t6"][last]), 1)


def buff_left(c, t):
    out = {}
    for k, v in c["buffs"].items():
        d = BUFF_S.get(c["name"], 100.0)
        j = bisect.bisect_right(v, t) - 1
        out[k] = round(d - (t - v[j]), 1) if j >= 0 and t - v[j] < d else 0
    return out


def rows(c):
    T, P = c["T"], c["P"]
    st = [z for z in c["rests"] if z[1] - z[0] >= 2]
    kt, ks = [k[0] for k in c["kills"]], np.array([k[1] for k in c["kills"]])
    R, prev_end = [], 0.0
    for n, (a, b, ud) in enumerate(st):
        a, b = float(a), float(b)
        i, j = ix(c, a + 0.1), ix(c, b - 0.05)
        seg = slice(i, j + 1)
        pl = collections.Counter(int(z) for z in c["pl"][seg])
        nm = {P["STAND"]: "stand", P["ROPE"]: "rope", P["AIR"]: "air", -1: "unseen"}
        seen = {k: v for k, v in pl.items() if k in (P["STAND"], P["ROPE"])}
        main = max(seen, key=seen.get) if seen else pl.most_common(1)[0][0]
        nd = collections.Counter(int(z) for z, p in zip(c["nd"][seg], c["pl"][seg]) if p == main).most_common(1)[0][0]
        ok = np.isfinite(c["x"][seg]) & (c["pl"][seg] == main)
        r = dict(cap=c["name"], n=n, t=round(a, 2), s=round(b - a, 2), mode=MODE.get(c["name"], "roam"), map=c["map"],
                 place=nm.get(main, "?"), place_s={nm.get(k, str(k)): round(v / 60, 1) for k, v in pl.items()}, node=nd,
                 edge="start" if a < 1 or a < T[0] else "end" if b > T[-1] - 0.5 else None)
        if ok.any():
            xs, ys = c["x"][seg][ok], c["y"][seg][ok]
            r["x"], r["y"] = round(float(np.median(xs))), round(float(np.median(ys)))
            r["moved"] = [round(float(np.percentile(v, 98) - np.percentile(v, 2))) for v in (xs, ys)]
        if main == P["ROPE"] and nd in c["ropeof"] and ok.any():
            z = c["ropeof"][nd]
            r.update(rope=[round(z[1]), round(z[2]), round(z[3])], below_top=round(r["y"] - z[2]), above_foot=round(z[3] - r["y"]),
                     rope_share=round((r["y"] - z[2]) / (z[3] - z[2]), 2))
        elif nd in c["outl"]:
            o = c["outl"][nd]
            r["from_ends"] = [round(r.get("x", 0) - float(o[0].min())), round(float(o[0].max()) - r.get("x", 0))]
        ja, jb = np.searchsorted(c["t6"], a), max(np.searchsorted(c["t6"], a) + 1, np.searchsorted(c["t6"], b))
        F = c["F"][ja:jb]
        for q, nme in enumerate(("shoot", "same", "view")):
            r[nme + "0"] = int(c["F"][ja:ja + 3, q].max()) if len(F) else None
            r[nme + "_share"] = round(float((F[:, q] > 0).mean()), 2) if len(F) else None
            r["age_" + nme] = age(c, b, q)
        r["view_mean"] = round(float(F[:, 2].mean()), 1) if len(F) else None
        k = bisect.bisect_right(c["casts"], a + 0.1) - 1
        r["since_cast"] = round(a - c["casts"][k], 1) if k >= 0 else None
        k = bisect.bisect_right(kt, a + 0.1) - 1
        r["since_kill"] = round(a - kt[k], 1) if k >= 0 else None
        k = bisect.bisect_left(c["casts"], b - 0.05)
        r["to_cast"] = round(c["casts"][k] - b, 1) if k < len(c["casts"]) else None
        rest_in = sum(max(0, min(a, q[1]) - max(prev_end, q[0])) for q in st)
        r["play_since"] = round(a - prev_end - rest_in, 1)
        k0, k1 = bisect.bisect_left(kt, prev_end), bisect.bisect_left(kt, a)
        r["exp_since"], r["kills_since"] = float(ks[k0:k1].sum()) if k1 > k0 else 0.0, k1 - k0
        r["kills60"] = bisect.bisect_left(kt, a) - bisect.bisect_left(kt, a - 60)
        for k, m in (("hp", "hpm"), ("mp", "mpm")):
            r[k] = [round(float(c[k][q] / c[m][q]), 2) for q in (i, j)]
        r["buff_left"] = buff_left(c, a)
        e = buff_left(c, b)
        r["ran_out"] = [k for k in e if r["buff_left"][k] > 0 and e[k] == 0]
        r["players"] = None if c["players"] is None else [int(np.nanmax(c["players"][seg])), int(np.nanmax(c["moving"][seg]))]
        r["keys_in"] = [(round(z["t"] - a, 1), z["key"]) for z in c["keys"] if z["down"] and a <= z["t"] < b - 0.05]
        r["next_keys"] = [(round(z["t"] - b, 2), z["key"]) for z in c["keys"] if z["down"] and b - 0.06 <= z["t"] < b + 10][:14]
        r["mouse"] = None if c["mouse_out"] is None else [int(c["mouse"][seg].sum()), round(float((c["mouse"][seg] > 0).mean()), 2),
                                                          round(float(c["mouse_out"][seg].mean()), 2)]
        r["hits_in"] = sum(a <= h[0] < b for h in c["hits"])
        r["chat"] = any(p - 0.5 <= a and b <= q + 0.5 for p, q in c["chat"])
        r["levelup_ago"] = min((round(a - z) for z in c["levelups"] if z <= a), default=None)
        if R:
            p = R[-1]
            pe = p["t"] + p["s"]
            nocast = not any(pe - 0.05 <= z < a for z in c["casts"])
            r["gap"] = round(a - pe, 1)
            r["episode"] = p["episode"] if nocast and a - pe < 10 else n
        else:
            r["gap"], r["episode"] = None, n
        R.append(r)
        if b - a >= 10:
            prev_end = b
    return R


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    A, txt = [], []
    for s in NAMES:
        R = rows(load(s))
        A += R
        for r in R:
            w = (f"rope{r['node']} -{r['below_top']}/+{r['above_foot']} {r['rope_share']}" if "rope" in r else f"{r['place']} n{r['node']} {r.get('from_ends', '')}")
            txt.append(f"{s:>3}#{r['n']:<2} {r['t']:7.1f} {r['s']:6.1f}s ep{r['episode']:<2} gap {str(r['gap']):>6} {w:34} sh {r['shoot0']}/{r['shoot_share']:.2f}/{r['age_shoot']} "
                       f"sa {r['same0']}/{r['same_share']:.2f}/{r['age_same']} vw {r['view0']}/{r['view_share']:.2f}/{r['age_view']} m{r['view_mean']} | cast -{r['since_cast']} "
                       f"+{r['to_cast']} kill -{r['since_kill']} | play {r['play_since']} k60 {r['kills60']} | hp {r['hp']} mp {r['mp']} b {list(r['buff_left'].values())} "
                       f"{r['ran_out']} pl {r['players']} hit {r['hits_in']} {'CHAT ' if r['chat'] else ''}{r['edge'] or ''}| {[k for _, k in r['keys_in']][:12]} > {r['next_keys'][:9]}")
    (OUT / "stops.json").write_text(json.dumps(A, indent=0), encoding="utf-8")
    (OUT / "stops.txt").write_text("\n".join(txt), encoding="utf-8")
    print("\n".join(txt))


if __name__ == "__main__":
    main()
