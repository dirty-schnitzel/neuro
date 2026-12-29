"""A run as a video (PLAN-simulator step 9, neuro/sim/draw/film.py; the app's page: app/films.py, app/menu.py): the same run, true pictures at any speed, the file, what is refused in words."""
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import numpy as np
import pytest
from PySide6.QtGui import QFontMetrics
from PySide6.QtWidgets import QApplication

from neuro.sim import experiment as X
from neuro.sim.draw import build
from neuro.sim.settings import Character, Factors, Mobs, Player, Settings

REPO = Path(__file__).resolve().parents[1]
HG2, LINE1 = 10001011, 10003061
if not all(build.have(m) for m in (HG2, LINE1)):
    pytest.skip("assets/look is not built (python -m neuro assets look)", allow_module_level=True)
from neuro.sim.app import session as S
from neuro.sim.app.films import Films, Wish
from neuro.sim.app.lab import Lab
from neuro.sim.app.menu import Menu
from neuro.sim.app.prefs import Prefs
from neuro.sim.app.setup import Setup
from neuro.sim.app.window import Window
from neuro.sim.draw import film as F
from neuro.sim.draw.paint import MARK, bgr, font
from neuro.sim.run import Run

QT = QApplication.instance() or QApplication([])


def quiet(*_):
    return None


def setting(seconds=20.0, seed=3, **kw):
    return Settings(HG2, Character("Neuralz"), seconds=seconds, seed=seed, player=Player("brain", {"buffs": True}), **kw)


def played(folder, seconds=8.0, close=True):
    """A play by hand on Line 1, with a throw, a jump, a rope's key and a pause."""
    s = S.Session(S.settings_of(LINE1, "Beeperz", 3), folder)
    ks = [(0.51234567891, "right", 1), (1.3, "space", 1), (3.7, "space", 0), (4.0, "1", 1), (4.1, "1", 0), (5.0, "shift", 1), (5.02, "space", 1), (5.1, "shift", 0), (6.9, "space", 0), (7.1, "right", 0)]
    for i in range(1, round(seconds * 60) + 1):
        while ks and ks[0][0] <= i / 60:
            t, k, d = ks.pop(0)
            s.press(t, k, bool(d))
        s.picture(i / 60)
    s.close() if close else None
    return s


@pytest.fixture(scope="module")
def play(tmp_path_factory):
    return played(tmp_path_factory.mktemp("play")).file


@pytest.fixture(scope="module")
def kept(tmp_path_factory):
    """A run's folder; its settings say longer than it was played."""
    r = Run(setting(300.0))
    r.film = []
    d = r.run(12.0).save(tmp_path_factory.mktemp("kept") / "a run")
    r.close()
    return d


def edit(folder, to, **mark):
    """The run's folder once more, its mark changed."""
    to.mkdir()
    for f in folder.iterdir():
        (to / f.name).write_bytes(f.read_bytes())
    m = json.loads((to / "simulated.json").read_text(encoding="utf-8"))
    (to / "simulated.json").write_text(json.dumps({**m, **mark}), encoding="utf-8")
    return to


def probe(f, *more):
    r = subprocess.run(["ffprobe", "-v", "error", *more, "-show_entries", "stream=codec_name,pix_fmt,width,height,r_frame_rate,nb_read_frames,color_space,color_range:format=duration:format_tags", "-of", "json",
                        str(f)], capture_output=True, text=True, check=True)
    q = json.loads(r.stdout)
    return q["streams"][0], q["format"]


# ---- the same run -----------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("speed", [0.25, 1.0, 16.0])
def test_a_kept_run_is_the_same_to_the_last_event_at_any_speed(kept, speed):
    k = F.find(kept)
    assert k.seconds == 12.0 and k.settings.seconds == 300.0
    film = F.Film(k, speed)
    n = sum(1 for _ in film.pictures())
    assert n == film.count == round(12 * 60 / speed)
    said = film.run.finish()
    assert "the same run as the run a run, to the last of its" in said and film.run.digest == k.digest == json.loads((kept / "simulated.json").read_text())["digest"]
    film.run.close()


def test_a_play_from_its_log_is_the_same_to_the_last_event(play):
    k = F.find(play)
    assert k.who == "you" and k.whole and k.seconds == pytest.approx(8.0) and len(k.keys) == 10
    a = F.Again(k)
    for t in F.moments(0.0, k.seconds, 1.0):
        a.to(t)
    assert "the same run" in a.finish() and a.seen == len(k.events) > 20 and any(e[0] == "cast" for e in k.events)


def test_the_bot_watched_in_the_window_is_filmed_from_its_log_too(tmp_path):
    s = S.Session(S.settings_of(HG2, "Neuralz", 4, "the bot"), tmp_path)
    t = 0.0
    while s.w.t < 9.0:
        t = s.w.t + 1 / 15
        s.picture(t)
    s.close()
    k = F.find(s.file)
    a = F.Again(k)
    assert k.who == "the bot" and k.lines and "the same run" in a.finish()


def test_a_play_that_is_still_on_is_filmed_as_far_as_it_goes(tmp_path):
    """Its log has no end yet, and its last line may be half written."""
    s = played(tmp_path, 6.0, close=False)
    file, until = s.so_far()
    s.picture(6.5)
    with open(tmp_path / "cut.jsonl", "wb") as f:
        f.write(file.read_bytes() + b'{"k": [6.2, "sp')
    k = F.find(tmp_path / "cut.jsonl")
    assert until == pytest.approx(6.0) and k.seconds == until and not k.whole
    assert "as far as it goes" in F.Again(k).finish()
    s.close()


def test_a_run_that_does_not_come_out_as_it_was_is_not_filmed(play, kept, tmp_path):
    """A log: at the first event that is another; a kept run, whose digest alone is known: at its end. Nothing is left lying there."""
    q = [json.loads(x) for x in play.read_text(encoding="utf-8").splitlines()]
    q[0]["head"]["settings"]["engine"] = "0ldengine"
    n = [i for i, x in enumerate(q) if x.get("e", [""])[0] == "cast"][1]
    at = q[n]["e"][1]
    q[n]["e"][3] = not q[n]["e"][3]
    log = tmp_path / "old.jsonl"
    log.write_text("".join(json.dumps(x) + "\n" for x in q), encoding="utf-8")
    out = tmp_path / "out" / "x.mp4"
    with pytest.raises(F.Another, match="does not come out again as it was") as e:
        F.make(F.find(log), out, say=quiet, look=quiet)
    assert "NOT FILMED" in str(e.value) and f"at {at:.2f} s" in str(e.value) and "0ldengine" in str(e.value) and "--anew" in str(e.value)
    with pytest.raises(F.Another, match="not the ones that were kept"):
        F.make(F.find(edit(kept, tmp_path / "other", digest="0" * 64)), out, 16.0, say=quiet, look=quiet)
    assert list(out.parent.iterdir()) == []


def test_a_kept_run_that_is_another_is_known_at_its_first_other_event_and_an_experiments_before_a_picture(kept, tmp_path, monkeypatch):
    d = edit(kept, tmp_path / "other")
    q = (d / "events.jsonl").read_text(encoding="utf-8").splitlines()
    n = next(i for i, x in enumerate(q) if x.startswith('["cast"'))
    e = json.loads(q[n])
    e[4] = -e[4]
    q[n] = json.dumps(e)
    (d / "events.jsonl").write_text("\n".join(q) + "\n", encoding="utf-8")
    a = F.Again(F.find(d))
    with pytest.raises(F.Another, match=f"at {e[1]:.2f} s there is now 'cast'"):
        a.finish()
    assert a.w.t < e[1] + 0.2
    k, said = F.find(kept)._replace(events=None, digest="0" * 64, engine="0ld"), []
    monkeypatch.setattr(F, "Film", None)                        # (no picture is begun)
    with pytest.raises(F.Another):
        F.make(k, tmp_path / "x.mp4", say=said.append, look=quiet)
    assert "has changed since" in said[0] and not (tmp_path / "x.mp4").exists()


def test_missing_or_more_events_than_there_were_are_another_run_too(play, tmp_path):
    q = play.read_text(encoding="utf-8").splitlines()
    ev = [i for i, x in enumerate(q) if x.startswith('{"e"')]
    for name, lines in (("less", [x for i, x in enumerate(q) if i != ev[-1]]), ("more", q[:-1] + ['{"e": ["landing", 7.99, 1, 0.0, 0.0, "x"]}', q[-1]])):
        f = tmp_path / f"{name}.jsonl"
        f.write_text("\n".join(lines) + "\n", encoding="utf-8")
        with pytest.raises(F.Another):
            F.Again(F.find(f)).finish()


def test_anew_films_it_all_the_same_and_the_picture_says_so(kept, tmp_path):
    k = F.find(edit(kept, tmp_path / "other", digest="0" * 64))
    r = F.make(k, tmp_path / "x.mp4", 16.0, check=False, say=quiet, look=quiet)
    assert "NOT the run that was kept" in r["checked"]
    plain, anew = (next(iter(F.Film(k, check=c).pictures())).copy() for c in (True, False))
    assert (bgr(plain)[58:74, 8:338] != bgr(anew)[58:74, 8:338]).any()


def test_only_a_part_of_it_is_still_held_against_the_whole(kept, tmp_path):
    with pytest.raises(F.Another):
        F.make(F.find(edit(kept, tmp_path / "other", digest="0" * 64)), tmp_path / "x.mp4", first=2.0, last=3.0, say=quiet, look=quiet)
    r = F.make(F.find(kept), tmp_path / "y.mp4", first=2.0, last=3.0, say=quiet, look=quiet)
    assert r["pictures"] == 60 and "the same run" in r["checked"] and r["events"] == json.loads((kept / "simulated.json").read_text())["events"]


def test_a_run_that_ends_before_its_time_ends_the_film(tmp_path):
    """The bot dies: the film is as long as the run, and says why it ended there."""
    s = setting(60.0, mobs=Mobs(Factors(damage=60.0)), seed=5)
    s.save(tmp_path / "hard.json")
    r = Run(s).run()
    assert r.died is not None and r.seconds < 55
    q = F.make(F.find(tmp_path / "hard.json"), tmp_path / "x.mp4", 4.0, say=quiet, look=quiet)
    assert q["pictures"] == pytest.approx(r.seconds * 15, abs=1) and q["ended"] and q["to"] == pytest.approx(r.seconds)
    assert "The run ended there" in F.told(q, tmp_path / "x.mp4")


# ---- the pictures -----------------------------------------------------------------------------------------------------------
def test_the_moments_are_evenly_apart_and_none_is_left_out():
    for speed, n in ((0.25, 2400), (1.0, 600), (4.0, 150), (16.0, 38)):
        v = F.moments(0.0, 10.0, speed)
        assert len(v) == n and np.allclose(np.diff(v), speed / 60) and v[0] == 0.0 and v[-1] < 10.0 <= v[-1] + speed / 60 + 1e-9
    assert F.moments(41.0, 41.5, 0.25)[0] == 41.0 and len(F.moments(41.0, 41.5, 0.25)) == 120


def test_a_films_picture_is_the_windows_to_the_pixel(tmp_path):
    """The same moments of the same run, one in the window and one before it is encoded; the status line says the window's word in both."""
    w = Window(S.settings_of(HG2, "Neuralz", 3, "the bot"), log=tmp_path, beat=False, lab=Lab(tmp_path / "bank" / "work" / "sim"), prefs=Prefs(tmp_path / "app.json"))
    w.warn, w.said = False, "the bot plays, 1 x (left, right)"
    k = F.Kept(w.s.w.settings, 12.0, "x")
    film, seen = F.Film(k, said=w.said), 0
    for i, q in enumerate(film.pictures()):
        while w.s.w.t < i / 60 - 1e-9:                          # (a picture gives the bot some ms: the world may be behind)
            w.s.picture(i / 60, None, w.said)
        if i % 40 == 0:
            a = bgr(q)
            b = bgr(w.s.picture(None, None, w.said))
            assert (a == b).all(), f"at {i / 60:.2f} s: {(a != b).any(2).sum()} px"
            seen += 1
    assert seen == 18
    w.close()


def test_a_slow_films_pictures_are_the_moments_between(kept):
    """At a quarter: of a stretch where he walks, four different pictures where the window shows one, each the picture of its own moment."""
    k = F.find(kept)
    q = [bgr(x) for x in F.Film(k, 0.25, 3.0, 4.0).pictures()]
    assert len(q) == 240
    other = sum((a != b).any() for a, b in zip(q, q[1:]))
    assert other > 200, other
    whole = [bgr(x) for x in F.Film(k, 1.0, 3.0, 4.0, said=F.word(0.25)).pictures()]
    panel = np.zeros(q[0].shape[:2], bool)
    panel[700:768, 284:1080] = True                             # (the status line is drawn anew ten times a second, whenever that is)
    assert all((q[4 * i][~panel] == whole[i][~panel]).all() for i in range(60))


def test_simulation_and_what_is_changed_stand_in_every_picture(tmp_path):
    s = setting(3.0, mobs=Mobs(Factors(speed=1.5)))
    s.save(tmp_path / "a.json")
    s.mobs.every.speed = 1.0
    s.save(tmp_path / "b.json")
    a, b = (F.Film(F.find(tmp_path / f"{x}.json"), 4.0, results=True) for x in "ab")
    x, y, w, h = MARK
    mark = bgr(a.painter.mark)
    va, vb = ([bgr(q)[:120, :340] for q in f.pictures()] for f in (a, b))
    assert len(va) == 45 + 300 and all((q[y:y + h, x:x + w] == mark).all() for q in va + vb)
    yellow = lambda q: ((q[56:96, 8:338] == (60, 200, 255)).all(2)).sum()                                                   # noqa: E731
    assert min(map(yellow, va)) > 5 and max(map(yellow, vb)) == 0


def test_at_a_high_speed_the_picture_says_how_far_apart_they_are():
    """On a plate of its own, where all of it can be read, and what is changed goes under it."""
    assert F.word(16.0) == "film, 16 x" and F.note(16.0) == "16 x: one moment a picture, 0.27 s apart" and F.note(1.0) == ""
    k = F.Kept(setting(3.0, mobs=Mobs(Factors(speed=1.5))), 3.0, "x")
    a, b = (bgr(next(iter(F.Film(k, v).pictures()))) for v in (1.0, 16.0))
    assert (a[56:76, 8:338] == b[76:96, 8:338]).all() and (b[56:76, 8:338] != b[76:96, 8:338]).any()
    assert QFontMetrics(font(13)).horizontalAdvance(F.note(12.75)) < 322


def test_the_results_at_the_end_are_the_runs_figures(kept, monkeypatch):
    """As `neuro sim run` counts them for the whole run, and on the picture; while it goes on, the ones so far."""
    put = []
    was = F.Plate.put
    monkeypatch.setattr(F.Plate, "put", lambda self, title, figures: (put.append((title, dict(figures))), was(self, title, figures))[1])
    film = F.Film(F.find(kept), 4.0, results=True)
    q = [x.copy() for x in film.pictures()]
    r = Run(Settings.load(kept / "settings.json")).watch().run(12.0)
    assert put[-1] == ("the whole run, 0:12", r.measures()["figures"]) and len(q) == 180 + 300 == film.count
    assert [t for t, _ in put[:-1]] == ["so far, 0:00 of 0:12", "so far, 0:04 of 0:12", "so far, 0:08 of 0:12"]
    assert put[-1][1]["kills an hour"] > 0 and (bgr(q[179]) != bgr(q[180])).any() and (bgr(q[180]) == bgr(q[-1])).all()
    right = lambda x: bgr(x)[:340, 1090:1358]                                                                               # noqa: E731
    assert (right(q[0]) != right(q[100])).any()


# ---- the file ---------------------------------------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def video(kept, tmp_path_factory):
    out = tmp_path_factory.mktemp("films") / "a film.mp4"
    return out, F.make(F.find(kept), out, say=quiet, look=quiet)


def test_the_file_is_what_every_player_plays(video):
    out, r = video
    s, f = probe(out, "-count_frames")
    assert (s["codec_name"], s["pix_fmt"], s["width"], s["height"], s["r_frame_rate"]) == ("h264", "yuv420p", 1366, 768, "60/1")
    assert int(s["nb_read_frames"]) == r["pictures"] == 720 and float(f["duration"]) == pytest.approx(12.0, abs=1e-3)
    assert "SIMULATED, not the game" in f["tags"]["comment"] and f["tags"]["title"].startswith("SIMULATION")
    assert sorted(p.name for p in out.parent.iterdir()) == ["a film.json", "a film.mp4"]


def test_its_colours_are_the_pictures(video, kept):
    """Decoded as a player does it, by what the file says of itself."""
    out, _ = video
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", "6", "-i", str(out), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True)
    got = np.frombuffer(r.stdout, np.uint8).reshape(768, 1366, 3).astype(int)
    q = bgr(next(iter(F.Film(F.find(kept), 1.0, 6.0, 6.1).pictures()))).astype(int)
    grey = np.array([0.0722, 0.7152, 0.2126])
    assert np.abs(got @ grey - q @ grey).mean() < 3
    bar = got[712:724, 420:460].mean((0, 1)) - q[712:724, 420:460].mean((0, 1))                                             # the HP bar: one colour, a strong one
    assert np.abs(bar).max() < 4, bar                           # (read with the other matrix, BT.601: 17)


def test_what_lies_beside_it_says_what_it_is(video, kept):
    out, r = video
    q = json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))
    assert q["simulated"] is True and q["seed"] == 3 and q["speed"] == 1.0 and q["digest"] == F.find(kept).digest and "the same run" in q["checked"]
    assert Settings.from_dict(q["settings"]) == Settings.load(kept / "settings.json") and q["MB a minute"] > 0
    assert "MB a minute" in F.told(q, out) and "720 pictures" in F.told(q, out)


def test_a_film_is_never_filed_as_a_recording(video, tmp_path, monkeypatch):
    """Also alone, renamed, in a folder that looks like a recording's."""
    monkeypatch.syspath_prepend(str(REPO / "tools" / "data"))
    import corpus
    d = tmp_path / "20261227_120000_1"
    d.mkdir()
    (d / "session.json").write_text("{}")
    assert corpus.real(d) == d.resolve()
    (d / "frames_0000.mp4").write_bytes(video[0].read_bytes())
    with pytest.raises(corpus.Problem, match="is SIMULATED, not a recording"):
        corpus.real(d)
    assert corpus.SIMULATED[1] == F.SIMULATED


def test_an_encoder_that_fails_is_said_and_leaves_nothing(kept, tmp_path, monkeypatch):
    was = F.encoder
    monkeypatch.setattr(F, "encoder", lambda *a: ["libx265000" if x == "libx264" else x for x in was(*a)])
    with pytest.raises(F.Cannot, match="ffmpeg could not write the video"):
        F.make(F.find(kept), tmp_path / "x" / "x.mp4", say=quiet, look=quiet)
    assert list((tmp_path / "x").iterdir()) == []
    monkeypatch.setattr(F, "encoder", lambda *a: ["no such program"])
    with pytest.raises(F.Cannot, match="ffmpeg is needed"):
        F.make(F.find(kept), tmp_path / "x" / "x.mp4", say=quiet, look=quiet)


# ---- what is asked for ------------------------------------------------------------------------------------------------------
def test_a_run_of_an_experiment_is_filmed_and_is_the_same(tmp_path):
    X.play([], quiet)
    d = tmp_path / "work" / "sim" / "two"
    d.mkdir(parents=True)
    s = {"A": setting(5.0), "B": setting(5.0, mobs=Mobs(Factors(hp=2.0)))}
    rows = [{"setting": n, **X.one(Settings.from_dict({**q.to_dict(), "seed": k}))} for k in (1, 2) for n, q in s.items()]
    (d / "result.json").write_text(json.dumps({"settings": {n: q.to_dict() for n, q in s.items()}, "seeds": [1, 2, 3], "engine": "e"}), encoding="utf-8")
    (d / "runs.jsonl").write_text("".join(json.dumps(r, default=float) + "\n" for r in rows), encoding="utf-8")
    root = tmp_path / "work" / "sim"
    k = F.find("two", "B", 2, root)
    assert k.settings.mobs.every.hp == 2.0 and k.settings.seed == 2 and "two, B, seed 2" in k.source and "the same run" in F.Again(k).finish()
    assert F.find("two", root=root).settings.seed == 1 and F.find("two", root=root).digest == rows[0]["digest"]
    for (n, q), word in ((("C", 1), "no C"), (("A", 9), "seed 9"), (("A", 3), "not done yet")):
        with pytest.raises(F.Cannot, match=word):
            F.find("two", n, q, root)


def test_what_cannot_be_filmed_is_said_in_words(kept, tmp_path, play):
    you = setting()
    you.player = Player("user")
    you.save(tmp_path / "you.json")
    (tmp_path / "empty").mkdir()
    (tmp_path / "bad.jsonl").write_text('{"p": [1.0]}\n')
    for what, word in (("nothing", "no such file"), (tmp_path / "you.json", "from its log"), (tmp_path / "empty", "neither"), (tmp_path / "bad.jsonl", "no log of a play")):
        with pytest.raises(F.Cannot, match=word):
            F.find(what, root=tmp_path)
    with pytest.raises(F.Cannot, match="chooses? a run of an experiment"):
        F.find(kept, seed=3)
    for kw, word in ((dict(speed=0.2), "0.25 to 16"), (dict(speed=17), "0.25 to 16"), (dict(first=5.0, last=4.0), "s long"), (dict(last=13.0), "is 12 s long")):
        with pytest.raises(F.Cannot, match=word):
            F.Film(F.find(kept), **kw)


def test_beside_a_live_hunt_nothing_starts_and_one_that_begins_makes_it_wait(kept, tmp_path, monkeypatch):
    with pytest.raises(X.HuntOn, match="neuro play is on: no film was begun"):
        F.make(F.find(kept), tmp_path / "x.mp4", say=quiet, look=lambda: "neuro play")
    assert list(tmp_path.iterdir()) == []
    used = []
    was = F.encoder
    monkeypatch.setattr(F, "encoder", lambda out, title, threads, size: (used.append(threads), was(out, title, threads, size))[1])
    F.make(F.find(kept), tmp_path / "x.mp4", 16.0, beside=True, say=quiet, look=lambda: "neuro play")
    F.make(F.find(kept), tmp_path / "y.mp4", 16.0, say=quiet, look=quiet)
    assert used == [2, 4]
    monkeypatch.setattr(X, "LOOK_S", 0.0)
    asked, said = [], []

    def look():
        asked.append(time.monotonic())
        return "neuro play" if 1 < len(asked) < 4 else None
    r = F.make(F.find(kept), tmp_path / "z.mp4", 0.25, say=said.append, look=look)
    assert r["pictures"] == 2880 and any("wait until it is over" in x for x in said) and any("no live hunt any more" in x for x in said) and r["made in s"] > 3


def test_while_it_waits_no_picture_is_made(kept, tmp_path, monkeypatch):
    class Shut(F.Beside):
        def __init__(self, *a):
            super().__init__(*a)
            self.over = True                                    # (nobody asks any more)
            time.sleep(1.2)
            self.open.clear()
            threading.Timer(4.0, self.open.set).start()
    monkeypatch.setattr(F, "Beside", Shut)
    r = F.make(F.find(kept), tmp_path / "x.mp4", 16.0, say=quiet, look=quiet)
    assert r["pictures"] == 45 and 3.8 < r["made in s"] < 12


def test_the_command_films_and_says_what_it_made(kept, tmp_path, monkeypatch, capsys):
    from neuro.sim.app import main
    if X.live_hunt():
        pytest.skip("a live hunt is on")
    monkeypatch.setenv("MAPLE_CORPUS", str(tmp_path))
    assert main(["film", str(kept), "--speed", "16", "--results"]) == 0
    out = capsys.readouterr().out
    f, = (tmp_path / "work" / "sim" / "films").glob("*.mp4")
    assert str(f) in out and "the same run" in out and "each 0.27" not in out and "0.2667 s later (what happens between the two is not seen)" in out and "MB a minute" in out
    assert "Neuralz" in f.name and "16x" in f.name and probe(f)[0]["codec_name"] == "h264"
    assert main(["film", "nobody"]) == 1 and "no such file" in capsys.readouterr().err
    with pytest.raises(SystemExit):
        main(["film", str(kept), "--speed", "20"])
    assert "0.25 to 16" in capsys.readouterr().err


# ---- in the app -------------------------------------------------------------------------------------------------------------
@pytest.fixture
def m(tmp_path):
    q = Menu(Setup(HG2, "Neuralz", 3), Lab(tmp_path / "bank" / "work" / "sim"), Prefs(tmp_path / "app.json"))
    q.playing = q.settings()
    return q


def to(m, text):
    m.key("home")
    for _ in range(100):
        if m.row().text.startswith(text):
            return
        m.key("down")
    raise AssertionError(f"no row {text!r}: {[r.text for r in m.rows()]}")


def wait(films, seconds=90.0):
    t = time.monotonic()
    while not (q := films.look()).over:
        assert time.monotonic() - t < seconds, q
        time.sleep(0.05)
    return q


def test_a_film_is_set_up_and_made_from_the_menu(m, kept):
    if X.live_hunt():
        pytest.skip("a live hunt is on")
    m.go("videos")
    assert m.wish.what == ("menu",) and "seed 3" in " ".join(r.more for r in m.rows())                                      # (no run is on in a menu without its window)
    m.q.field("seconds").put(6.0)
    to(m, "speed"), m.key("right"), m.key("right")
    to(m, "the figures"), m.key("right")
    assert m.wish.speed == 4.0 and m.wish.results
    to(m, "Film it"), m.key("enter")
    assert "Started" in m.said and m.films.busy and any(r.kind == "gauge" for r in m.rows())
    q = wait(m.films)
    assert not q.fault and q.done == q.of == 90 + 300
    f, = m.films.all()
    assert f.file.exists() and "4 x" in f.what and "Neuralz" in f.text
    d = json.loads(f.file.with_suffix(".json").read_text(encoding="utf-8"))
    assert d["settings"]["seconds"] == 6.0 and d["settings"]["again_s"] is None and d["who"] == "the bot"
    m.key("tab"), m.go("videos")
    opened = []
    m.films.open = opened.append
    to(m, f.text), m.key("enter")
    assert opened == [f.file]


def test_a_film_is_stopped_and_nothing_of_it_stays(m, tmp_path):
    if X.live_hunt():
        pytest.skip("a live hunt is on")
    m.q.field("seconds").put(600.0)
    assert m.films.start(Wish(("menu",), speed=0.25), m.q.settings("the bot")) is None
    assert "already" in m.films.start(Wish(("menu",)), m.q.settings("the bot"))
    t = time.monotonic()
    while m.films.look().done < 50:
        assert time.monotonic() - t < 60
        time.sleep(0.05)
    assert list((m.lab.root / "films").glob("*.part.mp4"))
    p = m.films.p
    m.go("videos"), to(m, "Stop it"), m.key("enter")
    assert p.poll() is not None and m.films.look().over and not list((m.lab.root / "films").glob("*.mp4")) and m.films.all() == []


def test_a_live_hunt_is_told_and_asked_about(m, monkeypatch):
    """The command starts nothing; the page says why and offers to film beside it."""
    q = m.films
    q.p, q.wish, q.settings, q._said, q._from = subprocess.Popen([sys.executable, "-c", "import sys; sys.exit(3)"]), Wish(("menu",)), m.q.settings("the bot"), ["neuro play is on: no film was begun"], 0.0
    q.p.wait()
    m.go("videos")
    assert q.look().hunt and "neuro play is on" in " ".join(r.text for r in m.rows())
    asked = []
    monkeypatch.setattr(q, "start", lambda w, s: asked.append(w))
    to(m, "Film beside the live hunt"), m.key("enter")
    assert asked[0].beside and not m.wish.beside                                                                            # (for this film alone)


def test_what_can_be_filmed_is_a_list_and_a_run_of_a_result_goes_there(m, play):
    d = m.lab.root / "play"
    d.mkdir(parents=True)
    (d / play.name).write_bytes(play.read_bytes())
    (d / "broken.jsonl").write_text("{")
    r = m.lab.root / "exp"
    r.mkdir()
    (r / "result.json").write_text(json.dumps({"settings": {"A": setting().to_dict(), "B": setting().to_dict()}, "seeds": [4, 5], "engine": None, "apart": []}), encoding="utf-8")
    (r / "runs.jsonl").write_text(json.dumps({"setting": "A", "seed": 4, "error": None, "seconds": 20.0, "digest": "x", "figures": dict.fromkeys(X.M.FIGURES, 1.0), "by": {}, "fill": 13, "marks": [], "died": None, "stop": None, "fell": None}) + "\n")
    m.go("videos")
    to(m, "what"), m.key("enter")
    v = [q.value for q in m.list.items]
    assert ("menu",) in v and ("play", str(d / play.name)) in v and ("run", "exp", "A") in v and ("run", "exp", "B") in v and len(v) == 4
    assert "Beeperz" in next(q.text for q in m.list.items if q.value[0] == "play") and "0:08" in next(q.more for q in m.list.items if q.value[0] == "play")
    for c in "beeperz":
        m.key(c, c)
    m.key("enter")
    assert m.wish.what == ("play", str(d / play.name)) and m.films.command(m.wish)[3:5] == ["film", str(d / play.name)]
    m.go("results"), m.key("enter")
    assert m.where == ("result", "exp"), m.said
    m.key("v", "v")
    assert m.page == "results" and [i.value for i in m.list.items] == ["A", "B"]                                            # (which of the two is asked)
    m.key("enter")
    assert m.page == "videos" and m.wish.what == ("run", "exp", "A") and m.wish.seed == 4
    to(m, "its seed"), m.key("right")
    c = m.films.command(m.wish)
    assert c[c.index("--seed") + 1] == "5" and c[c.index("--setting") + 1] == "A" and c[4] == str(r)


def test_the_run_that_is_on_is_filmed_up_to_now(tmp_path):
    if X.live_hunt():
        pytest.skip("a live hunt is on")
    w = Window(S.settings_of(LINE1, "Beeperz", 3), log=tmp_path / "play", beat=False, lab=Lab(tmp_path / "bank" / "work" / "sim"), prefs=Prefs(tmp_path / "app.json"))
    w.warn = False
    for i in range(200):
        w.t0 -= 1 / 60
        w.step()
    w.show_menu("videos")
    assert w.menu.wish.what == ("now",)
    w.menu.key("home"), to(w.menu, "speed"), w.menu.key("right"), to(w.menu, "Film it"), w.menu.key("enter")
    assert w.lab is not None and w.menu.films.busy, w.menu.said
    said, t = set(), time.monotonic()
    w.menu.key("esc"), w._chosen("go on")
    while w.menu.films.p is not None and time.monotonic() - t < 60:
        w.t0 -= 0.02
        w.step(), time.sleep(0.02)
        said.add(w.said)
    f, = w.menu.films.all()
    d = json.loads(f.file.with_suffix(".json").read_text(encoding="utf-8"))
    assert d["who"] == "you" and "the same run" in d["checked"] and 3.0 < d["to"] < 6.0 and "film" in " ".join(said) and "the film is ready" in w.s.panel.said[0]
    p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    w.menu.films.p = p
    w.close()
    assert p.poll() is not None                                 # (quitting ends it, as an experiment)


def test_the_page_is_drawn(m):
    from neuro.sim.app.board import Board
    b = Board()
    m.go("videos")
    q = bgr(b.image(m))
    assert b.hit(m, *next((r.center().x(), r.center().y()) for r, w, i in b.hits if (w, i) == ("page", "videos"))) == ("page", "videos")
    m.key("down")
    assert (bgr(b.image(m)) != q).any()


def test_a_film_loads_nothing_that_can_press_a_key(play, tmp_path):
    code = f"""
import sys
from neuro.sim.draw import film
from PySide6.QtGui import QGuiApplication
app = QGuiApplication([])
film.make(film.find(r"{play}"), __import__("pathlib").Path(r"{tmp_path}") / "x.mp4", 16.0, results=True, say=lambda s: None, look=lambda: None)
print("LOADED", *sys.modules)
"""
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO, env={**os.environ, "QT_QPA_PLATFORM": "offscreen"})
    assert r.returncode == 0, r.stderr
    got = set(r.stdout.split("LOADED")[-1].split())
    got -= {"neuro.motor", "neuro.motor.gestures"}              # (the names of gestures, by the figures' floors: tests/test_sim_app.py HIS)
    bad = ("neuro.keyboard", "neuro.leonardo", "neuro.forward", "neuro.motor", "neuro.runtime", "neuro.dash", "serial", "keyboard", "torch", "PySide6.QtOpenGL")
    assert not {x for x in got if any(x == k or x.startswith(k + ".") for k in bad)}
