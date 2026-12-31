"""PLAN-card-hunt G2d's first row, on a stand-in card: the card program's observing loop (`serve_card`, 30 looks a
second, the real Maps / CardPerceiver on the GPU, the real window finder) with and without the card recorder's encoder
(since PLAN-card-hunt step 4: `CutVideo`, the game window's K, fed on the card reader's thread exactly as `CardTape.tap`
does: the cut, its crc32 and the put for every frame; before: the whole desktop's `CardVideo`).

    python tools/card_hunt/g2d_encoder.py [--rec DIR] [--start N] [--order A,B,A,B] [--seconds 120] [--out DIR]

The stand-in card: 600 frames of a card recording (`--rec`, frames `--start` .. +599 of frames_0000.mkv, decoded once
into RAM as the card's YUYV bytes) played ping-pong (0..599, 598..1, ...) at 60 a second from a timed generator, its
first 300 frames back-dated (the card's rate known at once; they are NOT given to the encoder, which takes only the timed
frames, as a real recording's would come). Arms: A no encoder; B the writer as it starts today (its ffmpeg child inherits
this process' affinity); C the cut and its CRC only (no encoder); D the encoder only, fed K cut beforehand (PLAN-card-hunt
step 4: which half of B costs the looks). (Step 2d's arm C, the old writer's ffmpeg on the efficiency cores, went with that writer.) The process is set up as `serve` is: procperf.prefer_performance(), sys.setswitchinterval(0.0005),
the character Neuralz. One process, one Maps for every arm (loaded once). Each arm -> OUT/<i>_<arm>/ (the run folder of
serve_card, the encoder's folder video/ whose frames_*.mkv are deleted after the read-back check), OUT/summary.json.
CPU load: GetSystemTimes and per-logical-processor times (NtQuerySystemInformation) over each arm; the ffmpeg's and this
process' CPU seconds (GetProcessTimes). Nothing is pressed; no card, no board, no game.
"""
from __future__ import annotations

import argparse
import ctypes
import json
import sys
import threading
import time
import zlib
from ctypes import wintypes
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

REC = Path(r"F:\dev\maple-corpus\card\20261222_002159_card")
OUT = Path(r"F:\dev\maple-corpus\work\card-hunt-plan\step2d\encoder")
E_MASK = 0                                                  # filled from procperf.cpu_classes()

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.OpenProcess.restype = wintypes.HANDLE
k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
k32.GetProcessAffinityMask.argtypes = [wintypes.HANDLE, ctypes.POINTER(ctypes.c_size_t), ctypes.POINTER(ctypes.c_size_t)]
k32.SetProcessAffinityMask.argtypes = [wintypes.HANDLE, ctypes.c_size_t]
k32.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
k32.GetCurrentProcess.restype = wintypes.HANDLE
k32.GetPriorityClass.argtypes = [wintypes.HANDLE]
PROCESS_ALL = 0x1000 | 0x0200 | 0x0400                       # query limited, set information, query information


def ft(f):
    return (f.dwHighDateTime << 32 | f.dwLowDateTime) / 1e7


def proc_times(h):
    a, b, c, d = (wintypes.FILETIME() for _ in range(4))
    k32.GetProcessTimes(h, ctypes.byref(a), ctypes.byref(b), ctypes.byref(c), ctypes.byref(d))
    return ft(c) + ft(d)                                     # kernel + user seconds


def affinity(h):
    p, s = ctypes.c_size_t(), ctypes.c_size_t()
    k32.GetProcessAffinityMask(h, ctypes.byref(p), ctypes.byref(s))
    return p.value


class _PPI(ctypes.Structure):                                # SYSTEM_PROCESSOR_PERFORMANCE_INFORMATION
    _fields_ = [("Idle", ctypes.c_int64), ("Kernel", ctypes.c_int64), ("User", ctypes.c_int64),
                ("Dpc", ctypes.c_int64), ("Int", ctypes.c_int64), ("IntCount", ctypes.c_ulong)]


def cpu_times(n=20):
    arr = (_PPI * n)()
    ctypes.WinDLL("ntdll").NtQuerySystemInformation(8, ctypes.byref(arr), ctypes.sizeof(arr), None)
    return np.array([[x.Idle, x.Kernel + x.User] for x in arr], float)   # (kernel includes idle)


def load_of(t0, t1):
    idle, tot = (t1 - t0).T
    return 100 * (1 - idle / np.maximum(tot, 1))


def preload(rec: Path, start: int, n: int = 600):
    from neuro.card.record import Tape
    tape = Tape(rec)
    at = tape.window(start)
    frames = []
    for off in range(start, start + n):
        f = tape.raw(0, off)
        assert f is not None, off
        assert tape.window(off) == at, (off, tape.window(off))
        frames.append(np.ascontiguousarray(f).tobytes())
    tape.close()
    return frames, at


def source_gen(frames, live: dict):
    """(arrival, buffer) at 60 a second, ping-pong; the first 300 back-dated (live["t"] = the first timed one's time)."""
    order = list(range(len(frames))) + list(range(len(frames) - 2, 0, -1))
    i = 0
    t = time.perf_counter()
    live["t"] = t + 0.5 / 60
    for k in range(300):
        yield t - (299 - k) / 60.0, frames[order[i % len(order)]]
        i += 1
    while True:
        t += 1 / 60.0
        time.sleep(max(0.0, t - time.perf_counter()))
        yield t, frames[order[i % len(order)]]
        i += 1


def run_arm(arm, k, frames, cfg, maps, seconds, out, cpus, at=None):
    from neuro.card import source
    from neuro.card.live import serve_card
    from neuro.card.record import CutVideo
    d = out / f"{k}_{arm}"
    d.mkdir(parents=True, exist_ok=True)
    live, crcs, video, info, tap = {}, [], None, {"arm": arm, "repeat": k}, []
    t0 = time.perf_counter()
    if arm == "C":                                           # the cut and its CRC alone, no encoder
        from neuro.card.space import k_of

        def tape(n, t, f):
            if t < live.get("t", 1e18):
                return
            crcs.append(zlib.crc32(k_of(source.as_frame(f), *at)))
        tap.append(tape)
    if arm == "D":                                           # the encoder alone, fed K cut beforehand
        from neuro.card.space import k_of
        from neuro.runtime.video import VideoWriter
        ks = [k_of(source.as_frame(f), *at) for f in frames[:120]]
        video = VideoWriter(d / "video")
        h = k32.OpenProcess(PROCESS_ALL, False, video.proc.pid)
        video.i, video.crcs = 0, [zlib.crc32(k) for k in ks]

        def tape(n, t, f):
            if t < live.get("t", 1e18):
                return
            video.put(ks[video.i % len(ks)], video.i, t - t0)
            video.i += 1
        tap.append(tape)
    if arm == "B":
        video = CutVideo(d / "video")                        # (PLAN-card-hunt step 4: the game window's K, cut)
        video.place(0.0, at)
        h = k32.OpenProcess(PROCESS_ALL, False, video.proc.pid)
        info["ffmpeg_affinity_inherited"] = hex(affinity(h))
        info["ffmpeg_priority_class"] = hex(k32.GetPriorityClass(h))
        info["ffmpeg_affinity"] = hex(affinity(h))

        def tape(n, t, f):                                   # CardTape.tap's cut, from the first timed frame on
            if t < live.get("t", 1e18):
                return
            video.cut(t - t0, f)
        tap.append(tape)

    class TapReader(Reader):                                 # the tap after serve_card's own, on the reader's thread
        def __init__(self, fr, taps=()):
            super().__init__(fr, list(taps) + tap)
    source.Reader = TapReader
    lines = []
    me = k32.GetCurrentProcess()
    s0, c0, w0 = proc_times(me), cpu_times(cpus), time.perf_counter()
    try:
        rc = serve_card(d, cfg, seconds=seconds, frames=source_gen(frames, live), view=False, dash_prefix=None,
                        hands=None, maps=maps, rendezvous=d / "rendezvous.json", say=lambda m: (lines.append(m), print(m)))
    finally:
        source.Reader = Reader
    c1, s1, w1 = cpu_times(cpus), proc_times(me), time.perf_counter()
    info["rc"] = rc
    L = load_of(c0, c1)
    info["cpu_load_pct"] = {"all": round(float(L.mean()), 1), "P_threads_0_15": round(float(L[:16].mean()), 1),
                            "E_cores_16_19": round(float(L[16:].mean()), 1), "per_lp": [round(float(x)) for x in L]}
    info["python_cpu_s_per_s"] = round((s1 - s0) / (w1 - w0), 2)
    info["wall_s"] = round(w1 - w0, 1)
    if video is not None:
        meta = video.close()
        info["ffmpeg_cpu_s_per_s"] = round(proc_times(h) / (w1 - w0), 2)
        info["video"] = {x: meta.get(x) for x in ("frames", "dropped", "queue_max", "error", "put_ms", "bytes")}
        info["video"]["given"] = video.i
        info["readback"] = check(d / "video", video.crcs if arm == "B" else
                                  [video.crcs[i % len(video.crcs)] for i in range(video.i)])
        for p in (d / "video").glob("frames_*.mkv"):
            p.unlink()
        k32.CloseHandle(h)
    runs = sorted(d.glob("*_card_*/numbers.json"))
    info["runs"] = [str(p.parent) for p in runs]
    nums = [json.loads(p.read_text(encoding="utf-8")) for p in runs]
    if nums:
        n = max(nums, key=lambda x: x.get("looks", 0))
        info["numbers"] = {x: n.get(x) for x in ("map", "status", "seconds", "looks", "lost_tag", "tick", "total", "age",
                                                 "over_33", "total_over_33", "gc")}
        good = n["looks"] - n["lost_tag"]
        info["late_pct"] = {"over_33": round(100 * n["over_33"] / max(good, 1), 3),
                            "total_over_33": round(100 * n["total_over_33"] / max(good, 1), 3),
                            "total_over_33_of_all_looks": round(100 * n["total_over_33"] / max(n["looks"], 1), 3)}
        info["card_beat"] = {x: n["card"].get(x) for x in ("n", "fps", "missing", "gap_ms")}
    (d / "arm.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    return info


def check(vdir: Path, crcs, n: int = 120) -> dict:
    """The first `n` frames of the video (K, tools/perc/frames.py) against the CRCs given, read in order."""
    sys.path.insert(0, str(ROOT / "tools" / "perc"))
    import frames as fr
    files = sorted(vdir.glob("frames_*.mkv"))
    if not files:
        return {"files": 0}
    v = fr.Video(vdir)
    ok = sum(int(zlib.crc32(np.ascontiguousarray(v.frame(i))) == crcs[i]) for i in range(min(n, len(crcs), len(v))))
    total = len(v)
    v.close()
    return {"files": len(files), "checked": min(n, len(crcs)), "crc_match": ok, "stream_frames": int(total)}


def main():
    global Reader, E_MASK
    ap = argparse.ArgumentParser()
    ap.add_argument("--rec", type=Path, default=REC)
    ap.add_argument("--start", type=int, default=3000)
    ap.add_argument("--order", default="A,B,A,B")
    ap.add_argument("--seconds", type=float, default=120.0)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--character", default="Neuralz")
    a = ap.parse_args()
    from neuro.procperf import prefer_performance, cpu_classes
    said = prefer_performance()
    print(said)
    sys.setswitchinterval(0.0005)
    ctypes.WinDLL("user32").SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    cls = cpu_classes()
    E_MASK = sum(1 << i for i, c in cls if c == min(c for _, c in cls))
    from neuro.profile import set_active
    set_active(a.character)
    from neuro.config import Config
    from neuro.card import source
    from neuro.card.live import Maps
    Reader = source.Reader
    cfg = Config()
    a.out.mkdir(parents=True, exist_ok=True)
    t = time.perf_counter()
    frames, at = preload(a.rec, a.start)
    print(f"preloaded {len(frames)} frames in {time.perf_counter() - t:.1f} s; the window at {at}")
    maps = Maps(cfg, print)
    me = k32.GetCurrentProcess()
    summary = {"rec": str(a.rec), "frames": [a.start, a.start + 599], "window": at, "seconds": a.seconds,
               "procperf": said, "python_affinity": hex(affinity(me)), "cpu_classes": cls, "E_mask": hex(E_MASK),
               "bot_fps": cfg.perception.bot_fps, "arms": []}
    for k, arm in enumerate(a.order.split(",")):
        info = run_arm(arm.strip(), k, frames, cfg, maps, a.seconds, a.out, len(cls), at)
        summary["arms"].append(info)
        (a.out / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
        print(json.dumps({x: info.get(x) for x in ("arm", "late_pct", "video", "cpu_load_pct")}, default=str)[:600])
        time.sleep(3)


Reader = None

if __name__ == "__main__":
    main()
