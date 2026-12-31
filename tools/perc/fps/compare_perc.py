"""fps30 part 1: the Perceiver at 60 vs at 30 frames a second, at the frames both runs share.

    python tools/perc/fps/compare_perc.py CAP [--a r60] [--b r30] [--json OUT.json]

A and B = two kept replays of CAP under F:/dev/maple-corpus/work/fps30/<CAP>/<name>/ (dump_rate.py), or `old` = the
capture's own kept replay work/<CAP>/track (read only). Compared at the frame numbers n both hold:
  scene camera C   found both / A only / B only; max(|dx|, |dy|) px where both found it (distribution, worst frames)
  cam_src          the old tracker's camera source, counted per side; frames where they differ
  our tag (me)     found both / one side; px difference; me_map difference
  fit sightings    per frame the fit's mobs (facts.fit): a sighting is matched in the other run by the same mob type
                   with feet within 2 px (and 6 px, beside it); share matched both ways, per-frame count differences
  world.py tracks  tools/perc/replay/compare.py compare() on the common frames (real / weak, track-frames found both
                   ways at 20 px, the same tracks up to GPU noise) + track counts over EACH WHOLE run
  the new tracker  (shadow rows, as the Perceiver ran it live) confirmed records seen on screen: found both ways
                   (same mob type, screen feet within 20 px)
"""
import argparse
import json
import pickle
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "replay"))
import compare as RC  # noqa: E402

FPS = Path(r"F:\dev\maple-corpus\work\fps30")
BANK = Path(r"F:\dev\maple-corpus\work")


def load_rows(cap, name):
    d = BANK / cap / "track" if name == "old" else FPS / cap / name
    m = json.loads((d / "meta.json").read_text(encoding="utf-8"))
    out = []
    for k in range(m["chunks"]):
        for r in pickle.loads((d / f"rows_{k:03d}.pkl").read_bytes()):
            f = r["facts"]
            out.append({"n": r["n"], "t": r["t"], "C": r["C"], "cam": r["cam"], "cam_src": r["cam_src"], "me": r["me"],
                        "me_map": r["me_map"], "mobs": r["mobs"] or [], "fit": f.get("fit") or [],
                        "fit_none": f.get("fit") is None, "meters": f.get("meters"), "shadow": r.get("shadow"), "explained": r.get("explained"),
                        "obs_ms": (r.get("ms") or {}).get("observe")})
    return m, out


def pct(v, ps=(50, 90, 99, 100)):
    v = np.asarray(v, float)
    return [round(float(np.percentile(v, p)), 2) for p in ps] if len(v) else None


def runs_of(ns, gap=1):
    """[(first n, last n, count)] of consecutive stretches in a sorted list of frame numbers (gap: the step)."""
    out = []
    for n in ns:
        if out and n - out[-1][1] <= gap:
            out[-1] = (out[-1][0], n, out[-1][2] + 1)
        else:
            out.append((n, n, 1))
    return sorted(out, key=lambda x: -x[2])


def fit_match(fa, fb, tol):
    """Sightings of fa with a same-type sighting of fb within tol px (feet), greedy nearest."""
    used, hit = set(), 0
    for m in fa:
        best = None
        for j, q in enumerate(fb):
            if j in used or q.get("type") != m.get("type"):
                continue
            d = max(abs(q["feet"][0] - m["feet"][0]), abs(q["feet"][1] - m["feet"][1]))
            if d <= tol and (best is None or d < best[0]):
                best = (d, j)
        if best is not None:
            used.add(best[1])
            hit += 1
    return hit


def shadow_found(ra, rb, tol=20.0):
    """New tracker (shadow rows): confirmed records on screen and sighted (src != none) on A's frame, found in B's
    confirmed records (same mob type, screen feet within tol)."""
    tot = [0, 0]
    miss_n = []
    for a, b in zip(ra, rb):
        if a["shadow"] is None or b["shadow"] is None:
            continue
        pool = [m for m in b["shadow"] if m["state"] != "tentative" and m["src"] != "none"]
        for m in a["shadow"]:
            if m["state"] == "tentative" or m["src"] == "none" or not (0 <= m["sx"] < 1366 and 0 <= m["sy"] < 700):
                continue
            tot[0] += 1
            ok = any(p["mob"] == m["mob"] and abs(p["sx"] - m["sx"]) <= tol and abs(p["sy"] - m["sy"]) <= tol for p in pool)
            tot[1] += ok
            if not ok:
                miss_n.append(a["n"])
    return tot, miss_n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cap")
    ap.add_argument("--a", default="r60")
    ap.add_argument("--b", default="r30")
    ap.add_argument("--json", default=None)
    a = ap.parse_args()
    ma, RA = load_rows(a.cap, a.a)
    mb, RB = load_rows(a.cap, a.b)
    common = sorted({r["n"] for r in RA} & {r["n"] for r in RB})
    A = {r["n"]: r for r in RA}
    B = {r["n"]: r for r in RB}
    ra, rb = [A[n] for n in common], [B[n] for n in common]
    out = {"cap": a.cap, "a": a.a, "b": a.b, "frames_a": len(RA), "frames_b": len(RB), "common": len(common),
           "meta_a": {k: ma.get(k) for k in ("code", "made", "no_cam", "observe_s", "frames")},
           "meta_b": {k: mb.get(k) for k in ("code", "made", "no_cam", "observe_s", "frames")}}
    print(f"{a.cap}: {a.a} {len(RA)} frames, {a.b} {len(RB)} frames, common {len(common)}")
    # ---- scene camera
    both = [(x, y) for x, y in zip(ra, rb) if x["C"] is not None and y["C"] is not None]
    only_a = [x["n"] for x, y in zip(ra, rb) if x["C"] is not None and y["C"] is None]
    only_b = [x["n"] for x, y in zip(ra, rb) if x["C"] is None and y["C"] is not None]
    none = sum(1 for x, y in zip(ra, rb) if x["C"] is None and y["C"] is None)
    dC = [(max(abs(x["C"][0] - y["C"][0]), abs(x["C"][1] - y["C"][1])), x["n"]) for x, y in both]
    dv = [d for d, _ in dC]
    out["camera"] = {"both": len(both), "a_only": len(only_a), "b_only": len(only_b), "neither": none,
                     "diff_px_p50_90_99_max": pct(dv), "diff_nonzero": sum(1 for d in dv if d > 0),
                     "diff_gt1": sum(1 for d in dv if d > 1), "worst": sorted(dC, reverse=True)[:10],
                     "a_only_runs": runs_of(only_a, 2)[:8], "b_only_runs": runs_of(only_b, 2)[:8],
                     "nocam_whole_a": sum(1 for r in RA if r["C"] is None),
                     "nocam_whole_b": sum(1 for r in RB if r["C"] is None)}
    print("camera:", json.dumps(out["camera"]))
    srcA, srcB = Counter(x["cam_src"] for x in ra), Counter(y["cam_src"] for y in rb)
    diff_src = [x["n"] for x, y in zip(ra, rb) if x["cam_src"] != y["cam_src"]]
    cam_d = [max(abs(x["cam"][0] - y["cam"][0]), abs(x["cam"][1] - y["cam"][1])) for x, y in zip(ra, rb)
             if x["cam"] and y["cam"]]
    out["cam_src"] = {"a": dict(srcA), "b": dict(srcB), "differ": len(diff_src), "differ_runs": runs_of(diff_src, 2)[:8],
                      "cam_diff_px_p50_90_99_max": pct(cam_d), "cam_diff_gt1": sum(1 for d in cam_d if d > 1)}
    print("cam_src:", json.dumps(out["cam_src"]))
    # ---- our tag
    me_b = [(x, y) for x, y in zip(ra, rb) if x["me"] and y["me"]]
    me_ao = [x["n"] for x, y in zip(ra, rb) if x["me"] and not y["me"]]
    me_bo = [x["n"] for x, y in zip(ra, rb) if not x["me"] and y["me"]]
    d_me = [max(abs(x["me"][0] - y["me"][0]), abs(x["me"][1] - y["me"][1])) for x, y in me_b]
    mm = [(x, y) for x, y in zip(ra, rb) if x["me_map"] and y["me_map"]]
    d_mm = [max(abs(x["me_map"][0] - y["me_map"][0]), abs(x["me_map"][1] - y["me_map"][1])) for x, y in mm]
    out["me"] = {"both": len(me_b), "a_only": len(me_ao), "b_only": len(me_bo),
                 "neither": sum(1 for x, y in zip(ra, rb) if not x["me"] and not y["me"]),
                 "diff_px_p50_90_99_max": pct(d_me), "diff_gt1": sum(1 for d in d_me if d > 1),
                 "a_only_runs": runs_of(me_ao, 2)[:8], "b_only_runs": runs_of(me_bo, 2)[:8],
                 "me_map_both": len(mm), "me_map_diff_p50_90_99_max": pct(d_mm),
                 "me_map_diff_gt2": sum(1 for d in d_mm if d > 2),
                 "me_map_a_only": sum(1 for x, y in zip(ra, rb) if x["me_map"] and not y["me_map"]),
                 "me_map_b_only": sum(1 for x, y in zip(ra, rb) if not x["me_map"] and y["me_map"]),
                 "found_whole_a": round(np.mean([bool(r["me"]) for r in RA]), 5),
                 "found_whole_b": round(np.mean([bool(r["me"]) for r in RB]), 5)}
    print("me:", json.dumps(out["me"]))
    # ---- fit
    fit = {}
    for tol in (0, 2, 6):
        na = sum(len(x["fit"]) for x in ra)
        nb = sum(len(y["fit"]) for y in rb)
        ha = sum(fit_match(x["fit"], y["fit"], tol) for x, y in zip(ra, rb))
        hb = sum(fit_match(y["fit"], x["fit"], tol) for x, y in zip(ra, rb))
        fit[f"tol{tol}"] = {"a_sightings": na, "a_in_b": ha, "b_sightings": nb, "b_in_a": hb,
                            "a_in_b_pct": round(100 * ha / max(1, na), 3), "b_in_a_pct": round(100 * hb / max(1, nb), 3)}
    dcount = [len(x["fit"]) - len(y["fit"]) for x, y in zip(ra, rb)]
    cnt = Counter(dcount)
    fit["count_diff_hist"] = {str(k): v for k, v in sorted(cnt.items())}
    fit["frames_count_differs"] = sum(v for k, v in cnt.items() if k != 0)
    fit["worst_frames"] = sorted(((abs(d), x["n"], d) for d, x in zip(dcount, ra) if d), reverse=True)[:10]
    fit["frames_differ_runs"] = runs_of([x["n"] for d, x in zip(dcount, ra) if d], 2)[:8]
    fit["fit_none_a"], fit["fit_none_b"] = sum(x["fit_none"] for x in ra), sum(y["fit_none"] for y in rb)
    out["fit"] = fit
    print("fit:", json.dumps(fit))
    # ---- the HP meters (FrameFacts.meters: (x, y, fill, w, cand)): matched by place within 2 px, fill equal within 0.01
    na = nb_ = ha = fill_eq = 0
    mdiff = []
    for x, y in zip(ra, rb):
        ma_, mb_ = x["meters"] or [], y["meters"] or []
        na += len(ma_)
        nb_ += len(mb_)
        used = set()
        for m in ma_:
            j = next((j for j, q in enumerate(mb_) if j not in used and abs(q[0] - m[0]) <= 2 and abs(q[1] - m[1]) <= 2), None)
            if j is None:
                mdiff.append(x["n"])
                continue
            used.add(j)
            ha += 1
            fill_eq += abs((mb_[j][2] or 0) - (m[2] or 0)) <= 0.01
    out["meters"] = {"a": na, "b": nb_, "a_in_b": ha, "fill_equal": fill_eq, "a_missing_runs": runs_of(mdiff, 2)[:8]}
    print("meters:", json.dumps(out["meters"]))
    # ---- world.py
    c = RC.compare(ra, rb, 20.0)
    out["world_common"] = {"frames": c["frames"], "same_frames": c["same_frames"], "identical": c["identical_frames"],
                           "a": c["a"], "b": c["b"], "a_in_b": c["a_in_b"]["total"], "b_in_a": c["b_in_a"]["total"],
                           "camera": c["camera"]}
    out["world_whole"] = {"a": RC.summary(RA), "b": RC.summary(RB)}
    worst = []
    for key in ("a_in_b", "b_in_a"):
        worst.append(sorted(((n - h, i, n, round(d["t0"], 1), round(d["t1"], 1)) for i, (n, h, d) in c[key]["per"].items()
                             if d["real"] and n - h >= 3), reverse=True)[:8])
    out["world_worst"] = worst
    print(RC.report(c, a.a, a.b))
    print("whole runs:", json.dumps(out["world_whole"]))
    # ---- new tracker (shadow)
    if ra and ra[0]["shadow"] is not None and rb[0]["shadow"] is not None:
        t1, m1 = shadow_found(ra, rb)
        t2, m2 = shadow_found(rb, ra)
        out["shadow"] = {"a_in_b": t1, "b_in_a": t2, "a_in_b_pct": round(100 * t1[1] / max(1, t1[0]), 3),
                         "b_in_a_pct": round(100 * t2[1] / max(1, t2[0]), 3),
                         "a_miss_runs": runs_of(m1, 2)[:8], "b_miss_runs": runs_of(m2, 2)[:8]}
        ida = {m["id"] for r in RA for m in (r["shadow"] or []) if m["state"] != "tentative"}
        idb = {m["id"] for r in RB for m in (r["shadow"] or []) if m["state"] != "tentative"}
        out["shadow"]["confirmed_ids_whole"] = [len(ida), len(idb)]
        print("shadow:", json.dumps(out["shadow"]))
    oa = [r["obs_ms"] for r in RA if r["obs_ms"] is not None]
    ob = [r["obs_ms"] for r in RB if r["obs_ms"] is not None]
    out["observe_ms_VOID_shared_gpu"] = {"a": pct(oa, (50, 90, 99)), "b": pct(ob, (50, 90, 99))}
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
