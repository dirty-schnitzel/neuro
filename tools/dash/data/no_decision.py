"""The ticks without a Combat decision, read from a utility hunt's ticks.jsonl (read only; dashboard plan, question 1).

usage: python tools/dash/data/no_decision.py RUN_DIR [RUN_DIR ...] --out JSON

Per tick: was a Combat choice made (timings.u.choices has goal "combat"), and if not, WHY, inferred from the record
(the brain logs no reason; the rules are Tiers.step and Combat.decision_due in utility-build, 5932bcc):
  paused          timings.u is None (the scene camera lost: no brain step)
  stop            timings.u.stop
  no option       goals.combat.G is None -> "not seen" (timings.track.us None), "rope" (us place rope), else "other"
  not active      Combat has options but fg != "combat"
  busy air        t < terms.free_at - lead_s (0.2 s), our place "air"   (a jump-shot's flight: nothing re-planned)
  busy swing      t < terms.free_at - lead_s, place not "air"           (a swing runs)
  approach        an approach under way (terms.approach set, terms.walk != 0) and no new shot offered
  again / air     the rest: Combat.again_t (0.2-0.3 s after a decision, not logged) or an air we did not plan
Runs of consecutive ticks without a Combat choice: length in ticks and ms (obs.t of the first tick of the run to the
obs.t of the next choice tick), labelled by the category of most of their ticks. The age of "the last choice shown"
on every tick (0 on a choice tick), for the last Combat choice of any kind and for the last one that was not "wait".
Per goal: the share of ticks with options (G not None), and the option counts seen on choice ticks.
"""
import json
import os
import sys
from collections import Counter, defaultdict

import numpy as np

LEAD_S = 0.2


def pct(a):
    a = np.asarray(a, float)
    if not len(a):
        return None
    return {"n": int(len(a)), "min": round(float(a.min()), 3), "p10": round(float(np.percentile(a, 10)), 3),
            "p50": round(float(np.percentile(a, 50)), 3), "mean": round(float(a.mean()), 3),
            "p90": round(float(np.percentile(a, 90)), 3), "p99": round(float(np.percentile(a, 99)), 3),
            "max": round(float(a.max()), 3)}


def why(r):
    tm = r.get("timings") or {}
    u = tm.get("u")
    if u is None:
        return "paused"
    if u.get("stop"):
        return "stop"
    c = (u.get("goals") or {}).get("combat")
    tr = tm.get("track") or {}
    us = tr.get("us")
    place = us[2] if us else None
    if c is None or c.get("G") is None:
        return "no option: not seen" if us is None else "no option: rope" if place == "rope" else "no option: other"
    if u.get("fg") != "combat":
        return "not active"
    terms = c.get("terms") or {}
    fa = terms.get("free_at")
    if fa is not None and u["t"] < fa - LEAD_S:
        return "busy air" if place == "air" else "busy swing"
    if terms.get("approach") is not None and terms.get("walk"):
        return "approach"
    return "again / air" if place != "air" else "air (unplanned?)"


def run(d):
    T, cats, combat_choice, any_choice, chosen = [], [], [], [], []
    goal_has = Counter()
    nopt = defaultdict(list)
    fg = Counter()
    acts_on_nochoice = Counter()
    n = 0
    with open(os.path.join(d, "ticks.jsonl"), "rb") as f:
        for raw in f:
            r = json.loads(raw)
            n += 1
            t = r["obs"]["t"]
            u = (r.get("timings") or {}).get("u")
            ch = (u or {}).get("choices") or []
            cc = [c for c in ch if c["goal"] == "combat"]
            T.append(t)
            any_choice.append(bool(ch))
            combat_choice.append(bool(cc))
            chosen.append(cc[0]["chosen"] if cc else None)
            cats.append("choice" if cc else why(r))
            fg[(u or {}).get("fg") if u else "paused"] += 1
            if u:
                for g, row in (u.get("goals") or {}).items():
                    if row.get("G") is not None:
                        goal_has[g] += 1
                for c in ch:
                    nopt[c["goal"]].append(len(c["options"]))
                if not cc and u.get("acts"):
                    for a in u["acts"]:
                        acts_on_nochoice[a["act"]] += 1
    T = np.asarray(T)
    per_tick = Counter(cats)
    # runs of ticks without a Combat choice
    runs = []
    i = 0
    while i < n:
        if combat_choice[i]:
            i += 1
            continue
        j = i
        while j < n and not combat_choice[j]:
            j += 1
        c = Counter(cats[i:j])
        end_t = T[j] if j < n else T[-1]
        runs.append({"i0": i, "len": j - i, "ms": 1000 * float(end_t - T[i]), "label": c.most_common(1)[0][0],
                     "mixed": len(c) > 1})
        i = j
    by_label = defaultdict(list)
    for x in runs:
        by_label[x["label"]].append(x)
    # the age of the choice shown
    age_any, age_nonwait = [], []
    last_any = last_nw = None
    for k in range(n):
        if combat_choice[k]:
            last_any = T[k]
            if chosen[k] != "wait":
                last_nw = T[k]
        if last_any is not None:
            age_any.append(1000 * (T[k] - last_any))
        if last_nw is not None:
            age_nonwait.append(1000 * (T[k] - last_nw))
    # what the choice ticks chose
    ch_names = Counter(" ".join(c.split()[:-1]) if c and c.split()[-1] in ("left", "right") else c
                       for c in chosen if c)
    # consecutive choice ticks choosing the same thing (e.g. "wait" on every tick of a free body)
    same_streak = []
    k = 0
    while k < n:
        if not combat_choice[k]:
            k += 1
            continue
        j = k
        while j < n and combat_choice[j] and chosen[j] == chosen[k]:
            j += 1
        same_streak.append((chosen[k], j - k))
        k = j
    streak_by = defaultdict(list)
    for name, L in same_streak:
        streak_by[name.split()[0] if name else name].append(L)
    return {
        "run": d, "ticks": n,
        "share_any_choice": round(sum(any_choice) / n, 4), "share_combat_choice": round(sum(combat_choice) / n, 4),
        "share_combat_choice_not_wait": round(sum(1 for k in range(n) if combat_choice[k] and chosen[k] != "wait") / n, 4),
        "fg": dict(fg),
        "per_tick_category": dict(per_tick.most_common()),
        "runs_without_combat_choice": {
            "all": {"n": len(runs), "ticks": pct([x["len"] for x in runs]), "ms": pct([x["ms"] for x in runs]),
                    "mixed_share": round(sum(x["mixed"] for x in runs) / max(len(runs), 1), 3)},
            **{lab: {"n": len(v), "ticks": pct([x["len"] for x in v]), "ms": pct([x["ms"] for x in v])}
               for lab, v in sorted(by_label.items(), key=lambda kv: -len(kv[1]))},
            "longest": sorted(runs, key=lambda x: -x["len"])[:8],
        },
        "age_of_last_combat_choice_ms": pct(age_any),
        "age_of_last_non_wait_choice_ms": pct(age_nonwait),
        "combat_chosen_on_choice_ticks": dict(ch_names.most_common()),
        "same_choice_streaks_ticks": {k: pct(v) for k, v in streak_by.items()},
        "acts_on_ticks_without_combat_choice": dict(acts_on_nochoice),
        "goal_has_options_share": {g: round(v / n, 4) for g, v in goal_has.items()},
        "options_on_choice_ticks": {g: {**pct(v), "hist": dict(sorted(Counter(v).items()))} for g, v in nopt.items()},
    }


if __name__ == "__main__":
    args = sys.argv[1:]
    out = args[args.index("--out") + 1]
    dirs = [a for a in args if a not in ("--out", out)]
    res = [run(d) for d in dirs]
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    for r in res:
        print(json.dumps({k: v for k, v in r.items() if k != "runs_without_combat_choice"}, indent=None)[:3000])
        print(json.dumps(r["runs_without_combat_choice"], indent=None)[:4000])
