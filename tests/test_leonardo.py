"""Keys through the Arduino Leonardo (neuro/leonardo.py): the frames on the wire, no board needed."""
import time

import pytest

from neuro import keyboard
from neuro.leonardo import CODES, DEADMAN, Leonardo, frame


class FakeSerial:
    """The adapter, with a board behind it that answers every command (`board` False: a silent board)."""

    def __init__(self):
        self.out = bytearray()
        self.inbox = bytearray()
        self.fail = False
        self.closed = False
        self.board = True
        self.status = {}                       # (op, a) -> the status the firmware answers it with (else 0)

    def write(self, b):
        if self.fail:
            raise OSError("the cable is out")
        self.out += b
        if self.board:
            for i in range(0, len(b), 6):
                self.answer(b[i + 4], self.status.get((chr(b[i + 1]), b[i + 2]), 0))

    def answer(self, seq, status):
        a = bytes([0x5A, seq, status, 1, 2, 3, 4])
        x = 0
        for v in a:
            x ^= v
        self.inbox += a + bytes([x])

    def read(self, n):
        got = bytes(self.inbox[:n])
        del self.inbox[:n]
        if not got:
            time.sleep(0.001)                  # (the reader thread's test: a real port waits for its timeout)
        return got

    def close(self):
        self.closed = True

    def frames(self):
        """[(op, a, b)] of everything written, each frame's start byte and checksum checked."""
        got = []
        for i in range(0, len(self.out), 6):
            f = self.out[i:i + 6]
            assert f[0] == 0xA5
            assert f[0] ^ f[1] ^ f[2] ^ f[3] ^ f[4] == f[5]
            got.append((chr(f[1]), f[2], f[3]))
        return got


def link(tick_ms=0.0, clock=lambda: 100.0):
    ser = FakeSerial()
    leo = Leonardo("COMx", tick_ms=tick_ms, serial_port=ser, threads=False, clock=clock, say=lambda s: None)
    start = ser.frames()
    ser.out.clear()
    return leo, ser, start


def test_every_key_the_bot_knows_has_a_code():
    for name in list(keyboard.SCAN) + list(keyboard.EXTENDED):
        assert name in CODES, name
    assert CODES["left"] == 0xD8 and CODES["right"] == 0xD7 and CODES["up"] == 0xDA and CODES["down"] == 0xD9
    assert CODES["q"] == ord("q") and CODES["1"] == ord("1") and CODES["space"] == 0x20
    assert CODES["shift"] == 0x81 and CODES["ctrl"] == 0x80 and CODES["alt"] == 0x82
    assert CODES["f1"] == 0xC2 and CODES["f10"] == 0xCB and CODES["pagedown"] == 0xD6


def test_frame_layout():
    f = frame("D", 0x71, 0, 7)
    assert f[:5] == bytes([0xA5, ord("D"), 0x71, 0, 7]) and f[5] == 0xA5 ^ ord("D") ^ 0x71 ^ 7


def test_start_releases_everything_then_sets_the_mode():
    _, _, start = link()
    assert start == [("R", 0, 0), ("T", 0, 15)]
    _, _, start = link(tick_ms=7.5)
    assert start == [("R", 0, 0), ("T", 1, 15)]
    _, _, start = link(tick_ms=4.0)
    assert start == [("R", 0, 0), ("T", 1, 8)]


def test_down_and_up_go_out_once():
    leo, ser, _ = link()
    leo.send("q", False)
    leo.send("q", False)          # the KeyDriver's repeat of a held key: Windows repeats a real keyboard itself
    leo.send("left", False)
    leo.send("q", True)
    leo.send("q", True)
    assert ser.frames() == [("D", ord("q"), 0), ("D", 0xD8, 0), ("U", ord("q"), 0)]
    assert leo.down == {"left"}


def test_the_dead_man_forgets_what_was_down():
    leo, ser, _ = link()
    leo.send("q", False)
    ser.out.clear()
    leo.on_answer(0, DEADMAN)     # the firmware let go of everything
    assert leo.down == set() and leo.deadman == 1
    leo.send("q", False)
    assert ser.frames() == [("D", ord("q"), 0)]


def test_release_all_and_close():
    leo, ser, _ = link(tick_ms=7.5)
    leo.send("q", False)
    ser.out.clear()
    leo.release_all()
    assert ser.frames() == [("R", 0, 0)] and leo.down == set()
    ser.out.clear()
    leo.close()
    assert ser.frames()[0] == ("R", 0, 0) and ser.closed


def test_a_dead_link_does_not_raise_and_is_not_ok():
    leo, ser, _ = link()
    assert leo.ok
    ser.fail = True
    leo.send("q", False)
    assert not leo.ok and "cable" in leo.error


def test_an_unknown_key_is_refused():
    leo, _, _ = link()
    with pytest.raises(KeyError):
        leo.send("f13", False)


def test_keyboard_sends_through_the_sender():
    leo, ser, _ = link()
    keyboard.use_sender(leo)
    try:
        keyboard._send("right", False)
        keyboard._send("right", True)
    finally:
        keyboard.use_sender(None)
    assert ser.frames() == [("D", 0xD7, 0), ("U", 0xD7, 0)]


def test_stats_of_one_hunt_count_from_its_mark():
    """serve stays loaded over many hunts: a hunt's log line counts only what happened since its own mark."""
    leo, ser, _ = link()                       # its start: R and T, answered
    leo.send("q", False)                       # an earlier hunt
    assert leo.ok                              # (its answer read)
    mark = leo.mark()
    ser.status[("D", ord("w"))] = 2            # refused
    leo.send("left", False)
    leo.send("w", False)
    leo.on_answer(0, DEADMAN)
    assert leo.stats(mark) == "arduino COMx: 2 commands, 1 answered, 1 refused, dead-man 1"
    assert leo.stats().startswith(f"arduino COMx: {leo.sent} commands, 4 answered, 1 refused, dead-man 1")


def test_keyboard_sender_stats():
    assert keyboard.sender_mark() is None and keyboard.sender_stats(None) == ""      # SendInput: no line
    leo, ser, _ = link()
    keyboard.use_sender(leo)
    try:
        mark = keyboard.sender_mark()
        keyboard._send("right", False)
        assert keyboard.sender_stats(mark) == "arduino COMx: 1 commands, 1 answered, 0 refused, dead-man 0"
        ser.fail = True
        keyboard._send("right", True)
        assert "LINK LOST" in keyboard.sender_stats(mark)
    finally:
        keyboard.use_sender(None)


def test_stats_name_the_tick_mode():
    """A hunt's log must say how its keys were sent: at once, or on the firmware's own clock."""
    leo, _, _ = link(tick_ms=7.5)
    assert leo.stats(leo.mark()) == "arduino COMx, 7.5 ms tick: 0 commands, 0 answered, 0 refused, dead-man 0"


class Clock:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


def test_start_refuses_a_board_that_does_not_answer():
    """A wrong port, the wires swapped, the Leonardo's own USB plug out: the adapter takes the bytes all the same."""
    ser = FakeSerial()
    ser.board = False
    with pytest.raises(ConnectionError, match="no answer from the board"):
        Leonardo("COMx", serial_port=ser, threads=False, start_s=0.05, say=lambda s: None)
    assert ser.closed


def test_start_refuses_a_port_that_cannot_be_written():
    ser = FakeSerial()
    ser.fail = True
    with pytest.raises(ConnectionError, match="cable"):
        Leonardo("COMx", serial_port=ser, threads=False, start_s=0.05, say=lambda s: None)


def test_a_board_that_stops_answering_loses_the_link():
    clock = Clock()
    leo, ser, _ = link(clock=clock)
    ser.board = False                          # unplugged / reset after the start: the writes still succeed
    leo.send("q", False)
    clock.t += 0.2
    assert leo.ok                              # an answer may still be on its way
    clock.t += 0.2
    assert leo.ok and leo.unsure               # asked again: test_link_again.py
    clock.t += 0.51
    assert not leo.ok and "no answer" in leo.error
    ser.out.clear()
    leo.send("left", False)
    assert ser.frames() == []                  # nothing is sent any more
    ser.board = True
    leo._write("H")
    assert not leo.ok                          # and it stays lost: serve is restarted


def test_answers_keep_the_link_and_quiet_is_not_silence():
    clock = Clock()
    leo, ser, _ = link(clock=clock)
    clock.t += 5.0                             # nothing sent, nothing owed
    assert leo.ok
    leo.send("q", False)
    clock.t += 1.0
    assert leo.ok                              # it was answered
    ser.answer(0, 0)                           # one answer more than asked for: harmless
    leo.send("q", True)
    clock.t += 1.0
    assert leo.ok


def test_a_refused_key_is_forgotten_and_its_owner_told():
    """The firmware's six keys are down, or its queue is full: it never made this key event."""
    leo, ser, _ = link()
    dropped = []
    leo.on_drop = lambda code, up: dropped.append((code, up))
    ser.status[("D", ord("q"))] = 2
    leo.send("q", False)
    assert leo.ok
    assert dropped == [(ord("q"), False)] and leo.down == set() and leo.refused == 1
    del ser.status[("D", ord("q"))]
    ser.out.clear()
    leo.send("q", False)                       # the bot's next press of it is sent again
    assert ser.frames() == [("D", ord("q"), 0)]
    ser.status[("D", 0x2B + 136)] = 2
    leo.send_code(0x2B + 136, False)           # the user's (forward.py)
    assert leo.ok and leo.user == set() and dropped[-1] == (0x2B + 136, False)


def test_the_dead_man_tells_the_forwarder():
    leo, ser, _ = link()
    resets = []
    leo.on_reset = lambda: resets.append(1)
    leo.send_code(0x2B + 136, False)
    leo.on_answer(0, DEADMAN)
    assert resets == [1] and leo.user == set()


def test_the_reader_thread_finds_a_silent_board():
    """The real threads: the start waits for the reader, a board that goes quiet is found by the heartbeat."""
    ser = FakeSerial()
    leo = Leonardo("COMx", serial_port=ser, heartbeat_s=0.04, answer_s=0.1, say=lambda s: None, probe_s=0.05)
    try:
        assert leo.ok and leo.answered >= 2
        time.sleep(0.15)
        assert leo.ok                          # heartbeats, answered
        ser.board = False
        end = time.perf_counter() + 2.0
        while leo.ok and time.perf_counter() < end:
            time.sleep(0.01)
        assert not leo.ok and "no answer" in leo.error
    finally:
        leo.close()


class BoardSerial(FakeSerial):
    """A board with a clock of its own: every answer carries `us`, its micros."""

    def __init__(self):
        super().__init__()
        self.us = 5_000_000

    def answer(self, seq, status):
        a = bytes([0x5A, seq, status]) + self.us.to_bytes(4, "little")
        x = 0
        for v in a:
            x ^= v
        self.inbox += a + bytes([x])


def lost_link(probe_s=0.05):
    """A link whose board went silent after the start, with one key command open (lost with no asking again)."""
    clock, ser, said = Clock(), BoardSerial(), []
    leo = Leonardo("COMx", serial_port=ser, threads=False, clock=clock, say=said.append, probe_s=probe_s, retry_s=0.0)
    assert leo.ok
    ser.board = False
    leo.send("q", False)
    clock.t += 0.4
    assert not leo.ok
    return leo, ser, clock, said


def test_an_answer_read_before_the_write_returns_is_not_owed_again():
    """The reader thread can take a command's answer before the writer's next line runs: that answer must not
    leave the command "open" (0.3 s later the link was called lost with every command answered)."""
    clock = Clock()
    leo, ser, _ = link(clock=clock)

    def write(b, plain=ser.write):
        plain(b)
        while leo._read_once():                # the reader thread, first
            pass
    ser.write = write
    leo.send("q", False)
    clock.t += 0.4
    assert leo.ok and leo.answered == 3


def test_a_lost_link_names_the_commands_left_open():
    leo, ser, clock, said = lost_link()
    assert "is lost (no answer from the board for 400 ms)" in said[0]
    assert "not answered: D 0x71 400 ms ago" in said[1] and "the last answer came 400 ms before" in said[1]


def test_asked_again_a_board_that_ran_on_says_so_and_lets_go():
    """The board was there all along (busy, or its answer was lost on the wire): its clock went on."""
    leo, ser, clock, said = lost_link()
    ser.out.clear()
    ser.board, ser.us = True, 5_400_000        # 0.4 s after its last answer, as on this PC's clock
    leo.close()
    assert ser.frames()[0] == ("R", 0, 0)      # past the lost flag: the keys go up now, not at the dead-man
    assert "answered in 0 ms" in leo.after and "clock ran on" in leo.after
    assert leo.after in said[-1] and leo.after in leo.stats() and not leo.ok


def test_asked_again_a_board_that_started_again_says_when():
    leo, ser, clock, said = lost_link()
    ser.board, ser.us = True, 120_000          # its clock is 0.12 s old: a reset, or its power
    leo.close()
    assert "started again 0.12 s before" in leo.after


def test_asked_again_a_silent_board_says_so():
    leo, ser, clock, said = lost_link()
    leo.close()
    assert "no answer in 0.05 s" in leo.after and ser.closed


def test_an_answer_after_the_loss_is_counted_late():
    """The board was busy, not gone: the open command's answer comes after the link was given up."""
    leo, ser, clock, said = lost_link()
    clock.t += 0.1
    ser.us = 5_500_000
    ser.answer(leo.seq, 0)
    ser.board = True
    leo.close()
    assert "1 late answer (500 ms after its command: the board was busy)" in leo.after
    assert "clock ran on" in leo.after


def test_a_port_that_cannot_be_written_is_not_asked_again():
    leo, ser, _ = link()
    ser.fail = True
    leo.send("q", False)
    leo.close()
    assert leo.after == "" and "cable" in leo.error


def test_a_read_that_fails_loses_the_link_with_its_reason():
    """The reader thread must not die quietly: everything after it reads as a silent board."""
    ser = FakeSerial()
    leo = Leonardo("COMx", serial_port=ser, heartbeat_s=0.04, answer_s=0.1, say=lambda s: None, probe_s=0.05)
    try:
        def read(n):
            raise OSError("ClearCommError failed")
        ser.read = read
        end = time.perf_counter() + 2.0
        while leo.ok and time.perf_counter() < end:
            time.sleep(0.01)
        assert not leo.ok and "reading the port failed" in leo.error and "ClearCommError" in leo.error
    finally:
        leo.close()
