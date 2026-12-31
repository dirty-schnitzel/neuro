"""neuro/track/facts.py and measure.py (PLAN-tracker.md step 6): the facts registry - every fact of
docs/state_model.md section 5 with its source, observed beats the rules, a change is a `fact` event, the graph's
edges follow a changed value on the worker - and the live measurers on synthetic play."""
import json
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from neuro import profile
from neuro.config import Config, Nav, Track
from neuro.gamedata import load_skills
from neuro.track import facts as F
from neuro.track.graph import PLACES, Graph
from neuro.track.kinds import kinds
from neuro.track.measure import Hits, MobSpeed, SelfMeasure, plateau

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets" / "mcw"
LINE1 = 10003061
STAND, AIR, ROPE = PLACES.index("stand"), PLACES.index("air"), PLACES.index("rope")


def load(map_id):
    return json.loads((ASSETS / "maps" / str(map_id) / "map.json").read_text(encoding="utf-8"))


def registry(map_id=LINE1, character="JenkinsJob"):
    m = load(map_id)
    g = Graph(m, edges=False)
    f = F.base(Config())
    F.add_profile(f, profile.load(character))
    F.add_map(f, g.map_facts)
    mobs = {s["id"]: json.loads((ASSETS / "mobs" / str(s["id"]) / "mob.json").read_text(encoding="utf-8"))
            for s in m["mobs"]}
    kd = kinds(mobs, [], f)
    return f, kd, g


# state_model.md section 5, row by row: the registry's names for it
SECTION_5 = {
    "us: walk speed": ["us.walk_speed"],
    "us: jump take-off speed, height, sideways speed": ["us.jump_speed", "us.jump_height", "us.jump_vx", "us.jump_reach"],
    "us: climb speed; rope grab, leap and landing numbers": ["us.climb_speed", "us.rope_grab", "us.grab_body",
                                                              "us.rope_leap", "us.leap_drop", "us.leap_land"],
    "us: weapon type, its attack speed": ["us.weapon", "us.attack_speed"],
    "us: reach per stance": ["us.reach"],
    "us: swing length": ["us.swing_s"],
    "us: skills on keys, their numbers": ["key.q", "key.w", "key.e", "skill.Power Strike.numbers", "skill.Rush.numbers",
                                          "profile.skill.Power Strike.level", "key.role.attack"],
    "us: HP / MP max, level, job": ["us.job", "us.level"],
    "us: what a potion gives": ["item.delete.gives", "item.end.gives"],
    "a mob kind": ["mob.{k}.speed", "mob.{k}.jump", "mob.{k}.fly", "mob.{k}.hp", "mob.{k}.level", "mob.{k}.exp",
                   "mob.{k}.touch_damage", "mob.{k}.knockback_at", "mob.{k}.body_box", "mob.{k}.anim_s", "mob.speed_x"],
    "a mob kind: its look-alike poses": ["mob.{k}.alike"],
    "the map": ["map.bounds", "map.spawn_points", "map.portals", "map.town", "map.cloud"],
    "the game": ["game.gravity", "game.fall_cap", "game.drag", "game.walk_force", "game.walk_start_s"],
    "a drop's life, the bob, the fade-in, die1": ["drop.life_s", "drop.bob_period_s", "mob.fade_in_s", "mob.{k}.die_s"],
}


def test_every_fact_of_the_state_model_is_in_the_registry_with_its_source():
    f, kd, _ = registry()
    assert kd, "Line 1 has mob kinds"
    for row, names in SECTION_5.items():
        for name in names:
            for k in kd:
                n = name.format(k=k)
                assert n in f, f"{row}: {n} is not in the registry"
                assert f.fact(n).source.strip(), f"{n} has no source"
    assert all(r["source"].strip() for r in f.table())
    with pytest.raises(ValueError, match="no source"):
        f.put("x", 1)


def test_the_speed_factor_lives_in_the_registry_and_kinds_reads_it():
    f, kd, _ = registry()
    fact = f.fact("mob.speed_x")
    assert fact.value == 2.0 and fact.source.startswith("measured") and fact.rule == 1.0 and "v83" in fact.rule_source
    assert not hasattr(Track(), "mob_speed_x")                          # not in config any more
    for i, k in kd.items():
        assert k.v == pytest.approx(2.0 * k.v_file)
        s = f.fact(f"mob.{i}.speed")
        assert s.value == k.v and s.rule == k.v_file                    # the rule's number beside the used one
    f2 = F.base()
    f2.put("mob.speed_x", 1.5, source="a test")
    m = load(LINE1)
    mobs = {s["id"]: json.loads((ASSETS / "mobs" / str(s["id"]) / "mob.json").read_text(encoding="utf-8"))
            for s in m["mobs"]}
    for i, k in kinds(mobs, [], f2).items():
        assert k.v == pytest.approx(1.5 * k.v_file)


def test_observed_beats_the_rule_and_the_rules_number_stays_beside_it():
    f = F.base()
    assert f["us.rope_grab"] == 80
    assert f.measured("us.rope_grab", 78.9, "measured live: a test", t=5.0, n=40) is True
    c = f.fact("us.rope_grab")
    assert (c.value, c.rule, c.since, c.n) == (78.9, 80, 5.0, 40) and "config" in c.rule_source
    f.measured("us.rope_grab", 79.4, "measured live: a test", t=9.0, n=80)
    c = f.fact("us.rope_grab")
    assert (c.value, c.rule) == (79.4, 80)                              # the rule, not the older measurement
    ev = f.drain()
    assert [(e["ev"], e["name"], e["old"], e["new"], e["t"]) for e in ev] == \
        [("fact", "us.rope_grab", 80, 78.9, 5.0), ("fact", "us.rope_grab", 78.9, 79.4, 9.0)]
    assert f.drain() == []
    assert f.measured("us.rope_grab", 79.4, "measured live: a test", t=12.0) is False and f.drain() == []
    assert f.fact("us.rope_grab").since == 9.0


# ------------------------------------------------------------------------------- PLAN-motor M1b: the character's facts
MEBA, REF, JJ2_REF = "recorded/Beeperz-2026-11-26", "recorded/Beeperz-2026-12-10", "recorded/JenkinsJob2-2026-12-10"


def character(name, active=(), **change):
    """The registry of a recorded character with these buffs running; `change`: fields of the profile replaced
    (levels = {skill: level})."""
    import dataclasses
    p = profile.load(name)
    levels = change.pop("levels", {})
    p = dataclasses.replace(p, skills=tuple(dataclasses.replace(s, level=levels.get(s.name, s.level))
                                            for s in p.skills), **change)
    f = F.base()
    F.add_profile(f, p, active=active)
    return f, p


def row(f):
    return {"speed": f["us.speed"], "jump": f["us.jump"], "walk": f["us.walk_speed"], "climb": f["us.climb_speed"],
            "jump_speed": round(f["us.jump_speed"]), "air": round(f["us.air_s"], 3), "apex": round(f["us.apex_px"]),
            "hop": f["us.hop_px"], "tier": f["us.attack_speed"], "swing": f["us.swing_s"],
            "throw": f["us.throw_px"]}


def test_the_three_recorded_states_and_the_final_state_give_e7s_table():
    """PLAN-motor E7's first table, column by column: calculated from the character file and the client files (the
    table writes the hop to the px: 85, 92, 135)."""
    f, _ = character(JJ2_REF)
    assert row(f) == {"speed": 100, "jump": 100, "walk": 150.0, "climb": 120.0, "jump_speed": 548, "air": 0.563,
                      "apex": 77, "hop": 84.5, "tier": 5, "swing": 0.75, "throw": 300.0}
    assert f["skill.Lucky Seven.mp"] == 8 and f["us.throw_box"] == [0.0, 300.0, -75.0, 110.0]
    assert (f["skill.Nimble Feet.time_s"], f["skill.Nimble Feet.cooldown_s"]) == (30, 180)
    assert character(JJ2_REF, ("Nimble Feet",))[0]["us.speed"] == 110
    f, _ = character(REF, ("Haste", "Claw Booster"))                    # Beeperz, the reference
    assert row(f) == {"speed": 110, "jump": 101, "walk": 162.5, "climb": 130.0, "jump_speed": 554, "air": 0.569,
                      "apex": 79, "hop": 92.5, "tier": 2, "swing": 0.6, "throw": 400.0}
    assert (f["skill.Lucky Seven.mp"], f["skill.Haste.time_s"], f["skill.Claw Booster.time_s"]) == (16, 100, 100)
    f, _ = character(REF)
    assert (f["us.attack_speed"], f["us.swing_s"], f["us.walk_speed"], f["us.air_s"]) == (4, 0.7, 150.0, 0.5634)
    assert character(MEBA, ("Claw Booster",))[0]["us.swing_s"] == 0.55 and character(MEBA)[0]["us.swing_s"] == 0.65
    # the final state (DECIDED 9, 11): max Haste, max Booster, a Fast (4) claw, Speed and Jump at the caps
    f, _ = character(REF, ("Haste", "Claw Booster"), speed=110, jump=110, levels={"Haste": 20, "Claw Booster": 20})
    assert row(f) == {"speed": 140, "jump": 120, "walk": 200.0, "climb": 160.0, "jump_speed": 658, "air": 0.676,
                      "apex": 111, "hop": 135.2, "tier": 2, "swing": 0.6, "throw": 400.0}
    assert (f["skill.Lucky Seven.mp"], f["skill.Haste.time_s"]) == (16, 300)
    f, _ = character(REF, ("Haste",), speed=125, jump=115, levels={"Haste": 20})
    assert (f["us.speed"], f["us.jump"]) == (140, 120) and "the cap" in f.fact("us.speed").source


def test_the_measured_gravity_and_jump_factor_keep_the_rules_numbers_beside_them():
    f = F.base()                                                        # no profile yet: Speed 100, Jump 100
    g, v = f.fact("game.gravity"), f.fact("us.jump_speed")
    assert (g.value, g.rule) == (1947.0, 2000) and g.source.startswith("measured") and "Physics.img" in g.rule_source
    assert (v.value, v.rule) == (548.5, 555.0) and "5.485" in v.source and "5.55" in v.rule_source
    assert (f["us.walk_speed"], f["us.climb_speed"]) == (150.0, 120.0)
    z, zb = f.fact("game.punch_px"), f.fact("game.punch_back_px")       # the punch zone as measured (PLAN-utility 2b-1)
    assert (z.value, z.rule, zb.value) == (87.0, 65.0, 11.0) and z.source.startswith("measured") and "meowdb" in z.rule_source
    assert zb.source.startswith("measured")
    assert f["us.throw_px"] is None                                     # no profile: no throw
    f, _ = character("JenkinsJob")                                      # a polearm throws nothing
    assert f["us.throw_px"] is None and f["us.throw_box"] is None and "polearm" in f.fact("us.throw_px").source
    assert F.motion(140, 120)["us.hop_px"] == pytest.approx(135.2, abs=0.05)


def test_the_stars_band_is_a_fact_beside_the_throws_box():
    """PLAN-utility 2b-0 (approved 2026-12-13, lines 1 and 6): the shape the brain is offered shots by is the fact
    `us.throw_band` - it begins 65 px in front of our x, its centre line 28 px above our feet, its half height 12.25 px
    there + 1 px per 4 px forward, and it ends at the reach; `us.throw_box` stays the tracker's rectangle."""
    f, _ = character(JJ2_REF)
    assert f["us.throw_band"] == [65.0, 300.0, 28.0, 12.25, 0.25]
    assert f["us.throw_box"] == [0.0, 300.0, -75.0, 110.0]
    b = f.fact("us.throw_band")
    assert "meowdb" in b.source and "2b-0" in b.source and "Keen Eyes" in b.source
    assert character(REF)[0]["us.throw_band"] == [65.0, 400.0, 28.0, 12.25, 0.25]      # the reach is the character's
    assert F.base()["us.throw_band"] is None                            # no profile: no throw
    assert character("JenkinsJob")[0]["us.throw_band"] is None          # a polearm throws nothing


def test_the_lip_is_a_fact_beside_the_stars_band():
    """PLAN-damage D-5 (the user, 2026-12-20: "build the lip at -3"): `us.throw_lip` = (the hand's height above our
    feet, the threshold, how much higher the mob's floor must be), px - refit on the `star-shape` capture."""
    f, _ = character(JJ2_REF)
    assert f["us.throw_lip"] == [28.0, -3.0, 4.0]
    b = f.fact("us.throw_lip")
    assert "D-5" in b.source and "star-shape" in b.source
    assert F.base()["us.throw_lip"] is None                             # no profile: no throw
    assert character("JenkinsJob")[0]["us.throw_lip"] is None           # a polearm throws nothing


def test_a_buff_cast_and_its_end_are_fact_events_for_everything_that_follows_from_it():
    """Haste cast and run out = two `fact` events for each of speed, walk, climb, hop (and the jump's); a Booster's
    for the swing; a cast again while it runs only moves its end."""
    f, p = character(REF)
    b = F.Buffs(f, p)
    f.drain()
    b.on_cast(10.0, "Haste", now=10.2)
    b.update(10.2)
    ev = f.drain()
    got = {e["name"]: (e["old"], e["new"], e["t"]) for e in ev}
    assert got["us.speed"] == (100, 110, 10.2) and got["us.walk_speed"] == (150.0, 162.5, 10.2)
    assert got["us.climb_speed"] == (120.0, 130.0, 10.2) and got["us.jump"] == (100, 101, 10.2)
    assert got["us.hop_px"][:2] == (84.5, 92.5)
    assert got["us.buffs"] == ((), ("Haste",), 10.2) and b.active == ("Haste",)
    assert "us.swing_s" not in got and "us.attack_speed" not in got
    b.update(60.0)
    b.on_cast(80.0, "Haste", now=80.2)                                  # cast again: it runs until 180
    b.update(109.9)
    b.update(111.0)
    assert f.drain() == [] and b.active == ("Haste",)
    b.on_cast(120.0, "Claw Booster", now=120.3)
    got = {e["name"]: (e["old"], e["new"]) for e in f.drain()}
    assert got["us.attack_speed"] == (4, 2) and got["us.swing_s"] == (0.7, 0.6) and "us.speed" not in got
    b.update(180.05)                                                    # Haste ran out (its second cast + 100 s)
    got = {e["name"]: (e["old"], e["new"], e["t"]) for e in f.drain()}
    assert got["us.speed"] == (110, 100, 180.05) and got["us.walk_speed"] == (162.5, 150.0, 180.05)
    assert got["us.climb_speed"][:2] == (130.0, 120.0) and got["us.hop_px"][1] == 84.5
    assert "us.swing_s" not in got and b.active == ("Claw Booster",)
    b.update(220.1)
    got = {e["name"]: (e["old"], e["new"]) for e in f.drain()}
    assert got["us.swing_s"] == (0.6, 0.7) and got["us.buffs"] == (("Claw Booster",), ()) and b.active == ()
    assert "Claw Booster lv 1" not in f.fact("us.attack_speed").source


def test_nimble_feet_runs_30_seconds_and_a_buff_of_unknown_level_adds_nothing_and_is_named():
    f, p = character(JJ2_REF)
    b = F.Buffs(f, p)
    b.on_cast(5.0, "Nimble Feet")
    assert (f["us.speed"], f["us.walk_speed"]) == (110, 162.5)
    b.update(34.9)
    assert f["us.speed"] == 110
    b.update(35.0)
    assert (f["us.speed"], f["us.walk_speed"], b.active) == (100, 150.0, ())
    b.on_cast(40.0, "Recovery")                                         # a buff with nothing for these facts
    assert b.active == ("Recovery",) and f["us.speed"] == 100
    b.on_cast(41.0, "Lucky Seven")                                      # no buff
    assert b.active == ("Recovery",)
    f, p = character(REF, levels={"Haste": None})                       # "?" in the file
    b = F.Buffs(f, p)
    b.on_cast(1.0, "Haste")                                             # its length is not known: it cannot be kept
    assert b.active == () and b.unknown == ["Haste"] and f["us.speed"] == 100
    F.add_profile(f, p, active=("Haste",))
    assert f["us.speed"] == 100 and "not added, level unknown: Haste" in f.fact("us.speed").source


def test_a_profile_read_again_keeps_the_buffs_that_run():
    f, p = character(REF)
    b = F.Buffs(f, p)
    b.on_cast(1.0, "Haste")
    import dataclasses
    f.drain()
    b.set_profile(dataclasses.replace(p, speed=105), 2.0)               # the user edited the file: an item more
    assert (f["us.speed"], f["us.walk_speed"]) == (115, 168.8) and b.active == ("Haste",)
    assert {e["name"] for e in f.drain()} >= {"us.speed", "us.walk_speed", "profile.speed"}


def test_a_changed_jump_height_rebuilds_the_edges_on_the_worker():
    """Step 6's gate: the value changes in the registry -> the graph's edges and seconds table are built again from
    it on the worker thread; the call returns at once (the frame is not blocked), the old set answers meanwhile."""
    g = Graph(load(LINE1))
    f = F.base()
    F.bind_graph(f, g, Nav())
    old = g.edges
    t0 = time.perf_counter()
    f.put("us.jump_height", 90.0, source="a test", t=1.0)
    took = time.perf_counter() - t0
    assert g.rebuilding and g.edges is old                              # on the worker; the old edges still serve
    g._thread.join()
    built = time.perf_counter() - t0
    assert g.edges is not old and g.edges.cfg.jump_height == 90.0
    assert g.edges.cfg.walk_speed == f["us.walk_speed"] == 150.0        # the other values: the registry's
    assert took < 0.02 and took < built / 4
    f.put("mob.speed_x", 2.1, source="a test")                         # not an edge value: no rebuild
    assert not g.rebuilding
    F.Buffs(f, profile.load(REF)).on_cast(2.0, "Haste")                 # M1b: a buff moves the walk -> the edges
    g._thread.join()
    assert g.edges.cfg.walk_speed == 162.5 and g.edges.cfg.jump_height == 90.0


def test_the_weapon_from_its_name_and_a_thrown_weapon_has_no_swing_box():
    g = F.base()
    F.add_profile(g, profile.load("JenkinsJob"))
    assert (g["us.weapon"], g["us.weapon_id"], g["us.weapon_class"], g["us.attack_speed"]) == \
        ("Mithril Pole Arm", 1442004, "polearm", 8)
    assert g["us.swing_s"] == 0.9 and g["us.swing_min_s"] == 0.8438 and g["us.reach"] == "attacks.json weapons.poleArm"
    assert g["us.stance_ms"]["stabT1"] == [842, 870] and g["us.stance_ms"]["swingP1"] == [898, 900]
    assert "weapons.json 1442004" in g.fact("us.attack_speed").source
    f = F.base()
    F.add_profile(f, profile.load("recorded/Beeperz-2026-11-26"))           # frozen: the live file's weapon moves
    assert (f["us.weapon"], f["us.weapon_class"], f["us.attack_speed"], f["us.reach"]) == ("Meba", "claw", 3, None)
    assert "throws or shoots" in f.fact("us.reach").source
    assert f["us.stance_ms"]["swingO1"] == [648, 660]
    assert f["skill.Haste.numbers"]["indieSpeed"] == 10 and f["skill.Lucky Seven.numbers"]["mpCon"] == 16


def test_a_running_booster_is_a_fact_event():
    f = F.base()
    b = profile.load("recorded/Beeperz-2026-11-26")
    F.add_profile(f, b, t=1.0)
    f.drain()
    F.add_profile(f, b, t=2.0, active=("Claw Booster",))
    ev = {e["name"]: (e["old"], e["new"]) for e in f.drain()}
    assert ev["us.attack_speed"] == (3, 1) and ev["us.stance_ms"][1]["swingO1"] == [549, 570]
    assert "Claw Booster lv 1 (-2, Skill.img)" in f.fact("us.attack_speed").source


def test_the_hud_max_is_a_fact():
    f = F.base()
    F.hud(f, (300, 812), (50, 240), 1.0)
    assert f["us.hp_max"] == 812 and f.drain() == []
    F.hud(f, (300, 840), None, 2.0)
    assert [(e["name"], e["old"], e["new"]) for e in f.drain()] == [("us.hp_max", 812, 840)]


# ---------------------------------------------------------------------------------------------------- the measurers
class FakeUs:
    def __init__(self):
        self.place = SimpleNamespace(x=0.0, y=100.0, place=STAND, node=1)
        self.held, self.seen, self.hp, self.mp = set(), True, [500, 800], [200, 240]


def play(sm, us, t, dt, n, vx=0.0, vy=0.0, keys=()):
    for i in range(n):
        t += dt
        us.place.x += vx * dt
        us.place.y += vy * dt
        sm.update(t, us, keys if i == 0 else ())
    return t


def measure(character="JenkinsJob"):
    f = F.base()
    prof = profile.load(character)
    F.add_profile(f, prof)
    return f, SelfMeasure(f, prof, load_skills())


def test_plateau_leaves_the_starts_and_stops_out():
    v = [0, 10, 60, 120] * 5 + [152, 153, 154, 155, 156] * 20
    assert plateau(v) == 154 and plateau([]) is None


def test_walk_is_the_top_plateau_of_windows_with_one_walk_key_held():
    f, sm = measure()
    us, t = FakeUs(), 0.0
    us.held = {"right"}
    for k in range(40):                                 # a slow start, then the plateau, again and again
        t = play(sm, us, t, 1 / 60, 16, vx=60.0)
        t = play(sm, us, t, 1 / 60, 64, vx=154.0)
        us.held = set()
        t = play(sm, us, t, 1 / 60, 30)                 # standing still with no key: no window
        us.held = {"right"}
    # M1b: the walk is CALCULATED (153.8 px/s at Speed 103: Polearm Mastery 3); what is seen stays beside it, and
    # within 3 % there is no line
    assert f["us.walk_seen"] == pytest.approx(154.0, abs=0.2) and f["us.walk_speed"] == 153.8
    w = f.fact("us.walk_seen")
    assert w.source.startswith("measured live") and w.n >= 20 and sm.lines == []
    us.held = {"left", "right"}                         # both keys: nothing is measured
    n = sm.walk.n
    play(sm, us, t, 1 / 60, 120, vx=10.0)
    assert sm.walk.n == n


def test_nothing_is_measured_from_a_place_whose_tag_was_not_read():
    """Our place by the visible part of the tag or by the body (track/us.py `exact` False) can be some px off: no speed comes from it."""
    f, sm = measure()
    us, t = FakeUs(), 0.0
    us.exact, us.held = False, {"right"}
    t = play(sm, us, t, 1 / 60, 240, vx=154.0)
    assert sm.walk.n == 0
    us.held, us.place.place = {"up"}, ROPE
    t = play(sm, us, t, 1 / 60, 240, vy=-100.0)
    assert sm.climb.n == 0
    us.exact = True
    play(sm, us, t, 1 / 60, 240, vy=-100.0)
    assert sm.climb.n > 0


def jump(sm, us, t, vx=150.0, lag=0.03, v0=548.5, g=1947.0, dt=1 / 60, key=True):
    """One level hop by the game's own arc: the jump key at t, the take-off `lag` later -> the time after it."""
    y0, kt = us.place.y, t
    keys = [{"t": kt, "key": "shift", "down": True}] if key else []
    air = 2 * v0 / g
    first = True
    while t < kt + lag + air + 6 * dt:
        t += dt
        a = t - kt - lag
        us.place.x += vx * dt
        if 0 < a < air:
            us.place.place, us.place.y = AIR, y0 - (v0 * a - g * a * a / 2)
        else:
            us.place.place, us.place.y = STAND, y0
        sm.update(t, us, keys if first else ())
        first = False
    return t


def test_climb_and_a_level_hop():
    f, sm = measure()
    us, t = FakeUs(), 0.0
    us.place.place, us.held = ROPE, {"up"}
    t = play(sm, us, t, 1 / 60, 400, vy=-124.0)
    assert f["us.climb_seen"] == pytest.approx(124.0, abs=0.2) and f["us.climb_speed"] == 123.0
    us.place.place, us.held = STAND, {"right"}
    for k in range(8):
        t = jump(sm, us, t + 0.0031 * k)                # (the press at another phase of the frame each time)
        t = play(sm, us, t, 1 / 60, 10, vx=150.0)
    assert f["us.jump_apex"] == pytest.approx(77.3, abs=0.5) and f["us.apex_px"] == pytest.approx(77.3, abs=0.1)
    assert f["us.jump_vx"] == pytest.approx(150.0, abs=3.0)
    assert f["us.air_seen"] == pytest.approx(0.563, abs=0.009) and sm.lines == []


def test_the_lag_from_a_jump_press_to_the_first_air_frame_is_the_runs_median_after_5_cases():
    """PLAN-motor E7, 2: `us.takeoff_lag_s` starts from config and takes the run's own median - the path's lag and a
    frame's age are in it. Only a press made standing with no swing running counts."""
    f, sm = measure("recorded/JenkinsJob2-2026-12-10")
    start = f.fact("us.takeoff_lag_s")
    assert start.value == Config().events.takeoff_lag_s and "config" in start.source and start.n is None
    us, t = FakeUs(), 0.0
    us.mp = [400, 414]
    for k in range(4):
        t = jump(sm, us, t + 0.0031 * k, vx=0.0, lag=0.070)
        t = play(sm, us, t, 1 / 60, 12)
    assert f["us.takeoff_lag_s"] == start.value          # 4 cases: not yet
    sm.cast_seen(t, t + 0.1, "space", "key", until=t + 0.75)            # a swing runs: this press is not a case
    t = jump(sm, us, t + 0.05, vx=0.0, lag=0.070)
    assert f["us.takeoff_lag_s"] == start.value and sm.takeoff.n == 4
    t = play(sm, us, t, 1 / 60, 60)
    t = jump(sm, us, t, vx=0.0, lag=0.300)              # a press that took off nothing by itself (0.3 s): no case
    t = play(sm, us, t, 1 / 60, 12)
    assert sm.takeoff.n == 4
    t = jump(sm, us, t, vx=0.0, lag=0.070)
    lag = f.fact("us.takeoff_lag_s")
    assert lag.n == 5 and lag.source.startswith("measured live") and 0.070 <= lag.value <= 0.070 + 1 / 60 + 0.001
    assert lag.rule == start.value                      # the start value stays beside it


def test_the_lag_from_an_attack_press_to_its_mp_step():
    f, sm = measure("recorded/JenkinsJob2-2026-12-10")
    assert f["us.cast_lag_s"] == Config().events.cast_lag_s
    for k in range(4):
        sm.cast_seen(10.0 + k, 10.11 + k, "space", "key")
    sm.cast_seen(20.0, 20.5, "space", "held")           # a held key's cast has no press: no case
    sm.cast_seen(21.0, 21.4, "space", "server")         # the client's step painted over: the server's, late
    sm.cast_seen(22.0, 22.2, "1", "key")                # another skill's key
    assert f["us.cast_lag_s"] == Config().events.cast_lag_s
    sm.cast_seen(30.0, 30.13, "space", "key")
    c = f.fact("us.cast_lag_s")
    assert (c.value, c.n) == (0.11, 5) and c.source.startswith("measured live")


def test_a_walk_3_percent_off_its_calculated_value_is_a_line_naming_the_fact_not_a_new_value():
    """PLAN-motor M1b: the profile lacks an item or a buff - the calculated value stays (stop rule 10)."""
    said = []
    f = F.base()
    prof = profile.load("recorded/Beeperz-2026-12-10")
    F.add_profile(f, prof)
    sm = SelfMeasure(f, prof, load_skills(), log=said.append)
    us, t = FakeUs(), 0.0
    us.held = {"right"}
    t = play(sm, us, t, 1 / 60, 600, vx=162.5)          # Haste runs, cast before we looked: 8.3 % over 150
    assert f["us.walk_speed"] == 150.0 and f["us.walk_seen"] == pytest.approx(162.5, abs=0.2)
    assert len(said) == 1 and said == [x["line"] for x in sm.lines]
    assert "us.walk_speed" in said[0] and "162.5" in said[0] and "150.0" in said[0] and "lacks an item or a buff" in said[0]
    assert (sm.lines[0]["name"], sm.lines[0]["calc"], sm.lines[0]["seen"]) == ("us.walk_speed", 150.0, 162.5)
    t = play(sm, us, t, 1 / 60, 600, vx=162.5)
    assert len(said) == 1                               # said once for one calculated value
    # the calculated value changes (Haste cast in view): what was seen under the old one is dropped with it
    b = F.Buffs(f, prof)
    b.on_cast(t, "Haste")
    t = play(sm, us, t, 1 / 60, 900, vx=162.5)
    assert f["us.walk_speed"] == 162.5 and len(said) == 1 and f["us.walk_seen"] == pytest.approx(162.5, abs=0.2)
    b.update(t + 200.0)                                 # it ran out; we walk at 150 again
    t = play(sm, us, t + 200.0, 1 / 60, 900, vx=150.0)
    assert f["us.walk_speed"] == 150.0 and len(said) == 1 and f["us.walk_seen"] == pytest.approx(150.0, abs=0.2)


def test_swing_length_from_casts_and_a_press_inside_the_swing_is_no_cast():
    """A cast = the key-down confirmed by the MP step of the skill's cost (Power Strike lv 20: 12). The player
    mashes: a press 0.7 s into the swing does nothing; the cast is the first press after the swing's end."""
    f, sm = measure()
    us, t, dt = FakeUs(), 0.0, 1 / 120
    us.mp = [2400, 2400]
    rng = np.random.default_rng(3)
    t_cast = 1.0
    downs, steps = [], []
    for k in range(40):
        downs += [t_cast, t_cast + 0.70]                # the cast, then a press inside its swing
        steps.append(t_cast + 0.15)
        t_cast += 0.86 + float(rng.uniform(0.0, 0.2))   # the next press that casts: at the swing's end or later
    for i in range(int((t_cast + 1) / dt)):
        t = i * dt
        keys = [{"t": d, "key": "q", "down": True} for d in downs if t - dt < d <= t]
        if any(t - dt < s <= t for s in steps):
            us.mp = [us.mp[0] - 12, 2400]
        elif i % 1200 == 0:
            us.mp = [us.mp[0] + 3, 2400]                # recovery: not a cast
        sm.update(t, us, keys)
    assert len(sm.casts) == 40 and all(k == "q" for _, k in sm.casts)
    assert min(sm.gaps) == pytest.approx(0.86, abs=0.02)
    # step 6b: the swing is the rule's, never measured into the registry
    assert f["us.swing_s"] == 0.9 and not f.fact("us.swing_s").source.startswith("measured")


def test_a_potion_gives_its_most_frequent_step():
    f, sm = measure()
    us, t = FakeUs(), 0.0
    for k in range(5):
        t = play(sm, us, t, 1 / 60, 30, keys=[{"t": t, "key": "delete", "down": True}])
        us.hp = [us.hp[0] + (198 if k != 1 else 208), 800]      # once with a recovery tick in the same repaint
        t = play(sm, us, t, 1 / 60, 60)
        us.hp = [us.hp[0] - 150, 800]
        t = play(sm, us, t, 1 / 60, 60, keys=[{"t": t, "key": "end", "down": True}])
    assert f["item.delete.gives"] == 198 and f["item.end.gives"] is None        # no MP step followed `end`


def test_a_mob_kinds_speed_against_the_files():
    f, kd, _ = registry()
    i, k = next(iter(kd.items()))
    ms = MobSpeed(f, kd)
    t, x = 0.0, 0.0
    for n in range(4000):
        t += 1 / 60
        moving = n % 200 > 20
        x += (1.98 * k.v_file / 60) if moving else 0.0
        ms.sample(t, 7, i, x, 50.0, "move_1" if moving else "stand_0", node=3)
    assert f[f"mob.{i}.speed_x"] == pytest.approx(1.98, abs=0.01)
    assert f["mob.speed_x"] == 2.0                      # the tracker's factor is not moved by one kind's reading


def test_hits_per_kill_from_the_events():
    f = F.base()
    h = Hits(f)
    for mid in range(10):
        if mid % 5 == 0:
            h.on_hit(1.0, mid, 14, "q")
        h.on_died(2.0, mid, 14, "q")
    h.on_hit(3.0, 99, 14, "q")
    h.on_hit(3.5, 99, 14, "w")
    h.on_died(4.0, 99, 14, "w")                         # two skills: not a "kills with q" case
    assert h.report() == {(14, "q"): {1: 8, 2: 2}}
    assert f["hits.14.q"] == 1                          # the newest 9 kills' 7th smallest (2b-1c), not the mean 1.2


def _kills(h, counts, kind=6, skill="Lucky Seven", t0=0.0, mid0=0):
    """One kill per count: count - 1 hits, then the killing blow."""
    for i, n in enumerate(counts):
        mid, t = mid0 + i, t0 + i
        for _ in range(n - 1):
            h.on_hit(t, mid, kind, skill)
        h.on_died(t + 0.5, mid, kind, skill)


def test_hits_a_kill_first_published_at_the_third_kill_and_updated_on_every_kill():
    """PLAN-utility 2b-1c (1): a window per (kind, skill), its value published from the 3rd kill on, then on every
    kill - not from the 5th and only when it moved by 10 % (today's)."""
    f = F.base()
    h = Hits(f)
    _kills(h, [3, 3])
    assert f.get("hits.6.Lucky Seven") is None          # the style's table stays the fallback
    _kills(h, [3], mid0=2)
    assert f["hits.6.Lucky Seven"] == 3
    _kills(h, [4] * 7, mid0=3)                          # the window's newest 9: 3, 3, 3, 3 x 4 ... -> follows each kill
    assert f["hits.6.Lucky Seven"] == 4


def test_hits_a_kill_is_the_windows_seventh_smallest():
    """2b-1c (3): the newest 9 kills' 7th smallest count, never a mean rounded up. One or two odd high kills in nine
    are ignored; a kind split between two counts (Red Snail: 1 x11, 2 x10) publishes the higher once 3 of 9 took it."""
    f = F.base()
    h = Hits(f)
    _kills(h, [3, 3, 3, 3, 6, 3, 3, 3, 3])              # today: mean 3.33 -> 4 casts planned
    assert f["hits.6.Lucky Seven"] == 3
    _kills(h, [3, 3, 3, 3, 3, 3, 3, 6], mid0=10)       # two 6s in the newest nine: still 3
    assert f["hits.6.Lucky Seven"] == 3
    g = F.base()
    s = Hits(g)
    _kills(s, [1, 2, 1, 1, 1, 1, 2, 1, 2], kind=5)      # three of nine took 2
    assert g["hits.5.Lucky Seven"] == 2
    _kills(s, [1] * 7, kind=5, mid0=20)                 # the 2s leave the window: 1
    assert g["hits.5.Lucky Seven"] == 1


def test_hits_a_kill_windows_cleared_when_the_skill_level_or_the_weapon_changes():
    """2b-1c (1): the windows of a skill are cleared when the character file's level of that skill or its weapon
    changes - the fact goes back to None (the style's table) until the 3rd kill under the new one."""
    f = F.base()
    f.put("profile.skill.Lucky Seven.level", 4, "", "profile")
    f.put("profile.skill.Haste.level", 1, "", "profile")
    f.put("profile.weapon", "Garnier", "", "profile")
    h = Hits(f)
    _kills(h, [3] * 5)
    _kills(h, [5] * 5, kind=11, mid0=10)
    f.put("profile.skill.Haste.level", 2, "", "profile")        # another skill: nothing cleared
    assert f["hits.6.Lucky Seven"] == 3
    f.put("profile.skill.Lucky Seven.level", 5, "", "profile")
    assert f.get("hits.6.Lucky Seven") is None and f.get("hits.11.Lucky Seven") is None
    _kills(h, [2] * 3, mid0=20)
    assert f["hits.6.Lucky Seven"] == 2                 # the new level's kills alone
    f.put("profile.weapon", "Steel Titans", "", "profile")
    assert f.get("hits.6.Lucky Seven") is None
    _kills(h, [2, 2], mid0=30)
    assert f.get("hits.6.Lucky Seven") is None          # 2 kills since the change: not yet
