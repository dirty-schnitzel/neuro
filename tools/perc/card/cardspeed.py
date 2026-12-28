"""ms a tick of the card perception prototype beside today's on the same frames, paced as live (PLAN-card-perception
question 5). Nothing else may use the GPU meanwhile.

    python tools/perc/card/cardspeed.py sim CAP T0 SECONDS [--self-tag NPY] [--exact]     a bank capture (card model)
    python tools/perc/card/cardspeed.py card farm2 T0 SECONDS --map ID [--self-tag NPY]   a real recording
--exact: today's Perceiver on the native frames (the baseline; sim only). --free: no pacing.
The tick = the raw 1920 x 1080 YUY2 frame's window cut and split, perception + trackers (observe), SelfTracker, brain v2.
The card's own delivery runs on another thread and is not in it. Frames every 1/30 s; the first 60 ticks are not counted."""
import argparse
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cardperc  # noqa: E402
import footage  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src", choices=("sim", "card"))
    ap.add_argument("cap")
    ap.add_argument("t0", type=float)
    ap.add_argument("seconds", type=float)
    ap.add_argument("--map", type=int)
    ap.add_argument("--self-tag")
    ap.add_argument("--exact", action="store_true")
    ap.add_argument("--free", action="store_true")
    ap.add_argument("--x0", type=int, default=263)
    a = ap.parse_args()
    import frames as rec
    import run as replay
    sys.path.append(str(Path(__file__).resolve().parents[3] / "tests"))
    from old_sim import SimDriver
    from neuro.procperf import prefer_performance
    print(prefer_performance())
    tag = None if a.self_tag is None else np.load(a.self_tag)
    card = cardperc.Card(a.x0)
    pics = []
    if a.src == "sim":
        c = rec.clip(a.cap)
        for n, name, t in c.frames(a.t0, a.t0 + a.seconds)[::2]:
            f = rec.read(c.run, name)
            pics.append((t, f if a.exact else card.sim(f).cpu().numpy()))
        mid = c.map_id
    else:
        n0 = round(a.t0 * 60)
        pics = [(n / 60.0, K) for n, K in footage.frames(a.cap, n0, round(a.seconds * 30), 2)]
        mid = a.map
    if not a.exact:                                              # as the card hands them over: raw YUY2, whole desktop rows
        raws = []
        for t, K in pics:
            w = np.zeros((768, 1920, 2), np.uint8)
            x = np.arange(a.x0, a.x0 + 1366)
            w[:, x, 0] = K[..., 0]
            e = x & ~1
            w[:, e, 1], w[:, e + 1, 1] = K[..., 1], K[..., 2]
            raws.append((t, w))
        pics = raws
    per, me, brain, rig = replay.bench_module().build(mid, self_tag=tag)
    if not a.exact:
        per = cardperc.build(mid, a.x0, tag)
    drv = SimDriver()
    rows, parts = [], []
    nxt = time.perf_counter()
    x0 = a.x0 & ~1
    for i, (t, f) in enumerate(pics):
        if not a.free:
            while time.perf_counter() < nxt - 0.002:
                time.sleep(0.001)
            while time.perf_counter() < nxt:
                pass
            nxt = max(nxt + 1 / 30, time.perf_counter())
        a0 = time.perf_counter()
        obs = per.observe(f if a.exact else np.ascontiguousarray(f[:, x0:x0 + 1368]), t)
        a1 = time.perf_counter()
        drv.keys(t)
        s = me.update(t, obs.me_map, obs.map_pos, drv.want)
        brain.step(t, obs, s, drv)
        a2 = time.perf_counter()
        if i >= 60:
            rows.append((1000 * (a1 - a0), 1000 * (a2 - a1), 1000 * (a2 - a0)))
            parts.append({**per.parts, **{f"fit.{k}": v for k, v in per.fitter.ms.items() if k in ("vote", "fade", "s2", "pick")}})
    R = np.array(rows)
    p = lambda v: " / ".join(f"{np.percentile(v, q):5.1f}" for q in (50, 90, 99, 100))      # noqa: E731
    print(f"{len(R)} ticks p50 / p90 / p99 / max: tick {p(R[:, 2])} | observe {p(R[:, 0])} | brain {p(R[:, 1])}; over 33.3 ms: {(R[:, 2] > 33.3).sum()}")
    lost = np.array([q.get("self_wide", 0) > 0 or q.get("locate", 0) > 2 for q in parts])
    if lost.any():                                       # not counted against the bar (the user, 2026-12-15)
        print(f"   without the {lost.sum()} ticks of a lost tag (whole-screen tag look / minimap search): tick {p(R[~lost, 2])}; over 33.3 ms: "
              f"{(R[~lost, 2] > 33.3).sum()}; the lost-tag ticks {p(R[lost, 2])}")
    for k in sorted({k for q in parts for k in q}, key=lambda k: -np.mean([q.get(k, 0) for q in parts])):
        v = np.array([q.get(k, 0) for q in parts])
        if np.percentile(v, 99) >= 0.3:
            print(f"   {k:12s} {p(v)}")
    w = np.argsort(-np.where(lost, 0, R[:, 2]))[:4]
    print("   worst ticks:", [(round(float(R[i, 2]), 1), {k: v for k, v in parts[i].items() if v > 3}) for i in w])


if __name__ == "__main__":
    main()
