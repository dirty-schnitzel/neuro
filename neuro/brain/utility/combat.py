"""The Combat goal (PLAN-utility.md B5, B6, B12): THE SHOT ON ONE PLATFORM (step 2) - a FOREGROUND goal, it owns the
body. Where to go next (the hop, the area, the leash) is step 3's; here: which shot, to which side, when, the walk up
to a mob on our own floor, and what a shot must be followed by.

THE SHOTS ARE GENERATED, NOT WRITTEN OUT (B16; `shots_of`). The profile's skill on the attack role, by its `use` and
by what the facts say it allows: a `single` skill whose reach is a THROW (the registry's `us.throw_px` and
`us.throw_band`) can be cast standing or in a jump, and - the profile's `hold` - its held key casts again. That gives
five kinds of shot (for Lucky Seven: the ones of B6 and step 2a's; a skill the profile lacks, or one with no rule for
its reach - a melee swing, an `area` or a `mobility` skill: B16, not built - gives none):
    moving jump-shot     the chord with the side's walk key down: we land one hop on (`us.hop_px`)
    jump-shot in place   the chord, straight up
    backward jump-shot   the chord with the walk key AWAY from the side down at the jump key and the side's own
                         pressed in the air (PLAN-utility step 2a; the Motor's BackShot): the hop goes away, the star
                         to the side - we land one hop BEHIND. Not offered when the hands' style holds none
    ground shot          the attack key alone
    hold                 the ground shot's key kept down: the game casts again at the swing's end with no new press

THE OPTIONS, on every tick (tier 1 scores the goal by its best one), each with a gain in EXP and a time (B3, B6):
  a shot of kind k to side s  offered when a seen live mob is in the box that shot will have on s: its body box
      overlaps THE STAR'S BAND (the registry's `us.throw_band`, the Situation's text; PLAN-utility 2b-0) taken from
      our x and our feet where the game takes that shot's attack key - the Situation's `box_jump` for a jump-shot
      (our feet up by the jump's rise at the chord's offset: a mob on a platform above, far out, can be its target
      by the band's widening; a low mob close by is UNDER the band and no target of a jump-shot), `box_back` for a
      backward one (where its hop has carried us by its attack key, its target in front of our feet now too),
      `box_floor` for a ground shot; in each a mob whose CENTRE is behind us there is no target of that side - it
      is the other side's, a turn: PLAN-utility 2b-1 -, and:
        ground shot   no mob in THE PUNCH ZONE of s (`_punches`): a seen live mob at the floor's height whose centre
                      is from `game.punch_back_px` behind our x to `game.punch_px` in front of it on s - the style's
                      margin added at both ends -, from where the cast will find us. There a claw cast from the
                      ground punches: no star, no MP (never offered: B5; measured, PLAN-utility 2b-1)
        moving jump   its box is its own: the band from where the game will take ITS attack key (the Situation's
                      `box_move` from `x_move`: the gesture's own walk and the hop's progress by then - a mob we will
                      have passed is no target), and the floor goes on one hop + the margin on s FROM WHERE THE HOP
                      WILL TAKE OFF (`_room` from the Situation's `x_off`: our x + what a walk key that is down
                      carries us on after a swing + what the gesture itself walks before its take-off - the walk
                      key's lead before the jump key and the take-off lag; no moving jump off the floor's end)
        a jump with a walk key about   a jump-shot that must TURN first needs a hop's room on s too: its own turn
                      tap can still be down at the jump key, and then it travels a hop (PLAN-motor M3's finding).
                      So does a jump-shot in place made while a walk key is down or planned and not yet let go (the
                      Situation's `drift`: the doubt turn tap, a walk we are about to stop) - room to THAT key's
                      side, as a turning one's; the jump is not held back for the key (PLAN-utility 2b-1b)
        backward      the floor goes on one hop + the margin BEHIND us, on -s (no backward hop off the floor's end);
                      made facing -s it is the target's one turn (the turn's time is added); no approach saving
        hold          only to the side of the ground shot whose key is down, at a decision made while that swing
                      runs, and - a cast from the ground - with no mob in the punch zone of s. It is no option at
                      the start (B6): a hold begins as a ground shot (below, THE HOLD)
        a turning shot   a jump-shot in place or a ground shot to the side we do not face is judged from where the
                      game takes ITS attack key: its own turn tap is a walk key and walks us toward that side first
                      (the Situation's `x_turn`, `box_turn`: the hands' own turning instances, the registry's lag
                      and speed) - its band, its near end, the target's distance and - a ground shot - the punch
                      zone are read from there (PLAN-utility 2b-1b, the sixth change: a mob 65-90 px in front at
                      the choice is nearer than the band's start where the key is taken)
        a turn        a shot that must turn is not offered at a target we already turned for while no cast has
                      begun since that turn: ONE TURN, THEN A CAST, before another turn at the same mob - no
                      left-right-left (rules/brain.md). THE TURN MARK (`turned`) is set when a turning shot is
                      handed over and clears at the first cast after it, hit or miss, whatever that cast reached
                      (the user's rule, 2026-12-13; "just turn again with no cast" is not built). A turn with no
                      shot (the doubt tap) sets none; a turning shot the Motor refused or the Door took back before
                      any of its keys went out never turned us - its mark goes with it. A turn costs its time and
                      the habit is against it
      target  = the nearest seen live mob of that box
      gain    = the chance it lands (value.chance: the style's margins at the band's far end and at its upper and
                lower edges - how deep the target's body is inside it) x the cast's worth - the
                mob kind's EXP / the casts it still needs (value.casts_left: the run's `hits.<kind>.<skill>` fact,
                else the style's value for that recorded character and kind, else 2, x its HP meter's share)
                A CAST IN FLIGHT COUNTS (`flights`: each cast's star until the flight line's moment): its mob
                needs one cast less, and a mob our stars in flight will kill is no target - the next one in the
                box is (none: no shot to that side). `trust` False (a comparison in open loop) counts none.
                + (a moving jump) rho x the walk seconds the hop saves toward the next mob beyond the reach on s
                - rho x the style's `touch_s` x THE TOUCHES (PLAN-damage D2, `_touching`): one for every seen live
                  mob at the floor's height that will SURVIVE - it still needs a cast after the ones in flight and
                  this one - and whose body is within `touch_px` of where THE SHOT'S OWN MOVEMENT ENDS: a moving
                  jump one hop on from its take-off; a backward one one hop behind; a turning ground shot where its
                  turn tap has walked us; a turning jump-shot "in place" there too, or a hop further on for the
                  share of the hands' turn taps that are still down at the take-off (its touches are the mean of
                  the two ends); any other where the cast finds us
      time    = a jump-shot: the cycle - the body's free moment (the later of the swing's end and the landing) +
                the player's gap (a backward one: its own offset and gap, the hands' `back_shot`); a ground shot:
                the swing + their gap; the hold: the swing; + a turn's time
      habit   = the user's share of that kind in the situation (style.habit: the cast before a ground shot whose
                swing runs | moving in the second before | the first cast at this target or a later one | the
                target's distance in fifths of the reach) x the side's (`keep` for the side faced, 1 - keep for a
                turn), divided by the largest of the offered shots' - so the most usual shot competes with the
                approach and the wait on its value alone
  approach m on side s   m = the nearest seen live mob on OUR floor beyond the reach on s: the walk key held until
      its distance is the one DRAWN for this approach - from the user's first casts after an approach, in units of
      the reach, narrowed toward the box's far end by the likeness dial (B11) - then the shots take over (until
      then a shot at m is held back: the drawn distance and "shoot once it is inside" are one habit).
      gain = the cast's worth on m - rho x `touch_s` for every other mob on our floor that will survive and whose
      body (+ `touch_px`) the walk reaches (PLAN-damage D2); time = the walk + one cycle
      THE APPROACH IS KEPT (`_approaching`): once drawn it is an action under way, like a jump - its side and its
      drawn distance stand while its mob is seen, alive, on our floor and beyond that distance. Until then tier 2
      chooses nothing while no NEW shot is offered - a shot at a mob that was on offer when the approach was chosen
      (`passed`) has been weighed against it already - and when one is (another mob came into a box) it chooses
      between the shots and going on: the wait and the other side's approach are not offered. With its mob gone,
      or at the drawn distance, every option is offered again. (Drawn again on every tick of a free body, a wait,
      the other side or a shot passed over a tick before won within a few ticks: the walk key was tapped - the live
      run of 2026-12-11.)
  wait                   nothing held, for one spawn round (its worth is step 3's: the spawn points due); offered
      always but while an approach is under way
Tier 2 (tiers.choose) picks at a DECISION POINT: `lead_s` (0.2 s) before the body is free - so the next shot is
handed to the Motor with the anchor "free" and a run keeps the swing + the player's gap on any character (PLAN-motor
E4, E7) - and on every tick while the body is free. NOTHING IS RE-PLANNED IN THE AIR OR IN A SWING: before that
moment no decision is made (the legs are held; potions still fire beside it). A shot that must turn while a swing
runs waits for the swing's end: the game drops a direction key tapped inside a swing - so does an approach's walk
key (not first pressed inside a swing) and the turn tap of a doubted facing. Before a shot to the other side the
walk key that is down is let go first: never both walk keys down at a chord. A BACKWARD shot lets a walk key toward
its mob go first; the one away from it (walking away) is the gesture's own - it lets it go -, and after it no walk
key is ours and we face its side (the Motor's planned keys: its side's key pressed in the air). The side we face is
the Situation's: with the Motor, the side its PLANNED walk keys give (the keys sent lag a gesture just handed over by
a tick or two).

THE HOLD (B6, measurement 7: a hold starts standing, with a ground shot). At a ground shot's press the brain asks
tier 2's own rule whether, as things stand, the hold would win at this cast's end (`_plant`: the hold against the
other shots, with the target one cast further); if so the finger is PLANTED - the Motor's held shot, two casts - else
it is a tap; a target that needs one cast only is always a tap (B6), and so is a press with a mob in the punch zone
(the hold is not offered there, so it cannot win). While a planted key is down, each decision point chooses between
"hold" - the key stays down one more cast (`Keep`) - and any other option, which lets the key go (`LetGo`); the hold
also ends when no mob it can hit is left in the box in front, or when a mob is inside the punch zone - the key's
next cast would punch (PLAN-utility 2b-1; 2a's live run, 30.46 s) -: it is then not offered.
In OPEN LOOP (the user's keys are ours, nobody plays our intents) the hold is offered at every decision made while a
ground shot's swing runs, whatever the key does: the user's own key state would give their choice away.

THE EXPECTATIONS (B12; each a line for the hunt's log, `lines`) - from the casts our keys began (Situation.casts):
  the MP step   a cast with MP for it expects an MP fall of the skill's cost (the registry's; up to config
                `mp_recover` less: the recovery tick in one repaint) within `us.cast_lag_s` + 0.2 s + a frame period
                (0.35 s + a period until the lag is measured). Another fall: a `profile` line - the cost is not the
                profile's; `bad_cost_stop` running: a stop. None: the cast is counted; a step of the cost that comes
                after its window, up to `mp_late_s` after its key-down, is its LATE step and the count starts again
                (a regen tick in the same repaint, a key-down the swing swallowed: 2a's live run, steps 0.43-0.74 s
                late). `no_cast_stop` running AND no step of the cost for `no_cast_quiet_s` -> out of stars: a stop
                (stars gone = the game throws nothing; the user, 2026-12-13).
  the reaction  a cast with a mob in the box in front expects that mob to react - its HP meter appearing or
                falling, or its death - by the flight line's moment (config Events.flight: the hit pose's share of
                the swing + the star's flight to it + the run's lag) + `react_margin_s`. None on `dry_casts` casts
                running: the facing is DOUBTED (a belief: the game drops direction keys) -> a turn tap to the side
                we believe we face, then on.
  stuck         `stuck_s` with no cast, no move and no EXP while a mob is known: a `stuck` line (a gate counts it).
"""
import math
import statistics
from collections import Counter
from dataclasses import dataclass

import numpy as np

from . import value
from .tiers import Goal, Keep, LetGo, Option, Play, Walk, choose

INF = float("inf")
SIDES = {-1: "left", 1: "right"}
BANDS = 5                       # the habit's distance bands: fifths of the reach (the last: beyond)
FLIGHT = (0.58, 0.0013)         # the hit pose: its share of the swing, s a px (config Events.flight has the weapon's)


@dataclass(frozen=True)
class Shot:
    """One kind of shot a skill gives. `row`: its row in the habit table, named by the skill's `use` and what the
    hand does - never by the skill (B16)."""
    name: str
    skill: str
    use: str
    jump: bool = False
    moving: bool = False
    held: bool = False
    back: bool = False              # the backward jump-shot: the hop away from the side shot

    @property
    def row(self) -> str:
        return f"{self.use}." + ("hold" if self.held else "ground" if not self.jump else
                                 "jump.moving" if self.moving else "jump.back" if self.back else "jump.place")


def shots_of(profile, registry) -> tuple:
    """The kinds of shot the profile's attack skill gives (the module's text): () for a profile with no skill on
    the attack role, or one whose reach has no rule here."""
    key = registry.get("key.role.attack")
    sk = next((s for s in profile.skills if s.key and s.key == key and s.use == "single"), None)
    if sk is None or registry.get("us.throw_px") is None or registry.get("us.throw_band") is None:
        return ()
    out = [Shot("moving jump-shot", sk.name, sk.use, jump=True, moving=True),
           Shot("jump-shot in place", sk.name, sk.use, jump=True),
           Shot("backward jump-shot", sk.name, sk.use, jump=True, back=True), Shot("ground shot", sk.name, sk.use)]
    if sk.hold:
        out.append(Shot("hold", sk.name, sk.use, held=True))
    return tuple(out)


def hand_gaps(lib, swing: float, st: dict) -> dict:
    """The player's gaps at our swing's tier, s: `stand` / `move` = the body's free moment -> the next jump key of a
    run of jump-shots in place / moving, `back` = ... of a backward jump-shot (its own instances), `ground` = the
    swing's end -> the next ground shot, `off` / `back_off` = the chord's jump key -> attack key, of a jump-shot / of
    a backward one; `lead` = a moving jump-shot's own walk key -> its jump key (the instances that press that key
    inside the gesture and leave it down), `react` = a decision -> the first key of a gesture handed to a free body
    (the style's reaction). The medians of the Motor's own style (`lib`: motor/library.Library), so the brain's times
    and the hands' are one; with none, the brain style's first values (no lead, the gap for the reaction).
    `turn` = THE TURN TAPS, not a median: {"jump": ((lead, up), ...), "ground": ...} - of every instance the Motor
    draws a turning jump-shot's / ground shot's own walk tap from (the ones that press the walk key inside the gesture
    and let it go), that key's down before the gesture's anchor and its up after it (the Situation's `turn_walk`
    takes the median of what each walks); with no style: none."""
    out = {"stand": st.get("gap_s", 0.12), "move": st.get("gap_s", 0.12), "ground": st.get("gap_s", 0.12),
           "back": st.get("gap_s", 0.12), "off": st.get("off_s", 0.06), "back_off": st.get("off_s", 0.06),
           "lead": 0.0, "react": st.get("gap_s", 0.12), "turn": {"jump": (), "ground": ()}}
    if lib is None:
        return out
    out["react"] = lib.reaction_median()
    for name, kind in (("jump", "jump_shot"), ("ground", "ground_shot")):
        p = lib.pool(kind, swing, has=("lead", "wup")) or lib.pool("jump_shot", swing, has=("lead", "wup"))
        if p is not None:                       # (the Motor's own order: the gesture's instances, else a jump-shot's)
            out["turn"][name] = tuple((i["lead"], i["wup"]) for i in p.items)
    p = lib.pool("jump_shot", swing, has=("lead",), lacks=("wup",))
    if p is not None:
        out["lead"] = max(0.0, statistics.median(i["lead"] for i in p.items))
    for name, kind, walk in (("stand", "jump_shot", 0), ("move", "jump_shot", 1), ("ground", "ground_shot", 0),
                             ("back", "back_shot", 0)):
        p = lib.pool(kind, swing, {"walk": walk, "after": "shot"})
        items = [] if p is None else list(p.items)
        own = [i["gap"] for i in items if i.get("after") == "shot" and "gap" in i]
        if own:
            out[name] = max(0.0, statistics.median(own))
        if name in ("stand", "back") and items:
            out["off" if name == "stand" else "back_off"] = statistics.median(i["off"] for i in items if "off" in i)
    return out


class Combat(Goal):
    name = "combat"

    def __init__(self, style, cfg, hz, registry, profile, likeness: float | None = None, hands=None):
        """`style`: the brain's (style.py, its `combat` part); `cfg`: config.Config; `hands`: the Motor's style
        library (the player's gaps), or None."""
        self.style, self.st, self.cfg, self.hz, self.registry, self.hands = style, style.combat, cfg.utility, hz, registry, hands
        self.events_cfg = cfg.events
        self.likeness = style.likeness if likeness is None else likeness
        self.set_profile(profile)
        self.last: Play | None = None           # the last body gesture asked for
        self.again_t = -INF                     # no new decision before this (a gesture nobody played: asked again)
        self.run = None                         # the last cast our keys began: (when, on the ground, the side)
        self.shot_at: dict = {}                 # mob id -> when we last cast at it
        self.turned: set = set()                # THE TURN MARK: the mobs we turned for, no cast begun since
        self.turn_play = None                   # ... the turning shot that set the last mark (taken back: no turn)
        self.walk = 0                           # the walk key we asked down
        self.approach = None                    # (mob id, the shooting distance drawn for it, in units of the reach)
        self.passed: set = set()                # the shot targets this approach was chosen over (no choice again for them)
        self.hold_planned = self.hold_done = 0  # a planted key: the casts it is down for, the ones begun
        self.opts: list = []                    # this tick's options (the open loop reads them)
        self.lines: list = []                   # the expectations' lines, for the hunt's log (drained by it)
        self.stop_reason = None
        self.stats = Counter()
        self.live = True                        # False (open loop): the expectations stop nothing
        self.trust = True                       # a cast in flight counts: its mob needs one cast less
        self._gaps: dict = {}
        self._exp: dict = {}
        self._far: dict = {}
        self._r50 = None
        self.flights: list = []                 # our stars in flight: [by when it lands, its mob, the meter at the cast]
        self.waiting: list = []                 # the casts whose MP step is awaited: [when, until]
        self.late: list = []                    # ... whose window passed: when (a late step may still settle them)
        self.step_t = -INF                      # the last MP step of the cast's cost
        self.watching: list = []                # ... whose mob's reaction is awaited: [when, until, id, hp before]
        self.no_mp = self.bad_cost = self.dry = 0
        self.doubt = False
        self.mp_was = None
        self.still = None                       # (since, x, exp): nothing happened since

    def set_profile(self, profile) -> None:
        self.profile = profile
        shots = shots_of(profile, self.registry)
        if self.hands is not None and self.hands.pool("back_shot") is None:
            shots = tuple(x for x in shots if not x.back)       # hands that hold none cannot make it (the Motor refuses)
        self.shots = shots
        self.hold_shot = next((x for x in self.shots if x.held), None)
        self.back_shot = next((x for x in self.shots if x.back), None)

    def reset(self) -> None:
        """After a pause: nothing is waited for, nothing of ours is down."""
        self.last, self.again_t, self.run, self.walk, self.approach = None, -INF, None, 0, None
        self.waiting, self.watching, self.flights, self.still, self.doubt = [], [], [], None, False
        self.late = []
        self.hold_planned = self.hold_done = 0

    # ---- what our keys did: the run, the targets, the expectations ---------------------------------------------
    def _in_front(self, s, side: int, air: bool) -> list:
        """The mobs a cast that begins NOW can hit on that side, nearest first: the box at our feet now, then the
        one the shot was planned with (our x and feet as forecast for its attack key)."""
        out = []
        for box in (s.box, s.box_jump if air else s.box_floor):
            for j in box[side][:4]:
                if int(j) not in out:
                    out.append(int(j))
        return out

    def _track(self, s) -> None:
        f, c = s.f, self.cfg
        h = None if self.turn_play is None else self.turn_play.handle
        if s.casts or (h is not None and (getattr(h, "refused", False) or getattr(h, "cancelled", False))):
            self.turned.clear()                 # THE TURN MARK: the first cast after the turn; a turn never made
            self.turn_play = None
        for tc, held, air in s.casts:
            side = s.facing
            self.run = (tc, not air, side)
            if self._planted(s):
                self.hold_done += 1
            front = self._in_front(s, side, air) if side else []
            i = front[0] if front else None
            if s.mp is not None and f.cast_mp and (self.mp_was if self.mp_was is not None else s.mp) >= f.cast_mp:
                lag = self.registry.fact("us.cast_lag_s").n if "us.cast_lag_s" in self.registry else None
                self.waiting.append([tc, tc + ((f.cast_lag_s or 0.0) + 0.2 if lag else 0.35) + s.period])
            if i is not None:
                mid = int(s.mob_id[i])
                self.shot_at[mid] = tc
                share, per_px = (self.events_cfg.flight.get(self.registry.get("us.weapon_class")) or {}).get("hit", FLIGHT)
                due = tc + share * f.swing_s + per_px * abs(float(s.mob_x[i]) - s.x) + (f.takeoff_lag_s or 0.0)
                self.flights.append([due + s.period, mid, float(s.mob_hp[i])])
                self.watching.append([tc, due + c.react_margin_s + s.period, mid, float(s.mob_hp[i]),
                                      {int(s.mob_id[j]): float(s.mob_hp[j]) for j in front}])
            self.stats["casts"] += 1
            self.stats["casts with no mob in the box"] += i is None
        if self.flights:                        # a star is in flight until its mob's meter shows the hit (the oldest
            where = {int(m): k for k, m in enumerate(s.mob_id)}         # star's first), its mob is gone, or the
            keep, landed = [], set()                                    # flight line's moment has passed
            for fl in self.flights:
                k = where.get(fl[1])
                if fl[0] <= s.t or k is None or not s.mob_live[k]:
                    continue
                hp = float(s.mob_hp[k])
                if fl[1] in landed:
                    fl[2] = hp
                elif hp == hp and (fl[2] != fl[2] or hp < fl[2] - 1e-6):
                    landed.add(fl[1])
                    continue
                keep.append(fl)
            self.flights = keep
        # ---- the MP step of a cast
        if s.mp is not None:
            fall, cost = (self.mp_was - s.mp, f.cast_mp or 0) if self.mp_was is not None else (0, 0)
            fits = lambda k: k * cost - k * c.mp_recover <= fall <= k * cost + 1            # noqa: E731
            if fall > 0 and cost and (fits(1) or fits(2)):
                self.step_t = s.t               # a step of the cost, awaited or not: stars are being thrown
            if fall > 0 and (self.waiting or self.late):
                n = next((k for k in (1, 2) if k <= len(self.waiting) and fits(k)), 0)   # (2: two casts, one repaint)
                if n:
                    del self.waiting[:n]
                    self.no_mp = self.bad_cost = 0
                elif self.late and cost and fits(1):    # a LATE step: a cast whose window passed (config mp_late_s)
                    tc = self.late.pop(0)
                    self.no_mp = self.bad_cost = 0
                    self.stats["casts with a late MP step"] += 1
                    self.lines.append(f"expected: the MP step of the cast at {tc:.2f} s came late, +{s.t - tc:.2f} s")
                elif self.waiting:
                    del self.waiting[:1]
                    self.bad_cost += 1
                    self.no_mp = 0
                    self.lines.append(f"profile: a cast's MP step is {fall}, the profile's cost of {f.attack} is "
                                      f"{cost} (`skill.{f.attack}.mp`: its level in the character's file?)")
                    if self.bad_cost >= c.bad_cost_stop and self.live:
                        self.stop_reason = (f"{self.bad_cost} casts running cost {fall} MP, not the profile's {cost}: "
                                            f"edit the character's file (it is read again while the bot runs)")
            self.mp_was = s.mp
        self.late = [tc for tc in self.late if s.t - tc <= c.mp_late_s]
        while self.waiting and self.waiting[0][1] < s.t:
            tc = self.waiting.pop(0)[0]
            self.late.append(tc)                # its step may still come late (config mp_late_s)
            self.no_mp += 1
            self.stats["casts with no MP step"] += 1
            self.lines.append(f"expected: the MP step of the cast at {tc:.2f} s was not seen ({self.no_mp} running)")
            if self.no_mp >= c.no_cast_stop and self.live and s.t - self.step_t >= c.no_cast_quiet_s:
                self.stop_reason = (f"{self.no_mp} casts running with MP enough and no MP step, none of the cost for "
                                    f"{s.t - self.step_t:.1f} s: out of stars")
        # ---- the reaction of the mob a cast went at
        if self.watching:
            where = {int(m): k for k, m in enumerate(s.mob_id)}
            keep = []
            for w in self.watching:
                hit = False                     # the star hits the nearest in its way: any mob that stood in the box
                for mid, was in w[4].items():
                    k = where.get(mid)
                    hp = None if k is None else float(s.mob_hp[k])
                    if k is None or not s.mob_live[k] or (hp == hp and (was != was or hp < was - 1e-6)):
                        hit = True
                        break
                if hit:
                    self.dry = 0                # one died, or its meter appeared or fell: we face where we believe
                elif s.t > w[1]:
                    self.dry += 1
                    self.stats["casts with no reaction"] += 1
                    if self.dry >= c.dry_casts and not self.doubt:
                        self.doubt = True
                        self.lines.append(f"expected: no reaction on {self.dry} casts running with a mob in the box "
                                          f"in front -> the facing is doubted, a turn to the side we believe we face")
                else:
                    keep.append(w)
            self.watching = keep
        # ---- stuck
        if s.x is not None:
            st = self.still
            if st is None or s.casts or abs(s.x - st[1]) > c.stuck_px or s.exp != st[2] or not len(s.mob_id):
                self.still = (s.t, s.x, s.exp)
            elif s.t - st[0] > c.stuck_s:
                self.stats["stuck"] += 1
                self.lines.append(f"stuck: {c.stuck_s:g} s with no cast, no move and no EXP while "
                                  f"{len(s.mob_id)} mobs are known")
                self.still = (s.t, s.x, s.exp)
        if len(self.shot_at) > 64:
            ids = set(int(m) for m in s.mob_id)
            self.shot_at = {m: t for m, t in self.shot_at.items() if m in ids}
            self.turned &= ids

    # ---- the pieces of an option's value -------------------------------------------------------------------------
    def gaps(self, f) -> dict:
        key = round(f.swing_s, 3)
        g = self._gaps.get(key)
        if g is None:
            g = self._gaps[key] = hand_gaps(self.hands, f.swing_s, self.st)
        return g

    def ahead(self, f) -> tuple:
        """(the chord's offset, the body's free moment -> the next cast's key-down), s: the player's, at our tier."""
        g = self.gaps(f)
        return g["off"], g["move"] + g["off"]

    def back_off(self, f) -> float | None:
        """A backward jump-shot's chord offset at our tier (its box: Situation.box_back); None: we have none."""
        return self.gaps(f)["back_off"] if self.back_shot is not None and f.swing_s else None

    def _left(self, s, i: int, less: int = 0) -> int:
        """The casts mob i still needs (`less`: after that many more of ours)."""
        kind = int(s.mob_kind[i])
        per = self.registry.get(f"hits.{kind}.{s.f.attack}")
        if per is None:
            per = self.style.casts_a_kill(self.profile.name, kind)
        return value.casts_left(per, s.mob_hp[i]) - less

    def _worth(self, s, i: int, left: int) -> float:
        kind = int(s.mob_kind[i])
        exp = self._exp.get(kind)
        if exp is None:
            exp = self._exp[kind] = float(self.registry.get(f"mob.{kind}.exp") or 0.0)
        return exp / max(left, 1)

    def _ground_run(self, s) -> bool:
        """The cast before was a ground shot's or a hold's, and its swing still runs."""
        r = self.run
        return r is not None and r[1] and s.t < r[0] + s.f.swing_s

    def _planted(self, s) -> bool:
        """A key of ours is planted: the Motor's held shot, its attack key still down."""
        p = self.last
        return (p is not None and p.what == "held_shot" and p.handle is not None
                and not getattr(p.handle, "refused", False) and (p.key_until or -INF) > s.t)

    def _hold_side(self, s) -> int:
        """The side the hold is offered to now (0: not offered) - the module's text, THE HOLD."""
        if self.hold_shot is None or s.place != "stand" or not self._ground_run(s):
            return 0
        if self.last is not None and self.last.handle is not None:      # our keys are the Motor's: is one planted?
            return self.last.side if self._planted(s) else 0
        return self.run[2]                                              # open loop

    def _room(self, s, side: int, f, x0: float | None = None) -> bool:
        """The floor goes on one hop + the margin on that side, from `x0` - where the hop takes off (a moving
        jump-shot's: the Situation's `x_off`); None: from where the next cast's key will find us (`x_cast`)."""
        end = s.floor_hi if side > 0 else s.floor_lo
        return end is None or (end - (s.x_cast if x0 is None else x0)) * side >= (f.hop_px or 0.0) + self.st["edge_px"]

    def _punches(self, s, side: int, x0: float | None = None) -> bool:
        """A cast from the ground to that side would punch (the module's text, THE PUNCH ZONE): a seen live mob at
        the floor's height - the Situation's `level`, either side; not the star's band, which begins beyond most
        of the zone - has its centre inside the zone, from where the cast will find us (`x0`: a turning ground
        shot's own place, the Situation's `x_turn`; None: `x_cast`)."""
        f, m = s.f, self.st["punch_px"]
        lo, hi = -(f.punch_back_px or 0.0) - m, (f.punch_px or 0.0) + m
        x = s.x_cast if x0 is None else x0
        out = max(hi, -lo) + abs(x - s.x_cast)
        for j in s.level:                       # (nearest first, from `x_cast`)
            mx = float(s.mob_x[j])
            if lo <= (mx - x) * side <= hi:
                return True
            if abs(mx - s.x_cast) > out:
                break
        return False

    def _shots(self, s, prev: str, hold_side: int, hit: int | None = None) -> list:
        """The shot options now. `prev`: the habit's first key (g: a ground shot's swing runs); `hit`: a mob index
        counted as one cast further (the look ahead of `_plant`)."""
        f, st = s.f, self.st
        R, hop, rho = f.reach, f.hop_px or 0.0, s.rho
        g = self.gaps(f)
        mov = "m" if s.moving else "s"
        x = s.x_cast
        flying = self._flying()
        near = self._survivors(s, flying)
        hops = self._tap_hops(f)
        out = []
        for side in (-1, 1):
            turn = bool(s.facing) and side != s.facing
            side_habit = 1.0 if not s.facing else (1.0 - st["keep"] if turn else st["keep"])
            punches = None                      # would a cast from the ground to this side punch (asked once)
            for shot in self.shots:
                # a shot that turns first is judged from where its own turn tap has walked us (`x_turn`)
                own = ("jump" if shot.jump else "ground") if turn and not (shot.back or shot.moving or shot.held) else None
                own = own if own in s.x_turn else None
                box = (s.box_back if shot.back else s.box_move if shot.moving else s.box_turn[own] if own
                       else s.box_jump if shot.jump else s.box_floor)[side]
                if not len(box) or (shot.back and not self._room(s, -side, f)):
                    continue                    # (a backward hop needs the floor behind us)
                xs = (s.x_back.get(side, x) if shot.back else s.x_move.get(side, x) if shot.moving else
                      s.x_turn[own] if own else x)
                i = left = None
                for j in box:                   # the nearest mob our casts in flight will not have killed
                    j = int(j)
                    n = self._left(s, j, flying.get(int(s.mob_id[j]), 0) + (1 if hit == j else 0))
                    if n >= 1:
                        i, left = j, n
                        break
                if i is None:
                    continue
                mid, half = int(s.mob_id[i]), float(s.mob_half[i])
                d = abs(float(s.mob_x[i]) - xs)
                if shot.held:
                    if hold_side != side:
                        continue
                elif turn and mid in self.turned:
                    continue
                elif self.approach is not None and self.approach[0] == mid and d - half > self.approach[1] * R:
                    continue                    # walking up to it: not yet at the distance drawn for this approach
                if not shot.jump:               # from the ground - a tap, a planted key's next cast: THE PUNCH ZONE
                    if own:
                        if self._punches(s, side, xs):
                            continue
                    else:
                        if punches is None:
                            punches = self._punches(s, side)
                        if punches:
                            continue
                if shot.jump and not shot.back:     # a jump that travels, or may: the floor's end
                    if shot.moving:
                        if not self._room(s, side, f, s.x_off.get(side)):
                            continue
                    elif (turn and not self._room(s, side, f)) or (s.drift and not self._room(s, s.drift, f)):
                        continue
                y0 = s.floor_y - (s.rise_back if shot.back else s.rise if shot.jump else 0.0)
                p = value.chance(d, half, R, st["far_R"] * R, s.depth(i, xs, y0, side), st["band_px"])
                gain = p * self._worth(s, i, left)
                secs = (f.swing_s if shot.held else f.cycle(g["back_off"], g["back"]) if shot.back else
                        f.cycle(g["off"], g["move" if shot.moving else "stand"]) if shot.jump else f.swing_s + g["ground"])
                if turn and not shot.held:
                    secs += st["turn_s"]
                more = [(i, 1)] + ([(hit, 1)] if hit is not None else [])       # this cast, the one looked ahead over
                if own == "jump":               # (a turn tap still down at the take-off makes the jump travel)
                    touch = (1.0 - hops) * self._touching(near, xs, more)
                    if hops:
                        touch += hops * self._touching(near, xs + side * hop, more)
                else:
                    touch = self._touching(near, s.x_off.get(side, x) + side * hop if shot.moving else
                                          x - side * hop if shot.back else xs, more)
                saved = 0.0
                if shot.moving and f.walk_speed:
                    far = self._beyond(s, side)
                    if far is not None:
                        saved = min(hop, far[1]) / f.walk_speed
                band = min(BANDS, int(d / R * BANDS))
                first = "l" if (mid in self.shot_at or hit == i or s.mob_hp[i] == s.mob_hp[i]) else "f"
                kind_habit = self.style.habit(shot.row, prev, mov, first, band)
                o = Option(f"{shot.name} {SIDES[side]}", gain + rho * (saved - st["touch_s"] * touch), secs,
                           kind_habit * side_habit,
                           data={"do": "shot", "shot": shot, "side": side, "target": mid, "i": i, "turn": turn,
                                 "gain0": gain + rho * saved, "touch": touch, "kind_habit": kind_habit,
                                 "side_habit": side_habit, "ctx": f"{prev}|{mov}|{first}|{band}"})
                out.append(o)
        # THE SIDE FIRST, THEN THE KIND: within a side the most usual kind carries the side's habit whole
        for side in (-1, 1):
            mine = [o for o in out if o.data["side"] == side]
            top = max((o.data["kind_habit"] for o in mine), default=0.0)
            for o in mine:
                o.habit = o.data["side_habit"] * o.data["kind_habit"] / top if top > 0 else 0.0
        top = max((o.habit for o in out), default=0.0)
        if top > 0:
            for o in out:
                o.habit /= top
        return out

    # ---- the touches (the module's text) -------------------------------------------------------------------------
    def _flying(self) -> dict:
        """{mob id: our stars in flight at it} (none where a cast in flight is not trusted)."""
        return Counter(fl[1] for fl in self.flights) if self.trust else {}

    def _survivors(self, s, flying) -> list:
        """[(index, x, how near its centre is a touch, the casts it needs after the ones in flight)] of the mobs at
        the floor's height that will outlive our stars in flight."""
        px, out = self.st["touch_px"], []
        for j in s.level.tolist():
            left = self._left(s, j, flying.get(int(s.mob_id[j]), 0))
            if left >= 1:
                out.append((j, float(s.mob_x[j]), float(s.mob_half[j]) + px, left))
        return out

    @staticmethod
    def _touching(near, x: float, more=()) -> int:
        """How many of the mobs `near` (`_survivors`) touch us at x; `more`: [(index, casts)] more casts at a mob - one
        they kill touches nobody."""
        n = 0
        for j, mx, r, left in near:
            if abs(mx - x) <= r and left - sum(k for i, k in more if i == j) >= 1:
                n += 1
        return n

    def _tap_hops(self, f) -> float:
        """The share of the hands' turn taps of a turning jump-shot in place that are still down at its take-off."""
        taps, lag = self.gaps(f)["turn"]["jump"], f.takeoff_lag_s or 0.0
        return sum(1 for _, up in taps if up >= lag) / len(taps) if taps else 0.0

    def _walked_into(self, s, side: int, px: float, target: int) -> int:
        """The mobs on our floor that will outlive our stars in flight and whose body a walk of `px` to that side
        reaches - the one we walk up to (`target`, an index) apart."""
        d = (s.mob_x - s.x) * side
        ok = (s.mob_seen & s.mob_live & (s.mob_node == int(s.floor)) & (d > 0)
              & (d - s.mob_half - self.st["touch_px"] <= px))
        ok[target] = False
        if not ok.any():
            return 0
        flying = self._flying()
        return sum(1 for j in np.flatnonzero(ok).tolist() if self._left(s, j, flying.get(int(s.mob_id[j]), 0)) >= 1)

    def _beyond(self, s, side: int):
        """(index, how far beyond the reach its body is) of the nearest seen live mob on our floor beyond the reach
        on that side; None."""
        memo = self._far
        if memo.get("s") is not s:              # once a tick, both sides
            memo.clear()
            memo["s"] = s
            if len(s.mob_id):
                ok = s.mob_seen & s.mob_live & (s.mob_node == int(s.floor))
                dx = s.mob_x - s.x
                for sd in (-1, 1):
                    d = np.where(ok, dx * sd - s.mob_half, np.inf)
                    d[d <= s.f.reach] = np.inf
                    j = int(np.argmin(d))
                    if d[j] < np.inf:
                        memo[sd] = (j, float(d[j]) - s.f.reach)
        return memo.get(side)

    def shoot_R(self, u: float | None = None) -> float:
        """A shooting distance for one approach, in units of the reach: the user's own at the quantile u (drawn when
        None; the median with humanizing off), narrowed toward the box's far end by the likeness dial, cut to the
        box."""
        if u is None:
            u = self.hz.rng.random() if self.hz.jitter > 0 else 0.5
        return min(1.0, 1.0 + self.likeness * (self.style.approach_R(u) - 1.0))

    # ---- the goal ------------------------------------------------------------------------------------------------
    def options(self, s) -> list:
        self._track(s)
        self.opts = []
        f = s.f
        if (not self.shots or not s.seen or s.x is None or s.floor_y is None or f.reach is None or f.band is None
                or not f.swing_s or s.place == "rope"):
            return self.opts
        prev = "g" if self._ground_run(s) else "-"
        out = self._shots(s, prev, self._hold_side(s))
        g = self.gaps(f)
        on = self._approaching(s)
        for side in (-1, 1):
            if not f.walk_speed:
                break
            if on is not None:                  # an approach under way: going on is the only option beside a shot
                if side != self.walk:
                    continue
                j, px = on
            else:
                far = self._beyond(s, side)
                if far is None:
                    continue
                if self._r50 is None:
                    self._r50 = self.shoot_R(0.5)       # an approach not drawn yet is priced at the user's median
                j, px = far[0], far[1] + (1.0 - self._r50) * f.reach
            out.append(Option(f"approach {SIDES[side]}", self._worth(s, j, self._left(s, j))
                              - s.rho * self.st["touch_s"] * self._walked_into(s, side, px, j),
                              px / f.walk_speed + f.cycle(g["off"], g["move"]),
                              data={"do": "approach", "side": side, "target": int(s.mob_id[j])}))
        if on is None:
            out.append(Option("wait", 0.0, self.cfg.round_s, data={"do": "wait"}))
        self.opts = out
        return out

    def _approaching(self, s):
        """(the index of the mob we are walking up to, how far it still is beyond the distance drawn for it) while an
        approach is UNDER WAY - its walk key asked down, its mob seen, alive, on our floor and not yet at that
        distance; else None (the module's text, THE APPROACH IS KEPT)."""
        if self.approach is None or not self.walk:
            return None
        k = next((k for k, m in enumerate(s.mob_id) if int(m) == self.approach[0]), None)
        if k is None or not s.mob_seen[k] or not s.mob_live[k] or int(s.mob_node[k]) != int(s.floor):
            return None
        over = (float(s.mob_x[k]) - s.x) * self.walk - float(s.mob_half[k]) - self.approach[1] * s.f.reach
        return (k, over) if over > 0 else None

    def at_yield(self, s) -> bool:
        return s.place != "air" and s.t >= s.free_at

    def decision_due(self, s) -> bool:
        if s.t < s.free_at - self.cfg.lead_s or s.t < self.again_t:
            return False                        # in the air, in a swing: nothing is re-planned
        if self._approaching(s) is not None and not any(
                o.data["do"] == "shot" and o.data["target"] not in self.passed for o in self.opts):
            return False                        # an approach under way and no new shot: nothing is chosen again
        return not (s.place == "air" and s.t >= s.free_at)      # an air we did not plan (a knock-back, a fall)

    def context(self, s) -> str:
        return ("g" if self._ground_run(s) else "-") + "|" + ("m" if s.moving else "s")

    def terms(self, s) -> dict:
        r = lambda v: None if v is None or abs(v) == INF else round(v, 3)      # noqa: E731
        return {"free_at": r(s.free_at), "facing": s.facing, "walk": self.walk, "hold": self._hold_side(s),
                "approach": None if self.approach is None else [self.approach[0], round(self.approach[1], 3)],
                "dry": self.dry, "no_mp": self.no_mp, "box": [len(s.box_jump[-1]), len(s.box_jump[1])]}

    def _plant(self, s, o: Option) -> bool:
        """At a ground shot's press: would the hold win at this cast's end, as things stand (the module's text)?"""
        d = o.data
        if self.hold_shot is None or s.place != "stand":
            return False
        if self._left(s, d["i"], sum(1 for fl in self.flights if fl[1] == d["target"]) if self.trust else 0) < 2:
            return False                        # (B6: a hold begins at a target that needs 2 casts or more)
        opts = self._shots(s, "g", d["side"], hit=d["i"])
        if not any(x.data["shot"].held for x in opts):
            return False
        for x in opts:
            x.V = value.net(x.gain, x.secs, s.rho)
        best = choose(opts, self.style.tau(self.name, s.rho), self.style.kappa(self.name), self.likeness, self.hz)
        return best.data["shot"].held

    def _stop_walk(self, acts: list) -> None:
        if self.walk:
            self.walk = 0
            acts.append(Walk(0, self.name))

    def _let_go(self, s, acts: list) -> None:
        if self._planted(s) and self.hold_planned > self.hold_done:
            acts.append(LetGo(self.last, self.name))
            self.hold_planned = self.hold_done

    def take(self, s, option: Option, acts: list) -> None:
        d = option.data
        if not self.live:                       # open loop: nobody plays our intents - nothing of ours is under way
            self.doubt = False
            return
        if self.doubt:                          # the facing is doubted: first a tap to the side we believe we face
            if s.t < s.swing_until:             # (never inside a swing: the game drops it)
                self._let_go(s, acts)
                self.again_t = s.swing_until
                return
            self.doubt, self.dry = False, 0
            self.stats["doubt: a turn tap"] += 1
            if s.facing and not self._planted(s):
                self._stop_walk(acts)
                self.last = Play("turn", s.facing, goal=self.name)
                acts.append(self.last)
                self.again_t = s.t + self.hz.between(*self.st["again_s"])
                return
        if d["do"] == "wait":
            self._let_go(s, acts)
            self._stop_walk(acts)
            self.approach = None
            return
        if d["do"] == "approach":
            self._let_go(s, acts)
            if s.t < s.swing_until and self.walk != d["side"]:
                return                          # a walk key first pressed inside a swing may be dropped: at its end
            offered = {o.data["target"] for o in self.opts if o.data["do"] == "shot"}
            if self.approach is None or self.approach[0] != d["target"]:
                self.approach, self.passed = (d["target"], self.shoot_R()), offered
            else:
                self.passed |= offered          # going on: the shots on offer now were weighed against it
            if self.walk != d["side"]:
                self.walk = d["side"]
                acts.append(Walk(self.walk, self.name))
            return
        shot, side = d["shot"], d["side"]
        self.again_t = s.t + self.hz.between(*self.st["again_s"])
        if shot.held:
            self.stats["hold: one more cast"] += 1
            if self.hold_planned <= self.hold_done:
                self.hold_planned = self.hold_done + 1
                acts.append(Keep(self.last, 1, self.name))
            return
        if d["turn"] and not shot.back and s.t < s.swing_until:     # a turn tapped inside a swing is dropped by
            self._let_go(s, acts)                                   # the game: at its end (a backward shot turns in
            self.again_t = s.swing_until                            # the air, after its jump key)
            return
        self._let_go(s, acts)
        if shot.back:
            if self.walk == side:
                self._stop_walk(acts)            # a walk key toward its mob: let go first
            self.walk = 0                        # the one away is the gesture's own: it lets it go
        elif self.walk and (not shot.moving or self.walk != side):
            self._stop_walk(acts)                # (the other side's walk key first: never both down at the chord)
        what, casts = ("back_shot", 1) if shot.back else ("jump_shot", 1) if shot.jump else ("ground_shot", 1)
        if not shot.jump and self._plant(s, option):
            what, casts = "held_shot", 2
        self.last = Play(what, side, shot.moving, "free" if s.t < s.free_at else None, casts, self.name)
        self.hold_planned, self.hold_done = (casts, 0) if what == "held_shot" else (0, 0)
        acts.append(self.last)
        if shot.moving:
            self.walk = side                     # the gesture leaves the side's walk key down
        if d["turn"]:
            self.turned.add(d["target"])
            self.turn_play = self.last
        self.approach = None
        self.stats[shot.name] += 1

    def stop(self, s, acts: list) -> None:
        """Another goal takes the body: nothing of ours stays down."""
        self._let_go(s, acts)
        self._stop_walk(acts)
        self.approach = None
