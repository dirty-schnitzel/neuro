"""`python -m neuro motor-check` (neuro/runtime/motor_check.py; PLAN-motor step M3): its scripted run on the real
Motor, a made-up style, a fake clock and a small simulated game - no thread, no board, no game, no recording."""
import statistics

import pytest

from neuro.config import Humanize, MotorCheck
from neuro.config import Motor as MotorCfg
from neuro.humanize import Humanizer
from neuro.motor import gestures as G
from neuro.motor.library import Library
from neuro.motor.motor import INF, Motor
from neuro.runtime.motor_check import Script, View
from test_motor_gestures import ROLES, make_style

P = 1 / 30
GAME_FRAME = 1 / 60                         # the game's own frame: a take-off reads the walk keys this long after its key
GRAVITY, V0 = 1947.0, 548.5                 # the measured jump (PLAN-motor part 7): 0.5634 s in the air
FACTS = {"us.swing_s": 0.75, "us.air_s": 2 * V0 / GRAVITY, "us.takeoff_lag_s": 0.045, "us.cast_lag_s": 0.15,
         "us.walk_speed": 150.0, "us.hop_px": 150.0 * 2 * V0 / GRAVITY}
COST = 8


class Game:
    """What the game does with our keys, as the rules have it (rules/brain.md; PLAN-motor E4): a jump key-down while
    standing with no swing running takes off `lag` later; an attack key-down with no swing running casts (the MP
    step `cast_lag` later) and a held attack key casts again at each swing's end; a walk key moves us at the walk
    speed, in the air at the take-off's speed - the way of the walk keys down one game frame after the jump key-down
    (both down: in place; docs/game_rules.md A4, 2026-12-12), kept through the flight whatever is pressed in it; a
    walk key-down outside a swing turns us (in the air too: the star of a backward jump-shot)."""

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
        self.way_at = None                  # ... and when it reads the walk keys: a game frame after its key-down
        self.vx_take = self.vx_air = 0.0
        self.hops: list = []                # (take-off time, the sideways speed of its flight)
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

    def _face(self) -> None:
        """The side of the walk key down alone, no swing running (docs/game_rules.md A5)."""
        one = self.down & {"left", "right"}
        if len(one) == 1 and self.t >= self.swing_until:
            self.facing = next(iter(one))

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
            nxt = min([x for x in (self.takeoff_at, self.way_at, self.swing_until if "attack" in self.down else None,
                                   self.air_from + 2 * V0 / GRAVITY if self.air_from > -INF else None)
                       if x is not None and self.t < x <= t] + [t])
            dt = nxt - self.t
            self.x += (self.vx_air if self.height(self.t + dt / 2) > 0 else
                       0.0 if self.t + dt / 2 < self.swing_until else self._vx()) * dt
            self.t = nxt
            self._face()
            if self.way_at is not None and nxt >= self.way_at:      # (a key-down AT this moment comes after it)
                self.way_at, self.vx_take = None, self._vx()
            if self.takeoff_at is not None and nxt >= self.takeoff_at:
                if self.way_at is not None:                         # (a lag under a game frame: read now)
                    self.way_at, self.vx_take = None, self._vx()
                self.takeoff_at, self.air_from, self.vx_air = None, nxt, self.vx_take
                self.takeoffs.append(nxt)
                self.hops.append((nxt, self.vx_air))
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
        self._face()
        if not down:
            return
        standing = self.height() <= 0 and self.takeoff_at is None
        if role == "jump":
            self.n_jumps += 1
            if standing and t >= self.swing_until and self.n_jumps not in self.deaf_jumps:
                self.takeoff_at, self.way_at = t + self.lag, t + GAME_FRAME
        elif role == "attack" and t >= self.swing_until:
            self._cast(t)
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


def test_the_game_takes_a_hops_way_one_game_frame_after_the_jump_key():
    """docs/game_rules.md A4 (measured 2026-12-12): the hop keeps the walk direction its take-off saw - the walk keys
    down one game frame (1/60 s) after the jump key-down; the other walk key pressed later, in the air, turns only
    the facing: the star flies that way, the body goes on. Pressed within that frame, both keys are seen: in place."""
    for a_after, back in ((0.010, False), (0.025, True)):
        g = Game()
        g.key(0.0, "right", True)                           # B, away from the mob on the left: walking right
        g.key(0.2, "jump", True)
        g.key(0.2 + a_after, "left", True)                  # A: the mob's side
        g.key(0.25, "right", False)
        g.key(0.3, "jump", False)
        g.key(0.38, "attack", True)
        g.key(0.45, "attack", False)
        g.key(0.5, "left", False)
        g.advance(0.2 + g.lag + 0.001)
        x1 = g.x
        g.advance(1.2)                                      # landed at 0.808; nothing down after
        dx = g.x - x1
        assert (dx > 0.9 * FACTS["us.hop_px"]) if back else abs(dx) < 1.0, (a_after, dx)
        assert g.shots[-1][1] == "left" and g.facing == "left"


def test_the_script_plays_the_plans_list_in_order(run):
    c = MotorCheck()
    assert run.script.status == "ok"
    assert [p["name"] for p in run.script.record()["phases"]] == ["settle", "place", "walk", "turns", "jumps",
                                                                  "walk_jumps", "shots", "ground", "held", "back",
                                                                  "end"]
    assert not any("the list's start" in s for s in run.said)      # the list fits where we stand: no walk to it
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
    assert len(run.of("back", "BackShot")) == c.back_shots
    assert not any(g["refused"] for g in run.script.record()["gestures"])
    assert run.k * P < 120.0                                # M3's "about 90 s" + the part `back`


def test_nothing_is_down_at_the_end(run):
    assert run.motor.held() == set() and run.script.record()["held_at_end"] == []
    down = set()
    for e in run.sent:
        (down.add if e["down"] else down.discard)(e["key"])
    assert not down


def test_the_game_does_what_the_motor_expects(run):
    c = MotorCheck()
    g = run.game
    assert len(g.takeoffs) == c.jumps + c.walk_jumps + c.shots + c.back_shots     # every jump meant to take off did
    assert len(g.casts) == c.shots + c.ground_shots + c.held_casts + c.back_shots
    rec = run.script.record()
    assert rec["confirmed"] == {"takeoff": len(g.takeoffs), "cast": len(g.casts)}
    assert rec["missed"] == []                              # each seen in its window: `motor.confirm`


def test_every_shot_flies_where_we_believe(run):
    shots = [r for r in run.script.record()["gestures"]
             if r["kind"] in ("JumpShot", "GroundShot", "HeldShot", "BackShot")]
    flew = {round(t, 3): way for t, way in run.game.shots}
    both = 0
    for r in shots:
        late = any(a < r["casts"][0] < b for a, b in run.holds(G.OTHER[r["side"]]))      # (a made-up backward chord that lets the
        both += late                                    # away key go only after the attack key: both down, he throws that key's way - A5)
        assert (r["facing"] == r["side"]) != late, r
        for cast in r["casts"]:
            near = min(flew, key=lambda t: abs(t - cast))
            assert abs(near - cast) < 0.02 and flew[near] == r["facing"], r
    assert both <= 1 and len(shots) > 20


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


# ---- the part `back` (PLAN-utility step 2a: the backward jump-shot, the user's OK 2026-12-12) -----------------------
def backs_of(run) -> list:
    """The part's BackShots, each with the way the simulated game's hop went (+1 right, -1 left, 0 in place) and its
    walk key away from the star (B)."""
    out = []
    for b in run.of("back", "BackShot"):
        jd = min(p[1] for p in b["presses"] if p[0] == ROLES["jump"])
        vx = next(vx for t, vx in run.game.hops if abs(t - (jd + run.game.lag)) < 0.002)
        out.append({**b, "jd": jd, "way": (vx > 0) - (vx < 0), "away": G.OTHER[b["side"]]})
    return out


def test_the_back_part_plays_twelve_backward_jump_shots(run):
    c = MotorCheck()
    backs = backs_of(run)
    assert len(backs) == c.back_shots == 12 and not any(b["refused"] for b in backs)
    first, second = backs[:6], backs[6:]                    # 6 hops one way, then 6 back
    assert len({b["side"] for b in first}) == len({b["side"] for b in second}) == 1
    assert first[0]["side"] != second[0]["side"]
    for half in (first, second):
        walking = [b["away"] in b["held"] for b in half]    # B held by the script when the gesture was asked
        assert walking == [False] * 3 + [True] * 3
        for b in half:                                      # fresh: the gesture presses B; walking away: it does not
            assert any(p[0] == b["away"] for p in b["presses"]) == (b["away"] not in b["held"]), b
    for b in backs:                                         # every hop BACKWARD in the simulated game (A4's rule)
        assert b["way"] == (1 if b["away"] == "right" else -1), b
        a = min(p[1] for p in b["presses"] if p[0] == b["side"])    # A one game frame or more after the jump key
        assert a - b["jd"] >= MotorCfg().back_after_s - 1e-9, b
    for b in backs[3:6] + backs[9:]:                        # walking away: B down `lead_walk_s` and more before it
        held = [d for d, u in run.holds(b["away"]) if d < b["jd"] < u]
        assert held and b["jd"] - held[0] >= c.lead_walk_s[0], b
    end = next(p["t1"] for p in run.script.record()["phases"] if p["name"] == "back")
    down = set()                                            # nothing down at the part's end
    for e in run.sent:
        if e["t"] <= end:
            (down.add if e["down"] else down.discard)(e["key"])
    assert not down
    takeoffs = [t for t in run.game.takeoffs if backs[0]["jd"] <= t <= end]
    casts = [t for t in run.game.casts if backs[0]["jd"] <= t <= end]
    assert len(takeoffs) == len(casts) == 12                # every take-off and cast of the part: in the game ...
    assert not [m for m in run.script.record()["missed"] if m["phase"] == "back"]       # ... and confirmed


def test_only_the_back_part_is_played():
    r = Run(check=MotorCheck(only=("back",))).go()
    rec = r.script.record()
    assert r.script.status == "ok" and rec["list"] == ["settle", "place", "back", "end"]
    assert [p["name"] for p in rec["phases"]] == ["settle", "place", "back", "end"]
    assert {g["kind"] for g in rec["gestures"]} == {"BackShot"} and len(rec["gestures"]) == 12
    assert all(b["way"] == (1 if b["away"] == "right" else -1) for b in backs_of(r))
    assert r.motor.held() == set()
    with pytest.raises(ValueError):
        Run(check=MotorCheck(only=("bakc",)))


def test_short_of_mp_the_back_part_takes_a_potion_first():
    r = Run(Game(mp=20, mp_max=400), check=MotorCheck(only=("back",))).go()
    g = r.script.record()["gestures"]
    assert r.script.status == "ok" and g[0]["kind"] == "Tap" and g[0]["role"] == "mp" and g[0]["phase"] == "back"
    assert len(r.game.casts) == MotorCheck().back_shots


def test_the_floors_end_stops_the_back_part():
    # three times the calculated walk: the part's hops and walks carry us past what it laid out, to the floor's end
    r = Run(Game(x=0.0, left=-700.0, right=700.0, walk=450.0), check=MotorCheck(only=("back",))).go()
    assert r.script.status.startswith("stopped: the floor's end") and r.script.phase == "back"
    assert r.motor.held() == set() and r.of("back", "BackShot")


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
    assert pots and all(g["phase"] in ("shots", "ground", "held", "back") for g in pots)
    assert any("MP" in s for s in r.said)
    c = MotorCheck()
    assert len(r.game.casts) == c.shots + c.ground_shots + c.held_casts + c.back_shots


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
    assert not any("SHORTER THAN THE LIST" in s for s in r.said)
    xs = [v.x for v, phase in r.frames if phase not in ("settle", "place", "back")]      # (`back`: its own, below)
    assert -445.0 <= min(xs) and max(xs) <= 445.0           # every step of M3's list on the level stretch
    assert r.holds("left")[0][0] < 2.0                      # the first key of the run: the walk to the start


def test_the_back_part_on_perions_middle_stretch():
    """The part lays itself out at its start. Perion Street Corner's middle level stretch (about 890 px; the user
    stands on it): as approved - 6 hops one way, then 6 back - the part reaches farther than the stretch (its walks
    away add to its hops: 920-1,010 px with the real style on JenkinsJob2's facts), so it says so and starts at the
    stretch's end; three one way, three back, twice (`back_run` 3) stays on it from wherever we stand."""
    stretch = dict(left=-445.0, right=445.0, floor=(-1373.0, 2543.0))
    r = Run(Game(x=0.0, **stretch), check=MotorCheck(only=("back",))).go()
    assert r.script.status == "ok" and any("SHORTER THAN THE PART" in s for s in r.said)
    first = r.of("back", "BackShot")[0]
    way = 1 if G.OTHER[first["side"]] == "right" else -1
    k0 = min(p[1] for p in first["presses"])               # its first key (B's own down): it starts at the
    x0 = next(v.x for v, ph in r.frames if ph == "back" and v.t >= k0)              # stretch's far end
    assert 445.0 - 0.3 * 150.0 - 15.0 <= x0 * -way <= 445.0
    for x in (0.0, 300.0, -350.0):
        r = Run(Game(x=x, **stretch), check=MotorCheck(only=("back",), back_run=3)).go()
        assert r.script.status == "ok" and not any("SHORTER" in s for s in r.said), x
        xs = [v.x for v, ph in r.frames if ph == "back"]
        assert -445.0 <= min(xs) and max(xs) <= 445.0, (x, min(xs), max(xs))


def test_unseen_in_the_back_part_releases_everything_and_it_starts_again():
    r = Run(check=MotorCheck(only=("back",)))
    while len(r.of("back", "BackShot")) < 4:                # into the walking away
        assert r.tick()
    t = r.k * P
    r.game.unseen = (t, t + 1.5)
    while r.k * P < t + MotorCheck().lost_s + 3 * P:
        r.tick()
    r._advance(r.now[0] + 0.01)
    assert r.motor.held() == set() and any("not seen" in s for s in r.said)
    r.go()
    assert r.script.status == "ok"
    assert {g["attempt"] for g in r.script.record()["gestures"]} == {1, 2}
    assert len(r.of("back", "BackShot")) == 12              # the part's own count, played again from its start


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


def test_the_cli_plays_only_the_parts_named(monkeypatch, tmp_path):
    from neuro import profile
    from neuro.__main__ import main
    from neuro.runtime import motor_check as MC
    got = {}
    monkeypatch.setattr(profile, "_active", dict(profile._active))
    monkeypatch.setattr("neuro.procperf.prefer_performance", lambda: "")
    monkeypatch.setattr(MC, "motor_check", lambda out, cfg, **kw: got.update(cfg=cfg) or 0)
    assert main(["motor-check", str(tmp_path), "--character", "JenkinsJob2", "--only", "back"]) == 0
    assert got["cfg"].check.only == ("back",)
    assert main(["motor-check", str(tmp_path), "--character", "JenkinsJob2"]) == 0
    assert got["cfg"].check.only == ()                                  # the whole list
    with pytest.raises(SystemExit) as e:
        main(["motor-check", str(tmp_path), "--character", "JenkinsJob2", "--only", "end"])
    assert e.value.code == 2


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
                           back_shots=4, back_run=1, pause_s=(0.1, 0.2), turn_gap_s=(0.1, 0.2),
                           lead_walk_s=(0.45, 0.5), settle_s=0.1, seconds=40.0)
    code = MC.motor_check(tmp_path, cfg, frames_every=0)
    out = next(p for p in tmp_path.iterdir() if p.is_dir())
    log = (out / "log.txt").read_text(encoding="utf-8")
    assert code == 0, log
    ck = json.loads((out / "check.json").read_text(encoding="utf-8"))
    assert ck["status"] == "ok" and ck["character"] == "JenkinsJob2" and ck["cost"] == 8 and ck["board"] is False
    assert ck["facts"]["us.swing_s"] == 0.75 and ck["facts"]["us.walk_speed"] == 150.0
    assert ck["held_at_end"] == [] and ck["held_at_exit"] == [] and ck["late_ms"]["n"] > 20
    assert ck["confirmed"] == {"takeoff": len(game.takeoffs), "cast": len(game.casts)}
    assert len(game.casts) == 3 + 1 + 2 + 4 and "NO BOARD" in log and "keys down at the list's end: none" in log
    assert not test_runner.FakeKeyboard.last.held

    spec = importlib.util.spec_from_file_location(
        "m3_grade", Path(__file__).resolve().parents[1] / "tools" / "brain" / "m3_grade.py")
    mg = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mg)
    res = mg.grade(mg.read(out))                            # the run's files are what the grader reads
    R = res["rows"]
    assert R["takeoff"]["judged"] >= 2 + 2 + 3 - 1 and R["takeoff"]["share"] == 1.0
    assert R["cast"]["judged"] == 3 + 1 + 1 + 4 and R["cast"]["share"] == 1.0
    assert res["met"]["held"] and res["met"]["nothing_down"] and res["met"]["air"]
    assert res["met"]["board"] is False                     # no board: the gate is not measured so
    assert R["back_hop"]["backward"] == R["back_hop"]["asked"] == 4 and res["back_passes"], R["back_hop"]
    assert mg.md(res)
