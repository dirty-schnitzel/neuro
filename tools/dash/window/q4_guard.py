"""Question 4: snap back when things die. A small stand-in (standin.py, its own process, 300x200 client at
(-1900, 1050) on DISPLAY2's left, away from everything else) plays the game. snapowner.py snaps it to (-1908, 269)
(topmost + square corners) and starts snapguard.py; then the owner exits normally / raises / is killed with
taskkill /F (5 each), or TerminateProcess'd from here (5, the guard's own latency without taskkill's start-up). The stand-in's
corners are the Windows default (0) so the corner restore is a real change. Measured: the window restored exactly (rect, style, exstyle, topmost, corner), the times
owner end -> guard woke -> restored (perf_counter, QPC), the guard process gone. Then: guard AND owner killed ->
the next start restores the left-over file (3); the stand-in closed (WM_CLOSE) -> the guard ends (3); a console
window shown by the guard (visible top-level windows new during the run), with the owner under python.exe and
pythonw.exe.

    uivenv\\Scripts\\python.exe q4_guard.py
Output: out\\q4_guard.json
"""
import ctypes
import json
import os
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

import psutil

import snapguard as G

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
PY = sys.executable
PYW = str(Path(PY).with_name("pythonw.exe"))
u = G.u
ENUM = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)


def visible_windows():
    out = {}

    def cb(h, lp):
        if u.IsWindowVisible(h):
            v = ctypes.c_int(0)
            G.dwm.DwmGetWindowAttribute(h, 14, ctypes.byref(v), 4)
            if not v.value:
                out[h] = (G._pid(h), G._cls(h))
        return True
    u.EnumWindows(ENUM(cb), 0)
    return out


def start_standin(tag):
    hf = OUT / f"q4_{tag}.hwnd"
    if hf.exists():
        hf.unlink()
    p = subprocess.Popen([PY, str(HERE / "standin.py"), "--hwnd-file", str(hf), "--x", "-1900", "--y", "1050",
                          "--cw", "300", "--ch", "200", "--title", "dash q4 stand-in", "--seconds", "300", "--nofg", "--round"])
    for _ in range(200):
        if hf.exists() and hf.read_text(encoding="utf-8").strip():
            break
        time.sleep(0.02)
    time.sleep(0.3)
    return p, int(hf.read_text(encoding="utf-8"))


def read_log(p):
    if not p.exists():
        return []
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def run_case(h, orig, mode, i, owner_exe=PY, kill_guard=False):
    state = str(OUT / f"q4_state_{mode}_{i}.json")
    logp = OUT / f"q4_log_{mode}_{i}.jsonl"
    for p in (Path(state), logp):
        if p.exists():
            p.unlink()
    before = visible_windows()
    om = "kill" if mode in ("kill", "kill_both", "close_window", "terminate") else mode
    op = subprocess.Popen([owner_exe, str(HERE / "snapowner.py"), "--hwnd", str(h), "--state", state,
                           "--log", str(logp), "--to", "-1908", "269", "--mode", om],
                          stderr=subprocess.PIPE, stdout=subprocess.DEVNULL)
    t0 = time.perf_counter()
    gpid = None
    while time.perf_counter() - t0 < 10:
        ev = read_log(logp)
        g = [e for e in ev if e.get("ev") == "guard_started"]
        if g and any(e.get("ev") == "ready" for e in ev):
            gpid = g[0]["guard_pid"]
            break
        time.sleep(0.01)
    snapped = G.read_state(h)
    new_windows = [(hh, v) for hh, v in visible_windows().items() if hh not in before]
    rec = {"mode": mode, "i": i, "owner_exe": Path(owner_exe).name, "snapped": snapped["rect"],
           "snapped_topmost": snapped["topmost"], "snapped_corner": snapped["corner"], "guard_pid": gpid,
           "new_visible_windows_while_starting": new_windows}
    t_end = None
    if mode in ("kill", "kill_both"):
        if mode == "kill_both":
            subprocess.run(["taskkill", "/F", "/PID", str(gpid)], capture_output=True)
            time.sleep(0.3)
        t_end = time.perf_counter()
        r = subprocess.run(["taskkill", "/F", "/PID", str(op.pid)], capture_output=True, text=True)
        rec["taskkill_rc"] = r.returncode
    elif mode == "terminate":                         # TerminateProcess directly (= taskkill /F without its start-up)
        t_end = time.perf_counter()
        op.kill()
    elif mode == "close_window":
        u.PostMessageW(h, 0x0010, 0, 0)               # WM_CLOSE to the stand-in
        t_end = time.perf_counter()
    try:
        op.wait(10)
    except subprocess.TimeoutExpired:
        op.kill()
    rec["owner_rc"] = op.returncode
    if mode == "raise":
        rec["owner_stderr_tail"] = op.stderr.read().decode("utf-8", "replace")[-120:]
    # watch the window until it is back (or 3 s)
    t_back = None
    while time.perf_counter() - (t_end or t0) < 3 and mode not in ("kill_both", "close_window") and t_end:
        s = G.read_state(h)
        if s["rect"] == orig["rect"] and s["topmost"] == orig["topmost"]:
            t_back = time.perf_counter()
            break
        time.sleep(0.001)
    time.sleep(0.3)
    ev = read_log(logp)
    if t_end is None:
        ex = [e for e in ev if str(e.get("ev", "")).startswith("exit_")]
        t_end = ex[-1]["t"] if ex else None
    woke = [e for e in ev if e.get("ev") == "woke"]
    rest = [e for e in ev if e.get("ev") == "restored"]
    rec["guard_reason"] = woke[0]["reason"] if woke else None
    if woke and t_end:
        rec["ms_end_to_guard_woke"] = round((woke[0]["t"] - t_end) * 1000, 2)
    if rest and t_end:
        rec["ms_end_to_restored"] = round((rest[0]["t"] - t_end) * 1000, 2)
        rec["guard_restore_ok"] = rest[0]["ok"]
    if t_back and t_end:
        rec["ms_end_to_seen_back"] = round((t_back - t_end) * 1000, 2)
    if u.IsWindow(h):
        now = G.read_state(h)
        rec["exact"] = {x: now[x] == orig[x] for x in ("rect", "style", "exstyle", "topmost", "corner")}
    t1 = time.perf_counter()
    while gpid and psutil.pid_exists(gpid) and time.perf_counter() - t1 < 3:
        time.sleep(0.01)
    rec["guard_alive_after"] = bool(gpid and psutil.pid_exists(gpid))
    rec["state_file_left"] = os.path.exists(state)
    rec["log_events"] = [e.get("ev") for e in ev]
    return rec, state, logp


def main():
    OUT.mkdir(exist_ok=True)
    sp, h = start_standin("main")
    orig = G.read_state(h)
    res = {"original": orig, "cases": []}
    try:
        for mode in ("normal", "raise", "kill", "terminate"):
            for i in range(5):
                rec, _, _ = run_case(h, orig, mode, i)
                res["cases"].append(rec)
                print(json.dumps({k: rec.get(k) for k in ("mode", "i", "exact", "ms_end_to_guard_woke",
                                                           "ms_end_to_restored", "guard_alive_after")}), flush=True)
        for i in range(2):
            rec, _, _ = run_case(h, orig, "clean", i)
            res["cases"].append(rec)
        for i in range(2):
            rec, _, _ = run_case(h, orig, "normal", 10 + i, owner_exe=PYW)
            res["cases"].append(rec)
        # guard killed too: the window stays snapped; the next start restores the left-over file
        for i in range(3):
            rec, state, logp = run_case(h, orig, "kill_both", i)
            rec["after_both_killed"] = G.read_state(h)["rect"]
            rec["left_over_file"] = os.path.exists(state)
            t = time.perf_counter()
            subprocess.run([PY, str(HERE / "snapowner.py"), "--hwnd", str(h), "--state", state, "--log", str(logp),
                            "--mode", "restore_only"], timeout=20)
            rec["next_start_ms"] = round((time.perf_counter() - t) * 1000, 1)
            lo = [e for e in read_log(logp) if e.get("ev") == "leftover_restored"]
            rec["leftover_restored_ok"] = lo[0]["ok"] if lo else None
            now = G.read_state(h)
            rec["exact_after_next_start"] = {x: now[x] == orig[x] for x in ("rect", "style", "exstyle", "topmost",
                                                                              "corner")}
            res["cases"].append(rec)
            print(json.dumps({k: rec.get(k) for k in ("mode", "i", "after_both_killed", "leftover_restored_ok",
                                                       "exact_after_next_start")}), flush=True)
    finally:
        sp.terminate()
    # the window closed under a running guard
    for i in range(3):
        sp2, h2 = start_standin(f"close{i}")
        o2 = G.read_state(h2)
        rec, state, logp = run_case(h2, o2, "close_window", i)
        rec["state_file_left"] = os.path.exists(state)
        res["cases"].append(rec)
        print(json.dumps({k: rec.get(k) for k in ("mode", "i", "guard_reason", "ms_end_to_guard_woke",
                                                   "guard_alive_after", "state_file_left")}), flush=True)
        try:
            sp2.wait(3)
        except subprocess.TimeoutExpired:
            sp2.kill()
    (OUT / "q4_guard.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
