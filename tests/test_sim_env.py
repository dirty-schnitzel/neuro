"""The training seam (neuro/sim/env.py, PLAN-simulator step 10): the same seed the same episode; what a step's keys do; how an episode ends; and that NOTHING THE TRACKER CANNOT SEE IS IN THE
OBSERVATION (evidence F): something hidden is changed in one of two worlds alike, and their observations stay the same to the bit until a picture shows it. Its page, docs/sim_env.md, says what is there.
The million steps, the speed and a run of the bot through it: tools/sim/s10_gate.py."""
import gc
import hashlib
import heapq
import math
import random
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from neuro.config import Config
from neuro.sim import env as E
from neuro.sim import world as W
from neuro.sim.env import Env, One, Watcher
from neuro.sim.events import row
from neuro.sim.look import BORN_S, HANDS_S, HP_S, MIDDLE_PX, PICTURE_S, Eye, Look, in_view
from neuro.sim.settings import Character, Mobs, Settings
from neuro.sim.sheet import Sheet
from neuro.sim.world import DYING, World, map_of
from neuro.track.us import Place as TrackPlace

REPO = Path(__file__).resolve().parents[1]
HG2, LINE1, ANT4, PERION, SWAMP2 = 10001011, 10003061, 10005063, 10004040, 10003111
BEE = "recorded/Beeperz-2026-12-22"


def settings(map_id=HG2, profile="Neuralz", buffs=(), **kw) -> Settings:
    return Settings(map_id, Character(profile, buffs=list(buffs)), **{"seconds": 120.0, **kw})


def hands(roles, seed=1, n=600) -> list:
    """Somebody who presses anything: a walk or a climb for a while, jumps, throws, now and then any key there is."""
    r, out = random.Random(seed), []
    while len(out) < n:
        k = {r.choice(("left", "right", "left", "right", "up", "down"))}
        if r.random() < 0.3:
            k.add("jump")
        if r.random() < 0.6:
            k.add("attack")
        if r.random() < 0.1:
            k.add(r.choice(roles))
        out += [frozenset(k)] * (1 + int(r.expovariate(1 / 8)))
    return out[:n]


class Somebody:
    """A player of no skill who does everything there is: he goes at mobs and throws, looks for ropes and climbs, drinks, buffs himself, and in between presses anything. It hangs on what he sees
    and on his seed."""

    def __init__(self, env, seed=1, drinks=True):
        self.env, self.r, self.drinks, self.i = env, random.Random(seed), drinks, {f.name: i for i, f in enumerate(env.fields)}
        self.mode, self.until, self.n, self.k, self.rope = "hands", 0, 0, frozenset(), None

    def __call__(self, o) -> frozenset:
        r, i, self.n = self.r, self.i, self.n + 1
        if self.n > self.until:
            self.mode, self.until, self.rope = r.choice(("hunt", "hunt", "climb", "hands")), self.n + r.randint(60, 300), None
        k = set()
        if self.mode == "hands":
            if r.random() < 0.12:
                k = {r.choice(("left", "right", "up", "down"))} | ({"jump"} if r.random() < 0.3 else set()) | ({"attack"} if r.random() < 0.5 else set())
                k |= {r.choice(self.env.roles)} if r.random() < 0.1 else set()
                self.k = frozenset(k)
            return self.k
        if self.mode == "climb":
            y = o[i["y"]]
            if self.rope is None:
                near = sorted((abs(q.left - o[i["x"]]), n) for n, q in enumerate(self.env.ropes) if q.top - 60 < y < q.bottom + 60)[:3]
                self.rope = self.env.ropes[r.choice(near)[1]] if near else self.env.ropes[0] if self.env.ropes else None
                self.way = r.choice(("up", "up", "down"))
            if self.rope is not None and not o[i["on_rope"]]:
                dx = self.rope.left - o[i["x"]]
                k = {"up" if y > self.rope.top + 10 else "down"} | ({"right"} if dx > 6 else {"left"} if dx < -6 else set())
                k |= {"jump"} if abs(dx) < 70 and self.n % 20 < 3 else set()
            elif self.rope is not None:
                k = {self.way}
        elif o[i["mob0 there"]]:
            dx, dy = o[i["mob0 dx"]], o[i["mob0 dy"]]
            if self.n % 40 < 25 or abs(dx) > 350:
                k = {"right" if dx > 0 else "left"}
            k |= {"attack"} if abs(dy) < 70 and abs(dx) < 380 else {"jump"} if dy < 0 and self.n % 30 < 3 else {"down", "jump"} if self.n % 60 < 3 else set()
        else:
            k = {"right" if self.n // 200 % 2 else "left"}
        if self.drinks and o[i["hp"]] < 0.5 * o[i["hp_max"]] and self.n % 20 < 2:
            k.add("hp")
        if o[i["mp"]] < 0.3 * o[i["mp_max"]] and self.n % 20 > 17:
            k.add("mp")
        for b in self.env.buffs:
            if o[i[f"buff {b}"]] == 0 and self.n % 90 < 3 and b != "Recovery":
                k = {f"buff:{b}"}
                break
        return frozenset(k & set(self.env.roles))


def pressed(env, seed, n, drinks=True) -> list:
    """The keys Somebody presses there."""
    who, o, out = Somebody(env, seed, drinks), env.reset(seed)[0], []
    for _ in range(n):
        out.append(who(o))
        o = env.step([out[-1]] * env.worlds)[0][0]
    return out


def play(env, keys, seed=1) -> tuple:
    """-> (the observations of its first world, a row a look; all its events)."""
    obs, told = [env.reset(seed)[0]], []
    for k in keys:
        o, ev, _ = env.step([k] * env.worlds)
        obs.append(o[0])
        told += ev[0]
    return np.array(obs), told


# ---- the same seed, the same episode ----------------------------------------------------------------------------------------
def digest(map_id, seed, n=900) -> str:
    env = Env(settings(map_id, BEE, ("Haste",)))
    obs, told = play(env, hands(env.roles, seed, n), seed)
    return hashlib.sha256(obs.tobytes() + repr([row(e) for e in told]).encode()).hexdigest()


def test_the_same_seed_gives_the_same_episode_after_a_reset_beside_others_and_in_another_process():
    env = Env(settings())
    keys = hands(env.roles, 3)
    a, ta = play(env, keys, 5)
    play(env, hands(env.roles, 9), 6)
    b, tb = play(env, keys, 5)                                                  # (the same world again)
    c, tc = play(Env(settings(), worlds=3), keys, 5)                            # (and with two others beside it)
    other, _ = play(env, keys, 6)
    assert a.tobytes() == b.tobytes() == c.tobytes() != other.tobytes() and ta == tb == tc and len(ta) > 50
    code = f"import sys; sys.path[:0] = [{str(REPO)!r}, {str(REPO / 'tests')!r}]; from test_sim_env import digest; print(digest({LINE1}, 4))"
    out = subprocess.run([sys.executable, "-c", code], cwd=REPO, capture_output=True, text=True, timeout=120)
    assert out.stdout.strip() == digest(LINE1, 4), out.stderr


def test_the_worlds_of_one_env_have_the_next_seeds_and_go_on_from_the_last_one():
    env, one = Env(settings(), worlds=3), Env(settings())
    keys = hands(env.roles, 2, 200)
    a = env.reset(10)
    assert [a[i].tobytes() for i in range(3)] == [one.reset(10 + i)[0].tobytes() for i in range(3)]
    for k in keys:
        env.step([k, (), k])
    a = env.reset(only=[1])                                                     # (the next seed: 13; the others go on)
    assert a[1].tobytes() == one.reset(13)[0].tobytes() and [p.n for p in env.players] == [200, 0, 200]


def test_the_world_is_the_one_those_keys_make_whether_it_is_looked_at_or_not():
    """Only the keys go in: at a step's beginning and the hand's delay after it."""
    env = Env(settings(LINE1, BEE))
    keys, w, down = hands(env.roles, 8), World(settings(LINE1, BEE)).reset(4), frozenset()
    _, told = play(env, keys, 4)
    for n, k in enumerate(keys):
        for role in env.roles:
            if role in down and role not in k:
                w.key(n / 30 + HANDS_S, role, False)
        for role in env.roles:
            if role in k and role not in down:
                w.key(n / 30 + HANDS_S, role, True)
        down = k
    w.run(len(keys) / 30)
    assert [row(e) for e in w.events[-len(told):]] == [row(e) for e in told] and len(told) > 50


# ---- what is seen is look.py's ----------------------------------------------------------------------------------------------
@pytest.mark.parametrize("map_id,profile,buffs", [(HG2, "Neuralz", ()), (LINE1, BEE, ("Haste", "Claw Booster")), (ANT4, BEE, ()), (SWAMP2, "Beeperz", ())])
def test_the_cheaper_look_sees_what_look_py_sees_to_the_bit(map_id, profile, buffs, monkeypatch):
    monkeypatch.setattr("neuro.sim.look.COVERS", map_id == SWAMP2)                # (there also with the mobs hidden that data/mob_holes.json says)
    env, seen = Env(settings(map_id, profile, buffs)), []
    p, keys_ = env.players[0], pressed(env, 2, 3000)
    env.reset(2)
    plain = Look(Eye(World(settings(map_id, profile, buffs)).reset(2)), env.names, Config())
    plain.memory = None                                          # (what is out of the picture, and the numbers it comes back under, are the Watcher's own)
    sight, places = p.look, set()
    tell = sight.tell
    sight.tell = lambda t, keys: seen.append((t, keys, tell(t, keys))) or seen[-1][2]
    down, away = frozenset(), 0

    def to(t):
        while plain.due <= t + 1e-9:
            plain.eye.run(plain.due)
            plain.take()
        plain.eye.run(t)
    to(0.0)
    plain.arrive(0.0)
    plain.tell(0.0, [])
    for n, k in enumerate(keys_):
        env.step([k])
        to(n / 30 + HANDS_S)
        for role in sorted(env.roles, key=env.roles.index):
            if role in down and role not in k:
                plain.eye.key(n / 30 + HANDS_S, role, False)
        for role in env.roles:
            if role in k and role not in down:
                plain.eye.key(n / 30 + HANDS_S, role, True)
        down = k
        to((n + 1) / 30)
        plain.arrive((n + 1) / 30)
        t, keys, a = seen[-1]
        b = plain.tell(t, keys)
        assert a._replace(mobs=[]) == b._replace(mobs=[], news=[]) and a.mobs == [m._replace(vx=0.0) for m in b.mobs if m.state != "offscreen"], n
        places.add(a.us["place"])
        away += any(m.state == "offscreen" for m in b.mobs)
    assert places == {"stand", "air", "rope"} and away > 500 and type(plain.track) is TrackPlace


@pytest.mark.parametrize("map_id", [HG2, LINE1, ANT4, PERION])
def test_our_place_by_the_rule_for_one_point_is_the_graphs(map_id):
    g = map_of(map_id).graph
    q, r, places = One(g), random.Random(map_id), set()
    ids = [int(i) for i in g.ids]
    x0, x1, y0, y1 = g.bounds["left"] - 50, g.bounds["right"] + 50, g.bounds["top"], g.bounds["bottom"]
    for i in range(6000):
        x, y, last = r.uniform(x0, x1), r.uniform(y0, y1), r.choice(ids)
        if i % 2:                                                               # (on and about a floor or a rope)
            k = r.randrange(len(ids))
            if ids[k] > 0:
                x = r.choice((float(g.left[k]), float(g.right[k]), r.uniform(float(g.left[k]), float(g.right[k]))))
                y = float(np.nan_to_num(g.surface_y(np.array([ids[k]]), np.array([x]))[0]))
                last = r.choice((ids[k], last))
            else:
                j = -1 - ids[k]
                x, y = float(g.rope_x[j]) + r.choice((0, 3, -6, 12)), r.uniform(float(g.rope_top[j]) - 8, float(g.rope_bottom[j]) + 8)
            y += r.choice((0.0, 1.0, -3.0, 4.0, -5.0, 9.0))
        x, y = (float(round(x)), float(round(y))) if i % 3 else (x, y)
        a = [np.array([v]) for v in (x, y, r.choice((0.0, 4.0, -7.0)), r.choice((0.0, 0.0, 1.0, -2.0, 6.0)), last, r.choice(ids))] + [np.array([r.random() < 0.7])]
        A, B = g.place(*a[:6], climb=a[6]), q.place(*a[:6], climb=a[6])
        assert (int(A.place[0]), int(A.node[0]), int(A.from_node[0])) == (int(B.place[0]), int(B.node[0]), int(B.from_node[0])), (i, x, y)
        assert A.off[0] == B.off[0] or math.isnan(A.off[0]) and math.isnan(B.off[0])
        places.add(int(A.place[0]))
    assert places == {0, 1, 3}


# ---- gate (c): nothing the tracker cannot see -------------------------------------------------------------------------------
class Watched:
    """An env, and what each of its pictures really shows: the mobs in it that have faded in, with their state and what their HP meter shows, and our feet."""

    def __init__(self, s, seed):
        self.env = Env(s)
        self.shown: dict = {}
        self.first = self.env.reset(seed)[0]
        self.w, look = self.env.players[0].world, self.env.players[0].look
        take = look.take

        def taken():
            n, w, view = look.n, self.w, look.view()
            now = w.state()
            self.shown[n] = ([(m.id, m.kind, m.x, m.y, m.node, m.state, m.meter) for m in now.mobs if in_view(m.x, m.y - MIDDLE_PX, view) and (m.born == 0 or w.t - m.born >= BORN_S)],
                             (now.us.x, now.us.y, now.us.place, now.us.mp), view)
            take()
        look.take = taken

    def views(self, m) -> bool:
        look = self.env.players[0].look
        return in_view(self.w.x(m, self.w.t), self.w.y(m, self.w.t) - MIDDLE_PX, look.view())


def far(q) -> list:
    """The living mobs well out of the picture."""
    w, ((x0, y0, x1, y1), _) = q.w, q.env.players[0].look.view()
    return [m for m in w.mobs.values() if m.phase != DYING and (w.x(m, w.t) < x0 - 250 or w.x(m, w.t) > x1 + 250 or w.y(m, w.t) < y0 - 150 or w.y(m, w.t) > y1 + 150)]


def later(w, names, by) -> int:
    """What the world has to do later under one of these names, moved by so many seconds -> how many."""
    n = 0
    for i, (t, k, what, a) in enumerate(w._todo):
        if what.__name__ in names:
            a = (a[0] + by,) if what.__name__ == "_round_or_wait" else a
            w._todo[i], n = (t + by, k, what, a), n + 1
    heapq.heapify(w._todo)
    return n


def moved(q):
    ms = far(q)
    for m in ms:
        m.x, m.since = m.lo if m.x > (m.lo + m.hi) / 2 else m.hi, q.w.t
    return ms


def weaker_far(q):
    ms = far(q)
    for m in ms:
        m.hp = 1
    return ms


def gone(q):
    ms = far(q)[:2]
    for m in ms:
        del q.w.mobs[m.id]
        q.w.live -= 1
    return ms


def weaker(q):
    ms = [m for m in q.w.mobs.values() if q.views(m) and not m.struck and not m.due]
    for m in ms:
        m.hp = 1 + m.hp // 3
    return ms


def round_later(q):
    return later(q.w, ("_round", "_round_or_wait"), 2.5)


def star_later(q):
    return later(q.w, ("_star",), 0.15)


def walks_on(q):
    """Mobs in the picture that will stop or turn later than they would."""
    ms = [m for m in q.w.mobs.values() if q.views(m) and m.phase == 0 and m.v and m.until - q.w.t > 0.4 and m.until == m.walk_until]
    for m in ms:
        m.walk_until += 1.0
        m.until = min(m.walk_until, q.w.t + ((m.hi if m.v > 0 else m.lo) - q.w.x(m, q.w.t)) / m.v)
    return ms


def fewer_stars(q):
    q.w.thrown += 5
    return True


def next_touch(q):
    """Another number at the next touch, and whether it hits at all."""
    q.w._touch_luck.random()
    return True


HIDDEN = [(moved, ANT4), (weaker_far, ANT4), (gone, ANT4), (weaker, HG2), (round_later, HG2), (star_later, LINE1), (walks_on, LINE1), (fewer_stars, LINE1), (next_touch, HG2)]


def aside(change, map_id, seed, begin=150, n=2700) -> tuple:
    """Two worlds alike, then `change` in the second only -> (the look it was made at, the first look whose picture shows a difference, the first look whose observation has one)."""
    s = settings(map_id, "Neuralz" if map_id == HG2 else BEE)
    a, b = Watched(s, seed), Watched(s, seed)
    assert a.first.tobytes() == b.first.tobytes()
    who, o, at, shown, told = Somebody(a.env, seed), a.first, None, None, None
    for i in range(n):
        k = who(o)
        if at is None and i >= begin and change(b):
            at = i
        x, y = a.env.step([k])[0], b.env.step([k])[0]
        o = x[0]
        if told is None and x.tobytes() != y.tobytes():
            told = i + 1
        if told is not None:
            break
    for i in sorted(a.shown):
        if at is not None and i >= at and i in b.shown and a.shown[i] != b.shown[i]:
            shown = i
            break
    return at, shown, told


@pytest.mark.parametrize("change,map_id", HIDDEN, ids=[c.__name__ for c, _ in HIDDEN])
def test_what_cannot_be_seen_changes_nothing_until_a_picture_shows_it(change, map_id):
    waits = []
    for seed in range(1, 4 if change is fewer_stars else 13):
        if len(waits) == 4:
            break
        at, shown, told = aside(change, map_id, seed)
        assert at is not None, "nothing to change"
        if told is not None and change is not next_touch:
            assert shown is not None and told >= shown, (seed, at, shown, told)
        if told is not None:
            waits.append(told - at)
    if change is fewer_stars:
        assert not waits                                                        # (nothing we show counts them: the page says so)
    else:
        assert len(waits) >= 3 and max(waits) >= 5, waits                       # (it does come out: the check looks at something)


def test_a_number_told_late_is_not_there_before():
    """Our HP: a hit's number shows HP_S after it, at the picture that comes then."""
    env = Env(settings(mobs=Mobs(), seconds=300))
    hp, who, hurt = env.index("hp"), Somebody(env, 5, drinks=False), []
    obs = [env.reset(3)[0]]
    for i in range(6000):
        o, ev, done = env.step([who(obs[-1])])
        obs.append(o[0])
        hurt += [(e.t, i + 1) for e in ev[0] if e.what == "touch" and e.lost]
        if hurt:
            break
    t, i = hurt[0]
    for _ in range(20):
        obs.append(env.step([()])[0][0])
    first = next(n for n in range(i, len(obs)) if obs[n][hp] < obs[i - 1][hp])
    assert first == math.ceil((t + HP_S + PICTURE_S) * 30 - 1e-9)


def test_the_watcher_has_no_world_and_what_the_engine_adds_to_a_look_is_not_read():
    """Its numbers come of `Seen` and our own keys alone: told the same again, another one says the same. And what `Seen` holds of mobs out of the picture or fading in may be anything."""
    s = settings(ANT4, BEE)
    env, kept = Env(s), []
    p = env.players[0]
    tell = p.watcher.tell
    p.watcher.tell = lambda *a: kept.append((a, tell(*a))) or kept[-1][1]
    env.reset(2)
    for k in hands(env.roles, 6, 900):
        env.step([k])
    a, b = Watcher(*env.watch(p.world)), Watcher(*env.watch(p.world))
    junk, engine = 0, (World, W.Mob, W.Kind, W.Map, Look, Eye, Sheet, Env, E.Player)
    assert not [o for o in reach(p.watcher) + reach(a) if isinstance(o, engine)] and len(reach(p.watcher)) > 100
    for (seen, young, until, icon, down), row_ in kept:
        r = random.Random(len(seen.mobs))
        ghost = seen.mobs[0]._replace(id=10 ** 6, x=r.uniform(-900, 900), hp=0.5, state="offscreen") if seen.mobs else None
        born = seen.mobs[0]._replace(id=10 ** 6 + 1, x=seen.us["x"]) if seen.mobs else None
        junk += ghost is not None
        assert a.tell(seen, young, until, icon, down) == row_
        assert b.tell(seen._replace(mobs=seen.mobs + [q for q in (ghost, born) if q]), {*young, 10 ** 6 + 1}, until, icon, down) == row_
    assert junk > 500


def reach(o) -> list:
    """Everything that object leads to (no modules, classes or functions)."""
    seen, todo = {}, [o]
    while todo:
        q = todo.pop()
        if id(q) in seen or isinstance(q, type) or type(q).__name__ in ("module", "function", "builtin_function_or_method", "getset_descriptor", "member_descriptor"):
            continue
        seen[id(q)] = q
        todo += [v for v in gc.get_referents(q)]
    return list(seen.values())


def test_a_mob_that_walks_over_to_a_floor_of_the_picture_is_in_it():
    """Which floors reach into the picture is found anew when a mob has changed its own (docs/game_rules.md C3), though nobody came or went."""
    env = Env(settings(SWAMP2, "Beeperz"))
    env.reset(1)
    p = env.players[0]
    w, look = p.world, p.look
    m = next(m for m in w.mobs.values() if not m.kind.flies)
    w._room(m, 100)
    m.x, m.since, m.way, m.walk_until = 1048.0, w.t, -1, w.t + 1e3
    w._go(m, w.t)
    w.map.terrain.floors[100].low, was = -1e6, w.map.terrain.floors[100].low        # (as if its first floor were far over the picture)
    try:
        look.of = None
        x, y = 500.0, w.map.terrain.floors[96].y(1000.0) - 400
        assert m not in look._about(x, y)
        w.run(w.t + 0.2)
        w.x(m, w.t)
        assert m.node == 96 and m in look._about(x, y)
    finally:
        w.map.terrain.floors[100].low = was


def test_our_place_is_not_told_before_the_name_tag_was_ever_read():
    env = Env(settings())
    p = env.players[0]
    env.reset(1)
    p.watcher.clear()
    u = dict(p.look._now[1], seen=False, x=123.0, y=456.0, vx=9.0, vy=9.0, place="air")
    seen = _seen(u, [])
    out = p.watcher.tell(seen, (), {}, False, frozenset())
    at = lambda name: out[env.index(name)]                                      # noqa: E731
    assert (at("seen"), at("x"), at("y"), at("vx"), at("in_air"), at("standing")) == (0.0, 1000 + 683, 2000 + 350, 0.0, False, False)


# ---- the mobs as a player remembers them ------------------------------------------------------------------------------------
def _seen(us, mobs, t=1.0, corner=(1000.0, 2000.0), at=None):
    from neuro.sim.look import Seen, view_at
    return Seen(t - 0.067, t, us, mobs, [], view_at(corner), at)


def watcher(env) -> tuple:
    """-> (a fresh watcher; a function: these mobs, at that time and corner -> [(number, dx, unseen, hp_known, hp)] it tells)."""
    from neuro.sim.look import Mob
    w, k0 = Watcher(*env.watch(env.players[0].world)), env.index("mob0 there")
    u = dict(env.players[0].look._now[1], seen=True, x=1683.0, y=2350.0, node=env._ids[0], place="stand")

    def tell(mobs, t, corner=(1000.0, 2000.0), young=()):
        out = w.tell(_seen(u, [Mob(i, env.kinds[0], x, 2350.0, env._ids[0], state, state != "dying", hp) for i, x, state, hp in mobs], t, corner, (1683.0, 2350.0)), young, {}, False, frozenset())
        cols = [out[k:k + E.MOB_FIELDS] for k in range(k0, len(out), E.MOB_FIELDS)]
        assert out[env.index("mobs")] == len(cols)
        return [(c[1], c[3], round(c[6], 3), c[9], c[10]) for c in cols]
    return w, tell


def test_a_mob_that_left_the_picture_is_remembered_where_it_was_for_four_seconds():
    env = Env(settings())
    env.reset(1)
    _, tell = watcher(env)
    assert tell([(7, 2340.0, "live", None)], 1.0) == [(1, 657.0, 0.0, 0.0, 0.0)]
    assert tell([(7, 2400.0, "offscreen", None)], 2.0) == [(1, 657.0, 1.0, False, 0.0)]
    assert tell([], 4.9) == [(1, 657.0, 3.9, False, 0.0)]                       # (that it died there meanwhile nobody saw)
    assert tell([], 5.1) == []
    assert tell([(7, 2300.0, "live", 0.5)], 6.0) == [(2, 617.0, 0.0, False, 0.0)]       # (a new one to us, whose HP we have not seen fall)
    assert tell([(7, 2300.0, "live", 0.25)], 6.1) == [(2, 617.0, 0.0, True, 0.25)]


def test_a_remembered_mob_is_forgotten_when_its_place_is_in_the_picture_and_it_is_not_there():
    env = Env(settings())
    env.reset(1)
    _, tell = watcher(env)
    tell([(7, 2340.0, "live", None)], 1.0)
    assert len(tell([], 1.2)) == 1                                              # (just past the side)
    assert tell([], 1.4, corner=(1500.0, 2000.0)) == []
    tell([(8, 1700.0, "dying", None)], 2.0)
    assert tell([], 2.1) == []


def test_a_new_mob_is_there_when_the_tracker_finds_it():
    env = Env(settings(), mobs=60)
    k0, F = env.index("mob0 there"), E.MOB_FIELDS
    o, who = env.reset(2)[0], Somebody(env, 4)
    p, seen = env.players[0], 0
    for i in range(3000):
        obs, ev, done = env.step([who(o)])
        o = obs[0]
        if done[0]:
            break
        t = (i + 1) / 30 - PICTURE_S
        young = {m.id for m in p.world.mobs.values() if m.born > 0 and t - m.born < BORN_S - 1e-6}
        assert not young & set(p.watcher.known), i
        seen += bool(young)
    assert seen > 20 and k0 + 60 * F == len(env.fields)


# ---- a step's keys ----------------------------------------------------------------------------------------------------------
def test_a_step_holds_its_keys_for_a_thirtieth_of_a_second_after_the_hands_delay():
    env = Env(settings())
    env.reset(1)
    w, sent = env.players[0].world, []
    key = w.key
    w.key = lambda t, role, down: sent.append((round(t, 4), role, down)) or key(t, role, down)
    for k in ({"right"}, {"right", "attack"}, {"right"}, (), "jump"):
        env.step([k])
    t = [round(n / 30 + HANDS_S, 4) for n in range(5)]
    assert sent == [(t[0], "right", True), (t[1], "attack", True), (t[2], "attack", False), (t[3], "right", False), (t[4], "jump", True)]
    assert env.players[0].world.t == pytest.approx(5 / 30) and list(env.obs[0][[env.index("key jump"), env.index("key right")]]) == [1.0, 0.0]


def test_of_one_steps_keys_the_ones_let_go_come_first_then_down_before_jump_before_the_throw():
    env = Env(settings())
    env.reset(1)
    w, sent = env.players[0].world, []
    env.step([{"up", "attack"}])
    key = w.key
    w.key = lambda t, role, down: sent.append((role, down)) or key(t, role, down)
    env.step([{"attack", "jump", "down"}])
    env.step([()])
    env.step([{"attack", "jump"}])
    assert sent == [("up", False), ("down", True), ("jump", True), ("down", False), ("jump", False), ("attack", False), ("jump", True), ("attack", True)]


def test_keys_are_roles_and_anything_else_is_refused_by_name():
    env = Env(settings(LINE1, BEE), worlds=2)
    env.reset(1)
    assert env.roles[:6] == ("left", "right", "up", "down", "jump", "attack") and {"hp", "mp", "buff:Haste", "buff:Claw Booster"} <= set(env.roles)
    with pytest.raises(ValueError, match="no such role: space"):
        env.step([{"space"}, ()])
    with pytest.raises(ValueError, match="1 sets of keys for 2 worlds"):
        env.step([()])
    with pytest.raises(RuntimeError, match="reset first"):
        Env(settings()).step([()])
    with pytest.raises(ValueError, match="hands"):
        Env(settings(), hands=0.04)


def test_a_buff_of_ours_is_told_from_its_key_for_as_long_as_it_lasts():
    env = Env(settings(LINE1, BEE, fill=0))
    env.reset(1)
    c, w, was = env.index("buff Haste"), env.players[0].world, None
    env.step([{"buff:Haste"}])
    long = w.sheet.buffs["Haste"].time_s
    for i in range(1, 60):
        o, ev, _ = env.step([()])
        on = [e.t for e in w.events if e.what == "buff"]
        shows = bool(on) and (i + 1) / 30 - PICTURE_S >= on[0]
        assert (o[0][c] != 0) == shows, i
        if shows:
            assert o[0][c] == pytest.approx(HANDS_S + long - ((i + 1) / 30 - o[0][env.index("late")]), abs=0.01)
            was = i
    assert was


# ---- the end of an episode --------------------------------------------------------------------------------------------------
def test_an_episode_ends_by_its_time_and_the_world_then_stands_still():
    env = Env(settings(seconds=1.0), worlds=2)
    env.reset(1)
    for i in range(30):
        obs, ev, done = env.step([{"right"}, ()])
        assert list(done) == [i == 29] * 2
    assert env.why == ("time", "time")
    again, ev, done = env.step([{"left"}, {"left"}])
    assert again.tobytes() == obs.tobytes() and ev == [[], []] and all(done)
    env.reset(only=[0])
    assert env.why == (None, "time") and list(env.step([(), ()])[2]) == [False, True]


@pytest.mark.parametrize("again_s", [None, 0.5])
def test_an_episode_ends_by_a_death_or_goes_on_when_the_settings_say_so(again_s):
    env = Env(settings(again_s=again_s))
    env.reset(1)
    w = env.players[0].world
    told, o, dx = [], env.obs, env.index("mob0 dx")
    for i in range(3600):
        w.hp = min(w.hp, 3)
        o, ev, done = env.step(["right" if o[0][dx] > 0 else "left"])
        told += [e.what for e in ev[0]]
        if done[0] or "back" in told:
            break
    assert "death" in told and env.why == (("death",) if again_s is None else (None,)) and done[0] == (again_s is None)


# ---- the numbers ------------------------------------------------------------------------------------------------------------
def test_every_field_says_where_it_is_from_and_stays_in_its_range():
    env = Env(settings(LINE1, "Beeperz", seconds=300))
    obs, _ = play(env, pressed(env, 3, 5000), 3)
    names, lo, hi = [f.name for f in env.fields], np.array([f.low for f in env.fields]), np.array([f.high for f in env.fields])
    assert len(set(names)) == len(names) == obs.shape[1] and obs.dtype == np.float32
    assert {f.of for f in env.fields} == {"Seen.us", "Seen.view", "Seen.t", "Seen.mobs", "Look.icon", "own keys", "own buffs"}
    bad = [(names[i], obs[:, i].min(), obs[:, i].max()) for i in range(len(names)) if obs[:, i].min() < lo[i] - 1e-3 or obs[:, i].max() > hi[i] + 1e-3]
    assert not bad and np.isfinite(obs).all()
    used = [n for i, n in enumerate(names) if np.ptp(obs[:, i]) > 0]
    assert {"x", "vy", "in_air", "on_rope", "floor", "hp", "mp", "exp", "mobs", "key left", "mob0 dx", "mob0 hp", "mob0 hit", "mob0 dying"} <= set(used) and any(n.endswith("unseen") for n in used)


def test_the_observation_says_what_is_there():
    """Its numbers held against the engine's own state at the picture's time."""
    env = Env(settings(HG2), teacher=True)
    env.reset(4)
    twin = World(settings(HG2)).reset(4)
    twin.run(31 / 30 - PICTURE_S)
    for _ in range(31):
        obs, _, _ = env.step([()])
    o, s = dict(zip((f.name for f in env.fields), obs[0])), twin.state()
    f = env.floors[int(o["floor"]) - 1]
    assert (o["x"], o["y"]) == (math.floor(s.us.x + 0.5), math.floor(s.us.y + 0.5)) and o["standing"] == 1 and f.left - o["x"] == o["floor_left"] and o["floor_left"] < 0 < o["floor_right"]
    near = {(round(m.x - s.us.x), round(m.y - s.us.y)): m for m in s.mobs if m.born == 0}
    for k in range(int(o["mobs"])):
        m = next((m for (dx, dy), m in near.items() if abs(dx - o[f"mob{k} dx"]) <= 1 and abs(dy - o[f"mob{k} dy"]) <= 1), None)
        assert m is not None and env.kinds[int(o[f"mob{k} kind"]) - 1] == m.kind
    assert o["mobs"] > 0 and (o["hp"], o["hp_max"]) == (s.us.hp, s.us.hp_max)


def test_the_engines_state_is_for_a_teacher_who_asks_for_it():
    env = Env(settings())
    env.reset(1)
    with pytest.raises(PermissionError, match="teacher"):
        env.teacher(0)
    env = Env(settings(), teacher=True)
    env.reset(1)
    assert env.teacher(0).mobs[0].hp > 0 and not any("teacher" in f.name for f in env.fields)


def test_fewer_slots_hold_the_nearest_mobs_and_say_how_many_there_are():
    a, b = Env(settings()), Env(settings(), mobs=2)
    keys = hands(a.roles[:6], 3, 200)
    x, _ = play(a, keys, 2)
    y, _ = play(b, keys, 2)
    k = a.index("mob0 there") + 2 * E.MOB_FIELDS
    assert (x[:, :k] == y).all() and y[:, a.index("mobs")].max() > 2


# ---- its page, and what it loads --------------------------------------------------------------------------------------------
def test_the_page_names_every_field_and_its_example_runs():
    page = (REPO / "docs" / "sim_env.md").read_text(encoding="utf-8")
    code = re.search(r"```python\n(.*?)```", page, re.S)[1]
    assert len([x for x in code.splitlines() if x.strip()]) <= 15
    exec(compile(code.replace("seconds=600", "seconds=20"), "docs/sim_env.md", "exec"), {"__name__": "example"})
    env = Env(settings(LINE1, BEE))
    cells = set(re.findall(r"`([^`]+)`", re.sub(r"```.*?```", "", page, flags=re.S)))
    for f in env.fields:
        name = re.sub(r"^mob\d+ ", "mobK ", f.name)
        name = re.sub(r"^(key|buff|potions) .*", r"\1 NAME", name)
        assert name in cells, f.name


def test_nothing_of_a_picture_or_a_keyboard_is_loaded():
    code = ("import sys\nfrom neuro.sim.env import Env\nfrom neuro.sim.settings import Character, Settings\nenv = Env(Settings(10001011, Character('Neuralz')))\nenv.reset(1)\n"
            "env.step([{'right'}])\nprint('LOADED', *sys.modules)")
    out = subprocess.run([sys.executable, "-c", code], cwd=REPO, capture_output=True, text=True, timeout=120)
    mods = out.stdout.split()
    assert "LOADED" in mods, out.stderr
    assert not [m for m in mods if m.split(".")[0] in ("cv2", "torch", "PySide6", "PIL", "serial", "gymnasium")
                or m.startswith(("neuro.keyboard", "neuro.motor", "neuro.brain.utility", "neuro.brain.v", "neuro.runtime", "neuro.sim.draw", "neuro.sim.app", "neuro.card.")) and m != "neuro.card.lateness"]
