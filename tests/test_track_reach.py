"""track/reach.py: a swing by the client files - its stances' boxes against a mob's body, its length at an attack speed (until 2026-12-30 in brain/reach.py, with brain v2)."""
import json

import pytest

from neuro.gamedata import ROOT
from neuro.track.reach import Box, body, boxes_vs, plain_stances, stance_ms, swing_s, weapon_boxes

ATTACKS = json.loads((ROOT / "attacks.json").read_text(encoding="utf-8"))
BUBBLING = 14


def test_spear_and_polearm_reach_vs_bubbling_from_the_client_boxes():
    mob = json.loads((ROOT / "mobs" / str(BUBBLING) / "mob.json").read_text(encoding="utf-8"))
    for w in ("spear", "poleArm"):
        sure, maybe = boxes_vs(weapon_boxes(ATTACKS, w), body(mob))
        assert 20 <= sure.lo <= 32 and 130 <= sure.hi <= 142      # stab/swing boxes overlap 52..111 + body +-26
        assert maybe.lo < 5 and 150 <= maybe.hi <= 165
        assert sure.has(72, 0) and not sure.has(170, 0) and not sure.has(80, -60)   # the user's median kill: 72


def test_a_box_holds_its_edges_and_a_margin_draws_it_in():
    b = Box(0, 100, -40, 10)
    assert b.has(0, -40) and b.has(100, 10) and not b.has(100.1, 0) and not b.has(50, 10.1)
    assert b.has(5, 0, margin=5) and not b.has(4.9, 0, margin=5) and not b.has(95.1, 0, margin=5)


def test_a_wider_mob_is_reached_from_further():
    st = weapon_boxes(ATTACKS, "spear")
    small, _ = boxes_vs(st, (-20, -40, 20, 0))
    wide, _ = boxes_vs(st, (-40, -60, 40, 0))
    assert wide.hi - small.hi == pytest.approx(20) and wide.lo - small.lo == pytest.approx(-20)


def test_body_box_from_mob_frames():
    b = body({"frames": {"stand": [{"lt": [-27, -43], "rb": [24, 0]}], "move": [{"lt": [-29, -41], "rb": [26, 0]}]}})
    assert b == (-28, -42, 25, 0)
    assert body({}) == (-25, -40, 25, 0)                          # (a kind with no body in its file)


def test_a_plain_attack_is_no_finisher_and_not_lying_down():
    names = plain_stances(ATTACKS, "poleArm")
    assert "stabT1" in names and all(not n.endswith("F") and not n.startswith("prone") for n in names)
    assert len(weapon_boxes(ATTACKS, "poleArm")) == len(names)


def test_a_swings_length_is_its_longest_stance_at_the_attack_speed():
    assert swing_s(ATTACKS, "poleArm", 8) == pytest.approx(0.90)  # live 0.89-0.92
    assert swing_s(ATTACKS, "poleArm", 6) == pytest.approx(0.80) and swing_s(ATTACKS, "spear", 6) == pytest.approx(0.80)
    assert 0.60 < swing_s(ATTACKS, "swordOL", 3) < 0.70           # a claw's afterImage: Meba
    with pytest.raises(KeyError):
        swing_s(ATTACKS, "no such weapon", 6)


def test_the_rule_per_frame_frame_exact_and_rounded_up_to_30_ms():
    """Each frame trunc(delay x (10 + tier) / 16) (MW "confirmed"); shown rounded up to 30 ms (MW's table)."""
    stab, swing = (300, 100, 350), (300, 150, 350)                  # stabT1, swingP1 / swingO1 (the body's delays)
    assert (stance_ms(stab, 8), stance_ms(stab, 8, True)) == (842, 870)          # a polearm's stab
    assert (stance_ms(swing, 8), stance_ms(swing, 8, True)) == (898, 900)        # ... its swing (MW: 900)
    assert (stance_ms(swing, 3), stance_ms(swing, 3, True)) == (648, 660)        # Meba
    assert (stance_ms(swing, 1), stance_ms(swing, 1, True)) == (549, 570)        # Meba + Claw Booster
    assert stance_ms(swing, 4, True) == 720 and stance_ms(stab, 4, True) == 660  # MW: 720; a spear's stab 660
    assert stance_ms(swing, -3) == stance_ms(swing, 0) and stance_ms(swing, 12) == stance_ms(swing, 10)
