"""Plans' amendment, THE HANDS: the one-level-down numbers behind amend_hands.py's differences (keys only).

    python tools/brain/amend_hands_ctx.py      -> prints, and writes ctx.json beside amend_hands.py's outputs
"""
import collections
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from keys_anatomy import load_keys, presses, stay_dir  # noqa: E402
import amend_hands as H  # noqa: E402


def segs():
    buffs = json.loads((H.OUT / "buffs.json").read_text(encoding="utf-8"))
    out = {}
    for name in ("JJ2", "M1", "M2", "M3", "REF"):
        cap = H.CAPS[name]
        d, stay = stay_dir(cap)
        t0, t1 = stay["t"]
        keys = [e for e in load_keys(d) if e["key"] not in ("f7", "f8") and t0 <= e["t"] <= t1]
        pr = {k: [tuple(x) for x in v] for k, v in presses(keys).items()}
        if name == "JJ2":
            sfn = H.swing_fn(cap, "JJ2", [])
        else:
            c2 = sorted(x[0] for x in buffs[cap]["2"]["casts"] if x[1] >= 25 and x[2])
            c2 = [t for i, t in enumerate(c2) if i == 0 or t - c2[i - 1] > 2]
            sfn = H.swing_fn(cap, "REF" if name == "REF" else "M", c2)
        iv = [(t0, H.REST[0]), (H.REST[1], t1 + 1e-6)] if name == "REF" else [(t0, t1 + 1e-6)]
        out[name] = H.Seg(name, cap, H.ROLE_A, pr, keys, iv, sfn)
    return out


def main():
    S = segs()
    res = {}
    for n, s in S.items():
        A = s.by_role("attack")
        J = s.by_role("jump")
        r = {}
        # attack gaps against the swing
        g, rel, boost = [], [], []
        for (a0, _, _), (a1, _, _) in zip(A, A[1:]):
            if s.same(a0, a1) and a1 - a0 < 3:
                g.append(a1 - a0)
                rel.append((a1 - a0) / s.swing(a0))
                boost.append(s.swing(a0))
        g, rel = np.asarray(g), np.asarray(rel)
        h, e = np.histogram(rel, bins=np.arange(0.9, 2.01, 0.1))
        r["gap_rel_mode_bin"] = float(e[int(np.argmax(h))])
        r["gap_rel_in_1.0_1.6"] = [int(((rel >= 1.0) & (rel < 1.6)).sum()), len(rel)]
        r["gap_rel_p50_in_band"] = float(np.median(rel[(rel >= 1.0) & (rel < 1.6)]))
        r["gap_rel_ge_1.6"] = [int((rel >= 1.6).sum()), len(rel)]
        r["gap_lt_0.3"] = [int((g < 0.3).sum()), len(g), float(np.median(g[g < 0.3])) if (g < 0.3).any() else None]
        r["gap_0.9_1.1"] = [int(((g >= 0.9) & (g < 1.1)).sum()), len(g)]
        r["swing_share_boosted"] = float(np.mean(np.asarray(boost) < max(boost) - 1e-9)) if boost else None
        # band median by attack speed (boosted or not) in the captures that have both
        for sw in sorted(set(boost)):
            m = (np.asarray(boost) == sw) & (rel >= 1.0) & (rel < 1.6)
            r[f"gap_in_band_at_swing_{sw}"] = [int(m.sum()), float(np.median(g[m])) if m.any() else None]
        # long attack holds
        ho = [b - a for a, b, _ in A if b is not None]
        r["attack_hold_ge_0.5"] = [int(sum(x >= 0.5 for x in ho)), len(ho)]
        r["attack_hold_ge_0.5_sum_s"] = round(float(sum(x for x in ho if x >= 0.5)), 1)
        # jumps without a shot, by what is held
        jd = [a for a, _, _ in J]
        ad = np.asarray([a for a, _, _ in A])
        cat = collections.Counter()
        for a, b, _ in J:
            shot = ad.size and np.abs(ad - a).min() <= 0.25
            h_ = s.held_roles(a)
            c = "updown" if "updown" in h_ else "walk" if "walk" in h_ else "none"
            cat[(c, bool(shot))] += 1
        r["jump_by_held_and_shot"] = {f"{c}|{'shot' if sh else 'noshot'}": v for (c, sh), v in sorted(cat.items())}
        # jumps in a row with nothing else: jump runs (gaps < 1.2 s) with no attack inside
        res[n] = r
        print(n, json.dumps(r))
    # REF hold drift by part
    raw = json.loads((H.OUT / "raw.json").read_text(encoding="utf-8"))
    drift = {}
    for st in ("hold.attack", "hold.jump", "hold.loot", "chord.offset", "loot.burst_gap", "atk.gap", "hold.walk"):
        drift[st] = [round(float(np.median(raw[f"P{i}"][st][1])), 3) for i in range(1, 9)]
        print("REF parts", st, drift[st])
    res["REF_part_medians"] = drift
    (H.OUT / "ctx.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
