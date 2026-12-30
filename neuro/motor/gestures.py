"""The gestures (PLAN-motor.md E3, E4): what the brain asks of the hands - an INTENT, with no timings - and how one
draw of the library (library.py) becomes key events with their times relative to the gesture's anchor.

Roles, never keys. An intent names a role of the character's profile; `roles_of(profile)` gives each role its key:
    attack (the first `single` skill), basic (the plain attack), jump, loot, hp, mp (a second MP item: mp:2),
    buff:<skill name>, skill:<skill name>, and the direction keys left / right / up / down (their own names).
`family(role)` is the hand's key family - jump, attack, loot, pot, buff, walk, updown: the tempo and the hand table
are kept by family (the style file: tools/brain/style_fit.py).

The intents:
    JumpShot(side, moving)   the chord: the jump key, the attack key a moment later; `side` = where we shoot;
                             `moving` = the side's walk key is down through the jump (pressed by the gesture when
                             it is not down - the walk key's own down inside the gesture)
    BackShot(side)           the BACKWARD jump-shot (PLAN-utility step 2a): the walk key AWAY from `side` (B) down
                             before the jump key - the hop goes that way -, the walk key of `side` (A) pressed AFTER
                             the jump key, B let go while A is down, the attack key: the star flies to `side`. B is
                             not pressed when it is down already (walking away: the context `walk` 1); the gesture
                             lets it go. Its draw, from the jump key-down: `bd` B's down (< 0), `ad` A's down (> 0
                             always: the user, 2026-12-12), `bo` B's up after A's down, `wh` A's hold, `aa` the
                             attack after A's down (`off` = ad + aa), `jh`, `ah`
    Jump(side, moving)       a jump with no shot
    GroundShot(side)         the attack key alone
    HeldShot(side, casts, jump)   the attack key kept down through `casts` casts (the game casts again with no new
                             press: the profile's `hold`), on the ground or in a chord
    Grab(side, up, moving)   a jump at a rope (PLAN-movement V10): the up key down `up` s after the jump key and kept down - the mover's, as
                             the walk key that is held - until it lets it go
    Drop(down, hold)         down + jump: the down key `down` s before the jump key (< 0) for `hold` s; the walk key that is down stays
    Leap(side, lead, let_go, up)   off a rope to `side`: its walk key `lead` s before the jump key (none when it is down already) and kept down;
                             `up`: the up key goes down this long after it (another rope is to be caught); `let_go` = (the climb key that is down, when it comes up, s from the jump key; `down` always before it: < 0)
    Hops(side, n)            a run of n hops on one press: the jump key kept down through the landings (the game jumps again when it has been
                             down long: docs/game_rules.md A5) and let go early in the last
    Turn(side)               a tap of a walk key: face that way
    LootBurst(n)             the loot key tapped n times
    Tap(role, urgent)        one press of a role's key (a potion, the plain attack); urgent = at once, the hand
                             rules do not hold it back
    BuffCast(role, n)        a buff's own key (`role`: buff:<skill name>, always named) tapped n times (None: as often as
                             the drawn instance was)

A SHOT DRAWN TO FIT ITS TARGET (PLAN-damage D3; the brain's, from where the mob stands in the star's band): `off` =
(lo, hi), s: the attack key this long after the jump key - one of the user's own chords inside that span; `lead` =
(lo, hi), s: the turning tap's walk key this long before the jump key (a JumpShot that is not `moving` and presses its
own walk key), likewise - (lo, hi, up lo, up hi): and its key-up this long after the jump key (< 0: before it;
PLAN-movement MV-4d); `gap` = (lo, hi), s: the gap after the body's free moment (the anchor "free"), likewise - a
moving JumpShot near the floor's end (PLAN-utility 2b-2: the walk key down through the gap carries the take-off on).
None, or a span none of the recorded instances fits: the free draw. A moving `Jump` takes a `lead`
too (PLAN-damage D4, the jump over a mob): its own walk key this long before the jump key.

`events(intent, draw, swing)` -> [(seconds from the anchor, role, up)]: the anchor is the gesture's first action
key-down (a chord's jump key, a shot's attack key, a burst's first press); the walk key's own down comes BEFORE it
(a negative time). A draw's fields are the style file's (style_fit.py's `cut`).
"""
from __future__ import annotations

from dataclasses import dataclass

WALK = ("left", "right")
UPDOWN = ("up", "down")
OTHER = {"left": "right", "right": "left"}
FAMILIES = ("jump", "attack", "loot", "pot", "buff", "walk", "updown")


def roles_of(prof) -> dict:
    """role -> key of a profile (neuro/profile.py)."""
    out = {k: k for k in WALK + UPDOWN}
    for s in prof.skills:
        if not s.key:
            continue
        if s.use == "buff":
            out[f"buff:{s.name}"] = s.key
        elif s.use == "hide":
            out["hide"] = s.key
        elif s.use == "single" and "attack" not in out:
            out["attack"] = s.key
        else:
            out[f"skill:{s.name}"] = s.key
    for b in prof.basic_actions:
        out["basic" if b.name == "attack" else b.name] = b.key
    for i in prof.items:
        role, n = i.use, 2
        while role in out:
            role, n = f"{i.use}:{n}", n + 1
        out[role] = i.key
    return out


def family(role: str) -> str | None:
    """The key family of a role (None: a key the hand statistics do not follow)."""
    head = role.split(":")[0]
    if role in WALK:
        return "walk"
    if role in UPDOWN:
        return "updown"
    return {"attack": "attack", "basic": "attack", "skill": "attack", "jump": "jump", "loot": "loot", "hp": "pot",
            "mp": "pot", "pet": "pot", "buff": "buff", "hide": "buff"}.get(head)


@dataclass(frozen=True)
class JumpShot:
    side: str | None = None
    moving: bool = False
    step: bool | None = None            # the walk key's own press inside the gesture: None = when it is needed
    off: tuple | None = None            # the spans its draw fits (the module's text)
    lead: tuple | None = None
    gap: tuple | None = None
    kind = "jump_shot"


@dataclass(frozen=True)
class BackShot:
    side: str = "left"                  # where the star goes; the hop goes the other way
    off: tuple | None = None
    moving = False
    kind = "back_shot"


@dataclass(frozen=True)
class Jump:
    side: str | None = None
    moving: bool = False
    step: bool | None = None
    ctx: str | None = None              # "rope" / "drop": a jump made to grab a rope or to drop down (its own hold)
    lead: tuple | None = None
    kind = "jump"


@dataclass(frozen=True)
class Grab:
    side: str | None = None
    up: float = 0.1
    moving: bool = True
    step = False                        # (the walk key is the mover's, held already)
    ctx = "rope"
    kind = "jump"


@dataclass(frozen=True)
class Drop:
    down: float = -0.1
    hold: float = 0.33
    side = None
    moving = False
    ctx = "drop"
    kind = "jump"


@dataclass(frozen=True)
class Leap:
    side: str = "right"
    lead: float = 0.1
    let_go: tuple | None = None
    up: float | None = None
    moving = True
    ctx = "travel"
    kind = "jump"


@dataclass(frozen=True)
class Hops:
    side: str | None = None
    n: int = 2
    moving = True
    step = False
    ctx = "travel"
    kind = "jump"


@dataclass(frozen=True)
class GroundShot:
    side: str | None = None
    step: bool | None = None
    moving = False
    kind = "ground_shot"


@dataclass(frozen=True)
class HeldShot:
    side: str | None = None
    casts: int = 2
    jump: bool = False
    step: bool | None = None
    moving = False
    kind = "held_shot"


@dataclass(frozen=True)
class Turn:
    side: str = "right"
    kind = "tap"


@dataclass(frozen=True)
class LootBurst:
    n: int = 1
    kind = "loot"


@dataclass(frozen=True)
class Tap:
    role: str = "hp"
    urgent: bool = False
    kind = "pot"


@dataclass(frozen=True)
class BuffCast:
    role: str
    n: int | None = None
    kind = "buff"


MOVES = (Jump, Grab, Drop, Leap, Hops)              # the jumps with no shot
BODY = (JumpShot, BackShot, *MOVES, GroundShot, HeldShot)   # these wait for the body to be free (E7, the rhythm's rule)
MIN_GAP = 0.012                                     # between a key's up and its next down inside one gesture
MIN_SD = 0.003                                      # s: the least a drawn time is moved by (library.py; the recordings sit on a 7.5 ms grid)


def alone_of(i: dict) -> float:
    """How long the turning side of a backward jump-shot's instance is down alone before its attack key, s (the other key comes up `bo` after it goes down): the span "alone" of a library draw's `within`."""
    return i["off"] - i["ad"] - max(i["bo"], 0.0)


def events(intent, d: dict, swing: float, air: float | None = None) -> list:
    """The key events of one draw `d` for `intent`: [(seconds from the anchor, role, up)], in time order.
    `swing` = our swing now (a held shot's length is counted in it). `air` = our air time: given, the instance's
    jump presses that do nothing (`xj`: a second press in mid-flight) are made too, inside OUR flight."""
    ev = []
    if isinstance(intent, Hops):                        # (into the last hop as far as a single press goes)
        air = 0.57 if air is None else air
        return [(0.0, "jump", False), ((intent.n - 1) * air + min(d["jh"], air / 2), "jump", True)]
    if isinstance(intent, (JumpShot, BackShot, *MOVES)) or (isinstance(intent, HeldShot) and intent.jump):
        ev += [(0.0, "jump", False), (d["jh"], "jump", True)]
        end = d["jh"]
        for x0, xh in (d.get("xj") or ()) if air is not None else ():
            x0 = max(x0, end + MIN_GAP)
            xh = min(xh, air - 0.03 - x0)                 # let go before the landing: it must do nothing
            if xh < 0.02:
                break
            ev += [(x0, "jump", False), (x0 + xh, "jump", True)]
            end = x0 + xh
    if isinstance(intent, Grab):
        ev.append((intent.up, "up", False))
    if isinstance(intent, Drop):
        ev += [(intent.down, "down", False), (intent.down + intent.hold, "down", True)]
    if isinstance(intent, Leap):
        ev.append((-intent.lead, intent.side, False))
        if intent.let_go is not None:
            ev.append((intent.let_go[1], intent.let_go[0], True))
        if intent.up is not None:
            ev.append((intent.up, "up", False))
        return sorted(ev, key=lambda e: e[0])
    if isinstance(intent, BackShot):
        away = OTHER[intent.side]
        if "bd" in d:                                   # B's own press (none: it is down already, walking away)
            ev.append((d["bd"], away, False))
        ev += [(d["ad"] + d["bo"], away, True), (d["ad"], intent.side, False), (d["ad"] + d["wh"], intent.side, True)]
    if isinstance(intent, (JumpShot, BackShot, GroundShot, HeldShot)):
        t = d.get("off", 0.0) if not isinstance(intent, GroundShot) and "jh" in d else 0.0
        if isinstance(intent, HeldShot):
            # the key stays down past the start of the last cast: (casts - 1) swings + the drawn share of one more
            hold = (max(1, intent.casts) - 1 + d.get("ex", 0.5)) * swing
        else:
            hold = d["ah"]
        ev += [(t, "attack", False), (t + hold, "attack", True)]
        end, free = t + hold, t + swing - 0.02
        for x0, xh in d.get("x") or ():                 # the presses that do nothing (a double tap), as recorded:
            x0 = max(x0, end + MIN_GAP)                 # only inside OUR swing - one that outlives it would cast
            xh = min(xh, free - x0)
            if isinstance(intent, HeldShot) or xh < 0.02:
                break
            ev += [(x0, "attack", False), (x0 + xh, "attack", True)]
            end = x0 + xh
    if isinstance(intent, Turn):
        ev += [(0.0, intent.side, False), (d["h"], intent.side, True)]
    if isinstance(intent, Tap):
        ev += [(0.0, intent.role, False), (d["h"], intent.role, True)]
    if isinstance(intent, (LootBurst, BuffCast)):
        role = "loot" if isinstance(intent, LootBurst) else intent.role
        t = 0.0
        for i, h in enumerate(d["h"]):
            if i:
                t += max(d["g"][i - 1], d["h"][i - 1] + MIN_GAP)
            ev += [(t, role, False), (t + h, role, True)]
    side = getattr(intent, "side", None)
    if side in WALK and "lead" in d and not isinstance(intent, Turn):
        # the walk key's own down inside the gesture: before the jump key (or between it and the attack key)
        t = -d["lead"]
        if "tgap" in d:                                 # a change of direction: the other key's up, `tgap` before it
            ev.append((t - d["tgap"], OTHER[side], True))
        ev.append((t, side, False))
        if "wup" in d:
            ev.append((max(d["wup"], t + MIN_GAP), side, True))
    return sorted(ev, key=lambda e: e[0])
