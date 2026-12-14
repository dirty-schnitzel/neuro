"""Question 4, integrity levels: what a MEDIUM-integrity process may do to a HIGH-integrity window and process
(the real game runs High). This process (High) starts a stand-in (High, small, DISPLAY2's left) and a probe at Medium
(its own token duplicated with the integrity label lowered to S-1-16-8192: no UAC prompt). The probe tries:
GetWindowRect, SetWindowPos (move 10 px), SetWindowLongPtr(GWL_EXSTYLE, same value), DwmSetWindowAttribute(corner),
OpenProcess(SYNCHRONIZE) on the High stand-in's process, SetForegroundWindow is NOT tried. The reverse (High probe
on a Medium window) as a control.

    uivenv\\Scripts\\python.exe q4_uipi.py
Output: out\\q4_uipi.json
"""
import ctypes
import json
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
PY = sys.executable

PROBE = r'''
import ctypes, json, sys
from ctypes import wintypes
u = ctypes.WinDLL("user32", use_last_error=True); k = ctypes.WinDLL("kernel32", use_last_error=True)
d = ctypes.WinDLL("dwmapi")
u.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT]
u.GetWindowLongPtrW.restype = ctypes.c_ssize_t; u.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
u.SetWindowLongPtrW.restype = ctypes.c_ssize_t; u.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
k.OpenProcess.restype = wintypes.HANDLE
h = int(sys.argv[1]); pid = int(sys.argv[2]); out = sys.argv[3]
r = {}
def rect():
    rr = wintypes.RECT(); u.GetWindowRect(h, ctypes.byref(rr)); return [rr.left, rr.top, rr.right, rr.bottom]
r["rect_before"] = rect()
ok = u.SetWindowPos(h, None, r["rect_before"][0] + 10, r["rect_before"][1], 0, 0, 0x0001 | 0x0004 | 0x0010)
r["setwindowpos"] = [bool(ok), ctypes.get_last_error()]
r["rect_after_move"] = rect()
ex = u.GetWindowLongPtrW(h, -20)
ctypes.set_last_error(0)
prev = u.SetWindowLongPtrW(h, -20, ex)
r["setwindowlong_exstyle_same"] = [prev, ctypes.get_last_error()]
v = ctypes.c_int(1)
r["dwm_corner_hr"] = hex(d.DwmSetWindowAttribute(h, 33, ctypes.byref(v), 4) & 0xFFFFFFFF)
hp = k.OpenProcess(0x00100000, False, pid)
r["openprocess_synchronize"] = [bool(hp), ctypes.get_last_error()]
hp2 = k.OpenProcess(0x00100000 | 0x1000, False, pid)
r["openprocess_sync_querylimited"] = [bool(hp2), ctypes.get_last_error()]
il = ctypes.c_void_p()
json.dump(r, open(out, "w", encoding="utf-8"))
'''

adv = ctypes.WinDLL("advapi32", use_last_error=True)
k32 = ctypes.WinDLL("kernel32", use_last_error=True)


class SID_AND_ATTRIBUTES(ctypes.Structure):
    _fields_ = [("Sid", ctypes.c_void_p), ("Attributes", wintypes.DWORD)]


class STARTUPINFOW(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("lpReserved", wintypes.LPWSTR), ("lpDesktop", wintypes.LPWSTR),
                ("lpTitle", wintypes.LPWSTR), ("dwX", wintypes.DWORD), ("dwY", wintypes.DWORD),
                ("dwXSize", wintypes.DWORD), ("dwYSize", wintypes.DWORD), ("dwXCountChars", wintypes.DWORD),
                ("dwYCountChars", wintypes.DWORD), ("dwFillAttribute", wintypes.DWORD), ("dwFlags", wintypes.DWORD),
                ("wShowWindow", wintypes.WORD), ("cbReserved2", wintypes.WORD), ("lpReserved2", ctypes.c_void_p),
                ("hStdInput", wintypes.HANDLE), ("hStdOutput", wintypes.HANDLE), ("hStdError", wintypes.HANDLE)]


class PROCESS_INFORMATION(ctypes.Structure):
    _fields_ = [("hProcess", wintypes.HANDLE), ("hThread", wintypes.HANDLE), ("dwProcessId", wintypes.DWORD),
                ("dwThreadId", wintypes.DWORD)]


adv.OpenProcessToken.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE)]
adv.DuplicateTokenEx.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
                                 ctypes.POINTER(wintypes.HANDLE)]
adv.SetTokenInformation.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
adv.CreateProcessAsUserW.argtypes = [wintypes.HANDLE, wintypes.LPCWSTR, wintypes.LPWSTR, ctypes.c_void_p,
                                     ctypes.c_void_p, wintypes.BOOL, wintypes.DWORD, ctypes.c_void_p,
                                     wintypes.LPCWSTR, ctypes.c_void_p, ctypes.c_void_p]
adv.CreateProcessWithTokenW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPWSTR,
                                        wintypes.DWORD, ctypes.c_void_p, wintypes.LPCWSTR, ctypes.c_void_p,
                                        ctypes.c_void_p]
k32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]


def run_medium(cmdline):
    tok = wintypes.HANDLE()
    k32.GetCurrentProcess.restype = wintypes.HANDLE
    if not adv.OpenProcessToken(k32.GetCurrentProcess(), 0x0002 | 0x0008 | 0x0080 | 0x0001, ctypes.byref(tok)):
        return {"error": "OpenProcessToken", "err": ctypes.get_last_error()}
    dup = wintypes.HANDLE()
    if not adv.DuplicateTokenEx(tok, 0x02000000, None, 2, 1, ctypes.byref(dup)):
        return {"error": "DuplicateTokenEx", "err": ctypes.get_last_error()}
    sid = ctypes.c_void_p()
    adv.ConvertStringSidToSidW("S-1-16-8192", ctypes.byref(sid))
    tml = SID_AND_ATTRIBUTES(sid, 0x20)
    if not adv.SetTokenInformation(dup, 25, ctypes.byref(tml), ctypes.sizeof(tml) + 64):
        return {"error": "SetTokenInformation", "err": ctypes.get_last_error()}
    si = STARTUPINFOW()
    si.cb = ctypes.sizeof(si)
    pi = PROCESS_INFORMATION()
    buf = ctypes.create_unicode_buffer(cmdline)
    ok = adv.CreateProcessAsUserW(dup, None, buf, None, None, False, 0x08000000, None, str(HERE), ctypes.byref(si),
                                  ctypes.byref(pi))
    how = "CreateProcessAsUserW"
    if not ok:
        e1 = ctypes.get_last_error()
        ok = adv.CreateProcessWithTokenW(dup, 0, None, buf, 0x08000000, None, str(HERE), ctypes.byref(si),
                                         ctypes.byref(pi))
        how = f"CreateProcessWithTokenW (AsUser failed {e1})"
        if not ok:
            return {"error": how, "err": ctypes.get_last_error()}
    k32.WaitForSingleObject(pi.hProcess, 20000)
    return {"how": how, "pid": pi.dwProcessId}


def main():
    hf = OUT / "q4_uipi.hwnd"
    if hf.exists():
        hf.unlink()
    sp = subprocess.Popen([PY, str(HERE / "standin.py"), "--hwnd-file", str(hf), "--x", "-1900", "--y", "1050",
                           "--cw", "300", "--ch", "200", "--title", "dash q4 uipi", "--seconds", "60", "--nofg",
                           "--round"])
    for _ in range(200):
        if hf.exists() and hf.read_text(encoding="utf-8").strip():
            break
        time.sleep(0.02)
    h = int(hf.read_text(encoding="utf-8"))
    probe = OUT / "q4_uipi_probe.py"
    probe.write_text(PROBE, encoding="utf-8")
    res = {}
    try:
        o1 = OUT / "q4_uipi_medium_on_high.json"
        if o1.exists():
            o1.unlink()
        res["launch_medium"] = run_medium(f'"{PY}" "{probe}" {h} {sp.pid} "{o1}"')
        res["medium_probe_on_high_window"] = json.loads(o1.read_text(encoding="utf-8")) if o1.exists() else None
        o2 = OUT / "q4_uipi_high_on_high.json"
        subprocess.run([PY, str(probe), str(h), str(sp.pid), str(o2)], timeout=20)
        res["high_probe_on_high_window_control"] = json.loads(o2.read_text(encoding="utf-8"))
    finally:
        sp.terminate()
    (OUT / "q4_uipi.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
