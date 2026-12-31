"""Card mode's picture (PLAN-dashboard step 6a, gate G6a.1; D6): the `frame` block's card form and its event
(neuro/dash/channel.py), the owners' copy as the card reader's first tap (neuro/card/share.py), in `record --card` and
`serve --card --observe`. Every test has its own block names, so a running owner is never touched. The 60 s run in
another process: tools/dash/card/gate_6a.py channel."""
import itertools
import os
import threading
import time

import numpy as np
import pytest

from neuro.card import record, share, source
from neuro.dash import channel as C

N = itertools.count()


@pytest.fixture
def ends():
    made = []
    prefix = f"neuro.dash.test6a.{os.getpid()}.{next(N)}"
    yield prefix, made
    for x in reversed(made):
        x.close()


def _keep(ends, x):
    ends[1].append(x)
    return x


def _wanted(ends):
    """A dashboard that asks for frames (it beats every 0.1 s until the test ends)."""
    d = _keep(ends, C.Commands(ends[0]))
    d.beat(True)
    return d


class Beating:
    def __init__(self, d):
        self.stop = threading.Event()
        self.th = threading.Thread(target=lambda: [d.beat(True) for _ in iter(lambda: self.stop.wait(0.1), True)],
                                   daemon=True)
        self.th.start()

    def close(self):
        self.stop.set()
        self.th.join(1)


def _beating(ends):
    d = _wanted(ends)
    _keep(ends, Beating(d))
    return d


def _holding(*readers):
    """A dashboard's readers opened as soon as the owner makes the blocks (they outlive the owner then)."""
    def run():
        end = time.perf_counter() + 10
        while time.perf_counter() < end and not all(x.open() if hasattr(x, "open") else x.attach() for x in readers):
            time.sleep(0.005)
    th = threading.Thread(target=run, daemon=True)
    th.start()
    return th


def _card_frame(seed: int) -> np.ndarray:
    return np.random.default_rng(seed).integers(0, 256, (source.H, source.W, 2), np.uint8)


def test_the_card_form_arrives_as_written_with_its_number_arrival_and_place(ends):
    p = _keep(ends, C.Publisher(ends[0]))
    fr = _keep(ends, C.Frames(ends[0], retry_s=0))
    _wanted(ends)
    p._look = 0.0
    p.watch()
    f = _card_frame(1)
    cut = f[100:100 + 768, 350:350 + 1368]
    assert p.card(cut, 17, 123.456789, 351, 100, seen=True)
    got = fr.read()
    assert got is not None
    assert (got["form"], got["n"], got["x"], got["y"], got["corner"]) == ("card", 17, 351, 100, False)
    assert got["t"] == pytest.approx(123.456789, abs=1e-6)
    assert np.array_equal(got["cut"], cut)
    assert fr.read() is None                                # once


def test_the_corner_cut_is_said_and_a_cut_one_column_short_is_taken(ends):
    p = _keep(ends, C.Publisher(ends[0]))
    fr = _keep(ends, C.Frames(ends[0], retry_s=0))
    _wanted(ends)
    p._look = 0.0
    p.watch()
    f = _card_frame(2)
    cut = f[0:768, 554:1920]                                # the frame's top-right: 1366 columns only
    assert p.card(cut, 3, 1.0, 554, 0, seen=False, corner=True)
    got = fr.read()
    assert got["corner"] and (got["x"], got["y"]) == (554, 0)
    assert np.array_equal(got["cut"][:, :1366], cut)


def test_a_bgr_writer_still_shows_through_the_same_block(ends):
    p = _keep(ends, C.Publisher(ends[0]))
    r = _keep(ends, C.Reader(ends[0], retry_s=0))
    fr = _keep(ends, C.Frames(ends[0], retry_s=0))
    _wanted(ends)
    p._look = 0.0
    p.watch()
    assert r.attach()
    img = np.random.default_rng(3).integers(0, 255, C.FRAME_SHAPE, np.uint8)
    assert p.frame(img, 5)
    got = r.frame()
    assert got is not None and got[0] == 5 and np.array_equal(got[2], img)
    assert fr.read()["form"] == "bgr"
    p.card(_card_frame(4)[:768, :1368], 6, 2.0, 0, 0, seen=True)
    assert r.frame() is None                                # the card form is not BGR: no copy for Qt
    assert fr.read()["form"] == "card"


def test_the_event_wakes_the_reader(ends):
    p = _keep(ends, C.Publisher(ends[0]))
    fr = _keep(ends, C.Frames(ends[0], retry_s=0))
    _wanted(ends)
    p._look = 0.0
    p.watch()
    assert fr.open()
    assert not fr.wait(30)                                  # nothing written: the wait times out
    p.card(_card_frame(5)[:768, :1368], 1, 1.0, 0, 0, seen=True)
    t = time.perf_counter()
    assert fr.wait(500) and time.perf_counter() - t < 0.1


def test_nothing_is_copied_while_no_dashboard_asks(ends):
    p = _keep(ends, C.Publisher(ends[0]))
    p._look = 0.0
    p.watch()
    assert not p.card(_card_frame(6)[:768, :1368], 1, 1.0, 0, 0, seen=True)
    d = _keep(ends, C.Commands(ends[0]))
    d.beat(False)                                           # there, but no picture asked
    p._look = 0.0
    p.watch()
    assert p.watched and not p.want_frame
    assert not p.card(_card_frame(6)[:768, :1368], 1, 1.0, 0, 0, seen=True)


def test_the_copies_stop_within_1_5_s_of_the_dashboards_last_beat(ends):
    link = _keep(ends, share.Share("record", say=lambda m: None, prefix=ends[0]))
    d = _wanted(ends)
    link.link.pub._look = 0.0
    f = _card_frame(7)
    n, copied, last_beat = 0, [], time.perf_counter()
    while time.perf_counter() - last_beat < 2.0:
        n += 1
        link.tap(n, time.perf_counter(), f.reshape(-1))
        copied.append((time.perf_counter(), link.copies))
        time.sleep(1 / 60)
    stopped = [t for t, c in copied if c == copied[-1][1]][0]
    assert copied[-1][1] > 30                               # it copied while the beat was fresh
    assert stopped - last_beat <= 1.5
    del d


def test_the_owners_tap_cuts_the_window_from_the_even_column_or_the_corner(ends):
    sh = _keep(ends, share.Share("serve", say=lambda m: None, prefix=ends[0]))
    fr = _keep(ends, C.Frames(ends[0], retry_s=0))
    _wanted(ends)
    sh.link.pub._look = 0.0
    f = _card_frame(8)

    class Finder:
        where = held = None
    sh.finder = Finder()
    sh.tap(1, 9.9, f.reshape(-1))                           # before the first find: the corner
    got = fr.read()
    assert (got["x"], got["y"], got["corner"], got["seen"]) == (554, 0, True, False)
    assert np.array_equal(got["cut"][:, :1366], f[0:768, 554:1920])
    Finder.where = Finder.held = (263, 142)
    sh.tap(2, 10.0, f.reshape(-1))
    got = fr.read()
    assert (got["x"], got["y"], got["corner"], got["seen"], got["n"]) == (263, 142, False, True, 2)
    assert np.array_equal(got["cut"], f[142:142 + 768, 262:262 + 1368])
    Finder.where = None
    sh.tap(3, 10.1, f.reshape(-1))
    got = fr.read()
    assert (got["x"], got["y"], got["corner"], got["seen"]) == (263, 142, False, False)       # lost: its place held
    assert np.array_equal(got["cut"], f[142:142 + 768, 262:262 + 1368])


def test_the_owner_says_its_program_and_phase_and_goes_at_its_end(ends):
    r = _keep(ends, C.Reader(ends[0], retry_s=0))
    sh = share.Share("serve", say=lambda m: None, prefix=ends[0])
    assert r.attach()
    b = r.bot()
    assert (b["program"], b["phase"], b["keys_up"]) == ("serve", "observing", True)
    assert r.about().get("card") is True
    sh.tap(1, 1.0, _card_frame(9).reshape(-1))
    assert r.bot()["alive"]                                 # the tap beats
    sh.close()
    assert r.bot()["phase"] == "gone"


def test_a_second_owner_runs_without_the_channel_and_says_so(ends):
    said = []
    a = _keep(ends, share.Share("record", say=said.append, prefix=ends[0]))
    b = _keep(ends, share.Share("serve", say=said.append, prefix=ends[0]))
    assert a.on and not b.on
    assert any("runs without it" in s for s in said)
    b.tap(1, 1.0, _card_frame(10).reshape(-1))              # off: nothing happens


def test_record_card_taps_the_dashboard_first_and_frees_the_channel(ends, tmp_path):
    from test_card_record import _desktop, paced
    fr = _keep(ends, C.Frames(ends[0], retry_s=0))
    r = _keep(ends, C.Reader(ends[0], retry_s=0))
    _beating(ends)
    pics = [_desktop((263, 142), i % 3) for i in range(40)]
    order = []
    real = source.Reader.__init__

    def spy(self, frames, taps=()):
        real(self, frames, taps)
        order.append([getattr(t, "__name__", "") for t in self.taps])
    source.Reader.__init__ = spy
    _holding(fr, r)
    try:
        rc = record.record_card(tmp_path / "card", frames=paced(pics), view=False, gop=10, chunk=20,
                                rendezvous=tmp_path / "rv.json", dash_prefix=ends[0])
    finally:
        source.Reader.__init__ = real
    assert rc == 0
    assert order and order[0][0] == "tap"                   # the dashboard's copy before the video's
    got = fr.read()
    assert got is not None and got["form"] == "card" and got["n"] == 40
    assert r.attach() and r.bot()["phase"] == "gone" and r.bot()["program"] == "record"


def test_serve_card_publishes_the_picture_while_it_waits_for_the_window(ends, tmp_path):
    from neuro.card import live
    from neuro.config import Config
    from test_card_record import paced
    fr = _keep(ends, C.Frames(ends[0], retry_s=0))
    _beating(ends)
    pics = [_card_frame(i % 3) for i in range(30)]          # no game window in them: the corner's cut
    _holding(fr)
    rc = live.serve_card(tmp_path / "out", Config(), frames=paced(pics), view=False, maps=object(),
                         say=lambda m: None, rendezvous=tmp_path / "rv.json", dash_prefix=ends[0])
    assert rc == 0
    got = fr.read()
    assert got is not None and got["corner"] and got["n"] == 30


# ---------------------------------------------------------------------------------------------- the hole's faces
def test_the_hole_shows_the_reason_a_bgr_block_or_says_the_corner(ends):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from test_dash_board import dashboard
    from PySide6.QtWidgets import QApplication
    from neuro.dash import board as B
    B.app()
    d = dashboard(QApplication.instance(), mode="card")
    try:
        d.board.show()
        d.start_presenter()
        assert d.presenter is None and "offscreen" in d.pres_error      # the GPU picture only on a real window
        d.tick()
        assert d.board.shows == "face" and "no card program runs" in d.board.face.reason
        pub = _keep(ends, C.Publisher(d.a.prefix))
        img = np.zeros(C.FRAME_SHAPE, np.uint8)
        d.reader._look = 0.0                                           # (it looked before the bot came)
        pub.status(C.pack_status("serve", "observing", True))
        for _ in range(3):
            d.tick()
            pub.poll()
            pub.frame(img, 7)
        d.tick()
        assert d.board.shows == "bgr" and d.board.pic.isVisible() and not d.board.gpu.isVisible()

        class Pres:                                                    # what hole.Presenter tells the GUI
            form, got, error, note = "card", time.perf_counter(), "", ""
            last = {"n": 1, "t": 0.0, "x": 554, "y": 0, "corner": True, "seen": False}

            def close(self):
                pass
        d.presenter, d.bgr_t = Pres(), 0.0
        d.next_beat = None                                             # (the Status is shown on its beat: app.SLOW_S)
        d.tick()
        assert d.board.shows == "card" and d.board.gpu.isVisible() and not d.board.face.isVisible()
        assert "corner" in d.view.status()["hole"] and "not seen" in d.board.w["status"].model["hole"]
        Pres.last = {**Pres.last, "x": 263, "y": 142, "corner": False}  # lost after a find: its place held
        d.next_beat = None
        d.tick()
        assert "not seen" in d.view.status()["hole"] and "last place" in d.board.w["status"].model["hole"]
        Pres.last = {**Pres.last, "seen": True}
        d.next_beat = None
        d.tick()
        assert d.view.status()["hole"] == ""
        Pres.got -= 0.9                                                # no fresh picture
        d.tick()
        assert d.board.shows == "face" and "no frame from the card program" in d.board.face.reason
        assert d.view.status()["hole"] == ""
        pub.status(C.pack_status("serve", "gone", True))              # what Link.close says
        pub.close()
        ends[1].remove(pub)
        d.tick()
        assert "gone" in d.board.face.reason
        d.presenter = None
    finally:
        d.finish()
        d.board.close()
