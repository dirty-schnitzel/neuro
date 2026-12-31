"""THE BRAIN'S TOUCH COUNT WITH THE MOB WALKED ON: on every travelling jump-shot of the two hunts, at the look the brain chose it, the gap from the brain's own x_end to the nearest survivor
(seen afterwards: not dying within 0.95 s of the key) with the mob where it stood (the brain's rule) and walked on at the tracker's speed for `lead` s; against the real landing.

    python tools/brain/cf_bot_walked.py        (prints; needs cf_bot_dump.py's files)
"""
import cf_bot_lib as B
import cf_bot_shots as SH

for s in ("L1", "HH"):
    z, Q = SH.shots(s)
    G = [q for q in Q if q["go"] and q.get("x_end") is not None]
    print(s, "travelling shots with a record", len(G), "real gap under 30:", sum(q["g"] < 30 for q in G), "hits", sum(q["hit"] for q in G))
    for doomed in (False, True):
        for lead in (0.0, 0.5, 0.8, 1.0):
            for pad in (0, 20):
                n = tp = h = 0
                for q in G:
                    j = z.at(q["tdec"])
                    gap = 999.0
                    for m in z.mobs[j]:
                        if m[5] not in B.LIVE or abs(m[3] - z.y[z.at(q["t0"])]) > 40:
                            continue
                        if not doomed and z.die.get(m[0], 1e9) <= q["t"] + 0.95:
                            continue
                        gap = min(gap, max(0.0, abs(m[2] + m[6] * lead - q["x_end"]) - m[4]))
                    f = gap <= pad
                    n, tp, h = n + f, tp + (f and (q["ga"] if doomed else q["g"]) < 30), h + (f and q["hit"])
                print(f"   {'every living body' if doomed else 'survivors only   '} walked on {lead} s, margin {pad:2}: flags {n:3} ({n / len(G):4.0%}), of them really landed under 30 px {tp:3}, hits among them {h}")
