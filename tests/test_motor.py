"""The Motor and its key clock (neuro/motor/; PLAN-motor step M1): a fake clock and a fake serial port - no thread
(but one test), no board, no game. The first block states the KeyDriver's verbs as tests/test_keys.py does."""
import json
import time

from neuro.config import Humanize
from neuro.config import Motor as MotorCfg
from neuro.humanize import Humanizer
from neuro.leonardo import CODES, DEADMAN, Leonardo
from neuro.motor.clock import KeyClock
from neuro.motor.motor import Motor
from test_leonardo import FakeSerial


class Rig:
    """The Motor on a fake clock; `board`: its keys leave through a Leonardo on a fake serial port."""

    def __init__(self, jitter=0.25, seed=1, board=False, tmp=None, **mcfg):
        self.t = 0.0
        self.events = []                  # (t, key, "down"|"up") as handed to `send`
        self.focus = True
        self.ser = self.leo = None
        if board:
            self.ser = Board(lambda: self.t)
            self.leo = Leonardo("COMx", serial_port=self.ser, threads=False, clock=lambda: self.t,
                                say=lambda s: None)
            self.ser.out.clear()
        self.d = Motor(self.send, self.focused, Humanizer(jitter, seed), Humanize(seed=seed), clock=lambda: self.t,
                       link=self.leo, mcfg=MotorCfg(**mcfg), log_path=tmp)
        if not board:
            self.d.keys.repeat = (0.5, 0.033)             # (the Motor reads Windows' own: this PC's settings)
        if tmp is not None:
            self.d._f = open(tmp, "w", encoding="utf-8")

    def focused(self):
        return self.focus and (self.leo is None or self.leo.ok)

    def send(self, key, up):
        self.events.append((round(self.t, 3), key, "up" if up else "down"))
        if self.leo is not None:
            self.leo.send(key, up)

    def run(self, until, step=0.001, tick=None):
        """The clock's thread on the fake clock; `tick`: the hunt loop's `motor.tick` every so many seconds."""
        nxt = self.t
        while self.t < until:
            self.d.keys.pump(self.t)
            if tick is not None and self.t >= nxt:
                self.d.tick()
                nxt = self.t + tick
            if self.leo is not None:
                self.leo._beat_once()                     # the link's own heartbeat thread
            self.t = round(self.t + step, 6)

    def downs(self, key):
        return [t for t, k, e in self.events if k == key and e == "down"]

    def ups(self, key):
        return [t for t, k, e in self.events if k == key and e == "up"]


class Board(FakeSerial):
    """The fake serial port with the firmware's dead-man: `deadman(now)` = no command for 1 s."""

    def __init__(self, clock):
        super().__init__()
        self.clock, self.last = clock, clock()

    def write(self, b):
        super().write(b)
        self.last = self.clock()

    def deadman(self) -> bool:
        return self.clock() - self.last >= 1.0

    def ops(self, op):
        return [f for f in self.frames() if f[0] == op]


# ---- the old verbs, as tests/test_keys.py states them ----------------------------------------------------------
def test_several_keys_held_at_once():
    r = Rig()
    r.d.hold({"right", "shift"})
    r.run(0.1)
    assert r.d.held() == {"right", "shift"}
    r.d.hold({"right"})
    r.run(0.2)
    assert r.d.held() == {"right"} and r.ups("shift")


def test_keys_changed_together_never_change_at_the_same_instant():
    same = 0
    for seed in range(20):
        r = Rig(seed=seed)
        r.d.hold({"left", "space"})
        r.run(0.1)
        a, b = r.downs("left")[0], r.downs("space")[0]
        same += a == b
        assert 0.005 <= a <= 0.031 and 0.005 <= b <= 0.031          # the reaction pause
    assert same <= 2


def test_tap_does_not_block_and_has_a_varied_length():
    lengths = []
    for seed in range(10):
        r = Rig(seed=seed)
        assert r.d.tap("space", 0.13)
        r.run(0.5)
        (d,), (u,) = r.downs("space"), r.ups("space")
        lengths.append(round(u - d, 3))
    assert all(0.09 <= x <= 0.17 for x in lengths) and len(set(lengths)) > 5


def test_tap_while_walking_keeps_walking():
    r = Rig()
    r.d.hold({"left"})
    r.run(0.05)
    r.d.tap("space", 0.13)
    r.run(0.5)
    assert r.ups("left") == [] and r.ups("space")


def test_a_second_tap_of_the_same_key_is_dropped_while_one_waits_and_bursts_dont_overlap():
    r = Rig()
    assert r.d.tap("z", 0.09)
    assert not r.d.tap("z", 0.09)          # asked again next tick: no pile-up
    r.run(0.4)
    assert r.d.tap("z", 0.09)              # after it: fine
    r.run(0.8)
    d, u = r.downs("z"), r.ups("z")
    assert len(d) == 2 and u[0] < d[1]


def test_a_tap_asked_while_the_last_one_is_down_starts_a_gap_after_its_key_up():
    r = Rig()
    r.d.tap("z", 0.2)
    r.run(0.1)
    assert r.d.busy("z") and r.d.tap("z", 0.05)
    r.run(0.8)
    d, u = r.downs("z"), r.ups("z")
    assert len(d) == 2 and len(u) == 2 and 0.02 <= d[1] - u[0] <= 0.06     # tap_gap_s 0.035, varied


def test_a_tap_of_a_held_key_is_ignored():
    r = Rig()
    r.d.hold({"space"})
    assert not r.d.tap("space", 0.13)


def test_holding_a_key_mid_tap_keeps_it_down():
    r = Rig()
    r.d.tap("right", 0.3)
    r.run(0.1)
    r.d.hold({"right"})
    r.run(1.0)
    assert r.d.held() == {"right"} and r.ups("right") == []


def test_a_key_let_go_and_wanted_again_before_its_key_up_stays_down():
    r = Rig()
    r.d.hold({"right"})
    r.run(0.1)
    r.d.hold(set())
    r.d.hold({"right"})
    r.run(0.3)
    assert r.d.held() == {"right"} and r.ups("right") == [] and len(r.downs("right")) == 1


def test_auto_repeat_only_the_last_pressed_key_after_a_delay_without_a_board():
    r = Rig(jitter=0)
    r.d.hold({"left"})
    r.run(0.1)
    r.d.hold({"left", "up"})
    r.run(1.0)
    left, up = r.downs("left"), r.downs("up")
    assert len(left) == 1                                    # repeats moved to 'up', the newer key
    assert up[1] - up[0] >= 0.5 and 0.02 < up[2] - up[1] < 0.05


def test_focus_lost_releases_everything_and_drops_wishes():
    r = Rig()
    r.d.hold({"right"})
    r.d.tap("space", 0.13)
    r.run(0.02)
    r.focus = False
    r.run(0.1)
    assert r.d.held() == set() and r.d.lost_focus and not r.d.busy() and r.d.want == set()
    r.focus = True
    r.run(0.3)
    assert r.d.held() == set() and not r.d.lost_focus        # nothing comes back by itself


def test_the_guard_counts_each_time_it_drops_a_key_down_or_planned():
    """Who believes a key of ours still down reads it at the next look, when the guard sees nothing wrong any more."""
    r = Rig()

    def blink():
        r.focus = False
        r.run(r.t + 0.3)                                     # (asked every tick: counted once)
        r.focus = True
        r.run(r.t + 0.1)
        return r.d.dropped
    assert blink() == 0                                      # nothing of ours was down or to come
    r.d.hold({"right"})
    r.run(r.t + 0.3)
    assert blink() == 1 and blink() == 1
    r.d.tap("space", 0.1, after=0.2)                         # ... still to come
    assert blink() == 2 and r.downs("space") == []
    r.d.hold({"right"})
    r.run(r.t + 0.3)
    r.d.release_all()                                        # (a pause, the user's turn: let go of by whoever knows)
    assert blink() == 2 and r.d.hung == 0


def test_release_all_is_immediate():
    r = Rig()
    r.d.hold({"right", "up"})
    r.run(0.1)
    r.d.release_all()
    assert r.d.held() == set() and sorted(k for t, k, e in r.events if e == "up") == ["right", "up"]
    r.run(0.3)
    assert r.d.held() == set() and r.d.want == set()


def test_busy_and_cancel_taps():
    r = Rig()
    r.d.tap("space", 0.1)
    r.d.tap("z", 0.1, after=0.3)
    r.run(0.06)                                              # space is down, z still waits
    assert r.d.busy() and r.d.busy("space") and r.d.busy("z") and not r.d.busy("x")
    assert r.d.cancel_taps() == 1                            # only the one that has not gone down
    r.run(0.6)
    assert r.downs("z") == [] and len(r.ups("space")) == 1 and not r.d.busy() and r.d.sent == 2


def test_a_waiting_tap_is_dropped_when_its_key_is_asked_held():
    r = Rig()
    r.d.keys.repeat = None                                   # (count the presses, not the keyboard's repeat)
    r.d.tap("right", 0.1, after=0.2)
    r.d.hold({"right"})
    r.run(1.0)
    assert len(r.downs("right")) == 1 and r.ups("right") == [] and r.d.held() == {"right"}


def test_real_thread_runs_and_stops():
    sent = []
    d = Motor(lambda k, up: sent.append((k, up)), lambda: True, Humanizer(0.25, 3), Humanize()).start()
    d.tap("space", 0.03)
    time.sleep(0.15)
    d.stop()
    assert ("space", False) in sent and ("space", True) in sent


# ---- the clock ------------------------------------------------------------------------------------------------
def test_events_due_together_go_out_in_their_order_and_a_cancelled_one_never():
    sent, t = [], [0.0]
    c = KeyClock(lambda k, up: sent.append((k, up)), lambda: True, clock=lambda: t[0])
    a = c.at(0.010, "a", False)
    c.at(0.010, "b", False)
    x = c.at(0.010, "c", False)
    c.at(0.005, "d", False)
    c.cancel(x)
    assert c.pending(a) and not c.pending(x) and c.pump(0.0) == 0.005
    t[0] = 0.02
    assert c.pump(0.02) is None
    assert sent == [("d", False), ("a", False), ("b", False)] and not c.pending(a)


def test_a_down_for_a_key_that_is_down_and_an_up_for_one_that_is_not_are_not_sent():
    sent, t = [], [0.0]
    c = KeyClock(lambda k, up: sent.append((k, up)), lambda: True, clock=lambda: t[0])
    c.at(0.0, "a", False)
    c.at(0.001, "a", False)
    c.at(0.002, "b", True)
    c.pump(0.01)
    assert sent == [("a", False)] and c.sent == 1


def test_the_real_thread_writes_at_the_due_time():
    """Sleep then spin: on an idle machine every write is within a fraction of a millisecond (allowed here: a
    median under 0.5 ms, none over 10 - the gate's numbers are taken on the board, with the perception running)."""
    c = KeyClock(lambda k, up: None, lambda: True).start()
    t0 = time.perf_counter() + 0.02
    for i in range(40):
        c.at(t0 + i * 0.0073, "a", bool(i % 2))
    time.sleep(0.02 + 40 * 0.0073 + 0.05)
    c.stop()
    late = sorted(x[3] for x in c.log)
    assert len(late) == 40 and late[0] >= 0 and late[20] < 0.0005 and late[-1] < 0.010


def test_an_event_given_while_the_thread_sleeps_for_a_later_one_is_not_late():
    c = KeyClock(lambda k, up: None, lambda: True).start()
    now = time.perf_counter()
    c.at(now + 0.5, "a", False)
    time.sleep(0.05)
    c.at(time.perf_counter() + 0.01, "b", False)
    time.sleep(0.08)
    got = list(c.log)
    c.stop()
    assert [x[1] for x in got] == ["b"] and got[0][3] < 0.010


# ---- behind a board -------------------------------------------------------------------------------------------
def test_behind_a_board_a_held_key_gets_no_second_key_down():
    r = Rig(board=True)
    r.d.hold({"right"})
    r.run(2.0, tick=0.02)
    assert r.downs("right") == r.downs("right")[:1] and r.d.sent == 1
    assert r.ser.ops("D") == [("D", CODES["right"], 0)]


def test_focus_lost_releases_every_key_within_one_tick():
    r = Rig(board=True)
    r.d.hold({"right", "up"})
    r.run(0.1, tick=0.02)
    r.focus = False
    r.ser.out.clear()
    r.d.tick()                                               # (the clock's thread has not run since)
    assert r.d.held() == set() and r.leo.held() == set() and r.d.want == set() and r.d.lost_focus
    assert sorted(f[:2] for f in r.ser.frames() if f[0] != "H") == [("U", CODES["right"]), ("U", CODES["up"])]
    r.focus = True
    r.run(0.4, tick=0.02)
    assert r.leo.held() == set() and r.ser.ops("D") == []


def test_the_link_lost_releases_every_key_within_one_tick():
    r = Rig(board=True)
    r.d.hold({"right"})
    r.d.tap("space", 0.5)
    r.run(0.1, tick=0.02)
    assert r.d.held() == {"right", "space"}
    r.ser.fail = True                                        # the adapter's cable is out
    r.leo.beat()
    assert not r.leo.ok
    r.d.tick()
    assert r.d.held() == set() and r.leo.held() == set() and r.d.want == set() and not r.d.busy()


def test_the_heartbeat_comes_from_the_ticks_while_the_motor_has_keys():
    r = Rig(board=True)
    r.run(0.6)                                               # no hunt: the link's own heartbeat
    own = len(r.ser.ops("H"))
    assert own >= 2 and r.leo.own_beat
    r.ser.out.clear()
    r.d.hold({"right"})
    assert not r.leo.own_beat
    r.run(1.6, tick=0.02)
    assert 8 <= len(r.ser.ops("H")) <= 11 and not r.ser.deadman()       # beat_s 0.1: about ten a second
    r.d.release_all()                                        # a pause, the hunt's end: back to the link's own
    assert r.leo.own_beat
    r.ser.out.clear()
    r.run(2.8)
    assert len(r.ser.ops("H")) >= 3 and not r.ser.deadman()


def test_no_heartbeat_once_the_ticks_stop_so_the_boards_dead_man_fires_and_the_next_tick_releases_first():
    r = Rig(board=True)
    r.d.hold({"right"})
    r.run(0.5, tick=0.02)
    assert r.leo.held() == {CODES["right"]}
    r.ser.out.clear()
    last = r.ser.last
    r.run(0.5 + 1.2)                                         # the hunt loop hangs: the clock and the link go on
    assert r.ser.frames() == [] and r.ser.deadman() and 0.39 <= last <= 0.5     # 1.0 s after the last command (a heartbeat)
    r.leo.on_answer(0, DEADMAN)                              # the firmware let go of everything and says so
    assert r.leo.held() == set()
    r.d.tick()                                               # the loop is back, over deadman_s later
    assert r.d.held() == set() and r.d.want == set() and r.d.hung == 1
    r.d.hold({"right"})                                      # the brain asks again: a new press
    r.run(1.8, tick=0.02)
    assert r.leo.held() == {CODES["right"]} and r.ser.ops("D") == [("D", CODES["right"], 0)]


def test_no_key_left_down_after_stop():
    r = Rig(board=True)
    r.d.hold({"right"})
    r.d.tap("space", 0.5)
    r.run(0.1, tick=0.02)
    assert r.leo.held() == {CODES["right"], CODES["space"]}
    r.d.stop()
    assert r.d.held() == set() and r.leo.held() == set() and r.leo.own_beat
    assert not r.d.keys._ev


def test_the_bots_release_leaves_a_key_the_user_holds_through_the_forwarder():
    r = Rig(board=True)
    r.leo.send_code(CODES["q"], False)                       # the user's own key, forwarded (forward.py)
    r.d.hold({"right"})
    r.run(0.1, tick=0.02)
    r.ser.out.clear()
    r.d.release_all()
    assert r.ser.frames() == [("U", CODES["right"], 0)]      # one by one, no release-everything
    assert r.leo.held() == {CODES["q"]} and r.d.held() == set()


# ---- what was sent: the tracker's keys, keys.jsonl ---------------------------------------------------------------
def test_tick_hands_out_our_keys_up_to_the_frame_with_the_links_delay(tmp_path):
    r = Rig(jitter=0, board=True, tmp=tmp_path / "keys.jsonl")
    r.d.t0 = -10.0                                           # the run's clock: t = perf_counter - t0
    r.d.tap("z", 0.1)
    r.run(0.05)
    (down,) = r.downs("z")
    assert r.d.tick(10 + down) == []                         # written, but "sent" is link_ms later
    keys = r.d.tick(10 + down + 0.006)
    assert keys == [{"t": round(10 + down + 0.0053, 4), "key": "z", "down": True, "inj": True}]
    r.run(0.3)
    assert [(k["key"], k["down"]) for k in r.d.tick()] == [("z", False)]
    r.d.stop()
    lines = [json.loads(x) for x in (tmp_path / "keys.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [(k["key"], k["down"], k["inj"]) for k in lines] == [("z", True, True), ("z", False, True)]
    assert all(k.get("late", 0) <= 1.0 for k in lines)       # (the fake thread wakes once a millisecond)


def test_a_late_write_is_marked_and_counted():
    r = Rig(jitter=0)
    r.d.tap("z", 0.1)
    r.run(0.2, step=0.004)                                   # the fake thread wakes every 4 ms only
    keys = r.d.tick()
    assert len(keys) == 2 and any(k.get("late", 0) >= 0.5 for k in keys)
    assert "2 key events" in r.d.late_line()


def test_without_a_board_sent_is_the_write_itself():
    r = Rig(jitter=0)
    r.d.tap("z", 0.1)
    r.run(0.3)
    assert [k["t"] for k in r.d.tick()] == [r.downs("z")[0], r.ups("z")[0]]


# ---- in the hunt loop (`--motor new`) ----------------------------------------------------------------------------
def test_a_hunt_on_the_motor_logs_its_keys_and_hands_them_to_the_perceiver(tmp_path, monkeypatch):
    import test_runner
    from neuro.config import Config
    from neuro.runtime import hunt_v2, runner
    got = []

    class Sight(test_runner.FakeSight):
        def observe(self, frame, t, cursor=None, keys=None):
            got.append((t, keys))
            return super().observe(frame, t, cursor)

    def config():
        cfg = Config()
        cfg.motor.use = "new"
        return cfg

    monkeypatch.setattr(runner, "_init_map", test_runner._clean_map)
    monkeypatch.setattr(hunt_v2, "Perceiver", Sight)
    monkeypatch.setattr(test_runner, "Config", config)
    code, kb, out = test_runner._run(tmp_path, monkeypatch, seconds=3.0)
    log = (out / "log.txt").read_text(encoding="utf-8")
    assert code == 0 and "motor: " in log and "written after their due time" in log
    assert kb.events[-1] == ("release_all", None) and not kb.held
    lines = [json.loads(x) for x in (out / "keys.jsonl").read_text(encoding="utf-8").splitlines()]
    assert lines and all(k["inj"] for k in lines)                     # the bot walked (no mobs: its idle walk)
    handed = [k for t, keys in got for k in keys]
    assert all(keys is not None and all(k["t"] <= t for k in keys) for t, keys in got)
    assert handed == lines[:len(handed)] and len(lines) - len(handed) <= 4   # the rest came after the last frame
    downs = [k["key"] for k in lines if k["down"]]
    assert sorted(downs) == sorted(k["key"] for k in lines if not k["down"])  # every key that went down came up
