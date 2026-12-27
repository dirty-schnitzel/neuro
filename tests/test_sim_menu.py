"""The menu's pages as rows and keys (PLAN-simulator step 8, neuro/sim/app/menu.py), with no window: every value on every page by the keyboard, what is refused, the lists, the experiments' set-up;
and that all of it fits on its plate (board.py)."""
import json
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PySide6.QtWidgets import QApplication

from neuro.sim import maps as M
from neuro.sim.app import board as B
from neuro.sim.app.lab import Lab
from neuro.sim.app.menu import PAGES, ROOM, SPEEDS, Menu
from neuro.sim.app.prefs import Prefs
from neuro.sim.app.setup import Choice, Number, Setup, Switch
from neuro.sim.settings import Settings

QT = QApplication.instance() or QApplication([])
HG2, LINE1, ANT4 = 10001011, 10003061, 10005063


def menu(tmp_path, map_id=LINE1, who="Beeperz", seed=1):
    m = Menu(Setup(map_id, who, seed), Lab(tmp_path / "bank" / "work" / "sim"), Prefs(tmp_path / "app.json"))
    m.playing = m.settings()
    return m


@pytest.fixture
def m(tmp_path):
    return menu(tmp_path)


def keys(m, *names):
    return [m.key(n, n if len(n) == 1 else "") for n in names][-1]


def typed(m, text):
    for c in text:
        m.key("space" if c == " " else c.lower(), c)


def to(m, text):
    m.key("home")
    for _ in range(300):
        r = m.row()
        if r is not None and (r.field.id if r.field else r.text).startswith(text) or r is not None and r.text.startswith(text):
            return r
        m.key("down")
    raise AssertionError(f"no row {text!r}: {[r.text for r in m.rows()]}")


# ---- the pages --------------------------------------------------------------------------------------------------------------
def test_tab_goes_through_all_pages_and_back(m):
    seen = []
    for _ in PAGES:
        m.key("tab")
        seen.append(m.page)
    assert seen == [p for p, _ in PAGES][1:] + ["play"] and m.key("tab", shift=True) is None and m.page == "saved"
    assert m.key("esc") == "go on"


def test_every_value_of_every_page_is_changed_by_a_key_marked_and_put_back_by_another(tmp_path):
    """Also in the pages under a page: a piece of gear, a kind of mob."""
    m, n = menu(tmp_path, HG2, "Neuralz"), 0
    before = m.settings().to_dict()

    def through():
        nonlocal n
        for i in range(len(m.rows())):
            r = m.rows()[i]
            if r.field is None or r.kind != "value" or r.field.id in ("who", "speed", "scale", "character.profile", "seed", "seconds") or r.field.id.startswith(("side", "key.")) or r.field.id in (
                    "runs", "first", "workers", "beside", "keep", "name", "kept_as"):
                continue
            m.at[m.where] = i
            f, was = r.field, m.settings().to_dict()
            for key in ("right", "left", "left"):
                if isinstance(f, (Number, Switch, Choice)) and not m.rows()[i].field.changed():
                    m.key(key)
            if f.how == "pick":
                m.key("enter")
                k = next(k for k, q in enumerate(m.list.items) if not q.on and not q.warn)
                m.list.at = k
                m.key("enter")
                m.key("esc") if m.list is not None else None
            r = m.rows()[i]                             # (read anew: the change is told by the rows)
            if r.field.id.endswith("style") or not r.field.changed() and ".many" in f.id:
                continue
            assert r.changed() and m.settings().to_dict() != was, f.id
            assert m.row().field.id == f.id
            m.key("backspace")
            assert m.settings().to_dict() == was and not m.rows()[i].changed(), f.id
            n += 1
    for page in ("character", "environment", "bot"):
        m.go(page)
        through()
        for i in range(len(m.rows())):
            if m.rows()[i].kind == "open":
                m.at[m.where] = i
                m.key("enter")
                through()
                m.key("esc")
                assert m.page == page and not m.sub
    assert n > 110 and m.settings().to_dict() == before


def test_a_number_is_typed_and_a_wrong_one_refused_in_words(m):
    m.go("environment")
    to(m, "mobs.every.speed")
    typed(m, "1.5"), m.key("enter")
    assert m.q.s.mobs.every.speed == 1.5 and m.typing is None
    typed(m, "99"), m.key("enter")
    assert m.q.s.mobs.every.speed == 1.5 and m.warns and "from x 0.1 to x 20" in m.said
    typed(m, "7"), m.key("backspace"), m.key("backspace"), m.key("enter")               # (nothing typed: nothing changed)
    typed(m, "3"), m.key("esc")
    assert m.q.s.mobs.every.speed == 1.5 and m.page == "environment"
    m.key("backspace")
    assert m.q.changed() == []


def test_typing_and_going_down_takes_what_was_typed(m):
    m.go("environment")
    to(m, "mobs.every.hp"), typed(m, "2"), m.key("down")
    assert m.q.s.mobs.every.hp == 2.0 and m.row().field.id == "mobs.every.exp"


def test_the_play_page_lists_every_change_and_puts_all_back(m):
    assert not m.waiting() and "Everything is as the game" in " ".join(r.text for r in m.rows())
    m.q.field("mobs.every.hp").type("2"), m.q.level().type("40"), m.q.bot()[1].type("0.5")
    text = [r.field.id for r in m.rows() if r.field is not None]
    assert text[-3:] == ["mobs.every.hp", "character.changes.level", "player.options.likeness"] and m.waiting()
    to(m, "mobs.every.hp"), m.key("backspace")
    assert m.q.s.mobs.every.hp == 1.0
    to(m, "Put everything back"), m.key("enter")
    assert m.q.changed() == [] and not m.waiting()
    to(m, "New run")
    assert m.key("enter") == "play" and to(m, "Quit") and m.key("enter") == "quit" and to(m, "Go on") and m.key("enter") == "go on"


def test_the_speed_is_the_bots(m):
    to(m, "speed"), m.key("right")
    assert m.speed == 1.0
    to(m, "who"), m.key("right"), to(m, "speed")
    got = [m.speed]
    for _ in range(4):
        m.key("right")
        got.append(m.speed)
    assert got == [1.0, 2.0, 4.0, 8.0, 16.0] == list(SPEEDS[2:]) and m.settings().player.name == "brain"
    to(m, "who"), m.key("right")
    assert m.speed == 1.0 and m.settings().player.name == "user"


# ---- lists ------------------------------------------------------------------------------------------------------------------
def test_a_map_is_searched_shown_and_chosen(m):
    m.go("map")
    assert len(m.list.items) == len(M.maps()) and m.list.items[m.list.at].value == LINE1 and m.list.items[m.list.at].on
    typed(m, "henesys hunting")
    assert [i.text for i in m.list.items][:2] == ["Henesys Hunting Ground II", "Henesys Hunting Ground I"] and m.q.s.map == LINE1
    i = next(k for k, q in enumerate(m.list.items) if q.value == HG2)
    m.list.at = i
    side = json.dumps(m.side())
    assert "Holds 15 mobs" in side and "13 and 12" in side and "Orange Mushroom" in side
    m.key("enter")
    assert m.q.s.map == HG2 and m.page == "play" and m.row().text.startswith("New run") and "Henesys" in m.said
    m.go("map"), typed(m, "zzz")
    assert m.list.items == [] and m.side()[0][1] == "nothing is called that" and m.key("enter") is None and m.key("esc") is None and m.list.query == "" and m.key("esc") == "go on"


def test_a_map_says_beside_it_what_the_simulator_does_not_do(m):
    m.go("map")
    for word, what in (("dilapidated tomb", "come back"), ("cursed sanctuary", "cannot"), ("subway depot", "party quest")):
        typed(m, word)
        text = json.dumps(m.side())
        assert "What the simulator does not do here" in text and (what in text or word == "cursed sanctuary"), text
        m.key("esc")


def test_a_character_nobody_can_play_is_refused_with_the_reason(m):
    m.go("character")
    to(m, "character.profile"), m.key("enter"), typed(m, "jenkinsjob")
    names = [i.value for i in m.list.items]
    assert names[:2] == ["JenkinsJob2", "JenkinsJob"] and "star throwers" in m.list.items[1].warn
    m.key("down"), m.key("enter")
    assert m.list is not None and "star throwers" in m.said and m.q.s.character.profile == "Beeperz"
    m.key("up"), m.key("enter")
    assert m.q.s.character.profile == "JenkinsJob2" and m.list is None


def test_floors_are_marked_one_by_one(m):
    m.go("bot")
    to(m, "player.options.marks"), m.key("enter")
    a, b = m.list.items[0].value, m.list.items[1].value
    keys(m, "home", "enter", "down", "enter")
    assert m.q.options["marks"] == sorted((a, b)) and m.list.items[1].on
    keys(m, "enter")
    assert m.q.options["marks"] == [a]
    m.key("home"), m.key("enter")
    assert "marks" not in m.q.options and m.list is not None
    m.key("esc")
    assert m.list is None and m.page == "bot"


def test_a_piece_of_gear_is_searched_and_its_numbers_changed(m):
    m.go("character")
    to(m, "cap"), m.key("enter")
    assert m.sub == [("piece", 0)] and m.title() == "Gear: Dark Guise"
    to(m, "LUK") if False else None
    i = next(i for i, r in enumerate(m.rows()) if r.text == "LUK")
    m.at[m.where] = i
    typed(m, "9"), m.key("enter")
    assert "Dark Guise (incLUK 9)" in m.q.s.changed()[0]
    m.key("esc")
    r = to(m, "cap")
    assert r.changed() and "LUK 3" in r.real and m.key("backspace") is None and m.q.changed() == []
    to(m, "Put on something else"), m.key("enter"), typed(m, "work gloves"), m.key("enter")
    assert any(r.text == "glove" and "Work Gloves" in r.more for r in m.rows())
    to(m, "glove"), m.key("enter"), to(m, "Take it off"), m.key("enter")
    assert not m.sub and to(m, "glove").more.startswith("nothing") and m.row().real == "Steel Sylvia" and m.key("backspace") is None and m.q.changed() == []


def test_gear_without_a_picture_says_so_and_how_it_gets_one(m):
    from neuro.sim.draw import figure as F
    m.go("character")
    assert m.command() == "" and "not drawn" not in json.dumps(m.side())
    was, F.LOOK = F.LOOK, F.LOOK / "nothing here"
    try:
        m.q.piece(None).put("Meba")
        text = json.dumps(m.side())
        assert "(counts, is not drawn)" in m.q.gear("meba")[0].more and "export_look.ps1 -Ids 01472007" in m.command()
    finally:
        F.LOOK = was
    assert "Counts, but is not drawn: Meba" in text and "Ctrl+C" in text


def test_what_he_cannot_wear_yet_is_marked_and_not_refused(m):
    m.q.piece(None).put("Black Scarab")
    m.go("character")
    assert to(m, "weapon").warn and "he cannot wear it yet" in json.dumps(m.side()) and m.q.sheet.prof.weapon == "Black Scarab"


def test_any_value_of_the_bots_config_can_be_changed(m):
    m.go("bot")
    to(m, "Change another value"), m.key("enter"), typed(m, "walk_on"), m.key("enter")
    assert m.q.options["tune"] == {"utility.walk_on": False}
    to(m, "Change another value"), m.key("enter"), typed(m, "leash_s"), m.key("enter")
    assert m.row().text == "utility.leash_s" and m.typing == ""
    typed(m, "5, 9"), m.key("enter")
    assert m.q.options["tune"]["utility.leash_s"] == [5, 9]
    m.key("backspace"), to(m, "utility.walk_on"), m.key("backspace")
    assert "tune" not in m.q.options


# ---- the controls -----------------------------------------------------------------------------------------------------------
def test_a_key_is_given_by_pressing_it(m):
    m.go("controls")
    to(m, "jump"), m.key("enter")
    assert m.binding == "jump" and m.key("esc") is None and m.binding is None and not m.prefs.keys
    m.key("enter"), m.key("x")
    assert m.prefs.keys == {"Beeperz": {"jump": "x"}} and m.row().changed() and m.row().field.real() == "shift"
    m.key("enter"), m.key("space")
    assert "throw" in m.said and m.prefs.keys == {"Beeperz": {"jump": "space", "attack": "x"}}
    m.key("enter"), m.key("f11")
    assert "program's own" in m.said and m.warns
    m.key("backspace"), to(m, "throw"), m.key("backspace")
    assert not m.prefs.keys


def test_the_windows_size_is_told_to_the_window(m):
    m.go("controls")
    to(m, "size")
    assert m.key("right") == "size" and m.prefs.scale == 1.25


# ---- experiments ------------------------------------------------------------------------------------------------------------
def test_an_experiment_compares_what_was_changed_with_the_game_by_itself(m, monkeypatch):
    got = {}
    monkeypatch.setattr(m.lab, "start", lambda *a: got.update(dict(zip(("name", "sides", "seeds", "workers", "beside", "keep"), a))) and None)
    m.go("experiment")
    to(m, "Start"), m.key("enter")
    assert set(got["sides"]) == {"setting"} and got["sides"]["setting"].player.options == {"buffs": True} and got["seeds"] == list(range(1, 41)) and got["workers"] == 4 and not got["beside"]
    m.q.field("mobs.every.hp").type("2"), m.q.bot()[1].type("0.5")
    to(m, "runs of each"), typed(m, "3"), m.key("enter"), to(m, "first seed"), typed(m, "7"), m.key("enter"), to(m, "a run lasts"), typed(m, "120"), m.key("enter")
    to(m, "name"), typed(m, "Twice the HP"), m.key("enter"), to(m, "Start"), m.key("enter")
    a, b = got["sides"]["A"], got["sides"]["B"]
    assert m.row().field.id == "side.a"
    assert got["name"] == "Twice the HP" and got["seeds"] == [7, 8, 9] and a.changed() == [] and b.changed() == ["mobs.hp x 2"] and b.player.options["likeness"] == 0.5
    assert a.seconds == b.seconds == 120 and a.again_s is None and a.player.name == b.player.name == "brain" and "Started" in m.said


def test_saved_settings_can_be_a_side_of_an_experiment(m, monkeypatch):
    m.q.field("fill").type("30")
    m.go("saved"), to(m, "Save"), m.key("enter")
    assert "needs a name" in m.said
    to(m, "name"), typed(m, "Full"), m.key("enter"), to(m, "Save"), m.key("enter")
    assert m.lab.kept() == ["Full"] and "Saved as" in m.said and Settings.load(m.lab.root / "setups" / "Full.json").fill == 30
    m.key("enter")
    assert "once more" in m.said
    m.q.undo_all()
    m.go("experiment")
    to(m, "side.b")
    for _ in range(9):
        if "saved: Full" in m.row().field.shown():
            break
        m.key("right")
    assert m._of_sides() == ("menu", "saved: Full")
    s = m._source("saved: Full")
    assert s.fill == 30 and s.player.name == "brain" and s.player.options == {"buffs": True}
    m._side(1, "menu")
    assert "the same" in m.start()
    m.go("saved"), to(m, "Full"), m.key("enter")
    assert m.q.s.fill == 30
    m.key("delete")
    assert m.lab.kept() == ["Full"] and "once more" in m.said
    m.key("delete")
    assert m.lab.kept() == [] and "is gone" in m.said


def a_result(m, whole=True):
    """An experiment's folder with made-up runs."""
    from neuro.sim import experiment as X
    from neuro.sim import measures as Q
    a, b = m.q.settings("the bot"), m.q.settings("the bot")
    b.mobs.every.hp = 2.0
    d = m.lab.root / "x"
    d.mkdir(parents=True)
    r = {"name": "x", "simulated": True, "settings": {"A": a.to_dict(), "B": b.to_dict()}, "engine": "e", "changed": {}, "seeds": [4, 5, 6], "apart": X.apart(a, b)}
    rows = [{"setting": k, "seed": n, "error": None, "seconds": 300.0, "stop": None, "died": None, "fell": None, "marks": [], "fill": 16, "by": {},
             "figures": {**{f: 1.0 for f in Q.FIGURES}, "EXP an hour": 1000.0 * n + 500 * (k == "B")}} for n in ([4, 5, 6] if whole else [4]) for k in "AB"]
    (d / "result.json").write_text(json.dumps(r), encoding="utf-8")
    (d / "runs.jsonl").write_text("".join(json.dumps(q) + "\n" for q in rows), encoding="utf-8")


def test_a_result_is_shown_exported_and_its_settings_taken(m):
    m.go("results")
    assert "No experiment" in m.rows()[0].text
    a_result(m)
    m.go("results")
    assert "Beeperz" in m.rows()[0].more and "6 of 6" in m.rows()[0].more
    m.key("enter")
    assert m.title() == "Result: x" and m.table and m.key("right") is None and not m.table
    m.key("e")
    assert "exports" in m.said and (m.lab.root / "exports" / "x" / "table.png").exists() is False or (m.lab.root / "exports" / "x" / "runs.csv").exists()
    assert m.key("g") is None and m.page == "results"
    m.key("b")
    assert m.page == "play" and m.q.s.mobs.every.hp == 2.0 and m.key("enter") == "play"
    m.go("results"), m.key("enter")
    assert m.key("w") == "play" and m.who == "the bot" and m.settings().seed == 4 and m.q.s.mobs.every.hp == 1.0


def test_one_that_is_not_over_shows_what_is_there_and_can_go_on(m, monkeypatch):
    a_result(m, whole=False)
    m.go("results")
    assert m.rows()[0].warn and "2 of 6" in m.rows()[0].more
    m.key("enter")
    m.key("g")
    assert "not started here" in m.said and m.sub
    monkeypatch.setattr(m.lab, "go_on", lambda name: None)
    m.key("g")
    assert m.page == "experiment"


# ---- the plate --------------------------------------------------------------------------------------------------------------
def test_the_marked_row_is_always_in_sight(m):
    for page, _ in PAGES:
        m.go(page)
        for k in ("end", "up", "home", "down", "pagedown", "pagedown", "pageup"):
            m.key(k)
            if m.list is not None:
                assert m.list.top <= m.list.at < m.list.top + ROOM - 2
            elif any(r.lives for r in m.rows()):
                assert m.top[m.where] <= m.at[m.where] < m.top[m.where] + ROOM and m.rows()[m.at[m.where]].lives, (page, k)
        for n in (3, 3, -3, 50, -50):
            m.wheel(n)
            if m.list is None and any(r.lives for r in m.rows()):
                assert m.top[m.where] <= m.at[m.where] < m.top[m.where] + ROOM, page


def test_every_page_is_drawn_and_what_lies_under_the_mouse_is_what_the_keys_do(m):
    b = B.Board()
    a_result(m)
    for page, _ in PAGES:
        m.go(page)
        q = b.image(m)
        assert (q.width(), q.height()) == (B.W, B.H) and b.hits, page
        assert all(r.x() >= 0 and r.y() >= 0 and r.right() < B.W and r.bottom() < B.H for r, *_ in b.hits), page
        for r, what, i in list(b.hits):
            if what in ("row", "item"):
                assert b.hit(m, r.x() + 6, r.center().y())[:2] == (what, i)
    n = m.n
    b.image(m)
    was = b._of
    b.image(m)
    assert b._of == was and m.n == n                                    # (nothing new: not drawn again)
    m.go("results"), m.key("enter")
    for _ in range(2):
        b.image(m)
        m.key("end"), b.image(m), m.key("t")
    m.waits = "wait"
    assert m.key("esc") is None and m.do("page", "map") is None and m.page == "results"


def test_every_offered_map_can_be_shown_beside_the_list(m):
    b = B.Board()
    m.go("map")
    for i in range(0, len(m.list.items), 9):
        m.list.at = i
        m.n += 1
        b.image(m)


def test_a_page_is_drawn_once_for_as_long_as_it_stays_the_same(m, monkeypatch):
    b, n = B.Board(), []
    draw = b._draw
    monkeypatch.setattr(b, "_draw", lambda q: (n.append(1), draw(q)))
    b.image(m), b.image(m), b.hit(m, 5, 5)
    assert len(n) == 1
    m.key("down"), b.image(m)
    assert len(n) == 2


def test_the_numbers_beside_the_character_are_what_the_world_draws(m):
    """The least and the most of a star (Sheet.star_span) against 4,000 stars at a mob."""
    import random
    s, r = m.q.sheet, random.Random(1)
    a = s.against(14)
    v = [n / a.leaves for _ in range(2000) for n, critical in s.blows(14, s.stars[0], r) if n is not None and not critical]
    lo, hi = s.star_span()
    assert lo - 1 <= min(v) < 1.05 * lo and 0.96 * hi < max(v) <= hi + 1
