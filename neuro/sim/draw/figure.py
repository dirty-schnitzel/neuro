"""A CHARACTER'S PICTURE out of the client's parts (assets/look/parts; PLAN-simulator, evidence D: 55 of 55 crops of the game right).

    f = Figure(look_of("Beeperz")["ids"]);  f.frame("walk1", "0") -> Pic: the whole character looking LEFT, as the client stores it, our feet at `feet` of the picture

HOW IT IS PUT TOGETHER, each rule from the client's own nodes
  place    the body's origin is the feet; every other part hangs on a named anchor (navel, neck, hand, brow ...): where a part already placed has it, less its own `map` vector of
           that name; its picture starts at that place less its origin
  borrow   an action's frame without pictures names another action's (`action`, `frame`, `move`): alert2 = alert
  missing  an item without the frame takes nothing (a claw has no rope pictures); hair, face and a cap have one for all (`default`, from behind `backDefault`)
  order    Base/zmap.img's list, the first = on top
  hidden   smap.img gives a z name's slot codes, an item's `vslot` the codes it covers: the item worn outermost keeps a code. A hidden part keeps its anchors"""
import functools
import json
from typing import NamedTuple

import cv2
import numpy as np

from ..sheet import Sheet
from .build import LOOK

SLOT = {100: "Cap", 101: "Accessory", 102: "Accessory", 103: "Accessory", 104: "Coat", 105: "Longcoat", 106: "Pants", 107: "Shoes", 108: "Glove", 109: "Shield", 110: "Cape"}


def look_of(who) -> dict:
    """{"ids": what is seen of a character (a Sheet, or a profile's name), "not shown": the changed gear whose pictures nobody exported (tools/cwdata/export_look.ps1 -Ids)}: his
    file's [look], and in it the gear the menu changed. A piece the file's look covers (a cash one over it) stays covered."""
    s = Sheet(who) if isinstance(who, str) else who
    if s.base.look is None:
        raise LookupError(f"nobody has read how {s.name} looks: no [look] in his file")
    ids, missing = list(s.base.look), []
    was, now = ({q["slot"]: f"{i:08d}" for _, i, q in worn} for worn in (s.wears(s.base), s.worn))
    for slot in sorted(set(was) | set(now)):
        old, new = was.get(slot), now.get(slot)
        covered = any(_slot(i) == slot for i in ids) if old is None else old not in ids
        if old == new or covered or slot == "Ring":                             # (a ring is not seen on anybody)
            continue
        if new is not None and not has_picture(int(new)):
            missing.append(new)
            continue
        ids = [i for i in ids if i != old] + ([new] if new else [])
    return {"ids": ids, "not shown": missing}


def has_picture(item: int) -> bool:
    """Are an equip's pictures taken out of the client?"""
    return (LOOK / "parts" / f"{_where(f'{item:08d}')}.json").exists()


def _slot(item: str) -> str:
    n = int(item)
    return "" if n < 20000 else "Face" if n < 30000 else "Hair" if n < 1000000 else SLOT.get(n // 10000, "Weapon")


def _where(item: str) -> str:
    return "/".join(x for x in ("Character", _slot(item), item) if x)


def _codes(s) -> set:
    return {s[k:k + 2] for k in range(0, len(s or ""), 2)}


def tree(rel: str) -> dict:
    return json.loads((LOOK / "parts" / f"{rel}.json").read_text(encoding="utf-8"))


@functools.lru_cache(512)
def picture(rel: str) -> np.ndarray:
    im = cv2.imread(str(LOOK / "parts" / rel), cv2.IMREAD_UNCHANGED)
    if im is None:
        raise FileNotFoundError(LOOK / "parts" / rel)
    return im


def get(root: dict, path: list, hops: int = 8):
    """The node at `path`, links followed on the way; None: not there."""
    cur, done = root, []
    for k, name in enumerate(path):
        if not isinstance(cur, dict) or name not in cur:
            return None
        cur = cur[name]
        done.append(name)
        if isinstance(cur, dict) and "$u" in cur:
            if not hops:
                return None
            base = done[:-1]
            for s in cur["$u"].split("/"):
                base = base[:-1] if s == ".." else base + [s]
            return get(root, base + list(path[k + 1:]), hops - 1)
    return cur


def _over(dst: np.ndarray, src: np.ndarray, x: int, y: int) -> None:
    """src over dst, both with straight alpha."""
    h, w = src.shape[:2]
    d, s = dst[y:y + h, x:x + w].astype(np.float32), src.astype(np.float32)
    a, b = s[..., 3:] / 255, d[..., 3:] / 255
    o = a + b * (1 - a)
    c = np.where(o > 0, (s[..., :3] * a + d[..., :3] * b * (1 - a)) / np.maximum(o, 1e-6), 0)
    dst[y:y + h, x:x + w] = np.concatenate([c, o * 255], 2).round().astype(np.uint8)


class Pic(NamedTuple):
    px: np.ndarray                      # straight BGRA, looking left
    feet: tuple
    delay: int                          # ms


class Figure:
    def __init__(self, ids: list):
        self.ids = list(ids)
        self.img = {i: tree(_where(i)) for i in ids}
        self.zmap = {n: k for k, n in enumerate(tree("Base/zmap.img"))}
        self.smap = tree("Base/smap.img")
        self.body = next(i for i in ids if int(i) < 10000)
        self.cover = {}                 # a slot code -> the item that covers it: the one worn over the others last (hair < face things < clothes < cap)
        for i in sorted(ids, key=lambda i: (int(i) >= 1000000, int(i) // 10000 == 100, int(i))):
            for c in _codes((self.img[i].get("info") or {}).get("vslot")):
                self.cover[c] = i

    def frames(self, action: str) -> list:
        return [k for k in self.img[self.body].get(action) or {} if k.isdigit()]

    def _parts(self, action: str, n) -> tuple:
        """-> [(item, the part's name, its node)] of the frame, its delay, its move."""
        b = get(self.img[self.body], [action, str(n)])
        delay, move = b.get("delay", 100), b.get("move", [0, 0])
        if "action" in b:
            return self._parts(b["action"], b.get("frame", 0))[0], delay, move
        out, front = [], b.get("face", 1)
        for i in self.ids:
            k, im = int(i), self.img[i]
            if 20000 <= k < 30000 or 1010000 <= k < 1020000:                    # a face, a face accessory
                if not front:
                    continue
                path = ["default"]
            else:
                path = [action, str(n)]
                if get(im, path) is None and (30000 <= k < 1000000 or k // 10000 == 100):
                    path = ["default" if front else "backDefault"]
            f = get(im, path)
            for name in f if isinstance(f, dict) else ():
                q = get(im, path + [name])
                if isinstance(q, dict) and "$c" not in q and name != "map":     # a group of pictures (hairShade: one a skin)
                    q = get(im, path + [name, "0"])
                if isinstance(q, dict) and "$c" in q:
                    out.append((i, name, q))
        return out, delay, move

    def _shown(self, item: str, name: str, node: dict) -> bool:
        if int(item) < 20000 and name in ("ear", "lefEar", "highlefEar"):       # the other races'
            return False
        s = _codes("Hd" if name == "humanEar" else self.smap.get(node.get("z", ""), ""))
        return not s or any(self.cover.get(c, item) == item for c in s)

    def _laid(self, action: str, n) -> tuple:
        todo, delay, move = self._parts(action, n)
        at, r = {}, []
        while todo:
            left = []
            for item, name, node in todo:
                m = {k: v for k, v in (node.get("map") or {}).items() if isinstance(v, list)}
                if item == self.body and (name == "body" or set(m) == {"handMove"}):        # (a free hand hangs on the feet itself)
                    o = 0, 0
                else:
                    k = next((k for k in m if k in at), None)
                    if k is None:
                        left.append((item, name, node))
                        continue
                    o = at[k][0] - m[k][0], at[k][1] - m[k][1]
                for k, v in m.items():
                    at.setdefault(k, (o[0] + v[0], o[1] + v[1]))
                if self._shown(item, name, node):
                    (ox, oy), (w, h, f) = node["origin"], node["$c"]
                    r.append((-self.zmap.get(node.get("z", name), self.zmap.get(name, 0)), o[0] - ox, o[1] - oy, w, h, f, item, name))
            if len(left) == len(todo):                                          # (no anchor: not drawn)
                break
            todo = left
        return sorted(r, key=lambda p: p[0]), delay, move

    def parts_drawn(self, action: str, n) -> list:
        """[(..., item, the part's name)] in the order they are drawn."""
        return self._laid(action, n)[0]

    def frame(self, action: str, n) -> Pic:
        r, delay, move = self._laid(action, n)
        x0, y0 = min(p[1] for p in r), min(p[2] for p in r)
        dst = np.zeros((max(p[2] + p[4] for p in r) - y0, max(p[1] + p[3] for p in r) - x0, 4), np.uint8)
        for _, x, y, _, _, f, *_ in r:
            _over(dst, picture(f), x - x0, y - y0)
        return Pic(dst, (-x0 - move[0], -y0 - move[1]), delay)
