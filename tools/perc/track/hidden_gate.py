"""The gate of "The hidden name tag" (PLAN-tracker) on hidden_replay.py's results, and its by-eye sheets.

    python tools/perc/track/hidden_gate.py K3 H2 ...           rows A, B1, B2, C: our place known, by recording, place and cause
    python tools/perc/track/hidden_gate.py K3 ... --sheet 100  row W1: OUT/eye/<short>_<n>.png, looks drawn at random from every hole look
                                                               that has a place now without the whole tag read ("body" answers up to 100 more, `_body`), numbered
CAUSES (of a lost look, at our place as known now, or where the hole's ends put it):
  below   the tag's middle row is behind the status bar or off the screen            chat   it is in the (minimized) chat's rectangle, not hidden
  ladder  front scenery hides a fifth of the tag or more, the top of a ladder or rope within 45 px of us and 25 px above / 40 below our feet
  front   front scenery hides a fifth of it or more       ui  the hotkey bar or a window     other  the rest: something that moves over it, the look late
A hole: lost looks in a row (the kept replay's tag missing), 0.2 s or more. GROUND (K3): it begins or ends on the map's lowest long floor."""
import argparse
import sys
from collections import Counter, defaultdict

import numpy as np

import hidden_cache as H
import hidden_replay as P
import hidden_try

sys.path[:0] = [str(H.ROOT / "tools" / "perc"), str(H.ROOT)]


def me(r):
    return r["tag"][0] + r["tag"][2] / 2 + r["C"][0], r["tag"][1] - 1 + r["C"][1]


class Rec:
    def __init__(self, s):
        import frames as rec
        import torch
        from neuro.scene import Scene
        from neuro.track.graph import Graph
        torch.set_num_threads(1)
        self.s, self.R = s, H.load(s)["rows"]
        self.new = {q[0]: q for q in P.load(s)}
        cl = rec.clip(H.CAPS[s], False, "hidden_gate", card=True)
        self.run = cl.run
        self.g = Graph.for_map(cl.map_id, H.ROOT / "assets" / "mcw", edges=False)
        sc = Scene.load(cl.map_id, device="cpu")
        self.x0, self.y0 = sc.x0, sc.y0
        self.layers = {L: a.numpy() for L, a in sc.layers.items()}
        self.w = next(r["tag"][2] for r in self.R if r["tag"])
        self.lay = hidden_try.layer_of(cl.map_id)
        self.ropes = list(zip(self.g.rope_x.tolist(), self.g.rope_top.tolist(), self.g.rope_bottom.tolist()))
        g = self.g
        long = []
        for n in set(g.seg_node.tolist()):
            q = g.seg_node == n
            if g.seg_x2[q].max() - g.seg_x1[q].min() > 1000:
                long.append((float(np.median(g.seg_y1[q])), int(n)))
        self.ground = max(long)[1] if long else None

    def place(self, x, y):
        from neuro.track.graph import NONE
        p = self.g.place(np.array([x]), np.array([y]), np.zeros(1), np.zeros(1), np.array([NONE]), np.array([NONE]), climb=np.array([True]))
        return int(p.place[0]), int(p.node[0])

    def now(self, k):
        """our place on the map as the new code has it at row k: (x, y of the tag's top, how) or None"""
        q = self.new.get(k)
        z = q and (q[1] or q[2])
        C = self.R[k]["C"]
        return None if not z or C is None else (z[0] + z[2] / 2 + C[0], z[1] + C[1], "exact" if q[1] else q[2][5])

    def cause(self, k, x, y, layer):
        C = self.R[k]["C"]
        sx, sy = int(x - C[0] - self.w / 2), int(y - C[1])
        if sy + 8 >= 700:
            return "below"
        f = self.layers.get(layer)
        ax, ay = int(x - self.w / 2) - self.x0, int(y) - self.y0
        if f is not None and ax >= 0 and ay >= 0 and (f[ay:ay + 17, ax:ax + self.w] >= 128).mean() >= 0.2:
            near = any(abs(rx - x) <= 45 and top - 25 <= y <= top + 40 for rx, top, _ in self.ropes)
            return "ladder" if near else "front"
        if sx + self.w > 930 and sx < 1085 and sy + 17 > 620:
            return "ui"
        return "chat" if 285 - self.w < sx < 850 and sy + 17 > 630 else "other"

    def holes(self):
        R, ks = self.R, [k for k in sorted(self.new) if self.R[k]["C"] is not None]
        out, i = [], 0
        while i < len(ks):
            if R[ks[i]]["tag"] is not None:
                i += 1
                continue
            j = i
            while j < len(ks) and R[ks[j]]["tag"] is None:
                j += 1
            if i and j < len(ks) and R[ks[j]]["t"] - R[ks[i - 1]]["t"] >= 0.2 and ks[j] - ks[i - 1] <= 2 * (j - i + 1) + 2:
                out.append((ks[i - 1], ks[i:j], ks[j]))
            i = j
        return out

    def looks(self):
        """every lost look of a hole: (k, our place now or None, cause, where, on the ground floor, the hole's seconds, the hole's first row)"""
        from neuro.track.graph import ROPE, STAND
        for a, ks, b in self.holes():
            pa, pb = me(self.R[a]), me(self.R[b])
            (ma, na), (mb, nb) = self.place(*pa), self.place(*pb)
            where = "rope" if ROPE in (ma, mb) else "air" if not ma == STAND == mb or abs(pa[1] - pb[1]) > 60 else "floor"
            ta, tb, L = self.R[a]["t"], self.R[b]["t"], self.lay(*pa)
            for k in ks:
                z, u = self.now(k), (self.R[k]["t"] - ta) / (tb - ta)
                x, y = z[:2] if z else (pa[0] + (pb[0] - pa[0]) * u, pa[1] + (pb[1] - pa[1]) * u + 1)
                if not z and abs(pa[1] - pb[1]) > 60 and self.R[k]["map_pos"]:
                    y = max(y, self.R[k]["map_pos"][1] - 5)
                yield k, z, self.cause(k, x, y, L), where, self.ground in (na, nb), tb - ta, a


def table(r):
    rows = list(r.looks())
    if not rows:
        return print(r.s, "no holes")
    say = lambda name, z: print(f"   {name:26s} {len(z):5d} looks = {len(z) / 30:6.1f} s; known {np.mean([q[1] is not None for q in z]):.3f}  "       # noqa: E731
                                f"{dict(Counter(q[1][2] if q[1] else 'none' for q in z))}") if z else None
    print(f"== {r.s}: {len(set(q[6] for q in rows))} holes of 0.2 s or more")
    say("all", rows)
    if r.s == "K3":
        say("A the ground floor", [q for q in rows if q[4]])
    if r.s == "H2":
        say("B1 the 67 s", [q for q in rows if q[5] > 60])
    say("B2 a ladder's / rope's top", [q for q in rows if q[2] == "ladder"])
    by = defaultdict(list)
    for q in rows:
        by[q[2]].append(q)
    for c in ("front", "ladder", "chat", "ui", "below", "other"):
        for w in ("floor", "rope", "air"):
            say(f"  {c}, {w}", [q for q in by[c] if q[3] == w])


def sheets(r, n, body=False, seed=0):
    import cv2
    import frames as rec
    rng = np.random.default_rng(seed)
    rows = [q for q in r.looks() if q[1] and q[1][2] != "exact"]              # (a tag read whole is the old reader's own, not in question)
    for name, z in (("", rows), ("_body", [q for q in rows if q[1][2] == "body"]))[body:]:
        z = sorted((z[i] for i in rng.permutation(len(z))[:n]), key=lambda q: q[0])
        if len(set(q[6] for q in z)) < 20 and len(set(q[6] for q in rows)) > 5:       # one hole is most of it (the 67 s): at most 12 looks of a hole
            c, z = Counter(), []
            for i in rng.permutation(len(rows)):
                if (name == "" or rows[i][1][2] == "body") and c[rows[i][6]] < 12 and len(z) < n:
                    c[rows[i][6]] += 1
                    z.append(rows[i])
            z.sort(key=lambda q: q[0])
        cols, w, h, tiles = 9, 150, 170, []
        for i, (k, (x, y, how), cause, *_) in enumerate(z):
            im = cv2.copyMakeBorder(rec.picture(r.run, r.R[k]["frame"]), h, h, w, w, cv2.BORDER_CONSTANT)
            C = r.R[k]["C"]
            cx, cy = int(x - C[0]) + w, int(y - C[1]) + h
            t = im[cy - 115:cy - 115 + h, cx - w // 2:cx - w // 2 + w].copy()
            cv2.rectangle(t, (w // 2 - r.w // 2 - 1, 114), (w // 2 + r.w // 2 + 1, 132), (0, 0, 255), 1)
            for th, c in ((3, (0, 0, 0)), (1, (255, 255, 255))):
                cv2.putText(t, f"{i} {how} {r.R[k]['t']:.1f}", (2, 10), 0, .36, c, th, cv2.LINE_AA)
            tiles.append(cv2.copyMakeBorder(t, 0, 2, 0, 2, cv2.BORDER_CONSTANT, value=(255, 255, 255)))
        if not tiles:
            continue
        (H.OUT / "eye").mkdir(exist_ok=True)
        while len(tiles) % cols:
            tiles.append(np.zeros_like(tiles[0]))
        for p in range(0, len(tiles), 54):
            t = tiles[p:p + 54]
            cv2.imwrite(str(H.OUT / "eye" / f"{r.s}{name}_{p // 54}.png"), np.vstack([np.hstack(t[i:i + cols]) for i in range(0, len(t), cols)]))
        print(f"{r.s}{name}: {len(z)} looks drawn of {len(rows) if not name else 'the body answers'}")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("caps", nargs="+")
    a.add_argument("--sheet", type=int, default=0)
    a.add_argument("--seed", type=int, default=0)
    a.add_argument("--body", action="store_true", help="only the sheets of the body answers")
    a = a.parse_args()
    H.idle()
    for s in a.caps:
        r = Rec(s)
        sheets(r, a.sheet, a.body, a.seed) if a.sheet else table(r)
