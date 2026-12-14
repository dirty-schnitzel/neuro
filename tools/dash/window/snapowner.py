"""Question 4: the owner (plays the dashboard / bot process). At start it restores a left-over state file first; then
saves the window's state, snaps it (move + topmost + DWMWCP_DONOTROUND, as local mode would), starts the guard
(snapguard.py, python.exe with CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP, + CREATE_BREAKAWAY_FROM_JOB when the job
allows it) and then ends as --mode says: normal (sys.exit(0)), raise (an uncaught exception), kill (waits to be
killed), clean (restores itself and deletes the file, then exits), restore_only (only the left-over check).

    python snapowner.py --hwnd H --state FILE --log FILE --to X Y [--mode normal|raise|kill|clean|restore_only]
"""
import ctypes
import json
import os
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

import snapguard as G

HERE = Path(__file__).resolve().parent


def main():
    a = sys.argv
    h = int(a[a.index("--hwnd") + 1])
    path = a[a.index("--state") + 1]
    logp = a[a.index("--log") + 1]
    mode = a[a.index("--mode") + 1] if "--mode" in a else "normal"
    lf = open(logp, "a", encoding="utf-8")

    def log(**kw):
        kw["t"] = time.perf_counter()
        kw["owner_pid"] = os.getpid()
        lf.write(json.dumps(kw) + "\n")
        lf.flush()

    if os.path.exists(path):
        done, detail = G.restore_state(path)
        log(ev="leftover_restored", ok=done, detail=detail)
    if mode == "restore_only":
        return
    tx, ty = int(a[a.index("--to") + 1]), int(a[a.index("--to") + 2])
    st = G.save_state(h, path)
    r = st["rect"]
    ok = G.u.SetWindowPos(h, wintypes.HWND(-1), tx, ty, r[2] - r[0], r[3] - r[1], 0x0010)
    v = ctypes.c_int(1)
    G.dwm.DwmSetWindowAttribute(h, 33, ctypes.byref(v), 4)
    log(ev="snapped", ok=bool(ok), state=G.read_state(h))
    flags = 0x08000000 | 0x00000200                    # CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP
    cmd = [sys.executable, str(HERE / "snapguard.py"), "--owner-pid", str(os.getpid()), "--hwnd", str(h),
           "--state", path, "--log", logp]
    try:
        gp = subprocess.Popen(cmd, creationflags=flags | 0x01000000, close_fds=True)   # + BREAKAWAY_FROM_JOB
        breakaway = True
    except OSError as e:
        gp = subprocess.Popen(cmd, creationflags=flags, close_fds=True)
        breakaway = f"refused: {e}"
    log(ev="guard_started", guard_pid=gp.pid, breakaway=breakaway)
    # wait for the guard to be ready (its first line in the log)
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < 5:
        with open(logp, encoding="utf-8") as f:
            if any('"ready"' in ln and f'"guard_pid": {gp.pid}' in ln for ln in f):
                break
        time.sleep(0.01)
    log(ev="guard_ready", after_s=round(time.perf_counter() - t0, 3))
    if mode == "clean":
        done, detail = G.restore_state(path)
        log(ev="exit_clean", ok=done)
        return
    if mode == "kill":
        log(ev="waiting_to_be_killed")
        time.sleep(60)
        return
    log(ev="exit_" + mode)
    lf.close()
    if mode == "raise":
        raise RuntimeError("the owner fails")
    sys.exit(0)


if __name__ == "__main__":
    main()
