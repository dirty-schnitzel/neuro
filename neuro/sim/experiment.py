"""MANY RUNS WITHOUT A WINDOW, and two settings compared (PLAN-simulator D7). A SIMULATION: nothing here reads the game or sends it a key.

    python -m neuro sim run FILE                    the run of a settings file, again to its last event (the file a run's folder holds: is it the same run?)
    python -m neuro sim run FILE --seeds 40         that setting on 40 seeds: each figure's mean, 5-95 % range
    python -m neuro sim compare A B --seeds 40      two settings on the same seeds: each figure's difference with its 95 % interval, and the runs a smaller one would need

FILE       what neuro/sim/settings.py saves: settings.json of a run's folder, or one written by hand - {"map": 10001011, "character": {"profile": "Neuralz"}, "player": {"name": "brain"}} is enough.
--seeds    how many (from 1), or from-to: 41-80. The length is the file's `seconds`, or --seconds.
WORKERS    at most 4 processes, at idle priority. BESIDE A LIVE HUNT (neuro play, serve, run, record, watch) NONE: with one on nothing starts; one that begins later makes the workers wait
           after the run they are at. --beside-a-hunt: go on with at most 2.
RESULTS    <corpus>\\work\\sim\\<name>\\: result.json (the settings, the engine's commit, what is not the real game's), runs.jsonl (a line a run, with its digest), table.csv, table.png; --keep: each
           run's folder too (runs\\<setting>_<seed>), as tools/brain/sim_exam.py reads one. The same command with the same --name goes on where it stopped, but only with the code its runs were
           made with (its commit and run.py's `code`, both in result.json): after a commit, or a change of a file that a run is made of, it needs another --name.

HOW TWO SETTINGS ARE COMPARED: seed by seed, B less A (the seeds are the same: whatever luck they share falls out), Student's 95 % interval of the mean difference. With some thirty figures in a table
one or two miss 0 by luck alone, so a row is called DIFFERENT only when it still is with all of them asked at once (Holm, 5 % for the whole table). The runs needed: for that difference to show
in 8 of 10 experiments."""
import argparse
import csv
import json
import math
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np

from ..config import corpus_root
from . import measures as M
from .run import MARK, Run, Unknown, code, commit
from .settings import Settings, Wrong
from .world import World, map_of

WORKERS, BESIDE = 4, 2
LOOK_S = 20.0                           # so often a live hunt is looked for
IDLE = 0x40 | 0x08000000                # Windows: idle priority, no console window
SURE, POWER_Z = 0.95, 1.9600 + 0.8416
SMALL = (5, 2)                          # %: the smaller differences whose runs are told
HUNTS = re.compile(r"""-m["']?\s+["']?neuro["']?\s+["']?(play|serve|run|record|watch)\b""")


# ---- one run ----------------------------------------------------------------------------------------------------------------
def one(settings: Settings, folder=None) -> dict:
    """A run and its figures. A fault of the player is a row that says so, not the end of the experiment."""
    t, r = time.process_time(), Run(settings).watch()
    if folder is not None:
        r.film = []
    row = {"seed": settings.seed, "error": None}
    try:
        r.run()
    except (KeyError, IndexError, TypeError, ValueError, ArithmeticError, AttributeError) as e:
        r.close()
        return {**row, "error": repr(e)}
    row |= {"seconds": r.seconds, "stop": r.stop, "died": r.died, "fell": r.fell, "late_stop": r.late_stop, "events": len(r.world.events), "digest": r.digest(), "marks": r.world.sheet.marks,
            "fill": r.world.fill, **r.measures()}
    if folder is not None:
        r.save(folder)
    r.close()
    return {**row, "cpu": round(time.process_time() - t, 2)}


def work() -> None:
    """A worker: a job a line in, a row a line out, until there are no more. Each row tells the code it was made with: read after the first run, when all of it is loaded."""
    loaded = None
    for line in sys.stdin:
        job = json.loads(line)
        row = one(Settings.from_dict(job["settings"]), job["folder"])
        loaded = loaded or code()
        print("ROW", json.dumps({**row, "code": loaded}, default=float), flush=True)


# ---- the guard --------------------------------------------------------------------------------------------------------------
def processes() -> dict:
    """This PC's Python programs: (its number, when it began) -> its command line; None: one that may not be read (it runs as administrator, as the live bot does, and we do not)."""
    say = ("Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | ForEach-Object { "
           "\"$($_.ProcessId)`t$(if ($_.CreationDate) { $_.CreationDate.ToString('o') })`t$(if ($_.CommandLine) { $_.CommandLine -replace '\\s+', ' ' } else { '?' })\" }")
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", say], capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=IDLE)
    if r.returncode:
        raise RuntimeError(f"cannot see which programs run, so not whether a live hunt does: {r.stderr.strip()[:300]}")
    v = [x.split("\t", 2) for x in r.stdout.splitlines() if x.strip()]
    return {(n, began): None if line.strip() == "?" else line for n, began, line in v}


def live_hunt(seen=processes) -> str | None:
    """What runs of the live bot, or None."""
    v = seen()
    hidden = {k for k, x in v.items() if x is None}
    if hidden:                                          # (a program that is just starting or ending has no command line either: a second look)
        time.sleep(0.5)
        v = seen()
        hidden &= {k for k, x in v.items() if x is None}    # (the same program both times)
    for x in v.values():
        if x is not None and (m := HUNTS.search(x)):
            return f"neuro {m[1]}"
    return "a Python program run as administrator, perhaps the live bot" if hidden else None


class HuntOn(RuntimeError):
    """A live hunt runs and nobody said to go on beside it."""


class Gate:
    """How many workers may go on; asked by each before each of its runs."""

    def __init__(self, workers: int, beside: bool, look=live_hunt, say=print):
        self.workers, self.beside, self.look, self.say = workers, beside, look, say
        self.lock, self.at, self.hunt = threading.Lock(), -math.inf, None

    def open_for(self, i: int) -> bool:
        with self.lock:
            if time.monotonic() - self.at >= LOOK_S:
                was, self.hunt = self.hunt, self.look()
                self.at = time.monotonic()
                if self.hunt != was:
                    self.say(f"{self.hunt} is on: {f'at most {BESIDE} workers' if self.beside else 'the workers wait until it is over'}" if self.hunt else "no live hunt any more: on")
        return i < (self.workers if self.hunt is None else BESIDE if self.beside else 0)

    def start(self) -> None:
        self.open_for(0)
        if self.hunt is not None and not self.beside:
            raise HuntOn(f"{self.hunt} is on: nothing started (--beside-a-hunt: go on with at most {BESIDE} workers)")


# ---- many -------------------------------------------------------------------------------------------------------------------
def play(jobs: list, done, workers: int = WORKERS, beside: bool = False, look=live_hunt, say=print, made: str | None = None) -> None:
    """jobs: [(name, Settings, folder or None)]; `done(name, row)` as each comes, in no order. `made`: the code they are asked of (run.py's `code`); a row of a worker that loaded another, because a
    file was changed before it began, is not taken, and it ends there."""
    def told(name: str, row: dict) -> None:
        its = row.pop("code", None)
        if made is not None and its != made:
            raise Wrong("A file that a run is made of was changed after this experiment began, and a worker that started later has loaded it. The runs made before are kept and go on only with the "
                        "code as it was; for an experiment with today's give another --name")
        done(name, row)
    pool([(name, f"{name}, seed {s.seed}", {"settings": s.to_dict(), "folder": None if folder is None else str(folder)}) for name, s, folder in jobs], told, "neuro.sim.experiment", None,
         workers, beside, look, say)


def pool(jobs: list, done, module: str, tree: Path | None = None, workers: int = WORKERS, beside: bool = False, look=live_hunt, say=print) -> None:
    """jobs: [(name, in words, what the worker gets)]; the workers are `module`'s own `work`, each a process of its own at idle priority: a line of JSON in, "ROW " and a line out. `tree`: the folder
    whose neuro/ they load, if not this one."""
    if not jobs:
        return
    gate = Gate(min(workers, WORKERS), beside, look, say)
    gate.start()
    jobs, lock, faults = list(reversed(jobs)), threading.Lock(), []

    def serve(i: int) -> None:
        p = None
        try:
            while True:
                while not gate.open_for(i):
                    if not jobs or faults:
                        return
                    time.sleep(1.0)
                with lock:
                    if not jobs or faults:
                        return
                    name, words, job = jobs.pop()
                if p is None:
                    p = subprocess.Popen([sys.executable, "-c", f"from {module} import work; work()"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8",
                                         cwd=tree or Path(__file__).resolve().parents[2], creationflags=IDLE, env={**os.environ, "PYTHONUTF8": "1", "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"})
                p.stdin.write(json.dumps(job, default=float) + "\n")
                p.stdin.flush()
                line = next((x for x in p.stdout if x.startswith("ROW ")), None)
                if line is None:
                    raise RuntimeError(f"a worker ended in the middle of {words}")
                with lock:
                    done(name, json.loads(line[4:]))
        except BaseException as e:                      # (told below, in the thread that asked)
            faults.append(e)
        finally:
            if p is not None:
                p.stdin.close()
                p.wait()
    T = [threading.Thread(target=serve, args=(i,), daemon=True) for i in range(min(gate.workers, len(jobs)))]
    for t in T:
        t.start()
    try:
        while any(t.is_alive() for t in T):
            for t in T:
                t.join(0.2)
    except KeyboardInterrupt:
        faults.append(KeyboardInterrupt())              # (each worker ends with the run it is at)
        raise
    if faults:
        raise faults[0]


# ---- the numbers ------------------------------------------------------------------------------------------------------------
def _beta(a: float, b: float, x: float) -> float:
    """The regularized incomplete beta function, by its continued fraction."""
    if x <= 0 or x >= 1:
        return float(x >= 1)
    if x > (a + 1) / (a + b + 2):
        return 1 - _beta(b, a, 1 - x)
    c, d = 1.0, 1 / (1 - (a + b) * x / (a + 1))
    f = d
    for m in range(1, 300):
        for q in (m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m)), -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))):
            d, c = 1 / (1 + q * d), 1 + q / c
            f *= c * d
        if abs(c * d - 1) < 1e-14:
            break
    return f * math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)) / a


def t_beyond(t: float, df: int) -> float:
    """How often Student's t is further from 0 than that, either way."""
    return _beta(df / 2, 0.5, df / (df + t * t)) if math.isfinite(t) else 0.0


def t_limit(df: int, sure: float = SURE) -> float:
    """What it stays within in that share of cases."""
    lo, hi = 0.0, 1e4
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if t_beyond(mid, df) > 1 - sure else (lo, mid)
    return hi


def spread(v) -> dict | None:
    """One setting's figure over its runs."""
    v = np.array([x for x in v if x is not None], float)
    if not len(v):
        return None
    lo, hi = np.percentile(v, [5, 95])
    return {"n": len(v), "mean": float(v.mean()), "sd": float(v.std(ddof=1)) if len(v) > 1 else None, "low": float(lo), "high": float(hi)}


def difference(a: dict, b: dict) -> dict | None:
    """{seed: figure} of each -> B less A over the seeds both have."""
    d = np.array([b[s] - a[s] for s in sorted(set(a) & set(b)) if a[s] is not None and b[s] is not None], float)
    base = [a[s] for s in a if s in b and a[s] is not None and b[s] is not None]
    if len(d) < 2:
        return None
    mean, sd = float(d.mean()), float(d.std(ddof=1))
    se = sd / math.sqrt(len(d))
    half, at = t_limit(len(d) - 1) * se, abs(float(np.mean(base)))
    # (sd of a rounding error: the same number in every pair)
    p = (1.0 if abs(mean) < 1e-12 else 0.0) if se <= 1e-12 * max(1.0, abs(mean)) else t_beyond(mean / se, len(d) - 1)
    return {"n": len(d), "mean": mean, "low": mean - half, "high": mean + half, "p": p, "of": [100 * v / at for v in (mean, mean - half, mean + half)] if at else None,
            "runs": {k: max(2, math.ceil((POWER_Z * sd / (at * k / 100)) ** 2)) for k in SMALL} if at else None, "different": False}


def table(rows: list, names: list) -> dict:
    """rows: {"setting", "seed", "figures", "by"} -> {(group, figure): {"each": [spread ...], "difference": ...}}; the group None: measures.FIGURES."""
    rows, out = [r for r in rows if r["error"] is None], {}
    order = lambda q: (q[0].split(", by ")[-1], q[0], *((0, int(n)) if (n := q[1].split("/")[0]).isdigit() else (1, 0)), q[1])                 # noqa: E731
    keys = [(None, k) for k in M.FIGURES] + sorted({(g, k) for r in rows for g, v in r["by"].items() for k in v}, key=order)
    for g, k in keys:
        per = [{r["seed"]: r["figures"][k] if g is None else r["by"].get(g, {}).get(k, 0.0) for r in rows if r["setting"] == name} for name in names]
        out[g, k] = {"each": [spread(v.values()) for v in per], "difference": difference(*per) if len(names) == 2 else None}
    asked = sorted((q["difference"]["p"], k) for (g, k), q in out.items() if g is None and q["difference"])
    for i, (p, k) in enumerate(asked):                  # Holm: the smallest against 5 % / all of them, the next against 5 % / the rest ...; the first that fails ends it
        if p > (1 - SURE) / (len(asked) - i):
            break
        out[None, k]["difference"]["different"] = True
    return out


# ---- as text, CSV and a picture ---------------------------------------------------------------------------------------------
def _n(v, places: int, sign: bool = False) -> str:
    return "-" if v is None else f"{v:{'+' if sign else ''},.{places}f}"


def shown(t: dict, names: list) -> tuple:
    """-> (the head, the rows as texts); a row of one text is a heading."""
    two, group, out = len(names) == 2, None, []
    head = ["", *[f"{n}  [5-95 %]" if two else "mean  [5-95 %]" for n in names], *(["B - A  [95 %]", "in % of A", *[f"runs for {k} %" for k in SMALL], ""] if two else ["sd", "runs"])]
    for (g, k), q in t.items():
        if not any(q["each"]):
            if g is None:
                out.append([k, *["-"] * (len(head) - 1 - two), *([""] if two else [])])
            continue
        if g != group:
            group = g
            out.append([g])
        p, d = M.FIGURES[k] if g is None else 1 if g.startswith("potions") or "%" in g else 0, q["difference"]
        row = [k, *["-" if e is None else f"{_n(e['mean'], p)}  [{_n(e['low'], p)}-{_n(e['high'], p)}]" for e in q["each"]]]
        if not two:
            e = q["each"][0]
            row += [_n(e["sd"], p), str(e["n"])]
        elif d is None:
            row += ["-"] * (2 + len(SMALL)) + [""]
        else:
            row += [f"{_n(d['mean'], p, True)}  [{_n(d['low'], p, True)}, {_n(d['high'], p, True)}]", "-" if d["of"] is None else f"{d['of'][0]:+.1f}  [{d['of'][1]:+.1f}, {d['of'][2]:+.1f}]",
                    *(["-"] * len(SMALL) if d["runs"] is None else [f"{d['runs'][k]:,}" for k in SMALL]), "DIFFERENT" if d["different"] else ""]
        out.append(row)
    return head, out


def lines(head: list, rows: list) -> list:
    wide = [max(len(r[i]) for r in [head, *rows] if len(r) > 1) for i in range(len(head))]
    return ["  ".join([r[0].ljust(wide[0]), *(c.rjust(w) for c, w in zip(r[1:], wide[1:]))]).rstrip() if len(r) > 1 else f"--- {r[0]}" for r in [head, *rows]]


def flat(d: dict, at: str = "") -> dict:
    return {k: v for a, b in d.items() for k, v in (flat(b, f"{at}{a}.").items() if isinstance(b, dict) else [(f"{at}{a}", b)])}


def apart(a: Settings, b: Settings) -> list:
    """What B has other than A, in the settings' own names."""
    x, y = ({k: v for k, v in flat(s.to_dict()).items() if not (k.startswith("mobs.kinds.") and v == 1.0)} for s in (a, b))          # (a kind's factor of 1 is none)
    return [f"{k}: {json.dumps(x.get(k))} -> {json.dumps(y.get(k))}" for k in sorted({*x, *y}) if x.get(k) != y.get(k) and k not in ("engine", "seed")]


def notes(result: dict, rows: list) -> list:
    """[(what a reader has to know before the numbers, is it a warning)]"""
    out, sides = [], result["settings"]
    for name, s in sides.items():
        mine, q = [r for r in rows if r["setting"] == name], Settings.from_dict(s)
        good = [r for r in mine if r["error"] is None]
        fill = good[0]["fill"] if good else q.fill
        out.append((f"{name + ': ' if len(sides) > 1 else ''}{q.character.profile} on {map_of(q.map).graph.name or q.map} ({q.map}), up to {fill} mobs, player {q.player.name}{f' {json.dumps(q.player.options)}' if q.player.options else ''}; "
                    f"{len(mine)} runs of {q.seconds:g} s, seeds {result['seeds'][0]} to {result['seeds'][-1]}", False))
        if q.changed():
            out.append((f"{name + ': ' if len(sides) > 1 else ''}NOT THE REAL GAME'S: {'; '.join(q.changed())}", True))
        if good and good[0]["marks"]:
            out.append((f"{name + ': ' if len(sides) > 1 else ''}of the character: {'; '.join(good[0]['marks'])}", False))
        for what, n in (("died, and the run ended there", sum(r["died"] is not None for r in good)), ("were ended by the bot itself", sum(r["stop"] is not None and not r.get("late_stop") for r in good)),
                        ("were ended by the card's lateness, as a live hunt is (two jumps that showed no take-off, or a delay out of its band)", sum(bool(r.get("late_stop")) for r in good)),
                        ("fell out of the map", sum(r["fell"] is not None for r in good)), ("broke off with a fault of the player and are not counted", len(mine) - len(good))):
            if n:
                out.append((f"{name + ': ' if len(sides) > 1 else ''}{n} of {len(mine)} runs {what}", True))
    if result["apart"] is not None:
        out.append((f"B has: {'; '.join(result['apart']) or 'nothing other than A'}", False))
    out.append((f"SIMULATION, neuro/sim {result['engine'] or 'of no known commit'}", False))
    return out


def tell(result: dict, rows: list, folder: Path) -> str:
    """The result written into its folder, and as text."""
    names = list(result["settings"])
    t = table(rows, names)
    head, body = shown(t, names)
    said = notes(result, rows)
    (folder / "result.json").write_text(json.dumps({**result, "table": [{"group": g, "figure": k, **q} for (g, k), q in t.items()]}, indent=1) + "\n", encoding="utf-8", newline="\n")
    with open(folder / "table.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        for text, _ in said:
            w.writerow([f"# {text}"])
        w.writerow(["group", "figure", *[f"{n} {x}" for n in names for x in ("runs", "mean", "sd", "5 %", "95 %")],
                    *(["difference", "95 % from", "95 % to", "in % of A", "p", "different", *[f"runs for {k} %" for k in SMALL]] if len(names) == 2 else [])])
        for (g, k), q in t.items():
            d = q["difference"]
            w.writerow([g or "", k, *[x for e in q["each"] for x in ([""] * 5 if e is None else [e["n"], e["mean"], "" if e["sd"] is None else e["sd"], e["low"], e["high"]])],
                        *([] if len(names) < 2 else [""] * (6 + len(SMALL)) if d is None else
                          [d["mean"], d["low"], d["high"], d["of"][0] if d["of"] else "", d["p"], d["different"], *(d["runs"].values() if d["runs"] else [""] * len(SMALL))])])
    from .draw import chart, table as sheet
    sheet.save(folder / "table.png", result["name"], said, head, body)
    chart.save(folder / "chart.png", result["name"], said, rows, t, names, M.FIGURES)
    out = [x for x, _ in said] + [""] + lines(head, body)
    if len(names) == 2:
        found = [k for (g, k), q in t.items() if q["difference"] and q["difference"]["different"]]
        out += ["", f"DIFFERENT with all the figures asked at once: {', '.join(found) if found else 'none'}"]
    return "\n".join(out)


# ---- the commands -----------------------------------------------------------------------------------------------------------
def seeds_of(text: str) -> list:
    m = re.fullmatch(r"(\d+)(?:-(\d+))?", text)
    v = [] if m is None else list(range(int(m[1]), int(m[2]) + 1)) if m[2] else list(range(1, int(m[1]) + 1))
    if not v:
        raise argparse.ArgumentTypeError(f"{text!r}: how many seeds, or from-to (41-80)")
    return v


def fit(s: Settings) -> None:
    """Can these settings be played by himself? Said here, before any worker starts."""
    World(s)
    if s.player.name != "brain":
        raise Unknown(f"player.name = {s.player.name!r}: only \"brain\" plays by himself")
    from .players.brain import Options
    Options.of(s.player.options).config()


def _goes_on(old: dict, now: str) -> None:
    """More runs beside those `old` has, of the same commit: only of the same code. One of before 2026-12-28 holds none: a clean commit says what it was, any other state is not known any more."""
    if old.get("code") is not None:
        if old["code"] != now:
            raise Wrong(f"The experiment {old['name']!r} cannot go on: a file that a run is made of was changed since, without a commit, and runs of two engines in one table compare nothing. "
                        "Its runs stay as they are; give this one another --name")
    elif old["engine"] is None or old["engine"].endswith("-dirty"):
        raise Wrong(f"The experiment {old['name']!r} cannot go on: its runs were made with {'changes that are in no commit' if old['engine'] else 'the code of no known commit'}, and whether today's code is "
                    "the same cannot be known. Its runs stay as they are; give this one another --name")


def experiment(settings: dict, seeds: list, folder: Path, workers: int = WORKERS, beside: bool = False, keep: bool = False, look=live_hunt, say=print) -> tuple:
    """settings: {name: Settings}, one or two; -> (the result, its rows). What the folder holds already of the same experiment is not run again."""
    for s in settings.values():
        fit(s)
    result = {"name": folder.name, "simulated": True, "settings": {k: {**s.to_dict(), "engine": commit()} for k, s in settings.items()}, "engine": commit(), "code": code(),
              "changed": {k: s.changed() for k, s in settings.items()}, "seeds": seeds, "apart": apart(*settings.values()) if len(settings) == 2 else None}
    rows, there, log, old = [], folder / "result.json", folder / "runs.jsonl", None
    if there.exists():
        old = json.loads(there.read_text(encoding="utf-8"))
        if (old["settings"], old["engine"]) != (json.loads(json.dumps(result["settings"])), result["engine"]):
            raise Wrong(f"{folder} holds another experiment (its settings or its engine): give this one another --name")
        rows = [r for r in map(json.loads, log.read_text(encoding="utf-8").splitlines()) if r["seed"] in seeds] if log.exists() else []
    folder.mkdir(parents=True, exist_ok=True)
    have = {(r["setting"], r["seed"]) for r in rows}
    jobs = [(k, Settings.from_dict({**s.to_dict(), "seed": n}), folder / "runs" / f"{k}_{n}" if keep else None) for n in seeds for k, s in settings.items() if (k, n) not in have]
    if old is not None:
        if jobs:
            _goes_on(old, result["code"])
        else:
            result["code"] = old.get("code")            # (nothing is run: what it is told of is the code it was made with, or that nobody knows it)
    if not there.exists():
        Gate(1, beside, look, say).start()              # (nothing is written when nothing may start)
        there.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
    n, t0 = len(jobs), time.time()

    def done(name: str, row: dict) -> None:
        rows.append({"setting": name, **row})
        with open(log, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(rows[-1]) + "\n")
        k = len(rows) - len(have)
        if n > 4 and (k % max(1, n // 10) == 0 or k == n):
            say(f"{k} of {n} runs, {time.time() - t0:.0f} s")
    play(jobs, done, workers, beside, look, say, result["code"])
    order = list(settings)
    return result, sorted(rows, key=lambda r: (r["seed"], order.index(r["setting"])))


def same_run(file: Path, row: dict) -> str | None:
    """Beside a run's own settings file lies its MARK: is this that run?"""
    p = file.parent / MARK
    if not p.exists():
        return None
    old = json.loads(p.read_text(encoding="utf-8"))
    if "digest" not in old:
        return None
    if old["digest"] == row["digest"]:
        return f"THE SAME RUN as {file.parent}, to the last of its {row['events']} events"
    return (f"NOT THE SAME RUN as {file.parent}: {row['events']} events, there {old['events']}"
            + (f"; the engine then was {old['engine']}, now {commit()}" if old["engine"] != commit() else "") + (f"; it ended at {old['seconds']:g} s, this one at {row['seconds']:g} s" if old["seconds"] != row["seconds"] else ""))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m neuro sim", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    for what, files, text in (("run", ["FILE"], "one setting, on one seed or many"), ("compare", ["A", "B"], "two settings on the same seeds")):
        p = sub.add_parser(what, help=text, description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
        for f in files:
            p.add_argument(f, type=Path)
        p.add_argument("--seeds", type=seeds_of, default=None if what == "run" else list(range(1, 41)), help="how many, or from-to" + ("; left out: the file's own seed" if what == "run" else " (40)"))
        p.add_argument("--seconds", type=float, default=None, help="how long a run is (left out: as the file says)")
        p.add_argument("--workers", type=int, choices=range(1, WORKERS + 1), default=WORKERS)
        p.add_argument("--beside-a-hunt", action="store_true", help=f"also while a live hunt runs, with at most {BESIDE} workers")
        p.add_argument("--name", default=None, help="the result's folder")
        p.add_argument("--keep", action="store_true", help="each run's folder too")
    a = ap.parse_args(argv)
    try:
        files = [a.FILE] if a.what == "run" else [a.A, a.B]
        s = [Settings.load(f) for f in files]
        for q in s:
            q.seconds = q.seconds if a.seconds is None else a.seconds
        if len({q.seconds for q in s}) > 1:
            raise Wrong(f"A runs {s[0].seconds:g} s and B {s[1].seconds:g} s: say --seconds, the same for both")
        folder = corpus_root() / "work" / "sim" / (a.name or f"{'_'.join(f.parent.name if f.stem == 'settings' else f.stem for f in files)}_{time.strftime('%Y%m%d_%H%M%S')}")
        settings = {files[0].stem: s[0]} if a.what == "run" else dict(zip("AB", s))
        result, rows = experiment(settings, a.seeds or [s[0].seed], folder, a.workers, a.beside_a_hunt, a.keep)
    except (ValueError, HuntOn, OSError) as e:          # (what cannot be played is said by who refuses it: settings, sheet, the brain's options)
        print(e, file=sys.stderr)
        return 1
    print(tell(result, rows, folder))
    print(f"\n{folder}")
    good = [r for r in rows if r["error"] is None]
    if a.what == "run" and len(rows) == 1 and good:
        said = same_run(files[0], good[0])
        print(said or f"digest {good[0]['digest']}")
        return int(bool(said) and said.startswith("NOT"))
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
