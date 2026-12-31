"""PLAN-card-hunt G4's first row: the host's map identifier (nav/identify.py, as corpus.py's Namer calls it: one frame)
on the cut card picture K of the full-desktop recordings in the bank's card\\ folder - on K as it is, and on K made back
into BGR (`space.Card.to_bgr`, the way the card program names its map: live.py `Maps.picture`). One look every
`--every` seconds of each recording; a frame whose window is not seen is skipped.

    python tools/card_hunt/step4_identify.py [--every 10] [--out DIR] [REC ...]

-> OUT/identify.json: per recording, per way, the looks and what they named (map id -> count, None = no name), and the
map the recording's own log names (a `serve --card` recording logs its program's lines). Nothing is written in card\\.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "perc"))

import frames as fr                                                  # noqa: E402
from neuro.card.space import Card                                    # noqa: E402
from neuro.nav.identify import MapIdentifier                         # noqa: E402

CARD = Path(r"F:\dev\maple-corpus\card")


def logged_maps(run: Path) -> list:
    log = (run / "log.txt").read_text(encoding="utf-8", errors="replace") if (run / "log.txt").exists() else ""
    return sorted({int(m) for m in re.findall(r"map (?:recognised: )?(\d{6,9})", log)})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("recs", nargs="*")
    ap.add_argument("--every", type=float, default=10.0)
    ap.add_argument("--out", default=r"F:\dev\maple-corpus\work\card-hunt-plan\step4")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    ident = MapIdentifier.load(ROOT / "assets" / "mcw")
    cards = {p: Card(p, dev="cpu") for p in (0, 1)}
    recs = [Path(r) for r in a.recs] or sorted(p for p in CARD.iterdir() if p.is_dir())
    res = {}
    for run in recs:
        meta = json.loads((run / "video.json").read_text(encoding="utf-8"))
        if not meta.get("closed"):
            print(f"{run.name}: not closed (being written?) - skipped", flush=True)
            continue
        v = fr.Video(run)
        step = max(1, round(a.every * 60))
        idx = list(range(0, len(v), step)) or [0]
        got = {"k": Counter(), "bgr": Counter()}
        par = Counter()
        for i in idx:
            at = v.card.window(v.n[i])
            k = v.frame(i)
            if k is None or at is None:
                got["k"]["no window"] += 1
                got["bgr"]["no window"] += 1
                continue
            par[at[0] & 1] += 1
            got["k"][str(ident.identify([k]).map_id)] += 1
            got["bgr"][str(ident.identify([cards[at[0] & 1].to_bgr(k)]).map_id)] += 1
        v.close()
        res[run.name] = {"frames": len(v), "looks": len(idx), "parity": dict(par), "logged": logged_maps(run),
                         "k": dict(got["k"]), "bgr": dict(got["bgr"])}
        print(run.name, json.dumps(res[run.name]), flush=True)
    (out / "identify.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
