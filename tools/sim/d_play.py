"""Letter d, part 3: THE PROTOTYPE - play a simulated character in a window with the game's own pictures. A simulation: it reads no game and sends no key to anything.

    python tools/sim/d_play.py [--map L1|AT4|HHG2] [--who Beeperz|Neuralz|JenkinsJob2] [--seed N] [--scale 1.5]
    python tools/sim/d_play.py --film 60 [--map ...]     no window: a stand-in player (d_world.Hand) as a video, d/film_<map>_<who>.mp4
    python tools/sim/d_play.py --test 18                 part 4: a window that takes no focus, key events posted inside this process, the delay measured -> d/delay.json

KEYS     the character's own profile (profiles/<who>.toml); the arrows walk, climb and drop; Esc = the menu (arrows and Enter). A click elsewhere pauses it.
TIME     real time: each picture runs the world to the moment it is begun. A picture is begun by Windows' own beat (DwmFlush: once a composed desktop, 60 a second here), --late ms after it.
DRAWING  d_draw.Raster: the CPU, no GPU. LOG: <out>/d/play/<date_time>_<who>_<map>.jsonl: head, every key with its time, every event of the world, one row a picture.
STICKY KEYS   Windows opens its prompt at five presses of Shift only while the setting's shortcut is on (SPI_GETSTICKYKEYS, SKF_HOTKEYACTIVE). This program only READS it and says so in the
         window when it is on. It never writes it: SPI_SETSTICKYKEYS has no owner, a program that is killed leaves it changed until the user signs out."""
import argparse
import ctypes
import gc
import json
import os
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--map", default="L1", choices=("L1", "AT4", "HHG2"))
ap.add_argument("--who", default="Beeperz", choices=("Beeperz", "Neuralz", "JenkinsJob2"))
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--scale", type=float, default=1.0)
ap.add_argument("--late", type=float, default=6.0, help="ms after the desktop's beat a picture is begun")
ap.add_argument("--film", type=float, default=0.0)
ap.add_argument("--test", type=float, default=0.0)
A = ap.parse_args() if __name__ == "__main__" else ap.parse_args([])
os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "0"                                   # one picture pixel = one screen pixel, as the game's window
if A.film:
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
from PySide6.QtCore import QCoreApplication, QEvent, QMetaObject, QObject, QRect, Qt, Signal  # noqa: E402
from PySide6.QtGui import QColor, QFont, QKeyEvent, QPainter  # noqa: E402
from PySide6.QtWidgets import QApplication, QWidget  # noqa: E402
import d_draw as P  # noqa: E402
import d_world as D  # noqa: E402

VK = {0x10: "shift", 0x11: "ctrl", 0x12: "alt", 0x20: "space", 0x0D: "enter", 0x1B: "esc", 0x09: "tab", 0x08: "backspace", 0x2D: "insert", 0x2E: "delete", 0x24: "home", 0x23: "end",
      0x21: "pageup", 0x22: "pagedown", 0x25: "left", 0x26: "up", 0x27: "right", 0x28: "down", 0xC0: "`", 0xBD: "-", 0xBB: "=", 0xDB: "[", 0xDD: "]", 0xBA: ";", 0xDE: "'", 0xDC: "\\",
      0xBC: ",", 0xBE: ".", 0xBF: "/"}
VK.update({c: chr(c).lower() for c in (*range(0x30, 0x3A), *range(0x41, 0x5B))})
VK.update({0x70 + i: f"f{i + 1}" for i in range(12)})
CODE = {v: k for k, v in VK.items()}
now = time.perf_counter


def sticky_shortcut() -> bool:
    """Is Windows' five-times-Shift shortcut on? Read only."""
    class S(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_uint), ("flags", ctypes.c_uint)]
    s = S(8, 0)
    return bool(ctypes.windll.user32.SystemParametersInfoW(0x3A, 8, ctypes.byref(s), 0)) and bool(s.flags & 0x4)


class Beat(QObject):
    """A thread on the desktop's beat: `tick` once a composed desktop, never a second one while the first is not done."""
    tick = Signal()

    def __init__(self, late: float):
        super().__init__()
        self.late, self.busy, self.on, self.at, self.own = late / 1000.0, False, True, [], False
        self.thread = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        """DwmFlush while it is regular; when it is not (a sleeping screen: Windows then wakes us on its 15.6 ms ticks, 8 % of the gaps double - d_beat.py) our own 60 a second, and
        a new look at DwmFlush after 5, 10, 20 ... 60 s. A faster screen: every second or third beat, never more than 100 pictures a second."""
        dwm = ctypes.WinDLL("dwmapi")
        ctypes.windll.kernel32.SetThreadPriority(ctypes.c_void_p(ctypes.windll.kernel32.GetCurrentThread()), 2)
        last, due, own, gaps, tired = 0.0, 0.0, 0.0, [], 5.0
        while self.on:
            if now() < own:
                due = max(due + 1 / 60, now())
                time.sleep(max(0.0, due - now()))
                t = now()
            else:
                t1 = now()
                ok = dwm.DwmFlush() == 0
                t = due = now()
                gaps.append(t - t1)
                if len(gaps) >= 60:
                    m = sorted(gaps)[30]
                    if sum(g > 1.6 * m + 0.002 for g in gaps) > 2:
                        own, tired = t + tired, min(60.0, 2 * tired)
                    else:
                        tired = 5.0
                    gaps = []
                if not ok:
                    own = t + 5.0
            self.own = now() < own
            self.at.append(t)
            if len(self.at) > 20000:
                del self.at[:10000]
            if t - last < 0.010:
                continue
            last = t
            if self.late and not self.own:
                time.sleep(self.late)
            if not self.busy:
                self.busy = True
                try:
                    self.tick.emit()
                except RuntimeError:                                            # (the window is gone)
                    return


class Window(QWidget):
    def __init__(self, a, test: bool = False):
        super().__init__()
        self.a, self.test, self.k = a, test, a.scale
        self.setFixedSize(round(P.VW * a.scale), round(P.VH * a.scale))
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)
        self.setAttribute(Qt.WidgetAttribute.WA_InputMethodEnabled, False)
        if test:
            self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
            self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.picture, self.menu, self.log, self.panel = None, None, None, P.Panel()
        self.who, self.map, self.seed = a.who, a.map, a.seed
        self.cost = [0.0] * 5
        self.probe = []                                                         # the delay test's rows
        self.warn = sticky_shortcut()
        self.load()
        self.beat = Beat(a.late)
        self.beat.tick.connect(self.step, Qt.ConnectionType.QueuedConnection)
        self.beat.thread.start()

    # ---- a run
    def load(self) -> None:
        self.close_log()
        gc.unfreeze()
        self.setWindowTitle(f"SIMULATION - {self.who}, {self.map} (not the game)")
        self.setup = D.PlaySetup(self.who, D.MAPS[self.map])
        self.art = P.Art(self.setup)
        self.ras = P.Raster(self.art)
        self.role = {k: r for r, k in self.setup.roles.items()}
        self.start()

    def start(self) -> None:
        self.close_log()
        self.w = D.Play(self.setup).reset(self.seed)
        self.art.anim.clear()
        self.panel.at = -9.0
        self.t0, self.held, self.paused, self.seen, self.rows, self.keys_n = now(), set(), None, 0, [], 0
        d = P.OUT / "play"
        d.mkdir(exist_ok=True)
        self.log = open(d / f"{datetime.now():%Y%m%d_%H%M%S}_{self.who}_{self.map}{'_test' if self.test else ''}.jsonl", "w", encoding="utf-8")
        reg = self.setup.reg
        self.write({"head": {"who": self.who, "map": self.map, "map_id": self.setup.map_id, "seed": self.seed, "cap": self.w.cap, "start": f"{datetime.now():%Y-%m-%d %H:%M:%S}", "roles": self.setup.roles, "late_ms": self.a.late,
                             "facts": {k: reg.get(k) for k in ("us.walk_speed", "us.swing_s", "us.takeoff_lag_s", "us.jump_speed")}, "damage": self.setup.stars.how,
                             "row": ["t", "x", "y", "mode", "facing", "cam x", "cam y", "ms world", "ms commands", "ms draw", "ms present", "live mobs in view"]}})
        gc.collect()
        gc.freeze()

    def write(self, r: dict) -> None:
        self.log.write(json.dumps(r, default=float) + "\n")

    def close_log(self) -> None:
        if self.log is not None:
            self.flush_log()
            w = self.w
            ms = np.array([r[7:11] for r in self.all_rows]) if self.all_rows else np.zeros((1, 4))
            self.write({"end": {"seconds": w.t, "kills": w.kills, "exp": w.exp, "pictures": len(self.all_rows), "ms_p50": np.median(ms, 0).round(2).tolist(), "ms_p99": np.percentile(ms, 99, 0).round(2).tolist()}})
            self.log.close()
            self.log = None
        self.all_rows = []

    def flush_log(self) -> None:
        w = self.w
        for e in w.events[self.seen:]:
            self.write({"e": e})
        self.seen = len(w.events)
        for r in self.rows:
            self.write({"p": r})
        self.all_rows += self.rows
        self.rows = []
        self.log.flush()

    # ---- keys
    def t(self) -> float:
        return (self.paused if self.paused is not None else now()) - self.t0

    def pause(self, on: bool) -> None:
        if on and self.paused is None:
            for r in list(self.held):
                self.send(r, False)
            self.paused = now()
        elif not on and self.paused is not None:
            self.t0 += now() - self.paused
            self.paused = None

    def send(self, role: str, down: bool, key: str = "") -> None:
        t = max(self.t(), self.w.t)
        (self.held.add if down else self.held.discard)(role)
        try:
            self.w.key(t, role, down)
        except RuntimeError:
            self.w._back()
        self.write({"k": [round(t, 4), key or self.setup.roles.get(role, role), role, int(down)]})

    def keyPressEvent(self, e) -> None:
        self.on_key(e, True)

    def keyReleaseEvent(self, e) -> None:
        self.on_key(e, False)

    def on_key(self, e, down: bool) -> None:
        e.accept()
        name = VK.get(e.nativeVirtualKey())
        if e.isAutoRepeat() and self.menu is None or name is None:
            return
        if self.probe and self.probe[-1].get("handled") is None and self.probe[-1]["down"] == down:
            self.probe[-1]["handled"] = now()
        if self.menu is not None:
            if down:
                self.on_menu(name)
            return
        if name == "esc":
            if down:
                self.open_menu()
            return
        role = self.role.get(name)
        if role is None or self.paused is not None:
            return
        if role == "hide":
            self.w.msg = ("Dark Sight is not in this prototype", self.w.t)
        elif role == "loot":
            self.w.msg = ("nothing drops here: no loot in this prototype", self.w.t)
        else:
            self.send(role, down, name)

    def focusOutEvent(self, e) -> None:
        if not self.test and self.menu is None:
            self.pause(True)

    def focusInEvent(self, e) -> None:
        if self.menu is None:
            self.pause(False)

    # ---- the menu, inside the picture
    def open_menu(self) -> None:
        self.pause(True)
        self.menu, self.pick = 0, {"map": self.map, "who": self.who, "seed": self.seed}

    def items(self) -> list:
        p = self.pick
        return [("go on", None), (f"map:  < {p['map']} >", "map"), (f"character:  < {p['who']} >", "who"), (f"seed:  < {p['seed']} >", "seed"), ("restart with these", "restart"), ("quit", "quit")]

    def on_menu(self, name: str) -> None:
        its = self.items()
        what = its[self.menu][1]
        if name in ("up", "down"):
            self.menu = (self.menu + (1 if name == "down" else -1)) % len(its)
        elif name in ("left", "right") and what in ("map", "who", "seed"):
            s = 1 if name == "right" else -1
            if what == "seed":
                self.pick["seed"] = max(0, self.pick["seed"] + s)
            else:
                q = list(D.MAPS if what == "map" else D.WHO)
                self.pick[what] = q[(q.index(self.pick[what]) + s) % len(q)]
        elif name == "esc" or name in ("enter", "space") and what is None:
            self.menu = None
            self.pause(False)
        elif name in ("enter", "space"):
            if what == "quit":
                self.close()
            elif what == "restart":
                new = (self.pick["map"], self.pick["who"]) != (self.map, self.who)
                self.map, self.who, self.seed, self.menu = self.pick["map"], self.pick["who"], self.pick["seed"], None
                self.load() if new else self.start()

    # ---- a picture
    def step(self) -> None:
        w, a = self.w, now()
        if self.log is None:
            return
        try:
            if self.paused is None:
                w.run(max(w.t, a - self.t0))
        except RuntimeError as e:                                               # (out of the map: put back)
            self.write({"error": str(e)})
            w._back()
        b = now()
        cam = w.view()
        cmds = self.art.compose(w, cam)
        c = now()
        q = self.ras.draw(cmds, self.panel.get(w, self.who, self.map, self.seed, f"{sum(self.cost):.1f} ms a picture"))
        if self.menu is not None or self.paused is not None or self.warn:
            self.over(q)
        self.picture = q
        d = now()
        self.repaint()
        e = now()
        self.beat.busy = False
        self.cost = [.95 * x + .05 * y for x, y in zip(self.cost, (1000 * (b - a), 1000 * (c - b), 1000 * (d - c), 1000 * (e - d), 0))]
        if self.paused is None:
            s = w.body
            self.rows.append([round(w.t, 4), round(s.x, 1), round(s.y, 1), s.mode, w.facing, *cam, *(round(1000 * v, 2) for v in (b - a, c - b, d - c, e - d)), sum(x[0] == "s" for x in cmds)])
            if len(self.rows) >= 120:
                self.flush_log()
        for p in self.probe[-4:]:
            if p.get("handled") and "begun" not in p and a >= p["handled"]:
                p.update(begun=a, drawn=d, presented=e)
            elif "begun" in p and "air" not in p and p["role"] == "jump" and p["down"] and w.body.mode == D.AIR:
                p["air"] = e

    def over(self, img) -> None:
        p = QPainter(img)
        f = QFont("Segoe UI")
        if self.menu is not None or self.paused is not None:
            p.fillRect(0, 0, P.VW, P.VH, QColor(0, 0, 0, 110))
        if self.menu is not None:
            r = QRect(P.VW // 2 - 190, 220, 380, 270)
            p.fillRect(r, QColor(28, 30, 38))
            f.setPixelSize(20)
            p.setFont(f)
            for i, (tx, _) in enumerate(self.items()):
                if i == self.menu:
                    p.fillRect(r.x() + 10, r.y() + 14 + i * 41, r.width() - 20, 36, QColor(60, 90, 150))
                p.setPen(QColor(255, 255, 255))
                p.drawText(r.x() + 28, r.y() + 39 + i * 41, tx)
        elif self.paused is not None:
            f.setPixelSize(26)
            p.setFont(f)
            p.setPen(QColor(255, 255, 255))
            p.drawText(QRect(0, 0, P.VW, P.VH), Qt.AlignmentFlag.AlignCenter, "paused - click here to go on")
        if self.warn:
            f.setPixelSize(15)
            p.setFont(f)
            p.fillRect(360, 8, 700, 26, QColor(120, 60, 0))
            p.setPen(QColor(255, 255, 255))
            p.drawText(370, 26, "Windows' Sticky Keys shortcut is on: five presses of Shift open its window. Settings > Accessibility > Keyboard turns it off.")
        p.end()

    def paintEvent(self, e) -> None:
        if self.picture is None:
            return
        p = QPainter(self)
        if self.k == 1.0:
            p.drawImage(0, 0, self.picture)
        else:
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            p.drawImage(self.rect(), self.picture)
        p.end()

    def closeEvent(self, e) -> None:
        self.beat.on = False
        self.flush_log()
        self.kept = self.all_rows
        self.close_log()
        e.accept()


# ---------------------------------------------------------------------------------------------------- part 4
def busy_bot() -> list:
    q = subprocess.run(["powershell", "-NoProfile", "-c", "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | % CommandLine"], capture_output=True, text=True).stdout
    return [s for s in q.splitlines() if "-m neuro" in s and any(f" {v}" in s for v in ("play", "serve", "run", "record", "watch"))]


def test(app, seconds: float) -> None:
    """Key events posted into this process's own queue (QCoreApplication.postEvent) at random moments by a thread; nothing is sent to Windows."""
    import random
    from d_bench import Load
    bot = busy_bot()
    if bot:
        sys.exit(f"a bot program runs, no window opened: {bot}")
    seconds = min(seconds, 19.0)
    win = Window(A, test=True)
    r = random.Random(2)
    load = Load()
    win.show()
    beats = win.beat.at

    def post(role: str, down: bool) -> None:
        name = win.setup.roles[role]
        win.probe.append({"role": role, "down": down, "posted": now()})
        QCoreApplication.postEvent(win, QKeyEvent(QEvent.Type.KeyPress if down else QEvent.Type.KeyRelease, 0, Qt.KeyboardModifier.NoModifier, 0, CODE[name], 0))

    def run():
        end = now() + seconds
        time.sleep(1.5)
        while now() < end - 1:
            role = r.choice(("jump", "jump", "jump", "jump", "left", "right", "attack"))
            post(role, True)
            time.sleep(r.uniform(0.06, 0.11))
            post(role, False)
            time.sleep(r.uniform(0.75, 0.95))
        time.sleep(0.8)
        QMetaObject.invokeMethod(win, "close", Qt.ConnectionType.QueuedConnection)
    dog = threading.Timer(seconds + 0.9, lambda: os._exit(3))                    # (the window is gone after 20 s whatever happens)
    dog.daemon = True
    dog.start()
    threading.Thread(target=run, daemon=True).start()
    app.exec()
    dog.cancel()
    frames = win.kept
    out, q = {}, [p for p in win.probe if p.get("handled") and "presented" in p]
    for p in q:
        i = np.searchsorted(beats, p["presented"])
        p["shown"] = beats[i] if i < len(beats) else np.nan
        if "air" in p:
            i = np.searchsorted(beats, p["air"])
            p["air_shown"] = beats[i] if i < len(beats) else np.nan

    def pc(v):
        v = np.array([x for x in v if np.isfinite(x)]) * 1000
        return dict(n=len(v), p50=round(float(np.median(v)), 1), p95=round(float(np.percentile(v, 95)), 1), max=round(float(v.max()), 1))
    out["key -> the program has it"] = pc([p["handled"] - p["posted"] for p in q])
    out["the wait for the next picture"] = pc([p["begun"] - p["handled"] for p in q])
    out["world + commands + drawing"] = pc([p["drawn"] - p["begun"] for p in q])
    out["handing it to Windows"] = pc([p["presented"] - p["drawn"] for p in q])
    out["Windows composes it"] = pc([p["shown"] - p["presented"] for p in q])
    out["key -> the first picture that knows of it, composed"] = pc([p["shown"] - p["posted"] for p in q])
    out["a jump key -> the first picture in the air, composed"] = pc([p["air_shown"] - p["posted"] for p in q if "air_shown" in p and p["down"] and p["air_shown"] - p["posted"] < 0.3])
    g = np.diff(beats[60:-10])
    ms = np.array([f[7:11] for f in frames]) if frames else np.zeros((1, 4))
    t = np.diff([f[0] for f in frames[30:]])
    out["pictures"] = dict(n=len(frames), gap_ms_p50=round(float(np.median(t)) * 1000, 2), gap_p99=round(float(np.percentile(t, 99)) * 1000, 2), gap_max=round(float(t.max()) * 1000, 2), over_25_ms=int((t > .025).sum()), beat_ms=round(float(np.median(g)) * 1000, 2),
                           ms_p50=np.median(ms, 0).round(2).tolist(), ms_p99=np.percentile(ms, 99, 0).round(2).tolist())
    out["beat"] = "our own timer: DwmFlush was irregular" if win.beat.own else "DwmFlush"
    out["late_ms"], out["pc_load"], out["scale"] = A.late, load.pct(), A.scale
    print(json.dumps(out, indent=1))
    with open(P.OUT / "delay.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(out) + "\n")


def film(seconds: float) -> None:
    s = D.PlaySetup(A.who, D.MAPS[A.map])
    art = P.Art(s)
    ras, w, pan = P.Raster(art), D.Play(s).reset(A.seed), P.Panel()
    h, f = D.Hand(w, A.seed), P.OUT / f"film_{A.map}_{A.who}.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr0", "-s", f"{P.VW}x{P.VH}", "-r", "60", "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-threads", "2",
                          "-pix_fmt", "yuv420p", str(f)], stdin=subprocess.PIPE)
    for i in range(int(seconds * 60)):
        h.step(i / 60)
        p.stdin.write(ras.draw(art.compose(w), pan.get(w, A.who, A.map, A.seed)).constBits())
    p.stdin.close()
    p.wait()
    print(f, w.kills, "kills", w.exp, "EXP")


if __name__ == "__main__":
    app = QApplication([])
    if A.film:
        film(A.film)
    elif A.test:
        test(app, A.test)
    else:
        win = Window(A)
        win.show()
        win.activateWindow()
        app.exec()
