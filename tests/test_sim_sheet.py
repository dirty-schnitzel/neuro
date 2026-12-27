"""The simulator's character (neuro/sim/sheet.py; PLAN-simulator step 4): what he does and takes is calculated from his level, points, gear, stars and skills. Held against the numbers read
off the recordings (neuro/sim/data/sim_seen.json: 7,180 stars, 1,371 touches; tools/sim/s4_gate.py says how they were put together and what was chosen on them; neuro/sim/exam.py holds the two side
by side), against the formulas worked by hand, and against itself: a change moves what it should and nothing else."""
import json
import math
import random
import sys
from pathlib import Path

import pytest

from neuro import profile
from neuro.sim import rules as R
from neuro.sim.exam import our_hits, their_hits
from neuro.sim.settings import Character, Factors, Mobs, Settings
from neuro.sim.sheet import Refused, Sheet, changed
from neuro.sim.world import World

REPO = Path(__file__).resolve().parents[1]
sys.path.append(str(REPO / "tools" / "sim"))

HG2, LINE1, ANT4 = 10001011, 10003061, 10005063
BUBBLING, STUMP, RUDOLPH = 14, 6, 900003


# ---- against the recordings (gate (a) and (b)) ------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def a():
    return our_hits()


@pytest.fixture(scope="module")
def b():
    return their_hits()


def test_the_mean_hit_is_the_recorded_one_within_4_percent(a):
    q = [r for r in a["hits"] if r[2] >= 50]
    assert len(q) == 17 and sum(r[2] for r in a["hits"]) > 6500
    assert [r for r in q if abs(r[5]) > 0.04] == []
    assert sum(r[2] for r in q if abs(r[5]) <= 0.02) > 0.9 * sum(r[2] for r in q)                                    # (and nine in ten of the stars within 2 %)


def test_no_recorded_hit_is_far_outside_the_least_and_the_most(a):
    for name, kind, n, _, _, _, (lo, hi), (least, most) in a["hits"]:
        assert least - 1 - 0.02 * least <= lo and hi <= most + 1 + 0.02 * most, (name, kind)


def test_the_criticals_share_is_inside_the_recorded_interval(a):
    assert set(a["critical"]) == {"Beeperz", "JenkinsJob2", "Neuralz"}
    for who, (seen, n, (lo, hi), calculated) in a["critical"].items():
        assert lo <= calculated <= hi and n > 500, who


def test_the_casts_a_kill_are_the_recorded_ones_within_10_percent(a):
    q = [r for r in a["casts"] if r[2] >= 30]
    assert len(q) == 12 and [r for r in q if abs(r[5]) > 0.10] == []


def test_what_a_mobs_hit_takes_is_inside_the_calculated_least_and_most(b):
    n, bad = sum(q[2] for q in b["damage"]), sum(q[3] for q in b["damage"])
    assert (n, len(b["damage"])) == (508, 23) and bad <= 0.02 * n


def test_the_chance_that_a_touch_hits_is_inside_the_recorded_interval_but_for_one_pair(b):
    q = [c for c in b["chance"] if c[2] >= 30]
    assert len(q) >= 10 and sum(not c[6] for c in q) <= 1


def test_hp_and_mp_at_the_five_recorded_levels(b):
    assert len(b["most"]) == 5 and all((hp, mp) == tuple(hud) for hp, mp, hud in b["most"].values())


# ---- the formulas, by hand --------------------------------------------------------------------------------------------------
def test_the_stats_window_of_beeperz_is_the_one_the_user_reads():
    s = Sheet("Beeperz").stats
    assert (s.str, s.dex, s.int, s.luk) == (4, 30 + 2, 4, 152 + 9) and (s.critical, s.critical_x) == (pytest.approx(0.07), 1.2)


def test_a_star_by_hand():
    """Lucky Seven 20 (130 %), claw 13 + Wolbi 17, LUK 161, STR 4 + DEX 32 + 2 x 11: at the least 39 x (0.8 + (0.5 x 3 x 161 + 58) / 100), at the most 39 x (1 + (3 x 161 + 58) / 100)."""
    class Least(random.Random):
        end = 0.0

        def uniform(self, a, b):
            return b if self.end else a

        def random(self):
            return 0.999
    s, r = Sheet("Beeperz"), Least()
    assert s.blows(BUBBLING, s.stars[0], r) == ((R.whole(39 * 3.795 / 1.2), False),) * 2 == ((123, False),) * 2
    r.end = 1.0
    assert s.blows(BUBBLING, s.stars[0], r)[0] == (R.whole(39 * 6.41 / 1.2), False) == (208, False)
    r.random = lambda: 0.0
    assert s.blows(BUBBLING, s.stars[0], r)[0] == (250, True)                                                         # x 1.2 before it is made whole


def test_the_two_stars_of_a_cast_draw_apart():
    s, r = Sheet("Neuralz"), random.Random(3)
    v = [s.blows(STUMP, s.stars[0], r) for _ in range(4000)]
    first, second = ([q[k][0] for q in v] for k in (0, 1))
    m1, m2 = (sum(q) / len(q) for q in (first, second))
    cov = sum((x - m1) * (y - m2) for x, y in zip(first, second)) / len(v)
    var = sum((x - m1) ** 2 for x in first) / len(v)
    assert abs(m1 / m2 - 1) < 0.02 and abs(cov / var) < 0.05 and var > 9
    assert abs(sum(c for q in v for _, c in q) / (2 * len(v)) - 0.05) < 0.01


def test_a_mob_with_fixed_damage_takes_that_from_every_star():
    """The Delinquent Rudolph: 25 a star on the footage of 2026-12 (PLAN-simulator, evidence N)."""
    for who in ("Beeperz", "JenkinsJob2"):
        s = Sheet(who)
        assert {s.blows(RUDOLPH, s.stars[0], random.Random(k)) for k in range(30)} == {((25, False), (25, False))}


def test_our_stars_miss_a_mob_too_far_above_us():
    s = Sheet("Neuralz")
    assert s.against(BUBBLING).lands == 1.0                                                                           # (Level 15)
    q = [R.star_hits(40, 12.0, under, 15) for under in (0, 5, 10, 20)]
    assert q == sorted(q, reverse=True) and q[0] == 1.0 and 0 < q[2] < q[1] < 1
    # by hand: 40 x 100 / 455 = 8.79 of accuracy against 12: f = 0.15 + 0.2 / (1 + e^(-3.21 / 12)) = 0.263, q = 1.365 > 1 + f; against 9: f = 0.2509, (1.2509 - 1.0238) / 0.5017
    assert q[3] == 0.0 and R.star_hits(40, 9.0, 20, 15) == pytest.approx(0.4526, abs=0.0005)
    assert 0 < R.star_hits(40, 16.0, 0, 15) < 1 and R.star_hits(110, 18.0, 0, 15) == 1.0                              # (25 of accuracy over it: always)
    import copy
    t = copy.copy(s)
    t._against = {STUMP: s.against(STUMP)._replace(lands=0.25)}
    v = [n for k in range(2000) for n, _ in t.blows(STUMP, t.stars[0], random.Random(k))]
    assert 0.70 < sum(n is None for n in v) / len(v) < 0.80


def test_a_level_gap_weakens_us():
    assert [round(R.weakens(0, g), 4) for g in (-5, 0, 2, 9, 10, 20)] == [1.0, 1.0, 0.9804, 0.7117, 0.6667, 0.5]
    assert R.weakens(20, 0) == pytest.approx(1 / 1.2)


def test_what_a_touch_takes_by_hand():
    """Beeperz at 34 (110 defence) by a Bubbling (61): raw 73.2 .. 85.4, x (1 - 110 / (410 + 2 raw)) - (4.4 + 3.4)."""
    s = Sheet("Beeperz")
    q = s.against(BUBBLING)
    assert s.stats.defence == 110 and [R.touch_damage(q.attack, 110, 34, u) for u in (0.0, 1.0)] == [50, 61]
    assert R.touch_damage(1, 500, 34, 0.5) == 1                                                                       # never nothing


def test_the_chance_of_a_touch_at_its_ends():
    assert R.touch_chance(200, 5, 0) == 1.0
    assert 0.08 < R.touch_chance(1, 200, 30) < 0.11 and 0.08 < R.touch_chance(0, 200, 0) < 0.11                       # it never sinks under 8 % and a bit


# ---- the user's rule for the points -----------------------------------------------------------------------------------------
def test_a_level_moves_the_points_by_the_users_rule():
    """DEX once in five levels to the level, STR and INT 4, the rest LUK; the four add up to 20 + 5 x level."""
    assert [R.points(v) for v in (13, 14, 15, 34, 35)] == [(4, 10, 4, 67), (4, 10, 4, 72), (4, 15, 4, 72), (4, 30, 4, 152), (4, 35, 4, 152)]
    s = Sheet("Neuralz", {"level": 34})
    assert tuple(s.prof.points) == (4, 30, 4, 152) and (s.hp, s.mp) == (194 + 22 * 24 + 250, 113 + 17 * 24 + 250)     # (still a Thief of the first job)
    t = Sheet("Neuralz", {"level": 34, "points": {"str": 4, "dex": 60, "int": 4, "luk": 122}})
    assert tuple(t.prof.points) == (4, 60, 4, 122) and not [m for m in t.marks if "points" in m]
    assert [m for m in Sheet("Neuralz", {"points": {"str": 4, "dex": 60, "int": 4, "luk": 122}}).marks if "add up to 190" in m]
    for who in ("Beeperz", "Neuralz", "JenkinsJob2"):                       # the files follow it themselves
        p = profile.load(who)
        assert tuple(p.points) == R.points(p.level)


# ---- (d) a change moves what it should and nothing else ---------------------------------------------------------------------
def about(s: Sheet) -> dict:
    """Everything a sheet says, in parts."""
    q, n = s.against(BUBBLING), s.now()
    r = random.Random(1)
    hit = sum(v for _ in range(3000) for v, _ in s.blows(BUBBLING, s.stars[0], r)) / 6000
    return {"hit": round(hit), "critical": s.stats.critical, "lands": q.lands, "accuracy": s.stats.accuracy, "avoid": round(q.touch, 6), "defence": s.stats.defence, "level": s.stats.level, "hp": s.hp,
            "mp": s.mp, "swing": n.swing, "reach": n.band[1], "walk": n.walk, "jump": n.jump, "cost": s.cost, "potions": s.potions, "mob": s.mob_hp(BUBBLING), "attack": s.stars[0].attack}


def moved(who: str, changes: dict) -> set:
    a, b = about(Sheet(who)), about(Sheet(who, changes))
    return {k for k in a if a[k] != b[k]}


@pytest.mark.parametrize("who, changes, moves", [
    ("Beeperz", {}, set()),
    ("Beeperz", {"points": {"str": 4, "dex": 30, "int": 4, "luk": 182}}, {"hit", "avoid", "accuracy"}),
    ("Beeperz", {"weapon": "Meba"}, {"hit", "attack", "swing"}),                                                     # 19 attack, a tier faster
    ("Beeperz", {"gear": {"weapon": {"incWAT": 20}}}, {"hit", "attack"}),                                            # his own claw, scrolled
    ("Beeperz", {"stars": ["Subi Throwing Stars"]}, {"hit", "attack"}),
    ("Beeperz", {"level": 35}, {"hit", "avoid", "accuracy", "level", "hp", "mp"}),
    ("Beeperz", {"level": 30}, {"hit", "avoid", "accuracy", "level", "hp", "mp"}),
    ("Beeperz", {"skills": {"Lucky Seven": 10}}, {"hit", "cost"}),
    ("Beeperz", {"skills": {"Claw Mastery": 20}}, {"hit"}),
    ("Beeperz", {"skills": {"Critical Throw": 30}}, {"hit", "critical"}),
    ("Beeperz", {"skills": {"Keen Eyes": 1}}, {"reach"}),
    ("Beeperz", {"skills": {"Nimble Body": 3}}, {"avoid", "accuracy"}),
    ("Beeperz", {"potions": {"hp": "White Potion"}}, {"potions"}),
    ("Beeperz", {"gear": {"worn": ["Dark Guise", "Dark Nightshift", "Dark Sneak Pants", "Red Enamel Boots"]}}, {"hit", "avoid", "critical", "defence"}),                   # no Steel Sylvia
    ("Beeperz", {"gear": {"worn": ["Dark Guise", "Dark Sneak Pants", "Red Enamel Boots", "Steel Sylvia"]}}, {"hit", "defence", "hp"}),                                   # no Dark Nightshift (1 LUK: no whole point of avoid)
])
def test_a_change_moves_what_it_should_and_nothing_else(who, changes, moves):
    assert moved(who, changes) == moves


def test_which_way_a_change_moves_it():
    q = lambda **c: about(Sheet("Beeperz", c))                                                                       # noqa: E731
    now = q()
    more = q(points={"str": 4, "dex": 30, "int": 4, "luk": 182})
    assert more["hit"] > now["hit"] and more["avoid"] < now["avoid"]
    assert q(weapon="Meba")["attack"] == now["attack"] + 6 and q(weapon="Meba")["swing"] < now["swing"]
    assert q(stars=["Subi Throwing Stars"])["attack"] == now["attack"] - 2 and q(stars=["Ilbi Throwing Stars"])["hit"] > now["hit"]
    up = q(level=35)
    assert (up["hp"], up["mp"]) == (now["hp"] + 22, now["mp"] + 17)
    assert q(gear={"weapon": {"incWAT": 20}})["attack"] == now["attack"] + 7


def test_another_claw_does_not_keep_the_scrolls_of_the_one_before():
    import dataclasses
    p = dataclasses.replace(profile.load("Beeperz"), weapon_changed=(("incWAT", 20),))
    assert changed(p, {"weapon": "Meba"}).weapon_changed == () and changed(p, {"level": 40}).weapon_changed == (("incWAT", 20),)
    assert changed(p, {"weapon": "Meba", "gear": {"weapon": {"incWAT": 23}}}).weapon_changed == (("incWAT", 23),)


def test_a_gear_that_is_fast_moves_our_speed_by_its_own_and_the_file_is_left_alone():
    from neuro.gamedata import load_equips
    fast = next(v for v in load_equips()["equips"].values() if v["slot"] == "Shoes" and v.get("incSpeed") and v.get("incJump") and v["name"])
    p, before = profile.path_of("Neuralz"), profile.path_of("Neuralz").read_bytes()
    s = Sheet("Neuralz", {"gear": {"worn": ["Undershirt", "Blue Jean Shorts", fast["name"]]}})
    assert (s.prof.speed, s.prof.jump) == (100 + fast["incSpeed"], 100 + fast["incJump"]) and s.now().walk > Sheet("Neuralz").now().walk
    assert p.read_bytes() == before and Sheet("Neuralz").prof.speed == 100


# ---- what is refused, what is only marked -----------------------------------------------------------------------------------
@pytest.mark.parametrize("changes, says", [({"levl": 20}, "levl"), ({"level": 5}, "level"), ({"level": True}, "level"), ({"points": {"str": 4}}, "luk"), ({"weapon": "Mebo"}, "Meba"),
                                           ({"weapon": "Mithril Pole Arm"}, "melee is not built"), ({"gear": {"worn": ["Dark Guize"]}}, "Dark Guise"), ({"gear": {"hat": 1}}, "hat"),
                                           ({"gear": {"worn": ["Dark Guise", "Brown Skullcap"]}}, "two for one slot"), ({"stars": ["Wolbi"]}, "Wolbi Throwing Stars"), ({"stars": []}, "stars"),
                                           ({"stars": [["Subi Throwing Stars", -1]]}, "how many"), ({"skills": {"Power Strike": 1}}, "no skill of this job"), ({"skills": {"Lucky Seven": 21}}, "0 to 20"),
                                           ({"skills": {"Haste": 1}}, "no skill of this job"), ({"skills": {"Dark Sight": 1}}, "no key"), ({"potions": {"mp:2": "Lemon"}}, "mp:2"), ({"potions": {"hp": "Lemonade"}}, "Lemon")])
def test_a_change_that_cannot_be_is_refused_with_the_reason(changes, says):
    with pytest.raises(Refused, match=says):
        Sheet("Neuralz", changes)


def test_a_character_whose_file_does_not_say_what_he_wears_is_refused_and_can_be_told():
    with pytest.raises(Refused, match="stars.*NOT FOUND"):
        Sheet("recorded/JenkinsJob2-2026-12-11")
    assert Sheet("recorded/JenkinsJob2-2026-12-11", {"stars": ["Subi Throwing Stars"]}).stars[0].attack == 25


def test_one_whose_file_does_not_say_his_gear_is_refused_too(monkeypatch):
    import dataclasses
    p = dataclasses.replace(profile.load("Neuralz"), gear=None)
    monkeypatch.setattr(profile, "load", lambda name: p)
    with pytest.raises(Refused, match="gear"):
        Sheet("Neuralz")


def test_neuralz_of_the_first_recording_wears_and_drinks_what_the_user_said():
    """The user, 2026-12-26: "Wore the same gear, potions HP should be Red Potion, mp Blue Potion"."""
    first, later = Sheet("recorded/Neuralz-2026-12-19"), Sheet("recorded/Neuralz-2026-12-22")
    assert [n for n, _, _ in first.worn] == [n for n, _, _ in later.worn] and len(first.worn) == 5
    assert {k: (q.name, q.hp, q.mp) for k, q in first.potions.items()} == {"hp": ("Red Potion", 100, 0), "mp": ("Blue Potion", 0, 200)}


def test_what_he_cannot_wear_yet_is_marked_and_worn():
    s = Sheet("Neuralz", {"weapon": "Meba", "gear": {"worn": ["Dark Guise"]}})
    assert s.stars[0].attack == 19 + 15 and [m for m in s.marks if m.startswith("Meba") and "Level 25" in m] and [m for m in s.marks if m.startswith("Dark Guise")]
    assert Sheet("Beeperz").marks == []


def test_a_passive_nobody_wrote_down_has_the_level_his_other_skills_ask_for():
    """Keen Eyes asks for Nimble Body 3 (the client's files): Neuralz has it at the least."""
    s = Sheet("Neuralz")
    assert [m for m in s.marks if m.startswith("Nimble Body") and "3 is" in m] and s.stats.evasion == 72 // 3 + 15 // 6 + 5 + 3


# ---- in the world -----------------------------------------------------------------------------------------------------------
def world(who="Neuralz", map_id=HG2, changes=None, **kw) -> World:
    return World(Settings(map_id, Character(who, changes or {}), **kw))


def told(w, what) -> list:
    return [e for e in w.events if e.what == what]


def still(w, dx=150.0):
    """One mob left, standing `dx` px from us on our floor; -> it."""
    from neuro.sim import world as W
    m = next(iter(w.mobs.values()))
    w.mobs, w.live, w.fill = {m.id: m}, 1, 0                                 # (nobody comes after it)
    f = w.map.terrain.floors[w.node]
    m.node, m.floor, m.lo, m.hi = w.node, f, f.left + 20, f.right - 20
    m.x, m.since, m.v, m.phase, m.way, m.until, m.walk_until = w.body.x + dx, w.t, 0.0, W.WALK, 0, 1e9, 1e9
    w.safe_until = 1e9
    return m


def test_a_mob_has_its_kinds_hp_and_a_world_is_the_sheets():
    w = world("Beeperz", LINE1, mobs=Mobs(Factors(hp=1.5)))
    assert {(m.kind.id, m.hp) for m in w.mobs.values()} == {(BUBBLING, round(259 * 1.5))}
    u = w.us()
    assert (u.hp_max, u.mp_max, u.potions) == (1232, 1021, {"hp": 200, "mp": 200, "mp:2": 200})


def test_a_mob_falls_when_the_sum_reaches_its_hp_at_the_second_star():
    """Also when the first was enough (PLAN-simulator, evidence N): the number of the second is drawn over it."""
    enough = more = 0
    for seed in range(40):
        w = world(seed=seed)
        m = still(w)
        for k in range(8):
            w.key(1.0 + k, "attack", True), w.key(1.05 + k, "attack", False)
            m.x, m.since = w.body.x + 150.0, w.t
        w.run(12.0)
        by: dict = {}
        for s in told(w, "star"):
            by.setdefault(s.cast, []).append(s)
        (k,) = told(w, "kill")
        q = [n for c in by.values() for n in c]
        assert sum(s.number for s in q) >= m.hp_max > sum(s.number for s in q if s.cast != k.cast) and k.casts == len(by) and all(len(c) == 2 for c in by.values())
        last = by[k.cast]
        assert k.t == last[1].t > last[0].t
        enough += sum(s.number for s in q[:-1]) >= m.hp_max
        more += len(by) > 1
        hits = told(w, "hit")
        assert len(hits) == len(by)                                                                                   # (each cast throws it back once)
    assert enough and more


def test_a_punch_is_the_claws_alone():
    """docs/game_rules.md F4; the numbers read off 25 punches of JenkinsJob2 at level 14 (tools/sim/s5_punch.py): each one the rule can give, their mean within 3 % of it."""
    from s5_punch import KINDS, SEEN
    s, r = Sheet("recorded/JenkinsJob2-2026-12-12", {"stars": ["Subi Throwing Stars"]}), random.Random(1)
    seen = calculated = 0.0
    for name, numbers in SEEN.items():
        v = [n for n, critical in (s.punch(KINDS[name], r) for _ in range(20000)) if not critical]
        assert set(numbers) <= set(v)
        seen, calculated = seen + sum(numbers), calculated + len(numbers) * sum(v) / len(v)
    assert seen / calculated == pytest.approx(1.0, abs=0.03)
    more = Sheet("recorded/JenkinsJob2-2026-12-12", {"stars": ["Wolbi Throwing Stars"]})
    assert more.punch(KINDS["Stump"], random.Random(5)) == s.punch(KINDS["Stump"], random.Random(5))                         # (the stars worn change nothing)
    assert max(n for n, _ in (Sheet("Beeperz").punch(KINDS["Stump"], r) for _ in range(500))) > 15


def test_the_picture_has_the_numbers_and_the_criticals():
    w = world("Beeperz", LINE1, seed=3)
    m = still(w)
    seen = set()
    for k in range(60):
        m.hp = m.hp_max = 10 ** 6                                                 # (one cast would kill it)
        m.x, m.since = w.body.x + 150.0, w.t
        w.key(w.t + 0.1, "attack", True), w.key(w.t + 0.05, "attack", False)       # (`w.t` has gone on to the first key)
        w.run(w.t + 1.0)
    assert len(told(w, "star")) == 120
    for s in told(w, "star"):
        seen.add(s.critical)
        assert (147 <= s.number <= 250) if s.critical else (123 <= s.number <= 208)
    assert seen == {False, True}


def test_the_stacks_of_stars_are_thrown_in_their_order():
    w = world("Beeperz", LINE1, {"stars": [["Subi Throwing Stars", 6], ["Ilbi Throwing Stars", 4], "Wolbi Throwing Stars"], "skills": {"Claw Mastery": 0}}, fill=0)
    for k in range(8):
        w.key(1.0 + k, "attack", True), w.key(1.05 + k, "attack", False)
    w.run(12.0)
    assert [e.star for e in told(w, "release")] == [2070000] * 3 + [2070006] * 2 + [2070001] * 3
    w.reset(1)
    assert (w.stack, w.thrown) == (0, 0)


def test_the_number_of_potions_is_the_settings():
    w = world(changes={"potions": {"hp": ["White Potion", 2]}}, fill=0)
    w.hp = 1
    for k in range(4):
        w.key(1.0 + k, "hp", True), w.key(1.1 + k, "hp", False)
    w.run(6.0)
    assert len(told(w, "drink")) == 2 and told(w, "drink")[0].hp == 500 and w.us().potions["hp"] == 0


def test_a_run_with_changes_goes_into_its_file_and_comes_back(tmp_path):
    changes = {"level": 20, "stars": [["Subi Throwing Stars", 100], "Wolbi Throwing Stars"], "skills": {"Lucky Seven": 12}, "gear": {"worn": ["Undershirt"], "weapon": {"incWAT": 12}}}
    s = Settings(HG2, Character("Neuralz", changes), seed=5)
    s.save(tmp_path / "s.json")
    a, b = World(s), World(Settings.load(tmp_path / "s.json"))
    for w in (a, b):
        w.run(20.0)
    assert a.events == b.events and a.sheet.stats == b.sheet.stats and [x for x in s.changed() if x.startswith("character.level: 20")]


# ---- the rules it had, for the gates' tools ---------------------------------------------------------------------------------
def test_the_stand_in_has_todays_rules_and_a_half_of_them_on_request():
    from old_rules import Old
    from arena_floors import Floors
    r = random.Random(1)
    s, f = Old("Neuralz"), Floors("Neuralz", map_id=ANT4)
    for k in {m["kind"] for m in f.mobs} - set(f.blows):                    # a kind on no recording: what its HP ask for
        assert s.mob_hp(k, 1.0, lambda: r) == f._hits(k)
    assert {s.mob_hp(13, 1.0, lambda: r) for _ in range(300)} == {2, 3} and s.mob_hp(3, 2.0, lambda: r) == 2 and (s.hp, s.mp) == (532, 422)
    v = [s.blows(3, None, r) for _ in range(4000)]
    assert set(v) == {((1, False), (0, False)), ((None, False),) * 2} and 0.015 < v.count(((None, False),) * 2) / len(v) < 0.04
    assert {s.touch(STUMP, r) for _ in range(200)} == {None, round(1.15 * s.against(STUMP).attack)}
    d, t = Old("Neuralz", damage=False), Old("Neuralz", touches=False)
    assert d.mob_hp(STUMP, 1.0, lambda: r) == 80 or d.mob_hp(STUMP) == Sheet("Neuralz").mob_hp(STUMP)
    assert (d.hp, t.hp) == (532, 554) and t.mob_hp(3, 1.0, lambda: r) == 1 and math.isclose(t.against(STUMP).touch, Sheet("Neuralz").against(STUMP).touch)


def test_the_engine_with_the_old_rules_is_the_engine_of_step_3():
    """The events of three runs of 60 s, the keys drawn, taken from the engine before a character was calculated (commit 6c87361), the second star left out: the same to the moment."""
    from old_rules import OldWorld
    from test_sim_world import hand
    old = json.loads((REPO / "tests/data/sim_step3.json").read_text(encoding="utf-8"))
    for name, events in old.items():
        map_id, who, seed = name.split("|")
        w = OldWorld(Settings(int(map_id), Character(who), seed=int(seed), mobs=Mobs(hop=False)))
        hand(w, int(seed), 60.0)
        got = [[e.what, round(e.t, 6), e.mob] for e in w.events if e.what in ("birth", "target", "kill", "touch") or e.what == "star" and e.nr == 1]
        assert got == events, name


def test_the_old_rules_keep_their_body_and_their_dying_mobs():
    """tests/arena.py: a mob whose feet are over 20 px above ours touches nobody; one that our stars will kill touches us until it falls."""
    from old_rules import OldWorld
    from test_sim_world import HG2, W, still, told
    for up, touched in ((19.5, True), (20.5, False)):
        w = OldWorld(Settings(HG2, Character("Neuralz"), fill=1))
        m = still(w, 0.0)
        m.phase, m.up = W.HELD, up
        w.run(0.1)
        assert bool(told(w, "touch")) == touched
    w = OldWorld(Settings(HG2, Character("Neuralz"), fill=1))
    m = still(w, 150.0, casts=1)
    w.key(1.0, "attack", True), w.key(1.05, "attack", False)
    w.run(1.1)
    w.run(told(w, "target")[0].lands[0] - 0.02)
    m.x, m.since, m.v, m.phase, m.until, w._near_at = w.body.x, w.t, 0.0, W.HELD, 1e9, 0.0
    w.run(w.t + 0.006)
    assert len(told(w, "touch")) == 1
