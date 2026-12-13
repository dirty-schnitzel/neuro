"""PLAN-utility 2b-0 (1), (3c), (5): every judged cast with both shapes' verdicts, the errors listed one a line, the
named cases, the close overs. No GPU.

    python tools/brain/star_cases.py [O]     O = the band's moment (default 0.017 s after the key-down)
        -> OUT/cases_O.txt (the lists), OUT/disagree_O.json (the casts the two shapes judge differently: for the sheet)

Shape A at its own moment (the key-down + 0.125 s, our feet then: as built); meowdb's band at our feet at the key-down
+ O (star_moment.py's finding) - each with its own geometry printed: the mob's edge gap (our x to its body's nearer
edge), its centre, its feet - ours (y down) at that shape's moment, and every seen live mob each shape holds.
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import star_eval as E  # noqa: E402
import star_lib as S  # noqa: E402

A_O = 0.125


def verdict(c, o, shape):
    rs = E.recs(c, o, "rel")
    if not rs:
        return None, []
    a = S.arrays(rs)
    ins = S.shape_a(a) if shape == "A" else S.shape_b(a, S.MEOW)
    return rs, [rs[i] for i in np.flatnonzero(ins)]


def geo(r):
    if r is None:
        return "-"
    g = r["d_lo"] if r["d_lo"] > 0 else (0.0 if r["d_hi"] >= 0 else r["d_hi"])
    return f"gap {g:6.1f} centre {r['d_c']:6.1f} feet {r['v']:+6.1f} ({S.name(r['kind'])})"


def one(c, oc, hm, o):
    rA, inA = verdict(c, A_O, "A")
    rB, inB = verdict(c, o, "B")
    if rA is None or rB is None:
        return None
    tA = next((r for r in rA if r["id"] == hm), None)
    tB = next((r for r in rB if r["id"] == hm), None)
    if oc == "over":
        okA, okB = not inA, not inB
    else:
        okA, okB = any(r["id"] == hm for r in inA), any(r["id"] == hm for r in inB)
    return {"src": c["src"], "cap": c["cap"], "t": round(c["t"], 3), "kind": c.get("kind"), "outcome": oc, "mob": hm,
            "okA": okA, "okB": okB, "geoA": geo(tA), "geoB": geo(tB),
            "inA": [(r["id"], S.name(r["kind"]), round(r["d_c"]), round(r["v"])) for r in inA],
            "inB": [(r["id"], S.name(r["kind"]), round(r["d_c"]), round(r["v"])) for r in inB],
            "tA": tA, "tB": tB, "f": c["f"]}


def rows(cases, o):
    out = []
    for grp in ("rec", "bot", "pairs"):
        for c in cases[grp]:
            oc = E.outcome(c)
            if oc is None or oc == "unclear":
                continue
            hm = E.hit_mob(c)
            r = one(c, oc, hm, o)
            if r is not None:
                out.append(r)
    return out


def near_named(rs, cap, t, tol=0.35):
    return [r for r in rs if r["cap"] == cap and abs(r["t"] - t) <= tol]


def main():
    o = float(sys.argv[1]) if len(sys.argv) > 1 else 0.017
    cases = E.load()
    rs = rows(cases, o)
    L = []
    W = L.append
    W(f"2b-0 cases (star_cases.py {o}): shape A at +{A_O} s as built; meowdb's band at our feet at the key-down + {o} s")
    # (1) the four-way count per source
    for src in ("rec", "bot", "pairs"):
        cnt = Counter((r["outcome"] if r["outcome"] == "over" else "hit", r["okA"], r["okB"]) for r in rs if r["src"] == src)
        W(f"== {src}: (outcome, A right, band right): {sorted(cnt.items(), key=str)}")
    # (3c) the near end: casts whose mob's centre is behind us at A's moment
    W("")
    W("(3c) 2b-1's near end - casts whose (hit / target) mob's centre is BEHIND our x at the release (+0.125):")
    beh = [r for r in rs if r["tA"] is not None and r["tA"]["d_c"] < 0 and r["src"] != "pairs"]
    cnt = Counter((r["src"], r["outcome"] if r["outcome"] == "over" else "hit", r["okA"], r["okB"]) for r in beh)
    for k, v in sorted(cnt.items(), key=str):
        W(f"   {k}: {v}")
    W("   ... the band WITHOUT the near end: the band's own rule holds these mobs? (a mob centre-behind inside the band)")
    nb = sum(1 for r in rs if any(m[2] < 0 for m in r["inB"]))
    W(f"   casts with a centre-behind mob inside the band at its moment: {nb} of {len(rs)}")
    # the errors, one a line
    for src in ("rec", "bot"):
        for what, cond in (("HIT the band says cannot hit", lambda r: r["outcome"] != "over" and not r["okB"]),
                           ("OVER the band says should hit", lambda r: r["outcome"] == "over" and not r["okB"]),
                           ("HIT shape A says cannot hit", lambda r: r["outcome"] != "over" and not r["okA"]),
                           ("OVER shape A says should hit", lambda r: r["outcome"] == "over" and not r["okA"])):
            sel = [r for r in rs if r["src"] == src and cond(r)]
            W("")
            W(f"--- {src}: {what}: {len(sel)}")
            for r in sel:
                W(f"  {r['cap'][-12:]:>12} {r['t']:8.2f} {str(r['kind']):18s} {r['outcome']:7s} mob {r['mob']} | "
                  f"band@{o}: {r['geoB']} holds {r['inB']} | A: {r['geoA']} holds {r['inA']}")
    # pairs: the hits each shape misses, summarised
    for nme, k in (("band", "okB"), ("A", "okA")):
        sel = [r for r in rs if r["src"] == "pairs" and not r[k]]
        W("")
        W(f"--- pairs: hits {nme} misses: {len(sel)} {Counter(r['cap'] for r in sel)}")
        for r in sel[:60]:
            W(f"  {r['cap']:>4} {r['t']:8.2f} mob {r['mob']} | band: {r['geoB']} | A: {r['geoA']}")
    # (5) the close overs of the recording: a mob within 60 px edge gap
    W("")
    W("(5e) THE RECORDING'S OVERS at a mob within 60 px (edge gap at the release, or overlapping), by the shot kind:")
    tab = defaultdict(Counter)
    for r in rs:
        if r["src"] != "rec" or r["outcome"] != "over" or r["tA"] is None:
            continue
        t = r["tA"]
        g = t["d_lo"] if t["d_lo"] > 0 else 0.0
        if t["d_c"] < 0 or g > 60:
            continue
        tab[r["kind"]]["n"] += 1
        tab[r["kind"]]["A explains"] += r["okA"]
        tab[r["kind"]]["band explains"] += r["okB"]
        tab["all"]["n"] += 1
        tab["all"]["A explains"] += r["okA"]
        tab["all"]["band explains"] += r["okB"]
    for k, v in tab.items():
        W(f"   {k:20s} n {v['n']:3d}: A explains {v['A explains']:3d}, the band {v['band explains']:3d}")
    W("   and the HITS at a mob within 60 px (centre in front): ")
    tab = defaultdict(Counter)
    for r in rs:
        if r["src"] != "rec" or r["outcome"] == "over" or r["tA"] is None:
            continue
        t = r["tA"]
        g = t["d_lo"] if t["d_lo"] > 0 else 0.0
        if t["d_c"] < 0 or g > 60:
            continue
        for k in (r["kind"], "all"):
            tab[k]["n"] += 1
            tab[k]["A"] += r["okA"]
            tab[k]["band"] += r["okB"]
    for k, v in tab.items():
        W(f"   {k:20s} n {v['n']:3d}: A calls hit {v['A']:3d}, the band {v['band']:3d}")
    # (5) named
    W("")
    W("(5) NAMED CASES")
    named = [("lip 1", "utility_step2b", 191.089), ("lip 2", "utility_step2b", 191.902),
             ("lip 3", "utility_step2b", 192.923), ("lip 4", "utility_step2b", 193.673),
             ("2b 52.17 held", "utility_step2b", 52.17), ("hunt 16.27", "20261213_013450_1", 16.27),
             ("hunt 17.21", "20261213_013450_1", 17.21), ("hunt 22.15", "20261213_013450_1", 22.15)]
    allr = []
    for grp in ("bot",):
        for c in cases[grp]:
            allr.append(c)
    for lab, cap, t in named:
        cs = [c for c in cases["bot"] if c["cap"] == cap and abs(c["t"] - t) <= 0.35]
        if not cs:
            W(f"  {lab}: no cast within 0.35 s")
            continue
        c = min(cs, key=lambda c: abs(c["t"] - t))
        hm = E.hit_mob(c)
        oc = E.outcome(c)
        r = one(c, oc or "over", hm, o)
        W(f"  {lab}: cast t {c['t']:.3f} kind {c['kind']} f {c['f']:+d} mp {c['mp_step']} numbers {c['numbers']} "
          f"react {c['react']} -> outcome {oc}")
        if r:
            W(f"      A: {r['geoA']} holds {r['inA']} -> {'hit' if r['inA'] else 'nothing'}")
            W(f"      band@{o}: {r['geoB']} holds {r['inB']} -> {'hit' if r['inB'] else 'nothing'}")
            for oo in (0.0, 0.05, 0.125):
                rr, inn = verdict(c, oo, "B")
                tt = next((x for x in rr or [] if x["id"] == hm), None)
                W(f"         band@{oo}: {geo(tt)} holds {[(x['id'], round(x['d_c']), round(x['v'])) for x in inn]}")
    (S.OUT / f"cases_{o}.txt").write_text("\n".join(L), encoding="utf-8")
    dis = [{k: v for k, v in r.items() if k not in ("tA", "tB")} for r in rs if r["okA"] != r["okB"] or
           (r["outcome"] == "over" and bool(r["inA"]) != bool(r["inB"]))]
    (S.OUT / f"disagree_{o}.json").write_text(json.dumps(dis, indent=0, default=float), encoding="utf-8")
    print("\n".join(L[:40]))
    print("...")
    print("\n".join(L[-60:]))


if __name__ == "__main__" and len(sys.argv) <= 2:
    main()


def binned(o=0.017):
    """(1) per shape, the binned tables - A as built (+0.125), the band at the key-down + o - with the bins taken at
    the release (+0.125, our feet then) for both, so the cells hold the same casts. -> OUT/binned_<o>.txt"""
    cases = E.load()
    rs = rows(cases, o)
    L = [f"2b-0 (1) BINNED (star_cases.binned): A as built at +0.125; the band (meowdb's numbers) at the key-down + {o}."
         " Cells: hits right / hits wrong (n) || overs explained / overs it says should hit (n). Bins at +0.125."]
    srcs = {"rec": lambda r: r["src"] == "rec",
            "bot, frames runs (strict numbers)": lambda r: r["src"] == "bot" and r["cap"] != "20261213_013450_1",
            "bot 20261213_013450_1 (no frames, tracker)": lambda r: r["cap"] == "20261213_013450_1",
            "pairs (hits only)": lambda r: r["src"] == "pairs"}
    for sname, sel in srcs.items():
        sub = [r for r in rs if sel(r)]
        for by in ("dist", "height"):
            L.append(f"=== {sname} - by {'the edge gap' if by == 'dist' else 'the mob feet - ours (y down, - above)'}")
            L.append(f"   {'bin':>9} | {'shape A':^34} | {'the band':^34}")
            cells = defaultdict(lambda: defaultdict(Counter))
            for r in sub:
                t = r["tA"]
                b = "?" if t is None else (E.dist_bin(t) if by == "dist" else E.height_bin(t["v"]))
                h = r["outcome"] != "over"
                for sh in ("A", "B"):
                    ok = r["ok" + sh]
                    k = ("h+" if ok else "h-") if h else ("o+" if ok else "o-")
                    cells[b][sh][k] += 1
                    cells["all"][sh][k] += 1
            names = [n for n, _ in (E.DIST if by == "dist" else E.HEIGHT)] + ["?", "all"]
            for nme in names:
                if nme not in cells:
                    continue
                parts = []
                for sh in ("A", "B"):
                    c = cells[nme][sh]
                    parts.append(f"{c['h+']:4d}/{c['h-']:3d} ({c['h+'] + c['h-']:4d}) || {c['o+']:3d}/{c['o-']:3d} "
                                 f"({c['o+'] + c['o-']:3d})")
                L.append(f"   {nme:>9} | {parts[0]:^34} | {parts[1]:^34}")
    (S.OUT / f"binned_{o}.txt").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__" and len(sys.argv) > 2 and sys.argv[2] == "binned":
    binned(float(sys.argv[1]))
