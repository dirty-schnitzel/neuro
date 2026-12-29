"""THE SAFE END of the utility brain (PLAN-utility step 5b; brain/utility/rest.py `begin`, brain/utility/__init__.py `_safe_end`): the reasons to stop that are not our death take the bot
to a safe place, where it hangs still and waits, no key pressed; on test_utility_rest.py's small map. The loops' side - the siren, the user's keys, the exit: tests/test_card_safe.py,
tests/test_hunt_safe.py."""
import pytest

from neuro.brain.utility.tiers import Tap
from neuro.config import Config
from test_utility import on
from test_utility_rest import Rig, node

CFG = Config().utility
WHY = "a test: the stars are out"


def ended(r, why=WHY, **kw):
    """The reason is there from the next look on (Combat's: it stays)."""
    r.c.stop_reason = why
    return r.tick(**kw)


def hang(r, **kw):
    r.go(**kw)
    r.asked[-1].status, r.y = "done", r.asked[-1].pos
    return r.on(**{k: v for k, v in kw.items() if k in ("hp", "pots")})


def test_a_reason_is_no_stop_it_goes_to_a_safe_place_with_a_mob_in_reach_and_does_not_step_back():
    r = Rig()
    r.tick(mobs=[(1, 1, 700)], n=5)
    ended(r, mobs=[(1, 1, 700)])
    assert r.stop is None and r.b.ending == WHY and r.r.last
    r.go(mobs=[(1, 1, 700)])
    n = len(r.asked)
    r.tick(mobs=[(1, 1, 700)], n=40)
    assert r.fg == "rest" and r.r.state == "way" and len(r.asked) == n and r.b.planned is None
    assert not [a for t, a in r.keys if t > r.t - 1.9 and type(a).__name__ == "Play"]


def test_it_hangs_still_for_two_to_ten_minutes_drawn_and_then_says_that_it_is_over():
    drawn = []
    for seed in range(12):
        r = Rig(hz=on(seed))
        hang(ended(r))
        drawn.append(r.r.length)
        assert CFG.safe_wait_s[0] <= r.r.length <= CFG.safe_wait_s[1] and r.b.hanging == 0.0
    assert len({round(x) for x in drawn}) == 12 and max(drawn) - min(drawn) > 120
    r.on(dt=0.5, n=int((r.r.length - 1.0) / 0.5))
    assert r.b.planned is None and r.b.hanging == pytest.approx(r.r.length - 1.0, abs=0.6)
    r.on(dt=0.5, n=3)
    assert r.b.planned.startswith(WHY) and not r.b.spot


def test_no_key_goes_down_in_the_wait_a_potions_neither():
    r = ended(Rig())
    r.go(hp=60)
    assert [a for _, a in r.keys if isinstance(a, Tap) and a.role == "hp"]        # on the way it drinks as ever
    r.asked[-1].status, r.y = "done", r.asked[-1].pos
    r.on(hp=60)
    assert r.r.state == "still"
    n = len(r.keys)
    r.on(hp=60, n=600)
    assert r.r.state == "still" and len(r.keys) == n


def test_hit_there_another_place_for_what_is_left_of_the_wait_and_after_the_second_the_spot():
    r = hang(ended(Rig(hz=on(3)), x=700.0), x=700.0)
    first, until = node(r), r.t + r.r.length
    r.on(dt=0.5, n=100)
    r.on(hp=290)
    assert r.b.planned is None and r.r.state == "due" and r.b.hanging is None
    hang(r, x=700.0, hp=290)
    assert node(r) != first and r.t + r.r.length == pytest.approx(until, abs=0.1)
    r.on(hp=290, n=20)
    r.on(hp=280)
    assert r.b.planned.startswith(WHY) and "no place" in r.b.planned and r.b.spot


def test_the_second_place_hit_late_still_has_a_few_seconds():
    r = hang(ended(Rig(), x=700.0), x=700.0)
    r.on(dt=0.5, n=int(r.r.length / 0.5) - 2)
    r.on(hp=290)
    hang(r, x=700.0, hp=290)
    assert CFG.limit_still_s[0] <= r.r.length <= CFG.limit_still_s[1]


def test_two_places_not_reached_and_it_ends_where_we_stand():
    r = ended(Rig())
    for _ in range(2):
        r.go()
        for _ in range(3):
            r.asked[-1].said = [(True, "missed")]
            r.tick()
    assert r.b.planned.startswith(WHY) and r.b.spot and not r.r.active


def test_a_map_with_no_place_ends_where_we_stand_once_we_stand():
    r = Rig(ropes=())
    ended(r, place="air", y=560.0, n=5)
    assert r.b.ending and r.b.planned is None
    r.tick(mobs=[(1, 1, 700)])
    assert r.b.planned.startswith(WHY) and "no place" in r.b.planned and r.b.spot


@pytest.mark.parametrize("kw", [{"safe_end": False}, {"view": None}, {"rest": None}])
def test_with_nobody_to_take_us_there_the_reason_stops_the_hunt_as_before(kw, monkeypatch):
    import test_utility_rest as T
    r = Rig(**{k: v for k, v in kw.items() if k == "safe_end"})
    if "view" in kw:
        monkeypatch.setattr(T, "ALL", None)
    if "rest" in kw:
        r.b.rest = None
    ended(r)
    assert r.stop == WHY and r.b.ending is None and r.acts == [] and r.b.mode == "STOP"


# ---- two ends, the limit, a death, a pause, our tag ---------------------------------------------------------------------------------
def test_the_first_of_two_reasons_stands():
    r = ended(Rig())
    r.c.stop_reason = "another"
    r.go()
    assert r.b.ending == WHY and sum("to a safe place" in x for x in r.log) == 1


def test_the_hunts_limit_that_comes_in_a_safe_end_changes_nothing():
    for when in ("the way", "the wait"):
        r = ended(Rig())
        r.go()
        if when == "the way":
            r.r.limit_at(r.t)
            r.tick(n=3)
        r.asked[-1].status, r.y = "done", r.asked[-1].pos
        r.on()
        length = r.r.length
        r.r.limit_at(r.t)
        r.on(n=1200)                                    # a minute: the limit's own rest would be over
        assert r.r.length == length >= CFG.safe_wait_s[0] and r.b.planned is None and not any("the hunt's limit" in x for x in r.log)


def test_a_reason_that_comes_at_the_limit_only_hurries_its_last_rest():
    r = Rig()
    r.r.limit_at(0.0)
    r.tick(mobs=[(1, 1, 700)], n=20)
    assert r.r.last and not r.asked
    ended(r, mobs=[(1, 1, 700)])
    hang(r, mobs=[(1, 1, 700)])
    assert r.stop is None and r.b.ending is None and r.r.length <= CFG.limit_still_s[1]
    r.on(n=int(r.r.length / 0.05) + 2)
    assert r.b.planned.startswith("the hunt's limit")


def test_a_reason_at_the_limit_gives_its_last_rest_three_minutes_too():
    """The review of 2026-12-30, finding 5: hanging on a rope no way is priced from, it hunted on for as long as it lasted, its potions out."""
    r = Rig()
    r.r.limit_at(0.0)
    r.tick(rope=-1, y=450, n=3)
    ended(r, rope=-1, y=450)
    r.tick(rope=-1, y=450, dt=0.5, n=int(2 * CFG.safe_way_s) - 4)
    assert r.b.planned is None and not r.asked
    r.tick(rope=-1, y=450, dt=0.5, n=8)
    assert r.b.planned.startswith("the hunt's limit: no safe place was reached") and r.b.spot and r.b.ending is None
    r = Rig()                                           # with no reason the limit goes on as it did
    r.r.limit_at(0.0)
    r.tick(rope=-1, y=450, dt=0.5, n=int(4 * CFG.safe_way_s))
    assert r.b.planned is None


def test_still_at_the_end_of_those_minutes_it_rests_to_its_end():
    r = Rig()
    r.r.limit_at(0.0)
    r.tick(rope=-1, y=450, n=3)
    ended(r, rope=-1, y=450)
    r.tick(rope=-1, y=450, dt=0.5, n=int(2 * CFG.safe_way_s) - 8)
    hang(r)
    r.on(dt=0.5, n=int(2 * r.r.length) + 2)
    assert r.b.planned.startswith("the hunt's limit: rested") and not r.b.spot


def test_dying_on_the_way_or_in_the_wait_is_a_stop():
    for where in ("the way", "the wait"):
        r = ended(Rig())
        r.go() if where == "the way" else hang(r)
        assert not r.b.died
        r.tick(hp=0)
        assert r.stop == "we died" and r.b.died


def test_a_rest_that_runs_becomes_the_wait_and_one_on_its_way_goes_on():
    r = Rig().owe().hang()
    r.on(n=40)
    r.c.stop_reason = WHY
    r.on()
    left = r.r.length - (r.t - r.r.still_t)
    assert r.b.ending == WHY and r.r.state == "still" and CFG.safe_wait_s[0] <= left <= CFG.safe_wait_s[1]
    r = Rig().owe().go()
    ended(r)
    assert r.r.state == "way" and len(r.asked) == 1 and r.b.ending == WHY


def test_a_pause_counts_nowhere():
    r = hang(ended(Rig()))
    r.on(n=100)
    left = r.r.length - (r.t - r.r.still_t)
    r.b.reset()
    r.on(dt=5000.0)
    assert r.b.planned is None and r.r.length - (r.t - r.r.still_t) == pytest.approx(left, abs=0.01)
    r.on(n=2)
    r.on(hp=290)
    hang(r, hp=290, x=700.0)
    assert r.r.length > 60.0


def test_our_tag_hidden_for_two_minutes_ends_it_on_the_way_but_not_the_wait():
    r = ended(Rig())
    r.go()
    r.asked[-1].free = False
    r.tick(seen=False, dt=0.5, n=int(2 * CFG.limit_camera_s) + 2)
    assert r.b.planned.startswith(WHY) and "name tag" in r.b.planned and r.b.spot
    r = hang(ended(Rig(safe_wait_s=(300.0, 300.0))))
    r.on(seen=False, dt=0.5, n=500)
    assert r.b.planned is None and r.r.state == "still"


def test_no_place_for_three_minutes_whatever_the_reason_and_it_ends_where_we_stand():
    r = ended(Rig(), rope=-1, y=450)
    r.tick(rope=-1, y=450, dt=0.5, n=int(2 * CFG.safe_way_s) - 4)
    assert r.b.planned is None and not r.asked
    r.tick(rope=-1, y=450, dt=0.5, n=8)
    assert r.b.planned.startswith(WHY) and r.b.spot


def test_a_hunt_with_no_such_end_is_the_same_to_the_last_draw():
    runs = []
    for safe in (True, False):
        hz = on(5)
        r = Rig(hz=hz, safe_end=safe)
        for k in range(400):
            r.tick(x=600.0 + k % 200, mobs=[(1, 1, 700 + k % 50)] if k % 90 > 40 else (), hp=300 - k % 200, exp=1234 + k)
        r.owe().hang()
        r.on(n=60)
        runs.append(([(t, a.as_dict()) for t, a in r.keys], hz.rng.getstate(), r.r.hz.rng.getstate()))
    assert runs[0] == runs[1]


# ---- its reasons ------------------------------------------------------------------------------------------------------------------------
def bar(r, hp=20, mp=20, since=None, n=1, now=300, **kw):
    """`n` looks with the hotkey bar: so many potions of each use, on the first key of it; `since`: last read then (None: on every look); `now`: our HP."""
    for _ in range(n):
        out, seen = {}, set()
        for i in r.b.look.profile.items:
            left = {"hp": hp, "mp": mp}.get(i.use, 0)
            out[i.key] = {"kind": "item", "id": 1, "amount": 0 if i.use in seen and left is not None else left, "seen_t": r.t + 0.05 if since is None else since}
            seen.add(i.use)
        r.tick(slots=out, hp=now, **kw)
    return r


GONE = int(CFG.gone_s / 0.05)


def test_the_last_hp_potion_used_begins_it_at_once_at_full_hp():
    r = Rig()
    bar(bar(r, hp=2, n=10), hp=1, n=10, now=500)
    assert r.b.ending is None
    bar(r, hp=0, n=GONE - 3, now=500)
    assert r.b.ending is None
    bar(r, hp=0, n=6, now=500)
    assert "no HP potion is left" in r.b.ending and r.stop is None


def test_a_count_misread_for_a_moment_or_potions_picked_up_begin_nothing():
    r = bar(Rig(), hp=5, n=5)
    bar(r, hp=0, n=5)                                   # a quarter of a second
    bar(r, hp=5, n=40)
    bar(r, hp=None, n=60)                               # an amount that is not read is not "none left"
    assert r.b.ending is None and r.stop is None
    r = bar(bar(Rig(), hp=5, n=5), hp=0)
    bar(r, hp=0, since=r.t, n=200)                      # read so once, then covered
    assert r.b.ending is None
    r = bar(bar(Rig(), hp=1, n=5), hp=0, n=GONE // 2)
    bar(r, hp=1, n=60)                                  # picked up in time
    assert r.b.ending is None
    r = bar(Rig(), hp=5, n=5, now=100)                  # ... and under the critical line
    bar(bar(r, hp=0, n=3, now=100), hp=5, n=40, now=100)
    assert r.b.ending is None and r.stop is None


def test_a_hunt_begun_with_none_goes_on_to_the_critical_line():
    r = bar(Rig(), hp=0, n=200)
    assert r.b.ending is None
    bar(r, hp=0, n=GONE - 3, now=100)
    assert r.b.ending is None
    bar(r, hp=0, n=6, now=100)
    assert "critical line" in r.b.ending and r.stop is None


@pytest.mark.parametrize("use", ["hp", "mp"])
def test_begun_with_none_an_hp_or_an_mp_misread_for_a_moment_begins_nothing(use):
    """The review of 2026-12-30, finding 8: one look of it was enough."""
    r = Rig()
    low = (lambda n: bar(r, hp=0, n=n, now=60)) if use == "hp" else (lambda n: [bar_mp(r, 0, 3) for _ in range(n)])
    well = (lambda n: bar(r, hp=0, n=n)) if use == "hp" else (lambda n: [bar_mp(r, 0, 400) for _ in range(n)])
    well(20)
    for _ in range(4):
        low(3)
        assert r.b.ending is None and r.stop is None
        well(20)
    low(1)
    r.b.reset()                                         # a pause: what was read before it counts nowhere
    r.t += 60.0
    low(1)
    assert r.b.ending is None and r.stop is None
    low(GONE + 2)
    assert r.b.ending and r.stop is None


def test_potions_picked_up_on_the_way_do_not_call_it_off():
    r = bar(Rig(), hp=1, n=5)
    bar(r, hp=0, n=GONE + 5)
    bar(r, hp=9, n=20)
    assert r.b.ending and r.r.active


def test_no_mp_potion_and_mp_for_under_ten_casts_begins_it():
    cost = Rig().tick().b.situation.f.cast_mp
    few, enough = CFG.safe_casts * cost - 1, CFG.safe_casts * cost
    for left, mp, ends in ((0, few, True), (0, enough, False), (3, few, False)):
        r = bar(Rig(), mp=1, n=5)
        for _ in range(60):
            bar_mp(r, left, mp)
        assert bool(r.b.ending) == ends and r.stop is None, (left, mp, r.b.ending)
    r = Rig()                                           # the MP read too low for a moment
    for k in range(80):
        bar_mp(r, 0, few if k in (30, 31, 32) else 400)
    assert r.b.ending is None


def bar_mp(r, left, mp):
    out = {i.key: {"kind": "item", "id": 1, "amount": left if i.use == "mp" else 20, "seen_t": r.t + 0.05} for i in r.b.look.profile.items}
    r.tick(slots=out, mp=[mp, 414])


def test_with_the_safe_end_off_the_old_lines_hold():
    r = bar(bar(Rig(safe_end=False), hp=1, n=5), hp=0, n=60)
    assert r.stop is None
    bar(r, hp=0, now=100)
    assert "critical line" in r.stop


# ---- at a Lie Detector (rest.py `flee`): the hunt's side: tests/test_card_safe.py, tests/test_hunt_safe.py ------------------------------------------------------------
def flee(r, secs=8.0, **kw):
    assert r.b.flee(secs)
    return r.tick(**kw)


def test_at_a_lie_detector_the_very_look_takes_the_nearest_place_with_a_mob_in_reach():
    r = Rig()
    r.tick(mobs=[(1, 1, 700)], x=750.0, n=5)
    flee(r, mobs=[(1, 1, 700)], x=750.0)
    assert r.fg == "rest" and r.r.state == "way" and node(r) == -1 and r.stop is None and r.b.ending is None
    n = len(r.asked)
    r.tick(mobs=[(1, 1, 700)], x=750.0, n=30)
    assert len(r.asked) == n and not [a for t, a in r.keys if t > r.t - 1.4 and type(a).__name__ == "Play"]


def test_in_a_flight_no_shot_is_handed_over_and_it_goes_once_we_land():
    from types import SimpleNamespace
    r = Rig()
    r.tick(mobs=[(1, 1, 700)], n=40)
    n = len(r.keys)
    for k in range(8):                                  # (test_utility_rest.py: the next shot is due 0.2 s before we land)
        end = r.t + 0.05 * (6 - k) + 0.05
        r.expect = SimpleNamespace(swing_until=end - 0.1, air_until=end, facing=1, pending=(), walking=0)
        flee(r, mobs=[(1, 1, 700)], place="air", y=560.0) if not k else r.tick(mobs=[(1, 1, 700)], place="air", y=560.0)
    assert not [a for _, a in r.keys[n:] if type(a).__name__ == "Play"]
    r.expect = None
    r.tick(mobs=[(1, 1, 700)], n=2)
    assert r.fg == "rest" and r.r.state == "way"


def test_a_place_too_far_for_the_seconds_there_are_is_none():
    r = flee(Rig(), secs=0.2, x=20.0)
    assert r.b.planned and not r.asked


def test_in_a_safe_place_or_with_none_there_is_nowhere_to_go():
    r = Rig().owe().hang()
    assert r.b.still and not r.b.flee(8.0)
    assert not Rig(ropes=()).b.flee(8.0)
    r = Rig()
    r.b.rest = None
    assert not r.b.still and not r.b.flee(8.0)


def test_on_a_rope_in_its_safe_piece_we_are_there():
    r = Rig()
    r.tick(rope=-1, y=450, n=3)
    flee(r, rope=-1, y=450)
    assert r.b.still and not [a for a in r.acts if type(a).__name__ in ("Go", "Play")]
    r = Rig()
    r.tick(rope=-1, y=310, n=3)                         # in reach of the floor above
    flee(r, rope=-1, y=310)
    assert not r.b.still


def test_a_rope_before_a_floor_as_near():
    from test_utility_safe import fh
    floors = [fh(1, 0, 600, 1600, 600), fh(2, 0, 300, 1600, 300), fh(3, 500, 540, 700, 540)]
    r = Rig(floors=floors, ropes=[(800, 300, 560)], spawns=[(7, 400, 600, 1), (7, 400, 300, 2)])
    assert {p.node for p in r.r.places} == {-1, 3}
    s = r.tick(x=700.0).b.situation
    r.r.flee_s = 8.0
    r.r.secs = {i: (s.t, 2.0 if p.node == 3 else 2.5) for i, p in enumerate(r.r.places)}
    known, i = r.r._where(s)
    assert known and r.r.places[i].node == -1


def test_a_way_to_a_safe_place_goes_on_at_a_lie_detector_and_a_reason_begins_no_alarm():
    r = ended(Rig())
    r.go()
    flee(r)
    assert r.r.state == "way" and len(r.asked) == 1 and r.b.ending == WHY
    r = flee(Rig())
    ended(r, n=5)
    assert r.b.ending is None and r.stop is None
    r = Rig().tick(n=3)
    r.c.stop_reason = WHY                               # ... nor one of the very same look
    flee(r)
    assert r.b.ending is None and r.stop is None and r.r.flee_s
