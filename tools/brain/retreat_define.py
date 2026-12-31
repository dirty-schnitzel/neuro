"""R1 + R3 of the retreat measurement: IS THE RETREAT'S DEFINITION RIGHT, and THE RETREAT ITSELF (retreat_lib.py
defines the retreat "def0", its classes, the sources, "survives").

    python tools/brain/retreat_define.py            -> .../threat/retreat/walks.json (one row a walk key-down with a
                                                       mob near), r1.json (the counts), r3.json (the distributions)
    python tools/brain/retreat_define.py sheet      -> .../threat/retreat/r1_sheet.png (16 of JJ2's def0 retreats,
                                                       drawn at random with SEED, the key-down frame | the next cast's)

Every walk key-down of the user's stretches (not on a rope, us seen) with a seen live mob in the floor band within
250 px gap is a row: the nearest such mob, its gap, side, closing speed; the press's length, our x moved (away from
the mob +), a jump or an attack key-down inside it, the gap at its end, the previous and the next cast (within 2 s of
its end: kind, side to the mob, target = that mob?, the gap to it at that cast, in px and in R), a hit on us inside it
or within 1.5 s after, its CLASS (retreat_lib). R1's grid: the count of "away, no attack inside" key-downs under each
gap limit x closing rule x minimum length.
FOUND (2026-12-13): def0 reproduces threat_casts Q6 exactly (JJ2 36 + 10, BK 12, Beeperz 78 + 26). Its closing rule
only selects a mob walking our way at its walk speed (JJ2 p50 37 px/s, max 50); with no closing rule JJ2 has 47 + 16.
JJ2's 46: 33 shoot back (26 of them moved >= 10 px), 7 to a drop, 3 back-shot walks, 1 tap, 1 to another mob, 1 other.
The sheet's 16 (seed 20261213): 10 step 12-85 px away and shoot back at the same mob, 1 marginal (9 px), 5 are not
(a 0 px tap, two ~200 px walks away, two moves of 3-4 px).
"""
import json
import random
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import retreat_lib as L  # noqa: E402
import threat_lib as tl  # noqa: E402

SEED = 20261213
NEAR_MAX = 250.0


def walks(spec):
    S = L.Src(spec)
    casts = L.casts_of(S)
    ct = [c["t"] for c in casts]
    att, jumps, loot = S.downs["attack"], S.downs["jump"], S.downs["loot"]
    hits = S.hits()
    import bisect
    out = []
    for t0, t1, key in S.walk_presses():
        if not S.inside(t0):
            continue
        i = S.at(t0)
        if S.place[i] in ("rope", None):
            continue
        near = S.near(i, NEAR_MAX)
        if not near:
            continue
        m = min(near, key=lambda z: z["gap"])
        s, d = m["s"], (1 if key == "right" else -1)
        t1e = t1 if t1 is not None else t0 + 5
        k = S.at(t1e)
        dxs = S.me[k, 0] - S.me[i, 0]
        moved_away = None if np.isnan(dxs) else float(dxs * -s)
        shot = any(t0 <= a <= t1e for a in att)
        jd = [j for j in jumps if t0 <= j <= t1e]
        j1 = bisect.bisect_right(ct, t0)
        nxt = casts[j1] if j1 < len(casts) and casts[j1]["t"] <= t1e + L.NEXT_S else None
        prv = casts[j1 - 1] if j1 > 0 else None
        gap_end = S.gap_to(m["id"], m["kind"], t1e)
        row = {"spec": spec, "group": tl.group(spec), "who": L.who_of(spec), "t0": round(t0, 3),
               "t1": round(t1e, 3), "len": round(t1e - t0, 3), "key": key, "place": S.place[i],
               "dir": "away" if d == -s else "toward", "mob": m["id"], "mkind": m["kind"],
               "mname": S.geo.name.get(m["kind"]), "gap0": m["gap"], "close": m["close"], "gap_end": gap_end,
               "moved_away": None if moved_away is None else round(moved_away, 1),
               "moved_abs": None if np.isnan(dxs) else round(abs(float(dxs)), 1),
               "shot_during": shot, "jump_during": bool(jd), "R": S.R,
               "n_near150": sum(z["gap"] < 150 for z in near),
               "hit_in_or_1.5s": any(t0 <= h <= t1e + 1.5 for h in hits),
               "prev_cast": None if prv is None else {"dt": round(t0 - prv["t"], 3), "kind": prv["kind"],
                                                       "at_mob": prv["tid"] == m["id"]}}
        if nxt is not None:
            g = S.gap_to(m["id"], m["kind"], nxt["t"])
            row["next_cast"] = {"t": round(nxt["t"], 3), "dt_end": round(nxt["t"] - t1e, 3), "kind": nxt["kind"],
                                "side": "toward" if nxt["f"] == s else "away", "at_mob": nxt["tid"] == m["id"],
                                "tid": nxt["tid"], "gap": g, "gap_R": None if g is None else round(g / S.R, 3),
                                "tj_in_press": nxt["tj"] is not None and t0 <= nxt["tj"] <= t1e}
        else:
            row["next_cast"] = None
        # the drop near us where a loot key went down during the press or 1 s after
        lk = [x for x in loot if t0 <= x <= t1e + 1.0]
        row["loot_drop"] = False
        if lk and S.drops is not None:
            for x in lk:
                a = S.at(x)
                if not np.isnan(S.me[a, 0]) and any(abs(dr[0] - S.me[a, 0]) <= 60 and abs(dr[1] - S.me[a, 1]) <= 40
                                                     for dr in S.drops[a] or []):
                    row["loot_drop"] = True
        row["loot_key"] = bool(lk)
        row["cls"] = classify(row)
        out.append(row)
    return out


def classify(r):
    nc = r["next_cast"]
    if nc is not None and nc["kind"] == "back" and nc["tj_in_press"]:
        return "backshot_walk"
    if r["len"] < L.TAP_S and (r["moved_abs"] is None or r["moved_abs"] < L.TAP_PX):
        return "turn_tap"
    if r["loot_drop"]:
        return "to_drop"
    if nc is not None and nc["dt_end"] <= L.NEXT_S:
        if nc["at_mob"] or nc["side"] == "toward":
            return "shoot_back"
        if r["dir"] == "away" and nc["side"] == "away":
            return "to_other_mob"
    return "other"


def def0(r, gap=150, close=10.0, minlen=0.0):
    if r["dir"] != "away" or r["shot_during"] or r["gap0"] >= gap or r["len"] < minlen:
        return False
    if close is None:
        return True
    return r["close"] is not None and r["close"] >= close


def run():
    rows = []
    for spec in L.USER_SPECS:
        w = walks(spec)
        print(f"{spec:6} walk key-downs with a mob within {NEAR_MAX:.0f} px: {len(w)}; def0 {sum(def0(r) for r in w)}")
        rows += w
    L.save("walks.json", rows)
    # ---- R1: the grid
    groups = {"JJ2 fit": lambda r: r["who"] == "JenkinsJob2" and r["group"] == "fit",
              "JJ2 grade": lambda r: r["who"] == "JenkinsJob2" and r["group"] == "grade",
              "BK": lambda r: r["group"] == "BK",
              "Beeperz fit": lambda r: r["who"] == "Beeperz" and r["group"] == "fit",
              "Beeperz grade": lambda r: r["who"] == "Beeperz" and r["group"] == "grade"}
    grid = {}
    for gname, gf in groups.items():
        rs = [r for r in rows if gf(r)]
        for gap in (30, 60, 100, 150, 200, 250):
            for cl in (10.0, 0.0, None, 30.0):
                for ml in (0.0, 0.12, 0.25):
                    grid.setdefault(gname, {})[f"gap<{gap}|close>={cl}|len>={ml}"] = sum(def0(r, gap, cl, ml) for r in rs)
    r1 = {"grid": grid, "classes_def0": {}, "classes_noclose": {}, "classes_def0_refined": {}}
    for gname, gf in groups.items():
        rs = [r for r in rows if gf(r)]
        r1["classes_def0"][gname] = dict(Counter(r["cls"] for r in rs if def0(r)))
        r1["classes_noclose"][gname] = dict(Counter(r["cls"] for r in rs if def0(r, close=None)))
        # closing speeds of the def0 retreats' mobs and of all "away" walks: how much do mobs chase here?
        r1.setdefault("close_def0", {})[gname] = tl.q([r["close"] for r in rs if def0(r)])
        r1.setdefault("close_away_all150", {})[gname] = tl.q([r["close"] for r in rs if def0(r, close=None)])
        r1.setdefault("close_null_share_away150", {})[gname] = (
            sum(r["close"] is None for r in rs if def0(r, close=None)), sum(def0(r, close=None) for r in rs))
    L.save("r1.json", r1)
    # ---- R3: the retreat itself = def0, and the refined set (no closing rule; classes shoot_back only)
    r3 = {}
    sets = {"def0": lambda r: def0(r),
            "refined (away, no attack, gap<150, any closing, not tap / back-shot walk / drop, shoots back)":
                lambda r: def0(r, close=None) and r["cls"] == "shoot_back"}
    for sname, sf in sets.items():
        for gname, gf in groups.items():
            rs = [r for r in rows if gf(r) and sf(r)]
            if not rs:
                continue
            R = rs[0]["R"]
            nc = [r["next_cast"] for r in rs if r["next_cast"]]
            r3.setdefault(sname, {})[gname] = {
                "n": len(rs), "gap0": tl.q([r["gap0"] for r in rs]), "gap0_R": tl.q([r["gap0"] / R for r in rs]),
                "gap_end": tl.q([r["gap_end"] for r in rs]),
                "gap_end_R": tl.q([None if r["gap_end"] is None else r["gap_end"] / R for r in rs]),
                "gap_gain": tl.q([None if r["gap_end"] is None else r["gap_end"] - r["gap0"] for r in rs]),
                "len_s": tl.q([r["len"] for r in rs]), "moved_away_px": tl.q([r["moved_away"] for r in rs]),
                "moved_away_R": tl.q([None if r["moved_away"] is None else r["moved_away"] / R for r in rs]),
                "with_jump": sum(r["jump_during"] for r in rs),
                "moved_away_px_jump": tl.q([r["moved_away"] for r in rs if r["jump_during"]]),
                "moved_away_px_nojump": tl.q([r["moved_away"] for r in rs if not r["jump_during"]]),
                "next_cast_within_2s": len(nc),
                "end_to_next_cast_s": tl.q([c["dt_end"] for c in nc]),
                "next_kind": dict(Counter(c["kind"] for c in nc)),
                "next_side": dict(Counter(c["side"] for c in nc)), "next_at_same_mob": sum(c["at_mob"] for c in nc),
                "gap_at_next_cast": tl.q([c["gap"] for c in nc]), "gap_at_next_cast_R": tl.q([c["gap_R"] for c in nc]),
                "prev_cast_dt": tl.q([r["prev_cast"]["dt"] for r in rs if r["prev_cast"]]),
                "prev_cast_at_mob": sum(bool(r["prev_cast"] and r["prev_cast"]["at_mob"]) for r in rs),
                "place": dict(Counter(r["place"] for r in rs)),
                "hit_in_or_1.5s": sum(r["hit_in_or_1.5s"] for r in rs)}
    L.save("r3.json", r3)
    print(json.dumps(r1["classes_def0"], indent=0))
    print(json.dumps(r1["classes_noclose"], indent=0))


# ---------------------------------------------------------------------- the sheet
def frame_names(cp):
    import pickle
    from neuro.config import CORPUS
    f = L.CACHE / f"frames_{cp.cap.replace('#', '_')}.pkl"
    if f.exists():
        return pickle.load(open(f, "rb"))
    L.CACHE.mkdir(parents=True, exist_ok=True)
    tdir = Path(CORPUS) / "work" / cp.cap / cp.kept
    byt = {}
    for p in sorted(tdir.glob("rows_*.pkl")):
        for r in pickle.load(open(p, "rb")):
            byt[round(float(r["t"]), 4)] = r["frame"]
    out = [byt.get(round(float(t), 4)) for t in cp.T]
    pickle.dump(out, open(f, "wb"))
    return out


def crop_panel(img, cam, me, mob, box, W=430, H=250, title=""):
    import cv2
    out = np.full((H + 20, W, 3), 30, np.uint8)
    if img is not None and cam is not None and not np.isnan(me[0]):
        sx, sy = int(me[0] - cam[0]), int(me[1] - cam[1])
        x0, y0 = max(0, min(img.shape[1] - W, sx - W // 2)), max(0, min(img.shape[0] - H, sy - H + 70))
        crop = img[y0:y0 + H, x0:x0 + W].copy()
        cv2.drawMarker(crop, (sx - x0, sy - y0), (0, 255, 0), cv2.MARKER_CROSS, 22, 2)
        if mob is not None:
            mx, my = int(mob[0] - cam[0]) - x0, int(mob[1] - cam[1]) - y0
            cv2.rectangle(crop, (mx + int(box[0]), my - 55), (mx + int(box[1]), my), (0, 0, 255), 2)
        out[20:20 + crop.shape[0], :crop.shape[1]] = crop
    cv2.putText(out, title, (4, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 0), 1, cv2.LINE_AA)
    return out


def sheet():
    import cv2
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "perc"))
    import frames as fr
    import replay_brain as rb
    rows = json.loads((L.OUT / "walks.json").read_text(encoding="utf-8"))
    pool = [r for r in rows if r["spec"] in L.JJ2_SPECS and def0(r)]
    rnd = random.Random(SEED)
    pick = sorted(rnd.sample(pool, min(16, len(pool))), key=lambda r: (r["spec"], r["t0"]))
    print(f"sheet: {len(pick)} of {len(pool)} JJ2 def0 retreats, random.Random({SEED}).sample; by stretch "
          f"{dict(Counter(r['spec'] for r in pick))}")
    cp = rb.cap_of("JJ2")
    names = frame_names(cp)
    geo = tl.Geo(cp)
    panels = []
    for n, r in enumerate(pick):
        box = geo.box.get(r["mkind"], (-20, 20))
        halves = []
        nc = r["next_cast"]
        for lab, t in (("key-down", r["t0"]), ("next cast", nc["t"] if nc else r["t1"] + 0.5)):
            i = cp.at(t)
            img = fr.read(cp.dir, names[i]) if names[i] else None
            m = next((m for m in cp.mobs[i] if m[0] == r["mob"]), None)
            halves.append(crop_panel(img, cp.cam[i], cp.me[i], None if m is None else (m[2], m[3]), box,
                                     title=f"{lab} t {t:.2f} ({names[i]})"))
        top = np.hstack(halves)
        lines = [f"#{n + 1} {r['spec']} t {r['t0']:.2f}: key {r['key']} ({r['dir']}) {r['len']:.2f} s, moved away "
                 f"{r['moved_away']} px, jump {r['jump_during']}, place {r['place']}",
                 f"mob {r['mob']} {r['mname']} gap {r['gap0']} -> {r['gap_end']} at the release; closing {r['close']} px/s;"
                 f" mobs <150: {r['n_near150']}",
                 "prev cast " + ("none" if not r["prev_cast"] else
                                 f"{r['prev_cast']['kind']} {r['prev_cast']['dt']} s before, at this mob {r['prev_cast']['at_mob']}"),
                 "next cast " + ("none in 2 s" if not nc else
                                 f"{nc['kind']} {nc['side']} +{nc['dt_end']} s after release, at this mob {nc['at_mob']}, gap {nc['gap']}")
                 + f"   CLASS {r['cls']}"]
        txt = np.full((18 * len(lines) + 6, top.shape[1], 3), 30, np.uint8)
        for k, s in enumerate(lines):
            cv2.putText(txt, s, (4, 15 + 18 * k), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
        panels.append(np.vstack([top, txt, np.full((6, top.shape[1], 3), 0, np.uint8)]))
    cols = 2
    pw = panels[0].shape[1]
    rows_ = [np.hstack(panels[k:k + cols] + [np.zeros_like(panels[0])] * (cols - len(panels[k:k + cols])))
             for k in range(0, len(panels), cols)]
    p = L.OUT / "r1_sheet.png"
    cv2.imwrite(str(p), np.vstack(rows_))
    print("->", p, "panel width", pw)
    (L.OUT / "r1_sheet_rows.json").write_text(json.dumps(pick, indent=1), encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "sheet":
        sheet()
    else:
        run()
