"""PLAN-utility step 2a: THE BACKWARD MOVING JUMP-SHOT - a jump-shot whose hop goes AWAY from the side the star is
thrown to. Per chorded cast of every stretch (style_fit.stretches) and of the user's capture made for the move
(BK = 20261211_231719_1#0): the keys around it, our real flight, the situation, and what the three readers call it.
No video, no GPU, nothing pressed.

    python tools/brain/backshot_measure.py            -> F:/dev/maple-corpus/work/utility-plan/step2a/backshot.json

THE CASTS are measurement 7's (amend_shot.py's `_casts`: amend/shot/<NAME>.json; BK: step2a/BK.json from
backshot_amend.py). A CHORDED cast = a press cast with a jump key-down within 0.25 s of its attack key-down (tj).
  f (facing)    the side of the last walk key-down before the attack key-down (+1 right, -1 left)
  B             a walk key of side -f DOWN AT the jump key-down (down <= tj < up)
  A             that last walk key-down (side f)
  keys class    KB  = B down at tj and A's down after B's down (the user's description: away, jump, toward, shoot)
                FWD = a key of side f down at tj and none of side -f
                NONE_AT_J = no walk key down at tj (an A press in the chord or before it = a "start"; none = straight up)
                other = anything else
  flight        take-off = the first frame from tj - 0.05 s on whose place is air (capload's Place, our keys known);
                x0 = our feet's x on the frame before it; landing = the first stand / rope frame after the take-off
                (at most 1.5 s), x1 its x. dx = x1 - x0; along = dx * f (+ = toward the side shot)
  motion class  back = along <= -T, fwd = along >= T, place = |along| < T; T = 0.25 x the character's hop
                (us.hop_px: walk speed x air time) - JenkinsJob2 84.5 px -> T 21 px
  BACKWARD SHOT = keys class KB AND motion back (the definition tested here; both halves reported separately)
The situation at the attack key-down (frame at(ta)): the box = a live mob with 0 < dx * f <= R and its feet within the
capture's band from the floor left (amend_shot's `band`, `floor left` as there); behind = the same on side -f; near100
= a live mob with |dx| <= 100 and its feet in the band, either side; hp share = hp / hp_max; the mob shot at = the
cast's reacted mob (amend's `tg`) else the nearest in the box in front - its |dx| at the jump key-down's frame and at
the landing frame; room behind = the floor node's end on side -f minus x0 (the platform of the last stand frame).
The readers: the Motor's cut (style_fit.cut over the whole capture: the gesture whose attack key-down is the cast's),
measurement 7's kind (amend `_casts`), the open loop's row (replay_combat.ROWS: the kind -> row, else left out).
"""
import bisect
import collections
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from capload import LIVE  # noqa: E402
import style_fit as sf  # noqa: E402
from neuro.config import CORPUS  # noqa: E402

OUT = Path(CORPUS) / "work" / "utility-plan" / "step2a"
SHOT = Path(CORPUS) / "work" / "utility-plan" / "amend" / "shot"
BK = "20261211_231719_1#0"
R_OF = {"JJ2": 300.0, "M1": 400.0, "M2": 400.0, "M3": 400.0, "REF": 400.0, "BK": 330.0}
ROWS = {"moving jump": "single.jump.moving", "jump in place": "single.jump.place", "ground": "single.ground",
        "held": "single.hold"}
CHORD = 0.25


def name_of(cap):
    return "BK" if cap == BK else next(k for k, v in sf.CAPS.items() if v == cap)


def stats(v, nd=3):
    v = [float(x) for x in v if x is not None and not (isinstance(x, float) and np.isnan(x))]
    if not v:
        return {"n": 0}
    a = np.asarray(v)
    return {"n": len(a), "min": round(float(a.min()), nd), "p10": round(float(np.percentile(a, 10)), nd),
            "p50": round(float(np.median(a)), nd), "p90": round(float(np.percentile(a, 90)), nd),
            "max": round(float(a.max()), nd)}


def per_capture(cap):
    name = name_of(cap)
    cp, key_role, state = sf.load(cap)
    rows_json = json.loads(((OUT if name == "BK" else SHOT) / f"{name}.json").read_text(encoding="utf-8"))
    casts, band, R = rows_json["_casts"], rows_json["band"], R_OF[name]
    roles = cp.profile.roles()
    jkey, akey = roles["jump"], roles["attack"]
    hop = float(cp.facts()["us.hop_px"])
    T_ = 0.25 * hop
    cutg = sf.cut(cp.keys, key_role, state)["gestures"]
    heads = sorted((g["ta"], n) for n, g in enumerate(cutg) if "ta" in g)
    hta = [h[0] for h in heads]

    def nearest(lst, t, tol=0.002):                       # the cast's t is rounded to 1 ms in the JSON
        k = bisect.bisect_left(lst, t - tol)
        return k if k < len(lst) and abs(lst[k] - t) <= tol else None
    W = cp.walk_presses()                              # (down, up, key)
    wd = [w[0] for w in W]
    J = sorted(cp.pr.get(jkey, []))
    jt = [x[0] for x in J]
    AP = sorted(cp.pr.get(akey, []))
    apd = [a for a, _ in AP]
    T, me, place = cp.T, cp.me, cp.place

    def sgn(k):
        return 1 if k == "right" else -1

    def floor_i(i):
        k = i
        while k > 0 and T[i] - T[k] < 1.0 and place[k] != cp.STAND:
            k -= 1
        return k

    def mobs_box(i, f, gy, lo=0.0, hi=None):
        hi = R if hi is None else hi
        return sorted(((m[2] - me[i, 0]) * f, m[0]) for m in cp.mobs[i] if m[5] in LIVE
                      and lo < (m[2] - me[i, 0]) * f <= hi and band[0] <= m[3] - gy <= band[1])

    out = []
    prev = None
    for c in casts:
        rec = {"cap": cap, "name": name, "t": c["t"], "kind7": c["kind"], "how": c["how"], "ok": c["ok"]}
        rec["row"] = ROWS.get(c["kind"], "left out")
        if prev is not None:
            rec["prev_kind7"], rec["prev_gap"] = prev["kind7"], round(c["t"] - prev["t"], 3)
            rec["prev_back"] = prev.get("back_shot", False)
        prev = rec
        out.append(rec)
        if c["how"] != "press":
            g = next((g for g in cutg if g.get("kind") == "held_shot" and g["ta"] <= c["t"] <= g["ta"] + g["ah"]), None)
            rec["cut"] = None if g is None else {"kind": g["kind"]}
            continue
        ka = nearest(apd, c["t"])
        ta, tau = AP[ka] if ka is not None else (c["t"], None)
        kh = nearest(hta, ta)
        g = cutg[heads[kh][1]] if kh is not None else None
        if g is None:                                     # (a press inside a head's swing: the head's double tap)
            g = next((g for g in cutg if "ta" in g and any(abs(g["t"] + x[0] - ta) < 1e-3 for x in g.get("x", []))), None)
            rec["cut"] = None if g is None else {"kind": g["kind"] + " (its double tap x)"}
        else:
            rec["cut"] = {k: (round(v, 3) if isinstance(v, float) else v) for k, v in g.items()
                          if k in ("kind", "side", "walk", "moving", "lead", "tgap", "wup", "off", "jh", "ah", "after", "gap")}
        j = bisect.bisect_right(jt, ta + CHORD) - 1
        if j < 0 or abs(ta - jt[j]) > CHORD:
            continue
        tj, tju = J[j]
        rec["tj"] = tj
        last = bisect.bisect_right(wd, ta) - 1
        if last < 0:
            continue
        f = sgn(W[last][2])
        rec["f"] = f
        down_at_j = [w for w in W if w[0] <= tj and (w[1] is None or w[1] > tj)]
        Bs = [w for w in down_at_j if sgn(w[2]) == -f]
        Fs = [w for w in down_at_j if sgn(w[2]) == f]
        Aw = W[last]
        if Bs and Aw[0] > max(b[0] for b in Bs):
            kc = "KB"
        elif Fs and not Bs:
            kc = "FWD"
        elif not down_at_j:
            kc = "NONE_AT_J"
        else:
            kc = "other"
        rec["keys"] = kc
        # the flight
        i = cp.at(tj - 0.05) + 1                        # the first stand / rope -> air change from tj - 0.05 s on
        while i < cp.n - 1 and not (place[i] == cp.AIR and place[i - 1] != cp.AIR) and T[i] < tj + 0.4:
            i += 1
        if not (place[i] == cp.AIR and place[i - 1] != cp.AIR):
            rec["motion"] = "no flight"
            continue
        i0 = i - 1
        k = i
        while k < cp.n - 1 and place[k] not in (cp.STAND, cp.ROPE) and T[k] - T[i] < 1.5:
            k += 1
        if np.isnan(me[i0, 0]) or np.isnan(me[k, 0]) or place[k] not in (cp.STAND, cp.ROPE):
            rec["motion"] = "unseen"
            continue
        dx = float(me[k, 0] - me[i0, 0])
        along = dx * f
        rec.update(dx=round(dx, 1), along=round(along, 1), takeoff=float(T[i]), landing=float(T[k]),
                   land_place="rope" if place[k] == cp.ROPE else "stand",
                   motion="back" if along <= -T_ else "fwd" if along >= T_ else "place", T_px=round(T_, 1), hop=hop)
        # a knockback: our HP fell between 0.3 s before the jump key-down and the landing
        hf = cp.step(cp.hp, tj - 0.3, T[k] - tj + 0.3, -1)
        rec["hp_fall"] = None if hf is None else [hf[0], round(float(hf[1]) - 0.3, 3)]
        a_ = cp.at(T[i0] - 0.1)
        rec["v_pre"] = None if np.isnan(me[a_, 0]) or T[i0] - T[a_] < 0.05 else \
            round(float((me[i0, 0] - me[a_, 0]) / (T[i0] - T[a_]) * f))       # px/s along f before the take-off
        rec["back_shot"] = kc == "KB" and rec["motion"] == "back"
        rec["back_motion"] = rec["motion"] == "back" and hf is None
        # the keys' moments against the jump key-down
        km = {"jump_up": tju - tj, "att_down": ta - tj, "att_up": (tau - tj) if tau is not None else None,
              "A_down": Aw[0] - tj, "A_up": (Aw[1] - tj) if Aw[1] is not None else None, "A_key": Aw[2]}
        if Bs:
            b = max(Bs, key=lambda w: w[0])
            km.update(B_down=b[0] - tj, B_up=(b[1] - tj) if b[1] is not None else None, B_key=b[2])
            if b[1] is not None:
                km["overlap"] = b[1] - Aw[0]          # + = A and B both down this long; - = a gap between
        rec["km"] = {k_: (round(v, 4) if isinstance(v, float) else v) for k_, v in km.items()}
        # the situation at the attack key-down
        ic = cp.at(ta)
        if np.isnan(me[ic, 0]):
            continue
        fi = floor_i(ic)
        gy = me[fi, 1] if place[fi] == cp.STAND and not np.isnan(me[fi, 1]) else me[ic, 1]
        front, behind = mobs_box(ic, f, gy), mobs_box(ic, -f, gy)
        near = sorted(abs(m[2] - me[ic, 0]) for m in cp.mobs[ic] if m[5] in LIVE and abs(m[2] - me[ic, 0]) <= 100
                      and band[0] <= m[3] - gy <= band[1])
        hp, hpm = cp.hp[ic], cp.hp_max[ic]
        rec.update(front=[round(d) for d, _ in front], behind=[round(d) for d, _ in behind], near100=[round(d) for d in near],
                   hp_share=round(hp / hpm, 3) if hp is not None and hpm else None)
        tid = c["tg"]["id"] if c.get("tg") else (front[0][1] if front else None)
        rec["target_from"] = "reacted" if c.get("tg") else ("nearest in box" if front else None)
        if c.get("tg"):
            rec["reacted_dx"] = c["tg"]["dx"]
        if tid is not None:
            def dist(ii):
                m = next((m for m in cp.mobs[ii] if m[0] == tid), None)
                return None if m is None or np.isnan(me[ii, 0]) else round(float(abs(m[2] - me[ii, 0])), 1)
            rec["tgt_before"], rec["tgt_after"] = dist(cp.at(tj)), dist(k)
            rec["tgt_id"] = tid
        # room behind on the floor we took off from
        fl = i0
        while fl > 0 and place[fl] != cp.STAND and T[i0] - T[fl] < 1.0:
            fl -= 1
        p = cp.g.platforms.get(int(cp.node[fl])) if place[fl] == cp.STAND else None
        if p is not None:
            x0 = me[i0, 0]
            rec["room_behind"] = round(float((x0 - p.left) if f == 1 else (p.right - x0)), 1)
            rec["room_open"] = bool(p.open_left if f == 1 else p.open_right)
            rec["floor_len"] = round(float(p.right - p.left))
        rec["me0"] = [round(float(me[i0, 0]), 1), round(float(me[i0, 1]), 1)]
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    st = sf.stretches()
    caps = sorted({c for c, _ in st.values()}) + [BK]
    allrows = {}
    for cap in caps:
        print("...", cap, flush=True)
        allrows[cap] = per_capture(cap)
    groups = [(n, c, iv, "fit" if n in sf.FIT else "graded" if n in sf.GRADE else "-") for n, (c, iv) in st.items()]
    groups.append(("BK", BK, None, "new"))
    table, cases = [], []
    for n, cap, iv, role in groups:
        rows = [r for r in allrows[cap] if iv is None or any(a <= r["t"] < b for a, b in iv)]
        for r in rows:
            r.setdefault("stretch", n)
        ch = [r for r in rows if "tj" in r]
        bk = [r for r in ch if r.get("back_shot")]
        bm = [r for r in ch if r.get("back_motion")]
        line = {"stretch": n, "role": role, "casts": len(rows), "chorded": len(ch), "back": len(bk),
                "back_motion": len(bm), "back_motion_keys": dict(collections.Counter(r.get("keys") for r in bm)),
                "knockback_back": sum(1 for r in ch if r.get("motion") == "back" and r.get("hp_fall")),
                "kind7_of_back_motion": dict(collections.Counter(r["kind7"] for r in bm)),
                "share": round(len(bk) / max(len(rows), 1), 3),
                "keys_KB": sum(1 for r in ch if r.get("keys") == "KB"),
                "motion_back": sum(1 for r in ch if r.get("motion") == "back"),
                "KB_by_motion": dict(collections.Counter(r.get("motion") for r in ch if r.get("keys") == "KB")),
                "back_by_keys": dict(collections.Counter(r.get("keys") for r in ch if r.get("motion") == "back")),
                "kind7_of_back": dict(collections.Counter(r["kind7"] for r in bk)),
                "row_of_back": dict(collections.Counter(r["row"] for r in bk)),
                "cut_of_back": dict(collections.Counter(
                    (r["cut"] or {}).get("kind", "?") + f" side={'A' if (r['cut'] or {}).get('side') == r['km']['A_key'] else 'B'}"
                    f" moving={(r['cut'] or {}).get('moving')} walk={(r['cut'] or {}).get('walk')}" for r in bk)),
                "turn_in_chord": sum(1 for r in rows if r["kind7"] == "turn in chord"),
                "turn_in_chord_by": dict(collections.Counter(f"{r.get('keys')}/{r.get('motion')}" for r in rows
                                                             if r["kind7"] == "turn in chord"))}
        table.append(line)
        print(json.dumps(line))
    for cap in caps:
        cases += allrows[cap]
    (OUT / "backshot.json").write_text(json.dumps({"table": table, "casts": cases}, indent=1, default=str), encoding="utf-8")
    print(OUT / "backshot.json")


if __name__ == "__main__":
    main()
