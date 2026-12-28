"""IS THE SIMULATOR TRUE? THE EXAM (PLAN-simulator D8), one command after every change of a rule. No game, no graphics card, nothing pressed.

    python -m neuro sim exam                        all five parts and one report
    python -m neuro sim exam damage throws          those parts
    python -m neuro sim exam whole --hunt a         one hunt of data/hunts.json (its forecast is made first when this engine has none)
    python -m neuro sim exam --mine PLAY.jsonl      your own hunt in the simulator beside your two recordings on that map (PLAY: a log of <corpus>\\work\\sim\\play)

THE PARTS, each held against the validity gate where it has a row there, three times on seeds of its own where luck is in it, the median judged:
  damage   our hits and the mobs', calculated, against the numbers read off the recordings (data/sim_seen.json), each recording with the client's numbers of its day; the casts a kill
  throws   nine recordings' keys played again, our body and the mobs held where they were (players/tape.py): simulated / real kills in 15 s. What is left is the throw, the damage, the cast rule
  moves    the same keys, our body and the mobs free: the engine's walks against real walks taken from other moments of the same recording; and how a mob follows after a hit
  supply   the engine's own population along the user's path and camera, each real kill imposed: mobs in view, simulated / real
  whole    every live hunt of the bot against its forecast: this engine with the brain, the Motor and the tracker THE HUNT WAS PLAYED WITH, and what one knew before it (data/hunts.json has the rule).
           The forecast is written down with its settings before the hunt's folder is opened; both are read by one program (hunt.py)
WHAT IT READS  <corpus>\\work\\sim\\exam\\tapes (tools/sim/exam_tapes.py makes them from the kept replays) and the live hunts' folders. A forecast is kept under the engine's fingerprint, so it is made
again only when a file of the engine changed, or one that reads the figures, or the hunt's settings or commit in data/hunts.json.  -> <corpus>\\work\\sim\\exam\\reports\\<date>_<commit>\\exam.txt, exam.json
A NEW HUNT     an entry of its own in data/hunts.json, by the rule written there and before anybody looks at what it brought: its folder, the commit it was played with, its settings. Then `whole`.
HOW LONG       the first four parts 5 to 8 minutes with 4 workers. A forecast plays RUNS hunts (REPS times as many for a hunt of the gate), 10 to 25 s of a core each: about an hour for all of them after a
               change of a rule, nothing when none changed. The tapes 0.2 GB, the hunts' own code and its assets 0.1 GB each (exam\\trees: may be deleted).
BESIDE THE GATE  data/recordings.json names two tapes more, the user's own hunts on The Murky Swamp II: each of the first four parts tells them after its own rows, and no row of the gate reads them.
WHAT EACH RULE WAS MEASURED ON is told beside each part: those recordings prove less."""
import argparse
import copy
import hashlib
import io
import json
import math
import os
import pickle
import random
import re
import shutil
import subprocess
import sys
import tarfile
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np

from ..config import corpus_root
from ..gamedata import load_skills
from . import rules as R
from .look import MIDDLE_PX, in_view, view_at
from .run import REPO, Run, commit
from .settings import ASSETS, Character, Settings, fills, mob_name
from .sheet import DATA, Sheet
from .world import DYING, World

PARTS = ("damage", "throws", "moves", "supply", "whole")
REPS, SEEDS = 3, 2                          # repetitions; seeds a window in each
RUNS = 48                                   # of a forecast, in each repetition
LOW, HIGH, HUNT = 0.90, 1.10, 0.15          # the validity gate's


def folder() -> Path:
    return corpus_root() / "work" / "sim" / "exam"


# ---- who was recorded, where: data/recordings.json, and nothing of it here --------------------------------------------------
WHAT = json.loads((DATA / "recordings.json").read_text(encoding="utf-8"))
BESIDE = WHAT["beside the gate"]            # two tapes more, which no row of the gate reads
_was = lambda q: WHAT[q["was"]] if isinstance(q["was"], str) else q["was"]                                                    # noqa: E731
_sets = lambda v: {q["name"]: (q["tape"], q["profile"], _was(q), q["before"]) for q in v}                                     # noqa: E731
SETS, MORE = _sets(WHAT["stretches"]), _sets(BESIDE["stretches"])                                   # a stretch -> its recording, the profile, what was other then, before the patch or not
FROM = {q["name"]: q["from"] for q in WHAT["stretches"] + BESIDE["stretches"]}                                            # ... and when in its recording it begins
TAPES, MORE_TAPES = ({k: q["is"] for k, q in v["tapes"].items()} for v in (WHAT, BESIDE))
USED = BESIDE["used before"]
AS = {k: q["as"] for k, q in WHAT["tapes"].items() if "as" in q}                                    # the bot's hunts: whose character
WHO, MORE_WHO = ({k: (q["profile"], _was(q)) for k, q in v["touched"].items()} for v in (WHAT, BESIDE))                              # who was touched (tools/sim/t_hits.py's names: the level read off the HUD)
HP_MP = {k: tuple(q["HP, MP"]) for k, q in WHAT["touched"].items() if "HP, MP" in q}                # the HUD's


# ---- (1) damage -------------------------------------------------------------------------------------------------------------
def seen() -> dict:
    return json.loads((DATA / "sim_seen.json").read_text(encoding="utf-8"))


def skills_then() -> dict:
    """The client's skills before the patch of 2026-12-09, as far as their damage goes."""
    s = copy.deepcopy(load_skills())
    for i, levels in seen()["damage before the patch of 2026-12-09"].items():
        for lv, damage in levels.items():
            s[i]["levels"][lv]["damage"] = damage
    return s


def wilson(k: int, n: int, z: float = 1.96) -> tuple:
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / 2 / n) / d, z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / d
    return c - h, c + h


def drawn(s: Sheet, kind: int, n: int = 20000, seed: int = 1) -> dict:
    """The sheet's own stars at that kind, as the world draws them: the normal numbers, the criticals' share, the casts a kill."""
    r, normal, crit, stars, casts = random.Random(seed), [], 0, 0, []
    hp, left, took = s.mob_hp(kind), s.mob_hp(kind), 0
    for _ in range(n):
        took += 1
        for number, critical in s.blows(kind, s.stars[0], r):
            stars, crit, left = stars + 1, crit + critical, left - (number or 0)
            if number is not None and not critical:
                normal.append(number)
        if left <= 0:
            casts.append(took)
            left, took = hp, 0
    return {"mean": float(np.mean(normal)), "least": min(normal), "most": max(normal), "critical": crit / stars, "casts": float(np.mean(casts))}


def our_hits(seed: int = 1, beside: bool = False) -> dict:
    """Of the gate's recordings, or of the two beside it. -> {"hits": [(set, kind, n, seen mean, calculated, off, seen [least, most], calculated)], "casts": [...], "critical": {character: (seen, n, interval, calculated)}}."""
    d, old, out, crit = seen(), skills_then(), {"hits": [], "casts": []}, defaultdict(lambda: [0, 0, 0.0])
    d = d["beside the gate"] if beside else d
    for name, (_, profile, changes, before) in (MORE if beside else SETS).items():
        s = Sheet(profile, changes, skills=old if before else None)
        for kind in sorted(set(d["stars"].get(name, {})) | set(d["casts a kill"].get(name, {})), key=int):
            q, c = drawn(s, int(kind), seed=seed), d["casts a kill"].get(name, {}).get(kind)
            v = d["stars"].get(name, {}).get(kind)
            if v:
                num = {int(k): n for k, n in v["normal"].items()}
                n = sum(num.values())
                if n:
                    mean = sum(k * x for k, x in num.items()) / n
                    out["hits"].append((name, int(kind), n, round(mean, 2), round(q["mean"], 2), round(mean / q["mean"] - 1, 4), [min(num), max(num)], [q["least"], q["most"]]))
                row = crit[s.prof.name]
                row[0] += sum(v["critical"].values())
                row[1] += n + sum(v["critical"].values())
                row[2] = s.stats.critical
            if c:
                n = sum(c.values())
                mean = sum(int(k) * x for k, x in c.items()) / n
                out["casts"].append((name, int(kind), n, round(mean, 3), round(q["casts"], 3), round(q["casts"] / mean - 1, 4)))
    out["critical"] = {who: (round(k / n, 4), n, [round(x, 4) for x in wilson(k, n)], round(p, 4)) for who, (k, n, p) in crit.items()}
    return out


def their_hits(beside: bool = False) -> dict:
    """Of the gate's recordings, or of the two beside it. -> {"damage": [(who, kind, n, outside, least, most)], "chance": [(who, kind, touches, seen, interval, calculated, inside)], "most": {who: (HP, MP, the HUD's)}}: the chance from the touches since the
    patch; the damage from all."""
    out = {"damage": [], "chance": [], "most": {}}
    d = seen()
    for who, kinds in (d["beside the gate"] if beside else d)["touches"].items():
        s = Sheet(*(MORE_WHO if beside else WHO)[who])
        if who in HP_MP:
            out["most"][who] = (s.hp, s.mp, HP_MP[who])
        for kind, v in sorted(kinds.items(), key=lambda q: int(q[0])):
            q = s.against(int(kind))
            least, most = (R.touch_damage(q.attack, s.stats.defence, s.stats.level, u) for u in (0.0, 1.0))
            n, bad = sum(v["damage"].values()), sum(c for x, c in v["damage"].items() if not least <= int(x) <= most)
            if n:
                out["damage"].append((who, int(kind), n, bad, least, most))
            n = v["hit"] + v["miss"]
            if n:
                lo, hi = wilson(v["hit"], n)
                out["chance"].append((who, int(kind), n, round(v["hit"] / n, 4), [round(lo, 4), round(hi, 4)], round(q.touch, 4), lo <= q.touch <= hi))
    return out


def damage(say, a) -> dict:
    reps = [our_hits(seed) for seed in range(1, REPS + 1)]
    theirs = their_hits()

    def told(reps: list) -> list:
        """-> how far off the casts a kill are, the middle one of the draws of each kind."""
        ours, worst = reps[0], []
        say("  our hits, the mean seen against the calculated (50 hits and more)")
        for name, k, n, m, c, off, lo, hi in ours["hits"]:
            if n >= 50:
                say(f"    {name:14s}{mob_name(k):17s} n {n:5d}  seen {m:7.2f} {lo}  calculated {c:7.2f} {hi}  {100 * off:+.1f} %")
        for who, (p, n, (lo, hi), c) in ours["critical"].items():
            say(f"    criticals, {who:12s}{100 * p:.1f} % of {n} [{100 * lo:.1f}-{100 * hi:.1f}]  calculated {100 * c:.1f}")
        say("  the casts a kill, recorded and calculated (30 kills and more), three draws")
        for i, (name, k, n, m, c, off) in enumerate(ours["casts"]):
            if n >= 30:
                v = [q["casts"][i][5] for q in reps]
                worst.append(sorted(v, key=abs)[1])
                say(f"    {name:14s}{mob_name(k):17s} n {n:5d}  recorded {m:.2f}  calculated {c:.2f}  " + "  ".join(f"{100 * x:+.1f} %" for x in v))
        return worst
    ours, worst = reps[0], told(reps)
    n, bad = sum(q[2] for q in theirs["damage"]), sum(q[3] for q in theirs["damage"])
    gated = [c for c in theirs["chance"] if c[2] >= 30]
    say(f"  the mobs' hits: {n - bad} of {n} inside the calculated least and most, {len(theirs['damage'])} pairs of character and kind; the chance of a hit inside its interval for "
        f"{sum(c[6] for c in gated)} of {len(gated)} pairs with 30 touches or more; HP and MP exact at {sum(tuple(v[:2]) == tuple(v[2]) for v in theirs['most'].values())} of {len(theirs['most'])} levels")
    for who, k, n, p, (lo, hi), c, ok in gated:
        say(f"    {who} {mob_name(k):17s} {n:4d} touches, {100 * p:.1f} % hit [{100 * lo:.0f}-{100 * hi:.0f}], calculated {100 * c:.1f}{'' if ok else '  OUT'}")
    top = max(worst, key=abs)
    _beside(say)
    more = [our_hits(seed, True) for seed in range(1, REPS + 1)]
    told(more)
    others = their_hits(True)
    n, bad = sum(q[2] for q in others["damage"]), sum(q[3] for q in others["damage"])
    say(f"  the mobs' hits: {n - bad} of {n} inside the calculated least and most")
    for who, k, n, p, (lo, hi), c, ok in others["chance"]:
        say(f"    {who:14s}{mob_name(k):17s} {n:4d} touches, {100 * p:.1f} % hit [{100 * lo:.0f}-{100 * hi:.0f}], calculated {100 * c:.1f}{'' if ok else '  OUT'}")
    return {"ours": ours, "theirs": theirs, "beside": {"ours": more[0], "theirs": others}, "gate": [_row("the casts a kill, each kind's off", f"{100 * min(worst):+.1f} to {100 * max(worst):+.1f} %, {len(worst)} kinds", "10 % at most", abs(top) <= 0.10)]}


def _beside(say) -> None:
    say(f"  NOT IN THE GATE: {', '.join(f'{c} = {x}' for c, x in MORE_TAPES.items())} (what they were used for before: data/recordings.json)")


def _row(name: str, value: str, limit: str, met: bool, reps=()) -> dict:
    return {"row": name, "value": value, "limit": limit, "repetitions": list(reps), "met": bool(met)}


# ---- the tapes: (2) throws, (3) moves ---------------------------------------------------------------------------------------
_KEPT: dict = {}


def tape(cap: str):
    from .players.tape import Tape
    if cap not in _KEPT:
        p = folder() / "tapes" / f"{cap}.pkl"
        if not p.exists():
            raise SystemExit(f"no {p}: python tools/sim/exam_tapes.py {cap}")
        _KEPT[cap] = Tape.load(p)
    return _KEPT[cap]


def sheets(cap: str) -> list:
    """[(from when, the character's sheet)] of a recording, his buffs always on: the tape has them renewed in time."""
    out = []
    for name, (c, profile, changes, before) in {**SETS, **MORE}.items():
        if c == AS.get(cap, cap):
            s = Sheet(profile, changes, skills=skills_then() if before else None)
            out.append((FROM[name], Sheet(profile, changes, tuple(b for b in WHAT["always on"] if b in s.buffs), skills_then() if before else None)))
    return sorted(out, key=lambda q: q[0])


HOW = {"held": {}, "free": {"us": False, "mobs": False}, "lent": {"us": False, "mobs": False, "lend": True}}
COUNTS = ("real kills", "kills", "real EXP", "EXP", "real casts", "casts", "real dry", "dry", "real hits", "hits", "touches", "real touches from 2 s", "touches from 2 s")


def from_2_s(times) -> int:
    """The touches counted of a window: at 2 to 15 s, as step 5b counts them (at its start nobody knows how long we are safe)."""
    return sum(2.0 <= t < 15.0 for t in times)


def windows(cap: str, how: str, seeds: list, some: int | None = None) -> list:
    """[(t0, seed, the counts in COUNTS' order)] of every window of a tape."""
    from .players.tape import Held, window
    q, out = tape(cap), []
    worlds = [(t, Held(q, s, **HOW[how])) for t, s in sheets(cap)]
    for t0 in q.starts()[:some]:
        w = next(w for t, w in reversed(worlds) if t0 >= t)
        for seed in seeds:
            r = window(q, w, t0, seed)
            if isinstance(r, str):
                break
            out.append((t0, seed, len(r["real"]), len(r["sim"]), sum(x[3] for x in r["real"]), sum(x[3] for x in r["sim"]), len(r["rcasts"]), len(r["scasts"]), sum(x[1] is None for x in r["rcasts"]),
                        sum(x[1] is None for x in r["scasts"]), len(r["rhits"]), len(r["shits"]), len(r["touches"]),
                        from_2_s([t - t0 for t in getattr(q, "touched", ())]), from_2_s(r["touches"])))
    return out


def ratio(rows, over: str = "kills", under: str = "real kills", draws: int = 2000) -> list:
    """[sum / sum, its 95 % interval]: whole minutes of the recording drawn again (the windows overlap: a minute keeps the overlap together). `rows`: windows(), or two of them to be divided."""
    a, b = (rows, rows) if isinstance(rows[0][0], float) else rows
    i, k = 2 + COUNTS.index(over), 2 + COUNTS.index(under)
    block = defaultdict(lambda: [0.0, 0.0])
    for r in a:
        block[int(r[0] // 60)][0] += r[i]
    for r in b:
        block[int(r[0] // 60)][1] += r[k]
    v = np.array(list(block.values()))
    if not v[:, 1].sum():
        return [math.nan] * 3
    s = v[np.random.default_rng(0).integers(0, len(v), (draws, len(v)))].sum(1)
    return [float(v[:, 0].sum() / v[:, 1].sum()), *(float(x) for x in np.percentile(s[:, 0] / np.maximum(s[:, 1], 1e-9), (2.5, 97.5)))]


def _seeds(rep: int) -> list:
    return [10 * rep + i for i in range(SEEDS)]


def _tapes(a, hows: tuple, caps=None) -> dict:
    """{(tape, how, repetition): windows()} of the nine, or of `caps`."""
    got: dict = {}
    order = sorted(caps or TAPES, key=lambda c: -(folder() / "tapes" / f"{c}.pkl").stat().st_size)
    jobs = [((c, how, r), f"{c} {how}, repetition {r + 1}", {"part": "windows", "cap": c, "how": how, "seeds": _seeds(r)}) for c in order for how in hows for r in range(REPS)]
    _pool(jobs, lambda k, v: got.__setitem__(k, [tuple(x) for x in v]), a)
    return got


def _three(v) -> str:
    return "  ".join(f"{x[0]:.3f} [{x[1]:.2f}-{x[2]:.2f}]" for x in v)


def throws(say, a) -> dict:
    got, out, more, mid = _tapes(a, ("held",)), {}, {}, {}
    say("  simulated / real kills in 15 s, our body and the mobs held; three repetitions, each with its 95 % interval; then EXP, casts, the casts that found nobody, the hits on us")

    def told(c: str, name: str) -> dict:
        rows = [got[c, "held", r] for r in range(REPS)]
        v = [ratio(q) for q in rows]
        m, n = float(np.median([x[0] for x in v])), len({x[0] for x in rows[0]})
        q = {"kills": v, **{k: ratio(rows[0], k, f"real {k}") for k in ("EXP", "casts", "dry", "hits")}}
        say(f"    {c:4s}{name:36s}{n:4d} windows, {sum(x[2] for x in rows[0]) // SEEDS:5d} real kills   {_three(v)}   EXP {q['EXP'][0]:.2f}, casts {q['casts'][0]:.2f}, "
            f"dry {q['dry'][0]:.2f}, hits {q['hits'][0]:.2f}{'' if LOW <= m <= HIGH else '   OUTSIDE'}")
        return q
    for c in TAPES:
        out[c] = told(c, TAPES[c])
        mid[c] = float(np.median([x[0] for x in out[c]["kills"]]))
    good = sum(LOW <= x <= HIGH for x in mid.values())
    _beside(say)
    got = _tapes(a, ("held",), MORE_TAPES)
    for c, name in MORE_TAPES.items():
        more[c] = told(c, name)
        rows = [got[c, "held", r] for r in range(REPS)]
        more[c]["touches"] = [ratio(q, "touches from 2 s", "real touches from 2 s") for q in rows]
        i = 2 + COUNTS.index("real touches from 2 s")
        say(f"        its touches at 2-15 s of a window, hit or MISS, {sum(x[i] for x in rows[0]) // SEEDS} recorded (one counts in each window it is in): {_three(more[c]['touches'])}")
    return {"tapes": out, "beside": more, "gate": [_row("the throw rule, simulated / real kills", f"{good} of {len(mid)} tapes inside; {min(mid.values()):.3f} to {max(mid.values()):.3f}", "0.90-1.10 on 8 of 9", good >= 8)]}


def moves(say, a) -> dict:
    got, out, more = _tapes(a, ("free", "lent")), {}, {}
    say("  the engine's walks / real walks of other moments: simulated kills in 15 s, three repetitions; beside them each one's kills / the real ones")

    def told(c: str, name: str) -> dict:
        v = [ratio((got[c, "free", r], got[c, "lent", r]), "kills", "kills") for r in range(REPS)]
        each = [np.median([ratio(got[c, how, r])[0] for r in range(REPS)]) for how in ("free", "lent")]
        say(f"    {c:4s}{name:36s}{_three(v)}   engine {each[0]:.2f}, real walks {each[1]:.2f}")
        return {"free / lent": v, "free / real": float(each[0]), "lent / real": float(each[1])}
    for c in TAPES:
        out[c] = told(c, TAPES[c])
    shift = lambda how, r: [(1e6 * i + x[0], *x[1:]) for i, c in enumerate(TAPES) for x in got[c, how, r]]              # noqa: E731
    pooled = [ratio((shift("free", r), shift("lent", r)), "kills", "kills") for r in range(REPS)]
    mid = float(np.median([x[0] for x in pooled]))
    say(f"    all of them together{'':20s}{_three(pooled)}")
    f = following(say)
    _beside(say)
    got = _tapes(a, ("free", "lent"), MORE_TAPES)
    for c, name in MORE_TAPES.items():
        more[c] = told(c, name)
    return {"tapes": out, "pooled": pooled, "following": f, "beside": more, "following beside": followed_beside(say), "gate": [_row("the whole world against real walks, nine tapes together", f"{mid:.3f}", "0.90-1.10", LOW <= mid <= HIGH, [x[0] for x in pooled])]}


def following(say) -> dict:
    """How a mob we hit follows us (PLAN-simulator, step 5 (b)): the measured stretches played again, our real path imposed."""
    p = folder() / "tapes" / "follow.pkl"
    if not p.exists():
        raise SystemExit(f"no {p}: python tools/sim/exam_tapes.py follow")
    return _followed(say, pickle.loads(p.read_bytes()))


def followed_beside(say) -> dict:
    """The same on the two recordings beside the gate."""
    p = {c: folder() / "tapes" / f"follow_{c}.pkl" for c in MORE_TAPES}
    if gone := [c for c, x in p.items() if not x.exists()]:
        raise SystemExit(f"no {p[gone[0]]}: python tools/sim/exam_tapes.py {gone[0]}")
    return _followed(say, {f"{c}, {mob_name(k)}": [s for s in S if s.kind == k] for c, x in p.items() for S in [pickle.loads(x.read_bytes())] for k in sorted({s.kind for s in S})}, True)


def _followed(say, S: dict, beside: bool = False) -> dict:
    from .players.tape import Followed
    who, at = WHAT["followed by, on"]       # (our path is the recording's: only the mob's own rule is asked)
    w, out = Followed(Sheet(who), at), {}
    for name, q in S.items():
        rows, long = [], sum(s.dur >= 4.0 for s in q)
        if beside and not long:
            say(f"  how a mob follows, {name}: {len(q)} stretches, none of 4 s")
            out[name] = {"stretches": len(q), "of 4 s and more": 0}
            continue
        for r in range(REPS):
            off, ways = [], [0, 0]
            for n, s in enumerate(q):
                x = w.play(s, 7919 * r + n)
                i = int(np.searchsorted(s.tau, 4.0))
                if s.dur >= 4.0:
                    off.append(abs(x[i] - s.x[i]))
                if s.same.all():
                    k = _to_us(s, x)
                    ways = [ways[0] + k[0], ways[1] + k[1]]
            rows.append([float(np.median(off)), ways[0] / max(1, ways[1]), len(off)])
        real = np.sum([_to_us(s, s.x) for s in q if s.same.all()], axis=0)
        out[name] = {"from the real mob after 4 s, px": [v[0] for v in rows], "to our side 4-8 s after the hit": [v[1] for v in rows], "really": float(real[0] / max(1, real[1])), "stretches": len(q)}
        say(f"  how a mob follows, {name}: {len(q)} stretches; {' / '.join(f'{v[0]:.0f}' for v in rows)} px from the real mob after 4 s (step 5: at most 35), walking to our side 4-8 s after the hit "
            f"{' / '.join(f'{v[1]:.2f}' for v in rows)}, really {out[name]['really']:.2f} (0.80-0.96)" + (f"; ONLY {long} OF THEM LAST 4 s" if beside else ""))
    return out


def _to_us(s, x) -> list:
    """[the frames 4-8 s after the hit on which it walks to our side, all with it more than 60 px off]"""
    v = np.zeros(len(x))
    v[8:-7] = (x[15:] - x[:-15]) / (s.tau[15:] - s.tau[:-15])
    far = (np.abs(s.mx - x) > 60) & s.same & (s.tau >= 4) & (s.tau < 8)
    far[:8] = far[-7:] = False
    return [int((v[far] * np.sign(s.mx - x)[far] > 0.35 * s.vw).sum()), int(far.sum())]


# ---- (4) supply -------------------------------------------------------------------------------------------------------------
SUPPLY, MORE_SUPPLY = ({c: (None, n) for c, n in v["supply, the census of that very recording"].items()} for v in (WHAT, BESIDE))      # the fills: the formula's (the gate's: what one knows before), and that census
LEFT_OUT_S, LOOK_S, DEAD_LOOK_S = 60.0, 0.5, 0.18
SUPPLY_RUNS = 10


class Peopled(World):
    """The engine's population with nobody there: our kills are imposed."""

    def __init__(self, map_id: int, sheet: Sheet, fill: int | None):
        super().__init__(Settings(map_id, Character(sheet.prof.name), fill=fill), sheet=sheet)

    def reset(self, seed: int):
        super().reset(seed)
        self.safe_until = math.inf          # (nobody to be touched)
        return self

    def _move(self, t: float) -> None:
        self._t, self._copy = t, None

    def dies(self, t: float, kind: int, x: float, y: float) -> None:
        """The mob of that kind nearest to the real victim; with none alive the nearest of all: the map loses as many as it really did."""
        self.run(t)
        live = [m for m in self.mobs.values() if m.phase != DYING]
        live = [m for m in live if m.kind.id == kind] or live
        if live:
            self._kill(min(live, key=lambda m: math.hypot(self.x(m, t) - x, self.y(m, t) - y)), t, 0)


def _in_view(places, corner) -> int:
    v = view_at(tuple(corner))
    return sum(in_view(x, y - MIDDLE_PX, v) for x, y in places)


def really_in_view(cap: str) -> list:
    """[(when, mobs in view)] of the recording, two looks a second from its first minute's end on."""
    q, by, out = tape(cap), defaultdict(list), []
    for v in q.tracks.values():
        for s in range(int(v.t0), int(v.t1) + 1):
            by[s].append(v)
    for t in np.arange(q.T[0] + LEFT_OUT_S, q.T[-1] - 1, LOOK_S):
        i = min(int(np.searchsorted(q.T, t)), len(q.T) - 1)
        if np.isnan(q.cam[i][0]):
            continue
        at = []
        for v in by.get(int(t), ()):
            k = int(np.searchsorted(v.f, i))
            if k < len(v.f) and v.f[k] == i and v.live[k]:
                at.append((float(v.x[k]), float(v.y[k])))
        out.append((float(t), _in_view(at, q.cam[i])))
    return out


def supplied(cap: str, fill: int | None, seed: int) -> float:
    """The mean number of mobs in view of a run."""
    q = tape(cap)
    w = Peopled(q.map_id, sheets(cap)[0][1], fill)
    w.reset(seed)
    ev = [(e["td"] - DEAD_LOOK_S, 0, e) for e in q.dies if e["ours"]] + [(float(t), 1, None) for t in np.arange(q.T[0] + LEFT_OUT_S, q.T[-1] - 1, LOOK_S)]
    n, t0 = [], float(q.T[0])
    for t, what, e in sorted(ev, key=lambda z: z[:2]):
        if t < t0:
            continue
        if what == 0:
            w.dies(t - t0, e["kind"], e["x"], e["y"])
            continue
        i = min(int(np.searchsorted(q.T, t)), len(q.T) - 1)
        if not np.isnan(q.cam[i][0]):
            w.run(t - t0)
            n.append(_in_view([(w.x(m, w.t), w.y(m, w.t)) for m in w.mobs.values() if m.phase != DYING], q.cam[i]))
    return float(np.mean(n))


def supply(say, a) -> dict:
    got, out, more, gate, runs, every = {}, {}, {}, [], range(SUPPLY_RUNS), {**SUPPLY, **MORE_SUPPLY}
    formula = {c: next(iter(fills(tape(c).map_id))) for c in every}
    every = {c: tuple(f for f in v if f != formula[c]) for c, v in every.items()}
    _pool([((c, f, r), f"{c}, fill {f}", {"part": "supply", "cap": c, "fill": f, "seeds": [100 * r + i for i in runs]}) for c in every for f in every[c] for r in range(REPS)], got.__setitem__, a)
    say(f"  mobs in view along the recorded path, simulated / real; {REPS} times {SUPPLY_RUNS} runs, [the least and the most of a run]")
    for c, both in every.items():
        if c == next(iter(MORE_SUPPLY)):
            _beside(say)
        real = really_in_view(c)
        mean, minute = float(np.mean([n for _, n in real])), defaultdict(list)
        for t, n in real:
            minute[int(t // 60)].append(n)
        q = [np.array(v) for v in minute.values()]
        rng = np.random.default_rng(0)
        own = np.percentile([np.concatenate([q[i] for i in rng.integers(0, len(q), len(q))]).mean() for _ in range(1000)], (2.5, 97.5))
        for f in both:
            v = [np.array(got[c, f, r]) / mean for r in range(REPS)]
            each = [float(x.mean()) for x in v]
            name = f"the formula's {formula[c]}{' = its own census' if formula[c] in {**SUPPLY, **MORE_SUPPLY}[c] else ''}" if f is None else f"its own census {f}"
            (out if c in SUPPLY else more)[f"{c}, {name}"] = {"real": mean, "simulated / real": each, "runs": [[float(y) for y in x] for x in v]}
            say(f"    {c:4s}{TAPES.get(c) or MORE_TAPES[c]:26s} really {mean:.2f} [{own[0]:.2f}-{own[1]:.2f}]   {name:19s} {' / '.join(f'{x:.3f}' for x in each)}  [{min(x.min() for x in v):.2f}-{max(x.max() for x in v):.2f}]")
            if f is None and c in SUPPLY:
                mid = float(np.median(each))
                gate.append(_row(f"mobs in view, {c}", f"{mid:.3f}", "0.90-1.10", LOW <= mid <= HIGH, each))
    return {"rows": out, "beside": more, "gate": gate}


# ---- (5) the whole ----------------------------------------------------------------------------------------------------------
DOOR, DOOR_WAS = "neuro/runtime/door.py", "neuro/runtime/hunt_utility.py"                           # the classes between brain and Motor; where a hunt of before that file has them
OWN = ("neuro/brain", "neuro/motor", "neuro/track", "neuro/config.py", "neuro/humanize.py", "neuro/card/lateness.py", "neuro/nav/links.py", "neuro/nav/navmap.py", "neuro/nav/selfstate.py",
       "neuro/nav/sim.py", DOOR, "styles")  # what a hunt brings of its own (nav/navmap.py: its brain reads a number there; nav/selfstate.py: the mover's of before 2026-12-25 did; nav/sim.py: until
#                                             2026-12-28 its track/facts.py read two)
NOT_ENGINE = ("app", "draw", "exam.py", "tape.py", "experiment.py", "maps.py", "hunts.json", "recordings.json", "sim_seen.json", "offer.json")


def hunts() -> dict:
    return json.loads((DATA / "hunts.json").read_text(encoding="utf-8"))


def engine_files() -> list:
    """All that makes a run of this engine but the brain's side (`OWN`), and what reads its figures (hunt.py, measures.py: a kept forecast holds them)."""
    sim = Path(__file__).resolve().parent
    files = [p for p in sorted(sim.rglob("*")) if p.suffix in (".py", ".json") and p.relative_to(sim).parts[0] not in NOT_ENGINE and p.name not in NOT_ENGINE]
    files += [REPO / "neuro" / p for p in ("nav/body.py", "nav/camera.py", "facing.py", "profile.py", "gamedata.py")]
    return files + sorted((REPO / "profiles").rglob("*.toml")) + [ASSETS / "manifest.json"]


def fingerprint() -> str:
    """Of the engine's files: a forecast made by the same ones is the same. What a hunt brings of its own is not in it: no run of a hunt loads the present one's."""
    h = hashlib.sha256()
    for p in engine_files():
        h.update(p.relative_to(REPO).as_posix().encode() + b"\0" + p.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:10]


def door_of(source: str) -> str:
    """A door.py out of a hunt's own runtime/hunt_utility.py, which loads the keyboard: the classes between its brain and its Motor, word for word."""
    import ast
    tree, lines, out = ast.parse(source), source.splitlines(), ["import math", ""]
    for n in tree.body:
        text = "\n".join(lines[(n.decorator_list[0].lineno if getattr(n, "decorator_list", None) else n.lineno) - 1:n.end_lineno])
        if isinstance(n, ast.ImportFrom) and n.module in ("brain.utility.tiers", "motor") or isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "SIDE":
            out.append(text)
        elif isinstance(n, ast.ClassDef) and n.name in ("Expected", "Hands", "Door"):
            out += ["", "", text]
    return "\n".join(out) + "\n"


def tree_of(rev: str) -> Path:
    """This engine with the brain, the Motor, the door between them, the tracker and the styles of another commit, in a folder of its own: whoever plays a hunt again starts there."""
    d = folder() / "trees" / f"{rev}_{fingerprint()}"
    made = "\n".join((rev, *OWN))        # (a tree made by a shorter list holds a file of the engine's in the hunt's place: it is made again)
    if (d / "whole").exists() and (d / "whole").read_text(encoding="utf-8") == made:
        return d
    show = lambda p: subprocess.run(["git", "show", f"{rev}:{p}"], cwd=REPO, capture_output=True).stdout.decode("utf-8")      # noqa: E731 ("": the commit has none)
    door = "" if (its := show(DOOR)) else door_of(show(DOOR_WAS))
    if "class Door" not in its + door:
        raise SystemExit(f"{rev} has no Door, neither in {DOOR} nor in {DOOR_WAS}: what stood between that hunt's brain and its Motor is not known, so it cannot be played again")
    shutil.rmtree(d, ignore_errors=True)
    keep = shutil.ignore_patterns("__pycache__")
    for part in ("neuro", "profiles", "styles", "assets/mcw"):
        shutil.copytree(REPO / part, d / part, ignore=keep)
    for part in OWN:
        p = d / part
        old = subprocess.run(["git", "archive", rev, part], cwd=REPO, capture_output=True)
        if old.returncode:                  # (the hunt's commit has none: the engine's stays, for who imports it - its own brain asks nothing of it)
            continue
        if p.is_dir():
            shutil.rmtree(p)
        tarfile.open(fileobj=io.BytesIO(old.stdout)).extractall(d, filter="data")
    if door:                                # (a commit of before door.py: out of its hunt_utility.py)
        (d / DOOR).write_text(door, encoding="utf-8")
    (d / "whole").write_text(made, encoding="utf-8")
    return d


TRUE = ("touches a kill", "hits a minute", "casts that hit nothing, %", "mobs alive", "mobs in view", "HP lost an hour", "deaths")


def played(s: dict) -> dict:
    """A run read as a hunt (hunt.py), its five-minute parts, and what the world knows of it (measures.py)."""
    from . import hunt
    settings = Settings.from_dict(s)
    r = Run(settings).watch()
    r.film, row = [], {"seed": settings.seed, "error": None}
    try:
        r.run()
    except (KeyError, IndexError, TypeError, ValueError, ArithmeticError, AttributeError) as e:
        r.close()
        return {**row, "error": repr(e)}
    h = hunt.of_run(r)
    m = r.measures()["figures"]
    row |= {"read": hunt.figures(h, settings.map, r.world.first), "parts": parts_of(h), "true": {k: m[k] for k in TRUE}, "stop": r.stop, "late_stop": r.late_stop, "died": r.died, "fell": r.fell, "seconds": r.seconds,
            "fill": r.world.fill}
    r.close()
    return row


def parts_of(h) -> list:
    """EXP and kills an hour of each five minutes of it."""
    from . import hunt
    end = h.t[-1] - h.t[0]
    return [hunt.rates(h, until=u + 300.0, since=u) for u in np.arange(0.0, end - 60.0, 300.0)]


def medians(q: dict, rows: list) -> list:
    """The EXP an hour of a forecast: the median of each repetition of RUNS runs (REPS of them for a hunt of the gate, one for another)."""
    v = [r["read"]["EXP an hour"] if not r["error"] else math.nan for r in rows[:runs_of(q)]]
    return [float(np.nanmedian(v[i:i + RUNS])) for i in range(0, len(v), RUNS)]


def runs_of(q: dict) -> int:
    return RUNS * q.get("repetitions", REPS if q["gate"] else 1)


def _same_runs(was: dict, now: dict) -> bool:
    """Do two heads of a forecast stand for the same runs: the settings, and the commit whose brain plays them, written short or long. The texts and how many runs are asked for decide no row."""
    a, b = was["the brain's commit"], now["the brain's commit"]
    return was["settings"] == now["settings"] and (a.startswith(b) or b.startswith(a))


def forecast(q: dict, a) -> dict:
    """The forecast of a hunt by this engine: its rows, the ones there already kept. Those of other settings or of another commit's brain are thrown away."""
    d = folder() / "forecasts" / f"{re.sub('[^a-z0-9]+', '_', q['name'].lower())}_{fingerprint()}"
    s = Settings.from_dict(q["settings"])
    head = {"hunt": q["name"], "folder": q["folder"], "the brain's commit": q["commit"], "why": q["why"], "settings": s.to_dict(), "changed": s.changed(), "seeds": f"1-{runs_of(q)}", "engine": commit()}
    f, kept = d / "runs.jsonl", {}
    if f.exists() and _same_runs(json.loads((d / "forecast.json").read_text(encoding="utf-8")), head):
        kept = {r["seed"]: r for r in map(json.loads, f.read_text(encoding="utf-8").splitlines())}
    todo = [i for i in range(1, runs_of(q) + 1) if i not in kept]
    if todo:
        tree = tree_of(q["commit"])         # (first: a commit that cannot be played costs no row that is there)
        d.mkdir(parents=True, exist_ok=True)
        if not kept:
            f.unlink(missing_ok=True)       # (before the new head is there: broken off between the two, no row of another brain stands under it)
            (d / "forecast.json").write_text(json.dumps({**head, "begun": f"{datetime.now():%Y-%m-%d %H:%M:%S}"}, indent=1), encoding="utf-8")

        def done(name, row):
            kept[row["seed"]] = row
            with open(f, "a", encoding="utf-8") as o:
                o.write(json.dumps(row, default=float) + "\n")
        jobs = [(q["name"], f"hunt {q['name']}, seed {i}", {"part": "hunt", "settings": {**s.to_dict(), "seed": i}}) for i in todo]
        _pool(jobs, done, a, tree)
        (d / "forecast.json").write_text(json.dumps({**head, "done": f"{datetime.now():%Y-%m-%d %H:%M:%S}", "EXP an hour, the median of each repetition": medians(q, [kept[i] for i in sorted(kept)])},
                                                    indent=1), encoding="utf-8")
    return {"head": json.loads((d / "forecast.json").read_text(encoding="utf-8")), "rows": [kept[i] for i in sorted(kept)][:runs_of(q)]}


def whole(say, a) -> dict:
    """The forecasts first, every one of them; then the hunts."""
    from . import hunt
    all_, out, gate = hunts(), {}, []
    picked = [q for q in all_["hunts"] if not a.hunt or q["name"] in a.hunt]
    told = {q["name"]: forecast(q, a) for q in picked}
    say("  each figure: the live hunt | the forecast's median [5-95 % of its runs]; read by one program (hunt.py)")
    for q in picked:
        rows, s, d = told[q["name"]]["rows"], Settings.from_dict(q["settings"]), Path(all_["where"]) / q["folder"]
        good, bad = [r for r in rows if not r["error"]], [r for r in rows if r["error"]]
        say(f"  HUNT {q['name']}: {q['folder']}, {s.character.profile}, map {s.map}, {s.seconds / 60:.0f} min, the brain of {q['commit']}, fill {good[0]['fill']}; {len(good)} runs"
            + (f", {len(bad)} broke off ({bad[0]['error']})" if bad else "") + (f", {n} ended early by the card's lateness" if (n := sum(bool(r.get("late_stop")) for r in good)) else "") + f"; forecast of {told[q['name']]['head'].get('done')}")
        if not d.exists():
            say(f"    no folder {d}: not read")
            continue
        sheet = _sheet(s)
        h = hunt.live(d, _roles(sheet))
        real, parts = hunt.figures(h, s.map, sheet), parts_of(h)
        table = {}
        for k in hunt.RATES + hunt.TEN + hunt.SAID:
            v = np.array([r["read"][k] for r in good if r["read"].get(k) is not None], float)
            if not len(v):
                continue
            lo, mid, hi = np.percentile(v, (5, 50, 95))
            table[k] = {"live": real[k], "forecast": [float(mid), float(lo), float(hi)], "inside": real[k] is not None and lo - 1e-9 <= real[k] <= hi + 1e-9}
            say(f"    {k:42s}{'-' if real[k] is None else _n(real[k]):>9s} | {_n(mid):>8s} [{_n(lo)}-{_n(hi)}]" + ("" if table[k]["inside"] or real[k] is None else
                                                                                                                  f"   outside{f', {100 * (real[k] / mid - 1):+.0f} %' if mid else ''}"))
        reps = medians(q, rows)
        mid = float(np.median(reps))
        off = real["EXP an hour"] / mid - 1
        say(f"    EXP an hour, live / the forecast's median ({', '.join(f'{x:,.0f}' for x in reps)}: a repetition of {RUNS} runs each): {100 * off:+.1f} %")
        n = min(len(parts), min(len(r["parts"]) for r in good))
        say("    by five minutes, EXP an hour, live | forecast: " + ";  ".join(f"{parts[i]['EXP an hour']:,.0f} | {np.median([r['parts'][i]['EXP an hour'] for r in good]):,.0f}" for i in range(n)))
        say("    what the world knows of the runs: " + ", ".join(f"{k} {_n(np.median([r['true'][k] for r in good if r['true'][k] is not None]))}" for k in TRUE))
        out[q["name"]] = {"table": table, "repetitions": reps, "off": off, "parts": parts[:n], "minutes": real["minutes"]}
        if q["gate"]:
            gate.append(_row(f"EXP an hour of hunt {q['name']}, live {real['EXP an hour']:,.0f}, forecast {mid:,.0f}", f"{100 * off:+.1f} %", "15 % at most", abs(off) <= HUNT, reps))
    say("  not read: " + all_["not read"])
    if not a.hunt:
        gate.append({**_row("the user's own 15 minutes in the simulator on The Murky Swamp II", "OPEN: the sitting (--mine PLAY.jsonl)", "15 % at most", False), "open": True})
    return {"hunts": out, "gate": gate}


def _sheet(s: Settings) -> Sheet:
    c = s.character
    return Sheet(c.profile, c.changes, c.buffs)


def _roles(sheet: Sheet) -> dict:
    """{key: role} of a character, as the bot names them."""
    from ..motor import gestures as G
    return {k: r for r, k in G.roles_of(sheet.prof).items()}


def _n(v) -> str:
    return f"{v:,.0f}" if abs(v) >= 1000 else f"{v:.1f}" if abs(v) >= 100 else f"{v:.2f}"


# ---- the user's own hunt ----------------------------------------------------------------------------------------------------
MINE = {int(m): v for m, v in WHAT["his own hunts on a map"].items()}


def of_play(steps, keys, end: float) -> dict:
    """EXP an hour of play: rests (measures.py: 8 s and more with no key of play) left out."""
    from .measures import rests
    cut = sum(b - a for a, b in rests(keys, end))
    return {"minutes": end / 60, "of play": (end - cut) / 60, "EXP an hour of play": 3600 * sum(e for t, e in steps if t <= end) / (end - cut), "kills an hour of play": 3600 * sum(t <= end for t, _ in steps) / (end - cut)}


def levels_on(cap: str) -> list:
    """The levels he had on a recording."""
    return sorted({Sheet(profile, changes).prof.level for c, profile, changes, _ in [*SETS.values(), *MORE.values()] if c == cap})


def recorded(cap: str) -> dict:
    q = tape(cap)
    t0 = float(q.T[0])
    return of_play([(t - t0, e) for t, e in q.steps], [(t - t0, k, d) for t, k, d in q.keys if t >= t0], float(q.T[-1]) - t0)


def mine(say, a) -> dict:
    """His play in the simulator (app/session.py's log) beside his recordings on that map."""
    rows = [json.loads(x) for x in Path(a.mine).read_text(encoding="utf-8").splitlines() if x.strip()]
    s = Settings.from_dict(rows[0]["head"]["settings"])
    ev, keys = [r["e"] for r in rows if "e" in r], [(k[0], k[2], bool(k[3])) for r in rows if (k := r.get("k"))]
    from .events import Kill
    at = Kill._fields.index("exp")
    steps = [(e[1], e[1 + at]) for e in ev if e[0] == "kill"]
    end = max([r["end"]["seconds"] for r in rows if "end" in r] + [e[1] for e in ev])
    me, own = of_play(steps, keys, end), {c: recorded(c) for c in MINE.get(s.map, ())}
    changed, was = s.changed(), {c: levels_on(c) for c in own}
    level = s.character.changes.get("level")
    if as_then := [c for c, v in was.items() if level in v]:            # (what he was is no change of the game)
        changed = [x for x in changed if x != f"character.level: {level}"]
    say(f"  you, {s.character.profile} on map {s.map}, {me['minutes']:.1f} min, {me['of play']:.1f} of play: {me['EXP an hour of play']:,.0f} EXP and {me['kills an hour of play']:,.0f} kills an hour of play"
        + (f"; at level {level}, as he was on {' and '.join(as_then)}" if as_then else "") + (f"; NOT THE REAL GAME'S: {', '.join(changed)}" if changed else ""))
    for c, v in own.items():
        say(f"  {c} (level {' and '.join(map(str, was[c]))}): {v['minutes']:.1f} min, {v['of play']:.1f} of play: {v['EXP an hour of play']:,.0f} EXP, {v['kills an hour of play']:,.0f} kills an hour of play")
    if not own:
        return {"mine": me, "gate": []}
    mean = float(np.mean([v["EXP an hour of play"] for v in own.values()]))
    off = me["EXP an hour of play"] / mean - 1
    return {"mine": me, "recorded": own, "gate": [_row("the user's own hunt in the simulator, EXP an hour of play", f"{100 * off:+.1f} % of {mean:,.0f}", "15 % at most", abs(off) <= HUNT and me["of play"] >= 10)]}


# ---- all of it --------------------------------------------------------------------------------------------------------------
def _pool(jobs: list, done, a, tree: Path | None = None) -> None:
    from .experiment import HuntOn, pool
    try:
        pool(jobs, done, "neuro.sim.exam", tree, a.workers, a.beside_a_hunt, say=lambda x: print(x, file=sys.stderr, flush=True))
    except HuntOn as e:
        raise SystemExit(str(e))


def work() -> None:
    """A worker: a job a line in, an answer a line out."""
    do = {"windows": lambda j: windows(j["cap"], j["how"], j["seeds"]), "supply": lambda j: [supplied(j["cap"], j["fill"], s) for s in j["seeds"]], "hunt": lambda j: played(j["settings"])}
    for line in sys.stdin:
        j = json.loads(line)
        print("ROW", json.dumps(do[j["part"]](j), default=float), flush=True)


def verdict(say, out: dict) -> bool:
    rows = [(p, r) for p, q in out.items() for r in q.get("gate", ())]
    say("THE VALIDITY GATE")
    for p, r in rows:
        three = f"   ({' / '.join(f'{x:,.3f}' if x < 100 else f'{x:,.0f}' for x in r['repetitions'])})" if r["repetitions"] else ""
        say(f"  {'open  ' if r.get('open') else 'MET   ' if r['met'] else 'MISSED'} {p:7s} {r['row']}: {r['value']} ({r['limit']}){three}")
    return all(r["met"] or r.get("open") for _, r in rows)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m neuro sim exam", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("parts", nargs="*", metavar="PART", help=f"{', '.join(PARTS)}; none: all of them")
    ap.add_argument("--hunt", action="append", default=[], metavar="NAME", help="whole: only this hunt of data/hunts.json")
    ap.add_argument("--mine", type=Path, metavar="PLAY.jsonl", help="the log of your own play in the window, beside your recordings; no other part")
    ap.add_argument("--workers", type=int, default=4, help="processes at idle priority, 4 at most")
    ap.add_argument("--beside-a-hunt", action="store_true", help="go on beside a live hunt, with 2 workers at most")
    a = ap.parse_args(argv)
    if bad := [p for p in a.parts if p not in PARTS]:
        ap.error(f"{', '.join(bad)}: the parts are {', '.join(PARTS)}")
    engine, text, out = commit() or "unknown", [], {}

    def say(line: str) -> None:
        text.append(line)
        print(line, flush=True)
    client = json.loads((ASSETS / "manifest.json").read_text(encoding="utf-8")).get("built")
    say(f"THE EXAM OF THE SIMULATOR, {datetime.now():%Y-%m-%d %H:%M}, engine {engine} (fingerprint {fingerprint()}), the client's data of {client}")
    d = folder() / "reports" / f"{datetime.now():%Y%m%d_%H%M%S}_{engine[:8]}{'_dirty' if engine.endswith('dirty') else ''}"
    do = {"mine": mine} if a.mine else {p: globals()[p] for p in PARTS if not a.parts or p in a.parts}
    for p, f in do.items():
        t = time.perf_counter()
        say(p.upper() + (f"   (measured on: {WHAT['measured on'][p]})" if p in WHAT["measured on"] else ""))
        out[p] = f(say, a)
        out[p]["seconds"] = round(time.perf_counter() - t, 1)
        say(f"  {out[p]['seconds']:.0f} s with {a.workers} workers")
    met = verdict(say, out)
    size = sum(os.path.getsize(os.path.join(r, f)) for r, _, v in os.walk(folder()) for f in v)
    say(f"  {folder()}: {size / 2 ** 30:.2f} GB (tapes, forecasts, the hunts' own code; the forecasts and trees may be deleted)")
    d.mkdir(parents=True)
    (d / "exam.txt").write_text("\n".join(text) + "\n", encoding="utf-8", newline="\n")
    (d / "exam.json").write_text(json.dumps({"engine": engine, "fingerprint": fingerprint(), "client": client, "at": f"{datetime.now():%Y-%m-%d %H:%M}", "parts": out}, indent=1, default=float), encoding="utf-8")
    print(f"-> {d / 'exam.txt'}")
    return 0 if met else 1


__all__ = ["main", "work", "windows", "ratio", "supplied", "forecast", "hunts", "our_hits", "their_hits"]
