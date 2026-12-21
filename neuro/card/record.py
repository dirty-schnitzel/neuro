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
from collections import deque
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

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


# ------------------------------------------------------------------------------------------------------- in the program
KEY_NAME = None                                       # the board's key code -> its name (leonardo.CODES), made once


def _key_name(code):
    global KEY_NAME
    if KEY_NAME is None:
        from ..leonardo import CODES
        KEY_NAME = {v: k for k, v in CODES.items()}
    return KEY_NAME.get(code, code)


class CardTape:
    """Recording in the card program (PLAN-card-hunt C10, step 2d: `neuro play`, `serve --card --arduino`): what `record
    --card` writes, from the program's own reader, at any moment - observing, waiting for the game window, in a hunt, in
    Control. One recording at a time, of two kinds:
      the user's (Record / F5 ... Rec stop / F6)   into ROOT/<date_time>_card (the bank's card\\); it spans hunts started
                                                   and stopped, Control on and off, the window lost and found
      a Lie Detector's clip                        into LIE_ROOT/<date_time>_card_lie (the bank's lie\\; `corpus.py` reads
                                                   only lie\\*\\lie.json there, so a clip is left alone by it): started by
                                                   the first look that sees one while nothing records, ended once looks
                                                   have not seen it for `gone_s`, or after `max_s`. A Lie Detector met
                                                   while the user's recording runs goes into that one (serve's rule,
                                                   2026-12-04): its times in session.json's `lie`.
    `tap(n, t, f)` is the reader's (every frame, on its thread: no wait - the encoder's queue, a full one drops a frame and
    frames.jsonl says so); `board(line)` is board.jsonl's tee (hands.BoardLog: every command the board is told, from any
    thread: an append). The files: frames_*.mkv, frames.jsonl (n from 0, contiguous; t = the arrival on the recording's
    clock), window.jsonl (from frame n on; at the start where it is), crc.npy, keys.jsonl (every key the board was told
    to press or let go: t, key, down, `owner` = bot / user; an all-up or the board's dead-man lets go of every key held,
    `all_up` says by what; at the end the keys still down go up with `end`), session.json (+ at the end: `hunts` [n,
    folder, t from / to], `controls` [[from, to]], `lie` [[from, to]], `owners` [[t, owner, why]]; labels + `bot` when a
    hunt ran in it), numbers.json, log.txt (+ the program's lines meanwhile). `stop` returns at once: the files are closed
    on a thread; `close` (the program ends) waits for them."""

    def __init__(self, root: Path, lie_root: Path, facts: dict, say, finder=None, gone_s: float = 5.0,
                 max_s: float = 300.0, beep=None, gop: int = 120, chunk: int = 60 * 300, clock=time.perf_counter):
        self.root, self.lie_root, self.facts, self.say, self.finder = Path(root), Path(lie_root), facts, say, finder
        self.gone_s, self.max_s, self.beep, self.gop, self.chunk, self.clock = gone_s, max_s, beep, gop, chunk, clock
        self.lock = threading.Lock()
        self._r = None                                    # the recording running now
        self._closing = []                                # threads closing earlier ones
        self.q = deque()                                  # board.jsonl's lines since the last frame
        self.hunt = None                                  # a hunt runs: {n, out}
        self.control_t = None                             # Control is on since (perf_counter)
        self.lie_since = self.lie_last = None             # a Lie Detector seen since / last seen (perf_counter)
        self.done = []                                    # the folders of every recording made (tests, the log)

    # ---- what it is doing
    @property
    def on(self) -> bool:
        """The user's recording runs (the dashboard's `rec`)."""
        r = self._r
        return r is not None and not r.lie

    @property
    def clip(self) -> bool:
        r = self._r
        return r is not None and r.lie

    # ---- start and stop
    def start(self, labels=(), lie: bool = False) -> bool:
        """A recording begins with the next frame. False (said why): one runs already, no room, the files failed."""
        from ..runtime.record import MIN_FREE_GB, STOP_FREE_GB, free_gb
        if self._r is not None:
            self.say("Record ignored: " + ("a Lie Detector's clip is being recorded (one recording at a time) - Record "
                                           "again once it ends" if self._r.lie else "a recording runs (Rec stop ends it)"))
            return False
        root = self.lie_root if lie else self.root
        r = None
        try:
            root.mkdir(parents=True, exist_ok=True)
            room, need = free_gb(root), (STOP_FREE_GB if lie else MIN_FREE_GB)
            if room < need:
                self.say(f"{'the Lie Detector is' if lie else 'recording'} NOT recorded: only {room:.0f} GB free on the "
                         f"drive of {root} ({need}+ needed)")
                return False
            name = f"{datetime.now():%Y%m%d_%H%M%S}_card" + ("_lie" if lie else "")
            out, k = root / name, 1
            while out.exists():
                k += 1
                out = root / f"{name}_{k}"
            out.mkdir(parents=True)
            labels = [str(x) for x in labels] + (["lie"] if lie else [])
            r = SimpleNamespace(out=out, lie=lie, labels=labels, i=0, n0=None, arrivals=[], crcs=[], down={},
                                keys=0, hunts=[], controls=[], lies=[], owners=[], said=[], video=None, kf=None, wf=None,
                                log=open(out / "log.txt", "w", buffering=1, encoding="utf-8"))
            r.t0, epoch = self.clock(), time.time()
            facts = dict(self.facts or {"v": session.V})
            facts["labels"] = list(dict.fromkeys(list(facts.get("labels", [])) + labels))
            session.write(out, facts, epoch)
            r.video = CardVideo(out, gop=self.gop, chunk=self.chunk, note={"by": "the card program"})
            r.kf = open(out / "keys.jsonl", "w", buffering=1, encoding="utf-8")
            r.wf = open(out / "window.jsonl", "w", buffering=1, encoding="utf-8")
        except Exception as e:                            # noqa: BLE001 - no recording, the program goes on
            self.say(f"recording NOT started: {type(e).__name__}: {e}")
            if r is not None:
                self._abandon(r)
            return False
        at = getattr(self.finder, "where", None)
        r.wf.write(json.dumps({"n": 0, "t": 0.0, **({"x": at[0], "y": at[1]} if at else {"lost": True})}) + "\n")
        if self.hunt is not None:
            r.hunts.append({**self.hunt, "t": [0.0, None]})
        if self.control_t is not None:
            r.controls.append([0.0, None])
        if self.lie_since is not None and not lie:
            r.lies.append([0.0, None])
        with self.lock:
            self.q.clear()
            self._r = r
        self.done.append(out)
        what = "the Lie Detector's clip" if lie else "recording"
        self._log(r, f"{what} -> {out}; by the card program: every card frame, the keys the board was told (bot / user), "
                     f"where the game window is" + (f"; labels {', '.join(labels)}" if labels else ""))
        self.say(f"{what} started -> {out}" + ("" if lie else " (Rec stop / F6 ends it)"))
        if self.beep and not lie:
            self.beep(True)
        return True

    def stop(self, why: str, wait: bool = False, lie: bool = False) -> bool:
        """The recording running ends (False: none, or not of this kind). The files are closed on a thread (`wait`: here)."""
        with self.lock:
            r = self._r
            if r is None or r.lie != lie:
                return False
            self._r = None
        t = round(self.clock() - r.t0, 3)
        for span in [h["t"] for h in r.hunts] + r.controls + r.lies:
            if span[1] is None:
                span[1] = t
        self.say(f"{'the Lie Detector clip' if r.lie else 'recording'} ended: {why} -> {r.out}")
        if self.beep and not r.lie:
            self.beep(False)
        th = threading.Thread(target=self._finish, args=(r, why, t), name="card-tape-close", daemon=True)
        th.start()
        self._closing = [x for x in self._closing if x.is_alive()] + [th]
        if wait:
            th.join()
        return True

    def close(self, why: str = "the program ends") -> None:
        """The program ends: the running recording ends, every closing one is waited for (complete files)."""
        r = self._r
        if r is not None:
            self.stop(why, lie=r.lie)
        for th in self._closing:
            th.join()

    # ---- what the program tells it
    def tap(self, n: int, t: float, f) -> None:
        """The reader's tap: every card frame (its number, arrival, bytes)."""
        if self._r is None:
            return
        with self.lock:
            r = self._r
            if r is None:
                return
            if r.n0 is None:
                r.n0 = n
            r.video.put(source.as_frame(f), r.i, t - r.t0)
            r.i += 1
            r.crcs.append(zlib.crc32(f))
            r.arrivals.append(t)
            self._flush(r)

    def moved(self, n: int, t: float, at) -> None:
        """The finder's change (its thread): the window at `at` (None: not seen) from the program's frame `n` on. Never
        raises: an error here would be the finder's (source.Window: the card's error)."""
        try:
            with self.lock:
                r = self._r
                if r is None:
                    return
                i = 0 if r.n0 is None else max(0, n - r.n0)
                share = getattr(self.finder, "share", None) if at else None
                rec = {"n": i, "t": round(t - r.t0, 4),
                       **({"x": at[0], "y": at[1], **({"bar": [round(x, 4) for x in share]} if share else {})} if at
                          else {"lost": True})}
                r.wf.write(json.dumps(rec) + "\n")
        except Exception as e:                            # noqa: BLE001 - said; the recording goes on
            self.say(f"the recording's window.jsonl: {type(e).__name__}: {e}")

    def board(self, line: dict) -> None:
        """board.jsonl's tee (any thread, under the board's lock: an append)."""
        if self._r is not None:
            self.q.append(line)

    def note(self, line: str) -> None:
        """A line of the program's log into the recording's."""
        r = self._r
        if r is not None:
            self._log(r, line)

    def hunt_began(self, n: int, out) -> None:
        self.hunt = {"n": n, "out": str(out), "bot": True}
        r = self._r
        if r is not None:
            r.hunts.append({**self.hunt, "t": [round(self.clock() - r.t0, 3), None]})

    def hunt_ended(self, status: str = "") -> None:
        self.hunt = None
        r = self._r
        if r is not None and r.hunts and r.hunts[-1]["t"][1] is None:
            r.hunts[-1]["t"][1] = round(self.clock() - r.t0, 3)
            r.hunts[-1]["status"] = status

    def control(self, on: bool) -> None:
        self.control_t = self.clock() if on else None
        r = self._r
        if r is None:
            return
        if on:
            r.controls.append([round(self.clock() - r.t0, 3), None])
        elif r.controls and r.controls[-1][1] is None:
            r.controls[-1][1] = round(self.clock() - r.t0, 3)

    def lie_seen(self, there: bool) -> None:
        """A look's word on the Lie Detector (every look, observing or in a hunt): its clip starts, or the user's recording
        notes it; gone for `gone_s` (looks say so), the clip ends."""
        now = self.clock()
        r = self._r
        if there:
            self.lie_last = now
            if self.lie_since is None:
                self.lie_since = now
                if r is None:
                    self.start(lie=True)
                elif not r.lie:
                    r.lies.append([round(now - r.t0, 3), None])
                    self._log(r, "a LIE DETECTOR on screen: in this recording")
            return
        if self.lie_since is not None and now - self.lie_last >= self.gone_s:
            self.lie_since = None
            if r is not None and not r.lie and r.lies and r.lies[-1][1] is None:
                r.lies[-1][1] = round(self.lie_last - r.t0, 3)
            self.stop(f"the Lie Detector's window is gone ({self.gone_s:g} s)", lie=True)

    def tick(self) -> None:
        """From the program's loop (every look and wait): a clip with no look seeing its Lie Detector ends at `max_s`."""
        r = self._r
        if r is not None and r.lie and self.clock() - r.t0 >= self.max_s:
            self.lie_since = None
            self.stop(f"{self.max_s:g} s at most", lie=True)

    # ---- inside
    def _flush(self, r) -> None:
        """board.jsonl's lines -> keys.jsonl (under the lock)."""
        while self.q:
            x = self.q.popleft()
            t = round(x.get("t", 0.0) - r.t0, 4)
            if t < 0:
                continue
            op = x.get("op")
            if op in ("D", "U"):
                owner, key, down = x.get("by", ""), _key_name(x.get("a")), op == "D"
                held = r.down.setdefault(owner, set())
                if down == (key in held):
                    continue
                (held.add if down else held.discard)(key)
                self._key(r, {"t": t, "key": key, "down": down, "owner": owner})
            elif op == "R" or x.get("board") == "deadman":
                self._ups(r, t, {"all_up": x.get("by") or "the board's dead-man"})
            if "switch" in x:
                r.owners.append([t, x["switch"][1], x.get("why", "")])
            if "say" in x:
                self._log(r, f"(program) {x['say']}")

    def _key(self, r, rec: dict) -> None:
        r.kf.write(json.dumps(rec) + "\n")
        r.keys += 1

    def _ups(self, r, t: float, why: dict) -> None:
        for owner, held in r.down.items():
            for key in sorted(held):
                self._key(r, {"t": t, "key": key, "down": False, "owner": owner, **why})
            held.clear()

    def _log(self, r, msg: str) -> None:
        try:
            r.log.write(f"{self.clock() - r.t0:7.2f}s {msg}\n")
        except (OSError, ValueError):
            pass

    def _abandon(self, r) -> None:
        for f in (r.kf, r.wf, r.log):
            try:
                if f is not None:
                    f.close()
            except Exception:                             # noqa: BLE001
                pass
        if r.video is not None:
            try:
                r.video.close()
            except Exception:                             # noqa: BLE001
                pass

    def _finish(self, r, why: str, t_end: float) -> None:
        """On its own thread: the last keys, the video closed, the numbers, session.json's facts."""
        name = "the Lie Detector clip" if r.lie else "recording"
        try:
            with self.lock:
                self._flush(r)
            self._ups(r, t_end, {"end": True})
            r.kf.close()
            r.wf.close()
            meta = r.video.close()
            np.save(r.out / "crc.npy", np.array(r.crcs, np.uint32))
            b = beat(r.arrivals)
            self._log(r, f"ended: {why}")
            self._log(r, f"frames: {b.get('n', 0)}, {b.get('fps', 0):.3f} a second; gaps p50 / p99 / max "
                         + " / ".join(f"{x:.2f}" for x in b.get("gap_ms", [])) + f" ms; missing {b.get('missing', 0)}")
            self._log(r, r.video.summary(t_end))
            self._log(r, f"keys: {r.keys} lines; hunts {len(r.hunts)}, Control {len(r.controls)}, Lie Detectors "
                         f"{len(r.lies)}")
            summary = {"beat": b, "video": {k: meta.get(k) for k in ("frames", "dropped", "queue_max", "error")},
                       "keys": {"by": "the card program (the board's commands)", "lines": r.keys},
                       "window": getattr(self.finder, "where", None), "t0": r.t0, "why": why}
            (r.out / "numbers.json").write_text(json.dumps(summary, indent=1, default=str), encoding="utf-8")
            path = r.out / "session.json"
            d = json.loads(path.read_text(encoding="utf-8"))
            if r.hunts:                                   # the user: "ok recommendation taken" - a hunt ran: `bot`
                d["labels"] = list(dict.fromkeys(list(d.get("labels", [])) + ["bot"]))
            d.update(hunts=r.hunts, controls=r.controls, lie=r.lies, owners=r.owners, ended=why)
            d["inputs"] = {**d.get("inputs", {}),
                           "keys.jsonl": "every key the board was told: t, key, down, owner (bot / user); all_up / end",
                           "frames.jsonl": "one line per card frame: n, t = its arrival, drop = not in the video",
                           "window.jsonl": "where the game window is from frame n on (x, y), or lost"}
            path.write_text(json.dumps(d, indent=1), encoding="utf-8")
            if meta.get("error"):
                self.say(f"{name} {r.out}: the video's ERROR: {meta['error']}")
        except Exception as e:                            # noqa: BLE001 - said; the program goes on
            self.say(f"{name}: closing it FAILED ({type(e).__name__}: {e}) - it stays in {r.out}")
            self._abandon(r)
        finally:
            try:
                r.log.close()
            except Exception:                             # noqa: BLE001
                pass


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
