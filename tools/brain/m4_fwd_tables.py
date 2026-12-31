"""PLAN-motor question 5: m4_fwd_gate.py's gate.json as text tables (no measuring of its own).

    python tools/brain/m4_fwd_tables.py   -> F:\\dev\\maple-corpus\\work\\utility-plan\\m4-amend\\fwd\\tables.txt

1. Per candidate (pieces of G's length, whole recordings, the user's own thirds) and graded G: judged rows, unusual,
   beyond, the AUC and its p, the steady rhythm, pass. 2. Per row: the forwarded bootstrap's distance (p5 / p50 / p95)
   beside the user's own range (p50 / p95 / max) and the share of replicates unusual / beyond. 3. The user's baseline
   (C of m4_fwd_gate). 4. AUCs, device, raw values, extras.
"""
import json
from pathlib import Path

OUT = Path(r"F:\dev\maple-corpus\work\utility-plan\m4-amend\fwd")


def f(x, d=3):
    return "-" if x is None else f"{x:.{d}f}" if isinstance(x, float) else str(x)


def main():
    r = json.loads((OUT / "gate.json").read_text(encoding="utf-8"))
    L = ["1. CANDIDATES UNCHANGED (E5 e: pass = <= 2 unusual, 0 beyond, AUC p >= 0.05)",
         "| candidate | G | length s | judged | unusual | beyond | AUC (p) | rhythm s (p) | pass |", "|" + "---|" * 9]
    for c in r["pieces"]:
        v = c["verdict"]
        L.append(f"| {c['C']} | {c['G']} | {c['len']} | {v['judged']} | {', '.join(v['unusual']) or '-'} | "
                 f"{', '.join(v['beyond']) or '-'} | {f(v['auc'])} ({f(v['auc_p'])}) | {f(v['rhythm'])} "
                 f"({f(v['rhythm_p'])}) | {'PASS' if v['pass'] else 'fail'} |")
    L += ["", "1b. PER ROW, candidates unchanged: distance (p in the range); U unusual, B beyond, nj not judged"]
    names = [k for k in r["pieces"][0]["rows"] if k not in ("rhythm",)]
    for G in ("JJ2-1", "JJ2-2", "JJ2-3"):
        cs = [c for c in r["pieces"] if c["G"] == G]
        L.append(f"G = {G}")
        L.append("| row | " + " | ".join(c["C"] for c in cs) + " |")
        L.append("|" + "---|" * (len(cs) + 1))
        for n in names:
            cells = []
            for c in cs:
                x = c["rows"][n]
                mark = "nj" if not x["judged"] else "B" if x["p"] == 0 else "U" if x["p"] < 0.05 else ""
                cells.append(f"{f(x['value'])} ({f(x['p'], 2)}) {mark}")
            L.append(f"| {n} | " + " | ".join(cells) + " |")
        L.append("")
    L += ["2. BOOTSTRAP (each recording re-sampled in 30 s blocks to G's length; pool = both other thirds)"]
    for k, b in sorted(r["boot"].items()):
        L.append(f"{k}: reps {b['reps']}, blocks {b['nblocks']}, pass B1 {b['pass_B1']}, B2 {b['pass_B2']}, "
                 f"unusual rows a replicate {b['n_unusual_B1']}, beyond {b['n_beyond_B1']}")
    L += ["", "| row | " + " | ".join(sorted(r["boot"])) + " |", "|" + "---|" * (len(r["boot"]) + 1)]
    rows = next(iter(r["boot"].values()))["rows"]
    for n in rows:
        cells = []
        for k in sorted(r["boot"]):
            x = r["boot"][k]["rows"][n]
            v, nu = x["value"], x["null"]
            if not v.get("n"):
                cells.append("n0")
                continue
            s = f"{v['p50']} [{v['p5']}-{v['p95']}] vs {nu.get('p50')}/{nu.get('p95')}/{nu.get('max')}"
            if "share_unusual" in x:
                s += f" U{x['share_unusual']}"
            if "share_beyond" in x:
                s += f" B{x['share_beyond']} j{x['judged_share']}"
            cells.append(s)
        L.append(f"| {n} | " + " | ".join(cells) + " |")
    L += ["", "3. THE USER'S BASELINE (a third re-sampled against G, range from the one remaining third)"]
    for k, b in r["baseline"].items():
        L.append(f"{k}: pass {b['pass']} of {b['reps']}, unusual rows {b['n_unusual']}")
    L += ["", "4. AUC (cv_auc, 5 s windows, 5 folds of 30 s blocks)"] + [f"{k}: {v}" for k, v in r["auc_user"].items()]
    L += ["", "5. DEVICE"] + [f"{k}: {v}" for k, v in r["device"].items()]
    L += ["", "6. RAW VALUES (dithered, seed 0): p50 [p10-p90] n"]
    keys = list(r["raw"])
    L += ["| stat | " + " | ".join(keys) + " |", "|" + "---|" * (len(keys) + 1)]
    for n in r["raw"][keys[0]]:
        L.append(f"| {n} | " + " | ".join(r["raw"][k].get(n, "-") for k in keys) + " |")
    L += ["", "7. EXTRAS (not gated)", "| stat | " + " | ".join(keys) + " |", "|" + "---|" * (len(keys) + 1)]
    for n in r["extras"][keys[0]]:
        L.append(f"| {n} | " + " | ".join(r["extras"][k].get(n, "-") for k in keys) + " |")
    (OUT / "tables.txt").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
