"""The utility brain in OPEN LOOP (PLAN-utility.md B13): the real brain (neuro/brain/utility: the Situation, both
tiers, its goals) run over a capture's kept replay with THE USER'S KEYS AS OURS, at the bot's rate; its choices are
compared with the user's at the user's own moments. It also FITS the brain's part of the player's style file from the
recordings. Nothing is decoded and nothing pressed: no video, no GPU, no game.

    python tools/brain/replay_brain.py fit [--out styles/user.brain.json]
    python tools/brain/replay_brain.py potion [--style user] [--draws 10000] [--fps 30]     step 1's open-loop gate
    python tools/brain/replay_brain.py run NAME[:PART] [--style user] [--likeness L] [--log FILE.jsonl]

NAME: JJ2 M1 M2 M3 REF (PLAN-utility measurement 7). STOP RULE 6 - what is fitted on one capture is graded on
another: the stretches are PLAN-motor E5 (c)'s. FIT = M1, M3, JJ2's first and last thirds, REF's parts 1, 2, 4, 5,
7, 8; GRADE = M2, JJ2's middle third, REF's parts 3 and 6. REF's parts: its play time (the 149 s stand at 2762-2911 s
left out) cut into 8 equal parts, as tools/brain/amend_hands.py cut them. Step 1 fits the potions on M1 and REF's
fitted parts and grades them on M2 and REF's parts 3 and 6 (its row of the plan); rho is taken on every fitted
stretch. Outputs: F:/dev/maple-corpus/work/utility-plan/step1/.

fit     -> the style file's brain part (neuro/brain/utility/style.py says what each field is):
        potion.hp.shares   the user's HP share at each press of an HP item (the HUD's value 0.02 s before the
                           key-down, as PLAN-utility measurements 5 and 7 read it) - the ones at or above the
                           critical line (config Utility.hp_critical): under it the critical rule presses
        potion.mp.shares   ... the MP share at each press of an MP item; potion.mp.keys: the share of those presses
                           on the profile's first, second ... MP item
        potion.hold_s      p10..p90 of a potion key's hold; potion.again_s: p10..p90 of the gap from one press of a
                           potion to the next of the same use less than AGAIN_S apart (the user pressing once more)
        rho                per fitted stretch's character and map: the EXP the HUD gained / the stretch's seconds
        tier1, potion.urge_s, likeness: NOT fitted - the plan's first values (B4: 0.2-0.5 s of rho, 0.4-1.0 s; B11:
                           the dial at 1), named so in the file's `fitted.first_values`
potion  the open-loop rows of step 1's gate, on the graded stretches:
        1. the drawn MP line's p10 / p50 / p90 (the real Potion goal's line over `--draws` episodes, likeness 1,
           with the graded stretch's own facts) against the user's MP shares at their presses: within 0.05?
        2. the same for HP against the user's presses at or above the critical line.
        3. every user press under the critical line is one the critical rule makes too: the brain runs over the
           stretch (the user's keys as ours, `--fps` ticks a second); on the last tick before such a press its HP
           goal must be urgent, and it must have asked for the tap by then (how long before: reported).
        Beside them, not gated: each row with only the FIRST press of a burst (presses of one use under AGAIN_S
        apart count once) and what the brain cost a tick over the replay.
run     the brain over one stretch -> its decision log, one JSON line a tick (tools/brain/scores.py draws it).
"""
import argparse
import bisect
import json
import sys
import time
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
from capload import Cap  # noqa: E402

from neuro.brain.utility import Utility  # noqa: E402
from neuro.brain.utility import style as styles  # noqa: E402
from neuro.brain.utility.potion import Potion  # noqa: E402
from neuro.brain.utility.situation import Situation  # noqa: E402
from neuro.config import Config, corpus_root  # noqa: E402
from neuro.humanize import Humanizer  # noqa: E402

OUT = corpus_root() / "work" / "utility-plan" / "step1"
CAPS = {"JJ2": "20261210_001917_1#0", "M1": "20261126_200826_2#0", "M2": "20261126_202434_4#0",
        "M3": "20261127_235920_1#2", "REF": "20261210_103325_2#0"}
REST = (2762.0, 2911.0)             # REF: the user's 149 s stand, no part's (amend_hands.py)
NPARTS = 8
FIT = ("M1", "M3", "JJ2:1", "JJ2:3", "REF:1", "REF:2", "REF:4", "REF:5", "REF:7", "REF:8")
GRADE = ("M2", "JJ2:2", "REF:3", "REF:6")
POTION_FIT = ("M1", "REF:1", "REF:2", "REF:4", "REF:5", "REF:7", "REF:8")      # step 1's row of the plan
POTION_GRADE = ("M2", "REF:3", "REF:6")
AGAIN_S = 1.5                       # two presses of one potion use this close: the user pressing once more
SHARE_BACK_S = 0.02                 # a share "at a press": the HUD this long before the key-down (amend_rests.py)
FIRST = {"tier1": {"margin_s": [0.2, 0.5], "stay_s": [0.4, 1.0]}, "urge_s": 2.0, "likeness": 1.0}
_caps = {}


def cap_of(name) -> Cap:
    if name not in _caps:
        _caps[name] = Cap(CAPS[name])
    return _caps[name]


class Speeds:
    """The mobs' speeds as the live tracker's records hold them (track/mobs.py: a mob's way over its last config Track.vx_s of sightings), for a kept replay's or a
    hunt's mobs, which hold only their places."""

    def __init__(self):
        self.seen, self.c = {}, Config().track

    def of(self, t: float, i: int, x: float, seen: bool) -> float:
        h = self.seen.setdefault(i, [[], 0.0])
        if seen:
            if h[0] and t - h[0][-1][0] > 1.0:
                h[0].clear()
            while len(h[0]) > 2 and t - h[0][0][0] > self.c.vx_s:
                del h[0][0]
            h[0].append((t, x))
            if t - h[0][0][0] >= self.c.vx_min_s:
                h[1] = (x - h[0][0][1]) / (t - h[0][0][0])
        return h[1]


def intervals(spec) -> list:
    """'M2' / 'JJ2:2' / 'REF:3' -> [(t0, t1)] on the capture's clock."""
    name, _, part = spec.partition(":")
    cp = cap_of(name)
    t0, t1 = float(cp.T[0]), float(cp.T[-1]) + 1e-6
    if not part:
        return [(t0, t1)]
    k = int(part)
    if name == "JJ2":
        return [(t0 + (t1 - t0) * (k - 1) / 3, t0 + (t1 - t0) * k / 3)]
    if name != "REF":
        raise SystemExit(f"{spec}: only JJ2 (thirds) and REF (8 parts) are cut")
    play = [(t0, REST[0]), (REST[1], t1)]
    L = sum(b - a for a, b in play) / NPARTS
    out, acc = [], 0.0                                  # the part's span of play time -> the clock's intervals
    for a, b in play:
        lo, hi = max(a, a + L * (k - 1) - acc), min(b, a + L * k - acc)
        if hi > lo:
            out.append((lo, hi))
        acc += b - a
    return out


def inside(iv, t) -> bool:
    return any(a <= t < b for a, b in iv)


def presses(cp, use, iv) -> list:
    """[(t down, t up or None, the item's place among the profile's items of that use)] inside the intervals."""
    keys = [i.key for i in cp.profile.items if i.use == use]
    rows = [(t0, t1, n) for n, k in enumerate(keys) for t0, t1 in cp.pr.get(k, []) if inside(iv, t0)]
    return sorted(rows)


def share_at(cp, use, t):
    vals, mx = (cp.hp, cp.hp_max) if use == "hp" else (cp.mp, cp.mp_max)
    i = cp.at(t - SHARE_BACK_S)
    return None if vals[i] is None or not mx[i] else vals[i] / mx[i]


def shares(specs, use, first_only=False) -> dict:
    """{spec: [the user's share at each press of that use]}; `first_only`: a burst's first press alone."""
    out = {}
    for spec in specs:
        cp = cap_of(spec.partition(":")[0])
        rows, last = [], None
        for t0, _, _ in presses(cp, use, intervals(spec)):
            s = share_at(cp, use, t0)
            if s is not None and not (first_only and last is not None and t0 - last < AGAIN_S):
                rows.append(s)
            last = t0
        out[spec] = rows
    return out


def q3(v) -> list:
    return [round(float(x), 3) for x in np.percentile(v, [10, 50, 90])] if len(v) else [None] * 3


def exp_gain(cp, iv) -> float:
    """The EXP the HUD gained inside the intervals: its rises, a level-up's fall not counted."""
    gain, last = 0.0, None
    for i in range(cp.n):
        e = cp.exp[i]
        if e is None:
            continue
        if last is not None and e > last and inside(iv, cp.T[i]):
            gain += e - last
        last = e
    return gain


# ---------------------------------------------------------------------- fit
def fit(a):
    crit = Config().utility.hp_critical
    hp = [s for v in shares(POTION_FIT, "hp").values() for s in v]
    mp = [s for v in shares(POTION_FIT, "mp").values() for s in v]
    holds, again, per_key = [], [], {}
    for spec in POTION_FIT:
        cp = cap_of(spec.partition(":")[0])
        for use in ("hp", "mp"):
            rows = presses(cp, use, intervals(spec))
            holds += [t1 - t0 for t0, t1, _ in rows if t1 is not None]
            again += [b[0] - a_[0] for a_, b in zip(rows, rows[1:]) if b[0] - a_[0] < AGAIN_S]
            if use == "mp":
                for _, _, n in rows:
                    per_key[n] = per_key.get(n, 0) + 1
    rho = []
    for spec in FIT:
        cp = cap_of(spec.partition(":")[0])
        iv = intervals(spec)
        secs = sum(b - a_ for a_, b in iv)
        rho.append({"character": cp.profile.name, "map": int(cp.stay["map"]), "stretch": spec, "s": round(secs, 1),
                    "exp": round(exp_gain(cp, iv))})
    by = {}
    for r in rho:                                       # one value a character and map: its stretches together
        k = (r["character"], r["map"])
        by.setdefault(k, [0.0, 0.0, []])
        by[k][0] += r["exp"]
        by[k][1] += r["s"]
        by[k][2].append(r["stretch"])
    n_keys = max(per_key) + 1 if per_key else 0
    tot = sum(per_key.values()) or 1
    d = {"v": styles.VERSION, "name": Path(a.out).name[:-len(styles.SUFFIX)], "likeness": FIRST["likeness"],
         "tier1": FIRST["tier1"], "choice": {},
         "rho": [{"character": c, "map": m, "exp_s": round(e / s, 3), "stretches": st}
                 for (c, m), (e, s, st) in sorted(by.items())],
         "potion": {"urge_s": FIRST["urge_s"],
                    "hold_s": [round(float(x), 4) for x in np.percentile(holds, [10, 90])],
                    "again_s": [round(float(x), 4) for x in np.percentile(again, [10, 90])],
                    "hp": {"shares": sorted(round(s, 4) for s in hp if s >= crit),
                           "under_critical": sum(1 for s in hp if s < crit)},
                    "mp": {"shares": sorted(round(s, 4) for s in mp),
                           "keys": [round(per_key.get(n, 0) / tot, 4) for n in range(n_keys)]}},
         "fitted": {"by": "tools/brain/replay_brain.py fit", "date": date.today().isoformat(),
                    "potions_on": list(POTION_FIT), "rho_on": list(FIT), "hp_critical": crit,
                    "n": {"hp_presses": len(hp), "mp_presses": len(mp), "holds": len(holds), "again": len(again)},
                    "first_values": "tier1.margin_s, tier1.stay_s (PLAN-utility B4), potion.urge_s, likeness (B11) "
                                    "are the plan's first values: nothing was fitted to them"}}
    styles.parse(d)                                     # it reads, or it is not written
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8")
    p = d["potion"]
    print(f"{out}: HP shares at a press n {len(hp)} ({p['hp']['under_critical']} under the critical line {crit}), "
          f"the {len(p['hp']['shares'])} above it p10 / p50 / p90 {q3(p['hp']['shares'])}")
    print(f"  MP shares n {len(mp)}: {q3(mp)}; by MP key {p['mp']['keys']}; a potion key's hold p10..p90 "
          f"{p['hold_s']} s (n {len(holds)}); one more press {p['again_s']} s after the last (n {len(again)})")
    for r in d["rho"]:
        print(f"  rho {r['character']} on map {r['map']}: {r['exp_s']} EXP a second ({', '.join(r['stretches'])})")


# ---------------------------------------------------------------------- the brain over a stretch
def registry_of(cp):
    """The recorded character's facts + the map's mob kinds (their body boxes: the Situation's box)."""
    from neuro.track.kinds import kinds
    reg = cp.facts()
    m = json.loads((ROOT / "assets" / "mcw" / "maps" / str(cp.stay["map"]) / "map.json").read_text(encoding="utf-8"))
    mobs = {}
    for s in m.get("mobs") or []:
        p = ROOT / "assets" / "mcw" / "mobs" / str(s["id"]) / "mob.json"
        if s["id"] not in mobs and p.exists():
            mobs[s["id"]] = json.loads(p.read_text(encoding="utf-8"))
    kinds(mobs, [], reg)
    return reg


def slot_counts(cp) -> dict:
    """{key: ([t], [the amount on it from then])} from the tracker's `slot` events (None before the first one)."""
    out = {}
    for e in cp.events:
        if e.get("ev") != "slot":
            continue
        ts, vs = out.setdefault(e["key"], ([], []))
        if not ts:                                      # what it held before its first change
            ts.append(-1e9)
            vs.append(e["was"])
        ts.append(e["t"])
        vs.append(e["now"])
    return out


def replay(spec, style, likeness=None, fps=30, seed=1, on_tick=None, humanize=True):
    """The brain over the stretch `spec`, the user's keys as ours, `fps` ticks a second. `on_tick(i, t, brain,
    acts)` after every tick. -> the brain."""
    name = spec.partition(":")[0]
    cp = cap_of(name)
    cfg = Config()
    hz = Humanizer(cfg.humanize.jitter if humanize else 0.0, seed)
    brain = Utility(cfg, registry_of(cp), cp.profile, style, hz, cp.stay["map"], cp.g, likeness)
    slots = slot_counts(cp)
    evs = cp.keys
    et = [e["t"] for e in evs]
    step = max(1, round(60 / fps))
    for a, b in intervals(spec):
        i0, i1 = int(np.searchsorted(cp.T, a)), int(np.searchsorted(cp.T, b))
        k = bisect.bisect_right(et, cp.T[max(i0 - 1, 0)]) if i0 else 0
        facing, from_node = 0, 0
        for i in range(i0, i1, step):
            t = float(cp.T[i])
            k1 = bisect.bisect_right(et, t)
            keys = [{"t": e["t"], "key": e["key"], "down": e["down"]} for e in evs[k:k1]]
            k = k1
            for e in keys:
                if e["down"] and e["key"] in ("left", "right"):
                    facing = -1 if e["key"] == "left" else 1
            pl = int(cp.place[i])
            seen = pl >= 0 and not np.isnan(cp.me[i, 0])
            if seen and pl in (cp.STAND, cp.ROPE):
                from_node = int(cp.node[i])
            sl = {}
            for key, (ts, vs) in slots.items():
                kind, cid, amount = vs[bisect.bisect_right(ts, t) - 1]
                sl[key] = {"kind": kind, "id": cid, "amount": amount}
            us = {"seen": seen, "x": float(cp.me[i, 0]) if seen else None, "y": float(cp.me[i, 1]) if seen else None,
                  "place": cp.PLACES[pl] if pl >= 0 else None, "node": int(cp.node[i]), "from_node": from_node,
                  "facing": facing, "act": "unknown", "exp": cp.exp[i], "slots": sl,
                  "hp": None if cp.hp[i] is None else [cp.hp[i], cp.hp_max[i]],
                  "mp": None if cp.mp[i] is None else [cp.mp[i], cp.mp_max[i]]}
            mobs = [SimpleNamespace(id=m[0], kind=m[1], x=m[2], y=m[3], node=m[4], state=m[5], hp=m[6],
                                    confirmed=m[5] != "tentative", seen=m[5] in ("live", "hit")) for m in cp.mobs[i]]
            acts, stop = brain.step(t, us, mobs, keys, [])
            if on_tick is not None:
                on_tick(i, t, brain, acts)
        brain.reset()                                   # a cut between two intervals: nothing is waited for across it
    return brain


# ---------------------------------------------------------------------- step 1's gate
def lines(spec, style, use, draws, seed=1) -> list:
    """`draws` episode lines of the real Potion goal at likeness 1, with the stretch's own character (a cast's MP,
    the MP max: the MP line never falls under one cast)."""
    cp = cap_of(spec.partition(":")[0])
    reg = cp.facts()
    attack = cp.profile.roles()["attack"]
    name = reg[f"key.{attack}"].split(":", 1)[1]
    f = SimpleNamespace(cast_mp=reg[f"skill.{name}.mp"])
    s = Situation(t=0.0, f=f, hp=1, hp_max=max(x for x in cp.hp_max if x), mp=1, mp_max=max(x for x in cp.mp_max if x))
    p = Potion(use, style, Config().utility, Humanizer(0.25, seed), 1.0)
    out = []
    for _ in range(draws):
        p.new_episode()
        out.append(p.line(s))
    return out


def potion(a):
    style = styles.load(a.style)
    crit = Config().utility.hp_critical
    OUT.mkdir(parents=True, exist_ok=True)
    res = {"style": str(style.path), "critical": crit, "rows": [], "critical_rule": [], "cost": {}}
    ok_all = True
    print(f"step 1, open loop (like the user). Style {style.name!r}: fitted on {', '.join(POTION_FIT)}; graded on "
          f"{', '.join(POTION_GRADE)}. A share 'at a press' = the HUD {SHARE_BACK_S} s before the key-down.\n")
    for use, what in (("mp", "the user's MP shares at their presses"),
                      ("hp", f"the user's HP shares at their presses at or above the critical line ({crit})")):
        for first in (False, True):
            sh = shares(POTION_GRADE, use, first_only=first)
            if use == "hp":
                sh = {k: [s for s in v if s >= crit] for k, v in sh.items()}
            pooled = [s for v in sh.values() for s in v]
            drawn = lines(POTION_GRADE[0], style, use, a.draws)
            dq, uq = q3(drawn), q3(pooled)
            diff = [round(abs(x - y), 3) for x, y in zip(dq, uq)]
            ok = max(diff) <= 0.05
            row = {"use": use, "first_press_only": first, "drawn": dq, "user": uq, "n": len(pooled), "diff": diff,
                   "within_0.05": ok, "each": {}}
            if not first:
                ok_all &= ok
            print(f"[{use.upper()}{' - a burst counted once (not gated)' if first else ''}] the drawn line p10 / p50 "
                  f"/ p90 {dq}  against {what}, the graded stretches together (n {len(pooled)}) {uq}: apart {diff} "
                  f"-> {'within 0.05' if ok else 'NOT within 0.05'}")
            for spec, v in sh.items():
                d2 = lines(spec, style, use, a.draws)
                e = [round(abs(x - y), 3) if y is not None else None for x, y in zip(q3(d2), q3(v))]
                row["each"][spec] = {"n": len(v), "user": q3(v), "drawn": q3(d2), "diff": e}
                print(f"      {spec:6} n {len(v):3}  the user {q3(v)}  the drawn line {q3(d2)}  apart {e}")
            res["rows"].append(row)
    # ---- 3. the critical rule, and the brain's cost, by the brain itself over the graded stretches
    print()
    ms_all = []
    for spec in POTION_GRADE:
        cp = cap_of(spec.partition(":")[0])
        iv = intervals(spec)
        user = [(t0, share_at(cp, "hp", t0)) for t0, _, _ in presses(cp, "hp", iv)]
        under = [(t0, s) for t0, s in user if s is not None and s < crit]
        ticks = []                                      # (t, urgent, share, an urgent tap asked on this tick)
        logf = open(OUT / f"{spec.replace(':', '_P')}_log.jsonl", "w", encoding="utf-8")

        def on_tick(i, t, brain, acts):
            g = (brain.log.get("goals") or {}).get("potion.hp") or {}
            ticks.append((t, bool(g.get("urgent")), (g.get("terms") or {}).get("share"),
                          any(x.role == "hp" and x.urgent for x in acts)))
            logf.write(json.dumps(brain.log) + "\n")

        t0 = time.perf_counter()
        brain = replay(spec, style, 1.0, a.fps, on_tick=on_tick)
        took = time.perf_counter() - t0
        logf.close()
        tt = [x[0] for x in ticks]
        made = []
        for tp, s in under:
            j = bisect.bisect_left(tt, tp) - 1          # the last tick before the user's key-down
            urgent = j >= 0 and ticks[j][1]
            k = j
            while k > 0 and ticks[k - 1][2] is not None and ticks[k - 1][2] < crit:
                k -= 1                                  # ... back to the first tick of this fall under the line
            asked = next((ticks[m][0] for m in range(k, j + 1) if ticks[m][3]), None)
            made.append({"t": round(tp, 2), "share": round(s, 3), "urgent_on_the_tick_before": urgent,
                         "our_tap_asked_s_before": None if asked is None else round(tp - asked, 3)})
        n_ok = sum(1 for m in made if m["urgent_on_the_tick_before"] and m["our_tap_asked_s_before"] is not None)
        ok_all &= n_ok == len(made)
        ms = sorted(brain.ms)
        ms_all += ms
        res["critical_rule"].append({"stretch": spec, "user_hp_presses": len(user), "under_critical": len(under),
                                     "made_by_the_rule_too": n_ok, "cases": made})
        res["cost"][spec] = {"ticks": len(ms), "p50_ms": round(ms[len(ms) // 2], 4),
                             "p90_ms": round(ms[int(0.9 * (len(ms) - 1))], 4), "max_ms": round(ms[-1], 3)}
        print(f"[critical rule] {spec}: the user's HP presses {len(user)}, under the critical line {len(under)}; "
              f"made by the critical rule too {n_ok} of {len(made)}"
              + "".join(f"\n      at {m['t']} s, HP {m['share']:.3f}: urgent on the tick before "
                        f"{m['urgent_on_the_tick_before']}, our tap asked {m['our_tap_asked_s_before']} s before the "
                        f"user's" for m in made))
        print(f"      the brain over {len(ms)} ticks ({a.fps} a second): p50 {res['cost'][spec]['p50_ms']} ms, p90 "
              f"{res['cost'][spec]['p90_ms']} ms, max {res['cost'][spec]['max_ms']} ms (the whole replay {took:.1f} s)")
    ms_all.sort()
    res["cost"]["all"] = {"ticks": len(ms_all), "p50_ms": round(ms_all[len(ms_all) // 2], 4),
                          "p90_ms": round(ms_all[int(0.9 * (len(ms_all) - 1))], 4)}
    res["gate_met"] = bool(ok_all)
    (OUT / "potion.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"\nthe brain's cost on the replays: p50 {res['cost']['all']['p50_ms']} ms, p90 "
          f"{res['cost']['all']['p90_ms']} ms (the live gate: p50 <= 0.5, p90 <= 1.5)")
    print(f"OPEN LOOP, step 1: {'every row MET' if ok_all else 'a row MISSED'} -> {OUT / 'potion.json'}; the decision "
          f"logs: {OUT}\\<stretch>_log.jsonl")
    return 0 if ok_all else 1


def run(a):
    style = styles.load(a.style)
    out = Path(a.log) if a.log else OUT / f"{a.spec.replace(':', '_P')}_log.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    n = [0]
    with open(out, "w", encoding="utf-8") as f:
        def on_tick(i, t, brain, acts):
            n[0] += len(acts)
            f.write(json.dumps(brain.log) + "\n")
        brain = replay(a.spec, style, a.likeness, a.fps, on_tick=on_tick)
    ms = sorted(brain.ms)
    print(f"{a.spec}: {len(ms)} ticks, the brain p50 {ms[len(ms) // 2]:.4f} ms, p90 {ms[int(0.9 * (len(ms) - 1))]:.4f}"
          f" ms; taps asked {n[0]} (open loop: a tap of ours never goes down - the user's own presses do); the "
          f"decision log -> {out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fit")
    f.add_argument("--out", default=str(styles.STYLES / f"user{styles.SUFFIX}"))
    p = sub.add_parser("potion")
    p.add_argument("--style", default="user")
    p.add_argument("--draws", type=int, default=10000)
    p.add_argument("--fps", type=int, default=30)
    r = sub.add_parser("run")
    r.add_argument("spec")
    r.add_argument("--style", default="user")
    r.add_argument("--likeness", type=float, default=None)
    r.add_argument("--fps", type=int, default=30)
    r.add_argument("--log", default=None)
    a = ap.parse_args()
    return {"fit": fit, "potion": potion, "run": run}[a.cmd](a) or 0


if __name__ == "__main__":
    sys.exit(main())
