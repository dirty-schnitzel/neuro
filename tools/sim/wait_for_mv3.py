"""Waits, as cheaply as it can, until PLAN-movement's executor has finished step MV-3: its live run written into the plan on the branch movement-build (read through git, that folder is not touched), no
hunt or recording program open, and the PC quiet for three looks. Then it says so and ends.

    python tools/sim/wait_for_mv3.py [--hours 24]"""
import argparse
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from b_speed import busy  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def out(*a) -> str:
    return subprocess.run(a, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=ROOT).stdout


def written() -> tuple:
    """(is MV-3's live run written up, the lines that say so)"""
    s = out("git", "show", "movement-build:PLAN-movement.md")
    head = next((x for x in s.splitlines() if x.startswith("## Step MV-3")), "")
    now = next((x for x in s.splitlines() if x.startswith("- **Now:**")), "")
    done = next((x for x in s.splitlines() if x.startswith("- **Done:**")), "")
    ready = bool(head) and not re.search(r"still to come|to come", head) or "MV-3" in done
    return ready, f"{head[:260]} | {now[:200]} | {done[:200]}"


def programs() -> list:
    s = out("powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | ForEach-Object CommandLine")
    return [x.strip()[-120:] for x in s.splitlines() if re.search(r"-m neuro (play|serve|run|record|watch|goto|forward)", x)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hours", type=float, default=24.0)
    end, last, quiet = time.time() + 3600 * ap.parse_args().hours, None, 0
    while time.time() < end:
        ok, say = written()
        if say != last:
            print(time.strftime("%H:%M"), "the plan says:", say, flush=True)
            last = say
        if ok and not programs():
            quiet = quiet + 1 if busy(3.0) < 0.15 else 0
            if quiet >= 3:
                print(time.strftime("%H:%M"), "MV-3 is written up, no hunt program is open, the PC is quiet")
                return
            time.sleep(30)
        else:
            quiet = 0
            time.sleep(180)
    print("time is up: MV-3 not finished")


if __name__ == "__main__":
    main()
