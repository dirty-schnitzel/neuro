"""The menu's copy of a run's settings (PLAN-simulator step 8, neuro/sim/app/setup.py): every value changes what it should and nothing else, comes back without a trace, says why it is
refused; no profile is written."""
import dataclasses
import hashlib
import json
from pathlib import Path

import pytest

from neuro import profile
from neuro.sim.app import setup as U
from neuro.sim.app.setup import Setup
from neuro.sim.settings import Settings
from neuro.sim.sheet import Refused, Sheet, find
from neuro.sim.world import map_of

REPO = Path(__file__).resolve().parents[1]
HG2, LINE1, ANT4 = 10001011, 10003061, 10005063


def files():
    return {str(f): hashlib.sha256(f.read_bytes()).hexdigest() for f in (REPO / "profiles").rglob("*") if f.is_file()}


def flat(d, at=""):
    out = {}
    for k, v in d.items():
        out |= flat(v, f"{at}{k}.") if isinstance(v, dict) and v else {f"{at}{k}": v}
    return out


def dict_of(q):
    return flat(q.settings("the bot").to_dict())


def fields(q):
    """Every value of the menu."""
    kinds = [f for k in map_of(q.s.map).files for f in q.kind(k)]
    return q.environment() + kinds + q.character_fields() + q.bot() + [q.tune("utility.walk_on"), q.tune("utility.leash_s"), q.tune("motor.style")]


def another(f):
    """Its value changed as the user would -> why not, or None."""
    if f.how == "pick":
        if f.id.endswith("marks"):
            return f.put([i.value for i in f.find("")][:2])
        return f.put(next(i.value for i in f.find("") if i.value != f.get() and not i.on and not i.warn))
    if f.how == "type":
        return f.type(", ".join(str(x + 1) for x in f.get()) if isinstance(f.get(), list) else "another")
    why = f.step(+1)
    return why if f.changed() or f.id in ("seed", "seconds") else f.step(-1)


ONE = {"spawning.capacity"}


@pytest.mark.parametrize("who, where", [("Beeperz", LINE1), ("Neuralz", HG2), ("JenkinsJob2", ANT4)])
def test_every_field_changes_its_own_place_in_the_file_and_comes_back_without_a_trace(who, where):
    q = Setup(where, who)
    was, before, n = files(), dict_of(q), 0
    ids = [f.id for f in fields(q)]
    assert len(ids) == len(set(ids)) > 90
    for id in ids:
        f = next(f for f in fields(q) if f.id == id)
        assert not f.changed() and f.shown() == f.real(), id
        if f.id == "player.options.style" or ".many" in id and f.get() == 0 and "potions" in id:                # (there is one style)
            continue
        assert another(f) is None, id
        now = dict_of(q)
        diff = {k for k in {*now, *before} if now.get(k) != before.get(k)}
        path = id.removesuffix(".many")
        for cut, there in (("character.changes.gear.worn.", "character.changes.gear.worn"), ("character.changes.stars.", "character.changes.stars"), ("character.buffs.", "character.buffs"),
                           ("player.options.tune.", "player.options.tune")):
            path = there if path.startswith(cut) else path
        assert diff and all(k == path or k.startswith(path) or path.startswith(k + ".") or k.startswith(path.rpartition(".")[0]) and path.startswith(("character.changes.points", "mobs.kinds"))
                            for k in diff), (id, diff)
        there = [f.id for f in q.changed()]
        real = id in ("seed", "seconds")                                                                        # (nothing the game would say about these)
        assert there == ([] if real else [id]), (id, there)
        Settings.from_dict(json.loads(json.dumps(q.settings("the bot").to_dict())))
        f = next(f for f in fields(q) + q.tuned() if f.id == id)
        if real:
            q.s = dataclasses.replace(q.s, **{id: before[id]})
        else:
            assert f.undo() is None, id
        assert dict_of(q) == before and q.changed() == [], id
        n += 1
    assert n > 85 and files() == was


def test_every_change_of_the_environment_is_marked_in_the_result():
    """Gate (c): what a result, a picture and a table say (Settings.changed)."""
    q = Setup(HG2, "Neuralz")
    for f in q.environment() + [f for k in map_of(HG2).files for f in q.kind(k)]:
        if f.id in ("start", "seed", "seconds"):                        # (which floor, which luck, how long: the game has them all)
            continue
        assert q.s.changed() == [] and another(f) is None
        assert len(q.s.changed()) == 1, f.id
        assert f.undo() is None
    for f in q.character_fields():
        if f.id == "character.exp" or not f.changed() and f.how == "step" and f.get() == 0 and "potions" in f.id:
            continue
        another(f)
        assert len(q.s.changed()) == 1, f.id
        q.undo_all()


def test_a_value_out_of_its_range_is_refused_in_words_and_nothing_is_changed():
    q = Setup(LINE1, "Beeperz")
    was = dict_of(q)
    for id, text, word in (("mobs.every.speed", "0", "from x 0.1 to x 20"), ("mobs.every.hp", "fast", "is no number"), ("fill", "2.5", "a whole number"), ("fill", "-1", "from 0"),
                           ("spawning.round_s", "0", "0.5 s"), ("delays.picture", "9000", "from 0 ms to 2,000 ms"), ("seconds", "0", "1 s")):
        why = q.field(id).type(text)
        assert why and word in why and why[0].isupper() | (why[0] == "'") and "settings." not in why, (id, why)
    assert "10 to 100" in q.level().type("200").replace("from ", "") and q.points()[1].type("3")
    assert "stack" in q._put_stacks([]) and dict_of(q) == was


def test_numbers_are_typed_in_the_units_they_are_shown_in():
    q = Setup(LINE1, "Beeperz")
    q.field("delays.picture").type("60"), q.field("mobs.every.speed").type("x 1.25"), q.field("mobs.every.hp").type("1,5")
    assert (q.s.delays.picture, q.s.mobs.every.speed, q.s.mobs.every.hp) == (0.06, 1.25, 1.5)
    assert [q.field(k).shown() for k in ("delays.picture", "mobs.every.speed", "mobs.every.hp")] == ["60 ms", "x 1.25", "x 1.5"]
    f = q.field("mobs.every.speed")
    assert f.step(1) is None and q.s.mobs.every.speed == 1.3 and f.step(-1) is None and q.s.mobs.every.speed == 1.2                # (from between two steps to the next one)


def test_the_number_of_mobs_says_where_it_is_from():
    q = Setup(HG2, "Neuralz")
    f = q.field("fill")
    assert f.shown() == "15  (the formula)" and f.type("13") is None and "counted in a hunt" in f.shown() and q.s.changed() == [] and f.changed()
    assert f.type("15") is None and q.s.fill is None and f.step(1) is None and q.s.fill == 16 and q.s.changed()


def test_a_level_moves_the_points_unless_they_are_set_by_hand():
    q = Setup(LINE1, "Neuralz")
    p = lambda: tuple(q.sheet.prof.points)                                                                                  # noqa: E731
    assert q.level().type("20") is None and p() == (4, 20, 4, 92) and [f.id for f in q.changed()] == ["character.changes.level"] and q.points_left() == 0
    luk = q.points()[3]
    assert luk.type("80") is None and q.points_left() == 12 and luk.changed() and luk.real() == "92"
    assert q.level().type("21") is None and p() == (4, 20, 4, 80) and q.points_left() == 17
    assert q.level().undo() is None and q.s.character.changes == {"points": {"str": 4, "dex": 20, "int": 4, "luk": 80}}
    q.undo_all()
    assert q.s.character.changes == {}


def test_what_follows_from_the_character_follows():
    q = Setup(LINE1, "Beeperz")
    hp, walk = q.sheet.hp, q.sheet.now().walk
    q.level().type("50"), next(f for f in q.skills() if f.label == "Haste").type("20"), next(f for f in q.always() if "Haste" in f.label).step(1)
    assert q.sheet.hp > hp and q.sheet.now().walk > walk and q.sheet.now() == Sheet("Beeperz", q.s.character.changes, ("Haste",)).now()


def test_another_piece_takes_the_place_of_the_one_in_its_slot():
    q = Setup(LINE1, "Neuralz")
    slots = lambda: [s for _, s, n, _ in q.worn() if n]                                                                     # noqa: E731
    assert slots() == ["Cap", "Coat", "Pants", "Shoes", "Weapon"]
    robe = next(i.value for i in q.gear("", ("Longcoat",)))
    assert q.put_on(robe) is None and slots() == ["Cap", "Longcoat", "Shoes", "Weapon"]
    f = next(q.piece(i) for i, s, *_ in q.worn() if s == "Longcoat")
    assert f.changed() and f.real() == "Undershirt, Blue Jean Shorts" and f.undo() is None and slots() == ["Cap", "Coat", "Pants", "Shoes", "Weapon"] and q.changed() == []
    q.take_off(next(i for i, s, *_ in q.worn() if s == "Cap"))
    f = next(q.piece(i) for i, s, *_ in q.worn() if s == "Cap")
    assert f.shown() == "nothing" and f.changed() and f.real() == "Brown Skullcap" and f.undo() is None and q.changed() == []
    q.put_on("Work Gloves")
    assert [f.real() for f in q.changed()] == ["nothing"] and q.changed()[0].undo() is None and q.changed() == []
    assert q.piece(None).put("Meba") is None and q.sheet.prof.weapon == "Meba" and "Meba" in q.s.changed()[0]
    assert next(f for f in q.numbers(None) if f.label == "weapon attack").type("30") is None and q.sheet.worn[-1][2]["incWAT"] == 30
    assert q.piece(None).undo() is None and q.s.character.changes == {}


def test_the_search_finds_gear_by_any_part_of_its_name_and_marks_what_he_cannot_wear():
    q = Setup(LINE1, "Neuralz")
    got = q.gear("titans", ("Weapon",))
    assert [i.text for i in got] == ["Gold Titans", "Mithril Titans", "Steel Titans"] and "weapon attack" in got[0].more
    claws = q.gear("", ("Weapon",))
    assert len(claws) > 25 and any("level 70" in i.warn for i in claws) and [bool(i.warn) for i in claws] == sorted(bool(i.warn) for i in claws)
    assert q.gear("no such thing") == [] and any(i.warn == "another class" for i in q.gear("", ("Cap",)))
    for i in q.gear(""):
        find("worn", i.value)                                           # (every one of them can be taken)


def test_every_claw_star_and_potion_can_be_chosen():
    q = Setup(LINE1, "Beeperz")
    for i in q.gear("", ("Weapon",)):
        assert q.piece(None).put(i.value) is None, i.text
    for i in q.stars(""):
        assert q.stack(0)[0].put(i.value) is None, i.text
    for r in q.potion_roles():
        for i in q.drinks(""):
            assert q.potion(r)[0].put(i.value) is None and i.more, i.text


def test_stacks_of_stars_in_the_order_they_are_thrown():
    q = Setup(LINE1, "Beeperz")
    assert q.stacks() == [["Wolbi Throwing Stars", None]] and q.add_stack("Ilbi Throwing Stars") is None and q.stacks()[1] == ["Ilbi Throwing Stars", 800]
    assert q.stack(0)[1].type("500") is None and "Wolbi Throwing Stars x 500, Ilbi Throwing Stars x 800" in q.s.changed()[0]
    assert q.stack(1)[0].undo() is None and q.stack(0)[1].undo() is None and q.changed() == []
    assert q.drop_stack(0) and q.stacks() == [["Wolbi Throwing Stars", None]]                                   # (not the last one)


def test_another_map_takes_its_own_numbers_along_and_another_character_his():
    q = Setup(HG2, "Neuralz")
    q.field("fill").type("30"), q.field("start").step(1), q.kind(next(iter(map_of(HG2).files)))[0].type("2"), q.field("mobs.every.speed").type("2")
    q.bot()[0].put([q.floors("")[0].value])
    assert q.choose_map(ANT4) is None
    assert (q.s.fill, q.s.start, q.s.mobs.kinds, q.s.mobs.every.speed, q.options) == (None, None, {}, 2.0, {"buffs": True})
    q.level().type("20")
    assert q.choose_character("Beeperz") is None and q.s.character.changes == {} and q.level().shown() == str(q.sheet.stats.level) != "20"
    n = q.n
    assert "only star throwers" in q.choose_character("JenkinsJob") and q.s.character.profile == "Beeperz" and q.n == n
    with pytest.raises(Refused, match="star throwers"):
        Setup(HG2, "JenkinsJob")


def test_the_options_are_the_bots_own():
    from neuro.sim.players.brain import Options
    assert U.OPTIONS == {f.name: getattr(Options(), f.name) for f in dataclasses.fields(Options)}
    q = Setup(HG2, "Neuralz")
    q.tune("utility.walk_on").step(1), q.bot()[1].type("0.5")
    s = q.settings("the bot")
    assert s.player.name == "brain" and s.player.options == {"buffs": True, "likeness": 0.5, "tune": {"utility.walk_on": False}}
    cfg = Options.of(s.player.options).config()
    assert cfg.utility.walk_on is False and q.settings("you").player.name == "user"
    assert not any(i.text.startswith(("keys.", "safety.")) for i in q.tunable("")) and q.tunable("utility walk_on")[0].text == "utility.walk_on" and q.tunable("utility walk_on")[0].on
    assert q.tune("utility.leash_s").type("3") and q.tune("utility.leash_s").type("5, 9.5") is None and q.options["tune"]["utility.leash_s"] == [5, 9.5]
    assert len(q.tunable("")) > 250


def test_a_saved_file_comes_back_as_it_was(tmp_path):
    q = Setup(HG2, "Neuralz", 7)
    q.level().type("22"), q.field("mobs.every.exp").type("2"), q.field("fill").type("20"), q.bot()[1].type("0.3")
    q.settings("the bot").save(tmp_path / "s.json")
    s, r = Settings.load(tmp_path / "s.json"), Setup(LINE1, "Beeperz")
    r.take(s), r.take_options(s.player.options)
    assert r.settings("the bot") == q.settings("the bot") == s and [f.id for f in r.changed()] == [f.id for f in q.changed()]
    s.start = 987654
    assert "no floor" in r.take(s) and r.s.start is None


def test_no_profile_knows_of_any_of_it():
    assert profile.load("Neuralz").level == 15
