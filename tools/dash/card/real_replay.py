"""PLAN-dashboard card-first: the dashboard's cost with BUSY widgets (no card), by CPU cycles beside process_time - step 2's
G2.3 measured again: tools/dash/replay.py plays step 1's hunt (runs/v2/dash_g1/20261218_182251_1, --picture-hz 58) into
the REAL `python -m neuro dash --mode local|card --screen 1 --measure` (unchanged), on their own block names.

    python tools/dash/card/real_replay.py local|card [--seconds 180]

From outside, every 0.5 s: the dashboard's process (the venv launcher's child, the real interpreter) - its cycles
(QueryProcessCycleTime) and its user + kernel time (GetProcessTimes, what process_time reads), over the replay's
window (5 s after its start to 3 s before the dashboard's end); paths_common.cycle_hz() for the cycles' rate.
Output: F:\\...\\card-first\\real\\replay\\<mode>.json (+ <mode>_measure.json: the app's own --measure).
"""
from __future__ import annotations

import argparse
import ctypes
import json
import subprocess
import sys
import time
import uuid
from ctypes import wintypes as w
from pathlib import Path

import paths_common as C  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\dashboard-plan\card-first\real\replay")
RUN = C.ROOT / "runs" / "v2" / "dash_g1" / "20261218_182251_1"
PY = sys.executable
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.OpenProcess.restype = w.HANDLE
k32.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
k32.QueryProcessCycleTime.argtypes = [w.HANDLE, ctypes.POINTER(ctypes.c_uint64)]
k32.GetProcessTimes.argtypes = [w.HANDLE] + [ctypes.POINTER(w.FILETIME)] * 4


class PE(ctypes.Structure):
    _fields_ = [("dwSize", w.DWORD), ("cntUsage", w.DWORD), ("pid", w.DWORD), ("heap", ctypes.c_size_t),
                ("mod", w.DWORD), ("threads", w.DWORD), ("ppid", w.DWORD), ("pri", ctypes.c_long), ("flags", w.DWORD),
                ("exe", ctypes.c_char * 260)]


def children(pid: int) -> list:
    k32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
    snap = k32.CreateToolhelp32Snapshot(2, 0)
    out = []
    try:
        e = PE()
        e.dwSize = ctypes.sizeof(e)
        ok = k32.Process32First(ctypes.c_void_p(snap), ctypes.byref(e))
        while ok:
            if e.ppid == pid:
                out.append(e.pid)
            ok = k32.Process32Next(ctypes.c_void_p(snap), ctypes.byref(e))
    finally:
        k32.CloseHandle(ctypes.c_void_p(snap))
    return out


def child_of(pid: int, wait_s: float = 10.0) -> int:
    """The process whose parent is `pid` (the venv's python.exe is a launcher), else pid itself."""
    end = time.perf_counter() + wait_s
    while time.perf_counter() < end:
        kids = children(pid)
        if kids:
            return kids[0]
        time.sleep(0.1)
    return pid


def sample(h):
    c = ctypes.c_uint64()
    k32.QueryProcessCycleTime(h, ctypes.byref(c))
    ft = [w.FILETIME() for _ in range(4)]
    k32.GetProcessTimes(h, *[ctypes.byref(f) for f in ft])
    t = sum(((f.dwHighDateTime << 32) | f.dwLowDateTime) for f in ft[2:]) / 1e7
    return time.perf_counter(), c.value, t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("local", "card"))
    ap.add_argument("--seconds", type=float, default=180)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    hz = C.cycle_hz()
    prefix = f"neuro.cardfirst.{uuid.uuid4().hex[:8]}"
    meas = OUT / f"{a.mode}_measure.json"
    ds = subprocess.Popen([PY, "-m", "neuro", "dash", "--mode", a.mode, "--prefix", prefix, "--screen", "1", "--measure",
                           str(meas), "--seconds", str(a.seconds + 8)], cwd=str(C.ROOT), stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True)
    real = child_of(ds.pid)
    h = k32.OpenProcess(0x1000, False, real)                     # PROCESS_QUERY_LIMITED_INFORMATION
    time.sleep(3)
    rp = subprocess.Popen([PY, str(C.ROOT / "tools" / "dash" / "replay.py"), str(RUN), "--prefix", prefix,
                           "--seconds", str(a.seconds + 5), "--picture-hz", "58"], cwd=str(C.ROOT),
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    t_rp = time.perf_counter()
    rows = []
    while ds.poll() is None:
        rows.append(sample(h))
        time.sleep(0.5)
    out_d = ds.communicate()[0]
    try:
        out_r = rp.communicate(timeout=60)[0]
    except subprocess.TimeoutExpired:
        rp.kill()
        out_r = rp.communicate()[0]
    lo, hi = t_rp + 5, rows[-1][0] - 3
    r = [x for x in rows if lo <= x[0] <= hi]
    wall = r[-1][0] - r[0][0]
    res = {"mode": a.mode, "picture_hz": 58, "seconds": a.seconds, "cycle_hz": hz, "launcher_pid": ds.pid, "dash_pid": real,
           "window_s": round(wall, 1), "n_samples": len(r),
           "cycles_pct": round(100 * (r[-1][1] - r[0][1]) / hz / wall, 2),
           "process_times_pct": round(100 * (r[-1][2] - r[0][2]) / wall, 2),
           "measure": json.loads(meas.read_text(encoding="utf-8")) if meas.exists() else None,
           "dash_stdout": out_d[-1500:], "replay_stdout": out_r[-1500:]}
    (OUT / f"{a.mode}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k not in ("dash_stdout",)}, indent=1))


if __name__ == "__main__":
    main()
