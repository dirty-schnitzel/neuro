"""The figures of a hunt (neuro/sim/measures.py, PLAN-simulator step 6): each definition on a small story told by hand, and one hunt of the bot's counted a second time by tools/sim/s6_count.py, which
shares no line with it."""
import functools
import json
import sys
from pathlib import Path

import numpy as np
import pytest

from neuro.sim import events as E
from neuro.sim import measures as M
from neuro.sim import rules as R
from neuro.sim.look import Eye, view_at
from neuro.sim.run import Run
from neuro.sim.settings import Character, Mobs, Player, Settings
from neuro.sim.world import World

REPO = Path(__file__).resolve().parents[1]
sys.path += [str(REPO / "tools" / "sim"), str(REPO / "tools" / "brain")]
import s6_count  # noqa: E402

HG2 = 10001011
LONG, OTHER = 16, 58                    # two long floors of Henesys Hunting Ground II, no plain walk between them
SLIME, STUMP = 7, 6


def about(seconds=60.0, **kw) -> M.Facts:
    return M.Facts(**{**dict(map=HG2, seconds=seconds, cost=10, fill=13, round_s=7.0, potions={"hp": "Meat", "mp": "Blue Potion"}, always=[], level=15, into=100, reach=250.0), **kw})


def cast(t, n=1, node=LONG, target=1, dry=False, held=False):
    """A throw of two stars at t."""
    return [E.Cast(t, n, held, 1, 0.0, 0.0, 0.7, False, node), *([] if dry else [E.Target(t + 0.06, n, target, 100.0, (t + 0.7, t + 0.8))]),
            E.Release(t + 0.3, n, 0.0, 0.0, 1, None if dry else target, 100.0, (t + 0.7, t + 0.8), 1)]


def kill(t, n=1, kind=SLIME, exp=12, mob=1):
    return [E.Star(t, n, mob, 1, False, 0.0, 0.0, 30, False), E.Star(t + 0.1, n, mob, 2, False, 0.0, 0.0, 50, True), E.Kill(t + 0.1, n, mob, kind, exp, 1)]


def looks(*legs, fps=30.0):
    """legs: (until, place, node, x at its end[, a mob in reach]); it begins at 0 s, x 0."""
    out, t0, x0, i = [], 0.0, 0.0, 0
    for until, place, node, x1, *near in legs:
        while i / fps < until - 1e-9:
            t = i / fps
            out.append(M.Look(t, x0 + (x1 - x0) * (t - t0) / (until - t0), 0.0, place, node, 10, 4, bool(near and near[0])))
            i += 1
        t0, x0 = until, x1
    return out


PLAY = [(0.0, "attack", True), (0.1, "attack", False)]


def figures(events, facts=None, looks=None, keys=(), lines=None):
    return M.measure(sorted(events, key=lambda e: e.t), facts or about(), looks, keys, lines)["figures"]


# ---- the counts -------------------------------------------------------------------------------------------------------------
def test_kills_and_exp_an_hour_and_what_they_are_made_of():
    ev = [*cast(1.0, 1), *kill(1.7, 1), *cast(3.0, 2, node=OTHER, target=2), *kill(3.7, 2, STUMP, 10, 2), *cast(5.0, 3, dry=True)]
    m = M.measure(sorted(ev, key=lambda e: e.t), about(120.0))
    q = m["figures"]
    assert (q["kills an hour"], q["EXP an hour"]) == (60.0, 660.0) and m["hours"] == pytest.approx(1 / 30)
    assert m["by"]["kills an hour, by kind"] == {"Slime": 30.0, "Stump": 30.0} and m["by"]["EXP an hour, by floor"] == {"16": 360.0, "58": 300.0}
    assert q["casts a kill"] == 1.5 and q["casts that hit nothing, %"] == pytest.approx(100 / 3) and q["damage a cast"] == pytest.approx(160 / 3) and q["stars an hour"] == 180.0
    assert q["MP of the casts an hour"] == 900.0 and q["spawn capacity used, %"] == pytest.approx(100 * 2 / (13 * 120 / 7))
    assert q["hours to the next level"] == pytest.approx((R.exp_to_next(15) - 100) / 660)
    assert q["shooting, % of the time"] is None and q["mobs alive"] is None         # (nobody watched)


def test_a_punch_is_a_cast_with_no_star_and_no_mp():
    ev = [*cast(1.0, 1), *kill(1.7, 1), E.Cast(3.0, 2, False, 1, 0.0, 0.0, 0.7, False, LONG), E.Target(3.06, 2, 2, 20.0, (3.4,)), E.Star(3.4, 2, 2, 1, False, 0.0, 0.0, 9, False, True)]
    q = figures(ev)
    assert (q["casts a kill"], q["casts that are a punch, %"], q["casts that hit nothing, %"], q["damage a cast"], q["stars an hour"]) == (1.0, 50.0, 0.0, 44.5, 120.0)


def test_touches_hits_and_hp():
    ev = [*cast(1.0), *kill(1.7), E.Touch(5.0, 3, SLIME, False, 0, 0.0, 0.0, 0), E.Touch(9.0, 3, SLIME, True, 30, 0.0, 0.0, 25), E.Drink(10.0, "hp", 100, 0, 25, 0), E.Drink(11.0, "mp", 0, 200, 0, 60),
          E.Recover(12.0, 10, 0), E.Recover(13.0, 0, 3)]
    m = M.measure(ev, about())
    q = m["figures"]
    assert (q["touches a kill"], q["hits a minute"], q["HP lost an hour"], q["HP given back an hour"], q["potions an hour"]) == (2.0, 1.0, 1500.0, 2100.0, 120.0)
    assert m["by"]["potions an hour, by item"] == {"Meat": 60.0, "Blue Potion": 60.0}


def test_with_no_kill_what_is_a_kill_is_not_to_be_had():
    q = figures([*cast(1.0, dry=True)], looks=looks((60.0, "s", LONG, 0.0)), keys=[(t, "left", d) for t in range(0, 60, 5) for d in (True, False)])
    assert (q["kills an hour"], q["casts a kill"], q["touches a kill"], q["px a kill"], q["hours to the next level"], q["already walking at the last kill"]) == (0.0, None, None, None, None, None)


# ---- hunting time -----------------------------------------------------------------------------------------------------------
def test_hunting_time_ends_at_a_death():
    ev = [*cast(1.0), *kill(1.7), E.Touch(30.0, 3, SLIME, True, 99, 0.0, 0.0, 99), E.Death(30.0), *cast(40.0, 2), *kill(40.7, 2)]
    m = M.measure(ev, about(60.0))
    assert m["hours"] == pytest.approx(30 / 3600) and m["figures"]["kills an hour"] == 120.0 and m["figures"]["deaths"] == 1


def test_a_stretch_of_8_seconds_with_no_key_of_play_is_a_rest_and_the_time_closes_over_it():
    walk = lambda a, b: [(a, "left", True), (b, "left", False)]                 # noqa: E731
    keys = [*walk(0.0, 10.0), (15.0, "hp", True), (15.1, "hp", False), (17.0, "hide", True), (17.1, "hide", False), *walk(20.0, 30.0), *walk(37.9, 60.0)]
    ev = [E.Buff(5.0, "Haste", 15.0), E.Buff(15.0, "Haste", None), *cast(21.0), *kill(21.7)]
    seen = looks((10.0, "s", LONG, -900.0), (20.0, "r", 0, -900.0), (30.0, "s", LONG, 0.0), (60.0, "s", LONG, -900.0))
    m = M.measure(ev, about(), seen, keys)
    assert M.rests(keys, 60.0) == [(10.0, 20.0)] and m["hours"] == pytest.approx(50 / 3600) and m["rests"] == 1             # (7.9 s with none is no rest)
    assert m["figures"]["on ropes, %"] < 0.5 and m["by"]["a buff's share of the time, %"] == {"Haste": pytest.approx(10.0)}
    assert m["figures"]["px a kill"] == pytest.approx(2700, abs=60)


def test_a_buffs_share_from_its_begin_to_its_end():
    ev = [E.Buff(6.0, "Haste", 36.0), E.Buff(20.0, "Haste", 50.0), E.Buff(50.0, "Haste", None), E.Buff(54.0, "Claw Booster", 99.0)]
    assert M.measure(ev, about(always=["Meso Up"]))["by"]["a buff's share of the time, %"] == {"Haste": pytest.approx(100 * 44 / 60), "Claw Booster": pytest.approx(10.0), "Meso Up": 100.0}


# ---- the time ---------------------------------------------------------------------------------------------------------------
def times(q) -> dict:
    return {k.split(",")[0]: round(q[k] * 0.6, 1) for k in q if k.split(",")[0] in ("shooting", "travelling", "walking up", "waiting", "on ropes", "else")}


def test_what_each_second_goes_to():
    """60 s: 10 walking to a cast, 0.3 of its jump, 0.7 of its swing, then to a rope, 5 on it, along the next floor to a mob that is waited for and shot, a buff, and a hit's flight."""
    seen = looks((10.3, "s", LONG, 1000.0), (11.0, "a", 0, 1050.0), (20.0, "s", LONG, 2000.0), (22.0, "a", 0, 2100.0), (27.0, "r", 0, 2100.0), (35.0, "s", OTHER, 3000.0), (40.0, "s", OTHER, 3000.0),
                 (55.0, "s", OTHER, 3000.0), (56.0, "a", 0, 2950.0), (60.0, "s", OTHER, 2000.0))
    ev = [*cast(10.3, 1), *cast(40.0, 2, OTHER), E.Act(50.0, "Haste", 50.9, 1, 0), E.Touch(55.0, 5, SLIME, True, 10, 0.0, 0.0, 10), E.Landing(56.0, OTHER, 0.0, 0.0, "thrown"), *cast(59.0, 3, OTHER)]
    keys = [(10.0, "jump", True), (10.1, "jump", False), *((float(t), "right", d) for t in range(0, 60, 4) for d in (True, False))]
    q = times(figures(ev, looks=seen, keys=keys))
    assert q["on ropes"] == 5.0 and q["shooting"] == pytest.approx(1.0 + 0.7 + 0.7, abs=0.1) and q["else"] == pytest.approx(1.9, abs=0.1)
    assert q["travelling"] == pytest.approx(9.0 + 2.0 + 0.3, abs=0.2)           # (to the rope, and after the last cast)
    assert q["waiting"] == pytest.approx(5.0 + 15.0 - 0.7 - 0.9, abs=0.3) and q["walking up"] == pytest.approx(10.0 + 8.0 + 3.0, abs=0.4) and sum(q.values()) == pytest.approx(60, abs=0.3)


def test_a_stand_of_0_3_s_is_waiting_wherever_it_falls_on_the_grid():
    """Ten looks, from the first to the last 0.30 s; nine are none. (Until 2026-12-28 the last digit of the difference decided: some four in ten of them were none.) A rest before it, its time closed up, changes nothing."""
    for cuts in ([], [(1.2345, 10.7312)], [(0.51, 8.93), (9.4, 20.0061)]):
        clock, wrong = M.Clock(cuts), []
        for at in range(700, 9700, 3):
            t = np.array([clock(k / 30) for k in range(at, at + 14)])
            for n in (9, 10):
                place = np.array(["a"] * 2 + ["s"] * n + ["a"] * (12 - n))
                q = M.shares(t, np.zeros(14), place, [LONG] * 14, [], [], [])["waiting"]
                if q != pytest.approx(10 / 14 if n == 10 else 0.0):
                    wrong.append((at, n))
        assert not wrong, f"{len(wrong)} of 6000 after {len(cuts)} rests, {wrong[:5]}"


def test_floor_changes_visits_and_the_kills_in_them():
    """LONG, a hop on it, OTHER with a stand of 0.1 s nobody counts, LONG: two changes, three visits."""
    seen = looks((10.0, "s", LONG, 500.0), (10.5, "a", 0, 550.0), (20.0, "s", LONG, 900.0), (21.0, "a", 0, 950.0), (41.0, "s", OTHER, 1900.0), (42.0, "a", 0, 1950.0), (42.1, "s", LONG, 1950.0),
                 (43.0, "a", 0, 2000.0), (60.0, "s", LONG, 2500.0))
    ev = [*cast(5.0, 1), *kill(5.7, 1), *cast(19.9, 2), *kill(21.7, 2), *cast(30.0, 3, OTHER), *kill(30.7, 3)]
    q = figures(ev, looks=seen, keys=PLAY + [(float(t), "right", d) for t in range(0, 60, 4) for d in (True, False)])
    assert (q["floor changes a minute"], q["changes between long floors a minute"], q["kills a visit of a long floor"]) == (2.0, 2.0, 1.0)      # (the second kill: of the floor its key was pressed on)
    assert q["length of such a visit, s"] == pytest.approx(20.0, abs=0.1)


def test_a_walk_from_one_node_to_the_next_of_a_joined_floor_is_no_change():
    """The Murky Swamp II: 47 and 83 are one floor. (Until 2026-12-28 each node was a floor of its own here, and tools/brain/sim_exam.py had it right.)"""
    of, g = M.grounds(10003111), np.arange(0, 6, 0.05)
    assert of[47] == of[83] != of[43]
    node = np.where(g < 2, 47, np.where(g < 4, 83, 43))
    v = M.visits(g, np.full(len(g), "s"), [of[int(n)] for n in node])
    assert [k.id for k, _, _ in v] == [of[47].id, of[43].id] and M.floors(v, [], 1.0)["floor changes a minute"] == 1.0


def test_the_last_kill_already_walking_and_still_there():
    seen = looks((9.9, "s", LONG, 0.0, True), (24.0, "s", LONG, 0.0), (31.0, "s", LONG, 0.0, True), (60.0, "s", LONG, 0.0))
    ev = [*cast(9.2, 1), *kill(9.8, 1), *cast(30.4, 2), *kill(31.0, 2)]
    walks = [(9.5, "right", True), (12.0, "right", False), *((float(t), "attack", d) for t in range(0, 60, 5) for d in (True, False))]
    q = figures(ev, looks=seen, keys=sorted(walks))
    assert (q["already walking at the last kill"], q["still there 1 s after it"]) == (0.5, 0.5)
    q = figures(ev, looks=[s._replace(reach=True) for s in seen], keys=sorted(walks))
    assert q["already walking at the last kill"] is None                        # (another mob is there: not the last)


def test_a_pause_is_a_still_stand_of_a_third_to_three_seconds_away_from_a_cast():
    seen = looks((10.0, "s", LONG, 2000.0), (11.0, "s", LONG, 2000.0), (20.0, "s", LONG, 4000.0), (24.0, "s", LONG, 4000.0), (30.0, "s", LONG, 5000.0), (31.0, "s", LONG, 5000.0), (60.0, "s", LONG, 9000.0))
    q = figures([*cast(30.0)], looks=seen, keys=[(0.0, "right", True)])
    assert q["pauses a minute"] == 1.0


def test_the_bots_failed_moves_are_its_logs_and_another_player_has_none():
    lines = [(3.0, "go: rope 16>-3 missed: planned again"), (4.0, "go: seen"), (70.0, "go: walk 16>58 planned again")]
    assert figures([], lines=lines)["failed moves in 10 minutes"] == 10.0 and figures([])["failed moves in 10 minutes"] is None


# ---- who watches ------------------------------------------------------------------------------------------------------------
def test_the_track_sees_the_mobs_that_live_and_the_ones_in_the_picture():
    w = World(Settings(HG2, Character("Neuralz"), fill=13, seed=2))
    eye = Eye(w)
    eye.track = M.Track(eye)
    eye.key(1.01, "right", True)
    eye.run(6.0)
    q = eye.track.looks
    assert len(q) == 181 and [round(s.t * 30) for s in q] == list(range(181)) and eye.track.keys == [(1.01, "right", True)]
    s, (x0, y0, x1, y1) = w.state(), view_at(eye.corner())[0]
    live = [m for m in s.mobs if m.state != "dying"]
    assert (q[-1].t, q[-1].x, q[-1].node, q[-1].alive) == (pytest.approx(6.0), s.us.x, s.us.node, len(live)) and q[0].alive == 13
    assert 0 < q[-1].view <= sum(x0 <= m.x < x1 and y0 <= m.y - 20 < y1 for m in live) < 13
    assert q[-1].reach is any(abs(m.x - s.us.x) <= 250 and abs(m.y - s.us.y) <= 70 for m in live)
    assert abs(q[-1].x - q[29].x) > 200


@functools.lru_cache(None)
def hunt():
    r = Run(Settings(HG2, Character("Neuralz"), fill=13, seed=11, player=Player("brain", {"buffs": True}))).watch()
    r.film = []
    return r.run(150.0)


def test_the_mobs_alive_are_the_ones_born_and_not_killed():
    ev = hunt().world.events
    for q in hunt().eye.track.looks[::7]:
        assert q.alive == sum((e.what == "birth") - (e.what == "kill") for e in ev if e.t <= q.t + 1e-9), q.t


def test_watching_changes_nothing():
    r = hunt()
    assert Run(r.settings).run(150.0).digest() == r.digest()


def test_a_second_count_by_other_code_agrees(tmp_path):
    r = hunt()
    m, c = r.measures(), s6_count.count(r.save(tmp_path / "x"))
    assert list(m["figures"]) == list(M.FIGURES) and m["figures"]["kills an hour"] == r.kills / m["hours"] > 300
    for k, v in m["figures"].items():
        assert v == pytest.approx(c["figures"][k], rel=1e-3, abs=1e-3), k
    assert sorted(m["by"]["kills an hour, by kind"].values()) == pytest.approx(sorted(c["by"]["kind"].values()))
    assert m["by"]["potions an hour, by item"] == pytest.approx(c["by"]["item"]) and m["by"].get("a buff's share of the time, %", {}) == pytest.approx(c["by"]["buff"], abs=1e-6)


def test_the_bots_report_is_made_of_the_same_counts():
    r = hunt()
    a, b, n = r.report(), r.floors(), M.counted(r.world.events)
    assert (a["kills"], a["casts"], a["touches"], a["hits_taken"], a["air"]["n"] + a["air"]["passed"]) == (n.kills, n.casts, n.touches, n.hits, n.dry) == (r.kills, len(r.casts), len(r.touches), r.hits_taken,
                                                                                                                                 sum(c["target"] is None for c in r.casts))
    assert (b["kills"], b["casts"], b["touches"], b["hits"]) == (n.kills, n.casts, n.touches, n.hits) and r.measures()["figures"]["casts that hit nothing, %"] == pytest.approx(100 * n.dry / n.casts)


def test_a_saved_run_holds_every_event_and_look(tmp_path):
    r = hunt()
    d = r.save(tmp_path / "y")
    ev = [json.loads(x) for x in (d / "events.jsonl").read_text(encoding="utf-8").splitlines()]
    seen = (d / "looks.jsonl").read_text(encoding="utf-8").splitlines()
    mark = json.loads((d / "simulated.json").read_text(encoding="utf-8"))
    assert ev[0]["head"]["fill"] == 13 and len(ev) == 1 + len(r.world.events) == 1 + mark["events"] and mark["digest"] == r.digest() and len(seen) == 1 + len(r.eye.track.looks) >= 4500
    assert Settings.load(d / "settings.json").mobs == Mobs()


def test_a_digest_is_of_every_event_and_every_key():
    r = hunt()
    was, ev, sent = r.digest(), r.world.events, r.record.sent
    for v, i in ((ev, len(ev) // 2), (ev, -1), (sent, -1)):
        x = v.pop(i)
        assert r.digest() != was
        v.insert(len(v) if i == -1 else i, x)
        assert r.digest() == was


def test_a_world_played_by_hand_has_the_same_figures_but_the_bots_own():
    """No bot, nothing of the brain's log: somebody walks and throws for a minute."""
    w = World(Settings(HG2, Character("Neuralz"), fill=13, seed=4))
    eye = Eye(w)
    eye.track = M.Track(eye)
    for k in range(40):
        t, side = 0.2 + 1.5 * k, "left" if k // 5 % 2 else "right"
        for at, role, down in ((0.0, side, True), (0.5, side, False), (0.55, "attack", True), (0.65, "attack", False)):
            eye.key(t + at, role, down)
    eye.run(61.0)
    q = M.measure(w.events, M.facts(w, 61.0), eye.track.looks, eye.track.keys)["figures"]
    assert q["kills an hour"] > 0 and q["casts a kill"] >= 1 and q["shooting, % of the time"] > 30 and {k for k, v in q.items() if v is None} <= {"failed moves in 10 minutes", "already walking at the last kill",
                                                                                                                                               "still there 1 s after it"}
