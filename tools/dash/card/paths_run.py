"""PLAN-dashboard card-first, the picture's paths into the dashboard's hole, measured end to end on the FHD monitor with
a synthetic 60-a-second card (the card is never opened).

    python tools/dash/card/paths_run.py RUN [--seconds 200] [--no-meter] [--clicks] [--tag T]
    python tools/dash/card/paths_run.py summary            every RUN's JSON in OUT -> OUT/summary.json + a table

RUN (owner = paths_owner.py, dashboard = paths_dash.py, both started and ended here):
  base        the owner's source + Reader alone (its CPU without a path)
  dash_local  base + the dashboard in local mode (the dashboard's CPU without a picture)
  p0          today's window: borderless 1920x1080 over the whole FHD monitor, view.Flip with tearing
  p1_60 p1_30 the dashboard as built (card mode; BGR block), every frame / every 2nd frame published; p1_60_1t:
              p1_60 with cv2.setNumThreads(1) in the owner (cv2's own pool spins between calls)
  p2a p2b     the raw cut in a block, the dashboard draws it with D3D in a native child: a = in its 60/s poll,
              b = woken by the owner's named event; p2b_notear: b without DXGI's tearing flag
  p3a p3b     the owner's own 1366x768 window in the hole: a = beside the dashboard in local mode, b = topmost over
              the dashboard in card mode; p3c_a / p3c_b = a / b + the topmost click-through overlay of 20 boxes
THE METER (paths_common.Meter): desktop duplication of the FHD monitor; each desktop update's LastPresentTime (when
DWM composed the desktop holding a change, QPC = perf_counter's clock) and the frame number drawn as squares in two
rows of the cut (top and bottom), read where the hole shows them. A frame's delay = the first composed desktop that
shows its number (top row) less its arrival (the source's perf_counter at its due time). Not measured: the monitor's
scan-out and panel after the composition.
--clicks: at 30 %, 50 % and 70 % of the run a synthetic left click (SetCursorPos + SendInput): on the dashboard's log
widget in the L, on the hole's middle (the picture), on the L again; the cursor put back; the windows' z-order and the foreground window logged before and after.
Outputs: OUT/<RUN><tag>.json (+ owner_/dash_/measure_ files), OUT/<RUN><tag>.png (the whole FHD monitor, from the meter).
"""
from __future__ import annotations

import argparse
import ctypes
import json
import subprocess
import sys
import time
from ctypes import wintypes as w
from pathlib import Path

import numpy as np

sys.coinit_flags = 0                           # comtypes (the meter): free-threaded, before its first import
import paths_common as C  # noqa: E402

HERE = Path(__file__).resolve().parent
PY = sys.executable
SCREEN_Q = 1                                   # Qt's number of the FHD monitor
MON = (-1920, 261, 1920, 1080)                 # its desktop rectangle (x, y, w, h)
HOLE = (MON[0] + MON[2] - C.GW, MON[1])        # the hole's top-left on the desktop
LOG_AT = (MON[0] + 1700, MON[1] + 960)         # a point on the log widget (L, bottom right)
HOLE_AT = (HOLE[0] + 683, HOLE[1] + 384)       # the hole's middle (the picture; no code square there)
RUNS = {
    "base": (["base"], None),
    "dash_local": (["base"], ["--mode", "local"]),
    "p0": (["p0", "--x", str(MON[0]), "--y", str(MON[1])], None),
    "p1_60": (["p1"], ["--mode", "card"]),
    "p1_30": (["p1", "--every", "2"], ["--mode", "card"]),
    "p1_60_1t": (["p1", "--cv-threads", "1"], ["--mode", "card"]),
    "p2a": (["p2"], ["--mode", "card", "--p2", "poll"]),
    "p2b": (["p2"], ["--mode", "card", "--p2", "event"]),
    "p2b_notear": (["p2"], ["--mode", "card", "--p2", "event", "--notear"]),
    "p3a": (["p3", "--x", str(HOLE[0]), "--y", str(HOLE[1])], ["--mode", "local"]),
    "p3b": (["p3", "--topmost", "--x", str(HOLE[0]), "--y", str(HOLE[1])], ["--mode", "card"]),
    "p3c_a": (["p3", "--x", str(HOLE[0]), "--y", str(HOLE[1])], ["--mode", "local", "--overlay"]),
    "p3c_b": (["p3", "--topmost", "--x", str(HOLE[0]), "--y", str(HOLE[1])], ["--mode", "card", "--overlay"]),
}
u32 = ctypes.WinDLL("user32", use_last_error=True)
u32.GetWindowRect.argtypes = [w.HWND, ctypes.c_void_p]
u32.GetWindowTextW.argtypes = [w.HWND, ctypes.c_wchar_p, ctypes.c_int]
u32.GetWindowLongW.argtypes = [w.HWND, ctypes.c_int]
u32.IsWindowVisible.argtypes = [w.HWND]
u32.GetForegroundWindow.restype = w.HWND


# ------------------------------------------------------------------------------------------------- windows
def windows():
    """Visible top-level windows on the FHD monitor in z-order (top first): (hwnd, title, topmost)."""
    out = []
    proc = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)

    def each(h, _):
        if u32.IsWindowVisible(h):
            r = w.RECT()
            u32.GetWindowRect(h, ctypes.byref(r))
            if r.right > MON[0] and r.left < MON[0] + MON[2] and r.bottom > MON[1] and r.top < MON[1] + MON[3] \
                    and r.right - r.left > 100:
                b = ctypes.create_unicode_buffer(128)
                u32.GetWindowTextW(h, b, 128)
                ex = u32.GetWindowLongW(h, -20)
                out.append((int(h or 0), b.value, bool(ex & 8)))
        return True
    u32.EnumWindows(proc(each), 0)
    return out


def fg_title():
    h = u32.GetForegroundWindow()
    b = ctypes.create_unicode_buffer(128)
    u32.GetWindowTextW(h, b, 128)
    return b.value


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", ctypes.c_long), ("dy", ctypes.c_long), ("data", w.DWORD), ("flags", w.DWORD), ("time", w.DWORD),
                ("extra", ctypes.c_size_t)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", w.DWORD), ("mi", MOUSEINPUT)]


def click(x, y):
    pt = w.POINT()
    u32.GetCursorPos(ctypes.byref(pt))
    u32.SetCursorPos(x, y)
    time.sleep(0.02)
    ins = (INPUT * 2)(INPUT(0, MOUSEINPUT(0, 0, 0, 2, 0, 0)), INPUT(0, MOUSEINPUT(0, 0, 0, 4, 0, 0)))
    n = u32.SendInput(2, ins, ctypes.sizeof(INPUT))
    time.sleep(0.05)
    u32.SetCursorPos(pt.x, pt.y)
    return n


# ------------------------------------------------------------------------------------------------- analysis
def analyse(arrivals, rows, t_lo, t_hi):
    """arrivals [(i, t)], meter rows [(lp, got, top, bottom, acc)] -> per frame the first desktop showing it."""
    ai = np.array([a[0] for a in arrivals], int)
    at = np.array([a[1] for a in arrivals], float)
    first_top, first_bot = {}, {}
    bad, unread, tears, acc_over = 0, 0, 0, 0
    lags = []
    for lp, got, top, bot, acc in rows:
        lags.append(got - lp)
        acc_over += acc > 1
        if top is None or bot is None:
            unread += 1
        if top is not None and bot is not None and top != bot:
            tears += 1
        L = int(np.searchsorted(at, lp, "right")) - 1
        if L < 0:
            continue
        for code, first in ((top, first_top), (bot, first_bot)):
            if code is None:
                continue
            i = L - ((L - code) % C.NCODE)
            if i < 0:
                continue
            if lp - at[i] > 0.5:
                bad += 1
                continue
            first.setdefault(i, lp)
    sel = np.nonzero((at >= t_lo) & (at <= t_hi))[0]
    d = np.array([first_top[i] - at[i] for i in sel if i in first_top]) * 1000
    db = np.array([first_bot[i] - at[i] for i in sel if i in first_bot]) * 1000
    span = at[sel[-1]] - at[sel[0]] if len(sel) > 1 else 1
    seen = sum(i in first_top for i in sel)
    res = {"n_frames": int(len(sel)), "seen": int(seen), "passed_over": int(len(sel) - seen),
           "shown_per_s": round(seen / span, 2), "delay_top_ms": C.pct(d), "delay_bottom_ms": C.pct(db),
           "delay_p10_p90_ms": C.pct(d, (10, 90)),
           "desktop_updates": len(rows), "unreadable_updates": unread, "split_top_bottom": tears,
           "accumulated_gt1": acc_over, "older_than_0.5s": bad, "meter_got_minus_present_ms": C.pct(np.array(lags) * 1000)}
    # per minute (drift)
    mins = []
    t0 = at[sel[0]] if len(sel) else 0
    for k in range(int((t_hi - t_lo) // 60) + 1):
        s = [i for i in sel if t0 + 60 * k <= at[i] < t0 + 60 * (k + 1)]
        if len(s) < 600:
            continue
        dd = np.array([first_top[i] - at[i] for i in s if i in first_top]) * 1000
        mins.append({"minute": k + 1, "n": len(s), "shown_per_s": round(sum(i in first_top for i in s) / 60, 2),
                     "delay_ms": C.pct(dd)})
    res["per_minute"] = mins
    return res, {int(i): float(first_top[i] - at[i]) for i in sel if i in first_top}


def ages(rows, t_lo, t_hi, col_n=0, col_t=1, col_end=2):
    """[(n, arrival, end)] -> end - arrival (ms) of the frames that arrived in the window, the first per n."""
    seen, out = set(), []
    for r in rows:
        if r[col_n] in seen or not (t_lo <= r[col_t] <= t_hi) or not r[col_t]:
            continue
        seen.add(r[col_n])
        out.append((r[col_end] - r[col_t]) * 1000)
    return C.pct(out), len(out)


# ------------------------------------------------------------------------------------------------- one run
def run(a):
    own_args, dash_args = RUNS[a.run]
    hz = C.cycle_hz()
    tag = a.run + (a.tag or "") + ("_nometer" if a.no_meter else "")
    C.OUT.mkdir(parents=True, exist_ok=True)
    f_own, f_dash, f_meas = (C.OUT / f"{p}_{tag}.json" for p in ("owner", "dash", "measure"))
    settle = 6.0
    total = a.seconds + settle + 2
    procs = []
    own = subprocess.Popen([PY, str(HERE / "paths_owner.py")] + own_args + ["--seconds", str(total), "--out", str(f_own)],
                           cwd=str(C.ROOT), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    procs.append(own)
    dash = None
    if dash_args:
        time.sleep(2.0)
        dash = subprocess.Popen([PY, str(HERE / "paths_dash.py"), "--screen", str(SCREEN_Q), "--seconds", str(total - 2),
                                 "--measure", str(f_meas), "--log", str(f_dash)] + dash_args,
                                cwd=str(C.ROOT), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        procs.append(dash)
    events = []
    try:
        time.sleep(settle - (2.0 if dash else 0))
        events.append({"t": time.perf_counter(), "what": "start", "windows": windows(), "fg": fg_title()})
        meter = None if a.no_meter else C.Meter(*HOLE).start()
        if meter and meter.error:
            raise RuntimeError(meter.error)
        t_lo = time.perf_counter() + 1.0
        t_end = time.perf_counter() + a.seconds
        shot_at = time.perf_counter() + min(20.0, a.seconds / 3)
        clicks = [time.perf_counter() + a.seconds * f for f in (0.3, 0.5, 0.7)] if a.clicks else []
        shot_done = False
        while time.perf_counter() < t_end:
            time.sleep(0.2)
            if meter and not shot_done and time.perf_counter() > shot_at:
                shot_done = meter.screenshot(C.OUT / f"{tag}.png")
                events.append({"t": time.perf_counter(), "what": "screenshot", "ok": shot_done})
            if clicks and time.perf_counter() > clicks[0]:
                clicks.pop(0)
                before = windows()
                fgb = fg_title()
                at = HOLE_AT if len(clicks) == 1 else LOG_AT          # the L, the hole, the L
                n = click(*at)
                time.sleep(0.5)
                events.append({"t": time.perf_counter() - 0.57, "what": "click", "at": at, "sent": n, "fg_before": fgb,
                               "fg_after": fg_title(), "windows_before": before, "windows_after": windows()})
            if own.poll() is not None or (dash and dash.poll() is not None):
                events.append({"t": time.perf_counter(), "what": "a process ended early"})
                break
        t_hi = time.perf_counter() - 1.0
        events.append({"t": time.perf_counter(), "what": "end", "windows": windows(), "fg": fg_title()})
        if meter:
            meter.close()
    finally:
        outs = []
        for p in procs:
            try:
                outs.append(p.communicate(timeout=total + 30)[0])
            except subprocess.TimeoutExpired:
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
                outs.append(p.communicate()[0])
    o = json.loads(f_own.read_text(encoding="utf-8"))
    res = {"run": tag, "seconds": a.seconds, "owner_stdout": outs[0][-2000:], "dash_stdout": outs[1][-3000:] if dash else "",
           "owner_cpu_pct": round(o["cpu_pct"], 2), "cycle_hz": hz,
           "owner_cpu_cycles_pct": round(100 * o["cycles"] / hz / o["wall_s"], 2), "owner_notes": o["notes"], "events": events}
    if meter:
        res["meter_error"] = meter.error
        res["clock_check_qpc_minus_perf_counter_us"] = [round((q - p) * 1e6, 2) for q, p in meter.check]
        res["meter"], per = analyse(o["arrivals"], meter.rows, t_lo, t_hi)
        np.save(C.OUT / f"delays_{tag}.npy", np.array(sorted(per.items())))
        ai = {i: t for i, t in o["arrivals"]}
        for e in events:
            if e["what"] == "click":
                near = [i for i, t in ai.items() if e["t"] - 1 <= t <= e["t"] + 2]
                dd = [per[i] * 1000 for i in near if i in per]
                e["frames_-1s_+2s"] = {"n": len(near), "seen": len(dd), "delay_ms": C.pct(dd)}
    h = o["handled"]
    if a.run.startswith(("p0", "p3")):
        res["present_returned_ms"], res["present_n"] = ages([(r[0], r[1], r[3]) for r in h], t_lo, t_hi)
    if a.run.startswith(("p1", "p2")):
        res["owner_work_ms"] = C.pct([(r[3] - r[2]) * 1000 for r in h if t_lo <= r[1] <= t_hi])
        res["owner_handled"] = sum(t_lo <= r[1] <= t_hi for r in h)
    if dash:
        m = json.loads(f_meas.read_text(encoding="utf-8")) if f_meas.exists() else {}
        dl = json.loads(f_dash.read_text(encoding="utf-8")) if f_dash.exists() else {}
        res["dash_cpu_pct"] = m.get("cpu_pct_of_one_core")
        if dl.get("cycles"):
            res["dash_cpu_cycles_pct"] = round(100 * dl["cycles"] / hz / dl["wall_s"], 2)
        res["dash_paint_ms"] = m.get("paint_ms")
        res["dash_notes"] = dl.get("notes")
        res["overlay_paints"] = dl.get("overlay_paints")
        if dl.get("painted"):
            res["age_at_paint_ms"], res["paints_n"] = ages([p for p in dl["painted"] if p[0]], t_lo, t_hi)
            res["paints_total"] = len(dl["painted"])
        if dl.get("shown"):
            res["present_returned_ms"], res["present_n"] = ages(dl["shown"], t_lo, t_hi)
    (C.OUT / f"{tag}.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    brief = {k: res.get(k) for k in ("run", "owner_cpu_pct", "owner_cpu_cycles_pct", "dash_cpu_pct", "dash_cpu_cycles_pct", "present_returned_ms", "age_at_paint_ms",
                                     "owner_work_ms", "meter_error")}
    if "meter" in res:
        brief.update({k: res["meter"][k] for k in ("n_frames", "shown_per_s", "passed_over", "delay_top_ms",
                                                    "split_top_bottom", "accumulated_gt1", "unreadable_updates")})
    print(json.dumps(brief, default=str))


def summary(a):
    rows = {}
    for f in sorted(C.OUT.glob("*.json")):
        if f.name.startswith(("owner_", "dash_", "measure_", "summary")) or "smoke" in f.name:
            continue
        r = json.loads(f.read_text(encoding="utf-8"))
        rows[r["run"]] = r
    base = rows.get("base", {}).get("owner_cpu_pct")
    base_c = rows.get("base", {}).get("owner_cpu_cycles_pct")
    table = {}
    for k, r in rows.items():
        m = r.get("meter", {})
        table[k] = {"n": m.get("n_frames"), "shown_per_s": m.get("shown_per_s"), "passed_over": m.get("passed_over"),
                    "delay_ms_min_p50_p99_max": m.get("delay_top_ms"), "age_at_paint_ms": r.get("age_at_paint_ms"),
                    "present_returned_ms": r.get("present_returned_ms"), "dash_cpu_pct": r.get("dash_cpu_pct"),
                    "owner_cpu_pct": r.get("owner_cpu_pct"),
                    "owner_added_cpu_pct": None if base is None else round(r["owner_cpu_pct"] - base, 2),
                    "owner_cpu_cycles_pct": r.get("owner_cpu_cycles_pct"), "dash_cpu_cycles_pct": r.get("dash_cpu_cycles_pct"),
                    "owner_added_cycles_pct": None if base_c is None or r.get("owner_cpu_cycles_pct") is None
                    else round(r["owner_cpu_cycles_pct"] - base_c, 2),
                    "owner_work_ms": r.get("owner_work_ms"), "split_top_bottom": m.get("split_top_bottom"),
                    "per_minute": [(x["minute"], x["shown_per_s"], x["delay_ms"]) for x in m.get("per_minute", [])]}
    (C.OUT / "summary.json").write_text(json.dumps(table, indent=1), encoding="utf-8")
    for k, v in table.items():
        print(k, json.dumps({x: y for x, y in v.items() if x != "per_minute"}))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run", choices=list(RUNS) + ["summary"])
    ap.add_argument("--seconds", type=float, default=200)
    ap.add_argument("--no-meter", action="store_true")
    ap.add_argument("--clicks", action="store_true")
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    summary(a) if a.run == "summary" else run(a)


if __name__ == "__main__":
    main()
