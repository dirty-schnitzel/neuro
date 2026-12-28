"""PLAN-dashboard card-first: the shared parts of the `paths_*` tools - the picture's paths into the dashboard's hole,
measured on a synthetic 60-a-second source (the capture card is never opened).

  synth_buffers(n)  n raw card frames (1920x1080 YUYV): one recorded card frame as the background (its game window,
                    at (348, 121) there, copied to the cut's place (554, 0): the frame's top-right), the frame's number
                    (mod n) drawn into the game window's cut as two rows of squares (6 bits + parity, 16x16 px each, Y
                    16 or 235, U = V = 128): one row near the cut's top, one near its bottom (a split between them in
                    one composed desktop = a tear)
  synth_frames(b)   yields (perf_counter at the due time, buffer) 60 a second, like source.card_frames
  Meter             DXGI desktop duplication of the FHD monitor: at each desktop update (LastPresentTime != 0) the two
                    code rows are read where the hole shows them -> rows (LastPresentTime s, got s, top code, bottom
                    code, AccumulatedFrames); LastPresentTime is QPC ticks / frequency = time.perf_counter()'s clock
  CutFlip           view.Flip for a 1366x768 window showing the cut: the cut's raw rows uploaded (684x768 RGBA texels,
                    + 1 texel for an odd x), view.py's shader with the parity as a constant
  RawBlock          a seqlock block (channel.Block) holding the raw cut (768 x 1368 x 2) + its frame's arrival
  analyse(...)      arrivals + desktop rows -> the delay table (see paths_run.py)
Nothing here runs by itself.
"""
from __future__ import annotations

import ctypes
import sys
import threading
import time
from ctypes import wintypes as w
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

OUT = Path(r"F:\dev\maple-corpus\work\dashboard-plan\card-first\paths")
REC = Path(r"F:\dev\maple-corpus\card\20261219_002407_card")   # (until 2026-12-24 20261219_002302_card, since filed away)
FW, FH = 1920, 1080
GW, GH = 1366, 768
CUT_X, CUT_Y = 554, 0                    # the game window in the frame: the frame's top-right 1366x768
BITS, SQ, STEP = 6, 16, 32
NCODE = 1 << BITS
ROWS_Y = (24, 720)                        # in the cut: the two code rows' top edge
COL_X = 40                                # in the cut: the first square's left edge (even)
PREFIX = "neuro.dash.cardfirst-test"
RAW_NAME = "neuro.dash.cardfirst-test.raw"
EVENT_NAME = "Local\\neuro.dash.cardfirst-test.ev"
RAW_SHAPE = (GH, GW + 2, 2)


def squares(code: int):
    """-> [(x in the cut, on)] of the 7 squares: 6 bits, then even parity."""
    bits = [(code >> i) & 1 for i in range(BITS)]
    bits.append(sum(bits) & 1)
    return [(COL_X + i * STEP, b) for i, b in enumerate(bits)]


def synth_buffers(n: int = NCODE) -> list:
    from neuro.card.record import Tape
    tape = Tape(REC)
    bg = tape.raw(0, 30)
    if bg is None:
        bg = np.full((FH, FW, 2), (60, 128), np.uint8)
    bg = np.ascontiguousarray(bg)
    at = tape.window(30)
    if at is not None and not (at[0] & 1):                   # the recorded game window moved to the cut's place
        game = bg[at[1]:at[1] + GH, at[0]:at[0] + GW].copy()
        bg[CUT_Y:CUT_Y + GH, CUT_X:CUT_X + GW] = game
    out = []
    for code in range(n):
        f = bg.copy()
        for y0 in ROWS_Y:
            for x, on in squares(code):
                X, Y = CUT_X + x, CUT_Y + y0
                f[Y:Y + SQ, X:X + SQ, 0] = 235 if on else 16
                f[Y - 4:Y + SQ + 4, X - 4:X + SQ + 4, 1] = 128
        out.append(f)
    return out


def synth_frames(bufs, fps: float = 60.0, log: list | None = None, stop=None):
    """Yields (arrival, buffer) at a steady `fps`; `log` gets (i, arrival)."""
    period = 1.0 / fps
    t0 = time.perf_counter() + 0.05
    i = 0
    while stop is None or not stop.is_set():
        due = t0 + i * period
        left = due - time.perf_counter()
        if left > 0:
            time.sleep(left)
        t = time.perf_counter()
        if log is not None:
            log.append((i, t))
        yield t, bufs[i % len(bufs)]
        i += 1


def read_code(row: np.ndarray):
    """A grey row through the squares' middles (x from the first square's left edge) -> code or None (parity wrong)."""
    v = [int(row[i * STEP + SQ // 2] > 128) for i in range(BITS + 1)]
    if sum(v[:BITS]) & 1 != v[BITS]:
        return None
    return sum(b << i for i, b in enumerate(v[:BITS]))


# ------------------------------------------------------------------------------------------------- the meter
class Meter:
    """Desktop duplication of the monitor holding screen point (hx, hy) = the hole's top-left; reads both code rows."""

    def __init__(self, hx: int, hy: int):
        self.hx, self.hy = hx, hy
        self.rows, self.error, self.stop, self.shot_req, self.shot = [], "", False, None, None
        self.check = []                                      # (QPC now via ctypes / freq, perf_counter) pairs
        self.ready = threading.Event()
        self.thread = threading.Thread(target=self._run, name="meter", daemon=True)

    def start(self):
        self.thread.start()
        self.ready.wait(5)
        return self

    def _run(self):
        import comtypes
        comtypes.CoInitializeEx()
        try:
            self._loop()
        except Exception as e:                               # noqa: BLE001
            import traceback
            self.error = f"{type(e).__name__}: {e}\n{traceback.format_exc()}"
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
        for ad in enum_dxgi_adapters():
            dev = Device(ad)
            for o in dev.enum_outputs():
                out = Output(o)
                r = out.desc.DesktopCoordinates
                if r.left <= self.hx < r.right and r.top <= self.hy < r.bottom:
                    break
            else:
                continue
            break
        else:
            raise RuntimeError("no output holds the hole")
        self.mon = (r.left, r.top, r.right, r.bottom)
        ox, oy = self.hx - r.left, self.hy - r.top
        width = (BITS + 1) * STEP
        dup = DXGIDuplicator(output=out, device=dev)
        freq = dup.performance_frequency
        qpc = ctypes.c_longlong()
        k32 = ctypes.WinDLL("kernel32")
        for _ in range(5):
            k32.QueryPerformanceCounter(ctypes.byref(qpc))
            self.check.append((qpc.value / freq, time.perf_counter()))
        stage = StageSurface(output=out, device=dev)
        stage.release()
        stage.rebuild(out, dev, (width, 2))
        full = None
        boxes = [D3D11_BOX(ox + COL_X, oy + y + SQ // 2, 0, ox + COL_X + width, oy + y + SQ // 2 + 1, 1)
                 for y in ROWS_Y]
        self.ready.set()
        while not self.stop:
            info, res = DXGI_OUTDUPL_FRAME_INFO(), ctypes.POINTER(IDXGIResource)()
            try:
                dup.duplicator.AcquireNextFrame(50, ctypes.byref(info), ctypes.byref(res))
            except comtypes.COMError as e:
                if e.hresult & 0xFFFFFFFF == 0x887A0027:
                    continue
                raise
            try:
                lp = int(info.LastPresentTime)
                if not lp:
                    continue
                tex = res.QueryInterface(ID3D11Texture2D)
                for k, b in enumerate(boxes):
                    dev.im_context.CopySubresourceRegion(stage.texture, 0, 0, k, 0, tex, 0, ctypes.byref(b))
                m = stage.map()
                a = np.ctypeslib.as_array(m.pBits, (2, m.Pitch))[:, :width * 4].reshape(2, width, 4)
                g = a[..., :3].astype(np.int16).mean(axis=2)
                stage.unmap()
                if self.shot_req is not None:
                    if full is None:
                        full = StageSurface(output=out, device=dev)
                    dev.im_context.CopyResource(full.texture, tex)
                    fm = full.map()
                    fa = np.ctypeslib.as_array(fm.pBits, (full.height, fm.Pitch))[:, :full.width * 4]
                    self.shot = fa.reshape(full.height, full.width, 4)[..., :3].copy()
                    full.unmap()
                    self.shot_req.set()
                    self.shot_req = None
                got = time.perf_counter()
            finally:
                dup.duplicator.ReleaseFrame()
            self.rows.append((lp / freq, got, read_code(g[0]), read_code(g[1]), int(info.AccumulatedFrames)))

    def screenshot(self, path: Path, timeout: float = 3.0) -> bool:
        ev = threading.Event()
        self.shot_req = ev
        if not ev.wait(timeout) or self.shot is None:
            return False
        import cv2
        cv2.imwrite(str(path), self.shot)
        return True

    def close(self):
        self.stop = True
        self.thread.join(3)


# ------------------------------------------------------------------------------------------------- the cut's window
CUT_SHADER = b"""
Texture2D<float4> src : register(t0);
cbuffer c : register(b0) { int par; int3 pad; };
float4 vs(uint i : SV_VertexID) : SV_Position { return float4(i == 1 ? 3 : -1, i == 2 ? -3 : 1, 0, 1); }
float4 ps(float4 p : SV_Position) : SV_Target {
    int2 at = int2(p.xy); at.x += par;
    float4 m = src.Load(int3(at.x / 2, at.y, 0)) * 255.0;
    float y = ((at.x & 1) ? m.b : m.r) - 16.0, u = m.g - 128.0, v = m.a - 128.0;
    float l = y / 219.0;
    return float4(l + 1.5748 * v / 224.0, l - 0.1873 * u / 224.0 - 0.4681 * v / 224.0, l + 1.8556 * u / 224.0, 1);
}"""


class BufDesc(ctypes.Structure):
    _fields_ = [(n, ctypes.c_uint) for n in ("Width", "Usage", "Bind", "Cpu", "Misc", "Stride")]


class CutFlip:
    """A 1366x768 flip swap chain on `hwnd` showing a raw cut (768 rows of >= 1368*2 bytes, first desktop column's parity
    `par`). `tear`: DXGI's ALLOW_TEARING on the chain and the Present (the error, if refused, in `self.note`)."""

    def __init__(self, hwnd, tear: bool = True, par: int = 0, latency: int = 1):
        from neuro.card import view as v
        self.v = v
        P, U = ctypes.c_void_p, ctypes.c_uint
        d3d, dxgi, comp = ctypes.WinDLL("d3d11"), ctypes.WinDLL("dxgi"), ctypes.WinDLL("d3dcompiler_47")
        self.dev, self.ctx, fac, self.sc = P(), P(), P(), P()
        hr = d3d.D3D11CreateDevice(None, 1, None, 0, None, 0, 7, ctypes.byref(self.dev), None, ctypes.byref(self.ctx))
        if hr < 0:
            raise OSError(f"D3D11CreateDevice {hr & 0xFFFFFFFF:#010x}")
        dxdev = P()
        v.call(self.dev, 0, v.guid("77db970f-6276-48ba-ba28-070143b4392c"), ctypes.byref(dxdev), types=(P, P))
        v.call(dxdev, 12, latency, types=(U,))
        dxgi.CreateDXGIFactory2(0, v.guid("50c83a1c-e072-4c48-87b0-3630fa36a6d0"), ctypes.byref(fac))
        self.note = ""
        self.tear = tear
        for attempt in ((tear,) if not tear else (True, False)):
            desc = v.SwapDesc(GW, GH, 87, 0, 1, 0, 0x20, 2, 0, 4, 0, 2048 if attempt else 0)
            try:
                v.call(fac, 15, self.dev, hwnd, ctypes.byref(desc), None, None, ctypes.byref(self.sc),
                       types=(P, w.HWND, P, P, P, P))
                self.tear = attempt
                break
            except OSError as e:
                self.note += f"CreateSwapChainForHwnd(tear={attempt}): {e}; "
        else:
            raise OSError(self.note)
        self.pflags = 0x200 if self.tear else 0
        self.tw = (GW + 2) // 2
        tex = v.TexDesc(self.tw, GH, 1, 1, 28, 1, 0, 2, 8, 0x10000, 0)
        self.tex, self.srv, back, self.rtv = P(), P(), P(), P()
        v.call(self.dev, 5, ctypes.byref(tex), None, ctypes.byref(self.tex), types=(P, P, P))
        v.call(self.dev, 7, self.tex, None, ctypes.byref(self.srv), types=(P, P, P))
        v.call(self.sc, 9, 0, v.guid("6f15aaf2-d208-4e89-9ab4-489535d34f9c"), ctypes.byref(back), types=(U, P, P))
        v.call(self.dev, 9, back, None, ctypes.byref(self.rtv), types=(P, P, P))
        cb = BufDesc(16, 0, 4, 0, 0, 0)                      # constant buffer, default usage
        init = (ctypes.c_int * 4)(par, 0, 0, 0)

        class Sub(ctypes.Structure):
            _fields_ = [("p", P), ("a", U), ("b", U)]
        sub = Sub(ctypes.cast(init, P), 0, 0)
        self.cb = P()
        v.call(self.dev, 3, ctypes.byref(cb), ctypes.byref(sub), ctypes.byref(self.cb), types=(P, P, P))  # CreateBuffer
        self.shaders = []
        for entry, target, make in ((b"vs", b"vs_4_0", 12), (b"ps", b"ps_4_0", 15)):
            code, err, sh = P(), P(), P()
            hr = comp.D3DCompile(CUT_SHADER, len(CUT_SHADER), None, None, None, entry, target, 0, 0, ctypes.byref(code),
                                 ctypes.byref(err))
            if hr < 0:
                raise OSError(ctypes.string_at(v.call(err, 3, res=P)).decode(errors="replace"))
            v.call(self.dev, make, v.call(code, 3, res=P), v.call(code, 4, res=ctypes.c_size_t), None, ctypes.byref(sh),
                   types=(P, ctypes.c_size_t, P, P))
            self.shaders.append(sh)
        self.view = v.Viewport(0, 0, GW, GH, 0, 1)

    def show(self, cut: np.ndarray) -> None:
        """cut: (768, >= 1368, 2) uint8 (a view into the frame is fine)."""
        v, c, m = self.v, self.ctx, self.v.Mapped()
        P, U = ctypes.c_void_p, ctypes.c_uint
        v.call(c, 14, self.tex, 0, 4, 0, ctypes.byref(m), types=(P, U, U, U, P))
        dst = np.ctypeslib.as_array(ctypes.cast(m.data, ctypes.POINTER(ctypes.c_uint8)), (GH, m.row))
        k = min(self.tw * 2, cut.shape[1])                   # (a window at the frame's right edge: no column 1368)
        dst[:, :k * 2] = cut[:, :k].reshape(GH, -1)
        v.call(c, 15, self.tex, 0, types=(P, U), res=None)
        v.call(c, 33, 1, ctypes.byref(self.rtv), None, types=(U, P, P), res=None)
        v.call(c, 44, 1, ctypes.byref(self.view), types=(U, P), res=None)
        v.call(c, 24, 4, types=(U,), res=None)
        v.call(c, 11, self.shaders[0], None, 0, types=(P, P, U), res=None)
        v.call(c, 9, self.shaders[1], None, 0, types=(P, P, U), res=None)
        v.call(c, 8, 0, 1, ctypes.byref(self.srv), types=(U, U, P), res=None)
        v.call(c, 16, 0, 1, ctypes.byref(self.cb), types=(U, U, P), res=None)       # PSSetConstantBuffers
        v.call(c, 13, 3, 0, types=(U, U), res=None)
        v.call(self.sc, 8, 0, self.pflags, types=(U, U))


# ------------------------------------------------------------------------------------------------- the raw block
class RawBlock:
    """One writer: `write(cut, n, arrival_s)`; readers: `read(last_seq)` -> (seq, n, arrival_s) with the copy in `dst`."""

    def __init__(self, create: bool):
        from neuro.dash import channel as ch
        self.ch = ch
        size = ch.HDR + int(np.prod(RAW_SHAPE))
        self.blk = ch.Block(RAW_NAME, size, create=create, readonly=not create)
        if create:
            self.blk.init(ch.later_than(self.blk), seqlock=True)
        self.img = np.ndarray(RAW_SHAPE, np.uint8, self.blk.buf, ch.HDR)
        self.dst = np.empty(RAW_SHAPE, np.uint8)
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.CreateEventW.restype = w.HANDLE
        k32.CreateEventW.argtypes = [ctypes.c_void_p, w.BOOL, w.BOOL, w.LPCWSTR]
        self.k32 = k32
        self.event = k32.CreateEventW(None, False, False, EVENT_NAME)

    def write(self, cut, n: int, arrival: float) -> None:
        h, ch = self.blk.h, self.ch
        h[ch.W_SEQ] += 1
        np.copyto(self.img[:, :cut.shape[1]], cut)
        h[ch.W_TICK] = n
        h[ch.W_TNS] = int(arrival * 1e9)
        h[ch.W_SEQ] += 1
        self.k32.SetEvent(w.HANDLE(self.event))

    def read(self, last: int):
        h, ch = self.blk.h, self.ch
        for _ in range(3):
            s0 = int(h[ch.W_SEQ])
            if s0 == last or s0 & 1:
                return None
            np.copyto(self.dst, self.img)
            n, t = int(h[ch.W_TICK]), int(h[ch.W_TNS])
            if int(h[ch.W_SEQ]) == s0:
                return s0, n, t / 1e9
        return None


# ------------------------------------------------------------------------------------------------- numbers
def pct(a, ps=(0, 50, 99, 100)):
    a = np.asarray(a, float)
    if not len(a):
        return None
    return [round(float(x), 2) for x in np.percentile(a, ps)]


def proc_cycles() -> int:
    """This process' CPU cycles so far (QueryProcessCycleTime: every thread, exact; GetProcessTimes - process_time -
    is charged at the clock's ticks and misses short wake-ups)."""
    k = ctypes.WinDLL("kernel32")
    k.GetCurrentProcess.restype = ctypes.c_void_p
    k.QueryProcessCycleTime.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint64)]
    c = ctypes.c_uint64()
    k.QueryProcessCycleTime(k.GetCurrentProcess(), ctypes.byref(c))
    return c.value


def cycle_hz(tries: int = 4, spin: float = 0.25) -> float:
    """The cycle counter's rate: a busy spin's thread cycles over its wall time (the largest of a few: a preempted spin
    reads low)."""
    k = ctypes.WinDLL("kernel32")
    k.GetCurrentThread.restype = ctypes.c_void_p
    k.QueryThreadCycleTime.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint64)]
    best = 0.0
    for _ in range(tries):
        c0, c1 = ctypes.c_uint64(), ctypes.c_uint64()
        k.QueryThreadCycleTime(k.GetCurrentThread(), ctypes.byref(c0))
        t0 = time.perf_counter()
        while time.perf_counter() - t0 < spin:
            pass
        k.QueryThreadCycleTime(k.GetCurrentThread(), ctypes.byref(c1))
        best = max(best, (c1.value - c0.value) / (time.perf_counter() - t0))
    return best


def high_priority():
    k = ctypes.WinDLL("kernel32")
    k.GetCurrentProcess.restype = ctypes.c_void_p
    k.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
    k.SetPriorityClass(k.GetCurrentProcess(), 0x80)
    ctypes.WinDLL("user32").SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    sys.setswitchinterval(0.0005)
