"""PLAN-motor step M2: THE REPLACEMENT GATE'S REFERENCE RANGES AND POWER, from the user's data and today's KeyDriver
only (no stream of the new Motor is loaded, generated or read anywhere in this file).

    python tools/brain/m2_gate.py [--reps 1000] [--block 30] [--workers 8] [--only-null] [--report-only]

1. THE NULL (the user's own range), per ordered pair (F, G) of two different stretches of one state (REF1-8, JJ2-1..3,
   M1-3; 56 + 6 + 6 = 68 pairs): `--reps` times F is block-bootstrapped (m2_noise.cut_blocks at ~`--block` s; blocks
   drawn with replacement and laid back to back by m2_noise.lay until the laid blocks' own length reaches G's
   duration), dither seed 1000 + the replicate, and held against G (dither seed 0): the 20 hand statistics' distance
   (AH.compare; judged at likeness.MIN_N cases a side), the classifier AUC (cv_auc(windows(rep), windows(G))), the
   replicate's steady-rhythm median (each event's swing at its ORIGINAL time in F), blind's per-window n R^2 (role keys,
   1/30 s, 60 s windows). Cached per pair: gate\\cache\\<F>__<G>.npz.
2. THE CASES (candidate C in the bot's place, graded stretch G; null for a row = the replicates of every pair (F, G)
   with F neither G nor C's source; p = the share of the null's judged values at or above the candidate's; the rhythm:
   two-sided position in the null of rhythm medians, and the variant with G's own bootstrap replicates added):
   user = every ordered pair (C, G) of one state, C's keys unchanged (68; `marked` = G graded and C fitted, 16);
   keydriver = resynth.synth(X, None, seed, "old") for every X, seeds 1-3, against G = X, and "together" = the median
   over the seeds of each row's value; D1-D6 = a user case with one thing broken (see `degrade`).
3. The tick checks (section 4 of the brief): blind's per-window n R^2 on the user's 14 stretches, the KeyDriver's
   streams and D2 / D3, three summaries (count over 3 ~ Binomial(N, e^-3); sum ~ Gamma(N, 1); max ~ the Exp(1) max of
   N), the Exp(1) claim checked, "three seeds together"; tick_phase's n R^2 on D2 / D3 / the KeyDriver.

Outputs: F:\\dev\\maple-corpus\\work\\motor\\m2\\gate\\ cache\\, cases.json, null.json, null.md, power.md, ticks.json,
ticks.md. CPU only, deterministic (fixed seeds).
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.append(str(HERE))
import amend_hands as AH  # noqa: E402
import likeness as L  # noqa: E402
import m2_noise as N  # noqa: E402
import resynth as R  # noqa: E402
from style_fit import FIT, GRADE  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\motor\m2\gate")
CACHE = OUT / "cache"
TICK = 1 / 30
STATES = {"REF": [f"REF{i}" for i in range(1, 9)], "JJ2": ["JJ2-1", "JJ2-2", "JJ2-3"], "M": ["M1", "M2", "M3"]}
STATE_OF = {x: s for s, xs in STATES.items() for x in xs}
HAND = list(L.HAND)
ROWS = HAND + ["auc", "rhythm"]
DEGR = ["D1", "D2", "D3", "D4", "D5x1.10", "D5x1.25", "D5x1.50", "D6"]
RANGE_MIN_SHARE = 0.05        # a hand row is judged only when at least this share of its range's re-samples is (E5 e)


def pairs() -> list:
    return [(f, g) for xs in STATES.values() for f in xs for g in xs if f != g]


def dur(s: dict) -> float:
    return sum(b - a for a, b in s["iv"])


# ==================================================================================================== measures
_G: dict = {}


def gref(name: str) -> dict:
    """G's own statistics (dither seed 0), windows, rhythm."""
    if name not in _G:
        s = R.stretch(name)
        _G[name] = {"S": L.stats(s["keys"], s["iv"], s["key_role"], L.BANK_GRID, seed=0),
                    "W": L.windows(s["keys"], s["iv"], s["key_role"], L.BANK_GRID, seed=0),
                    "dur": dur(s), "rhythm": R.rhythm(s, s["keys"])["median"]}
    return _G[name]


def hand(S: dict, SG: dict) -> tuple:
    """-> (distance[20] NaN where none, judged[20])."""
    d = np.full(len(HAND), np.nan)
    j = np.zeros(len(HAND), bool)
    for i, n in enumerate(HAND):
        if n not in S or n not in SG:
            continue
        x = AH.compare(S[n], SG[n])[0]
        if x is None:
            continue
        d[i] = x
        kind = SG[n][0]
        j[i] = min(L.count(S[n]), L.count(SG[n])) >= L.MIN_N[kind]
    return d, j


def blind_z(events: list, win_s: float = 60.0) -> list:
    """likeness.blind's per-window n R^2 values (same windows, same 10-event minimum)."""
    if not events:
        return []
    t = np.sort(np.array([e["t"] for e in events], float))
    z = []
    for w0 in np.arange(t.min(), t.max(), win_s):
        s = t[(t >= w0) & (t < w0 + win_s)]
        if len(s) < 10:
            continue
        ph = 2 * np.pi * (s % TICK) / TICK
        z.append(len(s) * float(np.cos(ph).mean() ** 2 + np.sin(ph).mean() ** 2))
    return z


def candidate(ev: list, s: dict, G: str, seed: int = 0) -> dict:
    """A candidate stream on s's clock (s = its source stretch: roles, intervals, the swing) held against G."""
    g = gref(G)
    kr = s["key_role"]
    ev = L.clip(ev, s["iv"])
    S = L.stats(ev, s["iv"], kr, L.BANK_GRID, seed=seed)
    d, j = hand(S, g["S"])
    a = L.cv_auc(L.windows(ev, s["iv"], kr, L.BANK_GRID, seed=seed), g["W"])
    ry = R.rhythm(s, ev)["median"]
    return {"d": d, "j": j, "auc": a, "rhythm": np.nan if ry is None else ry}


# ==================================================================================================== 1. the null
def null_pair(args) -> str:
    F, G, reps, block_s = args
    path = CACHE / f"{F}__{G}.npz"
    if path.exists():
        z = np.load(path)
        if int(z["reps"]) == reps and float(z["block_s"]) == block_s:
            return f"{F} {G} cached"
    t0 = time.time()
    s = R.stretch(F)
    g = gref(G)
    kr, ak = s["key_role"], s["roles"]["attack"]
    blocks, info = N.cut_blocks(s["keys"], s["iv"], block_s)
    blen = np.array([y - x for x, y, _ in blocks])
    names = list(STATE_OF)
    rng = np.random.default_rng(100003 * names.index(F) + 1009 * names.index(G) + 7)
    D = np.full((reps, len(HAND)), np.nan)
    J = np.zeros((reps, len(HAND)), bool)
    auc, ry, laid, nb = np.full(reps, np.nan), np.full(reps, np.nan), np.zeros(reps), np.zeros(reps, int)
    bz, boff = [], [0]
    for r in range(reps):
        order, tot = [], 0.0
        while tot < g["dur"]:
            i = int(rng.integers(0, len(blocks)))
            order.append(i)
            tot += blen[i]
        ev, iv, starts = N.lay(blocks, order)
        laid[r], nb[r] = iv[0][1] - iv[0][0], len(order)
        S = L.stats(ev, iv, kr, L.BANK_GRID, seed=1000 + r)
        D[r], J[r] = hand(S, g["S"])
        auc[r] = L.cv_auc(L.windows(ev, iv, kr, L.BANK_GRID, seed=1000 + r), g["W"])
        ot = N.orig_time(starts)
        m = L.steady(ev, ak, lambda t: s["state"].at(ot(t))[0])["median"]
        ry[r] = np.nan if m is None else m
        z = blind_z([e for e in ev if e["key"] in kr])
        bz += z
        boff.append(len(bz))
    CACHE.mkdir(parents=True, exist_ok=True)
    np.savez(path, reps=reps, block_s=block_s, D=D, J=J, auc=auc, rhythm=ry, laid=laid, nblocks=nb,
             bz=np.array(bz), boff=np.array(boff), info=json.dumps(info), g_dur=g["dur"])
    return f"{F} {G} {reps} reps in {time.time() - t0:.0f} s"


def load_null() -> dict:
    out = {}
    for F, G in pairs():
        z = np.load(CACHE / f"{F}__{G}.npz")
        out[(F, G)] = {k: z[k] for k in ("D", "J", "auc", "rhythm", "laid", "nblocks", "bz", "boff")}
        out[(F, G)]["info"] = json.loads(str(z["info"]))
        out[(F, G)]["g_dur"] = float(z["g_dur"])
    return out


def pool_of(null: dict, G: str, exclude: set) -> dict:
    """The pooled null for graded G over every F of its state not in `exclude` (G itself always out)."""
    Fs = [F for F in STATES[STATE_OF[G]] if F != G and F not in exclude]
    rows, share = {}, {}
    total = sum(len(null[(F, G)]["J"]) for F in Fs)
    for i, n in enumerate(HAND):
        rows[n] = np.concatenate([null[(F, G)]["D"][null[(F, G)]["J"][:, i], i] for F in Fs])
        share[n] = len(rows[n]) / total if total else 0.0
    rows["auc"] = np.concatenate([null[(F, G)]["auc"] for F in Fs])
    rows["auc"] = rows["auc"][~np.isnan(rows["auc"])]
    rows["rhythm"] = np.concatenate([null[(F, G)]["rhythm"] for F in Fs])
    rows["rhythm"] = rows["rhythm"][~np.isnan(rows["rhythm"])]
    own = np.concatenate([null[(G, H)]["rhythm"] for H in STATES[STATE_OF[G]] if H != G])
    rows["rhythm+G"] = np.concatenate([rows["rhythm"], own[~np.isnan(own)]])
    rows["blind_z"] = np.concatenate([null[(F, G)]["bz"] for F in Fs])
    return {"F": Fs, "rows": rows, "share": share}


def q(v: np.ndarray) -> dict:
    if len(v) == 0:
        return {"n": 0}
    p = np.percentile(v, [5, 50, 95, 99, 99.5])
    return {"n": int(len(v)), "min": float(v.min()), "p5": float(p[0]), "p50": float(p[1]), "p95": float(p[2]),
            "p99": float(p[3]), "p99.5": float(p[4]), "max": float(v.max())}


def p_upper(v: float, nul: np.ndarray):
    if v is None or (isinstance(v, float) and math.isnan(v)) or len(nul) == 0:
        return None
    return float(np.mean(nul >= v))


def p_two(v: float, nul: np.ndarray):
    if v is None or (isinstance(v, float) and math.isnan(v)) or len(nul) == 0:
        return None
    return float(min(1.0, 2 * min(np.mean(nul <= v), np.mean(nul >= v))))


def score(c: dict, pool: dict, G: str) -> dict:
    """A candidate's rows against a pooled null. A hand row is judged only when the candidate's side is (MIN_N cases)
    AND at least RANGE_MIN_SHARE of the range's re-samples are judged (decision 1 of 2026-12-11: a range of almost no
    values - JJ2-2's `hold.buff`, 2 of 2,000 - says nothing)."""
    out = {}
    for i, n in enumerate(HAND):
        nul = pool["rows"][n]
        v = None if math.isnan(c["d"][i]) else float(c["d"][i])
        sh = pool.get("share", {}).get(n, 1.0)
        j = bool(c["j"][i]) and sh >= RANGE_MIN_SHARE
        qq = q(nul)
        out[n] = {"value": v, "judged": j, "p": p_upper(v, nul) if j else None, "null_n": qq["n"],
                  "null_share": round(sh, 4), "null": {k: qq.get(k) for k in ("p50", "p95", "p99", "max")}}
    nul = pool["rows"]["auc"]
    qq = q(nul)
    a = None if math.isnan(c["auc"]) else float(c["auc"])
    out["auc"] = {"value": a, "judged": a is not None, "p": p_upper(a, nul), "null_n": qq["n"],
                  "null": {k: qq.get(k) for k in ("p50", "p95", "p99", "max")}}
    nul, nul2 = pool["rows"]["rhythm"], pool["rows"]["rhythm+G"]
    r = None if math.isnan(c["rhythm"]) else float(c["rhythm"])
    qq = q(nul)
    out["rhythm"] = {"value": r, "judged": r is not None, "p": p_two(r, nul), "p_with_G": p_two(r, nul2),
                     "G_rhythm": gref(G)["rhythm"], "null_n": qq["n"], "null_n_with_G": int(len(nul2)),
                     "null": {k: qq.get(k) for k in ("min", "p5", "p50", "p95", "max")}}
    return out


# ==================================================================================================== degradations
def press_list(events: list, kr: dict) -> list:
    """[(key, down index, up index or None)] of the role keys' presses, in the events' order (events sorted by t)."""
    down, out = {}, []
    for i, e in enumerate(events):
        k = e["key"]
        if k not in kr:
            continue
        if e["down"]:
            if k in down:
                continue
            down[k] = len(out)
            out.append([k, i, None])
        elif k in down:
            out[down.pop(k)][2] = i
    return out


def chords(pl: list, t: list, ah: dict) -> list:
    """[(attack press index, jump press index)] by amend_hands' rule: the jump down nearest the attack down within
    0.25 s."""
    J = [(t[p[1]], n) for n, p in enumerate(pl) if ah.get(p[0]) == "jump"]
    jd = np.array([x for x, _ in J])
    out = []
    for n, p in enumerate(pl):
        if ah.get(p[0]) != "attack":
            continue
        a = t[p[1]]
        if not len(jd):
            continue
        k = int(np.argmin(np.abs(jd - a)))
        if abs(jd[k] - a) <= 0.25:
            out.append((n, J[k][1]))
    return out


def no_overlap(pl: list, t: list) -> int:
    """Each key's presses kept apart: an up after the key's next down is pulled to 1 ms before it; -> how many."""
    by, clipped = {}, 0
    for p in pl:
        by.setdefault(p[0], []).append(p)
    for ps in by.values():
        ps.sort(key=lambda p: t[p[1]])
        for a, b in zip(ps, ps[1:]):
            if a[2] is not None and t[a[2]] >= t[b[1]] - 0.0005:
                t[a[2]] = max(t[a[1]] + 0.001, t[b[1]] - 0.001)
                clipped += 1
    return clipped


def rebuild(events: list, t: list) -> list:
    order = sorted(range(len(events)), key=lambda i: (t[i], i))
    return [{"t": float(t[i]), "key": events[i]["key"], "down": events[i]["down"]} for i in order]


def snap(events: list, kr: dict, lag=None) -> tuple:
    """D2 (lag None): every event up to the next 1/30 s tick; D3 (lag = rng): the next tick + 5 ms + U(0, 8 ms). A
    key's up at least one tick after its down, a key's next down not before its last up."""
    k = [math.ceil(e["t"] / TICK - 1e-9) for e in events]
    pl = press_list(events, kr)
    by, moved = {}, 0
    for p in pl:
        by.setdefault(p[0], []).append(p)
    for ps in by.values():
        last_up = -10 ** 12
        for key, di, ui in ps:
            if k[di] < last_up:
                k[di] = last_up
                moved += 1
            if ui is not None:
                if k[ui] < k[di] + 1:
                    k[ui] = k[di] + 1
                    moved += 1
                last_up = k[ui]
    t = [x * TICK for x in k]
    if lag is not None:
        t = [x + 0.005 + float(lag.uniform(0, 0.008)) for x in t]
        for ps in by.values():                                     # one key's order kept within a shared tick
            last = -1e18
            for key, di, ui in ps:
                t[di] = max(t[di], last)
                if ui is not None:
                    t[ui] = max(t[ui], t[di] + 0.001)
                    last = t[ui]
    return rebuild(events, t), {"forced_moves": moved}


def degrade(kind: str, s: dict, seed: int) -> tuple:
    """-> (events, info). Every degradation starts from s's own keys (sorted by t)."""
    ev = sorted(s["keys"], key=lambda e: e["t"])
    kr = s["key_role"]
    ah = L.ah_roles(kr)
    rng = np.random.default_rng(seed)
    if kind == "D2":
        return snap(ev, kr)
    if kind == "D3":
        return snap(ev, kr, rng)
    t = [e["t"] for e in ev]
    pl = press_list(ev, kr)
    info = {}
    if kind in ("D1", "D6"):
        ch = [(a, j) for a, j in chords(pl, t, ah)]
        info["chords"] = len(ch)
        if kind == "D1":
            idx = [a for a, _ in ch if pl[a][2] is not None]
            h = np.array([t[pl[a][2]] - t[pl[a][1]] for a in idx])
            h = h[rng.permutation(len(h))]
            for a, x in zip(idx, h):
                t[pl[a][2]] = t[pl[a][1]] + float(x)
        else:
            off = float(np.median([t[pl[a][1]] - t[pl[j][1]] for a, j in ch]))
            info["median_offset"] = off
            skipped, last = 0, {}
            for a, j in sorted(ch, key=lambda x: t[pl[x[0]][1]]):
                key, di, ui = pl[a]
                nd = t[pl[j][1]] + off
                if key in last and nd <= last[key] + 0.002:
                    skipped += 1
                    continue
                hold = None if ui is None else t[ui] - t[di]
                t[di] = nd
                if ui is not None:
                    t[ui] = nd + hold
                last[key] = nd
            info["moves_skipped_duplicate"] = skipped
    elif kind == "D4":
        fams = {}
        for n, p in enumerate(pl):
            if p[2] is not None and p[0] in ah:
                fams.setdefault(ah[p[0]], []).append(n)
        for f, idx in fams.items():
            h = np.array([t[pl[n][2]] - t[pl[n][1]] for n in idx])
            h = h[rng.permutation(len(h))]
            for n, x in zip(idx, h):
                t[pl[n][2]] = t[pl[n][1]] + float(x)
    elif kind.startswith("D5"):
        f = float(kind[3:])
        for p in pl:
            if p[2] is not None and ah.get(p[0]) in ("attack", "jump"):
                t[p[2]] = t[p[1]] + f * (t[p[2]] - t[p[1]])
    info["ups_clipped_to_next_down"] = no_overlap(pl, t)
    return rebuild(ev, t), info


# ==================================================================================================== 4. tick checks
def binom_sf(k: int, n: int, p: float) -> float:
    """P(X >= k), X ~ Binomial(n, p)."""
    return float(sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1)))


def gamma_sf(x: float, n: int) -> float:
    """P(S >= x), S ~ Gamma(n, 1) (n integer: Poisson sum)."""
    term, tot = 1.0, 1.0
    for i in range(1, n):
        term *= x / i
        tot += term
    return float(min(1.0, math.exp(-x) * tot)) if x < 700 else 0.0


def summaries(z: list) -> dict:
    z = np.asarray(z, float)
    n = len(z)
    if n == 0:
        return {"N": 0}
    k = int((z > 3).sum())
    return {"N": n, "over3": k, "share_over3": round(k / n, 4), "p_count": binom_sf(k, n, math.exp(-3)),
            "sum": round(float(z.sum()), 3), "p_sum": gamma_sf(float(z.sum()), n),
            "max": round(float(z.max()), 3), "p_max": float(1 - (1 - math.exp(-z.max())) ** n),
            "old_rule_met": bool(k / n <= 0.10)}


def tick_nr2(events: list, ticks) -> dict:
    """likeness.tick_phase's R, unrounded: n R^2 and its Exp(1) p."""
    ticks = np.asarray(ticks, float)
    t = np.array([e["t"] for e in events], float)
    i = np.searchsorted(ticks, t, "right") - 1
    ok = (i >= 0) & (i + 1 < len(ticks))
    ph = 2 * np.pi * (t[ok] - ticks[i[ok]]) / (ticks[i[ok] + 1] - ticks[i[ok]])
    n = int(ok.sum())
    if n == 0:
        return {"n": 0}
    Rr = float(np.hypot(np.cos(ph).mean(), np.sin(ph).mean()))
    return {"n": n, "R": round(Rr, 5), "nR2": round(n * Rr * Rr, 3), "p_exp": float(math.exp(-n * Rr * Rr)),
            "old_bound": round(math.sqrt(3 / n), 5), "old_met": bool(Rr <= math.sqrt(3 / n))}


def grid_for(events: list) -> np.ndarray:
    t = [e["t"] for e in events]
    return np.arange(math.floor(min(t) / TICK) - 1, math.ceil(max(t) / TICK) + 2) * TICK


def ticks_part() -> dict:
    res = {"user": {}, "keydriver": {}, "D2": {}, "D3": {}, "exp1_check": {}, "user_triples": {}}
    role = lambda s, ev: [e for e in L.clip(ev, s["iv"]) if e["key"] in s["key_role"]]  # noqa: E731
    allz = []
    for X in STATE_OF:
        s = R.stretch(X)
        ev = role(s, s["keys"])
        z = blind_z(ev)
        allz += z
        res["user"][X] = {"z": [round(x, 4) for x in z], **summaries(z), "tick_abs_grid": tick_nr2(ev, grid_for(ev))}
        kds = []
        for seed in (1, 2, 3):
            kd = R.synth(X, None, seed, "old")
            e2 = role(s, kd["keys"])
            kds.append((e2, kd["ticks"]))
            z = blind_z(e2)
            res["keydriver"][f"{X}/s{seed}"] = {"z": [round(x, 4) for x in z], **summaries(z),
                                                "tick": tick_nr2(e2, kd["ticks"])}
        zz = sum((blind_z(e) for e, _ in kds), [])
        res["keydriver"][f"{X}/together"] = {**summaries(zz),
                                             "tick_pooled": tick_nr2(sum((e for e, _ in kds), []), kds[0][1]),
                                             "tick_each_nR2": [res["keydriver"][f"{X}/s{k}"]["tick"]["nR2"] for k in (1, 2, 3)]}
        d2, _ = degrade("D2", s, 0)
        e2 = role(s, d2)
        z = blind_z(e2)
        res["D2"][X] = {"z": [round(x, 4) for x in z], **summaries(z), "tick": tick_nr2(e2, grid_for(e2))}
        d3s = []
        for seed in (1, 2, 3):
            d3, _ = degrade("D3", s, 500 + seed)
            e3 = role(s, d3)
            d3s.append(e3)
            z = blind_z(e3)
            res["D3"][f"{X}/s{seed}"] = {"z": [round(x, 4) for x in z], **summaries(z), "tick": tick_nr2(e3, grid_for(e3))}
        zz = sum((blind_z(e) for e in d3s), [])
        pooled = sum(d3s, [])
        res["D3"][f"{X}/together"] = {**summaries(zz), "tick_pooled": tick_nr2(pooled, grid_for(pooled))}
    # the Exp(1) claim on the user's 14 stretches' windows
    z = np.sort(np.asarray(allz))
    qs = [0.1, 0.25, 0.5, 0.75, 0.9, 0.95, 0.99]
    ecdf = np.arange(1, len(z) + 1) / len(z)
    ks = float(np.max(np.maximum(np.abs(ecdf - (1 - np.exp(-z))), np.abs(ecdf - 1 / len(z) - (1 - np.exp(-z))))))
    res["exp1_check"] = {"windows": int(len(z)), "mean": round(float(z.mean()), 4), "sd": round(float(z.std()), 4),
                         "share_over3": round(float((z > 3).mean()), 4), "expected_over3": round(math.exp(-3), 4),
                         "qq": {str(p): [round(float(np.quantile(z, p)), 3), round(-math.log(1 - p), 3)] for p in qs},
                         "ks_D": round(ks, 4), "ks_crit_95": round(1.36 / math.sqrt(len(z)), 4)}
    # three different stretches of a state as three seeds
    for st, xs in STATES.items():
        out = []
        for tri in itertools.combinations(xs, 3):
            zz = sum((res["user"][x]["z"] for x in tri), [])
            sm = summaries(zz)
            ev = sum((role(R.stretch(x), R.stretch(x)["keys"]) for x in tri), [])
            out.append({"stretches": list(tri), **sm, "tick_pooled_abs_grid": tick_nr2(ev, grid_for(ev))})
        res["user_triples"][st] = out
    return res


# ==================================================================================================== the cases
def all_cases(null: dict) -> list:
    cases = []
    marked = {(c, g) for g, fs in GRADE.items() for c in fs}
    for C, G in pairs():
        s = R.stretch(C)
        pool = pool_of(null, G, {C})
        c = candidate(s["keys"], s, G)
        base = {"C": C, "G": G, "state": STATE_OF[G], "marked": (C, G) in marked, "pool": pool["F"]}
        cases.append({"kind": "user", **base, "rows": score(c, pool, G)})
        for k, kind in enumerate(DEGR):
            ev, info = degrade(kind, s, 1000 * (k + 1) + list(STATE_OF).index(C))
            cases.append({"kind": kind, **base, "info": info, "rows": score(candidate(ev, s, G), pool, G)})
    for X in STATE_OF:
        s = R.stretch(X)
        pool = pool_of(null, X, set())
        cs = []
        for seed in (1, 2, 3):
            kd = R.synth(X, None, seed, "old")
            c = candidate(kd["keys"], s, X)
            cs.append(c)
            cases.append({"kind": f"keydriver_s{seed}", "C": f"KD({X})", "G": X, "state": STATE_OF[X],
                          "marked": X in GRADE, "pool": pool["F"], "info": {"events": len(kd["keys"]),
                                                                           "refused": kd["refused"]},
                          "rows": score(c, pool, X)})
        with np.errstate(all="ignore"):
            tog = {"d": np.nanmedian(np.vstack([c["d"] for c in cs]), axis=0),
                   "j": np.all(np.vstack([c["j"] for c in cs]), axis=0),
                   "auc": float(np.nanmedian([c["auc"] for c in cs])),
                   "rhythm": float(np.nanmedian([c["rhythm"] for c in cs]))}
        cases.append({"kind": "keydriver_together", "C": f"KD({X})", "G": X, "state": STATE_OF[X], "marked": X in GRADE,
                      "pool": pool["F"], "rows": score(tog, pool, X)})
    return cases


# ==================================================================================================== reports
def fmt(x, d=3):
    return "-" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.{d}f}"


def null_tables(null: dict) -> tuple:
    js, md = {}, ["# M2 gate: the user's own range (the null), pooled over ALL other stretches of the state\n",
                  "Per graded-stretch G: the block-bootstrap replicates of every other stretch F of its state held "
                  "against G (hand rows: judged replicates only; AUC; rhythm = the replicates' own steady-rhythm "
                  "medians, and `rhythm+G` with G's own bootstraps added; blind_z = the replicates' per-window n R^2).\n"]
    for G in STATE_OF:
        p = pool_of(null, G, set())
        js[G] = {"state": STATE_OF[G], "pool": p["F"], "G_rhythm": gref(G)["rhythm"],
                 "rows": {k: q(v) for k, v in p["rows"].items()}}
        md += [f"## {G} (pool: {', '.join(p['F'])}; G's own rhythm {gref(G)['rhythm']})\n",
               "| row | n | min | p5 | p50 | p95 | p99 | p99.5 | max |", "|---|---|---|---|---|---|---|---|---|"]
        for k, v in js[G]["rows"].items():
            dd = 4 if k.startswith("rhythm") else 3
            md.append(f"| {k} | {v['n']} | " + " | ".join(fmt(v.get(x), dd) for x in
                                                          ("min", "p5", "p50", "p95", "p99", "p99.5", "max")) + " |")
        md.append("")
    return js, "\n".join(md) + "\n"


def mmm(v: list) -> str:
    if not v:
        return "-"
    return f"{min(v)} / {np.median(v):g} / {max(v)}"


def power_md(cases: list, reps: int) -> str:
    kinds = ["user", "keydriver_s1", "keydriver_s2", "keydriver_s3", "keydriver_together"] + DEGR
    twin = {(c["C"], c["G"]): c for c in cases if c["kind"] == "user"}
    out = ["# M2 gate: power - judged hand rows with p < alpha, per kind of case\n",
           f"p = the share of the case's pooled null (replicates of every other F of the state but C's source; {reps} a "
           "pair) at or above the candidate's distance. `beyond max` = above every null value. Per kind: over its cases, "
           "min / median / max of the count, the full list (case = C>G), the rows most often below alpha, and for the "
           "degradations the count's increase over the clean twin (the same (C, G) as a user case). AUC: the share of "
           "null >= the candidate's AUC; rhythm: two-sided (and with G's own bootstraps: p_G).\n"]
    for alpha, lab in ((0.05, "0.05"), (0.01, "0.01"), (0.0, "beyond max")):
        out.append(f"## alpha = {lab}\n")
        hit = (lambda p: p is not None and p == 0.0) if alpha == 0 else (lambda p, a=alpha: p is not None and p < a)
        for kind in kinds:
            cs = [c for c in cases if c["kind"] == kind]
            for subset, cc in (("all", cs), ("marked", [c for c in cs if c["marked"]])):
                if not cc:
                    continue
                cnt, rows, judged, inc = [], {}, [], []
                lst = []
                for c in cc:
                    k = [n for n in HAND if c["rows"][n]["judged"] and hit(c["rows"][n]["p"])]
                    cnt.append(len(k))
                    judged.append(sum(c["rows"][n]["judged"] for n in HAND))
                    for n in k:
                        rows[n] = rows.get(n, 0) + 1
                    if kind in DEGR:
                        tw = twin[(c["C"], c["G"])]
                        k0 = [n for n in HAND if tw["rows"][n]["judged"] and hit(tw["rows"][n]["p"])]
                        inc.append(len(k) - len(k0))
                    lst.append(f"{c['C']}>{c['G']} {len(k)}")
                auc_hit = sum(hit(c["rows"]["auc"]["p"]) for c in cc)
                ry_hit = sum(hit(c["rows"]["rhythm"]["p"]) for c in cc)
                ryg_hit = sum(hit(c["rows"]["rhythm"]["p_with_G"]) for c in cc)
                top = ", ".join(f"{n} {v}" for n, v in sorted(rows.items(), key=lambda x: -x[1])[:8])
                out.append(f"**{kind} ({subset}, {len(cc)} cases; judged rows {mmm(judged)})**: rows below alpha "
                           f"min / median / max {mmm(cnt)}" + (f"; increase over the twin {mmm(inc)}" if inc else "")
                           + f"; AUC below alpha in {auc_hit}, rhythm {ry_hit} (with G: {ryg_hit}). Most often: {top or '-'}.")
                if subset == "all" or kind.startswith("keydriver"):
                    out.append(f"  - list: {'; '.join(lst)}")
            out.append("")
    # the AUC and rhythm p per case, compact
    out.append("## AUC and rhythm p per case (user and keydriver)\n")
    out.append("| kind | case | AUC | AUC p | rhythm | G's | p | p_G |")
    out.append("|---|---|---|---|---|---|---|---|")
    for c in cases:
        if c["kind"] in ("user",) and not c["marked"]:
            continue
        if c["kind"] in DEGR:
            continue
        a, r = c["rows"]["auc"], c["rows"]["rhythm"]
        out.append(f"| {c['kind']} | {c['C']}>{c['G']} | {fmt(a['value'])} | {fmt(a['p'])} | {fmt(r['value'], 4)} | "
                   f"{r['G_rhythm']} | {fmt(r['p'])} | {fmt(r['p_with_G'])} |")
    out.append("")
    # the degradations: per kind, the AUC / rhythm p distribution
    out.append("## The degradations' AUC and rhythm p over their 68 cases (min / median / max; twin's alongside)\n")
    for kind in DEGR:
        cs = [c for c in cases if c["kind"] == kind]
        ap = [c["rows"]["auc"]["p"] for c in cs if c["rows"]["auc"]["p"] is not None]
        rp = [c["rows"]["rhythm"]["p"] for c in cs if c["rows"]["rhythm"]["p"] is not None]
        out.append(f"- {kind}: AUC p {mmm([round(x, 3) for x in ap])}; rhythm p {mmm([round(x, 3) for x in rp])}")
    cs = [c for c in cases if c["kind"] == "user"]
    out.append(f"- user (twins): AUC p {mmm([round(c['rows']['auc']['p'], 3) for c in cs])}; rhythm p "
               f"{mmm([round(c['rows']['rhythm']['p'], 3) for c in cs if c['rows']['rhythm']['p'] is not None])}")
    return "\n".join(out) + "\n"


def ticks_md(t: dict) -> str:
    out = ["# M2 gate: the tick checks (no Motor stream)\n",
           "blind: per 60 s window n R^2 of the role keys' times at 1/30 s. Summaries over the N windows: count over 3 "
           "against Binomial(N, e^-3) (p_count = P(X >= k)); the sum against Gamma(N, 1) (p_sum); the largest against "
           "the Exp(1) maximum of N (p_max). `old` = share over 3 <= 10 %. tick: n R^2 of the phase in the tick and "
           "exp(-n R^2).\n"]
    e = t["exp1_check"]
    out += [f"## Exp(1) check, the user's 14 stretches' windows (n {e['windows']})\n",
            f"mean {e['mean']} (Exp(1): 1), sd {e['sd']} (1), share over 3 {e['share_over3']} ({e['expected_over3']}), "
            f"KS D {e['ks_D']} (95 % critical {e['ks_crit_95']}); quantiles (observed, Exp(1)): "
            + ", ".join(f"q{k} {v[0]} / {v[1]}" for k, v in e["qq"].items()) + "\n"]

    def tbl(title, d):
        o = [f"## {title}\n", "| stream | N | over 3 | p_count | sum | p_sum | max | p_max | old | tick n | tick nR2 | p_exp |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for k, v in d.items():
            tk = v.get("tick") or v.get("tick_pooled") or v.get("tick_abs_grid") or {}
            o.append(f"| {k} | {v['N']} | {v['over3']} | {v['p_count']:.3g} | {v['sum']} | {v['p_sum']:.3g} | {v['max']} | "
                     f"{v['p_max']:.3g} | {'met' if v['old_rule_met'] else 'MISSED'} | {tk.get('n', '-')} | "
                     f"{tk.get('nR2', '-')} | {fmt(tk.get('p_exp'), 3) if tk.get('p_exp') is None or tk['p_exp'] >= 1e-3 else f'{tk['p_exp']:.2g}'} |")
        return o + [""]
    out += tbl("The user's 14 stretches (tick: against an absolute 1/30 s grid, no meaning for a human)", t["user"])
    out += tbl("Today's KeyDriver (tick: against the ticks resynth returns; together: tick_pooled = one R over the "
               "three seeds' events)", t["keydriver"])
    out += tbl("D2: every event up to the next 1/30 s tick", t["D2"])
    out += tbl("D3: the next tick + 5 ms + U(0, 8 ms)", t["D3"])
    out.append("## The user, three different stretches of a state as three seeds\n")
    for st, v in t["user_triples"].items():
        pc = [x["p_count"] for x in v]
        ps = [x["p_sum"] for x in v]
        pm = [x["p_max"] for x in v]
        old = sum(x["old_rule_met"] for x in v)
        out.append(f"- {st}: {len(v)} triples; N {mmm([x['N'] for x in v])}; p_count {mmm([round(x, 4) for x in pc])}; "
                   f"p_sum {mmm([round(x, 4) for x in ps])}; p_max {mmm([round(x, 4) for x in pm])}; old rule met on "
                   f"{old}; under 0.05: count {sum(x < 0.05 for x in pc)}, sum {sum(x < 0.05 for x in ps)}, max "
                   f"{sum(x < 0.05 for x in pm)}; pooled tick nR2 {mmm([x['tick_pooled_abs_grid']['nR2'] for x in v])}")
    return "\n".join(out) + "\n"


# ==================================================================================================== main
def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--reps", type=int, default=1000)
    ap.add_argument("--block", type=float, default=30.0)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--only-null", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    # today's KeyDriver as synthesized here = the stored "before" streams (seed 1)
    for X in ("REF1", "REF3", "REF6", "JJ2-1", "JJ2-2", "M1", "M2"):
        kd = R.synth(X, None, 1, "old")["keys"]
        st = [json.loads(x) for x in (R.OUT / "streams" / f"{X}_before.jsonl").read_text(encoding="utf-8").splitlines()
              if x.strip()]
        same = len(st) == len(kd) and all(abs(a["t"] - b["t"]) < 1e-4 and a["key"] == b["key"] and a["down"] == b["down"]
                                          for a, b in zip(st, kd))
        print(f"KeyDriver {X} seed 1 reproduces {X}_before.jsonl: {same} ({len(kd)} / {len(st)} events)", flush=True)
    jobs = [(F, G, a.reps, a.block) for F, G in pairs()]
    with Pool(a.workers) as p:
        for msg in p.imap_unordered(null_pair, jobs):
            print(f"[{time.time() - t0:.0f} s] {msg}", flush=True)
    if a.only_null:
        return
    null = load_null()
    print(f"[{time.time() - t0:.0f} s] null loaded", flush=True)
    js, md = null_tables(null)
    js["_method"] = {"reps_a_pair": a.reps, "block_s": a.block,
                     "laid_minus_G_s": q(np.concatenate([v["laid"] - v["g_dur"] for v in null.values()])),
                     "blocks": {f"{F}": null[(F, G)]["info"] for F, G in pairs()}}
    (OUT / "null.json").write_text(json.dumps(js, indent=1), encoding="utf-8")
    (OUT / "null.md").write_text(md, encoding="utf-8")
    cases = all_cases(null)
    print(f"[{time.time() - t0:.0f} s] {len(cases)} cases", flush=True)
    (OUT / "cases.json").write_text(json.dumps(cases, indent=1), encoding="utf-8")
    (OUT / "power.md").write_text(power_md(cases, a.reps), encoding="utf-8")
    t = ticks_part()
    (OUT / "ticks.json").write_text(json.dumps(t, indent=1), encoding="utf-8")
    (OUT / "ticks.md").write_text(ticks_md(t), encoding="utf-8")
    print(f"[{time.time() - t0:.0f} s] -> {OUT}", flush=True)


if __name__ == "__main__":
    main()
