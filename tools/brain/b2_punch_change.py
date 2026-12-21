"""PLAN-utility 2b-2 offline, item 10 (`punch`): WHAT WOULD CHANGE FOR THE BRAIN if the punch zone found by
b2_punch_rules.py replaced today's fact - a rough count, nothing built. Reads only.

    python tools/brain/b2_punch_change.py

TODAY (combat.py `_punches`): a ground shot to side s is not offered while a seen live mob at the floor's height has
  its centre from game.punch_back_px 11 behind to game.punch_px 87 in front, the style's 15 px added at both ends:
  centre in [-26, +102].
THE NEW RULE (F of b2_punch_rules.py, the same 15 px margin at both ends): the mob's centre not more than 10 (+15) px
  behind our x AND its body's near edge within 64 (+15) px in front: centre >= -25 and near <= 79.
1. THE BOT'S RUNS (damage_d4, damage_d6, utility_step2b1; ticks.jsonl): every tick we stand with a live mob in front
   on side s within 330 px and 110 px of height (a shot to s could be wanted), the mobs at the floor's height taken as
   |dy| <= 20: ticks where only today's zone blocks s (the new rule would OFFER a ground shot), where only the new rule
   blocks (it would REFUSE one offered today); in seconds and in spells (runs of ticks). damage_d6 logs Combat's
   options on every tick: there, the ticks a "ground shot s" WAS offered and the new rule blocks it.
2. THE USER'S casts from the ground (user_casts.json): which today's zone and the new rule would have refused.
3. A JUMP-SHOT at a mob over us: 2b-1's casts.json (20261213_101643_2#0), every jump-shot whose target's body overlaps
   ours or whose centre is within -11..+87 px - punch / hit / over.
"""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import close_lib as L  # noqa: E402
from close_bot import Ticks  # noqa: E402
from b2_punch_user import OUT  # noqa: E402

RUNS = Path(r"C:\Users\Yoav\dev\neuro\runs\v2")
LIVE = ("live", "hit", "tentative")
FLOOR_DY = 20.0
TODAY = (-26.0, 102.0)
NEW = (-25.0, 79.0)


def blocks(ms, rule):
    if rule == "today":
        return any(TODAY[0] <= m["cx"] <= TODAY[1] for m in ms)
    return any(m["cx"] >= NEW[0] and m["near"] <= NEW[1] for m in ms)


def spells(ts, gap=0.1):
    n, last = 0, None
    for t in ts:
        if last is None or t - last > gap:
            n += 1
        last = t
    return n


def runs_part(reg):
    for name in ("damage_d4", "damage_d6", "utility_step2b1"):
        d = RUNS / name
        tk = Ticks(d)
        offered = {}
        if name == "damage_d6":
            with open(d / "ticks.jsonl", encoding="utf-8") as f:
                for line in f:
                    r = json.loads(line)
                    u = (r.get("timings") or {}).get("u") or {}
                    names = {o["name"] for o in u.get("options") or []}
                    offered[round(r["obs"]["t"], 4)] = names
        only_today, only_new, both, cand = [], [], 0, 0
        off_new_blocks, off_n = [], 0
        for i in range(tk.n):
            if tk.place[i] != "stand" or np.isnan(tk.me[i, 0]):
                continue
            x, y = tk.me[i]
            for s in (1, -1):
                ms, want = [], False
                for m in tk.mobs[i]:
                    if m[4] not in LIVE:
                        continue
                    b = L.body(reg, m[1])
                    cx = (m[2] - x) * s
                    lo, hi = sorted(((m[2] + b[0] - x) * s, (m[2] + b[2] - x) * s))
                    dy = m[3] - y
                    if 0 < cx <= 330 and abs(dy) <= 110:
                        want = True
                    if abs(dy) <= FLOOR_DY:
                        ms.append({"cx": cx, "near": lo, "far": hi})
                if not want:
                    continue
                cand += 1
                a, b_ = blocks(ms, "today"), blocks(ms, "new")
                t = float(tk.T[i])
                if a and not b_:
                    only_today.append(t)
                elif b_ and not a:
                    only_new.append(t)
                elif a and b_:
                    both += 1
                nm = offered.get(round(t, 4))
                if nm is not None:
                    side = "left" if s < 0 else "right"
                    if f"ground shot {side}" in nm:
                        off_n += 1
                        if b_:
                            off_new_blocks.append(t)
        print(f"{name}: {cand} tick-sides with a mob in front to shoot; blocked by both {both}; "
              f"only today's zone (the new rule would offer) {len(only_today)} ticks = {len(only_today) / 30:.1f} s in "
              f"{spells(only_today)} spells; only the new rule (it would refuse) {len(only_new)} ticks = "
              f"{len(only_new) / 30:.1f} s in {spells(only_new)} spells")
        if offered:
            print(f"   options logged: a ground shot offered on {off_n} tick-sides; the new rule would block "
                  f"{len(off_new_blocks)} of them ({spells(off_new_blocks)} spells: "
                  f"{[round(t, 1) for t in off_new_blocks[:12]]})")


def user_part():
    rows = json.loads((OUT / "user_casts.json").read_text(encoding="utf-8"))
    c = Counter()
    for r in rows:
        if r["outcome"] not in ("punch", "throw"):
            continue
        ms = [m for m in r["key"] if abs(m["dy"]) <= FLOOR_DY]
        c[(r["outcome"], "today refuses" if blocks(ms, "today") else "today offers",
           "new refuses" if blocks(ms, "new") else "new offers")] += 1
    print("\nthe user's casts from the ground (U13 + JJ2, the outcome known):")
    for k, v in sorted(c.items()):
        print(f"   {k}: {v}")


def jump_part():
    c = json.loads((L.OUT / "casts.json").read_text(encoding="utf-8"))["casts"]
    tab = Counter()
    rows = []
    for r in c:
        if not r["kind"].startswith("jump ") or r["kind"] == "jump no take-off":
            continue
        g = r.get("target")
        if g is None:
            continue
        if g["overlap"] > 0 or -11 <= g["cx"] <= 87:
            band = "overlapping us" if g["overlap"] > 0 else "centre -11..+87, not overlapping"
            tab[(band, r["outcome"])] += 1
            if r["outcome"] in ("punch", "nothing-np"):
                rows.append((r["t"], r["kind"], r["outcome"], g["kind"], g["cx"], g["overlap"], r["tj"],
                             r.get("height")))
    print("\njump-shots (in place / moving / backward) at a target in today's zone, U13 (2b-1's outcomes, geometry "
          "at the release):")
    for k, v in sorted(tab.items()):
        print(f"   {k}: {v}")
    for z in rows:
        print("   no MP:", z)


def main():
    L.patch()
    reg = L.registry()
    runs_part(reg)
    user_part()
    jump_part()


if __name__ == "__main__":
    main()
