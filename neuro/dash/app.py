"""The dashboard's process (PLAN-dashboard.md D2): `python -m neuro dash --mode card | local | window`.

It attaches to the bot's blocks whenever they appear (serve, record, tools/dash/replay.py) and survives the bot's
restarts; the bot never imports any of this. It polls 60 times a second and a widget repaints only when what it shows
changed. It writes only the `cmd` block (one dashboard at a time: a second one says so and ends).

THE BUTTONS (D3) are offered by the program's kind and phase - serve: Hunt between hunts, Stop in a hunt, Record /
Rec stop by "a recording runs", Mark and Mode between hunts, Flag always; `record`: Record and Rec stop; the
replayer: Stop; no bot: Record (below). Character and Exit always. No Abort button in any mode (the user, 2026-12-20:
Control takes its place; the `abort` command stays in the channel). A command's button stays down until
the bot's ack; no ack in 0.5 s -> "no answer". Exit sends `quit` to a running bot, waits up to 2 s for its heartbeat
to stop, and closes. A CARD PROGRAM (`about` says card; D6, until PLAN-motor M4-M5 nothing presses a key there):
`serve --card --observe` Flag while it reads the buttons (`POLLED`); `record --card` Rec stop while it records - both
end the program; with no owner in card mode Record starts `record --card --no-view --label ui-recording` as the child,
which records at once and ends itself at Rec stop.
THE CARD HUNT (PLAN-card-hunt C2-C4, the dashboard's step 10): `about`'s `hunts` = the owner can hunt - Hunt, Mark and
Mode while "observing", Stop in a hunt and in "control", Flag and Control wherever it reads the buttons, Record and Rec
stop dimmed. `about`'s `keys` (bot / user / pc1) = who has the keys: CONTROL is offered wherever a program that owns the
keys reads the buttons, sends `control` with an empty argument (a switch: the program says what it did), and is drawn
lit (pressed in) while `keys` is `user`.

RECORD WITH NOTHING RUNNING (D1): the dashboard starts `python -m neuro record --character NAME` as its child (no
console window; its words come through the log block). The button reads "starting" until the child's heartbeat;
then the game window is made the foreground again (the click took it: `record` starts only while the game is the
focused window) and `rec_start` is written - one click. When that recording has ended and its filing has started
(the child back at "idle" with no recording), the child is sent `quit`, so that a `serve` started later finds the
blocks free; Exit does the same. A `record` the user started is never quit, but by Exit.

THE CHARACTER BUTTON (D3) opens the character's file in Notepad: the running bot's own (its header's `file`), or
without a bot the `--character`'s. Orange while the file does not read: the bot's word, or without a bot the
dashboard's own look at the file once a second.

Elevated, like the bot: the bot's blocks of an elevated process cannot be opened by a normal one.
"""
import argparse
import ctypes
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from PySide6.QtCore import QEvent, QObject, Qt, QTimer
from PySide6.QtWidgets import QApplication

from . import board as B
from .channel import PREFIX, Commands, Reader, Taken
from .link import UI_LABEL
from .view import View

ROOT = Path(__file__).resolve().parents[2]
ACK_S = 0.5
NOTE_S = 1.5
QUIT_WAIT_S = 2.0
CHILD_WAIT_S = 20.0
POLL_MS = 16
FACE_S = 0.8                    # no fresh picture this long: the hole's plain face (D6: "for 1 s"; G6a.8: said within 1 s)
POLLED = ("waiting for the game window", "observing", "siren")   # `serve --card --observe`'s phases that read the buttons
IN_HUNT = ("hunt starting", "hunting", "paused", "control")      # a card hunt's phases (PLAN-card-hunt C4): read them too
user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.OpenProcess.restype = ctypes.c_void_p
kernel32.WaitForSingleObject.argtypes = (ctypes.c_void_p, ctypes.c_uint)
kernel32.CloseHandle.argtypes = (ctypes.c_void_p,)


def pid_alive(pid: int) -> bool:
    """The process is still running (a killed owner's heartbeat is fresh for up to 1 s more)."""
    h = kernel32.OpenProcess(0x100000, False, pid)                      # SYNCHRONIZE
    if not h:
        return ctypes.get_last_error() == 5                             # (denied: it is there, of another elevation)
    try:
        return kernel32.WaitForSingleObject(h, 0) == 258                # WAIT_TIMEOUT: not signalled = running
    finally:
        kernel32.CloseHandle(h)


def elevated() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except OSError:
        return False


def game_to_front(title: str = "MapleStory") -> bool:
    """The game window made the foreground again (we are the foreground after the click, so Windows lets us). Nothing
    is sent to the game."""
    hwnd = user32.FindWindowW(None, title)
    if not hwnd:
        return False
    fg = user32.GetForegroundWindow()
    if fg == hwnd:
        return True
    a, b = kernel32.GetCurrentThreadId(), user32.GetWindowThreadProcessId(fg, None)
    user32.AttachThreadInput(a, b, True)
    try:
        user32.SetForegroundWindow(hwnd)
    finally:
        user32.AttachThreadInput(a, b, False)
    return user32.GetForegroundWindow() == hwnd


class PROCESSENTRY32(ctypes.Structure):
    _fields_ = [("dwSize", ctypes.c_ulong), ("cntUsage", ctypes.c_ulong), ("th32ProcessID", ctypes.c_ulong),
                ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", ctypes.c_ulong), ("cntThreads", ctypes.c_ulong),
                ("th32ParentProcessID", ctypes.c_ulong), ("pcPriClassBase", ctypes.c_long), ("dwFlags", ctypes.c_ulong),
                ("szExeFile", ctypes.c_char * 260)]


def parent_of(pid: int) -> int | None:
    """The parent process of `pid` (a venv's python.exe is a launcher: the program runs in its child)."""
    kernel32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
    snap = kernel32.CreateToolhelp32Snapshot(2, 0)                     # TH32CS_SNAPPROCESS
    if not snap or snap == ctypes.c_void_p(-1).value:
        return None
    try:
        e = PROCESSENTRY32()
        e.dwSize = ctypes.sizeof(e)
        ok = kernel32.Process32First(ctypes.c_void_p(snap), ctypes.byref(e))
        while ok:
            if e.th32ProcessID == pid:
                return e.th32ParentProcessID
            ok = kernel32.Process32Next(ctypes.c_void_p(snap), ctypes.byref(e))
    finally:
        kernel32.CloseHandle(ctypes.c_void_p(snap))
    return None


class PaintTimer(QObject):
    """The whole window's paint time: Qt paints every dirty child in one UpdateRequest of the top-level window."""

    def __init__(self, win):
        super().__init__()
        self.win, self.ms, self.busy = win, [], False
        win.installEventFilter(self)

    def eventFilter(self, obj, ev):
        if obj is self.win and ev.type() == QEvent.UpdateRequest and not self.busy:
            self.busy = True
            t = time.perf_counter()
            type(obj).event(obj, ev)
            self.ms.append((time.perf_counter() - t) * 1000)
            self.busy = False
            return True
        return False


class Dashboard:
    def __init__(self, a, say=print):
        self.a, self.say = a, say
        self.qapp = B.app(sys.argv[:1])
        self.cmd = Commands(a.prefix)                              # Taken: another dashboard (raised to main)
        self.reader = Reader(a.prefix, retry_s=0.25)
        self.view = View(self.reader, a.mode, keep_keys=bool(a.dump))
        self.board = B.Board(a.mode)
        self.btn = self.board.w["buttons"].btn
        for name, b in self.btn.items():
            b.clicked.connect(lambda name=name: self.press(name))
        self.pending = {}                                          # button -> (command number, sent at)
        self.notes = {}                                            # button -> (word, until)
        self.child = None                                          # the `record` we started
        self.child_rec = None                                      # its recording: None / "asked" / "running"
        self.closing = False
        self.file_state = (None, None)                             # without a bot: (the file's stamp, it reads)
        self._file_t = 0.0
        self.dump_ticks = self._dump_ticks()
        self.dump_out = open(a.dump, "w", encoding="utf-8") if a.dump else None
        self.measure = PaintTimer(self.board) if a.measure else None
        self.t0, self.c0 = time.perf_counter(), time.process_time()
        self.presenter, self.pres_error, self.bgr_t = None, "", 0.0
        self.timer = QTimer()
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.timeout.connect(self.tick)

    # ---- the loop
    def run(self) -> int:
        if self.a.screen is not None:
            screens = QApplication.screens()
            self.board.move(screens[min(self.a.screen, len(screens) - 1)].geometry().topLeft())
        self.board.show()
        QTimer.singleShot(0, self.start_presenter)
        self.timer.start(POLL_MS)
        if self.a.seconds:
            QTimer.singleShot(int(self.a.seconds * 1000), self.close)
        if getattr(self.a, "stop", None):                          # (a test's end: closed as by Exit)
            self._stop_t = QTimer()
            self._stop_t.timeout.connect(lambda: Path(self.a.stop).exists() and self.close())
            self._stop_t.start(250)
        self.qapp.exec()
        return 0

    def tick(self) -> None:
        self.cmd.beat(self.board.pic is not None and self.board.isVisible())
        changed = self.view.poll(frames=self.board.pic is not None)
        if "frame" in changed:
            self.bgr_t = time.perf_counter()
        self.hole(changed)
        self.board.refresh(self.view, changed)
        self.buttons()
        self.childcare()
        if self.dump_out is not None and "snap" in changed:
            self._dump()

    # ---- the hole (D6)
    def start_presenter(self) -> None:
        """The GPU picture on the hole's native child (a real Windows window only: not on the offscreen platform)."""
        if self.board.gpu is None or self.presenter is not None:
            return
        if QApplication.platformName() != "windows":
            self.pres_error = f"no GPU picture on the {QApplication.platformName()} platform"
            return
        from .hole import Presenter
        try:
            self.presenter = Presenter(int(self.board.gpu.winId()), self.a.prefix).start()
        except OSError as e:
            self.pres_error = f"the GPU picture could not start ({e})"
            self.say(self.pres_error)
            return
        if self.presenter.note:
            self.say(f"the hole's picture: {self.presenter.note}")

    def hole(self, changed) -> None:
        """The hole's face: the card's picture while it comes, a BGR block's on Qt, else the reason; the Status says
        when the game window is not seen (the corner's cut)."""
        if self.board.face is None:
            return
        now, pres, note, reason = time.perf_counter(), self.presenter, "", ""
        if pres is not None and pres.form == "card" and now - pres.got < FACE_S:
            shows = "card"
            if pres.last and pres.last["corner"]:
                note = "the game window is not seen: the hole shows the card's top-right corner"
        elif now - self.bgr_t < FACE_S:
            shows = "bgr"
        else:
            shows, reason = "face", self.face_reason(now)
        self.board.hole(shows, reason)
        if note != self.view.hole:
            self.view.hole = note
            changed.add("hole")

    def face_reason(self, now: float) -> str:
        b, pres = self.view.bot, self.presenter
        if b is None or b["program"] == "none":
            return "no picture: no card program runs (record --card or serve --card --observe)"
        if b["phase"] == "gone" or not b["alive"] or (b["age_ms"] > 100 and not pid_alive(b["pid"])):
            return "no picture: the card program is gone"
        if pres is None and self.pres_error:
            return f"no picture: {self.pres_error}"
        if pres is not None and pres.error:
            return f"no picture: {pres.error}"
        last = max(pres.got if pres else 0.0, self.bgr_t)
        return (f"no picture: no frame from the card program for {now - last:.0f} s" if last else
                "no picture: no frame from the card program yet")

    # ---- the buttons
    def bot(self) -> dict | None:
        """The bot's header while it is alive and present."""
        b = self.view.bot
        if b is None or b["program"] == "none" or b["phase"] in ("gone", "none") or not b["alive"]:
            return None
        return b

    def offered(self) -> dict:
        b = self.bot()
        prog, ph = (b or {}).get("program"), (b or {}).get("phase")
        rec = bool(b and b["rec"])
        on = dict.fromkeys(self.btn, False)
        on.update(character=True, exit=True)
        about = (self.view.about_d or {}) if b is not None else {}
        card = bool(about.get("card"))
        if prog == "serve" and card and about.get("hunts"):         # the card hunt (step 10)
            reads = ph in POLLED or ph in IN_HUNT
            on.update(hunt=ph == "observing", stop=ph in IN_HUNT, mark=ph == "observing", mode=ph == "observing",
                      flag=reads, control=reads)
        elif prog == "serve" and card:              # D6: an observing owner presses no key of the bot's
            on.update(flag=ph in POLLED, control="keys" in about and ph in POLLED)
        elif prog == "record" and card:             # it records from its start; Rec stop ends it and the program
            on.update(rec_stop=rec and ph == "recording")
        elif prog == "serve":
            on.update(hunt=ph == "idle", stop=ph in ("hunt starting", "hunting", "paused"), record=not rec,
                      rec_stop=rec, mark=ph == "idle", flag=True, mode=ph == "idle")
        elif prog == "record":
            on.update(record=not rec and ph == "idle", rec_stop=rec)
        elif prog == "replay":
            on.update(stop=True)
        elif b is None:
            on.update(record=self.child is None)
        return on

    def buttons(self) -> None:
        now = time.perf_counter()
        ack = self.view.bot["ack"] if self.view.bot else 0
        for name, (n, t) in list(self.pending.items()):
            if ack >= n:
                del self.pending[name]
            elif now - t > ACK_S:
                del self.pending[name]
                self.notes[name] = ("no answer", now + NOTE_S)
        on = self.offered()
        for name, b in self.btn.items():
            note = self.notes.get(name)
            if note and now > note[1]:
                del self.notes[name]
                note = None
            if name == "record" and self.child is not None and self.child_rec is None and self.bot() is None:
                note = ("starting", now + 1)
            state = "down" if name in self.pending else "note" if note else "ready" if on[name] else "off"
            b.set(state, note=note[0] if note else "")
        b = self.bot()
        self.btn["mode"].set(label=f"Mode: {b['mode']}" if b and b["program"] == "serve" else "Mode: -")
        self.btn["character"].set(style="orange" if self.file_bad() else "blue")
        self.btn["control"].set(lit=b is not None and (self.view.about_d or {}).get("keys") == "user")

    def press(self, name: str) -> None:
        if self.btn[name].state in ("off", "down"):
            return
        if name == "exit":
            return self.close()
        if name == "character":
            return self.open_character()
        if name == "record" and self.bot() is None:
            return self.start_child()
        kind = {"record": "rec_start"}.get(name, name)
        self.pending[name] = (self.cmd.send(kind), time.perf_counter())
        self.btn[name].set("down")

    # ---- record with nothing running
    def start_child(self) -> None:
        """Card mode: `record --card --no-view` with the label `ui-recording` (D6; it records at once, the dashboard's hole
        is its window); else `record` (D1: asked to start once it is up)."""
        self.child_card = self.a.mode == "card"
        cmd = [sys.executable, "-m", "neuro", "record"] + (["--card", "--no-view", "--label", UI_LABEL]
                                                           if self.child_card else [])
        cmd += ["--character", self.a.character] if self.a.character else []
        self.child_t, self.child_rec, self._kin = time.perf_counter(), None, {}
        self.child = subprocess.Popen(cmd, cwd=str(ROOT), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                      stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.say(f"started `neuro record` (pid {self.child.pid}, {self.child_t:.4f} s on perf_counter): "
                 f"{' '.join(cmd[1:])}")

    def childcare(self) -> None:
        c = self.child
        if c is None:
            return
        if c.poll() is not None:
            self.say(f"the `record` we started has ended (code {c.returncode})")
            self.child = self.child_rec = None
            return
        b = self.bot()
        ours = b is not None and b["program"] == "record" and self.is_child(b["pid"])
        if getattr(self, "child_card", False):          # `record --card`: no rec_start, it ends itself at Rec stop
            if self.child_rec is None and ours and b["rec"]:
                self.child_rec = "running"
                self.say(f"`record --card` is up and recording {time.perf_counter() - self.child_t:.2f} s after the click")
            elif self.child_rec is None and time.perf_counter() - self.child_t > CHILD_WAIT_S:
                self.say(f"the `record --card` we started gave no heartbeat in {CHILD_WAIT_S:g} s: ended")
                c.kill()
            return
        if self.child_rec is None and ours and b["phase"] == "idle":
            front = game_to_front()
            self.child_rec = "asked"
            self.pending["record"] = (self.cmd.send("rec_start"), time.perf_counter())
            self.say(f"the child is up {time.perf_counter() - self.child_t:.2f} s after the click; the game "
                     f"{'is the foreground again' if front else 'could NOT be made the foreground'}; rec_start sent")
        elif self.child_rec == "asked" and ours and b["rec"]:
            self.child_rec = "running"
            self.say(f"recording started {time.perf_counter() - self.child_t:.2f} s after the click")
        elif self.child_rec == "running" and ours and not b["rec"] and b["phase"] == "idle":
            self.say("the recording has ended and is filing: the `record` we started is sent quit")
            self.cmd.send("quit")
            self.child_rec = "quit"
        elif self.child_rec is None and time.perf_counter() - self.child_t > CHILD_WAIT_S:
            self.say(f"the `record` we started gave no heartbeat in {CHILD_WAIT_S:g} s: ended")
            c.kill()

    def is_child(self, pid: int) -> bool:
        """The bot's process is the `record` we started, or the program its launcher started."""
        if self.child is None:
            return False
        if pid not in self._kin:
            self._kin[pid] = pid == self.child.pid or parent_of(pid) == self.child.pid
        return self._kin[pid]

    # ---- the character's file
    def character_file(self) -> Path | None:
        b, about = self.bot(), self.view.about_d or {}
        if b is not None and about.get("file"):
            return Path(about["file"])
        from ..profile import path_of, active_name
        return path_of(self.a.character or active_name())

    def file_bad(self) -> bool:
        b, about = self.bot(), self.view.about_d or {}
        if b is not None and "file_ok" in about:
            return not about["file_ok"]
        now = time.perf_counter()
        if now - self._file_t >= 1.0:
            self._file_t = now
            p = self.character_file()
            try:
                st = p.stat()
                stamp = (st.st_mtime_ns, st.st_size)
            except OSError:
                stamp = None
            if stamp != self.file_state[0]:
                from ..profile import load
                try:
                    load(p)
                    ok = stamp is not None
                except Exception:                                  # noqa: BLE001 - any reason a file does not read
                    ok = False
                self.file_state = (stamp, ok)
        return self.file_state[1] is False

    def open_character(self) -> None:
        p = self.character_file()
        if p is None:
            return
        subprocess.Popen(["notepad.exe", str(p)], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.say(f"Character: {p} opened in Notepad")

    # ---- the end
    def close(self) -> None:
        if self.closing:
            return
        self.closing = True
        if self.bot() is not None:                                 # Exit quits any bot, a `record` the user
            n = self.cmd.send("quit")                              # started too (D1)
            end = time.perf_counter() + QUIT_WAIT_S
            while time.perf_counter() < end:
                self.cmd.beat(False)
                b = self.reader.bot()
                if not b["alive"] or b["phase"] == "gone":
                    break
                time.sleep(0.01)
            self.say(f"Exit: quit sent to the bot (command {n})")
        if self.child is not None and self.child.poll() is None:
            try:
                self.child.wait(QUIT_WAIT_S)
            except subprocess.TimeoutExpired:
                self.say("the `record` we started did not end: left running")
        self.finish()
        self.qapp.quit()

    def finish(self) -> None:
        if self.measure is not None:
            wall = time.perf_counter() - self.t0
            cpu = (time.process_time() - self.c0) / wall * 100
            res = {"seconds": round(wall, 2), "cpu_pct_of_one_core": round(cpu, 2), "snapshots": self.view.snaps,
                   "paint_ms": summary(self.measure.ms), "picture_paints": self.board.pic.paints if self.board.pic else 0,
                   "mode": self.a.mode, "frames_asked": self.board.pic is not None}
            pres = self.presenter
            hole = {"note": pres.note if pres else "", "error": pres.error if pres else self.pres_error,
                    "shown": list(pres.shown) if pres else []}
            self.say(json.dumps({**res, "hole_shown": len(hole["shown"]), "hole_error": hole["error"]}))
            Path(self.a.measure).write_text(json.dumps({**res, "hole": hole}), encoding="utf-8")
        if self.presenter is not None:
            self.presenter.close()
        if self.dump_out is not None:
            v = self.view
            self.dump_out.write(json.dumps({"end": True, "lines": [list(x) for x in v.lines],
                                            "keys_seen": v.keys_seen, "lost_lines": self.reader.lost_lines}) + "\n")
            self.dump_out.close()
        self.reader.close()
        self.cmd.close()

    # ---- the test hook (gate G2.2)
    def _dump_ticks(self):
        if not self.a.dump_ticks:
            return None
        return set(json.loads(Path(self.a.dump_ticks).read_text(encoding="utf-8")))

    def _dump(self) -> None:
        v = self.view
        tick = (v.snap or {}).get("tick")
        if self.dump_ticks is not None and tick not in self.dump_ticks:
            return
        d = v.dump()
        d["run"] = (v.snap or {}).get("run")                    # (a card observe's runs number their looks afresh)
        d["painted"] = {k: w.model for k, w in self.board.w.items() if hasattr(w, "model")}
        self.dump_out.write(json.dumps(d, default=str) + "\n")


def summary(xs) -> dict:
    xs = sorted(xs)
    if not xs:
        return {"n": 0}
    q = lambda p: xs[min(len(xs) - 1, int(p * len(xs)))]            # noqa: E731
    return {"n": len(xs), "p50": round(q(.5), 3), "p99": round(q(.99), 3), "max": round(xs[-1], 3)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="neuro dash", description="the dashboard (PLAN-dashboard.md)")
    ap.add_argument("--mode", choices=("card", "local", "window"), default="card",
                    help="card: full screen, the game's picture from the bot's frame block; local: full screen with "
                         "the game's own window in the hole; window: a plain window, for development")
    ap.add_argument("--character", default=None, help="the character for Record (with no bot running) and Character")
    ap.add_argument("--screen", type=int, default=None, help="the monitor to show it on (Qt's screen number)")
    ap.add_argument("--prefix", default=PREFIX, help=argparse.SUPPRESS)
    ap.add_argument("--seconds", type=float, default=0.0, help=argparse.SUPPRESS)
    ap.add_argument("--dump", default=None, help=argparse.SUPPRESS)          # the test hook: what the widgets show
    ap.add_argument("--dump-ticks", default=None, help=argparse.SUPPRESS)    # ... on these ticks (a JSON list)
    ap.add_argument("--measure", default=None, help=argparse.SUPPRESS)       # the cost: CPU and paint times -> FILE
    ap.add_argument("--stop", default=None, help=argparse.SUPPRESS)          # closes as by Exit when FILE appears
    a = ap.parse_args(argv)
    if not elevated():
        print("note: not elevated - an elevated bot's blocks cannot be opened from here (run the console as admin)")
    try:
        d = Dashboard(a)
    except Taken:
        print("another dashboard is running: this one ends")
        return 1
    return d.run()
