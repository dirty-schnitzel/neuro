"""Gates G6a.1-G6a.3 of PLAN-dashboard step 6a (card mode, the picture), with the module itself: the owners' copy
(neuro/card/share.py) on a synthetic or recorded source, the real dashboard (`python -m neuro dash --mode card`) on the
FHD monitor. The card is never opened. Block names of its own (PREFIX below): a running owner is never touched.

    python tools/dash/card/gate_6a.py channel [--seconds 60]      G6a.1: owner + reader, two processes
    python tools/dash/card/gate_6a.py picture                     G6a.2: the hole against view.Flip's own window
    python tools/dash/card/gate_6a.py delay [--seconds 180]       G6a.3 (+ G6a.6's dashboard row): the desktop meter
    (owner, chreader: the child processes)

channel  THE OWNER: source.Reader on a 60-a-second source, share.Share's tap first; each frame's number written into the
         cut's first 4 and last 4 bytes. THE READER: channel.Commands beating with "frames wanted" every 16 ms, a thread on
         channel.Frames' event checking BY CONTENT (both numbers = the header's; a number not above the last = repeated).
         Then THE HUNG DASHBOARD: the beat stops for 6 s (the process alive): the owner's copies must stop within 1.5 s
         of the last beat, its tap no slower than while copying.
picture  A recorded card frame, the window called at an even and at an odd column: the dashboard's hole grabbed off the
         screen (desktop duplication) against view.Flip's own borderless 1920x1080 window of the same frame, placed so
         that the game window's rectangle of it lies on the hole's own screen pixels -> differing pixels (the gate: 0).
delay    paths_common's synthetic source (the frame's number as squares in the cut), the Meter reading the hole: arrival
         -> the composed desktop, pictures a second, passed over, minute by minute; the dashboard's and the owner's CPU by
         QueryProcessCycleTime (their processes found by the blocks' headers).
Outputs: OUT/<name>.json (+ PNGs for picture).
"""
from __future__ import annotations

import argparse
import ctypes
import json
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np

sys.coinit_flags = 0                                     # comtypes (the meter): free-threaded, before its first import
import paths_common as C  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = Path(r"F:\dev\maple-corpus\work\dashboard-plan\step6a")
PREFIX = "neuro.dash.gate6a"
PY = sys.executable
SCREEN_Q = 1                                             # Qt's number of the FHD monitor
MON = (-1920, 261, 1920, 1080)
HOLE = (MON[0] + MON[2] - C.GW, MON[1])


# ------------------------------------------------------------------------------------------------- helpers
def proc_cycles(pid: int):
    k = ctypes.WinDLL("kernel32")
    k.OpenProcess.restype = ctypes.c_void_p
    k.QueryProcessCycleTime.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint64)]
    k.CloseHandle.argtypes = [ctypes.c_void_p]
    h = k.OpenProcess(0x1000, False, pid)                # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return None
    c = ctypes.c_uint64()
    k.QueryProcessCycleTime(h, ctypes.byref(c))
    k.CloseHandle(h)
    return c.value


def block_pid(name: str):
    from neuro.dash import channel as ch
    try:
        b = ch.Block(name, ch.SIZES[name.rsplit(".", 1)[1]], readonly=True)
    except OSError:
        return None
    pid = b.pid
    b.close()
    return pid


def wait_file(p: Path, s: float) -> bool:
    end = time.perf_counter() + s
    while time.perf_counter() < end:
        if p.exists():
            return True
        time.sleep(0.05)
    return False


def to_front(hwnd) -> bool:
    """A window made the foreground (attached to the foreground's input: a background process may not otherwise) - a
    window of another program above it casts its drop shadow on the grab (2026-12-20: 49 columns at the monitor's
    edge, down to 0.66 of the level)."""
    u, k = ctypes.windll.user32, ctypes.windll.kernel32
    fg = u.GetForegroundWindow()
    a, b = k.GetCurrentThreadId(), u.GetWindowThreadProcessId(fg, None)
    u.AttachThreadInput(a, b, True)
    try:
        u.BringWindowToTop(hwnd)
        u.SetForegroundWindow(hwnd)
    finally:
        u.AttachThreadInput(a, b, False)
    return u.GetForegroundWindow() == hwnd


def recorded_frame() -> np.ndarray:
    from neuro.card.record import Tape
    f = Tape(C.REC).raw(0, 30)
    return np.ascontiguousarray(f)


def dash(prefix, seconds, measure):
    return subprocess.Popen([PY, "-m", "neuro", "dash", "--mode", "card", "--screen", str(SCREEN_Q), "--prefix", prefix,
                             "--seconds", str(seconds), "--measure", str(measure)], cwd=str(C.ROOT),
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


# ------------------------------------------------------------------------------------------------- the owner
def owner(a):
    """The owner process: a source at 60 a second -> source.Reader with share.Share's tap first."""
    C.high_priority()
    from neuro.card import share, source
    stop = threading.Event()
    sh = share.Share("record", say=lambda m: print(m, flush=True), prefix=a.prefix)

    class Fixed:
        where = None if a.x < 0 else (a.x, a.y)
    sh.finder = Fixed()
    if a.source == "synth":
        bufs = C.synth_buffers()
    elif a.source == "recorded":
        bufs = [recorded_frame()]
    else:                                                # numbered: the frame's number in the cut's first / last bytes
        rng = np.random.default_rng(1)
        bufs = [rng.integers(0, 256, (1080, 1920, 2), np.uint8) for _ in range(4)]
    arrivals, taps = [], []
    x0, y0 = (a.x & ~1, a.y) if a.x >= 0 else (554, 0)

    def frames():
        for t, b in C.synth_frames(bufs, log=arrivals, stop=stop):
            if a.source == "numbered":
                n = len(arrivals)                        # the Reader's number of this frame
                b[y0, x0:x0 + 2] = np.frombuffer(np.uint32(n).tobytes(), np.uint8).reshape(2, 2)
                b[y0 + 767, x0 + 1366:x0 + 1368] = np.frombuffer(np.uint32(n).tobytes(), np.uint8).reshape(2, 2)
            yield t, b

    def tap(n, t, f):
        s = time.perf_counter()
        before = sh.copies
        sh.tap(n, t, f)
        taps.append((n, t, s, time.perf_counter(), sh.copies > before))
    reader = source.Reader(frames(), [tap]).start()
    print("OWNER_READY", flush=True)
    end = time.perf_counter() + a.seconds
    while time.perf_counter() < end and not (a.stop and Path(a.stop).exists()) and not reader.ended:
        time.sleep(0.05)
    stop.set()
    reader.close()
    sh.close()
    Path(a.out).write_text(json.dumps({"arrivals": arrivals, "taps": taps, "error": reader.error}), encoding="utf-8")


# ------------------------------------------------------------------------------------------------- G6a.1
def chreader(a):
    """The reader process: a beating dashboard, a thread reading by content; the beat stops for `--hang` s at
    `--hang-at` s."""
    from neuro.dash import channel as ch
    cmd, fr = ch.Commands(a.prefix), ch.Frames(a.prefix, retry_s=0.05)
    rows, stop, beat = [], threading.Event(), {"on": True, "last": 0.0}

    def read():
        last = 0
        while not stop.is_set():
            if not fr.wait(100):
                continue
            r = fr.read()
            if r is None:
                continue
            cut = r["cut"]
            first = int(np.frombuffer(cut[0, 0:2].tobytes(), np.uint32)[0])
            last_b = int(np.frombuffer(cut[767, 1366:1368].tobytes(), np.uint32)[0])
            rows.append((r["n"], r["t"], time.perf_counter(), first, last_b, int(r["n"] <= last)))
            last = max(last, r["n"])
    th = threading.Thread(target=read, daemon=True)
    th.start()
    t0 = time.perf_counter()
    hang = (t0 + a.hang_at, t0 + a.hang_at + a.hang)
    while time.perf_counter() - t0 < a.seconds:
        now = time.perf_counter()
        if not (hang[0] <= now < hang[1]):
            cmd.beat(True)
            beat["last"] = now
        elif beat["on"]:
            beat["on"], beat["stopped_at"] = False, beat["last"]
        time.sleep(0.016)
    stop.set()
    th.join(1)
    Path(a.out).write_text(json.dumps({"rows": rows, "hang": hang, "last_beat_before_hang": beat.get("stopped_at"),
                                       "torn_retries": fr.torn}), encoding="utf-8")
    fr.close()
    cmd.close()


def channel(a):
    OUT.mkdir(parents=True, exist_ok=True)
    f_own, f_rd = OUT / "channel_owner.json", OUT / "channel_reader.json"
    total = a.seconds + 12
    own = subprocess.Popen([PY, __file__, "owner", "--prefix", PREFIX, "--source", "numbered", "--x", "263", "--y", "142",
                            "--seconds", str(total + 2), "--out", str(f_own)], cwd=str(C.ROOT))
    time.sleep(2.0)
    rd = subprocess.Popen([PY, __file__, "chreader", "--prefix", PREFIX, "--seconds", str(total), "--hang-at",
                           str(a.seconds + 2), "--hang", "6", "--out", str(f_rd)], cwd=str(C.ROOT))
    rd.wait()
    own.wait()
    o, r = (json.loads(f.read_text(encoding="utf-8")) for f in (f_own, f_rd))
    rows, hang = np.array(r["rows"], float), r["hang"]
    live = rows[rows[:, 2] < hang[0]]
    live = live[live[:, 2] > live[0, 2] + 1.0]                       # (its first second: the owner's look for us)
    torn = int(((live[:, 3] != live[:, 0]) | (live[:, 4] != live[:, 0])).sum())
    repeated = int(live[:, 5].sum())
    span = live[-1, 1] - live[0, 1]
    passed = int(live[-1, 0] - live[0, 0] + 1 - len(live))
    taps = np.array(o["taps"], float)
    copied = taps[taps[:, 4] > 0]
    last_copy = float(copied[copied[:, 3] < hang[1], 3].max())
    stop_after = last_copy - r["last_beat_before_hang"]
    dur = (taps[:, 3] - taps[:, 2]) * 1000
    t_live = dur[(taps[:, 2] > live[0, 2]) & (taps[:, 2] < hang[0])]
    t_hung = dur[(taps[:, 2] > hang[0] + 1.5) & (taps[:, 2] < hang[1])]
    back = rows[rows[:, 2] > hang[1]]
    res = {"seconds": round(float(span), 1), "read": len(live), "per_s": round(len(live) / span, 2), "torn": torn,
           "repeated": repeated, "passed_over": passed, "torn_retries": r["torn_retries"],
           "copies_stopped_after_last_beat_s": round(stop_after, 3),
           "tap_ms_copying": C.pct(t_live), "tap_ms_hung": C.pct(t_hung), "frames_after_the_hang": len(back),
           "owner_error": o["error"]}
    res["gate"] = {"0 torn": torn == 0, "0 repeated": repeated == 0, "copies stop <= 1.5 s": stop_after <= 1.5,
                   "hung no slower (p99)": res["tap_ms_hung"][2] <= res["tap_ms_copying"][2],
                   "back after the hang": len(back) > 0}
    (OUT / "channel.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


# ------------------------------------------------------------------------------------------------- G6a.2
def picture(a):
    C.high_priority()
    import cv2
    from neuro.card import view as v
    OUT.mkdir(parents=True, exist_ok=True)
    frame = recorded_frame()
    meter = C.Meter(MON[0] + 1, MON[1] + 1).start()
    if meter.error:
        raise RuntimeError(meter.error)
    res = {}
    for x, y in ((348, 121), (349, 121)):
        tag = f"x{x}"
        stopf = OUT / f"picture_{tag}.stop"
        stopf.unlink(missing_ok=True)
        own = subprocess.Popen([PY, __file__, "owner", "--prefix", PREFIX, "--source", "recorded", "--x", str(x), "--y",
                                str(y), "--seconds", "60", "--stop", str(stopf), "--out", str(OUT / f"picture_{tag}_owner.json")],
                               cwd=str(C.ROOT), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        time.sleep(1.5)
        d = dash(PREFIX, 12, OUT / f"picture_{tag}_measure.json")
        time.sleep(6.0)
        front = to_front(ctypes.windll.user32.FindWindowW(None, "neuro dashboard"))
        time.sleep(2.0)
        ok = meter.screenshot(OUT / f"picture_{tag}_hole.png")
        d.wait()
        stopf.write_text("stop", encoding="utf-8")
        own.wait()
        # the card's own window, the same frame, placed so that its game window lands on the hole's own pixels: what
        # lies over the monitor's edge (another program's drop shadow, try 2 / 3) lies over both grabs
        win = v.Window("gate6a reference", HOLE[0] - x, HOLE[1] - y, True)
        flip = v.Flip(win.hwnd, False, True)
        front2 = to_front(win.hwnd)
        ev = ctypes.windll.kernel32.CreateEventW(None, False, False, None)
        got = {}                                                # (the meter grabs at a desktop update: while presenting)
        th = threading.Thread(target=lambda: (time.sleep(1.5), got.update(ok=meter.screenshot(OUT / f"picture_{tag}_card.png"))))
        th.start()
        end = time.perf_counter() + 4.0
        while time.perf_counter() < end:
            flip.show(frame)
            win.wait(ev, 16)
        th.join()
        ok2 = got.get("ok", False)
        ctypes.windll.user32.DestroyWindow(win.hwnd)
        hole = cv2.imread(str(OUT / f"picture_{tag}_hole.png"))[0:C.GH, MON[2] - C.GW:MON[2]]
        card = cv2.imread(str(OUT / f"picture_{tag}_card.png"))[0:C.GH, MON[2] - C.GW:MON[2]]
        diff = np.abs(hole.astype(int) - card.astype(int)).max(axis=2)
        cv2.imwrite(str(OUT / f"picture_{tag}_diff.png"), (diff > 0).astype(np.uint8) * 255)
        res[tag] = {"grabbed": [ok, ok2], "in_front": [front, front2], "differing": int((diff > 0).sum()),
                    "max_diff": int(diff.max()),
                    "mean_level": float(hole.mean())}
    meter.close()
    res["gate"] = {k: r["differing"] == 0 and all(r["grabbed"]) for k, r in res.items()}
    (OUT / "picture.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


# ------------------------------------------------------------------------------------------------- G6a.3
def delay(a):
    from paths_run import analyse
    C.high_priority()
    OUT.mkdir(parents=True, exist_ok=True)
    hz = C.cycle_hz()
    stopf = OUT / "delay.stop"
    stopf.unlink(missing_ok=True)
    total = a.seconds + 12
    own = subprocess.Popen([PY, __file__, "owner", "--prefix", PREFIX, "--source", "synth", "--x", str(C.CUT_X), "--y",
                            str(C.CUT_Y), "--seconds", str(total + 10), "--stop", str(stopf), "--out",
                            str(OUT / "delay_owner.json")], cwd=str(C.ROOT), stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, text=True)
    time.sleep(2.0)
    d = dash(PREFIX, total, OUT / "delay_measure.json")
    time.sleep(8.0)
    pids = {"dashboard": block_pid(PREFIX + ".cmd"), "owner": block_pid(PREFIX + ".state")}
    meter = C.Meter(*HOLE).start()
    if meter.error:
        raise RuntimeError(meter.error)
    t_lo = time.perf_counter() + 1.0
    c_lo = {k: proc_cycles(p) for k, p in pids.items()}
    time.sleep(a.seconds)
    t_hi = time.perf_counter()
    c_hi = {k: proc_cycles(p) for k, p in pids.items()}
    meter.screenshot(OUT / "delay.png")
    meter.close()
    d.wait()
    stopf.write_text("stop", encoding="utf-8")
    own.wait()
    o = json.loads((OUT / "delay_owner.json").read_text(encoding="utf-8"))
    res, per = analyse(o["arrivals"], meter.rows, t_lo, t_hi)
    res["cpu_pct_of_one_core"] = {k: round(100 * (c_hi[k] - c_lo[k]) / hz / (t_hi - t_lo + 1.0), 2)
                                  for k in pids if c_lo[k] is not None and c_hi[k] is not None}
    res["pids"] = pids
    m = json.loads((OUT / "delay_measure.json").read_text(encoding="utf-8"))
    res["dash_note"], res["dash_error"] = m["hole"]["note"], m["hole"]["error"]
    sh = np.array(m["hole"]["shown"], float)
    sel = sh[(sh[:, 1] >= t_lo) & (sh[:, 1] <= t_hi)]
    res["present_returned_ms"] = C.pct((sel[:, 2] - sel[:, 1]) * 1000) if len(sel) else None
    pm = res["per_minute"]
    p50 = [x["delay_ms"][1] for x in pm]
    res["gate"] = {"60 a second": res["shown_per_s"] >= 59.9, "0 passed over": res["passed_over"] == 0,
                   "p50 <= 4 ms": res["delay_top_ms"][1] <= 4.0, "p99 <= 8 ms": res["delay_top_ms"][2] <= 8.0,
                   "minute 3 within 1 ms of minute 1": len(p50) >= 3 and abs(p50[-1] - p50[0]) <= 1.0,
                   "G6a.6 dashboard <= 12 %": res["cpu_pct_of_one_core"].get("dashboard", 99) <= 12.0}
    (OUT / "delay.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("n_frames", "shown_per_s", "passed_over", "delay_top_ms", "per_minute",
                                          "cpu_pct_of_one_core", "present_returned_ms", "split_top_bottom", "gate")},
                     indent=1, default=str))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("channel", "picture", "delay", "owner", "chreader"))
    ap.add_argument("--seconds", type=float, default=None)
    ap.add_argument("--prefix", default=PREFIX)
    ap.add_argument("--source", default="synth")
    ap.add_argument("--x", type=int, default=-1)
    ap.add_argument("--y", type=int, default=0)
    ap.add_argument("--stop", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--hang-at", type=float, default=0)
    ap.add_argument("--hang", type=float, default=0)
    a = ap.parse_args()
    if a.seconds is None:
        a.seconds = {"channel": 60, "delay": 180}.get(a.what, 60)
    {"channel": channel, "picture": picture, "delay": delay, "owner": owner, "chreader": chreader}[a.what](a)


if __name__ == "__main__":
    main()
