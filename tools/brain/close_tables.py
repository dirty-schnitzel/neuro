"""PLAN-utility 2b-1: THE TABLES of the close-range recording (Q1-Q5, Q7) from OUT/casts.json (close_casts.py).
No GPU, no video.

    python tools/brain/close_tables.py          -> printed; OUT/tables.json

GROUPS of casts (close_casts.py's kinds): "ground" = ground + held (from the ground, no jump key); "chord" = the jump key
0-0.30 s AFTER the attack key (chord-attack-first) and the jump presses that never took off ("jump no take-off": our
feet never rose 12 px) - both cast from the ground; the three jump-shots apart (in place / moving / backward).
OUTCOMES (close_casts.py): hit, miss (a red MISS), over (MP spent, nothing drawn on any mob), punch (no MP step, a
number), nothing-np (no MP step, nothing drawn).
BANDS: the target's EDGE GAP g (px; < 0 its body all behind us, 0 our x inside its body, > 0 all in front) and,
apart, its CENTRE cx in front (px; < 0 behind).
Q2/Q3 boundaries: for a variable v and the casts of one group, every threshold between two sorted values is tried as
"outcome A when v <= thr" and the number of casts on the wrong side counted (the best one printed with its errors and
the nearest cases on each side).
Q7: on the casts with the target within 60 px (edge gap) or overlapping us: the frames' verdict (a number drawn on
it: hit / punch) against the tracker's (events.py gave a witness of this cast, or any witness on the target 0.15-1.3 s
after the key-down).
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import close_lib as L  # noqa: E402

OUTS = ("hit", "miss", "over", "punch", "nothing-np")
GAP_BANDS = [(-1e9, -0.5, "behind"), (-0.5, 0.5, "inside"), (0.5, 30, "1-30"), (30, 60, "31-60"), (60, 100, "61-100"),
             (100, 150, "101-150"), (150, 200, "151-200"), (200, 250, "201-250"), (250, 300, "251-300"),
             (300, 330, "301-330"), (330, 1e9, ">330")]
CX_BANDS = [(-1e9, -30, "<-30"), (-30, 0, "-30..0"), (0, 30, "0-30"), (30, 45, "30-45"), (45, 60, "45-60"),
            (60, 100, "60-100"), (100, 150, "100-150"), (150, 200, "150-200"), (200, 300, "200-300"),
            (300, 1e9, ">300")]


def group(r):
    k = r["kind"]
    if k in ("ground", "held"):
        return "ground"
    if k in ("chord-attack-first", "jump no take-off"):
        return "chord"
    return k


def band(v, bands):
    for lo, hi, name in bands:
        if lo < v <= hi:
            return name
    return "?"


def table(rows, key, bands, title):
    out = {}
    print(f"\n{title}")
    print(f"  {'band':>9s} " + " ".join(f"{o:>10s}" for o in OUTS) + "      n")
    for lo, hi, name in bands:
        c = Counter(r["outcome"] for r in rows if r.get("target") and band(r["target"][key], bands) == name)
        if not c:
            continue
        out[name] = dict(c)
        print(f"  {name:>9s} " + " ".join(f"{c.get(o, 0):>10d}" for o in OUTS) + f"  {sum(c.values()):5d}")
    return out


def boundary(rows, var, a_out, b_out, label):
    """The best single threshold separating outcome set a_out (v <= thr) from b_out (v > thr) on variable var."""
    pts = sorted((r["target"][var] if var in r["target"] else r[var], r["outcome"] in a_out, r["t"])
                 for r in rows if r.get("target") and r["outcome"] in a_out + b_out)
    if len(pts) < 2:
        return None
    best = None
    vals = sorted({p[0] for p in pts})
    cands = [vals[0] - 1] + [(vals[i] + vals[i + 1]) / 2 for i in range(len(vals) - 1)] + [vals[-1] + 1]
    for thr in cands:
        err = sum(1 for v, isa, _ in pts if (v <= thr) != isa)
        if best is None or err < best[0]:
            best = (err, thr)
    err, thr = best
    a_side = [p for p in pts if p[1]]
    b_side = [p for p in pts if not p[1]]
    res = {"var": var, "thr": thr, "errors": err, "n": len(pts), "a": list(a_out), "b": list(b_out),
           "a_max": max(p[0] for p in a_side) if a_side else None, "b_min": min(p[0] for p in b_side) if b_side else None,
           "wrong": [[p[2], p[0], "a" if p[1] else "b"] for p in pts if (p[0] <= thr) != p[1]]}
    print(f"  {label}: {var} <= {thr:.1f} -> {'/'.join(a_out)}; errors {err} of {len(pts)}; {'/'.join(a_out)} max "
          f"{res['a_max']}, {'/'.join(b_out)} min {res['b_min']}; wrong {res['wrong']}")
    return res


def main():
    d = json.loads((L.OUT / "casts.json").read_text(encoding="utf-8"))
    rows = d["casts"]
    T = {}
    print(f"{len(rows)} casts; groups {dict(Counter(group(r) for r in rows))}; outcomes "
          f"{dict(Counter(r['outcome'] for r in rows))}")
    print("by group x outcome:", {g: dict(Counter(r['outcome'] for r in rows if group(r) == g))
                                  for g in sorted({group(r) for r in rows})})
    # Q1
    T["q1"] = {}
    for g in ("ground", "chord", "jump in place", "jump moving", "jump backward"):
        rs = [r for r in rows if group(r) == g]
        T["q1"][g] = {"gap": table(rs, "gap", GAP_BANDS, f"Q1 {g} (n {len(rs)}) by EDGE GAP"),
                      "cx": table(rs, "cx", CX_BANDS, f"Q1 {g} (n {len(rs)}) by CENTRE")}
    jumps = [r for r in rows if group(r).startswith("jump")]
    T["q1"]["jump all"] = {"gap": table(jumps, "gap", GAP_BANDS, f"Q1 all jump-shots (n {len(jumps)}) by EDGE GAP")}
    T["q1"]["by_kind"] = {}
    for mk in sorted({r["target"]["kind"] for r in rows if r.get("target")}):
        rs = [r for r in jumps if r.get("target") and r["target"]["kind"] == mk]
        T["q1"]["by_kind"][mk] = table(rs, "gap", GAP_BANDS, f"Q1 jump-shots at a {mk} (n {len(rs)}) by EDGE GAP")
    # Q2: the punch zone (casts from the ground)
    print("\nQ2 the punch zone: casts from the ground (ground, held, chord, jump no take-off), one line each")
    gr = sorted([r for r in rows if group(r) in ("ground", "chord") and r.get("target")],
                key=lambda r: r["target"]["gap"])
    for r in gr:
        tg = r["target"]
        print(f"  {r['t']:7.2f} {r['kind']:18s} {r['outcome']:10s} {tg['kind']:10s} gap {tg['gap']:6.1f} cx "
              f"{tg['cx']:6.1f} near {tg['near']:6.1f} far {tg['far']:6.1f} ov {tg['overlap']:4.1f} feet_dy "
              f"{tg['feet_dy']:5.1f} mp {r['mp_step']}")
    T["q2"] = {"cases": [[r["t"], r["kind"], r["outcome"], r["target"]["kind"], r["target"]["gap"], r["target"]["cx"],
                          r["target"]["near"], r["target"]["far"], r["target"]["overlap"]] for r in gr]}
    T["q2"]["thr_gap"] = boundary(gr, "gap", ("punch",), ("hit",), "punch vs thrown hit (ground)")
    T["q2"]["thr_cx"] = boundary(gr, "cx", ("punch",), ("hit",), "punch vs thrown hit (ground)")
    T["q2"]["thr_near"] = boundary(gr, "near", ("punch",), ("hit",), "punch vs thrown hit (ground)")
    fr = [r for r in gr if r["target"]["cx"] >= 0 or r["target"]["far"] >= 0]
    T["q2"]["thr_cx_mpstep"] = boundary(gr, "cx", ("over",), ("punch",), "MP spent / nothing vs punch (ground)")
    T["q2"]["thr_far_mpstep"] = boundary(gr, "far", ("over",), ("punch",), "MP spent / nothing vs punch (ground)")
    # Q3: the near end of a throw (jump-shots)
    print("\nQ3 the near end: jump-shots with the target within 130 px (edge), sorted by gap")
    jn = sorted([r for r in jumps if r.get("target") and -60 <= r["target"]["gap"] <= 130],
                key=lambda r: r["target"]["gap"])
    for r in jn:
        tg = r["target"]
        print(f"  {r['t']:7.2f} {r['kind']:15s} {r['outcome']:10s} {tg['kind']:10s} gap {tg['gap']:6.1f} cx {tg['cx']:6.1f}"
              f" ov {tg['overlap']:4.1f} h {r['height']} top_up {tg['top_up']:6.1f} star_over {tg['star_over']:6.1f} "
              f"feet_dy {tg['feet_dy']:5.1f} jdx {r.get('jump_dx')}")
    T["q3"] = {"cases": [[r["t"], r["kind"], r["outcome"], r["target"]["kind"], r["target"]["gap"], r["target"]["cx"],
                          r["target"]["overlap"], r["height"], r["target"]["top_up"], r["target"]["star_over"]]
                         for r in jn]}
    front = [r for r in jn if r["target"]["cx"] >= 0]
    for var in ("gap", "cx", "overlap", "star_over", "top_up", "feet_dy"):
        T["q3"][f"thr_{var}"] = boundary(front, var, ("over",), ("hit",), "jump-shot over vs hit (centre in front)")
    T["q3"]["thr_height"] = boundary([dict(r, target=dict(r["target"], height=r["height"])) for r in front],
                                     "height", ("over",), ("hit",), "jump-shot over vs hit (centre in front)")
    # Q4: the far end
    hits = [r for r in rows if r["outcome"] == "hit" and r.get("target")]
    far = sorted(hits, key=lambda r: -r["target"]["gap"])[:8]
    print("\nQ4 the far end: the farthest hits (edge gap, centre, feet_dy, kind)")
    for r in far:
        print(f"  {r['t']:7.2f} {r['kind']:15s} gap {r['target']['gap']} cx {r['target']['cx']} feet_dy "
              f"{r['target']['feet_dy']} {r['target']['kind']}")
    beyond = [r for r in rows if r.get("target") and r["target"]["gap"] > 330]
    print(f"  casts whose target's edge was beyond 330 px: {[(r['t'], r['target']['gap'], r['outcome']) for r in beyond]}")
    fdy = [r["target"]["feet_dy"] for r in hits]
    print(f"  hits' feet_dy (mob feet - ours at the release, + below): min {min(fdy)}, max {max(fdy)}")
    T["q4"] = {"far_hits": [[r["t"], r["target"]["gap"], r["target"]["cx"]] for r in far], "feet_dy": [min(fdy), max(fdy)]}
    # Q5
    T["q5"] = {"miss": sum(1 for r in rows if r["outcome"] in ("miss", "punch-miss")),
               "miss_lines": sum(1 for r in rows for l in r["lines"] if l[0] == "MISS")}
    print(f"\nQ5 red MISS drawn: {T['q5']}")
    # Q7
    cl = [r for r in rows if r.get("target") and (r["target"]["gap"] <= 60 and r["target"]["gap"] >= -0.5
                                                   or r["target"]["overlap"] > 0)]
    conf = Counter()
    for r in cl:
        fr_ = r["outcome"] in ("hit", "punch")
        tr_ = bool(r["witness"]) or bool(r.get("any_witness"))
        ov = "overlap" if r["target"]["overlap"] > 0 else "no overlap"
        conf[(ov, "frames hit" if fr_ else "frames none", "tracker yes" if tr_ else "tracker no")] += 1
    print("\nQ7 tracker vs frames (target within 60 px or overlapping):")
    for k, v in sorted(conf.items()):
        print(f"  {k}: {v}")
    T["q7"] = {" | ".join(k): v for k, v in conf.items()}
    T["q7_cases"] = [[r["t"], r["outcome"], r["witness"], r.get("any_witness"), r["target"]["gap"],
                      r["target"]["overlap"]] for r in cl
                     if (r["outcome"] in ("hit", "punch")) != (bool(r["witness"]) or bool(r.get("any_witness")))]
    print("  disagreements:", T["q7_cases"])
    (L.OUT / "tables.json").write_text(json.dumps(T, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main()
