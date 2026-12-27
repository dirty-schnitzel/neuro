"""THE SAME SITUATION, THE BOT AND THE USER: every cast by the gap to the nearest body that will survive it, what kind of shot was made there, and how it ended.

    python tools/brain/cf_live_near.py        -> careful/live/near.txt

gap       at the cast's key (a jump-shot: at its take-off): |x| to the nearest living mob on our height (+-40 px) not dying within 0.95 s of the key, less its half body; ahead = the shot's side
turn      the shot's side is not the side of the cast before, under 3 s earlier
again     the same mob as the hit before it, within 2.5 s
"""
import collections

import cf_live_lib as V
import cf_live_table as T
import numpy as np

import cf_bot_shots as SH

B = V.B
OUT = []


def pr(*a):
    print(*a, flush=True)
    OUT.append(" ".join(str(v) for v in a))


def main():
    R = {}
    for s in ("SW", "CF", "K3"):
        z, Q = SH.shots(s)
        byt = {q["t"]: q for q in Q}
        prev = None
        out = []
        for c in z.casts:
            q = byt.get(c["t"])
            if q is None and c["kind"] != "ground":
                prev = c
                continue
            i = z.at(q["t0"] if q else c["t"])
            x, y = z.x[i], z.y[i]
            g = {1: 999.0, -1: 999.0}
            for m in z.mobs[i]:
                if m[5] in B.LIVE and abs(m[3] - y) < 40 and not z.die.get(m[0], 1e9) <= c["t"] + 0.95:
                    s_ = 1 if m[2] >= x else -1
                    g[s_] = min(g[s_], max(0.0, abs(m[2] - x) - m[4]))
            kind = "ground" if q is None else "travel" if q["go"] else "place"
            hit = q["hit"] if q else any(c["t"] <= h["t"] <= c["t"] + 0.7 and h["eye"] in "GW" for h in z.hits)
            out.append(dict(kind=kind, ahead=g[c["side"]], behind=g[-c["side"]], hit=bool(hit), turn=bool(prev and c["t"] - prev["t"] < 3 and prev["side"] != c["side"]), toward=q and np.sign(q["v"]) == c["side"], t=c["t"], land=q["g"] if q else None))
            prev = c
        R[s] = (z, out)
    for nm, f in (("the nearest on either side", lambda q: min(q["ahead"], q["behind"])), ("ahead", lambda q: q["ahead"]), ("behind", lambda q: q["behind"])):
        pr(f"\nsurviving body {nm}: share of casts | travel / place / ground | hit a cast")
        for a, b in ((0, 15), (15, 60), (60, 120), (120, 200), (200, 2000)):
            line = f"  {a:4}-{b:<5}"
            for s, (z, out) in R.items():
                v = [q for q in out if a <= f(q) < b]
                k = collections.Counter(q["kind"] for q in v)
                n = max(1, len(v))
                line += f"  {s} {len(v):4} {len(v) / len(out):4.0%} {k['travel'] / n:4.0%}/{k['place'] / n:4.0%}/{k['ground'] / n:4.0%} hit {sum(q['hit'] for q in v):3} {sum(q['hit'] for q in v) / n:4.0%} |"
            pr(line)
    pr("\nturning casts (side changed within 3 s)")
    for s, (z, out) in R.items():
        for t in (True, False):
            v = [q for q in out if q["turn"] == t]
            j = [q for q in v if q["kind"] != "ground"]
            tr = [q for q in j if q["kind"] == "travel"]
            pr(f"  {s} {'turning' if t else 'same side':10} {len(v):4} = {len(v) / z.play_h / 60:4.1f}/min {len(v) / len(out):.0%}; jump-shots {len(j)} travelling {len(tr) / max(1, len(j)):.0%}; hits {sum(q['hit'] for q in j)} = {sum(q['hit'] for q in j) / max(1, len(j)):.1%} a jump-shot, {sum(q['hit'] for q in j) / z.play_h:.0f}/h; "
               f"a survivor within 60 px ahead {sum(q['ahead'] < 60 for q in v) / len(v):.0%}; landing under 30 px {sum((q['land'] if q['land'] is not None else 999) < 30 for q in j) / len(j):.0%}")
    pr("\ntravelling shots TOWARD a survivor ahead, by the gap ahead at the take-off (a hop is 91 px)")
    for a, b in ((0, 30), (30, 60), (60, 90), (90, 120), (120, 160), (160, 260), (260, 2000)):
        line = f"  {a:4}-{b:<5}"
        for s, (z, out) in R.items():
            v = [q for q in out if q["kind"] == "travel" and q["toward"] and a <= q["ahead"] < b]
            w = [q for q in out if q["kind"] != "travel" and a <= q["ahead"] < b]
            line += f"  {s} {len(v):4} of {len(v) + len(w):4} = {len(v) / max(1, len(v) + len(w)):4.0%}, hit {sum(q['hit'] for q in v) / max(1, len(v)):4.0%} |"
        pr(line)
    for s, (z, out) in R.items():
        n = 0
        for a, b in zip(z.hits, z.hits[1:]):
            n += b["t"] - a["t"] <= 2.5 and a["mob"] == b["mob"]
        pr(s, "hits within 2.5 s of the one before by the same mob", n, "of", len(z.hits), "; within 2.5 s by any", sum(h["after"] for h in z.hits))
        w = [len([m for m in q if m[5] in B.LIVE]) for q, p in zip(z.mobs, z.play) if p]
        lv = [sum(m[5] in B.LIVE and abs(m[3] - z.y[i]) < 60 for m in z.mobs[i]) for i in range(0, len(z.T), 10) if z.play[i]]
        pr(f"   living mobs in the list p50 {np.median(w):.0f} mean {np.mean(w):.2f}; on our height mean {np.mean(lv):.2f}")
    (V.LIVE_DIR / "near.txt").write_text("\n".join(OUT), encoding="utf-8")


if __name__ == "__main__":
    main()
