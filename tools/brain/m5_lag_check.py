"""M5's take-off-lag row tried on M4b's live runs (2026-12-20): jump key "sent" -> first air look's ARRIVAL.

    python tools/brain/m5_lag_check.py [RUNS_DIR] [--loose]   -> OUT/lags[_loose].json, summary[_loose].json, printed

--loose: a press whose look before is `air` but at the floor's height (the next `stand` look within 0.2 s at the
same y +- 1 px: the landing read a look late, PLAN-motor M2 decision 5) counts as standing; its take-off = the first
`air` look after a `stand` look after the key.

RUNS_DIR = C:\\Users\\Yoav\\dev\\neuro\\runs\\motor\\m4b-live, OUT = F:\\dev\\maple-corpus\\work\\utility-plan\\m4-amend\\
m5_lag_check. Reads keys.jsonl, ticks.jsonl, check.json (if any), log.txt of every run folder. No GPU, no game.

Clock: every number is on the part `late`'s clock - the key's "sent" time (keys.jsonl `t` = the write + link_ms) and
the look's ARRIVAL (ticks.jsonl `timings.arrival`; before L is set obs.t == arrival, after it obs.t = arrival - L, and
the arrival is used throughout - nothing is converted).

A press = a `shift` key-down. Its phase = the part (check.json `phases`, or log.txt's "part `X`" lines) whose span holds
it (phase times are on obs.t: the arrival - L after L; the log's are its own clock, close enough at the part's start).
Judged as motor_check._late judges a take-off: the first look after the key with us seen and place `air` whose last
seen look before was `stand`. Kept only when (the gate row's conditions):
  - the last look at or before the key (under 0.1 s old) has us seen and `stand`  ("standing");
  - no attack key down within SWING s before the key (no swing running);
  - every look from the key to the take-off has us seen;
  - the take-off within WIN s, and the flight peaks >= HOP_PX above the look before within 0.5 s (else a knock-back).
Every press left out is listed with its reason. Also kept: how long we had stood (the stand looks before the key).
"""
import json
import re
import statistics
import sys
from pathlib import Path

import numpy as np

RUNS = Path(sys.argv[1]) if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else Path(r"C:\Users\Yoav\dev\neuro\runs\motor\m4b-live")
OUT = Path(r"F:\dev\maple-corpus\work\utility-plan\m4-amend\m5_lag_check")
HOST = 0.038
SWING, WIN, HOP_PX = 0.749, 0.6, 30.0
MOVE = ("left", "right", "up", "down", "shift")
LOOSE = "--loose" in sys.argv


def load(d):
    keys = [json.loads(l) for l in open(d / "keys.jsonl", encoding="utf-8") if l.strip()]
    looks = []
    for l in open(d / "ticks.jsonl", encoding="utf-8"):
        if not l.strip():
            continue
        r = json.loads(l)
        tm = r.get("timings", {})
        us = tm.get("us") or {}
        looks.append({"a": tm.get("arrival"), "t": r["obs"]["t"], "L": tm.get("L"), "mode": r.get("mode"),
                      "seen": bool(us.get("seen")), "place": us.get("place"), "y": us.get("y"), "x": us.get("x")})
    looks = [k for k in looks if k["a"] is not None]
    phases = []
    cj = d / "check.json"
    check = json.load(open(cj, encoding="utf-8")) if cj.exists() else None
    if check:
        phases = [(p["name"], p["t0"], p.get("t1", 1e9)) for p in check["phases"]]
    log = open(d / "log.txt", encoding="utf-8").read()
    m = re.search(r"lateness L = ([\d.]+) ms", log)
    L = float(m.group(1)) / 1000 if m else None
    if not phases:      # no check.json: the log's part lines (the log's clock = the run's)
        ts = [(n, float(t)) for t, n in re.findall(r"^\s*([\d.]+)s part `(\w+)`", log, re.M)]
        phases = [(n, t, ts[i + 1][1] if i + 1 < len(ts) else 1e9) for i, (n, t) in enumerate(ts)]
    loglags = [int(x) / 1000 for x in re.findall(r"first air look [\d.]+ s \((\d+) ms\)", log)]
    return keys, looks, phases, L, check, loglags


def phase_of(phases, t_arr, L):
    """phases are on obs.t (arrival - L after L): compare the press's arrival-clock time less L when L is set."""
    for n, t0, t1 in phases:
        tt = t_arr - (L if (L and n not in ("settle", "late")) else 0.0)
        if t0 - 0.05 <= tt <= t1 + 0.05:
            return n
    return None


def judge(k, looks, keys, arr):
    i0 = int(np.searchsorted(arr, k, side="right")) - 1
    if i0 < 0 or k - looks[i0]["a"] > 0.1:
        return None, "no look in the 0.1 s before the key"
    before = looks[i0]
    attack = [e for e in keys if e["down"] and e["key"] not in MOVE and k - SWING <= e["t"] <= k]
    if attack:
        return None, f"a swing running ({attack[-1]['key']} at {attack[-1]['t']:.3f})"
    loose = False
    if not (before["seen"] and before["place"] == "stand"):
        nxt = [v for v in looks[i0 + 1:] if v["a"] - k <= 0.2 and v["seen"] and v["place"] == "stand"]
        if LOOSE and before["seen"] and before["y"] is not None and nxt and abs(nxt[0]["y"] - before["y"]) <= 1:
            loose = True        # the look before is `air` at the floor's height: the landing read a look late
        else:
            return None, (f"not standing at the key (seen {before['seen']}, place {before['place']}, y "
                          f"{before['y']}, {1000 * (k - before['a']):.0f} ms before)")
    held = {}
    for e in keys:
        if e["t"] > k:
            break
        held[e["key"]] = e["down"]
    if held.get("up") or held.get("down"):
        return None, "up / down held"
    stood = 0
    for j in range(i0, -1, -1):
        if looks[j]["seen"] and looks[j]["place"] == "stand":
            stood += 1
        else:
            break
    prev, j = before, i0 + 1
    while j < len(looks) and looks[j]["a"] - k <= WIN:
        v = looks[j]
        if not v["seen"]:
            return None, f"us not seen on a look {v['a'] - k:.3f} s after the key"
        if v["place"] == "air" and prev["place"] == "stand" and not (loose and prev is before):
            ys = [w["y"] for w in looks[j:] if w["a"] - k <= 0.5 + (v["a"] - k) and w["y"] is not None]
            peak = before["y"] - min(ys) if ys and before["y"] is not None else None
            out = {"key": round(k, 4), "loose": loose, "air": v["a"], "lag": round(v["a"] - k, 4), "stood_looks": stood,
                   "peak_px": peak, "looks_between": j - i0 - 1,
                   "look_before_age": round(k - before["a"], 4)}
            if peak is not None and peak < HOP_PX:
                return out, f"a hop of {peak:.0f} px (knock-back?)"
            return out, None
        prev = v
        j += 1
    return None, f"no take-off within {WIN} s"


def q(xs, p):
    return float(np.percentile(xs, p)) if xs else None


def summ(xs):
    xs = sorted(xs)
    if not xs:
        return {"n": 0}
    return {"n": len(xs), "min": xs[0], "p10": q(xs, 10), "median": statistics.median(xs), "p90": q(xs, 90),
            "max": xs[-1]}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    res = {}
    for d in sorted(p for p in RUNS.iterdir() if p.is_dir()):
        keys, looks, phases, L, check, loglags = load(d)
        if not keys:
            continue
        keys.sort(key=lambda e: e["t"])
        arr = np.array([v["a"] for v in looks])
        presses = []
        for e in keys:
            if e["key"] == "shift" and e["down"]:
                ph = phase_of(phases, e["t"], L)
                o, why = judge(e["t"], looks, keys, arr)
                st = {x["key"]: x["down"] for x in keys if x["t"] < e["t"]}
                walk = st.get("left") or st.get("right")
                presses.append({"t": e["t"], "phase": ph, "walk_key_down": bool(walk), "kept": why is None,
                                "why": why, **(o or {})})
        late = [p["lag"] for p in presses if p["phase"] == "late" and p["kept"]]
        same = len(late) == len(loglags) and all(abs(a - b) < 0.0011 for a, b in zip(late, loglags))
        print(f"  (my `late` lags = the log's to the ms: {same})")
        res[d.name] = {"L": L, "late_log_ms": [round(1000 * x) for x in loglags], "presses": presses}
        print(f"\n== {d.name}  L {None if L is None else round(1000 * L, 1)} ms  log's late lags {len(loglags)}; "
              f"mine {len(late)}")
        for p in presses:
            print(f"  {p['t']:8.3f} {str(p['phase']):11s} walk={int(p['walk_key_down'])} "
                  + (f"lag {1000 * p['lag']:6.1f} ms stood {p['stood_looks']:3d} looks peak {p['peak_px']}"
                     if "lag" in p else "") + ("" if p["kept"] else f"  LEFT OUT: {p['why']}"))
    tag = "_loose" if LOOSE else ""
    json.dump(res, open(OUT / f"lags{tag}.json", "w", encoding="utf-8"), indent=1)

    print("\n=== summary (ms, arrival clock)")
    tab = {}
    firsts, lasts = [], []
    for name, r in res.items():
        L = r["L"]
        P = r["presses"]
        late = [p["lag"] for p in P if p["phase"] == "late" and p["kept"]]
        late_all = [p for p in P if p["phase"] == "late"]
        row = {"L": L, "late": summ(late)}
        lk = [p for p in late_all if p["kept"]]
        if len(lk) == 12:
            f6 = statistics.median([p["lag"] for p in lk[:6]])
            l6 = statistics.median([p["lag"] for p in lk[6:]])
            row["late_first6_last6"] = [f6, l6, l6 - f6]
            firsts.append(f6), lasts.append(l6)
        later = [p for p in P if p["phase"] not in ("late", "settle", None) and p["kept"]]
        for part in sorted({p["phase"] for p in later}):
            xs = [p["lag"] for p in later if p["phase"] == part]
            s = summ(xs)
            s["diff_ms"] = 1000 * (s["median"] - (L + HOST))
            row[part] = s
        if later:
            xs = [p["lag"] for p in later]
            s = summ(xs)
            s["diff_ms"] = 1000 * (s["median"] - (L + HOST))
            row["later_pooled"] = s
            h = len(xs) // 2
            row["later_halves"] = [statistics.median(xs[:h]), statistics.median(xs[h:])]
            tt = np.array([p["t"] for p in P if p["kept"] and "lag" in p])
            ll = np.array([p["lag"] for p in P if p["kept"] and "lag" in p])
            row["slope_ms_per_s_all_kept"] = float(1000 * np.polyfit(tt, ll, 1)[0])
            row["n_left_out_later"] = sum(1 for p in P if p["phase"] not in ("late", "settle", None) and not p["kept"])
        tab[name] = row
        print(name, json.dumps(row, default=lambda x: round(x, 4))[:900])
    d = np.array(lasts) - np.array(firsts)
    print(f"\nfirst-6 vs last-6 medians of `late` over {len(d)} runs (ms): diffs {np.round(1000 * d, 1).tolist()}; "
          f"|diff| median {1000 * np.median(np.abs(d)):.1f}, max {1000 * np.max(np.abs(d)):.1f}; "
          f"mean signed {1000 * d.mean():.1f}")
    json.dump({"runs": tab, "first6": firsts, "last6": lasts}, open(OUT / f"summary{tag}.json", "w", encoding="utf-8"),
              indent=1)


if __name__ == "__main__":
    main()
