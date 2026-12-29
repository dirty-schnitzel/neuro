"""THE STEPS' ENDS IN WHOLE SIMULATED HUNTS (the clearing loop's round 2, config `foresee_end`): the runs of clear_runs.py beside the user's 39 moments, and what kinds of shot were made. It only reads.

    python tools/brain/clear_end_runs.py ON.pkl ... [--off OFF.pkl ...] [--mix BASE.pkl ...]

ON, OFF: pickles that hold `hands` (clear_runs.py since 2026-12-29). A STEP COUNTS when the next shot made after it turns back from it (no backward shot, no crossing): its walk key's last end -> the other
one's last press before the attack key (change), -> the attack key (whole). `foretold` = handed over for the step's end. The mix: every cast by what our body did, one rule for both sides (clear_gaps_lib.py's): hold |
ground | place, move, back (a jump-shot that comes down under 32 px from where its key was, on toward its side, behind) | fall. --mix: runs without `hands` do for the mix alone.
THE ANSWER: from the look on which a foretold shot was handed over, and from the one on which it had come on offer (`since`; runs of after 2026-12-29 06:00), to its first key. NEAR TWINS: foretold shots of a hunt
with another one within TWIN_S on both times. TURNS: a walk key's press to the other side than the last one's; the quick ones come within QUICK_S of the last turn, by what the two are: a step's own (away, and
back for its shot), into a step (a turn, then its walk away), out of one (its shot's turn, then another), neither."""
import argparse
import bisect
import ctypes
import json
import pickle
from collections import Counter
from pathlib import Path

import numpy as np

TWIN_S, QUICK_S = 0.008, 0.6
P, KEY = (10, 25, 50, 75, 90), {-1: "left", 1: "right"}


def presses(keys) -> dict:
    out, on = {}, {}
    for t, r, down in keys:
        if down:
            on.setdefault(r, t)
        elif r in on:
            out.setdefault(r, []).append((on.pop(r), t))
    for r, t in on.items():
        out.setdefault(r, []).append((t, 1e9))
    return out


def ends(d) -> list:
    """[{"change", "whole", "foretold"}] of one run."""
    K, steps, out = presses(d["keys"]), d["hands"]["steps"], []
    made = [p for p in d["hands"]["plays"] if p["made"] and p["cast"] is not None]
    for i, s in enumerate(steps):
        p = next((p for p in made if p["cast"] > s["t"]), None)
        if p is None or s["do"] != "step" or i + 1 < len(steps) and p["t"] > steps[i + 1]["t"] or p["what"] == "back_shot" or p["side"] == s["side"]:
            continue
        up = [b for a, b in K.get(KEY[s["side"]], []) if b > s["t"] - 0.05 and a < p["cast"] and b <= p["cast"] + 0.05]
        to = [a for a, _ in K.get(KEY[p["side"]], []) if s["t"] < a <= p["cast"] + 0.01]
        if up and to:
            out.append({"change": to[-1] - up[-1], "whole": p["cast"] - up[-1], "foretold": p["anchor"] == "step_end", "answer": min(up[-1], to[-1]) - p["t"], "offer": None if p.get("since") is None else min(up[-1], to[-1]) - p["since"],
                        "step": s["t"], "side": s["side"], "back": to[-1]})
    return out


def twins(v: list) -> float:
    a = np.array([[x["change"], x["whole"]] for x in v])
    return float(((np.abs(a[:, None] - a[None]).max(2) + np.eye(len(a))).min(1) <= TWIN_S).mean()) if len(a) > 1 else 0.0


def turns(d, E: list) -> Counter:
    """The quick turns of one run by what they are, and all of them."""
    W = sorted((a, side) for side, r in KEY.items() for a, _ in presses(d["keys"]).get(r, []))
    T, n = [(t, side) for (_, was), (t, side) in zip(W, W[1:]) if side != was], Counter()
    S = [s for s in d["hands"]["steps"]]
    away = lambda t, side: next((s for s in S if s["side"] == side and -0.05 <= t - s["t"] <= 0.45), None)      # noqa: E731    (a step's own key: down soon after its choice)
    back = {round(x["back"], 4): x for x in E}
    n["all"] = len(T)
    for (a, sa), (b, sb) in zip(T, T[1:]):
        if b - a >= QUICK_S:
            continue
        x = back.get(round(b, 4))
        n["quick"] += 1
        if away(a, sa) is not None and (x is not None and x["side"] == sa or away(b, sb) is None):
            n["a step's own two, " + ("foretold" if x is not None and x["foretold"] else "not foretold" if x is not None else "another key back")] += 1
        elif away(b, sb) is not None:
            n["into a step"] += 1
        elif round(a, 4) in back:
            n["out of a step"] += 1
        else:
            n["neither"] += 1
    return n


def mix(d) -> Counter:
    J, T, looks, n = [a for a, _ in presses(d["keys"]).get("jump", [])], [q[0] for q in d["looks"]], d["looks"], Counter()
    for e in d["events"]:
        if e[0] != "cast":
            continue
        t, held, side = e[1], e[3], e[4]
        i, i2 = (min(len(T) - 1, bisect.bisect_left(T, x)) for x in (t, t + 0.12))
        k = bisect.bisect_right(J, t + 0.03) - 1
        j = J[k] if k >= 0 and t - J[k] < 0.5 else None
        if held:
            n["hold"] += 1
        elif looks[i][3] != "a" and looks[i2][3] != "a":
            n["ground"] += 1
        elif j is None:
            n["fall"] += 1
        else:
            e2 = i2
            while e2 < len(T) - 1 and looks[e2][3] == "a" and T[e2] < t + 1.2:
                e2 += 1
            dx = (looks[e2][1] - looks[min(len(T) - 1, bisect.bisect_left(T, min(j, t)))][1]) * side
            n["move" if dx >= 32 else "back" if dx <= -32 else "place"] += 1
    return n


def main():
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("on", nargs="+")
    a.add_argument("--off", nargs="*", default=[])
    a.add_argument("--mix", nargs="*", default=[])
    a = a.parse_args()
    load = lambda v: [pickle.load(open(f, "rb")) for f in v]                                    # noqa: E731
    user = json.loads((Path(__file__).resolve().parents[2] / "styles" / "user.brain.json").read_text(encoding="utf-8"))["combat"]["changes"]["step"]
    on, off, base = load(a.on), load(a.off), load(a.mix)
    for name, D in (("on", on), ("off", off)):
        if not D:
            continue
        E, st = [ends(d) for d in D], sum((Counter({k: v for k, v in d["hands"]["stats"].items() if "step" in k or "jump over" in k or "again" in k}) for d in D), Counter())
        flat = [x for e in E for x in e]
        print(f"{name}: {len(D)} runs, " + ", ".join(f"{k} {v}" for k, v in st.most_common()))
        print(f"  steps with a shot turning back {len(flat)}, foretold {sum(x['foretold'] for x in flat)}")
        for i, k in enumerate(("change", "whole")):
            u = np.array([m[i] for m in user])
            for what, v in (("all", [x[k] for x in flat]), ("foretold", [x[k] for x in flat if x["foretold"]]), ("not foretold", [x[k] for x in flat if not x["foretold"]])):
                if not v or what == "not foretold" and name == "off":
                    continue
                q = np.percentile(v, P)
                lo = np.percentile(np.percentile(np.random.default_rng(1).choice(u, (4000, len(u))), P, axis=1), 2.5, axis=1)
                print(f"  {k:7s}{what:13s} n {len(v):4d}  p10 25 50 75 90 {' '.join(f'{x:7.3f}' for x in q)}   less the user's {' '.join(f'{x:+.3f}' for x in q - np.percentile(u, P))}; lower than their spread at {[p for p, x, y in zip(P, q, lo) if x < y] or 'none'}")
    for name, D in (("on", on), ("off", off)):
        E = [ends(d) for d in D]
        fore = [[x for x in e if x["foretold"]] for e in E]
        if any(fore):
            for k, what in (("answer", "handed over -> its first key"), ("offer", "came on offer -> its first key")):
                v = np.array([x[k] for e in fore for x in e if x[k] is not None])
                if len(v):
                    print(f"{name}, {what}: n {len(v)}, the lowest {np.sort(v)[:5].round(3)}, p1 5 10 50 {np.percentile(v, (1, 5, 10, 50)).round(3)}; under 0.08 s {int((v < 0.08).sum())}")
            print(f"{name}, near twins among a hunt's foretold ends: {[f'{twins(e):.0%} of {len(e)}' for e in fore]}; inside the user's 39 {twins([{'change': m[0], 'whole': m[1]} for m in user]):.0%}")
        if D:
            n, mins = sum((turns(d, e) for d, e in zip(D, E)), Counter()), sum(d["looks"][-1][0] for d in D) / 60
            print(f"{name}, turns a minute: " + ", ".join(f"{k} {v / mins:.2f}" for k, v in n.most_common()))
    for name, D in (("on", on), ("off", off + base)):
        if D:
            n = sum((mix(d) for d in D), Counter())
            print(f"the shots, {name}: {len(D)} runs, {sum(n.values())} casts: " + ", ".join(f"{k} {100 * v / sum(n.values()):.1f} %" for k, v in n.most_common()))


if __name__ == "__main__":
    main()
