"""PLAN-second-pc P7 / PLAN-motor M4a: what the game did with the scripted keys of one `record --card` recording.

    python tools/perc/card/carddump.py rec REC --map 10001011 --x0 287 --name m4a_p7 --self-tag profiles/Neuralz_tag.npy
           --step 2 --t0 5 --t1 82                     (first, once: the kept replay; GPU)
    python tools/hw/p7_grade.py [REC] [--kept DIR] [--summary JSON]   -> OUT/grade.json, OUT/*.png, the rows printed

REC = F:\\dev\\maple-corpus\\work\\second-pc\\p7\\rec\\20261220_011622_card, OUT = ...\\p7\\grade. Reads only (no GPU, no
game, nothing pressed). The looks (30 a second) are tools/brain/m4_lag_looks.py's table built from the kept replay with
the recording's own keys.jsonl (Us on the map's graph: place stand / air / rope, our map x, the HUD's HP / MP). A key's t
is when it was written to the board (the recording's clock); a look's t its frame's time on the same clock.

Rows (the parts from the summary's "marks"; definitions after tools/brain/m4_lag.py where they fit):
  attack  per hold: every change of the read MP between consecutive MP reads in (down, up + 0.8 s]: time after the
          down and size (-8 = one Lucky Seven).
  walk    per hold: the start = m4_lag's walk start (first look >= 2 px the key's way, and >= 2 px on along it within the
          next two looks), x0 = the look before it; the end = the first look after the key-up from which x stays within
          1 px for 3 looks; the displacement; stalls = looks from the start to the end whose x is within 0.5 px of the
          look before (the key-up's own effect lag included: those after the up are listed apart).
  chord   per chord: a take-off = the first look with place air within 0.6 s of the shift down (the look before stand),
          an MP step < 0 within 0.8 s of the space down. A miss gets a frame row PNG.
  both    per case: every look from the first down - 0.1 s to the last up + 1 s (t, place, x, dx) and the sheet.
  first   the first key's first MP step.
  unseen  looks with place None, per part (from its first key-down to its last key-up + 1 s).
"""
import argparse
import json
import pickle
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "brain"))
sys.path.insert(0, str(ROOT / "tools" / "perc"))
import m4_lag_looks as LL  # noqa: E402
import frames as FR  # noqa: E402

P7 = Path(r"F:\dev\maple-corpus\work\second-pc\p7")
REC = P7 / "rec" / "20261220_011622_card"
KEPT = Path(r"F:\dev\maple-corpus\work\card-perception\replay\m4a_p7\20261220_011622_card")
SUMMARY = P7 / "game_20261220_011628.json"
OUT = P7 / "grade"
MAP = 10001011


def jsonl(p):
    return [json.loads(s) for s in Path(p).read_text(encoding="utf-8").splitlines() if s.strip()]


def rows(kept):
    for p in sorted(Path(kept).glob("rows_*.pkl")):
        for r in pickle.loads(p.read_bytes()):
            yield r["n"], r["t"], r["C"], r["facts"]


class G:
    def __init__(self, L):
        self.L, self.t = L, np.array([r["t"] for r in L])

    def before(self, t):
        return int(np.searchsorted(self.t, t, "right")) - 1

    def after(self, t):
        return int(np.searchsorted(self.t, t, "right"))

    def mp(self, i):
        m = self.L[i]["mp"]
        return None if m is None else m[0]


def mp_steps(g, t0, t1):
    """Changes of the read MP over the looks in (t0, t1]: [(t, size, n)], from the last read at or before t0."""
    i = g.before(t0)
    while i >= 0 and g.mp(i) is None:
        i -= 1
    last, out = (g.mp(i) if i >= 0 else None), []
    for j in range(g.after(t0), g.after(t1)):
        m = g.mp(j)
        if m is None:
            continue
        if last is not None and m != last:
            out.append((round(g.L[j]["t"] - t0, 3), m - last, g.L[j]["n"]))
        last = m
    return out


def presses(keys):
    out, down = [], {}
    for e in sorted(keys, key=lambda e: e["t"]):
        if e["down"]:
            down.setdefault(e["key"], e["t"])
        elif e["key"] in down:
            out.append((e["key"], down.pop(e["key"]), e["t"]))
    return sorted(out, key=lambda p: p[1])


def crop_at(v, t, box, w=300, h=220):
    """The card picture of the frame nearest t (60 a second), w x h around our tag box (screen coordinates)."""
    i = int(np.argmin(np.abs(np.asarray(v.t) - t)))
    K = v.frame(i)
    img = cv2.cvtColor(K, cv2.COLOR_YUV2BGR) if K is not None else np.zeros((768, 1366, 3), np.uint8)
    cx = 683 if box is None else box[0] + box[2] // 2
    cy = 450 if box is None else box[1] - 50
    x0, y0 = max(0, min(1366 - w, cx - w // 2)), max(0, min(768 - h, cy - h // 2 - 30))
    return img[y0:y0 + h, x0:x0 + w].copy(), v.t[i]


def box_near(g, t):
    i = max(0, g.before(t))
    for k in list(range(i, -1, -1))[:30]:
        if g.L[k]["box"] is not None:
            return g.L[k]["box"]
    return None


def sheet(v, g, cases, path):
    """cases: [(title, [(label, t)])] -> one row of crops per case."""
    w, h, top = 300, 220, 22
    rows_ = []
    for title, shots in cases:
        cells = []
        for lab, t in shots:
            c, tf = crop_at(v, t, box_near(g, t))
            c = cv2.copyMakeBorder(c, top, 0, 0, 2, cv2.BORDER_CONSTANT, value=(255, 255, 255))
            cv2.putText(c, f"{lab} t={tf:.2f}", (4, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 0, 0), 1)
            cells.append(c)
        row = np.hstack(cells)
        lab = np.full((20, row.shape[1], 3), 230, np.uint8)
        cv2.putText(lab, title, (4, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
        rows_.append(np.vstack([lab, row]))
    wmax = max(r.shape[1] for r in rows_)
    rows_ = [cv2.copyMakeBorder(r, 0, 0, 0, wmax - r.shape[1], cv2.BORDER_CONSTANT, value=(255, 255, 255)) for r in rows_]
    cv2.imwrite(str(path), np.vstack(rows_))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rec", nargs="?", default=str(REC))
    ap.add_argument("--kept", default=str(KEPT))
    ap.add_argument("--summary", default=str(SUMMARY))
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    keys = jsonl(Path(a.rec) / "keys.jsonl")
    summ = json.loads(Path(a.summary).read_text(encoding="utf-8"))
    LL.MAPS["p7"] = MAP
    L = LL.build("p7", rows(a.kept), keys)
    g = G(L)
    (OUT / "looks_p7.pkl").write_bytes(pickle.dumps({"looks": L, "keys": keys}))
    v = FR.video(Path(a.rec))
    # the parts: summary keys carry the part and t_rec
    part_of = {(k["key"], round(k["t_rec"], 3), not k["up"]): k["part"] for k in summ["keys"]}
    P = [(k, d, u, part_of.get((k, round(d, 3), True))) for k, d, u in presses(keys)]
    res = {"looks": len(L), "t": [L[0]["t"], L[-1]["t"]]}

    # ---- 1 attack
    att = [p for p in P if p[3] == "attack"]
    res["attack"] = []
    for k, d, u, _ in att:
        st = mp_steps(g, d, u + 0.8)
        res["attack"].append({"down": d, "up": u, "steps": st,
                              "n_minus8": sum(1 for s in st if s[1] == -8), "n_steps": len(st)})
    # ---- 5 first key
    k, d, u, _ = P[0]
    st = mp_steps(g, d, d + 1.5)
    res["first"] = {"key": k, "down": d, "first_mp_step": st[0] if st else None,
                    "mp_reads_before": [(round(r["t"], 3), g.mp(i)) for i, r in enumerate(L) if d - 1.0 <= r["t"] <= d]}

    # ---- 2 walk
    res["walk"] = []
    for k, d, u, _ in [p for p in P if p[3] == "walk"]:
        sg = 1 if k == "right" else -1
        i0 = g.before(d)
        x0 = L[i0]["x"]
        start = None
        for j in range(g.after(d), g.after(d + 0.6)):
            nx = next((L[q]["x"] for q in range(j + 1, min(len(L), j + 3)) if L[q]["x"] is not None), None)
            if L[j]["x"] is not None and x0 is not None and sg * (L[j]["x"] - x0) >= 2 and nx is not None \
                    and sg * (nx - L[j]["x"]) >= 2:
                start = j
                break
        end = None
        for j in range(g.after(u), g.after(u + 1.0)):
            xs = [L[q]["x"] for q in range(j, min(len(L), j + 3))]
            if j > 0 and L[j - 1]["x"] is not None and all(x is not None for x in xs) \
                    and max(xs + [L[j - 1]["x"]]) - min(xs + [L[j - 1]["x"]]) <= 1:
                end = j
                break
        c = {"key": k, "down": d, "up": u, "x_before": x0}
        if start is None or end is None:
            c["error"] = f"start {start} end {end}"
            res["walk"].append(c)
            continue
        xb = L[start - 1]["x"]
        c.update(look_before_start_t=L[start - 1]["t"], x_before_start=xb, start_lag=round(L[start]["t"] - d, 3),
                 end_t=L[end]["t"], end_lag_after_up=round(L[end]["t"] - u, 3), x_end=L[end]["x"],
                 disp=None if xb is None or L[end]["x"] is None else round(L[end]["x"] - xb, 1))
        stalls, places, hp = [], set(), []
        for j in range(start + 1, end):
            places.add(L[j]["place"])
            if L[j]["x"] is None or L[j - 1]["x"] is None:
                stalls.append((round(L[j]["t"] - d, 3), "unseen"))
            elif abs(L[j]["x"] - L[j - 1]["x"]) <= 0.5:
                stalls.append((round(L[j]["t"] - d, 3), "after up" if L[j]["t"] > u else "inside hold",
                               L[j]["x"]))
        hs = [L[j]["hp"][0] for j in range(g.before(d), end + 1) if L[j]["hp"] is not None]
        ys = [L[j]["y"] for j in range(start, end + 1) if L[j]["y"] is not None]
        dxs = [L[j]["x"] - L[j - 1]["x"] for j in range(start + 1, end) if L[j]["x"] is not None and L[j - 1]["x"] is not None]
        c.update(stalls=stalls, places=sorted(map(str, places)), hp_min_max=[min(hs), max(hs)] if hs else None,
                 y_min_max=[min(ys), max(ys)] if ys else None,
                 dx_per_look=[round(min(dxs), 2), round(float(np.median(dxs)), 2), round(max(dxs), 2)] if dxs else None,
                 nodes=sorted({L[j]["node"] for j in range(start, end + 1) if L[j]["node"] is not None}))
        res["walk"].append(c)

    # ---- 3 chord
    sh = [p for p in P if p[3] == "chord" and p[0] == "shift"]
    sp = [p for p in P if p[3] == "chord" and p[0] == "space"]
    res["chord"] = []
    miss_rows = []
    for (_, d, u, _), (_, d2, u2, _) in zip(sh, sp):
        i = g.before(d)
        take = None
        for j in range(g.after(d), g.after(d + 0.6)):
            if L[j]["place"] == "air":
                take = j
                break
        st = mp_steps(g, d2, d2 + 0.8)
        neg = [s for s in st if s[1] < 0]
        ys = [L[j]["y"] for j in range(g.after(d), g.after(d + 0.8)) if L[j]["y"] is not None]
        c = {"shift_down": d, "space_down": d2, "gap_ms": round((d2 - d) * 1000, 1), "place_before": L[i]["place"],
             "takeoff_lag": None if take is None else round(L[take]["t"] - d, 3),
             "peak_px": None if not ys or L[i]["y"] is None else round(L[i]["y"] - min(ys), 1),
             "mp_steps": st, "mp_step": neg[0] if neg else None,
             "places_0.8s": [L[j]["place"] for j in range(g.after(d), g.after(d + 0.8))]}
        res["chord"].append(c)
        if take is None or not neg:
            miss_rows.append((f"chord at {d:.2f}: take-off {c['takeoff_lag']}, MP step {c['mp_step']}",
                              [(f"+{o:.2f}", d + o) for o in (-0.05, 0.1, 0.2, 0.3, 0.45, 0.6, 0.8)]))
    if miss_rows:
        sheet(v, g, miss_rows, OUT / "chord_misses.png")
    # an all-chords sheet too (a look at the pose)
    sheet(v, g, [(f"chord {n}: shift {c['shift_down']:.2f}", [(f"+{o:.2f}", c["shift_down"] + o)
                                                                for o in (0.1, 0.2, 0.3, 0.45, 0.6)])
                 for n, c in enumerate(res["chord"][:5])], OUT / "chord_sheet_1-5.png")
    sheet(v, g, [(f"chord {n}: shift {c['shift_down']:.2f}", [(f"+{o:.2f}", c["shift_down"] + o)
                                                                for o in (0.1, 0.2, 0.3, 0.45, 0.6)])
                 for n, c in enumerate(res["chord"][5:], 5)], OUT / "chord_sheet_6-10.png")

    # ---- 4 both
    bo = [p for p in P if p[3] == "both"]
    res["both"] = []
    shots = []
    for n in range(0, len(bo), 2):
        (k1, d1, u1, _), (k2, d2, u2, _) = sorted(bo[n:n + 2], key=lambda p: p[1])
        tab = []
        for j in range(g.after(d1 - 0.1), g.after(u2 + 1.0)):
            r = L[j]
            dx = None if r["x"] is None or L[j - 1]["x"] is None else round(r["x"] - L[j - 1]["x"], 1)
            tab.append((round(r["t"] - d1, 3), r["place"], r["x"], dx))
        res["both"].append({"first": k1, "d1": d1, "u1": u1, "second": k2, "d2": d2, "u2": u2, "looks": tab})
        shots.append((f"both {n // 2 + 1}: {k1} down {d1:.2f}, {k2} down +{d2 - d1:.2f}, {k1} up +{u1 - d1:.2f}, "
                      f"{k2} up +{u2 - d1:.2f}",
                      [("1st dn+0.1", d1 + 0.1), ("2nd dn+0.1", d2 + 0.1), ("mid", (d2 + u1) / 2),
                       ("1st up+0.1", u1 + 0.1), ("1st up+0.3", u1 + 0.3), ("2nd up+0.1", u2 + 0.1),
                       ("2nd up+0.4", u2 + 0.4)]))
    sheet(v, g, shots, OUT / "both_sheet.png")
    # a plot of x against time per case
    W, H, pad = 900, 300, 40
    for c in res["both"]:
        img = np.full((H, W, 3), 255, np.uint8)
        xs = [x for _, _, x, _ in c["looks"] if x is not None]
        lo, hi = min(xs) - 10, max(xs) + 10
        T1 = c["looks"][-1][0] + 0.05
        X = lambda t: int(pad + (t + 0.1) / (T1 + 0.1) * (W - 2 * pad))
        Y = lambda x: int(H - pad - (x - lo) / max(1, hi - lo) * (H - 2 * pad))
        for lab, t, col in (("1dn", 0, (0, 150, 0)), ("2dn", c["d2"] - c["d1"], (200, 0, 0)),
                            ("1up", c["u1"] - c["d1"], (0, 150, 0)), ("2up", c["u2"] - c["d1"], (200, 0, 0))):
            cv2.line(img, (X(t), pad), (X(t), H - pad), col, 1)
            cv2.putText(img, lab, (X(t) + 2, pad - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.4, col, 1)
        for t, pl, x, _ in c["looks"]:
            if x is not None:
                cv2.circle(img, (X(t), Y(x)), 3, (0, 0, 255) if pl == "air" else (0, 0, 0), -1)
        cv2.putText(img, f"{c['first']} then {c['second']}: x {lo + 10:.0f}..{hi - 10:.0f} (red = air)", (pad, H - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1)
        cv2.imwrite(str(OUT / f"both_x_{c['d1']:.0f}.png"), img)

    # ---- unseen per part
    parts = {}
    for k, d, u, pt in P:
        a0, a1 = parts.get(pt, (1e9, -1e9))
        parts[pt] = (min(a0, d), max(a1, u + 1.0))
    res["unseen"] = {pt: {"looks": g.after(b) - g.after(a), "unseen": sum(1 for r in L if a < r["t"] <= b and r["place"] is None),
                          "no_tag": sum(1 for r in L if a < r["t"] <= b and r["tag"] is None)}
                     for pt, (a, b) in parts.items()}
    (OUT / "grade.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    pr = lambda *s: print(*s, flush=True)
    pr("looks", res["looks"], res["t"])
    for c in res["attack"]:
        pr("ATTACK", round(c["down"], 3), "steps", c["steps"])
    pr("FIRST", res["first"])
    for c in res["walk"]:
        pr("WALK", {q: c[q] for q in c if q != "stalls"}, "\n    stalls", c.get("stalls"))
    for c in res["chord"]:
        pr("CHORD", {q: c[q] for q in c if q != "places_0.8s"}, "\n    places", c["places_0.8s"])
    for c in res["both"]:
        pr("BOTH", c["first"], round(c["d1"], 3), c["second"], "+%.3f" % (c["d2"] - c["d1"]),
           "1up +%.3f 2up +%.3f" % (c["u1"] - c["d1"], c["u2"] - c["d1"]))
        pr("   ", c["looks"])
    pr("UNSEEN", res["unseen"])


if __name__ == "__main__":
    main()
