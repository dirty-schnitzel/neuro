"""Letter d: how regular the two beats are a program can wait for: DwmFlush and the screen's vertical blank (D3DKMTWaitForVerticalBlankEvent). No window. python tools/sim/d_beat.py"""
import ctypes, time
from ctypes import wintypes as T
import numpy as np
g, u, dwm = ctypes.WinDLL("gdi32"), ctypes.WinDLL("user32"), ctypes.WinDLL("dwmapi")
u.GetDC.restype = ctypes.c_void_p; u.GetDC.argtypes = [ctypes.c_void_p]
class LUID(ctypes.Structure): _fields_ = [("lo", T.DWORD), ("hi", T.LONG)]
class OPEN(ctypes.Structure): _fields_ = [("hDc", ctypes.c_void_p), ("hAdapter", T.UINT), ("luid", LUID), ("src", T.UINT)]
class WAIT(ctypes.Structure): _fields_ = [("hAdapter", T.UINT), ("hDevice", T.UINT), ("src", T.UINT)]
o = OPEN(u.GetDC(None)); print("open", g.D3DKMTOpenAdapterFromHdc(ctypes.byref(o)), o.hAdapter, o.src)
w = WAIT(o.hAdapter, 0, o.src)
def loop(f, n=240):
    t = []
    for _ in range(n): f(); t.append(time.perf_counter())
    d = np.diff(t[5:]) * 1000; return dict(p1=round(np.percentile(d, 1), 2), p50=round(np.median(d), 2), p99=round(np.percentile(d, 99), 2), max=round(d.max(), 2), over_20=int((d > 20).sum()), mean=round(d.mean(), 3))
print("vblank status", hex(g.D3DKMTWaitForVerticalBlankEvent(ctypes.byref(w)) & 0xffffffff))
print("DwmFlush", loop(dwm.DwmFlush)); print("vertical blank", loop(lambda: g.D3DKMTWaitForVerticalBlankEvent(ctypes.byref(w))))

ctypes.WinDLL("winmm").timeBeginPeriod(1)
print("DwmFlush, timer 1 ms", loop(dwm.DwmFlush)); print("vertical blank", loop(lambda: g.D3DKMTWaitForVerticalBlankEvent(ctypes.byref(w))))
ctypes.WinDLL("winmm").timeEndPeriod(1)
