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
                    Delays(0.04, 0.045), 58, 7, 900.0, Player("brain", {"roam": True, "likeness": 0.8}), Drops(30.0, [16, 86]), 0.008, "c81849b")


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
                 "mob 14.speed x 0.5", "follow off", "level: 20", "delays.hand 0.045", "every 30 s", "grid 0.008 s instead of 0.0166667 s"):
        assert part in got, part


def test_another_grid_of_the_world_is_told_and_the_real_one_is_not(tmp_path):
    s = Settings(HG2, Character("Neuralz"), step=0.2)
    s.save(tmp_path / "s.json")
    assert s.changed() == Settings.load(tmp_path / "s.json").changed() == ["step: the world's grid 0.2 s instead of 0.0166667 s"]
    s = Settings(HG2, Character("Neuralz"))
    s.save(tmp_path / "s.json")
    d = s.to_dict()
    del d["step"]                                                                   # (a file of before the field)
    assert s.changed() == Settings.load(tmp_path / "s.json").changed() == Settings.from_dict(d).changed() == []


OTHER = {"character.changes": {"level": 20}, "character.buffs": ["Haste"], "character.exp": 100, "fill": 14, "spawning.round_s": 9.0, "spawning.block_px": 50.0, "spawning.capacity": 1.5,
         "mobs.every": {"speed": 1.2}, "mobs.kinds": {"14": {"hp": 2.0}}, "mobs.follow": False, "mobs.hop": False, "delays.picture": 0.04, "delays.hand": 0.045, "start": 58, "seed": 7,
         "seconds": 900.0, "player.name": "brain", "player.options": {"likeness": 0.8}, "drops.seconds": 30.0, "drops.floors": [16], "step": 0.008, "engine": "c81849b", "again_s": 5.0}
CHOICES = {"character.exp", "start", "seed", "seconds", "player.name", "player.options", "engine",         # where a run begins, how long it is, its luck, who plays and how
           "drops.floors", "again_s"}                                               # (nothing without drops.seconds; what follows a death: the window's own runs have it)


def test_every_setting_is_told_or_is_a_choice():
    """A field that is new, and in neither: does it make something that is not the real game's?"""
    base = Settings(HG2, Character("Neuralz")).to_dict()
    parts = ("character", "spawning", "mobs", "delays", "player", "drops")
    leaves = {f"{k}.{q}" if k in parts else k for k, v in base.items() for q in (v if k in parts else [k])}
    assert leaves - {"map", "character.profile"} == set(OTHER)
    for name, v in OTHER.items():
        d = json.loads(json.dumps(base))
        *way, last = name.split(".")
        (d[way[0]] if way else d)[last] = v
        assert len(Settings.from_dict(d).changed()) == (name not in CHOICES), name


def test_a_kinds_factor_comes_on_top_of_every_mobs():
    f = Mobs(Factors(speed=1.2), {14: Factors(speed=0.5, hp=3.0)})
    assert f.of(14) == Factors(0.6, 3.0, 1.0, 1.0) and f.of(3) == Factors(speed=1.2)


# ---- the rules against the registry and their sources -------------------------------------------------------------------------
def test_every_mobs_speed_is_the_registrys():
    """One rule written twice (rules.py imports nothing of ours): all of the client's kinds."""
    files = {int(p.parent.name): json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "mobs").glob("*/mob.json")}
    reg = F.base(Config())
    kinds(files, [], reg)
    assert len(files) > 100
    for k, m in files.items():
        assert R.mob_speed(m["info"], bool(m["frames"].get("fly"))) == pytest.approx(float(reg.get(f"mob.{k}.speed") or 60.0)), k


def test_the_capacity_is_the_guides_formula_on_every_map():
    """docs/game_rules.md E2, written out a second time: the footholds without the walls; on the maps with a census 15, 16, 33, 16, 16."""
    def capacity(m):
        f = [v for v in (m["footholds"].values() if isinstance(m["footholds"], dict) else m["footholds"]) if v["x1"] != v["x2"]]
        xs, ys = [v[k] for v in f for k in ("x1", "x2")], [v[k] for v in f for k in ("y1", "y2")]
        w, h = max(800, max(xs) - min(xs) - 40), max(600, max(ys) - min(ys) + 330 - 450)
        return max(1, min(40, math.floor(w * h * float(m.get("mobRate") or 1.0) / 128000 + 1e-6)))
    assert [capacity(json.loads((ROOT / "maps" / str(i) / "map.json").read_text(encoding="utf-8"))) for i in (HG2, 10003061, 10005063, 10004040, 10003111)] == [15, 16, 33, 16, 16]
    n = 0
    for p in (ROOT / "maps").glob("*/map.json"):
        m = json.loads(p.read_text(encoding="utf-8"))
        fh = m["footholds"]
        if fh and m.get("mobs"):
            assert R.capacity(fh.values() if isinstance(fh, dict) else fh, float(m.get("mobRate") or 1.0)) == capacity(m), p
            n += 1
    assert n > 200


def test_the_rounds_and_the_blocks_numbers():
    """As measured, each with its source beside it in rules.py. (A number that moves here moves in that file first.)"""
    assert (R.ROUND_S, R.ROUND_S - R.FULL_LOOK_S, R.ROUND_S + R.FIRST_LATE_S, R.BLOCK_PX) == pytest.approx((7.083, 7.07, 7.1, 100.0))
    assert (R.TOUCH_S, R.KNOCK_S, R.HELD_S, R.BUFF_LAG_S) == (1.5, 0.2, 0.62, (0.10, 0.29))


def test_no_data_file_knows_a_character():
    """What a character is, is in his profile (PLAN-simulator step 4)."""
    names = {p.stem.split("-")[0] for p in (REPO / "profiles").glob("**/*.toml")}
    files = [p for p in (REPO / "neuro/sim/data").glob("*.json") if any(n in p.read_text(encoding="utf-8") for n in names)]
    evidence = {"hunts.json", "recordings.json"}                                    # (what the exam holds the engine against; exam.py alone reads them)
    assert {p.name for p in files} == {"offer.json"} | evidence                     # (which characters the menu offers)
    readers = [p.name for p in (REPO / "neuro/sim").rglob("*.py") if any(f'"{n}")' in p.read_text(encoding="utf-8") for n in evidence)]
    assert readers == ["exam.py"]


def test_a_drawn_length_is_the_first_whose_share_still_going_is_not_over_the_draw():
    table = [-0.9, -0.5, -0.1], [1.0, 2.0, 3.0]
    assert [R.drawn_length(table, u) for u in (0.95, 0.9, 0.7, 0.5, 0.2, 0.1, 0.05, 0.0)] == [1.0, 1.0, 2.0, 2.0, 3.0, 3.0, 3.0, 3.0]


def test_a_hop_is_78_px_high_and_over_at_its_end():
    """docs/game_rules.md C4."""
    assert R.hop_height(R.HOP_S / 2) == pytest.approx(78, abs=0.5)
    assert R.hop_height(0) == 0 and R.hop_height(R.HOP_S) == pytest.approx(0, abs=1e-9)


def test_the_stars_moments():
    """docs/game_rules.md F2 (tools/sim/s5_gate.py stars), after the game has taken the key."""
    assert R.star_lands(100.0, 0.6, (0.57, 0.0013)) == pytest.approx((0.472, 0.592))
    assert R.star_lands(0.0, 0.75, (0.57, 0.0013)) == pytest.approx((0.4275, 0.5475))
    assert R.star_leaves(0.6, (0.57, 0.0013)) == pytest.approx(0.322)


# ---- the character ----------------------------------------------------------------------------------------------------------
def test_a_character_who_does_not_throw_is_refused_with_the_reason():
    with pytest.raises(Refused, match="polearm.*only star throwers"):
        Sheet("JenkinsJob")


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


@pytest.mark.parametrize("layer, ours", [("rules", {"rules"}), ("luck", {"luck"}), ("events", {"events"}), ("settings", {"rules", "settings"}), ("sheet", {"rules", "sheet"}),
                                         ("world", {"rules", "luck", "settings", "events", "sheet", "world"})])
def test_a_layer_loads_only_the_layers_before_it_and_nothing_that_draws_or_presses_a_key(layer, ours):
    then = "from neuro.sim.settings import *; w = neuro.sim.world.World(Settings(10001011, Character('Neuralz'))); w.key(0.1, 'attack', True); w.run(2.0); w.state()" if layer == "world" else ""
    got = _loaded(layer, then)
    assert {m.split(".")[2] for m in got if m.startswith("neuro.sim.")} == ours
    for bad in PICTURE + KEYS + ("neuro.brain.utility", "tests", "sim_bot"):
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


# ---- how many mobs, and what is said of a change (step 8) --------------------------------------------------------------------
def test_a_fill_that_no_real_map_holds_is_named_and_the_formulas_or_a_censuss_is_not():
    """HHG2: the formula 15, the censuses of two hunts 13 and 12 (data/census.json)."""
    from neuro.sim.settings import fills
    from neuro.sim.world import map_of
    assert list(fills(HG2)) == [15, 13, 12] and map_of(HG2).capacity == 15
    for n in (None, 15, 13, 12):
        assert Settings(HG2, Character("Neuralz"), fill=n).changed() == []
    for n in (14, 0, 40):
        assert Settings(HG2, Character("Neuralz"), fill=n).changed() == [f"fill {n} mobs instead of 15"]
    assert "fill 13 mobs instead of 33" in Settings(10005063, Character("Neuralz"), fill=13).changed()              # (a census is its own map's)
    for m, v in json.loads((REPO / "neuro/sim/data/census.json").read_text(encoding="utf-8")).items():
        assert (ROOT / "maps" / m / "map.json").exists() and all(type(q["fill"]) is int and len(q["source"]) > 40 for q in v)


def test_a_pet_is_told_when_it_is_not_the_characters_own():
    pet = lambda who, v: Settings(10003061, Character(who, {"pet": v})).changed()                                                # noqa: E731
    assert pet("Beeperz", {"hp": ["Meat", 60], "mp": ["Lemon", 50]}) == [] == pet("Neuralz", False) == Settings(10003061, Character("Beeperz")).changed()
    assert pet("Beeperz", False) == ["character.pet: not out"]
    assert pet("Beeperz", {"hp": ["Meat", 70, 142], "mp": ["Lemon", 50]}) == ["character.pet: Meat under 70 % HP (142 of them); Lemon under 50 % MP"]
    assert pet("Neuralz", {"hp": ["Meat", 50]}) == ["character.pet: Meat under 50 % HP"]
    for bad, named in (({"hp": ["Lemon", 50]}, "gives no HP"), ({"hp": "Meat"}, "under how many"), ({"hp": ["Meat", 0]}, "under how many"), ({"food": ["Meat", 50]}, "pet ="), ({"hp": ["Meet", 50]}, "no such")):
        with pytest.raises(Refused, match=named):
            Sheet("Beeperz", {"pet": bad})


def test_each_change_of_the_character_is_told_in_words():
    c = Character("Beeperz", {"points": {"str": 4, "dex": 30, "int": 4, "luk": 100}, "gear": {"worn": ["Dark Guise", {"name": "Dark Nightshift", "incLUK": 7}], "weapon": {"incWAT": 20}},
                              "stars": ["Ilbi Throwing Stars", ["Subi Throwing Stars", 500]], "skills": {"Haste": 20}, "potions": {"hp": ["Red Potion", 30], "mp:2": "Lemon"}}, ["Haste"])
    assert Settings(HG2, c, mobs=Mobs(kinds={14: Factors(speed=0.5)})).changed() == [
        "mob 14.speed x 0.5 (Bubbling)", "character.points: STR 4, DEX 30, INT 4, LUK 100", "character.gear: Dark Guise, Dark Nightshift (incLUK 7); the weapon: incWAT 20",
        "character.stars: Ilbi Throwing Stars, Subi Throwing Stars x 500", "character.skills: Haste 20", "character.potions: hp Red Potion x 30, mp:2 Lemon", "character.buffs: Haste, always on"]
