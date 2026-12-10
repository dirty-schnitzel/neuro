"""Plans' amendment, THE HANDS, helper: the confirmed buff casts of Beeperz's captures (and JenkinsJob2's keys 1 / 2),
so amend_hands.py knows the attack speed (Claw Booster up or not) at every attack press without loading the state.

    python tools/brain/amend_hands_buffs.py [--out DIR]

A cast = a press of the key followed within 1.6 s by an MP fall (the common brief's rule); Claw Booster's cast also
shows an HP fall (-30) - both are written. Output: DIR/buffs.json {cap: {key: [[t_down, mp_fall, hp_fall_or_null]]}}
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from capload import Cap  # noqa: E402

CAPS = ["20261210_001917_1#0", "20261126_200826_2#0", "20261126_202434_4#0", "20261127_235920_1#2",
        "20261210_103325_2#0"]
OUT = Path(r"F:\dev\maple-corpus\work\utility-plan\amend\hands")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    res = {}
    for cap in CAPS:
        c = Cap(cap)
        r = {}
        for k in ("1", "2"):
            casts, misses = [], []
            for t0, t1 in c.pr.get(k, []):
                m = c.step(c.mp, t0, 1.6, -1)
                h = c.step(c.hp, t0, 1.6, -1)
                if m and m[0] >= 4:
                    casts.append([round(t0, 4), m[0], h[0] if h else None, round(m[1], 3)])
                else:
                    misses.append(round(t0, 4))
            r[k] = {"casts": casts, "no_mp_fall": misses}
        r["dur"] = c.dur
        r["t0"] = c.stay["t"][0]
        res[cap] = r
        print(cap, {k: (len(r[k]["casts"]), len(r[k]["no_mp_fall"])) for k in ("1", "2")},
              "mp falls of key 2:", sorted({x[1] for x in r["2"]["casts"]}))
        del c
    Path(a.out).mkdir(parents=True, exist_ok=True)
    (Path(a.out) / "buffs.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
