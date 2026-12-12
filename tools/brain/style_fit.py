"""PLAN-motor.md step M2 (E3, E7): THE STYLE FILE - the user's hands as the Motor's gesture library reads them.

    python tools/brain/style_fit.py CAP[@T0-T1] [CAP ...] --out styles/NAME.json
    python tools/brain/style_fit.py --set fit   --out styles/NAME-m2fit.json     # E5 (c)'s fitted stretches
    python tools/brain/style_fit.py --set all   --out styles/NAME.json           # the five captures, whole

CAP = a stay of the bank (SESSION#K), read with the character AS IT WAS RECORDED (the file of profiles/recorded/
that names the capture; a capture no file names is refused) and its kept replay (which buff ran when: a press of a
buff's key with an MP fall of its cost). Keys only otherwise: no video, no GPU.

`cut(keys, key_role, state)` reads a key stream as GESTURES - the same reading gives the style file its instances
and the re-synthesis harness (resynth.py) its intents:
  jump_shot    an attack press within 0.25 s of a jump press (the chord): `off` attack-down minus jump-down, `jh`,
               `ah` the two holds, `x` the attack presses that follow within 0.3 s (double taps: [from the anchor,
               hold])
  back_shot    the BACKWARD jump-shot (PLAN-utility step 2a; the keys rule, the user 2026-12-12): a chord whose walk
               key away from the side shot (B) is down at the jump key-down and the side's own (A) goes down one game
               frame or more after it (BACK_AFTER_S), before the attack - the hop goes away, the star to A. From the jump key-down: `bd` B's own down (none:
               B was held walking away - `walk` 1), `ad` A's down, `bo` B's up after A's down, `wh` A's hold, `aa` the
               attack after A's down; `off`, `jh`, `ah`, `x` as a chord's. B and A are the gesture's walk presses
  held_shot    an attack hold of 0.5 s or more: `n` the casts it gave by the game's rule (1 + whole swings in it),
               `ex` the rest as a share of a swing; `off`, `jh` when it is in a chord
  ground_shot  an attack press with no jump press near: `ah`, `x`
  jump         a jump press with no shot: `jh`; `ctx` travel / stand / rope / drop; `ud` an up / down press in it
  tap          a walk press under 0.2 s that no gesture owns: `h`
  turn         a change of direction between two walk presses (new-down within 0.5 s of old-up): `g` = new-down
               minus old-up (negative: both down)
  loot         a burst of loot presses (gaps under 0.4 s): `n`, `h` the holds, `g` the gaps from down to down
  pot          a potion press: `h`, `ctx` flight / walk / stand, `aj` seconds after the last jump press
  buff         a buff key's taps (gaps under 0.6 s): `n`, `h`, `g`
  basic        the plain attack or another skill key: `h`
Every instance: `t` its anchor's time in the capture, `sw` the swing then (the attack-speed tier it was made at:
the recorded weapon + a running Booster), `walk` 1 = a walk key was down at the anchor. A body gesture (the first
four kinds): `after` + `gap` = what it follows and how long after the body was free - after a shot (the attack
key-down under 1.6 swings after the last one): the anchor minus the later of the swing's end and the landing; after
a jump with no shot (from 0.3 s before its landing to 0.6 swings after it: AFTER_JUMP): the anchor minus that landing. ALL ON THE KEY LOG'S CLOCK: the
landing is the jump press + the calculated air time, the swing's end the attack press + the swing (never a
frame's time: every key -> picture interval carries its capture's own offset, PLAN-motor part 7). `lead` = the
anchor minus the down of a walk key pressed inside the gesture (from 0.25 s before the anchor to its attack press),
`wup` = that key's up after the anchor when it is let go in the flight, `tgap` = a change of direction's gap.

The style file (E3): `sources` (each stretch with its recorded character), `device` (the keyboard the captures were
typed on: the grid's period and R on the gaps, the share of events in one report - never applied behind a board),
`gestures` (every instance, by kind), `tempo` (per key family: how one hold predicts the next ones - the
correlation of the logs at 1..6 presses apart, and the `c`, `phi` of c x phi^k fitted to them), `reaction` (one
default until PLAN-utility's step 6 fits each stimulus), `hand` (how often a key of one family goes down while one
of another is down).
"""
from __future__ import annotations

import argparse
import bisect
import collections
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.append(str(HERE))
from keys_anatomy import grid_diffs, load_keys, presses, stay_dir  # noqa: E402
from neuro.config import Motor as MotorCfg  # noqa: E402
from neuro.motor.gestures import OTHER, UPDOWN, WALK, family, roles_of  # noqa: E402

CHORD_S = 0.25          # an attack press this near a jump press is its chord (keys_anatomy.py)
DOUBLE_S = 0.3          # an attack press this soon after another is its double tap (PLAN-motor part 6)
HELD_S = 0.5            # an attack hold this long is a held shot (part 6)
RUN_SWINGS = 1.6        # continuing a run: the attack key-down under this many swings after the last (part 6)
AFTER_JUMP = (-0.3, RUN_SWINGS - 1.0)   # following a jump with no shot: the anchor from 0.3 s before its landing to
#                         0.6 swings after it - the horizon that makes an attack press continue a run (1.6 swings
#                         from the last attack key-down = 0.6 swings after its swing's end). Later than that the
#                         next gesture is a new decision (the brain's time), not the hands' rhythm: jumps with no
#                         shot are no chain (PLAN-motor part 8)
TAP_S = 0.2             # a walk press under this is a tap (measurement 1)
TURN_S = 0.5            # a change of direction: new-down within this of old-up (keys_anatomy.py)
BURST_S = 0.4           # loot presses under this apart are one burst
BUFF_S = 0.6            # taps of one buff key under this apart are one cast's
LEAD_S = 0.25           # a walk key-down this long before the anchor is the gesture's own
BACK_LEAD_S = 0.3       # a backward jump-shot's away key pressed this long before the jump key or less is the gesture's
#                         own press; earlier, it was held walking away (the user's own split, 2026-12-12)
BACK_AFTER_S = MotorCfg().back_after_s      # ... its turning key this long after the jump key-down or more: one game
#                         frame (docs/game_rules.md A4) - earlier, the cast keeps its kind (the user, 2026-12-12)
EARLY = 0.06            # a jump key-down this long before the body is free is not a run's (part 8: the earliest 0.035)
REST = {"20261210_103325_2#0": (2762.0, 2911.0)}      # the reference's rest (PLAN-motor DECIDED 2026-12-08, 10)
CAPS = {"JJ2": "20261210_001917_1#0", "M1": "20261126_200826_2#0", "M2": "20261126_202434_4#0",
        "M3": "20261127_235920_1#2", "REF": "20261210_103325_2#0"}
REACTION = {"mu": 0.15, "sd": 0.03, "tail": 0.06, "min": 0.08}    # a normal with an exponential tail (E3): one
#                                                                   default until PLAN-utility's step 6 fits each


# ==================================================================================================== the stretches
def ref_parts(n: int = 8) -> list:
    """The reference cut into `n` parts of equal play (its rest left out), as amend_hands.py cuts it:
    [[(t0, t1), ...] per part]."""
    cap = CAPS["REF"]
    _, stay = stay_dir(cap)
    t0, t1 = stay["t"]
    iv_all = [(t0, REST[cap][0]), (REST[cap][1], t1 + 1e-6)]
    L = sum(b - a for a, b in iv_all) / n
    acc, cuts = 0.0, []
    for a_, b_ in iv_all:
        s = a_
        while True:
            need = L * (len(cuts) + 1) - acc
            if len(cuts) < n - 1 and s + need < b_:
                cuts.append(s + need)
                acc += need
                s += need
            else:
                acc += b_ - s
                break
    edges = [t0] + cuts + [t1 + 1e-6]
    return [[(max(edges[i], a_), min(edges[i + 1], b_)) for a_, b_ in iv_all if min(edges[i + 1], b_) > max(edges[i], a_)]
            for i in range(n)]


def stretches() -> dict:
    """E5 (c): name -> (capture, [(t0, t1)]) of every stretch, and which are fitted and which graded."""
    out = {}
    for i, iv in enumerate(ref_parts()):
        out[f"REF{i + 1}"] = (CAPS["REF"], iv)
    _, stay = stay_dir(CAPS["JJ2"])
    a, b = stay["t"]
    for i in range(3):
        out[f"JJ2-{i + 1}"] = (CAPS["JJ2"], [(a + (b - a) * i / 3, a + (b - a) * (i + 1) / 3 + (1e-6 if i == 2 else 0))])
    for n in ("M1", "M2", "M3"):
        _, stay = stay_dir(CAPS[n])
        out[n] = (CAPS[n], [(stay["t"][0], stay["t"][1] + 1e-6)])
    return out


FIT = ("REF1", "REF2", "REF4", "REF5", "REF7", "REF8", "JJ2-1", "JJ2-3", "M1", "M3")
# captures made to show one move: only that kind's instances go into the fitted style (PLAN-utility step 2a: BK, the
# user's backward jump-shots - the move emphasized, so never a source of the habit or of any other kind's hands)
HANDS_ONLY = (("20261211_231719_1#0", None, ("back_shot",)),)
# ... and the graded stretch of that kind: the user's recordings of 2026-12-12 (one side shot: graded on it, mirrored)
BACK_GRADE = ("20261212_094755_1#0", "20261212_094818_2#0", "20261212_094825_3#0", "20261212_095133_4#0",
              "20261212_102900_1#0")
GRADE = {"REF3": ("REF1", "REF2", "REF4", "REF5", "REF7", "REF8"), "REF6": ("REF1", "REF2", "REF4", "REF5", "REF7", "REF8"),
         "JJ2-2": ("JJ2-1", "JJ2-3"), "M2": ("M1", "M3")}       # a graded stretch -> the fitted ones of its state


# ==================================================================================================== the state
class State:
    """The recorded character's facts over a capture's time: `at(t)` -> (the swing, the air time) with the buffs
    running then. A buff's cast = a press of its key with an MP fall of its cost (or the cost less the 3 MP that
    come back every 10 s) within 1.6 s; it runs its Skill.img time; a buff with no cooldown is taken as running
    before its first cast in view (the user re-casts it as it ends: amend_hands.py's rule)."""

    def __init__(self, cap=None, profile=None, casts: dict | None = None, mp=None, T=None, pr=None, const=None):
        self.const = const                              # (swing, air): no profile (tests)
        self.casts, self.len, self.cool = {}, {}, {}
        self._facts = {}
        self.profile = None
        if const is not None:
            self._facts[()] = {"us.swing_s": const[0], "us.air_s": const[1]}
            return
        self.cap = cap
        self.profile = profile if profile is not None else cap.profile
        if self.profile is None:
            raise SystemExit(f"{cap.cap}: no file of profiles/recorded/ names this capture - refused (PLAN-motor E3)")
        f0 = self._f(())
        T = cap.T if T is None and cap is not None and cap.has_state else T
        mp = cap.mp if mp is None and cap is not None and cap.has_state else mp
        pr = cap.pr if pr is None and cap is not None else pr
        falls = []
        if mp is not None:
            last = None
            for i, v in enumerate(mp):
                if v is None or (isinstance(v, float) and math.isnan(v)):
                    continue
                if last is not None and v < last:
                    falls.append((float(T[i]), last - v))
                last = v
        ft = [x[0] for x in falls]
        for s in self.profile.skills:
            if s.use != "buff" or not s.key:
                continue
            cost, secs = f0.get(f"skill.{s.name}.mp"), f0.get(f"skill.{s.name}.time_s")
            if casts is not None:
                got = list(casts.get(s.name, ()))
            else:
                got = []
                for d, _ in (pr or {}).get(s.key, []):
                    k = bisect.bisect_right(ft, d - 0.02)
                    while k < len(falls) and falls[k][0] <= d + 1.6:
                        if cost and falls[k][1] in (cost, cost - 3):
                            if not got or d - got[-1] > 2.0:
                                got.append(d)
                            break
                        k += 1
            self.casts[s.name], self.len[s.name] = sorted(got), float(secs or 0.0)
            self.cool[s.name] = bool(f0.get(f"skill.{s.name}.cooldown_s"))

    def _f(self, active: tuple):
        if active not in self._facts:
            from neuro.track import facts as registry
            f = registry.base()
            registry.add_profile(f, self.profile, active=active)
            self._facts[active] = f
        return self._facts[active]

    def active(self, t: float) -> tuple:
        out = []
        for name, c in self.casts.items():
            if not c:
                continue
            if t < c[0]:
                if not self.cool[name]:
                    out.append(name)
                continue
            if t - c[bisect.bisect_right(c, t) - 1] < self.len[name]:
                out.append(name)
        return tuple(out)

    def facts(self, t: float):
        return self._f(self.active(t))

    def at(self, t: float) -> tuple:
        if self.const is not None:
            return self.const
        f = self.facts(t)
        return float(f["us.swing_s"]), float(f["us.air_s"])


# ==================================================================================================== the cut
def cut(keys: list, key_role: dict, state, t0: float | None = None, t1: float | None = None) -> dict:
    """A key stream read as gestures (the module's text). `keys`: [{"t", "key", "down"}] sorted; `key_role`: key ->
    role (gestures.roles_of, turned round); `state.at(t)` -> (swing, air time). Only gestures whose anchor lies in
    [t0, t1) are kept. -> {"gestures": [...by time], "walks": [...], "uds": [...], "other": n}; a walk press of
    "walks": `dn` = who presses it (lead / tap / hold / turn: drawn with the press before), `up` = who lets it go
    (wup / tap / hold / turn: drawn with the press after), `g` = the gesture's index."""
    pr = {k: [[a, b if b is not None else a + 0.1] for a, b in v] for k, v in presses(keys).items()}
    by = collections.defaultdict(list)
    for k, v in pr.items():
        r = key_role.get(k)
        if r is not None:
            by[r] += [(a, b, r) for a, b in v]
    for r in by:
        by[r].sort()
    A, J = by.get("attack", []), by.get("jump", [])
    W = sorted((a, b, r) for r in WALK for a, b, _ in by.get(r, []))
    U = sorted((a, b, r) for r in UPDOWN for a, b, _ in by.get(r, []))
    wd = [w[0] for w in W]
    jd = [j[0] for j in J]

    spans = {id(lst): (np.array([x[0] for x in lst]), np.array([x[1] for x in lst])) for lst in (W, U)}

    def _down_at(lst, t):                                # the presses of `lst` down at t
        a_, b_ = spans[id(lst)]
        return [lst[i] for i in np.nonzero((a_ < t) & (b_ > t))[0]]

    G = []
    # ---------------- the attack key: heads and their double taps, chords, holds
    taken, head = {}, None
    for i, (a, b, _) in enumerate(A):
        lo = bisect.bisect_left(jd, a - CHORD_S)
        cand = [(abs(a - jd[n]), n) for n in range(lo, len(jd)) if jd[n] <= a + CHORD_S and n not in taken]
        # a press that does nothing: inside the head's swing and let go before its end (the game ignores a key-down
        # during a swing) - a double tap (under 0.3 s after the attack press before it), or a later one with no jump
        # press of its own. It stays with the head's instance
        if head is not None and head["kind"] != "held_shot" and b < head["ta"] + head["sw"] \
                and (a - A[i - 1][0] < DOUBLE_S or not cand):
            head.setdefault("x", []).append([a - head["t"], b - a])
            continue
        sw, air = state.at(a)
        j = None
        if cand:
            j = min(cand)[1]
            taken[j] = True
        g = {"sw": sw, "air": air}
        if j is not None:
            g.update(t=J[j][0], off=a - J[j][0], jh=J[j][1] - J[j][0])
        else:
            g.update(t=a)
        if b - a >= HELD_S:
            n = 1 + int((b - a) // sw)
            g.update(kind="held_shot", n=n, ex=(b - a) / sw - (n - 1), ah=b - a, chord=1 if j is not None else 0)
        else:
            g.update(kind="jump_shot" if j is not None else "ground_shot", ah=b - a)
        g["ta"] = a
        G.append(g)
        head = g
    helds = []                                             # a key kept down is the brain's (`hold`), no gesture
    for n, (a, b, _) in enumerate(J):
        if n in taken:
            continue
        if b - a >= HELD_S:                                # the jump key held: hop after hop while it is down
            helds.append((a, b, "jump"))
            continue
        sw, air = state.at(a)
        ud = [u for u in U if a - LEAD_S <= u[0] <= a + air]
        held_ud = [u[2] for u in _down_at(U, a)] if U else []
        g = {"kind": "jump", "t": a, "sw": sw, "air": air, "jh": b - a}
        if ud:
            g["ud"] = {"k": ud[0][2], "dn": ud[0][0] - a, "h": ud[0][1] - ud[0][0]}
        g["ctx"] = "drop" if "down" in held_ud else "rope" if ("up" in held_ud or any(u[2] == "up" for u in ud)) else None
        G.append(g)
    G.sort(key=lambda g: g["t"])
    # ---------------- what each follows, and how long after the body was free (the key log's clock)
    swing_end = landing = last_att = -1e9
    last_sw, last_kind = 0.0, None
    for g in G:
        shot = g["kind"] != "jump"
        ta = g.get("ta", g["t"])
        if last_kind == "shot" and ta - last_att < RUN_SWINGS * last_sw:
            g["after"], g["gap"] = "shot", g["t"] - max(swing_end, landing)
        elif last_kind == "jump" and AFTER_JUMP[0] <= g["t"] - landing <= AFTER_JUMP[1] * g["sw"]:
            g["after"], g["gap"] = "jump", g["t"] - landing
        free = max(swing_end, landing)
        if "jh" in g and g["t"] < free - EARLY:
            # a jump key-down before the body is free by this model: no part of a run's rhythm (inside real runs
            # the earliest is 0.035 s before - PLAN-motor part 8). Let go before that moment it does nothing by
            # the game's rule (`noop`: a second press in mid-flight); else the model is wrong there (a flight cut
            # short by a platform or a rope) or the key was held into the next jump
            g["early"] = round(free - g["t"], 4)
            g.pop("after", None)
            g.pop("gap", None)
            if g["t"] + g["jh"] < free:
                g["noop"] = True
        if shot:
            if ta >= swing_end - 1e-6:
                swing_end = ta + g.get("n", 1) * g["sw"]
            last_att, last_sw, last_kind = ta, g["sw"], "shot"
        if "jh" in g and not g.get("noop"):
            landing = (free if "early" in g else g["t"]) + g["air"]    # held past the free moment: it jumps then
            if not shot:
                last_kind = "jump"
    # ---------------- the walk keys: a gesture's own press, taps, changes of direction, the rest is the brain's
    walks = [{"k": k, "a": a, "b": b, "dn": "hold", "up": "hold"} for a, b, k in W]
    for gi, g in enumerate(G):
        ta = g.get("ta", g["t"])
        lo, hi = bisect.bisect_left(wd, g["t"] - LEAD_S), bisect.bisect_right(wd, max(g["t"], ta))
        own = [n for n in range(lo, hi) if walks[n]["dn"] == "hold"]
        last = bisect.bisect_right(wd, ta) - 1
        g["side"] = W[last][2] if last >= 0 else None
        held = [w[2] for w in _down_at(W, g["t"])] if W else []
        g["walk"] = 1 if held else 0
        before = list(held)                                # ... held by a press that is not the gesture's own
        if own:
            n = own[-1]
            w = walks[n]
            w["dn"], w["g"] = "lead", gi
            g["lead"], g["side"] = g["t"] - w["a"], w["k"]
            if w["k"] in before and w["a"] < g["t"] < w["b"]:
                before.remove(w["k"])
            if w["b"] <= g["t"] + g["air"] + 0.1:
                g["wup"], w["up"] = w["b"] - g["t"], "wup"
        g["moving"] = bool((g.get("side") in before) or ("lead" in g and "wup" not in g))
        if g["kind"] == "jump" and g.get("ctx") is None:
            g["ctx"] = "travel" if g["walk"] else "stand"
    # ---------------- the backward jump-shot (PLAN-utility step 2a; the KEYS rule - the user, 2026-12-12): a chord
    # whose walk key AWAY from the side shot (B) is down at the jump key-down while the side's own (A) goes down one
    # game frame or more after it (BACK_AFTER_S) and before the attack. A's press is the gesture's; so is B's when it
    # went down BACK_LEAD_S before the jump or
    # less (else it was held walking away: the context `walk` 1, no `bd` - the gesture only lets it go). Its times,
    # from the jump key-down: `bd`, `ad`, `bo` = B's up after A's down, `wh` = A's hold, `aa` = the attack after A's down
    for gi, g in enumerate(G):
        if g["kind"] != "jump_shot":
            continue
        na = bisect.bisect_right(wd, g["ta"]) - 1
        if na < 0 or not g["t"] + BACK_AFTER_S <= walks[na]["a"] < g["ta"]:
            continue
        a_ = walks[na]
        nb = next((n for n in range(na - 1, -1, -1) if walks[n]["k"] == OTHER[a_["k"]]
                   and walks[n]["a"] < g["t"] < walks[n]["b"]), None)
        if nb is None:
            continue
        b_ = walks[nb]
        for k in ("lead", "wup", "tgap", "moving"):
            g.pop(k, None)
        fresh = b_["a"] >= g["t"] - BACK_LEAD_S
        g.update(kind="back_shot", side=a_["k"], walk=0 if fresh else 1, ad=a_["a"] - g["t"], bo=b_["b"] - a_["a"],
                 wh=a_["b"] - a_["a"], aa=g["ta"] - a_["a"])
        if fresh:
            g["bd"] = b_["a"] - g["t"]
            b_["dn"], b_["g"] = "back", gi
        b_["up"], b_["back_g"] = "back", gi
        a_["dn"], a_["up"], a_["g"] = "back", "back", gi
    T = []                                                 # taps and turns
    for n, w in enumerate(walks):
        if w["dn"] == "hold" and w["b"] - w["a"] < TAP_S:
            w["dn"] = w["up"] = "tap"
            w["g"] = len(G) + len(T)
            T.append({"kind": "tap", "t": w["a"], "h": w["b"] - w["a"], "side": w["k"]})
        p = walks[n - 1] if n else None
        if p is not None and p["k"] != w["k"] and abs(w["a"] - p["b"]) < TURN_S and w["dn"] != "back":
            w["tgap"] = w["a"] - p["b"]
            if p["up"] == "hold":                          # the old key's up is drawn with the new key's down
                p["up"] = "turn"
                w["turn"] = True
                if w["dn"] == "lead":
                    G[w["g"]]["tgap"] = w["tgap"]
    turns = [{"kind": "turn", "t": min(w["a"], w["a"] - w["tgap"]), "g": w["tgap"]} for w in walks if "tgap" in w]
    # ---------------- loot, potions, buffs, the other role keys
    X = []
    Z = by.get("loot", [])
    i = 0
    while i < len(Z):
        j = i
        while j + 1 < len(Z) and Z[j + 1][0] - Z[j][0] < BURST_S:
            j += 1
        X.append({"kind": "loot", "t": Z[i][0], "n": j - i + 1, "h": [b - a for a, b, _ in Z[i:j + 1]],
                  "g": [Z[n + 1][0] - Z[n][0] for n in range(i, j)], "walk": 1 if _down_at(W, Z[i][0]) else 0})
        i = j + 1
    for r, v in by.items():
        fam = family(r)
        if fam == "pot":
            for a, b, _ in v:
                jl = bisect.bisect_right(jd, a) - 1
                aj = a - jd[jl] if jl >= 0 else None
                _, air = state.at(a)
                p = {"kind": "pot", "t": a, "role": r, "h": b - a,
                     "ctx": "flight" if aj is not None and aj <= air else "walk" if _down_at(W, a) else "stand"}
                if aj is not None and aj <= 1.5:
                    p["aj"] = aj
                X.append(p)
        elif fam == "buff":
            i = 0
            while i < len(v):
                j = i
                while j + 1 < len(v) and v[j + 1][0] - v[j][0] < BUFF_S:
                    j += 1
                X.append({"kind": "buff", "t": v[i][0], "role": r, "n": j - i + 1, "h": [b - a for a, b, _ in v[i:j + 1]],
                          "g": [v[n + 1][0] - v[n][0] for n in range(i, j)]})
                i = j + 1
        elif r == "basic" or r.startswith("skill:"):
            X += [{"kind": "basic", "t": a, "role": r, "h": b - a} for a, b, _ in v]
    n_body = len(G)
    # a jump press that does nothing, made in the flight of the gesture before it: that gesture's own (`xj`, as an
    # attack key's double tap is `x`) - kept in the instance; the Motor plays it only when told to (config
    # Motor.noop_jumps: the gate allows no jump key-down before the body is free)
    last = None
    for g in G:
        if g["kind"] == "jump" and g.get("noop") and last is not None and g["t"] - last["t"] < last["air"]:
            last.setdefault("xj", []).append([g["t"] - last["t"], g["jh"]])
        elif "jh" in g and not g.get("noop"):
            last = g
    allg = G + T + turns + X
    for i, g in enumerate(allg):
        g["i"] = i                                         # (a walk press's `g` points here: G then T keep their places)
        if "sw" not in g:
            g["sw"] = state.at(g["t"])[0]                  # every instance keeps the state it was made in (E7)
    inside = lambda t: (t0 is None or t >= t0) and (t1 is None or t < t1)   # noqa: E731
    out = sorted((g for g in allg if inside(g["t"])), key=lambda g: g["t"])
    other = sum(1 for e in keys if e["down"] and e["key"] not in key_role and e["key"] not in ("f7", "f8") and inside(e["t"]))
    return {"gestures": out, "walks": [w for w in walks if inside(w["a"])],
            "uds": [u for u in sorted(U + helds) if inside(u[0])], "other": other, "n_body": n_body}


# ==================================================================================================== the fit
KEEP = {"jump_shot": ("sw", "walk", "after", "gap", "off", "jh", "ah", "x", "xj", "lead", "tgap", "wup"),
        "back_shot": ("sw", "walk", "after", "gap", "off", "jh", "ah", "x", "xj", "bd", "ad", "bo", "wh", "aa"),
        "held_shot": ("sw", "walk", "chord", "after", "gap", "off", "jh", "n", "ex", "lead", "tgap", "wup"),
        "ground_shot": ("sw", "walk", "after", "gap", "ah", "x", "lead", "tgap", "wup"),
        "jump": ("sw", "walk", "after", "gap", "jh", "ctx", "ud", "xj", "lead", "tgap", "wup"),
        "tap": ("sw", "h"), "turn": ("sw", "g"), "loot": ("sw", "walk", "n", "h", "g"),
        "pot": ("sw", "role", "h", "ctx", "aj"),
        "buff": ("sw", "role", "n", "h", "g"), "basic": ("sw", "role", "h")}


def _round(v):
    if isinstance(v, float):
        return round(v, 4)
    if isinstance(v, list):
        return [_round(x) for x in v]
    if isinstance(v, dict):
        return {k: _round(x) for k, x in v.items()}
    return v


def instance(g: dict, src: int) -> dict:
    d = {"s": src, "t": round(g["t"], 3)}
    for k in KEEP[g["kind"]]:
        if g.get(k) is not None:
            d[k] = _round(g[k].split(":")[0] if k == "role" and g["kind"] == "pot" else g[k])
    return d


def acf(seqs: list, lags=range(1, 7), log: bool = True) -> dict:
    """The correlation of log holds k presses apart, over sequences of one key's holds: {k: (r, n pairs)}.
    `log` False: the values as they are (scores)."""
    out = {}
    f = math.log if log else float
    for k in lags:
        x = [f(s[i]) for s in seqs for i in range(len(s) - k) if not log or (s[i] > 0 and s[i + k] > 0)]
        y = [f(s[i + k]) for s in seqs for i in range(len(s) - k) if not log or (s[i] > 0 and s[i + k] > 0)]
        if len(x) >= 30:
            out[k] = (float(np.corrcoef(x, y)[0, 1]), len(x))
    return out


def speed_scores(body: list) -> list:
    """The body gestures of one stretch, in time order -> each one's speed score as the library ranks it: the
    standard score of its log hold among the stretch's gestures of its kind (a chord: of its two holds together,
    scaled back to one standard deviation). A kind with under 8 gestures there is left out. A backward jump-shot is
    a chord here (PLAN-utility step 2a: the re-cut moves no tempo)."""
    z = {}
    for kinds, fields in ((("jump_shot", "back_shot"), ("jh", "ah")), (("jump",), ("jh",)), (("ground_shot",), ("ah",))):
        gs = [g for g in body if g["kind"] in kinds]
        if len(gs) < 8:
            continue
        cols = []
        for f in fields:
            v = np.log([max(g[f], 1e-3) for g in gs])
            cols.append((v - v.mean()) / (v.std() or 1.0))
        s = np.sum(cols, axis=0)
        s = s / (s.std() or 1.0)
        for g, x in zip(gs, s):
            z[id(g)] = float(x)
    return [z[id(g)] for g in body if id(g) in z]


def tempo_fit(a: dict) -> dict:
    """c, phi of c x phi^k least-squares fitted to the correlations at k = 1.. presses apart (phi 0.30..0.98)."""
    if 1 not in a or a[1][0] <= 0.03:
        return {"c": 0.0, "phi": 0.0}
    ks = sorted(a)
    r = np.array([a[k][0] for k in ks])
    best = None
    for phi in np.arange(0.30, 0.981, 0.01):
        p = phi ** np.array(ks, float)
        c = float(np.clip((r * p).sum() / (p * p).sum(), 0.0, 0.9))
        err = float(((r - c * p) ** 2).sum())
        if best is None or err < best[0]:
            best = (err, c, float(phi))
    return {"c": round(best[1], 3), "phi": round(best[2], 2)}


def parse_cap(s: str) -> tuple:
    if "@" not in s:
        return s, None
    cap, iv = s.rsplit("@", 1)
    a, b = iv.split("-")
    return cap, (float(a), float(b))


def load(cap: str):
    """(the Cap, key -> role, the State) of a capture, its recorded character required."""
    from capload import Cap
    c = Cap(cap)
    if c.profile is None:
        raise SystemExit(f"{cap}: no file of profiles/recorded/ names this capture - refused (PLAN-motor E3)")
    key_role = {k: r for r, k in roles_of(c.profile).items()}
    return c, key_role, State(c)


def fit(sources: list, name: str) -> dict:
    """`sources`: [(capture, (t0, t1) or None[, kinds])] -> the style file's dict. A source with `kinds` gives only
    those gestures' instances - nothing of its tempo, hand table or device (HANDS_ONLY: a capture made to show one
    move, PLAN-utility step 2a)."""
    gestures = collections.defaultdict(list)
    seqs = collections.defaultdict(list)                   # family -> [one key's holds in a stretch, in order]
    hand_seqs = []                                         # [a stretch's body gestures' speed scores, in order]
    hand = collections.defaultdict(lambda: [0, 0])
    src, dev = [], []
    loaded = {}
    for si, (cap, iv, *only) in enumerate(sources):
        only = only[0] if only else None
        if cap not in loaded:
            loaded[cap] = load(cap)
        c, key_role, state = loaded[cap]
        t0, t1 = iv if iv else (c.stay["t"][0], c.stay["t"][1] + 1e-6)
        res = cut(c.keys, key_role, state, t0, t1)
        for g in res["gestures"]:
            if only is not None and g["kind"] not in only:
                continue
            if not (g["kind"] == "jump" and g.get("noop")):    # a jump press that does nothing is no gesture of the
                gestures[g["kind"]].append(instance(g, si))    # Motor's (no jump key-down before the body is free)
        if only is not None:
            src.append({"cap": cap, "t": [round(t0, 1), round(t1, 1)], "character": c.profile.name, "kinds": list(only),
                        "recorded": c.profile.path.name if c.profile.path else None, "weapon": c.profile.weapon,
                        "minutes": round((t1 - t0) / 60, 2), **{k: sum(1 for g in res["gestures"] if g["kind"] == k)
                                                                 for k in only}})
            continue
        hand_seqs.append(speed_scores([g for g in res["gestures"] if g["kind"] in ("jump_shot", "back_shot", "jump",
                                                                                   "ground_shot") and not g.get("noop")]))
        ev = [e for e in c.keys if t0 <= e["t"] < t1]
        fam_of = {k: family(r) for k, r in key_role.items()}
        pr = presses(ev)
        for k, v in pr.items():
            if fam_of.get(k):
                seqs[fam_of[k]].append([b - a for a, b in v if b is not None])
        down = {}
        for e in ev:                                       # the hand table: a key-down of family R while H is down
            f = fam_of.get(e["key"])
            if f is None:
                continue
            if e["down"]:
                if e["key"] in down:
                    continue
                held = {fam_of[k] for k in down}
                hand[f"{f}|n"][0] += 1
                if not held:
                    hand[f"{f}|nothing"][0] += 1
                for h in held:
                    hand[f"{f}|{h}"][0] += 1
                down[e["key"]] = e["t"]
            else:
                down.pop(e["key"], None)
        ts = np.array([e["t"] for e in ev])
        gd = grid_diffs(ts)[0] if len(ts) > 30 else (None, None)
        d = np.diff(np.sort(ts))
        near = np.zeros(len(ts), bool)
        if len(d):
            near[1:] |= d < 0.001
            near[:-1] |= d < 0.001
        early = [g for g in res["gestures"] if "early" in g]
        src.append({"cap": cap, "t": [round(t0, 1), round(t1, 1)], "character": c.profile.name,
                    "jump_presses": sum(1 for g in res["gestures"] if "jh" in g), "jump_before_free": len(early),
                    "jump_noop": sum(1 for g in early if g.get("noop")),
                    "recorded": c.profile.path.name if c.profile.path else None, "weapon": c.profile.weapon,
                    "minutes": round((t1 - t0) / 60, 2), "events": len(ev), "other_keys": res["other"],
                    "buff_casts": {k: len([x for x in v if t0 <= x < t1]) for k, v in state.casts.items()}})
        dev.append({"period_ms": gd[1], "R_gaps": None if gd[0] is None else round(gd[0], 3),
                    "one_report": round(float(near.mean()), 4) if len(ts) else None, "events": len(ev)})
    fams = sorted({k.split("|")[0] for k in hand})
    table = {}
    for f in fams:
        n = hand[f"{f}|n"][0]
        for h in ("jump", "attack", "loot", "pot", "buff", "walk", "updown", "nothing"):
            table[f"{f}|{h}"] = [hand[f"{f}|{h}"][0], n]
    tempo = {}
    for f, s in seqs.items():
        a = acf(s)
        tempo[f] = {"r": {str(k): round(v[0], 3) for k, v in a.items()}, "n": a.get(1, (0, 0))[1], **tempo_fit(a)}
    # the hand's one tempo under the body gestures (the jump and the attack key): fitted to the speed scores the
    # library ranks its instances by, one body gesture against the next ones
    a = acf(hand_seqs, log=False)
    tempo["hand"] = {"r": {str(k): round(v[0], 3) for k, v in a.items()}, "n": a.get(1, (0, 0))[1], **tempo_fit(a)}
    ev_n = sum(d["events"] for d in dev) or 1
    device = {"period_ms": collections.Counter(d["period_ms"] for d in dev).most_common(1)[0][0],
              "R_gaps": round(sum((d["R_gaps"] or 0) * d["events"] for d in dev) / ev_n, 3),
              "one_report": round(sum((d["one_report"] or 0) * d["events"] for d in dev) / ev_n, 4),
              "by_source": dev}
    return {"name": name, "made_by": "tools/brain/style_fit.py (PLAN-motor step M2)", "sources": src, "device": device,
            "gestures": {k: sorted(v, key=lambda i: (i["s"], i["t"])) for k, v in gestures.items()},
            "tempo": tempo, "reaction": {"default": dict(REACTION)}, "hand": table}


def summary(style: dict) -> str:
    lines = [f"style {style['name']}: {len(style['sources'])} stretches, "
             f"{sum(s['minutes'] for s in style['sources']):.1f} minutes; device {style['device']['period_ms']} ms "
             f"(R {style['device']['R_gaps']}, one report {100 * style['device']['one_report']:.1f} %)"]
    for k, v in sorted(style["gestures"].items(), key=lambda kv: -len(kv[1])):
        tiers = collections.Counter(round(i["sw"], 2) for i in v if "sw" in i)
        extra = ""
        if k in ("jump_shot", "ground_shot", "held_shot", "jump"):
            extra = (f"; after a shot {sum(1 for i in v if i.get('after') == 'shot')}, after a jump "
                     f"{sum(1 for i in v if i.get('after') == 'jump')}; own walk press {sum(1 for i in v if 'lead' in i)} "
                     f"(let go in it {sum(1 for i in v if 'wup' in i)}, a turn {sum(1 for i in v if 'tgap' in i)}); "
                     f"double taps {sum(len(i.get('x', ())) for i in v)}")
        lines.append(f"  {k:12s} {len(v):5d}" + (f"  by swing {dict(sorted(tiers.items()))}" if tiers else "") + extra)
    lines.append("  tempo (c, phi; r at 1 press apart, n): " + ", ".join(
        f"{f} {t['c']}, {t['phi']} ({t['r'].get('1', '-')}, {t['n']})" for f, t in sorted(style["tempo"].items())))
    never = [k for k, (a, n) in style["hand"].items() if n >= 50 and a / n < 0.005 and not k.endswith("|nothing")]
    lines.append("  the hand never (under 0.5 % of 50 or more presses): " + ", ".join(sorted(never)))
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("caps", nargs="*")
    ap.add_argument("--set", choices=("fit", "all"), default=None)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.set == "fit":
        st = stretches()
        sources = [(st[n][0], iv) for n in FIT for iv in st[n][1]] + list(HANDS_ONLY)
    elif a.set == "all":
        sources = [(c, None) for c in CAPS.values()]
    else:
        sources = [parse_cap(s) for s in a.caps]
    if not sources:
        raise SystemExit("no capture given")
    out = Path(a.out)
    style = fit(sources, out.stem)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(style, separators=(",", ":")), encoding="utf-8")
    print(summary(style))
    print(f"-> {out} ({out.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
