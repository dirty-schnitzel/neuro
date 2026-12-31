"""fps30, a re-grade after a code change: part2.py over every kept replay of fps30 at both rates, grade_cross.py on
the three sets, and the prompt's table rows - all into its OWN folders (FPS/<NAME>/ for the graders' outputs,
FPS/logs/<NAME>/ for the printouts); the measurement's own (FPS/grade, FPS/logs) and the kept replays are only read.

    python tools/perc/fps/regrade.py NAME [--jobs 6] [--what mobs,events,drops,players,ranged] [--only rows]
    python tools/perc/fps/regrade.py NAME --diff OTHER     the printouts of NAME against OTHER's, line by line
                                                           (OTHER = "grade": the measurement's logs of 2026-12-10)

The rows (docs/prompts/bot-fps.md): step 3's gate on the 13 sound captures pooled (60 all / 60 on 30 / 30, the 60
truth), on the assassin's and on the multi-hit capture; the players' tracks and "back under a new id" summed over
the 13; the drops' gate lines pooled over the 13.
"""
import argparse
import contextlib
import io
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import common

W30, A1, MH = "20261121_000219_2#0", "20261126_200826_2#0", "20261128_194822_4#0"
SOUND = ["20261120_235747_1#0"] + [f"20261118_232410_1#{k}" for k in (0, 1, 2, 3, 4, 5, 7, 9, 12, 13)] + [
    "20261119_204522_1#4", W30]
CAPS = [W30, A1, MH] + SOUND[:-1]                       # the long ones first
OLD = {W30: "W30", A1: "A1", MH: "MH"}                  # the measurement's log names
HERE = Path(__file__).resolve().parent
TIMING = re.compile(r"ms a frame[^;>]*|ms p50[^;]*|\b\d+ s\b|[\d.]+ ms a frame|p50 [\d.]+ \(<= 0\.2\), p90 [\d.]+, p99 "
                    r"[\d.]+|fps30\\\w+\\")


def log(name: str, cap: str, rate: str) -> Path:
    if name == "grade":
        return common.FPS / "logs" / f"part2_{OLD.get(cap, cap)}_{rate}.log"
    return common.FPS / "logs" / name / f"part2_{cap.replace('#', '_')}_{rate}.log"


def run(name: str, args: list, out: Path) -> int:
    env = dict(os.environ, FPS_GRADE=name, PYTHONIOENCODING="utf-8")
    with open(out, "w", encoding="utf-8") as f:
        return subprocess.run([sys.executable, *args], stdout=f, stderr=subprocess.STDOUT, env=env,
                              cwd=common.ROOT).returncode


def part2(name: str, jobs: int, what: str):
    todo = [(c, r) for c in CAPS for r in ("r60", "r30")]

    def one(cr):
        c, r = cr
        return c, r, run(name, [str(HERE / "part2.py"), c, r, "--what", what], log(name, c, r))

    with ThreadPoolExecutor(jobs) as ex:
        for c, r, rc in ex.map(one, todo):
            print(f"part2 {c} {r}: exit {rc}", flush=True)


def cross(name: str):
    d = common.FPS / "logs" / name
    sets = {"sound13": SOUND, "A1": [A1], "MH": [MH]}
    with ThreadPoolExecutor(3) as ex:
        list(ex.map(lambda kv: run(name, [str(HERE / "grade_cross.py"), *kv[1]], d / f"cross_{kv[0]}.txt"),
                    sets.items()))


def rows(name: str) -> str:
    d = common.FPS / "logs" / name
    out = []
    for s in ("sound13", "A1", "MH"):
        p = (common.FPS / "compare" / f"cross_{'20261126_200826_2' if s == 'A1' else s}.txt") if name == "grade" \
            else d / f"cross_{s}.txt"
        t = p.read_text(encoding="utf-8", errors="replace")
        for sec in t.split("==== ")[1:]:
            g = sec[sec.index("GATE:"):].splitlines()[1:10]
            out.append(f"[{s}] {sec[:sec.index(' (')]}\n" + "\n".join(g))
    for rate in ("r60", "r30"):
        n = back = 0
        for c in SOUND:
            ps = [log(name, c, rate)]
            if name == "grade":
                ps.append(ps[0].with_name(ps[0].stem + "_players.log"))
            ms = [m for p in ps if p.exists() for m in re.finditer(
                r"^COVER.*?: (\d+) player tracks;.*?new id (\d+) =", p.read_text(encoding="utf-8", errors="replace"),
                re.M)]
            n, back = n + int(ms[-1].group(1)), back + int(ms[-1].group(2))
        out.append(f"[players, 13 pooled] {rate}: {n} player tracks; back under a new id {back} = "
                   f"{100 * back / max(1, n):.1f} %")
    common.redirect(step=1)
    import dump
    import replay_drops as RD
    for rate in ("r60", "r30"):
        dump.KEPT = rate
        RD.OUT = common.FPS / name / rate / "step4a"
        b = io.StringIO()
        with contextlib.redirect_stdout(b):
            RD.cmd_numbers(SOUND, False, None)
        t = b.getvalue()
        g = t[t.rfind("GATE"):] if "GATE" in t else t[-1500:]
        keep = [ln for ln in g.splitlines() if re.search(r"^\s*(drops \d|pairs of one item|exactly one death|'gone' "
                                                         r"then|pickup hops)", ln)]
        out.append(f"[drops, 13 pooled] {rate}\n" + "\n".join(keep))
    return "\n".join(out)


def diff(name: str, other: str) -> str:
    out = []
    for c in CAPS:
        for r in ("r60", "r30"):
            a, b = (TIMING.sub("~", log(n, c, r).read_text(encoding="utf-8", errors="replace")).splitlines()
                    for n in (name, other))
            a, b = ([x for x in v if "Warning" not in x and "ret = " not in x and "return _methods" not in x
                     and not x.startswith("6. COST")]
                    for v in (a, b))
            bad = [(x, y) for x, y in zip(a, b) if x != y]
            out.append(f"{c} {r}: {len(a)} / {len(b)} lines, {len(bad)} differ")
            out += [f"   {name}: {x[:300]}\n   {other}: {y[:300]}" for x, y in bad[:12]]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--what", default="mobs,events,drops,players,ranged")
    ap.add_argument("--only", default="")
    ap.add_argument("--diff", default="")
    a = ap.parse_args()
    if a.diff:
        print(diff(a.name, a.diff))
        return
    if a.name != "grade" and not a.only:
        (common.FPS / "logs" / a.name).mkdir(parents=True, exist_ok=True)
        part2(a.name, a.jobs, a.what)
        cross(a.name)
    t = rows(a.name)
    if a.name != "grade":
        (common.FPS / "logs" / a.name / "rows.txt").write_text(t, encoding="utf-8")
    print(t)


if __name__ == "__main__":
    main()
