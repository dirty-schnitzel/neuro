"""`python -m neuro play` (PLAN-card-hunt step 2c, C9): the dashboard starts the bot program as its child - one start one
program, attached to when one runs already, a failed start's reason in the log, Exit, a hung program killed (the one in the
launcher's child), Start after an end and after a lost board - with REAL child processes: a stand-in program that opens the
channel and answers `quit`, started through this venv's python as the bot program is. No card, no board, no game. Also the
screen's choice and the PC View button."""
import json
import os
import subprocess
import sys
import textwrap
import time
import uuid
from pathlib import Path
from types import SimpleNamespace

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")

from neuro.dash import app as A  # noqa: E402
from neuro.dash import board as B  # noqa: E402
from neuro.dash import channel as CH  # noqa: E402
from neuro.dash import widgets as W  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
STANDIN = textwrap.dedent("""
    import json, os, sys, time
    sys.path.insert(0, ROOT)
    from pathlib import Path
    here = Path(sys.argv[1])
    with open(here / "starts.txt", "a") as f:
        f.write(f"{os.getpid()}\\n")
    how = (here / "how.txt").read_text().split()
    def say(line):
        print(line, flush=True)
        link.log(line)
    if "traceback" in how:
        raise RuntimeError("no such thing in the assets")
    if "busy" in how:
        print("NOT STARTED: --arduino COM8: the port is BUSY - another program holds it", flush=True)
        sys.exit(1)
    from neuro.dash.link import open_link
    link = open_link("serve", print, sys.argv[2])
    link.phase("starting up", True)
    link.about(card=True, hunts=True, keys="user", pc_view=False)
    say("   0.10s the card is open")
    if "cardless" in how:
        say("   0.20s the card: OSError: the device is gone")
        link.close()
        sys.exit(1)
    link.phase("observing", True)
    if "lost" in how:
        link.about(keys="pc1", board="lost")
    n = 0
    while True:
        n += 1
        if "hung" in how and n > 30:
            time.sleep(1)
            continue
        link.poll()
        if link.take("quit"):
            break
        time.sleep(0.01)
    say("   9.99s stopped by the dashboard's Exit")
    link.close()
""")


@pytest.fixture(scope="module")
def qapp():
    return B.app()


class Rig:
    """A dashboard in `neuro play`'s mode over a folder: the stand-in program and how it behaves."""

    def __init__(self, tmp_path, how="", prefix=None):
        self.dir, self.prefix = tmp_path, prefix or f"neuro.test.{uuid.uuid4().hex[:8]}"
        self.script = tmp_path / "standin.py"
        self.script.write_text(STANDIN.replace("ROOT", repr(str(ROOT)), 1), encoding="utf-8")
        self.how(how)
        self.args = [str(self.script), str(tmp_path), self.prefix]
        self.said, self.made, self.others = [], [], []

    def how(self, text):
        (self.dir / "how.txt").write_text(text or "well")

    def dash(self):
        a = SimpleNamespace(mode="card", character="Neuralz", screen=None, prefix=self.prefix, seconds=0, dump=None,
                            dump_ticks=None, measure=None, bot=self.args, bot_out=str(self.dir / "out"))
        d = A.Dashboard(a, say=self.said.append)
        self.made.append(d)
        d.begin()
        return d

    def beside(self):
        """A program the user (or an earlier dashboard) started."""
        p = subprocess.Popen([sys.executable] + self.args)
        self.others.append(p)
        return p

    def pids(self):
        try:
            return [int(x) for x in (self.dir / "starts.txt").read_text().split()]
        except OSError:
            return []

    def close(self):
        for d in self.made:
            if not d.closing:
                d.closing = True
                d.finish()
            d.board.close()
            if d.play is not None:
                d.play.kill()                                            # (one still starting has no line in starts.txt)
        for pid in self.pids():
            A.Proc(pid).kill()


@pytest.fixture
def rig(tmp_path, qapp):
    made = []

    def make(how="", prefix=None):
        made.append(Rig(tmp_path, how, prefix))
        return made[-1]
    yield make
    for r in made:
        r.close()


def until(d, what, s=20.0):
    end = time.perf_counter() + s
    while not what():
        assert time.perf_counter() < end, (d.view.bot, d.view.log()[-5:], d.btn["hunt"].label, d.btn["hunt"].state)
        d.tick()
        time.sleep(0.005)
    d.tick()


def observing(d):
    return lambda: (d.bot() or {}).get("phase") == "observing"


def dead(pid):
    return not A.pid_alive(pid)


def texts(d):
    return [x[2] for x in d.view.log()]


# ---------------------------------------------------------------------------------------------- the child's life
def test_one_start_gives_one_program_and_exit_ends_it(rig):
    r = rig()
    d = r.dash()
    d.tick()
    assert d.btn["hunt"].state == "note" and d.btn["hunt"].note == "starting"
    assert not d.offered()["record"]                                     # (the card is about to be the program's)
    until(d, observing(d))
    d.press("hunt")                                                      # Hunt now, not Start: a command, no new program
    assert d.btn["hunt"].label == "Hunt" and d.btn["hunt"].key == "F7"
    for _ in range(50):
        d.tick()
    assert len(r.pids()) == 1
    pid = r.pids()[0]
    assert d.view.bot["pid"] == pid and pid != d.play.proc.pid           # (the venv's launcher: the program is its child)
    logs = list((r.dir / "out").glob("*_program.log"))
    assert len(logs) == 1 and "the card is open" in logs[0].read_text(encoding="utf-8")
    t = time.perf_counter()
    launcher = d.play.proc.pid
    d.close()
    assert time.perf_counter() - t < 2.0 and dead(pid) and dead(launcher)
    assert "stopped by the dashboard's Exit" in logs[0].read_text(encoding="utf-8")     # by itself, not killed
    assert not any("killed" in s for s in r.said)


def test_a_running_program_is_attached_to_and_exit_ends_that_one(rig):
    r = rig()
    p = r.beside()
    end = time.perf_counter() + 20
    probe = CH.Reader(r.prefix, retry_s=0.05)
    while not (probe.attach() and probe.bot()["phase"] == "observing"):
        assert time.perf_counter() < end
        time.sleep(0.02)
    d = r.dash()
    until(d, observing(d))
    for _ in range(30):
        d.tick()
    probe.close()
    assert len(r.pids()) == 1 and d.play.proc is None
    assert any("attached" in s for s in texts(d))
    d.close()
    p.wait(3)
    assert dead(r.pids()[0])


def test_the_dashboard_gone_the_program_goes_on_and_the_next_one_attaches(rig):
    r = rig()
    d = r.dash()
    until(d, observing(d))
    d.closing = True                                                     # (gone as when it is killed: nothing sent)
    d.finish()
    time.sleep(0.5)
    assert not dead(r.pids()[0])
    e = r.dash()
    until(e, observing(e))
    assert len(r.pids()) == 1 and e.play.proc is None
    e.close()
    assert dead(r.pids()[0])


@pytest.mark.parametrize("how, word", [("busy", "the port is BUSY"), ("traceback", "RuntimeError: no such thing in the assets"),
                                       ("cardless", "the device is gone")])
def test_a_failed_start_shows_its_reason_and_start_starts_again(rig, how, word):
    r = rig(how)
    d = r.dash()
    until(d, lambda: d.btn["hunt"].label == "Start" and d.btn["hunt"].state == "ready")
    assert len(r.pids()) == 1
    assert sum(word in s for s in texts(d)) == 1, texts(d)               # once: from the ring or from the file
    assert d.board.w["log"].lines and any(word in x[2] for x in d.board.w["log"].lines)
    for _ in range(40):
        d.tick()
    assert len(r.pids()) == 1                                            # never by itself
    r.how("well")
    d.press("hunt")                                                      # Start: the program again, no hunt
    until(d, observing(d))
    assert len(r.pids()) == 2 and d.btn["hunt"].label == "Hunt"
    d.close()
    assert dead(r.pids()[1])


def test_a_program_that_ends_later_reads_start_and_no_hunt_is_sent(rig):
    r = rig()
    d = r.dash()
    until(d, observing(d))
    A.Proc(r.pids()[0]).kill()                                           # (ended by anything)
    until(d, lambda: d.btn["hunt"].label == "Start" and d.btn["hunt"].state == "ready")
    n = d.cmd.n
    d.press("hunt")
    until(d, observing(d))
    assert len(r.pids()) == 2 and d.cmd.n == n                           # nothing sent: no hunt by itself
    d.close()


def test_a_lost_board_reads_start_which_ends_the_program_and_starts_it_again(rig):
    r = rig("lost")
    d = r.dash()
    until(d, lambda: observing(d)() and d.btn["hunt"].label == "Start")
    r.how("well")
    d.press("hunt")
    d.press("hunt")                                                      # (a second click: not a second program)
    until(d, lambda: len(r.pids()) == 2 and observing(d)() and d.btn["hunt"].label == "Hunt")
    assert dead(r.pids()[0]) and len(r.pids()) == 2
    d.close()
    assert dead(r.pids()[1])


def test_a_hung_program_is_killed_at_exit_after_2_s(rig):
    r = rig("hung")
    d = r.dash()
    until(d, observing(d))
    time.sleep(1.2)                                                      # (it answers nothing any more)
    for _ in range(20):
        d.tick()
    assert d.btn["hunt"].label == "Hunt" and d.btn["hunt"].state == "off"      # hung is not ended: no Start
    pid, launcher = r.pids()[0], d.play.proc.pid
    t = time.perf_counter()
    d.close()
    took = time.perf_counter() - t
    assert 1.9 < took < 3.0 and dead(pid) and dead(launcher), took
    assert any("killed" in s for s in r.said)


def test_a_hung_program_of_a_lost_board_is_killed_by_start(rig):
    r = rig("lost hung")
    d = r.dash()
    until(d, lambda: d.btn["hunt"].label == "Start")
    time.sleep(0.5)
    r.how("well")
    d.btn["hunt"].set("ready")
    d.restart()
    until(d, lambda: len(r.pids()) == 2 and observing(d)())
    assert dead(r.pids()[0])
    d.close()


def test_exit_while_the_program_is_still_starting_leaves_none(rig):
    r = rig()
    d = r.dash()
    launcher = d.play.proc.pid
    d.close()
    assert dead(launcher)
    time.sleep(0.5)
    assert all(dead(p) for p in r.pids())


def test_a_record_that_runs_already_is_not_quit_by_a_start(rig):
    r = rig()
    pub = CH.Publisher(r.prefix)
    try:
        pub.status(CH.pack_status("record", "recording", True, rec=True))
        pub.beat()
        d = r.dash()
        for _ in range(20):
            pub.beat()
            d.tick()
        assert r.pids() == [] and d.play.proc is None and pub.poll() == []
        assert d.btn["hunt"].state == "off"
    finally:
        pub.close()


def test_without_play_the_dashboard_starts_nothing(qapp, rig):
    r = rig()
    a = SimpleNamespace(mode="card", character="Neuralz", screen=None, prefix=r.prefix, seconds=0, dump=None,
                        dump_ticks=None, measure=None)
    d = A.Dashboard(a, say=r.said.append)
    r.made.append(d)
    d.begin()
    for _ in range(20):
        d.tick()
    assert r.pids() == [] and d.play is None
    assert {k for k, v in d.offered().items() if v} == {"record", "character", "exit"} and d.btn["hunt"].label == "Hunt"


# ---------------------------------------------------------------------------------------------- the command
def test_plays_command_line_and_its_defaults(monkeypatch):
    got = {}
    monkeypatch.setattr(A, "show", lambda a: got.update(a=a) or 0)
    from neuro.__main__ import main
    assert main(["play"]) == 0
    a = got["a"]
    assert a.mode == "card" and a.character == "Neuralz" and a.screen is None
    assert a.bot == ["-m", "neuro", "serve", str((ROOT / "runs" / "card_hunt").resolve()), "--card", "--arduino", "COM8",
                     "--brain", "utility", "--character", "Neuralz", "--no-view"]
    main(["play", "--arduino", "COM3", "--character", "Beeperz", "--brain", "v2", "--out", str(ROOT / "runs" / "x"),
          "--screen", "1", "--likeness", "0.5", "--no-walk-on"])
    a = got["a"]
    assert a.screen == 1 and a.character == "Beeperz"
    assert a.bot[3] == str((ROOT / "runs" / "x").resolve()) and a.bot[6:] == ["COM3", "--brain", "v2", "--character", "Beeperz",
                                                                  "--no-view", "--likeness", "0.5", "--no-walk-on"]
    main(["dash"])
    assert getattr(got["a"], "bot", None) is None and got["a"].mode == "card"


def test_the_bot_program_never_imports_pyside6():
    code = ("import sys; import neuro.__main__, neuro.card.live, neuro.card.hunt, neuro.card.hands, neuro.card.view, "
            "neuro.dash.link, neuro.card.share; print([m for m in sys.modules if m.startswith('PySide6')])")
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert out.stdout.strip() == "[]", out.stderr


# ---------------------------------------------------------------------------------------------- the screen
@pytest.mark.parametrize("sizes, main, want, pick", [
    ([(3440, 1440), (1920, 1080)], 0, None, 1), ([(1920, 1080), (3440, 1440)], 1, None, 0),
    ([(3440, 1440), (2560, 1440)], 1, None, 1), ([(1920, 1200), (3440, 1440)], 1, None, 1),
    ([(3440, 1440), (1920, 1080)], 0, 0, 0), ([(3440, 1440), (1920, 1080)], 0, 7, 1), ([(1920, 1080)], 0, None, 0)])
def test_the_screen_is_the_fhd_one_else_the_main_one_and_the_option_overrides(sizes, main, want, pick):
    assert A.pick_screen(sizes, main, want) == pick


# ---------------------------------------------------------------------------------------------- PC View's button, Win
def test_pc_view_is_a_blue_button_beside_control_lit_while_its_window_is_open(rig):
    r = rig("")
    pub = CH.Publisher(r.prefix)
    a = SimpleNamespace(mode="card", character="Neuralz", screen=None, prefix=r.prefix, seconds=0, dump=None,
                        dump_ticks=None, measure=None)
    d = A.Dashboard(a, say=r.said.append)
    r.made.append(d)
    d.board.show()

    def at(phase, **about):
        pub.status(CH.pack_status("serve", phase, True))
        pub.about({"program": "serve", "card": True, "hunts": True, "keys": "user", **about})
        pub.beat()
        d.tick()
        return d.offered()["pc_view"]
    try:
        assert d.btn["pc_view"].style == "blue" and d.btn["pc_view"].label == "PC View"
        for ph in ("observing", "waiting for the game window", "siren", "hunting", "control"):
            assert at(ph, pc_view=False) and d.offered()["flag"], ph             # wherever Flag is
        assert not at("asking the map", pc_view=False) and not at("observing")   # (a program with no PC View)
        at("hunting", pc_view=False)
        assert not d.btn["pc_view"].lit
        d.press("pc_view")
        got = pub.poll()
        assert [(k, arg) for _, k, arg, _ in got] == [("pc_view", "")]
        pub.ack(got[-1][0], got[-1][3])
        at("hunting", pc_view=True)
        assert d.btn["pc_view"].lit and d.btn["pc_view"].state == "ready"
        g, c = d.btn["pc_view"].geometry(), d.btn["control"].geometry()
        assert g.y() == c.y() and 0 < c.x() - (g.x() + g.width()) <= 6           # beside it
    finally:
        pub.close()


def test_the_new_command_is_the_last_of_the_channels_names():
    assert CH.KINDS[-2:] == ("control", "pc_view")                       # appended: the old numbers stand


def test_the_boards_keyboard_lights_the_keys_as_the_log_names_them():
    from neuro.runtime.keylog import NAMES
    names = {n for row in W.KEYBOARD for _, n, _, _ in row}
    assert {NAMES[(0x5B, True)], NAMES[(0x5C, True)], NAMES[(0x0F, False)], NAMES[(0x0E, False)]} <= names
