"""The simulator's window (PLAN-simulator step 2): the keys, the menu, a session with its log, the window off screen with posted keys, and that none of it can press a key."""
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
from neuro.sim.draw.paint import MARK, bgr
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
    assert [i.split(":")[0] for i in m.items()] == ["go on", "map", "character", "seed", "restart with these", "quit"]
    assert "Line 1 <Area 1>" in m.items()[1] and press(m, "down", "right") is None
    assert "Ant Tunnel IV" in m.items()[1] and press(m, "down", "left") is None and "JenkinsJob2" in m.items()[2]
    press(m, "down", "right", "right", "left")
    assert m.chosen == (ANT4, "JenkinsJob2", 2) and press(m, "down", "enter") == "restart"
    assert press(m, "down", "enter") == "quit" and press(m, "down", "enter") == "go on" == m.key("esc")
    assert press(Menu(LINE1, "Beeperz", 0), "up", "up", "up", "left") is None
    q = Menu(LINE1, "Beeperz", 0)
    press(q, "down", "down", "down", "left")
    assert q.chosen[2] == 0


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
    assert s.mobs.hop and s.star_moments and s.again_s == 5.0 and s.fill is None and s.changed() == [] and s.seed == 7


def lines(f):
    return [json.loads(x) for x in Path(f).read_text(encoding="utf-8").splitlines()]


def played(tmp_path, seconds=20.0, **kw):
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
    s = played(tmp_path)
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
    for k, word in (("4", "Dark Sight"), ("z", "drops"), ("c", "plain throw")):
        s.press(0.5, k, True), s.press(0.5, k, False)
        assert word in s.panel.said[0]
    assert not s.press(0.5, "q", True) and len(s.w.events) == n and not s.held
    s.press(0.6, "1", True), s.press(0.6, "1", False), s.picture(1.5)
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


def test_the_menu_starts_another_map_and_character_and_quits(win, tmp_path):
    on(win, 1.0)
    first = win.s
    tap(win, "esc", "down", "right", "down", "right", "down", "right", "right", "down", "enter")
    on(win, 0.1)
    s = win.s
    assert s is not first and (s.w.settings.map, s.w.settings.character.profile, s.w.seed) == (ANT4, "Neuralz", 5) and win.menu is None
    assert "SIMULATION" in win.windowTitle() and "Neuralz" in win.windowTitle() and "Ant Tunnel IV" in win.windowTitle()
    assert "end" in lines(first.file)[-1] and s.w.t < 1.0
    art = s.art
    tap(win, "esc", *["down"] * 4, "enter")                             # the same again: from its start, the pictures kept
    on(win, 0.1)
    assert win.s is not s and win.s.art is art and win.s.w.seed == 5
    tap(win, "esc", *["down"] * 5, "enter")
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
        tap(win, "esc", "down", "right", "left", "right", "down", "right", "down", "right", "left", "right", "down", "enter")
        on(win, 0.3)
    tap(win, "esc", "enter")
    tap(win, "esc", *["down"] * 5, "enter")
    assert files() == was and len(was) > 8


# ---- what it can never do ---------------------------------------------------------------------------------------------------
KEYS = ("neuro.keyboard", "neuro.leonardo", "neuro.card", "neuro.forward", "neuro.motor", "neuro.runtime", "neuro.dash", "serial", "keyboard", "pynput", "pyautogui")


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
    assert not [m for m in got if any(m == k or m.startswith(k + ".") for k in KEYS)]
    assert "torch" not in got and "PySide6.QtOpenGL" not in got and list(tmp_path.glob("*.jsonl"))


def test_no_file_of_the_simulator_names_a_way_to_press_a_key():
    """SendInput, keybd_event, a serial port: nowhere in the package's text either."""
    words = ("SendInput", "keybd_event", "mouse_event", "PostMessage", "SendMessage", "import keyboard", "Leonardo", "serial.")
    for f in (REPO / "neuro" / "sim").rglob("*.py"):
        text = f.read_text(encoding="utf-8")
        assert not [w for w in words if w in text], f


def test_without_a_picture_nothing_of_the_picture_is_loaded():
    got = loaded("import sys, neuro.sim.world, neuro.sim.players.keys; print('LOADED', *sys.modules)")
    assert not {"cv2", "torch", "PySide6"} & got and not [m for m in got if m.startswith(("neuro.sim.draw", "neuro.sim.app"))]


def test_the_help_says_how_to_start_and_play_it():
    r = subprocess.run([sys.executable, "-m", "neuro", "sim", "--help"], capture_output=True, text=True, cwd=REPO)
    for word in ("python -m neuro sim", "Sticky Keys", "Esc", "SIMULATION", "not the game", "assets look"):
        assert word in r.stdout, word
    r = subprocess.run([sys.executable, "-m", "neuro", "sim", "--character", "JenkinsJob"], capture_output=True, text=True, cwd=REPO)
    assert r.returncode == 2 and "JenkinsJob" in r.stderr
