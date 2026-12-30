"""What the brain adds to its log for the dashboard (PLAN-dashboard D1; neuro/brain/utility, neuro/runtime/hits.py):
Combat's rows on every tick, its state, the turn mark, its events - one line a cast, equal in number to the goal's own
counters - and a hit on us. The log changes no decision: the arena gate and the open loop, to the digit (G1.2)."""
import random
from types import SimpleNamespace

import pytest

from neuro import profile
from neuro.brain.utility.tiers import Play, Tiers
from neuro.runtime.hits import HitWatch, PetSlots, buff_cost
from test_utility import a_mob, a_style, off, on
from test_utility_combat import body, combat_style, crossing, key, rig, run, see, steps, tap, tapping

ROW = {"name", "gain", "secs", "V", "habit", "u", "p", "target"}
SHOT = ROW | {"side", "turn", "gain0", "touch", "kind_habit", "side_habit", "blows", "x", "x_end"}


def test_combats_rows_are_in_the_log_on_every_tick_with_the_choices_own_numbers():
    c, look, f = rig(hz=on(3))
    tiers = Tiers([c], combat_style(), on(3))
    mobs = [a_mob(1, 1200.0), a_mob(2, 850.0)]
    tiers.step(see(look, 1.0, mobs))
    log = tiers.log
    (ch,) = log["choices"]
    rows = log["options"]
    assert [{k: r[k] for k in ("name", "gain", "secs", "V", "habit", "u", "p")} for r in rows] == ch["options"]
    for r in rows:
        assert set(r) == (SHOT if "shot" in r["name"] else ROW)
    assert {r["target"] for r in rows if r["name"].endswith("right")} == {1} and rows[-1]["target"] is None
    assert sum(r["p"] for r in rows) == pytest.approx(1.0, abs=1e-3)
    tiers.step(see(look, 1.1, mobs, expect=body(swing_until=2.0)))      # in a swing nothing is chosen: the rows are
    assert tiers.log["choices"] == [] and tiers.log["options"]          # there, u and p as if it chose now
    assert all(r["p"] is not None for r in tiers.log["options"])
    tiers.step(see(look, 2.2, (), seen=False))
    assert tiers.log["options"] == []


def test_the_rows_take_nothing_from_the_dice():
    c, look, f = rig(hz=on(5))
    tiers = Tiers([c], combat_style(), on(5))
    s = see(look, 1.0, [a_mob(1, 1200.0)], expect=body(swing_until=2.0))
    tiers.step(s)
    was = tiers.hz.rng.getstate(), c.hz.rng.getstate()
    tiers.step(s)
    assert tiers.log["options"] and (tiers.hz.rng.getstate(), c.hz.rng.getstate()) == was


def test_the_state_says_what_the_goal_is_doing():
    c, look, f = rig()
    tiers = Tiers([c], combat_style(), off())
    near, far = [a_mob(1, 1200.0)], [a_mob(1, 1600.0)]

    def state(t, mobs=near, **kw):
        tiers.step(see(look, t, mobs, **kw))
        x = tiers.log["goals"]["combat"]["terms"]
        return x["state"], x["due"], bool(tiers.log["choices"])

    assert state(1.0, ()) == ("wait", True, True)                       # it chooses, and waiting is all there is
    assert state(2.0, seen=False)[:2] == ("unseen", False)
    assert state(3.0, expect=body(swing_until=4.0)) == ("swing", False, False)
    assert state(3.1, expect=body(swing_until=4.0, air_until=3.6), place="air", y=260.0) == ("air", False, False)
    assert state(5.0) == ("deciding", True, True)
    assert state(5.1) == ("again", False, False)                        # a shot was asked for a moment ago
    c, look, f = rig()
    tiers = Tiers([c], combat_style(), off())
    assert state(6.0, far) == ("deciding", True, True) and c.walk == 1
    assert state(6.1, far) == ("approach", False, False)


def test_the_turn_mark_is_in_the_terms():
    c, look, f = rig()
    tiers = Tiers([c], combat_style(), off())
    mob = [a_mob(7, 800.0)]
    acts = tiers.step(see(look, 1.0, mob, facing=1))
    assert any(isinstance(a, Play) and a.side == -1 for a in acts)
    tiers.step(see(look, 1.1, mob, facing=1))
    assert tiers.log["goals"]["combat"]["terms"]["turned"] == [7]


def test_each_shot_row_says_where_its_key_is_taken_and_where_its_own_movement_ends():
    """PLAN-damage D-6, part 1: D-4's turned jump-shots "in place" hopped a median 74 px, and whether the brain's
    forecast held that hop was not in the tick record. A shot's row carries `x` - where the game takes its attack key -
    and `x_end` - where its own movement ends, the place its touches are counted at: a moving jump-shot one hop on from
    its take-off (`x_off`), a backward one one hop behind, a turning jump-shot in place where its turn tap carries the
    jump, any other where the cast finds us. A step away's and a crossing's row: where the walk or the jump ends."""
    c, look, f = rig()
    tapping(c, look, jump=((0.22, 0.1),))
    tiers = Tiers([c], combat_style(), off())
    s = see(look, 1.0, [a_mob(1, 850.0), a_mob(2, 1200.0)])             # we face right: the left one is a turn
    tiers.step(s)
    rows = {r["name"]: r for r in tiers.log["options"]}
    hop, tp = f["us.hop_px"], c.tap(s, c._survivors(s, c._flying()))
    assert rows["jump-shot in place left"]["x_end"] == pytest.approx(tp.end, abs=1e-3) and tp.end < s.x_cast - 30.0
    assert rows["jump-shot in place right"]["x_end"] == pytest.approx(rows["jump-shot in place right"]["x"], abs=1e-3)
    assert rows["moving jump-shot right"]["x_end"] == pytest.approx(s.x_off[1] + hop, abs=1e-3)
    assert rows["backward jump-shot right"]["x_end"] == pytest.approx(s.x_cast - hop, abs=1e-3)
    g = rows["ground shot right"]
    assert g["x"] == pytest.approx(s.x_cast) and g["x_end"] == pytest.approx(s.x_cast)
    c, look, f, mob = crossing()
    (o,) = steps(c, see(look, mobs=mob)).values()
    assert o.data["x_end"] == o.data["land"]
    c, look, f, mob = crossing(k=0.0, x=1060.0)
    s = see(look, mobs=mob)
    (o,) = steps(c, s).values()
    assert o.data["x_end"] == pytest.approx(s.x_cast - o.data["need"])


def test_the_track_record_holds_the_moving_and_the_turning_shots_own_forecasts():
    """`x_cast` was there; `x_off` (where a moving jump-shot takes off, each side) and `x_turn` (where a turning ground
    shot's key is taken) were not (PLAN-damage D-6, part 1)."""
    from neuro.runtime.hunt_utility import track_log
    c, look, f = rig()
    tapping(c, look, ground=((0.16, -0.01),))
    s = see(look, 1.0, [a_mob(1, 850.0)])
    got = track_log(s, [], lambda kind: 20.0)
    assert got["x_cast"] == pytest.approx(s.x_cast, abs=0.05)
    assert got["x_off"] == [pytest.approx(s.x_off[-1], abs=0.05), pytest.approx(s.x_off[1], abs=0.05)]
    assert got["x_turn"] == pytest.approx(s.x_turn, abs=0.05) and s.x_turn < s.x_cast


# ---- the events -------------------------------------------------------------------------------------------------
def test_each_cast_is_one_line_with_the_brains_own_verdict():
    c, look, f = rig()
    acts = []
    c.take(see(look, 0.9, [a_mob(1, 1200.0)]), next(o for o in c.options(see(look, 0.9, [a_mob(1, 1200.0)]))
                                                    if o.name == "ground shot right"), acts)
    run(c, look, 1.0, 1.4, [a_mob(1, 1200.0)], tap(f, 1.05))
    assert c.events == []                                               # the star is in the air
    run(c, look, 1.45, 2.5, [a_mob(1, 1200.0, hp=0.6)])
    (line,) = c.events
    assert line == "cast at 1.05 s: ground shot right at mob 1 -> hit"
    run(c, look, 3.0, 5.0, [a_mob(2, 1200.0)], tap(f, 3.05))
    assert c.events[1].startswith("cast at 3.05 s: ") and c.events[1].endswith("-> no reaction")
    run(c, look, 6.0, 6.5, (), tap(f, 6.05))
    assert c.events[2].endswith("-> no mob in the box")
    run(c, look, 7.0, 7.1, [a_mob(3, 1200.0)], tap(f, 7.02))
    c.finish("the hunt ended")
    assert c.events[3].endswith("-> not judged: the hunt ended")
    st = c.stats
    assert len(c.events) == st["casts"] == 4
    assert sum(x.endswith("no reaction") for x in c.events) == st["casts with no reaction"] == 1
    assert sum(x.endswith("no mob in the box") for x in c.events) == st["casts with no mob in the box"] == 1


def test_a_pause_leaves_no_cast_without_its_line():
    c, look, f = rig()
    run(c, look, 1.0, 1.2, [a_mob(1, 1200.0)], tap(f, 1.05))
    c.reset()
    assert len(c.events) == c.stats["casts"] == 1 and c.events[0].endswith("-> not judged: a pause")


def test_the_potions_events_add_up_to_their_counters():
    from neuro.brain.utility.potion import Potion
    from neuro.config import Config
    from test_utility import sit
    p = Potion("hp", a_style(), Config().utility, off())
    items = {"hp": (("a", 5),)}

    def at(t, hp, downs=None):
        s = sit(t, hp=hp, hp_max=510, items=items, downs=downs or {})
        for o in p.options(s)[:1]:
            p.take(s, o, [])

    at(1.0, 150)                                                        # asked
    at(1.1, 150, {"a": 1.05})
    at(1.4, 250)                                                        # its step
    at(3.0, 240)
    at(3.1, 240, {"a": 3.05})                                           # the user's own press
    for k in range(40):
        at(3.2 + k / 10, 240)
    assert (p.asked, p.steps) == (p.presses - sum("nobody" in x for x in p.events), 1)
    assert sum("step" in x and "+100" in x for x in p.events) == p.steps


# ---- a hit on us ------------------------------------------------------------------------------------------------
def _falls(T, hp, downs=(), buffs=()):
    """tools/brain/threat_lib.py hp_falls' rule, over the finished run (that file loads the bank: not in a test;
    tools/dash/gate_hunt.py holds HitWatch against the original on real runs)."""
    seq, falls, k = [(t, h) for t, h in zip(T, hp) if h is not None], [], 1
    while k < len(seq):
        if seq[k][1] < seq[k - 1][1]:
            j = k
            while j + 1 < len(seq) and seq[j + 1][1] < seq[j][1] and seq[j + 1][0] - seq[j][0] <= 0.25:
                j += 1
            falls.append((seq[k][0], seq[k - 1][1], seq[j][1], j))
            k = j + 1
        else:
            k += 1
    out = []
    for t, before, after, j in falls:
        back = any(x[0] - t <= 0.5 and x[1] >= before for x in seq[j + 1:])
        pot = any(t - 0.3 <= d <= t + 0.5 for d in downs)
        if not (back and not pot) and not any(0 <= t - d <= 1.5 for d in buffs):
            out.append((t, before, after))
    return out


def _watch(T, hp, downs=(), buffs=()):
    w, out, d, b = HitWatch(), [], list(downs), list(buffs)
    for t, h in zip(T, hp):
        out += w.update(t, h, [x for x in d if x <= t], [(x, "b") for x in b if x <= t])
        d, b = [x for x in d if x > t], [x for x in b if x > t]
    return [(h["t"], h["before"], h["after"]) for h in out + w.finish()]


def test_a_hit_is_a_fall_still_there_half_a_second_later():
    T = [k / 30 for k in range(120)]
    hp = [500] * 30 + [470] * 90
    assert _watch(T, hp) == [(1.0, 500, 470)]
    w = HitWatch()
    when = [t for t, h in zip(T, hp) if w.update(t, h)]
    assert when and 1.5 < when[0] < 1.6                                 # said as soon as it is sure, not before
    assert _watch(T, [500] * 30 + [50] * 3 + [500] * 87) == []          # a misread comes back
    assert _watch(T, [500] * 30 + [470] * 5 + [510] * 85, downs=[0.95]) == [(1.0, 500, 470)]   # ... a potion may too
    assert _watch(T, hp, buffs=[0.5]) == []                             # the cost of a buff of ours
    assert _watch(T, [500] * 118 + [470] * 2) == [(T[118], 500, 470)]   # the run ended before it could come back


def _pet(steps, drinks, seconds, buffs=(), top=1254, known=None, cost=None, out_at=(0, 0)):
    """The hits said of a run whose HP reads `steps` [(from when, HP)] and whose pet's potion slot falls by n at `drinks` [(t, n)];
    `cost`: what the buff pressed at `buffs` costs in HP (None: not known); `out_at`: from when to when the character's file names no pet (nobody reads the count)."""
    w, out, b, d = HitWatch(lambda key: cost), [], list(buffs), list(drinks)
    for k in range(round(seconds * 30)):
        t = k / 30
        hp = [h for a, h in steps if a <= t][-1]
        now, d = [("Meat", n, known) for a, n in d if a <= t], [x for x in d if x[0] > t]
        now = None if out_at[0] <= t < out_at[1] else now
        out += w.update(t, hp, buff_downs=[(x, "b") for x in b if x <= t], drunk=now, hp_max=top)
        b = [x for x in b if x > t]
    return [(round(h["t"], 1), h["before"], h["after"], h["hidden"]) for h in out + w.finish()]


CLEAN = [(0, 900), (1.0, 780), (2.0, 940), (4.0, 820), (5.0, 980)]                 # two hits of 120, each healed a second later: the potion gives 160
CLEAN_AT = [(2.1, 1), (5.1, 1)]


def test_a_hit_the_pets_potion_hides_is_a_rise_smaller_than_the_potion_gives():
    """MV-4b part 2: 54 of the 78 hits of hunt 5 (2026-12-27) came in the same reading as the pet's potion: the HP only rose. The bar's count says a potion was drunk, the
    run's own clean potions what one gives."""
    seen = [(1.0, 900, 780, False), (4.0, 940, 820, False)]
    assert _pet(CLEAN + [(7.0, 1020)], CLEAN_AT + [(7.1, 1)], 9) == seen + [(7.0, 980, 860, True)]      # up by 40: a hit of 120
    assert _pet(CLEAN + [(7.0, 1020)], CLEAN_AT + [(6.8, 1)], 9) == seen + [(7.0, 980, 860, True)]      # (the count may be read first)
    assert _pet(CLEAN + [(7.0, 1140)], CLEAN_AT + [(7.1, 1)], 9) == seen                # up by all of it: no hit
    assert _pet(CLEAN + [(7.0, 1130)], CLEAN_AT + [(7.1, 1)], 9) == seen                # ... or nearly: the HP that comes back by itself, a repaint
    assert _pet(CLEAN + [(7.0, 1020)], CLEAN_AT, 9) == seen                             # nobody drank: it is no potion's rise
    assert _pet(CLEAN + [(7.0, 1180)], CLEAN_AT + [(7.1, 2)], 9) == seen + [(7.0, 980, 860, True)]      # two drunk in one reading
    assert _pet(CLEAN + [(7.0, 1020)], CLEAN_AT + [(7.1, 1)], 9, top=1020) == seen      # filled up to the maximum: the rest was lost, no hit
    assert _pet(CLEAN + [(7.0, 1110)], CLEAN_AT + [(7.1, 1)], 9, buffs=[6.5]) == seen   # a buff of ours cost those 30


def test_what_the_potion_gives_is_the_largest_rise_so_far_and_the_ones_before_it_are_judged_again():
    early = [(0, 900), (1.0, 940), (3.0, 820), (4.0, 980), (6.0, 860), (7.0, 1020)]     # the first hit is hidden, the clean potion comes after it
    drinks = [(1.1, 1), (4.1, 1), (7.1, 1)]
    assert sorted(_pet(early, drinks, 9)) == [(1.0, 900, 780, True), (3.0, 940, 820, False), (6.0, 980, 860, False)]
    assert _pet([(0, 900), (1.0, 940)], [(1.1, 1)], 9) == []                            # one potion alone: nothing is guessed
    assert _pet([(0, 900), (1.0, 940), (3.0, 960)], [(1.1, 1), (3.1, 1)], 9) == [(3.0, 940, 920, True)]     # the smaller of two hid one, of 20 at the least
    assert _pet([(0, 900), (1.0, 940)], [(1.1, 1)], 9, known=160) == [(1.0, 900, 780, True)]    # the registry knows it


def test_what_the_pet_drank_is_a_count_that_fell_with_no_key_of_ours():
    slot = lambda n, item=2010003, kind="item": SimpleNamespace(kind=kind, id=item, amount=n)       # noqa: E731
    prof = profile.load("Beeperz")
    hp, mp = (next(i.key for i in prof.items if i.use == u) for u in ("hp", "mp"))
    p = PetSlots(prof, {f"item.{hp}.gives": 250})
    look = lambda t, slots, downs=(): p.update(t, slots, downs)         # noqa: E731
    assert look(1.0, {"delete": slot(50), hp: slot(20, 7), mp: slot(9, 8)}) == []
    assert look(1.1, {"delete": slot(49), hp: slot(20, 7), mp: slot(8, 8)}) == [(2010003, 1, None)]     # (an MP potion hides no hit)
    assert look(2.0, {"delete": slot(49), hp: slot(20, 7)}, [(1.95, hp)]) == []
    assert look(2.4, {"delete": slot(49), hp: slot(19, 7)}) == []                                       # our own key's
    assert look(9.0, {"delete": slot(49), hp: slot(17, 7)}) == [(7, 2, 250)]                            # the registry knows what it gives
    assert look(9.1, {"delete": slot(12), hp: slot(16, 5)}) == []                                       # bought or moved; another item
    assert PetSlots(profile.load("Neuralz"), {}).update(1.0, {"delete": slot(50)}, []) is None          # no pet: as before


def test_a_hit_healed_at_once_by_the_pet_is_no_misread():
    assert _pet([(0, 900), (1.0, 780), (1.2, 940)], [(1.3, 1)], 4) == [(1.0, 900, 780, False)]
    assert _pet([(0, 900), (1.0, 780), (1.2, 900)], [], 4) == []                        # (nobody drank: a misread, as ever)


def test_the_pet_taken_out_of_the_characters_file_in_a_hunt_and_put_in_again():
    """The file is read again while hunting. What the pet drank before the edit still counts for the hits beside it; without it a rise says nothing, and a fall is a hit as ever."""
    seen = [(1.0, 900, 780, False), (4.0, 940, 820, False)]
    hid = [(7.0, 980, 860, True)]
    assert _pet([(0, 900), (1.0, 780), (1.2, 940)], [(1.3, 1)], 4, out_at=(1.35, 9)) == [(1.0, 900, 780, False)]     # healed at once, not judged yet at the edit
    assert _pet(CLEAN + [(7.0, 1020)], CLEAN_AT + [(6.8, 1)], 9, out_at=(6.9, 9)) == seen + hid         # the count read, its rise still to come
    assert _pet(CLEAN + [(7.0, 1020)], CLEAN_AT + [(7.1, 1)], 9, out_at=(7.05, 9)) == seen              # the rise read, its count not: nobody is known to have drunk
    assert _pet(CLEAN + [(7.0, 1020), (8.0, 900)], CLEAN_AT, 9, out_at=(5.5, 9)) == seen + [(8.0, 1020, 900, False)]
    assert _pet(CLEAN + [(7.0, 1020)], CLEAN_AT + [(7.1, 1)], 9, out_at=(5.5, 6.5)) == seen + hid       # put back: what its potion gives is still known
    assert _pet(CLEAN + [(7.0, 1020)], CLEAN_AT + [(7.1, 1)], 9, out_at=(0, 3)) == seen + hid           # put in during the hunt


def test_a_buff_excuses_its_own_hp_cost_and_no_hit_beside_it():
    """20261227_235214_card_hunt_3: Claw Booster costs 30 HP; three hits within 1.5 s of its key were not said (809.8, 1106.1, 1210.1 s). The HP as it was read."""
    known = dict(top=1255, known=250, cost=30)
    # 1210.1 s: the cost, 0.17 s later the hit
    assert _pet([(0, 967), (1.19, 937), (1.36, 761)], [], 4, buffs=[1.0], **known) == [(1.4, 937, 761, False)]
    # 809.8 s: the cost read by itself, 0.9 s later a hit behind the pet's potion: up by 56 of 250
    assert _pet([(0, 764), (1.07, 734), (1.97, 790)], [(2.0, 1)], 4, buffs=[1.0], **known) == [(2.0, 734, 540, True)]
    # 1106.1 s: 0.37 s after it, up by 63
    assert _pet([(0, 850), (1.08, 820), (1.45, 883)], [(1.5, 1)], 4, buffs=[1.0], **known) == [(1.5, 820, 633, True)]
    # the cost alone is no hit: a fall, its tap pressed twice, or hidden in the potion's rise
    assert _pet([(0, 967), (1.19, 937)], [], 4, buffs=[1.0], **known) == []
    assert _pet([(0, 967), (1.19, 937)], [], 4, buffs=[1.0, 1.1], **known) == []
    assert _pet([(0, 700), (1.1, 920)], [(1.2, 1)], 4, buffs=[1.0], **known) == []
    # a hit of the same reading; one before the cost; one after a buff that costs no HP (Haste)
    assert _pet([(0, 967), (1.1, 787)], [], 4, buffs=[1.0], **known) == [(1.1, 937, 787, False)]
    assert _pet([(0, 967), (1.04, 817), (1.5, 787)], [], 4, buffs=[1.0], **known) == [(1.1, 967, 817, False)]
    assert _pet([(0, 967), (1.1, 787)], [], 4, buffs=[1.0], top=1255, known=250, cost=0) == [(1.1, 967, 787, False)]
    # what it costs is not known: as before, nothing beside it is said
    assert _pet([(0, 967), (1.1, 787)], [], 4, buffs=[1.0], top=1255, known=250) == []


def test_what_a_buff_costs_is_the_registrys():
    prof = profile.load("Beeperz")
    key = {s.name: s.key for s in prof.skills}
    cost = buff_cost(prof, {"skill.Haste.mp": 15, "skill.Haste.hp": None, "skill.Claw Booster.mp": 30, "skill.Claw Booster.hp": 30})
    assert (cost(key["Haste"]), cost(key["Claw Booster"]), cost("no such key")) == (0, 30, None)
    assert buff_cost(prof, {})(key["Haste"]) is None                    # (its level is not known)


def test_the_forward_scan_finds_what_the_finished_runs_rule_finds():
    for seed in range(300):
        r = random.Random(seed)
        T, hp, t, h = [], [], 0.0, 500
        for _ in range(400):
            t += r.choice((1 / 30, 1 / 30, 1 / 30, 0.1, 0.3))
            x = r.random()
            h = max(1, h - r.randint(1, 60)) if x < 0.08 else min(510, h + r.randint(1, 90)) if x < 0.16 else h
            T.append(round(t, 4))
            hp.append(None if r.random() < 0.05 else h)
        downs = sorted(r.uniform(0, t) for _ in range(6))
        buffs = sorted(r.uniform(0, t) for _ in range(2))
        assert _watch(T, hp, downs, buffs) == _falls(T, hp, downs, buffs), seed
