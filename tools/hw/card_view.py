"""The capture card's picture in a window with as little delay as this PC allows (PLAN-second-pc P4, a prototype).

    python tools/hw/card_view.py                         watch the card (close the window to quit)
    python tools/hw/card_view.py --record FILE.mkv       the same, and every frame into a lossless file

How it works, and why each piece:
  - a reader thread takes the card's raw YUY2 bytes through PyAV (ffmpeg's library, its DirectShow input) inside this
    process: no pipe, no decoder, no clock. Only the NEWEST frame is kept: a frame the window could not show in time
    is dropped, so no queue can build up (ffplay shows every frame on the stream's own clock);
  - the window is a Direct3D 11 flip-model swap chain: the raw bytes go to the GPU as they are, a small shader makes
    RGB of them (BT.709 limited range: what the card really sends, card_exact.py), Present with no wait for the
    screen's refresh and DXGI's tearing flag. The flag is what makes it fast: without it Windows queued our 60 frames a
    second in front of the 60 Hz screen's own 60, 35-59 ms from a drawn picture to the desktop against 9-12 with it
    (2026-12-15, p50s of 40 presses; `--no-tear`, `--vsync` to compare). Its price: a line across the picture may show;
  - `--record`: the reader also hands each frame to a writer thread, which pipes it into an ffmpeg process of its own
    (H.264 lossless, yuv422p = the card's planes), at a lower priority. The window never waits for it. Beside the file:
    FILE.times.npy, the arrival of each frame (perf_counter seconds = the PC-wide clock). Frames wait in memory when
    the encoder is slow; past `--queue` of them one is dropped and counted.

For the measurements (delay.py): `--log FILE.npz` writes each frame's arrival and present times, with `--crop X,Y,W,H`
also that part of its brightness; `--source fake:NAME` draws its own picture (a square that follows the byte of the shared
memory NAME) instead of the card's, to test the tools without a card; `--out null` opens no window.
"""
from __future__ import annotations

import argparse
import ctypes
import queue
import subprocess
import sys
import threading
import time
from ctypes import wintypes as w
from pathlib import Path

import numpy as np

W, H = 1920, 1080
CARD = "USB3 Video"
BELOW_NORMAL, HIGH = 0x4000, 0x80

u32 = ctypes.WinDLL("user32", use_last_error=True)
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.CreateEventW.restype = w.HANDLE
k32.SetEvent.argtypes = [w.HANDLE]
k32.GetModuleHandleW.restype = w.HMODULE
k32.GetModuleHandleW.argtypes = [w.LPCWSTR]
k32.GetCurrentProcess.restype = w.HANDLE
k32.SetPriorityClass.argtypes = [w.HANDLE, w.DWORD]


# ------------------------------------------------------------------------------------------------------ sources
def card_frames(name: str = CARD):
    """Yields each frame of the card as it arrives: (perf_counter, the packet - a buffer of W * H * 2 bytes, YUYV)."""
    import av
    c = av.open(f"video={name}", format="dshow", options={
        "pixel_format": "yuyv422", "video_size": f"{W}x{H}", "framerate": "60", "rtbufsize": "200M",
        "fflags": "nobuffer", "probesize": "32", "analyzeduration": "0"})
    try:
        for p in c.demux(video=0):
            t = time.perf_counter()
            if p.size == W * H * 2:
                yield t, p
    finally:
        c.close()


def fake_frames(shm_name: str, fps: float = 60.0):
    """A grey picture with a dark square while the shared byte is 1; a thin line blinks beside it, like a caret."""
    from multiprocessing import shared_memory
    m = shared_memory.SharedMemory(name=shm_name)
    pics = {}
    for on in (0, 1):
        for caret in (0, 1):
            a = np.empty((H, W, 2), np.uint8)
            a[..., 0], a[..., 1] = 235, 128
            if on:
                a[300:307, 400:409, 0] = 16
            if caret:
                a[296:310, 411 if on else 399, 0] = 16
            pics[on, caret] = a.reshape(-1)
    t0, i = time.perf_counter(), 0
    try:
        while m.buf[1] == 0:                          # byte 1 = quit
            i += 1
            left = t0 + i / fps - time.perf_counter()
            if left > 0:
                time.sleep(left)
            yield time.perf_counter(), pics[m.buf[0], int(time.perf_counter() / 0.53) % 2]
    finally:
        m.close()


class Reader:
    """Runs a source on its own thread and keeps the newest frame: `take()` -> (number, arrival, frame) or None.
    `event` (a Windows event) is set at each frame; `taps` are called with every frame, on the reader's thread."""

    def __init__(self, frames, taps=()):
        self.frames, self.taps = frames, list(taps)
        self.event = k32.CreateEventW(None, False, False, None)
        self.newest, self.n, self.error, self.ended = None, 0, "", False
        self.stop = False
        self.thread = threading.Thread(target=self._run, name="card", daemon=True)

    def start(self):
        self.thread.start()
        return self

    def _run(self):
        try:
            for t, f in self.frames:
                if self.stop:
                    break
                self.n += 1
                self.newest = (self.n, t, f)
                k32.SetEvent(self.event)
                for tap in self.taps:
                    tap(self.n, t, f)
        except Exception as e:                        # noqa: BLE001 - told by the window's loop
            self.error = f"{type(e).__name__}: {e}"
        self.frames.close()
        self.ended = True
        k32.SetEvent(self.event)

    def take(self):
        f, self.newest = self.newest, None
        return f

    def close(self):
        self.stop = True
        self.thread.join(3)


class Recorder:
    """A tap: every frame -> a lossless file, by an ffmpeg process fed from a thread of its own."""

    def __init__(self, path: Path, most: int = 300):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path, self.most = path, most
        self.q: queue.SimpleQueue = queue.SimpleQueue()
        self.times, self.dropped, self.deepest = [], 0, 0
        self.err = open(path.with_suffix(".ffmpeg.txt"), "w", encoding="utf-8")
        self.p = subprocess.Popen(
            ["ffmpeg", "-hide_banner", "-loglevel", "warning", "-y", "-f", "rawvideo", "-pixel_format", "yuyv422",
             "-video_size", f"{W}x{H}", "-framerate", "60", "-i", "-", "-c:v", "libx264", "-preset", "ultrafast",
             "-qp", "0", "-pix_fmt", "yuv422p", str(path)],
            stdin=subprocess.PIPE, stderr=self.err, bufsize=0, creationflags=BELOW_NORMAL)
        self.thread = threading.Thread(target=self._run, name="record", daemon=True)
        self.thread.start()

    def __call__(self, n, t, f):
        depth = self.q.qsize()
        self.deepest = max(self.deepest, depth)
        if depth >= self.most:
            self.dropped += 1
            return
        self.times.append(t)
        self.q.put(f)

    def _run(self):
        while (f := self.q.get()) is not None:
            mv = memoryview(f).cast("B") if not isinstance(f, np.ndarray) else memoryview(f)
            try:
                while len(mv):
                    mv = mv[self.p.stdin.write(mv):]
            except OSError:
                return

    def close(self):
        self.q.put(None)
        self.thread.join(60)
        self.p.stdin.close()
        rc = self.p.wait(60)
        self.err.close()
        np.save(self.path.with_suffix(".times.npy"), np.array(self.times))
        print(f"recorded {len(self.times)} frames -> {self.path} (ffmpeg {rc}); {self.dropped} dropped, at most "
              f"{self.deepest} waiting")


# ------------------------------------------------------------------------------------------- Direct3D, by vtable
def call(obj, index, *args, types=(), res=ctypes.c_long):
    """Method `index` of a COM object; raises on a failed HRESULT."""
    f = ctypes.WINFUNCTYPE(res, ctypes.c_void_p, *types)(
        ctypes.cast(ctypes.cast(obj, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))[index])
    r = f(obj, *args)
    if res is ctypes.c_long and r < 0:
        raise OSError(f"COM method {index}: {r & 0xFFFFFFFF:#010x}")
    return r


def guid(s: str):
    import uuid
    return (ctypes.c_ubyte * 16).from_buffer_copy(uuid.UUID(s).bytes_le)


P, U, I = ctypes.c_void_p, ctypes.c_uint, ctypes.c_int


class SwapDesc(ctypes.Structure):
    _fields_ = [("Width", U), ("Height", U), ("Format", U), ("Stereo", I), ("Count", U), ("Quality", U),
                ("Usage", U), ("Buffers", U), ("Scaling", U), ("Effect", U), ("Alpha", U), ("Flags", U)]


class TexDesc(ctypes.Structure):
    _fields_ = [(n, U) for n in ("Width", "Height", "Mips", "Array", "Format", "Count", "Quality", "Usage", "Bind",
                                 "Cpu", "Misc")]


class Mapped(ctypes.Structure):
    _fields_ = [("data", P), ("row", U), ("depth", U)]


class Viewport(ctypes.Structure):
    _fields_ = [(n, ctypes.c_float) for n in ("x", "y", "w", "h", "near", "far")]


SHADER = b"""
Texture2D<float4> src : register(t0);               // one texel = two pixels: Y0 U Y1 V
float4 vs(uint i : SV_VertexID) : SV_Position { return float4(i == 1 ? 3 : -1, i == 2 ? -3 : 1, 0, 1); }
float4 ps(float4 p : SV_Position) : SV_Target {
    int2 at = int2(p.xy);
    float4 m = src.Load(int3(at.x / 2, at.y, 0)) * 255.0;
    float y = ((at.x & 1) ? m.b : m.r) - 16.0, u = m.g - 128.0, v = m.a - 128.0;
    float l = y / 219.0;
    return float4(l + 1.5748 * v / 224.0, l - 0.1873 * u / 224.0 - 0.4681 * v / 224.0, l + 1.8556 * u / 224.0, 1);
}"""


class Flip:
    """The swap chain: `show(buffer)` puts one YUYV frame on the window, returns when Present came back."""

    def __init__(self, hwnd, vsync: bool = False, tear: bool = False):
        d3d, dxgi = ctypes.WinDLL("d3d11"), ctypes.WinDLL("dxgi")
        comp = ctypes.WinDLL("d3dcompiler_47")
        self.dev, self.ctx, fac, self.sc = P(), P(), P(), P()
        hr = d3d.D3D11CreateDevice(None, 1, None, 0, None, 0, 7, ctypes.byref(self.dev), None, ctypes.byref(self.ctx))
        if hr < 0:
            raise OSError(f"D3D11CreateDevice {hr & 0xFFFFFFFF:#010x}")
        dxdev = P()
        call(self.dev, 0, guid("77db970f-6276-48ba-ba28-070143b4392c"), ctypes.byref(dxdev), types=(P, P))
        call(dxdev, 12, 1, types=(U,))                # IDXGIDevice1::SetMaximumFrameLatency(1)
        dxgi.CreateDXGIFactory2(0, guid("50c83a1c-e072-4c48-87b0-3630fa36a6d0"), ctypes.byref(fac))
        self.flags = 2048 if tear else 0              # ALLOW_TEARING
        desc = SwapDesc(W, H, 87, 0, 1, 0, 0x20, 2, 0, 4, 0, self.flags)      # BGRA8, 2 buffers, FLIP_DISCARD
        call(fac, 15, self.dev, hwnd, ctypes.byref(desc), None, None, ctypes.byref(self.sc),
             types=(P, w.HWND, P, P, P, P))
        self.sync, self.pflags = (1, 0) if vsync else (0, 0x200 if tear else 0)
        tex = TexDesc(W // 2, H, 1, 1, 28, 1, 0, 2, 8, 0x10000, 0)             # RGBA8, dynamic, shader resource
        self.tex, self.srv, back, self.rtv = P(), P(), P(), P()
        call(self.dev, 5, ctypes.byref(tex), None, ctypes.byref(self.tex), types=(P, P, P))
        call(self.dev, 7, self.tex, None, ctypes.byref(self.srv), types=(P, P, P))
        call(self.sc, 9, 0, guid("6f15aaf2-d208-4e89-9ab4-489535d34f9c"), ctypes.byref(back), types=(U, P, P))
        call(self.dev, 9, back, None, ctypes.byref(self.rtv), types=(P, P, P))
        self.shaders = []
        for entry, target, make in ((b"vs", b"vs_4_0", 12), (b"ps", b"ps_4_0", 15)):
            code, err, sh = P(), P(), P()
            hr = comp.D3DCompile(SHADER, len(SHADER), None, None, None, entry, target, 0, 0, ctypes.byref(code),
                                 ctypes.byref(err))
            if hr < 0:
                raise OSError(ctypes.string_at(call(err, 3, res=P)).decode(errors="replace"))
            call(self.dev, make, call(code, 3, res=P), call(code, 4, res=ctypes.c_size_t), None, ctypes.byref(sh),
                 types=(P, ctypes.c_size_t, P, P))
            self.shaders.append(sh)
        self.view = Viewport(0, 0, W, H, 0, 1)

    def show(self, buf) -> None:
        c, m = self.ctx, Mapped()
        call(c, 14, self.tex, 0, 4, 0, ctypes.byref(m), types=(P, U, U, U, P))             # Map, WRITE_DISCARD
        src = np.frombuffer(buf, np.uint8)
        if m.row == W * 2:
            ctypes.memmove(m.data, src.ctypes.data, W * H * 2)
        else:
            for y in range(H):
                ctypes.memmove(m.data + y * m.row, src.ctypes.data + y * W * 2, W * 2)
        call(c, 15, self.tex, 0, types=(P, U), res=None)
        call(c, 33, 1, ctypes.byref(self.rtv), None, types=(U, P, P), res=None)            # OMSetRenderTargets
        call(c, 44, 1, ctypes.byref(self.view), types=(U, P), res=None)                    # RSSetViewports
        call(c, 24, 4, types=(U,), res=None)                                               # triangle list
        call(c, 11, self.shaders[0], None, 0, types=(P, P, U), res=None)                   # VSSetShader
        call(c, 9, self.shaders[1], None, 0, types=(P, P, U), res=None)                    # PSSetShader
        call(c, 8, 0, 1, ctypes.byref(self.srv), types=(U, U, P), res=None)                # PSSetShaderResources
        call(c, 13, 3, 0, types=(U, U), res=None)                                          # Draw
        call(self.sc, 8, self.sync, self.pflags, types=(U, U))                             # Present


# ------------------------------------------------------------------------------------------------------ the window
WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
u32.DefWindowProcW.restype = ctypes.c_ssize_t
u32.DefWindowProcW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
u32.CreateWindowExW.restype = w.HWND
u32.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD, I, I, I, I, w.HWND, w.HMENU, w.HINSTANCE, P]
u32.MsgWaitForMultipleObjectsEx.argtypes = [w.DWORD, P, w.DWORD, w.DWORD, w.DWORD]
u32.SetProcessDpiAwarenessContext.argtypes = [P]


class WndClass(ctypes.Structure):
    _fields_ = [("style", w.UINT), ("proc", WNDPROC), ("cls", I), ("wnd", I), ("inst", w.HINSTANCE),
                ("icon", w.HICON), ("cursor", w.HANDLE), ("brush", w.HBRUSH), ("menu", w.LPCWSTR),
                ("name", w.LPCWSTR)]


class Window:
    def __init__(self, title: str, x: int | None, y: int | None, borderless: bool):
        self.closed = False

        def proc(h, msg, wp, lp):
            if msg == 0x10:                           # WM_CLOSE: the loop ends, then the process
                self.closed = True
                return 0
            return u32.DefWindowProcW(h, msg, wp, lp)

        self._proc = WNDPROC(proc)
        inst = k32.GetModuleHandleW(None)
        u32.LoadCursorW.restype = w.HANDLE
        wc = WndClass(0, self._proc, 0, 0, inst, None, u32.LoadCursorW(None, P(32512)), None, None, "card_view")
        u32.RegisterClassW(ctypes.byref(wc))
        style = 0x80000000 if borderless else 0x00CA0000      # WS_POPUP, or caption + system menu + minimize box
        r = w.RECT(0, 0, W, H)
        u32.AdjustWindowRectEx(ctypes.byref(r), style, False, 0)
        ww, hh = r.right - r.left, r.bottom - r.top
        if x is None:
            x = (u32.GetSystemMetrics(0) - ww) // 2
        if y is None:
            y = max(0, (u32.GetSystemMetrics(1) - hh) // 2)
        self.hwnd = u32.CreateWindowExW(0, "card_view", title, style | 0x10000000, x, y, ww, hh, None, None, inst,
                                        None)
        if not self.hwnd:
            raise OSError(f"CreateWindowEx {ctypes.get_last_error()}")

    def wait(self, event, ms: int = 100) -> None:
        """Until the event is set or a message came; the messages are handled."""
        h = (w.HANDLE * 1)(event)
        u32.MsgWaitForMultipleObjectsEx(1, h, ms, 0x1CFF, 4)
        m = w.MSG()
        while u32.PeekMessageW(ctypes.byref(m), None, 0, 0, 1):
            u32.DispatchMessageW(ctypes.byref(m))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--name", default=CARD)
    ap.add_argument("--source", default="card")
    ap.add_argument("--out", choices=("flip", "null"), default="flip")
    ap.add_argument("--vsync", action="store_true", help="wait for the screen's refresh at each frame")
    ap.add_argument("--no-tear", action="store_true", help="never a torn picture: 25-50 ms slower on a 60 Hz screen")
    ap.add_argument("--borderless", action="store_true", help="no title bar: fills a 1920x1080 screen")
    ap.add_argument("--x", type=int, default=None)
    ap.add_argument("--y", type=int, default=None)
    ap.add_argument("--record", type=Path, default=None, metavar="FILE.mkv")
    ap.add_argument("--queue", type=int, default=300, help="frames the recorder may keep waiting (4 MB each)")
    ap.add_argument("--log", type=Path, default=None, metavar="FILE.npz")
    ap.add_argument("--crop", default=None, metavar="X,Y,W,H")
    ap.add_argument("--seconds", type=float, default=0.0, help="quit by itself after this long")
    a = ap.parse_args()
    u32.SetProcessDpiAwarenessContext(P(-4))
    k32.SetPriorityClass(k32.GetCurrentProcess(), HIGH)
    sys.setswitchinterval(0.0005)
    taps, arrivals, crops, shown = [], [], [], []
    rec = Recorder(a.record, a.queue) if a.record else None
    if rec:
        taps.append(rec)
    if a.log:
        x, y, cw, ch = map(int, a.crop.split(",")) if a.crop else (0, 0, 0, 0)

        def log(n, t, f):
            arrivals.append(t)
            if cw:
                crops.append(np.frombuffer(f, np.uint8).reshape(H, W, 2)[y:y + ch, x:x + cw, 0].copy())
        taps.append(log)
    src = card_frames(a.name) if a.source == "card" else fake_frames(a.source.split(":", 1)[1])
    win = Window("card_view", a.x, a.y, a.borderless) if a.out == "flip" else None
    out = Flip(win.hwnd, a.vsync, not (a.no_tear or a.vsync)) if win else None
    reader = Reader(src, taps).start()
    t0, missed, last = time.perf_counter(), 0, 0
    rc = 0
    try:
        while not (win and win.closed):
            if win:
                win.wait(reader.event)
            else:
                k32.WaitForSingleObject(w.HANDLE(reader.event), 100)
            f = reader.take()
            if f is not None and out:
                t1 = time.perf_counter()
                out.show(f[2])
                missed += f[0] - last - 1
                last = f[0]
                if a.log:
                    shown.append((f[0], t1, time.perf_counter()))
            if reader.ended:
                if reader.error:
                    print(f"the card: {reader.error}")
                    rc = 1
                break
            if a.seconds and time.perf_counter() - t0 > a.seconds:
                break
    except KeyboardInterrupt:
        pass
    reader.close()
    print(f"{reader.n} frames in {time.perf_counter() - t0:.1f} s, {missed} not shown")
    if rec:
        rec.close()
    if a.log:
        a.log.parent.mkdir(parents=True, exist_ok=True)
        np.savez(a.log, arrival=np.array(arrivals), shown=np.array(shown), crops=np.array(crops), crop=a.crop or "")
    return rc


if __name__ == "__main__":
    sys.exit(main())
