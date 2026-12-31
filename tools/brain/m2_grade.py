"""PLAN-motor step M2: THE GATE AGAINST THE USER'S OWN RANGE (E5 e, APPROVED 2026-12-11), run on the fake clock.

    python tools/brain/m2_grade.py [--seeds 1 2 3] [--only JJ2-2 ...] [--tag NAME] [--noop off]

For each graded stretch G (style_fit.GRADE) the Motor re-plays G's intents (resynth.synth) once a seed, and the
seeds are judged TOGETHER: a row's value = the median over the seeds.
- the hand: each judged row's distance to G against the user's own range (m2_gate.py's cache: every other stretch
  of the state re-sampled against G) - unusual = above 95 % of the range, beyond = above its largest value; the
  stretch passes with at most 2 rows unusual and none beyond; a row is judged only when at least 5 % of its range's
  re-samples are (m2_gate.RANGE_MIN_SHARE; decision 1 of 2026-12-11);
- the classifier: the AUC against G not above 95 % of the user's own range of AUCs;
- the steady rhythm: inside the middle 99 % of the user's own rhythm medians of the state (G's re-samples included);
- the tick-phase check on the seeds' events together (each against its own run's ticks): n x R^2 <= 4.6;
- the blind check: the sum of n x R^2 over the 60 s windows of the seeds together within Gamma(N, 1)'s 99 %;
- nothing replayed: 0 on every seed.
The old KeyDriver (seeds together; stored streams, seeds 1-9: resynth.before) is put through the same rule beside it. Reported, not gated: how a chord's two
holds move together (r of their logs) per seed, beside the user's stretches'.
`--noop off`: the Motor without the jump presses that do nothing (the "before" of decision 3).

Outputs: F:\\dev\\maple-corpus\\work\\motor\\m2\\gate\\run[_TAG].json / .md.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.append(str(HERE))
import likeness as L  # noqa: E402
import m2_gate as MG  # noqa: E402
import resynth as R  # noqa: E402
from style_fit import GRADE  # noqa: E402

UNUSUAL, MAX_UNUSUAL, AUC_P, RHYTHM_P, TICK_NR2, BLIND_P = 0.05, 2, 0.05, 0.01, 4.6, 0.01
SHOW = ("hold.jump", "lag1.jump", "ev.per_sec")


def chord_r(S: dict):
    o = S.get("chord.corr_holds")
    if not o or len(o[1]) < 10:
        return None, 0
    a = np.array(o[1], float)
    return float(np.corrcoef(a[:, 0], a[:, 1])[0, 1]), len(a)


def phases(events: list, ticks) -> np.ndarray:
    ticks = np.asarray(ticks, float)
    t = np.array([e["t"] for e in events], float)
    i = np.searchsorted(ticks, t, "right") - 1
    ok = (i >= 0) & (i + 1 < len(ticks))
    return 2 * np.pi * (t[ok] - ticks[i[ok]]) / (ticks[i[ok] + 1] - ticks[i[ok]])


def together(runs: list, s: dict, G: str, pool: dict, style) -> dict:
    """`runs`: one resynth.synth result a seed -> the rows of the seeds together and the verdicts."""
    kr = s["key_role"]
    cands, ph, bz, per = [], [], [], []
    for run in runs:
        keys = L.clip(run["keys"], s["iv"])
        c = MG.candidate(run["keys"], s, G)
        cands.append(c)
        ph.append(phases(keys, run["ticks"]))
        z = MG.blind_z([e for e in keys if e["key"] in kr])
        bz += z
        S = L.stats(run["keys"], s["iv"], kr, L.BANK_GRID)
        r, n = chord_r(S)
        per.append({"d": [None if math.isnan(x) else round(float(x), 4) for x in c["d"]], "auc": c["auc"],
                    "rhythm": c["rhythm"], "tick_nR2": round(len(ph[-1]) * float(np.hypot(np.cos(ph[-1]).mean(), np.sin(ph[-1]).mean())) ** 2, 3),
                    "tick_n": len(ph[-1]), "blind": MG.summaries(z), "events": len(keys), "refused": run["refused"],
                    "replayed": L.replayed(run["played"], style) if style is not None and "played" in run else None,
                    "played": len(run.get("played", ())), "chord_r": r, "chord_n": n,
                    "walk_presses": sum(1 for e in keys if e["down"] and kr.get(e["key"]) in ("left", "right"))})
    med = {"d": np.nanmedian(np.array([c["d"] for c in cands]), axis=0), "j": np.all([c["j"] for c in cands], axis=0),
           "auc": float(np.median([c["auc"] for c in cands])), "rhythm": float(np.nanmedian([c["rhythm"] for c in cands]))}
    rows = MG.score(med, pool, G)
    hand = {n: r for n, r in rows.items() if "." in n and r["judged"]}
    unusual = [n for n, r in hand.items() if r["p"] < UNUSUAL]
    beyond = [n for n, r in hand.items() if r["value"] > r["null"]["max"]]
    allph = np.concatenate(ph)
    nr2 = len(allph) * float(np.hypot(np.cos(allph).mean(), np.sin(allph).mean())) ** 2
    bl = MG.summaries(bz)
    rep = [p["replayed"] for p in per if p["replayed"] is not None]
    met = {"hand": len(unusual) <= MAX_UNUSUAL and not beyond, "auc": rows["auc"]["p"] >= AUC_P,
           "rhythm": rows["rhythm"]["p_with_G"] >= RHYTHM_P, "tick": nr2 <= TICK_NR2, "blind": bl["p_sum"] >= BLIND_P,
           "replayed": all(x == 0 for x in rep)}
    return {"rows": rows, "judged": len(hand), "unusual": unusual, "beyond": beyond, "tick": {"n": len(allph), "nR2": round(nr2, 3)},
            "blind": bl, "replayed": rep, "per_seed": per, "met": met}


def md_of(G: str, rec: dict, seeds: list) -> str:
    f = lambda x, d=3: "-" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.{d}f}"   # noqa: E731
    b, k = rec["bot"], rec["keydriver"]
    out = [f"### {G} (the user's own range: {', '.join(rec['pool'])})", "",
           "| row | the bot, seeds " + " / ".join(map(str, seeds)) + " | together (median) | the range: p50 / p95 / max | "
           "share of the range at or above | | the old KeyDriver, together | |", "|---|---|---|---|---|---|---|---|"]
    for i, n in enumerate(L.HAND):
        r, kr = b["rows"][n], k["rows"][n]
        mark = lambda rr, t: ("not judged" if not rr["judged"] else "**BEYOND**" if n in t["beyond"] else  # noqa: E731
                              "**unusual**" if n in t["unusual"] else "inside")
        out.append(f"| {n} | " + " / ".join(f(p["d"][i]) for p in b["per_seed"]) + f" | {f(r['value'])} | "
                   f"{f(r['null']['p50'])} / {f(r['null']['p95'])} / {f(r['null']['max'])} | {f(r['p'])} | {mark(r, b)} | "
                   f"{f(kr['value'])} | {mark(kr, k)} |")
    out += ["", "| Row | Gate | The bot | | The old KeyDriver | |", "|---|---|---|---|---|---|"]
    ok = lambda m: "met" if m else "**MISSED**"   # noqa: E731
    for name, t in (("bot", b), ("kd", k)):
        t["_hand"] = f"{len(t['unusual'])} unusual of {t['judged']} judged" + (f" ({', '.join(t['unusual'])})" if t["unusual"] else "") + \
            f"; {len(t['beyond'])} beyond" + (f" ({', '.join(t['beyond'])})" if t["beyond"] else "")
    ra, ka = b["rows"]["auc"], k["rows"]["auc"]
    rr, kr = b["rows"]["rhythm"], k["rows"]["rhythm"]
    out += [
        f"| the hand | at most 2 unusual, none beyond | {b['_hand']} | {ok(b['met']['hand'])} | {k['_hand']} | {ok(k['met']['hand'])} |",
        f"| the classifier's AUC | not above 95 % of the user's own (p95 {f(ra['null']['p95'])}) | "
        + " / ".join(f(p["auc"]) for p in b["per_seed"]) + f" -> {f(ra['value'])} (share at or above {f(ra['p'])}) | {ok(b['met']['auc'])} | "
        f"{f(ka['value'])} ({f(ka['p'])}) | {ok(k['met']['auc'])} |",
        f"| the steady rhythm | inside the user's own (G's {f(rr['G_rhythm'], 4)} s; the range {f(rr['null']['min'], 3)}-{f(rr['null']['max'], 3)}) | "
        + " / ".join(f(p["rhythm"], 4) for p in b["per_seed"]) + f" -> {f(rr['value'], 4)} s (two-sided share {f(rr['p_with_G'])}) | "
        f"{ok(b['met']['rhythm'])} | {f(kr['value'], 4)} ({f(kr['p_with_G'])}) | {ok(k['met']['rhythm'])} |",
        f"| the tick-phase, seeds together | n x R^2 <= 4.6 | per seed " + " / ".join(f(p["tick_nR2"], 2) for p in b["per_seed"])
        + f"; together {f(b['tick']['nR2'], 2)} (n {b['tick']['n']}) | {ok(b['met']['tick'])} | {f(k['tick']['nR2'], 1)} | {ok(k['met']['tick'])} |",
        f"| blind, 60 s windows of the seeds together | the sum within Gamma(N, 1)'s 99 % | sum {f(b['blind']['sum'], 1)} over "
        f"{b['blind']['N']} windows, p {f(b['blind']['p_sum'])}; {b['blind']['over3']} over 3 | {ok(b['met']['blind'])} | "
        f"p {b and k['blind']['p_sum']:.2g} | {ok(k['met']['blind'])} |",
        f"| gestures replayed | 0 | " + " / ".join(f"{p['replayed']} of {p['played']}" for p in b["per_seed"]) + f" | {ok(b['met']['replayed'])} | - | - |",
        "", "Reported: a chord's two holds, r of their logs - the bot " + " / ".join(f"{f(p['chord_r'], 2)} (n {p['chord_n']})" for p in b["per_seed"])
        + "; the user: " + ", ".join(f"{n} {f(r, 2)} (n {c})" for n, (r, c) in rec["chord_r_user"].items())
        + "; the old KeyDriver " + " / ".join(f(p["chord_r"], 2) for p in k["per_seed"]),
        "Key events " + " / ".join(str(p["events"]) for p in b["per_seed"]) + f" (the user {rec['user_events']}); walk presses "
        + " / ".join(str(p["walk_presses"]) for p in b["per_seed"]) + f" (the user {rec['user_walk']}); intents refused "
        + " / ".join(str(p["refused"]) for p in b["per_seed"])]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--style", default=str(R.STYLE))
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--tag", default="")
    ap.add_argument("--noop", choices=("on", "off"), default="on")
    a = ap.parse_args()
    if a.noop == "off":
        import neuro.config as C                           # (the Motor imports its config when it is made)
        cfg = C.Motor
        C.Motor = R.MotorCfg = lambda **kw: cfg(**{"noop_jumps": False, **kw})
    style = json.loads(Path(a.style).read_text(encoding="utf-8"))
    null = MG.load_null()
    result, md = {}, []
    for G in GRADE:
        if a.only and G not in a.only:
            continue
        s = R.stretch(G)
        kr = s["key_role"]
        pool = MG.pool_of(null, G, set())
        bot = together([R.synth(G, style, seed) for seed in a.seeds], s, G, pool, style)
        kd = together([R.before(G, seed) for seed in a.seeds], s, G, pool, None)
        cu = {}
        for n in [G] + pool["F"]:
            x = R.stretch(n)
            cu[n] = chord_r(L.stats(x["keys"], x["iv"], x["key_role"], L.BANK_GRID))
        rec = {"pool": pool["F"], "bot": bot, "keydriver": kd, "chord_r_user": cu, "user_events": len(s["keys"]),
               "user_walk": sum(1 for e in s["keys"] if e["down"] and kr.get(e["key"]) in ("left", "right")),
               "passes": all(bot["met"].values())}
        result[G] = rec
        md.append(md_of(G, rec, a.seeds))
        print(md[-1], flush=True)
    tag = ("_" + a.tag if a.tag else "") + ("" if not a.only else "_" + "_".join(a.only))
    MG.OUT.mkdir(parents=True, exist_ok=True)
    (MG.OUT / f"run{tag}.json").write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")
    (MG.OUT / f"run{tag}.md").write_text("\n\n".join(md) + "\n", encoding="utf-8")
    print("\n" + "; ".join(f"{G}: {'PASSES' if r['passes'] else 'MISSED ' + ', '.join(k for k, v in r['bot']['met'].items() if not v)}"
                           for G, r in result.items()))


if __name__ == "__main__":
    main()
