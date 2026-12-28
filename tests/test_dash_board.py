"""PLAN-dashboard step 2: the dashboard's board, theme, buttons and data model (offscreen Qt; no game, no bot).
G2.1 (the fixed layout, nothing over the hole, no second top-level window), G2.4 (the theme's colours are palette
entries; the font's licence; StatusBar.img in the client export), the View's reading rules (neuro/dash/view.py)."""
import json
import os
import re
import uuid
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")

from PySide6.QtCore import QPoint, Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from neuro.dash import app as A  # noqa: E402
from neuro.dash import board as B  # noqa: E402
from neuro.dash import boxes as X  # noqa: E402
from neuro.dash import channel as CH  # noqa: E402
from neuro.dash.view import View  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets" / "dash"
# the approved mock-up's rects (tools/dash/layout/mockup.py --size 1920x1080 --no-boxes, round 14)
MOCKUP = {"title": [16, 20, 522, 244], "buttons": [22, 277, 510, 84], "status": [18, 390, 518, 58],
          "exp": [18, 479, 518, 46], "keyboard": [860, 828, 450, 192], "keylog": [1316, 828, 100, 192],
          "tick": [18, 558, 518, 200], "combat": [22, 790, 814, 268], "log": [1430, 790, 462, 268]}


@pytest.fixture(scope="module")
def qapp():
    return B.app()


def rect(w):
    g = w.geometry()
    return [g.x(), g.y(), g.width(), g.height()]


def toplevels(main):
    return [w for w in QApplication.topLevelWidgets() if w is not main and w.isVisible()]


# ---------------------------------------------------------------------------------------------- G2.4
def test_every_theme_colour_is_a_palette_entry_with_its_source():
    pal = json.loads((ASSETS / "palette.json").read_text(encoding="utf-8"))
    theme = json.loads((ASSETS / "theme.json").read_text(encoding="utf-8"))
    hexes = {e["hex"].lower() for k, e in pal.items() if k != "_meta" and "hex" in e}
    raw = (ASSETS / "palette.json").read_text(encoding="utf-8").lower()
    for name, v in theme.items():
        if not isinstance(v, list):
            continue
        colour, source = v
        entry = source.split()[0]
        assert entry in pal, f"{name}: its source {entry!r} is not a palette entry"
        assert f'"{colour.lower()}"' in raw, f"{name}: {colour} is nowhere in the palette"
    assert hexes                                     # (the palette holds entries with their hex)
    for e in (x for k, x in pal.items() if k != "_meta"):
        assert "rect" in e or "note" in e            # every entry says where it was measured


def test_the_code_draws_only_theme_colours():
    """No colour literal in the dashboard's drawing code: every colour is a theme name."""
    for f in ("widgets.py", "board.py", "app.py", "view.py"):
        src = (ROOT / "neuro" / "dash" / f).read_text(encoding="utf-8")
        assert not re.findall(r"#[0-9a-fA-F]{6}\b", src.replace("#board", "")), f
        assert "QColor(" not in src.replace("QColor(T[name])", ""), f


def test_the_title_font_ships_with_its_licence_and_the_export_has_the_status_bar():
    font = ASSETS / "fonts" / "PressStart2P"
    assert (font / "PressStart2P-Regular.ttf").exists()
    assert "SIL OPEN FONT LICENSE" in (font / "OFL.txt").read_text(encoding="utf-8").upper()
    assert (ASSETS / "title.png").exists()
    ps = (ROOT / "tools" / "cwdata" / "export.ps1").read_text(encoding="utf-8")
    assert "'StatusBar.img'" in ps and "'StatusBar3.img'" in ps


# ---------------------------------------------------------------------------------------------- G2.1
@pytest.mark.parametrize("mode", ["card", "local", "window"])
def test_the_board_is_the_mockups_fixed_layout(qapp, mode):
    b = B.Board(mode)
    b.show()
    qapp.processEvents()
    try:
        assert {k: rect(w) for k, w in b.w.items()} == MOCKUP
        for k, w in b.w.items():
            assert b.L.fits(w.geometry()), k
        ws = list(b.w.values())
        assert not [(a, c) for i, a in enumerate(ws) for c in ws[i + 1:] if a.geometry().intersects(c.geometry())]
        assert b.windowFlags() & Qt.FramelessWindowHint if mode != "window" else True
        if mode == "local":
            assert b.pic is None and not b.mask().contains(b.L.game.center())
        else:
            assert b.pic.geometry() == b.L.game
    finally:
        b.close()


def test_no_strip_x_or_grip_and_no_second_window(qapp):
    """Borderless (no title strip, X or grip: the widgets are the board's children, nothing else), and 0 top-level
    windows beside the board after every button was clicked."""
    d = dashboard(qapp)
    try:
        d.board.show()
        qapp.processEvents()
        kids = {type(c).__name__ for c in d.board.children() if hasattr(c, "isWidgetType") and c.isWidgetType()}
        assert kids <= {"Rim", "Picture", "GpuHole", "Face", "Title", "Controls", "Status", "Exp", "Tick", "Combat",
                        "Keyboard", "KeyLog", "Log", "Overlay"}
        for name, btn in d.btn.items():
            if name == "exit":
                continue
            btn.set("ready")
            QTest.mouseClick(btn, Qt.LeftButton, Qt.NoModifier, QPoint(10, 10))
            qapp.processEvents()
            assert toplevels(d.board) == [], name
    finally:
        d.finish()
        d.board.close()


# ---------------------------------------------------------------------------------------------- the buttons
def dashboard(qapp, mode="card", **kw):
    a = SimpleNamespace(mode=mode, character="JenkinsJob2", screen=None, prefix=f"neuro.test.{uuid.uuid4().hex[:8]}",
                        seconds=0, dump=None, dump_ticks=None, measure=None, **kw)
    d = A.Dashboard(a, say=lambda *_: None)
    d.opened, d.started = [], []
    d.open_character = lambda: d.opened.append(str(d.character_file()))
    d.start_child = lambda: d.started.append(True)
    return d


def test_buttons_follow_the_bots_program_and_phase_and_wait_for_the_ack(qapp):
    d = dashboard(qapp)
    pub = CH.Publisher(d.a.prefix)
    try:
        d.tick()
        assert {k for k, v in d.offered().items() if v} == {"record", "character", "exit"}     # no bot
        pub.status(CH.pack_status("serve", "idle", True))
        pub.beat()
        d.tick()
        on = {k for k, v in d.offered().items() if v}
        assert on == {"hunt", "record", "mark", "flag", "mode", "character", "exit"}
        d.press("hunt")
        assert d.btn["hunt"].state == "down"
        got = pub.poll()
        assert [c[1] for c in got] == ["hunt"]
        pub.ack(got[-1][0], got[-1][3])
        d.tick()
        assert "hunt" not in d.pending
        pub.status(CH.pack_status("serve", "hunting", False))
        d.tick()
        assert {k for k, v in d.offered().items() if v} == {"stop", "flag", "record", "character", "exit"}
        assert not d.offered()["hunt"]
        d.press("flag")                                  # no ack in 0.5 s -> "no answer"
        d.pending["flag"] = (d.pending["flag"][0], d.pending["flag"][1] - 1.0)
        pub.beat()
        d.tick()
        assert d.btn["flag"].state == "note" and d.btn["flag"].note == "no answer"
        pub.status(CH.pack_status("record", "idle", True))
        pub.beat()
        d.tick()
        assert {k for k, v in d.offered().items() if v} == {"record", "character", "exit"}
        pub.status(CH.pack_status("record", "recording", True, rec=True))
        d.tick()
        assert {k for k, v in d.offered().items() if v} == {"rec_stop", "character", "exit"}
    finally:
        d.finish()
        d.board.close()
        pub.close()


def test_the_character_button_is_orange_on_a_bad_file_and_opens_the_bots_own(qapp, tmp_path):
    d = dashboard(qapp)
    pub = CH.Publisher(d.a.prefix)
    try:
        pub.status(CH.pack_status("serve", "idle", True))
        pub.beat()
        pub.about({"program": "serve", "file": str(tmp_path / "Bot.toml"), "file_ok": False, "file_error": "x"})
        d.tick()
        assert d.btn["character"].style == "orange"
        d.press("character")
        assert d.opened == [str(tmp_path / "Bot.toml")]
        pub.about({"program": "serve", "file": str(tmp_path / "Bot.toml"), "file_ok": True})
        d.tick()
        assert d.btn["character"].style == "blue"
        pub.status(CH.pack_status("none", "gone", True))      # no bot: the --character's own file, looked at by us
        d.tick()
        assert Path(d.character_file()).name == "JenkinsJob2.toml"
        bad = tmp_path / "Bad.toml"
        bad.write_text("this is = = not toml", encoding="utf-8")
        d.a.character, d._file_t = str(bad), 0.0
        d.tick()
        assert d.btn["character"].style == "orange"
    finally:
        d.finish()
        d.board.close()
        pub.close()


def test_record_with_no_bot_starts_the_child_then_asks_the_recording(qapp):
    d = dashboard(qapp)
    pub = CH.Publisher(d.a.prefix)
    try:
        d.tick()
        d.press("record")
        assert d.started == [True]                       # (start_child: the test's stand-in)
        d.child = SimpleNamespace(pid=os.getpid(), poll=lambda: None, returncode=None, kill=lambda: None)
        d.child_t, d.child_rec, d._kin = 0.0, None, {}
        A.game_to_front = lambda: False
        pub.status(CH.pack_status("record", "idle", True))
        pub.beat()
        d.tick()
        assert d.child_rec == "asked" and [c[1] for c in pub.poll()] == ["rec_start"]
        pub.status(CH.pack_status("record", "recording", True, rec=True))
        pub.beat()
        d.tick()
        assert d.child_rec == "running"
        pub.status(CH.pack_status("record", "idle", True, rec=False))
        pub.beat()
        d.tick()
        assert d.child_rec == "quit" and [c[1] for c in pub.poll()] == ["quit"]
    finally:
        d.child = None
        d.finish()
        d.board.close()
        pub.close()


def test_parent_of_finds_our_own_parent():
    assert A.parent_of(os.getpid()) == os.getppid()


def test_the_picture_shows_the_frame_block(qapp):
    d = dashboard(qapp, mode="card")
    pub = CH.Publisher(d.a.prefix)
    try:
        img = np.zeros(CH.FRAME_SHAPE, np.uint8)
        img[100, 200] = (1, 2, 3)
        d.board.show()
        for _ in range(3):
            d.tick()
            pub.poll()
            pub.frame(img, 7)
        d.tick()
        assert d.board.pic.tick == 7 and tuple(d.board.pic.buf[100, 200]) == (1, 2, 3)
    finally:
        d.finish()
        d.board.close()
        pub.close()


# ---------------------------------------------------------------------------------------------- the View's rules
class FakeReader:
    def __init__(self):
        self.b = {"alive": True, "age_ms": 5.0, "ack": 0, "pid": 1, "start": 1, "program": "serve", "phase": "hunting",
                  "keys_up": False, "rec": False, "mode": "auto", "since_ms": 0}
        self.snaps, self.new_lines = [], []

    def attach(self):
        return True

    def bot(self):
        return dict(self.b)

    def about(self):
        return {}

    def state(self):
        return (1, 0, json.dumps(self.snaps.pop(0)).encode()) if self.snaps else None

    def lines(self):
        out, self.new_lines = self.new_lines, []
        return out

    def frame(self):
        return None


OPTS = [{"name": "jump-shot in place right", "target": 3, "gain": 5.0, "secs": 0.9, "V": 4.7, "habit": 0.46, "u": 1.02,
         "p": 0.23, "side": 1, "turn": False},
        {"name": "backward jump-shot left", "target": 4, "gain": 9.15, "secs": 1.22, "V": 8.74, "habit": 0.002,
         "u": -2.97, "p": 0.004, "side": -1, "turn": True},
        {"name": "moving jump-shot right", "target": 3, "gain": 4.16, "secs": 1.0, "V": 3.82, "habit": 1.0, "u": 1.47,
         "p": 0.36, "side": 1, "turn": False},
        {"name": "wait", "target": None, "gain": 0.0, "secs": 7.1, "V": -2.37, "habit": 1.0, "u": -0.91, "p": 0.03}]


def snap(tick, t, acts=(), chosen=None, keys=(), down=()):
    u = {"rho": 0.333, "ms": 0.53, "goals": {"combat": {"G": 8.74, "terms": {"state": "deciding" if chosen else "wait",
         "facing": 1, "turned": [], "box": [1, 2], "free_at": 1.5, "walk": 1, "hold": 0, "approach": None, "dry": 0,
         "no_mp": 0}}}, "options": OPTS, "acts": list(acts),
         "choices": [{"goal": "combat", "context": "-|m", "chosen": chosen, "target": 3}] if chosen else []}
    return {"tick": tick, "t": t, "hunt": 1, "map_name": "Victoria Road / Perion Street Corner", "character": "JJ",
            "mobs": 5, "ms": {"gap": 33.0, "perceive": 20.0, "brain": 0.5, "total": 28}, "parts": {"fit": 7.0},
            "exp": {"total": 234, "hour": 2015, "last5": 1236}, "keys": [list(k) for k in keys], "down": list(down),
            "u": u}


def test_the_three_markers_the_drawn_row_and_played():
    r = FakeReader()
    v = View(r, "card")
    r.snaps.append(snap(1, 10.0, acts=[{"act": "turn", "side": 1, "goal": "combat"}],
                        chosen="jump-shot in place right"))
    v.poll()
    m = v.combat()
    marks = {row["name"]: row["marks"] for row in m["rows"]}
    assert marks["backward jump-shot left"] == ["best V"]
    assert marks["moving jump-shot right"] == ["top u"]
    assert marks["jump-shot in place right"] == ["drawn"]
    assert m["head"] == ["Combat: deciding", "played: turn right (facing doubt)", "the drawn shot was not played"]
    assert m["drawn"] == {"name": "jump-shot in place right", "target": 3, "age": 0.0, "now": True}
    assert m["last_shot"] == "last shot: none yet"
    r.snaps.append(snap(2, 10.5, acts=[{"act": "jump_shot", "side": 1, "moving": False, "goal": "combat"}],
                        chosen="jump-shot in place right"))
    v.poll()
    m = v.combat()
    assert "the drawn shot was not played" not in m["head"] and m["head"][1] == "played: jump shot right"
    r.snaps.append(snap(3, 12.0))                        # not a decision tick: the draw kept, greyed, with its age
    v.poll()
    m = v.combat()
    assert m["drawn"] == {"name": "jump-shot in place right", "target": 3, "age": 1.5, "now": False}
    assert m["if_now"] and m["last_shot"] == "last shot: jump-shot in place right at 3, 1.5 s ago"


def test_keys_rows_and_the_lit_keys():
    r = FakeReader()
    v = View(r, "card")
    r.snaps.append(snap(1, 1.0, keys=[(0.95, "shift", True), (0.97, "space", True), (0.99, "space", False)],
                        down=["shift"]))
    v.poll()
    k = v.keys()
    assert set(k["lit"]) == {"shift", "space"}          # a tap shorter than the tick is lit for its snapshot
    assert k["rows"] == [("shift", "down"), ("space", "20 ms")]
    r.snaps.append(snap(2, 1.03, keys=[(1.02, "shift", False)]))
    v.poll()
    assert v.keys() == {"lit": [], "rows": [("shift", "70 ms"), ("space", "20 ms")]}


def test_the_pulse_and_the_tick_history():
    r = FakeReader()
    v = View(r, "card")
    v.poll()
    assert v.status()["pulse"] == "bot ok"
    r.b.update(age_ms=3000.0)
    v.poll()
    assert v.status()["pulse"] == "bot not answering 3 s"
    r.b.update(phase="hunt ending")
    v.poll()
    assert v.status()["pulse"] == "bot busy: hunt ending"
    r.b.update(program="none", phase="gone")
    v.poll()
    assert v.status()["pulse"] == "no bot"
    for n in range(400):
        s = snap(n, n / 30)
        s["ms"]["gap"] = 55.0 if n % 100 == 0 else 33.0
        r.snaps.append(s)
        v.poll()
    t = v.tick()
    assert len(t["history"]) == 300 and t["late"] == 3 and t["line"] == "last 10 s: 3 late, longest 55 ms"
    assert t["work"] == "20.5 of 33.3 ms"


def test_log_lines_keep_their_time_apart():
    r = FakeReader()
    v = View(r, "card")
    r.new_lines = [(1, " 407.34s MP 25% under its line 26% -> MP potion 1"), (2, "map recognised: 10004040")]
    v.poll()
    assert v.log() == [(1, "407.34s", "MP 25% under its line 26% -> MP potion 1"), (2, "", "map recognised: 10004040")]


# ------------------------------------------------------------------------------- card mode's programs (step 6b, G6b.2)
def _offered(d, pub, program, phase, rec=False, card=True):
    pub.status(CH.pack_status(program, phase, True, rec=rec))
    pub.about({"program": program, "card": True} if card else {"program": program})
    pub.beat()
    d.tick()
    return {k for k, v in d.offered().items() if v}


def test_card_programs_offer_d6s_buttons_by_program_and_phase(qapp):
    d = dashboard(qapp)
    pub = CH.Publisher(d.a.prefix)
    try:
        assert _offered(d, pub, "none", "none") == {"record", "character", "exit"}             # no owner
        for ph in ("waiting for the game window", "observing", "siren"):                     # serve --card --observe,
            assert _offered(d, pub, "serve", ph) == {"flag", "character", "exit"}, ph       # where it reads them
        for ph in ("starting up", "asking the map"):                                        # (loading: no poll)
            assert _offered(d, pub, "serve", ph) == {"character", "exit"}, ph
        assert _offered(d, pub, "record", "recording", rec=True) == {"rec_stop", "character", "exit"}
        assert _offered(d, pub, "record", "recording ending", rec=True) == {"character", "exit"}
        on = _offered(d, pub, "serve", "idle", card=False)                                   # a plain serve: as before
        assert on == {"hunt", "record", "mark", "flag", "mode", "character", "exit"}
    finally:
        d.finish()
        d.board.close()
        pub.close()


@pytest.mark.parametrize("mode, want", [("card", ["record", "--card", "--no-view", "--label", "ui-recording"]),
                                        ("window", ["record"])])
def test_record_with_no_owner_starts_record_card_in_card_mode(qapp, monkeypatch, mode, want):
    d = dashboard(qapp, mode=mode)
    del d.start_child                                    # the real one, with Popen stood in for
    made = []
    monkeypatch.setattr(A.subprocess, "Popen", lambda cmd, **k: made.append(cmd) or SimpleNamespace(pid=1))
    try:
        d.tick()
        d.press("record")
        assert made and made[0][1:] == ["-m", "neuro"] + want + ["--character", "JenkinsJob2"]
    finally:
        d.child = None
        d.finish()
        d.board.close()


def test_a_card_child_records_from_its_start_and_rec_stop_ends_it(qapp):
    d = dashboard(qapp)
    pub = CH.Publisher(d.a.prefix)
    try:
        d.tick()
        d.press("record")
        d.child = SimpleNamespace(pid=os.getpid(), poll=lambda: None, returncode=None, kill=lambda: None)
        d.child_t, d.child_rec, d._kin, d.child_card = 0.0, None, {}, True
        assert _offered(d, pub, "record", "starting up") == {"character", "exit"}
        assert d.child_rec is None and pub.poll() == []                  # no rec_start: it records at once
        assert _offered(d, pub, "record", "recording", rec=True) == {"rec_stop", "character", "exit"}
        assert d.child_rec == "running"
        d.press("rec_stop")
        assert [c[1] for c in pub.poll()] == ["rec_stop"]
        pub.status(CH.pack_status("record", "recording ending", True, rec=True))
        pub.beat()
        d.tick()
        assert pub.poll() == []                                          # it ends itself: no quit is sent
    finally:
        d.child = None
        d.finish()
        d.board.close()
        pub.close()


def test_combat_and_exp_say_no_brain_runs_in_a_card_program():
    r = FakeReader()
    r.about = lambda: {"program": "serve", "card": True}
    r.b.update(program="serve", phase="observing")
    v = View(r, "card")
    r.snaps.append({"tick": 1, "t": 1.0, "mode": "OBSERVE", "ms": {"perceive": 9.0}, "keys": [], "down": []})
    v.poll()
    assert v.combat()["head"] == ["observing: no brain"] and v.combat()["rows"] == []
    assert v.exp()["note"] == "observing: no brain"
    r.b.update(program="record", phase="recording")
    r.about = lambda: {"program": "record", "card": True}
    v.poll()
    assert v.combat()["head"] == ["recording: no brain"] and v.exp()["note"] == "recording: no brain"
    r.b.update(program="serve", phase="hunting")                       # a brain's serve: its own words
    r.about = lambda: {"program": "serve"}
    v.poll()
    assert v.combat()["head"][0].startswith("Combat:") and v.exp()["note"] == ""


# ------------------------------------------------------------------------------- the card hunt's seam (step 10, G10.1)
ABORT_AT = (327, 44, 102, 33)                            # Abort's place in the Controls at step 6b (row 2, the 4th)


def _hunts(d, pub, phase, keys="pc1", **about):
    pub.status(CH.pack_status("serve", phase, True))
    pub.about({"program": "serve", "card": True, "hunts": True, "keys": keys, **about})
    pub.beat()
    d.tick()
    return {k for k, v in d.offered().items() if v}


def test_control_is_in_aborts_place_orange_and_no_abort_in_any_mode(qapp):
    for mode in ("card", "local", "window"):
        b = B.Board(mode)
        b.show()
        qapp.processEvents()
        try:
            btn = b.w["buttons"].btn
            assert "abort" not in btn, mode
            g = btn["control"].geometry()
            assert (g.x(), g.y(), g.width(), g.height()) == ABORT_AT, mode
            assert btn["control"].style == "orange" and btn["control"].label == "Control"
        finally:
            b.close()


# ------------------------------------------------------------------------------- the bot's boxes: the Overlay button (step 5)
def _click(w, at=QPoint(10, 10)):
    QTest.mouseClick(w, Qt.LeftButton, Qt.NoModifier, at)


def test_overlay_is_between_rec_stop_and_mark_a_darker_green_than_hunt(qapp):
    from PySide6.QtGui import QColor
    b = B.Board("card")
    b.show()
    qapp.processEvents()
    try:
        btn = b.w["buttons"].btn
        row = sorted((x.geometry().x(), k) for k, x in btn.items() if x.geometry().y() == btn["hunt"].geometry().y())
        assert [k for _, k in row] == ["hunt", "stop", "record", "rec_stop", "overlay", "mark"]
        ends = [(btn[k].geometry().left(), btn[k].geometry().right()) for _, k in row]
        assert all(0 < c[0] - a[1] <= 6 for a, c in zip(ends, ends[1:])) and ends[-1][1] == b.w["buttons"].width() - 7
        face = lambda k: QColor(B.W.T[B.W.STYLES[btn[k].style][0]])                                   # noqa: E731
        assert 60 <= face("overlay").hue() <= 140 and face("overlay").lightness() < face("hunt").lightness() - 25
    finally:
        b.close()


def test_overlays_list_opens_upwards_over_no_button_and_switches_the_layers(qapp):
    d = dashboard(qapp)
    try:
        d.board.show()
        d.tick()
        qapp.processEvents()
        o, btn = d.board.overlay, d.btn["overlay"]
        assert not o.isVisible() and not any(d.layers.values()) and not btn.lit and btn.state == "ready"    # all off
        _click(btn)
        assert o.isVisible() and toplevels(d.board) == [] and list(o.switch) == [n for n, _, _ in X.LAYERS]
        g, at = o.geometry(), btn.mapTo(d.board, QPoint(0, 0))
        assert g.bottom() < at.y() and g.left() == at.x() and d.board.L.fits(g)
        assert g.top() > 92                                                 # (the title's word stays in sight)
        d.view.snap = {"tick": 3, "draw": {"mobs": [[4, 1, 2, 3, 4, 1]], "us": [5, 6, 1], "target": 4}}
        d.boxes()
        assert d.shapes == []
        _click(o.switch["us"])
        assert d.layers["us"] and o.switch["us"].on and btn.lit and o.isVisible() and d.shapes == [("us", 5, 6, 1)]
        _click(o.switch["mobs"])
        assert d.shapes == [("mob", 4, 1, 1, 2, 3, 4), ("us", 5, 6, 1)]
        _click(o, QPoint(2, 2))                                             # the list's own edge: nothing
        assert o.isVisible()
        d.tick()
        assert btn.lit
        for name in ("us", "mobs"):
            _click(o.switch[name])
        assert not any(d.layers.values()) and not btn.lit and d.shapes == []        # every one off: the overlay is off
        _click(btn)
        assert not o.isVisible()
        _click(btn)
        _click(d.board.w["title"])                                          # a press anywhere else closes it
        assert not o.isVisible()
        assert not d.pending                                                # none of it a command to the bot
    finally:
        d.finish()
        d.board.close()


def test_no_overlay_where_the_hole_is_not_ours(qapp):
    d = dashboard(qapp, mode="local")
    try:
        d.board.show()
        d.tick()
        assert d.btn["overlay"].state == "off"
        d.press("overlay")
        assert not d.board.overlay.isVisible()
    finally:
        d.finish()
        d.board.close()


def test_a_card_hunt_program_offers_its_buttons_by_phase(qapp):
    d = dashboard(qapp)
    pub = CH.Publisher(d.a.prefix)
    try:
        between = {"hunt", "mark", "mode", "flag", "control", "character", "exit", "record"}
        assert _hunts(d, pub, "observing") == between
        for ph in ("waiting for the game window", "siren"):                       # the guard / the siren: no Hunt
            assert _hunts(d, pub, ph) == {"flag", "control", "character", "exit", "record"}, ph
        for ph in ("hunt starting", "hunting", "control"):
            assert _hunts(d, pub, ph, keys="bot") == {"stop", "flag", "control", "character", "exit", "record"}, ph
        for ph in ("asking the map", "hunt ending"):                             # (a poll within a second: Record too)
            assert _hunts(d, pub, ph) == {"character", "exit", "record"}, ph
        assert _hunts(d, pub, "starting up") == {"character", "exit"}            # (the map's parts built: no poll)
        # PLAN-card-hunt step 2d (C10): Record in every state, Rec stop while a recording runs
        pub.status(CH.pack_status("serve", "hunting", True, rec=True))
        pub.beat()
        d.tick()
        on = {k for k, v in d.offered().items() if v}
        assert "rec_stop" in on and "record" not in on, on
        # step 6b's lists unchanged without `hunts` (test_card_programs_offer_d6s_buttons_by_program_and_phase)
        assert _offered(d, pub, "serve", "observing") == {"flag", "character", "exit"}
    finally:
        d.finish()
        d.board.close()
        pub.close()


def test_one_click_on_control_is_one_control_command_and_it_is_lit_on_user_only(qapp):
    d = dashboard(qapp)
    pub = CH.Publisher(d.a.prefix)
    d.board.show()
    try:
        _hunts(d, pub, "hunting", keys="bot")
        assert not d.btn["control"].lit
        QTest.mouseClick(d.btn["control"], Qt.LeftButton, Qt.NoModifier, QPoint(10, 10))
        qapp.processEvents()
        got = pub.poll()
        assert [(k, arg) for _, k, arg, _ in got] == [("control", "")]
        assert d.btn["control"].state == "down"
        QTest.mouseClick(d.btn["control"], Qt.LeftButton, Qt.NoModifier, QPoint(10, 10))   # down: no second one
        assert pub.poll() == []
        pub.ack(got[-1][0], got[-1][3])
        assert _hunts(d, pub, "control", keys="user") >= {"control"}
        assert d.btn["control"].lit and d.btn["control"].state == "ready"
        assert toplevels(d.board) == []
        _hunts(d, pub, "hunting", keys="bot")
        assert not d.btn["control"].lit
        _hunts(d, pub, "observing", keys="pc1")
        assert not d.btn["control"].lit
        _hunts(d, pub, "observing", keys="user")
        assert d.btn["control"].lit
        pub.status(CH.pack_status("none", "gone", True))                        # no bot: nothing lit, nothing offered
        pub.beat()
        d.tick()
        assert not d.btn["control"].lit and not d.offered()["control"]
    finally:
        d.finish()
        d.board.close()
        pub.close()


def test_in_control_combat_and_exp_say_the_user_plays_and_a_hunt_is_shown_as_the_hosts():
    r = FakeReader()
    r.about = lambda: {"program": "serve", "card": True, "hunts": True, "keys": "bot"}
    r.b.update(program="serve", phase="hunting")
    v = View(r, "card")
    s = snap(1, 10.0, acts=[{"act": "jump_shot", "side": 1, "goal": "combat"}], chosen="jump-shot in place right")
    s.update(L=0.0633, age_ms=4.2)
    r.snaps.append(s)
    v.poll()
    assert v.combat()["head"][0] == "Combat: deciding" and v.exp()["note"] == "" and v.exp()["total"] == "234"
    assert v.status()["late"] == "L 63 ms"
    r.b.update(phase="control")
    r.about = lambda: {"program": "serve", "card": True, "hunts": True, "keys": "user"}
    v.poll()
    assert v.combat()["head"] == ["control: the user plays"] and v.combat()["rows"] == []
    assert v.exp()["note"] == "control: the user plays"
    r.b.update(phase="observing")
    v.poll()
    assert v.combat()["head"] == ["observing: no brain"]
    r.about = lambda: {"program": "serve"}                                       # the host's: no L
    r.b.update(phase="hunting")
    r.snaps.append(snap(2, 10.5))
    v.poll()
    assert v.status()["late"] == ""


# ------------------------------------------------------------------------------- the slow widgets' beat (app.SLOW_S)
class Played:
    """The real dashboard on a FakeReader and a clock of the test's: polled every POLL_MS, as its timer does."""

    def __init__(self, qapp):
        self.now = 100.0
        self.d = dashboard(qapp, mode="window")
        self.r = FakeReader()
        self.d.view, self.d.clock = View(self.r, "window"), lambda: self.now
        self.polls = []                                  # (when, the names of the widgets whose model is a new one)

    def poll(self, *snaps):
        self.r.snaps.extend(snaps)
        was = {k: w.model for k, w in self.d.board.w.items() if hasattr(w, "model")}
        self.d.tick()
        self.polls.append((self.now, {k for k, m in was.items() if self.model(k) is not m}))
        self.now += A.POLL_MS / 1000

    def model(self, name):
        return self.d.board.w[name].model

    def to_beat(self):
        """Polls with nothing new until the next beat has passed."""
        for _ in range(int(A.SLOW_S * 1000 / A.POLL_MS) + 2):
            self.poll()

    def close(self):
        self.d.finish()
        self.d.board.close()


@pytest.fixture
def played(qapp):
    p = Played(qapp)
    yield p
    p.close()


def moving(n, **kw):
    """The snapshot of tick n, 30 a second: every slow widget has something new in each."""
    s = snap(n, n / 30, **kw)
    s["exp"]["total"] = n
    s["u"]["goals"]["combat"]["G"] = float(n)
    return s


def test_thirty_snapshots_a_second_change_the_slow_widgets_on_their_beat_together(played):
    n, t0 = 0, played.now
    while played.now < t0 + 10:
        played.poll(*([moving(n := n + 1)] if (played.now - t0) * 30 >= n else []))
    assert n >= 299 and played.d.view.snaps == n                     # the View took every one
    beats = [(t, ks & set(B.SLOW)) for t, ks in played.polls if ks & set(B.SLOW)]
    assert all(ks == set(B.SLOW) for _, ks in beats)                   # together
    assert abs(len(beats) - 10 / A.SLOW_S) <= 2                      # (10 s)
    gaps = [b - a for (a, _), (b, _) in zip(beats, beats[1:])]
    assert max(gaps) <= A.SLOW_S + 0.017 and min(gaps) >= A.SLOW_S - 0.017
    assert beats[0][0] == t0                                         # the first model at once
    assert len(played.model("tick")["history"]) > 280                # the strip is complete


def test_a_shot_drawn_between_two_beats_is_on_the_scoreboard_at_the_next(played):
    played.poll(moving(1))
    played.poll(moving(2, acts=[{"act": "jump_shot", "side": 1, "moving": False, "goal": "combat"}],
                       chosen="jump-shot in place right"))
    played.poll(moving(3))
    assert played.model("combat")["drawn"] is None                   # not yet
    n = 3
    while played.model("combat")["drawn"] is None and n < 20:
        played.poll(moving(n := n + 1))
        played.poll()
    m = played.model("combat")
    age = round((n - 2) / 30, 2)
    assert 0 < age <= A.SLOW_S + 0.04
    assert m["drawn"] == {"name": "jump-shot in place right", "target": 3, "age": age, "now": False}
    assert "drawn" in next(r for r in m["rows"] if r["name"] == "jump-shot in place right")["marks"]
    assert m["last_shot"].startswith("last shot: jump-shot in place right at 3")


def test_the_last_change_before_a_silence_is_shown_on_the_next_beat(played):
    played.poll(moving(1))
    played.poll(moving(2))
    assert played.model("exp")["total"] == "1"
    played.to_beat()                                                 # no newer snapshot comes
    assert played.model("exp")["total"] == "2" and played.model("status")["run"] == "run 0.1 s"
    assert played.model("combat") == played.d.view.combat() and played.model("tick") == played.d.view.tick()
    played.r.about = lambda: {"character": "Neuralz"}                # a new `about`, and the hunt's end
    played.r.b.update(phase="idle")
    played.d.view.snap.pop("character")
    played.to_beat()
    assert played.model("status")["character"] == "Neuralz" and played.model("status")["phase"] == "idle"


def test_a_tap_of_one_snapshot_is_lit_and_the_log_is_not_delayed(played):
    played.poll(moving(1))
    played.r.new_lines = [(1, " 1.00s a line")]
    played.poll(moving(2, keys=[(0.05, "space", True), (0.06, "space", False)]))
    assert played.model("keyboard") == ["space"] and played.model("keylog") == [("space", "10 ms")]
    assert [x[2] for x in played.d.board.w["log"].lines] == ["a line"]
    assert played.model("exp")["total"] == "1"                       # (between two beats)
    played.poll(moving(3))
    assert played.model("keyboard") == []


def test_the_test_hooks_dump_shows_every_snapshot(played):
    """gate_board.py g22 compares what is painted with each tick's record: with --dump every poll is a beat."""
    played.d.a.dump = "x"
    for n in range(1, 6):
        played.poll(moving(n))
        assert played.model("exp")["total"] == str(n)
