"""L in a hunt with no start jumps (neuro/card/lateness.py, PLAN-card-hunt step 2b, gate G2b's tests): the correction on
recorded jumps, on the simulated game with the real measurer (track/measure.py) on a fake clock, what is no case, the two
stops, the last hunt's value. In the hunt itself: tests/test_card_hunt.py."""
import json
import random
import statistics
from pathlib import Path
from types import SimpleNamespace

import pytest

from neuro import profile
from neuro.card import lateness as LATE
from neuro.config import Config, MotorCheck
from neuro.track import facts as F
from neuro.track.graph import AIR, STAND
from neuro.track.measure import SelfMeasure
from test_motor_check import Game

LAGS = json.loads((Path(__file__).parent / "data" / "card_jump_lags.json").read_text(encoding="utf-8"))
HOST = MotorCheck().host_takeoff_lag_s
P = 1 / 30


# ============================================================================== recorded jumps
@pytest.mark.parametrize("rec, n", [("rec1", 234), ("hunt", 51)])
@pytest.mark.parametrize("L0", [0.055, 0.066, 0.086])
def test_after_25_recorded_jumps_L_is_within_12_ms_of_the_runs_own_median(rec, n, L0):
    v = [x - HOST for x in LAGS[rec]]
    assert len(v) == n
    own, off = statistics.median(v), []
    for i in range(n - 25 + 1):                                 # (from every place in the recording)
        late = LATE.Lateness(MotorCheck(), L0, "shift")
        assert not any(late.case(x) for x in v[i:i + 25])
        for _ in range(60):
            assert abs(late.step()) <= 0.001 + 1e-12
        assert late.L == pytest.approx(late.target)
        off.append(abs(late.L - own))
    off.sort()
    assert off[int(round(0.9 * (len(off) - 1)))] <= 0.012, off[-5:]


# ============================================================================== the simulated game, a fake clock
class Play:
    """Jumps in place in the simulated game seen `true` s late, 30 looks a second: the hunt's own order (step, the time
    handed on, the measurer, look). `lag`: such that the host's median take-off lag is its 0.038 s (the picture's 3 px and
    half a look are in it). `even`: the keys spread evenly over the look (no luck of the draw); else drawn."""

    def __init__(self, true=0.085, L0=0.065, move=True, seed=1, hp=lambda n, t: 500, deaf=(), check=None, even=False):
        self.true, self.move, self.hp, self.even = true, move, hp, even
        self.game = Game(lag=HOST - 0.0055 - P / 2)
        self.game.deaf_jumps = set(deaf)
        self.late = LATE.Lateness(check or MotorCheck(), L0, "space")
        self.reg = F.base(Config())
        F.add_profile(self.reg, profile.load("JenkinsJob2"))
        self.meas = SelfMeasure(self.reg, SimpleNamespace(roles=lambda: {"jump": "space", "attack": "q"}, skills=[], items=[]),
                                skills={})
        self.rnd, self.n, self.t, self.last_t = random.Random(seed), 0, 0.0, -1.0
        self.next, self.togame, self.tohunt = 1.0, [], []
        self.steps, self.why, self.jump_at = [], None, []

    def key(self, t, key, down):
        self.togame.append((t, {"space": "jump", "q": "attack"}.get(key, key), down))
        self.tohunt.append({"t": t, "key": key, "down": down})
        self.togame.sort(key=lambda k: k[0])
        self.tohunt.sort(key=lambda k: k["t"])

    def press(self, t, key="space", hold=0.08):
        if key == "space":
            self.jump_at.append(t)
        self.key(t, key, True)
        self.key(t + hold, key, False)

    def look(self):
        self.n += 1
        a = self.n * P
        if a >= self.next:                                      # a jump about every 0.9 s, anywhere in a look
            k = len(self.jump_at)
            self.press(a + (P * (k * 0.618034 % 1.0) if self.even else self.rnd.uniform(0.0, P)))
            self.next = a + self.rnd.uniform(0.85, 1.1)
        while self.togame and self.togame[0][0] <= a - self.true:
            self.game.key(*self.togame.pop(0))
        v = self.game.view(a - self.true)
        d = self.late.step()
        self.steps.append(d)
        if d and self.move:
            self.meas.clock_moved(d, self.last_t)
        t = a - self.late.L
        assert t > self.last_t                                  # no time handed on goes back
        self.last_t = t
        keys = []
        while self.tohunt and self.tohunt[0]["t"] <= t:
            keys.append(self.tohunt.pop(0))
        place = SimpleNamespace(x=v.x, y=v.y, place=AIR if v.place == "air" else STAND, node=7)
        self.meas.update(t, SimpleNamespace(place=place, seen=v.seen, held=set(), hp=None, mp=None), keys)
        self.why = self.late.look(a, keys, v.seen, v.place, v.y, self.hp(self, a))
        return self.why

    def run(self, cases, looks=6000):
        while len(self.late.values) < cases and not self.why:
            self.look()
            assert self.n < looks, self.late.left
        for _ in range(0 if self.why else 30):
            self.look()
        return self


def test_a_true_L_of_85_ms_from_a_start_of_65_and_the_take_off_lag_not_counted_twice():
    p = Play(even=True).run(40)
    assert abs(p.late.L - 0.085) <= 0.005, p.late.line()
    assert abs(p.reg["us.takeoff_lag_s"] - HOST) <= 0.010, p.reg["us.takeoff_lag_s"]
    assert max(map(abs, p.steps)) <= 0.001 + 1e-12 and sum(p.steps) == pytest.approx(p.late.L - 0.065)


def test_the_same_with_the_keys_drawn_anywhere_in_a_look():
    """Where in the 33 ms between two looks a key falls is luck: over 100 seeds |L - 85| after 40 jumps is within 5 ms on
    83, p90 5.8, 9.3 at most; the lag is never over 8 ms off."""
    off = []
    for seed in range(1, 11):
        p = Play(seed=seed).run(40)
        off.append(abs(p.late.L - 0.085))
        assert abs(p.reg["us.takeoff_lag_s"] - HOST) <= 0.010, (seed, p.reg["us.takeoff_lag_s"])
        assert max(map(abs, p.steps)) <= 0.001 + 1e-12
    assert statistics.median(off) <= 0.005 and max(off) <= 0.010, off


def test_the_error_is_in_L_or_in_the_lag_never_in_both():
    """L + the measured lag = what the picture shows (the true L + the host's lag), also while L is on its way; with the
    lag's cases left where they were the sum is too long by what L has moved (this test catches it)."""
    def worst(move):
        p, off = Play(move=move), []
        while len(p.late.values) < 40:
            p.look()
            if p.meas.takeoff.n >= 8:
                off.append(p.late.L + p.reg["us.takeoff_lag_s"] - 0.085 - HOST)
        return max(off)
    assert worst(True) <= 0.010 < worst(False), (worst(True), worst(False))


def test_an_L_already_right_stays_and_an_L_too_long_comes_down():
    p = Play(true=0.065).run(40)
    assert abs(p.late.L - 0.065) <= 0.005
    p = Play(true=0.050, L0=0.105).run(40)                       # (the take-off is seen before the key is handed out)
    assert abs(p.late.L - 0.050) <= 0.006, p.late.line()


# ============================================================================== what is no case
def test_a_mobs_hit_is_no_case():
    def hp(p, a):                                                 # the 2nd jump: hit 0.2 s after its key, in the air
        k = p.jump_at[1] if len(p.jump_at) > 1 else 1e9
        return 500 if a < k + 0.3 else 470
    p = Play(hp=hp).run(4)
    assert p.late.left["a mob's hit"] == 1 and [("v" in j) for j in p.late.jumps][:4] == [True, False, True, True]


def test_a_key_with_no_take_off_while_our_hp_fell_is_a_mobs_hit_and_counts_for_no_stop():
    def hp(p, a):
        return 500 - 10 * sum(1 for k in p.jump_at if k + 0.35 <= a)      # every jump key: a hit 0.35 s after it
    p = Play(hp=hp, deaf={1, 2, 3}, check=MotorCheck())
    for _ in range(150):
        p.look()
    assert p.why is None and p.late.left["a mob's hit"] >= 3 and not p.late.values


def test_a_swing_running_a_key_up_held_an_unseen_look_and_a_knock_back_are_no_cases():
    def one(before=(), unseen=False, drop=60.0):
        late = LATE.Lateness(MotorCheck(), 0.065, "space")
        ev = sorted([*before, {"t": 2.0, "key": "space", "down": True}, {"t": 2.08, "key": "space", "down": False}],
                    key=lambda k: k["t"])
        for i in range(120):
            a = 0.5 + i * P
            keys = [ev.pop(0) for _ in list(ev) if ev and ev[0]["t"] <= a - 0.065]
            air = 2.1 <= a < 2.66
            seen = not (unseen and 2.05 <= a < 2.09)
            late.look(a, keys, seen, "air" if air else "stand", 1000.0 - (drop if air else 0.0), 500)
        return ["v" if "v" in j else j["why"] for j in late.jumps]
    D = lambda t, k, down=True: {"t": t, "key": k, "down": down}          # noqa: E731
    assert one() == ["v"]
    assert one([D(1.4, "q"), D(1.5, "q", False)]) == ["a swing running"]
    assert one([D(1.1, "q"), D(1.2, "q", False)]) == ["v"]                 # that swing is over
    assert one([D(0.6, "q"), D(1.5, "q", False)]) == ["a swing running"]   # held: it cast again at 1.35
    assert one([D(1.9, "up"), D(2.3, "up", False)]) == ["up / down held"]
    assert one(unseen=True) == ["us not seen"]
    assert one(drop=19.0) == ["no jump's height"]


def thrown_at_a_buff(taps, air=(1.00, 1.32), jumps=(1.80, 2.54), attacks=((1.86, 2.02),), buffs=("2",)):
    """The Swamp in the simulator, seed 451 at 799 s: a mob threw us into the air as a buff's taps began; the last one, on the ground, was taken and held us 0.6 s, a throw after it began when it
    ended. Two jump keys fell inside the two and did nothing. `air`: when the picture shows us in it. -> (what the judge says of each jump key, the stop)."""
    late, why = LATE.Lateness(MotorCheck(), 0.065, "space", lambda: 0.6, buffs), None
    D = lambda t, k, down=True: {"t": t, "key": k, "down": down}          # noqa: E731
    ev = sorted([D(t, "2") for t in taps] + [D(t + 0.05, "2", False) for t in taps] + [D(t, "space") for t in jumps] + [D(t + 0.08, "space", False) for t in jumps]
                + [e for a, z in attacks for e in (D(a, "q"), D(z, "q", False))], key=lambda k: k["t"])
    for i in range(130):
        a = 0.1 + i * P
        keys = [ev.pop(0) for _ in list(ev) if ev and ev[0]["t"] <= a - 0.065]
        why = why or late.look(a, keys, True, "air" if air[0] <= a < air[1] else "stand", 1000.0, 500)
    return [j["why"] if "why" in j else "v" for j in late.jumps], why


def test_a_buffs_tap_in_the_air_is_not_the_start_of_its_action():
    said, why = thrown_at_a_buff((1.07, 1.24, 1.40))                    # the third is taken, at 1.40: until 2.00
    assert said == ["a swing running", "no take-off"] and why is None
    said, why = thrown_at_a_buff((1.07, 1.24, 1.40), buffs=())          # (as it was: the first tap counted, and hid the third)
    assert said == ["no take-off", "no take-off"] and "stop rule 4" in why


def test_a_tap_on_the_ground_or_about_a_landing_and_a_throw_in_the_air_are_starts_as_before():
    assert thrown_at_a_buff((1.40,), jumps=(1.80,), attacks=())[0] == ["a swing running"]
    assert thrown_at_a_buff((1.24,), jumps=(1.80,), attacks=(), air=(1.0, 1.29))[0] == ["a swing running"]      # (one of the two pictures about it shows us standing)
    assert thrown_at_a_buff((1.24,), jumps=(1.80,), attacks=(), air=(1.0, 1.45))[0] == ["no take-off"]
    assert thrown_at_a_buff((), jumps=(1.80,), attacks=((1.24, 1.30),), air=(1.0, 1.45))[0] == ["a swing running"]


def test_two_jump_keys_that_do_nothing_with_no_swing_still_end_the_hunt():
    said, why = thrown_at_a_buff((1.07, 1.24, 1.40), jumps=(2.10, 2.80), attacks=())
    assert said == ["no take-off", "no take-off"] and "two jump keys in a row" in why


def test_controls_turn_drops_the_keys_not_judged_yet():
    p = Play()
    while not p.jump_at or p.n * P < p.jump_at[0] + 0.12:
        p.look()
    assert p.late.keys and not p.late.jumps
    p.late.clear()
    p.next = 1e9
    for _ in range(60):
        p.look()
    assert not p.late.jumps and not p.late.values


# ============================================================================== the two stops
def test_twelve_jumps_outside_the_band_end_the_hunt():
    p = Play(true=0.150).run(40)
    assert "stop rule 4" in p.why and "12 jumps in play" in p.why and len(p.late.values) == 12
    assert p.late.L <= MotorCheck().late_band_s[1]
    assert Play(true=0.100).run(14).why is None


def test_two_jump_keys_in_a_row_with_no_take_off_end_the_hunt_one_does_not():
    p = Play(deaf={2, 4}).run(3)
    assert p.why is None and p.late.left["no take-off"] == 2
    p = Play(deaf={2, 3}).run(40)
    assert "two jump keys in a row" in p.why and len(p.late.jumps) == 3


# ============================================================================== the last hunt's value
def test_the_last_value_is_written_read_and_missing(tmp_path):
    c, f = MotorCheck(), tmp_path / "runs" / "card_lateness.json"
    L, whence = LATE.start(c, f)
    assert L == c.late_start_s == 0.065 and "no last hunt's value" in whence
    assert LATE.keep(0.0794, c, 51, "a_hunt", f) and LATE.start(c, f)[0] == 0.0794
    assert "51 jumps" in LATE.start(c, f)[1]
    assert not LATE.keep(0.150, c, path=f) and LATE.start(c, f)[0] == 0.0794      # outside the band: as it was
    for text in ('{"L": 0.2}', "{", '{"x": 1}', '{"L": null}', "[]", '{"L": NaN}'):
        f.write_text(text, encoding="utf-8")
        assert LATE.start(c, f)[0] == 0.065, text
