"""THE LOOP'S PAIRED RUNS: a version of the bot (an ARM) on the same seeds as another, in the simulator, and what the two do differently. A SIMULATION: nothing here reads the game or presses a key.

    python tools/brain/clear_runs.py run ARM SEEDS [--side HEAD|tree|COMMIT|DIR] [--tune utility.answer_turn=false ...] [--map 10003111] [--profile recorded/Beeperz-2026-12-27] [--seconds 996]
                                                   [--likeness 1] [--workers 4] [--batch NAME|DIR]
    python tools/brain/clear_runs.py pairs A B [B ...] [--seeds 1-40] [--floors raised|short|long|all] [the batch: --batch, or the same --map --profile --seconds]

SEEDS      1-40, or 7. The same command goes on where it stopped: a seed that has its row and its pickle is not run again.
AN ARM     is a side (its code) and a --tune. Its first `run` writes both into the batch's arms.json; a later one with another code or setting under the same name is refused.
THE SIDE   is never the folder somebody edits: a run plays a frozen copy of the code, OUT\\sides\\<git tree>, made once. HEAD (as is when nothing is said) or any COMMIT: as committed. tree: the
           worktree as it lies there now, with what is in no commit yet. DIR: a frozen folder of yours. The worker's own code is copied into the batch too. Each row holds the digest of the code its
           process had (`code`, neuro/sim/run.py) and one that differs from the arm's first is not taken.
A BATCH    OUT\\batches\\<map>_<profile>_<seconds>\\: arms.json, rows.jsonl (a line a run: the settings, the code, every figure of neuro/sim/measures.py), runs\\ARM_SEED.pkl (events, looks, keys, the
           log, and where every living mob was on every look: clear_parts.py reads it). About 5 MB a run of 996 s.
THE PC     idle priority, at most 4 workers, 2 with less than 8 GB of memory free. Before each run a worker waits while a live hunt is on: a ticks.jsonl of any worktree or of the main folder that was
           written to in the last 5 minutes.

PAIRS      B less A, seed by seed. The hunt's figures: the mean of the differences, Student's 95 %. The parts of clear_parts.py: all visits of an arm's seeds together (so that a visit counts as
           much in any seed), the 95 % by leaving out one seed at a time (jackknife) with Student's factor. *: 0 is outside. Some forty rows: one or two carry a star by luck alone."""
import argparse
import ctypes
import hashlib
import json
import math
import os
import pickle
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\clear")
MAIN = Path(r"C:\Users\Yoav\dev\neuro")
WORKERS, QUIET_S, LOOK_S, IDLE = 4, 300.0, 20.0, 0x40 | 0x08000000
PARTS_OF_A_SIDE = ("neuro", "styles", "profiles", "assets")
FIGURES = ("EXP an hour", "kills an hour", "casts a minute", "touches a kill", "hits a minute", "pauses a minute")


# ---- a worker, in a side's folder (a copy of this file in the batch: it imports nothing of tools/) -----------------------------
def work(tree: str) -> None:
    sys.path[:] = [tree] + [p for p in sys.path if Path(p or ".").resolve() != HERE]
    import neuro
    assert Path(neuro.__file__).resolve().is_relative_to(Path(tree).resolve()), f"{neuro.__file__} is not of {tree}"
    code = None
    for line in sys.stdin:
        job = json.loads(line)
        row = one(job)
        if code is None:                        # (read after the first run, when all of it is loaded)
            from neuro.sim.run import code as digest
            code = digest()
        print("ROW " + json.dumps({**row, "code": code}, default=float), flush=True)


def one(job: dict) -> dict:
    import numpy as np
    from neuro.sim import measures as M
    from neuro.sim.run import Run
    from neuro.sim.settings import Settings
    from neuro.sim.world import DYING

    class Track(M.Track):
        """measures.py's, and where the living mobs are, from us. It only reads."""

        def __init__(self, eye):
            super().__init__(eye)
            self.n, self.dx, self.dy = [], [], []

        def take(self, eye):
            super().take(eye)
            w, k = eye.w, 0
            b = w.body_now()
            for m in w.mobs.values():
                if m.phase != DYING:
                    k += 1
                    self.dx.append(w.x(m, w.t) - b.x)
                    self.dy.append(w.y(m, w.t) - b.y)
            self.n.append(k)
    t, s = time.process_time(), Settings.from_dict(job["settings"])
    r = Run(s)
    r.eye.track = q = Track(r.eye)
    r.run()
    m, whole = r.measures(), lambda v: np.clip(np.rint(np.array(v, float)), -32000, 32000).astype(np.int16)        # noqa: E731
    off, hand = r.player.motor.t0, lambda p: getattr(p.handle, "casts", None) or [None]                           # noqa: E731
    hands = {"stats": dict(r.player.brain.combat.stats), "steps": [dict(x) for x in r.record.steps],                # what it chose: its steps away, its shots (when handed over, by what anchor, its first cast)
             "plays": [{"t": t, "what": p.what, "moving": p.moving, "side": p.side, "anchor": p.anchor, "made": not (getattr(p.handle, "refused", True) or getattr(p.handle, "cancelled", True)),
                        "cast": None if hand(p)[0] is None else hand(p)[0] - off, "first": p.first, "since": getattr(p, "since", None)} for t, p in r.record.plays]}
    to = Path(job["pickle"])
    with open(to.with_suffix(".part"), "wb") as f:
        pickle.dump({"events": [(e.what, *e) for e in r.world.events], "looks": [tuple(x) for x in q.looks], "keys": q.keys, "lines": r.lines, "facts": M.facts(r.world, r.seconds)._asdict(),
                     "mobs": {"n": np.array(q.n, np.int32), "dx": whole(q.dx), "dy": whole(q.dy)}, "settings": s.to_dict(), "hands": hands}, f, 4)
    to.with_suffix(".part").replace(to)
    row = {"arm": job["arm"], "seed": s.seed, "seconds": r.seconds, "stop": r.stop, "died": r.died, "fell": r.fell, "late": r.late_stop, "digest": r.digest(), "side": job["side"], "settings": s.to_dict(),
           "changed": s.changed(), "cpu": round(time.process_time() - t, 1), **m}
    r.close()
    return row


# ---- the side ---------------------------------------------------------------------------------------------------------------
def git(*a, **k) -> bytes:
    return subprocess.run(["git", *a], cwd=HERE.parents[1], check=True, capture_output=True, **k).stdout


def tree_now() -> str:
    """The git tree of this worktree's PARTS_OF_A_SIDE as they lie there, new files too. No index and no branch is touched."""
    idx = OUT / f"index_{os.getpid()}"
    env = {**os.environ, "GIT_INDEX_FILE": str(idx)}
    try:
        git("read-tree", "HEAD", env=env)
        git("add", "-A", "--", *PARTS_OF_A_SIDE, env=env)
        return git("write-tree", env=env).decode().strip()
    finally:
        idx.unlink(missing_ok=True)


def frozen(side: str) -> tuple:
    """-> (the folder, what it is in words). Made when it is not there yet."""
    if side not in ("HEAD", "tree") and Path(side).is_dir():
        d = Path(side).resolve()
        if d == HERE.parents[1]:
            raise SystemExit("that is the folder itself, not a frozen one: --side tree freezes it as it is now")
        return d, str(d)
    if side == "tree":
        tree, words = tree_now(), "tree {} = the worktree on " + git("rev-parse", "--short=10", "HEAD").decode().strip()
    else:
        commit = git("rev-parse", "--verify", f"{side}^{{commit}}").decode().strip()
        tree, words = git("rev-parse", f"{commit}^{{tree}}").decode().strip(), "tree {} = commit " + commit[:10]
        if side == "HEAD" and tree_now() != tree:
            print("NOTE: this worktree has changes that are in no commit. They are NOT in these runs (--side tree: with them)", flush=True)
    d = OUT / "sides" / tree[:12]
    if not d.exists():
        part = d.with_name(d.name + ".part")
        part.mkdir(parents=True, exist_ok=True)
        tar = str(Path(os.environ["SystemRoot"]) / "System32" / "tar.exe")
        subprocess.run([tar, "-x", "-f", "-", "-C", str(part)], input=git("archive", tree, "--", *PARTS_OF_A_SIDE), check=True)
        part.replace(d)
    return d, words.format(tree[:12])


# ---- the guard --------------------------------------------------------------------------------------------------------------
def hunt_on(roots=None, now=None) -> str | None:
    """The live hunt that was written to in the last QUIET_S (its ticks.jsonl), or None. A simulated hunt's folder says that it is one."""
    if roots is None:
        w = MAIN / ".claude" / "worktrees"
        roots = [MAIN, *(w.iterdir() if w.is_dir() else ())]
    now = time.time() if now is None else now
    for r in roots:
        for f in (Path(r) / "runs").glob("*/*/ticks.jsonl"):
            try:
                if now - f.stat().st_mtime < QUIET_S and not (f.parent / "simulated.json").exists():
                    return str(f.parent)
            except OSError:
                pass
    return None


def memory_gb() -> float:
    class Mem(ctypes.Structure):
        _fields_ = [("n", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(k, ctypes.c_ulonglong) for k in "abcdefg"]
    q = Mem(n=64)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(q))
    return q.b / 2 ** 30


# ---- the runs ---------------------------------------------------------------------------------------------------------------
def seeds_of(s: str) -> range:
    a, _, b = s.partition("-")
    return range(int(a), int(b or a) + 1)


def tuned(v: list) -> dict:
    """["utility.answer_turn=false"] -> {"utility.answer_turn": False}"""
    out = {}
    for x in v:
        k, eq, y = x.partition("=")
        if not eq or "." not in k:
            raise SystemExit(f"--tune {x}: part.name=value")
        try:
            out[k] = json.loads(y)
        except json.JSONDecodeError:
            raise SystemExit(f"--tune {x}: the value is no number, true, false, null or \"text\"") from None
    return out


def batch_of(a) -> Path:
    if a.batch is None:
        return OUT / "batches" / f"{a.map}_{a.profile.replace('/', '-')}_{a.seconds:g}"
    p = Path(a.batch)
    return p if p.is_dir() or p.is_absolute() else OUT / "batches" / a.batch


def rows_of(batch: Path) -> dict:
    """{(arm, seed): its row}, only of runs whose pickle is there."""
    out = {}
    for f in sorted(batch.glob("rows*.jsonl")):
        for ln in f.read_text(encoding="utf-8").splitlines():
            r = json.loads(ln)
            if (batch / "runs" / f"{r['arm']}_{r['seed']}.pkl").exists():
                out[r["arm"], r["seed"]] = r
    return out


def signed_on(batch: Path, arm: str, what: dict) -> None:
    """The arm's code and settings are written down the first time, and must be the same ever after."""
    f = batch / "arms.json"
    arms = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    was = arms.get(arm)
    if was is not None and was != what:
        raise SystemExit(f"{arm} is another arm in {batch}: " + "; ".join(f"{k} was {was.get(k)}, is {what.get(k)}" for k in what if was.get(k) != what[k]) + ". Give it another name")
    if was is None:
        f.write_text(json.dumps({**arms, arm: what}, indent=1) + "\n", encoding="utf-8", newline="\n")


def run(a) -> None:
    batch, arm = batch_of(a), a.names[0]
    side, words = frozen(a.side)
    options = {"buffs": True, "likeness": a.likeness, **({"tune": tuned(a.tune)} if a.tune else {})}
    settings = {"map": a.map, "character": {"profile": a.profile}, "seconds": a.seconds, "player": {"name": "brain", "options": options}}
    if not (side / "profiles" / f"{a.profile}.toml").exists():
        raise SystemExit(f"{side} has no profiles/{a.profile}.toml")
    (batch / "runs").mkdir(parents=True, exist_ok=True)
    signed_on(batch, arm, {"side": side.name, "is": words, "settings": settings})
    me = Path(__file__).read_bytes()
    worker = batch / f"worker_{hashlib.sha256(me).hexdigest()[:8]}.py"
    if not worker.exists():
        worker.write_bytes(me)
    have = rows_of(batch)
    code = {r["code"] for (n, _), r in have.items() if n == arm}
    jobs = [{"arm": arm, "side": side.name, "settings": {**settings, "seed": s}, "pickle": str(batch / "runs" / f"{arm}_{s}.pkl")} for s in reversed(a.seeds) if (arm, s) not in have]
    n, lock, faults, seen = len(jobs), threading.Lock(), [], {"at": -math.inf, "hunt": None}
    print(f"{arm}: {n} runs to make, {len(a.seeds) - n} there; {words}; tune {options.get('tune', {})}; {batch}", flush=True)

    def quiet() -> bool:
        with lock:
            if time.monotonic() - seen["at"] >= LOOK_S:
                was, seen["hunt"], seen["at"] = seen["hunt"], hunt_on(), time.monotonic()
                if was != seen["hunt"]:
                    print(f"a live hunt is on, waiting: {seen['hunt']}" if seen["hunt"] else "no live hunt any more: on", flush=True)
            return seen["hunt"] is None

    def serve() -> None:
        p = None
        try:
            while not faults:
                if not jobs:
                    return
                if not quiet():
                    time.sleep(2.0)
                    continue
                with lock:
                    if not jobs:
                        return
                    job = jobs.pop()
                if p is None:
                    env = {**{k: v for k, v in os.environ.items() if k != "PYTHONPATH"}, "PYTHONUTF8": "1", "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"}
                    p = subprocess.Popen([sys.executable, "-B", str(worker), "work", str(side)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8", cwd=side, creationflags=IDLE, env=env)
                p.stdin.write(json.dumps(job) + "\n")
                p.stdin.flush()
                line = next((x for x in p.stdout if x.startswith("ROW ")), None)
                if line is None:
                    raise RuntimeError(f"the worker ended in the middle of {arm}, seed {job['settings']['seed']}")
                row = json.loads(line[4:])
                with lock:
                    code.add(row["code"])
                    if len(code) > 1:
                        raise RuntimeError(f"{arm}'s runs were made with different codes: {sorted(code)}")
                    with open(batch / "rows.jsonl", "a", encoding="utf-8", newline="\n") as f:
                        f.write(json.dumps(row) + "\n")
                    g = row["figures"]
                    print(f"{arm} {row['seed']}: {row['cpu']} s of a core, EXP an hour {g['EXP an hour'] or 0:.0f}, touches a kill {g['touches a kill'] or 0:.3f}, stop {row['stop']}, died {row['died']}", flush=True)
        except BaseException as e:
            faults.append(e)
        finally:
            if p is not None:
                p.stdin.close()
                p.wait()
    T = [threading.Thread(target=serve, daemon=True) for _ in range(min(a.workers, WORKERS, len(jobs), WORKERS if memory_gb() > 8 else 2))]
    for t in T:
        t.start()
    try:
        while any(t.is_alive() for t in T):
            time.sleep(0.2)
    except KeyboardInterrupt:
        faults.append(KeyboardInterrupt())          # (each worker ends with the run it is at)
        raise
    if faults:
        raise faults[0]


# ---- the pairs --------------------------------------------------------------------------------------------------------------
def student(d, t_limit) -> tuple:
    """(the mean, half its 95 % interval) of the seeds' differences."""
    import numpy as np
    d = np.asarray(d, float)
    return float(d.mean()), float(t_limit(len(d) - 1) * d.std(ddof=1) / math.sqrt(len(d))) if len(d) > 1 else math.nan


def jackknife(f, A, B, t_limit) -> tuple:
    """f(the sum over A's seeds, over B's) with half its 95 % interval, leaving out one seed of both at a time. A, B: seeds x ..."""
    import numpy as np
    n, sa, sb = len(A), A.sum(0), B.sum(0)
    v = np.array([f(sa - x, sb - y) for x, y in zip(A, B)], float)
    v = v[np.isfinite(v)]
    whole = float(f(sa, sb))
    return whole, float(t_limit(n - 1) * math.sqrt((n - 1) / n * ((v - v.mean()) ** 2).sum())) if len(v) == n > 1 else math.nan


def pairs(a) -> None:
    import numpy as np
    sys.path[:0] = [str(HERE.parents[1]), str(HERE)]
    import clear_parts as P
    from neuro.sim.experiment import t_limit
    batch, base = batch_of(a), a.names[0]
    R, kept = rows_of(batch), {}
    arms = json.loads((batch / "arms.json").read_text(encoding="utf-8")) if (batch / "arms.json").exists() else {}
    for n in a.names:
        print(f"{n}: {arms[n]['is']}, tune {arms[n]['settings']['player']['options'].get('tune', {})}" if n in arms else f"{n}: not signed on in {batch}")

    def of(arm, seed):
        """(the raised visits' sums by class, casts a minute)"""
        if (arm, seed) not in kept:
            f = batch / "runs" / f"{arm}_{seed}.pkl"
            h = P.read_sim(f)
            r = P.rows_of(h, P.grounds(h.map, a.floors)[2])
            kept[arm, seed] = P.by_class(r, np.ones((1, len(r))))[0], len(h.casts) / (R[arm, seed]["hours"] * 60)
        return kept[arm, seed]
    kill, n_, k_ = lambda s, k: P.a_kill(s)[..., P.AT[k]], P.AT["visits"], P.AT["kills"]                      # noqa: E731
    visit = lambda s, k: s[..., P.AT[k]] / s[..., n_]                                                         # noqa: E731
    np.seterr(invalid="ignore", divide="ignore")
    for other in a.names[1:]:
        S = [s for s in (a.seeds or sorted({s for _, s in R})) if (base, s) in R and (other, s) in R]
        if len(S) < 2:
            print(f"{base} and {other} have {len(S)} seeds in common: nothing to tell")
            continue
        X, Y = [R[base, s] for s in S], [R[other, s] for s in S]
        print(f"\n== {other} less {base}: {len(S)} pairs, {X[0]['seconds']:g} s; the same run to the last event {sum(x.get('digest') is not None and x.get('digest') == y.get('digest') for x, y in zip(X, Y))}; "
              f"died {sum(y['died'] is not None for y in Y)} (base {sum(x['died'] is not None for x in X)}), stopped {[y['stop'] for y in Y if y['stop']]}, code {sorted({y['code'] for y in Y})} (base {sorted({x['code'] for x in X})})")

        def say(name, x, y, d, h, dec=2):
            if not (np.isfinite(x) and np.isfinite(y)):
                print(f"  {name:46s}{'-':>10s}")
                return
            print(f"  {name:46s}{x:10,.{dec}f} -> {y:10,.{dec}f}   {d:+10,.{dec}f} +-{h:<8,.{dec}f}{f'{100 * d / x:+6.1f} %' if x else '       -'}{'  *' if abs(d) > h else ''}")
        for k in FIGURES:
            q = [[of(n, s)[1] for s in S] if k == "casts a minute" else [r["figures"][k] for r in Q] for n, Q in ((base, X), (other, Y))]
            v = np.array([(x, y) for x, y in zip(*q) if x is not None and y is not None], float)
            say(k, v[:, 0].mean(), v[:, 1].mean(), *student(v[:, 1] - v[:, 0], t_limit), dec=0 if "an hour" in k else 3)
        A, B = (np.array([of(n, s)[0] for s in S]) for n in (base, other))

        def part(name, f, dec=2):
            d, h = jackknife(lambda x, y: f(y) - f(x), A, B, t_limit)
            say(name, float(f(A.sum(0))), float(f(B.sum(0))), d, h, dec)
        total = lambda s: s.sum(-2)                                                                             # noqa: E731
        print(f"  -- the {a.floors} floors: {int(A.sum((0, 1))[n_])} and {int(B.sum((0, 1))[n_])} visits, {int(A.sum((0, 1))[k_])} and {int(B.sum((0, 1))[k_])} kills")
        part("kills a visit", lambda s: visit(total(s), "kills"), 3)
        part("mobs at arrival", lambda s: visit(total(s), "mobs at arrival"), 3)
        part("visits without a shot, %", lambda s: 100 * visit(total(s), "visits without a shot"), 1)
        part("visits thrown off, %", lambda s: 100 * visit(total(s), "visits thrown off"), 1)
        print("  -- seconds a kill, as small.py cuts them")
        for k in P.SMALL + ("seconds", "shots"):
            part(k, lambda s: kill(total(s), k))
        print("  -- seconds a kill, told apart")
        for k in P.APART:
            part(k, lambda s: kill(total(s), k))
        print("  -- seconds a visit")
        for k in P.APART + ("seconds",):
            part(k, lambda s: visit(total(s), k))
        print("  -- the difference in seconds a kill")
        for name, f in (("fewer kills a visit (what comes once)", lambda x, y: P.fewer_or_slower(total(y), total(x))[0]), ("slower", lambda x, y: P.fewer_or_slower(total(y), total(x))[1]),
                        ("or: other mobs at arrival", lambda x, y: kill(total(y), "seconds") - kill(P.as_met(y, x), "seconds")), ("and: slower with the same mobs", lambda x, y: kill(P.as_met(y, x), "seconds") - kill(total(x), "seconds")),
                        ("kills a visit with the same mobs", lambda x, y: visit(P.as_met(y, x), "kills") - visit(total(x), "kills"))):
            d, h = jackknife(f, A, B, t_limit)
            print(f"  {name:46s}{'':24s}   {d:+10.2f} +-{h:<8.2f}{'  *' if abs(d) > h else ''}")
        print("  -- by the mobs at arrival")
        for j in range(P.MOST + 1):
            w = f"{j}{'+' if j == P.MOST else ''}"
            part(f"{w}: seconds a kill ({int(A.sum(0)[j, n_])}, {int(B.sum(0)[j, n_])} visits)", lambda s: kill(s[j], "seconds"))
            part(f"{w}: kills a visit", lambda s: visit(s[j], "kills"))


def main() -> None:
    if sys.argv[1:2] == ["work"]:
        return work(sys.argv[2])
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=("run", "pairs"))
    p.add_argument("names", nargs="+")
    p.add_argument("--side", default="HEAD")
    p.add_argument("--map", type=int, default=10003111)
    p.add_argument("--profile", default="recorded/Beeperz-2026-12-27")
    p.add_argument("--seconds", type=float, default=996.0)
    p.add_argument("--likeness", type=float, default=1.0)
    p.add_argument("--workers", type=int, default=WORKERS)
    p.add_argument("--tune", nargs="*", default=[])
    p.add_argument("--batch")
    p.add_argument("--seeds", type=seeds_of)
    p.add_argument("--floors", choices=("raised", "short", "long", "all"), default="raised")
    a = p.parse_args()
    if a.what == "run":
        if len(a.names) != 2:
            p.error("run ARM SEEDS")
        a.seeds = seeds_of(a.names[1])
        return run(a)
    if len(a.names) < 2:
        p.error("pairs A B")
    pairs(a)


if __name__ == "__main__":
    main()
