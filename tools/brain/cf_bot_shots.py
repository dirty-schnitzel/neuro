"""THE BOT'S TRAVELLING JUMP-SHOTS: how near a surviving mob they land, by forecast and in fact, the hits by gap, and what the brain had priced (its own record), beside the user's
on the same maps by the same rule (cf_spot_shot.py's gap).

    python tools/brain/cf_bot_shots.py        -> careful/bot/shots.json, shots.txt

TRAVELLING  a cast in a flight from a floor back to it (a flight a hit cut short counts by where it was going), its sideways speed over the first 0.27 s at least 0.35 of a full jump's
            (so a hit in the air does not make it "in place"). Flights that began on one floor and end on another are left out (they are ways down / up).
SURVIVING   not dying within 0.95 s of this cast's key (a mob this cast or an earlier one kills is out: seen afterwards, on every side alike)
d           the FORECAST gap (cf_spot_shot.py): take-off + 91 px (Neuralz 84: 0.56 s of its walk) the way we fly, the mob walked on 0.56 s at its speed of the take-off, less its half body; same height +-40 px
g           the REAL gap at the landing look (a hit in the flight: at the contact)
hit         a contact 0.1 s after the take-off .. 0.3 s after the landing
WHY (g < 30, bot only)   the brain's record of the look the shot was chosen on: x_end = where it thought the shot ends, touch = the bodies it priced there (gap <= 20 px to a survivor)
  seen       touch >= 1 and the shot taken all the same (its other options' best is printed)
  no option  the choice's record was not found
  blows      touch 0, but the mob at the landing was within 20 px of x_end at the choice: the brain took it for dead by the stars in flight + this one
  moved      it stood over 20 px from x_end then; with the mob's real landing place and our planned one the gap is < 30, with the mob where it stood and our real landing it is not
  landed     the other way round: our landing was elsewhere than planned
  both       each alone is enough, or only the two together
  unknown    the mob was not in the brain's list then (new, unseen, hidden)
"""
import bisect
import collections
import json

import cf_bot_eye as E
import cf_bot_lib as B
import numpy as np

AIR = 0.56
BINS = [(0, 1, "0"), (1, 30, "1-30"), (30, 60, "30-60"), (60, 100, "60-100"), (100, 1e9, "100+ / none")]
OUT = []


def pr(*a):
    print(*a)
    OUT.append(" ".join(str(v) for v in a))


def deaths(z):
    """{mob id: the first look it is dying in}; a mob gone for good without it is taken as alive"""
    d = {}
    for i, q in enumerate(z.mobs):
        for m in q:
            if m[5] == "dying" and m[0] not in d:
                d[m[0]] = float(z.T[i])
    return d


def chosen(z, c):
    """the look on which the brain took this cast (its last record with a shot's act not later than the key), (row, option)"""
    if not hasattr(z, "acts_"):
        z.acts_ = [(r["t"], k) for k, r in enumerate(z.R) if r["acts"] and any(a.get("act") in ("jump_shot", "back_shot") for a in r["acts"]) and r["ch"]]
    k = bisect.bisect_right(z.acts_, (c["t"] + 0.02, 1 << 30)) - 1
    if k < 0 or c["t"] - z.acts_[k][0] > 1.0:
        return None, None, None
    r = z.R[z.acts_[k][1]]
    ch = [q for q in r["ch"] if q.get("goal") == "combat"]
    if not ch:
        return None, None, None
    o = next((q for q in r["opts"] or [] if q["name"] == ch[-1]["chosen"]), None)
    return r, o, z.acts_[k][1]


def shots(s):
    z = E.load(s)
    die = deaths(z)
    z.die = die
    hop, v0 = B.HOP[s], B.HOP[s] / AIR
    out = []
    for c in z.casts:
        if c["f"] is None:
            continue
        f = z.F[c["f"]]
        i, j = f["i0"], f["i1"]
        if f["rope"] or not z.play[i] or f["a"] < 0:
            continue
        mine = [h for h in z.hits if h["eye"] in ("JM", "JP", "O", "T")]
        cut = next((h for h in mine if f["t0"] - 0.03 <= h["t"] <= f["t1"] + 0.02), None)
        if f["a"] != f["b"] and not (cut and cut["eye"] in ("JM", "JP", "O")):
            continue
        k = z.at(f["t0"] + 0.27)
        v = (z.x[k] - z.x[i]) / max(z.T[k] - z.T[i], 1e-3)
        go = abs(v) >= 0.35 * v0
        t1 = f["t1"] if cut is None else cut["t"]
        if t1 - f["t0"] > 0.75:
            t1 = f["t0"] + 0.60
        jl = z.at(t1)
        hit = next((h for h in mine if f["t0"] - 0.03 <= h["t"] <= t1 + 0.42 and not h.get("used")), None)
        if hit:
            hit["used"] = True
        alive = lambda m: m[5] in ("live", "hit", "tentative") and not die.get(m[0], 1e9) <= c["t"] + 0.95  # noqa: E731
        x0, yf = float(z.x[i]), float(z.y[i])
        xl = x0 + (np.sign(v) * hop if go else 0.0)
        near = [(max(0.0, abs(m[2] + (m[6] or 0) * AIR - xl) - m[4]), m) for m in z.mobs[i] if alive(m) and abs(m[3] - yf) < 40]
        d = min(near, key=lambda q: q[0], default=(999.0, None))
        real = [(max(0.0, abs(m[2] - z.x[jl]) - m[4]), m) for m in z.mobs[jl] if alive(m) and abs(m[3] - yf) < 60]
        g = min(real, key=lambda q: q[0], default=(999.0, None))
        still = min([(max(0.0, abs(m[2] - z.x[jl]) - m[4]), m) for m in z.mobs[jl] if m[5] in ("live", "hit", "tentative") and abs(m[3] - yf) < 60], key=lambda q: q[0], default=(999.0, None))
        q = dict(s=s, ga=float(still[0]), gam=still[1], gdie=None if still[1] is None or still[1][0] not in die else die[still[1][0]] - t1, t=c["t"], t0=f["t0"], t1=t1, go=bool(go), v=float(v), x0=x0, xl=xl, xr=float(z.x[jl]), d=float(d[0]), g=float(g[0]), gm=g[1], dm=d[1], hit=hit is not None, eye=hit["eye"] if hit else None, ht=hit["t"] if hit else None,
                 asked=c["asked"], side=c["side"], back=bool(go and np.sign(v) != c["side"]), n=len(near), floor=f["a"], blk=int(c["t"] // 60))
        if z.bot and go:
            r, o, _ = chosen(z, c)
            if o is not None:
                q.update(name=o["name"], x_end=o.get("x_end"), touch=o.get("touch"), u=o.get("u"), p=o.get("p"), tdec=r["t"], alts=[(p["name"], p.get("touch"), round(p["p"], 2), p.get("gain"), p.get("secs")) for p in r["opts"]])
                if g[1] is not None and g[0] < 30 and o.get("x_end") is not None:
                    m0 = next((m for m in r["mobs"] if m[0] == g[1][0]), None)
                    q["why"] = why(q, m0, g[1], o)
                    q["m0"] = m0
        out.append(q)
    return z, out


def why(q, m0, m1, o):
    if (o.get("touch") or 0) >= 1:
        return "seen"
    if m0 is None or not m0[6]:
        return "unknown"
    h = m1[4]
    now = max(0.0, abs(m0[2] - o["x_end"]) - h)
    q["now"] = now
    if now <= 20:
        return "blows"
    moved = max(0.0, abs(m1[2] - o["x_end"]) - h) < 30              # the mob where it came, we where we meant
    landed = max(0.0, abs(m0[2] - q["xr"]) - h) < 30                # the mob where it stood, we where we came down
    return "moved" if moved and not landed else "landed" if landed and not moved else "both"


def price(z):
    """the touch price alone, on the brain's own recorded choices: V = gain - rho x secs, u = V / (rho x tau) + kappa ln habit; the options' habits as they were (MV-4's new habit is not in it)"""
    sh = {}
    for nm, ts, tau, kap in (("4.8 s, tau 4, kappa 0.967 (these hunts)", 4.8, 4.0, 0.967), ("1.376 s, tau 2.947, kappa 0.967", 1.3762, 2.9469, 0.967), ("1.376 s, tau 4", 1.3762, 4.0, 0.967), ("4.8 s, tau 2.947", 4.8, 2.9469, 0.967)):
        tr = tt = al = 0.0
        n = 0
        for t, k in getattr(z, "acts_", []):
            r = z.R[k]
            o = [q for q in r["opts"] or [] if q.get("p")]
            if not o:
                continue
            u = np.array([(q["gain"] + r["rho"] * (4.8 - ts) * (q.get("touch") or 0) - r["rho"] * q["secs"]) / (r["rho"] * tau) + kap * np.log(max(q["habit"], 1e-6)) for q in o])
            p = np.exp(u - u.max())
            p /= p.sum()
            mv = np.array([q["name"].startswith(("moving", "backward")) for q in o])
            to = np.array([(q.get("touch") or 0) >= 1 for q in o])
            shot = np.array(["shot" in q["name"] for q in o])
            tr, tt, al, n = tr + p[mv].sum(), tt + p[mv & to].sum(), al + p[shot & to].sum(), n + 1
        pr(f"   price {nm:42} travelling shots expected {tr:6.1f}, of them onto a priced body {tt:5.1f} = {tt / tr:5.1%}; all shots onto one {al:5.1f} of {n} choices")


def boot(q, blk, n=2000):
    rng = np.random.default_rng(1)
    b = sorted(set(blk))
    by = {k: [v for v, w in zip(q, blk) if w == k] for k in b}
    r = [np.mean([v for k in rng.choice(b, len(b)) for v in by[k]]) for _ in range(n)]
    return np.percentile(r, [5, 95])


def main():
    allq = {}
    for s in ("L1", "K1", "HH", "N5"):
        z, Q = shots(s)
        allq[s] = Q
        G = [q for q in Q if q["go"]]
        P = [q for q in Q if not q["go"]]
        z.G = G
        lo, hi = boot([q["d"] < 30 for q in G], [q["blk"] for q in G])
        pr(f"\n== {s} {B.WHO[s]}: jump-shots on one floor {len(Q)}, travelling {len(G)} ({len(G) / z.play_h:.0f}/h; backward {sum(q['back'] for q in G)}), in place {len(P)}")
        pr(f"   travelling with the FORECAST gap under 30: {sum(q['d'] < 30 for q in G)} of {len(G)} = {np.mean([q['d'] < 30 for q in G]):.1%} [{lo:.0%}, {hi:.0%}] ({sum(q['d'] < 30 for q in G) / z.play_h:.0f}/h); the REAL gap under 30: {sum(q['g'] < 30 for q in G)} = {np.mean([q['g'] < 30 for q in G]):.1%}"
           f"; hits {sum(q['hit'] for q in G)} ({sum(q['hit'] for q in G) / len(G):.1%} a shot)")
        e = [abs(q["xr"] - q["xl"]) for q in G if not q["hit"]]
        pr(f"   our landing against take-off + hop: |error| p50/90/max {np.round(np.percentile(e, [50, 90, 100]))} px")
        for a, b, nm in BINS:
            v, w, p = [q for q in G if a <= q["d"] < b], [q for q in G if a <= q["g"] < b], [q for q in P if a <= q["d"] < b]
            pr(f"   gap {nm:12} forecast: {len(v):4} shots, hits {sum(q['hit'] for q in v):2} ({sum(q['hit'] for q in v) / max(1, len(v)):5.1%}) | real: {len(w):4} shots, hits {sum(q['hit'] for q in w):2} ({sum(q['hit'] for q in w) / max(1, len(w)):5.1%}) | in place, forecast: {len(p):4}, hits {sum(q['hit'] for q in p)}")
        D = [q for q in G if q["ga"] < 30 and q["g"] >= 30]
        pr(f"   landings under 30 px of a body still alive that this or an earlier star kills within 0.95 s of the key (not `surviving`): {len(D)} ({len(D) / len(G):.1%}), hits {sum(q['hit'] for q in D)}; it died after the landing s p10/50/90 {np.round(np.percentile([q['gdie'] for q in D if q['gdie'] is not None] or [0], [10, 50, 90]), 2)}")
        for a, b, nm in BINS:
            w = [q for q in G if a <= q["ga"] < b]
            pr(f"      any living body, real gap {nm:12} {len(w):4} shots, hits {sum(q['hit'] for q in w):2} ({sum(q['hit'] for q in w) / max(1, len(w)):5.1%})")
        pr("   the eye's jump-shot hits with no shot found here:", [(round(h["t"], 1), h["eye"]) for h in z.hits if h["eye"] in ("JM", "JP", "O") and not h.get("used")])
        pr("   hits:", [(round(q["ht"], 1), q["eye"], "d", round(q["d"]), "g", round(q["g"]), "any", round(q["ga"])) for q in G if q["hit"]])
        if z.bot:
            N = [q for q in G if q["g"] < 30]
            c = collections.Counter(q.get("why", "no option") for q in N)
            h = collections.Counter(q.get("why", "no option") for q in N if q["hit"])
            pr(f"   WHY, real gap under 30 ({len(N)}):", {k: f"{v} ({h[k]} hit)" for k, v in c.most_common()})
            N2 = [q for q in G if q["d"] < 30]
            pr(f"   of the {len(N2)} with the FORECAST gap under 30: touch priced {sum((q.get('touch') or 0) >= 1 for q in N2)}, not {sum((q.get('touch') or 0) == 0 and 'touch' in q for q in N2)}, no record {sum('touch' not in q for q in N2)}; hits {sum(q['hit'] for q in N2)}")
            T = [q for q in G if (q.get("touch") or 0) >= 1]
            pr(f"   shots taken with a touch priced: {len(T)}; hits {sum(q['hit'] for q in T)}; real gap under 30 in {sum(q['g'] < 30 for q in T)}; the p it was drawn with p10/50/90 {np.round(np.percentile([q['p'] for q in T] or [0], [10, 50, 90]), 2)}"
               f"; every option had a touch in {sum(all((a[1] or 0) >= 1 for a in q['alts'] if 'shot' in a[0]) for q in T)}; another SHOT without a touch was on offer in {sum(any(a[1] == 0 and ('shot' in a[0] or 'hold' in a[0]) for a in q['alts']) for q in T)}, a step / approach / cross without one in {sum(any(a[1] == 0 and a[0].split()[0] in ('step', 'approach', 'cross') for a in q['alts']) for q in T)}")
            price(z)
            e = [q["xr"] - q["x_end"] for q in G if q.get("x_end") is not None and not q["hit"]]
            pr(f"   our real landing less the brain's x_end: |error| p50/90/max {np.round(np.percentile(np.abs(e), [50, 90, 100]))} px; over 30 px in {np.mean(np.abs(e) > 30):.0%}")
            w = [abs(q["gm"][2] - q["m0"][2]) for q in N if q.get("m0")]
            pr(f"   the near mob moved from the choice to the landing: p50/90/max {np.round(np.percentile(w, [50, 90, 100]))} px; choice -> landing s p50/90 {np.round(np.percentile([q['t1'] - q['tdec'] for q in N if 'tdec' in q], [50, 90]), 2)}")
            pr("   hits' cases:", [(round(q["ht"], 1), q.get("why"), q.get("name"), "touch", q.get("touch"), "x_end", q.get("x_end") and round(q["x_end"]), "landed", round(q["xr"])) for q in G if q["hit"]])
    (B.OUT / "shots.json").write_text(json.dumps(allq, default=lambda q: q.item() if hasattr(q, "item") else str(q)), encoding="utf-8")
    (B.OUT / "shots.txt").write_text("\n".join(OUT), encoding="utf-8")


if __name__ == "__main__":
    main()
