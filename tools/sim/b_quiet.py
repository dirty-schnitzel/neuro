"""B's baseline taken when the PC is quiet: waits until under 8 % of all cores work, four looks running (20 s apart) and no hunt or recording runs, then runs the list below one
after the other. Before each it looks again (over 12 %: it waits). Ends when the list is done, or after --hours.

    python tools/sim/b_quiet.py [--hours 10]
-> F:/dev/maple-corpus/work/simulator-plan/b/speed.jsonl (b_speed.py's rows, each with the load before it) and b/quiet.txt (the prototype world's and the compiled one's prints)"""
import argparse
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from b_speed import OUT, busy  # noqa: E402

PY = sys.executable
NUMBA = r"F:\dev\maple-corpus\work\simulator-plan\w\venv\Scripts\python.exe"
S = str(HERE)
JOBS = [[PY, f"{S}/b_speed.py", "plain", c, "--seconds", "900", "--procs", "1", "--pin"] for _ in range(3) for c in ("HHG2", "L1", "AT4")]
JOBS += [[PY, f"{S}/b_speed.py", "split", c, "--seconds", "300", "--pin"] for c in ("HHG2", "L1", "AT4")]
JOBS += [[PY, f"{S}/b_speed.py", "plain", c, "--seconds", "900", "--procs", "4", "--pin"] for c in ("HHG2", "L1", "AT4")]
JOBS += [[PY, f"{S}/w_speed.py", "all", "--pin", "--reps", "7"], [PY, f"{S}/w_speed.py", "procs", "--n", "1", "--pin"], [PY, f"{S}/w_speed.py", "procs", "--n", "4", "--pin"],
         [NUMBA, f"{S}/w_fast.py", "speed", "--reps", "7", "--pin"]]


def hunting() -> bool:
    out = subprocess.run(["wmic", "process", "where", "name like 'python%'", "get", "commandline"], capture_output=True, text=True).stdout if False else subprocess.run(
        ["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | ForEach-Object CommandLine"], capture_output=True, text=True).stdout
    return any(f"-m neuro {w}" in out for w in ("play", "serve", "run", "record", "watch", "goto")) or "d_play.py" in out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hours", type=float, default=10.0)
    a = ap.parse_args()
    end, OUT_TXT = time.time() + 3600 * a.hours, OUT / "quiet.txt"
    OUT.mkdir(parents=True, exist_ok=True)

    def wait(limit: float, looks: int) -> bool:
        n = 0
        while n < looks:
            if time.time() > end:
                return False
            n = n + 1 if busy(3.0) < limit and not (n == looks - 1 and hunting()) else 0
            if n < looks:
                time.sleep(20 if looks > 1 else 5)
        return True
    if not wait(0.08, 4):
        print("never quiet: nothing measured")
        return
    print("quiet at", time.strftime("%H:%M:%S"), flush=True)
    for j in JOBS:
        if not wait(0.12, 1):
            print("time is up before", j[1:])
            return
        load, t = busy(1.0), time.time()
        r = subprocess.run(j, capture_output=True, text=True, cwd=HERE.parents[1])
        with open(OUT_TXT, "a", encoding="utf-8") as f:
            f.write(f"\n===== {time.strftime('%H:%M:%S')} load {load} {' '.join(Path(x).name if '/' in x or chr(92) in x else x for x in j)} ({time.time() - t:.0f} s, exit {r.returncode})\n{r.stdout}\n{r.stderr[-600:]}")
        print(f"{time.strftime('%H:%M:%S')} {Path(j[1]).name} {' '.join(j[2:])}: exit {r.returncode}, {time.time() - t:.0f} s", flush=True)
    print("done")


if __name__ == "__main__":
    main()
