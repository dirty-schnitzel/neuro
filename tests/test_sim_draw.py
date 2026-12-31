"""The simulator's picture (PLAN-simulator step 2): the map's layers, the character put together from the client's parts, what is on show from the world's events, the drawing.
Off screen (Qt's own platform for that); needs assets/scene and assets/look (`python -m neuro assets scene | look`), which are not in git."""
import json
import math
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import cv2
import numpy as np
import pytest
from PySide6.QtWidgets import QApplication

from neuro.nav.body import ROPE
from neuro.sim import rules as R
from neuro.sim import world as W
from neuro.sim.draw import build
from neuro.sim.events import Star
from neuro.sim.luck import Luck
from neuro.sim.settings import Character, Mobs, Settings, Spawning
from neuro.sim.sheet import Sheet
from neuro.sim.world import World

HG2, LINE1, ANT4 = 10001011, 10003061, 10005063
if not all(build.have(m) for m in (HG2, LINE1, ANT4)):
    pytest.skip("assets/look is not built (python -m neuro assets look)", allow_module_level=True)
from neuro.scene import ROOT as SCENES
from neuro.sim.draw import art as A
from neuro.sim.draw.figure import Figure, look_of
from neuro.sim.draw.show import Show
from test_sim_world import simple

QT = QApplication.instance() or QApplication([])
CELLS = [(HG2, "Neuralz"), (LINE1, "Beeperz"), (ANT4, "JenkinsJob2")]
ARTS = {}


def world(map_id=LINE1, profile="Beeperz", **kw) -> World:
    return World(Settings(map_id, Character(profile), **{"mobs": Mobs(hop=True), **kw}))


def art(w) -> A.Art:
    k = w.settings.map, w.settings.character.profile
    if k not in ARTS:
        ARTS[k] = A.Art(w)
    return ARTS[k]


def one(w, dx=200.0, casts=9):
    """One mob, standing `dx` px from us on our floor; -> it."""
    m = next(iter(w.mobs.values()))
    w.mobs, w.live, w.fill = {m.id: m}, 1, 1
    f = w.map.terrain.floors[w.node]
    m.node, m.floor, m.lo, m.hi = w.node, f, f.left + 20, f.right - 20
    m.x, m.since, m.v, m.phase, m.way, m.until, m.walk_until = w.body.x + dx, w.t, 0.0, W.WALK, 0, 1e9, 1e9
    m.hp = m.hp_max = m.was = casts
    simple(w)
    m.does, m.began, m.facing = "stand", w.t, -1
    w.safe_until = 1e9
    return m


def stars(a) -> list:
    return [q[0] for v in a.star.values() for q in v]


def drawn(a, cmds, which) -> list:
    """The commands of the sprites of one book: which(art) -> their numbers."""
    n = set(which)
    return [c for c in cmds if c[0] == "s" and c[1] in n]


def pics(book) -> list:
    """Every sprite number in a nested table of pictures."""
    out = []
    for v in book.values() if isinstance(book, dict) else book:
        if isinstance(v, (dict, list)) or type(v) is tuple and v and isinstance(v[0], (dict, list, tuple)):
            out += pics(v)
        elif type(v) is tuple and len(v) == 3 and isinstance(v[0], int):
            out.append(v[0])
    return out


# ---- the map ----------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("map_id", [HG2, LINE1, ANT4])
def test_the_layers_put_together_are_the_scene_models_picture(map_id):
    """assets/scene's picture is the one perception holds against the game, to the pixel."""
    want = cv2.imread(str(SCENES / str(map_id) / "scene.png"), cv2.IMREAD_UNCHANGED).astype(np.float32)
    m = build.load(map_id)
    got = np.zeros_like(want)
    for _, items in m["layers"]:
        for what, v in items:
            f, x, y = (v[0][0], v[0][1] - m["x0"], v[0][2] - m["y0"]) if what == "a" else v
            im = cv2.imread(str(build.LOOK / "maps" / str(map_id) / f), cv2.IMREAD_UNCHANGED)
            im = A.pre(im).astype(np.float32) if what == "a" else im.astype(np.float32)
            y0, x0, y1, x1 = max(0, y), max(0, x), min(got.shape[0], y + im.shape[0]), min(got.shape[1], x + im.shape[1])
            s = im[y0 - y:y1 - y, x0 - x:x1 - x]
            got[y0:y1, x0:x1] = got[y0:y1, x0:x1] * (1 - s[..., 3:] / 255) + s
    e = np.abs(got - want).max(2)
    assert (e > 2).mean() < 1e-4 and got.any()


def test_what_is_on_disk_is_what_the_export_builds(tmp_path):
    """(The test above looks at the disk alone.)"""
    from neuro.gamedata import EXPORT, load_xml
    from neuro.scene import _Parts
    if not (EXPORT / "Map").exists():
        pytest.skip("no client export on this PC")
    parts = _Parts(EXPORT, load_xml)
    for m in (HG2, LINE1):
        build.build_map(m, EXPORT, parts, tmp_path)
        a, b = tmp_path / "maps" / str(m), build.LOOK / "maps" / str(m)
        assert sorted(f.name for f in a.iterdir()) == sorted(f.name for f in b.iterdir())
        assert all(f.read_bytes() == (b / f.name).read_bytes() for f in a.iterdir())


@pytest.mark.parametrize("map_id, who", CELLS)
def test_the_pictures_scenery_is_the_scene_models(map_id, who):
    """Backgrounds and layers for a camera, against neuro/scene.py's expected picture; where it says it does not know (animated, moving) nothing is asked."""
    from neuro.scene import Scene
    from neuro.sim.draw.paint import Painter, bgr
    w = world(map_id, who, fill=0)
    a, sc = art(w), Scene.load(map_id, device="cpu")
    p = Painter(a)
    for dx in (0, 333):
        C = min(w.map.graph.bounds["left"] + 200 + dx, w.map.graph.bounds["right"] - 1366), w.map.graph.bounds["bottom"] - 768 - dx // 3
        got = bgr(p.picture(a.scenery(C, 0.0))).astype(int)[:700]
        want, known = (q.cpu().numpy() for q in sc.expected(C)[:2])
        known = known.astype(bool)
        known[8:60, 8:340] = False                                      # (our own word SIMULATION)
        portals = a.boxes_of_portals(C)
        for x0, y0, x1, y1 in portals:
            known[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = False
        e = np.abs(got - want[:700, :, :3].astype(int)).max(2)
        assert known.mean() > 0.3 and (e[known] > 3).mean() < 0.001


def test_the_clouds_that_go_by_are_on_the_row_perception_measured_for_them():
    """neuro/scene.py `mover_pos`: a floor where the still layers cut towards zero; and they go 5 x rx px a second."""
    from neuro import scene
    a = art(world(HG2, "Neuralz"))
    (b,) = [b for b in a.backs if b.v]
    top = int(np.nonzero(a.planes[b.plane][..., 3].any(1))[0][0])
    im = cv2.imread(str(scene.ROOT / "backs" / b.b["file"]), cv2.IMREAD_UNCHANGED)
    first = int(np.nonzero(im[..., 3].any(1))[0][0])
    for y in range(-1405, -600, 7):
        assert b.at((0, y), 0.0)[1] + top == scene.mover_pos(b.b, (0, y), 0)[1] + first, y
    assert (b.at((0, -900), 0.0)[0] - b.at((0, -900), 2.0)[0]) % b.per == -2 * b.v


# ---- the character ----------------------------------------------------------------------------------------------------------
def test_a_character_is_put_together_with_his_feet_on_the_ground():
    f = Figure(look_of("JenkinsJob2")["ids"])
    p = f.frame("stand1", "0")
    h, w = p.px.shape[:2]
    assert 55 < h < 90 and 25 < w < 70 and h - 5 <= p.feet[1] <= h + 2 and 0 < p.feet[0] < w
    assert p.px[..., 3].max() == 255 and 900 < (p.px[..., 3] > 0).sum() < 3500


def test_an_action_without_pictures_borrows_another_ones():
    f = Figure(look_of("Beeperz")["ids"])
    a, b = f.frame("alert2", "0"), f.frame("alert", "0")
    assert (a.px == b.px).all() and a.delay != b.delay or a.delay == b.delay and (a.px == b.px).all()
    assert len(f.frames("walk1")) == 4 and len(f.frames("swingO1")) == 3


def test_what_another_item_covers_is_not_drawn():
    """Beeperz's mask and costume are worn over his hair and clothes; without them the hair shows."""
    ids = look_of("Beeperz")["ids"]
    hair, face = "00030000", "00020000"
    worn = {i for *_, i, _ in Figure(ids).parts_drawn("stand1", "0")}
    bare = {i for *_, i, _ in Figure([i for i in ids if i not in ("01007102", "01057037")]).parts_drawn("stand1", "0")}
    assert hair in bare and face in bare and not {hair, face} <= worn


def test_a_recorded_characters_look_is_the_characters_and_an_unknown_one_is_refused():
    assert look_of("recorded/Beeperz-2026-12-22") == look_of("recorded/Beeperz-2026-12-27") and not look_of("Beeperz")["not shown"]
    with pytest.raises(LookupError, match="no .look."):
        look_of("recorded/Beeperz-2026-11-26")


def test_a_changed_claw_or_cap_is_seen_and_what_a_cash_piece_covers_is_not(monkeypatch):
    """The pictures there are, are those of the three characters' own things (assets/look): the others are named."""
    from neuro.sim.draw import figure as F
    own = look_of("Neuralz")["ids"]
    q = look_of(Sheet("Neuralz", {"weapon": "Steel Titans"}))
    assert set(q["ids"]) == set(own) - {"01472022"} | {"01472001"} and not q["not shown"]
    assert set(look_of(Sheet("Neuralz", {"gear": {"worn": ["Undershirt", "Blue Jean Shorts", "Leather Sandals"]}}))["ids"]) == set(own) - {"01002000"}
    q = look_of(Sheet("Beeperz", {"gear": {"worn": ["Brown Skullcap", "Dark Nightshift", "Dark Sneak Pants", "Red Enamel Boots", "Steel Sylvia"]}}))
    assert q == {"ids": look_of("Beeperz")["ids"], "not shown": []}                                          # (his mask covers the cap)
    monkeypatch.setattr(F, "LOOK", build.LOOK / "nothing here")
    assert look_of(Sheet("Neuralz", {"weapon": "Meba"})) == {"ids": own, "not shown": ["01472007"]}


@pytest.mark.parametrize("who, plate", [("Beeperz", (3, 52, 1)), ("Neuralz", (4, 50, 1)), ("JenkinsJob2", (2, 76, 0))])
def test_the_name_tags_plate_is_found_in_its_recorded_picture(who, plate):
    """The game centres the plate on our feet; the recorded pictures were cut a few px off it, each another way."""
    from neuro import profile
    assert A.plate_of(profile.load(who).self_tag()) == plate


@pytest.mark.parametrize("map_id, who", CELLS)
def test_our_feet_are_on_the_floors_line_as_the_mobs_are(map_id, who):
    """48 frames of K1 and N5, the three crops of JenkinsJob2 that fit to 3 levels: the body's origin on the foothold's own line, under it the middle of the name's plate (tools/sim/s2_place.py)."""
    w = world(map_id, who, fill=0)
    s, a = Show(w), art(w)
    for role in ("left", "right"):
        s.key(w.t, role, True), s.run(w.t + 0.3), s.key(w.t, role, False), s.run(w.t + 1.0)
        us, (cx, cy) = w.state().us, s.view()
        act, i, way, _ = a.our_pose(s, us)
        sp, ox, oy = a.pose[act][0][i][0][way]
        c, tag = a.compose(s), a.sprites[a.tag]
        (q,), (n,) = drawn(a, c, [sp]), drawn(a, c, [a.tag])
        X, Y = math.floor(us.x) - cx, round(w.map.terrain.floors[w.node].y(us.x)) - cy
        f = Figure(look_of(who)["ids"]).frame(act, i)
        assert (q[2] + (f.feet[0] if way < 0 else f.px.shape[1] - f.feet[0]), q[3] + f.feet[1]) == (X, Y)
        assert n[2] == X - tag.shape[1] // 2 and n[3] == Y + 2


def test_looking_right_is_the_mirrored_picture_round_the_same_feet():
    a = art(world())
    for frames, _ in a.pose.values():
        for (pic,) in frames:
            (l, lx, ly), (r, rx, ry) = pic[-1], pic[1]
            assert (a.sprites[l][:, ::-1] == a.sprites[r]).all() and ly == ry and abs(lx + rx - a.sprites[l].shape[1]) <= 2


# ---- what is on show depends on the moment alone ----------------------------------------------------------------------------
def play(w, looks, until=12.0):
    """The same keys, looked at at these moments; -> {moment: its commands}."""
    s, a, out = Show(w), art(w), {}
    keys = [(0.4, "right", 1), (1.31, "attack", 1), (1.4, "attack", 0), (2.2, "jump", 1), (2.3, "attack", 1), (2.35, "jump", 0), (4.6, "attack", 0), (4.7, "right", 0), (4.9, "left", 1),
            (6.013, "buff:Haste", 1), (6.1, "left", 0), (6.9, "buff:Haste", 0), (7.0, "left", 1), (7.4, "attack", 1), (9.7, "attack", 0), (10.0, "down", 1)]
    for t in sorted(set(looks) | {k[0] for k in keys}):
        for k in keys:
            if k[0] == t:
                s.key(t, k[1], bool(k[2]))
        if t in looks:
            s.run(t)
            out[t] = a.compose(s), s.view()
    return out


@pytest.mark.parametrize("map_id, who", CELLS)
def test_the_picture_of_a_moment_is_the_same_at_every_picture_rate(map_id, who):
    """So a video at 4 times shows what the window showed (step 9), and a dropped picture changes nothing."""
    every = [i / 60 for i in range(1, 12 * 60)]
    few = every[36::37]
    a, b = play(world(map_id, who, seed=4), every), play(world(map_id, who, seed=4), few)
    c = play(world(map_id, who, seed=4), few + [t + 0.0071 for t in few])
    assert len(b) == len(few) and all(a[t] == b[t] == c[t] for t in few)


def test_the_picture_does_not_change_the_run():
    a, b = world(seed=5), world(seed=5)
    play(a, [i / 60 for i in range(1, 720)])
    s = Show(b)
    for t, r, d in [(0.4, "right", 1), (1.31, "attack", 1), (1.4, "attack", 0), (2.2, "jump", 1), (2.3, "attack", 1), (2.35, "jump", 0), (4.6, "attack", 0), (4.7, "right", 0), (4.9, "left", 1),
                    (6.013, "buff:Haste", 1), (6.1, "left", 0), (6.9, "buff:Haste", 0), (7.0, "left", 1), (7.4, "attack", 1), (9.7, "attack", 0), (10.0, "down", 1)]:
        b.key(t, r, bool(d))
    b.run(719 / 60)
    assert a.events == b.events and s.w is b


def test_the_camera_is_the_games():
    """neuro/nav/camera.py on its own 30 ms, and inside the map."""
    w = world()
    s, b = Show(w), w.map.graph.bounds
    assert s.view() == (int(w.body.x - 684), min(int(w.body.y - 519), b["bottom"] - 768))
    s.key(0.0, "right", True)
    seen = []
    for i in range(1, 60 * 20):
        s.run(i / 60)
        seen.append(s.view()[0])
    assert seen[-1] == b["right"] - 1366 and all(x <= y for x, y in zip(seen, seen[1:]))


# ---- mobs -------------------------------------------------------------------------------------------------------------------
def test_a_new_mob_fades_in_and_the_first_ones_are_there():
    w = world(seed=1)
    s, a = Show(w), art(w)
    s.run(0.05)
    assert {c[4] for c in drawn(a, a.compose(s), pics(a.mob))} == {1.0}
    m = one(w)
    m.born = w.t
    for dt, op in ((0.0, 0.0), (A.FADE_S / 2, 0.5), (A.FADE_S + 0.1, 1.0)):
        s.run(m.born + dt)
        got = drawn(a, a.compose(s), pics(a.mob))
        assert [c[4] for c in got] == ([] if not op else pytest.approx([op], abs=0.02))


def test_a_mob_is_drawn_as_what_it_does():
    w = world(seed=1)
    s, a = Show(w), art(w)
    m = one(w, 200.0, casts=1)
    k = m.kind.id
    sees = lambda action, way: {f[0][way][0] for f in a.mob[k][action][0]}  # noqa: E731
    s.run(0.1)
    assert drawn(a, a.compose(s), sees("stand", -1))
    m.v, m.does, m.facing, m.since = 60.0, "walk", 1, w.t
    s.run(0.2)
    assert drawn(a, a.compose(s), sees("move", 1))
    m.does = "hop"
    assert drawn(a, a.compose(s), sees("jump", 1))
    m.tells = [(w.t, m.hp - 1)]
    w._star(w.t, m, 1, None, (w.t, w.t + 0.12), ((1, False), (0, False)), 1)
    s.run(0.21)
    c = a.compose(s)
    assert drawn(a, c, sees("hit1", 1)) and drawn(a, c, a.meters)
    s.run(0.36)
    c = a.compose(s)
    assert w.mobs[m.id].does == "die" and drawn(a, c, sees("die1", 1)) and not drawn(a, c, a.meters)
    s.run(m.died + m.kind.lies_s - 0.02)
    late = drawn(a, a.compose(s), sees("die1", 1))
    assert not late or late[0][4] < 1.0
    s.run(m.died + m.kind.lies_s + 0.02)
    assert not drawn(a, a.compose(s), pics(a.mob))


def test_the_meter_over_a_mob_we_hit_is_the_clients():
    """perception/meters.py: a box of 52 x 10 centred on its body, 30 px over it, green for what is left, red for what is lost, that fades to black in 2 s."""
    from neuro.sim.draw.paint import Painter, bgr
    w = world(seed=1)
    s, a = Show(w), art(w)
    m = one(w, 200.0, casts=4)
    s.run(0.1)
    m.hit_at, m.tells = w.t, [(w.t, 1)]
    p, seen = Painter(a), []
    for dt in (0.0, 1.0, 2.1):
        s.run(0.1 + dt)
        cmds = a.compose(s)
        (c,) = drawn(a, cmds, a.meters)
        q = bgr(p.picture(cmds))[c[3]:c[3] + 10, c[2]:c[2] + 52].astype(int)
        assert (q[1, 1:51] == 255).all() and (q[2, 2:50] == 0).all() and (q[4, 3:3 + 12] == (0, 255, 0)).all()
        seen.append(q[4, 30].tolist())
    assert seen[0] == [0, 0, 220] and seen[1] == pytest.approx([0, 0, 110], abs=3) and seen[2] == [0, 0, 0]
    q, (cx, cy) = w.state().mobs[0], s.view()
    f = a.mob[m.kind.id]["stand"][0][a.mob_pose(q, w.t)[1]]
    assert c[2:4] == (math.floor(q.x) - cx + (f[1][0] + f[2][0]) // 2 - 26, math.floor(q.y) - cy + f[1][1] - 30)


def test_a_mobs_feet_are_on_its_place():
    w = world(seed=1)
    s, a = Show(w), art(w)
    m = one(w, 200.0)
    s.run(0.1)
    (c,) = drawn(a, a.compose(s), pics(a.mob[m.kind.id]["stand"][0]))
    frame = next(p for p, *_ in a.mob[m.kind.id]["stand"][0] if p[-1][0] == c[1])
    q, (cx, cy) = w.state().mobs[0], s.view()
    assert (c[2] + frame[-1][1], c[3] + frame[-1][2]) == (math.floor(q.x) - cx, math.floor(q.y) - cy)


def test_scenery_before_a_mobs_floor_hides_it_and_the_one_behind_does_not():
    """The client's order: layer by layer, the mobs of a layer after its scenery; ours too."""
    for map_id, who in CELLS:
        w = world(map_id, who, seed=1)
        s, a = Show(w), art(w)
        s.run(0.1)
        one(w, 120.0)
        cmds = a.compose(s)
        layer = {q[1]: L for L, v in a.layers.items() for q in v if q[0] == "c"}
        planes = [(i, layer[c[1]]) for i, c in enumerate(cmds) if c[0] == "p" and c[1] in layer]
        L = a.floor_layer[w.node]
        for book in (pics(a.mob), pics(a.pose)):
            (i,) = [i for i, c in enumerate(cmds) if c[0] == "s" and c[1] in set(book)]
            assert all((k < i) == (q <= L) for k, q in planes) and any(q <= L for _, q in planes)


# ---- us ---------------------------------------------------------------------------------------------------------------------
def pose(s, a) -> tuple:
    return a.our_pose(s, s.w.state().us)[:3]


def test_a_throws_pose_comes_a_little_after_the_key_and_fills_the_swing():
    w = world(fill=0)
    s, a = Show(w), art(w)
    s.key(1.0, "attack", True), s.key(1.05, "attack", False)
    s.run(1.0 + A.ACT0_S - 0.01)
    assert pose(s, a)[0] == "stand1"
    s.run(1.0 + A.ACT0_S + 0.01)
    act, i, way = pose(s, a)
    assert act in ("swingO1", "swingO2", "swingO3") and (i, way) == (0, 1)
    s.run(1.0 + A.ACT0_S + 0.9 * w.now.swing)
    assert pose(s, a)[:2] == (act, len(a.pose[act][0]) - 1)
    s.run(1.0 + A.ACT0_S + w.now.swing)
    assert pose(s, a)[0] == "alert"
    s.run(12.0)
    assert pose(s, a)[0] == "stand1"


def test_which_swing_is_shown_is_the_casts_own():
    w = world(fill=0)
    s, a, seen = Show(w), art(w), []
    for i in range(12):
        s.key(1.0 + i, "attack", True), s.key(1.05 + i, "attack", False)
        s.run(1.3 + i)
        seen.append(pose(s, a)[0])
        s.run(1.4 + i)
        assert pose(s, a)[0] == seen[-1]
    assert set(seen) == {"swingO1", "swingO2", "swingO3"}


def test_walking_lying_jumping_climbing():
    w = world(fill=0)
    s, a = Show(w), art(w)
    s.key(1.0, "left", True)
    seen = set()
    for i in range(60, 130):
        s.run(i / 60)
        seen.add(pose(s, a))
    assert {("walk1", i, -1) for i in range(4)} <= seen
    s.key(2.3, "left", False), s.key(3.0, "down", True), s.run(3.2)
    assert pose(s, a) == ("prone", 0, -1)
    s.key(3.3, "down", False), s.key(3.5, "jump", True), s.key(3.6, "jump", False), s.run(3.8)
    assert pose(s, a) == ("jump", 0, -1)
    s.run(4.5)
    i, r = next((i, r) for i, r in enumerate(w.map.terrain.ropes))
    w.body.put(ROPE, r.x, r.top + 40, node=-1 - i)
    w._copy = None
    one_, two = pose(s, a), None
    w.body.put(ROPE, r.x, r.top + 70, node=-1 - i)
    w._copy = None
    two = pose(s, a)
    assert one_[0] == two[0] in ("rope", "ladder") and one_[1] != two[1]


def test_he_blinks_after_a_hit_and_lies_under_his_stone_when_dead():
    w = world(again_s=5.0)
    s, a = Show(w), art(w)
    m = one(w, 0.0)
    w.safe_until, w._near_at = 0.0, 0.0
    w._touch_luck = Luck(1).of("x")
    w._touch_luck.random = lambda: 0.0
    dark = set(a.dark.values())
    s.run(0.1)
    assert w.hurt_at > 0 and any(drawn(a, (s.run(0.1 + i / 60), a.compose(s))[1], dark) for i in range(8))
    assert not all(drawn(a, (s.run(0.3 + i / 60), a.compose(s))[1], dark) for i in range(12))
    w.hp = 1
    w.safe_until = w._near_at = 0.0
    m.x, m.since, m.v, m.until, m.phase, m.follows = w.body.x, w.t, 0.0, 1e9, W.WALK, False
    s.run(w.t + 0.1)
    assert w.us().dead < 1e9
    s.run(w.t + 1.0)
    c = a.compose(s)
    assert drawn(a, c, [q[0] for q in a.tomb]) and pose(s, a)[0] == "dead"
    s.run(w.t + 5.0)
    assert not drawn(a, a.compose(s), [q[0] for q in a.tomb]) and s.view()[0] == int(w.body.x - 684)


def test_a_buffs_effect_is_seen_from_its_key_on():
    w = world(fill=0)
    s, a = Show(w), art(w)
    s.key(1.0, "buff:Haste", True)
    book = {f[k][0] for f in a.buff["Haste"][0] for k in (-1, 1)}
    s.run(1.05)
    (c,) = drawn(a, a.compose(s), book)
    assert c[4] == A.EFFECTS
    s.run(1.0 + a.buff["Haste"][1][-1] + 0.01)
    assert not drawn(a, a.compose(s), book)


# ---- stars, hits, numbers ---------------------------------------------------------------------------------------------------
def test_two_stars_fly_from_the_hand_to_the_mob():
    w = world(seed=1)
    s, a = Show(w), art(w)
    one(w, 250.0)
    s.key(1.0, "attack", True), s.key(1.05, "attack", False)
    s.run(1.3)
    assert not drawn(a, a.compose(s), stars(a))
    s.run(2.6)
    (r,) = [e for e in w.events if e.what == "release"]
    seen = {}
    w2 = world(seed=1)
    s2 = Show(w2)
    one(w2, 250.0)
    s2.key(1.0, "attack", True), s2.key(1.05, "attack", False)
    for i in range(400):
        t = 1.2 + i / 400
        s2.run(t)
        seen[t] = drawn(a, a.compose(s2), stars(a))
    n = {t: len(v) for t, v in seen.items()}
    first, last = min(t for t in n if n[t]), max(t for t in n if n[t])
    assert first == pytest.approx(max(r.t, math.ceil(r.t * 60) / 60), abs=0.02) and last == pytest.approx(r.lands[1], abs=0.005) and max(n.values()) == 2
    assert min(t for t in n if n[t] == 2) == pytest.approx(first + 0.12, abs=0.02)           # (the second a little after the first)
    t = next(t for t in sorted(n) if t > r.lands[0] - 0.004)
    x = max(c[2] for c in seen[t]) + s2.view()[0]
    assert abs(x - (w.body.x + 250)) < 40 and {c[4] for c in seen[t]} == {A.EFFECTS}


def test_a_throw_at_nobody_flies_to_the_bands_end():
    w = world(fill=0)
    s, a = Show(w), art(w)
    s.key(1.0, "attack", True), s.key(1.05, "attack", False)
    xs = []
    for i in range(120):
        s.run(1.0 + i / 100)
        xs += [c[2] + s.view()[0] for c in drawn(a, a.compose(s), stars(a))]
    assert xs and w.body.x + w.now.band[1] - 90 < max(xs) < w.body.x + w.now.band[1] + 10


def test_a_number_told_is_drawn_and_none_is_made_up():
    w = world(seed=1)
    s, a = Show(w), art(w)
    m = one(w, 200.0)
    s.run(1.0)
    red, cri, violet = ([q[0] for i in p for q in a.digit[i]] for p in ((0, 1), (2, 3), (4, 5)))
    for star, book, n in ((Star(1.0, 1, m.id, 1, False, m.x, 300.0, None), red + cri, 0), (Star(1.0, 1, m.id, 1, False, m.x, 300.0, 1234), red, 4), (Star(1.0, 1, m.id, 2, False, m.x, 300.0, 56, True), cri, 2)):
        s.numbers.clear()
        w.events.append(star)
        s.run(w.t + 1e-6)
        assert len(drawn(a, a.compose(s), book)) == n and drawn(a, a.compose(s), [q[0] for q in a.hit])
    s.numbers.clear()
    w.events.append(Star(1.0, 1, m.id, 1, True, m.x, 300.0))            # (a star that does nothing: MISS)
    s.run(w.t + 1e-6)
    assert len(drawn(a, a.compose(s), [a.miss["red"][0]])) == 1 and not drawn(a, a.compose(s), red + cri)
    for takes, book, n in ((123, violet, 3), (None, [a.miss["violet"][0]], 1)):
        w.sheet.touch = lambda kind, r, takes=takes: takes
        s.numbers.clear()
        w.hp = 500
        w._touch(w.t, m)
        s.run(w.t + 1e-6)
        assert len(drawn(a, a.compose(s), book)) == n


def test_a_number_rises_and_is_gone_after_a_second():
    w = world(seed=1)
    s, a = Show(w), art(w)
    one(w)
    s.run(1.0)
    w.events.append(Star(1.0, 1, 1, 1, False, w.body.x, w.body.y - 50, 8))
    red = [q[0] for i in (0, 1) for q in a.digit[i]]
    at = []
    for dt in (0.0, 0.2, 0.6, 0.94, 1.1):
        s.run(1.0 + dt)
        at.append([(c[3] + s.view()[1], round(c[4], 2)) for c in drawn(a, a.compose(s), red)])
    ys, ops = [v[0][0] for v in at[:4]], [v[0][1] for v in at[:4]]
    assert ys == sorted(ys, reverse=True) and ys[0] > ys[3] and ops[0] == ops[1] == 1.0 > ops[2] > ops[3] and not at[4]


# ---- the drawing ------------------------------------------------------------------------------------------------------------
def test_the_painter_puts_down_what_the_commands_say():
    from neuro.sim.draw.paint import Painter, bgr
    w = world()
    a = art(w)
    p = Painter(a)
    k = pics(a.mob)[0]
    im = a.sprites[k]
    q = bgr(p.picture([("s", k, 500, 300, 1.0), ("s", k, 800, 300, 0.5), ("s", k, -10, 740, 1.0)])).astype(int)
    h, v = im.shape[:2]
    assert np.abs(q[300:300 + h, 500:500 + v] - im[..., :3]).max() <= 1
    assert np.abs(q[300:300 + h, 800:800 + v] - im[..., :3] * 0.5).max() <= 2
    assert q.shape == (768, 1366, 3) and q[600:, 600:].max() == 0
    n = next(i for i, x in enumerate(a.planes) if x[..., 3].min() < 255 and x.shape[0] >= 768)
    q = bgr(p.picture([("p", n, -100, -20)])).astype(int)
    want = a.planes[n][20:20 + 768, 100:100 + 1366, :3].astype(int)
    q, want = q[60:want.shape[0], :want.shape[1]], want[60:]
    assert np.abs(q - want).max() <= 1


@pytest.mark.parametrize("map_id, who", CELLS)
def test_every_picture_says_simulation(map_id, who):
    from neuro.sim.draw.paint import MARK, WORD, Painter, Panel, bgr
    w = world(map_id, who, spawning=Spawning(round_s=3.0))
    s, a = Show(w), art(w)
    p, panel = Painter(a), Panel()
    x, y, mw, mh = MARK
    assert WORD == "SIMULATION"
    bare = bgr(p.picture([]))[y:y + mh, x:x + mw]
    assert len(np.unique(bare.reshape(-1, 3), axis=0)) > 3              # (letters on a plate)
    for i in range(1, 6):
        s.run(i / 3)
        q = bgr(p.picture(a.compose(s), panel.get(s), over=lambda q: q.fillRect(0, 0, 1366, 768, 0xff00ff00)))
        assert (q[y:y + mh, x:x + mw] == bare).all()                    # also over whatever lies on the picture


def test_what_is_not_the_real_games_stands_on_the_picture():
    from neuro.sim.draw.paint import Painter, Panel, bgr
    w, v = world(spawning=Spawning(round_s=3.0)), world()
    p, imgs = Painter(art(v)), []
    for q in (w, v):
        s = Show(q)
        s.run(0.1)
        imgs.append(bgr(p.picture([], Panel().get(s))))
    assert (imgs[0] != imgs[1]).any() and w.settings.changed() and not v.settings.changed()


def test_the_status_line_shows_hp_mp_exp_and_the_buffs():
    from neuro.sim.draw.paint import Panel, lines
    w = world(profile="recorded/Beeperz-2026-12-27")
    s = Show(w)
    s.key(0.2, "buff:Haste", True)
    s.run(1.0)
    w.hp, w.exp = 77, 1234
    text = " ".join(lines(s))
    assert "77 / 1232" in text and "1,234" in text and "Haste" in text and "kills 0" in text and "Meat 200" in text and "Blue Potion 200" in text
    Panel().get(s)
    w = world(HG2, "Neuralz")
    s = Show(w)
    s.key(0.2, "buff:Nimble Feet", True)
    s.run(40.0)
    assert "Nimble Feet" in " ".join(lines(s))                          # its cooldown


def test_the_look_of_every_offered_character_is_there():
    offer = json.loads((W.DATA / "offer.json").read_text(encoding="utf-8"))
    assert offer["maps"] == [LINE1, ANT4, HG2] or set(offer["maps"]) == {LINE1, ANT4, HG2}
    for who in offer["characters"]:
        assert Figure(look_of(who)["ids"]).frame("stand1", "0").px.any()
    assert set(offer["characters"]) == {"Beeperz", "Neuralz", "JenkinsJob2"}


def test_dark_sight_makes_us_fainter():
    w = world(10003061, "Beeperz", fill=0)
    s, a = Show(w), art(w)
    s.run(0.5)
    faint = lambda c: [q for q in c if q[0] == "s" and q[4] == 0.5]             # noqa: E731
    assert not faint(a.compose(s))
    s.key(1.0, "hide", True)
    s.run(1.5)
    assert w.hidden and len(faint(a.compose(s))) == 1
    s.key(3.0, "hide", False), s.key(3.1, "hide", True)
    s.run(3.2)
    assert not faint(a.compose(s))


def test_a_long_change_is_wrapped_on_its_plate_and_all_of_it_can_be_read():
    from PySide6.QtGui import QFontMetrics

    from neuro.sim.draw.paint import CHANGED, changes, font
    from neuro.sim.settings import Character, Settings
    s = Settings(HG2, Character("Beeperz", {"level": 50, "gear": {"worn": ["Dark Guise", {"name": "Dark Nightshift", "incLUK": 7, "incDEX": 3}, "Dark Sneak Pants", "Red Enamel Boots"]}}))
    got = changes(s)
    assert " ".join(t for t, _ in got) == " ".join(s.changed()) and [first for _, first in got].count(True) == 2 and len(got) == 3
    assert all(QFontMetrics(font(13)).horizontalAdvance(t) <= CHANGED[2] - 20 for t, _ in got)
    many = Settings(HG2, Character("Beeperz", {"stars": [["Wolbi Throwing Stars", n] for n in range(200)]}))
    assert len(changes(many)) == 32 and "lines more" in changes(many)[-1][0]


def test_a_ring_is_seen_on_nobody_and_missed_by_nobody():
    from neuro.sim.sheet import Sheet, _equips
    ring = next(q["name"] for q in _equips()["equips"].values() if q["slot"] == "Ring" and q["name"])
    s = Sheet("Beeperz", {"gear": {"worn": ["Dark Guise", ring]}})
    assert look_of(s)["not shown"] == []


def test_the_parts_are_taken_over_once_and_again_when_the_export_has_others(tmp_path, monkeypatch):
    import json as J
    ex, out, n = tmp_path / "export", tmp_path / "look", []
    (ex / "Look" / "Base").mkdir(parents=True)
    (ex / "Look" / "export.json").write_text("{}", encoding="utf-8"), (ex / "Look" / "Base" / "zmap.img.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(build, "build_portal", lambda *a: n.append(1) or 0)
    assert build.build_look(ex, [], out) == 0 == build.build_look(ex, [], out) and len(n) == 1 and (out / "parts" / "Base" / "zmap.img.json").exists()
    (ex / "Look" / "export.json").write_text(J.dumps({"more": 1}), encoding="utf-8"), (ex / "Look" / "Base" / "x.json").write_text("{}", encoding="utf-8")
    build.build_look(ex, [], out)
    assert len(n) == 2 and (out / "parts" / "Base" / "x.json").exists() and (out / "parts" / "Base" / "zmap.img.json").exists()
    with pytest.raises(FileNotFoundError, match="export_look"):
        build.build_look(tmp_path / "none", [], out)
