"""A board that does not answer is asked again before its link is lost (neuro/leonardo.py `_doubt`; PLAN-utility step 5b, the user, 2026-12-29): on the wire, at the forwarder and
in the Motor on a fake port and clock, then in a whole card hunt (tests/test_card_hunt.py's stand-ins). THE REAL CASE (the hunt 20261228_224013_card_hunt_1): no answer for 322 ms,
the late answers 217-401 ms after their commands, and `R`, asked 84 ms after the loss, answered in 101 ms."""
import threading
import time
from types import SimpleNamespace

import pytest

from neuro.config import Config
from neuro.config import Motor as MotorCfg
from neuro.forward import Forwarder
from neuro.humanize import Humanizer
from neuro.leonardo import CODES, Leonardo
from neuro.motor.motor import Motor
from test_card_hunt import quiet_after_the_hunt
from test_card_window import play, walks
from test_leonardo import Clock, FakeSerial

Q = (0x10, False)                       # the user's q key, as the hook sees it


class Board(FakeSerial):
    """A board on the fake clock: from `busy[0]` to `busy[1]` it does nothing, then all that came meanwhile, in its order. `lost`: commands that never reach it."""

    def __init__(self, clock):
        super().__init__()
        self.clock, self.busy, self.waiting, self.down, self.lost, self.log = clock, None, [], set(), 0, []

    def write(self, b):
        self.out += b
        if self.lost:
            self.lost -= 1
            return
        self.waiting.append(bytes(b))
        self.run()

    def run(self):
        if self.busy is not None and self.busy[0] <= self.clock() < self.busy[1]:
            return
        for f in self.waiting:
            op = chr(f[1])
            self.log.append((round(self.clock(), 3), op, f[2]))
            if op == "D":
                self.down.add(f[2])
            elif op == "U":
                self.down.discard(f[2])
            elif op == "R":
                self.down.clear()
            self.answer(f[4], 0)
        self.waiting.clear()

    def read(self, n):
        self.run()
        got = bytes(self.inbox[:n])
        del self.inbox[:n]
        return got


def rig(**kw):
    clock, said = Clock(), []
    ser = Board(clock)
    leo = Leonardo("COMx", serial_port=ser, threads=False, clock=clock, say=said.append, **kw)
    return leo, ser, clock, said


def codes(leo):
    return {CODES[k] for k in leo.down} | leo.user


def test_the_real_case_the_board_answers_again_and_every_key_is_up():
    leo, ser, clock, said = rig()
    leo.send("left", False)
    assert leo.ok and ser.down == {CODES["left"]}                       # (its answer read)
    ser.busy = (clock.t, clock.t + 0.42)
    leo.send("q", False)                                                # (its down is late: 0.42 s)
    clock.t += 0.322
    assert leo.ok and leo.unsure and leo.down == set() and leo.doubts == 1
    clock.t += 0.05
    leo.send("space", False)                                            # no key-down while it is unsure ...
    leo.send_code(CODES["w"], False)
    assert leo.ok and leo.unsure and codes(leo) == set() and ser.frames()[-1][0] == "R"
    clock.t += 0.06
    assert leo.ok and not leo.unsure and ser.down == codes(leo) == set()
    leo.send("space", False)                                            # ... and as ever once it is sure
    assert ser.down == codes(leo) == {CODES["space"]}
    clock.t += 5.0
    assert leo.ok and not leo.unsure and ser.down == {CODES["space"]}, "an `R` that came after the key"
    assert "asked again for 0.5 s" in said[0] and "answers again after" in said[1] and "asked again 1 time" in leo.stats()


def test_it_is_told_to_let_go_every_tenth_of_a_second_until_it_answers():
    leo, ser, clock, _ = rig()
    ser.board, ser.busy = False, (clock.t, 1e9)
    ser.out.clear()
    leo.send("q", False)
    t0 = clock.t
    while clock.t < t0 + 0.75:
        clock.t += 0.01
        assert leo.ok
    assert [f[0] for f in ser.frames()] == ["D"] + ["R"] * 5


def test_a_late_answer_to_an_older_command_is_not_enough():
    """The board may still have key-downs to do behind it: only the answer to the let-go says every key is up."""
    leo, ser, clock, _ = rig()
    ser.busy = (clock.t, 1e9)
    leo.send("q", False)
    seq = leo.seq
    clock.t += 0.31
    assert leo.ok and leo.unsure
    ser.answer(seq, 0)
    clock.t += 0.01
    assert leo.ok and leo.unsure


def test_a_let_go_that_never_reached_it_is_told_again():
    leo, ser, clock, _ = rig()
    leo.send("left", False)
    assert leo.ok
    ser.lost = 2                                                        # the next key's command and the first `R`
    leo.send("q", False)
    clock.t += 0.31
    assert leo.ok and leo.unsure and ser.down == {CODES["left"]}
    clock.t += 0.11
    assert leo.ok
    assert leo.ok and not leo.unsure and ser.down == set()


@pytest.mark.parametrize("retry", [None, 0.5, 0.0])
def test_no_answer_to_that_either_and_the_link_is_lost_as_before(retry):
    leo, ser, clock, said = rig(retry_s=retry)
    ser.busy = (clock.t, 1e9)
    leo.send("q", False)
    t0, lost = clock.t, None
    while lost is None and clock.t < t0 + 3:
        clock.t += 0.01
        if not leo.ok:
            lost = clock.t - t0
    assert lost == pytest.approx(0.31 if retry == 0.0 else 0.82, abs=0.03) and not leo.unsure
    assert "no answer from the board for" in leo.error and MotorCfg().link_retry_s == 0.5
    n = len(ser.out)
    leo.send("left", False)
    assert len(ser.out) == n


def test_a_port_that_fails_while_it_is_unsure_is_lost_at_once():
    leo, ser, clock, _ = rig()
    ser.busy = (clock.t, 1e9)
    leo.send("q", False)
    clock.t += 0.31
    assert leo.ok and leo.unsure

    def write(b):
        raise OSError("the cable is out")
    ser.write = write
    clock.t += 0.11
    leo.ok                                                              # noqa: B018 (its next `R` fails)
    assert not leo.ok and not leo.unsure and "cable" in leo.error


# ---- the user's keyboard through it ------------------------------------------------------------------------------------------------------------------
def test_the_users_held_key_goes_up_and_is_pressed_again_once_the_board_answers():
    leo, ser, clock, _ = rig()
    fwd = Forwarder(leo, clock=clock, remote=True)
    notes = []
    fwd.tap = SimpleNamespace(note=lambda key, up, t, why="": notes.append((up, why)))
    assert fwd.event(*Q, up=False) is True and leo.ok and ser.down == {CODES["q"]}
    ser.busy = (clock.t, clock.t + 0.4)
    leo.beat()
    clock.t += 0.31
    assert fwd.event(*Q, up=False) is True                              # its auto-repeat: swallowed, typed nowhere
    assert leo.unsure and leo.user == set() and notes[1:] == [(True, "asked again")]
    clock.t += 0.1
    assert fwd.event(*Q, up=False) is True and ser.down == leo.user == {CODES["q"]} and notes[-1] == (False, "")
    assert fwd.event(*Q, up=True) is True and ser.down == set()
    assert fwd.n["deadman"] == 0 and "dropped while the board did not answer" in fwd.stats()


# ---- the Motor behind it -----------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("looked", [True, False])
def test_the_motor_believes_no_key_down_that_is_not_though_nobody_looked_meanwhile(looked):
    """`looked` False: the board is silent and sure again between two questions of the key clock."""
    leo, ser, clock, _ = rig()
    m = Motor(leo.send, lambda: leo.ok, Humanizer(0.0, 1), clock=clock, link=leo)
    m.hold({"left"})
    for _ in range(100):
        clock.t += 0.005
        m.tick(clock.t)
        m.keys.pump(clock.t)
    assert m.held() == {"left"} and ser.down == {CODES["left"]}
    ser.busy = (clock.t, clock.t + 0.35)
    leo.beat()
    clock.t += 0.31
    if looked:
        m.keys.pump(clock.t)
        assert m.held() == set() and m.want == set() and m.dropped == 1
        m.keys.at(clock.t, "space", False)                             # a key asked while it is unsure
        m.keys.pump(clock.t)
        assert m.held() == set() and not [x for x in ser.waiting if x[1] == ord("D")]
    else:
        assert leo.ok and leo.unsure                                   # (somebody else asked: the heartbeat's thread)
    clock.t += 0.1
    assert leo.ok and not leo.unsure and ser.down == set()
    ups = m.tick(clock.t + 0.02)
    assert m.held() == set() and m.want == set() and m.dropped >= 1 and not m.lost_focus
    assert [(k["key"], k["down"]) for k in ups][-1] == ("left", False)
    m.keys.at(clock.t, "space", False)
    m.keys.pump(clock.t)
    assert m.held() == {"space"} and ser.down == codes(leo) == {CODES["space"]}


# ---- a card hunt -------------------------------------------------------------------------------------------------------------------------------------
def silent(c, secs):
    """The board answers nothing for `secs`; what came meanwhile is answered then."""
    ser, held = c.leo.ser, []
    ser.board, write = False, ser.write
    ser.write = lambda b: (held.append(bytes(b)) if not ser.board else None, write(b))
    c.quiet_t = time.perf_counter()

    def back():
        ser.board = True
        for b in held:
            ser.answer(b[4], 0)
        c.sure_t = time.perf_counter()
    threading.Timer(secs, back).start()


@pytest.mark.parametrize("control", [False, True])
def test_a_hunt_goes_on_over_the_real_case(tmp_path, monkeypatch, control):
    def act(c, k):
        if k == 5:
            walks(c)
        if k == 15 and control:
            c.hands.keys.inject("printscreen")
        if k == 25:
            silent(c, 0.45)
            c.leo.beat()                                               # (under Control the board's own thread beats: this fake has none)
        if k == 60:
            c.end = sorted(c.hunts[-1].motor.held())
            c.hands.keys.inject("f8")
    g = play(tmp_path, monkeypatch, act)
    assert g.h.status == "stopped by F8" and g.beeps == [] and not g.hands.lost and g.c.leo.doubts == 1
    asked = [r["t"] for r in g.board if r.get("board") == "asked again"]
    assert len(asked) == 1 and 0.25 < asked[0] - g.c.quiet_t < 0.6 and "the board answers again" in g.log
    assert not [r for r in g.board if r.get("op") == "D" and asked[0] < r["t"] < g.c.sure_t]
    if control:
        assert g.hands.owner == "pc1" and "CONTROL" in [t["mode"] for t in g.looks][-10:]
    else:
        assert g.c.end == ["right"] and [r["t"] > g.c.sure_t for r in g.downs] == [False, True]
        assert len(g.resets) in (1, 2) and g.resets[-1] > g.c.sure_t           # (two: the key clock found it first, inside a look)
    quiet_after_the_hunt(g.board)


def test_a_board_that_stays_silent_ends_the_hunt_with_the_alarm_alone(tmp_path, monkeypatch):
    def act(c, k):
        if k == 5:
            walks(c)
        if k == 25:
            silent(c, 9.0)
    g = play(tmp_path, monkeypatch, act)
    end = [r["t"] for r in g.board if r.get("board") == "lost"][0]
    assert g.h.status.startswith("stopped by the guard: the link to the board is lost") and g.beeps == [1] and g.horn == [] and g.m.names == []
    assert 0.75 < end - g.c.quiet_t < 1.3 and g.hands.owner == "pc1" and g.hands.lost


def test_on_this_pc_the_unsure_board_is_a_pause():
    from neuro import keyboard
    kb = keyboard.Keyboard(None, Humanizer(0.0, 1), Config().humanize)
    kb.hwnd = keyboard.user32.GetForegroundWindow()
    keyboard.use_sender(SimpleNamespace(ok=True, unsure=False))
    try:
        assert kb.focused()
        keyboard.use_sender(SimpleNamespace(ok=True, unsure=True))
        assert not kb.focused()
    finally:
        keyboard.use_sender(None)


def test_an_answer_that_comes_between_the_question_and_the_lock_is_no_doubt():
    leo, ser, clock, said = rig()
    ser.busy = (clock.t, 1e9)
    leo.send("q", False)
    since, now = leo._unanswered, clock.t + 0.31
    leo.on_answer(leo.seq, 0)
    leo._doubt(since, now)
    leo._doubt(None, now)                                               # (it was unsure when asked, and sure by now)
    assert leo.doubts == 0 and not leo.unsure and leo.down == {"q"} and said == []
