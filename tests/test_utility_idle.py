"""brain/utility/idle.py (PLAN-movement V6, step MV-4 part d): what the bot does on its marks with nothing to shoot - the player's own acts, drawn one after
another - and how Combat plays them. The whole in a closed loop: tests/test_arena_floors.py."""
import dataclasses
from collections import Counter

import numpy as np
import pytest

from neuro.brain.utility.idle import EMPTY_S, Idle
from neuro.brain.utility.tiers import Go, Play, Walk
from test_utility import off, on
from test_utility_go import STYLE, Rig
from test_utility_where import APART

ST = STYLE.combat["idle"]
TWO = {1: (0, 1200, 600), 3: (0, 1200, 540)}


class S:
    """A look at us on a floor from 0 to 1,200."""
    floor_lo, floor_hi, place = 0.0, 1200.0, "stand"

    def __init__(self, t, x, reach=400.0, walk=160.0, hop=100.0):
        self.t, self.x = t, x
        self.f = type("F", (), dict(reach=reach, walk_speed=walk, hop_px=hop))


def play(idle, secs, x=600.0, other=None, reach=400.0, hop_ok=lambda side: True):
    """The acts of `secs` with nothing to shoot: [(what, side, from, to, s)], our body a point that walks where it is told; a change takes 2 s."""
    t, out, last = 0.0, [], None
    while t < secs:
        what, arg = idle.step(S(t, x, reach), (lambda: other), hop_ok)
        side = arg if what in ("walk", "hop") else 0
        key = ("pace" if side else what, side, id(idle.act))
        if key != last:
            out.append([key[0], side, x, x, t, t, what == "hop"])
            last = key
        if what == "go":
            t, last = t + 2.0, None
            idle.arrived()
        else:
            dt = 0.6 if what == "hop" else 1 / 30
            t, x = t + dt, x + side * (100.0 if what == "hop" else 160.0 / 30)
        out[-1][3], out[-1][5] = x, t
        out[-1][6] |= what == "hop"
    return out


def many(n=300, secs=8.0, **kw):
    return [play(Idle(STYLE, on(seed), 1.0), secs, **kw) for seed in range(n)]


def test_the_first_acts_and_what_follows_them_are_the_players():
    first, after = Counter(), Counter()
    for v in many(600, other="there"):
        first[v[0][0]] += 1
        after.update((a[0], b[0]) for a, b in zip(v, v[1:-1]))
    want = ST["next"]["start"]
    for k in want:
        assert first[{"change": "go"}.get(k, k)] / 600 == pytest.approx(want[k] / sum(want.values()), abs=0.06), k
    assert after["stand", "stand"] == 0 and after["pace", "stand"] > after["pace", "go"] > 0
    assert after["stand", "pace"] > 5 * after["stand", "go"]


def test_a_leg_is_the_players_in_reaches_and_two_running_turn_round():
    for reach in (400.0, 250.0):
        legs = [abs(b - a) / reach for v in many(300, reach=reach) for w, s, a, b, *_ in v[:-1] if w == "pace"]
        got, want = np.percentile(legs, [10, 50]), np.percentile(np.repeat([r for _, r, _ in ST["legs"]], [int(1000 * w) for *_, w in ST["legs"]]), [10, 50])
        assert got == pytest.approx(want, abs=0.09), reach
    for v in many(200):
        for a, b in zip(v, v[1:]):
            assert not (a[0] == b[0] == "pace") or a[1] == -b[1]


def test_no_leg_comes_nearer_to_the_floors_end_than_the_players_and_most_go_to_the_middle():
    end, to_mid = ST["to_end"] * 400.0, []
    for x in (100.0, 300.0, 900.0, 1130.0):
        for v in many(150, x=x):
            assert all(end - 8 <= b <= 1200 - end + 8 for w, s, a, b, *_ in v if w == "pace" and end < a < 1200 - end)
            if v[0][0] == "pace":
                to_mid.append((600 - x) * v[0][1] > 0)
    assert 0.6 < np.mean(to_mid) < 0.95                         # (near an end there is no room the other way)
    tiny = type("T", (S,), {"floor_hi": 90.0})
    idle = Idle(STYLE, on(1), 1.0)
    assert {idle.step(tiny(k / 30, 45.0), lambda: None, lambda side: True)[0] for k in range(300)} == {"stand"}


def test_a_hop_only_where_it_may_be_made_and_with_room_left_for_it():
    assert any(q[6] for v in many(100) for q in v)
    assert not any(q[6] for v in many(100, hop_ok=lambda side: False) for q in v)


def test_the_dial_and_the_humanizer_turned_off_stand():
    for idle in (Idle(STYLE, on(1), 0.0), Idle(STYLE, off(), 1.0), Idle(dataclasses.replace(STYLE, combat={**STYLE.combat, "idle": None}), on(1), 1.0)):
        assert [q[0] for q in play(idle, 5.0, other="there")] == ["stand"]


def test_a_change_only_where_there_is_another_place():
    assert not any(q[0] == "go" for v in many(200) for q in v)


def test_something_to_do_is_answered_after_the_players_delay():
    got = []
    for seed in range(400):
        idle = Idle(STYLE, on(seed), 1.0)
        idle.step(S(0.0, 600.0), lambda: None, lambda side: True)
        t = 1.0          # (a real stretch: over half a second)
        while idle.holds(t, True):
            t += 1 / 30
        got.append(t - 1.0)
    assert np.percentile(got, [10, 50]) == pytest.approx(np.percentile(ST["answer_s"], [10, 50]), abs=0.12) and max(got) <= max(ST["answer_s"]) + 0.05
    idle = Idle(STYLE, on(3), 1.0)
    idle.step(S(0.0, 600.0), lambda: None, lambda side: True)
    assert idle.holds(1.0, True)
    assert not idle.holds(1.03, False) and idle.answer is None  # it is gone again: the next one is answered anew


def test_a_moment_with_nothing_to_do_is_no_empty_stretch_and_its_end_is_answered_at_once():
    """Roaming, a look or two between two shots has no place chosen yet: the answer's delay was put on the next shot as well - Line 1's kills fell by an eighth
    (the simulator). The player's delays are from stretches of half a second and more."""
    for seed in range(50):
        idle = Idle(STYLE, on(seed), 1.0)
        idle.step(S(1.0, 600.0), lambda: None, lambda side: True)
        assert not idle.holds(1.0 + EMPTY_S - 0.05, True)
        idle.reset()
        idle.step(S(5.0, 600.0), lambda: None, lambda side: True)
        assert idle.holds(5.0 + EMPTY_S + 0.01, True)


# ---- in Combat -----------------------------------------------------------------------------------------------------------
def marks(seed=2, **kw):
    r = Rig(TWO, area=frozenset({1, 3}), **kw)
    r.hz = r.c.hz = r.w.hz = on(seed)
    r.c.idle.hz = r.hz
    return r


def test_on_empty_marks_we_walk_about_change_over_and_stand_and_press_no_attack():
    walks, stands, ways = 0, 0, 0
    for seed in range(12):
        r, x = marks(seed), 500.0
        for _ in range(240):
            r.tick(1, x, vx=150.0 * r.c.walk)
            assert r.does <= {"linger", "go"} and not any(isinstance(a, Play) and a.what != "jump" for a in r.acts)
            if r.c.way is not None:                             # the change: to the other mark, by the mover
                assert r.c.way.node == 3 and r.c.pick.tier == "idle"
                ways += 1
                break
            x += r.c.walk * 5.0
            walks += bool(r.c.walk)
            stands += not r.c.walk
        assert r.c.stats["stuck"] == 0
    assert walks > 100 and stands > 100 and ways >= 4


def test_the_change_goes_on_while_nothing_is_there_and_the_next_act_follows_it():
    r = marks()
    r.tick(1, 500)
    r.c.idle.reset()
    r.c.idle.begin("change", r.s, lambda: r.w.change(r.s))
    for _ in range(4):
        r.tick(1, 500)
    way = r.c.way
    assert way is not None and way.node == 3
    for _ in range(40):                                         # (where to go is asked again and again: no answer changes nothing)
        r.tick(1, 500)
        assert r.c.way is way and [a.way for a in r.acts if isinstance(a, Go)] == [way]
    way.status = "done"
    r.tick(3, 600)
    assert r.c.way is None and r.c.idle.pick is None and r.c.idle.before == "change"


def test_a_mob_ends_it_after_the_answers_delay_and_the_next_empty_stretch_begins_anew():
    r = marks()
    for _ in range(5):
        r.tick(1, 500)
    r.c.idle.reset()
    r.c.idle.begin("stand", r.s, lambda: None)
    r.c.idle.act["until"] = 1e9
    r.tick(1, 500)
    t0, shot = r.t, None
    while shot is None and r.t < t0 + 9:
        r.tick(1, 500, [(1, 1, 700)])
        shot = r.t if any(isinstance(a, Play) for a in r.acts) else None
        assert shot or r.does == {"linger"}
    assert min(ST["answer_s"]) - 0.05 <= shot - t0 <= max(ST["answer_s"]) + 0.1
    assert r.c.idle.act is None and r.c.idle.before == "start"


def test_a_leg_begun_in_a_swing_waits_for_its_end():
    r = marks()
    r.tick(1, 500)
    r.c.idle.reset()
    r.c.idle.begin("pace", r.s, lambda: None)
    r.c.walk, acts = 0, []
    s = dataclasses.replace(r.s, swing_until=r.s.t + 0.2) if dataclasses.is_dataclass(r.s) else r.s
    r.c.take(s, next(o for o in r.c.opts if o.data["do"] == "linger"), acts)
    assert not any(isinstance(a, Walk) and a.side for a in acts)


def test_in_roam_there_are_no_idle_moves():
    r = Rig(APART)
    r.c.idle.hz = r.c.hz = on(1)
    r.w.choose = lambda *a, **kw: None
    for _ in range(90):
        r.tick(1, 500)
        assert r.does == {"linger"} and not r.c.walk and r.c.idle.act is None
    assert r.w.change(r.s) is None
    r = marks()
    r.tick(1, 500)
    p = r.w.change(r.s)
    assert p.node == 3 and p.tier == "idle" and r.w.home(p.node)
    r.w.give_up(p.place, r.t)
    q = r.w.change(r.s)
    assert q is None or q.place != p.place
