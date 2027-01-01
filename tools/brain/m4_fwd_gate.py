"""PLAN-motor question 5 (the M4 / M5 amendment): DO THE USER'S KEYS PLAYED THROUGH `neuro forward` LIE INSIDE THE
USER'S OWN RANGE? E5 (e)'s gate, unchanged, with two card recordings in the bot's place. Reads only; CPU only.

    python tools/brain/m4_fwd_gate.py [--reps 200] [--workers 6]

The streams (each keys.jsonl as `neuro forward`'s hook saw it on THIS PC: the user's own keyboard, before the board):
  FWD1 = F:\\dev\\maple-corpus\\card\\20261219_002407_card (Neuralz L12, Lucky Seven 3 on space, the plain throw on q,
         Henesys Hunting Ground II, 680 s); FWD2 = card-build's runs\\card\\20261218_234219_card_1 (Neuralz L11, the
         plain throw on space - its only attack -, The Rain-Forest East of Henesys, 600 s; a still sit 176-310 s).
  The adapter (`ROLES`): key -> role by hand, as gestures.roles_of names them: space = "attack" in both (in FWD2 the
  profile calls it the basic attack, but it is the attack key the hand plays; JenkinsJob2's q = "basic" is likewise
  out of the hand table), z = "loot" (not in Neuralz's profile; 299 presses, JenkinsJob2's loot key), delete / end =
  hp / mp, insert / home = the buffs. pageup, i, esc, k, '\\' = no role (as any unknown key in the gate).
  Dithered by the bank's 7.5 ms (the hook sees this PC's keyboard). The swing: 0.75 s (Beginner's Garnier, speed 5,
  no Booster - JenkinsJob2's state reads 0.75 throughout JJ2-2).
The reference state: JJ2 (JenkinsJob2's capture 20261210_001917_1#0 in thirds JJ2-1..3, 332.6 s each), its null =
  m2_gate.py's cached re-samples (F re-sampled in 30 s blocks to G's length, 1,000 times, against G).
Three readings per graded G in JJ2-1..3:
  A. PIECES: each recording cut into consecutive pieces of G's length (a last piece kept at >= 75 % of it), each held
     unchanged against G exactly as m2_gate.score holds a candidate (pool = both other thirds); FWD2 also with the sit
     cut out. Plus the whole recording (longer than G: a KS D is smaller with more data - favourable, shown aside).
  B. BOOTSTRAP: each recording re-sampled in 30 s blocks to G's length `--reps` times (m2_noise.cut_blocks / lay, as
     the null's F), each replicate scored; per row the median value, p5-p95, the share of replicates unusual / beyond.
     Scored (B1) against the pool of BOTH other thirds and (B2) against each single other third.
  C. THE USER'S BASELINE for B2: each cached null replicate of F (a JJ2 third) scored against the pool of the one
     remaining third - the same test the forwarded replicates get in B2.
The rule (E5 e, m2_gate_rules.py): p = the share of the range's judged values at or above the candidate's distance;
unusual p < 0.05, beyond p = 0; a row judged when the candidate side has likeness.MIN_N cases AND >= 5 % of the range's
re-samples are judged; pass = at most 2 unusual, none beyond, AUC's p >= 0.05.
Also: the classifier's AUC FWD vs G and between the user's thirds; the device (likeness.device + R at 7.5 / 8 / 15.6
ms); descriptive extras (chord share, double taps, walk taps ...) per stream.
Outputs: F:\\dev\\maple-corpus\\work\\utility-plan\\m4-amend\\fwd\\ gate.json, gate.txt.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.append(str(HERE))
import amend_hands as AH  # noqa: E402
import likeness as L  # noqa: E402
import m2_gate as M  # noqa: E402
import m2_noise as N  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\utility-plan\m4-amend\fwd")
REC = {"FWD1": Path(r"F:\dev\maple-corpus\card\20261219_002407_card\keys.jsonl"),
       "FWD2": Path(r"C:\Users\Yoav\dev\neuro\runs\_from_deleted_worktrees\card-build\card\20261218_234219_card_1\keys.jsonl")}
SIT = {"FWD2": (176.0, 310.1)}          # the still sit (the largest gap: 176.0 -> 310.1 s)
ROLES = {"left": "left", "right": "right", "up": "up", "down": "down", "space": "attack", "q": "basic",
         "shift": "jump", "z": "loot", "delete": "hp", "end": "mp", "insert": "buff:Recovery",
         "home": "buff:Nimble Feet"}
SWING = 0.75
GS = ("JJ2-1", "JJ2-2", "JJ2-3")
EXTRA = ("chord.share", "chord.attack_first", "chord.upgap", "jump.with_shot", "jumpheld.walk", "jumpheld.none",
         "walk.tap", "walk.hold|long", "atk.gap", "atk.since_atk_up", "jump.since_jump_up", "hold.attack|chord",
         "hold.attack|alone", "hold.jump|shot", "hold.jump|noshot", "ev.per_min")


def load(name: str) -> list:
    ev = [json.loads(s) for s in REC[name].read_text(encoding="utf-8").splitlines() if s.strip()]
    return [{"t": e["t"], "key": e["key"], "down": e["down"]} for e in ev if e["key"] not in ("f7", "f8")]


def span(ev: list) -> tuple:
    return ev[0]["t"], ev[-1]["t"] + 1e-6


def cut_sit(iv: list, sit) -> list:
    out = []
    for a, b in iv:
        if sit and a < sit[1] and b > sit[0]:
            if sit[0] - a > 1:
                out.append((a, sit[0]))
            if b - sit[1] > 1:
                out.append((sit[1], b))
        else:
            out.append((a, b))
    return out


def pieces(iv: list, length: float) -> list:
    """Consecutive pieces of `length` s of play time over the intervals (a last piece kept at >= 75 %)."""
    out, cur, have = [], [], 0.0
    for a, b in iv:
        s = a
        while s < b:
            take = min(b - s, length - have)
            cur.append((s, s + take))
            have += take
            s += take
            if have >= length - 1e-9:
                out.append(cur)
                cur, have = [], 0.0
    if cur and have >= 0.75 * length:
        out.append(cur)
    return out


def steady(ev: list) -> float:
    m = L.steady(ev, "space", lambda t: SWING)["median"]
    return np.nan if m is None else m


def cand(ev: list, iv: list, G: str, seed: int = 0) -> dict:
    g = M.gref(G)
    ev = L.clip(ev, iv)
    S = L.stats(ev, iv, ROLES, L.BANK_GRID, seed=seed)
    d, j = M.hand(S, g["S"])
    a = L.cv_auc(L.windows(ev, iv, ROLES, L.BANK_GRID, seed=seed), g["W"])
    return {"d": d, "j": j, "auc": a, "rhythm": steady(ev), "S": S}


def verdict(sc: dict) -> dict:
    hand = {n: r for n, r in sc.items() if n in M.HAND and r["judged"]}
    unusual = sorted(n for n, r in hand.items() if r["p"] is not None and r["p"] < 0.05)
    beyond = sorted(n for n, r in hand.items() if r["p"] == 0.0)
    ap = sc["auc"]["p"]
    return {"judged": len(hand), "unusual": unusual, "beyond": beyond, "auc": sc["auc"]["value"], "auc_p": ap,
            "rhythm": sc["rhythm"]["value"], "rhythm_p": sc["rhythm"]["p"],
            "pass": len(unusual) <= 2 and not beyond and (ap is None or ap >= 0.05)}


def jj2_null() -> dict:
    out = {}
    for F in GS:
        for G in GS:
            if F != G:
                z = np.load(M.CACHE / f"{F}__{G}.npz")
                out[(F, G)] = {k: z[k] for k in ("D", "J", "auc", "rhythm", "bz", "boff")}
    return out


def pool(null: dict, G: str, exclude: set) -> dict:
    Fs = [F for F in GS if F != G and F not in exclude]
    rows, share = {}, {}
    total = sum(len(null[(F, G)]["J"]) for F in Fs)
    for i, n in enumerate(M.HAND):
        rows[n] = np.concatenate([null[(F, G)]["D"][null[(F, G)]["J"][:, i], i] for F in Fs])
        share[n] = len(rows[n]) / total
    a = np.concatenate([null[(F, G)]["auc"] for F in Fs])
    rows["auc"] = a[~np.isnan(a)]
    r = np.concatenate([null[(F, G)]["rhythm"] for F in Fs])
    rows["rhythm"] = r[~np.isnan(r)]
    rows["rhythm+G"] = rows["rhythm"]
    return {"F": Fs, "rows": rows, "share": share}


def boot_one(args):
    name, iv, G, reps, block_s = args
    ev = load(name)
    blocks, _ = N.cut_blocks(ev, iv, block_s)
    blen = np.array([y - x for x, y, _ in blocks])
    gd = M.gref(G)["dur"]
    rng = np.random.default_rng(7919 * (1 + list(REC).index(name)) + 31 * GS.index(G))
    D = np.full((reps, len(M.HAND)), np.nan)
    J = np.zeros((reps, len(M.HAND)), bool)
    auc, ry = np.full(reps, np.nan), np.full(reps, np.nan)
    for r in range(reps):
        order, tot = [], 0.0
        while tot < gd:
            i = int(rng.integers(0, len(blocks)))
            order.append(i)
            tot += blen[i]
        e2, iv2, _ = N.lay(blocks, order)
        c = cand(e2, iv2, G, seed=5000 + r)
        D[r], J[r], auc[r], ry[r] = c["d"], c["j"], c["auc"], c["rhythm"]
    return name, G, {"D": D, "J": J, "auc": auc, "rhythm": ry, "nblocks": len(blocks)}


def score_arrays(D, J, auc, ry, P: dict, G: str) -> list:
    out = []
    for r in range(len(D)):
        c = {"d": D[r], "j": J[r], "auc": auc[r], "rhythm": ry[r]}
        out.append(verdict(M.score(c, P, G)))
    return out


def summ(v) -> dict:
    v = np.asarray([x for x in v if x is not None and not (isinstance(x, float) and math.isnan(x))], float)
    if not len(v):
        return {"n": 0}
    p = np.percentile(v, [5, 50, 95])
    return {"n": int(len(v)), "min": round(float(v.min()), 3), "p5": round(float(p[0]), 3),
            "p50": round(float(p[1]), 3), "p95": round(float(p[2]), 3), "max": round(float(v.max()), 3)}


def double_taps(ev: list, iv: list) -> tuple:
    a = sorted(e["t"] for e in L.clip(ev, iv) if e["key"] == "space" and e["down"])
    n = sum(1 for x, y in zip(a, a[1:]) if y - x < 0.3)
    return n, len(a)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=200)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--block", type=float, default=30.0)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    null = jj2_null()
    res = {"pieces": [], "boot": {}, "baseline": {}, "auc_user": {}, "device": {}, "extras": {}, "raw": {}}
    lines = []
    P_both = {G: pool(null, G, set()) for G in GS}

    # ------------------------------------------------------------------ A. pieces, unchanged
    streams = {}
    for name in REC:
        ev = load(name)
        iv = [span(ev)]
        streams[name] = (ev, iv)
        if name in SIT:
            streams[name + "-nosit"] = (ev, cut_sit(iv, SIT[name]))
    for G in GS:
        gd = M.gref(G)["dur"]
        for sname, (ev, iv) in streams.items():
            cands = [(f"{sname}.whole", iv)] + [(f"{sname}.p{i + 1}", p) for i, p in enumerate(pieces(iv, gd))]
            for cn, civ in cands:
                c = cand(ev, civ, G)
                sc = M.score(c, P_both[G], G)
                v = verdict(sc)
                res["pieces"].append({"C": cn, "G": G, "iv": civ, "len": round(sum(y - x for x, y in civ), 1),
                                      "verdict": v, "rows": sc})
    # the user's own: a third unchanged against G, pool = the remaining third (m2_gate's "user" cases)
    for G in GS:
        for C in GS:
            if C == G:
                continue
            s = M.R.stretch(C)
            c = M.candidate(s["keys"], s, G)
            sc = M.score(c, pool(null, G, {C}), G)
            res["pieces"].append({"C": C, "G": G, "len": round(M.gref(C)["dur"], 1), "verdict": verdict(sc),
                                  "rows": sc})
            res["auc_user"][f"{C} vs {G}"] = round(float(L.cv_auc(M.gref(C)["W"], M.gref(G)["W"])), 3)
    # FWD1 vs FWD2, and each FWD against the whole JJ2 capture
    W = {n: L.windows(ev, iv, ROLES, L.BANK_GRID) for n, (ev, iv) in streams.items()}
    res["auc_user"]["FWD1 vs FWD2"] = round(float(L.cv_auc(W["FWD1"], W["FWD2"])), 3)
    WJ = np.vstack([M.gref(G)["W"] for G in GS])
    for n in W:
        res["auc_user"][f"{n} vs JJ2 whole"] = round(float(L.cv_auc(W[n], WJ)), 3)

    # ------------------------------------------------------------------ B. bootstrap
    jobs = [(n, [span(load(n))], G, a.reps, a.block) for n in REC for G in GS]
    with Pool(a.workers) as pl:
        for name, G, z in pl.imap_unordered(boot_one, jobs):
            np.savez(OUT / f"boot_{name}__{G}.npz", **z)
            b1 = score_arrays(z["D"], z["J"], z["auc"], z["rhythm"], P_both[G], G)
            b2 = {F: score_arrays(z["D"], z["J"], z["auc"], z["rhythm"], pool(null, G, set(GS) - {G, F}), G)
                  for F in GS if F != G}
            rows = {}
            for i, n in enumerate(M.HAND):
                vals = z["D"][z["J"][:, i], i]
                rows[n] = {"value": summ(vals), "null": summ(P_both[G]["rows"][n]),
                           "share_unusual": round(float(np.mean([n in v["unusual"] for v in b1])), 3),
                           "share_beyond": round(float(np.mean([n in v["beyond"] for v in b1])), 3),
                           "judged_share": round(float(z["J"][:, i].mean()), 3)}
            rows["auc"] = {"value": summ(z["auc"]), "null": summ(P_both[G]["rows"]["auc"]),
                           "share_unusual": round(float(np.mean([(v["auc_p"] or 1) < 0.05 for v in b1])), 3)}
            rows["rhythm"] = {"value": summ(z["rhythm"]), "null": summ(P_both[G]["rows"]["rhythm"])}
            res["boot"][f"{name}|{G}"] = {
                "reps": a.reps, "nblocks": int(z["nblocks"]), "rows": rows,
                "pass_B1": round(float(np.mean([v["pass"] for v in b1])), 3),
                "n_unusual_B1": summ([len(v["unusual"]) for v in b1]),
                "n_beyond_B1": summ([len(v["beyond"]) for v in b1]),
                "pass_B2": {F: round(float(np.mean([v["pass"] for v in b2[F]])), 3) for F in b2}}
            print(name, G, "B1 pass", res["boot"][f"{name}|{G}"]["pass_B1"], flush=True)

    # ------------------------------------------------------------------ C. the user's baseline for B2
    for G in GS:
        for F in GS:
            if F == G:
                continue
            other = [H for H in GS if H not in (F, G)]
            P = pool(null, G, {F})
            z = null[(F, G)]
            v = score_arrays(z["D"], z["J"], z["auc"], z["rhythm"], P, G)
            res["baseline"][f"{F} re-sampled vs {G}, range from {other[0]}"] = {
                "pass": round(float(np.mean([x["pass"] for x in v])), 3),
                "n_unusual": summ([len(x["unusual"]) for x in v]), "reps": len(v)}

    # ------------------------------------------------------------------ device, raw values, extras
    from capload import Cap  # noqa: E402
    jj = Cap("20261210_001917_1#0", need_state=False).keys
    for n, ev in (("FWD1", load("FWD1")), ("FWD2", load("FWD2")), ("JJ2 capture", jj)):
        t = np.sort([e["t"] for e in ev])
        d = np.diff(t) * 1000
        d = d[(d > 0) & (d < 2000)]
        R_at = {}
        for T in (1.0, 7.5, 8.0, 15.625):
            ph = 2 * np.pi * (d % T) / T
            R_at[str(T)] = round(float(np.hypot(np.cos(ph).mean(), np.sin(ph).mean())), 3)
        res["device"][n] = {**L.device(ev), "R_at_ms": R_at,
                            "top": [(p, round(r, 3)) for r, p in L.grid_diffs(t)] if hasattr(L, "grid_diffs") else None,
                            "sub_ms_digits": round(float(np.mean(np.abs(np.round(t * 1e4) - t * 1e4) < 1e-6)), 3)}
    for n, (ev, iv) in list(streams.items()) + [(G, (M.R.stretch(G)["keys"], M.R.stretch(G)["iv"])) for G in GS]:
        kr = ROLES if n.startswith("FWD") else M.R.stretch(n)["key_role"]
        S = L.stats(L.clip(ev, iv), iv, kr, L.BANK_GRID, seed=0)
        res["raw"][n] = {k: AH.short(S[k]) for k in M.HAND if k in S}
        res["extras"][n] = {k: AH.short(S[k]) for k in EXTRA if k in S}
        dt, na = double_taps(ev, iv)
        res["extras"][n]["double_tap (space within 0.3 s)"] = f"{dt} of {na} ({100 * dt / max(na, 1):.1f}%)"

    (OUT / "gate.json").write_text(json.dumps(res, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist")
                                               else float(o) if isinstance(o, np.floating) else bool(o)
                                               if isinstance(o, np.bool_) else str(o)), encoding="utf-8")
    print("written", OUT / "gate.json")


if __name__ == "__main__":
    main()
