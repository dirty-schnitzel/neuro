"""What the bot says it believes, as shapes on the picture (neuro/dash/draw.py; PLAN-dashboard D5, step 5): `timings.draw`
of a look - each shape against the tracker's records, the client's files, the map's graph and the brain's own Situation -,
the same list in the look's snapshot, and that a picture of the hunt never ends it. Its wiring in a hunt, in Control and
in an observing look: tests/test_hunt_utility.py, test_card_hunt.py, test_card_live.py."""
import json
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np
import pytest

from neuro.brain.utility.situation import band_depth
from neuro.config import Config
from neuro.dash import draw as D
from neuro.dash.link import look_snapshot, snapshot
from neuro.track.graph import AIR, STAND, Graph
from test_utility_combat import key, rig, see, tap

ASSETS = Path(__file__).resolve().parents[1] / "assets" / "mcw"
PIG, STUMP = 10, 11                              # Ribbon Pig, Dark Stump
CAM = (400.0, 0.0)


def info(kind):
    return json.loads((ASSETS / "mobs" / str(kind) / "mob.json").read_text(encoding="utf-8"))


class Slope:
    """A floor (node 7) level at y 300 from 0 to 900, down to 400 at 1000, level to 2400; a second one (9) above."""
    index = {7: 0, 9: 1}
    left, right = np.array([0.0, 500.0]), np.array([2400.0, 800.0])
    lines = {7: ([0.0, 90.0, 900.0, 1000.0, 2400.0], [300.0, 300.0, 300.0, 400.0, 400.0]), 9: ([500.0, 800.0], [100.0, 100.0])}

    def outline(self, node):
        ln = self.lines.get(int(node))
        return None if ln is None else (np.array(ln[0]), np.array(ln[1]), np.array(ln[0]), *ln)

    def surface_y(self, ids, xs):
        return np.array([np.interp(x, *self.lines[int(i)]) for i, x in zip(ids, xs)])


def a_mob(i, x, y=300.0, kind=STUMP, state="live", pose="stand_0", facing=-1):
    return NS(id=i, kind=kind, x=x, y=y, node=7, state=state, confirmed=state != "tentative",
              seen=state in ("live", "hit", "dying"), hp=None, pose=pose, facing=facing)


def perceiver(mobs=(), graph=None, us=None, registry=None):
    kinds = {k: NS(lt=(-20, -30), rb=(25, 0)) for k in (PIG, STUMP)}
    return NS(kit=NS(mobs={k: info(k) for k in (PIG, STUMP)}, graph=graph or Slope()), parts={},
              mob_tracker=NS(records=list(mobs), kinds=kinds), us=us, registry=registry)


def looked(cam=CAM, t=1.0):
    return NS(scene_cam=cam, t=t)


def a_brain(s, choices=(), fg="combat", way=None, pick=None, approach=None, walk=0):
    return NS(situation=s, log={"fg": fg, "choices": list(choices)}, combat=NS(way=way, pick=pick, approach=approach, walk=walk))


def chose(target, goal="combat"):
    return [{"goal": goal, "chosen": "x", "target": target}]


def rigged(mobs=(), x=600.0, y=300.0, graph=None, t=1.0, **us):
    """(a Situation of ours at (x, y), its registry)."""
    c, look, f = rig(graph=graph or Slope())
    return see(look, t, mobs, x=x, y=y, **us), f


def situation(*a, **k):
    return rigged(*a, **k)[0]


def thrown(f, t=1.0):
    """The attack key pressed at t (the profile's key, as the registry holds it) and let go."""
    return tap(f, t)


# ---- the mobs
@pytest.mark.parametrize("facing", [-1, 1])
def test_a_mobs_box_is_the_clients_box_of_the_pose_it_was_seen_in_at_its_feet(facing):
    f = info(PIG)["frames"]["move"][2]
    (l, t), (r, b) = f["lt"], f["rb"]
    if facing > 0:
        l, r = -r, -l
    got = D.Drawing(perceiver([a_mob(3, 700.0, 310.0, PIG, pose="move_2", facing=facing)])).look(looked())
    assert got["mobs"] == [[3, 300 + l, 310 + t, 300 + r, 310 + b, D.SEEN]]
    assert t < 0 <= b + 5 and r > l


def test_remembered_dying_tentative_and_far_mobs():
    mobs = [a_mob(1, 700.0), a_mob(2, 800.0, state="hidden"), a_mob(3, 900.0, state="dying", pose="die1_0"),
            a_mob(4, 1000.0, state="tentative"), a_mob(5, 300.0), a_mob(6, 1900.0), a_mob(7, 700.0, y=900.0),
            a_mob(8, 760.0, state="hit", pose="hit1_0")]
    got = D.Drawing(perceiver(mobs)).look(looked())["mobs"]
    assert {m[0]: m[5] for m in got} == {1: D.SEEN, 2: D.KEPT, 3: D.DYING, 8: D.SEEN}     # (5, 6, 7: off the picture)


def test_a_pose_the_client_gives_no_box_takes_the_kinds():
    got = D.Drawing(perceiver([a_mob(1, 700.0, pose="nothing_9"), a_mob(2, 800.0, pose="nothing_9", facing=1)])).look(looked())
    assert got["mobs"] == [[1, 280, 270, 325, 300, D.SEEN], [2, 375, 270, 420, 300, D.SEEN]]


# ---- us and the floor
def test_us_and_the_floor_with_no_brain_are_the_trackers():
    us = NS(seen=True, facing=-1, place=NS(x=600.0, y=300.0, place=STAND, node=7, from_node=7))
    got = D.Drawing(perceiver(us=us)).look(looked())
    assert got == {"us": [200, 300, -1], "floor": [0, 300, 500, 300, 600, 400, 1366, 400]}      # (cut at both sides)
    us.place = NS(x=600.0, y=80.0, place=AIR, node=9, from_node=7)                  # in the air over the upper floor
    assert D.Drawing(perceiver(us=us)).look(looked())["floor"] == [100, 100, 400, 100]
    us.place = NS(x=600.0, y=280.0, place=AIR, node=0, from_node=7)                 # over none: the one we left
    assert D.Drawing(perceiver(us=us)).look(looked())["floor"][:2] == [0, 300]
    us.seen = False
    assert D.Drawing(perceiver(us=us)).look(looked()) == {}


def test_a_real_maps_floor_is_its_footholds_without_the_corners_of_a_straight_line():
    m = json.loads((ASSETS / "maps" / "10001011" / "map.json").read_text(encoding="utf-8"))
    g = Graph(m)
    for node in g.ids[:g.n_chains] if hasattr(g, "ids") else [n for n, k in g.index.items() if k < g.n_chains]:
        ol = g.outline(int(node))
        xs, ys = D.corners(ol)
        assert len(xs) <= len(ol[3]) and xs[0] == ol[3][0] and xs[-1] == ol[3][-1]
        assert np.allclose(np.interp(ol[3], xs, ys), ol[4], atol=1e-6)


# ---- the throw area: the star's band from our feet, for a while after a throw (the user, 2026-12-28)
def on_the_band(throw, band, x, y, side):
    """Each end of the drawn area lies on the band taken from our feet at (x, y) on the picture."""
    x0, t0, b0, x1, t1, b1 = throw
    for xe, top, bottom in ((x0, t0, b0), (x1, t1, b1)):
        d = (xe - x) * side
        for ye in (top, bottom):                    # a body's corner on the area's edge is on the band's edge
            assert band_depth(band, d, d, ye - y, ye - y) == pytest.approx(0.0, abs=1.3)
    assert (x0 - x) * side == pytest.approx(band[0], abs=0.6) and (x1 - x) * side == pytest.approx(band[1], abs=0.6)


@pytest.mark.parametrize("side", [-1, 1])
def test_the_throw_area_in_a_jump_is_the_band_from_our_feet_and_rises_and_falls_with_us(side):
    s, f = rigged(facing=side, place="air", y=240.0, vx=60.0)
    assert s.floor_y == 300.0 and s.y == 240.0                          # 60 px over the floor under us
    d = D.Drawing(perceiver())
    got = d.look(looked(), a_brain(s), thrown(f))
    on_the_band(got["throw"], s.f.band, s.x - CAM[0], 240, side)
    assert got["us"] == [200, 240, side] and got["floor"][:2] == [0, 300]
    higher = d.look(looked(t=1.1), a_brain(rigged(facing=side, place="air", y=180.0, t=1.1)[0]))["throw"]
    assert [a - b for a, b in zip(higher, got["throw"])] == [0, -60, -60, 0, -60, -60]


@pytest.mark.parametrize("brain", [True, False])
def test_the_throw_area_appears_at_an_attack_key_down_and_is_gone_after_throw_show_s(brain):
    show = Config().events.throw_show_s
    assert show == D.THROW_SHOW_S == 0.4
    s, f = rigged(facing=1)
    us = NS(seen=True, facing=1, place=NS(x=600.0, y=300.0, place=STAND, node=7, from_node=7))
    per = perceiver(us=us, registry=f)
    d = D.Drawing(per)

    def drawn(t, keys=()):
        return "throw" in d.look(looked(t=t), a_brain(s) if brain else None, keys)
    assert not drawn(1.0) and not drawn(1.1, [key(f, "jump", 1.05), key(f, "jump", 1.08, False)])    # other keys
    assert drawn(1.2, thrown(f, 1.15)) and drawn(1.15 + show - 0.01)
    assert not drawn(1.15 + show + 0.01)
    assert not drawn(2.0, [key(f, "attack", 1.98, False)])                                      # (a key-up)
    assert drawn(2.1, thrown(f, 2.05))
    per.cfg = NS(events=NS(throw_show_s=0.2))                                                   # the config's time
    d = D.Drawing(per)
    assert drawn(3.0, thrown(f, 3.0)) and drawn(3.15) and not drawn(3.25)


def test_a_held_attack_keys_cast_again_shows_the_throw_area_with_no_new_key_down():
    c, look, f = rig(graph=Slope())                                     # (Lucky Seven: its key held casts again)
    d = D.Drawing(perceiver())
    down = [key(f, "attack", 0.99)]
    assert "throw" in d.look(looked(), a_brain(see(look, 1.0, keys=down, x=600.0)), down)
    ticks = []
    for n in range(31, 100):
        s = see(look, n / 30, x=600.0)                                  # the key stays down: no event
        ticks.append((n / 30, s.casts, "throw" in d.look(looked(t=n / 30), a_brain(s))))
    held = [(t, casts) for t, casts, _ in ticks if casts]
    assert held and all(by_held for _, casts in held for _, by_held, _ in casts)
    first = held[0][1][0][0]
    assert all(shown for t, casts, shown in ticks if casts)
    assert not [t for t, casts, shown in ticks if 0.99 + D.THROW_SHOW_S < t < first and shown]
    assert any(0.99 + D.THROW_SHOW_S < t < first for t, _, _ in ticks)


def test_with_no_brain_the_throw_area_is_drawn_from_the_trackers_us_and_the_registrys_band():
    f = rigged()[1]
    us = NS(seen=True, facing=-1, place=NS(x=600.0, y=240.0, place=AIR, node=0, from_node=7))
    got = D.Drawing(perceiver(us=us, registry=f)).look(looked(), keys=thrown(f))       # Control, an observing look
    on_the_band(got["throw"], f["us.throw_band"], 200, 240, -1)
    assert got["us"] == [200, 240, -1]
    us.facing = 0
    assert "throw" not in D.Drawing(perceiver(us=us, registry=f)).look(looked(), keys=thrown(f))
    us.facing = 1                                                        # no registry (a stand-in): no key, no band
    assert "throw" not in D.Drawing(perceiver(us=us)).look(looked(), keys=thrown(f))


def test_no_throw_area_for_a_side_not_known_and_nothing_of_ours_while_we_are_not_seen():
    s, f = rigged(facing=0)
    assert "throw" not in D.Drawing(perceiver()).look(looked(), a_brain(s), thrown(f))
    got = D.Drawing(perceiver([a_mob(1, 700.0)])).look(looked(), a_brain(situation(seen=False), chose(1)), thrown(f))
    assert set(got) == {"mobs", "target"}


# ---- the brain's


def test_the_target_is_kept_from_a_choice_to_the_next_and_ends_with_its_mob_or_the_goal():
    per = perceiver([a_mob(1, 700.0), a_mob(2, 800.0)])
    d, s = D.Drawing(per), situation()
    look = lambda *a, **k: d.look(looked(), a_brain(s, *a, **k)).get("target")          # noqa: E731
    assert look() is None
    assert look(chose(2)) == 2 and look() == 2 and look(chose(1, goal="potion.hp")) == 2
    assert look(chose(None)) is None and look() is None                                 # (to stay, to go)
    assert look(chose(1)) == 1 and look(fg="buff") is None and look() is None
    assert look(chose(1)) == 1
    per.mob_tracker.records[0].state = "dying"
    assert look() is None
    assert look(chose(2)) == 2
    d.look(looked())                                                                    # (Control: the user's turn)
    assert look() is None


def test_the_place_it_is_heading_for_is_the_ways_end_on_or_off_the_picture():
    d, s = D.Drawing(perceiver()), situation()
    way, pick = NS(node=9, x=650.0), NS(node=7, x=2300.0)
    assert d.look(looked(), a_brain(s, way=way, pick=pick))["goto"] == [250, 100, 9]
    assert d.look(looked(), a_brain(s, way=pick))["goto"] == [1900, 400, 7]             # (off it: said as it is)
    assert "goto" not in d.look(looked(), a_brain(s, pick=pick))                         # picked, and a shot chosen
    assert d.look(looked(), a_brain(s, pick=pick, approach=(1, 0.8), walk=1))["goto"] == [1900, 400, 7]
    assert "goto" not in d.look(looked(), a_brain(s, way=way, fg="buff"))


# ---- its place in the record and the snapshot
def test_no_camera_no_list_and_a_failure_is_said_once_and_ends_nothing():
    said = []
    per = perceiver([a_mob(1, 700.0)])
    assert D.Drawing(per, said.append).look(looked(None)) is None and not said
    d = D.Drawing(per, said.append)
    per.mob_tracker.records = [NS(confirmed=True)]
    assert d.look(looked()) is None and d.look(looked()) is None
    assert len(said) == 1 and "FAILED" in said[0]


def test_the_list_is_whole_numbers_its_cost_is_a_part_and_both_snapshots_carry_it():
    per = perceiver([a_mob(1, 700.4, 300.6)])
    s, f = rigged()
    got = D.Drawing(per).look(looked(), a_brain(s, chose(1), way=NS(node=7, x=950.0)), thrown(f))
    assert set(got) == {"mobs", "us", "target", "throw", "goto", "floor"} and per.parts["draw"] > 0
    flat = [v for k, x in got.items() for v in (np.ravel(x).tolist())]
    assert all(type(v) is int for v in flat) and json.loads(json.dumps(got)) == got
    assert snapshot(1, 0.1, "COMBAT", {}, {"draw": got}, {})["draw"] == got
    assert look_snapshot(1, 0.1, {}, {"draw": got}, {})["draw"] == got
