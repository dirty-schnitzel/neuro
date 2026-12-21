"""2b-2 offline, item `approach`: more arena seeds for one character, two style files side by side (the stuck count, the
touches a kill, casts at nothing) - to tell a row's change from the runs' divergence.

    python tools/brain/b2_approach_seeds.py STYLE_A STYLE_B --who JenkinsJob2 --seeds 21 60 [--procs 5]
"""
import argparse
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "tools" / "brain"))
import arena_gate as g  # noqa: E402


def one(job):
    who, seed, style = job
    r = g.WHO[who](seed=seed, style=style).run(600.0).report()
    return dict(seed=seed, style=style, touches=r["touches"], kills=r["kills"], stuck=r["stuck"], casts=r["casts"],
                air=r["air"]["n"], early=r["jumps"]["early"], falls=r["falls"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("styles", nargs=2)
    ap.add_argument("--who", default="JenkinsJob2")
    ap.add_argument("--seeds", type=int, nargs=2, default=[21, 60])
    ap.add_argument("--procs", type=int, default=5)
    a = ap.parse_args()
    jobs = [(a.who, s, st) for st in a.styles for s in range(a.seeds[0], a.seeds[1] + 1)]
    with ProcessPoolExecutor(a.procs) as ex:
        rows = list(ex.map(one, jobs))
    for st in a.styles:
        v = [r for r in rows if r["style"] == st]
        t, k, c, air = (sum(r[x] for r in v) for x in ("touches", "kills", "casts", "air"))
        print(f"{a.who} style {st}: seeds {a.seeds[0]}-{a.seeds[1]}: touches {t}/{k} = {t / k:.3f}; casts a kill {c / k:.3f}; "
              f"at nothing {air}/{c} = {air / c:.4f}; stuck {sum(r['stuck'] for r in v)} (seeds "
              f"{[r['seed'] for r in v if r['stuck']]}); early {sum(r['early'] for r in v)}; falls {sum(r['falls'] for r in v)} (seeds {[r['seed'] for r in v if r['falls']]})")


if __name__ == "__main__":
    main()
