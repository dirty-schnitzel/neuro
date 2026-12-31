"""PLAN-utility step 2a: backshot_measure.py's rows on the user's five stays of 2026-12-12 (the move's graded
stretch), into NEW files - backshot.json and its summaries stay as they were.

    python tools/brain/backshot_today.py [--no-amend]
    -> F:/dev/maple-corpus/work/utility-plan/step2a/<cap_K>.json (measurement 7, amend_shot.run unchanged: R 330,
       8 MP a cast, attackSpeed 5, no Booster), today.json (every cast's row), today_summary.json (the numbers)

Definitions: backshot_measure.py's (a backward flight = along <= -T, T = 0.25 x us.hop_px, no HP fall = no
knockback); "keys rule" = its keys class KB (B down at the jump key-down, A pressed after B; style_fit.cut's
`back_shot` is the same rule with A also before the attack). Walk context: B pressed within 0.3 s before the jump
key-down ("fresh") vs held longer.
"""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import amend_shot  # noqa: E402
import backshot_measure as bm  # noqa: E402
from backshot_measure import OUT, stats  # noqa: E402

CAPS = ["20261212_094755_1#0", "20261212_094818_2#0", "20261212_094825_3#0", "20261212_095133_4#0",
        "20261212_102900_1#0"]


def tag(c):
    return c.replace("#", "_")


def main():
    if "--no-amend" not in sys.argv:
        amend_shot.OUT = OUT
        for c in CAPS:
            amend_shot.CAPS[tag(c)] = (c, 330.0, 8, 5, False)
            amend_shot.run(tag(c))
    bm.name_of = tag                                 # the rows' JSON: step2a/<cap_K>.json
    bm.SHOT = OUT
    for c in CAPS:
        bm.R_OF[tag(c)] = 330.0
    rows = {c: bm.per_capture(c) for c in CAPS}
    (OUT / "today.json").write_text(json.dumps(rows, indent=1, default=str), encoding="utf-8")
    res = {}
    for name, sel in [(c, [c]) for c in CAPS] + [("together", CAPS)]:
        rs = [r for c in sel for r in rows[c]]
        ch = [r for r in rs if "tj" in r]
        bf = [r for r in ch if r.get("back_motion")]
        kb = [r for r in ch if r.get("keys") == "KB"]
        fwd = [r for r in ch if r.get("motion") == "fwd" and not r.get("hp_fall")]
        fresh = [r for r in bf if "B_down" in r["km"] and r["km"]["B_down"] >= -0.3]
        longer = [r for r in bf if "B_down" in r["km"] and r["km"]["B_down"] < -0.3]
        g = {"casts": len(rs), "chorded": len(ch), "back_flight": len(bf), "keys_rule": len(kb),
             "both": sum(1 for r in kb if r.get("back_motion")),
             "keys_rule_by_motion": dict(collections.Counter(
                 (r.get("motion") or "?") + ("/knock" if r.get("hp_fall") else "") for r in kb)),
             "back_flight_by_keys": dict(collections.Counter(r.get("keys") for r in bf)),
             "kind7_of_back": dict(collections.Counter(r["kind7"] for r in bf)),
             "cut_of_back": dict(collections.Counter((r.get("cut") or {}).get("kind") for r in bf)),
             "cut_of_keys_rule": dict(collections.Counter((r.get("cut") or {}).get("kind") for r in kb)),
             "side_A_of_back": dict(collections.Counter(r["km"]["A_key"] for r in bf)),
             "hop_back": stats([-r["along"] for r in bf], 1),
             "hop_fwd": stats([r["along"] for r in fwd], 1), "fwd_n": len(fwd),
             "fresh_le_0.3": len(fresh), "longer": len(longer), "no_B_at_jump": len(bf) - len(fresh) - len(longer),
             "hop_fresh": stats([-r["along"] for r in fresh], 1), "hop_longer": stats([-r["along"] for r in longer], 1),
             "B_down": stats([r["km"]["B_down"] for r in bf if "B_down" in r["km"]]),
             "A_down": stats([r["km"]["A_down"] for r in bf]),
             "A_before_jump": sum(1 for r in bf if r["km"]["A_down"] < 0),
             "keys_rule_A_down_by_motion": {m: stats([r["km"]["A_down"] for r in kb if r.get("motion") == m])
                                            for m in ("back", "place", "fwd")},
             "other_chorded": dict(collections.Counter(f"{r.get('keys')}/{r.get('motion')}" for r in ch
                                                       if not r.get("back_motion")))}
        res[name] = g
        print(f"\n== {name}\n" + "\n".join(f"  {k}: {v}" for k, v in g.items()))
    (OUT / "today_summary.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
