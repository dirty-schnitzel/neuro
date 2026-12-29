"""PLAN-motor step M4b: the Motor with no game window on this PC - `motor-check --card` (neuro/runtime/motor_card.py).

Three things change, each off on the host: the guard handed to the Motor as its `focused()` (the link, the card's
newest frame, its rate, the game window), the card's lateness L (`Motor.lateness`: a frame's time handed on is its
arrival - L; an expectation is given up only L after its window; the tick's own time counted from the arrival) and the
part `late` that measures L. No board, no card, no game here; the replay tests read the card recording
`20261219_002407_card`'s looks (tools/brain/m4_lag_looks.py) and M3's run 2, and are skipped without them."""
import json
import pickle
import statistics
from pathlib import Path

import numpy as np
import pytest

from neuro.config import Humanize, MotorCheck
from neuro.humanize import Humanizer
from neuro.motor import gestures as G
from neuro.motor.library import Library
from neuro.motor.motor import Motor
from neuro.runtime.motor_check import Script, phases_of
from test_motor_check import FACTS, P, Game, Run
from test_motor_gestures import ROLES, make_style

ROOT = Path(__file__).resolve().parents[1]
GOLDEN = ROOT / "tests" / "fixtures" / "motor_m4b_golden.json"
LAG = Path(r"F:\dev\maple-corpus\work\utility-plan\m4-amend\lag")
M3_RUN2 = ROOT.parents[2] / "runs" / "motor" / "m3-live" / "20261211_125528" if (ROOT.parents[2] / "runs").exists() \
    else ROOT / "runs" / "motor" / "m3-live" / "20261211_125528"
HOST = 0.038                                    # MotorCheck.host_takeoff_lag_s: M3's two runs, 47 take-offs
L_REC = 0.063                                   # the card recording's own: 0.1013 - 0.038 ("Phase 2 as it turned out", 2)


# ============================================================================== with L = 0 the Motor is today's
def test_with_no_lateness_the_motor_is_todays():
    """The stream of every case written by tools/brain/m4b_golden.py on the code before M4b (c6d6a7e), played again
    with the lateness set to 0 and an always-true guard (the window's, as the host's): the same to the digit."""
    import sys
    sys.path.insert(1, str(ROOT))
    from tools.brain.m4b_golden import cases, stream
    gold = json.loads(GOLDEN.read_text(encoding="utf-8"))
    names = []
    for name, run in cases():
        run.motor.lateness = 0.0
        run.motor.cfg.turn_alone, run.motor.expect.step = False, 0.0            # (that Motor threw before its own turn was sure: tests/test_turn_sure.py)
        assert stream(run) == gold[name], name
        names.append(name)
    assert names == list(gold)


def test_the_host_list_is_todays():
    assert phases_of() == ("settle", "place", "walk", "turns", "jumps", "walk_jumps", "shots", "ground", "held", "back",
                           "end")
    assert phases_of(card=True)[:3] == ("settle", "late", "place")
    assert phases_of(("late",), card=True) == ("settle", "late", "place", "end")
    with pytest.raises(ValueError):
        phases_of(("late",))                    # the part `late` is the card's


# ============================================================================== the lateness in the Motor
def _motor(lateness=0.0, seed=4, now=None):
    now = now if now is not None else [10.0]
    m = Motor(lambda k, up: None, lambda: True, Humanizer(0.0, seed), Humanize(seed=seed), clock=lambda: now[0],
              style=Library(make_style(), seed=seed), roles=ROLES, facts=dict(FACTS), period=P)
    m.keys.repeat = None
    m.lateness = lateness
    return m, now


def test_an_expectation_is_given_up_only_L_after_its_window():
    for L, given_up_at in ((0.0, 0.03), (0.063, 0.07)):
        m, now = _motor(L)
        m.expect.open.append({"what": "takeoff", "t": 10.0, "until": 10.12})
        for dt in (0.03, 0.06, 0.07):
            now[0] = 10.12 + dt
            m.tick(now[0] - m.t0 - L - 0.02)
            assert bool(m.missed) == (dt >= given_up_at), (L, dt)


def test_the_ticks_own_time_is_counted_from_the_arrival():
    own = []
    for L in (0.0, 0.063):
        m, now = _motor(L)
        for k in range(12):
            arrival = 5.0 + k * P
            now[0] = arrival + 0.017 + 0.001 * (k % 3)
            m.tick(arrival - L)                 # the frame's time handed on: its arrival - L
        own.append(m.tick_own)
    assert own[1] == pytest.approx(own[0], abs=1e-12) and 0.017 <= own[0] <= 0.019    # ((t - L) + L: float rounding)


def test_a_reaction_drawn_with_L_equals_the_one_with_no_L():
    """Same seed: the frames' times moved by L leave the drawn reaction as it is (D2: nothing of L is taken off)."""
    out = []
    for L in (0.0, 0.063):
        m, now = _motor(L, seed=11)
        for k in range(6):
            arrival = 5.0 + k * P
            now[0] = arrival + 0.02
            m.tick(arrival - L)
        h = m.play(G.JumpShot("right", False))
        out.append((h.t - now[0], [(e[4], e[0] - now[0], e[1] - now[0]) for e in h.presses]))
    assert out[0] == out[1] and out[0][0] > 0.02


# ============================================================================== the guard
class Reader:
    def __init__(self):
        self.frame = (1, 0.0, None)

    def latest(self):
        return self.frame


def _guarded(now):
    """A Motor whose focused() is the card's guard, a walk key held and down."""
    from neuro.runtime.motor_card import CardGuard
    reader, finder, link, arrivals = Reader(), type("F", (), {"where": (100, 50)})(), type("L", (), {"ok": True})(), []
    for k in range(400):                        # 60 frames a second up to now
        arrivals.append(now[0] - (399 - k) / 60.0)
    reader.frame = (400, arrivals[-1], None)
    guard = CardGuard(reader, finder, link, arrivals, clock=lambda: now[0])
    guard.update()
    sent = []
    m = Motor(lambda k, up: sent.append((now[0], k, not up)), guard, Humanizer(0.0, 1), Humanize(seed=1),
              clock=lambda: now[0], style=Library(make_style(), seed=1), roles=ROLES, facts=dict(FACTS), period=P)
    m.keys.repeat = None
    return m, guard, reader, finder, link, arrivals, sent


def _run_for(m, now, secs, reader=None, arrivals=None, guard=None):
    """The clock pumped every quarter period, a tick every period; a card frame every 1/60 s while `reader` is given."""
    for i in range(1, int(round(secs / (P / 4))) + 1):
        now[0] += P / 4
        if reader is not None and now[0] - arrivals[-1] >= 1 / 60 - 1e-9:
            arrivals.append(now[0])
            reader.frame = (reader.frame[0] + 1, now[0], None)
        m.keys.pump(now[0])
        if i % 4 == 0:
            if guard is not None:
                guard.update()
            m.tick(now[0] - m.t0 - 0.02)


@pytest.mark.parametrize("fault", ["frames stop", "window not found", "rate off", "link lost"])
def test_the_guard_lets_go_of_everything_within_one_tick_and_presses_nothing_when_it_is_back(fault):
    now = [100.0]
    m, guard, reader, finder, link, arrivals, sent = _guarded(now)
    assert guard() and guard.why == ""
    m.hold({"right"})
    _run_for(m, now, 0.5, reader, arrivals, guard)
    assert m.held() == {"right"} and sent[-1][1:] == ("right", True)
    t_fault = now[0]
    if fault == "frames stop":
        stopped = True
    elif fault == "window not found":
        finder.where, stopped = None, False
    elif fault == "rate off":
        arrivals[:] = [t_fault - (400 - k) / 61.3 for k in range(400)]
        reader.frame, stopped = (reader.frame[0] + 1, arrivals[-1], None), False
    else:
        link.ok, stopped = False, False
    _run_for(m, now, P, None if stopped else reader, None if stopped else arrivals, guard)
    if fault == "frames stop":                  # the newest frame is 0.1 s old only 0.1 s after the last one
        _run_for(m, now, 0.1, None, None, guard)
    assert not m.held() and sent[-1][1:] == ("right", False), (fault, sent[-3:])
    assert sent[-1][0] - t_fault <= (0.1 if fault == "frames stop" else 0.0) + P + 1e-9
    assert guard.why and not guard()
    n = len(sent)
    finder.where, link.ok = (100, 50), True     # everything back
    arrivals[:] = [now[0] - (399 - k) / 60.0 for k in range(400)]
    reader.frame = (reader.frame[0] + 1, arrivals[-1], None)
    _run_for(m, now, 2.0, reader, arrivals, guard)
    assert guard() and len(sent) == n and not m.held()  # nothing pressed by itself


@pytest.mark.parametrize("rate, ok", [(59.89, True), (60.10, True), (59.6, True), (60.4, True), (59.4, False), (60.6, False), (61.3, False), (62.65, False)])
def test_late_frames_do_not_stop_a_hunt_and_a_card_that_runs_too_fast_does(rate, ok):
    """59.89 and 60.10 over 5 s ended two hunts on a card at 60.01 (2026-12-27); a real fault read 61.3 and 62.6."""
    from neuro.runtime.motor_card import CardGuard
    reader, arrivals = Reader(), [10.0 - (399 - k) / rate for k in range(400)]
    reader.frame = (400, arrivals[-1], None)
    g = CardGuard(reader, type("F", (), {"where": (0, 0)})(), type("L", (), {"ok": True})(), arrivals, clock=lambda: 10.0)
    g.update()
    assert g() is ok and ("rate" in g.why) is not ok


def test_the_guard_is_off_until_the_cards_rate_is_known():
    from neuro.runtime.motor_card import CardGuard
    now = [10.0]
    reader, arrivals = Reader(), [now[0] - (99 - k) / 60.0 for k in range(100)]
    reader.frame = (100, arrivals[-1], None)
    g = CardGuard(reader, type("F", (), {"where": (0, 0)})(), type("L", (), {"ok": True})(), arrivals, clock=lambda: now[0])
    g.update()
    assert not g() and "rate" in g.why
    arrivals += [now[0] + k / 60.0 for k in range(1, 260)]
    now[0] = arrivals[-1]
    reader.frame = (359, arrivals[-1], None)
    g.update()
    assert g() and 59.9 <= g.rate <= 60.1


# ============================================================================== the part `late`
class CardGame(Game):
    """The simulated game through a card: a key's effect is seen `late` after the host would see it (the run's
    lateness is defined on the game: a key and its effect - PLAN-motor "Phase 2 as it turned out", 2)."""

    def __init__(self, late=0.06, **kw):
        super().__init__(**kw)
        self.late = late


class CardRun(Run):
    """The script with the part `late` first, as motor_card's loop plays it: the keys reach the game `game.late`
    later; from L on the times handed on are the frame's time - L (a look not later than the last one handed on is
    passed over, once, at the switch)."""

    def __init__(self, game=None, seed=1, check=None, **kw):
        super().__init__(game=game or CardGame(), seed=seed, check=check or MotorCheck(only=("jumps",)), **kw)
        self.script = Script(self.motor, self.script.c, Humanizer(0.25, seed), self.script.cost, self.said.append,
                             card=True)
        self.queue, self.given = [], None

    def _send(self, key, up) -> None:
        self.sent.append({"t": self.now[0], "key": key, "down": not up})
        self.queue.append((self.now[0] + self.game.late, self.key_role[key].split(":")[0], not up))

    def tick(self) -> bool:
        tk = self.k * P
        self.k += 1
        self._advance(tk + 0.020)
        while self.queue and self.queue[0][0] <= tk:
            self.game.key(*self.queue.pop(0))
        L = self.script.lateness
        t = tk if L is None else tk - L
        if self.given is not None and t <= self.given:
            return True
        self.given = t
        keys = self.motor.tick(t)
        v = self.game.view(tk)
        v.t = t
        self.ticks.append(tk)
        self.frames.append((v, self.script.phase))
        return self.script.step(v, keys=keys)


def test_the_part_late_measures_L_from_twelve_jumps_and_sets_it():
    r = CardRun(seed=2).go(120)
    rec = r.script.record()
    assert rec["status"] == "ok", r.said[-5:]
    late = rec["late"]
    assert late["n"] == 12 and late["took_off"] == 12
    # the game takes off 0.045 s after the key, the card shows it 0.06 later, the look waits up to a period
    assert 0.045 + 0.06 - HOST <= late["L"] <= 0.045 + 0.06 + P + 0.01 - HOST
    assert r.motor.lateness == r.script.lateness == pytest.approx(late["L"], abs=1e-4)
    js = [g for g in rec["gestures"] if g["phase"] == "late"]
    assert len(js) == 12 and all(g["kind"] == "Jump" and not g["refused"] for g in js)
    land = [x for x in late["jumps"]]
    assert all(b["asked"] > a["landed"] for a, b in zip(land, land[1:]))      # each asked once the one before landed
    assert rec["confirmed"]["takeoff"] >= 6 and not [m for m in rec["missed"] if m["phase"] != "late"]
    assert any("L =" in s for s in r.said)


def test_a_lateness_outside_its_band_ends_the_run():
    r = CardRun(game=CardGame(late=0.13), seed=2).go(60)
    assert r.script.status.startswith("stopped: the card's lateness") and r.script.lateness is None
    assert not r.motor.held() and "stop rule 12" in r.script.status


def test_a_jump_with_no_take_off_in_the_part_late_stops_it():
    g = CardGame()
    g.deaf_jumps = {4}
    r = CardRun(game=g, seed=2).go(60)
    assert r.script.status.startswith("stopped: the jump key") and "stop rule 11" in r.script.status
    assert not r.motor.held()


# ============================================================================== the kept replay of a card recording
def _rec1():
    if not (LAG / "looks_rec1.pkl").exists():
        pytest.skip("the card recording's looks (tools/brain/m4_lag_looks.py) are not on this PC")
    looks = pickle.loads((LAG / "looks_rec1.pkl").read_bytes())["looks"]
    cases = [c for c in json.loads((LAG / "lag.json").read_text(encoding="utf-8"))["rec1"]["cases"]["jump"]
             if c["class"] == "jump"]
    return looks, cases


def _landing(looks, idx, j):
    """The first standing look after the first air look `j` (an index), the flight seen on every look and level
    (the landing within 3 px of the take-off's height) -> its index, else None."""
    k = j
    while k < len(looks) and looks[k]["place"] != "stand":
        if not looks[k]["seen"] or looks[k]["t"] - looks[j]["t"] > 1.5:
            return None
        k += 1
    if k >= len(looks) or idx is None or abs(looks[k]["y"] - looks[idx]["y"]) > 3:
        return None
    return k


def test_the_replay_L_from_the_first_twelve_jumps_is_the_whole_recordings():
    looks, cases = _rec1()
    assert len(cases) == 227
    whole = statistics.median(c["lag"] for c in cases) - HOST
    first = statistics.median(c["lag"] for c in cases[:12]) - HOST
    assert abs(whole - L_REC) < 0.001 and abs(first - whole) <= 0.010, (first, whole)


def replay_takeoffs(L: float):
    """Every judged jump press of the recording as an expectation of the real Motor (the window as it opens one for a
    jump: `us.takeoff_lag_s` + 0.05 s + a period, the lag measured), the looks played in their order with their
    times handed on as arrival - L, the take-off confirmed at the first air look after a standing one. -> (judged,
    confirmed, given up before its frame came, the confirmed take-offs' look indexes)."""
    looks, cases = _rec1()
    now = [0.0]

    class Facts(dict):
        def fact(self, name):
            return type("V", (), {"n": 24})()

    m = Motor(lambda k, up: None, lambda: True, Humanizer(0.0, 1), Humanize(seed=1), clock=lambda: now[0],
              style=Library(make_style(), seed=1), roles=ROLES, facts=Facts(FACTS, **{"us.takeoff_lag_s": HOST}),
              period=P)
    m.lateness = L
    win = HOST + 0.05 + P
    pending = sorted((c["t"], c["n_air"]) for c in cases)
    by_n = {lk["n"]: i for i, lk in enumerate(looks)}
    confirmed, early, idx, prev, seen_missed = 0, 0, [], None, 0
    for lk in looks:
        while pending and pending[0][0] <= lk["t"] - 0.0:
            t, n_air = pending.pop(0)
            m.expect.open.append({"what": "takeoff", "t": t, "until": t + win, "n_air": n_air})
        now[0] = lk["t"] + 0.02                 # the tick's own time
        m.tick(lk["t"] - L)
        for e in m.missed[seen_missed:]:
            early += by_n[e["n_air"]] >= by_n[lk["n"]]        # given up while its frame had not come yet
        seen_missed = len(m.missed)
        if lk["seen"] and prev is not None and prev["seen"] and prev["place"] == "stand" and lk["place"] == "air":
            e = m.confirm("takeoff", lk["t"] - L)
            if e is not None:
                confirmed += 1
                idx.append((by_n[lk["n"]], by_n.get(e["n_air"])))
        prev = lk
    return len(cases), confirmed, early, idx, looks


def test_the_replay_with_L_every_take_off_falls_inside_its_window():
    judged, confirmed, early, idx, _ = replay_takeoffs(L_REC)
    assert judged == 227 and confirmed == judged and early == 0
    assert all(a == b for a, b in idx)          # each confirmed by its own first air look


def _host_landing_offsets():
    """M3's run 2 (the host, JenkinsJob2 through the board): the landing predicted from a confirmed take-off (the first
    air frame - half a period + `us.air_s`) less the first standing frame after it, on level jumps seen throughout."""
    if not (M3_RUN2 / "ticks.jsonl").exists():
        pytest.skip("M3's run 2 is not on this PC")
    ck = json.loads((M3_RUN2 / "check.json").read_text(encoding="utf-8"))
    jk, air = ck["roles"]["jump"], ck["facts"]["us.air_s"]
    F = []
    for line in (M3_RUN2 / "ticks.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        u = (r.get("timings") or {}).get("us") or {}
        F.append({"t": r["obs"]["t"], "seen": bool(u.get("seen")), "place": u.get("place"), "y": u.get("y")})
    keys = [json.loads(x) for x in (M3_RUN2 / "keys.jsonl").read_text(encoding="utf-8").splitlines()]
    downs = [k["t"] for k in keys if k["key"] == jk and k["down"]]
    out = []
    for d in downs:
        i = next((i for i, f in enumerate(F) if f["t"] > d), None)
        if i is None or not F[i - 1]["seen"] or F[i - 1]["place"] != "stand":
            continue
        j = i
        while j < len(F) and F[j]["t"] - d <= 0.3 and F[j]["place"] != "air":
            j += 1
        if j >= len(F) or F[j]["place"] != "air" or F[j - 1]["place"] != "stand":
            continue
        k = _landing(F, j - 1, j)
        if k is not None:
            out.append(F[j]["t"] - P / 2 + air - F[k]["t"])
    return out


def test_the_replay_the_landing_predicted_from_a_take_off_is_as_on_the_host():
    """On the key clock: the predicted landing (the confirmed take-off's moved time - half a period + `us.air_s`)
    less the landing seen (its look's arrival - the recording's own lateness, 0.063) - its median within 0.015 s of
    the host's same number. With the run's L = 0 it is off by the recording's L."""
    host = statistics.median(_host_landing_offsets())
    L_run = statistics.median(c["lag"] for c in _rec1()[1][:12]) - HOST
    out = {}
    for L in (L_run, 0.0):
        _, _, _, idx, looks = replay_takeoffs(L)
        d = []
        for j, _ in idx:
            k = _landing(looks, j - 1, j)
            if k is not None:
                d.append((looks[j]["t"] - L) - P / 2 + FACTS["us.air_s"] - (looks[k]["t"] - L_REC))
        out[L] = (statistics.median(d), len(d))
    card, n = out[L_run]
    assert n >= 150 and abs(card - host) <= 0.015, (card, host, n)
    assert abs(out[0.0][0] - host) > 0.015          # (L = 0: off by L)


# ============================================================================== the card's loop, end to end
def _card_loop(tmp_path, monkeypatch, check, hotkey_after=None, delay=0.06):
    """`motor-check --card`'s loop with stand-ins: a card that gives a 60-a-second frame (its first 300 already in the
    past: the rate is known at once), a game window always found, a board whose keys reach the simulated game `delay`
    later (the card's lateness, on the game), the trackers' parts motor-check reads on that game, F8 after
    `hotkey_after` of its looks."""
    import threading
    import time
    from types import SimpleNamespace

    from neuro import keyboard, profile
    from neuro.card import source
    from neuro.config import Config
    from neuro.perception.perceiver import Observation
    from neuro.runtime import motor_card as MCARD
    from neuro.track import facts as registry
    from neuro.track.graph import AIR, STAND

    prof = profile.load("JenkinsJob2")
    roles = G.roles_of(prof)
    key_role = {k: r.split(":")[0] for r, k in roles.items()}
    game, lock, base, queue = Game(), threading.Lock(), [time.perf_counter()], []

    def now():
        return time.perf_counter() - base[0]

    def apply(upto):
        while queue and queue[0][0] <= upto:
            game.key(*queue.pop(0))

    class Board:
        ok, port, down, own_beat, beats = True, "COM-test", set(), True, 0

        def beat(self):
            self.beats += 1

        def send(self, key, up):
            with lock:
                (self.down.discard if up else self.down.add)(key)
                queue.append((max(now() + delay, game.t), key_role[key], not up))

        def release_all(self):
            for k in list(self.down):
                self.send(k, True)

        def mark(self):
            return (0, 0, 0, 0)

        def stats(self, mark=None):
            return "board: a stand-in"

    buf = bytes(source.W * source.H * 2)

    def frames():
        t = time.perf_counter()
        for k in range(300):                    # the card's last 5 s: its rate is known at once
            yield t - (300 - k) / 60.0, buf
        while True:
            t += 1 / 60.0
            time.sleep(max(0.0, t - time.perf_counter()))
            yield time.perf_counter(), buf

    class Finder:
        where = (100, 50)

        def __init__(self, reader, on_change=None, **kw):
            pass

        def start(self):
            return self

        def close(self):
            pass

    class Sight:
        def __init__(self):
            self.registry = registry.base(Config())
            registry.add_profile(self.registry, prof)
            g = SimpleNamespace(index={7: 0}, left=[game.left], right=[game.right],
                                surface_y=lambda ids, xs: [1000.0] * len(xs))
            self.us = SimpleNamespace(seen=True, place=SimpleNamespace(x=0.0, y=0.0, place=STAND, node=7, g=g))
            self.ours, self.our_events, self.shadow_error, self.parts, self.facts = None, [], None, {}, None
            self.picture, self.mob_tracker, self.seen_t, self.keys = None, None, [], []

        def observe(self, raw, t, cursor=None, keys=None):
            self.seen_t.append(t)
            self.keys.append(keys)
            with lock:
                at = now()
                apply(at)
                v = game.view(max(at, game.t))
            p = self.us.place
            p.x, p.y, p.place = v.x, v.y, AIR if v.place == "air" else STAND
            return Observation(t=t, me=(683.0, 400.0), scene_cam=(0.0, 0.0), cam=(0.0, 0.0), cam_src="exact",
                               mp=v.mp / v.mp_max, mp_now=v.mp, mp_max=v.mp_max, mp_potions=True, hp_now=100,
                               hp_max=100, hp_potions=True)

    sight = Sight()
    maps = SimpleNamespace(perceiver=lambda map_id, parity: (sight, None), warm=lambda *a: False)
    looks = [0]

    class Keys:
        def pressed(self, name):
            looks[0] += 1
            return hotkey_after is not None and looks[0] > hotkey_after

    board = Board()
    monkeypatch.setattr(keyboard, "_sender", board)
    monkeypatch.setattr(profile, "active", lambda: prof)
    monkeypatch.setattr(source, "Window", Finder)
    cfg = Config()
    cfg.motor.use = "new"
    cfg.perception.map_id = 10001011
    cfg.check = check
    code = MCARD.card_check(tmp_path, cfg, frames_every=0, frames=frames(), maps=maps, hotkeys=Keys(), view=False)
    out = next(p for p in tmp_path.iterdir() if p.is_dir())
    return code, out, sight, board, game


def test_the_card_loop_measures_L_then_moves_every_frames_time(tmp_path, monkeypatch):
    check = MotorCheck(only=("late", "jumps"), late_jumps=5, jumps=3, settle_s=0.2, pause_s=(0.1, 0.2), seconds=40.0)
    code, out, sight, board, game = _card_loop(tmp_path, monkeypatch, check)
    log = (out / "log.txt").read_text(encoding="utf-8")
    assert code == 0, log[-3000:]
    ck = json.loads((out / "check.json").read_text(encoding="utf-8"))
    L = ck["card"]["lateness"]
    assert ck["status"] == "ok" and ck["list"] == ["settle", "late", "place", "jumps", "end"]
    assert ck["card"]["late"]["took_off"] == 5 and 0.030 <= L <= 0.110 and ck["board"] is True
    assert 59.9 <= ck["card"]["rate"] <= 60.1 and ck["held_at_exit"] == [] and not board.down
    nums = ck["card"]["numbers"]
    assert nums["warmed"] == 8 and "n" in nums["gc"]             # the run's own perceiver warmed; collections frozen
    assert len(sight.seen_t) == nums["looks"] + 8 + nums["passed_at_the_switch"] * 0
    ticks = [json.loads(x) for x in (out / "ticks.jsonl").read_text(encoding="utf-8").splitlines()]
    before = [r for r in ticks if r["timings"]["L"] is None]
    after = [r for r in ticks if r["timings"]["L"] is not None]
    assert before and after and all(r["mode"] in ("settle", "late") for r in before)
    assert all(abs(r["obs"]["t"] - r["timings"]["arrival"]) < 1e-3 for r in before)
    assert all(abs(r["obs"]["t"] - (r["timings"]["arrival"] - L)) < 1e-3 for r in after)
    assert all(b > a for a, b in zip(sight.seen_t, sight.seen_t[1:]))       # the times handed on never go back
    n_before = len(before) + 8                                   # (the 8 warming looks first)
    assert all(k is None for k in sight.keys[:n_before]) and any(sight.keys[n_before:])   # our keys: only from L on
    assert ck["confirmed"]["takeoff"] >= 3 and not [m for m in ck["missed"] if m["phase"] != "late"]
    assert "the card's lateness L =" in log and "set for the rest of the run" in log
    aft = [r for r in ticks if r["mode"] == "after"]
    assert len(aft) >= 60 and all(r["timings"]["down"] == [] and r["timings"]["L"] == round(L, 4) for r in aft)


def test_f8_here_stops_the_card_loop_and_lets_go_of_everything(tmp_path, monkeypatch):
    check = MotorCheck(only=("walk",), late_jumps=3, walk_s=3.0, settle_s=0.2, pause_s=(0.1, 0.2), seconds=40.0)
    code, out, sight, board, game = _card_loop(tmp_path, monkeypatch, check, hotkey_after=200)
    ck = json.loads((out / "check.json").read_text(encoding="utf-8"))
    assert code == 2 and ck["status"].startswith("stopped by F8") and not board.down and ck["held_at_exit"] == []
    keys = [json.loads(x) for x in (out / "keys.jsonl").read_text(encoding="utf-8").splitlines()]
    assert any(k["key"] in ("left", "right") and k["down"] for k in keys)     # it was walking when F8 came
    ticks = [json.loads(x) for x in (out / "ticks.jsonl").read_text(encoding="utf-8").splitlines()]
    aft = [r for r in ticks if r["mode"] == "after"]
    xs = [r["timings"]["us"]["x"] for r in aft]
    assert len(aft) >= 60 and all(r["timings"]["down"] == [] for r in aft)
    assert max(xs[30:]) - min(xs[30:]) < 1.0                                  # standing still 1 s after F8


def test_the_cli_card_needs_the_board_and_names_a_busy_port(monkeypatch, tmp_path, capsys):
    from neuro import leonardo, profile
    from neuro.__main__ import main
    from neuro.runtime import motor_card as MCARD
    got = {}
    monkeypatch.setattr(profile, "_active", dict(profile._active))
    monkeypatch.setattr("neuro.procperf.prefer_performance", lambda: "")
    monkeypatch.setattr(MCARD, "card_check", lambda out, cfg, **kw: got.update(cfg=cfg) or 0)
    with pytest.raises(SystemExit) as e:                    # SendInput would type on this PC
        main(["motor-check", str(tmp_path), "--character", "Neuralz", "--card"])
    assert e.value.code == 2 and "add --arduino" in capsys.readouterr().err and not got

    def busy(port, **kw):                                   # pyserial's error for a port another program holds
        raise OSError(f"could not open port '{port}': PermissionError(13, 'Access is denied.', None, 5)")

    monkeypatch.setattr(leonardo, "Leonardo", busy)
    with pytest.raises(SystemExit) as e:
        main(["motor-check", str(tmp_path), "--character", "Neuralz", "--card", "--arduino", "COM8"])
    err = capsys.readouterr().err
    assert e.value.code == 2 and "BUSY" in err and "neuro forward" in err and "nothing was pressed" in err and not got
    with pytest.raises(SystemExit):                         # the part `late` is the card's
        main(["motor-check", str(tmp_path), "--character", "Neuralz", "--only", "late"])


def test_the_cards_rate_is_not_moved_by_a_burst_of_late_arrivals():
    """2026-12-20, M4b's first live run: the main thread loading a map held the interpreter, the reader thread got the
    frames late and then in bursts - counting the gaps by the beat read 67.33 a second on a card at 60.01."""
    from neuro.runtime.motor_card import card_rate
    rng = np.random.default_rng(3)
    t = 100.0 + np.arange(301) / 60.0 + rng.normal(0, 0.0003, 301)
    late = t.copy()
    for start in (40, 120, 200, 260):           # the reader starved 100 ms, then the frames come in a burst
        late[start:start + 6] = t[start + 6] + np.arange(6) * 0.0005
    assert card_rate(list(t)) == pytest.approx(60.0, abs=0.02)
    assert 59.9 <= card_rate(list(late)) <= 60.1
    assert card_rate(list(100.0 + np.arange(301) / 61.3)) == pytest.approx(61.3, abs=0.01)
    assert card_rate(list(t[:300])) is None


def test_a_short_press_of_the_stop_key_is_not_missed_between_two_looks():
    """The stop key looked at on its own thread every 5 ms: a 20 ms press between two looks (33 ms apart) is kept."""
    import time
    from neuro.runtime.motor_card import KeyWatch
    down = [False]
    w = KeyWatch(["f8"], key_down=lambda vk: down[0]).start()
    try:
        assert not w.pressed("f8")
        down[0] = True
        time.sleep(0.02)
        down[0] = False
        time.sleep(0.03)                        # the next look comes after the key is up again
        assert w.pressed("f8") and not w.pressed("f8")
    finally:
        w.close()
