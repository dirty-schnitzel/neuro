"""The channel between the bot and the dashboard (neuro/dash/channel.py; PLAN-dashboard step 1, gate G1.1): the four
blocks by content, the rings, the commands, a restarted bot, who may write. Every test has its own block names, so a
running serve is never touched. The 60 s runs at 30 and 60 a second: tools/dash/gate_channel.py."""
import itertools
import json
import os

import subprocess
import sys
import time

import numpy as np
import pytest

from neuro.dash import channel as C

N = itertools.count()


@pytest.fixture
def ends():
    """(a maker of block names' prefix, a list to put what must be closed)."""
    made = []
    prefix = f"neuro.dash.test.{os.getpid()}.{next(N)}"
    yield prefix, made
    for x in reversed(made):
        x.close()


def _bot(ends):
    p = C.Publisher(ends[0])
    ends[1].append(p)
    return p


def _reader(ends, **kw):
    r = C.Reader(ends[0], retry_s=0, **kw)
    ends[1].append(r)
    return r


def _dash(ends):
    d = C.Commands(ends[0])
    ends[1].append(d)
    return d


def _seen(p):
    """The bot looks for the dashboard's block now (not at its next second)."""
    p._look = 0.0
    return p.poll()


def test_a_snapshot_and_a_frame_arrive_once_as_they_were_written(ends):
    r = _reader(ends)
    assert not r.attach()                                   # no bot yet
    p, d = _bot(ends), _dash(ends)
    assert r.attach() and r.state() is None and r.frame() is None
    img = np.random.default_rng(0).integers(0, 255, C.FRAME_SHAPE, np.uint8)
    assert not p.frame(img, 1)                              # nobody asked for frames
    d.beat(True)
    _seen(p)
    p.state(b'{"tick":1}', 1)
    assert p.frame(img, 1)
    tick, t, data = r.state()
    assert (tick, data) == (1, b'{"tick":1}') and 0 <= time.perf_counter_ns() - t < 1e9
    assert r.frame()[0] == 1 and (r.dst == img).all()
    assert r.state() is None and r.frame() is None          # each one once
    p.state(b"{}", 2)
    assert r.state()[::2] == (2, b"{}")                     # a shorter one: nothing of the last is left


def test_a_write_under_way_is_not_taken(ends):
    p, r = _bot(ends), _reader(ends)
    r.attach()
    p.state(b"one", 1)
    h = p.b["state"].h
    h[C.W_SEQ] += 1                                         # the writer stands in the middle of a write
    assert r.state() is None
    h[C.W_SEQ] += 1
    assert r.state()[2] == b"one"


def test_a_snapshot_over_the_cap_is_refused_whole(ends):
    p, r = _bot(ends), _reader(ends)
    r.attach()
    p.state(b"x" * C.STATE_MAX, 1)
    assert len(r.state()[2]) == C.STATE_MAX
    with pytest.raises(ValueError):
        p.state(b"x" * (C.STATE_MAX + 1), 2)
    assert r.state() is None


def test_the_log_ring_loses_nothing_up_to_its_length_and_counts_what_it_lost(ends):
    p, r = _bot(ends), _reader(ends)
    r.attach()
    for i in range(1000):
        p.log(f"line {i}")
    assert [x for _, x in r.lines()] == [f"line {i}" for i in range(1000)] and r.lost_lines == 0
    for i in range(1500):
        p.log(f"more {i}")
    got = [x for _, x in r.lines()]
    assert r.lost_lines == 1500 - C.LOG_N and got == [f"more {i}" for i in range(1500 - C.LOG_N, 1500)]
    assert r.lines() == []


def test_a_line_longer_than_a_slot_is_whole_and_letters_of_two_bytes_too(ends):
    p, r = _bot(ends), _reader(ends)
    r.attach()
    lines = ["a" * 5000, "", "é" * 400, "end"]
    for x in lines:
        p.log(x)
    assert [x for _, x in r.lines()] == lines


def test_commands_arrive_in_order_once_and_the_ack_comes_back(ends):
    p, r, d = _bot(ends), _reader(ends), _dash(ends)
    r.attach()
    a, b = d.send("stop"), d.send("hunt", "now")            # within one tick
    got = _seen(p)
    assert [(n, k, arg) for n, k, arg, _ in got] == [(a, "stop", ""), (b, "hunt", "now")]
    assert p.poll() == [] and r.bot()["ack"] < a
    p.ack(b, got[1][3])
    assert r.bot()["ack"] == b
    for i in range(C.CMD_N + 6):                            # more than the ring holds: the last ones
        d.send("mark", str(i))
    assert [x[2] for x in p.poll()] == [str(i) for i in range(6, C.CMD_N + 6)]


def test_an_old_click_is_skipped_at_the_bots_first_sight_and_a_fresh_one_is_not(ends, monkeypatch):
    d = _dash(ends)
    now = time.perf_counter_ns()
    monkeypatch.setattr(C.time, "perf_counter_ns", lambda: now - 3_000_000_000)
    d.send("hunt")
    monkeypatch.undo()
    n = d.send("stop")
    p = _bot(ends)
    assert [(x[0], x[1]) for x in _seen(p)] == [(n, "stop")]


def test_a_restarted_bot_takes_the_blocks_over_and_acts_on_no_command_twice(ends):
    r, d, p = _reader(ends), _dash(ends), _bot(ends)
    r.attach()
    p.log("the first bot")
    p.state(b"old", 7)
    n = d.send("quit")
    (_, _, _, t), = _seen(p)
    p.ack(n, t)
    r.lines()
    first = r.bot()
    p.close()
    assert r.state()[2] == b"old"                           # a dead bot's last words stay readable
    p2 = _bot(ends)
    assert not any(b.created for b in p2.b.values())
    assert _seen(p2) == []                                  # the quit was the first bot's
    assert r.state() is None                                # ... and its snapshot is not the new one's
    p2.log("the second bot")
    p2.state(b"new", 1)
    now = r.bot()
    assert r.restarts == 1 and now["start"] != first["start"] and now["alive"]
    assert [x for _, x in r.lines()] == ["the second bot"] and r.state()[::2] == (1, b"new") and r.lost_lines == 0


def test_the_numbers_of_a_new_dashboard_may_begin_again(ends):
    p, d = _bot(ends), _dash(ends)
    for _ in range(3):
        d.send("flag")
    p.ack(3, _seen(p)[-1][3])
    p.cmd.close()                                           # (the bot alone kept the block alive)
    p.cmd = None
    ends[1].remove(d)
    d.close()
    d2 = _dash(ends)
    assert d2.n == 0
    n = d2.send("stop")
    assert [x[0] for x in _seen(p)] == [n]


def test_frames_stop_when_the_dashboard_stops_beating(ends, monkeypatch):
    p, d = _bot(ends), _dash(ends)
    img = np.zeros(C.FRAME_SHAPE, np.uint8)
    d.beat(True)
    _seen(p)
    assert p.watched and p.frame(img, 1)
    real = time.perf_counter_ns
    monkeypatch.setattr(C.time, "perf_counter_ns", lambda: real() + C.FRESH_NS)
    p.poll()
    assert not p.watched and not p.frame(img, 2)


def test_one_writer_a_block(ends):
    p = _bot(ends)
    with pytest.raises(C.Taken):
        C.Publisher(ends[0])
    _dash(ends)
    with pytest.raises(C.Taken):
        C.Commands(ends[0])
    ends[1].remove(p)
    p.close()
    _bot(ends)                                              # free again


def test_a_killed_bots_right_to_write_is_free_again(ends):
    prefix, _ = ends
    code = (f"from neuro.dash import channel as C; import time; p = C.Publisher({prefix!r}); "
            "p.log('here'); print('up', flush=True); time.sleep(60)")
    child = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, text=True)
    assert child.stdout.readline().strip() == "up"
    r = _reader(ends)
    assert r.attach()
    with pytest.raises(C.Taken):
        C.Publisher(prefix)
    r_pid = r.bot()["pid"]
    subprocess.run(["taskkill", "/F", "/T", "/PID", str(child.pid)], capture_output=True)     # (the venv's python
    child.wait()                                                                            # is a launcher: its tree)
    t_end = time.perf_counter() + 5
    while True:
        try:
            p = _bot(ends)
            break
        except C.Taken:
            assert time.perf_counter() < t_end
            time.sleep(0.05)
    assert r.bot()["pid"] == os.getpid() != r_pid and [x for _, x in r.lines()] == ["here"]


def test_the_status_word_and_about(ends):
    for phase, program, up, rec, mode in (("hunting", "serve", False, True, "platform"),
                                          ("gone", "record", True, False, "auto")):
        assert C.unpack_status(C.pack_status(program, phase, up, rec, mode)) == {
            "program": program, "phase": phase, "keys_up": up, "rec": rec, "mode": mode}
    p, r = _bot(ends), _reader(ends)
    r.attach()
    p.status(C.pack_status("serve", "idle", True))
    p.about({"file": "C:/x/Jenkins.toml"})
    assert r.bot()["phase"] == "idle" and r.bot()["keys_up"] and r.about() == {"file": "C:/x/Jenkins.toml"}
    with pytest.raises(ValueError):
        p.about({"x": "y" * C.ABOUT_MAX})


def test_the_bots_code_imports_no_qt():
    code = ("import sys, neuro.runtime.runner, neuro.runtime.record, neuro.runtime.hunt_utility, neuro.dash.link; "
            "print([m for m in sys.modules if m.startswith(('PySide', 'PyQt', 'shiboken'))])")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert out.stdout.strip() == "[]", out.stderr


# step 10 (PLAN-dashboard, G10.1): `control` appended; the old names keep their numbers
OLD_KINDS = ("hunt", "stop", "rec_start", "rec_stop", "mark", "mode", "flag", "abort", "quit")
OLD_PHASES = ("none", "starting up", "idle", "hunt starting", "hunting", "paused", "hunt ending", "marking a platform",
              "lie detector", "siren", "recording", "recording ending", "gone", "observing",
              "waiting for the game window", "asking the map")


def test_control_is_appended_and_the_old_names_keep_their_numbers(ends):
    assert C.KINDS == OLD_KINDS + ("control", "pc_view") and C.PHASES == OLD_PHASES + ("control",)
    for n, phase in enumerate(OLD_PHASES):                  # a header written by step 6b's code reads the same
        old = n | C.PROGRAMS.index("serve") << 8 | 1 << 16
        assert C.unpack_status(old) == {"program": "serve", "phase": phase, "keys_up": True, "rec": False,
                                        "mode": "auto"}
        assert C.pack_status("serve", phase, True) == old
    p, r, d = _bot(ends), _reader(ends), _dash(ends)
    r.attach()
    sent = [(d.send(k), k) for k in OLD_KINDS] + [(d.send("control"), "control"), (d.send("control", "on"), "control")]
    got = _seen(p)
    assert [(n, k) for n, k, _, _ in got] == sent and [a for _, _, a, _ in got[-2:]] == ["", "on"]
    off = C.HDR + (sent[7][0] - 1) % C.CMD_N * C.CMD_S      # the kind's number in the block is step 6b's
    assert int.from_bytes(bytes(d.blk.buf[off + 8:off + 12]), "little") == 7
