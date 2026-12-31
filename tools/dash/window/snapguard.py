"""Question 4: the guard process (stdlib + ctypes only, nothing else imported) that puts a snapped window back when
its owner ends in any way. Also the save / restore functions the owner uses (`save_state`, `restore_state`).

    python snapguard.py --owner-pid PID --hwnd HWND --state FILE --log FILE

The guard opens the owner's process (SYNCHRONIZE) and the window's process, then waits on both (200 ms slices,
checking IsWindow between). Owner ended -> if the state file still exists, the window is restored from it (style,
exstyle, rect, topmost band, DWM corner preference), the file deleted. The window's process ended or the window gone
-> the file deleted, nothing restored. The state file names the window's pid and class, so a reused HWND is never
touched. Every step is logged as JSON lines with perf_counter (QPC: comparable across processes).
"""
import ctypes
import json
import os
import sys
import time
from ctypes import wintypes

u = ctypes.WinDLL("user32", use_last_error=True)
k = ctypes.WinDLL("kernel32", use_last_error=True)
dwm = ctypes.WinDLL("dwmapi")
u.GetWindowLongPtrW.restype = ctypes.c_ssize_t
u.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
u.SetWindowLongPtrW.restype = ctypes.c_ssize_t
u.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
u.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                           wintypes.UINT]
k.OpenProcess.restype = wintypes.HANDLE
k.WaitForMultipleObjects.argtypes = [wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE), wintypes.BOOL, wintypes.DWORD]
u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
SYNCHRONIZE, QUERY_LIMITED = 0x00100000, 0x1000


def _rect(h):
    r = wintypes.RECT()
    u.GetWindowRect(h, ctypes.byref(r))
    return [r.left, r.top, r.right, r.bottom]


def _pid(h):
    p = wintypes.DWORD()
    u.GetWindowThreadProcessId(h, ctypes.byref(p))
    return p.value


def _cls(h):
    b = ctypes.create_unicode_buffer(128)
    u.GetClassNameW(h, b, 128)
    return b.value


def read_state(h):
    v = ctypes.c_int(-1)
    hr = dwm.DwmGetWindowAttribute(h, 33, ctypes.byref(v), 4)
    ex = u.GetWindowLongPtrW(h, -20) & 0xFFFFFFFF
    return {"hwnd": h, "pid": _pid(h), "class": _cls(h), "rect": _rect(h),
            "style": u.GetWindowLongPtrW(h, -16) & 0xFFFFFFFF, "exstyle": ex, "topmost": bool(ex & 8),
            "corner": v.value if hr == 0 else 0}


def save_state(h, path):
    st = read_state(h)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f)
    os.replace(tmp, path)
    return st


def restore_state(path, log=None):
    """Put the window back as the file says; delete the file. Returns (done, detail)."""
    with open(path, encoding="utf-8") as f:
        st = json.load(f)
    h = st["hwnd"]
    if not u.IsWindow(h) or _pid(h) != st["pid"] or _cls(h) != st["class"]:
        os.remove(path)
        return False, "window gone or reused"
    errs = {}
    now = read_state(h)
    if now["style"] != st["style"]:
        ctypes.set_last_error(0)
        u.SetWindowLongPtrW(h, -16, st["style"])
        errs["style"] = ctypes.get_last_error()
    if (now["exstyle"] & ~8) != (st["exstyle"] & ~8):
        ctypes.set_last_error(0)
        u.SetWindowLongPtrW(h, -20, (st["exstyle"] & ~8) | (now["exstyle"] & 8))
        errs["exstyle"] = ctypes.get_last_error()
    r = st["rect"]
    ins = wintypes.HWND(-1) if st["topmost"] else wintypes.HWND(-2)
    ok = u.SetWindowPos(h, ins, r[0], r[1], r[2] - r[0], r[3] - r[1], 0x0010 | 0x0020)   # NOACTIVATE|FRAMECHANGED
    errs["setwindowpos"] = 0 if ok else ctypes.get_last_error()
    v = ctypes.c_int(st["corner"])
    errs["corner_hr"] = dwm.DwmSetWindowAttribute(h, 33, ctypes.byref(v), 4) & 0xFFFFFFFF
    after = read_state(h)
    same = all(after[x] == st[x] for x in ("rect", "style", "exstyle", "topmost", "corner"))
    if same:
        os.remove(path)
    return same, {"errors": errs, "after": after, "want": st}


def main():
    a = sys.argv
    owner = int(a[a.index("--owner-pid") + 1])
    h = int(a[a.index("--hwnd") + 1])
    path = a[a.index("--state") + 1]
    logp = a[a.index("--log") + 1]
    lf = open(logp, "a", encoding="utf-8")

    def log(**kw):
        kw["t"] = time.perf_counter()
        kw["guard_pid"] = os.getpid()
        lf.write(json.dumps(kw) + "\n")
        lf.flush()

    ho = k.OpenProcess(SYNCHRONIZE | QUERY_LIMITED, False, owner)
    hg = k.OpenProcess(SYNCHRONIZE | QUERY_LIMITED, False, _pid(h))
    log(ev="ready", owner_handle=bool(ho), game_handle=bool(hg), err=ctypes.get_last_error())
    if not ho:                                       # the owner is gone already
        reason = "owner_gone_at_start"
    else:
        hs = (wintypes.HANDLE * 2)(ho, hg) if hg else (wintypes.HANDLE * 1)(ho)
        reason = None
        while reason is None:
            r = k.WaitForMultipleObjects(len(hs), hs, False, 200)
            if r == 0:
                reason = "owner_ended"
            elif r == 1:
                reason = "window_process_ended"
            elif not u.IsWindow(h):
                reason = "window_gone"
            elif not os.path.exists(path):
                reason = "state_file_removed"       # the owner restored and cleaned up itself
    log(ev="woke", reason=reason)
    if reason in ("owner_ended", "owner_gone_at_start") and os.path.exists(path):
        done, detail = restore_state(path)
        log(ev="restored", ok=done, detail=detail)
    elif os.path.exists(path) and reason in ("window_process_ended", "window_gone"):
        os.remove(path)
        log(ev="state_dropped")
    log(ev="exit")


if __name__ == "__main__":
    main()
