"""PLAN-dashboard card-first, the REAL card: the card's owner = the real `serve --card --observe` or `record --card`, run
in this process after what neuro/__main__.py does for that command (the profile loaded; serve: the performance cores,
above normal, no throttling; record: HIGH priority; both: per-monitor DPI v2, switchinterval 0.0005), with
source.Reader / source.Window / live.Viewer / live._observe wrapped HERE only (nothing in neuro/ changed):

  --tap   the Reader gets one more tap: the game window's raw cut (768 rows x 1368 columns x 2 bytes from the even
          column at or left of source.Window's x) -> real_common.RealBlock (the frame's number, its ARRIVAL, x, y) ->
          the named event; the window not seen: nothing written. Its own time per frame -> taps.npy
  --view  the program's own window (borderless, at the FHD monitor's origin); else view=False

    python tools/dash/card/real_owner.py serve|record --seconds S --out DIR [--view] [--tap] [--go FILE] [--abort FILE]

--go FILE: after the block is made ("REAL_READY" printed) wait for FILE before the program starts (the dashboard is up).
--abort FILE (or --seconds + 240 s): Ctrl+C is raised in the program's thread (serve ends its run cleanly).
Outputs in DIR: the program's own folders, owner.json (samples of the cycles, the window's changes, the runs' spans,
serve's Viewer.shown), taps.npy (n, arrival, tap start, tap end, x, y; x = -1: nothing written), record_log.npz (record).
"""
from __future__ import annotations

import _thread
import argparse
import ctypes
import json
import sys
import threading
import time
from pathlib import Path

import numpy as np

import paths_common as C  # noqa: E402
import real_common as R  # noqa: E402

MON = (-1920, 261)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prog", choices=("serve", "record"))
    ap.add_argument("--seconds", type=float, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--view", action="store_true")
    ap.add_argument("--tap", action="store_true")
    ap.add_argument("--go", default=None)
    ap.add_argument("--abort", default=None)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    from neuro.profile import load
    load()
    if a.prog == "serve":
        from neuro.procperf import prefer_performance
        print(prefer_performance(), flush=True)
    else:
        k = ctypes.WinDLL("kernel32")
        k.GetCurrentProcess.restype = ctypes.c_void_p
        k.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
        k.SetPriorityClass(k.GetCurrentProcess(), 0x80)
        print("priority HIGH", flush=True)
    ctypes.WinDLL("user32").SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    sys.setswitchinterval(0.0005)

    from neuro.card import live, source
    from neuro.config import Config
    reg = {"changes": [], "spans": [], "viewer": None, "window": None}
    taps = []
    blk = R.RealBlock(create=True) if a.tap else None

    def tap(n, t, f):
        s = time.perf_counter()
        win = reg["window"]
        at = win.where if win is not None else None
        if at is None:
            taps.append((n, t, s, time.perf_counter(), -1, -1))
            return
        x, y = at
        fr = source.as_frame(f)
        x0 = x & ~1
        blk.write(fr[y:y + C.GH, x0:x0 + C.GW + 2], n, t, x, y)
        taps.append((n, t, s, time.perf_counter(), x, y))

    class TapReader(source.Reader):
        def __init__(self, frames, taps=()):
            super().__init__(frames, taps)
            reg["reader"] = self
            if a.tap:
                self.taps.append(tap)

    class RegWindow(source.Window):
        def __init__(self, reader, on_change=None, *args, **kw):
            def changed(n, t, at):
                reg["changes"].append((n, t, list(at) if at else None))
                if on_change:
                    on_change(n, t, at)
            super().__init__(reader, changed, *args, **kw)
            reg["window"] = self

    class RegViewer(live.Viewer):
        def __init__(self, *args, **kw):
            super().__init__(*args, **kw)
            reg["viewer"] = self

    orig_observe = live._observe

    def observe(*args, **kw):
        reg["spans"].append([time.perf_counter(), None])
        try:
            return orig_observe(*args, **kw)
        finally:
            reg["spans"][-1][1] = time.perf_counter()

    source.Reader, source.Window, live.Viewer, live._observe = TapReader, RegWindow, RegViewer, observe

    print("REAL_READY", flush=True)
    if a.go:
        end = time.perf_counter() + 60
        while not Path(a.go).exists() and time.perf_counter() < end:
            time.sleep(0.05)
        print(f"go: {Path(a.go).exists()}", flush=True)

    deadline = time.perf_counter() + a.seconds + 240
    done = threading.Event()

    def watchdog():
        while not done.wait(0.25):
            if time.perf_counter() > deadline or (a.abort and Path(a.abort).exists()):
                print("REAL_ABORT: Ctrl+C raised", flush=True)
                _thread.interrupt_main()
                return
    threading.Thread(target=watchdog, daemon=True).start()

    samp = R.Sampler().start()
    t_start = time.perf_counter()
    rc = None
    try:
        cfg = Config()
        if a.prog == "serve":
            rc = live.serve_card(out, cfg, a.seconds, view=a.view, x=MON[0], y=MON[1], borderless=True, every=0)
        else:
            from neuro.card.record import record_card
            rc = record_card(out, cfg, a.seconds, view=a.view, x=MON[0], y=MON[1], borderless=True,
                             log=out / "record_log.npz")
    except KeyboardInterrupt:
        print("interrupted", flush=True)
    finally:
        done.set()
        t_end = time.perf_counter()
        samp.close()
        v = reg["viewer"]
        res = {"prog": a.prog, "view": a.view, "tap": a.tap, "rc": rc, "t_start": t_start, "t_end": t_end,
               "samples": samp.rows, "changes": reg["changes"], "spans": reg["spans"],
               "viewer_shown": v.shown if v is not None else None, "viewer_error": v.error if v is not None else None,
               "reader_error": reg["reader"].error if reg.get("reader") else None}
        (out / "owner.json").write_text(json.dumps(res), encoding="utf-8")
        np.save(out / "taps.npy", np.array(taps, float).reshape(-1, 6))
        print("REAL_DONE", flush=True)


if __name__ == "__main__":
    main()
