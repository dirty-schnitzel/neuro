"""W: A WORLD ON ITS OWN (the simulator's plan): the rules of the simulator of before (tests/arena_floors.py, git until 2026-12-28), every number kept, with no brain, Motor, tracker, card delay or report in it.
A prototype to measure speed and sameness with (its programs: git until then), not the engine. Nothing here imports tests/ or neuro/brain.

    s = Setup("Neuralz", 10001011)                          the character's facts and the map, read once (~1 s)
    w = World(s, None, cap=13, step=1/60);  w.reset(seed)   (World("Neuralz", 10001011, cap=13) makes its own Setup)
    w.key(t, "attack", True)                                a key of ours at t: the world goes on to t first. Roles: left right up down jump attack hp mp
    w.run(until);  w.state();  w.obs();  w.events
HOW IT RUNS
  our body      neuro/nav/body.py as it is, asked at the grid's steps and at each event's own moment.
  a mob         a leg (place, time, speed, the leg's end): `_at(m, t)` is the only thing that moves it, called when somebody needs its place. Each has its own random
                numbers, so what is asked, and when, does not change what it does.
  the grid      k x `step`: only here touches are looked at, comers turned, and an attack key held through a landing cast. `lazy`: grid steps at which nothing of
                that can happen are left out (`_quiet`: no mob can have reached us by then at the greatest speeds there are).
  the rest      stars taken and landing, MP, HP, the dead removed, rounds, a swing's end: at their own moment (`Floors`: at the end of the 5 ms step they fall in).
EVENTS  tuples (what, t, ...): cast (held, facing, x, y) | target (cast's t, mob, distance) | hit (mob, kind, left) | miss (mob) | kill (mob, kind, exp) | touch (mob, hit, hp lost) | birth (mob, kind)
LEFT OUT, as nothing in the compared runs uses it: buffs cast in the run (`active` ones run all the time), `drops`, the numbers told late (the picture's matter)."""
import bisect
import heapq
import json
import math
import random
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from neuro import profile  # noqa: E402
from neuro.config import Body as Rules, Config  # noqa: E402
from neuro.nav.body import AIR, ROPE, STAND, Body, KeyLog, Terrain, motion_of  # noqa: E402
from neuro.nav.camera import Camera  # noqa: E402
from neuro.track import facts as F  # noqa: E402
from neuro.track.graph import Graph  # noqa: E402

ASSETS, DATA = ROOT / "assets" / "mcw", ROOT / "tests" / "world"
W, H, MINIMAP = 1366.0, 700.0, (215.0, 195.0)
BLOCK, ROUND_S, FULL_S, FIRST_ROUND = 100.0, 7.083, 7.07, 7.1
KNOCK_S, KNOCK_PX, HELD_S = 0.2, 19.0, 0.62
COME_S = (0.7, 1.1, 1.6, 2.2, 3.0, 4.0)
COMES, MISS, HIT_SHARE, TOUCH_S, GONE_S = 0.97, 0.026, 0.24, 1.5, 0.78
POTION, POTION_S = {"hp": 100, "mp": 200}, 0.5
WHOSE = {"Neuralz": "recorded/Neuralz-2026-12-22"}
INF = math.inf
SLIDE, HELD, COME, WALK, FLY, DYING = range(6)
NEAR, PER = 40, 8
US = 16


class Kind:
    __slots__ = ("id", "v", "left", "top", "right", "fly", "exp", "hurt", "blows")


class Setup:
    """Everything that does not change in a run."""

    def __init__(self, character: str, map_id: int, active=(), power=None):
        cfg = Config()
        prof, reg = profile.load(character), F.base(cfg)
        F.add_profile(reg, prof, active=tuple(active))
        m = json.loads((ASSETS / "maps" / str(map_id) / "map.json").read_text(encoding="utf-8"))
        files = {}
        for s in m.get("mobs") or []:
            p = ASSETS / "mobs" / str(s["id"]) / "mob.json"
            if s["id"] not in files and p.exists():
                files[s["id"]] = json.loads(p.read_text(encoding="utf-8"))
        from neuro.track.kinds import kinds
        kinds(files, [], reg)
        self.graph = g = Graph.for_map(map_id, ASSETS, edges=False)
        self.map, self.motion = Terrain(g), motion_of(reg)
        self.points = [(float(x), float(y), int(k), int(n)) for x, y, k, n in zip(g.spawn_x, g.spawn_y, g.spawn_kind, g.spawn_node) if int(n) in self.map.floors]
        count: dict = {}
        for n in g.spawn_node:
            count[int(n)] = count.get(int(n), 0) + 1
        self.start = max(count, key=count.get)                  # (the first of the most, as Counter.most_common)
        fh = m["footholds"]
        fh = [v for v in (fh.values() if isinstance(fh, dict) else fh) if v["x1"] != v["x2"]]
        xs, ys = [v[k] for v in fh for k in ("x1", "x2")], [v[k] for v in fh for k in ("y1", "y2")]
        w, h = max(800, max(xs) - min(xs) - 40), max(600, max(ys) - min(ys) + 330 - 450)
        self.capacity = max(1, min(40, math.floor(w * h * float(m.get("mobRate") or 1.0) / 128000 + 1e-6)))
        row = json.loads((DATA / "blows.json").read_text(encoding="utf-8")).get(WHOSE.get(character, character))
        blows = {} if row is None else {int(k): {int(n): c for n, c in v.items()} for k, v in row["blows"].items()}
        hp = lambda k: float(json.loads((ASSETS / "mobs" / str(k) / "mob.json").read_text(encoding="utf-8"))["info"]["maxHP"])  # noqa: E731
        cast_power = power or max((hp(k) / max(v, key=v.get) for k, v in blows.items()), default=None)
        self.kinds = {}
        for k in {p[2] for p in self.points}:
            q = self.kinds[k] = Kind()
            b = reg.get(f"mob.{k}.body_box") or [-25, -40, 25, 0]
            q.id, q.left, q.top, q.right, q.fly = k, float(b[0]), float(b[1]), float(b[2]), bool(reg.get(f"mob.{k}.fly"))
            q.v, q.exp = float(reg.get(f"mob.{k}.speed") or 60.0), int(reg.get(f"mob.{k}.exp") or 1)
            q.hurt = round(1.15 * float(reg.get(f"mob.{k}.touch_damage") or 1))
            d = blows.get(k) or {2 if cast_power is None else max(1, math.ceil(float(reg.get(f"mob.{k}.hp") or 1) / cast_power - 1e-9)): 1}
            n, total, q.blows = sum(d.values()), 0, []
            for hits, c in d.items():
                total += c
                q.blows.append((total / n, hits))
        legs = json.loads((DATA / "mob_legs.json").read_text(encoding="utf-8"))
        self.legs = {k: ([-v for v in legs[k][1]], legs[k][0]) for k in ("walk", "stand")}    # (-share still going: rising, for bisect)
        self.stand_after, self.stand_edge = legs["stand after a walk"], legs["stand at an edge"]
        attack = next(s for s in prof.skills if s.key == self._attack_key(prof))
        self.cost, self.holds = int(reg[f"skill.{attack.name}.mp"]), bool(attack.hold)
        self.swing, self.lag, self.mp_lag = (float(reg[k]) for k in ("us.swing_s", "us.takeoff_lag_s", "us.cast_lag_s"))
        self.band, self.lip = tuple(float(v) for v in reg["us.throw_band"]), reg.get("us.throw_lip")
        self.flight = tuple((cfg.events.flight.get(reg.get("us.weapon_class")) or {}).get("hit", (0.57, 0.0013)))
        self.fast = max(cfg.body.throw_px_s, cfg.body.leap_side * self.motion.walk)     # our greatest speed sideways
        self.active = tuple(active)
        self.ground = {i: (np.array(f.xs, float), np.array(f.ys, float)) for i, f in self.map.floors.items()}

    @staticmethod
    def _attack_key(prof):
        from neuro.motor.gestures import roles_of
        return roles_of(prof)["attack"]


class Mob:
    __slots__ = ("id", "k", "node", "f", "lo", "hi", "x", "t", "s", "nt", "ph", "way", "leg", "come", "rc", "hits", "left", "back", "home", "hy", "held_y", "r", "died")


class World:
    HP, MP = 532, 422

    def __init__(self, character, map_id=None, cap=None, active=(), power=None, step=1 / 60, lazy=True, body_step=None):
        """`character`: a Setup, or a profile's name with `map_id`. `body_step`: config Body.step_s for this world (None: as it is)."""
        s = self.s = character if isinstance(character, Setup) else Setup(character, map_id, active, power)
        self.cap, self.step, self.lazy = cap or s.capacity, step, lazy
        self.rules = Rules() if body_step is None else Rules(step_s=body_step)
        self.camera = Camera(s.graph.bounds)
        self._o = np.zeros(US + NEAR * PER, np.float32)
        self._list = [0.0] * US
        self.reset(1)

    def reset(self, seed: int) -> "World":
        s = self.s
        self.rng = random.Random(seed)
        self.t, self.g, self.log = 0.0, 0, KeyLog()                              # g: the grid's last step
        self.body = b = Body(s.map, self.log, s.motion, s.lag, self.rules)
        f = s.map.floors[s.start]
        x = (f.left + f.right) / 2
        b.put(STAND, x, f.y(x), node=s.start)
        self.node, self.down, self.last_walk, self.facing, self.belief = s.start, set(), None, 1, 1
        self.swing_until, self.hp, self.mp, self.left = -INF, self.HP, self.MP, {"hp": 200, "mp": 200}
        self.safe_until, self.near_at, self.fell = 0.0, 0.0, None
        self.todo, self.n = [], 0
        self.mobs, self.live, self.next_id, self.comers = {}, 0, 1, []
        self.last_round, self.deaths, self.waiting, self.kills, self.exp = 0.0, 0, False, 0, 0
        self.events = []
        self.camera.x = None
        self.camera.run(0.0, b.x, b.y)
        self._round(0.0)
        self.next_round, self.full_at = FIRST_ROUND, FULL_S
        return self

    # ---- the mobs -----------------------------------------------------------------------------------------------
    def _round(self, t: float) -> None:
        s, order = self.s, list(range(len(self.s.points)))
        self.rng.shuffle(order)
        for m in self.mobs.values():
            self._at(m, t)
        for i in order:
            if self.live >= self.cap:
                break
            x, y, kind, node = s.points[i]
            if any(m.k.id == kind and abs(self._at(m, t) - x) <= BLOCK and abs(self._y(m, t) - y) <= BLOCK for m in self.mobs.values()):
                continue
            m, k = Mob(), s.kinds[kind]
            m.r = r = random.Random(self.rng.getrandbits(48))
            u = r.random()
            m.id, m.k, m.node, m.f = self.next_id, k, node, s.map.floors[node]
            m.hits = m.left = next((h for p, h in k.blows if u < p), k.blows[-1][1])
            a, b = m.f.left, m.f.right
            m.x, m.t, m.s, m.nt, m.home, m.hy = x, t, 0.0, t, x, y
            m.lo, m.hi = (x - 150, x + 150) if k.fly else (a + 20, b - 20) if b - a > 60 else ((a + b) / 2,) * 2
            m.x = min(max(x, m.lo), m.hi)
            m.ph, m.way, m.leg, m.come, m.rc, m.back, m.died = FLY if k.fly else WALK, 9, 0.0, 0.0, INF, 0, INF     # way 9: no leg drawn yet
            self.mobs[m.id] = m
            self.live += 1
            self.next_id += 1
            self.events.append(("birth", t, m.id, kind))
        self.last_round, self.deaths, self.near_at = t, 0, t

    def _leg(self, m, t: float, way: int) -> None:
        still, secs = self.s.legs["walk" if way else "stand"]
        i = bisect.bisect_left(still, -m.r.random())                            # the first whose share still going <= u
        m.way, m.leg = way, t + secs[min(i, len(secs) - 1)]
        self._go(m, t)

    def _go(self, m, t: float) -> None:
        """Its walk from now: until its leg's end or the floor's."""
        m.ph, m.t, m.s = WALK, t, m.way * m.k.v
        m.nt = min(m.leg, t + ((m.hi - m.x) / m.s if m.s > 0 else (m.lo - m.x) / m.s)) if m.s else m.leg

    def _at(self, m, t: float) -> float:
        """Mob m's x at t (t never goes back past its last event)."""
        while m.nt <= t:
            te, x = m.nt, m.x + m.s * (m.nt - m.t)
            m.x, m.t, ph, r = m.lo if x < m.lo else m.hi if x > m.hi else x, te, m.ph, m.r
            if ph == WALK:
                if m.way == 9:
                    self._leg(m, te, r.choice((-1, 0, 1)))
                elif te < m.leg:                                                # the floor's end
                    self._leg(m, te, 0 if r.random() < self.s.stand_edge else -1 if m.way > 0 else 1)
                else:
                    self._leg(m, te, r.choice((-1, 1)) if not m.way else 0 if r.random() < self.s.stand_after else -m.way)
            elif ph == FLY:
                m.s = r.choice((-1, 0, 1)) * m.k.v
                m.leg = m.nt = te + r.uniform(0.6, 3.0)
            elif ph == SLIDE:
                m.ph, m.s, m.nt = HELD, 0.0, te + HELD_S - KNOCK_S
            elif ph == HELD:
                if m.k.fly:
                    m.ph, m.nt = FLY, max(m.leg, te)
                    m.s = m.back                                                # (the drift it had)
                elif te < m.come:
                    m.ph, m.nt, m.rc = COME, m.come, te
                elif m.way != 9 and m.leg > te:                                  # (one that does not come goes on with its walk)
                    self._go(m, te)
                else:
                    m.ph, m.s, m.nt = WALK, 0.0, te
                    m.leg = min(m.leg, te)
            elif ph == COME:
                m.ph, m.rc, m.way, m.leg, m.nt = WALK, INF, (1 if m.s > 0 else -1), te, te
        x = m.x + m.s * (t - m.t)
        return m.lo if x < m.lo else m.hi if x > m.hi else x

    def _y(self, m, t: float) -> float:
        if m.k.fly:
            return m.held_y if m.ph in (HELD, DYING) else m.hy + 30 * math.sin(t + m.id)
        f = m.f
        return f.ys[0] + f.slope[0] * (self._at(m, t) - f.xs[0]) if len(f.xs) == 2 else f.y(self._at(m, t))

    def _come(self, t: float) -> None:
        """The mobs that come at us: which way, when that can have changed."""
        b, far, keep = self.body, self.s.fast, []
        for m in self.comers:
            if m.ph == DYING:
                continue
            if t < m.nt and t < m.rc:
                keep.append(m)
                continue
            x = self._at(m, t)
            if m.ph == COME:
                d = b.x - x
                if abs(d) > 60 or not m.s:
                    s = m.k.v if d > 0 else -m.k.v
                    if s != m.s:
                        m.x, m.t = (x, t) if m.s else (m.x, m.t)                # (it sets off where its hold ended)
                        m.s = s
                x = self._at(m, t)
                room = 60 + (d if m.s > 0 else -d)                              # px until it is 60 past us
                m.rc = t + max(0.0, room - 24) / (m.k.v + far)
                keep.append(m)
            elif t < m.come:
                m.rc = m.nt                                                     # held yet
                keep.append(m)
        self.comers = keep

    def _touches(self, t: float) -> None:
        """A live mob's body on us; and until when none can be (`near_at`)."""
        b, far = self.body, self.s.fast
        bx, by, soon = b.x, b.y, INF
        for m in self.mobs.values():
            if m.ph == DYING:
                continue
            k = m.k
            d = bx - (self._at(m, t) if m.nt <= t else m.x + m.s * (t - m.t))
            gap = k.left - d if d < k.left else d - k.right if d > k.right else 0.0
            wait = (gap - 24) / (far + (k.v if k.v > 95 else 95.0))
            if wait > 1.0:                                                      # (far off: its height does not matter)
                if wait < soon:
                    soon = wait
                continue
            x = self._at(m, t)
            d, y = bx - x, self._y(m, t) - by
            if k.left <= d <= k.right and -20 <= y <= -k.top:
                self._touch(t, m, x)
                self.near_at = t
                return
            gap = -20 - y if y < -20 else y + k.top if y > -k.top else 0.0
            up = (gap - 24) / 900.0
            wait = wait if wait > up else up
            if wait < soon:
                soon = wait
        self.near_at = t + (soon if soon > 0 else 0.0)

    def _touch(self, t: float, m, x: float) -> None:
        self.safe_until = t + TOUCH_S
        hit = self.rng.random() < HIT_SHARE
        self.events.append(("touch", t, m.id, hit, m.k.hurt if hit else 0))
        if hit:
            self.hp = max(0, self.hp - m.k.hurt)
            self.body.throw(1 if self.body.x >= x else -1)                      # (off a rope it throws nobody)

    # ---- our keys -----------------------------------------------------------------------------------------------
    def _later(self, t: float, what, *a) -> None:
        self.n += 1
        heapq.heappush(self.todo, (t, self.n, what, a))

    def key(self, t: float, role: str, down: bool) -> None:
        self.run(t)
        t = self.t
        self.log.key(t, role, down)
        if len(self.log.ev) > 400:
            self._trim(t - 5.0)
        if not down:
            self.down.discard(role)
            return
        self.down.add(role)
        if role == "left" or role == "right":
            self.last_walk, self.belief = role, 1 if role == "right" else -1
        elif role == "attack":
            if t >= self.swing_until and self.body.mode != ROPE:
                self._cast(t, False)
        elif role[:2] in POTION and self.left[role[:2]] > 0 and role.split(":")[0] in POTION:
            self.left[role[:2]] -= 1
            self._later(t + POTION_S, self._drink, role[:2])

    def _drink(self, use) -> None:
        setattr(self, use, min(self.HP if use == "hp" else self.MP, getattr(self, use) + POTION[use]))

    def _trim(self, t0: float) -> None:
        """The key log's old end: nothing reads it (Body looks back a swing at most; `at` needs each key's last state)."""
        q = self.log
        q.ev = q.ev[bisect.bisect_left(q.ev, t0, key=lambda e: e[0]):]
        q.by = {k: v[max(0, bisect.bisect_left(v, t0, key=lambda e: e[0]) - 2):] for k, v in q.by.items()}
        q.holds = q.holds[-8:]

    def _cast(self, t: float, held: bool) -> None:
        s = self.s
        self.swing_until = t + s.swing
        self.log.hold(t, t + s.swing)
        if self.mp < s.cost:
            return
        self.events.append(("cast", t, held, self.facing, self.body.x, self.body.y))
        self._later(t + (0.0 if held else s.lag), self._take, t, self.facing)
        self._later(t + s.mp_lag, self._pay)

    def _pay(self) -> None:
        self.mp -= self.s.cost

    def _take(self, tc: float, facing: int) -> None:
        """The game takes the attack key: the nearest live mob whose body is in the star's band, not behind the lip."""
        t, b, best, bd = self.t, self.body, None, INF
        x0, x1, up, half, widen = self.s.band
        for m in self.mobs.values():
            if m.ph == DYING:
                continue
            d, k = (self._at(m, t) - b.x) * facing, m.k
            lo, hi = (d + k.left, d + k.right) if facing > 0 else (d - k.right, d - k.left)
            if hi < x0 or lo > x1 or abs(d) >= bd:
                continue
            h, feet = half + widen * (min(hi, x1) - x0), self._y(m, t) - b.y
            if feet + k.top <= -up + h and feet >= -up - h and not self._lip(m, t):
                best, bd = m, abs(d)
        if best is not None:
            self.events.append(("target", t, tc, best.id, bd))
            self._later(tc + self.s.flight[0] * self.s.swing + self.s.flight[1] * bd, self._land, best)

    def _lip(self, m, t: float) -> bool:
        lip = self.s.lip
        if lip is None or m.k.fly:
            return False
        hand, theta, higher = lip
        b, y = self.body, self._y(m, t)
        if self.s.map.floors[self.node].y(b.x) - y <= higher:
            return False
        ax, ay, bx, by = b.x, b.y - hand, self._at(m, t), y + m.k.top / 2.0
        n = max(2, int(abs(bx - ax) / 2.0))
        k = np.arange(1, n) / n
        v = ay + (by - ay) * k - np.interp(ax + (bx - ax) * k, *self.s.ground[self.node], left=np.nan, right=np.nan)
        v = v[~np.isnan(v)]
        return bool(len(v) and v.max() > theta)

    def _land(self, m) -> None:
        t = self.t
        if m.ph == DYING:
            return
        if self.rng.random() < MISS:
            self.events.append(("miss", t, m.id))
            return
        x = self._at(m, t)
        if m.k.fly:
            m.held_y = self._y(m, t)
        m.left -= 1
        if m.left <= 0:
            m.x, m.t, m.s, m.nt, m.ph, m.died = x, t, 0.0, INF, DYING, t
            self.kills, self.exp, self.live, self.deaths = self.kills + 1, self.exp + m.k.exp, self.live - 1, self.deaths + 1
            self.events.append(("kill", t, m.id, m.k.id, m.k.exp))
            self._later(t + GONE_S, self.mobs.pop, m.id)
            if self.waiting:                                                    # the full map's round waited for this death
                self.waiting, self.next_round = False, t + self.rng.random()
            return
        self.events.append(("hit", t, m.id, m.k.id, m.left))
        if m.k.fly:
            m.back, m.x, m.t, m.s, m.ph, m.nt = m.s if m.ph == FLY else m.back, x, t, 0.0, HELD, t + HELD_S
        else:
            m.x, m.t, m.s, m.ph, m.nt = x, t, (-1 if self.body.x > x else 1) * KNOCK_PX / KNOCK_S, SLIDE, t + KNOCK_S
        if m.r.random() < COMES:
            m.come = t + HELD_S + m.r.choice(COME_S)
        if m.come > t and not m.k.fly:
            m.rc = t + HELD_S
            if m not in self.comers:
                self.comers.append(m)

    # ---- time ---------------------------------------------------------------------------------------------------
    def _quiet(self, t: float) -> int:
        """The next grid step at which a touch, a comer's turn or a cast out of a landing can come."""
        g = self.g + 1
        if "attack" in self.down or "left" in self.down and "right" in self.down:
            return g
        t = max(self.near_at, self.safe_until)
        for m in self.comers:
            x = m.rc if m.rc < m.nt else m.nt
            if x < t:
                t = x
        return max(g, math.ceil(t / self.step - 1e-9)) if t < self.t + 60 else g

    def run(self, until: float) -> None:
        while self.t < until - 1e-12:
            g = self._quiet(self.t) if self.lazy else self.g + 1
            grid = g * self.step
            t = grid
            if self.todo and self.todo[0][0] < t:
                t = self.todo[0][0]
            if self.t < self.swing_until < t:
                t = self.swing_until
            if self.next_round < t:
                t = self.next_round
            if self.full_at < t:
                t = self.full_at
            on = t == grid
            if t > until:
                t, on = until, grid <= until
            if t < self.t:
                t = self.t                                                      # (a held cast after a landing: its star is due already)
            b, down = self.body, self.down
            if down and self.t >= self.swing_until:                             # our facing
                r, l = "right" in down, "left" in down
                if r != l:
                    self.facing = 1 if r else -1
                elif r and b.mode == AIR:
                    self.facing = 1 if self.last_walk == "right" else -1
            b.run(t)
            if b.mode == STAND:
                self.node = b.node
            elif b.y > 5000:
                self.fell = t
                raise RuntimeError("fell out of the map")
            self.t = t
            if on:
                self.g = g
                if self.comers:
                    self._come(t)
                if t >= self.safe_until and t >= self.near_at:
                    self._touches(t)
            if (on or t == self.swing_until) and self.swing_until <= t and "attack" in down and self.s.holds and b.mode == STAND and self.swing_until > -INF:
                self._cast(self.swing_until, True)
            while self.todo and self.todo[0][0] <= t:
                _, _, what, a = heapq.heappop(self.todo)
                what(*a)
            if t >= self.full_at:
                self.full_at = INF
                if not self.deaths and self.live >= self.cap:                   # a full map: the round waits for a death
                    self.waiting, self.next_round = True, INF
            if t >= self.next_round:
                self._round(t)
                self.next_round, self.full_at = t + ROUND_S, t + FULL_S

    # ---- what others read ---------------------------------------------------------------------------------------
    def state(self) -> dict:
        t, b = self.t, self.body
        return {"t": t, "x": b.x, "y": b.y, "vx": b.vx, "vy": b.vy, "mode": b.mode, "node": b.node, "facing": self.facing, "hp": self.hp, "mp": self.mp, "exp": self.exp,
                "swing": max(0.0, self.swing_until - t),
                "mobs": [{"id": m.id, "kind": m.k.id, "x": self._at(m, t), "y": self._y(m, t), "node": m.node, "left": m.left, "hits": m.hits, "died": m.died,
                          "state": "dying" if m.ph == DYING else "hit" if m.ph in (SLIDE, HELD) else "live"} for m in self.mobs.values()]}

    def view(self) -> tuple:
        """The picture's corner in map px (the game's camera, our feet as they are now)."""
        return self.camera.run(self.t, self.body.x, self.body.y)

    def in_view(self) -> int:
        """The live mobs in the picture: the minimap's window and the HUD's bar hide theirs."""
        (cx, cy), n = self.view(), 0
        for m in self.mobs.values():
            if m.ph != DYING:
                x, y = self._at(m, self.t) - cx, self._y(m, self.t) - 20 - cy
                n += 0 <= x < W and 0 <= y < H and not (x < MINIMAP[0] and y < MINIMAP[1])
        return n

    def obs(self) -> np.ndarray:
        """A training step's numbers (float32, one array, written over at each call): us (16), the 40 nearest live mobs (8 each: there, dx, dy, floor, kind, hit, share of HP, speed)."""
        t, b, o = self.t, self.body, self._o
        bx, by, mode = b.x, b.y, b.mode
        v = [bx, by, b.vx, b.vy, mode == STAND, mode == AIR, mode == ROPE, b.node, self.facing, self.hp / self.HP, self.mp / self.MP, max(0.0, self.swing_until - t),
             "Haste" in self.s.active, "Claw Booster" in self.s.active, self.live, t]
        near = []
        for m in self.mobs.values():
            if m.ph != DYING:
                dx, dy = (self._at(m, t) if m.nt <= t else min(max(m.x + m.s * (t - m.t), m.lo), m.hi)) - bx, self._y(m, t) - by
                near.append((dx * dx + dy * dy, m.id, dx, dy, m))
        near.sort()
        for _, _, dx, dy, m in near[:NEAR]:
            v += (1.0, dx, dy, m.node, m.k.id, m.ph == SLIDE or m.ph == HELD, m.left / m.hits, m.s)
        n = len(v)
        o[:n] = v
        o[n:] = 0.0
        return o
