"""A kept replay (tools/perc/track/dump.py's layout, its own code) made by the card's perception (cardperc.py: neuro/card).

    python tools/perc/card/carddump.py sim CAP --t0 S --t1 S --name NAME [--self-tag NPY] [--x0 263] [--step N]
                                                     a bank capture through the card's exact model (Card.sim)
    python tools/perc/card/carddump.py card farm2|walk3 --map ID --t0 S --t1 S --name NAME [--self-tag NPY] [--step N]
                                                     a recording through the real card
    python tools/perc/card/carddump.py rec RUN --map ID --x0 X --name NAME [--self-tag NPY] [--step N]
                                                     a `record --card` folder (step 4); X = window.jsonl's x (its parity)
--step 2 = 30 looks a second. Output: CORPUS/work/card-perception/replay/NAME/<cap>/ - never a capture's own folder.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cardperc  # noqa: E402  (puts the repo's tool folders on sys.path)

sys.path.insert(0, str(cardperc.ROOT / "tools" / "perc" / "track"))
OUT = Path(r"F:\dev\maple-corpus\work\card-perception\replay")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src", choices=("sim", "card", "rec"))
    ap.add_argument("cap")
    ap.add_argument("--map", type=int, default=None)
    ap.add_argument("--t0", type=float, default=0.0)
    ap.add_argument("--t1", type=float, default=1e9)
    ap.add_argument("--name", required=True)
    ap.add_argument("--self-tag", default=None)
    ap.add_argument("--x0", type=int, default=263)
    ap.add_argument("--step", type=int, default=1)
    ap.add_argument("--search", action="store_true", help="the first camera by walkcam's whole-map search (a map wider "
                    "than its minimap window: the minimap's place is wrong there, natively too)")
    ap.add_argument("--tol", type=float, default=cardperc.TOL)
    a = ap.parse_args()
    import dump
    import footage
    import frames as rec
    import run as replay
    tag = None if a.self_tag is None else np.load(a.self_tag)
    out = OUT / a.name / (Path(a.cap).name if a.src == "rec" else a.cap.replace("#", "_"))
    out.parent.mkdir(parents=True, exist_ok=True)

    class C:
        pass
    c = C()
    if a.src == "sim":
        cl = rec.clip(a.cap, False, "card/carddump.py")
        c.map_id, c.name, c.run = cl.map_id, cl.name, cl.run
        fr = cl.frames(a.t0, a.t1)[::a.step]
        orig = rec.read
        card = cardperc.Card(a.x0)
        rec.read = lambda run, name, shift=None: card.sim(orig(run, name, shift))
    elif a.src == "rec":                                  # a `record --card` folder: frames.py reads its K itself
        run = Path(a.cap)
        c.map_id, c.name, c.run = a.map, run.name, run
        v = rec.video(run)
        fr = [(n, rec.name_of(n), t) for n, t in zip(v.n, v.t) if a.t0 <= t <= a.t1][::a.step]
    else:
        c.map_id, c.name, c.run = a.map, a.cap, footage.DIR
        n0, n1 = round(a.t0 * 60), round(a.t1 * 60)
        fr = [(n, f"{n:06d}.png", n / 60.0) for n in range(n0, n1, a.step)]
        it = footage.frames(a.cap, n0, len(fr), a.step)

        def read(run, name, shift=None):
            n, K = next(it)
            assert f"{n:06d}.png" == name, (n, name)
            return K
        rec.read = read
    c.out = out.parent
    c.frames = lambda t0=0, t1=1e9, every=1: fr
    dump.clip_of = lambda cap: c
    dump.KEPT = out.name
    per = cardperc.build(c.map_id, a.x0, tag)
    if a.search:
        import torch
        from walkcam import first_camera
        _, K = next(footage.frames(a.cap, round(a.t0 * 60), 1))
        r = first_camera(per.cscene, torch.from_numpy(K).cuda(), None, cardperc.TOL)
        print("whole-map search:", r, flush=True)
        per.scene_cam.C = r[0]
    mod = replay.bench_module()
    mod.build = lambda *x, **k: (per,)
    replay.bench_module = lambda: mod
    dump.dump(a.cap, a.t0, a.t1, force=True)
    m = json.loads((out / "meta.json").read_text(encoding="utf-8"))
    m["card"] = vars(a)
    (out / "meta.json").write_text(json.dumps(m, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
