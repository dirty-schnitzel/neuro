"""The hidden name tag graded with the REAL code: neuro/card/perceiver.CardPerceiver over a recording at 30 looks a second, as live, with the
parts that do not touch our place switched off (the mobs' fit, drops, meters, HUD, Lie Detector) and the camera of the kept replay.

    python tools/perc/track/hidden_replay.py K3 H2 ...      -> OUT/real/<short>_<video chunk>.pkl; 3 processes at most, idle priority
    [--chunk N ...]  only these video chunks (5 minutes each)
    [--cover]        (hidden_crops.py K3 first) row W2 instead -> OUT/cover/: looks whose tag was read whole, 1.5 a second, covered artificially and asked again:
                     "grass" the front scenery's shape of a random hole look of K3 (over the body too), "all" the tag's rows and everything
                     under them, "grass and all" the two together, each with our motion known, and "grass" by the minimap's dot alone: (row, cover, share of the tag left, the answer - the truth in px or None, how)

A chunk starts as a hunt does: nothing learned; it begins 40 s before its own first frame, those looks are not graded. Looks whose tag the kept
replay read, and that nothing is learned from, are not decoded: their tag is given to the code as read.
A row: (row of hidden_cache, tag, tag_part, tag_look, what `find` saw, ms of the parts)."""
import json
import pickle
import subprocess
import sys
import time

import numpy as np

import hidden_cache as H

for p in (H.ROOT / "tools" / "perc" / "card", H.ROOT / "tools" / "perc", H.ROOT):
    sys.path.insert(0, str(p))
OUT, WARM = H.OUT / "real", 40.0
PROFILE = {"N5": "Neuralz", "H2": "Neuralz"}


def build(s, map_id, x0):
    import cardperc
    per = cardperc.build(map_id, x0, np.load(H.ROOT / "profiles" / f"{PROFILE.get(s, 'Beeperz')}_tag.npy"), drops=False)
    per.lie_detector = per.meters = per.drops = per.mob_tracker = None
    per.cfg.perception.scene_diff = False
    per._read_hud = lambda frame, cursor: (None, None, None, None, {})
    per._fit_mobs = lambda *a, **k: []
    per._find_tags = lambda frame, minimap: []

    def world(t, hits, C, *a, **k):
        per.world.cam.C = C
        return []
    per.world.update = world
    sc = per.scene_cam

    def update(frame, seed=None, mask=None, dot=None):              # the kept replay's camera
        sc.C, sc.share, sc.found = per.given, 1.0, per.given is not None
        return per.given
    sc.update = update
    type(sc).weak = property(lambda self: False)
    return per


class Masked:
    """A view with more of it hidden: `mask`(x, y) -> bool array over the screen's rectangle asked"""

    def __init__(self, view, hidden):
        self.view, self.hidden = view, hidden

    def cut(self, x, y, w, h, layer):
        I, E, fl = self.view.cut(x, y, w, h, layer)
        ys, xs = self.hidden
        ok = (ys >= y) & (xs >= x) & (ys < y + h) & (xs < x + w)
        fl[ys[ok] - y, xs[ok] - x] |= 2
        return I, E, fl


def covers(per, r, tag, shapes, rng):
    """[(cover, share of the tag left, (dx, dy) or None, how)] of this exact look"""
    own, t, C, view = per.ourselves, r["t"], r["C"], per.v
    x, y = tag[0] + tag[2] // 2, tag[1]
    was = own.path.copy(), own.layer, own._on, own.last
    before, out = [p for p in own.path if p[0] < t], []
    ys, xs = shapes[int(rng.integers(len(shapes)))]
    grass = ys + y, xs + x
    yy, xx = (q.ravel() for q in np.mgrid[y - 1:y + 140, x - 200:x + 200])
    both = np.concatenate([grass[0], yy]), np.concatenate([grass[1], xx])
    for name, hidden, path, dot in (("grass", grass, before, None), ("all", (yy, xx), before, None), ("grass and all", both, before, None),
                                    ("grass, dot", grass, [], r["map_pos"])):
        if not path and dot is None:
            continue
        own.path.clear()
        own.path.extend(path)
        got = own.find(Masked(view, hidden), t, C, dot)
        in_ = (hidden[0] >= y) & (hidden[0] < y + own.h) & (hidden[1] >= tag[0]) & (hidden[1] < tag[0] + own.w)
        out.append((name, 1 - in_.sum() / (own.w * own.h), None if got is None else (got[0] - tag[0], got[1] - tag[1]), got and got[5], own.last))
    own.path, own.layer, own._on, own.last = was
    return out


def shapes_of_the_grass():
    import hidden_crops as X
    idx, pics, _, _ = X.load("K3", 1)
    out = []
    for a in pics[::7]:
        b = np.asarray(a)[..., 6]
        ys, xs = np.nonzero(((b >> 2) > 4) & ((b & 2) > 0))
        out.append((ys - X.HOLE[3], xs - X.HOLE[2]))
    return out


def one(s, chunk, cover=False):
    H.idle()
    import torch
    torch.set_num_threads(1)
    import frames as rec
    R = H.load(s)["rows"]
    cl = rec.clip(H.CAPS[s], False, "hidden_replay", card=True)
    v = rec.video(cl.run)
    at = json.loads(open(cl.run / "frames.jsonl", encoding="utf-8").readline())["at"]
    mine = [k for k in range(0, len(R), 2) if v.where(v.index(R[k]["frame"]))[0] == chunk]
    k0 = mine[0]
    while k0 >= 2 and R[mine[0]]["t"] - R[k0]["t"] < WARM:
        k0 -= 2
    per = build(s, cl.map_id, at[0] & 1)
    out, t0, own = [], time.perf_counter(), per.ourselves
    if "--loose" in sys.argv:                                        # (to choose the body's bar: every fit is told)
        own.c.seen, own.c.share, own.c.near_px = 120, 0.6, 14.0
    if cover:
        shapes, rng, last, view = shapes_of_the_grass(), np.random.default_rng(chunk), -9.0, per._view
        per._view = lambda *a: setattr(per, "v", view(*a)) or per.v
    for k in range(k0, mine[-1] + 1, 2):
        r = R[k]
        per.given, t, tag = r["C"], r["t"], r["tag"]
        if tag is not None and r["C"] is not None and not own.due(t, tag) and per.me_src is not None:
            own.exact(t, tag, r["C"], r["map_pos"])                  # read whole and nothing to learn: as the kept replay read it
            per.me_near, per.me_src, per.me_t, per.last_t = (tag[0] + tag[2] / 2, tag[1]), "tag", t, t
            row = (k, tag, None, "kept", None, None)
        else:
            per.v = None                                              # (`--cover`: this look's own view, or none)
            per.observe(rec.read(cl.run, r["frame"]), t)
            if own.job is not None:                                   # (looks that are not decoded pass faster than live)
                own.job.result()
            f = per.facts
            if cover:
                if f.tag is not None and per.v is not None and k >= mine[0] and t - last >= 0.67 and f.tag[4] >= 0.85:
                    last = t
                    out += [(k, *q) for q in covers(per, r, f.tag, shapes, rng)]
                continue
            row = (k, f.tag, f.tag_part, f.tag_look, own.last if f.tag is None else None, dict(per.parts))
        if k >= mine[0] and not cover:
            out.append(row)
    if cover:
        (H.OUT / "cover").mkdir(exist_ok=True)
        (H.OUT / "cover" / f"{s}_{chunk}.pkl").write_bytes(pickle.dumps(out))
        for n in ("grass", "all", "grass and all", "grass, dot"):
            z = [q for q in out if q[1] == n]
            e = np.array([max(map(abs, q[3])) for q in z if q[3]])
            print(s, chunk, f"{n}: {len(z)} looks, a place on {len(e) / max(1, len(z)):.3f}; over 3 px {(e > 3).sum()}, over 10 px {(e > 10).sum()}", flush=True)
        return
    OUT.mkdir(exist_ok=True)
    (OUT / f"{s}_{chunk}.pkl").write_bytes(pickle.dumps(out))
    lost = [q for q in out if R[q[0]]["tag"] is None]
    print(s, chunk, f"{len(out)} looks, lost before {len(lost)}, now a place on {np.mean([bool(q[1] or q[2]) for q in lost]) if lost else 0:.3f};"
          f" {len(own.pictures.all)} pictures, {sum(p.good for p in own.pictures.all)} good; {time.perf_counter() - t0:.0f} s", flush=True)


def load(s):
    out = []
    for p in sorted(OUT.glob(f"{s}_*.pkl"), key=lambda q: int(q.stem.split("_")[1])):
        out += pickle.loads(p.read_bytes())
    return out


def main():
    if sys.argv[1] == "--one":
        return one(sys.argv[2], int(sys.argv[3]), "--cover" in sys.argv)
    import frames as rec
    args, only, cover = [q for q in sys.argv[1:] if q not in ("--cover", "--loose")], None, [q for q in ("--cover", "--loose") if q in sys.argv]
    if "--chunk" in args:
        i = args.index("--chunk")
        args, only = args[:i], [int(q) for q in args[i + 1:]]
    todo, live = [], []
    for s in args:
        v = rec.video(rec.clip(H.CAPS[s], False, "hidden_replay", card=True).run)
        todo += [(s, k) for k in range(v.where(len(v) - 1)[0] + 1) if only is None or k in only]
    while todo or live:
        while todo and len(live) < 3:                                  # (each holds 5 GB of the PC's memory)
            s, k = todo.pop(0)
            live.append(subprocess.Popen([sys.executable, __file__, "--one", s, str(k), *cover], cwd=H.ROOT))
        live = [p for p in live if p.poll() is None]
        time.sleep(0.3)


if __name__ == "__main__":
    main()
