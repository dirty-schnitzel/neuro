"""fps30 part 2, the labelled (by-eye) gate rows at one rate, on all labelled frames or on those the 30 run holds.

    python tools/perc/fps/grade_labels.py RATE --subset all|r30 --caps CAP [CAP ...]

RATE: whose rows are graded (fps30/grade/<RATE>/step3|4a|4b|5, part2.py's outputs). --subset r30: every label file is
copied with only the frames the r30 kept replay holds (fps30/labels_r30/<cap>/labels/L*.json) and the graders read
the copies - so the 60 run graded with --subset r30 is the fair pair of the 30 run. --caps: the captures whose rows
exist at RATE (labels of other captures are left out).
Graders (unchanged, imported; their label directory redirected): replay_mobs.cmd_labels (L1 mobs, L2, L3, L8),
replay_players.cmd_l5 (L5: the 30-minute capture only) and cmd_us (L1 us, our feet known, SelfState), replay_drops
.cmd_l6 (L6), and a copy of replay_events.cmd_l4 (L4) whose only change is the camera read from the r60 kept replay
(an L4 case is an event at a time; at 30 its label frame may not exist, its event does).
"""
import argparse
import glob as G
import json
import pickle
from collections import Counter
from pathlib import Path

import common

LAB = Path(r"F:\dev\maple-corpus\labels")


def subset_labels(caps, rate_rows) -> Path:
    d = common.FPS / "labels_r30"
    for cap in caps:
        keep = rate_rows(cap)
        src = LAB / cap / "labels"
        if not src.exists():
            continue
        dst = d / cap / "labels"
        dst.mkdir(parents=True, exist_ok=True)
        for p in src.glob("L*.json"):
            j = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(j.get("frames"), dict):
                j["frames"] = {k: v for k, v in j["frames"].items() if int(k) in keep}
            (dst / p.name).write_text(json.dumps(j), encoding="utf-8")
    return d


def l4(caps, labdir, events_path, cam_of):
    import oldpickle
    tot, agree, rows, bad = 0, 0, Counter(), []
    for cap in [c for c in caps if (labdir / c / "labels" / "L4.json").exists()]:
        lab = json.loads((labdir / cap / "labels" / "L4.json").read_text(encoding="utf-8"))["frames"]
        res = oldpickle.loads(events_path(cap).read_bytes())
        W = res["witnesses"]
        cams = cam_of(cap)
        for n, v in lab.items():
            hb = v["hit_begin"]
            who = hb["who"]
            if who not in ("us", "other"):
                rows["? (not graded)"] += 1
                continue
            C = cams[int(n)]
            m = v["mobs"][0]
            fx = m["feet"][0] + C[0]
            cand = [(abs(r.t - hb["t"]), r, by) for r, by, c in W if r.kind in ("hit", "die") and abs(r.t - hb["t"]) <= 0.12]
            best = None
            for _, r, by in sorted(cand, key=lambda x: x[0]):
                if abs(r.x - fx) <= 40 or r.kind == "die":
                    best = (r, by)
                    break
            tot += 1
            if best is None:
                rows["no witness found"] += 1
                bad.append((cap, n, who, None))
                continue
            got = "us" if best[1] == "us" else "other" if best[1] == "another" else "?"
            agree += got == who
            rows["agree" if got == who else f"label {who}, events {got}"] += 1
            if got != who:
                bad.append((cap, n, who, best[1]))
    print(f"L4 (answered cases): {agree} of {tot} = {agree / max(1, tot):.1%} (>= 95 %); {dict(rows)}")
    for b in bad:
        print("   ", b)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rate")
    ap.add_argument("--subset", default="all", choices=("all", "r30"))
    ap.add_argument("--caps", nargs="+", required=True)
    a = ap.parse_args()
    common.redirect(step=1)
    import dump

    def rows_n(kept):
        def f(cap):
            old = dump.KEPT
            dump.KEPT = kept
            try:
                return {r["n"] for r in dump.rows(cap)}
            finally:
                dump.KEPT = old
        return f

    labdir = subset_labels(a.caps, rows_n("r30")) if a.subset == "r30" else LAB
    caps = set(a.caps)
    orig_glob = G.glob

    def glob(pat, *x, **k):              # the label files of the captures graded, in the chosen label directory
        out = orig_glob(pat.replace(str(LAB), str(labdir)), *x, **k)
        return [p for p in out if Path(p).parent.parent.name in caps]
    G.glob = glob
    dump.KEPT = a.rate
    R = common.FPS / common.GRADE / a.rate
    import replay_mobs
    replay_mobs.OUT = R / "step3"
    print(f"==== {a.rate}, labels {a.subset} ({labdir}), captures {sorted(caps)}")
    replay_mobs.cmd_labels(None)
    import replay_players as RP
    RP.OUT, RP.LABELS = R / "step4b", labdir
    RP.L5_CAPS = [c for c in RP.L5_CAPS if c in caps]
    if RP.L5_CAPS:
        RP.cmd_l5()
    RP.cmd_us([c for c in a.caps if (R / "step4b" / f"{c.replace('#', '_')}.pkl").exists() or True])
    import replay_drops as RD
    RD.OUT = R / "step4a"
    RD.cmd_l6(False, None)
    import replay_events as RE
    RE.OUT = R / "step5"

    def cam_of(cap):
        old = dump.KEPT
        dump.KEPT = "r60"
        try:
            return {r["n"]: r["C"] for r in dump.rows(cap)}
        finally:
            dump.KEPT = old
    l4(a.caps, labdir, lambda c: RE.path(c, "events"), cam_of)


if __name__ == "__main__":
    main()
