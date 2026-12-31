"""The damage plan's measurement: THE CHORD'S OFFSET (a jump-shot's jump key-down -> attack key-down) AGAINST WHERE THE
TARGET IS, on the user's recordings. Nothing designed or built; reads only (no GPU, no game, nothing written under
amend/cache: the cached captures through star_lib.cap_cached, the others from their kept replay with BRAIN_NOCACHE=1).

    python tools/brain/damage_offset.py build  [--tag T]   -> OUT/cases_T.pkl   (every jump-shot, its target, its sweep)
    python tools/brain/damage_offset.py report [--tag T]   -> OUT/report_T.txt, OUT/report_T.json   (questions 1, 2, 3, 5)
    OUT = F:/dev/maple-corpus/work/utility-plan/damage/offset   (an existing output is never overwritten: --force)

DEFINITIONS
  A JUMP-SHOT   star_rise.py's rule exactly (its `run`, imported): a jump key-down made standing, the body free (no
                attack / plain-attack key-down within us.swing_s before it, neither held), a take-off within 0.20 s,
                no other jump key-down 0.20 s before, no down-jump, a real rise; the FIRST attack key-down after the
                jump key-down and before the landing. offset (off) = that attack key-down - the jump key-down. Chords
                sent attack key first are left out (counted by star_rise). Kinds: jumpshot_kinds.classify - stand =
                in place, advance = moving, turn = backward, tap = a start.
  THE RISE AT THE KEY   star_rise's `seen`: the floor left - our feet at the frame nearest the judged moment
                (the attack key-down + the capture's take-off lag - 1/60 s: PLAN-utility "the build, again" 1 (b)).
  THE TIER      us.swing_s with the buffs running at the attack key-down (the registry of the recorded character).
  GAP FROM FREE the jump key-down - (the last attack / plain-attack key-down before it + its us.swing_s): how soon the
                jump followed the free moment. "first" = no swing key-down in the 2.0 s before.
  THE TARGET    known only where a cast's mob is stored:
                  - JJ2 / M1 / M2 / M3 / REF: step2b0/cases.pkl `pairs` (star_build's stored M1b pairs: the mob whose
                    hit pose began on the throw's flight line) - HITS ONLY; matched to the jump-shot's attack key-down
                    within 0.02 s; its facing f and reach R from the pair;
                  - U13 (20261213_101643_2#0): step2b1/casts.json (close_casts.py: the witnessed mob, else the nearest
                    by edge gap) with its outcome (hit / over / punch / nothing-np), f, R 330.
                The 224146 (slopes) and 231719 captures have no stored target: offsets only (question 1).
  TARGET GEOMETRY AT THE JUMP KEY   at the frame of the jump key-down (the last one at or before it): d_c = the mob's
                centre x - ours, x f (+ = in front); v = its feet y - the floor we left (y down: - = above our floor);
                body height = -the kind's body_box top; already hit = an earlier stored hit (pair / U13 hit) on the same
                mob id before this attack key-down.
  CLASSES (question 3)   close low = d_c < 130 and |v| <= 15; far on our floor = d_c >= 130 and |v| <= 15;
                above = v <= -40; other = the rest.
  THE SWEEP     for every offset o on a 1/120 s grid from 0 while the judged moment tj + o + lag - 1/60 lies before
                the landing (the first standing / rope frame after the take-off): our feet (x, y) = the frame nearest
                that moment with us seen (within 1.5 frames), the target = the same mob id at the nearest frame within
                0.10 s that holds it; HELD = meowdb's band with the near end (star_lib.MEOW, near=True: the brain's box)
                from those feet, facing f, to R. Our x moves with the hop whatever the offset; the jump is the one the
                user made (the attack key does not change it). The facing is the cast's own for every o (a backward
                shot's turn may come later in the chord: its early offsets are read with the final facing).
  POOLS         the gesture library's draw (neuro/motor/library.Library.pool, read only) from styles/yoav-thief-m2fit.json
                at the case's tier: jump_shot instances for in place / moving / start, back_shot for backward. Their
                `off` values. "median" = the pool's median off (the brain's single forecast); "random" = the share of
                the pool's offsets that hold the target (the expected chance of one draw); "best" = any pool offset holds
                it. A pool offset past the sweep's end (the attack would come after the landing) = not held.
  OUTCOMES OF EARLY KEYS (question 5)   U13's casts.json labels (offset = -tj; kinds jump in place / moving /
                backward / jump no take-off / chord-attack-first) and, on every capture, every jump key-down made
                standing with the body free that has an attack key-down within -0.10..+0.15 s of it: took off (an air
                frame within 0.20 s), an MP step of the skill's cost within 0.45 s of the attack key-down, and when.
"""
import argparse
import bisect
import json
import os
import pickle
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import star_lib as S  # noqa: E402
import star_rise as SR  # noqa: E402

OUT = S.corpus_root() / "work" / "utility-plan" / "damage" / "offset"
STYLE = S.ROOT / "styles" / "yoav-thief-m2fit.json"
CAPS = dict(SR.CAPS, SLOPE="20261211_224146_1#0", BACK="20261211_231719_1#0")
CHAR = {"JJ2": "JenkinsJob2", "U13": "JenkinsJob2", "SLOPE": "JenkinsJob2", "BACK": "JenkinsJob2",
        "M1": "Beeperz", "M2": "Beeperz", "M3": "Beeperz", "REF": "Beeperz"}
FRAME = 1 / 60
STEP = 1 / 120
BAND = dict(S.MEOW, near=True)
FLOOR_TOL = 15.0
_CPS = {}


# ------------------------------------------------------------------------------------------------ loading
def _load(name, cap):
    if name in _CPS:
        return _CPS[name]
    if name in SR.CAPS:
        cp = SR._orig_load(name, cap)
    else:
        try:
            cp = S.cap_cached(cap)
        except FileNotFoundError:
            os.environ["BRAIN_NOCACHE"] = "1"
            from capload import Cap
            cp = Cap(cap)
        if cp.profile is None:
            from neuro import profile as P
            cp.profile = P.load(SR.U13_PROFILE)
    _CPS[name] = cp
    return cp


SR._orig_load = SR.load
SR.load = _load


def mob_at(cp, q, mid, win=0.10):
    """(kind, x, y, state) of mob `mid` at the frame nearest q that holds it, within win s; None."""
    for d in range(0, 8):
        for k in (q - d, q + d):
            if 0 <= k < cp.n and abs(cp.T[k] - cp.T[q]) <= win:
                for m in cp.mobs[k] or ():
                    if m[0] == mid:
                        return int(m[1]), float(m[2]), float(m[3]), m[5]
    return None


def seen_at(cp, t):
    m = bisect.bisect_left(cp.T, t)
    best = None
    for q in range(max(0, m - 3), min(cp.n, m + 3)):
        if not np.isnan(cp.me[q, 1]) and abs(cp.T[q] - t) <= 1.5 * FRAME and (
                best is None or abs(cp.T[q] - t) < abs(cp.T[best] - t)):
            best = q
    return best


def held_by_band(mk, mx, my, x, y, f, R):
    a = S.arrays([dict(S.rel(mx, my, mk, x, y, f), R=R)])
    return bool(S.shape_b(a, BAND)[0])


def landing(cp, tj):
    i = cp.at(tj)
    j = i + 1
    while j < cp.n and cp.place[j] != cp.AIR and cp.T[j] - tj <= 0.2:
        j += 1
    L = j
    while L < cp.n and cp.place[L] not in (cp.STAND, cp.ROPE) and cp.T[L] - cp.T[j] < 2.0:
        L += 1
    return float(cp.T[L] if L < cp.n else cp.T[-1])


def sweep(cp, tj, tland, lag, mid, f, R):
    """[(o, held or None)] on the STEP grid; None = us or the mob not seen there."""
    out = []
    o = 0.0
    while True:
        tm = tj + o + lag - FRAME
        if tm >= tland:
            break
        q = seen_at(cp, tm)
        h = None
        if q is not None:
            m = mob_at(cp, q, mid)
            if m is not None and m[3] in S.LIVE:
                h = held_by_band(m[0], m[1], m[2], float(cp.me[q, 0]), float(cp.me[q, 1]), f, R)
            elif m is not None:
                h = False          # the mob dying / gone: nothing to hold
        out.append((round(o, 4), h))
        o += STEP
    return out


# ------------------------------------------------------------------------------------------------ targets
def stored_targets():
    with open(S.OUT / "cases.pkl", "rb") as fh:
        d = pickle.load(fh)
    tg = defaultdict(list)
    for c in d["pairs"]:
        tg[c["cap"]].append({"t": float(c["t"]), "mob": c["mob"], "f": c["f"], "R": float(c["R"]), "outcome": "hit",
                             "src": "pair"})
    u = json.loads((S.STEP2B1 / "casts.json").read_text(encoding="utf-8"))
    for c in u["casts"]:
        g = c.get("target") or {}
        tg["U13"].append({"t": float(c["t"]), "mob": g.get("id"), "f": c["f"], "R": 330.0, "outcome": c["outcome"],
                          "src": "u13:" + str(c.get("target_how")), "u13_kind": c["kind"], "tj_rel": c.get("tj"),
                          "mp_cast": c.get("mp_cast"), "height": c.get("height")})
    return tg


# ------------------------------------------------------------------------------------------------ build
def build(tag, force):
    from neuro.motor.library import Library
    lib = Library.load(str(STYLE), seed=1)
    tg = stored_targets()
    res = {"caps": {}, "cases": [], "pools": {}, "early": []}
    for name, cap in CAPS.items():
        print(f"== {name} {cap}", flush=True)
        r = SR.run(name, cap)
        cp = _CPS[name]
        ch = SR.Char(cp)
        roles = cp.profile.roles()
        ak, bk, jk = roles["attack"], roles.get("basic_attack"), roles["jump"]
        At = sorted(p[0] for p in cp.pr.get(ak, []))
        sw_keys = sorted(At + [p[0] for p in cp.pr.get(bk, [])] if bk else At)
        lag = float(r["lag"])
        T = tg.get(name, [])
        Tt = np.array([x["t"] for x in T]) if T else np.zeros(0)
        hits_by_mob = defaultdict(list)
        for x in T:
            if x["outcome"] == "hit" and x["mob"] is not None:
                hits_by_mob[x["mob"]].append(x["t"])
        res["caps"][name] = {"cap": cap, "lag": lag, "dropped": r["dropped"], "n": len(r["cases"]),
                             "jump_key_downs": r["jump_key_downs"], "targets_stored": len(T)}
        matched = 0
        for c in r["cases"]:
            tj, ta = c["tj"], c["ta"]
            # tj / ta in star_rise are rounded to 1 ms: take the exact key-downs back
            tj = min((p[0] for p in cp.pr.get(jk, [])), key=lambda t: abs(t - tj))
            ta = min(At, key=lambda t: abs(t - ta))
            sw = ch.swing(ta)
            k = bisect.bisect_left(sw_keys, tj) - 1
            gap = None
            if k >= 0 and tj - sw_keys[k] <= 2.0:
                gap = tj - (sw_keys[k] + ch.swing(sw_keys[k]))
            tland = landing(cp, tj)
            walk = int(cp.held(tj, "left") or cp.held(tj, "right"))
            row = dict(c, name=name, char=CHAR[name], tj=tj, ta=ta, off=ta - tj, sw=round(sw, 3), gap=gap,
                       tland=tland, air=tland - tj, walk=walk, lag=lag)
            # the target
            tgt = None
            if len(Tt):
                q = int(np.argmin(np.abs(Tt - ta)))
                if abs(Tt[q] - ta) <= 0.02:
                    tgt = T[q]
            if tgt is not None and tgt["mob"] is not None:
                matched += 1
                i = cp.at(tj)
                k0 = i
                while k0 > 0 and (np.isnan(cp.me[k0, 0])):
                    k0 -= 1
                m = mob_at(cp, i, tgt["mob"], win=0.2)
                row["target"] = dict(tgt)
                if m is not None:
                    b = S.body(m[0])
                    row["tg_kind"] = m[0]
                    row["tg_name"] = S.name(m[0])
                    row["tg_h"] = -b[1]
                    row["d_c"] = (m[1] - float(cp.me[k0, 0])) * tgt["f"]
                    row["v"] = m[2] - c["floor"]
                    row["already_hit"] = any(t < ta - 0.05 for t in hits_by_mob.get(tgt["mob"], ()))
                    row["state_at_jump"] = m[3]
                    sw_ = sweep(cp, tj, tland, lag, tgt["mob"], tgt["f"], tgt["R"])
                    row["sweep"] = sw_
                    # held at the user's own offset, at its exact judged moment
                    q2 = seen_at(cp, ta + lag - FRAME)
                    own = None
                    if q2 is not None:
                        mm = mob_at(cp, q2, tgt["mob"])
                        if mm is not None:
                            own = mm[3] in S.LIVE and held_by_band(mm[0], mm[1], mm[2], float(cp.me[q2, 0]),
                                                                   float(cp.me[q2, 1]), tgt["f"], tgt["R"])
                    row["own_held"] = own
            elif tgt is not None:
                row["target"] = dict(tgt)
            # the pool the bot would draw from at this tier
            kind = "back_shot" if c["kind"] == "backward" else "jump_shot"
            pk = (kind, round(sw, 3))
            if pk not in res["pools"]:
                p = lib.pool(kind, sw)
                res["pools"][pk] = sorted(float(i["off"]) for i in p.items if "off" in i) if p else []
            row["pool"] = pk
            res["cases"].append(row)
        res["caps"][name]["targets_matched"] = matched
        print(f"   jump-shots {len(r['cases'])}, targets matched {matched} of {len(T)} stored", flush=True)
        # question 5: every free standing jump key-down with an attack key-down within -0.10..+0.15 s
        res["early"] += early(name, cp, ch, jk, ak, bk, lag)
    p = OUT / f"cases_{tag}.pkl"
    if p.exists() and not force:
        raise SystemExit(f"{p} exists (--force to replace it)")
    OUT.mkdir(parents=True, exist_ok=True)
    with open(p, "wb") as fh:
        pickle.dump(res, fh, protocol=pickle.HIGHEST_PROTOCOL)
    print("->", p)


def early(name, cp, ch, jk, ak, bk, lag):
    """Question 5 on one capture: jump key-downs made standing with the body free, an attack key-down -0.10..+0.15 s."""
    from neuro.gamedata import load_skills  # noqa: F401
    cost = None
    for s in cp.profile.skills:
        if s.key == ak:
            d = cp.profile.skill_data(s.name, SR.SKILLS)
            cost = ((d or {}).get("levels", {}).get(str(s.level)) or {}).get("mpCon")
    J = sorted(p[0] for p in cp.pr.get(jk, []))
    At = sorted(p[0] for p in cp.pr.get(ak, []))
    swings = sorted(At + ([p[0] for p in cp.pr.get(bk, [])] if bk else []))
    out = []
    for tj in J:
        i = cp.at(tj)
        if not (cp.place[i] == cp.STAND and not np.isnan(cp.me[i, 1])):
            continue
        cand = [t for t in At if -0.10 <= t - tj <= 0.15]
        if not cand:
            continue
        ta = cand[0]
        t0 = min(tj, ta)
        sw = ch.swing(t0)
        k = bisect.bisect_left(swings, t0 - sw)
        if (k < len(swings) and swings[k] < t0 - 1e-6) or cp.held(t0 - 1e-4, ak) or (bk and cp.held(t0 - 1e-4, bk)):
            continue
        j = i + 1
        while j < cp.n and cp.T[j] - tj <= 0.20 and cp.place[j] == cp.STAND:
            j += 1
        took = j < cp.n and cp.T[j] - tj <= 0.20 and cp.place[j] == cp.AIR
        st = cp.step(cp.mp, ta, 0.45, -1)
        mp_ok = st is not None and cost is not None and abs(st[0] - cost) <= 1
        fl = float(cp.me[i, 1])
        ups = [fl - float(cp.me[q_, 1]) for q_ in range(i, cp.n) if cp.T[q_] - tj <= 0.40 and not np.isnan(cp.me[q_, 1])]
        out.append({"name": name, "tj": tj, "ta": ta, "off": ta - tj, "took": bool(took),
                    "rose12": bool(ups and max(ups) >= 12), "maxrise": max(ups) if ups else None,
                    "takeoff": float(cp.T[j] - tj) if took else None, "mp": bool(mp_ok),
                    "mp_lag": float(st[1]) if st else None, "lag": lag})
    return out


# ------------------------------------------------------------------------------------------------ report helpers
def q(a):
    a = np.asarray([x for x in a if x is not None], float)
    if not len(a):
        return {"n": 0}
    p = np.percentile(a, [10, 50, 90])
    return {"n": int(len(a)), "min": round(float(a.min()), 3), "p10": round(float(p[0]), 3),
            "med": round(float(p[1]), 3), "p90": round(float(p[2]), 3), "max": round(float(a.max()), 3)}


def fq(d, unit=""):
    if d.get("n", 0) == 0:
        return "n 0"
    return (f"n {d['n']:4d}  min {d['min']:7.3f}  p10 {d['p10']:7.3f}  med {d['med']:7.3f}  p90 {d['p90']:7.3f}  "
            f"max {d['max']:7.3f}{unit}")


def cls(c):
    if "d_c" not in c:
        return None
    if c["v"] <= -40:
        return "above (feet >= 40 px over our floor)"
    if abs(c["v"]) <= FLOOR_TOL:
        return "close low (centre < 130, on our floor)" if c["d_c"] < 130 else "far on our floor (centre >= 130)"
    return "other (below our floor, or 15-40 px above)"


def bin_of(x, edges, labels):
    if x is None:
        return labels[-1] if len(labels) > len(edges) + 1 else "none"
    for e, lab in zip(edges, labels):
        if x < e:
            return lab
    return labels[len(edges)]


GAPB = ([0.0, 0.10, 0.25, 9e9], ["< 0 (before free)", "0-0.10 (at once)", "0.10-0.25", ">= 0.25", "first"])
DCB = ([0, 65, 130, 200, 300, 9e9], ["behind", "0-65", "65-130", "130-200", "200-300", ">= 300"])
VB = ([-40, -15, 15.01, 9e9], ["<= -40 (above)", "-40..-15", "-15..+15 (our floor)", "> +15 (below)"])
HB = ([40, 9e9], ["< 40 px (snails)", ">= 40 px (stumps etc.)"])


def gap_bin(g):
    return "first" if g is None else bin_of(g, GAPB[0], GAPB[1][:4])


def feats(c):
    return {"tier": f"{c['char']}:{c['sw']}", "gap": gap_bin(c["gap"]), "kind": c["kind"],
            "dc": bin_of(c["d_c"], DCB[0], DCB[1]), "v": bin_of(c["v"], VB[0], VB[1]),
            "h": bin_of(c["tg_h"], HB[0], HB[1]), "hit": "already hit" if c["already_hit"] else "not yet hit"}


def design(rows, groups, levels):
    cols = [np.ones(len(rows))]
    for g in groups:
        for lv in levels[g][1:]:
            cols.append(np.array([1.0 if r[g] == lv else 0.0 for r in rows]))
    return np.column_stack(cols)


def oos(cases, y_of, groups_sets, fold_of):
    """Leave-one-fold-out R^2 of OLS on one-hot groups: {name: (r2, sse, sst)}; sst = against the train-fold mean."""
    F = [feats(c) for c in cases]
    y = np.array([y_of(c) for c in cases])
    folds = np.array([fold_of(c) for c in cases])
    out = {}
    for nm, groups in groups_sets.items():
        sse = sst = 0.0
        for fo in sorted(set(folds)):
            tr, te = folds != fo, folds == fo
            if tr.sum() < 10 or te.sum() == 0:
                continue
            levels = {g: sorted({F[i][g] for i in np.flatnonzero(tr)}) for g in groups}
            Ftr = [F[i] for i in np.flatnonzero(tr)]
            Fte = [F[i] for i in np.flatnonzero(te)]
            Xtr, Xte = design(Ftr, groups, levels), design(Fte, groups, levels)
            beta = np.linalg.lstsq(Xtr, y[tr], rcond=None)[0]
            pred = Xte @ beta
            sse += float(((y[te] - pred) ** 2).sum())
            sst += float(((y[te] - y[tr].mean()) ** 2).sum())
        out[nm] = (round(1 - sse / sst, 4) if sst else None, round(sse, 5), round(sst, 5))
    return out


def held_set(c):
    return [(o, h) for o, h in c["sweep"]]


def held_at(c, o):
    """Is the target held with the attack key at offset o (the sweep's nearest grid point; past its end: False)."""
    sw = c["sweep"]
    k = int(round(o / STEP))
    if k < 0:
        k = 0
    if k >= len(sw):
        return False
    return sw[k][1]


def windows(c):
    """The held offsets as intervals [(lo, hi)] (grid points; None readings split nothing, count as not held)."""
    out, cur = [], None
    for o, h in c["sweep"]:
        if h:
            cur = [o, o] if cur is None else [cur[0], o]
        elif cur is not None:
            out.append(tuple(cur))
            cur = None
    if cur is not None:
        out.append(tuple(cur))
    return out


# ------------------------------------------------------------------------------------------------ report
def report(tag, force):
    with open(OUT / f"cases_{tag}.pkl", "rb") as fh:
        res = pickle.load(fh)
    cases, pools = res["cases"], res["pools"]
    L, J = [], {}
    P = L.append
    P(f"damage_offset.py report (tag {tag}): the chord's offset against the target. Units: s for offsets, px for "
      f"geometry. Definitions: the script's docstring.")
    P("\n=== captures")
    for nm, d in res["caps"].items():
        P(f"  {nm:5s} {d['cap']}  lag {d['lag']:.3f}  jump key-downs {d['jump_key_downs']}  jump-shots {d['n']}  "
          f"stored targets {d['targets_stored']}  matched to a jump-shot {d['targets_matched']}")
        P(f"        dropped: {d['dropped']}")
    # ---------------- question 1
    P("\n=== QUESTION 1: the offset per character / capture / kind (all jump-shots; and those under the air time)")
    J["q1"] = {}
    for nm in CAPS:
        cs = [c for c in cases if c["name"] == nm]
        for kd in ("all", "in place", "moving", "backward", "start"):
            sub = cs if kd == "all" else [c for c in cs if c["kind"] == kd]
            if not sub:
                continue
            d = q([c["off"] for c in sub])
            r = q([c["seen"] for c in sub])
            J["q1"][f"{nm}/{kd}"] = {"off": d, "rise": r, "tiers": dict(Counter(c["sw"] for c in sub))}
            P(f"  {nm:5s} {kd:9s} off {fq(d)}")
            P(f"  {'':5s} {'':9s} rise at the key, px {fq(r)}")
        outl = sorted((c for c in cs if c["off"] >= SR.AIR_S), key=lambda c: -c["off"])
        if outl:
            P(f"        offsets past the air time ({len(outl)}): " + ", ".join(
                f"{c['ta']:.2f} s off {c['off']:.3f} ({c['kind']})" for c in outl[:10]))
    for ch in ("JenkinsJob2", "Beeperz"):
        for kd in ("all", "in place", "moving", "backward"):
            sub = [c for c in cases if c["char"] == ch and (kd == "all" or c["kind"] == kd)]
            d = q([c["off"] for c in sub])
            J["q1"][f"{ch}/{kd}"] = {"off": d}
            P(f"  {ch:12s} {kd:9s} off {fq(d)}")
        for sw in sorted({c["sw"] for c in cases if c["char"] == ch}):
            sub = [c for c in cases if c["char"] == ch and c["sw"] == sw]
            P(f"  {ch:12s} tier {sw}  off {fq(q([c['off'] for c in sub]))}")
    P("  the rise at the key by offset band (all captures):")
    for lo, hi in ((0, .02), (.02, .04), (.04, .06), (.06, .08), (.08, .10), (.10, .15), (.15, .20), (.20, .30),
                   (.30, .563), (.563, 9)):
        sub = [c for c in cases if lo <= c["off"] < hi]
        P(f"    off {lo:.2f}-{hi:.2f}: rise {fq(q([c['seen'] for c in sub]))}")
    # ---------------- question 2
    T = [c for c in cases if "sweep" in c and c["kind"] in ("in place", "moving", "backward") and c["off"] < SR.AIR_S]
    P(f"\n=== QUESTION 2: does the offset follow the target? (jump-shots with a known target, kinds in place / moving / "
      f"backward, offset < {SR.AIR_S} s: n {len(T)}; JenkinsJob2 {sum(c['char'] == 'JenkinsJob2' for c in T)}, "
      f"Beeperz {sum(c['char'] == 'Beeperz' for c in T)})")
    P("  outcomes of these: " + str(dict(Counter((c['char'], c['target']['outcome']) for c in T))))
    J["q2"] = {"cond": {}, "oos": {}}
    for ch in ("JenkinsJob2", "Beeperz", None):
        sub = [c for c in T if ch is None or c["char"] == ch]
        lab = ch or "both"
        P(f"  --- {lab} (n {len(sub)})")
        for g, title in (("dc", "the target's centre in front at the jump key"), ("v", "its feet against our floor"),
                         ("h", "its body height"), ("hit", "hit before or not"), ("kind", "our movement"),
                         ("tier", "the tier (control)"), ("gap", "the jump after the free moment (control)")):
            P(f"    by {title}:")
            groups = defaultdict(list)
            for c in sub:
                groups[feats(c)[g]].append(c)
            for k_ in sorted(groups):
                d = q([c["off"] for c in groups[k_]])
                J["q2"]["cond"][f"{lab}/{g}/{k_}"] = d
                P(f"      {k_:30s} {fq(d)}")
    # within one control cell: the tier x gap 'at once' x in place, by distance and height
    P("  --- the target inside one control cell (in place, the jump 0-0.25 s after free), by distance x height:")
    for ch in ("JenkinsJob2", "Beeperz"):
        sub = [c for c in T if c["char"] == ch and c["kind"] == "in place" and c["gap"] is not None
               and 0 <= c["gap"] < 0.25]
        cell = defaultdict(list)
        for c in sub:
            f = feats(c)
            cell[(f["dc"], f["v"])].append(c["off"])
        P(f"    {ch} (n {len(sub)}):")
        for k_ in sorted(cell):
            if len(cell[k_]) >= 3:
                P(f"      {k_[0]:9s} {k_[1]:22s} {fq(q(cell[k_]))}")
    # rank correlations within captures (raw)
    P("  --- Spearman rank correlation of the offset with the continuous target values, a capture at a time "
      "(in place + moving, off < air time):")
    J["q2"]["rho"] = {}
    for nm in CAPS:
        sub = [c for c in T if c["name"] == nm and c["kind"] in ("in place", "moving")]
        if len(sub) < 15:
            continue
        y = np.array([c["off"] for c in sub])
        row = {}
        for key in ("d_c", "v", "tg_h"):
            x = np.array([c[key] for c in sub], float)
            rx, ry = np.argsort(np.argsort(x)), np.argsort(np.argsort(y))
            row[key] = round(float(np.corrcoef(rx, ry)[0, 1]), 3) if np.std(rx) > 0 else None
        gx = [c for c in sub if c["gap"] is not None]
        rx = np.argsort(np.argsort([c["gap"] for c in gx]))
        ry = np.argsort(np.argsort([c["off"] for c in gx]))
        row["gap"] = round(float(np.corrcoef(rx, ry)[0, 1]), 3) if len(gx) > 5 else None
        J["q2"]["rho"][nm] = dict(row, n=len(sub))
        P(f"    {nm:5s} n {len(sub):4d}  rho(off, d_c) {row['d_c']}  rho(off, v) {row['v']}  rho(off, body h) "
          f"{row['tg_h']}  rho(off, gap from free) {row['gap']}")
    # out of sample
    P("  --- out of sample: OLS on one-hot bins, leave one fold out (a fold = a capture's half by time; REF a quarter); "
      "R^2 = 1 - SSE / SS around the training folds' mean")
    sets = {"controls (tier, gap)": ["tier", "gap"], "controls + movement": ["tier", "gap", "kind"],
            "controls + target": ["tier", "gap", "dc", "v", "h", "hit"],
            "controls + movement + target": ["tier", "gap", "kind", "dc", "v", "h", "hit"],
            "target only": ["dc", "v", "h", "hit"], "movement only": ["kind"]}
    span = {}
    for c in T:
        span.setdefault(c["name"], [9e9, -9e9])
        span[c["name"]][0] = min(span[c["name"]][0], c["ta"])
        span[c["name"]][1] = max(span[c["name"]][1], c["ta"])

    def fold(c):
        a, b = span[c["name"]]
        parts = 4 if c["name"] == "REF" else 2
        return f"{c['name']}:{min(parts - 1, int((c['ta'] - a) / max(1e-9, b - a) * parts))}"

    for ch in ("JenkinsJob2", "Beeperz", None):
        sub = [c for c in T if ch is None or c["char"] == ch]
        for yname, yf in (("offset", lambda c: c["off"]), ("log offset", lambda c: float(np.log(max(c["off"], 0.005)))),
                          ("offset, cases under 0.30 s", None)):
            s2 = sub if yf is not None else [c for c in sub if c["off"] < 0.30]
            yf = yf or (lambda c: c["off"])
            r = oos(s2, yf, sets, fold)
            J["q2"]["oos"][f"{ch or 'both'}/{yname}"] = r
            P(f"    {ch or 'both':12s} {yname:28s} n {len(s2):4d}  folds {len({fold(c) for c in s2})}: " +
              "; ".join(f"{k} {v[0]}" for k, v in r.items()))
        # leave one CAPTURE out (the stricter split)
        r = oos(sub, lambda c: c["off"], sets, lambda c: c["name"])
        J["q2"]["oos"][f"{ch or 'both'}/offset, leave one capture out"] = r
        P(f"    {ch or 'both':12s} {'offset, leave one capture out':28s} n {len(sub):4d}: " +
          "; ".join(f"{k} {v[0]}" for k, v in r.items()))
    # the selection check: the stored targets of the M1b pairs are HITS ONLY, so a case is in the sample only when the
    # band held its mob at the user's offset - an offset that would not hold a mob is missing for that mob. On the
    # cases whose target is held at EVERY grid offset 0..0.30 s the selection does not depend on the offset (< 0.30)
    P("  --- the selection check: only the cases whose target the band holds at every offset 0..0.30 s (there the hit "
      "does not select the offset), offsets < 0.30:")
    J["q2"]["sel_free"] = {}

    def all_held(c, upto=0.30):
        pts = [h for o, h in c["sweep"] if o <= upto]
        return bool(pts) and len(pts) >= int(upto / STEP) and all(pts)

    SF = [c for c in T if c["off"] < 0.30 and all_held(c)]
    for ch in ("JenkinsJob2", "Beeperz", None):
        sub = [c for c in SF if ch is None or c["char"] == ch]
        P(f"    {ch or 'both'} (n {len(sub)}; classes {dict(Counter(cls(c) for c in sub))}):")
        for g in ("dc", "v", "h", "kind"):
            groups = defaultdict(list)
            for c in sub:
                groups[feats(c)[g]].append(c["off"])
            for k_ in sorted(groups):
                d = q(groups[k_])
                J["q2"]["sel_free"][f"{ch or 'both'}/{g}/{k_}"] = d
                P(f"      {g:4s} {k_:30s} {fq(d)}")
        if len(sub) > 40:
            r = oos(sub, lambda c: c["off"], sets, lambda c: c["name"] if ch is None else fold(c))
            J["q2"]["oos"][f"{ch or 'both'}/selection-free"] = r
            P("      out of sample: " + "; ".join(f"{k} {v[0]}" for k, v in r.items()))
    # ---------------- question 3
    T3 =[c for c in cases if "sweep" in c and c["kind"] in ("in place", "moving", "backward", "start")]
    P(f"\n=== QUESTION 3: the offsets that hold the target (the sweep), n {len(T3)} jump-shots with a known target")
    chk = Counter((c["target"]["outcome"], c.get("own_held"), held_at(c, c["off"])) for c in T3)
    P(f"  check - (outcome, held at the user's own offset exactly, held at the grid point nearest it): {dict(chk)}")
    J["q3"] = {"check": {str(k): v for k, v in chk.items()}, "rows": {}}
    for split in ("hit", "over", "all"):
        for cl in ("close low (centre < 130, on our floor)", "far on our floor (centre >= 130)",
                   "above (feet >= 40 px over our floor)", "other (below our floor, or 15-40 px above)", "ALL"):
            sub = [c for c in T3 if (cl == "ALL" or cls(c) == cl) and (split == "all" or c["target"]["outcome"] == split)]
            if not sub:
                continue
            for ch in ("JenkinsJob2", "Beeperz"):
                s2 = [c for c in sub if c["char"] == ch]
                if not s2:
                    continue
                own = [bool(c.get("own_held")) for c in s2]
                med, rnd, best, anyw, wlo, whi, wid, pos, dist = [], [], [], [], [], [], [], [], []
                for c in s2:
                    pool = pools[c["pool"]]
                    pm = float(np.median(pool))
                    med.append(bool(held_at(c, pm)))
                    hs = [bool(held_at(c, o)) for o in pool]
                    rnd.append(float(np.mean(hs)) if hs else 0.0)
                    best.append(any(hs))
                    ws = windows(c)
                    anyw.append(bool(ws))
                    if ws:
                        # the window holding the own offset, else the nearest
                        w = min(ws, key=lambda w: 0 if w[0] <= c["off"] <= w[1] else min(abs(c["off"] - w[0]),
                                                                                       abs(c["off"] - w[1])))
                        wlo.append(w[0])
                        whi.append(w[1])
                        wid.append(sum(b - a + STEP for a, b in ws))
                        if w[0] <= c["off"] <= w[1] + STEP:
                            pos.append((c["off"] - w[0]) / max(STEP, w[1] - w[0]))
                        else:
                            dist.append(c["off"] - (w[1] if c["off"] > w[1] else w[0]))
                n = len(s2)
                row = {"n": n, "own": sum(own), "median": sum(med), "random": round(float(np.sum(rnd)), 1),
                       "best": sum(best), "any_offset_on_the_grid": sum(anyw), "window_lo": q(wlo), "window_hi": q(whi),
                       "held_total_s": q(wid), "own_pos_in_window": q(pos), "own_outside_by": q(dist)}
                J["q3"]["rows"][f"{split}/{cl}/{ch}"] = row
                P(f"  [{split}] {cl} - {ch}: n {n}; held with: the user's own offset {sum(own)} ({sum(own) / n:.0%}), "
                  f"the pool's median {sum(med)} ({sum(med) / n:.0%}), a random draw {np.sum(rnd):.1f} "
                  f"({np.mean(rnd):.0%} expected), the best of the pool {sum(best)} ({sum(best) / n:.0%}), any offset "
                  f"0..landing {sum(anyw)} ({sum(anyw) / n:.0%})")
                P(f"      the window (the one holding the own offset, else the nearest): lo {fq(q(wlo))}")
                P(f"                                                                  hi {fq(q(whi))}")
                P(f"      all held offsets, s in total {fq(q(wid))}")
                P(f"      the own offset's place in its window (0 = its start, 1 = its end) {fq(q(pos))}")
                if dist:
                    P(f"      own offset outside every window by (s; - = too early) {fq(q(dist))}")
    P("  the pools (style yoav-thief-m2fit, the library's draw at the tier): " + "; ".join(
        f"{k[0]} {k[1]}: n {len(v)} median {np.median(v):.3f} p10 {np.percentile(v, 10):.3f} p90 "
        f"{np.percentile(v, 90):.3f}, under 0 (the attack key first) {sum(x < 0 for x in v)}, under 0.010 "
        f"{sum(x < 0.010 for x in v)}" for k, v in sorted(pools.items()) if v))
    P("  (a pool offset under 0 is read at the sweep's first point, the floor: an attack key sent first makes no "
      "jump - question 5)")
    # the cases whose own offset did NOT hold a hit (listing)
    bad = [c for c in T3 if c["target"]["outcome"] == "hit" and c.get("own_held") is False]
    P(f"  hits NOT held by the band at the user's own offset: {len(bad)} (listed: the first 25)")
    for c in bad[:25]:
        P(f"    {c['name']:4s} {c['ta']:8.2f} {c['kind']:9s} off {c['off']:.3f} d_c {c['d_c']:6.1f} v {c['v']:6.1f} "
          f"{c['tg_name']} windows {[(round(a, 3), round(b, 3)) for a, b in windows(c)]}")
    # ---------------- question 5
    P("\n=== QUESTION 5: how early the attack key can be")
    u = json.loads((S.STEP2B1 / "casts.json").read_text(encoding="utf-8"))["casts"]
    bands = [(-0.30, 0.0), (0.0, 0.02), (0.02, 0.04), (0.04, 0.06), (0.06, 0.08), (0.08, 0.10), (0.10, 0.15),
             (0.15, 9.0)]
    P("  U13's labelled casts (offset = attack key-down - jump key-down; negative = the attack key first), "
      "kind x outcome:")
    J["q5"] = {"u13": {}, "all": {}}
    for lo, hi in bands:
        sub = [c for c in u if c.get("tj") is not None and lo <= -c["tj"] < hi]
        cnt = Counter(f"{c['kind']}/{c['outcome']}" for c in sub)
        J["q5"]["u13"][f"{lo:.2f}-{hi:.2f}"] = dict(cnt)
        P(f"    {lo:+.2f}..{hi:+.2f}: n {len(sub):3d}  {dict(sorted(cnt.items()))}")
        for c in sub:
            if lo < 0.06 and c["kind"] != "chord-attack-first":
                P(f"        {c['t']:8.2f} off {-c['tj']:.3f} {c['kind']:17s} {c['outcome']:10s} height at release "
                  f"{c.get('height')}")
    E = res["early"]
    P("  every capture: free standing jump key-downs with an attack key-down -0.10..+0.15 s (took off within 0.20 s; "
      "an MP step of the cost within 0.45 s):")
    for lo, hi in bands[:-1] + [(0.10, 0.15)]:
        lo2 = max(lo, -0.10)
        sub = [e for e in E if lo2 <= e["off"] < hi]
        cnt = Counter((("jump" if e["took"] else "no jump") + " + " + ("star" if e["mp"] else "no MP step")) for e in sub)
        J["q5"]["all"][f"{lo2:.2f}-{hi:.2f}"] = dict(cnt)
        P(f"    {lo2:+.2f}..{hi:+.2f}: n {len(sub):3d}  {dict(sorted(cnt.items()))}  take-off s {fq(q([e['takeoff'] for e in sub]))}")
    P("  the same, finer, with the second take-off test (our feet rose >= 12 px within 0.40 s: close_casts.py's rule):")
    fine = [(-0.10, -0.03), (-0.03, -0.01), (-0.01, -0.0005), (-0.0005, 0.0005), (0.0005, 0.005), (0.005, 0.010),
            (0.010, 0.015), (0.015, 0.020), (0.020, 0.030), (0.030, 0.040), (0.040, 0.060), (0.060, 0.100),
            (0.100, 0.150)]
    J["q5"]["fine"] = {}
    for lo, hi in fine:
        sub = [e for e in E if lo <= e["off"] < hi]
        cnt = Counter((("rose" if e.get("rose12") else "never rose") + " + " + ("star" if e["mp"] else "no MP step"))
                      for e in sub)
        J["q5"]["fine"][f"{lo:.4f}-{hi:.4f}"] = dict(cnt)
        P(f"    {lo:+.4f}..{hi:+.4f}: n {len(sub):3d}  {dict(sorted(cnt.items()))}")
    nr = [e for e in E if e["off"] >= 0 and not e.get("rose12")]
    P(f"  attack key at or after the jump key and our feet never rose 12 px: {len(nr)} - " + ", ".join(
        f"{e['name']} {e['ta']:.2f} off {e['off']:.3f} {'star' if e['mp'] else 'no-MP'}" for e in nr))
    for nm in CAPS:
        sub = [e for e in E if e["name"] == nm and 0 <= e["off"] < 0.04]
        if sub:
            P(f"      {nm}: offsets 0-0.04: " + ", ".join(
                f"{e['ta']:.2f} off {e['off']:.3f} {'jump' if e['took'] else 'NO JUMP'} {'star' if e['mp'] else 'no-MP'}"
                for e in sub[:20]))
    for nm_, obj in (("report", None),):
        pass
    t1, t2 = OUT / f"report_{tag}.txt", OUT / f"report_{tag}.json"
    for p in (t1, t2):
        if p.exists() and not force:
            raise SystemExit(f"{p} exists (--force to replace it)")
    t1.write_text("\n".join(L) + "\n", encoding="utf-8")
    t2.write_text(json.dumps(J, indent=1, default=str), encoding="utf-8")
    print("\n".join(L))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=("build", "report"))
    ap.add_argument("--tag", default="v1")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    (build if a.what == "build" else report)(a.tag, a.force)


if __name__ == "__main__":
    main()
