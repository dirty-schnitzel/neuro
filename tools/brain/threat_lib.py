"""Shared pieces of the threat measurements (threat_*.py; a planner's question: do the recordings show the user keeping
off mobs that are about to touch them?). Reads only: the kept replays through capload / replay_brain / replay_combat,
the bot's run folders' ticks.jsonl + keys.jsonl. Writes nothing itself. No GPU, no video.

THE STRETCHES: replay_brain's FIT (10) and GRADE (4), and BK (20261211_231719_1#0, the backward-shot capture, always
apart: its move is emphasized). BK's casts are step 2a's BK.json (measurement 7's format).

A HIT ON US (`hits`): a fall of the HUD's HP between two readings, with the chain of falls inside MERGE_S counted as one
(one repaint after another); NOT a hit when
  - a MISREAD: the HP is back at or above the value before the fall within MISREAD_S with no HP potion key-down in
    [fall - 0.3, fall + MISREAD_S] (the HUD never rises by itself that fast: the recovery is +a few HP every 5-10 s),
  - a SKILL's HP COST: a key-down of a profile skill of use "buff" in the BUFF_S before the fall (Claw Booster costs
    30 HP on Beeperz; every one of these falls is listed apart as `cost`, so it can be checked).
Potions are rises and never counted. The HUD repaints after the touch: the toucher is looked for in the frames
[fall - LOOK_S, fall].

GEOMETRY: a mob's body = [x + lt, x + rb] of its kind's first stand box (the registry's `mob.<kind>.body_box`); the GAP
from us = the distance from OUR FEET's x to that interval (0 = our feet's x inside its body; our own body's width is
not added - HC's touch box is our x from the last tick to now and 50 px above our feet). A mob is SEEN when its state is
live / hit / tentative (LIVE), and NEAR OUR FLOOR when its feet's y is within the stretch's band (amend_shot's `band`:
the mob's feet against the floor we stood on last, p2..p98 of the mobs the user hit) of our floor's y.
CLOSING SPEED of a mob: from its own track (only frames where it is SEEN) over the WIN_S before: (x now - x then) / dt,
signed so that + = toward our x now. TIME TO CONTACT = gap / closing speed when closing faster than MIN_CLOSE px/s (else
inf); NOMINAL = gap / its kind's walk speed (the files' rule x the registry's `mob.speed_x` = 2.0, measured).
FACING = the belief replay_combat uses: the last left / right key-down (the game drops some: rules/brain.md).
"""
import bisect
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
import replay_brain as rb  # noqa: E402
import replay_combat as rc  # noqa: E402
from capload import LIVE  # noqa: E402
from neuro.config import corpus_root  # noqa: E402

OUT = corpus_root() / "work" / "utility-plan" / "threat"
BK = "20261211_231719_1#0"
STEP2A = corpus_root() / "work" / "utility-plan" / "step2a"
RUNS = {"bot1": Path(r"C:\Users\Yoav\dev\neuro\runs\v2\utility_step2"),
        "bot2": Path(r"C:\Users\Yoav\dev\neuro\runs\v2\utility_step2b")}
FIT, GRADE = rb.FIT, rb.GRADE
ALL = tuple(FIT) + tuple(GRADE)
MERGE_S, MISREAD_S, BUFF_S, LOOK_S = 0.25, 0.5, 1.5, 0.35
WIN_S, MIN_CLOSE = 0.5, 10.0
rb.CAPS["BK"] = BK
rc._json["BK"] = json.loads((STEP2A / "BK.json").read_text(encoding="utf-8"))


def character(spec):
    return rb.cap_of(spec.partition(":")[0]).profile.name


def group(spec):
    return "BK" if spec == "BK" else "fit" if spec in FIT else "grade"


def q(v, ps=(10, 50, 90)):
    v = [x for x in v if x is not None and not (isinstance(x, float) and math.isnan(x))]
    if not v:
        return None
    return {"n": len(v), "min": round(float(min(v)), 3), **{f"p{p}": round(float(np.percentile(v, p)), 3) for p in ps},
            "max": round(float(max(v)), 3)}


class Geo:
    """A capture's mob geometry: body boxes, walk speeds, and each mob's sightings by id."""

    def __init__(self, cp, reg=None):
        self.cp = cp                                    # a Cap, or a Run (the same T / mobs layout)
        reg = reg or rb.registry_of(cp)
        self.reg = reg
        sx = reg.get("mob.speed_x") or 2.0
        self.box, self.v, self.name, self.touch = {}, {}, {}, {}
        for k in reg.names():
            p = k.split(".")
            if len(p) == 3 and p[0] == "mob" and p[1].isdigit():
                kid = int(p[1])
                if p[2] == "body_box":
                    b = reg.get(k)
                    self.box[kid] = (float(b[0]), float(b[2])) if b else (-20.0, 20.0)
                elif p[2] == "speed":
                    self.v[kid] = float(reg.get(k) or 0) * sx
                elif p[2] == "name":
                    self.name[kid] = reg.get(k)
                elif p[2] == "touch_damage":
                    self.touch[kid] = reg.get(k)
        self._tracks = None

    def tracks(self):
        """id -> (t array, x array, y array) of the frames it was SEEN."""
        if self._tracks is None:
            d = defaultdict(lambda: ([], [], []))
            T = self.cp.T
            for i, ms in enumerate(self.cp.mobs):
                for m in ms:
                    if m[5] in LIVE:
                        a = d[m[0]]
                        a[0].append(T[i]); a[1].append(m[2]); a[2].append(m[3])
            self._tracks = {k: (np.array(a[0]), np.array(a[1]), np.array(a[2])) for k, a in d.items()}
        return self._tracks

    def gap(self, x, mx, kind):
        lt, rb_ = self.box.get(int(kind), (-20.0, 20.0))
        lo, hi = mx + lt, mx + rb_
        return 0.0 if lo <= x <= hi else (lo - x if x < lo else x - hi)

    def vx(self, mid, t, win=WIN_S):
        """The mob's own sideways speed over [t - win, t] from its sightings (None: under 2 sightings 0.15 s apart)."""
        tr = self.tracks().get(mid)
        if tr is None:
            return None
        ts, xs, _ = tr
        j1 = bisect.bisect_right(ts, t) - 1
        j0 = bisect.bisect_left(ts, t - win)
        if j1 < 0 or j0 > j1 or ts[j1] - ts[j0] < 0.15 or t - ts[j1] > 0.2:
            return None
        return float((xs[j1] - xs[j0]) / (ts[j1] - ts[j0]))


def floor_y(cp, i):
    """Our floor's y at frame i: our feet's y on the last standing frame within 1 s (else our feet's y now)."""
    T, me, place = cp.T, cp.me, cp.place
    k = i
    while k > 0 and T[i] - T[k] < 1.0 and place[k] != cp.STAND:
        k -= 1
    return me[k, 1] if place[k] == cp.STAND and not np.isnan(me[k, 1]) else me[i, 1]


def facing_fn(cp):
    W = cp.walk_presses()
    wt = [w[0] for w in W]

    def facing(t):
        j = bisect.bisect_right(wt, t) - 1
        return (1 if W[j][2] == "right" else -1) if j >= 0 else 0
    return facing


def downs(cp, keys):
    return sorted(t0 for k in keys for t0, _ in cp.pr.get(k, []))


def key_roles(cp):
    """{role: [keys]} of the recorded profile: attack (the single-target skills + the basic attack), jump, walk, loot,
    hp, mp, buff."""
    p = cp.profile
    r = p.roles()
    att = [s.key for s in p.skills if s.key and s.use == "single"] + ([r["basic_attack"]] if r.get("basic_attack") else [])
    return {"attack": att, "jump": [r["jump"]], "walk": ["left", "right"], "loot": [r.get("pickup") or "z"],
            "hp": [i.key for i in p.items if i.use == "hp"], "mp": [i.key for i in p.items if i.use == "mp"],
            "buff": [s.key for s in p.skills if s.key and s.use == "buff"], "updown": ["up", "down"]}


def hp_falls(T, hp, hpmax, hp_downs, buff_downs, iv=None):
    """-> (hits, misreads, costs): each {"t", "size", "share", "before", "after"} (see the module's text)."""
    seq = [(float(T[i]), hp[i], hpmax[i]) for i in range(len(T)) if hp[i] is not None]
    falls, k = [], 1
    while k < len(seq):
        t, h, mx = seq[k]
        before = seq[k - 1][1]
        if h < before:
            j = k
            while j + 1 < len(seq) and seq[j + 1][1] < seq[j][1] and seq[j + 1][0] - seq[j][0] <= MERGE_S:
                j += 1
            falls.append({"t": t, "before": before, "after": seq[j][1], "max": mx, "k": k, "j": j})
            k = j + 1
        else:
            k += 1
    hits, mis, costs = [], [], []
    for f in falls:
        if iv is not None and not rb.inside(iv, f["t"]):
            continue
        f["size"] = f["before"] - f["after"]
        f["share"] = round(f["size"] / f["max"], 4) if f["max"] else None
        back = next((s for s in seq[f["j"] + 1:] if s[0] - f["t"] <= MISREAD_S and s[1] >= f["before"]), None)
        pot = any(f["t"] - 0.3 <= d <= f["t"] + MISREAD_S for d in hp_downs)
        if back is not None and not pot:
            mis.append(f)
        elif any(0 <= f["t"] - d <= BUFF_S for d in buff_downs):
            costs.append(f)
        else:
            hits.append(f)
    for lst in (hits, mis, costs):
        for f in lst:
            f.pop("k", None), f.pop("j", None)
    return hits, mis, costs


def user_hits(spec):
    name = spec.partition(":")[0]
    cp = rb.cap_of(name)
    kr = key_roles(cp)
    return hp_falls(cp.T, cp.hp, cp.hp_max, downs(cp, kr["hp"]), downs(cp, kr["buff"]), rb.intervals(spec))


def exp_steps(cp, iv):
    n, last = 0, None
    for i in range(cp.n):
        e = cp.exp[i]
        if e is None:
            continue
        if last is not None and e > last and rb.inside(iv, cp.T[i]):
            n += 1
        last = e
    return n


def minutes(spec):
    return sum(b - a for a, b in rb.intervals(spec)) / 60.0


# ---------------------------------------------------------------- the bot's runs
class Run:
    """A bot run's ticks (30 a second): T, me (map px, NaN unseen), place (track's us: stand / air / rope; run 1 has
    none -> None), hp, hp_max, exp, mobs per tick [(id, kind, x, y, None, state, None)] (a Cap's layout) - the brain's own `timings.track` mobs when
    logged (run 2), else world.py's (run 1) -, keys, casts (the run-analyst's casts.json)."""

    def __init__(self, name, mobs_from="track"):
        """mobs_from "world": world.py's mobs even where the brain's own were logged (the run-analyst's casts.json
        names world.py's ids)."""
        self.name, self.dir = name, RUNS[name]
        T, me, place, hp, hpm, ex, mobs = [], [], [], [], [], [], []
        self.src = None
        with open(self.dir / "ticks.jsonl", encoding="utf-8") as f:
            for line in f:
                d = json.loads(line)
                o, tm = d["obs"], d["timings"]
                T.append(o["t"])
                mm = o.get("me_map")
                me.append(mm if mm else (np.nan, np.nan))
                hp.append(o.get("hp_now")); hpm.append(o.get("hp_max")); ex.append(o.get("exp_points"))
                tr = tm.get("track")
                if tr and tr.get("mobs") is not None:
                    us = tr.get("us")
                    place.append(us[2] if us else None)
                    if us and us[0] is not None:
                        me[-1] = (us[0], us[1])
                if tr and tr.get("mobs") is not None and mobs_from == "track":
                    self.src = "track"
                    mobs.append([(m[0], m[1], m[2], m[3], None, m[5], None) for m in tr["mobs"] if m[6]])
                else:
                    self.src = self.src or "world"
                    if not (tr and tr.get("mobs") is not None):
                        place.append(None)
                    mobs.append([(m["id"], m["mob"], m["x"], m["y"], None, m["state"], None) for m in o.get("mobs") or []])
        self.T, self.me = np.array(T), np.array(me, float)
        self.place, self.hp, self.hp_max, self.exp, self.mobs = place, hp, hpm, ex, mobs
        self.n = len(T)
        self.keys = [json.loads(x) for x in open(self.dir / "keys.jsonl", encoding="utf-8")]
        self.casts = json.loads((self.dir / "analyst" / "casts.json").read_text(encoding="utf-8"))["casts"]
        self.pr = defaultdict(list)
        open_ = {}
        for e in self.keys:
            if e["down"]:
                open_.setdefault(e["key"], e["t"])
            elif e["key"] in open_:
                self.pr[e["key"]].append((open_.pop(e["key"]), e["t"]))
        for k, t0 in open_.items():
            self.pr[k].append((t0, None))

    def at(self, t):
        return max(0, min(self.n - 1, bisect.bisect_right(self.T, t) - 1))

    def walk_presses(self):
        return sorted((t0, t1, k) for k in ("left", "right") for t0, t1 in self.pr.get(k, []))
