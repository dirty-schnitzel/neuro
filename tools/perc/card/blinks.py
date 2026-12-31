"""Mobs OUT FOR ONE LOOK in a kept replay of card footage (PLAN-card-perception step 2's gate: "no visible mob out for one
look more often than 1 in 500"): the fit found a mob at look i - 1 and at look i + 1 in the same place, and not at look i.

    python tools/perc/card/blinks.py DIR [DIR ...] [--min 200] [--list] [--sheet OUT.png --file walk3]

DIR: a folder with rows_*.pkl (carddump.py). A mob is followed on the MAP (feet + camera): the same kind at i + 1 within
24 px of i - 1, SEEN at both with >= --min pixels; its place at i = the middle. Out = no mob of ANY kind at i within 16 px
of it; "another kind" = a mob there, but not of its kind. Places whose feet are past the screen's side (30 px) or below the
play area are left out. The share is of all such mobs followed over three looks. Whether an out mob was VISIBLE at look i is for
the eye: --list names them, --sheet draws look i - 1 / i / i + 1 of each (from the recording --file)."""
import argparse
import pickle
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def blinks(rows, n_min: int) -> tuple:
    """-> (mobs followed over three looks, [(look's n, kind, map x, map y, seen before, seen after, what is there)])."""
    def mobs(r):
        return [] if r["C"] is None else [(m["type"], m["feet"][0] + r["C"][0], m["feet"][1] + r["C"][1], m["n_seen"])
                                          for m in r["facts"]["fit"] or []]
    n, out = 0, []
    M = [mobs(r) for r in rows]
    for i in range(1, len(rows) - 1):
        C = rows[i]["C"]
        if C is None:
            continue
        used = set()
        for t, x, y, s in M[i - 1]:
            j = min((abs(q[1] - x) + abs(q[2] - y), j) for j, q in enumerate(M[i + 1] + [(t, 1e9, 1e9, 0)])
                    if j not in used and (q[0] == t))[1]
            if j == len(M[i + 1]):
                continue
            _, x1, y1, s1 = M[i + 1][j]
            if abs(x1 - x) > 24 or abs(y1 - y) > 24 or min(s, s1) < n_min:
                continue
            used.add(j)
            mx, my = (x + x1) / 2, (y + y1) / 2
            if not (-30 <= mx - C[0] < 1396 and 0 <= my - C[1] < 700):
                continue
            n += 1
            near = [q[0] for q in M[i] if abs(q[1] - mx) <= 16 and abs(q[2] - my) <= 16]
            if t not in near:
                out.append((rows[i]["n"], t, round(mx), round(my), s, s1, near))
    return n, out


def sheet(rows, cases, file, dest):
    import cv2
    import numpy as np
    import footage
    from neuro.card.space import Card
    c, at, lines = Card(dev="cpu"), {r["n"]: i for i, r in enumerate(rows)}, []
    for n, t, mx, my, s, s1, near in cases[:24]:
        i, pics = at[n], []
        for r in rows[i - 1:i + 2]:
            _, K = next(footage.frames(file, r["n"], 1))
            x, y = mx - r["C"][0], my - r["C"][1]
            im = cv2.copyMakeBorder(c.to_bgr(K), 120, 120, 120, 120, cv2.BORDER_CONSTANT)
            for m in r["facts"]["fit"] or []:
                cv2.circle(im, (m["feet"][0] + 120, m["feet"][1] + 120), 3, (0, 255, 255), -1)
            pics.append(im[y + 10:y + 160, x + 30:x + 210])
        row = np.hstack(pics)
        cv2.putText(row, f"{n} kind {t} seen {s}/{s1} there {near}", (4, 12), 0, 0.42, (255, 255, 255), 1)
        lines.append(row)
    cv2.imwrite(str(dest), np.vstack(lines))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="+")
    ap.add_argument("--min", type=int, default=200)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--sheet", default=None)
    ap.add_argument("--file", default="walk3")
    a = ap.parse_args()
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    for d in a.dirs:
        rows = [r for p in sorted(Path(d).glob("rows_*.pkl")) for r in pickle.loads(p.read_bytes())]
        n, out = blinks(rows, a.min)
        gone = [x for x in out if not x[6]]
        print(f"{d}: {len(rows)} looks, {n} mobs followed over three looks; out for one look {len(gone)}"
              f" (1 in {n / max(1, len(gone)):.0f}), another kind there {len(out) - len(gone)}; by kind {dict(Counter(x[1] for x in gone))}")
        if a.list:
            for x in out:
                print("  ", x)
        if a.sheet and gone:
            sheet(rows, gone, a.file, a.sheet)


if __name__ == "__main__":
    main()
