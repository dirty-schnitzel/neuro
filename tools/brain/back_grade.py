"""PLAN-utility step 2a: THE BACKWARD JUMP-SHOT'S OWN HAND ROWS against the user's own range (PLAN-motor E5 e).

    python tools/brain/back_grade.py [--seeds 1 2 3] [--reps 1000] [--style FILE]

THE RULES (fixed before any graded number was seen):
- G, the graded stretch = the five stays of style_fit.BACK_GRADE, each whole (its stay's [t0, t1]); BK, the state's
  other stretch = style_fit.HANDS_ONLY's capture (20261211_231719_1#0), whole. Both are JenkinsJob2's, each read with
  its recorded profile (style_fit.load). A backward shot = a gesture of kind `back_shot` of style_fit.cut(keys,
  key_role, state, t0, t1) - the same cut the style file was fitted with.
- THE BOT: each stay of G is re-synthesized through the Motor on the fake clock exactly as resynth.synth does for a
  stretch (resynth.acts_of of the stay's cut, resynth.run_motor with the style file, the stay's own recorded state,
  the roles from its profile), seeds 1, 2, 3; the bot's key stream is cut by style_fit.cut with the same key_role and
  state over the stay's interval, and its `back_shot` gestures taken. Reported per seed: back_shot intents asked,
  played (not refused), refused, and back_shot gestures the cut finds in the bot's stream.
- THE ROWS, one statistic each over a sample's back_shot gestures, all from the jump key-down or a press's own:
  off (attack down - jump down), jh (jump hold), ah (attack hold), wh (A's hold - the side-of-the-shot walk key),
  bh (B's hold = B's up - B's down = ad + bo - bd, only where bd exists, i.e. B was the gesture's own press), bo (B's
  up - A's down: the A-B overlap). ad, bd, aa: reported (medians), not gated - the brief names six rows.
- DITHER AND DISTANCE, as likeness.py takes its hand statistics (PLAN-motor E5 a): every stream's events are moved by
  a uniform +- half the device's period BEFORE the cut (likeness.dither; the bank's keyboard 7.5 ms; the fake clock
  has no device and is dithered by 7.5 ms too, as likeness / m2_gate do - L.BANK_GRID); the distance between two
  samples = amend_hands.ks(binned=True): the two-sample KS D of the values put on the 30 ms lattice
  (amend_hands.lattice). The lattice is applied to per-gesture times exactly as to a hold's: both are differences
  of key times on the same grid. Dither seeds: G 0, the bot 0 (m2_gate.candidate's default), re-sample r 1000 + r.
- THE USER'S OWN RANGE (E5 e): BK is cut into blocks of 30 s at moments with no key down (m2_noise.cut_blocks, as
  m2_gate.null_pair); a re-sample draws blocks uniformly with replacement until their length reaches G's (the five
  stays' summed length), 1,000 times (rng seed 7). A re-sample's sample = the back_shot gestures of BK (dithered with
  its own seed and cut ONCE on BK's own clock) whose anchor (the jump key-down) lies in a drawn block, a block drawn
  twice giving its gestures twice. This equals laying the blocks back to back and cutting them (m2_gate's way) for
  these rows, which are times inside one gesture; only the cut's `after` / `gap` would differ across a seam, and no
  row reads them. Each re-sample's value = KS(re-sample, G).
- JUDGED: a sample (a re-sample, a bot seed, G) has a value only with 10 or more values of the statistic
  (likeness.MIN_N["d"], m2_gate.hand); a row is judged only when G has 10+, every bot seed has 10+, and at least 5 %
  of the re-samples have 10+ (m2_gate.RANGE_MIN_SHARE). The range = the judged re-samples' values.
- THE VERDICT: the bot's value = the median over the seeds of KS(bot seed, G). Unusual = the share of the range at or
  above the bot's value under 5 % (m2_gate.p_upper, as m2_grade); beyond = above the range's largest value. PASS = at
  most 2 unusual rows and none beyond (M2's hand rule, m2_grade.together).
- A AFTER THE JUMP KEY: for every bot back_shot of every seed, ad > 0 (A's down after the jump key's down); counted
  where not, and the least ad. (The cut only reads A presses between the jump down and the attack down, so the cut
  itself cannot find ad <= 0: the count of intents played vs gestures found is the other half of the check.)
- SIDE: the share of each A side in G, BK and the bot; BK's medians per side, for any side dependence.

Outputs: F:\\dev\\maple-corpus\\work\\utility-plan\\step2a\\grade\\back_grade.json / back_grade.md.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.append(str(HERE))
import amend_hands as AH  # noqa: E402
import likeness as L  # noqa: E402
import m2_gate as MG  # noqa: E402
import m2_noise as N  # noqa: E402
import resynth as R  # noqa: E402
from style_fit import BACK_GRADE, HANDS_ONLY, cut, load  # noqa: E402
from neuro.motor import gestures as GS  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\utility-plan\step2a\grade")
BK = HANDS_ONLY[0][0]
BLOCK_S = 30.0
MIN = L.MIN_N["d"]
ROWS = ("off", "jh", "ah", "wh", "bh", "bo")
SIDE_INFO = ("ad", "bd", "aa")
UNUSUAL, MAX_UNUSUAL = 0.05, 2


def val(g: dict, name: str):
    if name == "bh":
        return None if "bd" not in g else g["ad"] + g["bo"] - g["bd"]
    return g.get(name)


def sample(gs: list) -> dict:
    return {n: [v for v in (val(g, n) for g in gs) if v is not None] for n in ROWS + SIDE_INFO}


def backs(keys: list, key_role: dict, state, t0: float, t1: float, seed: int | None) -> list:
    ev = keys if seed is None else L.dither(keys, L.BANK_GRID, np.random.default_rng(seed))
    return [g for g in cut(ev, key_role, state, t0, t1)["gestures"] if g["kind"] == "back_shot"]


def ks(a, b):
    if len(a) < MIN or len(b) < MIN:
        return None
    return AH.ks(a, b)[0]


def med(v):
    return None if not v else round(float(np.median(v)), 4)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--style", default=str(R.STYLE))
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--reps", type=int, default=1000)
    a = ap.parse_args()
    style = json.loads(Path(a.style).read_text(encoding="utf-8"))
    t_start = time.time()

    # ------------------------------------------------ G: the user's, and the bot's per seed
    G_all, G_raw, per_stay, bot = [], [], [], {s: {"g": [], "asked": 0, "played": 0, "refused_back": 0,
                                                       "refused_all": 0, "found": 0} for s in a.seeds}
    G_len = 0.0
    for cap in BACK_GRADE:
        c, key_role, state = load(cap)
        t0, t1 = c.stay["t"][0], c.stay["t"][1] + 1e-6
        G_len += t1 - t0
        res = cut(c.keys, key_role, state, t0, t1)
        raw = [g for g in res["gestures"] if g["kind"] == "back_shot"]
        G_raw += raw
        gd = backs(c.keys, key_role, state, t0, t1, 0)
        G_all += gd
        acts = [x for x in R.acts_of(res) if t0 <= x["t"] < t1]
        asked = sum(1 for x in acts if x["kind"] == "play" and x["g"]["kind"] == "back_shot")
        st = {"cap": cap, "len_s": round(t1 - t0, 1), "user_back": len(raw), "user_back_dithered": len(gd),
              "sides": {k: sum(1 for g in raw if g["side"] == k) for k in ("left", "right")}, "bot": {}}
        roles = GS.roles_of(c.profile)
        for s in a.seeds:
            run = R.run_motor(acts, state, style, roles, t0, t1, s)
            played = sum(1 for k, _ in run["played"] if k == "back_shot")
            bk_raw = backs(run["keys"], key_role, state, t0, t1, None)
            bk = backs(run["keys"], key_role, state, t0, t1, 0)
            b = bot[s]
            b["g"] += bk
            b["raw"] = b.get("raw", []) + bk_raw
            b["asked"] += asked
            b["played"] += played
            b["refused_back"] += asked - played
            b["refused_all"] += run["refused"]
            b["found"] += len(bk_raw)
            st["bot"][s] = {"asked": asked, "played": played, "found": len(bk_raw), "refused_all": run["refused"],
                            "sides": {k: sum(1 for g in bk_raw if g["side"] == k) for k in ("left", "right")}}
        per_stay.append(st)
        print(cap, json.dumps({k: v for k, v in st.items() if k != "cap"}), flush=True)
    SG = sample(G_all)

    # ------------------------------------------------ BK: blocks, and its back_shots per re-sample's dither
    c, key_role, state = load(BK)
    t0, t1 = c.stay["t"][0], c.stay["t"][1] + 1e-6
    blocks, info = N.cut_blocks(c.keys, [(t0, t1)], BLOCK_S)
    starts = np.array([x for x, _, _ in blocks])
    blen = np.array([y - x for x, y, _ in blocks])
    bk_raw = backs(c.keys, key_role, state, t0, t1, None)
    SBK = sample(backs(c.keys, key_role, state, t0, t1, 0))
    rng = np.random.default_rng(7)
    rangev = {n: [] for n in ROWS}
    nvals = {n: [] for n in ROWS}
    reps_blocks = []
    for r in range(a.reps):
        gs = backs(c.keys, key_role, state, t0, t1, 1000 + r)
        bi = np.searchsorted(starts, [g["t"] for g in gs], "right") - 1
        by = {}
        for g, i in zip(gs, bi):
            by.setdefault(int(i), []).append(g)
        order, tot = [], 0.0
        while tot < G_len:
            i = int(rng.integers(0, len(blocks)))
            order.append(i)
            tot += blen[i]
        reps_blocks.append(len(order))
        S = sample([g for i in order for g in by.get(i, [])])
        for n in ROWS:
            nvals[n].append(len(S[n]))
            d = ks(S[n], SG[n])
            if d is not None:
                rangev[n].append(d)
        if r % 100 == 0:
            print(f"re-sample {r} ({time.time() - t_start:.0f} s)", flush=True)

    # ------------------------------------------------ the rows
    rows, unusual, beyond = {}, [], []
    Sbot = {s: sample(bot[s]["g"]) for s in a.seeds}
    for n in ROWS:
        nul = np.array(rangev[n])
        share = len(nul) / a.reps
        per = {s: ks(Sbot[s][n], SG[n]) for s in a.seeds}
        bot_ok = all(v is not None for v in per.values())
        v = float(np.median(list(per.values()))) if bot_ok else None
        judged = len(SG[n]) >= MIN and bot_ok and share >= MG.RANGE_MIN_SHARE
        p = MG.p_upper(v, nul) if judged else None
        verdict = "not judged"
        if judged:
            if v > nul.max():
                verdict = "BEYOND"
                beyond.append(n)
            elif p < UNUSUAL:
                verdict = "unusual"
            else:
                verdict = "inside"
            if p < UNUSUAL:
                unusual.append(n)
        qq = MG.q(nul)
        rows[n] = {"G_n": len(SG[n]), "BK_n": len(SBK[n]), "bot_n": {s: len(Sbot[s][n]) for s in a.seeds},
                   "resample_n": {"min": int(min(nvals[n])), "p50": float(np.median(nvals[n])), "max": int(max(nvals[n]))},
                   "range_judged_share": round(share, 4), "range": {k: qq.get(k) for k in ("n", "min", "p50", "p95", "max")},
                   "bot": {s: None if x is None else round(x, 4) for s, x in per.items()},
                   "bot_median": None if v is None else round(v, 4), "p": p, "judged": judged, "verdict": verdict,
                   "bk_vs_G": ks(SBK[n], SG[n])}
    passes = len(unusual) <= MAX_UNUSUAL and not beyond

    # ------------------------------------------------ A after the jump key; medians; sides
    allbot = [g for s in a.seeds for g in bot[s]["raw"]]
    ad = [g["ad"] for g in allbot]
    a_after = {"n": len(ad), "not_after": sum(1 for x in ad if not x > 0), "min_ad": None if not ad else round(min(ad), 4)}
    medians = {"G": {n: med(SG[n]) for n in ROWS + SIDE_INFO}, "BK": {n: med(SBK[n]) for n in ROWS + SIDE_INFO}}
    for s in a.seeds:
        medians[f"bot{s}"] = {n: med(Sbot[s][n]) for n in ROWS + SIDE_INFO}
    sides = {"G": {k: sum(1 for g in G_raw if g["side"] == k) for k in ("left", "right")},
             "BK": {k: sum(1 for g in bk_raw if g["side"] == k) for k in ("left", "right")},
             "bot": {s: {k: sum(1 for g in bot[s]["raw"] if g["side"] == k) for k in ("left", "right")} for s in a.seeds}}
    SBK_raw = {"left": sample([g for g in bk_raw if g["side"] == "left"]),
               "right": sample([g for g in bk_raw if g["side"] == "right"])}
    bk_by_side = {k: {n: (med(v[n]), len(v[n])) for n in ROWS + SIDE_INFO} for k, v in SBK_raw.items()}
    bk_side_ks = {n: ks(SBK_raw["left"][n], SBK_raw["right"][n]) for n in ROWS}
    walk = {"G": {w: sum(1 for g in G_raw if g["walk"] == w) for w in (0, 1)},
            "BK": {w: sum(1 for g in bk_raw if g["walk"] == w) for w in (0, 1)},
            "bot": {s: {w: sum(1 for g in bot[s]["raw"] if g["walk"] == w) for w in (0, 1)} for s in a.seeds}}

    out = {"G": list(BACK_GRADE), "G_len_s": round(G_len, 1), "BK": BK, "BK_len_s": round(t1 - t0, 1), "blocks": info,
           "reps": a.reps, "blocks_per_rep": {"min": min(reps_blocks), "max": max(reps_blocks)},
           "per_stay": per_stay, "bot": {s: {k: v for k, v in b.items() if k not in ("g", "raw")} for s, b in bot.items()},
           "rows": rows, "unusual": unusual, "beyond": beyond, "passes": passes, "a_after_jump": a_after,
           "medians": medians, "sides": sides, "walk": walk, "bk_by_side": bk_by_side, "bk_side_ks": bk_side_ks,
           "secs": round(time.time() - t_start)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "back_grade.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    f = lambda x: "-" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.3f}"   # noqa: E731
    md = [f"# The backward jump-shot's hand rows (G {len(G_raw)} shots in {G_len:.0f} s; BK {len(bk_raw)} in "
          f"{t1 - t0:.0f} s; {a.reps} re-samples of {BLOCK_S:.0f} s blocks)", "",
          "| row | G n | BK n | bot n (seeds) | range judged | range p50 / p95 / max | bot " + " / ".join(map(str, a.seeds))
          + " | median | share at or above | verdict |", "|---|---|---|---|---|---|---|---|---|---|"]
    for n, r in rows.items():
        md.append(f"| {n} | {r['G_n']} | {r['BK_n']} | {' / '.join(str(x) for x in r['bot_n'].values())} | "
                  f"{100 * r['range_judged_share']:.1f} % | {f(r['range'].get('p50'))} / {f(r['range'].get('p95'))} / "
                  f"{f(r['range'].get('max'))} | {' / '.join(f(x) for x in r['bot'].values())} | {f(r['bot_median'])} | "
                  f"{f(r['p'])} | {r['verdict']} |")
    md += ["", f"**{'PASS' if passes else 'FAIL'}**: {len(unusual)} unusual ({', '.join(unusual) or '-'}), "
               f"{len(beyond)} beyond ({', '.join(beyond) or '-'}).",
           f"A after the jump key: {a_after['not_after']} of {a_after['n']} bot back_shots not after; least ad "
           f"{a_after['min_ad']} s.", "",
           "| median | " + " | ".join(ROWS + SIDE_INFO) + " |", "|---" * (len(ROWS + SIDE_INFO) + 1) + "|"]
    for k, m in medians.items():
        md.append(f"| {k} | " + " | ".join(f(m[n]) for n in ROWS + SIDE_INFO) + " |")
    md += ["", "Per seed: " + "; ".join(f"seed {s}: asked {b['asked']}, played {b['played']}, refused {b['refused_back']} "
                                         f"(all kinds {b['refused_all']}), found by the cut {b['found']}"
                                         for s, b in bot.items())]
    (OUT / "back_grade.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    print(json.dumps({"sides": sides, "walk": walk, "bk_by_side": bk_by_side, "bk_side_ks": bk_side_ks}, default=str))


if __name__ == "__main__":
    main()
