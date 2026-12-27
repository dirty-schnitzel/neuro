"""EVERY PICTURE A MAP AND A CHARACTER NEED, and what is on the picture of a moment.

    art = Art(world)            its pictures: `planes` (big: a background, a layer's scenery) and `sprites`, premultiplied BGRA; loaded once a map and character
    art.compose(show)           the picture of show's moment as commands, no drawing library in them:
        ("p", plane, x, y)              a plane with its corner at (x, y) of the window
        ("s", sprite, x, y, opacity)    a sprite

WHERE A BODY STANDS   its origin, the feet, on the floor's own line: mobs and we alike (12,100 looks at mobs, 48 at us). The tracker's place of ours is off that by how its picture of
             our name was cut: `plate_of`
ORDER        the background; each layer of the map: its scenery, its mobs, we when we are on it; the front background; portals; our name tag, the mobs' meters, stars, hits, numbers
WHERE FROM   the background's place: neuro/scene.py, whose formula it is; mobs: assets/mcw; the character: figure.py; stars, effects, digits: assets/look/parts. The times and places
             marked K1 were measured on the capture 20261222_163004_card (PLAN-simulator, evidence D: tools/sim/d_*.py, p_*.py), the numbers' on n_read.py's
NOT DRAWN    a background that moves in another way than sideways (types 5 to 7), an added one (`blend`, Ellinia) and an animated one stand still and plain: marked in step 8"""
import json
import math
import zlib

import cv2
import numpy as np

from ... import scene as S
from .. import rules as R
from ..world import ASSETS, World
from . import build
from .figure import Figure, look_of, picture, tree
from .show import Show

W, H = S.W, S.H                         # the game's window
EFFECTS = 0.20                          # our own effects' opacity: the user's setting in the game (small numbers are his too)
HIDDEN = 0.5                            # we while Dark Sight hides us (made up: not compared with the game)
FADE_S = 0.82                           # a new mob fades in (PLAN-tracker "Step 3b, try 2") ...
DIE_FADE_S = 0.18                       # ... and a dead one out at its pose's end
ACT0_S = 0.12                           # a throw's or a buff's first pose after its key (K1: 0.10-0.15)
SHOWN = 0.945                           # the share of the swing its poses fill (p_poses.py: about 0.567 s of 0.6)
FIGHTING_S = 5.0                        # the fighting stance after the last act or hit
WALK_FRAME_S, WALK_PX_S = 0.137, 162.5  # K1: a walk's picture at this speed; at another in proportion
STAND_FRAME_S, ALERT_FRAME_S = 0.5, 0.183       # K1
CLIMB_FRAME_PX = 30                     # px climbed a picture (0.25 s at our speed)
BLINK_S = 0.067                         # after a hit we are drawn dark and light in turn, as long as nothing can touch us
STAR_FRAME_S, HIT_FRAME_S = 0.03, 0.12
HAND = (-35, -28)                       # px: where the stars leave us, + = in front
CHEST = 28                              # px over a mob's feet: where they arrive
TAG_DOWN = 2                            # px from our feet to our name's plate, whose middle is under them (tools/sim/s2_place.py)
METER_S = 5.0                           # a meter stays over a mob we hit
METER, INSIDE = (52, 10), 46             # its box and the px of HP in it, as perception/meters.py measured it: green for what is left, red for what is lost ...
LOST_S = 2.0                            # ... which fades to black
METER_UP, NUMBER_UP = 30, 48            # px over a mob's body, over its head
TOLD_UP = (10, 60)                      # px: a hit on us, left of us and over our feet
SMALL = 0.75                            # the small damage numbers: the client's pictures at this size
# px to the next digit at the client's size: the first picture set (big), the others, by set and digit (n_read.py)
ADVANCE = {0: (22, 16, 20, 20, 22, 20, 22, 20, 22, 22), 1: (26, 18, 24, 24, 26, 24, 26, 24, 26, 26), 2: (26, 18, 24, 23, 26, 24, 26, 23, 25, 26), 3: (30, 20, 28, 28, 30, 27, 30, 28, 29, 30)}
DIGITS = ("NoRed0", "NoRed1", "NoCri0", "NoCri1", "NoViolet0", "NoViolet1")
BIG = {"red": 1, "cri": 3, "violet": 5}                 # a number's first digit is of this set, the others of the one before it
RISE_PX_S, STAY_S, OUT_S, SECOND_UP = 31.0, 0.38, 0.95, 30        # a number rises, stays, fades until; the second star's stands higher
SWINGS = ("swingO1", "swingO2", "swingO3")              # a claw's three (seen on 34 throws: 15, 8, 11)
POSES = ("stand1", "alert", "alert2", "walk1", "jump", "rope", "ladder", "prone", *SWINGS, "dead")


# ---- pictures ---------------------------------------------------------------------------------------------------------------
def pre(im: np.ndarray, a: float = 1.0) -> np.ndarray:
    """A picture as the client has it -> premultiplied BGRA, `a` its opacity."""
    if im.ndim == 2:
        im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGRA)
    if im.shape[2] == 3:
        im = np.dstack([im, np.full(im.shape[:2], 255, np.uint8)])
    al = im[..., 3:].astype(np.float32) * a
    return np.ascontiguousarray(np.concatenate([im[..., :3] * al / 255, al], 2).round().astype(np.uint8))


def _read(f) -> np.ndarray:
    im = cv2.imread(str(f), cv2.IMREAD_UNCHANGED)
    if im is None:
        raise FileNotFoundError(f)
    return im


def small(im: np.ndarray) -> np.ndarray:
    """A digit as the game shows it with small numbers on."""
    h, w = math.ceil(im.shape[0] * SMALL), math.ceil(im.shape[1] * SMALL)
    x, y = np.meshgrid(((np.arange(w) + .5) / SMALL - .5).astype(np.float32), ((np.arange(h) + .5) / SMALL - .5).astype(np.float32))
    return cv2.remap(im.astype(np.float32), x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT).round().astype(np.uint8)


def _numbered(node: dict) -> list:
    """The canvases of a node named 0, 1, 2 ..."""
    return [node[k] for k in sorted((k for k in node if k.isdigit()), key=int) if "$c" in node[k]]


def _ends(ms: list) -> np.ndarray:
    return np.cumsum(ms) / 1000.0


def frame_at(ends, t: float) -> int:
    """Which picture of an animation that goes round, t seconds into it."""
    return min(int(np.searchsorted(ends, t % ends[-1], side="right")), len(ends) - 1)


def plate_of(tag: np.ndarray) -> tuple:
    """A recorded name tag (grey, cut a few px round it) -> its dark plate: the first column, the one after the last, the first row."""
    def edge(v) -> int:                 # how many at the beginning are lighter than the plate
        lighter = v[:8] > np.median(v) + 10
        return int(lighter.argmin())
    t = tag.astype(np.float32)
    v = t[2:4].mean(0)                  # (the plate over the letters)
    left, right = edge(v), len(v) - edge(v[::-1])
    return left, right, edge(np.median(t[:5, left + 2:right - 2], 1))


class Back:
    """A background layer, or a run of them that move as one: a plane and where it stands for a camera."""

    def __init__(self, group: list, bounds: tuple):
        self.b = b = group[0]
        self.key, self.v = (b["rx"], b["ry"]), (b.get("mover") or {}).get("v", 0.0)
        shifts = [self._shift((x, y)) for x in bounds[:2] for y in bounds[2:]]
        anchor = self._shift((0, 0))
        self.U, self.V = -max(s[0] for s in shifts), -max(s[1] for s in shifts)
        w, h = W - min(s[0] for s in shifts) - self.U, H - min(s[1] for s in shifts) - self.V
        if self.v:                                              # it goes sideways: one period more than the window
            self.per = b["cx"] or b["size"][0]
            w, self.U = W + self.per, 0
        g = np.zeros((h, w, 4), np.float32)
        for q in group:
            im = _read(S.ROOT / "backs" / q["file"])
            im = pre(im[:, ::-1] if q["flip"] else im, q["a"] / 255.0).astype(np.float32)
            bx, by = S.back_pos(q, (0, 0))
            x, y = 0 if self.v else bx - anchor[0] - self.U, by - anchor[1] - self.V
            tx, ty = (q["cx"] or im.shape[1]) if q["type"] in S.H_TILED else None, (q["cy"] or im.shape[0]) if q["type"] in S.V_TILED else None
            for X in range(x % tx - tx, w, tx) if tx else (x,):
                for Y in range(y % ty - ty, h, ty) if ty else (y,):
                    x0, y0, x1, y1 = max(0, X), max(0, Y), min(w, X + im.shape[1]), min(h, Y + im.shape[0])
                    if x1 > x0 and y1 > y0:
                        s = im[y0 - Y:y1 - Y, x0 - X:x1 - X]
                        g[y0:y1, x0:x1] = g[y0:y1, x0:x1] * (1 - s[..., 3:] / 255.0) + s
        self.px = np.clip(g + .5, 0, 255).astype(np.uint8)

    def _shift(self, C) -> tuple:
        rx, ry = self.key
        return S.WOFF + int(rx * (int(C[0]) + S.WOFF) / 100), S.HOFF + int(ry * (int(C[1]) + S.HOFF) / 100)

    def at(self, C, t: float) -> tuple:
        x, y = self._shift(C)
        if self.v:                                              # (where it is when a map is entered is not known: here at its own x)
            u = int(C[1]) + S.HOFF                              # (its row is rounded in another way than a still layer's: neuro/scene.py `mover_pos`)
            y = S.HOFF + (1 if u >= 0 else -1) * math.floor(self.key[1] * abs(u) / 100)
            return int(self.v * t + self.b["x"] - C[0]) % self.per - self.per, y + self.V
        return x + self.U, y + self.V


class Art:
    def __init__(self, world: World):
        self.map_id, self.who = world.settings.map, world.sheet.name
        if not build.have(self.map_id):
            raise FileNotFoundError(f"no pictures of map {self.map_id} in {build.LOOK}: python -m neuro assets look {self.map_id}")
        self.sprites, self.planes = [], []
        m = json.loads((ASSETS / "maps" / str(self.map_id) / "map.json").read_text(encoding="utf-8"))
        self._scenery(world, m)
        self._places(world, m)
        self._mobs(world)
        self._character(world)
        self._effects(world)

    # ---- the store ------------------------------------------------------------------------------------------------------
    def _plane(self, px) -> int:
        self.planes.append(np.ascontiguousarray(px))
        return len(self.planes) - 1

    def _sprite(self, px) -> int:
        self.sprites.append(np.ascontiguousarray(px))
        return len(self.sprites) - 1

    def _one(self, node: dict, how=pre) -> tuple:
        """A canvas of the client -> (sprite, its origin)."""
        return self._sprite(how(picture(node["$c"][2]))), *node["origin"]

    def _both(self, im: np.ndarray, ox: int, oy: int) -> dict:
        """A picture looking left -> {-1: (sprite, origin), 1: the mirrored one}."""
        p = pre(im)
        return {-1: (self._sprite(p), ox, oy), 1: (self._sprite(p[:, ::-1]), im.shape[1] - ox, oy)}

    # ---- what is loaded -------------------------------------------------------------------------------------------------
    def _scenery(self, world: World, m: dict) -> None:
        b = R.shown(world.map.graph.bounds, W, H)
        reach = b["left"], max(b["left"], b["right"] - W), b["top"], max(b["top"], b["bottom"] - H)
        runs = []
        for q in json.loads((S.ROOT / str(self.map_id) / "scene.json").read_text(encoding="utf-8"))["backs"]:
            k = (q["rx"], q["ry"], q["front"]) if not q.get("mover") and not q["blend"] else None
            if k and runs and runs[-1][0] == k:
                runs[-1][1].append(q)
            else:
                runs.append((k, [q]))
        self.backs = []
        for _, group in runs:
            q = Back(group, reach)
            q.plane, q.front = self._plane(q.px), bool(group[0]["front"])
            self.backs.append(q)
        d, look = build.LOOK / "maps" / str(self.map_id), build.load(self.map_id)
        self.layers = {L: [("c", self._plane(_read(d / v[0])), v[1] + look["x0"], v[2] + look["y0"]) if what == "c" else
                           ("a", [(self._sprite(pre(_read(d / f))), x, y) for f, x, y, _ in v], _ends([e[3] for e in v])) for what, v in items] for L, items in look["layers"]}
        frames = json.loads((build.LOOK / "portal" / "portal.json").read_text(encoding="utf-8"))
        self.portal = [(self._sprite(pre(_read(build.LOOK / "portal" / f))), ox, oy) for f, ox, oy, _ in frames]
        self.portal_ends, self.portals = _ends([e[3] for e in frames]), look["portals"]

    def _places(self, world: World, m: dict) -> None:
        """Which layer a floor and a rope are on."""
        fh = m["footholds"]
        fh = [f for f in (fh.values() if isinstance(fh, dict) else fh) if f["x1"] != f["x2"]]
        self.floor_layer = {}
        for i, f in world.map.terrain.floors.items():
            x = (f.left + f.right) / 2
            on = [(abs(q["y1"] + (q["y2"] - q["y1"]) * (x - q["x1"]) / (q["x2"] - q["x1"]) - f.y(x)), q["layerId"]) for q in fh if min(q["x1"], q["x2"]) <= x <= max(q["x1"], q["x2"])]
            self.floor_layer[i] = min(on)[1] if on else 7
        self.ropes = {int(r["x"]): (min(r["page"], 7), bool(r["isLadder"])) for r in m["ladderRopes"]}

    def _mobs(self, world: World) -> None:
        """{kind: {action: ([({way: picture}, its body's left top, right bottom)], when each ends)}}, and how high its head is."""
        self.mob, self.head = {}, {}
        for k, m in world.map.files.items():
            book, link = {}, m.get("link")
            for action, frames in m["frames"].items():
                v = []
                for f in frames:
                    names, (at, _, i) = [f["file"]], str(f.get("_inlink") or "").partition("/")
                    if i.isdigit():
                        names.append(m["frames"][at][int(i)]["file"])
                    im = None
                    for who in (k, link):
                        for name in names if who else ():
                            q = cv2.imread(str(ASSETS / "mobs" / str(who) / name), cv2.IMREAD_UNCHANGED)
                            if im is None and q is not None and min(q.shape[:2]) > 1:       # (a linked frame's own picture is 1 px)
                                im = q
                    if im is not None:
                        v.append((self._both(im, *f["origin"]), f.get("lt") or [-25, -40], f.get("rb") or [25, 0], int(f.get("delay") or 100)))
                if v:
                    book[action] = [e[:3] for e in v], _ends([e[3] for e in v])
            self.mob[k] = book
            self.head[k] = -next((f["head"][1] for a in ("stand", "move", "fly") for f in m["frames"].get(a, ()) if f.get("head")), -45)

    def _character(self, world: World) -> None:
        prof, figure, self.pose = world.sheet.prof, Figure(look_of(world.sheet)["ids"]), {}
        for a in POSES:
            v = []
            for n in figure.frames(a):
                p = figure.frame(a, n)
                v.append((self._both(p.px, *p.feet), p.delay))
            self.pose[a] = [(b,) for b, _ in v], _ends([d for _, d in v])
        self.dark = {}                                          # sprite -> the dark one, blinking
        for v, _ in self.pose.values():
            for sp, _, _ in (q for (b,) in v for q in b.values()):
                q = self.sprites[sp].copy()
                q[..., :3] //= 2
                self.dark[sp] = self._sprite(q)
        t = prof.self_tag().astype(np.float32)                  # his name tag as recorded (grey): its letters; the plate is black at 0.55 (K1)
        left, right, top = plate_of(t)
        ink = np.clip((t[top:, left:right] - 90) / 130, 0, 1)
        q = np.dstack([ink * 255] * 3 + [255 * np.maximum(ink, 0.55)]).round().astype(np.uint8)
        q[[0, 0, -1, -1], [0, -1, 0, -1]] = 0
        self.tag = self._sprite(q)

    def _effects(self, world: World) -> None:
        prof, skills = world.sheet.prof, world.sheet.skills
        of = lambda name: tree(f"Skill/{int(prof.skill_data(name, skills)['id']):07d}")  # noqa: E731
        self.star = {q.id: [self._one(c) for c in _numbered(tree(f"Item/stars/{q.id:08d}"))] for q in world.sheet.stars}
        self.hit = [self._one(c) for c in _numbered(of(world.sheet.attack).get("hit", {}).get("0", {}))]
        arc = tree(f"Afterimage/{prof.weapon_type}")["0"]       # the light a swing leaves: the last picture of each
        self.arc = {a: next(self._both(picture(c["$c"][2]), *c["origin"]) for q in arc[a].values() if isinstance(q, dict) for c in _numbered(q)[-1:]) for a in SWINGS if a in arc}
        self.buff, self.buff_pose, self.hide = {}, {}, None if world.sheet.hide is None else world.sheet.hide[0]
        for name in world.sheet.buffs:
            t = of(name)
            fr = _numbered(t.get("effect") or {})
            if fr:
                self.buff[name] = [self._both(picture(c["$c"][2]), *c["origin"]) for c in fr], _ends([c.get("delay", 100) for c in fr])
            a = (t.get("action") or {}).get("0")
            self.buff_pose[name] = a if a in self.pose else "alert2"
        eff, tomb = tree("Effect/BasicEff"), tree("Effect/Tomb")
        shrunk = lambda c: (self._one(c, lambda im: small(pre(im)))[0], round(c["origin"][0] * SMALL), round(c["origin"][1] * SMALL))  # noqa: E731
        self.digit = {i: [shrunk(c) for c in _numbered(eff[name])] for i, name in enumerate(DIGITS)}
        self.miss = {"red": shrunk(eff["NoRed0"]["Miss"]), "violet": shrunk(eff["NoViolet0"]["Miss"])}
        self.miss["cri"] = self.miss["red"]
        self.tomb = [self._one(c) for c in _numbered(tomb["land"])[:1] or _numbered(tomb["fall"])[-1:]]
        w, h = METER
        self.meters, self.lost = [], []                         # by how many px are green: the box, and the red that lies in it
        for g in range(INSIDE + 1):
            q = np.zeros((h, w, 4), np.uint8)
            q[..., 3] = 255
            q[1, 1:w - 1] = q[h - 2, 1:w - 1] = 255
            q[1:h - 1, 1] = q[1:h - 1, w - 2] = 255
            q[3:6, 3:3 + g] = (0, 255, 0, 255)
            q[6, 3:3 + g] = (0, 160, 0, 255)
            self.meters.append(self._sprite(q))
            q = np.zeros((4, max(1, INSIDE - g), 4), np.uint8)
            q[:3, :INSIDE - g], q[3:, :INSIDE - g] = (0, 0, 220, 255), (0, 0, 150, 255)
            self.lost.append(self._sprite(q))

    # ---- one picture ----------------------------------------------------------------------------------------------------
    def compose(self, show: Show) -> list:
        s = show.w.state()
        return self._all(show.view(), s.t, s, show)

    def scenery(self, C: tuple, t: float) -> list:
        """The map alone, seen from the corner C."""
        return self._all(C, t, None, None)

    def _all(self, C: tuple, t: float, s, show) -> list:
        cx, cy = C
        out, over, on = [("p", b.plane, *b.at(C, t)) for b in self.backs if not b.front], [], {}
        for m in s.mobs if s else ():
            on.setdefault(self.floor_layer[m.node], []).append(m)
        ours = self._layer_of(show, s.us) if s else None
        for L in range(8):
            for q in self.layers.get(L, ()):
                if q[0] == "c":
                    out.append(("p", q[1], q[2] - cx, q[3] - cy))
                else:
                    sp, x, y = q[1][frame_at(q[2], t)]
                    out.append(("s", sp, x - cx, y - cy, 1.0))
            for m in on.get(L, ()):
                self._mob(m, t, cx, cy, out, over)
            if L == ours:
                self._us(show, s.us, math.floor(s.us.x) - cx, math.floor(s.us.y) - cy, out)
        out += [("p", b.plane, *b.at(C, t)) for b in self.backs if b.front]
        if self.portals:
            sp, ox, oy = self.portal[frame_at(self.portal_ends, t)]
            out += [("s", sp, x - cx - ox, y - cy - oy, 1.0) for x, y in self.portals]
        if s:
            out.append(("s", self.tag, math.floor(s.us.x) - cx - self.sprites[self.tag].shape[1] // 2, math.floor(s.us.y) - cy + TAG_DOWN, 1.0))
            out += over
            self._short_lived(show, s, cx, cy, out)
        return out

    def boxes_of_portals(self, C: tuple) -> list:
        """The window's boxes the portals' pictures are in."""
        r = []
        for x, y in self.portals:
            for sp, ox, oy in self.portal:
                h, w = self.sprites[sp].shape[:2]
                r.append((x - C[0] - ox, y - C[1] - oy, x - C[0] - ox + w, y - C[1] - oy + h))
        return r

    def _layer_of(self, show: Show, us) -> int:
        """On a rope its layer; else the floor's we stood on last."""
        if us.place == "rope":
            return self.ropes[int(show.w.map.terrain.ropes[-1 - us.node].x)][0]
        return self.floor_layer[us.floor]

    def mob_pose(self, m, t: float) -> tuple:
        """-> (action, which picture, opacity)."""
        book = self.mob[m.kind]
        a = {"die": "die1", "hit": "hit1", "hop": "jump", "walk": "move", "fly": "fly"}.get(m.does, "stand")
        a = a if a in book else next(b for b in ("stand", "move", "fly") if b in book)
        frames, ends = book[a]
        if m.does == "die" and a == "die1":
            u = t - m.died
            return a, min(int(np.searchsorted(ends, u, side="right")), len(frames) - 1), min(1.0, max(0.0, (ends[-1] - u) / DIE_FADE_S))
        grown = 1.0 if m.born == 0.0 else min(1.0, (t - m.born) / FADE_S)       # (the ones there from the start are there)
        return a, frame_at(ends, t - m.since + (m.id * 0.37 % 1.0 if m.since == m.born else 0.0)), grown

    def _mob(self, m, t: float, cx: int, cy: int, out: list, over: list) -> None:
        X, Y = math.floor(m.x) - cx, math.floor(m.y) - cy
        if not (-150 < X < W + 150 and -50 < Y < H + 150):
            return
        a, i, opacity = self.mob_pose(m, t)
        if opacity <= 0:
            return
        pic, lt, rb = self.mob[m.kind][a][0][i]
        sp, ox, oy = pic[m.facing]
        out.append(("s", sp, X - ox, Y - oy, opacity))
        if m.does != "die" and m.meter is not None and t - m.meter_at < METER_S:
            left, right = (lt[0], rb[0]) if m.facing < 0 else (-rb[0], -lt[0])
            g, x, y = max(1, min(INSIDE, round(INSIDE * m.meter / m.hp_max))), X + (left + right) // 2 - METER[0] // 2, Y + lt[1] - METER_UP
            over += [("s", self.meters[g], x, y, 1.0), ("s", self.lost[g], x + 3 + g, y + 3, max(0.0, 1.0 - (t - m.meter_at) / LOST_S))]

    # ---- we ---------------------------------------------------------------------------------------------------------------
    def our_pose(self, show: Show, us) -> tuple:
        """-> (action, which picture, the way he looks, the arc's age or None)."""
        t, w = show.t, show.w
        if us.dead <= t:
            return "dead", 0, us.facing, None
        if us.place == "rope":
            return "ladder" if self.ropes[int(w.map.terrain.ropes[-1 - us.node].x)][1] else "rope", int(abs(us.y) // CLIMB_FRAME_PX) % 2, -1, None
        act = next((a for a in reversed(show.acts) if a.t + ACT0_S <= t), None)
        if act is not None:
            throw = act.name == "throw"
            a = SWINGS[zlib.crc32(f"{w.seed}/{act.cast or act.t}".encode()) % 3] if throw else self.buff_pose.get(act.name, "alert2")
            frames, ends = self.pose[a]
            u, shown = t - act.t - ACT0_S, (act.until - act.t) * (SHOWN if throw else 1.0)
            if u < shown:
                i = min(int(np.searchsorted(ends, u / shown * ends[-1], side="right")), len(frames) - 1)
                age = u - (ends[-2] if len(ends) > 1 else 0.0) * shown / ends[-1]
                return a, i, act.facing, age if throw and i == len(frames) - 1 else None
        if us.place == "air":
            return "jump", 0, us.facing, None
        if us.does == "prone":
            return "prone", 0, us.facing, None
        if us.does == "walk":
            return "walk1", int((t - us.since) / (WALK_FRAME_S * WALK_PX_S / w.now.walk)) % 4, us.facing, None
        if act is not None and t - act.t < FIGHTING_S or t - us.hurt_at < FIGHTING_S:
            return "alert", int((t - us.since) / ALERT_FRAME_S) % 3, us.facing, None
        return "stand1", (0, 1, 2, 1)[int((t - us.since) / STAND_FRAME_S) % 4], us.facing, None           # K1: there and back

    def _us(self, show: Show, us, X: int, Y: int, out: list) -> None:
        t = show.t
        a, i, way, arc = self.our_pose(show, us)
        sp, ox, oy = self.pose[a][0][i][0][way]
        if a == "dead":                                         # his stone falls, he floats over it
            q = self.tomb[0]
            out.append(("s", q[0], X - q[1], Y - q[2] - round(300 * max(0.0, 0.5 - (t - us.dead)) / 0.5), 1.0))
            out.append(("s", sp, X - ox, Y - oy - 40 - round(6 * math.sin(2 * t)), 0.7))
            return
        if arc is not None and arc < 0.2 and a in self.arc:
            q = self.arc[a][way]
            out.append(("s", q[0], X - q[1], Y - q[2], EFFECTS * (1 - arc / 0.2)))
        dark = t - us.hurt_at < R.TOUCH_S and int(t / BLINK_S) % 2
        out.append(("s", self.dark[sp] if dark else sp, X - ox, Y - oy, HIDDEN if self.hide in us.buffs else 1.0))
        for act in show.acts:
            fr = self.buff.get(act.name)
            if fr is not None and 0 <= t - act.t < fr[1][-1]:
                q = fr[0][frame_at(fr[1], t - act.t)][act.facing]
                out.append(("s", q[0], X - q[1], Y - q[2], EFFECTS))

    # ---- stars, hits, numbers ---------------------------------------------------------------------------------------------
    def _short_lived(self, show: Show, s, cx: int, cy: int, out: list) -> None:
        t, mobs = s.t, {m.id: m for m in s.mobs}
        for f in show.flights:
            if t >= f.lands[-1]:
                continue
            x, y = f.x + HAND[0] * f.facing, f.y + HAND[1]
            m = mobs.get(f.mob)
            tx, ty = (m.x, m.y - CHEST) if m is not None else (f.x + f.facing * f.distance, y)
            pics = self.star[f.star]
            for lands in sorted(set(f.lands)):
                leaves = f.t + lands - f.lands[0]
                if leaves <= t < lands:
                    u, (sp, ox, oy) = (t - leaves) / (lands - leaves), pics[int(t / STAR_FRAME_S) % len(pics)]
                    out.append(("s", sp, round(x + (tx - x) * u) - cx - ox, round(y + (ty - y) * u) - cy - oy, EFFECTS))
        for at, x, y in show.puffs:
            i = int((t - at) / HIT_FRAME_S)
            if 0 <= i < len(self.hit):
                sp, ox, oy = self.hit[i]
                out.append(("s", sp, round(x) - cx - ox, round(y) - CHEST - 4 - cy - oy, EFFECTS))
        for n in show.numbers:
            u = t - n.t
            if 0 <= u < OUT_S:
                x, y = (n.x - TOLD_UP[0], n.y - TOLD_UP[1]) if n.kind is None else (n.x, n.y - self.head[n.kind] - NUMBER_UP)
                self._number(out, x - cx, y - cy - (SECOND_UP if n.nr == 2 else 0) - RISE_PX_S * u, n.value, n.colour, 1.0 if u < STAY_S else (OUT_S - u) / (OUT_S - STAY_S))

    def _number(self, out: list, x: float, y: float, value, colour: str, opacity: float) -> None:
        if value is None:
            sp, ox, oy = self.miss[colour]
            out.append(("s", sp, round(x) - ox, round(y) - oy, opacity))
            return
        big, ds = BIG[colour], [int(c) for c in str(value)]
        step = [ADVANCE[(big if i == 0 else big - 1) % 4][d] * SMALL for i, d in enumerate(ds)]
        X = x - sum(step) / 2
        for i, d in enumerate(ds):
            sp, ox, oy = self.digit[big if i == 0 else big - 1][d]
            out.append(("s", sp, round(X), round(y) - oy + (2 if i % 2 else 0) - (1 if i == 0 else 0), opacity))
            X += step[i]


