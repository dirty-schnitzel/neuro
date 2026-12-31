"""fps30: the full-rate kept replay made a SECOND time (fps30/<CAP>/r60b) - the GPU's run-to-run noise floor of
compare_perc.py and the graders, on the same code and assets.

    python tools/perc/fps/dump_rate_b.py CAP [--self-tag NPY]
"""
import argparse

import common


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cap")
    ap.add_argument("--self-tag", default=None)
    a = ap.parse_args()
    common.redirect(step=1)
    import dump
    dump.KEPT = "r60b"
    dump.SELF_TAG = a.self_tag
    dump.dump(a.cap, 0.0, 1e9, force=False)


if __name__ == "__main__":
    main()
