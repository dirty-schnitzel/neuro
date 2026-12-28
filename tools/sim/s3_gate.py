"""THE BOT IN THE SIMULATOR: its speed, and watched in the window (PLAN-simulator step 3's gate (d); s4_gate.py to s7_gate.py ask for the speed here). That the new engine gave the hunts of the
simulator of before - its keys, its forecasts, its lags - was shown here too: step 3's report, git until 2026-12-28. No game, no GPU. Outputs: simulator-plan/s3/.

    python tools/sim/s3_gate.py speed                                           b_speed.py plain, three times a cell, with the PC's load -> s3/speed.jsonl
    python tools/sim/s3_gate.py watch [CELL ...] [--at 1 16] [--pictures 3600]  the bot in the window, off screen, 60 pictures a second in real time: ms a picture, the speed reached
                                                                               -> s3/watch.jsonl"""
import argparse
import json
import subprocess
import sys
import time

import numpy as np

import b_speed as SP
from b_quiet import hunting

ROOT = SP.ROOT
OUT = SP.OUT.parent / "s3"


class Free:
    """Beside a live hunt no worker runs (stop rule 9): called between two runs."""
    at = -99.0

    def __call__(self):
        if time.time() - self.at > 20:
            while hunting():
                print("a live run is on: waiting", file=sys.stderr, flush=True)
                time.sleep(60)
            self.at = time.time()


def speed(a) -> None:
    """Beside other sessions the load is written down; only a live hunt is waited for."""
    wait = Free()
    for i in range(3):
        for cell in SP.CELLS:
            wait()
            p = subprocess.run([sys.executable, str(ROOT / "tools" / "sim" / "b_speed.py"), "plain", cell, "--seconds", "900", "--procs", "1", "--pin"], capture_output=True, text=True, cwd=ROOT)
            r = json.loads(p.stdout)
            row = {"round": i, "cell": cell, "at": r["at"], "load before": r["load before"], "cpu": r["cpu a run"], "load after": SP.busy(1.0)}
            print(json.dumps(row), flush=True)
            with open(OUT / "speed.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(row) + "\n")


# ---- the bot watched --------------------------------------------------------------------------------------------------------
def watch(a) -> None:
    import os
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from PySide6.QtWidgets import QApplication
    app = QApplication([])
    from neuro.sim.app.lab import Lab
    from neuro.sim.app.prefs import Prefs
    from neuro.sim.app.session import settings_of
    from neuro.sim.app.window import Window
    if hunting():
        sys.exit("a live run is on")
    SP.pin()
    now = time.perf_counter
    for cell in a.args or SP.CELLS:
        who, kw = SP.CELLS[cell]
        for speed in a.at:
            win = Window(settings_of(kw["map_id"], who.split("/")[-1].split("-")[0], 5, "the bot"), log=OUT / "play", beat=False, speed=speed, lab=Lab(OUT / "bank" / "work" / "sim"),
                         prefs=Prefs(OUT / "app.json"))
            cost, late, t0 = [], [], now()
            for i in range(a.pictures):
                time.sleep(max(0.0, t0 + i / 60 - now()))
                late.append(now() - t0 - i / 60)
                b = now()
                app.processEvents()
                win.step()
                cost.append(now() - b)
            secs, q = now() - t0, np.sort(np.array(cost) * 1000)
            row = {"at": time.strftime("%Y-%m-%d %H:%M"), "cell": cell, "asked": speed, "reached": round(win.s.w.t / secs, 2), "pictures": len(q), "seconds": round(secs, 1),
                   "ms p50 / p99 / max": [round(float(v), 2) for v in (q[len(q) // 2], q[int(0.99 * len(q))], q[-1])], "over 12 ms": int((q > 12).sum()),
                   "begun late, ms p99": round(1000 * float(np.percentile(late, 99)), 2), "kills": win.s.show.kills, "stop": win.s.bot.stop}
            win.close()
            print(json.dumps(row), flush=True)
            with open(OUT / "watch.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(row) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["speed", "watch"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--at", type=float, nargs="+", default=[1.0, 16.0])
    ap.add_argument("--pictures", type=int, default=3600)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    {"speed": speed, "watch": watch}[a.what](a)


if __name__ == "__main__":
    main()
