"""PLAN-card-hunt step 4, C11's answer 3 (the user, 2026-12-22: "cut them and file them and delete if filed properly"): a
capture card recording of the WHOLE desktop (`record --card` / the card program's Record before step 4) cut to the game
window and filed into the bank like a recording made today, its original deleted only once every frame filed is proven.

    python tools/card_hunt/refile_card.py REC [REC ...] [--work DIR] [--unknown] [--delete] [--dry]   (WORK: refile.json)

Per recording REC (video.json kind "card" of 1920x1080, closed):
 1. its frames read in order (the lossless 4:2:2 files, neuro/card/record.py Tape) - each one's CRC checked against the
    recording's own crc.npy (what the card sent) - and cut where its window.jsonl places the window, by the one writer
    (record.CutVideo: K, `at`, a short loss cut at the last place) into incoming/<date_time of its first frame>_card - a
    recording as the card program writes one now, cut at its loading screens - in the bank's incoming/, so filing moves its
    files (no second copy: the space it needs is the original's and one copy). A loss over Perception.rec_lost_s (5 s) ends a piece; the rest is the
    next piece (the user: "20261222_002159_card: two, before and after the Cash Shop"). Frames before the window was first
    found, and those of a loss over 5 s, are not filed (no window to cut). session.json (+ `refiled_from`, the hunts' and
    Control's times moved to the piece's clock), keys.jsonl (the piece's time), log.txt go along.
 2. `corpus.py add` files each piece (`--unknown`: its stretches nobody could name too: the minimap covered or closed).
 3. the proof: every frame of every stay of the piece decoded in order; its CRC = the CRC of `space.k_of` of the
    original's frame (the piece's crc.npy, by frame n) - and every frame of the piece is in a stay.
 4. when 1-3 hold for every piece, a piece filing left behind is deleted, and with `--delete` the original.
-> WORK/refile.json: per recording its pieces, frames cut / not filed (why), the stays, the proof, deleted or not.
`--dry`: step 1 only, and `add --dry` on each piece.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
import zlib
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "perc"))
sys.path.insert(0, str(ROOT / "tools" / "data"))

import corpus                                                        # noqa: E402
import frames as fr                                                  # noqa: E402
from neuro.card.record import CutVideo, yuyv_of                      # noqa: E402
from neuro.config import Perception                                  # noqa: E402

WORK = Path(r"F:\dev\maple-corpus\work\card-refile")


def originals(run: Path):
    """(video frame index, frames.jsonl n, t, the card's YUYV frame) of every frame in the files, in order."""
    import av
    meta = json.loads((run / "video.json").read_text(encoding="utf-8"))
    rows = [json.loads(x) for x in (run / "frames.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    rows = [r for r in rows if not r.get("drop")][:meta["frames"]]
    k = 0
    for c in range(meta.get("chunks") or len(list(run.glob("frames_*.mkv")))):
        with av.open(str(run / (meta.get("pattern", "frames_%04d.mkv") % c))) as box:
            for f in box.decode(video=0):
                if k >= len(rows):
                    return
                yield k, rows[k]["n"], rows[k]["t"], yuyv_of(f)
                k += 1


def shift_facts(facts: dict, t0: float, t1: float, src: str, first: int, last: int) -> dict:
    """The original's session.json for a piece from t0 to t1 (its clock): the epoch moved, the spans moved and kept
    where they overlap it."""
    d = dict(facts)
    if d.get("epoch"):
        d["epoch"] = d["epoch"] + t0

    def span(a, b):
        b = t1 if b is None else b
        return None if b < t0 or a > t1 else [round(max(a, t0) - t0, 3), round(min(b, t1) - t0, 3)]
    for key in ("controls", "lie"):
        if d.get(key):
            d[key] = [s for s in (span(*x) for x in d[key]) if s]
    if d.get("hunts"):
        d["hunts"] = [{**h, "t": s} for h in d["hunts"] if (s := span(*h["t"]))]
    if d.get("owners"):
        d["owners"] = [[round(t - t0, 3), o, w] for t, o, w in d["owners"] if t0 <= t <= t1]
    d["refiled_from"] = {"recording": src, "frames": [first, last], "t": [round(t0, 4), round(t1, 4)],
                         "by": "tools/card_hunt/refile_card.py (PLAN-card-hunt step 4: the whole desktop cut to the "
                               "game window)"}
    return d


def cut_recording(run: Path, pieces_to: Path, say) -> dict:
    """Step 1: the pieces of one whole-desktop recording -> {pieces: [...], not_filed: {...}, crc_bad}."""
    lost_s = Perception().rec_lost_s
    facts = json.loads((run / "session.json").read_text(encoding="utf-8")) if (run / "session.json").exists() else {}
    epoch = facts.get("epoch") or datetime.strptime(run.name[:15], "%Y%m%d_%H%M%S").timestamp()
    places = [json.loads(x) for x in (run / "window.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    crc_old = np.load(run / "crc.npy") if (run / "crc.npy").exists() else None
    keys = corpus._keys(run)
    out = {"recording": run.name, "pieces": [], "not_filed": {"before the window was found": 0, "a loss over 5 s": 0},
           "crc_checked": 0, "crc_bad": 0}
    j, at, since, piece = 0, None, None, None

    def close(p):
        p["video"].close()
        first, last, t0, t1 = p["first"], p["last"], p["t0"], p["t1"]
        d = shift_facts(facts, t0, t1, run.name, first, last)
        (p["dir"] / "session.json").write_text(json.dumps(d, indent=1), encoding="utf-8")
        (p["dir"] / "keys.jsonl").write_text("".join(
            json.dumps({**k, "t": round(k["t"] - t0, 4)}) + "\n" for k, _ in keys if t0 <= k.get("t", -1) <= t1),
            encoding="utf-8")
        if (run / "log.txt").exists():
            shutil.copy2(run / "log.txt", p["dir"] / "log.txt")
        m = json.loads((p["dir"] / "video.json").read_text(encoding="utf-8"))
        out["pieces"].append({"dir": str(p["dir"]), "frames": [first, last], "t": [t0, t1], "n": m["frames"],
                              "dropped": m["dropped"], "error": m["error"]})
        say(f"  piece {p['dir'].name}: original frames {first}..{last} ({t1 - t0:.1f} s), {m['frames']} cut, "
            f"dropped {m['dropped']}" + (f", ERROR {m['error']}" if m["error"] else ""))

    for k, n, t, raw in originals(run):
        if crc_old is not None and k < len(crc_old):
            out["crc_checked"] += 1
            out["crc_bad"] += int(zlib.crc32(raw) != crc_old[k])
        while j < len(places) and places[j]["n"] <= n:
            p_ = places[j]
            if p_.get("lost"):
                since = p_["t"] if since is None else since
            else:
                at, since = (p_["x"], p_["y"]), None
            if piece is not None:
                piece["video"].place(p_["t"] - piece["t0"], None if p_.get("lost") else at)
            j += 1
        if at is None:
            out["not_filed"]["before the window was found"] += 1
            continue
        if since is not None and t - since > lost_s:
            if piece is not None:
                close(piece)
                piece = None
            out["not_filed"]["a loss over 5 s"] += 1
            continue
        if piece is None:
            start = datetime.fromtimestamp(epoch) + timedelta(seconds=t)
            d = pieces_to / f"{start:%Y%m%d_%H%M%S}_card"
            if d.exists():
                shutil.rmtree(d)
            piece = {"dir": d, "first": n, "last": n, "t0": t, "t1": t,
                     "video": CutVideo(d, note={"by": "tools/card_hunt/refile_card.py", "from": run.name})}
            piece["video"].wait = True
            piece["video"].place(0.0, at)
            if since is not None:
                piece["video"].place(0.0, None)
        if not piece["video"].cut(t - piece["t0"], raw):
            raise SystemExit(f"{run.name}: the writer ended a piece at frame {n}: {piece['video'].why}")
        piece["last"], piece["t1"] = n, t
    if piece is not None:
        close(piece)
    return out


def proof(crc, lines: list) -> dict:
    """Step 3: every stay's frames decoded in order against the piece's crc.npy (by frames.jsonl n)."""
    got = {"stays": [l["seg"] for l in lines], "frames": 0, "bad": 0}
    for l in lines:
        d = corpus.stay_dir(l)
        rows = [json.loads(x) for x in (d / "frames.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
        rows = [r for r in rows if not r.get("drop")]
        v = fr.Video(d)
        try:
            for i, r in enumerate(rows):                          # (in order: no jump)
                f = v.frame(i)
                got["frames"] += 1
                got["bad"] += int(f is None or zlib.crc32(np.ascontiguousarray(f)) != crc[r["n"]])
        finally:
            v.close()
    got["all"] = got["frames"] == len(crc) and sum(l["n_file"] for l in lines) == len(crc)
    return got


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("recs", nargs="+")
    ap.add_argument("--work", default=str(WORK))
    ap.add_argument("--unknown", action="store_true")
    ap.add_argument("--delete", action="store_true")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    work = Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    report_path = work / "refile.json"
    report = json.loads(report_path.read_text(encoding="utf-8")) if report_path.exists() else {}
    for rec in map(Path, a.recs):
        meta = json.loads((rec / "video.json").read_text(encoding="utf-8"))
        if meta.get("kind") != "card" or meta.get("picture") == "K" or not meta.get("closed"):
            print(f"{rec.name}: not a closed whole-desktop card recording - left alone", flush=True)
            continue
        t0 = time.perf_counter()
        print(f"{rec.name}: cutting {meta['frames']} frames", flush=True)
        r = cut_recording(rec, corpus.root() / "incoming", lambda m: print(m, flush=True))
        r["cut_s"] = round(time.perf_counter() - t0, 1)
        ok = r["crc_bad"] == 0 and all(p["dropped"] == 0 and not p["error"] for p in r["pieces"])
        for p in r["pieces"]:
            d = Path(p["dir"])
            crc = np.load(d / "crc.npy")                         # (filing moves the piece's files and removes it)
            try:
                lines = [l for l in corpus.load() if l["session"] == d.name]     # (filed by an earlier run: proven again)
                if lines:
                    print(f"  {d.name}: filed already ({len(lines)} stays) - proven again", flush=True)
                else:
                    lines = corpus.add(d, dry=a.dry, unknown=a.unknown, say=lambda m: print(m, flush=True))
            except corpus.Problem as e:
                p["filed"], ok = f"NOT FILED: {e}", False
                print(f"  {d.name}: NOT FILED: {e}", flush=True)
                continue
            if a.dry:
                p["filed"] = "dry"
                continue
            p["filed"] = [l["path"] for l in lines]
            p["proof"] = proof(crc, lines)
            ok = ok and p["proof"]["bad"] == 0 and p["proof"]["all"]
            print(f"  {d.name}: {p['proof']['frames']} filed frames read back, {p['proof']['bad']} differ from "
                  f"k_of of the original's frame; every frame in a stay: {p['proof']['all']}", flush=True)
        r["proper"] = bool(ok and r["pieces"] and not a.dry)
        r["deleted"] = False
        if r["proper"]:                                          # (the pieces are copies on the way: the stays hold them)
            for p in r["pieces"]:
                if Path(p["dir"]).exists():
                    corpus._remove(Path(p["dir"]))
        if a.delete and r["proper"]:
            corpus._remove(rec)
            r["deleted"] = True
        print(f"{rec.name}: {'filed properly' if r['proper'] else 'NOT filed properly'}"
              + (" - the original deleted" if r["deleted"] else " - the original stays") + f"; not filed: "
              f"{r['not_filed']}; the original's CRC {r['crc_checked'] - r['crc_bad']} of {r['crc_checked']}",
              flush=True)
        report[rec.name] = r
        report_path.write_text(json.dumps(report, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
