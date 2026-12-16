"""The live part of PLAN-dashboard step 1's gates (G1.3, G1.4, G1.6-G1.8), played against a RUNNING serve by a headless
dashboard: it presses the buttons, keeps every snapshot and line, and times each ack and phase. The user puts the game
in front and then keeps the hands off; nothing is pressed here but the dashboard's commands.

    python -m neuro serve runs\\v2\\dash_g1 --brain utility --character NAME --video      (elevated, the game in front)
    python tools/dash/live_gate.py hunt --out DIR [--scale 1]      the 10-minute hunt, then every button between hunts
    python tools/dash/live_gate.py file --out DIR                  the character's file edited in a hunt and between two
    python tools/dash/live_gate.py abort --out DIR                 a hunt ended by the abort, then Exit: serve ends

hunt, its minutes (x scale): 0-4.5 the snapshots read with no dashboard's heartbeat (the cost with nobody watching);
4.5-6.5 the picture asked for as well; 6.5-8.5 forty Flags and, between them, every button that a hunt refuses; 8.5-9.5
Record and Rec stop; 10 Stop. Then, between hunts: Mode, Mark, Mode, Record 10 s, Rec stop, Flag, and Stop (dropped).
-> DIR/snaps.jsonl (tools/dash/gate_hunt.py RUN --snaps), DIR/lines.txt, DIR/live_<part>.json.
file: edits the character's file the bot names (Keen Eyes one level up, then an unreadable one, then its own bytes back -
put back whatever happens) and times the line that says so.
"""
import argparse
import json
import random
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from client import attach, spread  # noqa: E402
from neuro.dash import channel as C  # noqa: E402


class Live:
    def __init__(self, a):
        self.a, self.out = a, Path(a.out)
        self.out.mkdir(parents=True, exist_ok=True)
        self.r = attach(a.prefix, 30.0)
        self.d = C.Commands(a.prefix)
        self.snaps = open(self.out / f"snaps_{a.part}.jsonl", "w", encoding="utf-8")
        self.log = open(self.out / f"lines_{a.part}.txt", "w", encoding="utf-8")
        self.lines, self.phases, self.acks, self.rows = [], [], [], []
        self.beating = self.frames = False
        self.n_frames, self.was, self.silent = 0, None, 0.0
        self.last = None

    def look(self, nap=0.004):
        """One pass, ~250 a second (faster while an ack is awaited): the heartbeat (if it is this stretch's), the phase, the snapshot, the lines."""
        if self.beating:
            self.d.beat(self.frames)
        b = self.r.bot()
        now = (b["phase"], b["keys_up"])
        if now != self.was:
            if self.phases:
                self.phases[-1]["silent_ms"] = round(self.silent, 1)
            self.phases.append({"t": round(time.perf_counter(), 3), "phase": now[0], "keys_up": now[1]})
            self.was, self.silent = now, 0.0
        self.silent = max(self.silent, b["age_ms"])
        s = self.r.state()
        if s is not None:
            self.snaps.write(s[2].decode() + "\n")
            self.last = json.loads(s[2])
        if self.frames and self.r.frame() is not None:
            self.n_frames += 1
        for _, x in self.r.lines():
            self.lines.append((time.perf_counter(), x))
            self.log.write(x + "\n")
            print("   ", x[:170])
        time.sleep(nap)
        return b

    def wait(self, s, until=None):
        """`s` seconds, or until `until()`; -> whether it came."""
        end = time.perf_counter() + s
        while time.perf_counter() < end:
            b = self.look()
            if until is not None and until(b):
                return True
        return False

    def said(self, what, since, s=15.0):
        """The seconds from `since` to the first line after it that holds `what`; None: never."""
        hit = lambda b=None: next((t for t, x in self.lines if t >= since and re.search(what, x)), None)   # noqa: E731
        self.wait(s, lambda b: hit() is not None)
        return None if hit() is None else hit() - since

    def press(self, kind, s=15.0):
        """-> (ms to its ack, the phase it was pressed in)."""
        phase, on = self.r.bot()["phase"], self.beating
        self.beating = True
        self.d.beat(self.frames)
        t, n = time.perf_counter(), self.d.send(kind)
        while not (ok := self.r.bot()["ack"] >= n) and time.perf_counter() - t < s:
            self.look(0.0005)
        ms = 1000 * (time.perf_counter() - t)
        self.acks.append({"kind": kind, "phase": phase, "ms": round(ms, 1) if ok else None})
        self.beating = on
        return ms if ok else None

    def row(self, name, ok, text=""):
        self.rows.append({"name": name, "ok": None if ok is None else bool(ok), "text": text})
        print(f"{'      ' if ok is None else 'MET   ' if ok else 'MISSED'} {name}: {text}")

    def close(self):
        (self.out / f"live_{self.a.part}.json").write_text(json.dumps(
            {"rows": self.rows, "acks": self.acks, "phases": self.phases, "frames": self.n_frames}, indent=1), "utf-8")
        self.snaps.close()
        self.log.close()
        self.r.close()
        self.d.close()


def start(L, s=60.0):
    L.beating = True
    t = time.perf_counter()
    L.press("hunt")
    ok = L.wait(s, lambda b: b["phase"] == "hunting")
    L.row("G1.4 Hunt", ok, f"hunting {time.perf_counter() - t:.1f} s after the click")
    if not ok:
        raise SystemExit("the hunt did not start: see the lines above")
    return t


def hunting(L):
    return L.r.bot()["phase"] in ("hunting", "paused")


def hunt(L):
    k = 60.0 * L.a.scale
    t0 = start(L)
    at = lambda m: max(0.0, t0 + m * k - time.perf_counter())                                # noqa: E731
    L.beating = False
    L.wait(at(4.5))
    L.beating = L.frames = True
    L.wait(at(6.5))
    L.frames = False
    flags0 = len(L.acks)
    for i in range(40):
        L.press("flag")
        if i % 8 == 3:
            kind = ("mode", "mark", "hunt", "rec_stop", "flag")[i // 8]
            t = time.perf_counter()
            L.press(kind)
            word = {"mode": "F10 ignored", "mark": "F9 ignored", "hunt": "hunt .the dashboard. ignored",
                    "rec_stop": "F6 ignored", "flag": r"FLAG \d+"}[kind]
            L.row(f"G1.4 {kind} in a hunt", L.said(word, t, 5.0) is not None, "said: " + word.replace(".", "'"))
        L.wait(min(2.5 * L.a.scale + 0.05, 2.5) * random.uniform(0.6, 1.4))
    ms = [x["ms"] for x in L.acks[flags0:] if x["phase"] == "hunting"]
    good = [x for x in ms if x is not None]
    L.row("G1.4 ack in a hunt", len(good) >= 30 and len(good) == len(ms) and sorted(good)[int(.99 * len(good))] <= 60,
          spread(good) + " (p99 <= 60, n >= 30)")
    L.wait(at(8.5))
    t = time.perf_counter()
    L.press("rec_start")
    L.row("G1.7 Record in a hunt", L.wait(5.0, lambda b: b["rec"]), f"{L.said('recording #. started', t, 5)} s")
    L.wait(at(9.5))
    L.press("rec_stop")
    L.row("G1.7 Rec stop in a hunt", L.wait(5.0, lambda b: not b["rec"]))
    L.wait(at(10.0))
    L.row("      still hunting at the end", hunting(L))
    t = time.perf_counter()
    L.press("stop")
    L.row("G1.4 Stop", L.said("hunt #. ended: stopped by F8", t, 60.0) is not None)
    L.wait(150.0, lambda b: b["phase"] == "idle")
    between(L)


def between(L):
    L.wait(2.0)
    t = time.perf_counter()
    L.press("mode")
    L.row("G1.4 Mode", L.wait(3.0, lambda b: b["mode"] == "platform"))
    L.press("mark")
    L.row("G1.4 Mark", L.said(r"(marked|unmarked) |can't tell", t, 60.0) is not None
          and any(p["phase"] == "marking a platform" and p["keys_up"] for p in L.phases), "the phase shown, keys up")
    L.wait(10.0, lambda b: b["phase"] == "idle")
    t = time.perf_counter()
    L.press("mark")                                             # (the mark taken back)
    L.said(r"(marked|unmarked) |can't tell", t, 60.0)
    L.wait(10.0, lambda b: b["phase"] == "idle")
    L.press("mode")
    L.row("G1.4 Mode back", L.wait(3.0, lambda b: b["mode"] == "auto"))
    L.press("rec_start")
    L.row("G1.7 Record between hunts", L.wait(5.0, lambda b: b["rec"]))
    L.wait(10.0)
    L.press("rec_stop")
    L.row("G1.7 Rec stop between hunts", L.wait(5.0, lambda b: not b["rec"]))
    for kind, word in (("flag", r"FLAG \d+"), ("stop", "stop .the dashboard. ignored")):
        t = time.perf_counter()
        L.press(kind)
        L.row(f"G1.4 {kind} between hunts", L.said(word, t, 5.0) is not None)
    t = time.perf_counter()
    L.row("G1.7 filed", L.wait(240.0, lambda b: sum("filed" in x or "#" in x for _, x in L.lines if "filing" in x) >= 4),
          "both recordings' filing said (corpus.py list shows their labels)")


def edit(L):
    """Keen Eyes one level up in a hunt, an unreadable file, its own bytes back; then the same between hunts."""
    about = L.r.about()
    p = Path(about["file"])
    was = p.read_bytes()
    text = was.decode("utf-8")
    m = re.search(r'(name = "Keen Eyes"[^\n]*\nlevel = )(\d+)', text)
    up = (text[:m.start(2)] + str(int(m.group(2)) + 1) + text[m.end(2):]).encode("utf-8")
    bad = up + b"\n[[skill]\nname = "

    def save(data, word, name):
        t = time.perf_counter()
        p.write_bytes(data)
        s = L.said(word, t, 6.0)
        L.row(f"G1.8 {name}", s is not None and s <= 2.0, "never said" if s is None else f"said after {s:.2f} s (<= 2)")
        L.wait(1.5)

    lv = int(m.group(2))
    try:
        for where in ("in a hunt", "between hunts"):
            if where == "in a hunt":
                start(L)
                L.wait(8.0)
            save(up, rf"character file read: Keen Eyes {lv} -> {lv + 1}", f"a level up {where}")
            save(bad, "character file NOT read: .*the last good one stays", f"an unreadable file {where}")
            L.row(f"G1.8 the header's state {where}", L.r.about()["file_ok"] is False)
            if where == "in a hunt":
                L.row("G1.8 the hunt goes on", hunting(L))
                L.press("stop")
                L.wait(60.0, lambda b: b["phase"] == "idle")
            t = time.perf_counter()
            L.press("hunt")
            L.row(f"G1.8 F7 refused ({where})", L.said("F7 refused: the character file does not read", t, 5.0) is not None
                  and L.r.bot()["phase"] == "idle", "serve alive, no hunt")
            save(was, "character file read: ", "its own bytes back")
            if where == "between hunts":
                L.press("rec_start")
                L.wait(5.0)
                L.press("rec_stop")
                L.wait(120.0, lambda b: any("filing" in x and ("#" in x or "filed" in x) for _, x in L.lines))
    finally:
        if p.read_bytes() != was:
            p.write_bytes(was)


def abort(L):
    start(L)
    L.wait(20.0)
    ms = L.press("abort")
    b = L.r.bot()
    L.row("G1.4 Abort", ms is not None and b["keys_up"], f"every key up, the ack after {ms} ms")
    L.row("G1.4 Abort in the log", L.said("ABORT by the dashboard", time.perf_counter() - 5, 10.0) is not None)
    L.wait(150.0, lambda b: b["phase"] == "idle")
    L.press("quit")
    L.row("G1.4 Exit", L.wait(60.0, lambda b: b["phase"] == "gone"), "serve said quit and left")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("part", choices=("hunt", "between", "file", "abort"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--scale", type=float, default=1.0, help="the hunt's minutes x this (a try)")
    ap.add_argument("--prefix", default=C.PREFIX)
    a = ap.parse_args()
    L = Live(a)
    try:
        L.beating = True
        {"hunt": hunt, "between": between, "file": edit, "abort": abort}[a.part](L)
    finally:
        L.close()
    return sum(r["ok"] is False for r in L.rows)


if __name__ == "__main__":
    sys.exit(main())
