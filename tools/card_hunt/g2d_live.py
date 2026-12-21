"""PLAN-card-hunt step 2d, gate G2d's live rows, read from one recording `neuro play` made (the bank's card\\<date>_card)
and the program's folder (runs/card_hunt). Reads only.

    python tools/card_hunt/g2d_live.py REC [--out runs/card_hunt] [--json FILE] [--no-readback]

  encoder    frames.jsonl numbered 0.. without a gap; frames dropped by the encoder (video.json / numbers.json); the card's
             beat (missing frames)
  late       the Pacer's late ticks (a tick past its slot: "late ticks X of Y" in each run's log.txt) of every run of the
             program - observing runs and hunts - that lay inside the recording, and the share over them (the gate: <= 5 %)
  board      board.jsonl of the program that made it (the one whose time span holds the recording): hands.check_board -
             overlaps, stale keys, a key down after a switch before its all-up (the gate: 0 overlaps)
  readback   every frame of the video decoded = its CRC taken as it arrived (tools/perc/card/step1.py's check)
  keys       keys.jsonl's downs by owner (the gate: the bot's and the user's both there); F5 / F6 never in it (they never
             reach the game) and the program's own lines in the recording's log
  facts      session.json: labels (`bot` when a hunt ran), hunts, Control periods, the owners, the Lie Detector
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "perc"))
from neuro.card.hands import check_board  # noqa: E402


def lines(p: Path) -> list:
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def readback(rec: Path) -> dict:
    """Every frame decoded against crc.npy (step1.py's way)."""
    import zlib

    import numpy as np

    import frames as fr
    crc = np.load(rec / "crc.npy")
    fl = lines(rec / "frames.jsonl")
    want = [int(c) for c, r in zip(crc, fl) if not r.get("drop")]
    v = fr.Video(rec)
    bad = [i for i in range(len(want)) if (f := v.raw(i)) is None or zlib.crc32(f) != want[i]]
    v.close()
    return {"frames": len(want), "bad": len(bad), "first_bad": bad[:5]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rec", type=Path)
    ap.add_argument("--out", type=Path, default=ROOT / "runs" / "card_hunt")
    ap.add_argument("--json", type=Path)
    ap.add_argument("--no-readback", action="store_true")
    a = ap.parse_args()
    rec, out = a.rec, a.out
    nums = json.loads((rec / "numbers.json").read_text(encoding="utf-8"))
    ses = json.loads((rec / "session.json").read_text(encoding="utf-8"))
    fl = lines(rec / "frames.jsonl")
    t0 = nums["t0"]                                          # perf_counter at the recording's t = 0
    t1 = t0 + (fl[-1]["t"] if fl else 0.0)
    rep = {"rec": str(rec), "seconds": round(t1 - t0, 1)}
    rep["encoder"] = {"frames": len(fl), "contiguous": [r["n"] for r in fl] == list(range(len(fl))),
                      "dropped": nums["video"]["dropped"], "queue_max": nums["video"]["queue_max"],
                      "error": nums["video"]["error"], "missing": nums["beat"].get("missing"),
                      "fps": round(nums["beat"].get("fps", 0), 3)}
    # the runs inside the recording: their t0_perf (numbers.json) and length
    runs = []
    for d in sorted(out.glob("*_card_*")):
        nj = d / "numbers.json"
        if not d.is_dir() or not nj.exists():
            continue
        n = json.loads(nj.read_text(encoding="utf-8"))
        a0 = n.get("t0_perf")
        if a0 is None:
            continue
        log = (d / "log.txt").read_text(encoding="utf-8", errors="replace") if (d / "log.txt").exists() else ""
        ts = [float(m) for m in re.findall(r"^\s*([\d.]+)s ", log, re.M)]
        end = a0 + (max(ts) if ts else n.get("seconds", 0))
        if end < t0 or a0 > t1:
            continue
        late = re.findall(r"late ticks (\d+) of (\d+)", log)
        runs.append({"run": d.name, "from": round(a0 - t0, 1), "to": round(end - t0, 1), "inside": a0 >= t0 - 0.5 and end <= t1 + 0.5,
                     "late": [int(x) for x in late[-1]] if late else None, "status": n.get("status")})
    lt = [r["late"] for r in runs if r["late"]]
    rep["late"] = {"runs": runs, "late": sum(x[0] for x in lt), "ticks": sum(x[1] for x in lt),
                   "share_pct": round(100 * sum(x[0] for x in lt) / max(1, sum(x[1] for x in lt)), 2)}
    # board.jsonl: the program's whose lines span the recording
    boards = []
    for b in sorted(out.glob("*_board.jsonl")):
        bl = lines(b)
        ts = [r["t"] for r in bl if "t" in r]
        if ts and min(ts) <= t0 and max(ts) >= t1 - 1:
            got = check_board(bl)
            inside = [r for r in bl if t0 <= r.get("t", 0) <= t1]
            boards.append({"board": b.name, "ok": got["ok"], "overlaps": len(got["overlaps"]), "stale": len(got["stale"]),
                           "no_all_up": len(got["no_all_up"]), "switches_in_rec": sum("switch" in r for r in inside),
                           "refused": sum(r.get("board") == "refused" for r in bl),
                           "deadman": sum(r.get("board") == "deadman" for r in bl), "held_at_end": got["held_at_end"]})
    rep["board"] = boards
    kl = lines(rec / "keys.jsonl")
    downs = {}
    for r in kl:
        if r["down"]:
            downs.setdefault(r["owner"], {}).setdefault(r["key"], 0)
            downs[r["owner"]][r["key"]] += 1
    rep["keys"] = {"lines": len(kl), "downs": downs, "f5_f6_in_keys": sum(r["key"] in ("f5", "f6") for r in kl)}
    reclog = (rec / "log.txt").read_text(encoding="utf-8", errors="replace")
    rep["program_lines"] = [x.strip() for x in reclog.splitlines() if re.search(r"F5|F6|Rec stop|Record|recording", x)][:20]
    rep["facts"] = {k: ses.get(k) for k in ("labels", "hunts", "controls", "lie", "owners", "ended")}
    if not a.no_readback:
        rep["readback"] = readback(rec)
    s = json.dumps(rep, indent=1, default=str)
    print(s)
    if a.json:
        a.json.write_text(s, encoding="utf-8")


if __name__ == "__main__":
    main()
