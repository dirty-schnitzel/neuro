"""WHAT A HIT ON US DOES (the damage planner's measurement, 2026-12-16): shared pieces of the damage_hits*.py scripts.
Reads only: the kept replays (capload.Cap through threat_lib / replay_brain), the bot's run folders (ticks.jsonl,
keys.jsonl, analyst\\casts.json). Writes nothing itself. No GPU, no video (the by-eye checks: unpack.py).

THE SOURCES
  user  the kept replays of the user's captures, WHOLE (not replay_brain's stretches): JenkinsJob2 (JJ2) and Beeperz
        (BZ), each read against its recorded profile (20261213_101643_2#0 through close_lib.patch()). A capture whose
        compact-array cache does not exist yet is read with BRAIN_NOCACHE (no cache is written outside our folder).
  bot   runs\\v2\\utility_step2 ... utility_step2b1b_2 (JenkinsJob2, Perion Street Corner): threat_lib.Run (the brain's
        own `timings.track` mobs and our place when logged, else world.py's) + the HUD's MP per tick.

DEFINITIONS
  HIT       threat_lib.hp_falls: a fall of the HUD's HP (a chain within 0.25 s = one), not a misread (back within
            0.5 s with no HP potion), not a skill's HP cost (a buff key-down within 1.5 s before). Its time `t_hud` =
            the first reading that shows the fall.
  TOUCHER   the seen mob (live / hit / tentative) with the smallest body gap to our feet's x over [t_hud - 0.6, t_hud],
            its feet within 60 px of ours (threat_hits' rule, a wider look-back). Its body = the kind's first stand
            box (`mob.<kind>.body_box`). None = no tracked mob near (a Delinquent Rudolph, an unseen mob, a mob's
            own attack): counted apart.
  ONSET     the hit dated by our movement (damage_hits.py `onset`): the first frame in [t_hud - 0.7, t_hud + 0.1]
            from which our x moves AWAY from the toucher's side by >= 3 px within 2 frames AND keeps moving away
            for >= 25 px over the next 0.4 s, or (on the ground) our feet rise >= 4 px with no jump key-down
            within 0.15 s before. A hit with no such frame has no onset (no knockback seen: a rope, a stance, or
            our track lost); the LAG = t_hud - onset.
  SIDE      +1 = the toucher's x >= ours (we are thrown to the left), -1 the other way.
"""
import bisect
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

from neuro.config import corpus_root  # noqa: E402

OUT = corpus_root() / "work" / "utility-plan" / "damage" / "hits"
CACHE = corpus_root() / "work" / "utility-plan" / "amend" / "cache"
RUNS_DIR = Path(r"C:\Users\Yoav\dev\neuro\runs\v2")

USER = {
    "JJ2-ref": "20261210_001917_1#0", "JJ2-close": "20261213_101643_2#0", "JJ2-slope": "20261211_224146_1#0",
    "JJ2-bk": "20261211_231719_1#0", "JJ2-1212a": "20261212_094755_1#0", "JJ2-1212b": "20261212_094818_2#0",
    "JJ2-1212c": "20261212_094825_3#0", "JJ2-1212d": "20261212_095133_4#0", "JJ2-1212e": "20261212_102900_1#0",
    "BZ-REF": "20261210_103325_2#0", "BZ-M1": "20261126_200826_2#0", "BZ-M2": "20261126_202434_4#0",
    "BZ-M3": "20261127_235920_1#2",
}
BOT = {"bot-2": "utility_step2", "bot-2a": "utility_step2a", "bot-2b": "utility_step2b",
       "bot-2b1": "utility_step2b1", "bot-2b1b": "utility_step2b1b", "bot-2b1b_2": "utility_step2b1b_2",
       "bot-d4": "damage_d4"}
LOOK_S, TOUCH_DY = 0.6, 60.0

_src = {}


def who(name):
    return "bot" if name.startswith("bot") else "user"


def char(name):
    return "BZ" if name.startswith("BZ") else "JJ2"


class Src:
    """One source with a common face: name, T, me (n x 2, NaN unseen), place(i) -> "stand" / "air" / "rope" / None,
    hp, hp_max, mp, mobs[i] [(id, kind, x, y, node, state, hp)], pr {key: [(t0, t1)]}, roles {role: [keys]}, geo
    (threat_lib.Geo), at(t), fps."""

    def place(self, i):
        raise NotImplementedError

    def downs(self, role):
        return sorted(t0 for k in self.roles.get(role, []) for t0, _ in self.pr.get(k, []))

    def held(self, t, keys):
        return [k for k in keys if any(t0 <= t and (t1 is None or t1 > t) for t0, t1 in self.pr.get(k, []))]

    def press_at(self, k, t):
        """The press of key k held at t: (t0, t1) or None."""
        return next(((t0, t1) for t0, t1 in self.pr.get(k, []) if t0 <= t and (t1 is None or t1 > t)), None)


def _user(name):
    import threat_lib as tl
    import replay_brain as rb
    cap = USER[name]
    if cap == "20261213_101643_2#0":
        import close_lib
        close_lib.patch()
    cf = CACHE / f"{cap.replace('#', '_')}__"
    had = os.environ.get("BRAIN_NOCACHE")
    if not list(CACHE.glob(cf.name + "*.pkl")):
        os.environ["BRAIN_NOCACHE"] = "1"
    try:
        from capload import Cap
        cp = Cap(cap)
    finally:
        if had is None:
            os.environ.pop("BRAIN_NOCACHE", None)
    s = Src()
    s.name, s.cp, s.cap = name, cp, cap
    s.T, s.me, s.hp, s.hp_max, s.mp, s.mobs, s.pr = cp.T, cp.me, cp.hp, cp.hp_max, cp.mp, cp.mobs, cp.pr
    s.n, s.at, s.fps = cp.n, cp.at, 60
    s.roles = tl.key_roles(cp)
    s.profile = cp.profile
    s.place = lambda i: (cp.PLACES[int(cp.place[i])] if int(cp.place[i]) >= 0 else None)
    s.geo = tl.Geo(cp, rb.registry_of(cp) if cap != "20261213_101643_2#0" else __import__("close_lib").registry())
    return s


def _bot(name):
    import threat_lib as tl
    import replay_brain as rb
    from neuro import profile
    tl.RUNS[name] = RUNS_DIR / BOT[name]

    class _J:      # the later runs' casts.json is a bare list (threat_lib.Run reads d["casts"]); casts are not used here
        @staticmethod
        def loads(x):
            d = json.loads(x)
            return d if isinstance(d, dict) else {"casts": d}
    tl.json = _J
    try:
        run = tl.Run(name, mobs_from="track")
    finally:
        tl.json = json
    mp = []
    with open(run.dir / "ticks.jsonl", encoding="utf-8") as f:
        for line in f:
            mp.append(json.loads(line)["obs"].get("mp_now"))
    s = Src()
    s.name, s.run, s.cap = name, run, BOT[name]
    s.T, s.me, s.hp, s.hp_max, s.mp, s.mobs, s.pr = run.T, run.me, run.hp, run.hp_max, mp, run.mobs, run.pr
    s.n, s.at, s.fps = run.n, run.at, 30
    p = profile.load(ROOT / "profiles" / "JenkinsJob2.toml")
    r = p.roles()
    s.profile = p
    s.roles = {"attack": [k for k in (r.get("attack"), r.get("basic_attack")) if k], "jump": [r["jump"]],
               "walk": ["left", "right"], "loot": [r.get("pickup") or "z"],
               "hp": [i.key for i in p.items if i.use == "hp"], "mp": [i.key for i in p.items if i.use == "mp"],
               "buff": [sk.key for sk in p.skills if sk.key and sk.use == "buff"], "updown": ["up", "down"]}
    s.place = lambda i: run.place[i]
    s.geo = tl.Geo(run, rb.registry_of(rb.cap_of("JJ2")))
    return s


def source(name):
    if name not in _src:
        _src[name] = _user(name) if name in USER else _bot(name)
    return _src[name]


def hits_of(s):
    import threat_lib as tl
    return tl.hp_falls(s.T, s.hp, s.hp_max, s.downs("hp"), s.downs("buff"))


def toucher(s, t, look=LOOK_S):
    """(gap, frame, mob) of the seen mob nearest our feet's x in [t - look, t], feet within TOUCH_DY; None."""
    import threat_lib as tl
    best = None
    for i in range(s.at(t - look), s.at(t) + 1):
        x, y = s.me[i]
        if np.isnan(x):
            continue
        for m in s.mobs[i]:
            if m[5] not in tl.LIVE or abs(m[3] - y) > TOUCH_DY:
                continue
            g = s.geo.gap(x, m[2], m[1])
            if best is None or g < best[0] or (g == best[0] and i > best[1]):
                best = (g, i, m)
    return best


def mob_at(s, i, mid):
    return next((m for m in s.mobs[i] if m[0] == mid), None)


def trace(s, t0, t1):
    """[(i, t, x, y, place)] for frames with t in [t0, t1]."""
    out = []
    for i in range(max(0, s.at(t0)), min(s.n, s.at(t1) + 1)):
        out.append((i, float(s.T[i]), float(s.me[i, 0]), float(s.me[i, 1]), s.place(i)))
    return out


def q(v, ps=(10, 50, 90)):
    v = [float(x) for x in v if x is not None and not (isinstance(x, float) and np.isnan(x))]
    if not v:
        return None
    return {"n": len(v), "min": round(min(v), 3), **{f"p{p}": round(float(np.percentile(v, p)), 3) for p in ps},
            "max": round(max(v), 3)}


def out_path(fname):
    """A new output path under OUT; never over an existing file (a suffix _2, _3 ...)."""
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / fname
    k = 2
    while p.exists():
        p = OUT / f"{Path(fname).stem}_{k}{Path(fname).suffix}"
        k += 1
    return p
