"""PLAN-simulator STEP 6, GATE (a): A SECOND COUNT of a simulated run's figures, written apart from neuro/sim/measures.py: it imports nothing of neuro/sim and reads the run's folder alone.

    python tools/sim/s6_count.py FOLDER [...]          a run's folder (Run.save of a run that was watched) -> its figures

From events.jsonl: every count, by plain sums over the lines. From looks.jsonl and keys.jsonl: the time's shares, a look at a time, each look asked what it is; the floors, the last kill and
the pauses by THE EXAM'S OWN CODE (sim_exam.py and mv_h_lib.py), given our true place as a stream of its kind. The brain's failed moves from log.txt."""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "tools" / "brain"), str(ROOT)]
EXAM = {"floor changes a minute": "floor changes a minute", "changes between long floors a minute": "changes between long floors a minute", "kills a visit of a long floor": "kills a visit of a long floor",
        "length of such a visit, s": "length of such a visit, s", "A: already walking at the last kill": "already walking at the last kill", "B: still there 1 s after it": "still there 1 s after it",
        "failed moves in 10 minutes": "failed moves in 10 minutes"}


def lines(p: Path) -> list:
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()]


def count(folder) -> dict:
    folder = Path(folder)
    head, *ev = lines(folder / "events.jsonl")
    head = head["head"]
    names, *looks = lines(folder / "looks.jsonl")
    looks = [dict(zip(names["head"], q)) for q in looks]
    keys = [(k["t"], k["role"], k["down"]) for k in lines(folder / "keys.jsonl")]
    T = min([head["seconds"]] + [e[1] for e in ev if e[0] == "death"])
    ev, looks, keys = [e for e in ev if e[1] <= T], [q for q in looks if q["t"] <= T], [k for k in keys if k[0] <= T]

    # ---- the rests: look at every tenth of a second who holds a key of play or pressed one
    play = [k for k in keys if k[1].split(":")[0] not in ("hp", "mp", "hide")]
    busy, on, since = [], set(), None
    for t, role, down in play:
        if down and not on:
            since = t
        (on.add if down else on.discard)(role)
        if not on and since is not None:
            busy.append((since, t))
            since = None
    if on:
        busy.append((since, T))
    edges = [0.0] + [x for b in busy for x in b] + [T]
    rest = [(a, b) for a, b in zip(edges[::2], edges[1::2]) if b - a >= 8.0]
    gone = lambda t: sum(max(0.0, min(t, b) - a) for a, b in rest)               # noqa: E731
    hours = (T - gone(T)) / 3600

    # ---- the events
    of = defaultdict(list)
    for e in ev:
        of[e[0]].append(e)
    kills, casts = len(of["kill"]), len(of["cast"])                             # kill: t cast mob kind exp casts;  cast: t cast held facing x y swing air node
    exp, aimed, thrown = sum(k[5] for k in of["kill"]), {q[2] for q in of["target"]}, {q[2] for q in of["release"]}
    fists = {s[2] for s in of["star"] if s[10]}                                 # star: t cast mob nr missed x y number critical punch
    out = {"kills an hour": kills / hours, "EXP an hour": exp / hours, "casts a kill": len(thrown) / kills, "casts that hit nothing, %": 100 * sum(c[2] not in aimed for c in of["cast"]) / casts,
           "casts that are a punch, %": 100 * len(fists) / casts, "damage a cast": sum(s[8] or 0 for s in of["star"]) / casts, "stars an hour": sum(len(r[8]) for r in of["release"]) / hours,
           "touches a kill": len(of["touch"]) / kills, "hits a minute": sum(1 for q in of["touch"] if q[4]) / hours / 60, "HP lost an hour": sum(q[8] for q in of["touch"]) / hours,
           "HP given back an hour": (sum(q[5] for q in of["drink"]) + sum(q[2] for q in of["recover"])) / hours, "MP of the casts an hour": head["cost"] * len(thrown) / hours,
           "potions an hour": len(of["drink"]) / hours, "deaths": len(of["death"]), "spawn capacity used, %": 100 * kills * head["round_s"] / (head["fill"] * hours * 3600)}
    lv = head["level"]                                                          # the EXP table as meowdb gives it (docs/meowdb.md section 8), levels 6 to 50
    if 5 < lv <= 50:
        third = lv * lv // 3
        out["hours to the next level"] = (third * (third + 19) - head["into"]) / (exp / hours)
    by = {"kind": defaultdict(float), "node": defaultdict(float), "item": defaultdict(float), "buff": {}}
    node = {c[2]: c[9] for c in of["cast"]}
    for k in of["kill"]:
        by["kind"][k[4]] += 1 / hours
        by["node"][node[k[2]]] += 1 / hours
    for q in of["drink"]:
        by["item"][head["potions"][q[2]]] += 1 / hours
    for name in {b[2] for b in of["buff"]} | set(head["always"]):
        runs, t0 = [], None
        for _, t, who, until in of["buff"]:
            if who == name:
                if until is None:
                    runs.append((t0, t))
                    t0 = None
                elif t0 is None:
                    t0 = t
        runs += [(t0, T)] if t0 is not None else []
        runs = [(0.0, T)] if name in head["always"] else runs
        by["buff"][name] = 100 * sum((b - gone(b)) - (a - gone(a)) for a, b in runs) / hours / 3600

    # ---- the looks
    looks = [q for q in looks if not any(a < q["t"] < b for a, b in rest)]
    out["mobs alive"], out["mobs in view"] = (sum(q[k] for q in looks) / len(looks) for k in ("alive", "view"))
    out["px a kill"] = sum(((a["x"] - b["x"]) ** 2 + (a["y"] - b["y"]) ** 2) ** 0.5 for a, b in zip(looks, looks[1:])) / kills
    out |= shares(looks, keys, of, gone, head["map"])
    out |= exam(looks, keys, of, gone, head, (folder / "log.txt").read_text(encoding="utf-8"), hours, T)
    return {"figures": out, "by": by, "hours": hours, "rests": len(rest)}


def shares(looks, keys, of, gone, map_id: int) -> dict:
    """Each look asked by itself what it is."""
    import sim_exam as EX
    P = EX.places(map_id)
    jumps, plays = [t for t, r, d in keys if r == "jump" and d], []
    for c in of["cast"]:
        before = [t for t in jumps if c[1] - 0.35 <= t <= c[1]]
        plays.append((max(before) if before else c[1], c[1] + c[7]))
    elsewhere = [(a[1], a[3]) for a in of["act"] if a[5] == 0]                  # act: t name until facing cast
    for q in of["touch"]:
        if q[4]:
            down = [e[1] for e in of["landing"] if e[1] > q[1] and e[5] == "thrown"]      # landing: t node x y after
            if down and down[0] - q[1] <= 2.5:
                elsewhere.append((q[1], down[0]))
    t, x = [q["t"] - gone(q["t"]) for q in looks], [q["x"] for q in looks]
    g = [(P.ground_of(q["node"]) if P.ground_of(q["node"]) is not None else ("node", q["node"])) if q["place"] == "s" else None for q in looks]
    calm = [q["place"] == "s" and abs(b - a) <= 12 for q, a, b in zip(looks, np.interp(np.array(t) - 0.25, t, x), np.interp(np.array(t) + 0.25, t, x))]
    n, still, i = len(looks), [False] * len(looks), 0
    while i < n:                                                                # a calm of 0.3 s or more
        j = i
        while j < n and calm[j]:
            j += 1
        if j > i and t[j - 1] - t[i] >= 0.3 - 1e-9:                              # (ten looks are 0.3 s whatever the last binary digit says)
            still[i:j] = [True] * (j - i)
        i = max(j, i + 1)
    prev, nxt, last = [None] * n, [None] * n, None                              # the look we stood at last, stand at next
    for i in range(n):
        last = i if g[i] is not None else last
        prev[i] = last
    last = None
    for i in reversed(range(n)):
        last = i if g[i] is not None else last
        nxt[i] = last
    leaves, end = [None] * n, None                                              # when the stay on this ground is over
    for i in reversed(range(n)):
        if g[i] is not None:
            if end is None or g[end] != g[i]:
                end = i
            leaves[i] = t[end]
    starts = sorted(a - gone(a) for a, _ in plays)
    tally = defaultdict(int)
    for i, q in enumerate(looks):
        r = q["t"]
        if any(a <= r < b for a, b in elsewhere):
            what = "else"
        elif any(a <= r < b for a, b in plays):
            what = "shooting"
        elif q["place"] == "r":
            what = "on ropes"
        else:
            a, b = prev[i], nxt[i]
            if a is None or b is None or g[a] != g[b]:
                what = "travelling" if b is None or a is not None else "walking up"
            elif still[i]:
                what = "waiting"
            else:
                what = "walking up" if any(t[i] < s <= leaves[a] + 0.05 for s in starts) else "travelling"
        tally[what] += 1
    return {f"{k}, %" + (" of the time" if k == "shooting" else ""): 100 * tally[k] / n for k in ("shooting", "travelling", "walking up", "waiting", "on ropes", "else")}


def exam(looks, keys, of, gone, head, log: str, hours: float, T: float) -> dict:
    import mv_h_lib as MH
    import sim_exam as EX
    from keys_anatomy import presses
    P, shut = EX.places(head["map"]), lambda t: t - gone(t)
    t = np.array([shut(q["t"]) for q in looks])
    grid = np.arange(t[0], t[-1], MH.DT) * (1 + 1e-9)                            # (a stand of three steps is 0.15 s whatever the last binary digit says)
    i = np.searchsorted(t, grid + 1e-9, "right") - 1
    pr = presses([{"t": shut(a), "key": r, "down": d} for a, r, d in keys])
    x, y = (np.array([q[k] for q in looks], float)[i] for k in "xy")
    key = {c[2]: shut(c[1]) for c in of["cast"]}
    s = MH._finish("count", head["map"], "claw", head["reach"], t, x, y, np.array([q["place"] for q in looks])[i], np.array([q["node"] for q in looks])[i],
                   [MH._held_arr(pr, (k,), grid) for k in ("left", "right", "up", "down")], list(key.values()), [(key[k[2]] + EX.ARRIVE, k[5]) for k in of["kill"]], None, [None] * len(grid), grid,
                   True, "utility")
    s.kills_own, s.keydown = [k for k, _ in s.kills], None
    MH.derive(s)
    s.inreach = np.array([q["reach"] for q in looks], bool)[i]
    m = EX.measures(s, P, sum(float(a) <= T for a in re.findall(r"^\s*([\d.]+)s go: .*planned again", log, re.M)))
    out = {b: m[a] for a, b in EXAM.items()}
    quiet, near = 0, MH.near_times(grid, s.atk, 0.0, 0.8)                        # (the exam's pauses are of whole minutes of play; here all of them, over the hunting time)
    for a, b in MH.runs_of((s.place == "s") & (np.abs(np.nan_to_num(s.v, nan=99)) < 20) & ~near):
        quiet += 0.3 - 1e-9 <= (b - a) * MH.DT <= 3.0 + 1e-9
    out["pauses a minute"] = quiet / hours / 60
    out["(the exam's own pauses a minute)"] = m[EX.KEYS[9]]
    return out


if __name__ == "__main__":
    for f in sys.argv[1:]:
        print(json.dumps(count(f), indent=1, default=float))
