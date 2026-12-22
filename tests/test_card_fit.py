"""neuro/card/fit.py (PLAN-card-perception step 2): the mob fit in the card's picture, on the synthetic fixture of
tests/test_fit.py (tests/fixtures/synth_ant4: 40 frames, exact truth) put through the card's exact model, the window on
an odd and on an even desktop column - every mob found, none made up, pose and feet exact; a frozen and a fading mob; a
mob under a weather cloud; and the TWIN PICTURES: the Axe Stump's picture is the Stump's plus an axe, so every feature
of a Stump also votes for an Axe Stump - a visible Stump must not drop out when the twin has a chance vote more.
Needs the scene builds (not in git), assets/mcw and a GPU: skipped without."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

torch = pytest.importorskip("torch")
if not torch.cuda.is_available():
    pytest.skip("no GPU", allow_module_level=True)

from neuro import scene as sc  # noqa: E402
from neuro.card import space  # noqa: E402
from neuro.card.fit import CardFitConfig, CardFitter  # noqa: E402
from neuro.card.scene import CardScene  # noqa: E402
from neuro.perception import hud  # noqa: E402
from neuro.perception.vote import PLAY_H, TINTS, tinted  # noqa: E402
from test_fit import FIX, ROOT, aliases, full_frame  # noqa: E402

import sweep  # noqa: E402  (test_fit puts tools/perc/fit on the path)

MCW = ROOT / "assets" / "mcw"
EAST_DOMAIN = 10004090


def _ui(dev):
    ui = hud.ui_mask((768, sc.W)) > 0
    ui[630:PLAY_H, 285:850] = True
    return torch.from_numpy(np.ascontiguousarray(ui[:PLAY_H])).to(dev)


def _load(map_id, x0, cfg=None, types=None):
    if not sc.Scene.have(map_id):
        pytest.skip(f"needs python -m neuro assets scene {map_id}")
    s = sc.Scene.load(map_id)
    cs = CardScene(s, space.Card(x0, s.dev))
    return s, cs, CardFitter(cs, map_id, MCW, cfg, types)


@pytest.fixture(scope="module", params=[263, 276])
def rig(request):
    meta = json.loads((FIX / "synth.json").read_text())
    s, cs, fz = _load(meta["map"], request.param)
    return meta, s, cs, fz, _ui(s.dev)


def look(cs, fz, full, C, ui):
    K = torch.from_numpy(space.sim(full, cs.card.x0)).to(cs.dev)
    return fz.fit(K, tuple(C), *cs.expected(tuple(C)), ui)


def paste(full, p, feet, pic=None, o=1.0):
    """Pose `p` (or its recoloured picture `pic`) drawn on `full` at `feet`, opacity `o`, as the client draws it."""
    out = full.copy()
    h, w = p.pic.shape[:2]
    y0, x0 = feet[1] - p.oy, feet[0] - p.ox
    a = p.pic[..., 3:].astype(np.float32) / 255 * o
    s = (p.pic[..., :3] if pic is None else pic).astype(np.float32)
    out[y0:y0 + h, x0:x0 + w] = np.round(out[y0:y0 + h, x0:x0 + w] * (1 - a) + s * a).astype(np.uint8)
    return out


def is_it(fz, m, p, feet):
    return m.type == p.type and any((m.pose, m.facing, m.feet[0] - feet[0], m.feet[1] - feet[1]) == a
                                    for a in aliases(fz, p.type, p.pose, p.facing))


def test_synth_fixture_recall_no_false_exact_pose(rig):
    meta, s, cs, fz, ui = rig
    fits, n_exact = {}, 0
    for n, f in meta["frames"].items():
        mobs = look(cs, fz, full_frame(s, f), f["C"], ui)
        fits[int(n)] = {"mobs": [{"sx": m.feet[0], "sy": m.feet[1], "mob": m.type, "anim": m.pose, "fit": m.to_dict()}
                                 for m in mobs]}
        if f["case"] == "clear":
            for t in f["mobs"]:
                if t["opacity"] < 1:
                    continue
                al = aliases(fz, t["type"], t["pose"], t["facing"])
                ok = [m for m in mobs if m.type == t["type"] and any(
                    (m.pose, m.facing, m.feet[0] - t["feet"][0], m.feet[1] - t["feet"][1]) == a for a in al)]
                assert ok and all(m.tint == "" for m in ok), (n, t, [m.to_dict() for m in mobs])
                n_exact += 1
    per, fp, fl, wrong = sweep.score({int(n): f for n, f in meta["frames"].items()}, fits, (0, 0, 1), True)
    assert per["all"][0] >= 60 and per["all"][1] >= 0.975 * per["all"][0], dict(per)     # the plan's gate, on the truth
    assert sum(fp.values()) == 0 and wrong == 0, fl
    assert n_exact >= 4


def _free(meta):
    return min((fr for fr in meta["frames"].values() if fr["case"] == "free"), key=lambda fr: len(fr["dontcare"]))


def test_frozen_mob_found_with_its_tint(rig):
    meta, s, cs, fz, ui = rig
    f = _free(meta)
    base, feet, n = full_frame(s, f), (700, 450), 0
    for p in fz.poses[::3]:
        if p.pose.startswith("die"):
            continue
        got = look(cs, fz, paste(base, p, feet, tinted(p.pic[..., :3], TINTS["frozen"])), f["C"], ui)
        assert [g for g in got if g.tint == "frozen" and is_it(fz, g, p, feet)], (p.type, p.pose, [g.to_dict() for g in got])
        n += 1
    assert n >= 8


def test_a_fading_mob_is_found_at_its_opacity(rig):
    """A mob fading in / out (opacity 0.7 and 0.5: 91 and 82 % of them found in the plan's finding 3)."""
    meta, s, cs, fz, ui = rig
    f = _free(meta)
    base, feet, found, n = full_frame(s, f), (700, 450), 0, 0
    for p in [p for p in fz.poses if p.pose in ("move_0", "stand_0")]:
        for o in (0.7, 0.5):
            got = look(cs, fz, paste(base, p, feet, o=o), f["C"], ui)
            n += 1
            found += any(g.type == p.type and abs(g.feet[0] - feet[0]) <= 4 and abs(g.feet[1] - feet[1]) <= 4
                         and abs(g.opacity - o) < 0.03 for g in got)
    assert n >= 8 and found >= 0.9 * n, (found, n)


def test_the_look_at_a_track_the_fit_did_not_find_reads_the_same_picture(rig):
    from types import SimpleNamespace
    meta, s, cs, fz, ui = rig
    f = _free(meta)
    p = next(p for p in fz.poses if p.pose == "stand_0")
    look(cs, fz, paste(full_frame(s, f), p, (700, 450)), f["C"], ui)
    fz.taken = None                                      # as if the fit had not found it
    tr = lambda x: SimpleNamespace(kind="mob", id=1, mob_id=p.type, anim="stand", facing=p.facing, state="live",     # noqa: E731
                                   sx=x, sy=450)
    here, there = fz.look([tr(700), tr(500)])
    assert fz.seen(here) and here["n_abs"] <= 0.02 * here["n_inf"]
    assert not fz.seen(there) and there["n_abs"] >= 0.9 * there["n_inf"]        # the scene shows there


# ------------------------------------------------------------------------------------------------ the twin pictures
def _twins(fz):
    """[(a Stump pose, the Axe Stump pose that holds its whole picture at the same feet, the axe's pixels)]."""
    name = lambda t: json.loads((MCW / "mobs" / str(t) / "mob.json").read_text(encoding="utf-8"))["name"]  # noqa: E731
    ty = {name(t): t for t in {p.type for p in fz.poses}}
    out = []
    P = fz.KH + fz.KW

    def plane(p):
        a = np.zeros((2 * P, 2 * P, 4), np.uint8)
        h, w = p.pic.shape[:2]
        a[P - p.oy:P - p.oy + h, P - p.ox:P - p.ox + w] = p.pic
        return a
    for p in (p for p in fz.poses if p.type == ty["Stump"] and not p.pose.startswith("die")):
        a = plane(p)
        op = a[..., 3] == 255
        for q in (q for q in fz.poses if q.type == ty["Axe Stump"]):
            b = plane(q)
            same = op & (b == a).all(2)
            if same.sum() >= 0.9 * op.sum():
                out.append((p, q, (b[..., 3] == 255) & (a[..., 3] == 0), b, P))
                break
    return out


@pytest.mark.parametrize("x0", [263, 276])
def test_a_stump_is_not_lost_to_its_twin_with_an_axe(x0):
    """A Stump, and beside it a scrap that reads as a piece of the axe (6 rows of it: what a drop, a number or another
    mob gives by chance). The twin has every vote of the Stump and the scrap's: with each feature given to the best cell
    alone (near_tie 1: the vote before the fix) the Stump has no vote left and is lost."""
    s, cs, fz = _load(EAST_DOMAIN, x0)
    ui = _ui(s.dev)
    tw = _twins(fz)
    assert tw, "no Axe Stump pose holds a Stump's picture"
    C = (s.x0 + s.canvas.shape[1] // 2 - 683, s.y0 + s.canvas.shape[0] // 2 - 350)
    base = s.expected(C)[0].round().clamp(0, 255).byte().cpu().numpy()
    full0 = np.zeros((768, sc.W, 3), np.uint8)
    full0[:PLAY_H] = base
    feet, lost = (700, 400), 0
    fz1 = CardFitter(cs, EAST_DOMAIN, MCW, CardFitConfig(near_tie=1.0))
    for p, q, axe, b, P in tw:
        full = paste(full0, p, feet)
        ys, xs = np.nonzero(axe)
        rows = [r for r in np.unique(ys) if (ys == r).sum() >= 6][:6]
        keep = np.isin(ys, rows)
        full[ys[keep] - P + feet[1], xs[keep] - P + feet[0]] = b[ys[keep], xs[keep], :3]
        got = look(cs, fz, full, C, ui)
        assert any(is_it(fz, m, p, feet) for m in got), (p.pose, p.facing, [m.to_dict() for m in got])
        lost += not any(is_it(fz, m, p, feet) for m in look(cs, fz1, full, C, ui))
    assert lost >= 1                                     # the case is the one that was lost


# ------------------------------------------------------------------------------------------------ under a cloud
@pytest.mark.parametrize("x0", [263, 276])
def test_a_mob_under_a_weather_cloud_is_found(x0):
    """tests/test_under_clouds.py's placements through the card: the cloud is drawn into the expected picture."""
    import random
    if not (sc.ROOT / "clouds" / "clouds.json").exists():
        pytest.skip("needs assets/scene/clouds")
    sys.path.append(str(ROOT / "tools" / "perc" / "synth"))
    import under_clouds as uc
    from neuro.card.clouds import CardClouds
    from neuro.config import Perception
    from neuro.perception.clouds import Clouds
    MAP = 10004040
    s, cs, fz = _load(MAP, x0)
    host, cl = Clouds(s.dev, Perception()), CardClouds(cs, Perception())
    ui = torch.ones((PLAY_H, sc.W), dtype=torch.bool, device=s.dev)
    rnd, res = random.Random(3), []
    fhs, poses = uc.footholds(MAP, MCW), uc.standing(fz)
    ch, cw = s.canvas.shape[:2]
    while len(res) < 24:
        C = (s.x0 + int(rnd.choice((0.1, 0.3, 0.5, 0.7, 0.9)) * (cw - sc.W)), s.y0 + int(rnd.choice((0.3, 0.6, 0.9)) * (ch - PLAY_H)))
        E, known = s.expected(C)
        f = E.round().clamp(0, 255).to(torch.uint8)
        pl = uc.place(rnd, fz, host, fhs, poses, f, C, known, [])
        if pl is None:
            continue
        K = torch.from_numpy(space.sim(pl["frame"].cpu().numpy(), x0)).to(s.dev)
        ek = cs.expected(C)
        cl.reset()
        cl.tracks = [{"id": 0, "k": pl["k"], "mx": pl["cx"] + C[0], "my": pl["cy"] + C[1], "vx": 0.0, "vy": 0.0, "o": pl["o"],
                      "t": 0.0, "t0": 0.0, "x0": pl["cx"] + C[0], "y0": pl["cy"] + C[1], "n": 5, "miss": 0, "share": 1.0,
                      "ninf": 500, "seen": True}]        # the cloud is followed already (test_card_scene.py finds one)
        cl.update(K, ek[0], ek[1] & ui, C, 0.0)
        K, ek, thick = cl.clear(K, ek)
        got = fz.fit(K, C, *ek, ui, cloud=(cl.A[..., 0].float(), thick))
        m = next((m for m in got if m.type == pl["type"] and abs(m.feet[0] - pl["feet"][0]) <= 3
                  and abs(m.feet[1] - pl["feet"][1]) <= 3), None)
        res.append((pl["am"], m, len(got) - (m is not None)))
    assert sum(am >= 0.3 for am, _, _ in res) >= 6
    assert sum(m is not None for _, m, _ in res) >= 22, [am for am, m, _ in res if m is None]
    assert sum(x for _, _, x in res) == 0
    assert all(abs(m.cloud - am) < 0.15 for am, m, _ in res if m is not None)    # the mob's cloud number, as natively


def test_unique_pairs_is_unique_over_rows_without_holding_the_interpreter():
    """PLAN-card-hunt C1: the voter's table is built by two stable argsorts, not np.unique(axis=0) - the same rows,
    in the same order, negatives and repeats included."""
    from neuro.card.fit import unique_pairs
    rng = np.random.default_rng(7)
    for n in (0, 1, 5, 3000):
        k = rng.integers(-40, 40, n, dtype=np.int64)
        o = rng.integers(-(2 ** 40), 2 ** 40, n, dtype=np.int64)
        o[: n // 2] = o[n // 2: 2 * (n // 2)]                     # repeated rows
        k[: n // 2] = k[n // 2: 2 * (n // 2)]
        want = np.unique(np.stack([k, o], 1).reshape(-1, 2), axis=0)
        got_k, got_o = unique_pairs(k, o)
        assert np.array_equal(np.stack([got_k, got_o], 1).reshape(-1, 2), want)
