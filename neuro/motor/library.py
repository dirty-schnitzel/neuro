"""The gesture library (PLAN-motor.md E3): draws of the user's own recorded gestures from a style file
(`styles/<name>.json`, written by tools/brain/style_fit.py).

    lib = Library.load("styles/NAME.json", seed=1)
    d = lib.draw("jump_shot", swing=0.60, prefer={"walk": 1, "after": "shot"})     # a dict of times, s
    g = lib.field("jump_shot", 0.60, ("gap",), {"after": "shot"})                  # one part from another instance
    lib.reaction()                                                                  # a reaction delay, s

A DRAW is a smoothed bootstrap of WHOLE instances, so what one hand does across keys is kept (a chord's offset, its
two holds moving together, which key comes up first):
- the pool = the kind's instances of the attack-speed tier nearest to ours (the instance's own swing, `sw`: E7); a
  pool under `MIN_POOL` takes the next tier's too; then the context asked for (`prefer`: walk key held or not, what
  the gesture follows), given up key by key - the last one first - while the pool stays under MIN_POOL; `has` names
  the parts an instance must hold and is never given up (None: no such instance);
- WHICH instance: by the tempo. The hand has one slow number for the body gestures (the jump and the attack key:
  in the recordings a chord's jump hold predicts the NEXT chord's attack hold almost as well as its own next one -
  one tempo under both) and one for each other key family (walk, pot); it moves a little at every press -
  `z <- phi z + sqrt(1 - phi^2) noise` - and a press's target is `sqrt(c) z + sqrt(1 - c) noise` (c and phi: the
  style's `tempo`, fitted to how one press predicts the next ones). Every instance of a pool has a SPEED score -
  the rank of its hold (a chord: of its two holds' ranks together) on a normal scale - and the instance whose
  rank the target names is taken (never the one used last). A target is a standard normal, so every instance is
  taken equally often: the holds' distribution, a chord's offset, how its two holds move together and which key
  comes up first stay exactly the recorded ones, while a stretch of quick presses stays quick for a while;
- each of its times is then moved by a small random amount (`smooth` x that time's spread in the pool, at least
  `MIN_SD`), mirrored back inside the pool's own range: no hold under the user's shortest, nothing replayed
  verbatim (`_fresh`: no three neighbouring events keep both their gaps to 0.1 ms), and no grid (the device makes
  its own: E2).
- A DRAW THAT FITS ITS TARGET (`within={"off": (lo, hi)}`; PLAN-damage D3): only the instances of the pool whose time
  of that name lies in the span are drawn from - the tempo's target names the rank among THEM, so a stretch of quick
  presses stays quick -, and the smoothing keeps that time inside. Nobody inside: the free draw (`spans` counts the
  draws asked with a span and the ones nobody fitted).
Humanizing off (`humanize=False`, the tests): each pool's most central instance, as recorded.
"""
from __future__ import annotations

import json
import math
import random
from pathlib import Path
from statistics import NormalDist

import numpy as np

MIN_POOL = 30                   # E7: a kind with under 30 instances at a tier takes the next tier's too
MIN_SD = 0.003                  # s: the least a time is moved by (the recordings sit on a 7.5 ms grid)
SAME = 0.00015                  # s: two gaps this close are "the same to 0.1 ms"
# a kind's times (moved by the smoothing); the holds its speed score is made of and its tempo's family
TIMES = {"jump_shot": ("off", "jh", "ah", "gap", "lead", "tgap", "wup"), "jump": ("jh", "gap", "lead", "tgap", "wup"),
         "ground_shot": ("ah", "gap", "lead", "tgap", "wup"), "held_shot": ("off", "jh", "gap", "ex"),
         # the backward jump-shot (gestures.BackShot): its walk keys' times are kept as intervals that cannot cross -
         # A's down after the jump key (`ad`), B's up after A's down (`bo`) - each smoothed inside its own recorded
         # range, so a draw never puts A before the jump key (the user, 2026-12-12) nor B's up before A's down; the
         # attack (`off`) inside its own range too, and then A's down no later than the attack less the least
         # recorded `aa` (`_smooth`)
         "back_shot": ("jh", "ah", "gap", "bd", "ad", "bo", "wh", "off", "aa"),
         "turn": ("g",), "tap": ("h",), "pot": ("h", "aj"), "basic": ("h",), "loot": (), "buff": ()}
TEMPO = {"jump_shot": (("jh", "ah"), "hand"), "back_shot": (("jh", "ah"), "hand"), "jump": (("jh",), "hand"),
         "ground_shot": (("ah",), "hand"), "tap": (("h",), "walk"), "pot": (("h",), "pot")}
LISTS = ("h", "g")              # a burst's holds and gaps (loot, buff)
_INV = NormalDist().inv_cdf


def alone_of(i: dict) -> float:
    """How long the turning side of a backward jump-shot's instance is down alone before its attack key, s (the other key comes up `bo` after it goes down): the span "alone" of a draw's `within`."""
    return i["off"] - i["ad"] - max(i["bo"], 0.0)


def swing_tier(sw: float) -> int:
    """The attack-speed tier of a swing length (0.80 s x (10 + tier) / 16)."""
    return round(sw * 16 / 0.80 - 10)


class Pool:
    def __init__(self, items: list, kind: str, rng: random.Random):
        self.items, self.kind = items, kind
        self.last = -1
        self.spread, self.lo, self.hi = {}, {}, {}
        for f in TIMES.get(kind, ()):
            v = np.array([i[f] for i in items if f in i], float)
            if len(v):
                q1, q3 = np.percentile(v, [25, 75])
                self.spread[f] = float((q3 - q1) / 1.349) or float(v.std())
                self.lo[f], self.hi[f] = float(v.min()), float(v.max())
        for f in LISTS if kind in ("loot", "buff") else ():
            v = np.array([x for i in items for x in i.get(f, ())], float)
            if len(v):
                q1, q3 = np.percentile(v, [25, 75])
                self.spread[f] = float((q3 - q1) / 1.349) or float(v.std())
                self.lo[f], self.hi[f] = float(v.min()), float(v.max())
        # the speed score: the rank of each instance's hold (a chord: its two holds' normal scores together) in the
        # pool, ties broken at random -> `order`: the instances from the quickest to the slowest
        self.order, self.rlin = None, 0.0
        fields = TEMPO.get(kind, ((), None))[0]
        if fields:
            score = np.zeros(len(items))
            for f in fields:
                v = np.array([i[f] for i in items], float) + np.array([rng.random() * 1e-6 for _ in items])
                rank = np.argsort(np.argsort(v))
                score += np.array([_INV((r + 0.5) / len(items)) for r in rank])
            self.order = [int(i) for i in np.argsort(score + np.array([rng.random() * 1e-9 for _ in items]))]
        if len(fields) == 2 and len(items) > 3:     # a chord's two holds: how they move together (for the smoothing)
            self.rlin = float(np.clip(np.corrcoef([i[fields[0]] for i in items], [i[fields[1]] for i in items])[0, 1],
                                      0.0, 0.95))

    def at(self, u: float, avoid: bool, among: list | None = None) -> int:
        """The instance at the rank a standard-normal target names (`among`: of these, quickest first)."""
        order = self.order if among is None else among
        n = len(order)
        k = min(n - 1, int(0.5 * (1.0 + math.erf(u / math.sqrt(2.0))) * n))
        if avoid and order[k] == self.last and n > 1:
            k = k + 1 if k + 1 < n else k - 1
        return order[k]

    def inside(self, within: dict) -> list:
        """The instances whose times lie in the spans {time: (lo, hi)}, quickest first (no speed score: as recorded)."""
        return [k for k in (self.order or range(len(self.items)))
                if all(lo - 1e-9 <= (alone_of(self.items[k]) if f == "alone" else self.items[k].get(f, math.inf)) <= hi + 1e-9 for f, (lo, hi) in within.items())]


class Library:
    def __init__(self, style: dict, seed: int | None = None, humanize: bool = True, smooth: float = 0.25,
                 back_after_s: float | None = None):
        """`back_after_s`: the backward jump-shot's turning key at least this long after the jump key - an instance
        with it earlier is no instance of the kind (config Motor.back_after_s, a game rule: docs/game_rules.md A4)."""
        from ..config import Motor as MotorCfg
        self.style, self.humanize, self.smooth = style, humanize, smooth
        self.back_after = MotorCfg().back_after_s if back_after_s is None else back_after_s
        self.rng = random.Random(seed)
        self.kinds = style["gestures"]
        self.tempo = {f: (float(t.get("c", 0.0)), float(t.get("phi", 0.0))) for f, t in style.get("tempo", {}).items()}
        self.z = {f: self.rng.gauss(0, 1) if humanize else 0.0 for f in self.tempo}
        self.react = dict(style.get("reaction", {}).get("default", {}))
        self.hand = style.get("hand", {})
        self._pools: dict = {}
        self._gaps: dict = {}
        self.draws = 0
        self.spans = {"asked": 0, "nobody": 0}          # the draws asked with a span; the ones no instance fitted

    @classmethod
    def load(cls, path, **kw) -> "Library":
        return cls(json.loads(Path(path).read_text(encoding="utf-8")), **kw)

    # ---- pools -----------------------------------------------------------------------------------------------
    def tiers(self, kind: str) -> list:
        return sorted({round(i["sw"], 3) for i in self.kinds.get(kind, ()) if "sw" in i})

    def pool(self, kind: str, swing: float | None = None, prefer: dict | None = None, has: tuple = (),
             lacks: tuple = ()) -> Pool | None:
        key = (kind, None if swing is None else round(swing, 3), tuple((prefer or {}).items()), tuple(has), tuple(lacks))
        if key in self._pools:
            return self._pools[key]
        items = [i for i in self.kinds.get(kind, ()) if all(h in i for h in has) and not any(x in i for x in lacks)
                 and not (kind == "back_shot" and i.get("ad", math.inf) < self.back_after)]
        tiers = sorted({round(i["sw"], 3) for i in items if "sw" in i}, key=lambda s: abs(s - (swing or 0.0)))
        if swing is not None and tiers:
            take = []
            for n, sw in enumerate(tiers):
                take += [i for i in items if round(i["sw"], 3) == sw]
                if len(take) >= MIN_POOL:
                    break
            items = take
        keys = list((prefer or {}).items())
        while True:
            sub = [i for i in items if all(i.get(k) == v for k, v in keys)]
            if len(sub) >= MIN_POOL or not keys:
                break
            keys.pop()
        items = sub or items
        p = self._pools[key] = Pool(items, kind, self.rng) if items else None
        return p

    # ---- the tempo -------------------------------------------------------------------------------------------
    def _target(self, fam: str) -> float:
        """The next press's target (a standard normal) of a tempo family: its slow part + this press's own."""
        c, phi = self.tempo.get(fam, (0.0, 0.0))
        g = self.rng.gauss
        z = self.z[fam] = phi * self.z.get(fam, 0.0) + math.sqrt(max(0.0, 1 - phi * phi)) * g(0, 1)
        return math.sqrt(c) * z + math.sqrt(max(0.0, 1 - c)) * g(0, 1)

    # ---- a draw ----------------------------------------------------------------------------------------------
    def _among(self, p: Pool, within: dict | None) -> tuple:
        """(the pool's instances inside the spans - None: all of them -, the spans in force)."""
        if not within:
            return None, None
        self.spans["asked"] += 1
        ok = p.inside(within)
        if ok:
            return ok, within
        if "alone" in within and len(within) > 1:
            self.spans["nobody"] += 1
            within = {"alone": within["alone"]}
            return p.inside(within) or None, within
        self.spans["nobody"] += 1
        return None, None

    def draw(self, kind: str, swing: float | None = None, prefer: dict | None = None, has: tuple = (),
             n: int | None = None, within: dict | None = None) -> dict | None:
        """One instance of `kind`, smoothed: a new dict of its times (s). None: the style holds no such instance.
        `n` (loot, buff): the number of presses wanted. `within`: {time: (lo, hi)} (the module's text)."""
        p = self.pool(kind, swing, prefer, has)
        if p is None:
            return None
        self.draws += 1
        if kind in ("loot", "buff"):
            return self._burst(p, n)
        ok, within = self._among(p, within)
        if not self.humanize:
            return dict(p.items[p.at(0.0, False, ok) if p.order else ok[len(ok) // 2] if ok else len(p.items) // 2])
        if p.order:
            i = p.at(self._target(TEMPO[kind][1]), True, ok)
        else:
            some = range(len(p.items)) if ok is None else ok
            k = self.rng.randrange(len(some))
            if some[k] == p.last and len(some) > 1:
                k = (k + 1) % len(some)
            i = some[k]
        p.last = i
        src = p.items[i]
        for _ in range(20):
            d = self._smooth(p, src, within)
            if self._fresh(kind, d, src):
                break
        return d

    def field(self, kind: str, swing: float | None, names: tuple, prefer: dict | None = None, has: tuple | None = None,
              lacks: tuple = (), within: dict | None = None) -> dict | None:
        """The parts `names` of one instance (a gesture's gap, its walk key's own down), smoothed - for a draw whose
        own instance lacks them. The instance holds `has` (the first name, if not given) and none of `lacks`; its times
        lie in the spans `within`, when somebody's do."""
        p = self.pool(kind, swing, prefer, tuple(names[:1]) if has is None else tuple(has), lacks)
        if p is None:
            return None
        ok, within = self._among(p, within)
        items = p.items if ok is None else [p.items[k] for k in ok]
        if not self.humanize:
            src = sorted(items, key=lambda i: i[names[0]])[len(items) // 2]
            return {k: src[k] for k in names if k in src}
        src = items[self.rng.randrange(len(items))]
        d = self._smooth(p, src, within)
        return {k: d[k] for k in names if k in d}

    def _move(self, p: Pool, f: str, x: float, unit: float | None = None, span: tuple | None = None) -> float:
        sd = max(self.smooth * p.spread.get(f, 0.0), MIN_SD)
        x += sd * (self.rng.gauss(0.0, 1.0) if unit is None else unit)
        lo, hi = p.lo.get(f, x), p.hi.get(f, x)
        if span is not None:
            lo, hi = max(lo, span[0]), min(hi, span[1])
            if hi - lo < 2 * MIN_SD:
                return min(max(x, lo), hi)
        if hi - lo < 2 * MIN_SD:
            return x
        if x < lo:
            x = lo + (lo - x)
        if x > hi:
            x = hi - (x - hi)
        return min(max(x, lo), hi)

    def _smooth(self, p: Pool, src: dict, within: dict | None = None) -> dict:
        d, within = dict(src), within or {}
        unit = {}
        if p.rlin:                      # a chord's two holds are moved together, as they vary together in the pool
            f0, f1 = TEMPO[p.kind][0]
            g0, g1 = self.rng.gauss(0.0, 1.0), self.rng.gauss(0.0, 1.0)
            unit = {f0: g0, f1: p.rlin * g0 + math.sqrt(1 - p.rlin ** 2) * g1}
        for f in TIMES.get(p.kind, ()):
            if f in d:
                d[f] = self._move(p, f, d[f], unit.get(f), within.get(f))
        if p.kind == "back_shot" and "ad" in d and "off" in d:     # the attack after A's down, as recorded: A's
            lo_aa = p.lo.get("aa", 0.0)                             # down moves back to leave the least `aa`
            d["ad"] = max(p.lo.get("ad", d["ad"]), min(d["ad"], d["off"] - lo_aa))
            d["off"] = max(d["off"], d["ad"] + lo_aa)               # (never above its range: each instance has
            d["aa"] = d["off"] - d["ad"]                            # ad + aa = off, so lo_ad + lo_aa <= hi_off)
        for f in ("x", "xj"):         # the presses that do nothing: [from the anchor, hold]
            if f in d:
                d[f] = [[x0 + self.rng.gauss(0.0, 2 * MIN_SD), max(0.02, xh + self.rng.gauss(0.0, 2 * MIN_SD))]
                        for x0, xh in d[f]]
        return d

    @staticmethod
    def _times(kind: str, d: dict) -> list:
        """A chord's jump and attack event times: its own four and those of its presses that do nothing (`x`: a
        double tap, `xj`: a jump press in the flight) - every event the gate's check reads (likeness.replayed)."""
        if "jh" in d and "ah" in d:
            extra = [t for f in ("x", "xj") for x0, xh in d.get(f) or () for t in (x0, x0 + xh)]
            return sorted([0.0, d["jh"], d.get("off", 0.0), d.get("off", 0.0) + d["ah"]] + extra)
        return []

    def _cells(self, kind: str) -> set:
        """The pairs of neighbouring gaps (in 0.1 ms) of every recorded instance of a kind."""
        if kind not in self._gaps:
            s = self._gaps[kind] = set()
            for i in self.kinds.get(kind, ()):
                t = self._times(kind, i)
                for n in range(len(t) - 2):
                    s.add((round((t[n + 1] - t[n]) * 1e4), round((t[n + 2] - t[n + 1]) * 1e4)))
        return self._gaps[kind]

    def _fresh(self, kind: str, d: dict, src: dict) -> bool:
        """No three neighbouring events of the draw keep both their gaps to 0.1 ms with a recorded instance of its
        kind (the recordings sit on a 7.5 ms grid, so a smoothed time can land on another instance's by chance)."""
        t = self._times(kind, d)
        if len(t) < 3:
            return True
        cells = self._cells(kind)
        for n in range(len(t) - 2):
            a, b = (t[n + 1] - t[n]) * 1e4, (t[n + 2] - t[n + 1]) * 1e4
            ra, rb = round(a), round(b)
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    if (ra + i, rb + j) in cells and abs(a - ra - i) < 1.5 and abs(b - rb - j) < 1.5:
                        return False
        return True

    def _burst(self, p: Pool, n: int | None) -> dict:
        """`n` presses (None: as the instance has) of one recorded burst: a run of its own presses when it has that
        many, else the longest one repeated."""
        if not self.humanize:
            want = n or sorted(len(i["h"]) for i in p.items)[len(p.items) // 2]
            src = min(p.items, key=lambda i: (abs(len(i["h"]) - want), i.get("t", 0)))
        else:
            fit = [i for i in p.items if n is None or len(i["h"]) >= n]
            if fit and n is not None:   # of the three lengths nearest above: a long burst is not every burst's source
                near = sorted({len(i["h"]) for i in fit})[:3]
                fit = [i for i in fit if len(i["h"]) <= near[-1]]
            src = self.rng.choice(fit) if fit else max(p.items, key=lambda i: len(i["h"]))
        h, g = list(src["h"]), list(src["g"])
        n = n or len(h)
        while len(h) < n:                               # a longer burst than any recorded: its own rhythm again
            g += [g[-1] if g else 0.17] + list(src["g"])
            h += list(src["h"])
        k = self.rng.randrange(len(h) - n + 1) if self.humanize and len(h) > n else 0
        h, g = h[k:k + n], g[k:k + n - 1]
        if self.humanize:
            h = [self._move(p, "h", x) for x in h]
            g = [self._move(p, "g", x) for x in g]
        return {**{k_: v for k_, v in src.items() if k_ not in LISTS}, "h": h, "g": g, "n": n}

    # ---- the reaction, the hand table ------------------------------------------------------------------------
    def reaction(self) -> float:
        """A stimulus -> first key delay, s: the style's default (a normal with an exponential tail, never under
        its floor) until PLAN-utility's step 6 fits each stimulus from the events. Its median when humanizing is
        off."""
        r = self.react
        mu, sd, tail, lo = r.get("mu", 0.15), r.get("sd", 0.03), r.get("tail", 0.06), r.get("min", 0.08)
        if not self.humanize:
            return max(lo, mu + tail * math.log(2))
        return max(lo, self.rng.gauss(mu, sd) + self.rng.expovariate(1.0 / tail))

    def reaction_median(self) -> float:
        r = self.react
        return max(r.get("min", 0.08), r.get("mu", 0.15) + r.get("tail", 0.06) * math.log(2))

    def never(self, fam: str, held: str) -> bool:
        """The hand table: a key of family `fam` never goes down while one of family `held` is down (under 0.5 %
        of at least 50 presses) - no loot press while jump or attack is down, no buff key in a chord (E4)."""
        k_n = self.hand.get(f"{fam}|{held}")
        return bool(k_n) and k_n[1] >= 50 and k_n[0] / k_n[1] < 0.005
