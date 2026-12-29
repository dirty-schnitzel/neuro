"""The character's profile (PLAN-tracker.md design 9; docs/state_model.md section 6): ONE TOML FILE PER CHARACTER in
`profiles/`, edited by the user - which key holds what, the skills and their levels, the weapon type, the picture
perception finds US by. No key, skill or item is bound in code: a class or a moved item is an edit of this file
(the user, 2026-11-27: "Hotkeys should be fully modular"). `config.Keys`' game keys are filled from the ACTIVE
profile; config.py itself keeps only the bot's own keys (F7-F12).

    [character]        name, job (the client's job id: 130 = Spearman, 410 = Assassin), speed, jump (the character's
                       BASE values with its items only, no skills: passive / active skills add on top from Skill.img,
                       `speed()` / `jump()` below), tag (our own name tag's picture, a path beside this file), weapon
                       (the weapon's NAME as Classic World writes it, "Mithril Pole Arm": its id, class, swing boxes'
                       type and attackSpeed come from assets/mcw/weapons.json - an unknown name is refused)
    [[skill]]          name, key (left out for a passive), level (a number, 0 = a passive not learned, or "?" = not
                       known yet), use (single / area / mobility / buff / hide; passive when it has no key), hold (a held
                       key keeps casting)
    [[basic_action]]   name (attack = the plain attack, jump, loot ...), key
    [[item]]           name (or "?": the hotkey reader names what is on the bar), key, use (hp / mp / pet = the pet's food / ...)
    [pet]              left out: no pet. loots (it takes our drops), hp, mp: it drinks that potion, with no key of
                       ours, when the bar is under this percentage of its max - a setting of the user's in the game's
                       menu, no constant of the game; left out: it does not drink it; "?" = it does, the percentage
                       not known. (A hit it answers with a potion shows as HP RISING: PLAN-movement.md, V14)
                       name: which pet it is, as the client names it ("Black Kitty"); with it and a food on a key the bot feeds it when it
                       looks sad (perception/pet.py, brain/utility/feed.py); left out: nobody looks
                       seen: what it was seen to do in the bot's last hunts, for neuro/sim alone: {hp = [the potion's name, the
                       percentage], mp = [...]}; no part of the live bot
    level              in [character], with the four tables below: what the character IS (PLAN-simulator D3; read by neuro/sim/sheet.py alone, no part of the
                       live bot). Each may be left out: not known
    [points]           str, dex, int, luk as raised, without the gear's
    [gear]             worn = the equips' names but the weapon's; weapon = {the weapon's numbers that differ from the client's}; stars = the throwing stars in
                       the order they are thrown. A piece with other numbers than the client's: {name = "...", incLUK = 5}
    [potions]          what each [[item]]'s key holds: key = the item's name as the client writes it
    [look]             ids = the client's ids of what is SEEN of him: body, head, face, hair, clothes (cash covers instead of the gear under them), the weapon
    [recorded]         only in profiles/recorded/<character>-<date>.toml, the character AS IT WAS in a recording,
                       frozen: captures = the capture ids it was in (`recorded(capture)` finds the file by them)

No item or skill NUMBERS here: a skill's numbers per level come from the client files (assets/mcw/skills.json), a
potion's heal is measured (track/measure.py). How the character PLAYS is the brain's, not the profile's.

The active character: `--character NAME` on the command line (`set_active`), else the environment variable
MAPLE_CHARACTER, else JenkinsJob. `Watcher` re-reads a changed file while running: every changed value is a `fact`
event (track/facts.py), no restart.
"""
import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import NamedTuple

PROFILES = Path(__file__).resolve().parents[1] / "profiles"
DEFAULT = "JenkinsJob"
USES = ("single", "area", "mobility", "buff", "hide", "passive")      # hide: a toggle that hides us from the mobs (Dark Sight)
UNKNOWN = "?"
PET_DRINKS = ("hp", "mp")               # the potions a pet drinks by itself, by their `use`

# What a skill adds to our Speed / Jump while it applies, by the level field that holds it (Skill.img). The fields
# named for it first; Polearm Mastery keeps its bonus in the all-purpose `x` (its text: "Polearm Mastery level 1,
# Speed +1" .. "level 10, Speed +20").
SPEED_FIELDS = ("indieSpeed", "speed")
JUMP_FIELDS = ("indieJump", "jump")
SPEED_BY_ID = {1300001: "x"}
TIERS = (0, 10)                         # the attack speed tier is held to this (meowdb section 4)
SPEED_CAP = 140                         # the game's caps on the two stats (docs/game_rules.md A1: 200 px/s at the cap
JUMP_CAP = 120                          # 140; A3: the cap is 120 - meowdb's Classic World guides; the user, 2026-12-10)


class ProfileError(ValueError):
    pass


def find_weapon(name: str, weapons: dict | None = None, where: str = "profile") -> tuple:
    """(id, its weapons.json entry) of the weapon Classic World names `name`. Refused by name: unknown (the nearest
    names given), two weapons of that name, or no weapons.json built."""
    import difflib
    if weapons is None:
        from .gamedata import load_weapons
        weapons = load_weapons()
    if not weapons:
        raise ProfileError(f"{where}: weapon {name!r}: assets/mcw/weapons.json is not built (tools/cwdata/export.ps1 "
                           f"with String/Eqp.img, then `python -m neuro assets build`)")
    hits = [(int(i), w) for i, w in weapons.items() if w.get("name") == name]
    if len(hits) > 1:
        raise ProfileError(f"{where}: weapon {name!r}: {len(hits)} weapons have that name "
                           f"({', '.join(str(i) for i, _ in hits)}) - not one weapon")
    if not hits:
        near = difflib.get_close_matches(name, sorted({w["name"] for w in weapons.values() if w.get("name")}), 3)
        raise ProfileError(f"{where}: weapon {name!r} is not a Classic World weapon name (assets/mcw/weapons.json)"
                           + (f" - the nearest: {', '.join(repr(n) for n in near)}" if near else ""))
    return hits[0]


@dataclass(frozen=True)
class Skill:
    name: str
    key: str | None                     # None: a passive
    level: int | None                   # None: not known yet ("?" in the file)
    use: str                            # USES
    hold: bool = False


@dataclass(frozen=True)
class BasicAction:
    name: str
    key: str


@dataclass(frozen=True)
class Item:
    name: str | None                    # None: not named ("?")
    key: str
    use: str


@dataclass(frozen=True)
class Pet:
    loots: bool                         # it takes our drops off the ground
    drinks: tuple = ()                  # the uses of the potions it drinks by itself: "hp", "mp"
    hp: int | None = None               # ... each under this percentage of the max (None with the use in `drinks`:
    mp: int | None = None               # not known)
    seen: tuple = ()                    # ((use, the potion's name, the percentage), ...): what the simulator's pet does
    name: str | None = None             # which one, as the client names it (assets/mcw/pets); None: not said


class Points(NamedTuple):
    """The attribute points as raised, without the gear's."""
    str: int
    dex: int
    int: int
    luk: int


class Piece(NamedTuple):
    """A worn equip: its name, and its numbers that are not the client's: (field, value) ..."""
    name: str
    changed: tuple = ()


@dataclass(frozen=True)
class Profile:
    name: str
    job: int
    speed: int
    jump: int
    tag: str
    weapon: str                         # its name, as in the file
    skills: tuple = ()
    basic_actions: tuple = ()
    items: tuple = ()
    path: Path | None = field(default=None, compare=False)
    # the weapon as the client files have it (assets/mcw/weapons.json, found by the name)
    weapon_id: int | None = None
    weapon_class: str | None = None     # gamedata.WEAPON_CLASSES: polearm, claw ...
    weapon_type: str | None = None      # its afterImage: attacks.json's swing boxes (poleArm; a claw's: swordOL)
    attack_speed: int | None = None     # its attackSpeed, the tier with no Booster (2 fastest .. 9)
    captures: tuple = ()                # a recorded character (profiles/recorded/): the captures it was in
    pet: Pet | None = None              # the pet that is out with this character (None: none)
    # what he is (None: the file does not say)
    level: int | None = None
    points: Points | None = None
    gear: tuple | None = None           # Piece ...: all he wears but the weapon
    weapon_changed: tuple = ()          # the weapon's numbers that are not the client's: (field, value) ...
    stars: tuple | None = None          # names, in the order they are thrown
    potions: tuple = ()                 # (key, the item's name) ...
    look: tuple | None = None           # the client's ids of what is seen of him

    def attack_speed_now(self, skills: dict, active: tuple = ()) -> tuple:
        """(the attack speed tier now, [(booster, level, its change)], [boosters running whose level is not known]):
        the weapon's attackSpeed + the `x` of every Booster in `active` (the names of the buffs running): a `buff`
        of this profile whose skills.json `weapon` is the weapon's class number (id // 10000 - 100: Claw Booster 47,
        Polearm Booster 44; Lucky Seven also names 47, but it is no buff), from the files; held to 0..10."""
        tier, parts, unknown = self.attack_speed, [], []
        if tier is None:
            return None, parts, unknown
        cls = self.weapon_id // 10000 - 100
        for s in self.skills:
            if s.name not in active or s.use != "buff":
                continue
            d = self.skill_data(s.name, skills)
            if d is None or d.get("weapon") != cls:
                continue
            if s.level is None:
                unknown.append(s.name)
                continue
            x = (d["levels"].get(str(s.level)) or {}).get("x")
            if x:
                tier += int(x)
                parts.append((s.name, s.level, int(x)))
        return min(TIERS[1], max(TIERS[0], tier)), parts, unknown

    @property
    def feeds(self) -> bool:
        """The bot feeds the pet: the file names it and holds its food."""
        return self.pet is not None and self.pet.name is not None and any(i.use == "pet" for i in self.items)

    # ------------------------------------------------------------------ the roles config.Keys is filled from
    def roles(self) -> dict:
        """The game keys of config.Keys: attack = the first `single` skill, basic_attack = the plain attack, jump,
        pickup = loot, hp_potion / mp_potion = the first hp / mp item. A role the profile lacks is not in it."""
        out = {}
        for s in self.skills:
            if s.use == "single" and s.key:
                out["attack"] = s.key
                break
        for role, action in (("basic_attack", "attack"), ("jump", "jump"), ("pickup", "loot")):
            for b in self.basic_actions:
                if b.name == action:
                    out[role] = b.key
                    break
        for role, use in (("hp_potion", "hp"), ("mp_potion", "mp")):
            for i in self.items:
                if i.use == use:
                    out[role] = i.key
                    break
        return out

    def key_map(self) -> dict:
        """{key: ("skill" / "action" / "item", its name)} - every key the profile binds."""
        out = {s.key: ("skill", s.name) for s in self.skills if s.key}
        out.update({b.key: ("action", b.name) for b in self.basic_actions})
        out.update({i.key: ("item", i.name) for i in self.items})
        return out

    def skill(self, name: str) -> Skill | None:
        return next((s for s in self.skills if s.name == name), None)

    def self_tag(self):
        """Our own name tag's picture (a gray array: perception/selfpos.py)."""
        import numpy as np
        return np.load(self.tag_path())

    def tag_path(self) -> Path:
        return ((self.path.parent if self.path else PROFILES) / self.tag).resolve()

    def job_tree(self) -> tuple:
        """The job ids whose skills this character can have: beginner, the first job, its own."""
        return tuple(sorted({0, self.job // 100 * 100, self.job}))

    # ------------------------------------------------------------------ Skill.img's numbers for this character
    def skill_data(self, name: str, skills: dict) -> dict | None:
        """The skills.json entry of a skill this profile names, looked up in the character's own job tree."""
        tree = self.job_tree()
        for sid, s in skills.items():
            if s.get("name") == name and s.get("job") in tree:
                return s
        return None

    def missing(self, skills: dict) -> list:
        """The skills this profile names that the client files (assets/mcw/skills.json) lack."""
        return [s.name for s in self.skills if self.skill_data(s.name, skills) is None]

    def _bonus(self, skills: dict, fields: tuple, by_id: dict, active: tuple) -> tuple:
        total, parts, unknown = 0, [], []
        for s in self.skills:
            d = self.skill_data(s.name, skills)
            if d is None:
                continue
            f = by_id.get(d["id"]) or next((k for k in fields if any(k in lv for lv in d["levels"].values())), None)
            if f is None or not (s.use == "passive" or s.name in active):
                continue
            if s.level is None:
                unknown.append(s.name)
                continue
            v = (d["levels"].get(str(s.level)) or {}).get(f)
            if v:
                v = -int(v) if s.use == "hide" else int(v)      # (the files hold Dark Sight's Speed without its sign: "Speed -13")
                total += v
                parts.append((s.name, s.level, int(v)))
        return total, parts, unknown

    def speed_now(self, skills: dict, active: tuple = ()) -> tuple:
        """(our Speed now, [(skill, level, its bonus)], [skills whose level is not known]): the base (items only)
        + every passive skill's bonus + that of each buff in `active` (the names of the buffs running), from the
        files, held to the game's cap (SPEED_CAP). A skill of unknown level adds nothing and is named."""
        add, parts, unknown = self._bonus(skills, SPEED_FIELDS, SPEED_BY_ID, tuple(active))
        return min(SPEED_CAP, self.speed + add), parts, unknown

    def jump_now(self, skills: dict, active: tuple = ()) -> tuple:
        add, parts, unknown = self._bonus(skills, JUMP_FIELDS, {}, tuple(active))
        return min(JUMP_CAP, self.jump + add), parts, unknown

    def buff_time(self, name: str, skills: dict) -> float | None:
        """How long the buff `name` of this profile runs, s (Skill.img `time` at its level); None: no buff of that
        name here, its level not known, or a skill with no `time`."""
        s = self.skill(name)
        d = self.skill_data(name, skills) if s is not None and s.use == "buff" and s.level is not None else None
        row = {} if d is None else {**(d.get("common") or {}), **(d["levels"].get(str(s.level)) or {})}
        return float(row["time"]) if row.get("time") else None

    def flat(self) -> dict:
        """Every value as `name -> value` (the facts a changed file is compared by)."""
        out = {"profile.name": self.name, "profile.job": self.job, "profile.speed": self.speed,
               "profile.jump": self.jump, "profile.tag": self.tag, "profile.weapon": self.weapon}
        for s in self.skills:
            p = f"profile.skill.{s.name}"
            out.update({p + ".key": s.key, p + ".level": s.level, p + ".use": s.use, p + ".hold": s.hold})
        for b in self.basic_actions:
            out[f"profile.action.{b.name}.key"] = b.key
        for n, i in enumerate(self.items):
            p = f"profile.item.{i.key}"
            out.update({p + ".name": i.name, p + ".use": i.use})
        if self.pet is not None:
            out["profile.pet.loots"] = self.pet.loots
            if self.pet.name is not None:
                out["profile.pet.name"] = self.pet.name
            out.update({f"profile.pet.{use}": getattr(self.pet, use) for use in self.pet.drinks})
            out.update({f"profile.pet.seen.{use}": f"{name} under {share} %" for use, name, share in self.pet.seen})
        if self.level is not None:
            out["profile.level"] = self.level
        out.update({f"profile.points.{k}": v for k, v in zip(Points._fields, self.points or ())})
        for g in self.gear or ():
            out[f"profile.gear.{g.name}"] = "worn"
            out.update({f"profile.gear.{g.name}.{k}": v for k, v in g.changed})
        out.update({f"profile.gear.{self.weapon}.{k}": v for k, v in self.weapon_changed})
        if self.stars is not None:
            out["profile.stars"] = ", ".join(self.stars)
        out.update({f"profile.potion.{k}": v for k, v in self.potions})
        if self.look is not None:
            out["profile.look"] = " ".join(self.look)
        return out


def _need(d: dict, k: str, where: str, kind=None):
    if k not in d:
        raise ProfileError(f"{where}: `{k}` is missing")
    v = d[k]
    if kind is not None and (not isinstance(v, kind) or isinstance(v, bool) and kind is not bool):
        raise ProfileError(f"{where}: `{k}` = {v!r} is not {kind.__name__}")
    return v


def _pet_name(v: dict, where: str) -> str | None:
    """`name` of a [pet] table: one of the client's pets, refused by name like a weapon."""
    if "name" not in v:
        return None
    import difflib

    from .gamedata import load_pets
    name, have = _need(v, "name", where, str), {p["name"] for p in load_pets().values()}
    if not have:
        raise ProfileError(f"{where}: name = {name!r}: assets/mcw/pets is not built (python -m neuro assets build)")
    if name not in have:
        near = difflib.get_close_matches(name, sorted(have), 3)
        raise ProfileError(f"{where}: `name` = {name!r} is no pet of the client's" + (f" - the nearest: {', '.join(map(repr, near))}" if near else ""))
    return name


def _pet(d: dict, where: str) -> Pet | None:
    if "pet" not in d:
        return None
    v, w = d["pet"], where + " [pet]"
    if not isinstance(v, dict):
        raise ProfileError(f"{where}: `pet` is not one table - write it as [pet]")
    seen = v.get("seen", {})
    share = lambda x: isinstance(x, int) and not isinstance(x, bool) and 1 <= x <= 100                   # noqa: E731
    if not isinstance(seen, dict) or any(k not in PET_DRINKS or not isinstance(q, list) or len(q) != 2 or not isinstance(q[0], str) or not share(q[1])
                                         for k, q in seen.items()):
        raise ProfileError(f"{w}: `seen` = {seen!r} is not {{hp = [a potion's name, a percentage], mp = [...]}}")
    for k in v:
        if k in ("seen", "name"):
            continue
        if k not in ("loots", *PET_DRINKS):
            raise ProfileError(f"{w}: `{k}` is not one of loots / name / {' / '.join(PET_DRINKS)}")
        x = v[k]
        if k != "loots" and x != UNKNOWN and (not isinstance(x, int) or isinstance(x, bool) or not 1 <= x <= 100):
            raise ProfileError(f"{w}: `{k}` = {x!r} is not a percentage (1-100) or \"?\"")
    drinks = tuple(k for k in PET_DRINKS if k in v)
    return Pet(_need(v, "loots", w, bool), drinks, name=_pet_name(v, w), seen=tuple((k, *seen[k]) for k in PET_DRINKS if k in seen),
               **{k: None if v[k] == UNKNOWN else v[k] for k in drinks})


def _whole(v, least: int = 0) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and v >= least


def _names(v, what: str, where: str) -> list:
    if not isinstance(v, list) or not all(isinstance(x, str) and x for x in v):
        raise ProfileError(f"{where}: `{what}` = {v!r} is not a list of texts")
    return v


def points_of(d: dict, where: str) -> Points:
    """The four of a [points] table."""
    if not isinstance(d, dict) or set(d) != set(Points._fields) or not all(_whole(v, 4) for v in d.values()):
        raise ProfileError(f"{where}: {d!r} is not {', '.join(Points._fields)}, whole numbers of 4 or more")
    return Points(**d)


def numbers_of(d: dict, where: str) -> tuple:
    """An equip's numbers that are not the client's."""
    for k, v in d.items():
        if not k.startswith("inc") or not _whole(v, -999):
            raise ProfileError(f"{where}: {k} = {v!r} is not a number the client has of an equip (incWAT, incLUK, incPDD ...)")
    return tuple(sorted(d.items()))


def worn_of(v: list, where: str) -> tuple:
    """`worn` of a [gear] table: names, or tables of a name and its changed numbers."""
    if not isinstance(v, list):
        raise ProfileError(f"{where}: `worn` = {v!r} is not a list")
    out = []
    for g in v:
        if not isinstance(g, (str, dict)) or isinstance(g, dict) and not isinstance(g.get("name"), str):
            raise ProfileError(f"{where}: `worn`: {g!r} is neither a name nor {{name = ..., incLUK = ...}}")
        out.append(Piece(g) if isinstance(g, str) else Piece(g["name"], numbers_of({k: x for k, x in g.items() if k != "name"}, f"{where} {g['name']}")))
    return tuple(out)


def _being(d: dict, keys: set, where: str) -> dict:
    """Level, points, gear, potions and look: the fields of a Profile the file says."""
    c, out = d["character"], {}
    if "level" in c:
        if not _whole(c["level"], 1):
            raise ProfileError(f"{where}: `level` = {c['level']!r} is not a level")
        out["level"] = c["level"]
    for k in ("points", "gear", "potions", "look"):
        if k in d and not isinstance(d[k], dict):
            raise ProfileError(f"{where}: `{k}` is not one table - write it as [{k}]")
    if "points" in d:
        out["points"] = points_of(d["points"], where + " [points]")
    g, w = d.get("gear", {}), where + " [gear]"
    if "worn" in g:
        out["gear"] = worn_of(g["worn"], w)
    if "weapon" in g:
        out["weapon_changed"] = numbers_of(g["weapon"], w + " weapon")
    if "stars" in g:
        out["stars"] = tuple(_names(g["stars"], "stars", w))
    for key, name in d.get("potions", {}).items():
        if key not in keys or not isinstance(name, str):
            raise ProfileError(f"{where} [potions]: {key} = {name!r}: no [[item]] is on the key {key!r}, or that is no name")
    out["potions"] = tuple(d.get("potions", {}).items())
    if "look" in d:
        out["look"] = tuple(_names(_need(d["look"], "ids", where + " [look]"), "ids", where + " [look]"))
    return out


def parse(d: dict, path: Path | None = None, weapons: dict | None = None) -> Profile:
    """A profile from its parsed TOML. Refuses what it cannot read (a wrong `use`, one key bound twice, a weapon name
    the client files do not have), by name. `weapons`: assets/mcw/weapons.json's table (None: read)."""
    where = str(path or "profile")
    c = _need(d, "character", where, dict)
    skills, actions, items, keys = [], [], [], {}

    def bind(key, what):
        if not isinstance(key, str) or not key:
            raise ProfileError(f"{where}: {what}: `key` = {key!r} is not a key name")
        if key in keys:
            raise ProfileError(f"{where}: the key {key!r} is bound twice ({keys[key]}, {what})")
        keys[key] = what
        return key

    def tables(k):                                      # `[skill]` typed for `[[skill]]`: a table, not a list of them
        v = d.get(k) or []
        if not isinstance(v, list) or not all(isinstance(x, dict) for x in v):
            raise ProfileError(f"{where}: `{k}` is not a list of tables - write each one as [[{k}]]")
        return v

    for s in tables("skill"):
        name = _need(s, "name", where + " [[skill]]", str)
        w = f"skill {name!r}"
        key = s.get("key") or None
        use = s.get("use") or ("passive" if key is None else None)
        if use not in USES or (key is None) != (use == "passive"):
            raise ProfileError(f"{where}: {w}: `use` = {use!r} - one of single / area / mobility / buff / hide with a key, "
                               f"no key and no `use` for a passive")
        lv = s.get("level", UNKNOWN)
        if lv != UNKNOWN and (not isinstance(lv, int) or isinstance(lv, bool) or lv < 0):
            raise ProfileError(f"{where}: {w}: `level` = {lv!r} is not a level or \"?\"")
        if lv == 0 and key is not None:
            raise ProfileError(f"{where}: {w}: `level` = 0 is a skill not learned - it holds no key ({key!r})")
        skills.append(Skill(name, bind(key, w) if key else None, None if lv == UNKNOWN else lv, use,
                            bool(s.get("hold", False))))
    for b in tables("basic_action"):
        name = _need(b, "name", where + " [[basic_action]]", str)
        actions.append(BasicAction(name, bind(_need(b, "key", where, str), f"action {name!r}")))
    for i in tables("item"):
        name = _need(i, "name", where + " [[item]]", str)
        items.append(Item(None if name == UNKNOWN else name, bind(_need(i, "key", where, str), f"item {name!r}"),
                          _need(i, "use", where + f" item {name!r}", str)))
    wname = _need(c, "weapon", where, str)
    wid, w = find_weapon(wname, weapons, where)
    caps = (d.get("recorded") or {}).get("captures") or []
    if not isinstance(caps, list) or not all(isinstance(x, str) for x in caps):
        raise ProfileError(f"{where}: [recorded] `captures` is not a list of capture ids")
    return Profile(_need(c, "name", where, str), _need(c, "job", where, int), _need(c, "speed", where, int),
                   _need(c, "jump", where, int), _need(c, "tag", where, str), wname,
                   tuple(skills), tuple(actions), tuple(items), path,
                   weapon_id=wid, weapon_class=w.get("class"), weapon_type=w.get("afterImage"),
                   attack_speed=int(w["attackSpeed"]), captures=tuple(caps), pet=_pet(d, where),
                   **_being(d, {i.key for i in items}, where))


def path_of(name) -> Path:
    p = Path(name)
    return p if p.suffix == ".toml" else PROFILES / f"{name}.toml"


def load(name=None) -> Profile:
    """The profile of a character (its name: profiles/<name>.toml, or a path to a .toml file); None: the active one."""
    p = path_of(name or active_name())
    if not p.exists():
        have = sorted(x.stem for x in PROFILES.glob("*.toml"))
        raise ProfileError(f"no profile {p} - the characters with one: {', '.join(have) or 'none'}")
    try:
        text = p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:      # held by the editor, saved in another encoding
        raise ProfileError(f"{p}: {type(e).__name__}: {e}") from None
    try:
        return parse(tomllib.loads(text), p)
    except tomllib.TOMLDecodeError as e:
        raise ProfileError(f"{p}: {e}") from None


def recorded(capture: str) -> Profile | None:
    """The character AS IT WAS in a capture: the frozen profile of profiles/recorded/ that names it under
    `[recorded] captures` (PLAN-motor E7: a recording's timings are read against the facts of the character that
    made it); None: no recorded profile names it."""
    hits = [p for p in (load(f) for f in sorted((PROFILES / "recorded").glob("*.toml"))) if str(capture) in p.captures]
    if len(hits) > 1:
        raise ProfileError(f"the capture {capture} is in {' and '.join(p.path.name for p in hits)}")
    return hits[0] if hits else None


_active: dict = {"name": None, "key": None, "profile": None}


def active_name() -> str:
    return _active["name"] or os.environ.get("MAPLE_CHARACTER") or DEFAULT


def set_active(name) -> Profile:
    """The character serve / run / record / goto use from here on (`--character NAME`); -> its profile."""
    p = load(name)
    _active.update(name=str(name), key=None, profile=None)
    return p


def active() -> Profile:
    """The active character's profile (read again when its file changed)."""
    name = active_name()
    p = path_of(name)
    key = (str(p), p.stat().st_mtime_ns if p.exists() else None)
    if _active["key"] != key:
        _active.update(key=key, profile=load(name))
    return _active["profile"]


class Watcher:
    """Re-reads a profile's file when it changes while running. `poll(t)` -> the new Profile when the file changed
    and reads well, else None; a file that does not read (half saved, a mistake, gone) keeps the last good profile
    and is named in `error` until it reads again. `reads` counts the files looked into (`News` says each one)."""

    def __init__(self, profile: Profile, every_s: float = 1.0):
        self.profile, self.every_s = profile, every_s
        self.error = None
        self.reads = 0
        self._t = None
        self._stamp = self._stat()

    def _stat(self):
        try:
            st = self.profile.path.stat()
            return st.st_mtime_ns, st.st_size
        except OSError:
            return None

    def poll(self, t: float) -> Profile | None:
        if self._t is not None and t - self._t < self.every_s:
            return None
        self._t = t
        return self.look()

    def look(self) -> Profile | None:
        """`poll` now, whatever the time of the last one."""
        stamp = self._stat()
        if stamp == self._stamp:
            return None
        self._stamp = stamp
        self.reads += 1
        try:
            new = load(self.profile.path)
        except (ValueError, OSError, TypeError, KeyError, AttributeError) as e:   # ProfileError, and whatever else
            self.error = f"{type(e).__name__}: {e}"                                # a mistyped file can raise: an
            return None                                                            # edit never ends a hunt
        self.error = None
        if new == self.profile:
            return None
        self.profile = new
        return new

    def adopt(self, other: "Watcher") -> None:
        """Go on from another watcher of the same file (a hunt's own, which looked last)."""
        self.profile, self.error, self._stamp = other.profile, other.error, other._stamp
        self._t = None


def changes(old: Profile, new: Profile) -> list:
    """What an edit changed, in the file's own words: ["Keen Eyes 9 -> 10", "speed 100 -> 103", "Haste added"]."""
    a, b = old.flat(), new.flat()
    show = lambda v: UNKNOWN if v is None else str(v)               # noqa: E731
    whole, out = {}, []
    for k in list(a) + [k for k in b if k not in a]:
        head, _, what = k.removeprefix("profile.").rpartition(".")
        if head and (k in a) != (k in b):                            # a whole skill / action / item came or went
            kind, _, name = head.partition(".")
            whole[f"{kind} {name}" if name else f"the {kind}"] = "added" if k in b else "removed"
        elif a.get(k) != b.get(k):
            name = head.partition(".")[2] or (f"the {head}" if head else "")     # `the pet`: one of its kind
            words = what if not name else name if what == "level" else f"{name}'s {what}"
            out.append(f"{words} {show(a.get(k))} -> {show(b.get(k))}")
    return out + [f"{k} {v}" for k, v in whole.items()]


class News:
    """The log's words for every re-read of a character's file: what changed, or why it did not read."""

    def __init__(self, watch):
        self.reads, self.profile = getattr(watch, "reads", 0), watch.profile

    def lines(self, watch) -> list:
        if getattr(watch, "reads", 0) == self.reads:
            return []
        self.reads = watch.reads
        if watch.error:
            return [f"character file NOT read: {watch.error}; the last good one stays"]
        was, self.profile = self.profile, watch.profile
        return [f"character file read: {', '.join(changes(was, self.profile)) or 'nothing in it changed'}"]
