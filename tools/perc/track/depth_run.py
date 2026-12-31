"""Lucky Seven's depth below our feet - step 1: the step-5 cache and an events run over ONE capture whose character no
recorded profile names (profiles/recorded/), with a named live profile. replay_events.py falls back to JenkinsJob for
such a capture (the pickup key in `cache`, every skill in `run`); this wrapper makes it the given character instead.

    python tools/perc/track/depth_run.py CAP [--character JenkinsJob2]

Writes (only when absent; never over an existing file): CORPUS/work/track-plan/step5/<cap>_frames.pkl (the cache) and
<cap>_events_depth.pkl (the events run). Nothing in neuro/ is changed. No GPU: it reads the kept replay.
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[2]))
import replay_events as RE  # noqa: E402

from neuro import profile  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cap")
    ap.add_argument("--character", default="JenkinsJob2")
    a = ap.parse_args()
    prof = profile.load(a.character)
    profile.recorded = lambda cap: prof            # the cache's pickup key; run's skills come from --character
    if not RE.path(a.cap, "frames").exists():
        RE.cache(a.cap)
    else:
        print("cache exists, kept")
    ev = RE.path(a.cap, "events_depth")
    if ev.exists():
        print("events exist, kept")
        return
    RE.run(a.cap, character=a.character, verbose=True, tag="_depth")


if __name__ == "__main__":
    main()
