"""The recorded losses of the game's window (PLAN-utility step 5b, "The window not seen"), through what a hunt does with them (card/hunt.py `_held_up`):

    python tools/perc/card/window_losses.py portals | menu [OUT.txt]

The stays 20261222_002425_card#0-#4 (portals: one stream, each stay at its own time, its last picture kept over the hole to the next) and
20261222_002200_card#0 from frame 6900 on (the Esc menu, four times). A stay holds the window's picture K alone; it is laid back into a black card frame at the
place it was recorded at.
1. THE FINDER: source.Window.look on every 15th frame, 4 a second as live, from 5 starting frames -> each loss: from, to, how long, back where.
2. THE HUNT: the real program (tests/test_card_hunt.py's stand-ins but for the finder: source.Window on its own thread) on that stream in real time, once with
   the bot playing and once under Control -> did it end, what it said, the keys down while the window was not seen. Nothing is pressed anywhere: a fake port.
"""
import faulthandler
import glob
import json
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
MAPS = "F:/dev/maple-corpus/maps/*/"
STREAMS = {"portals": ["2026-12-22_0024_window-loss_traveling_*_s0%d" % k for k in range(5)], "menu": ["2026-12-22_0022_window-loss_traveling_*_s00"]}
FIRST = {"menu": 6900}
STEP = 3                                        # every 3rd frame kept: 20 a second


def card_frame(k, at) -> bytes:
    """The window's K -> a card's frame (YUYV), black around it."""
    from neuro.card import source
    f = np.zeros((source.H, source.W, 2), np.uint8)
    f[..., 0], f[..., 1] = 16, 128
    (x, y), (h, w) = at, k.shape[:2]
    f[y:y + h, x:x + w, 0] = k[..., 0]
    f[y:y + h, x:x + w, 1] = np.where((x + np.arange(w)) % 2 == 0, k[..., 1], k[..., 2])
    return f.tobytes()


def stream(name) -> list:
    """[(s from its start, the window's place, K)], every STEP-th frame."""
    import cv2
    out = []
    for pattern in STREAMS[name]:
        d = glob.glob(MAPS + pattern)[0]
        rows = [json.loads(line) for line in open(d + "/frames.jsonl", encoding="utf-8")]
        v, first = cv2.VideoCapture(glob.glob(glob.escape(d) + "/*.mkv")[0]), FIRST.get(name, 0)
        v.set(cv2.CAP_PROP_POS_FRAMES, first)
        for i, r in enumerate(rows[first:]):
            if not v.grab():
                break
            if i % STEP == 0:
                out.append((r["t"], tuple(r["at"]), v.retrieve()[1].copy()))
    end = out[-1][0] + 1.0                      # (both streams end with the window not seen: a second later it is back, by the first picture)
    return [(t - out[0][0], at, k) for t, at, k in out + [(end, *out[0][1:]), (end + 2.0, *out[0][1:])]]


def losses(s, start: float) -> list:
    """[(lost at, back at or None, the place it came back at)] by a finder that looks 4 times a second."""
    from neuro.card import source
    got, w, i, t = [], source.Window(None, None), 0, start
    while t <= s[-1][0]:
        while i + 1 < len(s) and s[i + 1][0] <= t:
            i += 1
        was = w.where
        w.look(i, t, np.frombuffer(card_frame(s[i][2], s[i][1]), np.uint8).reshape(source.H, source.W, 2))
        if was and not w.where:
            got.append([t, None, None])
        elif w.where and not was and got:
            got[-1][1:] = [t, w.where]
        t += 0.25
    return got


def hunt(s, control: bool, wait_s: float) -> str:
    import pytest
    import test_card_hunt as T
    from neuro.card import source
    real, n = source.Window, [0]
    frames = [(t, card_frame(k, at)) for t, at, k in s]

    def played():
        t0 = time.perf_counter()
        for k in range(300):                    # (the card's rate known at once, as test_card_hunt.frames)
            yield t0 - (299 - k) / 60.0, frames[0][1]
        i, k = 0, 0
        while True:
            k += 1
            t = t0 + k / 60.0
            time.sleep(max(0.0, t - time.perf_counter()))
            at = t - t0 - 2.0                   # (the hunt has begun by then)
            while i + 1 < len(frames) and frames[i + 1][0] <= at:
                i += 1
            yield t, frames[i][1]

    def act(c, k):
        n[0] = k
        if k == 1:
            c.t_end = time.perf_counter() + s[-1][0] + 1.0
            import threading
            threading.Timer(s[-1][0] + 1.0, lambda: c.hands.keys.inject("f8")).start()
            if control:
                c.hands.keys.inject("printscreen")
        elif not control and k % 20 == 0:
            c.hunts[-1].motor.hold({"left"} if k % 40 else {"right"})      # (a key down whenever it comes)
    with pytest.MonkeyPatch.context() as mp, tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        mp.setattr(T, "frames", played)
        _, c, said, board, hands = T.serve(Path(tmp), mp, T.in_hunt(act), window=real, seconds=1.5, tweak=lambda cfg: setattr(cfg.utility, "window_wait_s", wait_s))
        run, _ = T.hunt_ticks(Path(tmp))
        log = [x[8:] for x in (run / "log.txt").read_text(encoding="utf-8").splitlines() if "game window is" in x]
        t0, down, bad, off = c.hunts[0].t0, set(), 0, False
        for r in board:
            if "game window" in r.get("say", ""):
                off = "not seen" in r["say"]
            if r.get("by") == "bot" and r.get("op") == "D" and off:
                bad += 1
        return f"{c.hunts[0].status}; {n[0]} looks; key-downs of the bot while it was not seen: {bad}\n" + "\n".join("      " + x for x in log)


def main():
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)           # (below normal)
    out = []

    def say(x):
        print(x, flush=True)
        out.append(x)
    for name in sys.argv[1:2]:
        s = stream(name)
        faulthandler.dump_traceback_later(3 * s[-1][0] + 120, exit=True)
        say(f"{name}: {len(s)} pictures over {s[-1][0]:.1f} s, recorded at {sorted({a for _, a, _ in s})}")
        secs = []
        for start in (0.0, 0.05, 0.1, 0.15, 0.2):
            got = losses(s, start)
            secs += [b - a for a, b, _ in got if b]
            say(f"  finder from {start:.2f} s: " + ("; ".join(f"lost {a:.2f}, " + (f"back {b:.2f} = {b - a:.2f} s at {w}" if b else "not back to its end") for a, b, w in got) or "no loss"))
        if secs:
            say(f"  {len(secs)} losses that came back: {min(secs):.2f}-{max(secs):.2f} s")
        for control in (False, True):
            say(f"  the hunt, {'under Control' if control else 'the bot playing'}: {hunt(s, control, 15.0)}")
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
