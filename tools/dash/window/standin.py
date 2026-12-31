"""The game's stand-in: a Win32 window in its own process with the real game's styles (style 0x14ce0000 visible,
exstyle 0x100 WS_EX_WINDOWEDGE: caption + thick frame, 1366x768 client), the known pattern painted in its client.
It logs every foreground change (SetWinEventHook EVENT_SYSTEM_FOREGROUND, perf_counter = QPC, system-wide) and its
own WM_ACTIVATE to a JSONL file, writes its hwnd to a file, and ends after --seconds or on WM_CLOSE.

    python standin.py --hwnd-file F [--fg-log F] [--x X --y Y] [--snap] [--topmost] [--round] [--seconds 120]

--cw/--ch: another client size (question 4 uses a small one). --snap puts its client at DISPLAY2's top-right (-1366, 261) itself; without it, the client goes to (--x, --y).
Corners are DONOTROUND (as snap_game.py leaves the real game) unless --round.
"""
import argparse
import ctypes
import json
import time
from ctypes import wintypes

import numpy as np

from common import PAT, W, H, HOLE

user32 = ctypes.WinDLL("user32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32")
dwmapi = ctypes.WinDLL("dwmapi")
kernel32 = ctypes.WinDLL("kernel32")
user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
user32.DefWindowProcW.restype = LRESULT
user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.CreateWindowExW.restype = wintypes.HWND
user32.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
                                   ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                   wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID]
user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                ctypes.c_int, wintypes.UINT]
WINEVENTPROC = ctypes.WINFUNCTYPE(None, wintypes.HANDLE, wintypes.DWORD, wintypes.HWND, wintypes.LONG,
                                  wintypes.LONG, wintypes.DWORD, wintypes.DWORD)
user32.SetWinEventHook.restype = wintypes.HANDLE


class WNDCLASSW(ctypes.Structure):
    _fields_ = [("style", wintypes.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
                ("cbWndExtra", ctypes.c_int), ("hInstance", wintypes.HINSTANCE), ("hIcon", wintypes.HICON),
                ("hCursor", wintypes.HANDLE), ("hbrBackground", wintypes.HBRUSH), ("lpszMenuName", wintypes.LPCWSTR),
                ("lpszClassName", wintypes.LPCWSTR)]


class PAINTSTRUCT(ctypes.Structure):
    _fields_ = [("hdc", wintypes.HDC), ("fErase", wintypes.BOOL), ("rcPaint", wintypes.RECT),
                ("fRestore", wintypes.BOOL), ("fIncUpdate", wintypes.BOOL), ("rgbReserved", ctypes.c_byte * 32)]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", ctypes.c_long), ("biHeight", ctypes.c_long),
                ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", ctypes.c_long), ("biYPelsPerMeter", ctypes.c_long),
                ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD)]


BGRA = np.ascontiguousarray(np.dstack([PAT, np.full((H, W), 255, np.uint8)]))
BMI = BITMAPINFOHEADER(ctypes.sizeof(BITMAPINFOHEADER), W, -H, 1, 32, 0, 0, 0, 0, 0, 0)
LOG = None
HWND = None


def log(**kw):
    kw["t"] = time.perf_counter()
    if LOG:
        LOG.write(json.dumps(kw) + "\n")
        LOG.flush()


def wndproc(hwnd, msg, wp, lp):
    if msg == 0x000F:
        ps = PAINTSTRUCT()
        hdc = user32.BeginPaint(hwnd, ctypes.byref(ps))
        gdi32.SetDIBitsToDevice(hdc, 0, 0, W, H, 0, 0, 0, H, BGRA.ctypes.data_as(ctypes.c_void_p), ctypes.byref(BMI), 0)
        user32.EndPaint(hwnd, ctypes.byref(ps))
        return 0
    if msg == 0x0006:                                   # WM_ACTIVATE
        log(ev="WM_ACTIVATE", state=wp & 0xFFFF)
    if msg == 0x0002:                                   # WM_DESTROY
        user32.PostQuitMessage(0)
    return user32.DefWindowProcW(hwnd, msg, wp, lp)


PROC = WNDPROC(wndproc)


def on_fg(hook, event, hwnd, idobj, idchild, thread, t):
    b = ctypes.create_unicode_buffer(128)
    user32.GetWindowTextW(hwnd, b, 128)
    log(ev="FOREGROUND", hwnd=hwnd or 0, ours=(hwnd == HWND), title=b.value)


FGPROC = WINEVENTPROC(on_fg)


def main():
    global LOG, HWND
    ap = argparse.ArgumentParser()
    ap.add_argument("--hwnd-file", required=True)
    ap.add_argument("--fg-log")
    ap.add_argument("--x", type=int, default=HOLE[0])
    ap.add_argument("--y", type=int, default=HOLE[1])
    ap.add_argument("--snap", action="store_true")
    ap.add_argument("--topmost", action="store_true")
    ap.add_argument("--round", action="store_true")
    ap.add_argument("--seconds", type=float, default=120)
    ap.add_argument("--nofg", action="store_true")
    ap.add_argument("--cw", type=int, default=W)
    ap.add_argument("--ch", type=int, default=H)
    ap.add_argument("--title", default="dash stand-in game")
    a = ap.parse_args()
    if a.fg_log:
        LOG = open(a.fg_log, "a", encoding="utf-8")
    hinst = kernel32.GetModuleHandleW(None)
    wc = WNDCLASSW(0x3, PROC, 0, 0, hinst, None, user32.LoadCursorW(None, ctypes.c_void_p(32512)), None, None,
                   "DashStandInGame")
    user32.RegisterClassW(ctypes.byref(wc))
    style, ex = 0x04CE0000, 0x100                   # the game's, without WS_VISIBLE
    r = wintypes.RECT(0, 0, a.cw, a.ch)
    user32.AdjustWindowRectExForDpi(ctypes.byref(r), style, False, ex, 96)
    cx, cy = (HOLE[0], HOLE[1]) if a.snap else (a.x, a.y)
    h = user32.CreateWindowExW(ex | (8 if a.topmost else 0), "DashStandInGame", a.title, style,
                               cx + r.left, cy + r.top, r.right - r.left, r.bottom - r.top, None, None, hinst, None)
    HWND = h
    if not a.round:
        v = ctypes.c_int(1)
        dwmapi.DwmSetWindowAttribute(h, 33, ctypes.byref(v), 4)
    hook = user32.SetWinEventHook(3, 3, None, FGPROC, 0, 0, 0)   # EVENT_SYSTEM_FOREGROUND, out of context
    user32.ShowWindow(h, 4 if a.nofg else 5)          # SW_SHOWNOACTIVATE | SW_SHOW
    user32.UpdateWindow(h)
    fgok = False if a.nofg else user32.SetForegroundWindow(h)
    log(ev="START", hwnd=h, set_fg=bool(fgok), hook=bool(hook))
    with open(a.hwnd_file, "w", encoding="utf-8") as f:
        f.write(str(h))
    msg = wintypes.MSG()
    end = time.perf_counter() + a.seconds
    while time.perf_counter() < end:
        while user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
            if msg.message == 0x0012:
                return
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))
        user32.MsgWaitForMultipleObjects(0, None, False, 5, 0x04FF)
    user32.DestroyWindow(h)


if __name__ == "__main__":
    main()
