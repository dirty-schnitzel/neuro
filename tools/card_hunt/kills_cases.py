"""The blows events.py judged not ours on 20261219_002407_card, case by case (PLAN-card-hunt's measurement, 2026-12-20).
Reads kills_events.py's output (one clock's folder); writes OUT/<tag>/cases.json and prints the groups.

    python tools/card_hunt/kills_cases.py [--tag L0633]

Per blow judged `another` / `unknown` (the witnesses' first time t, the mob's track id): every key-down of ours in
[t - 2.0, t] - the plain throw `q` (the profile's basic `attack`; no MP, so events.py never counts it as a cast) and
Lucky Seven `space` - and the throws a HELD key makes (the game repeats the attack while it is down: the key-down +
k x the swing, 0.749 s, while still down). For each candidate throw: the mob's place and ours at its key-down, the facing
(the last left / right key-down), the distance in front, whether the mob is in the throw's box (0..200 px in front,
feet 75 above .. 110 below ours: the registry's us.throw_box) and how far the witness falls outside the window events.py
would give a Lucky Seven there (a pose: 0.566 / 0.717 x swing + the run's lag + b x dist +- 0.12 s; a meter: 0.20-0.85
s) - in ms, 0 = inside. The same numbers for the casts judged ours (their lags) for the spread.
"""
import argparse
import json
import sys
from bisect import bisect_right
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools" / "perc" / "track"))
sys.path.insert(0, str(ROOT))
import oldpickle  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\card-hunt-plan\kills")
CAP = "20261219_002407_card"
SWING, TOL = 0.749, 0.12
FLIGHT = {"hit": (0.566, 0.00136), "die": (0.717, 0.00140)}
MWIN = (0.20, 0.85)
BOX = (0.0, 200.0, -75.0, 110.0)


def main(tag):
    G = OUT / tag
    res = oldpickle.loads((G / f"{CAP}_events.pkl").read_bytes())
    fr = oldpickle.loads((G / f"{CAP}_frames.pkl").read_bytes())
    lag = res["lags"]["us.takeoff_lag_s"][0]
    keys = sorted(fr["keys"], key=lambda k: k["t"])
    F = fr["frames"]
    T = np.array([f[1] for f in F])
    pos = defaultdict(list)                               # id -> [(t, x, y, seen, pose, state)]
    for f in F:
        for m in f[7]:
            pos[m[0]].append((f[1], m[4], m[5], m[6], m[7], m[3]))
    me_at = lambda t: F[min(len(F) - 1, int(np.searchsorted(T, t)))][5]
    exp_at = lambda t: F[min(len(F) - 1, int(np.searchsorted(T, t)))][4]

    def mob_at(i, t):
        P = pos.get(i) or []
        pt = [p[0] for p in P]
        j = bisect_right(pt, t)
        best = min((P[k] for k in (j - 1, j) if 0 <= k < len(P)), key=lambda p: abs(p[0] - t), default=None)
        return best if best is not None and abs(best[0] - t) <= 0.25 else None

    def facing_at(t):
        f = 0
        for k in keys:
            if k["t"] > t:
                break
            if k["down"] and k["key"] in ("left", "right"):
                f = -1 if k["key"] == "left" else 1
        return f

    def throws(key, lo, hi):
        """(t_keydown_or_repeat, how) of `key` in [lo, hi]."""
        out, down = [], None
        for k in keys:
            if k["key"] != key:
                continue
            if k["down"]:
                if down is None:
                    down = k["t"]
            elif down is not None:
                t = down
                while t < k["t"]:
                    if lo <= t <= hi:
                        out.append((round(t, 4), "down" if t == down else "held"))
                    t += SWING
                down = None
        return out

    def judge_throw(ct, mid, wkind, wt):
        me, m = me_at(ct), mob_at(mid, ct)
        if me is None or m is None:
            return {"t": ct, "place": "unknown"}
        fc = facing_at(ct)
        dx, dy = m[1] - me[0], m[2] - me[1]
        d = dx * fc if fc else abs(dx)
        inbox = BOX[0] <= d <= BOX[1] + 30 and BOX[2] <= dy <= BOX[3]   # (+30: a body's half width; the real box is the body's)
        behind = BOX[0] <= -d <= BOX[1] + 30 and BOX[2] <= dy <= BOX[3]
        if wkind in FLIGHT:
            s, b = FLIGHT[wkind]
            c = ct + s * SWING + lag + b * max(0.0, d)
            lo, hi = c - TOL, c + TOL
        else:
            lo, hi = ct + MWIN[0], ct + MWIN[1]
        out_ms = 0.0 if lo <= wt <= hi else 1000 * (lo - wt if wt < lo else wt - hi)
        return {"t": ct, "dx_front": round(d, 1), "dy": round(dy, 1), "facing": fc, "in_box": inbox, "behind": behind,
                "outside_ms": round(out_ms, 1), "lag_s": round(wt - ct, 3)}

    E = res["events"]
    hits = [e for e in E if e["ev"] == "mob_hit"]
    deaths = {e["id"]: e for e in E if e["ev"] == "mob_died"}
    casts = res["casts"]
    # the lags of blows judged ours (key-down -> the blow's first witness)
    cast_by_n = {c.n: c for c in casts}
    ours = defaultdict(list)
    for e in hits:
        if e["by"] == "us" and e["cast"] in cast_by_n:
            ours[e["how"][0]].append(e["t"] - cast_by_n[e["cast"]].t)
    cases = []
    for e in hits:
        if e["by"] == "us":
            continue
        t, mid = e["t"], e["id"]
        wk = e["how"][0]
        cq = [judge_throw(ct, mid, wk, t) | {"how": h} for ct, h in throws("q", t - 2.0, t)]
        cs = [judge_throw(ct, mid, wk, t) | {"how": h} for ct, h in throws("space", t - 2.0, t)]
        cast_ts = {round(c.t, 4) for c in casts}
        for c in cs:
            c["counted_cast"] = any(abs(c["t"] - x) < 0.02 for x in cast_ts)
        before = [b for b in hits if b["id"] == mid and b["t"] < t and b["by"] == "us"]
        dth = deaths.get(mid)
        ex = [x for x in E if x["ev"] == "exp" and abs(x["t"] - t) <= 1.5]
        q_down = any(k["key"] == "q" and k["down"] for k in keys if t - 2.0 <= k["t"] <= t)

        def best(L):
            L = [c for c in L if "outside_ms" in c]
            return min(L, key=lambda c: (not c["in_box"], c["outside_ms"]), default=None)
        bq, bs = best(cq), best(cs)
        if bq and bq["in_box"] and bq["outside_ms"] == 0:
            g = "A plain throw q: in its box and inside the window"
        elif bs and bs["in_box"] and bs["outside_ms"] == 0:
            g = "B Lucky Seven key: in box and window (judge differs: tracker place / track history)"
        elif bq and bq["in_box"] and bq["outside_ms"] <= 200:
            g = "C plain throw q in its box, the window missed by <= 200 ms"
        elif bs and bs["in_box"] and bs["outside_ms"] <= 200:
            g = "D Lucky Seven in its box, the window missed by <= 200 ms"
        elif any(c.get("outside_ms") == 0 for c in cq + cs):
            g = "E a throw of ours in time, the mob outside the box (behind / beyond / height)"
        elif cq or cs:
            g = "F a throw of ours within 2 s, neither in time nor in the box"
        else:
            g = "G no key of ours that throws within 2 s"
        intime = [c for c in cq + cs if c.get("outside_ms") == 0]
        cases.append({"in_time": intime, "t": t, "n": e["n"], "id": mid, "kind": e["kind"], "by": e["by"], "how": e["how"], "kill": e["kill"],
                      "hp": e["hp"], "group": g, "q_pressed_2s": q_down, "best_q": bq, "best_space": bs,
                      "our_blows_before": len(before), "death": None if dth is None else
                      {"credit": dth["credit"], "by": dth["by"], "hits": dth["hits"], "t": dth["t"]},
                      "exp_steps_1.5s": [(round(x["t"], 3), x["d"], x["cause"]) for x in ex]})
    lag_tab = {k: [round(float(x), 3) for x in np.percentile(v, [0, 10, 50, 90, 100])] + [len(v)] for k, v in ours.items()}
    oth = defaultdict(list)
    for c in cases:
        b = c["best_q"] if c["group"].startswith(("A", "C")) else c["best_space"] if c["group"].startswith(("B", "D")) else None
        if b:
            oth[c["how"][0] + (" q" if c["group"][0] in "AC" else " space")].append(b["lag_s"])
    lag_oth = {k: [round(float(x), 3) for x in np.percentile(v, [0, 10, 50, 90, 100])] + [len(v)] for k, v in oth.items()}
    (G / "cases.json").write_text(json.dumps({"lag_s": lag, "ours_lags": lag_tab, "other_lags": lag_oth, "cases": cases},
                                             indent=1, default=str), encoding="utf-8")
    print("run's lag", lag)
    print("ours: key-down -> first witness, by witness kind [min p10 p50 p90 max n]:", json.dumps(lag_tab))
    print("not ours, the best candidate's lag:", json.dumps(lag_oth))
    for by in ("another", "unknown"):
        for kill in (False, True):
            cc = [c for c in cases if c["by"] == by and c["kill"] == kill]
            print(f"\n== {by}, killing={kill}: {len(cc)}")
            for g, n in sorted(Counter(c["group"] for c in cc).items()):
                ex = [f"{c['t']:.2f}" for c in cc if c["group"] == g][:6]
                print(f"  {n:3d}  {g}   e.g. t {', '.join(ex)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="L0633")
    main(ap.parse_args().tag)
