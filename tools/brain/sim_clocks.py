"""THE SIMULATOR'S CLOCKS AGAINST A REAL HUNT'S, before sim_exam.py read: the lags after a key, read by the same lines from ticks.jsonl + keys.jsonl.

    python tools/brain/sim_clocks.py HUNT_FOLDER [...] [--forecast NAME]     beside eight kept runs of NAME_roam (sim_forecast.py --keep)

Every lag is from the KEY to the look that shows it; a look's time is its arrival less the card's delay, as card/hunt.py and tests/arena_floors.py write
it. A cast is a fall of the MP number with an attack key pressed for it alone (a held key's later casts are left out). STOP when the jump, the walk or
the kill seen (marked *) is off by 0.05 s or more: the two files do not carry the same time and nothing else can be compared. The other four are shown
only: they also hang on the fight, on few cases or on the game's own number. For a character that throws as Neuralz does: another's star has another
speed. First written as movement-plan/review/final/clocks.py, which found a wrong clock in the forecast (0.067 s: the pauses read 0.8 a minute too high)."""
import json
import shutil
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import sim_exam as EX  # noqa: E402

NAMES = ("key -> MP step", "cast -> next cast (under 1.5 s)", "jump key -> first look 3 px up", "walk key from a stand -> 4 px",
         "key -> a hit seen, at equal distance", "key -> the kill seen, at equal distance", "key -> the EXP number")
STOP, ENOUGH, OFF_S = (NAMES[2], NAMES[3], NAMES[5]), 15, 0.05
PX_S = 0.0014                                   # s a px of the star's flight (PLAN-tracker, step 5b)


def clocks(folder: Path, out) -> None:
    """The lags of one hunt's folder, added to `out` {name: [s]}."""
    ks = [json.loads(x) for x in open(folder / "keys.jsonl", encoding="utf-8")]
    O, bad = [], []
    for x in open(folder / "ticks.jsonl", encoding="utf-8"):
        r = json.loads(x)
        O.append(r["obs"])
        if EX._out(r):
            bad.append(r["obs"]["t"])
    T, bad = np.array([o["t"] for o in O]), np.array(bad)
    ok = lambda t: not len(bad) or np.min(np.abs(bad - t)) > 1.5                        # noqa: E731
    down = lambda k: np.array(sorted(x["t"] for x in ks if x["key"] == k and x["down"] and ok(x["t"])))      # noqa: E731
    atk = down("space")
    if not len(atk):
        return

    def around(t, before, after):               # our place in the looks around a key; None: the tag is lost there
        i = int(np.searchsorted(T, t))
        a, b = max(0, i - before), min(len(O), i + after)
        m = [O[q].get("me_map") for q in range(a, b)]
        return (None, None) if any(v is None for v in m) or len(m) < before + after - 2 else (np.array(m, float), T[a:b])
    mp = [(o["t"], o["mp_now"]) for o in O if o.get("mp_now") is not None]
    ex = [(o["t"], o["exp_points"]) for o in O if o.get("exp_points") is not None]
    casts, used = [], -1.0                      # (the look its MP fall shows in, its key; None for a held key's later casts)
    for (_, a), (t, b) in zip(mp, mp[1:]):
        if 4 <= a - b <= 60:
            c = atk[(atk < t) & (atk > max(t - 0.6, used))]
            casts.append((t, float(c[0]) if len(c) else None))
            if len(c):
                out[NAMES[0]].append(t - c[0])
                used = float(c[-1])
    seen = np.array([t for t, _ in casts])

    def key_of(t):                              # the key of the last cast whose star can have arrived by t
        i = int(np.searchsorted(seen, t - 0.1)) - 1
        k = casts[i][1] if i >= 0 else None
        return k if k is not None and 0.2 <= t - k <= 1.3 and ok(t) else None
    out[NAMES[1]] += [x for x in np.diff(atk) if x < 1.5]
    for j in down("shift"):
        m, t = around(j, 4, 14)
        if m is not None and np.ptp(m[:4, 1]) <= 1 and (k := np.nonzero(m[:, 1] < m[0, 1] - 3)[0]).size:
            out[NAMES[2]].append(t[k[0]] - j)
    for w in np.concatenate([down("left"), down("right")]):
        m, t = around(w, 6, 14)
        if m is not None and np.ptp(m[:6, 0]) <= 1 and np.ptp(m[:, 1]) <= 2 and (k := np.nonzero(np.abs(m[:, 0] - m[0, 0]) >= 4)[0]).size:
            out[NAMES[3]].append(t[k[0]] - w)
    for state, name in (("hit", NAMES[4]), ("dying", NAMES[5])):
        near = []                               # (by place, not by id: another tracker numbers them otherwise)
        for o in O:
            t = o["t"]
            near = [n for n in near if t - n[2] < 0.6]
            now = [(m["x"], m["y"]) for m in (o.get("mobs") or []) if m.get("state") == state]
            for x, y in now:
                k = key_of(t)
                if any(abs(x - a) < 60 and abs(y - b) < 60 for a, b, _ in near) or k is None:
                    continue
                me = O[min(int(np.searchsorted(T, k)), len(O) - 1)].get("me_map")
                if me and abs(x - me[0]) < 330:
                    out[name].append(t - k - PX_S * abs(x - me[0]))
            near += [(x, y, t) for x, y in now]
    for (_, a), (t, b) in zip(ex, ex[1:]):
        if b > a and (k := key_of(t)) is not None:
            out[NAMES[6]].append(t - k)


def main(argv) -> int:
    name = argv[argv.index("--forecast") + 1] if "--forecast" in argv else "mv1"
    real = [Path(x) for i, x in enumerate(argv) if not x.startswith("--") and (i == 0 or argv[i - 1] != "--forecast")]
    R, S = defaultdict(list), defaultdict(list)
    for d in real:
        clocks(d, R)
    kept = sorted((EX.OUT / "runs").glob(f"{name}_roam_*.zip"))[:8]
    if not real or not kept:
        sys.exit(__doc__ if not real else f"no kept run of {name}: sim_forecast.py {name} --keep")
    for z in kept:
        d = Path(tempfile.mkdtemp(prefix="simulated_"))
        shutil.unpack_archive(z, d / "hunt")
        clocks(d / "hunt", S)
        shutil.rmtree(d, ignore_errors=True)
    q = lambda v: f"{np.median(v):.3f} [{np.percentile(v, 10):.3f}-{np.percentile(v, 90):.3f}] n {len(v)}" if len(v) else "-"        # noqa: E731
    off = {k: float(np.median(S[k]) - np.median(R[k])) for k in NAMES if len(R[k]) and len(S[k])}
    print(f"{f'median [10-90 %], s; {len(real)} real':44s}{'REAL':32s}{'SIMULATOR':32s}")
    for k in NAMES:
        print(f"{'* ' if k in STOP else '  '}{k:42s}{q(R[k]):32s}{q(S[k]):32s}" + (f"{off[k]:+.3f}" if k in off else ""))
    few = [k for k in STOP if min(len(R[k]), len(S[k])) < ENOUGH]
    stop = [k for k in STOP if k not in few and abs(off[k]) >= OFF_S]
    print("STOP: not the same clock - " + "; ".join(stop) if stop else f"too few cases to say (under {ENOUGH}): " + "; ".join(few) if few else
          "the clocks agree: sim_exam.py read may be used")
    return 1 if stop else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
