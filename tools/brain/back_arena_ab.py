"""PLAN-utility step 2a: does the re-fitted hands' style (the backward shot cut out of the jump-shots and turns) move
the arena's approach row by more than its own draws do? The arena test's numbers (`report()["approach"]`, 240 s,
JenkinsJob2's reference facts) on seeds 1..N, with the style as committed before step 2a (git HEAD's, or the commit
given) and with the working tree's.

    python tools/brain/back_arena_ab.py [--seeds 6] [--seconds 240] [--before REV]
"""
import argparse
import dataclasses
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
import arena as A  # noqa: E402

from neuro.config import Config  # noqa: E402


def with_style(name: str):
    def make():
        c = Config()
        c.motor = dataclasses.replace(c.motor, style=name)
        return c
    return make


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seeds", type=int, default=6)
    ap.add_argument("--seconds", type=float, default=240.0)
    ap.add_argument("--before", default="HEAD")
    a = ap.parse_args()
    cur = Config().motor.style or Config().utility.hands
    old = subprocess.run(["git", "show", f"{a.before}:styles/{cur}.json"], cwd=ROOT, capture_output=True, text=True,
                         encoding="utf-8", check=True).stdout
    tmp = ROOT / "styles" / "_back_arena_ab_before.json"
    tmp.write_text(old, encoding="utf-8")
    out = {}
    try:
        for which, name in (("before", tmp.stem), ("after", cur)):
            A.Config = with_style(name)
            for seed in range(1, a.seeds + 1):
                r = A.Arena("recorded/JenkinsJob2-2026-12-10", power=48, seed=seed).run(a.seconds).report()["approach"]
                p = r["presses"]
                ok = r["to_wait"] == r["sides"] == r["drawn_again"] == 0 and p["n"] >= 10 and p["under_0.2"] <= 0.1 * p["n"]
                out.setdefault(which, []).append({"seed": seed, "n": p["n"], "under_0.2": p["under_0.2"],
                                                  "median": p.get("median"), "to_wait": r["to_wait"], "sides": r["sides"],
                                                  "drawn_again": r["drawn_again"], "test_passes": ok,
                                                  "short_why": p.get("short_why"), "short": p.get("short")})
                print(which, out[which][-1], flush=True)
    finally:
        A.Config = Config
        tmp.unlink(missing_ok=True)
    dst = Path(r"F:\dev\maple-corpus\work\utility-plan\step2a\arena_ab.json")
    dst.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("->", dst)


if __name__ == "__main__":
    main()
