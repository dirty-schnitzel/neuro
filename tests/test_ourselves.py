"""neuro/perception/ourselves.py (PLAN-tracker "The hidden name tag"): our place from what is visible of our tag and body, on a made-up scene
whose truth is known: a textured background, a tag drawn as the game draws it (a see-through box, solid letters), a body, scenery in front."""
from types import SimpleNamespace

import cv2
import numpy as np
import pytest

torch = pytest.importorskip("torch")
from neuro.config import Hidden  # noqa: E402
from neuro.perception.ourselves import GRAY, Ourselves, View  # noqa: E402
from neuro.perception.selfpos import find_self  # noqa: E402

W, H, LAYER = 1366, 768, 3
FLOORS = [(0, 500, 1366, 500, LAYER)]                    # one floor: our tag's top at y 500 when we stand on it
C = (0, 0)
rng = np.random.default_rng(7)


def _blocks(h, w, lo, hi, k=4):
    a = rng.integers(lo, hi, (h // k + 1, w // k + 1), dtype=np.uint8)
    return cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_NEAREST)[:h, :w]


SCENE = _blocks(H, W, 60, 150)
GRASS = _blocks(H, W, 150, 230, 3)                       # what is drawn in front of us
LETTERS = np.zeros((17, 56), np.uint8)
cv2.putText(LETTERS, "Beeperz", (4, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.42, 255, 1)
PIC = np.where(LETTERS > 120, 250, (0.37 * 105)).astype(np.uint8)     # the tag's median picture (find_self's template)
STAND = _blocks(70, 40, 0, 255, 6)                       # two poses of our body (feet at the tag's top)
WALK = _blocks(70, 40, 0, 255, 6)
OTHER = _blocks(70, 40, 0, 255, 6)


def draw(x, y, body=STAND, dx=0, tag=True, over=(), hidden=None):
    """The grey frame with our tag's middle top at (x, y); `over`: [(x0, y0, picture)] things that move in front of us; `hidden`: a mask of the
    front scenery, drawn last"""
    f = SCENE.copy()
    if body is not None:
        h, w = body.shape
        f[y - h:y, x + dx - w // 2:x + dx + w // 2] = body
    if tag:
        q = (slice(y, y + 17), slice(x - 28, x + 28))
        f[q] = np.where(LETTERS > 120, 250, (0.37 * SCENE[q]).round()).astype(np.uint8)
    for x0, y0, p in over:
        f[y0:y0 + p.shape[0], x0:x0 + p.shape[1]] = p
    if hidden is not None:
        f[hidden] = GRASS[hidden]
    return f


def view(gray, hidden=None, ui=None):
    exp = SCENE if hidden is None else np.where(hidden, GRASS, SCENE)
    bgr = lambda g: torch.from_numpy(np.repeat(g[:700, :, None], 3, 2).copy())                       # noqa: E731
    front = np.zeros((H, W), np.uint8) if hidden is None else hidden.astype(np.uint8) * 255
    scene = SimpleNamespace(torch=torch, layers={LAYER: torch.from_numpy(front)}, x0=0, y0=0)
    return View(gray, bgr(gray), bgr(exp).float(), torch.ones((700, W), dtype=torch.bool), bgr(exp).float(), 4,
                np.ones((H, W), np.uint8) if ui is None else ui, scene, C)


def tag_at(x, y, score=0.95):
    return (x - 28, y, 56, 17, score)


def known(poses=(STAND,), dt=1 / 30):
    """One that has looked at us walking for a while -> (it, the time, our x)"""
    o, t, x = Ourselves(PIC, FLOORS, "cpu", Hidden()), 0.0, 300
    for i in range(90):
        p = poses[i // 15 % len(poses)]
        o.exact(t, tag_at(x, 500), C, (x + 5.0, 503.0))
        if o.due(t, tag_at(x, 500)):
            o.learn(view(draw(x, 500, p)), t, tag_at(x, 500), C)
        t, x = t + dt, x + 4
    return o, t, x


def grass(x0, y0, x1, y1):
    m = np.zeros((H, W), bool)
    m[y0:y1, x0:x1] = True
    return m


def ours(got):
    return None if got is None else (got[0] + 28, got[1])


@pytest.mark.parametrize("side", [-1, 1])
def test_half_the_tag_behind_grass_is_read_from_the_other_half(side):
    o, t, x = known()
    hid = grass(x - 6, 400, x + 80, 700) if side > 0 else grass(x - 80, 400, x + 6, 700)
    f = draw(x, 500, hidden=hid)
    assert find_self(np.repeat(f[..., None], 3, 2), PIC, near=(x, 500), gray=f) is None       # the reader of the whole tag
    got = o.find(view(f, hid), t, C, (x + 5.0, 503.0))
    assert ours(got) == (x, 500) and got[2:4] == (56, 17) and got[5] == "tag"


def test_the_tag_behind_the_hotkey_bar_is_read_from_what_sticks_out():
    o, t, x = known()
    ui = np.ones((H, W), np.uint8)
    ui[480:560, x - 5:x + 200] = 0
    f = draw(x, 500)
    f[ui == 0] = 240
    assert ours(o.find(view(f, ui=ui), t, C, (x + 5.0, 503.0))) == (x, 500)


def test_the_whole_tag_hidden_the_body_stands_in_where_our_motion_puts_us():
    o, t, x = known()
    hid = grass(0, 498, W, 700)
    got = o.find(view(draw(x, 500, hidden=hid), hid), t, C, (x + 5.0, 503.0))
    assert ours(got) == (x, 500) and got[5] == "body"


def test_the_body_alone_is_no_place_when_our_motion_is_not_known():
    o, t, x = known()
    hid = grass(0, 498, W, 700)
    assert o.find(view(draw(x, 500, hidden=hid), hid), t + 1.0, C, (x + 5.0, 503.0)) is None


def test_the_visible_tag_is_found_again_by_the_minimaps_dot_alone():
    o, t, x = known()
    hid = grass(x + 100, 400, x + 180, 700)
    got = o.find(view(draw(x + 100, 500, hidden=hid), hid), t + 1.0, C, (x + 100 + 5.0 + 12, 503.0 - 10))
    assert ours(got) == (x + 100, 500) and got[5] == "tag"


def test_a_body_beside_its_tag_is_no_place():
    """In a throw the body stands up to 25 px beside the tag: the bare scenery in the box where the tag should be says so."""
    o, t, x = known()
    hid = grass(x + 12, 400, x + 80, 700)                 # (the tag itself hidden: its middle at x + 25)
    f = draw(x, 500, tag=False, hidden=hid)
    assert o.find(view(f, hid), t, C, (x + 5.0, 503.0)) is None


def test_a_mob_over_the_tag_leaves_the_body():
    o, t, x = known()
    f = draw(x, 500, over=[(x - 34, 498, _blocks(40, 70, 0, 255, 5))])
    got = o.find(view(f), t, C, (x + 5.0, 503.0))
    assert ours(got) == (x, 500) and got[5] in ("body", "both")


def test_nothing_of_us_visible_is_no_place():
    o, t, x = known()
    assert o.find(view(draw(x, 500, body=None, tag=False)), t, C, (x + 5.0, 503.0)) is None


def test_another_player_or_a_pets_tag_is_not_ours():
    o, t, x = known()
    pet = LETTERS[:, ::-1]
    f = draw(x, 500, body=OTHER, tag=False)
    q = (slice(500, 517), slice(x - 28, x + 28))
    f[q] = np.where(pet > 120, 250, (0.37 * SCENE[q]).round())
    assert o.find(view(f), t, C, (x + 5.0, 503.0)) is None


def test_a_place_far_from_the_dot_is_refused():
    o, t, x = known()
    hid = grass(x, 400, x + 80, 700)
    v = view(draw(x, 500, hidden=hid), hid)
    assert o.find(v, t, C, (x + 5.0 + 90, 503.0)) is None


def test_no_motion_and_no_dot_no_look():
    o = Ourselves(PIC, FLOORS, "cpu", Hidden())
    assert o.find(view(draw(400, 500)), 0.0, C, None) is None


def test_the_tag_cut_by_the_screens_side():
    o, t, x = known()
    f = draw(40, 500)[:, 30:]                             # the camera stopped: our middle 10 px from the left side
    f = np.concatenate([f, SCENE[:, :30]], 1)
    exp = np.concatenate([SCENE[:, 30:], SCENE[:, :30]], 1)
    v = view(f)
    v.exp = v.scene_bgr = torch.from_numpy(np.repeat(exp[:700, :, None], 3, 2).copy()).float()
    assert ours(o.find(v, t + 1.0, C, (10 + 5.0, 503.0))) == (10, 500)


def test_nothing_is_learned_from_a_place_found_here():
    o, t, x = known()
    n, v = o.law.n, o.pictures.version
    hid = grass(0, 498, W, 700)
    for i in range(20):
        assert o.find(view(draw(x, 500, hidden=hid), hid), t + i / 30, C, (x + 5.0, 503.0)) is not None
    assert (o.law.n, o.pictures.version, len(o.pictures.all)) == (n, v, len(o.pictures.all)) and o.law.n == n


def test_learned_from_good_whole_looks_only_and_now_and_then():
    o = Ourselves(PIC, FLOORS, "cpu", Hidden())
    assert not o.due(0.0, tag_at(300, 500, 0.7)) and o.due(0.0, tag_at(300, 500))
    o.learn(view(draw(300, 500)), 0.0, tag_at(300, 500), C)
    assert not o.due(0.05, tag_at(300, 500)) and o.due(0.11, tag_at(300, 500))


def test_a_picture_counts_once_seen_again_elsewhere_and_loses_the_pet():
    """The pet beside us is in the first picture; at the next places it stands elsewhere."""
    o, pet = Ourselves(PIC, FLOORS, "cpu", Hidden()), _blocks(24, 24, 0, 255, 3)
    for i, (x, dx) in enumerate([(300, 20), (300, 20), (340, -44), (380, 90), (420, 90), (460, 90), (500, 90)]):
        f = draw(x, 500, over=[(x + dx, 470, pet)])
        o.learn(view(f), i * 0.2, tag_at(x, 500), C)
        if i == 1:
            assert not any(p.good for p in o.pictures.all)       # the same place: no news
    good = [p for p in o.pictures.all if p.good]
    assert len(good) == 1
    ys, xs = np.nonzero(good[0].m)
    assert ((xs < 68 - 20) | (xs >= 68 + 20)).mean() < 0.01      # our own 40 columns


def test_the_tags_law_is_learned():
    o, *_ = known()
    box = LETTERS == 0
    assert abs(np.median(o.law.b[box]) - 0.37) < 0.03 and o.law.b[LETTERS == 255].max() < 0.1


def test_front_scenery_of_a_layer_below_ours_hides_nothing():
    """We are drawn over it: where the frame shows it, we are not."""
    o, t, x = known()
    hid = grass(x - 80, 400, x + 80, 700)
    v = view(draw(x, 500, body=None, tag=False, hidden=hid), hid)
    v.scene.layers = {LAYER: torch.zeros((H, W), dtype=torch.uint8)}
    I, E, fl = v.cut(x - 50, 480, 100, 40, LAYER)
    assert (fl & 2 == 0).all() and (fl & 4 > 0).all()


def test_the_cut_reaches_off_the_screen():
    I, E, fl = view(SCENE).cut(-20, 690, 60, 40, LAYER)
    assert (fl[:, :20] == 2).all() and (fl[10:] == 2).all() and (I[:10, 20:] == SCENE[690:700, :40]).all()
    assert GRAY[1] > GRAY[2] > GRAY[0]


@pytest.mark.parametrize("hidden_to", [517, 700])
def test_we_landed_while_nothing_of_us_could_be_seen(hidden_to):
    """Our motion says we are still falling; the floor stopped us: the place is anywhere from the last one to where the motion puts us."""
    o, t, x = known()
    for i in range(5):                                     # falling at 660 px a second, from the exact looks
        t += 1 / 30
        o.exact(t, tag_at(x, 398 + 22 * i), C, (x + 5.0, 401.0 + 22 * i))
    t += 0.15                                              # (last seen at 486; the motion says 585)
    hid = grass(x, 499, x + 80, 700) if hidden_to < 600 else grass(0, 498, W, 700)
    got = o.find(view(draw(x, 500, hidden=hid), hid), t, C, (x + 5.0, 503.0))
    assert ours(got) == (x, 500) and got[5] == ("tag" if hidden_to < 600 else "body")


def test_nearly_equal_fits_the_one_our_motion_says():
    """Only the head shows (a fall behind the status bar): the same head is in two poses, 9 px apart."""
    lean = STAND.copy()
    lean[30:] = WALK[30:]                                  # another pose with the same head ...
    o, t, x = Ourselves(PIC, FLOORS, "cpu", Hidden()), 0.0, 300
    for i in range(120):
        p, dx = ((STAND, 0), (lean, 9))[i // 15 % 2]       # ... drawn 9 px beside our tag's middle
        o.exact(t, tag_at(x, 500), C, (x + 5.0, 503.0))
        if o.due(t, tag_at(x, 500)):
            o.learn(view(draw(x, 500, p, dx)), t, tag_at(x, 500), C)
        t, x = t + 1 / 30, x + 4
    for i in range(6):                                     # still falling, the last looks exact
        o.exact(t, tag_at(x, 503 + 20 * i), C, (x + 5.0, 503.0 + 20 * i))
        t += 1 / 30
    hid = grass(0, 623 - 40, W, 700)                       # the head alone
    for p, dx in ((STAND, 0), (lean, 9)):
        got = o.find(view(draw(x, 623, p, dx, hidden=hid), hid), t, C, (x + 5.0, 626.0))
        assert got is not None and got[5] == "body" and abs(ours(got)[0] - x) <= 9
        o.path.pop()
    got = o.find(view(draw(x, 623, STAND, hidden=hid), hid), t, C, (x + 5.0, 626.0))
    assert ours(got) == (x, 623)


def test_learning_slows_down_when_there_is_nothing_new():
    o, t, x = known()                                      # one pose, seen many times
    a, b, _ = o.c.learn_s
    assert not o.due(o.next_t - 0.01, tag_at(x, 500)) and o.next_t - o.learned_t == pytest.approx(b)
    o.learn(view(draw(x, 500, OTHER)), t, tag_at(x, 500), C)
    assert o.next_t - t == pytest.approx(a)                # a new pose: again soon


def test_what_we_look_like_is_learned_at_the_start_then_a_look_every_few_seconds():
    """Our gear does not change in a hunt: after the first `learn_first` looks (the first minute of play) only what comes late is still learned,
    the first ladder in minute three. Counted in looks learned from, each at another place: a start behind the grass uses none of them up, and
    neither does standing about (K1 and K2, a minute's pause: all of them went to one pose, the others were not known for minutes)."""
    (o, t, _), x = known(), 560
    late, v = o.c.learn_s[2], view(draw(x, 500))
    assert late >= 2 and 10 < o.places < o.c.learn_first
    was, t = o.places, t + 300                             # five minutes unseen: still at the start
    for i in range(o.c.learn_first + 1):                   # ... two minutes on one spot
        o.learn(v, t, tag_at(x, 500), C)
        assert o.next_t - t < 1
        t = o.next_t
    assert o.places == was + 1
    o.places = o.c.learn_first
    for body, x in ((STAND, 700), (OTHER, 740), (OTHER, 780), (OTHER, 820)):     # (a new pose is no hurry either)
        t = o.next_t
        o.learn(view(draw(x, 500, body)), t, tag_at(x, 500), C)
        assert o.next_t - t == pytest.approx(late) and not o.due(t + late - 0.1, tag_at(x, 500)) and o.due(t + late, tag_at(x, 500))
    assert sum(p.good for p in o.pictures.all) == 2        # the late pose is known now


def test_a_weak_likeness_without_the_tags_own_values_is_no_place():
    """A strip of something else above the status bar, that varies as the tag's letters do: its correlation alone passed (K4, 276.4 s: 60 px off)."""
    o, t, x = known()
    ui = np.ones((H, W), np.uint8)
    ui[509:] = 0                                           # nine rows of the tag's place can be seen
    f, q = SCENE.copy(), (slice(500, 509), slice(x - 28, x + 28))
    noise, seen = np.random.default_rng(3).normal(0, 1, (9, 56)), 0
    for k in range(4, 60, 2):                              # the letters' pattern, fainter and noisy, on another ground
        f[q] = np.clip(0.4 * (PIC[:9].astype(float) - 39) + 100 + k * noise, 0, 255)
        o.pictures.packed = (0, None)                      # (the correlation alone)
        got = o.find(view(f, ui=ui), t, C, (x + 5.0, 503.0))
        o.path = type(o.path)(p for p in o.path if p[0] < t)
        if 0.6 <= o.last["r"] < 0.75:
            seen += 1
            assert got is None, (k, o.last)
    assert seen
    f[q] = np.where(LETTERS[:9] > 120, 250, (0.37 * SCENE[q]).round())     # the tag itself in those rows
    assert ours(o.find(view(f, ui=ui), t, C, (x + 5.0, 503.0))) == (x, 500)


def _tag(text):
    a = np.zeros((17, 56), np.uint8)
    cv2.putText(a, text, (4, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.42, 255, 1)
    return a


@pytest.mark.parametrize("rows", [6, 7])
def test_a_strip_of_the_pets_tag_is_not_ours_where_nothing_was_known(rows):
    """Our motion not known, the window around the minimap's dot, a few rows of a tag above the hotkey bar: any tag's first rows are like ours, with
    its values too (the pet's, 65 px off: the Swamp 367.0 s, 1147.7 s; Transfer Area 1351.7 s). Such a strip is no place."""
    ui, dot, fooled = np.ones((H, W), np.uint8), (605.0, 503.0), 0
    ui[500 + rows:] = 0
    for name in ("Beepers", "Beeqorz", "Boopenz", "Bccperz"):
        o, t, _ = known()
        t, f, z = t + 5, draw(600, 700, body=None, tag=False), _tag(name)       # we ourselves are nowhere to be seen
        q = (slice(500, 517), slice(630 - 28, 630 + 28))
        f[q] = np.where(z > 120, 250, (0.37 * SCENE[q]).round()).astype(np.uint8)
        got = o.find(view(f, ui=ui), t, C, dot)
        fooled += o.last["r"] >= 0.6
        assert got is None, (name, o.last)
    assert fooled
    o, t, _ = known()                                      # two whole letters of ours are
    hid = grass(588, 400, 700, 700)
    assert ours(o.find(view(draw(600, 500, body=None, hidden=hid), hid), t + 5, C, dot)) == (600, 500) and o.last["letters"] < 0.5
    o, t, _ = known()                                      # and so is our own strip while our motion says where we are
    x = int(o.path[-1][1]) + 4
    got = o.find(view(draw(x, 500, body=None), ui=ui), t, C, (x + 5.0, 503.0))
    assert ours(got) == (x, 500) and got[5] == "tag"


def test_the_pixels_beside_what_hides_us_say_nothing():
    """The card mixes neighbours along a row: beside a blade of grass a pixel is neither ours nor the scenery's."""
    hid = grass(400, 480, 410, 520)
    fl = view(draw(420, 500, hidden=hid), hid).cut(380, 485, 60, 20, LAYER)[2]
    assert (fl[:, 19:31] & 2 > 0).all() and not (fl[:, :19] & 2).any() and not (fl[:, 31:] & 2).any()


def test_the_body_alone_does_not_creep_away_from_the_tags_last_place():
    """Throwing in the grass the body stands beside its tag, and each pose some px further: 10 px from the last answer each time went 20 px off
    (the Swamp, 1147.2 s). The body alone is tied to where the TAG last was, and moved."""
    o, t, x = known()
    for i in range(12):                                    # we stand still, the tag read whole
        o.exact(t, tag_at(x, 500), C, (x + 5.0, 503.0))
        t += 1 / 30
    hid, got = grass(0, 498, W, 700), []
    for i in range(12):                                    # the tag hidden, the body creeping to one side, 4 px a look
        z = o.find(view(draw(x + 4 * i, 500, hidden=hid), hid), t, C, (x + 5.0, 503.0))
        got.append(ours(z))
        t += 1 / 30
    assert got[0] == (x, 500) and got[1] == (x + 4, 500)
    assert all(g is None or abs(g[0] - x) <= o.c.near_px for g in got) and got[-1] is None


def test_standing_still_the_body_holds_our_place_and_a_fall_is_followed():
    o, t, x = known()
    hid = grass(0, 498, W, 700)
    for i in range(12):
        o.exact(t, tag_at(x, 500), C, (x + 5.0, 503.0))
        t += 1 / 30
    v = view(draw(x, 500, hidden=hid), hid)
    for i in range(60):                                    # two seconds with nothing of the tag to be seen
        assert ours(o.find(v, t, C, (x + 5.0, 503.0))) == (x, 500)
        t += 1 / 30
    for i in range(8):                                     # walking off a ledge at 120 px a second, falling: the tag never seen
        o.exact(t, tag_at(x + 4 * i, 100 + 20 * i), C, (x + 4 * i + 5.0, 103.0 + 20 * i))
        t += 1 / 30
    for i in range(8, 20):
        xx, y = x + 4 * i, 100 + 20 * i
        hid = grass(0, y - 4, W, 700)
        assert ours(o.find(view(draw(xx, y, hidden=hid), hid), t, C, (xx + 5.0, y + 3.0))) == (xx, y), i
        t += 1 / 30


def test_a_few_pixels_that_correlate_a_little_do_not_make_both():
    """The body's fit beside its tag + 9 % of the tag's box with a chance likeness (0.3): the pixels must have the tag's own values."""
    o, t, x = known()
    ui = np.ones((H, W), np.uint8)
    ui[499:] = 0
    ui[500:517, x - 28:x - 18] = 1                         # ten columns of the tag's place can be seen ...
    f = draw(x, 500, tag=False)
    f[500:517, x - 28:x - 18] = np.clip(0.2 * PIC[:, :10].astype(float) + 20 * np.random.default_rng(5).normal(0, 1, (17, 10)) + 90, 0, 255)
    got = o.find(view(f, ui=ui), t, C, (x + 5.0, 503.0))
    assert got is None or got[5] != "both", (got, o.last)


def test_an_error_on_the_learning_thread_is_not_lost():
    from concurrent.futures import ThreadPoolExecutor
    o = Ourselves(PIC, FLOORS, "cpu", Hidden())
    with ThreadPoolExecutor(1) as ex:
        o.job = ex.submit(lambda: 1 / 0)
        while not o.job.done():
            pass
        with pytest.raises(ZeroDivisionError):
            o.learn(view(draw(300, 500)), 0.0, tag_at(300, 500), C, run=ex.submit)
