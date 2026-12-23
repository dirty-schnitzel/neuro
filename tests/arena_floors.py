"""THE ARENA WITH SEVERAL FLOORS (PLAN-movement step MV-1): tests/arena.py's closed loop - the real brain, Door, Motor on a
fake clock, today's physics (nav/sim.py) - on a whole map: every floor, rope and spawn point. A test fixture, no simulator:
it answers logic questions only (does the bot hunt on several floors, is it never stuck, do the marks hold it), ITS EXP AND
KILLS AN HOUR ARE NOTHING OF THE GAME'S (stop rules 9 and M1).

    f = Floors("Neuralz", map_id=10001011, seed=3, marks=None).run(600.0)      # `power` None: two casts a kill (N5: 2.01)
    f.floors()      -> the gate's numbers

Beyond arena.py's text, as simply as the questions allow:
- THE MOBS: `cap` of them at most (docs/game_rules.md E2: the map's size x its mobRate), every `ROUND_S` new ones on spawn
  points drawn at random among the free (no mob of their kind within 100 px); each walks on its own floor chain; a flying
  kind drifts around its point. A birth and a death are told as the tracker tells them (`mob_new` "faded in", 0.9 s late;
  the dying state).
- THE PICTURE: 1366 x 700 around us, held inside the map's bounds, the minimap's window over its corner: `view`, and
  which mobs are seen.
- OUR BODY on ropes: up and down climb (the registry's climb speed), the jump key with a side leaps off. A slope stepped
  into from the air is landed on (arena.py's own repair of nav/sim.py, for every floor). In the air the map's
  sides stop us, 25 px inside its outermost footholds (docs/game_rules.md A9; nav/sim.py has none), and a wall our feet pass
  at any height of the step (nav/sim.py asks at the step's end only: past a floor's walled end at its very corner). Without
  them a mob's throw carried us out of the map. The client's 25 px stubs under each floor's ends stop no flight (PLAN-movement,
  F on N5: the user flies through them); a wall that rises over a floor's end does.
- `drops`: every so many seconds, standing with the body free, the floor is taken away under us (down to the next one): how
  the marks' way home is asked for.
"""
import copy
import math
from collections import Counter
from types import SimpleNamespace

import numpy as np

import neuro.nav.sim as simmod
from arena import ASSETS, DT, POTION, ROUND_S, START_S, Arena
from neuro.brain.utility.where import Where
from neuro.motor import gestures as G
from neuro.nav.navmap import NavMap

W, H = 1366.0, 700.0
MINIMAP = (0.0, 0.0, 215.0, 195.0)
BORN_S, BLOCK, NEAR_S = 0.9, 100.0, 8.0


def capacity(m: dict) -> int:
    """docs/game_rules.md E2's formula."""
    xs = [f[k] for f in _values(m["footholds"]) for k in ("x1", "x2")]
    ys = [f[k] for f in _values(m["footholds"]) for k in ("y1", "y2")]
    b = m.get("vrBounds") or {}
    left, right = b.get("left", min(xs)), b.get("right", max(xs))
    top, bottom = b.get("top", min(ys)), b.get("bottom", max(ys))
    w, h = max(right - left - 40.0, 800.0), max(bottom - top + 330.0 - 450.0, 600.0)
    return int(min(max(w * h * float(m.get("mobRate") or 1.0) / 128000.0, 1), 40))


def _values(x):
    return x.values() if isinstance(x, dict) else x


def two_marks(map_id: int, reach: float = 250.0) -> frozenset:
    """Platform mode's marks for the gate: of the grounds a reach long and more with spawn points and at most `NEAR_S` apart
    each way, middle to middle, the two with the most points - by the map's own geometry."""
    from neuro.brain.utility.places import Places
    from neuro.brain.utility.way import Roads
    from neuro.config import Config, Nav
    from neuro.track.graph import Graph
    p = Places(Graph.for_map(map_id, ASSETS, edges=False), Config().utility)
    p.cut(reach)
    n = Counter(p.ground_of(int(x)) for x in p.g.spawn_node)
    big = [k for k, g in enumerate(p.grounds) if n[k] and g.length >= reach]
    roads, mid = Roads(p, Nav()), {}
    for k in big:
        x = (p.grounds[k].lo + p.grounds[k].hi) / 2
        mid[k] = min(np.flatnonzero(p.ground[p.point_place] == k), key=lambda i: abs(p.px[i] - x))
    secs = {a: roads.secs(int(p.point_node[mid[a]]), float(p.px[mid[a]])) for a in big}
    a, b = max(((a, b) for a in big for b in big if a < b and max(secs[a][mid[b]], secs[b][mid[a]]) <= NEAR_S),
               key=lambda ab: (n[ab[0]] + n[ab[1]], ab))
    return frozenset({p.grounds[a].nodes[0], p.grounds[b].nodes[0]})


def standing(nav) -> list:
    """The walls that rise over a floor's end, each with all the pieces it is stacked of; the stubs that hang under one are out."""
    ends = [(q.left, q.segs[0].y1) for q in nav.platforms.values()] + [(q.right, q.segs[-1].y2) for q in nav.platforms.values()]
    out, stack = [], []
    for w in [*sorted(nav.walls, key=lambda w: (w.x1, w.y1)), None]:
        if stack and (w is None or w.x1 != stack[-1].x1 or w.y1 > stack[-1].y2):
            if any(abs(stack[0].x1 - x) <= 2 and stack[0].y1 < y - 2 <= max(v.y2 for v in stack) for x, y in ends):
                out += stack
            stack = []
        stack.append(w)
    return out


class Floors(Arena):
    def __init__(self, character, power=None, map_id=10001011, seed=1, marks=None, drops=None, active=(), start=None, cap=None, **kw):
        import json
        g_node = start
        if g_node is None:                      # where we start: the floor with the most spawn points (of the marks)
            from neuro.track.graph import Graph
            g = Graph.for_map(map_id, ASSETS, edges=False)
            n = Counter(int(x) for x in g.spawn_node if marks is None or int(x) in marks)
            g_node = n.most_common(1)[0][0]
        self.map = json.loads((ASSETS / "maps" / str(map_id) / "map.json").read_text(encoding="utf-8"))
        self.cap = cap or capacity(self.map)
        self.births: list = []                  # (when told, the event)
        super().__init__(character, power, active, map_id=map_id, node=g_node, seed=seed, **kw)
        self.nav = NavMap(dict(self.graph.platforms), list(self.nav.ropes), list(self.nav.walls), [], self.nav.cfg)  # the
        #                                         tracker's floors: where the client stores one twice it names one
        p, open_air = self.nav.platforms[g_node], copy.copy(self.nav)       # (the brain's own links are way.Roads')
        open_air.walls = standing(self.nav)
        self.sim = simmod.Sim(open_air, g_node, (p.left + p.right) / 2)
        xs = [f[k] for f in _values(self.map["footholds"]) for k in ("x1", "x2")]
        self.sides = min(xs) + 25.0, max(xs) - 25.0
        for k in ("up", "down"):
            self.key_role.setdefault(k, k)
        c = self.brain.combat
        self.marks = None if marks is None else frozenset(marks)
        c.where = Where(self.style, self.cfg, c.hz, self.reg, self.graph, self.marks, self.brain.likeness)
        self.brain.look.area = self.marks
        self.drops, self.next_drop, self.dropped = drops, drops or math.inf, []
        self.by_ground: Counter = Counter()     # kills by the ground we threw from
        self.away: list = []                    # [off the marks since, until, node, the way home's seconds foretold then]
        self.gone_wrong: list = []              # a `go` or an approach to an unmarked place
        self.lines: list = []
        self.events_log: list = []
        self.where_s: Counter = Counter()       # seconds by what the goal was doing
        self.lone: list = []                    # seconds standing with nothing done, a stretch each
        self.thrown_from: dict = {}

    # ---- the mobs ------------------------------------------------------------------------------------------------
    def _spawn(self, sp: int) -> None:
        """(arena.py fills its one floor at the start: here the map fills up to `cap` at each round.)"""
        if sp == 0 and not self.mobs:
            g = self.graph
            self.points = [(float(x), float(y), int(k), int(n)) for x, y, k, n in
                           zip(g.spawn_x, g.spawn_y, g.spawn_kind, g.spawn_node) if int(n) in self.nav.platforms]
            self._round(0.0)

    def _round(self, t: float) -> None:
        order = list(range(len(self.points)))
        self.rng.shuffle(order)
        for i in order:
            if sum(m["state"] != "dying" for m in self.mobs) >= self.cap:
                break
            x, y, kind, node = self.points[i]
            if any(m["kind"] == kind and abs(m["x"] - x) <= BLOCK and abs(m["y"] - y) <= BLOCK for m in self.mobs):
                continue
            hits = 2 if self.power is None else max(1, math.ceil(float(self.reg.get(f"mob.{kind}.hp") or 1) / self.power))
            b = self.reg.get(f"mob.{kind}.body_box") or [-25, -40, 25, 0]
            fly = bool(self.reg.get(f"mob.{kind}.fly"))
            p = self.nav.platforms[node]
            self.mobs.append({"id": self.next_id, "kind": kind, "sp": i, "x": x, "y": y if fly else p.y_at(p.clamp(x)), "home": x,
                              "hy": y, "node": node, "fly": fly, "hits": hits, "left": hits, "state": "live", "until": 0.0,
                              "dir": self.rng.choice((-1, 1)), "walk_until": 0.0, "aggro": False,
                              "half": float(max(-b[0], b[2], 0)), "body": (float(b[0]), float(b[1]), float(b[2])),
                              "v": float(self.reg.get(f"mob.{kind}.speed") or 60.0)})
            if t > 0:
                self.births.append((t + BORN_S, {"ev": "mob_new", "id": self.next_id, "kind": kind, "how": "faded in"}))
            self.next_id += 1

    def _mobs_step(self, t: float, dt: float) -> None:
        me = self.sim.b
        for m in self.mobs:
            if m["state"] == "dying":
                continue
            if m["state"] == "hit":
                if t >= m["until"]:
                    m["state"] = "live"
                continue
            p = self.nav.platforms[m["node"]]
            if m["aggro"] and abs(me.y - m["y"]) < 200:
                d = me.x - m["x"]
                if abs(d) > 60 or not m["dir"]:
                    m["dir"] = 1 if d > 0 else -1
            elif t >= m["walk_until"]:
                m["dir"] = self.rng.choice((-1, 0, 1))
                m["walk_until"] = t + self.rng.uniform(0.6, 3.0)
            nx = m["x"] + m["dir"] * m["v"] * dt
            if m["fly"]:
                m["x"] = min(max(nx, m["home"] - 150), m["home"] + 150)
                m["y"] = m["hy"] + 30 * math.sin(t + m["id"])
                continue
            lo, hi = (p.left + 20, p.right - 20) if p.right - p.left > 60 else ((p.left + p.right) / 2,) * 2
            if not lo <= nx <= hi:
                m["dir"] = -m["dir"]
            m["x"] = min(max(nx, lo), hi)
            m["y"] = p.y_at(m["x"])
        if t >= self.safe_until:
            m = next((m for m in self.mobs if m["state"] != "dying" and self._on_us(m)), None)
            if m is not None:
                self._touch(t, m)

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
        k = self.kills
        super()._land(m)
        if self.kills > k:
            c = next((c for c in reversed(self.casts) if c["target"] == m["id"]), None)
            if c is not None:
                self.by_ground[c["ground"]] += 1

    # ---- our body ------------------------------------------------------------------------------------------------
    def _key(self, role: str, down: bool) -> None:
        super()._key(role, down)
        if role == "jump" and down and self.sim.b.state == "rope" and self.takeoff_at is None:
            self.takeoff_at, self._jump_new = self.wt + float(self.reg["us.takeoff_lag_s"]), False

    def _body(self) -> None:
        super()._body()
        simmod.CLIMB_SPEED = float(self.reg.get("us.climb_speed") or 125.0)

    def _sides(self, x0: float, y0: float) -> None:
        """In the air, x0, y0 -> where the step took us: held at the map's sides and at a wall between."""
        b = self.sim.b
        lo, hi = self.sides
        x = min(max(b.x, min(lo, x0)), max(hi, x0))
        for w in self.sim.nav.walls:
            if w.y1 < max(y0, b.y) and w.y2 > min(y0, b.y) and (min(x0, x) < w.x1 < max(x0, x) or (
                    x0 == w.x1 and x != x0 and not any(p.left <= x <= p.right and w.y1 <= p.y_at(x) <= w.y2 + 1 for p in
                                                       self.nav.platforms.values()))):      # from its very line: only onto its floor
                x = x0
        if x != b.x:
            b.x, b.vx = x, 0.0

    def _world(self, until: float) -> None:
        while self.wt < until - 1e-12:
            t = min(until, self.wt + DT)
            dt = t - self.wt
            b = self.sim.b
            swinging = self.wt < self.swing_until
            keys = set()
            if not (swinging and b.state == "ground"):
                keys = {k for k in (*G.WALK, "up", "down") if k in self.down}
                walk = [k for k in G.WALK if k in keys]
                if len(walk) == 1 and not swinging:
                    self.facing = 1 if walk[0] == "right" else -1
            if self.takeoff_at is not None and self.wt >= self.takeoff_at:
                self.takeoff_at = None
                if b.state in ("ground", "rope"):
                    b.held = b.held - {"jump"}
                    keys.add("jump")
            if b.state == "ground" and abs(b.vx) < 20 and "jump" not in keys:
                late = float(self.reg["us.takeoff_lag_s"]) + START_S
                keys = {k for k in keys if k not in G.WALK or self.wt - self.walk_since[k] >= late}
            was_air, x0, y0 = b.state == "air", b.x, b.y
            self.sim.step(keys, dt)
            b = self.sim.b
            if was_air and b.state == "air":
                self._sides(x0, y0)
            if b.state == "air" and (was_air or self.thrown):   # into a rising slope, going up it or down: landed on it
                for p in self.nav.platforms.values():
                    if (p.id != b.through and p.left <= x0 <= p.right and p.left <= b.x <= p.right
                            and y0 <= p.y_at(x0) + 1e-6 and b.y >= p.y_at(b.x) + (1e-6 if b.vy < 0 else 0.0)):
                        b.y, b.state, b.platform, b.vx, b.vy, b.through = p.y_at(b.x), "ground", p.id, 0.0, 0.0, None
                        break
            if was_air and b.state != "air":
                self.thrown = False
            if b.state == "ground":
                self.node = b.platform
            self._mobs_step(t, dt)
            self.wt = t
            if b.state == "ground" and self.takeoff_at is None and t >= self.swing_until:
                self._early = []
                if "jump" in self.down and self._jump_new:
                    self._jump_new = False
                    self.takeoff_at = t + float(self.reg["us.takeoff_lag_s"])
                if t >= self.next_drop and self.brain.combat.where.home(self.node):
                    if self.nav.below(b.x, b.y + 4) is not None:
                        b.state, b.through, b.platform, b.vy, b.vx = "air", b.platform, None, 0.0, 0.0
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
            if t >= self.next_round:
                self.next_round += ROUND_S
                self._round(t)

    # ---- what the tracker would hand the brain -------------------------------------------------------------------
    def picture(self) -> tuple:
        b, g = self.sim.b, self.graph.bounds
        x = min(max(b.x - W / 2, g["left"]), max(g["right"] - W, g["left"]))
        y = min(max(b.y - H * 0.55, g["top"] - 200), max(g["bottom"] + 150 - H, g["top"] - 200))
        return (x, y, x + W, y + H), ((x + MINIMAP[0], y + MINIMAP[1], x + MINIMAP[2], y + MINIMAP[3]),)

    def _view(self) -> tuple:
        b = self.sim.b
        slots = {}
        for use in POTION:
            if use in self.roles:
                n = self.left[use]
                slots[self.roles[use]] = {"kind": "item" if n else "empty", "id": 1 if n else None, "amount": n or None}
        place = {"ground": "stand", "rope": "rope"}.get(b.state, "air")
        us = {"seen": True, "x": b.x, "y": b.y, "place": place, "node": {"stand": b.platform, "rope": b.rope}.get(place, 0) or 0,
              "from_node": self.node, "facing": self.belief, "act": "stand", "vx": b.vx, "vy": b.vy, "hp": [self.hp, self.hp_max],
              "mp": [self.mp, self.mp_max], "exp": self.exp, "slots": slots}
        (x0, y0, x1, y1), holes = self.view = self.picture()
        mobs = []
        for m in self.mobs:
            y = m["y"] - 20
            seen = (x0 <= m["x"] < x1 and y0 <= y < y1
                    and not any(h[0] <= m["x"] < h[2] and h[1] <= y < h[3] for h in holes))
            state = m["state"] if seen else "offscreen"
            mobs.append(SimpleNamespace(id=m["id"], kind=m["kind"], x=m["x"], y=m["y"], node=m["node"], state=state, confirmed=True,
                                        seen=seen and state in ("live", "hit"),
                                        hp=None if m["left"] == m["hits"] else m["left"] / m["hits"]))
        return us, mobs

    def tick(self) -> bool:
        tk = self.ticks / self.fps
        self.ticks += 1
        self._advance(tk)
        us, mobs = self._view()
        view = self.view
        ids = {m.id for m in mobs if m.seen}
        told = [e for t, e in self.births if t <= tk]
        self.births = [x for x in self.births if x[0] > tk]
        self._advance(tk + 0.020)
        keys = self.motor.tick(tk)
        if self.buffs is not None:
            self.buffs.update(tk)
            self._body()
        acts, stop = self.brain.step(tk, us, mobs, keys, [e for e in told if e["id"] in ids],
                                     None if self.buffs is None else self.buffs.until, self.expected, view)
        s, c = self.brain.situation, self.brain.combat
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
                secs = w.roads.secs(int(s.floor), float(s.x))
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
        saved = simmod.CLIMB_SPEED
        try:
            return super().run(seconds)
        finally:
            simmod.CLIMB_SPEED = saved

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
                "go": {k[4:]: v for k, v in c.stats.items() if k.startswith("go: ")}, "asked": c.stats["where: asked"],
                "failed": dict(c.links), "failed_twice": c.stats["links that failed twice"], "away": away, "late_home": late,
                "drops": len(self.dropped),
                "wrong": self.gone_wrong[:5], "wrong_n": len(self.gone_wrong), "c": round(w.c, 2), "r": round(w.r, 3),
                "dry_lines": sum("dry" in x for _, x in self.lines), "ms": [q(ms, 0.5), q(ms, 0.9), q(ms, 0.99), round(ms[-1], 2)],
                "states": {k: round(v / self.seconds, 3) for k, v in self.where_s.most_common()},
                "quiet": [q(lone, 0.5), q(lone, 0.9), round(lone[-1], 1) if lone else None]}
