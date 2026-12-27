"""PLAN-simulator STEP 6'S GATE: the figures counted twice, runs repeated from their files, a planted change found and nothing found without one, the time of 48 runs beside sim_forecast.py's.
No game, no GPU. Workers at idle priority, at most --workers (4), 2 while a live hunt runs (the experiments' own guard, told to go on beside one). Outputs: simulator-plan/s6/ (its own bank).

    python tools/sim/s6_gate.py settings            the settings files of the cells, and gate (c)'s two changes -> s6/settings/
    python tools/sim/s6_gate.py a                   gate (a): one run a cell, the figures of measures.py beside s6_count.py's and, for its ten, sim_exam.py's own reading -> s6/a.json
    python tools/sim/s6_gate.py b                   gate (b): ten runs kept by `neuro sim run --keep`, each repeated by `neuro sim run <its folder>/settings.json` in a new process -> s6/b.txt
    python tools/sim/s6_gate.py c                   gate (c): its 1,200 runs (the ones there are kept), then the twenty experiments -> s6/c/, s6/c.json
    python tools/sim/s6_gate.py d                   gate (d): 48 runs of 900 s by `neuro sim run` and by sim_forecast.py, 4 workers each, turn about, twice -> s6/d.jsonl
    python tools/sim/s6_gate.py speed               the speed gate: b_speed.py plain, both engines turn about, three times a cell -> s6/speed.jsonl

GATE (a) AGREES, written before it was run: every count the same number (1 part in a million); a figure made of the looks within 1 part in 1,000 or 0.01 (a key's time is stored to 0.0001 s, so a
look may fall to its other side; the exam rounds to four places).

GATE (c), THE RULE, written on 2026-12-27 before any of its runs. An experiment = 40 seeds of 600 s, A and B on the same seeds, by experiment.table (what `neuro sim compare` prints). Ten of each
sort: 4 on HHG2, 3 on L1, 3 on AT4, each with seeds of its own.
  planted   B's mobs have more HP, each kind so much more that it takes 10 % more casts by the damage calculation (no simulated run is used to set it). FOUND: "casts a kill" is called DIFFERENT and is
            higher in B, AND the 95 % interval of EXP an hour lies under 0 as a whole. Needed: 9 of 10.
  nothing   B's picture comes 0.1 ms later: every run goes another way from its first seconds on, and nothing a player could gain or lose is changed (40 ms more cost 2.3 %, evidence A).
            NOTHING FOUND: not one of the figures is called DIFFERENT. Needed: 9 of 10. Reported beside it: how often the plain interval of EXP an hour misses 0.
WHY 600 s AND 40: a run's EXP scatters by 5.0 / 6.6 / 5.9 % (step 5's last rows, 36 runs a cell), so an experiment's error is 1.1-1.5 %; evidence A has 10 % more casts a kill at -6.3 %: 4 to 5 errors.
ONE POOL: A's runs of an experiment serve the planted and the nothing of the same number; ten planted ones share no run with each other, nor do ten of the others: 3 x 400 runs instead of 1,600."""
import argparse
import ctypes
import json
import os
import random
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\s6")
os.environ["MAPLE_CORPUS"] = str(OUT / "corpus")                                # (what `neuro sim` and sim_forecast.py write goes there, not into the bank)
sys.path[:0] = [str(HERE), str(ROOT / "tools" / "brain"), str(ROOT / "tests"), str(ROOT)]
from neuro.sim import experiment as X  # noqa: E402
from neuro.sim.settings import Character, Factors, Mobs, Player, Settings  # noqa: E402

BUFFS = ["Haste", "Claw Booster"]
CELLS = {"HHG2": dict(map=10001011, character=Character("Neuralz"), fill=13), "L1": dict(map=10003061, character=Character("recorded/Beeperz-2026-12-22", buffs=BUFFS)),
         "AT4": dict(map=10005063, character=Character("recorded/Beeperz-2026-12-22", buffs=BUFFS))}
PLAN = ["HHG2"] * 4 + ["L1"] * 3 + ["AT4"] * 3
SEEDS, LONG = 40, 600.0


def settings(cell: str, options=None, **kw) -> Settings:
    return Settings(**{**CELLS[cell], "player": Player("brain", options or {}), **kw})


def idle() -> None:
    k = ctypes.windll.kernel32
    k.GetCurrentProcess.restype = ctypes.c_void_p
    k.SetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()), 0x40)


# ---- (c)'s two changes ------------------------------------------------------------------------------------------------------
def harder(s: Settings, more: float = 1.10) -> dict:
    """{kind: Factors}: the HP at which its kills take that many times the casts, by the sheet's own blows; nothing simulated."""
    from neuro.sim.sheet import Sheet
    from neuro.sim.world import map_of
    sheet, out = Sheet(s.character.profile, s.character.changes, s.character.buffs), {}

    def casts(kind: int, x: float) -> float:
        r, n, hp = random.Random(f"{kind}"), 0, sheet.mob_hp(kind, x)
        for _ in range(6000):
            left = hp
            while left > 0:
                left -= sum(v or 0 for v, _ in sheet.blows(kind, sheet.stars[0], r))
                n += 1
        return n / 6000
    for kind in map_of(s.map).files:
        base, lo, hi = casts(kind, 1.0), 1.0, 4.0
        for _ in range(18):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if casts(kind, mid) < more * base else (lo, mid)
        x = min((lo, hi), key=lambda q: abs(casts(kind, q) / base - more))      # (a mob's HP are a whole number: of the two beside it the nearer)
        out[kind] = Factors(hp=round(x, 5))
        print(f"   kind {kind}: {base:.3f} casts a kill, HP x {x:.5f} -> {casts(kind, round(x, 5)) / base:.3f} times as many", flush=True)
    return out


def write(a) -> None:
    (OUT / "settings").mkdir(parents=True, exist_ok=True)
    for cell in CELLS:
        print(cell, flush=True)
        s = settings(cell, seconds=LONG)
        s.save(OUT / "settings" / f"{cell}.json")
        settings(cell, seconds=LONG, mobs=Mobs(kinds=harder(s))).save(OUT / "settings" / f"{cell}_planted.json")
        q = settings(cell, seconds=LONG)
        q.delays.picture = 0.0401
        q.save(OUT / "settings" / f"{cell}_nothing.json")


# ---- (a) --------------------------------------------------------------------------------------------------------------------
def gate_a(a) -> None:
    import s6_count
    import sim_exam as EX
    idle()
    out, looks = {}, ("%", "minute", "visit", "alive", "view", "px a kill", "last kill", "after it")
    own = {"casts a kill": "casts a kill", **s6_count.EXAM, EX.A: "already walking at the last kill", EX.B: "still there 1 s after it"}
    runs = {"HHG2": settings("HHG2", {"buffs": True}, seconds=900.0, seed=2001), "L1": Settings(10003061, Character("Beeperz"), seconds=900.0, seed=2002, player=Player("brain", {"buffs": True, "rests": True})),
            "AT4": settings("AT4", seconds=900.0, seed=2003)}
    for cell, s in runs.items():
        row = X.one(s, OUT / "a" / cell)
        two, exam, off = s6_count.count(OUT / "a" / cell), EX.hunt(OUT / "a" / cell), []
        f, g = row["figures"], two["figures"]
        for k, v in f.items():
            w = g.get(k)
            made_of_looks = any(x in k for x in looks) and not k.startswith(("casts", "hits", "spawn"))
            same = v is None and w is None or v is not None and w is not None and abs(v - w) <= max(1e-6 * abs(v), 1e-9 if not made_of_looks else max(1e-3 * abs(v), 0.01))
            off += [] if same else [k]
            print(f"   {k:45s}{v if v is None else round(v, 4)!s:>14}{w if w is None else round(w, 4)!s:>14}  {'' if same else 'NOT THE SAME'}")
        floors = {}
        for node, v in two["by"]["node"].items():                               # (a ground's nodes together, as the exam's places have them)
            name = next((n for n in row["by"]["kills an hour, by floor"] if str(node) in n.split("/")), f"no {node}")
            floors[name] = floors.get(name, 0) + v
        by = {"kills by kind": (dict(enumerate(sorted(row["by"]["kills an hour, by kind"].values()))), dict(enumerate(sorted(two["by"]["kind"].values())))),
              "kills by floor": (row["by"]["kills an hour, by floor"], floors),
              "potions": (row["by"].get("potions an hour, by item", {}), two["by"]["item"]), "buffs": (row["by"].get("a buff's share of the time, %", {}), two["by"]["buff"])}
        off += [k for k, (x, y) in by.items() if x.keys() != y.keys() or any(abs(x[q] - y[q]) > 1e-6 * abs(x[q]) for q in x)]
        out[cell] = {"figures": f, "count": g, "off": off, "hours": [row["hours"], two["hours"]], "rests": [row["rests"], two["rests"]], "exam": {k: exam[k] for k in EX.KEYS}, "s left out": exam["s left out"]}
        print(f"{cell}: {len(f)} figures and {len(by)} tables, not the same: {off or 'none'}; rests {row['rests']} / {two['rests']}, hunting {3600 * row['hours']:.1f} / {3600 * two['hours']:.1f} s; "
              f"{row['events']} events, {len(row['by'])} tables, died {row['died']}, stop {row['stop']}")
        print("   the exam's own reading of that folder (the tracker's place, the late picture): " + ", ".join(f"{b} {exam[x]} / {f[b]:.4g}" for x, b in own.items() if exam.get(x) is not None and f[b] is not None)
              + f"; its rests {exam['s left out']} s, ours {900 - 3600 * row['hours']:.1f}\n", flush=True)
    (OUT / "a.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")


# ---- (b) --------------------------------------------------------------------------------------------------------------------
def neuro(*args) -> str:
    r = subprocess.run([sys.executable, "-m", "neuro", "sim", *map(str, args)], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"}, creationflags=0x40)
    return r.stdout + r.stderr


def gate_b(a) -> None:
    said, name = [], time.strftime("b_%H%M%S")
    runs = [(c, o, s) for s, (c, o) in enumerate([("HHG2", {}), ("L1", {}), ("AT4", {}), ("HHG2", {"buffs": True, "rests": True}), ("L1", {"buffs": True}), ("AT4", {"buffs": True, "rests": True}),
                                                  ("HHG2", {"marks": [16, 58]}), ("L1", {"likeness": 0.5}), ("AT4", {"humanize": False}), ("HHG2", {"tune": {"utility.walk_on": False}})], 3001)]
    for i, (cell, options, seed) in enumerate(runs):
        kw = {"character": Character("Beeperz")} if options.get("buffs") and cell != "HHG2" else {}
        f = OUT / "settings" / f"b{i}.json"
        settings(cell, options, seconds=600.0, seed=seed, **kw).save(f)
        neuro("run", f, "--keep", "--name", f"{name}_{i}", "--beside-a-hunt")
        d = OUT / "corpus" / "work" / "sim" / f"{name}_{i}" / "runs" / f"b{i}_{seed}"
        text = neuro("run", d / "settings.json", "--name", f"{name}_{i}_again", "--beside-a-hunt")
        said.append(f"{cell} {options} seed {seed}: {next((x for x in text.splitlines() if 'SAME RUN' in x), text[-300:])}")
        print(said[-1], flush=True)
    said.append(f"{sum('THE SAME RUN' in x and 'NOT THE' not in x for x in said)} of {len(runs)} the same")
    print(said[-1])
    (OUT / "b.txt").write_text("\n".join(said) + "\n", encoding="utf-8")


# ---- (c) --------------------------------------------------------------------------------------------------------------------
def gate_c(a) -> None:
    (OUT / "c").mkdir(exist_ok=True)
    log = OUT / "c" / "runs.jsonl"
    rows = {(r["setting"], r["seed"]): r for r in map(json.loads, log.read_text(encoding="utf-8").splitlines())} if log.exists() else {}
    jobs = []
    for i, cell in enumerate(PLAN):
        for n in range(i * SEEDS + 1, (i + 1) * SEEDS + 1):
            for what in ("", "_planted", "_nothing"):
                if (cell + what, 5000 + n) not in rows:
                    s = Settings.load(OUT / "settings" / f"{cell}{what}.json")
                    s.seed = 5000 + n
                    jobs.append((cell + what, s, None))
    print(len(rows), "runs are there,", len(jobs), "to go; engine", X.commit(), flush=True)
    t0, n = time.time(), [0]

    def done(name, row):
        rows[name, row["seed"]] = row = {"setting": name, "engine": X.commit(), **row}
        n[0] += 1
        with open(log, "a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
        if n[0] % 20 == 0:
            print(f"{n[0]} of {len(jobs)}, {time.time() - t0:.0f} s", flush=True)
    X.play(jobs, done, a.workers, beside=True, say=lambda s: print(s, flush=True))
    out, good = [], {"planted": 0, "nothing": 0}
    print("engines", {r["engine"] for r in rows.values()}, "faults", [(k, r["error"]) for k, r in rows.items() if r["error"]], "died", sum(r.get("died") is not None for r in rows.values()),
          "stopped", [(k, r["stop"]) for k, r in rows.items() if r.get("stop")])
    for what in good:
        for i, cell in enumerate(PLAN):
            seeds = [5000 + n for n in range(i * SEEDS + 1, (i + 1) * SEEDS + 1)]
            t = X.table([{**rows[cell + w, n], "setting": k} for n in seeds for k, w in (("A", ""), ("B", f"_{what}"))], ["A", "B"])
            c, e, k = (t[None, q]["difference"] for q in ("casts a kill", "EXP an hour", "kills an hour"))
            called = [q for (g, q), v in t.items() if g is None and v["difference"] and v["difference"]["different"]]
            ok = "casts a kill" in called and c["mean"] > 0 and e["high"] < 0 if what == "planted" else not called
            good[what] += ok
            out.append({"what": what, "cell": cell, "seeds": [seeds[0], seeds[-1]], "ok": bool(ok), "casts a kill": c, "EXP an hour": e, "kills an hour": k, "different": called,
                        "intervals that miss 0": sum(v["difference"]["low"] > 0 or v["difference"]["high"] < 0 for (g, _), v in t.items() if g is None and v["difference"])})
            say = lambda d: f"{d['of'][0]:+.1f} % [{d['of'][1]:+.1f}, {d['of'][2]:+.1f}]"                              # noqa: E731
            print(f"{what:8s}{cell:5s} seeds {seeds[0]}-{seeds[-1]}: casts a kill {say(c)} | EXP an hour {say(e)} | kills {say(k)} | n {c['n']} | DIFFERENT: {', '.join(called) or 'none'} "
                  f"| plain intervals that miss 0: {out[-1]['intervals that miss 0']} -> {'as it must be' if ok else 'NOT'}")
    print(f"planted found in {good['planted']} of 10; nothing found in {good['nothing']} of 10; the plain EXP interval misses 0 with nothing planted in "
          f"{sum(x['what'] == 'nothing' and (x['EXP an hour']['low'] > 0 or x['EXP an hour']['high'] < 0) for x in out)} of 10")
    (OUT / "c.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


# ---- (d) --------------------------------------------------------------------------------------------------------------------
def gate_d(a) -> None:
    import b_speed as SP
    if X.live_hunt():
        sys.exit("a live hunt is on: no speed is measured")
    f = OUT / "settings" / "d.json"
    settings("HHG2", seconds=900.0).save(f)
    for i, who in enumerate(("ours", "forecast", "forecast", "ours")):
        load, t = SP.busy(2.0), time.time()
        if who == "ours":
            text = neuro("run", f, "--seeds", "48", "--workers", "4", "--name", f"d_{time.strftime('%H%M%S')}", *(["--keep"] if a.keep else []))
        else:
            r = subprocess.run([sys.executable, str(ROOT / "tools" / "brain" / "sim_forecast.py"), "s6_d", "--procs", "4", "--cap", "13", "--seconds", "900", "--seeds", "48"], cwd=ROOT, capture_output=True,
                               text=True, encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"})
            text = r.stdout + r.stderr
        took = round(time.time() - t, 1)
        row = {"round": i // 2, "who": who, "kept": a.keep, "s": took, "load before": load, "load after": SP.busy(2.0), "a live hunt after": X.live_hunt(), "said": re.sub(r"\s+", " ", text)[:300]}
        print(json.dumps(row), flush=True)
        with open(OUT / "d.jsonl", "a", encoding="utf-8") as g:
            g.write(json.dumps(row) + "\n")


def speed(a) -> None:
    import s3_gate
    s3_gate.OUT = OUT
    s3_gate.speed(a)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=["settings", "a", "b", "c", "d", "speed"])
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--keep", action="store_true", help="(d): with each run's folder")
    q = p.parse_args()
    {"settings": write, "a": gate_a, "b": gate_b, "c": gate_c, "d": gate_d, "speed": speed}[q.what](q)
