"""PLAN-card-hunt G2's kill row: a hunt started in the dashboard's place, and the program's process killed (no clean-up of
any kind) at the first brain look with a walk key down. PID = the program's own python (the venv launcher's child); it is
checked to be a `neuro serve --card` before the hunt starts. Then an observing program (`serve --card --observe`, no
board: it cannot press) reads where we stand, before anyone's key can move us; OUT = the killed program's folder: the
hunt's last place in it is what it is held against (M4b's bound: us.walk_speed x (1.0 s + L + 0.1 s) + 20 px).

    python tools/card_hunt/g2_kill.py PID OUT [--character Neuralz]
"""
import argparse
import ctypes
import json
import subprocess
import sys
import time
from pathlib import Path

from g2_drive import WALK, Drive, say

LOOK_S = 6.0


def places(run: Path) -> list:
    """(x, y, hp) of a run's looks with us seen."""
    rows = [json.loads(q) for q in (run / "ticks.jsonl").read_text(encoding="utf-8").splitlines() if q.endswith("}")]
    return [(*r["obs"]["me_map"], r["obs"].get("hp"), (r.get("timings") or {}).get("L")) for r in rows
            if r["obs"].get("me_map")]


def standing(out: Path, character: str) -> None:
    from g2_live import walk_speed
    hunt = sorted(out.glob("*_card_hunt_*"))[-1]
    last = places(hunt)[-1]
    obs = out.parent / f"{out.name}_kill"
    subprocess.run([sys.executable, "-m", "neuro", "serve", "--card", "--observe", "--character", character, "--seconds",
                    str(LOOK_S), str(obs)], timeout=60, capture_output=True)
    seen = places(sorted(p for p in obs.iterdir() if p.is_dir())[-1])
    if not seen:
        sys.exit("the observing program did not see us")
    xs = [q[0] for q in seen]
    bound = walk_speed(character) * (1.0 + (last[3] or 0.0) + 0.1) + 20
    say(f"{hunt.name}: last look x {last[0]:.1f} y {last[1]:.1f} hp {last[2]:.3f}; standing x {xs[0]:.1f} y {seen[0][1]:.1f} hp "
        f"{seen[0][2]:.3f} ({len(xs)} looks, spread {max(xs) - min(xs):.1f} px) -> moved {abs(xs[0] - last[0]):.1f} px, "
        f"the bound {bound:.1f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pid", type=int)
    ap.add_argument("out", type=Path)
    ap.add_argument("--character", default="Neuralz")
    a = ap.parse_args()
    pid = a.pid
    line = subprocess.run(["powershell", "-NoProfile", "-Command",
                           f"(Get-CimInstance Win32_Process -Filter 'ProcessId={pid}').CommandLine"],
                          capture_output=True, text=True).stdout
    if "neuro serve --card" not in line:
        sys.exit(f"process {pid} is not the program: {line!r}")
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.OpenProcess.restype = ctypes.c_void_p
    h = k32.OpenProcess(1, False, pid)                  # (PROCESS_TERMINATE, opened before: the kill itself is one call)
    if not h:
        sys.exit(f"cannot open process {pid}: error {ctypes.get_last_error()}")
    dr = Drive()
    say(f"the program's phase: {dr.look()!r}")
    dr.send("hunt")
    if not dr.brain(0.0):
        sys.exit("NOT KILLED: the hunt ended by itself (its log.txt says why)")
    if not dr.until(lambda ph: ph == "hunting" and dr.snap and WALK & set(dr.snap.get("down") or ())
                    and dr.snap.get("mode") not in ("LATE", "END"), 40, "a walk key down"):
        dr.send("stop")
        sys.exit("NOT KILLED: no walk key in 40 s; the hunt was stopped")
    t = time.perf_counter()
    ok = k32.TerminateProcess(ctypes.c_void_p(h), 1)
    say(f"killed {pid} at {t:.3f} with {sorted(dr.snap['down'])} down: {'ok' if ok else ctypes.get_last_error()}")
    time.sleep(1.5)                                     # (the dead-man's 1 s; the card and the port are free again)
    standing(a.out, a.character)


if __name__ == "__main__":
    main()
