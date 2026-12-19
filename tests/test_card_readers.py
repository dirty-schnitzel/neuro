"""neuro/card/readers.py (PLAN-card-perception step 3): the hotkeys, the mobs' HP meters and the name tags read on the
card's picture - drawn as the client draws them (tests/test_slots.py's, test_meters.py's pictures), put through the
card's exact model (space.sim), the game window on an odd and on an even desktop column. A read is right or it is none.
And step 3's one change: a hotkey cell that cannot be read (a cooldown drawn over it) is searched in full once a second."""
import cv2
import numpy as np
import pytest

from neuro.card import space
from neuro.perception import slots as S
from neuro.perception import tags as T
from test_meters import MOBS, draw, fit, frame
from test_slots import frame_of

torch = pytest.importorskip("torch")
from neuro.card import readers as R  # noqa: E402

X0 = [263, 276]                                          # the two parities


@pytest.fixture(scope="module", params=X0)
def card(request):
    return space.Card(request.param, "cpu")


def _slots(card):
    return R.CardSlots(card)


def _k(card, bgr):
    return space.sim(bgr, card.x0)


def _bar(cells: dict) -> np.ndarray:
    """A native frame with the hotkey bar; `cells` {k: (cls, amount, label index)}, the others empty."""
    p = S.pack()
    f = np.zeros((768, 1366, 3), np.uint8)
    f[S.BY:S.BY + p.panel.shape[0], S.BX:S.BX + p.panel.shape[1]] = p.panel[..., :3]
    for k, (x, y) in enumerate(p.cells):
        cls, amount, li = cells.get(k, (-1, None, k))
        digs, at = [], 0
        for ch in "" if amount is None else str(amount):
            digs.append((int(ch), at))
            at += p.dg_w[int(ch)]
        f[y:y + S.CELL, x:x + S.CELL] = p.expect(k, cls, digs, li)
    return f


@pytest.mark.parametrize("name", ["line1_100", "quick_100"])
def test_the_bars_of_two_captures_read_as_natively(card, name):
    f = frame_of(name)
    host = S.SlotReader()
    host.update(f)
    cs = _slots(card)
    cs.update(_k(card, f))
    assert cs.facts() == host.facts() and None not in cs.facts().values()


def test_client_pictures_drawn_in_the_cells_read_right_or_not_at_all(card):
    """A draw of the pack's pictures, 8 a frame, amounts and labels as they come: no wrong read, nearly none unread
    (pictures alike within the tolerance are told by their first: the same picture's other names are no mistake)."""
    p, rng = S.pack(), np.random.default_rng(11)
    got = {"right": 0, "unread": 0}
    wrong = []
    for _ in range(12):
        cells = {}
        for k in range(8):
            cls = int(rng.integers(len(p.content)))
            item = p.member(cls)["kind"] == "item"
            cells[k] = (cls, int(rng.choice([0, 1, 9, 47, 100, 288, 1111])) if item else None, int(rng.integers(len(p.lab_key))))
        f = _bar(cells)
        cs = _slots(card)
        cs.update(_k(card, f))
        for k, (cls, amount, li) in cells.items():
            r = cs.reads[k]
            if r is None or r[1] is None:
                got["unread"] += 1
                continue
            m = p.member(cls)
            alike = [c for c in range(len(p.content)) if [p.member(c)["kind"], p.member(c)["id"]] == r[1][:2]]
            same = r[1][:2] == [m["kind"], m["id"]] or any(
                np.abs(p.composite(k, c).astype(int) - p.composite(k, cls).astype(int)).max() <= 12 for c in alike)
            if same and r[1][2] == amount and r[0] == p.lab_key[li]:
                got["right"] += 1
            else:
                wrong.append((k, cls, amount, p.lab_key[li], r))
    assert wrong == []
    assert got["unread"] <= 2, got


def _counted(cs):
    """Every full search of `cs`, by cell."""
    seen, search = [], cs._search
    cs._search = lambda i, crop: (seen.append(i), search(i, crop))[1]
    return seen


def _shade(f, k, rows):
    """A cooldown over cell k: its first `rows` rows darkened."""
    f = f.copy()
    x, y = S.pack().cells[k]
    f[y:y + rows, x:x + S.CELL] = f[y:y + rows, x:x + S.CELL] // 2
    return f


def test_a_cell_under_a_cooldown_is_searched_in_full_once_a_second():
    card = space.Card(263, "cpu")
    cs = _slots(card)
    f = frame_of("quick_100")
    key = S.DEFAULT_KEYS[2][4]                                             # (ctrl: Power Strike)
    cs.update(_k(card, f), t=0.0)
    want = cs.facts()
    n = _counted(cs)
    for i in range(1, 76):                                                 # 2.5 s of a cooldown sweeping at 30 looks a second
        cs.update(_k(card, _shade(f, 4, 1 + i % 30)), t=i / 30)
        got = cs.facts()
        assert got[key] is None                                            # never a guess, and still named by its key
        assert {k: v for k, v in got.items() if k != key} == {k: v for k, v in want.items() if k != key}
    assert n == [4, 4, 4]                                                  # at 0.03, 1.03 and 2.03 s
    cs.update(_k(card, f), t=76 / 30)                                      # over: read at once, with no search
    assert cs.facts() == want and len(n) == 3


def test_a_cell_left_unsearched_is_searched_when_its_second_is_over_though_it_did_not_change():
    card = space.Card(263, "cpu")
    cs = _slots(card)
    f = frame_of("quick_100")
    cs.update(_k(card, f), t=0.0)
    cs.update(_k(card, _shade(f, 4, 20)), t=0.1)                           # searched: nothing
    skill = next(c for c in range(len(S.pack().content)) if S.pack().member(c)["kind"] == "skill")
    kg = _k(card, _bar({4: (skill, None, 4)}))
    cs.update(kg, t=0.5)                                                   # another picture on the key: not searched yet
    assert cs.reads[4] is None or cs.reads[4][1] is None
    cs.update(kg, t=0.9)
    assert cs.reads[4] is None or cs.reads[4][1] is None
    cs.update(kg, t=1.2)                                                   # the same pixels, the second over: searched
    assert cs.reads[4] is not None and cs.reads[4][1] is not None


def test_a_changed_amount_and_a_new_run_wait_for_nothing():
    card = space.Card(263, "cpu")
    p = S.pack()
    cs = _slots(card)
    item = next(c for c in range(len(p.content)) if p.member(c)["kind"] == "item")
    n = _counted(cs)
    for i, amount in enumerate((100, 99, 98, 9)):
        cs.update(_k(card, _bar({5: (item, amount, 5)})), t=i / 30)
        assert cs.reads[5][1][2] == amount
    assert sorted(n) == list(range(8))                                     # the first look's 8 cells alone
    cs.update(_k(card, _shade(_bar({5: (item, 9, 5)}), 5, 12)), t=100.0)
    cs.update(_k(card, _shade(_bar({5: (item, 9, 5)}), 5, 13)), t=3.0)    # the clock began again: searched now
    assert n[8:] == [5, 5]


def test_the_searchs_first_look_drops_no_content_that_fits(card):
    """`_contents` against the whole comparison: the same contents in the same order, on cells that show one (clean, a few
    pixels covered) and on cells that show none (a cooldown's shade, noise)."""
    cs, p, rng = _slots(card), S.pack(), np.random.default_rng(3)
    some = 0
    for j in range(60):
        k, cls = int(rng.integers(8)), int(rng.integers(-1, len(p.content)))
        c = cs._cell(k, p.expect(k, cls, [], int(rng.integers(len(p.lab_key)))))
        if j % 4 == 1:                                                     # a speck over the rows
            c[16, 5:5 + j % 7] += 40
        elif j % 4 == 2:
            c = c * 0.6
        elif j % 4 == 3:
            c = rng.uniform(0, 255, c.shape).astype(np.float32)
        fp = cs.fp[(p.cells[k][0] + card.p) & 1]
        n = (np.abs(fp - c[S.FP_ROWS][None]).max(3) <= cs.tol).mean((1, 2))
        want = [int(q) - 1 for q in np.flatnonzero(n >= 0.97)]
        assert cs._contents(k, c) == want
        some += bool(want)
    assert some >= 20


# ---------------------------------------------------------------------------------------------------- the HP meters
def _read_meters(card, f, at):
    bgr = card.to_bgr(_k(card, f))
    return R.CardMeters(MOBS).read(bgr, at)


@pytest.mark.parametrize("green, lost_r", [(26, 220), (3, 0), (46, 220), (0, 220), (17, 90)])
def test_a_meter_is_found_at_its_place_with_its_fill(card, green, lost_r):
    for x in (574, 575):
        got = _read_meters(card, draw(frame(), x, 330, green, lost_r), fit((x + 26, 400, "stand_0", "left")))
        assert [(m[0], m[1], m[2], m[4]) for m in got] == [(x, 330, round(green / 46, 4), (0,))]


def test_a_meter_cut_by_the_screens_side_and_none_where_there_is_none(card):
    got = _read_meters(card, draw(frame(), -20, 330, 30), fit((6, 400, "stand_0", "left")))
    assert got and got[0][:3] == (-20, 330, round(30 / 46, 4))
    assert _read_meters(card, frame(), fit((600, 400, "stand_0", "left"))) == []


# ---------------------------------------------------------------------------------------------------- the name tags
def _tagged(x, y):
    """A player's tag as the client draws one: light letters on a darkened box over a mid-grey world."""
    f = np.full((768, 1366, 3), 130, np.uint8)
    f[y:y + 15, x:x + 62] = 45
    for i in range(7):                                                     # seven thin separate letters
        cx = x + 5 + 8 * i
        f[y + 3:y + 12, cx] = 255
        f[y + 3 + i % 3, cx:cx + 4] = 255
    return f


def test_a_players_tag_is_found_where_it_is_natively(card):
    for x in (500, 501):
        f = _tagged(x, 300)
        want = T.find_tags(f)
        assert len(want) == 1
        k = _k(card, f)
        got = T.find_tags(card.to_bgr(k), text=R.glyphs(torch.from_numpy(k)).numpy())
        assert len(got) == 1 and max(abs(a - b) for a, b in zip(got[0], want[0])) <= 2


def test_the_hosts_tag_reader_is_as_it_was():
    f = _tagged(400, 200)
    hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
    assert T.find_tags(f) == T.find_tags(f, text=T.text_mask(f, hsv)) == T.find_tags(f, None, None)
