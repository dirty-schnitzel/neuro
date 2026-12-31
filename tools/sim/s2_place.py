"""PLAN-simulator, step 2: WHERE A BODY STANDS in the game's picture, against the floor's own line and the tracker's place. No frame of step 2's gate is used (all kept 2 s or more off).

    python tools/sim/s2_place.py us CAPTURE [N]      N frames where our character stands still (K1 Beeperz, N5 Neuralz): his best fitting stance, +-4 px, and where its feet are
    python tools/sim/s2_place.py crops               the same on p_who.py's crops (JenkinsJob2, Neuralz; the tracker's feet at (100, 130) of a crop)
    python tools/sim/s2_place.py mobs                every 50th look of K1, K4, N5: the tracked live mobs' feet against their floor's line

Found 2026-12-26: a mob's origin is on the line (12,100 looks, 98.5 % at 0). Ours too: the tracker has our feet 1 px (Beeperz, Neuralz) or 2 px (JenkinsJob2) under it, the stance that fits is
as much over the tracker's place. Sideways it stands under the middle of the name's plate: the tracker's place less 1 px (Beeperz, his picture of the tag is cut 0.5 px off the plate's
middle), + 0.5 (Neuralz, 0.5 the other way), + 1 (JenkinsJob2, 1 px). Whichever way he looks."""
import collections
import glob
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools/sim"), str(ROOT)]
import cv2  # noqa: E402
import numpy as np  # noqa: E402

from neuro.sim.draw.figure import Figure, look_of  # noqa: E402
from neuro.sim.world import map_of  # noqa: E402

WORK = Path(r"F:\dev\maple-corpus\work\simulator-plan")
WHO = {"K1": ("Beeperz", 10003061), "N5": ("Neuralz", 10001011), "K4": ("Beeperz", 10005063)}


def stances(who: str) -> list:
    f, out = Figure(look_of(who)["ids"]), []
    for a in ("stand1", "alert"):
        for k in f.frames(a):
            p = f.frame(a, k)
            out += [(f"{a}:{k}", "left", p.px, *p.feet), (f"{a}:{k}", "right", p.px[:, ::-1], p.px.shape[1] - p.feet[0], p.feet[1])]
    return out


def best(im, X: int, Y: int, book: list, reach: int = 4) -> tuple:
    r = [(1e9,)]
    for name, way, px, ox, oy in book:
        m = px[..., 3] > 250
        h, w = m.shape
        for dx in range(-reach, reach + 1):
            for dy in range(-reach, reach + 1):
                q = im[max(0, Y - oy + dy):Y - oy + dy + h, max(0, X - ox + dx):X - ox + dx + w]
                if q.shape[:2] == (h, w):
                    r.append((float(np.minimum(np.abs(q[m].astype(int) - px[..., :3][m]), 90).mean()), dx, dy, way, name))
    return min(r)


def us(name: str, n: int) -> None:
    from n_lib import Cap
    who, map_id = WHO[name]
    c, fl, book = Cap(name), list(map_of(map_id).terrain.floors.values()), stances(who)
    graded = [f["row"] for g in (WORK / "s2").glob("chosen*.json") for f in json.loads(g.read_text(encoding="utf-8")) if f["capture"] == name]
    seen, lines, err = collections.Counter(), collections.Counter(), []
    for i in np.random.default_rng(5).permutation(len(c.T) - 30):
        m = c.me[i:i + 12]
        if np.isnan(m).any() or np.ptp(m[:, 0]) or np.ptp(m[:, 1]) or np.isnan(c.cam[i]).any() or min([abs(i - g) for g in graded] or [999]) < 120:
            continue
        x, y = c.me[i]
        d = [y - f.y(x) for f in fl if f.left <= x <= f.right and abs(f.y(x) - y) < 4 and f.y(x - 3) == f.y(x + 3)]
        X, Y = x - int(c.cam[i][0]), y - int(c.cam[i][1])
        if not d or not (60 < X < 1300 and 100 < Y < 620):
            continue
        b = best(c.pic(i), math.floor(X), int(Y), book)
        if b[0] < 18:                                                           # (else he does something else)
            seen[f"{b[1]:+d}, {b[2]:+d} looking {b[3]}, x ending .{int(x % 1 * 10)}"] += 1
            lines[f"{d[0]:+g}"] += 1
            err.append(b[0])
            if len(err) >= n:
                break
    print(f"{name} {who}, {len(err)} frames: the stance's feet from the tracker's place {dict(seen)}; the tracker's y from the floor's line {dict(lines)}; difference p50 {np.median(err):.1f}, max {max(err):.1f}")


def crops() -> None:
    for tag, who in (("J", "JenkinsJob2"), ("N", "Neuralz")):
        book, seen = stances(who), []
        for g in sorted(glob.glob(str(WORK / "p" / "who" / f"{tag}_*.png"))):
            seen.append(best(cv2.imread(g), 100, 130, book, 5))
        good = [b for b in seen if b[0] < 20]                                   # (the others: another stance, a menu over him)
        print(who, f"{len(good)} of {len(seen)} crops fit:", dict(collections.Counter(f"{b[1]:+d}, {b[2]:+d} looking {b[3]}" for b in good)), "differences", sorted(round(b[0], 1) for b in good))


def mobs() -> None:
    from n_lib import Cap
    for name, (_, map_id) in WHO.items():
        c, fl, d = Cap(name), list(map_of(map_id).terrain.floors.values()), collections.Counter()
        for i in range(0, len(c.T), 50):
            for _, x, y, state in c.mobs[i].values():
                q = [y - f.y(x) for f in fl if f.left <= x <= f.right and abs(f.y(x) - y) < 6 and f.y(max(f.left, x - 2)) == f.y(min(f.right, x + 2))] if state == "live" else []
                if q:
                    d[round(min(q, key=abs))] += 1
        print(name, sum(d.values()), "looks:", dict(d))


if __name__ == "__main__":
    what = sys.argv[1]
    us(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 24) if what == "us" else crops() if what == "crops" else mobs()
