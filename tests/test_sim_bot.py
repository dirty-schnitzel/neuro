"""A run of the bot in one call (tests/sim_bot.py), as the gates' tools and the brain's closed-loop tests make it."""
import sys
from collections import Counter
from pathlib import Path

import pytest

import sim_bot as bot
from neuro.sim.settings import Character

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools" / "brain"))
HG2, LINE1, ANT4 = 10001011, 10003061, 10005063


def test_the_two_marks_are_neighbours_of_the_maps_own_geometry():
    assert [set(bot.two_marks(m)) for m in (HG2, LINE1, ANT4)] == [{16, 58}, {244, 273}, {16, 235}]


def test_the_final_state_is_the_reference_at_the_caps_and_nothing_else():
    a, b = (bot.hunt(who, HG2) for who in ("the reference", "the final state"))
    assert (a.reg["us.speed"], a.reg["us.jump"]) == (110, 101) and (b.reg["us.speed"], b.reg["us.jump"]) == (140, 120)
    assert all(a.reg[n] == b.reg[n] for n in ("us.swing_s", "us.throw_px", "us.throw_band", "us.weapon_class", "profile.level"))
    assert a.world.sheet.stats == b.world.sheet.stats and (a.hp_max, a.mp_max) == (b.hp_max, b.mp_max)
    assert bot.final_profile().speed == bot.character("the final state").changes["gear"]["worn"][3]["incSpeed"] + 100


def test_a_name_is_one_of_the_four_or_a_profiles_and_the_options_reach_the_run():
    r = bot.hunt("Beeperz", LINE1, seed=7, marks={244, 273}, drops=60.0, fill=9, live_buffs=True, likeness=0.5, tune={"utility.walk_on": False})
    s = r.settings
    assert (s.seed, s.fill, r.cap, s.start, s.drops.seconds) == (7, 9, 9, 244, 60.0) and set(s.drops.floors) >= {244, 273} and s.character.buffs == []
    assert r.player.buffs is not None and r.cfg.utility.walk_on is False and r.player.options.likeness == 0.5 and r.player.marks == {244, 273}
    assert bot.character("the reference").buffs == list(bot.BOTH) and bot.character(Character("Neuralz", {"level": 20})).changes == {"level": 20}


def test_on_one_floor_all_mobs_are_on_it_and_he_stays():
    r = bot.one_floor("the reference")
    n = len(r.world.map.points)
    assert n == r.cap == len(r.mobs) and {m["node"] for m in r.mobs} == {bot.LONG_FLOOR} and len(bot.map_of(bot.PERION).points) > n
    r.run(90.0)
    assert r.kills > 10 and not any(k.startswith("go: ") for k in r.brain.combat.stats) and {e.node for e in r.world.events if e.what == "cast"} == {bot.LONG_FLOOR}


def test_another_hunter_kills_off_the_marks_out_of_our_picture_and_nothing_of_it_is_ours():
    s = bot.settings("the reference", ANT4, seed=1, marks={194, 231})
    r = bot.with_others(s, 60.0)
    w, home, died = r.world, r.brain.combat.where.home, []
    kill = w._kill

    def seen(m, t, cast):
        (x0, y0, x1, y1), _ = r.picture()
        died.append((cast, home(m.node), x0 <= w.x(m, t) < x1 and y0 <= w.y(m, t) < y1))
        kill(m, t, cast)
    w._kill = seen
    r.run(60.0)
    theirs = [d for d in died if d[0] == 0]
    assert 30 <= len(theirs) <= 110 and all(d == (0, False, False) for d in theirs)
    ours = [e for e in w.events if e.what == "kill"]
    assert len(ours) == r.kills == len(died) - len(theirs) and w.exp == sum(e.exp for e in ours)
    alone = bot.hunt("the reference", ANT4, seed=1, marks={194, 231}).run(60.0)
    births = [Counter(e.what for e in q.world.events)["birth"] for q in (r, alone)]
    assert births[0] > births[1] + 15


def test_casts_at_nothing_leave_out_the_ones_at_a_mob_a_star_in_the_air_kills():
    r = bot.one_floor("the reference").run(150.0)
    air, dry, passed = r.report()["air"], [k for k, c in enumerate(r.casts, 1) if c["target"] is None], r.world.passed
    assert passed and set(passed) < set(dry) and air["passed"] == len(passed) and air["n"] == len(dry) - len(passed) > 0
    assert air["share"] == pytest.approx(air["n"] / len(r.casts), abs=1e-4) and r.measures()["figures"]["casts that hit nothing, %"] == pytest.approx(100 * len(dry) / len(r.casts))


def test_the_one_floor_gate_reads_neither_stuck_nor_the_early_keys_nor_the_waits():
    import arena_gate
    row = {"rhythm": {"all": {"apart": 0.01}}, "air": {"share": 0.1, "habit": 0.1045}, "back": {"off_floor": 0}, "falls": 0, "stuck": 1, "jumps": {"early": 2}, "dead": {"longest": 4.0}}
    assert arena_gate.met(row)
    assert not any(arena_gate.met({**row, **bad}) for bad in ({"falls": 1}, {"air": {"share": 0.11, "habit": 0.1045}}, {"back": {"off_floor": 1}}, {"rhythm": {"all": {"apart": 0.04}}}))


@pytest.mark.parametrize("who", ["the reference", "JenkinsJob2"])
def test_the_same_seed_is_the_same_run_on_one_floor(who):
    assert bot.one_floor(who, seed=3).run(20.0).digest() == bot.one_floor(who, seed=3).run(20.0).digest() != bot.one_floor(who, seed=4).run(20.0).digest()
