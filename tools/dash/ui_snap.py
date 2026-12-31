"""Snap test (dashboard plan, question 1): a stand-in window of our own with a 1366x768 client area and a normal
caption + border, placed so its client area sits in a monitor's top-right corner with the title bar off-screen
above; measures the frame sizes, whether Windows keeps the position (0 s, 2 s, 10 s, after a focus change), grabs the
client region with dxcam and mss and compares it to the painted pattern pixel by pixel, then restores.

Moves only the window it creates. Output: JSON (+ PNG of any mismatch) in F:\\dev\\maple-corpus\\work\\dashboard-plan\\ui.

    python tools\\dash\\ui_snap.py [--topmost]
"""
import ctypes
import json
import sys
import time
from ctypes import wintypes
from pathlib import Path

import numpy as np

OUT = Path(r"F:\dev\maple-corpus\work\dashboard-plan\ui")
W, H = 1366, 768

user32 = ctypes.WinDLL("user32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32")
dwmapi = ctypes.WinDLL("dwmapi")
shcore = ctypes.WinDLL("shcore")
kernel32 = ctypes.WinDLL("kernel32")

# per-monitor v2, before any window
user32.SetProcessDpiAwarenessContext.restype = wintypes.BOOL
DPI_OK = bool(user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)))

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
user32.MonitorFromPoint.restype = wintypes.HMONITOR
user32.MonitorFromPoint.argtypes = [wintypes.POINT, wintypes.DWORD]
user32.GetForegroundWindow.restype = wintypes.HWND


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


class MONITORINFOEXW(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                ("dwFlags", wintypes.DWORD), ("szDevice", wintypes.WCHAR * 32)]


def pattern():
    y, x = np.mgrid[0:H, 0:W]
    b = (x & 255).astype(np.uint8)
    g = (y & 255).astype(np.uint8)
    r = (((x >> 8) * 40 + (y >> 8) * 90 + (x ^ y)) & 255).astype(np.uint8)
    return np.dstack([b, g, r])                 # BGR, every pixel's (x, y) recoverable modulo 256 + its tile


PAT = pattern()
BGRA = np.ascontiguousarray(np.dstack([PAT, np.full((H, W), 255, np.uint8)]))
BMI = BITMAPINFOHEADER(ctypes.sizeof(BITMAPINFOHEADER), W, -H, 1, 32, 0, 0, 0, 0, 0, 0)

events = []


def wndproc(hwnd, msg, wp, lp):
    if msg == 0x000F:   # WM_PAINT
        ps = PAINTSTRUCT()
        hdc = user32.BeginPaint(hwnd, ctypes.byref(ps))
        gdi32.SetDIBitsToDevice(hdc, 0, 0, W, H, 0, 0, 0, H, BGRA.ctypes.data_as(ctypes.c_void_p),
                                ctypes.byref(BMI), 0)
        user32.EndPaint(hwnd, ctypes.byref(ps))
        return 0
    if msg == 0x02E0:   # WM_DPICHANGED
        events.append({"t": time.time(), "msg": "WM_DPICHANGED", "dpi": wp & 0xFFFF})
    if msg == 0x0003:   # WM_MOVE
        events.append({"t": time.time(), "msg": "WM_MOVE", "x": ctypes.c_short(lp & 0xFFFF).value,
                       "y": ctypes.c_short((lp >> 16) & 0xFFFF).value})
    if msg == 0x0005:   # WM_SIZE
        events.append({"t": time.time(), "msg": "WM_SIZE", "w": lp & 0xFFFF, "h": (lp >> 16) & 0xFFFF})
    return user32.DefWindowProcW(hwnd, msg, wp, lp)


PROC = WNDPROC(wndproc)


def pump(seconds):
    msg = wintypes.MSG()
    end = time.perf_counter() + seconds
    while True:
        while user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))
        if time.perf_counter() >= end:
            return
        time.sleep(0.005)


def rect(hwnd):
    r = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    return [r.left, r.top, r.right, r.bottom]


def ext(hwnd):
    r = wintypes.RECT()
    dwmapi.DwmGetWindowAttribute(hwnd, 9, ctypes.byref(r), ctypes.sizeof(r))   # DWMWA_EXTENDED_FRAME_BOUNDS
    return [r.left, r.top, r.right, r.bottom]


def client(hwnd):
    r = wintypes.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(r))
    p = wintypes.POINT(0, 0)
    user32.ClientToScreen(hwnd, ctypes.byref(p))
    return [p.x, p.y, p.x + r.right, p.y + r.bottom]


def state(hwnd, label):
    return {"label": label, "window_rect": rect(hwnd), "extended_frame": ext(hwnd), "client": client(hwnd),
            "dpi": user32.GetDpiForWindow(hwnd), "foreground_is_ours": user32.GetForegroundWindow() == hwnd}


def monitors():
    out = []
    CB = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC, ctypes.POINTER(wintypes.RECT),
                            wintypes.LPARAM)

    def cb(hm, hdc, lprc, lp):
        mi = MONITORINFOEXW()
        mi.cbSize = ctypes.sizeof(mi)
        user32.GetMonitorInfoW(hm, ctypes.byref(mi))
        dx, dy = wintypes.UINT(), wintypes.UINT()
        shcore.GetDpiForMonitor(hm, 0, ctypes.byref(dx), ctypes.byref(dy))   # MDT_EFFECTIVE_DPI
        m, w = mi.rcMonitor, mi.rcWork
        out.append({"device": mi.szDevice, "monitor": [m.left, m.top, m.right, m.bottom],
                    "work": [w.left, w.top, w.right, w.bottom], "primary": bool(mi.dwFlags & 1),
                    "dpi": dx.value, "scale_pct": round(dx.value / 96 * 100)})
        return True
    user32.EnumDisplayMonitors(None, None, CB(cb), 0)
    return out


def compare(img, label):
    img = img[:, :, :3]
    if img.shape[:2] != (H, W):
        return {"label": label, "shape": list(img.shape), "exact": False}
    d = np.any(img != PAT, axis=2)
    res = {"label": label, "shape": list(img.shape), "pixels_differing": int(d.sum()), "exact": bool(not d.any())}
    if d.any():
        ys, xs = np.where(d)
        res["diff_box"] = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
        res["first_diffs"] = [[int(x), int(y), img[y, x].tolist(), PAT[y, x].tolist()] for x, y in zip(xs[:8], ys[:8])]
        # offset search: is it the pattern shifted?
        best = None
        for dy in range(-12, 13):
            for dx in range(-12, 13):
                a = img[max(0, dy):H + min(0, dy), max(0, dx):W + min(0, dx)]
                b = PAT[max(0, -dy):H + min(0, -dy), max(0, -dx):W + min(0, -dx)]
                n = int(np.any(a != b, axis=2).sum())
                if best is None or n < best[0]:
                    best = (n, dx, dy)
        res["best_shift"] = {"dx": best[1], "dy": best[2], "pixels_differing": best[0]}
        import cv2
        cv2.imwrite(str(OUT / f"snap_mismatch_{label}.png"), np.dstack([d.astype(np.uint8) * 255] * 3))
        cv2.imwrite(str(OUT / f"snap_grab_{label}.png"), img)
    return res


def grab(box, phase=""):
    """box = client rect on the desktop. dxcam from the output holding it, and mss."""
    import mss
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from neuro import capture
    res = {}
    outs = capture.dxgi_outputs()
    pic = tuple(box)
    idx = capture.pick_output(pic, [o[2] for o in outs])
    if idx is None:
        res["dxcam"] = {"error": "no output holds the box", "outputs": outs}
    else:
        d, o, mon = outs[idx]
        cam = capture.camera(d, o)
        region = capture.region_on(pic, mon)
        img = None
        t0 = time.perf_counter()
        while img is None and time.perf_counter() - t0 < 3:
            img = cam.grab(region=region)
            if img is None:
                pump(0.02)
        res["dxcam_output"] = {"device": d, "output": o, "monitor": mon, "region": list(region)}
        res["dxcam"] = compare(img, f"dxcam_{o}{phase}") if img is not None else {"error": "no frame in 3 s"}
    with mss.mss() as s:
        shot = np.array(s.grab({"left": box[0], "top": box[1], "width": W, "height": H}))
    res["mss"] = compare(shot, f"mss_{box[0]}_{box[1]}{phase}")
    return res


def snap_test(hwnd, mon, name, topmost):
    """Client top-left = (monitor right - W, monitor top)."""
    target = (mon["monitor"][2] - W, mon["monitor"][1])
    wr, cl = rect(hwnd), client(hwnd)
    off = (cl[0] - wr[0], cl[1] - wr[1])                          # client's offset inside GetWindowRect
    ww, wh = wr[2] - wr[0], wr[3] - wr[1]
    x, y = target[0] - off[0], target[1] - off[1]
    ins = wintypes.HWND(-1) if topmost else wintypes.HWND(0)
    flags = 0x0010 | (0 if topmost else 0x0004)                     # SWP_NOACTIVATE (| SWP_NOZORDER)
    t0 = time.time()
    ok = user32.SetWindowPos(hwnd, ins, x, y, ww, wh, flags)
    rec = {"monitor": name, "target_client_topleft": list(target), "client_offset_in_window_rect": list(off),
           "setwindowpos": [x, y, ww, wh], "returned": bool(ok), "states": []}
    n0 = len(events)
    rec["states"].append(state(hwnd, "0s"))
    pump(2)
    rec["states"].append(state(hwnd, "2s"))
    user32.InvalidateRect(hwnd, None, False)
    pump(0.3)
    rec["grab"] = grab(client(hwnd), ("_top" if topmost else "") + ("_sq" if "--square" in sys.argv else ""))
    pump(7.7)
    rec["states"].append(state(hwnd, "10s"))
    # focus change: activate our second window, then back
    rec["fg_before"] = user32.GetForegroundWindow() == hwnd
    rec["set_fg_other"] = bool(user32.SetForegroundWindow(OTHER))
    pump(1)
    rec["states"].append(state(hwnd, "after focus to other window"))
    rec["set_fg_back"] = bool(user32.SetForegroundWindow(hwnd))
    pump(1)
    rec["states"].append(state(hwnd, "after focus back"))
    user32.InvalidateRect(hwnd, None, False)
    pump(0.3)
    rec["grab_after_focus"] = grab(client(hwnd), "_afterfocus" + (("_top" if topmost else "") + ("_sq" if "--square" in sys.argv else "")))
    rec["events"] = [dict(e, t=round(e["t"] - t0, 3)) for e in events[n0:]]
    rec["client_exact_every_state"] = all(s["client"][:2] == list(target) and
                                          s["client"][2] - s["client"][0] == W and
                                          s["client"][3] - s["client"][1] == H for s in rec["states"])
    return rec


def main():
    topmost = "--topmost" in sys.argv
    OUT.mkdir(parents=True, exist_ok=True)
    hinst = kernel32.GetModuleHandleW(None)
    wc = WNDCLASSW(0x3, PROC, 0, 0, hinst, None, user32.LoadCursorW(None, ctypes.c_void_p(32512)), None, None,
                   "DashSnapStandIn")
    user32.RegisterClassW(ctypes.byref(wc))
    style, exstyle = 0x00CF0000, 0                                  # WS_OVERLAPPEDWINDOW
    # client 1366x768 at 96 dpi on the primary: size from AdjustWindowRectExForDpi
    r = wintypes.RECT(0, 0, W, H)
    user32.AdjustWindowRectExForDpi(ctypes.byref(r), style, False, exstyle, 96)
    adj = [r.left, r.top, r.right, r.bottom]
    start = (200, 200)
    hwnd = user32.CreateWindowExW(exstyle, "DashSnapStandIn", "dash snap stand-in", style, start[0], start[1],
                                  r.right - r.left, r.bottom - r.top, None, None, hinst, None)
    global OTHER
    OTHER = user32.CreateWindowExW(0, "DashSnapStandIn", "dash focus other", style, 300, 300, 400, 300,
                                   None, None, hinst, None)
    if "--square" in sys.argv:              # DWMWA_WINDOW_CORNER_PREFERENCE = DWMWCP_DONOTROUND
        v = ctypes.c_int(1)
        dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(v), 4)
    user32.ShowWindow(OTHER, 4)
    user32.ShowWindow(hwnd, 5)
    user32.SetForegroundWindow(hwnd)
    pump(1)
    user32.GetThreadDpiAwarenessContext.restype = ctypes.c_void_p
    aw = user32.GetAwarenessFromDpiAwarenessContext(ctypes.c_void_p(user32.GetThreadDpiAwarenessContext()))
    res = {"dpi_awareness_v2_set": DPI_OK, "dpi_awareness_now": aw, "topmost": topmost, "monitors": monitors(),
           "adjust_window_rect_96": adj, "created": state(hwnd, "created")}
    s = res["created"]
    wr, ef, cl = s["window_rect"], s["extended_frame"], s["client"]
    res["frame"] = {
        "window_rect_size": [wr[2] - wr[0], wr[3] - wr[1]],
        "extended_frame_size": [ef[2] - ef[0], ef[3] - ef[1]],
        "invisible_border_lrtb": [ef[0] - wr[0], wr[2] - ef[2], ef[1] - wr[1], wr[3] - ef[3]],
        "client_minus_window_lrtb": [cl[0] - wr[0], wr[2] - cl[2], cl[1] - wr[1], wr[3] - cl[3]],
        "client_minus_visible_frame_lrtb": [cl[0] - ef[0], ef[2] - cl[2], cl[1] - ef[1], ef[3] - cl[3]],
    }
    original = rect(hwnd)
    res["tests"] = []
    mons = res["monitors"]
    order = sorted(mons, key=lambda m: not (m["monitor"][2] - m["monitor"][0] == 1920))   # DISPLAY2 first
    for m in order:
        res["tests"].append(snap_test(hwnd, m, m["device"], topmost))
        # restore
        user32.SetWindowPos(hwnd, wintypes.HWND(-2) if topmost else wintypes.HWND(0), original[0], original[1],
                            original[2] - original[0], original[3] - original[1], 0x0010 | (0 if topmost else 0x0004))
        pump(1)
        st = state(hwnd, "restored")
        st["equals_original"] = st["window_rect"] == original
        res["tests"][-1]["restored"] = st
    user32.DestroyWindow(OTHER)
    user32.DestroyWindow(hwnd)
    pump(0.2)
    name = ("snap_topmost" if topmost else "snap") + ("_square" if "--square" in sys.argv else "") + ".json"
    (OUT / name).write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1)[:6000])


OTHER = None
if __name__ == "__main__":
    main()
