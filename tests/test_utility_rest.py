"""The Rest goal (brain/utility/rest.py; PLAN-utility B10, step 5): each line of its text on a small map, the brain fed by hand and the way a
stand-in; then the way itself - the climb to a height on the body model. When a rest is due: tests/test_utility_rest_bank.py; where one is safe:
tests/test_utility_safe.py; the whole in the simulator: tools/brain/rest_sim.py."""
import dataclasses
from types import SimpleNamespace

import pytest

from neuro import profile
from neuro.brain.utility import Utility, style as styles
from neuro.brain.utility.rest import Hang, Rest
from neuro.brain.utility.tiers import Go, Tap, Walk
from neuro.config import Config
from neuro.track import facts as F
from test_utility import US, a_mob, off, on
from test_utility_safe import fh, made

KIND = 7
ALL = ((-1e4, -1e4, 1e4, 1e4), ())
GROUND, UP = 600, 300
FLOORS = [fh(1, 0, GROUND, 1600, GROUND), fh(2, 0, UP, 1600, UP)]
ROPES = [(800, UP, 560), (1200, UP, 560), (100, UP, 560)]                # nodes -1, -2, -3; safe from 360 to 555
SPAWNS = [(KIND, 400, GROUND, 1), (KIND, 400, UP, 2)]
STYLE = styles.load("user")


class Stand:
    """A stand-in for the way (`Rest.ask`)."""
    node, x, move = 0, 0.0, None

    def __init__(self, i, pos):
        self.i, self.pos, self.status, self.reason, self.said, self.free, self.way = i, pos, "run", None, [], True, None

    def news(self):
        out, self.said = self.said, []
        return out

    def leavable(self, now, place):
        return self.free

    def see(self, s):
        pass


class Rig:
    def __init__(self, area=None, who="Neuralz", hz=None, L=1.0, ropes=ROPES, floors=FLOORS, spawns=SPAWNS, stand=True, facts=None, **cfg):
        self.cfg = Config()
        for k, v in cfg.items():
            assert hasattr(self.cfg.utility, k), k
            setattr(self.cfg.utility, k, v)
        self.g = made(floors, ropes, spawns)
        self.reg = reg = F.base(self.cfg)
        prof = who if not isinstance(who, str) else profile.load(who)
        F.add_profile(reg, prof)
        for k, v in {"exp": 10, "body_box": [-20, -40, 20, 0], "walks": True, "jump": False, "fly": False, "walk_box": [20, 40, 0],
                     "hop_box": None, **(facts or {})}.items():
            reg.put(f"mob.{KIND}.{k}", v, "", "test")
        self.b = Utility(self.cfg, reg, prof, STYLE, hz or off(), 1, self.g, likeness=L, area=area)
        self.r, self.c, self.t, self.asked, self.log = self.b.rest, self.b.combat, 0.0, [], []
        if stand:
            self.r.ask = lambda i, pos: self.asked.append(Stand(i, pos)) or self.asked[-1]
        self.acts, self.keys, self.expect = [], [], None

    def owe(self):
        """A rest is due now, as the bank says."""
        self.r.bank.have = self.r.bank.play = 1e6
        self.r.bank.paid = True
        return self

    def tick(self, x=600.0, floor=1, mobs=(), rope=None, y=None, dt=0.05, n=1, until=None, keys=(), exp=1234, hp=300, pots=41, **us):
        """`n` looks; `mobs`: [(id, floor, x)]; `rope`: hanging there at `y`."""
        for _ in range(n):
            self.t += dt
            node = floor if rope is None else rope
            u = {**US, "x": float(x if rope is None else self.g.rope_x[-1 - rope]), "y": float((GROUND if floor == 1 else UP) if y is None else y),
                 "place": "stand" if rope is None else "rope", "node": node, "from_node": floor, "vx": 0.0, "vy": 0.0, "hp": [hp, 510], "mp": [400, 414],
                 "exp": exp, "slots": {i.key: {"kind": "item", "id": 1, "amount": pots} for i in self.b.look.profile.items}, **us}
            ms = [a_mob(i, x=float(mx), node=f, kind=KIND, y=float(GROUND if f == 1 else UP)) for i, f, mx in mobs]
            ks = [{"t": self.t - 0.01, "key": k, "down": True} for k in keys]
            self.acts, self.stop = self.b.step(self.t, u, ms, ks, [], until, self.expect, ALL)
            self.keys += [(round(self.t, 2), a) for a in self.acts]
            self.log += self.b.events() + self.b.lines()
        return self

    def go(self, **kw):
        """On until a rest has begun (each place's way is priced first, one a look)."""
        for _ in range(60):
            if self.r.active:
                return self
            self.tick(**kw)
        raise AssertionError(f"no rest began: {self.r.state} {self.log}")

    def hang(self, **kw):
        """... and hangs still."""
        self.go(**kw)
        self.asked[-1].status = "done"
        self.y = self.asked[-1].pos
        return self.on(**{k: v for k, v in kw.items() if k in ("exp", "until")})

    def on(self, **kw):
        """A look (or `n`) of the rest: hanging where it was asked to."""
        return self.tick(rope=self.r.places[self.r.at].node, y=round(self.y) if "y" not in kw else kw.pop("y"), **kw)

    @property
    def fg(self):
        return self.b.log["fg"]


def node(r):
    return r.r.places[r.r.at].node


# ---- due, and the start ---------------------------------------------------------------------------------------------------
def test_not_due_it_offers_nothing_and_due_it_starts_in_a_lull_before_a_place_to_go_to():
    r = Rig()
    r.tick(mobs=[(1, 2, 1500)], n=20)
    assert r.fg == "combat" and any(o.data["do"] == "go" for o in r.c.opts) and r.r.state == "idle"
    r.owe().go(mobs=[(1, 2, 1500)])
    assert r.fg == "rest" and r.b.mode == "REST" and any("rest due" in x for x in r.log) and any("rest: to rope" in x for x in r.log)
    assert r.c.way is None and any(isinstance(a, Go) and a.way is r.asked[-1] for a in r.acts)


def test_no_start_with_a_mob_in_the_box_or_close_until_it_is_late_then_at_once():
    r = Rig().owe()
    r.tick(mobs=[(1, 1, 700)], n=100)
    assert r.r.state == "due" and not r.asked and r.fg == "combat"
    late = Config().utility.rest_late_s
    r.tick(mobs=[(1, 1, 700)], n=int((late - 6) / 0.05))
    assert not r.asked
    r.tick(mobs=[(1, 1, 700)], n=60)
    assert r.fg == "rest" and r.r.late and any("urgent" in x for x in r.log)


def test_a_late_rest_waits_for_the_yield_point_and_holds_the_next_shot_back():
    for late in (False, True):
        r = Rig().owe()
        r.tick(mobs=[(1, 1, 700)], n=40)
        if late:
            r.r.due_t = r.t - 1000.0
        n = len(r.keys)
        for k in range(8):                                              # a jump-shot's flight: the next shot is due 0.2 s before we land
            end = r.t + 0.05 * (6 - k) + 0.05
            r.expect = SimpleNamespace(swing_until=end - 0.1, air_until=end, facing=1, pending=(), walking=0)
            r.tick(mobs=[(1, 1, 700)], place="air", y=560.0)
        shots = [a for _, a in r.keys[n:] if type(a).__name__ == "Play"]
        assert r.fg == "combat" and not r.asked and bool(shots) == (not late)
        r.expect = None
        r.tick(mobs=[(1, 1, 700)], n=3)
        assert (r.fg == "rest") == late


def test_it_goes_before_a_due_buff_and_the_buffs_are_cast_after_it():
    who = "recorded/Beeperz-2026-12-10"
    r = Rig(who=who).owe()
    r.r.bank.length = 5.0
    r.hang(until={})                                                    # (no buff cast in this run: both are due)
    assert r.fg == "rest" and not [a for _, a in r.keys if type(a).__name__ == "Cast"]
    r.on(until={}, n=80)
    assert r.r.state == "still"
    r.on(until={}, n=40)
    assert r.fg != "rest"
    r.tick(until={}, n=5)
    assert r.fg == "buff" and [a for _, a in r.keys if type(a).__name__ == "Cast"]


def test_in_a_run_of_jumps_every_way_is_priced_all_the_same():
    """Forty places and hardly a look on the ground: an urgent rest still finds its place."""
    ropes = [(100 + 35 * k, UP, 560) for k in range(40)]
    r = Rig(ropes=ropes).owe()
    r.tick(mobs=[(1, 1, 700)], n=2)
    r.r.due_t = -1e3
    for _ in range(12):
        r.tick(mobs=[(1, 1, 700)], place="air", y=560.0, n=18, dt=1 / 30)
        r.tick(mobs=[(1, 1, 700)], n=2, dt=1 / 30)
        if r.r.active:
            break
    assert r.fg == "rest"


# ---- it keeps the body, with one way back --------------------------------------------------------------------------------
def test_neither_a_shot_nor_a_late_buff_takes_the_body_from_a_rest():
    r = Rig(who="recorded/Beeperz-2026-12-10").owe()
    r.go(until={"Haste": 1e3, "Claw Booster": 1e3})
    r.asked[-1].free = False                                            # in the air of a jump of its own
    r.tick(mobs=[(1, 1, 700)], until={"Haste": 0.0, "Claw Booster": 0.0}, place="air", y=560.0, n=30)
    assert r.fg == "rest" and r.r.state == "way"
    r.asked[-1].status, r.y = "done", r.asked[-1].pos
    r.on(mobs=[(1, 1, 700), (2, 1, 850)], until={"Haste": 0.0, "Claw Booster": 0.0}, n=100)
    assert r.fg == "rest" and r.r.state == "still"
    assert not r.r.at_yield(r.b.situation)                              # (whatever another goal says)
    assert {type(a).__name__ for t, a in r.keys if t > r.t - 4.9} == set()


def test_on_the_way_on_the_ground_a_mob_in_the_box_sends_it_back_to_the_next_lull():
    r = Rig().owe().go()
    have = r.r.bank.have
    r.tick(mobs=[(1, 1, 700)])
    assert r.r.state == "due" and any(isinstance(a, Walk) and a.side == 0 for a in r.acts)
    r.tick(mobs=[(1, 1, 700)], n=10)
    assert r.fg == "combat" and len(r.asked) == 1 and r.r.bank.have >= have - 1e-6
    r.tick(n=8)
    assert r.fg == "rest" and len(r.asked) == 2
    r.r.due_t = -1e3                                                    # ... but not a late one
    r.tick(mobs=[(1, 1, 700)], n=5)
    assert r.fg == "rest" and r.r.state == "way"


def test_sent_back_it_leaves_combat_its_shortest_stay_before_it_sets_off_again():
    """A mob at the box's edge comes in and goes out as we walk: no walk key down, up, down within a tenth of a second."""
    r = Rig(hz=on(3)).owe().go()
    begun = []
    for k in range(400):
        n = len(r.asked)
        r.tick(mobs=[(1, 1, 700)] if r.r.state == "way" else [], dt=1 / 30)
        if len(r.asked) > n:
            begun.append(r.t)
    gaps = [b - a for a, b in zip(begun, begun[1:])]
    assert len(begun) > 5 and min(gaps) >= STYLE.stay_s[0]


def test_not_in_the_air_nor_on_the_rope_nor_unseen_is_it_sent_back():
    r = Rig().owe().go()
    for kw in ({"place": "air", "y": 560.0}, {"rope": -1, "y": 500.0}, {"seen": False}):
        r.asked[-1].free = kw.get("place") != "air"
        r.tick(mobs=[(1, 1, 700)], n=5, **kw)
        assert r.r.state == "way", kw


# ---- no way in --------------------------------------------------------------------------------------------------------------
def test_three_tries_then_another_place_then_it_is_given_up_and_asked_again():
    r = Rig().owe().go()
    first, have = node(r), r.r.bank.have
    for _ in range(3):
        r.asked[-1].said = [(True, "grab 1>-1 failed: missed")]
        r.tick()
    assert r.r.state != "way" or node(r) != first
    r.go()
    assert node(r) != first
    for k in range(3):
        r.asked[-1].status, r.asked[-1].reason = "failed", "stuck"      # a way given up is a try too, and asked again
        r.tick()
    assert r.r.state == "idle" and any("given up" in x for x in r.log) and r.r.bank.have >= have - 1e-6
    n, again = len(r.asked), Config().utility.rest_again_s
    r.tick(n=int((again - 2) / 0.05))
    assert len(r.asked) == n and r.fg == "combat"
    r.tick(n=100)
    assert r.fg == "rest" and len(r.asked) > n


def test_a_failed_move_on_the_way_to_another_node_is_no_try():
    r = Rig().owe().go()
    for _ in range(5):
        r.asked[-1].said = [(False, "jump 1>2 failed: timeout")]
        r.tick()
    assert r.r.state == "way" and r.r.tries == 0


def test_twenty_seconds_on_the_way_and_the_place_is_left_but_never_in_a_jump():
    r = Rig().owe().go()
    first = node(r)
    r.tick(n=390)
    assert r.r.state == "way" and node(r) == first
    r.asked[-1].free = False
    r.tick(n=40)
    assert r.r.state == "way" and node(r) == first
    r.asked[-1].free = True
    r.tick(n=2)
    assert first in {r.r.places[i].node for i in r.r.left}


# ---- where ---------------------------------------------------------------------------------------------------------------------
def test_the_cheapest_near_place_or_the_second():
    assert node(Rig().owe().go(x=700.0)) == -1 and node(Rig().owe().go(x=1300.0)) == -2 and node(Rig().owe().go(x=200.0)) == -3
    got = [node(Rig(hz=on(s)).owe().go(x=700.0)) for s in range(60)]
    assert set(got) == {-1, -2} and 0.5 < got.count(-1) / 60 < 0.85


def test_a_place_that_hops_reach_costs_four_seconds_more():
    g = [fh(1, 0, GROUND, 1600, GROUND), fh(2, 0, UP, 1000, UP), fh(3, 1010, 400, 1600, 400)]
    r = Rig(floors=g, ropes=[(800, UP, 560), (1100, 400, 560)], spawns=[(KIND, 400, GROUND, 1), (KIND, 400, UP, 2), (KIND, 1300, 400, 3)],
            facts={"jump": True, "hop_box": [20, 45, 0]})
    assert {p.node: p.kind for p in r.r.places} == {-1: "safe", -2: "hop"}
    r.owe().go(x=1050.0)
    assert node(r) == -1
    r.tick(n=1)
    near = Rig(floors=g, ropes=[(800, UP, 560), (1100, 400, 560)], spawns=SPAWNS + [(KIND, 1300, 400, 3)], facts={"jump": True, "hop_box": [20, 45, 0]},
               rest_hop_s=0.0).owe().go(x=1050.0)
    assert node(near) == -2


def test_with_no_near_place_it_waits_for_the_hunt_to_bring_one_then_takes_the_cheapest():
    r = Rig(rest_near_s=0.5).owe()
    r.tick(x=700.0, n=200)
    assert not r.asked and r.r.state == "due"
    r.r.due_t = -1e3
    r.tick(x=700.0, n=8)
    assert node(r) == -1


def test_on_the_marks_a_rope_that_touches_them_comes_first():
    floors = [fh(1, 0, GROUND, 900, GROUND), fh(2, 0, UP, 900, UP), fh(3, 960, GROUND, 1600, GROUND), fh(4, 960, UP, 1600, UP)]
    spawns = [(KIND, 400, GROUND, 1), (KIND, 400, UP, 2), (KIND, 1300, GROUND, 3), (KIND, 1300, UP, 4)]
    ropes = [(500, UP, 560), (1000, UP, 560)]
    assert node(Rig(floors=floors, spawns=spawns, ropes=ropes).owe().go(x=880.0)) == -2
    assert node(Rig(floors=floors, spawns=spawns, ropes=ropes, area={1, 2}).owe().go(x=880.0)) == -1


def test_the_height_is_one_of_the_users_own_inside_the_piece():
    r = Rig(hz=on(2))
    p = r.r.places[0]
    got = [r.r.height(p) for _ in range(400)]
    assert p.lo < min(got) and max(got) < p.hi and max(got) - min(got) > 60
    near = [min(abs(y - p.top - px) for px in STYLE.rest["top_px"]) for y in got]
    assert max(near) <= 6.0 and len({round(y, 2) for y in got}) > 300
    short = p._replace(lo=360.0, hi=380.0)
    assert all(360 < r.r.height(short) < 380 for _ in range(100))
    deep = p._replace(lo=500.0, hi=560.0, top=100.0)                    # none of the user's own lies in it
    assert all(500 < r.r.height(deep) < 560 for _ in range(100))


def test_a_map_with_no_place_has_no_rests_and_says_so_once():
    r = Rig(ropes=()).owe()
    r.tick(n=200)
    assert r.r.places == [] and r.fg == "combat" and sum("no safe place" in x for x in r.log) == 1


# ---- in it, and what ends it -----------------------------------------------------------------------------------------------------
def test_it_counts_from_the_first_still_look_and_ends_at_its_length():
    r = Rig().owe()
    r.r.bank.length = 10.0
    r.go()
    r.tick(n=100)                                                       # five seconds on the way
    r.asked[-1].status, r.y = "done", r.asked[-1].pos
    r.on(n=199)
    assert r.r.state == "still"
    r.on(n=4)
    assert r.fg != "rest" and r.r.done[0][1] == pytest.approx(10.0, abs=0.11) and r.r.done[0][4] == "its length"
    r.on(mobs=[(1, 1, 1500)], n=3)
    assert any(isinstance(a, Go) for a in r.acts) and r.fg == "combat"  # Combat's go leaves the rope


def test_no_key_goes_down_in_it_but_a_potions():
    r = Rig().owe().hang()
    r.on(hp=130, n=60)                                                  # (under the critical line from the first look on)
    after = [a for t, a in r.keys if t > r.r.still_t]
    assert after and all(isinstance(a, Tap) and a.role == "hp" for a in after)


def ended(r, why):
    return r.r.state == "idle" and r.r.done and why in r.r.done[-1][4]


def test_a_falling_hp_ends_it_and_bars_the_place():
    r = Rig().owe().hang()
    r.on(n=40)
    r.on(hp=290)
    assert ended(r, "hit") and r.r.barred == {0}
    r.owe().go(x=700.0)
    assert node(r) != -1


def test_the_number_of_a_hit_on_the_climb_ends_nothing():
    r = Rig().owe().hang()
    r.on(n=5)
    r.on(hp=290, n=40)
    assert r.r.state == "still"
    r.on(hp=280)
    assert ended(r, "hit")


def test_a_potion_gone_with_no_key_of_ours_is_a_hit_and_with_ours_it_is_not():
    r = Rig().owe().hang()
    r.on(n=40)
    r.on(pots=40)
    assert ended(r, "hit")
    r = Rig().owe().hang()
    r.on(n=40)
    key = r.b.look.item_keys["hp"][0]
    r.on(keys=[key])
    r.on(pots=40, n=30)
    assert r.r.state == "still"


@pytest.mark.parametrize("kw", [{"y": 340}, {"y": 562}])
def test_our_feet_out_of_the_piece_end_it(kw):
    r = Rig().owe().hang()
    r.on(n=20)
    r.on(**kw)
    assert ended(r, "our feet") and not r.r.barred


def test_off_the_rope_it_is_over():
    r = Rig().owe().hang()
    r.on(n=20)
    r.tick(n=1)
    assert ended(r, "our feet")


def test_a_mob_near_or_a_hidden_tag_is_no_reason():
    r = Rig().owe().hang()
    r.on(mobs=[(1, 1, 810), (2, 2, 800)], n=60)
    r.on(seen=False, n=60)
    r.on(seen=False, y=0, n=20)
    assert r.r.state == "still"


def test_on_a_floor_a_mob_on_it_ends_it():
    floors = [fh(1, 0, GROUND, 1600, GROUND), fh(2, 300, 540, 900, 540)]
    r = Rig(floors=floors, ropes=(), spawns=[(KIND, 400, GROUND, 1)])
    assert [p.node for p in r.r.places] == [2]
    r.owe().go()
    r.asked[-1].status = "done"
    r.tick(x=r.asked[-1].pos, floor=2, y=540.0, n=30)
    assert r.r.state == "still"
    r.tick(x=r.asked[-1].pos, floor=2, y=540.0, mobs=[(1, 1, 500)], n=30)
    assert r.r.state == "still"
    r.tick(x=r.asked[-1].pos, floor=2, y=540.0, mobs=[(1, 2, 500)])
    assert ended(r, "a mob")


# ---- its time counts nowhere else ----------------------------------------------------------------------------------------------------
def test_ninety_seconds_of_rest_move_neither_rho_nor_stuck_nor_the_leash_nor_the_dry_marks():
    r = Rig(area={1})
    exp = 1234
    for _ in range(40):
        exp += 10
        r.tick(x=600.0, n=10, exp=exp)
    r.owe()
    r.r.bank.length = 90.0
    r.tick(x=600.0, floor=2, n=3, exp=exp)                              # off the marks: the leash runs
    r.hang(x=600.0, floor=2, exp=exp)
    rho, off_s, dry = r.b.rho.value, r.t - r.c.off["since"], r.t - r.c.where.mark_birth
    r.on(mobs=[(1, 1, 700)], n=1790, exp=exp)
    assert r.r.state == "still" and r.b.rho.value == pytest.approx(rho, abs=1e-9) and rho > 0
    assert r.t - r.c.off["since"] == pytest.approx(off_s, abs=0.11) and r.t - r.c.where.mark_birth == pytest.approx(dry, abs=0.11)
    assert r.c.stats["stuck"] == 0 and not any("dry" in x or "stuck" in x or "leash" in x for x in r.log)
    r.on(n=20, exp=exp)
    r.tick(mobs=[(1, 1, 1500)], n=100, exp=exp)
    assert not any("dry" in x or "stuck" in x or "leash" in x for x in r.log)


def test_a_pause_counts_nowhere():
    r = Rig().owe()
    r.r.bank.length = 20.0
    r.hang()
    r.on(n=100)
    have, left = r.r.bank.have, r.r.length - (r.t - r.r.still_t)
    r.b.reset()
    r.on(dt=300.0)
    assert r.r.state == "still" and r.r.length - (r.t - r.r.still_t) == pytest.approx(left, abs=0.01) and r.r.bank.have == have
    q = Rig()
    q.tick(n=20)
    have = q.r.bank.have
    q.b.reset()
    q.tick(dt=500.0)
    assert q.r.bank.have == have
    w = Rig().owe().go()
    way = w.asked[-1]
    w.b.reset()
    w.tick(dt=300.0)
    assert w.r.state == "way" and w.asked[-1] is not way and w.asked[-1].pos == way.pos      # its keys are up: asked again


# ---- never ------------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("kw", [{"L": 0.0}, {"rest": False}])
def test_at_nought_of_the_dial_or_switched_off_it_never_rests_and_the_limit_still_holds(kw):
    r = Rig(**kw)
    r.r.bank.play, r.r.bank.paid = 1e6, True
    r.tick(n=200)
    assert r.r.state == "idle" and "rests: OFF" in r.b.describe()
    r.r.limit_at(r.t)
    r.go()
    assert r.r.last and r.fg == "rest"


# ---- the last rest ------------------------------------------------------------------------------------------------------------------------
def test_at_the_limit_the_next_lull_brings_the_last_rest_and_then_the_hunt_is_over():
    r = Rig(hz=on(3))
    r.r.limit_at(5.0)
    r.tick(mobs=[(1, 1, 700)], n=300)
    assert r.r.last and not r.asked and any("limit" in x for x in r.log)
    r.hang()
    lo, hi = Config().utility.limit_still_s
    assert lo <= r.r.length <= hi and r.b.planned is None
    n = len(r.keys)
    r.on(n=int(r.r.length / 0.05) + 2)
    assert r.b.planned and "limit" in r.b.planned and len(r.keys) == n
    r.on(mobs=[(1, 1, 810)], n=20)
    assert r.fg == "rest" and len(r.keys) == n                          # nothing is pressed any more


def test_at_the_limit_after_a_minute_with_no_lull_at_the_next_yield_point():
    r = Rig()
    r.r.limit_at(0.0)
    r.tick(mobs=[(1, 1, 700)], n=int(58 / 0.05))
    assert not r.asked
    r.tick(mobs=[(1, 1, 700)], n=80)
    assert r.fg == "rest"


def test_a_rest_that_is_running_becomes_the_last_one():
    r = Rig(hz=on(4)).owe()
    r.r.bank.length = 89.0
    r.hang()
    r.r.limit_at(r.t + 1.0)
    r.on(n=22)
    left = r.r.length - (r.t - r.r.still_t)
    assert r.r.last and Config().utility.limit_still_s[0] - 0.2 <= left <= Config().utility.limit_still_s[1]
    r.on(n=int(left / 0.05) + 2)
    assert r.b.planned


def test_the_last_rest_takes_a_safe_place_within_twenty_seconds_off_the_marks_too_else_one_that_hops_reach():
    floors = [fh(1, 0, GROUND, 900, GROUND), fh(2, 0, UP, 900, UP), fh(3, 960, GROUND, 1600, GROUND), fh(4, 960, UP, 1600, UP)]
    spawns = [(KIND, 400, GROUND, 1), (KIND, 400, UP, 2), (KIND, 1300, GROUND, 3), (KIND, 1300, UP, 4)]
    r = Rig(floors=floors, spawns=spawns, ropes=[(200, UP, 560), (1000, UP, 560)], area={1, 2})
    r.r.limit_at(0.0)
    assert node(r.go(x=880.0)) == -2
    g = [fh(1, 0, GROUND, 1600, GROUND), fh(2, 0, UP, 1000, UP), fh(3, 1010, 400, 1600, 400)]
    hop = {"floors": g, "ropes": [(800, UP, 560), (1100, 400, 560)], "spawns": SPAWNS + [(KIND, 1300, 400, 3)],
           "facts": {"jump": True, "hop_box": [20, 45, 0]}}
    for way, want in ((20.0, -1), (0.1, -2)):
        r = Rig(**hop, limit_way_s=way)
        r.r.limit_at(0.0)
        assert node(r.go(x=1090.0)) == want


def test_the_last_rest_hit_or_not_reached_tries_another_place_twice_at_most():
    r = Rig()
    r.r.limit_at(0.0)
    r.hang(x=700.0)
    first = node(r)
    r.on(n=30)
    r.on(hp=290)
    assert r.b.planned is None and r.r.state == "due"
    r.go(x=700.0, hp=290)
    assert node(r) != first
    for _ in range(3):
        r.asked[-1].said = [(True, "missed")]
        r.tick(hp=290)
    assert r.b.planned and not r.r.active


def test_at_the_limit_with_no_place_it_is_over_at_the_lull():
    r = Rig(ropes=())
    r.r.limit_at(0.0)
    r.tick(mobs=[(1, 1, 700)], n=100)
    assert r.b.planned is None
    r.tick(n=5)
    assert r.b.planned and "no place" in r.b.planned


def test_the_users_keyboard_holds_the_limit_back():
    r = Rig()
    r.r.limit_at(3.0)
    r.tick(n=20)
    r.b.reset()                                                         # the user plays: no brain step
    r.tick(mobs=[(1, 1, 700)], dt=400.0)
    assert r.r.last and r.b.planned is None and not r.r.late


# ---- the way: the climb to a height --------------------------------------------------------------------------------------------------------
class Climber:
    """Our body on a rope (neuro/nav/body.py), its picture `late` s old, driven by a Hang's own keys that act `lag` s after they are sent."""

    def __init__(self, target, y0, catch="up", late=0.067, lag=0.005, seed=1, climb=130.0, blind=()):
        from neuro.nav.body import ROPE, Body, KeyLog, Motion, Terrain
        self.g = made(FLOORS, ROPES, SPAWNS)
        self.log = KeyLog()
        self.b = Body(Terrain(self.g), self.log, Motion(150.0, climb, 555.0, 2000.0), 0.0)
        self.b.put(ROPE, 800.0, y0, node=-1)
        self.late, self.lag, self.down, self.t, self.trace, self.sent = late, lag, set(), 0.0, {}, []
        place = SimpleNamespace(node=-1, x=800.0, lo=360.0, hi=555.0)
        way = SimpleNamespace(status="run", held=frozenset({catch}) if catch else frozenset(), reason=None, news=lambda: [])
        way.step = lambda now, me, d: d.hold(set()) or "done"
        self.h = Hang.__new__(Hang)
        self.h._ask = lambda: way
        self.h.__init__(None, place, target, on(seed), 40.0)
        self.f = SimpleNamespace(at_key=lambda p: lag, climb_speed=climb)
        self.blind = blind
        if catch:
            self.hold({catch})

    def hold(self, keys):
        for k in sorted(set(keys) ^ self.down):
            self.log.key(self.t + self.lag, k, k in keys)
            self.sent.append((round(self.t, 3), k, k in keys))
        self.down = set(keys)

    def run(self, secs=8.0, period=1 / 30):
        k = 0
        while k * period < secs and self.h.status == "run":
            pic = k * period
            for i in range(20):                                         # the world on to the picture, and to when the keys go
                self.b.run(max(self.b.t, pic - period + period * (i + 1) / 20))
            y = self.b.y
            self.t = pic + self.late
            seen = not any(a <= pic <= z for a, z in self.blind)
            s = SimpleNamespace(t=pic, now=self.t, period=period, f=self.f, seen=seen, place="rope", y=y, x=800.0)
            self.h.see(s)
            self.h.step(pic, SimpleNamespace(vx=0.0), self)
            k += 1
        self.b.run(self.b.t + 1.0)
        return self


@pytest.mark.parametrize("late, climb", [(0.0, 130.0), (0.067, 130.0), (0.067, 160.0), (0.11, 120.0)])
@pytest.mark.parametrize("target, y0, catch", [(420.0, 520.0, "up"), (500.0, 420.0, "up"), (500.0, 365.0, "down"), (377.0, 540.0, "up"),
                                               (450.0, 380.0, "")])
def test_the_climb_ends_still_within_a_few_px_of_the_height_no_key_down(late, climb, target, y0, catch):
    c = Climber(target, y0, catch, late, climb=climb).run()
    assert c.h.status == "done" and not c.down and abs(c.b.y - target) <= 6.0, (c.b.y, c.sent)
    ups = [k for _, k, d in c.sent if d]
    assert len(ups) <= 2                                                # the key that caught the rope, and one climb


def test_a_climb_that_forgets_the_delay_ends_far_off():
    """What the row above guards: the same with the picture believed to be of now."""
    c = Climber(420.0, 520.0, "up", 0.11)
    c.h._ahead = lambda: (c.h.y, True)
    c.run(3.0)
    assert abs(c.b.y - 420.0) > 10.0


def test_our_tag_hidden_on_the_rope_the_climb_goes_on_by_its_own_keys():
    c = Climber(420.0, 540.0, "up", blind=((0.2, 1.5),)).run()
    assert c.h.status == "done" and abs(c.b.y - 420.0) <= 8.0


def test_caught_near_the_height_it_does_not_climb_at_all():
    c = Climber(458.0, 460.0, "").run()
    assert c.h.status == "done" and c.sent == []


def test_a_look_that_reads_us_off_the_rope_never_ends_the_climb():
    """Its height is an old one: a rest began still 19 px under where it was asked to, out of its piece (the simulator, Line 1, seed 13)."""
    c = Climber(458.0, 460.0, "")
    for k in range(5):
        c.h.wait = -1.0                                                 # (the hand's pause is over)
        c.h.see(SimpleNamespace(t=k / 30, now=k / 30, period=1 / 30, f=c.f, seen=True, place="rope" if k < 1 else "air", y=460.0 + 9 * k, x=800.0))
        c.h.step(k / 30, SimpleNamespace(vx=0.0), c)
    assert c.h.status == "run"


def test_off_the_rope_the_way_is_asked_again_and_counted_as_a_try():
    """... once it is sure: a look or two that read us standing at the rope's top, or in the air, are the picture's."""
    c = Climber(500.0, 420.0, "up")
    c.run(0.3)
    for k in range(7):
        s = SimpleNamespace(t=1.0 + k / 30, now=1.05 + k / 30, period=1 / 30, f=c.f, seen=True, place="air", y=400.0, x=800.0)
        c.h.see(s)
        c.h.step(s.t, SimpleNamespace(vx=0.0), c)
        assert (c.h.way is not None) == (k >= 6), k
    assert c.h.way is not None and c.h.news() == [(True, "off the rope")] and not c.down


def test_the_goal_draws_nothing_from_the_hunts_own_random_numbers():
    a, b = on(5), on(5)
    r = Rig(hz=a)
    Rig(hz=b, rest=False)
    assert a.rng.getstate() == b.rng.getstate()
    assert isinstance(r.r, Rest) and r.r.hz is not a
    quiet = dataclasses.replace(STYLE, rest=None)
    cfg, reg = Config(), r.reg
    assert Utility(cfg, reg, profile.load("Neuralz"), quiet, off(), 1, r.g).rest is None
