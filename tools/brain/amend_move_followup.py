"""Amendment, follow-up to Q2: (1) after a travel jump (no attack press in its flight, no cast in the 1 s before its
press): landing -> the next jump press / the next attack press, and chains of travel jumps; (2) the jump-shot cycles on
the key log's clock. Every landing is given twice: measured (the first stand frame, midpoint) and on the key log's
clock = the jump press + the capture's fitted air time (the capture's own press -> take-off offset taken out).
Writes move/followup.json and prints.

    python tools/brain/amend_move_followup.py
"""
import bisect
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from amend_move_lib import C, OUT, q, qs  # noqa: E402

OFF = {"JJ2": 0.013, "M1": 0.038, "M2": 0.033, "M3": 0.038, "REF": 0.080}       # fitted press -> take-off p50
AIR = {"JJ2": 0.564, "M1": 0.571, "M2": 0.570, "M3": 0.570, "REF": 0.569}       # fitted air time p50 (q1)
AIR_REF_NOHASTE = 0.566


def p(v):
    d = q(v)
    return d


def part1(c, J):
    s = c.s
    air = AIR[s]
    sp = [d for d, u in c.pr.get("space", [])]
    sh = [d for d, u in c.pr.get("shift", [])]
    casts = sorted(x["d"] for x in c.press_casts() if x["fi"] is not None)
    real = {j["t"]: j for j in J if j["kind"] == "jump"}
    travel = []
    for j in real.values():
        if j["to"] != c.STAND:
            continue
        k = bisect.bisect_left(sp, j["t"] - 0.25)
        if k < len(sp) and sp[k] <= j["landing"]:
            continue                                   # an attack press in the flight (or its chord)
        k = bisect.bisect_left(casts, j["t"] - 1.0)
        if k < len(casts) and casts[k] < j["t"]:
            continue                                   # a cast in the 1 s before the jump press
        travel.append(j)
    travel.sort(key=lambda j: j["t"])
    a_m, a_k, b_m, b_k = [], [], [], []
    nxt_of = {}
    for j in travel:
        Lm, Lk = j["landing"], j["t"] + air
        k = bisect.bisect_right(sh, j["t"])
        if k < len(sh):
            t = sh[k]
            if t - Lm <= 1.5:
                a_m.append(t - Lm)
                a_k.append(t - Lk)
                nxt_of[j["t"]] = t
        k = bisect.bisect_right(sp, j["landing"])
        if k < len(sp) and sp[k] - Lm <= 1.5:
            b_m.append(sp[k] - Lm)
            b_k.append(sp[k] - Lk)
    # chains: travel jump -> its next jump press (within 1.5 s of landing) is itself a travel jump
    tset = {j["t"] for j in travel}
    chains, cur = [], []
    for j in travel:
        if cur and nxt_of.get(cur[-1]) == j["t"]:
            cur.append(j["t"])
        else:
            if len(cur) >= 3:
                chains.append(cur)
            cur = [j["t"]]
    if len(cur) >= 3:
        chains.append(cur)
    per = [b - a for ch in chains for a, b in zip(ch, ch[1:])]
    R = {"travel_jumps": len(travel),
         "a_next_jump_measured": q(a_m), "a_next_jump_keyclock": q(a_k),
         "a_before_landing_measured": round(float(np.mean(np.array(a_m) < 0)), 3) if a_m else None,
         "a_before_landing_keyclock": round(float(np.mean(np.array(a_k) < 0)), 3) if a_k else None,
         "b_next_attack_measured": q(b_m), "b_next_attack_keyclock": q(b_k),
         "b_before_landing_keyclock": round(float(np.mean(np.array(b_k) < 0)), 3) if b_k else None,
         "c_chains": len(chains), "c_chain_lengths": q([len(x) for x in chains], 0), "c_period": q(per),
         "own_cycle_fit": round(OFF[s] + air, 3)}
    print(f"\n== {s}: travel jumps {len(travel)} (offset {OFF[s]}, air {air})")
    print(f"  (a) landing -> next jump press  measured {qs(R['a_next_jump_measured'])}; before landing {R['a_before_landing_measured']}")
    print(f"      key clock                    {qs(R['a_next_jump_keyclock'])}; before landing {R['a_before_landing_keyclock']}")
    print(f"  (b) landing -> next attack press measured {qs(R['b_next_attack_measured'])}")
    print(f"      key clock                    {qs(R['b_next_attack_keyclock'])}; before landing {R['b_before_landing_keyclock']}")
    print(f"  (c) chains >= 3: {len(chains)} (lengths {qs(R['c_chain_lengths'])}); period {qs(R['c_period'])}; "
          f"press->take-off + air {R['own_cycle_fit']}")
    return R


def part2(c, J, sel, air):
    sh = [d for d, u in c.pr.get("shift", [])]
    jmap = {j["t"]: j for j in J}

    def jump_of(t):
        k = bisect.bisect_left(sh, t - 0.25)
        best = None
        while k < len(sh) and sh[k] <= t + 0.25:
            if best is None or abs(sh[k] - t) < abs(best - t):
                best = sh[k]
            k += 1
        return best

    casts = []
    for x in c.press_casts():
        if x["fi"] is None or not sel(x["d"]):
            continue
        jd = jump_of(x["d"])
        casts.append(dict(d=x["d"], j=jmap.get(jd) if jd is not None else None, S=c.swing(x["d"])))
    rows = []
    for a, b in zip(casts, casts[1:]):
        if b["d"] - a["d"] >= 1.0:
            continue
        ja, jb = a["j"], b["j"]
        if not (ja and jb and ja["kind"] == "jump" and jb["kind"] == "jump" and ja["t"] != jb["t"] and ja["to"] == c.STAND):
            continue
        L = ja["t"] + air
        E = a["d"] + a["S"]
        rows.append(dict(land_to_jp=jb["t"] - L, L_minus_E=L - E, jp_minus_later=jb["t"] - max(L, E),
                         land_later=L >= E))
    n = len(rows)
    R = {"cycles": n, "land_to_jp_keyclock": q([r["land_to_jp"] for r in rows]),
         "landing_later_n": sum(r["land_later"] for r in rows), "swing_end_later_n": sum(not r["land_later"] for r in rows),
         "landing_minus_swing_end": q([r["L_minus_E"] for r in rows]),
         "jp_minus_later": q([r["jp_minus_later"] for r in rows])}
    return R


def main():
    out = {"part1": {}, "part2": {}}
    for s in ("JJ2", "M1", "M2", "M3", "REF"):
        c = C(s)
        J = c.jumps()
        out["part1"][s] = part1(c, J)
        states = [("all", lambda t: True, AIR[s])]
        if s == "REF":
            states = [("Booster", lambda t, c=c: c.up("booster", t), AIR[s]),
                      ("none", lambda t, c=c: not c.up("booster", t), AIR_REF_NOHASTE)]
        for tag, sel, air in states:
            R = part2(c, J, sel, air)
            out["part2"][f"{s}-{tag}"] = R
            print(f"  [cycles {s}-{tag}] n {R['cycles']}: landing(key clock) -> next jump press {qs(R['land_to_jp_keyclock'])}")
            print(f"     landing later than the swing end {R['landing_later_n']}, swing end later {R['swing_end_later_n']}; "
                  f"landing minus swing end {qs(R['landing_minus_swing_end'])}")
            print(f"     next jump press minus the later {qs(R['jp_minus_later'])}")
    (OUT / "followup.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main()
