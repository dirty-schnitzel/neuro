"""A small world for the mover alone (brain/utility/mover.py; PLAN-movement MV-3): the real Motor with the user's hands on a fake clock, our body by
neuro/nav/body.py on a map's graph, its picture `late` s old, the tracker's place read off it. No brain, no mobs. The whole brain on whole maps with the
card's lateness and our tag's holes: neuro/sim/look.py; every link of the maps: tools/nav/sim_links.py.

    w = World(graph, who="Neuralz").put(node, x);  w.go(node, x).run()      w.m the mover, w.b the body (the truth), w.log [(t, what)]
    w.sent     [(t, role, down, the body's state when the game takes it)]
    w.hide     [(from, to)]: our tag not seen in these pictures;   w.lose(role, n): the game misses the next n presses of that key
    World(..., L=0.067)       the host's belief of the picture's age, when it is not `late` itself;   tracker=True: our place by the real tracker (track/us.Place)
    World(..., feet=0.0)      the picture shows our feet on the floor's line, as through the card (1.0: a pixel under it, as on the screen)
    World(..., vary=Vary(seed))     THE BODY VARIED (the amendment, section 8), so that the mover is not tried in its own model: a jump - the walk's start -12 to
                              +16 ms off, the take-off anywhere in the game's 30 ms step, 0.08-0.46 of the speed kept at a landing -, a run - the rope's
                              reach 18-30 px, the picture 80-137 ms after a key; `errors`: a recorded flight's own error on each flight
"""
import dataclasses
import math
import random
from pathlib import Path
from types import SimpleNamespace

from neuro import profile
from neuro.brain.utility.model import Model
from neuro.brain.utility.mover import Mover, Ways
from neuro.brain.utility.places import Places
from neuro.config import Config
from neuro.humanize import Humanizer
from neuro.motor import gestures as G
from neuro.motor.library import Library
from neuro.motor.motor import Motor
from neuro.nav.body import AIR, ROPE, STAND, Body, KeyLog, Terrain, motion_of
from neuro.runtime.hunt_utility import Hands
from neuro.track import facts as F
from neuro.track.graph import PLACES
from neuro.track.us import Place

ROOT = Path(__file__).resolve().parents[1]
NAMES = {STAND: "stand", AIR: "air", ROPE: "rope"}
WORK = 0.02                                     # a look's own time: the frame -> the mover's keys
_libs, _ways = {}, {}


class Vary:
    """The body's own variations (the module's text), of one run."""

    def __init__(self, seed: int, errors=()):
        r = self.r = random.Random(9000 + seed)
        self.reach, self.shown, self.errors = r.uniform(18.0, 30.0), r.uniform(0.080, 0.137), list(errors)

    def key(self, role: str) -> float:
        return self.r.uniform(-0.015, 0.015) if role == "jump" else self.r.uniform(-0.012, 0.016) if role in G.WALK else 0.0


class World:
    def __init__(self, graph, who="Neuralz", late=0.067, seed=1, humanize=True, fps=30, acts=True, active=(), lag=None, L=None, tracker=False, vary=None, feet=1.0):
        cfg = self.cfg = Config()
        self.reg = reg = F.base(cfg)
        prof = self.prof = who if not isinstance(who, str) else profile.load(who)
        F.add_profile(reg, prof, active=tuple(active))
        self.vary, self.feet = vary, feet
        if vary is not None:
            late = vary.shown - float(reg["us.takeoff_lag_s"])
        self.now, self.fps, self.late, self.L = 0.0, fps, late, late if L is None else L
        self.place, self.held_keys = Place(graph, cfg.track) if tracker else None, set()
        self.lib = Library.load(ROOT / "styles" / f"{cfg.utility.hands}.json", seed=seed, humanize=humanize)
        self.roles = G.roles_of(prof)
        self.role = {k: r for r, k in self.roles.items()}
        self.hz = Humanizer(0.25 if humanize else 0.0, seed)
        self.motor = Motor(self._send, lambda: True, self.hz, cfg.humanize, clock=lambda: self.now, style=self.lib, roles=self.roles, facts=reg, period=1 / fps)
        self.motor.keys.repeat = None
        self.g = graph
        key = (id(graph), who if isinstance(who, str) else id(who), tuple(active))
        if key not in _ways:
            p = Places(graph, cfg.utility)
            p.cut(float(reg["us.throw_px"]))
            _ways[key] = Ways(p, motion_of(reg), cfg)
        self.ways = _ways[key]
        self.keys = KeyLog()                    # what the game takes, on the hand's clock
        self.lag = float(reg["us.takeoff_lag_s"]) if lag is None else lag
        self.b = Body(Terrain(graph), self.keys, motion_of(reg), self.lag)
        if vary is not None:
            self.b.c = dataclasses.replace(self.b.c, rope_ahead_px=vary.reach)
        self.model = Model(self.ways.map, reg, acts, prof)
        self.m = None
        self.sent, self.modes, self.track, self.hide, self.lost, self.log = [], [], [], [], {}, []
        self.n, self.hp, self.casts, self.swing_until = 0, 300, [], -1e9
        self.meddle = None                      # called once a look, before it: (this world)

    # ---- the world ----------------------------------------------------------------------------------------------------
    def put(self, node, x):
        if node > 0:
            self.b.put(STAND, x, self.b.map.y(node, x), node=node)
        else:
            self.b.put(ROPE, self.b.map.ropes[-1 - node].x, x, node=node)
        self.b.sync(self.now)
        self._snap()
        return self

    def lose(self, role, n=1):
        self.lost[role] = n

    def _send(self, key, up):
        role = self.role.get(key, key)
        if not up and self.lost.get(role):
            self.lost[role] -= 1
        else:
            t = self.now
            if self.vary is not None:
                t += self.vary.key(role)
                last = self.keys.by.get(role, [])[-1:]
                t = max(t, last[0][0] + 0.001) if last else t
            self.keys.key(t, role, not up)
        self.sent.append([self.now, role, not up, None])

    def _snap(self):
        b = self.b
        for e in reversed(self.sent):
            if e[3] is not None:
                break
            if b.t >= e[0] + self.lag:          # (the last state before the game took it)
                e[3] = NAMES[self.modes[-1][1]]
        self.modes.append((b.t, b.mode))
        self.track.append((b.t, b.x, b.y, b.mode, b.node, b.vx, b.vy))

    def cast(self, secs):
        """A swing begins now."""
        self.keys.hold(self.now, self.now + secs)
        self.casts.append((self.now, False, False))
        self.swing_until = self.now + secs

    def advance(self, until):
        while True:
            nxt = self.motor.keys.pump(self.now)
            to = until if nxt is None or nxt > until else max(self.now, nxt)
            while self.b.t < to - 1e-9:
                was = self.b.mode
                self.b.run(min(to, self.b.t + 0.005))
                if self.vary is not None and self.b.mode == AIR != was:
                    self._off_the_ground()
                self._snap()
            self.now = to
            if nxt is None or nxt > until:
                return

    def _off_the_ground(self):
        """This flight's own landing, and its own error."""
        v, b = self.vary, self.b
        b.c = dataclasses.replace(b.c, land_keep=v.r.uniform(0.08, 0.46))
        if v.errors:
            dx, dy = v.r.choice(v.errors)       # px off at the end of a jump's half second and more
            b.vx += dx / 0.57
            b.vy += dy / 0.57

    # ---- a look ---------------------------------------------------------------------------------------------------------
    def situation(self, t):
        """The picture of the moment t, as the tracker has it."""
        q = next((k for k in reversed(self.track) if k[0] <= t + 1e-9), self.track[0])
        old = next((k for k in reversed(self.track) if k[0] <= t - 0.1), self.track[0])
        dt = max(q[0] - old[0], 1e-3)
        seen = not any(a <= t <= z for a, z in self.hide)
        shift = self.late - self.L              # the state's clock is the arrival less what the host believes
        casts, self.casts = self.casts, []
        r = lambda v: float(int(v + 0.5)) if v >= 0 else -float(int(0.5 - v))             # noqa: E731
        return SimpleNamespace(
            t=t + shift, now=t + self.late, late=self.L, period=1 / self.fps, seen=seen, x=r(q[1]), y=r(q[2] + self.feet), place=NAMES[q[3]], node=q[4], floor=q[4],
            vx=(q[1] - old[1]) / dt, vy=(q[2] - old[2]) / dt, casts=casts, swing_until=self.swing_until, free_at=self.swing_until, hp=self.hp,
            f=SimpleNamespace(swing_s=float(self.reg["us.swing_s"]), walk_speed=float(self.reg["us.walk_speed"]), climb_speed=float(self.reg["us.climb_speed"])))

    def look(self):
        at = self.n / self.fps
        self.n += 1
        self.advance(max(self.now, at + self.late))
        if self.meddle is not None:
            self.meddle(self)
        keys = self.motor.tick(at + self.late - self.L)
        self.s = s = self.situation(at)
        if self.place is not None:
            self._told(s, keys)
        self.model.look(s, [{"t": k["t"], "key": k["key"], "down": k["down"]} for k in keys])
        self.advance(self.now + WORK)
        self.motor.expect.rope = s.place == "rope"
        if self.m is not None:
            self.m.step(s, Hands(self.motor))
            self.log += [(round(self.now, 2), "failed", k, w) for k, w in self.m.news()]
        return self

    def _told(self, s, keys):
        """Our place as the tracker makes it of our feet and our keys."""
        p = self.place
        for k in keys:
            role = self.role.get(k["key"], k["key"])
            (self.held_keys.add if k["down"] else self.held_keys.discard)(role)
            if k["down"] and role in ("up", "down"):
                p.grab_t = max(p.grab_t, k["t"])
        got = p.update(s.t, (float(math.floor(s.x + 0.5)), float(math.floor(s.y + 0.5))) if s.seen else None, self.held_keys, True)
        s.seen = bool(got)
        if p.x is not None:
            s.x, s.y, s.place, s.node, s.floor, s.vx, s.vy = p.x, p.y, PLACES[p.place], p.node, p.node or p.from_node, p.vx, p.vy

    def go(self, node, x, still=False):
        self.m = Mover(self.ways, self.model, node, x, self.hz, still=still)
        return self

    def run(self, secs=30.0):
        """Looks until the way is over, or `secs` more."""
        end = self.now + secs
        while self.now < end and (self.m is None or self.m.status == "run"):
            self.look()
        return self

    def rest(self, secs):
        """Looks with no way under way."""
        m, self.m = self.m, None
        self.run(secs)
        self.m = m
        return self

    # ---- what happened ----------------------------------------------------------------------------------------------------
    @property
    def moves(self):
        return self.m.moves

    def downs(self, role):
        return [e for e in self.sent if e[1] == role and e[2]]
