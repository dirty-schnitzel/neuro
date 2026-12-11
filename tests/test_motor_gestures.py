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
    return {
        "name": "test", "sources": [], "device": {"period_ms": 7.5},
        "gestures": {
            "jump_shot": js, "jump": jumps, "ground_shot": ground, "held_shot": held,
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


def test_the_shell_is_unchanged_without_a_style():
    t = [0.0]
    ev = []
    m = Motor(lambda k, up: ev.append((k, up)), lambda: True, Humanizer(0.0, 1), Humanize(seed=1), clock=lambda: t[0])
    assert m.play(G.JumpShot()).refused
    m.hold({"right"})
    m.keys.pump(0.1)
    assert ev == [("right", False)]
