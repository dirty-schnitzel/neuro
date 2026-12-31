"""Step 2 of the hidden name tag: the candidates on the same lost looks (hidden_try.py's prototype on the crops, `run` first).

    python tools/perc/track/hidden_compare.py K1 K2 ... [--real DIR]
Each candidate: the share of the lost looks it answers, and of its answers that can be judged (truth = hidden_replay.py's answer by the whole tag, or by
its visible part at r >= 0.75) those over 10 px off. Looks whose tag is behind the status bar have no such truth: they count as answered only.
  today, placed right   selfpos.find_self's score (0.64), asked at the right place with the chat's rectangle as world
  the visible tag       the correlation over the pixels no front scenery hides, r >= 0.6
  the tag's law         0.5 of the tag's informative visible pixels have the values its drawing gives, 100 at least
  the body              its best place alone: 0.85 of its informative pixels, 500 at least
  the minimap's dot     less its usual offset
  together              hidden_try.decide"""
import argparse
import pickle

import numpy as np

import hidden_cache as H
import hidden_replay as P
import hidden_try as T


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("caps", nargs="+")
    ap.add_argument("--real", default=None)
    a = ap.parse_args()
    H.idle()
    if a.real:
        P.OUT = type(P.OUT)(a.real)
    tot = {}
    for s in a.caps:
        R, res = H.load(s)["rows"], []
        for f in sorted((H.OUT / "try").glob(f"{s}_[0-9]*.pkl")):
            res += pickle.loads(f.read_bytes())
        real = {q[0]: q for q in P.load(s)}
        off = np.median([(r["map_pos"][0] - r["tag"][0] - r["tag"][2] / 2 - r["C"][0], r["map_pos"][1] - r["tag"][1] - r["C"][1])
                         for r in R if r["tag"] and r["C"] and r["map_pos"]], 0)
        got = {}
        for k, _, _, q, want, z in res:
            t, C = real.get(k), R[k]["C"]
            truth = None
            if t and (t[1] or t[2] and t[2][5] == "tag" and t[2][4] >= 0.75):
                b = t[1] or t[2]
                truth = (b[0] + b[2] // 2 + C[0], b[1] + C[1])
            B, F, dot = (q.get("B") or [None])[0], q["F"], R[k]["map_pos"]
            c = {"today, placed right": q["N"][:2] if q["N"][2] >= 0.64 else None,
                 "the visible tag": q["T"][:2] if q["T"][2] >= 0.6 else None,
                 "the tag's law": F[:2] if F[3] >= 100 and F[3] / max(1, F[2]) >= 0.5 else None,
                 "the body": B[1:3] if B and B[4] >= 500 and B[4] / max(1, B[3]) >= 0.85 else None,
                 "the minimap's dot": (dot[0] - off[0], dot[1] - off[1]) if dot else None,
                 "together": z[:2] if z else None}
            for n, p in c.items():
                v = got.setdefault(n, [0, 0, 0, 0])
                v[0] += 1
                v[1] += p is not None
                if p is not None and truth is not None:
                    v[2] += 1
                    v[3] += max(abs(p[0] - truth[0]), abs(p[1] - truth[1])) > 10
        print(f"== {s}: {len(res)} lost looks")
        for n, v in got.items():
            w = tot.setdefault(n, [0, 0, 0, 0])
            for i in range(4):
                w[i] += v[i]
            print(f"   {n:20s} answers {v[1] / v[0]:.3f}; over 10 px {v[3]} of {v[2]} ({v[3] / max(1, v[2]):.3f})")
    print("== all")
    for n, v in tot.items():
        print(f"   {n:20s} answers {v[1] / v[0]:.3f}; over 10 px {v[3]} of {v[2]} ({v[3] / max(1, v[2]):.3f})")


if __name__ == "__main__":
    main()
