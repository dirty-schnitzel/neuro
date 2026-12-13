"""THREAT AT EACH CAST and whether it adds to the habit table (questions 3, 4 and 6 of the threat measurement;
threat_lib.py defines the gap, the closing speed, the time to contact, the facing).

    python tools/brain/threat_casts.py      -> F:/dev/maple-corpus/work/utility-plan/threat/casts.json (one row a cast),
                                               q3.json (the tables), q4.json (the likelihoods), q6.json (+ printed)

Q3  For every cast of the user's (replay_combat.user_casts: measurement 7's casts, "back" by the keys rule, the flight
    label beside it), at its DECISION MOMENT (t_dec: 0.3 s before its first action key; 0.2 s before a held re-cast), every
    seen live mob (not dying) whose feet are in the stretch's band of our floor: its gap, its side against the facing
    at t_dec (front / behind), its closing speed over the 0.5 s before (its own track), the time to contact measured and
    nominal, and whether it SURVIVES the cast (it is not the cast's target, or the target still needs 2 casts or more:
    amend_shot's `need`; a target whose need is not known counts as surviving and is flagged). The kind's shares against
    the bands of: the nearest surviving mob's gap; the smallest measured time to contact of a surviving mob; the side of
    the nearest surviving mob within 150 px; surviving mobs within 150 px on both sides.
Q4  The habit table as replay_combat.fit builds it (the user's casts whose own option Combat offered at the decision
    moment, keyed by that option's situation "prev|moving|first|band", the back-off band -> first -> moving -> prev with
    alpha 4 pseudo-casts, style.Style.habit's rule) fitted on FIT, and the same with ONE MORE KEY appended as the finest
    level (so a thin cell backs off to the existing situation) - and a variant where the key REPLACES the band. The log
    likelihood of the user's kind on GRADE: p over the five rows (the table alone), and p renormalised over the shot
    rows Combat offered on the user's side at that cast (what tier 2 chooses among); the match rate of the most likely
    kind under each. The brain runs in open loop over every stretch for the situations (replay_combat.decisions).
Q6  RETREATS: a walk key-down (on a floor or in the air, not on a rope) with a seen live mob within 150 px gap
    CLOSING (>= 10 px/s toward us), the walk key pointing AWAY from it, and no attack key-down while the walk key is
    down. Counted with its length, our x moved away, a jump key inside it, and what follows (the next cast within 2 s:
    kind, toward / away from that mob). Beside it the same walks TOWARD a closing mob, and away from a mob that is not
    closing. STANDING WHILE IT CLOSES: casts of a standing kind (ground, held, jump in place) with a surviving mob
    closing with a measured time to contact under 1 s (or a gap under 30 px and closing); how many end in a hit within
    1.5 s - beside the moving jumps in the same state.
FOUND (2026-12-12): no threat key raises the graded log likelihood (base -279.9; with a key -284.9..-293.0; leave one
stretch out: base -1363.5, every key worse); held and ground shots fall toward 0 with a surviving mob within 60 px on
both characters; JenkinsJob2 walks away from a closing mob 3.3 / 1.8 a min (fitted / graded) and shoots back toward
it after 34 of 36 / 8 of 10. threat_q4more.py: the same on the threatened casts and leave-one-out.
"""
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import threat_lib as tl  # noqa: E402
import replay_brain as rb  # noqa: E402
import replay_combat as rc  # noqa: E402
from neuro.brain.utility import style as styles  # noqa: E402

KINDS = ("moving jump", "jump in place", "back", "ground", "held")
ALPHA = 4.0


def band_gap(g):
    if g is None:
        return "none"
    for hi, lab in ((30, "0-30"), (60, "30-60"), (100, "60-100"), (150, "100-150"), (250, "150-250")):
        if g < hi:
            return lab
    return "250+"


def band_ttc(t):
    if t is None or math.isinf(t):
        return "not closing"
    for hi, lab in ((0.5, "<0.5"), (1.0, "0.5-1"), (2.0, "1-2")):
        if t < hi:
            return lab
    return "2+"


def threat_at(cp, geo, band, i, f, tid, need):
    """The mobs near our floor at frame i: [{id, kind, gap, side, close, ttc, ttc_nom, survives, surv_known}]."""
    x = cp.me[i, 0]
    if np.isnan(x):
        return None
    gy = tl.floor_y(cp, i)
    out = []
    for m in cp.mobs[i]:
        if m[5] not in tl.LIVE or not band[0] <= m[3] - gy <= band[1]:
            continue
        dx = m[2] - x
        s = 1 if dx >= 0 else -1
        g = geo.gap(x, m[2], m[1])
        v = geo.vx(m[0], cp.T[i])
        close = None if v is None else v * -s
        ttc = (g / close if close is not None and close >= tl.MIN_CLOSE else math.inf)
        vn = geo.v.get(int(m[1])) or 0.0
        is_t = m[0] == tid
        out.append({"id": m[0], "kind": int(m[1]), "gap": round(g, 1), "dx": round(float(dx), 1),
                    "side": "unknown" if not f else "front" if s == f else "behind",
                    "close": None if close is None else round(close, 1), "ttc": ttc,
                    "ttc_nom": g / vn if vn else math.inf,
                    "survives": (not is_t) or need is None or need > 1, "surv_known": (not is_t) or need is not None})
    return out


def per_cast(spec, decided):
    """The stretch's casts with the threat numbers and (when the brain offered the user's own option) its situation."""
    name = spec.partition(":")[0]
    cp = rb.cap_of(name)
    geo = tl.Geo(cp)
    band = rc.rows_of(name)["band"]
    hits, _, _ = tl.user_hits(spec)
    ht = [h["t"] for h in hits]
    rows = []
    for r in decided:
        if not r["ok"]:
            continue
        i = cp.at(r["t_dec"])
        th = threat_at(cp, geo, band, i, r["f_dec"], r["tid"], r.get("need"))
        mine = rc.user_option(r) if "opts" in r else None
        row = {"spec": spec, "group": tl.group(spec), "who": cp.profile.name, "t": r["t"], "t_dec": round(r["t_dec"], 3),
               "kind": r["kind"], "kind7": r["kind7"], "flight": r.get("flight"), "f": r["f"], "f_dec": r["f_dec"],
               "tid": r["tid"], "need": r.get("need"), "scope": r["scope"],
               "ctx": None if mine is None else mine["ctx"],
               "offered_rows": None if "opts" not in r else sorted({o["row"] for o in r["opts"] if o["do"] == "shot" and o["side"] == r["f"]}),
               "seen": th is not None, "hit_within_1.5s": any(0 < h - r["t"] <= 1.5 for h in ht)}
        if th is not None:
            surv = [m for m in th if m["survives"]]
            near = min(surv, key=lambda m: m["gap"], default=None)
            close = min((m["ttc"] for m in surv), default=math.inf)
            w150 = [m for m in surv if m["gap"] < 150]
            row.update({
                "n_near_floor": len(th), "n_surv": len(surv), "surv_unknown": sum(not m["surv_known"] for m in th),
                "near_gap": None if near is None else near["gap"], "near_side": None if near is None else near["side"],
                "near_close": None if near is None else near["close"],
                "near_ttc": None if near is None or math.isinf(near["ttc"]) else round(near["ttc"], 3),
                "near_ttc_nom": None if near is None or math.isinf(near["ttc_nom"]) else round(near["ttc_nom"], 3),
                "min_ttc": None if math.isinf(close) else round(close, 3),
                "side150": "none" if not w150 else min(w150, key=lambda m: m["gap"])["side"],
                "both150": len({m["side"] for m in w150} & {"front", "behind"}) == 2,
                "near_is_target": None if near is None else near["id"] == r["tid"]})
        rows.append(row)
    return rows


# ---------------------------------------------------------------------- the keys of Q3 / Q4
def k_gap3(r):
    g = r.get("near_gap")
    return "far" if g is None or g >= 150 else "near" if g < 60 else "mid"


def k_ttc3(r):
    t = r.get("min_ttc")
    return "none" if t is None or t >= 2.5 else "soon" if t < 1.0 else "later"


def k_side(r):
    g = r.get("near_gap")
    return "none" if g is None or g >= 100 else r["near_side"]


def k_both(r):
    return "y" if r.get("both150") else "n"


def k_nom3(r):
    t = r.get("near_ttc_nom")
    return "far" if t is None or t >= 2.0 else "soon" if t < 0.75 else "mid"


KEYS = {"gap3": k_gap3, "ttc3": k_ttc3, "side100": k_side, "both150": k_both, "nomttc3": k_nom3}
Q3_BANDS = {"near_gap": lambda r: band_gap(r.get("near_gap")), "min_ttc": lambda r: band_ttc(r.get("min_ttc")),
            "side150": lambda r: r.get("side150"), "both150": k_both}


def table_of(rows, keyf=None, replace=False):
    t = defaultdict(Counter)
    for r in rows:
        parts = r["ctx"].split("|")
        if keyf is not None:
            parts = parts[:3] + [keyf(r)] if replace else parts + [keyf(r)]
        for n in range(1, len(parts) + 1):
            t["|".join(parts[:n])][rc.ROWS[r["kind"]]] += 1
    return t


def habit(t, parts, row):
    v = 1.0 / len(rc.ROWS)
    for n in range(1, len(parts) + 1):
        c = t.get("|".join(parts[:n])) or {}
        v = (c.get(row, 0) + ALPHA * v) / (sum(c.values()) + ALPHA)
    return v


def evaluate(fit_rows, grade_rows, keyf=None, replace=False):
    t = table_of(fit_rows, keyf, replace)
    ll5 = llo = 0.0
    m5 = mo = 0
    cells = Counter()
    for r in grade_rows:
        parts = r["ctx"].split("|")
        if keyf is not None:
            parts = parts[:3] + [keyf(r)] if replace else parts + [keyf(r)]
        cells["|".join(parts)] += 0
        p = {row: habit(t, parts, row) for row in rc.ROWS.values()}
        mine = rc.ROWS[r["kind"]]
        ll5 += math.log(p[mine])
        m5 += max(p, key=p.get) == mine
        off = [x for x in (r["offered_rows"] or []) if x in p] or list(p)
        z = sum(p[x] for x in off)
        llo += math.log(p[mine] / z) if mine in off else math.log(1e-9)
        mo += max(off, key=lambda x: p[x]) == mine
    n = len(grade_rows)
    fitcells = Counter()
    for r in fit_rows:
        parts = r["ctx"].split("|")
        if keyf is not None:
            parts = parts[:3] + [keyf(r)] if replace else parts + [keyf(r)]
        fitcells["|".join(parts)] += 1
    return {"n_graded": n, "ll5": round(ll5, 1), "ll5_per_cast": round(ll5 / max(n, 1), 4), "match5": round(m5 / max(n, 1), 4),
            "ll_offered": round(llo, 1), "ll_offered_per_cast": round(llo / max(n, 1), 4), "match_offered": round(mo / max(n, 1), 4),
            "fit_cells": len(fitcells), "fit_cells_under_10": sum(1 for v in fitcells.values() if v < 10),
            "fit_cell_counts": dict(sorted(fitcells.items()))}


# ---------------------------------------------------------------------- Q6
def retreats(spec):
    name = spec.partition(":")[0]
    cp = rb.cap_of(name)
    geo = tl.Geo(cp)
    band = rc.rows_of(name)["band"]
    iv = rb.intervals(spec)
    kr = tl.key_roles(cp)
    att = tl.downs(cp, kr["attack"])
    jumps = tl.downs(cp, kr["jump"])
    hits, _, _ = tl.user_hits(spec)
    cs = [c for c in rc.user_casts(spec)]
    out = []
    for t0, t1, key in cp.walk_presses():
        if not rb.inside(iv, t0):
            continue
        i = cp.at(t0)
        if cp.place[i] == cp.ROPE or cp.place[i] < 0:
            continue
        th = threat_at(cp, geo, band, i, 0, None, None)
        if not th:
            continue
        w = [m for m in th if m["gap"] < 150]
        if not w:
            continue
        m = min(w, key=lambda z: z["gap"])
        s = 1 if m["dx"] >= 0 else -1
        d = 1 if key == "right" else -1
        closing = m["close"] is not None and m["close"] >= tl.MIN_CLOSE
        t1e = t1 if t1 is not None else t0 + 5
        shot = any(t0 <= a <= t1e for a in att)
        k = cp.at(t1e)
        xs = cp.me[k, 0] - cp.me[i, 0]
        nxt = next((c for c in cs if t1e < c["t"] <= t1e + 2.0), None)
        out.append({"t": round(t0, 3), "len": round(t1e - t0, 3), "dir": "away" if d == -s else "toward",
                    "closing": closing, "gap": m["gap"], "close": m["close"], "kind": m["kind"], "shot_during": shot,
                    "jump_during": any(t0 <= j <= t1e for j in jumps),
                    "moved_away_px": None if np.isnan(xs) else round(float(xs * -s), 1),
                    "hit_during_or_1s": any(t0 <= h <= t1e + 1.0 for h in [x["t"] for x in hits]),
                    "next_cast": None if nxt is None else {"kind": nxt["kind"], "dt": round(nxt["t"] - t1e, 3),
                                                           "side": "toward" if nxt.get("f", 0) == s else "away"}})
    return out


def main():
    tl.OUT.mkdir(parents=True, exist_ok=True)
    style = styles.load("user")
    hands = rc.hands_lib()
    allrows = []
    for spec in tl.ALL + ("BK",):
        dec, info = rc.decisions(spec, style, hands)
        rows = per_cast(spec, dec)
        print(f"{spec:6} casts {len(rows)}; seen {sum(r['seen'] for r in rows)}; offered (ctx) "
              f"{sum(r['ctx'] is not None for r in rows)}; brain {info['took_s']} s")
        allrows += rows
    (tl.OUT / "casts.json").write_text(json.dumps(allrows, default=str), encoding="utf-8")

    # ---- Q3: the distributions and the tables
    q3 = {"distributions": {}, "tables": {}}
    seen = [r for r in allrows if r["seen"]]
    for who in ("JenkinsJob2", "Beeperz"):
        for grp in ("fit", "grade", "BK"):
            rs = [r for r in seen if r["who"] == who and r["group"] == grp]
            if not rs:
                continue
            key = f"{who}/{grp}"
            q3["distributions"][key] = {
                "casts_seen": len(rs),
                "no_surviving_mob_near_floor": sum(r["near_gap"] is None for r in rs),
                "near_gap": tl.q([r["near_gap"] for r in rs], (10, 50, 90)),
                "near_close_px_s": tl.q([r["near_close"] for r in rs], (10, 50, 90)),
                "near_ttc_closing_only": tl.q([r["near_ttc"] for r in rs], (10, 50, 90)),
                "near_ttc_nominal": tl.q([r["near_ttc_nom"] for r in rs], (10, 50, 90)),
                "min_ttc_closing_only": tl.q([r["min_ttc"] for r in rs], (10, 50, 90)),
                "n_surv": tl.q([r["n_surv"] for r in rs], (10, 50, 90)),
                "target_need_unknown": sum(r["surv_unknown"] for r in rs),
                "near_side": dict(Counter(r["near_side"] for r in rs)), "both150": sum(r["both150"] for r in rs)}
    for bname, bf in Q3_BANDS.items():
        tab = {}
        for r in seen:
            for scope in (f"{r['who']}/{r['group']}", f"{r['spec']}"):
                c = tab.setdefault(scope, {}).setdefault(str(bf(r)), Counter())
                c[r["kind"] if r["kind"] in KINDS else "other"] += 1
                c["_flight_back"] += r.get("flight") == "back"
        q3["tables"][bname] = {s: {b: dict(c) for b, c in v.items()} for s, v in tab.items()}
    (tl.OUT / "q3.json").write_text(json.dumps(q3, indent=1), encoding="utf-8")
    print("\nQ3 distributions (per character / group):")
    for k, v in q3["distributions"].items():
        print(f"  {k}: {json.dumps(v)}")
    order = {"near_gap": ["0-30", "30-60", "60-100", "100-150", "150-250", "250+", "none"],
             "min_ttc": ["<0.5", "0.5-1", "1-2", "2+", "not closing"], "side150": ["front", "behind", "unknown", "none"],
             "both150": ["y", "n"]}
    for bname in Q3_BANDS:
        print(f"\nQ3 kind shares by {bname} (n; mj / ip / back / gr / held / other; flight-back n)")
        for scope in sorted(s for s in q3["tables"][bname] if "/" in s):
            print(f"  {scope}")
            for b in order[bname]:
                c = q3["tables"][bname][scope].get(b)
                if not c:
                    continue
                n = sum(v for k, v in c.items() if not k.startswith("_"))
                print(f"     {b:12} n {n:4}  " + " / ".join(f"{c.get(k, 0) / n:.2f}" for k in KINDS + ("other",))
                      + f"   fb {c.get('_flight_back', 0)}")

    # ---- Q4
    fit_rows = [r for r in allrows if r["group"] == "fit" and r["ctx"] and r["kind"] in rc.ROWS and r["seen"]]
    grade_rows = [r for r in allrows if r["group"] == "grade" and r["ctx"] and r["kind"] in rc.ROWS and r["seen"]]
    q4 = {"n_fit": len(fit_rows), "n_grade": len(grade_rows), "base": evaluate(fit_rows, grade_rows)}
    for kn, kf in KEYS.items():
        q4[f"+{kn}"] = evaluate(fit_rows, grade_rows, kf)
        q4[f"band->{kn}"] = evaluate(fit_rows, grade_rows, kf, replace=True)
    by = {}
    for spec in tl.GRADE:
        g = [r for r in grade_rows if r["spec"] == spec]
        by[spec] = {"base": evaluate(fit_rows, g), **{f"+{kn}": evaluate(fit_rows, g, kf) for kn, kf in KEYS.items()}}
        for v in by[spec].values():
            v.pop("fit_cell_counts")
    q4["per_graded_stretch"] = by
    (tl.OUT / "q4.json").write_text(json.dumps(q4, indent=1), encoding="utf-8")
    print(f"\nQ4: fitted on {len(fit_rows)} casts, graded on {len(grade_rows)} (seen, offered, one of the five kinds)")
    print(f"  {'model':16} {'LL5':>8} {'/cast':>8} {'match5':>7} {'LLoff':>8} {'/cast':>8} {'matchoff':>8} cells (<10)")
    for k, v in q4.items():
        if isinstance(v, dict) and "ll5" in v:
            print(f"  {k:16} {v['ll5']:8.1f} {v['ll5_per_cast']:8.4f} {v['match5']:7.3f} {v['ll_offered']:8.1f} "
                  f"{v['ll_offered_per_cast']:8.4f} {v['match_offered']:8.3f} {v['fit_cells']} ({v['fit_cells_under_10']})")
    for spec, d in by.items():
        print(f"  {spec}: " + "; ".join(f"{k} {v['ll5']:.1f}/{v['match5']:.2f}" for k, v in d.items()))

    # ---- Q6
    q6 = {}
    for spec in tl.ALL + ("BK",):
        ws = retreats(spec)
        mins = tl.minutes(spec)
        ret = [w for w in ws if w["dir"] == "away" and w["closing"] and not w["shot_during"]]
        tow = [w for w in ws if w["dir"] == "toward" and w["closing"]]
        away_nc = [w for w in ws if w["dir"] == "away" and not w["closing"] and not w["shot_during"]]
        rs = [r for r in allrows if r["spec"] == spec and r["seen"]]
        closing = [r for r in rs if r["min_ttc"] is not None and (r["min_ttc"] < 1.0 or (r["near_gap"] or 999) < 30)]
        stand = [r for r in closing if r["kind"] in ("ground", "held", "jump in place")]
        mov = [r for r in closing if r["kind"] in ("moving jump", "back")]
        q6[spec] = {"minutes": round(mins, 2), "walks_with_mob_within_150": len(ws),
                    "retreats": len(ret), "retreats_a_min": round(len(ret) / mins, 3),
                    "retreat_len": tl.q([w["len"] for w in ret]), "retreat_moved_away_px": tl.q([w["moved_away_px"] for w in ret]),
                    "retreat_with_jump": sum(w["jump_during"] for w in ret),
                    "retreat_gap": tl.q([w["gap"] for w in ret]),
                    "retreat_then_cast_2s": dict(Counter((w["next_cast"] or {}).get("kind", "none") for w in ret)),
                    "retreat_then_cast_side": dict(Counter((w["next_cast"] or {}).get("side", "none") for w in ret)),
                    "retreat_hit_during_or_1s": sum(w["hit_during_or_1s"] for w in ret),
                    "walks_toward_closing": len(tow), "walks_away_not_closing_no_shot": len(away_nc),
                    "casts_seen": len(rs), "casts_mob_closing_ttc_lt1": len(closing),
                    "standing_kinds_while_closing": len(stand), "standing_hit_1.5s": sum(r["hit_within_1.5s"] for r in stand),
                    "moving_kinds_while_closing": len(mov), "moving_hit_1.5s": sum(r["hit_within_1.5s"] for r in mov),
                    "kinds_while_closing": dict(Counter(r["kind"] for r in closing)),
                    "all_casts_hit_1.5s": sum(r["hit_within_1.5s"] for r in rs),
                    "rows": ret}
    (tl.OUT / "q6.json").write_text(json.dumps(q6, indent=1, default=str), encoding="utf-8")
    print("\nQ6 (per stretch): retreats (a min) | len p50 | away px p50 | +jump | then cast | walks toward closing | "
          "casts closing<1s: standing (hit) / moving (hit) | all casts hit<=1.5s")
    for spec, v in q6.items():
        print(f"  {spec:6} {v['retreats']:3} ({v['retreats_a_min']:.2f}) | {(v['retreat_len'] or {}).get('p50')} | "
              f"{(v['retreat_moved_away_px'] or {}).get('p50')} | {v['retreat_with_jump']} | {v['retreat_then_cast_2s']} | "
              f"{v['walks_toward_closing']} | {v['casts_mob_closing_ttc_lt1']}: {v['standing_kinds_while_closing']} "
              f"({v['standing_hit_1.5s']}) / {v['moving_kinds_while_closing']} ({v['moving_hit_1.5s']}) | "
              f"{v['all_casts_hit_1.5s']} of {v['casts_seen']}")


if __name__ == "__main__":
    main()
