"""How a 1920x1080 MJPEG feed from the MS2109 card ("USB Video") reaches Python, for a display panel (dashboard plan).

    python feed_bench.py METHOD --seconds 120 [--decode full|half|none] [--crop X,Y] [--tag NAME]

METHOD:
  cv2_dshow   cv2.VideoCapture(index, CAP_DSHOW), FOURCC MJPG, 1920x1080, 60 requested (cv2 decodes inside read())
  cv2_msmf    the same through CAP_MSMF
  ff_copy     ffmpeg -f dshow ... -c:v copy -f mjpeg pipe:  -> JPEG packets split on EOI, decoded here (--decode)
  ff_bgr      ffmpeg decodes to raw bgr24 on the pipe (whole frame, or --crop X,Y = a 1366x768 cut done by ffmpeg)

Per frame it records: the arrival time (perf_counter after the frame is complete in Python), the bytes (packets),
an exact-repeat hash (md5 of the packet, or of the decoded frame's every 4th pixel), the mean abs difference of a
240x135 gray thumbnail against the previous frame (0-255 scale), and the decode / read ms where measured.
CPU: GetProcessTimes of this process and of ffmpeg (if any) over the run; the whole machine's busy % by
GetSystemTimes, sampled every 5 s. Reads only: nothing is pressed or sent.

Output DIR/<method>[_tag].json (summary + per-frame rows) and DIR/<method>[_tag]_frames/ (a full frame every 10 s,
the first 300 packets of ff_copy for decode_bench.py).
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
import subprocess
import sys
import threading
import time
from ctypes import wintypes as w
from pathlib import Path

import cv2
import numpy as np

FFMPEG = r"C:\Program Files\ffmpeg\bin\ffmpeg.exe"
DEVICE = "video=USB Video"
W, H = 1920, 1080
HERE = Path(__file__).resolve().parent

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.OpenProcess.restype = w.HANDLE
k32.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
FT = w.FILETIME


def _ft(f: FT) -> float:
    return ((f.dwHighDateTime << 32) | f.dwLowDateTime) / 1e7


def proc_cpu(pid: int) -> float | None:
    """Kernel + user seconds of a process so far."""
    h = k32.OpenProcess(0x1000, False, pid)          # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return None
    a, b, c, d = FT(), FT(), FT(), FT()
    ok = k32.GetProcessTimes(h, ctypes.byref(a), ctypes.byref(b), ctypes.byref(c), ctypes.byref(d))
    k32.CloseHandle(h)
    return _ft(c) + _ft(d) if ok else None


def sys_times() -> tuple[float, float]:
    """(idle, kernel + user) seconds summed over all logical processors (kernel includes idle)."""
    i, k, u = FT(), FT(), FT()
    k32.GetSystemTimes(ctypes.byref(i), ctypes.byref(k), ctypes.byref(u))
    return _ft(i), _ft(k) + _ft(u)


class SysLoad(threading.Thread):
    def __init__(self, every=5.0):
        super().__init__(daemon=True)
        self.every, self.samples, self.stop = every, [], threading.Event()

    def run(self):
        last = sys_times()
        while not self.stop.wait(self.every):
            now = sys_times()
            di, dt = now[0] - last[0], now[1] - last[1]
            self.samples.append(round(100 * (1 - di / dt), 1) if dt > 0 else None)
            last = now


def thumb(img: np.ndarray) -> np.ndarray:
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    return cv2.resize(g, (240, 135), interpolation=cv2.INTER_AREA).astype(np.int16)


def ffmpeg_in() -> list[str]:
    if os.environ.get("FEED_TEST"):           # self-test without the card: a synthetic 60/s source, MJPEG-encoded
        return [FFMPEG, "-hide_banner", "-loglevel", "warning", "-re", "-f", "lavfi", "-i",
                f"testsrc2=size={W}x{H}:rate=60"] + (["-c:v", "mjpeg", "-q:v", "5"] if os.environ["FEED_TEST"] == "copy" else [])
    return [FFMPEG, "-hide_banner", "-loglevel", "warning", "-f", "dshow", "-vcodec", "mjpeg",
            "-video_size", f"{W}x{H}", "-framerate", "60", "-rtbufsize", "200M", "-fflags", "nobuffer",
            "-i", DEVICE]


def stderr_reader(proc, sink: list):
    for line in iter(proc.stderr.readline, b""):
        sink.append((time.perf_counter(), line.decode("utf-8", "replace").rstrip()))


def run(args) -> dict:
    method, seconds = args.method, args.seconds
    rows, keep, packets, ff_log = [], [], [], []
    ff = None
    prev_thumb = None
    next_keep = 0.0
    load = SysLoad()
    meta = {"method": method, "decode": args.decode, "crop": args.crop, "seconds_asked": seconds}

    def note(t, nbytes, h, img, dec_ms):
        nonlocal prev_thumb, next_keep
        d = None
        if args.lean:                       # the display path only: no thumbnail, no kept frames
            rows.append((round(t - t0, 5), nbytes, h, None, None if dec_ms is None else round(dec_ms, 3)))
            return
        if img is not None:
            th = thumb(img)
            if prev_thumb is not None and prev_thumb.shape == th.shape:
                d = round(float(np.abs(th - prev_thumb).mean()), 3)
            prev_thumb = th
            if t - t0 >= next_keep:
                keep.append((round(t - t0, 2), img.copy()))
                next_keep += 10.0
        rows.append((round(t - t0, 5), nbytes, h, d, None if dec_ms is None else round(dec_ms, 3)))

    if method.startswith("cv2"):
        api = cv2.CAP_DSHOW if method == "cv2_dshow" else cv2.CAP_MSMF
        # FOURCC must be passed at open (setting it afterwards left DSHOW on YUY2 at 10/s, run 1)
        cap = cv2.VideoCapture(args.index, api, [cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"),
                                                 cv2.CAP_PROP_FRAME_WIDTH, W, cv2.CAP_PROP_FRAME_HEIGHT, H,
                                                 cv2.CAP_PROP_FPS, 60])
        if not cap.isOpened():
            return {**meta, "error": "VideoCapture did not open (busy?)"}
        # no cap.set() after the open: setting the width again falls back to YUY2 at 10/s (cv2_probe.py)
        fcc = int(cap.get(cv2.CAP_PROP_FOURCC))
        meta["got"] = {"w": cap.get(cv2.CAP_PROP_FRAME_WIDTH), "h": cap.get(cv2.CAP_PROP_FRAME_HEIGHT),
                       "fps": cap.get(cv2.CAP_PROP_FPS),
                       "fourcc": "".join(chr((fcc >> (8 * i)) & 0xFF) for i in range(4)),
                       "backend": cap.getBackendName()}
        for _ in range(30):                              # warm-up, not counted
            cap.read()
        cpu0, s0 = proc_cpu(os.getpid()), sys_times()
        load.start()
        t0 = time.perf_counter()
        while time.perf_counter() - t0 < seconds:
            a = time.perf_counter()
            ok, img = cap.read()
            t = time.perf_counter()
            if not ok or img is None:
                rows.append((round(t - t0, 5), 0, "FAIL", None, round((t - a) * 1000, 3)))
                continue
            h = hashlib.md5(img[::4, ::4].tobytes()).hexdigest()[:12]
            note(t, img.nbytes, h, img, (t - a) * 1000)
        t1 = time.perf_counter()
        cpu1, s1 = proc_cpu(os.getpid()), sys_times()
        cap.release()
        ff_cpu = 0.0
    else:
        cmd = ffmpeg_in()
        if method == "ff_copy":
            cmd += ([] if os.environ.get("FEED_TEST") else ["-c:v", "copy"]) + (["-bsf:v", "mjpeg2jpeg"] if args.bsf else []) + \
                   ["-f", "mjpeg", "-flush_packets", "1", "pipe:1"]
        else:
            vf = []
            if args.crop:
                x, y = args.crop.split(",")
                vf = ["-vf", f"crop=1366:768:{x}:{y}"]
            cmd += vf + ["-fps_mode", "passthrough", "-pix_fmt", "bgr24", "-f", "rawvideo", "pipe:1"]
        meta["cmd"] = " ".join(cmd)
        ff = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                              bufsize=0)
        threading.Thread(target=stderr_reader, args=(ff, ff_log), daemon=True).start()
        out = ff.stdout
        fw, fh = (1366, 768) if (method == "ff_bgr" and args.crop) else (W, H)
        size = fw * fh * 3
        buf = bytearray()
        warm, started = 30, False
        cpu0 = s0 = ffc0 = None
        t0 = time.perf_counter()
        deadline = None
        n_bad = 0

        def start_clock():
            nonlocal cpu0, s0, ffc0, t0, deadline, started
            cpu0, s0, ffc0 = proc_cpu(os.getpid()), sys_times(), proc_cpu(ff.pid)
            load.start()
            t0 = time.perf_counter()
            deadline = t0 + seconds
            started = True

        while True:
            if started and time.perf_counter() >= deadline:
                break
            if method == "ff_bgr":
                frame = np.empty((fh, fw, 3), np.uint8)     # read straight into the frame: no extra copy
                mv, got = memoryview(frame).cast("B"), 0
                while got < size:
                    n = out.readinto(mv[got:])
                    if not n:
                        break
                    got += n
                if got < size:
                    break
                t = time.perf_counter()
                if not started:
                    warm -= 1
                    if warm <= 0:
                        start_clock()
                    continue
                note(t, size, hashlib.md5(frame[::4, ::4].tobytes()).hexdigest()[:12], frame, None)
            else:
                chunk = out.read(1 << 20)
                if not chunk:
                    break
                buf += chunk
                while True:
                    e = buf.find(b"\xff\xd9")
                    if e < 0:
                        break
                    pkt = bytes(buf[:e + 2])
                    del buf[:e + 2]
                    t = time.perf_counter()
                    if not pkt.startswith(b"\xff\xd8"):
                        n_bad += 1
                        continue
                    if not started:
                        warm -= 1
                        if warm <= 0:
                            start_clock()
                        continue
                    if len(packets) < 300:
                        packets.append(pkt)
                    img, dec = None, None
                    if args.decode != "none":
                        flag = cv2.IMREAD_COLOR if args.decode == "full" else cv2.IMREAD_REDUCED_COLOR_2
                        a = time.perf_counter()
                        img = cv2.imdecode(np.frombuffer(pkt, np.uint8), flag)
                        dec = (time.perf_counter() - a) * 1000
                        if img is None:
                            n_bad += 1
                    note(t, len(pkt), str(len(pkt)) if args.lean else hashlib.md5(pkt).hexdigest()[:12], img, dec)
                    if args.decode == "none" and time.perf_counter() - t0 >= next_keep:
                        keep.append((round(time.perf_counter() - t0, 2), pkt))
                        next_keep += 10.0
        t1 = time.perf_counter()
        cpu1, s1, ffc1 = proc_cpu(os.getpid()), sys_times(), proc_cpu(ff.pid)
        ff.kill()
        ff.wait(5)
        ff_cpu = (ffc1 - ffc0) if (ffc0 is not None and ffc1 is not None) else None
        meta["bad_packets"] = n_bad
        if not started:
            return {**meta, "error": "no frames (busy?)", "ffmpeg_log": ff_log[-20:]}

    load.stop.set()
    wall = t1 - t0
    ncpu = os.cpu_count()
    py_cpu = cpu1 - cpu0
    sys_busy = 100 * (1 - (s1[0] - s0[0]) / (s1[1] - s0[1]))
    good = [r for r in rows if r[2] != "FAIL"]
    ts = np.array([r[0] for r in good])
    gaps = np.diff(ts) * 1000 if len(ts) > 1 else np.array([0.0])
    hashes = [r[2] for r in good]
    exact_rep = sum(1 for a, b in zip(hashes, hashes[1:]) if a == b)
    diffs = np.array([r[3] for r in good if r[3] is not None])
    dec = np.array([r[4] for r in good if r[4] is not None])

    def q(a, p):
        return round(float(np.percentile(a, p)), 3) if len(a) else None

    summ = {
        **meta, "wall_s": round(wall, 2), "frames": len(good), "fails": len(rows) - len(good),
        "fps": round(len(good) / wall, 2),
        "gap_ms": {"min": q(gaps, 0), "p1": q(gaps, 1), "p50": q(gaps, 50), "p99": q(gaps, 99), "max": q(gaps, 100),
                   "n_over_25": int((gaps > 25).sum()), "n_over_50": int((gaps > 50).sum()),
                   "n_under_8": int((gaps < 8).sum())},
        "exact_repeats": exact_rep,
        "thumb_diff": {"n": len(diffs), "n_lt_0.05": int((diffs < 0.05).sum()), "n_lt_0.5": int((diffs < 0.5).sum()),
                       "p50": q(diffs, 50), "max": q(diffs, 100)},
        "bytes_p50": q(np.array([r[1] for r in good]), 50),
        "dec_or_read_ms": {"n": len(dec), "min": q(dec, 0), "p50": q(dec, 50), "p99": q(dec, 99), "max": q(dec, 100)},
        "cpu": {"python_s": round(py_cpu, 2), "ffmpeg_s": None if ff_cpu is None else round(ff_cpu, 2),
                "path_pct_of_one_core": round(100 * (py_cpu + (ff_cpu or 0)) / wall, 1),
                "path_pct_of_machine": round(100 * (py_cpu + (ff_cpu or 0)) / wall / ncpu, 2),
                "logical_cpus": ncpu, "machine_busy_pct_whole_run": round(sys_busy, 1),
                "machine_busy_pct_5s_samples": load.samples},
        "ffmpeg_log": ff_log[-30:],
    }
    name = method + (f"_{args.tag}" if args.tag else "")
    od = Path(args.out) / f"{name}_frames"
    od.mkdir(parents=True, exist_ok=True)
    for t, x in keep:
        if isinstance(x, bytes):
            (od / f"t{t:07.2f}.jpg").write_bytes(x)
        else:
            cv2.imwrite(str(od / f"t{t:07.2f}.png"), x)
    if packets:
        pd = Path(args.out) / "packets"
        pd.mkdir(exist_ok=True)
        for i, p in enumerate(packets):
            (pd / f"{i:04d}.jpg").write_bytes(p)
    with open(Path(args.out) / f"{name}.json", "w", encoding="utf-8") as f:
        json.dump({"summary": summ, "rows": rows}, f)
    return summ


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("method", choices=["cv2_dshow", "cv2_msmf", "ff_copy", "ff_bgr"])
    ap.add_argument("--seconds", type=float, default=120)
    ap.add_argument("--decode", choices=["full", "half", "none"], default="full")
    ap.add_argument("--crop", default="")
    ap.add_argument("--bsf", action="store_true", help="ff_copy: insert Huffman tables (mjpeg2jpeg)")
    ap.add_argument("--index", type=int, default=0)
    ap.add_argument("--tag", default="")
    ap.add_argument("--lean", action="store_true", help="no md5 / thumbnail / kept frames: the bare read + decode cost")
    ap.add_argument("--out", default=str(HERE / "out"))
    args = ap.parse_args()
    Path(args.out).mkdir(parents=True, exist_ok=True)
    s = run(args)
    print(json.dumps(s, indent=1))
    return 0 if "error" not in s else 1


if __name__ == "__main__":
    sys.exit(main())
