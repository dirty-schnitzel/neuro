"""Letter d: the prototype's own window driven with no window (Qt's offscreen platform) and key events posted in this process: play, the menu, another map and character, a lost focus, quit.
    python tools/sim/d_try.py"""
import json, os, sys, threading, time
from pathlib import Path
os.environ["QT_QPA_PLATFORM"] = "offscreen"; sys.argv = [sys.argv[0]]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import d_play as M
from PySide6.QtCore import QCoreApplication as Q, QEvent, Qt
from PySide6.QtGui import QFocusEvent, QKeyEvent
app = M.QApplication([]); win = M.Window(M.A); win.show(); L = []


def key(name, hold=.05, wait=.15):
    for ty in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
        Q.postEvent(win, QKeyEvent(ty, 0, Qt.KeyboardModifier.NoModifier, 0, M.CODE[name], 0)); time.sleep(hold if ty == QEvent.Type.KeyPress else wait)


def go():
    time.sleep(1); r = win.setup.roles
    key(r["buff:Haste"], wait=.7); key(r["buff:Claw Booster"], wait=.7); key("right", .8); key(r["jump"], wait=.05); key(r["attack"], wait=1); key(r["attack"], 1.5); key(r["mp:2"], wait=.8); key(r["hide"]); L.append(("played", win.w.kills, win.w.mp, win.w.buffs.active, win.w.msg))
    key("esc"); t = win.w.t; time.sleep(.5); L.append(("menu: the world stands", win.w.t - t)); win.picture.copy().save(str(M.P.OUT / "look_menu.png"))
    for k in ("down", "right", "right", "down", "right", "down", "right", "down", "enter"): key(k)
    time.sleep(4); L.append(("other run", win.map, win.who, win.seed, win.w.t)); key("right", .5); key(win.setup.roles["jump"], wait=.6)
    Q.postEvent(win, QFocusEvent(QEvent.Type.FocusOut)); time.sleep(.3); t = win.w.t; time.sleep(.5); L.append(("no focus: stands", win.w.t - t, win.paused is not None)); Q.postEvent(win, QFocusEvent(QEvent.Type.FocusIn)); time.sleep(.5); L.append(("goes on", win.w.t - t)); win.picture.copy().save(str(M.P.OUT / "look_play.png"))
    key("esc"); [key("up") for _ in range(1)]; key("enter")
threading.Thread(target=go, daemon=True).start(); threading.Timer(60, lambda: os._exit(3)).start.__call__() if False else None
app.exec(); print(*L, sep="\n"); f = sorted((M.P.OUT / "play").glob("*.jsonl"))[-2:]
for p in f: q = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()]; print(p.name, len(q), [x for x in q if "k" in x][:4], q[-1])
