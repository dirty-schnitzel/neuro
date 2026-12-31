"""PLAN-damage D-5, measurement: THE PARTS OF THE `star-shape` CAPTURE, THE LIP RULE REFITTED ON PART A, THE BAND ON
PARTS B, C, D. Reads stored files only (damage_slope's casts.pkl of label d5, the kept replay, the stay's video);
no GPU, no game; nothing under neuro/ or styles/ is touched.

    python tools/brain/damage_d5_parts.py all       -> OUT/parts.txt, parts.json, lip.txt, lip.json, bcd.txt,
                                                       overview.png, sheet_<part>.png
    (OUT = CORPUS/work/utility-plan/damage/d5/parts; a file that exists is never overwritten: the run stops.)

THE CAPTURE: 20261218_001422_1#0 (JenkinsJob2, Lucky Seven `space`, jump `shift`, Perion Street Corner 10004040).
THE CASTS: damage_slope.py's (label d5: every `space` key-down; outcome hit / over / hit-trk / unclear / None; the
  fit / grade halves = alternate 30-s blocks). JUDGED = damage_slope_grade.prep()'s (outcome hit / over / hit-trk,
  our feet and the mob seen at the band's moment).
THE MOMENT: the key-down + 0.017 s (damage_slope.O). Our x, y and every mob from the cast's snapshot there.
THE TARGET: a judged cast's prep() target (the hit mob; an over's nearest live mob in front with feet -160..+200 px
  from ours). A cast that is not judged: the hit mob when one, else the same nearest-in-front rule (dying mobs too).
THE SLOPES (the map's ground chain, footholds 52 / 51, 9 / 13, 28, 58):
  A_R foot x 450 (y 2145) -> edge 630 (y 2025), rising to the right; A_L its mirror (-450 -> -630, rising left);
  B1  foot 1440 (2025) -> edge 1530 (1965), upper flat 1530-1710; B2 foot 1710 (1965) -> edge 1800 (1905).
  u = (our x - foot) / (edge - foot): 0 at the foot, 1 at the edge.
  PLACE   foot u < 0.17 (down to u -0.25: the flat just before the foot), a third 0.17-0.5, two thirds 0.5-0.83,
          under the edge 0.83-1.05.
  PAST    p = (the mob's x - edge) x the slope's direction; the mob ON THE UPPER FLAT = its feet within 6 px of the
          edge's y and p > 0 (for B1 also before B2's foot). "~100" p <= 160; "~220" 160 < p <= 330; "far" beyond.
THE PARTS (first match wins; every cast gets one):
  A   on A_R / A_L, u in [-0.25, 1.05], facing up the slope, our floor = the ground chain, the target on the upper flat.
  B   the same on B1 / B2.
  (E-follow-up is checked here, between B and C.)
  C   at the bowl's edge (A_R / A_L: u >= 0.83, or on the upper flat within 80 px past the edge), facing down into
      the bowl, the target on the bowl's floor (feet within 6 px of 2145). Its distance is reported (asked 150-320).
  D   facing the target, its floor 4-64 px lower than ours (dfloor), |centre dx| 70-150 px.
  E-follow-up   not A / B, and we PASSED the target within the 4 s before the cast (its side of us flipped: the
      last frame with it > 5 px on our other side) with a jump key-down from 1 s before that frame to the cast, and a
      slope (|gradient| >= 0.05) under the target or us at that frame, or 40 px either side (E: "jump over a Stump on
      the slope, then turn and shoot"). Checked before C and D. The E flag (dt, near a slope, the mob's x then) is
      printed beside every cast that passed a mob with a jump, slope or not.
  other   the rest, described by damage_slope_grade.classify's class and the target's d.
THE LIP RULE: damage_slope_grade.v_pen("pen_hm", theta, above_only=True) = the band AND NOT (pen_hm > theta and the
  mob's floor > 4 px higher than ours). Fitted on part A's judged casts of the FIT half (hit-trk out, as cmd_grade
  does), by bal(score()) = hits right share + overs explained share, theta -30..40 by 5 and by 1; ties: the first
  (lowest) theta, as fit_grid. Graded on part A's grade half, B, the rest, and the whole capture.
THE BAND'S LOWER EDGE (bcd.txt): for a hit the band misses, how far its body's top is under the band's lower edge
  (meowdb's band, the body's d span clipped to 65..R, the smallest gap over 7 samples) - or above the top edge, or
  out of the band's d span.
THE SHEETS: the stay's video frame at the moment, cropped around us and the target (cyan = our feet, magenta = the
  target's feet), one PNG per part.
"""
import json
import os
import pickle
import sys
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "tools" / "perc"))
import damage_slope as D  # noqa: E402  (close_lib: BRAIN_NOCACHE, the paths)
import damage_slope_grade as G  # noqa: E402
import star_lib as S  # noqa: E402
from neuro.config import corpus_root  # noqa: E402

CAP = "20261218_001422_1#0"
CASTS = D.OUT / "d5" / "casts.pkl"
OUT = Path(os.environ.get("D5_PARTS_OUT") or corpus_root() / "work" / "utility-plan" / "damage" / "d5" / "parts")
MAP = 10004040
SLOPES = {"A_R": dict(foot=450.0, edge=630.0, yf=2145.0, ye=2025.0, dir=1, flat_end=1440.0),
          "A_L": dict(foot=-450.0, edge=-630.0, yf=2145.0, ye=2025.0, dir=-1, flat_end=-1373.0),
          "B1": dict(foot=1440.0, edge=1530.0, yf=2025.0, ye=1965.0, dir=1, flat_end=1710.0),
          "B2": dict(foot=1710.0, edge=1800.0, yf=1965.0, ye=1905.0, dir=1, flat_end=1e9)}
BOWL_Y = 2145.0
PLACES = ("foot", "a third", "two thirds", "under the edge")
PARTS = ("A", "B", "C", "D", "E-follow-up", "other")
COL = {"A": (60, 60, 255), "B": (0, 160, 255), "C": (255, 140, 40), "D": (230, 230, 0), "E-follow-up": (255, 0, 255),
       "other": (150, 150, 150)}
ASKED_A = {("foot", "~100"): 6, ("a third", "~100"): 6, ("a third", "~220"): 6, ("two thirds", "~100"): 6,
           ("two thirds", "~220"): 6, ("under the edge", "~100"): 6, ("under the edge", "~220"): 6}


def place_of(u):
    if u < -0.25 or u > 1.05:
        return None
    return "foot" if u < 0.17 else "a third" if u < 0.5 else "two thirds" if u < 0.83 else "under the edge"


def dist_of(p):
    return "~100" if p <= 160 else "~220" if p <= 330 else "far"


def target_of(r, judged):
    if judged is not None:
        return judged["target"]
    s = r["snap"].get(D.O)
    if s is None:
        return None
    x, y, ms = s
    if r["hit_mob"] is not None and any(m[0] == r["hit_mob"] for m in ms):
        return r["hit_mob"]
    cand = []
    for m in ms:
        g = S.rel(m[2], m[3], m[1], x, y, r["f"])
        if -160 <= g["v"] <= 200 and g["d_c"] >= 0:
            cand.append((max(g["d_lo"], 0.0), m[0]))
    return min(cand)[1] if cand else None


# ------------------------------------------------------------------------------------------------ E: passed a mob
class Track:
    def __init__(self):
        from capload import Cap
        cp = Cap(CAP)
        self.T, self.me, self.cam = cp.T, cp.me, cp.cam
        self.mobs = [{m[0]: (m[2], m[3]) for m in ms} for ms in cp.mobs]
        self.jd = np.array(sorted(e["t"] for e in cp.keys if e["key"] == "shift" and e["down"]))

    def passed(self, t, tid, f, T):
        """-> (t of the last frame with the target on our other side, gradient at it) or None (the module's text)."""
        i0, i1 = np.searchsorted(self.T, t - 4.0), np.searchsorted(self.T, t - 0.05)
        last = None
        for i in range(i1 - 1, i0 - 1, -1):
            m = self.mobs[i].get(tid)
            x = self.me[i, 0]
            if m is None or np.isnan(x):
                continue
            if (m[0] - x) * f < -5:
                last = i
                break
        if last is None:
            return None
        tl = float(self.T[last])
        if not np.any((self.jd >= tl - 1.0) & (self.jd <= t)):
            return None
        m = self.mobs[last][tid]
        sl = False
        for px, py in ((m[0], m[1]), (self.me[last, 0], self.me[last, 1])):
            for ddx in (-40.0, 0.0, 40.0):
                _, g, _ = T.under(px + ddx, py)
                sl |= g is not None and abs(g) >= D.SLOPE_G
        return round(tl - t, 2), bool(sl), round(float(m[0]), 1)


# ------------------------------------------------------------------------------------------------ parts
def assign(rows, judged_by_t, trk):
    T = D.terrain(MAP)
    ground = T.chain[int(np.flatnonzero(T.ids == 14)[0])]
    out = []
    for r in rows:
        j = judged_by_t.get(r["t"])
        e = {"t": r["t"], "f": r["f"], "kind": r["kind"], "outcome": r["outcome"], "half": r["part"],
             "judged": j is not None, "part": "other", "place": None, "dist": None, "slope": None, "E": None}
        s = r["snap"].get(D.O)
        tid = target_of(r, j)
        e["target"] = tid
        if s is None:
            e["desc"] = "us not seen"
            out.append(e)
            continue
        x, y, ms = s
        e["us"] = (round(x, 1), round(y, 1))
        fu, gu, ku = T.under(x, y)
        on_ground = ku is not None and T.chain[ku] == ground
        m = next((q for q in ms if q[0] == tid), None)
        if m is None:
            e["desc"] = "no target"
            out.append(e)
            continue
        mx, my = m[2], m[3]
        e["mob"] = (round(mx, 1), round(my, 1), int(m[1]), m[4])
        fm, gm, km = T.under(mx, my)
        cl = G.classify(T, (x, y), (mx, my), r["f"])
        e["cls"], e["dfloor"] = cl["cls"], cl.get("dfloor")
        dc = (mx - x) * r["f"]
        e["d"], e["v"] = round(dc, 1), round(my - y, 1)
        e["desc"] = f"{cl['cls']} d {dc:.0f}"
        pe = trk.passed(r["t"], tid, r["f"], T) if dc > 0 else None
        e["E"] = pe
        part = None
        for nm, sp in SLOPES.items():
            u = (x - sp["foot"]) / (sp["edge"] - sp["foot"])
            pl = place_of(u)
            p = (mx - sp["edge"]) * sp["dir"]
            upper = abs(my - sp["ye"]) <= 6 and p > 0 and (mx - sp["flat_end"]) * sp["dir"] < 0
            if pl and on_ground and r["f"] == sp["dir"] and upper:
                part = "A" if nm.startswith("A") else "B"
                e.update(place=pl, dist=dist_of(p), slope=nm, u=round(u, 2), past=round(p, 1))
                break
        if part is None and pe is not None and pe[1]:
            part = "E-follow-up"
        if part is None:
            for nm in ("A_R", "A_L"):
                sp = SLOPES[nm]
                u = (x - sp["foot"]) / (sp["edge"] - sp["foot"])
                pp = (x - sp["edge"]) * sp["dir"]
                at_edge = (0.83 <= u <= 1.0) or (0 <= pp <= 80)
                if at_edge and on_ground and r["f"] == -sp["dir"] and abs(my - BOWL_Y) <= 6 and dc > 0:
                    part = "C"
                    e.update(slope=nm, u=round(u, 2))
                    break
        if part is None and dc > 0 and cl.get("dfloor") is not None and 4 < cl["dfloor"] <= 64 and 70 <= dc <= 150:
            part = "D"
        e["part"] = part or "other"
        out.append(e)
    return out


def w_new(path, text):
    if path.exists():
        sys.exit(f"{path} exists: not overwritten")
    path.write_text(text, encoding="utf-8")


def report_parts(P):
    L = []
    W = L.append
    W(f"THE PARTS of {CAP}: {len(P)} casts ({sum(e['judged'] for e in P)} judged)")
    W("part          casts judged  outcomes")
    for pt in PARTS:
        es = [e for e in P if e["part"] == pt]
        W(f"  {pt:12s} {len(es):5d} {sum(e['judged'] for e in es):6d}  "
          f"{dict(Counter(str(e['outcome']) for e in es))}  kinds {dict(Counter(e['kind'] for e in es))}  "
          f"halves fit/grade {sum(e['half'] == 'fit' for e in es)}/{sum(e['half'] == 'grade' for e in es)}")
    W("")
    W("PART A: place x the mob past the edge x kind - casts (judged) [asked]; the left slope (A_L) counts as A_R")
    W(f"  {'place':15s} {'past':5s} {'ground':>12s} {'jump':>12s} {'chord':>7s}  asked")
    A = [e for e in P if e["part"] == "A"]
    for pl in PLACES:
        for ds in ("~100", "~220", "far"):
            es = [e for e in A if e["place"] == pl and e["dist"] == ds]
            ask = ASKED_A.get((pl, ds), 0)
            if not es and not ask:
                continue
            cell = {}
            for k in ("ground", "jump", "chord"):
                q = [e for e in es if e["kind"] == k]
                cell[k] = f"{len(q)} ({sum(e['judged'] for e in q)})"
            W(f"  {pl:15s} {ds:5s} {cell['ground']:>12s} {cell['jump']:>12s} {cell['chord']:>7s}  "
              f"{ask} + {ask}" if ask else f"  {pl:15s} {ds:5s} {cell['ground']:>12s} {cell['jump']:>12s} "
                                             f"{cell['chord']:>7s}  -")
    W(f"  A total {len(A)} of 84 asked; by slope {dict(Counter(e['slope'] for e in A))}; "
      f"halves fit {sum(e['half'] == 'fit' for e in A)} / grade {sum(e['half'] == 'grade' for e in A)}; judged fit "
      f"{sum(e['judged'] and e['half'] == 'fit' for e in A)} / grade {sum(e['judged'] and e['half'] == 'grade' for e in A)}")
    W("")
    B = [e for e in P if e["part"] == "B"]
    W(f"PART B: {len(B)} of 32 asked; by place x past x kind: "
      f"{dict(Counter((e['slope'], e['place'], e['dist'], e['kind']) for e in B))}")
    C = [e for e in P if e["part"] == "C"]
    W(f"PART C: {len(C)} of 20 asked; d (asked 150-320): {sorted(e['d'] for e in C)}")
    Dd = [e for e in P if e["part"] == "D"]
    W(f"PART D: {len(Dd)} of 20 asked; (d, dfloor): {[(e['d'], round(e['dfloor'])) for e in Dd]}")
    E = [e for e in P if e["E"] is not None]
    W(f"E FLAG (passed the target with a jump in the last 4 s, then shot at it): {len(E)} casts, near a slope "
      f"{sum(e['E'][1] for e in E)}; parts {dict(Counter(e['part'] for e in E))}")
    for e in E:
        W(f"    {e['t']:7.2f} {e['part']:11s} {e['kind']:6s} {str(e['outcome']):8s} us {e.get('us')} tg {e.get('mob')} "
          f"passed {e['E'][0]} s before, near a slope {e['E'][1]}, the mob then at x {e['E'][2]}")
    W("")
    W("NEAR MISSES OF THE PARTS (other casts by class and d):")
    oth = [e for e in P if e["part"] == "other"]
    for k, n in sorted(Counter(e.get("cls", e["desc"]) for e in oth).items(), key=lambda z: -z[1]):
        ds = sorted(e["d"] for e in oth if e.get("cls") == k and "d" in e)
        W(f"  {k:15s} {n:3d}  d {ds}")
    W("")
    W("EVERY CAST: t, part, place / past, kind, outcome, judged, half, us (x, y), target (id, x, y, state), d, v, "
      "dfloor, class, E")
    for e in P:
        mob = e.get("mob")
        W(f"  {e['t']:7.2f} {e['part']:11s} {str(e['place'] or ''):14s} {str(e['dist'] or ''):5s} {e['kind']:6s} "
          f"{str(e['outcome']):8s} {'J' if e['judged'] else '-'} {e['half']:5s} us {e.get('us')} tg {e['target']} "
          f"{mob} d {e.get('d')} v {e.get('v')} df {None if e.get('dfloor') is None else round(e['dfloor'])} "
          f"{e.get('cls', e['desc'])} E {e['E']}")
    return L


# ------------------------------------------------------------------------------------------------ pictures
def overview(P, path):
    T = D.terrain(MAP)
    sx, sy = 0.7, 1.4
    panels = []
    for x0, x1, y0, y1 in ((-1100.0, 1000.0, 1960.0, 2170.0), (1000.0, 2450.0, 1850.0, 2060.0)):
        Wd, Ht = int((x1 - x0) * sx), int((y1 - y0) * sy) + 40

        def Pt(x, y):
            return int((x - x0) * sx), int((y - y0) * sy) + 30
        im = np.full((Ht, Wd, 3), 28, np.uint8)
        for k in range(len(T.S)):
            a, b, c, d = T.S[k]
            if max(a, c) < x0 or min(a, c) > x1 or max(b, d) < y0 or min(b, d) > y1:
                continue
            cv2.line(im, Pt(a, b), Pt(c, d), (200, 200, 200) if not T.vert[k] else (90, 90, 90), 2)
        for gx in range(int(x0 // 100 * 100), int(x1), 100):
            cv2.putText(im, str(gx), Pt(gx, y1 - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (110, 110, 110), 1)
        for e in P:
            if "us" not in e or not (x0 <= e["us"][0] <= x1):
                continue
            col = COL[e["part"]]
            pu = Pt(*e["us"])
            if e.get("mob"):
                cv2.line(im, pu, Pt(e["mob"][0], e["mob"][1] - 25), col, 1)
                cv2.circle(im, Pt(e["mob"][0], e["mob"][1] - 25), 2, col, -1)
            oc = e["outcome"]
            if oc == "hit":
                cv2.circle(im, pu, 4, col, -1)
            elif oc == "over":
                cv2.line(im, (pu[0] - 5, pu[1] - 5), (pu[0] + 5, pu[1] + 5), col, 2)
                cv2.line(im, (pu[0] - 5, pu[1] + 5), (pu[0] + 5, pu[1] - 5), col, 2)
            elif oc == "hit-trk":
                cv2.rectangle(im, (pu[0] - 4, pu[1] - 4), (pu[0] + 4, pu[1] + 4), col, -1)
            else:
                cv2.circle(im, pu, 4, col, 1)
        xo = 6
        for pt in PARTS:
            cv2.putText(im, f"{pt} {sum(e['part'] == pt for e in P)}", (xo, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45,
                        COL[pt], 1)
            xo += 120
        cv2.putText(im, "dot = hit, X = over, square = hit-trk, ring = unclear / no MP step; line to the target's body "
                    "(feet - 25); y x2", (xo, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (220, 220, 220), 1)
        panels.append(im)
    Wm = max(p.shape[1] for p in panels)
    panels = [np.pad(p, ((0, 4), (0, Wm - p.shape[1]), (0, 0))) for p in panels]
    if path.exists():
        sys.exit(f"{path} exists")
    cv2.imwrite(str(path), np.vstack(panels))


def sheets(P, trk):
    import frames as fr
    c = fr.clip(CAP, tool="damage_d5_parts.py")
    rows = c.frames()
    FT = np.array([r[2] for r in rows])
    TW, TH = 400, 250
    paths = []
    for pt in PARTS:
        es = [e for e in P if e["part"] == pt and "us" in e]
        if not es:
            continue
        ncol = 4
        nrow = (len(es) + ncol - 1) // ncol
        sheet = np.full((nrow * TH, ncol * TW, 3), 20, np.uint8)
        for k, e in enumerate(es):
            tt = e["t"] + D.O
            fi = int(np.clip(np.searchsorted(FT, tt), 0, len(rows) - 1))
            img = c.read(rows[fi][1])
            i = int(np.clip(np.searchsorted(trk.T, tt), 0, len(trk.T) - 1))
            cam = trk.cam[i]
            tile = np.full((TH, TW, 3), 40, np.uint8)
            if img is not None and not np.isnan(cam[0]):
                ux, uy = e["us"][0] - cam[0], e["us"][1] - cam[1]
                pts = [(ux, uy)]
                if e.get("mob"):
                    pts.append((e["mob"][0] - cam[0], e["mob"][1] - cam[1]))
                xa = int(max(0, min(p[0] for p in pts) - 70))
                xb = int(min(img.shape[1], max(p[0] for p in pts) + 70))
                ya = int(max(0, min(p[1] for p in pts) - 130))
                yb = int(min(img.shape[0], max(p[1] for p in pts) + 30))
                im2 = img.copy()
                cv2.drawMarker(im2, (int(ux), int(uy)), (255, 255, 0), cv2.MARKER_CROSS, 14, 2)
                if len(pts) > 1:
                    cv2.drawMarker(im2, (int(pts[1][0]), int(pts[1][1])), (255, 0, 255), cv2.MARKER_CROSS, 14, 2)
                if xb > xa and yb > ya:
                    crop = im2[ya:yb, xa:xb]
                    sc = min((TW - 4) / crop.shape[1], (TH - 34) / crop.shape[0])
                    crop = cv2.resize(crop, (max(1, int(crop.shape[1] * sc)), max(1, int(crop.shape[0] * sc))))
                    tile[32:32 + crop.shape[0], 2:2 + crop.shape[1]] = crop
            lab = f"{e['t']:.2f} {pt} {e['kind']} {e['outcome']}{' J' if e['judged'] else ''}"
            lab2 = (f"{e.get('place') or ''} {e.get('dist') or ''} d {e.get('d')} v {e.get('v')} "
                    f"{e.get('cls', '')}{' E' if e['E'] else ''}")
            cv2.putText(tile, lab, (4, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.42, COL[pt], 1)
            cv2.putText(tile, lab2, (4, 27), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (220, 220, 220), 1)
            r_, c_ = divmod(k, ncol)
            sheet[r_ * TH:(r_ + 1) * TH, c_ * TW:(c_ + 1) * TW] = tile
        p = OUT / f"sheet_{pt.replace('-', '_')}.png"
        if p.exists():
            sys.exit(f"{p} exists")
        cv2.imwrite(str(p), sheet)
        paths.append(p)
    return paths


# ------------------------------------------------------------------------------------------------ the lip rule
def lip_fn(theta):
    return G.v_pen("pen_hm", theta, True)


def lip_rows(cs, theta, W, name):
    band, lip = G.v_band(), lip_fn(theta)
    sc_b, sc_l = G.score(cs, band), G.score(cs, lip)
    up_o = [c for c in cs if c["outcome"] == "over" and c["cls"] == "slope up"]
    hits = [c for c in cs if c["outcome"] != "over"]
    lost = [c for c in hits if G.verdict(c, band) and not G.verdict(c, lip)]
    lost_up = [c for c in lost if c["cls"] == "slope up"]
    W(f"  {name:26s} n {len(cs):3d} | band {G.fmt(sc_b)} | +lip {G.fmt(sc_l)} | (i) slope-up overs {len(up_o)}: band "
      f"{sum(G.verdict(c, band) for c in up_o)}, band+lip {sum(G.verdict(c, lip) for c in up_o)} | (ii) hits lost "
      f"{len(lost)} of {len(hits)} (slope-up hits: {len(lost_up)} of {sum(c['cls'] == 'slope up' for c in hits)})")
    return up_o, lost


def lip(cs, partmap):
    L = []
    W = L.append
    for c in cs:
        c["p5"] = partmap.get(c["t"], {}).get("part", "?")
    A_fit = [c for c in cs if c["p5"] == "A" and c["part"] == "fit" and c["outcome"] != "hit-trk"]
    all_fit = [c for c in cs if c["part"] == "fit" and c["outcome"] != "hit-trk"]
    W(f"THE LIP RULE (band+pen_hm_above > theta). Judged casts {len(cs)}; part A {sum(c['p5'] == 'A' for c in cs)} "
      f"(fit half {len(A_fit)}: hits {sum(c['outcome'] != 'over' for c in A_fit)}, overs "
      f"{sum(c['outcome'] == 'over' for c in A_fit)}); the whole capture's fit half {len(all_fit)}")
    res = {}
    for nm, sub in (("part A fit half", A_fit), ("whole capture fit half", all_fit)):
        W(f"FIT on {nm} ({len(sub)} casts): balanced score by theta")
        for step in (5, 1):
            sc = [(th, G.bal(G.score(sub, lip_fn(th))), G.score(sub, lip_fn(th))) for th in range(-30, 41, step)]
            best = max(sc, key=lambda z: (z[1], -z[0]))
            top = max(z[1] for z in sc)
            plateau = [z[0] for z in sc if z[1] >= top - 1e-9]
            W(f"  by {step}: best theta {best[0]} (score {best[1]:.4f}); plateau (= the best) theta "
              f"{min(plateau)}..{max(plateau)} ({len(plateau)} values)")
            if step == 5:
                W("    " + ", ".join(f"{th}:{b:.3f}" for th, b, _ in sc))
            else:
                # print only where the score changes
                last, seg = None, []
                for th, b, s in sc:
                    if last is None or abs(b - last) > 1e-9:
                        seg.append(f"{th}:{b:.3f} {G.fmt(s).strip()}")
                    last = b
                W("    changes at: " + " | ".join(seg))
            res[(nm, step)] = (best[0], min(plateau), max(plateau))
    th_fit, lo, hi = res[("part A fit half", 1)]
    mid = int(round((lo + hi) / 2))
    W("")
    W(f"REFITTED theta (part A fit half, by 1; the first of the plateau, as fit_grid) = {th_fit}; the plateau's middle "
      f"{mid}; compared with -15 (slope/v3/fit.json) and -5")
    sets = (("part A grade half", [c for c in cs if c["p5"] == "A" and c["part"] == "grade"]),
            ("part A fit half (in-sample)", [c for c in cs if c["p5"] == "A" and c["part"] == "fit"]),
            ("part B", [c for c in cs if c["p5"] == "B"]),
            ("parts C, D, E-f, other", [c for c in cs if c["p5"] not in ("A", "B")]),
            ("everything but A fit", [c for c in cs if not (c["p5"] == "A" and c["part"] == "fit")]),
            ("whole capture", cs))
    detail = {}
    for th in sorted({th_fit, mid, -15, -5}):
        W(f"theta {th}:")
        for nm, sub in sets:
            up_o, lost = lip_rows(sub, th, W, nm)
            if nm == "whole capture":
                detail[th] = (up_o, lost)
    W("")
    W("EACH SLOPE-UP OVER AND EACH LOST HIT (whole capture), one a line: t, part, kind, place / past, outcome, d (centre),"
      " v (the mob's feet - ours), dfloor, pen_hm, verdicts band / +lip at each theta")
    ths = sorted({th_fit, mid, -15, -5})
    seen = set()
    band = G.v_band()
    for th in ths:
        for c in detail[th][0] + detail[th][1]:
            seen.add(c["t"])
    for c in sorted([c for c in cs if c["t"] in seen], key=lambda c: c["t"]):
        g = c["tg"]
        pm = partmap.get(c["t"], {})
        vs = " ".join(f"{th}:{'R' if G.verdict(c, lip_fn(th)) else 'W'}" for th in ths)
        W(f"  {c['t']:7.2f} {c['p5']:11s} {c['kind']:6s} {str(pm.get('place') or ''):14s} {str(pm.get('dist') or ''):5s}"
          f" {c['outcome']:7s} {c['cls']:11s} {c['part']:5s} d {g['d_c']:6.1f} v {g['v']:+6.1f} dfloor "
          f"{g.get('dfloor', 0):+6.1f} pen_hm {g['pen_hm']:+6.1f} | band {'R' if G.verdict(c, band) else 'W'} +lip {vs}")
    W("")
    W("PART A's judged casts, one a line (pen_hm and verdicts) - the fit's whole material:")
    for c in sorted([c for c in cs if c["p5"] == "A"], key=lambda c: c["t"]):
        g = c["tg"]
        pm = partmap[c["t"]]
        W(f"  {c['t']:7.2f} {c['part']:5s} {c['kind']:6s} {pm['place']:14s} {pm['dist']:5s} {c['outcome']:7s} "
          f"{c['cls']:11s} d {g['d_c']:6.1f} v {g['v']:+6.1f} dfloor {g.get('dfloor', 0):+6.1f} pen_hm "
          f"{g['pen_hm']:+6.1f} band {'R' if G.verdict(c, band) else 'W'}")
    return L, {"theta_fit": th_fit, "theta_mid": mid, "fits": {f"{k[0]} by {k[1]}": v for k, v in res.items()}}


# ------------------------------------------------------------------------------------------------ B, C, D
def edge_gap(g, p=G.MEOW):
    a, b = max(g["d_lo"], p["x0"]), min(g["d_hi"], g["R"])
    if b < a:
        return "out of d span", None
    mtop, mbot = g["v"] + g["top"], g["v"]
    under, over = [], []
    for x in np.linspace(a, b, 7):
        top = -p["c"] - p["h0"] - p["ku"] * (x - p["x0"])
        bot = -p["c"] + p["h0"] + p["kd"] * (x - p["x0"])
        under.append(mtop - bot)
        over.append(top - mbot)
    if min(under) > 0:
        return "under", round(min(under), 1)
    if min(over) > 0:
        return "over the top", round(min(over), 1)
    return "inside?", None


def bcd(cs, P):
    pm = {e["t"]: e for e in P}
    L = []
    W = L.append
    band = G.v_band()
    W("THE BAND (meowdb's, at the key-down + 0.017 s) ON EACH PART: hits right / hits, overs explained / overs; the "
      "band's missed hits with their place against its edges. hit-trk counted as hits (marked).")
    for pt in PARTS:
        sub = [c for c in cs if pm[c["t"]]["part"] == pt]
        sc = G.score(sub, band)
        W(f"  {pt:12s} judged {len(sub):3d} | {G.fmt(sc)} | hit-trk {sum(c['outcome'] == 'hit-trk' for c in sub)} | "
          f"by class {dict(Counter((c['cls'], c['outcome']) for c in sub))}")
        for c in sub:
            ok = G.verdict(c, band)
            if ok:
                continue
            g = c["tg"]
            if c["outcome"] == "over":
                ins = [x["id"] for x in c["mobs"] if band(c, x)]
                W(f"      over not explained {c['t']:7.2f} {c['kind']:6s} {c['cls']:11s} d {g['d_c']:6.1f} v "
                  f"{g['v']:+6.1f}; live mobs inside the band: {ins} (target {c['target']})")
            else:
                where, px = edge_gap(g)
                W(f"      hit missed {c['t']:7.2f} {c['kind']:6s} {c['cls']:11s} {c['outcome']:7s} d {g['d_c']:6.1f} "
                  f"v {g['v']:+6.1f} top {g['top']:.0f}: {where} {'' if px is None else f'{px} px'}")
    W("")
    W("THE SAME BY CLASS over the whole capture (measurement 7's rows: 'down a slope', the lower edge):")
    for cl in sorted(set(c["cls"] for c in cs)):
        sub = [c for c in cs if c["cls"] == cl]
        W(f"  {cl:14s} {G.fmt(G.score(sub, band))}")
    misses = [(c, edge_gap(c["tg"])) for c in cs if c["outcome"] != "over" and not G.verdict(c, band)]
    und = sorted(m[1][1] for m in misses if m[1][0] == "under")
    W(f"  hits missed by the band: {len(misses)}; under its lower edge {len(und)}: px {und}; others "
      f"{Counter(m[1][0] for m in misses if m[1][0] != 'under')}")
    return L


def main():
    if len(sys.argv) < 2 or sys.argv[1] != "all":
        sys.exit(__doc__)
    OUT.mkdir(parents=True, exist_ok=True)
    rows = pickle.load(open(CASTS, "rb"))
    cs, left = G.prep(rows)
    print(f"{len(rows)} casts, {len(cs)} judged, left {dict(left)}", flush=True)
    jb = {c["t"]: c for c in cs}
    trk = Track()
    P = assign(rows, jb, trk)
    L = report_parts(P)
    L.insert(1, f"judged {len(cs)}; left out by prep: {dict(left)}")
    w_new(OUT / "parts.txt", "\n".join(L))
    w_new(OUT / "parts.json", json.dumps(P, indent=0, default=str))
    print("\n".join(L[:60]), flush=True)
    Ll, fitres = lip(cs, {e["t"]: e for e in P})
    w_new(OUT / "lip.txt", "\n".join(Ll))
    w_new(OUT / "lip.json", json.dumps(fitres, indent=1, default=str))
    print("\n".join(Ll), flush=True)
    Lb = bcd(cs, P)
    w_new(OUT / "bcd.txt", "\n".join(Lb))
    print("\n".join(Lb), flush=True)
    overview(P, OUT / "overview.png")
    for p in sheets(P, trk):
        print(p)


if __name__ == "__main__":
    main()
