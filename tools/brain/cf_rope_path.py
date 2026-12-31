"""THE ROPE, part A2 with the bot's own way of doing it: the climb played look by look, the rule asked about the stretch in which we can be touched.

    python tools/brain/cf_rope_path.py        -> careful/rope_path.json, rope_path.txt (prints)

path(d, how)  hold when some live mob on the exit's floor will have its body within d px of the rope's x at some time between our feet's passing 52 px
              under the top (the touches' own height) and the exit + 0.30 s - the times from where our feet are NOW, climbing on at 128 px/s; the mob
              'walk' = on at its speed, turning at its floor's end, 'stay' = where it is.
THE CLIMB     from the first frame under 150 px (or the grab): 30 looks a second, a decision acts one look later. Said hold: climb no nearer than the hold
              height, wait there. Under 55 px it goes on whatever is said. At most 12 s of waiting.
JUDGED        on the mobs' real tracks (they do not care what we do): contact = a body over the rope's x (gap <= 0) in the played climb's own stretch;
              `deep` = by 10 px or more. The user's real climbs by the same test: K3 25 (19 touched), CF 11 (6 touched): so a contact is a touch in about 7 of 10.
The grade against the user: at the user's own first stop / the moment (cf_rope_rule), and in the stops / at the go.
"""
import json

import cf_rope_lib as R
import numpy as np

import cf_rope_climbs as RC
import cf_rope_rule as RR

OUT = []
V = 128.0


def pr(*a):
    print(*a)
    OUT.append(" ".join(str(x) for x in a))


def says(w, c, i, u, d, how):
    a, b = max(0.0, (u - 52) / V), u / V + 0.30
    if how == "stay":
        return w.gap(i, c["rx"], c["top"]) <= d
    return min(w.gap(i, c["rx"], c["top"], s=s, how=how) for s in np.r_[np.arange(a, b, 0.1), b]) <= d


def play(w, c, i, u, d, how, hold=80.0, cap=12.0):
    """-> (seconds waited, contact gap, exit time)"""
    n, waited, say, g, texit = len(w.T), 0.0, False, 999.0, None
    while i < n - 2:
        if texit is None and u <= 0:
            texit = float(w.T[i])
        if texit is not None and w.T[i] - texit > 0.30:
            break
        if u <= 52:
            g = min(g, w.gap(i, c["rx"], c["top"]))
        dt = float(w.T[i + 2] - w.T[i])
        nxt = d is not None and u > 55 and waited < cap and says(w, c, i, u, d, how)
        if say and 55 < u <= hold:
            waited += dt
        elif u > 0:
            u -= V * dt
        say = nxt
        i += 2
    return waited, g, texit


def main():
    res = {}
    for s in ("CF", "K3"):
        w = R.W(s)
        Z = []
        for c in w.climbs:
            z = RC.one(w, c)
            if z["rest"]:
                continue
            u = w.y[c["i0"]:c["i1"]] - c["top"]
            k = np.flatnonzero(u <= 150)
            if not len(k):
                continue
            z["i"], z["u"], z["m"] = c["i0"] + int(k[0]), float(u[k[0]]), RR.moment(w, c)
            z["y"], z["tt"] = z["wait"] >= 0.25, RR.tt(w, z)
            Z.append(z)
        if s == "CF":
            G = [z for z in Z if z["m"] is not None]
            pr("CF, the rule at the user's own moment against the stop, all", len(G), "climbs / without the leaps; in the stops hold; at the go go; its release less the user's")
            held = [z for z in G if z["y"] and z["near"]]
            for how in ("walk", "stay"):
                for d in (-10, 0, 10, 15, 20, 30, 40):
                    p = [says(w, z, z["m"], float(w.y[z["m"]] - z["top"]), d, how) for z in G]
                    m = [z["end"] == "top" for z in G]
                    n = k = g = 0
                    lead = []
                    for z in held:
                        S = RC.stops(w, z)
                        uu = lambda i: float(w.y[i] - z["top"])  # noqa: E731, B023
                        for a, b, _ in S:
                            for i in range(a, b, 6):
                                n += 1
                                k += says(w, z, i, uu(i), d, how)
                        e = S[-1][1]
                        g += not says(w, z, e, uu(e), d, how)
                    h1 = [q for q, z in zip(zip(p, [z["y"] for z in G]), G) if z["t0"] < 650]
                    h2 = [q for q, z in zip(zip(p, [z["y"] for z in G]), G) if z["t0"] >= 650]
                    pr(f"   path {how} {d:3}: ", RR.conf(p, [z["y"] for z in G]), "tops only", RR.conf([a for a, b in zip(p, m) if b], [z["y"] for z, b in zip(G, m) if b]),
                       f"right by half {sum(a == b for a, b in h1)}/{len(h1)} {sum(a == b for a, b in h2)}/{len(h2)}", f" stops {k / n:.0%} of {n}  go {g} of {len(held)}")
        v = [z for z in Z if z["end"] == "top"]
        real = [RR.contact(w, z, z["t1"]) for z in v]
        pr(f"\n{s}: {len(v)} climbs to the top; the user's own: contact {sum(g <= 0 for g in real)} (deep {sum(g <= -10 for g in real)}), touched {sum(z['tt'] for z in v)}, waited {sum(z['wait'] for z in v):.0f} s")
        base = None
        for how, d, hold in [("walk", None, 80)] + [("walk", d, 80) for d in (-10, 0, 10, 20, 30)] + [("stay", d, 80) for d in (0, 10, 20, 30, 40)] + \
                [(h, d, H) for h in ("walk", "stay") for d in (10, 20) for H in (60, 100)]:
            r = [play(w, z, z["i"], z["u"], d, how, hold) for z in v]
            con = [g <= 0 for _, g, _ in r]
            if d is None:
                base = con
            H = [a for a, _, _ in r if a > 0.05]
            qu = [a for (a, _, _), t in zip(r, base) if a > 0.05 and not t]
            name = "straight on" if d is None else f"path {how} {d} hold at {hold}"
            pr(f"   {name:28} contact {sum(con):3} (deep {sum(g <= -10 for _, g, _ in r):3}); held {len(H):3}, of the {sum(base)} with a contact {sum(a > .05 and b for (a, _, _), b in zip(r, base)):3}, needlessly {len(qu):3}"
               f";  s {RC.q(H)}; needless {RC.q(qu)}; sum {sum(H):4.0f} s = {sum(H) / w.play_h / 36:.1f} % of play; over 11 s {sum(a > 11 for a in H)}")
            res[f"{s} {name}"] = dict(waits=[a for a, _, _ in r], gap=[g for _, g, _ in r], t0=[z["t0"] for z in v])
    (R.L.CAREFUL / "rope_path.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    (R.L.CAREFUL / "rope_path.txt").write_text("\n".join(OUT), encoding="utf-8")


if __name__ == "__main__":
    main()
