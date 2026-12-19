"""PLAN-damage's measurement: WHAT THE USER DOES WHEN A MOB IS CLOSE, beside the bot (damage_spacing*.py). Shared
pieces; reads only, writes nothing itself. No GPU, no video, no game.

SOURCES. The user's stretches as replay_brain cuts them (FIT: M1, M3, JJ2:1, JJ2:3, REF:1,2,4,5,7,8; GRADE: M2, JJ2:2,
REF:3, REF:6), loaded through retreat_lib.Src on the shadow tracker's mobs, the captures read from amend/cache READ
ONLY (star_lib.cap_cached: nothing is written under amend/). The bot's runs on Perion Street Corner
(runs/v2/utility_step2b1b_2 = THE baseline, utility_step2b1b, utility_step2b1): `BotSrc`, the same layout from
ticks.jsonl's `timings.track` (us: x, y, place; mobs: the brain's own tracker's, `seen` ones), keys.jsonl, and the
run-analyst's casts.json; the body boxes, the floor band (JJ2's [-72, 35]) and the graph are JenkinsJob2's capture's
(the same map); R = 330 (Keen Eyes 9: profiles/JenkinsJob2.toml).

DEFINITIONS (one set for user and bot)
  gap        our feet's x to the mob's body box [x + lt, x + rb] (registry `mob.<kind>.body_box`); 0 = inside ("inside").
  centre     the mob's centre x - our x, signed toward the side that is asked (+ = in front of the facing / the side).
  near       a mob seen live / hit / tentative whose feet are inside the floor band of our floor's y (retreat_lib).
  survives   retreat_lib's rule: the mob is not seen `dying` within 1.3 s after t (a mob our stars in flight are about to
             kill is NOT a surviving mob).
  a cast     the user's: replay_combat.user_casts (measurement 7), `ok` ones; t = the attack key-down; its first action key
             `ta` = its jump key-down (a chord) else t. The bot's: casts.json (t = the attack key-down, `act_t` = the
             gesture's first key). Kinds: moving jump / jump in place / back (the backward jump-shot) / ground / held, and the
             user's own "turn in chord" / "start" / "in a flight" / "rope".
  body free  t_free = max(t + SWING, the first standing frame after t when the cast was made in the air or with a jump):
             SWING = 0.80 x (10 + tier) / 16 s (JenkinsJob2: tier 5 -> 0.75 s; Beeperz: tier 4 less 2 under Claw
             Booster -> 0.60 s, taken as always up - its share is printed per capture) - amend_shot's swing.
  reaction   a mob's state entering hit or dying (from any other state) 0.23-1.2 s after a cast's key-down (the user's
             reach of 400 px: the star lands 0.455 + 1.36 ms a px = 1.0 s at most; the bot's analyst used 0.23-0.95).
  hit on us  retreat_lib / threat_lib's HP fall (misreads and skill costs out).
  THE DEAD ZONE of a mob at a moment: NO THROW from where we stand can hit it, to either side - the star's band
             (meowdb, 2b-0: begins 65 px in front of our x, centre 28 px above our feet, half height 12.25 px at 65 px +
             1 px a 4 px forward, ends at R; the mob's body box overlapping it, its centre not behind us) taken from our
             feet at every height h of our jump's curve 0..apex (us.apex_px 77.3; a ground throw is h = 0) - and a cast
             from the GROUND with the mob's centre -11..+87 px in front is a PUNCH, not a throw (2b-1). A jump-shot's attack
             key can go down a few ms after its jump key (the user: p5 of the offset 0.006-0.015 s), so its band can be
             taken at h ~ 0 (2b-0 "the moment"): h = 0 counts for a jump-shot. `punch` = the mob's centre within
             -11..+87 px on its own side (a ground cast there punches it: a hit, one number, no MP).
             For a mob on our floor this is: the body's far edge (on the mob's side) under 65 px from our x.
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
import star_lib as sl  # noqa: E402
import replay_brain as rb  # noqa: E402

for _n, _c in rb.CAPS.items():                       # amend/cache read only (never written)
    rb._caps[_n] = sl.cap_cached(_c)
import threat_lib as tl  # noqa: E402
import retreat_lib as rl  # noqa: E402
import replay_combat as rc  # noqa: E402
from capload import LIVE  # noqa: E402
from neuro.config import corpus_root  # noqa: E402

OUT = corpus_root() / "work" / "utility-plan" / "damage" / "spacing"
RUNS = Path(r"C:\Users\Yoav\dev\neuro\runs\v2")
BOTS = {"bot_2b1b_2": RUNS / "utility_step2b1b_2", "bot_2b1b": RUNS / "utility_step2b1b",
        "bot_2b1": RUNS / "utility_step2b1"}
FIT, GRADE = rb.FIT, rb.GRADE
USER = FIT + GRADE
BAND = dict(x0=65.0, c=28.0, h0=12.25, k=0.25)
PUNCH = (-11.0, 87.0)
APEX = 77.3
HS = np.arange(0.0, APEX + 0.01, 3.0)
REACT = (0.23, 1.2)
SURV_S = rl.SURV_S
SW_JJ2, SW_BEEP = 0.75, 0.80 * (10 + 4 - 2) / 16


def group(spec):
    return "bot" if spec.startswith("bot") else "fit" if spec in FIT else "grade"


def who(spec):
    if spec.startswith("bot"):
        return "bot"
    return "JJ2" if spec.startswith("JJ2") else "Beeperz"


def pct(v, ps=(10, 50, 90)):
    v = [float(x) for x in v if x is not None and not (isinstance(x, float) and math.isnan(x))]
    if not v:
        return {"n": 0}
    a = np.asarray(v)
    d = {"n": len(a), "min": round(float(a.min()), 3)}
    for p in ps:
        d[f"p{p}"] = round(float(np.percentile(a, p)), 3)
    d["max"] = round(float(a.max()), 3)
    return d


def fmt(d):
    if not d or not d.get("n"):
        return "n 0"
    return f"n {d['n']}: {d['min']:g} / {d['p10']:g} / {d['p50']:g} / {d['p90']:g} / {d['max']:g}"


def gap_band(g):
    if g is None:
        return None
    if g <= 0:
        return "inside"
    for hi, lab in ((30, "1-30"), (60, "31-60"), (90, "61-90"), (120, "91-120"), (150, "121-150")):
        if g <= hi:
            return lab
    return "150+"


GAPS = ("inside", "1-30", "31-60", "61-90", "91-120", "121-150")


# ------------------------------------------------------------------------------------------------ the dead zone
def throw_ok(lo, hi, dc, v, top, R):
    """Can a throw facing this way hit a body spanning [lo, hi] forward (centre dc), its feet v px below our FLOOR
    (top < 0: its height), from our x at any height of the jump? -> (any throw, a ground throw)."""
    if dc < 0 or hi < BAND["x0"] or lo > R:
        return False, False
    xb = min(hi, R)
    h = BAND["h0"] + BAND["k"] * (xb - BAND["x0"])
    vv = v + HS                                   # the mob's feet below OUR FEET at height HS
    ok = (vv >= -BAND["c"] - h) & (vv + top <= -BAND["c"] + h)
    ground = bool(ok[0]) and not (PUNCH[0] <= dc <= PUNCH[1])
    return bool(ok.any()), ground


def dead(x, gy, mx, my, kind, R, box_of):
    """-> dict(dead, punch, ground) for one mob: `dead` = no throw to either side (the module's text)."""
    lt, top, rbx = box_of(kind)
    v = my - gy
    anyt, grd = False, False
    for f in (1, -1):
        lo, hi = sorted(((mx + lt - x) * f, (mx + rbx - x) * f))
        a, g = throw_ok(lo, hi, (mx - x) * f, v, top, R)
        anyt |= a
        grd |= g
    # a ground cast facing the mob punches it at a centre up to 87 px in front (facing away: up to 11 px behind)
    punch = abs(mx - x) <= PUNCH[1] and -40.0 <= v <= 20.0
    return {"dead": not anyt, "punch": bool(punch), "ground": grd}


# ------------------------------------------------------------------------------------------------ sources
class BotSrc(rl.Src):
    """A bot run in retreat_lib.Src's layout (the module's text)."""

    def __init__(self, spec):
        self.spec, self.mobs_from, self.bot = spec, "track", True
        self.dir = BOTS[spec]
        jj = rb.cap_of("JJ2")
        T, me, place, hp, hpm, mobs = [], [], [], [], [], []
        with open(self.dir / "ticks.jsonl", encoding="utf-8") as f:
            for line in f:
                d = json.loads(line)
                o, tm = d["obs"], d["timings"]
                T.append(o["t"])
                tr = tm.get("track") or {}
                us = tr.get("us")
                me.append((us[0], us[1]) if us and us[0] is not None else (np.nan, np.nan))
                place.append(us[2] if us else None)
                hp.append(o.get("hp_now")); hpm.append(o.get("hp_max"))
                mobs.append([(m[0], m[1], m[2], m[3], None, m[5], None) for m in (tr.get("mobs") or []) if m[6]])
        self.T, self.me, self.place, self.mobs = np.array(T), np.array(me, float), place, mobs
        self.n, self.hp, self.hp_max = len(T), hp, hpm
        self.keys = [json.loads(x) for x in open(self.dir / "keys.jsonl", encoding="utf-8")]
        self.pr = defaultdict(list)
        open_ = {}
        for e in self.keys:
            if e["down"]:
                open_.setdefault(e["key"], e["t"])
            elif e["key"] in open_:
                self.pr[e["key"]].append((open_.pop(e["key"]), e["t"]))
        for k, t0 in open_.items():
            self.pr[k].append((t0, None))
        self.place_src = "track"
        self.iv = [(float(self.T[0]), float(self.T[-1]) + 1e-3)]
        self.reg = rb.registry_of(jj)
        self.geo = tl.Geo(self, self.reg)
        self.band = rc.rows_of("JJ2")["band"]
        self.R = 330.0
        self.graph = jj.g
        jr = jj.profile.roles()
        self.roles = {"attack": ["space", jr.get("basic_attack") or "q"], "jump": [jr["jump"]],
                      "walk": ["left", "right"], "loot": [jr["pickup"]], "hp": [jr["hp_potion"]],
                      "mp": [jr["mp_potion"]], "buff": [], "updown": ["up", "down"]}
        self.drops = None
        ok = ~np.isnan(self.me[:, 0])
        nd = np.zeros(self.n, np.int64)
        if ok.any():
            p = self.graph.place(self.me[ok, 0], self.me[ok, 1])
            nd[ok] = p.node
        self.node = nd
        self.downs = {r: sorted(t0 for k in ks for t0, _ in self.pr.get(k, [])) for r, ks in self.roles.items()}
        W = self.walk_presses()
        self._wt, self._W = [w[0] for w in W], W
        self._states = None
        self.swing = SW_JJ2

    def hits(self):
        if not hasattr(self, "_hits"):
            h, _, _ = tl.hp_falls(self.T, self.hp, self.hp_max, self.downs["hp"], [])
            self._hits = [x["t"] for x in h]
        return self._hits


_src = {}


def src(spec):
    if spec not in _src:
        if spec.startswith("bot"):
            _src[spec] = BotSrc(spec)
        else:
            s = rl.Src(spec)
            s.swing = SW_JJ2 if spec.startswith("JJ2") else SW_BEEP
            _src[spec] = s
        prep(_src[spec])
    return _src[spec]


def prep(s):
    """Per-source caches: body boxes, death times, reaction onsets, jump presses, casts."""
    def box_of(kind, _c={}):
        if kind not in _c:
            lt, top, rbx = sl.body(kind)
            bb = s.geo.box.get(int(kind))
            if bb:
                lt, rbx = bb
            _c[kind] = (lt, top, rbx)
        return _c[kind]
    s.box_of = box_of
    deaths, ons, prev = defaultdict(list), defaultdict(list), {}
    for i, ms in enumerate(s.mobs):
        for m in ms:
            st = m[5]
            if st == "dying":
                deaths[m[0]].append(float(s.T[i]))
            p = prev.get(m[0])
            if st in ("hit", "dying") and p not in ("hit", "dying"):
                ons[m[0]].append(float(s.T[i]))
            prev[m[0]] = st
    s.deaths = {k: np.array(v) for k, v in deaths.items()}
    s.onsets = {k: np.array(v) for k, v in ons.items()}
    s.jumps = sorted(t0 for k in s.roles["jump"] for t0, _ in s.pr.get(k, []))
    s.att = sorted(t0 for k in s.roles["attack"] for t0, _ in s.pr.get(k, []))
    s.casts = casts_of(s)
    s.ct = [c["t"] for c in s.casts]


def survives(s, mid, t):
    d = s.deaths.get(mid)
    if d is None or not len(d):
        return True
    j = np.searchsorted(d, t)
    return not (j < len(d) and d[j] <= t + SURV_S)


def reacted(s, mid, t):
    o = s.onsets.get(mid)
    if o is None:
        return False
    j = np.searchsorted(o, t + REACT[0])
    return bool(j < len(o) and o[j] <= t + REACT[1])


def placestr(s, i):
    p = s.place[i]
    return p


def casts_of(s):
    out = []
    if s.bot:
        raw = json.loads((s.dir / "analyst" / "casts.json").read_text(encoding="utf-8"))
        raw = raw["casts"] if isinstance(raw, dict) else raw
        for c in raw:
            what = c.get("what")
            kind = {"moving": "moving jump", "in place": "jump in place", "ground": "ground", "held": "held"}.get(
                c["kind"], c["kind"])
            if what == "back_shot":
                kind = "back"
            jump = what in ("jump_shot", "back_shot") and not c.get("held")
            tj = None
            if jump:                              # the jump key-down of the chord (act_t = the gesture's start)
                j = bisect.bisect_right(s.jumps, c["t"] + 0.02) - 1
                if j >= 0 and c["t"] - s.jumps[j] <= 0.4:
                    tj = s.jumps[j]
            ta = tj if tj is not None else c["t"]
            out.append({"t": float(c["t"]), "ta": float(ta), "tj": tj, "kind": kind, "act_t": c.get("act_t"),
                        "f": int(c["side"]), "tid": c.get("target"), "held": bool(c.get("held")), "jump": jump})
    else:
        for c in rc.user_casts(s.spec):
            if not c["ok"]:
                continue
            jump = c.get("tj") is not None
            out.append({"t": float(c["t"]), "ta": float(c["tj"] if jump else c["t"]), "tj": c.get("tj"),
                        "kind": c["kind"], "f": int(c["f"]), "tid": c.get("tid"), "held": c.get("how") == "held",
                        "jump": jump, "tg": (c.get("tg") or {}).get("id")})
    out.sort(key=lambda c: c["t"])
    for c in out:
        c["t_free"] = t_free(s, c)
    return out


def t_free(s, c):
    t = c["t"]
    tf = t + s.swing
    i = s.at(t)
    if c["jump"] or s.place[i] == "air":
        k = s.at(c["ta"]) + 1
        # the take-off: up to 0.3 s after the first key; then the first standing frame
        while k < s.n and s.place[k] == "stand" and s.T[k] - c["ta"] < 0.3:
            k += 1
        while k < s.n and s.place[k] not in ("stand", "rope") and s.T[k] - t < 3.0:
            k += 1
        if k < s.n:
            tf = max(tf, float(s.T[k]))
    return tf


def flight(s, tj):
    """(take-off frame, landing frame) of the jump whose key went down at tj (None, None if not found)."""
    k = s.at(tj)
    while k < s.n and s.place[k] == "stand" and s.T[k] - tj < 0.3:
        k += 1
    if k >= s.n or s.place[k] != "air":
        return None, None
    a = k
    while k < s.n and s.place[k] not in ("stand", "rope") and s.T[k] - tj < 3.0:
        k += 1
    return a, (k if k < s.n and s.place[k] == "stand" else None)


def seen_x(s, i, win=6):
    """Our x at frame i, else the nearest seen within win frames."""
    for d in range(win + 1):
        for k in (i - d, i + d):
            if 0 <= k < s.n and not np.isnan(s.me[k, 0]):
                return float(s.me[k, 0])
    return None


def mob_now(s, mid, t, tol=0.25):
    p = s.mob_at(mid, t, tol)
    return p


def near_mobs(s, i, maxgap=150.0, surv=True):
    """[{id, kind, x, y, gap, dc, side, dead, punch}] at frame i: near mobs (floor band) within maxgap gap, surviving
    (when surv) - nearest first."""
    x = s.me[i, 0]
    if np.isnan(x):
        return None
    gy = s.floor_y(i)
    t = float(s.T[i])
    out = []
    for m in s.mobs[i]:
        if m[5] not in LIVE or not s.band[0] <= m[3] - gy <= s.band[1]:
            continue
        g = s.geo.gap(x, m[2], m[1])
        if g > maxgap:
            continue
        if surv and not survives(s, m[0], t):
            continue
        dz = dead(x, gy, m[2], m[3], m[1], s.R, s.box_of)
        out.append({"id": m[0], "kind": int(m[1]), "x": float(m[2]), "y": float(m[3]), "gap": round(float(g), 1),
                    "dc": round(float(m[2] - x), 1), "side": 1 if m[2] >= x else -1, **dz})
    out.sort(key=lambda r: r["gap"])
    return out


def walk_presses_in(s, t0, t1):
    """Walk presses whose key-down is in [t0, t1): (down, up, dir)."""
    j = bisect.bisect_left(s._wt, t0)
    out = []
    while j < len(s._W) and s._W[j][0] < t1:
        d, u, k = s._W[j]
        out.append((d, u, 1 if k == "right" else -1))
        j += 1
    return out


def held_walk(s, t):
    """The walk direction held at t (the last key-down still down), else 0."""
    j = bisect.bisect_right(s._wt, t) - 1
    while j >= 0 and s._wt[j] > t - 30:
        d, u, k = s._W[j]
        if u is None or u > t:
            return 1 if k == "right" else -1
        j -= 1
    return 0


def save(name, obj):
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / name
    if p.exists():
        raise SystemExit(f"{p} exists: outputs are never overwritten (move it or pick another name)")
    p.write_text(json.dumps(obj, indent=1, default=str), encoding="utf-8")
    print("->", p)
    return p
