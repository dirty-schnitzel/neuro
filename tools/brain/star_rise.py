"""PLAN-utility 2b-0, the build: A JUMP-SHOT'S RISE AT THE JUDGED MOMENT - which forecast of our feet's height above the
floor we left is closer to what the frames show. No GPU, no game, nothing pressed; reads only (the cached captures
through star_lib.cap_cached; a capture with no cache is read from its kept replay with BRAIN_NOCACHE=1, so nothing
is written under amend/cache).

    python tools/brain/star_rise.py      -> OUT/build/rise.txt, rise.json   (OUT = work/utility-plan/step2b0)

THE TWO READINGS (rise(tau) = v0 tau - g tau^2 / 2 for tau > 0, else 0; v0 = 5.485 px/s x the character's Jump with
the buffs running at the attack key-down (profile.jump_now), g = 1947 px/s^2):
  r1 = rise(offset)               offset = the attack key-down - the jump key-down
  r2 = rise(offset - lag)         lag = the capture's own us.takeoff_lag_s
compared with THE SEEN RISE at the judged moment tm = the attack key-down + lag - 1/60 s: the floor left - our feet's
y at the frame nearest tm with us seen (within SEEN_WIN; else the case is dropped and counted). Error = forecast - seen.

THE LAG: JJ2 / M1 / M2 / M3 / REF from the stored M1b pairs file (motor/m1b/<NAME>_pairs.json `lag`). The user's
recording 20261213_101643_2#0 has none stored: it is measured here by track/measure.py's rule (a jump key-down made
standing - the frame before it stood and seen - with no swing running, to the first air frame, cases up to 0.20 s,
the median), and the same code is run on the five others beside their stored value as its check. Its profile: none
names the capture; profiles/recorded/JenkinsJob2-2026-12-11.toml is taken (as close_casts.py took it).

A JUMP-SHOT: a jump key-down (the profile's `jump` key; a key-down = the first down of a press: a held key's repeats
and a held attack's re-casts are no key-down) with
  - the frame before it standing and seen (the body on the ground),
  - no swing running: no attack-skill or plain-attack key-down within us.swing_s (the registry's, buffs at the jump)
    before it and neither key held at it (so a chord sent attack key first falls here; it is counted apart),
  - a take-off: the first air frame within TAKEOFF_MAX (0.20 s) after it (else: "no take-off", counted),
  - the first attack-skill key-down after the jump key-down and before the landing (the first standing / rope frame
    after the take-off). Chords with the attack key-down 0-0.25 s BEFORE the jump key-down (offset <= 0) are counted
    and left out.
The floor left = our feet's y at the last standing frame before the first air frame (where it took off, not where it
lands). Dropped and counted: a down-jump (down held at the jump key-down); a jump key-down within 0.20 s after another
(the take-off may be the earlier one's); no rise of UP_MIN px in the first 3 air frames (walked off a ledge, a fall);
the judged moment after the landing; us not seen near it. An offset past the level jump's air time (AIR_S) is a fall
past the take-off height: kept, and shown in its own band. Kinds by
jumpshot_kinds.classify: stand = in place, advance = moving, turn = backward (a turn in the chord), tap = a start.
Each case also keeps its own take-off lag (the first air frame - the jump key-down) and its own apex (the highest
seen rise before landing), as checks only.
"""
import bisect
import json
import os
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import star_lib as S  # noqa: E402
from jumpshot_kinds import classify  # noqa: E402
from neuro import profile as P  # noqa: E402
from neuro.gamedata import load_skills  # noqa: E402
from neuro.track.facts import GRAVITY, JUMP_PX_S  # noqa: E402

CAPS = {"JJ2": "20261210_001917_1#0", "M1": "20261126_200826_2#0", "M2": "20261126_202434_4#0",
        "M3": "20261127_235920_1#2", "REF": "20261210_103325_2#0", "U13": "20261213_101643_2#0"}
U13_PROFILE = S.ROOT / "profiles" / "recorded" / "JenkinsJob2-2026-12-11.toml"
FRAME = 1 / 60
TAKEOFF_MAX = 0.20
CHORD_BACK = 0.25          # an attack key-down this long before a jump key-down = a chord sent attack key first
SEEN_WIN = 1.5 * FRAME     # the nearest frame with us seen must lie this near the judged moment
BUFF_WIN = 1.6             # a buff's key-down -> its MP step
OUTLIER = 25.0
UP_MIN = 3.0               # px: a take-off rises at least this within its first 3 air frames (a jump: ~8 px a frame)
AIR_S = 0.563              # ~ the level jump's air time at Jump 100-101 (2 v0 / g): an offset past it is a fall
BANDS = ((0.0, 0.05, "< 0.05"), (0.05, 0.10, "0.05-0.10"), (0.10, 0.15, "0.10-0.15"), (0.15, 9.0, ">= 0.15"),
         (0.15, AIR_S, "0.15-0.563"), (AIR_S, 9.0, ">= 0.563 (a fall)"))
KINDS = {"stand": "in place", "advance": "moving", "turn": "backward", "tap": "start"}
SKILLS = load_skills(S.ROOT / "assets" / "mcw")


def rise(v0, tau):
    return v0 * tau - GRAVITY * tau * tau / 2 if tau > 0 else 0.0


def load(name, cap):
    if name != "U13":
        cp = S.cap_cached(cap)
    else:
        os.environ["BRAIN_NOCACHE"] = "1"          # read the kept replay, write no cache
        from capload import Cap
        cp = Cap(cap)
        cp.profile = P.load(U13_PROFILE)
    return cp


def mp_falls(cp):
    out = []
    for i in range(1, cp.n):
        a, b = cp.mp[i - 1], cp.mp[i]
        if a is not None and b is not None and b < a:
            out.append((cp.T[i], a - b))
    return out


def buff_windows(cp, prof):
    """[(start, end, name)]: a buff key-down followed by an MP step of its cost (+-1) within BUFF_WIN."""
    falls = mp_falls(cp)
    ft = [f[0] for f in falls]
    out = []
    for s in prof.skills:
        if s.use != "buff" or not s.key or s.level is None:
            continue
        d = prof.skill_data(s.name, SKILLS)
        row = (d or {}).get("levels", {}).get(str(s.level)) or {}
        cost, dur = row.get("mpCon"), prof.buff_time(s.name, SKILLS)
        if not cost or not dur:
            continue
        for t0, _ in cp.pr.get(s.key, []):
            k = bisect.bisect_left(ft, t0 - 0.02)
            while k < len(ft) and ft[k] <= t0 + BUFF_WIN:
                if abs(falls[k][1] - cost) <= 1:
                    out.append((ft[k], ft[k] + dur, s.name))
                    break
                k += 1
    return out


class Char:
    def __init__(self, cp):
        self.cp, self.prof = cp, cp.profile
        self.buffs = buff_windows(cp, self.prof)
        self._f = {}

    def active(self, t):
        return tuple(sorted({n for a, b, n in self.buffs if a <= t <= b}))

    def jump(self, t):
        return self.prof.jump_now(SKILLS, self.active(t))[0]

    def swing(self, t):
        act = self.active(t)
        if act not in self._f:
            self._f[act] = self.cp.facts(act)
        return float(self._f[act]["us.swing_s"])


def pct(a):
    a = np.asarray(a, float)
    if not len(a):
        return {"n": 0}
    q = np.percentile(a, [10, 25, 50, 75, 90])
    return {"n": int(len(a)), "median": round(float(q[2]), 2), "mean": round(float(a.mean()), 2),
            "p10": round(float(q[0]), 2), "p25": round(float(q[1]), 2), "p75": round(float(q[3]), 2),
            "p90": round(float(q[4]), 2), "min": round(float(a.min()), 2), "max": round(float(a.max()), 2),
            "mae": round(float(np.median(np.abs(a))), 2)}


def run(name, cap):
    cp = load(name, cap)
    prof = cp.profile
    ch = Char(cp)
    roles = prof.roles()
    jk, ak, bk = roles["jump"], roles["attack"], roles.get("basic_attack")
    T, me, place = cp.T, cp.me, cp.place
    stored = None
    pf = S.M1B / f"{name}_pairs.json"
    if pf.exists():
        d = json.loads(pf.read_text(encoding="utf-8"))
        stored = (float(d["lag"]), int(d["lag_n"]))
    J = sorted(p[0] for p in cp.pr.get(jk, []))
    A = sorted(cp.pr.get(ak, []))
    At = [p[0] for p in A]
    Bp = sorted(cp.pr.get(bk, [])) if bk else []
    swings = sorted(At + [p[0] for p in Bp])
    drop = Counter()
    lag_cases = []
    jumps = []
    for n_j, tj in enumerate(J):
        i = cp.at(tj)                      # the last frame at or before the key-down
        if not (place[i] == cp.STAND and not np.isnan(me[i, 1])):
            drop["jump key-down not standing / not seen"] += 1
            continue
        sw = ch.swing(tj)
        k = bisect.bisect_left(swings, tj - sw)
        busy = (k < len(swings) and swings[k] < tj) or cp.held(tj, ak) or (bk and cp.held(tj, bk))
        # the first air frame after the key-down
        j = i + 1
        while j < cp.n and T[j] - tj <= TAKEOFF_MAX and place[j] == cp.STAND:
            j += 1
        took = j < cp.n and T[j] - tj <= TAKEOFF_MAX and place[j] == cp.AIR
        if busy:
            a0 = bisect.bisect_left(At, tj - CHORD_BACK)
            if a0 < len(At) and At[a0] <= tj:
                drop["in a swing: a chord sent attack key first (offset -0.25..0)"] += 1
            else:
                drop["in a swing: other"] += 1
            continue
        if not took:
            drop["no take-off within 0.20 s"] += 1
            continue
        lag_cases.append(T[j] - tj)        # the lag's cases: measure.py's rule (no filter below applies to them)
        if n_j and tj - J[n_j - 1] < TAKEOFF_MAX:
            drop["another jump key-down within 0.20 s before"] += 1
            continue
        if cp.held(tj, "down"):
            drop["a down-jump (down held at the jump key-down)"] += 1
            continue
        k0 = j - 1
        while k0 > 0 and place[k0] != cp.STAND:
            k0 -= 1
        up = [me[k0, 1] - me[q, 1] for q in range(j, min(cp.n, j + 3)) if not np.isnan(me[q, 1])]
        if not up or max(up) < UP_MIN:
            drop["no rise in the first 3 air frames (a fall, not a jump)"] += 1
            continue
        jumps.append((tj, i, j))
    lag_here = float(np.median(lag_cases)) if lag_cases else None
    lag = stored[0] if stored else lag_here
    cases = []
    for tj, i, j in jumps:
        k0 = j - 1
        while k0 > 0 and place[k0] != cp.STAND:
            k0 -= 1
        floor = float(me[k0, 1])
        # landing: the first standing / rope frame after the take-off
        L = j
        while L < cp.n and place[L] not in (cp.STAND, cp.ROPE) and T[L] - T[j] < 2.0:
            L += 1
        tland = T[L] if L < cp.n else T[-1]
        a = bisect.bisect_left(At, tj - CHORD_BACK)
        before = [t for t in At[a:] if t <= tj]
        after = [t for t in At[a:] if tj < t < tland]
        if before and not after:
            drop["chord sent attack key first (offset <= 0)"] += 1
            continue
        if not after:
            drop["jump with no attack key-down before landing"] += 1
            continue
        ta = after[0]
        if before:
            drop["(kept, note) an attack key-down also 0-0.25 s before the jump"] += 1
        off = ta - tj
        tm = ta + lag - FRAME
        if tm >= tland:
            drop["judged moment after the landing"] += 1
            continue
        m = bisect.bisect_left(T, tm)
        best = None
        for q in range(max(0, m - 3), min(cp.n, m + 3)):
            if not np.isnan(me[q, 1]) and abs(T[q] - tm) <= SEEN_WIN and (best is None or abs(T[q] - tm) < abs(T[best] - tm)):
                best = q
        if best is None:
            drop["us not seen near the judged moment"] += 1
            continue
        seen = floor - float(me[best, 1])
        air = [floor - float(me[q, 1]) for q in range(j, L) if not np.isnan(me[q, 1])]
        v0 = JUMP_PX_S * ch.jump(ta)
        r1, r2 = rise(v0, off), rise(v0, off - lag)
        kind = KINDS.get(classify(cp, tj, ta)[0], "?")
        cases.append({"tj": round(tj, 3), "ta": round(ta, 3), "off": round(off, 4), "kind": kind,
                      "frame": int(best), "dt_frame": round(float(T[best] - tm), 4), "floor": floor,
                      "seen": round(seen, 1), "r1": round(r1, 1), "r2": round(r2, 1), "e1": round(r1 - seen, 1),
                      "e2": round(r2 - seen, 1), "v0": round(v0, 1), "jump": ch.jump(ta),
                      "own_lag": round(float(T[j] - tj), 4), "apex": round(max(air), 1) if air else None,
                      "level": abs(float(me[L, 1]) - floor) <= 3 if L < cp.n and not np.isnan(me[L, 1]) else False,
                      "atk_first_too": bool(before)})
    jumps_tbl = Counter((c["jump"], round(c["v0"], 1)) for c in cases)
    return {"name": name, "cap": cap, "profile": prof.path.name if prof.path else None, "lag": lag,
            "lag_stored": stored, "lag_here": (round(lag_here, 4) if lag_here else None, len(lag_cases)),
            "lag_here_spread": pct(lag_cases) if lag_cases else None,
            "keys": {"jump": jk, "attack": ak, "basic": bk}, "buffs": Counter(b[2] for b in ch.buffs),
            "jump_key_downs": len(J), "dropped": dict(drop), "v0_used": {f"Jump {a}": [b, n] for (a, b), n in jumps_tbl.items()},
            "cases": cases}


def table(cs):
    out = {"all": {"n": len(cs), "e1": pct([c["e1"] for c in cs]), "e2": pct([c["e2"] for c in cs])}}
    sub = [c for c in cs if c["off"] < AIR_S]
    out["all, off < 0.563"] = {"n": len(sub), "e1": pct([c["e1"] for c in sub]), "e2": pct([c["e2"] for c in sub])}
    for lo, hi, lab in BANDS:
        sub = [c for c in cs if lo <= c["off"] < hi]
        out["off " + lab] = {"n": len(sub), "e1": pct([c["e1"] for c in sub]), "e2": pct([c["e2"] for c in sub])}
    for k in ("in place", "moving", "backward", "start"):
        sub = [c for c in cs if c["kind"] == k]
        out["kind " + k] = {"n": len(sub), "e1": pct([c["e1"] for c in sub]), "e2": pct([c["e2"] for c in sub])}
    return out


def fmt(row):
    if row.get("n", 0) == 0:
        return "-"
    return (f"med {row['median']:+6.1f} mean {row['mean']:+6.1f} p10 {row['p10']:+6.1f} p25 {row['p25']:+6.1f} "
            f"p75 {row['p75']:+6.1f} p90 {row['p90']:+6.1f} min {row['min']:+6.1f} max {row['max']:+6.1f} "
            f"| MAE {row['mae']:5.1f}")


def main():
    out_dir = S.OUT / "build"
    out_dir.mkdir(parents=True, exist_ok=True)
    lines = ["2b-0, the build: a jump-shot's rise at the judged moment (star_rise.py). Error = forecast - seen rise, px "
             "(+ = the forecast puts us higher than seen). r1 = rise(offset), r2 = rise(offset - lag); judged at the "
             "attack key-down + lag - 1/60 s. MAE = the median absolute error."]
    res = {}
    for name, cap in CAPS.items():
        try:
            r = run(name, cap)
        except Exception as e:      # noqa: BLE001 - a capture that does not load is reported, not fatal
            lines.append(f"=== {name} ({cap}): NOT LOADED - {type(e).__name__}: {e}")
            res[name] = {"error": f"{type(e).__name__}: {e}"}
            print(lines[-1], flush=True)
            continue
        cs = r["cases"]
        r["tables"] = table(cs)
        r["seen"] = pct([c["seen"] for c in cs])
        r["offset"] = pct([c["off"] for c in cs])
        r["own_lag"] = pct([c["own_lag"] for c in cs])
        lv = [c["apex"] for c in cs if c["kind"] == "in place" and c["level"] and c["apex"] is not None]
        r["apex_in_place_level"] = pct(lv)
        r["outliers"] = [c for c in cs if abs(c["e1"]) > OUTLIER or abs(c["e2"]) > OUTLIER]
        r["outliers_n"] = {"r1": sum(abs(c["e1"]) > OUTLIER for c in cs), "r2": sum(abs(c["e2"]) > OUTLIER for c in cs),
                           "r1, off < 0.563": sum(abs(c["e1"]) > OUTLIER for c in cs if c["off"] < AIR_S),
                           "r2, off < 0.563": sum(abs(c["e2"]) > OUTLIER for c in cs if c["off"] < AIR_S)}
        res[name] = r
        st = r["lag_stored"]
        lines.append(f"\n=== {name} ({cap}), profile {r['profile']}, keys {r['keys']}")
        lines.append(f"  lag used {r['lag']:.3f} s; stored {st}; this script's rule on this capture: "
                     f"{r['lag_here'][0]} s (n {r['lag_here'][1]}; spread {r['lag_here_spread']})")
        lines.append(f"  buffs cast: {dict(r['buffs'])}; v0 used (Jump: [v0, cases]): {r['v0_used']}")
        lines.append(f"  jump key-downs {r['jump_key_downs']}; jump-shots kept {len(cs)}; dropped / noted: {r['dropped']}")
        lines.append(f"  seen rise px: {fmt(r['seen'])}")
        lines.append(f"  offset s: med {r['offset'].get('median')} p10 {r['offset'].get('p10')} p90 "
                     f"{r['offset'].get('p90')} min {r['offset'].get('min')} max {r['offset'].get('max')}")
        lines.append(f"  check, the apex of level jumps in place: {fmt(r['apex_in_place_level'])}")
        lines.append(f"  check, each case's own take-off lag s: med {r['own_lag'].get('median')} p10 "
                     f"{r['own_lag'].get('p10')} p90 {r['own_lag'].get('p90')}")
        for k, row in r["tables"].items():
            if row["n"] == 0:
                continue
            lines.append(f"  {k:18s} n {row['n']:4d}")
            lines.append(f"      r1 {fmt(row['e1'])}")
            lines.append(f"      r2 {fmt(row['e2'])}")
        a = r["tables"]["all"]
        if a["n"]:
            c1 = "r1" if abs(a["e1"]["median"]) < abs(a["e2"]["median"]) else "r2"
            c2 = "r1" if a["e1"]["mae"] < a["e2"]["mae"] else "r2"
            lines.append(f"  closer by |median error|: {c1}; by median absolute error: {c2}")
        a = r["tables"]["all, off < 0.563"]
        if a["n"]:
            c1 = "r1" if abs(a["e1"]["median"]) < abs(a["e2"]["median"]) else "r2"
            c2 = "r1" if a["e1"]["mae"] < a["e2"]["mae"] else "r2"
            lines.append(f"  the same, offsets under 0.563 s: {c1}; {c2}")
        lines.append(f"  |error| > {OUTLIER:.0f} px: {r['outliers_n']} (all in rise.json `outliers`); listed: r1's")
        for c in r["outliers"]:
            if abs(c["e1"]) <= OUTLIER:
                continue
            lines.append(f"    ta {c['ta']:9.3f} tj {c['tj']:9.3f} off {c['off']:.3f} {c['kind']:9s} frame {c['frame']} "
                         f"seen {c['seen']:6.1f} r1 {c['r1']:6.1f} ({c['e1']:+6.1f}) r2 {c['r2']:6.1f} ({c['e2']:+6.1f}) "
                         f"own lag {c['own_lag']:.3f} apex {c['apex']}")
        print("\n".join(lines[-12:]), flush=True)
    (out_dir / "rise.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out_dir / "rise.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
