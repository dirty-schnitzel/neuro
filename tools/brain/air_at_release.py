"""The user's AIR SHARE (casts with no mob in the box) read the way PLAN-utility step 2's live row reads the bot's -
at the star's RELEASE with the bot's own box - on the same casts the style's `combat.air_share` was fitted on
(tools/brain/replay_combat.py `fit`: the `ok` casts of measurement 7 inside the FIT stretches). No video, no GPU,
nothing pressed; nothing existing is written.

    python tools/brain/air_at_release.py        -> F:/dev/maple-corpus/work/utility-plan/step2/air_at_release.json

Four readings, each per cast "is there a mob in the box in front" (front = the side of the last walk key-down before
the cast, the tools' rule):
  style       replay_combat.user_casts' own `front` (the style's definition: at the cast = the attack key-down of a
              press cast / the MP fall minus the median lag of a held cast; the mob's CENTRE 0 < dx <= R; its feet
              within the capture's band from the floor we left; mob state in capload.LIVE = live / hit / tentative)
              -> reproduces air_share
  row_keydown the row's box at the cast's time: the registry's us.throw_box (lo, hi, ylo, yhi) widened by each mob
              kind's half body (max(-b[0], b[2]) of mob.<kind>.body_box) in x, feet dy = mob y - OUR feet's y in
              ylo..yhi; mob state in ("live", "hit") (situation.ALIVE; the replay's `seen`)
  row_release the same at the cast's time + the registry's us.cast_lag_s (THE ROW'S OWN READING)
  style_release the style's box (centre, band from the floor left - taken anew at the release frame) at the release
  row_at_0.3, row_at_0.5   the row's box 0.3 / 0.5 s after the cast's time (a sensitivity: the registry's
              us.cast_lag_s is config.Events' start value 0.15 = the key -> MP step lag, not the star leaving the hand)
A cast is dropped from a reading when our feet are not known at its frame (counted per reading).
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
from capload import LIVE  # noqa: E402
from replay_brain import FIT, cap_of, registry_of  # noqa: E402
from replay_combat import rows_of, user_casts  # noqa: E402

from neuro.brain.utility.situation import ALIVE  # noqa: E402
from neuro.config import corpus_root  # noqa: E402

OUT = corpus_root() / "work" / "utility-plan" / "step2" / "air_at_release.json"
EXTRA = (0.199, 0.3, 0.5)   # (0.199: the moment step 2's first live run was read at)
#         # a sensitivity: the row's box this long after the key-down (M3's live run saw the star
                            # leave the hand 0.47-0.53 s after the key; us.cast_lag_s is the key -> MP step lag)
READS = ("style", "row_keydown", "row_release", "style_release", *(f"row_at_{x}" for x in EXTRA))


def floor_y(cp, i):
    """replay_combat.user_casts' rule: our feet on the last standing frame within 1 s before, else our feet."""
    T, me, place = cp.T, cp.me, cp.place
    k = i
    while k > 0 and T[i] - T[k] < 1.0 and place[k] != cp.STAND:
        k -= 1
    return me[k, 1] if place[k] == cp.STAND and not np.isnan(me[k, 1]) else me[i, 1]


def main():
    out = {"fit": list(FIT), "alive": list(ALIVE), "capload_LIVE": list(LIVE), "captures": {}, "casts": []}
    regs = {}
    for spec in FIT:
        name = spec.partition(":")[0]
        cp = cap_of(name)
        if name not in regs:
            reg = registry_of(cp)
            lag, box = reg.get("us.cast_lag_s"), reg.get("us.throw_box")
            kinds = sorted({int(m[1]) for ms in cp.mobs for m in ms})
            half = {}
            for k in kinds:
                b = reg.get(f"mob.{k}.body_box")
                half[k] = None if not b else float(max(-b[0], b[2], 0))
            regs[name] = (reg, lag, box, half)
            d = rows_of(name)
            out["captures"][name] = {"cap": cp.cap, "character": cp.profile.name, "R_style": d["R"],
                                     "band_style": d["band"], "cast_lag_s": lag, "throw_box": box,
                                     "half_body": {str(k): v for k, v in half.items()}}
            print(f"{name}: {cp.profile.name}, cast_lag_s {lag}, throw_box {box}, R (style) {d['R']}, band {d['band']}, "
                  f"half body {half}")
        reg, lag, box, half = regs[name]
        d = rows_of(name)
        R, band = d["R"], d["band"]
        lo, hi, ylo, yhi = box
        for r in user_casts(spec):
            if not r["ok"]:
                continue
            f = r["f"]
            row = {"spec": spec, "cap": name, "t": r["t"], "kind": r["kind"], "how": r["how"], "f": f,
                   "style": bool(r["front"])}
            for rd, t in (("row_keydown", r["t"]), ("row_release", r["t"] + lag), ("style_release", r["t"] + lag),
                          *((f"row_at_{x}", r["t"] + x) for x in EXTRA)):
                i = cp.at(t)
                x, y = cp.me[i]
                if np.isnan(x) or np.isnan(y):
                    row[rd] = None
                    continue
                hit = False
                if rd.startswith("row"):
                    for m in cp.mobs[i]:
                        if m[5] not in ALIVE:
                            continue
                        h = half.get(int(m[1])) or 0.0
                        dx = (m[2] - x) * f
                        if lo - h <= dx <= hi + h and ylo <= m[3] - y <= yhi:
                            hit = True
                            break
                else:
                    gy = floor_y(cp, i)
                    hit = any(m[5] in LIVE and 0 < (m[2] - x) * f <= R and band[0] <= m[3] - gy <= band[1]
                              for m in cp.mobs[i])
                row[rd] = hit
            out["casts"].append(row)

    def share(rows, rd):
        v = [c[rd] for c in rows if c[rd] is not None]
        n0 = sum(1 for x in v if not x)
        return {"n": len(v), "nothing": n0, "share": round(n0 / len(v), 4) if v else None,
                "dropped": sum(1 for c in rows if c[rd] is None)}

    C = out["casts"]
    groups = {"all": C}
    for spec in FIT:
        groups[f"stretch {spec}"] = [c for c in C if c["spec"] == spec]
    for name in out["captures"]:
        groups[f"capture {name}"] = [c for c in C if c["cap"] == name]
    by_char = defaultdict(list)
    for c in C:
        by_char[out["captures"][c["cap"]]["character"]].append(c)
    for k, v in by_char.items():
        groups[f"character {k}"] = v
    for k in sorted({c["kind"] for c in C}):
        groups[f"kind {k}"] = [c for c in C if c["kind"] == k]
    res = {g: {rd: share(rows, rd) for rd in READS} for g, rows in groups.items()}
    out["shares"] = res
    # where the readings disagree (release vs the style)
    out["crosstab_style_vs_row_release"] = dict(Counter(f"style={c['style']} row_release={c['row_release']}" for c in C))
    out["crosstab_row_keydown_vs_row_release"] = dict(Counter(f"keydown={c['row_keydown']} release={c['row_release']}"
                                                            for c in C))
    for g, s in res.items():
        print(f"{g:28} " + "  ".join(f"{rd} {s[rd]['nothing']}/{s[rd]['n']}={s[rd]['share']}"
                                     + (f" (drop {s[rd]['dropped']})" if s[rd]['dropped'] else "") for rd in READS))
    print(out["crosstab_style_vs_row_release"])
    print(out["crosstab_row_keydown_vs_row_release"])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    print(f"-> {OUT}")


if __name__ == "__main__":
    main()
