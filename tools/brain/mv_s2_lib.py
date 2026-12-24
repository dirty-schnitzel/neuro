"""Movement plan, wave 2, measurement S2: EVERY CAST OF A CAPTURE WITH ITS KIND, ITS TARGET AND ITS SURROUNDINGS, one set of
definitions for host and card captures. Imported by mv_s2_tables.py, mv_s2_rule.py, mv_s2_check.py.

    from mv_s2_lib import load;  d = load("K1")      # REF M1 M2 M3 JJ2 K1 K2 (K3 K4 when prepared) -> S2/casts_K1.pkl
    d.a (mv_a_lib.A), d.casts [dict], d.kills [dict], d.hits [dict], d.jumps, d.play (mask: outside rests), d.R

DEFINITIONS
  cast      an MP fall of Lucky Seven's cost (C.l7). Its time t = the key: the game casts at the first press made once
            the swing before has ended, or at that end when a key is already down. So: free = the cast before + its swing;
            the earliest press in [fall - 0.35, fall - 0.03] not before free - 0.03; else a press still down -> max(its
            time, free, fall - 0.35); else the last press before the fall; else the fall - 0.10. (Double taps are common on
            the card captures.) held = the press that made the cast before is still down.
  target    1 the mob the cast killed (its EXP step's victim), 2 the mob whose reaction fits the star's flight, 3 a
            guess: the nearest live mob in front in the band. A reaction = into the hit pose / into dying / the HP meter
            falling; its lag = a + b x |dx| fitted per capture on reactions with one cast near, tolerance max(0.10, 3 MAD).
  over      a mob in front was already being killed by a star in flight or was dying (a cast beyond the need)
  dry       no kill and no reaction (1 and 2 fail).
  kill      an EXP step, given to the cast nearest to 0.55 s before it (0.08-0.9 s).
  chain     the casts given to one mob, in order, to its kill (guesses counted only between two sure casts or when no other
            mob was hit). A FLYING kind's ids break (and Jr. Necki's): a track that ends alive is joined to a track of that kind
            born -0.3..+1.0 s from its end within 60 + 150 x gap px (nearest).
  kind      by OUR PLACE, not the keys: airborne = in the air 0.10-0.20 s after the key.
              move      airborne or roped on the way from one floor to another (stay before != stay after)
              jump      airborne, back on the same floor, |landing - take-off| >= 0.35 x a full walking jump
              place     the same, less than that
              thrown    airborne, back on the same floor, no jump key: a mob's hit or a ledge (few; left out of the shares)
              held      on the ground, the key kept down from the cast before
              ground    on the ground, a new press
  by        "keys" where our tag is hidden for 40 % or more of -0.05..+0.45 s, or a same-floor "flight" lasts over 1.1 s: then
            jump / place = a jump key -0.55..+0.06 s from the cast's key with / without a walk key down at it or 0.1 s later
  slip      of a ground / held cast: "landing" = still in the air at the key, on the floor 0.1 s later; "jump key" = a jump key
            within 0.25 s that gave no jump (a jump-shot that failed). None = a ground shot that was meant
  band      the target's sideways distance in fifths of the reach (0..4, 5 = beyond)
  moving    a walk key down in the second before the key; first = no earlier cast at this target
  n100 n200 nR  near(N) at a quarter, a half and the whole of the reach (100, 200, 400 px for Beeperz)
  near(N)   live mobs, not one already killed by a cast before, |dx| <= N px, and -130..+80 px from the ground last stood on
            (between floors: -100..+70 px of our feet)
  need      the casts the target still takes, this one included (hindsight, killed targets only)
"""
import bisect
import collections
import json
import pickle
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in (HERE, ROOT):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
import mv_i0_card as I  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\S2")
OUT.mkdir(parents=True, exist_ok=True)
KINDS = ("jump", "place", "ground", "held", "move")
REACH = {"JJ2": 300.0, "N5": 250.0}
WALK = {"N5": 150.0}                          # px/s, the character's own (Beeperz with Haste 162.5)
OUTSIDE = {"N5": ((101.0, 128.0),)}          # plain throws, no MP: no cast can be seen there
LIVE = ("live", "hit", "tentative")
BROKEN = ("Jr. Necki",)                        # a walking kind whose ids break too (the brief, K3.6): joined like a flyer's


def names(argv, default=("REF", "K1", "K2", "M1", "M2", "M3", "JJ2")):
    return [a for a in argv if not a.startswith("-")] or list(default)


def get_a(s):
    import mv_a_lib as AL
    if s in I.CARD:
        I.register(s)
    else:
        I.register()                                              # host captures through the same patched libraries
    if s == "JJ2":
        AL.CAPS["JJ2"] = "20261210_001917_1#0"
    AL.R = REACH.get(s, 400.0)
    # A2: the floors a slope's seams cut are joined (Transfer Area). Its casts are not used: cast_times below has the same
    # first-tap rule, but for a tap made while the swing before still ran. The hits: events_<s>.json, one detector for all.
    import mv_a2_lib as A2
    return A2.A2(s)


def kinds_of(map_id):
    j = json.loads((ROOT / "assets/mcw/maps" / str(map_id) / "map.json").read_text(encoding="utf-8"))
    out = {}
    for i in sorted({int(x["id"]) for x in j["mobs"]}):
        m = json.loads((ROOT / "assets/mcw/mobs" / str(i) / "mob.json").read_text(encoding="utf-8"))
        poses = {f.get("action") if isinstance(f, dict) else None for f in (m["frames"] if isinstance(m["frames"], list) else [])}
        out[i] = dict(name=m["name"], hp=m["info"].get("maxHP"), exp=m["info"].get("exp"),
                      fly="flySpeed" in m["info"] or "fly" in m["framebooks"] or "fly" in m["frames"] or "fly" in poses)
    return out


def drop_fakes(cp, KD):
    """a flying kind's tracks that do not fly (a drop or the pet read as a mob: over 0.5 s they move <= 4 px for more
    than 70 % of their life) are taken out of cp.mobs -> (their number, their live seconds, all live seconds)"""
    tr = collections.defaultdict(list)
    for i, ms in enumerate(cp.mobs):
        for m in ms:
            if KD.get(m[1], {}).get("fly"):
                tr[m[0]].append((i, m[2], m[3], m[5] in LIVE))
    bad, w = set(), 30
    for k, v in tr.items():
        x, y = np.array([z[1] for z in v], float), np.array([z[2] for z in v], float)
        still = np.mean(np.hypot(x[w:] - x[:-w], y[w:] - y[:-w]) <= 4) if len(v) > w else float(np.ptp(x) + np.ptp(y) <= 4)
        if still > 0.7:
            bad.add(k)
    if bad:
        cp.mobs = [[m for m in ms if m[0] not in bad] for ms in cp.mobs]
    sec = {k: sum(z[3] for z in v) / 60 for k, v in tr.items()}
    return len(bad), round(sum(sec[k] for k in bad)), round(sum(sec.values()))


def stitch(cp, KD):
    """{id: the first id of the same flying mob}"""
    first, last = {}, {}
    for i, ms in enumerate(cp.mobs):
        for m in ms:
            if KD.get(m[1], {}).get("fly") or KD.get(m[1], {}).get("name") in BROKEN:
                if m[0] not in first:
                    first[m[0]] = (float(cp.T[i]), m)
                last[m[0]] = (float(cp.T[i]), m)
    born = sorted((t, k) for k, (t, _) in first.items())
    bt = [b[0] for b in born]
    taken, link = set(), {}
    for k, (t, m) in sorted(last.items(), key=lambda z: z[1][0]):
        if m[5] == "dying":
            continue
        best = None
        for tb, j in born[bisect.bisect_left(bt, t - 0.3):bisect.bisect_right(bt, t + 1.0)]:
            if j == k or j in taken or first[j][0] <= first[k][0]:
                continue
            n = first[j][1]
            dd = float(np.hypot(n[2] - m[2], n[3] - m[3]))
            if n[1] == m[1] and dd <= 60 + 150 * max(0, tb - t) and (best is None or dd < best[0]):
                best = (dd, j)
        if best:
            taken.add(best[1])
            link[best[1]] = k
    root = {}

    def r(k):
        while k in link:
            k = link[k]
        return k
    for k in first:
        root[k] = r(k)
    return root, len(link), len(first)


def cast_times(c):
    """[(t, held, fall mid)] - the docstring's rule"""
    P = c.pr.get("space", [])
    pd = [p[0] for p in P]
    out, free, prev = [], -1e9, None
    for mid, show, size, i in c.l7:
        lo, hi = mid - 0.35, mid - 0.03
        a, b = bisect.bisect_left(pd, max(lo, free - 0.03)), bisect.bisect_right(pd, hi)
        held = False
        if a < b:
            j, t = a, pd[a]
        else:
            j = bisect.bisect_right(pd, hi) - 1
            if j >= 0 and P[j][1] >= max(free, lo) - 0.05:         # down when the body came free
                t = max(pd[j], free, lo)
                t = min(t, mid - 0.05)
            elif j >= 0 and mid - pd[j] <= 0.35:
                t = pd[j]
            else:
                j, t = None, mid - 0.10
        held = j is not None and j == prev
        out.append((float(t), held, float(mid)))
        free, prev = t + c.swing(t), j
    return out


def build(s):
    a = get_a(s)
    c, cp, T, n = a.c, a.cp, a.T, a.n
    R = REACH.get(s, 400.0)
    KD = kinds_of(cp.stay["map"])
    fakes = drop_fakes(cp, KD)
    root, n_link, n_fly = stitch(cp, KD)
    rid = lambda k: root.get(k, k)  # noqa: E731
    wd = sorted((t0, k) for k in ("left", "right") for t0, _ in c.pr.get(k, []))
    wt = [w[0] for w in wd]

    def facing(t):
        j = bisect.bisect_right(wt, t + 0.02) - 1
        return (1 if wd[j][1] == "right" else -1) if j >= 0 else 0

    casts = []
    for t, held, mid in cast_times(c):
        i = a.ix(t)
        casts.append(dict(t=t, held=held, fall=mid, i=i, x=float(a.x[i]), y=float(a.y[i]), f=facing(t), sw=c.swing(t)))
    ct = [r["t"] for r in casts]

    # ---- kills
    kills = []
    for t, v in a.e.exp_steps:
        cand = range(bisect.bisect_left(ct, t - 0.9), bisect.bisect_right(ct, t - 0.08))
        k = min(cand, key=lambda j: abs(t - ct[j] - 0.55) + (0.3 if casts[j].get("kill") is not None else 0), default=None)
        kills.append(dict(t=float(t), exp=v, cast=k, mob=None))
        if k is not None:
            casts[k]["kill"] = len(kills) - 1

    # ---- mobs' reactions
    prev, hpv, reac, dy1 = {}, {}, [], {}
    for i in range(n):
        for m in cp.mobs[i]:
            p = prev.get(m[0])
            r = rid(m[0])
            if m[5] == "hit" and p is not None and p not in ("hit", "dying"):
                reac.append((float(T[i]), r, "hit", m))
            elif m[5] == "dying" and p != "dying":
                reac.append((float(T[i]), r, "dying", m))
                dy1.setdefault(r, float(T[i]))
            if m[6] is not None and m[5] != "dying":
                h = hpv.get(m[0])
                if (h is None and m[6] < 0.999) or (h is not None and m[6] < h - 0.02):
                    reac.append((float(T[i]), r, "meter", m))
                hpv[m[0]] = m[6]
            prev[m[0]] = m[5]

    def mob_at(i, r):
        for j in (i, i - 1, i + 1, i - 3, i + 3, i - 8, i + 8):
            if 0 <= j < n:
                for m in cp.mobs[j]:
                    if rid(m[0]) == r:
                        return m
        return None

    # first the kills' victims: the first dying -0.2..+0.9 s from the step, nearest to +0.3, in front of the cast
    dl = sorted((t, r) for r, t in dy1.items())
    dt_ = [z[0] for z in dl]
    vic = {}
    for q, k in enumerate(kills):
        if k["cast"] is None:
            continue
        cs = casts[k["cast"]]
        best = None
        for t, r in dl[bisect.bisect_left(dt_, k["t"] - .2):bisect.bisect_right(dt_, k["t"] + .9)]:
            m = mob_at(cs["i"], r)
            if m is None or r in vic or abs(m[2] - cs["x"]) > R + 150:
                continue
            w = abs(t - k["t"] - .3) + (0.4 if (m[2] - cs["x"]) * cs["f"] < -25 else 0)
            if best is None or w < best[0]:
                best = (w, r, m, t)
        if best:
            vic[best[1]] = q
            k["mob"], k["kind"], k["td"] = best[1], best[2][1], best[3]
            cs["tg"], cs["how"] = best[1], "kill"
    # the kind by the EXP step where one kind of the map gives that much (a kill whose victim was hidden)
    of = collections.Counter(v["exp"] for v in KD.values())
    by_exp = {v["exp"]: i for i, v in KD.items() if of[v["exp"]] == 1}
    for k in kills:
        k["ekind"] = by_exp.get(k["exp"])

    # the lag's lines on reactions with one cast near
    fit = {}
    for st in ("hit", "dying", "meter"):
        X = []
        for t, r, z, m in reac:
            if z != st:
                continue
            ks = range(bisect.bisect_left(ct, t - 1.3), bisect.bisect_right(ct, t - 0.05))
            if len(ks) != 1:
                continue
            cs = casts[ks[0]]
            q = mob_at(cs["i"], r)
            if q is not None and 0 < (q[2] - cs["x"]) * cs["f"] <= R + 50:
                X.append(((q[2] - cs["x"]) * cs["f"], t - cs["t"]))
        if len(X) >= 12:
            X = np.array(X)
            keep = np.ones(len(X), bool)
            for _ in range(4):
                b, aa = np.polyfit(X[keep, 0], X[keep, 1], 1)
                e = X[:, 1] - aa - b * X[:, 0]
                mad = 1.4826 * np.median(np.abs(e[keep]))
                keep = np.abs(e) <= max(0.06, 3 * mad)
            fit[st] = dict(a=float(aa), b=float(b), n=len(X), tol=float(max(0.10, 3 * mad)), ok=float(keep.mean()))
        else:
            fit[st] = dict(a={"hit": .42, "meter": .42, "dying": .55}[st], b=.0013, n=len(X), tol=0.2, ok=None)
    stray = collections.Counter()
    for cs in casts:
        cs["rc"] = []
    for t, r, z, m in reac:
        best = None
        for k in range(bisect.bisect_left(ct, t - 1.4), bisect.bisect_right(ct, t - 0.05)):
            cs = casts[k]
            q = mob_at(cs["i"], r)
            if q is None or abs(q[3] - cs["y"]) > 220:
                continue
            dx = (q[2] - cs["x"]) * cs["f"]
            if not -30 <= dx <= R + 80:
                continue
            e = abs(t - cs["t"] - fit[z]["a"] - fit[z]["b"] * max(dx, 0))
            if e <= fit[z]["tol"] and (best is None or e < best[0]):
                best = (e, k)
        if best is None:
            stray[z] += 1
        else:
            casts[best[1]]["rc"].append((z, r, t))
    for cs in casts:
        if "tg" not in cs and cs["rc"]:
            cs["tg"], cs["how"] = min(cs["rc"], key=lambda z: z[2])[1], "react"

    # ---- where: ground, floors, flights
    gy, last = np.full(n, np.nan), np.nan
    for i in range(n):
        if a.pl[i] == cp.STAND and not np.isnan(a.y[i]):
            last = a.y[i]
        gy[i] = last
    k0 = int(np.argmax(np.isfinite(gy)))
    gy[:k0] = gy[k0]                                              # before the first stand: that stand's
    trans = np.zeros(n, bool)
    xs = {}
    for q, x in enumerate(a.X):
        trans[x["i0"] + 1:x["i1"]] = True
        xs[q] = x
    air = a.pl == cp.AIR
    # flights: unbroken runs not on a stand; the take-off and landing
    jumps = []
    good = np.isfinite(a.x)
    fx = np.interp(T, T[good], a.x[good])                         # across holes: only for a flight's two ends
    walkjump = WALK.get(s, 162.5) * 0.56
    off = ~(a.pl == cp.STAND)
    edge = np.flatnonzero(np.diff(np.concatenate([[0], off.astype(int), [0]])))
    fl = [(int(p), int(q)) for p, q in zip(edge[::2], edge[1::2])]
    fs = [z[0] for z in fl]

    def held_(z):
        return z["held"]

    def flight(i):
        k = bisect.bisect_right(fs, i) - 1
        return fl[k] if k >= 0 and i < fl[k][1] else None
    doomed = {k["mob"]: casts[k["cast"]]["t"] for k in kills if k["mob"] is not None}
    seen_t, count = {}, collections.Counter()
    for k, cs in enumerate(casts):
        t, i = cs["t"], cs["i"]
        w0, w1 = a.ix(t + 0.10), a.ix(t + 0.20)
        pl = a.pl[w0:w1 + 1]
        up = (pl == cp.AIR).mean() >= 0.5 or (pl == cp.ROPE).any()
        cs["air"] = bool(up)
        cs["dx_j"] = cs["tj"] = None
        # the ground we stand on or left
        cs["gy"] = float(gy[i])
        cs["floor"] = int(a.floor[i])
        if not up:
            cs["kind"] = "held" if cs["held"] else "ground"
            cs["slip"] = "landing" if a.pl[i] == cp.AIR else "jump key" if any(
                abs(z0 - t) <= 0.25 for z0, _ in c.pr.get("shift", [])) else None
        else:
            m = w0 + int(np.argmax(np.isin(a.pl[w0:w1 + 1], (cp.AIR, cp.ROPE))))
            z = flight(m)
            if z is None or z[1] >= n:
                cs["kind"] = "move"
            else:
                p, q = max(z[0] - 1, 0), z[1]
                cs["dx_j"] = float(fx[q] - fx[p])
                same = int(a.floor[p]) == int(a.nd[q])
                rope = (a.pl[p:q] == cp.ROPE).any()
                cs["kind"] = "move" if rope or not same else "jump" if abs(cs["dx_j"]) >= .35 * walkjump else "place"
                cs["flight"] = (float(T[p]), float(T[q]))
                if same and not rope and not any(T[p] - 0.35 <= z0 <= T[p] + 0.12 for z0, _ in c.pr.get("shift", [])):
                    cs["kind"] = "thrown"
                cs["flight"] = (float(T[p]), float(T[q]))
        # our tag hidden (the swamp's grass), or a "flight" far longer than one: the keys say it, by the rule tried on the seen
        seen = float(a.ok[a.ix(t - 0.05):a.ix(t + 0.45) + 1].mean())
        js = [z0 for z0, _ in c.pr.get("shift", []) if t - 0.55 <= z0 <= t + 0.06]
        kk = "held" if held_(cs) else "ground"
        if js:
            wk = any(c.held(z, key) for key in ("left", "right") for z in (js[-1], js[-1] + 0.10))
            kk = "jump" if wk else "place"
        cs["kkey"], cs["seen"] = kk, round(seen, 2)
        fl_ = cs.get("flight")
        cs["by"] = "place"
        if seen < 0.6 or (fl_ and cs["kind"] in ("jump", "place", "thrown") and fl_[1] - fl_[0] > 1.1):
            cs["kind0"], cs["kind"], cs["by"] = cs["kind"], kk if cs["kind"] != "move" else "move", "keys"
            cs["air"] = cs["kind"] in ("jump", "place", "move")
        cs["walk"] = bool(c.held(t, "left") or c.held(t, "right"))
        cs["moving"] = any(d <= t and u >= t - 1.0 for key in ("left", "right") for d, u in c.pr.get(key, [])
                           if d > t - 30)
        # the mobs around
        lo, hi, fy = (-100., 70., cs["y"]) if trans[min(w0, n - 1)] else (-130., 80., cs["gy"])
        near, front = [], []
        cs["ok"] = bool(np.isfinite(cs["x"]))                      # our place known (else: no distances)
        for m in cp.mobs[i] if cs["ok"] else []:
            r = rid(m[0])
            if m[5] not in LIVE or t > doomed.get(r, 1e9) + 1e-6:
                continue
            dx, dy = m[2] - cs["x"], m[3] - fy
            if lo <= dy <= hi:
                near.append((abs(dx), dx, m[3] - cs["y"], r, m[1]))
                if 0 < dx * cs["f"] <= R:
                    front.append((abs(dx), r, m))
        near.sort()
        cs["near"] = [round(z[0]) for z in near]
        cs["n100"], cs["n200"], cs["nR"] = (sum(z[0] <= L for z in near) for L in (R / 4, R / 2, R))        # 100 and 200 px at Beeperz's 400
        cs["nlive"] = len({rid(m[0]) for m in cp.mobs[i] if m[5] in LIVE})
        # a mob in front that a star of an earlier cast is killing already
        over = [abs(m[2] - cs["x"]) for m in cp.mobs[i] if cs["ok"] and t > doomed.get(rid(m[0]), 1e9) + 1e-6
                and lo <= m[3] - fy <= hi and -20 < (m[2] - cs["x"]) * cs["f"] <= R]
        cs["over"] = bool(over)
        if "tg" not in cs:
            cs["how"] = "guess" if front else "none"
            cs["tg"] = min(front)[1] if front else None
        cs["dry"] = cs["how"] in ("guess", "none") and cs.get("kill") is None
        q = mob_at(i, cs["tg"]) if cs["tg"] is not None and cs["ok"] else None
        cs["tdx"] = float((q[2] - cs["x"]) * cs["f"]) if q is not None else None
        cs["tdy"] = float(cs["y"] - q[3]) if q is not None else None      # above our feet = +
        cs["tdg"] = float(cs["gy"] - q[3]) if q is not None else None     # above the ground stood on last
        cs["tkind"] = q[1] if q is not None else None
        if cs.get("kill") is not None and kills[cs["kill"]]["ekind"] is not None:
            cs["tkind"] = kills[cs["kill"]]["ekind"]
        cs["first"] = cs["tg"] is None or cs["tg"] not in seen_t
        cs["nth"] = count[cs["tg"]] + 1
        if cs["tg"] is not None:
            seen_t[cs["tg"]] = t
            count[cs["tg"]] += 1
        cs["band"] = None if cs["tdx"] is None else int(min(5, max(0, abs(cs["tdx"]) / R * 5)))

    # ---- chains to a kill
    by = collections.defaultdict(list)
    for k, cs in enumerate(casts):
        cs["need"] = None
        if cs["tg"] is not None:
            by[cs["tg"]].append(k)
    for k in kills:
        if k["mob"] is None or k["cast"] is None:
            k["chain"] = None
            continue
        L = [j for j in by[k["mob"]] if j <= k["cast"]]
        while L and casts[L[0]]["how"] == "guess" and len(L) > 1 and casts[k["cast"]]["t"] - casts[L[0]]["t"] > 6:
            L.pop(0)                                              # an old guess, nothing seen since
        k["chain"] = L
        k["sure"] = sum(casts[j]["how"] != "guess" for j in L)
        for r, j in enumerate(L):
            casts[j]["need"] = len(L) - r

    ge = json.loads((I.LIB / "G" / f"events_{s}.json").read_text(encoding="utf-8"))["knock"]
    hits = [dict(t=h["t"] if h["t"] is not None else h["hp_t"] - 0.2, hp_t=h["hp_t"], size=-h["size"], how=h["how"]) for h in ge]
    play = a.cl != "rest"
    jumps = [dict(t=j["t"], to=float(j["takeoff"]), land=float(j["landing"])) for j in c.jumps() if j["kind"] == "jump"]
    info = dict(s=s, R=R, map=cp.stay["map"], KD=KD, minutes=a.t1 / 60 - a.t0 / 60, play_min=float(a.dt[play].sum() / 60),
                fakes=fakes, links=n_link, flytracks=n_fly, fit=fit, stray=dict(stray), reac=len(reac),
                how=dict(collections.Counter(x["how"] for x in casts)))
    return dict(info=info, casts=casts, kills=kills, hits=hits, jumps=jumps, root=root)


def load(s, rebuild=False, need_a=True):
    f = OUT / f"casts_{s}.pkl"
    if f.exists() and not rebuild:
        d = pickle.loads(f.read_bytes())
    else:
        d = build(s)
        f.write_bytes(pickle.dumps(d, protocol=pickle.HIGHEST_PROTOCOL))
    d = SimpleNamespace(**d)
    d.R = d.info["R"]
    if need_a:
        d.a = get_a(s)
        drop_fakes(d.a.cp, d.info["KD"])
        d.play = d.a.cl != "rest"
    return d


def q(v, nd=2):
    v = np.asarray([x for x in v if x is not None and np.isfinite(x)], float)
    if not len(v):
        return dict(n=0)
    p = np.percentile(v, [0, 10, 50, 90, 100])
    return dict(n=len(v), **{k: round(float(x), nd) for k, x in zip(("min", "p10", "p50", "p90", "max"), p)},
                mean=round(float(v.mean()), nd))


def qs(d):
    return "n 0" if not d.get("n") else f"{d['min']}|{d['p10']}/{d['p50']}/{d['p90']}|{d['max']} m{d['mean']} n{d['n']}"


if __name__ == "__main__":
    for s in names(sys.argv[1:]):
        d = load(s, rebuild=True, need_a=False)
        k = collections.Counter(x["kind"] for x in d.casts)
        N = len(d.casts)
        print(s, {a: b for a, b in d.info.items() if a not in ("KD",)})
        print("   casts", N, {a: f"{k[a] / N:.1%}" for a in KINDS}, "kills", len(d.kills), "no mob",
              sum(x["mob"] is None for x in d.kills), "chain", dict(sorted(collections.Counter(len(x["chain"]) for x in d.kills
                                                                         if x["chain"]).items())))
        print("   |dx| of same-floor flights (15 px bins)", dict(sorted(collections.Counter(
            int(abs(x["dx_j"]) // 15) * 15 for x in d.casts if x["kind"] in ("jump", "place") and x["dx_j"] is not None).items())))
