"""The bot's boxes on the hole's picture (neuro/dash/boxes.py, overlay.py, hole.py; PLAN-dashboard D5, step 5): which shapes
the layers show, the triangles, and the GPU's pass read back off its own back buffer - each shape's pixels where the record
says, in its layer's colour, and with nothing to draw the picture is view.Flip's own to the bit."""
import ctypes
import json
import time

import numpy as np
import pytest

from neuro.dash import boxes as X
from neuro.dash import channel as C
from neuro.dash.draw import DYING, KEPT, PLAY_H, PLAY_W, SEEN

ON = dict.fromkeys(X.OPEN, True)
DRAW = {"mobs": [[3, 300, 200, 360, 250, SEEN], [4, 500, 200, 560, 250, KEPT], [5, 700, 200, 760, 250, DYING],
                 [21, 900, 200, 960, 250, SEEN]],
        "us": [600, 500, 1], "target": 21, "throw": [665, 460, 484, 1030, 369, 575], "goto": [1500, 300, 58],
        "floor": [0, 500, 800, 500, 900, 600, 1366, 600]}


def theme():
    from neuro.dash.board import ASSETS
    t = json.loads((ASSETS / "theme.json").read_text(encoding="utf-8"))
    return {k: v[0] if isinstance(v, list) else v for k, v in t.items() if not k.startswith("_")}


def test_the_play_area_is_the_scenes():
    from neuro import scene
    assert (PLAY_W, PLAY_H) == (scene.W, scene.PLAY_H)


def test_every_shape_is_the_records_and_the_layers_leave_out_theirs():
    got = X.shapes(DRAW, ON)
    assert got == [("floor", *DRAW["floor"]), ("throw", *DRAW["throw"]), ("mob", 3, SEEN, 300, 200, 360, 250),
                   ("mob", 4, KEPT, 500, 200, 560, 250), ("mob", 5, DYING, 700, 200, 760, 250),
                   ("goto", PLAY_W - X.EDGE, 300, 1, 0), ("target", 21, 900, 200, 960, 250), ("us", 600, 500, 1)]
    kinds = {"mobs": "mob"}
    for name in ON:
        left = X.shapes(DRAW, {**ON, name: False})
        gone = {s[0] for s in got} - {s[0] for s in left}
        assert gone == {kinds.get(name, name)}
        if name == "target":                                            # then it is a mob like the others
            assert ("mob", 21, SEEN, 900, 200, 960, 250) in left
    only = X.shapes(DRAW, {**dict.fromkeys(ON, False), "target": True})
    assert only == [("target", 21, 900, 200, 960, 250)]
    assert X.shapes(None, ON) == X.shapes({}, ON) == [] and X.OPEN == dict.fromkeys(ON, False)      # (at the opening: off)


@pytest.mark.parametrize("x, y, want", [(700, 300, (700, 300, 0, 0)), (-50, 300, (18, 300, -1, 0)), (0, 0, (0, 0, 0, 0)),
                                        (1366, 699, (1348, 682, 1, 0)), (400, 900, (400, 682, 0, 1)),
                                        (2000, -80, (1348, 18, 1, -1))])
def test_a_place_off_the_picture_is_a_mark_at_the_edge_on_its_side(x, y, want):
    assert X.at_edge(x, y) == want


def test_the_triangles_stay_a_small_array_of_whole_triangles():
    v = X.triangles(X.shapes(DRAW, ON), X.rgb(theme()))
    assert v.dtype == np.float32 and v.shape[1] == 8 and len(v) % 3 == 0 and 300 < len(v) < 3000
    assert np.isfinite(v).all() and v[:, 4:].min() >= 0 and v[:, 4:].max() <= 1
    assert X.triangles([], X.rgb(theme())).shape == (0, 8)


# ------------------------------------------------------------------------------- the GPU's pass, read back
class Bench:
    """view.Flip on a window of its own that is never shown, with the pass over it; `shot(verts)` -> the back buffer's BGR
    after the picture and the pass, before its Present."""

    def __init__(self):
        from neuro.card import view as v
        from neuro.dash.board import app, digits
        from neuro.dash.overlay import Overlay
        app()
        self.v = v
        inst = v.k32.GetModuleHandleW(None)
        self.hwnd = v.u32.CreateWindowExW(0, "STATIC", "boxes test", 0x80000000, 0, 0, X.PLAY_W, 768, None, None, inst, None)
        self.flip = v.Flip(self.hwnd, False, True, size=(1366, 768), texels=684, par=0, fallback=True)
        self.over = Overlay(self.flip, digits())
        self.stage = v.P()
        v.call(self.flip.dev, 5, ctypes.byref(v.TexDesc(1366, 768, 1, 1, 87, 1, 0, 3, 0, 0x20000, 0)), None,
               ctypes.byref(self.stage), types=(v.P, v.P, v.P))
        self.back = v.P()
        v.call(self.flip.sc, 9, 0, v.guid("6f15aaf2-d208-4e89-9ab4-489535d34f9c"), ctypes.byref(self.back), types=(v.U, v.P, v.P))

    def shot(self, verts, cut):
        v, out = self.v, {}

        def over():
            if verts is not None:
                self.over.draw(verts)
            c, m = self.flip.ctx, v.Mapped()
            v.call(c, 47, self.stage, self.back, types=(v.P, v.P), res=None)                       # CopyResource
            v.call(c, 14, self.stage, 0, 1, 0, ctypes.byref(m), types=(v.P, v.U, v.U, v.U, v.P))   # Map, READ
            a = np.ctypeslib.as_array(ctypes.cast(m.data, ctypes.POINTER(ctypes.c_uint8)), (768, m.row))
            out["a"] = a[:, :1366 * 4].reshape(768, 1366, 4)[..., :3].copy()
            v.call(c, 15, self.stage, 0, types=(v.P, v.U), res=None)
        self.flip.show(cut, over)
        return out["a"]

    def close(self):
        self.over.close()
        self.v.call(self.stage, 2, res=self.v.U)
        self.v.call(self.back, 2, res=self.v.U)
        self.flip.close()
        self.v.u32.DestroyWindow(self.v.w.HWND(self.hwnd))


@pytest.fixture(scope="module")
def bench():
    pytest.importorskip("PySide6")
    b = Bench()
    yield b
    b.close()


def grey(y=126):
    cut = np.full(C.CARD_SHAPE, 128, np.uint8)
    cut[..., 0] = y
    return cut


def bgr(name):
    h = theme()[name]
    return np.array([int(h[i:i + 2], 16) for i in (5, 3, 1)])


def is_colour(px, name, tol=3):
    return np.abs(np.asarray(px, int) - bgr(name)).max(axis=-1) <= tol


def test_with_nothing_to_draw_the_picture_is_the_flips_own_also_after_a_pass(bench):
    cut = np.random.default_rng(1).integers(16, 236, C.CARD_SHAPE, np.uint8)
    base = bench.shot(None, cut)
    v = X.triangles(X.shapes(DRAW, ON), X.rgb(theme()))
    drawn = bench.shot(v, cut)
    assert (drawn != base).any()
    assert (bench.shot(v[:0], cut) == base).all() and (bench.shot(None, cut) == base).all()


def test_each_shapes_pixels_are_where_the_record_says_in_its_layers_colour(bench):
    cols = X.rgb(theme())
    one = lambda *names, d=DRAW: bench.shot(X.triangles(X.shapes(d, {**dict.fromkeys(ON, False),        # noqa: E731
                                                                     **dict.fromkeys(names, True)}), cols), grey())
    base = bench.shot(None, grey())
    got = one("mobs")
    x0, y0, x1, y1 = DRAW["mobs"][0][1:5]
    ring = np.concatenate([got[y0, x0:x1], got[y1 - 1, x0:x1], got[y0:y1, x0], got[y0:y1, x1 - 1]])
    assert is_colour(ring, "white").all()                               # the box's own four lines, corner to corner
    assert (got[y0 + 3:y1 - 3, x0 + 3:x1 - 3] == base[0, 0]).all()        # and nothing inside it
    assert (got[y0 - 1, x0:x1].max(axis=-1) < 60).all()                   # its dark edge outside it
    dashed = is_colour(got[200, 500:560], "white", 70)
    assert 0.3 < dashed.mean() < 0.7                                      # a remembered mob: broken lines
    assert (got[150:200, 300:330] != base[0, 0]).any()                    # its number over it
    got = one("target")
    assert is_colour(got[200, 900:960], "yellow").all() and (got[200:250, 300:360] == base[0, 0]).all()
    got = one("throw")
    changed = (got != base).any(axis=-1)
    ys = np.flatnonzero(changed[:, 1000])
    want = [369 + (460 - 369) * 30 / 365, 575 - (575 - 484) * 30 / 365]   # its two slanted edges at x 1000
    assert ys[0] == pytest.approx(want[0], abs=2.5) and ys[-1] == pytest.approx(want[1], abs=2.5)
    assert not changed[:, :662].any() and not changed[:, 1034:].any() and changed[472, 700:1000].all()
    got = one("floor")
    assert is_colour(got[499:501, 5:790], "green").any(axis=0).all()
    assert is_colour(got[599:601, 910:1360], "green").any(axis=0).all() and is_colour(got[540:560, 850], "green").any()
    got = one("us")
    assert is_colour(got[500 - 20, 599:602], "cyan").any() and is_colour(got[459:462, 612], "cyan").any()
    assert not (got[440:480, 560:596] != base[0, 0]).any()                # the arrow to the side we face only
    got = one("goto")
    assert is_colour(got[300, 1350], "accent") and not (got[:, :1320] != base[0, 0]).any()
    got = one("goto", d={"goto": [400, 300, 7]})
    assert is_colour(got[285, 400], "accent") and (got[302:, :] == base[0, 0]).all()


def test_the_presenter_shows_the_newest_picture_with_the_last_boxes_and_clears_them():
    """The thread itself, on the frame block: boxes drawn on each picture whatever its number, not while the window is not
    seen on it, and gone once their snapshot is 0.2 s old - the pictures go on."""
    pytest.importorskip("PySide6")
    import os
    from neuro.card import view as v
    from neuro.dash.board import app, digits
    from neuro.dash.hole import STALE_S, Boxes, Presenter
    app()
    prefix = f"neuro.dash.test5.{os.getpid()}"
    hwnd = v.u32.CreateWindowExW(0, "STATIC", "boxes test", 0x80000000, 0, 0, 1366, 768, None, None,
                                 v.k32.GetModuleHandleW(None), None)
    cmd, pub = C.Commands(prefix), C.Publisher(prefix)
    pres = Presenter(hwnd, prefix, digits=digits()).start()
    try:
        assert pres.off == "" and pres.over is not None
        verts = X.triangles(X.shapes(DRAW, ON), X.rgb(theme()))
        n = 0

        def put(secs, seen=True, fresh=True):
            nonlocal n
            first, end = len(pres.shown), time.perf_counter() + secs
            while time.perf_counter() < end:
                n += 1
                if fresh:
                    pres.boxes = Boxes(1000 + n, time.perf_counter(), 5.0, verts)
                cmd.beat(True)
                pub.watch()
                pub.card(grey(), n, time.perf_counter(), 190, 213, seen)
                time.sleep(1 / 60)
            time.sleep(0.05)
            return list(pres.shown)[first:]
        rows = put(0.4)
        assert len(rows) > 10 and all(r[5] and r[6] == 5.0 for r in rows[2:])
        assert all(not r[5] for r in put(0.3, seen=False)[1:])
        t = pres.boxes.made
        rows = put(0.5, fresh=False)
        assert len(rows) > 15 and all(bool(r[5]) == (r[2] - t <= STALE_S) for r in rows if abs(r[2] - t - STALE_S) > 0.02)
        assert not rows[-1][5] and pres.errors == 0 and pres.off == ""
    finally:
        pres.close()
        pub.close()
        cmd.close()
        v.u32.DestroyWindow(v.w.HWND(hwnd))
