"""The hidden name tag: our tag taken away for seconds on end, on looks whose true place is known. A recording is played through the real perceiver
(hidden_replay.py's); for `BLIND` of every `EVERY` seconds the tag's reader finds nothing and the Swamp's thick grass - its shape from two random hole
looks, 92 % of the tag and about 60 % of the body behind it, moving with us - hides us. As when we stay in the grass: the motion is long unknown, the minimap's dot stands or moves.

    python tools/perc/track/hidden_blind.py K3 H2 ...      (hidden_crops.py K3 first) -> OUT/blind/<short>_<part>.pkl and the table; 3 processes
    [--first S] [--parts N] [--len S]     N stretches of S seconds of each, the first one at S; what we look like is learned in the 40 s before
    [--known]                             ... or known already, as after another hunt (`--learn` first: OUT/looks/<short>.pkl, its first 290 s)
    [--probe]                             with every place that could have been ours (`probe`), to choose a rule on
    [--say]                               the table of what is there

A row: (row of hidden_cache, seconds hidden so far, (dx, dy) of the answer or None, how, seconds the dot has stood, our speed px/s, the dot's error)."""
import argparse
import json
import pickle
import subprocess
import sys

import cv2
import numpy as np

import hidden_cache as H
import hidden_replay as P

OUT, WARM, EVERY, BLIND = H.OUT / "blind", 40.0, 7.0, 5.0


def out_dir():
    return OUT.with_name("blind_known") if "--known" in sys.argv else OUT


def shapes():
    f = OUT / "shapes.pkl"
    if not f.exists():
        OUT.mkdir(exist_ok=True)
        all_, rng, keep = P.shapes_of_the_grass(), np.random.default_rng(0), []
        while len(keep) < 200:                                       # one hole look's shape seldom hides this much: two of them together
            m = np.zeros((160, 200), np.uint8)
            for k in rng.integers(len(all_), size=2):
                ys, xs = all_[k]
                on = (ys >= -140) & (ys < 20) & (abs(xs) < 100)
                m[ys[on] + 140, xs[on] + 100] = 1
            m = cv2.dilate(m, np.ones((1, 3), np.uint8))
            if m[140:157, 72:128].mean() > 0.92 and 0.4 < m[90:135, 88:112].mean() < 0.75:
                ys, xs = np.nonzero(m)
                keep.append((ys - 140, xs - 100))
        f.write_bytes(pickle.dumps(keep))
    return pickle.loads(f.read_bytes())


def probe(own, view, t, C, dot):
    """Everything that could be our place on this look, around the minimap's dot, no motion asked: (the body's places [(x, y, share, seen, the tag's
    likeness there, its share visible, score)], the tag's [(x, y, likeness, share visible, share of the letters, it has the tag's values)]) on the map"""
    was, c = (own.path.copy(), own.layer, own._on, own.last, own.told.copy()), own.c
    bars, body, decide, got = (c.r_sure, c.r_alone), own._body, own._decide, {"body": [], "tag": []}

    def _body(I, E, fl, L, T, rx, ry, r, n, *a):
        got["at"], z = own.last["cut"], r.copy()
        for _ in range(5):
            j, i = np.unravel_index(int(np.argmax(z)), z.shape)
            if z[j, i] < 0.45:
                break
            x, y = L - rx + i, T - ry + j
            q = (slice(y, y + own.h), slice(x - own.w // 2, x - own.w // 2 + own.w))
            let = float((own.letters & (fl[q] & 2 == 0)).sum() / own.letters.sum())
            got["tag"].append((x, y, float(z[j, i]), float(n[j, i]), let, own._equal(I, E, fl, x, y)))
            z[max(0, j - 3):j + 4, max(0, i - 3):i + 4] = -1
        return body(I, E, fl, L, T, rx, ry, r, n, *a)

    def _decide(I, E, fl, cand, *a):
        r = decide(I, E, fl, cand, *a)
        said = {(q[0], q[1]): q for q in own.last["body"]}
        got["body"] = [(x, y, share, seen, *(said[x, y][4:6] if (x, y) in said else (None, None)), z) for z, x, y, share, seen in cand]
        return r
    c.r_sure, c.r_alone, own._body, own._decide = (9, 9), 9, _body, _decide
    own.path.clear()
    own.find(view, t, C, dot)
    del own._body, own._decide
    c.r_sure, c.r_alone = bars
    own.path, own.layer, own._on, own.last, own.told = was
    ox, oy = got.pop("at", (0, 0))
    return {k: [(q[0] + ox, q[1] + oy, *q[2:]) for q in v] for k, v in got.items()}


def learn(s, until=290.0):
    """What we look like after the recording's first `until` seconds -> OUT/looks/<short>.pkl"""
    H.idle()
    import torch
    torch.set_num_threads(1)
    import frames as rec
    R = H.load(s)["rows"][::2]
    cl = rec.clip(H.CAPS[s], False, "hidden_blind", card=True)
    at = json.loads(open(cl.run / "frames.jsonl", encoding="utf-8").readline())["at"]
    per = P.build(s, cl.map_id, at[0] & 1)
    own = per.ourselves
    for r in R:
        t, tag = r["t"], r["tag"]
        if t > R[0]["t"] + until:
            break
        if tag is None or r["C"] is None:
            continue
        per.given = r["C"]
        if own.due(t, tag) or per.me_src is None:
            per.observe(rec.read(cl.run, r["frame"]), t)
            if own.job is not None:
                own.job.result()
        else:
            own.exact(t, tag, r["C"], r["map_pos"])
            per.me_near, per.me_src, per.me_t, per.last_t = (tag[0] + tag[2] / 2, tag[1]), "tag", t, t
    save(own, H.OUT / "looks" / f"{s}.pkl")
    print(s, len(own.pictures.all), "pictures,", sum(p.good for p in own.pictures.all), "good", flush=True)


def save(own, f):
    f.parent.mkdir(exist_ok=True)
    k = own.looks
    f.write_bytes(pickle.dumps(dict(law=(k.law.s, k.law.b, k.law.c, k.law.n), off=k.off, n=k.pictures.n,
                                    all=[{q: getattr(p, q) for q in p.__slots__ if q != "few"} for p in k.pictures.all])))


def known(own, f):
    """An Ourselves that has these looks already, as after another hunt"""
    from neuro.perception.ourselves import Looks, Ourselves, _Picture
    d, k = pickle.loads(f.read_bytes()), Looks(own.c, own.w, own.h)
    k.law.s, k.law.b, k.law.c, k.law.n = d["law"]
    k.off, k.pictures.n, k.pictures.version = d["off"], d["n"], 1
    for q in d["all"]:
        p = _Picture(0.0, 0, None, q["m"], q["v"])
        for n, v in q.items():
            setattr(p, n, v)
        k.pictures.all.append(p)
    k.pictures.pack()
    o = Ourselves.__new__(Ourselves)
    o.__dict__.update(own.__dict__)
    o.looks, o.law, o.pictures = k, k.law, k.pictures
    return o


def one(s, part, first, length):
    H.idle()
    import torch
    torch.set_num_threads(1)
    import frames as rec
    R = H.load(s)["rows"][::2]
    cl = rec.clip(H.CAPS[s], False, "hidden_blind", card=True)
    at = json.loads(open(cl.run / "frames.jsonl", encoding="utf-8").readline())["at"]
    per, grass, rng = P.build(s, cl.map_id, at[0] & 1), shapes(), np.random.default_rng(part)
    if "--known" in sys.argv:
        per.ourselves = known(per.ourselves, H.OUT / "looks" / f"{s}.pkl")
    own, view, read_self, wide, state = per.ourselves, per._view, per._read_self, per._wide_tag, {}
    def _view(*a):
        per.v = P.Masked(view(*a), state["mask"]) if state["mask"] else view(*a)
        return per.v
    per._view = _view
    per._read_self = lambda *a, **k: (read_self(*a, **k)[0], None) if state["mask"] else read_self(*a, **k)
    per._wide_tag = lambda *a, **k: None if state["mask"] else wide(*a, **k)
    t0 = R[0]["t"] + first + part * length
    out, start, shape, was, still, hidden_before = [], None, None, None, None, False
    warm = 5.0 if "--known" in sys.argv else WARM
    for k, r in enumerate(R):
        t, tag = r["t"], r["tag"]
        if t < t0 - warm or t >= t0 + length:
            continue
        per.given = r["C"]
        hide = t >= t0 and (t - t0) % EVERY >= EVERY - BLIND and tag is not None and r["C"] is not None
        if not hide:
            start = None
        elif start is None:
            start, shape = t, grass[int(rng.integers(len(grass)))]
        state["mask"] = (shape[0] + tag[1], shape[1] + tag[0] + tag[2] // 2) if hide else None
        if not hide and tag is not None and r["C"] is not None and not own.due(t, tag) and per.me_src is not None:
            own.exact(t, tag, r["C"], r["map_pos"])
            per.me_near, per.me_src, per.me_t, per.last_t = (tag[0] + tag[2] / 2, tag[1]), "tag", t, t
        else:
            obs = per.observe(rec.read(cl.run, r["frame"]), t)
            if own.job is not None:
                own.job.result()
        if hide:
            x, y, z, dot = tag[0] + tag[2] // 2 + r["C"][0], tag[1] + r["C"][1], per.facts.tag_part, own.by_dot(obs.map_pos)
            v = 0.0 if was is None or not 0 < t - was[0] < 0.1 else max(abs(x - was[1]), abs(y - was[2])) / (t - was[0])
            m = obs.map_pos
            if m is not None and (still is None or not hidden_before or max(abs(m[0] - still[0]), abs(m[1] - still[1])) > 4):
                still = [*m, t]
            seen = probe(own, per.v, t, r["C"], obs.map_pos) if "--probe" in sys.argv and obs.map_pos else None
            out.append((2 * k, t - start, z and (z[0] - tag[0], z[1] - tag[1]), z and z[5], still and t - still[2], v,
                        dot and (dot[0] - x, dot[1] - y), dict(own.last or {}), (t, x, y, obs.map_pos), seen))
        hidden_before = hide
        if tag is not None and r["C"] is not None:
            was = t, tag[0] + tag[2] // 2 + r["C"][0], tag[1] + r["C"][1]
    out_dir().mkdir(exist_ok=True)
    (out_dir() / f"{s}_{part}.pkl").write_bytes(pickle.dumps(out))


def table(names):
    all_ = []
    for s in names:
        q = [z for p in sorted(out_dir().glob(f"{s}_*.pkl")) for z in pickle.loads(p.read_bytes())]
        all_ += q
        say(s, q)
    say("all", all_)


def say(name, q):
    print(name)
    for label, on in (("0-0.25 s hidden", lambda z: z[1] < 0.25), ("later, all", lambda z: z[1] >= 0.25),
                      ("  we stand", lambda z: z[1] >= 0.25 and z[5] < 20), ("  we move", lambda z: z[1] >= 0.25 and z[5] >= 20),
                      ("  dot stands 0.25 s", lambda z: z[1] >= 0.25 and (z[4] or 0) >= 0.25), ("  dot stands 1 s", lambda z: z[1] >= 0.25 and (z[4] or 0) >= 1)):
        a = [z for z in q if on(z)]
        if not a:
            continue
        e = np.array([max(map(abs, z[2])) for z in a if z[2]] or [0])
        d = np.array([(abs(z[6][0]), abs(z[6][1])) for z in a if z[6]] or [(0, 0)])
        how = {h: sum(z[3] == h for z in a) for h in ("tag", "both", "body")}
        print(f"  {label:20s} {len(a):6d} looks, known {sum(z[2] is not None for z in a) / len(a):.3f}; over 3 px {(e > 3).sum()}, over 10 px "
              f"{(e > 10).sum()}, worst {e.max():.0f} {how}; the dot off p50 {np.percentile(d[:, 0], 50):.0f} p99 {np.percentile(d[:, 0], 99):.0f} "
              f"max {d[:, 0].max():.0f} / up-down p99 {np.percentile(d[:, 1], 99):.0f} max {d[:, 1].max():.0f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("caps", nargs="+")
    ap.add_argument("--one", type=int)
    ap.add_argument("--first", type=float, default=60.0)
    ap.add_argument("--parts", type=int, default=3)
    ap.add_argument("--len", type=float, default=105.0)
    ap.add_argument("--say", action="store_true")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--known", action="store_true")
    ap.add_argument("--learn", action="store_true")
    ap.add_argument("--probe", action="store_true")
    a = ap.parse_args()
    if a.one is not None:
        return learn(a.caps[0]) if a.learn else one(a.caps[0], a.one, a.first, a.len)
    if a.learn:
        a.parts = 1
    if not a.say:
        shapes()
        for s in a.caps if not a.learn else []:
            for p in out_dir().glob(f"{s}_*.pkl"):
                p.unlink()
        todo, live = [(s, n) for n in range(a.parts) for s in a.caps], []
        while todo or live:
            while todo and len(live) < a.jobs:
                s, n = todo.pop(0)
                live.append(subprocess.Popen([sys.executable, __file__, s, "--one", str(n), "--first", str(a.first), "--len", str(a.len)] + ["--known"] * a.known + ["--probe"] * a.probe + ["--learn"] * a.learn, cwd=H.ROOT))
            live.pop(0).wait()
    if not a.learn:
        table(a.caps)


if __name__ == "__main__":
    main()
