"""CASE BY CASE: could we have got away at the moment of the choice, and the rule BACK OFF counted on every shot of the hunt; the sheet of 16 air hits.

    python tools/brain/cf_live_case.py          -> careful/live/case.txt
    python tools/brain/cf_live_case.py sheet    -> careful/live/sheet_air16.png

ROOM on a side     from our x at the choice: the floor goes on 110 px or more, and no living body (any, dying ones out) lies within 0..150 px of us on it with the mob walked on 0.6 s
BACK OFF (the rule) at a choice whose chosen shot has a touch priced, or lands within 30 px of a living body the count takes for dead: go to a side with room instead (0.7 s of walk = 114 px), then shoot
"""
import collections
import sys

import cf_live_choice as C
import cf_live_close as CL
import cf_live_hits as H
import cf_live_lib as V
import cf_live_policy as PO
import cf_live_table as T
import numpy as np

import cf_bot_shots as SH

B = V.B
OUT = []


def pr(*a):
    print(*a, flush=True)
    OUT.append(" ".join(str(v) for v in a))


def room(z, t, need=110.0, clear=150.0):
    i = z.at(t)
    x = z.x[i]
    k = next((q for q in range(i, max(0, i - 60), -1) if z.pl[q] == "s"), i)
    f, y = int(z.fl[k]), z.y[k]
    f2 = T.JOIN.get(f, f)
    e = [z.ends(g) for g in z.lines if z.rep[g] == g and T.JOIN.get(g, g) == f2]
    lo, hi = (min(a for a, _ in e), max(b for _, b in e)) if e else (x, x)
    r = {}
    for s in (-1, 1):
        end = (hi - x) if s > 0 else (x - lo)
        body = min(((m[2] + (m[6] or 0) * 0.6 - x) * s - m[4] for m in z.mobs[i] if m[5] in B.LIVE and abs(m[3] - y) < 60 and (m[2] - x) * s >= 0), default=999.0)
        r[s] = (round(end), round(body))
    ok = [s for s in (-1, 1) if r[s][0] >= need and r[s][1] >= clear]
    return ok, r


def main():
    z, Q = SH.shots("SW")
    for q in Q:
        q["hm"] = None
        if q["hit"]:
            h = next(h for h in z.hits if h["t"] == q["ht"])
            q["h"] = h
            j = z.at(h["t"])
            q["hm"] = next((m for i in range(j, max(0, j - 12), -1) for m in z.mobs[i] if m[0] == h["mob"]), None)
    C.attach(z, Q)
    R = [q for q in Q if q.get("o")]
    for q in R:
        w = dict(t=q["tdec"], o=[q["o"]])
        PO.bodies(z, w)
        q["ok"], q["rm"] = room(z, q["tdec"])
        q["near0"] = min(q["rm"][1][1], q["rm"][-1][1])
    grp = lambda q: "priced" if (q["o"]["touch"] or 0) >= 1 else "'dead' body" if q["o"]["dead"] else "clear"  # noqa: E731
    pr("shots by what lay at x_end at the choice: n, hits, with room to back off on a side: n, hits; EXP rate of the shot")
    for g in ("priced", "'dead' body", "clear"):
        v = [q for q in R if grp(q) == g]
        w = [q for q in v if q["ok"]]
        pr(f"  {g:12} {len(v):4} hits {sum(q['hit'] for q in v):3} = {sum(q['hit'] for q in v) / len(v):4.0%} | room {len(w):4} hits {sum(q['hit'] for q in w):3} | none {len(v) - len(w):4} hits {sum(q['hit'] for q in v) - sum(q['hit'] for q in w):3}"
           f" | a touch-free shot on offer {sum(any('shot' in p['name'] and not p.get('touch') for p in q['opts']) for q in v if q['hit'])} of the hits, a step / cross {sum(any(p['name'].split()[0] in ('step', 'cross') and not p.get('touch') for p in q['opts']) for q in v if q['hit'])}")
    pr("\nhits: n, group, why, the options, room (floor left, nearest body) left / right")
    for q in R:
        if q["hit"]:
            pr(f"  #{q['h']['n']:2} {q['h']['eye']} {grp(q):12} {str(q['why']):7} {q['o']['name']:26} {'turn' if q['o'].get('turn') else '    '} p {q['o']['p']:.2f} room {q['ok']} L {q['rm'][-1]} R {q['rm'][1]}")
    # turning by an in-place shot that travels; the choice right after a step
    st = [r["t"] for r in z.R for c in r["ch"] or [] if (c.get("chosen") or "").startswith(("step", "cross"))]
    pr("\nsteps / crossings chosen", len(st), f"= {len(st) / z.play_h / 60:.1f} a minute")
    v = [q for q in R if any(0 < q["tdec"] - t < 1.2 for t in st)]
    pr("shots chosen within 1.2 s after a step:", len(v), "hits", sum(q["hit"] for q in v), [q["h"]["n"] for q in v if q["hit"]], "; their options without a touch:", sum(any(not p.get("touch") and p["name"] != "linger" for p in q["opts"]) for q in v if q["hit"]),
       "; one option only", sum(len(q["opts"]) == 1 for q in v), "hits", sum(q["hit"] for q in v if len(q["opts"]) == 1))
    v = [q for q in R if len(q["opts"]) == 1]
    pr("shots with one option only:", len(v), "hits", sum(q["hit"] for q in v), "touch priced", sum((q["o"]["touch"] or 0) > 0 for q in v))
    pr("\nlandings (real) of travelling shots under 30 px of ANY living body, dying later or not")
    for s in ("SW", "CF", "K3"):
        zz, QQ = SH.shots(s)
        G = [q for q in QQ if q["go"]]
        a = [q for q in G if q["ga"] < 30]
        d = [q for q in a if q["g"] >= 30]
        pr(f"  {s}: {len(a)} of {len(G)} = {len(a) / len(G):.0%}; of a body that dies of it {len(d)} = {len(d) / len(G):.0%}, hits {sum(q['hit'] for q in d)}")
    pr("\nhits by how we came close (cf_live_close's episode), an hour; hits outside an episode: -")
    c = {}
    for s in ("SW", "CF", "K3"):
        zz = T.load(s)
        E, _, _ = CL.episodes(zz)
        k = collections.Counter()
        for h in zz.hits:
            e = next(((i, j) for i, j, _ in E if zz.T[i] - 0.1 <= h["t"] <= zz.T[j] + 0.2), None)
            k[str(zz.lab[e[0]]) if e else "-"] += 1
        c[s] = {a: b / zz.play_h for a, b in k.items()}
    for k in sorted({k for q in c.values() for k in q}, key=lambda k: -c["SW"].get(k, 0)):
        pr(f"  {k:22}" + "".join(f"{c[s].get(k, 0):8.1f}" for s in c))
    (V.LIVE_DIR / "case.txt").write_text("\n".join(OUT), encoding="utf-8")
    return z, R


def sheet(pick=(1, 8, 13, 19, 24, 32, 35, 37, 42, 46, 55, 59, 61, 67, 69, 71)):
    import cv2
    z, R = main()
    H.clock(z)
    cells = []
    for n in pick:
        q = next(q for q in R if q["hit"] and q["h"]["n"] == n)
        h = q["h"]
        i = z.at(q["t0"])
        cy = z.y[i]
        cx = (z.x[i] + q["xr"]) / 2
        row = np.hstack([H.pic(z, t, cx, cy, h["mob"], q["o"]["x_end"], W=310, HH=216, txt=f"{nm} {t - h['t']:+.2f} s") for nm, t in (("choice", q["tdec"]), ("take-off", q["t0"]), ("hit", h["t"] + 0.12))])
        bar = np.zeros((34, row.shape[1], 3), np.uint8)
        g = {"priced": "touch PRICED and taken", "blows": "NOT FLAGGED: counted dead, or foretold to walk on", "moved": "the MOB MOVED", "ours": "WE landed elsewhere", "unseen": "mob not in the list", "both": "both"}.get(q["why"], str(q["why"]))
        cv2.putText(bar, f"#{n} t {h['t']:.1f} {V.KIND[h['ekind']]}: {q['o']['name']}{' (turning)' if q['o'].get('turn') else ''}, p {q['o']['p']:.2f}", (4, 13), 0, 0.45, (0, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(bar, f"{g}; room to back off: {'yes' if q['ok'] else 'no'}; green = where it meant to end", (4, 29), 0, 0.42, (255, 255, 255), 1, cv2.LINE_AA)
        cells.append(np.vstack([bar, row]))
    half = (len(cells) + 1) // 2
    cv2.imwrite(str(V.LIVE_DIR / "sheet_air16.png"), np.hstack([np.vstack(cells[:half]), np.full((cells[0].shape[0] * half, 8, 3), 255, np.uint8), np.vstack(cells[half:])]))


if __name__ == "__main__":
    sheet() if len(sys.argv) > 1 else main()
