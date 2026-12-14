"""Can a process square the corners (DWMWA_WINDOW_CORNER_PREFERENCE) of ANOTHER process's window? A child process
makes a captioned window titled 'dash corner child'; this process looks it up and calls DwmSetWindowAttribute on it.
Then it tries SetWindowPos on it (cross-process move) and reads back. Only our own child's window is touched."""
import ctypes
import json
import subprocess
import sys
import time
from ctypes import wintypes

CHILD = r'''
import ctypes, time
from ctypes import wintypes
u = ctypes.WinDLL("user32")
u.CreateWindowExW.restype = wintypes.HWND
u.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD, ctypes.c_int,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID]
h = u.CreateWindowExW(0, "STATIC", "dash corner child", 0x00CF0000 | 0x10000000, 300, 300, 500, 300, None, None, None, None)
msg = wintypes.MSG()
end = time.time() + 8
while time.time() < end:
    while u.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
        u.TranslateMessage(ctypes.byref(msg)); u.DispatchMessageW(ctypes.byref(msg))
    time.sleep(0.01)
'''


def main():
    u = ctypes.WinDLL("user32")
    d = ctypes.WinDLL("dwmapi")
    u.FindWindowW.restype = wintypes.HWND
    p = subprocess.Popen([sys.executable, "-c", CHILD])
    h = None
    for _ in range(100):
        h = u.FindWindowW(None, "dash corner child")
        if h:
            break
        time.sleep(0.05)
    res = {"found": bool(h)}
    v = ctypes.c_int(1)
    hr = d.DwmSetWindowAttribute(h, 33, ctypes.byref(v), 4)
    res["set_corner_hresult"] = hex(hr & 0xFFFFFFFF)
    got = ctypes.c_int(-1)
    hr2 = d.DwmGetWindowAttribute(h, 33, ctypes.byref(got), 4)
    res["get_corner"] = [hex(hr2 & 0xFFFFFFFF), got.value]
    ok = u.SetWindowPos(h, None, 400, 350, 0, 0, 0x0001 | 0x0004 | 0x0010)
    time.sleep(0.3)
    r = wintypes.RECT()
    u.GetWindowRect(h, ctypes.byref(r))
    res["cross_process_setwindowpos"] = [bool(ok), [r.left, r.top]]
    p.wait()
    print(json.dumps(res))


if __name__ == "__main__":
    main()
