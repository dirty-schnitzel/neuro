"""The card's picture in a window on this PC with as little delay as it allows (PLAN-second-pc P4, `tools/hw/card_view.py`;
PLAN-card-perception step 1: the window `record --card` plays by).

The raw YUY2 bytes go to the GPU as they are, a small shader makes RGB of them (BT.709 limited range: what the card
really sends), Present with no wait for the screen's refresh and DXGI's tearing flag. The flag is what makes it fast:
without it Windows queued our 60 frames a second in front of the 60 Hz screen's own 60, 35-59 ms from a drawn picture to
the desktop against 9-12 with it (2026-12-15, p50s of 40 presses). Its price: a line across the picture may show. The
window shows the newest frame only (source.Reader.take): a frame it could not show in time is dropped, so no queue builds.

Flip(hwnd)        the swap chain: `show(buffer)` puts one YUYV frame (1920 x 1080 x 2 bytes) on the window; given a size,
                  the texture's width and the column's parity it shows the dashboard's cut of the game window (D6)
                  `close()` lets go of all it took (PC View opens and closes one again and again)
Window(title, x, y, borderless)   a plain Win32 window; `wait(event)` until the event is set or a message came;
                  `destroy()` on the thread that made it. Each has a class of its own: Windows keeps the first
                  window's procedure for a class, and that one goes with its Window
"""
from __future__ import annotations

import ctypes
import itertools
from ctypes import wintypes as w

import numpy as np

W, H = 1920, 1080

u32 = ctypes.WinDLL("user32", use_last_error=True)
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.GetModuleHandleW.restype = w.HMODULE
k32.GetModuleHandleW.argtypes = [w.LPCWSTR]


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
cbuffer c : register(b0) { int par; int3 pad; };    // the picture's first column in the texture: 0, or 1 (an odd x)
float4 vs(uint i : SV_VertexID) : SV_Position { return float4(i == 1 ? 3 : -1, i == 2 ? -3 : 1, 0, 1); }
float4 ps(float4 p : SV_Position) : SV_Target {
    int2 at = int2(p.xy); at.x += par;
    float4 m = src.Load(int3(at.x / 2, at.y, 0)) * 255.0;
    float y = ((at.x & 1) ? m.b : m.r) - 16.0, u = m.g - 128.0, v = m.a - 128.0;
    float l = y / 219.0;
    return float4(l + 1.5748 * v / 224.0, l - 0.1873 * u / 224.0 - 0.4681 * v / 224.0, l + 1.8556 * u / 224.0, 1);
}"""


class BufDesc(ctypes.Structure):
    _fields_ = [(n, U) for n in ("Width", "Usage", "Bind", "Cpu", "Misc", "Stride")]


class SubData(ctypes.Structure):
    _fields_ = [("p", P), ("a", U), ("b", U)]


class Flip:
    """The swap chain: `show(buffer)` puts one YUYV picture on the window, returns when Present came back.

    size     the picture (= the swap chain), default the card's whole 1920 x 1080 frame
    texels   the texture's width in texels (two pixels each): default size / 2; the dashboard's hole: 684, a cut of 1368
             columns taken from the even column at or left of the game window's x (PLAN-dashboard D6)
    par      the column's parity: 1 = the picture starts one pixel into the texture (an odd x); `set_par` changes it
    tear     DXGI's ALLOW_TEARING on the chain and the Present; refused (a child window, an old system): tried without
             when `fallback`, the reason in `note`"""

    def __init__(self, hwnd, vsync: bool = False, tear: bool = False, size=(W, H), texels: int | None = None,
                 par: int = 0, fallback: bool = False):
        d3d, dxgi = ctypes.WinDLL("d3d11"), ctypes.WinDLL("dxgi")
        comp = ctypes.WinDLL("d3dcompiler_47")
        self.w, self.h = size
        self.tw = texels or self.w // 2
        self.dev, self.ctx, fac, self.sc = P(), P(), P(), P()
        hr = d3d.D3D11CreateDevice(None, 1, None, 0, None, 0, 7, ctypes.byref(self.dev), None, ctypes.byref(self.ctx))
        if hr < 0:
            raise OSError(f"D3D11CreateDevice {hr & 0xFFFFFFFF:#010x}")
        dxdev = P()
        call(self.dev, 0, guid("77db970f-6276-48ba-ba28-070143b4392c"), ctypes.byref(dxdev), types=(P, P))
        call(dxdev, 12, 1, types=(U,))                # IDXGIDevice1::SetMaximumFrameLatency(1)
        dxgi.CreateDXGIFactory2(0, guid("50c83a1c-e072-4c48-87b0-3630fa36a6d0"), ctypes.byref(fac))
        self._com = [self.dev, self.ctx, dxdev, fac]  # what `close` releases, the last one first
        self.note = ""
        for t in ((tear, False) if tear and fallback else (tear,)):
            self.flags = 2048 if t else 0             # ALLOW_TEARING
            desc = SwapDesc(self.w, self.h, 87, 0, 1, 0, 0x20, 2, 0, 4, 0, self.flags)  # BGRA8, 2 buffers, FLIP_DISCARD
            try:
                call(fac, 15, self.dev, hwnd, ctypes.byref(desc), None, None, ctypes.byref(self.sc),
                     types=(P, w.HWND, P, P, P, P))
                tear = t
                break
            except OSError as e:
                if not (tear and fallback) or not t:
                    raise
                self.note = f"no tearing on this window ({e})"
        self.tear = tear
        self.sync, self.pflags = (1, 0) if vsync else (0, 0x200 if tear else 0)
        tex = TexDesc(self.tw, self.h, 1, 1, 28, 1, 0, 2, 8, 0x10000, 0)      # RGBA8, dynamic, shader resource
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
        self.view = Viewport(0, 0, self.w, self.h, 0, 1)
        self.par = par
        self._par = (ctypes.c_int * 4)(par, 0, 0, 0)
        self.cb = P()
        call(self.dev, 3, ctypes.byref(BufDesc(16, 0, 4, 0, 0, 0)), ctypes.byref(SubData(ctypes.cast(self._par, P), 0, 0)),
             ctypes.byref(self.cb), types=(P, P, P))                                       # CreateBuffer: constants
        self._com += [self.sc, self.tex, self.srv, back, self.rtv, *self.shaders, self.cb]

    def close(self) -> None:
        """Everything released, on the thread that shows; nothing can be shown after it."""
        com, self._com = self._com, []
        if com:
            call(self.ctx, 110, res=None)                                                  # ClearState
            call(self.ctx, 111, res=None)                                                  # Flush
        for o in reversed(com):
            if o:
                call(o, 2, res=U)                                                          # Release

    def set_par(self, par: int) -> None:
        """The column's parity for the next pictures (on the thread that shows them)."""
        if par != self.par:
            self._par[0] = self.par = par
            call(self.ctx, 48, self.cb, 0, None, ctypes.cast(self._par, P), 0, 0, types=(P, U, P, P, U, U),
                 res=None)                                                                 # UpdateSubresource

    def show(self, buf, over=None) -> None:
        """`over()`: called once the picture is drawn, before its Present (the dashboard's boxes: dash/overlay.py).
        `buf`: the whole picture's bytes (a card packet: rows of size / 2 texels, back to back), or an array of
        (h, columns, 2) - the dashboard's cut; columns past the texture's width are left out, a short row (the frame's
        right edge) leaves the texture's last texel as it was."""
        c, m = self.ctx, Mapped()
        call(c, 14, self.tex, 0, 4, 0, ctypes.byref(m), types=(P, U, U, U, P))             # Map, WRITE_DISCARD
        row = self.tw * 4
        if isinstance(buf, np.ndarray) and buf.ndim == 3:
            dst = np.ctypeslib.as_array(ctypes.cast(m.data, ctypes.POINTER(ctypes.c_uint8)), (self.h, m.row))
            k = min(self.tw * 2, buf.shape[1])
            dst[:, :k * 2] = buf[:self.h, :k].reshape(self.h, -1)
        else:
            src = np.frombuffer(buf, np.uint8)
            if m.row == row:
                ctypes.memmove(m.data, src.ctypes.data, row * self.h)
            else:
                for y in range(self.h):
                    ctypes.memmove(m.data + y * m.row, src.ctypes.data + y * row, row)
        call(c, 15, self.tex, 0, types=(P, U), res=None)
        call(c, 33, 1, ctypes.byref(self.rtv), None, types=(U, P, P), res=None)            # OMSetRenderTargets
        call(c, 44, 1, ctypes.byref(self.view), types=(U, P), res=None)                    # RSSetViewports
        call(c, 24, 4, types=(U,), res=None)                                               # triangle list
        call(c, 11, self.shaders[0], None, 0, types=(P, P, U), res=None)                   # VSSetShader
        call(c, 9, self.shaders[1], None, 0, types=(P, P, U), res=None)                    # PSSetShader
        call(c, 8, 0, 1, ctypes.byref(self.srv), types=(U, U, P), res=None)                # PSSetShaderResources
        call(c, 16, 0, 1, ctypes.byref(self.cb), types=(U, U, P), res=None)                # PSSetConstantBuffers
        call(c, 13, 3, 0, types=(U, U), res=None)                                          # Draw
        if over is not None:
            over()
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


_CLASS_N = itertools.count(1)


class Window:
    def __init__(self, title: str, x: int | None, y: int | None, borderless: bool):
        self.closed, self.cls = False, f"card_view_{next(_CLASS_N)}"

        def proc(h, msg, wp, lp):
            if msg == 0x10:                           # WM_CLOSE: the loop ends, then the process
                self.closed = True
                return 0
            return u32.DefWindowProcW(h, msg, wp, lp)

        self._proc = WNDPROC(proc)
        inst = k32.GetModuleHandleW(None)
        u32.LoadCursorW.restype = w.HANDLE
        wc = WndClass(0, self._proc, 0, 0, inst, None, u32.LoadCursorW(None, P(32512)), None, None, self.cls)
        u32.RegisterClassW(ctypes.byref(wc))
        style = 0x80000000 if borderless else 0x00CA0000      # WS_POPUP, or caption + system menu + minimize box
        r = w.RECT(0, 0, W, H)
        u32.AdjustWindowRectEx(ctypes.byref(r), style, False, 0)
        ww, hh = r.right - r.left, r.bottom - r.top
        if x is None:
            x = (u32.GetSystemMetrics(0) - ww) // 2
        if y is None:
            y = max(0, (u32.GetSystemMetrics(1) - hh) // 2)
        self.hwnd = u32.CreateWindowExW(0, self.cls, title, style | 0x10000000, x, y, ww, hh, None, None, inst,
                                        None)
        if not self.hwnd:
            raise OSError(f"CreateWindowEx {ctypes.get_last_error()}")

    def destroy(self) -> None:
        """The window gone and its class with it, on the thread that made it."""
        if self.hwnd:
            u32.DestroyWindow(w.HWND(self.hwnd))
            u32.UnregisterClassW(w.LPCWSTR(self.cls), w.HINSTANCE(k32.GetModuleHandleW(None)))
            self.hwnd = None

    def wait(self, event, ms: int = 100) -> None:
        """Until the event is set or a message came; the messages are handled."""
        h = (w.HANDLE * 1)(event)
        u32.MsgWaitForMultipleObjectsEx(1, h, ms, 0x1CFF, 4)
        m = w.MSG()
        while u32.PeekMessageW(ctypes.byref(m), None, 0, 0, 1):
            u32.DispatchMessageW(ctypes.byref(m))
