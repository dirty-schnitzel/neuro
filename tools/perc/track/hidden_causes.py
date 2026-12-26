"""Step 1 of the hidden name tag: every hole of 0.2 s or more by cause and by where we were, and one picture sheet of the main causes.
Needs hidden_replay.py's results (hidden_gate.py's words for the causes).

    python tools/perc/track/hidden_causes.py list K1 K2 ...     -> OUT/holes.csv: capture, from (s), length (s), cause (its largest), the share of
                                                                   each cause, where we were, our place at both ends, known now (share)
    python tools/perc/track/hidden_causes.py sheet              -> OUT/causes.png: a row a cause, six looks of one hole; red = our tag as now known
"""
import csv
import sys
from collections import Counter, defaultdict

import numpy as np

import hidden_cache as H
import hidden_gate as G

ROWS = [("K3", 462.6, "front scenery (grass) over the tag"), ("K1", 1066.4, "front scenery (a lever) over the tag"),
        ("H2", 200.0, "a ladder's top over the tag: the 67 s"), ("K2", 1163.7, "the tag whole, in the chat's rectangle: blanked"),
        ("K3", 537.4, "a fall: the tag behind the status bar"), ("K3", 366.0, "the hotkey bar over the tag"),
        ("K1", 842.4, "another player over all of us on a ladder: mostly not known"), ("K1", 640.3, "another player over the tag")]


def listing(caps):
    with open(H.OUT / "holes.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow("capture from_s length_s cause parts where x0 y0 x1 y1 known_now".split())
        for s in caps:
            r, by = G.Rec(s), defaultdict(list)
            for q in r.looks():
                by[q[6]].append(q)
            tab = defaultdict(lambda: [0, 0.0])
            for a, z in by.items():
                c = Counter(q[2] for q in z)
                b = z[-1][0] + 2
                p, e = G.me(r.R[a]), G.me(r.R[b]) if b < len(r.R) and r.R[b]["tag"] else (float("nan"),) * 2
                top = c.most_common(1)[0][0]
                w.writerow([s, round(r.R[a]["t"], 2), round(z[0][5], 2), top, " ".join(f"{k}:{v / len(z):.2f}" for k, v in c.most_common()),
                            z[0][3], *(round(v) if v == v else "" for v in (*p, *e)), round(np.mean([q[1] is not None for q in z]), 2)])
                tab[top, z[0][3]][0] += 1
                tab[top, z[0][3]][1] += z[0][5]
            n, sec = sum(v[0] for v in tab.values()), sum(v[1] for v in tab.values())
            print(f"== {s}: {n} holes, {sec:.1f} s")
            for c in ("front", "ladder", "chat", "below", "ui", "other"):
                v = {p: tab[c, p] for p in ("floor", "rope", "air") if tab[c, p][0]}
                if v:
                    print(f"   {c:7s} {sum(q[0] for q in v.values()):4d} holes {sum(q[1] for q in v.values()):6.1f} s   "
                          + ", ".join(f"{p} {q[0]} / {q[1]:.1f} s" for p, q in v.items()), flush=True)


def sheet():
    import cv2
    import frames as rec
    recs, out, w, h = {}, [], 190, 170
    for s, t, name in ROWS:
        r = recs.setdefault(s, G.Rec(s))
        a, ks, b = min(r.holes(), key=lambda q: 0 if r.R[q[1][0]]["t"] <= t <= r.R[q[1][-1]]["t"] else min(abs(r.R[k]["t"] - t) for k in q[1]))
        row, p0, p1 = [], G.me(r.R[a]), G.me(r.R[b])
        for k in [a, *(ks[int(i)] for i in np.linspace(0, len(ks) - 1, 5)), b]:
            z, C = r.now(k), r.R[k]["C"]
            u = (r.R[k]["t"] - r.R[a]["t"]) / (r.R[b]["t"] - r.R[a]["t"])
            x, y = z[:2] if z else (p0[0] + (p1[0] - p0[0]) * u, p0[1] + (p1[1] - p0[1]) * u)
            im = cv2.copyMakeBorder(rec.picture(r.run, r.R[k]["frame"]), h, h, w, w, cv2.BORDER_CONSTANT)
            cx, cy = int(x - C[0]) + w, int(y - C[1]) + h
            c = im[cy - 115:cy + 55, cx - w // 2:cx + w // 2].copy()
            if z:
                cv2.rectangle(c, (w // 2 - r.w // 2 - 1, 114), (w // 2 + r.w // 2 + 1, 132), (0, 0, 255), 1)
            old = r.R[k]["tag"] is not None
            for th, col in ((3, (0, 0, 0)), (1, (255, 255, 255))):
                cv2.putText(c, f"{r.R[k]['t']:.1f} s  {'read before too' if old else 'now: ' + (z[2] if z else 'not known')}", (3, 12), 0, .36, col, th, cv2.LINE_AA)
            row.append(cv2.copyMakeBorder(c, 0, 3, 0, 3, cv2.BORDER_CONSTANT, value=(0, 160, 0) if old else (0, 0, 200)))
        row = np.hstack(row)
        bar = np.full((22, row.shape[1], 3), 40, np.uint8)
        cv2.putText(bar, f"{H.CAPS[s]}: {name}", (6, 16), 0, .5, (255, 255, 255), 1, cv2.LINE_AA)
        out += [bar, row]
    cv2.imwrite(str(H.OUT / "causes.png"), np.vstack(out))
    print(H.OUT / "causes.png")


if __name__ == "__main__":
    H.idle()
    sheet() if sys.argv[1] == "sheet" else listing(sys.argv[2:])
