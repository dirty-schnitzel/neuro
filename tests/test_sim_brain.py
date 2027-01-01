"""The bot plays in the simulator (neuro/sim/players/brain.py, record.py, run.py; PLAN-simulator step 3)."""
import dataclasses
import functools
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from sim_bot import two_marks
from neuro.brain.utility.where import FACTS_S
from neuro.sim import run as RUN
from neuro.sim.events import row
from neuro.sim.look import Eye
from neuro.sim.players.brain import BUILT_S, TICK_S, Brain, Tables, Wrong
from neuro.sim.players.record import Record
from neuro.sim.run import MARK, Run
from neuro.sim.settings import Character, Drops, Player, Settings
from neuro.sim.world import World

REPO = Path(__file__).resolve().parents[1]
sys.path.append(str(REPO / "tools" / "brain"))
import sim_exam as EX  # noqa: E402

HG2, LINE1, ANT4 = 10001011, 10003061, 10005063
BEEPERZ = "recorded/Beeperz-2026-12-22"


def settings(map_id=HG2, profile="Neuralz", buffs=(), options=None, **kw) -> Settings:
    return Settings(map_id, Character(profile, buffs=list(buffs)), player=Player("brain", options or {}), **kw)


@functools.lru_cache(None)
def roam(map_id, seconds=150.0, seed=1):
    return Run(settings(map_id, seed=seed)).run(seconds)


@functools.lru_cache(None)
def marked(map_id, seconds=100.0, seed=1):
    m = sorted(two_marks(map_id))
    return Run(settings(map_id, options={"marks": m}, seed=seed, drops=Drops(30.0, m))).run(seconds)


# ---- it hunts ---------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("map_id", [HG2, LINE1])
def test_it_hunts_on_several_floors_and_is_never_stuck(map_id):
    r = roam(map_id).floors()
    assert len(r["grounds"]) >= 3 and r["stuck"] == 0 and r["stop"] is None and r["fell"] is None and r["late_stop"] is None
    assert r["go"].get("seen", 0) >= 3 and r["wrong_n"] == 0


@pytest.mark.parametrize("map_id", [HG2, LINE1])
def test_with_two_floors_marked_it_goes_to_no_other_and_comes_home_after_a_drop(map_id):
    """(Until a run comes home, twelve at most: in two of three every drop comes down on the other marked floor.)"""
    home = 0
    for seed in range(1, 13):
        r = marked(map_id, seed=seed).floors()
        assert r["stuck"] == 0 and r["wrong_n"] == 0 and r["late_home"] == [], seed
        home += r["drops"] >= 1 and any(x[1] is not None for x in r["away"])
        if home:
            break
    assert home


class Older:
    """`of` as its reader finds it, but for the parts it has not (the brain of a hunt of before they were there: exam.py)."""

    def __init__(self, of, *without, **other):
        self.__dict__ |= {"_of": of, "_without": without, **other}

    def __getattr__(self, name):
        if name in self._without:
            raise AttributeError(f"{type(self._of).__name__!r} object has no attribute {name!r}")
        return getattr(self._of, name)


def test_the_record_of_a_brain_that_cannot_tell_the_way_home_says_so_and_nothing_else_of_it_changes(monkeypatch):
    m, of = sorted(two_marks(HG2)), Record.of
    s = settings(options={"marks": m}, drops=Drops(15.0, m))
    seed = next(i for i in range(1, 13) if Run(dataclasses.replace(s, seed=i)).run(40.0).floors()["away"])
    now = Run(dataclasses.replace(s, seed=seed)).run(40.0)

    def older(self, player):
        of(self, player)
        c = self.b.combat
        self.b = Older(self.b, combat=Older(c, where=Older(c.where, "ways")))
    monkeypatch.setattr(Record, "of", older)
    then = Run(dataclasses.replace(s, seed=seed)).run(40.0)
    a, b = now.floors(), then.floors()
    assert now.digest() == then.digest() and all(isinstance(x[3], float) for x in a["away"]) and a["late_home"] == []
    assert b["away"] == [[*x[:3], None] for x in a["away"]] and b["late_home"] is None                   # not known: neither a number nor "never late"
    assert {k: v for k, v in b.items() if k not in ("away", "late_home", "ms")} == {k: v for k, v in a.items() if k not in ("away", "late_home", "ms")}


def test_no_key_is_left_down_at_the_runs_end():
    r = Run(settings(seed=4)).run(20.0)
    r.player.motor.keys.at(r.wt, "space", False)
    r.player._keys(r.wt + 0.01)
    n = r.player.look.n
    assert "attack" in r.world.down and r.let_go() == [] and not r.motor.held()
    assert r.player.look.n == n and r.wt == pytest.approx(20.5, abs=0.05)
    r.close()


def test_the_record_agrees_with_what_the_world_told():
    r = roam(HG2)
    ev = {w: [e for e in r.world.events if e.what == w] for w in ("kill", "cast", "target", "touch", "landing")}
    assert r.kills == len(ev["kill"]) == sum(r.floors()["grounds"].values()) and len(r.casts) == len(ev["cast"]) and len(r.touches) == len(ev["touch"])
    assert r.hits_taken == sum(e.hit for e in ev["touch"]) and sum(c["target"] is not None for c in r.casts) == len(ev["target"])
    assert sum(x for _, x in r.exp_steps) == r.world.exp and all(0.4399 <= t - max(c["t"] for c in r.casts if c["target"] == e.mob and c["t"] < e.t) <= 0.6601
                                                                 for (t, _), e in zip(r.exp_steps, ev["kill"]))
    assert len(r.landings) == sum(e.node is not None for e in ev["landing"]) and all(x["what"] in ("jump_shot", "jump", "back_shot", "hit", "ground_shot", "held_shot", "hold", None) for x in r.landings)


def test_a_jump_key_just_before_a_landing_is_early_by_as_much_also_when_a_cast_follows_at_once():
    """(Until step 11 the next look measured it, when the cast's swing had begun: 0.6 s early.)"""
    from types import SimpleNamespace as NS
    from neuro.sim import events as E
    r = Run(settings(seed=1)).record
    first = {"t": 10.0, "role": "jump", "free": False, "swing": False, "by": 0.0, "knocked": False}
    r._early, r.w = [first], NS(swing_until=9.0, free=lambda: False)
    r.event(E.Landing(10.03, 16, 0.0, 0.0, "jump"))
    r.w.swing_until = 10.65                                                     # the cast 4 ms after it
    r._freed()
    assert first["by"] == pytest.approx(0.03) and not r._early


# ---- the same seed, the same run --------------------------------------------------------------------------------------------
def digest(r) -> str:
    return hashlib.sha256(json.dumps([[row(e) for e in r.world.events], [(e["t"], e["role"], e["down"]) for e in r.sent]]).encode()).hexdigest()


@pytest.mark.parametrize("case", [dict(map_id=HG2, seed=6), dict(map_id=ANT4, profile=BEEPERZ, options={"buffs": True}, seed=6)])
def test_the_same_seed_gives_the_same_run_also_in_another_process(case):
    first = digest(Run(settings(**case)).run(40.0))
    assert digest(Run(settings(**case)).run(40.0)) == first != digest(Run(settings(**{**case, "seed": 7})).run(40.0))
    code = f"import sys; sys.path.insert(0, 'tests'); import test_sim_brain as T; print(T.digest(T.Run(T.settings(**{case!r})).run(40.0)))"
    p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO, env={**os.environ, "PYTHONHASHSEED": "7"})
    assert p.stdout.split()[-1:] == [first], p.stderr


def test_a_run_watched_in_a_windows_steps_is_the_same_run():
    """`to(t)`, at any beat, with the state read between: the run nobody watches."""
    s, seconds = settings(seed=6), 40.0
    r, q = Run(s).run(seconds), Run(s)
    t, i = 0.0, 0
    while t < seconds - 0.2:
        t, i = t + (0.0167, 0.004, 0.267, 0.0333)[i // 97 % 4], i + 1
        q.player.to(t)
        q.world.state()
        assert q.wt == pytest.approx(t, abs=1e-6) or q.wt > t
    q.run(seconds)
    assert digest(q) == digest(r)


# ---- his hand ---------------------------------------------------------------------------------------------------------------
def test_the_motor_is_asked_for_our_keys_when_a_picture_arrives_as_in_a_live_hunt():
    """card/hunt.py calls `motor.tick` before the picture is read. The Motor measures its own time there (`tick_own`) and takes it off every reaction: with the 27 ms of the look's work in it the hand
    was 25 ms too quick (live, from the look to a shot's first key 0.205 / 0.211 / 0.212 s at the median on three maps)."""
    p = Brain(Eye(World(settings(seed=4))), 4)
    asked, tick = [], p.motor.tick
    p.motor.tick = lambda t: asked.append((p.now, p.look.L)) or tick(t)
    for _ in range(300):
        p.step()
    assert [round(a - n / 30, 6) for n, (a, _) in enumerate(asked)] == [TICK_S] * 300 and 0.0 < p.motor.tick_own < 0.002


# ---- the facts a tracker measures -------------------------------------------------------------------------------------------
def test_the_casts_a_kill_are_a_fact_from_the_third_kill_of_a_kind_on():
    from neuro.track.measure import casts_a_kill
    p = Brain(Eye(World(settings(seed=9))), 9)
    ev, done, at, few = p.cfg.events, {}, 0, 0
    while p.n < 1800:
        p.step()
        for e in p.w.events[at:]:
            if e.what == "kill":
                done.setdefault(e.kind, []).append(e.casts)
        at = len(p.w.events)
        for kind, v in done.items():
            assert p.reg.get(f"hits.{kind}.Lucky Seven") == (casts_a_kill(v, ev.hits_rank, ev.hits_window) if len(v) >= 3 else None)
            few += len(v) < 3
    assert any(len(v) >= 3 for v in done.values()) and few


def test_the_two_lags_are_measured_in_a_run_as_in_a_hunt():
    """track/measure.py's own code on what the bot is told: the start values until the fifth case, then the run's own (four live hunts: 0.038 to 0.042 and 0.128 to 0.144 s), moved with the lateness L."""
    p = Brain(Eye(World(settings(seed=4))), 4)
    assert (p.reg["us.takeoff_lag_s"], p.reg["us.cast_lag_s"]) == (0.045, 0.15) and p.reg.fact("us.cast_lag_s").n is None
    while p.n < 1800:
        p.step()
    up, cast = p.reg.fact("us.takeoff_lag_s"), p.reg.fact("us.cast_lag_s")
    assert p.measured.of.takeoff.n >= 20 and p.measured.of.cast_lag.n >= 20 and up.n >= 5 and cast.n >= 5 and 0.030 < up.value < 0.050 and 0.115 < cast.value < 0.160
    lag, L = p.measured.of.cast_lag.value(), p.look.L
    p.measured.moved(L + 0.020)
    assert p.reg["us.cast_lag_s"] == p.measured.of.cast_lag.value() == pytest.approx(lag - 0.020, abs=0.001) and p.measured.L == L + 0.020


def test_a_buff_of_ours_makes_us_faster_in_the_brains_book_until_it_is_over():
    p = Brain(Eye(World(settings(LINE1, BEEPERZ, options={"buffs": True}))), 3, {"buffs": True})
    speeds, slow = [], p.reg["us.walk_speed"]
    while p.n < 900:
        p.step()
        begun = [e for e in p.w.events if e.what == "buff" and e.name == "Haste"]
        speeds.append((bool(begun), p.reg["us.walk_speed"] > slow, p.w.now.walk == pytest.approx(p.reg["us.walk_speed"])))
        if begun:
            act = next(e for e in p.w.events if e.what == "act" and e.name == "Haste")
            assert p.buffs.until["Haste"] == pytest.approx(begun[0].until) and act.t < begun[0].t
    assert {(a, b) for a, b, _ in speeds} == {(False, False), (True, True)} and all(c for *_, c in speeds)
    p.buffs.until["Haste"] = p.n / p.fps                                        # (its end, now)
    p.step()
    assert p.reg["us.walk_speed"] == slow


def test_a_buff_that_was_begun_and_never_came_is_asked_again_and_told():
    """docs/game_rules.md I: a hit after the key leaves him no more HP than it costs. The bot's book has no such buff, the record no such cast, and he asks again."""
    r = Run(settings(LINE1, BEEPERZ, options={"buffs": True}, seed=3))
    w, name = r.world, "Claw Booster"
    acts, came = (lambda: [e for e in w.events if e.what == "act" and e.name == name]), (lambda: [e for e in w.events if e.what == "buff" and e.name == name])
    while not acts():
        r.step()
    assert not came()
    had, w.hp = w.hp, w.sheet.buffs[name].hp
    r.run(r.seconds + 0.4)
    assert not came() and name not in r.player.buffs.until and w.hp == w.sheet.buffs[name].hp and r.stop is None
    w.hp = had
    r.run(20.0)
    q = r.report()["buffs"]
    assert len(acts()) == 2 and len(came()) == 1 and r.player.buffs.until[name] == pytest.approx(came()[0].until)
    assert q["up"][name]["casts"] == 1 and q["asked"] == 3 and q["unconfirmed"] == 1 and r.stop is None and r.died is None
    r.close()


def test_the_new_links_of_a_buff_come_1_5_s_of_the_runs_time_later_on_any_pc():
    """In a hunt a child process builds them while the old ones serve on (nav/links.py Nets), and they are there when that PC is done: two runs of one seed parted so."""
    from neuro.nav.links import Nets
    p = Brain(Eye(World(settings(LINE1, BEEPERZ, options={"buffs": True}))), 3, {"buffs": True})
    nets, slow, at = p.brain.combat.where.ways.nets, p.reg["us.walk_speed"], {}
    assert isinstance(nets, Nets) and nets.now.net.motion.walk == slow
    while p.n < 900:
        p.step()
        t = (p.n - 1) / p.fps
        if p.reg["us.walk_speed"] > slow:
            at.setdefault("the fact", t)
        if nets.now.net.motion.walk > slow:
            at.setdefault("the links", t)
    assert set(at) == {"the fact", "the links"}
    assert BUILT_S <= at["the links"] - at["the fact"] <= BUILT_S + 2 * FACTS_S + 2 / 30 and nets._thread is None       # (the brain asks once in FACTS_S)
    p.buffs.until["Haste"] = p.n / p.fps                                        # (over: the first ones are still there)
    for _ in range(round(FACTS_S * 30) + 2):
        p.step()
    assert nets.now.net.motion.walk == slow
    p.brain.combat.where.ways.recut()                                           # (another reach: new places, and tables on the run's clock again)
    assert p.brain.combat.where.ways.nets is not nets and isinstance(p.brain.combat.where.ways.nets, Tables)


# ---- the options ------------------------------------------------------------------------------------------------------------
def test_an_option_nobody_knows_is_refused_by_name():
    w = World(settings())
    with pytest.raises(Wrong, match="player.options.roams"):
        Brain(Eye(w), 1, {"roams": True})
    for bad in ("utility.no_such", "nothing", "no_part.x"):
        with pytest.raises(Wrong, match=bad):
            Brain(Eye(w), 1, {"tune": {bad: 1}})
    for name in (None, "tape"):
        s = settings()
        s.player.name = name
        with pytest.raises(RUN.Unknown, match="player.name"):
            Run(s)


def test_the_options_reach_the_brain():
    p = Brain(Eye(World(settings())), 1, {"marks": [16, 58], "likeness": 0.5, "rests": True, "trust": False, "humanize": False, "fps": 20.0, "tune": {"utility.walk_on": False}})
    assert p.brain.combat.where.home(16) and not p.brain.combat.where.home(63) and p.brain.likeness == 0.5 and p.cfg.utility.rest and p.brain.rest is not None
    assert not p.cfg.utility.walk_on and not p.brain.combat.trust and p.door.hz.jitter == 0.0 and p.motor.period == 0.05 and p.look.fps == 20.0
    q = Brain(Eye(World(settings())), 1)
    assert q.cfg.utility.walk_on and not q.cfg.utility.rest and q.brain.likeness == 1.0 and q.brain.combat.where.home(63)


# ---- an end -----------------------------------------------------------------------------------------------------------------
def test_the_lateness_stop_ends_the_run_as_a_live_hunt_and_says_why():
    """card/hunt.py: two jump keys in a row with no take-off and no hit; every key up, and the brain does not see that look."""
    r = Run(settings(seed=4)).run(10.0)
    n, seen, was = r.player.n, [], r.brain.step
    r.brain.step = lambda t, *a: seen.append(t) or was(t, *a)
    late = r.player.look.late
    late.look = lambda *a: "stopped: two jump keys in a row showed no take-off"
    r.run(30.0)
    assert r.player.n == n + 1 and not seen and r.stop == r.late_stop[1] == "stopped: two jump keys in a row showed no take-off" and r.seconds < 10.1
    r.let_go()
    assert not r.world.down


def test_when_the_brain_stops_every_key_is_let_go_and_the_run_is_over():
    r = Run(settings(seed=4)).run(10.0)
    r.world.hp, n = 0, r.player.n
    r.run(30.0)
    assert r.stop == "we died" and r.player.n < n + 20 and not r.world.down and r.seconds < 11.0
    r = Run(settings(seed=4))
    r.world.potions["mp"] = 0
    r.world.mp = 5
    r.run(10.0)
    assert "no MP potion is left" in r.stop and r.floors()["stop"] == r.stop == r.report()["stop"]


def test_a_fall_out_of_the_map_ends_the_run_and_is_said():
    r = Run(settings(seed=4)).run(3.0)
    from neuro.nav.body import AIR
    r.world.body.put(AIR, r.world.map.graph.bounds["left"] - 9000.0, 4900.0, 0.0, 600.0)
    r.world._copy = None
    r.run(9.0)
    assert "fell out of the map" in r.fell and r.seconds < 4.5 and r.floors()["fell"] == r.fell


# ---- the folder -------------------------------------------------------------------------------------------------------------
@functools.lru_cache(None)
def filmed():
    r = Run(settings(seed=1, fill=13))
    r.film = []
    return r.run(70.0)


def test_a_run_is_saved_as_a_hunts_folder_and_read_as_one(tmp_path):
    w = filmed()
    r = EX.hunt(w.save(tmp_path / "hunt"))
    assert r["minutes"] == pytest.approx(70 / 60, abs=0.02) and r["s left out"] == 0.0
    assert r["kills a minute"] * r["minutes"] == pytest.approx(w.kills, abs=2)          # (two deaths in one look are one step; the last is still to come)
    assert r["casts a kill"] * w.kills == pytest.approx(len(w.casts), rel=0.12)
    assert set(EX.KEYS) <= set(r) and r["stuck"] == 0 and r["cases"] >= 1 and r["moves"] >= 3
    ticks = [json.loads(x) for x in open(tmp_path / "hunt" / "ticks.jsonl", encoding="utf-8")]
    last = max(t for t, _ in w.exp_steps if t <= ticks[-1]["obs"]["t"])
    assert len(ticks) == 2100 and ticks[-1]["obs"]["exp_points"] == sum(x for t, x in w.exp_steps if t <= last)
    keys = [json.loads(x) for x in open(tmp_path / "hunt" / "keys.jsonl", encoding="utf-8")]
    assert [(k["key"], k["down"]) for k in keys] == [(e["key"], e["down"]) for e in w.sent] and {"space", "shift", "left"} <= {k["key"] for k in keys}


def test_sim_exams_own_writer_makes_the_same_of_it(tmp_path):
    w = filmed()
    a = EX.hunt(w.save(tmp_path / "a"))
    for x in w.film:
        x["obs"]["exp_points"] = 0
    assert EX.hunt(EX.write(w, tmp_path / "b")) == a


def test_the_folder_says_it_is_simulated_and_holds_the_whole_run(tmp_path):
    s = settings(seed=5, options={"tune": {"utility.walk_on": False}})
    s.mobs.every.speed = 1.2
    r = Run(s)
    r.film = []
    r.run(15.0).save(tmp_path / "x")
    mark = json.loads((tmp_path / "x" / MARK).read_text(encoding="utf-8"))
    assert mark["simulated"] is True and mark["changed"] == ["mobs.speed x 1.2"] and len(mark["engine"]) >= 40 and "Nimble Body" in mark["marks"][0]
    first = (tmp_path / "x" / "log.txt").read_text(encoding="utf-8").splitlines()[0]
    assert "SIMULATED, not the game" in first and "mobs.speed x 1.2" in first
    q = Settings.load(tmp_path / "x" / "settings.json")
    assert q.engine == mark["engine"] and digest(Run(q).run(15.0)) == digest(r)


def test_a_run_nobody_filmed_cannot_be_saved(tmp_path):
    with pytest.raises(ValueError, match="film"):
        Run(settings()).run(1.0).save(tmp_path / "x")
    assert not (tmp_path / "x").exists()


# ---- what is read of a run ---------------------------------------------------------------------------------------
def test_it_offers_what_its_users_read():
    """The names of simulator-plan/u/surface.json that two of them or more read, but for the ones that reach into the old world (_land, _mobs_step, _move, _world, sim)."""
    r = roam(HG2)
    for name in ("run", "film", "reg", "floors", "mobs", "report", "seconds", "body", "brain", "casts", "graph", "hits_taken", "kills", "let_go", "sent", "wt", "cap", "fell", "hp", "hp_max",
                 "lines", "motor", "node", "picture", "stop", "touches", "exp_steps", "events_log", "died", "late_stop", "L", "cfg", "landings", "firsts", "mp", "mp_max"):
        assert hasattr(r, name), name
    assert r.graph.map_id == HG2 and r.brain.combat is not None and r.cap == 15 and r.seconds == 150.0 and 0 < r.hp <= r.hp_max
    m = r.mobs[0]
    assert {"id", "kind", "x", "y", "node", "state", "hits", "left", "body"} <= set(m) and m["hits"] >= m["left"]
    assert abs(r.body.x - r.world.us().x) < 1e-9 and r.report()["rhythm"]["all"]["n"] >= 1 and r.picture()[0][2] - r.picture()[0][0] == 1366.0


# ---- what it can never do ---------------------------------------------------------------------------------------------------
SENDERS = ("neuro.keyboard", "neuro.leonardo", "neuro.forward", "neuro.card.hands", "neuro.card.keys", "neuro.card.hunt", "neuro.card.record", "neuro.card.live", "neuro.card.view",
           "neuro.runtime.hunt_utility", "neuro.runtime.window", "neuro.runtime.runner", "neuro.capture", "neuro.dash", "serial", "keyboard",
           "pynput", "pyautogui")


def loaded(code: str) -> set:
    r = subprocess.run([sys.executable, "-c", code + "\nimport sys\nprint('LOADED', *sys.modules)"], capture_output=True, text=True, cwd=REPO)
    assert r.returncode == 0, r.stderr
    return set(r.stdout.split("LOADED")[-1].split())


def test_a_run_loads_nothing_that_can_press_a_key_and_nothing_of_a_picture(tmp_path):
    """In a process of its own, played, judged and saved."""
    got = loaded(f"""
from neuro.sim.run import Run
from neuro.sim.settings import Character, Player, Settings
r = Run(Settings(10003061, Character("Beeperz"), player=Player("brain", {{"buffs": True, "rests": True}})))
r.film = []
r.run(8.0).floors(), r.report(), r.save(r"{tmp_path / 'x'}"), r.let_go(), r.close()
assert len(r.sent) > 5
""")
    assert "neuro.motor.motor" in got and "neuro.brain.utility" in got
    assert not [m for m in got if any(m == k or m.startswith(k + ".") for k in SENDERS)]
    assert not {"cv2", "torch", "PySide6", "dxcam", "mss"} & got and not [m for m in got if m.startswith(("neuro.sim.draw", "neuro.sim.app", "neuro.perception"))]
    assert {m for m in got if m.startswith(("neuro.card", "neuro.runtime"))} == {"neuro.card", "neuro.card.lateness", "neuro.runtime", "neuro.runtime.door"}


def test_the_motors_keys_go_into_the_simulated_world_alone():
    p = Brain(Eye(World(settings())), 1)
    assert p.motor.keys.send == p._send and p.motor.link is None and p.motor.keys._thread is None and p.motor.keys.repeat is None
    n = len(p.w.log.ev)
    p.motor.keys.at(0.0, "right", False)
    p._keys(0.01)
    assert len(p.w.log.ev) == n + 1 and p.w.down == {"right"}


def test_the_door_is_the_live_hunts_own():
    from neuro.runtime import door, hunt_utility
    from neuro.sim.players import brain
    assert brain.Door is door.Door is hunt_utility.Door and brain.Expected is door.Expected is hunt_utility.Expected and hunt_utility.Hands is door.Hands


def test_a_death_is_counted_and_ends_the_run():
    """The user, 2026-12-26."""
    from neuro.sim.run import Run
    from neuro.sim.settings import Factors, Mobs
    r = Run(Settings(10005063, Character("recorded/Beeperz-2026-12-22", {"potions": {"hp": ["Meat", 0]}}), mobs=Mobs(Factors(damage=20.0)), seed=1, player=Player("brain", {})))
    r.run(120.0)
    r.close()
    assert r.died is not None and r.stop is None
    assert r.died <= r.seconds <= r.died + 0.1 and sum(e.what == "death" for e in r.world.events) == 1
