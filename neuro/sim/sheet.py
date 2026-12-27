"""A CHARACTER'S NUMBERS: the profile, the menu's changes and the buffs that run -> what the world plays with. Star throwers only: any other profile is refused with the reason.

    s = Sheet("Neuralz", {"level": 20})
    s.now(("Haste",))            -> Now: speeds, swing, the star's band ... with these buffs running (by the registry, track/facts.py)
    s.blows(kind, star, r)       -> the two stars of a cast at a mob of that kind: ((its number or None = MISS, critical), ...), drawn from the random.Random r
    s.punch(kind, r)             -> the one blow of a cast at a mob too close to throw at
    s.touch(kind, r)             -> what a touch of that kind costs us; None: MISS
    s.buffs, s.hide              his buffs by name; Dark Sight's (name, numbers), or None
    s.hp, s.mp, s.potions        our most, and what each potion key's item gives
    s.pet                        what his pet drinks by itself: {"hp": Fed, "mp": Fed}; {}: none is out
    s.marks                      what the game would not allow, or what the file does not know, in words

EVERYTHING IS CALCULATED (PLAN-simulator step 4) by rules.py's formulas from the profile's level, points, gear, stars and skill levels, the client's numbers for them
(assets/mcw/equips.json, skills.json) and for the mobs (mob.json). Nothing of a character is kept here or in a data file.

THE CHANGES (settings.Character.changes), each on a copy of the profile: {"level": 20, "points": {"str", "dex", "int", "luk"}, "weapon": a name, "gear": {"worn": [...], "weapon":
{"incWAT": 15}}, "stars": [a name or [a name, how many], ...] in the order they are thrown, "skills": {a name: its level}, "potions": {"hp": a name or [a name, how many], "mp": ...,
"mp:2": ...}, "pet": {"hp": [a potion, under how many %] or [a potion, %, how many], "mp": ...} or False: no pet}; the inner words are the profile's own (neuro/profile.py). A level changed without points moves them by the user's rule (rules.points)."""
import dataclasses
import difflib
import functools
import json
import math
import random
from pathlib import Path
from typing import NamedTuple

from .. import profile
from ..config import Config
from ..gamedata import ROOT, load_equips, load_skills
from ..track import facts as F
from . import rules as R

DATA = Path(__file__).resolve().parent / "data"
POTIONS = 200                           # of each kind in the bag at the start, unless the settings say another number
CHANGES = ("level", "points", "weapon", "gear", "stars", "skills", "potions", "pet")
LEVELS = R.FIRST_JOB, 100
THIEFS = 8                              # an equip's reqJob: a bit a class
SEVERAL = ("Ring", "Accessory")         # the slots that hold more than one


class Refused(ValueError):
    """The simulator cannot play this character."""


class Now(NamedTuple):
    """What changes with the buffs."""
    walk: float                         # px/s
    climb: float
    jump: float
    gravity: float                      # px/s^2
    swing: float                        # s
    band: tuple                         # rules.in_band
    lip: tuple | None                   # (our hand over our feet, how deep under the ground the line may run, how much higher the mob's floor is at least)


class Buff(NamedTuple):
    mp: int
    hp: int
    action_s: float                     # how long it holds the body (one with no action of its own: the swing's time, as the brain and the Motor take it; not measured)
    time_s: float
    cooldown_s: float                   # from its key; 0: none
    heals: int = 0                      # HP every rules.RECOVERY_S while it runs


class Star(NamedTuple):
    """A stack of throwing stars."""
    name: str
    id: int
    attack: int                         # all the weapon attack worn with it in the hand
    many: int | None                    # None: it never ends (nobody has said how many he carries)


class Potion(NamedTuple):
    name: str
    hp: int
    mp: int
    many: int


class Fed(NamedTuple):
    """What the pet gives him."""
    name: str
    hp: int
    mp: int
    under: float                        # ... when he has less than this share of his most
    many: int
    role: str | None                    # his own potion key with the same item: they drink from one stack


class Stats(NamedTuple):
    """The stats window, gear and passive skills in it."""
    level: int
    str: int
    dex: int
    int: int
    luk: int
    power: int                          # Attack Power (Claw Mastery's)
    defence: int
    accuracy: int
    evasion: int
    critical: float                     # its chance ...
    critical_x: float                   # ... and what it multiplies by


class Against(NamedTuple):
    """We and a kind of mob."""
    hp: int
    fixed: int                          # what every star takes from it whatever we are; 0: what we do
    lands: float                        # the share of our stars that hit
    leaves: float                       # what its defence and level leave of a star
    touch: float                        # the share of its touches that hit
    attack: float


@functools.lru_cache(None)
def _kind(kind: int) -> dict:
    return json.loads((ROOT / "mobs" / str(kind) / "mob.json").read_text(encoding="utf-8"))["info"]


@functools.lru_cache(1)
def _equips() -> dict:
    return load_equips()


@functools.lru_cache(1)
def _by_name() -> dict:
    """("worn" | "Stars" | "potions", name) -> the client's ids."""
    d, out = _equips(), {}
    for i, v in d["equips"].items():
        out.setdefault(("Stars" if v["slot"] == "Stars" else "worn", v["name"]), []).append(int(i))
    for i, v in d["potions"].items():
        out.setdefault(("potions", v["name"]), []).append(int(i))
    return out


def find(what: str, name: str) -> tuple:
    """-> (id, its numbers) of the client's equip ("worn"), star ("Stars") or potion ("potions") of that name. Several of one name with other numbers: refused."""
    ids = _by_name().get((what, name), [])
    if not ids:
        names = sorted({n for w, n in _by_name() if w == what and n})
        near = [n for n in names if str(name).lower() in n.lower()][:3] or difflib.get_close_matches(str(name), names, 3)
        raise Refused(f"{name!r}: the client has no such {dict(worn='equip', Stars='throwing star', potions='potion')[what]}" + (f" - the nearest: {', '.join(near)}" if near else ""))
    rows = [_equips()["potions" if what == "potions" else "equips"][str(i)] for i in ids]
    if any(r != rows[0] for r in rows):
        raise Refused(f"{name!r}: {len(ids)} items of the client have that name and not the same numbers ({', '.join(map(str, ids))})")
    return ids[0], rows[0]


def _counted(v) -> tuple:
    """A name, or [a name, how many]."""
    if isinstance(v, str):
        return v, None
    if isinstance(v, (list, tuple)) and len(v) == 2 and isinstance(v[0], str) and isinstance(v[1], int) and not isinstance(v[1], bool) and v[1] >= 0:
        return tuple(v)
    raise Refused(f"{v!r} is neither a name nor [a name, how many]")


def changed(p: profile.Profile, c: dict) -> profile.Profile:
    """The profile with the menu's changes, no file touched. (How many stars and potions there are, and which potions, is Sheet's.)"""
    unknown = [k for k in c if k not in CHANGES]
    if unknown:
        raise Refused(f"character.changes: no {', '.join(map(repr, unknown))} ({', '.join(CHANGES)})")
    new, where = {}, f"{p.name}'s changes"
    if "level" in c:
        if type(c["level"]) is not int or not LEVELS[0] <= c["level"] <= LEVELS[1]:
            raise Refused(f"character.changes: level = {c['level']!r}: a whole number, {LEVELS[0]} to {LEVELS[1]}")
        new["level"] = c["level"]
        if c["level"] != p.level:
            new["points"] = profile.Points(*R.points(c["level"]))
    if "points" in c:
        new["points"] = profile.points_of(c["points"], where)
    if "weapon" in c:
        i, w = profile.find_weapon(c["weapon"], where=where)
        new |= dict(weapon=c["weapon"], weapon_id=i, weapon_class=w.get("class"), weapon_type=w.get("afterImage"), attack_speed=int(w["attackSpeed"]), weapon_changed=())
    gear = c.get("gear", {})
    if set(gear) - {"worn", "weapon"}:
        raise Refused(f"character.changes: gear: {sorted(set(gear) - {'worn', 'weapon'})}: worn and weapon only")
    if "worn" in gear:
        new["gear"] = profile.worn_of(gear["worn"], where)
    if "weapon" in gear:
        new["weapon_changed"] = profile.numbers_of(gear["weapon"], where)
    if "stars" in c:
        new["stars"] = tuple(_counted(v)[0] for v in c["stars"])
    if "skills" in c:
        new["skills"] = _skills(p, c["skills"])
    return dataclasses.replace(p, **new)


def _skills(p: profile.Profile, levels: dict) -> tuple:
    data, skills, tree = load_skills(), list(p.skills), p.job_tree()
    for name, level in levels.items():
        q = next((s for s in data.values() if s.get("name") == name and s.get("job") in tree), None)
        if q is None:
            raise Refused(f"character.changes: skills: {name!r}: no skill of this job")
        if type(level) is not int or not 0 <= level <= int(q["master"]):
            raise Refused(f"character.changes: skills: {name} = {level!r}: 0 to {q['master']}")
        at = next((k for k, s in enumerate(skills) if s.name == name), None)
        if at is not None:
            skills[at] = dataclasses.replace(skills[at], level=level)
        elif q["passive"]:
            skills.append(profile.Skill(name, None, level, "passive"))
        else:
            raise Refused(f"character.changes: skills: {name} is on no key of his")
    return tuple(skills)


class Sheet:
    def __init__(self, name: str, changes: dict | None = None, buffs=(), skills: dict | None = None):
        """`changes` and `buffs` (the ones that always run): settings.Character's. `skills`: the client's skills of another day than today's (as gamedata.load_skills has them)."""
        changes = changes or {}
        self.name, self.always, self.marks = name, tuple(buffs), []
        self.base = profile.load(name)                                          # as the file has him
        try:
            self.prof = changed(self.base, changes)
        except profile.ProfileError as e:
            raise Refused(str(e)) from None
        self.cfg, self.skills = Config(), load_skills() if skills is None else skills
        p = self.prof
        unknown = [b for b in self.always if p.skill(b) is None or p.skill(b).use != "buff"]
        if unknown:
            raise Refused(f"{name}: no buff of his: {', '.join(unknown)}")
        if self._registry(()).get("us.throw_band") is None:
            raise Refused(f"{name} carries a {p.weapon_class} ({p.weapon}): only star throwers can be played, melee is not built")
        attack = next((s for s in p.skills if s.key and s.use == "single"), None)
        if attack is None:
            raise Refused(f"{name}: no single-target skill on a key: nothing to throw with")
        not_said = [w for w, v in (("level", p.level), ("points", p.points), ("gear (worn)", p.gear), ("stars", p.stars or None)) if v is None]
        if not_said:
            raise Refused(f"{name}: his {', '.join(not_said)}: not in his file (NOT FOUND); say it in the changes")
        if p.job // 100 != R.THIEF:
            raise Refused(f"{name}: job {p.job}: only a thief's HP, MP and accuracy are built")
        self.worn = self.wears(p)
        self.prof = p = self._as_fast(p)
        reg = self._registry(())
        self.attack, self.holds, self.cost = attack.name, bool(attack.hold), int(reg[f"skill.{attack.name}.mp"])
        self.reach = float(reg["us.throw_px"])                                  # px, as the bot is told it
        self.key_lag, self.mp_lag = float(reg["us.takeoff_lag_s"]), float(reg["us.cast_lag_s"])
        self.flight = tuple((self.cfg.events.flight.get(p.weapon_class) or {}).get("hit", (0.57, 0.0013)))      # rules.star_lands
        self.buffs = {}
        for s in p.skills:
            time_s = p.buff_time(s.name, self.skills) if s.use == "buff" else None
            if time_s is not None:                                              # (a level not known has no length: its key does nothing)
                q = f"skill.{s.name}"
                self.buffs[s.name] = Buff(int(reg.get(q + ".mp") or 0), int(reg.get(q + ".hp") or 0), float(reg.get(q + ".action_s") or reg["us.swing_s"]), time_s,
                                          float(reg.get(q + ".cooldown_s") or 0.0), self._heals(p, s))
        hide = next((s for s in p.skills if s.use == "hide" and s.key and (p.skill_data(s.name, self.skills) or {}).get("levels", {}).get(str(s.level))), None)
        self.hide = None if hide is None else (hide.name, Buff(int(reg.get(f"skill.{hide.name}.mp") or 0), 0, float(reg.get(f"skill.{hide.name}.action_s") or reg["us.swing_s"]), math.inf, 0.0))
        self.stats = self._stats()
        hp, mp = R.body_max(p.level, p.job)
        self.hp, self.mp = hp + self._gear("incMHP"), mp + self._gear("incMMP")
        self.stars = self._stars(changes.get("stars", p.stars))
        self.potions = self._potions(changes.get("potions", {}))
        self.pet = self._pet(changes["pet"] if "pet" in changes else None if p.pet is None else {use: [name, share] for use, name, share in p.pet.seen})
        data = p.skill_data(attack.name, self.skills)
        level = data["levels"].get(str(attack.level)) or {}
        if data["id"] not in R.THROW or not level.get("damage"):
            raise Refused(f"{name}: {attack.name} at level {attack.level}: how its damage is calculated is NOT FOUND")
        self._w, self._m = R.THROW[data["id"]]
        self._share, self.throws = level["damage"] / 100, int(level.get("bulletCount") or 1)
        self._against: dict = {}
        self._now: dict = {}

    def _heals(self, p: profile.Profile, s: profile.Skill) -> int:
        d = p.skill_data(s.name, self.skills)
        return int(d["levels"][str(s.level)].get("x") or 0) if d["id"] == R.RECOVERY else 0

    # ---- the gear -------------------------------------------------------------------------------------------------------
    def wears(self, p: profile.Profile) -> list:
        """[(name, id, its numbers)], the weapon the last."""
        out = [(n, i, {**q, **dict(other)}) for n, other in (*p.gear, (p.weapon, p.weapon_changed)) for i, q in (find("worn", n),)]
        slots = [q["slot"] for _, _, q in out if q["slot"] not in SEVERAL]
        if len(slots) > len(set(slots)):
            raise Refused(f"{self.name}: two for one slot: {', '.join(n for n, _, q in out if slots.count(q['slot']) > 1)}")
        return out

    def _as_fast(self, p: profile.Profile) -> profile.Profile:
        """The profile's Speed and Jump are with the gear of the file: another gear moves them by its own."""
        if self.base.gear is None:
            return p
        more = [self._gear(k) - sum(q.get(k, 0) for _, _, q in self.wears(self.base)) for k in ("incSpeed", "incJump")]
        return dataclasses.replace(p, speed=p.speed + more[0], jump=p.jump + more[1]) if any(more) else p

    def _gear(self, field: str) -> int:
        return sum(q.get(field, 0) for _, _, q in self.worn)

    # ---- the stats window -----------------------------------------------------------------------------------------------
    def _passives(self) -> list:
        """[(the client's skill, its numbers at his level)]. One whose level is not known, or that the file does not name, has at least the level the client asks of it before a skill he
        does have: that much is taken, and marked."""
        p, tree, asked = self.prof, self.prof.job_tree(), {}
        data = {int(i): d for i, d in self.skills.items() if d.get("job") in tree}
        known = {d["id"]: s.level for s in p.skills if (d := p.skill_data(s.name, self.skills)) is not None}
        for i in (i for i, level in known.items() if level):
            for r, least in (data[i].get("req") or {}).items():
                asked[int(r)] = max(asked.get(int(r), 0), int(least))
        out = []
        for i, d in data.items():
            if not d.get("passive"):
                continue
            level, least = known.get(i), asked.get(i, 0)
            if level is None and (i in known or least):
                level = least
                self.marks.append(f"{d['name']}: its level is not known; {least} is what his other skills ask for")
            elif (level or 0) < least:
                self.marks.append(f"{d['name']} {level or 0}: his other skills ask for {least}")
            if level:
                out.append((d, d["levels"].get(str(level)) or {}))
        return out

    def _stats(self) -> Stats:
        p, gear, passive = self.prof, self._gear, self._passives()
        s, d, i, k = (v + gear(f) for v, f in zip(p.points, ("incSTR", "incDEX", "incINT", "incLUK")))
        more = lambda f: sum(lv.get(f, 0) for _, lv in passive)                                                  # noqa: E731
        power = sum(lv.get("x", 0) for q, lv in passive if "mastery" in lv and q.get("weapon") == p.weapon_id // 10000 - 100)
        claw = [lv for q, lv in passive if "mastery" in lv and q.get("weapon") == p.weapon_id // 10000 - 100]
        self._sure, self.returns = R.mastery(sum(lv["mastery"] for lv in claw)), sum(lv.get("prop", 0) for lv in claw) / 100              # (the share of the stars that come back)
        if sum(p.points) != R.points_to_give(p.level):
            self.marks.append(f"the points add up to {sum(p.points)}; at level {p.level} there are {R.points_to_give(p.level)}")
        have = {"reqLevel": p.level, "reqSTR": s, "reqDEX": d, "reqINT": i, "reqLUK": k}
        for name, _, q in self.worn:
            short = [f"{f[3:]} {q[f]}" for f, v in have.items() if q.get(f, 0) > v] + (["another class"] if q.get("reqJob", 0) > 0 and not q["reqJob"] & THIEFS else [])
            if short:
                self.marks.append(f"{name}: he cannot wear it yet ({', '.join(short)})")
        return Stats(p.level, s, d, i, k, power, R.defence(s) + gear("incPDD"), R.accuracy(d, k, p.level) + gear("incACC") + more("accX"),
                     R.evasion(d, k) + gear("incEVA") + more("evaX"), R.CRIT_CHANCE + (gear("incCRT") + more("crtX")) / 100, 1 + R.CRIT_MORE + (gear("incCRD") + more("crdX")) / 100)

    def _stars(self, stacks) -> tuple:
        out = []
        for v in stacks:
            name, many = _counted(v)
            i, q = find("Stars", name)
            if q.get("reqLevel", 0) > self.prof.level:
                self.marks.append(f"{name}: he cannot throw them yet (Level {q['reqLevel']})")
            out.append(Star(name, i, self._gear("incWAT") + q["incWAT"], many))
        return tuple(out)

    def _potions(self, other: dict) -> dict:
        """{role: Potion}: what each potion key holds; the roles as the Motor names them: "hp", "mp", "mp:2"."""
        holds, given, out = dict(self.prof.potions), {}, {}
        for i in self.prof.items:
            if i.use in ("hp", "mp"):
                role, n = i.use, 2
                while role in given:
                    role, n = f"{i.use}:{n}", n + 1
                given[role] = holds.get(i.key)
        if set(other) - set(given):
            raise Refused(f"character.changes: potions: {sorted(set(other) - set(given))}: his keys are {', '.join(given)}")
        for role, name in given.items():
            name, many = _counted(other[role]) if role in other else (name, None)
            if name is None:
                self.marks.append(f"the {role} key: what it holds is not known: it does nothing")
                continue
            q = find("potions", name)[1]
            out[role] = Potion(name, q.get("hp", 0), q.get("mp", 0), POTIONS if many is None else many)
        return out

    def _pet(self, does) -> dict:
        """What the pet drinks: {"hp": Fed, "mp": Fed}. `does`: False or None: there is none."""
        out = {}
        if does is None or does is False:
            return out
        if not isinstance(does, dict) or set(does) - {"hp", "mp"}:
            raise Refused(f"character.changes: pet = {does!r}: {{'hp': [a potion, under how many %], 'mp': ...}}, or false: no pet")
        if self.prof.pet is not None and not does:
            self.marks.append("the pet: what it drinks and when is not known: it drinks nothing")
        for use, v in does.items():
            if not (isinstance(v, (list, tuple)) and len(v) in (2, 3) and isinstance(v[0], str) and all(type(n) is int and n >= 0 for n in v[1:]) and 1 <= v[1] <= 100):
                raise Refused(f"character.changes: pet: {use} = {v!r} is not [a potion, under how many %] or [a potion, %, how many]")
            q = find("potions", v[0])[1]
            if not q.get(use):
                raise Refused(f"character.changes: pet: {v[0]} gives no {use.upper()}")
            role = next((r for r, k in self.potions.items() if k.name == v[0]), None) if len(v) == 2 else None
            out[use] = Fed(v[0], q.get("hp", 0), q.get("mp", 0), v[1] / 100, v[2] if len(v) == 3 else POTIONS, role)
        return out

    # ---- with the buffs -------------------------------------------------------------------------------------------------
    def _registry(self, active: tuple) -> F.Facts:
        reg = F.base(self.cfg)
        F.add_profile(reg, self.prof, self.skills, active=active)
        return reg

    def now(self, running=()) -> Now:
        """With the buffs `running` and the ones that always run."""
        on = tuple(s.name for s in self.prof.skills if s.name in running or s.name in self.always)
        if on not in self._now:
            r = self._registry(on)
            lip = r.get("us.throw_lip")
            self._now[on] = Now(*(float(r[k]) for k in ("us.walk_speed", "us.climb_speed", "us.jump_speed", "game.gravity", "us.swing_s")),
                                tuple(float(v) for v in r["us.throw_band"]), None if lip is None else tuple(float(v) for v in lip))
        return self._now[on]

    # ---- we and a mob ---------------------------------------------------------------------------------------------------
    def against(self, kind: int) -> Against:
        if kind not in self._against:
            q, s = _kind(kind), self.stats
            level = int(q.get("level") or 1)
            under, above = max(0, level - s.level), max(0, s.level - level)
            self._against[kind] = Against(int(q["maxHP"]), int(q.get("fixedDamage") or 0), R.star_hits(s.accuracy, float(q.get("eva") or 0), under, s.level),
                                          R.weakens(float(q.get("PDDamage") or 0), under), R.touch_chance(float(q.get("acc") or 0), s.evasion, above), float(q.get("PADamage") or 1))
        return self._against[kind]

    def mob_hp(self, kind: int, hp_x: float = 1.0, luck=None) -> int:
        """A new mob's HP. `hp_x`: the settings' factor; `luck`: gives a stream of its own to who draws it (tools/sim/old_rules.py)."""
        return max(1, round(self.against(kind).hp * hp_x))

    def blows(self, kind: int, star: Star, r: random.Random) -> tuple:
        """The stars of a cast at a mob: each its own damage, critical and hit or miss."""
        a, s, out = self.against(kind), self.stats, []
        for _ in range(self.throws):
            if a.lands < 1.0 and r.random() >= a.lands:
                out.append((None, False))
            elif a.fixed:
                out.append((a.fixed, False))
            else:
                x = R.star_damage(self._share * star.attack, self._w, s.luk, s.str + s.dex + 2 * s.power, r.uniform(0.8, 1.0), r.uniform(self._m, 1.0))
                critical = r.random() < s.critical
                out.append((R.whole(x * a.leaves * (s.critical_x if critical else 1.0)), critical))
        return tuple(out)

    def star_span(self) -> tuple:
        """The least and the most a star of the first stack takes, with no critical and before the mob's defence and level (`blows` draws between them)."""
        s = self.stats
        return tuple(R.whole(R.star_damage(self._share * self.stars[0].attack, self._w, s.luk, s.str + s.dex + 2 * s.power, base, stat)) for base, stat in ((0.8, self._m), (1.0, 1.0)))

    def punch(self, kind: int, r: random.Random) -> tuple:
        """A cast at a mob within our fist's reach (rules.PUNCH_PX): one blow of the claw itself, as the stars' are."""
        a, s = self.against(kind), self.stats
        if a.lands < 1.0 and r.random() >= a.lands:
            return None, False
        if a.fixed:
            return a.fixed, False
        x = R.punch_damage(self._gear("incWAT"), s.luk, s.str + s.dex + 2 * s.power, r.uniform(0.8, 1.0), r.uniform(self._sure, 1.0))
        critical = r.random() < s.critical
        return max(1, math.floor(x * a.leaves * (s.critical_x if critical else 1.0))), critical                # (cut, not the nearest as a star's: rules.punch_damage)

    def touch(self, kind: int, r: random.Random) -> int | None:
        a = self.against(kind)
        return R.touch_damage(a.attack, self.stats.defence, self.stats.level, r.random()) if r.random() < a.touch else None


__all__ = ["Sheet", "Now", "Buff", "Star", "Potion", "Fed", "Stats", "Against", "Refused", "DATA", "changed", "find"]
