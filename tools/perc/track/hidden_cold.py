"""The hidden name tag: every place found while nothing was known on the look before - around the minimap's dot, no motion to hold it, no
neighbour to judge it by (hidden_jumps.py), and too rare for a random sample. LOOK AT EVERY ONE.

    python tools/perc/track/hidden_cold.py K1 K2 ...       -> OUT/eye/cold.png, numbered, and the places of the looks after each"""
import sys

import cv2
import numpy as np

import hidden_cache as H
import hidden_replay as P

sys.path[:0] = [str(H.ROOT / "tools" / "perc"), str(H.ROOT)]


def main():
    import frames as rec
    tiles = []
    for s in sys.argv[1:]:
        R, new = H.load(s)["rows"], P.load(s)
        run, t = rec.clip(H.CAPS[s], False, "hidden_cold", card=True).run, lambda q: R[q[0]]["t"]           # noqa: B023
        for i, q in enumerate(new):
            if q[1] or not q[2] or any((p[1] or p[2]) and t(q) - t(p) < 0.25 for p in new[max(0, i - 8):i]):
                continue
            z, seq = q[2], []
            for p in new[i:i + 9]:
                a, C = p[1] or p[2], R[p[0]]["C"]
                seq.append(f"{'read' if p[1] else p[2][5]}({a[0] + C[0]:.0f},{a[1] + C[1]:.0f})" if a and C else "-")
            print(f"{len(tiles):3d} {s} {t(q):7.2f} s, frame {R[q[0]]['frame']}: r {z[4]:.2f}, visible {q[4]['visible']:.2f}, letters {q[4].get('letters', -1):.2f}:", *seq)
            f = cv2.copyMakeBorder(rec.picture(run, R[q[0]]["frame"]), 200, 200, 200, 200, cv2.BORDER_CONSTANT)
            x, y = z[0] + z[2] // 2 + 200, z[1] + 200
            g = cv2.resize(f[y - 110:y + 60, x - 110:x + 110], None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
            cv2.rectangle(g, (220 - z[2], 220), (220 + z[2], 254), (0, 0, 255), 1)
            cv2.putText(g, f"{len(tiles)} {s} {t(q):.2f} {z[5]} {z[4]:.2f}", (4, 14), 0, 0.45, (255, 255, 255), 1)
            tiles.append(g)
    while len(tiles) % 5:
        tiles.append(np.zeros_like(tiles[0]))
    if tiles:
        (H.OUT / "eye").mkdir(exist_ok=True)
        cv2.imwrite(str(H.OUT / "eye" / "cold.png"), np.vstack([np.hstack(tiles[i:i + 5]) for i in range(0, len(tiles), 5)]))


if __name__ == "__main__":
    H.idle()
    main()
