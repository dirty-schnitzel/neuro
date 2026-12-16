"""Question 2: frames between processes through multiprocessing.shared_memory.

A writer process writes H x W x 3 uint8 frames at 30 a second into one shared buffer with a sequence counter
(a seqlock: the counter is odd while a write is under way, even when done). A reader process polls the counter
(1 ms sleep) and copies the newest frame. Torn frames are found by CONTENT, independently of the seqlock: every
frame is uniform (value = frame number % 251), so a copy whose sampled rows do not all hold one value is torn.
Runs with the seqlock check ON (reader retries a copy whose counter changed) and OFF (the reader takes the copy as
it is), to show the check is needed or not. CPU % per process = its own process_time per 1 s window (100 % = one
core). Output JSON in F:\\dev\\maple-corpus\\work\\dashboard-plan\\ui\\shm.json.

    python tools\\dash\\ui_shm.py [--seconds 30]
"""
import json
import struct
import sys
import time
from multiprocessing import Process, Queue, shared_memory
from pathlib import Path

import numpy as np

OUT = Path(r"F:\dev\maple-corpus\work\dashboard-plan\ui")
HDR = 64


def cpu_windows(samples):
    """samples: (wall, cpu) pairs -> list of CPU % per window."""
    out = []
    for (w0, c0), (w1, c1) in zip(samples, samples[1:]):
        out.append(100 * (c1 - c0) / (w1 - w0))
    return out


def writer(name, shape, seconds, q):
    shm = shared_memory.SharedMemory(name=name)
    seq = np.ndarray((1,), np.uint64, shm.buf, 0)
    frame = np.ndarray(shape, np.uint8, shm.buf, HDR)
    srcs = [np.full(shape, v, np.uint8) for v in range(251)]       # made before the clock starts
    period = 1 / 30
    t0 = time.perf_counter()
    nxt = t0
    n = 0
    copy_ms, late = [], 0
    cpu = [(time.perf_counter(), time.process_time())]
    while time.perf_counter() - t0 < seconds:
        nxt += period
        a = time.perf_counter()
        seq[0] += 1                                                    # odd: writing
        np.copyto(frame, srcs[n % 251])
        seq[0] += 1                                                    # even: done
        copy_ms.append((time.perf_counter() - a) * 1000)
        n += 1
        if time.perf_counter() - cpu[-1][0] >= 1:
            cpu.append((time.perf_counter(), time.process_time()))
        d = nxt - time.perf_counter()
        if d > 0:
            time.sleep(d)
        else:
            late += 1
    cpu.append((time.perf_counter(), time.process_time()))
    q.put({"role": "writer", "frames": n, "rate": n / (time.perf_counter() - t0), "late": late,
           "write_ms": copy_ms, "cpu": cpu_windows(cpu)})
    del seq, frame
    shm.close()


def reader(name, shape, seconds, seqlock, q):
    shm = shared_memory.SharedMemory(name=name)
    seq = np.ndarray((1,), np.uint64, shm.buf, 0)
    frame = np.ndarray(shape, np.uint8, shm.buf, HDR)
    dst = np.empty(shape, np.uint8)
    t0 = time.perf_counter()
    last = 0
    copy_ms, got, torn, retries, seen_odd = [], 0, 0, 0, 0
    lat = []
    cpu = [(time.perf_counter(), time.process_time())]
    while time.perf_counter() - t0 < seconds + 0.5:
        s0 = int(seq[0])
        if s0 == last or (seqlock and s0 & 1):
            if s0 & 1:
                seen_odd += 1
            time.sleep(0.001)
            if time.perf_counter() - cpu[-1][0] >= 1:
                cpu.append((time.perf_counter(), time.process_time()))
            continue
        a = time.perf_counter()
        np.copyto(dst, frame)
        b = time.perf_counter()
        s1 = int(seq[0])
        if seqlock and s1 != s0:
            retries += 1
            continue
        copy_ms.append((b - a) * 1000)
        got += 1
        last = s0
        smp = dst[::48, ::97]                                           # sampled grid incl. first rows
        tail = dst[-1, -64:]
        if smp.min() != smp.max() or tail.min() != smp.min():
            torn += 1
        if time.perf_counter() - cpu[-1][0] >= 1:
            cpu.append((time.perf_counter(), time.process_time()))
    cpu.append((time.perf_counter(), time.process_time()))
    q.put({"role": "reader", "frames": got, "torn": torn, "retries": retries, "odd_seen_polls": seen_odd,
           "copy_ms": copy_ms, "cpu": cpu_windows(cpu)})
    del seq, frame
    shm.close()


def pct(a, p):
    return round(float(np.percentile(a, p)), 3) if len(a) else None


def summary(xs):
    xs = np.asarray(xs, float)
    return {"n": int(len(xs)), "min": round(float(xs.min()), 3), "p50": pct(xs, 50), "p99": pct(xs, 99),
            "max": round(float(xs.max()), 3), "mean": round(float(xs.mean()), 3)}


def run(shape, seconds, seqlock):
    size = HDR + int(np.prod(shape))
    shm = shared_memory.SharedMemory(create=True, size=size)
    np.ndarray((1,), np.uint64, shm.buf, 0)[0] = 0
    q = Queue()
    w = Process(target=writer, args=(shm.name, shape, seconds, q))
    r = Process(target=reader, args=(shm.name, shape, seconds, seqlock, q))
    r.start()
    time.sleep(0.5)
    w.start()
    res = {q.get()["role"]: None for _ in ()}
    for _ in range(2):
        d = q.get()
        res[d["role"]] = d
    w.join()
    r.join()
    shm.close()
    shm.unlink()
    out = {"shape": list(shape), "seconds": seconds, "seqlock": seqlock}
    W_, R_ = res["writer"], res["reader"]
    out["writer"] = {"frames": W_["frames"], "rate": round(W_["rate"], 2), "late": W_["late"],
                     "write_ms": summary(W_["write_ms"]), "cpu_pct": summary(W_["cpu"])}
    out["reader"] = {"frames": R_["frames"], "torn": R_["torn"], "retries": R_["retries"],
                     "copy_ms": summary(R_["copy_ms"]), "cpu_pct": summary(R_["cpu"])}
    return out


def main():
    seconds = float(sys.argv[sys.argv.index("--seconds") + 1]) if "--seconds" in sys.argv else 30
    results = []
    for shape in [(768, 1366, 3), (1080, 1920, 3)]:
        for seqlock in (True, False):
            r = run(shape, seconds, seqlock)
            print(json.dumps(r))
            results.append(r)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "shm.json").write_text(json.dumps(results, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
