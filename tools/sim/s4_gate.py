"""PLAN-simulator STEP 4'S GATE: the character calculated (neuro/sim/sheet.py) against the numbers read off the recordings. No game, no GPU. Outputs: simulator-plan/s4/.

    python tools/sim/s4_gate.py data              the recordings' numbers -> neuro/sim/data/sim_seen.json (counts only: 7,180 stars, the casts a kill, 1,371 touches; no picture)
    python tools/sim/s4_gate.py a                 gate (a): the mean hit, the criticals' share, the casts a kill, each recording with the client's numbers of its day
    python tools/sim/s4_gate.py b                 gate (b): what mobs do to us, HP and MP
    python tools/sim/s4_gate.py runs CELL WHAT [--seeds 24] [--seconds 600] [--procs 1]      gate (c): the bot's runs -> s4/CELL_WHAT.jsonl
          WHAT: old (the engine with the rules it had: old_rules.py), damage (the stars calculated, the touches as they were), touches (the other way), new (both)
    python tools/sim/s4_gate.py c                 ... their table: kills and EXP an hour, touches a kill, casts a kill
    python tools/sim/s4_gate.py speed             the speed gate, both engines turn about, three times a cell -> s4/speed.jsonl

WHAT THE NUMBERS REST ON. Nothing is fitted: the formulas are meowdb's, the points and the gear the user's, the items' numbers the client's. Two things WERE chosen on these recordings:
which whole number the game shows (the nearest: n_round.py), and that Claw Mastery's `x` counts as Attack Power (n_check.py). The stars were named by the likelihood first, by the user after."""
import argparse
import csv
import json
import math
import pickle
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT)]
from neuro.gamedata import load_skills  # noqa: E402
from neuro.sim.exam import FROM, SETS, WHO, our_hits as gate_a, their_hits as gate_b, wilson  # noqa: E402,F401 (s5b_gate.py asks for two of them here)
from neuro.sim.sheet import DATA  # noqa: E402

PLAN = Path(r"F:\dev\maple-corpus\work\simulator-plan")
OUT, SEEN = PLAN / "s4", DATA / "sim_seen.json"
BEFORE_THE_PATCH = ("M1", "M2", "M3")
CELLS, WHATS = ("HHG2", "L1", "AT4"), ("old", "damage", "touches", "new")


# ---- the recordings' numbers ------------------------------------------------------------------------------------------------
def data(a) -> None:
    from n_check import KIND_ID, S2
    name = {v: k for k, v in KIND_ID.items()}
    stars, casts, touches = {}, {}, {}
    rows = list(csv.DictReader(open(PLAN / "n" / "stars.csv", encoding="utf-8")))
    part = lambda cap, t: f"REF, level {33 if float(t) < FROM['REF, level 34'] else 34}" if cap == "REF" else cap                   # noqa: E731
    for r in rows:
        if r["clean"] == "1" and r["number"].isdigit() and r["kind"] in KIND_ID:
            q = stars.setdefault(part(r["capture"], r["cast_t"]), {}).setdefault(str(KIND_ID[r["kind"]]), {"normal": Counter(), "critical": Counter()})
            q["critical" if r["critical"] == "1" else "normal"][int(r["number"])] += 1
    for cap in {q[0] for q in SETS.values()}:                                   # the recorded chains, n_check.py's rule: kills with a sure cast, the casts that hit
        d = pickle.loads((S2 / f"casts_{cap}.pkl").read_bytes())
        for k in d["kills"]:
            hits = sum(not d["casts"][i]["dry"] for i in k.get("chain") or ())
            kind = int(k.get("kind") or k.get("ekind") or 0)
            if (k.get("sure") or 0) >= 1 and hits and kind in name:
                casts.setdefault(part(cap, k.get("t", 0)), {}).setdefault(str(kind), Counter())[hits] += 1
    for r in json.loads((PLAN / "t" / "hits.json").read_text(encoding="utf-8")):        # t_hits.py's two rules: the damage, and hit or MISS
        if not isinstance(r["kind"], int):
            continue
        q = touches.setdefault(r["who"], {}).setdefault(str(r["kind"]), {"damage": Counter(), "hit": 0, "miss": 0, "hit before the patch": 0, "miss before the patch": 0})
        if r["what"] == "hit" and r["s"] not in ("A1", "A2") and r["size"] > 0:
            q["damage"][int(r["size"])] += 1
        if r["whole"] and r["text"]:
            q[r["what"] + (" before the patch" if r["s"] in BEFORE_THE_PATCH else "")] += 1
    then = json.loads(subprocess.run(["git", "show", "804f341:assets/mcw/skills.json"], cwd=ROOT, capture_output=True, check=True).stdout)["skills"]
    now = load_skills()
    other = {i: {lv: q["damage"] for lv, q in s["levels"].items() if "damage" in q and q["damage"] != now[i]["levels"].get(lv, {}).get("damage")} for i, s in then.items() if i in now}
    out = {"beside the gate": json.loads(SEEN.read_text(encoding="utf-8"))["beside the gate"],                                       # (s7c_stars.py write)
           "what": "read off the recordings by tools/sim/n_*.py and t_*.py, put together by tools/sim/s4_gate.py data: how often each number was seen; kinds by the client's mob id",
           "damage before the patch of 2026-12-09": {i: v for i, v in other.items() if v}, "stars": stars, "casts a kill": casts, "touches": touches}
    SEEN.write_text(json.dumps(out, separators=(",", ":"), sort_keys=True).replace('},"', '},\n"') + "\n", encoding="utf-8", newline="\n")
    n = sum(sum(c.values()) for s in stars.values() for k in s.values() for c in k.values())
    print(n, "stars,", sum(sum(c.values()) for s in casts.values() for c in s.values()), "kills,", sum(v for w in touches.values() for k in w.values() for x, v in k.items() if x != "damage"), "touches,",
          sum(sum(k["damage"].values()) for w in touches.values() for k in w.values()), "hits with a number ->", SEEN, SEEN.stat().st_size, "bytes; before the patch:",
          {i: len(v) for i, v in out["damage before the patch of 2026-12-09"].items()})


# ---- (a) and (b): the comparison is neuro/sim/exam.py's since step 7 --------------------------------------------------------
def print_a(a) -> None:
    g = gate_a()
    kinds = lambda i: json.loads((ROOT / "assets" / "mcw" / "mobs" / str(i) / "mob.json").read_text(encoding="utf-8"))["name"]        # noqa: E731
    print("(a) the mean normal hit, seen against calculated: gated (within 4 %) from 50 hits on")
    for name, k, n, m, c, off, lo, hi in g["hits"]:
        print(f"  {name:14s}{kinds(k):17s} n {n:5d}  seen {m:7.2f} {lo}  calculated {c:7.2f} {hi}  {100 * off:+.1f} %{'' if n < 50 else '   *' if abs(off) <= 0.04 else '   * OUT'}")
    print("    the criticals' share: seen, n, its 95 % interval, calculated")
    for who, (p, n, (lo, hi), c) in g["critical"].items():
        print(f"  {who:14s}{100 * p:.1f} % of {n} [{100 * lo:.1f}-{100 * hi:.1f}]  {100 * c:.1f}{'' if lo <= c <= hi else '  OUT'}")
    print("    the casts a kill: gated (within 10 %) from 30 kills on")
    for name, k, n, m, c, off in g["casts"]:
        print(f"  {name:14s}{kinds(k):17s} n {n:5d}  recorded {m:.2f}  calculated {c:.2f}  {100 * off:+.1f} %{'' if n < 30 else '   *' if abs(off) <= 0.10 else '   * OUT'}")
    OUT.mkdir(exist_ok=True)
    (OUT / "a.json").write_text(json.dumps(g, indent=1), encoding="utf-8")


def print_b(a) -> None:
    g = gate_b()
    n, bad = sum(q[2] for q in g["damage"]), sum(q[3] for q in g["damage"])
    print(f"(b) the damage of a hit: {n - bad} of {n} inside the calculated least and most = {100 * (1 - bad / n):.2f} % (gate 98), {len(g['damage'])} pairs of character and kind; outside: "
          f"{[q for q in g['damage'] if q[3]]}")
    q = [c for c in g["chance"] if c[2] >= 30]
    print(f"    the chance of a hit, pairs with 30 touches or more since the patch: {sum(c[6] for c in q)} of {len(q)} inside (gate: all but one)")
    for c in g["chance"]:
        if c[2] >= 30:
            print(f"      {c[0]} kind {c[1]:3d}  {c[2]:4d} touches, {100 * c[3]:.1f} % hit [{100 * c[4][0]:.0f}-{100 * c[4][1]:.0f}], calculated {100 * c[5]:.1f}{'' if c[6] else '  OUT'}")
    print("    HP and MP at their most, calculated and on the HUD:", {k: (v[:2], "exact" if tuple(v[:2]) == v[2] else v[2]) for k, v in g["most"].items()})
    (OUT / "b.json").write_text(json.dumps(g, indent=1), encoding="utf-8")


# ---- (c) --------------------------------------------------------------------------------------------------------------------
def one(cell: str, what: str, seed: int, seconds: float) -> dict:
    import b_speed as SP
    r = SP.make(cell, seed, what)
    r.run(seconds)
    w = Counter((e.what, getattr(e, "critical", False)) for e in r.world.events)
    row = {"seed": seed, "seconds": r.seconds, "kills": r.kills, "exp": r.world.exp, "casts": len(r.casts), "targets": sum(c["target"] is not None for c in r.casts), "touches": len(r.touches),
           "hits": r.hits_taken, "lost": sum(e.lost for e in r.world.events if e.what == "touch"), "stop": r.stop, "died": r.died, "criticals": w["star", True],
           "casts a kill": float(np.mean([e.casts for e in r.world.events if e.what == "kill"])), "drunk": w["drink", False]}
    r.close()
    return row


def rows(cell: str, what: str) -> dict:
    p = OUT / f"{cell}_{what}.jsonl"
    return {r["seed"]: r for r in map(json.loads, p.read_text(encoding="utf-8").splitlines())} if p.exists() else {}


def runs(a) -> None:
    cell, what = a.args
    todo = [s for s in range(1, a.seeds + 1) if s not in rows(cell, what)]
    if a.worker is None:
        t = time.time()
        P = [subprocess.Popen([sys.executable, __file__, "runs", cell, what, "--seeds", str(a.seeds), "--seconds", str(a.seconds), "--worker", str(i), str(a.procs)]) for i in range(min(a.procs, len(todo)))]
        if any([p.wait() for p in P]):
            sys.exit("a worker failed")
        print(cell, what, len(rows(cell, what)), "rows,", round(time.time() - t), "s", flush=True)
        return
    from s3_gate import Free
    from w_tapes import idle
    idle()
    wait = Free()
    for seed in todo[a.worker[0]::a.worker[1]]:
        wait()
        with open(OUT / f"{cell}_{what}.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(one(cell, what, seed, a.seconds), default=float) + "\n")


def table(a) -> None:
    per = {"kills an hour": lambda r: r["kills"] / r["seconds"] * 3600, "EXP an hour": lambda r: r["exp"] / r["seconds"] * 3600, "touches a kill": lambda r: r["touches"] / max(1, r["kills"]),
           "hits a kill": lambda r: r["hits"] / max(1, r["kills"]), "casts a kill": lambda r: r["casts"] / max(1, r["kills"]), "hitting casts a kill": lambda r: r["casts a kill"],
           "HP lost a minute": lambda r: r["lost"] / r["seconds"] * 60}
    out = {}
    for cell in CELLS:
        sets = {w: [r for _, r in sorted(rows(cell, w).items())] for w in WHATS}
        if not sets["old"]:
            continue
        print(f"{cell}: runs {[len(v) for v in sets.values()]} of {sets['old'][0]['seconds']:g} s; mean (sd over the runs) [min-max], against the old rules")
        for k, f in per.items():
            v = {w: np.array([f(r) for r in q], float) for w, q in sets.items() if q}
            text = []
            for w, x in v.items():
                d, se = x.mean() - v["old"].mean(), math.sqrt(x.var(ddof=1) / len(x) + v["old"].var(ddof=1) / len(v["old"]))
                out[f"{cell} {w} {k}"] = [float(x.mean()), float(x.std(ddof=1)), float(x.min()), float(x.max()), len(x), float(d), se]
                text.append(f"{w} {x.mean():.6g} ({x.std(ddof=1):.3g}) [{x.min():.4g}-{x.max():.4g}]" + ("" if w == "old" else f" {100 * d / v['old'].mean():+.1f} % +- {100 * se / v['old'].mean():.1f}"))
            print(f"   {k:21s} " + " | ".join(text))
        print("   stops", {w: Counter(r["stop"] for r in q if r["stop"]) for w, q in sets.items()}, "died", {w: sum(r["died"] is not None for r in q) for w, q in sets.items()})
    (OUT / "c.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


def speed(a) -> None:
    import s3_gate
    s3_gate.OUT = OUT
    s3_gate.speed(a)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("what", choices=("data", "a", "b", "runs", "c", "speed"))
    p.add_argument("args", nargs="*")
    p.add_argument("--seeds", type=int, default=24)
    p.add_argument("--seconds", type=float, default=600.0)
    p.add_argument("--procs", type=int, default=1)
    p.add_argument("--worker", type=int, nargs=2)
    a = p.parse_args()
    {"data": data, "a": print_a, "b": print_b, "runs": runs, "c": table, "speed": speed}[a.what](a)


if __name__ == "__main__":
    main()
