"""Which calls of `serve --card --observe`'s start hold Python's interpreter lock for long (the hook's slow keys of
hook_bot.py). No keys at all: a watcher thread sleeps 1 ms at a time and notes each wake-up later than 20 ms (the lock was
held that long by another thread); sys.setprofile on the main thread notes every C call (builtin / extension) that took
over 20 ms, with its Python caller. A starved stretch inside one long C call = that call holds the lock.

    python tools/card_hunt/hook_gil.py OUT.json [--look 5]
"""
import argparse
import json
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hook_bot  # noqa: E402

ns = time.perf_counter_ns


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--look", type=float, default=5.0)
    a = ap.parse_args()
    starved, calls, stack, stop = [], [], [], threading.Event()

    def watch():
        while not stop.is_set():
            t = ns()
            time.sleep(0.001)
            if ns() - t > 20_000_000:
                starved.append((t, ns()))
    threading.Thread(target=watch, daemon=True).start()

    def prof(frame, event, arg):
        if event == "c_call":
            stack.append(ns())
        elif event in ("c_return", "c_exception") and stack:
            t0 = stack.pop()
            dt = ns() - t0
            if dt > 20_000_000:
                name = getattr(arg, "__qualname__", None) or getattr(arg, "__name__", repr(arg))
                mod = getattr(arg, "__module__", None) or type(getattr(arg, "__self__", None)).__name__
                calls.append((t0, t0 + dt, f"{mod}.{name}", f"{frame.f_code.co_filename}:{frame.f_lineno} {frame.f_code.co_name}"))

    import ctypes
    from neuro.procperf import prefer_performance
    prefer_performance()
    ctypes.WinDLL("user32").SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    sys.setswitchinterval(0.0005)
    T0 = ns()
    sys.setprofile(prof)
    from neuro.profile import set_active
    set_active("Neuralz")
    from neuro.config import Config
    from neuro.card import live
    cfg = Config()
    maps = live.Maps(cfg, print)
    frames, _ = hook_bot.stream()
    live.serve_card(a.out.parent / "gil_runs", cfg, seconds=a.look, frames=frames, view=False, maps=maps,
                    rendezvous=a.out.parent / "gil_rendezvous.json", say=print)
    sys.setprofile(None)
    stop.set()
    rows = []
    for s0, s1 in starved:
        inside = [c for c in calls if c[0] <= s0 + 2_000_000 and s1 - 2_000_000 <= c[1]]
        best = min(inside, key=lambda c: c[1] - c[0]) if inside else None
        rows.append({"at_ms": round((s0 - T0) / 1e6), "starved_ms": round((s1 - s0) / 1e6, 1),
                     "call": best and best[2], "call_ms": best and round((best[1] - best[0]) / 1e6, 1), "where": best and best[3]})
    a.out.write_text(json.dumps({"starved": rows, "long_c_calls": [{"at_ms": round((c[0] - T0) / 1e6), "ms": round((c[1] - c[0]) / 1e6, 1),
                                                                     "call": c[2], "where": c[3]} for c in calls]}, indent=1), encoding="utf-8")
    for r in sorted(rows, key=lambda r: -r["starved_ms"])[:25]:
        print(r)


if __name__ == "__main__":
    main()
