"""PLAN-motor step M1b: A THROW'S FLIGHT LINE AND ITS BOX, measured on the kept replays of three weapons - what
config.Events `flight` and the fact `us.throw_box` are checked against. It reads the step-5 caches
(replay_events.py `cache`) and runs neuro/track/events.py over them; nothing in neuro/ is changed by it.

    python tools/perc/track/replay_throw.py pairs [NAME ...]    an OPEN events run per capture -> OUT/<NAME>_pairs.json
    python tools/perc/track/replay_throw.py fit                 the line fitted on some stretches, graded on the others
    python tools/perc/track/replay_throw.py box                 the mob that reacted: inside the calculated box?

NAME: JJ2 M1 M2 M3 REF (default: all five). OUT = CORPUS/work/motor/m1b.

pairs   The events run with the throw's window and box OPEN (flight_tol -0.6..+1.0 s, the box 200 px behind to R + 300
        in front, 300 px up and down), so no pose is judged or dropped by the line or the box being measured. A PAIR =
        a hit or die pose's begin and the ONE Lucky Seven cast in the 1.6 s before it (replay_ranged.clean_pairs: its
        key-down known, no other cast and no plain attack in that span, our feet and the mob's place at the key-down
        known), the begin seen exactly (the mob seen on the frame before). Kept per pair: the delay, dx = the mob's
        feet in front of ours at the key-down, dy = its feet - ours, the cast's swing by the rule at the attack speed
        then (events.py: a Booster's cast and its Skill.img time), the mob's kind and half body width; per capture:
        the path's lag = `us.takeoff_lag_s` as track/measure.py measures it on the run.
fit     delay - the capture's lag = SHARE x swing + B x dx, per pose (no constant), least squares with the pairs over
        0.15 s off the line left out (3 rounds, from 0.58 / 0.76 and 1.3 ms a px). STOP RULE 3 - what is fitted on one
        capture is graded on another: FIT = M3, JJ2's thirds 1 and 3, REF's parts 1, 3, 5, 7 of 8; GRADE = M1, M2 (the
        step-5b captures, never read by the fit), JJ2's middle third, REF's parts 2, 4, 6, 8. Printed: the line, its
        residuals on the fit set and on each graded stretch (the median = that stretch's bias), the pairs 0.12-0.20 s
        off the line on either side (config flight_tol's "nothing just outside"), and for comparison only the line
        with a free constant and the line of each capture alone.
box     Of the casts with a pair within flight_tol of config's line: is the mob inside the calculated box
        (`us.throw_box`: its BODY inside 0..R in front - events.py takes its wider half; its feet 75 px above to 110
        below ours)? One mob a cast (the first pose). Printed per capture: inside / all, the ones outside listed.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))
import replay_events as RE  # noqa: E402
import replay_ranged as RR  # noqa: E402

from neuro.config import Config, corpus_root  # noqa: E402

OUT = corpus_root() / "work" / "motor" / "m1b"
CAPS = {"JJ2": "20261210_001917_1#0", "M1": "20261126_200826_2#0", "M2": "20261126_202434_4#0",
        "M3": "20261127_235920_1#2", "REF": "20261210_103325_2#0"}
START = {"hit": (0.58, 0.0013), "die": (0.76, 0.0014)}      # the amendment's first look (PLAN-motor step M1b)
KEEP_S = 0.15


def pct(v, ps=(1, 5, 50, 95, 99), nd=3):
    v = np.asarray(v, float)
    return [round(float(np.percentile(v, p)), nd) for p in ps] if len(v) else None


def _open(ev):
    ev.cfg.flight_tol = (-0.6, 1.0)
    for s in ev.rules.values():
        if s.reach is not None:
            s.reach = (-200.0, s.reach[1] + 300.0, -300.0, 300.0)


def pairs(name):
    cap = CAPS[name]
    res = RE.run(cap, verbose=False, tag="_m1b_open", prep=_open)
    D = RR.Data(cap, res)
    ev = RE.build(cap)[0]
    R = ev.throw_box[1]
    rows = []
    cast_lag = res["lags"]["us.cast_lag_s"][0]
    for r, c, delay, delay_lo, dx, dy, by in RR.clean_pairs(D):
        if r.kind not in ("hit", "die"):
            continue
        kind = D.pos[r.id][0][5]
        lt, rb = ev._body(kind)
        tr = c.t + cast_lag                              # the star's release: our feet and the mob's there
        i = min(len(D.T) - 1, int(np.searchsorted(D.T, tr)))
        me, mob = D.me[i], D.mob_at(r.id, tr)
        rel = None if me is None or mob is None else (round((mob[0] - me[0]) * c.facing, 1), round(mob[1] - me[1], 1))
        rows.append({"pose": r.kind, "t": round(c.t, 3), "cast": c.n, "id": r.id, "kind": kind,
                     "half": max(-lt[0], rb[0], 0), "delay": round(delay, 4), "exact": abs(delay - delay_lo) < 1e-6,
                     "dx": round(dx, 1), "dy": round(dy, 1), "rel": rel, "swing": round(c.swing, 4),
                     "facing": c.facing})
    lag, n_lag = res["lags"]["us.takeoff_lag_s"]
    t0, t1 = res["t"]
    out = {"name": name, "cap": cap, "R": R, "t": [t0, t1], "lag": lag, "lag_n": n_lag,
           "cast_lag": res["lags"]["us.cast_lag_s"], "casts": sum(1 for c in res["casts"] if c.skill == RR.ATTACK),
           "pairs": rows, "lines": [x["line"] for x in res["lines"]]}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}_pairs.json").write_text(json.dumps(out), encoding="utf-8")
    sw = sorted({p["swing"] for p in rows})
    print(f"{name}: {out['casts']} Lucky Seven casts; pairs hit {sum(p['pose'] == 'hit' for p in rows)}, die "
          f"{sum(p['pose'] == 'die' for p in rows)} (exact {sum(p['exact'] for p in rows)}); swings {sw}; the lag "
          f"{lag} s (n {n_lag}); the cast lag {out['cast_lag']}", flush=True)


def load(name):
    return json.loads((OUT / f"{name}_pairs.json").read_text(encoding="utf-8"))


def stretch(d, p) -> str:
    """Which set a pair belongs to (stop rule 3)."""
    name = d["name"]
    if name == "M3":
        return "fit"
    if name in ("M1", "M2"):
        return "grade"
    t0, t1 = d["t"]
    n = 3 if name == "JJ2" else 8
    k = min(n - 1, int((p["t"] - t0) / (t1 - t0) * n)) + 1           # the part, 1 .. n
    return "fit" if k % 2 == 1 else "grade"


def usable(d, p) -> bool:
    return p["exact"] and 0 < p["dx"] <= d["R"] + 60 and -150 <= p["dy"] <= 150


def solve(rows, start, const=False):
    """rows: (y = delay - lag, swing, dx). -> (share, b[, c]), the kept rows' mask."""
    y, sw, dx = (np.array([r[i] for r in rows], float) for i in range(3))
    co = np.array([*start, 0.0][:3 if const else 2])
    keep = np.ones(len(y), bool)
    for _ in range(3):
        pred = co[0] * sw + co[1] * dx + (co[2] if const else 0.0)
        keep = np.abs(y - pred) <= KEEP_S
        A = np.vstack([sw[keep], dx[keep]] + ([np.ones(int(keep.sum()))] if const else [])).T
        co = np.linalg.lstsq(A, y[keep], rcond=None)[0]
    pred = co[0] * sw + co[1] * dx + (co[2] if const else 0.0)
    return co, np.abs(y - pred) <= KEEP_S, y - pred


def fit():
    data = {n: load(n) for n in CAPS}
    rep = {"lags": {n: (d["lag"], d["lag_n"]) for n, d in data.items()}}
    print("the path's lag by capture (us.takeoff_lag_s, n):", rep["lags"])
    cfg = Config().events
    for pose in ("hit", "die"):
        rows = {"fit": [], "grade": []}
        for n, d in data.items():
            for p in d["pairs"]:
                if p["pose"] == pose and usable(d, p):
                    rows[stretch(d, p)].append((p["delay"] - d["lag"], p["swing"], p["dx"], n))
        co, keep, res = solve(rows["fit"], START[pose])
        print(f"\n== {pose} pose: delay - lag = {co[0]:.4f} x swing + {co[1] * 1000:.4f} ms a px   (FIT set: n "
              f"{int(keep.sum())} of {len(keep)} within {KEEP_S} s; residuals p1/5/50/95/99 {pct(res[keep])})")
        rep[pose] = {"share": float(co[0]), "b": float(co[1]), "n": int(keep.sum()), "n_all": len(keep)}
        cc, kc, _ = solve(rows["fit"], START[pose], const=True)
        print(f"   for comparison, with a free constant: {cc[0]:.4f} x swing + {cc[1] * 1000:.4f} ms a px + {cc[2]:+.4f} s "
              f"(n {int(kc.sum())})")
        cshare, cb = cfg.flight["claw"][pose]
        for which, coef in (("the fitted line", co), ("config.Events.flight", (cshare, cb))):
            print(f"   {which} ({coef[0]:.4f}, {coef[1] * 1000:.4f} ms a px) on each stretch: n within 0.15 s | the "
                  f"median residual | p5..p95 | 0.12-0.20 s early / late | by swing")
            for st in ("fit", "grade"):
                for n in CAPS:
                    rr = [r for r in rows[st] if r[3] == n]
                    if not rr:
                        continue
                    y, sw, dx = (np.array([r[i] for r in rr], float) for i in range(3))
                    e = y - (coef[0] * sw + coef[1] * dx)
                    k = np.abs(e) <= KEEP_S
                    early = int(((e < -0.12) & (e >= -0.20)).sum())
                    late = int(((e > 0.12) & (e <= 0.20)).sum())
                    bysw = {float(s): round(float(np.median(e[k & (sw == s)])), 3) for s in sorted(set(sw.tolist()))
                            if (k & (sw == s)).sum() >= 5}
                    print(f"      {st:5s} {n:3s}: {int(k.sum()):4d} of {len(e):4d} | {np.median(e[k]):+.3f} | "
                          f"{pct(e[k], (5, 95))} | {early} / {late} | {bysw}")
                    rep[pose][f"{which}:{st}:{n}"] = {"n": int(k.sum()), "all": len(e), "median": float(np.median(e[k])),
                                                      "p5_95": pct(e[k], (5, 95)), "early": early, "late": late,
                                                      "by_swing": bysw}
        for n, d in data.items():                       # each capture alone: a + b x dx (what step 5b fitted)
            rr = [(p["delay"], p["dx"], p["swing"]) for p in d["pairs"] if p["pose"] == pose and usable(d, p)]
            if len(rr) < 15:
                continue
            y, dx, sw = (np.array([r[i] for r in rr], float) for i in range(3))
            a, b = START[pose][0] * float(np.median(sw)), START[pose][1]
            for _ in range(3):
                k = np.abs(y - (a + b * dx)) <= KEEP_S
                b, a = np.polyfit(dx[k], y[k], 1)
            print(f"   {n} alone: {a:.3f} s + {b * 1000:.3f} ms a px (n {int(k.sum())}); (a - lag) / the median swing "
                  f"{np.median(sw):.3f} = {(a - d['lag']) / np.median(sw):.3f}")
    (OUT / "fit.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")


def box():
    cfg = Config().events
    tol = cfg.flight_tol
    tot_in = tot = 0
    rep = {}
    for n in CAPS:
        d = load(n)
        R = d["R"]
        first = {}
        for p in sorted(d["pairs"], key=lambda p: p["delay"]):
            share, b = cfg.flight["claw"][p["pose"]]
            e = p["delay"] - (share * p["swing"] + b * max(0.0, p["dx"]) + d["lag"])
            if p["exact"] and tol[0] <= e <= tol[1] and p["cast"] not in first:
                first[p["cast"]] = p
        # the amendment's candidates (amend_shot.py: within R + 150 sideways and 200 px up or down at the press);
        # the place for the box = at the star's release (`rel`; not known there: the key-down's, as events.py does)
        v = [p for p in first.values() if -150 <= p["dx"] <= R + 150 and abs(p["dy"]) <= 200]
        far = len(first) - len(v)
        for p in v:
            p["bx"], p["by"] = p["rel"] if p["rel"] is not None else (p["dx"], p["dy"])
        ins = [p for p in v if -p["half"] <= p["bx"] <= R + p["half"] and -75 <= p["by"] <= 110]
        out = [p for p in v if p not in ins]
        feet = sum(1 for p in v if 0 <= p["bx"] <= R and -75 <= p["by"] <= 110)
        press = sum(1 for p in v if -p["half"] <= p["dx"] <= R + p["half"] and -75 <= p["dy"] <= 110)
        tot_in, tot = tot_in + len(ins), tot + len(v)
        dx, dy = [p["bx"] for p in v], [p["by"] for p in v]
        rep[n] = {"R": R, "casts_with_a_mob": len(v), "inside": len(ins), "inside_feet_only": feet,
                  "inside_at_the_key_down": press, "no_place_at_release": sum(1 for p in v if p["rel"] is None),
                  "not_a_candidate": far, "dx": pct(dx, (1, 50, 99, 100), 0),
                  "dy": pct(dy, (0, 1, 2, 50, 98, 99, 100), 0), "outside": out}
        print(f"{n} (R {R:.0f}): the mob that reacted inside the box on {len(ins)} of {len(v)} casts = "
              f"{len(ins) / max(1, len(v)):.2%} (its feet alone inside 0..R: {feet}; with the places at the key-down "
              f"instead: {press}; no place at the release: {rep[n]['no_place_at_release']}; poses on the line too far "
              f"off to be a candidate: {far}); at the release dx p1/50/99/max {rep[n]['dx']}; dy min/p1/p2/p50/p98/p99/"
              f"max {rep[n]['dy']}")
        for p in out[:12]:
            print(f"     outside: t {p['t']:.2f} s, {p['pose']} pose, mob {p['id']} (kind {p['kind']}, half {p['half']}), "
                  f"at the release dx {p['bx']}, dy {p['by']} (key-down {p['dx']}, {p['dy']}), delay {p['delay']}"
                  + ("" if p["rel"] is not None else " - no place at the release"))
        if len(out) > 12:
            print(f"     ... and {len(out) - 12} more (box.json)")
    print(f"all five: {tot_in} of {tot} = {tot_in / max(1, tot):.2%}")
    rep["all"] = (tot_in, tot)
    (OUT / "box.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("pairs", "fit", "box"))
    ap.add_argument("names", nargs="*")
    a = ap.parse_args()
    if a.cmd == "pairs":
        for n in a.names or list(CAPS):
            pairs(n)
    elif a.cmd == "fit":
        fit()
    else:
        box()


if __name__ == "__main__":
    main()
