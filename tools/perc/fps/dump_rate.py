"""fps30: a kept replay (tools/perc/track/dump.py, unchanged) at the full rate or at half rate, into the fps30 folder.

    python tools/perc/fps/dump_rate.py CAP --step 1|2 [--self-tag NPY]

--step 1 -> F:/dev/maple-corpus/work/fps30/<CAP>/r60/ : today's Perceiver over every frame.
--step 2 -> F:/dev/maple-corpus/work/fps30/<CAP>/r30/ : the same Perceiver (a fresh one) over frames 0, 2, 4, ... of
            the capture's frame list (common.redirect(step=2)): each frame keeps its own number n and session time t,
            so the Perceiver sees the real clock with every second frame missing (the game rendering 60, the bot
            looking at 30).
"""
import argparse

import common


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cap")
    ap.add_argument("--step", type=int, choices=(1, 2), required=True)
    ap.add_argument("--self-tag", default=None)
    a = ap.parse_args()
    common.redirect(step=a.step)
    import dump
    dump.KEPT = "r60" if a.step == 1 else "r30"
    dump.SELF_TAG = a.self_tag
    dump.dump(a.cap, 0.0, 1e9, force=False)


if __name__ == "__main__":
    main()
