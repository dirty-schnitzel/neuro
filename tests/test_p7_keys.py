"""tools/hw/p7_keys.py (PLAN-motor M4a = PLAN-second-pc P7): the key sequences, the player on a fake board and a fake
clock, and the Notepad reading on drawn strips. No serial port, no card, nothing pressed."""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("p7_keys", ROOT / "tools" / "hw" / "p7_keys.py")
p7 = importlib.util.module_from_spec(_spec)
sys.modules["p7_keys"] = p7
_spec.loader.exec_module(p7)


# ------------------------------------------------------------------------------------------------ the sequences
def test_a_hold_is_one_down_and_one_up_the_time_apart():
    assert p7.hold("m", 3.0) == ([(0.0, "m", False), (3.0, "m", True)], 3.0)


def test_a_roll_puts_the_keys_down_20_ms_apart_and_up_together():
    ev, end = p7.roll(["h", "n", "u", "w"], gap=0.02, hold=0.25)
    downs = [e for e in ev if not e[2]]
    ups = [e for e in ev if e[2]]
    assert [round(t, 3) for t, _, _ in downs] == [0.0, 0.02, 0.04, 0.06]
    assert [k for _, k, _ in downs] == ["h", "n", "u", "w"]
    assert {round(t, 3) for t, _, _ in ups} == {0.31} and len(ups) == 4
    assert end == pytest.approx(0.31)


def test_a_chord_has_the_attack_37_ms_after_the_jump():
    ev, _ = p7.chord("shift", "space", lag=0.037)
    d = {(k, up): t for t, k, up in ev}
    assert d[("space", False)] - d[("shift", False)] == pytest.approx(0.037)
    assert d[("shift", True)] > d[("shift", False)] and d[("space", True)] > d[("space", False)]


def test_both_walk_keys_the_second_0_2_s_later_the_first_up_1_s_after_that():
    ev, end = p7.both("left", "right")
    d = {(k, up): t for t, k, up in ev}
    assert d[("right", False)] - d[("left", False)] == pytest.approx(0.2)
    assert d[("left", True)] - d[("right", False)] == pytest.approx(1.0)
    assert d[("right", True)] > d[("left", True)]
    assert end == max(d.values())


def test_the_game_program_alternates_and_counts_each_part():
    items = p7.game_items(attack="space", jump="shift")
    parts = [p for p, _, _ in items]
    assert parts.count("attack") == 3 and parts.count("walk") == 3
    assert parts.count("chord") == 10 and parts.count("both") == 5
    walks = [ev[0][1] for p, ev, _ in items if p == "walk"]
    assert walks == ["right", "left", "right"]                 # net one walk: the floor holds it
    firsts = [ev[0][1] for p, ev, _ in items if p == "both"]
    assert firsts == ["left", "right", "left", "right", "left"]
    events, marks = p7.flatten(items, gap=2.0)
    assert len(marks) == len(items)
    assert all(b[1] >= a[2] + 2.0 - 1e-9 for a, b in zip(marks, marks[1:]))   # every item after the last one's end
    assert events == sorted(events, key=lambda e: e[0])
    assert p7.length(events) < 300                              # stop rule 6: at most 5 minutes


def test_the_program_never_leaves_a_key_down():
    events, _ = p7.flatten(p7.game_items(attack="space", jump="shift"), gap=2.0)
    down = set()
    for _, k, up, _ in events:
        if up:
            assert k in down
            down.discard(k)
        else:
            assert k not in down
            down.add(k)
    assert not down


# ------------------------------------------------------------------------------------------------- the player
class FakeClock:
    def __init__(self):
        self.t = 100.0

    def now(self):
        return self.t

    def sleep(self, s):
        self.t += max(s, 0.0005)


def test_the_player_writes_each_key_at_its_due_time_and_notes_it():
    c = FakeClock()
    sent, noted = [], []
    events = [(0.0, "shift", False, "chord"), (0.037, "space", False, "chord"), (0.09, "shift", True, "chord"),
              (0.137, "space", True, "chord")]
    out = p7.play(events, lambda k, up: sent.append((c.now(), k, up)), clock=c.now, sleep=c.sleep,
                  note=lambda k, up, t: noted.append((k, up, t)))
    assert [(k, up) for _, k, up in sent] == [(k, up) for _, k, up, _ in events]
    t0 = sent[0][0]
    for (t, _, _), (due, *_rest) in zip(sent, events):
        assert t - t0 == pytest.approx(due, abs=0.002)
    assert len(noted) == 4 and noted[1][0] == "space"
    assert [r["key"] for r in out] == ["shift", "space", "shift", "space"]


def test_f8_stops_the_player_before_the_next_key():
    c = FakeClock()
    sent = []
    events = [(0.0, "m", False, "x"), (3.0, "m", True, "x"), (4.0, "h", False, "y"), (4.1, "h", True, "y")]
    with pytest.raises(p7.Stopped):
        p7.play(events, lambda k, up: sent.append((k, up)), clock=c.now, sleep=c.sleep, stop=lambda: c.now() > 101.0)
    assert sent == [("m", False)]                               # the caller's board.close() lets go of the M


def test_the_key_names_reach_the_board_codes_and_the_key_log():
    assert p7.ident("left") == (0x4B, True) and p7.ident("backspace") == (0x0E, False)
    assert p7.ident("m") == (0x32, False)
    for k in ("left", "right", "shift", "space", "ctrl", "a", "m", "h", "n", "u", "w", "backspace"):
        assert isinstance(p7.code(k), int)


# ------------------------------------------------------------------------------------------- reading Notepad
def strip_with(n, adv=8, x0=10, caret=False, width=900, static=()):
    """A text line of `n` characters: each a dark 6 px block in an 8 px cell; Notepad's caret 1 px after the text."""
    s = np.full((16, width), 235, np.uint8)
    for i in range(n):
        s[2:14, x0 + i * adv: x0 + i * adv + 6] = 30
    if caret:
        s[1:15, x0 + n * adv] = 20
    for c in static:
        s[:, c] = 40
    return s


def test_ink_right_ignores_columns_dark_with_no_text():
    static = p7.static_columns(strip_with(0, static=(850,)), thr=130)
    assert p7.ink_right(strip_with(0, static=(850,)), 130, static) == -1
    assert p7.ink_right(strip_with(3, static=(850,)), 130, static) == 10 + 2 * 8 + 5


def test_the_steps_count_characters_and_ignore_the_caret():
    adv, rows, t = 8, [], 0.0
    # one character, then repeats every 2nd frame after the delay; the caret blinks on and off every 30 frames
    n = 0
    for f in range(240):
        t = f / 60
        if f == 3:
            n = 1
        if f >= 3 + 30 and (f - 33) % 2 == 0:
            n += 1
        caret = (f // 30) % 2 == 0
        rows.append((t, p7.ink_right(strip_with(n, adv=adv, caret=caret), 130, np.zeros(900, bool))))
    times = p7.char_times(rows, adv, e1=15)
    assert len(times) == n
    assert times[0] == pytest.approx(3 / 60)
    assert times[1] - times[0] == pytest.approx(0.5)
    rep = p7.repeat_of(times)
    assert rep["delay_s"] == pytest.approx(0.5)
    assert rep["rate_hz"] == pytest.approx(30.0, rel=0.01)
    assert rep["chars"] == n


def test_two_characters_in_one_frame_count_as_two():
    rows = [(0.0, -1), (0.1, p7.ink_right(strip_with(2), 130, np.zeros(900, bool)))]
    assert len(p7.char_times(rows, 8, e1=15)) == 2


def test_the_advance_and_the_first_characters_end_from_two_bright_looks():
    one, two = strip_with(1), strip_with(2)
    adv, e1 = p7.advance(one, two, 130, np.zeros(900, bool))
    assert adv == 8 and e1 == 15


def test_this_pcs_repeat_from_its_settings():
    assert p7.nominal_repeat(1, 31) == pytest.approx((0.5, 30.0))
    assert p7.nominal_repeat(0, 0) == pytest.approx((0.25, 2.5))


def test_the_ten_percent_rule():
    assert p7.within(0.53, 0.5, 0.10) and not p7.within(0.56, 0.5, 0.10)


def test_the_cards_rate_from_arrivals():
    t = [i / 60 for i in range(601)]
    assert p7.rate_of(t) == pytest.approx(60.0)
    assert p7.RATE_OK[0] <= p7.rate_of(t) <= p7.RATE_OK[1]
    assert not (p7.RATE_OK[0] <= p7.rate_of([i / 61.3 for i in range(601)]) <= p7.RATE_OK[1])
