"""PLAN-simulator STEP 4'S GATE: the character calculated (neuro/sim/sheet.py) against the numbers read off the recordings. No game, no GPU. Outputs: simulator-plan/s4/.

    python tools/sim/s4_gate.py data              the recordings' numbers -> tests/data/sim_seen.json (counts only: 7,180 stars, the casts a kill, 1,250 touches; no picture)
    python tools/sim/s4_gate.py a                 gate (a): the mean hit, the criticals' share, the casts a kill, each recording with the client's numbers of its day
    python tools/sim/s4_gate.py b                 gate (b): what mobs do to us, HP and MP
    python tools/sim/s4_gate.py runs CELL WHAT [--seeds 24] [--seconds 600] [--procs 1]      gate (c): the bot's runs -> s4/CELL_WHAT.jsonl
          WHAT: old (the engine with the rules it had: old_rules.py), damage (the stars calculated, the touches as they were), touches (the other way), new (both)
    python tools/sim/s4_gate.py c                 ... their table: kills and EXP an hour, touches a kill, casts a kill
    python tools/sim/s4_gate.py speed             the speed gate, both engines turn about, three times a cell -> s4/speed.jsonl

WHAT THE NUMBERS REST ON. Nothing is fitted: the formulas are meowdb's, the points and the gear the user's, the items' numbers the client's. Two things WERE chosen on these recordings:
which whole number the game shows (the nearest: n_round.py), and that Claw Mastery's `x` counts as Attack Power (n_check.py). The stars were named by the likelihood first, by the user after."""
import argparse
import copy
import csv
import json
import math
import pickle
import random
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT)]
from neuro.gamedata import load_skills  # noqa: E402
from neuro.sim import rules as R  # noqa: E402
from neuro.sim.sheet import Sheet  # noqa: E402

PLAN = Path(r"F:\dev\maple-corpus\work\simulator-plan")
OUT, SEEN = PLAN / "s4", ROOT / "tests" / "data" / "sim_seen.json"
LEVEL_UP_REF = 3509.9                   # s of REF: 33 -> 34
AT_33 = {"level": 33, "points": {"str": 4, "dex": 25, "int": 4, "luk": 152}, "skills": {"Claw Mastery": 8, "Nimble Body": 15}}       # the user, 2026-12-26; Nimble Body: MAX (12-10)
# a recording's stretch -> its capture, the profile, what was other then, before the patch of 2026-12-09 or not
SETS = {"REF, level 33": ("REF", "recorded/Beeperz-2026-12-10", AT_33, False), "REF, level 34": ("REF", "recorded/Beeperz-2026-12-10", {}, False),
        "K1": ("K1", "recorded/Beeperz-2026-12-22", {}, False), "K4": ("K4", "recorded/Beeperz-2026-12-22", {}, False),
        "M1": ("M1", "recorded/Beeperz-2026-11-26", AT_33, True), "M2": ("M2", "recorded/Beeperz-2026-11-26", AT_33, True),
        "JJ2": ("JJ2", "recorded/JenkinsJob2-2026-12-10", {}, False), "N5": ("N5", "recorded/Neuralz-2026-12-22", {}, False)}
# who was touched (t_hits.py's names: the level read off the HUD) -> the profile, what was other
WHO = {"BZ33": ("recorded/Beeperz-2026-12-10", AT_33), "BZ34": ("recorded/Beeperz-2026-12-22", {}), "JJ13": ("recorded/JenkinsJob2-2026-12-10", {}),
       "JJ14": ("recorded/JenkinsJob2-2026-12-12", {"stars": ["Subi Throwing Stars"]}), "JJ15": ("JenkinsJob2", {}), "NZ14": ("recorded/Neuralz-2026-12-22", {}),
       "NZ15": ("recorded/Neuralz-2026-12-22", {"level": 15})}
BEFORE_THE_PATCH = ("M1", "M2", "M3")
HP_MP = {"JJ13": (510, 414), "NZ14": (532, 431), "NZ15": (554, 448), "BZ33": (1210, 1004), "BZ34": (1232, 1021)}      # the HUD's, NOTES.md "T"
CELLS, WHATS = ("HHG2", "L1", "AT4"), ("old", "damage", "touches", "new")


# ---- the recordings' numbers ------------------------------------------------------------------------------------------------
def data(a) -> None:
    from n_check import KIND_ID, S2
    name = {v: k for k, v in KIND_ID.items()}
    stars, casts, touches = {}, {}, {}
    rows = list(csv.DictReader(open(PLAN / "n" / "stars.csv", encoding="utf-8")))
    part = lambda cap, t: f"REF, level {33 if float(t) < LEVEL_UP_REF else 34}" if cap == "REF" else cap                   # noqa: E731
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
    out = {"what": "read off the recordings by tools/sim/n_*.py and t_*.py, put together by tools/sim/s4_gate.py data: how often each number was seen; kinds by the client's mob id",
           "damage before the patch of 2026-12-09": {i: v for i, v in other.items() if v}, "stars": stars, "casts a kill": casts, "touches": touches}
    SEEN.write_text(json.dumps(out, separators=(",", ":"), sort_keys=True).replace('},"', '},\n"') + "\n", encoding="utf-8", newline="\n")
    n = sum(sum(c.values()) for s in stars.values() for k in s.values() for c in k.values())
    print(n, "stars,", sum(sum(c.values()) for s in casts.values() for c in s.values()), "kills,", sum(v for w in touches.values() for k in w.values() for x, v in k.items() if x != "damage"), "touches,",
          sum(sum(k["damage"].values()) for w in touches.values() for k in w.values()), "hits with a number ->", SEEN, SEEN.stat().st_size, "bytes; before the patch:",
          {i: len(v) for i, v in out["damage before the patch of 2026-12-09"].items()})


def seen() -> dict:
    return json.loads(SEEN.read_text(encoding="utf-8"))


def skills_then() -> dict:
    """The client's skills before the patch of 2026-12-09, as far as their damage goes."""
    s = copy.deepcopy(load_skills())
    for i, levels in seen()["damage before the patch of 2026-12-09"].items():
        for lv, damage in levels.items():
            s[i]["levels"][lv]["damage"] = damage
    return s


def wilson(k: int, n: int, z: float = 1.96) -> tuple:
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / 2 / n) / d, z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / d
    return c - h, c + h


# ---- (a) --------------------------------------------------------------------------------------------------------------------
def drawn(s: Sheet, kind: int, n: int = 20000, seed: int = 1) -> dict:
    """The sheet's own stars at that kind, as the world draws them: the normal numbers, the criticals' share, the casts a kill."""
    r, normal, crit, stars, casts = random.Random(seed), [], 0, 0, []
    hp, left, took = s.mob_hp(kind), s.mob_hp(kind), 0
    for _ in range(n):
        took += 1
        for number, critical in s.blows(kind, s.stars[0], r):
            stars, crit, left = stars + 1, crit + critical, left - (number or 0)
            if number is not None and not critical:
                normal.append(number)
        if left <= 0:
            casts.append(took)
            left, took = hp, 0
    return {"mean": float(np.mean(normal)), "least": min(normal), "most": max(normal), "critical": crit / stars, "casts": float(np.mean(casts))}


def gate_a(a=None) -> dict:
    """-> {"hits": [(set, kind, n, seen mean, calculated, off)], "casts": [...], "critical": {character: (seen, n, interval, calculated)}}."""
    d, old, out, crit = seen(), skills_then(), {"hits": [], "casts": []}, defaultdict(lambda: [0, 0, 0.0])
    for name, (_, profile, changes, before) in SETS.items():
        s = Sheet(profile, changes, skills=old if before else None)
        for kind in sorted(set(d["stars"].get(name, {})) | set(d["casts a kill"].get(name, {})), key=int):
            q, c = drawn(s, int(kind)), d["casts a kill"].get(name, {}).get(kind)
            v = d["stars"].get(name, {}).get(kind)
            if v:
                num = {int(k): n for k, n in v["normal"].items()}
                n = sum(num.values())
                if n:
                    mean = sum(k * x for k, x in num.items()) / n
                    out["hits"].append((name, int(kind), n, round(mean, 2), round(q["mean"], 2), round(mean / q["mean"] - 1, 4), [min(num), max(num)], [q["least"], q["most"]]))
                row = crit[s.prof.name]
                row[0] += sum(v["critical"].values())
                row[1] += n + sum(v["critical"].values())
                row[2] = s.stats.critical
            if c:
                n = sum(c.values())
                mean = sum(int(k) * x for k, x in c.items()) / n
                out["casts"].append((name, int(kind), n, round(mean, 3), round(q["casts"], 3), round(q["casts"] / mean - 1, 4)))
    out["critical"] = {who: (round(k / n, 4), n, [round(x, 4) for x in wilson(k, n)], round(p, 4)) for who, (k, n, p) in crit.items()}
    return out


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


# ---- (b) --------------------------------------------------------------------------------------------------------------------
def gate_b(a=None) -> dict:
    """-> {"damage": [(who, kind, n, outside, least, most)], "chance": [(who, kind, touches, seen, interval, calculated, inside)], "most": {who: (HP, MP, seen)}}: the touches since the
    patch; the damage of all."""
    out = {"damage": [], "chance": [], "most": {}}
    for who, kinds in seen()["touches"].items():
        s = Sheet(*WHO[who])
        if who in HP_MP:
            out["most"][who] = (s.hp, s.mp, HP_MP[who])
        for kind, v in sorted(kinds.items(), key=lambda q: int(q[0])):
            q = s.against(int(kind))
            least, most = (R.touch_damage(q.attack, s.stats.defence, s.stats.level, u) for u in (0.0, 1.0))
            n, bad = sum(v["damage"].values()), sum(c for x, c in v["damage"].items() if not least <= int(x) <= most)
            if n:
                out["damage"].append((who, int(kind), n, bad, least, most))
            n = v["hit"] + v["miss"]
            if n:
                lo, hi = wilson(v["hit"], n)
                out["chance"].append((who, int(kind), n, round(v["hit"] / n, 4), [round(lo, 4), round(hi, 4)], round(q.touch, 4), lo <= q.touch <= hi))
    return out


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
