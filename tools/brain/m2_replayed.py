"""PLAN-motor.md step M2: WHICH played gesture the gate's "nothing replayed" row counts (likeness.replayed) - the
gesture, its events, the draw it came from and the recorded instance whose gaps it keeps to 0.1 ms.

    python tools/brain/m2_replayed.py [STRETCH] [--seed N]      # default: REF3, seed 1 (grade_run1.md: 1 of 376)

Nothing is changed or tuned: the same synth() as the gate, then likeness.replayed's own test, one gesture at a time.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.append(str(HERE))
import likeness as L  # noqa: E402
import resynth as R  # noqa: E402


def chord_times(i: dict) -> list:
    return sorted((0.0, i["jh"], i.get("off", 0.0), i.get("off", 0.0) + i["ah"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stretch", nargs="?", default="REF3")
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    style = json.loads(R.STYLE.read_text(encoding="utf-8"))
    bot = R.synth(a.stretch, style, a.seed)
    played, handles = bot["played"], bot["handles"]
    print(f"{a.stretch} seed {a.seed}: {len(played)} played, replayed {L.replayed(played, style)}")
    for n, (kind, t) in enumerate(played):
        if L.replayed([(kind, t)], style) == 0:
            continue
        g, h = handles[n]
        print(f"\n#{n} kind {kind}; the user's gesture at t={g['t']:.4f}: "
              + json.dumps({k: v for k, v in g.items() if k != 'i'}, default=str))
        print("  the handle: t", round(h.t, 5), "| draw:", json.dumps(getattr(h, "draw", None), default=str))
        print("  its jump / attack event times:", [round(x, 5) for x in t])
        gaps = [round((y - x) * 1e3, 3) for x, y in zip(t, t[1:])]
        print("  gaps, ms:", gaps)
        for m in range(len(t) - 2):
            ga, gb = t[m + 1] - t[m], t[m + 2] - t[m + 1]
            for src in style["gestures"].get(kind, ()):
                if "jh" not in src or "ah" not in src:
                    continue
                ts = chord_times(src)
                for q in range(len(ts) - 2):
                    sa, sb = ts[q + 1] - ts[q], ts[q + 2] - ts[q + 1]
                    if abs(sa - ga) < 0.00015 and abs(sb - gb) < 0.00015:
                        print(f"  events {m}..{m + 2} (gaps {ga * 1e3:.3f}, {gb * 1e3:.3f} ms) = recorded instance "
                              f"t={src.get('t')} sw={src.get('sw')} gaps {sa * 1e3:.3f}, {sb * 1e3:.3f} ms (its events "
                              f"{q}..{q + 2}): " + json.dumps({k: src[k] for k in ('off', 'jh', 'ah', 'x', 'xj', 'walk', 'after') if k in src}))


if __name__ == "__main__":
    main()
