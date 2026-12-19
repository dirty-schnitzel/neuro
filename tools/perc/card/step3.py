"""PLAN-card-perception step 3's live gate, read off a run of `serve --card --observe` (neuro/card/live.py).

    python tools/perc/card/step3.py gate RUN [--from S] [--to S]       every row beside the plan's number

  speed    a tick = the window cut + perception + trackers + events (`tick_ms`), the looks of a lost tag left out (the whole-
           screen tag look, or the minimap searched: cardspeed.py's rule; the user, 2026-12-15): p99 <= 31 ms and at most 1 in
           1,000 over 33.3 ms. Beside it the same with the look's line written (`total`: what the loop really needs)
  what     the worst ticks and their parts; the parts' p50 / p99
  facts    looks without a camera; HP, MP, EXP read; our tag found; the hotkeys unread; the events
"""
import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np

p4 = lambda v: " / ".join(f"{np.percentile(v, q):5.1f}" for q in (50, 90, 99, 100)) if len(v) else "-"     # noqa: E731


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("gate",))
    ap.add_argument("run", type=Path)
    ap.add_argument("--from", dest="t0", type=float, default=0.0)
    ap.add_argument("--to", dest="t1", type=float, default=1e9)
    a = ap.parse_args()
    R = [json.loads(x) for x in open(a.run / "ticks.jsonl", encoding="utf-8")]
    R = [r for r in R if a.t0 <= r["obs"]["t"] <= a.t1]
    T = np.array([r["timings"]["tick_ms"] for r in R])
    A = np.array([r["timings"]["age_ms"] for r in R])
    P = [r["timings"]["parts"] for r in R]
    lost = np.array([q.get("self_wide", 0) > 0 or q.get("locate", 0) > 2 for q in P])
    ok = ~lost
    t = np.array([r["obs"]["t"] for r in R])
    print(f"{a.run}: {len(R)} looks over {t[-1] - t[0]:.0f} s; gaps between looks p50 / p90 / p99 / max {p4(1000 * np.diff(t))} ms")
    over = int((T[ok] > 33.3).sum())
    p99 = float(np.percentile(T[ok], 99))
    say = lambda good: "MET" if good else "MISSED"                                                            # noqa: E731
    print(f"SPEED without the {int(lost.sum())} looks of a lost tag: tick p50 / p90 / p99 / max {p4(T[ok])} ms")
    print(f"  p99 {p99:.1f} <= 31: {say(p99 <= 31)};  over 33.3 ms: {over} of {int(ok.sum())} = {1000 * over / max(1, ok.sum()):.2f} in 1,000 "
          f"(<= 1): {say(over <= ok.sum() / 1000)}")
    print(f"  the lost-tag looks {p4(T[lost])}; the frame's age when taken {p4(A)} ms, {int((A > 34).sum())} over 34")
    ks = sorted({k for q in P for k in q}, key=lambda k: -np.mean([q.get(k, 0) for q in P]))
    for k in ks:
        v = np.array([q.get(k, 0) for q in P])[ok]
        if len(v) and np.percentile(v, 99) >= 0.3:
            print(f"   {k:12s} {p4(v)}")
    for i in np.argsort(-np.where(ok, T, 0))[:6]:
        print(f"   worst: {T[i]:.1f} ms at {t[i]:.2f} s", {k: v for k, v in P[i].items() if v > 3})
    print("   garbage collections:", json.loads((a.run / "numbers.json").read_text(encoding="utf-8")).get("gc"))
    F = [r["facts"] for r in R]
    n = len(F)
    print(f"FACTS no camera {sum(f['scene_cam'] is None for f in F)} of {n}; HP / MP / EXP read "
          + " / ".join(f"{100 * sum(f[k] is not None for f in F) / n:.2f} %" for k in ("hp", "mp", "exp_points"))
          + f"; our tag found {100 * sum(f['tag'] is not None for f in F) / n:.1f} %; Lie Detector on {sum(bool(f['lie'] and f['lie'][0]) for f in F)} looks")
    print("  hotkeys unread:", dict(Counter(k for f in F for k, v in (f["slots"] or {}).items() if v is None)) or "none",
          "; fit mobs a look", round(np.mean([len(f["fit"] or []) for f in F]), 2), "; drops a look", round(np.mean([len(f["drops"] or []) for f in F]), 2))
    print("  events:", dict(Counter(e.get("ev") for r in R for e in r["timings"].get("ev") or [])))
    kf = a.run / "keys.jsonl"
    print(f"  keys: {sum(1 for _ in open(kf, encoding='utf-8')) if kf.exists() else 0} lines")
    print((a.run / "log.txt").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
