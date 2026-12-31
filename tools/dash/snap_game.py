"""Snap the REAL game window (dashboard plan): its client area's top-left onto DISPLAY2's top-right corner
(client at (mon.right - 1366, mon.top)), title bar above the monitor's top. Records the original state first
(original_state.json), then: non-topmost snap -> corners grabbed with Win11 rounding on / DONOTROUND / on / off,
position at 0, 2, 10, 30 s; topmost snap at 0, 2, 10, 30 s; one SetForegroundWindow try (no key, no click); the bot's
own capture (neuro.capture.Screen) on the snapped window + one PNG; then restores (finally:) and verifies.

No keys, no clicks; touches only the game window's position, z-order band and DWM corner attribute.
Output: F:\\dev\\maple-corpus\\work\\dashboard-plan\\snap-game\\

    python tools\\dash\\snap_game.py
"""
import ctypes
import json
import sys
import time
from ctypes import wintypes
from pathlib import Path

import numpy as np

OUT = Path(r"F:\dev\maple-corpus\work\dashboard-plan\snap-game")
OUT.mkdir(parents=True, exist_ok=True)
W, H = 1366, 768

user32 = ctypes.WinDLL("user32", use_last_error=True)
dwmapi = ctypes.WinDLL("dwmapi")
shcore = ctypes.WinDLL("shcore")
user32.SetProcessDpiAwarenessContext.restype = wintypes.BOOL
DPI_OK = bool(user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)))
user32.FindWindowW.restype = wintypes.HWND
user32.GetForegroundWindow.restype = wintypes.HWND
user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                ctypes.c_int, wintypes.UINT]
user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from neuro import capture  # noqa: E402  (calls SetProcessDPIAware: harmless after the v2 context)

T0 = time.time()
LOG = []


def log(*a):
    s = f"{time.time() - T0:7.2f}s " + " ".join(str(x) for x in a)
    print(s, flush=True)
    LOG.append(s)


class MONITORINFOEXW(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                ("dwFlags", wintypes.DWORD), ("szDevice", wintypes.WCHAR * 32)]


class WINDOWPLACEMENT(ctypes.Structure):
    _fields_ = [("length", wintypes.UINT), ("flags", wintypes.UINT), ("showCmd", wintypes.UINT),
                ("ptMinPosition", wintypes.POINT), ("ptMaxPosition", wintypes.POINT),
                ("rcNormalPosition", wintypes.RECT)]


def monitors():
    out = []
    CB = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC, ctypes.POINTER(wintypes.RECT),
                            wintypes.LPARAM)

    def cb(hm, hdc, lprc, lp):
        mi = MONITORINFOEXW()
        mi.cbSize = ctypes.sizeof(mi)
        user32.GetMonitorInfoW(hm, ctypes.byref(mi))
        m, w = mi.rcMonitor, mi.rcWork
        out.append({"device": mi.szDevice, "monitor": [m.left, m.top, m.right, m.bottom],
                    "work": [w.left, w.top, w.right, w.bottom], "primary": bool(mi.dwFlags & 1)})
        return True
    user32.EnumDisplayMonitors(None, None, CB(cb), 0)
    return out


def rect(h):
    r = wintypes.RECT()
    user32.GetWindowRect(h, ctypes.byref(r))
    return [r.left, r.top, r.right, r.bottom]


def ext(h):
    r = wintypes.RECT()
    hr = dwmapi.DwmGetWindowAttribute(h, 9, ctypes.byref(r), ctypes.sizeof(r))
    return [r.left, r.top, r.right, r.bottom] if hr == 0 else f"hr {hr & 0xFFFFFFFF:#x}"


def client(h):
    b = capture.client_box(h)
    return [b["left"], b["top"], b["left"] + b["width"], b["top"] + b["height"]]


def corner_get(h):
    v = ctypes.c_int(-1)
    hr = dwmapi.DwmGetWindowAttribute(h, 33, ctypes.byref(v), 4)
    return {"hresult": f"{hr & 0xFFFFFFFF:#x}", "value": v.value}


def corner_set(h, val):
    v = ctypes.c_int(val)
    hr = dwmapi.DwmSetWindowAttribute(h, 33, ctypes.byref(v), 4)
    return f"{hr & 0xFFFFFFFF:#x}"


def title(h):
    b = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(h, b, 256)
    return b.value


def full_state(h, label=""):
    st = user32.GetWindowLongPtrW(h, -16) & 0xFFFFFFFF
    ex = user32.GetWindowLongPtrW(h, -20) & 0xFFFFFFFF
    wp = WINDOWPLACEMENT()
    wp.length = ctypes.sizeof(wp)
    user32.GetWindowPlacement(h, ctypes.byref(wp))
    n = wp.rcNormalPosition
    fg = user32.GetForegroundWindow()
    return {"label": label, "t": round(time.time() - T0, 2), "window_rect": rect(h), "client": client(h),
            "extended_frame": ext(h), "style": f"{st:#010x}", "exstyle": f"{ex:#010x}",
            "topmost": bool(ex & 0x8), "corner_get": corner_get(h), "showCmd": wp.showCmd,
            "normal_position": [n.left, n.top, n.right, n.bottom], "dpi": user32.GetDpiForWindow(h),
            "foreground_is_game": fg == h, "foreground": {"hwnd": fg or 0, "title": title(fg) if fg else ""}}


def grab_corners(box, tag, n=3, gap=0.15):
    """Rows 756-767 of the client, both corners (x 0-31, 1334-1365); n grabs `gap` apart, via mss."""
    import mss
    out = []
    with mss.mss() as s:
        for i in range(n):
            img = np.array(s.grab({"left": box[0], "top": box[1] + 756, "width": W, "height": 12}))[:, :, :3]
            out.append(img)
            time.sleep(gap)
    np.save(OUT / f"corners_{tag}.npy", np.stack(out))
    return out


def main():
    h = user32.FindWindowW(None, "MapleStory")
    res = {"dpi_v2_set": DPI_OK, "hwnd": h or 0, "monitors": monitors(), "log": LOG}
    if not h:
        print("no MapleStory window")
        return
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(h, ctypes.byref(pid))
    res["pid"] = pid.value
    orig = full_state(h, "original")
    res["original"] = orig
    (OUT / "original_state.json").write_text(json.dumps(orig, indent=1), encoding="utf-8")
    log("original", json.dumps(orig))
    wr, cl, ef = orig["window_rect"], orig["client"], orig["extended_frame"]
    res["frame"] = {
        "client_size": [cl[2] - cl[0], cl[3] - cl[1]],
        "window_rect_size": [wr[2] - wr[0], wr[3] - wr[1]],
        "client_minus_window_lrtb": [cl[0] - wr[0], wr[2] - cl[2], cl[1] - wr[1], wr[3] - cl[3]],
        "invisible_border_lrtb": ([ef[0] - wr[0], wr[2] - ef[2], ef[1] - wr[1], wr[3] - ef[3]]
                                  if isinstance(ef, list) else ef),
        "client_minus_visible_frame_lrtb": ([cl[0] - ef[0], ef[2] - cl[2], cl[1] - ef[1], ef[3] - cl[3]]
                                            if isinstance(ef, list) else ef)}
    log("frame", res["frame"])
    if res["frame"]["client_size"] != [W, H]:
        log("client is not 1366x768 - stopping, nothing moved")
        (OUT / "snap_game.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
        return
    d2 = [m for m in res["monitors"] if m["monitor"][2] - m["monitor"][0] == 1920]
    if len(d2) != 1:
        log("DISPLAY2 not found", res["monitors"])
        return
    mon = d2[0]["monitor"]
    target = (mon[2] - W, mon[1])
    off = (cl[0] - wr[0], cl[1] - wr[1])
    ww, wh = wr[2] - wr[0], wr[3] - wr[1]
    x, y = target[0] - off[0], target[1] - off[1]
    res["target_client_topleft"] = list(target)
    res["setwindowpos_xy"] = [x, y, ww, wh]
    prev_fg = user32.GetForegroundWindow()
    NOACT, NOZ, NOSIZE, NOMOVE = 0x0010, 0x0004, 0x0001, 0x0002

    def checks(label, t_start, at=(0, 2, 10, 30), corners_at=()):
        out = []
        for s in at:
            while time.time() - t_start < s:
                time.sleep(0.05)
            st = full_state(h, f"{label} {s}s")
            st["client_exact"] = st["client"] == [target[0], target[1], target[0] + W, target[1] + H]
            out.append(st)
            log(st["label"], st["window_rect"], st["client"], "exact" if st["client_exact"] else "MOVED",
                "topmost" if st["topmost"] else "", st["corner_get"])
            if s in corners_at:
                grab_corners(st["client"], f"{label}_{s}s")
        return out

    try:
        # 1. non-topmost snap, rounding as the game had it
        t = time.time()
        ok = user32.SetWindowPos(h, None, x, y, ww, wh, NOACT | NOZ)
        log("SetWindowPos non-topmost ->", bool(ok), ctypes.get_last_error())
        res["snap_returned"] = bool(ok)
        time.sleep(0.4)
        box = client(h)
        res["corners"] = {}
        grab_corners(box, "A_default_before")
        res["corners"]["set_square_hr"] = corner_set(h, 1)          # DWMWCP_DONOTROUND
        time.sleep(0.4)
        grab_corners(box, "B_square")
        res["corners"]["set_default_hr"] = corner_set(h, 0)         # DWMWCP_DEFAULT
        time.sleep(0.4)
        grab_corners(box, "C_default_again")
        res["corners"]["set_square_again_hr"] = corner_set(h, 1)
        time.sleep(0.4)
        grab_corners(box, "D_square_again")
        log("corner hresults", res["corners"])
        res["nontopmost"] = checks("nontopmost", t, corners_at=(30,))

        # 2. topmost
        t = time.time()
        ok = user32.SetWindowPos(h, wintypes.HWND(-1), x, y, ww, wh, NOACT)
        log("SetWindowPos HWND_TOPMOST ->", bool(ok))
        res["topmost"] = checks("topmost", t, corners_at=(30,))

        # 3. foreground (no key, no click)
        fg_ok = bool(user32.SetForegroundWindow(h))
        time.sleep(1.0)
        st = full_state(h, "after SetForegroundWindow 1s")
        st["SetForegroundWindow_returned"] = fg_ok
        st["client_exact"] = st["client"] == [target[0], target[1], target[0] + W, target[1] + H]
        res["foreground"] = [st]
        log("SetForegroundWindow ->", fg_ok, "game in front:", st["foreground_is_game"], st["client"])
        time.sleep(2.0)
        st2 = full_state(h, "after SetForegroundWindow 3s")
        st2["client_exact"] = st2["client"] == [target[0], target[1], target[0] + W, target[1] + H]
        res["foreground"].append(st2)

        # 4. the bot's own capture
        scr = capture.Screen(h)
        frame = scr.grab()
        import cv2
        p = OUT / "bot_grab_snapped.png"
        cv2.imwrite(str(p), frame)
        res["bot_capture"] = {"box": scr.box, "cols": list(scr.cols), "describe": scr.describe(),
                              "source": scr.source(), "frame_shape": list(frame.shape), "png": str(p),
                              "dxgi_outputs": [list(o[:2]) + [list(o[2])] for o in capture.dxgi_outputs()],
                              "check": scr.check()[0]}
        log("bot capture", res["bot_capture"])
        scr.close()
    except Exception as e:                                          # noqa: BLE001
        res["error"] = repr(e)
        log("ERROR", repr(e))
    finally:
        o = orig
        ins = wintypes.HWND(-1) if o["topmost"] else wintypes.HWND(-2)
        owr = o["window_rect"]
        ok = user32.SetWindowPos(h, ins, owr[0], owr[1], owr[2] - owr[0], owr[3] - owr[1], NOACT)
        res["restore_corner_hr"] = corner_set(h, 0)
        if prev_fg and prev_fg != h:
            res["restore_foreground_returned"] = bool(user32.SetForegroundWindow(prev_fg))
        time.sleep(1.0)
        after = full_state(h, "restored")
        after["window_rect_equal"] = after["window_rect"] == o["window_rect"]
        after["client_equal"] = after["client"] == o["client"]
        after["topmost_equal"] = after["topmost"] == o["topmost"]
        after["style_equal"] = after["style"] == o["style"] and after["exstyle"] == o["exstyle"]
        after["setwindowpos_returned"] = bool(ok)
        res["restored"] = after
        log("restored", json.dumps(after))
        grab_corners(after["client"], "R_restored")
        (OUT / "snap_game.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
