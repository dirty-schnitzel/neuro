"""The Buff goal (PLAN-utility.md B9, step 3a): a short FOREGROUND goal - it takes the body, casts, and gives it back.

WHICH BUFFS ARE KEPT UP (`kept_up`): the profile's `buff` skills on a key whose level is known, that have a length and
NO COOLDOWN. A buff's length, its MP and HP cost, its cooldown and its cast's own action (at the weapon's own attack
speed) are the registry's (`skill.<name>.time_s / .mp / .hp / .cooldown_s / .action_s`), never a number here.

THE MOMENT. A buff's end is the tracker's (track/facts.Buffs through the Situation: its cast's key-down + its length);
the last end seen stays known after the buff ran out. Its recast is due a LEAD before that end - drawn from the style's
spread `lead_s`, one lead an episode - on or before the end (the user, 2026-11-29, question 5). Once due it stays due
until its cast is seen.
  THE PAIR: a buff that ends within that spread's length of the one that is due is due with it, whatever its own lead
  would be: the two are cast together, in the profile's order as often as the user's own pairs were (`first`).
  THE HUNT'S START: a buff no cast of which was seen in this run is due at once (the user, 2026-12-22: "cast both"). It
  waits for its lull however long that takes: it has no end to be late at.
Not under the likeness dial.

THE LULL (`lull`). Due, it is offered only while no mob stands in the box - the star's band on either side, from our feet
now, from where the next cast finds us, and from the height a jump-shot's key finds us at (its median) - and no seen
live mob of our own floor has its body within config `step_near_px` of us (one too close is under the band).
THE END (`late`): when a due buff's end has come the goal is URGENT: every due buff is offered whoever stands there, until
they are cast. The tiers give an urgent goal the body at the active goal's next yield point, so a recast is never
late by more than the cast in hand.
BESIDE A MOB (PLAN-movement MV-4d; `beside`; config `buff_clear`): no buff is begun, late or not, while a live mob of our height can touch us before
the casts are over: its body within config `touch_land_px` of us, or there by then as it walks now. A late one waits so for the style's longest
lead at most, from the end of the first that ran out on (10 s: as long after the end as the user's earliest recast is before it); then it is
urgent, whoever stands there. While it waits the shots go on, at the pace without it.
THE URGE. The cast's time (its action + the hand's reaction) is owed whenever it is made, so the urge gives it back;
on top comes the most a cast could earn on any mob we know (the largest EXP) and the largest margin of tier 1: inside
its lull the buff goes before a walk to the next mob, at its end before any shot.
In the air a LATE buff is offered and not cast (`decision_due`: standing only): a run of jump-shots hands each next
shot over in the air, and what is not offered there cannot hold it back.
Not offered: in the air before its end, on a rope, unseen; with less MP than its cost; a buff that costs HP, while the HP is under
the critical line (the Potion goal is urgent there and goes first) or no more than its cost. A cost that takes us under that
line is the potion's to mend, after it: refused for it, the buff and the potion would wait for each other.

THE CAST (tiers.Cast -> the Motor's BuffCast): the buff's own key, tapped as one of the user's own casts of it was,
until its HUD step: the step is the tracker's `cast`, seen as an end that moved (`over`: the Door drops the taps still
to come). The body free: after a reaction; the pair's second follows the moment the body is free again (the first
one's own action over) by one of the user's own gaps (`gap_s`). The goal yields at the step - the action still runs, and
the Motor's free moment holds it.
THE TAP THE GAME TOOK (config `buff_taken`, off; `_taken`): the Motor has the body busy for the action from the FIRST tap on. In the air the game takes no buff's key: thrown off
our feet at the first tap it takes a later one, and its action ends that much later than believed - a jump key inside it does nothing. So with the step the cast hands on which
tap it was: the first one made standing - the picture before it and the one after it show us standing -, or the one the tracker names when that is later (it names the first tap that
fits the MP step, one made in the air too); with none sure, the last one made. The Door moves the Motor's end of the action there, never to an earlier moment.
NO STEP `potion_step_s` + a frame period after the last tap (or the key never went down): the cast is asked again after
the style's gap for a press with no step (`potion.again_s`); `buff_tries` running: put off by the longest lead each time,
so that a buff the game refuses does not eat the hunt.
A cast of the user's own hand moves the end like ours.
THROUGH THE CAPTURE CARD the state is L old when we decide (Situation.now): the moment, the end, the body's free moment and
the wait for our key are counted from `now`; what is seen (the key-downs, the HUD step) stays on the state's own clock.
"""
import math
from dataclasses import dataclass

import numpy as np

from .tiers import Cast, Goal, Option

INF = math.inf
STEP_S = 0.02                   # s: no cast's MP step comes sooner after its key (382 live casts: 0.02-0.64)


@dataclass(frozen=True)
class Kept:
    """A buff that is kept up, as the registry gives it."""
    name: str
    key: str
    secs: float
    mp: int
    hp: int
    action_s: float

    @property
    def role(self) -> str:
        return f"buff:{self.name}"


def kept_up(profile, registry) -> tuple:
    """The profile's buffs that are kept up (the module's text), in its order."""
    out = []
    for s in profile.skills:
        if s.use != "buff" or not s.key or s.level is None:
            continue
        get = lambda what: registry.get(f"skill.{s.name}.{what}")           # noqa: B023, E731
        if not get("time_s") or get("cooldown_s"):
            continue
        out.append(Kept(s.name, s.key, float(get("time_s")), int(get("mp") or 0), int(get("hp") or 0),
                        float(get("action_s") or registry.get("us.swing_s") or 0.0)))
    return tuple(out)


def near_box(s) -> bool:
    """A mob stands in the box - the star's band on either side, from our feet now, from where the next cast finds us, and from the
    height a jump-shot's key finds us at."""
    return any(len(s.box[side]) or len(s.box_floor[side]) or len(s.in_band(s.x_cast, s.floor_y - s.rise, side)) for side in (-1, 1))


def lull(s, cfg) -> bool:
    """No mob in the box, none of our floor too close (the module's text). `cfg`: config.Utility."""
    if s.x_cast is None or s.f.band is None:
        return True
    if near_box(s):
        return False
    if not len(s.mob_ok):
        return True
    near = np.abs(s.mob_x - s.x) - s.mob_half <= cfg.step_near_px
    return not bool((s.mob_ok & near & (s.mob_node == int(s.floor))).any())


def beside(s, secs: float, near_px: float) -> bool:
    """Can a live mob of our height touch us within `secs` s (the module's text)?"""
    x = s.x if s.x_cast is None else s.x_cast
    for j in s.level.tolist():
        d = float(s.mob_x[j]) - x
        if abs(d) - float(s.mob_half[j]) - max(0.0, -s.speed(j) if d > 0 else s.speed(j)) * secs <= near_px:
            return True
    return False


class Buff(Goal):
    name = "buff"

    def __init__(self, style, cfg, hz, registry, profile, hands=None):
        """`style`: the brain's (style.py, its `buff` part); `cfg`: config.Config; `hands`: the Motor's style library
        (the hand's reaction), or None."""
        self.style, self.st, self.cfg, self.hz, self.registry = style, style.buff, cfg.utility, hz, registry
        self.react = 0.0 if hands is None else hands.reaction_median()
        self.until: dict = {}           # buff -> its last end seen (it stays after the buff ran out)
        self.due: set = set()           # the buffs whose moment has come and whose cast is not seen yet
        self.lead = None                # the lead drawn for this episode, s
        self.late = False               # a due buff's end has come: urgent until every due one is cast
        self.on = None                  # the cast under way: {buff, asked, down, last, taps, play, made}
        self.stands = False             # the look before showed us standing
        self.tries: dict = {}           # buff -> its casts running with no step
        self.wait: dict = {}            # buff -> not asked again before this
        self.quiet = False              # this tick is a lull
        self.held = False               # ... due, but a mob is beside us: it waits
        self.events: list = []          # what happened, for the hunt's log (drained by it: Utility.events)
        self.set_profile(profile)

    def set_profile(self, profile) -> None:
        self.profile, self.kept = profile, kept_up(profile, self.registry)
        names = {b.name for b in self.kept}
        self.due &= names
        if self.on is not None and self.on["buff"].name not in names:
            self.on = None

    def reset(self) -> None:
        """After a pause: no cast is waited for (what is due stays due)."""
        self.on = None

    # ---- what the tracker saw ------------------------------------------------------------------------------------
    def _follow(self, s) -> None:
        """The ends the tracker knows, the cast under way, what is due (the module's text)."""
        if self.on is not None:
            self._tapped(s)
        for b in self.kept:
            left = s.buffs.get(b.name)
            if left is None:
                continue
            end, was = s.t + left, self.until.get(b.name)
            self.until[b.name] = end
            if was is None or end > was + 0.05:
                self._cast_seen(s, b, end, was)
        if self.on is not None:
            self._awaiting(s)
        lo, hi = self.st["lead_s"]
        now = s.now                             # (through the card the keys go L after the state: Situation.now)
        ends = [(b.name, self.until.get(b.name)) for b in self.kept]
        for name, end in ends:
            if name in self.due:
                continue
            if end is None:
                self.due.add(name)
            elif end - now <= hi:
                if self.lead is None:
                    self.lead = lo + (self.hz.rng.random() if self.hz.jitter > 0 else 0.5) * (hi - lo)
                if end - now <= self.lead:
                    self.due.add(name)
        if self.due:                            # the pair: one that ends within the spread is cast with it
            self.due |= {name for name, end in ends if end is not None and end - now <= hi}
            self.late = self.late or any(self.until.get(name, INF) <= now for name in self.due)
        else:
            self.late = False

    def _cast_seen(self, s, b: Kept, end: float, was) -> None:
        self.due.discard(b.name)
        self.tries.pop(b.name, None)
        self.wait.pop(b.name, None)
        if not self.due:
            self.lead = None
        t = end - b.secs                        # its key-down, as the tracker has it
        on = self.on if self.on is not None and self.on["buff"].name == b.name else None
        if on is not None:
            on["play"].over = True
            if self.cfg.buff_taken:
                on["play"].taken = self._taken(s, on, t)
            self.on = None
            if s.downs.get(b.key, -INF) > (on["last"] or -INF):
                on["taps"] += 1
        if was is None and on is None and s.t - t > self.cfg.potion_step_s:
            return                              # it ran before we looked: no cast of now
        how = "a cast nobody asked for" if on is None else f"{on['taps']} tap{'s' if on['taps'] != 1 else ''}"
        if on is not None and on["play"].taken is not None and on["made"] and on["play"].taken > on["made"][0][0] + 0.001:
            how += f", the one the game took {on['play'].taken - on['made'][0][0]:.2f} s after the first"
        self.events.append(f"{b.name} cast: its step {s.t - t:.2f} s after the key, {how}, " + (
            "the first of this run" if was is None else
            f"{was - t:.1f} s before its end" if t <= was else f"{t - was:.1f} s after its end"))

    def _tapped(self, s) -> None:
        """A tap of the cast under way seen in our keys: when, and did we stand (THE TAP THE GAME TOOK)?"""
        d, stands = s.downs.get(self.on["buff"].key), bool(s.seen) and s.place == "stand"
        if d is not None and d >= self.on["asked"] and d not in [t for t, _ in self.on["made"]]:
            self.on["made"].append((d, stands and self.stands))
        self.stands = stands

    def _taken(self, s, on, named: float) -> float:
        """The key-down of the tap the game took; `named`: the tracker's."""
        made = [x for x in on["made"] if x[0] <= s.t - STEP_S]
        sure = next((t for t, stood in made if stood), made[-1][0] if made else named)
        return max(sure, named)

    def _awaiting(self, s) -> None:
        on, c = self.on, self.cfg
        d = s.downs.get(on["buff"].key)
        if d is not None and d >= on["asked"]:
            on["down"], on["last"] = on["down"] or d, d
            on["taps"] += 1
        h = on["play"].handle
        if h is not None and not (h.refused or h.cancelled or h.done):
            return                              # its taps are still being made
        by = on["asked"] + c.potion_down_s if on["down"] is None else on["last"] + c.potion_step_s + s.period
        if s.t <= by:
            return
        name = on["buff"].name
        n = self.tries[name] = self.tries.get(name, 0) + 1
        self.wait[name] = s.t + self.hz.between(*self.style.potion["again_s"]) + (
            self.st["lead_s"][1] if n >= c.buff_tries else 0.0)
        self.events.append(f"{name}: " + ("its key never went down" if on["down"] is None else
                                          f"no HUD step after {on['taps']} taps") + f" ({n} running)")
        self.on = None

    def _affords(self, s, b: Kept) -> bool:
        if s.mp is not None and s.mp < b.mp:
            return False
        return not b.hp or s.hp is None or not s.hp_max or (s.hp > b.hp and s.hp / s.hp_max >= self.cfg.hp_critical)

    # ---- the goal ------------------------------------------------------------------------------------------------
    def _waits(self, s, due: list) -> bool:
        """A mob is beside us, and we may still wait for it (the module's text, BESIDE A MOB)."""
        ends = [self.until[b.name] for b in due if b.name in self.until]
        if not self.cfg.buff_clear or self.late and s.now > min(ends, default=INF) + self.st["lead_s"][1]:
            return False
        return beside(s, s.late + self.react + sum(b.action_s for b in due), self.cfg.touch_land_px)

    def options(self, s) -> list:
        self.quiet = self.held = False
        if not self.kept or s.buffs is None:    # (None: nobody tells us which buffs run)
            return []
        self._follow(s)
        if self.on is not None or not self.due or not s.seen or s.x is None or s.floor_y is None:
            return []
        if s.place != "stand" and not (s.place == "air" and self.late):
            return []
        self.quiet = lull(s, self.cfg)
        if not (self.quiet or self.late):
            return []
        self.held = self._waits(s, [b for b in self.kept if b.name in self.due])
        if self.held:
            return []
        out = [b for b in self.kept if b.name in self.due and s.t >= self.wait.get(b.name, -INF) and self._affords(s, b)]
        rest = max(1.0 - self.st["first"], 1e-9)
        return [Option(b.name, 0.0, b.action_s + self.react, habit=rest if k else 1.0, data={"buff": b})
                for k, b in enumerate(out)]

    def urge(self, s) -> tuple:
        if self.on is not None or not self.due or self.held or not (self.quiet or self.late):
            return 0.0, False
        secs = max(b.action_s for b in self.kept) + self.react
        most = max((float(self.registry.get(f"mob.{int(k)}.exp") or 0.0) for k in set(s.mob_kind.tolist())), default=0.0)
        return s.price * (secs + self.style.margin_s[1] + 1e-3) + most, self.late

    def decision_due(self, s) -> bool:
        return self.on is None and s.place == "stand"

    def at_yield(self, s) -> bool:
        return self.on is None                  # after its HUD step (B4), or when it is given up

    def take(self, s, option: Option, acts: list) -> None:
        b, gap = option.data["buff"], None
        if s.free_at is not None and s.now < s.free_at:       # the body is busy (the pair's first): the user's own gap after
            v = self.st["gap_s"]
            gap = v[self.hz.rng.randrange(len(v))] if self.hz.jitter > 0 else v[len(v) // 2]
        play = Cast(b.role, gap, self.name)
        self.on = {"buff": b, "asked": s.now, "down": None, "last": None, "taps": 0, "play": play, "made": []}
        self.stands = bool(s.seen) and s.place == "stand"
        acts.append(play)

    def context(self, s) -> str:
        return "late" if self.late else "lull"

    def terms(self, s) -> dict:
        r = lambda v: None if v is None else round(v, 2)            # noqa: E731
        left = {b.name: r(self.until[b.name] - s.t) if b.name in self.until else None for b in self.kept}
        return {"left": left, "due": sorted(self.due), "lead": r(self.lead), "lull": self.quiet,
                "state": "cast" if self.on is not None else "beside a mob" if self.held else "late" if self.late else "due" if self.due else "ok"}
