"""`python -m neuro motor-check` (neuro/runtime/motor_check.py; PLAN-motor step M3): its scripted run on the real
Motor, a made-up style, a fake clock and a small simulated game - no thread, no board, no game, no recording."""
import statistics

import pytest

from neuro.config import Humanize, MotorCheck
from neuro.humanize import Humanizer
from neuro.motor import gestures as G
from neuro.motor.library import Library
from neuro.motor.motor import INF, Motor
from neuro.runtime.motor_check import Script, View
from test_motor_gestures import ROLES, make_style

P = 1 / 30
GRAVITY, V0 = 1947.0, 548.5                 # the measured jump (PLAN-motor part 7): 0.5634 s in the air
FACTS = {"us.swing_s": 0.75, "us.air_s": 2 * V0 / GRAVITY, "us.takeoff_lag_s": 0.045, "us.cast_lag_s": 0.15,
         "us.walk_speed": 150.0, "us.hop_px": 150.0 * 2 * V0 / GRAVITY}
COST = 8


class Game:
    """What the game does with our keys, as the rules have it (rules/brain.md; PLAN-motor E4): a jump key-down while
    standing with no swing running takes off `lag` later; an attack key-down with no swing running casts (the MP
    step `cast_lag` later) and a held attack key casts again at each swing's end; a walk key moves us at the walk
    speed, in the air at the take-off's speed; a walk key-down outside a swing turns us."""

    def __init__(self, x=0.0, left=-2000.0, right=2000.0, mp=400, mp_max=400, walk=150.0, swing=0.75, lag=0.045,
                 cast_lag=0.15, potions=True, potion=100, floor=(None, None)):
        """`left`, `right`: the ends of the level stretch we stand on; `floor`: the whole floor's (None: the same)."""
        self.x, self.left, self.right, self.walk, self.swing, self.lag, self.cast_lag = x, left, right, walk, swing, lag, cast_lag
        self.floor = floor
        self.mp, self.mp_max, self.potions, self.potion = mp, mp_max, potions, potion
        self.t = 0.0
        self.down: set = set()
        self.swing_until = self.air_from = -INF
        self.takeoff_at = None              # a take-off to come
        self.vx_air = 0.0
        self.facing = "right"
        self.steps: list = []               # (when, the MP step) to come
        self.casts: list = []
        self.takeoffs: list = []
        self.shots: list = []               # (when, the way the star flew)
        self.deaf_jumps: set = set()        # the jump presses (by count) the game ignores: a test's fault
        self.deaf_casts: set = set()        # the casts (by count) whose MP step never shows
        self.n_jumps = self.n_casts = 0
        self.unseen = (INF, INF)

    def _vx(self) -> float:
        one = ("left" in self.down) != ("right" in self.down)
        return 0.0 if not one else (self.walk if "right" in self.down else -self.walk)

    def height(self, t=None) -> float:
        tau = (self.t if t is None else t) - self.air_from
        return max(0.0, V0 * tau - GRAVITY * tau * tau / 2) if tau > 0 else 0.0

    def _cast(self, t) -> None:
        self.n_casts += 1
        self.swing_until = t + self.swing
        self.shots.append((t, self.facing))
        if self.mp - sum(-d for _, d in self.steps if d < 0) >= COST:
            self.casts.append(t)
            if self.n_casts not in self.deaf_casts:
                self.steps.append((t + self.cast_lag, -COST))

    def advance(self, t: float) -> None:
        """The world up to `t` (no key event in between)."""
        while True:
            nxt = min([x for x in (self.takeoff_at, self.swing_until if "attack" in self.down else None,
                                   self.air_from + 2 * V0 / GRAVITY if self.air_from > -INF else None)
                       if x is not None and self.t < x <= t] + [t])
            dt = nxt - self.t
            self.x += (self.vx_air if self.height(self.t + dt / 2) > 0 else
                       0.0 if self.t + dt / 2 < self.swing_until else self._vx()) * dt
            self.t = nxt
            if self.takeoff_at is not None and nxt >= self.takeoff_at:
                self.takeoff_at, self.air_from, self.vx_air = None, nxt, self._vx()
                self.takeoffs.append(nxt)
            if self.air_from > -INF and nxt >= self.air_from + 2 * V0 / GRAVITY:
                self.air_from = -INF
            if "attack" in self.down and nxt >= self.swing_until > -INF and nxt == self.swing_until:
                self._cast(nxt)
            for s in [s for s in self.steps if s[0] <= nxt]:
                self.steps.remove(s)
                self.mp = min(self.mp_max, self.mp + s[1])
            if nxt >= t:
                return

    def key(self, t: float, role: str, down: bool) -> None:
        self.advance(t)
        (self.down.add if down else self.down.discard)(role)
        if not down:
            return
        standing = self.height() <= 0 and self.takeoff_at is None
        if role == "jump":
            self.n_jumps += 1
            if standing and t >= self.swing_until and self.n_jumps not in self.deaf_jumps:
                self.takeoff_at = t + self.lag
        elif role == "attack" and t >= self.swing_until:
            self._cast(t)
        elif role in ("left", "right") and t >= self.swing_until:
            self.facing = role
        elif role == "mp" and self.potions:
            self.steps.append((t + 0.45, self.potion))

    def view(self, t: float) -> View:
        self.advance(t)
        if self.unseen[0] <= t < self.unseen[1]:
            return View(t, mp=self.mp, mp_max=self.mp_max, mp_potions=self.potions)
        air = self.height() > 3.0
        return View(t, True, "air" if air else "stand", self.x, 1000.0 - self.height(), self.left, self.right,
                    self.mp, self.mp_max, self.potions, *self.floor)


class Run:
    """The script on the real Motor, a fake clock and the simulated game, a tick every 1 / 30 s."""

    def __init__(self, game=None, seed=1, check=None, facts=None, style=None, roles=None, cost=COST):
        """`facts`: anything with `.get(name)` (the registry of a real profile); `style`, `roles`: a real style
        file's and a real profile's in the made-up ones' place."""
        self.game = game or Game()
        self.now = [0.0]
        self.sent, self.said, self.ticks, self.frames = [], [], [], []
        self.roles = roles or ROLES
        self.key_role = {k: r for r, k in self.roles.items()}
        lib = Library(style or make_style(), seed=seed)
        self.motor = Motor(self._send, lambda: True, Humanizer(0.0, seed), Humanize(seed=seed), clock=lambda: self.now[0],
                           style=lib, roles=self.roles, facts=dict(FACTS) if facts is None else facts, period=P)
        self.motor.keys.repeat = None
        self.script = Script(self.motor, check or MotorCheck(), Humanizer(0.25, seed), cost, self.said.append)
        self.k = 0

    def _send(self, key, up) -> None:
        self.sent.append({"t": self.now[0], "key": key, "down": not up})
        self.game.key(self.now[0], self.key_role[key].split(":")[0], not up)

    def _advance(self, until) -> None:
        while True:
            nxt = self.motor.keys.pump(self.now[0])
            if nxt is None or nxt > until:
                break
            self.now[0] = max(self.now[0], nxt)
        self.now[0] = until

    def tick(self) -> bool:
        tk = self.k * P
        self.k += 1
        self._advance(tk + 0.020)                           # the tick's own time: the frame -> the brain
        self.motor.tick(tk)
        v = self.game.view(tk)
        self.ticks.append(tk)
        self.frames.append((v, self.script.phase))
        return self.script.step(v)

    def go(self, max_s=200.0) -> "Run":
        while self.k * P < max_s and self.tick():
            pass
        return self

    def of(self, phase, kind=None) -> list:
        """The last attempt's gestures of a phase."""
        last = max((r["attempt"] for r in self.script.record()["gestures"] if r["phase"] == phase), default=0)
        return [r for r in self.script.record()["gestures"] if r["phase"] == phase and r["attempt"] == last
                and (kind is None or r["kind"] == kind)]

    def holds(self, key) -> list:
        out, d = [], None
        for e in self.sent:
            if e["key"] == key:
                if e["down"]:
                    d = e["t"]
                elif d is not None:
                    out.append((d, e["t"]))
                    d = None
        return out


@pytest.fixture(scope="module")
def run():
    return Run().go()


def test_the_script_plays_the_plans_list_in_order(run):
    c = MotorCheck()
    assert run.script.status == "ok"
    assert [p["name"] for p in run.script.record()["phases"]] == ["settle", "place", "walk", "turns", "jumps",
                                                                  "walk_jumps", "shots", "ground", "held", "end"]
    assert not any("walking" in s for s in run.said)        # the list fits where we stand: no walk to its start
    for key in ("left", "right"):                           # walked both ways, 3 s each
        assert max(b - a for a, b in run.holds(key)) >= c.walk_s
    assert len(run.of("turns", "Turn")) == c.turns
    jumps = run.of("jumps", "Jump")
    assert len(jumps) == c.jumps and not any(j["moving"] for j in jumps)
    wj = run.of("walk_jumps", "Jump")
    assert len(wj) == c.walk_jumps and all(j["moving"] for j in wj)
    assert sorted(j["side"] for j in wj) == ["left"] * (c.walk_jumps // 2) + ["right"] * (c.walk_jumps // 2)
    shots = run.of("shots", "JumpShot")
    assert len(shots) == c.shots and len({s["side"] for s in shots}) == 1
    ground = run.of("ground", "GroundShot")
    assert len(ground) == c.ground_shots and len({g["side"] for g in ground}) == 2      # both ways: the facing belief
    held = run.of("held", "HeldShot")
    assert len(held) == 1 and len(held[0]["casts"]) == c.held_casts
    assert not any(g["refused"] for g in run.script.record()["gestures"])
    assert run.k * P < 90.0                                 # "about 90 s"


def test_nothing_is_down_at_the_end(run):
    assert run.motor.held() == set() and run.script.record()["held_at_end"] == []
    down = set()
    for e in run.sent:
        (down.add if e["down"] else down.discard)(e["key"])
    assert not down


def test_the_game_does_what_the_motor_expects(run):
    c = MotorCheck()
    g = run.game
    assert len(g.takeoffs) == c.jumps + c.walk_jumps + c.shots            # every jump meant to take off did
    assert len(g.casts) == c.shots + c.ground_shots + c.held_casts
    rec = run.script.record()
    assert rec["confirmed"] == {"takeoff": len(g.takeoffs), "cast": len(g.casts)}
    assert rec["missed"] == []                              # each seen in its window: `motor.confirm`


def test_every_shot_flies_where_we_believe(run):
    shots = [r for r in run.script.record()["gestures"] if r["kind"] in ("JumpShot", "GroundShot", "HeldShot")]
    flew = {round(t, 3): way for t, way in run.game.shots}
    for r in shots:
        assert r["facing"] == r["side"]
        for cast in r["casts"]:
            near = min(flew, key=lambda t: abs(t - cast))
            assert abs(near - cast) < 0.02 and flew[near] == r["side"], r


def test_a_run_keeps_the_rhythm(run):
    shots = run.of("shots", "JumpShot")
    jk, ak = ROLES["jump"], ROLES["attack"]
    first = lambda r, key: min(p[1] for p in r["presses"] if p[0] == key)     # noqa: E731
    for a, b in zip(shots, shots[1:]):                      # no jump key-down before the swing's end
        assert first(b, jk) >= first(a, ak) + FACTS["us.swing_s"]
    gaps = [first(b, ak) - first(a, ak) for a, b in zip(shots, shots[1:])]
    want = run.script.record()["style_gaps"]
    assert want["n"] >= 10
    assert abs(statistics.median(gaps) - (FACTS["us.swing_s"] + want["gap"] + want["off"])) <= 0.04


def test_the_walking_jumps_take_off_at_the_walk_speed(run):
    for r in run.of("walk_jumps", "Jump"):                  # the walk key was down well before each jump key
        d = min(p[1] for p in r["presses"] if p[0] == ROLES["jump"])
        held = [a for a, b in run.holds(r["side"]) if a < d < b]
        assert held and d - held[0] >= 0.4, r


def test_unseen_releases_everything_and_the_phase_starts_again():
    r = Run()
    while r.script.phase != "jumps":
        assert r.tick()
    for _ in range(40):                                     # into the phase: two jumps or so
        r.tick()
    t = r.k * P
    r.game.unseen = (t, t + 1.5)
    lost = MotorCheck().lost_s
    while r.k * P < t + lost + 3 * P:
        r.tick()
    r._advance(r.now[0] + 0.01)
    assert r.motor.held() == set() and any("not seen" in s for s in r.said)
    r.go()
    assert r.script.status == "ok"
    jumps = [g for g in r.script.record()["gestures"] if g["phase"] == "jumps"]
    assert {g["attempt"] for g in jumps} == {1, 2}
    assert len(r.of("jumps")) == MotorCheck().jumps         # the phase's own count, played again from its start


def test_short_of_mp_a_potion_first():
    r = Run(Game(mp=20, mp_max=400)).go()
    assert r.script.status == "ok"
    pots = [g for g in r.script.record()["gestures"] if g["kind"] == "Tap"]
    assert pots and all(g["phase"] in ("shots", "ground", "held") for g in pots)
    assert any("MP" in s for s in r.said)
    assert len(r.game.casts) == MotorCheck().shots + MotorCheck().ground_shots + MotorCheck().held_casts


def test_no_mp_and_no_potion_is_said_and_the_run_goes_on():
    r = Run(Game(mp=20, mp_max=400, potions=False)).go()
    assert r.script.status == "ok"
    assert any("short of MP" in s for s in r.said)
    assert len(r.of("shots", "JumpShot")) == MotorCheck().shots       # the presses are made; the grader counts
                                                                      # only those made with MP for a cast


def test_it_walks_to_where_the_list_stays_on_level_ground():
    # Perion Street Corner's long floor: level for 900 px in its middle, slopes on both sides
    r = Run(Game(x=380.0, left=-445.0, right=445.0, floor=(-1373.0, 2543.0))).go()
    assert r.script.status == "ok" and any("walking left to the list's start" in s for s in r.said)
    assert not any("SHORTER" in s for s in r.said)
    xs = [v.x for v, phase in r.frames if phase not in ("settle", "place")]
    assert -445.0 <= min(xs) and max(xs) <= 445.0           # every step of the list on the level stretch
    assert r.holds("left")[0][0] < 2.0                      # the first key of the run: the walk to the start


def test_a_level_stretch_too_short_is_said_and_the_list_is_centred():
    r = Run(Game(x=0.0, left=-300.0, right=300.0, floor=(-1373.0, 2543.0))).go()
    assert r.script.status == "ok" and any("SHORTER THAN THE LIST" in s for s in r.said)


def test_no_room_is_refused():
    r = Run(Game(x=0.0, left=-200.0, right=200.0)).go()
    assert r.script.status.startswith("not started: no room")
    assert r.sent == []


def test_the_floors_end_stops_it():
    r = Run(Game(x=0.0, left=-900.0, right=900.0, walk=450.0)).go()     # three times the calculated walk
    assert r.script.status.startswith("stopped: the floor's end")
    assert r.motor.held() == set()


def test_a_takeoff_that_never_shows_is_named():
    g = Game()
    g.deaf_jumps = {9}
    r = Run(g).go()
    rec = r.script.record()
    assert [m["what"] for m in rec["missed"]] == ["takeoff"]
    assert any("take-off" in s and "not seen" in s for s in r.said)


def test_the_cli_has_the_command():
    from neuro.__main__ import main
    with pytest.raises(SystemExit) as e:
        main(["motor-check", "--help"])
    assert e.value.code == 0


# ---- the live loop itself (`motor_check`), with stand-ins: a fake window, screen and keyboard, the simulated game
# behind a stand-in Perceiver, the real Motor on its real clock thread - a short list, in real time -----------------
def test_the_live_loop_plays_a_short_list_and_writes_a_run_the_grader_reads(tmp_path, monkeypatch):
    import importlib.util
    import json
    import threading
    import time
    from pathlib import Path
    from types import SimpleNamespace

    import test_runner
    from neuro import profile
    from neuro.config import Config
    from neuro.perception import perceiver as perc
    from neuro.perception.perceiver import Observation
    from neuro.runtime import motor_check as MC
    from neuro.runtime import runner
    from neuro.track import facts as registry
    from neuro.track.graph import AIR, STAND

    prof = profile.load("JenkinsJob2")
    roles = G.roles_of(prof)
    key_role = {k: r.split(":")[0] for r, k in roles.items()}
    game, lock, base = Game(), threading.Lock(), []

    class Keyboard(test_runner.FakeKeyboard):
        def send(self, k, up):
            super().send(k, up)
            with lock:
                if base:
                    game.key(max(time.perf_counter() - base[0], game.t), key_role[k], not up)

    class Sight:
        """The Perceiver's parts motor-check reads, on the simulated game."""

        def __init__(self, cfg, self_tag, kit, lie_detector=None, locator=None):
            self.registry = registry.base(cfg)
            registry.add_profile(self.registry, prof)
            g = SimpleNamespace(index={7: 0}, left=[game.left], right=[game.right],
                                surface_y=lambda ids, xs: [1000.0] * len(xs))
            self.us = SimpleNamespace(seen=True, place=SimpleNamespace(x=0.0, y=0.0, place=STAND, node=7, g=g))
            self.ours, self.our_events, self.shadow_error, self.parts, self.facts = None, [], None, {}, None
            self.keys = []

        def observe(self, frame, t, cursor=None, keys=None):
            if not base:
                base.append(time.perf_counter() - t)
            self.keys += keys
            with lock:
                v = game.view(max(t, game.t))
            p = self.us.place
            p.x, p.y, p.place = v.x, v.y, AIR if v.place == "air" else STAND
            return Observation(t=t, me=(683.0, 400.0), scene_cam=(0.0, 0.0), cam=(0.0, 0.0), cam_src="exact",
                               mp=v.mp / v.mp_max, mp_now=v.mp, mp_max=v.mp_max, mp_potions=True, hp_now=100,
                               hp_max=100, hp_potions=True)

    class Hook:
        def __init__(self, path, t0):
            self.path, self.line = path, "ready (a stand-in)"

        def start(self):
            return self

        def stop(self):
            keys = (self.path.parent / "keys.jsonl").read_text(encoding="utf-8")       # as if every key was seen
            self.path.write_text(keys.replace(', "inj": true', ""), encoding="utf-8")
            return {"n": len(keys.splitlines()), "lag_max": 0, "error": None}

    monkeypatch.setattr(profile, "active", lambda: prof)
    monkeypatch.setattr(runner, "find_window", lambda: 1)
    monkeypatch.setattr(runner, "Keyboard", lambda hwnd, *_: Keyboard(hwnd))
    monkeypatch.setattr(runner, "Screen", test_runner.FakeScreen)
    monkeypatch.setattr(runner, "ASSETS", test_runner.FX)
    monkeypatch.setattr(runner, "_init_map", test_runner._clean_map)
    monkeypatch.setattr(perc, "Perceiver", Sight)
    monkeypatch.setattr(MC, "Hook", Hook)
    cfg = Config()
    cfg.motor.use = "new"
    cfg.check = MotorCheck(walk_s=0.5, turns=1, jumps=2, walk_jumps=2, shots=3, ground_shots=1, held_casts=2,
                           pause_s=(0.1, 0.2), turn_gap_s=(0.1, 0.2), lead_walk_s=(0.45, 0.5), settle_s=0.1, seconds=40.0)
    code = MC.motor_check(tmp_path, cfg, frames_every=0)
    out = next(p for p in tmp_path.iterdir() if p.is_dir())
    log = (out / "log.txt").read_text(encoding="utf-8")
    assert code == 0, log
    ck = json.loads((out / "check.json").read_text(encoding="utf-8"))
    assert ck["status"] == "ok" and ck["character"] == "JenkinsJob2" and ck["cost"] == 8 and ck["board"] is False
    assert ck["facts"]["us.swing_s"] == 0.75 and ck["facts"]["us.walk_speed"] == 150.0
    assert ck["held_at_end"] == [] and ck["held_at_exit"] == [] and ck["late_ms"]["n"] > 20
    assert ck["confirmed"] == {"takeoff": len(game.takeoffs), "cast": len(game.casts)}
    assert len(game.casts) == 3 + 1 + 2 and "NO BOARD" in log and "keys down at the list's end: none" in log
    assert not test_runner.FakeKeyboard.last.held

    spec = importlib.util.spec_from_file_location(
        "m3_grade", Path(__file__).resolve().parents[1] / "tools" / "brain" / "m3_grade.py")
    mg = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mg)
    res = mg.grade(mg.read(out))                            # the run's files are what the grader reads
    R = res["rows"]
    assert R["takeoff"]["judged"] >= 2 + 2 + 3 - 1 and R["takeoff"]["share"] == 1.0
    assert R["cast"]["judged"] == 3 + 1 + 1 and R["cast"]["share"] == 1.0
    assert res["met"]["held"] and res["met"]["nothing_down"] and res["met"]["air"]
    assert res["met"]["board"] is False                     # no board: the gate is not measured so
    assert mg.md(res)
