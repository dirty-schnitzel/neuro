"""PLAN-simulator, step 2's gate: the picture of neuro/sim/draw and the window of neuro/sim/app. No window opens (Qt's off-screen platform), no graphics card.

    python tools/sim/s2_gate.py choose                  (a) names the three frames never used, by the rule below, and writes the game's six pictures alone -> s2/game_<n>.png
    python tools/sim/s2_gate.py compare                 (a) the six, the game's beside ours -> s2/compare.json, s2/sheet.png (game | ours | difference x 3), s2/sheet_<n>.png
    ... choose --more, compare --more                   six frames more, chosen by the same rule at a quarter and at three quarters of the captures: after what was mended on the first six
    python tools/sim/s2_gate.py draw [--pin]            (b) ms a picture: as played, and with 40 mobs and 10 numbers, 1,200 pictures a map -> s2/draw.json
    python tools/sim/s2_gate.py window [--pin]          (c) 3,600 pictures a map at 60 a second with posted keys and the menu opened -> s2/window.json
Outputs: F:/dev/maple-corpus/work/simulator-plan/s2.

(a) THE SIX FRAMES. Three are the prototype's (K1, Line 1: tools/sim/d_sheet.py's WHAT; times, stances and places were set on them). THE RULE FOR THE OTHER THREE, written before any of
them was looked at: one a map - K1 (Line 1, Beeperz), K4 (Ant Tunnel IV, Beeperz), N5 (Henesys Hunting Ground II, Neuralz), the recordings through the capture card; of the capture's
casts with a target the middle one, or the next after it that will do; the frame 0.60 s after its key, when stars, numbers and the hit's picture are there. It will do when the replay has
the camera and our place on that frame and holds three mobs or more in view, and it is a second or more from every frame used to set anything (d_*.py's casts, p_*.py's crops and stretch).
THE STATE is the kept replay's: camera, our place, the tracked mobs. NOT IN IT, so fitted on the picture itself: each mob's pose and ours (every picture of the client's, both ways, +-2 px
sideways and +-1 up, each px off counted 0.3 levels worse), and where the clouds that go by are. A throw's stars, numbers and the hit's picture come from the cast's time and n/stars.csv.
Ours goes through the card's own filter (neuro/card/space.py), at the desktop column the window had, before it is compared: the recording holds the card's picture. (The prototype took
column 0 for all: on K1, whose window stood at an odd one, that alone made its median of 3 levels.) LEFT OUT: the game's own windows, seen on its picture alone
(`WINDOWS`), and our own word SIMULATION.
GATE: the median difference at most 3 levels, at most 2.5 % of the pixels outside those windows off by more than 24, every mob and we at offset 0."""
import argparse
import csv
import ctypes
import json
import math
import os
import pickle
import random
import subprocess
import sys
import time
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools/sim"), str(ROOT)]
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from PySide6.QtCore import QCoreApplication, QEvent, Qt  # noqa: E402
from PySide6.QtGui import QKeyEvent  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from neuro.sim import world as W  # noqa: E402
from neuro.sim.app.session import settings_of  # noqa: E402
from neuro.sim.draw import art as A  # noqa: E402
from neuro.sim.draw.paint import MARK, Painter, Panel, bgr  # noqa: E402
from neuro.sim.draw.show import Number, Show  # noqa: E402
from neuro.sim.events import Release  # noqa: E402
from neuro.sim.rules import star_lands, star_leaves  # noqa: E402
from s5_gate import lag_of  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\s2")
WORK = Path(r"F:\dev\maple-corpus\work")
QT = QApplication.instance() or QApplication([])
MAPS = {"L1": (10003061, "Beeperz"), "AT4": (10005063, "Beeperz"), "HHG2": (10001011, "Neuralz")}
CAPTURE = {"K1": "L1", "K4": "AT4", "N5": "HHG2"}
OLD = [("K1", 177, 0.680), ("K1", 131, 0.862), ("K1", 176, -1.0)]               # d_sheet.py's
USED = {"K1": [(0, 0.5), (131, 0.862), (176, -1.0), (177, 0.680), (610, 0.6)]}   # casts looked at to set something (d_hit, d_star, d_strip)
AFTER = 0.60
# capture -> the game's own windows on its picture, (x0, y0, x1, y1): the minimap, the buffs' icons, the messages, the quickslots. K1's are d_sheet.py's; K4's and N5's read off the
# game's pictures alone, before ours was drawn
SLOTS, MESSAGES, ICONS = (930, 620, 1090, 700), (1170, 555, 1366, 625), (1300, 0, 1366, 40)
WINDOWS = {"K1": ((0, 0, 280, 156), ICONS, MESSAGES, SLOTS), "K4": ((0, 0, 232, 198), ICONS, MESSAGES, SLOTS), "N5": ((0, 0, 208, 186), MESSAGES, SLOTS)}
now = time.perf_counter


# ---- (a) -------------------------------------------------------------------------------------------------------------------
def used_rows(c, name: str) -> list:
    """Rows of the kept replay near which something was set."""
    r = [c.at(c.casts[k]["t"] + dt) for k, dt in USED.get(name, ())]
    p = WORK / "simulator-plan" / "p"
    if name == "K1":
        r += [q["i"] for q in json.loads((p / "crops" / "crops.json").read_text(encoding="utf-8"))]
        r += list(range(0, 5400, 30))                                           # (poses.jsonl's stretch)
    return r


def choose(more: bool) -> list:
    from n_lib import Cap
    out = []
    for name, k, dt in OLD if not more else ():
        out.append(dict(capture=name, cast=k, after=dt, used=True))
    for name, at in [(n, s) for n in CAPTURE for s in ((0.25, 0.75) if more else (0.5,))]:
        c = Cap(name)
        near = np.array(used_rows(c, name) or [-10 ** 9])
        with_target = [k for k, q in enumerate(c.casts) if q.get("tg") is not None]
        for k in with_target[int(len(with_target) * at):]:
            i = c.at(c.casts[k]["t"] + AFTER)
            (cx, cy), (x, y) = c.cam[i], c.me[i]
            if math.isnan(cx) or math.isnan(x) or np.abs(near - i).min() < 60:
                continue
            seen = [m for m in c.mobs[i].values() if m[3] not in ("offscreen", "hidden") and 0 < m[1] - cx < A.W and 0 < m[2] - cy < 700]
            if len(seen) >= 3:
                out.append(dict(capture=name, cast=k, after=AFTER, used=False, first=with_target[int(len(with_target) * at)], mobs=len(seen)))
                break
    caps = {n: Cap(n) for n in CAPTURE}
    for n, f in enumerate(out):
        c = caps[f["capture"]]
        i = c.at(c.casts[f["cast"]]["t"] + f["after"])
        f.update(row=i, t=round(float(c.T[i]), 3), frame=c.name[i], map=CAPTURE[f["capture"]])
        cv2.imwrite(str(OUT / f"game{'_more' if more else ''}_{n + 1}.png"), c.pic(i))
        print(f)
    (OUT / f"chosen{'_more' if more else ''}.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    return out


class Still:
    """What art.compose reads of a Show, filled from a recorded frame."""

    def __init__(self, world, state, view):
        self.w, self.state_, self.t, self.view_, self.kills = self, state, state.t, view, 0
        self.map, self.now, self.seed = world.map, world.now, 0
        self.acts, self.flights, self.puffs, self.numbers = [], [], [], []

    def state(self):
        return self.state_

    def view(self):
        return self.view_


class Fitted(A.Art):
    """Art with each pose the one that fits a given picture best."""
    target = None                                                               # the game's picture, BGR
    free = None                                                                 # its pixels no other body is drawn on (None: all count)

    def _err(self, sp: int, X: int, Y: int) -> float:
        p = self.sprites[sp]
        h, w = p.shape[:2]
        x0, y0, x1, y1 = max(0, X), max(0, Y), min(A.W, X + w), min(700, Y + h)
        if x1 - x0 < 8 or y1 - y0 < 8:
            return 1e9
        q = p[y0 - Y:y1 - Y, x0 - X:x1 - X]
        m = q[..., 3] > 250
        if self.free is not None:
            m &= self.free[y0:y1, x0:x1]
        return float(np.minimum(np.abs(self.target[y0:y1, x0:x1][m].astype(int) - q[..., :3][m]), 90).mean()) if m.sum() > 60 else 1e9

    def _fit(self, book, X: int, Y: int) -> tuple:
        """-> (score, action, picture, way, dx, dy, its difference)."""
        r = []
        for a, (frames, _) in book.items():
            for i, f in enumerate(frames):
                for way, (sp, ox, oy) in f[0].items():
                    for dx in range(-2, 3):
                        for dy in range(-1, 2):
                            e = self._err(sp, X - ox + dx, Y - oy + dy)
                            r.append((e + 0.3 * (abs(dx) + abs(dy)), a, i, way, dx, dy, e))
        return min(r)

    def _mob(self, m, t, cx, cy, out, over):
        X, Y = round(m.x) - cx, round(m.y) - cy
        q = self._fit(self.mob[m.kind], X, Y)
        if q[0] < 1e8:
            _, a, i, way, dx, dy, e = q
            sp, ox, oy = self.mob[m.kind][a][0][i][0][way]
            out.append(("s", sp, X - ox, Y - oy, 1.0))                          # (at the tracker's place, also when another fits better)
            self.log.append(dict(what="mob", id=m.id, kind=m.kind, at=[X, Y], pose=f"{a}:{i}", way=way, off=[dx, dy], err=round(e, 1), at_0=round(self._err(sp, X - ox, Y - oy), 1)))
            self.boxes.append((X - ox, Y - oy, *self.sprites[sp].shape[1::-1]))
        else:
            self.boxes.append(None)
            self.log.append(dict(what="mob", id=m.id, kind=m.kind, at=[X, Y], pose=None, off=None, err=None))

    def our_pose(self, show, us):
        X, Y = math.floor(us.x) - show.view()[0], math.floor(us.y) - show.view()[1]
        _, a, i, way, dx, dy, e = self._fit(self.pose, X, Y)
        sp, ox, oy = self.pose[a][0][i][0][way]
        self.log.append(dict(what="us", at=[X, Y], pose=f"{a}:{i}", way=way, off=[dx, dy], err=round(e, 1), at_0=round(self._err(sp, X - ox, Y - oy), 1)))
        self.boxes.append((X - ox, Y - oy, *self.sprites[sp].shape[1::-1]))
        return a, i, way, self.arc_age if a in self.arc and self.arc_age is not None else None


    def again(self) -> None:
        """A body off its place whose picture others lie on: fitted once more on the pixels no other body's box covers."""
        for n, q in enumerate(self.log):
            if q["off"] in ([0, 0], None):
                continue
            self.free = np.ones(self.target.shape[:2], bool)
            for k, b in enumerate(self.boxes):
                if k != n and b:
                    self.free[max(0, b[1]):b[1] + b[3], max(0, b[0]):b[0] + b[2]] = False
            r = self._fit(self.pose if q["what"] == "us" else self.mob[q["kind"]], *q["at"])
            q["uncovered"] = dict(off=list(r[4:6]), pose=f"{r[1]}:{r[2]}", err=round(r[6], 1), pixels_free=round(float(self.free[self._box(self.boxes[n])].mean()), 2)) if r[0] < 1e8 else "nothing of it is free"
            self.free = None

    @staticmethod
    def _box(b) -> tuple:
        return slice(max(0, b[1]), max(0, b[1] + b[3])), slice(max(0, b[0]), max(0, b[0] + b[2]))


def tag_off(prof) -> tuple:
    """Our feet less the tracker's place, by how its picture of our name tag was cut (tools/sim/s2_place.py found it so; none of the gate's frames was used)."""
    t = prof.self_tag()
    left, right, top = A.plate_of(t)
    return (left + right) / 2 - t.shape[1] / 2, top - A.TAG_DOWN


def cloud_places(a, target, C) -> list:
    """Where the layers that go by are: the place that fits the picture's upper half best (nobody knows it without a frame)."""
    out = []
    for b in a.backs:
        if b.v:
            _, y = b.at(C, 0.0)
            p, best = a.planes[b.plane], None
            rows = [r for r in range(0, 440, 4) if 0 <= r - y < p.shape[0]]
            g = target[rows].astype(int)
            for x in range(-b.per, 0):
                q = p[[r - y for r in rows], -x:-x + A.W]
                m = q[..., 3] > 250
                if m.sum() > 2000:
                    e = float(np.minimum(np.abs(q[..., :3].astype(int) - g).max(2), 60)[m].mean())
                    best = min(best or (1e9, 0), (e, x))
            x = best[1] if best else b.at(C, 0.0)[0]
            b.at = lambda C, t, x=x, y=y: (x, y)
            out.append(dict(x=x, err=round(best[0], 1) if best else None))
    return out


def recorded(c, f: dict, world) -> tuple:
    """-> (a Still of the frame, its camera, the seconds since the cast's key)."""
    i, q = f["row"], c.casts[f["cast"]]
    row = next(r for p in sorted((WORK / c.id / "track").glob("rows_*.pkl")) for r in pickle.loads(p.read_bytes()) if r["t"] == c.T[i])
    cam, t = tuple(int(v) for v in c.cam[i]), 100.0
    u = float(c.T[i] - q["t"])
    x, y = (a + b for a, b in zip(row["me_map"], tag_off(world.sheet.prof)))
    floors = world.map.terrain.floors
    node = min(floors, key=lambda k: abs(floors[k].y(x) - y) + (0 if floors[k].left - 5 <= x <= floors[k].right + 5 else 1e6))
    us = world.us()._replace(x=x, y=y, place="stand", node=node, floor=node, facing=q["f"], hurt_at=-W.INF, dead=W.INF)
    mobs = [W.MobNow(m["id"], m["mob"], m["x"], m["y"], m["node"], 0.0, "live", 0.0, 1, 1, 1, 0.0, -W.INF, W.INF, "stand", 0.0, -1)
            for m in row["shadow"] if m["src"] != "none" and m["state"] != "offscreen" and m["mob"] in world.kinds]
    s = Still(world, W.State(t, us, mobs), cam)
    if u > 0:                                                                   # the throw's stars, numbers, hit
        flight = world.sheet.flight
        taken = t - u + lag_of(c.s)                                             # (when the game took the key)
        lands = tuple(taken + v for v in star_lands(abs(q["tdx"]), q["sw"], flight))
        s.flights.append(Release(taken + star_leaves(q["sw"], flight), 1, q["x"], q["y"], q["f"], q["tg"], abs(q["tdx"]), lands, world.sheet.stars[0].id))
    with open(WORK / "simulator-plan" / "n" / "stars.csv", encoding="utf-8") as g:
        for z in csv.DictReader(g):
            back = float(c.T[i]) - float(z["t0"])
            if z["capture"] == f["capture"] and 0 <= back < 1.0:
                m = c.mob(c.at(float(z["t0"])), int(z["mob"]))
                if m is not None and m[0] in world.kinds:
                    miss = z["miss"] == "1"
                    s.numbers.append(Number(t - back, m[1], m[2], None if miss else int(z["number"]), "cri" if z["critical"] == "1" else "red", m[0], int(z["star"])))
                    s.puffs.append((t - back, m[1], m[2]))
    return s, cam, u


def columns(c) -> dict:
    """frame -> the desktop column the game's window began at: the card makes a pair of columns one colour, so an odd one is another picture (K1's is odd, K4's and N5's even)."""
    out = {}
    with open(Path(c.clip.run) / "frames.jsonl", encoding="utf-8") as g:
        for line in g:
            q = json.loads(line)
            if q.get("at"):
                out[f"{int(q['n']):06d}.png"] = int(q["at"][0])
    return out


def compare(more: bool) -> None:
    from n_lib import Cap
    from neuro.card.space import sim
    out, sheet, caps, arts = [], [], {}, {}
    for n, f in enumerate(json.loads((OUT / f"chosen{'_more' if more else ''}.json").read_text(encoding="utf-8"))):
        name = f["capture"]
        c = caps.setdefault(name, Cap(name))
        map_id, who = MAPS[f["map"]]
        world = W.World(settings_of(map_id, who, 1))
        if name not in arts:
            a = Fitted(world)
            arts[name] = a, Painter(a)
        a, p = arts[name]
        game = c.pic(f["row"])
        s, cam, u = recorded(c, f, world)
        a.target, a.log, a.boxes = game, [], []
        a.arc_age = u - (A.ACT0_S + A.SHOWN * c.casts[f["cast"]]["sw"] * 0.62) if u > 0 else None
        clouds = cloud_places(a, game, cam)
        ours = bgr(p.picture(a.compose(s), Panel().get(Bare(world, s))))
        a.again()
        seen = c.fr.card_bgr(sim(ours, columns(c)[f["frame"]]))
        d = np.abs(seen[:700].astype(int) - game[:700].astype(int)).max(2)
        ok = np.ones_like(d, bool)
        for x0, y0, x1, y1 in (*WINDOWS[name], (MARK[0] - 2, MARK[1] - 2, MARK[0] + MARK[2] + 2, 58)):
            ok[y0:min(y1, 700), x0:x1] = False
        off = [q for q in a.log if q["off"] != [0, 0]]
        r = dict(**{k: f[k] for k in ("capture", "map", "cast", "after", "used", "t", "frame")}, median=float(np.median(d[ok])), mean=round(float(d[ok].mean()), 2), over_24=round(float((d[ok] > 24).mean()), 4),
                 over_60=round(float((d[ok] > 60).mean()), 4), compared=round(float(ok.mean()), 3), clouds=clouds, bodies=len(a.log), off=off, all=a.log, numbers=[(round(s.t - q.t, 2), q.value, q.colour) for q in s.numbers])
        out.append(r)
        print({k: v for k, v in r.items() if k not in ("all", "frame")})
        diff = np.clip(np.abs(seen.astype(int) - game.astype(int)) * 3, 0, 255).astype(np.uint8)
        for x0, y0, x1, y1 in WINDOWS[name]:
            cv2.rectangle(diff, (x0, y0), (x1 - 1, y1 - 1), (90, 90, 90), 1)
        cv2.imwrite(str(OUT / f"sheet{'_more' if more else ''}_{n + 1}.png"), np.vstack([game, seen, diff]))
        small = [cv2.resize(v, None, fx=.62, fy=.62, interpolation=cv2.INTER_AREA) for v in (game, seen, diff)]
        for v, text in zip(small, (f"THE GAME: {name} {f['t']:.2f} s, {f['map']}, {'used before' if f['used'] else 'never used'}",
                                   f"OURS through the card's filter: median {r['median']:.0f}, {100 * r['over_24']:.1f} % off by more than 24", "difference x 3; grey boxes: the game's windows, left out")):
            cv2.rectangle(v, (0, v.shape[0] - 22), (620, v.shape[0]), (0, 0, 0), -1)
            cv2.putText(v, text, (6, v.shape[0] - 7), 0, .5, (0, 255, 255), 1, cv2.LINE_AA)
        sheet.append(np.hstack(small))
    cv2.imwrite(str(OUT / f"sheet{'_more' if more else ''}.png"), np.vstack(sheet))
    (OUT / f"compare{'_more' if more else ''}.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")


class Bare:
    """The panel's input for a Still."""

    def __init__(self, world, s):
        self.w, self.t, self.kills = world, s.t, 0


# ---- (b), (c) ---------------------------------------------------------------------------------------------------------------
def busy_with() -> list:
    """Bot programs that run now: beside one nothing is measured."""
    q = subprocess.run(["powershell", "-NoProfile", "-c", "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | ForEach-Object CommandLine"], capture_output=True, text=True).stdout
    return [s for s in q.splitlines() if "-m neuro" in s and any(f" {v}" in s for v in ("play", "serve", "run", "record", "watch"))]


def load(seconds: float = 2.0) -> float:
    """The whole PC's CPU use, %."""
    def look():
        v = [ctypes.c_ulonglong() for _ in range(3)]
        ctypes.windll.kernel32.GetSystemTimes(*(ctypes.byref(x) for x in v))
        return [x.value for x in v]
    a = look()
    time.sleep(seconds)
    idle, kernel, user = (y - x for x, y in zip(a, look()))
    return round(100 * (1 - idle / max(1, kernel + user)), 1)


def begin(pin: bool) -> dict:
    bots = busy_with()
    if bots:
        sys.exit(f"a bot program runs, nothing is measured: {bots}")
    if pin:                                                                     # (the performance cores, as b_speed.py)
        k = ctypes.windll.kernel32
        k.SetProcessAffinityMask(ctypes.c_void_p(-1), ctypes.c_size_t(0xFFFF))
    return dict(at=time.strftime("%H:%M:%S"), pc_load=load(), pin=pin)


def ms(v) -> dict:
    v = np.array(v) * 1000
    return dict(p50=round(float(np.median(v)), 2), p99=round(float(np.percentile(v, 99)), 2), max=round(float(v.max()), 2), n=len(v))


class Keys:
    """Keys drawn at random, a little like a player's: walks, throws, jumps, a rope now and then."""

    def __init__(self, names: dict, seed: int):
        self.key, self.r, self.down, self.next = names, random.Random(seed), {}, 0.0

    def due(self, t: float) -> list:
        """-> [(key, down)] to press now."""
        out = [(k, False) for k, until in self.down.items() if until <= t]
        for k, _ in out:
            del self.down[k]
        if t >= self.next:
            role, how = self.r.choices(("walk", "attack", "jump", "up", "buff", "hp", "mp"), (5, 6, 3, 1, 0.6, 0.3, 0.3))[0], self.r.uniform
            q = {"walk": (self.r.choice(("left", "right")), how(0.3, 2.5)), "attack": ("attack", how(0.05, 1.5)), "jump": ("jump", how(0.05, 0.12)), "up": ("up", how(0.3, 1.5)),
                 "buff": (self.r.choice([r for r in self.key if r.startswith("buff:")] or ["up"]), 0.08), "hp": ("hp", 0.06), "mp": ("mp", 0.06)}[role]
            k = self.key[q[0]]
            if k not in self.down:
                self.down[k] = t + q[1]
                out.append((k, True))
            self.next = t + how(0.05, 0.45)
        return out


def draw(pin: bool) -> None:
    """(b): compose + drawing of the same 1,200 moments, as played and filled up to 40 mobs with meters and 10 numbers in view."""
    from neuro.sim.players.keys import roles
    r = begin(pin)
    for cell, (map_id, who) in MAPS.items():
        w = W.World(settings_of(map_id, who, 5))
        a, show = A.Art(w), Show(w)
        p, pan, keys, luck = Painter(a), Panel(), Keys({v: k for k, v in roles(w.sheet.prof).items()}, 5), random.Random(1)
        role = roles(w.sheet.prof)
        kinds = sorted(a.mob)
        more = [(luck.choice(kinds), luck.uniform(60, 1300), luck.uniform(80, 660), luck.choice((-1, 1)), luck.uniform(-90, 90), luck.random()) for _ in range(40)]
        played, full, counts = [], [], []
        for i in range(60 * 20, 60 * 20 + 1200):
            t = i / 60
            for k, d in keys.due(t):
                show.key(t, role[k], d)
            show.run(t)
            s, (cx, cy) = w.state(), show.view()
            b = now()
            cmds = a.compose(show)
            p.picture(cmds, pan.get(show))
            played.append(now() - b)
            have = sum(0 < m.x - cx < A.W and 0 < m.y - cy < 700 for m in s.mobs)
            node = w.start
            extra = [W.MobNow(-j, k, cx + (x + v * (t - 20)) % A.W, cy + y, node, v, "live", 0.0, 1, 2, 2, -50.0, t - 1.0, W.INF, "walk", 0.0, f) for j, (k, x, y, f, v, _) in enumerate(more[:max(0, 40 - have)])]
            numbers = show.numbers
            show.numbers = [Number(t - 0.05 * j - 0.01, cx + 100 + 120 * j, cy + 300 + 30 * (j % 5), 100 + 37 * j + i % 100, "red" if j % 5 else "cri", kinds[0], 1) for j in range(10)]
            real = w.state
            w.state = lambda real=real, extra=extra: (lambda s: s._replace(mobs=s.mobs + extra))(real())
            b = now()
            cmds = a.compose(show)
            p.picture(cmds, pan.get(show))
            full.append(now() - b)
            counts.append((have + len(extra), sum(c[0] == "s" for c in cmds)))
            del w.state
            show.numbers = numbers
        r[cell] = dict(played=ms(played), full=ms(full), mobs_in_view=int(np.median([c[0] for c in counts])), sprites=int(np.median([c[1] for c in counts])))
        print(cell, r[cell])
    r["graphics_card"] = "nothing of OpenGL, CUDA or Direct3D asked: " + str(sorted(m for m in sys.modules if m in ("torch", "PySide6.QtOpenGL", "PySide6.QtOpenGLWidgets", "OpenGL")) or "none loaded")
    keep(r, "draw")


def window(pin: bool) -> None:
    """(c): the window's own `step`, 60 a second in real time, its keys posted into its queue; every 20 s the menu is opened for 2 s and walked through."""
    from neuro.sim.app.lab import Lab
    from neuro.sim.app.prefs import Prefs
    from neuro.sim.app.window import Window
    from neuro.sim.players.keys import CODES
    r = begin(pin)
    for cell, (map_id, who) in MAPS.items():
        win = Window(settings_of(map_id, who, 5), log=OUT / "play", beat=False, lab=Lab(OUT / "bank" / "work" / "sim"), prefs=Prefs(OUT / "app.json"))
        keys = Keys({v: k for k, v in win.s.roles.items()}, 7)

        def post(name, down):
            QCoreApplication.postEvent(win, QKeyEvent(QEvent.Type.KeyPress if down else QEvent.Type.KeyRelease, 0, Qt.KeyboardModifier.NoModifier, 0, CODES[name], 0))
        cost, waited, late, menus, n = [], [], [], 0, 0
        t0 = now()
        for i in range(3600):
            due = t0 + i / 60
            time.sleep(max(0.0, due - now()))
            late.append(now() - due)
            t = i / 60
            if i % 1200 == 1000:
                post("esc", True), post("esc", False)
                keys.down.clear()
            elif i % 1200 == 1120:
                post("esc", True), post("esc", False)
            elif i % 1200 > 1000 and i % 1200 < 1120:
                if i % 6 == 0:
                    k = ("down", "right", "left", "right", "left")[i // 6 % 5]
                    post(k, True), post(k, False)
            else:
                for k, d in keys.due(t):
                    post(k, d)
                    n += 1
            b = now()
            QT.processEvents()                                                  # the keys: into the menu or the world
            c = now()
            win.step()
            cost.append(now() - b)
            waited.append(c - b)
            menus += win.shown
        e = win.s.w.events
        r[cell] = dict(all=ms(cost), keys_and_menu=ms(waited), over_12_ms=sum(v > 0.012 for v in cost), pictures_with_menu=menus, keys_posted=n, late=ms(late), seconds=round(now() - t0, 1),
                       casts=sum(x.what == "cast" for x in e), kills=win.s.show.kills, touches=sum(x.what == "touch" for x in e))
        print(cell, r[cell])
        win.close()
    r["pc_load_after"] = load()
    keep(r, "window")


def keep(r: dict, name: str) -> None:
    f = OUT / f"{name}.json"
    q = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
    f.write_text(json.dumps(q + [r], indent=1), encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("choose", "compare", "draw", "window"))
    ap.add_argument("--pin", action="store_true")
    ap.add_argument("--more", action="store_true")
    q = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    {"choose": lambda: choose(q.more), "compare": lambda: compare(q.more), "draw": lambda: draw(q.pin), "window": lambda: window(q.pin)}[q.what]()
