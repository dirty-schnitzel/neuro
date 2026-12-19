"""The keys played through `neuro forward` in a card recording's keys.jsonl (neuro/card/keys.py; PLAN-card-perception
step 1: "100 presses through neuro forward during a recording: each one's down and up in keys.jsonl once, none added",
and "forward without a recording behaves as today")."""
import json

from neuro.card.keys import KEEP_S, Announce, KeyTap
from neuro.forward import Forwarder, remote_loop
from neuro.keyboard import EXTENDED, SCAN
from test_forward import Clock
from test_leonardo import link

Q, LEFT = (SCAN["q"], False), (EXTENDED["left"], True)


def rig(tmp_path, alive=lambda pid: True):
    clock = Clock()
    leo, ser, _ = link(clock=clock)
    fwd = Forwarder(leo, clock=clock, remote=True)
    said = []
    fwd.tap = KeyTap(tmp_path / "rv.json", clock=clock, alive=alive, say=said.append)
    return fwd, ser, clock, said


def lines(out):
    return [json.loads(x) for x in (out / "keys.jsonl").read_text(encoding="utf-8").splitlines()]


def tap(fwd, clock, key, hold=0.05):
    fwd.event(*key, up=False)
    clock.t += hold
    fwd.event(*key, up=True)


def test_each_press_through_forward_is_one_down_and_one_up_on_the_recordings_clock(tmp_path):
    fwd, ser, clock, said = rig(tmp_path)
    out = tmp_path / "rec"
    out.mkdir()
    ann = Announce(out, t0=clock.t, path=tmp_path / "rv.json")
    fwd.tap.poll()
    assert ann.heard()
    for _ in range(100):
        clock.t += 0.1
        tap(fwd, clock, Q)
    clock.t += 0.2
    fwd.event(*LEFT, up=False)                                 # held, auto-repeating: one down
    for _ in range(5):
        clock.t += 0.033
        fwd.event(*LEFT, up=False)
    fwd.tap.poll()
    end = clock.t + 0.01
    ann._write({"keys": str(ann.keys), "t0": ann.t0, "pid": 1, "until": end})     # (Announce.end, without its wait)
    clock.t += 0.02
    fwd.event(*LEFT, up=True)                                  # after the end: not in the recording
    fwd.tap.poll()
    got = lines(out)
    qs = [r for r in got if r["key"] == "q"]
    assert len(qs) == 200 and [r["down"] for r in qs] == [True, False] * 100
    assert qs[0]["t"] == 0.1 and qs[1]["t"] == 0.15
    assert [r for r in got if r["key"] == "left"] == [{"t": 15.2, "key": "left", "down": True},
                                                      {"t": 15.375, "key": "left", "down": False, "end": True}]
    assert json.loads((out / "keys.json").read_text(encoding="utf-8"))["lines"] == 202
    assert ser.frames().count(("D", ord("q"), 0)) == 100      # the board typed what was logged
    assert any("closed" in s for s in said)


def test_without_a_recording_nothing_is_written_and_old_notes_go(tmp_path):
    fwd, ser, clock, _ = rig(tmp_path)
    for _ in range(3):
        tap(fwd, clock, Q)
        clock.t += 1.0
    clock.t += KEEP_S
    fwd.tap.poll()
    assert not fwd.tap.notes and not list(tmp_path.iterdir())
    assert ser.frames() == [("D", ord("q"), 0), ("U", ord("q"), 0)] * 3        # forward itself as before


def test_keys_pressed_before_the_first_poll_are_not_lost_and_those_before_t0_not_taken(tmp_path):
    fwd, _, clock, _ = rig(tmp_path)
    tap(fwd, clock, Q)                                         # before the recording
    clock.t += 0.5
    t0 = clock.t
    out = tmp_path / "rec"
    out.mkdir()
    ann = Announce(out, t0=t0, path=tmp_path / "rv.json")
    clock.t += 0.01
    tap(fwd, clock, LEFT)                                      # in the recording, before forward's next poll
    clock.t += 0.02
    fwd.tap.poll()
    assert [(r["key"], r["down"]) for r in lines(out)] == [("left", True), ("left", False)]
    assert lines(out)[0]["t"] == 0.01
    assert ann.heard()


def test_the_boards_own_key_ups_are_marked(tmp_path):
    fwd, _, clock, _ = rig(tmp_path)
    out = tmp_path / "rec"
    out.mkdir()
    Announce(out, t0=clock.t, path=tmp_path / "rv.json")
    fwd.event(*Q, up=False)
    fwd.reset()                                                # the board's dead-man let go of everything
    fwd.event(*LEFT, up=False)
    fwd.dropped(fwd.phys[LEFT], False)                         # the board refused the key-down
    fwd.tap.poll()
    assert [(r["key"], r["down"], [k for k in r if k not in ("t", "key", "down")]) for r in lines(out)] == [
        ("q", True, []), ("q", False, ["deadman"]), ("left", True, []), ("left", False, ["refused"])]


def test_a_recording_whose_process_died_gets_its_log_closed(tmp_path):
    alive = {"v": True}
    fwd, _, clock, said = rig(tmp_path, alive=lambda pid: alive["v"])
    out = tmp_path / "rec"
    out.mkdir()
    Announce(out, t0=clock.t, path=tmp_path / "rv.json")
    fwd.event(*Q, up=False)
    fwd.tap.poll()
    alive["v"] = False
    clock.t += 1.5
    fwd.tap.poll()
    assert lines(out)[-1] == {"t": 1.5, "key": "q", "down": False, "end": True}
    assert fwd.tap.rec is None and any("gone" in s for s in said)


def test_a_new_recording_closes_the_last_ones_log_and_takes_the_keys(tmp_path):
    fwd, _, clock, _ = rig(tmp_path)
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir(), b.mkdir()
    Announce(a, t0=clock.t, path=tmp_path / "rv.json")
    fwd.tap.poll()
    tap(fwd, clock, Q)
    clock.t += 1.0
    Announce(b, t0=clock.t, path=tmp_path / "rv.json")
    fwd.tap.stamp = None                                       # (the file's time may not move within one tick)
    tap(fwd, clock, LEFT)
    fwd.tap.poll()
    assert [r["key"] for r in lines(a)] == ["q", "q"] and [r["key"] for r in lines(b)] == ["left", "left"]


def test_forwards_loop_polls_the_tap_every_tick():
    calls = []

    class Link:
        ok = True

    remote_loop(type("F", (), {"enabled": True})(), Link(), lambda: False, polls=3, sleep=lambda s: None,
                tick=lambda: calls.append(1))
    assert calls == [1, 1, 1]


def test_a_file_left_by_a_killed_recording_is_not_taken_for_a_live_one(tmp_path):
    """record --card killed: its rendezvous file stays (Announce.end never ran). forward must not append to the old
    recording's keys.jsonl, not even for the second before its pid check (code review of 2026-12-19)."""
    fwd, _, clock, said = rig(tmp_path, alive=lambda pid: False)
    out = tmp_path / "rec"
    out.mkdir()
    Announce(out, t0=clock.t, path=tmp_path / "rv.json")
    fwd.tap.poll()
    tap(fwd, clock, Q)
    fwd.tap.poll()
    fwd.tap.close()
    assert not (out / "keys.jsonl").exists() and not (out / "keys.json").exists()
    assert fwd.tap.rec is None and any("process is gone" in s for s in said)


def test_a_key_log_that_cannot_be_written_is_given_up_and_forward_goes_on(tmp_path):
    """The recording's drive gone (an OSError at each write): the tap says so and drops the log; poll and close
    raise nothing, so forward's loop and its closing of the board go on (code review of 2026-12-19)."""
    fwd, ser, clock, said = rig(tmp_path)
    out = tmp_path / "rec"
    out.mkdir()
    Announce(out, t0=clock.t, path=tmp_path / "rv.json")
    fwd.tap.poll()

    class Gone:
        def write(self, s):
            raise OSError(5, "the device is not ready")

        def close(self):
            raise OSError(5, "the device is not ready")

    fwd.tap._f = Gone()
    tap(fwd, clock, Q)
    fwd.tap.poll()                                             # raises nothing
    assert fwd.tap.rec is None and any("key log failed" in s for s in said)
    tap(fwd, clock, Q)
    fwd.tap.poll()
    fwd.tap.close()
    assert ser.frames().count(("D", ord("q"), 0)) == 2         # the board typed both