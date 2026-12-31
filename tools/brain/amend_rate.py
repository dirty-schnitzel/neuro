"""The plans' amendment (2026-12-10), subagent THE DEVICE AND THE RATE: what the key device's grid and the bot's
looking rate do to the key-stream statistics and to the moments measured from the picture. Keys only for 1-3 (no
state), the kept replays of M1 and JJ2 for 4. No video, no GPU.

    python tools/brain/amend_rate.py grids     # 1. the report grid of each capture: period, R, the phase's drift
    python tools/brain/amend_rate.py retime    # 2. a capture re-timed onto another grid: KS of the hand statistics
    python tools/brain/amend_rate.py rhythm    # 3a. the user's key times modulo 33.3 / 16.7 ms, a period scan
    python tools/brain/amend_rate.py bot       # 3b. the live bot's key times against its own ticks
    python tools/brain/amend_rate.py moments   # 4. jump / landing / cast / potion delays at 60 and at 30 a second

Outputs (JSON, one per command): F:\\dev\\maple-corpus\\work\\utility-plan\\amend\\rate\\<command>.json
"""
import argparse
import collections
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from keys_anatomy import grid, grid_diffs, load_keys, presses, stay_dir  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\utility-plan\amend\rate")
CAPS = {"JJ2": "20261210_001917_1#0", "M1": "20261126_200826_2#0", "M2": "20261126_202434_4#0",
        "M3": "20261127_235920_1#2", "REF": "20261210_103325_2#0"}
LIVE = Path(r"C:\Users\Yoav\dev\neuro\runs\motor\m1-live\20261210_000713_2")
JUMP, ATTACK, LOOT = "shift", "space", "z"
LINK_S = 0.0053                                   # config Motor.link_ms: keys.jsonl's t = the write + this


def q(v, ps=(10, 50, 90)):
    v = np.asarray(v, float)
    v = v[~np.isnan(v)]
    if len(v) == 0:
        return {"n": 0}
    d = {"n": int(len(v)), "min": round(float(v.min()), 4), "max": round(float(v.max()), 4)}
    for p in ps:
        d[f"p{p}"] = round(float(np.percentile(v, p)), 4)
    return d


def keys_of(name):
    d, stay = stay_dir(CAPS[name])
    return [e for e in load_keys(d) if e["key"] not in ("f7", "f8")], stay


def R_at(t_ms, T):
    ph = 2 * np.pi * (np.asarray(t_ms) % T) / T
    c, s = np.cos(ph).mean(), np.sin(ph).mean()
    return float(np.hypot(c, s)), float(np.arctan2(s, c) % (2 * np.pi) / (2 * np.pi) * T)


def scan(t_ms, periods, chunk=200):
    t = np.asarray(t_ms, float)
    out = np.empty(len(periods))
    for i in range(0, len(periods), chunk):
        P = periods[i:i + chunk][:, None]
        ph = 2 * np.pi * (t[None, :] % P) / P
        out[i:i + chunk] = np.hypot(np.cos(ph).mean(1), np.sin(ph).mean(1))
    return out


# ==================================================================================================== 1. grids
def drift(t_ms, P=7.5, win_s=60.0):
    """Phase of the events mod P per window, unwrapped -> slope (ms of phase per minute) and the true period."""
    t = np.asarray(t_ms)
    rows = []
    for w0 in np.arange(t.min(), t.max(), win_s * 1000):
        s = t[(t >= w0) & (t < w0 + win_s * 1000)]
        if len(s) < 30:
            continue
        r, ph = R_at(s, P)
        rows.append((float((w0 - t.min()) / 60000), len(s), r, ph))
    ph = np.unwrap(np.array([r[3] for r in rows]) * 2 * np.pi / P) * P / (2 * np.pi)
    mins = np.array([r[0] for r in rows])
    slope = float(np.polyfit(mins, ph, 1)[0]) if len(rows) > 2 else float("nan")    # ms of phase a minute
    s = slope / 60000.0
    p_true = P / (1 - s)
    resid = ph - np.polyval(np.polyfit(mins, ph, 1), mins) if len(rows) > 2 else ph
    return {"slope_ms_per_min": round(slope, 4), "period_true_ms": round(p_true, 6),
            "windows": [(round(m, 1), n, round(r, 3), round(float(p), 3)) for (m, n, r, _), p in zip(rows, ph)],
            "R_windows": q([r[2] for r in rows]), "phase_resid_ms": q(resid)}


def cmd_grids(a):
    res = {}
    for name in CAPS:
        keys, stay = keys_of(name)
        t = np.array([e["t"] for e in keys])
        d = drift(t * 1000)
        tc = (t * 1000 - t[0] * 1000) * (1 - d["slope_ms_per_min"] / 60000.0)   # times on the keyboard's clock
        g = {"n": len(t), "minutes": round((t[-1] - t[0]) / 60, 1), "times": grid(t)[:3], "gaps": grid_diffs(t)[:3],
             "R_times_7.5": round(R_at(t * 1000, 7.5)[0], 3), "R_times_8": round(R_at(t * 1000, 8.0)[0], 3),
             "R_times_drift_corrected": round(R_at(tc, 7.5)[0], 3), "drift": d}
        # the finest period on the gaps (7.40-7.60 by 0.0005)
        dd = np.diff(t) * 1000
        dd = dd[(dd > 0) & (dd < 2000)]
        Ps = np.arange(7.40, 7.60, 0.0005)
        sc = scan(dd, Ps)
        g["gaps_fine"] = (round(float(Ps[sc.argmax()]), 4), round(float(sc.max()), 4))
        small = dd[dd < 4]
        g["gaps_under_4ms"] = {"n": int(len(small)), "hist_0.25ms": collections.Counter(
            (np.floor(small / 0.25) * 0.25).round(2).tolist()).most_common(8)}
        if name == "REF":
            parts = []
            edges = np.linspace(t[0], t[-1], 9)
            for i in range(8):
                s = t[(t >= edges[i]) & (t < edges[i + 1])]
                parts.append({"part": i + 1, "from_s": round(float(edges[i]), 1), "n": len(s),
                              "times": grid(s)[:2], "gaps": grid_diffs(s)[:2]})
            g["parts"] = parts
        res[name] = g
        print(f"{name}: n {g['n']} {g['minutes']} min; times {g['times'][:2]}; gaps {g['gaps'][:2]}; fine gaps "
              f"{g['gaps_fine']}; drift {d['slope_ms_per_min']} ms/min -> {d['period_true_ms']} ms; R windows "
              f"{d['R_windows']}; R corrected {g['R_times_drift_corrected']}; gaps<4ms {g['gaps_under_4ms']}")
        for p in g.get("parts", []):
            print("   ", p)
    dump("grids", res)


# ==================================================================================================== 2. re-timing
def stats(ev):
    """ev: [(t, key, down)] sorted -> {statistic: np.array (s)} - keys_anatomy's definitions."""
    pr = presses([{"t": t, "key": k, "down": d} for t, k, d in ev])
    out = {}
    for k in (ATTACK, JUMP, LOOT, "left", "right", "delete", "end"):
        h = [b - a for a, b in pr.get(k, []) if b is not None]
        if len(h) >= 30:
            out[f"hold_{k}"] = np.array(h)
    J = sorted(a for a, _ in pr.get(JUMP, []))
    off = []
    if J:
        Ja = np.array(J)
        for a, _ in pr.get(ATTACK, []):
            i = np.argmin(np.abs(Ja - a))
            if abs(Ja[i] - a) <= 0.25:
                off.append(a - Ja[i])
    out["chord"] = np.array(off)
    L = sorted([(a, b, "left") for a, b in pr.get("left", [])] + [(a, b, "right") for a, b in pr.get("right", [])])
    sw = [a1 - b0 for (a0, b0, k0), (a1, b1, k1) in zip(L, L[1:]) if k0 != k1 and b0 is not None and abs(a1 - b0) < 0.5]
    out["turn"] = np.array(sw)
    Z = sorted(a for a, _ in pr.get(LOOT, []))
    out["loot_gap"] = np.array([b - a for a, b in zip(Z, Z[1:]) if b - a < 0.4])
    return out


def ks(a, b):
    a, b = np.sort(a), np.sort(b)
    if len(a) == 0 or len(b) == 0:
        return float("nan")
    v = np.concatenate([a, b])
    return float(np.abs(np.searchsorted(a, v, "right") / len(a) - np.searchsorted(b, v, "right") / len(b)).max())


def retime(t, mode, rng, P_own=0.0075):
    if mode == "orig":
        return t.copy()
    if mode in ("poll8", "grid75"):
        P = 0.008 if mode == "poll8" else 0.0075
        ph = rng.uniform(0, P)
        return ph + np.ceil((t - ph) / P - 1e-9) * P
    if mode == "jitter":
        return t + rng.uniform(-P_own / 2, P_own / 2, len(t))
    raise ValueError(mode)


OWN = {"orig": 0.0075, "poll8": 0.008, "grid75": 0.0075, "jitter": 0.0}


def prep(st, how, bin_s=None):
    if how == "round":
        return {k: np.floor(v / bin_s) * bin_s for k, v in st.items()}
    return st


def same_tick(t, tol=0.001):
    d = np.diff(np.sort(t))
    near = np.zeros(len(t), bool)
    near[1:] |= d < tol
    near[:-1] |= d < tol
    return float(near.mean())


def make_ev(keys, t):
    order = np.lexsort((np.arange(len(t)), t))
    return [(float(t[i]), keys[i]["key"], keys[i]["down"]) for i in order]


def cmd_retime(a):
    rng = np.random.default_rng(1)
    res = {}
    for name in a.caps:
        keys, _ = keys_of(name)
        t0 = np.array([e["t"] for e in keys])
        st0 = stats(make_ev(keys, t0))
        R = {"n": {k: int(len(v)) for k, v in st0.items()}, "same_tick": {}, "ks": {}}
        R["same_tick"]["orig"] = round(same_tick(t0), 4)
        preps = [("raw", None, None), ("dither", None, None), ("round", None, 0.015), ("round", None, 0.030),
                 ("dither+round", None, 0.015), ("dither+round", None, 0.030)]
        for pname, _, bin_s in preps:
            label = pname + (f"_{int(bin_s * 1000)}ms" if bin_s else "")
            row = {}
            # the sampling floor: two random halves of the original (prepared the same way), 200 draws
            fl = collections.defaultdict(list)
            for _ in range(200):
                if pname.startswith("dither"):
                    tt = t0 + rng.uniform(-OWN["orig"] / 2, OWN["orig"] / 2, len(t0))
                    s = stats(make_ev(keys, tt)) if _ < 20 else s
                else:
                    s = st0
                s = prep(s, "round", bin_s) if bin_s else s
                for k, v in s.items():
                    if len(v) < 20:
                        continue
                    idx = rng.permutation(len(v))
                    fl[k].append(ks(v[idx[: len(v) // 2]], v[idx[len(v) // 2:]]))
            row["floor_halves"] = {k: q(v, (50, 90)) for k, v in fl.items()}
            for mode in ("poll8", "grid75", "jitter"):
                dists = collections.defaultdict(list)
                for seed in range(10):
                    t1 = retime(t0, mode, rng)
                    if label == "raw" and seed == 0:
                        R["same_tick"][mode] = round(same_tick(t1), 4)
                    ta, tb = t0, t1
                    if pname.startswith("dither"):
                        ta = t0 + rng.uniform(-OWN["orig"] / 2, OWN["orig"] / 2, len(t0))
                        tb = t1 + (rng.uniform(-OWN[mode] / 2, OWN[mode] / 2, len(t1)) if OWN[mode] else 0)
                    sa, sb = stats(make_ev(keys, ta)), stats(make_ev(keys, tb))
                    if bin_s:
                        sa, sb = prep(sa, "round", bin_s), prep(sb, "round", bin_s)
                    for k in sa:
                        if len(sa[k]) >= 20 and k in sb:
                            dists[k].append(ks(sa[k], sb[k]))
                row[mode] = {k: {"p50": round(float(np.median(v)), 4), "max": round(float(np.max(v)), 4)}
                             for k, v in dists.items()}
            R["ks"][label] = row
            print(f"{name} {label}")
            for k in sorted(row["floor_halves"]):
                f = row["floor_halves"][k]
                print(f"   {k:12s} n {R['n'][k]:5d} floor p50 {f.get('p50')} p90 {f.get('p90')} | " + "  ".join(
                    f"{m} {row[m][k]['p50']:.3f}/{row[m][k]['max']:.3f}" for m in ("poll8", "grid75", "jitter")
                    if k in row[m]))
        print(f"{name} same tick (<1 ms): {R['same_tick']}")
        res[name] = R
    dump("retime", res)


# ==================================================================================================== 3a. rhythm
def cmd_rhythm(a):
    res = {}
    Ps = np.round(np.arange(10.0, 50.0001, 0.01), 3)
    rng = np.random.default_rng(2)
    for name in ("JJ2", "M1", "REF"):
        keys, _ = keys_of(name)
        t = np.array([e["t"] for e in keys]) * 1000
        tdown = np.array([e["t"] for e in keys if e["down"]]) * 1000
        n = len(t)
        sc = scan(t, Ps)
        top = [(float(Ps[i]), round(float(sc[i]), 4)) for i in np.argsort(-sc)[:8]]
        near = {str(p): round(float(sc[np.argmin(np.abs(Ps - p))]), 4) for p in (15.0, 22.5, 30.0, 37.5, 45.0)}
        whole = {"n": n, "R_33.333": round(R_at(t, 100 / 3)[0], 4), "R_16.667": round(R_at(t, 50 / 3)[0], 4),
                 "R_33.333_downs": round(R_at(tdown, 100 / 3)[0], 4),
                 "R_expected_random": round(math.sqrt(math.pi / (4 * n)), 4), "R_p95_random": round(math.sqrt(3.0 / n), 4),
                 "scan_top": top, "scan_at_multiples_of_7.5": near,
                 "scan_median": round(float(np.median(sc)), 4)}
        # 60 s windows
        wins = []
        for w0 in np.arange(t.min(), t.max(), 60000):
            s = t[(t >= w0) & (t < w0 + 60000)]
            if len(s) < 10:
                continue
            r33, r16 = R_at(s, 100 / 3)[0], R_at(s, 50 / 3)[0]
            scw = scan(s, Ps[::5])
            # null for the scan's max: the same n at random phases (uniform times over the window)
            nul = scan(rng.uniform(0, 60000, len(s)), Ps[::5]).max()
            wins.append({"n": len(s), "R33": r33, "R16": r16, "z33": len(s) * r33 ** 2, "z16": len(s) * r16 ** 2,
                         "scan_max": float(scw.max()), "scan_max_P": float(Ps[::5][scw.argmax()]), "null_max": float(nul)})
        z33 = np.array([w["z33"] for w in wins])
        z16 = np.array([w["z16"] for w in wins])
        byn = {}
        for lo, hi in ((10, 200), (200, 400), (400, 600), (600, 2000)):
            ws = [w for w in wins if lo <= w["n"] < hi]
            if ws:
                nn = np.array([w["n"] for w in ws])
                byn[f"{lo}-{hi}"] = {"windows": len(ws), "R33": q([w["R33"] for w in ws], (50, 90)),
                                     "R16": q([w["R16"] for w in ws], (50, 90)),
                                     "R_expected_random_median": round(float(np.median(np.sqrt(np.pi / (4 * nn)))), 4)}
        res[name] = {"whole": whole, "windows": len(wins), "z33": q(z33, (50, 90, 99)), "z16": q(z16, (50, 90, 99)),
                     "share_z_over_3": {"33": round(float((z33 > 3).mean()), 3), "16": round(float((z16 > 3).mean()), 3),
                                        "expected": 0.05},
                     "by_n": byn, "scan_max": q([w["scan_max"] for w in wins], (50, 90)),
                     "scan_max_null": q([w["null_max"] for w in wins], (50, 90)),
                     "scan_max_P": collections.Counter(round(w["scan_max_P"]) for w in wins).most_common(6)}
        print(name, json.dumps(res[name], default=str)[:1500])
    dump("rhythm", res)


# ==================================================================================================== 3b. the bot
def ticks_of(path):
    T = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            tm = r.get("timings") or {}
            T.append((r["obs"]["t"], tm.get("grab_ms", 0), tm.get("perceive_ms", 0), tm.get("brain_ms", 0),
                      tm.get("total_ms", 0)))
    return np.array(T, float)


def lag_table(tk, starts, key_t):
    i = np.searchsorted(starts, key_t, "right") - 1
    ok = i >= 0
    lag = np.full(len(key_t), np.nan)
    lag[ok] = key_t[ok] - starts[i[ok]]
    nxt = np.where(i + 1 < len(starts), starts[np.minimum(i + 1, len(starts) - 1)], np.nan)
    frac = np.full(len(key_t), np.nan)
    frac[ok] = lag[ok] / (nxt[ok] - starts[i[ok]])
    return lag, frac, i


def circ_R(frac):
    f = frac[~np.isnan(frac)]
    if len(f) == 0:
        return None
    ph = 2 * np.pi * f
    return round(float(np.hypot(np.cos(ph).mean(), np.sin(ph).mean())), 4)


def cmd_bot(a):
    tk = ticks_of(LIVE / "ticks.jsonl")
    ev = [json.loads(x) for x in (LIVE / "keys.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    obs_t = tk[:, 0]
    start = obs_t - tk[:, 1] / 1000.0                 # tick0 = the frame's time minus the grab (ms, rounded)
    brain_end = start + tk[:, 4] / 1000.0             # tb: the end of the brain's step (total_ms, rounded)
    per = np.diff(start)
    res = {"ticks": len(tk), "tick_period_ms": q(per * 1000, (1, 10, 50, 90, 99)),
           "grab_ms": q(tk[:, 1], (50, 90)), "perceive_ms": q(tk[:, 2], (10, 50, 90)),
           "brain_ms": q(tk[:, 3], (10, 50, 90)), "total_ms": q(tk[:, 4], (10, 50, 90)),
           "keys": len(ev), "first_tick_t": round(float(obs_t[0]), 4), "last_tick_t": round(float(obs_t[-1]), 4)}
    kt = np.array([e["t"] for e in ev])
    kw = kt - LINK_S                                  # the write (the Motor's clock)
    lag, frac, idx = lag_table(tk, start, kt)
    lagw, fracw, idxw = lag_table(tk, start, kw)
    # the write after the END of the latest brain step at or before it (the verbs are called inside the step)
    j = np.searchsorted(brain_end, kw, "right") - 1
    lag_be = np.where(j >= 0, kw - brain_end[np.maximum(j, 0)], np.nan)
    groups = collections.defaultdict(list)
    for n, e in enumerate(ev):
        groups[(e["key"], "down" if e["down"] else "up")].append(n)
        groups[("ALL", "down" if e["down"] else "up")].append(n)
        groups[("ALL", "all")].append(n)
    tab = {}
    for (k, d), ns in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        ns = np.array(ns)
        tab[f"{k} {d}"] = {"n": len(ns), "lag_sent_ms": q(lag[ns] * 1000, (10, 50, 90)),
                           "lag_write_ms": q(lagw[ns] * 1000, (10, 50, 90)),
                           "write_after_brain_end_ms": q(lag_be[ns] * 1000, (10, 50, 90)),
                           "R_tick_phase_sent": circ_R(frac[ns]), "R_tick_phase_write": circ_R(fracw[ns])}
    res["by_key"] = tab
    Pmed = float(np.median(per) * 1000)
    Ps = np.round(np.arange(10.0, 50.0001, 0.01), 3)
    sc = scan(kt * 1000, Ps)
    res["bot_R_median_period"] = {"P_ms": round(Pmed, 3), "R": round(R_at(kt * 1000, Pmed)[0], 4),
                                  "R_expected_random": round(math.sqrt(math.pi / (4 * len(kt))), 4),
                                  "R_p95_random": round(math.sqrt(3.0 / len(kt)), 4),
                                  "scan_top": [(float(Ps[i]), round(float(sc[i]), 4)) for i in np.argsort(-sc)[:8]]}
    # the tick phase itself (the ticks are uneven: the phase inside the actual tick, not a fixed period)
    res["bot_R_tick_phase_all"] = {"sent": circ_R(frac), "write": circ_R(fracw)}
    # for comparison: the user's captures against an artificial train of ticks (33.33 ms and the bot's median)
    cmp_ = {}
    rng = np.random.default_rng(3)
    for name in ("JJ2", "M1", "REF"):
        keys, _ = keys_of(name)
        t = np.array([e["t"] for e in keys])
        row = {}
        for P in (100 / 3, Pmed):
            ph = rng.uniform(0, P)
            st = ph + np.arange(np.floor((t.min() * 1000 - ph) / P) - 1, np.ceil((t.max() * 1000 - ph) / P) + 2) * P
            lg, fr, _ = lag_table(None, st / 1000.0, t)
            row[f"P{P:.2f}"] = {"lag_ms": q(lg * 1000, (10, 50, 90)), "R_tick_phase": circ_R(fr), "n": len(t)}
        # and against the bot's own uneven tick train, laid over the capture's start (a 128 s train, repeated)
        cmp_[name] = row
    res["user_vs_artificial_ticks"] = cmp_
    # the bot's same-tick share and grid (the writes, the sent times)
    res["bot_same_tick_1ms"] = round(same_tick(kt), 4)
    res["bot_grid_writes"] = grid(kw)[:3]
    res["bot_grid_gaps"] = grid_diffs(kw)[:3]
    print(json.dumps(res, indent=1, default=str)[:6000])
    dump("bot", res)


# ==================================================================================================== 4. moments
def place_on(c, idx):
    """capload.Cap._place's loop on the frames `idx` only (the tracker's rule run at that rate)."""
    from neuro.config import Track
    from neuro.track.us import Place
    pl = Place(c.g, Track())
    ev = c.keys
    k, held = 0, set()
    out = np.full(len(idx), -1)
    node = np.zeros(len(idx), np.int64)
    for n, i in enumerate(idx):
        t = c.T[i]
        while k < len(ev) and ev[k]["t"] <= t:
            (held.add if ev[k]["down"] else held.discard)(ev[k]["key"])
            if ev[k]["down"] and ev[k]["key"] in ("up", "down"):
                pl.grab_t = ev[k]["t"]
            k += 1
        feet = None if np.isnan(c.me[i, 0]) else (c.me[i, 0], c.me[i, 1])
        if pl.update(t, feet, held, keys_known=True):
            out[n], node[n] = pl.place, pl.node
    return out, node


def first_after(T, mask, t, win):
    i = np.searchsorted(T, t, "left")
    j = np.searchsorted(T, t + win, "right")
    w = np.nonzero(mask[i:j])[0]
    return None if len(w) == 0 else i + int(w[0])


def hud_step(T, vals, t, win, sign, minstep):
    i = np.searchsorted(T, t, "left") - 1
    while i >= 0 and vals[i] is None:
        i -= 1
    if i < 0:
        return None
    v0 = vals[i]
    j = i
    while j + 1 < len(T) and T[j + 1] <= t + win:
        j += 1
        v = vals[j]
        if v is not None and (v - v0) * sign >= minstep:
            return float(T[j] - t)
    return None


def cmd_moments(a):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from capload import Cap
    res = {}
    for name in a.caps:
        c = Cap(CAPS[name])
        n = c.n
        versions = {"60": np.arange(n), "30even": np.arange(0, n, 2), "30odd": np.arange(1, n, 2)}
        placed, diffs = {}, {}
        p60, _ = place_on(c, versions["60"])
        same60 = float((p60 == c.place).mean())
        for v, idx in versions.items():
            pv, nv = (p60, None) if v == "60" else place_on(c, idx)
            placed[v] = (idx, pv)
            if v != "60":
                sub = c.place[idx]
                dif = pv != sub
                trans = collections.Counter((c.PLACES[s] if s >= 0 else "?", c.PLACES[p] if p >= 0 else "?")
                                            for s, p in zip(sub[dif], pv[dif]))
                diffs[v] = {"frames": int(len(idx)), "differ": int(dif.sum()), "share": round(float(dif.mean()), 5),
                            "pairs_60sub_to_30": {f"{a_}->{b_}": m for (a_, b_), m in trans.most_common(8)},
                            "runs": int(np.sum(np.diff(np.concatenate([[0], dif.astype(int), [0]])) == 1))}
        R = {"frames": n, "fps": round(n / (c.T[-1] - c.T[0]), 2), "place_60_recomputed_equals_cache": round(same60, 5),
             "place_30_vs_60_subsampled": diffs}
        jumps = [a_ for a_, _ in c.pr.get(JUMP, [])]
        flights = {}
        for v, (idx, pv) in placed.items():
            T = c.T[idx]
            air, stand = pv == c.AIR, pv == c.STAND
            fl = []
            for tj in jumps:
                i = first_after(T, air, tj, 0.3)
                if i is None:
                    fl.append(None)
                    continue
                L = first_after(T, stand, T[i], 2.0)
                # the node stood on before the press (the last standing frame before tj) and at the landing
                k = np.searchsorted(T, tj, "left") - 1
                while k >= 0 and not stand[k]:
                    k -= 1
                fl.append((T[i] - tj, None if L is None else float(T[L]), float(T[i]),
                           None if L is None else float(T[L] - T[i]),
                           None))
            flights[v] = fl
        # nodes of the 60 version for "same platform"
        idx60, pv60 = placed["60"]
        node60 = c.node
        same_node = []
        for tj in jumps:
            k = c.at(tj - 0.001)
            while k >= 0 and pv60[k] != c.STAND:
                k -= 1
            i = first_after(c.T, pv60 == c.AIR, tj, 0.3)
            L = None if i is None else first_after(c.T, pv60 == c.STAND, c.T[i], 2.0)
            same_node.append(k >= 0 and L is not None and node60[k] == node60[L] and node60[k] > 0)
        out = {}
        for v, fl in flights.items():
            tko = [f[0] for f in fl if f is not None]
            air_t = [f[3] for f in fl if f is not None and f[3] is not None]
            air_same = [f[3] for f, s in zip(fl, same_node) if f is not None and f[3] is not None and s]
            out[v] = {"jumps": len(jumps), "took_off": len(tko), "press_to_air_s": q(tko, (5, 50, 95)),
                      "air_time_s": q(air_t, (5, 50, 95)), "air_time_same_node_s": q(air_same, (5, 50, 95))}
            if v != "60":
                e_to, e_land = [], []
                for f, f60 in zip(fl, flights["60"]):
                    if f is None or f60 is None:
                        continue
                    e_to.append(f[2] - f60[2])
                    if f[1] is not None and f60[1] is not None:
                        e_land.append(f[1] - f60[1])
                out[v]["takeoff_err_vs_60_s"] = q(e_to, (5, 50, 95))
                out[v]["landing_err_vs_60_s"] = q(e_land, (5, 50, 95))
                out[v]["landing_err_abs_over_50ms"] = int(sum(1 for x in e_land if abs(x) > 0.05))
            # predicting the landing: the take-off seen + the median air time on the same platform (this rate)
            med = float(np.median(air_same)) if air_same else float("nan")
            e_self, e_true = [], []
            for f, f60, s in zip(fl, flights["60"], same_node):
                if f is None or f[1] is None or not s:
                    continue
                pred = f[2] + med
                e_self.append(f[1] - pred)
                if f60 is not None and f60[1] is not None:
                    e_true.append(f60[1] - pred)
            out[v]["landing_pred"] = {"median_air_s": round(med, 4), "err_vs_seen_here_s": q(e_self, (5, 50, 95)),
                                      "err_vs_60_landing_s": q(e_true, (5, 50, 95))}
        R["jump"] = out
        # casts and potions
        mp_steps, pot = {}, {}
        for v, (idx, _) in placed.items():
            T = c.T[idx]
            mp = [c.mp[i] for i in idx]
            hp = [c.hp[i] for i in idx]
            lag = [hud_step(T, mp, t_, 0.5, -1, 1) for t_, _ in c.pr.get(ATTACK, [])]
            mp_steps[v] = {"presses": len(lag), "with_step": sum(x is not None for x in lag),
                           "lag_s": q([x for x in lag if x is not None], (5, 50, 95)), "_raw": lag}
            pv = {}
            for k_, vals in (("delete", hp), ("end", mp), ("home", mp)):
                lg = [hud_step(T, vals, t_, 1.0, +1, 15) for t_, _ in c.pr.get(k_, [])]
                if lg:
                    pv[k_] = {"presses": len(lg), "with_step": sum(x is not None for x in lg),
                              "lag_s": q([x for x in lg if x is not None], (5, 50, 95)), "_raw": lg}
            pot[v] = pv
        for v in ("30even", "30odd"):
            a_, b_ = mp_steps[v]["_raw"], mp_steps["60"]["_raw"]
            mp_steps[v]["shift_vs_60_s"] = q([x - y for x, y in zip(a_, b_) if x is not None and y is not None], (5, 50, 95))
            for k_ in pot[v]:
                a_, b_ = pot[v][k_]["_raw"], pot["60"][k_]["_raw"]
                pot[v][k_]["shift_vs_60_s"] = q([x - y for x, y in zip(a_, b_) if x is not None and y is not None],
                                                (5, 50, 95))
        for d_ in [mp_steps] + [pot[v] for v in pot]:
            for v in list(d_):
                if isinstance(d_[v], dict):
                    d_[v].pop("_raw", None)
        R["cast_mp_step"] = mp_steps
        R["potion_step"] = pot
        res[name] = R
        print(name, json.dumps(R, indent=1, default=str))
        del c
    dump("moments", res)


def dump(name, res):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(f"-> {OUT / (name + '.json')}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("grids", "retime", "rhythm", "bot", "moments"))
    ap.add_argument("--caps", nargs="*", default=None)
    a = ap.parse_args()
    if a.caps is None:
        a.caps = ["REF", "M1"] if a.cmd == "retime" else ["M1", "JJ2"]
    {"grids": cmd_grids, "retime": cmd_retime, "rhythm": cmd_rhythm, "bot": cmd_bot, "moments": cmd_moments}[a.cmd](a)


if __name__ == "__main__":
    main()
