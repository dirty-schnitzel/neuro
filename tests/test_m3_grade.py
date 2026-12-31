"""tools/brain/m3_grade.py (PLAN-motor step M3's gate): a simulated motor-check run written as a run folder, then
each fault of the game or of the path must fail its own row (no board, no game)."""
import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest

from test_motor_check import COST, FACTS, Game, P, Run
from test_motor_gestures import ROLES

_spec = importlib.util.spec_from_file_location(
    "m3_grade", Path(__file__).resolve().parents[1] / "tools" / "brain" / "m3_grade.py")
mg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mg)

BOARD = "arduino COM8: 1500 commands, 1500 answered, 0 refused, dead-man 0"


def folder(tmp, run: Run, **over) -> Path:
    """The run as motor-check writes it: check.json, keys.jsonl, hook.jsonl, ticks.jsonl."""
    tmp.mkdir(parents=True, exist_ok=True)
    ck = run.script.record()
    ck.update({"character": "Test", "profile": "-", "map": 1, "style": "test", "bot_fps": 30, "period": P, "board": True,
               "link_ms": 0.0, "skill": "Lucky Seven", "cost": COST, "attack_holds": True, "roles": ROLES,
               "facts_start": dict(FACTS), "facts": dict(FACTS), "measured": {}, "fact_lines": [], "held_at_exit": [],
               "late_ms": {"n": len(run.sent), "p50": 0.1, "p99": 0.4, "max": 0.7}, "board_line": BOARD,
               "hook": {"line": "ready", "n": len(run.sent), "lag_max": 0, "error": None}})
    ck.update(over)
    (tmp / "check.json").write_text(json.dumps(ck), encoding="utf-8")
    keys = over.get("keys") or [{**e, "inj": True} for e in run.sent]
    (tmp / "keys.jsonl").write_text("\n".join(json.dumps(e) for e in keys), encoding="utf-8")
    (tmp / "hook.jsonl").write_text("\n".join(json.dumps({**e, "t": round(e["t"] + 0.002, 4)}) for e in run.sent),
                                    encoding="utf-8")
    lines = []
    for v, phase in run.frames:
        lines.append(json.dumps({"obs": {"t": v.t}, "timings": {
            "us": {"seen": v.seen, "place": v.place, "x": v.x, "y": v.y, "node": 7, "mp": [v.mp, v.mp_max]},
            "check": {"phase": phase, "attempt": 1}}}))
    (tmp / "ticks.jsonl").write_text("\n".join(lines), encoding="utf-8")
    return tmp


def graded(tmp, run, **over) -> dict:
    over.pop("keys", None) if over.get("keys") is None else None
    return mg.grade(mg.read(folder(tmp, run, **over)))


@pytest.fixture(scope="module")
def clean():
    return Run().go()


def test_a_clean_run_meets_every_row(clean, tmp_path):
    res = graded(tmp_path / "a", clean)
    assert res["met"]["facing"] is None and res["met"]["back_side"] is None     # the user's eye
    assert all(v for k, v in res["met"].items() if k not in ("facing", "back_side")), res["met"]
    assert res["passes"] and res["back_passes"] and res["not_played"] == []
    R = res["rows"]
    assert R["takeoff"]["judged"] == 24 + 12 and R["takeoff"]["passed"] == 36      # (+ the part `back`'s 12)
    assert 0.045 <= R["takeoff"]["median_lag_s"] <= 0.045 + P + 0.006      # the game's lag + a frame's age
    assert R["cast"]["judged"] == 12 + 3 + 1 + 12 and R["cast"]["passed"] == 28
    assert R["held"]["cases"][0]["mp_steps"] == 4
    assert abs(R["air"]["value"] - FACTS["us.air_s"]) < 0.005              # the parabola, not the frames' steps
    assert abs(R["hop"]["value"] / FACTS["us.hop_px"] - 1) < 0.03 and len(R["hop"]["hops"]) == 6
    assert abs(R["walk"]["value"] - 150.0) < 1.5
    assert len(R["facing"]) == 16 and all(x["asked"] == x["believed"] for x in R["facing"])
    # the part `back`: 12 of 12 backward by a hop, on the floor, A after the jump key on the hook, all confirmed
    b = R["back_hop"]
    assert (b["asked"], b["judged"], b["backward"], b["in_place"], b["forward"]) == (12, 12, 12, 0, 0)
    assert b["back_px"]["min"] > 0.9 * FACTS["us.hop_px"]                  # (the simulated game: a full hop)
    assert R["back_floor"]["on_floor"] == 12 and R["back_a_after"]["passed"] == R["back_a_after"]["judged"] == 12
    assert R["back_a_after"]["a_after_s"]["min"] >= 1 / 60 and R["back_a_after"]["stream"] == "the hook's"
    assert R["back_confirmed"]["takeoffs"] == [12, 12] and R["back_confirmed"]["casts"] == [12, 12]
    sides = R["back_side"]
    assert len(sides) == 12 and [x["n"] for x in sides if x["asked"] != x["believed"]] == []       # (until config Motor.turn_alone the 6th: a chord whose away key
    #                                                                        came up 5 ms after the attack key - both down, he threw that key's way, A5 - is drawn anew now)
    assert [x["walking"] for x in sides] == ([False] * 3 + [True] * 3) * 2
    text = mg.md(res)
    assert "Every gated row is met" in text and "The part `back`: every gated row is met" in text


# ---- the part `back`: each fault fails its own row ------------------------------------------------------------------
def back_hop(d, k=0) -> tuple:
    """The k-th backward hop of the part `back` in a read run: (its last standing frame, its air frames, its landing
    frame) - indexes into d["frames"]."""
    F, runs, i = d["frames"], [], 0
    while i < len(F):
        if F[i]["phase"] == "back" and F[i]["place"] == "air":
            j = i
            while F[j]["place"] == "air":
                j += 1
            runs.append((i - 1, list(range(i, j)), j))
            i = j
        i += 1
    return runs[k]


def test_a_forward_hop_misses_the_backward_row(clean, tmp_path):
    d = mg.read(folder(tmp_path / "a", clean))
    i0, air, land = back_hop(d, 1)
    x0 = d["frames"][i0]["x"]
    for k in air + [land]:                                  # the flight mirrored: the hop goes toward the star
        d["frames"][k]["x"] = 2 * x0 - d["frames"][k]["x"]
    res = mg.grade(d)
    assert res["met"]["back_hop"] is False and res["rows"]["back_hop"]["forward"] == 1
    assert res["met"]["back_floor"] and res["met"]["back_a_after"] and res["met"]["back_confirmed"]
    assert not res["back_passes"] and "MISSED: back_hop" in mg.md(res)


def test_a_hop_in_place_misses_the_backward_row(clean, tmp_path):
    d = mg.read(folder(tmp_path / "a", clean))
    i0, air, land = back_hop(d, 7)
    for k in air + [land]:                                  # the take-off saw both walk keys
        d["frames"][k]["x"] = d["frames"][i0]["x"]
    res = mg.grade(d)
    assert res["met"]["back_hop"] is False and res["rows"]["back_hop"]["in_place"] == 1
    assert res["met"]["back_floor"] and res["met"]["back_confirmed"]


def test_the_turning_key_within_a_game_frame_on_the_hook_misses_its_row(clean, tmp_path):
    d = mg.read(folder(tmp_path / "a", clean))
    g = [g for g in d["check"]["gestures"] if g["kind"] == "BackShot"][4]
    jd = min(p[1] for p in g["presses"] if p[0] == ROLES["jump"])
    ad = min(p[1] for p in g["presses"] if p[0] == g["side"])
    for e in d["hook"]:                                     # the hook saw A 8 ms after the jump key (the Motor's
        if e["key"] == g["side"] and e["down"] and abs(e["t"] - ad) < 0.01:      # keys as they were)
            e["t"] = round(jd + 0.002 + 0.008, 4)
    res = mg.grade(d)
    assert res["met"]["back_a_after"] is False and res["rows"]["back_a_after"]["passed"] == 11
    assert res["met"]["back_hop"] and res["met"]["back_floor"] and res["met"]["back_confirmed"]
    d["hook"] = None                                        # no hook log: the row cannot be judged
    assert mg.grade(d)["met"]["back_a_after"] is False


def test_a_landing_off_the_floor_misses_its_row(clean, tmp_path):
    d = mg.read(folder(tmp_path / "a", clean))
    i0, air, land = back_hop(d, 10)
    d["frames"][land].update(node=8, y=d["frames"][land]["y"] + 40.0)       # a lower floor
    res = mg.grade(d)
    assert res["met"]["back_floor"] is False and res["rows"]["back_floor"]["on_floor"] == 11
    assert res["met"]["back_hop"] and res["met"]["back_confirmed"]


def test_an_unseen_takeoff_of_a_backward_shot_misses_the_confirmed_row(clean, tmp_path):
    first = min(min(p[1] for p in g["presses"] if p[0] == ROLES["jump"])
                for g in clean.script.record()["gestures"] if g["kind"] == "BackShot")
    g = Game()
    g.deaf_jumps = {sum(1 for e in clean.sent if e["key"] == ROLES["jump"] and e["down"] and e["t"] <= first + 1e-9) + 2}
    res = graded(tmp_path / "a", Run(g).go())               # the third backward shot's jump press: no take-off
    c = res["rows"]["back_confirmed"]
    assert res["met"]["back_confirmed"] is False and c["takeoffs"] == [11, 12]
    assert res["met"]["takeoff"]                            # (M3's row allows 5 %: 35 of 36)
    assert res["rows"]["back_hop"]["not_seen"] == 1         # ... and no hop to judge


def test_only_the_back_part_is_graded_on_its_own(tmp_path):
    from neuro.config import MotorCheck
    res = graded(tmp_path / "a", Run(check=MotorCheck(only=("back",))).go())
    assert set(res["not_played"]) == {"held", "run_order", "run_gap", "walk", "hop"}
    assert all(res["met"][k] is None for k in res["not_played"])
    assert res["back_passes"] and res["passes"]
    assert res["met"]["takeoff"] and res["met"]["cast"] and res["met"]["air"]
    assert res["rows"]["takeoff"]["judged"] == 12 and "not played" in mg.md(res)


def test_two_jump_presses_the_game_ignores_miss_the_takeoff_row(tmp_path):
    g = Game()
    g.deaf_jumps = {9, 15}
    res = graded(tmp_path / "a", Run(g).go())
    assert res["met"]["takeoff"] is False and res["rows"]["takeoff"]["passed"] == res["rows"]["takeoff"]["judged"] - 2
    assert not res["passes"] and "MISSED: takeoff" in mg.md(res)


def test_a_cast_without_its_mp_step_misses_the_cast_row(tmp_path):
    g = Game()
    g.deaf_casts = {5, 9}                                   # 2 of 28 (one of the 28 would pass M3's 95 %)
    res = graded(tmp_path / "a", Run(g).go())
    assert res["met"]["cast"] is False and len(res["rows"]["cast"]["failed"]) == 2


def test_a_walk_the_profile_does_not_explain_misses_the_walk_row(tmp_path):
    res = graded(tmp_path / "a", Run(Game(walk=165.0)).go())          # an item's Speed the profile lacks
    assert res["met"]["walk"] is False and abs(res["rows"]["walk"]["off"] - 0.10) < 0.01
    assert res["met"]["hop"] is False                                   # ... and the hop with it (stop rule 10)
    assert res["met"]["air"] is True


def test_a_swing_the_facts_do_not_have_misses_the_held_row(tmp_path):
    res = graded(tmp_path / "a", Run(Game(swing=0.85)).go())
    assert res["met"]["held"] is False


def test_a_key_left_down_misses_its_row(clean, tmp_path):
    assert graded(tmp_path / "a", clean, held_at_exit=["left"])["met"]["nothing_down"] is False
    assert graded(tmp_path / "b", clean, held_at_end=["space"])["met"]["nothing_down"] is False


def test_keys_at_a_fixed_lag_after_the_ticks_miss_the_tick_row(clean, tmp_path):
    ticks = [v.t for v, _ in clean.frames]
    keys = [{"t": ticks[min(len(ticks) - 1, 40 + 3 * i)] + 0.005, "key": "left", "down": i % 2 == 0}
            for i in range(120)]
    res = mg.grade(mg.read(folder(tmp_path / "a", clean, keys=keys)))
    assert res["met"]["tick"] is False and res["rows"]["tick"]["R"] > 0.9


def test_the_boards_line_is_read(clean, tmp_path):
    assert graded(tmp_path / "a", clean, board_line=BOARD.replace("0 refused", "2 refused"))["met"]["board"] is False
    assert graded(tmp_path / "b", clean, board_line=BOARD.replace("dead-man 0", "dead-man 1"))["met"]["board"] is False
    assert graded(tmp_path / "c", clean, board=False, board_line="")["met"]["board"] is False
    assert graded(tmp_path / "d", clean, late_ms={"n": 10, "p50": 0.2, "p99": 1.4, "max": 3.0})["met"]["late"] is False


def test_the_run_rows_two_halves_are_judged_apart_and_a_hop_against_its_walk_key_is_negative(clean, tmp_path):
    ck = clean.script.record()
    res = graded(tmp_path / "a", clean, style_gaps={**ck["style_gaps"], "gap": ck["style_gaps"]["gap"] + 0.2})
    assert res["met"]["run_gap"] is False and res["met"]["run_order"] is True      # the target moved, the order holds
    text = mg.md(res)
    assert "MISSED: run_gap" in text and text.count("**MISSED**") == 1
    d = mg.read(folder(tmp_path / "b", clean))
    jumps = [(i, f) for i, f in enumerate(d["frames"]) if f["phase"] == "walk_jumps" and f["place"] == "air"]
    first = [f for i, f in jumps if i - jumps[0][0] < 20]                  # the first walking jump's flight ...
    x0 = first[0]["x"]
    for f in first:                                                        # ... turned round, as a hit does
        f["x"] = 2 * x0 - f["x"]
    hops = mg.grade(d)["rows"]["hop"]["hops"]
    assert len(hops) == 6 and sum(1 for h in hops if h < 0) == 1


# ---- a card run (PLAN-motor step M5): the rows as M5 states them, each fault failing its own ------------------------
from test_motor_card import CardGame, CardRun                       # noqa: E402

M4B = Path(r"C:\Users\Yoav\dev\neuro\runs\motor\m4b-live")        # M4b's real card runs (the main folder; not in git)


@pytest.fixture(scope="module")
def card():
    """The whole list through a simulated card (the keys reach the game 0.06 s late), then 3 s of looks with nothing
    pressed, as motor_card writes them (mode `after`)."""
    from neuro.config import MotorCheck
    r = CardRun(game=CardGame(), seed=1, check=MotorCheck()).go(200)
    assert r.script.status == "ok", r.said[-5:]
    r.after = []
    for k in range(1, 91):
        tk = r.ticks[-1] + k * P
        while r.queue and r.queue[0][0] <= tk:
            r.game.key(*r.queue.pop(0))
        r.after.append((tk, r.game.view(tk)))
    return r


def card_folder(tmp, run, **over) -> Path:
    """The run as motor_card writes it: no hook.jsonl, ticks.jsonl with `obs.t` = the arrival (- L from L on),
    `timings.arrival`, `timings.L`, `mode`; check.json with `card`."""
    tmp.mkdir(parents=True, exist_ok=True)
    ck = run.script.record()
    L = ck["late"]["L"]
    ck.update({"character": "Test", "profile": "-", "map": 1, "style": "test", "bot_fps": 30, "period": P, "board": True,
               "link_ms": 0.0, "skill": "Lucky Seven", "cost": COST, "attack_holds": True, "roles": ROLES,
               "facts_start": dict(FACTS), "facts": dict(FACTS), "measured": {}, "fact_lines": [], "held_at_exit": [],
               "late_ms": {"n": len(run.sent), "p50": 0.1, "p99": 0.4, "max": 0.7}, "board_line": BOARD, "hook": None,
               "card": {"rate": 60.0, "lateness": L, "late": ck["late"], "guard": "", "numbers": {}}})
    ck.update(over)
    (tmp / "check.json").write_text(json.dumps(ck), encoding="utf-8")
    (tmp / "keys.jsonl").write_text("\n".join(json.dumps(e) for e in run.sent), encoding="utf-8")
    lines = []
    rows = [(tk, v, ph, ph) for tk, (v, ph) in zip(run.ticks, run.frames)] + [(tk, v, None, "after") for tk, v in run.after]
    for tk, v, phase, mode in rows:
        moved = mode != "after" and abs(v.t - tk) > 1e-9
        t = tk - L if mode == "after" else v.t
        lines.append(json.dumps({"mode": mode, "obs": {"t": t}, "timings": {
            "arrival": tk, "L": round(L, 4) if moved or mode == "after" else None, "age_ms": 0.1, "tick_ms": 20.0,
            "us": {"seen": v.seen, "place": v.place, "x": v.x, "y": v.y, "node": 7, "mp": [v.mp, v.mp_max]},
            "check": {"phase": phase, "attempt": 1} if phase else {}}}))
    (tmp / "ticks.jsonl").write_text("\n".join(lines), encoding="utf-8")
    return tmp


def grade_card(d: dict) -> dict:
    """The simulated style's target has no table of 100 runs: its band laid at M3's table's offsets (0.886 / 0.962
    around 0.9076) for this test alone."""
    sg = d["check"]["style_gaps"]
    want = round(FACTS["us.swing_s"] + sg["gap"] + sg["off"], 4)
    saved = dict(mg.RUN_BAND)
    mg.RUN_BAND[0.75] = {"want": want, "band": (want - 0.0216, want + 0.0544)}
    try:
        return mg.grade(d)
    finally:
        mg.RUN_BAND.clear()
        mg.RUN_BAND.update(saved)


M5_ROWS = ("takeoff", "cast", "held", "run_order", "run_gap", "walk", "air", "hop", "tick", "arrival", "board", "late",
           "nothing_down")


def others_met(res, but) -> None:
    for k in M5_ROWS:
        if k not in but:
            assert res["met"][k], (k, res["rows"].get(k))


def test_a_card_run_meets_every_row_of_m5(card, tmp_path):
    d = mg.read(card_folder(tmp_path / "a", card))
    L = d["check"]["card"]["lateness"]
    assert all(abs(f["t"] - (f["arrival"] - L)) < 1e-9 for f in d["frames"])        # one clock: arrival - L
    res = grade_card(d)
    assert res["card"] and res["L"] == L
    others_met(res, ())
    assert res["passes"] and res["met"]["facing"] is None
    t = res["rows"]["takeoff"]
    assert t["skipped"]["the part `late`'s own (L's)"] == 12 and t["judged"] >= 20 and t["lost_tag"] == []
    assert abs(t["median_off_s"]) <= 0.030 and t["median_bound_s"] == 0.030
    assert abs(t["host_lag_s"] - HOST_LAG) < 1e-6                          # from the run's own `late` record
    assert res["rows"]["held"]["cases"][0]["mp_steps"] == 4
    assert res["rows"]["tick"]["bound_nR2"] == 4.6 and res["rows"]["tick"]["downs"]["n"] > 0
    a = res["rows"]["arrival"]
    assert a["first"]["role"] == "jump" and a["first"]["effect"] and a["after_the_longest_pause"]["effect"]
    assert a["without_effect"] == [] and a["judged"] >= 40
    assert res["rows"]["board"]["still"]["ok"] and res["rows"]["board"]["still"]["modes"] == ["after"]
    assert res["rows"]["back_a_after"]["stream"].startswith("the Motor's own")
    text = mg.md(res)
    assert "Step M5's run" in text and "Every gated row of M5 is met" in text


HOST_LAG = 0.038


def test_a_card_slower_after_the_part_late_misses_the_take_off_median_alone(card, tmp_path):
    d = mg.read(card_folder(tmp_path / "a", card))
    for f in d["frames"]:                                   # the picture 0.045 s later from the list on
        if f["phase"] not in ("settle", "late"):
            f["t"] += 0.045
            f["arrival"] += 0.045
    res = grade_card(d)
    t = res["rows"]["takeoff"]
    assert res["met"]["takeoff"] is False and t["median_off_s"] > 0.030 and t["share"] >= 0.95
    others_met(res, ("takeoff",))


def test_a_lost_tag_on_over_a_tenth_of_the_presses_misses_the_take_off_row(card, tmp_path):
    d = mg.read(card_folder(tmp_path / "a", card))
    t0 = grade_card(d)["rows"]["takeoff"]
    F = mg.Frames(d["frames"])
    late = [j["key"] for j in d["check"]["card"]["late"]["jumps"]]
    later = [dn for dn, _ in mg.presses(d["keys"])[ROLES["jump"]] if all(abs(dn - k) > 0.002 for k in late)]

    def lose(n):
        dd = mg.read(tmp_path / "a")
        for t in later[:n]:
            dd["frames"][int(np.searchsorted(F.t, t, "right"))]["seen"] = False     # the look after the key: lost
        return grade_card(dd)

    few, many = lose(1), lose(int(0.15 * t0["judged"]) + 1)
    assert few["met"]["takeoff"] and 0 < few["rows"]["takeoff"]["lost_share"] <= 0.10
    assert many["met"]["takeoff"] is False and many["rows"]["takeoff"]["lost_share"] > 0.10
    assert many["rows"]["takeoff"]["share"] >= 0.95


def _held(d, res):
    c = res["rows"]["held"]["cases"][0]
    steps = [s[0] for s in mg.Frames(d["frames"]).mp_steps() if c["key_down"] < s[0] <= c["key_up"] + 0.5]
    return c, steps


def _shift_mp(d, t, by):
    for f in d["frames"]:
        if f["t"] >= t and f["mp"] is not None:
            f["mp"] += by


def test_a_fifth_mp_step_of_the_held_key_passes_and_is_shown_three_or_six_miss(card, tmp_path):
    d = mg.read(card_folder(tmp_path / "a", card))
    c, steps = _held(d, grade_card(d))
    assert len(steps) == 4
    swing = FACTS["us.swing_s"]
    up = round(c["key_down"] + 4 * swing - 0.002, 4)        # the race ("Step M4a"): the key let go 2 ms before the
    t5 = steps[-1] + swing                                  # 4th swing's end, and the game began a fifth cast

    def raced():
        dd = mg.read(tmp_path / "a")
        e = next(e for e in dd["keys"] if e["key"] == ROLES["attack"] and not e["down"] and abs(e["t"] - c["key_up"]) < 1e-3)
        e["t"] = up
        return dd

    assert grade_card(raced())["met"]["held"]               # the key-up moved alone: still 4 casts, 4 steps
    five = raced()
    _shift_mp(five, t5, -COST)
    r5 = grade_card(five)
    h = r5["rows"]["held"]["cases"][0]
    assert r5["met"]["held"] and h["mp_steps"] == 5 and h["casts_modelled"] == 4 and abs(h["fifth_step_s"] - t5) < P
    assert "a fifth at" in mg.md(r5)
    six = raced()
    _shift_mp(six, t5, -COST)
    _shift_mp(six, t5 + 0.1, -COST)
    assert grade_card(six)["met"]["held"] is False
    three = mg.read(tmp_path / "a")                         # the fourth step not seen
    _shift_mp(three, steps[3], +COST)
    r3 = grade_card(three)
    assert r3["met"]["held"] is False and r3["rows"]["held"]["cases"][0]["mp_steps"] == 3


def test_a_held_mean_gap_off_the_swing_misses_the_held_row(tmp_path):
    from neuro.config import MotorCheck
    r = CardRun(game=CardGame(swing=0.85), seed=1, check=MotorCheck(only=("held",))).go(120)
    r.after = []
    res = grade_card(mg.read(card_folder(tmp_path / "a", r)))
    assert res["met"]["held"] is False and abs(res["rows"]["held"]["cases"][0]["mean_gap_s"] - 0.85) < 0.05


def test_the_card_runs_gap_is_judged_inside_one_runs_p5_p95(card, tmp_path, monkeypatch):
    d = mg.read(card_folder(tmp_path / "a", card))
    assert mg.RUN_BAND[0.75] == {"want": 0.9076, "band": (0.886, 0.962)}           # M3's table (decision D4)
    res = mg.grade(d)                                       # the simulated style's target: no table for it
    assert res["met"]["run_gap"] is False and "no table" in res["rows"]["run"]["band_why"]
    sg = d["check"]["style_gaps"]
    want = round(FACTS["us.swing_s"] + sg["gap"] + sg["off"], 4)
    monkeypatch.setitem(mg.RUN_BAND, 0.75, {"want": want, "band": (want + 0.1, want + 0.2)})
    res = mg.grade(d)
    assert res["met"]["run_gap"] is False and res["met"]["run_order"]
    others_met(res, ("run_gap",))


def test_keys_at_a_fixed_lag_after_the_arrivals_miss_the_card_tick_row(card, tmp_path):
    ticks = card.ticks
    keys = [{"t": ticks[min(len(ticks) - 1, 40 + 3 * i)] + 0.005, "key": "left", "down": i % 2 == 0}
            for i in range(120)]
    d = mg.read(card_folder(tmp_path / "a", card))
    d["keys"] = keys
    res = grade_card(d)
    assert res["met"]["tick"] is False and res["rows"]["tick"]["R"] > 0.9


def _effect_gone(d, p, F):
    """The picture shows nothing of the press p (arrival_row's dict): we stand still where we were, on the ground."""
    i = F.before(p["t"])
    for f in d["frames"]:
        if p["t"] < f["t"] <= p["t"] + 0.9:
            f.update(x=d["frames"][i]["x"], y=d["frames"][i]["y"], place="stand")


def test_the_runs_first_key_without_its_effect_misses_the_arrival_row(card, tmp_path):
    d = mg.read(card_folder(tmp_path / "a", card))
    first = grade_card(d)["rows"]["arrival"]["first"]
    assert first["t"] == round(min(e["t"] for e in card.sent), 4)                # the part `late`'s first jump
    _effect_gone(d, first, mg.Frames(d["frames"]))
    res = grade_card(d)
    assert res["met"]["arrival"] is False and res["rows"]["arrival"]["first"]["effect"] is False
    others_met(res, ("arrival",))


def test_the_first_key_after_the_longest_pause_without_its_effect_misses_the_arrival_row(card, tmp_path):
    d = mg.read(card_folder(tmp_path / "a", card))
    p = grade_card(d)["rows"]["arrival"]["after_the_longest_pause"]
    _effect_gone(d, p, mg.Frames(d["frames"]))
    res = grade_card(d)
    a = res["rows"]["arrival"]
    assert res["met"]["arrival"] is False and a["after_the_longest_pause"]["effect"] is False
    assert a["two_in_a_row"] == []


def test_two_presses_in_a_row_without_their_effect_miss_the_arrival_row(card, tmp_path):
    d = mg.read(card_folder(tmp_path / "a", card))
    a = grade_card(d)["rows"]["arrival"]
    F = mg.Frames(d["frames"])                              # the part `turns`: four walk taps in a row
    P_ = mg.presses(d["keys"])
    taps = sorted((dn, k) for k in ("left", "right") for dn, up in P_.get(k, [])
                  if d["frames"][F.before(dn)]["phase"] == "turns")
    assert len(taps) == 4
    one = mg.read(tmp_path / "a")
    _effect_gone(one, {"t": taps[1][0]}, F)
    r1 = grade_card(one)
    assert r1["met"]["arrival"] and len(r1["rows"]["arrival"]["without_effect"]) == 1
    two = mg.read(tmp_path / "a")
    for dn, _ in taps[1:3]:
        for f in two["frames"]:                             # (only to the next tap: the second's own effect gone too)
            if dn < f["t"] <= dn + 0.3:
                f.update(x=two["frames"][F.before(dn)]["x"])
    r2 = grade_card(two)
    assert r2["met"]["arrival"] is False and len(r2["rows"]["arrival"]["two_in_a_row"]) == 1
    assert a["ok"]


def test_movement_on_the_last_looks_or_a_key_down_in_the_motors_log_misses_nothing_down(card, tmp_path):
    d = mg.read(card_folder(tmp_path / "a", card))
    for f in d["frames"][-20:]:
        f["x"] += 6.0
    res = grade_card(d)
    assert res["met"]["nothing_down"] is False and res["rows"]["board"]["still"]["moved_px"] >= 6.0
    others_met(res, ("nothing_down",))
    d = mg.read(card_folder(tmp_path / "b", card))
    last_up = max(i for i, e in enumerate(d["keys"]) if not e["down"])
    key = d["keys"][last_up]["key"]
    del d["keys"][last_up]
    res = grade_card(d)
    assert res["met"]["nothing_down"] is False and res["rows"]["board"]["motors_log"]["down_at_its_end"] == [key]


def test_a_jump_key_inside_a_swing_is_not_judged_by_the_arrival_row(card, tmp_path):
    """The chord with the attack key first (M2's decision 4; M5's live run, 76.04 s): the game takes no jump in a
    swing, so the picture owes it no take-off."""
    d = mg.read(card_folder(tmp_path / "a", card))
    F = mg.Frames(d["frames"])
    jk, ak = ROLES["jump"], ROLES["attack"]
    dn = next(t for t, _ in mg.presses(d["keys"])[jk] if F.f[F.before(t)]["phase"] == "jumps")
    d["keys"] += [{"t": dn - 0.04, "key": ak, "down": True}, {"t": dn - 0.02, "key": ak, "down": False}]
    _effect_gone(d, {"t": dn}, F)                           # (the game took no jump, and no cast is seen either)
    a = grade_card(d)["rows"]["arrival"]
    assert all(abs(p["t"] - dn) > 1e-3 for p in a["without_effect"]) and a["not_judged"]
    assert any(abs(p["t"] - (dn - 0.04)) < 1e-3 for p in a["without_effect"])      # (its attack key is judged)


def test_a_run_stopped_in_a_part_is_judged_by_the_motors_log_and_the_last_looks(card, tmp_path):
    d = mg.read(card_folder(tmp_path / "a", card, held_at_end=None, status="stopped: the floor's end"))
    assert grade_card(d)["met"]["nothing_down"]
    d = mg.read(card_folder(tmp_path / "b", card, held_at_end=None, held_at_exit=["left"]))
    assert grade_card(d)["met"]["nothing_down"] is False


@pytest.mark.parametrize("name", ["20261220_123038_card", "20261220_123204_card"])
def test_m4bs_real_card_runs_are_graded(name):
    run = M4B / name
    if not (run / "ticks.jsonl").exists():
        pytest.skip("M4b's runs are in the main folder's runs\\ (not in git)")
    res = mg.grade(mg.read(run))
    assert res["card"] and set(res["not_played"]) >= {"held", "run_order", "run_gap", "cast"}
    for k in ("takeoff", "walk", "air", "hop", "tick", "arrival", "board", "late", "nothing_down"):
        assert res["met"][k], (k, res["rows"][k])
    t = res["rows"]["takeoff"]
    assert t["skipped"]["the part `late`'s own (L's)"] == 12 and abs(t["median_off_s"]) <= 0.030
    assert res["passes"]


def test_the_cast_model_is_the_games_rule():
    casts, inside = mg.cast_model([(0.0, 0.1), (0.3, 0.4), (1.0, 2.7), (2.8, 2.9)], 0.75, True)
    assert [round(t, 2) for t, _, _ in casts] == [0.0, 1.0, 1.75, 2.5]     # the held press casts at each swing's end
    assert [by for _, _, by in casts] == [True, True, False, False]
    assert inside == [1, 3]
    assert len(mg.cast_model([(1.0, 2.7)], 0.75, False)[0]) == 1           # a profile whose key does not hold
    # a press the log never lets go of is held to the run's end, not forever (it once grew a test to 87 GB)
    assert len(mg.cast_model([(1.0, None)], 0.75, True, end=4.0)[0]) == 4     # 1.0, 1.75, 2.5, 3.25
    assert len(mg.cast_model([(1.0, None)], 0.75, True)[0]) == 1


def test_the_real_style_on_jenkinsjob2s_facts_plays_the_list_and_is_graded(tmp_path):
    """The style file in git and the character file in git, the facts calculated from it (no bank, no game): the
    list is played whole, nothing refused, and the rows that do not hang on one run's draws are met."""
    from neuro import profile
    from neuro.config import Config
    from neuro.motor import gestures as G
    from neuro.runtime.motor_check import FACTS as NAMES
    from neuro.runtime.motor_check import cast_cost
    from neuro.track import facts as registry
    root = Path(__file__).resolve().parents[1]
    prof = profile.load("JenkinsJob2")
    f = registry.base(Config())
    registry.add_profile(f, prof)
    roles = G.roles_of(prof)
    skill, cost = cast_cost(prof, roles["attack"])
    assert (skill.name, cost, skill.hold) == ("Lucky Seven", 8, True)
    style = json.loads((root / "styles" / "yoav-thief-m2fit.json").read_text(encoding="utf-8"))
    # Perion Street Corner's long floor: level for 890 px in its middle
    run = Run(Game(x=100.0, left=-445.0, right=445.0, floor=(-1373.0, 2543.0), walk=f.get("us.walk_speed"),
                   swing=f.get("us.swing_s")), seed=1, facts=f, style=style, roles=roles, cost=cost).go()
    rec = run.script.record()
    assert run.script.status == "ok" and not any(g["refused"] for g in rec["gestures"]) and rec["missed"] == []
    sg = rec["style_gaps"]
    assert sg["n"] >= 30 and sg["tiers"] == [0.75]                    # JenkinsJob2's own tier, enough instances
    assert abs(f.get("us.swing_s") + sg["gap"] + sg["off"] - 0.91) < 0.01      # the plan's 0.75 + 0.094 + 0.067
    facts = {n: f.get(n) for n in NAMES}
    res = mg.grade(mg.read(folder(tmp_path / "a", run, facts=facts, facts_start=facts, roles=roles)))
    for row in ("takeoff", "cast", "held", "walk", "air", "hop", "board", "late", "nothing_down", "back_hop",
                "back_floor", "back_a_after", "back_confirmed"):
        assert res["met"][row], (row, res["rows"][row])
    assert not res["rows"]["run"]["jump_down_before_the_swings_end"]
    walking = [x["walking"] for x in res["rows"]["back_side"]]
    assert walking == ([False] * 3 + [True] * 3) * 2        # the real style holds both contexts: none refused
