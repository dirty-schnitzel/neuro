"""Movement plan, B2, question 5 for a map of flyers: where they spawn, how far they get from their point, whether they keep to
their platform's airspace. One flyer has several ids: a track that ends "lost: a flyer's set outgrew its reach" is joined
to the nearest track that starts 0-1.5 s later without a fade-in, within 60 px + 200 px/s x the time between; each start used once.

    python tools/brain/mv_b2_flyers.py K2       -> B2/flyers.json, B2/flyers_<cap>.png (paths from 8 spawns)
    (a ground map may be given too: K1, for the x drift beside it)
"""
import json

import numpy as np

import mv_b2_lib as L

NAMES = L.args(("K2",))
import mv_b_data as B  # noqa: E402
from mv_b_capacity import A  # noqa: E402


def join(d):
    """-> {birth id: the chain of ids}, how many of the lost were joined"""
    S = [(d["T"][v[0][0]], v[1][0], v[2][0], i) for i, v in d["tr"].items() if i in d["births"] and d["births"][i]["how"] != "faded in"]
    lost = sorted((d["T"][d["tr"][i][0][-1]], i) for i, (t, how) in d["ends"].items() if how.startswith("lost") and i in d["tr"])
    nx, used = {}, set()
    for t, i in lost:
        f, x, y, s, st = d["tr"][i]
        j = np.nonzero(s)[0]
        j = j[-1] if len(j) else -1
        t0 = d["T"][f[j]]
        c = [(np.hypot(a[1] - x[j], a[2] - y[j]) , a[3]) for a in S if t - .5 <= a[0] <= t + 1.5 and a[3] not in used and a[3] != i
             and np.hypot(a[1] - x[j], a[2] - y[j]) <= 60 + 200 * max(0, a[0] - t0)]
        if c:
            nx[i] = min(c)[1]
            used.add(nx[i])
    return nx, len(lost)


for n in NAMES:
    d = B.load(n)
    m = json.loads((A / str(d["map"]) / "map.json").read_text(encoding="utf-8"))
    sp = {p["index"]: p for p in m["mobs"]}
    P = {p["i"]: p for p in d["pts"]}
    nx, lost = join(d)
    heads = [b for b in d["births"].values() if b["point"] is not None]
    r = dict(births_traced=len(heads), lost=lost, joined=len(nx),
             spawn_dy_from_spriteY=L.pc([b["y"] - sp[b["point"]]["spriteY"] for b in heads]), spawn_dy_from_floor=L.pc([b["y"] - P[b["point"]]["y"] for b in heads]),
             spawn_dx=L.pc([b["x"] - P[b["point"]]["x"] for b in heads]))
    dead = {x["id"]: x["t"] for x in d["deaths"]}
    by = {a: [] for a in (1, 2, 3, 5, 7, 10, 14, 21)}
    paths = []
    for b in heads:
        ids, i = [b["id"]], b["id"]
        while i in nx and nx[i] not in ids:
            i = nx[i]
            ids.append(i)
        f, x, y, s, st = (np.concatenate([d["tr"][q][k] for q in ids]) for k in range(5))
        end = min([dead[q] for q in ids if q in dead], default=1e9) - .6
        t = d["T"][f]
        o = np.argsort(t, kind="stable")
        t, x, y, s = t[o], x[o], y[o], s[o]
        p, q = P[b["point"]], sp[b["point"]]
        ok = s & (t < end)
        if ok.sum() > 60:
            paths.append((b["point"], t[ok] - b["t"], x[ok], y[ok]))
        for a in by:
            w = np.nonzero(ok & (np.abs(t - b["t"] - a) < .1))[0]
            if len(w):
                w = w[0]
                by[a].append((x[w] - p["x"], y[w] - q["spriteY"], q["walkAreaX1"] - 20 <= x[w] <= q["walkAreaX2"] + 20, -150 <= y[w] - p["y"] <= 60))
    for a, v in by.items():
        if v:
            z = np.array(v, float)
            r[f"at {a} s"] = dict(n=len(z), abs_dx=L.pc(np.abs(z[:, 0]), (10, 50, 90)), abs_dy=L.pc(np.abs(z[:, 1]), (10, 50, 90)), max_dy=round(float(np.abs(z[:, 1]).max())), distance=L.pc(np.hypot(z[:, 0], z[:, 1]), (10, 50, 90)),
                                  over_its_own_walk_area=round(float(z[:, 2].mean()), 2), within_its_floors_height_m150_60=round(float(z[:, 3].mean()), 2),
                                  still_in_its_airspace=round(float((z[:, 2] * z[:, 3]).mean()), 2))
    # steps of 0.5 s: speeds, legs
    V = []
    for i, (f, x, y, s, st) in d["tr"].items():
        if i in d["births"] and len(f) > 60:
            j = np.arange(0, len(f) - 30, 30)
            k = s[j] & s[j + 30] & (st[j] == 0) & (f[j + 30] - f[j] == 30)
            V += list(np.c_[(x[j + 30] - x[j]) * 2, (y[j + 30] - y[j]) * 2][k])
    V = np.abs(np.array(V))
    r["|vx| px/s"], r["|vy| px/s"] = L.pc(V[:, 0]), L.pc(V[:, 1])
    r["share of steps with |vx| < 10, |vy| > 60"] = [round(float((V[:, 0] < 10).mean()), 3), round(float((V[:, 1] > 60).mean()), 3)]
    # how long after a spawn it starts to move
    print("==", n)
    for k, v in r.items():
        print("  ", k, v)
    L.save("flyers", n, r)
    import cv2
    x0, x1 = m["vrBounds"]["left"], m["vrBounds"]["right"]
    y0, y1 = m["vrBounds"]["top"], m["vrBounds"]["bottom"]
    I_ = np.full((int((y1 - y0) / 2), int((x1 - x0) / 2), 3), 255, np.uint8)
    q = lambda x, y: (int((x - x0) / 2), int((y - y0) / 2))  # noqa: E731
    for f in m["footholds"].values():
        cv2.line(I_, q(f["x1"], f["y1"]), q(f["x2"], f["y2"]), (150, 150, 150), 2)
    col = [(200, 60, 0), (0, 0, 220), (0, 150, 0), (180, 0, 180), (0, 140, 230), (120, 90, 0), (90, 0, 90), (0, 90, 120)]
    paths.sort(key=lambda z: -z[1][-1])
    for c, (pt, t, x, y) in zip(col, paths[:8]):
        k = np.arange(0, len(t), 10)
        cv2.polylines(I_, [np.array([q(a, b) for a, b in zip(x[k], y[k])], np.int32)], False, c, 1)
        cv2.circle(I_, q(x[0], y[0]), 6, c, -1)
        cv2.putText(I_, f"{t[-1]:.0f}s", q(x[-1], y[-1]), 0, .5, c, 1)
    cv2.imwrite(str(L.OUT2 / f"flyers_{n}.png"), I_)
