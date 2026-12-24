"""Movement plan, wave 2, R2: cases by eye. Each row = one journey: the picture at the decision moment and at the next cast.

    python tools/brain/mv_r2_sheet.py K1 check 8        random journeys -> R2/sheet_K1_check_<k>.png (4 a sheet)
    python tools/brain/mv_r2_sheet.py K1 fails 10       10 random journeys where no rule's first two holds the destination
    python tools/brain/mv_r2_sheet.py K1 cases 10       the same as text only (what was known, where the user went)

Green box = a mob counted live in view; orange = remembered, now not counted in view; blue ring = our feet; magenta line = the
destination floor; red cross = the next cast's victim. Needs R2/choice_rows_<s>.pkl (mv_r2_choice.py).
"""
import pickle
import sys

import cv2
import numpy as np

import mv_r2_lib as L


def pick(b, rows, what, n):
    rng = np.random.default_rng(5)
    if what in ("fails", "cases"):
        rows = [r for r in rows if not r["hit2"]]
    return [rows[i] for i in sorted(rng.permutation(len(rows))[:n].tolist())]


def text(b, W, r):
    m = "shoot" if b.s in L.FLY else "node"
    f = lambda k: f"{k} ({b.outl[k][0]:.0f}..{b.outl[k][1]:.0f} y {b.outl[k][2]:.0f})"  # noqa: E731
    print(f"  t {r['t']:.1f} left {f(r['a'])} at x {r['x']:.0f} -> {f(r['b'])} at x {r['x2']:.0f}, {r['s']:.1f} s, {r['hops']} floor changes, priced {r['secs']:.1f} s; "
          f"its share in view {r['share']:.2f}, last in view {r['unseen_s'] if r['unseen_s'] is None else round(r['unseen_s'], 1)} s before with {r['held_then']}; "
          f"aim {r['aim']}, victim in view {r['vic_in_view']}, found {r.get('arr5_sh')} in reach\n      live in view by floor (seconds, mobs): "
          f"{ {int(k): (round(v[0], 1), v[1]) for k, v in sorted(r['pf_' + m].items(), key=lambda z: z[1][0])} }; here {r['here_' + m]}")


def main(s, what, n):
    b = L.bundle(s)
    W = L.world(b)
    rows = pickle.loads((L.OUT / f"choice_rows_{s}.pkl").read_bytes())
    R = pick(b, rows, what, n)
    for r in R:
        text(b, W, r)
    if what == "cases":
        return
    import mv_i0_card as I
    I.allow_card_clips()
    import frames as F
    from keys_anatomy import stay_dir
    run, _ = stay_dir(b.cap)
    tiles = []
    for r in R:
        two = []
        for w, t in (("decision", r["t"]), ("next cast", r["t2"])):
            i = L.ix(b, t)
            k = min(i // L.STEP, len(b.idx) - 1)
            if w == "decision":
                i = int(b.idx[k])
            p = F.picture(run, f"{i:06d}.png").copy()
            c = b.cam[i]
            live = {m[0] for m in r["live"]} if w == "decision" else None
            for m in b.mobs[k]:
                x, y = int(m[2] - c[0]), int(m[3] - c[1])
                if w == "decision":
                    col = (0, 230, 0) if m[0] in live else (0, 140, 255)
                else:
                    col = (0, 230, 0) if m[5] in L.LIVE else (0, 140, 255)
                cv2.rectangle(p, (x - 30, y - 60), (x + 30, y), col, 3)
                if m[0] == r["vic"]:
                    cv2.drawMarker(p, (x, y - 30), (0, 0, 255), cv2.MARKER_TILTED_CROSS, 40, 4)
            cc = np.flatnonzero(W.fl == r["b"])
            cc = cc[np.argsort(W.cx[cc])]
            cv2.polylines(p, [np.array([(W.cx[q] - c[0], W.cy[q] - c[1] + 4) for q in cc], np.int32)], False, (255, 0, 255), 5)
            if np.isfinite(b.x[i]):
                cv2.circle(p, (int(b.x[i] - c[0]), int(b.y[i] - c[1])), 14, (255, 60, 0), 4)
            q = cv2.resize(p[:700], (900, 461), interpolation=cv2.INTER_AREA)
            cv2.rectangle(q, (150, 0), (900, 24), (0, 0, 0), -1)
            cv2.putText(q, f"{s} {w} t {t:.1f}  floor {r['a']} -> {r['b']}  leaving {int(r['leaving'])} share in view {r['share']:.2f}", (156, 17), 0, 0.55, (255, 255, 255), 1, cv2.LINE_AA)
            two.append(q)
        tiles.append(np.hstack(two))
    for k in range(0, len(tiles), 4):
        cv2.imwrite(str(L.OUT / f"sheet_{s}_{what}_{k // 4}.png"), np.vstack(tiles[k:k + 4]))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]))
