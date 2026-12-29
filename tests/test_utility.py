"""The utility brain's skeleton and its Potion goal (neuro/brain/utility/; PLAN-utility.md step 1): tier 1's
commitment, the background goal, tier 2's choice rule, the potion lines and the critical line, the HUD-step wait,
the decision log's schema, rho, the style file, and the Situation of two characters. No game, no GPU, no thread."""
import json
import math
import re
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from neuro import profile
from neuro.brain.utility import Utility, style as style_mod, value
from neuro.brain.utility.potion import Potion
from neuro.brain.utility.situation import Look, Situation
from neuro.brain.utility.tiers import Goal, Option, Tap, Tiers, choose, utilities
from neuro.config import Config
from neuro.humanize import Humanizer
from neuro.track import facts as F

ROOT = Path(__file__).resolve().parents[1]
HP_SHARES = [0.30, 0.34, 0.38, 0.42, 0.46, 0.50, 0.54, 0.58]          # a style's HP shares at the presses (median 0.44)
MP_SHARES = [0.02, 0.06, 0.10, 0.14, 0.18, 0.22, 0.26, 0.30, 0.34]     # ... its MP shares (median 0.18)


def a_style(**over):
    d = {"v": 1, "name": "test", "likeness": 1.0, "tier1": {"margin_s": [0.3, 0.3], "stay_s": [0.5, 0.5]},
         "choice": {}, "rho": [{"character": "JenkinsJob2", "map": 10004040, "exp_s": 2.0}],
         "potion": {"urge_s": 2.0, "hold_s": [0.06, 0.10], "again_s": [0.2, 0.2],
                    "hp": {"shares": HP_SHARES}, "mp": {"shares": MP_SHARES, "keys": [0.8, 0.2]}}}
    d.update(over)
    return style_mod.parse(d)


def off():
    return Humanizer(jitter=0.0, seed=1)


def on(seed=1):
    return Humanizer(jitter=0.25, seed=seed)


def sit(t=0.0, **kw):
    kw.setdefault("rho", 10.0)
    kw.setdefault("price", kw["rho"])
    return Situation(t=t, **kw)


class G(Goal):
    """A goal for the tiers' tests: one option worth `V` EXP (None: no option), an urge, a yield flag."""

    def __init__(self, name, V=0.0, urge=0.0, urgent=False, yields=True, background=False, opts=None):
        self.name, self.V, self.u, self.urgent, self.y, self.background = name, V, urge, urgent, yields, background
        self.opts, self.taken, self.stopped = opts, [], 0

    def options(self, s):
        if self.opts is not None:
            return [Option(n, gain=g, habit=h) for n, g, h in self.opts]
        return [] if self.V is None else [Option("go", gain=self.V)]

    def urge(self, s):
        return self.u, self.urgent

    def at_yield(self, s):
        return self.y

    def take(self, s, option, acts):
        self.taken.append((s.t, option.name))

    def stop(self, s, acts):
        self.stopped += 1


def tiers(*goals, hz=None, **kw):
    return Tiers(list(goals), a_style(), hz or off(), **kw)


# ---- tier 1: the foreground goal's commitment -------------------------------------------------------------------
def test_a_goal_changes_only_past_the_margin():
    a, b = G("a", 10.0), G("b", None)
    tr = tiers(a, b)
    tr.step(sit(0.0))
    assert tr.active == "a"
    b.V = 12.9                                   # leads by 2.9 EXP: the margin is 0.3 s x rho 10 = 3 EXP
    tr.step(sit(1.0))
    assert tr.active == "a"
    b.V = 13.1
    tr.step(sit(1.1))
    assert tr.active == "b" and a.stopped == 1


def test_a_goal_changes_only_after_its_stay():
    a, b = G("a", 10.0), G("b", None)
    tr = tiers(a, b)
    tr.step(sit(0.0))
    b.V = 20.0
    tr.step(sit(0.4))                            # the stay is 0.5 s
    assert tr.active == "a"
    tr.step(sit(0.5))
    assert tr.active == "b"


def test_a_goal_changes_only_at_a_yield_point():
    a, b = G("a", 10.0, yields=False), G("b", None)
    tr = tiers(a, b)
    tr.step(sit(0.0))
    b.V = 20.0
    for t in (1.0, 2.0, 3.0):                    # in the air, in a swing: not left
        tr.step(sit(t))
        assert tr.active == "a"
    a.y = True
    tr.step(sit(3.1))
    assert tr.active == "b"


def test_an_urgent_urge_skips_the_margin_and_the_stay_but_not_the_yield():
    a, b = G("a", 10.0), G("b", None)
    tr = tiers(a, b)
    tr.step(sit(0.0))
    b.V, b.u, b.urgent = 9.0, 2.0, True          # G 11 against 10: under the margin, and 0.1 s into the stay
    a.y = False
    tr.step(sit(0.1))
    assert tr.active == "a"
    a.y = True
    tr.step(sit(0.2))
    assert tr.active == "b"
    b.urgent, a.V = False, 11.5                  # the same lead with no urgency does not change the goal back
    tr.step(sit(5.0))
    assert tr.active == "b"


def test_the_margin_and_the_stay_are_drawn_per_change_from_the_style():
    st = a_style(tier1={"margin_s": [0.2, 0.5], "stay_s": [0.4, 1.0]})
    seen = set()
    for seed in range(30):
        tr = Tiers([G("a", 1.0)], st, on(seed))
        tr.step(sit(0.0))
        assert 0.2 <= tr.margin_s <= 0.5 and 0.4 <= tr.stay_s <= 1.0
        seen.add((round(tr.margin_s, 3), round(tr.stay_s, 3)))
    assert len(seen) > 20


def test_a_goal_with_no_option_is_left_at_its_yield_point_and_nothing_is_active_with_none():
    a, b = G("a", 5.0), G("b", 1.0)
    tr = tiers(a, b)
    tr.step(sit(0.0))
    assert tr.active == "a"
    a.V = None                                   # nothing left to do there: no margin, no stay
    tr.step(sit(0.1))
    assert tr.active == "b"
    b.V = None
    tr.step(sit(0.2))
    assert tr.active is None and tr.log["fg"] is None


def test_tier_2_decides_only_at_a_decision_point_of_the_active_goal():
    a = G("a", 5.0)
    due = {"v": True}
    a.decision_due = lambda s: due["v"]
    tr = tiers(a)
    tr.step(sit(0.0))
    due["v"] = False
    tr.step(sit(0.1))
    tr.step(sit(0.2))
    due["v"] = True
    tr.step(sit(0.3))
    assert [t for t, _ in a.taken] == [0.0, 0.3]


# ---- the background goal -----------------------------------------------------------------------------------------
def test_a_background_goal_fires_beside_the_foreground_one():
    a, p = G("a", 10.0), G("p", 0.0, urge=0.0, background=True)
    tr = tiers(a, p)
    tr.step(sit(0.0))
    assert tr.active == "a" and not p.taken      # G(p) = 0: not over 0
    p.u = 0.5
    tr.step(sit(0.1))
    assert tr.active == "a" and p.taken == [(0.1, "go")] and a.taken[-1][0] == 0.1 and a.stopped == 0
    assert tr.log["fired"] == ["p"]
    p.V = None                                   # an urge with nothing to do it with fires nothing
    tr.step(sit(0.2))
    assert len(p.taken) == 1


def test_a_background_goal_fires_with_no_foreground_goal_at_all():
    p = G("p", 0.0, urge=1.0, background=True)
    tr = tiers(p)
    tr.step(sit(0.0))
    assert tr.active is None and p.taken == [(0.0, "go")]


# ---- tier 2: the choice rule -------------------------------------------------------------------------------------
def test_the_choice_is_the_highest_with_humanizing_off():
    opts = [Option("x", gain=3.0, habit=0.2), Option("y", gain=3.5, habit=0.1), Option("z", gain=1.0, habit=0.7)]
    for o in opts:
        o.V = o.gain
    u = utilities(opts, tau=1.0, kappa=1.0, L=1.0)
    assert u == pytest.approx([3.0 + math.log(0.2), 3.5 + math.log(0.1), 1.0 + math.log(0.7)])
    assert choose(opts, 1.0, 1.0, 1.0, off()).name == "x"
    assert choose(opts, 1.0, 1.0, 0.0, off()).name == "y"            # the dial at 0: the value alone


def test_the_choice_follows_exp_u_over_10000_draws_with_humanizing_on():
    opts = [Option("x", gain=3.0, habit=0.2), Option("y", gain=3.5, habit=0.1), Option("z", gain=1.0, habit=0.7)]
    for o in opts:
        o.V = o.gain
    hz = on(7)
    n = Counter(choose(opts, 2.0, 1.0, 1.0, hz).name for _ in range(10000))
    u = np.array([3.0 / 2 + math.log(0.2), 3.5 / 2 + math.log(0.1), 1.0 / 2 + math.log(0.7)])
    p = np.exp(u) / np.exp(u).sum()
    for name, want in zip("xyz", p):
        assert abs(n[name] / 10000 - want) < 0.015, (name, n[name], want)
    assert [o.p for o in opts] == pytest.approx(list(p))


def test_equal_values_are_chosen_at_the_users_habit_and_evenly_with_the_dial_at_zero():
    opts = [Option("first", habit=0.8), Option("second", habit=0.2)]
    hz = on(3)
    n = Counter(choose(opts, 1.0, 1.0, 1.0, hz).name for _ in range(10000))
    assert abs(n["first"] / 10000 - 0.8) < 0.015
    n = Counter(choose(opts, 1.0, 1.0, 0.0, hz).name for _ in range(10000))
    assert abs(n["first"] / 10000 - 0.5) < 0.015


# ---- the Potion goal ---------------------------------------------------------------------------------------------
ITEMS = {"hp": (("H", 20),), "mp": (("M", 30),)}
CFG = Config().utility


def hp_sit(t, share, hp_max=1000, items=ITEMS, downs=None, **kw):
    f = SimpleNamespace(cast_mp=kw.pop("cast_mp", 16))
    return sit(t, hp=round(share * hp_max), hp_max=hp_max, mp=kw.pop("mp", 500), mp_max=kw.pop("mp_max", 1000),
               items=items, downs=downs or {}, period=1 / 30, f=f, **kw)


def potion(use="hp", hz=None, likeness=1.0, **over):
    return Potion(use, a_style(**over), CFG, hz or off(), likeness)


def fire(p, s):
    """One tick of the tiers with this one goal -> the taps it asked for."""
    acts = Tiers([p], p.style, p.hz, likeness=p.likeness).step(s)
    return [a for a in acts if isinstance(a, Tap)]


def test_the_critical_line_is_028_of_the_hp_whatever_the_hp_max_and_the_dial():
    assert CFG.hp_critical == 0.28
    for hp_max in (510, 1210):                               # a share of the HP the HUD shows, not touches left
        for likeness in (0.0, 1.0):
            p = potion(likeness=likeness)
            assert fire(p, hp_sit(0.0, 0.60, hp_max)) == []
            p = potion(likeness=likeness)
            (tap,) = fire(p, hp_sit(0.0, 0.279, hp_max))
            assert tap == Tap("hp", 0, urgent=True, goal="potion.hp")
    p = potion(likeness=0.0)                                 # the dial at 0: the drawn line IS the critical line
    assert p.line(hp_sit(0.0, 0.5)) == pytest.approx(0.28)
    assert fire(p, hp_sit(0.0, 0.281)) == []


def test_under_the_drawn_line_the_potion_fires_and_its_urge_grows_as_hp_falls():
    p = potion()                                             # humanizing off: the style's median, 0.44
    assert p.line(hp_sit(0.0, 0.9)) == pytest.approx(0.44)
    assert fire(p, hp_sit(0.0, 0.45)) == []
    urges = []
    for share in (0.43, 0.38, 0.30):
        q = potion()
        (tap,) = fire(q, hp_sit(0.0, share))
        assert tap == Tap("hp", 0, urgent=False, goal="potion.hp")
        urges.append(q.urge(hp_sit(0.0, share))[0])
    assert 0 < urges[0] < urges[1] < urges[2]


def test_the_potion_lines_are_drawn_per_episode_from_the_users_shares():
    hz = on(5)
    p = potion(hz=hz)
    lines, t = [], 0.0
    for _ in range(3000):
        line = p.line(hp_sit(t, 0.9))
        lines.append(line)
        (tap,) = fire(p, hp_sit(t, line - 0.01))             # under it: a press
        fire(p, hp_sit(t + 0.02, line - 0.01, downs={"H": t + 0.02}))
        assert fire(p, hp_sit(t + 0.3, 0.95)) == []          # its HUD step: the episode is over, a new line
        t += 5.0
    assert len({round(x, 4) for x in lines}) > 1500           # (3,000 draws over 2,800 steps of 0.0001)
    assert min(lines) >= 0.28 and max(lines) <= max(HP_SHARES)
    got = np.percentile(lines, [10, 50, 90])
    want = np.percentile(HP_SHARES, [10, 50, 90])
    assert np.abs(got - want).max() < 0.02, (got, want)


def test_the_dial_narrows_the_drawn_lines_toward_the_critical_line():
    hz = on(5)
    spread = {}
    for likeness in (1.0, 0.5, 0.0):
        p = potion(hz=hz, likeness=likeness)
        lines = []
        for k in range(400):
            lines.append(p.line(hp_sit(0.0, 0.9)))
            p.new_episode()
        spread[likeness] = (min(lines), max(lines))
    assert spread[0.0] == (pytest.approx(0.28), pytest.approx(0.28))
    assert spread[0.5][1] == pytest.approx(0.28 + 0.5 * (spread[1.0][1] - 0.28), abs=0.01)
    assert spread[1.0][1] > 0.55


def test_the_hud_step_is_awaited_and_one_more_press_follows_when_none_came():
    p = potion()
    (tap,) = fire(p, hp_sit(10.0, 0.40))
    assert fire(p, hp_sit(10.03, 0.40, downs={"H": 10.02})) == []       # our key went down at 10.02
    for t in (10.2, 10.5, 10.62, 10.65):                                # 0.6 s + a frame period after the down
        assert fire(p, hp_sit(t, 0.40)) == [], t
    assert p.state == "wait"
    assert fire(p, hp_sit(10.70, 0.40)) == []                           # no step: the gap before the next press
    assert p.state == "again"
    assert fire(p, hp_sit(10.80, 0.40)) == []                           # ... 0.2 s in this style
    (tap2,) = fire(p, hp_sit(10.87, 0.40))
    assert tap2 == Tap("hp", 0, urgent=False, goal="potion.hp") and p.presses == 2


def test_a_hud_step_in_time_ends_the_episode_with_no_second_press():
    p = potion()
    fire(p, hp_sit(10.0, 0.40))
    fire(p, hp_sit(10.03, 0.40, downs={"H": 10.02}))
    assert fire(p, hp_sit(10.50, 0.56)) == []                           # +160 of 1000: the potion's step
    assert p.state == "ok" and p.steps == 1
    for t in (10.7, 11.0, 12.0):
        assert fire(p, hp_sit(t, 0.56)) == []
    assert p.presses == 1


def test_hp_lost_while_waiting_does_not_hide_the_potions_step():
    p = potion()
    fire(p, hp_sit(10.0, 0.40))
    fire(p, hp_sit(10.03, 0.40, downs={"H": 10.02}))
    fire(p, hp_sit(10.20, 0.30))                                        # a touch while the potion is on its way
    again = fire(p, hp_sit(10.50, 0.38))                                # the step: a rise, though under the press's 0.40
    assert p.steps == 1
    assert [a.role for a in again] == ["hp"] and p.asked == 2           # a new episode, still under its line (0.44)


def test_a_tap_that_never_went_down_is_asked_again():
    p = potion()
    fire(p, hp_sit(10.0, 0.40))
    assert fire(p, hp_sit(10.1, 0.40)) == []                            # refused by the hand, or the focus was lost
    (tap,) = fire(p, hp_sit(10.0 + CFG.potion_down_s + 0.05, 0.40))
    assert tap.role == "hp" and p.presses == 1 and p.asked == 2


def test_mp_is_urgent_under_one_cast_of_the_profile_in_use():
    for cast_mp, mp_max in ((8, 414), (16, 1004)):                      # the cost is a fact, never a number here
        p = potion("mp")
        s = hp_sit(0.0, 0.9, mp=cast_mp - 1, mp_max=mp_max, cast_mp=cast_mp)
        (tap,) = fire(p, s)
        assert tap == Tap("mp", 0, urgent=True, goal="potion.mp")
        p = potion("mp")
        s = hp_sit(0.0, 0.9, mp=cast_mp, mp_max=mp_max, cast_mp=cast_mp)
        (tap,) = fire(p, s)                                             # under the drawn line (0.18), not urgent
        assert tap.urgent is False
        p = potion("mp")
        assert fire(p, hp_sit(0.0, 0.9, mp=round(0.19 * mp_max), mp_max=mp_max, cast_mp=cast_mp)) == []


def test_two_mp_keys_the_first_with_a_count_left_at_the_users_ratio():
    two = {"hp": (("H", 5),), "mp": (("M1", 9), ("M2", 9))}
    hz = on(11)
    n = Counter()
    for k in range(4000):
        p = potion("mp", hz=hz)
        (tap,) = fire(p, hp_sit(0.0, 0.9, mp=10, items=two))
        n[tap.n] += 1
    assert abs(n[0] / 4000 - 0.8) < 0.025                               # the style's 0.8 / 0.2
    p = potion("mp")
    (tap,) = fire(p, hp_sit(0.0, 0.9, mp=10, items=two))
    assert tap.n == 0                                                   # humanizing off: the one used most
    gone = {"hp": (("H", 5),), "mp": (("M1", 0), ("M2", 9))}
    for k in range(50):
        p = potion("mp", hz=hz)
        (tap,) = fire(p, hp_sit(0.0, 0.9, mp=10, items=gone))
        assert tap.n == 1                                               # none left on the first: the second
    unknown = {"hp": (("H", 5),), "mp": (("M1", None),)}
    (tap,) = fire(potion("mp"), hp_sit(0.0, 0.9, mp=10, items=unknown))
    assert tap.n == 0                                                   # a count not read is not "none left"


def test_no_potion_left_offers_nothing_and_says_so():
    none = {"hp": (("H", 0),), "mp": ()}
    p = potion()
    assert fire(p, hp_sit(0.0, 0.10, items=none)) == []
    assert p.gone(hp_sit(0.0, 0.10, items=none)) and not p.gone(hp_sit(0.0, 0.10))
    assert potion("mp").gone(hp_sit(0.0, 0.9, items=none))              # the profile binds no MP item


def test_an_unread_hud_offers_nothing():
    p = potion()
    assert fire(p, sit(0.0, hp=None, hp_max=None, items=ITEMS, f=SimpleNamespace(cast_mp=16))) == []


# ---- rho and the values ------------------------------------------------------------------------------------------
def test_rho_starts_from_its_start_value_and_becomes_the_last_120_s_of_exp_steps():
    r = value.Rho(2.0, window_s=120.0)
    assert r.update(0.0, 1000) == pytest.approx(2.0)
    assert r.update(60.0, 1240) == pytest.approx(3.0)                   # + 240 EXP: (240 + 2 x 60) / 120
    assert r.update(120.0, 1240) == pytest.approx(2.0)
    assert r.update(179.0, 1270) == pytest.approx(2.25)
    assert r.update(181.0, 1270) == pytest.approx(0.25)                 # the first step is over 120 s old
    assert r.price() == pytest.approx(2.0)                              # an urge's price: never under the start value
    assert value.Rho(0.0).price() > 0


def test_a_window_with_no_exp_in_it_is_priced_at_the_start_value():
    """PLAN-damage D-2: 120 s with no EXP made rho exactly 0, and the brain then priced neither a touch nor a second
    until the next EXP (6 of JenkinsJob2's 129 graded decisions)."""
    r = value.Rho(2.0, window_s=120.0)
    r.update(0.0, 1000)
    assert r.update(60.0, 1000) == pytest.approx(2.0)                   # no EXP yet: the start value, not half of it
    assert r.update(60.0, 1012) == pytest.approx((12 + 2.0 * 60) / 120)
    assert r.update(179.0, 1012) == pytest.approx(0.1)                  # a window with EXP in it: what it holds
    assert r.update(181.0, 1012) == pytest.approx(2.0)                  # ... with none: the start value again
    assert r.update(900.0, 1012) == pytest.approx(2.0)


def test_rho_takes_a_level_up_and_a_misread_for_what_they_are():
    r = value.Rho(0.0, window_s=100.0)
    r.update(0.0, 5000)
    r.update(100.0, 5200)
    assert r.value == pytest.approx(2.0)
    r.update(101.0, 40)                                                 # a level-up: the points start again
    r.update(102.0, 90)
    assert r.value == pytest.approx(2.5)
    r.update(103.0, 9090)                                               # one misread, taken back on the next frame
    r.update(103.03, 90)
    assert r.value == pytest.approx(2.5)
    r.update(104.0, None)                                               # the HUD not read: nothing changes
    assert r.value == pytest.approx(2.5)


def test_net_value_is_gain_minus_time_at_rho():
    assert value.net(30.0, 0.9, 10.0) == pytest.approx(21.0)


def jj2_registry():
    f = F.base(Config())
    F.add_profile(f, profile.load("JenkinsJob2"))
    return f


def test_the_start_rate_is_the_styles_for_the_character_on_the_map_else_half_the_best_platform():
    st = a_style()
    f = jj2_registry()
    v, why = value.start_rate(st, "JenkinsJob2", 10004040, None, f, 7.1)
    assert v == 2.0 and "style" in why
    g = SimpleNamespace(spawn_kind=np.array([1, 1, 2, 2, 2]), spawn_node=np.array([5, 5, 9, 9, 9]))
    f.put("mob.1.exp", 10, "", "test")
    f.put("mob.2.exp", 4, "", "test")
    v, why = value.start_rate(st, "Somebody", 10004040, g, f, 7.1)
    assert v == pytest.approx(0.5 * 20 / 7.1) and "half" in why         # node 5: 20 EXP a round, node 9: 12


# ---- the style file ----------------------------------------------------------------------------------------------
def test_a_style_reads_and_a_missing_part_is_refused_by_name(tmp_path):
    st = a_style()
    assert st.likeness == 1.0 and st.margin_s == (0.3, 0.3) and st.tau("combat") == 1.0 and st.kappa("x") == 1.0
    assert st.quantile("hp", 0.5) == pytest.approx(0.44) and st.quantile("hp", 0.0) == 0.30
    assert st.rho_for("JenkinsJob2", 10004040) == 2.0 and st.rho_for("JenkinsJob2", 1) is None
    bad = {"v": 1, "name": "x", "likeness": 1.0, "tier1": {"margin_s": [0.3, 0.3], "stay_s": [0.5, 0.5]}}
    with pytest.raises(style_mod.StyleError, match="potion"):
        style_mod.parse(bad)
    p = tmp_path / "me.brain.json"
    p.write_text(json.dumps({**bad, "potion": {"urge_s": 1, "hold_s": [0.05, 0.1], "again_s": [0.2, 0.3],
                                               "hp": {"shares": [0.5, 0.4]}, "mp": {"shares": [0.2]}}}),
                 encoding="utf-8")
    st = style_mod.load(p)
    assert st.potion["hp"]["shares"] == (0.4, 0.5) and st.name == "x"
    with pytest.raises(style_mod.StyleError, match="no style"):
        style_mod.load(tmp_path / "nobody.brain.json")


def test_the_repos_style_file_reads():
    st = style_mod.load("user")
    assert len(st.potion["hp"]["shares"]) >= 10 and min(st.potion["hp"]["shares"]) >= Config().utility.hp_critical
    assert len(st.potion["mp"]["shares"]) >= 50
    assert st.rho_for("JenkinsJob2", 10004040) is not None


# ---- the Situation -----------------------------------------------------------------------------------------------
US = {"x": 1000.0, "y": 300.0, "seen": True, "place": "stand", "node": 7, "from_node": 7, "facing": 1, "act": "stand",
      "hp": [300, 510], "mp": [100, 414], "exp": 1234,
      "slots": {"delete": {"kind": "item", "id": 2000000, "amount": 41}, "end": {"kind": "item", "id": 2000003,
                                                                                  "amount": 17}}}


def a_mob(i, x, y=300.0, state="live", kind=1210100, node=7, hp=None, vx=0.0):
    return SimpleNamespace(id=i, kind=kind, x=x, y=y, node=node, state=state, confirmed=state != "tentative",
                           seen=state in ("live", "hit"), hp=hp, vx=vx)


# The characters as they were recorded, frozen (profiles/recorded/): a test that states a level's number - the reach,
# the swing, a cast's MP - rests on these; the live files change as the characters grow (the user edits them).
JJ2_REF, REF = "recorded/JenkinsJob2-2026-12-10", "recorded/Beeperz-2026-12-10"


def look_for(character, **kw):
    f = F.base(Config())
    prof = profile.load(character)
    F.add_profile(f, prof)
    f.put("mob.1210100.body_box", [-30, -40, 30, 0], "px around the feet", "test")
    return Look(f, prof, **kw), f


def test_every_fact_of_ours_in_the_situation_is_the_registrys():
    look, f = look_for(JJ2_REF)
    s = look.of(1.0, US, [], [], [], 2.0, 2.0)
    assert (s.f.walk_speed, s.f.air_s, s.f.hop_px, s.f.swing_s, s.f.reach, s.f.cast_mp, s.f.punch_px,
            s.f.punch_back_px) == \
        (f["us.walk_speed"], f["us.air_s"], f["us.hop_px"], f["us.swing_s"], f["us.throw_px"],
         f["skill.Lucky Seven.mp"], f["game.punch_px"], f["game.punch_back_px"])
    assert (s.f.reach, s.f.swing_s, s.f.cast_mp) == (300.0, 0.75, 8)
    assert s.f.band == (65.0, 300.0, 28.0, 12.25, 0.25) == tuple(f["us.throw_band"])       # the star's band (2b-0)
    f.put("us.cast_lag_s", 0.2, "s", "measured: test")                  # the run's own lag: read again every tick
    assert look.of(1.1, US, [], [], [], 2.0, 2.0).f.cast_lag_s == 0.2
    assert (s.hp, s.hp_max, s.mp, s.mp_max) == (300, 510, 100, 414) and s.hp_share == pytest.approx(300 / 510)
    assert s.items == {"hp": (("delete", 41),), "mp": (("end", 17),)}
    assert (s.x, s.y, s.place, s.node, s.floor, s.facing) == (1000.0, 300.0, "stand", 7, 7, 1)


def test_jenkinsjob2s_facts_and_beeperzs_give_situations_that_differ_only_by_the_facts():
    mobs = [a_mob(1, 1250.0), a_mob(2, 1385.0), a_mob(3, 640.0), a_mob(4, 1100.0, state="hidden"),
            a_mob(5, 1100.0, y=180.0), a_mob(6, 900.0, state="tentative")]
    keys = [{"t": 0.98, "key": "delete", "down": True}]
    lj, fj = look_for(JJ2_REF)
    lb, fb = look_for(REF)
    sj = lj.of(1.0, US, mobs, keys, [], 2.0, 2.0)
    sb = lb.of(1.0, US, mobs, keys, [], 2.0, 2.0)
    same = ("t", "seen", "x", "y", "place", "node", "floor", "facing", "act", "hp", "hp_max", "mp", "mp_max", "exp",
            "rho", "price", "downs", "area")
    for name in same:
        assert getattr(sj, name) == getattr(sb, name), name
    for name in ("mob_id", "mob_kind", "mob_x", "mob_y", "mob_node", "mob_seen", "mob_live"):
        assert np.array_equal(getattr(sj, name), getattr(sb, name)), name
    assert list(sj.mob_id) == [1, 2, 3, 4, 5]                           # a tentative track is not a mob yet
    # ... and what differs is the facts and what follows from them: the reach's box, the items' keys
    assert sj.f != sb.f and (sj.f.reach, sb.f.reach) == (300.0, 400.0)
    assert (sj.f.swing_s, sb.f.swing_s) == (fj["us.swing_s"], fb["us.swing_s"])
    assert [int(sj.mob_id[i]) for i in sj.box[1]] == [1]                # 250 px in front: inside both
    assert [int(sb.mob_id[i]) for i in sb.box[1]] == [1, 2]             # 385 px: inside 400 (+ half its body) only
    assert [int(sj.mob_id[i]) for i in sj.box[-1]] == []                # 360 px behind: past 300 + half its body
    assert [int(sb.mob_id[i]) for i in sb.box[-1]] == [3]
    assert len(sb.items["mp"]) == 2 and len(sj.items["mp"]) == 1        # Beeperz's two MP items


def test_the_box_holds_seen_live_mobs_only_nearest_first_at_our_feets_height():
    """The mobs' bodies are 60 px wide and 40 px tall (`look_for`). At a body's far edge 130 px in front the band's
    half height is 12.25 + (130 - 65) / 4 = 28.5 px about a line 28 px above our feet: 56.5 px up to 0.5 px down."""
    look, _ = look_for("Beeperz")
    mobs = [a_mob(1, 1300.0), a_mob(2, 1120.0), a_mob(3, 1200.0, state="hit"), a_mob(4, 1150.0, state="hidden"),
            a_mob(5, 1100.0, y=300.0 - 58.0),                           # its feet above the band's top edge
            a_mob(6, 1100.0, y=300.0 + 42.0),                           # its top under the band's bottom edge
            a_mob(7, 1090.0, y=300.0 + 36.0), a_mob(9, 1095.0, y=300.0 - 52.0),     # ... just inside each
            a_mob(8, 1110.0, state="dying")]
    s = look.of(1.0, US, mobs, [], [], 2.0, 2.0)
    assert [int(s.mob_id[i]) for i in s.box[1]] == [7, 9, 2, 3, 1]


def test_the_stars_band_begins_ahead_of_us_and_widens_to_the_reach():
    """PLAN-utility 2b-0, lines 1 and 2 (meowdb's band; our casts: "2b-0, measured"): 65 px in front to the reach, the
    centre line 28 px above our feet, the half height 12.25 px at 65 px + 1 px per 4 px forward - at 65 px 40 px up
    to 16 px up, at 200 px 74 px up to 18 px down, at 300 px 99 px up to 43 px down. A mob is inside when its BODY BOX
    overlaps it: its span sideways, and its top-to-feet span at the farthest x it reaches inside the band."""
    from neuro.brain.utility.situation import band_depth, band_depths
    band = (65.0, 300.0, 28.0, 12.25, 0.25)

    def point(x, v):                    # a body of no size x px in front, v px under our feet (- : above)
        return band_depth(band, x, x, v, v) >= 0

    for x, top, bottom in ((65.0, -40.25, -15.75), (200.0, -74.0, 18.0), (300.0, -99.0, 43.0)):
        assert point(x, top + 0.5) and point(x, bottom - 0.5), x
        assert not point(x, top - 0.5) and not point(x, bottom + 0.5), x
    assert not point(64.0, -28.0) and not point(301.0, -28.0)           # before its start, past the reach
    # a body 60 px wide and 40 px tall on our own floor, its centre 100 px in front: judged at its far edge, 130 px,
    # where the band is 56.5 px up to 0.5 px down: the body's top is 40.5 px over the band's bottom edge (the depth);
    # the same body with its feet 40 px above ours: its feet 16.5 px under the band's top edge
    assert band_depth(band, 70.0, 130.0, -40.0, 0.0) == pytest.approx(40.0 - 28.0 + 28.5)
    assert band_depth(band, 70.0, 130.0, -80.0, -40.0) == pytest.approx(56.5 - 40.0)
    assert band_depth(band, 4.0, 64.0, -40.0, 0.0) < 0 and band_depth(band, 301.0, 361.0, -40.0, 0.0) < 0
    lo, hi = np.array([70.0, 4.0, 270.0]), np.array([130.0, 64.0, 330.0])           # the arrays' rule = the scalar's
    top, feet = np.array([-40.0, -40.0, -140.0]), np.array([0.0, 0.0, -100.0])
    got = band_depths(band, lo, hi, top, feet)
    assert [g >= 0 for g in got] == [band_depth(band, *v) >= 0 for v in zip(lo, hi, top, feet)] == [True, False, False]
    assert got[0] == pytest.approx(band_depth(band, 70.0, 130.0, -40.0, 0.0))
    # ... and in the Situation: both sides, a reach of 300 and of 400
    for who, reach in ((JJ2_REF, 300.0), (REF, 400.0)):
        look, _ = look_for(who)
        for side in (-1, 1):
            def ids(d, y=300.0):
                s = look.of(1.0, dict(US, facing=side), [a_mob(1, 1000.0 + side * d, y=y)], [], [], 2.0, 2.0)
                return [int(s.mob_id[i]) for i in s.box[side]], [int(s.mob_id[i]) for i in s.box[-side]]
            assert ids(34.0) == ([], []) and ids(36.0) == ([1], [])     # its body reaches the band's start, 65 px
            assert ids(reach + 29.0) == ([1], []) and ids(reach + 31.0) == ([], [])     # ... its end, the reach
            assert ids(200.0, 300.0 - 85.0) == ([], []) and ids(200.0, 300.0 - 78.0) == ([1], [])    # 81.5 px up at 230
            assert ids(200.0, 300.0 + 70.0) == ([], []) and ids(200.0, 300.0 + 60.0) == ([1], [])    # 25.5 px down:
                                                                        # its top (40 px up from its feet) inside


# ---- THE LIP (PLAN-damage D-5; the user, 2026-12-20: "build the lip at -3"): the capture's own casts ------------------
# `20261218_001422_1#0` (JenkinsJob2, Keen Eyes 9: a throw reaches 330 px) on Perion Street Corner's ground, our feet
# and every mob where the game took the attack key (`damage\d5\parts\lip.txt`; pen = how deep the line from the hand
# runs under the ground, as measured there). The mobs are Stumps' size: 31 px to each side, 51 px tall.
JJ2_330 = "recorded/JenkinsJob2-2026-12-12"
PERION = 10004040
LIP_KIND = 130100


@pytest.fixture(scope="module")
def perion():
    from neuro.track.graph import Graph
    return Graph.for_map(PERION, ROOT / "assets" / "mcw", edges=False)


def lip_box(perion, us, side, mobs, lip=True):
    """The ids in the box to `side` with us standing at `us` (x, feet y) and `mobs` [(id, x, feet y)] where they stood
    on the capture; lip=False: the band alone (the fact taken away)."""
    look, f = look_for(JJ2_330, graph=perion)
    f.put(f"mob.{LIP_KIND}.body_box", [-31, -51, 31, 0], "px around the feet", "test")
    if not lip:
        f.put("us.throw_lip", None, "px", "test: the band alone")
    x, y = us
    node = int(perion.place(np.array([x]), np.array([y])).node[0])
    ms = [a_mob(i, mx, y=my, kind=LIP_KIND, node=int(perion.place(np.array([mx]), np.array([my])).node[0]))
          for i, mx, my in mobs]
    s = look.of(1.0, dict(US, x=x, y=y, node=node, from_node=node, facing=side), ms, [], [], 2.0, 2.0)
    return [int(s.mob_id[i]) for i in s.box[side]]


def test_the_lip_refuses_the_captures_dry_casts_up_the_slope(perion):
    """The four dry casts the lip explains (pen +2.0 .. +3.6: the line from the hand runs under the slope's edge): the
    band alone holds their mob, the lip does not - also the second live mob in the band of 533.14 and 535.01."""
    cases = (((-580.0, 2061.0), -1, [(119, -915.0, 2025.0)]),                          # 489.80, pen +3.0
             ((-577.0, 2063.0), -1, [(119, -854.0, 2025.0)]),                          # 491.42, pen +3.1
             ((1461.0, 2012.0), 1, [(132, 1748.0, 1940.0), (135, 1777.0, 1921.0)]),    # 533.14, +2.0 / -0.6
             ((1469.0, 2007.0), 1, [(132, 1674.0, 1965.0), (135, 1711.0, 1964.0)]))    # 535.01, +2.0 / +3.6
    for us, side, mobs in cases:
        assert lip_box(perion, us, side, mobs, lip=False) == [m[0] for m in mobs], us
        assert lip_box(perion, us, side, mobs) == [], us


def test_the_lip_keeps_the_users_hits_up_the_slope_but_the_one_the_table_loses(perion):
    """The user's hits up the slope at pen -3.0 .. -4.0 stay in the box; 521.36 (pen -2.4) is the one hit of 117 the
    lip at -3 loses (`lip.txt`)."""
    kept = (((-589.0, 2055.0), -1, (119, -813.0, 2025.0)),                             # 492.49, pen -3.2
            ((-591.0, 2054.0), -1, (119, -806.0, 2025.0)),                             # 493.81, pen -4.0
            ((-591.0, 2054.0), -1, (119, -802.0, 2025.0)),                             # 494.87, pen -4.0
            ((1758.0, 1934.0), 1, (138, 2035.0, 1905.0)))                              # 551.78, pen -3.0
    for us, side, mob in kept:
        assert lip_box(perion, us, side, [mob]) == [mob[0]], us
    us, mob = (589.0, 2054.0), (128, 915.0, 2025.0)                                    # 521.36, pen -2.4
    assert lip_box(perion, us, 1, [mob], lip=False) == [128] and lip_box(perion, us, 1, [mob]) == []


def test_the_lip_never_refuses_a_mob_on_our_own_floors_height_or_lower(perion):
    """A mob on the flat at our height, and one down the slope (492.49 turned round: we stand where its mob stood and
    throw down at the place we threw from) - the lip asks only of a mob whose floor is more than 4 px higher."""
    flat = lip_box(perion, (-813.0, 2025.0), -1, [(1, -1013.0, 2025.0)])                # the level floor at 2025
    assert flat == [1]
    assert lip_box(perion, (-813.0, 2025.0), 1, [(2, -589.0, 2055.0)]) == [2]           # 30 px lower, down the slope


def test_in_the_air_the_floor_is_the_one_we_left_and_an_unseen_us_keeps_no_box():
    look, _ = look_for("JenkinsJob2")
    us = dict(US, place="air", node=12, from_node=7)
    assert look.of(1.0, us, [], [], [], 2.0, 2.0).floor == 7
    us = dict(US, seen=False)
    s = look.of(1.0, us, [a_mob(1, 1100.0)], [], [], 2.0, 2.0)
    assert len(s.box[1]) == 0 and len(s.box[-1]) == 0


def test_the_period_is_measured_from_the_ticks():
    look, _ = look_for("JenkinsJob2")
    for k in range(40):
        s = look.of(k / 30, US, [], [], [], 2.0, 2.0)
    assert s.period == pytest.approx(1 / 30, abs=1e-6)


# ---- the brain wired: the decision log, the stops ---------------------------------------------------------------
def brain(character="JenkinsJob2", hz=None, **kw):
    cfg = Config()
    f = F.base(cfg)
    prof = profile.load(character)
    F.add_profile(f, prof)
    return Utility(cfg, f, prof, a_style(), hz or off(), map_id=10004040, **kw)


def test_the_decision_logs_schema():
    b = brain()
    us = dict(US, hp=[200, 510])                                        # 0.39 of the HP: under the line (0.44)
    acts, stop = b.step(1.0, us, [], [], [])
    assert stop is None and acts == [Tap("hp", 0, urgent=False, goal="potion.hp")]
    log = json.loads(json.dumps(b.log))                                 # JSON as it goes into ticks.jsonl
    assert set(log) == {"t", "fg", "rho", "goals", "choices", "options", "fired", "acts", "ms"}
    assert log["fg"] is None and log["fired"] == ["potion.hp"]
    assert set(log["goals"]) == {"potion.hp", "potion.mp"}
    g = log["goals"]["potion.hp"]
    assert set(g) == {"G", "V", "urge", "urgent", "best", "terms"}
    assert g["G"] > 0 and g["urgent"] is False and g["best"] == "hp 1"
    assert set(g["terms"]) >= {"share", "line", "critical", "state", "left"}
    assert g["terms"]["share"] == pytest.approx(200 / 510, abs=1e-3) and g["terms"]["line"] == pytest.approx(0.44)
    (c,) = log["choices"]
    assert set(c) == {"goal", "context", "options", "chosen", "target"} and c["target"] is None     # a potion: no mob
    assert c["goal"] == "potion.hp" and c["chosen"] == "hp 1"
    (o,) = c["options"]
    assert set(o) == {"name", "gain", "secs", "V", "habit", "u", "p"}
    assert log["acts"] == [{"act": "tap", "role": "hp", "n": 0, "urgent": False, "goal": "potion.hp"}]
    assert log["goals"]["potion.mp"]["G"] is None or log["goals"]["potion.mp"]["G"] <= 0
    assert isinstance(log["ms"], float) and b.mode == "POTION"


def test_the_stops_of_step_1():
    b = brain()
    none_left = dict(US, hp=[100, 510], slots={"delete": {"kind": "empty", "id": None, "amount": None},
                                               "end": {"kind": "item", "id": 2000003, "amount": 17}})
    assert b.step(0.0, none_left, [], [], [])[1] is None                # (one look: it may be misread; config `gone_s`)
    acts, stop = b.step(1.0, none_left, [], [], [])
    assert acts == [] and "no HP potion" in stop
    acts, stop = brain().step(1.0, dict(US, hp=[100, 510]), [], [], [])
    assert stop is None and acts[0].urgent                              # under the critical line with potions: a tap
    acts, stop = brain().step(1.0, dict(US, hp=[0, 510]), [], [], [])
    assert "died" in stop
    no_mp = dict(US, mp=[7, 414], slots={"delete": US["slots"]["delete"],
                                         "end": {"kind": "empty", "id": None, "amount": None}})
    b = brain()
    assert b.step(0.0, no_mp, [], [], [])[1] is None
    acts, stop = b.step(1.0, no_mp, [], [], [])
    assert "MP" in stop                                                 # under one cast (8) and no MP potion
    acts, stop = brain().step(1.0, dict(no_mp, mp=[8, 414]), [], [], [])
    assert stop is None


def test_a_reread_profile_moves_the_potions_to_its_keys():
    b = brain("JenkinsJob2")
    other = profile.load("Beeperz")
    F.add_profile(b.registry, other)
    b.set_profile(other)
    us = dict(US, mp=[5, 1004], slots={})
    acts, stop = b.step(1.0, us, [], [], [])
    assert b.situation.items["mp"] == (("end", None), ("home", None)) and b.situation.f.cast_mp == 16
    assert [a.role for a in acts] == ["mp"]


def test_the_brain_costs_well_under_its_line():
    b = brain(hz=on(1))
    mobs = [a_mob(i, 600.0 + 40 * i) for i in range(20)]
    ms = []
    for k in range(600):
        hp = 510 - (k * 7) % 400
        b.step(k / 30, dict(US, hp=[hp, 510]), mobs, [], [])
        ms.append(b.log["ms"])
    ms.sort()
    assert ms[len(ms) // 2] <= 0.5 and ms[int(0.9 * len(ms))] <= 1.5, (ms[len(ms) // 2], ms[int(0.9 * len(ms))])


# ---- stop rule 10: no number or key of one character in the brain's code ---------------------------------------
def test_the_brains_code_names_no_game_key_and_no_skill_of_a_character():
    words = set()
    for name in ("JenkinsJob2", "Beeperz", "JenkinsJob"):
        p = profile.load(name)
        words |= {s.name for s in p.skills} | {p.name, p.weapon} | set(p.key_map())
    words -= {"1", "2", "q", "w", "e", "c", "z"}                        # one letter: looked for as a quoted key below
    src = ""
    for f in sorted((ROOT / "neuro" / "brain" / "utility").glob("*.py")) + [ROOT / "neuro/runtime/hunt_utility.py"]:
        code = f.read_text(encoding="utf-8")
        code = re.sub(r'"""(?:.|\n)*?"""', "", code)                    # the docstrings may name them
        code = "\n".join(line.split("  # ")[0] for line in code.splitlines())
        src += code
    for w in sorted(words):
        assert not re.search(rf'["\']{re.escape(w)}["\']', src), f"the brain's code names {w!r}"
    for key in ("1", "2", "q", "w", "e", "c", "z"):
        assert f'"{key}"' not in src and f"'{key}'" not in src, f"the brain's code names the key {key!r}"


def test_the_facts_of_ours_are_read_again_the_moment_one_changes_and_not_before():
    """`OurFacts.of` is asked on every look: the same object while the registry stands still, a new one at a changed or a new fact."""
    from neuro.brain.utility.situation import OurFacts
    from neuro.config import Config
    from neuro.track import facts as F
    reg = F.base(Config())
    F.add_profile(reg, profile.load("Neuralz"))
    a = OurFacts.of(reg)
    assert OurFacts.of(reg) is a
    reg.put("us.walk_speed", a.walk_speed, "px/s", "test")                  # the same value: nothing changed
    assert OurFacts.of(reg) is a
    reg.put("us.walk_speed", a.walk_speed + 20.0, "px/s", "a buff")
    b = OurFacts.of(reg)
    assert b is not a and b.walk_speed == a.walk_speed + 20.0
    other = F.base(Config())
    assert OurFacts.of(other) is not b and OurFacts.of(reg) is b


def test_the_brain_loads_nothing_of_the_hands_but_the_names_of_gestures():
    """What a film of the simulator loads by it (tests/test_sim_film.py, which needs assets/look): no Motor, no library, no key path."""
    import subprocess
    import sys
    from pathlib import Path
    code = "import sys, neuro.brain.utility.combat, neuro.brain.utility.mover, neuro.brain.utility.where, neuro.brain.utility; print(*sys.modules)"
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=Path(__file__).resolve().parents[1])
    assert r.returncode == 0, r.stderr
    bad = ("neuro.keyboard", "neuro.leonardo", "neuro.forward", "neuro.motor", "neuro.runtime", "neuro.dash", "serial", "keyboard", "torch")
    assert {x for x in r.stdout.split() if any(x == k or x.startswith(k + ".") for k in bad)} <= {"neuro.motor", "neuro.motor.gestures"}
