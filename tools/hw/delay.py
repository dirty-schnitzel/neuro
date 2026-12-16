"""PLAN-second-pc P4: the delay from a key to the picture, part by part. One clock for everything: perf_counter, which is
Windows' QueryPerformanceCounter, the same in every process and the one the desktop's own timestamps use.

    python tools/hw/delay.py keys COM8 RUN... [--presses 200]    keys into Notepad on the second PC, by this tool
    python tools/hw/delay.py jump COM8 [--seconds 180]           the user plays through this tool's forwarding
    python tools/hw/delay.py fake RUN...                         the same as `keys` with no board and no card (a test)
    python tools/hw/delay.py loop X Y                            the card alone: its HDMI plug moved to THIS PC
    python tools/hw/delay.py table                               the numbers of every run in OUT

`keys`: the key M, then Backspace, then M, ... one character that comes and goes at one place, each press at a random
moment after the last one was seen. RUN is a name of `RUNS`:
    card          our own reader on the card, no window: a press -> the first card frame that shows it (P4's b)
    everything else: a viewer this tool starts and ends itself (`record` = `python -m neuro record --card`, recording); a press -> this PC's screen shows it (P4's c), read from
    the desktop (DXGI desktop duplication). The time taken is the desktop's own (`LastPresentTime`: when the picture
    with the change was composed); `grab` is how much later this tool had it in hand, which is NOT part of the delay.
    The monitor itself comes after that and is not measured: up to one refresh (6 ms on the 160 Hz one, 17 ms on the 60
    Hz one), then the panel.
Each run first learns where the character is and what it looks like: the pixels that are darker with it than without it
in every frame of 1.2 s, twice - so the blinking caret never counts. A press counts as seen when those pixels are more
than half-way. Nothing seen on the first press, or on 3 in a row = the run stops. Every run ends with release-all.

`jump`: what `neuro forward` does, with the times of each key (the hook called, the command written, the board's answer)
and card_view.py beside it as the user's picture, recording. One beep = play, two = over (after --seconds). Print Screen = off / on. The
take-offs are read from the recording afterwards (delay_jump.py).

`loop`: the second PC taken out of the chain. The card is this PC's extra screen (X Y = any point on it, 1920x1080 at
60 Hz); this tool draws the character there itself. Two runs: drawn -> the desktop composed (`loop_screen`), drawn -> the
card's frame in our hands (`loop_card`); the second less the first = the cable, the card, its USB and our reader.

Outputs: OUT/<run>_<start>.json, the jump run OUT/jump*. (F:\\dev\\maple-corpus\\work\\second-pc\\delay)
"""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import random
import subprocess
import sys
import threading
import time
import winsound
from ctypes import wintypes as w
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE))
sys.path.append(str(HERE.parent.parent))
sys.coinit_flags = 0                                  # comtypes: free-threaded, before its first import
import card_view  # noqa: E402
from card_view import H, W  # noqa: E402
from neuro.forward import KEYS, KeyHook, Forwarder, remote_loop  # noqa: E402
from neuro.leonardo import Leonardo  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\second-pc\delay")
M, BACKSPACE = KEYS[(0x32, False)], KEYS[(0x0E, False)]
USER = ("ffplay -hide_banner -nostats -loglevel error -f dshow -pixel_format yuyv422 -video_size 1920x1080 -framerate 60 "
        "-rtbufsize 200M -fflags nobuffer -flags low_delay -framedrop").split()
CARD_IN = ["-i", f"video={card_view.CARD}"]
VIEW = [sys.executable, str(HERE / "card_view.py")]
AT = (-1920, 261)                                     # the screen the user plays on (1920x1080, 60 Hz): its corner
FULL = ["--borderless", "--x", str(AT[0]), "--y", str(AT[1])]
NOVSYNC = {"SDL_RENDER_VSYNC": "0"}
# name -> (the command, extra environment, how many separate starts share the presses)
RUNS = {
    "card": (None, {}, 1),
    "ffplay": (USER + CARD_IN, {}, 4),                                         # the user's own command
    "ffplay_ext": (USER + ["-sync", "ext"] + CARD_IN, {}, 2),
    "ffplay_fast": (USER + ["-vf", "setpts=PTS/2"] + CARD_IN, {}, 4),          # shows a frame as soon as it is there
    "ffplay_fast_novsync": (USER + ["-vf", "setpts=PTS/2"] + CARD_IN, NOVSYNC, 2),
    "view": (VIEW + FULL, {}, 4),
    "view_rec": (VIEW + FULL + ["--record", "{out}.mkv"], {}, 4),
    # `record --card` (PLAN-card-perception step 1): its window while it records; the recordings go to OUT/record_N/
    "record": ([sys.executable, "-m", "neuro", "record", "--card", "{out}"] + FULL, {}, 4),
}


# ------------------------------------------------------------------------------------------------------- the board
class Board(Leonardo):
    """The board's link, every key command kept: (code, up, written, answered)."""

    def __init__(self, *a, **k):
        self.keylog = []
        super().__init__(*a, **k)

    def on_answer(self, seq, status, micros=None):
        now = self.clock()
        asked = self._open.get(seq)
        super().on_answer(seq, status, micros)
        if asked and asked[0] in "DU":
            self.keylog.append((asked[1], asked[0] == "U", asked[2], now, status))


class FakeBoard:
    """`fake`: the key sets the byte that card_view's fake picture follows."""

    def __init__(self):
        from multiprocessing import shared_memory
        self.shm = shared_memory.SharedMemory(create=True, size=2)
        self.shm.buf[0] = self.shm.buf[1] = 0
        self.keylog, self.ok = [], True

    def send_code(self, code, up):
        t = time.perf_counter()
        if not up:
            self.shm.buf[0] = 1 if code == M else 0
        self.keylog.append((code, up, t, t, 0))

    def close(self):
        self.shm.buf[1] = 1
        time.sleep(0.2)
        self.shm.close()
        self.shm.unlink()


# ------------------------------------------------------------------------------------------------- who sees the key
class Watch:
    """Frames from somewhere, on a thread: `frame(t, t_got, grey)`. While `lo` is an array it keeps the darkest and the
    brightest value of every pixel (learning); once `mask` is set it follows the character and times each change."""

    area = None                                       # x, y, w, h of the picture where the character is looked for

    def __init__(self):
        self.lock = threading.Lock()
        self.lo = self.hi = self.mask = None
        self.learning, self.last = False, None        # last: the newest picture (a still screen sends no other)
        self.box = None                               # x0, y0, x1, y1 of the part being followed
        self.state, self.changes = None, []           # changes: (t, t_got, the new state)
        self.series, self.stop, self.error = [], False, ""

    def frame(self, t, got, g):
        with self.lock:
            self.last = g
            if self.learning:
                self.lo = g.copy() if self.lo is None else cv2.min(self.lo, g)
                self.hi = g.copy() if self.hi is None else cv2.max(self.hi, g)
            if self.mask is None or g.shape != self.mask.shape:
                return
            v = float((g[self.mask].astype(np.float32).mean() - self.off) / (self.on - self.off))
            self.series.append((t, got, v))
            s = v > 0.5
            if s != self.state:
                self.state = s
                self.changes.append((t, got, s))

    def look(self, seconds=1.2, settle=0.4):
        """The darkest and the brightest value of each pixel over `seconds`."""
        time.sleep(settle)
        with self.lock:
            self.lo = self.hi = None if self.last is None else self.last.copy()
            self.learning = True
        time.sleep(seconds)
        with self.lock:
            self.learning = False
            return self.lo, self.hi

    def follow(self, off, on):
        """From two looks without and two with the character: where it is, and how it looks."""
        if any(a is None for pair in off + on for a in pair):
            return "no picture came while learning"
        off_lo, off_hi = cv2.min(off[0][0], off[1][0]), cv2.max(off[0][1], off[1][1])
        on_lo, on_hi = cv2.min(on[0][0], on[1][0]), cv2.max(on[0][1], on[1][1])
        dark = on_hi.astype(int) < off_lo.astype(int) - 40
        light = on_lo.astype(int) > off_hi.astype(int) + 40
        if self.area:                                 # elsewhere the game moves, and Notepad's title and status follow
            x, y, cw, ch = self.area
            for a in (dark, light):
                keep = a[y:y + ch, x:x + cw].copy()
                a[:] = False
                a[y:y + ch, x:x + cw] = keep
        mask = dark if dark.sum() >= light.sum() else light
        if mask.sum() < 6:
            return f"the character was not found ({int(mask.sum())} pixels follow the key)"
        ys, xs = np.nonzero(mask)
        x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
        if x1 - x0 > 250 or y1 - y0 > 250:
            return f"what follows the key is {x1 - x0} x {y1 - y0} px: not one character"
        cut = mask[y0:y1, x0:x1]
        with self.lock:
            self.off = float(off_lo[y0:y1, x0:x1][cut].mean() + off_hi[y0:y1, x0:x1][cut].mean()) / 2
            self.on = float(on_lo[y0:y1, x0:x1][cut].mean() + on_hi[y0:y1, x0:x1][cut].mean()) / 2
            self.box = (int(x0), int(y0), int(x1), int(y1))
            self.mask, self.state, self.changes = cut, False, []
        return ""


class CardWatch(Watch):
    def __init__(self, frames):
        super().__init__()
        self.reader = card_view.Reader(frames, [self._tap]).start()

    def _tap(self, n, t, f):
        g = np.frombuffer(f, np.uint8).reshape(H, W, 2)[..., 0]
        if self.box:
            x0, y0, x1, y1 = self.box
            g = g[y0:y1, x0:x1]
        self.frame(t, t, np.ascontiguousarray(g))

    @property
    def error(self):
        return self.reader.error

    @error.setter
    def error(self, v):
        pass

    def close(self):
        self.reader.close()


class ScreenWatch(Watch):
    """The desktop's pictures of one rectangle (screen coordinates), by DXGI desktop duplication."""

    def __init__(self, rect):
        super().__init__()
        self.rect, self.missed = rect, 0
        self.thread = threading.Thread(target=self._run, name="screen", daemon=True)
        self.ready = threading.Event()
        self.thread.start()
        self.ready.wait(5)

    def _run(self):
        import comtypes
        comtypes.CoInitializeEx()                     # sys.coinit_flags, set at the top
        try:
            self._loop()
        except Exception as e:                        # noqa: BLE001 - told by the run
            self.error = f"{type(e).__name__}: {e}"
        self.ready.set()

    def _loop(self):
        import comtypes
        from dxcam._libs.d3d11 import D3D11_BOX, ID3D11Texture2D
        from dxcam._libs.dxgi import DXGI_OUTDUPL_FRAME_INFO, IDXGIResource
        from dxcam.core.device import Device
        from dxcam.core.dxgi_duplicator import DXGIDuplicator
        from dxcam.core.output import Output
        from dxcam.core.stagesurf import StageSurface
        from dxcam.util.io import enum_dxgi_adapters
        x0, y0, x1, y1 = self.rect
        for ad in enum_dxgi_adapters():
            dev = Device(ad)
            for o in dev.enum_outputs():
                out = Output(o)
                r = out.desc.DesktopCoordinates
                if r.left <= x0 < r.right and r.top <= y0 < r.bottom:
                    break
            else:
                continue
            break
        else:
            raise RuntimeError(f"no screen holds {self.rect}")
        x1, y1 = min(x1, r.right), min(y1, r.bottom)
        base = (x0 - r.left, y0 - r.top, x1 - r.left, y1 - r.top)
        dup = DXGIDuplicator(output=out, device=dev)
        freq, stage, size = dup.performance_frequency, None, None
        self.ready.set()
        while not self.stop:
            info, res = DXGI_OUTDUPL_FRAME_INFO(), ctypes.POINTER(IDXGIResource)()
            try:
                dup.duplicator.AcquireNextFrame(50, ctypes.byref(info), ctypes.byref(res))
            except comtypes.COMError as e:
                if e.hresult & 0xFFFFFFFF == 0x887A0027:      # nothing new on the screen
                    continue
                raise
            try:
                if not int(info.LastPresentTime) and self.last is not None:      # only the mouse moved
                    continue
                self.missed += max(0, int(info.AccumulatedFrames) - 1)
                b = self.box
                bx = (base[0] + b[0], base[1] + b[1], base[0] + b[2], base[1] + b[3]) if b else base
                if size != (bx[2] - bx[0], bx[3] - bx[1]):
                    size = (bx[2] - bx[0], bx[3] - bx[1])
                    if stage:
                        stage.release()
                    stage = StageSurface(output=out, device=dev)
                    stage.release()
                    stage.rebuild(out, dev, size)
                box = D3D11_BOX(bx[0], bx[1], 0, bx[2], bx[3], 1)
                dev.im_context.CopySubresourceRegion(stage.texture, 0, 0, 0, 0, res.QueryInterface(ID3D11Texture2D),
                                                     0, ctypes.byref(box))
                m = stage.map()
                a = np.ctypeslib.as_array(m.pBits, (size[1], m.Pitch))[:, :size[0] * 4].reshape(size[1], size[0], 4)
                g = cv2.cvtColor(a, cv2.COLOR_BGRA2GRAY)
                stage.unmap()
                got = time.perf_counter()
            finally:
                dup.duplicator.ReleaseFrame()
            self.frame(int(info.LastPresentTime) / freq, got, g)

    def close(self):
        self.stop = True
        self.thread.join(2)


def window_of(pid: int, wait: float = 10.0):
    """The client rectangle (screen coordinates) of the process's window; the window is put above all others,
    its picture at AT (the title bar then lies outside the screen): as the user watches it."""
    u = ctypes.WinDLL("user32")
    proc = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    u.SetWindowPos.argtypes = [w.HWND, w.HWND] + [ctypes.c_int] * 4 + [w.UINT]
    end = time.perf_counter() + wait
    while time.perf_counter() < end:
        found = []

        def each(h, _):
            p = w.DWORD()
            u.GetWindowThreadProcessId(w.HWND(h), ctypes.byref(p))
            r = w.RECT()
            u.GetClientRect(w.HWND(h), ctypes.byref(r))
            if p.value == pid and u.IsWindowVisible(w.HWND(h)) and r.right >= 640:
                found.append((h, r.right, r.bottom))
            return True

        u.EnumWindows(proc(each), 0)
        if found:
            h, cw, ch = found[0]
            pt, r = w.POINT(0, 0), w.RECT()
            u.ClientToScreen(w.HWND(h), ctypes.byref(pt))
            u.GetWindowRect(w.HWND(h), ctypes.byref(r))
            u.SetWindowPos(h, w.HWND(-1), AT[0] - (pt.x - r.left), AT[1] - (pt.y - r.top), 0, 0, 0x11)
            time.sleep(0.3)
            u.ClientToScreen(w.HWND(h), ctypes.byref(pt := w.POINT(0, 0)))
            return pt.x, pt.y, pt.x + cw, pt.y + ch
        time.sleep(0.1)
    return None


# ------------------------------------------------------------------------------------------------------------ a run
def type_keys(board, watch, presses: int, rng: random.Random) -> dict:
    """Learns the character, then types it and takes it away again, `presses` times in all."""
    def tap(code):
        board.send_code(code, False)
        t = time.perf_counter() + rng.uniform(0.045, 0.09)
        while time.perf_counter() < t:
            time.sleep(0.001)
        board.send_code(code, True)

    off, on = [], []
    for _ in range(2):
        off.append(watch.look())
        tap(M)
        on.append(watch.look())
        tap(BACKSPACE)
    time.sleep(0.5)
    why = watch.follow(off, on)
    if why or watch.error:
        return {"error": why or watch.error}
    time.sleep(0.5)
    rows, lost = [], 0
    first = len(board.keylog)
    for i in range(presses):
        time.sleep(rng.uniform(0.12, 0.42))
        want = not watch.state
        n = len(watch.changes)
        t0 = time.perf_counter()
        tap(M if want else BACKSPACE)
        while len(watch.changes) <= n and time.perf_counter() - t0 < 1.0 and not watch.error:
            time.sleep(0.002)
        if watch.error or not board.ok:
            return {"error": watch.error or "the board's link is lost", "rows": rows}
        c = watch.changes[n] if len(watch.changes) > n else None
        rows.append([t0, bool(want), c[0] if c else None, c[1] if c else None, len(watch.changes) - n])
        lost = 0 if c else lost + 1
        if lost >= 3 or (i == 0 and not c):
            return {"error": f"{lost} presses in a row not seen", "rows": rows}
    time.sleep(0.2)
    downs = [k for k in board.keylog[first:] if not k[1]]
    if watch.state:
        tap(BACKSPACE)
    return {"rows": rows, "downs": downs, "box": watch.box, "off": watch.off, "on": watch.on,
            "pixels": int(watch.mask.sum()), "series": watch.series}


def run(name: str, start: int, board, presses: int, fake: bool) -> dict:
    cmd, env, _ = RUNS[name]
    rng = random.Random(f"{name}{start}")
    stem = OUT / ("fake" if fake else "") / f"{name}_{start}"
    stem.parent.mkdir(parents=True, exist_ok=True)
    p = log = None
    try:
        if cmd is None:
            src = card_view.fake_frames(board.shm.name) if fake else card_view.card_frames()
            watch = CardWatch(src)
            time.sleep(1.0)
        else:
            cmd = [c.replace("{out}", str(stem)) for c in cmd]
            if cmd[0] == sys.executable:
                cmd += ["--log", f"{stem}.view.npz"] + (["--source", f"fake:{board.shm.name}"] if fake else [])
            elif fake:
                return {"error": "ffplay needs the card"}
            log = open(f"{stem}.txt", "w", encoding="utf-8")
            p = subprocess.Popen(cmd, env={**os.environ, **env}, stdout=log, stderr=log, cwd=str(HERE.parent.parent))
            rect = window_of(p.pid) if cmd[0] != sys.executable else window_of_tree(p)
            if rect is None:
                return {"error": f"no window; see {stem}.txt"}
            time.sleep(2.0)
            watch = ScreenWatch(rect)
        r = type_keys(board, watch, presses, rng)
        r["window"] = None if cmd is None else rect
        r["updates_missed"] = getattr(watch, "missed", 0)
        watch.close()
    finally:
        if p is not None:
            close_viewer(p)
        if log:
            log.close()
    np.save(f"{stem}.series.npy", np.array(r.pop("series", [])))
    Path(f"{stem}.json").write_text(json.dumps({"run": name, "start": start, "cmd": cmd, **r}), encoding="utf-8")
    return r


class DrawBoard:
    """`loop`: the key draws the character (or takes it away) on this PC's screen at X Y."""

    def __init__(self, x, y):
        self.win = card_view.Window("loop", x, y, True)
        self.flip = card_view.Flip(self.win.hwnd)
        self.event = card_view.k32.CreateEventW(None, False, False, None)
        self.keylog, self.ok, self.pics = [], True, []
        for on in (0, 1):
            a = np.empty((H, W, 2), np.uint8)
            a[..., 0], a[..., 1] = 235, 128
            if on:
                a[530:550, 940:980, 0] = 16                      # half-way down: the mean of the screen's scan
            self.pics.append(a.reshape(-1))
        self._show(0)

    def _show(self, i):
        self.flip.show(self.pics[i])
        self.win.wait(self.event, 0)

    def send_code(self, code, up):
        t = time.perf_counter()
        if not up:
            self._show(1 if code == M else 0)
        self.keylog.append((code, up, t, time.perf_counter(), 0))

    def close(self):
        card_view.u32.DestroyWindow(w.HWND(self.win.hwnd))


def screen_at(x, y):
    u = card_view.u32
    u.MonitorFromPoint.restype, u.MonitorFromPoint.argtypes = w.HMONITOR, [w.POINT, w.DWORD]

    class Info(ctypes.Structure):
        _fields_ = [("size", w.DWORD), ("mon", w.RECT), ("work", w.RECT), ("flags", w.DWORD)]

    i = Info()
    i.size = ctypes.sizeof(Info)
    h = u.MonitorFromPoint(w.POINT(x, y), 0)
    if not h or not u.GetMonitorInfoW(w.HMONITOR(h), ctypes.byref(i)):
        raise SystemExit(f"no screen at {x}, {y}")
    return i.mon.left, i.mon.top, i.mon.right, i.mon.bottom


def loop(x, y, presses, parts=("loop_screen", "loop_card"), starts=1) -> None:
    r = screen_at(x, y)
    print(f"the screen: {r}")
    if (r[2] - r[0], r[3] - r[1]) != (W, H):
        raise SystemExit("it must be 1920x1080")
    for name, start in [(n, i + 1) for n in parts for i in range(starts)]:
        board = DrawBoard(r[0], r[1])
        time.sleep(1.0)
        watch = ScreenWatch(r) if name == "loop_screen" else CardWatch(card_view.card_frames())
        time.sleep(1.0)
        d = type_keys(board, watch, presses, random.Random(f"{name}{start}"))
        watch.close()
        board.close()
        np.save(OUT / f"{name}_{start}.series.npy", np.array(d.pop("series", [])))
        (OUT / f"{name}_{start}.json").write_text(json.dumps({"run": name, "start": start, **d}), encoding="utf-8")
        print(f"{name}: " + (d.get("error") or line([v[0] for v in delays(d)])), flush=True)


def window_of_tree(p):
    """Python in a venv is a launcher whose child owns the window."""
    end = time.perf_counter() + 10
    while time.perf_counter() < end:
        for pid in (p.pid, *children(p.pid)):
            r = window_of(pid, 0.05)
            if r:
                return r
        time.sleep(0.1)
    return None


class _Proc(ctypes.Structure):
    _fields_ = [("size", w.DWORD), ("usage", w.DWORD), ("pid", w.DWORD), ("heap", ctypes.c_size_t),
                ("module", w.DWORD), ("threads", w.DWORD), ("parent", w.DWORD), ("base", w.LONG), ("flags", w.DWORD),
                ("exe", ctypes.c_char * 260)]


def children(pid: int) -> list:
    k = ctypes.WinDLL("kernel32")
    k.CreateToolhelp32Snapshot.restype = w.HANDLE
    s = w.HANDLE(k.CreateToolhelp32Snapshot(2, 0))
    e, out = _Proc(), []
    e.size = ctypes.sizeof(_Proc)
    ok = k.Process32First(s, ctypes.byref(e))
    while ok:
        if e.parent == pid:
            out.append(e.pid)
        ok = k.Process32Next(s, ctypes.byref(e))
    k.CloseHandle(s)
    return out


def close_viewer(p) -> None:
    """Ends a viewer THIS tool started: its window is asked to close (card_view then writes its files), else ended."""
    u = ctypes.WinDLL("user32")
    pids = {p.pid, *children(p.pid)}
    proc = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)

    def each(h, _):
        q = w.DWORD()
        u.GetWindowThreadProcessId(w.HWND(h), ctypes.byref(q))
        if q.value in pids:
            u.PostMessageW(w.HWND(h), 0x10, 0, 0)
        return True

    u.EnumWindows(proc(each), 0)
    try:
        p.wait(60)
    except subprocess.TimeoutExpired:
        p.kill()


# ------------------------------------------------------------------------------------------------------ the numbers
def line(v, unit=1000.0) -> str:
    v = np.asarray([x for x in v if x is not None], float) * unit
    if not len(v):
        return "n 0"
    p10, p50, p90 = np.percentile(v, (10, 50, 90))
    return f"n {len(v):4d}  p10 {p10:6.1f}  p50 {p50:6.1f}  p90 {p90:6.1f}  max {v.max():6.1f}  p90-p10 {p90 - p10:5.1f}"


def delays(r: dict) -> list:
    """One row per press seen: (the command written -> seen, the command -> the board's answer, the grab's own)."""
    downs = r["downs"]
    return [(c - d[2], d[3] - d[2], g - c) for (t0, _, c, g, _), d in zip(r["rows"], downs) if c is not None]


def table(folder: Path) -> None:
    by: dict = {}
    for f in sorted(folder.glob("*.json")):
        r = json.loads(f.read_text(encoding="utf-8"))
        if isinstance(r, dict) and (r.get("run") in RUNS or str(r.get("run")).startswith("loop")):
            by.setdefault(r["run"], []).append(r)
    for name in (*RUNS, "loop_screen", "loop_card"):
        rs = by.get(name, [])
        good = [r for r in rs if not r.get("error")]
        for r in rs:
            if r.get("error"):
                print(f"{name} start {r['start']}: {r['error']}")
        if not good:
            continue
        d = [x for r in good for x in delays(r)]
        print(f"{name:20s} key -> seen       {line([x[0] for x in d])}")
        print(f"{'':20s} key -> answer     {line([x[1] for x in d])}")
        if name != "card":
            print(f"{'':20s} the grab's own    {line([x[2] for x in d])}")
        if len(good) > 1:
            print(f"{'':20s} p50 by start      " + "  ".join(f"{np.median([x[0] for x in delays(r)]) * 1000:.1f}" for r in good))
        lost = sum(1 for r in good for x in r["rows"] if x[2] is None)
        more = sum(1 for r in good for x in r["rows"] if x[4] > 1)
        if lost or more:
            print(f"{'':20s} {lost} presses not seen, {more} with more than one change")


# ------------------------------------------------------------------------------------- the user's keys, by this tool
class StampedHook(KeyHook):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.calls = []                               # (called, decided, scan, up, swallowed)

    def handle(self, vk, scan, flags):
        t = time.perf_counter()
        s = super().handle(vk, scan, flags)
        self.calls.append((t, time.perf_counter(), scan, bool(flags & 0x80), s))
        return s


def jump(port: str, seconds: float, extra: list) -> int:
    stem = OUT / time.strftime("jump_%H%M%S")
    OUT.mkdir(parents=True, exist_ok=True)
    board = Board(port)
    log = open(f"{stem}.txt", "w", encoding="utf-8")
    view = subprocess.Popen(VIEW + ["--record", f"{stem}.mkv", "--log", f"{stem}.view.npz"] + extra, stdout=log,
                            stderr=log)
    hook = StampedHook(Forwarder(board, remote=True), switch_vk=0x2C).start()
    print(hook.error or f"forwarding ON for {seconds:g} s: Print Screen = off / on", flush=True)
    winsound.Beep(1100, 300)                          # one beep: play; two: over, the keyboard is this PC's
    end = time.perf_counter() + seconds
    rc = 0
    try:
        while time.perf_counter() < end and not rc and view.poll() is None:
            rc = remote_loop(hook.fwd, board, hook.take_switch, polls=10)
    except KeyboardInterrupt:
        pass
    finally:
        hook.stop()
        board.close()
        print("forwarding ended: your keys are this PC's", flush=True)
        winsound.Beep(700, 200)
        winsound.Beep(700, 200)
        close_viewer(view)
        log.close()
        Path(f"{stem}.json").write_text(json.dumps({"hook": hook.calls, "board": board.keylog,
                                                    "lag_max_ms": hook.lag_max}), encoding="utf-8")
        print(hook.fwd.stats() + f"; hook lag max {hook.lag_max} ms")
        print(board.stats())
        hook_table(hook.calls, board.keylog)
        print(stem)
    return rc


def hook_table(calls, keylog) -> None:
    """P4's a. Every command is written while its hook call runs: paired by that."""
    write, answer = [], []
    for code, up, t, ans, status in keylog:
        c = next((c for c in calls if c[0] <= t <= c[1] and c[4]), None)
        if c:
            write.append(t - c[0])
            answer.append(ans - c[0])
    print(f"the hook called -> the command written   {line(write)}")
    print(f"the hook called -> the board's answer    {line(answer)}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    k = sub.add_parser("keys")
    k.add_argument("port")
    k.add_argument("--area", default="", metavar="X,Y,W,H", help="where in the card's picture the character appears")
    f = sub.add_parser("fake")
    for s in (k, f):
        s.add_argument("runs", nargs="+", choices=list(RUNS))
        s.add_argument("--presses", type=int, default=200, help="per run, shared by its starts")
        s.add_argument("--out", type=Path, default=None, help="the outputs into this folder instead of OUT (a run "
                       "overwrites the files of an earlier run of the same name)")
    j = sub.add_parser("jump")
    j.add_argument("port")
    j.add_argument("--seconds", type=float, default=180)
    j.add_argument("--window", action="store_true", help="a window with a title bar, not the whole screen at AT")
    o = sub.add_parser("loop")
    o.add_argument("x", type=int)
    o.add_argument("y", type=int)
    o.add_argument("--presses", type=int, default=200)
    o.add_argument("--starts", type=int, default=1, help="the card opened this many times, --presses each")
    o.add_argument("--only", choices=("loop_screen", "loop_card"))
    t = sub.add_parser("table")
    t.add_argument("--folder", type=Path, default=OUT)
    a = ap.parse_args()
    card_view.u32.SetProcessDpiAwarenessContext(card_view.P(-4))
    if a.cmd == "table":
        table(a.folder)
        return 0
    card_view.k32.SetPriorityClass(card_view.k32.GetCurrentProcess(), card_view.HIGH)
    sys.setswitchinterval(0.0005)
    if a.cmd == "jump":
        return jump(a.port, a.seconds, [] if a.window else FULL)
    if a.cmd == "loop":
        loop(a.x, a.y, a.presses, (a.only,) if a.only else ("loop_screen", "loop_card"), a.starts)
        return 0
    if getattr(a, "area", ""):
        Watch.area = tuple(map(int, a.area.split(",")))
    if getattr(a, "out", None):
        globals()["OUT"] = a.out
    board = Board(a.port) if a.cmd == "keys" else FakeBoard()
    try:
        for name in a.runs:
            starts = RUNS[name][2]
            for s in range(starts):
                r = run(name, s + 1, board, a.presses // starts, a.cmd == "fake")
                seen = delays(r) if not r.get("error") else []
                print(f"{name} {s + 1}/{starts}: " + (r.get("error") or line([x[0] for x in seen])), flush=True)
                if r.get("error"):                    # maybe the wrong window is in front: no more keys
                    return 1
    except KeyboardInterrupt:
        print("stopped")
    finally:
        board.close()                                 # release-all, then the port
        print("every key released" + (f"; {board.stats()}" if isinstance(board, Board) else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
