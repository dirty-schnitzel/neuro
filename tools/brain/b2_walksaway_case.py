"""2b-2 offline, item `walksaway`: an approach whose target walks away - the case, from a live run's tick records.

    python b2_walksaway_case.py trace RUN T0 T1 [MOB ...]   -> every tick in [T0, T1]: our x, place, the combat terms
                                                              (state, due, approach, walk), the named mobs' x / state /
                                                              seen and speed, and on a tick with options each row
                                                              (name, target, p, touch, x_end)
    python b2_walksaway_case.py approaches RUN [RUN ...]    -> every approach of the runs (a chosen "approach" run of
                                                              ticks, its walk key down): the walk forecast at its start
                                                              (x_end - x), the walk made (x where the approach ended),
                                                              the target's own walk meanwhile, the other surviving mobs
                                                              of our floor the walk passed within touch reach of, and
                                                              the touches on us (`hits.miss` / HP falls) within it
    python b2_walksaway_case.py speeds RUN [RUN ...]        -> the mobs' walking: the speed of a seen live mob's run of
                                                              ticks one way (px/s), and how long it keeps one way

The records: `timings.track` (us = [x, y, place, facing]; mobs = [id, kind, x, y, half, state, seen]),
`timings.u.goals.combat.terms`, `timings.u.options`, `timings.u.choices`. A touch on us: the run's `analyst\\
d6_touches.json` (D-6) / `d4_touches.json` when there, else none counted.
"""
import json
import statistics as stt
import sys
from pathlib import Path

RUNS = Path("C:/Users/Yoav/dev/neuro/runs/v2")
REACH = 329.8       # JenkinsJob2's reach, px, as D-6's approach rows give it (x_end = target - half - drawn x R)


def ticks(run):
    out = []
    with open(RUNS / run / "ticks.jsonl", encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            t = (r.get("obs") or {}).get("t")
            tm = r.get("timings") or {}
            tr = tm.get("track") or {}
            u = tm.get("u") or {}
            comb = (u.get("goals") or {}).get("combat") or {}
            ch = next((c for c in u.get("choices") or [] if c.get("goal") == "combat"), None)
            out.append({"t": t, "us": tr.get("us"), "mobs": {m[0]: m for m in tr.get("mobs") or []},
                        "terms": comb.get("terms") or {}, "opts": u.get("options") or [],
                        "chosen": None if ch is None else (ch["chosen"], ch.get("target")),
                        "chopts": [] if ch is None else ch.get("options") or [],
                        "held": tm.get("held") or [], "hp": (r.get("obs") or {}).get("hp_now")})
    return out


def touches(run):
    for name in ("d6_touches.json", "d4_touches.json", "touches.json"):
        p = RUNS / run / "analyst" / name
        if p.exists():
            d = json.load(open(p, encoding="utf-8"))
            if isinstance(d, dict):             # {"bot-<run>": [...]}: this run's key
                tag = "bot-" + run.replace("damage_", "")
                rows = d.get(tag) or next(iter(d.values()))
            else:
                rows = d
            out = [(float(x["t"]), x.get("toucher")) for x in rows if x.get("kind") != "other"]
            return out, f"{name} ({len(out)} touches, 'other' left out)"
    return [], None


def speed(T, i, mid, back=6):
    """The mob's px/s over up to `back` ticks before tick i (seen on both ends), None."""
    m1 = T[i]["mobs"].get(mid)
    if not m1:
        return None
    for k in range(i - back, i):
        if k >= 0:
            m0 = T[k]["mobs"].get(mid)
            if m0 and m0[6] and m1[6] and T[i]["t"] > T[k]["t"]:
                return (m1[2] - m0[2]) / (T[i]["t"] - T[k]["t"])
    return None


def trace(run, t0, t1, mobs):
    T = ticks(run)
    for i, r in enumerate(T):
        if r["t"] is None or not (t0 <= r["t"] <= t1):
            continue
        tm = r["terms"]
        us = r["us"] or [None] * 4
        line = (f"{r['t']:8.3f} us x {us[0]} {us[2]} | {tm.get('state')} due {tm.get('due')} appr {tm.get('approach')}"
                f" walk {tm.get('walk')} held {r['held']} hp {r['hp']}")
        for mid in mobs:
            m = r["mobs"].get(mid)
            if m:
                v = speed(T, i, mid)
                line += f" | m{mid} x {m[2]} {m[5]}{'' if m[6] else ' unseen'} v {'-' if v is None else round(v)}"
        print(line)
        if r["chosen"]:
            print(f"          CHOSE {r['chosen']}")
        if tm.get("due") and r["opts"]:
            for o in r["opts"]:
                print(f"            {o['name']:<26} tgt {o.get('target')} p {o.get('p')} V {o.get('V')} touch {o.get('touch')}"
                      f" x_end {o.get('x_end')}")


def approaches(runs):
    rows = []
    for run in runs:
        T = ticks(run)
        tch, src = touches(run)
        i = 0
        n = len(T)
        while i < n:
            c = T[i]["chosen"]
            if not (c and c[0].startswith("approach")):
                i += 1
                continue
            side = 1 if c[0].endswith("right") else -1
            tgt = c[1]
            opt = next((o for o in T[i]["opts"] if o["name"] == c[0]), None)
            x0 = (T[i]["us"] or [None])[0]
            m0 = T[i]["mobs"].get(tgt)
            if x0 is None or m0 is None:
                i += 1
                continue
            # the walk forecast at the choice: the option's own x_end (D-6 on), else (D-4: no option rows) the target
            # held still at the distance drawn for it (the next tick's terms.approach) - REACH, JenkinsJob2's
            drawn = next(((T[k]["terms"].get("approach") or [None, None])[1] for k in range(i + 1, min(n, i + 4))
                          if (T[k]["terms"].get("approach") or [None])[0] == tgt), None)
            if opt is not None and opt.get("x_end") is not None:
                fore = (opt["x_end"] - x0) * side
            elif drawn is not None:
                fore = (m0[2] - x0) * side - m0[4] - drawn * REACH
            else:
                i += 1
                continue
            if opt is None:                     # D-4: the choice's own row (no target, no touch logged)
                opt = {"p": next((o["p"] for o in T[i]["chopts"] if o["name"] == c[0]), None), "touch": None}
            # the approach lasts until another option is chosen (the same approach chosen again goes on - its walk key
            # may wait for a swing's end), or the terms name another approach
            j = i + 1
            while j < n and not (T[j]["chosen"] and tuple(T[j]["chosen"]) != tuple(c)) and \
                    (T[j]["terms"].get("approach") or [tgt])[0] == tgt:
                j += 1
            end = j - 1
            xs = [(T[k]["us"] or [None])[0] for k in range(i, end + 1)]
            xs = [x for x in xs if x is not None]
            walked = (xs[-1] - x0) * side if xs else 0.0
            m0, m1 = T[i]["mobs"].get(tgt), None
            for k in range(end, i - 1, -1):
                if T[k]["mobs"].get(tgt):
                    m1 = T[k]["mobs"][tgt]
                    break
            tgt_walk = None if not (m0 and m1) else (m1[2] - m0[2]) * side
            # other mobs whose body (+ touch reach 10 px) the walk passed through, live at that tick
            passed = {}
            for k in range(i, end + 1):
                us = T[k]["us"]
                if not us:
                    continue
                for mid, m in T[k]["mobs"].items():
                    if mid == tgt or m[5] != "live" or abs(m[3] - us[1]) > 30:
                        continue
                    if abs(m[2] - us[0]) <= m[4] + 10:
                        passed.setdefault(mid, round(T[k]["t"], 2))
            t_a, t_b = T[i]["t"], T[end]["t"]
            hit = [x for x in tch if t_a <= x[0] <= t_b + 0.6]
            rows.append({"run": run, "t0": round(t_a, 2), "t1": round(t_b, 2), "side": side, "tgt": tgt,
                         "p": opt.get("p"), "touch": opt.get("touch"), "fore": round(fore, 1), "walked": round(walked, 1),
                         "over": round(walked - fore, 1), "tgt_walk": None if tgt_walk is None else round(tgt_walk, 1),
                         "passed": passed, "touched": hit, "ticks": end - i + 1})
            i = end + 1
        print(f"{run}: touches from {src}")
    for r in rows:
        print(f"  {r['run'][-9:]} {r['t0']:7.2f}-{r['t1']:7.2f} tgt {r['tgt']:>3} side {r['side']:+d} p {r['p']} touch {r['touch']}"
              f" | fore {r['fore']:7.1f} walked {r['walked']:7.1f} over {r['over']:7.1f} tgt walked {r['tgt_walk']}"
              f" | passed {r['passed'] or '-'} touched {r['touched'] or '-'}")
    real = [r for r in rows if r["walked"] > 5]
    print(f"\napproaches (a chosen approach run) {len(rows)}; that walked > 5 px {len(real)}")
    if real:
        for key in ("fore", "walked", "over"):
            v = sorted(r[key] for r in real)
            print(f"  {key:7s} min {v[0]} median {stt.median(v)} p90 {v[int(0.9 * (len(v) - 1))]} max {v[-1]}")
        tw = sorted(r["tgt_walk"] for r in real if r["tgt_walk"] is not None)
        print(f"  target's own walk (+ = away) min {tw[0]} median {stt.median(tw)} max {tw[-1]}")
        print(f"  over 60 px past the forecast: {sum(r['over'] > 60 for r in real)}; passed a non-target live mob "
              f"within reach: {sum(bool(r['passed']) for r in real)}; a touch within (+0.6 s): "
              f"{sum(bool(r['touched']) for r in real)}")
    return rows


def speeds(runs):
    for run in runs:
        T = ticks(run)
        last = {}
        legs = []                               # (mid, kind, seconds one way, px/s)
        cur = {}
        for k in range(1, len(T)):
            dt = T[k]["t"] - T[k - 1]["t"]
            if dt <= 0:
                continue
            for mid, m in T[k]["mobs"].items():
                p = T[k - 1]["mobs"].get(mid)
                if not (p and m[6] and p[6] and m[5] == "live" and p[5] == "live"):
                    if mid in cur:
                        legs.append(cur.pop(mid))
                    continue
                v = (m[2] - p[2]) / dt
                d = 0 if abs(v) < 15 else (1 if v > 0 else -1)
                c = cur.get(mid)
                if c and c["d"] == d:
                    c["s"] += dt
                    c["px"] += abs(m[2] - p[2])
                else:
                    if c:
                        legs.append(c)
                    cur[mid] = {"mid": mid, "kind": m[1], "d": d, "s": dt, "px": abs(m[2] - p[2])}
        legs += cur.values()
        mv = [g for g in legs if g["d"] and g["s"] >= 0.2]
        print(f"{run}: legs one way (>= 0.2 s) {len(mv)}; standing legs {sum(1 for g in legs if not g['d'] and g['s'] >= 0.2)}")
        for kind in sorted({g["kind"] for g in mv}):
            g = [x for x in mv if x["kind"] == kind]
            sp = sorted(x["px"] / x["s"] for x in g)
            du = sorted(x["s"] for x in g)
            q = lambda v, f: v[int(f * (len(v) - 1))]       # noqa: E731
            print(f"  kind {kind}: n {len(g)} speed px/s p10 {q(sp, .1):.0f} median {stt.median(sp):.0f} p90 {q(sp, .9):.0f}"
                  f" | one way s p10 {q(du, .1):.2f} median {stt.median(du):.2f} p90 {q(du, .9):.2f} max {du[-1]:.2f}")


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "trace":
        trace(sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), [int(x) for x in sys.argv[5:]])
    elif what == "approaches":
        approaches(sys.argv[2:])
    elif what == "speeds":
        speeds(sys.argv[2:])
