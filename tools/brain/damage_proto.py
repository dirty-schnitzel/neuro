"""PLAN-damage's PROTOTYPE (a planner's: nothing of it is in neuro/) - the Combat goal with the plan's changes, each
behind a switch, run in the arena and in open loop beside the brain as it is. The classes here subclass or patch the
real ones at run time; the executor builds the real thing test first from PLAN-damage.md, not from this file.

    python tools/brain/damage_proto.py arena [--on timed ...] [--seconds 600] [--seeds 1 2 3] [--out NAME]
    python tools/brain/damage_proto.py open  [--on timed ...]          (the open loop's rows 1-3 on the GRADE stretches)

SINCE STEP D-1 (2026-12-17) `ends`, the price and the arena's touch are in neuro/ and tests/arena.py: here they are on
in every run (the approach's touch is the real Combat's), so "today" is no longer what this file runs without switches.
The plan's own numbers (PLAN-damage.md) were made on commit 8b1d94b: run it from a copy of that commit to get them.

SINCE STEP D-2 `timed` and `tap` are in neuro/ too (Combat's `aims` and `tap`) and the boxes this file patches are gone:
with any switch on it runs only from a copy of commit 0bf444a. What D-2 measures: tools/brain/damage_fitted.py.
SINCE STEP D-3 `step` is too (Combat's `_steps`, its habit fitted by replay_combat.py). What D-3 measures: damage_step.py.

SWITCHES
  timed    THE ATTACK KEY TIMED IN THE JUMP. A jump-shot's band is asked for over the offsets THE HANDS HOLD (the pool
           the Motor draws this gesture from), not at their median alone: a mob is a target when a share MIN_SHARE or
           more of those offsets brings the band onto it, and the span of the offsets that do goes to the Motor with
           the gesture - the draw is one of the user's own instances inside that span (the tempo picks among them).
  step     THE STEP AWAY: walk off from a surviving mob within NEAR_PX (its body's gap) by one of the user's own steps
           (damage/spacing's q3d rows, the fitted stretches: a fixed step of about 32 px), then the shots choose again;
           still no shot at the drawn step's end -> walk on until one is offered, WALK_MAX at most. Not offered with
           another live mob within the reach on the side walked to while a shot is on offer (the user: 0 of 24), with no room, or twice with no
           cast between. A side is offered only when a place within WALK_MAX on it HAS A SHOT at that mob (`place`: the
           floor's own surface, the band from there, the punch zone) - up a slope from a mob below there is none; with
           no shot on offer and no such place on the side away, the mob's own side is asked (past it: it costs the touch).
           `--habit H`: its habit beside the most usual shot's 1.
  ends     TOUCHES WHERE THE BODY REALLY ENDS: a turning jump-shot "in place" travels a hop when its turn tap outlives
           the take-off (the share of the hands' taps that do); an approach pays for a surviving mob it walks through.
  tap      THE TURN TAP FITTED TO THE MOB'S DISTANCE: a turning jump-shot in place travels by its own walk tap - the
           take-off comes before the walk speed, v0 = the walk force x (the tap's lead - START_S) (damage/hop: the user's
           tap is short at a near mob, long at a far one, on every character). Of the hands' own taps the shortest ones
           that land on the fewest surviving mobs are kept, their span of leads goes to the Motor with the gesture, and
           the shot's place (band, touch) is read at the middle of them. In the arena a walk key moves a body at rest
           START_S after the jump key would have (as measured).
  --unit U    what a touch is counted in: one (each surviving mob 1), left (the casts it still needs after this one),
              hp (its touch's damage in tenths of our HP max), lefthp (both)
  --touch S   touch_s in place of the style's; --tau S: tau_s
THE ARENA'S WORLD (`--world live`): what a touch is, as measured (damage/hits): a mob's body on our feet's x counts every
1.50 s at most; one in three is a hit, the rest a MISS (both start the 1.50 s); a hit throws us away from the mob - 264
px/s sideways, 19 px up, 0.28 s: 75 px, a walk key held against it 25 - and a jump key is lost until we land, an attack
key is not; a mob we hit walks on as it did (one in ten comes after us) and never stops on us. `--world old`: today's.
OUTPUT: F:/dev/maple-corpus/work/utility-plan/damage/proto/<NAME>.json (+ printed).
"""
import argparse
import json
import math
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(HERE))
import neuro.brain.utility as U  # noqa: E402
from neuro.brain.utility import combat as C  # noqa: E402
from neuro.brain.utility import situation as S  # noqa: E402
from neuro.config import corpus_root  # noqa: E402
from neuro.motor import library as L  # noqa: E402

OUT = corpus_root() / "work" / "utility-plan" / "damage" / "proto"
MIN_SHARE = 0.10                # of the pool's offsets: under it the hand has too few instances to draw from
OFF_MIN = 0.007                 # s: the attack key after the jump key, never with it or before (that press starts no jump)
DEEP = 4.0                      # px inside the band asked of an offset when some offset gives it (the mob walks)
NEAR_PX, WALK_MAX = 150.0, 160.0
START_S = 0.04
GRAPH = [None]                  # the map's graph (the Look's): the floor's surface for `place`
UNITS = ("one", "left", "hp", "lefthp")
ON: set = set()
SET = {"touch": None, "habit": 0.3, "tau": None, "unit": "one", "likeness": 1.0}


def user_steps() -> list:
    """(px walked, the key's down after the body was free, s) of the user's step-aways on the FITTED stretches."""
    p = corpus_root() / "work" / "utility-plan" / "damage" / "spacing" / "v3" / "q3d.json"
    return [(float(r["walked"]), float(r["start_after_prev_free"] or 0.0)) for r in json.loads(p.read_text(encoding="utf-8"))
            if r["cls"] == "step away" and r["group"] == "fit" and 8 <= r["walked"] <= WALK_MAX]


# ---------------------------------------------------------------------- the hands: a draw inside a span of offsets
_draw, _field = L.Library.draw, L.Library.field


def field(self, kind, swing, names, prefer=None, has=None, lacks=()):
    """A turning jump-shot's own walk tap: one of the user's with its lead inside the span asked for."""
    win = getattr(self, "lead_win", None)
    if win is not None and names and names[0] == "lead" and "wup" in (has or ()):
        self.lead_win = None
        p = self.pool(kind, swing, prefer, tuple(has))
        ok = [] if p is None else [i for i in p.items if win[0] - 1e-9 <= i["lead"] <= win[1] + 1e-9]
        if ok:
            i = ok[self.rng.randrange(len(ok))] if self.humanize else sorted(ok, key=lambda i: i["lead"])[len(ok) // 2]
            d = self._smooth(p, i)
            d["lead"] = min(max(d["lead"], win[0]), win[1])
            return {k: d[k] for k in names if k in d}
    return _field(self, kind, swing, names, prefer, has, lacks)


def draw(self, kind, swing=None, prefer=None, has=(), n=None):
    d = draw_in(self, kind, swing, prefer, has, n)
    if d is not None and kind == "jump_shot" and getattr(self, "lead_win", None) is not None:
        for k in ("lead", "wup", "tgap"):
            d.pop(k, None)
    return d


def draw_in(self, kind, swing=None, prefer=None, has=(), n=None):
    win = getattr(self, "off_win", None)
    if kind in ("jump_shot", "back_shot"):
        self.off_win = None
    if win is None or kind not in ("jump_shot", "back_shot"):
        return _draw(self, kind, swing, prefer, has, n)
    p = self.pool(kind, swing, prefer, has)
    if p is None:
        return None
    lo, hi = win
    ok = [k for k in (p.order or range(len(p.items))) if lo - 1e-9 <= p.items[k].get("off", -1) <= hi + 1e-9]
    self.n_win = getattr(self, "n_win", Counter())
    self.n_win["asked"] += 1
    if not ok:
        self.n_win["none inside"] += 1
        return _draw(self, kind, swing, prefer, has, n)
    if not self.humanize:
        return dict(p.items[ok[len(ok) // 2]])
    self.draws += 1
    if p.order:
        u = self._target(L.TEMPO[kind][1])
        k = min(len(ok) - 1, int(0.5 * (1.0 + math.erf(u / math.sqrt(2.0))) * len(ok)))
        if ok[k] == p.last and len(ok) > 1:
            k = k + 1 if k + 1 < len(ok) else k - 1
        i = ok[k]
    else:
        i = ok[self.rng.randrange(len(ok))]
    p.last = i
    for _ in range(20):
        d = self._smooth(p, p.items[i])
        if not lo <= d["off"] <= hi:
            d["off"] = min(max(d["off"], lo), hi)
        if self._fresh(kind, d, p.items[i]):
            break
    return d


# ---------------------------------------------------------------------- the Combat goal
class Proto(C.Combat):
    def offs(self, f, shot) -> np.ndarray:
        """The offsets of the pool the Motor draws this shot from, s (the chord's attack key first left out)."""
        memo = self.__dict__.setdefault("_offs", {})
        key = (round(f.swing_s, 3), shot.name)
        v = memo.get(key)
        if v is None:
            kind = "back_shot" if shot.back else "jump_shot"
            p = None if self.hands is None else self.hands.pool(kind, f.swing_s, {"walk": int(shot.moving), "after": "shot"})
            o = [] if p is None else [i["off"] for i in p.items if i.get("off", -1) >= 0]
            v = memo[key] = np.array(sorted(o)) if o else np.array([self.gaps(f)["off"]])
        return v

    def grid(self, f, shot) -> tuple:
        """(the offsets asked: 13 quantiles of the pool's, our rise at each, px), kept by the facts they come from."""
        memo = self.__dict__.setdefault("_grid", {})
        key = (shot.name, f.swing_s, f.jump_speed, f.air_s)
        v = memo.get(key)
        if v is None:
            o = self.offs(f, shot)
            q = np.maximum(np.quantile(o, np.linspace(0.02, 0.98, 13)), OFF_MIN)
            v = memo[key] = (q, np.array([f.rise(float(a)) for a in q]))
        return v

    def timed(self, s):
        """Every jump-shot to both sides in one array: -> {(shot name, side): (mob indices nearest first)}; `wins`:
        {(shot name, side, mob index): (lo, hi, the depth, our x at the middle of the offsets that hold it)}."""
        f = s.f
        k, v = f.at_key(s.period), f.walk_speed or 0.0
        rows, X, Y, Q = [], [], [], []
        for shot in self.shots:
            if not shot.jump:
                continue
            q, rise = self.grid(f, shot)
            for side in (-1, 1):
                turn = bool(s.facing) and side != s.facing
                own = turn and not (shot.back or shot.moving) and "jump" in s.x_turn
                if shot.back:
                    have = max(0.0, (s.x - s.x_cast) * side)
                    xs = s.x_cast - side * np.maximum(0.0, v * q - have)
                elif shot.moving:
                    xs = s.x_off.get(side, s.x_cast) + side * v * (q + k - (f.takeoff_lag_s or 0.0))
                else:
                    xs = np.full(len(q), s.x_turn["jump"] if own else s.x_cast)
                rows.append((shot, side, own))
                X.append(xs)
                Y.append(s.floor_y - rise)
                Q.append(q)
        near = np.flatnonzero(s.mob_seen & s.mob_live & (np.abs(s.mob_x - s.x) <= f.reach + 250))
        out = {(shot.name, side): [] for shot, side, _ in rows}
        if not len(near):
            return rows, out
        X, Y, Q = np.array(X), np.array(Y), np.array(Q)
        sd = np.array([r[1] for r in rows], float)[:, None, None]
        left, top, right = s.mob_body[near].T[:, None, :, None]
        d = (s.mob_x[near][None, :, None] - X[:, None, :]) * sd
        lo, hi = np.where(sd > 0, d + left, d - right), np.where(sd > 0, d + right, d - left)
        dy = s.mob_y[near][None, :, None] - Y[:, None, :]
        x0, x1, up, half, widen = f.band
        h = half + widen * (np.clip(hi, x0, x1) - x0)
        depth = np.where((hi >= x0) & (lo <= x1) & (d >= 0), np.minimum(dy + up + h, h - up - (dy + top)), -np.inf)
        good, deep = (depth >= 0).mean(axis=2), (depth >= DEEP).mean(axis=2)
        for r, n in zip(*np.nonzero(good >= MIN_SHARE)):
            shot, side, _ = rows[r]
            j = int(near[n])
            if shot.back and (float(s.mob_x[j]) - s.x_cast) * side < 0:
                continue
            use = depth[r, n] >= (DEEP if deep[r, n] >= MIN_SHARE else 0.0)
            at, m = Q[r][use], int(use.sum()) // 2
            self.wins[(shot.name, side, j)] = (OFF_MIN if use[0] else float(at[0]), 9.0 if use[-1] else float(at[-1]),
                                               float(np.sort(depth[r, n][use])[m]), float(X[r][use][m]))
            out[(shot.name, side)].append(j)
        for (name, side), js in out.items():
            js.sort(key=lambda j: abs(float(s.mob_x[j]) - self.wins[(name, side, j)][3]))
        return rows, out

    def _shots(self, s, prev, hold_side, hit=None):
        """Combat._shots with the boxes of the jump-shots replaced by `timed`'s (the rest is the real one's code path:
        the boxes are handed to it through the Situation's own fields)."""
        self.wins, self._tap = {}, None
        if "tap" in ON and s.seen and s.turn and "jump" in s.x_turn and len(s.mob_id):
            s.x_turn.setdefault("_land", s.x_cast)
            self._tap = self.tap(s)
            if self._tap is not None:
                s.x_turn["jump"] = self._tap[1]
        if "timed" in ON and s.seen and len(s.mob_id) and self.hands is not None:
            rows, sets = self.timed(s)
            for shot, side, own in rows:
                box = s.box_back if shot.back else s.box_move if shot.moving else s.box_turn["jump"] if own else s.box_jump
                box[side] = np.array(sets[(shot.name, side)], np.int64)
            s._proto = self
        out = super()._shots(s, prev, hold_side, hit)
        if "ends" in ON:
            f = s.f
            taps = self.gaps(f)["turn"]["jump"]
            share = sum(1 for lead, up in taps if up >= (f.takeoff_lag_s or 0.0)) / len(taps) if taps else 0.0
            hop, px = f.hop_px or 0.0, self.st["touch_px"]
            for o in out:
                d = o.data
                shot, side, i = d["shot"], d["side"], d["i"]
                if shot.moving:
                    at = ((1.0, s.x_off.get(side, s.x_cast) + side * hop),)
                elif shot.back:
                    at = ((1.0, s.x_cast - side * hop),)
                elif shot.jump and d["turn"]:
                    x0 = s.x_turn.get("jump", s.x_cast)
                    at = ((1.0, self._tap[2]),) if self._tap is not None else ((1 - share, x0), (share, x0 + side * hop))
                else:
                    at = ((1.0, s.x_cast),)
                d["all"] = {u: sum(w * self._touches(s, x, i, u) for w, x in at) for u in UNITS}
                d["touch"] = d["all"][SET["unit"]]
                o.gain = d["gain0"] - s.rho * self.st["touch_s"] * d["touch"]
        return out

    def tap(self, s):
        """(the span of leads to draw the turn tap from, where the attack key finds us, where the jump ends) of a turning
        jump-shot in place; None: no tap to choose from."""
        f, v = s.f, s.f.walk_speed or 0.0
        key = (f.swing_s, v)
        memo = self.__dict__.setdefault("_taps", {})
        if key not in memo:
            a, lag = f.walk_force or 1400.0, f.takeoff_lag_s or 0.0
            rows = []
            for lead, up in self.gaps(f)["turn"]["jump"]:
                t = max(0.0, min(lead, lead + up - lag if up < lag else lead) - START_S)
                v0 = min(v, a * t)
                ground = v0 * t / 2 if v0 < v else v * t - v * v / (2 * a)
                rows.append((lead, ground, v0 if up >= lag else 0.0))
            memo[key] = sorted(rows)
        rows = memo[key]
        if not rows:
            return None
        x0 = s.x_turn.get("_land", s.x_cast)
        pick = [rows[k] for k in sorted({round(q * (len(rows) - 1)) for q in np.linspace(0, 1, 7)})]
        ends = [x0 + s.turn * (g + v0 * (f.air_s or 0.0)) for _, g, v0 in pick]
        n = [self._touches(s, x) for x in ends]
        k = n.index(min(n))
        m = k
        while m + 1 < len(n) and n[m + 1] == n[k]:
            m += 1
        mid = (k + m) // 2
        off = self.gaps(f)["off"]
        return (pick[k][0], pick[m][0]), x0 + s.turn * (pick[mid][1] + pick[mid][2] * off), ends[mid]

    def _touches(self, s, x, i=None, unit=None) -> float:
        """The surviving live mobs at the floor's height whose body is within `touch_px` of x (i: the cast's target),
        each counted in the unit asked."""
        n, unit = 0.0, unit or SET["unit"]
        for j in s.level:
            j = int(j)
            if abs(float(s.mob_x[j]) - x) <= float(s.mob_half[j]) + self.st["touch_px"]:
                left = self._left(s, j, sum(1 for q in self.flights if q[1] == int(s.mob_id[j])) + (j == i))
                if left < 1:
                    continue
                hp = 10.0 * float(self.registry.get(f"mob.{int(s.mob_kind[j])}.touch_damage") or 0.0) / (s.hp_max or 1e9)
                n += {"one": 1.0, "left": left, "hp": hp, "lefthp": left * hp}[unit]
        return n

    def _survives(self, s, j, more=0) -> bool:
        fl = sum(1 for x in self.flights if x[1] == int(s.mob_id[j]))
        return self._left(s, j, fl + more) >= 1

    def options(self, s):
        out = super().options(s)
        f = s.f
        if not out or not f.walk_speed:
            return out
        if "step" in ON and self._step is None and not self._stepped and s.place != "rope" and self._approaching(s) is None:
            x = s.x_cast
            lv = [int(j) for j in s.level]
            shot = any(o.data["do"] == "shot" for o in out)     # (with no shot at all the step is open to both sides)
            def offer(side, past):              # the side we would walk to; past: through the mob
                near = [j for j in lv if ((float(s.mob_x[j]) - x) * side > 0) == past and abs(float(s.mob_x[j]) - x)
                        - float(s.mob_half[j]) <= NEAR_PX and self._survives(s, j)]
                if not near or shot and any((float(s.mob_x[j]) - x) * side > 0 and abs(float(s.mob_x[j]) - x) <= f.reach for j in lv):
                    return False
                m = near[0]
                end = s.floor_hi if side > 0 else s.floor_lo
                if end is not None and (end - x) * side < WALK_MAX / 2 + self.st["edge_px"]:
                    return False
                at = self.place(s, m, side)
                if at is None:
                    return False
                g, px = self.gaps(f), max(32.0, at)
                secs = px / f.walk_speed + self.st["turn_s"] + f.cycle(g["off"], g["stand"])
                n = {u: self._touches(s, x + side * px, None, u) + (1.0 if past and at > abs(float(s.mob_x[m]) - x) else 0.0)
                     for u in UNITS}
                out.append(C.Option(f"step {'toward' if past else 'away'} {C.SIDES[side]}", self._worth(s, m, max(1, self._left(s, m)))
                                    - s.rho * self.st["touch_s"] * n[SET["unit"]], secs, SET["habit"],
                                    data={"all": n, "do": "step", "side": side, "target": int(s.mob_id[m]), "need": at}))
                return True
            if not (offer(-1, False) | offer(1, False)) and not shot:
                offer(-1, True) or offer(1, True)
        return out

    def place(self, s, m, side):
        """The nearest walk, px, to that side from where mob m can be shot (None: nowhere within WALK_MAX): from the
        floor's surface there, a jump-shot at one of the hands' offsets or a ground shot outside the punch zone."""
        f, g = s.f, GRAPH[0]
        x = s.x_cast
        xs = x + side * np.arange(0.0, WALK_MAX + 1, 8.0)
        ys = np.full(len(xs), s.floor_y)
        if g is not None and int(s.floor) in g.index:
            y = np.asarray(g.surface_y([int(s.floor)] * len(xs), xs), float)
            ys = np.where(np.isnan(y), s.floor_y, y)
        _, rise = self.grid(f, next(q for q in self.shots if q.jump and not q.moving and not q.back))
        for k in range(len(xs)):
            d = float(s.mob_x[m]) - xs[k]
            sd = 1 if d > 0 else -1
            if abs(d) < 1:
                continue
            lo, hi = -(f.punch_back_px or 0.0), (f.punch_px or 0.0) + self.st["punch_px"]
            if s.depth(m, xs[k], ys[k], sd) >= DEEP and not lo <= abs(d) <= hi:
                return float(abs(xs[k] - x))
            if (np.array([_depth(s, m, xs[k], ys[k] - r, sd) for r in rise]) >= DEEP).mean() >= MIN_SHARE:
                return float(abs(xs[k] - x))
        return None

    def _track(self, s):
        super()._track(s)
        if s.casts:
            self._stepped = False

    def set_profile(self, profile):
        self._step, self._stepped = None, False
        self._steps = user_steps() if "step" in ON else []
        self.st = dict(self.st)
        if SET["touch"] is not None:
            self.st["touch_s"] = SET["touch"]
        super().set_profile(profile)

    def reset(self):
        super().reset()
        self._step, self._stepped = None, False

    def decision_due(self, s):
        w = self._step
        if w is not None:
            x, side = s.x, w["side"]
            end = None if x is None else s.floor_hi if side > 0 else s.floor_lo
            stop = (s.t >= w["max"] or x is None or (end is not None and (end - x) * side < self.st["edge_px"]))
            if not stop and (s.t < w["until"] or not any(o.data["do"] == "shot" for o in self.opts)):
                return False
            self._step = None
            self.stats["step: walked on" if s.t > w["until"] + 0.05 else "step: the drawn one"] += 1
        return super().decision_due(s)

    def take(self, s, option, acts):
        n = len(acts)
        d = option.data
        if d.get("do") == "step":
            if not self.live:
                return
            self.doubt, self.dry = False, 0     # (the step turns us itself)
            self._let_go(s, acts)
            side, v = d["side"], s.f.walk_speed
            if self.walk != side:
                self.walk = side
                acts.append(C.Walk(side, self.name))
            self.approach = None
            px = self.hz.rng.choice(self._steps)[0] if self.hz.jitter > 0 else 32.0
            t0 = max(s.t, s.free_at)
            self._step = {"side": side, "until": t0 + max(0.0, px - 14.0) / v, "max": t0 + WALK_MAX / v}
            self._stepped = True
            self.stats["step away"] += 1
            return
        super().take(s, option, acts)
        if "tap" in ON and d.get("do") == "shot" and d["shot"].jump and d["turn"] and not (d["shot"].moving or d["shot"].back):
            if self._tap is not None and any(a is self.last for a in acts[n:]):
                self.hands.lead_win = self._tap[0]
        if "timed" in ON and d.get("do") == "shot" and d["shot"].jump and self.hands is not None:
            if any(a is self.last for a in acts[n:]):
                w = self.wins.get((d["shot"].name, d["side"], d["i"]))
                if w is not None:
                    self.hands.off_win = (w[0], w[1])


_depth = S.Situation.depth


def depth(self, i, x0, y0, side):
    """The chance's depth of a jump-shot at a mob: at the offsets that hold it (the middle one), not at the median's."""
    p = getattr(self, "_proto", None)
    if p is not None and self.floor_y is not None and y0 < self.floor_y - 1e-6:
        w = [v[2] for (name, sd, j), v in p.wins.items() if sd == side and j == i]
        if w:
            return max(w)
    return _depth(self, i, x0, y0, side)


_of = S.Look.of


def look_of(self, *a, **kw):
    GRAPH[0] = self.graph
    return _of(self, *a, **kw)


def install(on, **kw):
    S.Look.of = look_of
    ON.clear()
    ON.update(on)
    SET.update({k: v for k, v in kw.items() if v is not None})
    U.Combat = Proto if ON else C.Combat
    L.Library.draw = draw if ON else _draw
    L.Library.field = field if "tap" in ON else _field
    S.Situation.depth = depth if ON else _depth


# ---------------------------------------------------------------------- the runs
def live_world(ar) -> None:
    """Put the measured rules into an Arena (the module's text)."""
    import math as m_
    vy = m_.sqrt(2 * float(ar.reg["game.gravity"]) * 19.0)
    ar.touches, ar.knock, ar.thrown = [], -9.0, False
    land, key = ar._land, ar._key

    def landed(m):
        was = m["aggro"]
        land(m)
        m["aggro"] = was or ar.rng.random() < 0.1

    def on_key(role, down):
        if role == "jump" and down and ar.sim.b.state == "air":
            ar.jumps_lost = getattr(ar, "jumps_lost", 0) + (ar.wt - ar.knock < 0.3)
        key(role, down)

    def mobs_step(t, dt):
        me = ar.sim.b
        if ar.thrown and me.state == "air":     # (the floor's end holds a body a hit has thrown - never a hop)
            me.x = min(max(me.x, ar.lo + 5), ar.hi - 5)
        else:
            ar.thrown = False
        for m in ar.mobs:
            if m["state"] == "dying" or m["state"] == "hit" and t < m["until"]:
                continue
            m["state"] = "live"
            if m["aggro"] and abs(me.x - m["x"]) > 60:
                m["dir"] = 1 if me.x > m["x"] else -1
            elif not m["aggro"] and t >= m["walk_until"]:
                m["dir"] = ar.rng.choice((-1, 0, 1))
                m["walk_until"] = t + ar.rng.uniform(0.6, 3.0)
            nx = m["x"] + (m["dir"] or 0) * m["v"] * dt
            if not m["aggro"] and abs(nx - m["home"]) > 250:
                m["dir"] = -m["dir"]
                continue
            m["x"] = min(max(nx, ar.lo + 30), ar.hi - 30)
        if t < ar.safe_until:
            return
        for m in ar.mobs:
            up = ar._floor_y(m["x"]) - me.y
            if m["state"] != "dying" and abs(m["x"] - me.x) <= m["half"] and -20 <= up <= -m["body"][1]:
                ar.safe_until = t + 1.5
                hit = ar.rng.random() < 1 / 3
                ar.touches.append((t, hit))
                if hit:
                    ar.hits_taken += 1
                    ar.hp = max(0, ar.hp - round(1.15 * float(ar.reg.get(f"mob.{m['kind']}.touch_damage") or 1)))
                    d = 1 if me.x >= m["x"] else -1
                    if "left" in ar.down and d > 0 or "right" in ar.down and d < 0:
                        d /= 3
                    if me.state == "ground":
                        me.y -= 1.0
                    me.state, me.vx, me.vy, me.platform, me.through = "air", 264.0 * d, -vy, None, None
                    ar.takeoff_at, ar.knock, ar.thrown = None, t, True
                break
    ar._land, ar._key, ar._mobs_step = landed, on_key, mobs_step


def one(a):
    """One arena run in its own process: (who, seed, seconds, on) -> its rows."""
    who, seed, seconds, on, kw, world = a
    install(on, **kw)
    import arena_gate as G
    t0 = time.perf_counter()
    ar = G.WHO[who](seed=seed, likeness=SET["likeness"])
    if world == "live":
        live_world(ar)
    if "tap" in ON or world == "live":          # a walk key moves the body from rest START_S after the take-off's lag
        lag, key = float(ar.reg["us.takeoff_lag_s"]) + START_S, ar._key
        since = {}

        def on_key(role, down):
            since[role] = ar.wt
            key(role, down)
        ar._key = on_key
        step = ar.sim.step

        def walk_late(keys, dt):
            if ar.sim.b.state == "ground" and abs(ar.sim.b.vx) < 20:
                keys = {k for k in keys if k not in ("left", "right") or ar.wt - since.get(k, -9) >= lag}
            return step(keys, dt)
        ar.sim.step = walk_late
    if SET["tau"]:
        ar.style.choice["combat"]["tau_s"] = SET["tau"]
    tick, at = ar.tick, []

    def watched():
        at.append((round(ar.wt, 2), round(ar.sim.b.x), round(ar.sim.b.y), ar.sim.b.state, ar.sim.b.platform))
        ok = tick()
        q = ar.brain.situation                  # THE DEAD ZONE: free, standing, no shot on offer, a mob within 90 px
        c = ar.brain.combat
        now = (q is not None and q.place == "stand" and q.t >= q.free_at and not any(o.data["do"] == "shot" for o in c.opts)
               and any(abs(float(q.mob_x[j]) - q.x) < 90 for j in q.level) and not c.walk)
        if now:
            dead[-1] += 1 / ar.fps
        elif dead[-1]:
            dead.append(0.0)
        return ok
    ar.tick, dead = watched, [0.0]
    fell = None
    try:
        ar.run(seconds)
    except RuntimeError as e:
        g = [x for x in at if x[3] == "ground"]
        fell = (f"{e} at {ar.wt:.1f} s; last on the ground {g[-1]}, before it {g[-2]}; the floor {ar.lo:.0f}..{ar.hi:.0f}; last hit "
                f"{ar.knock if world == 'live' else '-'}; plays {[(round(t, 2), p_.what, p_.side, p_.moving) for t, p_ in ar.plays[-2:]]}")
        ar.seconds = ar.ticks / ar.fps
    r = ar.report()
    r["took"] = round(time.perf_counter() - t0, 1)
    r["choices"] = dict(Counter(p.what + (" moving" if p.moving else "") for _, p in ar.plays))
    r["win"] = {k: v for k, v in ar.brain.combat.stats.items() if k.startswith("step")}
    r["dead"] = [round(x, 2) for x in dead if x]
    r["who"], r["seed"], r["fell"] = who, seed, fell
    r["touches"] = len(getattr(ar, "touches", ()))
    return r


def arena(a):
    from concurrent.futures import ProcessPoolExecutor
    import arena_gate as G
    jobs = [(who, seed, a.seconds, sorted(a.on), {"touch": a.touch, "habit": a.habit, "tau": a.tau, "unit": a.unit, "likeness": a.likeness}, a.world) for who in G.WHO if not a.who or who in a.who for seed in a.seeds]
    with ProcessPoolExecutor(a.procs) as ex:
        res = list(ex.map(one, jobs))
    for r in res:
        rh = r["rhythm"]["all"]
        print(f"{r['who']:16} {r['seed']} casts {r['casts']:4} kills {r['kills']:4} nothing {r['air']['share']:.3f} "
              f"(habit {r['air']['habit']}) hits {r['hits_taken']:4} touches {r['touches']} = {r['touches'] / max(r['kills'], 1):.2f} a kill stuck {r['stuck']:3} rhythm {rh['apart']} n {rh['n']} "
              f"early {r['jumps']['early']} off {r['back']['landings_off']} refused {r['refused']} stop {r['stop']} "
              f"ms {r['ms'].get('p50')}/{r['ms'].get('p90')} {r['kinds']} win {r['win']}", flush=True)
        if r["fell"]:
            print("      FELL:", r["fell"], flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{a.out}.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")


def open_loop(a):
    install(a.on, touch=a.touch, habit=a.habit, tau=a.tau, unit=a.unit)
    import replay_combat as rc
    from neuro.brain.utility import style as styles
    style, hands = styles.load(a.style), rc.hands_lib()
    if a.tau:
        style.choice["combat"]["tau_s"] = a.tau
    # the casts 2b-1b lost to its own forecast: the user's "walk on past the mob, then turn and hit it" (PLAN-utility)
    lost = {"REF:3": (1508.76, 1517.09, 1525.96, 1527.18, 1601.89), "M2": (23.93,),
            "REF:6": (3136.09, 3229.20, 3257.27, 3356.30, 3383.31, 3448.46, 3451.05)}
    tot = Counter()
    for spec in rc.GRADE if not a.fit else rc.FIT:
        casts, info = rc.decisions(spec, style, hands)
        c = Counter()
        for r in casts:
            if not r["ok"] or "opts" not in r:
                continue
            shots = [o for o in r["opts"] if o["do"] == "shot"]
            ch = r["choice"]
            if any(abs(r["t"] - x) < 0.06 for x in lost.get(spec, ())):
                print(f"   {spec} {r['t']:.2f} side {r['f']:+d} ({r['kind']}): shots on it "
                      f"{[o['name'] for o in shots if o['side'] == r['f']]}; the step away from it offered "
                      f"{any(o['do'] == 'step' and o['side'] == -r['f'] for o in r['opts'])}; chosen {ch and ch['name']}")
            c["step chosen"] += bool(ch and ch["do"] == "step")
            if r["front"] or r["back"]:
                c["1 n"] += 1
                c["1 side"] += bool(ch and ch["side"] == r["f"])
            if r["front"]:
                c["2 n"] += 1
                c["2 offered"] += any(o["side"] == r["f"] for o in shots)
            if r["kind"] in rc.ROWS:
                c["kind n"] += 1
                c["its own offered"] += rc.user_option(r) is not None
                c["3 kind"] += bool(ch and ch["row"] == rc.ROWS[r["kind"]])
        tot.update(c)
        print(f"{spec:8} {dict(c)} p50 {info['p50_ms']} p90 {info['p90_ms']}", flush=True)
    print("together", dict(tot))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="do", required=True)
    p = sub.add_parser("arena")
    p.add_argument("--on", nargs="*", default=[])
    p.add_argument("--seconds", type=float, default=600.0)
    p.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    p.add_argument("--who", nargs="*")
    p.add_argument("--procs", type=int, default=5)
    p.add_argument("--out", default="arena")
    p.add_argument("--likeness", type=float)
    p.add_argument("--world", default="live", choices=("live", "old"))
    p = sub.add_parser("open")
    p.add_argument("--on", nargs="*", default=[])
    p.add_argument("--style", default="user")
    p.add_argument("--fit", action="store_true")
    for p in sub.choices.values():
        p.add_argument("--touch", type=float)
        p.add_argument("--habit", type=float)
        p.add_argument("--tau", type=float)
        p.add_argument("--unit")
    a = ap.parse_args()
    (arena if a.do == "arena" else open_loop)(a)


if __name__ == "__main__":
    main()
