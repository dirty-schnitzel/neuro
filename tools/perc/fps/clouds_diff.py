"""bot-fps step 2: why the fit's sightings differ at 60 and at 30 on a weather-cloud capture (the camera, our tag and
the meters do not). Reads two kept replays (dump_rate.py) of CAP, read only:

    python tools/perc/fps/clouds_diff.py CAP [--a r60] [--b r30] [--frames 5684,5690,...] [--json OUT]

On the frames both hold:
  clouds     the followed clouds on screen (facts.clouds, by picture k + map place, ids aside): a frame's layer is the
             SAME when both runs hold the same (k, map x, map y, opacity) set; counted per frame, and the differing
             frames' runs. A cloud's opacity is fixed at its birth (clouds.py `_new`), its birth on the first frame
             past the find gap - so each rate can hold its own copy of one cloud
  fit        the frames whose fit sightings differ (type + feet exact, as compare_perc.py's tol0), and for each: is the
             cloud layer the same there, the unmatched sighting(s) with their numbers (seen / absent / covered /
             cloud / votes / opacity / n_inf), and the clouds that differ
"""
import argparse
import json
import pickle
from collections import Counter
from pathlib import Path

FPS = Path(r"F:\dev\maple-corpus\work\fps30")


def load(cap, name):
    d = FPS / cap / name
    m = json.loads((d / "meta.json").read_text(encoding="utf-8"))
    out = {}
    for k in range(m["chunks"]):
        for r in pickle.loads((d / f"rows_{k:03d}.pkl").read_bytes()):
            f = r["facts"]
            out[r["n"]] = {"t": r["t"], "clouds": f.get("clouds") or [], "fit": f.get("fit") or [],
                           "hints": f.get("fit_hints") or []}
    return out


def ckey(c, o=True):
    """(k, map x, map y[, opacity]) of a facts.clouds row (id, k, mx, my, vx, vy, o, seen, share, n)."""
    return (c[1], c[2], c[3], round(c[6], 3)) if o else (c[1], c[2], c[3])


def fkey(m):
    return (m["type"], tuple(m["feet"]))


def runs(ns):
    out, s = [], None
    for n in ns:
        if s is not None and n - p <= 2:
            p = n
            continue
        if s is not None:
            out.append((s, p))
        s = p = n
    if s is not None:
        out.append((s, p))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cap")
    ap.add_argument("--a", default="r60")
    ap.add_argument("--b", default="r30")
    ap.add_argument("--json", default="")
    a_name, b_name = (ap.parse_args().a, ap.parse_args().b)
    args = ap.parse_args()
    A, B = load(args.cap, a_name), load(args.cap, b_name)
    common = sorted(set(A) & set(B))
    same_layer, same_place = [], []
    diff_frames = []
    for n in common:
        ka = sorted(ckey(c) for c in A[n]["clouds"])
        kb = sorted(ckey(c) for c in B[n]["clouds"])
        same_layer.append(ka == kb)
        same_place.append(sorted(ckey(c, False) for c in A[n]["clouds"]) ==
                          sorted(ckey(c, False) for c in B[n]["clouds"]))
        fa, fb = Counter(map(fkey, A[n]["fit"])), Counter(map(fkey, B[n]["fit"]))
        if fa != fb:
            diff_frames.append(n)
    nl = sum(same_layer)
    np_ = sum(same_place)
    print(f"{args.cap}: {len(common)} common frames")
    print(f"clouds: the same layer (k, place, opacity) on {nl} ({100 * nl / len(common):.1f} %), the same places "
          f"(opacity aside) on {np_} ({100 * np_ / len(common):.1f} %)")
    lay_diff = [n for n, s in zip(common, same_layer) if not s]
    print(f"  layer differs on {len(lay_diff)} frames, runs: {runs(lay_diff)[:40]}")
    print(f"fit differs on {len(diff_frames)} frames; the cloud layer the same there: "
          f"{sum(same_layer[common.index(n)] for n in diff_frames)} of {len(diff_frames)}")
    rep = []
    for n in diff_frames:
        fa, fb = Counter(map(fkey, A[n]["fit"])), Counter(map(fkey, B[n]["fit"]))
        only_a = [m for m in A[n]["fit"] if fa[fkey(m)] > fb.get(fkey(m), 0)]
        only_b = [m for m in B[n]["fit"] if fb[fkey(m)] > fa.get(fkey(m), 0)]
        ca = {ckey(c) for c in A[n]["clouds"]}
        cb = {ckey(c) for c in B[n]["clouds"]}
        keys = ("type", "pose", "facing", "feet", "opacity", "seen", "absent", "covered", "cloud", "n_cloud", "votes",
                "n_inf")
        row = {"n": n, "t": A[n]["t"], "layer_same": ca == cb,
               "only_" + a_name: [{k: m.get(k) for k in keys} for m in only_a],
               "only_" + b_name: [{k: m.get(k) for k in keys} for m in only_b],
               "clouds_only_" + a_name: sorted(ca - cb), "clouds_only_" + b_name: sorted(cb - ca),
               "clouds_" + a_name: [list(c) for c in A[n]["clouds"]], "clouds_" + b_name: [list(c) for c in B[n]["clouds"]]}
        rep.append(row)
        print(f"\nframe {n} (t {A[n]['t']:.2f}): layer same {ca == cb}")
        for m in only_a:
            print(f"  only {a_name}: " + ", ".join(f"{k} {m.get(k)}" for k in keys))
        for m in only_b:
            print(f"  only {b_name}: " + ", ".join(f"{k} {m.get(k)}" for k in keys))
        print(f"  clouds only {a_name}: {sorted(ca - cb)}")
        print(f"  clouds only {b_name}: {sorted(cb - ca)}")
    if args.json:
        Path(args.json).write_text(json.dumps({"common": len(common), "layer_same": nl, "place_same": np_,
                                               "layer_diff_runs": runs(lay_diff), "fit_diff": rep}, indent=1),
                                   encoding="utf-8")


if __name__ == "__main__":
    main()
