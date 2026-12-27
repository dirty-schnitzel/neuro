"""PLAN-simulator 7d: WHAT EACH CHANGE DOES TO THE HITS, before and after, on paired seeds. The bot of a hunt of data/hunts.json (its own brain, exam.tree_of) in this engine with a rule taken out again.
No game, no GPU; idle priority, at most two workers beside a live program (looked at before every run).

    python tools/sim/s7d_runs.py run HUNT VARIANT[,VARIANT ...] FROM TO [--seconds 600] [--workers 2]      -> s7d/runs/HUNT_VARIANT_SEED.pkl.z: the bot's looks, the world's truth, its events
    python tools/sim/s7d_runs.py table HUNT BASE VARIANT ...        a minute of play: kills, touches, hits, landings beside a survivor; each variant less BASE, seed by seed
    python tools/sim/s7d_runs.py where HUNT VARIANT ...             the touches by situation, by the review's own classes (swamp_hits/klass.py)
VARIANTS  new: the engine as it is; old: the rules before 7d (away from the mob's middle; a floor's end is an end); side: only the throw's side; joint: only the joints; seen: the changes of the rules, with every
          mob told, always (look.py SEES_ALL; when its table was made that was Covers alone); covers, bare: look.py's Covers on (as it is since 7e), off; still: every mob told as standing, as before part F (a process of its own: one variant a call)
A LANDING BESIDE A SURVIVOR: our feet come down with the body of a mob that lives, and that our stars will not kill, within 30 px of us sideways and its feet within 40 px of ours."""
import argparse
import json
import math
import pickle
import subprocess
import sys
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\s7d")
RUNS = OUT / "runs"
BESIDE_PX, LEVEL_PX = 30.0, 40.0


# ---- a run, in the hunt's own tree ------------------------------------------------------------------------------------------
def world_of(variant: str, s):
    from neuro.sim import world as W

    class Its(W.World):
        landed = None

        def reset(self, seed):
            self.landed = []
            return super().reset(seed)

        def _move(self, t):
            n = len(self.events)
            super()._move(t)
            if any(e.what == "landing" for e in self.events[n:]):
                b = self.body
                gap = min((max(self.x(m, t) + m.kind.left - b.x, b.x - self.x(m, t) - m.kind.right, 0.0) for m in self.mobs.values()
                           if m.phase != W.DYING and not self._doomed(m) and t >= m.solid and abs(self.y(m, t) - b.y) < LEVEL_PX), default=1e9)
                self.landed.append((round(t, 3), round(min(gap, 1e9), 1)))
    if variant in ("old", "joint"):
        Its._thrown_to = lambda self, m, t: 1 if self.body.x >= self.x(m, t) else -1
    if variant in ("old", "side"):
        Its._joints = lambda self: {}
    if variant in ("covers", "bare"):
        Its.COVERS = variant == "covers"
    if variant == "seen":
        Its.SEES_ALL = True
    if variant == "still":
        from neuro.sim import look
        look.Walked.tell = lambda self, mobs, t: mobs
    return Its(s)


def one(job: dict) -> dict:
    from neuro.sim.run import Run
    from neuro.sim.settings import Settings
    s = Settings.from_dict({**job["settings"], "seed": job["seed"], "seconds": job["seconds"]})
    r = Run(s, world_of(job["variant"], s)).watch()
    rec, rows, truth = r.record, [], []
    was = rec.after

    def after(seen, acts):                              # (the rows swamp_hits/klass.py reads)
        was(seen, acts)
        u, log = seen.us, r.player.brain.log
        ch = log.get("choices") or None
        rows.append(dict(t=round(seen.t, 4), me=None if seen.at is None else tuple(seen.at), place=u["place"] if u["seen"] else None, x=u["x"], y=u["y"], node=u["node"], hp=u["hp"][0], mp=u["mp"][0],
                         cam=seen.view[0][:2], mobs=[(m.id, m.kind, round(m.x, 1), round(m.y, 1), m.state, m.seen) for m in seen.mobs], ch=ch,
                         opts=[{k: v for k, v in o.items() if k in ("name", "target", "touch", "x_end", "p", "V", "do", "gap")} for o in log.get("options") or ()] if ch else None))
        st = r.world.state()
        truth.append((round(st.t, 4), round(st.us.x, 1), round(st.us.y, 1), st.us.place, st.us.node, [(m.id, m.kind, round(m.x, 1), round(m.y, 1), m.state, m.node) for m in st.mobs]))
    rec.after = after
    r.run()
    d = dict(variant=job["variant"], seed=job["seed"], seconds=r.seconds, stop=r.stop, died=r.died, rows=rows, truth=truth, events=[(e.what, *e) for e in r.world.events], landed=r.world.landed,
             keys=[dict(t=x["t"], key=x["role"], down=x["down"]) for x in r.sent], log="\n".join(f"{t:.2f}s {x}" for t, x in r.lines + r.events_log), exp=sorted(rec.exp_steps))
    r.close()
    Path(job["file"]).write_bytes(zlib.compress(pickle.dumps(d, 4), 3))
    return summary(d)


def summary(d: dict) -> dict:
    ev, touch = d["events"], [e for e in d["events"] if e[0] == "touch"]
    cast = {e[2] for e in ev if e[0] == "cast"}
    return dict(minutes=d["seconds"] / 60, kills=sum(e[0] == "kill" for e in ev), exp=sum(x for _, x in d["exp"]), touches=len(touch), hits=sum(bool(e[4]) for e in touch), landings=len(d["landed"]),
                beside=sum(g < BESIDE_PX for _, g in d["landed"]), casts=len(cast), dry=len(cast - {e[2] for e in ev if e[0] == "target"}), stop=d["stop"], died=d["died"])


def work() -> None:
    for line in sys.stdin:
        print("ROW", json.dumps(one(json.loads(line)), default=float), flush=True)


def run(a) -> None:
    sys.path[:0] = [str(ROOT)]
    from neuro.sim import exam as X
    from neuro.sim.experiment import pool
    q = next(q for q in X.hunts()["hunts"] if q["name"] == a.args[0])
    RUNS.mkdir(parents=True, exist_ok=True)
    first, last = int(a.args[2]), int(a.args[3])
    jobs = []
    for seed in range(first, last + 1):
        for v in a.args[1].split(","):
            f = RUNS / f"{a.args[0]}_{v}_{seed}.pkl.z"
            if not f.exists():
                jobs.append((f.name, f.name, {"settings": q["settings"], "seed": seed, "seconds": a.seconds, "variant": v, "file": str(f)}))
    tree = X.tree_of(q["commit"])
    (tree / "s7d_runs.py").write_bytes(Path(__file__).read_bytes())             # (a worker loads the tree's neuro/, and this file from there)
    pool(jobs, lambda name, row: print(name, {k: round(v, 1) if isinstance(v, float) else v for k, v in row.items()}, flush=True), "s7d_runs", tree, a.workers, True)


# ---- the tables -------------------------------------------------------------------------------------------------------------
def rows_of(hunt: str, variant: str) -> dict:
    kept = OUT / "sums" / f"{hunt}_{variant}.json"
    kept.parent.mkdir(exist_ok=True)
    have = json.loads(kept.read_text(encoding="utf-8")) if kept.exists() else {}
    for f in RUNS.glob(f"{hunt}_{variant}_*.pkl.z"):
        seed = f.name.split("_")[-1].split(".")[0]
        if seed not in have:
            have[seed] = summary(pickle.loads(zlib.decompress(f.read_bytes())))
    kept.write_text(json.dumps(have), encoding="utf-8")
    return {int(k): v for k, v in have.items()}


SAID = (("touches", "contacts"), ("hits", "hits"), ("beside", "landings beside a survivor"), ("landings", "landings"), ("kills", "kills"), ("exp", "EXP"), ("dry", "casts at nobody"))


def table(a) -> None:
    import numpy as np
    hunt, base = a.args[0], rows_of(a.args[0], a.args[1])
    rate = lambda q, k: q[k] / q["minutes"]                                                         # noqa: E731
    for v in a.args[1:]:
        new = rows_of(hunt, v)
        seeds = sorted(set(base) & set(new))
        print(f"{hunt} {v}: {len(seeds)} paired seeds")
        for k, name in SAID:
            x, y = (np.array([rate(q[i], k) for i in seeds]) for q in (base, new))
            d = y - x
            se = d.std(ddof=1) / math.sqrt(len(d)) if v != a.args[1] else x.std(ddof=1) / math.sqrt(len(x))
            print(f"    {name:28s}{y.mean():9.2f} a min" + (f"  {d.mean():+8.2f} +- {se:.2f}  ({100 * d.mean() / x.mean():+.0f} +- {100 * se / x.mean():.0f} %)" if v != a.args[1] else f"  +- {se:.2f}"))


CLASSES = {"standing": "standing, walking", "walking": "standing, walking", "jump-shot travelling": "travelling shot", "jump-shot in place": "shot in place", "landing down": "landing from another floor",
           "on a rope": "on a rope", "off a rope": "rope's top, off a rope", "rope's top": "rope's top, off a rope"}


def where(a) -> None:
    """In a process of its own: klass.py loads the movement plan's neuro/."""
    sys.path[:0] = [str(OUT.parent / "s7" / "swamp_hits")]
    import klass as K
    import numpy as np
    maps = {"swamp": 10003111, "a": 10001011}
    S = K.S
    K.S = lambda d: S(d, maps[a.args[0]])
    got = {}
    for v in a.args[1:]:
        kept = OUT / "sums" / f"where_{a.args[0]}_{v}.json"
        have = json.loads(kept.read_text(encoding="utf-8")) if kept.exists() else {}
        for f in sorted(RUNS.glob(f"{a.args[0]}_{v}_*.pkl.z")):
            seed = f.name.split("_")[-1].split(".")[0]
            if seed not in have:
                z, C = K.sim(f)
                K.fill(z, C)
                n = {}
                for c in C:
                    k = CLASSES.get(c["sit"], "other")
                    n.setdefault(k, [0, 0])
                    n[k][0] += 1
                    n[k][1] += bool(c["hit"])
                secs = {}
                for k, x in z.secs.items():
                    secs[CLASSES.get(k, "other")] = secs.get(CLASSES.get(k, "other"), 0.0) + float(x)
                have[seed] = {"n": n, "secs": secs, "minutes": float(z.T[-1] - z.T[0]) / 60}
                kept.write_text(json.dumps(have), encoding="utf-8")
        got[v] = have
    names = [*dict.fromkeys(CLASSES.values()), "other"]
    print(f"{a.args[0]}, contacts (hits) a minute, by situation; +- one standard error of the contacts")
    print(f"    {'':28s}" + "".join(f"{v + ', ' + str(len(q)):>28s}" for v, q in got.items()))
    for k in names:
        line = f"    {k:28s}"
        for q in got.values():
            x = np.array([[r["n"].get(k, [0, 0])[i] / r["minutes"] for i in (0, 1)] for r in q.values()])
            line += f"{x[:, 0].mean():12.2f} +-{x[:, 0].std(ddof=1) / math.sqrt(len(x)):.2f} ({x[:, 1].mean():.2f})"
        print(line)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("run", "table", "where"))
    ap.add_argument("args", nargs="+")
    ap.add_argument("--seconds", type=float, default=600.0)
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args()
    {"run": run, "table": table, "where": where}[a.what](a)
