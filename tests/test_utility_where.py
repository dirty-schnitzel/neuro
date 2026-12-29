"""brain/utility/where.py (PLAN-movement V1, V3-V6, step MV-1): the memory per place, the round's clock, the belief and the
choice of where to go - on small made-up maps, with a Situation of our own."""
import dataclasses
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from neuro import profile
from neuro.brain.utility import style as styles
from neuro.brain.utility.mover import TOL
from neuro.brain.utility.situation import OurFacts, Situation
from neuro.brain.utility.where import Clock, Counted, Where
from neuro.config import Config
from neuro.humanize import Humanizer
from neuro.track import facts as F
from neuro.track.graph import Graph

CFG = Config().utility
KIND, OTHER, FLYER = 101, 102, 103
BODY = (-20.0, -30.0, 20.0)


def fh(i, x1, y1, x2, y2):
    return {"id": i, "x1": x1, "y1": y1, "x2": x2, "y2": y2, "prev": 0, "next": 0}


def spawn(kind, x, y, foot):
    return {"id": kind, "x": x, "y": y, "footholdId": foot}


def world(floors, mobs=(), ropes=()):
    """`floors`: {id: (x1, x2, y)}, each reached by a jump from the one 60 px under it; `ropes`: [(x, top, bottom)]."""
    return Graph({"id": 1, "footholds": {str(i): fh(i, a, y, b, y) for i, (a, b, y) in floors.items()},
                  "ladderRopes": [{"x": x, "y1": a, "y2": b, "isLadder": False} for x, a, b in ropes], "mobs": list(mobs)}, edges=False)


def registry(who="Neuralz"):
    reg = F.base(Config())
    F.add_profile(reg, profile.load(who))
    for k, exp, fly in ((KIND, 10, False), (OTHER, 40, False), (FLYER, 20, True)):
        reg.put(f"mob.{k}.exp", exp, "", "test")
        reg.put(f"mob.{k}.fly", fly, "", "test")
        reg.put(f"mob.{k}.body_box", [-20, -30, 20, 0], "", "test")
    return reg


STYLE = styles.load("user")
STYLE_WITHOUT = dataclasses.replace(STYLE, where={k: v for k, v in STYLE.where.items() if k != "left"})     # (a file from before the term)


class Rig:
    """A Where on a small map, fed by hand: `look(t, us, mobs, view)`; mobs = [(id, kind, x, y, node)]."""

    def __init__(self, floors, mobs=(), area=None, L=1.0, jitter=0.0, who="Neuralz", rho=3.0, seed=1, ropes=(), rule=False,
                 style=None, one=False, thin=False):
        self.g, self.reg = world(floors, mobs, ropes), registry(who)
        self.f, self.rho = OurFacts.of(self.reg), rho
        self.hz = Humanizer(jitter, seed)
        cfg = Config()
        cfg.utility.where_just_left, cfg.utility.where_one_list, cfg.utility.where_thin = rule, one, thin
        self.w = Where(style or STYLE, cfg, self.hz, self.reg, self.g, area, L)
        self.floors, self.s = floors, None

    def look(self, t, us, mobs=(), view=None, events=(), dying=(), casts=(), place="stand", y=None):
        node, x = us
        y = (self.floors[node][2] if node in self.floors else 0.0) if y is None else y
        n = len(mobs)
        a = lambda k, t: np.array([m[k] for m in mobs], t)          # noqa: E731
        self.s = s = Situation(
            t=t, period=1 / 30, seen=True, x=float(x), y=float(y), place=place, node=node, floor=node, f=self.f, rho=self.rho,
            price=self.rho, mob_id=a(0, np.int64), mob_kind=a(1, np.int64), mob_x=a(2, float), mob_y=a(3, float),
            mob_node=a(4, np.int64), mob_seen=np.ones(n, bool), mob_live=np.array([m[0] not in dying for m in mobs], bool),
            mob_hp=np.full(n, np.nan), mob_body=np.tile(BODY, (n, 1)), mob_ok=np.array([m[0] not in dying for m in mobs], bool),
            events=list(events), casts=tuple(casts), x_cast=float(x), floor_y=float(y), ground=self.g,
            view=(view or (-1e4, -1e4, 1e4, 1e4), ()))
        self.w.observe(s)
        return s

    def choose(self, left=None, hit=(), cycle=1.0, delay=0.1, doomed=()):
        s = self.s
        mobs = [Counted(i, (left or {}).get(int(m), 1), int(m) in hit) for i, m in enumerate(s.mob_id) if s.mob_live[i] and int(m) not in doomed]
        return self.w.choose(s, mobs, cycle, delay)

    def place(self, node, x):
        return self.w.P.at(node, x)


def born(i, kind=KIND):
    return {"ev": "mob_new", "id": i, "kind": kind, "how": "faded in"}


STEPS = {1: (0, 1200, 600), 2: (300, 900, 540), 3: (300, 900, 480), 4: (300, 900, 420), 5: (300, 900, 360)}
APART = {1: (0, 1200, 600), 2: (0, 1200, 540), 3: (0, 1200, 480), 4: (0, 1200, 420), 5: (0, 1200, 360), 6: (0, 1200, 300)}


# ---- the clock -------------------------------------------------------------------------------------------------------
def test_a_round_comes_a_period_after_the_last_birth_seen():
    c = Clock(7.083)
    c.birth(100.0)
    c.death(101.0)
    n = c.n
    c.tick(107.0)
    assert c.n == n
    c.tick(107.1)
    assert c.n == n + 1 and c.last == pytest.approx(107.083)


def test_the_clock_waits_with_no_death_and_the_round_follows_the_next_one():
    c = Clock(7.083)
    c.birth(100.0)
    n = c.n
    c.tick(150.0)
    assert c.n == n and c.waiting(150.0)
    c.death(150.0)
    c.tick(150.4)
    assert c.n == n
    c.tick(150.6)
    assert c.n == n + 1 and 150.0 <= c.last <= 151.0 and not c.waiting(151.0)


def test_every_birth_seen_sets_the_clock_again_and_a_rounds_births_are_one_round():
    c = Clock(7.083)
    c.birth(100.0)
    n = c.n
    c.death(103.0)
    c.birth(107.6)                                              # the round, later than foretold: anchored on it
    assert c.n == n + 1 and c.last == 107.6
    c.birth(107.9)
    assert c.n == n + 1 and c.last == 107.6
    c.death(108.0)
    c.tick(114.0)
    c.tick(114.7)
    assert c.n == n + 2


def test_the_rounds_to_come_until_we_are_there():
    c = Clock(7.0)
    c.birth(100.0)
    assert c.by(120.0) == c.n                                   # nobody died: none will come
    c.death(101.0)
    assert c.by(106.9) == c.n and c.by(107.1) == c.n + 1        # one: the next waits for a death of its own


# ---- the belief ------------------------------------------------------------------------------------------------------
FAR = {1: (0, 1000, 600), 2: (2000, 3000, 600)}
FAR_SPAWNS = [spawn(KIND, x, 600, 2) for x in (2050, 2350, 2550, 2850)]
HERE, THERE = (-300.0, 0.0, 1100.0, 900.0), (1900.0, 0.0, 3300.0, 900.0)


def test_what_a_place_out_of_view_is_believed_to_hold():
    """c x [the walkers left + r x its free points x the rounds since], no more than it has spawn points."""
    r = Rig(FAR, FAR_SPAWNS)
    w = r.w
    for k in range(40):                                         # the far floor seen: one mob on it, then we go away
        r.look(k / 10, (2, 2500), [(7, KIND, 2350.0, 600.0, 2)], THERE)
    k = r.place(2, 2350.0)
    assert w.believed(4.0)[k] == 0.0                            # in view: seen, not believed
    for i in range(30):
        r.look(4 + i / 10, (1, 500), [], HERE)
    left = w.believed(6.8)                                      # last seen 2.9 s ago: where it was
    assert left[k] == pytest.approx(w.c, abs=0.05) and left.sum() == pytest.approx(w.c, abs=0.05)
    w.clock.birth(7.0)
    w.clock.death(7.5)
    for i in range(90):
        r.look(7.5 + i / 10, (1, 500), [], HERE)
    now = w.believed(16.4)
    # one free point, the birth's own round and the one 7.083 s after it; the mob anywhere on its floor's four places
    assert now[r.place(2, 2850.0)] == pytest.approx(w.c * (0.25 + 2 * w.r), abs=0.01)
    assert now[r.place(2, 2350.0)] == pytest.approx(w.c * 0.25, abs=0.01)       # blocked by its own kind
    w.clock.n += 200
    assert (w.believed(16.4) <= np.maximum(w.P.spawns, 0) + 1e-9).all()


def test_the_own_kind_within_100_px_blocks_a_point_and_another_kind_does_not():
    r = Rig(FAR, [spawn(KIND, 500, 600, 1)])
    r.look(0.0, (1, 100), [(1, KIND, 420.0, 600.0, 1)])
    assert not r.w.free(0.0)[0]
    r.look(0.1, (1, 100), [(2, OTHER, 480.0, 600.0, 1)])
    r = Rig(FAR, [spawn(KIND, 500, 600, 1)])
    r.look(0.1, (1, 100), [(2, OTHER, 480.0, 600.0, 1)])
    assert r.w.free(0.1)[0]


def test_r_is_the_births_a_free_point_in_view_over_the_last_five_rounds():
    pts = [spawn(KIND, 100 + 200 * i, 600, 1) for i in range(5)]
    r = Rig({1: (0, 1100, 600)}, pts)
    w, t, n = r.w, 0.0, 100
    assert w.r == CFG.where_rate
    r.look(t, (1, 500))
    for rnd in range(9):                                        # nine rounds, two of the five free points fill each time
        t = 10 + 7.083 * rnd
        r.look(t - 0.1, (1, 500))
        n += 2
        r.look(t, (1, 500), [(n, KIND, 100.0, 600.0, 1), (n + 1, KIND, 300.0, 600.0, 1)], events=[born(n), born(n + 1)])
        r.look(t + 1, (1, 500), [(n, KIND, 100.0, 600.0, 1), (n + 1, KIND, 300.0, 600.0, 1)], dying=(n, n + 1))
        r.look(t + 2, (1, 500))
    assert len(w.rounds) == 5
    want = (10 + CFG.where_rate * CFG.where_rate_n) / (25 + CFG.where_rate_n)
    assert w.r == pytest.approx(want, abs=0.02)


def arrive(r, t, found, there=2, rounds=6):
    """Away from the far floor for a while, then back with `found` mobs on it."""
    for i in range(30):
        r.look(t + i / 10, (1, 500), [], HERE)
    r.w.clock.n += rounds                                       # went by while we were away
    mobs = [(1000 + int(t) * 10 + j, KIND, 2350.0 + 5 * j, 600.0, 2) for j in range(found)]
    for i in range(10):
        r.look(t + 3 + i / 10, (there, 2350), mobs, THERE)
    r.look(t + 4, (there, 2350), [], THERE)
    for i in range(20):
        r.look(t + 4 + i / 10, (there, 2350), [], THERE)
    return t + 6


def test_c_moves_toward_what_is_found_over_what_was_expected():
    lots, none = Rig(FAR, FAR_SPAWNS), Rig(FAR, FAR_SPAWNS)
    assert lots.w.c == none.w.c == 1.0
    t = 0.0
    for _ in range(12):
        arrive(none, t, 0)
        t = arrive(lots, t, 4)
    assert lots.w.c > 1.15 and none.w.c < 0.7
    assert lots.w.arrivals and none.w.arrivals


def test_a_walkers_x_is_trusted_for_three_seconds_and_its_floor_for_good():
    r = Rig(FAR, FAR_SPAWNS)
    for i in range(20):
        r.look(i / 10, (2, 2500), [(7, KIND, 2350.0, 600.0, 2)], THERE)
    for i in range(80):
        r.look(2 + i / 10, (1, 500), [], HERE)
    far = r.w.P.ground == r.w.P.ground_of(2)
    left = r.w.left(4.5)                                        # last seen at 1.9 s
    assert left[r.place(2, 2350.0)] == 1.0
    left = r.w.left(9.9)
    assert left[far].sum() == pytest.approx(1.0) and (left[far] > 0).all() and left[~far].sum() == 0


def test_a_mob_seen_to_die_or_gone_from_its_place_is_forgotten():
    r = Rig(FAR, FAR_SPAWNS)
    two = [(7, KIND, 2350.0, 600.0, 2), (8, KIND, 2550.0, 600.0, 2)]
    r.look(0.0, (2, 2500), two, THERE)
    r.look(0.1, (2, 2500), two, THERE, dying=(7,))
    assert set(r.w.known) == {8} and r.w.deaths == 1
    for i in range(12):
        r.look(0.2 + i / 10, (2, 2500), [], THERE)              # its place in the picture without it
    assert not r.w.known


def test_a_walker_of_a_ground_wider_than_the_picture_is_forgotten_once_all_of_it_was_looked_at():
    """Line 1's floors are 3,490 px: never whole in one picture, their dead and gone mobs piled up (15 expected, 1 found)."""
    r = Rig({1: (0, 3500, 600)}, [spawn(KIND, x, 600, 1) for x in range(125, 3500, 250)])
    ids, t, most = iter(range(1, 1000)), 0.0, 0.0
    for sweep in range(6):                                      # there and back; each mob last seen as the picture leaves it
        right = sweep % 2 == 0
        for x in (range(600, 3000, 100) if right else range(2900, 500, -100)):
            t += 0.6
            r.look(t, (1, x), [(next(ids), KIND, x - 590.0 if right else x + 590.0, 600.0, 1)], (x - 600, 0, x + 600, 700))
            most = max(most, r.w.raw(t)[0].max())
    assert most <= 3.0                                          # the mobs seen on a place a moment ago (3 a place here)
    seen = [m.t for m in r.w.known.values()]
    assert min(seen) > t - 2 * 24 * 0.6 - 1.0                   # none from before the last sweep there and back


def test_a_flying_kind_is_placed_by_x_and_y_and_believed_by_what_was_found():
    """No ground, no spawn-point belief: a place's own mean of the flyers found on arriving."""
    r = Rig(FAR, [spawn(FLYER, 2350, 500, 2)])
    fly = [(5, FLYER, 2350.0, 580.0, 1)]                        # whatever node it is given
    r.look(0.0, (2, 2000), fly, THERE)
    pick = r.choose()
    assert pick is not None and pick.tier == "seen" and r.w.P.ground[pick.place] == r.w.P.ground_of(2)
    assert not r.w.left(0.0).any()                              # a flyer is left nowhere
    for i in range(30):
        r.look(0.1 + i / 10, (1, 500), [], HERE)
    before = r.w.believed(3.0).copy()
    for k in range(6):
        t = 4 + 6 * k
        for i in range(12):
            r.look(t + i / 10, (2, 2350), [(5 + k, FLYER, 2350.0, 580.0, 1)], THERE)
        for i in range(40):
            r.look(t + 1.3 + i / 10, (1, 500), [], HERE)
    now = r.w.believed(39.0)
    near = r.place(2, 2200.0)
    assert now[near] > 0.6 and now[near] > before[near]


# ---- the two tiers ---------------------------------------------------------------------------------------------------
def test_a_believed_place_is_no_candidate_while_a_live_mob_is_in_view():
    r = Rig({**STEPS, 9: (0, 1200, 240)}, [spawn(KIND, 600, 360, 5)] * 3)
    r.w.clock.n += 50
    r.look(0.0, (1, 100), [(1, KIND, 850.0, 540.0, 2)], (-200.0, 460.0, 1400.0, 1200.0))
    r.w.away[:] = r.w.P.ground == r.w.P.ground_of(5)
    pick = r.choose()
    assert pick.tier == "seen" and all(row["tier"] == "seen" for row in r.w.rows)
    r.look(0.1, (1, 100), [(1, KIND, 850.0, 540.0, 2)], (-200.0, 460.0, 1400.0, 1200.0), dying=(1,))
    pick = r.choose()
    assert pick.tier == "believed" and r.w.P.ground[pick.place] == r.w.P.ground_of(5)
    assert {row["tier"] for row in r.w.rows} == {"believed"}


def test_at_likeness_0_the_believed_places_compete():
    r = Rig({**STEPS, 9: (0, 1200, 240)}, [spawn(KIND, 600, 360, 5)] * 3, L=0.0)
    r.w.clock.n += 50
    r.look(0.0, (1, 100), [(1, KIND, 850.0, 540.0, 2)], (-200.0, 460.0, 1400.0, 1200.0))
    r.w.away[:] = r.w.P.ground == r.w.P.ground_of(5)
    r.choose()
    assert any(row["believed"] > 0 for row in r.w.rows) and any(row["seen"] for row in r.w.rows)


def test_the_best_place_is_worth_nothing_and_every_other_less():
    """The price of a second is never above what the best place on offer pays."""
    r = Rig(APART, rho=1e3)
    r.look(0.0, (1, 100), [(1, KIND, 900.0, 540.0, 2), (2, KIND, 950.0, 420.0, 4), (3, OTHER, 200.0, 300.0, 6)])
    r.choose()
    V = [row["V"] for row in r.w.rows]
    assert max(V) == pytest.approx(0.0, abs=1e-6) and sum(v > -1e-6 for v in V) >= 1 and min(V) < 0


def test_the_nearest_mob_in_view_is_gone_to_at_likeness_1_whatever_it_pays():
    r = Rig(APART, rho=8.0)
    near, dear = (1, KIND, 700.0, 540.0, 2), (3, OTHER, 700.0, 300.0, 6)
    r.look(0.0, (1, 300), [near, dear])
    pick = r.choose(left={3: 3})
    assert r.w.P.ground[pick.place] in (r.w.P.ground_of(1), r.w.P.ground_of(2))


def test_more_mobs_draw_and_a_place_we_just_shot_from_pushes_away():
    flat = {1: (0, 3000, 600)}
    r = Rig(flat)
    side = lambda p: p.x > 1500                                                         # noqa: E731
    one, two = (1, KIND, 1000.0, 600.0, 1), [(2, KIND, 2000.0, 600.0, 1), (3, KIND, 2010.0, 600.0, 1)]
    r.look(0.0, (1, 1500), [one, *two])
    assert side(r.choose())
    r = Rig(flat)
    r.look(0.0, (1, 1500), [one, two[0]])
    r.w.cast_t[:] = -1e9
    for x in range(1510, 2600, 100):
        r.w.cast_t[r.place(1, x)] = -1.0                                                # shot from there a second ago
    assert not side(r.choose())


# ---- the choice ------------------------------------------------------------------------------------------------------
def test_the_highest_u_is_chosen_and_only_places_within_the_margin_are_ever_drawn():
    r = Rig({1: (0, 6000, 600)}, jitter=0.25)
    mobs = [(1, KIND, 2300.0, 600.0, 1), (2, KIND, 3700.0, 600.0, 1), (3, KIND, 5200.0, 600.0, 1)]
    r.look(0.0, (1, 3000), mobs)
    seen, worst = Counter(), 0.0
    for _ in range(10_000):
        r.w.goal = None
        r.choose()
        u = {row["place"]: row["u"] for row in r.w.rows}
        k = r.w.P.name(r.w.goal)
        seen[k] += 1
        worst = max(worst, max(u.values()) - u[k] - r.w.margin_u)
    assert worst <= 1e-3 and len(seen) >= 2
    sure = Rig({1: (0, 6000, 600)}, jitter=0.0)
    sure.look(0.0, (1, 3000), mobs)
    k = sure.choose().place
    assert sure.w.P.name(k) == max(sure.w.rows, key=lambda row: row["u"])["place"]


def test_the_place_chosen_is_kept_until_another_beats_it_by_the_margin():
    r = Rig({1: (0, 6000, 600)}, jitter=0.25)
    a, b = (1, KIND, 2300.0, 600.0, 1), (2, KIND, 3700.0, 600.0, 1)
    r.look(0.0, (1, 3000), [a, b])
    first = r.choose()
    for i in range(200):                                        # the same picture, a few px either way: never changed
        r.look(0.1 + i / 30, (1, 3000 + (i % 7) - 3), [a, b])
        assert r.choose().place == first.place
    side = -1 if first.x < 3000 else 1
    r.look(9.0, (1, 3000 - side * 400), [a, b])                 # now the other is 5 s of walking nearer
    assert (r.choose().x - 3000) * side < 0


def test_the_mob_a_place_was_chosen_for_still_counts_there_when_our_own_walk_takes_it_out_of_the_picture():
    """Else two mobs at the picture's two edges send us back and forth: each step toward one hides the other."""
    r = Rig({1: (0, 6000, 600)})
    a, b = (1, KIND, 2300.0, 600.0, 1), (2, KIND, 3800.0, 600.0, 1)
    r.look(0.0, (1, 3000), [a, b], (2280.0, 0.0, 3900.0, 900.0))
    first = r.choose()
    assert first.x < 3000
    r.look(0.5, (1, 3010), [b], (2400.0, 0.0, 4000.0, 900.0))    # only the other one is in the picture
    p = r.choose()
    assert p.place == first.place and p.tier == "seen"
    for i in range(20):                                         # its place in the picture, and it is not there: forgotten
        r.look(0.6 + i / 10, (1, 2900), [b], (1500.0, 0.0, 4000.0, 900.0))
    assert r.choose().x > 3000


def test_a_mob_we_have_hit_is_not_left_while_it_can_be_shot_from_our_ground():
    r = Rig(APART)
    mine, near = (1, KIND, 1150.0, 600.0, 1), (2, KIND, 60.0, 420.0, 4)
    r.look(0.0, (1, 60), [mine, near])
    assert r.choose(hit=(1,)).own and r.w.stay
    free = r.choose()
    assert not r.w.stay and free is not None


def test_a_mob_we_have_hit_never_leaves_us_with_nothing_to_do():
    """Ant Tunnel IV in the arena: the one point of our floor that shoots it was the one we stood at, no shot was on offer there,
    and the rule let us go nowhere else (90 s on one spot). It holds only while a point of our floor is left to walk to."""
    r, held = Rig({1: (0, 200, 600), 2: (300, 800, 600), 4: (0, 200, 420)}), 0
    for x in np.arange(5.0, 200.0, 5.0):
        for mx in np.arange(310.0, 790.0, 10.0):                # across the gap: shot from all, some or one of our points
            r.look(0.0, (1, x), [(1, KIND, mx, 600.0, 2)])
            r.w.goal, r.w.goal_for = None, set()
            p = r.choose(hit=(1,))
            held += r.w.stay
            assert p is not None or not r.w.stay, (x, mx)
    assert held > 50


def test_a_mob_we_have_hit_is_left_once_its_place_here_gave_no_shot():
    r = Rig({1: (0, 200, 600), 4: (0, 200, 420)})
    mob = (1, KIND, 190.0 + r.f.reach, 600.0, 1)
    r.look(0.0, (1, 30), [mob, (2, KIND, 60.0, 420.0, 4)])
    assert r.choose(hit=(1,)).own and r.w.stay
    r.look(1.0, (1, 190), [mob, (2, KIND, 60.0, 420.0, 4)])
    r.w.no_shot(r.s)
    r.choose(hit=(1,))
    assert not r.w.stay


def test_a_mob_our_star_will_kill_is_counted_nowhere():
    r = Rig(APART)
    r.look(0.0, (1, 60), [(1, KIND, 900.0, 540.0, 2)])
    assert r.w.choose(r.s, [], 1.0, 0.1) is None or r.w.rows[0]["tier"] == "believed"


def test_a_go_is_never_shorter_than_what_the_mover_calls_close_enough():
    """12 px (mover.TOL + 2): a point nearer than that is no way to a shot - the walk to it ends where it began."""
    r = Rig({1: (0, 3000, 600)})
    for gap in np.arange(2.0, 40.0, 3.0):
        r.look(0.0, (1, 1000), [(1, KIND, 1000.0 + r.f.reach + gap, 600.0, 1)])
        p = r.choose()
        assert p is None or p.tier != "seen" or abs(p.x - 1000.0) > TOL + 2.0


def test_the_mob_a_place_was_chosen_for_holds_us_there_no_longer_once_we_stand_there():
    """Remembered, not shown, and no shot from here: walked to the same point again and again (stuck, Line 1 in the arena)."""
    r = Rig({1: (0, 3000, 600)})
    r.look(0.0, (1, 1000), [(1, KIND, 1000.0 + r.f.reach + 300.0, 600.0, 1)])
    p = r.choose()
    assert p.tier == "seen" and p.x > 1200.0
    for short in (0.0, 4.0, 9.0, 12.0):
        #                                                         there, as near as the mover leaves us; the mob is not shown
        r.look(1.0, (1, p.x - short), [], (p.x - 700, 0, p.x + 100, 700))
        assert 1 in r.w.known
        q = r.choose()                                          # a point further on, or none: never the one we stand at
        assert q is None or q.tier != "seen" or abs(q.x - (p.x - short)) > TOL + 2.0
        r.w.goal, r.w.goal_for = p.place, {1}


def test_a_place_that_gave_no_shot_when_we_stood_there_is_passed_over():
    r = Rig({1: (0, 3000, 600)})
    mob = (1, KIND, 1500.0, 600.0, 1)
    r.look(0.0, (1, 1000), [mob])
    p = r.choose()
    r.look(1.0, (1, p.x), [mob])
    r.w.no_shot(r.s)                                            # Combat finds none here (the lip, the punch zone)
    q = r.choose()
    assert q is None or q.place != p.place


# ---- the marks -------------------------------------------------------------------------------------------------------
def test_with_marks_only_marked_grounds_are_gone_to():
    r = Rig(APART, [spawn(KIND, 600, y, i) for i, (_, _, y) in APART.items()], area=frozenset({1, 2}))
    w = r.w
    r.look(0.0, (1, 100), [(1, KIND, 1000.0, 300.0, 6), (2, KIND, 1100.0, 540.0, 2)])
    for _ in range(50):
        w.goal = None
        assert w.P.ground[r.choose().place] in (w.P.ground_of(1), w.P.ground_of(2))
    r.look(0.1, (1, 100), [(1, KIND, 1000.0, 300.0, 6)])        # only one far above, on an unmarked floor
    p = r.choose()
    assert p is None or w.P.ground[p.place] in (w.P.ground_of(1), w.P.ground_of(2))
    assert w.home(1) and w.home(2) and not w.home(6)


def test_a_neighbours_mob_draws_us_only_as_far_as_a_marked_place_can_shoot_it():
    r = Rig({1: (0, 1200, 600), 2: (400, 700, 540)}, area=frozenset({1}))
    r.look(0.0, (1, 30), [(1, KIND, 550.0, 540.0, 2)])
    p = r.choose()
    assert p.tier == "seen" and p.own and p.node == 1


def test_off_the_marks_the_way_home_is_offered_at_once():
    r = Rig(APART, area=frozenset({1}))
    r.look(0.0, (3, 600), [])
    p = r.choose()
    assert p is not None and p.node == 1 and p.tier == "back"
    r.look(0.1, (3, 600), [(1, KIND, 900.0, 480.0, 3)])         # a mob on the unmarked floor we fell to changes nothing
    assert r.choose().node == 1


def test_a_marked_node_marks_its_whole_ground():
    r = Rig({1: (0, 500, 600), 2: (500, 1000, 600)}, area=frozenset({1}))
    assert r.w.home(2)


def test_the_marks_are_dry_after_five_rounds_with_no_birth_on_them_said_once():
    r = Rig(APART, [spawn(KIND, 600, 600, 1)], area=frozenset({1}))
    for i in range(400):
        r.look(i / 10, (1, 100))
    assert sum("marks are dry" in x for x in r.w.lines) == 1
    r.look(40.1, (1, 100), [(5, KIND, 600.0, 600.0, 1)], events=[born(5)])
    for i in range(300):
        r.look(40.2 + i / 10, (1, 100))
    assert sum("marks are dry" in x for x in r.w.lines) == 1
    for i in range(100):
        r.look(70.3 + i / 10, (1, 100))
    assert sum("marks are dry" in x for x in r.w.lines) == 2
    roam = Rig(APART, [spawn(KIND, 600, 600, 1)])
    for i in range(500):
        roam.look(i / 10, (1, 100))
    assert not roam.w.lines


# ---- staying ---------------------------------------------------------------------------------------------------------
def test_lingering_loses_in_roam_to_any_place_believed_to_hold_a_mob_and_wins_on_empty_marks():
    pts, low = [spawn(KIND, 400, 360, 5), spawn(KIND, 500, 600, 1)], (-100.0, 450.0, 1300.0, 900.0)
    r = Rig(STEPS, pts)
    for i in range(10):
        r.look(i / 10, (1, 500), [], low)
    p = r.choose()
    assert p.tier == "believed" and p.node == 5
    marks = Rig(STEPS, pts, area=frozenset({1}))
    for i in range(10):
        marks.look(i / 10, (1, 500), [], low)
    assert marks.choose() is None
    gain, secs = marks.w.linger(marks.s)
    assert gain >= 0 and secs == CFG.round_s


def test_a_rope_is_no_place_to_stay():
    """On a rope with nothing to go for: the nearest place."""
    g = Graph({"id": 1, "footholds": {str(i): fh(i, a, y, b, y) for i, (a, b, y) in
                                      {1: (0, 1000, 600), 2: (0, 1000, 300)}.items()},
               "ladderRopes": [{"x": 500, "y1": 300, "y2": 560}]}, edges=False)
    r = Rig({1: (0, 1000, 600), 2: (0, 1000, 300)})
    r.g, r.w = g, Where(STYLE, Config(), r.hz, r.reg, g, None, 1.0)
    s = r.look(0.0, (1, 500), [])
    r.w.away[:] = False
    assert r.choose() is None
    s = r.look(0.1, (-1, 500), [], place="rope")
    r.w.away[:] = False
    s.y, s.floor = 330.0, 1
    p = r.choose()
    assert p is not None and p.node == 2


# ---- any character ---------------------------------------------------------------------------------------------------
CHARACTERS = {"Neuralz": ("Neuralz", ()), "JJ2": ("recorded/JenkinsJob2-2026-12-10", ()),
              "Beeperz": ("recorded/Beeperz-2026-12-10", ("Haste", "Claw Booster")), "final": ("final", ("Haste", "Claw Booster"))}


@pytest.mark.parametrize("who", CHARACTERS)
def test_the_choice_is_the_same_for_every_character_in_a_world_of_its_own_units(who):
    """x in units of the reach, the walk in seconds: the same places are chosen in the same order."""
    from sim_bot import final_profile
    name, active = CHARACTERS[who]
    reg = F.base(Config())
    F.add_profile(reg, final_profile() if name == "final" else profile.load(name), active=active)
    for k, exp in ((KIND, 10), (OTHER, 40)):
        reg.put(f"mob.{k}.exp", exp, "", "test")
        reg.put(f"mob.{k}.body_box", [0, -30, 0, 0], "", "test")
    f = OurFacts.of(reg)
    R = f.reach
    reg.put("us.walk_speed", R / 2.0, "px/s", "test")            # a reach is two seconds of walking in every world
    b = f.band
    reg.put("us.throw_band", [0.26 * R, R, b[2], b[3], b[4]], "px", "test")
    f = dataclasses.replace(OurFacts.of(reg), lip=None)
    out = []
    for x, mobs in ((5.0, ((3.2, KIND), (7.6, KIND))), (5.0, ((3.0, KIND), (7.4, KIND), (7.5, KIND))), (2.0, ((9.0, KIND), (5.5, OTHER))),
                    (9.0, ((1.0, OTHER), (6.6, KIND)))):
        g = world({1: (0, round(12 * R), 600)})
        cfg = Config()
        cfg.utility = dataclasses.replace(cfg.utility, place_edge_px=0.1 * R)
        w = Where(STYLE, cfg, Humanizer(0.0, 1), reg, g, None, 1.0)
        n = len(mobs)
        s = Situation(t=0.0, period=1 / 30, seen=True, x=x * R, y=600.0, place="stand", node=1, floor=1, f=f, rho=5.0, price=5.0,
                      mob_id=np.arange(1, n + 1), mob_kind=np.array([k for _, k in mobs]), mob_x=np.array([m * R for m, _ in mobs]),
                      mob_y=np.full(n, 600.0), mob_node=np.ones(n, np.int64), mob_seen=np.ones(n, bool),
                      mob_live=np.ones(n, bool), mob_hp=np.full(n, np.nan), mob_body=np.tile((0.0, -30.0, 0.0), (n, 1)),
                      mob_ok=np.ones(n, bool), x_cast=x * R, floor_y=600.0, ground=g, view=((-1e5, -1e5, 1e5, 1e5), ()))
        w.observe(s)
        p = w.choose(s, [Counted(i, 1, False) for i in range(n)], 1.0, 0.1)
        out.append((w.P.name(p.place), round(p.x / R, 1), [(row["place"], round(row["u"], 1)) for row in w.rows]))
    want = [("1.4", "1.3"), ("1.7", "1.8"), ("1.5", "1.4"), ("1.8", "1.9")]
    _SAME.setdefault("out", out)
    assert out == _SAME["out"], who
    assert len(want) == len(out)


_SAME: dict = {}


def test_the_style_file_holds_the_habit_and_names_what_it_lacks():
    st = STYLE.where
    assert set(st["habit_s"]) == {"seen", "number", "onward", "fresh"} and st["habit_s"]["seen"] > 0 > st["habit_s"]["fresh"]
    raw = {**STYLE.raw, "where": {k: v for k, v in STYLE.raw["where"].items() if k != "habit_s"}}
    with pytest.raises(styles.StyleError, match="habit_s"):
        styles.parse(raw)
    assert styles.parse({k: v for k, v in STYLE.raw.items() if k != "where"}).where is None


def test_the_log_holds_what_the_choice_was_made_of():
    r = Rig(APART)
    r.look(0.0, (1, 60), [(1, KIND, 900.0, 540.0, 2), (2, KIND, 900.0, 420.0, 4)])
    r.choose()
    for row in r.w.rows:
        assert set(row) >= {"place", "tier", "seen", "believed", "gain", "way", "clear", "V", "habit", "u"}
    d = r.w.terms()
    assert set(d) >= {"found", "rate", "clock", "goal", "stay", "margin"} and SimpleNamespace(**d)


# ---- which point of the place (PLAN-movement MV-3: the walk changed its side within a second of 36 % of the last kills) ---------------------
def test_the_point_gone_to_stays_on_its_side_while_another_is_not_nearer_by_the_margin():
    """One place, a mob beyond the reach on either side of it: each step toward the one makes the other's point the nearer by a hair."""
    r = Rig({1: (0, 1250, 600)}, who="Neuralz")
    mobs = [(1, KIND, 625.0 - 325.0, 600.0, 1), (2, KIND, 625.0 + 325.0, 600.0, 1)]
    r.look(1.0, (1, 625.0), mobs)
    p = r.choose()
    assert p.name == "1.3"                                      # (x 500-750: its left end shoots the one, its right end the other)
    side = 1 if p.x > 625 else -1
    for k in range(1, 5):                                       # carried back a little by a hit, a slide: the other side's is now nearer
        x = 625.0 - side * 3.0 * k
        r.look(1.0 + k / 30, (1, x), mobs)
        q = r.choose()
        assert (1 if q.x > x else -1) == side, k
    r.look(2.0, (1, 625.0 - side * 55.0), mobs)                 # nearer by more than the margin: gone to
    q = r.choose()
    assert q.name != "1.3" or (q.x > 625.0 - side * 55.0) != (side > 0)


def test_the_choice_says_how_far_on_toward_its_mob_the_way_may_end_as_well():
    r = Rig({1: (0, 1250, 600), 2: (0, 1250, 420)})
    r.look(1.0, (2, 625.0), [(1, KIND, 1000.0, 420.0, 2)])
    p = r.choose()
    f = r.w.f
    assert p.node == 2 and p.x < p.upto <= 1000.0 - max(f.band[0], f.punch_px or 0.0)
    r = Rig({1: (0, 1250, 600)})
    r.look(1.0, (1, 100.0))
    assert (r.choose() or type("P", (), {"upto": None})).upto is None


def test_a_mob_out_of_the_picture_does_not_send_us_to_and_fro_on_its_place():
    """A step with two points, both of which the band reaches it from; at neither is there a shot (a lip), and it is out of the picture (the simulator, Line 1:
    52 s from one to the other): arrived once, the place is no longer gone to for it."""
    r = Rig({1: (0, 1200, 600), 2: (500, 590, 480)})
    mob = (1, KIND, 760.0, 480.0, 1)
    wide, cut = None, (0.0, 0.0, 700.0, 900.0)
    r.look(1.0, (1, 100.0), [mob], view=wide)
    r.w.goal, r.w.goal_for = r.place(2, 545.0), {1}
    r.w.goal_x = float(r.w.P.px[r.w.P.point_place == r.w.goal][0])
    px = r.w.P.px[r.w.P.point_place == r.w.goal]
    assert len(px) >= 2 and px.max() - px.min() > TOL + 2.0
    r.look(1.1, (2, float(px.min())), [], view=cut)
    p = r.choose()
    assert p is not None and p.node == 2                        # (it holds us: the other point is still to be tried)
    r.w.no_shot(r.s)
    r.look(1.2, (2, float(px.max())), [], view=cut)
    p = r.choose()
    assert p is None or p.node != 2 or p.tier != "seen"


# ---- the ground just left (THE GROUND JUST LEFT in where.py; the clearing loop, round 1) ------------------------------------------------------
# we stand on the low floor 1; 2, 3 and 4 stand over it, each up a rope of its own, none shot from anywhere else
TWO_UP = {1: (-1400, 1200, 600), 2: (0, 400, 380), 3: (800, 1200, 380), 4: (-1200, -900, 380)}
UP_ROPES = [(200, 380, 580), (1000, 380, 580), (-1000, 380, 580)]
LEFT_VIEW = (-1400.0, 200.0, 790.0, 900.0)                          # floor 3 is out of the picture
ON_2 = (1, KIND, 200.0, 380.0, 2)


def left_rig(rule=True, style=None, spawns=4, **kw):
    r = Rig(TWO_UP, [spawn(KIND, 830 + 110 * k, 380, 3) for k in range(spawns)], ropes=UP_ROPES, rule=rule,
            style=style or dataclasses.replace(STYLE, where={**STYLE.where, "left": {"habit_s": -0.85, "rounds": 5}}), **kw)
    for i in range(12):                                             # we stood on floor 2 ...
        r.look(i / 10, (2, 200), [], LEFT_VIEW)
    r.w.clock.n += 50                                               # ... and floor 3 has had the time to fill
    return r


def down(r, t, mobs=(ON_2,), x=760.0, **kw):
    r.look(t, (1, x), list(mobs), LEFT_VIEW, **kw)
    return r.choose()


def test_a_mob_seen_only_on_the_ground_just_left_does_not_hide_the_places_out_of_view():
    r = left_rig()
    p = down(r, 2.0)
    assert p.node == 3 and p.tier == "believed" and not p.own
    rows = {row["place"]: row for row in r.w.rows}
    two, three = rows[r.w.P.name(r.place(2, 200))], rows[p.name]
    assert two["tier"] == "seen" and two["seen"] == 1 and two["believed"] == 0 and three["tier"] == "believed"
    assert two["left"] == pytest.approx(-0.85) and three["left"] == 0
    assert r.w.terms()["opened"] == {"by": "just left", "seen on": ["2"], "left": ["2"]}
    assert any("just left" in line for line in r.w.lines)


def test_the_term_is_worth_its_seconds_to_the_choice():
    habit = []
    for v in (-0.85, 0.0):
        r = left_rig(style=dataclasses.replace(STYLE, where={**STYLE.where, "left": {"habit_s": v, "rounds": 5}}))
        down(r, 2.0)
        habit.append({row["place"]: row["habit"] for row in r.w.rows})
    two, three = r.w.P.name(r.place(2, 200)), r.w.P.name(r.place(3, 1000))
    assert habit[0][two] - habit[1][two] == pytest.approx(-0.85, abs=2e-3) and habit[0][three] == habit[1][three]


def test_the_ground_just_left_is_gone_back_to_when_nothing_better_is_believed():
    r = left_rig(spawns=0)
    p = down(r, 2.0)
    assert p.node == 2 and p.tier == "seen"


def seen_tier_only(r, node=2):
    assert r.w.terms()["opened"] is None if r.w.just_left else "opened" not in r.w.terms()
    return {row["tier"] for row in r.w.rows} == {"seen"} and r.w.P.ground[r.w.goal] == r.w.P.ground_of(node)


def test_a_ground_left_long_ago_a_mob_on_our_own_or_on_another_floor_leave_the_two_tiers():
    r = left_rig()
    r.look(1.2 + 5 * CFG.respawn_s, (1, 760.0), [ON_2], LEFT_VIEW)      # (last stood on at 1.1)
    r.choose()
    assert seen_tier_only(r)
    r = left_rig()
    down(r, 2.0, (ON_2, (2, KIND, 60.0, 600.0, 1)))                     # on our own ground too
    assert {row["tier"] for row in r.w.rows} == {"seen"} and r.w.terms()["opened"] is None
    r = left_rig()
    down(r, 2.0, (ON_2, (2, KIND, -1050.0, 380.0, 4)))                   # on a floor we never stood on too
    assert {row["tier"] for row in r.w.rows} == {"seen"} and r.w.terms()["opened"] is None


def test_a_mob_we_have_hit_on_the_ground_just_left_is_chosen_as_ever():
    r = left_rig()
    r.look(2.0, (1, 760.0), [ON_2], LEFT_VIEW)
    r.choose(hit=(1,))
    assert seen_tier_only(r)


@pytest.mark.parametrize("kw", [{"rule": False}, {"style": STYLE_WITHOUT}])
def test_without_the_switch_or_with_an_older_style_file_a_seen_mob_hides_them_as_ever(kw):
    r = left_rig(**kw)
    down(r, 2.0)
    assert seen_tier_only(r) and all("left" not in row for row in r.w.rows)


def test_the_goal_stays_when_the_time_runs_out_on_the_way():
    """Floor 2 stops counting as just left while we are on the way to 3, its mob in the picture or not: we do not turn round."""
    end = 1.1 + 5 * CFG.respawn_s
    r = left_rig(jitter=0.25)
    p = down(r, end - 1.0)
    assert p.node == 3
    for i in range(1, 60):
        t = end - 1.0 + i / 10
        mobs = [ON_2] if i % 7 else []
        if i < 40:
            r.look(t, (1, 760.0 + 6 * i), mobs, LEFT_VIEW)
        else:                                                           # ... and up its rope
            r.look(t, (-2, 1000.0), mobs, LEFT_VIEW, place="rope", y=580.0 - 5 * (i - 40))
        q = r.choose()
        assert q is not None and q.node == 3, (i, q)
    # there: what held the list open is over - with nothing on 3, floor 2's mob is a mob in view like any other
    r.look(end + 6.0, (3, 1000.0), [ON_2], LEFT_VIEW)
    assert r.choose().node == 2 and r.w.terms()["opened"] is None


def test_another_place_chosen_on_the_way_ends_what_held_the_list_open():
    r = left_rig()
    assert down(r, 2.0).node == 3 and r.w.held
    p = down(r, 3.0, ((2, KIND, -1050.0, 380.0, 4),))                   # a mob in view on a floor we never stood on: gone to, as ever
    assert p.node == 4
    r.look(1.2 + 5 * CFG.respawn_s, (1, 760.0), [ON_2], LEFT_VIEW)
    r.choose()
    assert seen_tier_only(r)


def test_a_rope_opens_nothing():
    r = left_rig()
    r.look(2.0, (1, 1000.0), [], LEFT_VIEW)
    r.look(2.1, (-2, 1000.0), [ON_2], LEFT_VIEW, place="rope", y=500.0)
    r.choose()
    assert seen_tier_only(r)


def test_a_ground_we_are_about_to_land_on_is_ours():
    r = left_rig()
    r.look(2.0, (1, 760.0), [], LEFT_VIEW)
    r.look(2.1, (2, 380.0), [(1, KIND, 60.0, 380.0, 2)], LEFT_VIEW, place="air", y=340.0)
    assert r.choose().own and seen_tier_only(r)


def test_a_place_kept_for_a_mob_out_of_the_picture_counts_by_where_we_stood_since():
    """Chosen while floor 2 was ours; then thrown off it. The mob remembered there opens the list like one in view; one we have hit does not."""
    for hit in ((), (1,)):
        r = left_rig()
        mob = (1, KIND, 380.0, 380.0, 2)
        for i in range(3):
            r.look(1.2 + i / 10, (2, 60.0), [mob], LEFT_VIEW)
            p = r.choose(hit=hit)
        assert p.own and p.node == 2 and r.w.goal_for == {1}
        cut = (450.0, 200.0, 780.0, 900.0)
        r.look(1.6, (1, 760.0), [], cut)
        p = r.choose()
        assert (r.w.terms()["opened"] is None) == bool(hit) and p.node == (2 if hit else 3)


def test_the_ground_we_land_on_is_not_just_left_while_the_tracker_names_the_floor_under_it():
    """As we land the tracker still says "air" and tells the next floor down (the Swamp, seed 2 at 100.63 s): the mobs in view on our own floor opened the list."""
    r = left_rig()
    r.look(1.2, (1, 380.0), [ON_2], LEFT_VIEW, place="air", y=379.0)        # our feet at floor 2's height, last stood on 0.1 s ago
    r.choose()
    assert seen_tier_only(r)


def test_thrown_off_a_floor_it_is_just_left_once_we_have_stood_on_another():
    r = left_rig()
    for i, y in enumerate((400.0, 450.0, 520.0, 590.0)):
        r.look(1.2 + i / 10, (1, 760.0), [ON_2], LEFT_VIEW, place="air", y=y)
        r.choose()
        assert seen_tier_only(r), y
    r.look(1.6, (1, 760.0), [ON_2], LEFT_VIEW)
    assert r.choose().node == 3 and r.w.terms()["opened"] == {"by": "just left", "seen on": ["2"], "left": ["2"]}
    r.look(1.7, (1, 760.0), [ON_2], LEFT_VIEW, place="air", y=580.0)        # ... and stays so in a jump off that other one
    assert r.choose().node == 3 and r.w.terms()["opened"] is not None


@pytest.mark.parametrize("how", ["stood there, not asked", "a leap off a rope for another", "its way given up"])
def test_what_held_the_list_open_is_over_with_the_way_it_was_held_for(how):
    end = 1.1 + 5 * CFG.respawn_s
    r = left_rig()
    three = down(r, 2.0)
    assert three.node == 3 and r.w.held
    if how.startswith("stood"):
        r.look(5.0, (3, 1000.0), [], LEFT_VIEW)
    elif how.startswith("a leap"):
        r.w.turned(dataclasses.replace(three, place=r.place(4, -1000.0), node=4, x=-1000.0))
    else:
        r.w.give_up(three.place, end - 7.0)                                 # (its bar is over before the look below)
    r.look(end + 0.5, (1, 760.0), [ON_2], LEFT_VIEW)
    r.choose()
    assert seen_tier_only(r)


def test_on_the_marks_a_believed_place_of_an_opened_list_is_weighed_against_staying():
    def rig(there, here):
        r = Rig(TWO_UP, [spawn(KIND, 850 + 80 * k, 380, 3) for k in range(there)] + [spawn(KIND, 720 + 10 * k, 600, 1) for k in range(here)], ropes=UP_ROPES,
                rule=True, area=frozenset({1, 2, 3}), style=dataclasses.replace(STYLE, where={**STYLE.where, "left": {"habit_s": -0.85, "rounds": 5}}))
        for i in range(12):
            r.look(i / 10, (2, 200), [], LEFT_VIEW)
        for i in range(10):
            r.look(1.2 + i / 10, (1, 740.0), [], LEFT_VIEW)
        r.w.clock.n += 50
        r.w.rounds.append([60, 60])                                         # births come fast here
        r.look(2.3, (1, 740.0), [ON_2], LEFT_VIEW)
        return r, r.choose()
    r, p = rig(4, 0)
    assert p.node == 3 and p.tier == "believed"                             # nothing to stay for
    r, p = rig(4, 12)
    assert p is None and r.w.goal is None and r.w.terms()["opened"] is not None and r.w.rows
    r, p = rig(0, 12)
    assert p.node == 2 and p.tier == "seen"                                 # a mob in view is gone to before any staying, as ever


# ---- one list, and the thin floor (the clearing loop, round 3 and idea 14) -------------------------------------------------------------------
ON_4 = (4, KIND, -1050.0, 380.0, 4)                                 # floor 4: we never stood on it, so round 1's rule says nothing
MORE_ON_4 = (5, KIND, -1000.0, 380.0, 4)


def opened(r):
    return (r.w.terms().get("opened") or {}).get("by")


@pytest.mark.parametrize("rule", [False, True])
def test_one_list_a_place_out_of_view_competes_with_every_mob_in_view_and_round_1s_rule_is_out(rule):
    r = left_rig(rule=rule, one=True)
    p = down(r, 2.0, (ON_4, MORE_ON_4))                             # two mobs on a floor not just left
    assert p.node == 3 and p.tier == "believed" and not p.own
    assert r.w.terms()["opened"] == {"by": "one list", "seen on": ["4"], "left": []}
    assert any("one list" in line and r.w.P.name(p.place) in line for line in r.w.lines)
    p = down(r, 2.1, (ON_2,))                                       # one only on the ground just left: no term, nothing held
    assert p.node == 3 and all(row["left"] == 0 for row in r.w.rows) and not r.w.held and opened(r) == "one list"
    r = left_rig(rule=rule, one=True, spawns=0)
    assert down(r, 2.0, (ON_4,)).node == 4                          # nothing better believed: the mob in view, as ever


def test_one_list_with_no_mob_in_view_and_at_likeness_0_is_as_ever():
    for kw, mobs in (({}, ()), ({"L": 0.0}, (ON_4,))):
        a, b = left_rig(rule=False, **kw), left_rig(rule=False, one=True, **kw)
        p, q = down(a, 2.0, mobs), down(b, 2.0, mobs)
        assert p == q and a.w.rows == b.w.rows and b.w.terms()["opened"] is None


def test_one_list_a_seen_place_counts_its_seen_mobs_alone():
    r = left_rig(one=True)
    half = (-1400.0, 200.0, 950.0, 900.0)                           # most of floor 3's first place in the picture: it still counts as out of view
    for i in range(8):
        r.look(1.2 + i / 10, (1, 700.0), [(3, KIND, 900.0, 380.0, 3)], half)
    p = r.choose()
    assert r.w.away[p.place]
    row = next(q for q in r.w.rows if q["place"] == p.name)
    assert p.node == 3 and p.tier == "seen" and row["seen"] == 1 and row["believed"] == 0 and row["gain"] == 10


def test_one_list_a_mob_in_view_that_is_not_counted_is_not_believed_either():
    """Our star in the air will kill it: it stands on a floor half out of the picture, and we do not set out for it."""
    r = left_rig(one=True, spawns=0)
    half = (-1400.0, 200.0, 950.0, 900.0)
    for i in range(8):
        r.look(1.2 + i / 10, (1, 700.0), [(3, KIND, 900.0, 380.0, 3), ON_4], half)
    p = r.choose(doomed=(3,))
    assert p.node == 4 and all(not q["place"].startswith("3.") for q in r.w.rows)
    r.look(2.1, (1, 700.0), [ON_4], LEFT_VIEW)                      # out of the picture, alive as far as we know: believed there
    r.choose()
    assert any(q["place"].startswith("3.") and q["believed"] > 0 for q in r.w.rows)


def test_one_list_a_mob_we_have_hit_on_our_ground_holds_us():
    r = left_rig(one=True)
    r.look(2.0, (1, 760.0), [(9, KIND, 60.0, 600.0, 1), ON_4], LEFT_VIEW)
    assert r.choose(hit=(9,)).own and r.w.stay and {row["place"].split(".")[0] for row in r.w.rows} == {"1"}


def test_one_list_held_by_a_mob_we_have_hit_nothing_believed_on_our_own_ground_competes_either():
    """Our ground is wide: its right end is out of the picture and full, the mob we have hit is on its left."""
    r = Rig(TWO_UP, [spawn(KIND, 900 + 30 * k, 600, 1) for k in range(9)], ropes=UP_ROPES, one=True)
    r.look(0.0, (1, 700.0), [], LEFT_VIEW)
    r.w.clock.n += 50
    for hit in ((9,), ()):
        r.look(0.1, (1, 700.0), [(9, KIND, -400.0, 600.0, 1)], LEFT_VIEW)
        p = r.choose(hit=hit)
        assert p.tier == ("seen" if hit else "believed") and (p.x < 0) == bool(hit), (hit, p)


def test_one_list_a_place_given_up_and_one_off_the_marks_are_no_candidates():
    r = left_rig(one=True)
    three = down(r, 2.0, (ON_4,))
    assert three.node == 3
    for k in r.w.P.of_ground(int(r.w.P.ground[three.place])):
        r.w.give_up(k, 2.0)
    assert down(r, 2.1, (ON_4,)).node == 4
    r = left_rig(one=True, area=frozenset({1, 2, 4}))
    assert down(r, 2.0, (ON_4,)).node == 4 and all(not q["place"].startswith("3.") for q in r.w.rows)


@pytest.mark.parametrize("kw", [{"one": True}, {"thin": True}])
def test_on_the_way_to_a_believed_place_a_mob_at_the_pictures_edge_does_not_turn_us_round(kw):
    r = left_rig(jitter=0.25, **kw)
    assert down(r, 2.0, (ON_4,)).node == 3
    for i in range(1, 60):
        t, mobs = 2.0 + i / 10, [ON_4] if i % 7 else []
        if i > 20 and i % 3:
            mobs = mobs + [MORE_ON_4]                               # (two there now: the thin floor's rule would not have opened the list)
        if i < 40:
            r.look(t, (1, 760.0 + 6 * i), mobs, LEFT_VIEW)
        else:
            r.look(t, (-2, 1000.0), mobs, LEFT_VIEW, place="rope", y=580.0 - 5 * (i - 40))
        q = r.choose()
        assert q is not None and q.node == 3, (i, q)


@pytest.mark.parametrize("kw", [{"one": True}, {"thin": True}])
def test_as_we_land_on_our_own_floor_nothing_out_of_view_competes(kw):
    """The tracker names the floor under the one we land on: from there the ways to the places out of view are another floor's."""
    r = left_rig(**kw)
    p = [r.look(1.2, (1, 200.0), [ON_4], LEFT_VIEW, place="air", y=y) and r.choose() for y in (340.0, 379.0, 392.0)]       # over floor 2, at it, and one look late
    assert all(q.node == 4 for q in p) and opened(r) is None
    r.look(1.3, (1, 200.0), [ON_4], LEFT_VIEW, place="air", y=470.0)                    # fallen past it
    assert (r.choose().node, opened(r)) == ((3, "one list") if "one" in kw else (3, "thin floor"))
    r.look(1.4, (1, 760.0), [ON_4], LEFT_VIEW, place="air", y=390.0)                    # beside it
    assert r.choose().node == 3
    r.look(1.5, (1, 200.0), [], LEFT_VIEW)
    r.look(1.6, (2, 200.0), [ON_4], LEFT_VIEW, place="air", y=370.0)                    # up from floor 1 and over floor 2: that one is under us indeed
    assert r.choose().node == 3


@pytest.mark.parametrize("kw", [{"one": True}, {"thin": True}])
def test_the_answer_as_we_land_does_not_take_the_place_of_the_one_we_go_to(kw):
    """A shot in passing, in the air, on the way to 3: the look as we land names 4 (the list is shut), and 3 is still where we go."""
    r = left_rig(jitter=0.25, **kw)
    r.look(1.2, (2, 200.0), [ON_4], LEFT_VIEW)
    assert r.choose().node == 3
    kept = r.w.goal, r.w.goal_x, r.w.margin_s, r.w.thin_held
    r.look(1.3, (1, 200.0), [ON_4], LEFT_VIEW, place="air", y=381.0)
    assert r.choose().node == 4 and (r.w.goal, r.w.goal_x, r.w.margin_s, r.w.thin_held) == kept
    r.look(1.4, (2, 200.0), [ON_4, MORE_ON_4], LEFT_VIEW)
    assert r.choose().node == 3


@pytest.mark.parametrize("kw", [{"one": True}, {"thin": True}])
def test_on_the_marks_staying_is_weighed_against_a_believed_place_of_a_mixed_list(kw):
    def ask(there, here):
        r = Rig(TWO_UP, [spawn(KIND, 850 + 80 * k, 380, 3) for k in range(there)] + [spawn(KIND, 720 + 10 * k, 600, 1) for k in range(here)], ropes=UP_ROPES, area=frozenset({1, 3, 4}), **kw)
        for i in range(12):
            r.look(i / 10, (1, 740.0), [], LEFT_VIEW)
        r.w.clock.n += 50
        r.w.rounds.append([60, 60])                                 # births come fast here
        r.look(2.3, (1, 740.0), [ON_4], LEFT_VIEW)
        return r, r.choose()
    assert ask(4, 0)[1].node == 3
    r, p = ask(4, 12)
    assert p is None and r.w.goal is None and opened(r) and r.w.rows
    assert ask(0, 12)[1].node == 4                                  # a mob in view is gone to before any staying, as ever


def test_the_thin_floor_one_known_mob_on_another_floor_opens_the_list_and_two_do_not():
    r = left_rig(rule=False, thin=True)
    p = down(r, 2.0, (ON_4,))
    assert p.node == 3 and p.tier == "believed" and r.w.terms()["opened"] == {"by": "thin floor", "seen on": ["4"], "left": []}
    assert any("one known mob" in line for line in r.w.lines)
    r = left_rig(rule=False, thin=True)
    assert down(r, 2.0, (ON_4, MORE_ON_4)).node == 4 and opened(r) is None
    r = left_rig(rule=False, thin=True)
    assert down(r, 2.0, (ON_4, (2, KIND, 60.0, 600.0, 1))).own and opened(r) is None        # one on our own ground too: gone to as ever
    r = left_rig(rule=False, thin=True, spawns=0)
    assert down(r, 2.0, (ON_4,)).node == 4 and opened(r) == "thin floor"                    # nothing better believed


def test_the_thin_floor_counts_what_is_remembered_there_too_until_its_place_was_looked_at():
    cut = (-1020.0, 200.0, 790.0, 900.0)                            # floor 4's left part is out of the picture
    r = left_rig(thin=True)
    r.look(1.2, (1, 760.0), [ON_4, MORE_ON_4], LEFT_VIEW)
    r.look(1.3, (1, 760.0), [MORE_ON_4], cut)                       # the other one is behind the edge
    assert r.choose().node == 4 and opened(r) is None
    for i in range(60):                                             # ... and is not there when we look: only one is known
        r.look(1.4 + i / 10, (1, 760.0), [MORE_ON_4], LEFT_VIEW)
    assert r.choose().node == 3 and opened(r) == "thin floor"


def test_the_thin_floors_count_forgets_with_the_belief_a_mob_remembered_on_a_place_that_is_in_view():
    """Most of floor 4 in the picture, never all of it: its mob behind the edge is not taken off the memory, but the belief holds nothing for a place in view - nor does the count."""
    cut = (-1080.0, 200.0, 790.0, 900.0)
    r = left_rig(thin=True)
    r.look(1.2, (1, 760.0), [(4, KIND, -1190.0, 380.0, 4), MORE_ON_4], LEFT_VIEW)
    for i in range(50):
        r.look(1.3 + i / 10, (1, 760.0), [MORE_ON_4], cut)
        if i == 10:
            assert r.choose().node == 4 and opened(r) is None                       # (trusted for three seconds)
    assert 4 in r.w.known and not r.w.away[r.w.known[4].place]
    assert r.choose().node == 3 and opened(r) == "thin floor"


def test_the_thin_floors_count_leaves_out_a_mob_our_star_will_kill():
    r = left_rig(thin=True)
    r.look(2.0, (1, 760.0), [ON_4, MORE_ON_4], LEFT_VIEW)
    assert r.choose(doomed=(5,)).node == 3 and opened(r) == "thin floor"


def test_the_thin_floor_opens_nothing_on_a_rope_nor_for_a_mob_we_have_hit():
    r = left_rig(thin=True)
    r.look(2.0, (1, 1000.0), [], LEFT_VIEW)
    r.look(2.1, (-2, 1000.0), [ON_4], LEFT_VIEW, place="rope", y=500.0)
    assert r.choose().node == 4 and opened(r) is None
    r = left_rig(thin=True)
    r.look(2.0, (1, 760.0), [ON_4], LEFT_VIEW)
    assert r.choose(hit=(4,)).node == 4 and opened(r) is None


@pytest.mark.parametrize("rule", [False, True])
def test_round_1s_rule_is_in_the_thin_floors(rule):
    r = left_rig(rule=rule, thin=True)
    p = down(r, 2.0, (ON_2, (6, KIND, 260.0, 380.0, 2)))            # two known on the ground just left: not thin
    assert p.node == 3 and r.w.terms()["opened"] == {"by": "just left", "seen on": ["2"], "left": ["2"]}
    assert next(q for q in r.w.rows if q["place"].startswith("2."))["left"] == pytest.approx(-0.85)
    r = left_rig(rule=rule, thin=True, style=STYLE_WITHOUT)         # a style file from before its term: the thin floor alone
    assert down(r, 2.0, (ON_2, (6, KIND, 260.0, 380.0, 2))).node == 2 and opened(r) is None
    r = left_rig(rule=rule, thin=True, style=STYLE_WITHOUT)
    assert down(r, 2.0, (ON_4,)).node == 3 and opened(r) == "thin floor"


@pytest.mark.parametrize("how", ["stood there, not asked", "a leap off a rope for another", "its way given up", "another place"])
def test_what_the_thin_floor_held_open_is_over_with_its_way(how):
    r = left_rig(thin=True)
    three = down(r, 2.0, (ON_4,))
    assert three.node == 3 and r.w.thin_held
    if how.startswith("stood"):
        r.look(5.0, (3, 1000.0), [], LEFT_VIEW)
    elif how.startswith("a leap"):
        r.w.turned(dataclasses.replace(three, place=r.place(4, -1000.0), node=4, x=-1000.0))
    elif how.startswith("its"):
        r.w.give_up(three.place, 2.5)
    else:
        assert down(r, 2.5, [(20 + k, KIND, 560.0 + 10 * k, 600.0, 1) for k in range(9)], x=100.0).own
    assert not r.w.thin_held
    if how == "another place":
        return
    r.look(12.0, (1, 760.0), [ON_4, MORE_ON_4], LEFT_VIEW)
    assert r.choose().node == 4 and opened(r) is None


def test_an_older_style_file_reads_as_no_rule_and_a_broken_one_is_named():
    raw = {**STYLE.raw, "where": {k: v for k, v in STYLE.raw["where"].items() if k != "left"}}
    assert styles.parse(raw).where["left"] is None
    raw["where"]["left"] = {"habit_s": -1.0}
    with pytest.raises(styles.StyleError, match="rounds"):
        styles.parse(raw)
