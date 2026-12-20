"""What it costs the card's owner to put each frame's game cut into the dashboard's `frame` block, per form, and what the
dashboard then does with it (PLAN-dashboard, card mode; offline: recorded card frames from RAM, the card is not opened).

Forms (each timed as "raw 1920x1080 YUYV frame in hand + the window's (x0, y0) -> the bytes are in the shared block",
inside the block's seqlock):
  raw_cut         cut() (a contiguous copy) then np.copyto into a raw block (768 x 1368 x 2)
  raw_slice       np.copyto from the frame's slice straight into the raw block
  cv2_dst         cv2.cvtColor(COLOR_YUV2BGR_YUY2) of the 1366-wide slice straight into the BGR block (even x0 only)
  cv2_scratch     cvtColor of the 1368-wide slice into a scratch buffer, then the aligned 1366 copied into the block
  cv2_*_1t        the same with cv2.setNumThreads(1)
  model_cpu       space.k_of + Card(dev="cpu").to_bgr, then copied (the model on the CPU)
  model_gpu       the cut uploaded, K made as CardPerceiver._to_k does, to_bgr_gpu, downloaded to pinned memory, copied
  bgr_copy        a BGR picture already in hand (cycled over 32 different ones) copied with Publisher.frame
The dashboard's side: Reader.frame() (BGR block), the same seqlock copy of the raw block, raw -> BGR with cv2 into a
preallocated buffer (after the copy, or straight out of the block). Colour: cv2 and model_cpu against the GPU model on
200 frames, and one PNG crop. Contention: the forms again beside a GIL-holding pure-Python thread (switchinterval
0.0005 as live.py sets) and beside a numpy/cv2 thread that releases the GIL; then pinned to the performance cores.
Pace: a 60 a second producer thread (frames from RAM) and a consumer thread doing the form: arrival -> in the block, and
frames skipped.

    .venv\\Scripts\\python.exe tools\\dash\\card\\cut_cost.py [--run DIR] [--start N] [--frames 650] [--no-gpu]
Output: F:\\dev\\maple-corpus\\work\\dashboard-plan\\card-first\\cut_cost\\cut_cost.json, colour_crop.png
"""
from __future__ import annotations

import argparse
import ctypes
import json
import sys
import threading
import time
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from neuro.card import space                                  # noqa: E402
from neuro.card.perceiver import cut                          # noqa: E402
from neuro.card.record import Tape                            # noqa: E402
from neuro.dash import channel                                # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\dashboard-plan\card-first\cut_cost")
PREFIX = "neuro.dash.cardfirst-test"
RAW_SHAPE = (space.H, space.W + 2, 2)
WARM = 50


def stats(ms):
    a = np.asarray(ms, float)
    q = np.percentile(a, (0, 50, 90, 99, 100))
    over2, over5 = np.nonzero(a > 2)[0], np.nonzero(a > 5)[0]
    return {"n": int(a.size), "min": round(q[0], 3), "p50": round(q[1], 3), "p90": round(q[2], 3),
            "p99": round(q[3], 3), "max": round(q[4], 3), "mean": round(float(a.mean()), 3),
            "over_2ms": int(over2.size), "over_5ms": int(over5.size), "over_2ms_at": over2.tolist()[:40]}


# ------------------------------------------------------------------------------------------------ the blocks
class RawBlock:
    def __init__(self):
        self.blk = channel.Block(PREFIX + ".rawframe", channel.HDR + int(np.prod(RAW_SHAPE)), create=True)
        self.blk.init(time.perf_counter_ns(), seqlock=True)
        self.img = np.ndarray(RAW_SHAPE, np.uint8, self.blk.buf, channel.HDR)
        self.h = self.blk.h


class Forms:
    def __init__(self, pub: channel.Publisher, raw: RawBlock, x0: int, y0: int, gpu=None):
        self.pub, self.raw, self.x0, self.y0 = pub, raw, x0, y0
        self.e, self.o = x0 & ~1, x0 & 1
        self.scratch = np.empty((space.H, space.W + 2, 3), np.uint8)
        self.fh = pub.b["frame"].h
        self.gpu = gpu
        self.tick = 0

    def _lock(self):
        self.fh[channel.W_SEQ] += 1

    def _unlock(self, h):
        self.tick += 1
        h[channel.W_TICK] = self.tick
        h[channel.W_TNS] = time.perf_counter_ns()
        h[channel.W_SEQ] += 1

    def raw_cut(self, f):
        c = cut(f, self.x0, self.y0)
        h = self.raw.h
        h[channel.W_SEQ] += 1
        np.copyto(self.raw.img, c)
        self._unlock(h)

    def raw_slice(self, f):
        h = self.raw.h
        h[channel.W_SEQ] += 1
        np.copyto(self.raw.img, f[self.y0:self.y0 + space.H, self.e:self.e + space.W + 2])
        self._unlock(h)

    def cv2_dst(self, f):
        assert self.o == 0
        self._lock()
        cv2.cvtColor(f[self.y0:self.y0 + space.H, self.x0:self.x0 + space.W], cv2.COLOR_YUV2BGR_YUY2, dst=self.pub.fimg)
        self._unlock(self.fh)

    def cv2_scratch(self, f):
        cv2.cvtColor(f[self.y0:self.y0 + space.H, self.e:self.e + space.W + 2], cv2.COLOR_YUV2BGR_YUY2, dst=self.scratch)
        self._lock()
        np.copyto(self.pub.fimg, self.scratch[:, self.o:self.o + space.W])
        self._unlock(self.fh)

    def model_cpu(self, f, card):
        bgr = card.to_bgr(space.k_of(f, self.x0, self.y0))
        self.pub.frame(bgr, self.tick + 1)
        self.tick += 1

    def model_gpu(self, f):
        g = self.gpu
        w = g.torch.from_numpy(cut(f, self.x0, self.y0)).to("cuda")
        uv = w[..., 1].reshape(w.shape[0], -1, 2).repeat_interleave(2, 1)
        k = g.torch.cat([w[..., :1], uv], 2)[:, self.o:self.o + space.W].contiguous()
        g.pin.copy_(g.card.to_bgr_gpu(k), non_blocking=True)
        g.torch.cuda.synchronize()
        self.pub.frame(g.pin_np, self.tick + 1)
        self.tick += 1

    def bgr_copy(self, img):
        self.tick += 1
        self.pub.frame(img, self.tick)


class Gpu:
    def __init__(self, x0):
        import torch
        self.torch = torch
        self.card = space.Card(x0, dev="cuda")
        self.pin = torch.zeros((space.H, space.W, 3), dtype=torch.uint8).pin_memory()
        self.pin_np = self.pin.numpy()

    def bgr(self, f, x0, y0):
        w = self.torch.from_numpy(cut(f, x0, y0)).to("cuda")
        uv = w[..., 1].reshape(w.shape[0], -1, 2).repeat_interleave(2, 1)
        k = self.torch.cat([w[..., :1], uv], 2)[:, (x0 & 1):(x0 & 1) + space.W].contiguous()
        return self.card.to_bgr_gpu(k).cpu().numpy()


def timed(fn, items, n, warm=WARM):
    ms = []
    c0 = None
    for i in range(warm + n):
        it = items[i % len(items)]
        if i == warm:
            c0 = time.process_time()
        a = time.perf_counter()
        fn(it)
        ms.append((time.perf_counter() - a) * 1000)
    cpu = (time.process_time() - c0) * 1000 / n
    s = stats(ms[warm:])
    s["process_cpu_ms_per_call"] = round(cpu, 3)
    return s, ms[warm:]


# ------------------------------------------------------------------------------------------------ contention
class Busy:
    def __init__(self, kind):
        self.kind, self.stop, self.count = kind, False, 0
        self.t = threading.Thread(target=self.run, daemon=True)

    def run(self):
        if self.kind == "gil":
            x = 0
            while not self.stop:
                for _ in range(1000):
                    x += 1
                self.count += 1
        else:                                                   # numpy / cv2 that release the GIL, memory-heavy
            a = np.random.randint(0, 255, (64, 1024, 1024), np.uint8)
            b = np.empty_like(a)
            img = np.random.randint(0, 255, (1080, 1920, 3), np.uint8)
            dst = np.empty_like(img)
            while not self.stop:
                np.copyto(b, a)
                cv2.GaussianBlur(img, (9, 9), 0, dst=dst)
                np.add(a[:16], 1, out=a[:16])
                self.count += 1

    def __enter__(self):
        self.t.start()
        time.sleep(0.3)
        return self

    def __exit__(self, *a):
        self.stop = True
        self.t.join()


def p_core_mask():
    """The logical processors of efficiency class > 0 (the P-cores), by GetSystemCpuSetInformation."""
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    n = ctypes.c_ulong(0)
    k.GetSystemCpuSetInformation(None, 0, ctypes.byref(n), None, 0)
    buf = ctypes.create_string_buffer(n.value)
    if not k.GetSystemCpuSetInformation(buf, n, ctypes.byref(n), None, 0):
        return None, {}
    raw, at, cls = buf.raw, 0, {}
    while at < n.value:
        size = int.from_bytes(raw[at:at + 4], "little")
        lpi, eff = raw[at + 14], raw[at + 18]
        cls[lpi] = eff
        at += size
    top = max(cls.values())
    mask = sum(1 << i for i, e in cls.items() if e == top)
    return mask, cls


def pin(mask):
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.GetCurrentProcess.restype = ctypes.c_void_p
    k.SetProcessAffinityMask.argtypes = (ctypes.c_void_p, ctypes.c_size_t)
    return bool(k.SetProcessAffinityMask(k.GetCurrentProcess(), mask))


# ------------------------------------------------------------------------------------------------ pace
def pace(form_fn, frames, n=600):
    """A producer thread hands out frames 60 a second (newest only, as source.Reader); a consumer thread waits for each
    and runs the form. -> arrival-to-done ms, frames the consumer never took."""
    state = {"newest": None, "n": 0, "stop": False}
    ev = threading.Event()

    def produce():
        t_next = time.perf_counter()
        for i in range(n + WARM):
            while time.perf_counter() < t_next:
                if t_next - time.perf_counter() > 0.002:
                    time.sleep(0.001)
            state["n"] += 1
            state["newest"] = (state["n"], time.perf_counter(), frames[i % len(frames)])
            ev.set()
            t_next += 1 / 60
        state["stop"] = True
        ev.set()

    lat, taken = [], []

    def consume():
        while not state["stop"]:
            ev.wait(0.1)
            ev.clear()
            got, state["newest"] = state["newest"], None
            if got is None:
                continue
            k, t, f = got
            form_fn(f)
            if k > WARM:
                lat.append((time.perf_counter() - t) * 1000)
                taken.append(k)

    tp, tc = threading.Thread(target=produce), threading.Thread(target=consume)
    tc.start(); tp.start(); tp.join(); tc.join()
    s = stats(lat)
    s["frames_offered"] = n
    s["frames_taken"] = len(taken)
    s["skipped"] = n - len(taken)
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default=r"F:\dev\maple-corpus\card\20261219_002407_card")
    ap.add_argument("--start", type=int, default=6000)
    ap.add_argument("--frames", type=int, default=650)
    ap.add_argument("--no-gpu", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    sys.setswitchinterval(0.0005)
    res = {"run": a.run, "start": a.start, "cv2": cv2.__version__, "numpy": np.__version__,
           "cv2_threads": cv2.getNumThreads(), "switchinterval": sys.getswitchinterval()}

    tape = Tape(Path(a.run))
    x0, y0 = tape.window(a.start)
    res["window"] = [x0, y0]
    t0 = time.perf_counter()
    frames = []
    for i in range(a.start, a.start + a.frames):
        f = tape.raw(0, i)
        if f is not None:
            frames.append(np.ascontiguousarray(f))
    tape.close()
    res["frames_loaded"] = len(frames)
    print(f"loaded {len(frames)} frames in {time.perf_counter() - t0:.1f} s, window {x0},{y0}", flush=True)
    N = len(frames) - WARM

    pub = channel.Publisher(prefix=PREFIX)
    pub.want_frame = True
    raw = RawBlock()
    gpu = None if a.no_gpu else Gpu(x0)
    gpu_odd = None if a.no_gpu else Gpu(x0 + 1)
    F = Forms(pub, raw, x0, y0, gpu)
    Fodd = Forms(pub, raw, x0 + 1, y0, gpu_odd)
    rows, series = {}, {}

    def row(name, fn, items, n=N):
        s, ms = timed(fn, items, n)
        rows[name] = s
        series[name] = [round(x, 4) for x in ms]
        print(f"{name:40s} n={s['n']:4d} min {s['min']:.3f} p50 {s['p50']:.3f} p99 {s['p99']:.3f} max {s['max']:.3f}"
              f" >2 {s['over_2ms']} >5 {s['over_5ms']} cpu {s['process_cpu_ms_per_call']:.2f}", flush=True)

    # ---- colour first (also builds the in-hand BGR pictures for bgr_copy)
    col = {}
    if gpu is not None:
        scratch = np.empty((space.H, space.W + 2, 3), np.uint8)
        card_cpu = space.Card(x0, dev="cpu")
        acc = {"cv2": [], "model_cpu": []}
        hand = []
        for i in range(200):
            f = frames[i * len(frames) // 200]
            ref = gpu.bgr(f, x0, y0).astype(np.int16)
            if len(hand) < 32:
                hand.append(ref.astype(np.uint8))
            cv2.cvtColor(f[y0:y0 + space.H, x0:x0 + space.W], cv2.COLOR_YUV2BGR_YUY2, dst=scratch[:, :space.W])
            d = np.abs(scratch[:, :space.W].astype(np.int16) - ref)
            acc["cv2"].append((d.reshape(-1, 3).mean(0), d.reshape(-1, 3).max(0), (d.max(2) > 8).mean(),
                               (d.max(2) > 3).mean()))
            if i % 10 == 0:
                d2 = np.abs(card_cpu.to_bgr(space.k_of(f, x0, y0)).astype(np.int16) - ref)
                acc["model_cpu"].append((d2.reshape(-1, 3).mean(0), d2.reshape(-1, 3).max(0), (d2.max(2) > 8).mean(),
                                         (d2.max(2) > 3).mean()))
            if i == 100:
                Y, X = 380, 300
                m = ref[Y:Y + 300, X:X + 400].astype(np.uint8)
                c = scratch[Y:Y + 300, X:X + 400].copy()
                diff = np.clip(np.abs(c.astype(np.int16) - m) * 8, 0, 255).astype(np.uint8)
                sep = np.full((300, 6, 3), 255, np.uint8)
                cv2.imwrite(str(OUT / "colour_crop.png"), np.hstack([m, sep, c, sep, diff]))
                res["png"] = {"path": str(OUT / "colour_crop.png"), "frame": a.start + i * len(frames) // 200,
                              "crop_xywh": [X, Y, 400, 300], "panels": "GPU model | cv2 YUY2 | |diff| x 8"}
        for k, v in acc.items():
            col[k] = {"n_frames": len(v),
                      "mean_abs_BGR": [round(float(x), 3) for x in np.mean([r[0] for r in v], 0)],
                      "max_abs_BGR": [int(x) for x in np.max([r[1] for r in v], 0)],
                      "share_px_over_8": round(float(np.mean([r[2] for r in v])), 5),
                      "share_px_over_8_max_frame": round(float(np.max([r[2] for r in v])), 5),
                      "share_px_over_3": round(float(np.mean([r[3] for r in v])), 5)}
        # odd parity: cv2 scratch-aligned vs the GPU model of x0 + 1
        v = []
        for i in range(0, 200, 10):
            f = frames[i * len(frames) // 200]
            ref = gpu_odd.bgr(f, x0 + 1, y0).astype(np.int16)
            cv2.cvtColor(f[y0:y0 + space.H, x0:x0 + space.W + 2], cv2.COLOR_YUV2BGR_YUY2, dst=scratch)
            d = np.abs(scratch[:, 1:1 + space.W].astype(np.int16) - ref)
            v.append((d.reshape(-1, 3).mean(0), d.reshape(-1, 3).max(0), (d.max(2) > 8).mean()))
        col["cv2_odd_parity"] = {"n_frames": len(v),
                                 "mean_abs_BGR": [round(float(x), 3) for x in np.mean([r[0] for r in v], 0)],
                                 "max_abs_BGR": [int(x) for x in np.max([r[1] for r in v], 0)],
                                 "share_px_over_8": round(float(np.mean([r[2] for r in v])), 5)}
        res["colour_vs_gpu_model"] = col
        print(json.dumps(col, indent=1), flush=True)
    else:
        hand = [np.ascontiguousarray(cv2.cvtColor(frames[i][y0:y0 + space.H, x0:x0 + space.W],
                                                  cv2.COLOR_YUV2BGR_YUY2)) for i in range(32)]

    # ---- the owner's forms, idle
    row("raw_cut", F.raw_cut, frames)
    row("raw_slice", F.raw_slice, frames)
    row("cv2_dst (even x0)", F.cv2_dst, frames)
    row("cv2_scratch (even x0)", F.cv2_scratch, frames)
    row("cv2_scratch (odd x0)", Fodd.cv2_scratch, frames)
    row("bgr_copy", F.bgr_copy, hand)
    nt = cv2.getNumThreads()
    cv2.setNumThreads(1)
    row("cv2_dst_1t (even x0)", F.cv2_dst, frames)
    row("cv2_scratch_1t (odd x0)", Fodd.cv2_scratch, frames)
    cv2.setNumThreads(nt)
    card_cpu = space.Card(x0, dev="cpu")
    row("model_cpu", lambda f: F.model_cpu(f, card_cpu), frames, n=60)
    if gpu is not None:
        row("model_gpu", F.model_gpu, frames, n=300)

    # ---- the dashboard's side
    rd = channel.Reader(prefix=PREFIX)
    assert rd.attach()
    rsrc = raw.img
    rdst = np.empty(RAW_SHAPE, np.uint8)
    bgr8 = np.empty((space.H, space.W + 2, 3), np.uint8)
    dash = {}

    def dash_row(name, write, read, items):
        ms = []
        for i in range(WARM + N):
            write(items[i % len(items)])
            a0 = time.perf_counter()
            read()
            if i >= WARM:
                ms.append((time.perf_counter() - a0) * 1000)
        dash[name] = stats(ms)
        s = dash[name]
        print(f"DASH {name:35s} n={s['n']} min {s['min']:.3f} p50 {s['p50']:.3f} p99 {s['p99']:.3f} max {s['max']:.3f}",
              flush=True)

    def read_bgr():
        assert rd.frame() is not None

    def read_raw():
        h = raw.h
        s0 = int(h[channel.W_SEQ])
        np.copyto(rdst, rsrc)
        assert int(h[channel.W_SEQ]) == s0 and not s0 & 1

    def read_raw_conv():
        read_raw()
        cv2.cvtColor(rdst, cv2.COLOR_YUV2BGR_YUY2, dst=bgr8)

    def conv_from_block():
        h = raw.h
        s0 = int(h[channel.W_SEQ])
        cv2.cvtColor(rsrc, cv2.COLOR_YUV2BGR_YUY2, dst=bgr8)
        assert int(h[channel.W_SEQ]) == s0

    def conv_only():
        cv2.cvtColor(rdst, cv2.COLOR_YUV2BGR_YUY2, dst=bgr8)

    dash_row("read BGR block (Reader.frame)", F.bgr_copy, read_bgr, hand)
    dash_row("read raw block (seqlock copy)", F.raw_slice, read_raw, frames)
    dash_row("read raw + cv2 to BGR", F.raw_slice, read_raw_conv, frames)
    dash_row("cv2 to BGR straight from block", F.raw_slice, conv_from_block, frames)
    cv2.setNumThreads(1)
    dash_row("read raw + cv2 to BGR, 1 thread", F.raw_slice, read_raw_conv, frames)
    cv2.setNumThreads(nt)
    rd.close()

    # ---- contention, then pinned
    main_forms = [("raw_slice", F.raw_slice, frames), ("cv2_dst (even x0)", F.cv2_dst, frames),
                  ("cv2_scratch (odd x0)", Fodd.cv2_scratch, frames), ("bgr_copy", F.bgr_copy, hand)]
    cont = {}
    for kind in ("gil", "numpy"):
        with Busy(kind) as b:
            for name, fn, items in main_forms:
                row(f"{name} | beside {kind}", fn, items)
            cont[kind] = {"busy_iterations": b.count}
    mask, cls = p_core_mask()
    res["efficiency_class_by_logical_cpu"] = cls
    res["p_core_mask"] = hex(mask) if mask else None
    pinned = bool(mask) and pin(mask)
    res["pinned"] = pinned
    if pinned:
        for name, fn, items in main_forms:
            row(f"{name} | pinned P", fn, items)
        for kind in ("gil", "numpy"):
            with Busy(kind):
                for name, fn, items in main_forms:
                    row(f"{name} | pinned P, beside {kind}", fn, items)
        pin((1 << 20) - 1)

    # ---- pace: 60 a second producer, the form on a consumer thread
    pc = {}
    for name, fn in (("nothing", lambda f: None), ("raw_slice", F.raw_slice), ("cv2_dst", F.cv2_dst),
                     ("bgr_copy_of_cut_cv2", F.cv2_scratch)):
        pc[name] = pace(fn, frames)
        s = pc[name]
        print(f"PACE {name:20s} lat p50 {s['p50']:.3f} p99 {s['p99']:.3f} max {s['max']:.3f} skipped {s['skipped']}",
              flush=True)
    with Busy("gil"):
        for name, fn in (("nothing | beside gil", lambda f: None), ("cv2_dst | beside gil", F.cv2_dst)):
            pc[name] = pace(fn, frames)
            s = pc[name]
            print(f"PACE {name:20s} lat p50 {s['p50']:.3f} p99 {s['p99']:.3f} max {s['max']:.3f} skipped {s['skipped']}",
                  flush=True)

    res["bytes"] = {"raw_block": int(np.prod(RAW_SHAPE)), "bgr_block": int(np.prod(channel.FRAME_SHAPE))}
    res["owner"], res["dashboard"], res["contention"], res["pace"] = rows, dash, cont, pc
    (OUT / "cut_cost.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    (OUT / "cut_cost_series.json").write_text(json.dumps(series), encoding="utf-8")
    pub.close()
    raw.blk.close()
    print("wrote", OUT / "cut_cost.json")


if __name__ == "__main__":
    main()
