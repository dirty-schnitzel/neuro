"""The simulator's window (PLAN-simulator steps 2 and 3): the keys, the menu, a session with its log, the window off screen with posted keys, the bot watched in it, and that none of it
can press a key."""
import ctypes
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PySide6.QtCore import QCoreApplication, QEvent, Qt
from PySide6.QtGui import QKeyEvent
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
from neuro.sim.app.menu import Menu, offered
from neuro.sim.app.window import Window
from neuro.sim.draw.paint import MARK, bgr, played
from neuro.sim.players.keys import CODES, NAMES, roles

QT = QApplication.instance() or QApplication([])


# ---- the keys ---------------------------------------------------------------------------------------------------------------
def test_each_character_is_played_with_the_keys_of_his_profile():
    from neuro.motor.gestures import roles_of
    for who in offered()["characters"]:
        p = profile.load(who)
        got = roles(p)
        assert got == {k: r for r, k in roles_of(p).items()}
        assert set(got) <= set(NAMES.values())
    assert roles(profile.load("Beeperz"))["space"] == "attack" and roles(profile.load("Beeperz"))["1"] == "buff:Haste"


# ---- the menu ---------------------------------------------------------------------------------------------------------------
def press(m, *names):
    return [m.key(n) for n in names][-1]


def test_the_menu_changes_a_copy_and_says_what_was_chosen():
    m = Menu(LINE1, "Beeperz", 1)
    assert [i.split(":")[0] for i in m.items()] == ["go on", "map", "character", "seed", "player", "speed", "restart with these", "quit"]
    assert "Line 1 <Area 1>" in m.items()[1] and press(m, "down", "right") is None
    assert "Ant Tunnel IV" in m.items()[1] and press(m, "down", "left") is None and "JenkinsJob2" in m.items()[2]
    press(m, "down", "right", "right", "left")
    assert m.chosen == (ANT4, "JenkinsJob2", 2, "you") and press(m, "down", "right") is None and m.chosen[3] == "the bot"
    assert "the bot" in m.items()[4] and press(m, "down", "right", "right") is None and m.speed == 4.0 and "4 x" in m.items()[5]
    assert press(m, "right", "right", "right") is None and m.speed == 16.0 and press(m, *["left"] * 9) is None and m.speed == 0.25 and "0.25 x" in m.items()[5]
    assert press(m, "down", "enter") == "restart"
    assert press(m, "down", "enter") == "quit" and press(m, "down", "enter") == "go on" == m.key("esc")
    assert press(Menu(LINE1, "Beeperz", 0), *["up"] * 5, "left") is None
    q = Menu(LINE1, "Beeperz", 0)
    press(q, "down", "down", "down", "left")
    assert q.chosen[2] == 0
    press(q, "down", "down", "right")                                   # (the user's own play is in real time)
    assert q.chosen[3] == "you" and q.speed == 1.0 and "1 x" in q.items()[5] and "bot" in q.items()[5]


def test_every_map_and_character_can_be_chosen():
    m, seen = Menu(LINE1, "Beeperz", 1), set()
    for _ in range(3):
        for _ in range(3):
            m.at = 2
            m.key("right")
            seen.add(m.chosen[:2])
        m.at = 1
        m.key("right")
    assert len(seen) == 9


# ---- a session --------------------------------------------------------------------------------------------------------------
def test_the_window_plays_with_what_the_user_judged_right():
    s = S.settings_of(LINE1, "Beeperz", 7)
    assert s.mobs.hop and s.again_s == 5.0 and s.fill is None and s.changed() == [] and s.seed == 7


def lines(f):
    return [json.loads(x) for x in Path(f).read_text(encoding="utf-8").splitlines()]


def a_session(tmp_path, seconds=20.0, **kw):
    s = S.Session(LINE1, "Beeperz", 3, tmp_path, **kw)
    ks = [(0.51234567891, "right", 1), (1.3, "space", 1), (3.7, "space", 0), (4.0, "1", 1), (4.1, "1", 0), (5.0, "shift", 1), (5.02, "space", 1), (5.1, "shift", 0), (9.0, "space", 0),
          (9.5, "right", 0), (10.0, "delete", 1), (10.1, "delete", 0), (11.0, "left", 1), (12.0, "space", 1)]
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
    s = S.Session(LINE1, "Beeperz", 3, tmp_path)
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
    s = S.Session(HG2, "Neuralz", 3, tmp_path)
    k = next(k for k, r in s.roles.items() if r == "buff:Nimble Feet")
    s.press(0.6, k, True), s.press(0.7, k, False), s.picture(2.5), s.press(2.5, k, True)
    assert "Nimble Feet" in s.panel.said[0] and "cooldown" in s.panel.said[0]
    s.close()


def test_a_pause_lets_every_key_go(tmp_path):
    s = S.Session(LINE1, "Beeperz", 3, tmp_path)
    s.press(0.5, "right", True), s.press(0.6, "space", True)
    s.release(1.0)
    assert not s.held and not s.w.down
    s.press(1.2, "right", False)                                        # (his real key comes up later: nothing to do)
    s.close()


def test_a_body_that_fell_out_of_the_map_is_put_back(tmp_path):
    from neuro.nav.body import AIR
    s = S.Session(LINE1, "Beeperz", 3, tmp_path)
    s.w.body.put(AIR, s.w.map.graph.bounds["left"] - 9000.0, 4990.0, 0.0, 600.0)
    s.picture(1.0)
    f = s.w.map.terrain.floors[s.w.start]
    assert f.left <= s.w.body.x <= f.right
    s.picture(1.1)
    s.close()
    assert any("error" in q for q in lines(s.file))


# ---- the window -------------------------------------------------------------------------------------------------------------
@pytest.fixture
def win(tmp_path):
    w = Window(LINE1, "Beeperz", 3, log=tmp_path, beat=False)
    w.warn = False
    yield w
    w.close()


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
    assert win.menu is not None and win.s.w.t == t and not win.s.held
    a = bgr(win.picture)
    tap(win, "down")
    win.step()
    assert (bgr(win.picture) != a).any()                                # (the marked line moved)
    tap(win, "esc")
    win.step()
    assert win.menu is None and win.s.w.t >= t and win.s.w.t < t + 1.0


def test_every_row_of_the_menu_stands_on_its_plate(win):
    on(win, 0.1)
    tap(win, "esc", "down")
    win.step()
    px, n = bgr(win.picture), len(win.menu.items())
    plate = [tuple(px[220 + 14 + 41 * i + 20, 683 + s * 215]) for i in range(n) for s in (-1, 1)]
    assert n == 8 and plate.count((38, 30, 28)) == 2 * n - 2 and plate[2] == (150, 90, 60)


def test_the_menu_starts_another_map_and_character_and_quits(win, tmp_path):
    on(win, 1.0)
    first = win.s
    tap(win, "esc", "down", "right", "down", "right", "down", "right", "right", "down", "down", "down", "enter")
    on(win, 0.1)
    s = win.s
    assert s is not first and (s.w.settings.map, s.w.settings.character.profile, s.w.seed) == (ANT4, "Neuralz", 5) and win.menu is None
    assert "SIMULATION" in win.windowTitle() and "Neuralz" in win.windowTitle() and "Ant Tunnel IV" in win.windowTitle()
    assert "end" in lines(first.file)[-1] and s.w.t < 1.0
    art = s.art
    tap(win, "esc", *["down"] * 6, "enter")                             # the same again: from its start, the pictures kept
    on(win, 0.1)
    assert win.s is not s and win.s.art is art and win.s.w.seed == 5
    tap(win, "esc", *["down"] * 7, "enter")
    assert win.s is None and not win.isVisible()
    win.step()                                                          # (a beat still on its way)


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
    look(), tap(win, "esc"), look(), tap(win, "esc"), win.focusOutEvent(None), look(), win.focusInEvent(None)
    win.warn = True
    look()
    win.s.w.hp = 0
    win.s.w._die(win.s.w.t)
    look()
    for _ in range(20):
        on(win, 0.3)
        look()
    assert len(seen) == 25 and all(seen)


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


def test_no_profile_is_ever_written(win):
    """After every item of the menu, and a session of each character."""
    files = lambda: {str(f): hashlib.sha256(f.read_bytes()).hexdigest() for f in (REPO / "profiles").rglob("*") if f.is_file()}  # noqa: E731
    was = files()
    for i in range(3):
        on(win, 0.3)
        tap(win, "esc", "down", "right", "left", "right", "down", "right", "down", "right", "left", "right", "down", "right", "down", "right", "down", "enter")
        on(win, 0.3)
        assert win.s.bot is not None
        tap(win, "esc", *["down"] * 4, "left", "down", "down", "enter")
        on(win, 0.3)
        assert win.s.bot is None
    tap(win, "esc", "enter")
    tap(win, "esc", *["down"] * 7, "enter")
    assert files() == was and len(was) > 8


# ---- the bot watched --------------------------------------------------------------------------------------------------------
@pytest.fixture
def bot(tmp_path):
    w = Window(HG2, "Neuralz", 6, log=tmp_path, beat=False, who="the bot")
    w.warn = False
    yield w
    w.close()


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
    tap(bot, "esc"), tap(bot, *["down"] * 5, "right", "right", "esc")   # the menu's speed, from "go on" on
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
    w = Window(LINE1, "Beeperz", 3, log=tmp_path, beat=False, who="the bot")
    try:
        n = len(Tables.built)
        for _ in range(400):
            on(w, 0.05)
        assert any(e.what == "buff" and e.name == "Haste" for e in w.s.w.events) and len(Tables.built) == n >= 1
        assert w.s.bot.brain.combat.where.ways.net.motion.walk == pytest.approx(w.s.w.now.walk) and w.s.w.now.walk > w.s.w.sheet.now(()).walk
    finally:
        w.close()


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
