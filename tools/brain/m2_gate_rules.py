"""PLAN-motor step M2: candidate RULES for the likeness gate, held against m2_gate.py's cases (the user's own
stretches in the bot's place, today's KeyDriver, the degraded user streams) - no Motor stream is read.

    python tools/brain/m2_gate_rules.py

A rule: a case passes when at most K judged hand rows have p < alpha (p = the share of the user's own range at or
above the candidate's distance) and the classifier's AUC has p >= auc_alpha. Printed: the share of cases that pass,
per kind of case. Reads F:\\dev\\maple-corpus\\work\\motor\\m2\\gate\\cases.json.
"""
from __future__ import annotations

import collections
import json
from pathlib import Path

CASES = Path(r"F:\dev\maple-corpus\work\motor\m2\gate\cases.json")
GRADED = ("REF3", "REF6", "JJ2-2", "M2")
NOT_HAND = ("auc", "rhythm", "rhythm_with_G", "blind")


def main():
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    print("row names beside the hand's:", sorted(k for k in cases[0]["rows"] if "." not in k),
          "| other keys:", [k for k in cases[0] if k != "rows"])
    by = collections.defaultdict(list)
    for c in cases:
        hand = [r["p"] for n, r in c["rows"].items() if n not in NOT_HAND and r.get("judged") and r.get("p") is not None]
        auc = (c["rows"].get("auc") or c.get("auc") or {}).get("p")
        rec = {"hand": hand, "auc": auc, "C": c["C"], "G": c["G"]}
        by[c["kind"]].append(rec)
        if c["kind"] == "user" and c.get("marked"):
            by["user, G graded and C fitted"].append(rec)
        if c["kind"] == "keydriver_together" and c["G"] in GRADED:
            by["keydriver_together, graded"].append(rec)
    kinds = ["user", "user, G graded and C fitted", "keydriver_together", "keydriver_together, graded", "keydriver_s1",
             "D1", "D2", "D3", "D4", "D5x1.10", "D5x1.25", "D5x1.50", "D6"]
    rules = [(a, k, au) for a in (0.05, 0.01) for k in (0, 1, 2, 3) for au in (0.0, 0.05, 0.01)]
    print("\nshare of cases that PASS; rule = at most K hand rows with p < alpha, and the AUC's p >= auc_alpha")
    print("| alpha | K | auc_alpha | " + " | ".join(f"{k} ({len(by[k])})" for k in kinds) + " |")
    print("|---|---|---|" + "---|" * len(kinds))
    for a, k, au in rules:
        cells = []
        for kind in kinds:
            ok = [sum(p < a for p in r["hand"]) <= k and (au == 0.0 or r["auc"] is None or r["auc"] >= au) for r in by[kind]]
            cells.append(f"{sum(ok)}")
        print(f"| {a} | {k} | {au or '-'} | " + " | ".join(cells) + " |")
    print("\nthe user cases that fail (alpha 0.05, K 2, auc 0.01):")
    for r in by["user"]:
        n = sum(p < 0.05 for p in r["hand"])
        if n > 2 or (r["auc"] is not None and r["auc"] < 0.01):
            print(f"  {r['C']} in the bot's place against {r['G']}: {n} rows, AUC p {r['auc']}")
    print("\nthe KeyDriver, seeds together, per stretch: rows p < 0.05 / p < 0.01 / AUC p")
    for r in by["keydriver_together"]:
        print(f"  {r['G']}: {sum(p < 0.05 for p in r['hand'])} / {sum(p < 0.01 for p in r['hand'])} of {len(r['hand'])} / {r['auc']}")


if __name__ == "__main__":
    main()
