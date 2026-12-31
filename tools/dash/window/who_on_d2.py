"""Which other windows appear on DISPLAY2? Polls every 50 ms for --seconds: every visible top-level window whose
rect touches DISPLAY2, with its pid, process name, class, title; prints each new one with its first rect.

    python who_on_d2.py [--seconds 20]
"""
import ctypes
import sys
import time
from ctypes import wintypes

import psutil

u = ctypes.WinDLL("user32")
u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
MON = (-1920, 261, 0, 1341)
CB = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)


def snapshot():
    out = []

    def cb(h, lp):
        if not u.IsWindowVisible(h):
            return True
        r = wintypes.RECT()
        u.GetWindowRect(h, ctypes.byref(r))
        if r.right <= MON[0] or r.left >= MON[2] or r.bottom <= MON[1] or r.top >= MON[3] or r.right - r.left <= 0:
            return True
        p = wintypes.DWORD()
        u.GetWindowThreadProcessId(h, ctypes.byref(p))
        t = ctypes.create_unicode_buffer(200)
        u.GetWindowTextW(h, t, 200)
        c = ctypes.create_unicode_buffer(200)
        u.GetClassNameW(h, c, 200)
        out.append((h, p.value, c.value, t.value, (r.left, r.top, r.right, r.bottom)))
        return True
    u.EnumWindows(CB(cb), 0)
    return out


def main():
    secs = float(sys.argv[sys.argv.index("--seconds") + 1]) if "--seconds" in sys.argv else 20
    seen = {}
    t0 = time.time()
    while time.time() - t0 < secs:
        for h, pid, cls, tt, r in snapshot():
            key = (h, r)
            if key not in seen:
                seen[key] = 1
                try:
                    pn = psutil.Process(pid).name()
                    cmd = " ".join(psutil.Process(pid).cmdline())[:160]
                except Exception:                      # noqa: BLE001
                    pn, cmd = "?", ""
                print(f"{time.time() - t0:6.2f}s hwnd {h} pid {pid} {pn} class {cls!r} title {tt!r} rect {r} | {cmd}",
                      flush=True)
        time.sleep(0.05)


if __name__ == "__main__":
    main()
