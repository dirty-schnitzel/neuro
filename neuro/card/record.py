"""`python -m neuro record --card [OUT]`: the second PC's game recorded through the MS2130, with the window the user plays
by and the keys the user plays through `neuro forward` (PLAN-card-perception step 1).

Started, it records at once; closing its window (or --seconds, or Ctrl+C with --no-view) ends it. One folder per
recording, OUT/<date_time>_card (OUT: the corpus' card\\ folder by default; never filed into maps\\ - the bank's
filing takes native 1366x768 pictures):
  frames_0000.mkv ...  every frame as the card sent it, lossless: the whole 1920 x 1080 desktop, H.264 lossless 4:2:2 =
                       the card's own planes, byte for byte (CardVideo: runtime/video.py's writer with its own encoder;
                       5-minute files; a full queue drops a frame and frames.jsonl says so - the window never waits)
  frames.jsonl         per frame: n (from 0), t = its arrival on the recording's clock (perf_counter - t0), "drop"
  window.jsonl         where the game window is: {"n", "t", "x", "y"} from frame n on, {"n", "t", "lost": true} when
                       the hotkey bar is not seen (source.Window: found by itself, followed when dragged)
  keys.jsonl           the keys played through `neuro forward`, the same clock (card/keys.py; written by forward)
  keys.json            forward's counts (no file: no forward ran)
  session.json         the facts of the day (runtime/session.py), video.json, log.txt (the numbers at the end)
  crc.npy              the CRC-32 of every frame as it came (frames.jsonl's order): what the read-back is checked by
  numbers.json         the numbers of log.txt's end (the beat, the video, the keys, the looks)
  looks.npy            with --looks HZ: (taken, frame n, its arrival) of a look at the newest frame HZ times a second -
                       the age a perception would see (the gate: none older than 34 ms at 30 a second)
tools/perc/frames.py reads it: `read(run, name)` gives the card picture K of the game window (Y, U, V: space.py), not
BGR; `Video.raw(i)` the frame's bytes as they came.

The dashboard (PLAN-dashboard.md D6, step 6b; share.py; `--no-dash`: none): the card's picture from the reader's first
tap; every line into its log ring; the phases "recording" (a recording runs from the start) and "recording ending",
then "gone"; `about`: card and the window's place. Its Rec stop and Exit (`rec_stop`, `quit`) both end the recording and
the program, as closing the window does; every other command is dropped with its line. numbers.json's `t0` = this
recording's t = 0 on perf_counter (the dashboard's click -> the first frame).

The window: neuro/card/view.py (the newest frame only, never the encoder's or the disk's pace). The process runs at
high priority, the encoder at below normal, as measured in PLAN-second-pc P4 (`card_view.py --record`: key -> screen
93.3 / 104.2 ms p50 / p90 against ffplay's 112.2 / 129.5).
"""
from __future__ import annotations

import json
import subprocess
import sys
import threading
import time
import zlib
from datetime import datetime
from pathlib import Path

import numpy as np

from ..runtime import session
from ..runtime.video import VideoWriter
from . import source
from ..dash.channel import PREFIX
from .keys import Announce
from .share import Share

BELOW_NORMAL = 0x4000
LOOK_OLD_S = 0.034                     # the gate: no look older than this at 30 a second


class CardVideo(VideoWriter):
    """runtime/video.py's writer for the card's raw frames: (H, W, 2) YUYV in, H.264 lossless yuv422p out (the planes
    as they came), the encoder below normal priority."""

    def __init__(self, out: Path, gop: int = 120, chunk: int = 60 * 300, ffmpeg: str = "ffmpeg", note: dict | None = None):
        super().__init__(out, w=source.W, h=source.H, fps=60, gop=gop, chunk=chunk, ffmpeg=ffmpeg,
                         note={"kind": "card", **(note or {})})
        self.shape = (source.H, source.W, 2)
        self.meta["cmd"] = self.card_cmd(0)[1:-1]
        self._write_meta()

    def card_cmd(self, start: int) -> list:
        w, h, fps, gop, chunk, ffmpeg, pattern = self._args
        return [ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                "-f", "rawvideo", "-pix_fmt", "yuyv422", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
                "-c:v", "libx264", "-preset", "ultrafast", "-qp", "0", "-pix_fmt", "yuv422p",
                "-g", str(gop), "-keyint_min", str(gop), "-sc_threshold", "0",
                "-f", "segment", "-segment_time", f"{chunk / fps:g}", "-segment_time_delta", f"{0.5 / fps:.4f}",
                "-reset_timestamps", "1",
                "-segment_start_number", str(start), str(Path(self.out) / pattern)]

    def _encoder(self, start: int):
        return subprocess.Popen(self.card_cmd(start), stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=self._err,
                                bufsize=0, creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0) | BELOW_NORMAL)


# ------------------------------------------------------------------------------------------------------- the numbers
def beat(t) -> dict:
    """Arrival times (s) -> how they lie on the card's 60-a-second beat. The frame's place on the beat counts a missing
    frame (a gap of two periods); the beat at each frame = a straight line through the frames of the 2 s around it (the
    card's clock wanders against this PC's by milliseconds over minutes: PLAN-second-pc P4's 5-minute run, +-8 ms
    against one line, +-1.3 ms against the 2 s one). -> fps, gaps, missing frames, the largest distance (ms) and the
    frames more than 2 ms off."""
    t = np.asarray(t, float)
    if len(t) < 3:
        return {"n": int(len(t))}
    g = np.diff(t)
    period = float(np.median(g))
    k = np.concatenate([[0.0], np.cumsum(np.maximum(1, np.rint(g / period)))])
    half = 60
    c = lambda a: np.concatenate([[0.0], np.cumsum(a)])          # noqa: E731
    S1, Sk, St, Skk, Skt = c(np.ones_like(k)), c(k), c(t - t[0]), c(k * k), c(k * (t - t[0]))
    i = np.arange(len(t))
    lo, hi = np.clip(i - half, 0, None), np.clip(i + half + 1, None, len(t))
    n, sk, st, skk, skt = (S[hi] - S[lo] for S in (S1, Sk, St, Skk, Skt))
    slope = (n * skt - sk * st) / (n * skk - sk * sk)
    icpt = (st - slope * sk) / n
    off = ((t - t[0]) - (icpt + slope * k)) * 1000
    return {"n": int(len(t)), "fps": float((len(t) - 1) / (t[-1] - t[0])), "missing": int(k[-1] - (len(t) - 1)),
            "gap_ms": [float(x) for x in np.percentile(g * 1000, (50, 99))] + [float(g.max() * 1000)],
            "off_max_ms": float(np.abs(off).max()), "off_over_2ms": int((np.abs(off) > 2).sum())}


def ages(looks) -> dict:
    a = np.array([lk[0] - lk[2] for lk in looks]) if len(looks) else np.zeros(0)
    if not len(a):
        return {"n": 0}
    return {"n": int(len(a)), "ms": [float(x) for x in np.percentile(a * 1000, (50, 99))] + [float(a.max() * 1000)],
            "over_34ms": int((a > LOOK_OLD_S).sum())}


# ------------------------------------------------------------------------------------------------------- recording
class Looks:
    """A look at the newest frame `hz` times a second, on its own thread (what a perception at that rate would get)."""

    def __init__(self, reader, hz: float):
        self.reader, self.dt, self.rows = reader, 1.0 / hz, []
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self._run, name="looks", daemon=True)
        self.thread.start()

    def _run(self):
        nxt = time.perf_counter()
        while not self.stop.is_set():
            nxt += self.dt
            left = nxt - time.perf_counter()
            if left > 0:
                time.sleep(left)
            got = self.reader.latest()
            if got is not None:
                self.rows.append((time.perf_counter(), got[0], got[1]))

    def close(self):
        self.stop.set()
        self.thread.join(2)


def record_card(out_root: Path, cfg=None, seconds: float = 0.0, frames=None, name: str = source.CARD, view: bool = True,
                x: int | None = None, y: int | None = None, borderless: bool = False, log: Path | None = None,
                looks_hz: float = 0.0, labels=(), say=None, gop: int = 120, chunk: int = 60 * 300,
                rendezvous: Path | None = None, dash_prefix: str | None = PREFIX) -> int:
    """One recording into OUT_ROOT/<date_time>_card until the window is closed, `seconds` passed or the source ended.
    `frames`: the source (default: the card `name`). `dash_prefix`: the dashboard's channel (share.py; None: none).
    Returns 0, or 1 when the card failed."""
    out = Path(out_root) / f"{datetime.now():%Y%m%d_%H%M%S}_card"
    out.mkdir(parents=True, exist_ok=True)
    t0, epoch = time.perf_counter(), time.time()
    logf = open(out / "log.txt", "w", buffering=1, encoding="utf-8")
    sh = None

    def tell(msg):                                        # (from the finder's thread too: the ring has a lock)
        line = f"{time.perf_counter() - t0:7.2f}s {msg}"
        (say or (lambda m: print(m.encode("ascii", "replace").decode(), flush=True)))(line)
        logf.write(line + "\n")
        if sh is not None:
            sh.link.log(line)

    facts = session.facts(cfg, "record --card", Path(__file__).resolve().parents[2] / "assets", labels,
                          {"kind": "card", "device": name}) if cfg is not None else {"v": session.V, "by": "record --card"}
    facts["inputs"] = {**facts.get("inputs", {}),
                       "keys.jsonl": "the keys played through `neuro forward`: t, key, down (neuro/card/keys.py)",
                       "frames.jsonl": "one line per card frame: n, t = its arrival, drop = not in the video",
                       "window.jsonl": "where the game window is from frame n on (x, y), or lost"}
    session.write(out, facts, epoch)
    video = CardVideo(out, gop=gop, chunk=chunk)
    arrivals, crcs, wlock = [], [], threading.Lock()
    wfile = open(out / "window.jsonl", "w", buffering=1, encoding="utf-8")

    def tape(n, t, f):
        arrivals.append(t)
        video.put(source.as_frame(f), n - 1, t - t0)
        crcs.append(zlib.crc32(f))                        # (the read-back check: zlib lets the GIL go meanwhile)

    def moved(n, t, at):
        sh = [round(x, 4) for x in finder.share] if at else None
        with wlock:
            rec = {"n": n - 1, "t": round(t - t0, 4), **({"x": at[0], "y": at[1], "bar": sh} if at else {"lost": True})}
            wfile.write(json.dumps(rec) + "\n")
        tell(f"the game window at {at} (frame {n - 1}; the hotkey bar's pixels as the model's: brightness {sh[0]:.3f}, "
             f"colour {sh[1]:.3f})" if at else f"the game window is not seen (frame {n - 1})")

    keys = Announce(out, t0, **({"path": rendezvous} if rendezvous else {}))
    sh = Share("record", tell, dash_prefix) if dash_prefix else None
    reader = source.Reader(frames if frames is not None else source.card_frames(name),
                           ([sh.tap] if sh else []) + [tape]).start()          # the dashboard's copy first (D6)
    finder = source.Window(reader, moved)
    if sh:
        sh.finder = finder
    finder.start()
    looks = Looks(reader, looks_hz) if looks_hz else None
    tell(f"recording the card -> {out}" + (" (the window: close it to end)" if view else ""))
    win = flip = None
    if view:
        from . import view as v
        win = v.Window("neuro record --card", x, y, borderless)
        flip = v.Flip(win.hwnd, False, True)
    shown, missed, last, rc, heard_at = [], 0, 0, 0, t0 + 1.0
    link = sh.link if sh is not None else None
    try:
        while not (win and win.closed):
            if link is not None and link.on:              # the dashboard's Rec stop and Exit: both end it (D6)
                sh.place()
                link.poll()
                why = next((f"stopped by the dashboard's {word}" for kind, word in (("rec_stop", "Rec stop"),
                            ("quit", "Exit")) if link.take(kind)), None)
                link.settle()                             # (any other command: dropped, with its line)
                if why:
                    tell(why)
                    break
            if win:
                win.wait(reader.event)
            else:
                source.k32.WaitForSingleObject(source.w.HANDLE(reader.event), 100)
            f = reader.take()
            if f is not None and flip:
                t1 = time.perf_counter()
                flip.show(f[2])
                missed += f[0] - last - 1
                last = f[0]
                shown.append((f[0], t1, time.perf_counter()))
            now = time.perf_counter()
            if heard_at and now > heard_at:
                heard_at = 0
                tell("your keys through `neuro forward` -> keys.jsonl" if keys.heard() else
                     "NO KEY LOG: `neuro forward` is not running (or is older than this recording's code) - "
                     "start it now if you play; its keys from then on are recorded")
            if reader.ended:
                if reader.error:
                    tell(f"the card: {reader.error}")
                    rc = 1
                break
            if seconds and now - t0 > seconds:
                break
    except KeyboardInterrupt:
        pass
    t_end = time.perf_counter()
    if link is not None:
        link.phase("recording ending", True)
    if looks:
        looks.close()                                 # before the reader: a look after its last frame is no look
    reader.close()
    finder.close()
    got = keys.end(t_end)
    meta = video.close()
    wfile.close()
    np.save(out / "crc.npy", np.array(crcs, np.uint32))
    b = beat(arrivals)
    tell(f"frames: {b.get('n', 0)}, {b.get('fps', 0):.3f} a second; gaps p50 / p99 / max "
         + " / ".join(f"{x:.2f}" for x in b.get("gap_ms", [])) + f" ms; missing {b.get('missing', 0)}")
    tell(f"the card's beat (a line through each 2 s): farthest frame {b.get('off_max_ms', 0):.2f} ms, "
         f"{b.get('off_over_2ms', 0)} over 2 ms")
    tell(video.summary(t_end - t0))
    if view:
        tell(f"the window: {len(shown)} frames shown, {missed} not shown (newer ones were there)")
    tell(f"the game window: {finder.searches} searches in {finder.looks} looks; at the end {finder.where}")
    tell(f"keys: {got['lines']} lines from neuro forward" if got else "keys: none (no `neuro forward` answered)")
    if looks:
        a = ages(looks.rows)
        np.save(out / "looks.npy", np.array(looks.rows))
        tell(f"looks at {looks_hz:g} a second: {a['n']}, the frame's age p50 / p99 / max "
             + " / ".join(f"{x:.1f}" for x in a.get("ms", [])) + f" ms, {a.get('over_34ms', 0)} older than 34 ms")
    summary = {"beat": b, "video": {k: meta.get(k) for k in ("frames", "dropped", "queue_max", "error")},
               "keys": got, "window": finder.where, "looks": ages(looks.rows) if looks else None,
               "shown": len(shown), "not_shown": missed,
               "t0": t0}                              # perf_counter at frames.jsonl's t = 0 (one clock for every process)
    (out / "numbers.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    if log:
        log.parent.mkdir(parents=True, exist_ok=True)
        np.savez(log, arrival=np.array(arrivals), shown=np.array(shown), crops=np.zeros(0), crop="")
    if sh:
        sh.close()                                    # (after the last line: it goes to the log ring too)
    logf.close()
    return rc if not meta.get("error") else 1


def main(a, cfg) -> int:
    """`record --card` from the command line (neuro/__main__.py)."""
    import ctypes
    from ..config import corpus_root
    k = ctypes.WinDLL("kernel32")
    k.GetCurrentProcess.restype = ctypes.c_void_p
    k.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
    k.SetPriorityClass(k.GetCurrentProcess(), 0x80)               # HIGH, as card_view.py measured in P4
    ctypes.WinDLL("user32").SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    sys.setswitchinterval(0.0005)
    frames = None
    if a.source:
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "hw"))
        import card_view                                          # the fake picture (delay.py fake: no card, no board)
        frames = card_view.fake_frames(a.source.split(":", 1)[1])
    root = a.out or (a.corpus or corpus_root()) / "card"
    return record_card(root, cfg, a.seconds, frames, a.card_name, not a.no_view, a.x, a.y, a.borderless, a.log,
                       a.looks, a.label, dash_prefix=None if getattr(a, "no_dash", False) else PREFIX)


# ------------------------------------------------------------------------------------------------------- reading back
class Tape:
    """A card recording's frames read back (tools/perc/frames.py's Video for a recording of `kind` "card"): `raw(k, off)`
    = frame `off` of chunk file `k` as the card's (H, W, 2) YUYV bytes, decoded by PyAV from the lossless yuv422p;
    `window(n)` = where the game window was at frame number n (window.jsonl), or None."""

    def __init__(self, run: Path, pattern: str = "frames_%04d.mkv"):
        self.run, self.pattern = Path(run), pattern
        self._c, self._k, self._it, self._pos = None, None, None, 0
        self.places = []
        wf = self.run / "window.jsonl"
        if wf.exists():
            for line in wf.read_text(encoding="utf-8").splitlines():
                r = json.loads(line)
                self.places.append((r["n"], None if r.get("lost") else (r["x"], r["y"])))

    def window(self, n: int):
        at = None
        for first, where in self.places:
            if first > n:
                break
            at = where
        return at

    def _open(self, k: int):
        import av
        self.close()
        self._c = av.open(str(self.run / (self.pattern % k)))
        self._k, self._it, self._pos = k, None, 0

    def raw(self, k: int, off: int) -> np.ndarray | None:
        if k != self._k:
            self._open(k)
        s = self._c.streams.video[0]
        if self._it is None or off < self._pos or off - self._pos > 100:
            tb = float(s.time_base)
            self._c.seek(int(off / 60 / tb), stream=s, backward=True, any_frame=False)
            self._it, self._pos = self._c.decode(s), None
        for f in self._it:
            i = round(float(f.pts * s.time_base) * 60)
            if i < off:
                continue
            self._pos = i + 1
            if i > off:
                return None
            return yuyv_of(f)
        self._it = None                                 # the decode ran out: the next call seeks again
        return None

    def close(self):
        if self._c is not None:
            self._c.close()
        self._c, self._k, self._it = None, None, None


def yuyv_of(f) -> np.ndarray:
    """A decoded yuv422p frame (PyAV) -> the card's (H, W, 2) YUYV bytes."""
    w, h = f.width, f.height
    pl = [np.frombuffer(p, np.uint8).reshape(-1, p.line_size)[:h] for p in f.planes]
    out = np.empty((h, w, 2), np.uint8)
    out[..., 0] = pl[0][:, :w]
    out[:, 0::2, 1], out[:, 1::2, 1] = pl[1][:, :w // 2], pl[2][:, :w // 2]
    return out
