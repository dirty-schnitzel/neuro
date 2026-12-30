"""The Feed goal (PLAN-utility.md step 5c): a BACKGROUND goal like the Potion's - it never takes the body, its taps are played beside whatever the
foreground goal does. THE PET IS FED WHEN IT LOOKS SAD (the user, 2026-12-29): a hunt starts at an unknown fullness, so no clock knows it.

SAD SEEN (`saw`, from the hunt's body: perception/pet.py): one sighting is enough. After a drawn delay (config `pet_delay_s`), in a lull (buff.py `lull`: no mob
in the box, none of our floor beside us) and with our tag read, `pet_foods` foods (3, always: "they are cheap so waste is not important"), one after the other.
THE WAIT FOR A LULL HAS AN END, drawn once a feeding (config `pet_wait_s`, about 3 minutes after the sighting): from then on the foods still owed are given whoever
stands there, their gaps as they are - on a crowded map the lull may never come. With our tag not read nothing is pressed then either.
THE PROOF is the count on the hotkey bar: every fall of it since the sighting is a food eaten, whoever pressed - a fall later than we waited for counts too. The
next food's key goes down a drawn gap (`pet_gap_s`) after the last one's fall: the game takes no second one sooner (the user's own feedings: 10 presses in 1.9 s
gave 3 foods, a count falls 0.42-0.83 s after its key).
NO FALL within `pet_step_s` of the key, or no key-down at all: tried again, `pet_tries` times running in all; then one line in the log, and the pet is looked at
again `pet_again_s` later. NO FOOD LEFT: one line, no look and no press until the bar shows some again; the hunt goes on. A bar not read yet proves nothing: no press.
THE SLEEP: after a feeding no look for `pet_sleep_s`: three foods take it from under 30 to 90 at least, and from there to 30 it is 37 minutes of play at the
fastest. It is not kept: a new hunt just looks.
AN END OF THE HUNT HAS BEGUN (`end`; the brain's `leaving`: a safe end, the limit's last rest, a Lie Detector): from that look on, to the hunt's end, no food and no look for the
pet, whatever is still owed. A food handed to the Motor whose key is not down yet is taken back; one that is down comes up by itself.

`look_from`: from when on the pet is to be looked for, on the Situation's clock (None: not at all) - the hunt's body hands it to the Perceiver."""
import math

from .buff import lull
from .tiers import Goal, Option, Tap


class Feed(Goal):
    name = "feed"
    background = True

    def __init__(self, cfg, hz, profile):
        """`cfg`: config.Utility."""
        self.cfg, self.hz = cfg, hz
        self.events: list = []          # what happened, for the hunt's log (drained by it: Utility.events)
        self.was = None                 # the foods left on the tick before (None: not read yet)
        self.told_out = False           # "no food left" is said
        self.look_from = -math.inf
        self.ended = False              # the hunt is ending
        self._end()
        self.set_profile(profile)

    def _end(self) -> None:
        """No feeding under way."""
        self.sad = False
        self.eaten = self.tries = 0
        self.at = -math.inf             # no press before this
        self.by = math.inf              # from here on without a lull ...
        self.told_by = False            # ... and that is said
        self.key = self.asked_t = self.down_t = self.tap = None         # the press whose fall is waited for

    def set_profile(self, profile) -> None:
        on = profile.feeds
        self.pet = profile.pet.name if on else None
        if self.ended:
            return
        if not on:
            self._end()
            self.look_from = self.was = None
        elif self.look_from is None and not self.told_out:
            self.look_from = -math.inf

    def reset(self) -> None:
        """The brain starts afresh (a pause, the Motor let go of every key): a press on its way may have reached the game or not - its fall has its full time
        before the next press; what is eaten stays eaten."""
        if self.asked_t is not None:
            self.at = max(self.at, (self.asked_t if self.down_t is None else self.down_t) + self.cfg.pet_step_s)
        self._no_press()

    def end(self) -> Tap | None:
        """The hunt is ending (the module's text) -> the food on its way, for the Motor to take back."""
        tap = self.tap if self.asked_t is not None and self.down_t is None else None
        if self.sad:
            self.events.append(f"{self.pet} is not fed any more: the hunt is ending ({self.eaten} eaten)")
        self._end()
        self.ended, self.look_from = True, None
        return tap

    def _no_press(self) -> None:
        self.key = self.asked_t = self.down_t = self.tap = None

    def saw(self, t: float) -> None:
        """The pet was seen sad."""
        if self.sad or self.look_from is None or t < self.look_from:
            return
        self._end()
        self.sad, self.at = True, t + self.hz.between(*self.cfg.pet_delay_s)
        self.by = t + self.hz.between(*self.cfg.pet_wait_s)
        self.events.append(f"{self.pet} looks sad: {self.cfg.pet_foods} foods in the next lull")

    # ---- the count ------------------------------------------------------------------------------------------------
    def _count(self, s, left: int) -> None:
        """The foods left on the bar: a fall is a food eaten; none left, or some again."""
        fell, self.was = 0 if self.was is None else max(0, self.was - left), left
        if fell and self.sad:
            self.eaten += fell
            self.tries = 0
            self._no_press()
            self.at = s.t + self.hz.between(*self.cfg.pet_gap_s)
        if self.sad and (self.eaten >= self.cfg.pet_foods or self.eaten and not left):
            self.events.append(f"{self.pet} is fed {self.eaten} foods, {left} left; looked at again in {self.cfg.pet_sleep_s / 60:.0f} min")
            self._end()
            self.look_from = s.t + self.cfg.pet_sleep_s
        if not left and not self.told_out:
            self.events.append(f"NO PET FOOD LEFT on {' / '.join(k for k, _ in s.items['pet'])}: {self.pet} is not fed, the hunt goes on")
            self._end()
            self.told_out, self.look_from = True, None
        elif left and self.told_out:
            self.told_out, self.look_from = False, s.t

    def _wait(self, s) -> None:
        """The press on its way: its key-down, then its fall; neither in time: one try is over."""
        if self.down_t is None:
            d = s.downs.get(self.key)
            if d is not None and d >= self.asked_t:
                self.down_t = d
                return
            h = getattr(self.tap, "handle", None)
            if s.t - self.asked_t <= self.cfg.potion_down_s or h is not None and not (h.refused or h.cancelled or h.done):
                return
        elif s.t <= self.down_t + self.cfg.pet_step_s + s.period:
            return
        self.tries += 1
        why = "its key never went down" if self.down_t is None else "the count does not fall"
        self._no_press()
        self.at = s.t + self.hz.between(*self.cfg.pet_gap_s)
        if self.tries >= self.cfg.pet_tries:
            self.events.append(f"PET FOOD: after {self.tries} presses the count does not fall (the last: {why}): given up, {self.eaten} eaten; {self.pet} is looked at again in "
                               f"{self.cfg.pet_again_s / 60:.0f} min")
            self._end()
            self.look_from = s.t + self.cfg.pet_again_s

    # ---- the goal ---------------------------------------------------------------------------------------------------
    def options(self, s) -> list:
        row = s.items.get("pet", ())
        if self.ended or self.pet is None or not row or any(left is None for _, left in row):
            return []
        self._count(s, sum(left for _, left in row))
        if not self.sad:
            return []
        if self.asked_t is not None:
            self._wait(s)
        if not self.sad or self.asked_t is not None or s.t < self.at or not s.seen or s.x is None:
            return []
        if not lull(s, self.cfg):
            if s.t < self.by:
                return []
            if not self.told_by:
                self.told_by = True
                self.events.append(f"{self.pet}: no lull came: fed without one")
        n = next(n for n, (_, left) in enumerate(row) if left)
        return [Option("food", data=n)]

    def urge(self, s) -> tuple:
        return s.price, False                   # (it has an option only when it is to press: any urge over 0 fires it)

    def take(self, s, option: Option, acts: list) -> None:
        self.key, self.asked_t, self.down_t = s.items["pet"][option.data][0], s.t, None
        self.tap = Tap("pet", option.data, False, self.name)
        acts.append(self.tap)

    def terms(self, s) -> dict:
        return {"sad": self.sad, "eaten": self.eaten, "tries": self.tries, "left": self.was,
                "look_in": None if self.look_from is None else round(max(0.0, self.look_from - s.t))}
