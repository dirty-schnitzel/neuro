"""PLAN-card-perception step 2 (first cut): a kept replay (tools/perc/track/dump.py, unchanged) of a capture whose frames
went through the generic card model (cardsim_model.card) on their way into the live Perceiver.

    python tools/hw/cardsim_dump.py VARIANT CAP [--t0 S --t1 S] [--name NAME] [--self-tag NPY]

VARIANT: cardsim_model's "M-R-C-U" or `exact` (the same script, no card: today's code on the same frames). The only
change to the pipeline: tools/perc/frames.read (what dump.py reads each frame with) returns card(frame). Output:
CORPUS/work/card-sim/NAME/<cap with # -> _>/ (meta.json, rows_*.pkl, bits_*.pkl: dump.py's layout) - never a capture's
own folder. NAME defaults to VARIANT (a section: VARIANT_t0-t1).
"""
import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "perc"))
sys.path.insert(0, str(ROOT / "tools" / "perc" / "track"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cardsim_model as M  # noqa: E402

SIM = Path(os.environ.get("CARDSIM_ROOT", r"F:\dev\maple-corpus\work\card-sim"))   # CARDSIM_ROOT: another output root
ASSASSIN_TAG = r"F:\dev\maple-corpus\work\20261126_200826_2#0\self_tag_gray.npy"


def kept_dir(name: str, cap: str) -> Path:
    return SIM / name / cap.replace("#", "_")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("variant")
    ap.add_argument("cap")
    ap.add_argument("--t0", type=float, default=0.0)
    ap.add_argument("--t1", type=float, default=1e9)
    ap.add_argument("--name", default=None)
    ap.add_argument("--self-tag", default="assassin", help="`assassin` (Beeperz's), `none` (the warrior's), or a path")
    a = ap.parse_args()
    M.check(a.variant)
    name = a.name or (a.variant if a.t1 >= 1e9 and a.t0 == 0 else f"{a.variant}_{a.t0:g}-{a.t1:g}")
    import dump
    import frames as rec
    orig = rec.read

    def read(run, nm, shift=None):
        return M.card(orig(run, nm, shift), a.variant)
    rec.read = read
    out = kept_dir(name, a.cap)
    out.parent.mkdir(parents=True, exist_ok=True)
    dump.KEPT = str(out)                       # absolute: c.out / KEPT == out (dump.out_dir)
    dump.SELF_TAG = {"assassin": ASSASSIN_TAG, "none": None}.get(a.self_tag, a.self_tag)
    assert dump.out_dir(a.cap) == out, dump.out_dir(a.cap)
    dump.dump(a.cap, a.t0, a.t1, force=True)
    import json
    m = json.loads((out / "meta.json").read_text(encoding="utf-8"))
    m["card_variant"] = a.variant
    (out / "meta.json").write_text(json.dumps(m, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
