"""When a rest falls due and how long it is (brain/utility/rest.py `Bank`; PLAN-utility B10, step 5's row "The bank"): 1,500 drawn hunts of 165
minutes with waits, late starts and rests cut short, fixed seeds - and broken banks, each of which the same rows must refuse."""
import math
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pytest

from neuro.brain.utility import style as styles
from neuro.brain.utility.rest import Bank
from neuro.config import Config
from neuro.humanize import Humanizer

HUNTS, MINUTES, STEP = 1500, 165, 2.0
STYLE = styles.load("user")


def bank(seed, L=1.0, **cfg):
    c = Config().utility
    for k, v in cfg.items():
        assert hasattr(c, k), k
        setattr(c, k, v)
    return Bank(STYLE.rest, c, Humanizer(0.25, seed), L)


def hunt(seed, L=1.0, kind="", minutes=MINUTES):
    """[(when, its length, the time outside rests before it)] of one hunt: a third of them wait a lot; a rest begins up to 25 s after it is
    due (the lull, the way) and one in twenty is cut short."""
    b = bank(seed, L)
    r = np.random.default_rng(10_000 + seed)
    share = r.choice([0.0, 0.5, 0.8]) if seed % 3 == 0 else 0.0          # of the time outside rests: waiting
    if kind == "half" or kind == "double":
        fill = b.fill
        b.fill = lambda dt: fill(dt * (0.5 if kind == "half" else 2.0))
    t = out = 0.0
    rests = []
    while t < 60 * minutes:
        b.run(STEP, playing=r.random() >= share, paid=r.random() < 0.3)
        t, out = t + STEP, out + STEP
        if kind == "clock":
            if out < 600 * r.uniform(0.95, 1.05):
                continue
        elif not b.due:
            continue
        late = r.uniform(0, 25)
        b.run(late, playing=True)
        t, out = t + late, out + late
        secs = b.length * (r.random() if r.random() < 0.05 else 1.0)
        if kind == "one length":
            secs = 45.0
        if t + secs > 60 * minutes:
            break
        rests.append((t, secs, out))
        b.rested(secs)
        t, out = t + secs, 0.0
    return rests


def numbers(hunts, minutes=MINUTES):
    share = np.array([sum(x[1] for x in h) / (60 * minutes) for h in hunts])
    ln = np.array([x[1] for h in hunts for x in h])
    play = np.array([x[2] for h in hunts for x in h[1:]])
    return {"inside": float(((share >= 0.05) & (share <= 0.09)).mean()), "longest": float(ln.max()), "at the cap": float((ln > 89.5).mean()),
            "sd of ln length": float(np.log(ln).std()), "least play": float(play.min()), "cv of play": float(play.std() / play.mean()),
            "an hour": len(ln) / len(hunts) / (minutes / 60)}


def passes(n) -> bool:
    return (n["inside"] >= 0.97 and n["longest"] <= 90.0 and n["at the cap"] < 0.02 and n["sd of ln length"] >= 0.5 and n["least play"] >= 80.0
            and n["cv of play"] >= 0.65)


def _hunt(a):
    return hunt(*a)


def test_the_share_the_lengths_and_the_stretches_between_them():
    with ProcessPoolExecutor(4) as pool:
        n = numbers(list(pool.map(_hunt, [(s,) for s in range(HUNTS)], chunksize=50)))
    print(n)
    assert passes(n), n
    assert 5.0 < n["an hour"] < 7.5                                 # (the user: 6.8 an hour of play)


@pytest.mark.parametrize("kind", ["half", "double", "clock", "one length"])
def test_a_broken_bank_is_refused_by_the_same_rows(kind):
    n = numbers([hunt(s, kind=kind) for s in range(60)])
    assert not passes(n), n
    if kind in ("half", "double"):
        assert n["inside"] < 0.2
    if kind == "clock":
        assert n["cv of play"] < 0.1


def test_a_length_over_the_cap_is_drawn_again_never_cut():
    b = bank(3)
    ln = []
    for _ in range(4000):
        ln.append(b.length)
        b.rested(b.length)
    lo, hi = Config().utility.rest_length_s
    assert lo <= min(ln) and max(ln) <= hi and np.mean(np.array(ln) > hi - 0.5) < 0.02
    assert np.median(ln) == pytest.approx(35, abs=4)                # the user's lengths under the cap


def test_never_before_eighty_seconds_of_play_waits_not_counted_nor_without_exp():
    b = bank(1)
    b.have = 1e6
    b.run(79.0, playing=True, paid=True)
    assert not b.due
    b.run(500.0, playing=False)                                     # a wait
    assert not b.due
    b.run(1.5, playing=True)
    assert b.due
    b = bank(1)
    b.have = 1e6
    b.run(200.0, playing=True)
    assert not b.due                                                # no EXP since the last one
    b.run(0.1, playing=True, paid=True)
    assert b.due


def test_waits_fill_the_bank_like_play():
    a, b = bank(5), bank(5)
    a.run(300.0, playing=True)
    b.run(300.0, playing=False)
    assert a.have == b.have > 0 and a.play > b.play == 0


def test_what_was_rested_is_taken_out_so_a_rest_cut_short_brings_the_next_sooner():
    full, cut = bank(7), bank(7)
    for b, secs in ((full, 60.0), (cut, 5.0)):
        b.have = 60.0
        b.rested(secs)
    assert cut.have - full.have == pytest.approx(55.0) and cut.play == 0 and not cut.paid


def test_the_share_is_drawn_again_every_half_to_whole_hour():
    b = bank(11)
    seen = []
    for _ in range(6 * 3600):
        b.run(1.0, playing=True)
        if not seen or seen[-1][1] != b.share:
            seen.append((b.t, b.share))
    gaps = np.diff([t for t, _ in seen])
    assert len(seen) >= 6 and all(0.05 <= p <= 0.09 for _, p in seen) and 1799 <= gaps.min() and gaps.max() <= 3601


def test_the_dial_scales_the_share_and_at_nought_it_never_rests():
    a, b, never = bank(2), bank(2, L=0.5), bank(2, L=0.0)
    for x in (a, b, never):
        x.run(1000.0, playing=True, paid=True)
    p = a.share
    assert a.have == pytest.approx(1000 * p / (1 - p)) and b.have == pytest.approx(1000 * p / 2 / (1 - p / 2))
    never.run(1e5, playing=True, paid=True)
    assert never.have == 0 and not never.due


def test_the_test_mode_rests_short_and_often():
    b = bank(4, rest_test=True)
    plays, lengths = [], []
    for _ in range(200):
        t = 0.0
        while not b.due:
            b.run(0.5, playing=True, paid=False)
            t += 0.5
        plays.append(t)
        lengths.append(b.length)
        b.rested(b.length)
    assert 40 <= min(plays) and max(plays) <= 70.5 and 10 <= min(lengths) and max(lengths) <= 25 and math.isclose(np.mean(lengths), 17.5, abs_tol=1)


def test_the_style_names_what_the_rest_part_lacks():
    raw = {**STYLE.raw}
    for bad in ({}, {"length_ln": [3.9], "top_px": [70], "cheapest": 0.6}, {"length_ln": [3.9, 1], "top_px": [], "cheapest": 0.6},
                {"length_ln": [3.9, 1], "top_px": [70]}):
        with pytest.raises(styles.StyleError, match="rest"):
            styles.parse({**raw, "rest": bad})
    assert styles.parse({k: v for k, v in raw.items() if k != "rest"}).rest is None
