"""PLAN-utility 2b-1, step 1: the trackers and events.py over the new recording's kept replay (no GPU), as
tools/perc/track/depth_run.py does for a capture - with the recorded JenkinsJob2 of 2026-12-11 (close_lib.patch) and the
outputs in close_lib.OUT, never in track-plan/step5.

    python tools/brain/close_events.py            -> OUT/20261213_101643_2_0_frames.pkl (the cache: mob records, our
                                                     place, HUD per frame), OUT/20261213_101643_2_0_events.pkl (events.py's
                                                     casts, witnesses, events)
Each file is written only when absent (--force redoes both).
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import close_lib as L  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    L.patch()
    import replay_events as RE
    if a.force or not RE.path(L.CAP, "frames").exists():
        RE.cache(L.CAP)
    if a.force or not RE.path(L.CAP, "events").exists():
        res = RE.run(L.CAP, verbose=False)
        print(f"casts {len(res['casts'])}, witnesses {len(res['witnesses'])}, events {len(res['events'])}, "
              f"lags {res['lags']}, stats {res['stats']}")


if __name__ == "__main__":
    main()
