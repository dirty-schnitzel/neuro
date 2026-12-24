"""neuro/nav/camera.py: the game's camera as measured (docs/game_rules.md J; tools/nav/camera_rule.py)."""
import pytest

from neuro.nav.camera import CENTRE, PART, TICK_S, Camera

BOUNDS = {"left": -299, "top": -1405, "right": 1469, "bottom": 165}         # Henesys Hunting Ground II


def rest(c, x, y):
    c.run(c.t + 20.0, x, y)
    return x - c.x, y - c.y


def test_our_feet_rest_28_px_off_the_centre_on_the_side_we_came_from():
    """656 / 712 and 491 / 547 on every capture: 684 +- 28 and 519 +- 28."""
    c = Camera(BOUNDS)
    c.run(0.0, 400.0, -565.0)
    assert (400.0 - c.x, -565.0 - c.y) == CENTRE                            # put there at once at first
    assert rest(c, 600.0, -565.0)[0] == pytest.approx(CENTRE[0] + PART, abs=1.0)
    assert rest(c, 500.0, -565.0)[0] == pytest.approx(CENTRE[0] - PART, abs=1.0)
    assert rest(c, 500.0, -325.0)[1] == pytest.approx(CENTRE[1] + PART, abs=1.0)
    assert rest(c, 500.0, -565.0)[1] == pytest.approx(CENTRE[1] - PART, abs=1.0)


def test_it_goes_there_by_a_28th_a_tick_and_never_past_the_maps_bounds():
    c = Camera(BOUNDS)
    c.run(0.0, 400.0, -565.0)
    y = c.y
    c.run(TICK_S, 400.0, -565.0 + 280.0)
    assert c.y - y == 10
    c.run(60.0, -299.0, 160.0)
    assert (c.x, c.y) == (-299.0, 165.0 - 768.0)
    c.run(120.0, 1469.0, -1405.0)
    assert (c.x, c.y) == (1469.0 - 1366.0, -1405.0)


def test_the_same_whatever_the_steps():
    ends = set()
    for h in (0.005, 0.033, 0.4):
        c, t = Camera(BOUNDS), 0.0
        c.run(0.0, 0.0, -300.0)
        while t < 2.0 - 1e-9:
            t += h
            c.run(min(t, 2.0), 300.0, -700.0)
        ends.add((c.x, c.y))
    assert len(ends) == 1
