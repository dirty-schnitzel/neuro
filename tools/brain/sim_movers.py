"""TWO MOVERS COMPARED (PLAN-movement MV-3, the amendment, section 8, "new against old on Line 1"): the brain of a checkout in its own tests/arena_floors.py,
measured by ONE program on what our body really did - not on what either mover says of itself. No game, no GPU, nothing pressed.

    python tools/brain/sim_movers.py run NAME --root CHECKOUT [--seeds 1-24] [--seconds 900] [--procs 4] [--who Beeperz] [--map "Line 1"] [--marks [--others 15]]
    python tools/brain/sim_movers.py table NEW OLD            the gate's rows side by side
-> F:/dev/maple-corpus/work/movement-plan/mv3/<NAME>.jsonl

  rope tries     flights from the ground, begun by the jump key, with up held in them; missed = no rope caught
  drops          down + jump that took us through the floor; from a stand = standing still for 0.1 s or more of the 0.5 s before
  links twice    the links the run's own log counts as failed two times or more, the most failures of one link
  side changes   after a last kill (sim_exam.last_kills' cases): the walk key goes to the other side within 1 s of its star's arrival, steady 0.1 s on both
"""
import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\mv3")
MAPS = {"Henesys Hunting Ground II": 10001011, "Line 1": 10003061, "Ant Tunnel IV": 10005063}
WHO = {"Neuralz": ("Neuralz", {}), "Beeperz": ("recorded/Beeperz-2026-12-22", {"active": ("Haste", "Claw Booster")})}


def sides(s, EX) -> list:
    """Per last kill: did the walk change its side within 1 s of the star's arrival (the review's own measure)."""
    got, atk, kt, N = [], np.asarray(s.atk, float), np.sort(np.asarray(s.kt)), len(s.t)
    at = lambda t: int(min(N - 1, max(0, np.searchsorted(s.t, t, "right") - 1)))         # noqa: E731
    for k, a in enumerate(kt):
        i, c = at(a), atk[(atk > a - 1.6) & (atk <= a - 0.25)]
        j = at(c[-1] + EX.ARRIVE) if len(c) else i
        if max(i, j) + 140 >= N or s.place[i] == "r":
            continue
        if not s.inreach[i + 6:i + 16].any() or (not (k + 1 < len(kt) and kt[k + 1] < a + 1.8) and not s.inreach[i + 24:i + 34].any() and s.inreach[i + 6]):
            w = s.dirk[j:j + 21]
            runs = [int(w[q]) for q in range(len(w) - 1) if w[q] and w[q] == w[q + 1]]
            got.append(1 in runs and -1 in runs)
    return got


def one(a, seed: int) -> dict:
    import sim_exam as EX
    from arena_floors import Floors
    from neuro.nav.body import AIR, ROPE, STAND

    class World(Floors):
        def __init__(self, *q, **k):
            self.fly, self.tries, self.falls, self.slow = None, [], [], []
            super().__init__(*q, **k)

        def _move(self, t):
            b = self.body
            was = b.mode, b.node, b.x
            super()._move(t)
            if was[0] == STAND:
                self.slow.append((t, abs(b.x - was[2]) < 0.05 if b.mode == STAND else False))
                del self.slow[:-140]
            if was[0] == STAND and b.mode == AIR:
                still = sum(v for q, v in self.slow if t - 0.5 <= q) * 0.005
                self.fly = {"why": b.why, "t": round(t, 3), "stood": still >= 0.1, "up": False}
            if self.fly is not None:
                self.fly["up"] |= "up" in b.held
                if b.mode != AIR:
                    f, self.fly = self.fly, None
                    if f["why"] == "drop":
                        self.falls.append(f["stood"])
                    if f["why"] == "jump" and f["up"]:
                        self.tries.append(b.mode == ROPE)

        def _mobs_step(self, t, dt):
            super()._mobs_step(t, dt)
            if a.others and t >= self.next_other:                   # ANOTHER HUNTER off the marks (tools/brain/rest_sim.py's): a full map alone gives no births
                self.next_other = t + self.rng.uniform(0.5, 1.5) * 60.0 / a.others
                home, (x0, y0, x1, y1) = self.brain.combat.where.home, self.picture()[0]
                far = [m for m in self.mobs if m["state"] == "live" and not home(m["node"]) and not (x0 <= m["x"] < x1 and y0 <= m["y"] < y1)]
                if far:
                    m = self.rng.choice(far)
                    m["state"], m["died"], self.deaths_since = "dying", t, self.deaths_since + 1
                    self._later(t + 0.6, lambda: self.mobs.remove(m))

    World.next_other = 0.0
    char, kw = WHO[a.who]
    if a.marks:                                 # platform mode: the user's own two on Ant Tunnel IV (Q3), else the two with the most points
        from arena_floors import two_marks
        kw = {**kw, "marks": frozenset({194, 231}) if a.map == "Ant Tunnel IV" else two_marks(MAPS[a.map])}
    f = World(char, map_id=MAPS[a.map], seed=seed, **kw)
    f.film = []
    f.run(a.seconds)
    r, box, mea = f.floors(), {}, EX.measures
    EX.measures = lambda s, P, failed, drop_rest=False: (box.update(s=s), mea(s, P, failed, drop_rest))[1]
    ten = EX.simulated(f)
    links = dict(f.brain.combat.links)
    down = f.let_go()
    return {"seed": seed, "map": a.map, "who": a.who, "seconds": round(f.seconds, 1), "tries": len(f.tries), "missed": sum(not x for x in f.tries), "drops": len(f.falls), "stood": sum(f.falls),
            "links": links, "sides": [int(x) for x in sides(box["s"], EX)], "stuck": r["stuck"], "stop": r["stop"] or r["late_stop"], "died": r["died"], "down": down, "ms": r["ms"],
            "ten": {k: ten[k] for k in EX.KEYS}, "moves": getattr(f.brain.combat, "moves", None) and [{k: v for k, v in m.items() if k not in ("track", "foretold")} for m in f.brain.combat.moves]}


def fisher(a: int, n: int, b: int, m: int) -> float:
    """One-sided p that a of n is under b of m by chance."""
    lg = lambda x: math.lgamma(x + 1)          # noqa: E731
    c = lambda p, q: lg(p) - lg(q) - lg(p - q)  # noqa: E731
    k = a + b
    return sum(math.exp(c(n, i) + c(m, k - i) - c(n + m, k)) for i in range(max(0, k - m), a + 1) if i <= n and k - i <= m)


def table(names: list) -> None:
    rows = {n: [json.loads(x) for x in open(OUT / f"{n}.jsonl", encoding="utf-8")] for n in names}

    def line(title, f):
        print(f"   {title:52s} " + " | ".join(f"{f(rows[n]):>26s}" for n in names))
    tot = lambda v, k: sum(x[k] for x in v)     # noqa: E731
    print(f"{'':55s} " + " | ".join(f"{n:>26s}" for n in names))
    line("runs, minutes", lambda v: f"{len(v)}, {tot(v, 'seconds') / 60:.0f}")
    line("ropes missed, of tries from the air", lambda v: f"{tot(v, 'missed')} of {tot(v, 'tries')} = {100 * tot(v, 'missed') / max(1, tot(v, 'tries')):.1f} %")
    line("links that failed twice, a run", lambda v: f"{np.mean([sum(n >= 2 for n in x['links'].values()) for x in v]):.2f}")
    line("the most failures of one link", lambda v: f"{max(max(x['links'].values(), default=0) for x in v)}")
    line("the walk changes side within 1 s of a last kill", lambda v: f"{sum(sum(x['sides']) for x in v)} of {sum(len(x['sides']) for x in v)} = {100 * np.mean(sum((x['sides'] for x in v), [])):.1f} %")
    line("drops begun from a stand", lambda v: f"{tot(v, 'stood')} of {tot(v, 'drops')} = {100 * tot(v, 'stood') / max(1, tot(v, 'drops')):.1f} %")
    line("stuck; died; stops; a key down at the end", lambda v: f"{tot(v, 'stuck')}; {sum(x['died'] is not None for x in v)}; {sum(bool(x['stop']) for x in v)}; {sum(bool(x['down']) for x in v)}")
    for k in rows[names[0]][0]["ten"]:
        line(k, lambda v, k=k: "{1:.2f} [{0:.2f}-{2:.2f}]".format(*np.percentile([x["ten"][k] for x in v if x["ten"][k] is not None], (5, 50, 95))))
    line("the brain's ms a look, p50 / p90 / p99", lambda v: " / ".join(f"{np.median([x['ms'][i] for x in v]):.2f}" for i in range(3)))
    if len(names) == 2:
        a, b = (rows[n] for n in names)
        print(f"   fewer ropes missed by chance: p {fisher(tot(a, 'missed'), tot(a, 'tries'), tot(b, 'missed'), tot(b, 'tries')):.2g}; fewer side changes: p "
              f"{fisher(sum(sum(x['sides']) for x in a), sum(len(x['sides']) for x in a), sum(sum(x['sides']) for x in b), sum(len(x['sides']) for x in b)):.2g}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["run", "table"])
    ap.add_argument("names", nargs="+")
    ap.add_argument("--root", type=Path, default=HERE.parents[1])
    ap.add_argument("--seeds", default="1-24")
    ap.add_argument("--seconds", type=float, default=900.0)
    ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--who", default="Beeperz", choices=WHO)
    ap.add_argument("--map", default="Line 1", choices=MAPS)
    ap.add_argument("--marks", action="store_true")
    ap.add_argument("--others", type=float, default=0.0, help="with --marks: another hunter's kills a minute off the marks")
    ap.add_argument("--worker", type=int, nargs=2, default=None, help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    if a.what == "table":
        table(a.names)
        return 0
    out = OUT / f"{a.names[0]}.jsonl"
    lo, hi = (int(x) for x in (a.seeds.split("-") * 2)[:2])
    seeds = list(range(lo, hi + 1))
    if a.worker is not None:
        root = a.root.resolve()
        sys.path[:0] = [str(root / "tools" / "brain"), str(root / "tests"), str(root)]
        for s in seeds[a.worker[0]::a.worker[1]]:
            row = one(a, s)
            with open(out, "a", encoding="utf-8") as f:
                f.write(json.dumps(row, default=float) + "\n")
        return 0
    out.parent.mkdir(parents=True, exist_ok=True)
    out.unlink(missing_ok=True)
    n = min(a.procs, len(seeds))
    P = [subprocess.Popen([sys.executable, __file__, *(sys.argv[1:] if argv is None else argv), "--worker", str(i), str(n)], cwd=a.root) for i in range(n)]
    return int(any([p.wait() for p in P]))


if __name__ == "__main__":
    sys.exit(main())
