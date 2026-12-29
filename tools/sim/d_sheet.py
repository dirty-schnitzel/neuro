"""Letter d, part 2: is the picture right? Three recorded frames of K1 (Line 1 <Area 1>, the capture card) beside the same state drawn by d_draw at the same camera.
    python tools/sim/d_sheet.py            -> d/sheet.png (the game | ours | the difference x3), d/sheet_<n>.png at full size, d/sheet.json
THE STATE from the kept replay's row (camera, our place, the tracked mobs) and capload (floor); the POSE of each mob and of us = the frame of the client's animation that fits the
recorded picture best (the replay does not hold our pose); a throw's stars, numbers and hit picture from the cast's time (movement plan S2) and n/stars.csv.
Ours is sent through the card's own filter (neuro/card/space.sim) before it is compared: the recording holds the card's picture, not the game's."""
import csv
import glob
import json
import os
import pickle
import sys
from pathlib import Path
from types import SimpleNamespace as NS

os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from n_lib import Cap  # noqa: E402
import d_draw as P  # noqa: E402
import d_world as D  # noqa: E402
from neuro.card.space import sim  # noqa: E402

OUT = P.OUT
WHAT = [(177, 0.680, "a throw: both stars in the air"), (131, 0.862, "a kill: the numbers, the hit's picture"), (176, -1.0, "walking")]


def through_card(im: np.ndarray, fr) -> np.ndarray:
    return fr.card_bgr(sim(im, 0))


class Still:
    """What d_draw reads of a world, filled from a recorded row."""

    def __init__(self, s, r, place, facing):
        self.s, self.t = s, 100.0
        self.body = NS(x=r["me_map"][0], y=r["me_map"][1], mode=place[0], node=place[1], vx=0.0)
        self.facing, self.dead, self.down, self.acts, self.shots, self.numbers, self.puffs = facing, None, set(), [], [], [], []
        self.hurt_at, self.meter, self.born = -99.0, {}, {}
        self.mobs = {}
        for q in r["shadow"]:
            if q["src"] != "none" and q["state"] != "offscreen" and q["mob"] in s.kinds:
                m = NS(id=q["id"], k=s.kinds[q["mob"]], x=q["x"], y=q["y"], s=0.0, ph=D.WALK, node=q["node"], died=0.0, left=1, hits=1, seen=q)
                self.mobs[m.id] = m

    def _at(self, m, t):
        return m.x

    def _y(self, m, t):
        return m.y


class Fitted(P.Art):
    """d_draw's Art with every pose the one that fits a given picture best."""
    target = None                       # the game's picture, BGR
    best_us = None

    def _err(self, sp, X, Y) -> float:
        p = self.sprites[sp]
        h, w = p.shape[:2]
        x0, y0, x1, y1 = max(0, X), max(0, Y), min(P.VW, X + w), min(P.PLAY, Y + h)
        if x1 - x0 < 8 or y1 - y0 < 8:
            return 1e9
        q = p[y0 - Y:y1 - Y, x0 - X:x1 - X]
        m = q[..., 3] > 250
        return float(np.minimum(np.abs(self.target[y0:y1, x0:x1][m].astype(int) - q[..., :3][m]), 90).mean()) if m.sum() > 60 else 1e9

    def _mob(self, w, m, t, cx, cy, sprites, over):
        X, Y, r = round(m.x) - cx, round(m.y) - cy, []
        for a, (frames, _) in self.mob[m.k.id].items():
            for i, (pic, _, lt, rb) in enumerate(frames):
                for f in (-1, 1):
                    sp, ox, oy = pic[f]
                    for dx in (-2, -1, 0, 1, 2):
                        for dy in (-1, 0, 1):
                            r.append((self._err(sp, X - ox + dx, Y - oy + dy) + .3 * (abs(dx) + abs(dy)), a, i, f, dx, dy, sp, X - ox + dx, Y - oy + dy))
        b = min(r)
        if b[0] < 1e8:
            sprites.append(("s", b[6], b[7], b[8], 1.0))
            self.log.append(dict(mob=m.id, pose=f"{b[1]}:{b[2]}", way=b[3], off=b[4:6], err=round(b[0], 1)))

    def _pose(self, w, t):
        me = round(w.body.x) - self.c[0], round(w.body.y) - self.c[1]
        r = []
        for a, (fr, _) in self.pose.items():
            for i, (pic, _) in enumerate(fr):
                for f in (-1, 1):
                    sp, ox, oy = pic[f]
                    r.append((self._err(sp, me[0] - ox, me[1] - oy), a, i, f))
        b = min(r)
        self.log.append(dict(us=f"{b[1]}:{b[2]}", way=b[3], err=round(b[0], 1)))
        arc = (b[1], self.arc_u) if b[1] in self.arc and self.arc_u is not None else None
        return b[1], b[2], b[3], arc


if __name__ == "__main__":
    from PySide6.QtGui import QGuiApplication
    app = QGuiApplication([])
    c = Cap("K1")
    rows = {}
    base = Path(r"F:\dev\maple-corpus\work") / c.id / "track"
    s = D.PlaySetup("Beeperz", D.MAPS["L1"])
    art = Fitted(s)
    ras = P.Raster(art)
    with open(P.OUT.parent / "n" / "stars.csv", encoding="utf-8") as f:
        N = [q for q in csv.DictReader(f) if q["capture"] == "K1"]
    sheet, rep = [], []
    for n, (cast, dt, what) in enumerate(WHAT):
        q = c.casts[cast]
        i = c.at(q["t"] + dt)
        r = next(r for f in sorted(base.glob("rows_*.pkl")) for r in pickle.loads(f.read_bytes()) if r["t"] == c.T[i])
        game = c.pic(i)
        cam = tuple(int(v) for v in c.cam[i])
        node = min(s.map.floors, key=lambda k: abs(s.map.floors[k].y(r["me_map"][0]) - r["me_map"][1]) + (0 if s.map.floors[k].left - 5 <= r["me_map"][0] <= s.map.floors[k].right + 5 else 1e6))
        w = Still(s, r, (D.STAND, node), q["f"])
        art.target, art.c, art.log = game, cam, []
        u = c.T[i] - q["t"]
        a0 = D.line(q["sw"])
        art.arc_u = u - (P.ACT0 + 0.9 * q["sw"] * 0.5625 * 1.1) if u > 0 else None
        w.t = 100.0
        tg = w.mobs.get(q["tg"]) if u > 0 else None
        if u > 0:
            w.shots = [dict(cast=w.t - u, t0=w.t - u + a0 - 0.02, t1=w.t - u + a0 + 0.0013 * abs(q["tdx"]), face=q["f"], mob=q["tg"], of=tg, stars=2, far=400, **{"from": (q["x"] - 35 * q["f"], q["y"] - 28)})]
            if tg is not None:
                tg.k = NS(**{k: getattr(tg.k, k) for k in ("id", "left", "right", "fly", "exp")}, top=tg.k.top)
        for z in N:
            back = c.T[i] - float(z["t0"])
            if 0 <= back < 1.0:
                m = c.mob(c.at(float(z["t0"])), int(z["mob"]))
                if m is not None:
                    k = s.kinds[14]
                    w.numbers.append((w.t - back, m[1], m[2] - s.head[14] - 48, int(z["number"]), "cri" if z["critical"] == "1" else "red", int(z["star"])))
                    w.puffs.append((w.t - back, None, m[1], m[2] - 32))
        cmds = art.compose(w, cam)
        mine = P.bgr(ras.draw(cmds))
        seen = through_card(mine, c.fr)
        e = np.abs(seen[:700].astype(int) - game[:700].astype(int)).max(2)
        out = np.ones_like(e, bool)                                             # (the game's own windows left out: minimap, buff icons, messages, quick slots)
        for a, b, x1, y1 in ((0, 0, 280, 156), (1300, 0, 1366, 40), (1170, 555, 1366, 625), (930, 620, 1090, 700)):
            out[b:y1, a:x1] = False
        rep.append(dict(outside_the_windows=dict(p50=float(np.median(e[out])), over_24=round(float((e[out] > 24).mean()), 4), over_60=round(float((e[out] > 60).mean()), 4)), cast=cast, t=round(float(c.T[i]), 3), frame=c.name[i], what=what, cam=cam, us=r["me_map"], mean_abs=round(float(np.abs(seen[:700].astype(int) - game[:700]).mean()), 2), px_over_24=round(float((e > 24).mean()), 4), poses=art.log,
                        numbers=[(round(w.t - z[0], 2), z[3], z[4]) for z in w.numbers]))
        print(rep[-1]['cast'], rep[-1]['mean_abs'], rep[-1]['outside_the_windows'])
        d = np.clip(np.abs(seen.astype(int) - game.astype(int)) * 3, 0, 255).astype(np.uint8)
        full = np.vstack([game, seen, d])
        cv2.imwrite(str(OUT / f"sheet_{n + 1}.png"), full)
        row = [cv2.resize(v, None, fx=.62, fy=.62, interpolation=cv2.INTER_AREA) for v in (game, seen, d)]
        for v, tx in zip(row, (f"THE GAME  K1 {c.T[i]:.2f} s ({what})", "OURS, through the card's filter", "difference x3")):
            cv2.putText(v, tx, (8, 18), 0, .5, (0, 255, 255), 1, cv2.LINE_AA)
        sheet.append(np.hstack(row))
        x, y = int(r["me_map"][0] - cam[0]), int(r["me_map"][1] - cam[1])
        if u > 0:
            x += int(q["f"] * abs(q["tdx"]) / 2)
        X, Y = min(max(x - 230, 0), 1366 - 460), min(max(y - 130, 0), 700 - 170)
        cv2.imwrite(str(OUT / f"sheet_{n + 1}_near.png"), np.vstack([cv2.resize(v[Y:Y + 170, X:X + 460], None, fx=3, fy=3, interpolation=0) for v in (game, seen, d)]))
    cv2.imwrite(str(OUT / "sheet.png"), np.vstack(sheet))
    (OUT / "sheet.json").write_text(json.dumps(rep, indent=1, default=float), encoding="utf-8")
