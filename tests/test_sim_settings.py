"""The simulator's lower layers (PLAN-simulator step 1): settings to and from one file, the rules' formulas against what the brain is told, the character's sheet, the luck, and
what each layer loads (gate (d))."""
import json
import math
import subprocess
import sys
from pathlib import Path

import pytest

from neuro import profile
from neuro.config import Config
from neuro.gamedata import ROOT
from neuro.sim import rules as R
from neuro.sim.luck import Luck
from neuro.sim.settings import Character, Delays, Drops, Factors, Mobs, Player, Settings, Spawning, Wrong
from neuro.sim.sheet import Refused, Sheet
from neuro.track import facts as F
from neuro.track.kinds import kinds

REPO = Path(__file__).resolve().parents[1]
HG2 = 10001011


def full() -> Settings:
    return Settings(HG2, Character("Neuralz", {"level": 20}, ["Haste"]), 13, Spawning(9.0, 50.0, 1.5), Mobs(Factors(1.2, 2.0, 0.5, 0.0), {14: Factors(speed=0.5)}, False, True),
                    Delays(0.04, 0.045), 58, 7, 900.0, Player("brain", {"roam": True, "likeness": 0.8}), True, Drops(30.0, [16, 86]), 0.008, "c81849b")


# ---- settings ---------------------------------------------------------------------------------------------------------------
def test_settings_come_back_from_their_file_as_they_were(tmp_path):
    for s in (Settings(HG2, Character("Neuralz")), full()):
        s.save(tmp_path / "s.json")
        assert Settings.load(tmp_path / "s.json") == s
        assert json.loads((tmp_path / "s.json").read_text(encoding="utf-8")) == s.to_dict()
    assert Settings.load(tmp_path / "s.json").mobs.kinds[14].speed == 0.5           # (a file's names are texts, a mob's id is a number)


def test_an_old_file_with_fewer_fields_takes_the_defaults():
    assert Settings.from_dict({"map": HG2, "character": {"profile": "Neuralz"}}) == Settings(HG2, Character("Neuralz"))


@pytest.mark.parametrize("path, value, named", [
    ("fil", 13, "settings.fil"), ("mobs.every.sped", 1.0, "settings.mobs.every.sped"), ("mobs.kinds.14.speeds", 1.0, "settings.mobs.kinds.14.speeds"),
    ("mobs.every.speed", 0, "mobs.every.speed"), ("mobs.every.hp", -1, "mobs.every.hp"), ("fill", "many", "fill"), ("step", 0, "step"), ("seconds", math.inf, "seconds"),
    ("mobs", 3, "settings.mobs")])
def test_a_field_not_known_or_a_value_that_cannot_be_is_refused_by_name(path, value, named):
    d = full().to_dict()
    at = d
    *way, last = path.split(".")
    for k in way:
        at = at[k]
    at[last] = value
    with pytest.raises(Wrong, match=named.replace(".", r"\.")):
        Settings.from_dict(d)


def test_a_file_without_its_map_is_refused():
    with pytest.raises(Wrong, match="map"):
        Settings.from_dict({"character": {"profile": "Neuralz"}})


def test_what_is_not_the_real_games_is_named_and_nothing_else():
    assert Settings(HG2, Character("Neuralz"), fill=13, seed=5, start=58).changed() == []
    got = " | ".join(full().changed())
    for part in ("a round every 9 instead of 7.083", "blocking distance 50 instead of 100", "capacity x 1.5", "mobs.speed x 1.2", "mobs.hp x 2", "mobs.exp x 0.5", "mobs.damage x 0",
                 "mob 14.speed x 0.5", "follow off", "level: 20", "delays.hand 0.045", "every 30 s"):
        assert part in got, part


def test_a_kinds_factor_comes_on_top_of_every_mobs():
    f = Mobs(Factors(speed=1.2), {14: Factors(speed=0.5, hp=3.0)})
    assert f.of(14) == Factors(0.6, 3.0, 1.0, 1.0) and f.of(3) == Factors(speed=1.2)


# ---- the rules against the registry and today's simulator --------------------------------------------------------------------
def test_every_mobs_speed_is_the_registrys():
    """One rule written twice (rules.py imports nothing of ours): all of the client's kinds."""
    files = {int(p.parent.name): json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "mobs").glob("*/mob.json")}
    reg = F.base(Config())
    kinds(files, [], reg)
    assert len(files) > 100
    for k, m in files.items():
        assert R.mob_speed(m["info"], bool(m["frames"].get("fly"))) == pytest.approx(float(reg.get(f"mob.{k}.speed") or 60.0)), k


def test_the_capacity_is_that_of_todays_simulator_on_every_map():
    from arena_floors import capacity
    n = 0
    for p in (ROOT / "maps").glob("*/map.json"):
        m = json.loads(p.read_text(encoding="utf-8"))
        fh = m["footholds"]
        if fh and m.get("mobs"):
            assert R.capacity(fh.values() if isinstance(fh, dict) else fh, float(m.get("mobRate") or 1.0)) == capacity(m), p
            n += 1
    assert n > 200


def test_the_numbers_are_todays_simulators():
    import arena
    import arena_floors as AF
    f = AF.Floors
    assert (R.ROUND_S, R.ROUND_S - R.FULL_LOOK_S, R.ROUND_S + R.FIRST_LATE_S, R.BLOCK_PX) == pytest.approx((AF.ROUND_S, AF.FULL_S, arena.ROUND_S, AF.BLOCK))
    assert (R.MISS_SHARE, R.COMES_SHARE, R.TOUCH_HITS, R.TOUCH_S) == (f.MISS, f.COMES, f.HIT_SHARE, arena.TOUCH_S)
    assert (R.KNOCK_S, R.HELD_S, R.COME_S, R.BUFF_LAG_S) == (AF.KNOCK_S, AF.HELD_S, AF.COME_S, arena.BUFF_LAG)
    assert R.GONE_S == pytest.approx(0.6 + f.DEAD_LOOK_S)
    assert json.loads((REPO / "neuro/sim/data/mob_legs.json").read_text(encoding="utf-8")) == AF._data("mob_legs")
    ours = json.loads((REPO / "neuro/sim/data/casts_a_kill.json").read_text(encoding="utf-8"))
    whose = ours.pop("same as")
    assert ours == AF._data("blows") and AF.WHOSE.items() <= whose.items()


def test_each_character_as_he_is_now_takes_the_casts_a_kill_of_his_last_recording():
    """Or every mob would take him two throws (`CASTS_UNKNOWN`); step 4 calculates them."""
    for now, then in (("Beeperz", "recorded/Beeperz-2026-12-22"), ("JenkinsJob2", "recorded/JenkinsJob2-2026-12-10"), ("Neuralz", "recorded/Neuralz-2026-12-22")):
        a, b = Sheet(now), Sheet(then)
        assert a._casts and (a._casts, a._power) == (b._casts, b._power)
    assert Sheet("Beeperz").casts_a_kill(14, 0.5) == 1


def test_a_drawn_length_is_the_first_whose_share_still_going_is_not_over_the_draw():
    table = [-0.9, -0.5, -0.1], [1.0, 2.0, 3.0]
    assert [R.drawn_length(table, u) for u in (0.95, 0.9, 0.7, 0.5, 0.2, 0.1, 0.05, 0.0)] == [1.0, 1.0, 2.0, 2.0, 3.0, 3.0, 3.0, 3.0]


def test_a_hop_is_78_px_high_and_over_at_its_end():
    """docs/game_rules.md C4."""
    assert R.hop_height(R.HOP_S / 2) == pytest.approx(78, abs=0.5)
    assert R.hop_height(0) == 0 and R.hop_height(R.HOP_S) == pytest.approx(0, abs=1e-9)


def test_the_stars_moments():
    """Today's rule and the measured one (tools/sim/d_flight.py), at a swing of 0.6 s."""
    assert R.star_lands(100.0, 0.6, (0.57, 0.0013), False) == pytest.approx((0.472,))
    assert R.star_lands(100.0, 0.6, (0.57, 0.0013), True) == pytest.approx((0.55, 0.67))
    assert R.star_lands(0.0, 0.75, (0.57, 0.0013), True) == pytest.approx((0.48, 0.60))
    assert R.star_leaves(0.6, (0.57, 0.0013), True) == pytest.approx(0.40) and R.star_leaves(0.6, (0.57, 0.0013), False) == pytest.approx(0.322)


# ---- the character ----------------------------------------------------------------------------------------------------------
def test_a_character_who_does_not_throw_is_refused_with_the_reason():
    with pytest.raises(Refused, match="polearm.*only star throwers"):
        Sheet("JenkinsJob")


def test_changes_are_refused_until_they_are_built():
    with pytest.raises(Refused, match="level"):
        Sheet("Neuralz", {"level": 30})


def test_a_buff_he_does_not_have_is_refused():
    with pytest.raises(Refused, match="Haste"):
        Sheet("Neuralz", buffs=["Haste"])


def test_the_sheet_is_the_registrys_with_and_without_the_buffs():
    s, prof = Sheet("Beeperz"), profile.load("Beeperz")
    for on in ((), ("Haste",), ("Claw Booster",), ("Haste", "Claw Booster")):
        reg = F.base(Config())
        F.add_profile(reg, prof, active=on)
        n = s.now(on)
        assert (n.walk, n.jump, n.swing) == (reg["us.walk_speed"], reg["us.jump_speed"], reg["us.swing_s"]) and list(n.band) == [float(v) for v in reg["us.throw_band"]]
    assert s.now(("Haste",)).walk > s.now().walk and s.now(("Claw Booster",)).swing < s.now().swing
    assert Sheet("Beeperz", buffs=["Haste"]).now() == s.now(("Haste",))


def test_a_mob_takes_the_casts_its_kind_took_on_the_characters_recordings():
    s, r = Sheet("Neuralz"), Luck(1).of("test")
    n = {k: {s.casts_a_kill(k, r.random()) for _ in range(300)} for k in (3, 6, 13)}
    assert n[3] == {1} and n[6] == {1, 2} and n[13] == {2, 3}
    v = [Sheet("recorded/Beeperz-2026-12-10").casts_a_kill(14, r.random()) for _ in range(1000)]
    assert 960 < v.count(1) < 1000                                      # (the reference kills Line 1's mob with one cast: 1,436 of 1,455)


def test_a_kind_on_no_recording_takes_the_casts_its_hp_asks_for():
    from arena_floors import Floors
    s, f = Sheet("Neuralz"), Floors("Neuralz", map_id=10005063)
    for k in {m["kind"] for m in f.mobs} - set(f.blows):
        assert s.casts_a_kill(k, 0.5) == f._hits(k) == s.casts_a_kill(k, 0.99)
    assert Sheet("recorded/Beeperz-2026-11-26").casts_a_kill(14, 0.5) == 2      # (nothing recorded of the profile: 2 for every kind)


def test_twice_the_hp_takes_twice_the_casts():
    s = Sheet("Neuralz")
    assert s.casts_a_kill(3, 0.5, 2.0) == 2 and s.casts_a_kill(3, 0.5, 0.1) == 1


# ---- the luck ---------------------------------------------------------------------------------------------------------------
def test_each_stream_is_its_own_and_the_same_in_every_process():
    a, b = Luck(3), Luck(3)
    walk = [a.of("mob", 1, "walk").random() for _ in range(2)]
    assert walk[0] == walk[1] == b.of("mob", 1, "walk").random()                    # asked again it begins anew
    assert len({Luck(s).of("mob", i, w).random() for s in (3, 4) for i in (1, 2, 11) for w in ("walk", "star")}) == 12
    code = "from neuro.sim.luck import Luck; print(repr(Luck(3).of('mob', 1, 'walk').random()))"
    assert _run(code, PYTHONHASHSEED="7").strip() == repr(walk[0])


# ---- what each layer loads (gate (d)) ---------------------------------------------------------------------------------------
def _run(code: str, **env) -> str:
    import os
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO, env={**os.environ, **env})
    assert r.returncode == 0, r.stderr
    return r.stdout


def _loaded(layer: str, then: str = "") -> set:
    return set(_run(f"import sys, neuro.sim.{layer}\n{then}\nprint(*sys.modules)").split())


PICTURE = ("cv2", "torch", "PySide6", "PyQt5", "PyQt6", "dxcam", "mss", "neuro.sim.draw", "neuro.sim.app", "neuro.capture", "neuro.perception", "neuro.scene")
KEYS = ("neuro.keyboard", "neuro.leonardo", "neuro.card", "neuro.forward", "neuro.motor", "neuro.runtime", "serial", "keyboard", "pynput")


@pytest.mark.parametrize("layer, ours", [("rules", {"rules"}), ("luck", {"luck"}), ("events", {"events"}), ("settings", {"rules", "settings"}), ("sheet", {"sheet"}),
                                         ("world", {"rules", "luck", "settings", "events", "sheet", "world"})])
def test_a_layer_loads_only_the_layers_before_it_and_nothing_that_draws_or_presses_a_key(layer, ours):
    then = "from neuro.sim.settings import *; w = neuro.sim.world.World(Settings(10001011, Character('Neuralz'))); w.key(0.1, 'attack', True); w.run(2.0); w.state()" if layer == "world" else ""
    got = _loaded(layer, then)
    assert {m.split(".")[2] for m in got if m.startswith("neuro.sim.")} == ours
    for bad in PICTURE + KEYS + ("neuro.brain.utility", "tests", "arena"):
        assert not [m for m in got if m == bad or m.startswith(bad + ".")], bad
    if layer in ("rules", "luck", "events", "settings"):
        assert not [m for m in got if m.startswith("neuro.") and not m.startswith("neuro.sim")]


def test_no_character_key_or_map_is_named_in_the_code():
    """PLAN-simulator stop rule 2. (The docstrings' examples apart.)"""
    import ast
    names = {p.stem.split("-")[0] for p in (REPO / "profiles").glob("**/*.toml")}
    maps = {int(p.name) for p in (ROOT / "maps").iterdir() if p.name.isdigit()}
    files = list((REPO / "neuro/sim").glob("*.py"))
    assert len(files) >= 7 and names >= {"Neuralz", "Beeperz"}
    for p in files:
        tree = ast.parse(p.read_text(encoding="utf-8"))
        docs = {id(n.value) for n in ast.walk(tree) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)}
        for n in ast.walk(tree):
            if isinstance(n, ast.Constant) and id(n) not in docs:
                assert not (isinstance(n.value, str) and any(x in n.value for x in names)), (p.name, n.value)
                assert not (type(n.value) is int and n.value > 99999 and n.value in maps), (p.name, n.value)
