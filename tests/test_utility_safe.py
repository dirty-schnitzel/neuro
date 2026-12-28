"""brain/utility/safe.py (PLAN-utility B10, step 5): where a rest is safe, from a map's own floors, ropes, spawn points and mob
bodies. On every map of the client with mobs its answer is the measured prototype's (tests/fixtures/safe_places.json, made by
`tools/brain/rest_s_rule.py fixture`): that guards the code, not the rule. The rule's own rows are on small made-up maps."""
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import pytest

from neuro.brain.utility import safe
from neuro.config import Config
from neuro.track import facts as F
from neuro.track.graph import Graph

ROOT = Path(__file__).resolve().parents[1]
MCW = ROOT / "assets" / "mcw"
CFG = Config().utility
WORKERS = 4


def fh(i, x1, y1, x2, y2, prev=0, nxt=0):
    return {"id": i, "x1": x1, "y1": y1, "x2": x2, "y2": y2, "prev": prev, "next": nxt}


def made(footholds, ropes=(), mobs=()):
    return Graph({"id": 1, "name": "made", "footholds": {str(f["id"]): f for f in footholds},
                  "ladderRopes": [{"x": x, "y1": a, "y2": b} for x, a, b in ropes],
                  "mobs": [{"id": k, "x": x, "y": y, "footholdId": f} for k, x, y, f in mobs],
                  "vrBounds": {"left": -500, "right": 1500, "top": -500, "bottom": 900}}, edges=False)


def kinds(**more):
    """The facts of kind 7: a walker 60 wide and 40 high; `more` changes them."""
    f = F.base(Config())
    for k, v in {"walks": True, "jump": False, "fly": False, "walk_box": [30, 40, 0], "hop_box": None, **more}.items():
        f.put(f"mob.7.{k}", v, "", "test")
    return f


def of_map(map_id):
    """{"safe" / "hop": {node: pieces}} of a map, as the fixture has it."""
    g = Graph.for_map(int(map_id), MCW, edges=False)
    f = F.base(Config())
    for k in {int(k) for k in g.spawn_kind}:
        info = json.loads((MCW / "mobs" / str(k) / "mob.json").read_text(encoding="utf-8"))
        for name in ("jump", "fly"):                    # (track/kinds.py's own)
            f.put(f"mob.{k}.{name}", bool(info["frames"].get(name)), "", "mob.json")
        F.add_bodies(f, k, info)
    out = {"safe": {}, "hop": {}}
    for p in safe.places(g, f, CFG):
        out[p.kind].setdefault(str(p.node), []).append([round(p.lo, 2), round(p.hi, 2)])
    return map_id, out


def test_every_map_of_the_client_gives_the_measured_rules_places():
    want = json.loads((ROOT / "tests" / "fixtures" / "safe_places.json").read_text(encoding="utf-8"))
    assert len(want) == 243
    with ProcessPoolExecutor(WORKERS) as pool:
        got = dict(pool.map(of_map, want, chunksize=16))
    wrong = {m: (got[m], {k: want[m][k] for k in got[m]}) for m in want if got[m] != {k: want[m][k] for k in ("safe", "hop")}}
    assert not wrong, f"{len(wrong)} maps differ: {list(wrong.items())[:2]}"
    # ... and the user's word on Transfer Area ("has none"): what its verdict says of the places a portal leads to
    count = lambda v: sum(m["verdict"] == v for m in want.values())            # noqa: E731
    assert (count("rope"), count("platform"), count("neither")) == (211, 5, 27)
    assert want["10003062"]["verdict"] == "neither"


# ---- the rule's own rows ---------------------------------------------------------------------------------------------
TWO = [fh(1, 0, 300, 800, 300), fh(2, 0, 0, 800, 0)]             # the ground, a platform 300 px over it


def test_a_rope_is_safe_under_the_platforms_bodies_and_over_the_walkers():
    g = made(TWO, ropes=[(400, 0, 260)], mobs=[(7, 100, 300, 1), (7, 100, 0, 2)])
    (p,) = safe.places(g, kinds(), CFG)
    assert (p.kind, p.node, p.x, p.top) == ("safe", -1, 400.0, 0.0)
    # our body's 55 px + 5 under the platform's mobs' feet; the ground's walkers' 40 px + 5 over their floor
    assert (p.lo, p.hi) == (60.0, 255.0)


def test_what_a_hop_reaches_is_no_safe_place_but_one_only_a_hop_reaches():
    f = kinds(jump=True, hop_box=[30, 45, 0])
    long = safe.places(made(TWO, ropes=[(400, 0, 260)], mobs=[(7, 100, 300, 1), (7, 100, 0, 2)]), f, CFG)
    assert [(p.kind, p.lo, p.hi) for p in long] == [("safe", 60.0, 300.0 - 78 - 45 - 5)]
    short = [fh(1, 0, 190, 800, 190), fh(2, 0, 0, 800, 0)]
    g = made(short, ropes=[(400, 0, 150)], mobs=[(7, 100, 190, 1), (7, 100, 0, 2)])
    assert [(p.kind, p.lo, p.hi) for p in safe.places(g, f, CFG)] == [("hop", 60.0, 145.0)]


def test_a_piece_shorter_than_the_least_is_no_place():
    g = made([fh(1, 0, 120, 800, 120), fh(2, 0, 0, 800, 0)], ropes=[(400, 0, 100)], mobs=[(7, 100, 120, 1), (7, 100, 0, 2)])
    assert CFG.rest_rope_px == 20 and safe.places(g, kinds(), CFG) == []        # 60 to 75


def test_a_platform_with_no_mob_of_its_own_is_safe_out_of_their_reach():
    g = made(TWO, mobs=[(7, 100, 300, 1)])
    (p,) = safe.places(g, kinds(), CFG)
    assert (p.kind, p.node, p.lo, p.hi, p.top) == ("safe", 2, 0.0, 800.0, None)
    low = made([fh(1, 0, 300, 800, 300), fh(2, 0, 240, 800, 240)], mobs=[(7, 100, 300, 1)])
    assert [p.node for p in safe.places(low, kinds(), CFG)] == [2]              # a walker's 40 px do not reach it
    assert safe.places(low, kinds(jump=True, hop_box=[30, 40, 0]), CFG) == []   # ... and a hopping kind stands on it


def test_no_place_on_a_map_with_flying_mobs():
    f = kinds(fly=True, walks=False)
    assert safe.places(made(TWO, ropes=[(400, 0, 260)], mobs=[(7, 100, 300, 1)]), f, CFG) == []


def test_a_kind_that_cannot_move_stays_where_it_spawns():
    f = kinds(walks=False)
    got = safe.places(made([fh(1, 0, 300, 800, 300)], ropes=[(100, 100, 280), (400, 100, 280)], mobs=[(7, 100, 300, 1)]), f, CFG)
    assert [(p.node, p.hi) for p in got if p.node == -1] == [(-1, 255.0)] and [(p.node, p.hi) for p in got if p.node == -2] == [(-2, 280.0)]


def test_a_map_without_mobs_or_ropes_does_not_stop_it():
    assert safe.places(made(TWO), kinds(), CFG) and all(p.kind == "safe" for p in safe.places(made(TWO), kinds(), CFG))
    assert safe.places(SimpleNamespace(ids=[], platforms={}, rope_x=[]), kinds(), CFG) == []


def test_the_bodies_are_facts_with_their_source():
    f = F.base(Config())
    F.add_bodies(f, 7, {"frames": {"stand": [{"lt": [-20, -36], "rb": [11, -4]}], "move": [{"lt": [-10, -50], "rb": [31, 0]}],
                                   "jump": [{"lt": [-12, -60], "rb": [12, -6]}]}})
    assert f["mob.7.walk_box"] == [31, 50, 0] and f["mob.7.hop_box"] == [12, 60, 6] and f["mob.7.walks"] is True
    assert "mob.json" in f.fact("mob.7.walk_box").source


@pytest.mark.parametrize("map_id, safe_ropes, hops", [(10003061, {-7, -8}, {-1, -3, -5, -13}), (10001011, {-2, -3, -4, -5, -8}, set())])
def test_the_two_maps_of_the_live_runs(map_id, safe_ropes, hops):
    _, got = of_map(map_id)
    assert {int(n) for n in got["safe"] if int(n) < 0} == safe_ropes and {int(n) for n in got["hop"]} == hops
