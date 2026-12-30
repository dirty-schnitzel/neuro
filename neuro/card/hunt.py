"""A hunt on the second PC (PLAN-card-hunt C4-C7): `serve --card --arduino PORT --brain utility --character NAME`, F7 or
the dashboard's Hunt while observing. The card's perception, the utility brain and the Motor in one program; the keys
through the board, whose owner (card/hands.py) is the bot for the hunt.

THE LOOK is M4b's (runtime/motor_card.py): the newest card frame due at 30 a second, the game window's bytes cut out, its
time handed on = its arrival - L; the Motor's tick, the CardPerceiver, then the hunt's per-look body - the brain's step,
the Door, the record, the snapshot - which the host's loop calls too (runtime/hunt_utility.HuntBody).

THE START (refused with its reason in the log, nothing pressed: no --brain utility, the guard false, the style, the area,
the tracker): the owner at that moment is remembered; the phase "hunt starting", the owner -> `bot`; a fresh perceiver
looks at 8 frames (its GPU parts' first passes); garbage collection frozen (card/live.Collections); then "hunting": the
brain, from the first look on. No jumps are made for L (the user, 2026-12-21).

L (card/lateness.py; PLAN-card-hunt C5b): begun at the last hunt's final value, corrected by the bot's own jumps in play,
1 ms a look at most; written for the next hunt at the end. The Motor's `lateness`, the Situation's `late`
(brain/utility/situation.py: the free branch's horizon, the walk up to now) and the times handed on (arrival - L) are
always the same L; the tracker's two lags are moved with it (track/measure.py `clock_moved`), so an error of L is not
counted twice. Our keys go to the tracker up to the moved time. The hunt ends when 12 or more jumps say L is outside
its band, or when two jump keys in a row show no take-off and no hit (stop rule 4). The user's jumps in Control do not
count.

THE GUARD (motor_card.CardGuard: the board's link, the card's newest frame under 0.1 s, its rate 59.5-60.5, the window
at its column parity). The Motor's `focused()` = the guard AND the owner is `bot` (BotKeys asks the owner again under
the board's lock as it writes). The guard false: every key up, the hunt ends with its reason and the alarm, the owner
`pc1` - nothing is pressed again by itself. A lost board is the guard's too (hands.tick has made the owner `pc1`).

WHAT THE HUNT WAITS FOR (`_held_up`; PLAN-utility step 5b, the user, 2026-12-29). THE GAME WINDOW NOT SEEN, every key up, no look and no brain step until it
is: under Control for as long as it takes - the Esc menu, a channel change and a portal hide it, 14 s at most of what was seen -, the user's keyboard types on;
in the bot's own play config `window_wait_s`, and Control given back while it is not seen begins that anew; then the hunt ends as above. Seen again, the hunt goes on
where the window is now (every look cuts it out at the finder's place), our place is read anew by the looks (the perceiver goes by time: nothing it knew of us
outlives the hole) and the brain starts afresh. Moved to the other COLUMN PARITY the hunt ends (under Control: once it is given back): what the perceiver knows of a
map is made for one (live.Maps.perceiver: seconds of work, a new tracker and new facts under the brain). In a safe end the same, its siren on; the bot on its way at
a Lie Detector: no wait, it is the user's at once. THE BOARD THAT DOES NOT ANSWER, while it is asked again (leonardo.py: 0.5 s, then it is lost): the same wait,
whoever has the keys. The Lie Detector's window is looked for in the wait too, where the game's window was. The exit from the game
has its own rule (`CardGuard.leaving`).

THE PROGRAM'S KEYS AND THE DASHBOARD'S COMMANDS, polled every look and in every wait (C7: no stretch of a loaded map
goes without a poll for longer than a look): Control (Print Screen / `control` on, off, or empty = switch) -> the phase
"control": every key of the bot up, the owner `user` (the user's keyboard types on the second PC), the looks go on
with the user's keys handed to the tracker, no brain step; again -> the owner `bot`, `brain.reset()`, the EXP meter's
pause closed, "hunting". Stop (F8 / `stop`), the viewer closed, Exit: every key up, the hunt ends, the owner as
remembered. Abort (`abort`): the owner `pc1` at once (the board's all-up), the hunt ends, the ack once the keys are
up. F7 (a hunt runs), F9, F10 (between hunts): said, nothing done. Flag: a numbered line and that number in the
next record. The Lie Detector: the siren, the way to a safe place while only its announcement is up (runtime/hunt_utility.py, THE LIE DETECTOR;
any key of this keyboard or button of the dashboard stops the bot, `_lie_keys`; so does the second PC's mouse, read off the picture: `_hand`), then every key up, the
hunt ends, the owner `user` (the user answers from this seat). The brain's own stop, an error (in the start too: whoever pressed F7 believes it hunts): every key up, the alarm,
the owner as remembered, then the exit (below). No frame from the card for a second: the same, the owner `pc1`. ONE END SOUNDS ONCE (`_known`):
an error that comes after a stop's own alarm, the Lie Detector's siren or an end of the user's (F8, Abort, Exit) is a line
in the log alone. The scene camera lost: as on the host (keys up, no brain step until it is found).

THE HUNT'S LIMIT, AND AN END NOBODY IS THERE FOR (PLAN-utility steps 5 and 5b; HuntBody, exit_game.leave; `Ways`): after the Rest goal's last rest the game is
exited by the user's recorded keys (`--no-exit-game`: never, the siren). An end of the brain's own - potions or stars out, a cast's cost - is A SAFE END: the siren
until the game is gone, the way to a safe place, a wait there, the exit; with no place to reach 10-30 s where we stand (the keyboard as before the hunt), then the
exit. WHERE WE STAND at once (`HuntBody.end_here`): the card's rate outside its band with its pictures fresh and the window seen, L's two stops, the tracker stopped, an
error of the program in the hunt's loop, our place lost for two minutes; in Control the first four end the hunt with the alarm alone - the user is at the keys - and
our place is not asked for. IT IS CALLED OFF (`_call_off`; in `Ways` once the exit's part has begun) by a program key (F7-F10; Print Screen: the keyboard is the user's then), the
dashboard's buttons for them, Abort and Exit, a key that goes to the second PC, and by any key typed on this PC (F5, F6 too) and any button of the dashboard (`touch`) in the safe place's
wait, in the siren on the spot and in every exit - on the WAY to a safe place alone not: it may be work on this PC, and the bot would stand still among the mobs. Then every key up, the
siren is over, the game stays open, nothing is pressed until F7: from the key's own moment on the exit writes none, whatever it had handed over (`Ways.may`). Not after a Lie
Detector (seen in the exit too: `Ways.lied`), F8, Abort or Exit, a death (in the siren on the spot and in the exit read off the HUD: `hud_there`, exit_game.Pulse), the board's loss, no
picture from the card, a window that does not come back, an error in the start: there the alarm alone, the game stays open. An error in the exit itself, or no picture from the card any
more: the siren (exit_game.broke). While it exits the guard asks for the board and fresh pictures alone: the window goes, and the rate may be why it ends.

THE END: every key up, the owner switched, then `MotorCheck.after_s` (3 s) more looks with nothing pressed (mode AFTER:
where we stand once every key is up - G2's stop rows, as motor-check's). After Exit none: the program must be gone within
the 2 s the dashboard gives it (dash/app.py).

THE RUN'S FOLDER (`OUT/<date_time>_card_hunt_<n>/`): log.txt, ticks.jsonl (the host's record + `arrival`, `L`,
`age_ms`; mode CONTROL / AFTER for the looks with no brain step), keys.jsonl (the Motor's), user/keys.jsonl (the user's
keys through the board in this hunt), numbers.json. The snapshot a look: the host's (link.snapshot) with `L` (s) and
`age_ms` at its top level; in Control the look's (link.look_snapshot) with the user's keys. board.jsonl is the
program's (hands.BoardLog).
"""
from __future__ import annotations

import json
import threading
import time
import traceback
from pathlib import Path

import numpy as np

from ..dash.draw import drawing_of
from ..motor import gestures as G
from ..perception import icons
from ..perception.hand import HandFinder, UserHand
from . import lateness as LATE

BUTTONS = {"printscreen": "Control", "f7": "Hunt", "f8": "Stop", "f9": "Mark", "f10": "Mode"}      # the program's keys that call an exit off
HUD_PX = 24                                         # px of picture taken either side of the HP's number: undoing the card's sharpening is off at a cut's ends
WARM_LOOKS = 8                                      # the hunt's own perceiver looks this often first (motor_card)


def offered_arg(link) -> str | None:
    """The argument of the command the dashboard offers on this pass (`control`: "on" / "off" / ""), None: none."""
    cmd = getattr(link, "_offer", None)
    return None if cmd is None else (cmd[2] or "")


def publish_hunt(link, n: int, obs, mode: str, timings: dict, flags, L, age_ms) -> None:
    """A hunt look's snapshot (link.snapshot, the host's) with `L` (s) and `age_ms` at its TOP level - where the dashboard
    reads them (PLAN-dashboard step 10); the card's picture went to the block on the reader's thread."""
    from ..dash.link import _safe, snapshot
    if not link.on:
        return
    hud = {"hp": obs.hp_now, "hp_max": obs.hp_max, "mp": obs.mp_now, "mp_max": obs.mp_max}
    snap = snapshot(n, obs.t, mode, hud, timings, link.where, flags)
    snap.update(L=None if L is None else round(L, 4), age_ms=age_ms)
    _safe(lambda self, k, d: self._put(k, d))(link, n, snap)


class Ways:
    """What the card's loop lends the end of a hunt (runtime/exit_game.leave)."""

    def __init__(self, hunt, touched: tuple | None = None):
        """`touched`: this PC's keys and buttons that called nothing off (`Hunt.touch`); None: those up to now."""
        from ..runtime.exit_game import Pulse
        self.h, self.press = hunt, hunt.motor.press_key
        self.touched = hunt.touch() if touched is None else touched
        self.stopped = self.lied = self.died = False
        self.pulse = Pulse()

    def _poll(self) -> None:
        self.h.polls.append(time.perf_counter())
        self.h.panel.look(self._keys)
        self.stopped = self.stopped or any(k["down"] for k in self.h.user.read())

    def idle(self) -> None:
        self._poll()
        time.sleep(0.03)

    def look(self) -> tuple:
        h = self.h
        h.guard.update()
        frame, _ = h.pacer.next()
        t = h.grab.t - h.t0
        h.motor.tick(t)
        picture = h.held_picture(frame)
        self.lied = self.lied or h.lie_there(t, picture)
        self.died = self.died or self.pulse.dead(h.hud_there(frame))
        self._poll()                                    # (last: what came while the look waited for its frame counts in it)
        return t, picture, h.finder.where is not None

    def _keys(self, keys) -> None:
        if self.h.link.take("abort"):
            self.stopped, self.h.end_owner = True, "pc1"
            self.h.hands.switch("pc1", "abort")
        for name in BUTTONS:
            if keys.pressed(name):
                self.stopped = True
                if name == "printscreen":
                    self.h.end_owner = "user"
        self.stopped = self.stopped or self.h.touch() != self.touched

    def may(self) -> bool:
        """May the exit still write a key: nothing of this PC's keyboard has come, polled or not (asked by the key clock before each)."""
        keys = self.h.hands.keys
        return not (self.stopped or self.h.hands.typed != self.touched[0] or any(keys.waiting(name) for name in BUTTONS))

    def user(self) -> bool:
        return self.stopped or self.h.over()

    def death(self) -> None:
        self.h.body.dead()
        self.h.status = self.h.body.status

    @property
    def loud(self) -> bool:
        return self.h.body.loud

    def siren(self, on: bool) -> None:
        self.h.body.sound(on)

    def mine(self, on: bool) -> None:
        if not on:
            self.h.motor_release()                      # (what is down, and what was handed over and is not written yet)
        self.h.guard.leaving = on
        if not self.stopped:
            self.h.hands.switch("bot" if on else self.h.before, "the exit from the game")


class Hunt:
    """One hunt (the module's text). `run()` -> its status. `panel`: card/live.Panel (the link, the hands, the commands);
    `maps`: card/live.Maps; `area`: the graph nodes (platform mode's marks; None: the whole map); `alarm`, `siren`: the
    stop's beeps and the Lie Detector's siren (tests)."""

    def __init__(self, cfg, run: Path, panel, maps, map_id: int, at, reader, grab, finder, arrivals, over, area=None,
                 alarm=None, siren=None, n: int = 1, every: int = 0):
        self.cfg, self.run_dir, self.panel, self.maps, self.map_id = cfg, Path(run), panel, maps, map_id
        self.at, self.reader, self.grab, self.finder, self.arrivals, self.over = at, reader, grab, finder, arrivals, over
        self.area, self.n, self.every = area, n, every
        if alarm is None:
            from ..runtime.runner import alarm
        # (on its own thread: 1.5 s of beeps, and the switch, the polls and the looks after the end wait for no sound)
        self.alarm = lambda: threading.Thread(target=alarm, name="stop-alarm", daemon=True).start()
        self.siren = siren
        self.hands, self.link = panel.hands, panel.link
        self.status: str | None = None
        self.end_owner: str | None = None               # who gets the keys when it ends (None: as remembered)
        self.ways = None                                # the exit's (`_leave`), once it has begun
        self.control_on = False
        self.hand_finder, self.hand = None, UserHand()  # the second PC's mouse at a Lie Detector (made in `_warm`)
        self.touched = None                             # this PC's keys and buttons up to a safe end's wait (`touch`)
        self.off: dict | None = None                    # the hunt waits (`_held_up`): since when; in the bot's own play since when ("since")
        self.owed: list = []                            # the bot's key events of that wait: the next look's
        self.polls: list = []                           # when each poll was made (perf_counter): C7's check
        self.numbers: dict = {}

    # ---- the commands, every look and in every wait
    def poll(self, in_hunt: bool = True) -> None:
        """The program's keys and the dashboard's commands (the module's text): Panel.look with this hunt's handler."""
        self.polls.append(time.perf_counter())
        self.panel.look(self._keys if in_hunt else self._keys_before)

    def _keys_before(self, keys) -> None:
        """Before the hunt's keys are the bot's (the warm looks): only a stop, an abort and Exit count."""
        self._keys(keys, starting=True)

    def _keys(self, keys, starting: bool = False) -> None:
        h, link, say = self.hands, self.link, self.say
        body = getattr(self, "body", None)
        if body is not None and body.lie is not None:
            return self._lie_keys(keys)
        if body is not None and body.loud:
            return self._call_off(keys)
        arg = offered_arg(link) if link.on else None
        if link.take("abort"):
            self.end_owner = "pc1"
            h.switch("pc1", "abort")
            self.motor_release()
            self.status = self.status or "aborted by the dashboard -> every key up, the keys this PC's"
        if keys.pressed("printscreen") and not starting and self.status is None:
            if arg is None or arg == "" or (arg == "on") != self.control_on:
                self._control(not self.control_on)
        for name in ("f7", "f9", "f10"):
            if keys.pressed(name):
                say(f"{'the dashboard' + chr(39) + 's ' if keys.by_ui else ''}{name.upper()}: "
                    + ("a hunt runs" if name == "f7" else "between hunts only") + " - nothing done")
        if keys.pressed("f8") and self.status is None:
            self.status = "stopped by " + ("the dashboard's Stop" if keys.by_ui else "F8")

    def touch(self) -> tuple:
        """What of this PC's keyboard and of the dashboard has come so far: the keys that are no F7-F10 or Print Screen, the buttons."""
        return self.hands.typed, self.link.offered

    def _call_off(self, keys) -> None:
        """A safe end is under way: whatever of these the user presses calls it off (the module's text)."""
        from ..runtime.hunt_utility import CALLED_OFF
        h, who = self.hands, None
        if self.link.take("abort"):
            who, self.end_owner = "the dashboard's Abort", "pc1"
            h.switch("pc1", "abort")
        for name, button in BUTTONS.items():
            if keys.pressed(name) and who is None:
                who = f"the dashboard's {button}" if keys.by_ui else name.upper()
                if name == "printscreen":
                    self.end_owner = "user"
        if not self.body.waits():
            self.touched = self.touch()
        elif who is None and self.touch() != self.touched:
            who = "a key of yours" if h.typed != self.touched[0] else "a button of the dashboard"
        if who is not None and self.status is None:
            self.motor_release()
            self.body.sound(False)
            self.status = f"stopped by {who}: {CALLED_OFF}"

    def _lie_keys(self, keys) -> None:
        """A Lie Detector is announced and the bot on its way to a safe place: any key of the user's stops it, and the keyboard is theirs (HuntBody `_lie`)."""
        lie, h = self.body.lie, self.hands
        if self.link.take("abort"):
            self.end_owner = "pc1"
            h.switch("pc1", "abort")
            self.motor_release()
            self.status = self.status or "aborted by the dashboard -> every key up, the keys this PC's"
        touched = lie.setdefault("touched", self.touch())
        if any([keys.pressed(name) for name in BUTTONS]) or self.touch() != touched:
            self.motor_release()
            lie["why"] = "a key of yours"

    def _hand(self) -> str | None:
        """What the second PC's mouse has just done (perception/hand.py), read off this look's picture."""
        k = getattr(self.per, "K", None)
        if self.hand_finder is None or k is None:
            return None
        t = time.perf_counter()
        found = self.hand_finder.look(k[..., 0])
        self.per.parts["hand"] = round(1000 * (time.perf_counter() - t), 2)
        return self.hand.look(found)

    def motor_release(self) -> None:
        m = getattr(self, "motor", None)
        if m is not None:
            m.release_all()

    def _control(self, on: bool) -> None:
        h, say, now = self.hands, self.say, time.perf_counter()
        body = getattr(self, "body", None)
        if self.off is not None:                        # (its clock runs in the bot's own play alone)
            if on and self.off["since"] is not None and body is not None:
                body.exp.pause(now - self.off["since"])
            self.off["since"] = None if on else now
        if on:
            self.motor_release()
            h.switch("user", "control")
            self.control_on, self.control_t = True, time.perf_counter()
            if getattr(self, "late", None) is not None:
                self.late.clear()                       # (the bot's keys not judged yet: the user's turn now)
            self.link.phase("control", True)
            say("CONTROL ON: the bot is paused, your keyboard types on the second PC (Print Screen = back to the bot)")
        else:
            h.switch("bot", "control")
            self.control_on = False
            if body is not None:
                body.exp.pause(now - self.control_t)
                body.afresh()
            self.link.phase("hunting", False)
            say("CONTROL OFF: the bot hunts again (the brain starts afresh)" + ("" if self.off is None else
                f" - once the game window is seen: {self.cfg.utility.window_wait_s:g} s for it"))
        self.controls = getattr(self, "controls", 0) + 1
        self._taped("control", on)

    def _held_up(self, kind: str, why: str) -> bool:
        """The guard is false: every key up -> True: the hunt waits (the module's text, WHAT THE HUNT WAITS FOR), one frame of it; False: it ends."""
        waits = kind in ("window", "asked") or kind == "moved" and self.control_on
        motor, body, now = self.motor, self.body, time.perf_counter()
        motor.release_all()
        if self.finder.where is None and kind == "rate":        # (nothing to see: the rate counts once it is back)
            from ..runtime.motor_card import UNSEEN
            kind, why, waits = "window", UNSEEN, True
        if body.lie is None and waits:
            if self.off is None:
                self.off = {"t": now, "since": None, "why": None}
            if self.off["why"] != kind:
                self.off["why"] = kind
                self.say(f"PAUSED: {why} -> every key up" + ("" if kind == "asked" else "; it waits as long as your keyboard is on the second PC" if self.control_on else
                                                             f"; {self.cfg.utility.window_wait_s:g} s for it to come back"))
            if self.off["since"] is None and not self.control_on:
                self.off["since"] = now
            if self.control_on or kind == "asked" or now - self.off["since"] < self.cfg.utility.window_wait_s:      # (asked again: the board ends that, "board")
                return self._wait()
        self.end_owner = "pc1"
        self.status = f"stopped by the guard: {why} -> every key up; nothing is pressed again (a new hunt is your word)"
        if body.lie is not None and not self.hands.lost:        # (it is still up: the user's)
            body.hand_over(why)
            self.status = body.status
        elif kind == "rate" and not self.control_on:            # (the pictures are fresh: it can see - THE END ON THE SPOT)
            self.status = f"stopped by the guard: {why}"
            body.end_here(self.status)
        else:
            self.alarm()
        return False

    def _wait(self) -> bool:
        """One frame of the wait: no look of the perceiver, no brain step. The Lie Detector's window is looked for where the game's window was."""
        name = "control" if self.control_on else "paused"
        if self.link.name != name:
            self.link.phase(name, True)
        frame, _ = self.pacer.next()
        t = self.grab.t - self.t0 - self.late.L
        self.owed += self.motor.tick(t)
        if self.lie_there(t, self.held_picture(frame)):
            self.body.hand_over("it came while the hunt waited")
            self.status = self.body.status
        return self.status is None

    def _well_again(self) -> None:
        """The guard is true again: the window's place is taken anew, and in the bot's own play the brain starts afresh."""
        off, self.off = self.off, None
        now, at = time.perf_counter(), self.finder.where
        self.say(("the board answers" if off["why"] == "asked" else "the game window is seen") + f" again after {now - off['t']:.2f} s"
                 + ("" if at == self.at else f"; the window moved from {self.at} to {at}"))
        self.at = at
        self.pacer.reset()
        self.late.clear()                               # (a hole in the looks)
        if off["since"] is not None:
            self.body.exp.pause(now - off["since"])
            self.body.afresh()
        self.link.phase("control" if self.control_on else "hunting", self.control_on)

    def held_picture(self, frame):
        """The game window's brightness in a frame of the card, at its last place when it is not seen (its bar darkened by a menu); None: never seen."""
        from . import source
        from .perceiver import cut
        at = self.finder.where or getattr(self.finder, "held", None)
        return None if at is None else cut(source.as_frame(frame), *at)[..., 0]

    def hud_there(self, frame):
        """The HUD's row of numbers in a frame of the card as the perceiver's readers take it (BGR, at its place in the game window), with no look of the perceiver: exit_game.Pulse
        reads our HP off it; None: the window is not seen."""
        from ..perception.hud import EXP_ROWS, HP_TEXT, NUM_Y
        from . import source, space
        at, card = self.finder.where, getattr(self.per, "card", None)
        if at is None or card is None:
            return None
        a, b = HP_TEXT[0] - HUD_PX, HP_TEXT[1] + HUD_PX
        a -= (b - a) & 1                                # (whole pixel pairs: k_of)
        out = np.zeros((NUM_Y + EXP_ROWS, b, 3), np.uint8)
        out[NUM_Y:, a:] = card.to_bgr(space.k_of(source.as_frame(frame), at[0] + a, at[1] + NUM_Y, b - a, EXP_ROWS))
        return out

    def lie_there(self, t: float, picture) -> bool:
        """Is the Lie Detector's window up, with no look of the perceiver: the detector's own look, on its thread (no GPU here), every 0.3 s."""
        d = getattr(self.per, "lie_detector", None)
        if d is None or picture is None:
            return False
        grey = np.ascontiguousarray(picture if picture.dtype == np.uint8 else np.clip(picture, 0, 255).astype(np.uint8))
        up = bool(d.check(None, t, gray=grey)[0])
        self._taped("lie_seen", up)
        return up

    def _taped(self, what: str, *a) -> None:
        """The program's recording told (record.CardTape: Control's periods; a look's Lie Detector), if there is one."""
        tape = getattr(self.panel, "tape", None)
        if tape is not None:
            getattr(tape, what)(*a)

    # ---- the hunt
    def run(self) -> str:
        from ..runtime.recorder import Recorder
        self.rec = rec = Recorder(self.run_dir, every=self.every, png=True)
        link = self.link
        rec.tee = link.log if link.on else None
        self.t0 = time.perf_counter()
        link.where["t0"] = round(self.t0, 4)
        self.say(f"hunt {self.n} on map {self.map_id}, the game window at {self.at}")
        rec.log.write(f"map {self.map_id}\n")
        if self.area:
            rec.log.write(f"marked nodes {','.join(map(str, sorted(self.area)))}\n")
        try:
            status = self._run()
        except Exception as e:                          # noqa: BLE001 - reported; keys up below
            known = self._known()
            status = self.status = f"aborted: {type(e).__name__}: {e}"
            rec.log.write(traceback.format_exc())
            self.motor_release()
            if not known:
                self.alarm()
        finally:
            self._finish()
        return self.status or status

    def _known(self) -> bool:
        """Is this hunt's end known already, so that an error now sounds nothing (the module's text): it has its status, the
        Lie Detector's siren sounds, or the program is closing. The limit's end made no sound, and a siren of ours stops
        with the hunt: an error there is heard, unless a key of the user's stopped the exit."""
        if self.over():
            return True
        body = getattr(self, "body", None)
        if body is not None and not body.beeped and body.end_kind in ("planned", "waited", "spot"):
            return self.ways is not None and self.ways.user()
        if body is not None and body.loud:
            return False
        return self.status is not None or (self.siren is not None and self.siren.on)

    def say(self, msg) -> None:
        self.rec.say(f"{time.perf_counter() - self.t0:7.2f}s {msg}")

    def _not(self, why: str) -> str:
        self.say(f"NOT STARTED: {why}")
        self.status = "not started: " + why.split(":")[0]
        return self.status

    def _run(self) -> str:
        from ..humanize import Humanizer
        from ..motor.motor import Motor
        from ..runtime import hunt_utility as H
        from ..runtime.motor_card import CardGuard
        from .live import Collections
        cfg, hands, link, say = self.cfg, self.hands, self.link, self.say
        if not cfg.utility.use:
            return self._not("this program hunts with the utility brain: start it with --brain utility")
        if hands is None:
            return self._not("no board: start it with --arduino PORT")
        guard = self.guard = CardGuard(self.reader, self.finder, hands.leo, self.arrivals, parity=self.at[0] & 1)
        guard.update()
        if not guard():
            return self._not(f"the guard: {guard.why}")
        per, why = self.maps.perceiver(self.map_id, self.at[0] & 1)       # a fresh one: the hunt's trackers begin empty
        self.poll()
        if per is None:
            return self._not(f"map {self.map_id}: {why}")
        self.per = per
        hz = self.hz = Humanizer(cfg.humanize.jitter, cfg.humanize.seed)
        graph = getattr(getattr(per, "kit", None), "graph", None)
        try:
            style = H.load_style(cfg)
            area = H.area_of(cfg, graph, self.map_id, self.area)
            brain, lib, prof = H.make_brain(cfg, per, style, hz, self.map_id, graph, area, say)
        except H.NotStarted as e:
            return self._not(str(e))
        self.poll()
        self.before = hands.owner
        link.phase("hunt starting", True)
        hands.switch("bot", "hunt")
        cfg.motor.use = "new"
        may = lambda: guard() and hands.owner == "bot" and (self.ways is None or self.ways.may())       # noqa: E731
        self.motor = motor = Motor(hands.bot.send, may, hz, cfg.humanize,
                                   link=hands.bot, mcfg=cfg.motor, t0=self.t0, log_path=self.rec.out / "keys.jsonl",
                                   style=lib, roles=G.roles_of(prof), facts=per.registry,
                                   period=1.0 / cfg.perception.bot_fps, attack_holds=H.attack_holds(prof)).start()
        door = H.Door(motor, style, hz, cfg.utility, graph)
        self.body = body = H.HuntBody(cfg, self.rec, say, link, per, brain, door, motor, prof, H.Expected(motor),
                                      self._on_lie, self.alarm, publish=self._publish, siren=self.siren)
        body.hand = self._hand
        body.limit(time.perf_counter() - self.t0)
        self.user = hands.run_keys(self.rec.out / "user", self.t0)
        self.sent0 = hands.leo.mark()
        say(f"the owner of the keys before the hunt: {self.before} (back to it when the hunt ends by a stop); the bot's "
            "now")
        L0, whence = LATE.start(cfg.check)
        self.late = LATE.Lateness(cfg.check, L0, motor.roles.get("jump"),
                                  lambda: per.registry.get("us.swing_s") if per.registry is not None else None,
                                  [k for r, k in motor.roles.items() if r.startswith("buff:")])
        motor.lateness = brain.look.late = L0
        say(f"the card's lateness L starts at {1000 * L0:.1f} ms ({whence}); corrected by the bot's own jumps in play")
        self._warm()
        if self.status is not None:
            return self.status
        self.swept = Collections().start()
        link.phase("hunting", False)
        try:
            self._loop(per, guard, motor, body, brain)
        except Exception as e:                          # noqa: BLE001 - the end on the spot
            if self.control_on or body.lie is not None or self._known():
                raise                                   # (the user is there, or is called: `run`)
            body.broke(e)
            self.status = body.status
        if body.end_kind in ("planned", "waited", "spot"):
            self._leave(body.end_kind != "spot")
        return self.status

    def _leave(self, at_once: bool) -> None:
        """The end nobody may be there for (the module's text)."""
        from ..runtime import exit_game
        from .live import NoFrame
        u = self.cfg.utility
        ways, owner = Ways(self, self.touched if self.body.end_kind == "waited" else None), self.end_owner
        self.ways = ways
        if self.hands.lost:
            if self.body.loud:
                self.alarm()
        elif at_once or self.body.loud or u.exit_game:
            self.end_owner = None
            self.hands.switch(self.before, "the hunt ended")            # (in the siren the keyboard is the user's)
            try:
                if exit_game.leave(at_once, u, self.hz, ways, self.say):
                    self.status += " -> the game is exited"
            except NoFrame as e:
                self.motor_release()
                exit_game.broke(f"the card: {e}", at_once, ways, self.say)
            except Exception as e:                                      # noqa: BLE001 - reported, the siren
                self.status = f"aborted: {type(e).__name__}: {e}"
                self.rec.log.write(traceback.format_exc())
                self.motor_release()
                exit_game.broke(f"AN ERROR: {type(e).__name__}: {e}", at_once, ways, self.say)
            finally:
                self.guard.leaving = False
                self.end_owner = self.end_owner or owner
            if ways.lied:
                self._on_lie(self.say)
                self.status, self.body.end_kind = "STOPPED: lie detector", "lie"

    def _warm(self) -> None:
        from . import source
        from .perceiver import cut
        seen, warmed, self.given = None, 0, None
        while warmed < WARM_LOOKS and self.status is None:
            self.poll(in_hunt=False)
            got, at = self.reader.latest(), self.finder.where
            if got is None or at is None or self.reader.ended:
                break
            if got[0] == seen:
                time.sleep(0.005)
                continue
            seen = got[0]
            self.given = got[1] - self.t0 - self.late.L
            self.per.observe(cut(source.as_frame(got[2]), *at), self.given, None, keys=[])  # (what needs our keys is
            #                                                                                 built now)
            warmed += 1
        if self.status is None and getattr(self.per, "K", None) is not None:
            self.hand_finder = HandFinder(self.per.dev)
        self.numbers["warmed"] = warmed

    def _move_L(self) -> None:
        """L goes on towards what the jumps say, before a look's time is made: everything that holds it, together."""
        d = self.late.step()
        if d:
            self.motor.lateness = self.body.brain.look.late = self.late.L
            ours = getattr(self.per, "ours", None)
            if ours is not None:
                ours[0].clock_moved(d, self.given or 0.0)

    def _loop(self, per, guard, motor, body, brain) -> str:
        from ..runtime.motor_check import view_of
        from ..runtime.pace import Pacer
        from . import source
        from .live import NoFrame
        from .perceiver import cut
        cfg, say = self.cfg, self.say
        late, level, passed, told = self.late, {}, 0, self.late.L
        pacer = self.pacer = Pacer(self.grab.grab, cfg.perception.bot_fps)
        self.work, self.lates = [], []
        try:
            while self.status is None:
                self.poll()
                if self.status is not None:
                    break
                if self.over():
                    self.status = "stopped: the program is ending (the window closed, Exit)"
                    break
                guard.update()
                kind, why = guard.off()
                if kind:
                    if self._held_up(kind, why):
                        continue
                    break
                if self.off is not None:
                    self._well_again()
                tick0 = time.perf_counter()
                frame, _ = pacer.next()
                arrival = self.grab.t - self.t0
                age = round(1000 * (self.grab.taken - self.grab.t), 2)
                self._move_L()
                L = late.L
                t = arrival - L
                if self.given is not None and t <= self.given:
                    passed += 1                         # (a frame the warm looks had)
                    continue
                self.given = t
                at = self.finder.where
                if at is None:
                    continue                            # (the guard says so at its next look)
                raw = cut(source.as_frame(frame), *at)
                keys = motor.tick(t)
                if self.owed:
                    keys, self.owed = self.owed + keys, []
                user = self.user.read()
                mine = sorted(keys + user, key=lambda k: k["t"]) if self.control_on or user else keys
                obs = per.observe(raw, t, None, keys=mine)
                tp = time.perf_counter()
                self._taped("lie_seen", bool(obs.lie_detector))
                extra = {"arrival": round(arrival, 4), "L": round(L, 4), "age_ms": age}
                self._age = age
                if self.control_on and (obs.lie_detector or per.mob_tracker is None):
                    motor.release_all()                 # (in a brain look the body says it)
                    if obs.lie_detector:
                        self._on_lie(say)
                        self.status = "STOPPED: lie detector"
                    else:
                        self.status = f"STOPPED: the tracker stopped ({per.shadow_error})"
                        self.alarm()
                    break
                if self.control_on:                     # the user's turn: looks, no brain step
                    self._control_look(t, obs, user, tick0, tp, extra)
                    continue
                v = view_of(per, obs, t, level)
                why = late.look(arrival, keys, v.seen, v.place, v.y, obs.hp_now)
                if why and not obs.lie_detector and body.lie is None:       # (stop rule 4; a Lie Detector is the body's)
                    body.end_here(why)
                    self.status = body.status
                    break
                if abs(late.target - told) >= 0.002:
                    say(f"L -> {1000 * late.target:.1f} ms (from {1000 * told:.1f}; {len(late.values)} jumps in play, "
                        f"their median {1000 * late.median():.1f})")
                    told = late.target
                body.begin(keys)
                body.corner = lambda: icons.corner_of(raw, card=True)       # noqa: B023 (called in this look)
                if not body.look(t, per.picture if self.every else None, obs, keys, tick0, self.grab.taken, tp, extra):
                    self.status = body.status
                    break
                taken = self.grab.taken                 # (the work of a look: from its frame taken, not the wait)
                self.work.append((1000 * (tp - taken), 1000 * (time.perf_counter() - taken), age))
        except NoFrame as e:
            motor.release_all()
            self.end_owner = "pc1"
            if not self._known():
                self.alarm()
            self.status = f"stopped: the card: {e}"
        self.numbers["passed_at_the_start"] = passed
        return self.status

    def _after(self, secs: float) -> None:
        """THE LOOKS AFTER THE END (as motor-check's, M4b): `secs` more looks, nothing pressed and no brain step, the
        commands still polled - where we stand once every key is up (G2's stop rows). Mode AFTER, our place in
        `timings.us`. A card that gives no frame ends them."""
        from . import source
        from .live import NoFrame
        from .perceiver import cut
        per, L, n = self.per, getattr(self.motor, "lateness", 0.0) or 0.0, 0
        per.pet_from = None                                 # (nobody feeds the pet any more)
        end = time.perf_counter() + secs
        try:
            while time.perf_counter() < end:
                self.poll(in_hunt=False)
                tick0 = time.perf_counter()
                frame, _ = self.pacer.next()
                at = self.finder.where
                if at is None:
                    continue
                arrival = self.grab.t - self.t0
                t = arrival - L
                if self.given is not None and t <= self.given:
                    continue
                self.given = t
                obs = per.observe(cut(source.as_frame(frame), *at), t, None, keys=self.user.read())
                self._taped("lie_seen", bool(obs.lie_detector))
                p = getattr(per.us, "place", None)
                us = ({"x": round(float(p.x), 1), "y": round(float(p.y), 1), "place": int(p.place)}
                      if p is not None and per.us.seen and p.x is not None else None)
                timings = {"tick_ms": round(1000 * (time.perf_counter() - tick0), 2), "arrival": round(arrival, 4),
                           "L": round(L, 4) if L else None, "us": us, "down": sorted(self.motor.held())}
                self.rec.tick(None, obs, [], "AFTER", timings, facts=None)
                n += 1
        except NoFrame as e:
            self.say(f"the looks after the end: the card: {e}")
        except Exception as e:                          # noqa: BLE001 - (what ended the hunt may be the perceiver's: the program goes on)
            self.say(f"the looks after the end: {type(e).__name__}: {e}")
        self.numbers["after_looks"] = n
        self.say(f"{n} looks after the end, nothing pressed (where we stand once every key is up)")

    def _control_look(self, t, obs, user, tick0, tp, extra) -> None:
        """A look of the user's turn (no brain step): its record and the look's snapshot."""
        link = self.link
        self.body.frames_n += 1
        timings = {"tick_ms": round(1000 * (tp - tick0), 2), "total_ms": round(1000 * (time.perf_counter() - tick0), 2),
                   **extra, "keys": [[k["t"], k["key"], k["down"]] for k in user], "down": sorted(self.user.state.down),
                   "draw": drawing_of(self.per, self.say).look(obs, keys=user),
                   "parts": dict(self.per.parts)}
        if link.on:
            timings["parts"]["publish"] = link.spent()
            link.look(self.rec.n + 1, obs, timings, self.rec.flags)
        self.rec.tick(self.per.picture if self.every else None, obs, [], "CONTROL", timings, facts=self.per.facts)

    def _publish(self, n, frame, obs, mode, timings, flags=()) -> None:
        publish_hunt(self.link, n, obs, mode, timings, flags, timings.get("L"), timings.get("age_ms"))

    def _on_lie(self, say) -> None:
        """The Lie Detector (the keys are up already): the siren, the keyboard to the second PC for the user."""
        self.end_owner = "user"
        self.hands.switch("user", "lie detector")
        if self.siren is not None:
            self.siren.see(True)
        self.link.phase("siren", True)
        say("LIE DETECTOR on screen -> every key up, the siren; YOUR KEYBOARD TYPES ON THE SECOND PC: answer it; a new "
            "hunt is your word")

    def _finish(self) -> None:
        hands, link, say = self.hands, self.link, self.say
        if self.control_on:
            self._taped("control", False)               # (a recording's Control period ends with the hunt)
        motor, body = getattr(self, "motor", None), getattr(self, "body", None)
        if body is not None and (body.loud or body.lie is not None and body.end_kind != "lie"):
            body.sound(False)                           # (a Lie Detector still up: observing sounds it)
        if motor is not None:
            left = sorted(motor.held())
            motor.release_all()
            motor.stop()
            owner = self.end_owner or ("user" if body is not None and body.lie is not None else self.before)
            if hands.lost:
                owner = "pc1"
            if hands.owner != owner:
                hands.switch(owner, "the hunt ended")
            say(f"the hunt ended: keys down before the release {', '.join(left) or 'none'}; the owner of the keys "
                f"now {hands.owner}")
            link.phase("hunt ending", True)             # (every key is up: an abort is acked now, not after the looks)
            if getattr(self, "pacer", None) is not None and not self.panel.quit:
                self._after(self.cfg.check.after_s)
            late = getattr(self, "late", None)
            if late is not None and getattr(self, "pacer", None) is not None:       # (it had looks)
                self.numbers.update(L=round(late.L, 5), late=late.numbers())
                reg = self.per.registry
                self.numbers["lags"] = {n: reg.get(n) for n in ("us.takeoff_lag_s", "us.cast_lag_s")} if reg else None
                kept = late.why is None and LATE.keep(late.L, self.cfg.check, len(late.values), self.run_dir.name)
                say(late.line() + (" - kept for the next hunt" if kept else ""))
            if getattr(self, "swept", None) is not None:
                self.numbers["gc"] = self.swept.stop()
            if body is not None:
                body.end(time.perf_counter() - self.t0)
            say(f"keys: {motor.sent} key events sent")
            say(motor.late_line())
            say(hands.leo.stats(self.sent0))
            if getattr(self, "user", None) is not None:
                self.numbers["user_keys"] = self.user.end(time.perf_counter())
        status = self.status or "ended"
        if body is not None:
            body.summary(status, time.perf_counter() - self.t0)
        else:
            say(status)
        if getattr(self, "pacer", None) is not None:
            say(self.pacer.line())
        if getattr(self, "work", None):
            w = np.array(self.work)
            p = lambda v: [round(float(q), 2) for q in np.percentile(v, (50, 90, 99, 100))]     # noqa: E731
            self.numbers.update(looks=len(w), tick=p(w[:, 0]), total=p(w[:, 1]), age=p(w[:, 2]),
                                total_over_33=int((w[:, 1] > 33.3).sum()))
            say(f"a look (the cut + observe) p50 / p90 / p99 / max {self.numbers['tick']} ms, with the brain and the "
                f"record {self.numbers['total']}, {self.numbers['total_over_33']} over 33.3; the frame's age when taken "
                f"{self.numbers['age']} ms")
        if self.polls:
            gaps = np.diff(self.polls) if len(self.polls) > 1 else np.zeros(1)
            self.numbers["polls"] = {"n": len(self.polls), "gap_max_ms": round(1000 * float(gaps.max()), 1)}
            say(f"polls: {len(self.polls)}, the longest gap between two {self.numbers['polls']['gap_max_ms']} ms")
        self.numbers.update(status=status, controls=getattr(self, "controls", 0), owner_at_end=hands.owner,
                            t0_perf=self.t0)            # (a look's t + this = perf_counter: board.jsonl's clock)
        (self.rec.out / "numbers.json").write_text(json.dumps(self.numbers, indent=1, default=str), encoding="utf-8")
        link.phase("observing", True)
        self.rec.close()
