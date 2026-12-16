"""PLAN-damage, a planner's measurement: HOW THE BOT GETS CLOSE TO MOBS AND GETS HIT, case by case, on the utility
brain's live runs (runs\\v2\\utility_step2b1b_2 = the baseline, utility_step2b1b, utility_step2b1 = an older brain).
Reads only the run folders (ticks.jsonl, keys.jsonl, analyst\\casts.json / targets.json) and the map's graph
(assets/mcw/maps/<map>/map.json through neuro.track.graph). Writes F:\\dev\\maple-corpus\\work\\utility-plan\\damage\\
incidents\\<run>\\{hits,close,deadzone,slopes}.txt + incidents.json. No game, no GPU.

    python tools/brain/damage_incidents.py [RUN ...]

DEFINITIONS (every number below is a module constant):
  OUR PLACE   timings.track.us = (x, feet y, place stand / air / rope, facing) of the brain's own tracker.
  A MOB       timings.track.mobs = [id, kind, x, feet y, half width, state, seen]; ALIVE = state live / hit; its BODY
              sideways = [x - half, x + half]; its body box (band.py of the run-analyst, the registry's body_box):
              BODY[kind] = (lt, top, rb, bottom).
  THE GAP     from our x to the mob's body interval (0: our x inside its body). AT TOUCH HEIGHT: |mob feet y - our
              feet y| <= TOUCH_DY (60 px; threat_hits.py's).
  A HIT ON US threat_lib.hp_falls on the HUD's HP of every tick (a fall; misreads = back within 0.5 s with no HP
              potion; costs = a buff key-down 1.5 s before: listed apart, left out). THE TOUCHER = the alive mob at
              touch height with the smallest gap over the ticks [fall - LOOK_S 0.35 s, fall]; "none" when no mob is
              within TOUCH_GAP (40 px) there.
  THE CONTACT TIME of a hit = the first tick in the toucher's last approach at which its gap <= 5 px (else the
              tick of its smallest gap in the look window).
  WHO CLOSED THE GAP. The CLOSING WINDOW = from t0 = the last tick within LOOK_BACK (4 s) before the contact at which
              the gap was >= FAR_PX (60 px) - or the mob's first sighting in that window - to the contact. s0 = the
              side the mob was on at t0. Over its ticks the change of our x toward the mob is summed by our state
              on the tick it began: HOP = in the air after our jump key (shift down within 0.9 s before the air
              began), FALL / KNOCK = in the air with no jump key (knock = an HP fall within 0.4 s before that air
              began), WALK = standing with a walk key down, SLIDE = standing, no walk key; the MOB'S WALK = the change
              of its x toward us (s0 x its displacement, its track's x, remembered while unseen). The closer =
              the largest positive share; SPAWN when the mob's id was first seen in the run inside the window with
              a gap < FAR_PX at its first sighting. "passed" = the mob's side flipped inside the window (we landed
              or walked past its centre).
  THE DECISIONS in the 4 s: every tick whose combat choice changed (chosen, options or target) or that carries an
              act; each with the options offered and the one chosen.
  WOULD IT HAVE BEEN AVOIDED (a rule, not a simulation of the game):
     no hop      the HOP share >= the gap's closing need: the gap at t0 less the other shares > TOUCH_GAP_AVOID
                 (5 px), i.e. without our travel in the air toward it the gap at the contact moment stays open
                 (then: the mob still closing at its own speed reaches us later - its seconds listed)
     step away   at the LAST FREE DECISION (a tick with a combat choice logged = the body free or 0.2 s before)
                 at least REACT_S (0.2 s) before the contact, the room on our floor AWAY from the mob (the graph's
                 floor end) >= ROOM_PX (40 px) and the mob closing slower than our walk (150 px/s)
     shot        a shot option at the toucher (target = its id) offered at a decision in the window, and the
                 toucher needed ONE cast or less at that moment (casts.json / targets.json: its reacted casts
                 after the decision until its death) and the decision >= FLIGHT_S (0.5 s) before the contact -
                 i.e. a kill before the touch; otherwise "a shot was offered but would not have killed it"
     none        none of the three
  CLOSE EPISODES (question 2): runs of ticks (joined over gaps <= JOIN_S 0.3 s) in which an alive mob at touch
              height has a gap <= CLOSE_PX (30 px), with NO hit on us in [start - 0.35, end + 0.5]; who closed the
              gap as above, at the episode's first tick; "survived" = the mob not dying in the episode.
  DEAD-ZONE STRETCHES (question 3): runs of ticks, standing, whose combat choice offers ONLY "wait", with the
              nearest alive mob at the floor's height (feet -75..+110 px of ours: OurFacts.level) whose centre is
              within PUNCH_LO..PUNCH_HI (-26..+102 px: game.punch_back_px 11 / punch_px 87 + the style's
              punch_px margin 15) of our x on either side; >= 0.5 s (joined over <= 0.1 s). Its start: who
              closed the gap (as above, to the stretch's first tick); its end: the event of the first tick after
              (a cast = attack key down; the mob out of the zone; the mob dying / gone; a hit on us; our walk
              key; our jump; the shots offered again). THE STEP AWAY: from the stretch's start, after REACT_S we
              walk AWAY from the mob at WALK (150 px/s), let go and slide SLIDE_PX (16 px) in SLIDE_S (0.19 s =
              150 / walk drag 800); the mob walks on at its own speed (its track over the stretch's first 0.5 s);
              the first release point after which a ground shot or a jump-shot in place on THAT mob is offered by
              the band's rule (below), on the graph's surface, inside the floor. That shot TURNS (we walked away, so
              we face away): its key comes TURN (0.359 s ground / 0.417 s jump) after we stop and its turn tap walks
              us 8 / 15 px back toward the mob (this run's turned shots from a free body, analyst/forecast.json
              medians); the band is judged there, with the mob where its walk has taken it by then -> the key's
              time; against what happened: the stretch's start to the next attack key-down (at any mob).
              saved = happened - step.
  THE BAND'S RULE (the Situation's band_depth + Combat's _punches; band.py's copy; no turn cost, no margins of the
              chance): from (x0, y0) toward side s a mob is a target when its body box overlaps the band
              (65..330 px ahead, centre line 28 px above y0, half height 12.25 + 0.25 per px past 65) and its
              centre is not behind x0. Ground shot: y0 = the surface at x0, and no mob at the floor's height with
              its centre in the punch zone of s. Jump-shot in place: y0 = the surface less the jump's rise at the
              chord's offset (OurFacts.rise(off_s 0.06) = 29.4 px on JenkinsJob2).
  SLOPES (question 4): for given stretches, every 0.5 s: our x, y, the mob's x, y, the surface under each (graph),
              the slope, and the x ranges within 250 px on our floor (2 px steps) from which a ground shot / a
              jump-shot in place on that mob is offered (the other mobs of that tick in the punch rule).
"""
import argparse
import bisect
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
from neuro.track.graph import Graph  # noqa: E402

RUNS = Path(r"C:\Users\Yoav\dev\neuro\runs\v2")
OUT = Path(r"F:\dev\maple-corpus\work\utility-plan\damage\incidents")
DEFAULT = ("utility_step2b1b_2", "utility_step2b1b", "utility_step2b1")
MAP = 10004040

TOUCH_DY, LOOK_S, TOUCH_GAP, FAR_PX, LOOK_BACK = 60.0, 0.35, 40.0, 60.0, 4.0
HIT_LOOK_S = 0.6     # the HUD repaints ~0.37 s after the touch on these runs; a knock-back can follow within it
CLOSE_PX, JOIN_S, REACT_S, ROOM_PX, FLIGHT_S, TOUCH_GAP_AVOID = 30.0, 0.3, 0.2, 40.0, 0.5, 5.0
WALK, SLIDE_PX, SLIDE_S = 150.0, 16.0, 0.19
PUNCH_LO, PUNCH_HI = -26.0, 102.0
TURN = {"ground": (0.359, 8.0), "jump in place": (0.417, 15.0)}     # a turning shot: decision -> key s, px walked
LEVEL = (-75.0, 110.0)
BAND = (65.0, 330.0, 28.0, 12.25, 0.25)
JUMP_V, GRAV, OFF_S = 548.5, 1947.0, 0.06
RISE = JUMP_V * OFF_S - GRAV * OFF_S * OFF_S / 2
BODY = {2: (-18.0, -26.0, 19.0, 0.0), 3: (-16.0, -34.0, 19.0, 0.0), 5: (-16.0, -34.0, 19.0, 0.0),
        6: (-31.0, -51.0, 31.0, 0.0), 11: (-31.0, -51.0, 31.0, 0.0)}
NAMES = {2: "Snail", 3: "Blue Snail", 5: "Red Snail", 6: "Stump", 11: "Dark Stump"}
ALIVE = ("live", "hit")
KEYS = {"jump": "shift", "attack": "space", "hp": "delete", "buff": ("1", "2"), "walk": ("left", "right")}

import threat_lib as tl  # noqa: E402  (hp_falls: the hit rule)


def q3(v):
    v = [x for x in v if x is not None and not (isinstance(x, float) and math.isnan(x))]
    if not v:
        return "n 0"
    return f"n {len(v)} min {min(v):.2f} med {float(np.median(v)):.2f} max {max(v):.2f}"


# ---------------------------------------------------------------- the band's rule
def depth(mx, my, kind, x0, y0, side):
    x_0, x1, up, half, widen = BAND
    l, top, r, _ = BODY.get(int(kind), (-20.0, -40.0, 20.0, 0.0))
    d, dy = (mx - x0) * side, my - y0
    lo, hi = (d + l, d + r) if side > 0 else (d - r, d - l)
    if hi < x_0 or lo > x1:
        return -1e9
    h = half + widen * (min(hi, x1) - x_0)
    return min(dy + up + h, h - up - (dy + top))


# ---------------------------------------------------------------- the map
class Map:
    def __init__(self):
        self.g = Graph.for_map(MAP, ROOT / "assets" / "mcw", edges=False)
        g = self.g
        self.chain_ids = [int(c[0]) for c in g.chains]

    def node_at(self, x, y):
        p = self.g.place([x], [y])
        return int(p.node[0]), int(p.place[0])

    def floor_chains(self, node):
        i = self.g.index.get(int(node))
        if i is None or self.g.floor[i] < 0:
            return []
        f = self.g.floor[i]
        return [cid for k, cid in enumerate(self.chain_ids) if self.g.floor[k] == f]

    def ends(self, node):
        ch = self.floor_chains(node)
        if not ch:
            return None
        ix = [self.g.index[c] for c in ch]
        lo, hi = float(min(self.g.left[ix])), float(max(self.g.right[ix]))
        ol = bool(self.g.open_left[ix[int(np.argmin(self.g.left[ix]))]])
        orr = bool(self.g.open_right[ix[int(np.argmax(self.g.right[ix]))]])
        return lo, hi, ol, orr

    def surface(self, node, x):
        for c in self.floor_chains(node) or [node]:
            y = self.g.surface_y([c], [x])[0]
            if not math.isnan(y):
                return float(y)
        return float("nan")

    def slope(self, node, x):
        g = self.g
        ch = set(self.floor_chains(node) or [node])
        m = np.isin(g.seg_node, list(ch)) & (g.seg_x1 <= x) & (g.seg_x2 >= x) & (g.seg_x2 > g.seg_x1)
        k = np.flatnonzero(m)
        if not len(k):
            return float("nan")
        k = k[0]
        return float((g.seg_y2[k] - g.seg_y1[k]) / (g.seg_x2[k] - g.seg_x1[k]))


# ---------------------------------------------------------------- a run
class Run:
    def __init__(self, name):
        self.name, self.dir = name, RUNS / name
        T, us, xc, mobs, hp, hpm, ch, acts, held = [], [], [], [], [], [], [], [], []
        with open(self.dir / "ticks.jsonl", encoding="utf-8") as fh:
            for line in fh:
                r = json.loads(line)
                o, tm = r.get("obs") or {}, r.get("timings") or {}
                tr = tm.get("track") or {}
                u = tm.get("u") or {}
                T.append(o.get("t"))
                us.append(tr.get("us"))
                xc.append(tr.get("x_cast"))
                mobs.append([m for m in tr.get("mobs") or []])
                hp.append(o.get("hp_now")); hpm.append(o.get("hp_max"))
                c = [c for c in u.get("choices") or [] if c.get("goal") == "combat"]
                ch.append(c[-1] if c else None)
                acts.append([a for a in u.get("acts") or [] if a.get("goal") == "combat"])
                held.append(tm.get("held") or [])
        self.T = np.array(T, float)
        self.us, self.xc, self.mobs, self.hp, self.hpm = us, xc, mobs, hp, hpm
        self.ch, self.acts, self.held = ch, acts, held
        self.n = len(T)
        self.has_target = any(c is not None and "target" in c for c in ch)
        self.keys = [json.loads(x) for x in open(self.dir / "keys.jsonl", encoding="utf-8") if x.strip()]
        self.downs = defaultdict(list)
        for e in self.keys:
            if e["down"]:
                self.downs[e["key"]].append(e["t"])
        a = self.dir / "analyst"
        self.casts = json.loads((a / "casts.json").read_text(encoding="utf-8"))
        if isinstance(self.casts, dict):
            self.casts = self.casts["casts"]
        tp = a / "targets.json"
        self.targets = json.loads(tp.read_text(encoding="utf-8")) if tp.exists() else None
        # each mob id: tick index -> record
        self.by_id = defaultdict(dict)
        self.first, self.dying = {}, {}
        for i, ms in enumerate(mobs):
            for m in ms:
                self.by_id[m[0]][i] = m
                self.first.setdefault(m[0], i)
                if m[5] == "dying" and m[0] not in self.dying:
                    self.dying[m[0]] = self.T[i]
        hits, mis, costs = tl.hp_falls(self.T, hp, hpm, sorted(self.downs[KEYS["hp"]]),
                                       sorted(t for k in KEYS["buff"] for t in self.downs[k]))
        self.hits, self.mis, self.costs = hits, mis, costs
        self.walk_ev = sorted((e["t"], e["key"], e["down"]) for e in self.keys if e["key"] in KEYS["walk"])

    def at(self, t):
        return max(0, min(self.n - 1, bisect.bisect_right(self.T, t) - 1))

    def walk_down(self, t):
        st = {}
        for tt, k, d in self.walk_ev:
            if tt > t:
                break
            st[k] = d
        return [k for k, d in st.items() if d]

    def jump_before(self, t, win=0.9):
        js = self.downs[KEYS["jump"]]
        j = bisect.bisect_right(js, t) - 1
        return j >= 0 and t - js[j] <= win

    def mob(self, mid, i):
        return self.by_id.get(mid, {}).get(i)

    def gap(self, i, m):
        u = self.us[i]
        if not u or u[0] is None or m is None:
            return None
        x = u[0]
        lo, hi = m[2] - m[4], m[2] + m[4]
        return 0.0 if lo <= x <= hi else (lo - x if x < lo else x - hi)

    def at_height(self, i, m):
        u = self.us[i]
        return bool(u) and u[1] is not None and abs(m[3] - u[1]) <= TOUCH_DY

    def floor_y(self, i):
        """Our floor's y: our feet's y standing, else the last standing y within 1 s."""
        k = i
        while k > 0 and self.T[i] - self.T[k] < 1.0:
            u = self.us[k]
            if u and u[2] == "stand":
                return u[1]
            k -= 1
        u = self.us[i]
        return u[1] if u else None

    def hit_casts(self, mid):
        """(t, hit) of the casts aimed at mob id (targets.json; None: not logged)."""
        if self.targets is None:
            return None
        return [(c["t"], bool(c.get("hit"))) for c in self.targets if c.get("target") == mid]

    def casts_left(self, mid, t):
        """Reacted casts at mid at or after t until its dying (died: the count; else None + the count so far)."""
        hc = self.hit_casts(mid)
        if hc is None:
            return None, None, None
        before = sum(1 for tt, h in hc if tt < t and h)
        d = self.dying.get(mid)
        after = sum(1 for tt, h in hc if tt >= t and h and (d is None or tt <= d + 0.1))
        return before, (after if d is not None else None), d


def opts_of(c):
    if not c:
        return None
    return [o["name"] for o in c.get("options") or []]


def short(name):
    return (name.replace("moving jump-shot", "mJS").replace("jump-shot in place", "JS").replace("backward jump-shot", "bJS")
            .replace("ground shot", "GS").replace("approach", "appr").replace(" left", "<").replace(" right", ">"))


# ---------------------------------------------------------------- who closed the gap
def closing(R, M, mid, ic):
    """The closing window to tick ic for mob mid (the module's text)."""
    i0 = ic
    first_in = None
    k = ic
    while k > 0 and R.T[ic] - R.T[k - 1] <= LOOK_BACK:
        k -= 1
        m = R.mob(mid, k)
        if m is None:
            first_in = k + 1
            break
        g = R.gap(k, m)
        if g is not None and g >= FAR_PX:
            i0 = k
            break
        i0 = k
    m0, mc = R.mob(mid, i0), R.mob(mid, ic)
    u0, uc = R.us[i0], R.us[ic]
    if not (m0 and mc and u0 and uc and u0[0] is not None and uc[0] is not None):
        return {"who": "unknown"}
    s0 = 1 if m0[2] >= u0[0] else -1
    sh = Counter()
    knocks = [h["t"] for h in R.hits]
    air_start = None
    flipped = False
    for k in range(i0, ic):
        a, b = R.us[k], R.us[k + 1]
        if not (a and b and a[0] is not None and b[0] is not None):
            continue
        dx = s0 * (b[0] - a[0])
        if a[2] == "air" or b[2] == "air":
            if air_start is None or (k > 0 and R.us[k - 1] and R.us[k - 1][2] != "air" and a[2] != "air"):
                air_start = R.T[k + 1]          # the first air tick (the key can follow the last stand tick)
            if R.jump_before(air_start, 0.9):
                cat = "hop"
            elif any(0 <= air_start - h <= 0.4 for h in knocks):
                cat = "knock"
            else:
                cat = "fall"
        else:
            air_start = None
            cat = "walk" if R.walk_down(R.T[k]) else ("rope" if a[2] == "rope" else "slide")
        sh[cat] += dx
        mk = R.mob(mid, k + 1)
        if mk and b[0] is not None and (1 if mk[2] >= b[0] else -1) != s0:
            flipped = True
    sh["mob"] = -s0 * (mc[2] - m0[2])
    g0 = R.gap(i0, m0)
    born = R.first.get(mid)
    spawn = born is not None and born >= i0 and R.T[ic] - R.T[born] <= LOOK_BACK and (R.gap(born, R.mob(mid, born)) or 0) < FAR_PX
    pos = {k: v for k, v in sh.items() if v > 0}
    who = max(pos, key=pos.get) if pos else "none"
    if spawn:
        who = "spawn"
    return {"who": who, "t0": round(float(R.T[i0]), 2), "gap0": None if g0 is None else round(g0, 1),
            "shares": {k: round(v, 1) for k, v in sh.items() if abs(v) >= 0.5}, "passed": bool(flipped), "s0": s0,
            "first_seen_in_window": first_in is not None or spawn}


def mob_speed(R, mid, i, win=0.5):
    """Signed x speed of mob mid over [t - win, t] (px/s), None if not enough sightings."""
    pts = [(R.T[k], R.mob(mid, k)[2]) for k in range(max(0, R.at(R.T[i] - win)), i + 1) if R.mob(mid, k) and R.mob(mid, k)[6]]
    if len(pts) < 2 or pts[-1][0] - pts[0][0] < 0.15:
        return None
    return (pts[-1][1] - pts[0][1]) / (pts[-1][0] - pts[0][0])


def decisions(R, i0, i1):
    out, last = [], None
    for k in range(i0, i1 + 1):
        c = R.ch[k]
        key = None if c is None else (c.get("chosen"), tuple(opts_of(c)), c.get("target"))
        if (c is not None and key != last) or R.acts[k]:
            out.append({"t": round(float(R.T[k]), 2), "opts": [short(o) for o in opts_of(c) or []],
                        "chosen": short(c["chosen"]) if c else None, "target": c.get("target") if c else None,
                        "acts": [a.get("act") + (f"/{a.get('side')}" if a.get("side") is not None else "") for a in R.acts[k]]})
        if c is not None:
            last = key
    return out


# ---------------------------------------------------------------- question 1
def hit_rows(R, M):
    rows = []
    for h in R.hits:
        tf = h["t"]
        ia, ib = R.at(tf - HIT_LOOK_S), R.at(tf)
        best = None
        for k in range(ia, ib + 1):
            for m in R.mobs[k]:
                if m[5] not in ALIVE or not R.at_height(k, m):
                    continue
                g = R.gap(k, m)
                if g is not None and (best is None or g < best[0]):
                    best = (g, m[0], k)
        row = {"t": round(tf, 2), "hp": [h["before"], h["after"]], "share": h.get("share")}
        if best is None or best[0] > TOUCH_GAP:
            row["toucher"] = None
            row["min_gap"] = None if best is None else round(best[0], 1)
            rows.append(row)
            continue
        mid = best[1]
        # contact = first tick of the last approach with gap <= 5 (search back from the best tick)
        ic = best[2]
        k = ic
        while k > 0 and R.mob(mid, k - 1) is not None and (R.gap(k - 1, R.mob(mid, k - 1)) or 99) <= 5.0:
            k -= 1
        if (R.gap(k, R.mob(mid, k)) or 99) <= 5.0:
            ic = k
        m = R.mob(mid, ic)
        u = R.us[ic]
        node, _ = M.node_at(u[0], u[1])
        ends = M.ends(node)
        sl = M.slope(node, u[0])
        cl = closing(R, M, mid, ic)
        i4 = R.at(R.T[ic] - 4.0)
        # timeline every ~0.2 s
        tl_rows = []
        k = i4
        while k <= ib:
            mk, uk = R.mob(mid, k), R.us[k]
            tl_rows.append([round(float(R.T[k]), 2), None if not uk else uk[0], None if not uk else uk[1],
                            None if not uk else uk[2], None if mk is None else mk[2], None if mk is None else mk[3],
                            None if mk is None else (R.gap(k, mk) if R.gap(k, mk) is None else round(R.gap(k, mk), 1)),
                            None if mk is None else mk[6], "+".join(R.held[k])])
            k += 6
        dec = decisions(R, i4, ib)
        # the toucher a target? casts it still needed
        tgt_choices = [d for d in dec if d["target"] == mid]
        b, a, dd = R.casts_left(mid, R.T[ic])
        unseen = sum(1 for k in range(R.at(R.T[ic] - 1.0), ic + 1) if R.mob(mid, k) is not None and not R.mob(mid, k)[6])
        ticks1 = sum(1 for k in range(R.at(R.T[ic] - 1.0), ic + 1) if R.mob(mid, k) is not None)
        # free decisions inside the closing window, early enough to step away; the room away from the mob
        tw0 = cl.get("t0", R.T[i4]) if cl.get("t0") is not None else R.T[i4]
        free = [k for k in range(R.at(tw0), ic + 1) if R.ch[k] is not None and R.T[ic] - R.T[k] >= REACT_S]
        side_away = -1 if m[2] >= u[0] else 1
        vm = mob_speed(R, mid, ic)
        toward = None if vm is None else -(1 if m[2] >= u[0] else -1) * vm   # + = toward us
        room = None
        if ends:
            room = (u[0] - ends[0]) if side_away < 0 else (ends[1] - u[0])
        offered_shot = [d for d in dec if any(o not in ("wait",) and not o.startswith("appr") for o in d["opts"])]
        # the act that launched the air move of the closing (a hop's own decision)
        launch = None
        if cl.get("who") == "hop":
            js = [x for x in R.downs[KEYS["jump"]] if tw0 - 0.9 <= x <= R.T[ic]]
            if js:
                ka = R.at(js[0])
                prev = [d for d in dec if d["t"] <= js[0] + 1e-6 and d["acts"]]
                launch = prev[-1] if prev else None
        verdict = []
        sh = cl.get("shares", {})
        if cl.get("who") == "hop":
            other = sum(v for k2, v in sh.items() if k2 != "hop")
            left = (cl.get("gap0") or 0) - other
            if left > TOUCH_GAP_AVOID:
                verdict.append("NO-HOP: avoided at that moment (gap kept without the hop's travel "
                               f"{left:.0f} px" + (f"; the mob closing at {toward:.0f} px/s covers it in "
                               f"{left / toward:.1f} s" if toward and toward > 5 else "; the mob not closing") + ")")
            else:
                verdict.append(f"no-hop: not enough (the other shares close it: gap left {left:.0f} px)")
        if free and room is not None and room >= ROOM_PX and (toward is None or toward < WALK):
            verdict.append(f"STEP-AWAY: possible (free decisions {len(free)} ticks from {R.T[free[0]]:.2f}, the last "
                           f"{R.T[ic] - R.T[free[-1]]:.2f} s before the contact; room {room:.0f} px away)")
        elif not free:
            verdict.append("step-away: no free decision >= 0.2 s before the contact in the window")
        elif room is not None and room < ROOM_PX:
            verdict.append(f"step-away: no room ({room:.0f} px)")
        # a shot at it offered >= FLIGHT_S before the contact with at most one reacted cast left from that decision on
        hc = R.hit_casts(mid)
        kill = []
        for d in dec:
            if R.T[ic] - d["t"] < FLIGHT_S or d["target"] != mid:
                continue
            if not any(not o.startswith("appr") and o != "wait" for o in d["opts"]):
                continue
            if hc is None or dd is None:
                continue
            left_at = sum(1 for tt, hh in hc if tt >= d["t"] and hh and tt <= dd + 0.1)
            kill.append((d["t"], left_at, d["chosen"]))
        if any(x[1] <= 1 for x in kill):
            verdict.append(f"SHOT: a killing shot offered >= {FLIGHT_S} s before (decision, casts left, chosen) {kill}")
        elif kill:
            verdict.append(f"shot: offered at it, not a kill (decision, casts left, chosen) {kill}")
        elif offered_shot:
            verdict.append("shot: shots offered in the 4 s, none at the toucher >= 0.5 s before")
        else:
            verdict.append("shot: none offered in the 4 s")
        row.update({
            "toucher": mid, "kind": NAMES.get(m[1], m[1]), "contact_t": round(float(R.T[ic]), 2),
            "us": [u[0], u[1], u[2], u[3]], "mob": [m[2], m[3]], "dx": round(m[2] - u[0], 1),
            "surface": "slope" if abs(sl) > 0.05 else "flat", "slope": None if math.isnan(sl) else round(sl, 2),
            "floor": ends, "room_away": None if room is None else round(room, 0), "mob_toward_px_s": None if toward is None else round(toward, 0),
            "seen_1s": f"{ticks1 - unseen}/{ticks1}", "closing": cl,
            "target_in_window": bool(tgt_choices) if R.has_target else None, "casts_hit_before": b, "casts_left_after": a, "died_t": dd,
            "free_ticks_in_window": len(free), "launch": launch,
            "any_shot_offered_in_4s": len(offered_shot), "verdict": verdict,
            "decisions": dec, "timeline": tl_rows})
        rows.append(row)
    return rows


# ---------------------------------------------------------------- question 2
def close_episodes(R, M):
    eps = {}
    out = []
    hit_t = [h["t"] for h in R.hits]
    for i in range(R.n):
        for m in R.mobs[i]:
            if m[5] not in ALIVE or not R.at_height(i, m):
                continue
            g = R.gap(i, m)
            if g is None or g > CLOSE_PX:
                continue
            e = eps.get(m[0])
            if e and R.T[i] - R.T[e["i1"]] <= JOIN_S:
                e["i1"] = i
                e["min"] = min(e["min"], g)
            else:
                if e:
                    out.append(e)
                eps[m[0]] = {"mid": m[0], "kind": m[1], "i0": i, "i1": i, "min": g}
    out += list(eps.values())
    rows = []
    for e in sorted(out, key=lambda e: e["i0"]):
        t0, t1 = R.T[e["i0"]], R.T[e["i1"]]
        if any(t0 - 0.35 <= h <= t1 + 0.5 for h in hit_t):
            continue
        cl = closing(R, M, e["mid"], e["i0"])
        u = R.us[e["i0"]]
        node, _ = M.node_at(u[0], u[1])
        sl = M.slope(node, u[0])
        d = R.dying.get(e["mid"])
        rows.append({"mid": e["mid"], "kind": NAMES.get(e["kind"], e["kind"]), "t0": round(float(t0), 2),
                     "t1": round(float(t1), 2), "dur": round(float(t1 - t0), 2), "min_gap": round(e["min"], 1),
                     "who": cl.get("who"), "passed": bool(cl.get("passed")), "shares": cl.get("shares"),
                     "surface": "slope" if abs(sl) > 0.05 else "flat",
                     "survived": bool(not (d is not None and t0 - 0.1 <= d <= t1 + 0.1)),
                     "dying_in_1s": bool(d is not None and t1 < d <= t1 + 1.0),
                     "us_place": u[2], "frame_n": e["i0"] + 1})
    return rows


# ---------------------------------------------------------------- question 3
def shot_from(M, node, x0, side, mob, others):
    """(ground, jump) offered on `mob` (kind, x, y) from x0 on node's floor toward side."""
    ys = M.surface(node, x0)
    if math.isnan(ys):
        return False, False
    k, mx, my = mob
    if (mx - x0) * side < 0:
        return False, False
    g = depth(mx, my, k, x0, ys, side) >= 0
    if g:
        for ox, oy in others:
            if LEVEL[0] <= oy - ys <= LEVEL[1] and PUNCH_LO <= (ox - x0) * side <= PUNCH_HI:
                g = False
                break
    j = depth(mx, my, k, x0, ys - RISE, side) >= 0
    return g, j


def nearest_zone_mob(R, i):
    u = R.us[i]
    if not u or u[0] is None or u[2] != "stand":
        return None
    best = None
    for m in R.mobs[i]:
        if m[5] not in ALIVE or not m[6]:
            continue
        if not (LEVEL[0] <= m[3] - u[1] <= LEVEL[1]):
            continue
        d = m[2] - u[0]
        if abs(d) > max(-PUNCH_LO, PUNCH_HI):
            continue
        # in the zone of the side it is on: ahead within PUNCH_HI; behind within PUNCH_LO for the side we face
        if best is None or abs(d) < abs(best[2] - u[0]):
            best = m
    return best


def dead_zone(R, M):
    eps, cur = [], None
    for i in range(R.n):
        c = R.ch[i]
        ok = c is not None and opts_of(c) == ["wait"]
        m = nearest_zone_mob(R, i) if ok else None
        if m is not None:
            if cur and R.T[i] - R.T[cur["i1"]] <= 0.1 + 1e-6:
                cur["i1"] = i
                cur["mids"][m[0]] += 1
            else:
                cur = {"i0": i, "i1": i, "mids": Counter({m[0]: 1})}
                eps.append(cur)
    rows = []
    atk = R.downs[KEYS["attack"]]
    for e in eps:
        i0, i1 = e["i0"], e["i1"]
        dur = R.T[i1] - R.T[i0]
        if dur < 0.5:
            continue
        mid = e["mids"].most_common(1)[0][0]
        m, u = R.mob(mid, i0), R.us[i0]
        cl = closing(R, M, mid, i0)
        node, _ = M.node_at(u[0], u[1])
        ends = M.ends(node)
        # how it ended
        j = i1 + 1
        end = "run end"
        if j < R.n:
            tj = R.T[j]
            mj = R.mob(mid, j)
            uj = R.us[j]
            casts = [a for a in atk if R.T[i1] < a <= tj + 0.05]
            hits = [h["t"] for h in R.hits if R.T[i1] - 0.1 < h["t"] <= tj + 0.4]
            if hits:
                end = "a hit on us"
            elif casts or R.acts[j] or R.acts[i1]:
                acts = [a.get("act") for a in R.acts[j] + R.acts[i1]]
                end = "cast" if casts else f"act {acts}"
            elif mj is None or mj[5] not in ALIVE:
                end = "mob dying / gone" if R.dying.get(mid) and R.dying[mid] <= tj + 0.2 else "mob lost"
            elif uj and uj[2] != "stand":
                end = "we left the ground"
            elif uj and abs(mj[2] - uj[0]) > max(-PUNCH_LO, PUNCH_HI) - 1:
                end = f"mob walked out (dx {mj[2] - uj[0]:+.0f})"
            elif R.ch[j] is not None and opts_of(R.ch[j]) != ["wait"]:
                end = "shot offered: " + ",".join(short(o) for o in opts_of(R.ch[j]) if o != "wait")
            elif R.ch[j] is None:
                end = "no decision logged (body busy)"
            else:
                end = "other mob nearest / out of level"
        nxt = next((a for a in atk if a > R.T[i0]), None)
        happened = None if nxt is None else nxt - R.T[i0]
        vm = mob_speed(R, mid, min(R.n - 1, R.at(R.T[i0] + 0.5)), 0.5)
        dx0 = m[2] - u[0]
        away = -1 if dx0 > 0 else 1
        if dx0 == 0 and ends:
            away = -1 if (u[0] - ends[0]) > (ends[1] - u[0]) else 1
        room = None if not ends else ((u[0] - ends[0]) if away < 0 else (ends[1] - u[0]))
        others = [(o[2], o[3]) for o in R.mobs[i0] if o[5] in ALIVE and o[0] != mid]
        others_all = others + []
        best = None
        for step in range(0, 400, 2):            # px walked before the release
            tr = REACT_S + step / WALK
            tstop = tr + SLIDE_S
            xs = u[0] + away * (step + SLIDE_PX)
            if ends and not (ends[0] + 2 <= xs <= ends[1] - 2):
                break
            found = []
            # the shot back at the mob is a TURNING one (we walked away, so we face away): its own turn tap walks us
            # TURN[kind][1] px back toward it and its key comes TURN[kind][0] s after the decision (this run's
            # turned shots from a free body: analyst/forecast.json, medians)
            for kind_, (lead, back) in TURN.items():
                tk = tstop + lead
                mx = m[2] + (vm or 0.0) * tk
                ny = M.surface(node, mx)
                my = ny if (not math.isnan(ny) and abs(ny - m[3]) < 25) else m[3]
                side = 1 if mx >= xs else -1
                xk = xs + side * back
                ox = [(x + 0.0, y) for x, y in others_all] + [(mx, my)]
                g, jj = shot_from(M, node, xk, side, (m[1], mx, my), ox)
                if (kind_ == "ground" and g) or (kind_ == "jump in place" and jj):
                    found.append((tk, kind_))
            if found:
                tk, kind_ = min(found)
                best = {"walk_px": step + SLIDE_PX, "t": round(tk, 2), "stop_t": round(tstop, 2), "shot": kind_}
                break
        sl = M.slope(node, u[0])
        # the band's rule from where we stand, on the stretch's ticks: is there a shot at THIS mob (toward its side,
        # no turn walk)? geometric = no tick of the stretch has one; else the brain's wait had another cause
        geo = 0
        for k in range(i0, i1 + 1):
            mk, uk = R.mob(mid, k), R.us[k]
            if mk is None or not uk:
                continue
            sd = 1 if mk[2] >= uk[0] else -1
            nk, _ = M.node_at(uk[0], uk[1])
            g_, j_ = shot_from(M, nk, uk[0], sd, (mk[1], mk[2], mk[3]),
                               [(o[2], o[3]) for o in R.mobs[k] if o[5] in ALIVE])
            geo += bool(g_ or j_)
        rows.append({"rule_shot_ticks": geo, "ticks": i1 - i0 + 1,
                     "t0": round(float(R.T[i0]), 2), "t1": round(float(R.T[i1]), 2), "dur": round(float(dur), 2),
                     "mid": mid, "kind": NAMES.get(m[1], m[1]), "dx0": round(dx0, 0), "dy0": round(m[3] - u[1], 0),
                     "mob_vx": None if vm is None else round(vm, 0), "began": cl.get("who"), "shares": cl.get("shares"),
                     "ended": end, "us": [u[0], u[1]], "surface": "slope" if abs(sl) > 0.05 else "flat",
                     "slope": None if math.isnan(sl) else round(sl, 2),
                     "room_left": None if not ends else round(u[0] - ends[0]), "room_right": None if not ends else round(ends[1] - u[0]),
                     "open_ends": None if not ends else [ends[2], ends[3]], "away": away, "room_away": room,
                     "step": best, "happened_s": None if happened is None else round(happened, 2),
                     "saved_s": None if (best is None or happened is None) else round(happened - best["t"], 2),
                     "frame_n": i0 + 1})
    return rows


# ---------------------------------------------------------------- question 4
def ranges(xs, flags):
    out, start = [], None
    for x, f in zip(xs, flags):
        if f and start is None:
            start = x
        if not f and start is not None:
            out.append((start, prev))
            start = None
        prev = x
    if start is not None:
        out.append((start, prev))
    return out


def slope_case(R, M, mid, ta, tb, every=0.5):
    out = []
    t = ta
    while t <= tb + 1e-6:
        i = R.at(t)
        m, u = R.mob(mid, i), R.us[i]
        if m is None or not u or u[0] is None:
            out.append({"t": round(t, 2), "missing": True})
            t += every
            continue
        fy = R.floor_y(i)
        node, _ = M.node_at(u[0], u[1])
        mnode, mpl = M.node_at(m[2], m[3])
        ys_us, ys_m = M.surface(node, u[0]), M.surface(node, m[2])
        others = [(o[2], o[3]) for o in R.mobs[i] if o[5] in ALIVE] if True else []
        xs = list(range(int(u[0]) - 250, int(u[0]) + 251, 2))
        ends = M.ends(node)
        gs, js = [], []
        for x0 in xs:
            if ends and not (ends[0] <= x0 <= ends[1]):
                gs.append(False); js.append(False)
                continue
            side = 1 if m[2] >= x0 else -1
            g, j = shot_from(M, node, x0, side, (m[1], m[2], m[3]), others)
            gs.append(g); js.append(j)
        c = R.ch[i]
        out.append({"t": round(float(R.T[i]), 2), "us": [u[0], u[1], u[2]], "surf_us": round(ys_us, 1),
                    "slope_us": round(M.slope(node, u[0]), 2), "mob": [m[2], m[3], m[5], m[6]],
                    "surf_at_mob_x": round(ys_m, 1), "slope_mob": round(M.slope(node, m[2]), 2),
                    "mob_node_same_floor": int(mnode) in M.floor_chains(node), "dx": round(m[2] - u[0]),
                    "dy": round(m[3] - u[1]), "ground_x": ranges(xs, gs), "jump_x": ranges(xs, js),
                    "offered": [short(o) for o in opts_of(c) or []], "chosen": short(c["chosen"]) if c else None,
                    "held": "+".join(R.held[i])})
        t += every
    return out


def validate(R, M):
    """The band's rule here against the brain's own offers: ticks standing, x_cast = our x, 'wait' among the options
    (no approach under way), no attack key-down in the 1.2 s before (no star in flight), the side we face only (no turn
    walk). Per shot kind: (brain offered, rule says) counts."""
    atk = R.downs[KEYS["attack"]]
    cnt = {"GS": Counter(), "JS": Counter()}
    bad = []
    for i in range(R.n):
        c, u = R.ch[i], R.us[i]
        if c is None or not u or u[2] != "stand" or R.xc[i] is None or abs(R.xc[i] - u[0]) > 0.5:
            continue
        op = opts_of(c)
        if "wait" not in op:
            continue
        j = bisect.bisect_right(atk, R.T[i]) - 1
        if j >= 0 and R.T[i] - atk[j] < 1.2:
            continue
        side = u[3]
        if side not in (-1, 1):
            continue
        sn = "left" if side < 0 else "right"
        node, _ = M.node_at(u[0], u[1])
        alive = [m for m in R.mobs[i] if m[5] in ALIVE and m[6]]
        others = [(m[2], m[3]) for m in R.mobs[i] if m[5] in ALIVE]
        rg = rj = False
        for m in alive:
            if (m[2] - u[0]) * side < 0:
                continue
            g, jj = shot_from(M, node, u[0], side, (m[1], m[2], m[3]), others)
            rg |= g
            rj |= jj
        bg, bj = f"ground shot {sn}" in op, f"jump-shot in place {sn}" in op
        cnt["GS"][(bg, rg)] += 1
        cnt["JS"][(bj, rj)] += 1
        if bg != rg or bj != rj:
            bad.append((round(float(R.T[i]), 2), "GS", bg, rg, "JS", bj, rj))
    return {k: {f"brain {a}/rule {b}": n for (a, b), n in v.items()} for k, v in cnt.items()}, bad


SLOPES = {"utility_step2b1b_2":[(28, 134.8, 157.5), (86, 554.7, 557.1), (72, 446.0, 457.0)]}


# ---------------------------------------------------------------- printing
def write(name, R, hits, close, dz, slopes, chord):
    d = OUT / name
    d.mkdir(parents=True, exist_ok=True)
    L = [f"{name}: {R.n} ticks, {R.T[-1] - R.T[0]:.0f} s; hits {len(R.hits)} (misreads {len(R.mis)}, costs "
         f"{len(R.costs)}); chord offset (attack key - jump key, s) {chord}"]
    for h in hits:
        if h.get("toucher") is None:
            L.append(f"\nHIT {h['t']:.2f} HP {h['hp']} : NO TOUCHER within {TOUCH_GAP} px (min gap {h.get('min_gap')})")
            continue
        cl = h["closing"]
        L.append(f"\nHIT {h['t']:.2f} HP {h['hp'][0]}->{h['hp'][1]} toucher {h['toucher']} {h['kind']} contact "
                 f"{h['contact_t']} us {h['us']} mob {h['mob']} dx {h['dx']} {h['surface']} (slope {h['slope']}) "
                 f"seen {h['seen_1s']} in the last 1 s")
        L.append(f"   closed by {cl.get('who')} (window from {cl.get('t0')}, gap then {cl.get('gap0')}; shares toward "
                 f"it px {cl.get('shares')}; passed {cl.get('passed')}); mob toward us {h['mob_toward_px_s']} px/s")
        L.append(f"   target in the window {h['target_in_window']}; its reacted casts before {h['casts_hit_before']}, "
                 f"after until death {h['casts_left_after']} (died {h['died_t']}); free ticks in the window "
                 f"{h['free_ticks_in_window']}; room away {h['room_away']} px; floor {h['floor']}; the hop's decision {h['launch']}")
        L.append(f"   VERDICT: {' | '.join(h['verdict'])}")
        for dd in h["decisions"]:
            L.append(f"     dec {dd['t']:7.2f} chosen {dd['chosen']} tgt {dd['target']} acts {dd['acts']} opts {dd['opts']}")
        for r in h["timeline"]:
            L.append(f"     tl {r[0]:7.2f} us {r[1]},{r[2]} {r[3]} mob {r[4]},{r[5]} gap {r[6]} seen {r[7]} held {r[8]}")
    (d / "hits.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    C = [f"{name}: close episodes (alive mob at touch height, body gap <= {CLOSE_PX} px, no hit): {len(close)}"]
    C.append(f"  by who closed: {dict(Counter(r['who'] for r in close))}")
    C.append(f"  survived {sum(r['survived'] for r in close)}; flat / slope {dict(Counter(r['surface'] for r in close))}")
    C.append(f"  durations {q3([r['dur'] for r in close])}; min gaps {q3([r['min_gap'] for r in close])}")
    C.append(f"  passed (side flipped) {sum(bool(r['passed']) for r in close)}")
    for r in close:
        C.append(f"  {r['t0']:7.2f}-{r['t1']:7.2f} {r['dur']:5.2f}s mob {r['mid']:3} {r['kind']:<10} min gap {r['min_gap']:5.1f} "
                 f"who {r['who']:<6} passed {r['passed']!s:<5} {r['surface']:<5} survived {r['survived']} us {r['us_place']} "
                 f"frame {r['frame_n']} shares {r['shares']}")
    (d / "close.txt").write_text("\n".join(C) + "\n", encoding="utf-8")
    Z = [f"{name}: dead-zone stretches >= 0.5 s with only 'wait' offered: {len(dz)}, {sum(r['dur'] for r in dz):.1f} s"]
    Z.append(f"  durations {q3([r['dur'] for r in dz])}")
    Z.append(f"  began {dict(Counter(r['began'] for r in dz))}; ended {dict(Counter(r['ended'].split(' (')[0].split(':')[0] for r in dz))}")
    sv = [r["saved_s"] for r in dz if r["saved_s"] is not None]
    Z.append(f"  saved by the step away (s; + = quicker): {q3(sv)}; quicker in {sum(1 for x in sv if x > 0)} of {len(sv)}; "
             f"no step position found {sum(1 for r in dz if r['step'] is None)}")
    for r in dz:
        Z.append(f"  {r['t0']:7.2f}-{r['t1']:7.2f} {r['dur']:5.2f}s mob {r['mid']} {r['kind']} dx {r['dx0']:+.0f} dy {r['dy0']:+.0f} "
                 f"vx {r['mob_vx']} {r['surface']}({r['slope']}) began {r['began']} {r['shares']} | ended {r['ended']} | room L "
                 f"{r['room_left']} R {r['room_right']} open {r['open_ends']} | step {r['step']} happened {r['happened_s']} "
                 f"saved {r['saved_s']} | rule shot ticks {r['rule_shot_ticks']}/{r['ticks']} | frame {r['frame_n']}")
    (d / "deadzone.txt").write_text("\n".join(Z) + "\n", encoding="utf-8")
    if slopes:
        S = []
        for (mid, ta, tb), rows in slopes.items():
            S.append(f"\nSLOPE CASE mob {mid} {ta}-{tb} (rise {RISE:.1f} px at the chord's offset {OFF_S} s)")
            for r in rows:
                if r.get("missing"):
                    S.append(f"   {r['t']:7.2f} (mob or us not in the track)")
                    continue
                S.append(f"   {r['t']:7.2f} us {r['us']} surf {r['surf_us']} slope {r['slope_us']} | mob {r['mob']} surf(x) "
                         f"{r['surf_at_mob_x']} slope {r['slope_mob']} same floor {r['mob_node_same_floor']} dx {r['dx']} dy {r['dy']}"
                         f" | offered {r['offered']} chosen {r['chosen']} held {r['held']}")
                S.append(f"            ground from x {r['ground_x']}  jump-in-place from x {r['jump_x']}")
        (d / "slopes.txt").write_text("\n".join(S) + "\n", encoding="utf-8")
    json.dump({"hits": hits, "close": close, "deadzone": dz,
               "slopes": {f"{k[0]}_{k[1]}": v for k, v in (slopes or {}).items()}},
              open(d / "incidents.json", "w", encoding="utf-8"), indent=1, default=str)
    print("\n".join(L[:1]))
    print("\n".join(C[:6]))
    print("\n".join(Z[:5]))


def chord_offsets(R):
    js, at = sorted(R.downs[KEYS["jump"]]), sorted(R.downs[KEYS["attack"]])
    v = []
    for a in at:
        j = bisect.bisect_right(js, a) - 1
        if j >= 0 and 0 <= a - js[j] <= 0.3:
            v.append(a - js[j])
    return q3(v)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="*", default=list(DEFAULT))
    a = ap.parse_args()
    M = Map()
    for name in a.runs:
        R = Run(name)
        hits = hit_rows(R, M)
        close = close_episodes(R, M)
        dz = dead_zone(R, M)
        slopes = {s: slope_case(R, M, *s) for s in SLOPES.get(name, [])}
        write(name, R, hits, close, dz, slopes, chord_offsets(R))


if __name__ == "__main__":
    main()
