"""Shared helpers for the dashboard-window measurements (not run on its own).

The stand-in's painted pattern, DISPLAY2's geometry, the grabber thread (dxcam every new frame + mss every few),
Win32 helpers (foreground, window info), and SendInput mouse helpers that refuse to press unless the point is over
one of OUR windows (never the real game).
"""
import ctypes
import json
import sys
import threading
import time
from ctypes import wintypes
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
OUT.mkdir(exist_ok=True)
REPO = Path(r"C:\Users\Yoav\dev\neuro\.claude\worktrees\dashboard-plan")
W, H = 1366, 768
MON = (-1920, 261, 0, 1341)                     # DISPLAY2
HOLE = (MON[2] - W, MON[1], MON[2], MON[1] + H)  # the game's client: x -1366..0, y 261..1029

user32 = ctypes.WinDLL("user32", use_last_error=True)
dwmapi = ctypes.WinDLL("dwmapi")
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
user32.GetForegroundWindow.restype = wintypes.HWND
user32.WindowFromPoint.restype = wintypes.HWND
user32.WindowFromPoint.argtypes = [wintypes.POINT]
user32.GetAncestor.restype = wintypes.HWND
user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                ctypes.c_int, wintypes.UINT]
user32.FindWindowW.restype = wintypes.HWND


def pattern():
    y, x = np.mgrid[0:H, 0:W]
    b = (x & 255).astype(np.uint8)
    g = (y & 255).astype(np.uint8)
    r = (((x >> 8) * 40 + (y >> 8) * 90 + (x ^ y)) & 255).astype(np.uint8)
    return np.dstack([b, g, r])


PAT = pattern()


def pid_of(h):
    p = wintypes.DWORD()
    user32.GetWindowThreadProcessId(h, ctypes.byref(p))
    return p.value


def title(h):
    b = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(h, b, 256)
    return b.value


def fg():
    return user32.GetForegroundWindow() or 0


def rect(h):
    r = wintypes.RECT()
    user32.GetWindowRect(h, ctypes.byref(r))
    return [r.left, r.top, r.right, r.bottom]


def client(h):
    r = wintypes.RECT()
    user32.GetClientRect(h, ctypes.byref(r))
    p = wintypes.POINT(0, 0)
    user32.ClientToScreen(h, ctypes.byref(p))
    return [p.x, p.y, p.x + r.right, p.y + r.bottom]


def corner(h):
    v = ctypes.c_int(-1)
    hr = dwmapi.DwmGetWindowAttribute(h, 33, ctypes.byref(v), 4)
    return v.value if hr == 0 else f"hr {hr & 0xFFFFFFFF:#x}"


def wstate(h):
    ex = user32.GetWindowLongPtrW(h, -20) & 0xFFFFFFFF
    return {"rect": rect(h), "client": client(h), "style": user32.GetWindowLongPtrW(h, -16) & 0xFFFFFFFF,
            "exstyle": ex, "topmost": bool(ex & 8), "corner": corner(h)}


def game_guard():
    """True when the real game is the foreground window: on-screen tests must stop."""
    g = user32.FindWindowW(None, "MapleStory")
    return bool(g) and fg() == g


# ---------------------------------------------------------------- mouse (SendInput), only over our own windows
class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", ctypes.c_long), ("dy", ctypes.c_long), ("mouseData", wintypes.DWORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]


class INPUT(ctypes.Structure):
    class _U(ctypes.Union):
        _fields_ = [("mi", MOUSEINPUT), ("pad", ctypes.c_byte * 32)]
    _anonymous_ = ("u",)
    _fields_ = [("type", wintypes.DWORD), ("u", _U)]


def _send(flags, x=None, y=None, data=0):
    i = INPUT()
    i.type = 0
    if x is not None:
        vx, vy = user32.GetSystemMetrics(76), user32.GetSystemMetrics(77)
        vw, vh = user32.GetSystemMetrics(78), user32.GetSystemMetrics(79)
        i.mi.dx = round((x - vx) * 65535 / (vw - 1))
        i.mi.dy = round((y - vy) * 65535 / (vh - 1))
        flags |= 0x0001 | 0x8000 | 0x4000          # MOVE | ABSOLUTE | VIRTUALDESK
    i.mi.dwFlags = flags
    i.mi.mouseData = data & 0xFFFFFFFF
    return user32.SendInput(1, ctypes.byref(i), ctypes.sizeof(i))


class UnsafePoint(Exception):
    pass


def ours_at(x, y, pids):
    h = user32.WindowFromPoint(wintypes.POINT(x, y))
    return h and pid_of(h) in pids, h


def move(x, y):
    _send(0, x, y)


def check_point(x, y, pids):
    ok, h = ours_at(x, y, pids)
    if not ok:
        raise UnsafePoint(f"({x},{y}) is over hwnd {h} pid {pid_of(h) if h else None} '{title(h) if h else ''}'")
    if game_guard():
        raise UnsafePoint("the game is the foreground window")


def click(x, y, pids, hold=0.05):
    check_point(x, y, pids)
    move(x, y)
    time.sleep(0.02)
    check_point(x, y, pids)
    _send(0x0002)
    time.sleep(hold)
    _send(0x0004)


def press(x, y, pids):
    check_point(x, y, pids)
    move(x, y)
    time.sleep(0.02)
    _send(0x0002)


def release():
    _send(0x0004)


def wheel(x, y, pids, clicks=-3):
    check_point(x, y, pids)
    move(x, y)
    time.sleep(0.02)
    _send(0x0800, data=120 * clicks)


class Cursor:
    def __enter__(self):
        self.p = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(self.p))
        return self

    def __exit__(self, *a):
        user32.SetCursorPos(self.p.x, self.p.y)


# ---------------------------------------------------------------- foreign windows above the stand-in
_ENUM = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)


def cloaked(h):
    v = ctypes.c_int(0)
    dwmapi.DwmGetWindowAttribute(h, 14, ctypes.byref(v), 4)
    return v.value != 0


def foreign_above(standin, our_pids, box=HOLE):
    """Visible, uncloaked top-level windows of OTHER processes that are above `standin` in z-order (EnumWindows
    goes top to bottom) and intersect `box`: [(pid, class, title, rect)]."""
    out = []
    found = [False]

    def cb(h, lp):
        if h == standin:
            found[0] = True
            return False
        if not user32.IsWindowVisible(h) or cloaked(h):
            return True
        r = rect(h)
        if r[2] <= box[0] or r[0] >= box[2] or r[3] <= box[1] or r[1] >= box[3]:
            return True
        p = pid_of(h)
        if p in our_pids:
            return True
        c = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(h, c, 64)
        out.append((p, c.value, title(h), r))
        return True
    user32.EnumWindows(_ENUM(cb), 0)
    return out


# ---------------------------------------------------------------- grabber
def diff_client(img):
    """img = BGR of the whole DISPLAY2 (1080x1920). Differing pixel count in the hole."""
    c = img[0:H, MON[2] - MON[0] - W:MON[2] - MON[0], :3]
    d = np.any(c != PAT, axis=2)
    return int(d.sum()), d


class Grabber(threading.Thread):
    """dxcam: every new frame of DISPLAY2; mss: every `mss_every` loops. Each record: t (perf_counter), source,
    phase, pixels differing in the hole. The first mismatching frame of each (phase, source) is saved as PNG."""

    def __init__(self, tag, mss_every=4):
        super().__init__(daemon=True)
        self.tag, self.mss_every = tag, mss_every
        self.phase = "start"
        self.recs = []
        self.saved = set()
        self.stop_ev = threading.Event()
        self.ready = threading.Event()
        self.lock = threading.Lock()
        self.standin = None
        self.pids = set()

    def set_phase(self, p):
        with self.lock:
            self.phase = p

    def _rec(self, img, src, fa0=()):
        n, d = diff_client(img)
        with self.lock:
            ph = self.phase
        fa = (foreign_above(self.standin, self.pids) if self.standin else []) + list(fa0)
        self.recs.append({"t": time.perf_counter(), "src": src, "phase": ph, "diff": n,
                          "foreign": [f"{f[1]}:{f[2]}" for f in fa]})
        if fa:
            return
        if n and (ph, src) not in self.saved:
            self.saved.add((ph, src))
            import cv2
            ys, xs = np.where(d)
            self.recs[-1]["box"] = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
            safe = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in ph)
            cv2.imwrite(str(OUT / f"{self.tag}_{safe}_{src}_grab.png"), np.ascontiguousarray(img[:, :, :3]))
            cv2.imwrite(str(OUT / f"{self.tag}_{safe}_{src}_mask.png"), (d * 255).astype(np.uint8))

    def run(self):
        sys.path.insert(0, str(REPO))
        from neuro import capture
        import mss
        outs = capture.dxgi_outputs()
        idx = capture.pick_output(MON, [o[2] for o in outs])
        d, o, _ = outs[idx]
        cam = capture.camera(d, o)
        k = 0
        with mss.mss() as s:
            self.ready.set()
            while not self.stop_ev.is_set():
                fa0 = foreign_above(self.standin, self.pids) if self.standin else []
                img = cam.grab()
                if img is not None:
                    self._rec(img, "dxcam", fa0)
                k += 1
                if k % self.mss_every == 0:
                    fa0 = foreign_above(self.standin, self.pids) if self.standin else []
                    shot = np.array(s.grab({"left": MON[0], "top": MON[1], "width": 1920, "height": 1080}))
                    self._rec(shot, "mss", fa0)
                time.sleep(0.004)

    def summary(self, t0=None):
        out = {}
        for r in self.recs:
            k = r["phase"]
            o = out.setdefault(k, {"dxcam_frames": 0, "dxcam_bad": 0, "mss_frames": 0, "mss_bad": 0, "max_diff": 0,
                                   "foreign_frames": 0})
            if r.get("foreign"):
                o["foreign_frames"] += 1
                o.setdefault("foreign_who", sorted(set(r["foreign"])))
                continue
            o[f"{r['src']}_frames"] += 1
            if r["diff"]:
                o[f"{r['src']}_bad"] += 1
                o["max_diff"] = max(o["max_diff"], r["diff"])
                if "box" in r:
                    o.setdefault("first_bad_box", {})[r["src"]] = r["box"]
        return out


def mss_monitor():
    import mss
    with mss.mss() as s:
        return np.array(s.grab({"left": MON[0], "top": MON[1], "width": 1920, "height": 1080}))[:, :, :3]


def dump(name, obj):
    p = OUT / name
    p.write_text(json.dumps(obj, indent=1, default=str), encoding="utf-8")
    return p
