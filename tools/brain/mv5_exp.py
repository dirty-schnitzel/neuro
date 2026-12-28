"""PLAN-movement MV-5, THE EXP GATE ON THE SWAMP: the bot's mean of its one-hour simulated hunts against 0.8 of the user's own rate in the simulator, rests left out on both sides.

    python tools/brain/mv5_exp.py [PLAY.jsonl] [--runs mv5_swamp_36]       PLAY: left out = the newest play of the user's on this map with this gear

The bot: work/sim/<runs>/runs.jsonl (`neuro sim run`), its "EXP an hour" (neuro/sim/measures.py: a rest = REST_S and more with no key of play).
The user: the log the simulator's window writes of a play, work/sim/play/: the EXP of its kill events over the same hunting time, the rests by the same function on his keys.
Refused: a play with another gear, map, or any setting changed (all but the seed and the length). Intervals, 95 %: the bot's mean by its runs; the user's by blocks of a minute."""
import argparse
import ctypes
import json
import sys
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[2])]
from neuro.sim import events as E  # noqa: E402
from neuro.sim import measures as M  # noqa: E402

SIM = Path(r"F:\dev\maple-corpus\work\sim")
ME = Path(r"F:\dev\maple-corpus\work\movement-plan\eye\swamp_36_me.json")
KILL_EXP = 1 + E.Kill._fields.index("exp")          # in a log's row of an event: its kind, then its fields
FREE = ("seed", "seconds", "engine", "again_s", "player")


def rows(p) -> list:
    return [json.loads(x) for x in open(p, encoding="utf-8")]


def same(s: dict) -> list:
    """What of the play's settings is not the asked ones'."""
    want = json.loads(ME.read_text(encoding="utf-8"))
    return [k for k in want if k not in FREE and s.get(k) != want[k]] + ([] if s["player"]["name"] == "user" else ["player"])


def play(p: Path) -> dict:
    r = rows(p)
    end = next((x["end"]["seconds"] for x in reversed(r) if "end" in x), None) or max(x["p"][0] for x in r if "p" in x)
    keys = [tuple(x["k"][:1]) + (x["k"][2], bool(x["k"][3])) for x in r if "k" in x]        # (when, role, down)
    cuts = M.rests(keys, end)
    clock, kills = M.Clock(cuts), [(x["e"][1], x["e"][KILL_EXP]) for x in r if "e" in x and x["e"][0] == "kill"]
    h = (end - sum(b - a for a, b in cuts)) / 3600
    t, e = np.array([clock(k[0]) for k in kills]), np.array([k[1] for k in kills], float)
    n = int(h * 60)
    v = np.histogram(t, np.arange(n + 1) * 60.0, weights=e)[0]
    rng = np.random.default_rng(1)
    ci = np.percentile([rng.choice(v, n).mean() * 60 for _ in range(4000)], [2.5, 97.5]) if n > 1 else (np.nan, np.nan)
    return dict(minutes=end / 60, hunting=h * 60, rests=len(cuts), kills=len(kills), exp=float(e.sum()), told=next((x["end"]["exp"] for x in r if "end" in x), None), rate=float(e.sum() / h),
                ci=[float(c) for c in ci], deaths=sum(x["e"][0] == "death" for x in r if "e" in x))


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("play", nargs="?", type=Path)
    a.add_argument("--runs", default="mv5_swamp_36")
    a = a.parse_args()
    k = ctypes.windll.kernel32
    k.SetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()), 0x40)
    f = SIM / a.runs / "runs.jsonl"
    b = [r for r in rows(f)] if f.exists() else []
    v = np.array([r["figures"]["EXP an hour"] for r in b if r["error"] is None])
    if len(v) > 1:
        sem = 1.96 * v.std(ddof=1) / np.sqrt(len(v))
        print(f"THE BOT: {len(v)} of {len(b)} runs, {np.mean([r['hours'] for r in b]):.2f} h each: {v.mean():,.0f} EXP an hour +-{sem:,.0f} (runs {v.min():,.0f} to {v.max():,.0f}); "
              f"errors {sum(r['error'] is not None for r in b)}, stops {sum(bool(r['stop']) for r in b)}, deaths {sum(r['figures']['deaths'] or 0 for r in b)}")
    p = a.play
    if p is None:
        p = next((q for q in sorted((SIM / "play").glob("*.jsonl"), reverse=True) if not same(json.loads(open(q, encoding="utf-8").readline())["head"]["settings"])), None)
    if p is None:
        return print("THE USER: no play with this gear yet")
    bad = same(json.loads(open(p, encoding="utf-8").readline())["head"]["settings"])
    u = play(p)
    print(f"THE USER: {p.name}: {u['minutes']:.1f} min, {u['hunting']:.1f} without {u['rests']} rests; {u['kills']} kills, {u['exp']:,.0f} EXP (its last line says {u['told']}), deaths {u['deaths']}: "
          f"{u['rate']:,.0f} EXP an hour [{u['ci'][0]:,.0f}, {u['ci'][1]:,.0f}]" + (f"   NOT THE ASKED SETTINGS: {', '.join(bad)}" if bad else ""))
    if len(v) > 1 and not bad:
        print(f"THE GATE: {v.mean() / u['rate']:.3f} of the user's rate (0.8 asked: {0.8 * u['rate']:,.0f}): {'MET' if v.mean() >= 0.8 * u['rate'] else 'MISSED'}"
              + ("" if u["minutes"] >= 10 else "   BUT THE PLAY IS UNDER 10 MINUTES"))


if __name__ == "__main__":
    main()
