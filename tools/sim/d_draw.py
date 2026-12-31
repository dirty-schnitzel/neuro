"""Letter d: the simulator's picture, 1366 x 768 as the game's window, from the client's files.

    art = Art(setup)                       every picture a map and a character need, premultiplied (numpy); map layers cached in <out>/d/maps/<id>/
    cmds = art.compose(world)              what is on the picture now: a list of commands, no drawing library in it
    Raster(art).draw(cmds) -> QImage       (a) QPainter on a QImage: no GPU
    Gl(art).draw(cmds); .image()           (b) QPainter on an OpenGL framebuffer, sprites by drawPixmapFragments out of one atlas

COMMANDS  ("p", plane, x, y)  a big picture with its corner at (x, y) of the window | ("s", sprite, x, y, opacity)  a sprite with its corner at (x, y)
ORDER     the background layers; for every layer of the map a mob can stand on: its scenery (animated objects at their moment), its mobs, our character when he is on it; the
          scenery over the last; the front background layers; portals; name tag, meters, stars, hit pictures, numbers; the status line
WHERE FROM  the background's formula: neuro/scene.py's docstring, its known layers of one parallax drawn once into one plane as it does; sprites: assets/mcw/mobs; the character: p_look.py;
          the meter: perception/meters.py; the numbers: n_read.py's advance and 0.75 sampling, N's motion; our own effects at EFFECTS opacity (the user's game setting is 20 %; the arc measured 0.17)
"""
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p_look  # noqa: E402
import d_world as D  # noqa: E402
from neuro import scene as S  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\d")
EXPORT = Path(r"C:\Users\Yoav\dev\cw-data\export")
p_look.ROOT = OUT / "client"                                                    # (p's export + the look items of the two thieves)
VW, VH, PLAY = 1366, 768, 768         # (the scenery goes on under the game's own status bar, which is only 796 px wide)
PANEL = (284, 700, 796, 68)             # where the game has its status bar
MARK = (8, 8, 330, 46)                  # where the game has its minimap
EFFECTS = 0.20
LOOKS = {"Beeperz": "00002000,00012000,00020000,00030000,01057037,01007102,01072038,01082037,01472001",          # p_gear.py
         "Neuralz": "00002000,00012000,00030027,00020001,01040001,01060001,01072000,01002000,01472022",          # p/wear_N.json
         "JenkinsJob2": "00002000,00012000,00030027,00020001,01040003,01060001,01072000,01472022"}               # p/wear_J.json
STAR = "02070001"                       # what flies on K1 (cast 177, d/star_kind.png: the picture, less its background, beside the eleven of the client)
ACT0 = 0.12                             # s: a throw's first pose after its key (K1: 0.10-0.15)
ADV = {0: (22, 16, 20, 20, 22, 20, 22, 20, 22, 22), 1: (26, 18, 24, 24, 26, 24, 26, 24, 26, 26),
       2: (26, 18, 24, 23, 26, 24, 26, 23, 25, 26), 3: (30, 20, 28, 28, 30, 27, 30, 28, 29, 30)}        # n_read.py: px to the next digit at normal size


def pre(im: np.ndarray, a: float = 1.0) -> np.ndarray:
    """Straight BGRA -> premultiplied."""
    if im.ndim == 2:
        im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGRA)
    if im.shape[2] == 3:
        im = np.dstack([im, np.full(im.shape[:2], 255, np.uint8)])
    al = im[..., 3:].astype(np.float32) * a
    return np.ascontiguousarray(np.concatenate([im[..., :3] * al / 255, al], 2).round().astype(np.uint8))


def rgba(f) -> np.ndarray:
    im = cv2.imread(str(f), cv2.IMREAD_UNCHANGED)
    if im is None:
        raise FileNotFoundError(f)
    return im


def small(im: np.ndarray) -> np.ndarray:
    """The game's SMALL damage numbers (n_read.three_quarters): premultiplied in, premultiplied out."""
    h, w = math.ceil(im.shape[0] * .75), math.ceil(im.shape[1] * .75)
    x, y = np.meshgrid(((np.arange(w) + .5) / .75 - .5).astype(np.float32), ((np.arange(h) + .5) / .75 - .5).astype(np.float32))
    return cv2.remap(im.astype(np.float32), x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT).round().astype(np.uint8)


# ---------------------------------------------------------------------------------------------------- the map, once
def build_map(map_id: int) -> dict:
    """<out>/d/maps/<id>: every layer's scenery as pictures with what is animated apart. layers.json: [[layer, [["c", file] | ["a", [[file, x, y, ms] ...]] ...]] ...], portals."""
    d = OUT / "maps" / str(map_id)
    if (d / "layers.json").exists():
        return json.loads((d / "layers.json").read_text(encoding="utf-8"))
    from neuro.gamedata import load_xml
    d.mkdir(parents=True, exist_ok=True)
    img = load_xml(next((EXPORT / "Map").glob(f"Map?/{map_id:09d}.img.xml")))
    meta = json.loads((S.ROOT / str(map_id) / "scene.json").read_text(encoding="utf-8"))
    x0, y0, w, h = (meta[k] for k in ("x0", "y0", "w", "h"))
    parts, out, n = S._Parts(EXPORT, load_xml), [], 0

    def close(canvas, items):
        nonlocal n
        if canvas is not None and canvas[..., 3].any():
            cv2.imwrite(str(d / f"c{n}.png"), np.clip(canvas + .5, 0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 3])
            items.append(["c", f"c{n}.png"])
            n += 1
        return np.zeros((h, w, 4), np.float32)
    for layer in range(8):
        lay, items, canvas = img.get(str(layer)) or {}, [], np.zeros((h, w, 4), np.float32)
        objs = []
        for o in (lay.get("obj") or {}).values():
            if isinstance(o, dict) and o.get("oS"):
                path = [o.get("l0"), o.get("l1"), o.get("l2")]
                fr = parts.frames("Obj", o["oS"], path)
                if fr:
                    objs.append((o.get("z", 0), o.get("zM", 0), o, fr, path))
        objs.sort(key=lambda t: (t[0], t[1]))
        for _, _, o, fr, path in objs:
            ps = []
            for im, (ox, oy), _ in fr:
                if o.get("f", 0):
                    im, ox = im[:, ::-1], im.shape[1] - ox
                ps.append((im, int(o.get("x", 0)) - ox, int(o.get("y", 0)) - oy))
            if len(ps) == 1:
                S._over(canvas, ps[0][0], ps[0][1] - x0, ps[0][2] - y0)
                continue
            canvas = close(canvas, items)
            node, a = parts.node("Obj", o["oS"], path), []
            for i, (im, x, y) in enumerate(ps):
                cv2.imwrite(str(d / f"a{n}_{i}.png"), im)
                a.append([f"a{n}_{i}.png", x, y, int((node.get(str(i)) or {}).get("delay") or 100)])
            n += 1
            items.append(["a", a])
        ts, tiles = (lay.get("info") or {}).get("tS"), []
        for t in (lay.get("tile") or {}).values():
            if isinstance(t, dict) and ts:
                fr = parts.frames("Tile", ts, [t.get("u"), t.get("no")])
                if fr:
                    tiles.append((fr[0][2] if fr[0][2] else t.get("zM", 0), t.get("zM", 0), t, fr[0]))
        tiles.sort(key=lambda t: (t[0], t[1]))
        for _, _, t, (im, (ox, oy), _) in tiles:
            S._over(canvas, im, int(t.get("x", 0)) - ox - x0, int(t.get("y", 0)) - oy - y0)
        close(canvas, items)
        if items:
            out.append([layer, items])
    # the visible portals (MapHelper.img/portal/game/pv)
    pv, node = EXPORT / "Map" / "MapHelper" / "png" / "portal" / "game" / "pv" / "default", load_xml(EXPORT / "Map" / "MapHelper.img.xml")
    for k in ("portal", "game", "pv", "default"):
        node = node.get(k) or {}
    files = sorted(pv.rglob("*.png"), key=lambda p: int(p.stem))
    frames = []
    for f in files:
        q = node
        for k in f.relative_to(pv).with_suffix("").parts:
            q = q.get(k) or {}
        frames.append([str(f), *[int(v) for v in (q.get("origin") or (0, 0))], int(q.get("delay") or 100)])
    m = json.loads((D.ASSETS / "maps" / str(map_id) / "map.json").read_text(encoding="utf-8"))
    r = {"x0": x0, "y0": y0, "w": w, "h": h, "layers": out, "portal": frames, "portals": [[p["x"], p["y"]] for p in m["portals"] if p["type"] == 2]}
    (d / "layers.json").write_text(json.dumps(r), encoding="utf-8")
    return r


class Back:
    """A background layer, or a run of them that move as one: a plane (premultiplied) and where it stands for a camera."""

    def __init__(self, group: list, bounds: tuple):
        self.b = b = group[0]
        self.key, self.v = (b["rx"], b["ry"]), (b.get("mover") or {}).get("v", 0.0)
        cams = [(cx, cy) for cx in bounds[:2] for cy in bounds[2:]]
        self.anchor = self._shift((0, 0))
        sh = [self._shift(c) for c in cams]
        self.U, self.V = -max(s[0] for s in sh), -max(s[1] for s in sh)
        w, h = VW - min(s[0] for s in sh) - self.U, PLAY - min(s[1] for s in sh) - self.V
        if self.v:                                                              # a mover: one period more, its place taken modulo
            self.per = b["cx"] or b["size"][0]
            w = VW + self.per
            self.U = 0
        g = np.zeros((h, w, 4), np.float32)
        for q in group:
            im = rgba(S.ROOT / "backs" / q["file"])
            im = pre(im[:, ::-1] if q["flip"] else im, q["a"] / 255.0).astype(np.float32)
            bx, by = S.back_pos(q, (0, 0))
            x, y = (0 if self.v else bx - self.anchor[0] - self.U), by - self.anchor[1] - self.V
            tx, ty = (q["cx"] or im.shape[1]) if q["type"] in S.H_TILED else None, (q["cy"] or im.shape[0]) if q["type"] in S.V_TILED else None
            for X in (range(x % tx - tx, w, tx) if tx else (x,)):
                for Y in (range(y % ty - ty, h, ty) if ty else (y,)):
                    a, c, e, f = max(0, X), max(0, Y), min(w, X + im.shape[1]), min(h, Y + im.shape[0])
                    if e > a and f > c:
                        s = im[c - Y:f - Y, a - X:e - X]
                        g[c:f, a:e] = g[c:f, a:e] * (1 - s[..., 3:] / 255.0) + s
        self.px = np.clip(g + .5, 0, 255).astype(np.uint8)

    def _shift(self, C) -> tuple:
        rx, ry = self.key
        return S.WOFF + int(rx * (int(C[0]) + S.WOFF) / 100), S.HOFF + int(ry * (int(C[1]) + S.HOFF) / 100)

    def at(self, C, t: float) -> tuple:
        sx, sy = self._shift(C)
        if self.v:                                                              # (its place on the map at the start is made up: the game's is not known without a frame)
            return int(self.v * t + self.b["x"] - C[0]) % self.per - self.per, sy + self.V
        return sx + self.U, sy + self.V


class Art:
    def __init__(self, setup):
        self.s, self.sprites, self.planes, self.names = setup, [], [], {}
        m = json.loads((D.ASSETS / "maps" / str(setup.map_id) / "map.json").read_text(encoding="utf-8"))
        vr, self.map = m["vrBounds"], build_map(setup.map_id)
        meta = json.loads((S.ROOT / str(setup.map_id) / "scene.json").read_text(encoding="utf-8"))
        bounds = vr["left"], max(vr["left"], vr["right"] - VW), vr["top"], max(vr["top"], vr["bottom"] - VH)
        runs = []
        for b in meta["backs"]:
            k = (b["rx"], b["ry"], b["front"]) if not b.get("mover") and not b["blend"] else None
            if k and runs and runs[-1][0] == k:
                runs[-1][1].append(b)
            else:
                runs.append((k, [b]))
        self.backs = [(Back(g, bounds), g[0]["front"]) for _, g in runs]
        for b, _ in self.backs:
            b.id = self._plane(b.px)
        d = OUT / "maps" / str(setup.map_id)
        self.layers = {}
        for L, items in self.map["layers"]:
            q = self.layers[L] = []
            for what, v in items:
                if what == "c":
                    q.append(("c", self._plane(rgba(d / v))))
                else:
                    q.append(("a", [(self._sprite(pre(rgba(d / f))), x, y) for f, x, y, _ in v], np.cumsum([e[3] for e in v]) / 1000.0))
        self.portal = [(self._sprite(pre(rgba(f))), ox, oy) for f, ox, oy, _ in self.map["portal"]]
        self.portal_t = np.cumsum([e[3] for e in self.map["portal"]]) / 1000.0
        fh = [f for f in m["footholds"].values() if f["x1"] != f["x2"]]
        self.floor_layer = {}
        for i, f in setup.map.floors.items():
            x = (f.left + f.right) / 2
            on = [q for q in fh if min(q["x1"], q["x2"]) <= x <= max(q["x1"], q["x2"])]
            y = lambda q: q["y1"] + (q["y2"] - q["y1"]) * (x - q["x1"]) / (q["x2"] - q["x1"])  # noqa: E731, B023
            self.floor_layer[i] = min(on, key=lambda q: abs(y(q) - f.y(x)))["layerId"] if on else 7
        self.rope_layer = {(r["x"]): (r["page"], r["isLadder"]) for r in m["ladderRopes"]}
        self._mobs()
        self._character()
        self._effects()
        self.anim, self.us_layer, self.us_since, self.tags = {}, 0, ("stand1", 0.0), []

    # ---- the store
    def _plane(self, px) -> int:
        self.planes.append(np.ascontiguousarray(px))
        return len(self.planes) - 1

    def _sprite(self, px) -> int:
        self.sprites.append(np.ascontiguousarray(px))
        return len(self.sprites) - 1

    def _both(self, im, ox, oy) -> tuple:
        """The picture as the client stores it (looking left) and mirrored: {-1: (sprite, ox, oy), 1: ...}."""
        p = pre(im)
        return {-1: (self._sprite(p), ox, oy), 1: (self._sprite(p[:, ::-1]), im.shape[1] - ox, oy)}

    def _mobs(self) -> None:
        self.mob = {}
        for k in self.s.kinds:
            d = D.ASSETS / "mobs" / str(k)
            m = json.loads((d / "mob.json").read_text(encoding="utf-8"))
            link, fr = m.get("link"), {}
            for a, frames in m["frames"].items():
                v = []
                for f in frames:
                    im, src = None, [(k, f["file"])]
                    t, _, i = str(f.get("_inlink") or "").partition("/")
                    if i.isdigit():
                        src.append((k, m["frames"][t][int(i)]["file"]))
                    for who in (k, link):
                        for _, nm in src if who else []:
                            q = cv2.imread(str(D.ASSETS / "mobs" / str(who) / nm), -1)
                            if q is not None and min(q.shape[:2]) > 1:
                                im = q
                                break
                        if im is not None:
                            break
                    if im is None:
                        continue
                    lt, rb = f.get("lt") or [-25, -40], f.get("rb") or [25, 0]
                    v.append((self._both(im, *f["origin"]), int(f.get("delay") or 100) / 1000.0, lt, rb))
                if v:
                    fr[a] = v, np.cumsum([e[1] for e in v])
            self.mob[k] = fr

    def _character(self) -> None:
        self.look = p_look.Look(LOOKS[self.s.who].split(","))
        self.pose = {}
        for a in ("stand1", "alert", "alert2", "walk1", "jump", "rope", "ladder", "prone", "swingO1", "swingO2", "swingO3", "stabO1", "stabO2", "dead"):
            v = []
            for n in self.look.frames(a):
                p = self.look.frame(a, n)
                b = self._both(p.px, p.feet[0] + 1, p.feet[1] + 1)
                b[1] = (b[1][0], p.px.shape[1] - p.feet[0] + 1, b[1][2])         # (1 px left for both ways he looks)
                v.append((b, p.delay / 1000.0))    # (+1: the game draws him 1 px left and up of the tracker's feet: p's match.json, 55 of 55)
            self.pose[a] = v, np.cumsum([e[1] for e in v])
        self.dark = {}                                                          # as he blinks after a hit
        for v, _ in self.pose.values():
            for b, _ in v:
                for sp, _, _ in b.values():
                    q = self.sprites[sp].copy()
                    q[..., :3] //= 2
                    self.dark[sp] = self._sprite(q)
        # his name tag: the recording's own picture (profiles/<name>_tag.npy, grey)
        t = np.load(D.W.ROOT / "profiles" / self.s.prof.tag, allow_pickle=True)
        ink = np.clip((t.astype(np.float32) - 90) / 130, 0, 1)                      # its letters; the plate is black at 0.55 (seen on K1 over grey stone)
        q = np.dstack([ink * 255] * 3 + [255 * np.maximum(ink, 0.55)]).round().astype(np.uint8)
        q[[0, 0, -1, -1], [0, -1, 0, -1]] = 0
        self.tag = self._sprite(q), t.shape[1], t.shape[0]

    def _effects(self) -> None:
        j = lambda f: json.loads((p_look.ROOT / f"{f}.json").read_text(encoding="utf-8"))  # noqa: E731
        pic = lambda c: rgba(p_look.ROOT / c["$c"][2])  # noqa: E731
        num = lambda d: [d[k] for k in sorted((k for k in d if k.isdigit()), key=int) if "$c" in d[k]]  # noqa: E731
        self.star = [(self._sprite(pre(pic(c))), *c["origin"]) for c in num(j(f"Item/stars/{STAR}"))]
        s7 = j("Skill/4001003")
        self.hit = [(self._sprite(pre(pic(c))), *c["origin"]) for c in num(s7["hit"]["0"])]
        arc = j("Afterimage/swordOL")["0"]
        self.arc = {a: next(self._both(pic(c), *c["origin"]) for fr in v.values() if isinstance(fr, dict) for c in num(fr)[-1:]) for a, v in arc.items() if a in self.pose}
        self.buff = {}
        for s in self.s.prof.skills:
            f = p_look.ROOT / "Skill" / f"{s.name and self._skill_id(s.name):07d}.json" if s.use == "buff" else None
            if f is not None and f.exists():
                fr = num(json.loads(f.read_text(encoding="utf-8"))["effect"])
                self.buff[s.name] = [self._both(pic(c), *c["origin"]) for c in fr], np.cumsum([c.get("delay", 100) for c in fr]) / 1000.0
        B, self.digit = j("Effect/BasicEff"), {}
        for name, i in (("NoRed0", 0), ("NoRed1", 1), ("NoCri0", 2), ("NoCri1", 3), ("NoViolet0", 4), ("NoViolet1", 5)):
            self.digit[i] = [(self._sprite(small(pre(pic(c)))), round(c["origin"][0] * .75), round(c["origin"][1] * .75)) for c in num(B[name])]
        self.miss = {k: (self._sprite(small(pre(pic(B[n]["Miss"])))), round(B[n]["Miss"]["origin"][0] * .75), round(B[n]["Miss"]["origin"][1] * .75)) for k, n in (("red", "NoRed0"), ("violet", "NoViolet0"))}
        T = j("Effect/Tomb")
        self.tomb = [(self._sprite(pre(pic(c))), *c["origin"]) for c in num(T["land"])[:1] or num(T["fall"])[-1:]]
        # the meter over a mob we hit (perception/meters.py): 47 greens, the part lost left dark red
        self.meters = []
        for g in range(47):
            q = np.zeros((10, 52, 4), np.uint8)
            q[..., 3] = 255
            q[1, 1:51] = q[8, 1:51] = 255
            q[1:9, 1] = q[1:9, 50] = 255
            q[3:6, 3:3 + g] = (0, 255, 0, 255)
            q[6, 3:3 + g] = (0, 160, 0, 255)
            self.meters.append(self._sprite(q))

    def _skill_id(self, name: str) -> int:
        return int(next((k for k, v in self.s.skills.items() if v.get("name") == name and v.get("job") in (0, 400, 410)), 0))

    # ---------------------------------------------------------------------------------------------------- one picture
    @staticmethod
    def _frame(cum, t: float) -> int:
        return int(np.searchsorted(cum, t % cum[-1], side="right"))

    def _mob(self, w, m, t: float, cx: int, cy: int, sprites: list, over: list) -> None:
        x, y = w._at(m, t), w._y(m, t)
        k, ph = m.k.id, m.ph
        book = self.mob[k]
        a = "die1" if ph == D.DYING else "hit1" if ph in (D.SLIDE, D.HELD) else "jump" if ph == D.HOP else "fly" if m.k.fly else "move" if m.s else "stand"
        a = a if a in book else next(b for b in ("stand", "move", "fly") if b in book)
        was = self.anim.get(m.id)
        way = (1 if m.s > 0 else -1) if m.s and ph not in (D.SLIDE, D.HELD, D.DYING) else was[2] if was else -1
        if was is None or was[0] != a or was[3] > t:
            was = (a, t if was else t - (m.id * 0.37) % 1.0, way, t)
        self.anim[m.id] = was = (a, was[1], way, t)
        frames, cum = book[a]
        u, op = t - was[1], 1.0
        if a == "die1":
            u = t - m.died
            i = min(int(np.searchsorted(cum, u, side="right")), len(frames) - 1)
            op = 1.0 if u < cum[-1] - 0.18 else max(0.0, (cum[-1] - u) / 0.18)
        else:
            i = self._frame(cum, u)
            op = min(1.0, (t - w.born.get(m.id, -9.0)) / D.FADE_S)
        pic, _, lt, rb = frames[i]
        sp, ox, oy = pic[way]
        X, Y = math.floor(x) - cx, math.floor(y) - cy
        if op > 0 and -150 < X < VW + 150 and -50 < Y < PLAY + 150:
            sprites.append(("s", sp, X - ox, Y - oy, op))
            met = w.meter.get(m.id)
            if met is not None and ph != D.DYING and t - met[0] < 5.0:
                l, r = (lt[0], rb[0]) if way < 0 else (-rb[0], -lt[0])
                over.append(("s", self.meters[max(1, min(46, round(46 * max(0, m.left) / m.hits)))], X + (l + r) // 2 - 26, Y + lt[1] - 30, 1.0))

    def _pose(self, w, t: float) -> tuple:
        """-> (action, frame, facing, the throw's arc or None)"""
        b, act = w.body, next((a for a in reversed(w.acts) if a[0] + ACT0 <= t), None)
        if w.dead is not None:
            return "dead", 0, w.facing, None
        if b.mode == D.ROPE:
            r = w.s.map.ropes[-1 - b.node]
            a = "ladder" if self.rope_layer.get(int(r.x), (0, True))[1] else "rope"
            return a, int(abs(b.y) // 30) % 2, -1, None                         # (a frame each 30 px climbed: 0.25 s at his speed)
        if act is not None:
            u = t - act[0] - ACT0
            frames, cum = self.pose[act[1]]
            shown = act[2] * 0.945 if act[4] in ("throw", "punch") else act[2]
            if u < shown:
                i = min(int(np.searchsorted(cum, u / shown * cum[-1], side="right")), len(frames) - 1)
                late = u - (cum[-2] if len(cum) > 1 else 0) * shown / cum[-1]
                return act[1], i, act[3], (act[1], late) if i == len(frames) - 1 and act[1] in self.arc else None
        side = ("right" in w.down) - ("left" in w.down)
        face = side if side and b.mode == D.STAND else w.facing
        if b.mode == D.AIR:
            return "jump", 0, w.facing, None
        if abs(b.vx) > 20 and side:
            a = "walk1"
        elif "down" in w.down:
            return "prone", 0, face, None
        else:
            a = "alert" if any(t - q[0] < 5.0 for q in w.acts) or t - w.hurt_at < 5.0 else "stand1"
        if self.us_since[0] != a or self.us_since[1] > t:
            self.us_since = (a, t)
        u = t - self.us_since[1]
        if a == "walk1":
            return a, int(u / (0.137 * 162.5 / w.s.motion.walk)) % 4, face, None    # K1: 0.137 s a frame at 162.5 px/s
        if a == "stand1":
            return a, (0, 1, 2, 1)[int(u / 0.5) % 4], face, None                    # K1: there and back, 0.5 s
        return a, int(u / 0.183) % 3, face, None                                    # K1: 0, 1, 2, 0 ..., 0.183 s

    def _number(self, out: list, x: float, y: float, value: int, col: str, a: float) -> None:
        big = {"red": 1, "cri": 3, "violet": 5}[col]
        if value < 0:
            sp, ox, oy = self.miss["violet" if col == "violet" else "red"]
            out.append(("s", sp, round(x) - ox, round(y) - oy, a))
            return
        ds = [int(c) for c in str(value)]
        adv = [ADV[(big if i == 0 else big - 1) % 4][d] * .75 for i, d in enumerate(ds)]
        X = x - sum(adv) / 2
        for i, d in enumerate(ds):
            sp, ox, oy = self.digit[big if i == 0 else big - 1][d]
            out.append(("s", sp, round(X), round(y) - oy + (2 if i % 2 else 0) - (1 if i == 0 else 0), a))
            X += adv[i]

    def compose(self, w, view=None, extra=()) -> list:
        """The commands of the picture of world `w` at its own moment; `view`: the camera's corner (default: the world's own)."""
        t, b = w.t, w.body
        cx, cy = (int(v) for v in (view or w.view()))
        out, over = [], []
        for bk, front in self.backs:
            if not front:
                out.append(("p", bk.id, *bk.at((cx, cy), t)))
        x0, y0, by, last = self.map["x0"], self.map["y0"], {}, max(self.layers)
        for m in w.mobs.values():
            by.setdefault(self.floor_layer.get(m.node, last), []).append(m)
        if b.mode == D.ROPE:
            r = w.s.map.ropes[-1 - b.node]
            self.us_layer = self.rope_layer.get(int(r.x), (last, True))[0]
        elif b.mode == D.STAND:
            self.us_layer = self.floor_layer.get(b.node, last)
        me, mine = (math.floor(b.x) - cx, math.floor(b.y) - cy), min(self.us_layer, 7)
        for L in range(8):
            for q in self.layers.get(L, ()):
                if q[0] == "c":
                    out.append(("p", q[1], x0 - cx, y0 - cy))
                else:
                    sp, x, y = q[1][self._frame(q[2], t)]
                    out.append(("s", sp, x - cx, y - cy, 1.0))
            for m in by.get(L, ()):
                self._mob(w, m, t, cx, cy, out, over)
            if L == mine:
                self._us(w, t, me, out)
        for bk, front in self.backs:
            if front:
                out.append(("p", bk.id, *bk.at((cx, cy), t)))
        if self.portal:
            sp, ox, oy = self.portal[self._frame(self.portal_t, t)]
            out += [("s", sp, x - cx - ox, y - cy - oy, 1.0) for x, y in self.map["portals"]]
        out.append(("s", self.tag[0], me[0] - self.tag[1] // 2, me[1], 1.0))
        out += over
        for q in w.shots:
            if q["from"] is None:
                continue
            fx, fy = q["from"]
            for i in range(q["stars"]):
                a, z = q["t0"] + i * D.STAR2_S, q["t1"] + i * D.STAR2_S
                if a <= t < z:
                    m, u = q.get("of"), (t - a) / max(1e-3, z - a)
                    tx, ty = (w._at(m, t), w._y(m, t) - 28) if m is not None and m.id in w.mobs else (fx + q["face"] * q["far"], fy)
                    sp, ox, oy = self.star[int(t / 0.03) % len(self.star)]
                    out.append(("s", sp, round(fx + (tx - fx) * u) - cx - ox, round(fy + (ty - fy) * u) - cy - oy, EFFECTS))
        for tp, m, x, y in w.puffs:
            i = int((t - tp) / 0.12)
            if 0 <= i < len(self.hit):
                sp, ox, oy = self.hit[i]
                out.append(("s", sp, round(x) - cx - ox, round(y) - cy - oy, EFFECTS))
        for tn, x, y, v, col, i in w.numbers:
            u = t - tn
            if 0 <= u < 1.0:
                self._number(out, x - cx, y - cy - (30 if i == 2 else 0) - 31.0 * u, v, col, 1.0 if u < 0.38 else max(0.0, (0.95 - u) / 0.57))
        out += extra
        return out

    def _us(self, w, t: float, me: tuple, out: list) -> None:
        a, i, face, arc = self._pose(w, t)
        pic = self.pose[a][0][min(i, len(self.pose[a][0]) - 1)][0]
        sp, ox, oy = pic[face]
        hurt = t - w.hurt_at < D.W.TOUCH_S
        if a == "dead":
            q = self.tomb[0]
            out.append(("s", q[0], me[0] - q[1], me[1] - q[2] - round(300 * max(0.0, 0.5 - (t - w.dead)) / 0.5), 1.0))
            out.append(("s", sp, me[0] - ox, me[1] - oy - 40 - round(6 * math.sin(2 * t)), 0.7))
            return
        if arc is not None and arc[1] < 0.2:
            q = self.arc[arc[0]][face]
            out.append(("s", q[0], me[0] - q[1], me[1] - q[2], EFFECTS * (1 - arc[1] / 0.2)))
        out.append(("s", self.dark[sp] if hurt and int(t / 0.067) % 2 else sp, me[0] - ox, me[1] - oy, 1.0))
        for tb, _, _, fc, name in w.acts:
            fr = self.buff.get(name)
            if fr is not None and 0 <= t - tb < fr[1][-1]:
                q = fr[0][self._frame(fr[1], t - tb)][fc]
                out.append(("s", q[0], me[0] - q[1], me[1] - q[2], EFFECTS))


# ---------------------------------------------------------------------------------------------------- the ways to draw
CHUNK = 256


def qimage(px: np.ndarray, opaque: bool = False):
    from PySide6.QtGui import QImage
    q = QImage(px.data, px.shape[1], px.shape[0], px.strides[0], QImage.Format.Format_RGB32 if opaque else QImage.Format.Format_ARGB32_Premultiplied)
    q._keep = px
    return q


class Raster:
    """(a) The CPU: one QImage; the planes in chunks of 256 px, the empty ones left out, the opaque ones copied."""
    name = "raster"

    def __init__(self, art: Art):
        from PySide6.QtGui import QImage, QPainter
        self.P = QPainter
        self.img = QImage(VW, VH, QImage.Format.Format_RGB32)
        self.img.fill(0)
        self.sp = [qimage(p) for p in art.sprites]
        self.pl = []
        for p in art.planes:
            grid = {}
            for j in range(0, p.shape[0], CHUNK):
                for i in range(0, p.shape[1], CHUNK):
                    c = p[j:j + CHUNK, i:i + CHUNK]
                    a = c[..., 3]
                    if a.any():
                        grid[i // CHUNK, j // CHUNK] = qimage(np.ascontiguousarray(c), bool(a.min() == 255))
            self.pl.append(grid)

    def draw(self, cmds: list, panel=None):
        p = self.P(self.img)
        p.setClipRect(0, 0, VW, PLAY)
        p.fillRect(0, 0, VW, PLAY, 0xff000000)
        op = 1.0
        for c in cmds:
            if c[0] == "s":
                if c[4] != op:
                    op = c[4]
                    p.setOpacity(op)
                p.drawImage(c[2], c[3], self.sp[c[1]])
            else:
                _, k, x, y = c
                if op != 1.0:
                    op = 1.0
                    p.setOpacity(1.0)
                grid = self.pl[k]
                for j in range(max(0, -y // CHUNK), (PLAY - 1 - y) // CHUNK + 1):
                    for i in range(max(0, -x // CHUNK), (VW - 1 - x) // CHUNK + 1):
                        q = grid.get((i, j))
                        if q is not None:
                            p.drawImage(x + i * CHUNK, y + j * CHUNK, q)
        p.setOpacity(1.0)
        p.setClipping(False)
        if panel is not None:
            for q, x, y in panel:
                p.drawImage(x, y, q)
        p.end()
        return self.img

    def image(self):
        return self.img

    def finish(self):
        pass


class Gl:
    """(b) QPainter on an OpenGL framebuffer, offscreen: the planes as textures, the sprites from one atlas by drawPixmapFragments - ONE a
    call: PySide6 6.12 takes a single PixmapFragment where C++ takes an array, so the call's whole point (many sprites in one) is not to be had from Python."""
    name = "gl"

    def __init__(self, art: Art):
        from PySide6 import QtGui, QtOpenGL
        from PySide6.QtCore import QRectF, QSize
        self.G, self.R = QtGui, QRectF
        self.surf = QtGui.QOffscreenSurface()
        self.surf.create()
        self.ctx = QtGui.QOpenGLContext()
        assert self.ctx.create() and self.ctx.makeCurrent(self.surf)
        self.f = self.ctx.functions()
        self.fbo = QtOpenGL.QOpenGLFramebufferObject(QSize(VW, VH), QtOpenGL.QOpenGLFramebufferObject.Attachment.CombinedDepthStencil)
        self.fbo.bind()
        self.dev = QtOpenGL.QOpenGLPaintDevice(VW, VH)
        W, x, y, row, self.rect = 4096, 1, 1, 0, [None] * len(art.sprites)
        for i in sorted(range(len(art.sprites)), key=lambda i: -art.sprites[i].shape[0]):
            h, w = art.sprites[i].shape[:2]
            if x + w + 1 > W:
                x, y, row = 1, y + row + 1, 0
            self.rect[i] = QRectF(x, y, w, h)
            x, row = x + w + 1, max(row, h)
        atlas = np.zeros((y + row + 1, W, 4), np.uint8)
        for i, r in enumerate(self.rect):
            atlas[int(r.y()):int(r.y() + r.height()), int(r.x()):int(r.x() + r.width())] = art.sprites[i]
        self.atlas = QtGui.QPixmap.fromImage(qimage(atlas))
        self.pl = [QtGui.QPixmap.fromImage(qimage(p, bool(p[..., 3].min() == 255))) for p in art.planes]
        self.mb = (atlas.nbytes + sum(p.nbytes for p in art.planes)) / 1e6
        self.make = QtGui.QPainter.PixmapFragment.create

    def draw(self, cmds: list, panel=None):
        from PySide6.QtCore import QPointF
        self.ctx.makeCurrent(self.surf)
        self.fbo.bind()
        p = self.G.QPainter(self.dev)
        p.fillRect(0, 0, VW, VH, 0xff000000)
        for c in cmds:
            if c[0] == "s":
                r = self.rect[c[1]]
                p.drawPixmapFragments(self.make(QPointF(c[2] + r.width() / 2, c[3] + r.height() / 2), r, 1, 1, 0, c[4]), 1, self.atlas)
                continue
            _, k, x, y = c
            q = self.pl[k]
            a, b, d, e = max(0, x), max(0, y), min(VW, x + q.width()), min(PLAY, y + q.height())
            if d > a and e > b:
                p.drawPixmap(a, b, q, a - x, b - y, d - a, e - b)
        if panel is not None:
            for q, x, y in panel:
                p.drawImage(x, y, q)
        p.end()

    def image(self):
        return self.fbo.toImage().convertToFormat(self.G.QImage.Format.Format_RGB32)

    def finish(self):
        self.f.glFinish()


def bgr(q) -> np.ndarray:
    return np.frombuffer(q.constBits(), np.uint8).reshape(q.height(), q.bytesPerLine() // 4, 4)[:, :q.width(), :3].copy()


class Panel:
    """The status line, where the game has its own, and the SIMULATION mark, where the game has its minimap: drawn on the CPU ten times a second. The simulator's own look, no copy of the game's."""

    def __init__(self):
        from PySide6.QtGui import QColor, QFont, QFontDatabase, QImage, QPainter
        if "Segoe UI" not in QFontDatabase.families():                          # (Qt's offscreen platform knows no font)
            QFontDatabase.addApplicationFont(r"C:\Windows\Fonts\segoeui.ttf")
        self.C, self.F, self.P = QColor, QFont, QPainter
        self.img, self.mark = (QImage(w, h, QImage.Format.Format_RGB32) for _, _, w, h in (PANEL, MARK))
        self.at = -9.0

    def _pen(self, img, px: int):
        img.fill(self.C(28, 30, 38))
        p = self.P(img)
        f = self.F("Segoe UI")
        f.setPixelSize(px)
        p.setFont(f)
        p.setPen(self.C(255, 255, 255))
        return p

    def get(self, w, who: str, name: str, seed, more: str = "") -> list:
        out = [(self.img, PANEL[0], PANEL[1]), (self.mark, MARK[0], MARK[1])]
        if 0 <= w.t - self.at < 0.1:
            return out
        self.at = w.t
        C, p = self.C, self._pen(self.img, 14)
        for i, (k, v, m, c) in enumerate((("HP", w.hp, w.HP, C(200, 50, 60)), ("MP", w.mp, w.MP, C(50, 100, 220)))):
            x = 8 + i * 190
            p.fillRect(x, 8, 182, 20, C(60, 62, 72))
            p.fillRect(x, 8, round(182 * v / m), 20, c)
            p.drawText(x + 6, 23, f"{k}  {v} / {m}")
        t = max(w.t, 1e-6)
        p.drawText(396, 23, f"EXP {w.exp:,}    kills {w.kills}    {w.exp / t * 3600:,.0f} EXP an hour    {int(t // 60)}:{int(t % 60):02d}")
        p.setPen(C(150, 220, 160))
        p.drawText(8, 53, "    ".join([f"{n} {u - w.t:.0f} s" for n, u in w.buffs.until.items()]) or "no buffs")
        p.setPen(C(255, 200, 60))
        if w.t - w.msg[1] < 3:
            p.drawText(396, 53, w.msg[0])
        p.end()
        p = self._pen(self.mark, 15)
        p.setPen(C(255, 200, 60))
        p.drawText(8, 19, "SIMULATION - this is not the game")
        p.setPen(C(190, 192, 200))
        p.drawText(8, 38, f"{who}, {name}, seed {seed}  {more}")
        p.end()
        return out


if __name__ == "__main__":
    import os
    import time
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtGui import QGuiApplication
    app = QGuiApplication([])
    for who, mp in (("Beeperz", "L1"), ("Neuralz", "HHG2"), ("JenkinsJob2", "AT4")):
        t0 = time.perf_counter()
        s = D.PlaySetup(who, D.MAPS[mp])
        t1 = time.perf_counter()
        art = Art(s)
        t2 = time.perf_counter()
        r = Raster(art)
        t3 = time.perf_counter()
        w = D.Play(s).reset(2)
        h, T, last = D.Hand(w), [], None
        for i in range(60 * 40):
            h.step(i / 60)
            a = time.perf_counter()
            c = art.compose(w)
            b = time.perf_counter()
            q = r.draw(c)
            T.append((b - a, time.perf_counter() - b))
            if w.numbers and any(n[3] > 0 and .15 < w.t - n[0] < .25 for n in w.numbers):
                last = bgr(q)
        T = np.array(T) * 1000
        print(who, mp, f"setup {t1 - t0:.2f} s, art {t2 - t1:.2f} s, chunks {t3 - t2:.2f} s, sprites {len(art.sprites)}, planes {[p.shape[:2] for p in art.planes]}; compose p50 {np.median(T[:, 0]):.2f}, draw p50 {np.median(T[:, 1]):.2f} p99 {np.percentile(T[:, 1], 99):.2f} ms")
        cv2.imwrite(str(OUT / f"first_{who}_{mp}.png"), last if last is not None else bgr(q))
