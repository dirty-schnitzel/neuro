"""PLAN-card-hunt G2's dashboard rows, driven in the dashboard's place (tools/dash/client.py's channel side): `hunt`,
`control` on / off, `stop`, then `abort` N times - each sent while the bot holds a walk key (the snapshot's `down`), after
the hunt has had its brain looks for a while. Every command's ack and the phases are printed with their perf_counter
time (board.jsonl's clock). The program must run; no dashboard beside it (one writer of the commands).

    python tools/card_hunt/g2_drive.py [--aborts 3] [--part all|control|aborts]
"""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "dash"))
from client import ack, attach  # noqa: E402
from neuro.dash import channel as C  # noqa: E402

WALK = {"left", "right"}


def say(m):
    print(f"{time.perf_counter():.3f} {m}", flush=True)


class Drive:
    def __init__(self):
        self.r, self.d = attach(C.PREFIX), C.Commands(C.PREFIX)
        self.snap, self.began = None, False

    def look(self):
        self.d.beat(False)
        s = self.r.state()
        if s:
            self.snap = json.loads(s[2])
        return self.r.bot()["phase"]

    def send(self, kind, arg=""):
        self.began = False
        t = time.perf_counter()
        ms = ack(self.r, self.d, self.d.send(kind, arg), wait=20.0)
        say(f"{kind}{'=' + arg if arg else ''} sent at {t:.3f}, while {self.r.bot()['phase']!r}: "
            + ("NO ACK in 20 s" if ms is None else f"ack {ms:.1f} ms"))
        return t

    def until(self, ok, limit, what):
        end = time.perf_counter() + limit
        while time.perf_counter() < end:
            ph = self.look()
            if ok(ph):
                return True
            self.began = self.began or ph == "hunting"
            if self.began and ph == "observing":        # (the hunt ended by itself: no use waiting on)
                break
            time.sleep(0.01)
        say(f"NOT IN {limit:g} s: {what} (phase {self.r.bot()['phase']!r})")
        return False

    def brain(self, secs):
        """The hunt's brain looks for `secs` (L's jumps first: mode LATE)."""
        if not self.until(lambda ph: ph == "hunting" and self.snap and self.snap.get("mode") not in
                          ("LATE", "OBSERVE", "END", "AFTER"), 60, "the brain's looks"):
            return False
        end = time.perf_counter() + secs
        while time.perf_counter() < end:
            self.look()
            time.sleep(0.02)
        return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--aborts", type=int, default=3)
    ap.add_argument("--part", default="all", choices=("all", "control", "aborts"))
    a = ap.parse_args()
    dr = Drive()
    say(f"the program's phase: {dr.look()!r}")
    if a.part in ("all", "control"):
        dr.send("hunt")
        dr.brain(10.0)
        dr.send("control", "on")
        dr.until(lambda ph: ph == "control", 5, "control")
        time.sleep(4.0)
        dr.send("control", "off")
        dr.brain(8.0)
        dr.send("stop")
        dr.until(lambda ph: ph == "observing", 10, "observing after the stop")
        time.sleep(3.0)
    if a.part in ("all", "aborts"):
        for i in range(a.aborts):
            dr.send("hunt")
            if not dr.brain(0.0):               # (watched from the brain's first look: a floor's few mobs go fast)
                say(f"abort {i + 1}: NOT SENT - the hunt ended by itself (its log.txt says why)")
                break
            ok = dr.until(lambda ph: ph == "hunting" and dr.snap and WALK & set(dr.snap.get("down") or ())
                          and dr.snap.get("mode") not in ("LATE", "END"), 150, "a walk key down")
            t = dr.send("abort")
            say(f"abort {i + 1}: sent at {t:.3f} with {sorted(dr.snap.get('down') or [])} down" + ("" if ok else
                                                                                                  " (NO walk key)"))
            dr.until(lambda ph: ph == "observing", 10, "observing after the abort")
            time.sleep(4.0)
    say("done")


if __name__ == "__main__":
    main()
