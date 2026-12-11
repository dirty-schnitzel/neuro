"""fps30 part 2, step 3's gate graded fairly: the 60 and the 30 mob tracker against ONE truth - the hindsight truth
(cache.chains, oracle.py) built from the 60 kept replay (fps30/<CAP>/r60/chains.pkl, made by part2.py CAP r60).

    python tools/perc/fps/grade_cross.py CAP [CAP ...] [--b r30] [--json OUT.json]

Three gradings per capture (tools/perc/track/score.py score(), proto_mobs.sticky / why_switch / ghosts_by_state - all
take "rows: any subset of the ticks"):
  60 all     the 60 tracker's rows on every frame (the plan's own way)
  60 on 30   the 60 tracker's rows only on the frames the 30 run holds (the fair pair)
  30         the 30 tracker's rows (its own frames) against the 60 truth
Pooled over the captures given; replay_mobs.gate_lines prints the step 3 gate rows for each.
The 30 run graded against a truth built from its own kept replay is part2.py's printout (own truth).
"""
import argparse
import json
import pickle
from collections import Counter

import common


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("caps", nargs="+")
    ap.add_argument("--b", default="r30")
    ap.add_argument("--json", default=None)
    a = ap.parse_args()
    common.redirect(step=1)
    import cache
    import dump
    import load
    import proto_mobs as P
    import replay_mobs
    import score as S
    G = common.FPS / common.GRADE
    sets = {"60 all": [], "60 on 30": [], "30": []}
    out = {}
    for cap in a.caps:
        dump.KEPT = "r60"
        tk = load.ticks(cap)
        ch = cache.chains(cap, tk)
        r60 = pickle.loads((G / "r60" / "step3" / f"{cap.replace('#', '_')}.pkl").read_bytes())
        r30 = pickle.loads((G / a.b / "step3" / f"{cap.replace('#', '_')}.pkl").read_bytes())
        keep = {r["n"] for r in r30["rows"]}
        variants = {"60 all": (r60, r60["rows"]), "60 on 30": (r60, [r for r in r60["rows"] if r["n"] in keep]),
                    "30": (r30, r30["rows"])}
        for name, (res, rows) in variants.items():
            s = S.score(tk, ch, rows, S.me_fn(tk))
            f = P.sticky(tk, ch, rows)
            P.why_switch(tk, ch, rows, replay_mobs._Ended(res["ended"]), 0)
            gh = P.ghosts_by_state(tk, ch, rows)
            g = {"score": s, "sticky": f, "why": Counter(P.why_switch.last), "ghosts": gh, "stats": res["stats"],
                 "rem": res["rem"], "ms": res["ms"], "cap": cap}
            sets[name].append(g)
            fnd = 100 * s["found"][1] / max(1, s["found"][0])
            out.setdefault(cap, {})[name] = {"rows": len(rows), "found": s["found"], "found_pct": round(fnd, 3),
                                             "ghost": s["ghost"], "chains": s["chains"]}
            print(f"{cap} {name}: {len(rows)} rows, found {fnd:.2f} % of {s['found'][0]}; {gh.strip()}", flush=True)
    for name, rs in sets.items():
        print(f"\n==== {name} ({len(rs)} captures, the 60 truth)")
        print(replay_mobs.report(rs, name))
        print("GATE:")
        print(replay_mobs.gate_lines(rs), flush=True)
    if a.json:
        common.Path(a.json).write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
