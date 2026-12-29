"""PLAN-simulator STEP 5: THE DAMAGE OF A PUNCH, calculated against the numbers on the footage. The 27 punches of 20261213_101643_2#0 (JenkinsJob2, level 14; tools/brain/close_casts.py found
them: a cast with no MP step and one number), their numbers read by eye off simulator-plan/s5/punches.png (the sheet's order).

    python tools/sim/s5_punch.py

meowdb's rule for a ranged weapon used close (docs/meowdb.md 7 and its appendix): W 1.0, the stat part / 300, Attack Power / 150; its weapon attack is what is worn WITHOUT the stars."""
import random
import sys
from collections import Counter
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2])]
from neuro.sim.sheet import Sheet  # noqa: E402

KINDS = {"Snail": 2, "Red Snail": 5, "Stump": 6, "Dark Stump": 11}
SEEN = {"Snail": [11, 11, 10, 11, 11, 10, 9], "Red Snail": [11, 10, 9, 10, 10, 10, 11, 10, 10], "Stump": [8, 7, 7, 8, 8, 8], "Dark Stump": [7, 7, 6]}
CRITICAL = {"Stump": [9], "Dark Stump": ["10 or more: its second digit is cut off"]}


def main():
    s, r = Sheet("recorded/JenkinsJob2-2026-12-12", {"stars": ["Subi Throwing Stars"]}), random.Random(1)
    print("LUK", s.stats.luk, "STR + DEX", s.stats.str + s.stats.dex, "the claw's attack", s.stars[0].attack - 15, "with the stars", s.stars[0].attack)
    total = [0.0, 0.0, 0]
    for name, k in KINDS.items():
        v = [s.punch(k, r) for _ in range(40000)]
        n = sorted(x for x, c in v if not c)
        c = Counter(n)
        mean, seen = sum(n) / len(n), SEEN[name]
        total = [total[0] + sum(seen), total[1] + mean * len(seen), total[2] + len(seen)]
        print(f"{name:11s} calculated {mean:.2f} [{n[0]}-{n[-1]}; 95 % {n[len(n) // 40]}-{n[-len(n) // 40]}], seen {sum(seen) / len(seen):.2f} {Counter(seen)} n {len(seen)}; outside {sum(x not in c for x in seen)}")
    print(f"all {total[2]}: the numbers' sum seen {total[0]:.0f}, calculated {total[1]:.1f} ({100 * (total[0] / total[1] - 1):+.1f} %); criticals {CRITICAL}")


if __name__ == "__main__":
    main()
