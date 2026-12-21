"""PLAN-utility 2b-2, the offline pass, item `gapfall`: THE TRACE OF A WAIT IN THE DEAD ZONE (tests/arena.py `dead`: the
body free, no walk key asked down, no shot on offer, a mob at the floor's height within 90 px) - the arena's run of a
character and seed, every tick of each stretch longer than `--min` s, with what the brain saw and offered.

    python tools/brain/b2_gapfall_dead.py [--who "the final state"] [--seed 17] [--seconds 600] [--min 0.4]
                                          [--no-gap] [--out FILE]
    python tools/brain/b2_gapfall_dead.py --scan 21 22 ... [--who ...] [--procs 5] [--out FILE]    # how often, on / off

A row a tick: the time; our x and the floor's ends; the mobs at the floor's height within 150 px (id, x - ours, HP
casts left); the options offered (and the chosen one); the steps' and the crossing's own; the Plays of the last 3 s
that carried a gap span (Combat's `_gap`). `--no-gap`: the run with `_gap` off (the branch before the item).
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
import neuro.nav.sim as simmod  # noqa: E402
from arena import Arena, DEAD_PX, final_profile  # noqa: E402

from neuro.brain.utility.combat import Combat  # noqa: E402

GAP = Combat._gap                       # the item's change, as built

WHO = {"JenkinsJob2": lambda **kw: Arena("recorded/JenkinsJob2-2026-12-10", power=48, **kw),
       "the reference": lambda **kw: Arena("recorded/Beeperz-2026-12-10", power=200, active=("Haste", "Claw Booster"), **kw),
       "the final state": lambda **kw: Arena(final_profile(), power=200, active=("Haste", "Claw Booster"), **kw)}


def scan_one(job):
    """One run (`--scan`): -> (seed, `_gap` on, the dead zone's stretches, the spans handed over, falls)."""
    who, seed, seconds, gap_on = job
    from neuro.brain.utility.combat import Combat
    Combat._gap = GAP if gap_on else (lambda self, s, side, f, g: None)       # (a worker runs several jobs)
    ar = WHO[who](seed=seed)
    n = [0]
    tick = ar.tick

    def counted():
        k = len(ar.plays)
        go = tick()
        n[0] += sum(1 for _, p in ar.plays[k:] if getattr(p, "gap", None) is not None)
        return go
    ar.tick = counted
    r = ar.run(seconds).report()
    return seed, gap_on, r["dead"]["stretches"], n[0], r["falls"]


def scan(who, seeds, seconds, procs, out) -> None:
    """`--scan`: the dead zone's stretches over many seeds, `_gap` on and off - how often a wait of 0.5 s or more
    comes with the item's change and without it."""
    from concurrent.futures import ProcessPoolExecutor
    jobs = [(who, s, seconds, on) for s in seeds for on in (False, True)]
    with ProcessPoolExecutor(procs) as ex:
        res = list(ex.map(scan_one, jobs))
    lines = [f"[{who}] seeds {seeds[0]}..{seeds[-1]}, {seconds:g} s each"]
    for on in (False, True):
        rs = [r for r in res if r[1] == on]
        long = sorted((max(r[2] or [0.0]), r[0]) for r in rs)[::-1]
        lines.append(f"  `_gap` {'on ' if on else 'off'}: runs {len(rs)}, stretches of 0.5 s or more "
                     f"{sum(1 for r in rs for x in r[2] if x >= 0.5)} (in {sum(1 for r in rs if any(x >= 0.5 for x in r[2]))} "
                     f"runs), the longest five {long[:5]}; spans handed over {sum(r[3] for r in rs)}; falls "
                     f"{sum(r[4] for r in rs)}")
    print("\n".join(lines))
    if out:
        Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--scan", type=int, nargs="+", help="seeds: the dead zone's stretches, `_gap` on and off")
    ap.add_argument("--procs", type=int, default=5)
    ap.add_argument("--who", default="the final state", choices=list(WHO))
    ap.add_argument("--seed", type=int, default=17)
    ap.add_argument("--seconds", type=float, default=600.0)
    ap.add_argument("--min", type=float, default=0.4)
    ap.add_argument("--no-gap", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.scan:
        return scan(a.who, a.scan, a.seconds, a.procs, a.out)
    if a.no_gap:
        from neuro.brain.utility.combat import Combat
        Combat._gap = lambda self, s, side, f, g: None
    ar = WHO[a.who](seed=a.seed)
    reg = ar.reg
    saved = (simmod.WALK_SPEED, simmod.JUMP_SPEED, simmod.GRAVITY, simmod.JUMP_VX)
    simmod.WALK_SPEED, simmod.JUMP_SPEED = float(reg["us.walk_speed"]), float(reg["us.jump_speed"])
    simmod.GRAVITY, simmod.JUMP_VX = float(reg["game.gravity"]), 1.0
    lines, cur, spans = [], [], []
    try:
        while ar.ticks / ar.fps < a.seconds:
            tk, n = ar.ticks / ar.fps, len(ar.plays)
            was = ar.dead[-1]
            if not ar.tick():
                break
            for _, p in ar.plays[n:]:
                if getattr(p, "gap", None) is not None:
                    spans.append((tk, p.side, p.gap))
            s, c = ar.brain.situation, ar.brain.combat
            if ar.dead[-1] > was:
                near = [(int(s.mob_id[j]), round(float(s.mob_x[j]) - s.x, 1)) for j in s.level
                        if abs(float(s.mob_x[j]) - s.x) < 150.0]
                ch = next((x["chosen"] for x in ar.brain.log.get("choices", ()) if x["goal"] == "combat"), None)
                cur.append(f"{tk:8.3f}  x {s.x:8.1f} floor {s.floor_lo:.0f}..{s.floor_hi:.0f} facing {s.facing:+d} | mobs "
                           f"{near} | offered {[o.name for o in c.opts]} | chosen {ch} | step {c.step} | approach "
                           f"{c.approach} | spans in the last 3 s {[x for x in spans if x[0] > tk - 3.0]}")
            elif cur:
                if was >= a.min:
                    lines += [f"== a stretch of {was:.2f} s"] + cur
                cur = []
    finally:
        simmod.WALK_SPEED, simmod.JUMP_SPEED, simmod.GRAVITY, simmod.JUMP_VX = saved
    lines.append(f"stretches: {[round(x, 2) for x in ar.dead if x]}; spans handed over {len(spans)}; DEAD_PX {DEAD_PX}")
    print("\n".join(lines))
    if a.out:
        Path(a.out).write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
