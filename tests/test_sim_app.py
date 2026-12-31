"""The simulator's window (PLAN-simulator steps 2 and 3): the keys, the menu, a session with its log, the window off screen with posted keys, the bot watched in it, and that none of it
can press a key."""
import ctypes
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PySide6.QtCore import QCoreApplication, QEvent, QPointF, Qt
from PySide6.QtGui import QKeyEvent, QMouseEvent
from PySide6.QtWidgets import QApplication

from neuro import profile
from neuro.sim.draw import build
from neuro.sim.events import row
from neuro.sim.settings import Settings
from neuro.sim.world import World

REPO = Path(__file__).resolve().parents[1]
HG2, LINE1, ANT4 = 10001011, 10003061, 10005063
if not all(build.have(m) for m in (HG2, LINE1, ANT4)):
    pytest.skip("assets/look is not built (python -m neuro assets look)", allow_module_level=True)
from neuro.sim.app import session as S
from neuro.sim.app.board import ROW, ROWS, X, Y
from neuro.sim.app.lab import Lab
from neuro.sim.app.prefs import Prefs
from neuro.sim.app.window import Window
from neuro.sim.draw.paint import MARK, bgr, played
from neuro.sim.maps import offered
from neuro.sim.players.keys import CODES, NAMES, roles

QT = QApplication.instance() or QApplication([])


def session(map_id, character, seed, folder, who="you", **kw):
    return S.Session(S.settings_of(map_id, character, seed, who), folder, **kw)


def window(map_id, character, seed, log, who="you", **kw):
    """Its experiments and its own file lie beside the log."""
    return Window(S.settings_of(map_id, character, seed, who), log=log, lab=Lab(log / "bank" / "work" / "sim"), prefs=Prefs(log / "own" / "app.json"), **kw)


# ---- the keys ---------------------------------------------------------------------------------------------------------------
def test_each_character_is_played_with_the_keys_of_his_profile():
    from neuro.motor.gestures import roles_of
    for who in offered()["characters"]:
        p = profile.load(who)
        got = roles(p)
        assert got == {k: r for r, k in roles_of(p).items()}
        assert set(got) <= set(NAMES.values())
    assert roles(profile.load("Beeperz"))["space"] == "attack" and roles(profile.load("Beeperz"))["1"] == "buff:Haste"


# ---- a session --------------------------------------------------------------------------------------------------------------
def test_the_window_plays_with_what_the_user_judged_right():
    s = S.settings_of(LINE1, "Beeperz", 7)
    assert s.mobs.hop and s.again_s == 5.0 and s.fill is None and s.changed() == [] and s.seed == 7


def lines(f):
    return [json.loads(x) for x in Path(f).read_text(encoding="utf-8").splitlines()]


def a_session(tmp_path, seconds=20.0, **kw):
    s = session(LINE1, "Beeperz", 3, tmp_path, **kw)
    ks = [(0.51234567891, "right", 1), (1.3, "space", 1), (3.7, "space", 0), (4.0, "1", 1), (4.1, "1", 0), (5.0, "shift", 1), (5.02, "space", 1), (5.1, "shift", 0), (9.0, "space", 0),
          (9.5, "right", 0), (10.0, "insert", 1), (10.1, "insert", 0), (11.0, "left", 1), (12.0, "space", 1)]
    for i in range(1, int(seconds * 60)):
        while ks and ks[0][0] <= i / 60:
            t, k, d = ks.pop(0)
            s.press(t, k, bool(d))
        s.picture(i / 60)
    return s


def test_the_log_holds_the_run_so_that_it_can_be_played_again(tmp_path):
    """The settings, every key at its exact time, every event, a row a picture, the end."""
    s = a_session(tmp_path)
    s.close()
    q = lines(s.file)
    head, end = q[0]["head"], q[-1]["end"]
    assert head["settings"]["seed"] == 3 and head["keys"]["space"] == "attack" and head["row"] == S.ROW and "simulated" in head
    ev, rows, ks = ([x[k] for x in q if k in x] for k in ("e", "p", "k"))
    assert ev == json.loads(json.dumps([row(e) for e in s.w.events])) and len(rows) == 20 * 60 - 1 == end["pictures"] and all(len(r) == len(S.ROW) for r in rows)
    assert end["kills"] == s.show.kills and end["exp"] == s.w.exp and len(ks) == 14 and ks[0][0] == 0.51234567891
    w = World(Settings.from_dict(head["settings"]))
    for t, _, role, down in ks:
        w.key(t, role, bool(down))
    w.run(rows[-1][0])
    assert json.loads(json.dumps([row(e) for e in w.events])) == ev


def test_what_is_not_built_is_said_and_does_nothing(tmp_path):
    s = session(LINE1, "Beeperz", 3, tmp_path)
    s.picture(0.5)
    n = len(s.w.events)
    for k, word in (("z", "drops"), ("c", "plain throw")):
        s.press(0.5, k, True), s.press(0.5, k, False)
        assert word in s.panel.said[0]
    assert not s.press(0.5, "q", True) and len(s.w.events) == n and not s.held
    s.press(0.6, "1", True), s.press(0.6, "1", False), s.picture(1.5)
    s.press(2.0, "4", True), s.press(2.1, "4", False), s.picture(2.2), s.picture(2.6)                       # (Dark Sight is)
    assert s.w.hidden and s.picture(3.0) is not None
    s.close()
    s = session(HG2, "Neuralz", 3, tmp_path)
    k = next(k for k, r in s.roles.items() if r == "buff:Nimble Feet")
    s.press(0.6, k, True), s.press(0.7, k, False), s.picture(2.5), s.press(2.5, k, True)
    assert "Nimble Feet" in s.panel.said[0] and "cooldown" in s.panel.said[0]
    s.close()


def test_a_pause_lets_every_key_go(tmp_path):
    s = session(LINE1, "Beeperz", 3, tmp_path)
    s.press(0.5, "right", True), s.press(0.6, "space", True)
    s.release(1.0)
    assert not s.held and not s.w.down
    s.press(1.2, "right", False)                                        # (his real key comes up later: nothing to do)
    s.close()


def test_a_body_that_fell_out_of_the_map_is_put_back(tmp_path):
    from neuro.nav.body import AIR
    s = session(LINE1, "Beeperz", 3, tmp_path)
    s.w.body.put(AIR, s.w.map.graph.bounds["left"] - 9000.0, 4990.0, 0.0, 600.0)
    s.picture(1.0)
    f = s.w.map.terrain.floors[s.w.start]
    assert f.left <= s.w.body.x <= f.right
    s.picture(1.1)
    s.close()
    assert any("error" in q for q in lines(s.file))


# ---- the window -------------------------------------------------------------------------------------------------------------
def done(w):
    """A fault of the code ends a run and is only told: no test passes over one it did not make itself (`boom`)."""
    fault = w.s.fault if w.s is not None else ""
    w.close()
    assert not fault or "no such floor" in fault


@pytest.fixture
def win(tmp_path):
    w = window(LINE1, "Beeperz", 3, log=tmp_path, beat=False)
    w.warn = False
    yield w
    done(w)


def post(w, name, down, repeat=False):
    """A key event into this process's own queue: nothing goes to Windows."""
    kind = QEvent.Type.KeyPress if down else QEvent.Type.KeyRelease
    QCoreApplication.postEvent(w, QKeyEvent(kind, 0, Qt.KeyboardModifier.NoModifier, 0, CODES[name], 0, "", repeat))
    QCoreApplication.sendPostedEvents(w)


def tap(w, *names):
    for n in names:
        post(w, n, True), post(w, n, False)


def on(w, seconds):
    """Its clock on by so much, and a picture."""
    w.t0 -= seconds
    w.step()


def test_posted_keys_play_the_character(win):
    on(win, 0.1)
    x = win.s.w.body.x
    post(win, "right", True)
    for _ in range(30):
        post(win, "right", True, repeat=True)                           # (Windows' own repeats are none of his)
        on(win, 0.02)
    post(win, "right", False)
    assert win.s.w.body.x > x + 40 and len([k for k in win.s.w.log.ev]) == 2
    tap(win, "space")
    on(win, 1.0)
    assert any(e.what == "cast" for e in win.s.w.events) and win.picture.width() == 1366


def test_escape_opens_the_menu_and_the_world_waits(win):
    on(win, 0.5)
    post(win, "right", True)
    tap(win, "esc")
    t = win.s.w.t
    for _ in range(3):
        on(win, 0.0)
        win.step()
    assert win.shown and win.s.w.t == t and not win.s.held
    a = bgr(win.picture)
    tap(win, "down")
    win.step()
    assert (bgr(win.picture) != a).any()                                # (the marked line moved)
    tap(win, "esc")
    win.step()
    assert not win.shown and win.s.w.t >= t and win.s.w.t < t + 1.0


def to(w, text):
    """The menu's mark on the row that begins so, by keys."""
    tap(w, "home")
    for _ in range(200):
        if w.menu.row().text.startswith(text):
            return
        tap(w, "down")
    raise AssertionError(f"no row {text!r} on {w.menu.page}: {[r.text for r in w.menu.rows()]}")


def click(w, x, y):
    """The left button at a place of the picture, into this process's own queue."""
    for kind in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease):
        at = QPointF(x * w.scale, y * w.scale)
        QCoreApplication.postEvent(w, QMouseEvent(kind, at, at, Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier))
    QCoreApplication.sendPostedEvents(w)


def test_the_menu_starts_another_map_and_character_and_quits(win):
    on(win, 1.0)
    first = win.s
    tap(win, "esc"), to(win, "map"), tap(win, "enter", *"ant", "space", *"tunnel", "space", *"iv")
    assert win.menu.page == "map" and win.menu.list.items[win.menu.list.at].text == "Ant Tunnel IV"
    tap(win, "enter")
    assert win.menu.page == "play" and win.menu.waiting() and win.s is first
    to(win, "character"), tap(win, "enter", *"neuralz", "enter"), to(win, "seed"), tap(win, "right", "right"), to(win, "New run"), tap(win, "enter")
    on(win, 0.1)
    s = win.s
    assert s is not first and (s.w.settings.map, s.w.settings.character.profile, s.w.seed) == (ANT4, "Neuralz", 5) and not win.shown
    assert "SIMULATION" in win.windowTitle() and "Neuralz" in win.windowTitle() and "Ant Tunnel IV" in win.windowTitle()
    assert "end" in lines(first.file)[-1] and s.w.t < 1.0
    art = s.art
    tap(win, "esc"), to(win, "New run"), tap(win, "enter")              # the same again: from its start, the pictures kept
    on(win, 0.1)
    assert win.s is not s and win.s.art is art and win.s.w.seed == 5
    tap(win, "esc"), to(win, "Quit"), tap(win, "enter")
    assert win.s is None and not win.isVisible()
    win.step()                                                          # (a beat still on its way)


def test_a_changed_character_is_played_and_drawn_in_his_new_gear(win):
    on(win, 0.2)
    art, was = win.s.art, win.s.w.hp_max
    win.show_menu("character")
    to(win, "level"), tap(win, *"50", "enter")
    assert win.menu.q.sheet.hp > was == win.s.w.hp_max
    to(win, "weapon"), tap(win, "enter", "enter", *"meba", "enter", "esc", *["tab"] * 8)
    assert win.menu.page == "play"
    to(win, "New run"), tap(win, "enter")
    on(win, 0.1)
    w = win.s.w
    assert w.level == 50 and w.sheet.prof.weapon == "Meba" and win.s.art is not art and w.settings.changed() == ["character.level: 50", "character.weapon: Meba"]


def test_the_mouse_does_what_the_keys_do(win):
    """A page, a value's arrows, what puts it back; at another size of the window too."""
    on(win, 0.1)
    for scale in (1.0, 1.25):
        win.resize_to(scale)
        win.show_menu("play")
        win.step()
        at = lambda what, i: next((X + r.center().x(), Y + r.center().y()) for r, w, j in win.board.hits if (w, j) == (what, i))        # noqa: E731
        click(win, *at("page", "environment"))
        win.step()
        i = next(i for i, r in enumerate(win.menu.rows()) if r.text == "speed of all mobs")
        click(win, *at("more", i)), win.step(), click(win, *at("more", i)), win.step()
        assert win.menu.q.s.mobs.every.speed == 1.2 and win.menu.at["environment"] == i
        click(win, *at("less", i)), win.step()
        assert win.menu.q.s.mobs.every.speed == 1.1
        click(win, *at("undo", i)), win.step()
        assert win.menu.q.changed() == []
        click(win, *at("page", "map")), win.step(), click(win, *at("item", 1)), win.step()
        assert win.menu.page == "map" and win.menu.list.at == 1 and win.menu.q.s.map == LINE1
        click(win, *at("key", "esc"))
        assert not win.shown
    click(win, 700, 300)
    assert win.menu.q.s.map == LINE1 and not win.shown                  # (nothing lies there while he plays)


def test_the_marked_row_is_seen_marked_and_a_change_beside_what_it_is_in_the_game(win):
    win.show_menu("environment")
    win.step()
    was = bgr(win.picture)
    i = win.menu.at["environment"]
    y = Y + ROWS.y() + ROW * i + 4
    assert tuple(was[y, X + ROWS.x() + 1]) == (0, 219, 255)             # the yellow stroke
    tap(win, "right"), win.step()
    assert (bgr(win.picture)[y:y + 16, X + ROWS.right() - 100:X + ROWS.right() - 4] != was[y:y + 16, X + ROWS.right() - 100:X + ROWS.right() - 4]).any()


def test_the_keys_given_in_the_menu_are_the_ones_that_play(win, tmp_path):
    win.show_menu("controls")
    to(win, "jump"), tap(win, "enter", "x", "esc")
    on(win, 0.5)
    tap(win, "x")
    on(win, 0.3)
    assert any(k[1] == "jump" for k in win.s.w.log.ev) and "x" in (tmp_path / "own" / "app.json").read_text(encoding="utf-8")
    n = len(win.s.w.log.ev)
    tap(win, "shift")
    assert len(win.s.w.log.ev) == n


def test_a_fault_of_the_apps_own_file_is_told_while_he_plays_and_in_the_menu(tmp_path):
    """A damaged file at the start; then F11 and a key while nothing can be written: nothing is thrown out of a key event, and it is seen."""
    f = tmp_path / "own" / "app.json"
    f.parent.mkdir()
    f.write_text('{"keys": {"Beeperz": {"jump": "x"', encoding="utf-8")
    w = window(LINE1, "Beeperz", 3, log=tmp_path, beat=False)
    try:
        w.step()
        assert "Esc" in w.s.panel.said[0] and not w.shown
        w.s.panel.say("", 0.0)
        tap(w, "f11"), w.step()
        assert w.scale == 1.25 and "Esc" in w.s.panel.said[0]
        tap(w, "esc")
        assert w.menu.warns and "app.unread-1.json" in w.menu.said and (f.parent / "app.unread-1.json").read_text(encoding="utf-8").endswith('"x"')
        f.unlink(), f.mkdir()                                           # (nobody can write there now)
        w.menu.go("controls"), to(w, "jump"), tap(w, "enter", "x"), w.step()
        assert w.menu.warns and "not written" in w.menu.said and w.menu.prefs.keys == {"Beeperz": {"jump": "x"}}
        tap(w, "esc", "f11")
        assert w.scale == 1.5
    finally:
        w.close()


def test_the_command_for_missing_pictures_is_copied(win):
    from PySide6.QtGui import QGuiApplication
    win.menu.command = lambda: "do this"
    win.show_menu("character")
    QCoreApplication.postEvent(win, QKeyEvent(QEvent.Type.KeyPress, 0, Qt.KeyboardModifier.ControlModifier, 0, CODES["c"], 0, "", False))
    QCoreApplication.sendPostedEvents(win)
    assert QGuiApplication.clipboard().text() == "do this" and win.menu.typing is None


def test_a_map_played_for_the_first_time_gets_its_pictures_first(win, monkeypatch):
    """While they are built the menu says so and takes no key; then it plays."""
    from neuro.sim.app import window as W
    there, made = {LINE1}, []
    monkeypatch.setattr(W.build, "have", lambda m: m in there)

    class Slow:
        def __init__(self, m):
            self.map, self.n = m, 0
            made.append(m)

        def done(self):
            self.n += 1
            if self.n > 3:
                there.add(self.map)
            return "" if self.n > 3 else None
    monkeypatch.setattr(W, "Builder", Slow)
    first = win.s
    win.show_menu()
    win.menu.q.choose_map(HG2)
    to(win, "New run"), tap(win, "enter"), win.step()
    assert "Henesys" in win.menu.waits and win.shown and win.s is first
    tap(win, "tab", "esc")
    assert win.menu.page == "play" and win.shown
    for _ in range(4):
        win.step()
    assert made == [HG2] and win.s.w.settings.map == HG2 and not win.shown and win.menu.waits == ""


def test_pictures_that_cannot_be_built_are_said_and_the_old_run_stays(win, monkeypatch):
    from neuro.sim.app import window as W
    monkeypatch.setattr(W.build, "have", lambda m: False)
    win.show_menu()
    win.menu.q.choose_map(HG2)
    b = W.Builder.__new__(W.Builder)
    b.map, b.p = HG2, subprocess.Popen([sys.executable, "-c", "print('the export is missing')"], stdout=subprocess.PIPE, text=True)
    b.p.wait()
    win.builder, first = b, win.s
    win.step()
    assert "the export is missing" in win.menu.said and win.s is first and win.shown and win.builder is None


def test_the_bots_first_look_at_a_map_does_not_hold_the_window(win):
    """It is made beside the window, once; the second run of the same begins at once. What he refuses is said."""
    win.show_menu()
    to(win, "who plays"), tap(win, "right"), to(win, "New run"), tap(win, "enter")
    assert win.builder is not None and win.s.who == "you"
    n, t = 0, time.monotonic()
    while win.builder is not None and time.monotonic() - t < 120:
        win.step(), time.sleep(0.01)
        n += 1
    assert win.s.who == "the bot" and not win.shown and n > 3
    win.show_menu()
    to(win, "New run"), tap(win, "enter")
    assert win.builder is None and not win.shown
    win.show_menu()
    win.menu.q.options["style"] = "nobody"
    to(win, "New run"), tap(win, "enter")
    while win.builder is not None:
        win.step(), time.sleep(0.01)
    assert win.shown and "cannot be played" in win.menu.said


def test_a_character_nobody_has_seen_is_not_played_in_the_window(win):
    win.show_menu()
    assert win.menu.q.choose_character("recorded/Neuralz-2026-12-19") is None
    first = win.s
    to(win, "New run"), tap(win, "enter")
    assert win.s is first and win.shown and "how recorded/Neuralz" in win.menu.said


def test_an_experiment_runs_beside_the_play_and_its_result_is_shown(win):
    from neuro.sim.experiment import live_hunt
    if live_hunt():
        pytest.skip("a live hunt is on")
    win.show_menu("experiment")
    to(win, "runs of each"), tap(win, *"2", "enter"), to(win, "a run lasts"), tap(win, *"10", "enter"), to(win, "programs"), tap(win, *"2", "enter"), to(win, "name"), tap(win, *"try", "enter")
    to(win, "Start"), tap(win, "enter")
    assert "Started: try" in win.menu.said and win.lab.busy
    tap(win, "esc")
    said = set()
    t = time.monotonic()
    while win.lab.p is not None and time.monotonic() - t < 90:
        on(win, 0.02), time.sleep(0.05)
        said.add(win.said)
    assert "experiment 0 of 2" in said and "is done" in win.s.panel.said[0] and win.goes == ""
    win.show_menu("results")
    to(win, "try"), tap(win, "enter"), win.step()
    table = bgr(win.picture)
    tap(win, "right"), win.step()
    assert win.menu.where == ("result", "try") and win.menu.result.whole and (bgr(win.picture) != table).any()
    tap(win, "esc", "esc")
    assert not win.shown


def wait(w):
    """Until the bot has looked at the map."""
    t = time.monotonic()
    while w.builder is not None and time.monotonic() - t < 120:
        w.step(), time.sleep(0.02)


def test_the_watched_run_is_the_sides_own_and_the_menu_keeps_its_values(win):
    """Key W on a result: A or B to the field; then "New run" plays the menu's again."""
    q = Settings.from_dict(S.settings_of(LINE1, "Beeperz", 1, "the bot").to_dict())
    q.again_s, r = None, None
    b = Settings.from_dict({**q.to_dict(), "character": {"profile": "Beeperz", "changes": {"level": 35, "weapon": "Dark Guardian", "skills": {"Claw Mastery": 14}}}})
    b.player.options["likeness"] = 0.5
    d = win.lab.root / "x"
    d.mkdir(parents=True)
    (d / "result.json").write_text(json.dumps({"name": "x", "simulated": True, "settings": {"A": q.to_dict(), "B": b.to_dict()}, "engine": "e", "changed": {}, "seeds": [6, 7], "apart": []}), encoding="utf-8")
    (d / "runs.jsonl").write_text("", encoding="utf-8")
    win.show_menu("character")
    to(win, "level"), tap(win, *"40", "enter")
    was, who = win.menu.settings().to_dict(), win.menu.who
    for side, want in (("a", q), ("b", b)):
        win.show_menu("results") if not win.shown else win.menu.go("results")
        tap(win, "enter", "w", side, "enter")
        wait(win)
        on(win, 0.3)
        assert not win.shown and win.s.who == "the bot" and f"watching {side.upper()}, " in win.said and win.s.panel.said[0] == f"you watch {side.upper()} of x", win.menu.said
        assert {**win.s.w.settings.to_dict(), "engine": None, "again_s": None} == {**want.to_dict(), "seed": 6}
        assert win.menu.settings().to_dict() == was and win.menu.who == who
    tap(win, "right")
    assert win.speed == 2.0
    tap(win, "esc")
    assert win.menu.where == ("result", "x")
    tap(win, "esc", "esc")
    assert not win.shown and win.speed == 2.0                           # (going on leaves the watched run's speed)
    win.show_menu("play")
    assert "watch" in next(r.more for r in win.menu.rows() if r.text.startswith("New run")) and win.menu.speed == 1.0
    to(win, "New run"), tap(win, "enter")
    on(win, 0.1)
    assert win.s.who == "you" and win.s.w.level == 40 and "watching" not in win.said


def test_the_character_chosen_last_is_in_the_menu_at_the_next_start(win, tmp_path):
    """The run that is started is the one asked for; "New run" plays him."""
    win.show_menu("character")
    to(win, "level"), tap(win, *"35", "enter"), to(win, "weapon"), tap(win, "enter", "enter", *"dark guardian".replace(" ", "_").split("_")[0], "enter", "esc")
    c = win.menu.q.s.character
    to(win, "Save this character"), tap(win, "enter")
    assert win.lab.characters() == ["Beeperz 35"], win.menu.said
    w = window(LINE1, "Beeperz", 3, log=tmp_path, beat=False)
    try:
        w.warn = False
        assert w.s.w.settings.changed() == [] and w.menu.q.s.character == c
        w.show_menu()
        assert "Beeperz 35" in w.menu.said
        to(w, "New run"), tap(w, "enter")
        on(w, 0.1)
        assert w.s.w.settings.character == c and w.s.w.level == 35
    finally:
        w.close()


def test_no_profile_is_ever_written(win):
    """After changes on every page, and a session of each character, by hand and by the bot."""
    files = lambda: {str(f): hashlib.sha256(f.read_bytes()).hexdigest() for f in (REPO / "profiles").rglob("*") if f.is_file()}  # noqa: E731
    was = files()
    for who in ("neuralz", "jenkinsjob2", "beeperz"):
        for i, player in ((0, "the bot"), (1, "you")):
            tap(win, "esc") if not win.shown else None
            win.menu.go("play")
            to(win, "character"), tap(win, "enter", *who, "enter"), to(win, "who plays"), tap(win, "right")
            win.menu.go("character")
            to(win, "level"), tap(win, "right"), to(win, "LUK"), tap(win, "left"), to(win, "shoes"), tap(win, "enter", "down", "down", "right", "esc")
            win.menu.go("play")
            assert len(win.menu.q.s.changed()) == 3
            to(win, "New run"), tap(win, "enter")
            t = time.monotonic()
            while win.builder is not None and time.monotonic() - t < 120:
                assert "The bot looks at" in win.menu.waits and win.shown
                win.step(), time.sleep(0.02)
            on(win, 0.3)
            assert win.s.who == player and win.s.w.settings.character.profile.lower() == who and not win.shown
    assert files() == was and len(was) > 8


def test_a_click_elsewhere_pauses_it(win):
    on(win, 0.5)
    post(win, "right", True)
    win.focusOutEvent(None)
    t = win.s.w.t
    on(win, 0.0)
    win.step()
    assert win.s.w.t == t and not win.s.held
    post(win, "space", True)
    assert not win.s.held
    win.focusInEvent(None)
    on(win, 0.2)
    assert t < win.s.w.t < t + 0.5


def test_simulation_stands_in_every_picture_the_window_shows(win):
    """Played, under the menu, paused, with the warning, dead."""
    x, y, w, h = MARK
    on(win, 0.1)
    mark = bgr(win.s.painter.mark)
    seen = []

    def look():
        win.step()
        seen.append((bgr(win.picture)[y:y + h, x:x + w] == mark).all())
    look(), tap(win, "esc"), look()
    for _ in range(10):                                                 # (every page of the menu)
        tap(win, "tab"), look()
    tap(win, "esc"), win.focusOutEvent(None), look(), win.focusInEvent(None)
    win.warn = True
    look()
    win.s.w.hp = 0
    win.s.w._die(win.s.w.t)
    look()
    for _ in range(20):
        on(win, 0.3)
        look()
    assert len(seen) == 35 and all(seen)


def test_the_warning_reads_windows_setting_and_changes_nothing():
    class S_(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_uint), ("flags", ctypes.c_uint)]

    def flags():
        s = S_(8, 0)
        ctypes.windll.user32.SystemParametersInfoW(0x3A, 8, ctypes.byref(s), 0)
        return s.flags
    from neuro.sim.app.window import sticky_shortcut
    was = flags()
    assert sticky_shortcut() == bool(was & 4) and flags() == was


# ---- the bot watched --------------------------------------------------------------------------------------------------------
@pytest.fixture
def bot(tmp_path):
    w = window(HG2, "Neuralz", 6, log=tmp_path, beat=False, who="the bot")
    w.warn = False
    yield w
    done(w)


def events(w, until):
    return [row(e) for e in w.events if e.t <= until]


def test_the_bot_plays_in_the_window_and_its_run_is_the_one_nobody_watches(bot):
    from neuro.sim.run import Run
    assert bot.s.bot is not None and "the bot" in bot.windowTitle() and "SIMULATION" in bot.windowTitle()
    for i in range(400):
        on(bot, 0.05)
    w, r = bot.s.w, Run(bot.s.w.settings).run(20.5)
    t = min(w.t, 20.0)
    assert t > 19.5 and r.settings.mobs.hop and r.settings.player.name == "brain"
    assert events(w, t - 0.1) == events(r.world, t - 0.1) and sum(e.what == "cast" for e in w.events) >= 5


def test_it_is_watched_at_a_quarter_to_sixteen_times(bot, monkeypatch):
    from neuro.sim.app import window as W
    monkeypatch.setattr(S, "BOT_S", 9.0)                                # (however slow this PC is now)
    clock = [bot.t0 + 1.0]
    monkeypatch.setattr(W, "now", lambda: clock[0])
    bot.step()
    assert bot.speed == 1.0 and bot.s.w.t == pytest.approx(1.0)
    for name, speed in (("right", 2.0), ("right", 4.0), ("right", 8.0), ("right", 16.0), ("right", 16.0), ("left", 8.0), *(("left", v) for v in (4.0, 2.0, 1.0, 0.5, 0.25, 0.25))):
        t = bot.s.w.t
        tap(bot, name)
        assert bot.speed == speed and bot.time() == pytest.approx(t)
        clock[0] += 0.2
        bot.step()
        assert bot.s.w.t == pytest.approx(t + 0.2 * speed) and f"{speed:g} x" in bot.said
    clock[0] += 0.1
    bot.pause(True)
    t = bot.time()
    clock[0] += 5.0
    tap(bot, "esc"), tap(bot, *["down"] * 3, "right", "right", "esc")   # the menu's speed, from "go on" on
    assert bot.speed == 1.0 and bot.time() == pytest.approx(t) and bot.stopped is None


def test_the_users_keys_do_not_reach_the_bots_world(bot):
    on(bot, 1.0)
    n = len(bot.s.w.log.ev)
    for k in ("space", "shift", "up", "delete"):
        post(bot, k, True), post(bot, k, False)
    assert not bot.s.press(bot.s.w.t, "space", True)                    # (nor past the window)
    assert len(bot.s.w.log.ev) == n and not bot.s.held
    bot.focusOutEvent(None)                                             # a click elsewhere: it waits, and what the bot holds it goes on holding
    held, t = set(bot.s.w.down), bot.s.w.t
    on(bot, 0.0), bot.step()
    assert bot.s.w.t == t and bot.s.w.down == held
    bot.focusInEvent(None)


def test_a_pc_too_slow_for_the_speed_plays_slower_and_goes_on_drawing(bot, monkeypatch):
    monkeypatch.setattr(S, "BOT_S", 0.0)                                # (no time for the bot in a picture: one look of his is played all the same)
    on(bot, 1.0)
    t = bot.s.w.t
    assert 0.0 < t < 0.2 and bot.time() == pytest.approx(t, abs=0.05)
    for _ in range(10):
        on(bot, 1.0)
    assert t + 0.3 < bot.s.w.t < 1.5


def test_when_the_bot_stops_the_picture_says_why(bot):
    on(bot, 1.0)
    bot.s.w.hp = 0
    for _ in range(20):
        on(bot, 0.05)
    assert bot.s.bot.stop == "we died" and "the bot stopped: we died" in bot.s.panel.said[0] and not bot.s.w.down
    n = len(bot.s.bot.look.pictures)
    for _ in range(100):
        on(bot, 0.1)
    assert len(bot.s.bot.look.pictures) == n and "the bot stopped" in bot.s.panel.said[0] and bot.s.panel.at > 0 and bot.s.w.t > 11.0


def test_the_bots_log_can_be_played_again_without_him(bot):
    for _ in range(200):
        on(bot, 0.05)
    s = bot.s
    s.close()
    q = lines(s.file)
    head, ks = q[0]["head"], [x["k"] for x in q if "k" in x]
    assert head["settings"]["player"]["name"] == "brain" and len(ks) > 10 and [x["e"] for x in q if "e" in x] == json.loads(json.dumps([row(e) for e in s.w.events]))
    w = World(Settings.from_dict(head["settings"]))
    for t, key, role, down in ks:
        assert head["keys"][key] == role
        w.key(t, role, bool(down))
    w.run(s.w.t)
    assert events(w, 99.0) == events(s.w, 99.0) and any("say" in x for x in q)


def test_simulation_stands_in_every_picture_of_the_bot(bot):
    x, y, w, h = MARK
    seen = []
    for i in range(30):
        on(bot, 0.3)
        if i == 10:
            tap(bot, "right", "right")
        if i in (15, 17):
            tap(bot, "esc")
        if i == 20:
            bot.s.w.hp = 0
        seen.append((bgr(bot.picture)[y:y + h, x:x + w] == bgr(bot.s.painter.mark)).all())
    assert "the bot" in played(bot.s.w.settings, 6) and "the bot" not in played(S.settings_of(HG2, "Neuralz", 6), 6)
    assert all(seen) and bot.s.bot.stop


def test_the_bot_casts_his_buffs_and_the_picture_does_not_wait_for_his_new_links(tmp_path):
    """Haste makes new links between the floors due: they are built before the first picture."""
    from neuro.sim.players.brain import Tables
    w = window(LINE1, "Beeperz", 3, log=tmp_path, beat=False, who="the bot")
    try:
        n = len(Tables.built)
        for _ in range(400):
            on(w, 0.05)
        assert any(e.what == "buff" and e.name == "Haste" for e in w.s.w.events) and len(Tables.built) == n >= 1
        assert w.s.bot.brain.combat.where.ways.net.motion.walk == pytest.approx(w.s.w.now.walk) and w.s.w.now.walk > w.s.w.sheet.now(()).walk
    finally:
        w.close()


# ---- a fault of the code ----------------------------------------------------------------------------------------------------
def boom(*a, **kw):
    raise KeyError("no such floor")


def beaten(w):
    """As the beat's thread asks for a picture: `step` once and what it left of `busy`."""
    w.beat = w.beat or SimpleNamespace(busy=False, on=True)
    w.beat.busy = True
    w.step()
    return w.beat.busy


def once(f, *faults):
    """`f`, and its first calls raise."""
    left = list(faults)

    def g(*a, **kw):
        if left:
            raise left.pop(0)
        return f(*a, **kw)
    return g


def test_a_fault_of_the_bot_ends_his_run_in_words_and_the_window_goes_on(bot, capfd):
    for _ in range(300):
        on(bot, 0.05)
        if bot.s.w.down:
            break
    s, t = bot.s, bot.s.w.t
    assert s.w.down                                                     # (he holds a key now)
    s.bot.brain.step = boom
    bot.t0 -= 0.2
    assert not beaten(bot)
    assert "the bot stopped: a fault" in s.panel.said[0] and "KeyError" in s.panel.said[0] and not s.w.down
    for _ in range(100):
        bot.t0 -= 0.1
        assert not beaten(bot)
    assert s.w.t > t + 5.0 and "the bot stopped: a fault" in s.panel.said[0]                               # (the world goes on, as when he stops by himself)
    q = lines(s.file)
    assert [x["error"] for x in q if "error" in x] == ["KeyError('no such floor')"]                         # written at once, and once
    assert "in boom" in next(x for x in q if "error" in x)["trace"]
    tap(bot, "esc")
    a = bgr(bot.picture)
    assert not beaten(bot) and bot.shown and (bgr(bot.picture) != a).any()
    assert "no such floor" in bot.menu.said and s.file.name in bot.menu.said and bot.menu.warns
    to(bot, "New run"), tap(bot, "enter")
    while bot.builder is not None:
        assert not beaten(bot)
        time.sleep(0.01)
    bot.t0 -= 1.0
    assert not beaten(bot) and bot.s is not s and not bot.shown and bot.s.w.t > 0.0 and bot.s.bot.stop is None and not bot.s.fault
    q = lines(s.file)
    assert "end" in q[-1] and s.log.closed and capfd.readouterr().err == ""
    w = World(Settings.from_dict(q[0]["head"]["settings"]))             # his log gives the same run, up to its end
    for at, _, role, down in [x["k"] for x in q if "k" in x]:
        w.key(at, role, bool(down))
    w.run(s.w.t)
    assert events(w, 999.0) == events(s.w, 999.0) and not w.down


def test_the_beat_goes_on_after_a_fault_of_the_bot(tmp_path):
    """The review's own case: the thread's beat, the signal through the queue, one KeyError out of his brain."""
    w = window(HG2, "Neuralz", 6, log=tmp_path, who="the bot")
    try:
        w.s.bot.brain.step = once(w.s.bot.brain.step, KeyError("once"))
        n, end = [], time.monotonic() + 20
        w.beat.tick.connect(lambda: n.append(w.s.w.t), Qt.ConnectionType.QueuedConnection)
        while time.monotonic() < end and not (len(n) > 30 and n[-1] > 1.0):
            QCoreApplication.processEvents()
            time.sleep(0.002)
        assert len(n) > 30 and n[-1] > 1.0 and "KeyError" in w.s.bot.stop
    finally:
        w.close()


def test_a_second_fault_after_the_bots_leaves_the_world_standing_and_the_menu_open_to_him(bot):
    """His keys cannot come up either: the world stands, everything else goes on, and the log is closed properly."""
    on(bot, 2.0)
    s = bot.s
    s.bot.brain.step = s.bot.motor.release_all = s.bot.motor.keys.release_all = boom
    bot.t0 -= 0.2
    assert not beaten(bot) and "broke off" in s.panel.said[0]
    t = s.w.t
    for _ in range(200):
        bot.t0 -= 0.1
        assert not beaten(bot)
    assert s.w.t == t and len([1 for x in lines(s.file) if "error" in x]) == 2
    bot.show_menu()
    assert not beaten(bot) and "no such floor" in bot.menu.said
    s.close()
    assert "end" in lines(s.file)[-1]


def test_a_fault_of_the_world_in_his_own_play_ends_the_run_in_words(win, capfd):
    on(win, 0.5)
    s = win.s
    post(win, "right", True)
    s.show.eye.run = boom
    for _ in range(200):
        win.t0 -= 0.1
        assert not beaten(win)
    assert "broke off" in s.panel.said[0] and "KeyError" in s.panel.said[0] and not s.held
    tap(win, "space")                                                   # (no key goes into it any more)
    assert len([1 for x in lines(s.file) if "error" in x]) == 1 and capfd.readouterr().err == ""
    tap(win, "esc")
    assert not beaten(win) and win.shown and "no such floor" in win.menu.said
    to(win, "New run"), tap(win, "enter")
    win.t0 -= 0.5
    assert not beaten(win) and win.s is not s and win.s.w.t > 0.4 and not win.s.fault and "end" in lines(s.file)[-1]


def test_a_fault_of_the_world_at_a_key_of_his_is_the_same(win):
    on(win, 0.5)
    win.s.show.eye.key = boom
    post(win, "right", True)                                            # (nothing comes out of the key event)
    assert "broke off" in win.s.panel.said[0] and not win.s.held and not beaten(win)


def test_a_fault_of_the_drawing_is_told_once_in_a_picture_of_its_own_with_the_menu_over_it(win, capfd):
    on(win, 0.5)
    s = win.s
    was, s.art.compose = s.art.compose, boom
    x, y, w, h = MARK
    for _ in range(200):
        win.t0 -= 0.01
        assert not beaten(win)
    assert (bgr(win.picture)[y:y + h, x:x + w] == bgr(s.painter.mark)).all() and s.w.t > 1.5                 # SIMULATION stands there too
    a = bgr(win.picture)
    assert a[200:400].any() and capfd.readouterr().err.count("Traceback") == 1
    assert len([1 for q in lines(s.file) if "error" in q]) == 1
    tap(win, "esc")
    assert not beaten(win) and win.shown and (bgr(win.picture) != a).any()
    s.art.compose = was
    tap(win, "esc")
    assert not beaten(win) and not win.shown and "KeyError" in s.panel.said[0]                               # (one picture alone was missing: the panel says it)


def test_a_fault_beside_the_picture_does_not_keep_it_from_being_drawn(win, capfd):
    on(win, 0.1)
    win.films.p, win.films.look = SimpleNamespace(poll=lambda: 0), boom
    t, win.seen_at = win.s.w.t, 0.0
    for _ in range(20):
        win.seen_at = 0.0
        win.t0 -= 0.1
        assert not beaten(win)
    assert win.s.w.t > t + 1.5 and capfd.readouterr().err.count("Traceback") == 1 and "KeyError" in win.s.panel.said[0]
    win.films.p = None


def test_a_fault_at_the_start_of_a_run_leaves_the_old_one_and_a_menu_that_takes_keys(win, monkeypatch, capfd):
    """Out of the bot as he is made, or out of what the window waits for: it waits no longer."""
    on(win, 0.1)
    first = win.s
    for broken in (lambda: boom(), lambda: ""):
        win.show_menu()
        win.builder, win.menu.waits, win.menu.wanted = SimpleNamespace(done=broken), "the bot looks at it", None
        with monkeypatch.context() as c:
            c.setattr(win, "play", lambda s: [].no_such_thing)
            assert not beaten(win) and not beaten(win)
        assert win.s is first and win.builder is None and win.shown and "A fault of this program" in win.menu.said and capfd.readouterr().err.count("Traceback") == 1
        tap(win, "esc")
        assert not win.shown


def test_who_calls_step_himself_gets_the_fault_of_a_picture(win):
    """Without a beat: a test, a gate. It is not swallowed."""
    win.s.art.compose = boom
    with pytest.raises(KeyError):
        win.step()


# ---- what it can never do ---------------------------------------------------------------------------------------------------
KEYS = ("neuro.keyboard", "neuro.leonardo", "neuro.card", "neuro.forward", "neuro.motor", "neuro.runtime", "neuro.dash", "serial", "keyboard", "pynput", "pyautogui")
HARMLESS = {"neuro.card", "neuro.card.lateness"}            # the learned lateness (look.py), in a package whose other files send keys: neuro/card/__init__.py is a text alone
HIS = {"neuro.motor", "neuro.motor.clock", "neuro.motor.gestures", "neuro.motor.library", "neuro.motor.motor", "neuro.runtime", "neuro.runtime.door"}       # with the bot: his hands


def loaded(code: str) -> set:
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO, env={**os.environ, "QT_QPA_PLATFORM": "offscreen"})
    assert r.returncode == 0, r.stderr
    return set(r.stdout.split("LOADED")[-1].split())


def test_the_app_loads_nothing_that_can_press_a_key(tmp_path):
    """As the user starts it, `python -m neuro sim`, played for a moment and closed, in a process of its own."""
    code = f"""
import sys
from neuro.sim.app import window
def run(win, app):
    for name in ("right", "space", "shift"):
        win.s.press(win.s.w.t, name, True)
    for _ in range(30):
        win.step()
    win.close()
window.run = run
from neuro.__main__ import main
main(["sim", "--map", "{HG2}", "--character", "Neuralz", "--log", r"{tmp_path}"])
print("LOADED", *sys.modules)
"""
    got = loaded(code)
    assert "neuro.sim.app.window" in got and "PySide6.QtWidgets" in got
    assert {m for m in got if any(m == k or m.startswith(k + ".") for k in KEYS)} == HARMLESS
    assert "torch" not in got and "PySide6.QtOpenGL" not in got and list(tmp_path.glob("*.jsonl"))


def test_with_the_bot_only_his_hands_are_loaded_and_nothing_that_can_press_a_key(tmp_path):
    code = f"""
import sys
from neuro.sim.app import window
def run(win, app):
    assert win.speed == 4.0 and win.s.bot is not None
    for _ in range(60):
        win.t0 -= 0.1
        win.step()
    assert win.s.w.t > 5.0 and win.s.w.log.ev
    win.close()
window.run = run
from neuro.__main__ import main
main(["sim", "--map", "{HG2}", "--character", "Neuralz", "--bot", "--speed", "4", "--log", r"{tmp_path}"])
print("LOADED", *sys.modules)
"""
    got = loaded(code)
    assert {m for m in got if any(m == k or m.startswith(k + ".") for k in KEYS)} == HARMLESS | HIS
    assert not {"torch", "PySide6.QtOpenGL", "mss", "dxcam", "neuro.capture"} & got and not [m for m in got if m.startswith("neuro.perception")]


def test_no_file_of_the_simulator_names_a_way_to_press_a_key():
    """SendInput, keybd_event, a serial port: nowhere in the package's text either."""
    words = ("SendInput", "keybd_event", "mouse_event", "PostMessage", "SendMessage", "import keyboard", "Leonardo", "serial.")
    for f in (REPO / "neuro" / "sim").rglob("*.py"):
        text = f.read_text(encoding="utf-8")
        assert not [w for w in words if w in text], f


def test_without_a_picture_nothing_of_the_picture_is_loaded():
    got = loaded("import sys, neuro.sim.world, neuro.sim.look, neuro.sim.run, neuro.sim.players.keys, neuro.sim.players.brain, neuro.sim.players.record; print('LOADED', *sys.modules)")
    assert not {"cv2", "torch", "PySide6"} & got and not [m for m in got if m.startswith(("neuro.sim.draw", "neuro.sim.app"))]


def test_the_help_says_how_to_start_and_play_it():
    r = subprocess.run([sys.executable, "-m", "neuro", "sim", "--help"], capture_output=True, text=True, cwd=REPO)
    for word in ("python -m neuro sim", "Sticky Keys", "Esc", "SIMULATION", "not the game", "assets look", "--bot", "--speed"):
        assert word in r.stdout, word
    r = subprocess.run([sys.executable, "-m", "neuro", "sim", "--character", "JenkinsJob"], capture_output=True, text=True, cwd=REPO)
    assert r.returncode == 2 and "JenkinsJob" in r.stderr


def test_an_experiment_ends_with_the_window(tmp_path):
    w = window(LINE1, "Beeperz", 3, log=tmp_path, beat=False)
    w.lab.root.mkdir(parents=True)
    (w.lab.root / "x").mkdir()
    (w.lab.root / "x" / "asked.json").write_text('{"files": ["a"], "seeds": [1]}', encoding="utf-8")
    w.lab.p, w.lab.name = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"]), "x"
    p = w.lab.p
    w.close()
    assert p.poll() is not None
