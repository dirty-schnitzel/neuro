"""A hunt on the second PC (neuro/card/hunt.py, PLAN-card-hunt step 2, gate G2's tests) on M4b's stand-ins: `serve --card
--arduino` with the board on a fake serial port whose keys reach the simulated game (tests/test_motor_check.Game) a
card's lateness later, a card of 60 frames a second whose last 300 are already there (its rate known at once), the game
window always found, a perceiver that reads the simulated game. The real program, the real hands (card/hands.py), the
real Motor and the real utility brain. Each case: the owners in board.jsonl never down together, nothing of the bot
written after a stop; the host unchanged is shown by tests/test_hunt_utility.py, test_motor_card.py's golden Motor and
tools/dash/same_decisions.py. Also `Situation.late` alone, and L's jumps."""
import json
import threading
import time
from types import SimpleNamespace

import numpy as np
import pytest

from neuro import profile
from neuro.card import hunt as HUNT
from neuro.card import live, source
from neuro.card.hands import BoardLog, Hands, check_board
from neuro.config import Config
from neuro.leonardo import CODES
from neuro.perception.facts import FrameFacts
from neuro.perception.perceiver import Observation
from neuro.runtime import hunt_utility
from neuro.track import facts as F
from neuro.track.graph import AIR, STAND
from test_leonardo import link
from test_motor_check import Game
from test_utility_combat import Floor, combat_style

CHARACTER = "JenkinsJob2"
MAP = 100000000
NAME = {v: k for k, v in CODES.items()}


class Ctx:
    """One test's world: the game, the board's keys on their way to it, the hunts, the script run at each hunt look."""

    def __init__(self, script, delay=0.06, f7_at=15, hp=lambda t: 500, seconds=2.8):
        self.game, self.lock, self.queue, self.base = Game(x=1000.0, left=0.0, right=2000.0), threading.Lock(), [], None
        self.script, self.delay, self.f7_at, self.hp, self.seconds = script, delay, f7_at, hp, seconds
        self.hunts, self.lie, self.looks, self.hunt_looks = [], False, 0, 0
        self.done = threading.Event()

    def now(self):
        return time.perf_counter() - self.base

    def apply(self, upto):
        while self.queue and self.queue[0][0] <= upto:
            self.game.key(*self.queue.pop(0))


class Sight:
    """The CardPerceiver's stand-in: the tracker's parts the brain and the hunt read, us from the simulated game."""

    def __init__(self, ctx, hunting):
        cfg = Config()
        self.ctx, self.hunting = ctx, hunting
        self.registry = F.base(cfg)
        prof = profile.load(CHARACTER)
        F.add_profile(self.registry, prof)
        self.profile_watch = SimpleNamespace(profile=prof)
        self.mob_tracker = SimpleNamespace(records=[])
        g = Floor(0.0, 2000.0, 1000.0)
        g.spawn_kind = np.zeros(0, np.int64)        # (no spawn points: the brain's start rate from the style)
        self.kit = SimpleNamespace(graph=g)
        self.place = SimpleNamespace(x=0.0, y=0.0, place=STAND, node=7, g=self.kit.graph)
        self.us = SimpleNamespace(seen=True, place=self.place, state=self.state)
        self.our_events, self.mob_events, self.buffs, self.shadow_error = [], [], None, None
        self.parts, self.facts, self.picture, self.got, self.v = {}, None, None, [], None

    def state(self):
        v = self.v
        return {"x": v.x, "y": v.y, "seen": True, "place": v.place, "node": 7, "from_node": 7, "facing": 1,
                "act": "stand", "hp": [self.ctx.hp(v.t), 510], "mp": [v.mp, v.mp_max], "exp": 1000, "slots": {}}

    def observe(self, raw, t, cursor=None, keys=None):
        c = self.ctx
        self.got.append((t, keys))
        with c.lock:
            at = c.now()
            c.apply(at)
            self.v = v = c.game.view(max(at, c.game.t))
        self.place.x, self.place.y, self.place.place = v.x, v.y, AIR if v.place == "air" else STAND
        self.facts = FrameFacts(t=t)
        self.facts.lie = (c.lie, 0.9, None)
        if self.hunting:
            c.hunt_looks += 1
            c.script(c, c.hunt_looks)
            if c.hunt_looks == 900:                 # (a test's cap: 30 s)
                c.hands.keys.inject("f8")
        else:
            c.looks += 1
            if c.looks == c.f7_at and not c.hunts:
                c.hands.keys.inject("f7")
        return Observation(t=t, me=(683.0, 400.0), scene_cam=(0.0, 0.0), cam=(0.0, 0.0), cam_src="exact",
                           mp=v.mp / v.mp_max, mp_now=v.mp, mp_max=v.mp_max, mp_potions=True, hp_now=c.hp(v.t),
                           hp_max=510, hp_potions=True, lie_detector=c.lie, exp_points=1000)


class Maps:
    def __init__(self, ctx):
        self.ctx, self.made = ctx, 0

    def picture(self, raw, at):
        return np.zeros((4, 4, 3), np.uint8)

    def which(self, pictures):
        return SimpleNamespace(map_id=MAP, why="")

    def warm(self, *a):
        return False

    def perceiver(self, map_id, parity):
        self.made += 1
        return Sight(self.ctx, hunting=bool(self.ctx.hunts) and self.ctx.hunts[-1].status is None), None


class Finder:
    where = (100, 50)

    def __init__(self, reader, on_change=None, **kw):
        pass

    def start(self):
        return self

    def close(self):
        pass


def frames():
    buf = bytes(source.W * source.H * 2)
    t = time.perf_counter()
    for k in range(300):                        # the card's last 5 s: its rate is known at once
        yield t - (299 - k) / 60.0, buf         # (the last of them now: no frame missing)
    while True:
        t += 1 / 60.0
        time.sleep(max(0.0, t - time.perf_counter()))
        yield t, buf                            # (its beat: a thread held up here is no card's fault)


def serve(tmp_path, monkeypatch, script, owner="user", dash=None, beeps=lambda: None, **kw):
    """The program with a hunt asked at the observing run's `f7_at`th look -> (rc, ctx, said, board lines, hands)."""
    ctx = Ctx(script, **kw)
    ctx.base = time.perf_counter()
    leo, ser, _ = link(clock=time.perf_counter)
    hands = Hands(leo, BoardLog(tmp_path / "board.jsonl"), lambda s: None, owner=owner, signal=None)
    ctx.hands, ctx.leo = hands, leo
    prof = profile.load(CHARACTER)
    from neuro.motor import gestures as G
    key_role = {k: r.split(":")[0] for r, k in G.roles_of(prof).items()}
    wrote = leo.on_write

    def on_write(op, a, by):                    # the board's key reaches the game a card's lateness later
        wrote(op, a, by)
        with ctx.lock:
            at = ctx.now() + ctx.delay
            if op in "DU":
                role = key_role.get(NAME.get(a))
                if role:
                    ctx.queue.append((max(at, ctx.game.t), role, op == "D"))
            elif op == "R":
                for role in list(ctx.game.down):
                    ctx.queue.append((max(at, ctx.game.t), role, False))
    leo.on_write = on_write

    class Recorded(HUNT.Hunt):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            ctx.hunts.append(self)

    monkeypatch.setattr(HUNT, "Hunt", Recorded)
    monkeypatch.setattr(source, "Window", Finder)
    monkeypatch.setattr(profile, "_active", {"name": CHARACTER, "key": None, "profile": None})
    monkeypatch.setattr(hunt_utility.styles, "load", lambda name: combat_style())
    cfg = Config()
    cfg.utility.use = True
    cfg.perception.map_id = MAP
    cfg.check.late_jumps, cfg.check.settle_s = 3, 0.2
    said = []
    rc = live.serve_card(tmp_path / "out", cfg, seconds=ctx.seconds, frames=frames(), view=False, maps=Maps(ctx),
                         say=said.append, rendezvous=tmp_path / "rv.json", hands=hands, alarm=lambda on: None,
                         stop_alarm=beeps, dash_prefix=dash)
    board = [json.loads(x) for x in (tmp_path / "board.jsonl").read_text(encoding="utf-8").splitlines()]
    return rc, ctx, said, board, hands


def after_L(ctx, n_after, act):
    """A script: `act(ctx, k)` at the k-th look after L was set (k from 1)."""
    def script(c, i):
        h = c.hunts[-1]
        m = getattr(h, "motor", None)
        if m is None or not m.lateness:
            return
        c.k = getattr(c, "k", 0) + 1
        act(c, c.k)
    return script


def hunt_ticks(tmp_path):
    run = next(p for p in (tmp_path / "out").iterdir() if "_card_hunt_" in p.name)
    return run, [json.loads(x) for x in (run / "ticks.jsonl").read_text(encoding="utf-8").splitlines()]


def bot_after(board, t):
    return [r for r in board if r.get("by") == "bot" and r["t"] > t and r.get("op") == "D"]


def quiet_after_the_hunt(board):
    """G2: nothing of the bot's written after the hunt's end, and the program went on 2 s and more after it."""
    end = [r["t"] for r in board if "switch" in r and r["switch"][0] == "bot"][-1]
    assert not [r for r in board if r.get("by") == "bot" and r["t"] > end and "op" in r]
    last = max(r["t"] for r in board if "t" in r)
    assert last - end >= 2.0, last - end


def switch_t(board, why):
    return [r["t"] for r in board if "switch" in r and r.get("why") == why]


# ============================================================================== the hunt, Control, Stop
def test_a_hunt_measures_L_hunts_hands_control_back_and_forth_and_stops_with_the_owner_as_before(tmp_path,
                                                                                                  monkeypatch):
    def act(c, k):
        if k in (20, 50):
            c.hands.keys.inject("printscreen")                          # Control on, then off
        if k == 80:
            c.hands.keys.inject("f8")
    rc, ctx, said, board, hands = serve(tmp_path, monkeypatch, after_L(None, 0, act))
    h = ctx.hunts[0]
    assert rc == 0 and h.status == "stopped by F8", h.status
    got = check_board(board)
    assert got["ok"], got
    sw = [r["switch"] for r in board if "switch" in r]
    assert sw[:4] == [["user", "bot"], ["bot", "user"], ["user", "bot"], ["bot", "user"]]   # hunt, on, off, the end
    assert hands.owner == "user"                                          # as before the hunt
    # nothing of the bot written while Control was on, nor after the stop
    on, off = switch_t(board, "control")
    assert not [r for r in board if r.get("by") == "bot" and on < r["t"] < off and "op" in r]
    quiet_after_the_hunt(board)
    run, ticks = hunt_ticks(tmp_path)
    modes = [r["mode"] for r in ticks]
    assert modes[0] == "LATE" and "CONTROL" in modes and modes[-1] == "AFTER"
    L = h.numbers["L"]
    assert 0.030 <= L <= 0.110 and h.numbers["late"]["jumps"] and len(h.numbers["late"]["jumps"]) == 3
    brain = [r for r in ticks if r["mode"] not in ("LATE", "CONTROL", "AFTER")]
    assert brain and all(r["timings"]["L"] == round(L, 4) for r in brain)
    assert all(abs(r["obs"]["t"] - (r["timings"]["arrival"] - L)) < 1e-3 for r in brain)
    assert all(r["timings"]["u"] is not None and "age_ms" in r["timings"] for r in brain)
    late = [r for r in ticks if r["mode"] == "LATE"]
    assert all(r["timings"]["L"] is None and abs(r["obs"]["t"] - r["timings"]["arrival"]) < 1e-3 for r in late)
    log = (run / "log.txt").read_text(encoding="utf-8")
    assert "CONTROL ON" in log and "CONTROL OFF" in log and "the card's lateness L =" in log
    aft = [r for r in ticks if r["mode"] == "AFTER"]
    assert len(aft) >= 60 and all(r["timings"]["down"] == [] and r["timings"]["us"] for r in aft)   # 3 s, nothing down
    xs = [r["timings"]["us"]["x"] for r in aft[15:]]
    assert max(xs) - min(xs) < 1.0                                        # standing from 0.5 s after the stop
    assert "the owner of the keys now user" in log
    # C7: polled at every look of the hunt - never a gap longer than a few looks
    assert h.numbers["polls"]["gap_max_ms"] < 150, h.numbers["polls"]
    assert ctx.leo.on_write is not None and not ctx.leo.down


def test_control_in_the_middle_of_Ls_jumps_makes_them_again_once_it_is_off(tmp_path, monkeypatch):
    def script(c, i):
        if i in (20, 50):
            c.hands.keys.inject("printscreen")
        m = c.hunts[-1].motor
        if m.lateness:
            c.k = getattr(c, "k", 0) + 1
            if c.k == 20:
                c.hands.keys.inject("f8")
    rc, ctx, said, board, hands = serve(tmp_path, monkeypatch, script)
    h = ctx.hunts[0]
    assert h.status == "stopped by F8" and 0.030 <= h.numbers["L"] <= 0.110
    run, ticks = hunt_ticks(tmp_path)
    log = (run / "log.txt").read_text(encoding="utf-8")
    assert "L's jumps begin again" in log and check_board(board)["ok"]
    on, off = switch_t(board, "control")
    assert not [r for r in board if r.get("by") == "bot" and on < r["t"] < off and "op" in r]


def test_the_brain_gets_the_card_lateness_and_the_tracker_no_keys_before_it(tmp_path, monkeypatch):
    def act(c, k):
        if k == 30:
            c.hands.keys.inject("f8")
    rc, ctx, said, board, hands = serve(tmp_path, monkeypatch, after_L(None, 0, act))
    h = ctx.hunts[0]
    per = next(p for p in [h.per])
    L = h.numbers["L"]
    assert h.body.brain.look.late == pytest.approx(L) and h.motor.lateness == pytest.approx(L)
    warmed = h.numbers["warmed"]
    got = per.got[warmed:]
    first = next(i for i, g in enumerate(got) if g[1] is not None)
    assert first >= 10 and all(g[1] is None for g in got[:first])        # the jumps' looks: no keys of ours ...
    assert all(g[1] is not None for g in got[first:])                    # ... from L on, our keys (each look's list)
    assert all(b[0] > a[0] for a, b in zip(got, got[1:]))                 # the times handed on never go back


# ============================================================================== the stops that hand the keys elsewhere
def test_a_lie_detector_stops_the_hunt_and_gives_the_keyboard_to_the_user(tmp_path, monkeypatch):
    def act(c, k):
        if k == 20:
            c.lie = True
        if k == 40:
            c.lie = False
    rc, ctx, said, board, hands = serve(tmp_path, monkeypatch, after_L(None, 0, act), owner="pc1")
    h = ctx.hunts[0]
    assert h.status == "STOPPED: lie detector" and hands.owner == "user"
    assert check_board(board)["ok"]
    t = [r["t"] for r in board if r.get("switch") == ["bot", "user"]][0]
    assert not bot_after(board, t)
    quiet_after_the_hunt(board)


def test_a_lost_board_ends_the_hunt_by_the_guard_and_the_keys_are_this_pcs(tmp_path, monkeypatch):
    def act(c, k):
        if k == 20:
            c.leo.down.add("left")                                        # (a key down as it goes)
            c.leo._lose("a test: the cable")
    rc, ctx, said, board, hands = serve(tmp_path, monkeypatch, after_L(None, 0, act))
    h = ctx.hunts[0]
    assert h.status.startswith("stopped by the guard: the link to the board is lost"), h.status
    assert hands.owner == "pc1" and hands.lost
    run, ticks = hunt_ticks(tmp_path)
    assert "nothing is pressed again" in (run / "log.txt").read_text(encoding="utf-8")


def test_the_alarm_of_a_lost_window_holds_up_neither_the_switch_nor_the_looks_after(tmp_path, monkeypatch):
    """The HDMI cable, live 2026-12-21: the owner changed 1.5 s late, after the alarm's beeps, with no poll and no look."""
    lost, played = [], []

    def act(c, k):
        if k == 20:
            lost.append(time.perf_counter())
            f = c.hunts[-1].finder
            f.where = None
            threading.Timer(1.0, lambda: setattr(f, "where", Finder.where)).start()      # (plugged in again)

    def beeps():
        time.sleep(1.5)
        played.append(time.perf_counter())
    rc, ctx, said, board, hands = serve(tmp_path, monkeypatch, after_L(None, 0, act), beeps=beeps)
    h = ctx.hunts[0]
    assert h.status.startswith("stopped by the guard: the game window is not seen"), h.status
    assert switch_t(board, "the hunt ended")[0] - lost[0] < 0.3 and hands.owner == "pc1"
    assert h.numbers["polls"]["gap_max_ms"] < 500 and played


def test_the_brains_own_stop_gives_the_keys_back_as_they_were(tmp_path, monkeypatch):
    def act(c, k):
        if k == 20:                             # the brain's own stop (out of potions, HP critical: its reason)
            brain = c.hunts[-1].body.brain
            brain.step = lambda *a, **kw: ([], "a test: the brain stops")
    rc, ctx, said, board, hands = serve(tmp_path, monkeypatch, after_L(None, 0, act), owner="pc1")
    h = ctx.hunts[0]
    assert h.status == "STOPPED: a test: the brain stops", h.status
    assert hands.owner == "pc1" and check_board(board)["ok"]
    quiet_after_the_hunt(board)


def test_a_hunt_without_the_utility_brain_or_with_the_guard_false_is_refused_and_nothing_is_pressed(tmp_path,
                                                                                                      monkeypatch):
    monkeypatch.setattr(live.Panel, "__init__", _panel_hunts(live.Panel.__init__))
    rc, ctx, said, board, hands = serve(tmp_path, monkeypatch, lambda c, i: None, delay=0.06)
    h = ctx.hunts[0]
    assert h.status.startswith("not started: the guard"), h.status
    assert not [r for r in board if r.get("by") == "bot"] and hands.owner == "pc1"    # (the board lost: this PC's)


def _panel_hunts(init):
    """The guard false at the hunt's start: the board lost just before F7 (the hook's F7 still noted)."""
    def wrapped(self, sh, say, hands=None, hunts=False):
        init(self, sh, say, hands, hunts)
        real = self._observing

        def observing(keys):
            if keys._n.get("f7"):
                hands.leo._ok = False
            real(keys)
        self._observing = observing
    return wrapped


# ============================================================================== the dashboard's commands
@pytest.fixture
def dash():
    import os
    from neuro.dash import channel as C
    prefix = f"neuro.dash.test.{os.getpid()}.cardhunt{next(_dash_n)}"
    cmds = {"prefix": prefix, "C": C}
    yield cmds
    for x in cmds.get("open", ()):
        x.close()


_dash_n = iter(range(1000))


def test_the_dashboards_hunt_control_stop_and_the_snapshot_with_L_at_its_top(tmp_path, monkeypatch, dash):
    C = dash["C"]
    snaps = []

    def act(c, k):
        if "cmd" not in dash:
            dash["cmd"] = C.Commands(dash["prefix"])
            dash["reader"] = r = C.Reader(dash["prefix"], retry_s=0)
            r.attach()
            dash["open"] = [dash["reader"]]
        if k == 20:
            dash["cmd"].send("control", "on")
        if k == 30:
            dash["cmd"].send("control", "on")                             # on again: nothing
        if k == 45:
            dash["cmd"].send("control", "off")
        if k in (25, 60):
            got = dash["reader"].state()
            if got:
                snaps.append(json.loads(got[2]))
        if k == 70:
            dash["cmd"].send("stop")
    rc, ctx, said, board, hands = serve(tmp_path, monkeypatch, after_L(None, 0, act), dash=dash["prefix"])
    h = ctx.hunts[0]
    assert h.status == "stopped by the dashboard's Stop", h.status
    sw = [r["switch"] for r in board if "switch" in r]
    assert sw[:4] == [["user", "bot"], ["bot", "user"], ["user", "bot"], ["bot", "user"]], sw
    assert check_board(board)["ok"]
    quiet_after_the_hunt(board)
    hunting = [s for s in snaps if s.get("mode") not in ("OBSERVE", None)]
    assert hunting and all(isinstance(s.get("L"), float) and 0.03 <= s["L"] <= 0.11 and "age_ms" in s
                           for s in hunting if s["mode"] != "END"), snaps


def test_abort_makes_the_keys_this_pcs_at_once_and_ends_the_hunt(tmp_path, monkeypatch, dash):
    C = dash["C"]

    def act(c, k):
        if "cmd" not in dash:
            dash["cmd"] = C.Commands(dash["prefix"])
        if k == 25:
            dash["t_abort"] = time.perf_counter()
            n = dash["cmd"].send("abort")
            r = C.Reader(dash["prefix"], retry_s=0)
            r.attach()

            def acked():                                                  # when the bot's ack reaches the abort
                while r.bot()["ack"] < n and time.perf_counter() - dash["t_abort"] < 10:
                    time.sleep(0.002)
                dash["ack_s"] = time.perf_counter() - dash["t_abort"]
                r.close()
            threading.Thread(target=acked, daemon=True).start()
    rc, ctx, said, board, hands = serve(tmp_path, monkeypatch, after_L(None, 0, act), dash=dash["prefix"])
    h = ctx.hunts[0]
    assert h.status.startswith("aborted by the dashboard"), h.status
    assert hands.owner == "pc1" and check_board(board)["ok"]
    quiet_after_the_hunt(board)
    t = switch_t(board, "abort")[0]
    alls = [r for r in board if r.get("op") == "R" and r["t"] >= t]
    sent = [r["sent"] for r in board if r.get("command") == "abort"]
    assert sent and abs(sent[0] - dash["t_abort"]) < 0.002              # the command's own time, in board.jsonl
    assert alls and alls[0]["t"] - sent[0] < 0.07                        # the all-up within 0.07 s of the command
    assert dash["ack_s"] < 1.0, dash["ack_s"]                            # acked at the keys up, not after the 3 s of looks
    assert not bot_after(board, t)


# ============================================================================== Situation.late
def _look(late, pending=(), free_at=-1.0, walk=None):
    from neuro.brain.utility.situation import Look
    from test_utility_combat import rig
    c, look, f = rig()
    look.late = late
    if walk:
        look.body.held.add(walk)
        look.body.walk, look.body.walk_from = {"left": -1, "right": 1}[walk], 0.0
    exp = SimpleNamespace(swing_until=free_at, air_until=-1.0, facing=1, walking=0, pending=list(pending))
    us = {"x": 500.0, "y": 300.0, "seen": True, "place": "stand", "node": 7, "from_node": 7, "facing": 1,
          "act": "stand", "hp": [500, 510], "mp": [300, 414], "exp": 1000, "slots": {}, "vx": 0.0}
    return look.of(10.0, us, [], [], [], 1.0, 1.0, None, exp), look


def test_with_no_lateness_the_situation_is_the_hosts_and_now_is_t():
    s, _ = _look(0.0)
    assert s.now == s.t == 10.0 and s.late == 0.0


def test_a_free_body_is_handed_over_L_later_so_a_walk_forecast_goes_L_further():
    s0, _ = _look(0.0, walk="right")
    s1, _ = _look(0.07, walk="right")
    assert s1.now == pytest.approx(10.07)
    assert s1.x_cast > s0.x_cast                                           # the walk goes on L more
    assert s1.x_off[1] - s0.x_off[1] > 0                                   # a moving jump-shot takes off further on


def test_a_body_busy_past_now_is_bridged_by_the_keys_as_on_the_host():
    s0, _ = _look(0.0, free_at=10.3)
    s1, _ = _look(0.07, free_at=10.3)
    assert s1.x_off == s0.x_off and s1.x_cast == s0.x_cast


def test_the_walk_key_the_motor_sent_after_the_frame_counts():
    s, _ = _look(0.07, pending=[{"t": 10.02, "key": "left", "down": True}])
    assert s.walk == -1
    s, _ = _look(0.07, pending=[{"t": 10.02, "key": "right", "down": False}], walk="right")
    assert s.walk == 0
    s, _ = _look(0.0, pending=[{"t": 10.02, "key": "left", "down": True}])
    assert s.walk == 0                                                     # the host: the keys up to the frame only


# ============================================================================== L's jumps
class _Motor:
    def __init__(self):
        self.roles, self.played, self.released = {"jump": "space"}, [], 0

    def held(self):
        return set()

    def play(self, intent):
        self.played.append(intent)
        return SimpleNamespace(refused=False)

    def release_all(self):
        self.released += 1


def _jumps(c, lag, hp_during=None, n=3, dead=(), hp_after=None):
    """Drive Lateness through `n` jumps: each key sent, the take-off seen `lag` later; `hp_during`: the HP seen in the
    air on those jumps (by count); `dead`: the jumps whose key shows no take-off, `hp_after`: the HP 0.3 s after such a key
    (a mob's knock-back took the jump: live, 2026-12-21)."""
    m, said = _Motor(), []
    late = HUNT.Lateness(m, c, said.append)
    t, k, j = 0.0, 0, 0
    phase = "stand"
    hp = 500
    for _ in range(4000):
        t += 1 / 30
        keys = []
        if len(m.played) > j and phase == "stand":
            j = len(m.played)
            key_t = t
            keys = [{"t": key_t, "key": "space", "down": True}]
            phase = "wait"
        if phase == "wait" and j in dead:
            if t >= key_t + 0.3:
                hp = (hp_after or {}).get(j, hp)
            if len(m.played) > j:
                phase = "stand"
        elif phase == "wait" and t >= key_t + lag:
            phase, air_t = "air", t
            hp = (hp_during or {}).get(j, hp)
        if phase == "air" and t >= air_t + 0.56:
            phase = "stand"
        v = SimpleNamespace(t=t, seen=True, place="air" if phase == "air" else "stand")
        if late.step(v, keys, hp):
            return late, said, m
    raise AssertionError("L's jumps never ended")


def test_L_is_the_median_take_off_less_the_hosts_and_a_jump_with_a_hit_is_made_again():
    c = Config().check
    c.late_jumps, c.settle_s = 3, 0.2
    late, said, m = _jumps(c, 0.12, hp_during={2: 400})
    assert late.L is not None and 0.030 <= late.L <= 0.110
    assert late.again == 1 and len(m.played) == 4 and any("made again" in s for s in said)


def test_a_jump_a_mobs_hit_took_is_made_again_and_a_key_with_no_effect_and_no_hit_stops_the_hunt():
    c = Config().check
    c.late_jumps, c.settle_s = 3, 0.2
    late, said, m = _jumps(c, 0.12, dead={2}, hp_after={2: 480})
    assert late.why is None and late.L is not None
    assert late.again == 1 and len(m.played) == 4 and any("made again" in s for s in said)
    late, said, m = _jumps(c, 0.12, dead={2})
    assert late.L is None and "showed no take-off" in late.why and len(m.played) == 2


def test_L_outside_its_band_stops_the_hunt():
    c = Config().check
    c.late_jumps, c.settle_s = 3, 0.2
    late, said, m = _jumps(c, 0.25)
    assert late.L is None and "stop rule 4" in late.why and m.released
