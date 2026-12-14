"""Raw screenshots and short lossless bursts of the game window, at any size (PLAN-wide-view.md's prototype).

    .venv\\Scripts\\python tools\\wide\\shot.py one   --label NAME [--delay 8] [--count 1] [--every 5] [--wait 0]
    .venv\\Scripts\\python tools\\wide\\shot.py burst --label NAME [--delay 8] [--seconds 20] [--fps 30] [--wait 0]
      test switches: --title "Other window"   aim at another window (exact title, as capture.find_window)
                     --region x,y,w,h         aim at a screen rectangle, no window (the burst's speed test)
                     --no-focus               do not wait for the window to be in front
                     --force                  write over an existing label
                     --ram-mb 1500            burst: the most frame memory waiting for the disk

It sends NO input and registers no hotkey. After `--delay` seconds (time to click into the game) it waits until the
game window is the foreground window (`--wait S`: give up after S seconds, 0 = forever), beeps and grabs.

What is saved, to F:\\dev\\maple-corpus\\work\\wide-view-plan\\shots\\<label>\\:
  * `one`: per grab `NNN_dxcam.png` and `NNN_mss.png` - the RAW client area, no resize, no pillarbox crop (unlike
    neuro/capture.py's `normalize`), and a line saying whether the two are identical. mss is grabbed just before
    and just after dxcam; the dxcam picture is compared with the one after, and the before / after pair says whether
    the screen itself changed during the grab (then a dxcam / mss difference is the game moving, not the grabber).
  * `burst`: dxcam only, `frame_NNNNNN.png` (cv2 PNG level 1, lossless) written by writer threads so the grab loop
    never waits for the disk; the frames waiting are capped (`--ram-mb`, and at most half the free RAM): reached ->
    the burst stops and says so. `frames.jsonl`: index, perf_counter time, dxcam's frame time, same-as-before, the
    window still in front. The last line: wanted / written, the rate, the longest gap, identical frames.
  * `info.json`: per grab the window (title, class, style / extended style with the flags that matter, window /
    client / DWM frame rects on the screen), its monitor (device, bounds, primary, DPI), whether the client covers
    the whole monitor, the game's DPI awareness, elevation of the game and of this process, the dxcam frame's state
    (None / black / stale), and what neuro's own checks would say WITHOUT acting on them (`neuro_view`):
      - `check_state`: what `Screen.check()` returns for this box just after a calibrate ('ok' / 'size' / 'gone');
      - `columns`, `picture_line`: `capture.game_columns` on the raw mss picture and `capture.picture`'s log line
        (the crop neuro would take, and whether it would resize to 1366x768);
      - `record_refuses`: the message of `runtime/record.py`'s `_native` (copied here, not imported: importing
        record.py pulls the whole runner);
      - `focus_guard_ok`: `keyboard.Keyboard.focused()`'s test, GetForegroundWindow() == hwnd (SendInput sender);
      - `dxcam_output`: the output `Screen.calibrate()` would aim dxcam at for neuro's cropped picture.
    neuro's `Screen` is NOT constructed (its calibrate crops the pillarbox columns and starts a camera on the crop):
    the tool calls the lower functions `find_window`, `client_box`, `game_columns`, `picture`, `dxgi_outputs`,
    `pick_output`, `region_on`, `camera` of neuro/capture.py itself.

Elevation: nothing here needs it - FindWindow, GetClientRect, GetForegroundWindow, DXGI duplication and BitBlt (mss)
all work from a normal console on an elevated game. Only reading the game process's token (is it elevated? its DPI
awareness by process handle) may be refused; that is said in info.json and on the console, and nothing depends on it.
"""
import argparse
import ctypes
import json
import queue
import shutil
import sys
import threading
import time
import winsound
from ctypes import wintypes
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import cv2  # noqa: E402
import mss  # noqa: E402
import numpy as np  # noqa: E402

from neuro import capture  # noqa: E402  (its import makes this process DPI-aware, as neuro is)

OUT_ROOT = Path(r"F:\dev\maple-corpus\work\wide-view-plan\shots")
user32 = capture.user32
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
dwmapi = ctypes.WinDLL("dwmapi")
try:
    shcore = ctypes.WinDLL("shcore")
except OSError:                                     # pragma: no cover - Windows 8.1+ has it
    shcore = None

WS = {"WS_POPUP": 0x80000000, "WS_CAPTION": 0x00C00000, "WS_BORDER": 0x00800000, "WS_DLGFRAME": 0x00400000,
      "WS_THICKFRAME": 0x00040000, "WS_SYSMENU": 0x00080000, "WS_MAXIMIZE": 0x01000000, "WS_MINIMIZE": 0x20000000,
      "WS_VISIBLE": 0x10000000}
WS_EX = {"WS_EX_TOPMOST": 0x8, "WS_EX_TOOLWINDOW": 0x80, "WS_EX_WINDOWEDGE": 0x100, "WS_EX_APPWINDOW": 0x40000,
         "WS_EX_LAYERED": 0x80000, "WS_EX_NOREDIRECTIONBITMAP": 0x200000}
QUNS = {1: "not present (screensaver / locked)", 2: "busy (a fullscreen app, not D3D)", 3: "running D3D fullscreen "
        "(exclusive)", 4: "presentation mode", 5: "accepts notifications (no fullscreen app)", 6: "quiet time",
        7: "app (Windows Store) fullscreen"}


class MONITORINFOEXW(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                ("dwFlags", wintypes.DWORD), ("szDevice", wintypes.WCHAR * 32)]


user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.MonitorFromWindow.restype = wintypes.HMONITOR
user32.MonitorFromRect.restype = wintypes.HMONITOR
user32.GetForegroundWindow.restype = wintypes.HWND
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.GetCurrentProcess.restype = wintypes.HANDLE
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
advapi32.OpenProcessToken.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE)]
advapi32.GetTokenInformation.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
                                         ctypes.POINTER(wintypes.DWORD)]
kernel32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                                ctypes.POINTER(wintypes.DWORD)]


def rect(r) -> dict:
    return {"left": r.left, "top": r.top, "right": r.right, "bottom": r.bottom,
            "width": r.right - r.left, "height": r.bottom - r.top}


def win_text(hwnd) -> str:
    buf = ctypes.create_unicode_buffer(512)
    user32.GetWindowTextW(hwnd, buf, 512)
    return buf.value


def win_class(hwnd) -> str:
    buf = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, buf, 256)
    return buf.value


def flags(value: int, table: dict) -> list:
    return [name for name, bit in table.items() if value & bit]


def monitor_info(hmon) -> dict:
    mi = MONITORINFOEXW()
    mi.cbSize = ctypes.sizeof(mi)
    if not user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
        return {"error": f"GetMonitorInfoW failed ({ctypes.get_last_error()})"}
    out = {"device": mi.szDevice, "bounds": rect(mi.rcMonitor), "work_area": rect(mi.rcWork),
           "primary": bool(mi.dwFlags & 1)}
    if shcore is not None:
        dx, dy = wintypes.UINT(), wintypes.UINT()
        if shcore.GetDpiForMonitor(hmon, 0, ctypes.byref(dx), ctypes.byref(dy)) == 0:   # MDT_EFFECTIVE_DPI
            out["dpi"] = dx.value
            out["scale_percent"] = round(100 * dx.value / 96)
    return out


def awareness_name(v: int) -> str:
    return {-1: "invalid", 0: "unaware", 1: "system aware", 2: "per-monitor aware"}.get(v, str(v))


def window_dpi(hwnd) -> dict:
    """The window's own DPI awareness (no process handle needed) and the DPI Windows gives it."""
    out = {}
    try:
        ctx = user32.GetWindowDpiAwarenessContext(wintypes.HWND(hwnd))
        user32.GetAwarenessFromDpiAwarenessContext.argtypes = [ctypes.c_void_p]
        out["window_awareness"] = awareness_name(user32.GetAwarenessFromDpiAwarenessContext(ctypes.c_void_p(ctx)))
        out["window_dpi"] = user32.GetDpiForWindow(wintypes.HWND(hwnd))
    except (AttributeError, OSError) as e:
        out["window_awareness_error"] = str(e)
    return out


def own_dpi() -> str:
    try:
        ctx = user32.GetThreadDpiAwarenessContext()
        user32.GetAwarenessFromDpiAwarenessContext.argtypes = [ctypes.c_void_p]
        return awareness_name(user32.GetAwarenessFromDpiAwarenessContext(ctypes.c_void_p(ctx)))
    except (AttributeError, OSError) as e:
        return f"unknown ({e})"


def token_elevated(hproc) -> tuple:
    """(True / False, None) or (None, why it could not be read)."""
    tok = wintypes.HANDLE()
    if not advapi32.OpenProcessToken(hproc, 0x0008, ctypes.byref(tok)):        # TOKEN_QUERY
        err = ctypes.get_last_error()
        why = "access denied" if err == 5 else f"error {err}"
        return None, why
    try:
        elev, size = wintypes.DWORD(), wintypes.DWORD()
        if not advapi32.GetTokenInformation(tok, 20, ctypes.byref(elev), 4, ctypes.byref(size)):  # TokenElevation
            return None, f"GetTokenInformation error {ctypes.get_last_error()}"
        return bool(elev.value), None
    finally:
        kernel32.CloseHandle(tok)


def process_facts(hwnd) -> dict:
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(wintypes.HWND(hwnd), ctypes.byref(pid))
    out = {"pid": pid.value}
    h = kernel32.OpenProcess(0x1000, False, pid.value)                         # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        out["open_error"] = f"OpenProcess refused (error {ctypes.get_last_error()})"
        return out
    try:
        buf, n = ctypes.create_unicode_buffer(1024), wintypes.DWORD(1024)
        if kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)):
            out["image"] = buf.value
        elevated, why = token_elevated(h)
        out["elevated"] = elevated if why is None else f"unknown: {why}"
        if shcore is not None:
            v = ctypes.c_int(-1)
            hr = shcore.GetProcessDpiAwareness(wintypes.HANDLE(h), ctypes.byref(v))
            out["process_dpi_awareness"] = (awareness_name(v.value) if hr == 0
                                            else f"unknown: GetProcessDpiAwareness hr 0x{hr & 0xFFFFFFFF:08X}")
    finally:
        kernel32.CloseHandle(h)
    return out


def self_elevated():
    v, why = token_elevated(kernel32.GetCurrentProcess())
    return v if why is None else f"unknown: {why}"


def fullscreen_state() -> str:
    st = ctypes.c_int(0)
    try:
        if ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(st)) == 0:
            return f"{st.value}: {QUNS.get(st.value, '?')}"
    except (AttributeError, OSError):
        pass
    return "unknown"


def window_facts(hwnd) -> dict:
    """Everything about the window that a 1920x1080 / borderless / fullscreen question needs."""
    style = user32.GetWindowLongPtrW(hwnd, -16) & 0xFFFFFFFF
    exstyle = user32.GetWindowLongPtrW(hwnd, -20) & 0xFFFFFFFF
    wr = wintypes.RECT()
    user32.GetWindowRect(wintypes.HWND(hwnd), ctypes.byref(wr))
    fr = wintypes.RECT()
    dwm = dwmapi.DwmGetWindowAttribute(wintypes.HWND(hwnd), 9, ctypes.byref(fr), ctypes.sizeof(fr))  # EXTENDED_FRAME
    box = capture.client_box(hwnd)
    hmon = user32.MonitorFromWindow(wintypes.HWND(hwnd), 2)                     # MONITOR_DEFAULTTONEAREST
    mon = monitor_info(hmon)
    b = mon.get("bounds", {})
    covers = bool(b) and (box["left"], box["top"], box["width"], box["height"]) == (
        b["left"], b["top"], b["width"], b["height"])
    return {"hwnd": f"0x{hwnd:X}", "title": win_text(hwnd), "class": win_class(hwnd),
            "style": f"0x{style:08X}", "style_flags": flags(style, WS),
            "exstyle": f"0x{exstyle:08X}", "exstyle_flags": flags(exstyle, WS_EX),
            "window_rect": rect(wr), "dwm_frame_rect": rect(fr) if dwm == 0 else f"DwmGetWindowAttribute hr {dwm}",
            "client_rect": {**box, "right": box["left"] + box["width"], "bottom": box["top"] + box["height"]},
            "monitor": mon, "client_covers_monitor": covers, **window_dpi(hwnd), "process": process_facts(hwnd)}


def region_monitor(box) -> dict:
    r = wintypes.RECT(box["left"], box["top"], box["left"] + box["width"], box["top"] + box["height"])
    return monitor_info(user32.MonitorFromRect(ctypes.byref(r), 2))


def native_refusal(cols, height):
    """runtime/record.py's `_native`, copied (importing record.py pulls the runner): why `record` refuses."""
    if (cols[1] - cols[0], height) != (capture.W, capture.H):
        return (f"the game picture is {cols[1] - cols[0]}x{height}, not the native {capture.W}x{capture.H} window: "
                "set the game windowed at exactly 1366x768 (display scale 100 %)")
    return None


def neuro_view(hwnd, box, raw_mss) -> dict:
    """What neuro's own checks would say about this window - nothing acted on."""
    out = {}
    if hwnd is not None:
        if not user32.IsWindow(hwnd):
            out["check_state"] = "gone"
        else:
            out["check_state"] = "size" if (box["width"], box["height"]) != (capture.W, capture.H) else "ok"
        out["focus_guard_ok"] = user32.GetForegroundWindow() == hwnd
        out["find_window_MapleStory_is_this"] = capture.find_window() == hwnd
    if raw_mss is not None and box["width"] > 0 and box["height"] > 0:
        cols = capture.game_columns(raw_mss)
        out["columns"] = list(cols)
        out["picture_line"] = capture.picture(cols, box["height"], "dxcam")
        out["would_resize_to_1366x768"] = (cols[1] - cols[0], box["height"]) != (capture.W, capture.H)
        out["record_refuses"] = native_refusal(cols, box["height"])
        pic = (box["left"] + cols[0], box["top"], box["left"] + cols[1], box["top"] + box["height"])
        try:
            outs = capture.dxgi_outputs()
            i = capture.pick_output(pic, [m for _, _, m in outs])
            out["dxcam_output"] = ("none: the picture is not whole on one monitor -> neuro would use mss"
                                   if i is None else capture.output_name(*outs[i]))
        except Exception as e:                          # noqa: BLE001
            out["dxcam_output"] = f"dxgi error: {e}"
    return out


# ---------------------------------------------------------------- grabbing


def bgr_mss(sct, box) -> np.ndarray:
    return np.ascontiguousarray(np.asarray(sct.grab(box))[:, :, :3])


def aim_dxcam(box):
    """(camera, region, output name) for the box on the monitor that holds it whole, or (None, None, why not)."""
    pic = (box["left"], box["top"], box["left"] + box["width"], box["top"] + box["height"])
    outs = capture.dxgi_outputs()
    i = capture.pick_output(pic, [m for _, _, m in outs])
    if i is None:
        return None, None, "the client box is not whole on one monitor: dxcam grabs one output"
    device, output, monitor = outs[i]
    return capture.camera(device, output), capture.region_on(pic, monitor), capture.output_name(device, output, monitor)


def diff(a, b) -> dict:
    if a is None or b is None:
        return {"comparable": False}
    if a.shape != b.shape:
        return {"comparable": False, "shapes": [list(a.shape), list(b.shape)]}
    d = cv2.absdiff(a, b)
    px = int(np.count_nonzero(d.max(axis=2)))
    return {"comparable": True, "identical": px == 0, "pixels_differing": px, "max_difference": int(d.max())}


class Target:
    """The window (or the test region) being grabbed."""

    def __init__(self, args):
        self.region = None
        self.hwnd = None
        if args.region:
            x, y, w, h = (int(v) for v in args.region.split(","))
            self.region = {"left": x, "top": y, "width": w, "height": h}
            self.name = f"region {x},{y} {w}x{h}"
        else:
            self.title = args.title
            self.hwnd = capture.find_window(args.title)
            if not self.hwnd:
                sys.exit(f"no window titled exactly '{args.title}' (FindWindowW, as neuro/capture.find_window)")
            self.name = f"window '{args.title}' (0x{self.hwnd:X})"

    def box(self) -> dict:
        return dict(self.region) if self.region else capture.client_box(self.hwnd)

    def facts(self) -> dict:
        if self.region:
            return {"region": self.region, "monitor": region_monitor(self.region)}
        return window_facts(self.hwnd)

    def in_front(self) -> bool:
        return self.region is not None or user32.GetForegroundWindow() == self.hwnd


def wait_front(target, args) -> bool:
    if args.delay > 0:
        print(f"waiting {args.delay:g} s: click into the game now", flush=True)
        time.sleep(args.delay)
    if args.no_focus or target.region:
        return True
    t0, said = time.monotonic(), None
    while not target.in_front():
        if not user32.IsWindow(target.hwnd):
            print("the window is gone", flush=True)
            return False
        fg = user32.GetForegroundWindow()
        if fg != said:
            print(f"waiting for {target.name} to be in front; in front now: '{win_text(fg)}' "
                  f"({'none' if not fg else win_class(fg)})", flush=True)
            said = fg
        if args.wait and time.monotonic() - t0 > args.wait:
            print(f"gave up after {args.wait:g} s: the window never came to the front; nothing grabbed", flush=True)
            return False
        time.sleep(0.2)
    return True


def beep(hz=1200, ms=90):
    try:
        winsound.Beep(hz, ms)
    except RuntimeError:
        pass


def out_dir(args) -> Path:
    out = OUT_ROOT / args.label
    if out.exists() and any(out.iterdir()):
        if not args.force:
            sys.exit(f"{out} exists: another --label, or --force to replace it")
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)
    return out


def common_info(args, target) -> dict:
    return {"tool": "tools/wide/shot.py", "argv": sys.argv[1:], "mode": args.mode, "target": target.name,
            "this_process": {"elevated": self_elevated(), "dpi_awareness": own_dpi()},
            "desktop": [{"output": capture.output_name(d, o, m)} for d, o, m in capture.dxgi_outputs()]}


def run_one(args):
    target = Target(args)
    out = out_dir(args)
    info = {**common_info(args, target), "grabs": []}
    if not wait_front(target, args):
        info["result"] = "gave up waiting for the window to be in front"
        info["window_when_given_up"] = target.facts() if target.region or user32.IsWindow(target.hwnd) else None
        (out / "info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
        return 2
    prev_dx = prev_mss = None
    sct = mss.MSS()
    for k in range(args.count):
        if k:
            time.sleep(args.every)
            if not wait_front(target, argparse.Namespace(**{**vars(args), "delay": 0})):
                break
        beep()
        g = {"index": k, "time": datetime.now().isoformat(timespec="milliseconds"), "perf_counter": time.perf_counter()}
        box = target.box()
        g.update(target.facts())
        g["box_grabbed"] = box
        g["in_front_at_grab"] = target.in_front()
        if box["width"] <= 0 or box["height"] <= 0:
            g["error"] = f"client area {box['width']}x{box['height']} (minimized?): nothing grabbed"
            print(f"#{k}: {g['error']}", flush=True)
            info["grabs"].append(g)
            continue
        mss_a = bgr_mss(sct, box)
        dx, dxs = None, {}
        try:
            cam, region, where = aim_dxcam(box)
            dxs["output"] = where
            if cam is not None:
                cam.start(region=region, target_fps=60, video_mode=True)      # the call path of Screen.calibrate
                try:
                    time.sleep(0.3)
                    dx = cam.get_latest_frame()
                finally:
                    cam.stop()
        except Exception as e:                          # noqa: BLE001
            dxs["error"] = f"{type(e).__name__}: {e}"
        mss_b = bgr_mss(sct, box)
        dxs["none"] = dx is None
        if dx is not None:
            dx = np.ascontiguousarray(dx)
            dxs["shape"] = list(dx.shape)
            dxs["all_black"] = bool(dx.max() < 10)
            screen_changed = prev_mss is not None and not diff(prev_mss, mss_b).get("identical", False)
            dxs["stale"] = bool(prev_dx is not None and screen_changed and diff(prev_dx, dx).get("identical", False))
            cv2.imwrite(str(out / f"{k:03d}_dxcam.png"), dx, [cv2.IMWRITE_PNG_COMPRESSION, 1])
        cv2.imwrite(str(out / f"{k:03d}_mss.png"), mss_b, [cv2.IMWRITE_PNG_COMPRESSION, 1])
        g["dxcam"] = dxs
        g["dxcam_vs_mss_after"] = diff(dx, mss_b)
        g["mss_before_vs_after"] = diff(mss_a, mss_b)
        g["neuro_view"] = neuro_view(target.hwnd, box, mss_b)
        g["fullscreen_state"] = fullscreen_state()
        info["grabs"].append(g)
        d, s = g["dxcam_vs_mss_after"], g["mss_before_vs_after"]
        same = ("dxcam = mss" if d.get("identical") else
                f"dxcam != mss: {d.get('pixels_differing')} px differ, max {d.get('max_difference')}"
                if d.get("comparable") else f"dxcam not compared ({dxs.get('error') or dxs.get('output')})")
        moving = "screen still" if s.get("identical") else f"screen moved during the grab ({s.get('pixels_differing')} px)"
        nv = g["neuro_view"]
        print(f"#{k}: {box['width']}x{box['height']} at {box['left']},{box['top']}; {same}; {moving}; "
              f"neuro: check '{nv.get('check_state', '-')}', {nv.get('picture_line', '')}"
              + ("; dxcam BLACK" if dxs.get("all_black") else "") + ("; dxcam STALE" if dxs.get("stale") else ""),
              flush=True)
        prev_dx, prev_mss = dx, mss_b
    (out / "info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(f"-> {out}", flush=True)
    return 0


def free_ram_mb() -> int:
    class MEMSTAT(ctypes.Structure):
        _fields_ = [("dwLength", wintypes.DWORD), ("dwMemoryLoad", wintypes.DWORD), ("ullTotalPhys", ctypes.c_uint64),
                    ("ullAvailPhys", ctypes.c_uint64), ("ullTotalPageFile", ctypes.c_uint64),
                    ("ullAvailPageFile", ctypes.c_uint64), ("ullTotalVirtual", ctypes.c_uint64),
                    ("ullAvailVirtual", ctypes.c_uint64), ("ullAvailExtendedVirtual", ctypes.c_uint64)]
    m = MEMSTAT()
    m.dwLength = ctypes.sizeof(m)
    kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return int(m.ullAvailPhys // 2**20)


def run_burst(args):
    target = Target(args)
    out = out_dir(args)
    info = common_info(args, target)
    if not wait_front(target, args):
        info["result"] = "gave up waiting for the window to be in front"
        info["window_when_given_up"] = target.facts() if target.region or user32.IsWindow(target.hwnd) else None
        (out / "info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
        return 2
    box = target.box()
    info["before"] = target.facts()
    info["box_grabbed"] = box
    cam, region, where = aim_dxcam(box)
    info["dxcam_output"] = where
    if cam is None:
        info["result"] = f"no dxcam: {where}"
        (out / "info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
        sys.exit(f"burst needs dxcam: {where}")
    frame_mb = box["width"] * box["height"] * 3 / 2**20
    cap_mb = min(args.ram_mb, free_ram_mb() // 2)
    cap_frames = max(2, int(cap_mb / frame_mb))
    info["memory"] = {"frame_mb": round(frame_mb, 2), "cap_mb": cap_mb, "cap_frames": cap_frames}
    print(f"burst: {box['width']}x{box['height']} on {where}, {args.seconds:g} s at {args.fps}/s; "
          f"{frame_mb:.1f} MB a frame, at most {cap_frames} frames ({cap_mb} MB) waiting for the disk", flush=True)

    q: queue.Queue = queue.Queue()
    slots = threading.BoundedSemaphore(cap_frames)
    written, errors, lock = [0], [], threading.Lock()
    peak = [0]

    def writer():
        while True:
            item = q.get()
            if item is None:
                return
            i, f = item
            ok = cv2.imwrite(str(out / f"frame_{i:06d}.png"), f, [cv2.IMWRITE_PNG_COMPRESSION, 1])
            slots.release()
            with lock:
                if ok:
                    written[0] += 1
                else:
                    errors.append(i)

    threads = [threading.Thread(target=writer, daemon=True, name=f"png{j}") for j in range(args.writers)]
    for t in threads:
        t.start()
    want = int(round(args.seconds * args.fps))
    stopped = None
    rows, prev = [], None
    beep()
    cam.start(region=region, target_fps=args.fps, video_mode=True)
    try:
        for i in range(want):
            got = cam.get_latest_frame(with_timestamp=True)
            t = time.perf_counter()
            if got is None:
                stopped = f"dxcam returned None at frame {i}"
                break
            f, ts = got
            same = prev is not None and np.array_equal(f, prev)
            prev = f
            if not slots.acquire(blocking=False):
                stopped = (f"the disk is behind: {cap_frames} frames ({cap_mb} MB) waiting at frame {i} - stopped "
                           "instead of swapping (fewer --seconds, a lower --fps or a faster disk)")
                break
            with lock:
                peak[0] = max(peak[0], q.qsize() + 1)
            q.put((i, f))
            rows.append({"i": i, "t": round(t, 6), "dxcam_t": round(ts, 6), "same_as_before": bool(same),
                         "in_front": target.in_front()})
    finally:
        cam.stop()
    t_end = time.perf_counter()
    beep(900)
    for _ in threads:
        q.put(None)
    for t in threads:
        t.join()
    t_disk = time.perf_counter()
    with (out / "frames.jsonl").open("w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    n = len(rows)
    gaps = [b["t"] - a["t"] for a, b in zip(rows, rows[1:])]
    span = rows[-1]["t"] - rows[0]["t"] if n > 1 else 0.0
    summary = {"frames_wanted": want, "frames_grabbed": n, "frames_written": written[0], "write_errors": errors,
               "rate_per_s": round((n - 1) / span, 2) if span else None,
               "longest_gap_ms": round(1000 * max(gaps), 1) if gaps else None,
               "gaps_over_1.5_frames": sum(g > 1.5 / args.fps for g in gaps),
               "identical_to_previous": sum(r["same_as_before"] for r in rows),
               "not_in_front": sum(not r["in_front"] for r in rows),
               "peak_frames_waiting": peak[0], "disk_finish_after_grab_s": round(t_disk - t_end, 2),
               "stopped": stopped}
    info["summary"] = summary
    info["after"] = target.facts()
    (out / "info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    if stopped:
        print(f"STOPPED: {stopped}", flush=True)
    print(f"burst: wanted {want}, grabbed {n}, written {written[0]}, {summary['rate_per_s']}/s, longest gap "
          f"{summary['longest_gap_ms']} ms ({summary['gaps_over_1.5_frames']} over 1.5 frames), "
          f"{summary['identical_to_previous']} identical to the one before, peak {peak[0]} waiting, disk done "
          f"{summary['disk_finish_after_grab_s']} s after the last grab -> {out}", flush=True)
    return 0 if not stopped and not errors else 1


def main(argv=None):
    sys.stdout.reconfigure(errors="replace")       # window titles carry any character; the console is cp1252
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="mode", required=True)
    for name in ("one", "burst"):
        s = sub.add_parser(name)
        s.add_argument("--label", required=True)
        s.add_argument("--delay", type=float, default=8.0)
        s.add_argument("--wait", type=float, default=0.0, help="give up waiting for the front after S s (0: never)")
        s.add_argument("--title", default="MapleStory")
        s.add_argument("--region", help="test: x,y,w,h on the screen instead of a window")
        s.add_argument("--no-focus", action="store_true", help="test: do not wait for the window to be in front")
        s.add_argument("--force", action="store_true")
        if name == "one":
            s.add_argument("--count", type=int, default=1)
            s.add_argument("--every", type=float, default=5.0)
        else:
            s.add_argument("--seconds", type=float, default=20.0)
            s.add_argument("--fps", type=int, default=30)
            s.add_argument("--writers", type=int, default=4)
            s.add_argument("--ram-mb", type=int, default=1500)
    args = p.parse_args(argv)
    if any(c in args.label for c in '\\/:*?"<>|') or args.label in (".", ".."):
        sys.exit("--label: a plain folder name")
    return run_one(args) if args.mode == "one" else run_burst(args)


if __name__ == "__main__":
    sys.exit(main())
