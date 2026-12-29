"""ROUND 3 OF THE CLEARING LOOP, its checks (docs/plans/movement/clear-loop.md): whole simulated hunts one after the other, and what a question "where to go" costs under each rule.

    python tools/brain/clear_one_list.py hunt SEEDS [--map M] [--profile P] [--seconds 996] [--rules off,left,one,thin] [--say]    the digest, how it ended, the brain's ms a tick, how often each rule's list was opened; --say: every line of where.py's
    python tools/brain/clear_one_list.py cost SEEDS [--map M] [--seconds 300]        `choose` under off / round 1 / one list / thin on the SAME looks, by turns, in a hunt that `--rules`' first plays; the tick = the look's own ms
                                                                                    with that rule's answer in the place of its own

Every rule is played with round 2 on (`foresee_end`), as the loop's arms are; `plain` = no switch at all. One process, idle priority; not while a live hunt is on (clear_runs.hunt_on)."""
import argparse
import ctypes
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.append(str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402

TWO = {"utility.foresee_end": True}
RULES = {"plain": {}, "off": TWO, "left": {**TWO, "utility.where_just_left": True}, "one": {**TWO, "utility.where_just_left": True, "utility.where_one_list": True},
         "thin": {**TWO, "utility.where_just_left": True, "utility.where_thin": True}}
STATE = ("goal", "goal_for", "goal_x", "margin_s", "margin_u", "held", "thin_held", "opened", "stay", "rows", "struck", "barren", "gave_up", "just_left", "one_list", "thin")


def run_of(a, rule, seed):
    from neuro.sim.run import Run
    from neuro.sim.settings import Settings
    options = {"buffs": True, "likeness": 1.0, **({"tune": RULES[rule]} if RULES[rule] else {})}
    return Run(Settings.from_dict({"map": a.map, "character": {"profile": a.profile}, "seed": seed, "seconds": a.seconds, "player": {"name": "brain", "options": options}}))


def roads(map_id, looks) -> list:
    """The grounds stood on one after the other (0.15 s or more), as clear_parts.py has them."""
    import clear_parts
    from neuro.sim import measures as M
    g = {n: q.id for n, q in M.grounds(map_id).items()}
    return [v[0] for v in clear_parts.visits([q[0] for q in looks], [g.get(q[4]) if q[3] == "s" else None for q in looks])]


def hunt(a, rule, seed):
    r = run_of(a, rule, seed).watch()
    t, by = time.process_time(), Counter()
    w = r.brain.combat.where
    choose = w.choose

    def counted(*q):
        was = w.goal
        p = choose(*q)
        if hasattr(w, "_landing") and q[0].place == "air" and w._landing(q[0], w.P.ground_of(q[0].floor)):
            by["as we land on our own floor"] += 1
            by["... and another place chosen"] += was is not None and w.goal != was
        by[(w.opened or {}).get("by", "just left") if w.opened else "two tiers"] += 1
        return p
    w.choose = counted
    r.run()
    m, ms = r.measures()["figures"], np.array(r.brain.ms)
    print(f"{a.map} seed {seed} {rule:5s} {r.digest()[:16]} {r.seconds:.0f} s, stop {r.stop}, died {r.died}, fell {r.fell}; EXP an hour {m['EXP an hour']:.0f}, touches a kill {m['touches a kill']:.3f}; the brain's ms a tick p50 {np.median(ms):.3f} "
          f"p90 {np.percentile(ms, 90):.2f} p99 {np.percentile(ms, 99):.2f} most {ms.max():.1f}; asked {dict(by)}; {time.process_time() - t:.0f} s of a core", flush=True)
    V = roads(a.map, r.eye.track.looks)
    back = [x == z for x, z in zip(V, V[2:])]
    longest = max((len(q) for q in "".join("x" if b else " " for b in back).split()), default=0)
    print(f"      floors: {len(V)} visits, straight back {100 * sum(back) / max(1, len(back)):.0f} %, the longest there and back {longest} times", flush=True)
    if a.say:
        print("\n".join(f"   {t:7.2f} {x}" for t, x in r.lines if x.startswith("where:")))


def cost(a, seed):
    """On each question every rule answers the same state, in turns; the hunt goes on with its own answer, given last."""
    first = a.rules[0]
    r = run_of(a, first, seed)
    w, names = r.brain.combat.where, [q for q in a.rules if q != "plain"]
    own, spent, extra, n = {k: w.__dict__[k] for k in ("just_left", "one_list", "thin")}, {q: [] for q in names}, [0.0], [0]
    left, ask, clock = w.st.get("left"), w.choose, time.perf_counter
    sets = {"off": (None, False, False), "left": (left, False, False), "one": (None, True, False), "thin": (left, False, True)}
    at = {}                                     # the tick -> {rule: what its questions cost}
    ticks = []

    def choose(*q):
        t0 = clock()
        kept, lines, rng = {k: w.__dict__[k] for k in STATE}, list(w.lines), w.hz.rng.getstate()
        n[0] += 1
        turn = names[n[0] % len(names):] + names[:n[0] % len(names)]
        for name in turn:
            w.just_left, w.one_list, w.thin = sets[name]
            t = clock()
            ask(*q)
            ms = 1000 * (clock() - t)
            spent[name].append(ms)
            at.setdefault(len(ticks), Counter())[name] += ms
            w.__dict__.update(kept)
            w.lines[:] = lines
            w.hz.rng.setstate(rng)
        w.__dict__.update(own)
        t = clock()
        extra[0] += 1000 * (t - t0)
        p = ask(*q)
        extra[0] += 1000 * (clock() - t)            # (its own answer is taken out of the tick too: each rule's is put in)
        return p
    w.choose = choose
    step = r.brain.step

    def tick(*q, **k):
        extra[0] = 0.0
        t = clock()
        out = step(*q, **k)
        ticks.append(1000 * (clock() - t) - extra[0])
        return out
    r.brain.step = tick
    r.run()
    base = np.array(ticks)
    print(f"{a.map} seed {seed}, the hunt played by `{first}`: {len(base)} ticks, {n[0]} questions; the tick without a question p50 {np.median(base):.3f} ms")
    for name in names:
        v, t = np.array(spent[name]), base.copy()
        for i, c in at.items():
            if i < len(t):
                t[i] += c[name]
        print(f"   {name:5s} choose p50 {np.median(v):.3f} p90 {np.percentile(v, 90):.3f} p99 {np.percentile(v, 99):.2f} ms | the tick p50 {np.median(t):.3f} p90 {np.percentile(t, 90):.3f} p99 {np.percentile(t, 99):.2f} mean {t.mean():.3f} ms", flush=True)


def main():
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=("hunt", "cost"))
    p.add_argument("seeds")
    p.add_argument("--map", type=int, default=10003111)
    p.add_argument("--profile", default="Beeperz")
    p.add_argument("--seconds", type=float, default=996.0)
    p.add_argument("--rules", default="off,left,one,thin", type=lambda s: s.split(","))
    p.add_argument("--say", action="store_true")
    p.add_argument("--fast", action="store_true", help="on the performance cores only (the first 16 of this PC's 20): idle priority alone may land on the slow ones")
    a = p.parse_args()
    if a.fast:
        ctypes.windll.kernel32.SetProcessAffinityMask(ctypes.c_void_p(-1), ctypes.c_size_t(0xFFFF))
    from clear_runs import hunt_on, seeds_of
    for seed in seeds_of(a.seeds):
        for rule in a.rules if a.what == "hunt" else (None,):
            while hunt_on():
                time.sleep(20)
            hunt(a, rule, seed) if a.what == "hunt" else cost(a, seed)


if __name__ == "__main__":
    main()
