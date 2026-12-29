"""Dark Sight in the Rest goal (PLAN-utility B10, step 5): the skill of use `hide` in the profile and the facts, its icon's reader on the user's own pictures
(tests/fixtures/hide_icon.npz, tools/brain/rest_icon.py), one press - its MP step and its icon awaited - and the icon watched. Off unless `--dark-sight`."""
from pathlib import Path

import numpy as np
import pytest

from neuro import profile
from neuro.brain.utility.tiers import Go, Tap
from neuro.config import Config
from neuro.motor import gestures as G
from neuro.perception import icons
from neuro.track import facts as F
from test_utility_rest import FLOORS, ROPES, SPAWNS, Rig

COST = 43


# ---- the profile, the facts --------------------------------------------------------------------------------------------------------
def test_the_profile_has_it_on_key_4_and_the_motor_a_role_of_its_own():
    p = profile.load("Beeperz")
    s = p.skill("Dark Sight")
    assert (s.key, s.level, s.use) == ("4", 8, "hide")
    roles = G.roles_of(p)
    assert roles["hide"] == "4" and roles["attack"] == "space" and G.family("hide") == "buff"


def test_while_it_runs_the_facts_take_its_speed_and_give_it_back():
    f = F.base(Config())
    p = profile.load("Beeperz")
    F.add_profile(f, p)
    b = F.Buffs(f, p)
    speed, walk = f["us.speed"], f["us.walk_speed"]
    assert f["skill.Dark Sight.mp"] == COST and f["skill.Dark Sight.time_s"] is None
    b.hidden(True, 1.0)
    assert f["us.speed"] == speed - 13 and f["us.walk_speed"] < walk and f["us.buffs"] == () and b.active == ("Dark Sight",)
    b.on_cast(2.0, "Haste")
    assert f["us.speed"] > speed - 13 and "Haste" in f["us.buffs"]
    b.hidden(True, 3.0)
    b.hidden(False, 4.0)
    assert b.active == ("Haste",) and f["us.speed"] > speed


def test_the_icon_is_read_on_the_users_pictures_and_nowhere_else():
    z = np.load(Path(__file__).resolve().parent / "fixtures" / "hide_icon.npz")
    assert len(z["shown"]) >= 20 and 8 <= z["shown"].sum() <= 14
    for corner, shown, at in zip(z["corners"], z["shown"], z["at"]):
        s = icons.score(corner)
        assert icons.hidden(corner) == bool(shown) and (s > 0.95 if shown else s < 0.6), at
        host = np.clip((corner.astype(float) - 16) * 255 / 219, 0, 255).astype(np.uint8)
        assert icons.hidden(host) == bool(shown), at
    bgr = np.zeros((768, 1366, 3), np.uint8)
    y0, y1, x0, x1 = icons.CORNER
    bgr[y0:y1, x0:x1] = z["corners"][np.flatnonzero(z["shown"])[0]][..., None]
    assert icons.hidden(icons.corner_of(bgr)) and icons.hidden(icons.corner_of(bgr, card=True))


def test_the_dashboard_names_the_press():
    from neuro.dash.view import act_text
    assert act_text(Tap("hide", goal="rest").as_dict()) == "hide" and act_text(Tap("hp", goal="potion.hp").as_dict()) == "potion hp"


# ---- the goal: a map with flying mobs has no safe place ----------------------------------------------------------------------------------
class Dark(Rig):
    """Beeperz on a map whose mobs fly; the icon as the test says it."""

    def __init__(self, who="Beeperz", dark_sight=True, **kw):
        super().__init__(who=who, dark_sight=dark_sight, facts={"fly": True, "walks": False}, **kw)
        self.mp = 400

    def look(self, icon=False, **kw):
        self.r.icon = icon
        return self.on(mp=[self.mp, 414], **kw)

    def presses(self):
        return [t for t, a in self.keys if isinstance(a, Tap) and a.role == "hide"]


def on_the_rope():
    r = Dark().owe()
    r.go(x=700.0)
    r.asked[-1].status, r.y = "done", r.asked[-1].pos
    return r


def cast(r, key_after=1, step=5, icon=12, holds=True):
    """The press answered as on the recordings: the key a look later, the MP step 0.25 s after it, the icon 0.6 s after it."""
    n = len(r.presses())
    for _ in range(40):
        r.look()
        if len(r.presses()) > n:
            break
    assert len(r.presses()) == n + 1
    r.look(keys=["4"], n=key_after)
    r.look(n=step)
    r.mp -= COST if step else 0
    r.look(n=icon - step)
    r.look(icon=True, n=1)
    r.look(icon=holds, n=14 if holds else 3)                            # (a cast that did not hold: the next press comes 0.3-0.9 s later)


def test_with_no_safe_place_it_rests_hidden_on_the_nearest_rope_after_one_press():
    r = on_the_rope()
    assert [p.kind for p in r.r.places] == ["dark"] * 3 and r.r.at == 0 and not r.presses()
    r.r.bank.length = 20.0
    r.look()
    assert r.r.state == "hide" and r.r.wants_icon
    cast(r)
    assert r.r.state == "still" and len(r.presses()) == 1 and r.r.wants_icon
    r.look(icon=True, mobs=[(1, 1, 810)], n=200)
    assert r.r.state == "still" and len(r.presses()) == 1 and r.fg == "rest"
    r.look(icon=True, n=260)
    assert r.fg != "rest" and r.r.done[-1][4] == "its length"


def test_its_height_is_the_users_own_on_the_rope():
    r = Dark().owe().go(x=700.0)
    p = r.r.places[0]
    assert p.lo >= p.top + 20 and p.hi <= 560 and p.lo < r.asked[-1].pos < p.hi


def test_a_cast_that_took_no_mp_or_showed_no_icon_is_tried_once_more_and_then_given_up():
    for step, icon in ((0, True), (5, False)):
        r = on_the_rope()
        r.look()
        for k in (1, 2):
            n = len(r.presses())
            for _ in range(60):
                r.look()
                if len(r.presses()) > n:
                    break
            assert len(r.presses()) == k
            r.look(keys=["4"])
            r.look(n=5)
            r.mp -= COST if step else 0
            r.look(icon=icon, n=30)
            if k == 1:
                assert r.r.state == "hide", (step, icon)
        r.look(n=40)
        assert r.r.state == "idle" and len(r.presses()) == 2 and any("given up" in x for x in r.log), (step, icon)


def test_an_icon_that_shows_and_goes_at_once_did_not_hold():
    r = on_the_rope()
    r.look()
    cast(r, holds=False)
    assert r.r.state == "hide" and not r.r.done
    cast(r)
    assert r.r.state == "still" and len(r.presses()) == 2


def test_the_icon_gone_ends_the_rest_but_not_one_look_without_it():
    r = on_the_rope()
    r.look()
    cast(r)
    r.look(icon=True, n=20)
    r.look(icon=False)
    r.look(icon=True, n=5)
    assert r.r.state == "still"
    r.look(icon=False, n=8)
    assert r.r.state == "idle" and "Dark Sight" in r.r.done[-1][4] and not r.r.barred


def test_hidden_already_it_does_not_press_again():
    """The same key would end it."""
    r = on_the_rope()
    r.look(icon=True, n=20)
    assert r.r.state == "still" and not r.presses()


def test_an_icon_that_stays_with_no_mp_step_is_not_pressed_away_and_the_rest_is_given_up():
    """The same key would end it, and without its MP step it does not count."""
    r = on_the_rope()
    for _ in range(30):
        r.look()
        if r.presses():
            break
    r.look(keys=["4"], n=8)
    r.look(icon=True, n=80)
    assert len(r.presses()) == 1 and r.r.state == "idle" and not r.r.done and any("given up" in x for x in r.log)


def test_with_too_little_mp_it_is_not_pressed():
    r = on_the_rope()
    r.mp = COST - 1
    r.look(n=40)
    assert not r.presses() and r.r.state == "idle"


@pytest.mark.parametrize("kw", [{"dark_sight": False}, {"who": "Neuralz"}])
def test_switched_off_or_without_the_skill_such_a_map_has_no_rests(kw):
    r = Dark(**kw).owe()
    r.tick(n=100)
    assert r.r.places == [] and r.fg != "rest" and any("no safe place" in x for x in r.log)


def test_where_there_is_a_safe_place_only_the_last_rest_uses_it():
    r = Rig(who="Beeperz", dark_sight=True, floors=FLOORS, ropes=ROPES, spawns=SPAWNS)
    assert {p.kind for p in r.r.places} == {"safe", "dark"}
    for x in (700.0, 1300.0, 200.0):
        q = Rig(who="Beeperz", dark_sight=True).owe().go(x=x, until={"Haste": 1e3, "Claw Booster": 1e3})
        assert q.r.places[q.r.at].kind == "safe"
    last = Rig(who="Beeperz", dark_sight=True, limit_way_s=0.1)         # no safe place that near
    last.r.limit_at(0.0)
    last.go(x=700.0, until={"Haste": 1e3, "Claw Booster": 1e3})
    assert last.r.places[last.r.at].kind == "dark"


def test_the_limit_coming_while_it_is_cast_makes_this_rest_the_last_one():
    r = on_the_rope()
    r.look()
    r.r.limit_at(r.t)
    cast(r)
    assert r.r.last and r.r.state == "still" and r.r.length <= 30.0 and len(r.asked) == 1


@pytest.mark.parametrize("mp", [400, COST - 1])                          # (no MP step and no icon ever; too little MP for a press)
@pytest.mark.parametrize("ropes", [ROPES, ROPES[:1]])
def test_a_cast_that_never_takes_leaves_the_last_rest_another_place_and_then_the_hunt_is_over(ropes, mp):
    """Given up like any rest it was asked for again on the same rope every 80 s: past its limit the hunt never ended."""
    r = Dark(ropes=ropes)
    r.mp = mp
    r.r.limit_at(0.0)
    for _ in range(int(120 / 0.05)):
        if r.b.planned is not None:
            break
        if not r.r.active:
            r.tick(x=700.0, mp=[r.mp, 414])
            continue
        r.asked[-1].status, r.y, at = "done", r.asked[-1].pos, r.r.places[r.r.at].node
        r.look()
        if not r.r.active and r.b.planned is None:                      # it hangs there still: Combat takes us off the rope
            r.tick(rope=at, y=round(r.y), mp=[r.mp, 414])
            assert r.fg == "combat" and any(isinstance(a, Go) for a in r.acts)
    assert r.b.planned is not None and len(r.asked) == min(len(ropes), r.cfg.utility.rest_places), r.log
    assert len({a.i for a in r.asked}) == len(r.asked) and not any("asked again" in x for x in r.log)


def test_its_mp_step_is_no_cast_of_combats():
    r = on_the_rope()
    r.look()
    cast(r)
    assert r.c.bad_cost == 0 and not any("profile:" in x for x in r.log)
