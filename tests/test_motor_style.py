"""tools/brain/style_fit.py (a key stream read as gestures; the style file), likeness.py (the score's arithmetic) and
resynth.py (the harness): made-up key streams - no recording, no board, no game (PLAN-motor step M2)."""
import importlib.util
import math
import random
import sys
from pathlib import Path

import numpy as np

from neuro.motor import gestures as G
from test_motor_gestures import REF, ROLES, make_style

TOOLS = Path(__file__).resolve().parents[1] / "tools" / "brain"


def _tool(name):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, TOOLS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


sf = _tool("style_fit")
lk = _tool("likeness")
rs = _tool("resynth")

KEY_ROLE = {v: k for k, v in ROLES.items()}
STATE = sf.State(const=(0.60, 0.569))                      # a swing of 0.60 s, 0.569 s in the air


def stream(*presses) -> list:
    """(key, down time, hold) ... -> the key events, sorted."""
    ev = []
    for key, t, hold in presses:
        ev += [{"t": t, "key": key, "down": True}, {"t": t + hold, "key": key, "down": False}]
    return sorted(ev, key=lambda e: e["t"])


def kinds(res) -> list:
    return [g["kind"] for g in res["gestures"]]


def close(a, b, tol=1e-9):
    return abs(a - b) <= tol


# ---------------------------------------------------------------------------------------------------- the cut
def test_a_chord_a_run_and_a_new_decision():
    res = sf.cut(stream(("shift", 1.00, 0.18), ("space", 1.05, 0.13),      # the first chord
                        ("shift", 1.77, 0.17), ("space", 1.83, 0.12),      # 0.78 s later: the run goes on
                        ("shift", 4.00, 0.18), ("space", 4.04, 0.13)), KEY_ROLE, STATE)
    a, b, c = res["gestures"]
    assert kinds(res) == ["jump_shot"] * 3
    assert close(a["off"], 0.05) and close(a["jh"], 0.18) and close(a["ah"], 0.13) and "after" not in a
    # the body was free at the later of the swing's end (1.05 + 0.60) and the landing (1.00 + 0.569)
    assert b["after"] == "shot" and close(b["gap"], 1.77 - 1.65)
    assert "after" not in c and "gap" not in c             # over 1.6 swings after the last attack key-down


def test_the_landing_is_the_later_moment_when_the_jump_outlasts_the_swing():
    state = sf.State(const=(0.60, 0.676))                  # the final state: Jump 120
    res = sf.cut(stream(("shift", 1.00, 0.18), ("space", 1.05, 0.13), ("shift", 1.80, 0.17), ("space", 1.85, 0.12)),
                 KEY_ROLE, state)
    assert close(res["gestures"][1]["gap"], 1.80 - 1.676)


def test_a_double_tap_stays_with_its_shot_and_a_held_key_counts_its_casts():
    res = sf.cut(stream(("shift", 1.00, 0.18), ("space", 1.05, 0.10), ("space", 1.27, 0.08),
                        ("space", 5.00, 1.50), ("space", 9.00, 0.12)), KEY_ROLE, STATE)
    chord, held, ground = res["gestures"]
    assert kinds(res) == ["jump_shot", "held_shot", "ground_shot"]
    assert len(chord["x"]) == 1 and close(chord["x"][0][0], 0.27) and close(chord["x"][0][1], 0.08)
    assert held["n"] == 3 and close(held["ex"], 0.5) and held["chord"] == 0      # 1.5 s = two swings and a half
    assert close(ground["ah"], 0.12)


def test_a_jump_before_the_body_is_free_is_no_part_of_the_rhythm():
    res = sf.cut(stream(("shift", 1.00, 0.17), ("shift", 1.67, 0.17),       # 0.10 s after the landing: it follows
                        ("shift", 2.00, 0.15),                              # in mid-flight, let go before the landing
                        ("shift", 5.00, 0.17), ("shift", 5.40, 0.30)),      # held into the landing: it jumps then
                 KEY_ROLE, STATE)
    a, b, c, d, e = res["gestures"]
    assert kinds(res) == ["jump"] * 5
    assert b["after"] == "jump" and close(b["gap"], 1.67 - 1.569)
    assert c.get("noop") and "after" not in c and close(c["early"], 1.67 + 0.569 - 2.00, 1e-4)
    assert "early" in e and not e.get("noop")


def test_a_jump_key_held_is_the_brains():
    res = sf.cut(stream(("shift", 1.00, 2.40), ("shift", 5.00, 0.17)), KEY_ROLE, STATE)
    assert kinds(res) == ["jump"] and res["uds"] == [(1.00, 3.40, "jump")]


def test_the_walk_keys_a_gestures_own_press_a_turn_a_tap():
    res = sf.cut(stream(("right", 0.90, 0.40), ("shift", 1.00, 0.18), ("space", 1.05, 0.13),    # a tap inside the chord
                        ("left", 3.00, 2.00), ("shift", 4.00, 0.18), ("space", 4.05, 0.13),     # held through one
                        ("right", 5.03, 1.50),                                                   # a turn: 30 ms gap
                        ("left", 8.00, 0.10)), KEY_ROLE, STATE)                                 # a tap by itself
    first, second = (g for g in res["gestures"] if g["kind"] == "jump_shot")
    assert close(first["lead"], 0.10) and close(first["wup"], 0.30) and first["side"] == "right" and not first["moving"]
    assert "lead" not in second and second["side"] == "left" and second["moving"] and second["walk"] == 1
    w = res["walks"]
    assert [(x["dn"], x["up"]) for x in w] == [("lead", "wup"), ("hold", "turn"), ("hold", "hold"), ("tap", "tap")]
    assert w[2]["turn"] and close(w[2]["tgap"], 0.03)
    turn = [g for g in res["gestures"] if g["kind"] == "turn"]
    assert len(turn) == 1 and close(turn[0]["g"], 0.03)
    assert [round(g["h"], 6) for g in res["gestures"] if g["kind"] == "tap"] == [0.10]
    acts = rs.acts_of(res)
    assert [(a["kind"], a.get("k") or a.get("new")) for a in acts if a["kind"] != "play"] == [
        ("hold+", "left"), ("swap", "right"), ("hold-", "right")]
    assert isinstance(rs.intent_of(first), G.JumpShot) and rs.intent_of(first).step and not rs.intent_of(second).step


def test_a_backward_jump_shot_is_its_own_gesture():
    """PLAN-utility step 2a: the walk key AWAY from the mob (B) down at the jump key-down, the mob's side (A) pressed
    after it and before the attack -> `back_shot`, its keys timed from the jump key-down; B and A are the gesture's
    own (no tap, no turn, no hold of the brain's)."""
    # turned away and hopped: B (right) pressed fresh 0.15 s before the jump
    res = sf.cut(stream(("right", 0.85, 0.25), ("shift", 1.00, 0.15), ("left", 1.06, 0.21), ("space", 1.18, 0.10)),
                 KEY_ROLE, STATE)
    assert kinds(res) == ["back_shot"]
    g = res["gestures"][0]
    assert g["side"] == "left" and g["walk"] == 0 and close(g["t"], 1.00)
    assert close(g["bd"], -0.15) and close(g["ad"], 0.06) and close(g["bo"], 1.10 - 1.06) and close(g["wh"], 0.21)
    assert close(g["aa"], 0.12) and close(g["off"], 0.18) and close(g["jh"], 0.15) and close(g["ah"], 0.10)
    assert not any(k in g for k in ("lead", "wup", "tgap", "moving"))
    assert [(w["dn"], w["up"]) for w in res["walks"]] == [("back", "back"), ("back", "back")]
    (a,) = rs.acts_of(res)
    assert a["kind"] == "play" and a["g"] is g and close(a["t"], 0.85, 1e-9) and "drops" not in a   # from B's press
    assert rs.intent_of(g) == G.BackShot("left")
    # walking away first: B down 1.0 s before the jump is the brain's held key - the gesture lets it go
    res = sf.cut(stream(("right", 0.00, 1.10), ("shift", 1.00, 0.15), ("left", 1.06, 0.21), ("space", 1.18, 0.10)),
                 KEY_ROLE, STATE)
    g = res["gestures"][0]
    assert kinds(res) == ["back_shot"] and g["walk"] == 1 and "bd" not in g and close(g["bo"], 0.04)
    assert [(w["dn"], w["up"]) for w in res["walks"]] == [("hold", "back"), ("back", "back")]
    acts = rs.acts_of(res)
    assert [(a["kind"], a.get("k"), a.get("drops")) for a in acts] == [("hold+", "right", None), ("play", None, "right")]
    # A pressed BEFORE the jump key or within one game frame after it (docs/game_rules.md A4: the hop can go
    # nowhere), or B let go before it: no backward gesture (the keys rule - the user, 2026-12-12, answers 3 and 2)
    for ev in (stream(("right", 0.85, 0.25), ("left", 0.98, 0.25), ("shift", 1.00, 0.15), ("space", 1.18, 0.10)),
               stream(("right", 0.85, 0.25), ("shift", 1.00, 0.15), ("left", 1.012, 0.21), ("space", 1.18, 0.10)),
               stream(("right", 0.60, 0.35), ("shift", 1.00, 0.15), ("left", 1.06, 0.21), ("space", 1.18, 0.10))):
        got = kinds(sf.cut(ev, KEY_ROLE, STATE))
        assert "jump_shot" in got and "back_shot" not in got


def test_a_stretch_of_backward_shots_is_re_synthesized_as_backward_shots():
    """The harness hands the Motor the user's held keys around a backward shot: once it is played both walk keys are
    the gesture's (as the live brain does: Combat lets its walk go), so a held key coming later cannot take the
    gesture's own A press over (step 2a's grader: 15 shots in 342 lost so)."""
    ev, t = [], 1.0
    for _ in range(12):                                    # walking up to the mob (A = left) past B's down, an up key
        ev += [("left", t - 0.80, 0.70), ("up", t - 0.15, 0.60), ("right", t - 0.20, 0.30), ("shift", t, 0.15),
               ("left", t + 0.06, 0.21), ("space", t + 0.18, 0.10)]
        t += 2.5
    ev = stream(*ev)
    state = sf.State(const=(0.75, 0.563))
    res = sf.cut(ev, KEY_ROLE, state, 0.0, t)
    assert kinds(res).count("back_shot") == 12
    style = make_style()
    for seed in (1, 2, 3):
        bot = rs.run_motor(rs.acts_of(res), state, style, ROLES, 0.0, t, seed=seed)
        assert kinds(sf.cut(bot["keys"], KEY_ROLE, state, 0.0, t + 3.0)).count("back_shot") == 12, seed


def test_a_backward_shot_walking_away_after_a_shot_keeps_its_away_key_held():
    """A backward shot that FOLLOWS a shot is asked once the shot before has begun - before the user's walk-away
    key (B, held 0.45 s before the jump) is handed over. The harness hands that held key before it asks the shot, so
    the Motor sees B held and lets it go itself, as the user did; never a B press of the gesture's made a held key
    with nothing to let it go (step 2a's diagnosis: 29 of 148 read back with B held 0.8-4 s)."""
    ev, t = [], 1.5
    for _ in range(12):
        ev += [("shift", t - 1.0, 0.15), ("space", t - 0.95, 0.10),          # a jump-shot in place, then the backward one
               ("right", t - 0.45, 0.55), ("shift", t, 0.15), ("left", t + 0.06, 0.21), ("space", t + 0.18, 0.10)]
        t += 2.0
    ev = stream(*ev)
    state = sf.State(const=(0.75, 0.563))
    res = sf.cut(ev, KEY_ROLE, state, 0.0, t)
    backs = [g for g in res["gestures"] if g["kind"] == "back_shot"]
    assert len(backs) == 12 and all(g["walk"] == 1 and g.get("after") == "shot" for g in backs)
    for seed in (1, 2, 3):
        bot = rs.run_motor(rs.acts_of(res), state, make_style(), ROLES, 0.0, t, seed=seed)
        got = [g for g in sf.cut(bot["keys"], KEY_ROLE, state, 0.0, t + 3.0)["gestures"] if g["kind"] == "back_shot"]
        assert len(got) == 12, seed
        long = [round(g["ad"] + g["bo"] - g["bd"], 3) for g in got if "bd" in g and g["ad"] + g["bo"] - g["bd"] > 0.5]
        assert not long, (seed, long)


def test_the_hands_tempo_counts_a_backward_shot_as_a_chord():
    """The re-cut must not move the hand's tempo (M2's gate judged it): a backward shot keeps its place among the
    chords whose two holds the speed score is made of."""
    r = random.Random(5)
    body = [{"kind": "jump_shot", "jh": r.uniform(0.12, 0.2), "ah": r.uniform(0.08, 0.15)} for _ in range(9)]
    back = [dict(g, kind="back_shot") if i in (2, 6) else g for i, g in enumerate(body)]
    assert np.allclose(sf.speed_scores(back), sf.speed_scores(body)) and len(sf.speed_scores(back)) == 9


def test_bursts_potions_and_buffs():
    res = sf.cut(stream(("z", 1.00, 0.08), ("z", 1.17, 0.09), ("z", 1.34, 0.08), ("z", 3.00, 0.08),
                        ("shift", 5.00, 0.17), ("delete", 5.30, 0.11), ("delete", 9.00, 0.12),
                        ("1", 12.0, 0.09), ("1", 12.17, 0.09)), KEY_ROLE, STATE)
    by = {}
    for g in res["gestures"]:
        by.setdefault(g["kind"], []).append(g)
    assert [g["n"] for g in by["loot"]] == [3, 1] and np.allclose(by["loot"][0]["g"], [0.17, 0.17])
    assert [g["ctx"] for g in by["pot"]] == ["flight", "stand"] and close(by["pot"][0]["aj"], 0.30)
    assert by["buff"][0]["n"] == 2 and by["buff"][0]["role"] == "buff:Haste"


def test_only_the_stretch_asked_for():
    ev = stream(("shift", 1.00, 0.18), ("space", 1.05, 0.13), ("shift", 11.00, 0.18), ("space", 11.05, 0.13))
    assert len(sf.cut(ev, KEY_ROLE, STATE, 10.0, 20.0)["gestures"]) == 1


def test_the_tempo_is_fitted_to_how_one_hold_predicts_the_next_ones():
    r = random.Random(3)
    z, holds = 0.0, []
    for _ in range(6000):                                  # a slow state (phi 0.9) under a third of the variance
        z = 0.9 * z + math.sqrt(1 - 0.81) * r.gauss(0, 1)
        holds.append(0.15 * math.exp(0.2 * (math.sqrt(0.35) * z + math.sqrt(0.65) * r.gauss(0, 1))))
    t = sf.tempo_fit(sf.acf([holds]))
    assert abs(t["c"] - 0.35) < 0.08 and abs(t["phi"] - 0.9) < 0.05
    assert sf.tempo_fit(sf.acf([[0.15 * math.exp(0.2 * r.gauss(0, 1)) for _ in range(3000)]]))["c"] < 0.08


# ---------------------------------------------------------------------------------------------------- the harness
def _play(seed=1, n=120) -> list:
    """A made-up stretch of play: runs of chords, a loot burst and a walk key now and then."""
    r = random.Random(seed)
    ev, t = [], 1.0
    for _ in range(n):
        for _ in range(r.randint(1, 5)):
            off, jh, ah = r.uniform(0.03, 0.08), r.uniform(0.14, 0.21), r.uniform(0.10, 0.16)
            ev += [("shift", t, jh), ("space", t + off, ah)]
            t += off + 0.60 + r.uniform(0.08, 0.2)
        if r.random() < 0.5:
            for i in range(r.randint(1, 5)):
                ev.append(("z", t + 0.17 * i, r.uniform(0.07, 0.10)))
            t += 1.0
        if r.random() < 0.4:
            ev.append((r.choice(("left", "right")), t, r.uniform(0.3, 0.9)))
        t += r.uniform(0.8, 2.0)
    return stream(*ev)


def test_a_stretch_re_synthesized_keeps_its_gestures_and_its_rhythm():
    ev = _play()
    t1 = ev[-1]["t"] + 1
    res = sf.cut(ev, KEY_ROLE, STATE, 0.0, t1)
    bot = rs.run_motor(rs.acts_of(res), STATE, make_style(), ROLES, 0.0, t1, seed=1)
    count = lambda s, k: sum(1 for e in s if e["key"] == k and e["down"])   # noqa: E731
    assert count(bot["keys"], "shift") == count(ev, "shift") and count(bot["keys"], "z") == count(ev, "z")
    assert bot["refused"] == 0 and count(bot["keys"], "space") >= count(ev, "space")     # (+ the style's double taps)
    assert all(a["t"] <= b["t"] for a, b in zip(bot["keys"], bot["keys"][1:]))
    user, got = lk.steady(ev, "space", lambda t: 0.60), lk.steady(bot["keys"], "space", lambda t: 0.60)
    # the rhythm is the Motor's own: the swing + the style's gap (0.12) + its chord's offset (0.05)
    assert abs(got["median"] - (0.60 + 0.12 + 0.05)) < 0.03 and user["n"] > 100
    assert lk.tick_phase(bot["keys"], bot["ticks"])["R"] < 0.08
    assert lk.replayed(bot["played"], make_style()) == 0
    down = {}
    for e in bot["keys"]:                                  # nothing left down
        down[e["key"]] = e["down"]
    assert not any(down.values())


def test_the_same_stretch_through_todays_key_driver():
    ev = _play(n=40)
    t1 = ev[-1]["t"] + 1
    res = {**sf.cut(ev, KEY_ROLE, STATE, 0.0, t1), "keys": ev}
    old = rs.run_keydriver(res, KEY_ROLE, ROLES, 0.0, t1, seed=1)
    count = lambda s, k: sum(1 for e in s if e["key"] == k and e["down"])   # noqa: E731
    assert count(old["keys"], "shift") + old["refused"] >= count(ev, "shift") > 0
    holds = [b["t"] - a["t"] for a, b in zip(old["keys"], old["keys"][1:]) if a["key"] == b["key"] == "space" and a["down"]]
    assert holds and all(abs(h % rs.TIMER) < 1e-6 or abs(h % rs.TIMER - rs.TIMER) < 1e-6 for h in holds)   # its timer's grid


# ---------------------------------------------------------------------------------------------------- the score
def test_dither_moves_each_time_by_half_the_grid_at_most_and_keeps_a_keys_order():
    ev = stream(*[("z", 1.0 + 0.010 * i, 0.004) for i in range(200)])
    out = lk.dither(ev, 0.0075, np.random.default_rng(0))
    z = [e for e in out if e["key"] == "z"]
    assert [e["down"] for e in z] == [True, False] * 200
    assert max(abs(a["t"] - b["t"]) for a, b in zip(sorted(ev, key=lambda e: e["t"]), z)) <= 0.0075
    assert len({round(e["t"] % 0.0075, 6) for e in z}) > 100           # no grid left


def test_auc():
    y = np.array([1, 1, 1, 0, 0, 0])
    assert lk.auc(np.array([3.0, 2.5, 2.0, 1.0, 0.5, 0.1]), y) == 1.0
    assert lk.auc(np.array([1.0, 1.0, 1.0, 1.0, 1.0, 1.0]), y) == 0.5
    assert lk.auc(np.array([0.1, 0.5, 1.0, 2.0, 2.5, 3.0]), y) == 0.0


def _windows(seed, hold=0.13, minutes=12.0):
    r = random.Random(seed)
    ev, t = [], 0.5
    while t < minutes * 60:
        off = r.uniform(0.03, 0.08)
        ev += [("shift", t, r.uniform(0.14, 0.21)), ("space", t + off, hold * math.exp(0.15 * r.gauss(0, 1)))]
        t += 0.6 + r.uniform(0.1, 0.4)
    return lk.windows(stream(*ev), [(0.0, minutes * 60)], KEY_ROLE, 0.0075)


def test_the_classifier_cannot_tell_two_streams_of_one_hand_and_tells_another():
    a, b, c = _windows(1), _windows(2), _windows(3, hold=0.10)
    assert a.shape[1] == len(lk.FEATURES) and len(a) > 100
    assert 0.38 < lk.cv_auc(a, b) < 0.62
    assert lk.cv_auc(a, c) > 0.9 and lk.transfer_auc(_windows(4, hold=0.10), _windows(5), c, a) > 0.9


def test_the_tick_checks_see_a_stream_locked_to_its_ticks():
    r = random.Random(1)
    ticks = [i / 30 for i in range(30 * 300)]
    locked = [{"t": t + 0.019 + r.uniform(0.005, 0.030), "key": "z", "down": True} for t in ticks if r.random() < 0.2]
    free = [{"t": r.uniform(0, 300), "key": "z", "down": True} for _ in range(len(locked))]
    assert not lk.tick_phase(locked, ticks)["met"] and lk.tick_phase(locked, ticks)["R"] > 0.25
    assert lk.tick_phase(free, ticks)["R"] < 0.06
    assert not lk.blind(locked)["met"] and lk.blind(free)["over_3"] <= 0.2


def test_a_statistic_is_met_within_the_floor_and_five_hundredths():
    r = np.random.default_rng(0)
    d = lambda mu: ("d", list(mu + 0.02 * r.standard_normal(300)))       # noqa: E731
    user, fitted = {"hold.jump": d(0.170)}, {"hold.jump": d(0.180)}
    floor = lk.AH.compare(user["hold.jump"], fitted["hold.jump"])[0]
    near, far = lk.hand_table({"hold.jump": d(0.171)}, user, fitted)[0], lk.hand_table({"hold.jump": d(0.230)}, user, fitted)[0]
    assert near["judged"] and near["met"] and near["dist"] <= floor + 0.05
    assert far["judged"] and not far["met"] and close(far["floor"], floor)
    few = lk.hand_table({"hold.jump": ("d", [0.17] * 6)}, user, fitted)[0]
    assert not few["judged"] and few["met"] is None


def _null(judged_buff: int, reps: int = 1000) -> dict:
    """A made-up user's range for JJ2-2 (two other stretches x `reps` re-samples): every hand row judged on every
    re-sample, but `hold.buff` only on the first `judged_buff` re-samples of each."""
    mg = _tool("m2_gate")
    r = np.random.default_rng(0)
    ib = mg.HAND.index("hold.buff")
    out = {}
    for F, G in (("JJ2-1", "JJ2-2"), ("JJ2-3", "JJ2-2"), ("JJ2-2", "JJ2-1"), ("JJ2-2", "JJ2-3")):
        J = np.ones((reps, len(mg.HAND)), bool)
        J[judged_buff:, ib] = False
        out[(F, G)] = {"D": 0.1 + 0.05 * r.random((reps, len(mg.HAND))), "J": J, "auc": 0.5 + 0.1 * r.random(reps),
                       "rhythm": 0.9 + 0.01 * r.standard_normal(reps), "bz": r.exponential(1.0, 50)}
    return out


def test_a_row_whose_range_has_almost_no_values_is_not_judged():
    mg = _tool("m2_gate")
    mg._G["JJ2-2"] = {"rhythm": 0.9}                      # (G's own rhythm: no recording read)
    cand = {"d": np.full(len(mg.HAND), 0.9), "j": np.ones(len(mg.HAND), bool), "auc": 0.55, "rhythm": 0.9}
    # decision 1 (2026-12-11): 2 of 2,000 re-samples judged -> the row is not judged, whatever the bot's value
    pool = mg.pool_of(_null(1), "JJ2-2", set())
    assert pool["share"]["hold.buff"] == 2 / 2000 and pool["share"]["hold.jump"] == 1.0
    rows = mg.score(cand, pool, "JJ2-2")
    assert not rows["hold.buff"]["judged"] and rows["hold.buff"]["p"] is None
    assert rows["hold.jump"]["judged"] and rows["hold.jump"]["p"] == 0.0          # far beyond: still judged
    # at 5 % of the re-samples (100 of 2,000) it is judged again; just under, not
    assert mg.score(cand, mg.pool_of(_null(50), "JJ2-2", set()), "JJ2-2")["hold.buff"]["judged"]
    assert not mg.score(cand, mg.pool_of(_null(49), "JJ2-2", set()), "JJ2-2")["hold.buff"]["judged"]


def test_a_replayed_instance_is_seen():
    st = make_style()
    i = st["gestures"]["jump_shot"][0]
    t = sorted((0.0, i["jh"], i["off"], i["off"] + i["ah"]))
    assert lk.replayed([("jump_shot", t)], st) == 1
    assert lk.replayed([("jump_shot", [t[0], t[1] + 0.001, t[2] + 0.002, t[3] + 0.004])], st) == 0


def test_the_board_rows_stream_is_cut_where_no_key_is_down_nearest_its_middle():
    mbd = _tool("m2_board")
    ev = stream(("shift", 0.0, 1.0), ("left", 4.0, 3.0), ("z", 5.0, 0.1), ("space", 9.0, 0.1), ("z", 12.0, 0.1))
    cut = mbd.split_at(ev)
    assert 7.0 < cut < 9.0                                     # the middle (6.05) lies inside the left key's hold
