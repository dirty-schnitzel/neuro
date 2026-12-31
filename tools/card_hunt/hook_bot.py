"""The keyboard hook beside the card perception, timed (PLAN-card-hunt's planning, 2026-12-20). Nothing real is pressed:
the hook swallows only the probe key (F24, vk 0x87, injected by hook_inject.py in another process) and lets every other
key through untouched; the board is a stand-in that only notes when its serial write would have been made.

    python tools/card_hunt/hook_bot.py idle OUT --seconds S      arrangement A: the hook alone in an idle process (as
                                                                  `neuro forward`: main thread polls every 30 ms)
    python tools/card_hunt/hook_bot.py loop OUT --look S          arrangements B / C: the hook's thread started first, then
                                                                  everything `serve --card --observe` does (live.main's
                                                                  switch interval, prefer_performance, Maps, serve_card with
                                                                  its frozen collections, no window) on the card recording
                                                                  20261219_002407_card streamed at 60 frames a second

Per probe event the hook notes: perf_counter_ns when `handle` is entered (moment 1) and when the stand-in board's write is
reached through Forwarder.event (moment 2; the Forwarder is forward.py's own, remote=True, the probe passed to it as a
real press of 'x'). The main thread's stretches (imports, Maps, the map's parts, warm, each observe, each gc run) are noted
with perf_counter_ns too. Writes OUT/bot.json; OUT/ready when the hook is in, OUT/looking after 60 looks of a run,
OUT/done at the end. The serve_card run's own folder: OUT/runs/.
"""
import argparse
import gc
import json
import os
import queue
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT))

PROBE_VK = 0x87                    # F24: no program here uses it
FAKE = (0x2D, False)               # the probe goes into the Forwarder as a press of 'x' (scan 0x2D)
REC = Path(r"F:\dev\maple-corpus\card\20261219_002407_card")
W, H = 1920, 1080
ns = time.perf_counter_ns
marks = []                         # [name, t0_ns, t1_ns]


class Mark:
    def __init__(self, name):
        self.name = name

    def __enter__(self):
        self.t0 = ns()

    def __exit__(self, *a):
        marks.append([self.name, self.t0, ns()])


class StandIn:
    """Leonardo's user-key path (send_code -> _key -> _write) with no port: `_write` notes the moment ser.write would run."""

    def __init__(self):
        self.keys, self.lock = threading.RLock(), threading.Lock()
        self.user, self.down = set(), set()
        self.on_key = self.on_drop = self.on_reset = None
        self.ok, self.last_ns, self.writes = True, 0, 0

    def held(self):
        with self.keys:
            return set(self.user)

    def send_code(self, code, up):
        with self.keys:
            if up:
                if code not in self.user:
                    return
                self.user.discard(code)
            else:
                if code in self.user:
                    return
                self.user.add(code)
            if self.on_key is not None:
                self.on_key(code, up)
            with self.lock:
                self.last_ns = ns()
                self.writes += 1


def make_hook():
    from neuro.forward import LLKHF_INJECTED, LLKHF_UP, Forwarder, KeyHook

    class ProbeHook(KeyHook):
        seen = []

        def handle(self, vk, scan, flags):
            if vk != PROBE_VK:
                return False                       # every other key: untouched (CallNextHookEx)
            t = ns()
            up = bool(flags & LLKHF_UP)
            w0 = self.fwd.sender.writes
            self.fwd.event(FAKE[0], FAKE[1], up, False)
            w = self.fwd.sender.last_ns if self.fwd.sender.writes > w0 else 0
            self.seen.append((t, w, scan, up, bool(flags & LLKHF_INJECTED)))
            return True                            # swallowed: reaches no window

    fwd = Forwarder(StandIn(), remote=True)
    return ProbeHook(fwd, say=lambda m: None).start()


def stream(start_s=0.0):
    """The recording's frames, whole YUY2 as the card gives them, on a steady 60-a-second clock (a feeder thread decodes
    ahead through ffmpeg; `late` counts frames given out more than 2 ms after their beat)."""
    q = queue.Queue(maxsize=90)
    stat = {"late": 0, "n": 0, "max_late_ms": 0.0}

    def feed():
        skip = start_s
        for chunk in sorted(REC.glob("frames_*.mkv")):
            cmd = ["ffmpeg", "-v", "error", "-ss", f"{skip:.3f}", "-i", str(chunk), "-f", "rawvideo", "-pix_fmt", "yuyv422", "-"]
            skip = 0.0
            p = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=W * H * 8)
            while True:
                b = __import__("numpy").empty(W * H * 2, "uint8")
                if p.stdout.readinto(memoryview(b)) < b.size:
                    break
                q.put(b)
            p.kill()
        q.put(None)

    threading.Thread(target=feed, name="feeder", daemon=True).start()

    def gen():
        while q.qsize() < 60:
            time.sleep(0.01)
        t0, i = time.perf_counter(), 0
        while True:
            b = q.get()
            if b is None:
                return
            due = t0 + i / 60
            while (left := due - time.perf_counter()) > 0:
                time.sleep(left)
            late = 1000 * (time.perf_counter() - due)
            stat["n"] += 1
            stat["max_late_ms"] = max(stat["max_late_ms"], late)
            if late > 2:
                stat["late"] += 1
            yield time.perf_counter(), b
            i += 1
    return gen(), stat


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("idle", "loop"))
    ap.add_argument("out", type=Path)
    ap.add_argument("--seconds", type=float, default=240.0)
    ap.add_argument("--look", type=float, default=30.0)
    ap.add_argument("--character", default="Neuralz")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    for f in ("ready", "looking", "done"):
        (a.out / f).unlink(missing_ok=True)
    t_start = ns()
    with Mark("hook_import"):
        hook = make_hook()
    (a.out / "ready").write_text(str(os.getpid()), encoding="utf-8")
    res = {"mode": a.mode, "pid": os.getpid(), "t_start": t_start, "switchinterval_before": sys.getswitchinterval()}
    looks, gcs = {}, []
    try:
        if a.mode == "idle":
            end = time.perf_counter() + a.seconds
            while time.perf_counter() < end and not (a.out / "stop").exists():
                time.sleep(0.03)
        else:
            with Mark("import"):
                import ctypes
                import numpy as np  # noqa: F401
                from neuro.procperf import prefer_performance
                res["prefer"] = prefer_performance()
                ctypes.WinDLL("user32").SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
                sys.setswitchinterval(0.0005)               # live.main's
                from neuro.profile import set_active
                set_active(a.character)
                from neuro.config import Config
                from neuro.card import live
                cfg = Config()

            def gcb(phase, info):
                if phase == "start":
                    gcb.t = ns()
                else:
                    gcs.append((gcb.t, ns(), info.get("generation")))
            gcb.t = 0
            gc.callbacks.append(gcb)

            class PhasedMaps(live.Maps):
                def __init__(self, *x):
                    with Mark("maps_init"):
                        super().__init__(*x)

                def picture(self, *x):
                    with Mark("picture"):
                        return super().picture(*x)

                def which(self, *x):
                    with Mark("which"):
                        return super().which(*x)

                def warm(self, *x, **k):
                    with Mark("warm"):
                        return super().warm(*x, **k)

                def perceiver(self, *x):
                    with Mark("perceiver"):
                        per, why = super().perceiver(*x)
                    if per is not None:
                        L = looks.setdefault(len(looks), [])
                        orig = per.observe

                        def observe(*q, **k):
                            t0 = ns()
                            r = orig(*q, **k)
                            L.append((t0, ns()))
                            if len(L) == 60:
                                (a.out / "looking").write_text("1", encoding="utf-8")
                            return r
                        per.observe = observe
                    return per, why

            t00 = time.perf_counter()
            say = lambda m: print(f"{time.perf_counter() - t00:7.2f}s {m}".encode("ascii", "replace").decode(), flush=True)  # noqa: E731
            maps = PhasedMaps(cfg, say)
            frames, stat = stream()
            with Mark("serve_card"):
                live.serve_card(a.out / "runs", cfg, seconds=a.look, frames=frames, view=False, maps=maps,
                                rendezvous=a.out / "rendezvous.json", say=say)
            res["stream"] = stat
            gc.callbacks.remove(gcb)
    finally:
        res.update(marks=marks, looks={str(k): v for k, v in looks.items()}, gcs=gcs, seen=hook.seen,
                   lag_max_ms=hook.lag_max, hook_error=hook.error, fwd=hook.fwd.n, writes=hook.fwd.sender.writes,
                   t_end=ns(), switchinterval=sys.getswitchinterval())
        hook.stop()
        (a.out / "bot.json").write_text(json.dumps(res), encoding="utf-8")
        (a.out / "done").write_text("1", encoding="utf-8")
        print(f"hook saw {len(hook.seen)} probe events, lag_max {hook.lag_max} ms, error {hook.error!r}", flush=True)


if __name__ == "__main__":
    main()
