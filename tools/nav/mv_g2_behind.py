"""Movement plan, G2: the reach for a rope already behind the flight, scanned: catches called a miss and landings called a catch, ropes with the
truth cleaned (mv_g2_ends.py), 60 looks, corrections a b c e.

    python tools/nav/mv_g2_behind.py [REF K1 K2 K3 K4]      -> G2/behind.json    (REF: the whole capture)
"""
import numpy as np

import mv_g2_better
from mv_g2_ends import cleaned, jumps
from mv_g2_lib import A, R, V, args, fly, reach_behind, same_end, save, track


def main():
    for s in args(("REF", "K1", "K2", "K3", "K4")):
        tr, e = track(s)
        raw = tr.place
        cl, _ = cleaned(tr)
        okf = V.normal(tr, e, tr.T)
        J = [j for j in jumps(tr, lambda i: i < tr.n and okf[i], cl) if okf[j[1] + 1:j[2] + 1].all()]
        out = {}
        for px in (24.0, 23.0, 22.0, 21.0, 20.0, 19.0, 17.0):
            mv_g2_better.apply("abce")
            old = V.M.Body._grab
            if px < 24:
                reach_behind(px)
            snaps = {k + 1: None for _, k, _ in J}
            tr.place = raw
            V.look(tr, "60", limit=8.0, snaps=snaps)
            tr.place = cl
            miss = catch = n = 0
            for d, k, end in J:
                b = snaps[k + 1]
                if b is None or b.mode != A:
                    continue
                b, t = fly(V.M.clone(b), float(tr.T[k + 1]))
                n += 1
                miss += cl[end] == R and b.mode != R
                catch += cl[end] != R and b.mode == R
            V.M.Body._grab = old
            out[px] = [int(miss), int(catch), n]
        tr.place = raw
        print(s, "ropes caught", sum(cl[j[2]] == R for j in J), "| px behind: [catches called a miss, landings called a catch, flights]", out, flush=True)
        save("behind", s, out)


if __name__ == "__main__":
    main()
