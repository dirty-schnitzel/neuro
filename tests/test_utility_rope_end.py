"""How a wait under a rope's top ends (PLAN-movement step MV-4c; brain/utility/mover.py, UNDER A ROPE'S TOP): a leap off only for EXP in view that outweighs the
place above, else on up through the body, never a new wait after a leap that led to no cast. The wait itself: tests/test_utility_mover.py."""
import json
import re
from pathlib import Path

import numpy as np
import pytest

from neuro.brain.utility.where import Counted, Pick
from neuro.nav.body import ROPE, STAND
from neuro.track.graph import Graph
from test_body import fh
from test_links import the_map
from test_utility_mover import climb, still
from test_utility_where import OTHER, STYLE, Rig

ROOT = Path(__file__).resolve().parents[1]
BODY = lambda t: [(500.0, 0.0)]                 # it stands over the exit and never leaves  # noqa: E731
GROUND = Pick(0, 1, 420.0, "seen", False, 1.0, 39.0, 5.0, "1.1")


def ends(w):
    """How the waits ended, in order: (s, what)."""
    return [(float(m[1]), m[2]) for x in w.ways.waits if (m := re.match(r"waited ([\d.]+) s under the top of rope -\d+: (.*)", x))]


def up_it(off_for=None, may_pass=None, **kw):
    """`climb` with the two answers Combat gives the mover."""
    return climb(BODY, set_up=lambda m: (setattr(m, "off_for", off_for), setattr(m, "may_pass", may_pass)), **kw)


# ---- the mover: the endings ----------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("seed", range(3))
def test_with_nothing_worth_a_leap_it_goes_on_up_through_the_body(seed):
    w, up = up_it(seed=seed)
    assert w.m.status == "done" and w.b.mode == STAND and w.b.node == 3 and [k["kind"] for k in w.moves] == ["grab", "top"], w.moves
    (secs, what), = ends(w)
    assert what.startswith("goes through") and len(still(up)) == 1 and still(up)[0][0] == pytest.approx(secs, abs=0.2)


def test_the_longest_wait_is_the_same_as_before():
    new, old = (ends(up_it(seed=1, rope_through=on)[0])[0][0] for on in (True, False))
    assert new == pytest.approx(old, abs=0.05)


def test_the_switch_off_it_leaps_as_before():
    w, up = up_it(seed=1, secs=20.0, rope_through=False)
    assert min(u for _, u in up) > 53.0 and {x for _, x in ends(w)} == {"leaped off"}


def test_going_through_is_not_taken_back():
    seen = []

    def look(q):
        h = q.ways.hang
        if q.m is not None and h is not None and h["through"] and q.b.mode == ROPE:
            seen.append((q.m.waiting, q.m.leavable(q.now, "rope")))
    w, _ = climb(BODY, meddle=look)
    assert len(seen) > 5 and set(seen) == {(False, False)} and w.m.status == "done"


def test_a_leap_goes_for_the_exp_and_to_its_place():
    asked = []

    def off_for(s, leaps, rope, y):
        asked.append((s, leaps, rope, y))
        n = next(i for i, q in enumerate(leaps) if q[0] == 1)
        return n, GROUND
    w, up = up_it(off_for)
    _, leaps, rope, y = asked[0]
    assert rope == -1 and 360 < y < 460 and {q[0] for q in leaps} <= {1, 6} and all(200 < x < 800 and 0.2 < t < 3.0 for _, x, t in leaps)
    assert w.m.status == "done" and [k["kind"] for k in w.moves] == ["grab", "leap"]
    assert w.b.node == 1 and abs(w.b.x - 420.0) < 15 and w.m.turned == GROUND
    assert ends(w)[0][1] == "leaped off for 39 EXP"


def test_a_leap_lands_by_todays_conditions():
    leaps = []
    up_it(lambda s, q, rope, y: leaps.append(q), allowed=lambda node: node != 1)       # the marks
    assert {q[0] for v in leaps for q in v} <= {6}
    leaps.clear()
    up_it(lambda s, q, rope, y: leaps.append(q), allowed=lambda node: node == 3)
    assert not leaps                                                    # none left: not asked, on up


def test_a_hit_that_would_bring_us_under_the_critical_line_is_not_taken():
    low = [True]
    w, up = up_it(None, lambda s, top: not low[0], secs=12.0)
    assert w.b.mode == ROPE and w.m.waiting and not w.motor.held() and min(u for _, u in up) > 53.0
    assert not ends(w)
    low[0] = False                                                      # a potion drunk
    w.run(6.0)
    assert w.m.status == "done" and w.b.node == 3


def again(w, secs=14.0):
    """Off, no cast, and up the same rope again."""
    w.ways.waits.clear()
    n = len(w.track)
    w.go(3, 700)
    w.m.off_for = lambda s, leaps, rope, y: (0, GROUND)
    w.run(secs)
    return [(t, y - 300.0) for t, x, y, m, *_ in w.track[n:] if m == ROPE]


def test_after_a_leap_with_no_cast_the_next_climb_waits_no_new_wait_and_leaps_no_more():
    w, _ = up_it(lambda s, q, rope, y: (next(i for i, z in enumerate(q) if z[0] == 1), GROUND))
    cap, had = w.ways.kept[-1]
    assert had >= cap and w.ways.leapt == {-1}
    up = again(w)
    assert w.m.status == "done" and w.b.node == 3 and not still(up)
    assert [x.split(" (")[0] for _, x in ends(w)] == ["goes through"] and not w.ways.kept


def test_a_cast_ends_the_memory():
    w, _ = up_it(lambda s, q, rope, y: (next(i for i, z in enumerate(q) if z[0] == 1), GROUND))
    w.ways.cast()
    up = again(w)
    assert still(up) and ends(w)[0][1] == "leaped off for 39 EXP"


def test_the_seconds_of_a_wait_left_for_another_place_count_too():
    """Combat may choose another place before the longest wait is over: down by an ordinary leap, and up again."""
    w, _ = climb(BODY, secs=0.0)
    while not w.m.waiting:
        w.look()
    w.run(0.4)
    w.go(1, 420).run()
    assert w.b.node == 1 and 0.3 < w.ways.kept[-1][1] < 1.0 and not w.ways.leapt


# ---- the value ---------------------------------------------------------------------------------------------------------------------
#  a floor (1) with a rope up to a floor (3) at its right end; a ledge (2) out of reach of both
G = Graph(the_map(fh(1, 0, 600, 1500, 600), fh(3, 1000, 200, 1800, 200), ropes=((1100, 200, 575),)), edges=False)


class Value(Rig):
    def __init__(self, rho=3.0, area=None):
        super().__init__({1: (0, 1500, 600), 3: (1000, 1800, 200)}, rho=rho)
        from neuro.brain.utility.where import Where
        from neuro.config import Config
        self.g = G
        self.w = Where(STYLE, Config(), self.hz, self.reg, G, area, 1.0)

    def ask(self, mobs, above=(39.0, 1.0, 1.0), view=None, casts=1, touch_s=4.8, land=(1, 1050.0, 0.8)):
        gain, secs, clear = above
        self.look(1.0, (1, 1050.0), mobs, view=view, place="rope")
        p = Pick(9, 3, 1300.0, "seen", False, secs, gain, 0.0, "3.1", clear=clear)
        got = self.w.leap_for(self.s, [Counted(i, casts, False) for i in self.w.in_view(self.s).tolist()], 0.8, 0.1, [land], -1, 300.0, p, touch_s)
        return got


def test_a_leap_only_for_a_mob_in_view_that_its_ground_can_shoot():
    r = Value(rho=20.0)
    n, p = r.ask([(1, OTHER, 1000.0, 600.0, 1)])
    assert n == 0 and p.node == 1 and p.gain == 40.0 and p.tier == "seen" and abs(p.x - 1000.0) < 260
    assert r.ask([]) is None
    assert r.ask([(1, OTHER, 1500.0, 200.0, 3)], above=(0.0, 1.0, 1.0)) is None          # it is on the floor above: no reason to leap, whatever that place is worth
    r = Value(rho=20.0)
    r.look(0.9, (1, 1050.0), [(1, OTHER, 1000.0, 600.0, 1)])
    r.w.known[1].t = 0.0                                                # remembered, not in view: believed
    assert r.ask([(2, OTHER, 1500.0, 200.0, 3)]) is None                # ... and a mob in view the ground can not shoot


def test_the_exp_below_must_outweigh_the_place_above_less_a_touch():
    r = Value(rho=3.0)
    mob = [(1, OTHER, 1000.0, 600.0, 1)]                                # 40 EXP, about 5 s with the way back up: 25
    assert r.ask(mob, above=(174.0, 1.0, 3.0)) is None                  # 174 - 3 x (4 + 4.8)
    assert r.ask(mob, above=(20.0, 1.0, 1.0)) is not None               # 20 - 3 x (2 + 4.8) < 25
    edge = [r.ask(mob, above=(v, 1.0, 1.0)) is not None for v in (30.0, 60.0)]
    assert edge == [True, False]
    assert r.ask(mob, above=(40.0, 1.0, 1.0)) is not None and r.ask(mob, above=(40.0, 1.0, 1.0), touch_s=0.0) is None          # the touch


def test_the_leap_the_clearing_and_the_way_back_up_cost_their_seconds():
    r = Value(rho=3.0)
    mob, above = [(1, OTHER, 1000.0, 600.0, 1)], (36.0, 1.0, 1.0)
    assert r.ask(mob, above) is not None
    assert r.ask(mob, above, casts=9) is None                           # its blows
    assert r.ask(mob, above, land=(1, 1050.0, 8.0)) is None             # the leap
    assert r.ask([(1, OTHER, 100.0, 600.0, 1)], above) is None          # 700 px to walk there and back


def test_a_place_that_just_gave_no_shot_is_no_reason():
    r = Value(rho=20.0)
    mob = [(1, OTHER, 1000.0, 600.0, 1)]
    n, p = r.ask(mob)
    for k in range(len(r.w.P)):
        r.w.barren[(1, k)] = 1.0
    assert r.ask(mob) is None


# ---- Combat's side ------------------------------------------------------------------------------------------------------------------
def test_a_hit_is_judged_by_the_worst_the_kinds_at_the_top_can_do():
    from test_utility_combat import KIND as ITS
    from test_utility_go import Rig as Go
    r = Go()
    r.reg.put(f"mob.{ITS}.touch_damage", 100, "", "test")
    r.tick(1, 600, [(1, 1, 750)])
    top, crit = float(r.floors[1][2]), r.cfg.utility.hp_critical
    worst = 100 * r.cfg.utility.touch_most
    r.s.hp_max = 1000
    for hp, ok in ((1000 * crit + worst + 1, True), (1000 * crit + worst - 1, False), (None, False)):
        r.s.hp = hp
        assert r.c.may_pass(r.s, top) is ok
    r.s.hp = 1000 * crit + 1
    assert r.c.may_pass(r.s, top - 400.0)                               # nobody at that height


def test_a_cast_and_a_pause_forget_the_waits():
    from test_utility_go import Rig as Go
    r = Go()
    r.tick(1, 600, [(1, 1, 750)])
    for forget in (r.w.ways.cast, r.c.reset):
        r.w.ways.kept[-1] = 2.0, 1.0
        r.w.ways.leapt.add(-1)
        forget()
        assert not r.w.ways.kept and not r.w.ways.leapt


def test_combat_tells_of_its_casts():
    from test_utility_go import Rig as Go
    r = Go()
    r.tick(1, 600, [(1, 1, 750)])
    r.w.ways.kept[-1] = 2.0, 1.0
    r.c._track(r.s)
    assert r.w.ways.kept
    r.s.casts = ((r.t, False, False),)
    r.c._track(r.s)
    assert not r.w.ways.kept


def test_the_way_of_a_leap_for_exp_is_combats_choice_from_then_on():
    from test_utility_go import Rig as Go
    r = Go()
    r.tick(1, 60, [(1, 3, 1000)])
    k = r.w.goal
    to = next(j for j in range(len(r.w.P)) if j != k)
    p = Pick(to, int(r.w.P.point_node[r.w.P.point_place == to][0]), 200.0, "seen", False, 1.0, 10.0, 5.0, r.w.P.name(to))
    r.w._leap_ids, r.c.way.turned = frozenset({1}), p
    r.c._follow(r.s)
    assert r.c.pick is p and r.w.goal == to and r.w.goal_for == {1} and r.c.trip["place"] == to and r.c.way.turned is None


# ---- a chain of the live hunt ---------------------------------------------------------------------------------------------------------
class Chain:
    """rope -4 of The Murky Swamp II, 2089-2142 s of the hunt of 2026-12-27 17:19: the whole brain, Beeperz, on the mobs' own tracks."""

    def __init__(self, seed, **tune):
        from arena_floors import Floors
        d = json.loads((ROOT / "tests" / "world" / "rope_chain.json").read_text(encoding="utf-8"))

        class Played(Floors):
            def _spawn(self, sp):
                if sp == 0 and not self.mobs:
                    self.points, self.cast_power = [], None
                    for k, m in d["mobs"].items():
                        self._round_of(int(k), m)

            def _round_of(self, k, m):
                b = self.reg.get(f"mob.{m['kind']}.body_box") or [-43, -29, 43, 0]
                self.mobs.append({"id": k, "kind": m["kind"], "sp": 0, "x": m["x"][0], "y": m["y"][0], "home": 0, "hy": 0, "node": m["node"], "fly": False, "hits": 3, "left": 3,
                                  "state": "live", "until": 0.0, "dir": 0, "way": 0, "leg_until": 0.0, "comes_until": 0.0, "back": 0, "aggro": False, "died": -9.0,
                                  "half": float(max(-b[0], b[2])), "body": (float(b[0]), float(b[1]), float(b[2])), "v": 0.0, "track": m})

            def _round(self, t):
                pass

            def _mobs_step(self, t, dt):
                for m in self.mobs:
                    if m["state"] != "dying":
                        q = m["track"]
                        x = float(np.interp(t, q["t"], q["x"]))
                        m["dir"], m["v"] = (1 if x > m["x"] else -1 if x < m["x"] else 0), abs(x - m["x"]) / dt
                        m["x"], m["y"] = x, float(np.interp(t, q["t"], q["y"]))
                        if m["state"] == "hit" and t >= m["until"]:
                            m["state"] = "live"
                if t >= self.safe_until:
                    m = next((m for m in self.mobs if m["state"] != "dying" and self._on_us(m)), None)
                    if m is not None:
                        self._touch(t, m)
        self.f = f = Played("recorded/Beeperz-2026-12-22", map_id=d["map"], seed=seed, active=("Haste", "Claw Booster"), start=100, tune={f"utility.{k}": v for k, v in tune.items()})
        f.hp, f.hp_max = d["hp"]
        f.body.put(STAND, 1123.0, f.nav.platforms[100].y_at(1123.0), node=100)
        f.run(d["mobs"]["936"]["t"][-1])
        self.waits = [(t, m[1], m[2]) for t, x in f.events_log if (m := re.search(r"under the top of rope (-\d+): (.*)", str(x)))]

    def repeats(self):
        """Leaps off a rope straight after another off it, no cast between."""
        n, last = 0, {}
        for t, rope, how in self.waits:
            if "leaped" in how:
                n += rope in last and not any(last[rope] < c["t"] < t for c in self.f.casts)
                last[rope] = t
        return n


def test_the_live_chain_of_leaps_is_gone():
    old, new = [Chain(s, rope_through=False) for s in range(3)], [Chain(s) for s in range(3)]
    assert sum(c.repeats() for c in old) >= 2, [c.waits for c in old]
    assert [c.repeats() for c in new] == [0, 0, 0] and any("through" in w[2] for c in new for w in c.waits), [c.waits for c in new]
    assert all(c.f.casts for c in new)
