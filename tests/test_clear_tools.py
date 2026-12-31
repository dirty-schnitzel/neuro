"""The clearing loop's measuring tools (tools/brain/clear_parts.py, clear_runs.py): how a visit is cut into its parts, on small stories told by hand; the sums; the runner's guards. No run is made."""
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path += [str(REPO / "tools" / "brain")]
import clear_parts as P  # noqa: E402
import clear_runs as R  # noqa: E402

LEFT, RIGHT = -1, 1


def seconds(v, *names):
    return [round(v[n], 6) for n in names]


# ---- visits -----------------------------------------------------------------------------------------------------------------
def test_a_visit_goes_on_until_another_ground_is_stood_on():
    t = np.arange(12) * 0.1
    g = [1, 1, 1, None, None, 1, 1, 1, None, 2, 2, 2]              # a jump on the spot is no end
    assert P.visits(t, g) == [(1, 0, 7), (2, 9, 11)]


def test_a_touch_of_a_floor_is_no_visit():
    t = np.arange(12) * 0.1
    g = [1, 1, 1, None, 2, 2, None, 1, 1, 1, None, None]            # 0.1 s on 2: the stay on 1 goes on
    assert P.visits(t, g) == [(1, 0, 9)]


# ---- the cut ----------------------------------------------------------------------------------------------------------------
def test_every_second_of_a_visit_is_in_one_part():
    casts = [(11.0, 0.7, RIGHT), (12.0, 0.7, RIGHT), (12.7, 0.7, LEFT), (15.0, 0.7, LEFT), (16.0, 0.7, LEFT)]
    near = {11.7: [50.0], 12.7: [-50.0], 13.4: [], 15.7: [40.0, -90.0]}
    v = P.cut(10.0, 18.0, casts, hits=[15.8], near=lambda t: near[round(t, 3)])
    assert seconds(v, "to the first shot", "swings", "gap: mob ahead", "gap: none in reach", "gap: mob behind only", "gap: hit", "after the last shot") == [1.0, 3.5, 0.3, 1.6, 0.0, 0.3, 1.3]
    assert sum(v[k] for k in P.SMALL) == pytest.approx(8.0)
    assert seconds(v, "gap: the next shot to the same side", "gap: the next shot to the other side") == [1.9, 0.0]        # (the turn had no gap: a held key)


def test_a_mob_behind_and_the_turn_to_it():
    v = P.cut(0.0, 5.0, [(0.5, 0.6, RIGHT), (1.5, 0.6, LEFT)], near=lambda t: [-120.0])
    assert seconds(v, "gap: mob behind only", "gap: the next shot to the other side") == [0.4, 0.4]


def test_casts_closer_than_a_swing_count_the_time_once():
    v = P.cut(0.0, 3.0, [(0.0, 0.7, RIGHT), (0.6, 0.7, RIGHT)], near=lambda t: [])
    assert seconds(v, "swings", "after the last shot") == [1.3, 1.7]


def test_the_last_swing_goes_on_past_the_visit():
    v = P.cut(0.0, 3.0, [(2.8, 0.7, RIGHT)])
    assert seconds(v, "to the first shot", "swings", "after the last shot") == [2.8, 0.2, 0.0]


def test_no_mobs_kept_says_so_and_the_side_of_the_next_shot_stays_known():
    v = P.cut(0.0, 3.0, [(0.0, 0.7, RIGHT), (1.0, 0.7, RIGHT)])
    assert np.isnan(v["gap: mob ahead"]) and v["gap: the next shot to the same side"] == pytest.approx(0.3)


def test_a_visit_without_a_shot_has_its_own_row():
    v = P.cut(0.0, 3.0, [])
    a = P.row(v, 3.0, 0, 0, 1, False)
    assert (a[P.AT["to the first shot"]], a[P.AT["no shot at all"]], a[P.AT["to the first shot, visits with one"]], a[P.AT["visits without a shot"]]) == (3.0, 3.0, 0.0, 1.0)


@pytest.mark.parametrize("shots", [0, 2])
def test_a_climb_that_came_back_is_taken_out_of_the_time_it_was_in(shots):
    casts = [(0.0, 0.7, RIGHT), (0.7, 0.7, RIGHT)][:shots]
    a = P.row(P.cut(0.0, 9.0, casts), 9.0, shots, 1, 1, False, climbed=5.0)
    left = a[P.AT["after the last shot, by himself"]] if shots else a[P.AT["no shot at all"]]
    assert a[P.AT["a climb that came back, no shot after"]] == 5.0 and left == pytest.approx(9.0 - 1.4 * bool(shots) - 5.0)
    assert sum(a[P.AT[k]] for k in P.APART) == pytest.approx(9.0) == pytest.approx(sum(a[P.AT[k]] for k in P.SMALL))


@pytest.mark.parametrize("hit, y, rope, thrown", [(10.1, 80.0, False, True), (9.9, 100.0, False, True), (10.6, 300.0, False, False), (10.3, 60.0, True, False), (11.5, 90.0, False, False), (9.0, 100.0, False, False)],
                         ids=["in our jump", "standing", "dropped down already", "up a rope", "we stand elsewhere", "long before"])
def test_thrown_off(hit, y, rope, thrown):
    assert P.thrown_off(10.0, 100.0, 11.0, [hit], lambda t: y, lambda a, b: rope) is thrown


def story():
    """Bottom (0), up on 1 with a shot, a kill and a climb that comes back, on to 2, back to 0. A look is 0.1 s."""
    t = np.arange(120) / 10
    g, place, y = [0] * 120, np.full(120, "s"), np.full(120, 100.0)
    g[20:30], place[20:30] = [None] * 10, "a"
    g[30:80], y[30:80] = [1] * 50, 0.0
    g[60:70], place[60:70] = [None] * 10, "r"
    g[80:100], y[80:100] = [2] * 20, -100.0
    return P.Hunt("story", 1, t, np.zeros(120), y, place, g, np.ones(120, bool), [(3.5, 0.6, RIGHT), (4.5, 0.6, RIGHT)], np.array([4.9]), np.array([]), lambda i: [100.0], lambda k, s: 2)


def test_the_rows_of_a_hunt():
    a = P.rows_of(story(), {1, 2})
    assert a[:, P.AT["visits"]].sum() == 2 and a[:, P.AT["kills"]].tolist() == [1, 0]
    assert [round(a[0, P.AT[k]], 6) for k in ("to the first shot", "swings", "gap: mob ahead", "after the last shot, by himself", "a climb that came back, no shot after")] == [0.5, 1.2, 0.4, 0.9, 1.9]


def test_a_visit_with_a_hole_in_it_is_left_out():
    h = story()
    h.play[45] = False
    assert P.rows_of(h, {1, 2})[:, P.AT["kills"]].tolist() == [0]


# ---- the sums ---------------------------------------------------------------------------------------------------------------
def made(rng, n, kills):
    a = np.zeros((n, len(P.COLUMNS)))
    a[:, [P.AT[k] for k in P.APART]] = rng.random((n, len(P.APART)))
    a[:, P.AT["seconds"]], a[:, P.AT["visits"]] = a[:, [P.AT[k] for k in P.APART]].sum(1), 1
    a[:, P.AT["mobs at arrival"]], a[:, P.AT["kills"]] = rng.integers(0, 7, n), rng.integers(1, kills, n)
    return a


def test_fewer_and_slower_make_the_whole_difference():
    rng = np.random.default_rng(0)
    b, u = made(rng, 50, 3).sum(0), made(rng, 60, 6).sum(0)
    fewer, slower = P.fewer_or_slower(b, u)
    assert fewer > 0 and fewer + slower == pytest.approx(P.a_kill(b)[P.AT["seconds"]] - P.a_kill(u)[P.AT["seconds"]])
    twice = b.copy()
    twice[P.AT["kills"]] *= 2
    assert P.fewer_or_slower(b, b) == pytest.approx((0, 0)) and P.fewer_or_slower(b, twice)[0] > 0


def test_the_same_mobs():
    rng = np.random.default_rng(0)
    b, u = made(rng, 80, 3), made(rng, 60, 6)
    B, U = (P.by_class(a, np.ones((1, len(a))))[0] for a in (b, u))
    assert B.sum(0) == pytest.approx(b.sum(0)) and P.as_met(U, U) == pytest.approx(u.sum(0))
    met = P.as_met(B, U)
    assert met[P.AT["visits"]] == pytest.approx(60)
    assert P.strata(b).max() == P.MOST


def test_one_ground_under_another_is_raised():
    of, name, want = P.grounds(10003111)
    assert {name[k] for k in want} == {"37", "43", "47/83", "50", "96/100"} and of[17] == of[60] not in want
    assert {P.grounds(10003111, w)[1][k] for w in ("short",) for k in P.grounds(10003111, w)[2]} == {"37", "43", "50", "96/100"}


# ---- the runner -------------------------------------------------------------------------------------------------------------
def test_the_words_of_the_command():
    assert list(R.seeds_of("3-5")) == [3, 4, 5] and list(R.seeds_of("7")) == [7]
    assert R.tuned(["utility.answer_turn=false", "utility.x=1.5"]) == {"utility.answer_turn": False, "utility.x": 1.5}
    for bad in ("answer_turn=false", "utility.answer_turn", "utility.answer_turn=False"):
        with pytest.raises(SystemExit):
            R.tuned([bad])


def test_a_live_hunt_is_seen_and_a_simulated_one_is_not(tmp_path):
    d = tmp_path / "runs" / "card_hunt" / "1"
    d.mkdir(parents=True)
    assert R.hunt_on([tmp_path]) is None
    (d / "ticks.jsonl").write_text("")
    assert R.hunt_on([tmp_path]) == str(d)
    os.utime(d / "ticks.jsonl", (time.time() - 400,) * 2)
    assert R.hunt_on([tmp_path]) is None
    os.utime(d / "ticks.jsonl")
    (d / "simulated.json").write_text("{}")
    assert R.hunt_on([tmp_path]) is None


def test_an_arm_keeps_its_code_and_settings(tmp_path):
    R.signed_on(tmp_path, "a", {"side": "1", "settings": {}})
    R.signed_on(tmp_path, "a", {"side": "1", "settings": {}})
    R.signed_on(tmp_path, "b", {"side": "2", "settings": {}})
    with pytest.raises(SystemExit, match="side was 1, is 2"):
        R.signed_on(tmp_path, "a", {"side": "2", "settings": {}})


def test_a_run_without_its_pickle_is_made_again(tmp_path):
    (tmp_path / "runs").mkdir()
    (tmp_path / "rows.jsonl").write_text("".join(json.dumps({"arm": "a", "seed": s}) + "\n" for s in (1, 2)))
    (tmp_path / "runs" / "a_2.pkl").write_bytes(b"")
    assert set(R.rows_of(tmp_path)) == {("a", 2)}


def test_the_jackknife_of_a_mean_is_students_interval():
    from neuro.sim.experiment import t_limit
    rng = np.random.default_rng(0)
    A, B = rng.random((9, 1)), rng.random((9, 1))
    d, h = R.jackknife(lambda a, b: (b[0] - a[0]) / 9, np.hstack([A, np.ones((9, 1))]), np.hstack([B, np.ones((9, 1))]), t_limit)
    f = lambda a, b: b[0] / b[1] - a[0] / a[1]                       # noqa: E731
    whole, half = R.jackknife(f, np.hstack([A, np.ones((9, 1))]), np.hstack([B, np.ones((9, 1))]), t_limit)
    assert (whole, half) == pytest.approx(R.student((B - A)[:, 0], t_limit)) and whole == pytest.approx(d)
    assert R.jackknife(f, np.hstack([A, np.ones((9, 1))]), np.hstack([A, np.ones((9, 1))]), t_limit) == pytest.approx((0, 0))
