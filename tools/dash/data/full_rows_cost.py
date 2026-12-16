"""What it costs to log EVERY goal's option rows on EVERY tick, plus the turn mark (dashboard plan, question 2).

usage: python tools/dash/data/full_rows_cost.py [--code DIR] [--spec JJ2:1] [--run RUN_DIR] --out JSON

The real utility brain (its code from DIR: by default a `git archive` of utility-build at 5932bcc, the code the
live run utility_step2b1b_2 ran - F:/dev/maple-corpus/work/dashboard-plan/data/code_5932bcc) is driven over a
capture's kept replay by the existing open-loop harness, tools/brain/replay_combat.replay (the user's keys as ours,
30 ticks a second, no video, no GPU). Two passes over the same stretch:
  A  the brain as it is: Utility.step's own cost per tick (brain.ms: the Situation + both tiers + the log)
  B  the same, and after every step the extra rows are built from that tick's options (Combat.opts; each Potion's
     options, kept by a thin wrapper on Potion.options) and timed alone with perf_counter:
       b1  per goal, per option: name, gain, secs, V, habit, target                   (what exists on every tick)
       b2  b1 + u and p (tiers.utilities + the softmax over that goal's options, as tiers.choose computes them,
           computed apart - nothing is set on the options)
       b3  b2 + Combat's per-shot data: side, turn, gain0, touch, kind_habit, side_habit, ctx
     each with the turn mark's ids (sorted(Combat.turned)), and json.dumps(compact) of the block timed and sized.
In open loop Combat.take returns early, so the turn mark stays empty here; its cost is a sorted() of a few ints.
Also read from RUN_DIR's ticks.jsonl: the live brain's own cost (timings.u.ms) and the size of the logged `choices`.
"""
import argparse
import json
import math
import os
import sys
import time

import numpy as np

DEF_CODE = r"F:\dev\maple-corpus\work\dashboard-plan\data\code_5932bcc"


def pct(a, nd=4):
    a = np.asarray(a, float)
    if not len(a):
        return None
    return {"n": int(len(a)), "min": round(float(a.min()), nd), "p50": round(float(np.percentile(a, 50)), nd),
            "mean": round(float(a.mean()), nd), "p90": round(float(np.percentile(a, 90)), nd),
            "p99": round(float(np.percentile(a, 99)), nd), "max": round(float(a.max()), nd)}


def build(brain, s, variant, utilities):
    """The option rows of every goal now + the turn mark (variant 1, 2, 3 as in the docstring)."""
    tiers, st, L = brain.tiers, brain.style, brain.tiers.likeness
    out = {}
    for g in tiers.goals:
        oo = brain.combat.opts if g is brain.combat else (getattr(g, "_last", None) or [])
        rows = []
        if oo:
            if variant >= 2:
                u = utilities(oo, st.tau(g.name, s.rho), st.kappa(g.name), L)
                top = max(u)
                e = [math.exp(x - top) for x in u]
                tot = sum(e)
            for k, o in enumerate(oo):
                d = o.data if isinstance(o.data, dict) else None
                r = {"name": o.name, "gain": round(o.gain, 3), "secs": round(o.secs, 3), "V": round(o.V, 3),
                     "habit": round(o.habit, 4), "target": None if d is None or d.get("target") is None else int(d["target"])}
                if variant >= 2:
                    r["u"] = round(u[k], 4)
                    r["p"] = round(e[k] / tot, 4)
                if variant >= 3 and d is not None and d.get("do") == "shot":
                    r.update({"side": d["side"], "turn": bool(d["turn"]), "gain0": round(d["gain0"], 3),
                              "touch": d["touch"], "kh": round(d["kind_habit"], 4), "sh": round(d["side_habit"], 4),
                              "ctx": d["ctx"]})
                rows.append(r)
        out[g.name] = rows
    out["turned"] = sorted(int(m) for m in brain.combat.turned) if brain.combat is not None else []
    return out


def live_costs(run_dir):
    ms, ch_bytes, ch_ticks = [], [], 0
    with open(os.path.join(run_dir, "ticks.jsonl"), "rb") as f:
        for raw in f:
            r = json.loads(raw)
            u = (r.get("timings") or {}).get("u")
            if not u:
                continue
            if u.get("ms") is not None:
                ms.append(u["ms"])
            if u.get("choices"):
                ch_ticks += 1
                ch_bytes.append(len(json.dumps(u["choices"], separators=(",", ":"))))
    return {"run": run_dir, "u_ms": pct(ms), "choices_bytes_compact": pct(ch_bytes, 1), "choice_ticks": ch_ticks}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--code", default=DEF_CODE)
    ap.add_argument("--spec", default="JJ2:1")
    ap.add_argument("--run", default=r"C:\Users\Yoav\dev\neuro\runs\v2\utility_step2b1b_2")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    sys.path.insert(0, a.code)
    sys.path.insert(0, os.path.join(a.code, "tools", "brain"))
    import replay_combat as rc
    from neuro.brain.utility import style as styles
    from neuro.brain.utility.potion import Potion
    from neuro.brain.utility.tiers import utilities

    style = styles.load("user")
    hands = rc.hands_lib()

    # ---- pass A: the brain as it is
    t0 = time.perf_counter()
    brainA = rc.replay(a.spec, style, hands, lambda t, b: None)
    took_a = time.perf_counter() - t0

    # ---- pass B: + the rows, timed apart
    orig = Potion.options

    def kept(self, s):
        r = orig(self, s)
        self._last = r
        return r

    Potion.options = kept
    rec = {1: [], 2: [], 3: []}
    dump_us, size = {1: [], 2: [], 3: []}, {1: [], 2: [], 3: []}
    n_opts = {"combat": [], "potion.hp": [], "potion.mp": []}
    decided, combat_names = [], {}
    pc = time.perf_counter

    def on_tick(t, brain):
        s = brain.situation
        if s is None or not brain.log or brain.log.get("stop"):
            return
        for v in (1, 2, 3):
            q0 = pc()
            blk = build(brain, s, v, utilities)
            q1 = pc()
            js = json.dumps(blk, separators=(",", ":"))
            q2 = pc()
            rec[v].append(1e6 * (q1 - q0))
            dump_us[v].append(1e6 * (q2 - q1))
            size[v].append(len(js))
        n_opts["combat"].append(len(brain.combat.opts))
        for p in brain.potions.values():
            n_opts[p.name].append(len(getattr(p, "_last", None) or []))
        decided.append(bool(brain.log.get("choices")))
        for o in brain.combat.opts:
            nm = o.name.rsplit(" ", 1)[0] if o.name.endswith((" left", " right")) else o.name
            combat_names[nm] = combat_names.get(nm, 0) + 1

    t0 = time.perf_counter()
    brainB = rc.replay(a.spec, style, hands, on_tick)
    took_b = time.perf_counter() - t0
    Potion.options = orig

    msA, msB = np.asarray(brainA.ms), np.asarray(brainB.ms)
    dec = np.asarray(decided)
    out = {
        "code": a.code, "spec": a.spec, "ticks": int(len(msA)), "took_s": [round(took_a, 1), round(took_b, 1)],
        "step_ms_passA": pct(msA), "step_ms_passB": pct(msB),
        "rows_us": {f"b{v}": pct(rec[v], 2) for v in rec},
        "rows_us_on_decision_ticks": {f"b{v}": pct(np.asarray(rec[v])[dec], 2) for v in rec},
        "rows_us_on_other_ticks": {f"b{v}": pct(np.asarray(rec[v])[~dec], 2) for v in rec},
        "json_dumps_us": {f"b{v}": pct(dump_us[v], 2) for v in dump_us},
        "bytes_compact": {f"b{v}": pct(size[v], 1) for v in size},
        "share_ticks_decided": round(float(dec.mean()), 4),
        "options_per_tick": {g: {**pct(v, 2), "zero_share": round(float(np.mean(np.asarray(v) == 0)), 4)}
                             for g, v in n_opts.items()},
        "combat_options_hist": {int(k): int(c) for k, c in zip(*np.unique(n_opts["combat"], return_counts=True))},
        "combat_option_names_ticks": combat_names,
        "live": live_costs(a.run) if a.run else None,
        "period_ms": 33.333,
    }
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
