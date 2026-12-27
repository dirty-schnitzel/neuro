"""PLAN-simulator, step 9's gate: videos. No window opens (Qt's off-screen platform), no graphics card. A SIMULATION: nothing here reads the game or sends it a key.

    python tools/sim/s9_gate.py runs            what (a) films: a run of 900 s of the bot on each cell, kept (once)
    python tools/sim/s9_gate.py a CELL [N]      the command `neuro sim film` on it at 1x: seconds it takes, with the PC's load before and while; a row of s9/a.jsonl
    python tools/sim/s9_gate.py b               films of a short run at 0.25, 1, 4 and 16 times and of a part: pictures and length by ffprobe, and which moment the first, the middle and the last show; (d) with it
    python tools/sim/s9_gate.py c               20 pictures a cell and speed before they are encoded against the window's own of the same moments; the user's play too

-> F:\\dev\\maple-corpus\\work\\simulator-plan\\s9\\"""
import ctypes
import json
import math
import os
import random
import shutil
import subprocess
import sys
import time
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT)]
import numpy as np  # noqa: E402
from PySide6.QtCore import QCoreApplication, QEvent, Qt  # noqa: E402
from PySide6.QtGui import QKeyEvent  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from neuro.sim.app import session as S  # noqa: E402
from neuro.sim.app import window as W  # noqa: E402
from neuro.sim.app.lab import Lab  # noqa: E402
from neuro.sim.app.prefs import Prefs  # noqa: E402
from neuro.sim.draw import film as F  # noqa: E402
from neuro.sim.draw.paint import bgr  # noqa: E402
from neuro.sim.experiment import live_hunt  # noqa: E402
from neuro.sim.players.keys import CODES  # noqa: E402
from neuro.sim.run import Run  # noqa: E402
from neuro.sim.settings import Settings  # noqa: E402

QT = QApplication([])
OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\s9")
CELLS = {"HHG2": (10001011, "Neuralz"), "L1": (10003061, "Beeperz"), "AT4": (10005063, "Beeperz")}
WORDS = (slice(735, 768), slice(680, 1080))                     # the status line's own words: the window tells there what a picture cost


class Load:
    """The PC's load since the last question, %, by Windows' own counters."""

    def __init__(self):
        self.was = self._read()

    @staticmethod
    def _read():
        v = [ctypes.c_ulonglong() for _ in range(3)]
        ctypes.windll.kernel32.GetSystemTimes(*map(ctypes.byref, v))
        return [q.value for q in v]

    def pct(self) -> float:
        new = self._read()
        idle, kernel, user = (b - a for a, b in zip(self.was, new))
        self.was = new
        return round(100 * (1 - idle / max(1, kernel + user)), 1)


def save(name: str, r: dict) -> None:
    (OUT / name).write_text(json.dumps(r, indent=1) + "\n", encoding="utf-8")


def runs() -> None:
    def one(cell):
        r = Run(Settings.load(OUT.parent / "s6" / "settings" / f"{cell}.json"))
        r.settings.seconds = 900.0
        r.film = []
        r.run().save(OUT / "runs" / cell)
        r.close()
        print(cell, r.seconds, len(r.world.events), r.stop, r.died)
    for c in CELLS:
        one(c)


def a(cell: str, n: int = 1) -> None:
    for k in range(n):
        while (hunt := live_hunt()):                            # (no speed is measured beside one: a cheap look every two minutes)
            print(f"{time.strftime('%H:%M')} {hunt} is on: waiting", flush=True)
            time.sleep(120.0)
        q = Load()
        time.sleep(3.0)
        before, out = q.pct(), OUT / "films_a" / f"{cell}_{k}.mp4"
        out.unlink(missing_ok=True)
        t = time.perf_counter()
        p = subprocess.run([sys.executable, "-m", "neuro", "sim", "film", str(OUT / "runs" / cell), "--out", str(out)], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                           env={**os.environ, "PYTHONUTF8": "1"})
        s = time.perf_counter() - t
        assert p.returncode == 0, p.stderr
        d = json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))
        r = {"cell": cell, "s": round(s, 1), "pictures a second": round(d["pictures"] / s), "load before, %": before, "load while, %": q.pct(), "MB a minute": d["MB a minute"], "waited for a hunt": "wait until it is over" in p.stdout, "checked": d["checked"],
             **probed(out)}
        print(r, flush=True)
        with open(OUT / "a.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(r) + "\n")


def probed(f: Path) -> dict:
    q = json.loads(subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_entries", "stream=codec_name,pix_fmt,width,height,r_frame_rate,nb_read_frames:format=duration", "-of", "json", str(f)],
                                  capture_output=True, text=True, check=True).stdout)
    s = q["streams"][0]
    return {"codec": s["codec_name"], "pix_fmt": s["pix_fmt"], "rate": s["r_frame_rate"], "read": int(s["nb_read_frames"]), "duration": float(q["format"]["duration"])}


def decoded(f: Path) -> np.ndarray:
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(b, np.uint8).reshape(-1, 768, 1366)


def b(_=None) -> None:
    folder, rows = OUT / "films_b", []
    shutil.rmtree(folder, ignore_errors=True)
    s = Settings.load(OUT.parent / "s6" / "settings" / "HHG2.json")
    s.seconds = 20.5
    r = Run(s)
    r.film = []
    r.run().save(folder / "run")
    r.close()
    k = F.find(folder / "run")
    for speed, first, last in ((0.25, 0, None), (1, 0, None), (4, 0, None), (16, 0, None), (0.25, 7.3, 11.05), (4, 7.3, 11.05), (3.7, 0, None)):
        out = folder / f"{speed}_{first}.mp4"
        F.make(k, out, speed, first, last, say=lambda x: None)
        q, end = probed(out), k.seconds if last is None else last
        want = math.ceil(round((end - first) * 60 / speed, 6))
        v, row = decoded(out), []
        for i in (0, want // 2, want - 1):                      # which moment does it show? The run drawn again around it, 1/60 of a second of film apart
            at = [first + j * speed / 60 for j in range(i - 2, i + 3) if j >= 0]
            film = F.Film(k, speed, at[0], min(k.seconds, at[-1] + 1e-3))
            off = [float(np.abs(v[i].astype(int) - bgr(p).astype(int) @ [0.0722, 0.7152, 0.2126]).mean()) for p, _ in zip(film.pictures(), at)]
            row.append([round(first + i * speed / 60, 4), round(at[int(np.argmin(off))], 4)])
        rows.append({"speed": speed, "from": first, "to": end, "pictures wanted": want, **q, "film s wanted": round((end - first) / speed, 4), "right": q["read"] == want == len(v),
                     "shows [asked, nearest]": row})
        print(rows[-1], flush=True)
    save("b.json", {"rows": rows, "right": all(q["right"] for q in rows)})


class Clock:
    """The window's clock, set by hand."""
    t = 1000.0


def post(w, name: str, down: bool) -> None:
    QCoreApplication.postEvent(w, QKeyEvent(QEvent.Type.KeyPress if down else QEvent.Type.KeyRelease, 0, Qt.KeyboardModifier.NoModifier, 0, CODES[name], 0, ""))
    QCoreApplication.sendPostedEvents(w)


def shown(w, t: float) -> np.ndarray:
    """The window stepped to that moment, to the last digit (a clock a 1e-13 s off falls on the other side of the tenth of a second at which the status line is drawn anew): what it shows."""
    w.time = lambda: t
    while True:                                                 # (a picture gives the bot some ms of the PC's time: his world may need another)
        w.step()
        if w.s.w.t >= t - 1e-9:
            return w.picture


def c(_=None) -> None:
    W.now, S.BOT_S = lambda: Clock.t, math.inf                  # (a PC that is fast enough: else, at 16 times, the window shows moments between too and its status line is up to 0.1 s old)
    folder, rows, luck = OUT / "c", [], random.Random(9)
    shutil.rmtree(folder, ignore_errors=True)
    for cell, (m, who) in CELLS.items():
        for speed, seconds in ((1.0, 45.0), (0.25, 8.0), (4.0, 45.0), (16.0, 90.0)):
            w = W.Window(S.settings_of(m, who, 5, "the bot"), log=folder / "play", beat=False, speed=speed, lab=Lab(folder / "work" / "sim"), prefs=Prefs(folder / "app.json"))
            w.warn = False
            n = math.ceil(seconds * 60 / speed)
            pick, wrong = sorted(luck.sample(range(n), 20)), []
            film = F.Film(F.Kept(w.s.w.settings, seconds, "x"), speed, said=f"the bot plays, {speed:g} x (left, right)")
            for i, q in enumerate(film.pictures()):
                Clock.t += 1 / 60
                p = shown(w, i * speed / 60)
                if i in pick:
                    d = (bgr(q) != bgr(p)).any(2)
                    wrong += [[round(i * speed / 60, 3), int(d.sum())]] if d.any() else []
            rows.append({"cell": cell, "who": "the bot", "speed": speed, "pictures": 20, "other than the window's": wrong})
            print(rows[-1], flush=True)
            w.close()
    for cell, (m, who) in CELLS.items():                        # by hand: posted keys, then the log
        w = W.Window(S.settings_of(m, who, 5), log=folder / "hand", beat=False, lab=Lab(folder / "work" / "sim"), prefs=Prefs(folder / "app.json"))
        w.warn = False
        name = {r: x for x, r in w.s.roles.items()}
        n, down, pick, kept = 45 * 60, set(), sorted(luck.sample(range(60, 45 * 60), 20)), {}
        for i in range(n):
            Clock.t += 1 / 60
            p = shown(w, i / 60)
            if i in pick:
                kept[i] = bgr(p)
            if luck.random() < 0.06:
                key = name[luck.choice(["left", "right", "attack", "attack", "jump", "up", "down"])]
                at = (i + luck.random()) / 60
                w.time = lambda at=at: at
                post(w, key, key not in down)
                down ^= {key}
        file = w.s.file
        w.close()
        film, wrong = F.Film(F.find(file)), []
        for i, q in enumerate(film.pictures()):
            if i in kept:
                d = (bgr(q) != kept[i]).any(2)
                d[WORDS] = False
                wrong += [[i, int(d.sum())]] if d.any() else []
        rows.append({"cell": cell, "who": "you", "speed": 1.0, "pictures": len(kept), "other than the window's": wrong, "checked": film.run.finish()})
        print(rows[-1], flush=True)
    save("c.json", {"rows": rows, "right": not any(q["other than the window's"] for q in rows)})


if __name__ == "__main__":
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x40) if sys.argv[1] != "a" else None
    OUT.mkdir(parents=True, exist_ok=True)
    {"runs": lambda *q: runs(), "a": lambda x, n=1: a(x, int(n)), "b": b, "c": c}[sys.argv[1]](*sys.argv[2:])
