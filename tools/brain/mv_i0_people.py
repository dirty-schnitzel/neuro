"""Movement plan, item 0, a map with other hunters (K4, Ant Tunnel IV): THE PEOPLE behind the tags. One hunter shows up to three tags (the
name, the guild's line under it, the pet's), each its own track, some classed `pet` or `unsure`: mv_i0_players.others counts them
apart and drops the pets. Here every tag that is not ours, a mob's or an EXP line, joined within 160 px on a frame.

    python tools/brain/mv_i0_people.py K4 [M1 ...]       -> I0/people_<names>.json, prints
    python tools/brain/mv_i0_people.py sheet K4          -> I0/people_K4.png: 12 frames of it by eye (local only: names)
    python tools/brain/mv_i0_people.py sheet every K4    -> I0/people_K4_every.png: 24 frames evenly over the capture, tag or no tag

  tags       classes player, pet, unsure; life >= 1 s; not our pet (width 65-67, or under 45 within 200 px of us: card captures); not on
             a tracked mob (median < 40 px); not an EXP line (screen x > 1080, y > 470, moving < 40 px on the screen)
  on a floor the graph's floor within 40 px under the tag's feet; ours = the floors the user stood on >= 15 % of the play
Beside them: the rests with and without a mob in view, our walk on slopes, partial EXP.
"""
import bisect
import json
import pickle
import sys
from collections import Counter

import numpy as np

import mv_i0_card as I

args = [a for a in sys.argv[1:] if a not in ("sheet", "every")] or ["K4"]
I.register(*[s for s in args if s in I.CARD])
I.steps5()
import mv_a2_lib as A2L  # noqa: E402
import mv_b_data as B  # noqa: E402
import mv_i0_players as PP  # noqa: E402


def people(s, a):
    A2L.players(s, a.T)                                       # (puts the capture's path into PP.PATH)
    r = pickle.loads(PP.PATH[s].read_bytes())
    cls, w = {t["id"]: t["cls"] for t in r["tracks"]}, {t["id"]: t["w"] for t in r["tracks"]}
    by = {}
    for i, f in enumerate(r["frames"]):
        for z in f["players"]:
            if z[5] and cls.get(z[0]) in ("player", "pet", "unsure"):
                by.setdefault(z[0], []).append((i, z[1], z[2]))
    cp, keep, why = a.cp, {}, Counter()
    for k, v in by.items():
        ix = np.array([z[0] for z in v])
        x, y = np.array([z[1] for z in v], float), np.array([z[2] for z in v], float)
        if a.T[ix[-1]] - a.T[ix[0]] < 1:
            why["short"] += 1
            continue
        e = slice(None, None, 10)
        d = np.hypot(cp.me[ix[e], 0] - x[e], cp.me[ix[e], 1] - y[e])
        near = np.isfinite(d).any() and np.nanmedian(d) < 200
        if s in I.CARD and (65 <= w[k] <= 67 or w[k] < 45 and near):
            why["our pet"] += 1
            continue
        on = [min((max(abs(m[2] - p), abs(m[3] - q)) for m in cp.mobs[i]), default=999) for i, p, q in zip(ix[e], x[e], y[e])]
        if np.median(on) < 40:
            why["a mob's"] += 1
            continue
        sx, sy = x - cp.cam[ix, 0], y - cp.cam[ix, 1]
        if np.nanmedian(sx) > 1080 and np.nanmedian(sy) > 470 and np.nanmax(sx) - np.nanmin(sx) < 40:
            why["EXP line"] += 1
            continue
        keep[k] = (ix, x, y, cls[k], w[k])
    pts = {}
    for k, (ix, x, y, _, _) in keep.items():
        # holes in a track are bridged
        j = np.arange(ix[0], ix[-1] + 1)
        for i, p, q in zip(j, np.interp(j, ix, x), np.interp(j, ix, y)):
            pts.setdefault(int(i), []).append((float(p), float(q)))
    who = {}
    for i, v in pts.items():
        g = []
        for p in sorted(v):
            if g and abs(p[0] - g[-1][0]) < 160 and abs(p[1] - g[-1][1]) < 110:
                continue
            g.append(p)
        who[i] = g
    return keep, who, why


def floor_at(a, x, y):
    best = None
    for f, (lx, ly) in a.lines.items():
        if lx[0] - 15 <= x <= lx[-1] + 15:
            e = float(np.interp(x, lx, ly)) - y
            if -45 <= e <= 110 and (best is None or abs(e) < best[0]):      # a jump's height over it too
                best = abs(e), f
    return best[1] if best else 0


def main():
    out = {}
    for s in args:
        a = A2L.load(s)
        keep, who, why = people(s, a)
        r = out[s] = {}
        n = a.n
        cnt = np.zeros(n, int)
        for i, g in who.items():
            cnt[i] = len(g)
        play = a.cl != "rest"
        P = a.dt[play].sum()
        mine = [f for f in set(a.floor.tolist()) if a.dt[play & (a.floor == f)].sum() / P >= 0.15]
        fl, same, near = Counter(), np.zeros(n, bool), np.zeros(n, bool)
        for i in range(0, n, 6):
            for x, y in who.get(i, ()):
                f = floor_at(a, x, y)
                fl[f] += 0.1
                if f in mine:
                    same[i:i + 6] = True
                if abs(x - a.x[i]) < 400 and abs(y - a.y[i]) < 130:
                    near[i:i + 6] = True
        nb = int(np.ceil(a.T[-1] / 300))
        blk = lambda m: [round(float(m[a.T // 300 == b].mean()), 2) for b in range(nb)]  # noqa: E731
        r["tags kept, left out"] = len(keep), dict(why)
        r["tags by class and width: n, seconds"] = {k: (v, round(sec)) for k, v, sec in sorted(
            ((f"{c} {w}", len(z), sum(a.T[q[0][-1]] - a.T[q[0][0]] for q in z)) for c, w in {(q[3], q[4]) for q in keep.values()}
             for z in [[q for q in keep.values() if q[3] == c and q[4] == w]]), key=lambda t: -t[2])[:14]}
        r["somebody in view"], r["two or more"] = round(float((cnt > 0).mean()), 3), round(float((cnt > 1).mean()), 3)
        r["in view per 5 min"], r["two or more per 5 min"] = blk(cnt > 0), blk(cnt > 1)
        r["the user's floors"] = mine
        r["somebody on the user's floors"], r["... per 5 min"] = round(float(same.mean()), 3), blk(same)
        r["somebody within our reach (400 px, 130 px high)"] = round(float(near.mean()), 3)
        r["person-seconds by floor"] = {k: round(v) for k, v in fl.most_common(8)}
        d = B.load(s)
        ext, de = sorted(t for t, *_ in d["exp"]), sorted(d["deaths"], key=lambda z: z["t"])
        dt, used = [z["t"] for z in de], set()
        for t in ext:
            z = [i for i in range(bisect.bisect_left(dt, t - .2), bisect.bisect_right(dt, t + .9)) if i not in used]
            if z:
                used.add(min(z, key=lambda i: abs(dt[i] - t - .35)))
        no = [z for i, z in enumerate(de) if i not in used]
        seen = lambda t: cnt[max(0, a.ix(t - 1.5)):a.ix(t + .5)].any()  # noqa: E731
        r["deaths with no EXP: n, with somebody in view"] = len(no), round(float(np.mean([seen(z["t"]) for z in no])), 3) if no else None
        r["deaths by floor: all, no EXP"] = {f: (sum(floor_at(a, z["x"], z["y"]) == f for z in de), sum(floor_at(a, z["x"], z["y"]) == f for z in no))
                                             for f in sorted({floor_at(a, z["x"], z["y"]) for z in de})}
        full = Counter(int(k["exp"]) for k in a.kills)
        whole = {k for k, v in full.items() if v >= 15}
        r["kills paid in part (another hit it too)"] = sum(v for k, v in full.items() if k < max(whole) and k not in whole), len(a.kills)
        M = a.M
        r["rests"] = dict(n=len(a.rests), seconds=round(sum(y - x for x, y, _ in a.rests), 1), under_10s=sum(y - x < 10 for x, y, _ in a.rests),
                          no_live_mob_share=round(float((M["live"][~play] == 0).mean()), 3) if (~play).any() else None,
                          nothing_shootable_share=round(float((M["shoot"][~play] == 0).mean()), 3) if (~play).any() else None,
                          each=[(round(x), round(y - x, 1), round(float((M["shoot"][a.ix(x):a.ix(y)] == 0).mean()), 2)) for x, y, _ in a.rests])
        r["live mobs in view in play, mean per 5 min"] = [round(float(M["live"][play & (a.T // 300 == b)].mean()), 2) for b in range(nb)]
        r["play with nothing shootable"], r["play with no live mob in view"] = [round(float((M[k][play] == 0).mean()), 3) for k in ("shoot", "live")]
        # our walk where no floor is level: one walk key down 0.4 s or more, standing, no cast 1 s before
        c = a.c
        L, R = c.heldarr["left"], c.heldarr["right"]
        ok = (c.place == c.STAND) & (L ^ R) & np.isfinite(c.me[:, 0])
        for t in [t for t, _, _ in c.simulate()] + [t for k in ("1", "2", "c") for t, _ in c.pr.get(k, [])]:
            ok[np.searchsorted(c.T, t):np.searchsorted(c.T, t + 1.)] = False
        e = np.flatnonzero(np.diff(np.r_[0, ok.astype(int), 0]))
        v = [(c.T[i], abs(np.polyfit(c.T[i + 24:j] - c.T[i], c.me[i + 24:j, 0], 1)[0])) for i, j in zip(e[::2], e[1::2]) if j - i > 24 + 18]
        for nm, on in (("Haste", True), ("plain", False)):
            r[f"walk along x, {nm}"] = A2L.q([z for t, z in v if c.up("haste", t) == on and z > 90], 1)
        r["speed not measured level"] = "x speed only: a slope walks slower or faster along x"
    out = json.loads(json.dumps(out, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    (I.OUT / f"people_{'_'.join(args)}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    for k in out[args[0]]:
        print("--", k)
        for s in out:
            print("    ", s, str(out[s][k])[:1000])


def sheet(s):
    import cv2
    I.allow_card_clips()
    import frames as F
    from keys_anatomy import stay_dir
    a = A2L.load(s)
    _, who, _ = people(s, a)
    run, _ = stay_dir(I.CARD[s])
    ks = sorted(k for k, g in who.items() if g)
    every = "every" in sys.argv
    pick = np.linspace(600, a.n - 600, 24).astype(int).tolist() if every else [ks[int(i)] for i in np.linspace(0, len(ks) - 1, 12)]
    tiles = []
    for k in pick:
        p = F.picture(run, f"{k:06d}.png")
        for x, y in who.get(k, ()):
            cv2.circle(p, (int(x - a.cp.cam[k][0]), int(y - a.cp.cam[k][1])), 14, (0, 0, 255), 3)
        cv2.putText(p, f"t{a.T[k]:.0f} n{len(who.get(k, ()))}", (500, 60), 0, 1.4, (0, 255, 255), 3)
        tiles.append(cv2.resize(p[:700], (455, 233)))
    c = 4 if every else 3
    cv2.imwrite(str(I.OUT / f"people_{s}{'_every' if every else ''}.png"), np.vstack([np.hstack(tiles[i:i + c]) for i in range(0, len(tiles), c)]))


if __name__ == "__main__":
    sheet(args[0]) if "sheet" in sys.argv else main()
