"""Letter d, part 1: how the simulator's picture is best drawn. The same 600 pictures (10 s) of the same run on each map, drawn
    raster   (a) QPainter on a QImage, no GPU
    gl       (b) QPainter on an OpenGL framebuffer (offscreen), sprites by drawPixmapFragments; timed to glFinish
twice: `played` as the run gave them (Hand's play), `full` with 40 mobs in the picture and 10 numbers. One process; the PC's load is written beside each row.
    python tools/sim/d_bench.py cmds                     the runs -> d/bench/<map>_<case>.pkl (idle priority)
    python tools/sim/d_bench.py draw raster|gl MAP CASE  -> a row of d/bench.jsonl: ms a picture, CPU ms a picture, start-up, GPU use at 60 pictures a second for 5 s
    python tools/sim/d_bench.py same                     raster against gl, pixel by pixel, 60 pictures a map -> d/same.json
    python tools/sim/d_bench.py video x264|nvenc PRESET THREADS MAP   the 600 pictures as a video through ffmpeg -> a row of d/video.jsonl
    python tools/sim/d_bench.py profile MAP               where a whole second goes: world, commands, drawing"""
import ctypes
import json
import os
import pickle
import random
import subprocess
import sys
import time
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen" if "gl" not in sys.argv and "same" not in sys.argv else "windows"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import d_draw as P  # noqa: E402
import d_world as D  # noqa: E402

OUT = P.OUT
B = OUT / "bench"
N = 600
k32 = ctypes.windll.kernel32


def prio(c: int) -> None:
    k32.SetPriorityClass(ctypes.c_void_p(-1), c)


class Load:
    """The whole PC's CPU use between two looks, % (this process counted)."""

    def __init__(self):
        self.a = self._t()

    @staticmethod
    def _t():
        v = [ctypes.c_ulonglong() for _ in range(3)]
        k32.GetSystemTimes(*(ctypes.byref(x) for x in v))
        return [x.value for x in v]

    def pct(self) -> float:
        i, k, u = (b - a for a, b in zip(self.a, self._t()))
        return round(100 * (1 - i / max(1, k + u)), 1)


def art(mp: str):
    s = D.PlaySetup("Beeperz", D.MAPS[mp])
    return s, P.Art(s)


def cmds() -> None:
    prio(0x40)
    B.mkdir(exist_ok=True)
    for mp in D.MAPS:
        s, a = art(mp)
        w, r = D.Play(s).reset(5), random.Random(1)
        h = D.Hand(w, 5)
        for i in range(60 * 25):
            h.step(i / 60)
        base = [(k, ("move" if "move" in a.mob[k] else "stand")) for k in a.mob]
        fake = [(*r.choice(base), r.uniform(60, 1300), r.uniform(80, 660), r.choice((-1, 1)), r.uniform(-90, 90), r.random()) for _ in range(40)]
        play, full, n = [], [], []
        for i in range(N):
            t = 25 + i / 60
            h.step(t)
            c = a.compose(w)
            play.append(c)
            n.append(sum(q[0] == "s" for q in c))
            here = sum(0 < w._at(m, t) - w.camera.x < 1366 and 0 < w._y(m, t) - w.camera.y < 700 for m in w.mobs.values())
            more = []
            for k, an, x, y, f, v, u in fake[:max(0, 40 - here)]:
                fr, cum = a.mob[k][an]
                sp, ox, oy = fr[a._frame(cum, t + u)][0][f]
                X = int((x + v * (t - 25)) % 1366)
                more += [("s", sp, X - ox, int(y) - oy, 1.0), ("s", a.meters[20], X - 26, int(y) - 80, 1.0)]
            for q in range(10):
                a._number(more, 100 + 120 * q, 200 + 30 * (q % 5) - (31 * t) % 30, 100 + 37 * q + i % 100, "red" if q % 5 else "cri", 1.0 if q % 2 else 0.6)
            full.append(c + more)
        for name, v in (("played", play), ("full", full)):
            (B / f"{mp}_{name}.pkl").write_bytes(pickle.dumps(v))
        print(mp, "sprites a picture: played p50", np.median(n), "full", np.median([sum(q[0] == "s" for q in c) for c in full]), "planes", len([q for q in play[0] if q[0] == "p"]))


def gpu() -> tuple:
    q = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,power.draw", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout.strip().split(",")
    return tuple(float(v) for v in q)


def way(kind: str, a):
    from PySide6.QtGui import QGuiApplication
    app = QGuiApplication.instance() or QGuiApplication([])
    t = time.perf_counter()
    r = P.Raster(a) if kind == "raster" else P.Gl(a)
    r.app = app
    return r, time.perf_counter() - t


def draw(kind: str, mp: str, case: str) -> None:
    g0 = [gpu() for _ in range(4)]
    s, a = art(mp)
    v = pickle.loads((B / f"{mp}_{case}.pkl").read_bytes())
    r, start = way(kind, a)
    t = time.perf_counter()
    r.draw(v[0]), r.finish()
    first = time.perf_counter() - t
    prio(0x20)
    load, c0, ms = Load(), time.process_time(), []
    for c in v:
        t = time.perf_counter()
        r.draw(c), r.finish()
        ms.append((time.perf_counter() - t) * 1000)
    cpu = (time.process_time() - c0) / N * 1000
    busy = load.pct()
    # 5 s at 60 pictures a second: the GPU's use and memory
    p = subprocess.Popen(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,power.draw", "--format=csv,noheader,nounits", "-lms", "250"], stdout=subprocess.PIPE, text=True) if kind == "gl" else None
    c1, t0 = time.process_time(), time.perf_counter()
    for i in range(300):
        r.draw(v[i]), r.finish()
        time.sleep(max(0.0, t0 + (i + 1) / 60 - time.perf_counter()))
    paced = (time.process_time() - c1) / (time.perf_counter() - t0)
    g = None
    if p:
        p.terminate()
        g = np.array([[float(x) for x in q.split(",")] for q in p.stdout.read().strip().splitlines()[2:] if q.count(",") == 2])
    prio(0x40)
    ms = np.array(ms)
    row = dict(way=kind, map=mp, case=case, p50=round(float(np.median(ms)), 2), p99=round(float(np.percentile(ms, 99)), 2), max=round(float(ms.max()), 2), cpu_ms_a_picture=round(cpu, 2), core_share_at_60=round(paced * 100, 1),
               start_s=round(start, 2), first_ms=round(first * 1000, 1), pc_load=busy, gpu_before=[round(float(q), 1) for q in np.median(np.array(g0), 0)],
               gpu_at_60=None if g is None or not len(g) else dict(util_p50=float(np.median(g[:, 0])), util_max=float(g[:, 0].max()), mem_mb=float(np.median(g[:, 1])), watt=float(np.median(g[:, 2]))), textures_mb=round(getattr(r, "mb", 0), 0))
    print(row)
    with open(OUT / "bench.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")


def same() -> None:
    out = {}
    for mp in D.MAPS:
        s, a = art(mp)
        r, _ = way("raster", a)
        g, _ = way("gl", a)
        v = pickle.loads((B / f"{mp}_full.pkl").read_bytes())
        d = []
        for c in v[::10]:
            x = P.bgr(r.draw(c)).astype(int)
            g.draw(c)
            d.append(np.abs(x - P.bgr(g.image()).astype(int)).max(2))
        d = np.array(d)
        out[mp] = dict(pictures=len(d), equal=round(float((d == 0).mean()), 4), within_1=round(float((d <= 1).mean()), 5), within_3=round(float((d <= 3).mean()), 5), max=int(d.max()), over_8_px_a_picture=float((d > 8).sum() / len(d)))
        print(mp, out[mp])
    (OUT / "same.json").write_text(json.dumps(out, indent=1))


def video(enc: str, preset: str, threads: str, mp: str) -> None:
    s, a = art(mp)
    r, _ = way("raster", a)
    v = pickle.loads((B / f"{mp}_played.pkl").read_bytes())
    f = B / f"{mp}_{enc}_{preset}.mp4"
    args = ["-c:v", "libx264", "-preset", preset, "-crf", "18", "-threads", threads] if enc == "x264" else ["-c:v", "h264_nvenc", "-preset", preset, "-cq", "19"]
    g0 = gpu()
    prio(0x20)
    load, c0, t0 = Load(), time.process_time(), time.perf_counter()
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr0", "-s", f"{P.VW}x{P.VH}", "-r", "60", "-i", "-", *args, "-pix_fmt", "yuv420p", str(f)], stdin=subprocess.PIPE)
    use, n = [], 1800
    for i in range(n):                                                          # (30 s of pictures: the 600 there, back and there again)
        q = r.draw(v[i % N if (i // N) % 2 == 0 else N - 1 - i % N])
        p.stdin.write(q.constBits())
        if enc == "nvenc" and i % 300 == 150:
            use.append(gpu())
    p.stdin.close()
    p.wait()
    dt = time.perf_counter() - t0
    row = dict(encoder=enc, preset=preset, threads=threads, map=mp, pictures=n, per_s=round(n / dt, 1), mb_a_minute=round(f.stat().st_size / 1e6 * 60 / (n / 60), 1), pc_load=load.pct(), own_cpu_s=round(time.process_time() - c0, 2),
               fifteen_min={k: round(54000 / x / (n / dt) / 60, 1) for k, x in (("1x", 1), ("4x", 4), ("0.25x", .25))}, gpu_before=g0, gpu=use)
    prio(0x40)
    print(row)
    with open(OUT / "video.jsonl", "a", encoding="utf-8") as g:
        g.write(json.dumps(row) + "\n")


def profile(mp: str) -> None:
    s, a = art(mp)
    r, _ = way("raster", a)
    w, T = D.Play(s).reset(5), []
    h, pan = D.Hand(w, 5), P.Panel()
    prio(0x20)
    load = Load()
    for i in range(3600):
        q = [time.perf_counter()]
        h.step(i / 60)
        q.append(time.perf_counter())
        c = a.compose(w)
        q.append(time.perf_counter())
        z = pan.get(w, "Beeperz", mp, 5)
        q.append(time.perf_counter())
        r.draw(c, z)
        q.append(time.perf_counter())
        T.append(np.diff(q) * 1000)
    T = np.array(T)
    print(mp, "load", load.pct(), {k: (round(float(np.median(T[:, i])), 2), round(float(np.percentile(T[:, i], 99)), 2)) for i, k in enumerate(("world + keys", "commands", "status line", "draw"))}, "all p50", round(float(np.median(T.sum(1))), 2), "p99", round(float(np.percentile(T.sum(1), 99)), 2), "max", round(float(T.sum(1).max()), 2))


if __name__ == "__main__":
    {"cmds": cmds, "draw": draw, "same": same, "video": video, "profile": profile}[sys.argv[1]](*sys.argv[2:])
