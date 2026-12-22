"""G4's parity row: the card perceiver's facts on the filed cut (the stay's K, read back) against its facts on the whole
desktop frame (the original recording's bytes, `perceiver.cut` at the window's place, as the card program feeds it live),
for a recording whose window is on an even column and one on an odd column. Two fresh CardPerceivers of the stay's map and
the window's parity, the same frames at 30 looks a second; every Observation compared field by field (asdict), the
perceiver's own times (`parts`, `ms`) left out. Run it before the original is deleted.

    python tools/card_hunt/step4_parity.py ORIGINAL STAY [--seconds 20] [--character Neuralz] [--out FILE]
      ORIGINAL  the whole-desktop recording (the bank's card\\<name>)    STAY  its filed stay: SESSION#K
-> one line per pair, and OUT (json): looks, looks equal, the first differences.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "perc"))

import frames as fr                                                  # noqa: E402

SKIP = {"parts", "ms", "took", "timings"}


def strip(x):
    if isinstance(x, dict):
        return {k: strip(v) for k, v in x.items() if k not in SKIP}
    if isinstance(x, (list, tuple)):
        return [strip(v) for v in x]
    if hasattr(x, "tolist"):
        return x.tolist()
    return x


def diff(a, b, path=""):
    if type(a) is not type(b):
        return [f"{path}: {a!r} != {b!r}"]
    if isinstance(a, dict):
        return [d for k in sorted(set(a) | set(b)) for d in diff(a.get(k), b.get(k), f"{path}.{k}")]
    if isinstance(a, list):
        if len(a) != len(b):
            return [f"{path}: {len(a)} items != {len(b)}"]
        return [d for i, (x, y) in enumerate(zip(a, b)) for d in diff(x, y, f"{path}[{i}]")]
    return [] if a == b else [f"{path}: {a!r} != {b!r}"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("original")
    ap.add_argument("stay")
    ap.add_argument("--seconds", type=float, default=20.0)
    ap.add_argument("--character", default="Neuralz")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    from neuro.config import Config
    from neuro.profile import set_active
    from neuro.card.live import Maps
    from neuro.card.perceiver import cut
    set_active(a.character)
    c = fr.clip(a.stay, card=True, holdout=True, tool="step4_parity.py")
    rows = [json.loads(x) for x in (c.run / "frames.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    rows = [r for r in rows if not r.get("drop")]
    sys.path.insert(0, str(ROOT / "tools" / "data"))
    import corpus
    ses = json.loads((corpus.root() / "sessions" / c.seg["session"] / "session.json").read_text(encoding="utf-8"))
    first = (ses.get("refiled_from") or {}).get("frames", [0])[0]  # the original's frame of the piece's frame 0
    orig = fr.Video(Path(a.original))
    at = tuple(rows[0]["at"])
    maps = Maps(Config(), lambda m: None)
    pa, why = maps.perceiver(c.map_id, at[0] & 1)
    pb, _ = maps.perceiver(c.map_id, at[0] & 1)
    if pa is None:
        raise SystemExit(f"no perceiver: {why}")
    stay = fr.Video(c.run)
    n_looks, same, firsts, seen = 0, 0, [], {"me": 0, "mobs": 0, "cam": 0}
    try:
        for i in range(0, len(rows), 2):                            # 30 looks a second, in order
            r = rows[i]
            if r["t"] - rows[0]["t"] > a.seconds:
                break
            if tuple(r["at"]) != at:
                continue
            raw = orig.raw(orig.at[first + r["n"]])
            k = stay.frame(i)
            oa = strip(asdict(pa.observe(cut(raw, *at), r["t"])))
            ob = strip(asdict(pb.observe(k, r["t"])))
            n_looks += 1
            seen["me"] += oa.get("me") is not None
            seen["cam"] += oa.get("cam") is not None
            seen["mobs"] += len(oa.get("mobs") or [])
            d = diff(oa, ob)
            same += not d
            if d and len(firsts) < 10:
                firsts.append({"look": n_looks, "frame": r["n"], "diffs": d[:5]})
    finally:
        orig.close()
        stay.close()
    res = {"original": Path(a.original).name, "stay": c.name, "at": at, "parity": "odd" if at[0] & 1 else "even",
           "map": c.map_id, "looks": n_looks, "equal": same, "seen": seen, "first_differences": firsts}
    print(json.dumps(res))
    if a.out:
        p = Path(a.out)
        old = json.loads(p.read_text(encoding="utf-8")) if p.exists() else []
        p.write_text(json.dumps(old + [res], indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
