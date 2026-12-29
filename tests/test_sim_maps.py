"""What the menu offers (PLAN-simulator step 8, neuro/sim/maps.py): every map with a scene, each with what the simulator does not do on it, and every character with why one cannot be
played."""
import json
from pathlib import Path

from neuro.sim import maps as M
from neuro.sim.draw import build

REPO = Path(__file__).resolve().parents[1]
HG2, LINE1, ANT4 = 10001011, 10003061, 10005063
SCENES = {int(p.name) for p in (REPO / "assets/scene").iterdir() if p.name.isdigit()}


def words(m):
    return {g.word for g in M.about(m).gaps}


def test_every_map_with_a_scene_is_offered_once():
    got = M.maps()
    assert set(got) == SCENES and len(got) == len(SCENES) > 240 and got[:3] == [LINE1, ANT4, HG2]


def test_a_map_is_found_by_a_part_of_its_name_its_street_its_id_or_a_mob_on_it():
    assert M.find("ant tunnel iv") == [ANT4] and M.find(str(HG2)) == [HG2] and M.find("1> line")[0] == LINE1               # (every word of it, in any order)
    assert HG2 in M.find("orange mushroom") and ANT4 not in M.find("orange mushroom")
    assert len(M.find("subway")) > 5 and M.find("no such place") == [] and M.find("") == M.maps()


def test_a_map_says_what_is_on_it():
    a = M.about(HG2)
    assert (a.name, a.street, a.fill) == ("Henesys Hunting Ground II", "Victoria Road", 15) and list(a.fills) == [15, 13, 12]
    assert len(a.mobs) == 7 and all(q.level and q.hp and q.points for q in a.mobs) and sum(q.points for q in a.mobs) == a.points
    assert [q.level for q in a.mobs] == sorted(q.level for q in a.mobs)


def test_what_the_simulator_does_not_do_is_read_off_the_clients_files():
    for m in (HG2, LINE1):
        assert not words(m) & {"flying", "attacks", "timed", "comes at us", "event"}, M.about(m).gaps
    mob = {k: json.loads((REPO / "assets/mcw/mobs" / str(k) / "mob.json").read_text(encoding="utf-8")) for m in SCENES for k in M._map(m)["kinds"]}
    flying = {k for k, q in mob.items() if "fly" in q["frames"]}
    attacks = {k for k, q in mob.items() if any(a.startswith(("attack", "skill")) for a in q["frames"]) or q["info"].get("attack") or q["info"].get("skill")}
    timed = {m for m in SCENES if any(s.get("mobTime") for s in json.loads((REPO / f"assets/mcw/maps/{m}/map.json").read_text(encoding="utf-8"))["mobs"])}
    assert len(flying) == 11 and len(attacks) >= 26 and len(timed) == 65
    for m in SCENES:
        k, w = set(M._map(m)["kinds"]), words(m)
        assert ("flying" in w, "attacks" in w, "timed" in w) == (bool(k & flying), bool(k & attacks), m in timed), m


def test_a_gap_names_the_mobs_it_is_about_and_is_a_sentence():
    for m in SCENES:
        for g in M.about(m).gaps:
            assert g.text[0].isupper() and g.text.endswith(".") and len(g.word) < 16 and len(g.text) < 260, g
    q = next(m for m in SCENES if "attacks" in words(m) and "Lupin" in [k.name for k in M.about(m).mobs])
    assert "Lupin" in next(g.text for g in M.about(q).gaps if g.word == "attacks")


def test_scenery_drawn_still_or_plain_is_marked():
    """Backgrounds of types 5 to 7, animated and added ones (draw/art.py draws them all as one that stands)."""
    n = {}
    for m in SCENES:
        s = json.loads((REPO / f"assets/scene/{m}/scene.json").read_text(encoding="utf-8"))["backs"]
        want = any(b["type"] >= 5 or b["kind"] == "ani" or b["blend"] for b in s)
        assert ("scenery" in words(m)) == want, m
        n[want] = n.get(want, 0) + 1
    assert n[True] == 33


def test_a_map_the_game_treats_in_its_own_way_says_so():
    assert "event" in words(10003102) and "speed limit" in words(10002043) and "60" in next(g.text for g in M.about(80004100).gaps if g.word == "capacity")


def test_every_character_is_offered_and_the_ones_that_cannot_be_played_say_why():
    got = M.characters()
    assert got[:3] == ["Beeperz", "Neuralz", "JenkinsJob2"] and len(got) == len({p for p in (REPO / "profiles").rglob("*.toml")})
    assert all(M.why_not(q) is None for q in got[:3]) and "recorded/Beeperz-2026-12-10" in got
    assert "only star throwers" in M.why_not("JenkinsJob") and "NOT FOUND" in M.why_not("recorded/JenkinsJob2-2026-12-11")
    assert "looks" in M.no_picture("recorded/Neuralz-2026-12-19") and M.no_picture("Neuralz") is None


def test_the_names_need_no_map_file(monkeypatch):
    """A list of all maps and a search open at once: only the manifest is read."""
    M._map.cache_clear()
    monkeypatch.setattr(M, "_map", lambda m: 1 / 0)
    assert len(M.find("a")) > 100 and M.name(HG2) == "Henesys Hunting Ground II"


def test_have_says_whether_the_pictures_are_there():
    assert build.have(HG2) and not build.have(1)


def test_a_map_whose_file_has_no_edges_for_the_camera_takes_its_floors():
    """docs/game_rules.md J: two of the offered maps."""
    from neuro.sim.look import Eye
    from neuro.sim.settings import Character, Settings
    from neuro.sim.world import World, map_of
    bare = [m for m in SCENES if "vrBounds" not in json.loads((REPO / f"assets/mcw/maps/{m}/map.json").read_text(encoding="utf-8"))]
    assert len(bare) == 2
    for m in bare:
        fh = json.loads((REPO / f"assets/mcw/maps/{m}/map.json").read_text(encoding="utf-8"))["footholds"]
        xs, ys = ([v[k] for v in (fh.values() if isinstance(fh, dict) else fh) for k in q] for q in (("x1", "x2"), ("y1", "y2")))
        assert map_of(m).graph.bounds == {"left": min(xs) + 25, "right": max(xs) - 25, "top": min(ys) - 300, "bottom": max(ys) + 100}
        e = Eye(World(Settings(m, Character("Neuralz"))))
        e.run(1.0)
        assert min(xs) <= e.corner()[0] <= max(xs)
    assert map_of(HG2).graph.bounds["left"] == json.loads((REPO / f"assets/mcw/maps/{HG2}/map.json").read_text(encoding="utf-8"))["vrBounds"]["left"]


def test_a_map_narrower_than_the_window_stands_in_its_middle():
    """docs/game_rules.md J: Dungeon, Southern Forest III on footage (2026-11-19): 283 px left of its edge in 12 of 12 frames, wherever he stood."""
    from neuro.sim.draw.art import Art
    from neuro.sim.look import Eye
    from neuro.sim.settings import Character, Settings
    from neuro.sim.world import World
    e = Eye(World(Settings(10002033, Character("Neuralz"))))
    assert e.w.map.graph.bounds["left"] == -360 and e.corner()[0] == -643
    e.key(0.5, "right", True), e.run(3.0)
    assert e.corner()[0] == -643 and e.w.body.x > -300
    a = Art(e.w)
    cmds = a.scenery((-643, int(e.corner()[1])), 1.0)
    assert any(c[0] == "p" and c[2] <= 0 for c in cmds)
    w = World(Settings(LINE1, Character("Neuralz")))
    assert Eye(w).camera.lo[0] == w.map.graph.bounds["left"]            # (a wide one ends at its edge)
