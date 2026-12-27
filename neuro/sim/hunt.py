"""A HUNT OF THE BOT READ, a live one and a simulated one by the same lines (PLAN-simulator, the exam): what the bot's own files say, not what the world knows.

    h = live(folder, roles)             a live hunt's folder (ticks.jsonl, keys.jsonl, log.txt); `roles`: the character's {key: role}
    h = of_run(run)                     a run of the simulator whose `film` was on, no file written
    figures(h, map, sheet)              EXP and kills an hour, the ten measures of tools/brain/sim_exam.py, and what it leaves out: SAID

Of a run the simulator knows more (measures.py, the figures of any player). Here both sides are told the same: the place the tracker made of the late picture, the casts by the MP, the kills by the EXP
number, the hits by the HP number, the brain's own log. So a difference is the game's and not a reading's.

THE BOT'S OWN PLAY ONLY: the looks of another mode (the user plays, a pause), of a lost camera and OF A REST are cut out and the time closed up over them, as sim_exam.py's `played` does.
EXP AND KILLS AN HOUR: every rise of the EXP number, over the time that is left (tools/sim/c_closed.py's rule; at a level-up the number starts again: only its rises count). A kill = a rise.
THE TEN: sim_exam.py's definitions, on a grid of GRID_S: tests/test_sim_hunt.py holds the two readers together. ONE THING DIFFERS: our reach is the character's on both sides (sim_exam.py takes 250 px
for a live hunt whose log does not say it: none of them does, and Beeperz's is 400).
SAID  hits a minute: lasting falls of the HP number that are no buff's price; casts that hit nothing: the ones of which the brain's log says "no mob in the box" (at the key) or "no reaction"; turns: a walk
key to the other side within TURN_S of the last one, an hour; mobs in view: the ones the tracker has alive and seen, a look. A touch that misses (the purple MISS) is in no file of a hunt: not to be had."""
import json
import re
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from ..config import Track
from ..nav.body import ROPE, STAND
from ..track.us import GRAB, Place
from . import measures as M
from .world import map_of

GRID_S = 0.05
OUTSIDE = ("CONTROL", "PAUSED", "AFTER", "STOP")
TEN = ("kills a minute", "casts a kill", "floor changes a minute", "changes between long floors a minute", "kills a visit of a long floor", "length of such a visit, s", "failed moves in 10 minutes",
       "already walking at the last kill", "still there 1 s after it", "pauses a minute")
SAID = ("EXP a kill", "hits a minute", "casts that hit nothing, %", "of them no mob in the box, %", "left / right turned an hour", "mobs in view", "on ropes, %")
RATES = ("EXP an hour", "kills an hour")
TURN_S = 0.6
CAST = re.compile(r"cast at ([\d.]+) s: .* -> (.*)")


# ---- the files --------------------------------------------------------------------------------------------------------------
def _hunt(rows, keys, lines) -> SimpleNamespace:
    """rows: ticks.jsonl's; keys: [(t, role, down)]; lines: the brain's own log."""
    t, me, mp, hp, exp, mobs, cuts, off, was, lost, last, first = [], [], [], [], [], [], [], 0.0, None, 0, None, True
    one = 1 / 30
    for r in rows:
        if r.get("mode") in OUTSIDE or ((r.get("timings") or {}).get("u") or {}).get("fg") == "rest":
            first = first and was is not None
            continue
        o = r["obs"]
        now, e = o["t"], o.get("exp_points")
        if was is None and not first:
            cuts.append((-1e9, now))
        if was is not None and now - was > 0.2:                 # a hole: its time and the EXP across it are not the bot's play
            cuts.append((was, now))
            off += now - was - one
            if last is not None and e is not None:
                lost += e - last
        was = now
        if e is not None:
            last = e
        t.append(now - off)
        me.append(o.get("me_map"))
        mp.append(o.get("mp_now"))
        hp.append(o.get("hp_now"))
        exp.append(None if e is None else e - lost)
        mobs.append(np.array([(m["x"], m["y"]) for m in o.get("mobs") or () if m.get("kind", "mob") == "mob" and m.get("state") in ("live", "hit") and (m.get("unseen") or 0) < 0.5 and m.get("x") is not None],
                             float).reshape(-1, 2))
    if len(t) < 2:
        raise ValueError("a hunt with no look of the bot's own play")
    shift = lambda k: k - sum(min(max(k - a, 0.0), b - a - one) for a, b in cuts if a > -1e8)              # noqa: E731
    keys = sorted((shift(k), role, down) for k, role, down in keys if not (down and any(a < k < b for a, b in cuts)))
    return SimpleNamespace(t=np.array(t), me=me, mp=mp, hp=hp, exp=exp, mobs=mobs, keys=keys, lines=list(lines), cut=off)


def live(folder, roles: dict) -> SimpleNamespace:
    d = Path(folder)
    with open(d / "ticks.jsonl", encoding="utf-8") as f:
        rows = [json.loads(x) for x in f if x.strip().endswith("}")]
    keys = [json.loads(x) for x in (d / "keys.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    return _hunt(rows, [(k["t"], roles.get(k["key"], k["key"]), k["down"]) for k in keys], (d / "log.txt").read_text(encoding="utf-8", errors="replace").splitlines())


def of_run(run) -> SimpleNamespace:
    r, exp, k, steps = run.record, 0, 0, sorted(run.record.exp_steps)
    for q in r.film:                                            # (as run.save writes the number)
        while k < len(steps) and steps[k][0] <= q["obs"]["t"]:
            exp, k = exp + steps[k][1], k + 1
        q["obs"]["exp_points"] = exp
    return _hunt(r.film, [(x["t"], x["role"], x["down"]) for x in r.sent], [x for _, x in r.lines + r.events_log])


# ---- what they say ----------------------------------------------------------------------------------------------------------
def rises(t, v, parts=None) -> list:
    """[(when, by how much)] of the EXP number's rises, look by look."""
    out, was = [], None
    for a, x in zip(t, v):
        if x is not None:
            if was is not None and x > was:
                out.append((float(a), x - was))
            was = x
    return out


def rates(h, until: float | None = None, since: float | None = None) -> dict:
    """EXP and kills an hour, of all of it or of the part between two moments of its own time."""
    told = [i for i, v in enumerate(h.exp) if v is not None]
    a, b = h.t[told[0]], h.t[told[-1]]
    up = rises(h.t, h.exp)
    if since is not None or until is not None:
        a, b = max(a, h.t[0] + (since or 0.0)), min(b, h.t[0] + (until if until is not None else 1e9))
        up = [q for q in up if a < q[0] <= b]
    hours = (b - a) / 3600
    return {"minutes": round(60 * hours, 2), "EXP an hour": sum(q[1] for q in up) / hours, "kills an hour": len(up) / hours} if hours > 0 else {}


def lasting(t, v, sign: int) -> list:
    """[(when, by how much)] of a number's changes to one side that stay for three looks: a misread digit does not."""
    out, cur = [], None
    for i, x in enumerate(v):
        if x is None:
            continue
        if cur is None:
            cur = x
        elif x != cur and all(q == x for q in v[i:i + 3]):
            if (x - cur) * sign > 0:
                out.append((float(t[i]), abs(x - cur)))
            cur = x
    return out


def hits(h, prices=()) -> list:
    """When the HP number fell, a buff's price ((HP, MP), ...) apart."""
    mp = lasting(h.t, h.mp, -1)
    return [t for t, n in lasting(h.t, h.hp, -1) if not any(n == a and any(abs(t - u) < 0.5 and m == b for u, m in mp) for a, b in prices)]


def casts(h) -> list:
    """When a cast's key went down, by the MP: every fall of the skill's cost (the commonest fall), at the press up to 0.45 s before it; of a held key 0.15 s before the fall."""
    q = [x for x in h.mp if x is not None]
    falls = [a - b for a, b in zip(q, q[1:]) if 4 <= a - b <= 60]
    if not falls:
        return []
    cost, out, last, used = max(set(falls), key=falls.count), [], None, set()
    down = np.array([t for t, role, d in h.keys if role == "attack" and d])
    for t, v in zip(h.t, h.mp):
        if v is None:
            continue
        if last is not None and last - v in (cost, cost - 3, cost - 6):                             # (MP that came back in the same look)
            j = int(np.searchsorted(down, t, "right")) - 1
            if j >= 0 and t - down[j] <= 0.45 and j not in used:
                used.add(j)
                out.append(float(down[j]))
            else:
                out.append(float(t) - 0.15)
        last = v
    return sorted(out)


def _places(h, graph) -> tuple:
    """Our place at every look, by the tracker's own code out of the feet and the keys: "s", "a", "r"; "?": not known."""
    place, held, k, p, n = Place(graph, Track()), set(), 0, [], []
    for t, me in zip(h.t, h.me):
        while k < len(h.keys) and h.keys[k][0] <= t:
            when, role, down = h.keys[k]
            (held.add if down else held.discard)(role)
            if down and role in GRAB:
                place.grab_t = when
            k += 1
        seen = place.update(float(t), None if me is None else tuple(me), held, keys_known=True)
        p.append(("s" if place.place == STAND else "r" if place.place == ROPE else "a") if seen else "?")
        n.append(place.node if seen else 0)
    return np.array(p), np.array(n)


def _filled(x, y, place, node) -> None:
    """A gap of 0.4 s or less in our place: a straight line; "in the air" when either side is."""
    for a, b in M.runs_of((place == "?") | np.isnan(x)):
        if a == 0 or b >= len(x) or b - a > 8 or abs(x[b] - x[a - 1]) > 220:
            continue
        w = np.arange(1, b - a + 1) / (b - a + 1)
        x[a:b], y[a:b] = x[a - 1] + w * (x[b] - x[a - 1]), y[a - 1] + w * (y[b] - y[a - 1])
        side = a - 1 if place[a - 1] == "a" else b
        place[a:b], node[a:b] = place[side], node[side]


def _still_there(g, side, climb, near, place, kills, casts_) -> list:
    """Per last kill in reach: the seconds from its star's arrival to a steady walk key, and to any walk, up or down key."""
    out, n, at = [], len(g), lambda t: int(min(len(g) - 1, max(0, np.searchsorted(g, t, "right") - 1)))
    for k, a in enumerate(kills):
        i, c = at(a), casts_[(casts_ > a - 1.6) & (casts_ <= a - 0.25)]
        j = at(c[-1] + M.ARRIVE_S) if len(c) else i
        if max(i, j) + 140 >= n or place[i] == "r":
            continue
        if not near[i + 6:i + 16].any() or (not (k + 1 < len(kills) and kills[k + 1] < a + 1.8) and not near[i + 24:i + 34].any() and near[i + 6]):
            walk = next(((q - j) * GRID_S for q in range(j, j + 120) if side[q] and (side[q:q + 8] == side[q]).all()), 6.0)
            out.append((walk, min(walk, next(((q - j) * GRID_S for q in range(j, j + 120) if climb[q:q + 2].all()), 6.0))))
    return out


def figures(h, map_id: int, sheet) -> dict:
    r, out = rates(h), dict.fromkeys(TEN + SAID)
    c = np.array(casts(h), float)
    g = np.arange(h.t[0], h.t[-1], GRID_S)
    i = np.searchsorted(h.t, g, "right") - 1
    old = g - h.t[i] > 0.12
    place, node = _places(h, map_of(map_id).graph)
    xy = np.array([(np.nan, np.nan) if q is None else q for q in h.me], float)[i]
    x, y, place, node = np.where(old, np.nan, xy[:, 0]), np.where(old, np.nan, xy[:, 1]), np.where(old, "?", place[i]), np.where(old, 0, node[i])
    _filled(x, y, place, node)
    of, minutes = M.grounds(map_id), (g[-1] - g[0]) / 60
    kills = lasting(h.t, h.exp, 1)
    kills = [t for t, v in kills if v <= 20 * np.median([q[1] for q in kills])]
    out["kills a minute"], out["casts a kill"] = len(kills) / minutes, len(c) / max(1, len(kills))
    # ---- floors: a kill belongs to the visit its last key was pressed in
    vis = M.visits(g, place, [of.get(int(k)) if p == "s" else None for k, p in zip(node, place)])
    key = [q[-1] if len(q := c[(c <= t - 0.25) & (c > t - 2.0)]) else t - 0.5 for t in kills]
    f = M.floors(vis, key, minutes)
    out |= {k: f[k] for k in TEN if k in f}
    out["failed moves in 10 minutes"] = 10 * sum(bool(re.search(r"go: .*planned again", s)) for s in h.lines) / minutes
    # ---- the last kill, the pauses
    left, right, up, down = (M._down(g, M.held(h.keys, role.__eq__, float(h.t[-1]))) for role in M.WALKS)
    near = np.zeros(len(g), bool)
    for k in range(len(g)):
        m = h.mobs[i[k]]
        if not old[k] and len(m) and not np.isnan(x[k]):
            d = np.where(np.abs(m[:, 1] - y[k]) <= M.LEVEL_PX, np.abs(m[:, 0] - x[k]), np.inf).min()
            near[k] = d <= sheet.reach
    ours = np.array([t for t in kills if ((c > t - 2.5) & (c <= t)).any()])
    last = np.array(_still_there(g, right.astype(int) - left.astype(int), up | down, near, place, ours, c), float).reshape(-1, 2)
    if len(last):
        out["already walking at the last kill"], out["still there 1 s after it"] = float(np.mean(last[:, 0] == 0)), float(np.mean(last[:, 1] > 1))
    v = np.full(len(g), np.nan)
    v[2:-2] = (x[4:] - x[:-4]) / (4 * GRID_S)
    v[np.abs(v) > 500] = np.nan
    busy = np.zeros(len(g) + 1, int)
    for t in c:
        busy[np.searchsorted(g, t)] += 1
        busy[np.searchsorted(g, t + 0.8, "right")] -= 1
    still = (place == "s") & (np.abs(np.nan_to_num(v, nan=99)) < 20) & ~(np.cumsum(busy)[:-1] > 0)
    out["pauses a minute"] = _pauses(g, still, h, c, place, x, v, minutes)
    # ---- what else they say
    prices = [(q.hp, q.mp) for q in sheet.buffs.values() if q.hp]
    out["hits a minute"] = 60 * len(hits(h, prices)) / (h.t[-1] - h.t[0]) if any(q is not None for q in h.hp) else None
    said = Counter(m[2].strip() for s in h.lines if (m := CAST.search(s)))
    if said:
        out["casts that hit nothing, %"] = 100 * (said["no mob in the box"] + said["no reaction"]) / sum(said.values())
        out["of them no mob in the box, %"] = 100 * said["no mob in the box"] / sum(said.values())
    out["EXP a kill"], out["mobs in view"] = r["EXP an hour"] / max(1e-9, r["kills an hour"]), float(np.mean([len(m) for m in h.mobs]))
    out["on ropes, %"] = 100 * float(np.mean(place == "r"))
    w = [(t, role) for t, role, d in h.keys if d and role in ("left", "right")]
    out["left / right turned an hour"] = sum(a != b and u - t < TURN_S for (t, a), (u, b) in zip(w, w[1:])) / minutes * 60
    return {**r, **out}


def _pauses(g, still, h, c, place, x, v, minutes: float) -> float | None:
    """sim_exam.py's: the stands of 0.3-3 s without a shot, a minute of play, over its whole minutes. Play: all but 3 s and more with no key and no way made, and 1 s and more with our place not known."""
    n = len(g)
    down = np.zeros(n + 1, int)
    for role in ("left", "right", "up", "down"):
        for a, b in M.runs_of(M._down(g, M.held(h.keys, role.__eq__, float(h.t[-1])))):
            down[a] += 1
            down[b] -= 1
    act = np.cumsum(down)[:-1] > 0
    around = lambda times, a, b: [(np.searchsorted(g, t - a), np.searchsorted(g, t + b, "right")) for t in times]      # noqa: E731
    for a, b in around(c, 0.1, 1.0) + around([t for t, _, d in h.keys if d], 0.1, 0.3):
        act[a:b] = True
    act |= (place == "a") | (np.abs(np.nan_to_num(v)) > 30)
    play = np.ones(n, bool)
    for mask, least in ((~act, 3.0), ((place == "?") | np.isnan(x), 1.0)):
        for a, b in M.runs_of(mask):
            if (b - a) * GRID_S >= least:
                play[a:b] = False
    window = (np.cumsum(play) * GRID_S // 60.0).astype(int)
    whole = int(np.sum(play) * GRID_S // 60.0)
    if not whole:
        return None
    return sum(0.3 <= (b - a) * GRID_S <= 3.0 and play[a] and window[a] < whole for a, b in M.runs_of(still)) / whole


__all__ = ["live", "of_run", "figures", "rates", "rises", "hits", "casts", "TEN", "SAID", "RATES"]
