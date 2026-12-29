"""A SMALL MODEL OF A HUNT for one question: WHICH FLOOR NEXT (docs/plans/movement/clear-loop.md, idea 15). About 25 times cheaper than a simulated hunt, so a rule can be judged on hundreds of hunts by one process.

    REAL      the simulator's world: every mob (its walk, its following, its HP), the spawn rounds, the star's band and flight, a touch and the throw it gives, the camera; and the brain's own
              neuro/brain/utility/where.py, all of it - its memory, its belief, its clock, its choice -, with the links and seconds of the mover's own tables
    SIMPLE    our hands: any mob a star can reach from where we stand is shot at, the nearest first, in a jump on the spot, one cast a cycle; no step away, no approach, no shot in passing by, no hold.
              A way is walked and flown along its links in their own seconds, with `SLOW` s more at each move on another floor; a mob seen while we go is shot from the first standing point that can
    LEFT OUT  the card's late picture, the mobs the tracker loses, the name tag, potions, buffs (always on), rests, leaps off a rope for EXP, deaths (the HP are filled up)

A rule is a subclass of Where (clear_floor_rules.py). Code from a frozen side only: SIDE. One process, idle.

    python tools/brain/clear_floor_model.py run RULE[,RULE] SEEDS [--map M] [--profile P] [--seconds 996]    -> floor/model_<map>_<profile>.jsonl (a line a hunt; a seed that has its line is not run again)
    python tools/brain/clear_floor_model.py table [--map M] [--profile P] [--base today]                     -> each rule less the base, seed by seed"""
import argparse
import ctypes
import json
import math
import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace

SIDE = Path(os.environ.get("CLEAR_SIDE", r"F:\dev\maple-corpus\work\movement-plan\clear\sides\ff2a92920d9b"))          # commit bb464475; CLEAR_SIDE: another frozen side (clear_runs.frozen)
OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\clear\floor")
HERE = Path(__file__).resolve().parent
sys.path[:] = [str(SIDE)] + [p for p in sys.path if p != str(SIDE)] + [str(HERE)]
import neuro  # noqa: E402

assert Path(neuro.__file__).resolve().is_relative_to(SIDE)
import numpy as np  # noqa: E402
from neuro.brain.utility.situation import OurFacts  # noqa: E402
from neuro.brain.utility.value import Rho, casts_left  # noqa: E402
from neuro.brain.utility.where import Counted  # noqa: E402
from neuro.nav.body import AIR, ROPE, STAND, motion_of  # noqa: E402
from neuro.sim import events as E  # noqa: E402
from neuro.sim import rules as R  # noqa: E402
from neuro.sim.look import MIDDLE_PX, WINDOWS, Eye, in_view, view_at  # noqa: E402
from neuro.sim.run import Run  # noqa: E402
from neuro.sim.settings import Character, Player, Settings  # noqa: E402
from neuro.sim.world import DYING, World  # noqa: E402
from neuro.track import facts as F  # noqa: E402

INF = math.inf
FPS = 30.0
LOOK = 3                                # where.py's memory is fed every so many looks (it reads the picture each 0.09 s itself)
# The hands' numbers: a first guess, written before any run and never changed; the base came out as the simulator's (EXP an hour 49,562 against 49,068, touches a kill 0.39 against 0.40).
SLOW = 0.25                             # s more at each jump, drop or rope of a way
GAP = 0.10                              # s more between two casts
AFTER_HIT = 0.35                        # s from standing again after a throw to the next cast
FORGOT_S = 2.0                          # a mob out of the picture for longer comes back under another number (config Track.offscreen_s is read)


class Moved(World):
    """The simulator's world with our body led along a plan: [(t0, t1, mode, x0, y0, x1, y1, node)]."""
    plan: list = ()
    hurt = False

    def _at(self, t):
        for q in self.plan:
            if t < q[1]:
                break
        t0, t1, mode, x0, y0, x1, y1, node = q
        u = 1.0 if t1 <= t0 else min(1.0, max(0.0, (t - t0) / (t1 - t0)))
        x = x0 + (x1 - x0) * u
        v = (x1 - x0) / (t1 - t0) if t0 <= t < t1 and t1 > t0 else 0.0
        if mode == STAND:
            y = self.map.terrain.floors[node].y(x)
        elif isinstance(y1, tuple):             # a jump on the spot: (the floor's height, its facts, since when)
            y = y1[0] - y1[1].rise(t - y1[2])
        else:
            y = y0 + (y1 - y0) * u
        return mode, x, y, v, node

    def _lead(self, b, t):
        mode, x, y, v, node = self._at(t)
        b.put(mode, x, y, v, 0.0, node)
        b.t, b.kt = t, t - b.lag

    def _move(self, t):
        if not self.plan:
            return super()._move(t)
        self._lead(self.body, t)
        self._t, self._copy = t, None
        if self.body.mode == STAND:
            self.node = self.body.node

    def body_now(self):
        if not self.plan or self.t - self._t <= 1e-9:
            return super().body_now()
        q = self.body.clone()
        self._lead(q, self.t)
        return q

    def _touch(self, t, m):
        super()._touch(t, m)
        self.hp, self.mp = self.hp_max, self.mp_max
        if self.hurt_at == t and self.body.mode != ROPE:
            self.plan, self.hurt = (), True


class Hunt:
    def __init__(self, rule, settings, tune=None, L=1.0):
        s = Settings.from_dict({**settings, "player": {"name": "brain", "options": {"buffs": True, "tune": tune or {}}}})
        self.w = w = Moved(s)
        w.running = {n: INF for n in w.sheet.buffs}
        w._renew()
        r = Run(s)                              # (the brain, for its where.py, its registry and its style: it plays nothing)
        p = r.player
        self.reg, brain = p.reg, p.brain
        F.add_profile(self.reg, p.prof, active=tuple(w.sheet.buffs) + tuple(w.sheet.always))
        old = brain.combat.where
        nets = old.ways.nets
        table = nets.table(motion_of(self.reg))
        self.where = wh = rule(old.style, p.cfg, old.hz, self.reg, w.map.graph, None, L)
        wh.world = w
        wh.model.set_profile(p.prof)
        wh.ways.nets = nets
        nets.now = table
        nets._kept[table.net.motion] = table
        self.combat, self.style, self.cfg = brain.combat, brain.style, p.cfg.utility
        self.rho = Rho(brain.rho.start, self.cfg.rho_window_s)
        self.eye = Eye(w)
        self.f = OurFacts.of(self.reg)
        self.g = self.combat.gaps(self.f)
        self.cycle = self.f.cycle(self.g["off"], self.g["move"])
        self.P, self.net = wh.P, table.net
        self.attack = w.sheet.attack
        self.seconds, self.t, self.free_at, self.goal, self.asked = s.seconds, 0.0, 0.0, None, (-INF, None)
        self.casts, self.killed, self.names, self.last_in, self._read, self.nn = 0, {}, {}, {}, 0, 0
        self.news, self.cast_new = [], False
        self.log = []                           # a line a way to another ground: [t, from, to, tier, the way's s, mobs there as known, true mobs there]
        self.stands = []                        # [(t, ground)] when the ground stood on changes
        self.time = {"shoot": 0.0, "way": 0.0, "still": 0.0, "hit": 0.0}
        self.body_of = {}

    # ---- the picture
    def look(self):
        """What where.py and the hands need of a look: the Situation's own names."""
        w, t = self.w, self.w.t
        b = w.body_now()
        view = view_at(self.eye.corner(), WINDOWS)
        rows = []
        for m in w.mobs.values():
            x, y = w.x(m, t), w.y(m, t)
            if t < m.born + 0.18 and m.born > 0 or not in_view(x, y - MIDDLE_PX, view):
                continue
            if t - self.last_in.get(m.id, -INF) > FORGOT_S and m.id in self.names:       # let go out of the picture: another number
                self.nn += 1
                self.names[m.id] = 1_000_000 + self.nn
            self.names.setdefault(m.id, m.id)
            self.last_in[m.id] = t
            rows.append((m, x, y))
        n = len(rows)
        s = SimpleNamespace(t=t, seen=True, x=b.x, y=b.y, x_cast=None, view=view, f=self.f, events=self.news, casts=(1,) if self.cast_new else (), rho=self.rho.value, late=0.0,
                            place={STAND: "stand", AIR: "air", ROPE: "rope"}[b.mode], node=b.node if b.mode != AIR else 0, floor=w.node if b.mode != ROPE else 0,
                            mob_id=np.array([self.names[m.id] for m, _, _ in rows], np.int64), mob_kind=np.array([m.kind.id for m, _, _ in rows], np.int64),
                            mob_x=np.array([q[1] for q in rows], float), mob_y=np.array([q[2] for q in rows], float), mob_node=np.array([m.node for m, _, _ in rows], np.int64),
                            mob_live=np.array([m.phase != DYING for m, _, _ in rows], bool), mob_seen=np.ones(n, bool),
                            mob_body=np.array([self._body(m.kind.id) for m, _, _ in rows], float).reshape(-1, 3))
        s.rows = rows
        self.news, self.cast_new = [], False
        return s

    def _body(self, k):
        v = self.body_of.get(k)
        if v is None:
            v = self.body_of[k] = tuple((self.reg.get(f"mob.{k}.body_box") or (0, 0, 0, 0))[:3])
        return v

    def told(self):
        ev = self.w.events
        for e in ev[self._read:]:
            if e.what == "birth" and e.t > 0:
                self.news.append({"ev": "mob_new", "id": e.mob, "kind": e.kind, "how": "faded in"})
            elif e.what == "kill":
                done, c = self.killed.setdefault(e.kind, []), self.cfg_ev
                done.append(e.casts)
                if len(done) >= c.hits_first:
                    self.reg.put(f"hits.{e.kind}.{self.attack}", F_casts(done, c.hits_rank, c.hits_window), "casts a kill", "the model", e.t)
        self._read = len(ev)

    # ---- the hands
    def offer(self, s):
        """(side, mob) of the nearest mob a star reaches from here, else None."""
        w, b, t, best, far = self.w, self.w.body, self.w.t, None, INF
        rise = self.f.rise(self.g["off"])
        for m, x, y in s.rows:
            if m.phase == DYING or w._doomed(m) or t + 0.45 < m.solid:
                continue
            d = x - b.x
            if abs(d) >= far or abs(d) > 420.0:
                continue
            side = 1 if d >= 0 else -1
            body = w._body(m, t)
            if R.in_band(abs(d), body, y - (b.y - rise), side, w.now.band) and not w._behind_lip(m, t) and not w._behind_floor(m, t, y + body[1]):
                best, far = (side, m), abs(d)
        return best

    def shoot(self, side):
        w, t, f = self.w, self.w.t, self.f
        b = w.body
        turn = 0.0 if side == w.facing else 0.05
        w.facing = side
        key = t + turn + self.g["off"]
        w._casts += 1
        w.events.append(E.Cast(key, w._casts, False, side, b.x, b.y, w.now.swing, True, w.node))
        w._later(key + w.lag, w._take, w._casts, key, side, w.now.swing)
        x, y, node = b.x, w.map.terrain.floors[b.node].y(b.x), b.node
        up = t + turn + w.lag
        end = t + turn + self.cycle + GAP
        land = min(up + (f.air_s or 0.5), end - 1e-3)
        w.plan = [(t, up, STAND, x, y, x, y, node), (up, land, AIR, x, y, x, (y, f, up), node), (land, end + 9.0, STAND, x, y, x, y, node)]
        self.free_at, self.cast_new = end, True
        self.casts += 1

    def way(self, p):
        """The plan to a Pick from where we are."""
        w, b, ways, t = self.w, self.w.body, self.where.ways, self.w.t
        rope = b.mode == ROPE
        node, pos = (b.node, b.y) if rope else (w.node, b.x)
        legs, _ = ways.to(int(node), float(pos), int(p.node), float(p.x))
        if legs is None:
            return False
        mo, fl, plan = self.net.motion, w.map.terrain.floors, []
        t += 0.0 if w.plan and rope else 0.03

        def go(node, a, z):
            nonlocal t
            if node < 0:
                x = w.map.terrain.ropes[-1 - node].x
                d = abs(z - a) / mo.climb
                plan.append((t, t + d, ROPE, x, a, x, z, node))
                t += d
                return node
            while True:                         # over the seams of its ground
                f = fl[node]
                q = min(max(z, f.left), f.right)
                d = abs(q - a) / mo.walk
                plan.append((t, t + d, STAND, a, f.y(a), q, f.y(q), node))
                t += d
                if abs(q - z) < 1.0:
                    return node
                on = [n for n in self.nodes(node) if n != node and fl[n].left - 1 <= q <= fl[n].right + 1 and abs(fl[n].y(q) - f.y(q)) <= 6 and
                      (fl[n].right > q + 1 if z > q else fl[n].left < q - 1)]
                if not on:
                    return node
                node, a = on[0], q
        at = pos
        for leg in legs:
            k = leg.link
            if k.kind == "walk":
                node = go(node, at, leg.x) if node == k.src else node
                node, at = k.dst, leg.x
                continue
            node = go(node, at, leg.x)
            secs = self.net.price(k, leg.x) + SLOW
            i = int(np.argmin(np.abs(k.xs - leg.x))) if len(k.xs) > 1 and k.kind != "fall" else len(k.xs) - 1
            to, end = int(k.node[i]) if len(k.node) else k.dst, float(np.interp(leg.x, k.xs, k.at)) if len(k.xs) > 1 and k.kind != "fall" else float(k.at[-1])
            x0, y0 = (w.map.terrain.ropes[-1 - node].x, leg.x) if node < 0 else (leg.x, fl[node].y(leg.x))
            x1, y1 = (w.map.terrain.ropes[-1 - to].x, end) if to < 0 else (end, fl[to].y(end))
            plan.append((t, t + secs, AIR, x0, y0, x1, y1, to))
            t += secs
            node, at = to, end
        if node > 0:
            node = go(node, at, float(p.x))
            f = fl[node]
            x = min(max(float(p.x), f.left), f.right)
            plan.append((t, t + 99.0, STAND, x, f.y(x), x, f.y(x), node))
        w.plan, self.until = plan, t
        return True

    def nodes(self, node):
        return self.P.grounds[self.P.ground_of(node)].nodes if self.P.ground_of(node) is not None else (node,)

    def counted(self, s):
        out = []
        for i, (m, _, _) in enumerate(s.rows):
            if m.phase == DYING or self.w._doomed(m):
                continue
            per = self.combat._casts_of(m.kind.id)
            out.append(Counted(i, casts_left(per, max(0.0, m.hp - m.due) / m.hp_max), m.struck > 0 or m.due > 0))
        return out

    # ---- the hunt
    def true(self):
        """Living mobs a ground."""
        out = {}
        for m in self.w.mobs.values():
            if m.phase != DYING:
                k = self.P.ground_of(m.node)
                out[k] = out.get(k, 0) + 1
        return out

    def run(self):
        w, n, going, idle = self.w, 0, False, True
        hurt_until, here = -INF, None
        while n / FPS < self.seconds:
            n += 1
            t = n / FPS
            self.eye.run(t)
            self.told()
            w.hp, w.mp = w.hp_max, w.mp_max
            b = w.body
            self.rho.update(t, w.exp)
            if b.mode == STAND:
                k = self.P.ground_of(b.node)
                if k != here and k is not None:
                    here = k
                    self.stands.append((t, k))
            if w.hurt:                          # thrown: the body's own flight, till it stands
                self.time["hit"] += 1 / FPS
                if b.mode == STAND and abs(b.vx) < 1.0 and hurt_until == -INF:
                    hurt_until = t + AFTER_HIT
                if hurt_until == -INF or t < hurt_until:
                    if n % LOOK == 0:
                        self.where.observe(self.look())
                    continue
                w.hurt, hurt_until, going, self.free_at = False, -INF, False, t
                w.plan = [(t, t + 1e9, STAND, b.x, b.y, b.x, b.y, b.node)]
                self.asked = (-INF, None)
            if t < self.free_at:
                self.time["shoot"] += 1 / FPS
                if n % LOOK == 0:
                    self.where.observe(self.look())
                continue
            if going and b.mode == AIR:
                self.time["way"] += 1 / FPS
                if n % LOOK == 0:
                    self.where.observe(self.look())
                continue
            s = self.look()
            self.where.observe(s)
            self.where.lines.clear()
            if b.mode == STAND:
                got = self.offer(s)
                if got is not None:
                    going = False
                    self.shoot(got[0])
                    self.asked = (-INF, None)
                    self.time["shoot"] += 1 / FPS
                    continue
            if going and t >= self.until:
                going = False
                if self.pick.tier == "seen":
                    self.where.no_shot(s)
                self.asked = (-INF, None)
            self.time["way" if going else "still"] += 1 / FPS
            ids = frozenset(s.mob_id[s.mob_live].tolist())
            if ids == self.asked[1] and t - self.asked[0] < self.cfg.where_again_s:
                continue
            self.asked = (t, ids)
            mobs = self.counted(s)
            p = self.where.choose(s, mobs, self.cycle, self.g["move"], self.combat._casts_of)
            if p is None:
                if going:
                    going = False
                    if b.mode == STAND:
                        w.plan = [(t, t + 1e9, STAND, b.x, b.y, b.x, b.y, b.node)]
                continue
            if going and p.node == self.pick.node and abs(p.x - self.pick.x) <= self.cfg.where_same_px:
                continue
            was = self.pick if going else None
            if self.way(p):
                going, self.pick = True, p
                to = int(self.P.ground[p.place])
                if b.mode == STAND and to != here and (was is None or int(self.P.ground[was.place]) != to):
                    self.log.append((round(t, 2), here, to, p.tier, round(p.secs, 2), self.true().get(to, 0)))
        return self

    # ---- what came of it
    def row(self):
        kills = [e for e in self.w.events if e.what == "kill"]
        touch = [e for e in self.w.events if e.what == "touch"]
        V = []                                  # visits [ground, from, to]: a stand of 0.15 s or more
        S = [*self.stands, (self.seconds, None)]
        for (a, g), (z, _) in zip(S, S[1:]):
            if z - a >= 0.15:
                if V and V[-1][0] == g:
                    V[-1][2] = z
                else:
                    V.append([g, a, z])
        born, dead = {e.mob: (e.t, self.P.ground_of(e.node)) for e in self.w.events if e.what == "birth"}, {e.mob: e.t for e in kills}
        at = [sum(1 for i, (t0, g) in born.items() if g == v[0] and t0 <= v[1] < dead.get(i, INF)) for v in V]
        ws = V[1:-1]
        back = [V[i + 1][0] == V[i - 1][0] for i in range(1, len(V) - 1)]
        h = self.seconds / 3600
        return {"EXP an hour": sum(e.exp for e in kills) / h, "kills an hour": len(kills) / h, "casts a kill": self.casts / max(1, len(kills)), "touches a kill": len(touch) / max(1, len(kills)),
                "visits a minute": len(ws) / (self.seconds / 60), "straight back %": 100 * sum(back) / max(1, len(back)), "mobs at landing": float(np.mean(at[1:-1])) if len(ws) else 0.0,
                "landings on 0-1 %": 100 * float(np.mean(np.array(at[1:-1]) <= 1)) if len(ws) else 0.0,
                **{f"{k} %": 100 * v / self.seconds for k, v in self.time.items()}, "believed ways %": 100 * sum(q[3] == "believed" for q in self.log) / max(1, len(self.log)),
                "visits by ground": {str(self.P.grounds[g].nodes[0]): sum(v[0] == g for v in V) for g in {v[0] for v in V}},
                "secs by ground": {str(self.P.grounds[g].nodes[0]): round(sum(v[2] - v[1] for v in V if v[0] == g), 1) for g in {v[0] for v in V}}}


def F_casts(done, rank, window):
    from neuro.sim.players.brain import casts_a_kill
    return casts_a_kill(done, rank, window)


def make(rule, map_id, profile, seed, seconds):
    from neuro.config import Config
    import clear_floor_rules as Q
    cls, L, tune = Q.RULES[rule]
    h = Hunt(cls, {"map": map_id, "character": {"profile": profile}, "seed": seed, "seconds": seconds}, tune, L)
    h.cfg_ev = Config().events
    return h


def path(a):
    return OUT / f"model_{a.map}_{a.profile.replace('/', '-')}.jsonl"


_last = [-INF, None]


def hunting():
    """Does the user hunt live now (clear_runs.py's rule)? Looked for once in 40 s: the look takes seconds."""
    if time.monotonic() - _last[0] > 40.0:
        import clear_runs
        _last[1] = clear_runs.hunt_on()
        _last[0] = time.monotonic()
    return _last[1]


def main():
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
    p = argparse.ArgumentParser()
    p.add_argument("what", choices=("run", "table"))
    p.add_argument("rules", nargs="?", default="")
    p.add_argument("seeds", nargs="?", default="1-20")
    p.add_argument("--map", type=int, default=10003111)
    p.add_argument("--profile", default="recorded/Beeperz-2026-12-27")
    p.add_argument("--seconds", type=float, default=996.0)
    p.add_argument("--base", default="today")
    a = p.parse_args()
    f = path(a)
    rows = [json.loads(x) for x in f.read_text().splitlines()] if f.exists() else []
    if a.what == "run":
        have = {(r["rule"], r["seed"], r["seconds"]) for r in rows}
        lo, _, hi = a.seeds.partition("-")
        for seed in range(int(lo), int(hi or lo) + 1):
            for rule in a.rules.split(","):
                if (rule, seed, a.seconds) in have:
                    continue
                while hunting():
                    time.sleep(30)
                c = time.process_time()
                r = make(rule, a.map, a.profile, seed, a.seconds).run().row()
                with open(f, "a") as o:
                    o.write(json.dumps({"rule": rule, "seed": seed, "seconds": a.seconds, "cpu": round(time.process_time() - c, 1), **r}) + "\n")
        return
    table(rows, a.base)


KEYS = ("EXP an hour", "kills an hour", "casts a kill", "touches a kill", "visits a minute", "straight back %", "mobs at landing", "landings on 0-1 %", "shoot %", "way %", "still %", "hit %", "believed ways %")


def table(rows, base):
    from neuro.sim.experiment import t_limit
    d = {}
    for r in rows:
        d.setdefault(r["rule"], {})[r["seed"]] = r
    print(f"{'':16s}{'n':>4s}" + "".join(f"{k[:12]:>13s}" for k in KEYS) + "   EXP against the base, %")
    for n, v in d.items():
        S = sorted(set(v) & set(d[base]))
        x = np.array([v[s]["EXP an hour"] - d[base][s]["EXP an hour"] for s in S])
        m = np.mean([d[base][s]["EXP an hour"] for s in S]) / 100
        print(f"{n:16s}{len(v):4d}" + "".join(f"{np.mean([r[k] for r in v.values()]):13.2f}" for k in KEYS) + (f"   {x.mean() / m:+.2f} +-{t_limit(len(S) - 1) * x.std(ddof=1) / math.sqrt(len(S)) / m:.2f} ({len(S)} pairs)" if n != base and len(S) > 1 else ""))


if __name__ == "__main__":
    main()
