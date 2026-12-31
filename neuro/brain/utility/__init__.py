"""The utility brain (PLAN-utility.md): a two-tier utility AI. This file only WIRES the parts; no rule lives here.

    ONE TICK (B1):  the tracker's state + our keys + the facts registry
        -> situation.py   the Situation: the derived facts, once a tick (every fact of ours from the registry)
        -> value.py       rho, our EXP a second: the price of a second; an option's net value; a cast's worth
        -> tiers.py       TIER 1 which goal owns the body (commitment, yield points), which background goal fires;
                          TIER 2 which of a goal's options (the choice rule); the decision log
        -> a file a goal  potion.py (background; step 1), combat.py (foreground; step 2: the shot; PLAN-movement MV-1: where
                          to go, with places.py - the grounds and places of the map -, where.py - what is known and
                          believed of them, and the choice -, mover.py - the way there: the links of nav/links.py as gestures of the Motor -
                          and model.py - our body by our own keys, beside the tracker).
                          buff.py (foreground, short; step 3a: the buffs kept up), rest.py (foreground; step 5: the rests
                          and the hunt's last one, with safe.py: where a rest is safe), feed.py (background; step 5c: the pet's food). Loot: step 4
        -> intents        what to do, by role - runtime/hunt_utility.py hands them to the Motor
    style.py              the player's numbers (styles/<name>.brain.json): none of them is in this code

`Utility.step(t, us, mobs, keys, events, ..., view)` -> (the intents, a stop reason or None). THE STOPS (B12): we died; the last HP potion
is used, or HP under the critical line in a hunt begun with none; no MP potion left and MP for fewer than `safe_casts` casts; Combat's (out of stars; a cast's
cost that is not the profile's). An HP or an MP that low must be read so for config `gone_s`: one misread look is no reason. ALL BUT OUR DEATH ARE NO STOPS where the Rest goal can take us to a safe place (PLAN-utility step 5b; config
`safe_end`): the reason begins its SAFE END (rest.py; `ending` = the reason), the brain plays on, and `planned` says when it is over. With no
Rest goal, or no picture's edges known, they stop the hunt where we stand (config `safe_end` off: only HP under the critical line, MP under one cast). The Lie Detector, the focus, the window and a lost scene camera stay outside the
brain (the hunt loop). `Utility.log` = the tick's decision log (tiers.py) with `ms`, what the Situation and both tiers
cost; `Utility.lines()` = the goals' own log lines since the last call (Combat's expectations); `Utility.events()` =
what happened, for the log and the dashboard: one line a cast with its result, a potion's step (PLAN-dashboard D1).
The Combat goal exists when the style has its `combat` part and the profile's attack skill gives a shot
(combat.shots_of); `hands` = the Motor's style library, whose gaps Combat's times are made of.
"""
import time
from collections import Counter

from . import value
from .buff import Buff
from .combat import Combat
from .feed import Feed
from .potion import Potion, Stock
from .rest import Rest
from .situation import Look
from .tiers import TakeBack, Tiers
from .where import Where

# the changes of the clearing loop (docs/plans/movement/clear-loop.md): the log's start names the ones that are on
LOOP = ("where_just_left", "foresee_end", "step_refit", "step_true", "rope_top_kept", "buff_taken", "approach_low", "climb_told", "refused_reseat", "floor_end_held", "turn_alone", "turn_unsure", "walk_on_joined", "where_forget_old")


class Utility:
    def __init__(self, cfg, registry, profile, style, hz, map_id, graph=None, likeness: float | None = None,
                 area=None, hands=None):
        """`cfg`: config.Config; `registry`: the facts (track/facts.py); `profile`: the character's; `style`: the
        player's (style.py); `graph`: the map's (rho's start with no style value; the floor under us); `area`: graph
        node ids; `hands`: the Motor's style library (motor/library.Library) or None."""
        self.cfg, self.registry, self.style, self.hz = cfg.utility, registry, style, hz
        self.loop = [n for n in LOOP if any(getattr(part, n, False) for part in (cfg.utility, cfg.body, cfg.motor))]
        self.likeness = next(v for v in (likeness, cfg.utility.likeness, style.likeness) if v is not None)
        start, self.rho_why = value.start_rate(style, profile.name, map_id, graph, registry, self.cfg.round_s)
        self.rho = value.Rho(start, self.cfg.rho_window_s)
        self.potions = {use: Potion(use, style, self.cfg, hz, self.likeness) for use in ("hp", "mp")}
        self.combat = None
        if style.combat is not None:
            c = Combat(style, cfg, hz, registry, profile, self.likeness, hands)
            self.combat = c if c.shots else None
        if self.combat is not None and style.where is not None and graph is not None and registry.get("us.throw_px"):
            self.combat.where = Where(style, cfg, hz, registry, graph, area, self.likeness)
            self.combat.where.model.set_profile(profile)
        self.look = Look(registry, profile, area, graph)
        if self.combat is not None:             # the chord's median offset at our swing's tier: the next cast's moment
            self.look.off_of = lambda f: self.combat.ahead(f) if f.swing_s else (0.0, 0.0)
            self.look.hand_of = self.combat.gaps            # the hands' medians: a moving jump-shot's own forecast
            self.look.turn_after = self.combat.turns_timed
        self.buff = None if style.buff is None else Buff(style, cfg, hz, registry, profile, hands)
        self.rest, self.rested, self.t = None, 0.0, None        # (`rested`: the seconds the Rest goal had the body, out of rho's clock)
        if style.rest is not None and self.combat is not None and self.combat.where is not None:
            self.rest = Rest(style, self.cfg, hz, registry, graph, self.combat, self.likeness, profile)
        self.feed = Feed(self.cfg, hz, profile) if profile.feeds else None         # (a pet written into the file in a hunt: from the next one on)
        goals = list(self.potions.values()) + [g for g in (self.combat, self.buff, self.rest, self.feed) if g is not None]
        self.tiers = Tiers(goals, style, hz, self.likeness)
        self.situation = None
        self.died = False                       # the stop is our death: nothing follows it, the game stays open
        self.reason = self.ending = None        # why the bot must not hunt on, once it must not; the same when a safe end runs for it
        self.fleeing = None                     # a Lie Detector is announced: the seconds there are for the way to a safe place
        self._stocks()
        self.log = {}
        self.stats = Counter()
        self.ms = []                            # every tick's cost, ms

    def _stocks(self) -> None:
        self.stock = {use: Stock(use, self.look.item_keys.get(use, ()), self.cfg.gone_s) for use in ("hp", "mp")}
        self.low_t = self.thin_t = None         # no MP potion and MP for a few casts only, since; no HP potion all hunt and HP under the critical line, since

    def set_profile(self, profile) -> None:
        """The character's file was read again (its facts are in the registry already)."""
        self.look.set_profile(profile)
        self._stocks()
        if self.combat is not None:
            self.combat.set_profile(profile)
            if self.combat.where is not None:
                self.combat.where.model.set_profile(profile)
        if self.buff is not None:
            self.buff.set_profile(profile)
        if self.rest is not None:
            self.rest.set_profile(profile)
        if self.feed is not None:
            self.feed.set_profile(profile)

    def reset(self) -> None:
        """After a pause (the focus lost, the user's keyboard, the scene camera found again, a look over a second late, the guard's loss between two looks): nothing is waited for, and no key of
        ours is down - the Motor let go of them all with no step of ours."""
        for p in self.potions.values():
            p.asked_t = p.down_t = p.again_t = None
        for g in (self.combat, self.buff, self.rest, self.feed):
            if g is not None:
                g.reset()
        if self.combat is not None and self.combat.where is not None:
            self.combat.where.model.reset()
        self.look.body.reset()
        self.t = self.low_t = self.thin_t = None

    def lines(self) -> list:
        """The goals' own log lines since the last call."""
        if self.combat is None or not self.combat.lines:
            return []
        out, self.combat.lines = self.combat.lines, []
        return out

    def events(self) -> list:
        """What happened since the last call, a line each: the casts judged, the potions' steps, the buffs."""
        out = []
        for g in self.tiers.goals:
            if getattr(g, "events", None):
                out += g.events
                g.events = []
        return out

    def finish(self, why: str) -> list:
        """The hunt ended: the events still owed (a cast whose star was in the air)."""
        if self.combat is not None:
            self.combat.finish(why)
        return self.events()

    @property
    def planned(self) -> str | None:
        """Why the hunt is over by its own plan (the last rest is made: the game is to be exited); None: it is not."""
        return None if self.rest is None else self.rest.planned

    @property
    def mode(self) -> str:
        """The tick in one word, for the ticks log."""
        if self.log.get("stop"):
            return "STOP"
        fg = self.log.get("fg")
        return fg.upper() if fg else ("POTION" if self.log.get("fired") else "IDLE")

    def describe(self) -> str:
        s = self.style
        return (f"utility brain: style {s.name!r}, likeness {self.likeness:g}; goals " +
                ", ".join(g.name for g in self.tiers.goals) + f"; rho starts at {self.rho.start:.2f} EXP a second "
                f"({self.rho_why}); the critical HP line {self.cfg.hp_critical:g}"
                + ("" if self.combat is None else "; shots: " + ", ".join(x.name for x in self.combat.shots)
                   + f"; the walk through the last kill: {'on' if self.cfg.walk_on else 'OFF'}"
                   + f"; a mob behind us: {'shot at as often as the player does' if self.combat.st.get('behind') and self.likeness else 'always shot at'}"
                   + f"; the marks empty: {'the idle moves' if self.combat.idle.on else 'we stand'}"
                   + ("" if self.cfg.body_acts else "; THE BODY MODEL ONLY LOGS"))
                + ("" if self.buff is None or not self.buff.kept else "; buffs kept up: " + ", ".join(
                    f"{b.name} ({b.secs:g} s, key {b.key})" for b in self.buff.kept))
                + ("" if self.rest is None else "; rests: " + ("OFF" if self.rest.bank.L <= 0 else "ON" + (" (--rest-test)" if self.cfg.rest_test else ""))
                   + f", {sum(p.kind == 'safe' for p in self.rest.places)} safe places and {sum(p.kind == 'hop' for p in self.rest.places)} that hops reach"
                   + ("" if self.rest.hide is None else f"; {self.rest.hide[0]} where there is none"))
                + ("" if self.feed is None else f"; the pet {self.feed.pet}: {self.cfg.pet_foods} foods when it looks sad")
                + f"; the clearing loop's switches on: {', '.join(self.loop) or 'none'}")

    def _stop(self, s, slots) -> str | None:
        if s.hp is not None and s.hp <= 0:
            self.died = True
            return "we died"
        if self.reason is not None or self.fleeing is not None:         # (the first one stands)
            return None
        c, share, cast = self.cfg, s.hp_share, s.f.cast_mp
        if not c.safe_end:
            hp, mp = self.potions["hp"], self.potions["mp"]
            if share is not None and share < c.hp_critical and hp.gone(s):
                return f"HP {share:.0%} is under the critical line and no HP potion is left"
            if s.mp is not None and cast and s.mp < cast and mp.gone(s):
                return f"MP {s.mp} is under one cast ({cast}) and no MP potion is left"
            return None if self.combat is None else self.combat.stop_reason
        none = self.stock["hp"].none(s, slots)
        if none and self.stock["hp"].had:
            return "the last HP potion is used: no HP potion is left"
        if none and share is not None and share < c.hp_critical:
            self.thin_t = s.t if self.thin_t is None else self.thin_t
            if s.t - self.thin_t >= c.gone_s:
                return f"HP {share:.0%} is under the critical line and no HP potion is left"
        else:
            self.thin_t = None
        if self.stock["mp"].none(s, slots) and s.mp is not None and cast and s.mp < c.safe_casts * cast:
            self.low_t = s.t if self.low_t is None else self.low_t
            if s.t - self.low_t >= c.gone_s:
                return f"MP {s.mp} is left for {s.mp // cast} casts and no MP potion is left"
        else:
            self.low_t = None
        return None if self.combat is None else self.combat.stop_reason

    def _safe_end(self, s, reason: str) -> bool:
        """The reason to stop begins a safe end (the module's text) -> False: there is nobody to take us to a safe place, the hunt stops here."""
        if self.died or self.rest is None or s.view is None or not self.cfg.safe_end:
            return False
        self.reason = reason
        self.ending = reason if self.rest.begin(s, reason) else None
        return True

    @property
    def still(self) -> bool:
        """We hang or stand still in a safe place, whatever for."""
        return self.rest is not None and self.rest.state == "still"

    def flee(self, secs: float) -> bool:
        """A LIE DETECTOR is announced (rest.py `flee`): from the next step on we go to the nearest safe place, `secs` for it, no shot on purpose -> False:
        there is no place to go to, or we are in one."""
        if self.rest is None or not self.rest.places or self.still:
            return False
        self.fleeing = secs
        return True

    @property
    def leaving(self) -> bool:
        """An end of the hunt has begun: a safe end, the limit (its last rest begins in this very look), the way to a safe place at a Lie Detector. The pet is not fed any more (feed.py)."""
        r = self.rest
        return self.reason is not None or self.fleeing is not None or r is not None and (r.last or r.limit_t is not None and self.situation.now >= r.limit_t)

    @property
    def spot(self) -> bool:
        """`planned`, and no safe place was reached: the hunt ends where we stand."""
        return self.rest.spot

    @property
    def hanging(self) -> float | None:
        """How long a safe end's wait has lasted, s: we hang still and no key goes down; None: it does not run."""
        return self.situation.t - self.rest.still_t if self.ending is not None and self.rest.hanging else None

    def step(self, t: float, us: dict, mobs, keys, events, buffs_until: dict | None = None, expect=None,
             view: tuple | None = None) -> tuple:
        t0 = time.perf_counter()
        if self.rest is not None:
            dt = 0.0 if self.t is None else t - self.t
            resting = self.tiers.active == self.rest.name
            self.rested, self.t = self.rested + (dt if resting else 0.0), t
            self.combat.hold(dt if resting else None)
        rho = self.rho.update(t - self.rested, us.get("exp"))
        s = self.situation = self.look.of(t, us, mobs, keys, events, rho, self.rho.price(), buffs_until, expect, view)
        if self.combat is not None and self.combat.where is not None:
            self.combat.where.model.look(s, keys)
        stop = self._stop(s, us.get("slots") or {})
        if stop is not None and not self._safe_end(s, stop):
            self.log = {"t": round(t, 4), "fg": None, "rho": round(rho, 4), "goals": {}, "choices": [], "fired": [],
                        "options": [], "acts": [], "ms": None, "stop": stop}
            return [], stop
        if self.fleeing is not None and self.rest.flee_s is None:
            self.rest.flee(s, self.fleeing)
        if self.ending is not None:
            self.potions["hp"].hushed = self.potions["mp"].hushed = self.hanging is not None
        food = self.feed.end() if self.feed is not None and not self.feed.ended and self.leaving else None
        acts = self.tiers.step(s)
        self.log = self.tiers.log
        if food is not None:
            acts.insert(0, TakeBack(food, "the hunt is ending", self.feed.name))
            self.log["acts"].insert(0, acts[0].as_dict())
        for a in acts:
            self.stats[f"{a.goal} {type(a).__name__.lower()}s"] += 1
        ms = 1000 * (time.perf_counter() - t0)
        self.log["ms"] = round(ms, 4)
        self.ms.append(ms)
        return acts, None
