"""The app's own file when it is not as it should be (neuro/sim/app/prefs.py): damaged, damaged in one part, held by another program, of a newer app, written by two windows; and that what it
says of it is seen. (What it does when all is well: test_sim_lab.py.)"""
import json
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PySide6.QtWidgets import QApplication

from neuro import profile
from neuro.sim.app import board as B
from neuro.sim.app.lab import Lab
from neuro.sim.app.menu import Menu
from neuro.sim.app.prefs import Prefs
from neuro.sim.app.setup import Setup
from neuro.sim.players.keys import roles

QT = QApplication.instance() or QApplication([])
LINE1 = 10003061
CUT = b'{"scale": 1.0, "keys": {"Beeperz": {"jump": "x", "att'
HIS = {"scale": 1.5, "character": "New one", "keys": {"Beeperz": {"jump": "x"}, "Neuralz": {"jump": "c"}}}


@pytest.fixture
def f(tmp_path):
    return tmp_path / "app.json"


@pytest.fixture
def prof():
    return profile.load("Beeperz")


def put(f, d):
    f.write_text(json.dumps(d), encoding="utf-8")


def of(f):
    return json.loads(f.read_text(encoding="utf-8"))


def aside(f):
    """What lies beside it."""
    return {p.name: p.read_bytes() for p in f.parent.iterdir() if p != f and p.suffix != ".new"}


class Held:
    """Another program has the file: it can be neither read nor replaced. (Windows' own refusal, without a second program.)"""

    def __init__(self, monkeypatch, f, reads=True):
        self.on, self.f, self.reads = True, f, reads
        for name in ("read_text", "read_bytes"):
            monkeypatch.setattr(Path, name, self._of(getattr(Path, name)))
        real = os.replace
        monkeypatch.setattr(os, "replace", lambda a, b: self._no(b) or real(a, b))

    def _no(self, p):
        if self.on and Path(p) == self.f:
            raise PermissionError(13, "Permission denied", str(p))

    def _of(self, real):
        return lambda p, *a, **kw: (self.reads and self._no(p)) or real(p, *a, **kw)


# ---- damaged ----------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("was", [CUT, b"", b"[1, 2]", b"\xff\xfe\xfa", b"[" * 100_000], ids=["cut off", "empty", "a list", "no text", "nested"])
def test_a_damaged_file_is_put_aside_before_it_is_written_over_and_it_says_where(f, was):
    f.write_bytes(was)
    p = Prefs(f)
    assert str(f) in p.said and "could not be read" in p.said and f.read_bytes() == was and aside(f) == {}         # (looked at alone: nothing is touched)
    p.scale = 1.25
    assert of(f)["scale"] == 1.25 and list(aside(f).values()) == [was]
    assert next(iter(aside(f))) in p.said
    p.scale = 1.5
    assert len(aside(f)) == 1 and next(iter(aside(f))) in p.said and Prefs(f).said == ""


def test_one_put_aside_is_never_written_over_by_the_next(f):
    for i in range(3):
        f.write_bytes(CUT + b"%d" % i)
        Prefs(f).scale = 1.25
    (f.parent / "app.unread-4.json").mkdir()
    f.write_bytes(CUT)
    Prefs(f).scale = 1.25
    (f.parent / "app.unread-4.json").rmdir()
    assert sorted(aside(f).values()) == sorted([CUT + b"0", CUT + b"1", CUT + b"2", CUT]) and "app.unread-5.json" in aside(f)


def test_what_cannot_be_put_aside_is_not_written_over(f, monkeypatch):
    import builtins
    f.write_bytes(CUT)
    p, real, full = Prefs(f), open, [True]

    def no(file, mode="r", *a, **kw):
        if full[0] and "x" in mode:
            raise OSError(28, "No space left on device")
        return real(file, mode, *a, **kw)
    monkeypatch.setattr(builtins, "open", no)
    p.scale = 1.25
    assert p.scale == 1.25 and f.read_bytes() == CUT and aside(f) == {} and "No space left" in p.said and "not" in p.said
    full[0] = False
    p.character = "New one"                                             # (the next change takes the one before with it)
    assert (of(f)["scale"], of(f)["character"]) == (1.25, "New one") and list(aside(f).values()) == [CUT]


def test_a_file_damaged_while_the_app_runs_is_put_aside_and_what_the_app_knows_is_kept(f, prof):
    put(f, HIS)
    p = Prefs(f)
    f.write_bytes(CUT)
    p.scale = 1.25
    assert of(f) == {**HIS, "scale": 1.25} and list(aside(f).values()) == [CUT] and "app.unread-1.json" in p.said


# ---- in one part ------------------------------------------------------------------------------------------------------------
def test_the_sound_parts_count_when_another_is_bad(f, prof):
    put(f, {**HIS, "keys": {**HIS["keys"], "Neuralz": 5}})
    was, p = f.read_bytes(), Prefs(f)
    assert (p.scale, p.character) == (1.5, "New one") and p.roles(prof)["x"] == "jump" and "Neuralz" in p.said and "Beeperz" not in p.said
    p.scale = 1.0
    assert of(f) == {**HIS, "scale": 1.0, "keys": {"Beeperz": {"jump": "x"}}} and list(aside(f).values()) == [was] and Prefs(f).said == ""


def test_keys_that_are_no_table_take_neither_the_size_nor_the_character_with_them(f):
    put(f, {**HIS, "keys": [1]})
    p = Prefs(f)
    assert (p.scale, p.character, p.keys) == (1.5, "New one", {}) and "could not be read" in p.said


# ---- of a newer app ---------------------------------------------------------------------------------------------------------
def test_what_this_app_does_not_know_stays_in_the_file(f, prof):
    new = {"scale": 1.75, "character": "New one", "sound": {"loud": 0.5}, "keys": {"Beeperz": {"jump": "mouse4", "hp": "x", "fly": "c"}}}
    put(f, new)
    p = Prefs(f)
    assert p.said == "" and p.scale == 1.0 and p.of(prof)["jump"] == "shift" and p.of(prof)["hp"] == "x"
    p.character = "Another"
    assert of(f) == {**new, "character": "Another"}
    p.bind(prof, "attack", "o")
    assert of(f)["keys"] == {"Beeperz": {**new["keys"]["Beeperz"], "attack": "o"}} and of(f)["sound"] == new["sound"]
    p.bind(prof, "jump", "v"), setattr(p, "scale", 1.25)                # (what he chooses anew counts)
    assert of(f)["keys"]["Beeperz"]["jump"] == "v" and of(f)["scale"] == 1.25 and aside(f) == {}


# ---- held -------------------------------------------------------------------------------------------------------------------
def test_a_file_held_for_a_moment_is_waited_for(f, monkeypatch):
    put(f, HIS)
    held, naps = Held(monkeypatch, f), []

    def sleep(s):
        naps.append(s)
        held.on = len(naps) % 2 == 1
    monkeypatch.setattr("time.sleep", sleep)
    p = Prefs(f)
    assert p.scale == 1.5 and p.said == "" and 0 < sum(naps) < 0.2
    held.on = True
    p.scale = 1.25
    assert of(f) == {**HIS, "scale": 1.25} and p.said == ""


def test_a_file_held_for_longer_is_no_damaged_one_and_nothing_in_it_is_lost(f, prof, monkeypatch):
    put(f, HIS)
    held = Held(monkeypatch, f)
    p = Prefs(f)
    assert str(f) in p.said and "Permission denied" in p.said and p.scale == 1.0
    p.scale = 1.25
    assert p.bind(prof, "attack", "o") == "" and p.scale == 1.25 and p.roles(prof)["o"] == "attack" and "not written" in p.said
    held.on = False
    assert of(f) == HIS and aside(f) == {}
    p.character = "Another"                                             # it is free again: all three changes go into what it says
    assert of(f) == {"scale": 1.25, "character": "Another", "keys": {"Beeperz": {"jump": "x", "attack": "o"}, "Neuralz": {"jump": "c"}}}
    assert p.said == "" and p.roles(prof)["x"] == "jump" and aside(f) == {}


def test_a_file_that_can_be_read_and_not_replaced_is_tried_again(f, prof, monkeypatch):
    f.write_bytes(CUT)
    held = Held(monkeypatch, f, reads=False)
    p = Prefs(f)
    p.bind(prof, "jump", "x")
    assert f.read_bytes() == CUT and aside(f) == {} and "not written" in p.said
    held.on = False
    p.look()
    assert of(f)["keys"] == {"Beeperz": {"jump": "x"}} and list(aside(f).values()) == [CUT] and "app.unread-1.json" in p.said


def test_a_folder_in_the_files_place_and_a_place_that_is_none_throw_nothing(tmp_path, prof):
    (tmp_path / "app.json").mkdir()
    (tmp_path / "file").write_text("x", encoding="utf-8")
    for f in (tmp_path / "app.json", tmp_path / "file" / "app.json"):
        p = Prefs(f)
        p.scale = 1.25
        assert p.bind(prof, "jump", "x") == "" and p.scale == 1.25 and p.roles(prof)["x"] == "jump" and "not written" in p.said


# ---- two windows ------------------------------------------------------------------------------------------------------------
def test_the_later_save_of_two_windows_leaves_the_earliers_keys(f, prof):
    a, b = Prefs(f), Prefs(f)
    a.bind(prof, "jump", "x")
    a.bind(profile.load("Neuralz"), "jump", "c")
    b.scale = 1.25
    assert of(f)["keys"] == {"Beeperz": {"jump": "x"}, "Neuralz": {"jump": "c"}}
    told = b.bind(prof, "attack", "x")                                  # the same key in the other window: they change places here as well
    assert "jump" in told and b.of(prof)["attack"] == "x" and b.of(prof)["jump"] == "space" and len(b.roles(prof)) == len(roles(prof))
    assert a.scale == 1.0 and Prefs(f).of(prof) == b.of(prof)


# ---- it is seen -------------------------------------------------------------------------------------------------------------
def test_the_menu_says_it_and_the_whole_of_it_fits(f, tmp_path, monkeypatch):
    f.write_bytes(CUT)
    p = Prefs(f)
    m = Menu(Setup(LINE1, "Beeperz", 1), Lab(tmp_path / "bank" / "work" / "sim"), p)
    m.open()
    assert m.said == p.said and m.warns
    said = [p.said]                                                     # all it can say: damaged, put aside, held at a change, held at the start, one part
    p.scale = 1.25
    said.append(p.said)
    held = Held(monkeypatch, f)
    p.scale = 1.5
    said += [p.said, Prefs(f).said]
    held.on = False
    put(f, {"keys": {"recorded/Beeperz-2026-12-22": 5}})
    held.reads, held.on = False, True
    p = Prefs(f)
    said.append(p.said)
    p.scale = 1.25
    said.append(p.said)
    assert len(set(said)) == 6 and all(str(f) in t for t in said)
    b, seen = B.Board(), []
    real = b.text
    monkeypatch.setattr(b, "text", lambda r, s, *a, **kw: (seen.append(s), real(r, s, *a, **kw)))
    for text in said:
        text = text.replace(str(f), r"F:\dev\maple-corpus\work\sim\app.json")
        seen.clear()
        m.say(text)
        b.image(m)
        assert text in " ".join(seen), text


def test_the_menu_looks_again_when_it_is_opened(f, tmp_path, prof, monkeypatch):
    put(f, HIS)
    held = Held(monkeypatch, f)
    m = Menu(Setup(LINE1, "Beeperz", 1), Lab(tmp_path / "bank" / "work" / "sim"), Prefs(f))
    m.open()
    assert m.warns and "x" not in m.prefs.roles(prof)
    held.on = False
    m.open()
    assert m.said == "" and m.prefs.roles(prof)["x"] == "jump" and of(f) == HIS


def test_what_is_said_of_the_saved_character_is_not_lost_behind_it(f, tmp_path):
    put(f, {"character": "New one", "keys": 5})
    m = Menu(Setup(LINE1, "Beeperz", 1), Lab(tmp_path / "bank" / "work" / "sim"), Prefs(f))
    m.offer(), m.open()
    assert "app.json" in m.said
    m.open()
    assert "New one" in m.said
