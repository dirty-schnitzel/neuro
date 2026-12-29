"""Letter d: strips of a recording round one cast, to see what the game draws when (the star's flight, the hit's picture, the numbers, the flinch, the fall).
    python tools/sim/d_strip.py K1 CAST_INDEX [step frames] [half width]   -> d/strip_<cap>_<cast>.png     CAST_INDEX -1: list some casts
Uses n_lib.Cap (the kept replay's rows, the CPU decoder)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from n_lib import Cap, cv2, np
OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\d")


def strip(c, i0, i1, step, box, name, t0=0.0, cols=6, zoom=1):
    """Rows i0..i1 of the capture cut at box (map px: x0, y0, x1, y1)."""
    t = []
    for i in range(i0, i1, step):
        p, (cx, cy) = c.pic(i), c.cam[i]
        x0, y0, x1, y1 = (int(v) for v in (box[0] - cx, box[1] - cy, box[2] - cx, box[3] - cy))
        q = np.zeros((y1 - y0, x1 - x0, 3), np.uint8)
        a, b, d, e = max(0, x0), max(0, y0), min(1366, x1), min(700, y1)
        if d > a and e > b:
            q[b - y0:e - y0, a - x0:d - x0] = p[b:e, a:d]
        q = cv2.resize(q, None, fx=zoom, fy=zoom, interpolation=0)
        cv2.putText(q, f"{c.T[i] - t0:+.3f}", (4, 14), 0, .45, (0, 255, 255), 1, cv2.LINE_AA)
        t.append(cv2.copyMakeBorder(q, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=(0, 0, 255)))
    while len(t) % cols:
        t.append(np.zeros_like(t[0]))
    cv2.imwrite(str(OUT / name), np.vstack([np.hstack(t[k:k + cols]) for k in range(0, len(t), cols)]))
    print(OUT / name)


if __name__ == "__main__":
    c = Cap(sys.argv[1]); k = int(sys.argv[2]); step = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    if k < 0:
        print(c.casts[0])
        for j, q in enumerate(c.casts[:400]):
            if q.get("kind") == "ground" and q.get("dry") is False: print(j, {a: q.get(a) for a in ("t", "kind", "dx", "killed", "chain", "target", "held")})
        sys.exit()
    q = c.casts[k]; i = c.at(q["t"]); me = c.me[i]; print(q)
    strip(c, i, c.at(q["t"] + 1.5), step, (me[0] - 330, me[1] - 130, me[0] + 330, me[1] + 30), f"strip_{sys.argv[1]}_{k}.png", q["t"], 3)
