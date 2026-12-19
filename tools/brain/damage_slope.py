"""PLAN-damage, measurement: WHICH MOBS A THROW (Lucky Seven) HITS WHEN WE AND THE MOB STAND AT DIFFERENT HEIGHTS ON
SLOPES. Reads stored files only (kept replays, the bot runs' ticks.jsonl, the drawn-number pickles); no GPU, no game.
Nothing here is a design: it grades shapes against the game's outcomes.

    python tools/brain/damage_slope.py build --label NAME [--caps CAP ...] [--no-default]
        -> OUT/NAME/casts.pkl (every cast with its geometry at several moments), OUT/NAME/build.txt (outcome checks)
    python tools/brain/damage_slope.py grade --label NAME [--fit-from LABEL | LABEL/fit_TAG.json] [--tag TAG]
        -> OUT/NAME/table.tsv (question 1: a cast a row), OUT/NAME/grade.txt (questions 2-3), OUT/NAME/fit.json,
           OUT/NAME/map_dxdy.png (question 2), OUT/NAME/disputed.json (the casts the variants disagree on)
    python tools/brain/damage_slope_sheet.py ...   (the by-eye sheets: its own docstring)

  A NEW CAPTURE (e.g. the `star-shape` footage), graded by the same definitions and by the variants fitted here:
    python tools/brain/damage_slope_look.py CAP
    python tools/brain/damage_slope.py build --label CAP_ --caps CAP --no-default
    python tools/brain/damage_slope.py grade --label CAP_ --fit-from base
  (OUT/<label>/ must not exist: nothing is ever overwritten.)

OUT = CORPUS/work/utility-plan/damage/slope. Map: each source's own (the bot runs and both user captures: Perion Street
Corner 10004040; the pairs: their stays' maps).

THE SOURCES (--no-default leaves out all but --caps)
  user captures   20261213_101643_2#0 (the jump-shot-distance recording: platforms, few slopes) and 20261211_224146_1#0
                  (the slope recording), + any --caps. A CAST = an attack-key (`space`) key-down (held re-casts left
                  out: no key-down). Our feet, the mobs (shadow tracker: id, kind, x, y, state), the camera and MP from
                  the kept replay (capload.Cap, cache off: nothing written under amend/). Drawn numbers: step2b1's
                  lines pickle for the first, OUT/<cap>_lines.pkl (damage_slope_look.py) for any other.
  bot runs        runs/v2/utility_step2, _step2b, _step2a, _step2b1 (casts graded in 2b-0), _step2b1b, _step2b1b_2 (new
                  here). A CAST = a row of the run's analyst/casts.json (its t = the attack key-down; a held re-cast
                  at its MP step). Geometry from ticks.jsonl (close_bot.Ticks); numbers: step2b1/<run>_lines.pkl or the
                  run's analyst/lines.pkl. The brain's own target (analyst/targets.json) where the run logged it.
  pairs           step2b0/cases.pkl's stored M1b pairs (5 captures, hits only; their snapshots as stored - no mob
                  walk, moments only up to 0.30 s).
FACING f  user captures: the last left / right key-down before the cast; bot: casts.json's side.
SHOT KIND  ground / jump (a jump key-down `shift` 0-0.35 s before) / chord (a jump key-down 0.01-0.30 s after) / held
  (bot: casts.json). PLACE at the band's moment: "air" when our feet are > 4 px above the floor under us, else "stand"
  (geometric, the same for every source - utility_step2 logged no place).
THE OUTCOME (one definition for user captures and bot runs; checked against the 2b-0 / close_casts outcomes in
  build.txt):
  mp       an MP step of 7-9 within 0.45 s after the cast (a star thrown). No MP step: left out (punch, swallowed).
  birth    a red drawn line (close_look.lines; width <= 60 px: not a MISS) not seen in the previous 0.15 s within 12 px
           sideways and -3..+15 px lower (a line rises), and seen again 0.05-0.2 s later within 14 px sideways and
           -2..+25 px higher (a number stays ~0.75 s; the flying star, red with a white rim, moves on and is no
           birth - without this check the label `base` counted it: 40 of the recording's 74 overs became hits);
           born OVER a live mob's head: its centre within 50 px of the
           mob's centre on screen, its bottom 30-110 px above the mob's top (close_bot.numbers' window).
  hit      a birth over some mob 0.25-1.1 s after the key-down AND on the throw's flight line for that mob: 0.455 s +
           1.36 ms a px of its |centre dx| at the key-down, -0.16..+0.28 s (2b-0's strict rule). The hit mob = that mob;
           when several mobs have one: the brain's target (bot runs that log it), else the nearest with its centre in
           front, else the earliest birth (label v2 took the earliest: 9 "hits" on snails 250-360 px above us).
  unclear  births over a mob in the window, none on its flight line (another star's number): left out.
  hit-trk  no birth, but the tracker saw a mob turn hit / dying 0.2-1.2 s after (that mob) - a hit by the tracker only;
           graded apart, as hits, flagged.
  over     an MP step and none of these: the star thrown and no number.
  dying    left out when the target (below) is in the tracker's "dying" state at the band's moment, or the brain's
           target was dying at the key (targets.json).
THE TARGET of an over (for the tables only - a shape explains an over only when it holds NO live mob): the brain's
  target when logged, else the nearest live mob by |edge gap| with its centre in front and its feet -160..+200 px from
  ours, else the nearest by |edge gap|. A hit's mob is the hit mob.
THE BAND'S MOMENT: our x, our feet y and every mob at the key-down + 0.017 s (2b-0: star_moment.py), unless a variant
  says otherwise. dx (d) = forward px from our feet's x (f), v = the mob's feet y - ours (y down: + = the mob lower).
TERRAIN (the map's footholds; a floor = the first non-vertical foothold at or below the point - 6 px):
  g_us, g_mob   the gradient (dy/dx, y down) of the floor under our feet / the mob's feet, signed in the FACING frame
                (gf = g x f: + = the ground falls ahead of us); |g| >= 0.05 = a slope (Perion's slopes: 0.667)
  floor_us/mob  the floor's y under each; dfloor = floor_mob - floor_us
  CLASS         flat      both floors level (|g| < 0.05), the same height (|dfloor| <= 4) and no sloped foothold of
                          the ground between our x and the mob's
                slope     anything else on ONE foothold chain (the ground: a slope under either, or a slope between):
                          "up" when the mob's floor is higher (dfloor < -4), "down" when lower, "level" otherwise
                platform  the two floors on different foothold chains (a platform above / below)
  LINES         L_hand: from our throw height (feet - 28 px, the band's centre line) to the mob's body middle; L_feet:
                from our feet - 2 px to the mob's feet - 2 px; L_top: from the throw height to the body's top + 2.
                Every foothold the line crosses strictly between its ends is counted: "up" = crossed from below (the
                line rises through it), "down" = from above, "wall" = a vertical foothold; "own" = the crossed foothold
                is of our floor's or the mob's floor's chain (the ground itself), else another platform.
THE VARIANTS GRADED (grade): a shape's verdict on a cast is right when a hit's mob is inside / an over has NO live mob
  inside. Parameters are chosen on the FIT part (alternate 30-s blocks of each source: block even = fit; the pairs
  keep 2b-0's split) and reported on both parts. Each variant's text is in VARIANTS below.
"""
import argparse
import json
import pickle
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import close_lib as L  # noqa: E402  (sets BRAIN_NOCACHE, the paths)
import star_lib as S  # noqa: E402
from neuro.config import corpus_root  # noqa: E402

OUT = corpus_root() / "work" / "utility-plan" / "damage" / "slope"
RUNS = Path(r"C:\Users\Yoav\dev\neuro\runs\v2")
USER_CAPS = ("20261213_101643_2#0", "20261211_224146_1#0")
BOT_RUNS = ("utility_step2", "utility_step2b", "utility_step2a", "utility_step2b1", "utility_step2b1b",
            "utility_step2b1b_2")
MOM = (0.0, 0.017, 0.05, 0.125)
O = 0.017
R_JJ2 = 330.0           # JenkinsJob2, Keen Eyes 9 (every capture and run here: profiles/recorded 12-11 / 12-12)
LIVE = ("live", "hit", "tentative")
SLOPE_G = 0.05


# ------------------------------------------------------------------------------------------------ terrain
class Terrain:
    def __init__(self, map_id):
        m = json.loads((S.ROOT / "assets" / "mcw" / "maps" / str(map_id) / "map.json").read_text(encoding="utf-8"))
        fh = list(m["footholds"].values())
        self.ids = np.array([f["id"] for f in fh])
        self.S = np.array([(f["x1"], f["y1"], f["x2"], f["y2"]) for f in fh], float)
        self.vert = self.S[:, 0] == self.S[:, 2]
        # chains: footholds joined by prev / next
        par = {f["id"]: f["id"] for f in fh}

        def find(a):
            while par[a] != a:
                par[a] = par[par[a]]
                a = par[a]
            return a
        for f in fh:
            for o in (f.get("prev"), f.get("next")):
                if o and o in par:
                    par[find(f["id"])] = find(o)
        self.chain = np.array([find(f["id"]) for f in fh])
        dx = self.S[:, 2] - self.S[:, 0]
        self.grad = np.where(self.vert, np.nan, (self.S[:, 3] - self.S[:, 1]) / np.where(dx == 0, 1, dx))

    def under(self, x, y, up=6.0):
        """-> (floor y, gradient, index) of the first non-vertical foothold at or below (x, y - up), or Nones."""
        S_ = self.S
        lo, hi = np.minimum(S_[:, 0], S_[:, 2]), np.maximum(S_[:, 0], S_[:, 2])
        ok = (~self.vert) & (lo <= x) & (x <= hi)
        if not ok.any():
            return None, None, None
        ys = S_[:, 1] + (x - S_[:, 0]) * np.nan_to_num(self.grad)
        ok &= ys >= y - up
        if not ok.any():
            return None, None, None
        k = int(np.flatnonzero(ok)[np.argmin(ys[ok])])
        return float(ys[k]), float(self.grad[k]), k

    def slope_between(self, xa, xb, chain):
        """A sloped foothold of `chain` with its x span inside (xa, xb)'s span (touching counts)."""
        lo, hi = min(xa, xb), max(xa, xb)
        sl = (~self.vert) & (np.abs(np.nan_to_num(self.grad)) >= SLOPE_G) & (self.chain == chain)
        a, b = np.minimum(self.S[:, 0], self.S[:, 2]), np.maximum(self.S[:, 0], self.S[:, 2])
        return bool(np.any(sl & (b > lo) & (a < hi)))

    def cross(self, A, B, own=()):
        """Footholds the segment A -> B crosses strictly between its ends -> dict(up, down, wall, up_own, down_own,
        up_other, down_other)."""
        (ax, ay), (bx, by) = A, B
        S_ = self.S
        x1, y1, x2, y2 = S_[:, 0], S_[:, 1], S_[:, 2], S_[:, 3]
        d = (bx - ax) * (y2 - y1) - (by - ay) * (x2 - x1)
        nz = np.abs(d) > 1e-9
        dd = np.where(nz, d, 1.0)
        t = ((x1 - ax) * (y2 - y1) - (y1 - ay) * (x2 - x1)) / dd
        u = ((x1 - ax) * (by - ay) - (y1 - ay) * (bx - ax)) / dd
        hit = nz & (t > 1e-6) & (t < 1 - 1e-6) & (u >= 0) & (u <= 1)
        out = Counter()
        for k in np.flatnonzero(hit):
            if self.vert[k]:
                out["wall"] += 1
                continue
            sy = y1[k] + (ax - x1[k]) * self.grad[k]      # the foothold's line at A's x
            dirn = "up" if ay > sy else "down"              # A below it (y down): the line rises through it
            out[dirn] += 1
            out[dirn + ("_own" if self.chain[k] in own else "_other")] += 1
        return dict(out)


_TER = {}


def terrain(mid):
    if mid not in _TER:
        _TER[mid] = Terrain(mid)
    return _TER[mid]


# ------------------------------------------------------------------------------------------------ sources
class Src:
    """One capture or run as arrays: T, me (n, 2), cam (n, 2), mp [n], mobs[i] = [(id, kind, x, y, state)]."""

    def at(self, t):
        return max(0, min(self.n - 1, int(np.searchsorted(self.T, t, side="right")) - 1))

    def us(self, t, win=0.12):
        i = self.at(t)
        for dd in range(0, 12):
            for k in (i - dd, i + dd):
                if 0 <= k < self.n and abs(self.T[k] - t) <= win and not np.isnan(self.me[k, 0]):
                    return k, float(self.me[k, 0]), float(self.me[k, 1])
        return i, None, None

    def mp_step(self, t, win=0.45):
        i0 = self.at(t - 0.02)
        v0 = self.mp[i0]
        if v0 is None:
            return None
        j = i0
        while j + 1 < self.n and self.T[j + 1] <= t + win:
            j += 1
            if self.mp[j] is not None and self.mp[j] < v0:
                return v0 - self.mp[j], round(float(self.T[j] - t), 3)
        return None

    def reactions(self, t):
        out = {}
        i0, i1 = self.at(t + 0.2), self.at(t + 1.2)
        prev = {m[0]: m[4] for m in self.mobs[max(0, i0 - 1)]}
        for i in range(i0, i1 + 1):
            for m in self.mobs[i]:
                if m[4] in ("hit", "dying") and prev.get(m[0]) not in ("hit", "dying") and m[0] not in out:
                    out[m[0]] = round(float(self.T[i] - t), 3)
            prev = {m[0]: m[4] for m in self.mobs[i]}
        return out


class CapSrc(Src):
    def __init__(self, cap, attack="space", jump="shift"):
        L.patch()
        from capload import Cap
        cp = Cap(cap)
        self.name, self.kind, self.map = cap, "user", int(cp.stay["map"])
        self.T, self.me, self.cam, self.mp, self.n = cp.T, cp.me, cp.cam, cp.mp, cp.n
        self.mobs = [[(m[0], m[1], m[2], m[3], m[5]) for m in ms] for ms in cp.mobs]
        keys = cp.keys
        self.jd = [e["t"] for e in keys if e["key"] == jump and e["down"]]
        self.casts = []
        side = 1
        for e in keys:
            if e["down"] and e["key"] in ("left", "right"):
                side = -1 if e["key"] == "left" else 1
            if e["down"] and e["key"] == attack:
                self.casts.append({"t": float(e["t"]), "f": side, "kind0": None, "target0": None, "dying0": False})
        if cap == L.CAP:
            self.lines = pickle.loads((L.OUT / f"{cap.replace('#', '_')}_lines.pkl").read_bytes())
        else:
            self.lines = pickle.loads((OUT / f"{cap.replace('#', '_')}_lines.pkl").read_bytes())
        del cp


class RunSrc(Src):
    def __init__(self, name):
        import close_bot as CB
        d = RUNS / name
        tk = CB.Ticks(d)
        self.name, self.kind, self.map = name, "bot", 10004040
        self.T, self.me, self.cam, self.mp, self.n = tk.T, tk.me, tk.cam, tk.mp, tk.n
        self.mobs = tk.mobs
        self.jd = [e["t"] for e in map(json.loads, open(d / "keys.jsonl", encoding="utf-8"))
                   if e["key"] == "shift" and e["down"]]
        cj = json.loads((d / "analyst" / "casts.json").read_text(encoding="utf-8"))
        cj = cj["casts"] if isinstance(cj, dict) else cj
        tg = {}
        if (d / "analyst" / "targets.json").exists():
            for r in json.loads((d / "analyst" / "targets.json").read_text(encoding="utf-8")):
                tg[round(r["t"], 2)] = r
        self.casts = []
        for c in cj:
            t = float(c["t"])
            r = tg.get(round(t, 2))
            k = (c.get("kind") or "").lower()
            held = "hold" in k or "held" in k or c.get("what") == "held_shot" or bool(c.get("held"))
            self.casts.append({"t": t, "f": int(c.get("side") or c.get("key_side") or 0) or 1,
                               "kind0": "held" if held else None,
                               "target0": r.get("target") if r else None,
                               "dying0": bool(r and r.get("state") == "dying")})
        lp = L.OUT / f"{name}_lines.pkl"
        if not lp.exists():
            lp = d / "analyst" / "lines.pkl"
        self.lines = pickle.loads(lp.read_bytes())


def births(lines):
    """[(t, cx, bottom y)] of the red lines first seen and STILL SEEN 0.05-0.2 s later (the module's text: birth)."""
    fr = []
    for n, t, ls in lines:
        fr.append((float(t), [((l[1] + l[3]) / 2, float(l[4])) for l in ls or []
                              if l[0] == "red" and l[3] - l[1] <= 60]))
    out, prev = [], []        # prev: [(t, cx, y1)] of the last 0.15 s
    TT = np.array([f[0] for f in fr])
    for k, (t, ls) in enumerate(fr):
        prev = [p for p in prev if t - p[0] <= 0.15]
        for cx, y1 in ls:
            if any(abs(cx - p[1]) <= 12 and -3 <= p[2] - y1 <= 15 for p in prev):
                continue
            j0, j1 = np.searchsorted(TT, t + 0.05), np.searchsorted(TT, t + 0.2, side="right")
            if any(abs(cx - c2) <= 14 and -2 <= y1 - y2 <= 25 for _, l2 in fr[j0:j1] for c2, y2 in l2):
                out.append((t, cx, y1))
        prev += [(t, cx, y1) for cx, y1 in ls]
    return out


def fold(t, jd, kind0):
    if kind0 == "held":
        return "held"
    j = [x - t for x in jd if -0.35 <= x - t <= 0.30]
    if not j:
        return "ground"
    if min(j, key=abs) > 0.01:
        return "chord"
    return "jump"


def snap(src, t):
    i, x, y = src.us(t)
    if x is None:
        return None
    return x, y, [(int(m[0]), int(m[1]), float(m[2]), float(m[3]), m[4]) for m in src.mobs[i]]


def build_src(src):
    B = births(src.lines)
    bt = np.array([b[0] for b in B]) if B else np.zeros(0)
    rows = []
    for c in src.casts:
        t, f = c["t"], c["f"]
        r = {"src": src.kind, "cap": src.name, "map": src.map, "t": round(t, 4), "f": f, "R": R_JJ2,
             "kind": fold(t, src.jd, c["kind0"]), "target0": c["target0"], "dying0": c["dying0"]}
        r["snap"] = {o: snap(src, t + o) for o in MOM}
        st = src.mp_step(t)
        r["mp"] = st
        s = r["snap"][O]
        # numbers on each mob seen at the key-down + O
        nums = {}
        if s is not None and len(bt):
            k0, k1 = np.searchsorted(bt, t + 0.25), np.searchsorted(bt, t + 1.1, side="right")
            for b in B[k0:k1]:
                i = src.at(b[0])
                if np.isnan(src.cam[i, 0]):
                    continue
                for m in src.mobs[i]:
                    if m[4] not in LIVE and m[4] != "dying":
                        continue
                    top = S.body(m[1])[1]
                    sx, sy = m[2] - src.cam[i, 0], m[3] + top - src.cam[i, 1]
                    if abs(b[1] - sx) <= 50 and -110 <= b[2] - sy <= -30:
                        nums.setdefault(int(m[0]), []).append(round(b[0] - t, 3))
        r["numbers"] = nums
        r["react"] = src.reactions(t)
        # the flight line per mob (|centre dx| at the key-down + O)
        hitm, unclear = None, False
        if s is not None:
            dxs = {m[0]: abs(m[2] - s[0]) for m in s[2]}
            okm = []
            for mid, dts in nums.items():
                pred = 0.455 + 0.00136 * dxs.get(mid, 0.0)
                ok = [d for d in dts if pred - 0.16 <= d <= pred + 0.12 + 0.16]
                if ok:
                    fwd = next(((m[2] - s[0]) * f for m in s[2] if m[0] == mid), -1e9)
                    # the brain's target first, then a mob in front (nearest), then any (earliest)
                    okm.append((mid != c["target0"], fwd < 0, abs(fwd), min(ok), mid))
            if okm:
                hitm = min(okm)[-1]
            elif nums:
                unclear = True
        if not (st and 7 <= st[0] <= 9):
            oc = None
        elif hitm is not None:
            oc = "hit"
        elif unclear:
            oc = "unclear"
        elif r["react"]:
            oc = "hit-trk"
            hitm = int(min(r["react"], key=lambda k: r["react"][k]))
        else:
            oc = "over"
        r["outcome"], r["hit_mob"] = oc, hitm
        # mobs at the star's arrival (the mob walk variant): kd + 0.455 + 1.36 ms a px
        arr = {}
        if s is not None:
            for m in s[2]:
                ta = t + 0.455 + 0.00136 * abs(m[2] - s[0])
                ss = snap(src, ta)
                if ss:
                    mm = next((q for q in ss[2] if q[0] == m[0]), None)
                    if mm:
                        arr[m[0]] = (mm[2], mm[3])
        r["arrive"] = arr
        r["part"] = "fit" if int(t // 30) % 2 == 0 else "grade"
        rows.append(r)
    return rows


def build_pairs():
    import star_eval as E
    import star_terrain as ST
    cases = E.load()
    out = []
    mids = {}
    for c in cases["pairs"]:
        if c["cap"] not in mids:
            mids[c["cap"]] = ST.map_id(c["cap"])
        sn = {}
        for o in MOM:
            s = c["snap"].get(o)
            sn[o] = None if s is None else (s[0], s[1], [(m[0], m[1], m[2], m[3], "live") for m in s[2]])
        out.append({"src": "pairs", "cap": c["cap"], "map": mids[c["cap"]], "t": c["t"], "f": c["f"], "R": c["R"],
                    "kind": "?", "target0": c["mob"], "dying0": False, "snap": sn, "mp": None, "numbers": {},
                    "react": {}, "outcome": "hit", "hit_mob": c["mob"], "arrive": {}, "part": c["part"]})
    return out


def check_against_old(rows, W):
    """build.txt: the outcome here against 2b-0's (cases.pkl) and close_casts.py's (step2b1/casts.json)."""
    import star_eval as E
    cases = E.load()
    old = {}
    for c in cases["bot"]:
        old[(c["cap"], round(c["t"], 2))] = E.outcome(c)
    rc = json.loads((S.STEP2B1 / "casts.json").read_text(encoding="utf-8"))["casts"]
    for c in rc:
        old[(L.CAP, round(c["t"], 2))] = c["outcome"]
    tab = defaultdict(Counter)
    for r in rows:
        k = (r["cap"], round(r["t"], 2))
        if k in old:
            tab[r["cap"]][(str(old[k]), str(r["outcome"]))] += 1
    W("THE OUTCOME HERE AGAINST THE OLD ONE (old, here): count")
    for cap, cn in tab.items():
        W(f"  {cap}: " + ", ".join(f"{a}->{b} {n}" for (a, b), n in sorted(cn.items())))


def cmd_build(a):
    d = OUT / a.label
    if d.exists():
        sys.exit(f"{d} exists: not overwritten")
    caps = ([] if a.no_default else list(USER_CAPS)) + list(a.caps or [])
    runs = [] if a.no_default else list(BOT_RUNS)
    rows, lines = [], []
    W = lines.append
    for cap in caps:
        src = CapSrc(cap, a.attack_key, a.jump_key)
        rs = build_src(src)
        W(f"{cap}: {len(rs)} casts, map {src.map}, outcomes {dict(Counter(r['outcome'] for r in rs))}")
        print(lines[-1], flush=True)
        rows += rs
        del src
    for name in runs:
        src = RunSrc(name)
        rs = build_src(src)
        W(f"{name}: {len(rs)} casts, outcomes {dict(Counter(r['outcome'] for r in rs))}")
        print(lines[-1], flush=True)
        rows += rs
    if not a.no_default:
        pr = build_pairs()
        W(f"pairs: {len(pr)} hits")
        rows += pr
        check_against_old(rows, W)
    d.mkdir(parents=True)
    with open(d / "casts.pkl", "wb") as fh:
        pickle.dump(rows, fh, protocol=pickle.HIGHEST_PROTOCOL)
    (d / "build.txt").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("build", "grade"))
    ap.add_argument("--label", required=True)
    ap.add_argument("--caps", nargs="*")
    ap.add_argument("--no-default", action="store_true")
    ap.add_argument("--attack-key", default="space")
    ap.add_argument("--jump-key", default="shift")
    ap.add_argument("--fit-from", default=None)
    ap.add_argument("--tag", default=None)
    a = ap.parse_args()
    if a.cmd == "build":
        cmd_build(a)
    else:
        import damage_slope_grade as G
        G.cmd_grade(a)
