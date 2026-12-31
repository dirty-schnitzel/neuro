"""The user's keys through the board (neuro/forward.py): the rule on hook events, no hook and no board."""
import time

import pytest

from neuro.__main__ import main
from neuro.forward import (BACK, KEYS, LLKHF_EXTENDED, LLKHF_INJECTED, LLKHF_UP, SWITCH_KEYS, USAGE, Forwarder,
                           KeyHook, remote_loop, stamped)
from neuro.keyboard import EXTENDED, SCAN
from neuro.leonardo import CODES, DEADMAN
from test_leonardo import link

Q, LEFT, TAB = (SCAN["q"], False), (EXTENDED["left"], True), (0x0F, False)


class Clock:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


def rig():
    clock = Clock()
    leo, ser, _ = link(clock=clock)
    return Forwarder(leo, clock=clock), leo, ser, clock


def firmware_usage(k: int):
    """leonardo_hid.ino `usageOf`: a key code -> (usage, modifier bit)."""
    if k >= 136:
        return k - 136, 0
    if k >= 128:
        return 0, 1 << (k - 128)
    c = chr(k)
    if "a" <= c <= "z":
        return 4 + k - ord("a"), 0
    if "1" <= c <= "9":
        return 30 + k - ord("1"), 0
    return {"0": 39, " ": 44}.get(c, 0), 0


def test_every_key_reaches_the_firmware_as_its_own_usage():
    """The table and the firmware agree, also for the keys the bot knows by name (they keep the bot's code)."""
    for key, code in KEYS.items():
        usage, mod = firmware_usage(code)
        want = USAGE[key]
        assert (usage, mod) == ((0, 1 << (want - 0xE0)) if want >= 0xE0 else (want, 0)), key
    for name, code in CODES.items():
        key = (SCAN[name], False) if name in SCAN else (EXTENDED[name], True)
        assert KEYS[key] == code and key in BACK[code]
    assert len(set(USAGE.values())) == len(USAGE) - 1          # right shift is reported two ways, nothing else twice


def test_a_press_is_swallowed_and_typed_by_the_board_whose_key_comes_through():
    fwd, leo, ser, clock = rig()
    assert fwd.event(*Q, up=False) is True                     # the user's key-down: swallowed
    assert ser.frames() == [("D", ord("q"), 0)]
    clock.t += 0.005
    assert fwd.event(*Q, up=False) is False                    # the board's: through
    clock.t += 0.08
    assert fwd.event(*Q, up=True) is True                      # the user let go
    clock.t += 0.005
    assert fwd.event(*Q, up=True) is False                     # the board's key-up
    assert ser.frames() == [("D", ord("q"), 0), ("U", ord("q"), 0)]
    assert fwd.n["forwarded"] == 2 and fwd.n["echo"] == 2 and not fwd.phys and not leo.user


def test_a_key_outside_the_bots_names_goes_by_usage():
    fwd, leo, ser, _ = rig()
    assert fwd.event(*TAB, up=False) is True
    assert ser.frames() == [("D", 0x2B + 136, 0)]


def test_a_quick_tap_released_before_the_boards_key_came_back():
    fwd, leo, ser, clock = rig()
    assert fwd.event(*Q, up=False) is True
    clock.t += 0.002
    assert fwd.event(*Q, up=True) is True                      # the user's key-up, before any echo
    assert fwd.event(*Q, up=False) is False                    # the board's down
    assert fwd.event(*Q, up=True) is False                     # the board's up
    assert ser.frames() == [("D", ord("q"), 0), ("U", ord("q"), 0)]


def test_auto_repeat_comes_in_pairs_and_one_of_each_pair_goes_through():
    fwd, leo, ser, clock = rig()
    fwd.event(*Q, up=False)
    clock.t += 0.005
    fwd.event(*Q, up=False)                                    # the echo
    ser.out.clear()
    got = []
    for _ in range(5):                                         # both keyboards repeat, 5 ms apart, every 33 ms
        clock.t += 0.028
        got.append(fwd.event(*Q, up=False))
        clock.t += 0.005
        got.append(fwd.event(*Q, up=False))
    assert got == [True, False] * 5
    assert ser.frames() == []                                  # a repeat is never typed again
    assert fwd.n["repeat_through"] == 5 and fwd.n["repeat_swallowed"] == 5


def test_a_lone_repeat_stays_swallowed():
    """One keyboard's repeat without its partner (the board does not hold the key, or lost its repeat)."""
    fwd, leo, ser, clock = rig()
    fwd.event(*Q, up=False)
    fwd.event(*Q, up=False)
    for _ in range(3):
        clock.t += 0.033
        assert fwd.event(*Q, up=False) is True


def test_the_bots_keys_and_their_repeats_go_through():
    fwd, leo, ser, clock = rig()
    leo.send("left", False)                                    # the bot
    clock.t += 0.005
    assert fwd.event(*LEFT, up=False) is False                 # its echo
    clock.t += 0.5
    assert fwd.event(*LEFT, up=False) is False                 # the board's auto-repeat of a key the bot holds
    leo.send("left", True)
    assert fwd.event(*LEFT, up=True) is False
    assert fwd.n["forwarded"] == 0 and not fwd.phys


def test_the_bots_release_all_leaves_the_users_keys_down():
    fwd, leo, ser, clock = rig()
    fwd.event(*Q, up=False)                                    # the user holds q
    fwd.event(*Q, up=False)
    leo.send("left", False)
    fwd.event(*LEFT, up=False)
    ser.out.clear()
    leo.release_all()
    assert ser.frames() == [("U", CODES["left"], 0)]           # not 'R': q stays down
    assert fwd.event(*LEFT, up=True) is False                  # the board's key-up comes through
    assert leo.user == {ord("q")} and leo.down == set()
    leo.send_code(ord("q"), True)
    ser.out.clear()
    leo.release_all()
    assert ser.frames() == [("R", 0, 0)]                       # nobody else holds a key: the firmware's release-all


def test_one_key_held_by_both_is_released_by_the_last_one():
    fwd, leo, ser, clock = rig()
    leo.send("left", False)
    fwd.event(*LEFT, up=False)                                 # echo
    assert fwd.event(*LEFT, up=False) is False                 # the user presses it too: taken for the board's repeat
    leo.send_code(CODES["left"], False)                        # (if the user's press were known: no second key-down)
    leo.send("left", True)                                     # the bot lets go: the user still holds it
    assert ser.frames() == [("D", CODES["left"], 0)]
    leo.send_code(CODES["left"], True)
    assert ser.frames()[-1] == ("U", CODES["left"], 0)


def test_the_dead_mans_key_ups_go_through():
    fwd, leo, ser, clock = rig()
    leo.send("left", False)
    fwd.event(*LEFT, up=False)
    clock.t += 1.1
    assert fwd.event(*LEFT, up=True) is False                  # the board let go by itself: not the user's
    leo.on_answer(0, DEADMAN)
    assert leo.held() == set()


def test_an_echo_that_never_came_is_forgotten():
    fwd, leo, ser, clock = rig()
    fwd.event(*Q, up=False)                                    # typed by the board, but the key never comes back
    clock.t += 0.5
    assert fwd.event(*Q, up=True) is True                      # the user's key-up is still the user's
    clock.t += 0.5
    assert fwd.event(*Q, up=False) is True                     # and a new press is a new press, not an old echo
    assert fwd.n["echo_expired"] == 2


def test_injected_and_unknown_keys_and_a_dead_link_pass_untouched():
    fwd, leo, ser, clock = rig()
    assert fwd.event(*Q, up=False, injected=True) is False
    assert fwd.event(0x45, False, up=False) is False           # Pause: not forwarded
    assert ser.frames() == []
    fwd.event(*Q, up=False)
    ser.fail = True
    leo.send("left", False)                                    # the cable is out
    assert leo.ok is False
    assert fwd.event(*TAB, up=False) is False and fwd.event(*Q, up=True) is False
    assert not fwd.phys


def test_stop_lets_go_of_what_the_user_holds():
    fwd, leo, ser, clock = rig()
    fwd.event(*Q, up=False)
    ser.out.clear()
    fwd.stop()
    assert ser.frames() == [("U", ord("q"), 0)] and not leo.user


RIGHT, F8 = (EXTENDED["right"], True), (0x42, False)


def test_a_repeat_made_before_the_bots_key_up_arrived_is_the_boards_not_a_press():
    """The stuck "right" of 2026-12-06: the bot lets go, Windows has one more auto-repeat of the board's key under
    way (the key-up needs ~5 ms to arrive), and it reaches the hook before the key-up does."""
    fwd, leo, ser, clock = rig()
    leo.send("right", False)                                   # the bot walks right
    clock.t += 0.005
    assert fwd.event(*RIGHT, up=False) is False                # its echo
    clock.t += 0.6
    assert fwd.event(*RIGHT, up=False) is False                # the board's auto-repeat
    ser.out.clear()
    leo.send("right", True)                                    # the bot lets go
    clock.t += 0.002
    assert fwd.event(*RIGHT, up=False) is False                # a repeat from before the key-up: the board's
    clock.t += 0.003
    assert fwd.event(*RIGHT, up=True) is False                 # the key-up
    assert ser.frames() == [("U", CODES["right"], 0)]          # nothing pressed again
    assert not fwd.phys and not leo.user and leo.held() == set()


def test_the_hunts_stop_with_f8_held_leaves_nothing_down():
    """F8 through the forwarder while the bot holds right, then the hunt's stop path (release_all twice)."""
    fwd, leo, ser, clock = rig()
    leo.send("right", False)
    fwd.event(*RIGHT, up=False)
    clock.t += 0.6
    assert fwd.event(*F8, up=False) is True                    # the user's F8: typed by the board
    fwd.event(*F8, up=False)
    leo.release_all()                                          # the Motor's release_all -> the bot's keys, one by one
    leo.release_all()
    clock.t += 0.002
    assert fwd.event(*RIGHT, up=False) is False                # the stale repeat
    assert fwd.event(*RIGHT, up=True) is False
    clock.t += 0.08
    assert fwd.event(*F8, up=True) is True
    assert fwd.event(*F8, up=True) is False
    assert not fwd.phys and leo.held() == set()
    assert [f for f in ser.frames() if f[1] == CODES["right"]] == [("D", CODES["right"], 0), ("U", CODES["right"], 0)]


def test_a_repeat_after_the_users_own_key_up_is_not_a_new_press():
    """The same for the user's key: the board's last repeat reaches the hook after the user's key-up was sent."""
    fwd, leo, ser, clock = rig()
    fwd.event(*Q, up=False)
    fwd.event(*Q, up=False)                                    # the echo
    clock.t += 0.6
    assert fwd.event(*Q, up=True) is True                      # the user let go
    clock.t += 0.002
    assert fwd.event(*Q, up=False) is False                    # the board's repeat, made before its key-up
    assert fwd.event(*Q, up=True) is False
    assert ser.frames() == [("D", ord("q"), 0), ("U", ord("q"), 0)] and not fwd.phys and not leo.user


CTRL, C = (0x1D, False), (0x2E, False)


def test_a_silent_board_gives_the_keyboard_back():
    """The review's finding 1: the board unplugged, reset or silent - the writes still succeed. Before: every key
    swallowed, Ctrl+C too, for as long as it lasted."""
    fwd, leo, ser, clock = rig()
    ser.board = False
    assert fwd.event(*Q, up=False) is True                     # in flight: an answer may still come
    clock.t += 0.1
    assert fwd.event(*Q, up=True) is True
    clock.t += 0.25                                            # no answer for 0.35 s
    assert fwd.event(*CTRL, up=False) is False                 # Ctrl+C reaches the console
    assert fwd.event(*C, up=False) is False
    assert fwd.event(*C, up=True) is False and fwd.event(*CTRL, up=True) is False
    assert leo.unsure and not fwd.phys                         # (it is asked again meanwhile: test_link_again.py)
    clock.t += 0.51
    assert fwd.event(*CTRL, up=False) is False
    assert not leo.ok and not fwd.phys


def test_the_dead_mans_key_up_before_its_answer_leaves_nothing_stuck():
    """The review's finding 2(a): the board's dead-man key-up reaches the hook before its 0xDD answer, so it is
    taken for the user's let-go and a stale 'U' is queued. Before: the user's next press was swallowed, and the
    bot could not press q until the user pressed it again."""
    fwd, leo, ser, clock = rig()
    fwd.event(*Q, up=False)                                    # the user holds q
    clock.t += 0.005
    fwd.event(*Q, up=False)                                    # its echo
    clock.t += 1.2
    fwd.event(*Q, up=True)                                     # the dead-man's key-up, first
    leo.on_answer(0, DEADMAN)                                  # then its answer
    clock.t += 0.05
    ser.out.clear()
    assert fwd.event(*Q, up=False) is True                     # the user's q (a repeat of the held key, or a press)
    assert ser.frames() == [("D", ord("q"), 0)]                # typed by the board
    clock.t += 0.005
    assert fwd.event(*Q, up=False) is False                    # the board's key-down reaches the game
    clock.t += 0.08
    assert fwd.event(*Q, up=True) is True                      # the user lets go
    assert fwd.event(*Q, up=True) is False
    assert not fwd.phys and not leo.user
    leo.send("q", False)                                       # the bot's q is the bot's again
    assert ser.frames()[-1] == ("D", ord("q"), 0) and fwd.n["deadman"] == 1


def test_a_refused_seventh_key_is_not_left_as_an_echo():
    """The review's finding 2(b): the firmware refuses a seventh key. Before: its echo stayed, and the user's next
    press within 0.3 s matched it and went to the game untracked."""
    fwd, leo, ser, clock = rig()
    ser.status[("D", ord("q"))] = 2
    assert fwd.event(*Q, up=False) is True                     # swallowed; the board refuses it
    clock.t += 0.08
    assert fwd.event(*Q, up=True) is True                      # (its answer was read) the user lets go
    assert ser.frames() == [("D", ord("q"), 0)]                # no key-up for a key the board never pressed
    assert fwd.n["refused"] == 1 and not fwd.echo[ord("q")]
    del ser.status[("D", ord("q"))]
    clock.t += 0.1
    assert fwd.event(*Q, up=False) is True                     # a new press: typed by the board, tracked
    assert ser.frames()[-1] == ("D", ord("q"), 0) and fwd.phys == {Q: ord("q")} and leo.user == {ord("q")}


def test_an_echo_behind_one_the_board_never_made_is_still_found():
    """An echo the board never made (a race) at the head of the key's queue: the real echo behind it is found and
    the stale one dropped, so nothing is left to catch the user's next press."""
    fwd, leo, ser, clock = rig()
    fwd.sent(ord("q"), True)                                   # never made by the board
    leo.send("q", False)                                       # the bot
    clock.t += 0.005
    assert fwd.event(*Q, up=False) is False
    leo.send("q", True)
    clock.t += 0.005
    assert fwd.event(*Q, up=True) is False
    assert not fwd.echo[ord("q")] and fwd.n["echo_skipped"] == 1 and fwd.n["echo"] == 2


# ---- the board's USB plug in ANOTHER PC (`neuro forward`): its keys never come back to this PC's hook ----------
def remote_rig():
    clock = Clock()
    leo, ser, _ = link(clock=clock)
    return Forwarder(leo, clock=clock, remote=True), leo, ser, clock


def test_on_another_pc_quick_taps_of_one_key_are_all_typed():
    """With the one-PC rule the first tap's key-down, which never comes back, is still owed as an echo for 0.3 s:
    the second tap's key-down was taken for it and went to THIS PC."""
    fwd, leo, ser, clock = remote_rig()
    for _ in range(3):
        assert fwd.event(*Q, up=False) is True
        clock.t += 0.04
        assert fwd.event(*Q, up=True) is True
        clock.t += 0.06
    assert ser.frames() == [("D", ord("q"), 0), ("U", ord("q"), 0)] * 3
    assert fwd.n["forwarded"] == 6 and fwd.n["echo"] == 0 and not fwd.echo


def test_on_another_pc_every_repeat_of_this_pcs_keyboard_is_swallowed():
    """Only this PC's keyboard repeats here (the other PC repeats the board's key itself): none may leak, however
    close two repeats come."""
    fwd, leo, ser, clock = remote_rig()
    assert fwd.event(*Q, up=False) is True
    clock.t += 0.5
    for gap in (0.033, 0.005, 0.033, 0.01):
        clock.t += gap
        assert fwd.event(*Q, up=False) is True
    assert fwd.event(*Q, up=True) is True
    assert ser.frames() == [("D", ord("q"), 0), ("U", ord("q"), 0)]
    assert fwd.n["repeat_swallowed"] == 4 and fwd.n["repeat_through"] == 0


def test_switched_off_the_keyboard_is_this_pcs_and_the_board_lets_go():
    fwd, leo, ser, clock = remote_rig()
    fwd.event(*Q, up=False)
    fwd.set_enabled(False)                                     # the switch key, q still held
    assert ser.frames()[-1] == ("U", ord("q"), 0) and not leo.user and not fwd.phys
    ser.out.clear()
    assert fwd.event(*Q, up=True) is False                     # its key-up and every key now: this PC's
    assert fwd.event(*CTRL, up=False) is False and fwd.event(*C, up=False) is False
    assert ser.frames() == [] and fwd.n["off"] == 3
    fwd.set_enabled(True)
    assert fwd.event(*Q, up=False) is True and ser.frames() == [("D", ord("q"), 0)]


class Presses:
    """`pressed()` for the loop: True on the polls listed."""

    def __init__(self, at):
        self.at, self.n = set(at), -1

    def __call__(self):
        self.n += 1
        return self.n in self.at


def test_the_loop_toggles_on_pause_and_tells_each_switch():
    fwd, leo, ser, clock = remote_rig()
    said, signals = [], []
    rc = remote_loop(fwd, leo, Presses({2, 5}), said.append, sleep=lambda s: None, polls=8, signal=signals.append)
    assert rc == 0 and fwd.enabled is True and signals == [False, True]
    assert len(said) == 2 and "OFF" in said[0] and "ON" in said[1]


def test_the_loop_ends_when_the_link_is_lost():
    fwd, leo, ser, clock = remote_rig()
    said = []
    ser.board = False
    fwd.event(*Q, up=False)                                    # a command with no answer
    clock.t += 0.5
    rc = remote_loop(fwd, leo, Presses(()), said.append, sleep=lambda s: setattr(clock, "t", clock.t + s), polls=100)     # (asked again first: 0.5 s)
    assert rc == 1 and "lost" in said[-1]
    assert fwd.event(*Q, up=False) is False                    # the keyboard is this PC's again


PRTSC = (SWITCH_KEYS["printscreen"], 0x37, LLKHF_EXTENDED)    # as the Keychron sends it (vk, scan, flags)


def test_the_switch_key_is_caught_by_the_hook_and_kept_from_both_pcs():
    """Live 2026-12-07: the Keychron has no Pause (its key sends Win + C), so the switch is Print Screen."""
    fwd, leo, ser, clock = remote_rig()
    vk, scan, ext = PRTSC
    hook = KeyHook(fwd, switch_vk=vk)
    assert hook.handle(vk, scan, ext) is True                  # down: swallowed (no Snipping Tool on this PC)
    assert hook.handle(vk, scan, ext | LLKHF_UP) is True
    assert hook.take_switch() is True and hook.take_switch() is False
    assert ser.frames() == []                                  # never typed on the other PC
    assert hook.handle(0x51, Q[0], 0) is True                  # any other key: the forwarder's rule
    assert ser.frames() == [("D", ord("q"), 0)]
    assert hook.handle(vk, scan, ext | LLKHF_INJECTED) is False and hook.take_switch() is False


def test_a_forwarded_key_as_the_switch_is_not_typed():
    fwd, leo, ser, clock = remote_rig()
    hook = KeyHook(fwd, switch_vk=SWITCH_KEYS["f12"])
    assert hook.handle(SWITCH_KEYS["f12"], 0x58, 0) is True and hook.take_switch() is True
    assert ser.frames() == []


def test_without_a_switch_key_print_screen_goes_through_as_before():
    fwd, leo, ser, clock = remote_rig()
    hook = KeyHook(fwd)
    assert hook.handle(*PRTSC) is False and hook.take_switch() is False


def test_every_line_of_the_forward_command_says_the_time_of_day():
    """Left overnight 2026-12-08, the link was lost and nothing said when (the user: "not sure when it happened")."""
    said = []
    say = stamped(said.append, now=lambda: time.struct_time((2026, 12, 8, 6, 41, 9, 0, 342, -1)))
    say("arduino: the link on COM8 is lost")
    assert said == ["12-08 06:41:09 arduino: the link on COM8 is lost"]


def test_the_forward_command_needs_the_adapters_port_and_a_known_switch_key():
    with pytest.raises(SystemExit):
        main(["forward"])
    with pytest.raises(SystemExit):
        main(["forward", "--arduino", "COM8", "--switch-key", "cortana"])


def test_a_key_held_on_this_pc_when_switched_on_stays_this_pcs_until_let_go():
    """Off, ctrl goes down on THIS PC; switched on while it is held, its repeats and key-up must reach this PC too,
    or this PC keeps ctrl down (its key-up swallowed) until ctrl is pressed again while off."""
    fwd, leo, ser, clock = remote_rig()
    fwd.set_enabled(False)
    assert fwd.event(*CTRL, up=False) is False                 # this PC's
    fwd.set_enabled(True)                                      # the switch key, ctrl still held
    clock.t += 0.5
    assert fwd.event(*CTRL, up=False) is False                 # its auto-repeat: still this PC's
    assert fwd.event(*CTRL, up=True) is False                  # its key-up reaches this PC
    assert ser.frames() == [] and not leo.user
    assert fwd.event(*CTRL, up=False) is True                  # the next press is the other PC's
