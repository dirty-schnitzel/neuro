"""PLAN-utility 2b-0, the build - THE STOP'S BREAKDOWN: the user's casts the open loop no longer offers a shot for.
Row 2 of step 2's open-loop gate (a shot offered on the user's side at their casts with a mob in the box in front)
fell on every graded stretch once the brain was offered shots by the star's band. For every such cast that 2b-1's
build offered a shot for and the band's build does not: what it was, and - where star_build.py's stored pairs hold
the cast (the mob whose pose began on the flight line) - whether THE HIT MOB WAS INSIDE THE BAND FROM OUR FEET AS
SEEN at the attack key's moment (the key-down + the capture's take-off lag less a frame: the nearest stored moment).
Inside it there = the band itself would have offered the shot; the brain's forecast of our feet (one rise for every
jump-shot: the jump's curve at the hands' median chord offset, from `x_cast`) lost it. Reads only; no GPU.

    python tools/brain/star_lost.py     -> OUT/build/lost.txt, lost.json
"""
import json
import pickle
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import star_lib as S  # noqa: E402

OLD, NEW = S.STEP2B1 / "open_loop_cont", S.OUT / "build" / "open_loop"
STRETCH = {"M2": ("M2", 0.033), "JJ2_P2": ("JJ2", 0.017), "REF_P3": ("REF", 0.083), "REF_P6": ("REF", 0.083)}
BAND = dict(S.MEOW, near=True)


def offered(r):
    return any(o["do"] == "shot" and o["side"] == r["f"] for o in r.get("opts") or ())


def band_at(case, moment):
    """Is the case's hit mob inside the band from our feet as seen at that moment (None: not judged)."""
    sn = case["snap"].get(moment)
    if sn is None:
        return None
    x, y, ms = sn
    m = next((m for m in ms if m[0] == case["mob"]), None)
    if m is None:
        return None
    a = S.arrays([dict(S.rel(m[2], m[3], m[1], x, y, case["f"]), R=case["R"])])
    return bool(S.shape_b(a, BAND)[0]), round(float(a["d_c"][0])), round(float(a["v"][0]))


def main():
    with open(S.OUT / "cases.pkl", "rb") as fh:
        pairs = pickle.load(fh)["pairs"]
    lines, res = [], {}
    tot = Counter()
    for name, (cap, moment) in STRETCH.items():
        ps = sorted((c["t"], c) for c in pairs if c["cap"] == cap)
        ts = np.array([t for t, _ in ps])
        old = {round(r["t"], 3): r for r in json.loads((OLD / f"{name}_casts.json").read_text(encoding="utf-8"))}
        new = {round(r["t"], 3): r for r in json.loads((NEW / f"{name}_casts.json").read_text(encoding="utf-8"))}
        rows = [t for t, r in old.items() if r["ok"] and r["front"]]
        lost = [t for t in rows if offered(old[t]) and not offered(new[t])]
        gained = [t for t in rows if not offered(old[t]) and offered(new[t])]
        T = Counter()
        lines.append(f"== {name}: row 2's casts {len(rows)}; offered by 2b-1's build {sum(offered(old[t]) for t in rows)}, "
                     f"by the band's {sum(offered(new[t]) for t in rows)}; lost {len(lost)}, gained {len(gained)} "
                     f"(the band judged at the key-down + {moment} s)")
        out = []
        for t in lost:
            r = old[t]
            g = r["tg"] or {}
            off = None if r.get("tj") is None else round(r["t"] - r["tj"], 3)
            k = int(np.argmin(np.abs(ts - t))) if len(ts) else -1
            v = band_at(ps[k][1], moment) if k >= 0 and abs(ts[k] - t) < 0.02 else None
            reacted = g.get("st") in ("hit", "dying")
            what = ("no reaction" if not reacted else "reacted, no stored pair" if v is None else
                    "INSIDE the band at the key (the forecast lost it)" if v[0] else "outside the band at the key")
            T[what] += 1
            tot[what] += 1
            out.append({"t": t, "kind": r["kind"], "scope": r["scope"], "tdx": r["tdx"], "dy_floor": g.get("dyg"),
                        "up_at_release": r["up"], "off": off, "reaction": g.get("st"), "at_key": v, "what": what})
            lines.append(f"   {t:9.2f} {r['kind']:14} the target {r['tdx']} px, its feet {g.get('dyg')} from our floor; the "
                         f"chord's offset {off}; we were {r['up']} px up at the release; {what}"
                         + (f" - at the key {v[1]} px in front, feet {v[2]:+d}" if v else ""))
        lines.append(f"   {dict(T)}")
        res[name] = {"rows": len(rows), "before": sum(offered(old[t]) for t in rows),
                     "now": sum(offered(new[t]) for t in rows), "lost": out, "gained": gained, "by": dict(T)}
    lines.append(f"ALL FOUR: {dict(tot)}")
    d = S.OUT / "build"
    (d / "lost.txt").write_text("\n".join(lines), encoding="utf-8")
    (d / "lost.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
