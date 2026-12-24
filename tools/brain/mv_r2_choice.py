"""Movement plan, wave 2, R2 questions 3-5: where the user goes next, what is left behind, what could not be seen. Definitions
(journey, decision moment, in view, "node" / "shoot"): mv_r2_lib.

    python tools/brain/mv_r2_choice.py REF K1 K2 [--at end|key|leave]    -> R2/choice[_<at>].json + choice_rows_<s>.pkl

--at       the decision moment: end (default) = the last cast's cycle over, or the leaving if that came first; key = the last cast's
           attack key; leave = the last standing frame on the floor
DESTINATION   STAND = the floor stood on at the next cast; AIM = the floor of the mob that cast killed (node; none when it killed
           nothing or on a map of flyers)
RULES (all over the floors other than the one left; a rule ranks floors, its first choice = the best)
  nearest       the fewest seconds to a cell from which a live mob in view can be shot
  nearest px    the same by straight distance from our feet to the mob
  most          the most live mobs in view (ties: the nearer)
  rate          mobs / (seconds there + tk x mobs), tk = 1.02 s x the capture's casts a kill
  ahead         `nearest` among the mobs on the side we last moved to (sign of x between the last two casts), else `nearest`
  loop          the most common next floor of the floor left (learnt from the capture's other journeys)
  draft         the plan's policy (mv_c_policies.UserLike, delta 2.5, lam 1): mobs known (in view + remembered) + mobs believed
                back on points out of view, over the seconds there + 2.5 + clearing
  draft used    the same among the floors the user cast from at least 1 % of the time
  seen first    the fitted choice (- seconds + 1.46 + 0.40 log2 of the mobs) among the floors with a live mob in view; `draft used`
                only when none is in view
  for floors with NO live mob in view, among the floors the user cast from at least 1 % of the time:
  near unseen   the nearest; longest = the longest since it was last in view; loop = as above, those floors only
chance     the same score for a floor drawn at random from the rule's own candidates
"""
import argparse
import collections
import json
import pickle

import numpy as np

import mv_r2_lib as L

EXP_OF = {14: 28., 19: 41., 21: 45.}


def rank(d, key):
    return [f for f in sorted(d, key=key)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*", default=["REF", "K1", "K2"])
    ap.add_argument("--at", default="end")
    a = ap.parse_args()
    out = {}
    for s in a.names:
        out[s] = one(s, a.at)
    tag = "" if a.at == "end" else f"_{a.at}"
    if len(a.names) == 1:
        tag += f"_{a.names[0]}"
    (L.OUT / f"choice{tag}.json").write_text(json.dumps(out, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")


def draft(b, W, K, r, home, lam=1.0, delta=2.5, tk=1.35):
    """floor -> the plan's score, the best cell of each floor (EXP and blows by kind on a mixed map, else every mob alike)"""
    vs = lambda ks: worth(b.s, ks, tk)  # noqa: E731
    h_out = L.HAZARD.get(b.s, .003)
    act = b.dt[~b.rest].sum()
    ours = len(b.kills) / act
    A = W.C * .95
    free = W.np - 1.35 * A if W.np > 2 * A else W.np * .7
    bb = (A * h_out + ours) / free
    Tr = 1 / (bb + h_out)
    dinf = min(bb * Tr, .6)
    pc = K["ptcell"]
    tau = np.minimum(r.t - r.lt[pc], 1e4)
    pts = dinf * (1 - np.exp(-tau / Tr))
    pv, ps = vs(W.pk)
    val, tim = lam * (W.WP @ (pts * pv)), lam * (W.WP @ (pts * ps))
    mobs = r.live2 + [m for m in r.mem]
    if mobs:
        age = np.array([0.0] * len(r.live2) + [m[5] for m in r.mem])
        mv, ms = vs([k if k is not None else K["kind"].get(m[0]) for m in mobs for k in (m[1],)])
        wt = np.exp(-(h_out + .003) * age)
        val, tim = val + L.win(W, mobs) @ (wt * mv), tim + L.win(W, mobs) @ (wt * ms)
    d = W.D[home, :W.nf]
    sc = val / (d + delta + tim)
    K["believed"] = {f: float((W.WP[c] @ (pts * (tau > .2))).max()) for f, c in K["cells"].items()}
    return {f: float(sc[c].max()) for f, c in K["cells"].items()}


def worth(s, kinds, tk):
    """(EXP, seconds to kill) of each kind; a map of one kind: 1 and tk"""
    k = L.KINDS.get(s)
    if k is None:
        return np.ones(len(kinds)), np.full(len(kinds), tk)
    cast = L.char(s)["cast"]
    z = [k.get(int(q), (0.0, 1.0)) if q is not None else (39.0, 1.0) for q in kinds]
    return np.array([a for a, _ in z]), np.array([cast * n for _, n in z])


def one(s, at):
    b = L.bundle(s)
    W = L.world(b)
    J = L.journeys(b)
    n_all, n_rest = len(J), sum(j["rest"] for j in J)
    J = [j for j in J if not any(a - 1 <= j["te"] <= z + 1 or a - 1 <= j["t2"] <= z + 1 for a, z in L.PLAIN.get(s, ()))]
    J = [j for j in J if not j["rest"] and np.isfinite(j["x"]) and np.isfinite(j["x2"])]
    look = L.Look(b)
    for j in J:
        j["tt"] = {"end": j["td"], "key": min(j["tc"], j["t_leave"]), "leave": j["t_leave"]}[at]
    S = look.snaps([j["tt"] for j in J])
    SL = look.snaps([j["t_leave"] for j in J])
    SA = look.snaps([float(b.T[min(j["arr"], b.n - 1)]) for j in J])
    SA2 = look.snaps([min(float(b.T[min(j["arr"], b.n - 1)]) + 0.5, j["t2"] - .02) if j["t2"] > b.T[min(j["arr"], b.n - 1)] else j["t2"] for j in J])
    kills = max(1, len(b.kills))
    tk = L.char(s)["cast"] * len(b.casts) / kills
    RX, RU, RD = L.char(s)["sh"]
    K = dict(kind={m[0]: m[1] for v in b.mobs for m in v}, cells=look.cells, ptcell=np.array([L.cell(W, b.rep.get(int(n), int(n)), x, y) for n, x, y in zip(W.pn, W.px, W.py)]))
    cnt = collections.Counter(c["floor"] for c in b.casts)
    used = {f for f, n in cnt.items() if n >= 0.01 * len(b.casts) and f in look.cells}
    follow = collections.defaultdict(collections.Counter)
    for j in J:
        follow[j["a"]][j["b"]] += 1
    vics = collections.defaultdict(set)
    for k in b.kills:
        if k["cast"] is not None and k["vic"]:
            vics[k["cast"]].add(k["vic"][0])
    modes = ("shoot",) if s in L.FLY else ("node", "shoot")
    rows = []
    for u, (j, r, sl, sa, sb) in enumerate(zip(J, S, SL, SA, SA2)):
        if r is None or r.blind:
            continue
        gone = vics[j["n"]]
        i = L.ix(b, j["tt"])
        home = L.cell(W, j["a"], b.x[i], b.y[i])
        r.live2 = [m for m in r.live if m[0] not in gone]
        r.mem = [m for m in r.mem if m[0] not in gone]
        d = W.D[home, :W.nf]
        w = dict(j=u, a=j["a"], b=j["b"], t=j["tt"], s=j["s"], hops=j["hops"], leaving=j["leaving"], home=home, live=r.live2, share=r.share[j["b"]],
                 aim=int(j["vic"][0][4]) if j["vic"] and s not in L.FLY else None, vic=j["vic"][0][0] if j["vic"] else None, t2=j["t2"],
                 x=float(b.x[i]), y=float(b.y[i]), x2=j["x2"], y2=j["y2"], secs=float(d[look.cells[j["b"]]].min()), kill=j["kill"],
                 sp_seen=bool(np.isfinite(b.cam[i][0]) and 0 <= j["x2"] - b.cam[i][0] <= L.SW and 0 <= j["y2"] - b.cam[i][1] <= L.SH))
        w["seen"] = {f: (r.t - q[0], q[1]) for f, q in r.seen.items()}
        sn = r.seen.get(j["b"])
        w["unseen_s"], w["held_then"] = (r.t - sn[0], sn[1]) if sn else (None, None)
        w["vic_in_view"] = w["vic"] in {m[0] for m in r.live2} if w["vic"] is not None else None
        prev = b.casts[j["n"] - 1] if j["n"] else None
        hd = np.sign(b.x[b.casts[j["n"]]["i"]] - b.x[prev["i"]]) if prev else 0
        fw = follow[j["a"]].copy()
        fw[j["b"]] -= 1
        loop = [f for f, n in fw.most_common() if n > 0]
        w["orders"], w["cands"] = {}, {}
        for mode in modes:
            pf = L.per_floor(W, look, d, r.live2, tk, mode, *worth(s, [m[1] for m in r.live2], tk))
            here = pf.pop(j["a"], None)
            w["class_" + mode] = j["b"] in pf
            w["n_floors_" + mode] = len(pf)
            w["here_" + mode] = here
            w["pf_" + mode] = pf
            o = w["orders"]
            o[mode + " nearest"] = rank(pf, lambda f: pf[f][0])
            o[mode + " most"] = rank(pf, lambda f: (-pf[f][1], pf[f][0]))
            o[mode + " rate"] = rank(pf, lambda f: -pf[f][2])
            if hd:
                pa = L.per_floor(W, look, d, [m for m in r.live2 if (m[2] - w["x"]) * hd > 0], tk, mode)
                pa.pop(j["a"], None)
                o[mode + " ahead"] = rank(pa, lambda f: pa[f][0]) + [f for f in o[mode + " nearest"] if f not in pa]
            else:
                o[mode + " ahead"] = o[mode + " nearest"]
            w["stay_" + mode] = bool(here and (not pf or here[2] >= max(z[2] for z in pf.values())))
            if mode == "node":
                px = {}
                for m in r.live2:
                    if m[4] in look.cells and m[4] != j["a"]:
                        px[m[4]] = min(px.get(m[4], 1e9), float(np.hypot(m[2] - w["x"], m[3] - w["y"])))
                o["node nearest px"] = rank(px, lambda f: px[f])
            # floors with nothing in view
            no = [f for f in used if f not in pf and f != j["a"]]
            o[mode + "|none near unseen"] = sorted(no, key=lambda f: d[look.cells[f]].min())
            o[mode + "|none longest"] = sorted(no, key=lambda f: r.seen.get(f, (-1,))[0])
            o[mode + "|none loop"] = [f for f in loop if f not in pf]
            w["none_cands_" + mode] = len(no)
            w["none_ok_" + mode] = j["b"] in no
        dr = draft(b, W, K, r, home, tk=tk)
        # one line per used floor for the fit in mv_r2_more.py
        lastc = {}
        for c in b.casts[:j["n"] + 1]:
            lastc[c["floor"]] = c["t"]
        pf = w["pf_shoot"]
        w["feat"] = {}
        for f in used - {j["a"]}:
            c = look.cells[f]
            q = c[d[c].argmin()]
            w["feat"][f] = dict(secs=float(d[q]), n=pf[f][1] if f in pf else 0, tn=pf[f][0] if f in pf else None, believed=K["believed"][f],
                                since=r.t - lastc[f] if f in lastc else 1e3, share=r.share[f], ahead=float(np.sign(W.cx[c].mean() - w["x"]) * hd if len(c) < 60
                                else 0), up=float(np.sign(w["y"] - W.cy[q])))
        w["draft_stay"] = dr[j["a"]] >= max(v for f, v in dr.items() if f != j["a"])
        w["orders"]["draft"] = sorted((f for f in dr if f != j["a"] and dr[f] > 0), key=lambda f: -dr[f])
        w["orders"]["draft used"] = [f for f in w["orders"]["draft"] if f in used]
        # seen first (the fitted choice among the floors with a live mob in view), the draft's belief only when none is in view
        z = {f: -v[0] + 1.46 + .40 * np.log2(v[1]) for f, v in w["pf_shoot"].items()}
        w["orders"]["seen first"] = sorted(z, key=lambda f: -z[f]) + [f for f in w["orders"]["draft used"] if f not in z]
        w["orders"]["loop"] = loop
        w["n_loop"] = len(set(used) - {j["a"]})
        w["n_draft"] = sum(1 for f in dr if f != j["a"] and dr[f] > 0)
        # what was left behind, at the leaving
        if sl is not None and not sl.blind:
            il = j["il"]
            x, y = float(b.x[il]), float(b.y[il])
            hdg = np.sign(j["x2"] - x) or 1
            lv = [m for m in sl.live if m[0] not in gone and m[0] != w["vic"]]
            sh = [m for m in lv if abs(m[2] - x) <= RX and RU <= m[3] - y <= RD]
            own = [m for m in lv if m[4] == j["a"]] if s not in L.FLY else sh
            w["left_mobs"] = [dict(id=m[0], kind=m[1], x=m[2], y=m[3], dx=m[2] - x, own=m[4] == j["a"], next=m[0] == w["vic"],
                                   reach=abs(m[2] - x) <= RX and RU <= m[3] - y <= RD) for m in sl.live if m[0] not in gone]
            w["t_leave"], w["last_kill_no_victim"] = j["t_leave"], bool(b.casts[j["n"]]["exp"] > 0 and not gone)
            w["left_own"], w["left_shoot"] = [round((m[2] - x) * hdg) for m in own], [round((m[2] - x) * hdg) for m in sh]
            w["left_own_abs"] = [round(abs(m[2] - x)) for m in own]
            w["left_next"] = bool(w["vic"] is not None and any(m[0] == w["vic"] for m in sl.live) and
                                  any(m[0] == w["vic"] and abs(m[2] - x) <= RX and RU <= m[3] - y <= RD for m in sl.live))
        for nm, z in (("arr", sa), ("arr5", sb)):
            if z is not None and not z.blind:
                x, y = (float(b.x[j["arr"]]), float(b.y[j["arr"]])) if nm == "arr" else (j["x2"], j["y2"])
                w[nm + "_on"] = sum(m[4] == j["b"] for m in z.live)
                k = min(max(L.ix(b, z.t), 0), b.n - 1)
                gx, gy = float(b.x[k]), y
                w[nm + "_sh"] = sum(abs(m[2] - gx) <= RX and RU <= m[3] - gy <= RD for m in z.live)
        rows.append(w)
    R = report(s, rows, n_all, n_rest, modes, at)              # (adds each row's `hit`, `hit2`)
    if s in L.GROUND:
        g = L.GROUND[s]
        R["without_ground"] = report(s + f" without journeys that start or end on the ground floor ({g})", [r for r in rows if g not in (r["a"], r["b"])],
                                     n_all, n_rest, modes, at)
    (L.OUT / f"choice_rows_{s}{'' if at == 'end' else '_' + at}.pkl").write_bytes(pickle.dumps(rows))
    return R


def pct(k, n):
    return f"{k / max(1, n):6.1%} ({k} of {n})"


def report(s, rows, n_all, n_rest, modes, at):
    n = len(rows)
    R = dict(journeys=n_all, with_rest=n_rest, used=n, leaving=sum(r["leaving"] for r in rows), seconds=L.q([r["s"] for r in rows]))
    print(f"\n######## {s}, decision at: {at}. {n_all} journeys, {n_rest} with a rest, {n} used; the last cast thrown in / after the leaving: "
          f"{pct(R['leaving'], n)}; end of the last cast -> next cast {L.qs([r['s'] for r in rows])} s")
    print("floors with live mobs in view, other than the one left:", {m: L.qs([r["n_floors_" + m] for r in rows], 0) for m in modes},
          "| live mobs in view:", L.qs([len(r["live"]) for r in rows], 0))
    for m in modes:
        c = sum(r["class_" + m] for r in rows)
        print(f"  [{m}] destination has a live mob in view: {pct(c, n)}; none in view: {pct(n - c, n)}")
        R["class_" + m] = [c, n]
    v = [r for r in rows if r["vic"] is not None]
    k = sum(bool(r["vic_in_view"]) for r in v)
    print(f"  the very mob the next cast killed was live in view at the decision: {pct(k, len(v))}")
    R["victim_in_view"] = [k, len(v)]
    R["rules"] = {}

    def score(nm, sel, cands, aim):
        o = [(r["orders"].get(nm, []), r) for r in sel]
        has = [(z, r) for z, r in o if z]
        f1 = sum(z[0] == r["b"] for z, r in has)
        f2 = sum(r["b"] in z[:2] for z, r in has)
        ch = sum((r["b"] in z) / len(z) for z, r in has)
        ch2 = sum((r["b"] in z) * min(1, 2 / len(z)) for z, r in has)
        e1 = sum(z[0] in (r["b"], r["aim"]) for z, r in has)
        d = dict(n=len(sel), chose=len(has), first=f1, first_two=f2, chance=ch / max(1, len(has)), chance_two=ch2 / max(1, len(has)), stand_or_aim=e1)
        print(f"    {nm:26s} chose {len(has):4d} of {len(sel):4d}; first {f1 / max(1, len(has)):6.1%}  first two {f2 / max(1, len(has)):6.1%}   "
              f"chance {d['chance']:6.1%} / {d['chance_two']:6.1%}" + (f"   first = stand or aim floor {e1 / max(1, len(has)):6.1%}" if aim else ""))
        return d
    for m in modes:
        for lab, sel in (("all journeys", rows), ("destination with a live mob in view", [r for r in rows if r["class_" + m]]),
                         ("not thrown while leaving", [r for r in rows if not r["leaving"]]),
                         ("a choice: 2 or more floors with mobs", [r for r in rows if r["n_floors_" + m] >= 2 and r["class_" + m]])):
            print(f"  [{m}] {lab}:")
            R["rules"][f"{m}: {lab}"] = {nm: score(f"{m} {nm}", sel, None, s not in L.FLY)
                                         for nm in ("nearest", "nearest px", "most", "rate", "ahead") if not (m == "shoot" and nm == "nearest px")}
        sel = [r for r in rows if r["none_ok_" + m]]
        print(f"  [{m}] destination with NO live mob in view (and one of the floors used):")
        R["rules"][f"{m}: none in view"] = {nm: score(f"{m}|none {nm}", sel, None, False) for nm in ("near unseen", "longest", "loop")}
    print("  over all journeys:")
    R["rules"]["any"] = {nm: score(nm, rows, None, False) for nm in ("loop", "draft", "draft used", "seen first")}
    R["stay"] = {m: [sum(r["stay_" + m] for r in rows), n] for m in modes}
    R["draft_stay"] = [sum(r["draft_stay"] for r in rows), n]
    print("  the rule would have stayed on the floor left: rate", {m: pct(*v) for m, v in R["stay"].items()}, "draft", pct(*R["draft_stay"]))
    # every rule fails
    nms = [f"{m} {x}" for m in modes for x in ("nearest", "nearest px", "most", "rate")] + \
          [f"{m}|none {x}" for m in modes for x in ("near unseen", "longest", "loop")]
    for r in rows:
        r["hit"] = [x for x in nms if r["orders"].get(x) and (r["orders"][x][0] == r["b"]) and ("|none" not in x or not r["class_" + x.split("|")[0]])]
        r["hit2"] = [x for x in nms if r["b"] in r["orders"].get(x, [])[:2] and ("|none" not in x or not r["class_" + x.split("|")[0]])]
    f1, f2 = sum(not r["hit"] for r in rows), sum(not r["hit2"] for r in rows)
    R["every_rule_fails"] = dict(first=f1, first_two=f2, n=n)
    print(f"  no rule's first choice: {pct(f1, n)}; not among any rule's first two: {pct(f2, n)}")
    # leaving
    z = [r for r in rows if "left_own" in r]
    R["left"] = {}
    for key, nm in (("left_own", "on the floor left (its mobs in view)"), ("left_shoot", "within the reach of where we stood")):
        c = [len(r[key]) for r in z]
        dist = [abs(v) for r in z for v in r[key]]
        near = [min(map(abs, r[key])) for r in z if r[key]]
        front = [v > 0 for r in z for v in r[key]]
        R["left"][key] = dict(any=[sum(x > 0 for x in c), len(z)], count=L.q(c, 0), counts=dict(collections.Counter(c)), dist=L.q(dist, 0),
                              nearest=L.q(near, 0), toward=float(np.mean(front)) if front else None)
        print(f"  leaving: live mobs {nm}: at least one {pct(sum(x > 0 for x in c), len(z))}; counts {dict(sorted(collections.Counter(c).items()))}; "
              f"distance {L.qs(dist, 0)}; the nearest {L.qs(near, 0)}; on the side we went to {np.mean(front) if front else 0:.0%}")
    both = [r for r in z if any(abs(v) <= L.char(s.split()[0])["sh"][0] for v in r["left_own"])]
    R["left_own_in_reach"] = [len(both), len(z)]
    R["left_next"] = [sum(r["left_next"] for r in z), len(z)]
    print(f"  leaving: a live mob on the floor left AND within reach sideways: {pct(len(both), len(z))}; its nearest "
          f"{L.qs([min(abs(v) for v in r['left_own']) for r in both], 0)}; the next cast's own victim was already in reach at the leaving: "
          f"{pct(R['left_next'][0], len(z))}")
    # out of view
    R["view"] = {}
    for lab, sel in (("fully out of view", [r for r in rows if r["share"] == 0]), ("partly in view", [r for r in rows if 0 < r["share"] < 1]),
                     ("fully in view", [r for r in rows if r["share"] == 1])):
        e = dict(n=len(sel), of=n, unseen_s=L.q([r["unseen_s"] for r in sel], 1), held_then=dict(collections.Counter(r["held_then"] for r in sel)),
                 never_seen=sum(r["unseen_s"] is None for r in sel), secs=L.q([r["s"] for r in sel]))
        for key in ("arr_on", "arr_sh", "arr5_on", "arr5_sh"):
            c = [r[key] for r in sel if key in r]
            e[key] = dict(q=L.q(c, 0), mean=float(np.mean(c)) if c else None, none=float(np.mean(np.array(c) == 0)) if c else None)
        R["view"][lab] = e
        print(f"  destination floor {lab}: {pct(len(sel), n)}; last in view {L.qs([r['unseen_s'] for r in sel], 1)} s before, mobs on it then "
              f"{dict(sorted(e['held_then'].items(), key=str))}; journey {L.qs([r['s'] for r in sel])} s\n      on arrival, mean mobs (share with none): "
              + "; ".join(f"{t} {e[key]['mean'] or 0:.2f} ({e[key]['none'] or 0:.0%})" for key, t in
                          (("arr_on", "on the floor"), ("arr_sh", "in reach"), ("arr5_on", "on the floor 0.5 s later"), ("arr5_sh", "in reach 0.5 s later"))))
    sp = sum(r["sp_seen"] for r in rows)
    R["spot_in_view"] = [sp, n]
    print(f"  the very spot of the next cast was inside the picture at the decision: {pct(sp, n)}")
    return R


if __name__ == "__main__":
    main()
