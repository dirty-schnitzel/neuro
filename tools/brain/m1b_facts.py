"""PLAN-motor step M1b, AGAINST THE FOOTAGE: the character's CALCULATED facts (neuro/track/facts.py, from the capture's
recorded profile and the client files) beside what the five kept replays show. No video, no GPU, nothing pressed.

    python tools/brain/m1b_facts.py table            the calculated facts against PLAN-motor part 7's numbers
    python tools/brain/m1b_facts.py run [NAME ...]   the live pieces over each capture: the lags, the 3 % check, the buffs,
                                                     the casts against the swing       NAME: JJ2 M1 M2 M3 REF
    -> F:/dev/maple-corpus/work/motor/m1b/facts_table.json, facts_<NAME>.json

table   Part 7's numbers are amend_move_q1.py's (utility-plan/amend/move/q1_<NAME>.json: fitted lines and parabolas,
        split by "Haste cast in the last 100 s"); the calculated ones are `facts.motion()` at the recorded
        character's Speed and Jump with and without Haste. The gate's tolerances: the walk within 1 %, the air time
        within 0.01 s, the apex within 2 px, the hop within 5 %, climbing within 2 %. A row with under MIN_N cases is
        printed and not judged. The hop = the fitted distance of the jumps with a walk key (p50: every such jump; p75:
        the plateau, the key held to the landing).
run     The capture replayed through track/measure.SelfMeasure, track/events.Events (no mobs: the casts and the HUD's
        steps) and track/facts.Buffs exactly as perception/perceiver.py `_ours` runs them live, on capload's arrays
        (our place by the tracker's own rule with our keys). Printed: `us.takeoff_lag_s` and `us.cast_lag_s` as the
        run measured them; what was SEEN beside each calculated fact (walk, climb, air time, apex) and every line of
        the 3 % check; the buffs' fact events; the gaps between two casts of the attack skill under the swing in force
        (`us.swing_s` then), and every MP step of the cast's cost that no cast explains - the double MP steps - with
        the attack key-down before it, if any, and its gap to the cast before.
"""
import argparse
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from capload import Cap, ROOT  # noqa: E402
from neuro import profile  # noqa: E402
from neuro.config import CORPUS, Config  # noqa: E402
from neuro.gamedata import load_skills  # noqa: E402
from neuro.track import facts as F  # noqa: E402

OUT = Path(CORPUS) / "work" / "motor" / "m1b"
Q1 = Path(CORPUS) / "work" / "utility-plan" / "amend" / "move"
CAPS = {"JJ2": "20261210_001917_1#0", "M1": "20261126_200826_2#0", "M2": "20261126_202434_4#0",
        "M3": "20261127_235920_1#2", "REF": "20261210_103325_2#0"}
MIN_N = 10
TOL = {"walk": ("rel", 0.01), "climb": ("rel", 0.02), "air": ("abs", 0.01), "apex": ("abs", 2.0), "hop": ("rel", 0.05)}


def table():
    skills = load_skills()
    rows, bad, few = [], [], []
    for name, cap in CAPS.items():
        prof = profile.recorded(cap)
        q = json.loads((Q1 / f"q1_{name}.json").read_text(encoding="utf-8"))
        splits = [("all", ())] if name == "JJ2" else [("nohaste", ()), ("haste", ("Haste",))]
        for split, active in splits:
            f = F.base()
            F.add_profile(f, prof, skills, active=active)
            seen = {"walk": (q["walk"]["segments"].get(split), "p50", f["us.walk_speed"]),
                    "climb": (q["climb"]["up"].get(split), "p50", f["us.climb_speed"]),
                    "air": (q["jump"]["air_fit"].get(split), "p50", f["us.air_s"]),
                    "apex": (q["jump"]["apex_fit"].get(split), "p50", f["us.apex_px"]),
                    "hop": (q["jump"]["moving_dx_fit"].get(split), "p75", f["us.hop_px"])}
            for what, (d, p, calc) in seen.items():
                if not d or not d.get("n"):
                    continue
                kind, tol = TOL[what]
                v = d[p]
                off = v - calc
                ok = abs(off) <= (tol * calc if kind == "rel" else tol)
                r = {"cap": name, "state": f"Speed {f['us.speed']}, Jump {f['us.jump']}" + (" (Haste)" if active else ""),
                     "what": what, "calculated": calc, "seen": v, "n": d["n"], "off": round(off, 4),
                     "off_pct": round(100 * off / calc, 2), "within": bool(ok), "judged": d["n"] >= MIN_N,
                     "p10_p90": [d.get("p10"), d.get("p90")]}
                if what == "hop":
                    r["seen_p50"] = d["p50"]
                rows.append(r)
                (bad if r["judged"] and not ok else few if not r["judged"] else []).append(r)
    print(f"{'capture':4s} {'state':28s} {'fact':6s} {'calculated':>10s} {'seen':>8s} {'n':>5s} {'off':>8s}  within its tolerance")
    for r in rows:
        mark = ("yes" if r["within"] else "NO") if r["judged"] else f"(n < {MIN_N}: not judged; " + \
            ("inside" if r["within"] else "outside") + ")"
        print(f"{r['cap']:4s} {r['state']:28s} {r['what']:6s} {r['calculated']:10.3f} {r['seen']:8.3f} {r['n']:5d} "
              f"{r['off_pct']:+7.2f}%  {mark}" + (f"   (p50 of every walking jump: {r['seen_p50']})" if "seen_p50" in r else ""))
    print(f"\njudged rows: {sum(r['judged'] for r in rows)}; outside their tolerance: {len(bad)}; rows with n < {MIN_N}: {len(few)}")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "facts_table.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")


class _Us:
    def __init__(self):
        self.place = SimpleNamespace(x=None, y=None, place=-1, node=0)
        self.held, self.seen, self.hp, self.mp = set(), False, None, None


def run(name):
    from neuro.track.events import Events
    from neuro.track.measure import SelfMeasure
    cap = Cap(CAPS[name])
    prof, skills, cfg = cap.profile, load_skills(), Config()
    reg = F.base(cfg)
    F.add_profile(reg, prof, skills)
    measure = SelfMeasure(reg, prof, skills)
    ev = Events(prof, skills, {}, reg.get("us.stance_ms"), cfg.events, facts=reg)
    buffs = F.Buffs(reg, prof, skills)
    reg.drain()
    us, keys, ki = _Us(), sorted(cap.keys, key=lambda k: k["t"]), 0
    names = cap.PLACES
    fact_ev, hud_other, swing_at = [], [], []
    attack = prof.roles().get("attack")
    cost = measure.cost.get(attack)
    for i in range(cap.n):
        t = float(cap.T[i])
        k0 = ki
        while ki < len(keys) and keys[ki]["t"] <= t:
            ki += 1
        kk = keys[k0:ki]
        for k in kk:
            if k["key"] in ("left", "right", "up", "down"):
                (us.held.add if k["down"] else us.held.discard)(k["key"])
        ok = cap.place[i] >= 0 and not np.isnan(cap.me[i, 0])
        us.seen = bool(ok)
        if ok:
            us.place.x, us.place.y = float(cap.me[i, 0]), float(cap.me[i, 1])
            us.place.place, us.place.node = int(cap.place[i]), int(cap.node[i])
        us.hp = None if cap.hp[i] is None else [cap.hp[i], cap.hp_max[i]]
        us.mp = None if cap.mp[i] is None else [cap.mp[i], cap.mp_max[i]]
        measure.update(t, us, kk)
        out = ev.update(t, kk, {"hp": us.hp, "mp": us.mp, "exp": cap.exp[i]},
                        (us.place.x, us.place.y) if ok else None, names[us.place.place] if ok else None, (), ())
        for x in out:
            if x["ev"] == "cast":
                measure.cast_seen(x["t"], x["t_mp"], x["key"], x["how"], x["until"])
                buffs.on_cast(x["t"], x["skill"], t)
            elif x["ev"] == "mp" and x["cause"] == "other" and cost and x["d"] == -cost:
                hud_other.append(x["t"])
        buffs.update(t)
        fact_ev += reg.drain()
    for x in ev.finish():
        if x["ev"] == "mp" and x["cause"] == "other" and cost and x["d"] == -cost:
            hud_other.append(x["t"])
    casts = [c for c in ev.all_casts if c.key == attack]
    res = {"name": name, "cap": CAPS[name], "character": prof.path.name, "minutes": round((cap.T[-1] - cap.T[0]) / 60, 1),
           "casts": len(casts), "casts_by_how": {}, "seen": measure.report(), "lines": measure.lines}
    for c in casts:
        res["casts_by_how"][c.how] = res["casts_by_how"].get(c.how, 0) + 1
    print(f"\n===== {name} ({prof.path.name}; {res['minutes']} min): {len(casts)} casts of the attack skill {res['casts_by_how']}; "
          f"other casts {sum(1 for c in ev.all_casts if c.key != attack)}")
    lag = {n: (reg[n], reg.fact(n).n, reg.fact(n).rule) for n in ("us.takeoff_lag_s", "us.cast_lag_s")}
    res["lags"] = lag
    print(f"  the lags, the run's own (value, n; the start value beside it): {lag}")
    print("  seen beside the calculated facts (value, n) at the capture's end: "
          + ", ".join(f"{k} {v}" for k, v in res["seen"].items() if k.startswith("us.")))
    print(f"  the 3 % check: {len(measure.lines)} line(s)")
    for x in measure.lines:
        print(f"     t {x['t'] - cap.T[0]:.0f} s into the capture: {x['line']}")
    bf = [e for e in fact_ev if e["name"] in ("us.buffs", "us.speed", "us.attack_speed", "us.swing_s", "us.walk_speed")]
    n_by = {}
    for e in bf:
        n_by[e["name"]] = n_by.get(e["name"], 0) + 1
    res["buff_fact_events"] = n_by
    res["fact_events"] = [e for e in fact_ev if e["name"].startswith("us.")]
    first = {s.name: next((round(c.t - cap.T[0], 1) for c in ev.all_casts if c.skill == s.name), None)
             for s in prof.skills if s.use == "buff"}
    print(f"  the buffs: fact events {n_by}; each buff's first cast, s into the capture: {first}")
    # the casts against the swing in force
    under, gaps = [], []
    for a, b in zip(casts, casts[1:]):
        if a.how == "key" and b.how == "key":
            g = b.t - a.t
            gaps.append(g - a.swing)
            if g < a.swing:
                under.append((round(a.t - cap.T[0], 2), round(g, 4), a.swing))
    res["gaps_under_swing"] = under
    lo = sorted(gaps)[:5]
    print(f"  cast -> cast gaps (both by a key-down: {len(gaps)}): under the swing in force {len(under)} {under[:6]}; the "
          f"lowest gap minus the swing: {[round(x, 4) for x in lo]}")
    # MP steps of the cast's cost that no cast explains: the double steps
    downs = [k["t"] for k in keys if k["down"] and k["key"] == attack]
    ct = [c.t for c in casts]
    dbl = []
    for ts in hud_other:
        j = int(np.searchsorted(ct, ts)) - 1
        prev = casts[j] if j >= 0 else None
        kd = [d for d in downs if ts - 0.30 <= d <= ts and (prev is None or d > prev.t + 1e-6)]
        dbl.append({"t": round(ts - cap.T[0], 2), "after_the_cast_before": None if prev is None else round(ts - prev.t, 3),
                    "swing": None if prev is None else prev.swing,
                    "key_down_before_it": None if not kd else round(kd[0] - cap.T[0], 2),
                    "that_key_down_after_the_cast": None if not kd or prev is None else round(kd[0] - prev.t, 3)})
    res["unexplained_cost_steps"] = dbl
    print(f"  MP steps of the cast's cost ({cost}) that no cast explains: {len(dbl)}")
    for x in dbl[:20]:
        print(f"     t {x['t']} s: {x['after_the_cast_before']} s after the cast before it (its swing {x['swing']}); an attack "
              f"key-down before the step: " + ("none" if x["key_down_before_it"] is None else
                                               f"{x['that_key_down_after_the_cast']} s after that cast"))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"facts_{name}.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("table", "run"))
    ap.add_argument("names", nargs="*")
    a = ap.parse_args()
    if a.cmd == "table":
        table()
    else:
        for n in a.names or list(CAPS):
            run(n)


if __name__ == "__main__":
    main()
