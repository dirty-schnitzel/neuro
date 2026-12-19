"""PLAN-damage D-5, measurement: HOW THE USER GETS PAST A STUMP STANDING ON A SLOPE (part E of the `star-shape`
footage), beside what the brain's `Combat.arc` forecasts for that same jump. Reads stored files only (the kept replay,
keys.jsonl, the stay's lossless video for the picture sheet and the purple text); no GPU, no game, nothing pressed.
Writes only into OUT (a new folder; an existing file is never overwritten - the run stops instead).

    python tools/brain/damage_d5_cross.py find  [--cap CAP]   -> OUT/crossings.json, OUT/crossings.txt
    python tools/brain/damage_d5_cross.py sheet [--cap CAP]   -> OUT/sheet_<n>_<t>.png (one a crossing), OUT/sheets.txt

CAP = 20261218_001422_1#0 (JenkinsJob2, Perion Street Corner 10004040; keys: left / right walk, `shift` jump, `space`
Lucky Seven). OUT = CORPUS/work/utility-plan/damage/d5/cross.

DEFINITIONS
  JUMP        a `shift` key-down. TAKE-OFF = the last frame before the first frame the tracker's place says "air"
              (capload.Cap's place, our keys known) within 0.25 s after the key-down; LANDING = the first "stand" frame
              after it (2.0 s at most). Our feet = the kept replay's `me_map` (map px, y down).
  SLOPE MOB   a Stump (kind 6) or Dark Stump (11) whose feet stand on a foothold with |gradient| >= 0.05
              (damage_slope.Terrain.under, the first non-vertical foothold at or below its feet - 6 px), at take-off.
  CROSSING    a jump during which our feet's x passes the slope mob's centre x: the sign of (our x - its x) at take-off
              and at the landing differ (its x per frame). NEAR = a jump that does not cross but whose feet's x enters
              the body's x-span in the air (listed apart, not graded as crossings).
  SIDE        the direction of motion: the sign of (landing x - take-off x).
  ABOVE / BELOW  dfloor = the mob's floor y - our floor y at take-off (y down): > +4 = the mob lower (we come from
              ABOVE), < -4 = BELOW, else LEVEL.
  SPEED       our x's speed at take-off, px/s: (x[take-off] - x[take-off - 0.10 s]) / 0.10 s, signed along SIDE.
  STOOD       how long before take-off we stood (place "stand") with |our x speed over 0.1 s| < 20 px/s, s.
  HOW         |SPEED| >= 60 px/s at take-off = "walking", else "still" (the speed itself).
  START       "still beside" when the last still stretch (>= 0.25 s standing, |speed| < 20) within 6 s before take-off
              had our x within 62 px (one body width) of the mob's centre, else "walking in" (the raw stretch is kept).
  FLAT        a jump crossing a Stump on a level foothold (|g| < 0.05): the same numbers, a reference for `arc`, not part E.
  MOB FROZEN  the clearance again against the mob held where it stood at take-off (as `arc` sees it).
  TAKE-OFF DX (take-off x - the mob's x) x SIDE: < 0 = before its centre.
  CLEARANCE   over the air frames whose feet x is inside the body's x-span [x + left, x + right] (its first stand
              frame's box, the registry's `mob.<kind>.body_box`: Stump / Dark Stump -31, -51, 31): min of (the body's
              top y - our feet y), px; + = our feet above its top. None = no frame inside the span.
  TOUCH       (a) the HUD: a fall of HP (threat_lib.hp_falls: not a misread, not a buff's cost) at take-off - 0.2 ..
              landing + 0.6 s; (b) the purple text over us (damage_hits_purple.py's pixel rule, R > 150, B > 130,
              G < 90, x = our feet +- 90, y = 40-260 px above them: an EVENT = the count from < 40 to >= 60) in the
              same window; (c) BY EYE on the sheet (the caller's reading; the text says which).
  NEXT        after the landing (2.5 s): the first walk key-down to the other side (the turn), the first `space`
              key-down (the shot), its outcome: the mob's tracker state turns hit / dying 0.2-1.2 s after the key-down.
  BEFORE      (every crossing; the still ones are the question): the walk key-downs in the 3 s before the jump key
              (key, down - jump key, held s) and our x's extremes there relative to take-off along SIDE (a STEP BACK =
              the farthest we went against SIDE, px, and when).
THE BRAIN'S FORECAST at take-off (`Combat.arc(s, x0, side, v, js)`, called as it is with a situation holding only what
  it reads: `f` = OurFacts.of the arena's JenkinsJob2 registry (tests/arena.py: jump speed, gravity), `surface` = our
  floor's chain (the graph's node under us at take-off), and the mob's x, y and body at take-off):
  user        arc at the user's own take-off x and SPEED (|v|, to SIDE) -> its forecast clearance vs the tracked one,
              its landing vs the tracked landing, and its curve vs our tracked feet y (max |error| over the air frames).
  brain       what D-3's `_cross` would choose from where the user STOOD before the jump (the still x: the last frame
              of STOOD; for a walking-in jump the take-off x as if stood there): the seven leads of the hands
              (`Combat._leads`: px walked before the take-off, the speed then), each one's landing and clearance; the
              pick = `_cross`'s (the ones that land past the centre and edge_px inside the floor's end, the fewest
              touches - clear < 0 or the landing within half + touch_px of the centre -, the middle of the first run).
  hand        the plan's arithmetic (answer 5): take-off 42 px before the centre at 150 px/s.
"""
import argparse
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

os.environ.setdefault("BRAIN_NOCACHE", "1")         # nothing written under amend/cache
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "tests"), str(ROOT), str(ROOT / "tools" / "perc")]
from neuro.config import corpus_root  # noqa: E402

CAP = "20261218_001422_1#0"
OUT = corpus_root() / "work" / "utility-plan" / "damage" / "d5" / "cross"
STUMPS = (6, 11)
SLOPE_G = 0.05
WALK_V = 60.0
STILL_V = 20.0
STILL_MIN = 0.25
LOOK_S = 6.0
NEAR_DY = 80.0
BESIDE_PX = 62.0
LIVE = ("live", "hit", "tentative")


def write(name: str, text: str | bytes) -> Path:
    p = OUT / name
    if p.exists():
        raise SystemExit(f"{p} exists: nothing is overwritten")
    OUT.mkdir(parents=True, exist_ok=True)
    (p.write_bytes if isinstance(text, bytes) else lambda s: p.write_text(s, encoding="utf-8"))(text)
    return p


class Data:
    def __init__(self, cap):
        from capload import Cap
        from damage_slope import Terrain
        from arena import Arena
        from neuro.brain.utility.situation import OurFacts
        from neuro import profile
        import threat_lib as tl
        self.cp = cp = Cap(cap)
        self.T, self.me, self.mobs, self.n = cp.T, cp.me, cp.mobs, cp.n
        self.place = np.array([cp.PLACES[int(p)] if int(p) >= 0 else "none" for p in cp.place])
        self.ter = Terrain(int(cp.stay["map"]))
        self.ar = Arena("JenkinsJob2", power=48, humanize=False)
        self.f = OurFacts.of(self.ar.reg)
        self.combat = self.ar.brain.combat
        self.graph = cp.g
        self.keys = cp.keys
        prof = profile.load("JenkinsJob2")
        hpk = [i.key for i in prof.items if i.use == "hp"]
        bk = [s.key for s in prof.skills if s.key and s.use == "buff"]
        dn = lambda ks: sorted(e["t"] for e in cp.keys if e["down"] and e["key"] in ks)   # noqa: E731
        self.hits, _, _ = tl.hp_falls(cp.T, cp.hp, cp.hp_max, dn(hpk), dn(bk))

    def at(self, t):
        return max(0, min(self.n - 1, int(np.searchsorted(self.T, t, side="right")) - 1))

    def body(self, kind):
        b = self.ar.reg.get(f"mob.{kind}.body_box")
        return float(b[0]), float(b[1]), float(b[2])

    def mob(self, i, mid):
        return next((m for m in self.mobs[i] if m[0] == mid), None)

    def vx(self, i, span=0.10):
        j = self.at(self.T[i] - span)
        if j == i or np.isnan(self.me[i, 0]) or np.isnan(self.me[j, 0]):
            return 0.0
        return float((self.me[i, 0] - self.me[j, 0]) / (self.T[i] - self.T[j]))


def jumps(d):
    out = []
    for e in d.keys:
        if not (e["down"] and e["key"] == "shift"):
            continue
        tj = float(e["t"])
        i = d.at(tj)
        j = i
        while j < d.n - 1 and d.T[j] - tj < 0.25 and d.place[j] != "air":
            j += 1
        if d.place[j] != "air":
            continue
        i0 = max(0, j - 1)
        i1 = j
        while i1 < d.n - 1 and d.place[i1] != "stand" and d.T[i1] - tj < 2.0:
            i1 += 1
        out.append((tj, i0, i1))
    return out


def forecast(d, x0, side, v, node, mx, my, kind, floor_y):
    """Combat.arc for take-offs at x0 (array) at speeds v -> (land, secs, clear)."""
    from neuro.brain.utility.combat import Combat
    g = d.graph

    def surface(xs):
        xs = np.asarray(xs, np.float64)
        y = np.asarray(g.surface_y([int(node)] * len(xs), xs), np.float64)
        return np.where(np.isnan(y), floor_y, y)
    left, top, right = d.body(kind)
    s = SimpleNamespace(f=d.f, surface=surface, mob_body=np.array([[left, top, right]]), mob_x=np.array([mx]),
                        mob_y=np.array([my]))
    return Combat.arc(d.combat, s, x0, side, v, [0])


def curve_error(d, i0, i1, x0, y0, side, v):
    """max |tracked feet y - the arc's curve| over the air frames (the forecast's own take-off y = y0)."""
    f, errs = d.f, []
    t0 = d.T[i0]
    for k in range(i0 + 1, i1):
        t = d.T[k] - t0
        if np.isnan(d.me[k, 1]):
            continue
        yf = y0 - (f.jump_speed * t - f.gravity * t * t / 2)
        errs.append(d.me[k, 1] - yf)
    return (round(float(max(errs, key=abs)), 1) if errs else None,
            round(float(np.median(errs)), 1) if errs else None)


def purple_events(d, t0, t1, clip, rows_t, rows):
    cam = d.cp.cam
    counts = []
    a, b = np.searchsorted(rows_t, t0), np.searchsorted(rows_t, t1, side="right")
    for n, nm, t in rows[a:b]:
        i = d.at(t)
        x, y = d.me[i]
        cm = cam[i]
        if np.isnan(x) or np.isnan(cm[0]):
            counts.append((t, -1))
            continue
        img = clip.read(nm)
        if img is None:
            counts.append((t, -1))
            continue
        cx, cy = int(x - cm[0]), int(y - cm[1])
        y0, y1 = max(0, cy - 260), max(0, cy - 40)
        x0, x1 = max(0, cx - 90), min(img.shape[1], cx + 90)
        if y1 <= y0 or x1 <= x0:
            counts.append((t, -1))
            continue
        crop = img[y0:y1, x0:x1].astype(np.int16)
        bb, gg, rr = crop[..., 0], crop[..., 1], crop[..., 2]
        counts.append((t, int(((rr > 150) & (bb > 130) & (gg < 90)).sum())))
    ev = []
    for k in range(2, len(counts)):
        t, v = counts[k]
        if v >= 60 and 0 <= counts[k - 2][1] < 40 and 0 <= counts[k - 1][1] < 60:
            size = max(cc[1] for cc in counts[k:k + 20] if cc[0] - t <= 0.3)
            ev.append({"t": round(float(t), 3), "size": size})
    peak = max((c[1] for c in counts), default=-1)
    return ev, peak


def analyse(d, tj, i0, i1, mid, kind, slope_g, cross):
    T, me = d.T, d.me
    x0, y0 = float(me[i0, 0]), float(me[i0, 1])
    xl, yl = float(me[i1, 0]), float(me[i1, 1])
    side = 1 if xl >= x0 else -1
    m0 = d.mob(i0, mid)
    mx, my = float(m0[2]), float(m0[3])
    left, top, right = d.body(kind)
    fu, gu, _ = d.ter.under(x0, y0)
    fm, gm, _ = d.ter.under(mx, my)
    dfloor = (fm - fu) if fu is not None and fm is not None else None
    rel = "above" if dfloor is not None and dfloor > 4 else ("below" if dfloor is not None and dfloor < -4 else "level")
    v = d.vx(i0) * side
    # stood still right at take-off
    k = i0
    while k > 0 and d.place[k] == "stand" and abs(d.vx(k)) < STILL_V and T[i0] - T[k] < 10:
        k -= 1
    stood = float(T[i0] - T[k + 1]) if k + 1 <= i0 else 0.0
    # THE LAST STILL STRETCH (>= STILL_MIN s standing, |speed| < STILL_V) ending within LOOK_S before take-off
    still = None
    q = i0
    while q > 0 and T[i0] - T[q] < LOOK_S:
        if d.place[q] == "stand" and abs(d.vx(q)) < STILL_V:
            e_ = q
            while q > 0 and d.place[q] == "stand" and abs(d.vx(q)) < STILL_V:
                q -= 1
            if T[e_] - T[q + 1] >= STILL_MIN:
                mq = d.mob(e_, mid)
                still = {"end": round(float(T[e_] - T[i0]), 3), "length": round(float(T[e_] - T[q + 1]), 3),
                         "x": round(float(me[e_, 0]), 1), "i": int(e_),
                         "dx": None if mq is None else round(float((me[e_, 0] - mq[2]) * side), 1),
                         "dy_feet": None if mq is None else round(float(mq[3] - me[e_, 1]), 1)}
                break
        q -= 1
    still_i = still["i"] if still else i0
    # clearance: the mob as tracked each frame, and frozen where it stood at take-off (as `arc` sees it)
    cl, inside, frozen = [], [], []
    for q in range(i0 + 1, i1):
        mq = d.mob(q, mid) or m0
        if np.isnan(me[q, 0]):
            continue
        if mq[2] + left <= me[q, 0] <= mq[2] + right:
            c = (mq[3] + top) - me[q, 1]
            cl.append(c)
            inside.append((round(float(T[q] - T[i0]), 3), round(float(me[q, 0] - mq[2]), 1), round(float(c), 1)))
        if mx + left <= me[q, 0] <= mx + right:
            frozen.append((my + top) - me[q, 1])
    clear = round(float(min(cl)), 1) if cl else None
    clear_frozen = round(float(min(frozen)), 1) if frozen else None
    at_centre = min(inside, key=lambda z: abs(z[1]))[2] if inside else None
    peak = round(float(y0 - np.nanmin(me[i0:i1 + 1, 1])), 1)
    ml = d.mob(i1, mid) or m0
    land_in = bool(ml[2] + left <= xl <= ml[2] + right)
    inside_off = bool(mx + left <= x0 <= mx + right)
    # touches by the HUD
    ta, tb = float(T[i0]) - 0.2, float(T[i1]) + 0.6
    hud = [{"t": round(h["t"], 3), "size": h["size"]} for h in d.hits if ta <= h["t"] <= tb]
    # next: turn, shot, outcome
    nxt = {}
    tl_ = float(T[i1])
    other = "left" if side > 0 else "right"
    for e in d.keys:
        if e["t"] < tj or e["t"] > tl_ + 2.5 or not e["down"]:
            continue
        if e["key"] == other and "turn" not in nxt:
            nxt["turn"] = round(e["t"] - tl_, 3)
        if e["key"] == "space" and "shot" not in nxt and e["t"] > tj:
            nxt["shot"] = round(e["t"] - tl_, 3)
            nxt["shot_t"] = round(float(e["t"]), 3)
    if "shot_t" in nxt:
        ts = nxt["shot_t"]
        prev = (d.mob(d.at(ts + 0.2) - 1, mid) or (None,) * 6)[5]
        out = None
        for q in range(d.at(ts + 0.2), d.at(ts + 1.2) + 1):
            mq = d.mob(q, mid)
            if mq and mq[5] in ("hit", "dying") and prev not in ("hit", "dying"):
                out = f"{mq[5]} at +{T[q] - ts:.2f} s"
                break
            prev = mq[5] if mq else prev
        nxt["outcome"] = out or "no reaction of this mob"
    # before: walk keys in the 3 s before the jump key, our x extremes
    walks = []
    for e in d.keys:
        if e["key"] in ("left", "right") and e["down"] and tj - LOOK_S <= e["t"] <= tj + 0.05:
            up = next((u["t"] for u in d.keys if u["key"] == e["key"] and not u["down"] and u["t"] > e["t"]), None)
            walks.append({"key": e["key"], "down": round(e["t"] - tj, 3), "held": None if up is None else round(up - e["t"], 3)})
    back = None
    if still:                                   # from the still stretch's end: how far against SIDE, when
        xs0 = float(me[still_i, 0])
        seg = [(float(T[q]), float(me[q, 0])) for q in range(still_i, i0 + 1) if not np.isnan(me[q, 0])]
        lo = min(((xx - xs0) * side, tt) for tt, xx in seg)
        fwd = "right" if side > 0 else "left"
        fw = [w for w in walks if w["key"] == fwd]
        bk = [w for w in walks if w["key"] != fwd and (not fw or w["down"] < fw[-1]["down"])
              and w["down"] + (w["held"] or 0) >= still["end"] + float(T[i0] - tj)]
        bk = bk[-1:]
        back = {"px": round(max(0.0, -lo[0]), 1), "at": round(lo[1] - tj, 3),
                "back_key": bk[0] if bk else None, "fwd_key": fw[-1] if fw else None,
                "gap": (round(fw[-1]["down"] - (bk[0]["down"] + (bk[0]["held"] or 0)), 3) if bk and fw else None)}
    # the brain's forecast
    node = int(d.cp.node[i0])
    fl = float(fu) if fu is not None else y0
    land_u, secs_u, clear_u = forecast(d, [x0], side, [abs(v)], node, mx, my, kind, fl)
    cerr = curve_error(d, i0, i1, x0, y0, side, abs(v))
    def brain(xs):
        leads = d.combat._leads(d.f)
        lead, px, vv = (np.array(z) for z in zip(*leads))
        land_b, secs_b, clear_b = forecast(d, xs + side * px, side, vv, node, mx, my, kind, fl)
        k_ = d.graph.index.get(node)
        end = None if k_ is None else float(d.graph.right[k_] if side > 0 else d.graph.left[k_])
        ok = (land_b - mx) * side > 0
        if end is not None:
            ok &= (end - land_b) * side >= d.combat.st["edge_px"]
        r = max(-left, right) + d.combat.st["touch_px"]
        touch = (np.nan_to_num(clear_b[:, 0], nan=1) < 0) | (np.abs(land_b - mx) <= r)
        pick = None
        if ok.any():
            aa = bb = int(np.flatnonzero(ok & (touch == touch[ok].min()))[0])
            while bb + 1 < len(lead) and ok[bb + 1] and touch[bb + 1] == touch[aa]:
                bb += 1
            pick = (aa + bb) // 2
        return {"from_dx": round(float((xs - mx) * side), 1),
                "leads": [{"lead": round(float(lead[q]), 4), "px": round(float(px[q]), 1), "v": round(float(vv[q]), 1),
                           "off_dx": round(float((xs + side * px[q] - mx) * side), 1),
                           "land_dx": round(float((land_b[q] - mx) * side), 1),
                           "clear": None if np.isnan(clear_b[q, 0]) else round(float(clear_b[q, 0]), 1),
                           "ok": bool(ok[q]), "touch": bool(touch[q])} for q in range(len(lead))], "pick": pick}
    br_off = brain(x0)
    br_still = brain(float(me[still_i, 0])) if still and still["dx"] is not None and abs(still["dx"]) <= BESIDE_PX else None
    # the arc's best take-off at the walk speed: take-off dx -120..+0 (along SIDE), clearance and landing
    dxs = np.arange(-120.0, 1.0, 2.0)
    sl, _, sc = forecast(d, mx + side * dxs, side, np.full(len(dxs), float(d.f.walk_speed)), node, mx, my, kind, fl)
    scc = np.nan_to_num(sc[:, 0], nan=-999)
    kb = int(np.argmax(scc))
    good = dxs[scc >= 0]
    scan = {"best_dx": float(dxs[kb]), "best_clear": round(float(scc[kb]), 1),
            "best_land_dx": round(float((sl[kb] - mx) * side), 1),
            "clear_span": None if not len(good) else [float(good.min()), float(good.max())]}
    hand = forecast(d, [mx - side * 42.0], side, [150.0], node, mx, my, kind, fl)
    return {
        "t_key": round(tj, 3), "t_off": round(float(T[i0]), 3), "t_land": round(float(T[i1]), 3), "cross": cross,
        "mob": mid, "kind": kind, "mob_x": round(mx, 1), "mob_y": round(my, 1), "mob_g": round(slope_g, 3),
        "mob_state": m0[5], "x_off": round(x0, 1), "y_off": round(y0, 1), "our_g": None if gu is None else round(gu, 3),
        "side": side, "dfloor": None if dfloor is None else round(dfloor, 1), "rel": rel,
        "speed": round(v, 1), "stood": round(stood, 3), "how": "walking" if abs(v) >= WALK_V else "still",
        "start": "still beside" if still and still["dx"] is not None and abs(still["dx"]) <= BESIDE_PX else "walking in",
        "off_dx": round((x0 - mx) * side, 1), "clear": clear, "clear_frozen": clear_frozen, "clear_centre": at_centre,
        "peak_rise": peak, "inside_at_takeoff": inside_off, "land_inside_body": land_in, "inside": inside,
        "still": still, "mob_moved": round(float((ml[2] - mx) * side), 1),
        "land_x": round(xl, 1), "land_dx": round((xl - mx) * side, 1), "land_dx_now": round((xl - ml[2]) * side, 1),
        "land_y": round(yl, 1),
        "land_g": None if d.ter.under(xl, yl)[1] is None else round(d.ter.under(xl, yl)[1], 3),
        "air_s": round(float(T[i1] - T[i0]), 3), "hud": hud, "next": nxt, "walks": walks, "back": back,
        "node": node,
        "arc_user": {"clear": None if np.isnan(clear_u[0, 0]) else round(float(clear_u[0, 0]), 1),
                     "land_dx": round(float((land_u[0] - mx) * side), 1), "secs": round(float(secs_u[0]), 3),
                     "curve_err_max": cerr[0], "curve_err_med": cerr[1]},
        "arc_brain": br_off, "arc_brain_still": br_still, "arc_scan": scan,
        "arc_hand": None if np.isnan(hand[2][0, 0]) else round(float(hand[2][0, 0]), 1),
        "i0": int(i0), "i1": int(i1),
    }


def find(a):
    d = Data(a.cap)
    rows, near, flat = [], [], []
    for tj, i0, i1 in jumps(d):
        x0 = d.me[i0, 0]
        if np.isnan(x0) or np.isnan(d.me[i1, 0]):
            continue
        for m in d.mobs[i0]:
            if m[1] not in STUMPS or abs(m[2] - x0) > 250:
                continue
            _, g, _ = d.ter.under(m[2], m[3])
            if g is None:
                continue
            mi = d.mob(i1, m[0]) or m
            crossed = np.sign(x0 - m[2]) != np.sign(d.me[i1, 0] - mi[2])
            left, top, right = d.body(m[1])
            entered = any(not np.isnan(d.me[q, 0]) and (d.mob(q, m[0]) or m)[2] + left <= d.me[q, 0] <= (d.mob(q, m[0]) or m)[2] + right
                          for q in range(i0 + 1, i1))
            fu = d.ter.under(x0, d.me[i0, 1])[0]
            if fu is None or abs(d.ter.under(m[2], m[3])[0] - fu) > NEAR_DY:
                continue
            if abs(g) < SLOPE_G:
                if crossed:                     # the flat's crossings: a reference for the arc, not part E
                    flat.append(analyse(d, tj, i0, i1, m[0], m[1], g, True))
            elif crossed or entered:
                (rows if crossed else near).append(analyse(d, tj, i0, i1, m[0], m[1], g, bool(crossed)))
    # the purple text in each window (the video)
    import frames as fr
    clip = fr.clip(a.cap, tool="damage_d5_cross.py")
    allrows = clip.frames()
    rt = np.array([r[2] for r in allrows])
    for r in rows + near + flat:
        ev, peak = purple_events(d, r["t_off"] - 0.2, r["t_land"] + 0.6, clip, rt, allrows)
        r["purple"], r["purple_peak"] = ev, peak
    lines = [f"{a.cap}: {len(jumps(d))} jumps; CROSSINGS of a slope Stump: {len(rows)}; NEAR (entered the body span, did not "
             f"cross): {len(near)}; FLAT (a Stump on a level foothold crossed, the reference): {len(flat)}; facts: jump {d.f.jump_speed} px/s, gravity {d.f.gravity}, walk {d.f.walk_speed}; "
             f"HUD HP falls in the capture: {len(d.hits)}", ""]
    def say_brain(b):
        if b is None:
            return "-"
        pk = b["leads"][b["pick"]] if b["pick"] is not None else None
        return (f"standing {b['from_dx']:+.0f}: " + (
            f"pick lead {pk['lead']} s -> take-off {pk['off_dx']:+.0f} at {pk['v']:.0f} px/s, clear {pk['clear']}, lands {pk['land_dx']:+.0f}"
            if pk else "nothing offered (no lead lands past the centre on the floor)")
            + f"; every lead (take-off, clear, land): {[(q['off_dx'], q['clear'], q['land_dx']) for q in b['leads']]}")
    for tag, lst in (("CROSSING", rows), ("NEAR", near), ("FLAT", flat)):
        for r in lst:
            u, sc = r["arc_user"], r["arc_scan"]
            lines += [
                f"{tag} {r['t_key']:7.2f}  mob {r['mob']} ({'Stump' if r['kind'] == 6 else 'Dark Stump'}, its floor's g "
                f"{r['mob_g']:+.2f}, {r['mob_state']}); side {r['side']:+d}; {r['rel']} (dfloor {r['dfloor']:+.0f}); start: {r['start']}"
                f" (last still stretch {r['still']}); v at take-off {r['speed']:+.0f} px/s",
                f"    take-off {r['off_dx']:+.0f} px from the centre (inside the body span: {r['inside_at_takeoff']}); rise {r['peak_rise']:+.0f}"
                f"; clearance min {r['clear']} / at the centre {r['clear_centre']} / mob frozen {r['clear_frozen']}; air {r['air_s']:.3f} s;"
                f" landed {r['land_dx_now']:+.0f} px past the mob's centre (it moved {r['mob_moved']:+.0f} toward side), inside its body:"
                f" {r['land_inside_body']}, floor g {r['land_g']}",
                f"    touch: HUD {r['hud']}; purple {r['purple']} (peak {r['purple_peak']}) | next {r['next']}",
                f"    before: walk keys {r['walks']}; step back {r['back']}",
                f"    ARC at the user's take-off: clear {u['clear']} (tracked, mob frozen {r['clear_frozen']}), lands {u['land_dx']:+.0f}"
                f" (tracked {r['land_dx']:+.0f}) after {u['secs']:.3f} s (tracked {r['air_s']:.3f}); curve vs feet y: max err "
                f"{u['curve_err_max']}, median {u['curve_err_med']}",
                f"    BRAIN (_cross) at the user's take-off x, {say_brain(r['arc_brain'])}",
                f"    BRAIN (_cross) at the user's still x, {say_brain(r['arc_brain_still'])}",
                f"    ARC's best take-off at the walk speed (dx -120..0): {sc['best_dx']:+.0f} -> clear {sc['best_clear']}, lands "
                f"{sc['best_land_dx']:+.0f}; clear >= 0 for take-off dx {sc['clear_span']}; HAND (42 before, 150 px/s): clear {r['arc_hand']}", ""]
    write("crossings.json", json.dumps({"cap": a.cap, "crossings": rows, "near": near, "flat": flat,
                                        "facts": {"jump_speed": d.f.jump_speed, "gravity": d.f.gravity,
                                                  "walk_speed": d.f.walk_speed}}, indent=1))
    p = write("crossings.txt", "\n".join(lines) + "\n")
    print("\n".join(lines))
    print("->", p)


def sheet(a):
    import cv2
    import frames as fr
    from capload import Cap
    cp = Cap(a.cap)
    js = json.loads((OUT / "crossings.json").read_text(encoding="utf-8"))
    clip = fr.clip(a.cap, tool="damage_d5_cross.py")
    allrows = clip.frames()
    rt = np.array([r[2] for r in allrows])
    at = lambda t: max(0, min(cp.n - 1, int(np.searchsorted(cp.T, t, side="right")) - 1))   # noqa: E731
    out = []
    every = [("slope", r) for r in js["crossings"]] + [("near", r) for r in js["near"]] + [("flat", r) for r in js.get("flat", [])]
    for n, (kind, r) in enumerate(every):
        # the frame where our feet are nearest the mob's centre x in the air
        over = min(r["inside"], key=lambda z: abs(z[1]))[0] + r["t_off"] if r["inside"] else (r["t_off"] + r["t_land"]) / 2
        shot = r["next"].get("shot_t")
        pts = [("before -0.5 s", r["t_off"] - 0.5), ("take-off", r["t_off"]), ("over the mob", over),
               ("landing", r["t_land"])] + ([("shot +0.4 s", shot + 0.4)] if shot else [])
        tiles = []
        for lab, t in pts:
            k = int(np.clip(np.searchsorted(rt, t), 0, len(allrows) - 1))
            img = clip.read(allrows[k][1])
            i = at(t)
            cam = cp.cam[i]
            x, y = cp.me[i]
            cx = 683 if np.isnan(cam[0]) else int(r["mob_x"] - cam[0])
            cy = 400 if np.isnan(cam[1]) else int(r["mob_y"] - cam[1])
            if img is None:
                img = np.zeros((768, 1366, 3), np.uint8)
            img = img.copy()
            if not np.isnan(cam[0]):
                mq = next((m for m in cp.mobs[i] if m[0] == r["mob"]), None)
                if mq is not None:
                    bx, by = int(mq[2] - cam[0]), int(mq[3] - cam[1])
                    cv2.rectangle(img, (bx - 31, by - 51), (bx + 31, by), (0, 255, 255), 1)
                if not np.isnan(x):
                    fx, fy = int(x - cam[0]), int(y - cam[1])
                    cv2.circle(img, (fx, fy), 3, (0, 0, 255), -1)
            x0, y0 = max(0, cx - 230), max(0, cy - 230)
            crop = img[y0:y0 + 330, x0:x0 + 460]
            crop = cv2.copyMakeBorder(crop, 0, 330 - crop.shape[0], 0, 460 - crop.shape[1], cv2.BORDER_CONSTANT)
            crop = cv2.resize(crop, (690, 495), interpolation=cv2.INTER_NEAREST)
            cv2.rectangle(crop, (0, 0), (690, 26), (0, 0, 0), -1)
            cv2.putText(crop, f"{lab}  t {t:.2f}  frame {allrows[k][0]}", (6, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                        (255, 255, 255), 1, cv2.LINE_AA)
            tiles.append(crop)
        head = np.zeros((34, 690 * len(tiles), 3), np.uint8)
        cv2.putText(head, f"{kind} {n}: jump key {r['t_key']:.2f}  mob {r['mob']} g {r['mob_g']:+.2f}  side {r['side']:+d} "
                    f"{r['rel']} {r['how']} v {r['speed']:+.0f}  take-off {r['off_dx']:+.0f} px  clear {r['clear']}  "
                    f"arc {r['arc_user']['clear']}  HUD {len(r['hud'])} purple {len(r['purple'])}  (yellow = body box, red = our feet)",
                    (8, 23), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
        pic = np.vstack([head, np.hstack(tiles)])
        ok, buf = cv2.imencode(".png", pic)
        p = write(f"sheet_{n:02d}_{kind}_{r['t_key']:.0f}.png", buf.tobytes())
        out.append(str(p))
        print(p, flush=True)
    write("sheets.txt", "\n".join(out) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("do", choices=("find", "sheet"))
    ap.add_argument("--cap", default=CAP)
    ap.add_argument("--out", default=None, help="another output folder (a trial run); default OUT")
    a = ap.parse_args()
    if a.out:
        global OUT
        OUT = Path(a.out)
    {"find": find, "sheet": sheet}[a.do](a)


if __name__ == "__main__":
    main()
