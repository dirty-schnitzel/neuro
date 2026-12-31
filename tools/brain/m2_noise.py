"""PLAN-motor step M2: HOW MUCH THE GATE'S FLOOR MOVES WHEN ONLY THE USER'S DATA IS RE-SAMPLED (no bot anywhere).

    python tools/brain/m2_noise.py [--reps 200] [--block 30] [--extra-blocks 15 60] [--dither-seeds 40]

For each graded stretch G of `resynth.py grade` (style_fit.GRADE: REF3, REF6, JJ2-2, M2) and each of
likeness.HAND's 20 hand statistics, the classifier's AUC, the steady rhythm and `blind`:

A. THE FLOOR RE-SAMPLED: G's own key stream is cut into blocks of about `--block` seconds (each cut at the moment
   with no key down nearest the nominal boundary, so a press never straddles two blocks), `--reps` times drawn with
   replacement and laid back to back (a block's shift is rounded up to a multiple of 0.3 s - the common multiple
   of the keyboard's 7.5 ms and the 33.3 ms look period - so `blind`'s phases and the device grid are kept; the
   inserted idle is under 0.3 s a block). Each time: the hand statistics (likeness.stats, dither seed = 1000 + the
   replicate) against the SAME merged fitted stretches as the gate (dither seed 0) -> the floor by
   likeness.hand_table; the floor AUC = likeness.cv_auc(windows(re-sample), W_fit); the steady rhythm
   (likeness.steady, each event's swing taken at its ORIGINAL time); blind on its role keys.
   `--extra-blocks`: the same with other block lengths (the spread's sensitivity to the block).
B. THE DITHER ALONE: the point floor (no re-sampling) with `--dither-seeds` other dither seeds, one for G (k) and
   another for the fitted stretches (10000 + k): the hand floors and the floor AUC. (The rhythm and blind take no
   dither.)
C. THE USER IN THE BOT'S PLACE: each single fitted stretch F of G's state as the "bot": likeness.hand_table(S_F,
   S_G, S_fit) (the gate's own rule: met when dist <= G's point floor + 0.05, judged at 10+ cases a side),
   cv_auc(W_F, W_G) against floor AUC + 0.05, F's steady-rhythm median against G's (0.03 s).

Checks first that its point floors, floor AUC and the user's rhythm reproduce grade_run1.json exactly (exits if
not), and that the blocks laid in their own order reproduce the point floors.

Outputs: F:\\dev\\maple-corpus\\work\\motor\\m2\\noise\\ noise.json (keyed by stretch, then statistic, with A, B, C)
and noise.md. Deterministic (fixed seeds). CPU only.
"""
from __future__ import annotations

import argparse
import bisect
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.append(str(HERE))
import amend_hands as AH  # noqa: E402
import likeness as L  # noqa: E402
import resynth as R  # noqa: E402
from style_fit import GRADE  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\motor\m2\noise")
RUN1 = Path(r"F:\dev\maple-corpus\work\motor\m2\grade_run1.json")
PHASE = 0.3            # lcm of 7.5 ms and 1/30 s
SLACK = 0.05


# ==================================================================================================== the blocks
def cut_blocks(keys: list, iv: list, block_s: float) -> tuple:
    """-> ([(orig_start, orig_end, events)], info). Cuts at the midpoints of moments with no key down."""
    ev_all = sorted((e for e in keys if e["key"] not in ("f7", "f8")), key=lambda e: e["t"])
    blocks, dropped = [], 0
    for a, b in iv:
        ev = [e for e in ev_all if a <= e["t"] < b]
        down, cand = set(), []
        last_empty = None
        for e in ev:
            k = e["key"]
            if e["down"]:
                if k in down:
                    continue
                if not down and last_empty is not None:
                    cand.append((last_empty + e["t"]) / 2)
                down.add(k)
            elif k in down:
                down.discard(k)
                if not down:
                    last_empty = e["t"]
        cuts, n = [], 1
        while a + n * block_s < b - block_s / 2:
            target = a + n * block_s
            i = bisect.bisect_left(cand, target)
            best = min((c for c in cand[max(0, i - 1):i + 1] if not cuts or c > cuts[-1] + 1.0),
                       key=lambda c: abs(c - target), default=None)
            if best is not None:
                cuts.append(best)
            n += 1
        edges = [a] + cuts + [b]
        for x, y in zip(edges, edges[1:]):
            be = [e for e in ev if x <= e["t"] < y]
            # an unfinished press at the stretch's end (its up outside): dropped, it would pair with a later block's up
            st = {}
            for j, e in enumerate(be):
                if e["down"]:
                    st.setdefault(e["key"], j)
                else:
                    st.pop(e["key"], None)
            drop = set(st.values())
            dropped += len(drop)
            blocks.append((x, y, [e for j, e in enumerate(be) if j not in drop]))
    ln = [y - x for x, y, _ in blocks]
    return blocks, {"blocks": len(blocks), "len_min": round(min(ln), 2), "len_median": round(float(np.median(ln)), 2),
                    "len_max": round(max(ln), 2), "unfinished_downs_dropped": dropped}


def lay(blocks: list, order) -> tuple:
    """Blocks laid back to back in `order` -> (events, [(t0, t1)], swing-time map: [(new_start, shift)])."""
    cursor = blocks[order[0]][0]
    base = cursor
    ev, starts = [], []
    for i in order:
        x, y, be = blocks[i]
        k = math.ceil((cursor - x) / PHASE - 1e-9)
        shift = k * PHASE
        starts.append((x + shift, shift))
        ev += [{"t": e["t"] + shift, "key": e["key"], "down": e["down"]} for e in be]
        cursor = y + shift
    return ev, [(base, cursor)], starts


def orig_time(starts: list):
    ss = [s for s, _ in starts]

    def f(t):
        i = max(0, bisect.bisect_right(ss, t) - 1)
        return t - starts[i][1]
    return f


# ==================================================================================================== measures
def floors(S_user: dict, S_fit: dict) -> dict:
    """stat -> (floor, judged) with the gate's rule (hand_table, the user also in the bot's column)."""
    return {r["stat"]: (r["floor"], r["judged"]) for r in L.hand_table(S_user, S_user, S_fit)}


def summ(v: list) -> dict:
    v = [x for x in v if x is not None and not (isinstance(x, float) and math.isnan(x))]
    if not v:
        return {"n": 0}
    a = np.asarray(v, float)
    p = np.percentile(a, [5, 50, 95])
    return {"n": len(v), "min": float(a.min()), "p5": float(p[0]), "median": float(p[1]), "p95": float(p[2]),
            "max": float(a.max()), "width_p5_p95": float(p[2] - p[0])}


def measure_A(s: dict, S_fit: dict, W_fit: np.ndarray, block_s: float, reps: int, seed: int) -> dict:
    kr, ak = s["key_role"], s["roles"]["attack"]
    blocks, info = cut_blocks(s["keys"], s["iv"], block_s)
    rng = np.random.default_rng(seed)
    fl = {n: [] for n in L.HAND}
    judged = {n: 0 for n in L.HAND}
    aucs, ry, bl, mins = [], [], [], []
    for r in range(reps):
        order = rng.integers(0, len(blocks), len(blocks))
        ev, iv, starts = lay(blocks, order)
        mins.append((iv[0][1] - iv[0][0]) / 60)
        S = L.stats(ev, iv, kr, L.BANK_GRID, seed=1000 + r)
        for n, (f, j) in floors(S, S_fit).items():
            fl[n].append(f)
            judged[n] += bool(j)
        aucs.append(L.cv_auc(L.windows(ev, iv, kr, L.BANK_GRID, seed=1000 + r), W_fit))
        ot = orig_time(starts)
        ry.append(L.steady(ev, ak, lambda t: s["state"].at(ot(t))[0])["median"])
        bl.append(L.blind([e for e in ev if e["key"] in kr])["over_3"])
    return {"info": info, "reps": reps, "minutes": summ(mins),
            "hand": {n: {**summ(fl[n]), "judged_in": judged[n]} for n in L.HAND},
            "auc": summ(aucs), "rhythm": summ(ry), "blind": summ(bl), "rhythm_none": sum(x is None for x in ry)}


def identity_check(s: dict, S_fit: dict, block_s: float, point: dict) -> dict:
    blocks, _ = cut_blocks(s["keys"], s["iv"], block_s)
    ev, iv, _ = lay(blocks, list(range(len(blocks))))
    f = floors(L.stats(ev, iv, s["key_role"], L.BANK_GRID), S_fit)
    return {n: (None if f[n][0] is None or point[n][0] is None else round(f[n][0] - point[n][0], 6)) for n in f}


def measure_B(s: dict, fits: list, n_seeds: int) -> dict:
    kr = s["key_role"]
    fl = {n: [] for n in L.HAND}
    aucs = []
    for k in range(1, n_seeds + 1):
        S_user = L.stats(s["keys"], s["iv"], kr, L.BANK_GRID, seed=k)
        S_fit, W_fit = None, []
        for fs in fits:
            st = L.stats(fs["keys"], fs["iv"], fs["key_role"], L.BANK_GRID, seed=10000 + k)
            S_fit = st if S_fit is None else L.merge(S_fit, st)
            W_fit.append(L.windows(fs["keys"], fs["iv"], fs["key_role"], L.BANK_GRID, seed=10000 + k))
        for n, (f, _) in floors(S_user, S_fit).items():
            fl[n].append(f)
        aucs.append(L.cv_auc(L.windows(s["keys"], s["iv"], kr, L.BANK_GRID, seed=k), np.vstack(W_fit)))
    return {"seeds": n_seeds, "hand": {n: summ(fl[n]) for n in L.HAND}, "auc": summ(aucs)}


# ==================================================================================================== main
def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--reps", type=int, default=200)
    ap.add_argument("--block", type=float, default=30.0)
    ap.add_argument("--extra-blocks", type=float, nargs="*", default=[15.0, 60.0])
    ap.add_argument("--dither-seeds", type=int, default=40)
    ap.add_argument("--only", nargs="*", default=None)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    run1 = json.loads(RUN1.read_text(encoding="utf-8"))
    result = {"method": {"reps": a.reps, "block_s": a.block, "extra_blocks": a.extra_blocks,
                         "dither_seeds": a.dither_seeds, "phase_s": PHASE, "slack": SLACK}}
    for G, fitted in GRADE.items():
        if a.only and G not in a.only:
            continue
        t_start = time.time()
        s = R.stretch(G)
        kr = s["key_role"]
        fits = [R.stretch(f) for f in fitted]
        S_user = L.stats(s["keys"], s["iv"], kr, L.BANK_GRID)
        W_user = L.windows(s["keys"], s["iv"], kr, L.BANK_GRID)
        S_fit, W_fit, S_F, W_F = None, [], {}, {}
        for f, fs in zip(fitted, fits):
            st = L.stats(fs["keys"], fs["iv"], fs["key_role"], L.BANK_GRID)
            S_F[f] = st
            S_fit = st if S_fit is None else L.merge(S_fit, st)
            W_F[f] = L.windows(fs["keys"], fs["iv"], fs["key_role"], L.BANK_GRID)
            W_fit.append(W_F[f])
        W_fit = np.vstack(W_fit)
        point = floors(S_user, S_fit)
        floor_auc = L.cv_auc(W_user, W_fit)
        ry_user = R.rhythm(s, s["keys"])
        bl_user = L.blind([e for e in s["keys"] if e["key"] in kr])
        bl_user_all = L.blind([e for e in s["keys"] if e["key"] not in ("f7", "f8")])
        # ---- the check against the gate's run
        g = run1[G]
        bad, not_bitwise = [], []
        for row in g["seeds"]["1"]["rows"]:
            mine = point.get(row["stat"], (None, None))[0]
            if (mine is None) != (row["floor"] is None) or (mine is not None and abs(mine - row["floor"]) > 1e-12):
                bad.append((row["stat"], mine, row["floor"]))
            elif mine is not None and mine != row["floor"]:
                not_bitwise.append((row["stat"], mine - row["floor"]))
        if not_bitwise:
            print(f"{G}: equal to 1e-12 but not to the last bit: {not_bitwise}", flush=True)
        if floor_auc != g["floor_auc"]:
            bad.append(("floor_auc", floor_auc, g["floor_auc"]))
        if ry_user != g["rhythm_user"]:
            bad.append(("rhythm_user", ry_user, g["rhythm_user"]))
        if bad:
            raise SystemExit(f"{G}: does not reproduce grade_run1.json: {bad}")
        print(f"{G}: point floors, floor AUC {floor_auc:.4f}, rhythm {ry_user} reproduce grade_run1.json", flush=True)
        ident = identity_check(s, S_fit, a.block, point)
        # ---- A, B, C
        A = measure_A(s, S_fit, W_fit, a.block, a.reps, seed=12345)
        print(f"  A done ({time.time() - t_start:.0f} s)", flush=True)
        A_extra = {str(b): measure_A(s, S_fit, W_fit, b, a.reps, seed=12345 + int(b)) for b in a.extra_blocks}
        print(f"  A extra done ({time.time() - t_start:.0f} s)", flush=True)
        B = measure_B(s, fits, a.dither_seeds)
        print(f"  B done ({time.time() - t_start:.0f} s)", flush=True)
        C = {}
        for f, fs in zip(fitted, fits):
            rows = L.hand_table(S_F[f], S_user, S_fit)
            auc_f = L.cv_auc(W_F[f], W_user)
            ry_f = R.rhythm(fs, fs["keys"])
            judged = [r for r in rows if r["judged"]]
            C[f] = {"minutes": round(sum(y - x for x, y in fs["iv"]) / 60, 2),
                    "rows": {r["stat"]: {"dist": r["dist"], "judged": r["judged"], "met": r["met"], "n": r["n"]}
                             for r in rows},
                    "judged": len(judged), "missed": [r["stat"] for r in judged if not r["met"]],
                    "auc": auc_f, "auc_met": bool(auc_f <= floor_auc + SLACK),
                    "rhythm": ry_f, "rhythm_met": bool(ry_f["median"] is not None and ry_user["median"] is not None
                                                      and abs(ry_f["median"] - ry_user["median"]) <= 0.03)}
        rec = {"fitted": list(fitted), "minutes": round(sum(y - x for x, y in s["iv"]) / 60, 2), "iv": s["iv"],
               "user_events": len(s["keys"]), "windows_user_fit": [len(W_user), len(W_fit)],
               "identity_floor_minus_point": ident, "stats": {}}
        for n in L.HAND:
            rec["stats"][n] = {"point": point[n][0], "point_judged": point[n][1],
                               "n_user_fit": [L.count(S_user[n]), L.count(S_fit[n])] if n in S_user and n in S_fit else None,
                               "A": A["hand"][n], "A_extra": {b: x["hand"][n] for b, x in A_extra.items()},
                               "B": B["hand"][n],
                               "C": {f: C[f]["rows"].get(n) for f in fitted}}
        rec["auc"] = {"point": floor_auc, "A": A["auc"], "A_extra": {b: x["auc"] for b, x in A_extra.items()},
                      "B": B["auc"], "C": {f: {"auc": C[f]["auc"], "met": C[f]["auc_met"]} for f in fitted}}
        rec["rhythm"] = {"point": ry_user, "A": A["rhythm"], "A_none": A["rhythm_none"],
                         "A_extra": {b: x["rhythm"] for b, x in A_extra.items()},
                         "C": {f: {"rhythm": C[f]["rhythm"], "met": C[f]["rhythm_met"]} for f in fitted}}
        rec["blind"] = {"point": bl_user, "point_all_keys": bl_user_all, "A": A["blind"],
                        "A_extra": {b: x["blind"] for b, x in A_extra.items()}}
        rec["A_info"] = {"main": {"info": A["info"], "minutes": A["minutes"]},
                         **{b: {"info": x["info"], "minutes": x["minutes"]} for b, x in A_extra.items()}}
        rec["C_summary"] = {f: {"minutes": C[f]["minutes"], "judged": C[f]["judged"], "missed": C[f]["missed"]}
                            for f in fitted}
        result[G] = rec
        print(f"  {G} done in {time.time() - t_start:.0f} s", flush=True)
    (OUT / "noise.json").write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")
    (OUT / "noise.md").write_text(md(result), encoding="utf-8")
    print(f"-> {OUT / 'noise.md'}")


def md(res: dict) -> str:
    f = lambda x, d=3: "-" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.{d}f}"  # noqa: E731
    m = res["method"]
    out = [f"# M2: the floor's noise, the user's data alone\n\nA: {m['reps']} block bootstraps of the graded stretch "
           f"(blocks ~{m['block_s']:.0f} s cut where no key is down); B: {m['dither_seeds']} other dither seeds on both "
           f"sides; C: each fitted stretch F in the bot's place (dist = F against G; met when <= G's point floor + "
           f"{m['slack']}). `wide` = A's p5-p95 width over the slack {m['slack']}.\n"]
    for G, r in res.items():
        if G == "method":
            continue
        F = r["fitted"]
        info = r["A_info"]["main"]["info"]
        out += [f"## {G} ({r['minutes']} min; fitted: {', '.join(F)}; blocks {info['blocks']}, length "
                f"{info['len_min']}-{info['len_median']}-{info['len_max']} s)\n",
                "| statistic | point floor | A: min / p5 / median / p95 / max (judged in) | A width | B: min-median-max | "
                + " | ".join(f"C {x}" for x in F) + " |",
                "|---|---|---|---|---|" + "---|" * len(F)]
        for n, x in r["stats"].items():
            A, B = x["A"], x["B"]
            a = (f"{f(A['min'])} / {f(A['p5'])} / {f(A['median'])} / {f(A['p95'])} / {f(A['max'])} ({A['judged_in']})"
                 if A["n"] else "-")
            w = f(A.get("width_p5_p95")) + (" **wide**" if A["n"] and A["width_p5_p95"] > m["slack"] else "")
            b = f"{f(B['min'])}-{f(B['median'])}-{f(B['max'])}" if B["n"] else "-"
            cs = []
            for fn in F:
                c = x["C"][fn]
                if c is None or c["dist"] is None:
                    cs.append("-")
                else:
                    cs.append(f"{f(c['dist'])} " + ("not judged" if not c["judged"] else "met" if c["met"] else "**MISSED**"))
            pj = "" if x["point_judged"] else " (not judged)"
            out.append(f"| {n} | {f(x['point'])}{pj} | {a} | {w} | {b} | " + " | ".join(cs) + " |")
        au = r["auc"]
        A = au["A"]
        out.append(f"| **floor AUC** | {f(au['point'])} | {f(A['min'])} / {f(A['p5'])} / {f(A['median'])} / "
                   f"{f(A['p95'])} / {f(A['max'])} | {f(A['width_p5_p95'])} | {f(au['B']['min'])}-{f(au['B']['median'])}-"
                   f"{f(au['B']['max'])} | " + " | ".join(f"{f(au['C'][fn]['auc'])} {'met' if au['C'][fn]['met'] else '**MISSED**'}"
                                                          for fn in F) + " |")
        ry = r["rhythm"]
        A = ry["A"]
        out.append(f"| **steady rhythm, the user's median (s)** | {ry['point']['median']} (n {ry['point']['n']}) | "
                   f"{f(A['min'], 4)} / {f(A['p5'], 4)} / {f(A['median'], 4)} / {f(A['p95'], 4)} / {f(A['max'], 4)} | "
                   f"{f(A['width_p5_p95'], 4)} | (no dither) | "
                   + " | ".join(f"{ry['C'][fn]['rhythm']['median']} {'met' if ry['C'][fn]['met'] else '**MISSED**'}" for fn in F) + " |")
        bl = r["blind"]
        A = bl["A"]
        out.append(f"| **blind, the user's role keys (share over 3)** | {bl['point']['over_3']} of {bl['point']['windows']} "
                   f"(all keys: {bl['point_all_keys']['over_3']}) | {f(A['min'])} / {f(A['p5'])} / {f(A['median'])} / "
                   f"{f(A['p95'])} / {f(A['max'])} | {f(A['width_p5_p95'])} | (no dither) | " + " | ".join("-" for _ in F) + " |")
        out.append("")
        out.append("C, judged rows missed by each F: " + "; ".join(
            f"{fn} ({r['C_summary'][fn]['minutes']} min) {len(r['C_summary'][fn]['missed'])} of {r['C_summary'][fn]['judged']}"
            + (f" ({', '.join(r['C_summary'][fn]['missed'])})" if r['C_summary'][fn]['missed'] else "") for fn in F))
        ex = []
        for b, ai in r["A_info"].items():
            if b == "main":
                continue
            ws = [n for n, x in r["stats"].items() if x["A_extra"][b].get("n") and x["A_extra"][b]["width_p5_p95"] > m["slack"]]
            ex.append(f"blocks ~{b} s ({ai['info']['blocks']} blocks): {len(ws)} statistics wide; floor AUC p5-p95 "
                      f"{f(r['auc']['A_extra'][b]['p5'])}-{f(r['auc']['A_extra'][b]['p95'])}; rhythm p5-p95 "
                      f"{f(r['rhythm']['A_extra'][b]['p5'], 4)}-{f(r['rhythm']['A_extra'][b]['p95'], 4)}")
        out.append("\nOther block lengths: " + "; ".join(ex))
        idv = [v for v in r["identity_floor_minus_point"].values() if v is not None]
        out.append(f"\nThe blocks in their own order against the point floors: largest difference {max(map(abs, idv)) if idv else 0:.4f}\n")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    main()
