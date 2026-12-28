"""The app's experiments, saved settings and own file (PLAN-simulator step 8: neuro/sim/app/lab.py, prefs.py), and an experiment's chart."""
import csv
import json
import time
from pathlib import Path

import pytest
from PIL import Image

from neuro import profile
from neuro.sim import experiment as X
from neuro.sim import measures as M
from neuro.sim.app.lab import Lab
from neuro.sim.app.prefs import Prefs, Refusal, say
from neuro.sim.draw import chart
from neuro.sim.players.keys import roles
from neuro.sim.settings import Character, Factors, Mobs, Player, Settings

REPO = Path(__file__).resolve().parents[1]
HG2 = 10001011


def setting(**kw):
    return Settings(HG2, Character("Neuralz"), seconds=20.0, player=Player("brain", {"buffs": True}), **kw)


def wait(lab, seconds=120.0):
    t = time.monotonic()
    while not (q := lab.look()).over:
        assert time.monotonic() - t < seconds, q
        time.sleep(0.1)
    return q


# ---- experiments ------------------------------------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def two(tmp_path_factory):
    """One of two settings, started here."""
    if X.live_hunt():
        pytest.skip("a live hunt is on")
    lab = Lab(tmp_path_factory.mktemp("bank") / "work" / "sim", workers=2)
    assert lab.start("two", {"A": setting(), "B": setting(mobs=Mobs(Factors(hp=2.0)))}, [1, 2, 3]) is None
    lab.first = lab.look()
    lab.last = wait(lab)
    return lab


def test_an_experiment_of_the_app_is_the_commands_to_the_digit(two, tmp_path, monkeypatch, capsys):
    """Gate (b): the same files given to `neuro sim compare` by hand."""
    assert not two.last.fault and (two.last.done, two.last.of) == (6, 6)
    monkeypatch.setenv("MAPLE_CORPUS", str(tmp_path))
    d = two.root / "two"
    assert X.main(["compare", str(d / "A.json"), str(d / "B.json"), "--seeds", "3", "--workers", "2", "--name", "two"]) == 0
    e = tmp_path / "work" / "sim" / "two"
    assert (d / "table.csv").read_bytes() == (e / "table.csv").read_bytes()
    row = lambda f: sorted(({k: v for k, v in json.loads(x).items() if k != "cpu"} for x in (f / "runs.jsonl").read_text(encoding="utf-8").splitlines()), key=lambda r: (r["setting"], r["seed"]))  # noqa: E731
    assert row(d) == row(e) and len(row(d)) == 6
    q = two.read("two")
    out = capsys.readouterr().out
    assert all(x in out for x in X.lines(q.head, q.body)) and all(t in out for t, _ in q.notes)


def test_what_it_is_started_with_is_a_command_anybody_can_type(two):
    c = two.command("two")
    assert c[:4] == ["-m", "neuro", "sim", "compare"] and c[c.index("--seeds") + 1] == "1-3" and c[c.index("--name") + 1] == "two" and "--beside-a-hunt" not in c


def test_the_progress_is_the_number_of_runs_there(two):
    assert (two.first.done, two.first.of, two.first.over) == (0, 6, False) and two.last.over and two.look() == two.last


def test_a_result_is_read_as_the_command_shows_it(two):
    q = two.read("two")
    assert q.whole and q.head[1].startswith("A") and any(r[0] == "EXP an hour" for r in q.body) and any("NOT THE REAL GAME'S: mobs.hp x 2" in t and w for t, w in q.notes)
    e, = [e for e in two.all() if e.name == "two"]
    assert e.done == e.of == 6 and e.changed and "Neuralz" in e.what and "Henesys" in e.what and "two settings" in e.what


def test_a_result_can_be_given_away_in_one_folder(two, tmp_path):
    to = two.export("two", tmp_path / "x")
    assert {p.name for p in to.iterdir()} == {"table.csv", "table.png", "chart.png", "runs.jsonl", "result.json", "settings_A.json", "settings_B.json", "runs.csv"}
    rows = list(csv.DictReader(open(to / "runs.csv", encoding="utf-8", newline="")))
    assert len(rows) == 6 and float(rows[0]["EXP an hour"]) >= 0 and Settings.load(to / "settings_B.json").mobs.every.hp == 2.0


def test_the_same_name_twice_and_two_at_once_are_refused(two):
    assert "another name" in two.start("two", {"A": setting()}, [1])
    for bad in ("", "a/b", "what?", ".x", "x."):
        assert "folder" in two.start(bad, {"A": setting()}, [1])


def test_one_that_is_stopped_goes_on_where_it_was(tmp_path):
    if X.live_hunt():
        pytest.skip("a live hunt is on")
    lab = Lab(tmp_path / "work" / "sim", workers=1)
    assert lab.start("one", {"setting": setting()}, [1, 2, 3, 4]) is None and lab.busy
    assert "One experiment" in lab.start("other", {"setting": setting()}, [1])
    t = time.monotonic()
    while lab.look().done < 1 and time.monotonic() - t < 60:
        time.sleep(0.05)
    lab.stop()
    q = lab.look()
    assert q.over and "stopped" in q.fault and 1 <= q.done < 4 and not lab.busy
    r = lab.read("one")
    assert not r.whole and len(r.rows) == q.done and "chart.png" in {p.name for p in lab.export("one").iterdir()}
    assert lab.go_on("one") is None
    q = wait(lab)
    assert not q.fault and q.done == 4 and lab.read("one").whole and len({x["seed"] for x in lab.read("one").rows}) == 4


def test_one_whose_code_was_changed_since_does_not_go_on_and_says_so(tmp_path, monkeypatch):
    """Of the same commit, and the runs that are there stay."""
    if X.live_hunt():
        pytest.skip("a live hunt is on")
    lab = Lab(tmp_path / "work" / "sim")
    d = lab.root / "one"
    d.mkdir(parents=True)
    setting().save(d / "setting.json")
    (d / "asked.json").write_text(json.dumps({"files": ["setting.json"], "seeds": [1, 2], "workers": 1, "beside": False, "keep": False}), encoding="utf-8")
    monkeypatch.setattr(X, "play", lambda jobs, done, *a, **k: done("setting", {"seed": 1, "error": None}))
    X.experiment({"setting": Settings.load(d / "setting.json")}, [1, 2], d, look=lambda: None)
    q = json.loads((d / "result.json").read_text(encoding="utf-8"))
    (d / "result.json").write_text(json.dumps({**q, "code": "another"}), encoding="utf-8")
    was = files(d)
    assert lab.go_on("one") is None
    g = wait(lab)
    assert g.over and g.done == 1 and "without a commit" in g.fault and "another --name" in g.fault and files(d) == was


def test_what_the_command_refuses_is_said_and_nothing_stays(tmp_path):
    lab = Lab(tmp_path / "work" / "sim")
    s = setting()
    s.player.options = {"no such": 1}
    assert lab.start("bad", {"setting": s}, [1]) is None
    q = wait(lab)
    assert q.over and "no such" in q.fault and not (lab.root / "bad").exists() and lab.all() == []


def refused():
    """Settings the command refuses: it ends before its first run, as beside a live hunt."""
    s = setting()
    s.player.options = {"no such": 1}
    return s


def files(d):
    return {str(p.relative_to(d)): p.read_bytes() for p in d.rglob("*") if p.is_file()}


@pytest.mark.parametrize("name, file", [("characters", "New one.json"), ("Characters", "New one.json"), ("play", "20261228_run.jsonl"), ("notes", "mine.txt"), ("notes", "asked.json")])
def test_an_experiment_never_takes_a_folder_that_is_there(tmp_path, name, file):
    """What the user made lies under the same root, and a start that failed cleans up."""
    lab = Lab(tmp_path / "work" / "sim")
    lab.keep_character("New one", Character("Beeperz"))
    f = lab.root / name / file
    if not f.exists():
        f.parent.mkdir()
        f.write_text("the user's", encoding="utf-8")
    was = files(lab.root)
    why = lab.start(name, {"setting": refused()}, [1])
    if why is None:
        wait(lab)
    assert files(lab.root) == was
    assert "another name" in why and not lab.busy


@pytest.mark.parametrize("name", ["characters", "SETUPS", "play", "films", "exports", "exam", "app.json", "App.unread-1.json"])
def test_the_apps_own_names_are_no_experiments_before_they_are_there_either(tmp_path, name):
    lab = Lab(tmp_path / "work" / "sim")
    assert "another name" in lab.start(name, {"setting": refused()}, [1]) and not lab.busy and not lab.root.exists()


def test_a_start_that_was_stopped_before_it_began_can_be_made_again_and_its_clean_up_leaves_what_is_not_its_own(tmp_path):
    lab = Lab(tmp_path / "work" / "sim")
    d = lab.root / "one"
    assert lab.start("one", {"A": refused(), "B": refused()}, [1]) is None
    lab.stop()
    assert lab.look().over and set(files(d)) == {"A.json", "B.json", "asked.json"}
    assert lab.go_on("one") is None and "no such" in wait(lab).fault and set(files(d)) == {"A.json", "B.json", "asked.json"}       # (going on made none of it)
    assert lab.start("one", {"setting": refused()}, [1]) is None and set(files(d)) == {"setting.json", "asked.json"}
    assert "no such" in wait(lab).fault and not d.exists()
    assert lab.start("one", {"setting": refused()}, [1]) is None                                                                   # (the name is free again)
    (d / "mine.txt").write_text("the user's", encoding="utf-8")
    assert "no such" in wait(lab).fault and set(files(d)) == {"mine.txt"}
    assert "another name" in lab.start("one", {"setting": refused()}, [1])


def test_settings_are_kept_under_a_name_and_the_command_reads_them(tmp_path):
    lab = Lab(tmp_path / "work" / "sim")
    s = setting(fill=13)
    assert lab.kept() == [] and lab.keep("twice the mobs", s) is None and lab.kept() == ["twice the mobs"] and lab.of("twice the mobs") == s
    assert "folder" in lab.keep("a:b", s)
    lab.forget("twice the mobs")
    assert lab.kept() == []


def test_a_character_is_kept_under_a_name_and_a_broken_file_is_a_sentence(tmp_path):
    from neuro.sim.settings import Character
    lab, c = Lab(tmp_path / "work" / "sim"), Character("Beeperz", {"level": 35, "stars": [["Subi Throwing Stars", 500]]}, ["Haste"], 7)
    assert lab.characters() == [] and lab.keep_character("New one", c) is None and lab.characters() == ["New one"] and Lab(lab.root).character("New one") == c and lab.kept() == []
    assert "cannot be" in lab.keep_character("a:b", c) and [f.name for f in (lab.root / "characters").iterdir()] == ["New one.json"]
    (lab.root / "characters" / "New one.json").write_text("{", encoding="utf-8")
    with pytest.raises(ValueError, match="broken"):
        lab.character("New one")
    lab.forget_character("New one")
    with pytest.raises(ValueError, match="gone"):
        lab.character("New one")


@pytest.mark.parametrize("what", ["settings", "a character"])
def test_what_was_kept_stays_whole_when_writing_over_it_breaks_off(tmp_path, monkeypatch, what):
    lab = Lab(tmp_path / "work" / "sim")
    if what == "settings":
        keep, there, of, old, new = lab.keep, lab.kept, lab.of, setting(fill=13), setting(fill=14)
    else:
        keep, there, of, old, new = lab.keep_character, lab.characters, lab.character, Character("Beeperz", {"level": 35}), Character("Beeperz", {"level": 36})
    assert keep("It", old) is None

    def full(self, text, **kw):
        with open(self, "w", encoding="utf-8") as f:
            f.write(text[:len(text) // 2])
        raise OSError(28, "No space left on device")
    with monkeypatch.context() as mp:
        mp.setattr(Path, "write_text", full)
        assert "'It' could not be written: " in keep("It", new)
        assert "'New' could not be written: " in keep("New", new)
    assert there() == ["It"] and of("It") == old                        # (what is left of the new ones is not listed)
    assert keep("It", new) is None and there() == ["It"] and of("It") == new


def test_the_character_chosen_last_is_kept_beside_the_keys(tmp_path):
    p = Prefs(tmp_path / "app.json")
    assert p.character == ""
    p.character, p.scale = "New one", 1.25
    assert (Prefs(p.file).character, Prefs(p.file).scale) == ("New one", 1.25)
    p.file.write_text('{"character": [1]}', encoding="utf-8")
    assert Prefs(p.file).character == "" and Prefs(p.file).said == ""


# ---- the chart --------------------------------------------------------------------------------------------------------------
def test_a_chart_is_drawn_of_one_setting_of_two_and_of_nothing_yet(tmp_path):
    fig = {k: 1.0 for k in M.FIGURES}
    rows = [{"setting": n, "seed": s, "error": None, "figures": {**fig, "kills an hour": 100.0 * (s + (n == "B"))}, "by": {}} for s in (1, 2, 3) for n in "AB"]
    size = {}
    for names, r in ((["A"], [q for q in rows if q["setting"] == "A"]), (["A", "B"], rows), (["A", "B"], [])):
        chart.save(tmp_path / "c.png", "x", [("a note " * 60, True)], r, X.table(r, names), names, M.FIGURES)
        with Image.open(tmp_path / "c.png") as im:
            assert im.width == chart.WIDE
            size[len(names), len(r)] = im.height
    assert size[1, 3] < size[2, 0] < size[2, 6]


def test_the_marks_of_an_axis_are_round():
    assert chart.ticks(757, 1010) == [800, 900, 1000] and chart.ticks(-60, 60, 6) == [-60, -40, -20, 0, 20, 40, 60] and chart.ticks(3, 3) == [3]


# ---- the app's own file -----------------------------------------------------------------------------------------------------
def test_a_key_is_changed_in_here_alone_and_two_actions_change_places(tmp_path):
    f, prof = tmp_path / "sim" / "app.json", profile.load("Beeperz")
    was = (REPO / "profiles/Beeperz.toml").read_bytes()
    p = Prefs(f)
    assert p.roles(prof) == roles(prof) and not f.exists()
    assert p.bind(prof, "jump", "x") == "" and Prefs(f).roles(prof)["x"] == "jump" and "shift" not in p.roles(prof)
    told = p.bind(prof, "attack", "x")
    assert "jump" in told and p.of(prof)["attack"] == "x" and p.of(prof)["jump"] == "space" and len(p.roles(prof)) == len(roles(prof))
    assert isinstance(p.bind(prof, "attack", "esc"), Refusal) and p.of(prof)["attack"] == "x"
    p.undo(prof, "attack"), p.undo(prof, "jump")
    assert p.roles(prof) == roles(prof) and p.keys == {} and (REPO / "profiles/Beeperz.toml").read_bytes() == was
    assert say("buff:Haste") == "Haste" and say("mp:2") == "MP potion 2" and "Lucky Seven" in say("attack", prof)


def test_the_keys_of_one_character_are_not_anothers(tmp_path):
    p = Prefs(tmp_path / "app.json")
    p.bind(profile.load("Beeperz"), "jump", "x")
    assert p.roles(profile.load("Neuralz")) == roles(profile.load("Neuralz")) and p.roles(profile.load("recorded/Beeperz-2026-12-22"))["x"] == "jump"


def test_a_file_that_cannot_be_read_is_said_and_the_characters_keys_count(tmp_path):
    f = tmp_path / "app.json"
    f.write_text("{ no", encoding="utf-8")
    p = Prefs(f)
    assert "could not be read" in p.said and p.scale == 1.0
    p.scale = 1.25
    assert Prefs(f).scale == 1.25 and Prefs(f).said == ""
    f.write_text('{"scale": 7, "keys": {"Beeperz": {"jump": "no key"}}}', encoding="utf-8")
    assert Prefs(f).scale == 1.0 and Prefs(f).roles(profile.load("Beeperz")) == roles(profile.load("Beeperz"))


def test_a_line_half_written_when_it_was_stopped_is_taken_away(tmp_path, monkeypatch):
    import subprocess
    import sys
    lab = Lab(tmp_path / "work" / "sim")
    d = lab.root / "one"
    d.mkdir(parents=True)
    (d / "asked.json").write_text('{"files": ["a"], "seeds": [1, 2]}', encoding="utf-8")
    (d / "runs.jsonl").write_bytes(b'{"seed": 1}\n{"seed": 2, "fig')
    lab.p, lab.name = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"]), "one"
    lab.stop()
    assert (d / "runs.jsonl").read_bytes() == b'{"seed": 1}\n' and lab.look().done == 1 and "stopped" in lab.look().fault


def test_each_setting_has_its_own_dots_in_the_chart(tmp_path):
    fig = {k: 1.0 for k in M.FIGURES}
    rows = [{"setting": n, "seed": s, "error": None, "figures": {**fig, "EXP an hour": 100.0 * s + 5000 * (n == "B")}, "by": {}} for s in (1, 2, 3) for n in "AB"]
    chart.save(tmp_path / "c.png", "x", [], rows, X.table(rows, ["A", "B"]), ["A", "B"], M.FIGURES)
    with Image.open(tmp_path / "c.png") as im:
        px = im.convert("RGB").crop((510, 60, 980, 180))
        at = {c: [x for x in range(px.width) for y in range(px.height) if px.getpixel((x, y)) == c] for c in chart.SIDES}
    assert at[chart.SIDES[0]] and at[chart.SIDES[1]] and max(at[chart.SIDES[0]]) + 100 < min(at[chart.SIDES[1]])


def test_a_run_written_while_the_runs_are_counted_counts_once(tmp_path, monkeypatch):
    """A worker's line that comes between the look at the file's size and the reading of it."""
    lab = Lab(tmp_path / "work" / "sim", workers=2)
    f = lab.root / "one" / "runs.jsonl"
    f.parent.mkdir(parents=True)
    f.write_bytes(b"1\n2\n")
    was = Path.stat

    def late(self, **kw):
        q = was(self, **kw)
        if self == f:
            with open(f, "ab") as o:
                o.write(b"3\n")
        return q
    monkeypatch.setattr(Path, "stat", late)
    lab._done("one")
    monkeypatch.undo()
    assert lab._done("one") == 3
