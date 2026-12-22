"""How the scene camera comes back after a loss (PLAN-dashboard step 11 B, gate G11.2): the live Perceiver over losses cut
out of the bank's captures, its camera beside the kept replay's (tools/perc/track/dump.py: the same frames, played whole).

    python tools/perc/replay/camera_back.py [--caps SESSION#K ...] [--cases N] [--far PX] [--seed S] [--old REF] [--out FILE.json]
    python tools/perc/replay/camera_back.py --hole          the capture 20261118_232410_1#11 as recorded (its 6.4 s hole)

A case: 5 looks of the capture, the loss, then 2.5 s of the capture from another moment, the camera at least `--far` px
away on one axis (700: the hunt day's 20261221_123550_card_4). 30 looks a second. The loss, in turn: `hole` = no frames for
6 s; `black` = 1 s of black frames (a portal's fade); `menu` = 1 s of the old view with a flat window over most of it and
over the minimap (the scene, our tag and the minimap gone at once).
Per case: `back_s` = the first look after the loss with the reference camera (within 1 px), on the frames' clock; `wrong` =
looks after the loss with another camera than the reference's; `wrong_end` = the last look's camera is a wrong one.
Our name tag is the capture's character's (its kept replay's meta `self_tag`): with no tag read there is no minimap's
camera, and a lost camera then comes back only near where it was lost. A reference frame counts only where the kept replay's own match share is >= 0.7.
"""
import argparse
import importlib.util
import json
import random
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
for p in ("tools/perc/track", "tools/perc/replay", "tools/perc", ""):
    sys.path.insert(0, str(ROOT / p))
HOLE = "20261118_232410_1#11"
CAPS = ["20261123_163821_2#0", "20261118_232410_1#9", "20261126_200826_2#0"]      # Perion, Evil Eye I, Ant Tunnel IV
STEP, AFTER_S, SURE = 2, 2.5, 0.7


def load(cap):
    import dump
    spec = importlib.util.spec_from_file_location("perf_bench", ROOT / "tools" / "perf" / "bench.py")
    bench = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bench)
    c = dump.clip_of(cap)
    tag = dump.meta(cap).get("self_tag")                      # (the capture's character; None = the default one)
    return c, dump.rows(cap), bench.build(c.map_id, self_tag=None if tag is None else np.load(tag))[0]


def true(r):
    """The kept replay's camera of a row, or None (not found there, or not sure)."""
    return tuple(r["C"]) if r["C"] is not None and (r["facts"].get("scene_share") or 0) >= SURE else None


def menu(img):
    m = img.copy()
    m[40:660, 0:1200] = 200
    return m


def off(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def judge(looks):
    """[(t after the loss, camera or None, the reference or None, share)] -> the case's numbers."""
    k = [x for x in looks if x[2] is not None]
    back = next((t for t, C, ref, _ in k if C is not None and off(C, ref) <= 1), None)
    wrong = [x for x in k if x[1] is not None and off(x[1], x[2]) > 1]
    return {"back_s": None if back is None else round(back, 3), "looks": len(k), "wrong": len(wrong),
            "wrong_end": bool(wrong) and wrong[-1] is k[-1], "wrong_px": max((off(x[1], x[2]) for x in wrong), default=0),
            "wrong_share": round(max((x[3] or 0 for x in wrong), default=0), 3)}


def splices(rows, n, far, rng):
    """n pairs of row numbers (lost after a, going on at b), the camera >= `far` px away."""
    fps_after = int(AFTER_S * 60)
    ok = [i for i in range(10, len(rows) - fps_after) if true(rows[i]) is not None]
    out = []
    for _ in range(100_000):
        a, b = rng.choice(ok), rng.choice(ok)
        gap = rows[min(b + fps_after, len(rows) - 1)]["t"] - rows[b]["t"]
        if off(true(rows[a]), true(rows[b])) >= far and gap < 1.5 * AFTER_S:
            out.append((a, b))
            if len(out) == n:
                break
    return out


def run_cap(cap, n, far, seed):
    c, rows, per = load(cap)
    rng, now, out = random.Random(seed), 0.0, []

    def look(img):
        nonlocal now
        now += STEP / 60
        obs = per.observe(img, now)
        return obs.scene_cam, per.facts.scene_share

    for k, (a, b) in enumerate(splices(rows, n, far, rng)):
        kind = ("hole", "black", "menu")[k % 3]
        per.scene_cam.C, per.scene_cam.misses, per.scene_cam.step = true(rows[a]), 0, (0, 0)      # (each case begins on it)
        per.scene_cam.share, per.world.cam.C = 0.9, tuple(map(float, true(rows[a])))
        for i in range(a - 4 * STEP, a + 1, STEP):
            img = c.read(rows[i]["frame"])
            at, _ = look(img)
        started = at is not None and true(rows[a]) is not None and off(at, true(rows[a])) <= 1
        if kind == "hole":
            now += 6.0
        else:
            gone = np.zeros_like(img) if kind == "black" else menu(img)
            for _ in range(30):
                look(gone)
        t0, looks = now + STEP / 60, []
        for i in range(b, b + int(AFTER_S * 60), STEP):
            C, share = look(c.read(rows[i]["frame"]))
            looks.append((now - t0, C, true(rows[i]), share))
        out.append({"cap": cap, "map": c.map_id, "kind": kind, "a": rows[a]["n"], "b": rows[b]["n"], "started": started,
                    "px": off(true(rows[a]), true(rows[b])), **judge(looks)})
    return out


def run_hole(after_s=1e9):
    """20261118_232410_1#11 from 2 s before its hole to its end. The reference after it: none in the kept replay (it never
    came back) - the looks' cameras are listed beside the minimap's."""
    c, rows, per = load(HOLE)
    cut = next(i for i in range(1, len(rows)) if rows[i]["t"] - rows[i - 1]["t"] > 5)
    looks = []
    for i in range(max(0, cut - 120), len(rows), STEP):
        if rows[i]["t"] - rows[cut]["t"] > after_s:
            break
        obs = per.observe(c.read(rows[i]["frame"]), rows[i]["t"])
        seed = None if obs.map_pos is None or obs.me is None else (obs.map_pos[0] - obs.me[0], obs.map_pos[1] - obs.me[1])
        looks.append((rows[i]["t"] - rows[cut]["t"], obs.scene_cam, per.facts.scene_share, seed))
    after = [x for x in looks if x[0] >= 0]
    back = next((x for x in after if x[1] is not None and (x[2] or 0) >= SURE), None)
    d = [off(x[1], x[3]) for x in after if x[1] is not None and x[3] is not None]
    return {"cap": HOLE, "blind_before": sum(x[1] is None for x in looks if x[0] < 0), "looks_after": len(after),
            "found_after": sum(x[1] is not None for x in after), "back_s": back and round(back[0], 3),
            "back_at": back and [back[1], back[2]],
            "share_after": [round(float(v), 3) for v in np.percentile([x[2] for x in after if x[1]] or [0], [0, 50, 100])],
            "off_minimap_max": round(float(max(d)), 1) if d else None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--caps", nargs="+", default=CAPS)
    ap.add_argument("--cases", type=int, default=9, help="per capture")
    ap.add_argument("--far", type=int, default=700)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--hole", action="store_true")
    ap.add_argument("--old", metavar="REF", help="neuro's code from this git ref (default: the working tree)")
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.old:
        import run
        sys.meta_path.insert(0, run.GitSource(a.old))
    t = time.perf_counter()
    if a.hole:
        res = [run_hole()]
    else:
        res = [r for cap in a.caps for r in run_cap(cap, a.cases, a.far, a.seed)]
    for r in res:
        print(json.dumps(r))
    if not a.hole:
        b = [r["back_s"] for r in res if r["back_s"] is not None]
        print(f"{len(res)} cases ({sum(r['started'] for r in res)} began on the right camera): back in {len(b)}"
              + (f", after min / p50 / p90 / max {min(b):.2f} / {np.median(b):.2f} / {np.percentile(b, 90):.2f} / {max(b):.2f} s"
                 if b else "") + f"; over 2 s or never {len(res) - sum(x <= 2 for x in b)}; looks with a wrong camera "
              f"{sum(r['wrong'] for r in res)} in {sum(r['wrong'] > 0 for r in res)} cases, {sum(r['wrong_end'] for r in res)} "
              "at a case's end")
    print(f"{time.perf_counter() - t:.0f} s")
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
