"""PLAN-movement MV-4's LIVE ROWS that no other tool reads: a hunt on marks (platform mode), from its folder alone (ticks.jsonl, keys.jsonl, log.txt).

    python tools/brain/mv4_gate.py HUNT_FOLDER [HUNT_FOLDER ...]        -> the rows, each folder and all together

MV-3's rows of the same hunt: tools/brain/sim_exam.py read (before it sim_clocks.py). The user's own figures are K4's (`USER`; mv4_d_stand.py, mv4_t_count.py).

  EMPTY       our last floor is marked, no live mob is on a marked ground in the picture, none can be shot (no shot on offer), the body is free of the last
              cast; holes under 0.2 s are bridged, a stretch counts from 0.5 s. Mobs dying are not live
  standing    of the empty time, hanging left out of both: our x moved 12 px or less from 0.25 s before to 0.25 s after the look, not in the air, in a run of 0.3 s or
              more. GATE: 40 % at most, read with 120 s or more of empty time, else reported (the user, 2026-12-26)
  attacks     attack keys pressed in the empty time with no mob, live or dying, within the reach + 30 px and 110 px of our height. GATE: 0
  off marks   places gone to that are not marked (stop rule M5). GATE: 0. Reported: the times off the marks, what came before each
  changes     of platform with nothing to go for, a minute of the empty time;  hops: the idle ones;  turns: left / right within 0.6 s, an hour
  kinds       of the shots cast, %, by the blows a kill of the target's kind
"""
import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
from mv4_t_count import downs, turns  # noqa: E402

USER = {"standing %": "27 (K4), 5 (A1)", "changes a minute": 4.8, "turns an hour": 412, "kinds %, 2 blows": {"moving": 46, "place": 37, "ground": 11, "hold": 6, "back": 1}}
STAND_AT_MOST, STAND_NEEDS_S = 40.0, 120.0
KINDS = (("moving jump-shot", "moving"), ("jump-shot in place", "place"), ("backward jump-shot", "back"), ("hold", "hold"), ("ground shot", "ground"))


def grounds_of(map_id: int, marks) -> set:
    """Every node of the marked nodes' grounds."""
    from neuro.brain.utility.places import Places
    from neuro.config import Config
    from neuro.track.graph import Graph
    p = Places(Graph.for_map(map_id, HERE.parents[1] / "assets" / "mcw", edges=False), Config().utility)
    p.cut(250.0)
    return {int(n) for m in marks for n in p.grounds[p.ground_of(m)].nodes}


def runs(flags, times, bridge: float, least: float) -> list:
    """[(i, j)] the stretches of `flags`, holes shorter than `bridge` s closed, those of `least` s and more."""
    out = []
    for i, f in enumerate(flags):
        if not f:
            continue
        if out and (out[-1][1] == i or times[i] - times[out[-1][1] - 1] < bridge):
            out[-1][1] = i + 1
        else:
            out.append([i, i + 1])
    return [(i, j) for i, j in out if times[j - 1] - times[i] >= least]


def look(r: dict, nodes: set) -> dict | None:
    """One tick as this reader sees it (None: not the bot's play)."""
    u, o = (r.get("timings") or {}).get("u"), r["obs"]
    if not u or u.get("fg") not in ("combat", "buff") or r.get("mode") in ("PAUSED", "USER"):
        return None
    c = u["goals"]["combat"]["terms"]
    w, at = c.get("where") or {}, o.get("me_map")
    mobs = [m for m in o.get("mobs") or () if m.get("kind", "mob") == "mob"]
    live = [m for m in mobs if m["state"] not in ("dying", "offscreen")]
    free = c.get("free_at") is None or c["free_at"] <= o["t"]
    shot = any("shot" in q["name"] or q["name"].startswith("hold") for q in u.get("options") or ())
    return {"t": o["t"], "x": None if at is None else at[0], "y": None if at is None else at[1], "mobs": mobs, "air": c.get("state") == "air", "options": u.get("options") or (),
            "rope": bool((w.get("body") or {}).get("mode") == "rope"), "empty": free and not shot and w.get("off") is None and not any(m.get("platform") in nodes for m in live)}


def still(v: list) -> list:
    n, s = len(v), []
    for i, q in enumerate(v):
        a, b = v[max(i - 8, 0)]["x"], v[min(i + 8, n - 1)]["x"]
        s.append(a is not None and b is not None and abs(b - a) <= 12 and not q["air"])
    keep = [False] * n
    for i, j in runs(s, [q["t"] for q in v], 0.0, 0.3):
        keep[i:j] = [True] * (j - i)
    return keep


def read(folder: Path, attack: str | None = None) -> dict:
    log = (folder / "log.txt").read_text(encoding="utf-8", errors="replace")
    marks = [int(x) for x in re.search(r"the area: nodes ([\d, ]+)", log)[1].split(",")]
    nodes = grounds_of(int(re.search(r"on map (\d+)|map recognised: (\d+)|^map (\d+)", log, re.M).group(0).split()[-1]), marks)
    if attack is None:
        from neuro import profile
        attack = profile.load(re.search(r"character (\w+): the keys", log)[1]).roles()["attack"]
    reach = float((re.search(r"reach ([\d.]+) px", log) or [0, 400])[1])
    v = [q for q in (look(json.loads(x), nodes) for x in open(folder / "ticks.jsonl", encoding="utf-8")) if q is not None]
    times = [q["t"] for q in v]
    st, one, spans = still(v), (times[-1] - times[0]) / max(1, len(v) - 1), runs([q["empty"] for q in v], times, 0.2, 0.5)
    on = [k for i, j in spans for k in range(i, j)]
    hang = sum(v[k]["rope"] and st[k] for k in on)
    keys = [json.loads(x) for x in open(folder / "keys.jsonl", encoding="utf-8")]
    bad = []
    for k in keys:
        if k["key"] == attack and k["down"]:
            i = next((i for i, j in spans if times[i] <= k["t"] <= times[j - 1]), None)
            if i is not None:
                q = v[min(range(len(v)), key=lambda n: abs(times[n] - k["t"]))]
                if q["x"] is not None and not any(abs(m["x"] - q["x"]) <= reach + 30 and abs(m["y"] - q["y"]) <= 110 for m in q["mobs"]):
                    bad.append(round(k["t"], 2))
    gone = [(float(m[1]), int(m[2]), m[3]) for m in re.finditer(r"go at ([\d.]+) s: .*?\(node (-?\d+) x -?\d+; (\w+)", log)]
    kinds = defaultdict(Counter)
    for m in re.finditer(r"cast at ([\d.]+) s: (.+?) (?:left|right) at mob (\d+)", log):
        t, name, mob = float(m[1]), m[2], int(m[3])
        kind = next((k for w, k in KINDS if name.startswith(w)), None)
        b = next((o.get("blows") for q in reversed(v) if t - 1.5 <= q["t"] <= t for o in q["options"] if o.get("target") == mob and o.get("blows")), None)
        if kind:
            kinds["?" if b is None else str(min(3, round(b)))][kind] += 1
    d = downs([(k["t"], k["key"], k["down"]) for k in keys])
    return {"seconds": times[-1] - times[0], "empty s": len(on) * one, "still s": sum(st[k] and not v[k]["rope"] for k in on) * one, "hang s": hang * one, "attacks": bad,
            "gone off": [g for g in gone if g[1] not in nodes], "changes": sum(g[2] == "idle" for g in gone), "hops": int((re.search(r'"idle: a hop": (\d+)', log) or [0, 0])[1]),
            "off marks": re.findall(r"([\d.]+)s off the marks", log), "turns": len(turns(d)), "kinds": {k: dict(c) for k, c in kinds.items()}}


def rows(rs: list) -> dict:
    s = {k: sum(r[k] for r in rs) for k in ("seconds", "empty s", "still s", "hang s", "changes", "hops", "turns")}
    empty, kinds = s["empty s"], defaultdict(Counter)
    for r in rs:
        for b, c in r["kinds"].items():
            kinds[b].update(c)
    stand = 100 * s["still s"] / max(1e-9, empty - s["hang s"])
    return {"standing %": round(stand, 1), "standing": "reported (too little empty time)" if empty < STAND_NEEDS_S else "MET" if stand <= STAND_AT_MOST else "MISSED",
            "empty s": round(empty, 1), "of s": round(s["seconds"], 1), "attacks at nothing": sum(len(r["attacks"]) for r in rs), "gone to off the marks": sum(len(r["gone off"]) for r in rs),
            "times off the marks": sum(len(r["off marks"]) for r in rs), "changes a minute": round(60 * s["changes"] / max(1e-9, empty), 1), "hops a minute": round(60 * s["hops"] / max(1e-9, empty), 1),
            "turns an hour": round(3600 * s["turns"] / s["seconds"]), "kinds %": {b: {k: round(100 * n / sum(c.values())) for k, n in c.most_common()} | {"n": sum(c.values())} for b, c in sorted(kinds.items())}}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("folder", nargs="+", type=Path)
    a = ap.parse_args()
    rs = [read(f) for f in a.folder]
    for f, r in zip(a.folder, rs):
        print(f.name, json.dumps(rows([r])), "\n   attacks at nothing:", r["attacks"], " gone off the marks:", r["gone off"], " off the marks at:", r["off marks"])
    if len(rs) > 1:
        print("ALL", json.dumps(rows(rs)))
    print("the user", json.dumps(USER))


if __name__ == "__main__":
    main()
