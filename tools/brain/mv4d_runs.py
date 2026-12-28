"""PLAN-movement MV-4d: THE LOOP'S RUNS AND PAIRS in the new simulator (PLAN-simulator, sim-build 3f59cf4a, frozen for this step). It ranks versions of the bot (the user, 2026-12-27); its numbers are
no result of the game's: a side is told as a share of the base.

    python tools/brain/mv4d_runs.py side COMMIT DIR                             a throwaway folder: sim-build 3f59cf4a merged with that commit of movement-build (no branch touched)
    python tools/brain/mv4d_runs.py run NAME --side DIR [--cells swamp,line1] [--seeds 1-40] [--tune utility.rope_through=false ...] [--workers 4]     -> OUT/runs/NAME_CELL.jsonl
    python tools/brain/mv4d_runs.py pairs BASE NAME [NAME ...] [--cells ...] [--seeds ...]      each NAME against BASE, seed by seed: * where the 95 % interval leaves out 0; THE RULE under it
    python tools/brain/mv4d_runs.py shots NAME [--cells ...]                     what the brain knew at the shots after which we were touched

The same command goes on where it stopped. While a live hunt runs the workers wait (neuro/sim/experiment.py's guard); at most 4, idle priority; 2 with under 8 GB of memory free.
The bot is the live one but for the rests (`--no-rest`): it casts its buffs itself. 600 s a run, about 25 s of a core.

BESIDE THE SIMULATOR'S OWN FIGURES (neuro/sim/measures.py):
  landings       of a jump-shot's jump: "travelling" = TRAVEL_PX or more from its take-off, else "in place"; "by a survivor" = a mob within LEVEL_PX of our height that no cast thrown before the
                 landing killed, its body under NEAR_PX from our x (the live hunts' reading, docs/plans/movement/swamp-live-hits.md)
  turning shots  in place: how far from where the brain foretold it (`x_end`) each came down, the ones a hit threw left out
  turns          two walk keys of different sides running, the second down less than 0.6 s after the first (mv4_t_count.py)
  kinds          of the casts, % (players/record.py `report`)
  buffs          begun with a living mob of our height under NEAR_PX from us or there before the cast's own action is over, as it walks; the casts with a touch in them
  steps          the steps away and the crossings a minute, and the seconds of them until the next cast
  shots          a row a shot chosen: when, its name, the touches it was priced with, the other options; whether a mob touched us from then to the next choice"""
import argparse
import json
import subprocess
import sys
from collections import Counter
from math import sqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\mv4d")
SIM = "3f59cf4a"
BEEPERZ, OWN = {"profile": "Beeperz"}, {"name": "brain", "options": {"buffs": True}}
CELLS = {"swamp": {"map": 10003111, "character": BEEPERZ, "player": OWN}, "line1": {"map": 10003061, "character": BEEPERZ, "player": OWN},
         "hhg2": {"map": 10001011, "character": {"profile": "Neuralz"}, "player": OWN}, "ant4": {"map": 10005063, "character": BEEPERZ, "player": OWN}}
TRAVEL_PX, LEVEL_PX, NEAR_PX, TURN_S = 45.0, 40.0, 30.0, 0.6


# ---- a worker (in a side's folder) ------------------------------------------------------------------------------------------
def _record():
    from neuro.sim.players import record as R
    from neuro.sim.world import DYING

    class Rec(R.Record):
        """The simulator's record, and what this step asks beside it. It only reads."""

        def __init__(self, *a):
            super().__init__(*a)
            self.lands, self.shots, self.acts, self.half, self._up = [], [], [], {}, None

        def event(self, e):
            if e.what == "landing" and e.node is not None:
                w, near = self.w, []
                for m in w.mobs.values():
                    if m.phase != DYING:
                        near.append((m.id, abs(w.x(m, w.t) - e.x) - self.half.get(m.kind.id, 25.0), abs(w.y(m, w.t) - e.y)))
                self.lands.append({"t": e.t, "x": e.x, "after": e.after, "from": self._up, "what": self._jump_what, "near": [(i, round(d, 1)) for i, d, dy in near if d < NEAR_PX and dy < LEVEL_PX]})
            elif e.what == "act" and not e.cast:
                w, b = self.w, self.w.body_now()
                gaps = []
                for m in w.mobs.values():
                    if m.phase != DYING and abs(w.y(m, w.t) - b.y) < LEVEL_PX:
                        d = w.x(m, w.t) - b.x
                        gaps.append(abs(d) - self.half.get(m.kind.id, 25.0) - max(0.0, -m.v if d > 0 else m.v) * (e.until - e.t))
                self.acts.append({"t": e.t, "until": e.until, "name": e.name, "beside": min(gaps, default=1e9) < NEAR_PX})
            super().event(e)

        def key(self, t, key, role, down):
            super().key(t, key, role, down)
            if down and role == "jump":
                self._up = (t, self.w.body_now().x)

        def after(self, seen, acts):
            super().after(seen, acts)
            s, c = self.b.situation, self.b.combat
            for k, h in zip(s.mob_kind.tolist(), s.mob_half.tolist()):
                self.half[k] = h
            for ch in self.b.log.get("choices", ()):
                if ch["goal"] == "combat":
                    o = next((o for o in c.opts if o.name == ch["chosen"]), None)
                    if o is not None and o.data["do"] != "linger":
                        self.shots.append({"t": round(seen.t, 3), "do": o.data["do"], "name": o.name, "turn": bool(o.data.get("turn")), "touch": o.data.get("touch", 0), "end": o.data.get("x_end"), "played": any(getattr(a, "what", "") in ("jump_shot", "back_shot") for a in acts),
                                           "others": [(q.name, q.data.get("touch", 0)) for q in c.opts if q is not o]})
    return Rec


def work() -> None:
    from neuro.sim import run as X
    from neuro.sim.players import record as R
    from neuro.sim.settings import Settings
    R.Record = _record()
    for line in sys.stdin:
        r = X.Run(Settings.from_dict(json.loads(line))).watch().run()
        print("ROW", json.dumps({"seed": r.settings.seed, "stop": r.stop, "died": r.died, "fell": r.fell, "seconds": r.seconds, "digest": r.digest(), **figures(r)}, default=float), flush=True)
        r.close()


def figures(r) -> dict:
    q, m, ev = r.record, r.seconds / 60, r.world.events
    f = dict(r.measures()["figures"])
    casts, killed = {e.cast: e.t for e in ev if e.what == "cast"}, {}
    for e in ev:
        if e.what == "kill":
            killed[e.mob] = casts[e.cast]
    n = Counter()
    for x in q.lands:
        if x["what"] not in ("jump_shot", "back_shot") or x["after"] == "thrown" or x["from"] is None or x["t"] - x["from"][0] > 1.5:
            continue
        how = "travelling" if abs(x["x"] - x["from"][1]) >= TRAVEL_PX else "in place"
        n[how] += 1
        n[f"{how}, by a survivor"] += any(killed.get(i, 1e9) > x["t"] for i, _ in x["near"])
    for how in ("travelling", "in place"):
        f[f"landings {how} a minute"] = n[how] / m
        f[f"landings {how} by a survivor a minute"] = n[f"{how}, by a survivor"] / m
        f[f"landings {how} by a survivor, %"] = 100 * n[f"{how}, by a survivor"] / n[how] if n[how] else None
    off = []
    for a in q.shots:
        if a["played"] and a["turn"] and a["name"].startswith("jump-shot in place"):
            x = next((x for x in q.lands if a["t"] + 0.5 <= x["t"] <= a["t"] + 1.6), None)
            if x is not None and x["after"] != "thrown":
                off.append(abs(x["x"] - a["end"]))
    f["turning shots in place landing over 30 px from the forecast, %"] = 100 * sum(d > 30 for d in off) / len(off) if off else None
    v, held = [], set()
    for e in q.sent:
        if e["role"] in ("left", "right"):
            if e["down"] and e["role"] not in held:
                v.append((e["t"], e["role"]))
            (held.add if e["down"] else held.discard)(e["role"])
    f["turns within 0.6 s an hour"] = 60 * sum(a[1] != b[1] and b[0] - a[0] < TURN_S for a, b in zip(v, v[1:])) / m
    rep = r.report()
    for k in ("moving jump-shot", "jump-shot in place", "backward jump-shot", "ground shot", "hold"):
        f[f"{k}, % of the casts"] = 100 * rep["kinds"].get(k, 0) / max(rep["casts"], 1)
    at = [c["t"] for c in q.casts]
    f["steps away a minute"] = len(q.steps) / m
    f["... seconds of them to the next cast, a minute"] = sum(min(next((t for t in at if t > x["t"]), x["t"]) - x["t"], 6.0) for x in q.steps) / m
    b = rep["buffs"] or {"up": {}}
    for k in sorted(b["up"]):
        f[f"{k} up, % of the time"] = 100 * b["up"][k]["share"]
    f["the brain's p50, ms"] = rep["ms"].get("p50")
    t, touched = [e.t for e in ev if e.what == "touch"], []
    for a, b in zip(q.shots, q.shots[1:] + [None]):
        end = b["t"] + 0.35 if b else a["t"] + 1.5
        a["touched"] = sum(a["t"] + 0.35 <= x < min(end, a["t"] + 2.0) for x in t)
        touched.append(a)
    by = lambda g: sum(1 for a in touched if a["do"] == "shot" and g(a))                            # noqa: E731
    f["shots priced with a touch, %"] = 100 * by(lambda a: a["touch"]) / max(1, by(lambda a: True))
    f["touched after a shot priced with one, a minute"], f["touched after a shot priced with none, a minute"] = by(lambda a: a["touch"] and a["touched"]) / m, by(lambda a: not a["touch"] and a["touched"]) / m
    f["stuck"] = rep["stuck"]
    f["buffs begun, a run"], f["... beside a living mob"] = len(q.acts), sum(a["beside"] for a in q.acts)
    f["touches in a buff's cast, a run"] = sum(any(a["t"] <= x <= a["until"] + 0.1 for x in t) for a in q.acts)
    f["buffs asked for with a mob in the box"] = (rep["buffs"] or {}).get("with_a_mob_in_the_box")
    return {"figures": f, "shots": [[a["t"], a["do"], a["name"], a["turn"], a["touch"], a["touched"], a["others"]] for a in touched if a["touch"] or a["touched"]]}


# ---- the runs ---------------------------------------------------------------------------------------------------------------
def side(commit: str, to: Path) -> None:
    git = lambda *a, **k: subprocess.run(["git", *a], cwd=REPO, check=True, capture_output=True, **k).stdout          # noqa: E731
    commit = git("rev-parse", "--short", commit, text=True).strip()
    tree = git("merge-tree", "--write-tree", SIM, commit, text=True).split()[0]
    to.mkdir(parents=True, exist_ok=False)
    subprocess.run(["tar", "-x", "-f", "-", "-C", str(to)], input=git("archive", tree), check=True)
    (to / "SIDE.txt").write_text(f"sim-build {SIM} + {commit} = tree {tree}\n", encoding="utf-8")
    print(to, tree)


def seeds_of(s: str) -> range:
    a, _, b = s.partition("-")
    return range(int(a), int(b or a) + 1)


def rows(name: str, cell: str) -> dict:
    f = OUT / "runs" / f"{name}_{cell}.jsonl"
    return {r["seed"]: r for r in map(json.loads, f.read_text(encoding="utf-8").splitlines())} if f.exists() else {}


def run(a) -> None:
    import ctypes
    import os
    sys.path.insert(0, str(a.side))
    os.environ["PYTHONPATH"] = str(HERE)
    from neuro.sim.experiment import pool
    (OUT / "runs").mkdir(parents=True, exist_ok=True)
    tune = {k: json.loads(v) for k, _, v in (x.partition("=") for x in a.tune)}
    have, jobs = {c: set(rows(a.name, c)) for c in a.cells}, []
    for seed in a.seeds:
        for c in a.cells:
            if seed not in have[c]:
                s = CELLS[c]
                jobs.append((c, f"{a.name} {c} {seed}", {**s, "player": {"name": "brain", "options": {**s["player"]["options"], "tune": tune, "style": a.style}}, "seed": seed, "seconds": a.seconds}))

    def done(cell, row):
        with open(OUT / "runs" / f"{a.name}_{cell}.jsonl", "a", encoding="utf-8") as o:
            o.write(json.dumps(row) + "\n")

    class Mem(ctypes.Structure):
        _fields_ = [("n", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(k, ctypes.c_ulonglong) for k in "abcdefg"]
    q = Mem(n=64)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(q))
    pool(jobs, done, "mv4d_runs", Path(a.side), a.workers if q.b > 8 * 2 ** 30 else min(2, a.workers))
    print(f"{a.name}: {len(jobs)} runs done, tune {tune}, side {a.side}", flush=True)


# ---- the pairs --------------------------------------------------------------------------------------------------------------
def pair(x: list, y: list):
    """-> (mean x, mean y, the difference, half its 95 % interval, n)"""
    import numpy as np
    v = np.array([(a, b) for a, b in zip(x, y) if a is not None and b is not None], float)
    if len(v) < 2:
        return None
    d = v[:, 1] - v[:, 0]
    t = {39: 2.023, 38: 2.024, 23: 2.069, 19: 2.093}.get(len(d) - 1, 2.0 if len(d) > 40 else 2.03 if len(d) > 30 else 2.1 if len(d) > 15 else 2.3)
    return v[:, 0].mean(), v[:, 1].mean(), d.mean(), t * d.std(ddof=1) / sqrt(len(d)), len(d)


def pairs(a) -> None:
    for name in a.names:
        verdict = {}
        for c in a.cells:
            A, B = rows(a.base, c), rows(name, c)
            S = [s for s in a.seeds if s in A and s in B]
            if len(S) < 2:
                continue
            print(f"\n== {name} against {a.base}, {c}: {len(S)} pairs; stops {[B[s]['stop'] for s in S if B[s]['stop']]}, died {sum(B[s]['died'] is not None for s in S)} (base {sum(A[s]['died'] is not None for s in S)}); "
                  f"the same run {sum(A[s]['digest'] == B[s]['digest'] for s in S)}")
            for k in A[S[0]]["figures"]:
                p = pair([A[s]["figures"].get(k) for s in S], [B[s]["figures"].get(k) for s in S])
                if p is None:
                    continue
                x, y, d, h, _ = p
                share = f"{100 * d / x:+6.1f} %" if x else "       -"
                if k in ("touches a kill", "EXP an hour"):
                    verdict[c, k] = (100 * d / x, 100 * h / x)
                if a.all or k in KEY or abs(d) > h > 0:
                    print(f"  {k:48s}{x:10,.2f} -> {y:10,.2f}  {d:+9,.2f} +-{h:<8,.2f}{share}{'  *' if abs(d) > h else ''}")
        w = lambda c, k: "{:+.1f} +-{:.1f} %".format(*verdict[c, k]) if (c, k) in verdict else "-"                  # noqa: E731
        if ("swamp", "touches a kill") in verdict and ("line1", "touches a kill") in verdict:
            t, e = {c: verdict[c, "touches a kill"] for c in ("swamp", "line1")}, {c: verdict[c, "EXP an hour"] for c in ("swamp", "line1")}
            kept = t["swamp"][0] < -t["swamp"][1] and all(v[0] <= v[1] for v in t.values()) and all(v[0] >= -2 for v in e.values())
            print(f"\nTHE RULE, {name}: touches a kill {w('swamp', 'touches a kill')} | {w('line1', 'touches a kill')}, EXP {w('swamp', 'EXP an hour')} | {w('line1', 'EXP an hour')}: {'KEPT' if kept else 'NOT KEPT'}")


KEY = ("kills an hour", "EXP an hour", "casts a kill", "touches a kill", "hits a minute", "pauses a minute", "turns within 0.6 s an hour", "steps away a minute", "shots priced with a touch, %",
       "landings travelling by a survivor a minute", "landings in place by a survivor a minute", "landings travelling by a survivor, %", "landings in place by a survivor, %",
       "touched after a shot priced with one, a minute", "touched after a shot priced with none, a minute", "casts that hit nothing, %", "waiting, %", "moving jump-shot, % of the casts",
       "jump-shot in place, % of the casts", "ground shot, % of the casts", "turning shots in place landing over 30 px from the forecast, %", "... beside a living mob", "touches in a buff's cast, a run", "Claw Booster up, % of the time")


def shots(a) -> None:
    for c in a.cells:
        R, n = rows(a.name, c), Counter()
        for r in R.values():
            for t, do, name, turn, touch, touched, others in r["shots"]:
                if do != "shot":
                    n[f"{do}: priced {bool(touch)}, touched {bool(touched)}"] += 1
                    continue
                kind = name.rsplit(" ", 1)[0] + (", turning" if turn else "")
                n[f"shot {kind}: priced {bool(touch)}, touched {bool(touched)}"] += 1
                if touch and touched:
                    free = "a shot" if any(k and not k.startswith(("step", "cross", "approach", "linger", "go")) and not q for k, q in others) else \
                        "a step or an approach" if any(k.startswith(("step", "cross", "approach")) and not q for k, q in others) else "waiting only" if any(k == "linger" for k, q in others) else "nothing"
                    n[f"priced and touched, without a touch there was: {free}"] += 1
        print(f"\n== {a.name}, {c}, {len(R)} runs, a run:")
        for k, v in sorted(n.items()):
            print(f"  {k:100s}{v / len(R):8.2f}")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("what", choices=("side", "run", "pairs", "shots"))
    p.add_argument("names", nargs="+")
    p.add_argument("--side", type=Path)
    p.add_argument("--cells", default="swamp,line1", type=lambda s: s.split(","))
    p.add_argument("--seeds", default="1-40", type=seeds_of)
    p.add_argument("--seconds", default=600.0, type=float)
    p.add_argument("--tune", nargs="*", default=[])
    p.add_argument("--workers", default=4, type=int)
    p.add_argument("--style", default="user", help="styles/<name>.brain.json of the side's folder")
    p.add_argument("--all", action="store_true")
    a = p.parse_args()
    if a.what == "side":
        return side(a.names[0], Path(a.names[1]))
    a.name = a.base = a.names[0]
    if a.what == "pairs":
        a.names = a.names[1:]
    {"run": run, "pairs": pairs, "shots": shots}[a.what](a)


if __name__ == "__main__":
    main()
