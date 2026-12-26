"""The facts registry (PLAN-tracker.md design 9, step 6; docs/state_model.md sections 5-6): ONE table,
`name -> value, unit, source, since when`, that every reader asks - nobody keeps a copy. A value's change is a
`fact` event in the stream ({"ev": "fact", "t", "name", "old", "new", "source"}), so a recording replays the same
values at the same frames. What is computed from facts (the graph's edges and seconds table) is rebuilt when one
of its values moved (`bind_graph`: on the graph's worker thread). No restart, no code edit.

OBSERVED BEATS THE RULES (the user, 2026-11-24, question 3): where a measured value and the rule's number clash,
the measured one is the fact's `value`; the rule's number stays beside it (`rule`, `rule_source`). `measured()`
does that: the first measurement of a fact moves its old value to `rule`.

Where the facts come from:
  `base(cfg)`             ours (walk / jump / climb and the rope numbers: config.Nav, replaced live by
                          track/measure.py), the game's physics (Physics.img), the measured game rules the tracker
                          runs on (the mob speed factor 2.0, the drop's life, the bob, the fade-in ...)
  `add_profile(...)`      the character: keys -> skills / actions / items, each skill's level and its numbers at
                          that level (assets/mcw/skills.json), the weapon by its name (assets/mcw/weapons.json:
                          id, class, attackSpeed; a running Booster's change) and its swing by the rule
                          (attacks.json; step 6b: not measured live), our Speed / Jump = the base + the skills' bonuses
  `add_map(...)`          the map (bounds, spawn points, portals, town, the cloud flag) - the graph is built from the
                          same map.json
  track/kinds.kinds()     every mob kind of the map: speed (the files' x the measured factor), jump, fly, HP, level,
                          EXP, touch damage, the knockback threshold, the body box, the animation lengths, its
                          look-alike poses
  `hud(facts, hp, mp, t)` HP / MP max as the HUD shows them
Nothing reads the registry but the tracker's kinds until PLAN-tracker step 9 (the brain still reads config).

THE CHARACTER AS A VARIABLE (PLAN-motor.md E7, step M1b): what follows from the character's Speed, Jump, weapon and
skills is CALCULATED here, never tuned and never replaced by a measurement - `motion()` (walk, climb, the jump's
take-off speed, air time, apex, a walking jump's distance), `throw()` (the reach of a throw; with it its box
`us.throw_box` - the tracker's rectangle at the star's release - and `us.throw_band`, the star's band from our feet
at the attack key, which the brain is offered shots by: THROW_BAND, with its lip up a slope `us.throw_lip`: THROW_LIP), the swing by the rule, each skill's MP, time and cooldown. `add_profile(active=)` calculates them for the buffs running;
`Buffs` keeps that list from the `cast` events and each buff's Skill.img time, so a buff's start and its end are
`fact` events for every value that moved. What the footage shows beside a calculated value is track/measure.py's
(`us.walk_seen` ...): over 3 % apart is a log line naming the fact (the profile lacks an item or a buff), no new
value. Two numbers of the jump are measured ones, the rule's kept beside them: the gravity and the take-off speed a
Jump point (PLAN-motor "What was measured" part 7: 1,624 jumps fitted on five captures).
"""
import dataclasses
from dataclasses import dataclass

from ..config import Config, Nav

MOB_SPEED_X = 2.0       # Classic World's mobs move at this many times the v83 rule's top speed: measured on 8 kinds
                        # (tools/perc/track/proto_feet.py: the seven walkers 1.97-1.99 x at the median; PLAN-tracker
                        # measurement 4), checked live by track/measure.MobSpeed. THE one place it lives.
MOB_SPEED_SOURCE = "measured: PLAN-tracker measurement 4 (proto_feet.py, 8 kinds, 1.97-1.99 x the rule)"
V83 = "v83 (docs/game_rules.md)"
# The character's motion by the rule (PLAN-motor E7; docs/game_rules.md A1, A3). THE one place these live.
WALK_PX_S = 1.25        # px/s a point of (Speed + 20): 125 x (Speed + 20) / 100 - meowdb; measured 150.7 / 162.7 px/s
CLIMB_PX_S = 1.0        # px/s a point of (Speed + 20): no source has a rule; measured 120.1 / 129.7 px/s
JUMP_PX_S = 5.485       # px/s of take-off speed a Jump point - MEASURED (the rule: 5.55)
JUMP_PX_S_RULE = 5.55
GRAVITY = 1947.0        # px/s^2 - MEASURED (the rule, Physics.img gravityAcc: 2000). The air time and the apex of
                        # 1,624 fitted jumps both agree with 1,947 and 5.485 x Jump
PART7 = "PLAN-motor part 7 (amend_move_q1.py: 1,624 jumps fitted on five captures)"
THROW_PX = 200.0        # a throw's reach with no skill: Lucky Seven's "within 200 range" (Skill.img; game_rules F2)
THROW_DY = (-75.0, 110.0)   # the mob's feet from ours AT THE CAST'S MOMENT, px (- = above): PLAN-utility measurement 7
# THE STAR'S BAND (`us.throw_band`): which mobs a throw can reach, from our x and our feet where the game takes the
# attack key, standing or in the air. It begins THROW_BAND[0] px in front of our x and ends at the reach; its centre
# line is [1] px above our feet; its half height is [2] px at its start + [3] px a px forward. A mob is inside when
# its body box overlaps it. The numbers are meowdb's (the Lucky Seven page's target search, docs/meowdb.md 5b: 65 px
# ahead, 28 px above the feet, 1 px wider up and down per 4 px forward, 96 px at 400 - so 12.25 px at 65), graded on
# our casts (PLAN-utility "2b-0, measured": it explains 66 of the recording's 74 dry casts where the rectangle
# explains 18, and keeps 112 of 120 hits; a free fit graded no better; approved by the user 2026-12-13). The brain
# is offered shots by it; `us.throw_box`, the rectangle at the star's release, stays the tracker's (track/events.py).
THROW_BAND = (65.0, 28.0, 12.25, 0.25)
THROW_BAND_SOURCE = ("meowdb's target search (docs/meowdb.md 5b), graded on our casts: PLAN-utility 2b-0 "
                     "(tools/brain/star_*.py; the recording 20261213_101643_2#0, the five captures' pairs, the bot's runs)")
# THE LIP (`us.throw_lip`), beside the band: a mob whose floor is more than THROW_LIP[2] px higher than ours is not hit
# when the line from THROW_LIP[0] px above our feet to its body's middle passes less than 3 px above the ground of our
# floor's chain (theta THROW_LIP[1]: + = under it) - a throw up a slope past its edge. Refit on the `star-shape`
# capture (20261218_001422_1#0), PLAN-damage D-5: the threshold -3 is the first value of a plateau (-3..+2) that part
# A's fitted half cannot split, resting on 4 dry casts at 2 mobs; the user's word, 2026-12-20 ("build the lip at -3").
# On the capture it explains 6 of the 7 dry casts up the slope and loses 1 of its 117 hits; on the bot's runs 28 of
# their 50 dry casts up a slope, no hit lost. The line is sampled every 2 px, as measured (Situation.lip).
THROW_LIP = (28.0, -3.0, 4.0)
THROW_LIP_SOURCE = ("the rule found on the bot's casts (PLAN-damage measurement 7), refit on the `star-shape` capture "
                    "20261218_001422_1#0: PLAN-damage D-5 (tools/brain/damage_d5_parts.py), -3 on the user's word "
                    "2026-12-20")
# THE PUNCH ZONE: a claw cast from the ground punches (no MP, no star) when a mob's CENTRE is this close in front of
# our x - and up to PUNCH_BACK_PX behind it, the mob's body over ours. MEASURED (PLAN-utility "2b-1, measured": the
# capture 20261213_101643_2#0, 53 casts from the ground, tools/brain/close_*.py; approved by the user 2026-12-13):
# punches reach a centre of 87 px in front (the nearest throw that hit: 74 - both happen between) and 11 px behind.
PUNCH_PX = 87.0
PUNCH_BACK_PX = 11.0
PUNCH_PX_RULE = 65.0    # ... what it replaced (the user, 2026-11-28; meowdb), kept beside it
PUNCH_SOURCE = "measured: PLAN-utility 2b-1 (close_tables.py Q2: 53 ground casts of 20261213_101643_2#0)"
MOTION = ("us.walk_speed", "us.climb_speed", "us.jump_speed", "us.air_s", "us.apex_px", "us.hop_px")
NAV_FACTS = {"us.walk_speed": "walk_speed", "us.jump_speed": "jump_speed", "us.jump_height": "jump_height",
             "us.jump_vx": "jump_vx", "us.jump_reach": "jump_reach", "us.climb_speed": "climb_speed",
             "us.rope_grab": "rope_grab", "us.grab_body": "grab_body", "us.rope_leap": "rope_leap",
             "us.leap_drop": "leap_drop", "us.leap_land": "leap_land", "game.gravity": "gravity"}


@dataclass
class Fact:
    name: str
    value: object
    unit: str = ""
    source: str = ""
    since: float | None = None          # the time (the frame's t) it got this value; None: from the start
    rule: object = None                 # the rule's number, kept beside a measured value
    rule_source: str = ""
    n: int | None = None                # a measured value: on how many cases


class Facts:
    def __init__(self):
        self._f: dict[str, Fact] = {}
        self._events: list = []
        self._watch: list = []
        self.changes = 0                    # counts every new fact and every changed value: what is read on each look is kept by it

    # ------------------------------------------------------------------ reading
    def __contains__(self, name) -> bool:
        return name in self._f

    def __getitem__(self, name):
        return self._f[name].value

    def get(self, name, default=None):
        f = self._f.get(name)
        return default if f is None else f.value

    def fact(self, name) -> Fact:
        return self._f[name]

    def names(self, prefix: str = "") -> list:
        return [n for n in self._f if n.startswith(prefix)]

    def table(self) -> list:
        """Every fact as a row: name, value, unit, source, since, rule, rule_source, n."""
        return [dataclasses.asdict(f) for f in self._f.values()]

    # ------------------------------------------------------------------ writing
    def put(self, name, value, unit: str = "", source: str = "", t: float | None = None, rule=None,
            rule_source: str = "", n: int | None = None) -> bool:
        """Define a fact or give it a new value. A changed value of a fact that was there is a `fact` event and
        wakes what was built from it; -> whether the value changed. A source is required."""
        if not source:
            raise ValueError(f"the fact {name!r} has no source")
        old = self._f.get(name)
        if old is None:
            self.changes += 1
            self._f[name] = Fact(name, value, unit, source, t, rule, rule_source, n)
            return False
        if rule is None:
            rule, rule_source = old.rule, old.rule_source
        changed = old.value != value
        self._f[name] = Fact(name, value, unit or old.unit, source, t if changed else old.since, rule, rule_source, n)
        if changed:
            self.changes += 1
            self._events.append({"ev": "fact", "t": t, "name": name, "old": old.value, "new": value,
                                 "source": source})
            for names, fn in self._watch:
                if name in names:
                    fn(name, old.value, value)
        return changed

    def measured(self, name, value, source: str, t: float | None = None, n: int | None = None,
                 unit: str = "") -> bool:
        """A value measured live. The value it replaces, when that one was not itself measured, is kept as the
        rule's number beside it."""
        old = self._f.get(name)
        if old is not None and old.rule is None and not old.source.startswith("measured"):
            return self.put(name, value, unit, source, t, old.value, old.source, n)
        return self.put(name, value, unit, source, t, n=n)

    def watch(self, names, fn) -> None:
        """`fn(name, old, new)` whenever one of `names` changes (what is built from them rebuilds itself)."""
        self._watch.append((frozenset(names), fn))

    def drain(self) -> list:
        """The `fact` events since the last call."""
        ev, self._events = self._events, []
        return ev


# ---------------------------------------------------------------------- builders
def base(cfg: Config | None = None) -> Facts:
    """Ours, the game's and the tracker's measured rules, from config (each with where config got it)."""
    from ..brain import moves
    from ..nav import sim
    cfg = cfg or Config()
    nav, tr = cfg.nav, cfg.track
    f = Facts()
    fitted = "config.Nav: fitted on runs/jump/20261101_234718_2 (the user jumping around Perion)"
    f.put("game.gravity", GRAVITY, "px/s^2", "measured: " + PART7, rule=nav.gravity,
          rule_source="Physics.img gravityAcc (config.Nav)")
    put_motion(f, 100, 100, "no profile yet: Speed 100, Jump 100")
    f.put("us.jump_height", nav.jump_height, "px", fitted)
    f.put("us.jump_vx", nav.jump_vx, "px/s", fitted)
    f.put("us.jump_reach", nav.jump_reach, "px", fitted)
    for name in ("rope_grab", "grab_body", "rope_leap", "leap_drop", "leap_land"):
        f.put(f"us.{name}", getattr(nav, name), "px", "config.Nav: seen on the Perion ropes (stays config until the "
                                                      "brain rework)")
    f.put("us.throw_px", None, "px", "no profile yet")
    f.put("us.throw_box", None, "px", "no profile yet")
    f.put("us.throw_band", None, "px", "no profile yet")
    f.put("us.throw_lip", None, "px", "no profile yet")
    f.put("game.punch_px", PUNCH_PX, "px", PUNCH_SOURCE, rule=PUNCH_PX_RULE,
          rule_source="the user, 2026-11-28; meowdb")
    f.put("game.punch_back_px", PUNCH_BACK_PX, "px", PUNCH_SOURCE)
    ev = cfg.events                                     # the path's two lags: the run's own (track/measure.py)
    start = "config.Events: the start value, until the run has 5 cases (track/measure.py)"
    f.put("us.takeoff_lag_s", ev.takeoff_lag_s, "s", start)
    f.put("us.cast_lag_s", ev.cast_lag_s, "s", start)
    f.put("game.fall_cap", sim.FALL_SPEED, "px/s", "Physics.img fallSpeed (nav/sim.py)")
    f.put("game.drag", moves.DRAG, "px/s^2", "Physics.img walkDrag (brain/moves.py)")
    f.put("game.walk_force", sim.WALK_FORCE, "px/s^2", "Physics.img walkForce (nav/sim.py): a walk key down pushes "
          "us up to the walk speed")
    f.put("game.walk_start_s", 0.04, "s", "measured: PLAN-damage 5 (a hop's speed at the take-off = the walk force x (the "
          "walk key's lead before the jump key - this), on every character; tools/brain/damage_hop.py)")
    f.put("game.jump_kick", 0.8, "x the walk speed", "RU's rule (docs/game_rules.md, the jump): a walk key held as we jump "
          "adds this share of the walk speed to the ground speed then, capped at the walk speed; no air control after it "
          "(the user's 1,215 jumps: -0.4 px/s from the air's first half to its second)")
    f.put("game.kick_s", 0.0225, "s", "measured: PLAN-damage D-6 (the jump's moment after the jump key: the walk key down "
          "then, the other one up, gives the kick; the user's 495 standing jumps, leave-one-capture-out 0.0225-0.025; "
          "tools/brain/damage_d6_hop.py)")
    f.put("mob.speed_x", MOB_SPEED_X, "x the files' speed", MOB_SPEED_SOURCE, rule=1.0,
          rule_source=V83 + " C1: (speed + 100) x 0.625 px/s; a flyer (flySpeed + 100) x 1.25")
    f.put("mob.knock_v", tr.knock_v, "px/s", "config.Track: the frame-to-frame bound of any mob, x mob.speed_x")
    f.put("mob.knockback", 19.0, "px", "measured: PLAN-tracker measurement 6 (19 px after 0.3 s)", rule=27.0,
          rule_source=V83 + " D1")
    f.put("mob.hit_pose_s", 0.55, "s", "measured: PLAN-tracker measurement 6 (the file's hit1 length)", rule=0.248,
          rule_source="v83 HeavenClient")
    f.put("mob.hop_speed", 555.0, "px/s", "measured: PLAN-tracker question 3 (a mob's hop takes off like ours)",
          rule=625.0, rule_source=V83)
    f.put("mob.fade_in_s", tr.spawn_fade_s, "s", "measured: PLAN-tracker step 3b try 2 (13 captures, p90; config."
          "Track.spawn_fade_s)", rule=0.32, rule_source=V83 + " E3")
    f.put("drop.life_s", tr.drop_life_s, "s", "the user, 2026-11-21: 2 min + the server's 10 s rounds (config.Track; "
          "docs/game_rules.md, PLAN-loot.md)")
    f.put("drop.bob_period_s", tr.bob_t, "s", "measured: PLAN-tracker measurement 5 (147 drops fitted; PLAN-loot.md)")
    f.put("drop.bob_amp_px", 5.0, "px", "measured: PLAN-tracker measurement 5 (a cosine of 5 px)")
    return f


def motion(speed: float, jump: float) -> dict:
    """What follows from the two stats by the rule (PLAN-motor E7's first table): {fact name: value} - the walk and
    the climb in px/s, the jump's take-off speed, its air time and apex on level ground, and `us.hop_px`: how far a
    jump with a walk key held to its landing goes (sideways in the air = the walk speed)."""
    walk = WALK_PX_S * (speed + 20)
    v0 = JUMP_PX_S * jump
    air = 2 * v0 / GRAVITY
    return {"us.walk_speed": round(walk, 1), "us.climb_speed": round(CLIMB_PX_S * (speed + 20), 1),
            "us.jump_speed": round(v0, 1), "us.air_s": round(air, 4), "us.apex_px": round(v0 * v0 / (2 * GRAVITY), 1),
            "us.hop_px": round(walk * air, 1)}


def put_motion(f: Facts, speed, jump, why: str, t: float | None = None) -> None:
    """`motion()` into the registry; `why`: where the two stats came from."""
    m = motion(speed, jump)
    at = f"Speed {speed}, Jump {jump} ({why})"
    f.put("us.walk_speed", m["us.walk_speed"], "px/s", f"calculated: 125 x (Speed + 20) / 100 at {at}", t,
          rule=m["us.walk_speed"], rule_source="meowdb: 150 px/s at Speed 100, +1.25 a point (docs/game_rules.md A1)")
    f.put("us.climb_speed", m["us.climb_speed"], "px/s", f"calculated: Speed + 20 at {at}; no source has a rule - "
          f"measured 120.1 / 129.7 px/s at Speed 100 / 110, {PART7}", t)
    f.put("us.jump_speed", m["us.jump_speed"], "px/s", f"calculated: {JUMP_PX_S} x Jump (measured: {PART7}) at {at}", t,
          rule=round(JUMP_PX_S_RULE * jump, 1), rule_source=f"{JUMP_PX_S_RULE} x Jump: Physics.img jumpSpeed "
          "(docs/game_rules.md A3)")
    f.put("us.air_s", m["us.air_s"], "s", "calculated: 2 x us.jump_speed / game.gravity (a jump landing at its "
          f"take-off height) at {at}", t)
    f.put("us.apex_px", m["us.apex_px"], "px", f"calculated: us.jump_speed^2 / (2 x game.gravity) at {at}", t)
    f.put("us.hop_px", m["us.hop_px"], "px", "calculated: us.walk_speed x us.air_s (a jump with a walk key held to "
          f"its landing) at {at}", t)


def throw(prof, skills: dict) -> tuple:
    """(the reach R of a throw in px or None, [(skill, level, its range)], [skills whose level is not known]): a
    weapon that throws or shoots (gamedata.RANGED) reaches THROW_PX + the `range` of every passive of the profile
    that has one at its level (Keen Eyes: +100 at 6, +200 at 15). None: the weapon swings."""
    from ..gamedata import RANGED
    if prof.weapon_class not in RANGED:
        return None, [], []
    r, parts, unknown = THROW_PX, [], []
    for s in prof.skills:
        d = prof.skill_data(s.name, skills) if s.use == "passive" else None
        if d is None or not any("range" in lv for lv in d["levels"].values()):
            continue
        if s.level is None:
            unknown.append(s.name)
            continue
        v = (d["levels"].get(str(s.level)) or {}).get("range")
        if v:
            r += float(v)
            parts.append((s.name, s.level, int(v)))
    return r, parts, unknown


def _attacks(root) -> dict:
    import json
    from ..gamedata import ROOT
    p = (root or ROOT) / "attacks.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def swing_rule(attacks: dict, weapon: str, attack_speed: int) -> float | None:
    """The rule's swing length in s for a weapon type at a tier: the longest plain stance's ms x (10 + attackSpeed) /
    16 (brain/reach.py swing_s); None for a type attacks.json does not have."""
    from ..brain.reach import Reach
    if weapon not in (attacks.get("weapons") or {}):
        return None
    return round(Reach(weapon, attacks=attacks, attack_speed=attack_speed).swing_s, 4)


def swing_min_rule(attacks: dict, weapon: str, attack_speed: int) -> float:
    """The rule's SHORTEST swing stance of a weapon type (a polearm's stab: 750 ms x 18 / 16 = 0.844 s)."""
    from ..brain.reach import plain_stances
    ms = attacks.get("stance_ms") or {}
    return round(min(ms.get(st, 800) for st in plain_stances(attacks, weapon)) * (10 + attack_speed) / 16 / 1000, 4)


def stance_rule(attacks: dict, weapon: str, tier: int) -> dict:
    """{stance: [ms frame-exact, ms rounded up to 30]} of a weapon type's plain stances at a tier (brain/reach.py
    stance_ms: the rule per frame, docs/game_rules.md F1)."""
    from ..brain.reach import plain_stances, stance_ms
    fr = attacks.get("stance_frames") or {}
    return {st: [stance_ms(fr[st], tier), stance_ms(fr[st], tier, rounded=True)]
            for st in plain_stances(attacks, weapon) if st in fr}


def add_profile(f: Facts, prof, skills: dict | None = None, attacks: dict | None = None, t: float | None = None,
                root=None, active: tuple = ()) -> list:
    """The character's facts from its profile (neuro/profile.py) and the client files; called again with a
    re-read profile, every changed value is a `fact` event. `active`: the buffs running now (their names).
    -> the skills the profile names that the files lack."""
    from ..gamedata import load_skills
    from ..brain.reach import stance_ms
    skills = load_skills(root) if skills is None else skills
    attacks = _attacks(root) if attacks is None else attacks
    src = f"profile {prof.path.name if prof.path else prof.name}"
    again = "profile.name" in f                         # a re-read: what is new or gone is an event too
    was = set(f.names("profile.")) | set(f.names("key."))
    now = dict(prof.flat())
    now.update({f"key.{k}": f"{what}:{name if name is not None else '?'}" for k, (what, name) in prof.key_map().items()})
    now.update({f"key.role.{role}": k for role, k in prof.roles().items()})
    for name, v in now.items():
        if again and name not in f:
            f.put(name, None, "", src, t)
        f.put(name, v, "", src, t)
    for name in was - set(now):
        f.put(name, None, "", src + ": no longer in the file", t)
    from ..gamedata import RANGED
    wsrc = f"assets/mcw/weapons.json {prof.weapon_id} (found by its name, String/Eqp.img)"
    f.put("us.weapon", prof.weapon, "", src, t)
    f.put("us.weapon_id", prof.weapon_id, "the client's item id", wsrc, t)
    f.put("us.weapon_class", prof.weapon_class, "", wsrc + "; the class = id // 10000 (v83's Weapon.h)", t)
    f.put("us.weapon_type", prof.weapon_type, "attacks.json weapon type", wsrc + " afterImage", t)
    aspd, boost, unknown = prof.attack_speed_now(skills, active)
    f.put("us.attack_speed", aspd, "attackSpeed tier", wsrc + f" attackSpeed {prof.attack_speed}"
          + "".join(f" + {n} lv {lv} ({x:+d}, Skill.img)" for n, lv, x in boost)
          + (f"; not added, level unknown: {', '.join(unknown)}" if unknown else ""), t)
    typed = prof.weapon_type in (attacks.get("weapons") or {})
    ranged = prof.weapon_class in RANGED
    f.put("us.reach", f"attacks.json weapons.{prof.weapon_type}" if typed and not ranged else None,
          "boxes per stance", "assets/mcw/attacks.json (Afterimage), read by brain/reach.py" if not ranged else
          f"a {prof.weapon_class} throws or shoots: its reach is the skill's, not a swing box", t)
    swing = swing_rule(attacks, prof.weapon_type, aspd) if typed else None
    f.put("us.job", prof.job, "the client's job id", src, t)
    if "us.level" not in f:
        f.put("us.level", None, "", "not read: perception's FrameFacts has no level (the HUD shows it)", t)
    for i in prof.items:                                # what each item gives: measured (track/measure.py)
        if f"item.{i.key}.gives" not in f:
            f.put(f"item.{i.key}.gives", None, "points", "not measured yet (track/measure.py: the HUD step after "
                                                         "the key)", t)
    f.put("us.swing_min_s", swing_min_rule(attacks, prof.weapon_type, aspd) if typed else None, "s",
          "the rule, the weapon's shortest stance: stance ms x (10 + attackSpeed) / 16 (brain/reach.py)", t)
    f.put("us.swing_s", swing, "s", "the rule: the longest stance's ms x (10 + attackSpeed) / 16 (brain/reach.py; "
          "game_rules.md F1; not measured live - PLAN-tracker step 6b)", t)
    f.put("us.stance_ms", stance_rule(attacks, prof.weapon_type, aspd) if typed else None,
          "ms [frame-exact, rounded up to 30]", "the rule per frame at us.attack_speed (brain/reach.py stance_ms; "
          "attacks.json stance_frames)", t)
    missing = prof.missing(skills)
    for s in prof.skills:
        d = prof.skill_data(s.name, skills)
        p = f"skill.{s.name}"
        f.put(p + ".id", None if d is None else d["id"], "", "assets/mcw/skills.json" if d else
              "NOT in assets/mcw/skills.json", t)
        row = None if d is None or s.level is None else d["levels"].get(str(s.level))
        f.put(p + ".numbers", None if row is None else {**(d.get("common") or {}), **row}, "as the client names them",
              f"assets/mcw/skills.json, level {s.level}" if row is not None else
              ("the level is not known" if d is not None else "NOT in assets/mcw/skills.json"), t)
        if s.key:                                       # a cast's MP, a buff's length and cooldown (E7's first table)
            how = f"assets/mcw/skills.json, level {s.level}" if row is not None else "the level is not known"
            row = row or {}
            f.put(p + ".mp", row.get("mpCon"), "MP a cast", how, t)
            f.put(p + ".hp", row.get("hpCon"), "HP a cast", how, t)
            own = [a for a in (d or {}).get("action") or () if a in (attacks.get("action_frames") or {})]
            f.put(p + ".action_s", max(stance_ms(attacks["action_frames"][a], prof.attack_speed) for a in own) / 1000
                  if own and prof.attack_speed is not None else None, "s",
                  "the rule on the skill's own body action (Skill.img `action`) at the weapon's own attack speed: no Booster "
                  "speeds it (docs/game_rules.md F1; PLAN-tracker step 5b)", t)
            f.put(p + ".time_s", row.get("time"), "s", how, t)
            f.put(p + ".cooldown_s", row.get("cooltime"), "s", how, t)
    from ..profile import JUMP_CAP, SPEED_CAP
    now = {}
    for name, fn, base_v, cap in (("us.speed", prof.speed_now, prof.speed, SPEED_CAP),
                                  ("us.jump", prof.jump_now, prof.jump, JUMP_CAP)):
        v, parts, unknown = fn(skills, active)
        now[name] = v
        over = base_v + sum(b for _, _, b in parts) > cap
        f.put(name, v, "the game's stat", src + f": the base {base_v}"
              + "".join(f" + {n} lv {lv} ({b:+d})" for n, lv, b in parts)
              + (f", held to the cap {cap} (docs/game_rules.md A1, A3)" if over else "")
              + (f"; not added, level unknown: {', '.join(unknown)}" if unknown else ""), t)
    put_motion(f, now["us.speed"], now["us.jump"], src + (f", running: {', '.join(active)}" if active else ""), t)
    reach, parts, unknown = throw(prof, skills)
    how = (f"calculated: {THROW_PX:.0f} (a throw, Skill.img; docs/game_rules.md F2)"
           + "".join(f" + {n} lv {lv} (+{b})" for n, lv, b in parts)
           + (f"; not added, level unknown: {', '.join(unknown)}" if unknown else "")) if reach is not None else \
        f"a {prof.weapon_class} throws nothing"
    f.put("us.throw_px", reach, "px", how, t)
    f.put("us.throw_box", None if reach is None else [0.0, reach, *THROW_DY], "px: the mob's body box inside lo..hi "
          "in front, its feet dy lo..hi from ours at the cast's moment (- = above)",
          how + "; up and down measured: PLAN-utility measurement 7 (in a jump our feet are up)", t)
    x0, up, half, widen = THROW_BAND
    f.put("us.throw_band", None if reach is None else [x0, reach, up, half, widen], "px: the mob's body box "
          "overlapping the band that begins [0] in front of our x and ends at [1] (the reach), its centre line [2] "
          "above our feet, its half height [3] at its start + [4] a px forward - from our x and feet where the game "
          "takes the attack key", f"{THROW_BAND_SOURCE}; its end, the reach, {how}", t)
    f.put("us.throw_lip", None if reach is None else list(THROW_LIP), "px: a mob whose floor is more than [2] higher "
          "than ours is not hit when the line from [0] above our feet to its body's middle runs deeper than [1] under "
          "the ground of our floor (+ = under it; -3: less than 3 above it)", THROW_LIP_SOURCE, t)
    buffs =tuple(s.name for s in prof.skills if s.name in active and s.use == "buff")
    if "us.buffs" not in f:
        f.put("us.buffs", (), "the buffs running", "track/facts.Buffs: the `cast` events + each buff's Skill.img time", t)
    f.put("us.buffs", buffs, "the buffs running", "track/facts.Buffs: the `cast` events + each buff's Skill.img time", t)
    return missing


class Buffs:
    """The buffs running now, and the facts that follow from them (PLAN-motor E7, step M1b): a `cast` event of one of
    the profile's buffs (`on_cast`) runs for its Skill.img `time` at the profile's level; `update(t)` on every frame
    ends the ones that ran out. Whenever the list changes the character's facts are calculated again
    (`add_profile(active=)`): Speed, Jump, the attack speed and what follows from them move as `fact` events. A buff
    cast again while it runs only moves its end. A buff whose level is not known has no length here: it is named in
    `unknown` and adds nothing. What was cast before we looked is not known either: track/measure.py's 3 % line
    names the fact that shows it."""

    def __init__(self, facts: Facts, prof, skills: dict | None = None, attacks: dict | None = None, root=None):
        from ..gamedata import load_skills
        self.facts, self.prof, self.root = facts, prof, root
        self.skills = load_skills(root) if skills is None else skills
        self.attacks = _attacks(root) if attacks is None else attacks
        self.until = {}                                 # buff name -> the time it runs out
        self.hide = None                                # the `hide` skill that runs (its icon shows: `hidden`)
        self.unknown = []                               # buffs cast whose length is not known

    @property
    def active(self) -> tuple:
        return tuple(s.name for s in self.prof.skills if s.name in self.until or s.name == self.hide)

    def hidden(self, on: bool, t: float) -> None:
        """Dark Sight's icon is shown, or not (perception/icons.py): it has no length, so its picture is its state. Its Speed counts while it runs."""
        name = next((s.name for s in self.prof.skills if s.use == "hide"), None) if on else None
        if name != self.hide:
            self.hide = name
            self._apply(t)

    def _apply(self, t):
        add_profile(self.facts, self.prof, self.skills, self.attacks, t, self.root, self.active)

    def on_cast(self, t: float, skill: str, now: float | None = None) -> None:
        """A cast of `skill` whose key-down was at t (events.py's `cast`), known at `now` (its MP step's frame)."""
        s = self.prof.skill(skill)
        if s is None or s.use != "buff":
            return
        dur = self.prof.buff_time(skill, self.skills)
        if dur is None:
            if skill not in self.unknown:
                self.unknown.append(skill)
            return
        new = skill not in self.until
        self.until[skill] = t + dur
        if new:
            self._apply(t if now is None else now)

    def update(self, t: float) -> None:
        over = [n for n, u in self.until.items() if t >= u]
        if over:
            for n in over:
                del self.until[n]
            self._apply(t)

    def set_profile(self, prof, t: float | None = None) -> None:
        """The profile's file read again: its facts with the buffs that still run."""
        self.prof = prof
        self.until = {n: u for n, u in self.until.items() if prof.buff_time(n, self.skills) is not None}
        self._apply(t)


def add_map(f: Facts, m: dict, t: float | None = None) -> None:
    """The map's fixed facts (`m`: track/graph.map_facts of its map.json, kept by the Graph as `map_facts` - the
    graph itself is the map in the model: nodes, floors, edges)."""
    src = f"assets/mcw/maps/{m['id']}/map.json"
    f.put("map.id", m["id"], "", src, t)
    f.put("map.name", m["name"], "", src, t)
    f.put("map.bounds", m["bounds"], "map px", src + " vrBounds", t)
    f.put("map.spawn_points", m["spawn_points"], "points", src + " mobs, the hidden ones left out (track/spawns.py)", t)
    f.put("map.portals", m["portals"], "portals", src, t)
    f.put("map.town", m["town"], "", src + " isTown", t)
    f.put("map.cloud", m["cloud"], "", src + " info.cloud", t)


def add_kind(f: Facts, k, info: dict, t: float | None = None) -> None:
    """One mob kind's facts (track/kinds.py calls it for every kind it builds)."""
    inf, fr = info.get("info") or {}, info.get("frames") or {}
    src = f"assets/mcw/mobs/{k.id}/mob.json"
    p = f"mob.{k.id}"
    f.put(p + ".name", k.name, "", src, t)
    f.put(p + ".speed", k.v, "px/s", f"{src} x mob.speed_x ({f['mob.speed_x']})", t, rule=k.v_file,
          rule_source=f"{src} info.{'flySpeed' if k.fly else 'speed'} by the v83 rule")
    f.put(p + ".jump", k.jump, "", src + " (a jump animation)", t)
    f.put(p + ".fly", k.fly, "", src + " (a fly animation)", t)
    for name, key in (("hp", "maxHP"), ("level", "level"), ("exp", "exp"), ("touch_damage", "PADamage"),
                      ("knockback_at", "pushed")):
        f.put(f"{p}.{name}", inf.get(key), "", f"{src} info.{key}", t)
    f.put(p + ".body_box", [*k.lt, *k.rb], "px around the feet", src + " lt / rb of the first stand frame", t)
    add_bodies(f, k.id, info, t)
    f.put(p + ".anim_s", {a: round(sum(int(x.get("delay") or 100) for x in v) / 1000, 3)
                          for a, v in fr.items() if isinstance(v, list)}, "s per animation", src + " delays", t)
    f.put(p + ".die_s", k.die_s, "s", src + " die1's delays", t)
    f.put(p + ".alike", sum(len(v) for v in k.alike.values()), "pose pairs",
          "computed from the kind's pictures (track/kinds.py: one picture, two feet points)", t)


def add_bodies(f: Facts, kind: int, info: dict, t: float | None = None) -> None:
    """How far one mob kind's body reaches while it lives on the ground: [half width, px over its feet, px of air under it], the union
    of both facings over its frames - walking and standing (a flying kind: flying), and in its hop (None: it does not hop). What a safe
    resting place is judged by (brain/utility/safe.py)."""
    src, p, fr = f"assets/mcw/mobs/{kind}/mob.json lt / rb, the union of the ", f"mob.{kind}", info.get("frames") or {}

    def box(*anims):
        b = [(v["lt"], v["rb"]) for a in anims for v in fr.get(a) or () if v.get("lt") and v.get("rb")]
        return [max(max(-a[0], c[0]) for a, c in b), max(-a[1] for a, _ in b), min(-c[1] for _, c in b)] if b else None
    f.put(p + ".walks", bool(fr.get("move")), "", f"assets/mcw/mobs/{kind}/mob.json (a move animation)", t)
    f.put(p + ".walk_box", box("stand", "move") or box("fly"), "px around the feet", src + "stand and move frames (fly without them)", t)
    f.put(p + ".hop_box", box("jump"), "px around the feet", src + "jump frames", t)


def hud(f: Facts, hp, mp, t: float | None = None) -> None:
    """HP / MP max as the HUD shows them: a level-up is a `fact` event. `hp`, `mp`: the Perceiver's accepted
    [cur, max] (hp_pair / mp_pair: a new max only when read twice in a row), never one frame's raw reading - one
    misread would make two false events."""
    for name, v in (("us.hp_max", hp), ("us.mp_max", mp)):
        if v is not None and f.get(name) != v[1]:
            f.put(name, v[1], "points", "the HUD", t)


def nav_of(f: Facts, nav: Nav | None = None) -> Nav:
    """config.Nav with the registry's values in it: what the graph's edges are built from."""
    return dataclasses.replace(nav or Nav(), **{field: f[name] for name, field in NAV_FACTS.items() if name in f})


def bind_graph(f: Facts, graph, nav: Nav | None = None) -> None:
    """The graph's edges and seconds table follow the registry: a changed walk / jump / climb value rebuilds them
    on the graph's worker thread (track/graph.Graph.rebuild: the frame is not blocked, the newest request wins)."""
    def on_change(name, old, new):
        graph.rebuild(nav_of(f, nav))
    f.watch(NAV_FACTS, on_change)
