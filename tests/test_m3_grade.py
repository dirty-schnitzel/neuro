"""tools/brain/m3_grade.py (PLAN-motor step M3's gate): a simulated motor-check run written as a run folder, then
each fault of the game or of the path must fail its own row (no board, no game)."""
import importlib.util
import json
from pathlib import Path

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
    assert res["met"]["facing"] is None                     # the user's eye
    assert all(v for k, v in res["met"].items() if k != "facing"), res["met"]
    assert res["passes"]
    R = res["rows"]
    assert R["takeoff"]["judged"] == 24 and R["takeoff"]["passed"] == 24
    assert 0.045 <= R["takeoff"]["median_lag_s"] <= 0.045 + P + 0.006      # the game's lag + a frame's age
    assert R["cast"]["judged"] == 12 + 3 + 1 and R["cast"]["passed"] == 16
    assert R["held"]["cases"][0]["mp_steps"] == 4
    assert abs(R["air"]["value"] - FACTS["us.air_s"]) < 0.005              # the parabola, not the frames' steps
    assert abs(R["hop"]["value"] / FACTS["us.hop_px"] - 1) < 0.03 and len(R["hop"]["hops"]) == 6
    assert abs(R["walk"]["value"] - 150.0) < 1.5
    assert len(R["facing"]) == 16 and all(x["asked"] == x["believed"] for x in R["facing"])
    assert "Every gated row is met" in mg.md(res)


def test_two_jump_presses_the_game_ignores_miss_the_takeoff_row(tmp_path):
    g = Game()
    g.deaf_jumps = {9, 15}
    res = graded(tmp_path / "a", Run(g).go())
    assert res["met"]["takeoff"] is False and res["rows"]["takeoff"]["passed"] == res["rows"]["takeoff"]["judged"] - 2
    assert not res["passes"] and "MISSED: takeoff" in mg.md(res)


def test_a_cast_without_its_mp_step_misses_the_cast_row(tmp_path):
    g = Game()
    g.deaf_casts = {5}
    res = graded(tmp_path / "a", Run(g).go())
    assert res["met"]["cast"] is False and len(res["rows"]["cast"]["failed"]) == 1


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


def test_the_cast_model_is_the_games_rule():
    casts, inside = mg.cast_model([(0.0, 0.1), (0.3, 0.4), (1.0, 2.7), (2.8, 2.9)], 0.75, True)
    assert [round(t, 2) for t, _, _ in casts] == [0.0, 1.0, 1.75, 2.5]     # the held press casts at each swing's end
    assert [by for _, _, by in casts] == [True, True, False, False]
    assert inside == [1, 3]
    assert len(mg.cast_model([(1.0, 2.7)], 0.75, False)[0]) == 1           # a profile whose key does not hold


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
    for row in ("takeoff", "cast", "held", "walk", "air", "hop", "board", "late", "nothing_down"):
        assert res["met"][row], (row, res["rows"][row])
    assert not res["rows"]["run"]["jump_down_before_the_swings_end"]
