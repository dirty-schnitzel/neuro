"""The Rest goal (brain/utility/rest.py; PLAN-utility B10, step 5): each line of its text on a small map, the brain fed by hand and the way a
stand-in; then the way itself - the mover's climb to a height, in tests/mover_world.py. When a rest is due: tests/test_utility_rest_bank.py; where one is safe:
tests/test_utility_safe.py; the whole in the simulator: tools/brain/rest_sim.py."""
import dataclasses
from types import SimpleNamespace

import pytest

from neuro import profile
from neuro.brain.utility import Utility, style as styles
from neuro.brain.utility.rest import Rest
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
        self.i, self.pos, self.status, self.reason, self.said, self.free = i, pos, "run", None, [], True

    def news(self):
        out, self.said = self.said, []
        return out

    def leavable(self, now, place):
        return self.free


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
            ks = [k if isinstance(k, dict) else {"t": self.t - 0.01, "key": k, "down": True} for k in keys]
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


def test_no_way_is_priced_from_the_air_off_a_rope_with_no_floor_known_below():
    """"The floor under us" is the rope's own number there, and our x is no height on it."""
    r = Rig().owe()
    r.tick(place="air", node=0, from_node=-1, y=580.0)
    assert r.b.situation.floor == -1 and not r.r.secs
    r.tick()
    assert r.r.secs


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


def test_a_hit_hidden_by_the_pets_potion_ends_it_too():
    """The pet's potion need not be one of the character's file (Beeperz: the Meat on `insert`): the hunt's own reader says it."""
    r = Rig().owe().hang()
    r.on(n=40)
    r.r.struck = r.r.still_t - 1.0                                      # before it began
    r.on(n=5)
    assert r.r.state == "still"
    r.r.struck = r.r.still_t + Config().utility.rest_hit_s + 0.5
    r.on()
    assert ended(r, "hit") and r.r.barred == {0}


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


@pytest.mark.parametrize("told", [False, True])
def test_an_attack_key_down_at_a_pause_is_not_believed_held_after_it(told):
    """Every key comes up on looks with no brain step (the user's keyboard, a lost camera), or is `told` after the pause with its own, earlier time (the lost
    focus). Believed down still, the key threw at every swing's end: casts nobody made, none with an MP step - "out of stars", the hunt stopped."""
    r = Rig().tick(n=5)
    f = r.b.situation.f
    assert f.holds
    r.tick(keys=[f.attack_key])
    assert len(r.b.situation.casts) == 1
    up = {"t": r.t + 0.03, "key": f.attack_key, "down": False}
    r.b.reset()
    casts = []
    for k in range(60):
        r.tick(dt=0.05 if k else 5.0, keys=[up] if told and not k else ())
        casts += r.b.situation.casts
        assert r.stop is None, (r.stop, casts)
    assert casts == [] and not r.b.situation.held
    r.tick(keys=[f.attack_key])                                         # the next press is a cast like any other
    assert len(r.b.situation.casts) == 1
    r.b.reset()                                                         # a look or two without the camera: the swing goes on, and a key-down in it throws nothing
    r.tick(n=2)
    r.tick(keys=[f.attack_key])
    assert r.b.situation.casts == () and r.b.situation.held == {f.attack_key}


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


def test_at_the_limit_with_our_tag_hidden_for_good_the_hunt_ends_two_minutes_later():
    """Nothing is chosen while nobody knows where we are: the bot stood in the game until somebody came."""
    for looks in (0, 200, 4060):                                        # never seen; hidden long before the limit; hidden two seconds before it
        r = Rig()
        r.r.limit_at(205.0)
        r.tick(mobs=[(1, 1, 700)], n=max(looks, 1), seen=looks > 0)
        hold = 205.0 + Config().utility.limit_camera_s
        r.tick(seen=False, n=int((hold - 1.0 - r.t) / 0.05))
        assert r.r.last and r.b.planned is None and not r.asked, looks
        r.tick(seen=False, n=40)
        assert r.b.planned and "name tag" in r.b.planned and r.stop is None, looks


def test_the_tag_seen_once_begins_the_two_minutes_anew_and_a_pause_counts_nowhere():
    hold = Config().utility.limit_camera_s
    r = Rig()
    r.r.limit_at(0.0)
    r.tick(mobs=[(1, 1, 700)])
    r.tick(seen=False, dt=0.5, n=int(2 * (hold - 5)))
    r.tick(mobs=[(1, 1, 700)])
    r.tick(seen=False, dt=0.5, n=int(2 * (hold - 5)))
    assert r.b.planned is None
    r.b.reset()                                                         # the user plays, the tag still hidden after it
    r.tick(seen=False, dt=400.0)
    r.tick(seen=False, dt=0.5, n=8)
    assert r.b.planned is None
    r.tick(seen=False, dt=0.5, n=4)
    assert r.b.planned


def test_our_tag_lost_in_the_air_on_the_way_to_the_last_rest_does_not_hold_the_hunt_for_good():
    r = Rig()
    r.r.limit_at(0.0)
    r.go()
    r.asked[-1].free = False                                            # "in the air" is only where we were last seen: the way cannot be left
    r.tick(seen=False, place="air", y=560.0, dt=0.5, n=int(2 * (Config().utility.limit_camera_s - 1)))
    assert r.r.state == "way" and r.b.planned is None
    r.tick(seen=False, place="air", y=560.0, dt=0.5, n=4)
    assert r.b.planned and not r.r.active


# ---- the way: the mover's (brain/utility/mover.py), to a height on a rope, still, no key down --------------------------------------------------------------
from functools import lru_cache                                             # noqa: E402


@lru_cache
def the_map():
    return made(FLOORS, ROPES, SPAWNS)


class Climber:
    """Our body hanging at `y0` with the key that caught the rope still down, and a way to `target` on it; the body, the late picture and the Motor with the
    user's hands: tests/mover_world.py."""

    def __init__(self, target, y0, catch="up", late=0.067, seed=1, blind=(), who="Neuralz"):
        from mover_world import World
        w = self.w = World(the_map(), who, late=late, seed=seed)
        w.put(-1, y0)
        if catch:
            w.motor.hold({catch})
            w.advance(0.06)
        w.hide = list(blind)
        w.go(-1, target, still=True)

    def run(self, secs=8.0):
        self.w.run(secs)
        self.w.advance(self.w.now + 1.0)
        return self

    @property
    def climbs(self):
        return [r for t, r, d, _ in self.w.sent if d and r in ("up", "down")]


@pytest.mark.parametrize("late, who", [(0.0, "Neuralz"), (0.067, "Neuralz"), (0.067, "recorded/Beeperz-2026-12-10"), (0.11, "Neuralz")])
@pytest.mark.parametrize("target, y0, catch", [(420.0, 520.0, "up"), (500.0, 420.0, "up"), (500.0, 365.0, "down"), (377.0, 540.0, "up"),
                                               (450.0, 380.0, "")])
def test_the_climb_ends_still_within_a_few_px_of_the_height_no_key_down(late, who, target, y0, catch):
    c = Climber(target, y0, catch, late, who=who).run()
    assert c.w.m.status == "done" and not c.w.motor.held() and abs(c.w.b.y - target) <= 6.0, (c.w.b.y, c.w.sent)
    assert len(c.climbs) <= 2                                               # the key that caught the rope, and one climb


def test_a_climb_that_forgets_the_delay_ends_far_off():
    """What the row above guards: the same with the picture believed to be of now."""
    c = Climber(420.0, 520.0, "up", 0.11)
    now, m = c.w.motor.clock, c.w.m
    front = m._front

    def blind(s, h):
        b = front(s, h)
        b.y = float(s.y)
        return b
    m._front = blind
    m._settle = lambda s, h, f, loose: m._hold(h, ("up",) if f.y > m.pos else ())
    c.w.run(3.0)
    c.w.advance(now() + 1.0)
    assert abs(c.w.b.y - 420.0) > 10.0


def test_our_tag_hidden_on_the_rope_the_climb_goes_on_by_its_own_keys():
    c = Climber(420.0, 540.0, "up", blind=((0.2, 1.1),)).run()
    assert c.w.m.status == "done" and abs(c.w.b.y - 420.0) <= 8.0


def test_caught_near_the_height_it_does_not_climb_at_all():
    c = Climber(458.0, 460.0, "").run()
    assert c.w.m.status == "done" and c.climbs == []


def test_a_look_that_reads_us_off_the_rope_never_ends_the_climb():
    """Its height is an old one: a rest began still 19 px under where it was asked to, out of its piece (the simulator, Line 1, seed 13)."""
    c = Climber(458.0, 460.0, "")
    real = c.w.situation

    def off(t):
        s = real(t)
        s.place, s.node, s.y = "air", 0, s.y + 270 * t
        return s
    c.w.situation = off
    c.w.run(0.3)
    assert c.w.m.status == "run"


def test_from_the_floor_to_a_height_on_a_rope_and_still():
    for seed in range(6):
        c = Climber(430.0, 500.0, "", seed=seed)
        c.w.put(1, 600.0).rest(0.2).go(-1, 430.0, still=True)
        c.run(20.0)
        w = c.w
        assert w.m.status == "done" and w.b.node == -1 and abs(w.b.y - 430.0) <= 7.0 and not w.motor.held() and w.log == [], (seed, w.b.y, w.log)


def test_a_rope_not_caught_is_a_try_told_by_its_link():
    c = Climber(430.0, 500.0, "")
    c.w.put(1, 600.0).rest(0.2)
    c.w.lose("jump")
    c.w.go(-1, 430.0, still=True)
    c.run(20.0)
    assert c.w.m.status == "done" and [(k.dst, "failed" in what) for _, _, k, what in c.w.log] == [(-1, True)]


def test_the_goals_own_way_is_the_movers_and_its_failed_moves_are_tries():
    r = Rig(stand=False).owe()
    for _ in range(60):
        if r.r.active:
            break
        r.tick()
    from neuro.brain.utility.mover import Mover
    h = r.r.hang
    p = r.r.places[r.r.at]
    assert isinstance(h, Mover) and h.still and (h.node, h.pos) == (p.node, h.pos) and p.lo < h.pos < p.hi
    link = SimpleNamespace(kind="grab", src=1, dst=p.node)
    h._news = [(link, "failed: no take-off"), (SimpleNamespace(kind="jump", src=1, dst=2), "elsewhere: on 1")]
    r.tick()
    assert r.r.tries == 1 and any("grab 1>" in x for x in r.log)


def test_the_goal_draws_nothing_from_the_hunts_own_random_numbers():
    a, b = on(5), on(5)
    r = Rig(hz=a)
    Rig(hz=b, rest=False)
    assert a.rng.getstate() == b.rng.getstate()
    assert isinstance(r.r, Rest) and r.r.hz is not a
    quiet = dataclasses.replace(STYLE, rest=None)
    cfg, reg = Config(), r.reg
    assert Utility(cfg, reg, profile.load("Neuralz"), quiet, off(), 1, r.g).rest is None
