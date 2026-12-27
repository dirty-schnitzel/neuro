"""tools/brain/replay_combat.py: the fit's search (PLAN-damage D2) and the check of the hop onto a surviving mob. Made-up
choices: no corpus, no replay."""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools" / "brain"))
import replay_combat as rc  # noqa: E402


def test_the_hop_onto_a_surviving_mob_is_counted_and_expected_by_the_choice_rule():
    def shot(name, touch, gain):
        return {"name": name, "do": "shot", "row": rc.ROWS[name], "side": 1, "gain0": gain, "gain": gain, "secs": 0.0, "habit": 1.0, "touch": touch}
    mv, pl = shot("moving jump", 1, 0.0), shot("jump in place", 0, 0.0)
    rows = [{"ok": True, "kind": k, "f": 1, "rho": 1.0, "opts": [mv, pl, {"do": "wait"}]} for k in ("moving jump", "jump in place")]
    rows += [{"ok": True, "kind": "moving jump", "f": 1, "rho": 1.0, "opts": [dict(mv, touch=0), pl]},     # it ends clear
             {"ok": True, "kind": "held", "f": 1, "rho": 1.0, "opts": [mv, pl]},                        # theirs not on offer
             {"ok": False}]
    assert rc.hops_onto(rows, 4.0, 1.0, 0.0) == pytest.approx((2, 1, 1.0, 1.0))     # on offer twice, taken once, 2 x 0.5
    touch_s = 4.0 * float(np.log(3.0))                                  # a price of log 3: a chance of 1 in 4 each
    for r in rows[:2]:
        r["opts"][0] = dict(mv, gain=-touch_s)
    assert rc.hops_onto(rows, 4.0, 1.0, touch_s) == pytest.approx((2, 1, 0.5, 0.5))
    rows[0]["rho"], rows[0]["opts"][0] = 0.0, dict(mv)                  # 120 s with no EXP: rho 0, and the brain's own
    assert rc.hops_onto(rows, 4.0, 1.0, touch_s) == pytest.approx((2, 1, 0.5, 0.75))    # gain holds no price there


def test_the_styles_casts_a_kill_are_the_newest_recordings_that_holds_enough_of_the_kind():
    """Which mob survives a cast is its kind's casts a kill. Another claw, other blows: November's one cast for a mob that takes two today was still in the file, and a
    hunt began with it until the third kill."""
    import shot_habit as sh
    kills = {"M1": {"character": "A", "kinds": {"19": [1] * 100 + [2] * 10, "29": [2] * 40}}, "K4": {"character": "A", "kinds": {"19": [1] * 20 + [2] * 80, "29": [3] * 4}},
             "N5": {"character": "B", "kinds": {"19": [1] * 9}}}
    assert [(r["character"], r["kind"], r["casts"], r["on"]) for r in sh.casts_a_kill(kills)] == [("A", 19, 2.0, "K4"), ("A", 29, 2.0, "M1")]


def test_the_fits_weights_are_the_brains_habit_share_for_share():
    import shot_habit as sh
    hab = object.__new__(sh.F.Habit)
    hab.form, hab.blow, hab.keep, hab.B = "L3", "c", 0.7, np.random.default_rng(3).normal(0, 1, (len(sh.styles.INPUTS), 5))
    d = {**sh.styles.load("user").raw}
    # (the likelihood's own price, 2.0 / 0.25 = 8 s: the touch's price is the user's decision, 4.8 s, and no fit and no grade writes its own over it)
    st = sh.styles.parse(sh.into({**d, "combat": {**d["combat"], "touch_s": 4.8}, "choice": dict(d["choice"])}, hab, (0.25, 2.0, 0.9)))
    assert (st.choice["combat"], st.combat["touch_s"]) == ({"tau_s": 4.0, "kappa": 0.9}, 4.8)
    for ctx in (("g", "m", "f", 0), ("-", "s", "l", 5), ("-", "m", "l", 3)):
        for blows in (1.0, 2.0, 3.0, 5.0):
            o = [dict(c=ctx, b=blows, kmax=blows, row=sh.F.ROWS[k], ri=i) for i, k in enumerate(sh.F.KINDS)]
            assert [sh.Brains(st).kind(x) for x in o] == pytest.approx([hab.kind(x) for x in o], abs=2e-4)


# ---- the approach's pool (2b-2's item `approach`) ------------------------------------------------------------------
def test_the_approach_pool_holds_only_walks_begun_with_the_target_beyond_the_reach():
    """The brain approaches only a mob whose body is beyond the reach (`Combat._beyond`), so its shooting distance is
    drawn from the user's first casts after such walks: the pool of 401 held 142 begun inside the reach (133 of them
    Beeperz's), which drew it to 0.26 R at p10 - the bot walked up to 0.30 R of a far mob (runs\\v2\\damage_d4)."""
    W = [(0.0, 0.5, "right"), (0.7, 1.4, "right"), (1.0, 1.2, "left"), (3.0, 3.2, "right"), (3.8, 5.0, "right")]
    assert rc.walk_began(W, "right", 1.3) == 0.0                         # one walk: presses 0.2 s apart are chained
    assert rc.walk_began(W, "right", 4.5) == 3.8                         # 0.6 s apart: a new walk
    assert rc.walk_began(W, "left", 4.5) is None                         # let go more than 1.5 s before: none
    casts = [{"opening": 0.2, "opening_from": 0.6}, {"opening": 0.8, "opening_from": 1.4},
             {"opening": 0.9, "opening_from": 2.1}, {"opening": 0.4, "opening_from": None}, {"opening": None}]
    assert rc.from_beyond(casts) == [0.8, 0.9]


# ---- the step away's habit (PLAN-damage D4) ------------------------------------------------------------------------
def step_choices(habit, n=5000, seed=2, tau=4.0, kappa=1.0, price=1.2):
    """`n` choices between 3 shots and a step (not on offer at every one), drawn by the choice rule itself."""
    rng, out = np.random.default_rng(seed), []
    for _ in range(n):
        has = rng.random() < 0.7
        v, t = rng.normal(0, 3, 3 + has), rng.integers(0, 2, 3 + has).astype(float)
        h = np.append(np.log([1.0, 0.5, 0.2]), [0.0] * has)
        step = np.array([False] * 3 + [True] * has)
        u = v / tau - price * t + kappa * np.where(step, np.log(habit), h)
        e = np.exp(u - u.max())
        out.append((v, t, h, step, int(min((rng.random() > np.cumsum(e / e.sum())).sum(), 2 + has))))
    return out


def test_the_steps_habit_is_the_one_the_choices_were_made_with():
    recs = step_choices(0.3)
    ll, habit = rc.step_fit(recs, 4.0, 1.0, 1.2)
    assert habit == pytest.approx(0.3, rel=0.15) and ll < 0
    took, expected = rc.steps_expected(recs, 4.0, 1.0, 1.2, habit)
    assert took == sum(bool(r[3][r[4]]) for r in recs) and expected == pytest.approx(took, rel=0.05)
    with pytest.raises(rc.OnTheEdge, match="step_habit"):
        rc.step_fit(step_choices(1e-6), 4.0, 1.0, 1.2)


def test_the_steps_choices_are_the_users_casts_and_their_steps():
    """A cast that ends a step was no choice between the shots and a step; a step at whose moment none was on offer is no
    choice at all, and is counted."""
    def opt(do, side, **kw):
        return {"do": do, "side": side, "gain0": 2.0, "secs": 1.0, "touch": 0, "habit": 0.5, **({"row": rc.ROWS["ground"]} if do == "shot" else {}), **kw}
    cast = lambda t: {"ok": True, "kind": "ground", "f": 1, "t": t, "rho": 2.0, "opts": [opt("shot", 1), opt("step", -1), {"do": "wait"}]}      # noqa: E731
    steps = [{"t": 2.0, "f": 1, "rho": 2.0, "opts": [opt("shot", 1), opt("step", -1)]},
             {"t": 5.0, "f": 1, "rho": 2.0, "opts": [opt("shot", 1), opt("step", 1)]}]
    recs, missed = rc.step_recs([cast(1.0), cast(2.0)], steps, lambda r: [0.0 for o in r["opts"] if o["do"] == "shot"])
    assert [r[3].tolist() for r in recs] == [[False, True], [False], [False, True]] and [r[4] for r in recs] == [0, 0, 1]
    assert missed == 1 and recs[0][0].tolist() == [0.0, 0.0]            # 2 EXP / rho 2 - 1 s
