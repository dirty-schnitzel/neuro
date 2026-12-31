"""PLAN-simulator, step 8's gate: the menu. Everything through the window's own keys and mouse, posted into this process's own queue; no window opens (Qt's off-screen platform), no graphics
card. A SIMULATION: nothing here reads the game or sends it a key.

    python tools/sim/s8_gate.py a            every field of every page changed by keys and again by the mouse, the settings file before and after; profiles/ before and after; (c) with it
    python tools/sim/s8_gate.py b            an experiment of two settings and one of one, started in the app; the same files given to the command line by hand: the same to the digit
    python tools/sim/s8_gate.py d [--pin]    3,600 pictures a cell at 60 a second while an experiment started in the app keeps 4 workers busy; the menu open every 20 s for 5 s, walked through
    python tools/sim/s8_gate.py bot [--pin]  the bot watched at 1 and 16 times, alone and beside 4 workers
    python tools/sim/s8_gate.py pages        a picture of every page -> s8/pages/, and one sheet of all

-> F:\\dev\\maple-corpus\\work\\simulator-plan\\s8\\<part>.json"""
import argparse
import ctypes
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tools" / "sim")]
from PySide6.QtCore import QCoreApplication, QEvent, QPointF, Qt  # noqa: E402
from PySide6.QtGui import QKeyEvent, QMouseEvent  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from neuro.sim import experiment as X  # noqa: E402
from neuro.sim import maps as M  # noqa: E402
from neuro.sim.app.board import ROW, ROWS  # noqa: E402
from neuro.sim.app.board import X as BX  # noqa: E402
from neuro.sim.app.board import Y as BY  # noqa: E402
from neuro.sim.app.lab import Lab  # noqa: E402
from neuro.sim.app.prefs import Prefs  # noqa: E402
from neuro.sim.app.session import settings_of  # noqa: E402
from neuro.sim.app.window import Window  # noqa: E402
from neuro.sim.draw.paint import MARK, bgr, changes  # noqa: E402
from neuro.sim.players.keys import CODES  # noqa: E402
from neuro.sim.settings import Settings  # noqa: E402

QT = QApplication([])
OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\s8")
CELLS = {"HHG2": (10001011, "Neuralz"), "L1": (10003061, "Beeperz"), "AT4": (10005063, "JenkinsJob2")}
NOT_THE_GAMES_MATTER = ("start", "seed", "seconds", "character.exp")            # which floor, which luck, how long, how far into his level: the game has them all
now = time.perf_counter


def window(cell: str, folder: Path, who="you", speed=1.0) -> Window:
    m, c = CELLS[cell]
    w = Window(settings_of(m, c, 5, who), log=folder / "play", beat=False, speed=speed, lab=Lab(folder / "bank" / "work" / "sim"), prefs=Prefs(folder / "own" / "app.json"))
    w.warn = False
    return w


def fresh(name: str) -> Path:
    d = OUT / name
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    return d


# ---- hands ------------------------------------------------------------------------------------------------------------------
def post(w, name: str, down: bool) -> None:
    QCoreApplication.postEvent(w, QKeyEvent(QEvent.Type.KeyPress if down else QEvent.Type.KeyRelease, 0, Qt.KeyboardModifier.NoModifier, 0, CODES[name], 0, name if len(name) == 1 else ""))


def tap(w, *names) -> None:
    for n in names:
        post(w, n, True), post(w, n, False)
        QCoreApplication.sendPostedEvents(w)


def click(w, what: str, i) -> None:
    """On what the plate has laid there."""
    w.step()
    r = next(r for r, a, j in w.board.hits if (a, j) == (what, i))
    at = QPointF((BX + r.center().x()) * w.scale, (BY + r.center().y()) * w.scale)
    for kind in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease):
        QCoreApplication.postEvent(w, QMouseEvent(kind, at, at, Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier))
    QCoreApplication.sendPostedEvents(w)


def to(w, i: int) -> None:
    """The mark on row i, by keys."""
    tap(w, "home")
    for _ in range(400):
        if w.menu.at.get(w.menu.where) == i:
            return
        tap(w, "down")
    raise RuntimeError(f"row {i} of {w.menu.where} is not reached")


def hashes() -> dict:
    return {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT / "profiles").rglob("*") if p.is_file()}


def flat(d: dict, at="") -> dict:
    out = {}
    for k, v in d.items():
        out |= flat(v, f"{at}{k}.") if isinstance(v, dict) and v else {f"{at}{k}": v}
    return out


# ---- (a), (c) ---------------------------------------------------------------------------------------------------------------
def a(_) -> None:
    folder, was, r = fresh("a"), hashes(), {"cells": {}, "wrong": []}
    f = folder / "settings.json"

    def file(w) -> dict:
        """What a save would write."""
        w.menu.settings().save(f)
        return flat(json.loads(f.read_text(encoding="utf-8")))

    def place(id: str) -> str:
        """Where in the file a field's value is."""
        for cut, there in (("character.changes.gear.worn.", "character.changes.gear.worn"), ("character.changes.stars.", "character.changes.stars"), ("character.buffs.", "character.buffs"),
                           ("character.changes.potions.", "character.changes.potions"), ("character.changes.points.", "character.changes.points")):
            if id.startswith(cut):
                return there
        return id.rpartition(".")[0] if id.startswith("mobs.kinds.") else id

    def field(w, i: int, mouse: bool, tell: dict) -> None:
        m = w.menu
        x, before = m.rows()[i].field, file(w)
        if x.id in ("who", "speed", "scale", "character.profile", "runs", "first", "workers", "beside", "keep", "name", "kept_as") or x.id.startswith(("side.", "key.")):
            return                              # (the ones of the program, gone through below)
        if not mouse:
            to(w, i)
        how = x.how
        if how == "pick":
            click(w, "row", i) if mouse else tap(w, "enter")
            k = next(k for k, q in enumerate(m.list.items) if not q.on and not q.warn)
            if mouse:
                for _ in range(200):
                    if m.list.top <= k < m.list.top + 20:
                        break
                    m.wheel(3 if k > m.list.at else -3)
                click(w, "item", k)
            else:
                tap(w, "home", *["down"] * k, "enter")
            if m.list is not None:              # (floors are marked: the list stays)
                tap(w, "esc")
        elif how == "type":
            tap(w, "1", "enter")
        else:
            for go in ("more", "less", "less"):
                if file(w) == before:
                    click(w, go, i) if mouse else tap(w, "right" if go == "more" else "left")
        after = file(w)
        diff = {k for k in {*before, *after} if before.get(k) != after.get(k)}
        if not diff:
            tell["cannot be other"].append(x.id)
            return
        there = place(x.id)
        if not all(k == there or k.startswith(f"{there}.") or there.startswith(f"{k}.") for k in diff):
            r["wrong"].append([x.id, "changed", sorted(diff)])
        q = m.rows()[i].field
        real = x.id not in ("seed", "seconds")
        if real and not q.changed():
            r["wrong"].append([x.id, "is not marked in the menu"])
        s = m.settings()
        if x.id.startswith("player.") or x.id in NOT_THE_GAMES_MATTER:
            tell["not of the environment"] += 1
            if s.changed():
                r["wrong"].append([x.id, "is called a change of the game", s.changed()])
        else:                                   # (c): in the settings, on the picture, in a result's head
            n = X.notes({"settings": {"A": s.to_dict()}, "seeds": [1], "apart": None, "engine": "x"}, [])
            if len(s.changed()) != 1 or not changes(s) or not any(warns and s.changed()[0] in t for t, warns in n):
                r["wrong"].append([x.id, "is not marked in a result", s.changed()])
            tell["marked"] += 1
        if real:
            click(w, "undo", i) if mouse else tap(w, "backspace")
        else:
            tap(w, "left") if how != "pick" else None
        if file(w) != before:
            r["wrong"].append([x.id, "is not as before when it is put back"])
            m.q.undo_all()
        tell["fields"] += 1

    for cell in CELLS:
        for mouse in (False, True):
            w = window(cell, folder / f"{cell}{mouse:d}")
            w.show_menu()
            tell = r["cells"][f"{cell}, by {'mouse' if mouse else 'keys'}"] = {"fields": 0, "marked": 0, "not of the environment": 0, "cannot be other": []}

            def through(page: str) -> None:
                m = w.menu
                for i in range(len(m.rows())):
                    if mouse and not m.top.get(m.where, 0) <= i < m.top.get(m.where, 0) + 22:
                        m.top[m.where] = min(i, max(0, len(m.rows()) - 22))
                        m.n += 1
                    if m.rows()[i].kind == "value":
                        field(w, i, mouse, tell)
                    elif m.rows()[i].kind == "open" and not m.sub and page != "play":
                        click(w, "row", i) if mouse else (to(w, i), tap(w, "enter"))
                        through("under")
                        tap(w, "esc")
            for page in ("play", "character", "environment", "bot"):
                click(w, "page", page) if mouse else None
                while w.menu.page != page:
                    tap(w, "tab")
                through(page)
            w.close()
        print(cell, r["cells"][f"{cell}, by keys"], r["cells"][f"{cell}, by mouse"], flush=True)

    # every map and character, every key, the experiment's own fields
    w = window("L1", folder / "rest")
    w.show_menu("map")
    n = 0
    for k in M.maps():
        w.menu.go("map")
        tap(w, *str(k)), tap(w, "enter")
        n += file(w)["map"] == k and w.menu.page == "play"
    r["maps chosen"], r["characters"] = f"{n} of {len(M.maps())}", {}
    for c in M.characters():
        w.menu.go("play")
        i = next(i for i, q in enumerate(w.menu.rows()) if q.field is not None and q.field.id == "character.profile")
        to(w, i), tap(w, "enter")
        w.menu.list.at = next(k for k, q in enumerate(w.menu.list.items) if q.value == c)
        tap(w, "enter")
        taken = file(w)["character.profile"] == c
        r["characters"][c] = "taken" if taken else w.menu.said
        if taken == (M.why_not(c) is not None):
            r["wrong"].append([c, "taken" if taken else "refused"])
        tap(w, "esc") if w.menu.list is not None else None
    w.menu.q.choose_character("Beeperz")
    s, own = file(w), folder / "rest" / "own" / "app.json"
    w.menu.go("controls")
    keys = 0
    for i, q in enumerate(w.menu.rows()):
        if q.kind == "value" and q.field.id.startswith("key."):
            role = q.field.id.removeprefix("key.")
            to(w, i), tap(w, "enter", "f7")
            keys += json.loads(own.read_text(encoding="utf-8"))["keys"].get("Beeperz") == {role: "f7"}
            tap(w, "backspace")
    r["keys given"], r["the keys' file at the end"] = f"{keys} of {len(w.menu.prefs.of(w.menu.q.sheet.prof))}", json.loads(own.read_text(encoding="utf-8"))
    if file(w) != s:
        r["wrong"].append(["controls", "changed the settings"])
    w.menu.go("experiment")
    for text, typed, get in (("runs of each", "7", lambda: w.menu.runs), ("first seed", "3", lambda: w.menu.first), ("programs", "2", lambda: w.menu.workers), ("name", "x", lambda: w.menu.name)):
        i = next(i for i, q in enumerate(w.menu.rows()) if q.text.startswith(text))
        to(w, i), tap(w, typed, "enter")
        if str(get()) != typed:
            r["wrong"].append([text, get()])
    w.close()
    r["profiles unchanged"], r["profile files"] = hashes() == was, len(was)
    done("a", r)
    print(json.dumps({k: v for k, v in r.items() if k != "characters"}, indent=1))


# ---- (b) --------------------------------------------------------------------------------------------------------------------
def b(_) -> None:
    folder, r = fresh("b"), {}
    w = window("HHG2", folder)
    for name, change in (("one setting", False), ("two settings", True)):
        w.show_menu("environment")
        if change:
            i = next(i for i, q in enumerate(w.menu.rows()) if q.text == "HP of all mobs")
            to(w, i), tap(w, "1", ".", "3", "enter")
        w.menu.go("experiment")
        for text, typed in (("runs of each", "6"), ("a run lasts", "120"), ("name", name.replace(" ", "")[:3])):
            i = next(i for i, q in enumerate(w.menu.rows()) if q.text == text)
            to(w, i), tap(w, *typed, "enter")
        to(w, next(i for i, q in enumerate(w.menu.rows()) if q.text == "Start")), tap(w, "enter")
        n, t0 = w.menu.lab.name, now()
        tap(w, "esc")
        while w.lab.p is not None:                                              # (it is played on beside it)
            w.t0 -= 0.0
            w.step(), time.sleep(0.016)
        app, by = w.lab.root / n, folder / "by_hand"
        files = [str(p) for p in ([app / "setting.json"] if not change else [app / "A.json", app / "B.json"])]
        c = [sys.executable, "-m", "neuro", "sim", "compare" if change else "run", *files, "--seeds", "6", "--name", n]
        out = subprocess.run(c, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", env={**os.environ, "MAPLE_CORPUS": str(by), "PYTHONUTF8": "1"}).stdout
        hand = by / "work" / "sim" / n
        rows = [sorted(json.dumps({k: v for k, v in json.loads(x).items() if k != "cpu"}) for x in (d / "runs.jsonl").read_text(encoding="utf-8").splitlines()) for d in (app, hand)]
        q = w.lab.read(n)
        r[name] = {"command": " ".join(c[1:]), "runs": len(rows[0]), "the same rows, every figure and digest": rows[0] == rows[1], "the same table.csv": (app / "table.csv").read_bytes() == (hand / "table.csv").read_bytes(),
                   "the app shows the command's lines": all(x in out for x in X.lines(q.head, q.body)), "seconds": round(now() - t0, 1)}
        print(name, r[name], flush=True)
    w.close()
    done("b", r)


# ---- (d) --------------------------------------------------------------------------------------------------------------------
def quiet(pin: bool) -> dict:
    hunt = X.live_hunt()
    if hunt:
        sys.exit(f"{hunt} is on: no speed measured")
    if pin:
        ctypes.windll.kernel32.SetProcessAffinityMask(ctypes.c_void_p(-1), 0xFFFF)
    return {"at": time.strftime("%Y-%m-%d %H:%M"), "load": load(), "pinned": pin}


def load() -> int:
    r = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor).LoadPercentage"], capture_output=True, text=True, creationflags=0x08000000)
    return int(r.stdout.strip() or -1)


def busy(w, runs=200, seconds=600) -> None:
    """An experiment started in the app: four workers."""
    w.show_menu("experiment")
    for text, typed in (("runs of each", str(runs)), ("a run lasts", str(seconds)), ("name", "load")):
        i = next(i for i, q in enumerate(w.menu.rows()) if q.text == text)
        to(w, i), tap(w, *typed, "enter")
    to(w, next(i for i, q in enumerate(w.menu.rows()) if q.text == "Start")), tap(w, "enter", "esc")
    t = now()
    while w.lab._done("load") < 4:                                              # (all four are at it, and past their imports)
        w.step(), time.sleep(0.05)
        if now() - t > 300:
            raise RuntimeError(w.lab.look())


def told(v: list) -> dict:
    q = sorted(1000 * x for x in v)
    return {"p50": round(q[len(q) // 2], 2), "p99": round(q[int(0.99 * len(q))], 2), "p99.9": round(q[int(0.999 * len(q))], 2), "max": round(q[-1], 2)}


def d(a_) -> None:
    r = {**quiet(a_.pin), "cells": {}}
    for cell in a_.cells or CELLS:
        w = window(cell, fresh(f"d_{cell}"))
        w.lab.root.mkdir(parents=True, exist_ok=True)
        busy(w, 100)
        r[f"{cell} load"] = load()
        keys = {v: k for k, v in w.s.roles.items()}
        walk = [(0.0, "right", 1), (0.2, "attack", 1), (1.5, "jump", 1), (1.6, "jump", 0), (3.0, "right", 0), (3.1, "left", 1), (4.4, "jump", 1), (4.5, "jump", 0), (5.8, "attack", 0), (5.9, "left", 0)]
        cost, menu, late, t0, n = [], [], [], now(), 0
        for i in range(3600):
            due = t0 + i / 60
            time.sleep(max(0.0, due - now()))
            late.append(now() - due)
            k = i % 1200
            if k in (900, 1199):
                post(w, "esc", True), post(w, "esc", False)
            elif 900 < k < 1199:
                if k % 6 == 0:                                                  # ten keys a second: through every page and a list
                    name = ("down", "right", "down", "tab", "down", "left", "backspace")[k // 6 % 7]
                    post(w, name, True), post(w, name, False)
            else:
                t = (k / 60) % 6.0
                for at, role, down in walk:
                    if t <= at < t + 1 / 60 - 1e-9:
                        post(w, keys[role], bool(down))
                        n += 1
            b0 = now()
            QT.processEvents()
            w.step()
            (menu if w.shown else cost).append(now() - b0)
        every = cost + menu
        g = w.lab.look()
        r["cells"][cell] = {"pictures": len(every), "all, ms": told(every), "played, ms": told(cost), "with the menu, ms": [len(menu), told(menu)], "over 16 ms": sum(v > 0.016 for v in every),
                            "share within 16 ms": round(100 * sum(v <= 0.016 for v in every) / len(every), 3), "begun late, ms": told(late), "keys": n, "kills": w.s.show.kills,
                            "the experiment meanwhile": [g.done, g.of], "load after": load()}
        print(cell, r["cells"][cell], flush=True)
        w.close()
    done("d", r)


def bot(a_) -> None:
    r = {**quiet(a_.pin), "rows": []}
    for beside in (False, True):
        for cell in a_.cells or CELLS:
            for speed in (1.0, 16.0):
                w = window(cell, fresh(f"bot_{cell}"), "the bot", speed)
                if beside:
                    busy(w, 100)
                    w.speed = 1.0
                    w.pace(speed)
                t0, sim0, cost = now(), w.s.w.t, []
                for i in range(1200):
                    time.sleep(max(0.0, t0 + i / 60 - now()))
                    b0 = now()
                    QT.processEvents()
                    w.step()
                    cost.append(now() - b0)
                row = {"cell": cell, "asked": speed, "beside 4 workers": beside, "reached": round((w.s.w.t - sim0) / (now() - t0), 2), **told(cost), "over 16 ms": sum(v > 0.016 for v in cost), "stop": w.s.bot.stop}
                r["rows"].append(row)
                print(row, flush=True)
                w.close()
    done("bot", r)


# ---- the pictures for the user ----------------------------------------------------------------------------------------------
def pages(_) -> None:
    from PIL import Image, ImageDraw
    folder, work = fresh("pages"), fresh("pages_work")
    w = window("HHG2", work)
    names = []

    def on(s: float) -> None:
        w.t0 -= s
        w.step()

    def snap(name: str) -> None:
        w.step()
        x, y, mw, mh = MARK
        assert (bgr(w.picture)[y:y + mh, x:x + mw] == bgr(w.s.painter.mark)).all(), name
        w.picture.save(str(folder / f"{len(names) + 1:02d}_{name}.png"))
        names.append(name)

    def row(text: str) -> None:
        to(w, next(i for i, q in enumerate(w.menu.rows()) if q.lives and q.text.startswith(text)))
    on(4.0)
    w.show_menu()
    snap("play")
    w.menu.go("map"), snap("map"), tap(w, *"zombie"), tap(w, "down", "down"), snap("map_search")
    w.menu.go("character"), snap("character")
    row("level"), tap(w, "2", "5", "enter"), row("weapon"), tap(w, "enter", "enter"), snap("gear_search"), tap(w, *"meba", "enter"), snap("gear_numbers")
    tap(w, "esc", "end"), snap("character_changed")
    w.menu.go("environment"), snap("environment"), row("HP of all"), tap(w, "1", ".", "5", "enter"), row("Orange"), tap(w, "enter", "right"), snap("one_kind_of_mob")
    tap(w, "esc"), row("you start"), tap(w, "enter", "up", "up", "up"), snap("floors"), tap(w, "enter")
    w.menu.go("bot"), snap("bot"), row("Change another"), tap(w, "enter", *"walk"), snap("bot_values")
    w.menu.go("controls"), row("jump"), tap(w, "enter"), snap("controls"), tap(w, "x")
    w.menu.go("play"), snap("play_with_changes")
    w.menu.go("saved"), row("name"), tap(w, *"stronger", "enter"), row("Save"), tap(w, "enter"), snap("saved_settings")
    w.menu.go("experiment")
    for text, typed in (("runs of each", "12"), ("a run lasts", "120"), ("name", "stronger")):
        row(text), tap(w, *typed, "enter")
    snap("experiment_set_up"), row("Start"), tap(w, "enter")
    while w.lab._done("stronger") < 8:
        time.sleep(0.1), w.step()
    snap("experiment_runs")
    while w.lab.p is not None:
        time.sleep(0.1), w.step()
    w.step(), snap("experiment_done")
    w.menu.go("results"), snap("results"), tap(w, "enter"), snap("result_table"), tap(w, "right"), snap("result_chart"), tap(w, *["pagedown"] * 2), snap("result_chart_2")
    tap(w, "esc")
    w.menu.go("play"), row("New run"), tap(w, "enter"), on(3.0), snap("played")
    w.close()
    ims = [Image.open(folder / f"{i + 1:02d}_{n}.png").convert("RGB").resize((683, 384), Image.LANCZOS) for i, n in enumerate(names)]
    across = 4
    im = Image.new("RGB", (across * 693, -(-len(ims) // across) * 414), (28, 30, 38))
    p = ImageDraw.Draw(im)
    for i, (q, n) in enumerate(zip(ims, names)):
        x, y = i % across * 693, i // across * 414
        im.paste(q, (x, y + 24)), p.text((x + 6, y + 6), f"{i + 1}  {n.replace('_', ' ')}", (255, 255, 255))
    im.save(OUT / "all_pages.png")
    shutil.rmtree(work, ignore_errors=True)
    print(f"{len(names)} pictures -> {folder}, {OUT / 'all_pages.png'}")


def done(name: str, r: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(r, indent=1, default=str) + "\n", encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("a", "b", "d", "bot", "pages"))
    ap.add_argument("cells", nargs="*", choices=(*CELLS, []))
    ap.add_argument("--pin", action="store_true", help="on the performance cores")
    q = ap.parse_args()
    assert Settings and ROW and ROWS
    globals()[q.what](q)
