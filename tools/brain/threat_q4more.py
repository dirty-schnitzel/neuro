"""Question 4 beside the gate's split (threat_casts.py's q4.json is the FIT -> GRADE answer): the same habit-table
models, (a) graded only on the GRADE casts where the threat key can matter (the nearest surviving mob within 100 px,
or a surviving mob closing with a time to contact under 1 s), and (b) LEAVE ONE STRETCH OUT over all 14 stretches
(fitted on 13, scored on the one left out, summed) - more casts scored than GRADE alone, the same rules. BK is never
used. Reads casts.json; prints; writes q4_more.json.

    python tools/brain/threat_q4more.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import threat_lib as tl  # noqa: E402
import threat_casts as tcz  # noqa: E402
import replay_combat as rc  # noqa: E402


def main():
    rows = json.loads((tl.OUT / "casts.json").read_text(encoding="utf-8"))
    use = [r for r in rows if r["ctx"] and r["kind"] in rc.ROWS and r["seen"] and r["group"] != "BK"]
    fit = [r for r in use if r["group"] == "fit"]
    grade = [r for r in use if r["group"] == "grade"]
    hot = [r for r in grade if (r.get("near_gap") is not None and r["near_gap"] < 100)
           or (r.get("min_ttc") is not None and r["min_ttc"] < 1.0)]
    models = [("base", None, False)] + [(f"+{k}", f, False) for k, f in tcz.KEYS.items()] + \
             [(f"band->{k}", f, True) for k, f in tcz.KEYS.items()]
    out = {"hot_graded": {}, "loso": {}}
    print(f"(a) GRADE casts under threat: {len(hot)} of {len(grade)} (fitted on {len(fit)})")
    for name, f, rep in models:
        v = tcz.evaluate(fit, hot, f, rep)
        v.pop("fit_cell_counts")
        out["hot_graded"][name] = v
        print(f"   {name:16} LL5 {v['ll5']:7.1f} match5 {v['match5']:.3f}  LLoffered {v['ll_offered']:7.1f} "
              f"match {v['match_offered']:.3f}")
    specs = sorted({r["spec"] for r in use})
    print(f"(b) leave one stretch out over {len(specs)} stretches, {len(use)} casts")
    for name, f, rep in models:
        ll5 = llo = m5 = mo = n = 0
        for s in specs:
            v = tcz.evaluate([r for r in use if r["spec"] != s], [r for r in use if r["spec"] == s], f, rep)
            ll5 += v["ll5"]; llo += v["ll_offered"]; m5 += v["match5"] * v["n_graded"]; mo += v["match_offered"] * v["n_graded"]
            n += v["n_graded"]
        out["loso"][name] = {"n": n, "ll5": round(ll5, 1), "match5": round(m5 / n, 4), "ll_offered": round(llo, 1),
                             "match_offered": round(mo / n, 4)}
        print(f"   {name:16} LL5 {ll5:8.1f} match5 {m5 / n:.3f}  LLoffered {llo:8.1f} match {mo / n:.3f}")
    (tl.OUT / "q4_more.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
