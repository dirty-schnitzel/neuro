"""PLAN-damage, the throw on slopes: THE GRADE of damage_slope.py's casts (`damage_slope.py grade --label NAME`; the
definitions of the casts, the outcome, the terrain and the lines are in damage_slope.py's docstring).

A cast is JUDGED when its outcome is hit / over / hit-trk and our feet and the (hit) mob are seen at the band's moment.
Left out: no MP step, unclear, dying (the over's target dying at the moment, or the brain's target dying at the key).

THE VARIANTS (a mob's body box against a shape; right = a hit's mob inside / an over with NO live mob inside):
  band            meowdb's band at the key-down + 0.017 s (x0 65, centre 28 up, half 12.25 + (d - 65) / 4, to R)
  band@o          the same with our x, our feet and the mobs at the key-down + o (o = 0, 0.05, 0.125)
  band y@.125     x and the mobs at + 0.017, our feet's y at + 0.125 (a slope: the y of our feet at the release)
  band arrive     each mob where the tracker sees it when the star arrives (key + 0.455 s + 1.36 ms a px of its dx)
  band+T:<rule>:<line>   the band AND no blocking crossing on the line (lines: hand / feet / top - see damage_slope):
                  any = any foothold or wall; oneway = a crossing from above (downward) or a wall (meowdb's words);
                  up = a crossing from below or a wall; upown = a crossing from below of the GROUND's chain (ours or
                  the mob's floor's chain) or a wall; wall = walls only
  band+T:<rule>:all   blocked only when all three lines are blocked by the rule (some line to the body is clear)
  deep ku/kd      the band's top edge widening ku and its bottom edge kd px per px forward (meowdb 0.25 / 0.25),
                  fitted on the FIT part (balanced: hits-right share + overs-explained share)
  tilt a          the band's centre line tilted with the ground under our feet: + a x gf x d (gf = the gradient in
                  the facing frame, y down), a fitted from -1..1
FIT / GRADE parts: damage_slope.py's (alternate 30-s blocks; the pairs keep 2b-0's split).
GROUPS: the source family (user captures, bot runs, pairs) x the terrain class at the band's moment for the cast's
  mob (flat / slope up / slope down / slope level / platform up / platform down; up = the mob's floor higher).
OUTPUTS (OUT/NAME/): table.tsv (a cast a row), grade.txt, fit.json (the fitted parameters; --fit-from reads another
  label's), map_dxdy.png (hits and overs by d and v at the band's moment, three panels), disputed.json.
"""
import json
import pickle
import sys
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import damage_slope as D  # noqa: E402
import star_lib as S  # noqa: E402

LIVE = D.LIVE
MEOW = dict(x0=65.0, c=28.0, h0=12.25, ku=0.25, kd=0.25, alpha=0.0)
LINES = ("hand", "feet", "top")
RULES = {"any": lambda c: c.get("up", 0) + c.get("down", 0) + c.get("wall", 0) > 0,
         "oneway": lambda c: c.get("down", 0) + c.get("wall", 0) > 0,
         "up": lambda c: c.get("up", 0) + c.get("wall", 0) > 0,
         "upown": lambda c: c.get("up_own", 0) + c.get("wall", 0) > 0,
         "wall": lambda c: c.get("wall", 0) > 0}


def inside(g, p, gf=0.0):
    """g: S.rel dict + R; p: band params -> the body box overlaps the band (sampled along its clipped span)."""
    E = g["R"]
    a, b = max(g["d_lo"], p["x0"]), min(g["d_hi"], E)
    if b < a:
        return False
    mtop, mbot = g["v"] + g["top"], g["v"]
    for x in np.linspace(a, b, 7):
        cen = -p["c"] + p["alpha"] * gf * x
        top = cen - p["h0"] - p["ku"] * (x - p["x0"])
        bot = cen + p["h0"] + p["kd"] * (x - p["x0"])
        if mbot >= top and mtop <= bot:
            return True
    return False


def chain_surface(T, chain):
    """-> f(x) = the chain's surface y at x (the lowest non-vertical foothold of it spanning x: the ground), or None."""
    sel = (~T.vert) & (T.chain == chain)
    Sx = T.S[sel]
    gr = T.grad[sel]
    lo, hi = np.minimum(Sx[:, 0], Sx[:, 2]), np.maximum(Sx[:, 0], Sx[:, 2])

    def f(x):
        ok = (lo <= x) & (x <= hi)
        if not ok.any():
            return None
        return float((Sx[ok, 1] + (x - Sx[ok, 0]) * gr[ok]).max())
    return f


def pen(f, A, B):
    """How deep the segment A -> B runs under the surface f (px, + = under it somewhere; sampled every 2 px)."""
    (ax, ay), (bx, by) = A, B
    n = max(2, int(abs(bx - ax) / 2))
    best = -1e9
    for k in range(1, n):
        x = ax + (bx - ax) * k / n
        s = f(x)
        if s is not None:
            best = max(best, ay + (by - ay) * k / n - s)
    return best


def classify(T, us, mob, f):
    """-> dict(cls, floor_us, floor_mob, g_us, g_mob (facing frame), chains)."""
    fu, gu, ku = T.under(us[0], us[1])
    fm, gm, km = T.under(mob[0], mob[1])
    out = {"floor_us": fu, "floor_mob": fm, "g_us": None if gu is None else gu * f,
           "g_mob": None if gm is None else gm * f, "own": set()}
    if fu is None or fm is None:
        out["cls"] = "?"
        return out
    cu, cm = T.chain[ku], T.chain[km]
    out["own"] = {cu, cm}
    df = fm - fu
    if cu != cm:
        out["cls"] = "platform " + ("up" if df < -4 else "down" if df > 4 else "level")
    elif abs(gu) < D.SLOPE_G and abs(gm) < D.SLOPE_G and abs(df) <= 4 and not T.slope_between(us[0], mob[0], cu):
        out["cls"] = "flat"
    else:
        out["cls"] = "slope " + ("up" if df < -4 else "down" if df > 4 else "level")
    out["dfloor"] = df
    return out


def prep(rows):
    """-> [cast dict] judged, each with 'mobs': [mob dict with geometry per variant input]."""
    out, left = [], Counter()
    for r in rows:
        oc = r["outcome"]
        if oc not in ("hit", "over", "hit-trk"):
            left[str(oc)] += 1
            continue
        s = r["snap"].get(D.O)
        if s is None:
            left["us not seen"] += 1
            continue
        x, y, ms = s
        f = r["f"]
        live = [m for m in ms if m[4] in LIVE]
        if oc != "over":
            tid = r["hit_mob"]
            if not any(m[0] == tid for m in live):
                left["hit mob not live at the moment"] += 1
                continue
        else:
            if r.get("dying0"):
                left["dying (brain's target)"] += 1
                continue
            tid = r.get("target0") if any(m[0] == r.get("target0") for m in live) else None
            if tid is None:
                cand = []
                for m in ms:
                    g = S.rel(m[2], m[3], m[1], x, y, f)
                    if -160 <= g["v"] <= 200 and g["d_c"] >= 0:
                        cand.append((max(g["d_lo"], 0.0), m))
                if cand:
                    m = min(cand, key=lambda z: z[0])[1]
                    if m[4] == "dying":
                        left["dying (nearest in front)"] += 1
                        continue
                    tid = m[0]
                else:
                    near = [m for m in live]
                    if near:
                        tid = min(near, key=lambda m: abs(m[2] - x))[0]
        T = D.terrain(r["map"])
        c = {k: r[k] for k in ("src", "cap", "map", "t", "f", "R", "kind", "outcome", "part")}
        c["target"] = tid
        c["us"] = (x, y)
        fu, gu, _ = T.under(x, y)
        c["place"] = "?" if fu is None else ("air" if fu - y > 4 else "stand")
        c["g_us_f"] = None if gu is None else gu * f
        y125 = r["snap"].get(0.125)
        c["y125"] = y125[1] if y125 else None
        c["snaps"] = {o: r["snap"].get(o) for o in D.MOM}
        _, _, ku_ = T.under(x, y)
        surf = chain_surface(T, T.chain[ku_]) if ku_ is not None else (lambda _x: None)
        mobs = []
        for m in live:
            g = S.rel(m[2], m[3], m[1], x, y, f)
            g["R"], g["id"], g["kind"] = r["R"], m[0], m[1]
            mid = (m[2], m[3] + g["top"] / 2)
            g["cross"] = {}
            cl = classify(T, (x, y), (m[2], m[3]), f)
            own = cl.pop("own")
            g.update(cl)
            g["cross"]["hand"] = T.cross((x, y - 28.0), mid, own)
            g["cross"]["feet"] = T.cross((x, y - 2.0), (m[2], m[3] - 2.0), own)
            g["cross"]["top"] = T.cross((x, y - 28.0), (m[2], m[3] + g["top"] + 2.0), own)
            g["pen_ff"] = pen(surf, (x, y - 2.0), (m[2], m[3] - 2.0))
            g["pen_hm"] = pen(surf, (x, y - 28.0), mid)
            if c["y125"] is not None:
                g["rel_y125"] = S.rel(m[2], m[3], m[1], x, c["y125"], f)
                g["rel_y125"]["R"] = r["R"]
            a = r["arrive"].get(m[0])
            if a:
                g["rel_arr"] = S.rel(a[0], a[1], m[1], x, y, f)
                g["rel_arr"]["R"] = r["R"]
            mobs.append(g)
        c["mobs"] = mobs
        tg = next((g for g in mobs if g["id"] == tid), None)
        c["tg"] = tg
        c["cls"] = tg["cls"] if tg else "?"
        c["fam"] = {"user": "user", "bot": "bot", "pairs": "pairs"}[r["src"]]
        out.append(c)
    return out, left


# ---------------------------------------------------------------------------------------------- verdicts
def verdict(c, fn):
    """fn(cast, mob) -> inside. -> right?"""
    ins = [g["id"] for g in c["mobs"] if fn(c, g)]
    if c["outcome"] == "over":
        return not ins
    return c["target"] in ins


def v_band(p=MEOW):
    return lambda c, g: inside(g, p, c["g_us_f"] or 0.0)


def v_moment(o):
    def fn(c, g):
        s = c["snaps"].get(o)
        if s is None:
            return False
        m = next((m for m in s[2] if m[0] == g["id"] and m[4] in LIVE), None)
        if m is None:
            return False
        q = S.rel(m[2], m[3], m[1], s[0], s[1], c["f"])
        q["R"] = g["R"]
        return inside(q, MEOW)
    return fn


def v_y125(c, g):
    q = g.get("rel_y125")
    return inside(q if q else g, MEOW)


def v_arrive(c, g):
    q = g.get("rel_arr")
    return inside(q if q else g, MEOW)


def v_terr(rule, line):
    R_ = RULES[rule]

    def fn(c, g):
        if not inside(g, MEOW):
            return False
        if line == "all":
            return not all(R_(g["cross"][ln]) for ln in LINES)
        return not R_(g["cross"][line])
    return fn


def v_pen(which, theta, above_only):
    """The band AND NOT (the line `which` (pen_ff: feet -> feet; pen_hm: hand -> body middle) runs more than theta px
    under the ground of our floor's chain [and the mob's floor is higher than ours by > 4 px, when above_only])."""
    def fn(c, g):
        if not inside(g, MEOW):
            return False
        hidden = g[which] > theta
        if above_only:
            hidden &= g.get("dfloor") is not None and g["dfloor"] < -4
        return not hidden
    return fn


def score(cs, fn):
    h = [verdict(c, fn) for c in cs if c["outcome"] != "over"]
    o = [verdict(c, fn) for c in cs if c["outcome"] == "over"]
    return sum(h), len(h), sum(o), len(o)


def bal(sc):
    th, nh, to, no = sc
    return (th / nh if nh else 0) + (to / no if no else 0)


def fit_grid(cs, maker, grid):
    best = None
    for p in grid:
        sc = score(cs, maker(p))
        b = bal(sc)
        if best is None or b > best[0] + 1e-9:
            best = (b, p, sc)
    return best


GROUPS = ("flat", "slope up", "slope down", "slope level", "platform up", "platform down", "platform level", "?")


def fmt(sc):
    th, nh, to, no = sc
    return f"{th:4d}/{nh:<4d} {to:3d}/{no:<3d}"


def cmd_grade(a):
    d = D.OUT / a.label
    rows = pickle.load(open(d / "casts.pkl", "rb"))

    def nm(base):
        if not a.tag:
            return base
        st, ext = base.rsplit(".", 1)
        return f"{st}_{a.tag}.{ext}"
    if (d / nm("grade.txt")).exists():
        sys.exit(f"{d / nm('grade.txt')} exists: not overwritten (give --tag)")
    cs, left = prep(rows)
    L_ = []
    W = L_.append
    W(f"damage_slope grade --label {a.label}: {len(cs)} casts judged; left out {dict(left)}")
    W(f"judged by family x class x outcome: "
      f"{dict(sorted(Counter((c['fam'], c['cls'], c['outcome']) for c in cs).items()))}")
    W("")
    # ------------------------------------------------------------------ the fits (on the FIT part)
    fitp = None
    if a.fit_from:
        fitp = json.loads((D.OUT / a.fit_from if a.fit_from.endswith(".json") else D.OUT / a.fit_from / "fit.json").read_text(encoding="utf-8"))
    else:
        fit_cs = [c for c in cs if c["part"] == "fit" and c["outcome"] != "hit-trk"]
        grid = [dict(MEOW, ku=ku, kd=kd) for ku in np.arange(0.15, 0.50, 0.05) for kd in np.arange(0.15, 0.60, 0.05)]
        bd = fit_grid(fit_cs, v_band, grid)
        grid_t = [dict(MEOW, alpha=al) for al in np.arange(-1.0, 1.01, 0.25)]
        bt = fit_grid(fit_cs, v_band, grid_t)
        # the same two fitted on the slope casts of the fit part alone (is the slope's best another band?)
        sl = [c for c in fit_cs if c["cls"].startswith("slope")]
        bds = fit_grid(sl, v_band, grid) if sl else None
        bts = fit_grid(sl, v_band, grid_t) if sl else None
        pens = {}
        for which, ab in (("pen_ff", True), ("pen_ff", False), ("pen_hm", True), ("pen_hm", False)):
            res = [(bal(score(fit_cs, v_pen(which, th, ab))), th) for th in range(-30, 45, 5)]
            best = max(res)
            pens[f"{which}{'_above' if ab else ''}"] = {"theta": best[1], "all": [(th, round(b, 4)) for b, th in res]}
        fitp_pen = pens
        fitp = {"deep": {k: round(float(v), 3) for k, v in bd[1].items()},
                "tilt": {k: round(float(v), 3) for k, v in bt[1].items()},
                "deep_slope": None if not bds else {k: round(float(v), 3) for k, v in bds[1].items()},
                "tilt_slope": None if not bts else {k: round(float(v), 3) for k, v in bts[1].items()},
                "fit_n": len(fit_cs), "fit_slope_n": len(sl), "pen": fitp_pen}
        (d / nm("fit.json")).write_text(json.dumps(fitp, indent=1), encoding="utf-8")
        for k, v in fitp_pen.items():
            W(f"FIT pen {k}: best theta {v['theta']}; balanced score by theta {v['all']}")
        # the grid's plateau: every (ku, kd) within 2 casts' worth of the best balanced score
        W(f"FIT (fit part, {len(fit_cs)} casts, hit-trk out; balanced score): deep best {fitp['deep']} "
          f"score {bd[0]:.3f} {fmt(bd[2])}; tilt best a {fitp['tilt']['alpha']} {fmt(bt[2])}")
        if sl:
            W(f"   on the fit part's slope casts alone ({len(sl)}): deep {fitp['deep_slope']['ku']}/"
              f"{fitp['deep_slope']['kd']} {fmt(bds[2])}; tilt a {fitp['tilt_slope']['alpha']} {fmt(bts[2])}")
        tops = sorted(((bal(score(fit_cs, v_band(p))), p['ku'], p['kd']) for p in grid), reverse=True)[:8]
        W("   deep's eight best on the fit part: " + ", ".join(f"{ku:.2f}/{kd:.2f}:{b:.3f}" for b, ku, kd in tops))
        if sl:
            tops = sorted(((bal(score(sl, v_band(p))), p['ku'], p['kd']) for p in grid), reverse=True)[:8]
            W("   ... on its slope casts: " + ", ".join(f"{ku:.2f}/{kd:.2f}:{b:.3f}" for b, ku, kd in tops))
    W("")
    variants = {"band": v_band(), "band@0": v_moment(0.0), "band@.05": v_moment(0.05), "band@.125": v_moment(0.125),
                "band y@.125": v_y125, "band arrive": v_arrive}
    for rule in RULES:
        for line in LINES + ("all",):
            variants[f"band+T:{rule}:{line}"] = v_terr(rule, line)
    variants[f"deep {fitp['deep']['ku']}/{fitp['deep']['kd']}"] = v_band(fitp["deep"])
    variants[f"tilt a {fitp['tilt']['alpha']}"] = v_band(fitp["tilt"])
    for k, v in (fitp.get("pen") or {}).items():
        which, ab = ("pen_ff" if k.startswith("pen_ff") else "pen_hm"), k.endswith("_above")
        variants[f"band+{k} >{v['theta']}"] = v_pen(which, v["theta"], ab)
    if fitp.get("deep_slope"):
        variants[f"deep(slope-fit) {fitp['deep_slope']['ku']}/{fitp['deep_slope']['kd']}"] = v_band(fitp["deep_slope"])
        variants[f"tilt(slope-fit) a {fitp['tilt_slope']['alpha']}"] = v_band(fitp["tilt_slope"])
    W("VARIANTS: cells = hits right / hits  overs explained / overs; GRADE part (FIT part in the second table); "
      "hit-trk casts apart at the end")
    W("")
    fams = ("user", "bot", "pairs")
    cols = [("all", lambda c: True)] + [(f"{fm}:{g}", (lambda fm, g: lambda c: c["fam"] == fm and c["cls"] == g)(fm, g))
                                        for fm in fams for g in GROUPS]
    for part in ("grade", "fit", "both"):
        sub = [c for c in cs if (part == "both" or c["part"] == part) and c["outcome"] != "hit-trk"]
        cols_n = [(n, fn) for n, fn in cols if any(fn(c) for c in sub)]
        W(f"=== part {part}: {len(sub)} casts")
        hdr = f"{'variant':34s} | " + " | ".join(f"{n:>17s}" for n, _ in cols_n)
        W(hdr)
        for vn, vf in variants.items():
            cells = []
            for n, fn in cols_n:
                cells.append(fmt(score([c for c in sub if fn(c)], vf)))
            W(f"{vn:34s} | " + " | ".join(f"{x:>17s}" for x in cells))
        W("")
    trk = [c for c in cs if c["outcome"] == "hit-trk"]
    W(f"hit-trk casts (hits by the tracker alone, {len(trk)}): band right {score(trk, variants['band'])[0]} of "
      f"{len(trk)}; by class {dict(Counter(c['cls'] for c in trk))}")
    W("")
    # ------------------------------------------------------------------ question 1/2: the slope casts one a line
    W("SLOPE AND PLATFORM CASTS (user + bot), one a line: the mob's d (centre) / edge, v (feet - ours, y down), our "
      "place, g_us / g_mob (facing frame), the hand line's crossings, the band's verdict, terrain verdicts")
    for c in sorted([c for c in cs if c["fam"] != "pairs" and c["cls"] not in ("flat", "?")],
                    key=lambda c: (c["cls"], c["cap"], c["t"])):
        g = c["tg"]
        if g is None:
            continue
        vb = verdict(c, variants["band"])
        vo = verdict(c, variants["band+T:oneway:hand"])
        vu = verdict(c, variants["band+T:upown:hand"])
        W(f"  {c['cls']:13s} {c['cap'][-18:]:>18s} {c['t']:8.2f} {c['kind']:6s} {c['place']:5s} {c['outcome']:7s} "
          f"mob {g['id']:>4} {S.name(g['kind'])[:10]:10s} d {g['d_c']:6.0f} edge {max(g['d_lo'], 0):5.0f} v {g['v']:+5.0f}"
          f" g {c['g_us_f'] if c['g_us_f'] is None else round(c['g_us_f'], 2)}/{None if g['g_mob'] is None else round(g['g_mob'], 2)}"
          f" hand {g['cross']['hand']} | band {'R' if vb else 'W'} oneway {'R' if vo else 'W'} upown {'R' if vu else 'W'}"
          f" n_mobs {len(c['mobs'])}")
    (d / nm("grade.txt")).write_text("\n".join(L_), encoding="utf-8")
    # ------------------------------------------------------------------ table.tsv
    keys = ["fam", "src", "cap", "t", "part", "kind", "place", "outcome", "target", "cls", "mob_kind", "d_c", "edge",
            "v", "top", "g_us", "g_mob", "floor_us", "floor_mob", "dfloor", "hand_up", "hand_down", "hand_wall",
            "hand_up_own", "feet_up", "feet_down", "feet_wall", "top_up", "top_down", "band", "band_any", "n_mobs",
            "y125_minus_y"]
    with open(d / nm("table.tsv"), "w", encoding="utf-8") as fh:
        fh.write("\t".join(keys) + "\n")
        for c in cs:
            g = c["tg"] or {}
            cr = g.get("cross", {"hand": {}, "feet": {}, "top": {}})
            ins = [x["id"] for x in c["mobs"] if variants["band"](c, x)]
            row = [c["fam"], c["src"], c["cap"], c["t"], c["part"], c["kind"], c["place"], c["outcome"], c["target"],
                   c["cls"], S.name(g["kind"]) if g else "", g.get("d_c"), max(g.get("d_lo", 0), 0) if g else "",
                   g.get("v"), g.get("top"), c["g_us_f"], g.get("g_mob"), g.get("floor_us"), g.get("floor_mob"),
                   g.get("dfloor"), cr["hand"].get("up", 0), cr["hand"].get("down", 0), cr["hand"].get("wall", 0),
                   cr["hand"].get("up_own", 0), cr["feet"].get("up", 0), cr["feet"].get("down", 0),
                   cr["feet"].get("wall", 0), cr["top"].get("up", 0), cr["top"].get("down", 0),
                   c["target"] in ins, bool(ins), len(c["mobs"]),
                   None if c["y125"] is None else round(c["y125"] - c["us"][1], 1)]
            fh.write("\t".join("" if v is None else (f"{v:.2f}" if isinstance(v, float) else str(v)) for v in row) + "\n")
    # ------------------------------------------------------------------ disputed (for the sheet)
    dis = []
    for c in cs:
        if c["fam"] == "pairs" or c["cls"] in ("flat", "?"):
            continue
        vs = {k: verdict(c, variants[k]) for k in ("band", "band+T:oneway:hand", "band+T:up:hand",
                                                    "band+T:upown:hand", "band y@.125", "band arrive")}
        if not vs["band"] or len(set(vs.values())) > 1:
            g = c["tg"]
            dis.append({"cap": c["cap"], "src": c["src"], "t": c["t"], "f": c["f"], "outcome": c["outcome"],
                        "cls": c["cls"], "kind": c["kind"], "place": c["place"], "target": c["target"],
                        "us": c["us"], "verdicts": vs,
                        "mobs": [(x["id"], x["kind"], round(x["d_c"]), round(x["v"]), variants["band"](c, x))
                                 for x in c["mobs"]],
                        "geo": None if g is None else {k: round(float(g[k]), 1) for k in ("d_c", "d_lo", "v", "top")},
                        "cross": None if g is None else g["cross"]})
    (d / nm("disputed.json")).write_text(json.dumps(dis, indent=0, default=str), encoding="utf-8")
    draw_map(cs, d / nm("map_dxdy.png"))
    print("\n".join(L_[:200]))
    print(f"... {len(L_)} lines -> {d / nm('grade.txt')}; disputed {len(dis)}")


def draw_map(cs, path):
    """Three panels (flat / slope / platform): every judged user + bot cast's mob at (d, v), hits green, overs red,
    hit-trk grey; the band's edges (meowdb) in white; R 330 dashed. Scale 2 px a px; d -60..420, v -170..+170."""
    W_, H_ = 960, 680
    panels = []
    for name, sel in (("flat", lambda c: c["cls"] == "flat"),
                      ("slope", lambda c: c["cls"].startswith("slope")),
                      ("platform", lambda c: c["cls"].startswith("platform"))):
        im = np.full((H_, W_, 3), 30, np.uint8)

        def P(dx, v):
            return int((dx + 60) * 2), int((v + 170) * 2)
        for v in range(-160, 170, 20):
            cv2.line(im, P(-60, v), P(420, v), (60, 60, 60) if v else (120, 120, 120), 1)
        for dx in range(0, 420, 50):
            cv2.line(im, P(dx, -170), P(dx, 170), (60, 60, 60) if dx else (120, 120, 120), 1)
        xs = np.arange(65, 331)
        top = -28 - 12.25 - 0.25 * (xs - 65)
        bot = -28 + 12.25 + 0.25 * (xs - 65)
        for arr in (top, bot):
            pts = np.array([P(x, y) for x, y in zip(xs, arr)], np.int32)
            cv2.polylines(im, [pts], False, (255, 255, 255), 1)
        cv2.line(im, P(65, top[0]), P(65, bot[0]), (255, 255, 255), 1)
        cv2.line(im, P(330, top[-1]), P(330, bot[-1]), (255, 255, 255), 1)
        n = Counter()
        for c in cs:
            if c["fam"] == "pairs" or not sel(c) or c["tg"] is None:
                continue
            g = c["tg"]
            col = {"hit": (80, 220, 80), "over": (60, 60, 255), "hit-trk": (170, 170, 170)}[c["outcome"]]
            p = P(g["d_c"], g["v"])
            if c["place"] == "air":
                cv2.circle(im, p, 4, col, 1)
            else:
                cv2.rectangle(im, (p[0] - 3, p[1] - 3), (p[0] + 3, p[1] + 3), col, 1)
            n[c["outcome"]] += 1
        cv2.putText(im, f"{name}: hits {n['hit']} overs {n['over']} hit-trk {n['hit-trk']}  (square = standing, "
                    f"circle = in the air)", (8, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        cv2.putText(im, "x: the mob's centre d (px in front, grid 50); y: its feet - ours (grid 20, + = lower)",
                    (8, H_ - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (200, 200, 200), 1)
        panels.append(im)
    cv2.imwrite(str(path), np.vstack(panels))
