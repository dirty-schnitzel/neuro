"""The keys' owner in `serve --card --arduino` (neuro/card/hands.py, PLAN-card-hunt C1-C3): the switch, board.jsonl,
the program's own keys through the hook, the user's keys into a run's keys.jsonl - on a fake serial port."""
import json
import random
import threading

from neuro.card.hands import (KINDS, PROGRAM_VK, BoardLog, Hands, check_board)
from neuro.forward import LLKHF_EXTENDED, LLKHF_UP
from neuro.keyboard import EXTENDED, SCAN
from neuro.leonardo import CODES
from test_forward import Clock
from test_leonardo import link

Q, LEFT, RIGHT, SPACE = (SCAN["q"], False), (EXTENDED["left"], True), (EXTENDED["right"], True), (SCAN["space"], False)
VK = {v: k for k, v in PROGRAM_VK.items()}


def rig(owner="user", path=None):
    clock = Clock()
    leo, ser, _ = link(clock=clock)
    said = []
    hands = Hands(leo, BoardLog(path, clock=clock), said.append, owner=owner, clock=clock, signal=None)
    return hands, leo, ser, clock, said


def press(hands, key, up):
    """One key event of the user's keyboard through the hook's rule -> swallowed?"""
    scan, ext = key
    return hands.hook.handle(0, scan, (LLKHF_EXTENDED if ext else 0) | (LLKHF_UP if up else 0))


def program(hands, name, up=False):
    return hands.hook.handle(VK[name], 0x37 if name == "printscreen" else 0, LLKHF_UP if up else 0)


def keyed(ser):
    return [f for f in ser.frames() if f[0] in "DUR"]


# ---- the owner and the switch -------------------------------------------------------------------------------
def test_the_user_types_while_the_owner_is_user_and_the_bot_is_refused():
    hands, leo, ser, clock, _ = rig("user")
    assert press(hands, Q, False) is True and keyed(ser) == [("D", ord("q"), 0)]
    assert hands.bot.send("left", False) is False                     # not the bot's turn: nothing written
    assert keyed(ser) == [("D", ord("q"), 0)] and hands.bot.refused == 1


def test_a_switch_lets_go_of_the_leaving_owners_keys_then_the_all_up_then_the_new_owner():
    hands, leo, ser, clock, _ = rig("user")
    press(hands, LEFT, False)
    ser.out.clear()
    assert hands.switch("bot", "test") is True
    assert keyed(ser) == [("U", CODES["left"], 0), ("R", 0, 0)]
    assert press(hands, LEFT, False) is False                          # the user's keys: this PC's now
    assert hands.bot.send("right", False) is True
    ser.out.clear()
    hands.switch("user", "test")
    assert keyed(ser) == [("R", 0, 0)] and not leo.down and not leo.user
    assert hands.bot.send("right", True) is False                      # a late key of the bot: never written
    assert keyed(ser) == [("R", 0, 0)]


def test_the_same_owner_again_is_no_switch():
    hands, leo, ser, clock, _ = rig("pc1")
    ser.out.clear()
    assert hands.switch("pc1") is False and ser.frames() == []


def test_control_outside_a_hunt_switches_user_and_pc1_and_says_so():
    hands, leo, ser, clock, said = rig("user")
    hands.control()
    assert hands.owner == "pc1" and "this PC" in said[-1]
    hands.control()
    assert hands.owner == "user" and "second PC" in said[-1]


def test_every_command_is_logged_with_who_made_it_and_the_owner(tmp_path):
    p = tmp_path / "board.jsonl"
    hands, leo, ser, clock, _ = rig("user", p)
    press(hands, Q, False)
    hands.switch("pc1", "Print Screen")
    leo.beat()
    hands.close()
    lines = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()]
    assert "t0" in lines[0] and "epoch" in lines[0] and lines[0]["owner"] == "user"
    cmds = [(r.get("op"), r.get("by"), r.get("owner")) for r in lines if "op" in r]
    assert cmds[:4] == [("D", "user", "user"), ("U", "user", "user"), ("R", "switch", "user"), ("H", "beat", "pc1")]
    assert any(r.get("switch") == ["user", "pc1"] and r["why"] == "Print Screen" for r in lines)
    assert check_board(lines)["ok"]


# ---- never both: the gate's 2,000 interleavings -------------------------------------------------------------
KEYS = [Q, LEFT, RIGHT, SPACE]
BOT_KEYS = ["q", "left", "right", "space"]


def _one_interleaving(rnd: random.Random):
    hands, leo, ser, clock, _ = rig(rnd.choice(["user", "bot", "pc1"]))
    held = set()
    for _ in range(rnd.randint(10, 60)):
        clock.t += rnd.random() * 0.05
        r = rnd.random()
        if r < 0.35:
            key = rnd.choice(KEYS)
            up = key in held and rnd.random() < 0.6
            (held.discard if up else held.add)(key)
            press(hands, key, up)
        elif r < 0.7:
            hands.bot.send(rnd.choice(BOT_KEYS), rnd.random() < 0.4)
        elif r < 0.78:
            hands.bot.release_all()
        elif r < 0.9:
            hands.switch(rnd.choice(["user", "bot", "pc1"]), "random")
        else:
            program(hands, "printscreen")
            program(hands, "printscreen", up=True)
            if hands.keys.pressed("printscreen"):
                hands.control()
    hands.log.flush()
    return hands.log.kept


def test_in_2000_random_interleavings_no_key_goes_down_while_another_owners_is_down():
    rnd = random.Random(20261220)
    worst = {"overlaps": 0, "stale": 0, "no_all_up": 0, "switches": 0, "downs": 0}
    for _ in range(2000):
        got = check_board(_one_interleaving(rnd))
        for k in ("overlaps", "stale", "no_all_up"):
            worst[k] += len(got[k])
        worst["switches"] += got["switches"]
        worst["downs"] += got["downs"]
    assert worst["overlaps"] == worst["stale"] == worst["no_all_up"] == 0, worst
    assert worst["switches"] > 3000 and worst["downs"] > 3000            # (the test did interleave)


def test_the_check_finds_a_bots_key_written_after_the_switch():
    """The check itself: a bot that writes past the owner (no BotKeys) is caught."""
    hands, leo, ser, clock, _ = rig("bot")
    hands.bot.send("left", False)
    hands.switch("user")
    press(hands, Q, False)
    leo.send("right", False)                                           # around the owner: the bug
    hands.log.flush()
    got = check_board(hands.log.kept)
    assert got["stale"] and got["overlaps"] and not got["ok"]


def test_three_threads_at_once_never_hold_two_owners_keys():
    """The bot's writes, the user's events and the switches on three threads (the real lock, no clock)."""
    clock = Clock()
    leo, ser, _ = link(clock=clock)
    ser.board, leo.answer_s = False, 1e9                               # (no answers to read across threads)
    hands = Hands(leo, BoardLog(None, clock=clock), lambda s: None, owner="user", clock=clock, signal=None)
    stop = threading.Event()

    def bot():
        rnd = random.Random(1)
        while not stop.is_set():
            hands.bot.send(rnd.choice(BOT_KEYS), rnd.random() < 0.5)

    def user():
        rnd = random.Random(2)
        while not stop.is_set():
            press(hands, rnd.choice(KEYS), rnd.random() < 0.5)

    def switches():
        rnd = random.Random(3)
        while not stop.is_set():
            hands.switch(rnd.choice(["user", "bot", "pc1"]))

    ts = [threading.Thread(target=f) for f in (bot, user, switches)]
    for t in ts:
        t.start()
    stop.wait(1.0)
    stop.set()
    for t in ts:
        t.join()
    hands.log.flush()
    got = check_board(hands.log.kept)
    assert got["ok"], {k: got[k][:3] for k in ("overlaps", "stale", "no_all_up")}
    assert got["switches"] > 100 and got["downs"] > 100


# ---- the program's own keys (C3) -----------------------------------------------------------------------------
def test_f7_to_f10_are_swallowed_while_forwarded_and_noted_each_once():
    hands, leo, ser, clock, _ = rig("user")
    ser.out.clear()
    for name in ("f7", "f8", "f9", "f10"):
        assert program(hands, name) is True and program(hands, name) is True      # down, auto-repeat
        assert program(hands, name, up=True) is True
        assert hands.keys.pressed(name) is True and hands.keys.pressed(name) is False
    assert ser.frames() == []                                          # never typed on the second PC


def test_outside_user_the_program_keys_reach_this_pc_and_are_still_noted():
    hands, leo, ser, clock, _ = rig("pc1")
    assert program(hands, "f7") is False and program(hands, "f7", up=True) is False
    assert hands.keys.pressed("f7") is True


def test_a_program_key_up_follows_its_down_across_a_switch():
    """F7 went down on this PC (owner pc1), the owner became user before its key-up: the key-up is this PC's too."""
    hands, leo, ser, clock, _ = rig("pc1")
    assert program(hands, "f7") is False
    hands.switch("user")
    assert program(hands, "f7", up=True) is False


def test_print_screen_is_never_typed_anywhere():
    for owner in ("user", "pc1", "bot"):
        hands, leo, ser, clock, _ = rig(owner)
        ser.out.clear()
        assert program(hands, "printscreen") is True and program(hands, "printscreen", up=True) is True
        assert hands.keys.pressed("printscreen") is True and ser.frames() == []


def test_the_dashboards_command_stands_for_its_key():
    class Link:
        def __init__(self):
            self.offer = "hunt"

        def take(self, kind):
            got, self.offer = self.offer == kind, None if self.offer == kind else self.offer
            return got

    hands, leo, ser, clock, _ = rig("user")
    hands.keys.link = Link()
    assert hands.keys.pressed("f7") is True and hands.keys.by_ui is True
    assert KINDS["printscreen"] == "control"
    hands.keys.inject("printscreen")                                    # the test hook while `control` is not a channel kind
    assert hands.keys.pressed("printscreen") is True and hands.keys.by_ui is False


# ---- the hook's late keys (C1) -------------------------------------------------------------------------------
def test_a_key_that_reached_the_hook_too_late_is_this_pcs_until_its_key_up():
    hands, leo, ser, clock, _ = rig("user")
    ser.out.clear()
    scan, ext = Q
    assert hands.hook.handle(0x51, scan, 0, lag=300) is False          # Windows gave it to this PC already
    assert hands.hook.handle(0x51, scan, 0, lag=0) is False            # its repeats: this PC's
    assert hands.hook.handle(0x51, scan, LLKHF_UP, lag=0) is False
    assert ser.frames() == [] and hands.fwd.n["late"] == 1
    assert hands.hook.handle(0x51, scan, 0, lag=0) is True             # the next press: forwarded


def test_a_late_key_up_of_a_forwarded_key_still_lets_go_on_the_board():
    hands, leo, ser, clock, _ = rig("user")
    press(hands, LEFT, False)
    scan, ext = LEFT
    assert hands.hook.handle(0x25, scan, LLKHF_EXTENDED, lag=400) is True     # a late repeat: swallowed
    hands.hook.handle(0x25, scan, LLKHF_EXTENDED | LLKHF_UP, lag=400)
    assert keyed(ser) == [("D", CODES["left"], 0), ("U", CODES["left"], 0)] and not leo.user


# ---- the board lost (C6, the user's side) ----------------------------------------------------------------------
def test_a_lost_board_gives_the_keyboard_back_says_so_once_and_the_owner_is_pc1():
    hands, leo, ser, clock, said = rig("user")
    ser.fail = True
    press(hands, Q, False)                                             # the write fails: the link is lost
    hands.tick()
    hands.tick()
    assert hands.owner == "pc1" and sum("BOARD IS LOST" in s for s in said) == 1
    assert press(hands, Q, False) is False                             # the keyboard is this PC's
    hands.control()
    assert hands.owner == "pc1" and "lost" in said[-1]


# ---- the user's keys into the run (replaces keys.jsonl through `neuro forward`) ---------------------------------
def test_the_users_keys_reach_the_runs_keys_jsonl_and_the_looks_on_the_runs_clock(tmp_path):
    hands, leo, ser, clock, _ = rig("user")
    press(hands, Q, False)                                             # before the run: not the run's
    clock.t += 0.1
    press(hands, Q, True)
    run_keys = hands.run_keys(tmp_path, clock.t)
    clock.t += 0.5
    press(hands, LEFT, False)
    clock.t += 0.2
    assert run_keys.read() == [{"t": 0.5, "key": "left", "down": True}]
    assert run_keys.read() == []
    got = run_keys.end(clock.t + 0.1)
    lines = [json.loads(x) for x in (tmp_path / "keys.jsonl").read_text(encoding="utf-8").splitlines()]
    assert lines == [{"t": 0.5, "key": "left", "down": True}, {"t": 0.8, "key": "left", "down": False, "end": True}]
    assert got["lines"] == 2 and got["held_at_end"] == ["left"]


# ---- the command line ------------------------------------------------------------------------------------------
def test_serve_card_takes_the_board_itself_and_refuses_the_one_pc_forwarder(monkeypatch):
    import pytest

    from neuro.__main__ import main
    from neuro.card import live
    got = {}
    monkeypatch.setattr(live, "main", lambda a, cfg: got.update(port=a.arduino, tick=a.arduino_tick) or 0)
    monkeypatch.setattr("neuro.profile._active", {"name": "Beeperz", "key": None, "profile": None})
    assert main(["serve", "--card", "--arduino", "COM8", "--arduino-tick", "7.5", "--no-view"]) == 0
    assert got == {"port": "COM8", "tick": 7.5}                         # (no Leonardo opened by the generic --arduino)
    for bad in (["serve", "--card"], ["serve", "--card", "--arduino", "COM8", "--forward-keys"]):
        with pytest.raises(SystemExit):
            main(bad)


# ---- Win, Tab and Backspace (step 2c) -----------------------------------------------------------------------
WIN, TAB, BACK = (0x5B, True), (0x0F, False), (0x0E, False)


def test_win_tab_and_backspace_go_down_and_up_on_the_second_pc_and_up_at_every_switch():
    from test_forward import firmware_usage
    want = {WIN: (0, 0x08), TAB: (0x2B, 0), BACK: (0x2A, 0)}            # the firmware's (usage, modifier): left GUI
    for key in (WIN, TAB, BACK):
        hands, leo, ser, clock, _ = rig("user")
        ser.out.clear()
        assert press(hands, key, False) is True                         # swallowed here: no Start menu on this PC
        assert press(hands, key, False) is True                         # (its repeats too)
        assert press(hands, key, True) is True
        got = keyed(ser)
        assert [f[0] for f in got] == ["D", "U"] and got[0][1] == got[1][1]
        assert firmware_usage(got[0][1]) == want[key]
        for new in ("bot", "pc1"):                                      # held at a switch: up, then the all-up
            hands.switch("user")
            press(hands, key, False)
            ser.out.clear()
            hands.switch(new, "test")
            assert keyed(ser) == [("U", got[0][1], 0), ("R", 0, 0)] and not leo.user
            assert press(hands, key, True) is False                     # its key-up is this PC's: nothing typed there
            assert len(keyed(ser)) == 2
        hands.log.flush()
        assert check_board(hands.log.kept)["ok"]


def test_alt_tab_win_and_backspace_reach_a_runs_log_by_their_names(tmp_path):
    hands, leo, ser, clock, _ = rig("user")
    run = hands.run_keys(tmp_path, clock.t)
    alt = (SCAN["alt"], False)
    for key, up in ((alt, False), (TAB, False), (TAB, True), (alt, True), (WIN, False), (WIN, True), (BACK, False),
                    (BACK, True)):
        clock.t += 0.02
        assert press(hands, key, up) is True
    assert [(k["key"], k["down"]) for k in run.read()] == [
        ("alt", True), ("tab", True), ("tab", False), ("alt", False), ("lwin", True), ("lwin", False),
        ("backspace", True), ("backspace", False)]
    run.close()
