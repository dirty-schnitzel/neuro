"""PLAN-simulator STEP 3'S GATE: the real brain in the new engine (neuro/sim: look.py, players/brain.py, run.py) against the same brain in today's (tests/arena_floors.py), both of this
checkout. No game, no GPU; workers at idle priority, none while a live hunt or recording runs. Outputs: simulator-plan/s3/.

    python tools/sim/s3_gate.py equal [CELL ...] [--seeds 3] [--seconds 300]    first: the new player ON TODAY'S WORLD (tests/todays_world.py) - every number the brain is given, look by
                                                                               look, its whole registry of facts, every key: the same or not
    python tools/sim/s3_gate.py runs WHAT ENGINE [--rep 0|1|2] [--procs 2]      the runs, a row each -> s3/WHAT_ENGINE_REP.jsonl; the ones already there are kept
          WHAT = a CELL (b_speed.CELLS): gate (a), 40 seeds of 300 s;  hunt1, hunt2: gate (b), the forecasts of the two live hunts of 2026-12-24, 48 runs each, read as hunts
          by tools/brain/sim_exam.py (hunt1: 10 minutes, the walk through the last kill off, 13 mobs; hunt2: 15 minutes, 12 mobs)
    python tools/sim/s3_gate.py a                                               gate (a): kills, casts, targets, touches, hits, each repetition and all together -> s3/a.json
    python tools/sim/s3_gate.py b                                               gate (b): the ten medians against today's 5-95 %, the verdicts on the live hunts -> s3/b.json
    python tools/sim/s3_gate.py clocks                                          gate (c): the lags after a key by tools/brain/sim_clocks.py, from the kept runs -> s3/clocks.json
    python tools/sim/s3_gate.py speed [--hours 6]                               gate (d): b_speed.py plain, both engines turn about, three times a cell, each on a quiet PC -> s3/speed.jsonl
    python tools/sim/s3_gate.py watch [CELL ...] [--at 1 16] [--pictures 3600]  the bot in the window, off screen, 60 pictures a second in real time: ms a picture, the speed reached
                                                                               -> s3/watch.jsonl (on a quiet PC)

ENGINE: today, new. A repetition has seeds of its own (0: from 1, 1: from 41 or 49, 2: from 81 or 97); a seed is the brain's luck in both engines and the world's in each."""
import argparse
import json
import math
import shutil
import subprocess
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

import b_speed as SP
from b_quiet import hunting

ROOT = SP.ROOT
sys.path[:0] = [str(ROOT / "tools" / "sim")]
import sim_exam as EX  # noqa: E402

OUT = SP.OUT.parent / "s3"
LIVE = Path(r"C:\Users\Yoav\dev\neuro\.claude\worktrees\movement-build\runs\card_hunt")
HUNTS = {"hunt1": dict(folder="20261224_092642_card_hunt_1", cap=13, seconds=600.0, tune={"utility.walk_on": False}),
         "hunt2": dict(folder="20261224_094234_card_hunt_2", cap=12, seconds=900.0, tune={})}
GATED, LIMIT = ("kills", "casts", "targets", "touches", "hits"), 2.5
KEPT = 16                               # kept runs a repetition, for the clocks


class Free:
    """Beside a live hunt no worker runs (stop rule 9): called between two runs."""
    at = -99.0

    def __call__(self):
        if time.time() - self.at > 20:
            while hunting():
                print("a live run is on: waiting", file=sys.stderr, flush=True)
                time.sleep(60)
            self.at = time.time()


# ---- the runs ---------------------------------------------------------------------------------------------------------------
def one(what: str, engine: str, seed: int, rep: int) -> dict:
    h = HUNTS.get(what)
    r = SP.make("HHG2" if h else what, seed, engine, **({"cap": h["cap"], "tune": h["tune"]} if h else {}))
    if h:
        r.film = []
    seconds, error = h["seconds"] if h else 300.0, None
    try:
        r.run(seconds)
    except (KeyError, IndexError, TypeError, ValueError) as e:                  # a fault of the brain is a row, not the end of the batch
        error, r.seconds = repr(e), 0.0
        print(what, engine, seed, error, flush=True)
    row = {"seed": seed, "error": error}
    if error is None:
        f = r.floors()
        row |= {"seconds": r.seconds, "kills": r.kills, "exp": sum(x for _, x in r.exp_steps), "casts": len(r.casts), "targets": sum(c["target"] is not None for c in r.casts),
                "touches": len(r.touches), "hits": r.hits_taken, **{k: f[k] for k in ("stuck", "stop", "fell", "died", "late_stop", "L", "failed_twice")}, "down": r.let_go()}
        if h:
            row["exam"] = read(r, engine, OUT / "runs" / f"{what}_{engine}_{seed}" if seed <= rep * 48 + KEPT else None)
    if engine == "new":
        r.close()
    return row


def read(r, engine: str, keep: Path | None) -> dict:
    """A run read as a hunt: today's by sim_exam's own writer, the new one's by its own folder."""
    d = Path(tempfile.mkdtemp(prefix="simulated_"))
    try:
        (r.save if engine == "new" else lambda f: EX.write(r, f))(d / "hunt")
        if keep:
            keep.parent.mkdir(parents=True, exist_ok=True)
            shutil.make_archive(str(keep), "zip", d / "hunt")
        return EX.hunt(d / "hunt")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def rows(what: str, engine: str, rep: int) -> dict:
    p = OUT / f"{what}_{engine}_{rep}.jsonl"
    return {r["seed"]: r for r in map(json.loads, p.read_text(encoding="utf-8").splitlines())} if p.exists() else {}


def runs(a) -> None:
    what, engine = a.args
    n = 48 if what in HUNTS else 40
    todo = [s for s in range(a.rep * n + 1, a.rep * n + n + 1) if s not in rows(what, engine, a.rep)]
    if a.worker is None:
        t = time.time()
        P = [subprocess.Popen([sys.executable, __file__, "runs", what, engine, "--rep", str(a.rep), "--worker", str(i), str(a.procs)]) for i in range(min(a.procs, len(todo)))]
        if any([p.wait() for p in P]):
            sys.exit("a worker failed")
        print(what, engine, "rep", a.rep, ":", len(rows(what, engine, a.rep)), "rows,", round(time.time() - t), "s", flush=True)
        return
    from w_tapes import idle
    idle()
    wait = Free()
    for seed in todo[a.worker[0]::a.worker[1]]:
        wait()
        row = json.dumps(one(what, engine, seed, a.rep), default=float) + "\n"
        with open(OUT / f"{what}_{engine}_{a.rep}.jsonl", "a", encoding="utf-8") as f:
            f.write(row)


# ---- (a) --------------------------------------------------------------------------------------------------------------------
def compare(old: list, new: list) -> dict:
    out = {"runs": [len(old), len(new)]}
    for k in (*GATED, "exp"):
        a, b = (np.array([r[k] for r in q], float) for q in (old, new))
        se = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
        out[k] = {"today": round(float(a.mean()), 2), "new": round(float(b.mean()), 2), "se": round(se, 2), "z": round(float(b.mean() - a.mean()) / se, 2),
                  "min / sd / max": [[round(float(v), 1) for v in (q.min(), q.std(ddof=1), q.max())] for q in (a, b)]}
    return out


def gate_a(a) -> None:
    table, by = [], {}
    for cell in SP.CELLS:
        sets = {rep: [[r for r in rows(cell, e, rep).values() if r["error"] is None] for e in ("today", "new")] for rep in range(3)}
        sets = {k: v for k, v in sets.items() if min(map(len, v)) > 1}
        if len(sets) > 1:
            sets["all"] = [sum((v[i] for v in sets.values()), []) for i in (0, 1)]
        for rep, (old, new) in sets.items():
            r = compare(old, new)
            table.append({"cell": cell, "rep": rep, **r})
            print(f"{cell:5}{rep!s:4} n {r['runs']} " + " | ".join(f"{k} {r[k]['today']} -> {r[k]['new']} ({r[k]['new'] - r[k]['today']:+.2f} +- {r[k]['se']}, z {r[k]['z']:+.2f}"
                                                                 f"{'!' if abs(r[k]['z']) > LIMIT and k in GATED else ''})" for k in (*GATED, "exp")))
        for i, e in enumerate(("today", "new")):
            q = [r for rep in range(3) for r in rows(cell, e, rep).values()]
            print(f"      {e}: errors {sum(r['error'] is not None for r in q)}, stops {sum(r.get('stop') is not None for r in q)}, stuck {sum(bool(r.get('stuck')) for r in q)}, "
                  f"fell {sum(r.get('fell') is not None for r in q)}, a key down at the end {sum(bool(r.get('down')) for r in q)}")
        by[cell] = sets.get("all", sets.get(0))
    for k in ("touches", "hits", "kills"):                                      # the three cells together
        z = [compare(*v)[k] for v in by.values() if v]
        if len(z) == 3:
            d, se = sum(x["new"] - x["today"] for x in z), math.sqrt(sum(x["se"] ** 2 for x in z))
            print(f"{k}, the three cells together: {sum(x['today'] for x in z):.2f} -> {sum(x['new'] for x in z):.2f} a run ({d:+.2f} +- {se:.2f}, z {d / se:+.2f})")
    for k in GATED:
        print(k, "the median |z| of the repetitions, a cell:", {c: float(np.median([abs(r[k]["z"]) for r in table if r["cell"] == c and r["rep"] != "all"])) for c in SP.CELLS if by[c]})
    (OUT / "a.json").write_text(json.dumps(table, indent=1), encoding="utf-8")


# ---- (b) --------------------------------------------------------------------------------------------------------------------
def gate_b(a) -> None:
    real = {h: EX.hunt(LIVE / q["folder"]) for h, q in HUNTS.items()}
    out = {"live": real}
    for rep in range(3):
        F = {(h, e): [r["exam"] for r in rows(h, e, rep).values() if r["error"] is None] for h in HUNTS for e in ("today", "new")}
        if min(map(len, F.values())) < 40:
            continue
        print(f"repetition {rep}: runs {[len(v) for v in F.values()]}")
        for h in HUNTS:
            inside = 0
            for k in EX.KEYS:
                (lo, mid, hi), (nlo, nmid, nhi) = (EX.span(F[h, e], k) for e in ("today", "new"))
                ok = lo - 1e-9 <= nmid <= hi + 1e-9
                inside += ok
                out[f"{rep} {h} {k}"] = [[lo, mid, hi], [nlo, nmid, nhi], bool(ok)]
                print(f"  {h} {k:40s} today {mid:.3f} [{lo:.3f}-{hi:.3f}]   new {nmid:.3f} [{nlo:.3f}-{nhi:.3f}] {'inside' if ok else 'OUTSIDE'}   live {real[h][k]}")
            print(f"  {h}: {inside} of 10 medians inside today's 5-95 %")
            out[f"{rep} {h}"] = inside
        for e in ("today", "new"):
            text = EX.report(real["hunt2"], real["hunt1"], F["hunt2", e], F["hunt1", e]).splitlines()
            out[f"{rep} verdict {e}"] = [EX.verdict(real["hunt2"], real["hunt1"], F["hunt2", e]), EX.verdict(real["hunt1"], None, F["hunt1", e]), text[-2:]]
            print(f"  {e}: hunt 2 with hunt 1 as its --off: {text[-2]}\n     {text[-1]}\n     hunt 1 alone: {EX.verdict(real['hunt1'], None, F['hunt1', e])[1:]} inside")
    (OUT / "b.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")


# ---- (c) --------------------------------------------------------------------------------------------------------------------
def gate_c(a) -> None:
    import sim_clocks as CL
    out = {}
    for h in HUNTS:
        for rep in range(3):
            got = {}
            for e in ("today", "new"):
                got[e] = defaultdict(list)
                for z in [OUT / "runs" / f"{h}_{e}_{s}.zip" for s in range(rep * 48 + 1, rep * 48 + KEPT + 1)]:
                    if z.exists():
                        d = Path(tempfile.mkdtemp(prefix="simulated_"))
                        shutil.unpack_archive(z, d / "hunt")
                        CL.clocks(d / "hunt", got[e])
                        shutil.rmtree(d, ignore_errors=True)
            for k in CL.NAMES:
                x, y = got["today"][k], got["new"][k]
                if x and y:
                    q = [[round(float(v), 4) for v in np.percentile(s, (10, 50, 90))] + [len(s)] for s in (x, y)]
                    out[f"{h} {rep} {k}"] = [*q, round(q[1][1] - q[0][1], 4)]
                    print(f"{h} rep {rep} {'*' if k in CL.STOP else ' '} {k:42s} today {q[0][1]:.4f} [{q[0][0]:.3f}-{q[0][2]:.3f}] n {q[0][3]}   new {q[1][1]:.4f} [{q[1][0]:.3f}-{q[1][2]:.3f}] "
                          f"n {q[1][3]}   {q[1][1] - q[0][1]:+.4f}{'  OVER 0.02' if k in CL.STOP and abs(q[1][1] - q[0][1]) > 0.02 else ''}")
    (OUT / "clocks.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


# ---- (d) --------------------------------------------------------------------------------------------------------------------
def quiet(end: float, limit: float, looks: int) -> bool:
    """`looks` looks running under `limit` of all cores, and no live run (b_quiet.py's rule)."""
    n = 0
    while n < looks:
        if time.time() > end:
            return False
        n = n + 1 if SP.busy(3.0) < limit and not hunting() else 0
        if n < looks:
            time.sleep(10 if looks > 1 else 5)
    return True


def speed(a) -> None:
    end = time.time() + 3600 * a.hours
    if not quiet(end, 0.08, 4):
        sys.exit("never quiet: nothing measured")
    for i in range(3):
        for j, cell in enumerate(SP.CELLS):
            for engine in ("today", "new") if (i + j) % 2 == 0 else ("new", "today"):
                if not quiet(end, 0.12, 1):
                    sys.exit("time is up")
                p = subprocess.run([sys.executable, str(ROOT / "tools" / "sim" / "b_speed.py"), "plain", cell, "--seconds", "900", "--procs", "1", "--pin", "--engine", engine],
                                   capture_output=True, text=True, cwd=ROOT)
                r = json.loads(p.stdout)
                row = {"round": i, "cell": cell, "engine": engine, "at": r["at"], "load before": r["load before"], "cpu": r["cpu a run"], "load after": SP.busy(1.0)}
                print(json.dumps(row), flush=True)
                with open(OUT / "speed.jsonl", "a", encoding="utf-8") as f:
                    f.write(json.dumps(row) + "\n")


# ---- the bot watched --------------------------------------------------------------------------------------------------------
def watch(a) -> None:
    import os
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from PySide6.QtWidgets import QApplication
    app = QApplication([])
    from neuro.sim.app.window import Window
    if hunting():
        sys.exit("a live run is on")
    SP.pin()
    now = time.perf_counter
    for cell in a.args or SP.CELLS:
        who, kw = SP.CELLS[cell]
        for speed in a.at:
            win = Window(kw["map_id"], who.split("/")[-1].split("-")[0], 5, log=OUT / "play", beat=False, who="the bot", speed=speed)
            cost, late, t0 = [], [], now()
            for i in range(a.pictures):
                time.sleep(max(0.0, t0 + i / 60 - now()))
                late.append(now() - t0 - i / 60)
                b = now()
                app.processEvents()
                win.step()
                cost.append(now() - b)
            secs, q = now() - t0, np.sort(np.array(cost) * 1000)
            row = {"at": time.strftime("%Y-%m-%d %H:%M"), "cell": cell, "asked": speed, "reached": round(win.s.w.t / secs, 2), "pictures": len(q), "seconds": round(secs, 1),
                   "ms p50 / p99 / max": [round(float(v), 2) for v in (q[len(q) // 2], q[int(0.99 * len(q))], q[-1])], "over 12 ms": int((q > 12).sum()),
                   "begun late, ms p99": round(1000 * float(np.percentile(late, 99)), 2), "kills": win.s.show.kills, "stop": win.s.bot.stop}
            win.close()
            print(json.dumps(row), flush=True)
            with open(OUT / "watch.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(row) + "\n")


# ---- the new player on today's world ----------------------------------------------------------------------------------------
def equal(a) -> None:
    from w_tapes import idle

    from todays_world import Todays, differences, player_on
    idle()
    wait = Free()
    for cell in a.args or SP.CELLS:
        who, kw = SP.CELLS[cell]
        for seed in range(1, a.seeds + 1):
            wait()
            old, new = Todays(who, seed=seed, **kw), Todays(who, seed=seed, **kw)
            p = player_on(new)
            bad = differences(old, p, a.seconds)
            facts = {k: v for k, v in old.asked[-1][-1].items() if k.startswith("hits.")}
            moments = sum(x[-1] != y[-1] for x, y in zip(old.asked, old.asked[1:]))
            print(f"{cell} seed {seed}: {len(p.asked)} looks of {len(old.asked)}, {len(p.record.sent)} keys of {len(old.sent)}, {len(facts)} facts of a kill, the registry changed {moments} times: "
                  + ("THE SAME" if not bad else "DIFFERENT: " + "; ".join(bad)), flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["equal", "runs", "a", "b", "clocks", "speed", "watch"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--rep", type=int, default=0)
    ap.add_argument("--procs", type=int, default=2)
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--seconds", type=float, default=300.0)
    ap.add_argument("--hours", type=float, default=6.0)
    ap.add_argument("--at", type=float, nargs="+", default=[1.0, 16.0])
    ap.add_argument("--pictures", type=int, default=3600)
    ap.add_argument("--worker", type=int, nargs=2, default=None, help=argparse.SUPPRESS)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    {"equal": equal, "runs": runs, "a": gate_a, "b": gate_b, "clocks": gate_c, "speed": speed, "watch": watch}[a.what](a)


if __name__ == "__main__":
    main()
