"""PLAN-simulator STEP 11'S GATE: the old simulator (tests/arena.py, tests/arena_floors.py) and the new engine side by side, with the one brain of this checkout, before the old one is deleted; and
the new engine's own runs, the same to the last event before and after the step. No game, no GPU, nothing pressed. Outputs: simulator-plan/s11/.

    python tools/sim/s11_gate.py same NAME                       the new engine with its normal settings: Neuralz and Beeperz on the three cells and The Murky Swamp II, buffs always on or cast by
                                                                himself, marks, rests, 6 seeds a set -> same_NAME.jsonl (a digest of every event and key); compared with the other same_*.jsonl
    python tools/sim/s11_gate.py runs WHAT ENGINE [--rep 0|1|2]  WHAT/ENGINE's rows -> WHAT_ENGINE_REP.jsonl; the ones there are kept
          gate     PLAN-movement's 106 runs of 600 s (tools/brain/sim_forecast.py --mode gate)
          one      Combat's one-floor references: 3 characters x 20 seeds x 600 s (tools/brain/arena_gate.py)
          hunt1, hunt2   the exam's hunts, the forecasts of the two live hunts of 2026-12-24, 48 runs (s3_gate.py)
          swamp    Beeperz on The Murky Swamp II, his buffs his own, 20 runs of 600 s: MV-4d's ground
    python tools/sim/s11_gate.py read [WHAT ...]                 the tables, old beside new, each repetition
ENGINE: old, new; "mixed" = the old rules in the new engine (`new`), to tell the rules' share of a difference from the engine's. A repetition has seeds of its own."""
import argparse
import ctypes
import json
import statistics
import sys
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tests"), str(ROOT / "tools" / "brain")]
import sim_exam as EX  # noqa: E402

from neuro.config import corpus_root  # noqa: E402

OUT = corpus_root() / "work" / "simulator-plan" / "s11"
MAPS = {"HHG2": 10001011, "L1": 10003061, "AT4": 10005063, "SWAMP": 10003111, "PERION": 10004040}
CHARS = ("Neuralz", "JenkinsJob2", "the reference", "the final state")
BOTH = ("Haste", "Claw Booster")
MOST = 9                                        # workers: 10 processes at once are the user's limit for all jobs together (2026-12-28)
LIVE = Path(r"C:\Users\Yoav\dev\neuro\.claude\worktrees\movement-build\runs\card_hunt")
HUNTS = {"hunt1": dict(folder="20261224_092642_card_hunt_1", cap=13, seconds=600.0, tune={"utility.walk_on": False}),
         "hunt2": dict(folder="20261224_094234_card_hunt_2", cap=12, seconds=900.0, tune={})}


def jobs(what: str, rep: int) -> list:
    """[(id, who, map, mode, seed)]"""
    if what == "gate":
        return [(f"{w}|{at}|{m}|{s + 20 * rep}", w, at, m, s + 20 * rep) for s in range(1, 21) for m in ("roam", "marks") for w in CHARS for at in ("HHG2", "L1", "AT4") if s <= 3 or (w, at) == ("Neuralz", "HHG2")]
    if what == "one":
        return [(f"{w}|{s + 20 * rep}", w, "PERION", "one", s + 20 * rep) for w in CHARS[1:] for s in range(1, 21)]
    if what == "swamp":
        return [(f"{s + 20 * rep}", "Beeperz", "SWAMP", "live", s + 20 * rep) for s in range(1, 21)]
    return [(f"{s + 48 * rep}", "Neuralz", "HHG2", what, s + 48 * rep) for s in range(1, 49)]


def old(who, at, mode, seed):
    from arena import Arena, final_profile
    from arena_floors import Floors, two_marks
    char, kw = {"Neuralz": ("Neuralz", {}), "JenkinsJob2": ("recorded/JenkinsJob2-2026-12-10", {"power": 48}), "the reference": ("recorded/Beeperz-2026-12-10", {"power": 200, "active": BOTH}),
                "the final state": (final_profile(), {"power": 200, "active": BOTH}), "Beeperz": ("recorded/Beeperz-2026-12-22", {"live_buffs": True})}[who]
    if mode == "one":
        return Arena(char, seed=seed, **{"power": 48, **kw})
    if mode == "marks":
        kw = {**kw, "marks": two_marks(MAPS[at]), "drops": 60.0}
    if mode in HUNTS:
        kw = {**kw, "cap": HUNTS[mode]["cap"], "tune": HUNTS[mode]["tune"]}
    return Floors(char, map_id=MAPS[at], seed=seed, **kw)


def new(who, at, mode, seed, rules: str = ""):
    """`rules`: "mixed" = tests/arena_floors.py's rules in the new engine (old_rules.py), "mixed damage" / "mixed touches": that half of them calculated, "OldWorld.NAME": that one method the old one's."""
    import sim_bot as B
    from neuro.sim import world as W
    from neuro.sim.run import Run
    make = W.World if mode != "one" else B.OneFloor
    if rules:
        sys.path.append(str(ROOT / "tools" / "sim"))
        from old_rules import Old, OldWorld
        if rules.startswith("mixed"):
            def make(s, base=make):
                c, what = s.character, rules[6:]
                s.mobs.hop = False
                sheet = Old(c.profile, c.buffs, damage=what != "damage", touches=what != "touches") if not c.changes else None
                return type("Mixed", (base, OldWorld) if base is not W.World else (OldWorld,), {})(s, sheet=sheet)
        else:
            names = rules.split("+")
            make = type("Partly", (make,), {n: vars(OldWorld)[n] for n in names})
    if mode == "one":
        return B.one_floor(who, seed=seed, world=make)
    kw = {"marks": B.two_marks(MAPS[at]), "drops": 60.0} if mode == "marks" else {"live_buffs": True} if mode == "live" else {}
    if mode in HUNTS:
        kw = {"fill": HUNTS[mode]["cap"], "tune": HUNTS[mode]["tune"]}
    s = B.settings("recorded/Beeperz-2026-12-22" if who == "Beeperz" else who, MAPS[at], seed=seed, **kw)
    return Run(s, make(s))


def one(engine: str, job) -> dict:
    name, who, at, mode, seed = job
    seconds = HUNTS[mode]["seconds"] if mode in HUNTS else 600.0
    t0, row = time.perf_counter(), {"id": name, "who": who, "map": at, "mode": mode, "seed": seed, "error": None}
    r = old(who, at, mode, seed) if engine == "old" else new(who, at, mode, seed, "" if engine == "new" else engine)
    if mode in HUNTS or mode == "live":
        r.film = []
    try:
        r.run(seconds)
    except (KeyError, IndexError, TypeError, ValueError, ZeroDivisionError) as e:
        return {**row, "error": repr(e), "at": r.seconds if engine != "old" else r.wt}
    row |= {"seconds": round(r.seconds, 1), "kills": r.kills, "casts": len(r.casts), "dry": sum(c["target"] is None for c in r.casts), "touches": len(r.touches), "hits": r.hits_taken,
            "exp": sum(x for _, x in r.exp_steps) if hasattr(r, "exp_steps") else None, "stop": r.stop, "fell": r.fell}
    if mode == "one" or engine != "old":
        rep = r.report()
        rep.pop("stats", None)
        rep["approach"]["presses"].pop("short", None)
        row["report"] = rep
    if mode != "one" or engine != "old":
        f = row["floors"] = r.floors()
        f["away"] = [x for x in f["away"]]
        row["down_at_end"] = r.let_go()
        row["missed"] = missed(mode, f, row["down_at_end"])
    if mode in HUNTS or mode == "live":
        row["exam"] = EX.simulated(r)
    row["took"] = round(time.perf_counter() - t0, 1)
    if engine != "old":
        r.close()
    return row


def missed(mode, r, down) -> list:
    """tools/brain/sim_forecast.py `misses`, word for word."""
    return [n for n, f in (("stuck", r["stuck"]), ("fell out", r["fell"]), ("stop", r["stop"] or r["late_stop"]), ("died", r["died"] is not None), ("a key down at the end", down),
                           ("kills from under 3 floors", mode == "roam" and len(r["grounds"]) < 3), ("went to an unmarked place", mode == "marks" and r["wrong_n"]),
                           ("home late", mode == "marks" and r["late_home"])) if f]


def rows(what: str, engine: str, rep) -> list:
    p = OUT / f"{what}_{engine}_{rep}.jsonl"
    return list({r["id"]: r for r in map(json.loads, p.read_text(encoding="utf-8").splitlines())}.values()) if p.exists() else []         # (a run made twice counts once)


def runs(a) -> None:
    what, engine = a.args
    done = {r["id"] for r in rows(what, engine, a.rep)}
    todo, t = [j for j in jobs(what, a.rep) if j[0] not in done and not (engine.startswith("mixed") and j[1] == "the final state")], time.time()          # (the old Sheet knows no changed gear)
    with ProcessPoolExecutor(a.procs) as ex, open(OUT / f"{what}_{engine}_{a.rep}.jsonl", "a", encoding="utf-8") as f:
        for q in as_completed([ex.submit(one, engine, j) for j in todo]):
            f.write(json.dumps(q.result(), default=float) + "\n")
            f.flush()
    print(what, engine, "rep", a.rep, len(todo), "runs,", round(time.time() - t), "s", flush=True)


# ---- the same runs ----------------------------------------------------------------------------------------------------------
def sets() -> dict:
    from neuro.sim.settings import Character, Drops, Player, Settings
    P = lambda **o: Player("brain", o)                                                              # noqa: E731
    return {"HHG2": lambda s: Settings(10001011, Character("Neuralz"), fill=13, seed=s, player=P()),
            "L1": lambda s: Settings(10003061, Character("Beeperz", buffs=list(BOTH)), seed=s, player=P()),
            "AT4": lambda s: Settings(10005063, Character("Beeperz", buffs=list(BOTH)), seed=s, player=P()),
            "SWAMP, own buffs": lambda s: Settings(10003111, Character("Beeperz"), seed=s, player=P(buffs=True)),
            "SWAMP, own buffs, rests": lambda s: Settings(10003111, Character("Beeperz"), seed=s, player=P(buffs=True, rests=True)),
            "HHG2, marks, drops": lambda s: Settings(10001011, Character("recorded/JenkinsJob2-2026-12-10"), seed=s, start=16, drops=Drops(60.0, [16, 58]), player=P(marks=[16, 58]))}


def digest(job) -> dict:
    from neuro.sim.run import Run
    name, seed = job
    r = Run(sets()[name](seed)).watch().run(300.0)
    out = {"set": name, "seed": seed, "events": len(r.world.events), "keys": len(r.sent), "kills": r.kills, "seconds": r.seconds, "stop": r.stop, "digest": r.digest(),
           "figures": json.loads(json.dumps({k: v for k, v in r.measures()["figures"].items()}, default=float))}
    r.close()
    return out


def same(a) -> None:
    name = a.args[0]
    with ProcessPoolExecutor(a.procs) as ex:
        got = list(ex.map(digest, [(k, s) for k in sets() for s in range(1, 7)]))
    (OUT / f"same_{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in got), encoding="utf-8")
    print(name, len(got), "runs,", sum(r["events"] for r in got), "events,", sum(r["keys"] for r in got), "keys")
    for p in sorted(OUT.glob("same_*.jsonl")):
        if p.stem != f"same_{name}":
            q = {(r["set"], r["seed"]): r for r in map(json.loads, p.read_text(encoding="utf-8").splitlines())}
            apart = [(r["set"], r["seed"]) for r in got if q[r["set"], r["seed"]]["digest"] != r["digest"] or q[r["set"], r["seed"]]["figures"] != r["figures"]]
            print(f"   beside {p.stem}: {len(got) - len(apart)} of {len(got)} the same to the last event, key and figure", apart)


# ---- the tables -------------------------------------------------------------------------------------------------------------
def med(v) -> float:
    return round(statistics.median(v), 3)


def three(fn) -> str:
    """A number of each repetition and their median."""
    v = [fn(rep) for rep in range(3)]
    v = [x for x in v if x is not None]
    return "-" if not v else " / ".join(f"{x:g}" for x in v) + f" -> {med(v):g}"


def read_gate() -> None:
    for e in ("old", "new"):
        for rep in range(3):
            q = rows("gate", e, rep)
            if q:
                live = [r for r in q if (r["who"], r["map"]) == ("Neuralz", "HHG2")]
                rest = [r for r in q if r not in live]
                bad = [r for r in q if r["error"] or r["missed"]]
                n, m = sum(r in live for r in bad), sum(r in rest for r in bad)
                print(f"gate {e} rep {rep}: {len(live) - n} of {len(live)}; {len(rest) - m} of {len(rest)} -> {'MET' if not n and m <= 3 else 'MISSED'}")
                for r in bad:
                    print("     ", r["id"], r["error"] or r["missed"], r["stop"] or "", {k: r["floors"][k] for k in ("stuck", "late_home", "died", "late_stop") if r["floors"][k]} if not r["error"] else "")
    for at in ("HHG2", "L1", "AT4"):
        for mode in ("roam", "marks"):
            for w in CHARS:
                def f(e, k):
                    q = [r for rep in range(3) for r in rows("gate", e, rep) if (r["who"], r["map"], r["mode"]) == (w, at, mode) and not r["error"]]
                    return float(np.mean([k(r) for r in q])) if q else float("nan")
                print(f"   {at:5}{mode:6}{w:16} kills a minute {f('old', lambda r: 60 * r['kills'] / r['seconds']):6.1f} {f('new', lambda r: 60 * r['kills'] / r['seconds']):6.1f}   casts a kill "
                      f"{f('old', lambda r: r['casts'] / max(1, r['kills'])):5.2f} {f('new', lambda r: r['casts'] / max(1, r['kills'])):5.2f}   touches a kill "
                      f"{f('old', lambda r: r['touches'] / max(1, r['kills'])):5.2f} {f('new', lambda r: r['touches'] / max(1, r['kills'])):5.2f}   hits a touch "
                      f"{f('old', lambda r: r['hits'] / max(1, r['touches'])):5.2f} {f('new', lambda r: r['hits'] / max(1, r['touches'])):5.2f}")


def read_one() -> None:
    from neuro.sim.players import record  # noqa: F401
    for w in CHARS[1:]:
        for e in ("old", "new"):
            def q(rep):
                return [r for r in rows("one", e, rep) if r["who"] == w and not r["error"]]

            def per(fn):
                return three(lambda rep: round(fn(q(rep)), 4) if q(rep) else None)
            R = lambda k: lambda v: k([r["report"] for r in v])                                       # noqa: E731
            tk = per(lambda v: sum(r["touches"] for r in v) / sum(r["kills"] for r in v))
            print(f"{w}, {e}: runs {[len(q(rep)) for rep in range(3)]}, touches a kill {tk}")
            print("      kills a run", per(lambda v: np.mean([r["kills"] for r in v])), "| casts a kill", per(lambda v: sum(r["casts"] for r in v) / sum(r["kills"] for r in v)), "| hits a touch",
                  per(lambda v: sum(r["hits"] for r in v) / max(1, sum(r["touches"] for r in v))))
            print("      rhythm apart, the worst run", per(R(lambda v: max(x["rhythm"]["all"]["apart"] or 0 for x in v))), "| early", per(R(lambda v: sum(x["jumps"]["early"] for x in v))),
                  "| casts at nothing, mean", per(R(lambda v: np.mean([x["air"]["share"] for x in v]))), "the most", per(R(lambda v: max(x["air"]["share"] for x in v))), "of the habit's",
                  q(0)[0]["report"]["air"]["habit"] if q(0) else "")
            print("      stuck runs", per(R(lambda v: sum(x["stuck"] > 0 for x in v))), "| falls", per(R(lambda v: sum(x["falls"] for x in v))), "| backward shots landing off the floor",
                  per(R(lambda v: sum(x["back"]["off_floor"] for x in v))), "| the longest dead wait", per(R(lambda v: max(x["dead"]["longest"] for x in v))), "| wrong way",
                  per(R(lambda v: sum(x["wrong_way"] for x in v))), "| stops", per(lambda v: sum(r["stop"] is not None for r in v)))
            print("      runs that meet every row of arena_gate", per(R(lambda v: sum(met(x) for x in v))), "| errors", [sum(bool(r["error"]) for r in rows("one", e, rep) if r["who"] == w) for rep in range(3)])


def met(r) -> bool:
    """tools/brain/arena_gate.py's rows on a run."""
    a = r["rhythm"]["all"]["apart"]
    return a is not None and a <= 0.03 and r["jumps"]["early"] == 0 and r["air"]["share"] <= r["air"]["habit"] and r["back"]["off_floor"] == 0 and r["stuck"] == r["falls"] == 0 and r["dead"]["longest"] < 0.5


def read_hunts() -> None:
    real = {h: EX.hunt(LIVE / q["folder"]) for h, q in HUNTS.items()}
    F = {(h, e, rep): [r["exam"] for r in rows(h, e, rep) if not r["error"]] for h in HUNTS for e in ("old", "new") for rep in range(3)}
    for h in HUNTS:
        for k in EX.KEYS:
            print(f"  {h} {k:42s} live {real[h][k]:6.2f}   " + "   ".join(f"{e} " + " / ".join(f"{EX.span(F[h, e, rep], k)[1]:.2f}" for rep in range(3) if F[h, e, rep]) + (
                f" [{EX.span(F[h, e, 0], k)[0]:.2f}-{EX.span(F[h, e, 0], k)[2]:.2f}]" if F[h, e, 0] else "") for e in ("old", "new")))
        for e in ("old", "new"):
            print(f"  {h} {e} kills, EXP an hour:", three(lambda rep: round(float(np.median([3600 * r["exp"] / r["seconds"] for r in rows(h, e, rep) if not r["error"]]))) if F[h, e, rep] else None))
    for e in ("old", "new"):
        for rep in range(3):
            if F["hunt2", e, rep] and F["hunt1", e, rep]:
                text = EX.report(real["hunt2"], real["hunt1"], F["hunt2", e, rep], F["hunt1", e, rep]).splitlines()
                print(f"  {e} rep {rep}: {text[-2]} | {text[-1]} | hunt 1 alone {EX.verdict(real['hunt1'], None, F['hunt1', e, rep])[1:]}")


def read_swamp() -> None:
    for e in ("old", "new"):
        def per(fn):
            return three(lambda rep: round(float(np.mean([fn(r) for r in rows("swamp", e, rep) if not r["error"]])), 3) if rows("swamp", e, rep) else None)
        print(f"  swamp {e}: EXP an hour", per(lambda r: 3600 * r["exp"] / r["seconds"]), "| kills a minute", per(lambda r: 60 * r["kills"] / r["seconds"]), "| touches a kill",
              per(lambda r: r["touches"] / r["kills"]), "| hits a minute", per(lambda r: 60 * r["hits"] / r["seconds"]), "| casts a kill", per(lambda r: r["casts"] / r["kills"]), "| dry %",
              per(lambda r: 100 * r["dry"] / r["casts"]), "| missed", Counter(m for rep in range(3) for r in rows("swamp", e, rep) for m in (r.get("missed") or [r["error"]] if r["error"] else r["missed"])))


READ = {"gate": read_gate, "one": read_one, "hunts": read_hunts, "swamp": read_swamp}


def idle() -> None:
    """The user's own programs come first (and the workers take it over from us)."""
    k = ctypes.windll.kernel32
    k.GetCurrentProcess.restype = ctypes.c_void_p
    k.SetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()), 0x40)


def main():
    idle()
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("do", choices=("same", "runs", "read"))
    ap.add_argument("args", nargs="*")
    ap.add_argument("--rep", type=int, default=0)
    ap.add_argument("--procs", type=int, default=MOST)
    a = ap.parse_args()
    a.procs = min(a.procs, MOST)
    OUT.mkdir(parents=True, exist_ok=True)
    if a.do == "read":
        for k in a.args or READ:
            READ[k]()
    else:
        {"same": same, "runs": runs}[a.do](a)


if __name__ == "__main__":
    main()
