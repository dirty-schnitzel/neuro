"""PART B: WHY the bot's gap after the body's free moment is as long as it is, from its own decision rows (stall_dump.py's `ch`, `acts`, `opts`), a cast cycle at a time (stall_cycles.py's groups).
free   the later of the swing's end and the landing (from the picture; the picture's clock). A look's rows are of the picture `t`; the brain acts about L + 0.03 s later.
ANCHOR of the shot: `free` = handed over before the body was free, timed by the player's gap; `reaction` = after it: now + a reaction (style: 0.15 s +- 0.03 + a tail of 0.06) and the chord
WHY a shot came by reaction, the first that fits, over the looks from free - 0.30 s to the shot's own look:
  turn       a shot that turns had been chosen inside the swing: it waits for the swing's end (combat.py `take`, d["turn"])
  no offer   no shot on offer at any look of [free - 0.25, free - 0.05]: it came on offer only later (`came` s after free)
  other      another thing had been chosen there: linger / approach / step / go
  late       a shot was on offer there, none was chosen

    python tools/brain/stall_why.py          -> stalls/why.json
"""
import json
import sys
from collections import Counter, defaultdict

import numpy as np

import stall_lib as Z
from stall_cycles import gaps
from stall_moments import pc

SHOTS = ("jump_shot", "ground_shot", "back_shot", "held_shot", "keep")
isshot = lambda n: "shot" in n or n == "hold"                                   # noqa: E731


def why(z):
    R, T = z.R, z.T
    act = [(r["t"], i, a) for i, r in enumerate(R) for a in r["acts"] or [] if a["act"] in SHOTS]
    at = np.array([a[0] for a in act])
    out = []
    for q in gaps(z):
        t1 = q["t"] + q["cyc"]
        free = q["t"] + max(q["sw"], q["land"] or 0)
        k = np.searchsorted(at, t1 - 0.02) - 1
        if k < 0 or at[k] < q["t"] - 0.1:
            continue
        ta, ia, a = act[k]
        w = range(z.at(free - 0.30), ia + 1)
        chosen = [(R[i]["t"], c[1]) for i in w for c in R[i]["ch"] if c[0] == "combat"]
        pre = [i for i in w if free - 0.25 <= T[i] <= free - 0.05]
        off = [i for i in w if any(isshot(o[0]) for o in R[i]["opts"])]
        turn = any(o[7] for o in R[ia]["opts"] if o[0] == (chosen[-1][1] if chosen else ""))
        e = dict(q, free=free, act=ta, anchor=a.get("anchor") or ("keep" if a["act"] == "keep" else "reaction"), what=a["act"], turn=bool(turn), key=t1 - ta, came=(T[off[0]] - free) if off else None)
        if e["anchor"] == "reaction":
            cp = [c for c in chosen if c[0] < ta - 0.01]
            if any(isshot(c[1]) for c in cp) and turn:
                e["why"] = "turn"
            elif not any(i in off for i in pre):
                e["why"] = "no offer"
            elif cp:
                e["why"] = "other: " + cp[-1][1].split()[0]
            else:
                e["why"] = "late"
        else:
            e["why"] = e["anchor"]
        out.append(e)
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    W = {s: why(Z.load(s)) for s in Z.BOTS}
    al = sum(W.values(), [])
    m = sum(Z.load(s).min for s in Z.BOTS)
    print("ALL HUNTS; look -> the key shown, by anchor `reaction`:", pc([e["key"] for e in al if e["anchor"] == "reaction"]), "  the shot's own share at reaction:", round(np.mean([e["anchor"] == "reaction" for e in al]), 3))
    for g in ("run", "move", "hit", "floor", "rope", "empty"):
        v = [e for e in al if e["k"] == g]
        print(f"\n{g}: {len(v)} cycles, {len(v) / m:.1f} a minute; from the free moment to the cast's key: s a minute {sum(e['t'] + e['cyc'] - e['free'] for e in v) / m:.2f}")
        c = defaultdict(list)
        for e in v:
            c[e["why"]].append(e)
        for k, x in sorted(c.items(), key=lambda kv: -len(kv[1])):
            f = [e["t"] + e["cyc"] - e["free"] for e in x]
            cm = [e["came"] for e in x if e["came"] is not None]
            print(f"   {k:18s} {len(x):5d} = {100 * len(x) / len(v):4.0f} %  free -> key {pc(f)} mean {np.mean(f):.2f} | {sum(f) / m:5.2f} s a minute | offer after free {pc(cm)} | look -> key {pc([e['key'] for e in x])} | turning {np.mean([e['turn'] for e in x]):.2f}")
    print("\nrun, by hunt: share by reaction / turn / no offer:", {s: [round(np.mean([e["why"] == k or (k == "r" and e["anchor"] == "reaction") for e in W[s] if e["k"] == "run"]), 3) for k in ("r", "turn", "no offer")] for s in W})
    # the user's gaps in a run for a turn / no turn
    for s in Z.BOTS + Z.USERS:
        q = [q for q in gaps(Z.load(s)) if q["k"] == "run"]
        f = lambda v: pc([x["cyc"] - max(x["sw"], x["land"] or 0) for x in v]) + f" n {len(v)}"      # noqa: E731
        print(f"  {s} run: the next cast to the same side {f([x for x in q if x['side']])}   to the other side {f([x for x in q if not x['side']])}")
    json.dump(W, open(Z.OUT / "why.json", "w"), default=lambda o: o.item() if hasattr(o, "item") else str(o))


if __name__ == "__main__":
    main()
