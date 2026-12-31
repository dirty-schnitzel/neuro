"""The tables of the damage measurement (questions 1-6) from damage_hits.py's per-hit records.

    python tools/brain/damage_hits_sum.py [HITS.json]     (default: the newest OUT/hits*.json) -> printed; OUT/sum.txt

GROUPS: user JJ2 / user BZ / bot (JenkinsJob2). A KNOCK is CLEAN when its onset was found, it lasted >= 0.2 s in the
air and moved us >= 3 px sideways (shorter ones are listed as `small`: a misfired onset or a knock cut by a wall).
HELD WALK at the onset: none / `with` (the key held points the way we were thrown) / `against`.
"""
import glob
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import damage_hits_lib as L  # noqa: E402

OUTL = []


def pr(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    OUTL.append(s)


def grp(h):
    return "bot" if h["who"] == "bot" else f"user {h['char']}"


def qs(v):
    r = L.q(v)
    if not r:
        return "n 0"
    return f"n {r['n']:3}  min {r['min']:7}  p10 {r['p10']:7}  p50 {r['p50']:7}  p90 {r['p90']:7}  max {r['max']:7}"


def clean(h):
    k = h["knock"]
    return bool(k) and k["air_s"] >= 0.2 and k["dir_world"] != 0


def held_rel(h):
    k = h["knock"]
    hw = h["held"]["walk"]
    if not hw:
        return "none"
    w = 1 if hw[-1] == "right" else -1
    return "with" if w == k["dir_world"] else "against"


def judged(a):
    """A key-down that can be judged: a walk key held >= 0.15 s (a tap only turns us), in flight only one held
    AGAINST the knock (one with it moves us the knock's own way); a jump key-down standing (>= 2 of the 4 frames
    before) or in flight; an attack key-down not inside a swing (no MP fall or attack key-down in the 0.6 s before)."""
    if a["role"] == "walk":
        if a["hold"] is not None and a["hold"] < 0.15:
            return False
        return not a["before_stand"] or a.get("vs_knock") == "against"
    if a["role"] == "jump":
        return a["before_stand"] or a.get("stand_frames_before", 0) >= 2
    return not a.get("in_swing")


def main():
    p = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(max(glob.glob(str(L.OUT / "hits*.json")), key=os.path.getmtime))
    d = json.loads(p.read_text(encoding="utf-8"))
    H = d["hits"]
    G = ("user JJ2", "user BZ", "bot")
    pr("source:", p)
    pr("\n== SOURCES")
    for s in d["sources"]:
        pr(f"{s['src']:11} {s['cap']:22} {s['minutes']:6} min  hits {s['hits']:3}  casts {s['casts']:4}  "
           f"cast gap p50 {None if not s['cast_gaps'] else s['cast_gaps']['p50']}")
    pr("\n== HITS, ONSET, TOUCHER")
    for g in G:
        hs = [h for h in H if grp(h) == g]
        no_t = [h for h in hs if not h["toucher"]]
        far = [h for h in hs if h["toucher"] and h["toucher"]["gap"] > 30]
        pr(f"{g}: hits {len(hs)}; onset found {sum(1 for h in hs if h['onset'])}; clean knock {sum(1 for h in hs if clean(h))}; "
           f"no tracked mob within 60 px dy {len(no_t)} {[ (h['src'], h['t_hud']) for h in no_t]}; toucher gap > 30 px "
           f"{len(far)} {[(h['src'], h['t_hud'], h['toucher']['gap']) for h in far]}")
        pr("   place at onset:", dict(Counter(str(h["place_at_onset"]) for h in hs)),
           " onset kind:", dict(Counter(h["onset"]["how"] if h["onset"] else "none" for h in hs)))
        pr("   LAG t_hud - onset (clean):", qs([h["lag"] for h in hs if clean(h)]))
        pr("   LAG (all with onset):     ", qs([h["lag"] for h in hs if h["onset"]]))
    pr("\n== Q1 THE KNOCK (clean), by place at the onset and the walk key held")
    for g in G:
        for pl in ("stand", "air"):
            for hr in ("none", "with", "against"):
                hs = [h for h in H if grp(h) == g and clean(h) and h["place_at_onset"] == pl and held_rel(h) == hr]
                if not hs:
                    continue
                pr(f"{g:8} {pl:5} held {hr:7}: |dx| {qs([abs(h['knock']['dx_world']) for h in hs])}")
                pr(f"{'':30} up  {qs([h['knock']['up'] for h in hs])}")
                pr(f"{'':30} air {qs([h['knock']['air_s'] for h in hs])}")
                pr(f"{'':30} vx peak {qs([h['knock']['vx_peak_away'] for h in hs])}")
    pr("\n   standing, no key held, no jump held, |dx| outside 65-85 px or air outside 0.26-0.34 s (the outliers):")
    for h in H:
        if clean(h) and h["place_at_onset"] == "stand" and held_rel(h) == "none" and not h["held"]["jump"]:
            k = h["knock"]
            if not (65 <= abs(k["dx_world"]) <= 85 and 0.26 <= k["air_s"] <= 0.34):
                pr(f"     {h['src']:11} t_hud {h['t_hud']:8} onset {h['onset']['t']:8} dx {k['dx_world']:6} up {k['up']:5} "
                   f"air {k['air_s']:5} land_dy {k['land_dy']} off_ledge {k['off_ledge']} slope {h['slope']} held {h['held']}")
    pr("\n   direction (clean knocks): against the toucher's side / our facing belief / the toucher's heading")
    for g in G:
        hs = [h for h in H if grp(h) == g and clean(h)]
        pr(f"   {g:8} vs mob {dict(Counter(str(h['knock']['vs_mob']) for h in hs))}  vs facing "
           f"{dict(Counter(str(h['knock']['vs_facing']) for h in hs))}  vs heading "
           f"{dict(Counter(str(h['knock']['vs_mob_heading']) for h in hs))}")
    pr("   off a ledge:", [(h["src"], h["t_hud"], h["knock"]["land_dy"]) for h in H if clean(h) and h["knock"]["off_ledge"]])
    pr("   on a slope (|dy/dx| >= 0.1 before):", [(h["src"], h["t_hud"], h["slope"], h["knock"]["dx_world"], h["knock"]["up"],
                                                 h["knock"]["air_s"]) for h in H if clean(h) and h["slope"] is not None
                                                and abs(h["slope"]) >= 0.1])
    pr("   small (onset, < 0.2 s or no sideways move):", [(h["src"], h["t_hud"], h["place_at_onset"],
                                                         h["knock"] and h["knock"]["air_s"]) for h in H
                                                        if h["onset"] and not clean(h)])
    pr("   no onset:", [(h["src"], h["t_hud"], h["place_at_onset"]) for h in H if not h["onset"]])
    pr("\n== Q2 ACTING AGAIN: key-DOWNS after a clean knock's onset (dt from the onset; `fly` = before we stand again)")
    for g in G:
        hs = [h for h in H if grp(h) == g and clean(h)]
        for role in ("walk", "jump", "attack"):
            A = [(a, h) for h in hs for a in h["acts"] if a["role"] == role and judged(a)]
            fly = [a for a, h in A if a["before_stand"]]
            aft = [a for a, h in A if not a["before_stand"]]
            ok_fly = [a["dt"] for a in fly if a["ok"]]
            bad_fly = [a["dt"] for a in fly if not a["ok"]]
            ok_aft = [a["dt"] for a in aft if a["ok"]]
            bad_aft = [a["dt"] for a in aft if not a["ok"]]
            pr(f"   {g:8} {role:6} in flight: worked {len(ok_fly)} {sorted(ok_fly)[:8]}  failed {len(bad_fly)} "
               f"{sorted(bad_fly)[-8:]};  after standing: worked {len(ok_aft)} (earliest {min(ok_aft) if ok_aft else None}) "
               f"failed {len(bad_aft)} {sorted(bad_aft)[:8]}")
            # relative to the stand
            rel_ok = sorted(round(a["dt"] - h["t_stand"], 3) for a, h in A if a["ok"] and h["t_stand"] is not None
                            and not a["before_stand"])[:6]
            rel_bad = sorted(round(a["dt"] - h["t_stand"], 3) for a, h in A if not a["ok"] and h["t_stand"] is not None
                             and not a["before_stand"])[:6]
            pr(f"   {'':8} {'':6} after standing, dt from the stand: worked first {rel_ok}  failed first {rel_bad}")
    pr("\n== Q4 HELD THROUGH THE HIT")
    for g in G:
        hs = [h for h in H if grp(h) == g and clean(h)]
        for hr in ("with", "against"):
            hw = [(h, v) for h in hs for v in h["held_walk"].values() if held_rel(h) == hr]
            pr(f"   {g:8} walk key held ({hr:7}) n {len(hw)}: resumes its way, from the stand: "
               f"{qs([v['resume_after_stand'] for h, v in hw])}; key let go before it resumed "
               f"{sum(1 for h, v in hw if not v['resume_before_up'])}")
        ha = [h for h in hs if h["held_attack"]]
        pr(f"   {g:8} attack held at the onset n {len(ha)}: next MP fall (re-cast) while held, from the onset "
           f"{sorted(h['held_attack']['next_mp_fall'] for h in ha if h['held_attack']['next_mp_fall'] is not None)}; none "
           f"{sum(1 for h in ha if h['held_attack']['next_mp_fall'] is None)} (up after {[h['held_attack']['up_after'] for h in ha if h['held_attack']['next_mp_fall'] is None]})")
        pr(f"   {g:8} a swing running (MP fall in the 0.6 s before the onset): {sum(1 for h in hs if h['swing_running'])}")
        hj = [h for h in hs if h["held"]["jump"]]
        pr(f"   {g:8} jump held at the onset n {len(hj)}: {[(h['src'], h['t_hud'], h['place_at_onset'], h['knock']['up'], h['knock']['air_s']) for h in hj]}")
    pr("\n== Q3 NO DAMAGE AFTER A HIT")
    for g in G:
        hs = [h for h in H if grp(h) == g]
        nx = [h["next_hit_dt"] for h in hs if h["next_hit_dt"] is not None and h["next_hit_dt"] <= 5.0]
        pr(f"   {g:8} next hit within 5 s (HUD to HUD): {qs(nx)}")
        pr(f"   {'':8} all gaps under 2.5 s: {sorted(nx)[:30]}")
        no = [h["next_onset_dt"] for h in hs if h.get("next_onset_exact") and h["next_onset_dt"] <= 5.0]
        pr(f"   {'':8} next hit within 5 s, ONSET to ONSET (both dated by movement): {qs(no)}")
        pr(f"   {'':8} all under 2.5 s: {sorted(x for x in no if x < 2.5)}")
        # overlaps with no hit: the overlap frames before the next onset (less 0.05 s)
        rows = []
        for h in hs:
            if not h["onset"]:
                continue
            nxt = h.get("next_onset_dt") or 99
            for a, b in h["overlap"]["runs"]:
                b2 = min(b, nxt - 0.05)
                if b2 <= a:
                    continue
                rows.append((round(b2, 3), round(b2 - a, 3), round(a, 3), h["src"], h["t_hud"],
                             None if nxt == 99 else nxt))
        rows.sort(reverse=True)
        pr(f"   {'':8} overlap runs (a tracked body box over our feet, HC's height test) after an onset, cut at the next "
           f"onset, by their end (no hit came from any of these frames):")
        for r in rows[:14]:
            pr(f"        ends {r[0]:6} s after the onset, lasted {r[1]:5} s (from {r[2]}): {r[3]} t_hud {r[4]} "
               f"next onset {r[5]}")
        late = [r for r in rows if r[2] >= 1.0]
        pr(f"   {'':8} runs that START >= 1.0 s after the onset with no hit: {len(late)}; of all hits with an onset "
           f"{len([h for h in hs if h['onset']])}")
    pr("\n== Q5 THE CAST AFTER A HIT")
    gaps = defaultdict(list)
    for s in d["sources"]:
        g = "bot" if s["who"] == "bot" else f"user {s['char']}"
        gaps[g] += [x for x in s["cast_gaps_all"] if x < 5.0]
    for g in G:
        hs = [h for h in H if grp(h) == g and h["onset"]]
        span = [h["cast_prev_dt"] + h["cast_next_dt"] for h in hs if h["cast_prev_dt"] is not None
                and h["cast_next_dt"] is not None and h["cast_prev_dt"] + h["cast_next_dt"] < 8]
        pr(f"   {g:8} normal cast-to-cast gap (< 5 s): {qs(gaps[g])}")
        pr(f"   {'':8} first cast after the onset:      {qs([h['cast_next_dt'] for h in hs if h['cast_next_dt'] is not None and h['cast_next_dt'] < 8])}")
        pr(f"   {'':8} the gap spanning the hit (< 8 s): {qs(span)}")
        pr(f"   {'':8} first cast after the stand:      {qs([h['cast_next_dt'] - h['t_stand'] for h in hs if h['t_stand'] is not None and h['cast_next_dt'] is not None and h['cast_next_dt'] < 8])}")
    pr("\n== Q6 THROUGH A MOB after a hit, before the next hit (crossings of a tracked body; dt from the onset)")
    for g in G:
        hs = [h for h in H if grp(h) == g and h["onset"]]
        for h in hs:
            nxt = h.get("next_onset_dt") or 99
            ts = h["t_stand"] or 0.0
            cr = [c for c in h["through"] if c[0] < nxt - 0.05]
            if cr:
                pr(f"   {g:8} {h['src']:11} t_hud {h['t_hud']:8} onset {h['onset']['t']:9} stand {ts}: "
                   f"{[(c[0], c[2], c[3], 'flight' if c[0] < ts else 'after') for c in cr]}  next hit {h['next_hit_dt']}")
    out = L.out_path("sum.txt")
    out.write_text("\n".join(OUTL), encoding="utf-8")
    print("->", out)


if __name__ == "__main__":
    main()
