"""PICTURE SHEETS OF CASTS (PLAN-simulator, the repair 7b, B): what the recording shows of each, for the eye. No game, no GPU but the video's decoder on the CPU; idle priority.

    python tools/sim/s7b_sheet.py HUNT WHY [--seed 7] [--n 24] [--first 0]      a random sample of that hunt's casts with no reaction, of s7b_casts.py's class WHY, or "all" -> simulator-plan/s7b/sheets/<hunt>_<why>_<k>.png

A row a cast, four pictures: the game takes the key; the star leaves; the star is at the mob the rule names; 0.25 s later. Under each its time from the key; the green cross is our feet as the
tracker has them, the red box the body of the mob the rule names."""
import argparse
import bisect
import json
import random
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "tools" / "perc"), str(ROOT)]
OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\s7b")
SESSION = {"a": "20261226_005612_card#0", "b": "20261226_104310_card#0", "2": "20261224_094232_card#0"}
W, H = 480, 210


class Film:
    """The recording of a live hunt, asked by the hunt's own clock."""

    def __init__(self, name: str, keys: list, seg: str | None = None):
        import frames as fr
        from neuro import profile
        from neuro.motor import gestures as G
        self.fr, self.c = fr, fr.clip(seg or SESSION[name], card=True)
        self.v = fr.video(self.c.run)
        rows = [json.loads(x) for x in open(Path(self.c.run) / "frames.jsonl", encoding="utf-8")]
        self.n, self.t = [r["n"] for r in rows], [r["t"] for r in rows]
        theirs = [json.loads(x) for x in open(Path(self.c.run) / "keys.jsonl", encoding="utf-8")]
        a = [k["t"] for k in theirs if k["key"] == "space" and k["down"] and k.get("owner") == "bot"]
        b = [t for t, role, down in keys if role == "attack" and down]
        best = max((sum(abs(x + (a[i] - b[0]) - a[bisect.bisect_left(a, x + a[i] - b[0] - 0.02)]) < 0.02 if bisect.bisect_left(a, x + a[i] - b[0] - 0.02) < len(a) else 0 for x in b[:60]), -i) for i in range(min(40, len(a))))
        self.off = a[-best[1]] - b[0]
        d = [min(a, key=lambda y: abs(y - x - self.off)) - x - self.off for x in b]
        self.fit = float(np.median(np.abs(d)))

    def at(self, t: float):
        """The frame taken at the hunt's time t."""
        i = min(len(self.t) - 1, max(0, bisect.bisect_right(self.t, t + self.off) - 1))
        f = self.v.frame(self.v.at[self.n[i]])
        return self.fr.card_bgr(f) if self.fr.is_card(self.c.run) else f


def cell(im, cx: float, cy: float, us, mob, text: str):
    x, y = int(cx - W / 2), int(cy - H * 0.62)
    big = cv2.copyMakeBorder(im, 300, 300, 600, 600, cv2.BORDER_CONSTANT)
    z = big[y + 300:y + 300 + H, x + 600:x + 600 + W].copy()
    if us is not None:
        u, v = int(us[0] - x), int(us[1] - y)
        cv2.line(z, (u - 5, v), (u + 5, v), (0, 255, 0), 1), cv2.line(z, (u, v - 5), (u, v + 5), (0, 255, 0), 1)
    if mob is not None:
        a, b, c, d = mob
        cv2.rectangle(z, (int(a - x), int(b - y)), (int(c - x), int(d - y)), (0, 0, 255), 1)
    cv2.rectangle(z, (0, H - 15), (W, H), (0, 0, 0), -1)
    cv2.putText(z, text, (3, H - 4), 0, 0.4, (255, 255, 255), 1)
    return z


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("hunt")
    ap.add_argument("why")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--n", type=int, default=24)
    ap.add_argument("--rows", type=int, default=8)
    a = ap.parse_args()
    import s7b_casts as C
    from neuro.sim import rules as R
    q = C.hunt(a.hunt)
    h, lag = q.h, C.lag_of(q)
    rows = [(C.why(r), r) for r in C.judged(q, ("no reaction",))]
    rows = [x for x in rows if x[1]["us"] and a.why in (x[0], "all")]
    pick = sorted(random.Random(a.seed).sample(range(len(rows)), min(a.n, len(rows))))
    film = Film(a.hunt, h.keys)
    print(a.hunt, a.why, len(rows), "casts, shown", len(pick), "; the clocks agree within", round(film.fit, 4), "s")
    lines = []
    for i in pick:
        why, r = rows[i]
        m = min((m for m in r["near"] if m["d"] > -20), key=lambda m: (min(m["standing"]) < 0, -min(0, min(m["standing"])), m["d"]), default=None)
        far, f = m["d"] if m else 200.0, r["faced"]
        first, _ = R.star_lands(far, q.now.swing, q.sheet.flight)
        tk, row = r["t"] + lag, []
        for dt, what in ((0.0, "taken"), (q.sheet.flight[0] * q.now.swing + 0.05, "the star left"), (first + 0.02, "at the mob"), (first + 0.27, "0.25 s later")):
            j, us = q.at(tk + dt), q.feet(tk + dt)
            cam, im = h.cam[j], film.at(tk + dt + CARD)
            here = next((x for x in h.mobs[j] if m and x[0] == m["mob"]), None)
            box = None
            if here is not None:
                b = q.body(j, here) or (*q.box[here[1]], 0.0)
                box = here[2] + b[0] - cam[0], here[3] + b[1] - cam[1], here[2] + b[2] - cam[0], here[3] + b[3] - cam[1]
            c = (us[0] - cam[0], us[1] - cam[1]) if us else (683, 400)
            row.append(cell(im, c[0] + f * 60, c[1], c, box, f"{r['t']:.2f} {why} | believed {'right' if r['believed'] > 0 else 'left'}, faced {'right' if f > 0 else 'left'}" if dt == 0 else f"{what} +{dt:.2f}"))
        lines.append(np.hstack(row))
        print(f"  {r['t']:8.2f} {r['what']:32s} {why:18s}" + (f" mob {m['mob']} kind {m['kind']} d {m['d']:.0f} dy {m['dy']:.0f} inside {min(m['edges']):.0f}, across the way {m['across']}" if m else ""), flush=True)
    (OUT / "sheets").mkdir(parents=True, exist_ok=True)
    for k in range(0, len(lines), a.rows):
        p = OUT / "sheets" / f"{a.hunt}_{a.why.replace(' ', '_')}_{k // a.rows}.png"
        cv2.imwrite(str(p), np.vstack(lines[k:k + a.rows]))
        print(p)


CARD = 0.027                                # a look dated T shows the game as it was CARD later (look.py: PICTURE_S and HANDS_S)

if __name__ == "__main__":
    main()
