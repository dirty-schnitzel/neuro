"""tools/brain/replay_combat.py: the fit's search (PLAN-damage D2) and the check of the hop onto a surviving mob. Made-up
choices: no corpus, no replay."""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools" / "brain"))
import replay_combat as rc  # noqa: E402


def choices(tau, price, kappa, n=6000, seed=1):
    """`n` choices among 5 shots, drawn by the choice rule itself with these numbers (what `arrays` gives)."""
    rng = np.random.default_rng(seed)
    v, t, h = rng.normal(0, 3, (n, 5)), rng.integers(0, 3, (n, 5)).astype(float), rng.normal(0, 1, (n, 5))
    u = v / tau - price * t + kappa * h
    e = np.exp(u - u.max(axis=1, keepdims=True))
    k = (rng.random((n, 1)) > np.cumsum(e / e.sum(axis=1, keepdims=True), axis=1)).sum(axis=1)
    return v, t, h, np.minimum(k, 4)


def test_the_fit_finds_the_numbers_the_choices_were_made_with():
    ll, tau, kappa, price = rc.search(choices(4.0, 1.2, 1.0))
    assert tau == pytest.approx(4.0, rel=0.15) and price == pytest.approx(1.2, abs=0.1) and kappa == pytest.approx(1.0, abs=0.1)
    assert ll <= 0


@pytest.mark.parametrize("tau, price, kappa, name", [(4.0, 0.0, 1.0, "price"), (4.0, 9.0, 1.0, "price"), (400.0, 1.0, 1.0, "tau_s")])
def test_a_best_point_on_the_grids_edge_is_refused_by_name(tau, price, kappa, name):
    """`touch_s` doubled at each refit (0.64, 1.28, 2.56): the farthest its two refinements could go (PLAN-damage 3)."""
    with pytest.raises(rc.OnTheEdge, match=name):
        rc.search(choices(tau, price, kappa))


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


def test_the_fit_counts_the_touches_with_the_casts_a_kill_it_has_fitted(monkeypatch):
    """Which mob survives a cast is its kind's casts a kill: the fit replayed with none (every mob 2 casts), and its
    price came out at 0.35 for 1.2 (PLAN-damage, step D-1)."""
    def cast(tid, kind, need):
        return {"ok": True, "tg": {"kind": kind}, "need": need, "tid": tid}
    casts = {"A": [cast(1, 11, 5), cast(1, 11, 1), cast(2, 11, 3)], "B": [cast(1, 14, 1), {"ok": False}]}
    monkeypatch.setattr(rc, "FIT", ["A", "B"])
    monkeypatch.setattr(rc, "user_casts", casts.get)
    monkeypatch.setattr(rc, "cap_of", lambda n: SimpleNamespace(profile=SimpleNamespace(name={"A": "JenkinsJob2", "B": "Beeperz"}[n])))
    monkeypatch.setattr(rc, "hands_lib", lambda: None)

    class Seen(Exception):
        pass

    def decisions(spec, style, hands):
        raise Seen(style.casts_a_kill("JenkinsJob2", 11), style.casts_a_kill("Beeperz", 14))
    monkeypatch.setattr(rc, "decisions", decisions)
    with pytest.raises(Seen) as e:
        rc.fit(SimpleNamespace(style="user", dry=True, decide=None, why=""))
    assert e.value.args == (4.0, 1.0)                                   # a target's first cast counts, the median
