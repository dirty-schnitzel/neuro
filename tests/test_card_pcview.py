"""PC View (PLAN-card-hunt step 2c, C9): the bot program's window of the second PC's whole screen, opened and closed by the
dashboard's `pc_view` command - while observing, while the game window is waited for, in a hunt. Closing it ends the window
alone: never the program, a run or a hunt. The programs are the real ones on their stand-ins (test_card_live.py,
test_card_hunt.py); the window a stand-in, but for the last tests (view.py's own, off every screen)."""
import json
import threading
import time

import numpy as np
import pytest

from neuro.card import live
from neuro.card.hands import check_board
from neuro.dash import channel as C
from test_card_hunt import dash, hunt_ticks, in_hunt, serve  # noqa: F401 - dash: a fixture
from test_card_live import FakePerceiver
from test_dash_card_programs import AT, Dash, FakeMaps, _card_frame, _desk, _many, _serve, ends  # noqa: F401


class FakeViewer:
    made: list = []

    def __init__(self, reader, title, x=None, y=None, borderless=False):
        self.title, self.closed, self.stop, self.error, self.t = title, False, False, "", None
        FakeViewer.made.append(self)

    def start(self):
        self.t = time.perf_counter()
        threading.Thread(target=self._run, daemon=True).start()
        return self

    def _run(self):
        while not (self.stop or self.closed):
            time.sleep(0.01)
        self.closed = True

    def close(self):
        self.stop = True

    def line(self):
        return "the window: a stand-in"


@pytest.fixture
def windows(monkeypatch):
    FakeViewer.made = []
    monkeypatch.setattr(live, "Viewer", FakeViewer)
    return FakeViewer.made


def _about(d):
    return (d.r.about() or {}).get("pc_view")


def _until(what, s=5.0):
    end = time.perf_counter() + s
    while not what():
        assert time.perf_counter() < end
        time.sleep(0.005)


def _program(ends, tmp_path, pics):
    out = {}
    per = FakePerceiver()
    th = threading.Thread(target=lambda: out.update(zip(("rc", "runs", "said"),
                                                        _serve(ends, tmp_path, pics, FakeMaps(per)))), daemon=True)
    th.start()
    return th, out, per


@pytest.mark.parametrize("phase, pics", [("observing", _desk), ("waiting for the game window", _card_frame)])
def test_pc_view_opens_and_closes_and_the_program_goes_on(ends, tmp_path, windows, phase, pics):  # noqa: F811
    d = Dash(ends)
    th, out, per = _program(ends, tmp_path, _many(pics, 60 * 30))
    d.when(phase)
    assert _about(d) is False and windows == []                          # no window of its own
    d.send("pc_view")
    _until(lambda: _about(d) is True)
    assert len(windows) == 1
    d.send("pc_view")                                                    # a second press
    _until(lambda: _about(d) is False)
    _until(lambda: windows[0].closed)
    d.send("pc_view")
    _until(lambda: _about(d) is True)
    windows[1].closed = True                                             # its own X
    _until(lambda: _about(d) is False)
    n = len(per.got)
    time.sleep(0.4)
    assert th.is_alive() and d.phase() == phase                          # the program and its run go on
    assert phase != "observing" or len(per.got) > n + 5
    d.send("pc_view")
    _until(lambda: len(windows) == 3 and _about(d) is True)
    d.send("quit")
    th.join(10)
    assert out["rc"] == 0 and windows[2].stop                            # the program's end closes it
    assert len(out["runs"]) == (1 if phase == "observing" else 0)


def test_a_window_that_cannot_open_is_said_and_the_program_goes_on(ends, tmp_path, windows, monkeypatch):  # noqa: F811
    def fails(self):
        self.closed, self.error = True, "OSError: D3D11CreateDevice 0x887a0004"
        return self
    monkeypatch.setattr(FakeViewer, "start", fails)
    d = Dash(ends)
    th, out, per = _program(ends, tmp_path, _many(_desk, 60 * 20))
    d.when("observing")
    d.send("pc_view")
    time.sleep(0.4)
    assert _about(d) is False and th.is_alive()
    d.send("quit")
    th.join(10)
    assert out["rc"] == 0 and any("PC View" in x and "0x887a0004" in x for x in out["said"])


def test_a_program_with_its_own_window_has_no_pc_view(ends, tmp_path, windows):  # noqa: F811
    d = Dash(ends)
    from neuro.config import Config
    from test_card_record import paced
    said, out = [], {}
    th = threading.Thread(target=lambda: out.update(rc=live.serve_card(
        tmp_path / "out", Config(), frames=paced(_many(_desk, 60 * 20)), view=True, maps=FakeMaps(FakePerceiver()),
        say=said.append, rendezvous=tmp_path / "rv.json", dash_prefix=ends[0])), daemon=True)
    th.start()
    d.when("observing")
    assert _about(d) is None and len(windows) == 1
    d.send("pc_view")
    time.sleep(0.3)
    assert len(windows) == 1 and th.is_alive()
    windows[0].closed = True                                             # the window it is played by: as today
    th.join(10)
    assert not th.is_alive() and out["rc"] == 0


def test_in_a_hunt_pc_view_three_times_and_the_hunt_goes_on(tmp_path, monkeypatch, dash, windows):  # noqa: F811
    seen = []

    def act(c, k):
        if "cmd" not in dash:
            dash["cmd"] = C.Commands(dash["prefix"])
            dash["open"] = [dash["cmd"]]
        dash["cmd"].beat(False)
        if k in (45, 65, 85, 105, 125):                                  # open, close, open, close, open
            dash["cmd"].send("pc_view")
        if k == 145:
            windows[2].closed = True                                     # the X
        seen.append(sum(not w.stop and not w.closed for w in windows))
        if k == 170:
            c.hands.keys.inject("f8")
    rc, ctx, said, board, hands = serve(tmp_path, monkeypatch, in_hunt(act), dash=dash["prefix"], seconds=1.0)
    h = ctx.hunts[0]
    assert rc == 0 and h.status == "stopped by F8" and len(windows) == 3
    assert seen[60] == 1 and seen[80] == 0 and seen[100] == 1 and seen[120] == 0 and seen[140] == 1 and seen[165] == 0
    assert check_board(board)["ok"]
    assert [r["switch"] for r in board if "switch" in r][:1] == [["user", "bot"]]
    assert len([r for r in board if "switch" in r]) == 2                 # the hunt's own two: PC View moves no keyboard


def test_exit_in_a_hunt_ends_the_program_within_2_s(tmp_path, monkeypatch, dash):  # noqa: F811
    """`quit` in a hunt: every key up, the hunt's files written, no 3 s of looks after it - the dashboard kills after 2 s."""
    at = {}

    def act(c, k):
        if "cmd" not in dash:
            dash["cmd"] = C.Commands(dash["prefix"])
            dash["open"] = [dash["cmd"]]
        dash["cmd"].beat(False)
        if k == 60:
            at["quit"] = time.perf_counter()
            dash["cmd"].send("quit")
    rc, ctx, said, board, hands = serve(tmp_path, monkeypatch, in_hunt(act), dash=dash["prefix"], seconds=60)
    took = time.perf_counter() - at["quit"]
    run, ticks = hunt_ticks(tmp_path)
    assert rc == 0 and took < 1.5, took
    assert not [r for r in ticks if r["mode"] == "AFTER"]
    assert json.loads((run / "numbers.json").read_text(encoding="utf-8"))["owner_at_end"] == "user"


def test_a_lost_board_is_said_in_about(tmp_path, monkeypatch, dash):  # noqa: F811
    abouts, ab = [], C.Publisher.about
    monkeypatch.setattr(C.Publisher, "about", lambda self, d: (abouts.append(dict(d)), ab(self, d))[1])

    def act(c, k):
        if k == 20:
            c.leo._ok = False
    serve(tmp_path, monkeypatch, in_hunt(act), dash=dash["prefix"], seconds=1.0)
    assert abouts[-1].get("board") == "lost" and abouts[-1]["keys"] == "pc1"
    assert abouts[0].get("board") is None


# ------------------------------------------------------------------------------------ the real window (off every screen)
def test_a_second_window_after_the_first_was_closed_has_its_own_close():
    """Windows keeps a class's first window procedure: a second window of the same class ran the first one's."""
    import gc
    from neuro.card import view as v
    for _ in range(3):
        win = v.Window("neuro test", -9000, -9000, True)
        assert not win.closed
        v.u32.PostMessageW(v.w.HWND(win.hwnd), 0x10, 0, 0)               # its X
        end = time.perf_counter() + 2
        while not win.closed and time.perf_counter() < end:
            win.wait(v.k32.CreateEventW(None, False, False, None), 10)
        assert win.closed
        hwnd = win.hwnd
        win.destroy()
        assert not v.u32.IsWindow(v.w.HWND(hwnd))
        del win
        gc.collect()


def test_the_viewer_shows_the_whole_frame_and_lets_go_of_all_it_took():
    from types import SimpleNamespace
    from neuro.card import source
    from neuro.card import view as v
    f = np.zeros(source.W * source.H * 2, np.uint8)
    n = [0]

    def take():
        n[0] += 1
        return n[0], time.perf_counter(), f
    ev = source.k32.CreateEventW(None, True, True, None)                 # (always set: frames as fast as it shows them)
    for _ in range(3):
        w = live.Viewer(SimpleNamespace(event=ev, take=take), "neuro test", -9000, -9000, True).start()
        _until(lambda: len(w.shown) > 5 or w.closed)
        assert not w.error, w.error
        hwnd = w.hwnd
        w.close()
        assert w.closed and not w.thread.is_alive() and not v.u32.IsWindow(v.w.HWND(hwnd))
