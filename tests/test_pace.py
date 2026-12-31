"""The bot's rate (neuro/runtime/pace.py; docs/prompts/bot-fps.md step 3's gate): a fake screen that yields numbered
frames on a 60-a-second clock and a perceiver that takes 18 ms. No game, no sleeping: the clock is the test's."""
import pytest

from neuro.runtime.pace import RATES, Pacer, every


class FakeScreen:
    """Frame j exists from j / 60 s on. `grab` gives the NEWEST frame, waiting (the clock moves) for one newer than
    the last it gave - dxcam's get_latest_frame. `counted` False: no frame count (mss) and every grab costs
    `grab_s`."""

    def __init__(self, counted=True, grab_s=0.0, count0=7):
        self.t, self.counted, self.grab_s, self.count0 = 0.0, counted, grab_s, count0
        self.given = -1

    def clock(self):
        return self.t

    def sleep(self, s):
        self.t += s

    def grab(self):
        if not self.counted:
            self.t += self.grab_s
            return int(self.t * 60 + 1e-6), None
        j = int(self.t * 60 + 1e-6)
        if j <= self.given:
            j = self.given + 1
            self.t = j / 60
        self.given = j
        return j, self.count0 + j + 1               # (the count of frames committed so far)


def loop(bot_fps, ticks, work_s=0.018, **kw):
    scr = FakeScreen(**kw)
    tapped = []
    p = Pacer(scr.grab, bot_fps, tap=lambda f, t: tapped.append(f), clock=scr.clock, sleep=scr.sleep)
    seen = []
    for _ in range(ticks):
        f, t = p.next()
        assert t == scr.t
        seen.append(f)
        scr.t += work_s                             # the perceiver + the brain
    return p, seen, tapped


def test_30_perceives_every_second_frame_and_the_tap_gets_every_frame():
    p, seen, tapped = loop(30, 300)
    assert seen == list(range(0, 600, 2))
    assert tapped == list(range(0, 599))            # every frame up to the last one perceived
    assert p.late == 0 and p.passed == 0 and p.ticks == 300
    assert p.reached() == pytest.approx(30.0, abs=1e-6)
    assert max(p.gaps) == pytest.approx(1 / 30, abs=1e-9)
    assert "asked 30 a second, reached 30.0" in p.line() and "late ticks 0 of 300" in p.line()


def test_60_with_18_ms_of_work_reports_its_late_ticks():
    p, seen, tapped = loop(60, 300)
    assert p.late > 0                               # 18 ms does not fit 16.7: about one frame in 13 is passed over
    assert p.late == p.passed == seen[-1] + 1 - len(seen)
    assert seen == tapped                           # what the loop could not take, the tap did not get either
    assert 54 < p.reached() < 57
    assert f"late ticks {p.late} of 300" in p.line()


def test_20_perceives_every_third_frame():
    p, seen, tapped = loop(20, 100)
    assert seen == list(range(0, 300, 3))
    assert tapped == list(range(0, 298))
    assert p.late == 0


def test_a_slow_tick_is_late_once_and_the_rhythm_stays_on_its_grid():
    scr = FakeScreen()
    p = Pacer(scr.grab, 30, clock=scr.clock, sleep=scr.sleep)
    seen = []
    for work in (0.018, 0.018, 0.050, 0.018, 0.018):
        seen.append(p.next()[0])
        scr.t += work
    seen.append(p.next()[0])
    assert seen == [0, 2, 4, 7, 8, 10]              # frame 6 was due while the 50 ms tick ran: 7 is taken, late
    assert p.late == 1 and p.passed == 2            # (5 and 6 were never taken)


def test_45_and_other_rates_that_do_not_divide_60_are_refused():
    assert RATES == (60, 30, 20, 15, 12, 10)
    assert [every(r) for r in RATES] == [1, 2, 3, 4, 5, 6]
    for bad in (45, 0, 25, 120, 7.5, 5):
        with pytest.raises(ValueError, match="60, 30, 20, 15, 12, 10"):
            every(bad)
    with pytest.raises(ValueError):
        Pacer(lambda: (None, None), 45)


def test_no_frame_count_is_paced_by_time():
    """The mss fallback: no frame clock. A grab of 10 ms + 18 ms of work at 30: one look every 1/30 s."""
    p, seen, tapped = loop(30, 200, counted=False, grab_s=0.010)
    assert p.late == 0 and p.passed == 0
    assert p.reached() == pytest.approx(30.0, abs=0.05)
    assert max(p.gaps) < 0.0334 + 1e-6 and min(p.gaps) > 0.0333 - 1e-6
    assert tapped == seen                           # one grab a look: the tap gets the frames perceived
    p, _, _ = loop(30, 50, work_s=0.045, counted=False, grab_s=0.010)
    assert p.late == 49                             # 55 ms a tick: every look comes a slot late, and says so


def test_reset_perceives_the_next_frame_and_counts_no_gap_across_the_pause():
    scr = FakeScreen()
    p = Pacer(scr.grab, 30, clock=scr.clock, sleep=scr.sleep)
    for _ in range(3):
        p.next()
        scr.t += 0.018
    scr.t += 5.0                                    # the game lost focus
    p.reset()
    f, _ = p.next()
    assert f == int(scr.t * 60 + 1e-6)
    assert p.late == 0 and max(p.gaps) < 0.034 and len(p.gaps) == 2
    scr.t += 0.018
    assert p.next()[0] == f + 2


def test_the_captures_counter_beginning_again_starts_afresh():
    scr = FakeScreen()
    p = Pacer(scr.grab, 30, clock=scr.clock, sleep=scr.sleep)
    for _ in range(4):
        p.next()
        scr.t += 0.018
    scr.count0 = -1000                              # the capture was re-made: its count starts again
    a = p.next()[0]
    scr.t += 0.018
    assert p.next()[0] == a + 2 and p.late == 0


def test_the_speed_line_is_the_ticks_work_and_its_parts():
    from neuro.runtime.pace import speed_line
    assert speed_line([]) == "speed: no ticks"
    line = speed_line([(10.0, {"fit": 5.0, "hud": 0.01}), (20.0, {"fit": 7.0}), (30.0, {"fit": 9.0, "hud": 0.02})])
    assert line == "speed: tick work p50 20.0 ms, p90 20.0 ms; perceive parts p50 [fit 7.0]"
