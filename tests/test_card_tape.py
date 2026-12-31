"""Recording in the card program (neuro/card/record.py CardTape; PLAN-card-hunt step 2d, C10, G2d's tests): Record and
Rec stop in every state - observing, in a hunt, in Control, the window lost and found - with the frames numbered without a
gap, the keys of the board with their owner, `bot` on a recording a hunt ran in, complete files at Exit; a Lie Detector's
clip of its own, or a note in the running recording, ended once its window is gone; F5 / F6 by the hook. The tape alone
on frames handed to it, then the program on M4b's stand-ins (tests/test_card_hunt.py's `serve`)."""
import json
import sys
import threading
import time
import zlib
from pathlib import Path

import numpy as np
import pytest

from neuro.card import record, source

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "perc"))
import frames  # noqa: E402
from neuro.card.hands import KINDS, check_board
from neuro.leonardo import CODES
from test_card_hands import Q, press, program, rig
from test_card_hunt import Finder, dash, in_hunt, serve  # noqa: F401 - (dash: the fixture)

FRAME = source.W * source.H * 2


@pytest.fixture(autouse=True)
def room(monkeypatch):
    """The drive's room as the bank's would have it (the test folder's drive may hold less than a recording asks)."""
    from neuro.runtime import record as R
    monkeypatch.setattr(R, "free_gb", lambda p: 100.0)


def pic(k: int) -> bytes:
    """A card frame whose bytes differ from frame to frame (its CRC tells which it is)."""
    a = np.zeros(FRAME, np.uint8)
    a[k * 4097 % FRAME: k * 4097 % FRAME + 64] = (k % 250) + 1
    return a.tobytes()


class Clock:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


def lines(path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]


def complete(out, n_frames=None):
    """A recording's files read back: every frame's picture (the game window's K, PLAN-card-hunt step 4) = its CRC,
    frames.jsonl numbered 0.. without a gap or a drop, the video closed with as many frames."""
    fr = lines(out / "frames.jsonl")
    assert [r["n"] for r in fr] == list(range(len(fr))) and not [r for r in fr if r.get("drop")]
    video = json.loads((out / "video.json").read_text(encoding="utf-8"))
    crc = np.load(out / "crc.npy")
    assert video["closed"] and video["frames"] == len(fr) == len(crc) and not video["error"], video
    assert video["kind"] == "card" and video["picture"] == "K" and (video["w"], video["h"]) == (1366, 768)
    if n_frames is not None:
        assert len(fr) == n_frames
    v = frames.Video(out)
    for i in sorted({0, len(fr) // 2, len(fr) - 1}):
        k = v.frame(i)
        assert k is not None and zlib.crc32(k) == crc[i], i
    v.close()
    num = json.loads((out / "numbers.json").read_text(encoding="utf-8"))
    assert num["video"]["dropped"] == 0
    return fr, json.loads((out / "session.json").read_text(encoding="utf-8"))


def make(tmp_path, clock=time.perf_counter, finder=None, **kw):
    said = []
    tape = record.CardTape(tmp_path / "card", tmp_path / "lie", {"v": 2, "labels": []}, said.append, finder=finder,
                           clock=clock, **kw)
    return tape, said


# ============================================================================== the tape alone
def test_a_recording_spans_a_hunt_control_and_the_window_lost_and_found_without_a_gap(tmp_path):
    finder = Finder(None)
    finder.share = (1.0, 1.0)
    tape, said = make(tmp_path, finder=finder)
    t, n = time.perf_counter(), 500                      # (the program's reader counts on from its own start)
    for k in range(3):
        tape.tap(n + k, t, pic(k))                       # before Record: nothing
    tape.hunt_began(4, tmp_path / "hunt_4")              # a hunt runs already
    assert tape.start() and tape.on and not tape.clip
    for k in range(120):
        n += 1
        tape.tap(n, t + k / 60, pic(k))
        if k == 30:
            tape.control(True)
        if k == 50:
            tape.control(False)
        if k == 60:
            tape.moved(n, t + k / 60, None)              # the window lost ...
        if k == 70:
            tape.moved(n, t + k / 60, (300, 90))         # ... and found elsewhere
        if k == 80:
            tape.hunt_ended("stopped by F8")
        if k == 90:
            tape.hunt_began(5, tmp_path / "hunt_5")      # a second hunt, still running at Rec stop
    assert tape.stop("stopped by F6", wait=True) and not tape.on
    tape.tap(n + 1, t + 3, pic(0))                       # after Rec stop: nothing
    out = tape.done[0]
    fr, ses = complete(out, 120)
    w = lines(out / "window.jsonl")
    assert w[0] == {"n": 0, "t": 0.0, "x": 100, "y": 50}            # where it is at the start
    assert [x["n"] for x in w[1:]] == [61, 71] and w[1]["lost"] and (w[2]["x"], w[2]["y"]) == (300, 90)
    assert [(r["at"], bool(r.get("lost"))) for r in (fr[60], fr[61], fr[70], fr[71])] == \
        [([100, 50], False), ([100, 50], True), ([100, 50], True), ([300, 90], False)]    # from the next frame cut on
    assert [h["n"] for h in ses["hunts"]] == [4, 5] and ses["hunts"][0]["t"][0] == 0.0
    assert all(h["t"][1] is not None for h in ses["hunts"]) and ses["hunts"][0]["status"] == "stopped by F8"
    assert len(ses["controls"]) == 1 and ses["controls"][0][1] > ses["controls"][0][0]
    assert "bot" in ses["labels"]                        # a hunt ran in it (the user: "ok recommendation taken")
    assert out.parent == tmp_path / "card" and out.name.endswith("_card")


def test_the_window_lost_over_the_limit_ends_the_recording_complete_and_says_why(tmp_path):
    """C11's answer 2 (the user, 2026-12-22): a portal's short loss goes on, a loss over 5 s ends it as Rec stop would."""
    clock, finder = Clock(), Finder(None)
    tape, said = make(tmp_path, clock=clock, finder=finder, lost_s=5.0)
    assert tape.start()
    t0, n = clock.t, 0
    for k in range(400):                                 # 60 a second
        t = t0 + k / 60
        if k == 30:
            tape.moved(n, t, None)                       # a portal ...
        if k == 45:
            tape.moved(n, t, (100, 50))                  # ... 0.25 s
        if k == 60:
            tape.moved(n, t, None)                       # the Cash Shop
        n += 1
        tape.tap(n, t, pic(k))
        if not tape.on:
            break
    assert k == 60 + 5 * 60 + 1 and not tape.on          # the first frame over 5 s ends it
    for th in tape._closing:
        th.join()
    fr, ses = complete(tape.done[0], 361)
    assert "not seen for 5 s" in ses["ended"] and any("recording ended: the game window was not seen" in x for x in said)
    assert sum(1 for r in fr if r.get("lost")) == 15 + 301


def test_with_no_hunt_in_it_a_recording_has_no_bot_label_and_keeps_its_own(tmp_path):
    tape, said = make(tmp_path, finder=Finder(None))
    assert tape.start(labels=["ui-recording"])
    for k in range(10):
        tape.tap(k + 1, time.perf_counter(), pic(k))
    tape.close()                                         # the program ends: closed and complete before it returns
    fr, ses = complete(tape.done[0], 10)
    assert ses["labels"] == ["ui-recording"] and ses["hunts"] == []


def test_the_boards_keys_go_in_with_their_owner_and_an_all_up_or_the_end_lets_go(tmp_path):
    clock = Clock()
    tape, said = make(tmp_path, clock=clock, finder=Finder(None))
    tape.board({"t": 99.0, "op": "D", "a": CODES["left"], "by": "bot"})       # before Record: not this recording's
    tape.start()
    t0 = clock.t
    rows = [{"op": "D", "a": CODES["left"], "by": "bot"}, {"op": "D", "a": CODES["left"], "by": "bot"},     # (again: once)
            {"op": "U", "a": CODES["left"], "by": "bot"}, {"op": "D", "a": CODES["space"], "by": "bot"},
            {"switch": ["bot", "user"], "why": "control"}, {"op": "R", "a": 0, "by": "switch"},
            {"op": "D", "a": CODES["q"], "by": "user"}, {"op": "D", "a": CODES["right"], "by": "user"},
            {"board": "deadman"}, {"op": "D", "a": CODES["up"], "by": "user"}, {"say": "a line of the program"},
            {"op": "H", "a": 0, "by": "beat"}]
    for i, r in enumerate(rows):
        tape.board({"t": t0 + 0.1 * (i + 1), **r})
    tape.tap(1, t0, pic(0))
    clock.t = t0 + 5
    tape.stop("F6", wait=True)
    k = lines(tape.done[0] / "keys.jsonl")
    got = [(r["key"], r["down"], r["owner"], r.get("all_up") or ("end" if r.get("end") else "")) for r in k]
    assert got == [("left", True, "bot", ""), ("left", False, "bot", ""), ("space", True, "bot", ""),
                   ("space", False, "bot", "switch"),                                       # the switch's all-up
                   ("q", True, "user", ""), ("right", True, "user", ""),
                   ("q", False, "user", "the board's dead-man"), ("right", False, "user", "the board's dead-man"),
                   ("up", True, "user", ""), ("up", False, "user", "end")]                 # still down at the end
    assert k[0]["t"] == pytest.approx(0.1) and k[-1]["t"] == pytest.approx(5.0)
    ses = json.loads((tape.done[0] / "session.json").read_text(encoding="utf-8"))
    assert ses["owners"] == [[pytest.approx(0.5), "user", "control"]]
    assert "(program) a line of the program" in (tape.done[0] / "log.txt").read_text(encoding="utf-8")


def test_a_lie_detector_with_nothing_recording_gets_its_own_clip_until_its_window_is_gone(tmp_path):
    clock = Clock()
    tape, said = make(tmp_path, clock=clock, gone_s=2.0, max_s=60.0, finder=Finder(None))
    tape.lie_seen(False)
    assert tape._r is None
    tape.lie_seen(True)                                   # the first look that sees it
    assert tape.clip and not tape.on                      # (no Rec stop for it on the dashboard)
    assert not tape.start() and "a Lie Detector's clip is being recorded" in said[-1]      # one at a time
    assert not tape.stop("F6")                            # Rec stop leaves the clip
    for i in range(20):
        tape.tap(i + 1, clock.t, pic(i))
        clock.t += 0.25
        tape.lie_seen(i < 8)                             # seen 2 s, then gone
        if i == 14:
            assert tape.clip                              # gone 1.75 s: not yet
    assert not tape.clip and tape._r is None
    for th in tape._closing:
        th.join()
    out = tape.done[0]
    assert out.parent == tmp_path / "lie" and out.name.endswith("_card_lie")
    fr, ses = complete(out)
    assert "lie" in ses["labels"] and "gone" in ses["ended"]
    tape.lie_seen(True)                                   # a new one: a new clip
    assert tape.clip and len(tape.done) == 2
    clock.t += 61
    tape.tick()                                           # no look sees it gone (none at all): the clip ends at max_s
    assert not tape.clip
    tape.close()


def test_a_lie_detector_during_the_users_recording_goes_into_it(tmp_path):
    clock = Clock()
    tape, said = make(tmp_path, clock=clock, gone_s=1.0, finder=Finder(None))
    tape.start()
    for i in range(12):
        tape.tap(i + 1, clock.t, pic(i))
        clock.t += 0.25
        tape.lie_seen(2 <= i < 5)
    assert tape.on and len(tape.done) == 1               # no clip beside it
    tape.stop("F6", wait=True)
    ses = json.loads((tape.done[0] / "session.json").read_text(encoding="utf-8"))
    assert len(ses["lie"]) == 1 and ses["lie"][0][0] == pytest.approx(0.75) and ses["lie"][0][1] == pytest.approx(1.25)
    assert "lie" not in ses["labels"]


def test_record_with_no_room_on_the_drive_is_refused_and_said(tmp_path, monkeypatch):
    from neuro.runtime import record as R
    monkeypatch.setattr(R, "free_gb", lambda p: 3.0)
    tape, said = make(tmp_path)
    assert not tape.start() and "NOT recorded: only 3 GB free" in said[-1] and tape._r is None
    tape.lie_seen(True)
    assert not tape.clip


# ============================================================================== F5 / F6 by the hook
def test_f5_and_f6_are_swallowed_while_forwarded_noted_once_and_stand_for_record_and_rec_stop():
    hands, leo, ser, clock, _ = rig("user")
    ser.out.clear()
    for name in ("f5", "f6"):
        assert program(hands, name) is True and program(hands, name) is True       # down, auto-repeat
        assert program(hands, name, up=True) is True
        assert hands.keys.pressed(name) is True and hands.keys.pressed(name) is False
    assert ser.frames() == []                                                       # never typed on the second PC
    assert KINDS["f5"] == "rec_start" and KINDS["f6"] == "rec_stop"
    for owner in ("pc1", "bot"):                                                    # elsewhere: this PC's, still noted
        hands, leo, ser, clock, _ = rig(owner)
        assert program(hands, "f5") is False and hands.keys.pressed("f5") is True


# ============================================================================== in the program, on M4b's stand-ins
class Moving(Finder):
    """The stand-ins' window that tells the program when it is lost and found (source.Window's `on_change`)."""

    def __init__(self, reader, on_change=None, **kw):
        self.reader, self.on_change, self.where = reader, on_change, Finder.where

    def put(self, where):
        self.where = where
        self.on_change(self.reader.n, time.perf_counter(), where)


def test_record_in_observing_across_a_hunt_control_the_window_lost_and_found_until_rec_stop(tmp_path, monkeypatch):
    from neuro.motor import gestures as G
    made = []

    class Win(Moving):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            made.append(self)
    after = {}

    def watch(c, n):
        if n == 3:
            c.hands.keys.inject("f5")                                       # Record while observing
        if c.hunts and c.hunts[0].status is not None:
            after.setdefault("n", n)
            if n == after["n"] + 8:
                c.hands.keys.inject("f6")                                   # Rec stop after the hunt

    def act(c, k):
        if k == 10:
            c.hands.keys.inject("printscreen")                              # Control on: the user types
        if k == 12:
            press(c.hands, Q, False)
        if k == 14:
            press(c.hands, Q, True)
        if k == 20:
            c.hands.keys.inject("printscreen")                              # Control off
        if k == 30:
            c.hunts[-1].motor.play(G.Jump(None, False))                     # the bot's keys
        if k == 60:
            made[0].put(None)                                               # the window lost: the guard ends the hunt
            threading.Timer(0.5, lambda: made[0].put(Finder.where)).start()  # ... and found again
    rc, ctx, said, board, hands = serve(tmp_path, monkeypatch, in_hunt(act), watch=watch, window=Win, seconds=3.0,
                                        tweak=lambda cfg: setattr(cfg.utility, "window_wait_s", 0.2))
    h = ctx.hunts[0]
    assert h.status.startswith("stopped by the guard: the game window is not seen"), h.status
    assert check_board(board)["ok"]
    recs = sorted((tmp_path / "card").iterdir())
    assert len(recs) == 1 and not (tmp_path / "lie").exists()
    fr, ses = complete(recs[0])
    assert len(fr) > 300
    keys = lines(recs[0] / "keys.jsonl")
    owners = {(r["key"], r["owner"]) for r in keys if r["down"]}
    jump = h.motor.roles.get("jump")
    assert ("q", "user") in owners and (jump, "bot") in owners, owners
    w = lines(recs[0] / "window.jsonl")
    lost = [x for x in w if x.get("lost")]
    assert len(lost) == 1 and w[-1]["x"] == 100 and lost[0]["n"] < w[-1]["n"] < len(fr)
    assert "bot" in ses["labels"] and len(ses["hunts"]) == 1 and len(ses["controls"]) == 1
    assert ses["hunts"][0]["t"][1] < fr[-1]["t"]                            # Rec stop came after the hunt's end
    owners_seq = [o[1] for o in ses["owners"]]
    assert owners_seq[:4] == ["bot", "user", "bot", "pc1"], ses["owners"]  # hunt, Control on, off, the guard's end
    assert any("recording ended: stopped by F6" in x for x in said)


def test_exit_while_recording_in_a_hunt_leaves_complete_files_within_the_dashboards_wait(tmp_path, monkeypatch, dash):
    C = dash["C"]
    dash["cmd"] = C.Commands(dash["prefix"])
    sent = {}

    def watch(c, n):
        if n == 3:
            dash["cmd"].send("rec_start")                                   # the dashboard's Record

    def act(c, k):
        if k == 20:
            sent["t"] = time.perf_counter()
            dash["cmd"].send("quit")                                        # the dashboard's Exit, in the hunt
    rc, ctx, said, board, hands = serve(tmp_path, monkeypatch, in_hunt(act), watch=watch, dash=dash["prefix"])
    took = time.perf_counter() - sent["t"]
    assert took < 2.0, took                                                 # dash/app.py kills it at 2 s
    recs = sorted((tmp_path / "card").iterdir())
    assert len(recs) == 1
    fr, ses = complete(recs[0])
    assert "ui-recording" in ses["labels"] and "bot" in ses["labels"] and ses["ended"] == "the program ends"
    assert check_board(board)["ok"] and hands.owner == "user"


@pytest.mark.parametrize("where", ["observing", "hunt", "control", "recording"])
def test_a_lie_detector_is_recorded_in_every_state_and_its_clip_ends_once_it_is_gone(tmp_path, monkeypatch, where):
    def watch(c, n):
        if where == "recording" and n == 2:
            c.hands.keys.inject("f5")
        if where in ("observing", "recording") and not c.hunts:
            c.lie = 5 <= n < 10                                             # (F7 comes at look 15)

    def act(c, k):
        if where == "control" and k == 5:
            c.hands.keys.inject("printscreen")
        if where in ("hunt", "control"):
            c.lie = 15 <= k < 20
        elif k == 10:
            c.hands.keys.inject("f8")                                       # (the hunt after it: short)
    tweak = lambda cfg: setattr(cfg.perception, "lie_gone_s", 0.3)          # noqa: E731
    rc, ctx, said, board, hands = serve(tmp_path, monkeypatch, in_hunt(act), watch=watch, tweak=tweak,
                                        owner="pc1", seconds=3.0)
    assert check_board(board)["ok"]
    if where == "recording":
        assert not (tmp_path / "lie").exists()
        rec = sorted((tmp_path / "card").iterdir())
        assert len(rec) == 1
        fr, ses = complete(rec[0])
        assert len(ses["lie"]) == 1 and ses["lie"][0][1] - ses["lie"][0][0] == pytest.approx(5 / 30, abs=0.1)
        return
    clips = sorted((tmp_path / "lie").iterdir())
    assert len(clips) == 1 and not (tmp_path / "card").exists()
    fr, ses = complete(clips[0])
    assert "lie" in ses["labels"] and "window is gone" in ses["ended"], ses["ended"]
    assert 0.3 < fr[-1]["t"] < 1.6, fr[-1]["t"]                             # seen ~0.17 s, then 0.3 s gone
    if where in ("hunt", "control"):
        h = ctx.hunts[0]
        assert h.status == "STOPPED: lie detector" and hands.owner == "user"
        assert "bot" in ses["labels"] and len(ses["hunts"]) == 1
