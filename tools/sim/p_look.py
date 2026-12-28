"""Measurement P (PLAN-simulator): a character's picture out of the client's parts (tools/sim/p_export.ps1's output). A look = a list of item ids;
`Look(ids).frame(action, n)` -> Pic(bgra, (fx, fy), delay ms): the whole character facing LEFT as the client stores it, our feet at (fx, fy) of the
picture; `.flip()` faces right (feet column mirrored: x -> w - x - 0, checked in p_check.py).

How it is put together (each rule out of the client's own nodes):
- the body's origin is the feet; every other part hangs on a named anchor (navel, neck, hand, handMove, brow, ear...): a part's place = the place of an
  anchor already known - its own `map` vector of that name; its picture starts at place - origin;
- an action's frame without pictures names another action's frame (`action`, `frame`, `move`, `flip`): alert2 = alert, avenger = swingO3;
- an item without the action's frame n takes nothing (a claw has no rope pictures); hair and face take their `default` (face: `face` = 0 = seen from behind);
- the drawing order = Base/zmap.img's list, first = on top;
- which parts another item hides: `smap.img` gives a z name's slot codes, an item's `vslot` the codes it covers: the item highest on COVER keeps a code.
"""
import json
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(r"F:\dev\maple-corpus\work\simulator-plan\p\client")
SLOT = {100: "Cap", 101: "Accessory", 102: "Accessory", 103: "Accessory", 104: "Coat", 105: "Longcoat", 106: "Pants", 107: "Shoes", 108: "Glove",
        109: "Shield", 110: "Cape"}


def codes(s):
    return {s[k:k + 2] for k in range(0, len(s or ""), 2)}


def where(iid):
    n = int(iid)
    if n < 20000: return f"Character/{iid}"
    s = "Face" if n < 30000 else "Hair" if n < 1000000 else SLOT.get(n // 10000, "Weapon")
    return f"Character/{s}/{iid}"


class Img:
    def __init__(self, rel):
        self.t = json.loads((ROOT / f"{rel}.json").read_text(encoding="utf-8"))

    def get(self, path, hops=8):
        """The node at `path` (a list of names), UOLs followed on the way; None when it is not there."""
        cur, done = self.t, []
        for k, name in enumerate(path):
            if not isinstance(cur, dict) or name not in cur: return None
            cur = cur[name]; done.append(name)
            if isinstance(cur, dict) and "$u" in cur:
                if not hops: return None
                base = done[:-1]
                for s in cur["$u"].split("/"):
                    if s == "..": base = base[:-1]
                    else: base = base + [s]
                return self.get(base + list(path[k + 1:]), hops - 1)
        return cur


def over(dst, src, x, y):
    """src over dst (straight-alpha BGRA) at x, y."""
    h, w = src.shape[:2]
    d = dst[y:y + h, x:x + w].astype(np.float32); s = src.astype(np.float32)
    a = s[..., 3:] / 255; b = d[..., 3:] / 255; o = a + b * (1 - a)
    c = np.where(o > 0, (s[..., :3] * a + d[..., :3] * b * (1 - a)) / np.maximum(o, 1e-6), 0)
    dst[y:y + h, x:x + w] = np.concatenate([c, o * 255], 2).round().astype(np.uint8)


@dataclass
class Pic:
    px: np.ndarray
    feet: tuple
    delay: int
    parts: list

    def flip(self):
        return Pic(self.px[:, ::-1].copy(), (self.px.shape[1] - self.feet[0], self.feet[1]), self.delay, self.parts)


class Look:
    def __init__(self, ids, expression="default"):
        self.ids, self.expr = list(ids), expression
        self.img = {i: Img(where(i)) for i in ids}
        self.zmap = {n: k for k, n in enumerate(json.loads((ROOT / "Base/zmap.img.json").read_text(encoding="utf-8-sig")))}
        self.smap = json.loads((ROOT / "Base/smap.img.json").read_text(encoding="utf-8-sig"))
        self.body = next(i for i in ids if int(i) < 10000)
        # a covered code: the item that covers it, the one worn over the others last (hair < face things < clothes < cap)
        order = sorted((i for i in ids), key=lambda i: (int(i) >= 1000000, int(i) // 10000 == 100, int(i)))
        self.cover = {}
        for i in order:
            for c in codes((self.img[i].t.get("info") or {}).get("vslot")): self.cover[c] = i
        self.png, self.missing = {}, []

    def picture(self, f):
        if f not in self.png: self.png[f] = cv2.imread(str(ROOT / f), cv2.IMREAD_UNCHANGED)
        return self.png[f]

    def actions(self):
        return [k for k in self.img[self.body].t if k != "info"]

    def frames(self, action):
        a = self.img[self.body].t.get(action) or {}
        return [k for k in a if k.isdigit()]

    def parts(self, action, n):
        """[(item, part name, node)] of the frame, the frame's delay, its move."""
        b = self.img[self.body].get([action, str(n)])
        delay, move = b.get("delay", 100), b.get("move", [0, 0])
        if "action" in b:
            p, _, _ = self.parts(b["action"], b.get("frame", 0)); return p, delay, move
        out = []
        for i in self.ids:
            k, im = int(i), self.img[i]
            if 20000 <= k < 30000 or 1010000 <= k < 1020000:                    # a face, a face accessory: the expression's
                if not b.get("face", 1): continue
                f = im.get([self.expr]) or im.get(["default"])
                if f and "0" in f and "face" not in f: f = im.get([self.expr, "0"])
                path = [self.expr] if f else ["default"]
            else:
                path = [action, str(n)]; f = im.get(path)
                if f is None and (30000 <= k < 1000000 or k // 10000 == 100): path = ["default" if b.get("face", 1) else "backDefault"]; f = im.get(path)
            if not isinstance(f, dict):
                if action not in ("rope", "ladder", "dead", "sit"): self.missing.append((i, action, n))
                continue
            for name in f:
                q = im.get(path + [name])
                if isinstance(q, dict) and "$c" in q: out.append((i, name, q))
                elif isinstance(q, dict) and name not in ("map",):               # a group of pictures (hairShade: one a skin)
                    g = im.get(path + [name, "0"])
                    if isinstance(g, dict) and "$c" in g: out.append((i, name, g))
        return out, delay, move

    def layout(self, action, n):
        ps, delay, move = self.parts(action, n)
        at, todo, placed = {}, list(ps), []
        while todo:
            left = []
            for p in todo:
                m = {k: v for k, v in (p[2].get("map") or {}).items() if isinstance(v, list)}
                if p[0] == self.body and (p[1] == "body" or set(m) == {"handMove"}): o = (0, 0)   # a free hand hangs on the feet itself
                else:
                    k = next((k for k in m if k in at), None)
                    if k is None: left.append(p); continue
                    o = (at[k][0] - m[k][0], at[k][1] - m[k][1])
                for k, v in m.items(): at.setdefault(k, (o[0] + v[0], o[1] + v[1]))
                placed.append((p, o))
            if len(left) == len(todo): self.missing += [(p[0], p[1], action, n, "no anchor") for p in left]; break
            todo = left
        return placed, delay, move, at

    def shown(self, p):
        """False: another item covers it. The elves' ears are other races'; an ear goes with the head it is on."""
        if int(p[0]) < 20000 and p[1] in ("ear", "lefEar", "highlefEar"): return False
        s = codes("Hd" if p[1] == "humanEar" else self.smap.get(p[2].get("z", ""), ""))
        return not s or any(self.cover.get(c, p[0]) == p[0] for c in s)

    def frame(self, action, n):
        placed, delay, move, at = self.layout(action, n)
        r = []
        for (i, name, q), o in placed:                  # hidden parts keep their anchors: a mask hangs on the head it hides
            if not self.shown((i, name, q)): continue
            z = q.get("z", name); ox, oy = q["origin"]; w, h, f = q["$c"]
            r.append((-self.zmap.get(z, self.zmap.get(name, 0)), o[0] - ox, o[1] - oy, w, h, f, i, name))
        r.sort(key=lambda a: a[0])
        x0, y0 = min(a[1] for a in r), min(a[2] for a in r)
        x1, y1 = max(a[1] + a[3] for a in r), max(a[2] + a[4] for a in r)
        dst = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
        for _, x, y, w, h, f, *_ in r: over(dst, self.picture(f), x - x0, y - y0)
        return Pic(dst, (-x0 - move[0], -y0 - move[1]), delay, r)


if __name__ == "__main__":
    lk = Look(sys.argv[1].split(",")); t = time.perf_counter()
    for a in lk.actions():
        for n in lk.frames(a):
            try: p = lk.frame(a, n)
            except Exception as e: print(a, n, "FAILED", repr(e)); continue
            print(a, n, p.px.shape, p.feet, p.delay)
    print(f"{time.perf_counter() - t:.2f} s"); print(sorted({m[:2] for m in lk.missing}, key=str))
