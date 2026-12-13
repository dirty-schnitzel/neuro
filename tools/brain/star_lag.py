"""PLAN-utility 2b-0, the build's addition A: LINE 3's READING OF THE MOMENT, graded before anything rests on it.
The reading: the game takes the attack key at the key-down + the path's lag, and that lag is the one the registry's
`us.takeoff_lag_s` measures. So meowdb's band (star_lib.MEOW) is judged with our feet, our x and the mobs at the
key-down + EACH CAPTURE'S OWN `us.takeoff_lag_s` - the value the run measured, kept in the stored M1b pairs file
(`motor/m1b/<NAME>_pairs.json` `lag`; `replay_throw.py pairs` is not re-run) - on the three captures the plan names,
beside star_moment.py's best row for that capture (OUT/moment.txt). No GPU, no game; reads only.

    python tools/brain/star_lag.py        -> OUT/build/lag.txt, lag.json

The casts are star_build.py's pairs (OUT/cases.pkl: a cast and the mob whose pose began on the flight line; hits
only); the snapshot at the lag is taken as star_build.snap takes its moments (the nearest frame with us seen, the
seen live mobs of that frame). A hit is right when the hit mob's body box overlaps the band. Beside the lag's own
row: the lag less one frame of the recording (1 / 60 s: the first air frame is up to a frame old when it is seen -
PLAN-motor E7, 2: "a frame's age" is in the measured lag), less half a frame, and less 2 and 3 frames (what-if rows:
how far before the registry's lag the best moment lies; nothing is built on them).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import star_build as B  # noqa: E402
import star_eval as E  # noqa: E402
import star_fit as F  # noqa: E402
import star_lib as S  # noqa: E402

CAPS = {"JJ2": "20261210_001917_1#0", "M2": "20261126_202434_4#0", "REF": "20261210_103325_2#0"}
BEST = {"JJ2": (240, 242, "-0.033..0 s"), "M2": (74, 74, "0 s"), "REF": (917, 942, "+0.067..0.083 s")}
FRAME = 1 / 60


def main():
    cases = E.load()
    out_dir = S.OUT / "build"
    out_dir.mkdir(parents=True, exist_ok=True)
    lines = ["2b-0, the build, addition A (star_lag.py): meowdb's band from our feet at the key-down + the capture's own "
             "us.takeoff_lag_s (the stored pairs file's `lag`) - hits called hit / hits judged; A = the facts' rectangle "
             "at the same moment"]
    res = {}
    for n, cap in CAPS.items():
        d = json.loads((S.M1B / f"{n}_pairs.json").read_text(encoding="utf-8"))
        lag, lag_n = float(d["lag"]), d["lag_n"]
        cs = [c for c in cases["pairs"] if c["cap"] == n]
        cp = S.cap_cached(cap)
        moments = {"the lag": lag, "the lag - half a frame": lag - FRAME / 2, "the lag - a frame": lag - FRAME,
                   "the lag - 2 frames": lag - 2 * FRAME, "the lag - 3 frames": lag - 3 * FRAME}
        for o in moments.values():
            for c in cs:
                c["snap"][o] = B.snap(cp, c["t"] + o)
        del cp
        res[n] = {"lag": lag, "lag_n": lag_n, "casts": len(cs), "best": BEST[n], "rows": {}}
        lines.append(f"=== {n} ({cap}): us.takeoff_lag_s {lag:.3f} s (n {lag_n}); {len(cs)} casts; moment.txt's best "
                     f"row: {BEST[n][0]} / {BEST[n][1]} at {BEST[n][2]}")
        for name, o in moments.items():
            fs = F.Fast(cs, o, "rel")
            h = fs.st.hit
            row = {}
            for sh, ins in (("band", S.shape_b(fs.st.a, S.MEOW)), ("A", S.shape_a(fs.st.a))):
                t, _ = fs.judge(ins)
                row[sh] = (int(t[h].sum()), int(h.sum()))
            res[n]["rows"][name] = {"o": round(o, 4), **row}
            lines.append(f"  {name:24s} ({o:+.4f} s): the band {row['band'][0]} / {row['band'][1]} "
                         f"({row['band'][1] - row['band'][0]} wrong) | A {row['A'][0]} / {row['A'][1]}")
        b, m = res[n]["rows"]["the lag"]["band"], BEST[n]
        res[n]["worse"] = (b[1] - b[0]) > (m[1] - m[0])
        lines.append(f"  at the lag: {b[1] - b[0]} hits refused against the best row's {m[1] - m[0]} -> "
                     f"{'WORSE' if res[n]['worse'] else 'not worse'}")
    (out_dir / "lag.txt").write_text("\n".join(lines), encoding="utf-8")
    (out_dir / "lag.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
