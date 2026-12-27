"""TODAY'S WORLD (tests/arena_floors.py) UNDER THE NEW PLAYER: only its world, told and read by the names of neuro/sim/world.py, so that neuro/sim's look and brain can play in it. The
same seed must then give `Floors`' own run to the last key: every number the brain is given, look by look (PLAN-simulator step 3). It goes with arena_floors.py in step 11.

    old, new = Todays("Neuralz", map_id=10001011, cap=13, seed=3), player_on(Todays("Neuralz", map_id=10001011, cap=13, seed=3))
    differences(old, new, 60.0)     -> [] or the first ones, in words"""
import math
import random
from types import SimpleNamespace

from arena import VX_S
from arena_floors import Floors
from neuro.nav.body import STAND
from neuro.sim import events as E
from neuro.sim.players.brain import Brain, steady
from neuro.sim.players.record import Record
from neuro.sim.settings import Character, Settings


class Todays(Floors):
    """`Floors`, its record also what tests/arena.py's own look writes down (its steps, approaches, intents ...), and every world event told."""

    def __init__(self, *a, **kw):
        self.told: list = []
        self._n_told = [0, 0, 0, 0]             # targets, landings, drops, buffs told already
        self.asked: list = []                   # (what the brain was given) of every look
        super().__init__(*a, **kw)
        steady(self.brain, self.graph.map_id, lambda: self.now[0])                                  # (else a buff's new links come when this PC has built them)
        self.seed, self.always = kw.get("seed", 1), tuple(kw.get("active", ()))

    # ---- the events of its world
    def _round(self, t):
        n = self.next_id
        super()._round(t)
        self.told += [E.Birth(t, m["id"], m["kind"], m["x"], m["y"], m["node"]) for m in self.mobs if m["id"] >= n]

    def _touch(self, t, m):
        hp, n, b = self.hp, self.hits_taken, self.sim.b
        x, y = b.x, b.y
        super()._touch(t, m)
        self.told.append(E.Touch(t, m["id"], m["kind"], self.hits_taken > n, 0, x, y, hp - self.hp))
        if self.died is not None and not any(e.what == "death" for e in self.told):
            self.told.append(E.Death(t))

    def _cast(self, t, held):
        n = len(self.casts)
        super()._cast(t, held)
        if len(self.casts) > n:
            c, b = self.casts[-1], self.sim.b
            self.told.append(E.Cast(t, n + 1, held, c["facing"], b.x, b.y, float(self.reg["us.swing_s"]), c["air"], self.node))

    def _targets(self):
        for i in range(max(0, len(self.casts) - 6), len(self.casts)):
            c = self.casts[i]
            if c["target"] is not None and not c.get("told"):
                c["told"] = True
                self.told.append(E.Target(c["t"], i + 1, c["target"], 0.0, ()))

    def _land(self, m):
        self._targets()
        n = self.kills
        super()._land(m)
        if self.kills > n:
            self.told.append(E.Kill(self.wt, 0, m["id"], m["kind"], int(self.reg.get(f"mob.{m['kind']}.exp") or 1), m["hits"]))

    def tell(self):
        self._targets()
        _, a, b, c = self._n_told
        self.told += [E.Landing(x["t"], self.node if x["floor"] else None, x["x"], 0.0, "thrown" if x["what"] == "hit" else "jump") for x in self.landings[a:]]
        self.told += [E.Drop(t, 0) for t in self.dropped[b:]]
        for x in self.buff_casts[c:]:
            self.told += [E.Act(x["t"], x["name"], 0.0, 0, 0), E.Buff(self.wt, x["name"], x["end"])]
        self._n_told = [0, len(self.landings), len(self.dropped), len(self.buff_casts)]

    # ---- its own run, with what its brain is given written down, and tests/arena.py's record round it
    def watched(self):
        step, c = self.brain.step, self.brain.combat

        def asked(t, us, mobs, keys, events, until, expect, view):
            self.asked.append(given(t, us, mobs, keys, events, until, expect, view, self.reg))
            tk = (self.ticks - 1) / self.fps
            was = c.walk, c.approach, set(c.passed), c.step, c.priced
            acts, stop = step(t, us, mobs, keys, events, until, expect, view)
            s = self.brain.situation
            for a in acts:
                if type(a).__name__ == "Cast":
                    self.buff_asks.append({"t": tk, "name": a.role.split(":", 1)[1], "late": self.brain.buff.late, "box": len(s.box[-1]) + len(s.box[1]), "play": a})
            if c.step is not None and c.step is not was[3]:
                o = next(o for o in c.opts if o.data["do"] in ("step", "cross") and o.data["side"] == c.step["side"])
                self.steps.append({"t": tk, "x": us["x"], **{k: o.data.get(k) for k in ("do", "side", "touch", "px", "clear", "lead", "target")}})
            elif was[3] is not None and c.step is None and self.steps:
                self.steps[-1]["over"] = tk
            self._approach(tk, us["x"], acts, was[0], was[1], was[2], was[4])
            self._dead_zone(s)
            self.plays += [(tk, a) for a in acts if type(a).__name__ == "Play"]
            return acts, stop
        self.brain.step = asked
        return self


def given(t, us, mobs, keys, events, until, expect, view, reg) -> tuple:
    """What one look gives the brain, as plain values: the last item is its whole registry."""
    return (t, dict(us), [(m.id, m.kind, m.x, m.y, m.node, m.state, m.confirmed, m.seen, m.hp, m.vx) for m in mobs], [dict(k) for k in keys], [dict(e) for e in events],
            None if until is None else dict(until), (expect.swing_until, expect.air_until, expect.facing, expect.walking, [dict(k) for k in expect.pending]), view,
            {n: reg.get(n) for n in reg._f})


GIVEN = ("the time", "us", "the mobs", "our keys", "the tracker's events", "the buffs' ends", "what the Motor expects", "the view", "the registry")


class Sights:
    """tests/arena.py's `_speed`, which today's simulator tells a mob's speed by, in the place of look.Walked."""

    def __init__(self, cfg):
        self.of: dict = {}

    def tell(self, mobs, t):
        out = []
        for m in mobs:
            q = self.of.setdefault(m.id, [[], 0.0])
            h = q[0]
            if m.state != "offscreen":
                while len(h) > 2 and t - h[0][0] > VX_S:
                    del h[0]
                h.append((t, m.x))
                if t - h[0][0] >= 0.05:
                    q[1] = (m.x - h[0][1]) / (t - h[0][0])
            out.append(m._replace(vx=q[1]))
        return out


class World:
    """neuro/sim/world.py's names on a `Todays`."""

    def __init__(self, f: Todays):
        self.f, self.settings = f, Settings(f.graph.map_id, Character("Neuralz"), seed=f.seed)
        attack = next(s for s in f.prof.skills if s.key == f.roles["attack"])
        self.sheet = SimpleNamespace(prof=f.prof, always=f.always, holds=f.holds, attack=attack.name, buffs=[s.name for s in f.prof.skills if s.use == "buff"])
        self.map = SimpleNamespace(graph=f.graph)

    t, events, hp, node, swing_until = (property(lambda s, k=k: getattr(s.f, k)) for k in ("wt", "told", "hp", "node", "swing_until"))
    down = property(lambda s: s.f.down)
    UNREAD, WHOLE_TAG, SEES_ALL = 0.0, True, True      # (every step of a mob's meter is read; the name tag is read whole or not at all; every mob is told, always)
    WALKED = Sights

    def run(self, t):
        self.f._body()
        self.f._world(t)
        self.f.tell()

    def key(self, t, role, down):
        self.run(t)
        self.f._key(role, down)

    def body_now(self):
        return self.f.body

    def free(self):
        return self.f.body.mode == STAND and self.f.takeoff_at is None and self.f.wt >= self.f.swing_until

    def state(self):
        f, b = self.f, self.f.sim.b
        place = {"ground": "stand"}.get(b.state, b.state)
        us = SimpleNamespace(x=b.x, y=b.y, vx=b.vx, vy=b.vy, place=place, node={"stand": b.platform, "rope": b.rope}.get(place) or 0, floor=f.node, facing=f.facing, hp=f.hp, hp_max=f.hp_max,
                             mp=f.mp, mp_max=f.mp_max, exp=f.exp, potions=f.left)
        late = [m["state"] == "dying" and f.wt - m["died"] < f.DEAD_LOOK_S for m in f.mobs]             # (told as hit yet, with the blow it had left)
        left = [1 if q else m["left"] for m, q in zip(f.mobs, late)]                                    # (its meter: what each star leaves of it, at once)
        return SimpleNamespace(t=f.wt, us=us, mobs=[SimpleNamespace(id=m["id"], kind=m["kind"], x=m["x"], y=m["y"], node=m["node"], state="hit" if q else m["state"], hp=n, hp_max=m["hits"],
                                                                    meter=None if n == m["hits"] else n, died=m["died"]) for m, q, n in zip(f.mobs, late, left)])


class Eye:
    """look.Eye's names: today's world steps from wherever it is asked to stop, so it is stopped only where `Floors` stops it, and moves its camera itself."""

    def __init__(self, w: World):
        self.w = w

    t = property(lambda s: s.w.t)

    def corner(self):
        return self.w.f.camera.x, self.w.f.camera.y

    def run(self, t):
        self.w.run(t)

    def key(self, t, role, down):
        self.w.key(t, role, down)


class NoSteps(Record):
    """(A walk's end is looked for by one more stop of the world, which would move today's: left out.)"""
    due = math.inf


def player_on(f: Todays, options: dict | None = None) -> Brain:
    """The new player in that world, with the luck `Floors` gives its own."""
    p = Brain(Eye(World(f)), f.seed, options, NoSteps(random.Random(7 + f.seed)), random.Random(1000 + f.seed))
    f.reg = p.reg                               # (one registry: a buff changes our body in both)
    if p.buffs is not None:
        f.buffs = p.buffs
    step, p.asked = p.brain.step, []

    def asked(t, us, mobs, keys, events, until, expect, view):
        p.asked.append(given(t, us, mobs, keys, events, until, expect, view, p.reg))
        return step(t, us, mobs, keys, events, until, expect, view)
    p.brain.step = asked
    return p


def differences(old: Todays, p: Brain, seconds: float) -> list:
    """Both played; where what their brains are given parts, and their keys."""
    old.watched().run(seconds)
    while p.n / p.fps < seconds and p.step():
        pass
    out = []
    for n, (a, b) in enumerate(zip(old.asked, p.asked)):
        for what, x, y in zip(GIVEN, a, b):
            if x != y:
                bad = {k: (x.get(k), y.get(k)) for k in {*x, *y} if x.get(k) != y.get(k)} if isinstance(x, dict) and isinstance(y, dict) else (x, y)
                out.append(f"look {n} ({n / 30:.2f} s), {what}: {str(bad)[:600]}")
        if out:
            break
    a, b = ([(e["t"], e["role"], e["down"]) for e in q] for q in (old.sent, p.record.sent))
    if a != b:
        out.append(f"the keys: {len(a)} and {len(b)}, first apart {next((i, x, y) for i, (x, y) in enumerate(zip([*a, None], [*b, None])) if x != y)}")
    if len(old.asked) != len(p.asked):
        out.append(f"the looks: {len(old.asked)} and {len(p.asked)}")
    return out
