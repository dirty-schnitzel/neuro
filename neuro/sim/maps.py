"""WHAT CAN BE CHOSEN: every map with a scene, every character of profiles/. No picture, no window.

    maps() -> [ids]                 data/offer.json's first, then by street and name
    find("ant tunnel") -> [ids]     every word in the map's name, its street, its id or a mob on it (the manifest alone is read: at once for all maps)
    about(map_id) -> About          its mobs, how many it holds, and its `gaps`: what the simulator does not do on it, read off the client's files
    characters() -> [names]         data/offer.json's first, then the others, then the recorded ones
    why_not(name)                   why the simulator refuses him, or None;  no_picture(name): why he cannot be drawn, or None

A GAP is something that map has in the game and not here (PLAN-simulator, "What stays out of the first version"). What is missing on every map alike is EVERYWHERE."""
import functools
import json
from typing import NamedTuple

from .rules import mob_speed
from .settings import ASSETS, fills, mob_name
from .sheet import DATA, Refused, Sheet

SCENES = ASSETS.parent / "scene"
PROFILES = ASSETS.parents[1] / "profiles"
EVERYWHERE = "On every map: no loot, no other players, no portals, no sound; an EXP loss at a death is not known."
STILL = 5                               # a background's type from here on moves in a way draw/art.py does not know


class Kind(NamedTuple):
    id: int
    name: str
    level: int
    hp: int
    exp: int
    damage: int                         # what the client calls PADamage
    points: int                         # its spawn points on the map
    speed: float                        # px/s; 0: it has no picture of walking and stands


class Gap(NamedTuple):
    word: str                           # a mark in a list
    text: str


class About(NamedTuple):
    id: int
    name: str
    street: str
    mobs: tuple                         # Kind, by level
    points: int
    fill: int                           # the formula's
    fills: dict                         # settings.fills
    gaps: tuple


@functools.lru_cache(1)
def _manifest() -> dict:
    return json.loads((ASSETS / "manifest.json").read_text(encoding="utf-8"))


@functools.lru_cache(1)
def offered() -> dict:
    """{"maps", "characters"}: what comes first in the lists, and the maps whose pictures `assets look` builds by itself."""
    return json.loads((DATA / "offer.json").read_text(encoding="utf-8"))


def name(map_id: int) -> str:
    return (_manifest()["maps"].get(str(map_id)) or {}).get("name") or str(map_id)


def street(map_id: int) -> str:
    return (_manifest()["maps"].get(str(map_id)) or {}).get("street") or ""


@functools.lru_cache(1)
def maps() -> list:
    first = offered()["maps"]
    there = [int(p.name) for p in SCENES.iterdir() if p.name.isdigit() and (p / "scene.json").exists()]
    return [m for m in first if m in there] + sorted((m for m in there if m not in first), key=lambda m: (street(m), name(m), m))


@functools.lru_cache(1)
def _texts() -> dict:
    d = _manifest()
    return {m: " ".join([name(m), street(m), str(m), *(str((d["mobs"].get(str(k)) or {}).get("name")) for k in d["maps"][str(m)]["mobs"])]).lower() for m in maps()}


def find(text: str) -> list:
    """The one whose name or id it is first."""
    words = text.lower().split()
    hits = [m for m in maps() if all(w in _texts()[m] for w in words)]
    return sorted(hits, key=lambda m: text.lower().strip() not in (str(m), name(m).lower())) if words else hits


# ---- what a map has that is not here ----------------------------------------------------------------------------------------
@functools.lru_cache(256)
def _map(map_id: int) -> dict:
    """The parts of its files that are read here."""
    m = json.loads((ASSETS / "maps" / str(map_id) / "map.json").read_text(encoding="utf-8"))
    backs = json.loads((SCENES / str(map_id) / "scene.json").read_text(encoding="utf-8"))["backs"]
    kinds, times = {}, {}
    for s in m.get("mobs") or ():
        kinds[s["id"]] = kinds.get(s["id"], 0) + 1
        if s.get("mobTime"):
            times.setdefault(s["id"], set()).add(s["mobTime"])
    return {"kinds": kinds, "times": times, "info": m.get("info") or {}, "backs": [(b["type"], b["kind"], b["blend"]) for b in backs]}


@functools.lru_cache(None)
def _mob(kind: int) -> dict:
    d = json.loads((ASSETS / "mobs" / str(kind) / "mob.json").read_text(encoding="utf-8"))
    return {"info": d.get("info") or {}, "does": {a.rstrip("0123456789") for a in d.get("frames") or {}}}


def _long(seconds: int) -> str:
    return f"{seconds // 3600} h" if seconds % 3600 == 0 else f"{seconds // 60} min" if seconds % 60 == 0 else f"{seconds} s"


def _gaps(q: dict) -> tuple:
    of = lambda test: sorted({mob_name(k) for k in q["kinds"] if test(_mob(k)["info"], _mob(k)["does"])})                    # noqa: E731
    say = lambda v, one, many: f"{', '.join(v)} {one if len(v) == 1 else many}"                                            # noqa: E731
    out, info = [], q["info"]

    def gap(word: str, v: list, one: str, many: str) -> None:
        if v:
            out.append(Gap(word, say(v, one, many)))
    gap("flying", of(lambda i, a: "fly" in a), "flies in a made-up way.", "fly in a made-up way.")
    gap("attacks", of(lambda i, a: a & {"attack", "skill"} or i.get("attack") or i.get("skill")), "has attacks or skills of its own in the game; here it only hurts by touching.",
        "have attacks or skills of their own in the game; here they only hurt by touching.")
    if q["times"]:
        said = [f"{mob_name(k)} ({'once only' if t == {-1} else ', '.join(_long(s) for s in sorted(t) if s > 0) + (', once' if -1 in t else '')})" for k, t in sorted(q["times"].items())]
        out.append(Gap("timed", f"With a time of their own to come back: {', '.join(said)}. Whether they take one of the map's places is not known; here they do not."))
    gap("comes at us", of(lambda i, a: i.get("firstAttack")), "comes at a player by itself in the game; here only after a hit.", "come at a player by themselves in the game; here only after a hit.")
    gap("cannot die", of(lambda i, a: i.get("invincible")), "cannot be killed in the game; here it can.", "cannot be killed in the game; here they can.")
    gap("leaves others", of(lambda i, a: i.get("revive")), "turns into other mobs when it dies in the game; not here.", "turn into other mobs when they die in the game; not here.")
    gap("heals", of(lambda i, a: i.get("hpRecovery")), "gets HP back in the game; not here.", "get HP back in the game; not here.")
    if info.get("limitSpeedAndJump"):
        out.append(Gap("speed limit", "In the game Speed and Jump do not count on this map; here they do."))
    if info.get("fieldType") or info.get("timeLimit"):
        out.append(Gap("event", "The map of an event or a party quest: its tasks, doors and time limit are not here."))
    if info.get("fixedMobCapacity"):
        out.append(Gap("capacity", f"The client's file says {info['fixedMobCapacity']} mobs for this map; the simulator goes by the formula unless you set the number."))
    b = q["backs"]
    v = [t for t, on in (("a moving background stands still", any(t >= STILL for t, *_ in b)), ("an animated background shows only its first picture", any(k == "ani" for _, k, _ in b)),
                         ("a glowing background is drawn plain", any(g for *_, g in b))) if on]
    if v:
        t = "; ".join(v)
        out.append(Gap("scenery", f"{t[0].upper()}{t[1:]}. Nothing of the play hangs on it."))
    return tuple(out)


@functools.lru_cache(256)
def about(map_id: int) -> About:
    q, f = _map(map_id), fills(map_id)
    mobs = [Kind(k, mob_name(k), int(i.get("level") or 1), int(i.get("maxHP") or 1), int(i.get("exp") or 0), int(i.get("PADamage") or 0), n,
                 mob_speed(i, "fly" in does) if does & {"fly", "move"} else 0.0) for k, n in q["kinds"].items() for i, does in ((_mob(k)["info"], _mob(k)["does"]),)]
    return About(map_id, name(map_id), street(map_id), tuple(sorted(mobs, key=lambda k: (k.level, k.id))), sum(q["kinds"].values()), next(iter(f)), f, _gaps(q))


# ---- the characters ---------------------------------------------------------------------------------------------------------
@functools.lru_cache(1)
def characters() -> list:
    first = offered()["characters"]
    there = [p.relative_to(PROFILES).with_suffix("").as_posix() for p in PROFILES.rglob("*.toml")]
    return [c for c in first if c in there] + sorted((c for c in there if c not in first), key=lambda c: ("/" in c, c))


@functools.lru_cache(None)
def why_not(name: str) -> str | None:
    try:
        Sheet(name)
    except (Refused, ValueError, OSError) as e:
        return str(e)


@functools.lru_cache(None)
def no_picture(name: str) -> str | None:
    """(Experiments need none.)"""
    from .. import profile
    return None if profile.load(name).look else f"nobody has read how {name} looks off his recording (no [look] in his file): he can hunt in an experiment, not in the window"
