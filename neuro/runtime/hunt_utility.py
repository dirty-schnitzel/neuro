"""The live loop of a hunt (`run` / `serve` on this PC, with the utility brain; PLAN-utility.md B1):

    capture -> the Perceiver + the tracker (us, mobs, players, spawn points, slots, meters; our sent keys handed in)
            -> brain/utility: the Situation, tier 1, tier 2 -> intents
            -> the Door: each intent to the Motor (neuro/motor/), by the profile's key for its role
            -> ticks.jsonl: the tick with the decision log (timings.u), what the brain cost (timings.brain_ms) and
               what the brain acted on (timings.track, `track_log`: us and the tracker's mob records as the Situation
               took them - a gate's row on "a seen live mob's body in the box" is graded on these, not on world.py's)

THE RECORD OF A TICK also holds what the dashboard shows (PLAN-dashboard.md D1; neuro/dash/link.py puts the same values
into its snapshot, so a finished run replays): timings.keys = OUR key events sent since the last tick, [t, key, down] -
the last ones, the release at the end, are in keys.jsonl alone -, timings.exp = the ExpMeter's total, rate over the hunt
and over the last 5 minutes, timings.gap_ms = since the frame perceived before (null after a pause), timings.serve =
F10's mode, a recording runs, a dashboard watches (1) and takes the picture (2); timings.draw = what the bot believes as
shapes on the picture (neuro/dash/draw.py), timings.parts.draw what making them cost; timings.parts.publish = the
dashboard's own cost.
THE HUNT'S LIMIT (PLAN-utility step 5): `HuntBody.limit` - a guard that ONE hunt does not go on for too long (the user,
2026-12-25): drawn from config `limit_min` at its start, counted from there on the run's clock (the user's keyboard and the pauses inside it count), handed to
the Rest goal, gone with the hunt. The goal's last rest made (`Utility.planned`: so it says too when our name tag stays hidden at the limit), or the scene
camera lost for `limit_camera_s` at the limit: the hunt ends as planned, with no alarm, and exit_game.leave has the rest - as after the brain's own stops.
WHERE WE STAND (step 5b, THE END ON THE SPOT; `HuntBody.end_here`): the bot can still see, but it must not walk - the tracker stopped, an error of the program in the
hunt's loop (`broke`), OUR PLACE LOST: the scene camera or our name tag not seen for `limit_camera_s`, together (a still rest's hidden tag is no fault; the limit and a
safe end have their own rules; a pause begins it anew). The alarm, then exit_game.leave: the siren for 10-30 s, the exit by its own looks and keys; nothing of the brain
is used after an error. An error in the exit itself: the siren. An error before the hunt has begun, with a Lie Detector up or after a key of the user's: the alarm, or a
line in the log; nothing is exited.
AN END THAT IS NOT THE USER'S (step 5b), the bot able to see and to move: THE SAFE END, the Rest goal's (brain/utility/rest.py; the reasons are the brain's: `_stop`).
From its first look the siren sounds (`HuntBody.sound`) until the game is exited; the bot goes to a safe place, hangs still with no key pressed and waits; then
exit_game.leave exits the game. No place to go to, none reached, the scene camera lost for `limit_camera_s` meanwhile: the end on the spot, `leave`'s too.
CALLED OFF by the user at any moment: the siren is over, nothing more is pressed, the game stays open. On the way that is F8 and the dashboard's Stop, Abort and
Exit (`until`; the bot's own keys go down then, no other key can be told from them), in the wait (`HuntBody.waits`), the siren on the spot and the exit any key of the keyboard and any
button of the dashboard; in the exit a key is the user's once the bot's last one has been up for `KEYS_UP_S`: between two tries, and while the game closes. A death: the alarm
alone, the game stays open - in the siren on the spot and in the exit too, where there is no brain: the HUD's number says it (exit_game.Pulse, `HuntBody.dead`).
THE EVENTS ARE LINES OF THE LOG: one a cast with its result and a potion's step (the brain's own words), the active
goal's changes, a hit on us (runtime/hits.py: said half a second after it, once it is sure; with a pet that drinks HP the ones
its potion hides too, and those end a rest: `Rest.struck`), every re-read of the
character's file (profile.News).

It reads THE TRACKER'S STATE directly (the Perceiver's `us`, `mob_tracker.records`, `registry`, `our_events`: until
PLAN-utility's switch they run in the Perceiver's shadow beside world.py) and always runs on the Motor - the tracker
needs our keys as they were sent. It does not start without them: no tracker (config Track.shadow off, no graph),
no style file, an `--area` node the map does not have.

THE LIE DETECTOR (step 5b; `HuntBody._lie`): the siren at once; the user answers it, never the bot. While only its announcement is up - 5-10 s and more - the bot goes
on to the nearest safe place (rest.py `flee`), no shot on purpose, and STOPS AT ONCE, every key up and nothing pressed after it, when: the user's mouse moves
or clicks (`hand`: this PC's own, or the hand in the card's picture, perception/hand.py), a key of the user's comes, the mini-game's window opens
(liedetector.is_game), it hangs still, no safe place is near enough, the announcement is gone (two answers of the detector running: one can miss it), the camera, the tracker or the brain says stop, or `lie_go_s`
(drawn, 8 s at most) are over. Then the hunt is over as ever: `on_lie`, the game stays open, nothing exits after it - in a safe end or the limit's last rest too.

OUTSIDE THE BRAIN, as in every hunt (runtime/hunt_v2.py): the game not
focused, its window moved or not 1366x768 -> keys up, pause; the scene camera not found -> every key released and no
brain step until it is found again (so no potion is pressed meanwhile either: PLAN-utility B1, "as today"); a look
more than config Motor `deadman_s` late -> the Motor has released every key at its tick, and the brain, which believes
its walk key still down and would stand there, starts afresh (`Motor.hung`); so it does when the key clock's guard let go
of the keys between two looks and sees nothing wrong any more (`Motor.dropped`).
THE BRAIN'S STOPS (B12): its own reason -> keys up, the alarm. An error in the loop, the tracker stopped -> the same (WHERE WE STAND);
after F8, Stop, Abort or Exit (`until`) an error is a line in the log alone.

THE DOOR (`Door`): door.py.

THE RATE (runtime/pace.py, as runtime/hunt_v2.py): the loop looks cfg.perception.bot_fps times a second (30;
`--bot-fps`). The Pacer takes the capture's 60 frames one at a time, hands every one to serve's recording (`rig.tap`)
and gives the loop every Nth; a pause resets it. The log's `rate:` line at the end: the rate asked and reached, the gap
between perceived frames, the late ticks; the `speed:` line is a tick's WORK, without the wait for its frame. Nothing
here or in the brain counts ticks - every wait is in seconds and the tick period is measured (Situation.period).
"""
import json
import math
import random
import time
import traceback

from pathlib import Path

import numpy as np

from .. import keyboard, profile
from ..brain.utility import Utility
from ..brain.utility import style as styles
from ..brain.utility.tiers import Tap
from ..dash.draw import drawing_of
from ..dash.link import Link
from ..keyboard import FocusLost, foreground_title, sender_mark, sender_stats
from ..motor import gestures as G
from ..motor.library import Library
from ..motor.motor import Motor
from ..perception import hud, icons, pet
from ..perception.hand import MOVED_PX
from ..perception.perceiver import Perceiver
from ..scene import PLAY_H
from . import exit_game, window
from .door import SIDE, Door, Expected, Hands  # noqa: F401 (theirs are the names others ask for here)
from .exp_meter import ExpMeter
from .hits import HitWatch, PetSlots, buff_cost
from .pace import Pacer, checked_grab, speed_line


PLAY_W = 1366                       # the picture's width, native
KEYS_UP_S = 0.25                    # the bot's last key-up has reached Windows by then, through the board too: a key down after it is the user's
CALLED_OFF = "the exit is called off, the game stays open"
GREY = np.array([0.114, 0.587, 0.299], np.float32)      # BGR -> brightness


def picture_of(obs, perceiver) -> tuple | None:
    """What of the map the picture shows (Situation.view): the play area from the scene camera, and the windows over it -
    the minimap as measured, the game's own at the right and the hotkeys (perception/hud.UI_RECTS; the chat minimized)."""
    if obs.scene_cam is None:
        return None
    cx, cy = float(obs.scene_cam[0]), float(obs.scene_cam[1])
    ui = [getattr(perceiver, "minimap", None) or hud.UI_RECTS[0], hud.UI_RECTS[1], hud.QUICKSLOT_RECT]
    return ((cx, cy, cx + PLAY_W, cy + PLAY_H), tuple((cx + a, cy + b, cx + c, cy + d) for a, b, c, d in ui))


def track_log(s, records, half) -> dict | None:
    """What the brain acted on, for the tick's record - no more than a row on "a seen live mob's body in the box at a
    moment" needs: us = [x, y, place, the side faced] (the Situation's) and every mob record the Situation took (the
    tracker's confirmed ones) = [id, kind, x, y of its feet, its body's half width (`half(kind)`: the Look's), its
    state, seen on this frame]; x_cast = the Situation's forecast of our x at the next cast's key; x_off = [left, right]
    where a moving jump-shot to that side takes off, x_turn = where a turning ground shot's key is taken (None: we face
    no side) - the moving and turning shots' own forecasts (PLAN-damage D-6; each option's row holds its `x` and `end`).
    The box itself is the registry's (`us.throw_px`; the brain's: the star's band,
    `us.throw_band`; the tracker's: `us.throw_box`)."""
    if s is None:
        return None
    r = lambda v: None if v is None else round(float(v), 1)             # noqa: E731
    off = getattr(s, "x_off", None) or {}
    return {"us": [r(s.x), r(s.y), s.place, int(s.facing)] if s.seen else None,
            "x_cast": r(getattr(s, "x_cast", None)),        # where the brain expects the next cast's key to find us
            "x_off": [r(off.get(-1)), r(off.get(1))] if off else None,
            "x_turn": r(getattr(s, "x_turn", None)),
            "mobs": [[int(m.id), int(m.kind), r(m.x), r(m.y), r(half(m.kind)), m.state, bool(m.seen)]
                     for m in records or () if m.confirmed]}


def keys_of(prof, use: str) -> set:
    """The keys of the profile's items (hp, mp) or skills (buff) of that use."""
    return {x.key for x in (*prof.items, *prof.skills) if x.use == use and x.key}


def brain_line(ms) -> str:
    """'brain: ms p50 / p90' over the hunt's ticks: the Situation + both tiers (PLAN-utility B1's cost target)."""
    if not ms:
        return "brain: no ticks"
    v = sorted(ms)
    return (f"brain: the Situation + both tiers p50 {v[len(v) // 2]:.3f} ms, p90 {v[int(0.9 * (len(v) - 1))]:.3f} ms, "
            f"max {v[-1]:.3f} ms over {len(v)} ticks (the target: p50 <= 0.5, p90 <= 1.5)")


def exp_now(exp: ExpMeter) -> dict:
    return {"total": exp.total, "hour": round(exp.per_hour()), "last5": round(exp.recent_per_hour()),
            "level_ups": exp.level_ups}


class HuntBody:
    """THE HUNT'S PER-LOOK BODY (PLAN-card-hunt C8): everything a look of a utility hunt does once its frame is perceived -
    the EXP, a hit on us, the character's file, the Lie Detector, the tracker's stop, the scene camera, the brain's step,
    the Door, the log's lines, the tick's record and the dashboard's snapshot. The host's loop (`hunt_utility`: the
    Pacer on the screen, the focus) and the card's (card/hunt.py: the card's frames, L, the guard, the owner of the keys)
    both call it, so PLAN-utility's later steps land in both. `on_lie(say)`: the program's own answer to a Lie Detector
    (the keys are up already); `alarm()`: the siren of a stop; `publish(n, frame, obs, mode, timings, flags)`: the snapshot
    (None: `link.tick`, the host's)."""

    def __init__(self, cfg, rec, say, link, perceiver, brain, door, motor, prof, expected, on_lie, alarm, publish=None, siren=None):
        self.cfg, self.rec, self.say, self.link, self.perceiver = cfg, rec, say, link, perceiver
        self.brain, self.door, self.motor, self.prof, self.expected = brain, door, motor, prof, expected
        self.on_lie, self.alarm = on_lie, alarm
        self.siren, self.loud = siren, False                # card/live.Siren (None: silent); it sounds for an end of the bot's own
        self.beeped = False                                 # the alarm has sounded
        self.hand = None                                    # () -> what the user's mouse has just done, or None; asked while a Lie Detector is up
        self.lie = None                                     # a Lie Detector came: {"t", "until", "why": what has stopped the bot}
        self.publish = publish or link.tick
        self.exp = ExpMeter()
        self.news = profile.News(perceiver.profile_watch)
        self.hits, self.hp_keys, self.buff_keys = HitWatch(buff_cost(prof, perceiver.registry)), keys_of(prof, "hp"), keys_of(prof, "buff")
        self.pet = PetSlots(prof, perceiver.registry)       # the potions the pet drinks: they hide hits
        self.goal, self.tg0, self.owed = None, None, []     # the active goal as last said; the last frame's time; the
        self.status, self.frames_n = "ok", 0                # keys no record holds yet
        self.speed = []                                     # (tick ms, perceiver parts) per tick
        self.lost_t, self.lost_n, self.n_lost = 0.0, 0, 0   # the scene camera: lost since (s), ticks so far, pauses
        self.placed_t = None                                # our place last known (the module's text, OUR PLACE LOST); None: the next look begins it
        self.broken = False                                 # an error ended the hunt: nothing of the brain is used any more
        self.hung = self.dropped = 0                        # the Motor's late ticks, its guard's losses the brain has been told of
        self.limit_t = None                                 # the hunt's limit on the run's clock (`limit`)
        self.corner = None                                  # () -> the picture's top right corner as brightness (the card's; None: of
        #                                                     the frame given to `look`): Dark Sight's icon, when the Rest goal asks
        self.end_kind = None                                # why it stopped: "planned" (the limit) / "waited" (a safe end, its wait over) /
        #                                                     "spot" (where we stand) / "alarm" (a death: nothing follows) / "lie"

    def sound(self, on: bool) -> None:
        """The siren of an end that is not the user's, until it is told to stop."""
        self.loud = on
        if self.siren is not None:
            self.siren.endless = on
            self.siren.see(on)

    def beep(self) -> None:
        self.beeped = True
        self.alarm()

    def end_here(self, status: str) -> bool:
        """The end on the spot (the module's text, WHERE WE STAND): every key up, the alarm - a safe end's siren goes on instead -; the loop's `leave` has the rest."""
        self.motor.release_all()
        self.status, self.end_kind = status, "spot"
        self.link.phase("siren", True)
        if not self.loud:
            self.beep()
        return False

    def broke(self, e: Exception) -> None:
        """An error of the program in the hunt's loop (called where it is caught)."""
        self.broken = True
        self.rec.log.write(traceback.format_exc())
        self.end_here(f"aborted: {type(e).__name__}: {e}")

    def dead(self) -> None:
        """We died in the siren on the spot or in the exit (exit_game.leave has let go of every key and of the siren): the alarm, the game stays open."""
        self.status, self.end_kind = f"STOPPED: we died (the hunt had ended: {self.status})", "alarm"
        self.link.phase("siren", True)
        self.beep()

    def _lost(self, t: float, obs) -> str | None:
        """Our place not known for `limit_camera_s` in an ordinary hunt (the module's text, OUR PLACE LOST) -> the words."""
        cam, s = obs.scene_cam is not None, self.brain.situation if obs.scene_cam is not None else None
        if self.placed_t is None or cam and (s is None or s.seen or self.brain.still):
            self.placed_t = t
        if self.loud or self.limit_t is not None and t >= self.limit_t or t - self.placed_t < self.cfg.utility.limit_camera_s:
            return None
        return f"{'our name tag' if cam else 'the scene camera'} is not seen, our place not known for {t - self.placed_t:.0f} s"

    def waits(self) -> bool:
        """A safe end's wait runs, the bot's last key up for `KEYS_UP_S`: a key that is down now is the user's."""
        h = self.brain.hanging if self.loud else None
        return h is not None and h >= KEYS_UP_S

    def afresh(self) -> None:
        """After a pause (the game not focused, the user's keyboard, the window not seen; every key is up): the brain starts afresh, our place is read
        anew from the next look, no gap is counted across it."""
        self.tg0 = self.placed_t = None
        self.dropped = self.motor.dropped                   # (the guard may have seen it before the loop did)
        self.brain.reset()

    def limit(self, now: float) -> None:
        """This hunt's limit, counted from its start, `now` on the run's clock: drawn, or `--limit`'s. It is the Rest goal's to act on: a style without its
        part has none."""
        u = self.cfg.utility
        if self.brain.rest is None or u.limit == "off":
            self.say(f"the hunt's limit: OFF ({'--limit off' if u.limit == 'off' else 'the style has no `rest` part'})")
            return
        minutes = random.uniform(*u.limit_min) if u.limit is None else u.limit
        self.say(f"the hunt's limit: {minutes:.0f} min from its start")
        self.limit_t = now + 60.0 * minutes
        self.brain.rest.limit_at(self.limit_t)

    def _lie(self, t: float, obs) -> str | None:
        """A Lie Detector is up, or was at the look before (the module's text) -> why the bot stops now, None: it goes on to a safe place."""
        d = getattr(self.perceiver, "lie_detector", None)
        game = getattr(d, "is_game", lambda: True)()                # (nobody to say which window it is: the game)
        first = self.lie is None
        if first:
            secs = random.uniform(*self.cfg.utility.lie_go_s)
            self.lie = {"t": t, "until": t + secs, "why": None, "missed": 0, "answer": None}
            if self.siren is not None:
                self.siren.see(True)
            go = not game and self.brain.flee(secs)
            self.say("LIE DETECTOR on screen (" + ("its mini-game" if game else "announced") + "): the siren; " + (
                f"to the nearest safe place, {secs:.0f} s at most - your mouse or a key stops the bot" if go else "the bot stops where it is"))
            if not go:
                return "the mini-game is open" if game else "it is in a safe place" if self.brain.still else "there is no safe place on this map"
        answer = getattr(d, "answers", self.frames_n)               # (it looks every 0.3 s: the looks between show its last answer again)
        if answer != self.lie["answer"]:
            self.lie.update(answer=answer, missed=0 if obs.lie_detector else self.lie["missed"] + 1)
        hand = self.hand() if self.hand is not None else None
        return (self.lie["why"] or (f"your hand: {hand}" if hand else None) or ("the announcement is gone" if self.lie["missed"] >= 2 else None)
                or ("the mini-game is open" if game else None) or ("it hangs still in a safe place" if self.brain.still else None)
                or ("the scene camera is lost" if obs.scene_cam is None else None) or ("the tracker stopped" if self.perceiver.mob_tracker is None else None)
                or ("its seconds are over" if t >= self.lie["until"] else None))

    def hand_over(self, why: str) -> bool:
        """The Lie Detector is the user's from here on: every key is up."""
        self.motor.release_all()
        self.say(f"the bot has stopped: {why}")
        self.loud = False
        if self.siren is not None:
            self.siren.endless = False                      # (it is the Lie Detector's from now on)
        self.on_lie(self.say)
        self.status, self.end_kind = "STOPPED: lie detector", "lie"
        return False

    def _icon(self, frame, t: float) -> None:
        """Dark Sight's icon for the Rest goal, and its Speed for the facts - read only while the goal asks."""
        rest, buffs = self.brain.rest, self.perceiver.buffs
        if rest is None or not rest.wants_icon:
            return
        rest.icon = icons.hidden(self.corner() if self.corner is not None else icons.corner_of(frame))
        if buffs is not None:
            buffs.hidden(rest.icon, t)

    def _pet(self, t: float) -> None:
        """The look for our pet to the Feed goal, and from when it wants the next one to the Perceiver (perception/pet.py)."""
        feed = self.brain.feed
        if feed is None:
            return
        if pet.is_sad(getattr(self.perceiver.facts, "pet", None)):
            feed.saw(t)
        self.perceiver.pet_from = feed.look_from

    def begin(self, keys) -> None:
        """A look's start: its keys (`motor.tick`'s) owed to the next record."""
        self.frames_n += 1
        self.owed += [[k["t"], k["key"], k["down"]] for k in keys]

    def look(self, t: float, frame, obs, keys, tick0: float, tg: float, tp: float, extra: dict | None = None) -> bool:
        """One perceived look. `tick0`: the look's start, `tg`: its frame taken, `tp`: perceived (perf_counter);
        `extra`: the program's own fields of the record (the card's). -> False: the hunt stops (`status` says why)."""
        cfg, rec, say, link, perceiver, brain, motor = (self.cfg, self.rec, self.say, self.link, self.perceiver,
                                                       self.brain, self.motor)
        if line := self.exp.update(t, obs.exp_points):
            say(line)
        downs = [(k["t"], k["key"]) for k in keys if k["down"]]
        for h in self.hits.update(t, obs.hp_now, [d for d, k in downs if k in self.hp_keys],
                                  [(d, k) for d, k in downs if k in self.buff_keys], self.pet.update(t, perceiver.us.slots.keys, downs) if self.pet.on else None,
                                  obs.hp_max):
            say(f"hit on us at {h['t']:.2f} s: HP {h['before']} -> {h['after']}" + (", hidden by the pet's potion" if h["hidden"] else ""))
            if h["hidden"] and brain.rest is not None:
                brain.rest.struck = h["t"]       # (a fall of the HP it sees itself)
        for line in self.news.lines(perceiver.profile_watch):
            say(line)
            link.character(perceiver.profile_watch)
        if (obs.lie_detector or self.lie is not None) and (why := self._lie(t, obs)):
            return self.hand_over(why)
        if perceiver.mob_tracker is None:
            return self.end_here(f"STOPPED: the tracker stopped ({perceiver.shadow_error})")
        stop, planned, spot = None, None, False
        if obs.scene_cam is None:        # no camera: no presses until it is found again
            if self.lost_n == 0:
                motor.release_all()
                self.lost_t, self.n_lost = t, self.n_lost + 1
                say("PAUSED: scene camera " + ("not found yet" if self.frames_n == 1 else "lost")
                    + " -> keys released, no presses until it is found")
            self.lost_n += 1
            if self.loud:                    # (a safe end)
                if t - self.lost_t >= cfg.utility.limit_camera_s:
                    planned, spot = f"{brain.ending}: the scene camera is lost", True
            elif self.limit_t is not None and t - max(self.limit_t, self.lost_t) >= cfg.utility.limit_camera_s:
                planned = "the hunt's limit: the scene camera is lost"
        else:
            if self.lost_n:
                say(f"scene camera found again after {t - self.lost_t:.2f} s ({self.lost_n} ticks) -> resumed")
            if motor.hung > self.hung:       # the Motor let go of every key at this look's tick (or at one without the camera)
                say(f"a look over {cfg.motor.deadman_s:g} s late -> keys released, the brain starts afresh")
            dropped = motor.dropped          # (once: the clock's thread counts)
            if dropped > self.dropped:
                motor.release_all()          # (what was pressed since, for a wish the brain is about to forget)
                say("the guard let go of the keys between two looks -> the brain starts afresh")
            if self.lost_n or motor.hung > self.hung or dropped > self.dropped:
                brain.reset()
                self.lost_n, self.hung, self.dropped = 0, motor.hung, dropped
            if perceiver.profile_watch.profile is not self.prof:     # the character's file was edited
                prof = self.prof = perceiver.profile_watch.profile
                brain.set_profile(prof)
                self.hp_keys, self.buff_keys = keys_of(prof, "hp"), keys_of(prof, "buff")
                self.pet = PetSlots(prof, perceiver.registry)
                motor.roles = G.roles_of(prof)
                motor.fam = {k: G.family(r) for r, k in motor.roles.items()}
                say(f"profile read again: the keys of its potions {json.dumps(brain.look.item_keys)}")
            buffs = perceiver.buffs
            self._icon(frame, t)
            self._pet(t)
            acts, stop = brain.step(t, perceiver.us.state(), perceiver.mob_tracker.records, keys,
                                    perceiver.our_events, None if buffs is None else buffs.until, self.expected,
                                    picture_of(obs, perceiver))
            if brain.leaving:                    # (from the next look on: the end may have begun in this one)
                perceiver.pet_from = None
            planned = brain.planned
            if brain.ending is not None:
                spot = planned is not None and brain.spot
                if not self.loud:
                    self.sound(True)
                    say(f"THE SAFE END: {brain.ending} -> the siren until the game is " + ("exited" if cfg.utility.exit_game else "left by you (--no-exit-game)")
                        + "; to a safe place, a wait there; F8 or the dashboard calls it off, in the wait any key of yours")
            self.door.see(brain.situation)
            self.door.do(acts, brain.situation)
            for a in acts:
                if isinstance(a, Tap) and a.goal.startswith("potion"):
                    g = brain.log["goals"][a.goal]["terms"]
                    say(f"{a.role.upper()} {g['share']:.0%} under " + ("the critical line" if a.urgent else
                        f"its line {g['line']:.0%}") + f" -> {a.role.upper()} potion {a.n + 1}")
            for line in brain.lines() + self.door.lines + brain.events():
                say(line)
            self.door.lines.clear()
            if brain.log["fg"] != self.goal:
                say(f"goal: {self.goal or 'none'} -> {brain.log['fg'] or 'none'}")
                self.goal = brain.log["fg"]
        lost = self._lost(t, obs)
        tb = time.perf_counter()
        lost_n, tg0 = self.lost_n, self.tg0
        timings = {"grab_ms": round(1000 * (tg - tick0)), "perceive_ms": round(1000 * (tp - tg)),
                   "brain_ms": round(1000 * (tb - tp), 3), "total_ms": round(1000 * (tb - tick0)),
                   "gap_ms": None if tg0 is None else round(1000 * (tg - tg0), 2),
                   "held": sorted(motor.want), "down": sorted(motor.held()),
                   "u": brain.log if not lost_n else None,
                   "track": None if lost_n else track_log(brain.situation, perceiver.mob_tracker.records,
                                                          brain.look._half),
                   "draw": drawing_of(perceiver, say).look(obs, None if lost_n else brain, keys),
                   "paused": "scene camera" if lost_n else None,
                   "keys": self.owed, "exp": exp_now(self.exp), "serve": link.state(), **(extra or {})}
        self.tg0, self.owed = tg, []
        if getattr(perceiver, "parts", None) or link.on:
            timings["parts"] = {**perceiver.parts, "publish": link.spent()} if link.on else perceiver.parts
        self.speed.append((1000 * (tb - tg), dict(getattr(perceiver, "parts", None) or {})))
        mode = "PAUSED" if lost_n else brain.mode
        self.publish(rec.n + 1, frame, obs, mode, timings, rec.flags)
        rec.tick(frame, obs, [], mode, timings, facts=getattr(perceiver, "facts", None))
        if self.lie is not None and (stop or planned or lost or brain.still):       # (it wins over every end)
            return self.hand_over(stop or planned or lost or "it hangs still in a safe place")
        if planned:                          # (no alarm: nothing went wrong; what follows is the loop's - runtime/exit_game.leave)
            motor.release_all()
            self.status, self.end_kind = f"{'STOPPED' if self.loud else 'ended'}: {planned}", "planned" if not self.loud else "spot" if spot else "waited"
            if self.loud:
                link.phase("siren", True)
            return False
        if stop:
            motor.release_all()
            self.status, self.end_kind = f"STOPPED: {stop}", "alarm" if brain.died else "spot"
            link.phase("siren", True)
            if self.loud:
                self.sound(False)
            self.beep()
            return False
        return True if lost is None else self.end_here(f"STOPPED: {lost}")

    def end(self, t: float) -> None:
        """The hunt's end, every key up already: the last snapshot, the brain's and the hits' last lines. `t`: the run's
        time now."""
        link, say = self.link, self.say
        link.phase("hunt ending", True)
        if link.on:                              # (the block holds one snapshot: the last tick's is left a tick's time)
            time.sleep(1.0 / self.cfg.perception.bot_fps)
        link.last(self.rec.n + 1, t, self.owed + [[k["t"], k["key"], k["down"]] for k in self.motor.sent_events],
                  exp_now(self.exp))
        for line in () if self.broken else self.brain.finish("the hunt ended"):
            say(line)
        for h in self.hits.finish():
            say(f"hit on us at {h['t']:.2f} s: HP {h['before']} -> {h['after']}")

    def summary(self, status: str, elapsed: float) -> None:
        """The closing lines after the status: EXP, potions, Combat, the scene camera, stats, the costs."""
        say, brain, door = self.say, self.brain, self.door
        say(status)
        say(self.exp.summary())
        pots = {use: {"asked": p.asked, "presses": p.presses, "steps": p.steps} for use, p in brain.potions.items()}
        say(f"potions {json.dumps(pots)}; taps the hand refused {door.refused}; rho at the end {brain.rho.value:.2f} EXP "
            f"a second")
        if brain.combat is not None:
            say("combat " + json.dumps(dict(brain.combat.stats)) + f"; the Motor's expectations seen: "
                f"{door.confirmed['takeoff']} take-offs, {door.confirmed['cast']} casts; not seen in their window: "
                f"{door.missed}; gestures taken back (still in the air at the landing expected): {door.late_landings}")
        say(f"scene camera: paused {self.n_lost} time(s)" + (f", still lost at the end ({self.lost_n} ticks)"
                                                              if self.lost_n else ""))
        say("stats " + json.dumps(dict(brain.stats, frames=self.frames_n,
                                       fps=round(self.frames_n / max(elapsed, 1e-6), 1))))
        say(brain_line(brain.ms))
        say(speed_line(self.speed))


class NotStarted(Exception):
    """A hunt that cannot start: the reason, said by the caller."""


def load_style(cfg):
    """The brain's style file (styles/<Utility.style>.brain.json) -> the style, or NotStarted."""
    try:
        return styles.load(cfg.utility.style)
    except styles.StyleError as e:
        raise NotStarted(f"the style file: {e}") from e


def area_of(cfg, graph, map_id, area) -> frozenset | None:
    """The hunt's graph nodes (serve's F9 marks, `--area`; None: the whole map), or NotStarted when the map lacks one."""
    area = frozenset(area or cfg.utility.area or ()) or None
    if area is not None:
        bad = sorted(n for n in area if graph is None or n not in graph.index)
        if bad:
            raise NotStarted(f"the area: {', '.join(map(str, bad))} are no nodes of map {map_id}'s graph")
    return area


def cannot_play(prof, cfg) -> str | None:
    """Why the bot cannot hunt with this character, or None: it plays those who throw stars - the weapon classes whose throw is measured (config Events.flight)."""
    if prof.weapon_class in cfg.events.flight:
        return None
    carries = f"his weapon ({prof.weapon}) is a {prof.weapon_class}" if prof.weapon_class else "his file names no weapon that is known"
    return (f"{prof.name} cannot hunt: {carries} and this bot plays star throwers only - the bot that plays the spearman is on the branch spearman-old-bot")


def make_brain(cfg, perceiver, style, hz, map_id, graph, area, say):
    """The brain on a perceiver whose tracker runs -> (brain, the hands' library, the profile), the lines said; or
    NotStarted."""
    if getattr(perceiver, "mob_tracker", None) is None:
        raise NotStarted("the tracker: it does not run (config Track.shadow, the map's graph) and the utility brain "
                         "reads it")
    prof = perceiver.profile_watch.profile
    if why := cannot_play(prof, cfg):
        raise NotStarted(f"the character: {why}")
    if style.combat is None:
        raise NotStarted(f"the style file: {style.path} has no `combat` part (tools/brain/shot_habit.py fit writes it)")
    hands = Path(styles.STYLES) / f"{cfg.motor.style or cfg.utility.hands}.json"
    if not hands.exists():
        raise NotStarted(f"the hands' style file: no {hands} (tools/brain/style_fit.py builds it)")
    lib = Library.load(hands, seed=cfg.humanize.seed, smooth=cfg.motor.smooth)
    brain = Utility(cfg, perceiver.registry, prof, style, hz, map_id, graph, area=area, hands=lib)
    say(brain.describe())
    say(f"the hands: style {hands.name}; the bot looks {cfg.perception.bot_fps} times a second")
    say(f"character {prof.name}: the keys of its potions " + json.dumps(brain.look.item_keys)
        + (f"; the area: nodes {', '.join(map(str, sorted(area)))}" if area else "; the area: the whole map"))
    return brain, lib, prof


def attack_holds(prof) -> bool:
    return bool(next((s.hold for s in prof.skills if s.key and s.key == prof.roles().get("attack")), False))


class HostHand:
    """This PC's mouse, for a Lie Detector: `HuntBody.hand`. `cursor()`: its place in the picture (capture.Screen.cursor), None: outside."""

    def __init__(self, cursor):
        self.cursor, self.at, self.looks = cursor, None, 0

    def __call__(self) -> str | None:
        from .runner import _key_down
        at, self.looks = self.cursor(), self.looks + 1
        if any(_key_down(vk) for vk in (1, 2, 4)):
            return "a click"
        if self.looks == 1:
            self.at = at
        elif (at is None) != (self.at is None) or at is not None and math.dist(at, self.at) >= MOVED_PX:
            return "the mouse"
        return None


def any_key() -> bool:
    """Is a key of this PC's keyboard down now."""
    from .runner import _key_down
    return any(_key_down(vk) for vk in range(8, 255))


class HostWays:
    """What this PC's loop lends the end of a hunt (runtime/exit_game.leave)."""

    def __init__(self, screen, kb, motor, pacer, until, t0, body, lie=None, offered: int | None = None):
        """`offered`: the dashboard's buttons that called nothing off (Link.offered); None: those up to now."""
        self.screen, self.kb, self.motor, self.pacer, self.until, self.t0, self.body = screen, kb, motor, pacer, until, t0, body
        self.siren, self.death = body.sound, body.dead
        self.lie, self.lied, self.died, self.stopped, self.pulse = lie, False, False, False, exit_game.Pulse()
        self.offered = body.link.offered if offered is None else offered
        self.mine(False)

    def idle(self) -> None:
        self.motor.tick(time.perf_counter() - self.t0)
        time.sleep(0.03)

    def look(self) -> tuple:
        t = time.perf_counter() - self.t0
        self.motor.tick(t)
        try:
            frame, tg = self.pacer.next()
            self.lied = self.lied or self.lie is not None and bool(self.lie.check(frame, tg - self.t0)[0])
            self.died = self.died or self.pulse.dead(frame)
            return tg - self.t0, frame @ GREY, True
        except FocusLost as e:                  # (not in front: no picture, no key)
            time.sleep(0.03)
            return t, None, getattr(e, "state", None) != "gone"

    def user(self) -> bool:
        """F8, any button of the dashboard's; any key of the keyboard, the bot's own up for `KEYS_UP_S`. Once it was, it is."""
        self.stopped = (self.stopped or self.until() is not None or self.body.link.offered != self.offered
                        or time.perf_counter() >= self.up_t and any_key())
        return self.stopped

    def press(self, key: str, secs: float) -> None:
        self.motor.press_key(key, secs)
        self.up_t = time.perf_counter() + secs + KEYS_UP_S

    @property
    def loud(self) -> bool:
        return self.body.loud

    def mine(self, on: bool) -> None:
        if not on:
            self.motor.release_all()                                    # (what is down, and what was handed over and is not written yet)
            self.up_t = time.perf_counter() + KEYS_UP_S


def hunt_utility(rig, rec, t0: float, until, area=None) -> str:
    """`area`: the graph nodes to hunt on (serve's F9 marks, `--area`); None: the whole map."""
    from ..card.live import Siren
    from .runner import _on_lie, alarm, refuse
    cfg, kb, screen, hz = rig.cfg, rig.kb, rig.screen, rig.hz
    link = getattr(rig, "link", None) or Link()

    def say(msg):
        rec.say(f"{time.perf_counter() - t0:7.2f}s {msg}")

    def no(why):
        say(f"NOT STARTED: {why}")
        return "not started: " + why.split(":")[0]

    why = refuse(rig)
    if why is not None:
        return no(why)
    graph = getattr(rig.kit, "graph", None)
    try:
        style = load_style(cfg)
        area = area_of(cfg, graph, rig.kit.map_id, area)
        rig.locator.origin = None
        pet.give(rig.kit, profile.active(), say=say)
        perceiver = Perceiver(cfg, rig.self_tag, rig.kit, lie_detector=rig.lie, locator=rig.locator)
        brain, lib, prof = make_brain(cfg, perceiver, style, hz, rig.kit.map_id, graph, area, say)
    except NotStarted as e:
        return no(str(e))
    motor = Motor(kb.send, kb.focused, hz, cfg.humanize, link=keyboard.sender(), mcfg=cfg.motor, t0=t0,
                  log_path=rec.out / "keys.jsonl", style=lib, roles=G.roles_of(prof), facts=perceiver.registry,
                  period=1.0 / cfg.perception.bot_fps, attack_holds=attack_holds(prof)).start()
    door = Door(motor, style, hz, cfg.utility, graph)
    siren = Siren()
    body = HuntBody(cfg, rec, say, link, perceiver, brain, door, motor, prof, Expected(motor),
                    lambda say: (siren.see(False), _on_lie(rig, say, "LIE DETECTOR on screen -> keys released")), alarm, siren=siren)
    body.hand = HostHand(screen.cursor)
    body.limit(time.perf_counter() - t0)
    sent0 = sender_mark()
    start = time.perf_counter()
    pacer = Pacer(checked_grab(screen, kb), cfg.perception.bot_fps, tap=getattr(rig, "tap", None))
    say(f"rate: the bot looks {pacer.bot_fps} times a second (1 of every {pacer.every} frames of the capture's 60; a "
        "recording gets every frame)")

    def leaving():
        """The end that is not the user's (exit_game.py); an error in it: the siren."""
        if body.end_kind not in ("planned", "waited", "spot"):
            return
        at_once = body.end_kind != "spot"
        ways = HostWays(screen, kb, motor, pacer, until, t0, body, rig.lie, offered if body.end_kind == "waited" else None)
        try:
            if exit_game.leave(at_once, cfg.utility, hz, ways, say):
                body.status += " -> the game is exited"
        except Exception as e:                   # noqa: BLE001 - reported, the siren
            body.status = f"aborted: {type(e).__name__}: {e}"
            rec.log.write(traceback.format_exc())
            motor.release_all()
            return exit_game.broke(f"AN ERROR: {type(e).__name__}: {e}", at_once, ways, say)
        if ways.lied:
            body.on_lie(say)
            body.status, body.end_kind = "STOPPED: lie detector", "lie"

    offered = link.offered                       # the dashboard's buttons that called nothing off: up to a safe end's wait
    try:
        while (reason := until()) is None:
            try:
                tick0 = time.perf_counter()
                frame, tg = pacer.next()         # every frame on the way went to serve's F5 / F6 recording
                t = tg - t0
                keys = motor.tick(t)             # the heartbeat; our keys sent up to this frame -> the tracker
                body.begin(keys)
                obs = perceiver.observe(frame, t, screen.cursor(), keys=keys)
                if not body.look(t, frame, obs, keys, tick0, tg, time.perf_counter()):
                    break
                if not body.waits():
                    offered = link.offered
                elif any_key() or link.offered != offered:
                    body.status = f"stopped by a key of yours: {CALLED_OFF}"
                    break
            except FocusLost as e:
                motor.release_all()
                link.phase("paused", True)
                say(window.pause_line(e, foreground_title))
                paused = time.perf_counter()
                back = window.wait_back(screen, kb.focused, hz, say, lambda: until() is None, e)
                body.exp.pause(time.perf_counter() - paused)
                pacer.reset()                    # no gap counted across the pause; the next frame is perceived
                if back:
                    link.phase("hunting", False)
                    say("resumed")
                    body.afresh()
                    time.sleep(hz.vary(1.0))
        else:
            if reason != "time":
                body.status = reason + (f": {CALLED_OFF}" if body.loud else "")
        leaving()
    except Exception as e:                       # noqa: BLE001 - report anything, keys are released below
        if body.end_kind is None and body.lie is None and until() is None:
            body.broke(e)                        # (the end on the spot)
            leaving()
        else:
            body.status = f"aborted: {type(e).__name__}: {e}"
            rec.log.write(traceback.format_exc())
            motor.release_all()
            if not body.beeped and body.end_kind != "lie" and until() is None:       # (a Lie Detector on its way: no exit follows)
                link.phase("siren", True)
                alarm()
    finally:
        if body.loud or body.lie is not None and body.end_kind != "lie":
            body.sound(False)                        # (a Lie Detector still up: serve looks for it between hunts too)
        motor.release_all()
        motor.stop()
        rig.kb.release_all()
        body.end(time.perf_counter() - t0)
        if getattr(rig, "watch", None) is not None and isinstance(perceiver.profile_watch, profile.Watcher):
            rig.watch.adopt(perceiver.profile_watch)     # serve goes on from this hunt's last look at the file
        say(f"keys: {motor.sent} key events sent")
        say(motor.late_line())
        if sender_stats(sent0):
            say(sender_stats(sent0))
    body.summary(body.status, time.perf_counter() - start)
    say(pacer.line())
    return body.status
