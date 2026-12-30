"""neuro/profile.py (PLAN-tracker.md step 6, design 9): one TOML file per character; config.Keys' game keys
come from the active one; a changed file is read again while running."""
import dataclasses
import os
import re
import shutil
import time
import tomllib
from pathlib import Path

import numpy as np
import pytest

from neuro import profile
from neuro.config import Config, Keys
from neuro.gamedata import load_skills
from neuro.profile import ProfileError, Watcher

ROOT = Path(__file__).resolve().parents[1]
# The characters as they were recorded (profiles/recorded/: frozen, never edited). What a test states about a
# character's levels or weapon rests on these, not on the live files the user edits.
MEBA, REF, JJ2_REF = "recorded/Beeperz-2026-11-26", "recorded/Beeperz-2026-12-10", "recorded/JenkinsJob2-2026-12-10"


@pytest.fixture(autouse=True)
def _default_character(monkeypatch):
    monkeypatch.delenv("MAPLE_CHARACTER", raising=False)
    monkeypatch.setitem(profile._active, "name", None)
    monkeypatch.setitem(profile._active, "key", None)
    yield


def test_jenkinsjobs_profile_gives_exactly_todays_keys():
    """The keys config.Keys held before step 6 (q, c, shift, z, delete, end), now from the default character's
    profile - but the plain attack: the user moved it from c to space (2026-11-28); the bot's own keys stay in
    config; c stays a swing key for the older recordings."""
    k = Keys()
    assert (k.attack, k.basic_attack, k.jump, k.pickup, k.hp_potion, k.mp_potion) == \
        ("q", "space", "shift", "z", "delete", "end")
    assert (k.start, k.stop, k.mark, k.mode, k.note) == ("f7", "f8", "f9", "f10", "f12")
    assert k.swing_keys == ("q", "space", "c")
    assert Config().keys == k
    assert profile.active().name == "JenkinsJob"


def test_config_py_names_no_game_key():
    """config.py keeps only the bot's own keys: a game key is no class default there."""
    for role in ("attack", "basic_attack", "jump", "pickup", "hp_potion", "mp_potion"):
        assert not hasattr(Keys, role)
    assert Keys.start == "f7"


def test_another_character_gives_its_own_keys_and_tag(monkeypatch):
    profile.set_active("Beeperz")
    k = Keys()
    assert (k.attack, k.basic_attack, k.jump, k.pickup, k.hp_potion, k.mp_potion) == \
        ("space", "c", "shift", "z", "insert", "home")
    p = profile.active()
    assert p.key_map()["1"] == ("skill", "Haste") and p.key_map()["2"] == ("skill", "Claw Booster")
    assert p.key_map()["home"] == ("item", "Lemon")
    assert p.self_tag().shape == (17, 56)
    monkeypatch.setitem(profile._active, "name", None)
    monkeypatch.setenv("MAPLE_CHARACTER", "Beeperz")
    assert Keys().attack == "space"


def test_the_command_line_picks_the_character(monkeypatch, capsys):
    from neuro import __main__ as M
    seen = {}

    def fake_run(out, seconds, cfg, **kw):
        seen["keys"] = cfg.keys
        return 0
    import neuro.runtime.runner as R
    monkeypatch.setattr(R, "run", fake_run)
    monkeypatch.setattr("neuro.procperf.prefer_performance", lambda: "")
    assert M.main(["run", "x", "--character", "Beeperz"]) == 0     # a claw: its throw's reach (brain/reach.py)
    assert M.main(["run", "x", "--character", "Beeperz", "--weapon", "poleArm", "--attack-speed", "6"]) == 0
    assert seen["keys"].attack == "space"
    monkeypatch.setitem(profile._active, "name", None)
    assert M.main(["run", "x"]) == 0 and seen["keys"].attack == "q"
    assert M.main(["run", "x", "--attack", "a", "--jump", "alt"]) == 0
    assert (seen["keys"].attack, seen["keys"].jump, seen["keys"].basic_attack) == ("a", "alt", "space")
    with pytest.raises(SystemExit):
        M.main(["run", "x", "--character", "Nobody"])
    assert "no profile" in capsys.readouterr().err


def test_jenkinsjobs_tag_is_todays_picture_byte_for_byte():
    p = profile.load("JenkinsJob")
    assert p.tag_path() == (ROOT / "assets" / "self_tag_gray.npy").resolve()
    assert p.tag_path().read_bytes() == (ROOT / "assets" / "self_tag_gray.npy").read_bytes()
    assert np.array_equal(p.self_tag(), np.load(ROOT / "assets" / "self_tag_gray.npy"))
    assert profile.load("Beeperz").tag_path().parent == ROOT / "profiles"


def _jenkins(tmp_path, polearm='"?"', slash='"?"') -> Path:
    """The real JenkinsJob.toml with the levels these tests rest on set here: the user edits the levels in the real
    file (2026-11-28: Polearm Mastery 3, Slash Blast 19), and a test must not break on that."""
    text = (ROOT / "profiles" / "JenkinsJob.toml").read_text(encoding="utf-8")
    text = re.sub(r'(name = "Polearm Mastery"[^\n]*\n)level = [^\n]*', rf"\g<1>level = {polearm}", text)
    text = re.sub(r'(name = "Slash Blast"\nkey = "w"\n)level = [^\n]*', rf"\g<1>level = {slash}", text)
    p = tmp_path / "JenkinsJob.toml"
    p.write_text(text.replace("../assets/", (ROOT / "assets").as_posix() + "/"), encoding="utf-8")
    return p


def test_the_profiles_fields(tmp_path):
    real = profile.load("JenkinsJob")
    assert all(s.level is None or isinstance(s.level, int) for s in real.skills)    # the user's levels: any
    p = profile.load(_jenkins(tmp_path))
    assert (p.name, p.job, p.speed, p.jump, p.weapon) == ("JenkinsJob", 130, 100, 100, "Mithril Pole Arm")
    # the weapon by its Classic World name -> the id (v83's names give 1442001; CW's 1442001 is "Iron Ball")
    assert (p.weapon_id, p.weapon_class, p.weapon_type, p.attack_speed) == (1442004, "polearm", "poleArm", 8)
    b = profile.load(MEBA)
    assert (b.weapon, b.weapon_id, b.weapon_class, b.weapon_type, b.attack_speed) == \
        ("Meba", 1472007, "claw", "swordOL", 3)
    assert profile.load("Beeperz").weapon_class == "claw"                           # the live file: any claw
    assert [(s.name, s.key, s.level, s.use, s.hold) for s in p.skills[:3]] == \
        [("Power Strike", "q", 20, "single", True), ("Slash Blast", "w", None, "area", False),
         ("Rush", "e", 1, "mobility", False)]
    pm = p.skill("Polearm Mastery")
    assert (pm.key, pm.level, pm.use) == (None, None, "passive")
    assert p.job_tree() == (0, 100, 130) and profile.load("Beeperz").job_tree() == (0, 400, 410)
    assert [(i.name, i.key, i.use) for i in p.items[:2]] == [("Meat", "delete", "hp"), ("Lemon", "end", "mp")]


def test_jenkinsjob2_the_thief_of_the_live_runs():
    """JenkinsJob2 (PLAN-motor DECIDED 2026-12-08, 10): a first-job thief with a claw, its own keys and tag. The
    live file's levels change as it grows, so they are stated on the frozen copy of 2026-12-10."""
    profile.set_active("JenkinsJob2")
    k = Keys()
    assert (k.attack, k.basic_attack, k.jump, k.pickup, k.hp_potion, k.mp_potion) == \
        ("space", "q", "shift", "z", "delete", "end")
    p = profile.active()
    assert (p.job, p.job_tree(), p.weapon_class, p.weapon_type) == (400, (0, 400), "claw", "swordOL")
    assert p.self_tag().shape == (17, 76)
    skills = load_skills()
    r = profile.load(JJ2_REF)
    assert (r.weapon, r.weapon_id, r.attack_speed) == ("Beginner's Garnier", 1472022, 5)
    assert r.attack_speed_now(skills, ("Claw Booster",))[0] == 5            # no Booster at the first job
    assert (r.skill("Lucky Seven").level, r.skill("Keen Eyes").level, r.skill("Nimble Body").level) == (1, 6, 3)
    assert r.skill_data("Lucky Seven", skills)["levels"]["1"]["mpCon"] == 8
    assert r.skill_data("Keen Eyes", skills)["levels"]["6"]["range"] == 100
    assert r.speed_now(skills)[0] == 100 and r.speed_now(skills, ("Nimble Feet",))[0] == 110
    assert np.array_equal(r.self_tag(), p.self_tag())


def test_a_recorded_character_is_a_frozen_profile_with_its_captures():
    """profiles/recorded/<character>-<date>.toml: the character as it was in the captures it names - what a
    recording's timings are read against (PLAN-motor E3, amended 2026-12-10). Not in the list of characters to run."""
    import tomllib
    seen = {}
    for f in sorted((ROOT / "profiles" / "recorded").glob("*.toml")):
        p = profile.load(f)
        caps = tomllib.loads(f.read_text(encoding="utf-8"))["recorded"]["captures"]
        assert caps and p.tag_path().exists() and f.stem.startswith(p.name + "-")
        for c in caps:
            assert c not in seen, f"{c} is in {seen.get(c)} and {f.name}"
            seen[c] = f.name
    assert seen["20261126_200826_2#0"] == "Beeperz-2026-11-26.toml" and seen["20261210_103325_2#0"] == \
        "Beeperz-2026-12-10.toml" and seen["20261210_001917_1#0"] == "JenkinsJob2-2026-12-10.toml"
    with pytest.raises(ProfileError) as e:
        profile.load("Nobody")
    assert "recorded" not in str(e.value) and "JenkinsJob2" in str(e.value)


def test_every_skill_the_profiles_name_is_in_the_client_files():
    skills = load_skills()
    for name in ("JenkinsJob", "Beeperz", "JenkinsJob2", MEBA, REF, JJ2_REF):
        assert profile.load(name).missing(skills) == []
    d = profile.load("JenkinsJob").skill_data("Rush", skills)
    assert d["id"] == 1301005 and d["levels"]["1"]["mpCon"] == 35


def test_speed_and_jump_are_the_base_plus_the_skills_bonus_from_the_files(tmp_path):
    skills = load_skills()
    b = profile.load(MEBA)
    assert b.speed_now(skills)[0] == 100 and b.jump_now(skills)[0] == 100          # Haste not running
    v, parts, unknown = b.speed_now(skills, active=("Haste",))
    assert (v, parts) == (110, [("Haste", 1, 10)]) and b.jump_now(skills, ("Haste",))[0] == 101
    j = profile.load(_jenkins(tmp_path))
    v, parts, unknown = j.speed_now(skills)
    assert v == 100 and unknown == ["Polearm Mastery"]                             # its level not known
    v, parts, unknown = profile.load(_jenkins(tmp_path, polearm=7)).speed_now(skills)
    assert (v, parts, unknown) == (107, [("Polearm Mastery", 7, 7)], [])


def test_a_capture_finds_the_character_as_it_was_recorded():
    """PLAN-motor M1b: a recording is read against the facts of the character that made it."""
    j = profile.recorded("20261210_001917_1#0")
    assert (j.name, j.weapon, j.captures) == ("JenkinsJob2", "Beginner's Garnier", ("20261210_001917_1#0",))
    assert profile.recorded("20261126_202434_4#0").weapon == "Meba"
    assert profile.recorded("20261210_103325_2#0").weapon == "Steel Titans"
    assert profile.recorded("20261121_000219_2#0") is None                  # the spearman's: no recorded profile
    assert profile.load("JenkinsJob2").captures == ()


def test_speed_and_jump_stop_at_the_games_caps():
    """Speed 140, Jump 120 (docs/game_rules.md A1, A3; the final state, PLAN-motor DECIDED 11)."""
    skills = load_skills()
    r = profile.load(REF)
    fast = dataclasses.replace(r, speed=125, jump=115, skills=tuple(
        dataclasses.replace(s, level=20) if s.name == "Haste" else s for s in r.skills))
    assert fast.speed_now(skills, ("Haste",))[:2] == (140, [("Haste", 20, 30)])         # 125 + 30, held to the cap
    assert fast.jump_now(skills, ("Haste",))[:2] == (120, [("Haste", 20, 10)])
    assert fast.speed_now(skills)[0] == 125 and fast.jump_now(skills)[0] == 115
    assert fast.buff_time("Haste", skills) == 300 and r.buff_time("Haste", skills) == 100
    assert r.buff_time("Lucky Seven", skills) is None and r.buff_time("Critical Throw", skills) is None


def test_a_matching_booster_running_is_two_tiers_faster():
    """The tier = the weapon's attackSpeed + a running Booster's `x` (Skill.img: -2 = "2 stages") when the Booster
    is for this weapon's class; Lucky Seven names the claw too but is no buff."""
    skills = load_skills()
    b = profile.load(MEBA)
    assert b.attack_speed_now(skills) == (3, [], [])
    assert b.attack_speed_now(skills, ("Claw Booster",)) == (1, [("Claw Booster", 1, -2)], [])
    assert b.attack_speed_now(skills, ("Haste", "Lucky Seven"))[0] == 3
    r = profile.load(REF)                                                   # a Fast (4) claw: the terminal speed
    assert (r.weapon, r.attack_speed_now(skills)[0], r.attack_speed_now(skills, ("Claw Booster",))[0]) == \
        ("Steel Titans", 4, 2)
    j = profile.load("JenkinsJob")
    assert j.attack_speed_now(skills, ("Claw Booster",))[0] == 8            # not his: no such skill in his profile
    jb = dataclasses.replace(j, skills=j.skills + (profile.Skill("Polearm Booster", "4", 1, "buff"),))
    assert jb.attack_speed_now(skills, ("Polearm Booster",))[0] == 6
    sb = dataclasses.replace(j, skills=j.skills + (profile.Skill("Spear Booster", "4", 1, "buff"),))
    assert sb.attack_speed_now(skills, ("Spear Booster",))[0] == 8          # a spear's Booster on a polearm


@pytest.mark.parametrize("name, says", [
    ("poleArm", "not a Classic World weapon name"),                         # the old type field
    ("Mithril Polearm", "the nearest: 'Mithril Pole Arm'"),
])
def test_a_wrong_weapon_name_is_refused_by_name(tmp_path, name, says):
    p = tmp_path / "X.toml"
    p.write_text(BASE.replace('"Mithril Pole Arm"', f'"{name}"'), encoding="utf-8")
    with pytest.raises(ProfileError, match=says):
        profile.load(p)
    with pytest.raises(ProfileError, match="2 weapons have that name"):
        profile.find_weapon("Twin", {"1": {"name": "Twin"}, "2": {"name": "Twin"}})


BASE = '[character]\nname = "X"\njob = 130\nspeed = 100\njump = 100\ntag = "x.npy"\nweapon = "Mithril Pole Arm"\n'


@pytest.mark.parametrize("more, says", [
    ('[[skill]]\nname = "A"\nkey = "q"\nuse = "single"\n[[basic_action]]\nname = "jump"\nkey = "q"\n', "bound twice"),
    ('[[skill]]\nname = "A"\nkey = "q"\nuse = "smash"\n', "`use`"),
    ('[[skill]]\nname = "A"\nuse = "single"\n', "`use`"),
    ('[[skill]]\nname = "A"\nkey = "q"\nuse = "single"\nlevel = "high"\n', "`level`"),
    ('[[skill]]\nname = "A"\nlevel = -1\n', "`level`"),
    ('[[skill]]\nname = "A"\nkey = "q"\nuse = "single"\nlevel = 0\n', "not learned"),      # level 0 holds no key
    ('[[item]]\nname = "?"\nkey = "end"\n', "`use` is missing"),
])
def test_a_profile_that_does_not_read_is_refused_by_name(tmp_path, more, says):
    p = tmp_path / "X.toml"
    p.write_text(BASE + more, encoding="utf-8")
    with pytest.raises(ProfileError, match=says):
        profile.load(p)


def test_level_0_is_a_passive_not_learned_known_and_adding_nothing(tmp_path):
    """Beeperz's Critical Throw (the user, 2026-12-11: level 0, now and in the recorded captures): 0 is a level that
    is known - the skill is not learned - so it adds nothing and is never named among the levels not known."""
    skills = load_skills()
    for name in ("Beeperz", MEBA, REF):
        p = profile.load(name)
        assert p.skill("Critical Throw").level == 0 and p.skill("Critical Throw").use == "passive", name
        assert p.flat()["profile.skill.Critical Throw.level"] == 0
    f = tmp_path / "X.toml"
    f.write_text(BASE + '[[skill]]\nname = "Polearm Mastery"\nlevel = 0\n', encoding="utf-8")
    x = profile.load(f)
    assert x.skill("Polearm Mastery").level == 0
    assert x.speed_now(skills) == (100, [], [])                 # no bonus, and not "level unknown" (as "?" is)
    f.write_text(BASE + '[[skill]]\nname = "Polearm Mastery"\nlevel = "?"\n', encoding="utf-8")
    assert profile.load(f).speed_now(skills) == (100, [], ["Polearm Mastery"])


def test_a_role_the_profile_lacks_is_named(tmp_path, monkeypatch):
    p = tmp_path / "X.toml"
    p.write_text(BASE, encoding="utf-8")
    monkeypatch.setitem(profile._active, "name", str(p))
    k = Keys()                                          # no role bound: Config() still builds (record needs none)
    assert k.attack is None and k.swing_keys == ("space", "c")
    assert "nothing is bound for `attack`, `basic_attack`" in k.unbound()
    assert k.unbound(()) is None


def _main_error(capsys, argv) -> str:
    from neuro import __main__ as M
    with pytest.raises(SystemExit) as e:
        M.main(argv)
    assert e.value.code == 2                            # argparse's error, not a traceback
    return capsys.readouterr().err


def test_a_command_checks_only_the_roles_it_uses(tmp_path, monkeypatch, capsys):
    """Review 2026-11-29: a profile without an MP item made every Config() raise, `record` (which presses nothing)
    too. Now the hunt names what it lacks, by argparse; `record` starts."""
    from neuro import __main__ as M
    monkeypatch.setattr("neuro.procperf.prefer_performance", lambda: "")
    text = (ROOT / "profiles" / "JenkinsJob.toml").read_text(encoding="utf-8")
    text = text.replace("../assets/", (ROOT / "assets").as_posix() + "/")
    no_mp = re.sub(r'\[\[item\]\]\nname = "Lemon"\nkey = "end"\nuse = "mp"\n', "", text)
    assert no_mp != text
    p = tmp_path / "NoMp.toml"
    p.write_text(no_mp, encoding="utf-8")
    assert "nothing is bound for `mp_potion`" in _main_error(capsys, ["run", "x", "--character", str(p)])
    import neuro.runtime.record as R
    seen = {}
    monkeypatch.setattr(R, "record", lambda out, cfg, **kw: seen.setdefault("mp", cfg.keys.mp_potion) or 0)
    assert M.main(["record", str(tmp_path), "--character", str(p)]) == 0 and seen == {"mp": None}


def test_a_bad_maple_character_is_an_argparse_error(monkeypatch, capsys):
    monkeypatch.setenv("MAPLE_CHARACTER", "Nobody")
    for cmd in (["run", "x"], ["record"], ["goto", "x"], ["watch"]):
        assert "no profile" in _main_error(capsys, cmd)


def _touch(p: Path, text: str):
    p.write_text(text, encoding="utf-8")
    st = p.stat()
    os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns + 5_000_000_000))    # a later stamp, whatever the clock's grain


def test_a_profile_edit_is_read_without_a_restart_and_gives_fact_events(tmp_path):
    """Step 6's gate: the file edited while running -> the registry holds the new values, each change a `fact`
    event with its old and new value; the derived Speed follows; a half-saved file keeps the last good profile."""
    from neuro.track import facts as F
    p = _jenkins(tmp_path)
    w = Watcher(profile.load(p), every_s=1.0)
    f = F.base()
    F.add_profile(f, w.profile)
    assert f.drain() == [] and f["key.q"] == "skill:Power Strike" and f["us.speed"] == 100
    assert w.poll(10.0) is None                                         # nothing changed
    new = re.sub(r'(name = "Polearm Mastery"[^\n]*\n)level = "\?"', r"\g<1>level = 3", p.read_text(encoding="utf-8"))
    new = new.replace('name = "Lemon"\nkey = "end"', 'name = "Lemon"\nkey = "home"')
    assert re.search(r'name = "Polearm Mastery"[^\n]*\nlevel = 3\n', new) and 'key = "home"' in new
    _touch(p, new)
    assert w.poll(10.5) is None                                         # looked at once a second
    prof = w.poll(11.5)
    assert prof is not None and prof.skill("Polearm Mastery").level == 3
    F.add_profile(f, prof, t=11.5)
    ev = {e["name"]: e for e in f.drain()}
    assert all(e["ev"] == "fact" and e["t"] == 11.5 and e["source"] for e in ev.values())
    assert (ev["profile.skill.Polearm Mastery.level"]["old"], ev["profile.skill.Polearm Mastery.level"]["new"]) == (None, 3)
    assert (ev["us.speed"]["old"], ev["us.speed"]["new"]) == (100, 103)
    assert (ev["key.role.mp_potion"]["old"], ev["key.role.mp_potion"]["new"]) == ("end", "home")
    assert ev["key.home"]["new"] == "item:Lemon"
    assert ev["skill.Polearm Mastery.numbers"]["new"]["x"] == 3
    assert "key.q" not in ev and "us.jump" not in ev and "us.air_s" not in ev      # only what changed
    assert (ev["us.walk_speed"]["old"], ev["us.walk_speed"]["new"]) == (150.0, 153.8)   # M1b: the walk follows Speed
    _touch(p, new + "\n[[skill]\nname = ")                              # saved half-written
    assert w.poll(13.0) is None and w.error and w.profile is prof
    _touch(p, new)
    assert w.poll(14.5) is None and w.error is None                     # reads again, nothing new


@pytest.mark.parametrize("save, says", [
    (lambda p, t: p.write_text(t.replace("[[skill]]", "[skill]", 1).split("[[skill]]")[0], encoding="utf-8"),
     "not a list of tables"),                                           # `[skill]` typed for `[[skill]]`
    (lambda p, t: p.write_bytes(t.replace("Lemon", "Limón").encode("cp1252")), "UnicodeDecodeError"),
    (None, "PermissionError"),                                          # the editor holds the file
])
def test_a_profile_edit_that_does_not_read_never_ends_the_hunt(tmp_path, monkeypatch, save, says):
    """Review 2026-11-29: the Watcher caught only ProfileError - a held file, a non-UTF-8 save or `[skill]` for
    `[[skill]]` raised out of Perceiver.observe. Each keeps the last good profile and is named in `error`."""
    p = _jenkins(tmp_path)
    good = profile.load(p)
    w = Watcher(good, every_s=1.0)
    text = p.read_text(encoding="utf-8")
    if save is None:
        _touch(p, text + "\n")
        real = Path.read_text
        monkeypatch.setattr(Path, "read_text", lambda self, *a, **k: (_ for _ in ()).throw(
            PermissionError(13, "held by another process")) if self == p else real(self, *a, **k))
    else:
        save(p, text)
        st = p.stat()
        os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns + 5_000_000_000))
    assert w.poll(10.0) is None and w.profile is good and says in w.error
    if save is not None:
        with pytest.raises(ProfileError):                               # load() itself names it as a ProfileError
            profile.load(p)


def test_a_recording_keeps_the_profile(tmp_path):
    from neuro.runtime import session
    s = session.facts(Config(), "test", ROOT / "assets")
    assert s["profile"]["name"] == "JenkinsJob" and "[[skill]]" in s["profile"]["text"]
    assert s["config"]["keys"]["attack"] == "q"


# ---- every re-read is said (PLAN-dashboard D1) ------------------------------------------------------------------
def test_an_edit_is_said_in_the_files_own_words_and_a_bad_one_with_its_reason(tmp_path):
    p = tmp_path / "Thief.toml"
    text = (ROOT / "profiles" / "recorded" / "JenkinsJob2-2026-12-10.toml").read_text(encoding="utf-8")
    p.write_text(text, encoding="utf-8")
    w = Watcher(profile.load(p))
    news = profile.News(w)
    level = profile.load(p).skill("Keen Eyes").level
    assert news.lines(w) == []
    up = re.sub(r'(name = "Keen Eyes"[^\n]*\nlevel = )\d+', rf"\g<1>{level + 1}", text)
    _touch(p, up)
    assert w.look().skill("Keen Eyes").level == level + 1
    assert news.lines(w) == [f"character file read: Keen Eyes {level} -> {level + 1}"] and news.lines(w) == []
    _touch(p, up + "\n[[skill]\nname = ")
    assert w.look() is None
    (line,) = news.lines(w)
    assert line.startswith("character file NOT read: ProfileError") and line.endswith("the last good one stays")
    _touch(p, up + "\n# a note\n")
    assert w.look() is None and w.error is None
    assert news.lines(w) == ["character file read: nothing in it changed"]
    p.unlink()
    assert w.look() is None and "no profile" in w.error and len(news.lines(w)) == 1 and w.look() is None
    _touch(p, text + '\n[[skill]]\nname = "Claw Mastery"\nlevel = 3\n')
    w.look()
    assert sorted(news.lines(w)[0].removeprefix("character file read: ").split(", ")) == \
        sorted([f"Keen Eyes {level + 1} -> {level}", "skill Claw Mastery added"])


def test_keen_eyes_one_level_up_lengthens_the_throw_by_the_profiles_rule(tmp_path):
    """200 px of a throw + the skill's `range` at its level (skills.json): 6 -> 100, 7 -> 110."""
    from neuro.track import facts as F
    p = tmp_path / "Thief.toml"
    text = (ROOT / "profiles" / "recorded" / "JenkinsJob2-2026-12-10.toml").read_text(encoding="utf-8")
    p.write_text(text, encoding="utf-8")
    w, f = Watcher(profile.load(p)), F.base()
    F.add_profile(f, w.profile)
    assert (w.profile.skill("Keen Eyes").level, f["us.throw_px"]) == (6, 300)
    _touch(p, re.sub(r'(name = "Keen Eyes"[^\n]*\nlevel = )6', r"\g<1>7", text))
    F.add_profile(f, w.look())
    assert f["us.throw_px"] == 310


# ---- the pet (PLAN-movement, "Decisions in force") --------------------------------------------------------------
PET = '[pet]\nloots = true\nhp = 40\nmp = 10\n'


def test_the_pet_is_the_profiles_what_it_takes_and_at_what_share_it_drinks(tmp_path):
    """One `[pet]` table: it loots, it drinks a potion at the percentage set in the game's menu (the user's setting,
    no constant of the game). A potion left out it does not drink; "?" = it drinks it, at a share not known."""
    p = tmp_path / "X.toml"
    p.write_text(BASE, encoding="utf-8")
    assert profile.load(p).pet is None and not any("pet" in k for k in profile.load(p).flat())
    p.write_text(BASE + PET, encoding="utf-8")
    pet = profile.load(p).pet
    assert (pet.loots, pet.drinks, pet.hp, pet.mp) == (True, ("hp", "mp"), 40, 10)
    p.write_text(BASE + '[pet]\nloots = false\nmp = "?"\n', encoding="utf-8")
    pet = profile.load(p).pet
    assert (pet.loots, pet.drinks, pet.hp, pet.mp) == (False, ("mp",), None, None)


def test_beeperz_has_a_pet_and_neuralz_none():
    b, was = profile.load("Beeperz").pet, profile.load("recorded/Beeperz-2026-12-22").pet
    assert (b.loots, b.drinks, b.hp, b.mp) == (True, ("hp", "mp"), 40, 10)
    assert b.seen == (("hp", "Meat", 60), ("mp", "Lemon", 50)) and was.seen == ()               # (what it did in his last hunts: the simulator's)
    # in the four key recordings it drank both, at shares that differ from one to the next: not one number
    assert (was.loots, was.drinks, was.hp, was.mp) == (True, ("hp", "mp"), None, None)
    assert profile.load("Neuralz").pet is None and profile.load("recorded/Neuralz-2026-12-22").pet is None


@pytest.mark.parametrize("more, says", [
    ('[pet]\nhp = 40\n', "`loots` is missing"),
    ('[pet]\nloots = 1\n', "`loots`"),
    ('[pet]\nloots = true\nhp = 0.4\n', "percentage"),
    ('[pet]\nloots = true\nmp = 0\n', "percentage"),
    ('[pet]\nloots = true\nmp = 101\n', "percentage"),
    ('[pet]\nloots = true\nhp = true\n', "percentage"),
    ('[pet]\nloots = true\nseen = {hp = ["Meat"]}\n', "`seen`"),
    ('[pet]\nloots = true\nseen = {hp = ["Meat", 160.0]}\n', "`seen`"),
    ('[pet]\nloots = true\ndrinks = "hp"\n', "`drinks`"),            # a word the table does not know
    ('[[pet]]\nloots = true\n', r"write it as \[pet\]"),
])
def test_a_pet_that_does_not_read_is_refused_by_name(tmp_path, more, says):
    p = tmp_path / "X.toml"
    p.write_text(BASE + more, encoding="utf-8")
    with pytest.raises(ProfileError, match=says):
        profile.load(p)


def test_a_pet_edited_or_put_away_is_said(tmp_path):
    p = tmp_path / "X.toml"
    p.write_text(BASE + PET, encoding="utf-8")
    was = profile.load(p)
    p.write_text(BASE + PET.replace("40", "55"), encoding="utf-8")
    assert profile.changes(was, profile.load(p)) == ["the pet's hp 40 -> 55"]
    p.write_text(BASE, encoding="utf-8")
    assert profile.changes(was, profile.load(p)) == ["the pet removed"]


# ------------------------------------------------------------------ level, points, gear, potions, look (PLAN-simulator step 4)
FULL = """
[character]
name = "Somebody"
job = 410
level = 34
speed = 100
jump = 100
tag = "x.npy"
weapon = "Steel Titans"
[points]
str = 4
dex = 30
int = 4
luk = 152
[gear]
worn = ["Dark Guise", {name = "Steel Sylvia", incLUK = 5}]
weapon = {incWAT = 15}
stars = ["Wolbi Throwing Stars", "Subi Throwing Stars"]
[potions]
delete = "Meat"
[look]
ids = ["00002000", "01472001"]
[[item]]
name = "?"
key = "delete"
use = "hp"
"""


def test_the_tables_of_a_character_are_read():
    p = profile.parse(tomllib.loads(FULL))
    assert (p.level, tuple(p.points), p.points.luk) == (34, (4, 30, 4, 152), 152)
    assert [(g.name, dict(g.changed)) for g in p.gear] == [("Dark Guise", {}), ("Steel Sylvia", {"incLUK": 5})] and dict(p.weapon_changed) == {"incWAT": 15}
    assert p.stars == ("Wolbi Throwing Stars", "Subi Throwing Stars") and dict(p.potions) == {"delete": "Meat"} and p.look == ("00002000", "01472001")
    f = p.flat()
    assert (f["profile.level"], f["profile.points.dex"], f["profile.gear.Steel Sylvia.incLUK"], f["profile.stars"]) == (34, 30, 5, "Wolbi Throwing Stars, Subi Throwing Stars")


def test_a_file_without_the_tables_loads_and_what_it_does_not_say_is_not_known():
    p = profile.load("JenkinsJob")
    assert (p.level, p.points, p.gear, p.stars, p.potions, p.look) == (None, None, None, None, (), None)
    assert not [k for k in p.flat() if k.startswith(("profile.level", "profile.points", "profile.gear", "profile.stars", "profile.look"))]


@pytest.mark.parametrize("was, now, says", [("level = 34", "level = 0", "level"), ("dex = 30", "dex = 3", "dex"), ("luk = 152", "", "luk"), ("incWAT = 15", "attack = 15", "attack"),
                                            ('ids = ["00002000", "01472001"]', "ids = [2000]", "ids"), ('delete = "Meat"', 'home = "Meat"', "home"),
                                            ('{name = "Steel Sylvia", incLUK = 5}', "5", "worn")])
def test_a_table_that_cannot_be_is_refused_by_name(was, now, says):
    assert FULL.count(was) == 1
    with pytest.raises(profile.ProfileError, match=says):
        profile.parse(tomllib.loads(FULL.replace(was, now)))


def test_every_name_in_the_characters_files_is_the_clients():
    from neuro.gamedata import load_equips
    d = load_equips()
    equips, potions = ({v["name"] for v in d[k].values()} for k in ("equips", "potions"))
    files = [*profile.PROFILES.glob("*.toml"), *(profile.PROFILES / "recorded").glob("*.toml")]
    with_level = 0
    for f in files:
        p = profile.load(f)
        assert {g.name for g in p.gear or ()} | set(p.stars or ()) <= equips and {n for _, n in p.potions} <= potions, f
        if p.level is not None:
            with_level += 1
            assert sum(p.points) == 20 + 5 * p.level, f
    assert with_level == len(files) - 1                                 # (all but the warrior)


def test_the_pets_name_is_the_clients_and_the_food_an_item(tmp_path):
    p = tmp_path / "X.toml"
    p.write_text(BASE + PET + 'name = "Black Kitty"\n', encoding="utf-8")
    got = profile.load(p)
    assert got.pet.name == "Black Kitty" and got.flat()["profile.pet.name"] == "Black Kitty" and not got.feeds    # (no food on a key)
    p.write_text(BASE + PET, encoding="utf-8")
    assert profile.load(p).pet.name is None and "profile.pet.name" not in profile.load(p).flat()
    p.write_text(BASE + PET + 'name = "Black Kity"\n', encoding="utf-8")
    with pytest.raises(ProfileError, match="Black Kitty"):                    # refused, the nearest names given
        profile.load(p)
    p.write_text(BASE + PET + "name = 5\n", encoding="utf-8")
    with pytest.raises(ProfileError, match="`name`"):
        profile.load(p)


def test_beeperz_feeds_his_kitty_from_page_down():
    b = profile.load("Beeperz")
    assert b.pet.name == "Black Kitty" and b.feeds
    assert [(i.name, i.key) for i in b.items if i.use == "pet"] == [("Pet Food", "pagedown")]
    assert not profile.load("Neuralz").feeds
