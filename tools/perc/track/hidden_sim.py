"""The hidden name tag in the simulator's pictures: our character (its look put together from the client's parts by neuro/sim/draw of the branch
sim-build) stands, turns, throws and steps about in the Swamp's thick grass on the ground floor, through the capture card's exact model and the real
perceiver. Its true place is known on every look, and it is where nothing recorded lingers.

    python tools/perc/track/hidden_sim.py [--fresh] [--old] [--at 200 208 ...] [--sheet]
        each place: 6 s left, 6 s right, three throws, a few px about; what we look like is known from 25 s in the open before (`--fresh`: not)
        -> a line a place: looks known, how, the errors; --sheet: OUT/eye/sim.png, one look of each

Needs OUT/sprites.pkl: {"Beeperz": {"poses": {(action, n): (straight BGRA looking left, feet, ms)}, "tag": BGRA, "plate": (left, right, top)}}, written
from the sim-build folder. The grass hides the tag as in the game (the scene's layers above ours); the minimap's dot: the recorded grid, 0.1 s late."""
import argparse
import json
import pickle
from collections import Counter

import cv2
import numpy as np

import hidden_cache as H
import hidden_replay as P

MAP, CY = 10003111, -483
GX = np.cumsum([215.9 - 40 * 32.0] + [13.4, 18.6] * 90)                   # the dot's places on the map, as recorded: ..., 197.3, 215.9, 229.3, ...
GY = 140.4 + 16.0 * np.arange(-40, 4)
DOT = (7.3, 5.0)


class Stage:
    def __init__(self, who="Beeperz"):
        self.per = P.build("K3", MAP, 0)
        self.per.movers = self.per.clouds = None
        self.sc, self.card = self.per.scene_cam.scene, self.per.card
        s = pickle.loads((H.OUT / "sprites.pkl").read_bytes())
        self.poses, self.tag, self.plate = s[who]["poses"], s[who]["tag"], s[who]["plate"]
        fh = json.loads((H.ROOT / f"assets/mcw/maps/{MAP}/map.json").read_text(encoding="utf-8"))["footholds"].values()
        self.floors = [(min(f["x1"], f["x2"]), max(f["x1"], f["x2"]), f) for f in fh if f["layerId"] == 4 and f["x1"] != f["x2"]]
        self.was, self.out = [], []
        self.per._locate = self._dot

    def _dot(self, frame, obs, fresh):
        t, x, y = next((q for q in reversed(self.was) if obs.t - q[0] >= 0.1), self.was[0])
        obs.map_pos = self.per.facts.map_pos = (float(GX[np.argmin(np.abs(GX - x - DOT[0]))]), float(GY[np.argmin(np.abs(GY - y - DOT[1]))]))

    def floor(self, x):
        ys = [f["y1"] + (x - f["x1"]) * (f["y2"] - f["y1"]) / (f["x2"] - f["x1"]) for a, b, f in self.floors if a <= x <= b]
        return round(max(ys))

    def picture(self, x, pose, right):
        """(BGR frame, C, the tag's true (x, y) on the screen) with our feet on the ground floor at x"""
        feet, C = self.floor(x), (x - 683, CY)
        E = self.scene_bgr(C)
        ours = E.clone()
        px, (fx, fy), _ = self.poses[pose]
        if right:
            px, fx = px[:, ::-1], px.shape[1] - 1 - fx
        w, X, Y = self.plate[1] - self.plate[0], 683, feet - CY
        for im, x0, y0 in ((px, X - fx, Y - fy), (self.tag, X - w // 2, Y + 2)):
            y1 = min(700, y0 + im.shape[0])
            im = self.sc.torch.from_numpy(im[:y1 - y0].copy()).to(E.device).float()
            q, a = (slice(y0, y1), slice(x0, x0 + im.shape[1])), im[..., 3:] / 255
            ours[q] = ours[q] * (1 - a) + im[..., :3] * a
        front, h = self.sc.layers[4], 700
        ax, ay = C[0] - self.sc.x0, C[1] - self.sc.y0
        a = self.sc.torch.zeros((h, 1366, 1), device=E.device)
        f = front[max(0, ay):ay + h, max(0, ax):ax + 1366].float()[..., None] / 255
        a[max(0, -ay):max(0, -ay) + f.shape[0], max(0, -ax):max(0, -ax) + f.shape[1]] = f
        out = self.sc.torch.full((768, 1366, 3), 40, device=E.device, dtype=self.sc.torch.uint8)
        out[:h] = (E * a + ours * (1 - a)).round().clamp(0, 255).to(self.sc.torch.uint8)
        return out, C, (X - w // 2 - self.plate[0], Y + 2 - self.plate[2])

    def scene_bgr(self, C):
        from neuro.scene import Scene
        return Scene.expected(self.sc, C)[0][:700].float()

    def look(self, t, x, pose, right, note=None):
        img, C, tag = self.picture(x, pose, right)
        self.was = self.was[-8:] + [(t, x, tag[1] + CY)]
        self.per.given = C
        self.per.observe(self.card.sim(img), t)
        if self.per.ourselves.job is not None:
            self.per.ourselves.job.result()
        f = self.per.facts
        z = f.tag or f.tag_part
        self.out.append((t, x, note, None if z is None else (z[0] - tag[0], z[1] - tag[1]), "read" if f.tag else z and z[5], img if note == "sheet" else None))


def script(x0, warm):
    """(t, x, pose, looks right): the open first, then to x0 and about it"""
    t, x, out = 0.0, 420.0, []

    def go(to):
        nonlocal t, x
        right = to > x
        while abs(to - x) > 2.7:
            x += 5.4 * (1 if right else -1)
            t += 1 / 30
            out.append((t, round(x), ("walk1", int(t / 0.137) % 4), right))
        x = to

    def stay(s, right, pose="stand1", n=3, ms=0.5):
        nonlocal t
        for i in range(round(s * 30)):
            t += 1 / 30
            out.append((t, round(x), (pose, int(i / 30 / ms) % n), right))
    throw = lambda right, k: stay(0.6, right, f"swingO{k}", 3, 0.2)                                          # noqa: E731
    for k in range(3 if warm else 0):
        go(600 - 40 * k)
        stay(0.8, True), stay(0.8, True, "alert", 3, 0.183)
        [throw(True, q) for q in (1, 2, 3)]
        go(430 + 30 * k)
        stay(0.8, False), stay(0.8, False, "alert", 3, 0.183)
        [throw(False, q) for q in (1, 2, 3)]
    go(x0)
    n = len(out)
    stay(6, False), stay(6, True)
    [throw(True, q) for q in (1, 2, 3)]
    stay(1, True, "alert", 3, 0.183)
    for d in (-6, 5, -9, 8, 0):
        go(x0 + d)
        stay(1.0, d > 0)
    return out, n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--at", type=int, nargs="+", default=[196, 204, 212, 220, 228, 236, 244, 252])
    ap.add_argument("--sheet", action="store_true")
    ap.add_argument("--old", action="store_true", help="the body is never certain")
    a = ap.parse_args()
    from neuro.perception.ourselves import Ourselves
    st, tiles, tot = Stage(), [], []
    per, floors = st.per, st.per.fitter.fh
    warm = script(420, True)[0]
    if not a.fresh:
        for t, x, pose, right in warm:
            st.look(t, x, pose, right)
        z = [o for o in st.out if o[3] is not None]
        print(f"in the open: {len(z)} of {len(st.out)} looks known, worst {max(max(map(abs, o[3])) for o in z)} px; "
              f"{sum(p.good for p in per.ourselves.pictures.all)} good pictures")
    looks = None if a.fresh else getattr(per.ourselves, "looks", None)
    for x0 in a.at:
        if looks is not None or a.fresh:                                     # a new run: only what we look like is kept
            per.ourselves = Ourselves(per.tpl, floors, per.dev, per.cfg.hidden, **({} if a.fresh else {"looks": looks}))
        if a.old:
            per.ourselves.c.sure = 9
        per.me_near, per.me_src, per.me_t = None, None, -1e9
        plan, n = script(x0, False)
        plan, n = plan[max(0, n - 40):], min(n, 40)
        st.out, st.was = [], []
        for i, (t, x, pose, right) in enumerate(plan):
            st.look(t, x, pose, right, "sheet" if i == n + 60 else None)
        z = st.out[n:]
        e = np.array([max(map(abs, o[3])) for o in z if o[3]] or [0])
        tot += z
        run = best = 0
        for o in z:
            run = 0 if o[3] else run + 1
            best = max(best, run)
        print(f"x {x0}: known {len([1 for o in z if o[3]]) / len(z):.3f} of {len(z)} looks, longest unknown {best / 30:.2f} s, {dict(Counter(o[4] for o in z))}; "
              f"over 3 px {(e > 3).sum()}, over 10 px {(e > 10).sum()}, worst {e.max():.0f}", flush=True)
        if a.sheet:
            img = next(o[5] for o in z if o[5] is not None).cpu().numpy()
            g = cv2.resize(img[520:700, 590:780], None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
            cv2.putText(g, str(x0), (6, 20), 0, 0.6, (255, 255, 255), 1)
            tiles.append(g)
    e = np.array([max(map(abs, o[3])) for o in tot if o[3]] or [0])
    print(f"all: known {sum(o[3] is not None for o in tot) / len(tot):.3f}, over 10 px {(e > 10).sum()} of {len(e)}")
    if tiles:
        cv2.imwrite(str(H.OUT / "eye" / "sim.png"), np.vstack([np.hstack(tiles[i:i + 4]) for i in range(0, len(tiles) // 4 * 4, 4)]))


if __name__ == "__main__":
    H.idle()
    main()
