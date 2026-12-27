"""THE ARENA WITH SEVERAL FLOORS = THE SIMULATOR (PLAN-movement MV-1; corrected in MV-2): tests/arena.py's closed loop - the real brain, Door, Motor on a
fake clock, our body by neuro/nav/body.py - on a whole map: every floor, rope and spawn point. A test fixture: it answers logic questions
(does the bot hunt on several floors, is it never stuck, do the marks hold it) and, since a live run has passed it (tools/brain/exam.py), compares new
code against old on the choice of place, the marks and the rhythm. ITS EXP AND KILLS AN HOUR ARE NOTHING OF THE GAME'S (stop rules 9 and M1).

    f = Floors("Neuralz", map_id=10001011, seed=3, marks=None).run(600.0)
    f.floors()      -> the gate's numbers

THE WORLD AS MEASURED (each on recordings; the parts' first code: F:/dev/maple-corpus/work/movement-plan/review/one-world/one_world.py), on for every run:
  the fill       `cap` mobs at most, an INPUT of the run; None: the capacity of docs/game_rules.md E2 (the footholds without the walls)
  the round      7.083 s after the last one if a mob died since; on a full map it waits for a death, then 0-1 s more (E2). New mobs on points drawn at
                 random among the free (no mob of their kind within 100 px)
  blows a kill   drawn a mob from the character's own on its recordings (tests/world/blows.json, made by tools/brain/world_blows.py); a kind not on
                 them: its HP / `power`; `power` None: the least one cast must do to explain the kinds that are
  their walks    how long a mob walks and stands, and what follows, drawn from five recordings (tests/world/mob_legs.json); a flying kind drifts
  a hit          a mob that outlives it: 19 px back, held 0.62 s, then it comes at us (COMES of them) for 0.7-4 s; no other mob comes
  a miss         MISS of the stars at a living mob do nothing
  a touch        arena.py's, but HIT_SHARE of them is a hit; a hit does not throw us off a rope
  told late      the dying state DEAD_LOOK_S after the star lands, our HP number HP_S after the hit, the EXP number at the landing
  the card       `CARD`: the picture is D old, the brain's keys come `work` after the frame, L (the host's belief of D) begins at L0 and is
                 learned by the real card/lateness.py: the brain's clock is the arrival less L, as card/hunt.py's
  our place      the real tracker's (track/us.Place) from whole px and our keys, and OUR NAME TAG HIDDEN by the map's scenery where a recording of
                 the map says so (tests/world/tag_holes.json)
  Still made up: no other players, the start floor, no false mobs, no broken ids, no lost camera, no Lie Detector, the key board's jitter.
- THE PICTURE: the game's own camera (neuro/nav/camera.py, measured: our feet low in the picture, the floor above in view and the one below not),
  the 700 px over the HUD's bar, the minimap's window over its corner: `view`, and which mobs are seen.
- `drops`: every so many seconds, standing with the body free, the floor is taken away under us (down to the next one): how the marks' way home is
  asked for.
- `film`: set to a list before `run`, it is given a hunt's record (ticks.jsonl's rows as card/hunt.py writes them): tools/brain/exam.py reads it.
"""
import json
import math
import random
from collections import Counter, deque
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from arena import ASSETS, DT, POTION, Arena
from neuro.brain.utility.where import Where
from neuro.card.lateness import Lateness
from neuro.motor import gestures as G
from neuro.nav.body import AIR, STAND
from neuro.nav.camera import Camera
from neuro.nav.navmap import NavMap
from neuro.track.graph import PLACES
from neuro.track.us import GRAB, Place

DATA = Path(__file__).resolve().parent / "world"
W, H = 1366.0, 700.0
MINIMAP = (0.0, 0.0, 215.0, 195.0)
BORN_S, BLOCK, NEAR_S = 0.9, 100.0, 8.0
ROUND_S, FULL_S = 7.083, 7.07
KNOCK_S, HELD_S = 0.2, 0.62             # a hit mob slides back this long, and is held this long
COME_S = (0.7, 1.1, 1.6, 2.2, 3.0, 4.0)
CARD = {"D": 0.040, "work": 0.027, "L0": 0.067}         # 17 live card hunts: a jump key -> the first look in the air 107 ms
EXP_AFTER_KEY = (0.44, 0.47, 0.49, 0.50, 0.52, 0.54, 0.55, 0.56, 0.58, 0.60, 0.61, 0.63, 0.64, 0.66)  # s, the killing key -> the EXP number (N5)
WHOSE = {"Neuralz": "recorded/Neuralz-2026-12-22"}      # a live profile -> the recorded one its blows were read on


def capacity(m: dict) -> int:
    """docs/game_rules.md E2's formula: the spans of the footholds WITHOUT the walls."""
    f = [v for v in _values(m["footholds"]) if v["x1"] != v["x2"]]
    xs, ys = [v[k] for v in f for k in ("x1", "x2")], [v[k] for v in f for k in ("y1", "y2")]
    w, h = max(800, max(xs) - min(xs) - 40), max(600, max(ys) - min(ys) + 330 - 450)
    return max(1, min(40, math.floor(w * h * float(m.get("mobRate") or 1.0) / 128000 + 1e-6)))


def _values(x):
    return x.values() if isinstance(x, dict) else x


def _data(name: str) -> dict:
    return json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))


def blows_of(character) -> dict:
    """{mob kind: {casts that hit a kill: kills}} of a character on its recordings; {}: none."""
    name = character if isinstance(character, str) else f"recorded/{character.path.stem}"
    row = _data("blows").get(WHOSE.get(name, name))
    return {} if row is None else {int(k): {int(n): c for n, c in v.items()} for k, v in row["blows"].items()}


def _hp(kind: int) -> float:
    """A mob kind's HP by the client's files (the registry holds the kinds of the map in play only)."""
    m = json.loads((ASSETS / "mobs" / str(kind) / "mob.json").read_text(encoding="utf-8"))
    return float(m["info"]["maxHP"])


def two_marks(map_id: int, reach: float = 250.0) -> frozenset:
    """Platform mode's marks for the gate: of the grounds a reach long and more with spawn points and at most `NEAR_S` apart
    each way, middle to middle, the two with the most points - by the map's own geometry."""
    from neuro.brain.utility.places import Places
    from neuro.brain.utility.mover import Ways
    from neuro.config import Config
    from neuro.nav.body import Motion
    from neuro.track.graph import Graph
    p = Places(Graph.for_map(map_id, ASSETS, edges=False), Config().utility)
    p.cut(reach)
    n = Counter(p.ground_of(int(x)) for x in p.g.spawn_node)
    big = [k for k, g in enumerate(p.grounds) if n[k] and g.length >= reach]
    ways, mid = Ways(p, Motion(125.0, 125.0, 555.0, 2000.0), Config()), {}
    for k in big:
        x = (p.grounds[k].lo + p.grounds[k].hi) / 2
        mid[k] = min(np.flatnonzero(p.ground[p.point_place] == k), key=lambda i: abs(p.px[i] - x))
    secs = {a: ways.secs(int(p.point_node[mid[a]]), float(p.px[mid[a]])) for a in big}
    a, b = max(((a, b) for a in big for b in big if a < b and max(secs[a][mid[b]], secs[b][mid[a]]) <= NEAR_S),
               key=lambda ab: (n[ab[0]] + n[ab[1]], ab))
    return frozenset({p.grounds[a].nodes[0], p.grounds[b].nodes[0]})


class Floors(Arena):
    COMES, MISS, HIT_SHARE = 0.97, 0.026, 0.24          # N5: 35 of 36; 7 of 273; 12 hits of 51 touches
    EXP_S, DEAD_LOOK_S, HP_S = 0.0, 0.18, 0.42          # N5: the EXP number 0.11 s BEFORE our landing (0 is the nearest); 172 deaths; 12 hits

    def __init__(self, character, power=None, map_id=10001011, seed=1, marks=None, drops=None, active=(), start=None, cap=None, **kw):
        g_node = start
        if g_node is None:                      # where we start: the floor with the most spawn points (of the marks)
            from neuro.track.graph import Graph
            g = Graph.for_map(map_id, ASSETS, edges=False)
            n = Counter(int(x) for x in g.spawn_node if marks is None or int(x) in marks)
            g_node = n.most_common(1)[0][0]
        self.map = json.loads((ASSETS / "maps" / str(map_id) / "map.json").read_text(encoding="utf-8"))
        self.cap = cap or capacity(self.map)
        self.blows, self.legs = blows_of(character), _data("mob_legs")
        self.births: list = []                  # (when told, the event)
        self.last_round, self.deaths_since, self.waiting = 0.0, 0, False
        self.dead_ids: list = []                # the mobs we killed, in order
        super().__init__(character, power, active, map_id=map_id, node=g_node, seed=seed, **kw)
        self.nav = NavMap(dict(self.graph.platforms), list(self.nav.ropes), list(self.nav.walls), [], self.nav.cfg)  # the
        #                                         tracker's floors: where the client stores one twice it names one
        self.sim.nav = self.nav
        p = self.nav.platforms[g_node]
        self.body.put(STAND, (p.left + p.right) / 2, p.y_at((p.left + p.right) / 2), node=g_node)
        for k in ("up", "down"):
            self.key_role.setdefault(k, k)
        self.camera = Camera(self.graph.bounds)
        self.camera.run(0.0, self.body.x, self.body.y)
        c = self.brain.combat
        self.marks = None if marks is None else frozenset(marks)
        c.where = Where(self.style, self.cfg, c.hz, self.reg, self.graph, self.marks, self.brain.likeness)
        c.where.model.set_profile(self.prof)
        self.brain.look.area = self.marks
        self.drops, self.next_drop, self.dropped = drops, drops or math.inf, []
        self.by_ground: Counter = Counter()     # kills by the ground we threw from
        self.away: list = []                    # [off the marks since, until, node, the way home's seconds foretold then]
        self.gone_wrong: list = []              # a `go` or an approach to an unmarked place
        self.lines: list = []
        self.events_log: list = []
        self.where_s: Counter = Counter()       # seconds by what the goal was doing
        self.lone: list = []                    # seconds standing with nothing done, a stretch each
        self.film: list | None = None           # (the module's text)
        self.exp_steps: list = []               # (when the EXP number changes on a recording, by how much) of every kill
        self.died = self.late_stop = None
        self.down_at_end: list = []
        # ---- the picture through the card, our place by the tracker
        self.D, self.work, self.L = CARD["D"], CARD["work"], CARD["L0"]
        self.late = Lateness(self.cfg.check, self.L, self.roles.get("jump"), lambda: self.reg.get("us.swing_s"))
        self.motor.lateness = self.brain.look.late = self.L
        self.looks: deque = deque()             # (the look's number, us, mobs, view) of the pictures not shown yet
        self.n_look, self.hurt = 0, []          # `hurt`: (when our HP number falls, by how much)
        self.track, self.t_held, self.t_face = Place(self.graph, self.cfg.track), set(), 1
        holes = _data("tag_holes").get(str(map_id)) or {"cells": {}, "seconds": [0.0]}
        self.cells = {tuple(map(int, k.split(","))): v for k, v in holes["cells"].items()}
        self.hole_s, self.hole_rng = holes["seconds"], random.Random(1000 + seed)
        self.hidden, self.hole_cell, self.hides = 0, None, False
        self.exp_rng = random.Random(7 + seed)
        self.running = True

    # ---- the mobs ------------------------------------------------------------------------------------------------
    def _spawn(self, sp: int) -> None:
        """(arena.py fills its one floor at the start: here the map fills up to `cap` at each round.)"""
        if sp == 0 and not self.mobs:
            g = self.graph
            self.points = [(float(x), float(y), int(k), int(n)) for x, y, k, n in
                           zip(g.spawn_x, g.spawn_y, g.spawn_kind, g.spawn_node) if int(n) in self.nav.platforms]
            self.cast_power = self.power or max((_hp(k) / max(v, key=v.get) for k, v in self.blows.items()), default=None)
            self._round(0.0)

    def _hits(self, kind: int) -> int:
        """The casts that this mob takes."""
        d = self.blows.get(kind)
        if d:
            return self.rng.choices(list(d), list(d.values()))[0]
        if self.cast_power is None:
            return 2
        return max(1, math.ceil(float(self.reg.get(f"mob.{kind}.hp") or 1) / self.cast_power - 1e-9))

    def _round(self, t: float) -> None:
        order = list(range(len(self.points)))
        self.rng.shuffle(order)
        for i in order:
            if sum(m["state"] != "dying" for m in self.mobs) >= self.cap:
                break
            x, y, kind, node = self.points[i]
            if any(m["kind"] == kind and abs(m["x"] - x) <= BLOCK and abs(m["y"] - y) <= BLOCK for m in self.mobs):
                continue
            hits = self._hits(kind)
            b = self.reg.get(f"mob.{kind}.body_box") or [-25, -40, 25, 0]
            fly = bool(self.reg.get(f"mob.{kind}.fly"))
            p = self.nav.platforms[node]
            way = self.rng.choice((-1, 1))
            self.mobs.append({"id": self.next_id, "kind": kind, "sp": i, "x": x, "y": y if fly else p.y_at(p.clamp(x)), "home": x,
                              "hy": y, "node": node, "fly": fly, "hits": hits, "left": hits, "state": "live", "until": 0.0,
                              "dir": way, "way": way, "leg_until": 0.0, "comes_until": 0.0, "back": 0, "aggro": False, "died": -9.0,
                              "half": float(max(-b[0], b[2], 0)), "body": (float(b[0]), float(b[1]), float(b[2])),
                              "v": float(self.reg.get(f"mob.{kind}.speed") or 60.0)})
            if t > 0:
                self.births.append((t + BORN_S + CARD["D"], {"ev": "mob_new", "id": self.next_id, "kind": kind, "how": "faded in"}))
            self.next_id += 1
        self.last_round, self.deaths_since = t, 0

    def _leg(self, m, t: float, way: int) -> None:
        """Its next walk (way +-1) or stand (0), as long as one drawn from the recordings."""
        m["way"] = m["dir"] = way
        u, (secs, still) = self.rng.random(), self.legs["walk" if way else "stand"]
        m["leg_until"] = t + next((s for s, v in zip(secs, still) if v <= u), secs[-1])

    def _mobs_step(self, t: float, dt: float) -> None:
        me, r = self.sim.b, self.rng
        for m in self.mobs:
            if m["state"] == "dying":
                continue
            p = self.nav.platforms[m["node"]]
            lo, hi = (p.left + 20, p.right - 20) if p.right - p.left > 60 else ((p.left + p.right) / 2,) * 2
            if m["state"] == "hit":
                if not m["fly"] and t < m["until"] - (HELD_S - KNOCK_S):
                    m["x"] = min(max(m["x"] + m["back"] * 19.0 / KNOCK_S * dt, lo), hi)
                    m["y"] = p.y_at(m["x"])
                if t >= m["until"]:
                    m["state"] = "live"
                continue
            if m["fly"]:
                if t >= m["leg_until"]:
                    m["dir"], m["leg_until"] = r.choice((-1, 0, 1)), t + r.uniform(0.6, 3.0)
                m["x"] = min(max(m["x"] + m["dir"] * m["v"] * dt, m["home"] - 150), m["home"] + 150)
                m["y"] = m["hy"] + 30 * math.sin(t + m["id"])
                continue
            if t < m["comes_until"]:
                d = me.x - m["x"]
                if abs(d) > 60 or not m["dir"]:
                    m["dir"] = 1 if d > 0 else -1
            elif t >= m["leg_until"]:
                self._leg(m, t, r.choice((-1, 0, 1)) if not m["leg_until"] else r.choice((-1, 1)) if not m["way"]
                          else 0 if r.random() < self.legs["stand after a walk"] else -m["dir"])
            nx = m["x"] + m["dir"] * m["v"] * dt
            if not lo <= nx <= hi and m["dir"] and t >= m["comes_until"]:
                self._leg(m, t, 0 if r.random() < self.legs["stand at an edge"] else 1 if nx < lo else -1)
            m["x"] = min(max(nx, lo), hi)
            m["y"] = p.y_at(m["x"])
        if t >= self.safe_until:
            m = next((m for m in self.mobs if m["state"] != "dying" and self._on_us(m)), None)
            if m is not None:
                self._touch(t, m)

    def _touch(self, t: float, m) -> None:
        hp, n = self.hp, self.hits_taken
        super()._touch(t, m)
        if self.hits_taken > n:
            self.hurt.append((t + self.HP_S, hp - self.hp))
            if self.hp <= 0 and self.died is None:
                self.died = round(t, 2)

    def _floor_y(self, x: float) -> float:
        b = self.sim.b
        p = self.nav.platforms.get(b.platform if b.platform is not None else self.node)
        return p.y_at(p.clamp(x))

    def _on_us(self, m) -> bool:
        me, (left, top, right) = self.sim.b, m["body"]
        return m["x"] + left <= me.x <= m["x"] + right and -20 <= m["y"] - me.y <= -top

    def _in_band(self, facing: int):
        me = self.sim.b
        x0, x1, up, half, widen = self.reg["us.throw_band"]
        best = None
        for m in self.mobs:
            if m["state"] == "dying":
                continue
            d = (m["x"] - me.x) * facing
            left, top, right = m["body"]
            lo, hi = (d + left, d + right) if facing > 0 else (d - right, d - left)
            if hi < x0 or lo > x1:
                continue
            h = half + widen * (min(hi, x1) - x0)
            feet = m["y"] - me.y
            if feet + top <= -up + h and feet >= -up - h and (best is None or abs(d) < best[1]) and not self._lip(m):
                best = (m, abs(d))
        return best

    def _lip(self, m) -> bool:
        lip = self.reg.get("us.throw_lip")
        if lip is None or m["fly"]:
            return False
        hand, theta, higher = (float(v) for v in lip)
        me = self.sim.b
        p = self.nav.platforms[self.node]
        if p.y_at(p.clamp(me.x)) - m["y"] <= higher:
            return False
        ax, ay, bx, by = me.x, me.y - hand, m["x"], m["y"] + m["body"][1] / 2.0
        n = max(2, int(abs(bx - ax) / 2.0))
        k = np.arange(1, n) / n
        gx, gy = np.array([p.segs[0].x1] + [s.x2 for s in p.segs], float), np.array([p.segs[0].y1] + [s.y2 for s in p.segs], float)
        v = ay + (by - ay) * k - np.interp(ax + (bx - ax) * k, gx, gy, left=np.nan, right=np.nan)
        v = v[~np.isnan(v)]
        return bool(len(v) and v.max() > theta)

    def _cast(self, t: float, held: bool) -> None:
        n = len(self.casts)
        super()._cast(t, held)
        if len(self.casts) > n:
            self.casts[-1]["ground"] = self.brain.combat.where.P.ground_of(self.node)
            self.casts[-1]["home"] = self.brain.combat.where.home(self.node)

    def _land(self, m) -> None:
        if m["state"] == "dying" or self.rng.random() < self.MISS:
            return
        k = self.kills
        super()._land(m)
        m["aggro"] = False
        if self.kills > k:
            m["died"], self.deaths_since = self.wt, self.deaths_since + 1
            self.dead_ids.append(m["id"])
            c = next((c for c in reversed(self.casts) if c["target"] == m["id"]), None)
            if c is not None:
                self.by_ground[c["ground"]] += 1
            self.exp_steps.append(((c["t"] if c else self.wt - 0.4) + self.exp_rng.choice(EXP_AFTER_KEY),
                                   int(self.reg.get(f"mob.{m['kind']}.exp") or 1)))
        else:
            m["until"], m["back"] = self.wt + HELD_S, -1 if self.sim.b.x > m["x"] else 1
            if self.rng.random() < self.COMES:
                m["comes_until"] = self.wt + HELD_S + self.rng.choice(COME_S)
                m["way"], m["leg_until"] = 1, m["comes_until"]

    # ---- the world ------------------------------------------------------------------------------------------------
    def _world(self, until: float) -> None:
        while self.wt < until - 1e-12:
            t = min(until, self.wt + DT)
            dt = t - self.wt
            b = self.sim.b
            was_air = b.state == "air"
            self._move(t)
            if was_air and b.state != "air":
                self.landings.append({"t": t, "x": round(b.x, 1), "what": "hit" if self.thrown else self._jump_what, "floor": b.state == "ground"})
                self.thrown = False
            if b.state == "ground":
                self.node = b.platform
            self.camera.run(t, b.x, b.y)
            self._mobs_step(t, dt)
            self.wt = t
            if b.state == "ground" and self.takeoff_at is None and t >= self.swing_until:
                self._early = []
                if t >= self.next_drop and self.brain.combat.where.home(self.node):
                    if self.nav.below(b.x, b.y + 4) is not None:
                        node = b.platform
                        self.body.put(AIR, b.x, b.y)
                        self.body.through = node
                        self.dropped.append(round(t, 2))
                        self.next_drop = t + self.drops
            if self.holds and "attack" in self.down and b.state == "ground" and self.swing_until <= t and self.swing_until > -math.inf:
                self._cast(self.swing_until, True)
            if self.todo:
                due = sorted(x for x in self.todo if x[0] <= t)
                if due:
                    self.todo = [x for x in self.todo if x[0] > t]
                    for _, _, what in due:
                        what()
            full = sum(m["state"] != "dying" for m in self.mobs) >= self.cap
            if not self.waiting and t >= self.last_round + FULL_S and not self.deaths_since and full:
                self.next_round, self.waiting = math.inf, True          # a full map: the round waits for a death
            if self.waiting and self.deaths_since:
                self.waiting, self.next_round = False, t + self.rng.random()
            if t >= self.next_round:
                self._round(t)
                self.next_round = t + ROUND_S

    def _advance(self, until: float) -> None:
        """The world on to `until`; the pictures the card shows later are taken on the way."""
        while self.running and self.n_look / self.fps - self.D <= until + 1e-9:
            super()._advance(max(0.0, self.n_look / self.fps - self.D, self.wt))
            self.looks.append((self.n_look, *self._view(), self.view))
            self.n_look += 1
        super()._advance(until)

    # ---- what the tracker would hand the brain -------------------------------------------------------------------
    def picture(self) -> tuple:
        x, y = self.camera.x, self.camera.y
        return (x, y, x + W, y + H), ((x + MINIMAP[0], y + MINIMAP[1], x + MINIMAP[2], y + MINIMAP[3]),)

    def _view(self) -> tuple:
        """The world as a picture of now shows it: a death and our HP number told late."""
        b = self.sim.b
        slots = {}
        for use in POTION:
            if use in self.roles:
                n = self.left[use]
                slots[self.roles[use]] = {"kind": "item" if n else "empty", "id": 1 if n else None, "amount": n or None}
        place = {"ground": "stand", "rope": "rope"}.get(b.state, "air")
        self.hurt = [x for x in self.hurt if x[0] > self.wt]
        hp = min(self.hp_max, self.hp + sum(x[1] for x in self.hurt))
        us = {"seen": True, "x": b.x, "y": b.y, "place": place, "node": {"stand": b.platform, "rope": b.rope}.get(place, 0) or 0,
              "from_node": self.node, "facing": self.belief, "act": "stand", "vx": b.vx, "vy": b.vy, "hp": [hp, self.hp_max],
              "mp": [self.mp, self.mp_max], "exp": self.exp, "slots": slots}
        (x0, y0, x1, y1), holes = self.view = self.picture()
        mobs = []
        for m in self.mobs:
            y = m["y"] - 20
            seen = (x0 <= m["x"] < x1 and y0 <= y < y1
                    and not any(h[0] <= m["x"] < h[2] and h[1] <= y < h[3] for h in holes))
            state, hp = m["state"], None if m["left"] == m["hits"] else m["left"] / m["hits"]
            if state == "dying" and self.wt - m["died"] < self.DEAD_LOOK_S:
                state, hp = "hit", None if m["hits"] == 1 else 1 / m["hits"]
            state = state if seen else "offscreen"
            mobs.append(SimpleNamespace(id=m["id"], kind=m["kind"], x=m["x"], y=m["y"], node=m["node"], state=state, confirmed=True,
                                        seen=seen and state in ("live", "hit"), hp=hp, vx=self._speed(m, seen)))
        return us, mobs

    def _tag_hidden(self, us) -> bool:
        """Our name tag behind the map's scenery in this look."""
        if self.hidden > 0:
            self.hidden -= 1
            return True
        c, r = (int(us["x"] // 60), int(us["y"] // 60)), self.hole_rng
        if c != self.hole_cell:
            self.hole_cell, (n, u) = c, self.cells.get(c, (1, 0))
            hides = r.random() < 1.6 * u / n                        # (1.6: the share unseen of the user's own path on that recording)
            self.hides = hides and u / n >= 0.5                     # (a cell that hides us for as long as we are in it)
            if hides and not self.hides:
                self.hidden = max(0, round(r.choice(self.hole_s) * self.fps) - 2)
                return True
        return self.hides or bool(self.cells) and r.random() < (0.0026 if us["place"] != "air" else 0.010)

    def _told(self, us, t: float, keys) -> tuple:
        """-> (the brain's `us`: what the tracker makes of the picture, our feet as the tag reader gives them)."""
        for e in keys:
            (self.t_held.add if e["down"] else self.t_held.discard)(e["key"])
            if e["down"] and e["key"] in GRAB:
                self.track.grab_t = max(self.track.grab_t, e["t"])
            if e["down"] and e["key"] in G.WALK:
                self.t_face = 1 if e["key"] == "right" else -1
        at = None if self._tag_hidden(us) else (float(math.floor(us["x"] + 0.5)), float(math.floor(us["y"] + 0.5)))
        p, out = self.track, dict(us)
        seen = p.update(t, at, self.t_held, True)
        if p.x is None:
            return {**out, "seen": False}, at
        out.update(seen=seen, x=p.x, y=p.y, place=PLACES[p.place], node=p.node, from_node=p.from_node, vx=p.vx, vy=p.vy, facing=self.t_face)
        return out, at

    def tick(self) -> bool:
        n, tk = self.ticks, self.ticks / self.fps                    # tk: the look's arrival
        self.ticks += 1
        self._advance(tk)
        while self.looks[0][0] < n:
            self.looks.popleft()
        _, us, mobs, view = self.looks.popleft()
        ids = {m.id for m in mobs if m.seen}
        told = [e for t, e in self.births if t <= tk]
        self.births = [x for x in self.births if x[0] > tk]
        if self.late.step():
            self.L = self.motor.lateness = self.brain.look.late = self.late.L
        self._advance(tk + self.work)
        keys = self.motor.tick(tk - self.L)
        if self.buffs is not None:
            self.buffs.update(tk)
            self._body()
        us, at = self._told(us, tk - self.L, keys)
        why = self.late.look(tk, keys, us["seen"], us["place"], us["y"], us["hp"][0])
        if why and self.late_stop is None:
            self.late_stop = [round(tk, 2), why]
        if self.film is not None:
            self.film.append({"obs": {"t": round(tk - self.L, 4), "me_map": at, "mp_now": us["mp"][0], "exp_points": 0, "cam": [view[0][0], view[0][1]],
                                      "mobs": [{"id": m.id, "mob": m.kind, "x": round(m.x, 1), "y": round(m.y, 1), "platform": m.node, "state": m.state,
                                                "unseen": 0} for m in mobs]}, "mode": "COMBAT", "timings": {}})
        acts, stop = self.brain.step(tk - self.L, us, mobs, keys, [e for e in told if e["id"] in ids],
                                     None if self.buffs is None else self.buffs.until, self.expected, view)
        s, c = self.brain.situation, self.brain.combat
        if self.film is not None:                                   # which goal had the look (the exam leaves the rests out)
            self.film[-1]["timings"]["u"] = {"fg": self.brain.log.get("fg")}
            w = ((self.brain.log.get("goals") or {}).get("combat") or {}).get("terms", {}).get("where") or {}
            self.film[-1]["timings"]["u"]["goals"] = {"combat": {"terms": {"where": {k: w[k] for k in ("moves", "body") if k in w}}}}
        for ch in self.brain.log.get("choices", ()):            # THE FENCE: every option on offer at a choice
            if ch["goal"] == "combat":
                for o in c.opts:
                    d = o.data
                    if (d["do"] == "go" and not c.where.home(d["pick"].node)) or (d["do"] == "approach" and not c.where.home(s.floor)):
                        self.gone_wrong.append((round(tk, 2), o.name))
        if self.marks is not None and s.seen and s.place == "stand":
            home = c.where.home(s.floor)
            if not home and (not self.away or self.away[-1][1] is not None):
                w = c.where
                secs = w.ways.secs(int(s.floor), float(s.x))
                marked = [w.home(int(n)) for n in w.P.point_node]
                self.away.append([tk, None, int(s.floor), float(secs[marked].min())])
            elif home and self.away and self.away[-1][1] is None:
                self.away[-1][1] = tk
        self.where_s[self.brain.log["goals"]["combat"]["terms"]["state"] if self.brain.log.get("goals") else "-"] += 1 / self.fps
        quiet = s.place == "stand" and s.t >= s.free_at and c.way is None and not c.walk and not acts
        if quiet:
            self.lone[-1:] = [self.lone[-1] + 1 / self.fps] if self.lone else [1 / self.fps]
        elif not self.lone or self.lone[-1]:
            self.lone.append(0.0)
        self.lines += [(round(tk, 2), x) for x in self.brain.lines()]
        self.events_log += [(round(tk, 2), x) for x in self.brain.events()]
        if stop is not None:
            self.stop = stop
            self.motor.release_all()
            return False
        self.door.see(s)
        self.door.do(acts, s)
        return True

    def run(self, seconds: float) -> "Floors":
        return super().run(seconds)

    def let_go(self) -> list:
        """The end: every key up; what is still down half a second later (`down_at_end`). The world goes no further after it."""
        self.motor.release_all()
        self.running = False
        self._advance(self.now[0] + 0.5)
        self.down_at_end = sorted(self.down)
        return self.down_at_end

    # ---- the gate's numbers --------------------------------------------------------------------------------------
    def floors(self) -> dict:
        c, w = self.brain.combat, self.brain.combat.where
        ms = sorted(self.brain.ms)
        n = Counter({"/".join(map(str, w.P.grounds[k].nodes)): v for k, v in self.by_ground.items()})
        away = [[round(a, 1), None if b is None else round(b - a, 1), x, round(y, 1)] for a, b, x, y in self.away]
        end, leash = self.ticks / self.fps, self.brain.combat.where.cfg.leash_s[1]
        late = [a for a, (t, till, _, way) in zip(away, self.away) if (end if till is None else till) - t > leash + way + 15.0]
        q = lambda v, p: round(v[min(len(v) - 1, int(p * len(v)))], 3) if v else None            # noqa: E731
        lone = sorted(x for x in self.lone if x > 0)
        return {"kills": self.kills, "grounds": dict(n.most_common()), "stuck": c.stats["stuck"], "casts": len(self.casts),
                "touches": len(self.touches), "hits": self.hits_taken, "fell": self.fell, "stop": self.stop,
                "died": self.died, "late_stop": self.late_stop, "L": round(self.L, 4),
                "go": {k[4:]: v for k, v in c.stats.items() if k.startswith("go: ")}, "asked": c.stats["where: asked"],
                "failed": dict(c.links), "failed_twice": c.stats["links that failed twice"], "away": away, "late_home": late,
                "drops": len(self.dropped),
                "wrong": self.gone_wrong[:5], "wrong_n": len(self.gone_wrong), "c": round(w.c, 2), "r": round(w.r, 3),
                "dry_lines": sum("dry" in x for _, x in self.lines), "ms": [q(ms, 0.5), q(ms, 0.9), q(ms, 0.99), round(ms[-1], 2)],
                "states": {k: round(v / self.seconds, 3) for k, v in self.where_s.most_common()},
                "quiet": [q(lone, 0.5), q(lone, 0.9), round(lone[-1], 1) if lone else None]}
