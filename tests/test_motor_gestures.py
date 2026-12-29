"""The Motor's gestures (neuro/motor/library.py, gestures.py, motor.py's `play`; PLAN-motor step M2): a small made-up
style, a fake clock - no thread, no board, no game, no recording."""
import math
import os
import random
import subprocess
import sys
from pathlib import Path

import numpy as np

from neuro.config import Humanize
from neuro.config import Motor as MotorCfg
from neuro.humanize import Humanizer
from neuro.motor import gestures as G
from neuro.motor.library import Library
from neuro.motor.motor import CHORD_CLEAR, INF, KEY_GAP, POTION_WINDOW, Motor

ROLES = {"attack": "space", "jump": "shift", "loot": "z", "hp": "delete", "mp": "end", "buff:Haste": "1",
         "left": "left", "right": "right", "up": "up", "down": "down"}
REF = {"us.swing_s": 0.60, "us.air_s": 0.569, "us.takeoff_lag_s": 0.0, "us.cast_lag_s": 0.15}
JJ2 = {**REF, "us.swing_s": 0.75, "us.air_s": 0.563}
FINAL = {**REF, "us.swing_s": 0.60, "us.air_s": 0.676}      # E7's last column: Jump 120


def make_style(n=60, seed=0) -> dict:
    r = random.Random(seed)
    js, jumps, ground, held = [], [], [], []
    for sw in (0.60, 0.75):
        for i in range(n):
            slow = r.gauss(0, 1)                         # a chord's two holds move together
            c = {"s": 0, "t": i, "sw": sw, "walk": i % 2, "off": (0.05 if sw == 0.60 else 0.07) + r.uniform(-0.02, 0.02),
                 "jh": 0.17 * math.exp(0.15 * slow + 0.12 * r.gauss(0, 1)), "ah": 0.13 * math.exp(0.15 * slow + 0.12 * r.gauss(0, 1))}
            if i % 3 == 0:
                c.update(after="shot", gap=0.12 + r.uniform(-0.05, 0.05))
            if i % 3 == 1:
                c.update(after="jump", gap=0.20 + r.uniform(-0.1, 0.1))
            if i % 5 == 0:
                c.update(lead=0.10 + r.uniform(-0.03, 0.03), wup=0.08 + r.uniform(0, 0.05))
            if i % 5 == 1:
                c.update(lead=0.09 + r.uniform(-0.03, 0.03))
            if i % 10 == 0:
                c["x"] = [[c["off"] + c["ah"] + 0.08, 0.09]]
            js.append(c)
            j = {"s": 0, "t": i, "sw": sw, "walk": i % 2, "jh": 0.16 + r.uniform(-0.03, 0.03),
                 "ctx": ("travel", "stand", "rope")[i % 3]}
            if i % 2:
                j.update(after="jump", gap=0.15 + r.uniform(-0.05, 0.1))
            jumps.append(j)
            g = {"s": 0, "t": i, "sw": sw, "walk": i % 2, "ah": 0.12 + r.uniform(-0.03, 0.03)}
            if i % 2:
                g.update(after="shot", gap=0.17 + r.uniform(-0.05, 0.05))
            ground.append(g)
        held += [{"s": 0, "t": i, "sw": sw, "walk": 0, "chord": i % 2, "n": 2 + i % 3, "ex": 0.2 + 0.05 * i,
                  **({"off": 0.06, "jh": 0.18} if i % 2 else {})} for i in range(8)]
    back = []                                            # (its own generator: the other kinds' values stay as they were)
    rb = random.Random(seed + 100)
    for sw in (0.60, 0.75):
        for i in range(40):                              # PLAN-utility step 2a: B down, the jump, A after it, the attack
            c = {"s": 0, "t": i, "sw": sw, "walk": i % 4 == 3, "jh": 0.15 + rb.uniform(-0.03, 0.03),
                 "ah": 0.10 + rb.uniform(-0.03, 0.05), "ad": rb.uniform(0.007, 0.12), "bo": rb.uniform(0.022, 0.1),
                 "wh": rb.uniform(0.08, 0.32)}
            c["aa"] = rb.uniform(0.02, min(0.2, 0.24 - c["ad"]))      # (the attack inside the cut's chord: 0.25 s)
            c["walk"] = int(c["walk"])
            c["off"] = c["ad"] + c["aa"]
            if not c["walk"]:
                c["bd"] = -rb.uniform(0.06, 0.30)
            if i % 2:
                c.update(after="shot", gap=0.11 + rb.uniform(-0.05, 0.05))
            back.append(c)
    return {
        "name": "test", "sources": [], "device": {"period_ms": 7.5},
        "gestures": {
            "jump_shot": js, "jump": jumps, "ground_shot": ground, "held_shot": held, "back_shot": back,
            "tap": [{"s": 0, "t": i, "h": 0.10 + r.uniform(-0.04, 0.06)} for i in range(40)],
            "turn": [{"s": 0, "t": i, "g": r.uniform(-0.06, 0.12)} for i in range(40)],
            "loot": [{"s": 0, "t": i, "walk": i % 2, "n": 3 + i % 6, "h": [0.085 + r.uniform(-0.02, 0.02) for _ in range(3 + i % 6)],
                      "g": [0.172 + r.uniform(-0.02, 0.02) for _ in range(2 + i % 6)]} for i in range(40)],
            "pot": [{"s": 0, "t": i, "role": ("hp", "mp")[i % 2], "h": 0.11 + r.uniform(-0.03, 0.03),
                     "ctx": ("flight", "walk", "stand")[i % 3], **({"aj": 0.2 + 0.01 * i} if i % 3 == 0 else {})}
                    for i in range(90)],
            "buff": [{"s": 0, "t": i, "role": "buff:Haste", "n": 1 + i % 3, "h": [0.09] * (1 + i % 3),
                      "g": [0.17] * (i % 3)} for i in range(12)]},
        "tempo": {"hand": {"c": 0.5, "phi": 0.9}, "walk": {"c": 0.1, "phi": 0.6}, "pot": {"c": 0.3, "phi": 0.8}},
        "reaction": {"default": {"mu": 0.15, "sd": 0.03, "tail": 0.06, "min": 0.08}},
        "hand": {"loot|jump": [0, 500], "loot|attack": [0, 500], "jump|loot": [0, 800], "attack|loot": [0, 800],
                 "buff|jump": [0, 100], "buff|attack": [0, 100], "pot|jump": [9, 170], "pot|attack": [9, 170],
                 "attack|jump": [700, 800], "jump|walk": [640, 800]}}


class Rig:
    def __init__(self, facts=REF, humanize=False, seed=1, style=None, period=1 / 30, roles=ROLES, mcfg=None):
        self.t = 0.0
        self.events = []                  # (t, key, "down" | "up") as handed to `send`
        self.lib = Library(style or make_style(), seed=seed, humanize=humanize)
        self.m = Motor(self.send, lambda: True, Humanizer(0.0, seed), Humanize(seed=seed), clock=lambda: self.t,
                       style=self.lib, roles=roles, facts=facts, period=period, mcfg=mcfg)
        self.m.keys.repeat = None         # (as behind a board: no repeat of ours)

    def send(self, key, up):
        self.events.append((self.t, key, "up" if up else "down"))

    def run(self, until):
        """The clock's thread on the fake clock: every key event written at its due time."""
        while True:
            nxt = self.m.keys.pump(self.t)
            if nxt is None or nxt > until:
                break
            self.t = max(self.t, nxt)
        self.t = until
        self.m.keys.pump(until)

    def downs(self, key):
        return [t for t, k, e in self.events if k == key and e == "down"]

    def ups(self, key):
        return [t for t, k, e in self.events if k == key and e == "up"]


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol


# ---------------------------------------------------------------------------------------------------- the chord
def test_a_jump_shot_is_the_drawn_chord():
    rig = Rig()
    h = rig.m.play(G.JumpShot())
    rig.run(2.0)
    d = h.draw
    (jd,), (ad,) = rig.downs("shift"), rig.downs("space")[:1]
    assert close(ad - jd, d["off"]) and close(rig.ups("shift")[0] - jd, d["jh"]) and close(rig.ups("space")[0] - ad, d["ah"])
    assert h.done and not h.refused and h.casts == [ad] and h.takeoff == jd
    assert rig.m.held() == set()


def test_deterministic_with_humanizing_off():
    a, b = Rig(), Rig()
    for rig in (a, b):
        rig.m.hold({"right"})
        rig.m.play(G.JumpShot("right", moving=True))
        rig.m.play(G.JumpShot("right", moving=True), anchor=("free", None))
        rig.m.play(G.LootBurst(4))
        rig.m.play(G.Tap("hp"))
        rig.run(4.0)
    assert a.events == b.events and len(a.events) == 19


def test_a_role_the_profile_lacks_is_refused():
    rig = Rig(roles={k: v for k, v in ROLES.items() if k != "loot"})
    h = rig.m.play(G.LootBurst(3))
    rig.run(1.0)
    assert h.refused and "loot" in h.why and rig.events == []


# ---------------------------------------------------------------------------------------------------- the anchors
def test_the_anchor_free_is_the_swing_end_when_the_swing_outlasts_the_jump():
    rig = Rig(facts=JJ2)                                   # a swing of 0.75 s, 0.563 s in the air
    rig.m.play(G.JumpShot())
    h = rig.m.play(G.JumpShot(), anchor=("free", None))
    rig.run(3.0)
    jd, ad = rig.downs("shift"), rig.downs("space")
    assert ad[0] + 0.75 > jd[0] + 0.563
    assert h.gap > 0 and close(jd[1] - (ad[0] + 0.75), h.gap)
    assert close(rig.m.expect.swing_until, h.casts[0] + 0.75) and h.casts[0] in ad


def test_the_anchor_free_is_the_landing_at_the_final_state():
    rig = Rig(facts=FINAL)                                 # Jump 120: 0.676 s in the air, a swing of 0.60 s
    rig.m.play(G.JumpShot())
    h = rig.m.play(G.JumpShot(), anchor=("free", None))
    rig.run(3.0)
    jd, ad = rig.downs("shift"), rig.downs("space")
    assert jd[0] + 0.676 > ad[0] + 0.60
    assert close(jd[1] - (jd[0] + 0.676), h.gap)


def test_a_given_gap_and_the_named_moments():
    rig = Rig(facts=JJ2)
    rig.m.play(G.JumpShot())
    rig.m.play(G.JumpShot(), anchor=("free", 0.2))
    rig.run(3.0)
    jd, ad = rig.downs("shift"), rig.downs("space")
    assert close(jd[1] - (ad[0] + 0.75), 0.2)
    rig = Rig(facts=JJ2)
    rig.m.play(G.Jump())
    rig.m.play(G.GroundShot(), anchor=("landing", 0.05))
    rig.run(3.0)
    assert close(rig.downs("space")[0] - (rig.downs("shift")[0] + 0.563), 0.05)


def test_no_jump_key_down_before_the_body_is_free():
    """Asked "now" while a swing runs: placed after the body is free + a drawn gap, never earlier."""
    for facts in (JJ2, REF, FINAL):
        rig = Rig(facts=facts, humanize=True, seed=3)
        for _ in range(40):
            rig.m.play(G.JumpShot())
            rig.run(rig.t + 0.07)
        rig.run(rig.t + 60)
        jd, ad = rig.downs("shift"), rig.downs("space")
        assert len(jd) == 40
        free = -INF
        casts = iter(sorted(ad))
        for j in jd:
            assert j >= free - 1e-9
            a = next(t for t in casts if t >= j - 0.3)     # the chord's own attack press (a double tap is skipped)
            free = max(a + facts["us.swing_s"], j + facts["us.air_s"])


def test_the_jump_presses_that_do_nothing_are_made_at_the_recorded_rate():
    """A second jump press in the flight, kept in the user's instances (`xj`), is played with its instance - so at
    the user's own rate - and let go before the landing: it does nothing (PLAN-motor step M2, decision 3)."""
    st = make_style()
    pool = [i for i in st["gestures"]["jump_shot"] if i["sw"] == 0.60]
    mark = [i for i in pool if i["t"] % 7 == 3]            # (in every context alike: 3 of each 20 or 21)
    for i in mark:
        i["xj"] = [[i["jh"] + 0.08, 0.07]]
    share = len(mark) / len(pool)
    for on in (True, False):
        rig = Rig(style=st, humanize=True, seed=3, mcfg=None if on else MotorCfg(noop_jumps=False))
        hs = []
        for _ in range(300):
            hs.append(rig.m.play(G.JumpShot()))
            rig.run(rig.t + 0.07)
        rig.run(rig.t + 400)
        own = sorted(h.takeoff for h in hs)
        jd, ju = rig.downs("shift"), rig.ups("shift")
        extra = [(d, u) for d, u in zip(jd, ju) if not any(close(d, t) for t in own)]
        assert len(own) == 300 and len(jd) == len(ju)
        if not on:
            assert extra == []
            continue
        assert abs(len(extra) / 300 - share) < 0.07
        for d, u in extra:
            t = max(x for x in own if x < d)               # its gesture's own jump press
            assert d - t >= 0.1 and u <= t + REF["us.air_s"] - 0.03 + 1e-9 and u - d >= 0.02


def test_the_draw_is_of_the_tier_nearest_to_ours():
    for facts, off in ((REF, 0.05), (JJ2, 0.07), ({**REF, "us.swing_s": 0.70}, 0.07)):
        rig = Rig(facts=facts)
        h = rig.m.play(G.JumpShot())
        assert h.draw["sw"] == (0.60 if off == 0.05 else 0.75) and abs(h.draw["off"] - off) <= 0.02


def test_a_pool_under_30_takes_the_next_tier_too():
    st = make_style()
    st["gestures"]["jump_shot"] = [i for i in st["gestures"]["jump_shot"] if i["sw"] == 0.75 or i["t"] < 10]
    lib = Library(st, humanize=False)
    assert len(lib.pool("jump_shot", 0.60).items) == 10 + 60        # 10 at our tier: the next one's are added
    assert len(lib.pool("jump_shot", 0.75).items) == 60


# ---------------------------------------------------------------------------------------------------- an answer to what was seen coming (MV-4f)
OWN = sorted(max(0.02, x) for x in np.random.default_rng(4).normal(0.2, 0.09, 150).tolist())


def turning(seed, wait=0.0, **kw):
    """A shot, then one to the other side handed over 0.2 s before the body is free (or `wait` later than that), timed by one of `OWN`. -> (the rig, its handle, the free moment, when it was handed over)"""
    rig = Rig(facts=JJ2, humanize=True, seed=seed, **kw)
    rig.m.play(G.Turn("right"))
    rig.run(1.0)
    rig.m.play(G.GroundShot("right"))
    rig.run(1.5)
    free = rig.m.expect.free_at
    rig.run(free - 0.2 + wait)
    at = rig.t
    return rig, rig.m.play(G.JumpShot("left"), ("answer", None, OWN)), free, at


def test_a_turn_seen_coming_is_timed_from_the_free_moment_by_the_users_own_answers():
    got = []
    for seed in range(400):
        rig, h, free, _ = turning(seed)
        rig.run(4.0)
        a, walk = h.casts[0], rig.downs("left")[0]
        assert not h.refused and walk >= free - 1e-9 and rig.downs("shift")[-1] > walk      # no key of it in the swing
        assert close(a - free, h.gap) and rig.downs("space")[1] == a
        got.append((h.gap, a - walk))
    v = np.array([g for g, _ in got])
    assert OWN[0] <= v.min() and v.max() <= OWN[-1] + 1e-9
    # DRAWN AGAIN, NOT CLIPPED: an answer and a gesture that do not fit (its walk key would be down before the moment) are drawn anew; none piles up at the soonest one
    assert np.mean([g - need < 0.003 for g, need in got]) < 0.06
    for lo, hi in ((0.2, 0.25), (0.25, 0.3), (0.3, 0.4)):                 # (above every gesture's soonest the shares stand to each other as the user's)
        some = [x for x in OWN if x >= 0.2]
        assert abs(np.mean((v[v >= 0.2] >= lo) & (v[v >= 0.2] < hi)) - np.mean([lo <= x < hi for x in some])) < 0.1


def test_an_answers_turn_comes_the_games_step_before_its_throw():
    """The style's turn taps and its chords are drawn apart: one in 30 or so had the attack key before, or just after, the key that turns us, and the star flew the old way (docs/game_rules.md A5)."""
    st = make_style()
    for i in st["gestures"]["jump_shot"]:
        if "wup" in i and i["t"] % 2:
            i["lead"] = -0.035                             # (half of the taps after the jump key)
    for seed in range(200):
        rig, h, free, _ = turning(seed, style=st)
        rig.run(4.0)
        assert h.casts[0] - rig.downs("left")[0] >= MotorCfg().turn_step_s - 1e-9 and rig.downs("left")[0] >= free


def test_the_same_from_a_moment_that_has_passed_never_before_we_could_have_seen_it():
    rig = Rig(humanize=True, seed=1)
    late = 0
    for k in range(300):
        rig.run(5.0 * (k + 1))
        now, ref = rig.t, rig.t - 0.15
        h = rig.m.play(G.JumpShot(), ("answer", ref, OWN))
        rig.run(now + 2.0)
        assert rig.downs("shift")[-1] > now and close(h.casts[0] - ref, h.gap) and OWN[0] <= h.gap <= OWN[-1] + 1e-9
        late += h.casts[0] - now - h.draw["off"] < 0.003
    assert late < 18


def test_with_no_answer_of_theirs_slow_enough_left_it_is_a_reaction():
    rig = Rig(humanize=True, seed=1)
    for k in range(50):
        rig.run(5.0 * (k + 1))
        now = rig.t
        h = rig.m.play(G.JumpShot(), ("answer", now - 0.6, OWN))
        rig.run(now + 2.0)
        assert h.gap is None and rig.downs("shift")[-1] - now >= 0.02
    for ref, gap in ((0.8, 0.3), (0.65, 0.426)):           # humanizing off: the middle one, else the middle of those it can still give
        rig = Rig()
        rig.run(1.0)
        assert abs(rig.m.play(G.GroundShot(), ("answer", ref, [0.1, 0.2, 0.3, 0.4, 0.5])).gap - gap) < 0.002


# ---------------------------------------------------------------------------------------------------- the end of our own walk (the clearing loop's round 2)
CHANGES = sorted([-0.053, -0.045, -0.045] + [-0.037] * 9 + [-0.03] * 10 + [-0.022] * 14 + [-0.007] * 9 + [0.007] * 6 + [0.015, 0.016, 0.023, 0.023, 0.037, 0.038, 0.045, 0.053, 0.127, 0.149])


def ending(seed, moving=False, ahead=0.17, style=None, intent=None, answers=None):
    """Our walk to the left, its end foretold `ahead` s before it comes, and a shot to the right handed over then. -> (the rig, its handle, the end, when it was handed over)"""
    rig = Rig(facts=JJ2, humanize=True, seed=seed, style=style)
    rig.m.hold({"left"})
    rig.run(1.0)
    return rig, rig.m.play(intent or G.JumpShot("right", moving=moving), ("change", 1.0 + ahead, CHANGES, answers)), 1.0 + ahead, 1.0


def test_a_walks_end_seen_coming_rolls_over_into_the_shots_own_key_with_no_stand():
    got = []
    for seed in range(400):
        rig, h, end, at = ending(seed, moving=bool(seed % 2))
        assert rig.m.expect.facing(INF) == "right"
        rig.run(4.0)
        up, turn, jump, shot = rig.ups("left")[0], rig.downs("right")[0], rig.downs("shift")[0], h.casts[0]
        assert close(up, end) and close(turn - up, h.gap) and turn > at and jump > up                    # it comes up at its end, never both down at the chord
        assert shot - max(up, turn) >= MotorCfg().turn_step_s - 1e-9                                     # ... and the throw goes the new way
        assert rig.m.held() == ({"right"} if seed % 2 else set())
        got.append(turn - up)
    v = np.array(got)
    assert CHANGES[0] - 1e-9 <= v.min() and v.max() <= CHANGES[-1] + 1e-9
    u = np.array(CHANGES)                                                # NEVER FASTER THAN THE USER, in no part of the distribution: at no moment have more of ours been made than of
    assert max(np.mean(v <= x) - np.mean(u <= x + 0.00375) for x in u) < 0.076       # theirs (their keys sit on a grid of 7.5 ms; one-sided, 1 % by chance)
    assert np.percentile(v, 50) < 0.01 and len(set(np.round(v, 4))) > 200


def test_from_the_walks_end_to_the_throw_it_is_no_quicker_than_the_users_own():
    """A quicker instance is drawn again and the change of keys stays; the user's slow ones, who walked back first, are answered by the slowest there is, never by a wait."""
    own = sorted(np.random.default_rng(2).choice([0.12, 0.15, 0.17, 0.18, 0.19, 0.2, 0.5], 60).tolist())
    got = {a: [] for a in (None, tuple(own))}
    for answers, v in got.items():
        for seed in range(300):
            rig, h, end, at = ending(seed, moving=bool(seed % 2), answers=answers)
            rig.run(4.0)
            up, turn = rig.ups("left")[0], rig.downs("right")[0]
            assert close(up, end) and CHANGES[0] - 1e-9 <= turn - up <= CHANGES[-1] + 1e-9 and close(h.casts[0] - end, h.whole)
            v.append((h.whole, turn - up))
    free, held = (np.array(v) for v in got.values())
    u = np.array(own)
    ahead = lambda v: max(np.mean(v <= x) - np.mean(u <= x + 0.003) for x in u if x <= 0.2)          # (the share of ours made by a moment by which fewer of theirs were)
    assert ahead(held[:, 0]) < 0.09 < 0.2 < ahead(free[:, 0]) and held[:, 0].max() <= free[:, 0].max() + 0.03
    assert abs(np.median(held[:, 1]) - np.median(free[:, 1])) < 0.006    # no stand grows out of it


def test_a_walks_end_told_too_late_for_the_change_drawn_is_drawn_again_and_no_key_comes_before_now():
    for ahead in (0.03, 0.0, -0.1):
        v = []
        for seed in range(150):
            rig, h, end, at = ending(seed, ahead=ahead)
            rig.run(4.0)
            up, turn = rig.ups("left")[0], rig.downs("right")[0]
            assert min(up, turn) > at and CHANGES[0] - 1e-9 <= turn - up <= CHANGES[-1] + 1e-9
            v.append(turn - at)
        assert np.mean([x < 0.004 for x in v]) < 0.1                     # (none piles up at the soonest moment)


def test_with_no_change_of_theirs_left_it_is_a_reaction_and_the_walk_ends_with_it():
    rig = Rig(facts=JJ2, humanize=True, seed=3)
    rig.m.hold({"left"})
    rig.run(1.0)
    st = make_style()
    for i in st["gestures"]["jump_shot"]:
        i.update(lead=-0.2, wup=0.1)                                     # (every tap after its chord: none turns us in time)
    rig, h, end, at = ending(1, style=st)
    rig.run(4.0)
    assert min(rig.ups("left")[0], rig.downs("right")[0]) - at >= 0.02


def test_a_shot_handed_over_for_a_walks_end_and_taken_back_leaves_the_walk_as_it_was():
    for moving in (False, True):
        rig, h, end, at = ending(5, moving=moving)
        was = rig.m.expect.free_at
        rig.run(end - 0.1)
        assert not rig.m.begun(h) and was > end
        rig.m.cancel(h)
        assert rig.m.expect.free_at < 0 and rig.m.expect.facing(INF) == "left" and rig.m.want == {"left"}
        rig.m.hold({"left"})                                             # (the brain's: the walk goes on)
        rig.run(4.0)
        assert rig.m.held() == {"left"} and not rig.downs("right") and not rig.downs("space") and not rig.ups("left")


# ---------------------------------------------------------------------------------------------------- the draws
def test_no_instance_twice_running_and_none_replayed():
    lib = Library(make_style(), seed=5, humanize=True)
    rec = lib.kinds["jump_shot"]
    last = None
    for _ in range(600):
        d = lib.draw("jump_shot", 0.60, {"walk": 1, "after": "shot"})
        assert d["t"] != last
        last = d["t"]
        a = lib._times("jump_shot", d)
        for src in rec:                                    # ... with ANY recorded instance, not only its own
            b = lib._times("jump_shot", src)
            same = [abs((a[i + 1] - a[i]) - (b[i + 1] - b[i])) < 1e-4 for i in range(3)]
            assert not (same[0] and same[1]) and not (same[1] and same[2])
        lo, hi = min(i["jh"] for i in rec), max(i["jh"] for i in rec)
        assert lo <= d["jh"] <= hi                         # no hold under the user's shortest


def test_nothing_replayed_covers_a_chords_double_tap_presses():
    """A double tap's two events after the chord's own four: their gaps may not repeat a recorded chord's either
    (the gate's check reads every jump and attack event of a gesture: PLAN-motor step M2, decision 6 ii)."""
    lib = Library(make_style(), seed=5, humanize=True)
    rec = next(i for i in lib.kinds["jump_shot"] if "x" not in i)
    t = sorted((0.0, rec["jh"], rec["off"], rec["off"] + rec["ah"]))
    g1, g2 = t[1] - t[0], t[2] - t[1]                      # a recorded chord's first two gaps
    d = {"off": 0.0431, "jh": 0.3017, "ah": 0.1113}        # a chord of its own: events 0, 0.0431, 0.1544, 0.3017
    assert lib._fresh("jump_shot", d, rec)
    d["x"] = [[d["jh"] + g1, g2]]                          # jump-up, second press down, up: the recorded gaps
    assert not lib._fresh("jump_shot", d, rec)


def test_one_seed_is_one_stream_whatever_the_hash_seed():
    """hold() walks sets of key names: their order (Python's per-process hash seed) must not reach the draws."""
    code = ("import sys; sys.path.insert(0, 'tests'); from test_motor_gestures import Rig\n"
            "rig = Rig(humanize=True, seed=7)\n"
            "for keys in ({'left', 'up'}, {'right', 'down'}, {'left', 'up', 'down'}, set(), {'up', 'right'}, {'left'}) * 3:\n"
            "    rig.m.hold(keys); rig.run(rig.t + 0.4)\n"
            "print([(round(t, 6), k, e) for t, k, e in rig.events])\n")
    root = Path(__file__).resolve().parents[1]
    outs = {subprocess.run([sys.executable, "-c", code], cwd=root, env={**os.environ, "PYTHONHASHSEED": s},
                           capture_output=True, text=True, check=True).stdout for s in ("1", "2", "3", "4")}
    assert len(outs) == 1 and len(next(iter(outs))) > 200


def test_the_tempo_makes_neighbouring_holds_alike_and_keeps_their_distribution():
    lib = Library(make_style(n=400), seed=2, humanize=True)
    jh = np.log([lib.draw("jump_shot", 0.60)["jh"] for _ in range(4000)])
    r1 = np.corrcoef(jh[:-1], jh[1:])[0, 1]
    r5 = np.corrcoef(jh[:-5], jh[5:])[0, 1]
    # the hold's share of the chord's speed score (0.8) x c x phi = 0.36, then x c x phi^5 = 0.24: a slow state
    assert 0.25 < r1 < 0.47 and 0.12 < r5 < r1
    rec = np.sort(np.log([i["jh"] for i in lib.kinds["jump_shot"] if i["sw"] == 0.60]))
    got = np.sort(jh)
    x = np.concatenate([rec, got])
    ks = np.abs(np.searchsorted(rec, x, "right") / len(rec) - np.searchsorted(got, x, "right") / len(got)).max()
    assert ks < 0.06                                       # every instance is taken equally often
    lib0 = Library({**make_style(n=400), "tempo": {}}, seed=2, humanize=True)
    jh0 = np.log([lib0.draw("jump_shot", 0.60)["jh"] for _ in range(4000)])
    assert abs(np.corrcoef(jh0[:-1], jh0[1:])[0, 1]) < 0.06


def test_a_chords_two_holds_move_together_as_recorded():
    lib = Library(make_style(n=400), seed=4, humanize=True)
    rec = [(math.log(i["jh"]), math.log(i["ah"])) for i in lib.kinds["jump_shot"] if i["sw"] == 0.60]
    got = [(math.log(d["jh"]), math.log(d["ah"])) for d in (lib.draw("jump_shot", 0.60) for _ in range(3000))]
    assert abs(np.corrcoef(*zip(*rec))[0, 1] - np.corrcoef(*zip(*got))[0, 1]) < 0.05


# ---------------------------------------------------------------------------------------------------- the hand rules
def test_no_loot_press_while_jump_or_attack_is_down_and_the_reverse():
    rig = Rig()
    rig.m.play(G.JumpShot())
    rig.m.play(G.LootBurst(3))
    rig.m.play(G.JumpShot())
    rig.run(5.0)
    z, zu = rig.downs("z"), rig.ups("z")
    chord_end = max(rig.ups("shift")[0], rig.ups("space")[0])
    assert len(z) == 3 and z[0] >= chord_end + KEY_GAP - 1e-9
    assert rig.downs("shift")[1] >= zu[-1] + KEY_GAP - 1e-9        # the next chord waits for the burst's last up


def test_no_buff_key_in_a_chord_and_an_urgent_tap_goes_at_once():
    rig = Rig()
    rig.m.play(G.JumpShot())
    rig.m.play(G.BuffCast("buff:Haste", 2))
    rig.m.play(G.Tap("hp", urgent=True))
    rig.run(3.0)
    assert len(rig.downs("1")) == 2 and rig.downs("1")[0] >= max(rig.ups("shift")[0], rig.ups("space")[0])
    assert rig.downs("delete")[0] < 0.01


def test_a_potion_in_a_flight_has_its_own_place():
    rig = Rig()
    rig.m.play(G.JumpShot())
    rig.run(0.01)                                          # the jump key is down: we are in the flight
    h = rig.m.play(G.Tap("mp"))
    rig.run(3.0)
    jd, ad, p = rig.downs("shift")[0], rig.downs("space")[0], rig.downs("end")[0]
    assert h.draw["ctx"] == "flight"
    assert POTION_WINDOW[0] - 1e-9 <= p - jd <= POTION_WINDOW[1] + 1e-9
    assert abs(p - jd) >= CHORD_CLEAR - 1e-9 and abs(p - ad) >= CHORD_CLEAR - 1e-9


# ---------------------------------------------------------------------------------------------------- the walk keys
def test_a_moving_jump_shot_presses_its_walk_key_first_and_leaves_it_down():
    rig = Rig()
    h = rig.m.play(G.JumpShot("right", moving=True))
    rig.run(2.0)
    assert close(rig.downs("shift")[0] - rig.downs("right")[0], h.draw["lead"]) and "wup" not in h.draw
    assert rig.ups("right") == [] and "right" in rig.m.want and rig.m.held() == {"right"}
    rig.m.play(G.JumpShot("right", moving=True))           # it is down now: nothing more of it
    rig.run(4.0)
    assert len(rig.downs("right")) == 1
    rig.m.hold(set())
    rig.run(5.0)
    assert len(rig.ups("right")) == 1 and rig.m.held() == set()


def test_a_shot_the_other_way_turns_with_a_tap_before_the_attack_key():
    rig = Rig()
    rig.m.play(G.Turn("right"))
    rig.run(1.0)
    assert rig.m.expect.facing(rig.t) == "right"
    h = rig.m.play(G.JumpShot("left"))
    rig.run(3.0)
    ld, lu, ad = rig.downs("left"), rig.ups("left"), rig.downs("space")
    assert len(ld) == 1 and len(lu) == 1 and ld[0] <= ad[0] and "wup" in h.draw
    assert rig.m.expect.facing(ad[0]) == "left"
    rig.m.play(G.JumpShot("left"))                         # facing that way already: no walk key
    rig.run(5.0)
    assert len(rig.downs("left")) == 1


def test_hold_swaps_the_walk_keys_as_a_drawn_turn():
    gaps = []
    for seed in range(40):
        rig = Rig(humanize=True, seed=seed)
        rig.m.hold({"left"})
        rig.run(1.0)
        rig.m.hold({"right"})
        rig.run(2.0)
        gaps.append(rig.downs("right")[0] - rig.ups("left")[0])
        assert rig.m.held() == {"right"}
    rec = [i["g"] for i in make_style()["gestures"]["turn"]]
    assert min(gaps) < 0 < max(gaps)                       # both down for a moment in some, a gap in others
    assert min(rec) - 0.02 <= min(gaps) and max(gaps) <= max(rec) + 0.02


def test_a_turn_inside_a_gesture_lets_the_other_key_go():
    rig = Rig()
    rig.m.hold({"left"})
    rig.run(1.0)
    h = rig.m.play(G.JumpShot("right", moving=True))
    rig.run(3.0)
    assert "tgap" in h.draw and close(rig.downs("right")[0] - rig.ups("left")[0], h.draw["tgap"], 1e-6) \
        or rig.ups("left")[0] <= rig.downs("left")[0] + KEY_GAP + 1e-9
    assert rig.m.want == {"right"} and rig.m.held() == {"right"}


# ---------------------------------------------------------------------------------------------------- the backward shot
def test_a_backward_jump_shot_turns_away_jumps_and_shoots_back():
    """PLAN-utility step 2a: the walk key away from the mob (B), the jump key, the mob's side (A), B up, the attack -
    as the drawn instance has them, from the jump key-down; nothing left down; we face the side shot."""
    rig = Rig()
    h = rig.m.play(G.BackShot("left"))
    rig.run(3.0)
    d = h.draw
    (bd,), (jd,), (ld,), (ad,) = rig.downs("right"), rig.downs("shift"), rig.downs("left"), rig.downs("space")[:1]
    assert bd < jd < ld < rig.ups("right")[0] and ld < ad and h.draw["walk"] == 0
    assert close(bd - jd, d["bd"]) and close(ld - jd, d["ad"]) and close(rig.ups("right")[0] - ld, d["bo"])
    assert close(rig.ups("left")[0] - ld, d["wh"]) and close(ad - ld, d["aa"]) and close(ad - jd, d["off"])
    assert close(rig.ups("shift")[0] - jd, d["jh"]) and close(rig.ups("space")[0] - ad, d["ah"])
    assert h.casts == [ad] and h.takeoff == jd and not h.refused
    assert rig.m.held() == set() and rig.m.want == set() and rig.m.expect.facing(rig.t) == "left"


def test_a_backward_jump_shot_walking_away_presses_no_away_key_and_lets_it_go():
    rig = Rig()
    rig.m.hold({"right"})                                  # walking away from the mob on the left
    rig.run(1.0)
    h = rig.m.play(G.BackShot("left"))
    rig.run(4.0)
    assert len(rig.downs("right")) == 1 and "bd" not in h.draw     # (the walk context: the pool's own back-off)
    ld = rig.downs("left")[0]
    assert rig.downs("shift")[0] < ld and close(rig.ups("right")[0] - ld, h.draw["bo"])
    assert rig.m.want == set() and rig.m.held() == set()


def test_a_backward_jump_shot_presses_the_away_key_itself_when_its_hold_is_ending():
    """B down but its release already planned (the brain let it go a moment ago) is not held: the gesture presses B
    again itself, after that release - B is down at the jump key-down (step 2a's grader: 10 shots in 342 lost so)."""
    rig = Rig()
    rig.m.hold({"right"})
    rig.run(1.0)
    rig.m.hold(set())                                      # let go; its key-up not sent yet
    h = rig.m.play(G.BackShot("left"))
    rig.run(4.0)
    (b0, b1), (u0, u1), (jd,) = rig.downs("right"), rig.ups("right"), rig.downs("shift")
    assert "bd" in h.draw and u0 + KEY_GAP - 1e-9 <= b1 < jd < u1 and rig.downs("left")[0] > jd


def test_a_backward_jump_shot_asked_just_after_its_away_key_keeps_that_press():
    """The away key (B) asked held, the backward shot asked before B's press has gone down (the next tick): the
    gesture's later release of B must not cancel the press - B goes down, and comes up after A's down (2a's
    diagnosis: the shot then stayed in place)."""
    rig = Rig()
    rig.m.hold({"right"})                                  # its key-down is still to be sent
    h = rig.m.play(G.BackShot("left"), anchor=("free", None))
    rig.run(3.0)
    assert "bd" not in h.draw and len(rig.downs("right")) == 1
    (bd,), (bu,), (jd,), (ld,) = rig.downs("right"), rig.ups("right"), rig.downs("shift"), rig.downs("left")
    assert bd < jd < ld < bu and close(bu - ld, h.draw["bo"]) and rig.m.held() == set()


def test_a_backward_jump_shot_lets_the_mob_sides_key_go_first():
    rig = Rig()
    rig.m.hold({"left"})                                   # walking up to the mob on the left
    rig.run(1.0)
    rig.m.play(G.BackShot("left"))
    rig.run(4.0)
    (lu0, lu1), (ld0, ld1) = rig.ups("left"), rig.downs("left")
    assert lu0 < rig.downs("shift")[0] < ld1 and ld0 < 1.0     # let go before the jump, pressed again after it
    assert rig.m.held() == set()


def test_a_backward_draw_never_puts_the_mob_side_key_before_the_jump_key():
    """The user, 2026-12-12 (answer 3): the gesture always has A after the jump key. Every draw keeps A's down inside
    the recorded range (none before the jump), both keys down together (B's up after A's down), the attack after A -
    over many draws with humanizing on, and nothing replayed."""
    lib = Library(make_style(), seed=3, humanize=True)
    rec = lib.kinds["back_shot"]
    for prefer in ({"walk": 0, "after": "shot"}, {"walk": 1, "after": None}):
        for _ in range(800):
            d = lib.draw("back_shot", 0.75, prefer)
            assert d["ad"] >= min(i["ad"] for i in rec) > 0 and d["bo"] > 0 and d["aa"] > 0
            assert close(d["off"], d["ad"] + d["aa"], 1e-9)
            assert d["off"] <= max(i["off"] for i in rec) + 1e-9 and d["aa"] >= min(i["aa"] for i in rec) - 1e-9
            a = lib._times("back_shot", d)
            for src in rec:
                b = lib._times("back_shot", src)
                same = [abs((a[i + 1] - a[i]) - (b[i + 1] - b[i])) < 1e-4 for i in range(3)]
                assert not (same[0] and same[1]) and not (same[1] and same[2])
    rig = Rig(humanize=True, seed=11)
    for _ in range(60):
        rig.m.play(G.BackShot("left"), anchor=("free", None))
        rig.run(rig.t + 1.2)
    jd, ld = rig.downs("shift"), rig.downs("left")
    assert len(jd) == len(ld) == 60 and all(a < b for a, b in zip(jd, ld))


def test_no_backward_draw_puts_A_within_one_game_frame_of_the_jump_key():
    """docs/game_rules.md A4 (2026-12-12): the turning key one game frame or more after the jump key-down, or the hop
    can go nowhere - the user's answer 2: such instances are left out (config Motor.back_after_s), whatever the style
    holds (this one has A from 7 ms after the jump key)."""
    margin = MotorCfg().back_after_s
    assert abs(margin - 1 / 60) < 1e-9
    assert min(i["ad"] for i in make_style()["gestures"]["back_shot"]) < margin       # (the style does hold some)
    for humanize in (False, True):
        lib = Library(make_style(), seed=4, humanize=humanize)
        for prefer in ({"walk": 0, "after": "shot"}, {"walk": 1, "after": None}):
            assert all(lib.draw("back_shot", sw, prefer)["ad"] >= margin for sw in (0.60, 0.75) for _ in range(300))
    rig = Rig(humanize=True, seed=12)
    for _ in range(60):
        rig.m.play(G.BackShot("left"), anchor=("free", None))
        rig.run(rig.t + 1.2)
    assert all(b - a >= margin - 1e-9 for a, b in zip(rig.downs("shift"), rig.downs("left")))


def test_a_backward_jump_shot_is_refused_without_one_in_the_style():
    style = make_style()
    del style["gestures"]["back_shot"]
    h = Rig(style=style).m.play(G.BackShot("left"))
    assert h.refused and "back_shot" in h.why


def test_a_backward_jump_shot_asked_while_the_body_is_busy_jumps_only_once_it_is_free():
    """PLAN-utility step 2a f: the brain hands a backward shot like any jump-shot - asked "now" while a swing or a
    flight runs, its jump key goes down only once the body is free (E7, as every jump's); its jump and attack keys
    are the profile's: without them it is refused."""
    for facts in (JJ2, REF, FINAL):
        rig = Rig(facts=facts, humanize=True, seed=5)
        for n in range(40):
            rig.m.play(G.BackShot("left" if n % 4 else "right") if n % 2 else G.JumpShot())
            rig.run(rig.t + 0.07)
        rig.run(rig.t + 60)
        jd, ad = rig.downs("shift"), rig.downs("space")
        assert len(jd) == 40
        free = -INF
        casts = iter(sorted(ad))
        for j in jd:
            assert j >= free - 1e-9, facts
            a = next(t for t in casts if t >= j - 0.3)
            free = max(a + facts["us.swing_s"], j + facts["us.air_s"])
    short = {**FINAL, "us.swing_s": 0.45}                  # asked after the swing's end, before the landing, walking
    for anchor in (None, ("free", None)):                  # away already (no lead of the away key's own press)
        rig = Rig(facts=short)
        rig.m.hold({"right"})
        rig.run(0.5)
        rig.m.play(G.JumpShot("right", moving=True))
        ex = rig.m.expect
        assert ex.air_until > ex.swing_until + 0.1
        rig.run((ex.swing_until + ex.air_until) / 2)
        free = ex.free_at
        h = rig.m.play(G.BackShot("left"), anchor=anchor)
        rig.run(rig.t + 3.0)
        assert not h.refused and rig.downs("shift")[1] >= free - 1e-9, anchor
    for lacks in ("jump", "attack"):
        rig = Rig(roles={k: v for k, v in ROLES.items() if k != lacks})
        h = rig.m.play(G.BackShot("left"))
        rig.run(2.0)
        assert h.refused and lacks in h.why and rig.events == []


# ---------------------------------------------------------------------------------------------------- the frame rule
def _tick_phase(seed: int, frame_rule: bool = True) -> float:
    """n x R^2 of the key events' phase inside their tick (random phases: 1 on average, over 3 in 5 % of runs) for
    4 minutes of a brain that acts only at ticks - 30 a second, 19 ms after the frame."""
    P = 1 / 30
    rig = Rig(humanize=True, seed=seed, period=P)
    if not frame_rule:
        rig.m._dither = lambda: 0.0
    r = random.Random(seed + 100)
    side, k = "left", 0
    while rig.t < 240.0:
        k += 1
        rig.run(k * P + 0.019)
        rig.m.tick(k * P)
        u = r.random()
        if u < 0.03:
            side = G.OTHER[side]
            rig.m.hold({side})
        elif u < 0.05:
            rig.m.hold(set())
        elif u < 0.09:
            rig.m.play(G.JumpShot(side, moving=r.random() < 0.5), anchor=("free", None) if r.random() < 0.6 else None)
        elif u < 0.10:
            rig.m.play(G.LootBurst(r.randint(1, 6)))
        elif u < 0.105:
            rig.m.play(G.Tap("hp", urgent=r.random() < 0.5))
    rig.run(rig.t + 5)
    ph = np.array([((t - 0.019) % P) / P for t, _, _ in rig.events]) * 2 * np.pi
    assert len(ph) > 1500
    return len(ph) * float(np.cos(ph).mean() ** 2 + np.sin(ph).mean() ** 2)


def test_no_key_event_is_locked_to_the_ticks():
    """The frame rule (PLAN-motor E7; the check of E5 b: R <= sqrt(3 / n), i.e. n x R^2 <= 3). Over five runs the
    mean of n x R^2 stays near a random stream's 1; with the rule's uniform 0..1 period taken out it does not."""
    z = [_tick_phase(seed) for seed in range(5)]
    assert sum(z) / len(z) < 2.0 and max(z) < 6.0, z
    assert _tick_phase(0, frame_rule=False) > 10.0


# ---------------------------------------------------------------------------------------------------- the rest
def test_a_held_shot_keeps_the_key_down_through_its_casts():
    rig = Rig()
    h = rig.m.play(G.HeldShot(casts=3))
    rig.run(4.0)
    hold = rig.ups("space")[0] - rig.downs("space")[0]
    assert 2 * 0.60 < hold < 3 * 0.60 and len(h.casts) == 3
    assert close(rig.m.expect.swing_until, rig.downs("space")[0] + 3 * 0.60)
    rig = Rig()
    rig.m.play(G.HeldShot(casts=2, jump=True))
    rig.run(4.0)
    assert len(rig.downs("shift")) == 1 and rig.downs("shift")[0] <= rig.downs("space")[0]


def test_a_double_tap_stays_inside_our_swing():
    st = make_style()
    for i in st["gestures"]["jump_shot"]:
        i["x"] = [[i["off"] + i["ah"] + 0.10, 0.09], [i["off"] + 0.70, 0.09]]     # the second: past a 0.60 s swing
    rig = Rig(style=st)
    h = rig.m.play(G.JumpShot())
    rig.run(3.0)
    ad = rig.downs("space")
    assert len(ad) == 2 and ad[1] < ad[0] + 0.60 and h.casts == [ad[0]]
    assert rig.ups("space")[1] < ad[0] + 0.60


def test_cancel_drops_what_was_not_sent():
    rig = Rig(facts=JJ2)
    rig.m.play(G.JumpShot())
    h = rig.m.play(G.JumpShot(), anchor=("free", None))
    until = rig.m.expect.swing_until
    rig.run(0.5)
    rig.m.cancel(h)
    rig.run(4.0)
    assert h.cancelled and not h.done and len(rig.downs("shift")) == 1 and rig.m.held() == set()
    assert rig.m.expect.swing_until < until                # the expectations went back with it
    shots = len(rig.downs("space"))
    h = rig.m.play(G.JumpShot())
    rig.run(rig.t + 0.01)                                  # its jump key is down
    rig.m.cancel(h)
    rig.run(rig.t + 2.0)
    assert len(rig.downs("shift")) == 2 and len(rig.ups("shift")) == 2 and len(rig.downs("space")) == shots


def _one_press_of(rig, key="left"):
    """The walk key is held as asked: down, by one press; let go it comes up, asked again it goes down."""
    m = rig.m
    rig.run(rig.t + 1.5)
    assert key in m.want and key in m.held()
    assert sum(e[1] == INF for e in m.plan[key]) == 1
    m.hold(set())
    rig.run(rig.t + 0.5)
    assert key not in m.held()
    m.hold({key})
    rig.run(rig.t + 0.5)
    assert key in m.held()


def test_a_moving_shot_inside_a_turns_gap_is_the_held_keys_one_press():
    """The brain turned the walk round and the new key's down is still to come (the drawn gap): the shot's own press of
    it comes first. Two presses were left open, and the second was never let go."""
    style = make_style()
    style["gestures"]["turn"] = [{"s": 0, "t": i, "g": 0.3 + 0.002 * i} for i in range(40)]      # (longer than the user's)
    waiting = 0
    for seed in range(40):
        rig = Rig(humanize=True, seed=seed, style=style)
        rig.m.hold({"right"})
        rig.run(rig.t + 0.8)
        rig.m.hold({"left"})
        rig.run(rig.t + 0.02)
        waiting += "left" not in rig.m.held()
        rig.m.play(G.JumpShot("left", moving=True))
        _one_press_of(rig)
    assert waiting >= 5


def test_a_moving_shot_on_a_turn_taps_key_keeps_it_down():
    """The walk key is down for a tap (a turn's) when the moving shot comes: it came up at the tap's end, held by nobody."""
    for seed in range(40):
        rig = Rig(humanize=True, seed=seed)
        rig.m.play(G.Turn("left"))
        while "left" not in rig.m.held():
            rig.run(rig.t + 0.005)
        rig.m.play(G.JumpShot("left", moving=True))
        _one_press_of(rig)


def test_a_moving_shot_taken_back_leaves_its_walk_key_held():
    """Taken back before any of its keys went out: its walk key stays in the held set, and its press went with it."""
    for seed in range(20):
        rig = Rig(humanize=True, seed=seed)
        rig.m.play(G.JumpShot("right"))
        rig.run(rig.t + 0.2)
        h = rig.m.play(G.JumpShot("left", moving=True), ("free", None))
        assert all(rig.m.keys.pending(e[2]) for e in h.presses)
        rig.m.cancel(h)
        _one_press_of(rig)


def test_what_perception_should_show_and_what_it_did_not():
    P = 1 / 30
    rig = Rig(facts=JJ2, period=P)
    h = rig.m.play(G.JumpShot())
    ex = rig.m.expect
    assert [e["what"] for e in ex.open] == ["takeoff", "cast"]
    to, cast = ex.open
    assert close(to["until"] - to["t"], 0.12) and close(cast["until"] - cast["t"], 0.35 + P)
    rig.run(0.05)
    assert rig.m.confirm("takeoff", 0.045)["t"] == h.takeoff
    assert close(ex.air_until, 0.045 - P / 2 + 0.563)      # the landing: the first air frame - half a period + the air time
    rig.run(1.0)
    rig.m.tick()
    assert [e["what"] for e in rig.m.missed] == ["cast"] and ex.open == []


def test_a_jump_press_planned_in_mid_flight_does_not_keep_the_take_off_from_its_landing():
    """2b-2's offline pass, item `early` (the final state's arena, seed 4, 149.74 s): a jump-shot whose instance holds a
    second jump press in mid-flight (`xj`: made to do nothing) set the Motor's last jump to that press when it was
    PLANNED, so the take-off seen 0.05 s later no longer answered the last jump and its landing stayed the level one -
    the slope's longer air time the Door gave was dropped, the next chord went down 0.037 s before the real landing."""
    P = 1 / 30
    style = make_style()
    for c in style["gestures"]["jump_shot"]:
        c["xj"] = [[c["jh"] + 0.10, 0.06]]
    rig = Rig(facts=FINAL, period=P, style=style)
    h = rig.m.play(G.JumpShot())
    ex = rig.m.expect
    assert len([e for e in h.presses if e[4] == "shift"]) == 2         # the in-flight press is planned
    rig.run(0.05)
    assert rig.m.confirm("takeoff", 0.045, air=0.737)["t"] == h.takeoff
    assert close(ex.air_until, 0.045 - P / 2 + 0.737)                  # the slope's own air time is the landing
    assert close(ex.jump_t, h.takeoff)                                  # the jump press is the one that took off


def test_the_shell_is_unchanged_without_a_style():
    t = [0.0]
    ev = []
    m = Motor(lambda k, up: ev.append((k, up)), lambda: True, Humanizer(0.0, 1), Humanize(seed=1), clock=lambda: t[0])
    assert m.play(G.JumpShot()).refused
    m.hold({"right"})
    m.keys.pump(0.1)
    assert ev == [("right", False)]


# ---- a draw that fits its target (PLAN-damage D3): the user's own instances inside a span ---------------------------
def test_a_draw_inside_a_span_is_one_of_the_users_instances_in_it_by_the_tempo_as_ever():
    """The chord's offset limited to a span: every draw's is inside it, every instance in it is used, the holds keep
    the pool's distribution and the tempo still makes neighbouring holds alike."""
    lib = Library(make_style(n=120), seed=2, humanize=True)
    pool, within = lib.pool("jump_shot", 0.75), {"off": (0.06, 0.075)}
    inside = [i for i in pool.items if 0.06 <= i["off"] <= 0.075]
    assert 10 < len(inside) < 0.6 * len(pool.items)
    got, used = [], set()
    for _ in range(3000):
        d = lib.draw("jump_shot", 0.75, within=within)
        assert 0.06 - 1e-9 <= d["off"] <= 0.075 + 1e-9
        used.add(d["t"])
        got.append(d["ah"])
    assert used == {i["t"] for i in inside}
    want = sorted(i["ah"] for i in inside)
    assert abs(sorted(got)[len(got) // 2] - want[len(want) // 2]) < 0.01
    r = np.corrcoef(got[:-1], got[1:])[0, 1]
    assert r > 0.15, r
    assert lib.spans["asked"] == 3000 and lib.spans["nobody"] == 0


def test_a_span_nobody_fits_is_a_free_draw_and_counted():
    lib, free = (Library(make_style(), seed=4, humanize=True) for _ in range(2))
    assert lib.draw("jump_shot", 0.75, within={"off": (0.5, 0.6)}) == free.draw("jump_shot", 0.75)
    assert lib.spans == {"asked": 1, "nobody": 1}
    off = Library(make_style(), humanize=False)
    d = off.draw("jump_shot", 0.75, within={"off": (0.08, 0.09)})       # humanizing off: the middle one of those inside
    assert 0.08 <= d["off"] <= 0.09 and d == off.draw("jump_shot", 0.75, within={"off": (0.08, 0.09)})


def test_a_backward_draw_inside_a_span_keeps_its_keys_in_order():
    lib = Library(make_style(), seed=3, humanize=True)
    rec = lib.kinds["back_shot"]
    for _ in range(800):
        d = lib.draw("back_shot", 0.75, {"walk": 0, "after": "shot"}, within={"off": (0.08, 0.13)})
        assert 0.08 - 1e-9 <= d["off"] <= 0.13 + 1e-9 and d["ad"] >= min(i["ad"] for i in rec) > 0
        assert close(d["off"], d["ad"] + d["aa"], 1e-9) and d["aa"] >= min(i["aa"] for i in rec) - 1e-9


def test_the_motor_plays_a_chord_and_a_turn_tap_inside_the_spans_asked():
    for seed in range(1, 25):
        rig = Rig(facts=JJ2, humanize=True, seed=seed)
        rig.m.play(G.Turn("right"))
        rig.run(1.0)
        h = rig.m.play(G.JumpShot("left", off=(0.05, 0.06), lead=(0.07, 0.085)))
        rig.run(3.0)
        (jd,), ad, ld, lu = rig.downs("shift")[:1], rig.downs("space"), rig.downs("left"), rig.ups("left")
        assert not h.refused and 0.05 - 1e-6 <= ad[0] - jd <= 0.06 + 1e-6
        assert 0.07 - 1e-6 <= jd - ld[0] <= 0.085 + 1e-6 and len(ld) == len(lu) == 1
        h = rig.m.play(G.BackShot("left", off=(0.09, 0.14)))
        rig.run(5.0)
        assert 0.09 - 1e-6 <= h.draw["off"] <= 0.14 + 1e-6
    assert G.JumpShot("left") == G.JumpShot("left", off=None, lead=None)


def test_a_turn_tap_whose_spans_name_its_key_up_too_is_played_inside_both():
    """PLAN-movement MV-4d d: `lead` = (lo, hi, up lo, up hi): the tap held through the jump, or let go before it."""
    style = make_style()
    n = 0
    for i in style["gestures"]["jump_shot"]:                               # every second turning instance lets its walk key go before the jump
        if "wup" in i and "lead" in i:
            n += 1
            i["lead"], i["wup"] = 0.10 + 0.002 * (n % 9), (-0.03 if n % 2 else 0.09) + 0.001 * (n % 7)
    assert n > 9
    for lo, hi in ((-0.05, 0.02), (0.05, 0.2)):
        for seed in range(1, 12):
            rig = Rig(facts=JJ2, humanize=True, seed=seed, style=style)
            rig.m.play(G.Turn("right"))
            rig.run(1.0)
            rig.m.play(G.JumpShot("left", lead=(0.09, 0.13, lo, hi)))
            rig.run(3.0)
            (jd,), ld, lu = rig.downs("shift")[:1], rig.downs("left"), rig.ups("left")
            assert 0.09 - 1e-6 <= jd - ld[0] <= 0.13 + 1e-6 and lo - 1e-6 <= lu[0] - jd <= hi + 1e-6
