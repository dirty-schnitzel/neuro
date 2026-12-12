"""PLAN-motor.md step M2 (E5): THE RE-SYNTHESIS HARNESS - a stretch of the user's own play is read as intents
(style_fit.cut: a jump-shot here in this context, a loot burst of 7 there, a walk key from t1 to t2), a scripted
"brain" hands them to the Motor ONLY AT TICKS, 30 a second, as the live brain will, the Motor plays them on a fake
clock (no grid anywhere), and the key stream that comes out is held against the stretch's own keys (likeness.py).

    python tools/brain/resynth.py grade [--style FILE] [--seeds 1 2 3] [--only REF3 ...]   # step M2's gate, offline
    python tools/brain/resynth.py final [--style FILE]       # the final state (Speed 140, Jump 120): arithmetic only
    python tools/brain/resynth.py landing                    # JJ2's landings predicted from every second frame
    python tools/brain/resynth.py cost [--style FILE]        # what a draw costs
    python tools/brain/resynth.py run STRETCH [--driver new|old] [--seed N]   # one stretch -> keys.jsonl, ticks.jsonl

The stretches and which are fitted and graded: style_fit.stretches / FIT / GRADE (E5 c). Each graded stretch is
re-synthesized with the facts of its own recorded state - the swing and the air time with the buffs that ran then -
on the key log's clock (no key -> picture lag: `us.takeoff_lag_s` = 0).

THE SCRIPTED BRAIN (what stands in for PLAN-utility's):
- a body gesture that FOLLOWS another (the cut's `after`: its attack key-down under 1.6 swings after the last, or
  from 0.3 s before a jump's landing to 0.6 swings after it: style_fit.AFTER_JUMP) is asked with `anchor=("free", None)` as soon as the one before it is asked:
  the Motor times it from the body's free moment + its own drawn gap, so the rhythm of a run is the Motor's;
- every other gesture (the first of a run, a loot burst, a potion, a buff, a tap) is asked with `anchor=None` at
  the last tick before its own time less the reaction's median, so the Motor's reaction puts its first key near
  the user's;
- a walk or climb key the user held is `hold()` at its own times; a change of direction is ONE `hold()` call (the
  Motor draws the turn's gap); a walk press a gesture owns (the cut's `lead`) is the gesture's.
`--driver old`: the same presses through today's KeyDriver's verbs as brain v2 calls them (tap(key, its nominal
length), hold(keys)), its thread waking on Windows' 15.6 ms timer - the "before" number.

Outputs: F:\\dev\\maple-corpus\\work\\motor\\m2\\ (grade.json, grade.md, final.json, landing.json, cost.json, the
streams in streams\\).
"""
from __future__ import annotations

import argparse
import bisect
import json
import math
import random
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.append(str(HERE))
import likeness as L  # noqa: E402
from style_fit import CAPS, FIT, GRADE, cut, load, stretches  # noqa: E402
from neuro.config import Humanize  # noqa: E402
from neuro.config import Motor as MotorCfg  # noqa: E402
from neuro.humanize import Humanizer  # noqa: E402
from neuro.motor import gestures as G  # noqa: E402
from neuro.motor.library import Library  # noqa: E402
from neuro.motor.motor import EPS, INF, Motor  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\motor\m2")
STYLE = ROOT / "styles" / "yoav-thief-m2fit.json"
P = 1 / 30                              # the bot looks 30 times a second
PROC = (0.020, 0.0016, 0.016, 0.030)    # the tick's own time, s: mean, sd, least, most (M1's live run: perception
#                                         18 / 20 / 22 ms at p10 / p50 / p90)
DRY = {"REF1": ("REF2", "REF4", "REF5", "REF7", "REF8"), "JJ2-1": ("JJ2-3",), "M1": ("M3",)}
TIMER = 0.0156                          # Windows' timer: the KeyDriver's thread wakes on it (measurement 3)
V2 = {"attack": 0.088, "jump": 0.17, "loot": 0.09, "buff": 0.09}    # brain v2's nominal press lengths (combat.py
#                                         PRESS_S, moves.py JUMP_TAP, keys.py's example); potions 0.06-0.12, a walk
#                                         tap 0.04-0.08 (reflexes.py, combat.py)


class FactsAt:
    """The recorded character's facts at the fake clock's time, on the key log's clock (no picture lag)."""

    def __init__(self, state, clock, override: dict | None = None):
        self.state, self.clock, self.override = state, clock, override or {}

    def get(self, name, default=None):
        if name in self.override:
            return self.override[name]
        if name == "us.takeoff_lag_s":
            return 0.0
        return self.state.facts(self.clock()).get(name, default)


# ==================================================================================================== the script
def intent_of(g: dict):
    side, step = g.get("side"), "lead" in g
    k = g["kind"]
    if k == "jump_shot":
        return G.JumpShot(side, bool(g.get("moving")), step)
    if k == "back_shot":
        return G.BackShot(side)
    if k == "held_shot":
        return G.HeldShot(side, int(g["n"]), bool(g.get("chord")), step)
    if k == "ground_shot":
        return G.GroundShot(side, step)
    if k == "jump":
        return G.Jump(side, bool(g.get("moving")), step, g["ctx"] if g.get("ctx") in ("rope", "drop") else None)
    if k == "tap":
        return G.Turn(g["side"])
    if k == "loot":
        return G.LootBurst(int(g["n"]))
    if k == "buff":
        return G.BuffCast(g["role"], int(g["n"]))
    if k in ("pot", "basic"):
        return G.Tap(g["role"])
    return None


def acts_of(res: dict) -> list:
    """The cut of a stretch -> what the brain does, by the user's own time: [{"t", "kind": play | hold+ | hold- |
    swap, ...}]. A `play` act: `keep` = a walk key its gesture leaves down (the brain holds it from there), `drops` =
    one its turn lets go."""
    acts, carried = [], {}
    walks = res["walks"]
    for n, w in enumerate(walks):
        prev = walks[n - 1] if n else None
        turn = bool(w.get("turn")) and prev is not None and prev["up"] == "turn"
        if w["dn"] == "hold":
            # a key held walking away that a backward jump-shot lets go (`back_g`): that shot waits for it (run_motor)
            mine = {"back_g": w["back_g"]} if w["up"] == "back" and "back_g" in w else {}
            if turn:
                acts.append({"t": min(prev["b"], w["a"]), "kind": "swap", "old": prev["k"], "new": w["k"], **mine})
            else:
                acts.append({"t": w["a"], "kind": "hold+", "k": w["k"], **mine})
        else:
            c = carried.setdefault(w["g"], {})
            if w["dn"] == "lead" and w["up"] in ("hold", "turn"):
                c["keep"] = w["k"]
            if turn:
                c["drops"] = prev["k"]
        if w["up"] == "hold":
            acts.append({"t": w["b"], "kind": "hold-", "k": w["k"]})
        elif w["up"] == "back" and w["dn"] != "back":      # held walking away: a backward jump-shot lets it go
            carried.setdefault(w["back_g"], {})["drops"] = w["k"]
    for a, b, k in res["uds"]:
        acts += [{"t": a, "kind": "hold+", "k": k}, {"t": b, "kind": "hold-", "k": k}]
    for g in res["gestures"]:
        if g["kind"] == "turn" or (g["kind"] == "jump" and g.get("noop")):
            continue                                       # (a jump press that does nothing: the Motor makes none)
        if g["kind"] == "back_shot":                       # its first key: B's own press
            first = g["t"] + min(0.0, g.get("bd", 0.0))
        else:
            first = g["t"] - (max(0.0, g["lead"]) + max(0.0, g.get("tgap", 0.0)) if "lead" in g else 0.0)
        acts.append({"t": first, "kind": "play", "g": g, **carried.get(g["i"], {})})
    return sorted(acts, key=lambda a: a["t"])


# ==================================================================================================== the Motor's run
def run_motor(acts: list, state, style: dict, roles: dict, t0: float, t1: float, seed: int = 1, humanize: bool = True,
              override: dict | None = None, smooth: float | None = None) -> dict:
    """The acts of [t0, t1) through the Motor on a fake clock, handed only at ticks. -> {"keys": [{"t", "key",
    "down"}], "ticks": [the frames' times], "played": [(kind, its jump and attack event times)], "handles": [...],
    "refused": n}."""
    lib = Library(style, seed=seed, humanize=humanize, smooth=MotorCfg().smooth if smooth is None else smooth)
    now = [t0 - 1.0]
    sent = []
    m = Motor(lambda key, up: sent.append({"t": now[0], "key": key, "down": not up}), lambda: True,
              Humanizer(0.0, seed), Humanize(seed=seed), clock=lambda: now[0], style=lib, roles=roles,
              facts=FactsAt(state, lambda: now[0], override), period=P)
    m.keys.repeat = None
    rng = random.Random(seed + 7)
    react = lib.reaction_median() if humanize else 0.0
    lead_hold = (P + PROC[0] + EPS) if humanize else PROC[0] + EPS
    plays = sorted((a for a in acts if a["kind"] == "play"), key=lambda a: a["t"])
    holds = sorted((a for a in acts if a["kind"] != "play"), key=lambda a: a["t"])
    # a backward jump-shot made walking away waits for its away key to be handed over as held (`back_g`): asked
    # before it - one that follows a shot is asked once that shot has begun -, the Motor would plan B's own press and
    # the held key handed later would keep that press down with nothing to let it go (PLAN-utility step 2a). The
    # live brain hands nothing between a gesture asked and its end (nothing is re-planned in the air)
    waiting = {a["back_g"] for a in holds if "back_g" in a}

    def advance(until):
        while True:
            nxt = m.keys.pump(now[0])
            if nxt is None or nxt > until:
                break
            now[0] = max(now[0], nxt)
        now[0] = until

    held, ticks, played, handles, refused = set(), [], [], [], 0
    jk, ak = roles.get("jump"), roles.get("attack")
    body_t = -INF                                          # when the last body gesture asked begins (the bot's clock)
    lags_t, lags = [], []                                  # the body gestures asked: the user's time, the bot's less it

    def lag_at(t):
        """How far the bot runs from the user around the user's time t: by the nearest body gesture asked so far
        (within 3 s) - a held key moves with the gestures around it."""
        n = bisect.bisect_left(lags_t, t)
        best = min((x for x in (n - 1, n) if 0 <= x < len(lags_t)), key=lambda x: abs(lags_t[x] - t), default=None)
        return lags[best] if best is not None and abs(lags_t[best] - t) < 3.0 else 0.0
    i = j = k = 0
    while t0 + k * P <= t1 + 3.0:
        tk = t0 - 1.0 + k * P
        proc = min(max(rng.gauss(PROC[0], PROC[1]), PROC[2]), PROC[3]) if humanize else PROC[0]
        advance(tk + proc)
        m.tick(tk)
        ticks.append(tk)
        # the gestures, in the user's order: one that follows the last is asked once that one has begun; any other
        # at its own time less the reaction's median
        while i < len(plays):
            a = plays[i]
            g = a["g"]
            follows = bool(g.get("after"))
            if ((body_t > tk) if follows else (a["t"] - react > tk)) or (g["kind"] == "back_shot" and g["i"] in waiting):
                break
            i += 1
            h = m.play(intent_of(g), ("free", None) if follows else None)
            if h.refused:
                refused += 1
                continue
            if a.get("drops"):
                held.discard(a["drops"])
            if g["kind"] == "back_shot":                   # both walk keys are the gesture's now (as the live
                held -= {roles.get(k, k) for k in G.WALK}  # brain's Combat lets its walk go: PLAN-utility step 2a)
            if a.get("keep"):
                held.add(a["keep"])
            handles.append((g, h))
            if g["kind"] in ("jump_shot", "back_shot", "ground_shot", "held_shot", "jump"):
                body_t = h.t
                lags_t.append(g["t"])
                lags.append(h.t - g["t"])
            ts = sorted(x for e in h.presses if e[4] in (jk, ak) and e[1] < INF for x in e[:2])
            played.append((g["kind"], ts))
        # the held keys, at the user's own times moved with the gestures around them
        while j < len(holds) and holds[j]["t"] + lag_at(holds[j]["t"]) - lead_hold <= tk:
            a = holds[j]
            j += 1
            if a["kind"] == "swap":
                held.discard(a["old"])
                held.add(a["new"])
            else:
                (held.add if a["kind"] == "hold+" else held.discard)(roles.get(a["k"], a["k"]))
            waiting.discard(a.get("back_g"))
            m.hold(set(held))
        k += 1
    m.hold(set())
    advance(now[0] + 2.0)
    m.release_all()
    return {"keys": sent, "ticks": ticks, "played": played, "handles": handles, "refused": refused, "draws": lib.draws}


# ==================================================================================================== the KeyDriver's
def run_keydriver(res: dict, key_role: dict, roles: dict, t0: float, t1: float, seed: int = 1) -> dict:
    """The same presses through today's KeyDriver (runtime/keys.py) as brain v2 calls it: every press of the
    user's a `tap(key, its nominal length)` asked at the tick before it, the held walk and climb keys `hold`; its
    thread wakes on Windows' 15.6 ms timer."""
    from keys_anatomy import presses
    from neuro.runtime.keys import KeyDriver
    now = [t0 - 1.0]
    sent, down = [], set()

    def send(key, up):
        if up != (key in down):                            # its own repeat of a held key: no key event of the stream
            return
        (down.discard if up else down.add)(key)
        sent.append({"t": now[0], "key": key, "down": not up})
    hz = Humanizer(Humanize().jitter, seed)
    kd = KeyDriver(send, lambda: True, hz, Humanize(seed=seed), clock=lambda: now[0])
    rng = random.Random(seed + 7)
    acts = []
    for w in res["walks"]:
        if w["b"] - w["a"] < 0.2:
            acts.append((w["a"], "tap", w["k"], None))
        else:
            acts += [(w["a"], "hold+", w["k"], None), (w["b"], "hold-", w["k"], None)]
    kept = set()                                           # (a jump key held for seconds: `hold`, as the rest)
    for a, b, k in res["uds"]:
        acts += [(a, "hold+", roles.get(k, k), None), (b, "hold-", roles.get(k, k), None)]
        kept.add((roles.get(k, k), a))
    skip = set(G.WALK + G.UPDOWN)
    for key, v in presses(res["keys"]).items():
        r = key_role.get(key)
        if r is None or r in skip:
            continue
        acts += [(a, "tap", key, r) for a, b in v if t0 <= a < t1 and (key, a) not in kept]
    lead = P / 2 + PROC[0] + 0.0175                        # the tick's phase, its own time, the reaction pause's mean
    acts.sort(key=lambda a: a[0])
    phase = rng.uniform(0, TIMER)
    state = {"next": None, "last": now[0]}

    def pump():
        state["next"], state["last"] = kd.pump(now[0]), now[0]

    def advance(until):
        """Its thread: it waits for the next due time, and Windows wakes it on the timer's next tick; with something
        already due that it cannot do yet (a tap behind its own key's last press) it does not wait at all."""
        while True:
            wait = 0.05 if state["next"] is None else max(0.0, min(0.05, state["next"] - state["last"]))
            if wait > 0:
                wake = phase + math.ceil((state["last"] + wait - phase) / TIMER - 1e-9) * TIMER
            else:
                wake = state["last"] + 0.0005
            if wake > until:
                break
            now[0] = wake
            pump()
        now[0] = until

    held, ticks, refused = set(), [], 0
    i = k = 0
    while t0 + k * P <= t1 + 3.0:
        tk = t0 - 1.0 + k * P
        advance(tk + min(max(rng.gauss(PROC[0], PROC[1]), PROC[2]), PROC[3]))
        ticks.append(tk)
        woke = False
        while i < len(acts) and acts[i][0] - lead <= tk:
            t, kind, key, role = acts[i]
            i += 1
            woke = True
            if kind == "tap":
                fam = G.family(role) if role else "walk"
                secs = (hz.between(0.04, 0.08) if fam == "walk" else hz.between(0.06, 0.12) if fam == "pot"
                        else V2.get(fam, 0.09))
                if not kd.tap(key, secs):
                    refused += 1
            else:
                (held.add if kind == "hold+" else held.discard)(key)
                kd.hold(set(held))
        if woke:
            pump()
        k += 1
    kd.hold(set())
    advance(now[0] + 2.0)
    kd.release_all()
    return {"keys": sent, "ticks": ticks, "refused": refused}


# ==================================================================================================== one stretch
_loaded: dict = {}


def stretch(name: str) -> dict:
    """A stretch of E5 (c), cut: its capture's keys, intervals, roles, state, the cut and its acts."""
    if name in _loaded:
        return _loaded[name]
    cap, iv = stretches()[name]
    if cap not in _loaded:
        _loaded[cap] = load(cap)
    c, key_role, state = _loaded[cap]
    roles = G.roles_of(c.profile)
    res = {"gestures": [], "walks": [], "uds": [], "keys": c.keys}
    for a, b in iv:
        r = cut(c.keys, key_role, state, a, b)
        for k in ("gestures", "walks", "uds"):
            res[k] += r[k]
    out = _loaded[name] = {"name": name, "cap": cap, "iv": iv, "keys": L.clip(c.keys, iv), "all_keys": c.keys,
                           "key_role": key_role, "roles": roles, "state": state, "res": res, "acts": acts_of(res)}
    return out


def synth(name: str, style: dict, seed: int = 1, driver: str = "new", **kw) -> dict:
    s = stretch(name)
    runs = []
    for a, b in s["iv"]:
        acts = [x for x in s["acts"] if a <= x["t"] < b]
        if driver == "new":
            runs.append(run_motor(acts, s["state"], style, s["roles"], a, b, seed, **kw))
        else:
            res = {**s["res"], "walks": [w for w in s["res"]["walks"] if a <= w["a"] < b],
                   "uds": [u for u in s["res"]["uds"] if a <= u[0] < b]}
            runs.append(run_keydriver(res, s["key_role"], s["roles"], a, b, seed))
    out = {k: [x for r in runs for x in r[k]] for k in runs[0] if isinstance(runs[0][k], list)}
    out["refused"] = sum(r["refused"] for r in runs)
    return out


def rhythm(s: dict, keys: list) -> dict:
    return L.steady(L.clip(keys, s["iv"]), s["roles"]["attack"], lambda t: s["state"].at(t)[0])


# ==================================================================================================== the gate
def cmd_grade(a) -> None:
    style = json.loads(Path(a.style).read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "streams").mkdir(exist_ok=True)
    result, md = {}, []
    # --dry: the same tables on FITTED stretches (the harness is debugged there; no graded stretch is read)
    todo = DRY if a.dry else GRADE
    for name, fitted in todo.items():
        if a.only and name not in a.only:
            continue
        s = stretch(name)
        kr = s["key_role"]
        S_user = L.stats(s["keys"], s["iv"], kr, L.BANK_GRID)
        W_user = L.windows(s["keys"], s["iv"], kr, L.BANK_GRID)
        S_fit, W_fit, W_fit_bot = None, [], []
        for f in fitted:
            fs = stretch(f)
            st = L.stats(fs["keys"], fs["iv"], fs["key_role"], L.BANK_GRID)
            S_fit = st if S_fit is None else L.merge(S_fit, st)
            W_fit.append(L.windows(fs["keys"], fs["iv"], fs["key_role"], L.BANK_GRID))
            if not a.no_transfer:
                W_fit_bot.append(L.windows(synth(f, style, a.seeds[0])["keys"], fs["iv"], fs["key_role"], L.BANK_GRID))
        W_fit = np.vstack(W_fit)
        old = synth(name, style, a.seeds[0], "old")
        S_old = L.stats(old["keys"], s["iv"], kr, L.BANK_GRID)
        W_old = L.windows(old["keys"], s["iv"], kr, L.BANK_GRID)
        floor_auc = L.cv_auc(W_user, W_fit)
        ry_user = rhythm(s, s["keys"])
        rec = {"stretch": name, "fitted": list(fitted), "minutes": round(sum(y - x for x, y in s["iv"]) / 60, 2),
               "floor_auc": floor_auc, "before_auc": L.cv_auc(W_old, W_user), "rhythm_user": ry_user,
               "rhythm_before": rhythm(s, old["keys"]), "user_events": len(s["keys"]), "before_events": len(old["keys"]),
               "before_refused": old["refused"], "user_device": L.device(s["keys"]), "seeds": {}}
        for seed in a.seeds:
            bot = synth(name, style, seed)
            keys = L.clip(bot["keys"], s["iv"])
            S_bot = L.stats(bot["keys"], s["iv"], kr, L.BANK_GRID)
            W_bot = L.windows(bot["keys"], s["iv"], kr, L.BANK_GRID)
            rows = L.hand_table(S_bot, S_user, S_fit, S_old)
            ry = rhythm(s, bot["keys"])
            r = {"rows": rows, "auc": L.cv_auc(W_bot, W_user), "rhythm": ry,
                 "auc_transfer": None if a.no_transfer else L.transfer_auc(np.vstack(W_fit_bot), W_fit, W_bot, W_user),
                 "tick": L.tick_phase(keys, bot["ticks"]), "blind": L.blind(keys), "device": L.device(keys),
                 "events": len(keys), "refused": bot["refused"], "windows": [len(W_bot), len(W_user), len(W_fit)],
                 "replayed": L.replayed(bot["played"], style), "played": len(bot["played"])}
            r["met"] = {"hand": all(x["met"] for x in rows if x["judged"]),
                        "auc": bool(r["auc"] <= floor_auc + 0.05),
                        "rhythm": bool(ry["median"] is not None and ry_user["median"] is not None
                                       and abs(ry["median"] - ry_user["median"]) <= 0.03),
                        "tick": r["tick"]["met"], "blind": r["blind"]["met"], "replayed": r["replayed"] == 0}
            rec["seeds"][seed] = r
            if seed == a.seeds[0]:
                (OUT / "streams" / f"{name}_bot.jsonl").write_text(
                    "\n".join(json.dumps({"t": round(e["t"], 5), "key": e["key"], "down": e["down"]}) for e in bot["keys"]),
                    encoding="utf-8")
                (OUT / "streams" / f"{name}_ticks.json").write_text(json.dumps([round(t, 5) for t in bot["ticks"]]),
                                                                    encoding="utf-8")
                (OUT / "streams" / f"{name}_before.jsonl").write_text(
                    "\n".join(json.dumps({"t": round(e["t"], 5), "key": e["key"], "down": e["down"]}) for e in old["keys"]),
                    encoding="utf-8")
        result[name] = rec
        md.append(report(rec, a.seeds))
        print(md[-1], flush=True)
    tag = ("_dry" if a.dry else "") + ("" if not a.only else "_" + "_".join(a.only))
    (OUT / f"grade{tag}.json").write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")
    (OUT / f"grade{tag}.md").write_text("\n\n".join(md) + "\n", encoding="utf-8")
    print(f"-> {OUT / ('grade' + tag + '.md')}")


def report(rec: dict, seeds: list) -> str:
    r0 = rec["seeds"][seeds[0]]
    f = lambda x: "-" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.3f}"   # noqa: E731
    lines = [f"### {rec['stretch']} ({rec['minutes']} min; fitted beside it: {', '.join(rec['fitted'])}; the gate's "
             f"seed {seeds[0]})", "", L.table_md(r0["rows"]), ""]
    others = [rec["seeds"][s] for s in seeds[1:]]
    if others:
        worst = []
        for i, row in enumerate(r0["rows"]):
            ds = [o["rows"][i]["dist"] for o in others if o["rows"][i]["dist"] is not None]
            miss = sum(1 for o in others if o["rows"][i]["judged"] and not o["rows"][i]["met"])
            if ds:
                worst.append(f"{row['stat']} {min(ds):.3f}-{max(ds):.3f}" + (f" (missed on {miss})" if miss else ""))
        lines += [f"The same distances on seeds {', '.join(map(str, seeds[1:]))} (least-most): " + "; ".join(worst), ""]
    judged = [x for x in r0["rows"] if x["judged"]]
    missed = [x["stat"] for x in judged if not x["met"]]
    lines += [
        "| Row | Gate | Result |", "|---|---|---|",
        f"| the hand statistics | each within the floor + 0.05 | {len(judged) - len(missed)} of {len(judged)} judged met"
        + (f"; **MISSED: {', '.join(missed)}**" if missed else "") + f"; {len(r0['rows']) - len(judged)} not judged "
        f"(under 10 cases) |",
        f"| the classifier's AUC | <= the floor {f(rec['floor_auc'])} + 0.05 | **{f(r0['auc'])}** "
        f"({'met' if r0['met']['auc'] else 'MISSED'}); other seeds {', '.join(f(o['auc']) for o in others) or '-'}; "
        f"trained on the fitted stretches' own re-synthesis and graded here: {f(r0['auc_transfer'])}; today's "
        f"KeyDriver: {f(rec['before_auc'])}; windows bot / user / fitted {r0['windows']} |",
        f"| the steady rhythm | within 0.03 s of the stretch's own {rec['rhythm_user']['median']} s (n "
        f"{rec['rhythm_user']['n']}) | **{r0['rhythm']['median']} s** (n {r0['rhythm']['n']}; "
        f"{'met' if r0['met']['rhythm'] else 'MISSED'}); other seeds "
        f"{', '.join(str(o['rhythm']['median']) for o in others) or '-'}; today's KeyDriver "
        f"{rec['rhythm_before']['median']} |",
        f"| the tick-phase R | <= sqrt(3 / n) = {r0['tick']['bound']} | **{r0['tick']['R']}** (n {r0['tick']['n']}; "
        f"{'met' if r0['tick']['met'] else 'MISSED'}); other seeds {', '.join(str(o['tick']['R']) for o in others) or '-'} |",
        f"| blind: 60 s windows with n x R^2 over 3 at 33.3 ms | <= 10 % | **{100 * r0['blind']['over_3']:.0f} %** of "
        f"{r0['blind']['windows']} ({'met' if r0['blind']['met'] else 'MISSED'}); other seeds "
        f"{', '.join(f'{100 * o['blind']['over_3']:.0f} %' for o in others) or '-'} |",
        f"| gestures replayed (three neighbouring events, both gaps to 0.1 ms) | 0 | {r0['replayed']} of {r0['played']} |",
        f"| key events: the bot / the user / today's KeyDriver | reported | {r0['events']} / {rec['user_events']} / "
        f"{rec['before_events']} (intents refused: {r0['refused']}; taps the KeyDriver refused: {rec['before_refused']}) |",
        f"| the device (reported): period, R on the gaps, one report | - | the bot (fake clock) {r0['device']}; the "
        f"user {rec['user_device']} |"]
    return "\n".join(lines)


# ==================================================================================================== the final state
def model(keys: list, jk: str, ak: str, swing: float, air: float, holds: bool = True) -> dict:
    """The game's rule on a key stream (Expect's, written again): -> the jump key-downs before the body was free,
    the attack key-downs inside a swing, the casts."""
    from keys_anatomy import presses
    pr = presses(keys)
    ev = sorted([(a, b if b is not None else a + 0.1, "j") for a, b in pr.get(jk, [])]
                + [(a, b if b is not None else a + 0.1, "a") for a, b in pr.get(ak, [])])
    swing_until = air_until = -INF
    early, own, inside, casts, jumps, attacks = [], [], [], [], 0, 0
    cast_free = None                                       # the last cast that began with the body free: when
    for d, u, what in ev:
        free = max(swing_until, air_until)
        if what == "j":
            jumps += 1
            if d < free - 1e-6:
                if cast_free is not None and d - cast_free < 0.25 and air_until <= cast_free:
                    own.append((d, d - cast_free))         # its own chord's attack key went down first
                else:
                    early.append((d, free - d, u > free))   # (held past the free moment: it would hop again)
                if u > free:
                    air_until = free + air
            else:
                air_until = d + air
        else:
            attacks += 1
            if d >= swing_until - 1e-6:
                t = d
                cast_free = d if d >= air_until - 1e-6 else None
            else:
                inside.append(d)
                if not (holds and u > swing_until):
                    continue
                t = swing_until
            while True:
                casts.append(t)
                swing_until = t = t + swing
                if not (holds and u > t):
                    break
    return {"jumps": jumps, "attacks": attacks, "early": early, "own": own, "inside": inside, "casts": casts}


def cmd_final(a) -> None:
    from neuro.track import facts as registry
    style = json.loads(Path(a.style).read_text(encoding="utf-8"))
    mo = registry.motion(140, 120)                         # E7's last column: the caps
    swing, air = 0.60, float(mo["us.air_s"])               # Fast (4) + Claw Booster: tier 2
    s = stretch("REF3")
    t0 = s["iv"][0][0]
    t1 = t0 + 600.0                                        # 10 synthesized minutes of the reference's intents
    c, key_role, state = _loaded[s["cap"]]
    res = cut(c.keys, key_role, state, t0, t1)
    acts = acts_of(res)
    over = {"us.swing_s": swing, "us.air_s": air}
    bot = run_motor(acts, state, style, s["roles"], t0, t1, a.seeds[0], override=over)
    jk, ak = s["roles"]["jump"], s["roles"]["attack"]
    mb = model(bot["keys"], jk, ak, swing, air)
    # the user's own rate of attack key-downs inside a swing, on the reference's fitted parts (their own swings)
    ui = ua = ue = uj = 0
    for f in GRADE["REF3"]:
        fs = stretch(f)
        for x, y in fs["iv"]:
            k = L.clip(fs["all_keys"], [(x, y)])
            # the swing changes with the Booster: the stretch's commonest
            sw = float(np.median([fs["state"].at(t)[0] for t in np.arange(x, y, 5.0)]))
            mu = model(k, jk, ak, sw, 0.569)
            ui, ua = ui + len(mu["inside"]), ua + mu["attacks"]
            ue, uj = ue + len(mu["early"]), uj + mu["jumps"]
    # the rhythm against the arithmetic: cast k -> cast k + 1 = max(swing, air - off_k) + gap_(k+1) + off_(k+1)
    real, want = [], []
    hs = [(g, h) for g, h in bot["handles"] if g["kind"] == "jump_shot" and h.casts and h.takeoff is not None]
    for (g0, h0), (g1, h1) in zip(hs, hs[1:]):
        if h1.gap is None or h1.draw.get("after") is None and g1.get("after") != "shot":
            continue
        if g1.get("after") != "shot" or h1.casts[0] - h0.casts[0] > 1.6 * swing:
            continue
        off0, off1 = h0.casts[0] - h0.t, h1.casts[0] - h1.t
        real.append(h1.casts[0] - h0.casts[0])
        want.append(max(swing, air - off0) + h1.gap + off1)
    ry = L.steady(bot["keys"], ak, lambda t: swing)
    out = {"swing": swing, "air": air, "seconds": t1 - t0, "events": len(bot["keys"]),
           "jump_key_downs": mb["jumps"], "before_free": len(mb["early"]),
           "before_free_share": round(len(mb["early"]) / max(mb["jumps"], 1), 4),
           "user_before_free_share": round(ue / max(uj, 1), 4), "user_before_free": [ue, uj],
           "before_free_held_past_it": sum(1 for e in mb["early"] if e[2]),
           "before_free_worst_s": round(max((e[1] for e in mb["early"]), default=0.0), 4),
           # a chord whose attack key went down first (the user's own: 13 of 705 in measurement 1): its jump
           # key-down follows its own attack key-down, so by the letter it is "inside a swing"
           "after_its_own_attack_key": len(mb["own"]),
           "after_its_own_attack_key_by_s": [round(e[1], 4) for e in mb["own"]],
           "attack_key_downs": mb["attacks"], "inside_a_swing": len(mb["inside"]),
           "inside_share": round(len(mb["inside"]) / max(mb["attacks"], 1), 4),
           "user_inside_share": round(ui / max(ua, 1), 4), "user_inside": [ui, ua],
           "run_cycles": len(real), "cycle_median": round(float(np.median(real)), 4) if real else None,
           "arithmetic_median": round(float(np.median(want)), 4) if want else None,
           "cycle_minus_arithmetic_max": round(float(np.max(np.abs(np.array(real) - np.array(want)))), 5) if real else None,
           "steady_rhythm": ry, "landing_later_share": round(float(np.mean([air - (h.casts[0] - h.t) > swing for _, h in hs])), 3),
           "replayed": L.replayed(bot["played"], style), "played": len(bot["played"]),
           "tick": L.tick_phase(L.clip(bot["keys"], [(t0, t1)]), bot["ticks"])}
    # the row as reworded on 2026-12-11 (decisions 3 and 4): jump presses that do nothing at the user's own rate at
    # most, each let go before the body is free; a chord whose attack key goes down first is the chord
    out["met"] = {"jump key-downs before the body is free <= the user's rate": out["before_free_share"] <= out["user_before_free_share"],
                  "each of them let go before it is free": out["before_free_held_past_it"] == 0,
                  "inside a swing <= the user's rate": out["inside_share"] <= out["user_inside_share"],
                  "rhythm within 0.03 s of the arithmetic": real != [] and abs(out["cycle_median"] - out["arithmetic_median"]) <= 0.03,
                  "nothing replayed": out["replayed"] == 0}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "final.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


# ==================================================================================================== the landing
def cmd_landing(a) -> None:
    """A landing predicted from the take-off seen at every second frame (the bot at 30 a second) against the
    landing seen at every frame, on JJ2's same-platform jumps: the Motor's own arithmetic - `confirm("takeoff",
    the first air frame's time)` -> expect.air_until."""
    import amend_rate as AR
    s = stretch("JJ2-2")
    c, _, state = _loaded[s["cap"]]
    air = state.at(c.T[0])[1]
    jk = s["roles"]["jump"]
    jumps = [x[0] for x in c.pr.get(jk, [])]
    air60, stand60 = c.place == c.AIR, c.place == c.STAND
    out = {"air_s": air, "jump_presses": len(jumps)}
    for name, idx in (("even", np.arange(0, c.n, 2)), ("odd", np.arange(1, c.n, 2))):
        pv, _ = AR.place_on(c, idx)
        T = c.T[idx]
        err, unconfirmed, n = [], 0, 0
        for tj in jumps:
            k = c.at(tj - 0.001)
            while k >= 0 and not stand60[k]:
                k -= 1
            i60 = AR.first_after(c.T, air60, tj, 0.3)
            L60 = None if i60 is None else AR.first_after(c.T, stand60, c.T[i60], 2.0)
            if k < 0 or L60 is None or c.node[k] != c.node[L60] or c.node[k] <= 0 or tj - c.T[k] > 0.1:
                continue                                   # not a jump from and back to one platform
            n += 1
            i30 = AR.first_after(T, pv == c.AIR, tj, 0.3)
            now = [tj]
            m = Motor(lambda key, up: None, lambda: True, Humanizer(0.0, 1), Humanize(seed=1), clock=lambda: now[0],
                      style=Library(STYLE_CACHE[0], humanize=False), roles=s["roles"],
                      facts={"us.air_s": air, "us.swing_s": 0.75, "us.takeoff_lag_s": 0.0}, period=P)
            m.play(G.Jump())
            if i30 is None:
                unconfirmed += 1
                continue
            now[0] = float(T[i30])
            if m.confirm("takeoff", float(T[i30])) is None:
                unconfirmed += 1
                continue
            err.append(float(c.T[L60]) - m.expect.air_until)
        e = np.array(err)
        out[name] = {"same_platform_jumps": n, "take_off_not_seen_in_its_window": unconfirmed,
                     "within_0.035": int((np.abs(e) <= 0.035).sum()),
                     "share": round(float((np.abs(e) <= 0.035).sum() / max(n, 1)), 4),
                     "seen_minus_predicted_s": {p: round(float(np.percentile(e, q)), 4) for p, q in
                                                (("p5", 5), ("p50", 50), ("p95", 95))} if len(e) else None,
                     "worst": round(float(np.abs(e).max()), 3) if len(e) else None,
                     "values_ms_and_their_count": sorted(((int(round(1000 * v)), int(c)) for v, c in zip(
                         *np.unique(np.round(e[np.abs(e) < 0.08], 3), return_counts=True))), key=lambda x: -x[1])[:6],
                     # a what-if, not the gate: the tracker's stand test sees a landing one frame late (PLAN-motor
                     # part 9, the rate session's `stand_step`) - the same share with that frame taken off
                     "share_if_the_landing_were_seen_a_frame_earlier": round(float(
                         (np.abs(e - 1 / 60) <= 0.035).sum() / max(n, 1)), 4)}
        out[name]["met"] = out[name]["share"] >= 0.90
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "landing.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


STYLE_CACHE: list = []


# ==================================================================================================== the cost
def cmd_cost(a) -> None:
    style = json.loads(Path(a.style).read_text(encoding="utf-8"))
    lib = Library(style, seed=1)
    out = {}
    for kind, sw, prefer, n in (("jump_shot", 0.60, {"walk": 1, "after": "shot"}, None), ("jump_shot", 0.75, {"walk": 0, "after": None}, None),
                                ("jump", 0.60, {"ctx": "travel", "after": None}, None), ("ground_shot", 0.60, {"walk": 0, "after": None}, None),
                                ("loot", 0.60, {"walk": 1}, 7), ("pot", 0.60, {"ctx": "walk", "role": "mp"}, None),
                                ("tap", 0.60, {}, None), ("turn", 0.60, {}, None)):
        lib.draw(kind, sw, prefer, n=n)
        best = []
        for _ in range(5):
            t = time.perf_counter()
            for _ in range(4000):
                lib.draw(kind, sw, prefer, n=n)
            best.append((time.perf_counter() - t) / 4000)
        p = lib.pool(kind, sw, prefer)
        out[f"{kind} {sw or ''}".strip()] = {"pool": len(p.items), "ms_a_draw_best_of_5": round(1000 * min(best), 4),
                                             "median_of_5": round(1000 * float(np.median(best)), 4)}
    out["met"] = all(v["ms_a_draw_best_of_5"] <= 0.05 for v in out.values())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "cost.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


def cmd_run(a) -> None:
    style = json.loads(Path(a.style).read_text(encoding="utf-8"))
    r = synth(a.stretch, style, a.seeds[0], a.driver)
    d = OUT / "streams"
    d.mkdir(parents=True, exist_ok=True)
    tag = f"{a.stretch}_{'bot' if a.driver == 'new' else 'before'}_s{a.seeds[0]}"
    (d / f"{tag}.jsonl").write_text("\n".join(json.dumps({"t": round(e["t"], 5), "key": e["key"], "down": e["down"]})
                                              for e in r["keys"]), encoding="utf-8")
    (d / f"{tag}_ticks.json").write_text(json.dumps([round(t, 5) for t in r["ticks"]]), encoding="utf-8")
    s = stretch(a.stretch)
    print(f"{a.stretch}: {len(r['keys'])} key events (the user's {len(s['keys'])}), refused {r['refused']} -> {d / tag}.jsonl")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("grade", "final", "landing", "cost", "run"))
    ap.add_argument("stretch", nargs="?")
    ap.add_argument("--style", default=str(STYLE))
    ap.add_argument("--seeds", nargs="+", type=int, default=[1, 2, 3])
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--driver", default="new", choices=("new", "old"))
    ap.add_argument("--no-transfer", action="store_true")
    ap.add_argument("--dry", action="store_true", help="grade: fitted stretches in the graded ones' place (debugging)")
    a = ap.parse_args()
    STYLE_CACHE.append(json.loads(Path(a.style).read_text(encoding="utf-8")))
    {"grade": cmd_grade, "final": cmd_final, "landing": cmd_landing, "cost": cmd_cost, "run": cmd_run}[a.cmd](a)


if __name__ == "__main__":
    main()
