"""Two small additions: how often the two landings under floor 43 are covered (a prior by place), and the rope rule with a shorter cap on the wait.

    python tools/brain/cf_land_prior.py      -> careful/land_prior.txt (prints)

COVERED   while we stand on floor 43, every 0.5 s: a live body within 15 px of the usual landing x on floor 47 (395) or on 37 (1175); only the moments when that place is in the picture.
CAP       cf_rope_path's climb, hold at 80 px, path walk d, the wait cut at cap s: then the climb goes on whatever stands there (cut), or is given up (counted, no contact).
"""
import cf_rope_lib as R
import numpy as np

import cf_rope_climbs as RC
import cf_rope_path as RP

OUT = []


def pr(*a):
    print(*a)
    OUT.append(" ".join(str(x) for x in a))


def main():
    for s in ("CF", "K3"):
        w = R.W(s)
        for f, x, y in ((47, 395.0, -446.0), (37, 1175.0, -408.0)):
            n = k = 0
            for i in range(0, len(w.T), 30):
                c = w.cp.cam[i]
                if w.a.floor[i] != 43 or np.isnan(c[0]) or not (c[0] + 60 < x < c[0] + 1306 and c[1] < y < c[1] + 690):
                    continue
                n += 1
                k += w.gap(i, x, y) <= 15
            pr(f"{s} the landing on {f} (x {x:.0f}) covered {k} of {n} looks = {k / max(n, 1):.0%}")
        Z = [c for c in w.climbs if c["end"] == "top" and not RC.one(w, c)["rest"]]
        st = []
        for c in Z:
            u = w.y[c["i0"]:c["i1"]] - c["top"]
            k = np.flatnonzero(u <= 150)
            if len(k):
                st.append((c, c["i0"] + int(k[0]), float(u[k[0]])))
        for d in (10, 15, 20):
            for cap in (1.5, 3.0, 5.0, 8.0, 12.0):
                r = [RP.play(w, c, i, u, d, "walk", 80.0, cap) for c, i, u in st]
                full = [a >= cap for a, _, _ in r]
                pr(f"  {s} path walk {d} cap {cap:4}: waits {sum(a > .05 for a, _, _ in r)}, sum {sum(a for a, _, _ in r):.0f} s = {sum(a for a, _, _ in r) / w.play_h / 36:.1f} %; at the cap {sum(full)}; contact if it goes on then {sum(g <= 0 for _, g, _ in r)}, if it gives up then {sum(g <= 0 and not f for (_, g, _), f in zip(r, full))}")
    (R.L.CAREFUL / "land_prior.txt").write_text("\n".join(OUT), encoding="utf-8")


if __name__ == "__main__":
    main()
