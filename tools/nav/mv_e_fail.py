"""Movement plan, measurement E (user), question 1's failures and corrections, and question 4 (jumps while travelling).

    python tools/nav/mv_e_fail.py [--draw]      # -> E/failures.json, E/travel.json (+ E/cases/miss_*.png)

ROPE ATTEMPT: we leave a floor into the air with `up` down at some moment before the next support, the feet passing a
rope within 40 px in x while at its height (its top .. its bottom + 10 px). Caught = the next support is a rope.
  why a miss: `short` = never within 10 px of the rope; `no up` = within 10 px while up was not down; `throwing` = a
  throw key within 0.8 s before (docs/game_rules.md A7: no grab while attacking); `late up` = up pressed less than
  0.12 s before the feet left the 10 px (a key shows 0.05-0.09 s later); `other`
UNDONE: a move A > B, then B > A within 1.5 s of standing on B, with no throw and no kill there.
LATE: the jump key within 0.25 s after the feet left the floor's end (fall, sub "late jump"), against the running jumps
taken in the last 40 px of a floor.
DROP TRIED: jump key with down down while standing; failed = no step off that floor by a drop within 0.4 s.
RETRY: a hop that came back on A, then a jump from A to another floor within 1.5 s, the same direction, no throw between.

TRAVEL (question 4): a stretch = the same walk key's direction held on one node (a release of up to 0.15 s, hops
included), no throw from 0.5 s before to its end, 150 px or more. `clear` = no live mob in its reach on any frame looked
at (10 a second): within 400 px in x and -100 .. +50 px in y of our feet.
"""
import argparse
import bisect
import collections
import json

import numpy as np

from mv_e_cases import sheet, tile
from mv_e_lib import CAPS, OUT, L, load

q, qs = L.q, L.qs


def num(o):
    return o.item()


def rope_attempts(u):
    g, out = u.g, []
    U = u.d.heldarr["up"]
    for n, s in enumerate(u.steps):
        if s["src"] < 0 or s["kind"] in ("walk", "step_on", "drop"):
            continue
        a, b = s["a"], s["b"]
        if s["dst"] < 0:
            r = g.ropes[-1 - s["dst"]]
            out.append(dict(cap=u.s, n=n, t=s["t0"] - u.T[0], rope=s["dst"], ok=True, d0=abs(r.x - s["x0"]), a=a, b=b,
                            src=s["src"], how=s["kind"]))
            continue
        fr = np.arange(a + 1, b + 1)
        if not len(fr) or not U[fr].any() or s["gap"] > 0.3:
            continue
        best = None
        for i, r in enumerate(g.ropes):
            m = (u.y[fr] >= r.top) & (u.y[fr] <= r.bottom + 10)
            if not m.any():
                continue
            dx = np.abs(u.x[fr] - r.x)
            j = fr[np.where(m, dx, 1e9).argmin()]
            dmin = abs(u.x[j] - r.x)
            if dmin <= 40 and (best is None or dmin < best[0]):
                near = fr[(dx <= 10) & m]
                t9 = u.T[near[-1]] if len(near) else 0
                ups = [d for d, _ in u.pr.get("up", []) if d <= t9]
                why = "short" if not len(near) else "no up" if not U[near].any() else \
                    "throwing" if any(t9 - 0.8 < d <= t9 for d, _ in u.pr.get("space", [])) else \
                    "late up" if ups and t9 - ups[-1] < 0.12 else "other"
                best = (dmin, -1 - i, why, float(u.x[j]), float(u.y[j]), len(near))
        if best:
            out.append(dict(cap=u.s, n=n, t=s["t0"] - u.T[0], rope=best[1], ok=False, dmin=best[0], why=best[2],
                            d0=abs(g.ropes[-1 - best[1]].x - s["x0"]), a=a, b=b, src=s["src"], dst=s["dst"], how=s["kind"],
                            near_frames=best[5]))
    # what came after a miss
    for i, r in enumerate(out):
        if not r["ok"]:
            nx = next((z for z in out[i + 1:] if z["ok"]), None)
            r["then_s"] = nx["t"] - r["t"] if nx and nx["rope"] == r["rope"] and nx["t"] - r["t"] < 5 else None
    return out


def others(u):
    T, res = u.T, {}
    mv = [m for m in u.moves]
    exp = u.c.exp
    kills = [float(T[i]) for i in range(1, u.n) if exp[i] is not None and exp[i - 1] is not None and exp[i] > exp[i - 1]]
    cross = [m for m in mv if m["src"] != m["dst"]]
    und = []
    for m, k in zip(cross[:-1], cross[1:]):
        if k["src"] == m["dst"] and k["dst"] == m["src"] and k["t0"] - m["t1"] <= 1.5:
            if not any(m["t1"] - 0.3 <= c <= k["t0"] for c in u.casts) and not any(m["t1"] <= c <= k["t0"] for c in kills):
                und.append(m)
    res["undone"] = und
    res["undone_kinds"] = collections.Counter(m["kind"] for m in und)
    res["cross"] = len(cross)
    late = [s for s in u.steps if s["sub"] == "late jump"]
    run = []
    for s in u.steps:
        if s["kind"] == "jump" and s["dir"] and s["src"] > 0:
            k = u.g.index[s["src"]]
            e = u.g.right[k] - s["x0"] if s["dir"] > 0 else s["x0"] - u.g.left[k]
            if -5 <= e <= 40 and u.g.floor is not None and (u.g.open_right[k] if s["dir"] > 0 else u.g.open_left[k]):
                run.append(s)
    res["late"], res["run"] = late, len(run)
    # drops tried
    tried = fail = 0
    fails = []
    for d in u.jd:
        i = u.at(d)
        if u.lab[i] <= 0 or not u.held(d, "down"):
            continue
        tried += 1
        ok = any(s["kind"] in ("drop", "catch") and -0.05 <= s["t0"] - d <= 0.4 for s in u.steps
                 if abs(s["t0"] - d) < 0.5)
        if not ok:
            fail += 1
            fails.append(float(d))
    res["drop_tried"], res["drop_failed"], res["drop_fails"] = tried, fail, fails
    # retries
    ret = []
    for m, k in zip(mv[:-1], mv[1:]):
        if m["src"] == m["dst"] and m["kind"].startswith("jump") and k["src"] == m["src"] and k["dst"] != k["src"] \
                and k["kind"].startswith("jump") and k["t0"] - m["t1"] <= 1.5 and m["steps"][0]["dir"] == k["steps"][0]["dir"] \
                and not any(m["t0"] <= c <= k["t0"] for c in u.casts) and abs(m["x1"] - m["x0"]) < 40:
            ret.append(m)
    res["retry"] = ret
    rb = [m for m in mv if m["ropes"] and m["src"] == m["dst"]]
    res["rope_back"] = rb
    res["rope_all"] = [m for m in mv if m["ropes"]]
    return res


def travel(u):
    """the stretches of question 4"""
    c, T = u.c, u.T
    L_, R_ = u.d.heldarr["left"], u.d.heldarr["right"]
    dirn = np.where(R_ & ~L_, 1, np.where(L_ & ~R_, -1, 0))
    b = np.flatnonzero(np.diff(np.r_[99, dirn, 99]))
    for a, e in zip(b[:-1], b[1:]):                          # a release of up to 0.15 s inside one direction
        if dirn[a] == 0 and e - a <= 9 and a > 0 and e < u.n and dirn[a - 1] == dirn[e]:
            dirn[a:e] = dirn[a - 1]
    bad = np.zeros(u.n, bool)
    for t in u.casts:
        bad[np.searchsorted(T, t - 0.0):np.searchsorted(T, t + 0.5)] = True
    # the floor per frame: the last support when in the air between two standings on one node
    node = np.zeros(u.n, int)
    for r in u.runs:
        node[r["i0"]:r["i1"] + 1] = r["node"]
    for s in u.steps:
        if s["src"] == s["dst"] and s["src"] > 0:
            node[s["a"]:s["b"] + 1] = s["src"]
    key = dirn * 100000 + node
    key[(dirn == 0) | bad | (node <= 0)] = 0
    b = np.flatnonzero(np.diff(np.r_[0, key, 0]))
    live = ("live", "hit", "tentative")
    st0 = [s["t0"] for s in u.steps]
    out = []
    edges = np.unique(np.r_[0, np.flatnonzero(np.diff(key)) + 1, u.n])
    for a, e in zip(edges[:-1], edges[1:]):
        if key[a] == 0 or e - a < 30:
            continue
        px = abs(u.x[e - 1] - u.x[a])
        if px < 150:
            continue
        d = dirn[a]
        clear, ahead = True, True
        for i in range(a, e, 6):
            for m in c.mobs[i]:
                if m[5] not in live:
                    continue
                dx, dy = m[2] - u.x[i], m[3] - u.y[i]
                if abs(dx) <= 400 and -100 <= dy <= 50:
                    clear = False
                    if dx * d > 0:
                        ahead = False
            if not ahead:
                break
        # a hop of the travel itself: off this floor and back on it inside the stretch (not the jump that ends it)
        js = [s["jk"] for s in u.steps[bisect.bisect_left(st0, T[a]):bisect.bisect_right(st0, T[e - 1])]
              if s["src"] == s["dst"] == node[a] and s["kind"] == "jump" and s["t1"] <= T[e - 1] + 0.02]
        air = float(np.mean(u.lab[a:e] == 0))
        jx = [float(u.x[u.at(t)]) for t in js]
        dbl = [k for k in ("up", "down", "z") if any(T[a] <= p <= T[e - 1] for p, _ in u.pr.get(k, []))]
        out.append(dict(cap=u.s, t=float(T[a] - T[0]), node=int(node[a]), px=float(px), s=float(T[e - 1] - T[a]), clear=clear,
                        ahead_clear=ahead, hops=len(js), jx=jx, jt=[float(t - T[a]) for t in js], air=air,
                        haste=bool(u.haste(T[a])), v=float(px / (T[e - 1] - T[a]) / u.walk_v(T[a])), keys=dbl))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--draw", action="store_true")
    a = ap.parse_args()
    att, tr, res = [], [], {}
    for s in CAPS:
        u = load(s)
        ra = rope_attempts(u)
        att += ra
        o = others(u)
        ok = [r for r in ra if r["ok"]]
        ms = [r for r in ra if not r["ok"]]
        print(f"\n{s}: rope tries from the air {len(ra)}, missed {len(ms)} ({len(ms) / max(1, len(ra)):.1%}):",
              collections.Counter(r["why"] for r in ms), "| how:", collections.Counter(r["how"] for r in ms),
              "| then caught the same rope within 5 s:", sum(r["then_s"] is not None for r in ms), qs(q([r["then_s"] for r in ms])))
        print("   missed: closest px", qs(q([r["dmin"] for r in ms], 0)), "| taken off at px", qs(q([r["d0"] for r in ms], 0)),
              "| caught taken off at", qs(q([r["d0"] for r in ok], 0)))
        print("   undone moves", len(o["undone"]), "of", o["cross"], o["undone_kinds"])
        print("   late jump keys", len(o["late"]), "against running jumps in the last 40 px", o["run"])
        print("   drops tried", o["drop_tried"], "failed", o["drop_failed"], [round(t - u.T[0], 1) for t in o["drop_fails"]][:12])
        print("   hops in place, then the jump again:", len(o["retry"]))
        rest = lambda m: u.rest_in(m["t0"], m["t1"]) >= 2
        print("   rope visits", len(o["rope_all"]), "back on A", len(o["rope_back"]), "of them a rest",
              sum(rest(m) for m in o["rope_back"]))
        res[s] = dict(rope_tries=len(ra), rope_missed=len(ms), why=collections.Counter(r["why"] for r in ms),
                      then=q([r["then_s"] for r in ms]), undone=len(o["undone"]), undone_kinds=o["undone_kinds"],
                      moves=o["cross"], late=len(o["late"]), run=o["run"], drop_tried=o["drop_tried"],
                      drop_failed=o["drop_failed"], retry=len(o["retry"]), rope_visits=len(o["rope_all"]),
                      rope_back=len(o["rope_back"]), rope_back_rest=sum(rest(m) for m in o["rope_back"]))
        tr += travel(u)
        if a.draw and s == "REF":
            pk = ms[::max(1, len(ms) // 16)][:16]
            sheet([tile(u, r["a"], r["b"], f"{s} {r['t']:.1f}s miss {r['why']} rope {r['rope']} {r['dmin']:.0f}px") for r in pk],
                  OUT / "E" / "cases" / "miss_rope.png")
            pk = o["undone"][::max(1, len(o["undone"]) // 12)][:12]
            sheet([tile(u, m["a"], m["b"], f"{s} {m['t0'] - u.T[0]:.1f}s undone {m['src']}>{m['dst']} {m['kind']}", post=1.8)
                   for m in pk], OUT / "E" / "cases" / "undone.png")
            pk = (o["drop_fails"])[:8]
            sheet([tile(u, u.at(t), u.at(t + 0.5), f"{s} {t - u.T[0]:.1f}s drop failed?", tc=t) for t in pk] +
                  [tile(u, m["a"], m["b"], f"{s} {m['t0'] - u.T[0]:.1f}s back {m['kind']}", m["tc"]) for m in o["rope_back"][:8]],
                  OUT / "E" / "cases" / "drop_failed_rope_back.png")
    (OUT / "E" / "failures.json").write_text(json.dumps(dict(summary=res, attempts=att), default=num), encoding="utf-8")
    print("\nWHY (all):", collections.Counter(r["why"] for r in att if not r["ok"]), "of", len(att))
    print("\nTRAVEL")
    rep = {}
    for nm, f in (("clear all round", lambda r: r["clear"]), ("clear ahead, a mob behind", lambda r: r["ahead_clear"] and not r["clear"]),
                  ("a mob ahead", lambda r: not r["ahead_clear"])):
        for cs, cn in ((("REF",), "REF"), (("M1", "M2", "M3"), "M1-3")):
            v = [r for r in tr if f(r) and r["cap"] in cs]
            if not v:
                continue
            px, sec, h = sum(r["px"] for r in v), sum(r["s"] for r in v), sum(r["hops"] for r in v)
            sp = [y - x for r in v for x, y in zip(r["jx"], r["jx"][1:])]
            st = [y - x for r in v for x, y in zip(r["jt"], r["jt"][1:])]
            e = dict(n=len(v), px=px, s=sec, hops=h, px_a_hop=px / max(1, h), s_a_hop=sec / max(1, h),
                     with_hop=float(np.mean([r["hops"] > 0 for r in v])), length=q([r["px"] for r in v], 0),
                     gap_px=q(np.abs(sp), 0), gap_s=q(st), air=float(np.average([r["air"] for r in v], weights=[r["s"] for r in v])),
                     v=q([r["v"] for r in v], 2), v_hop=q([r["v"] for r in v if r["hops"]], 2),
                     v_nohop=q([r["v"] for r in v if not r["hops"]], 2),
                     keys=collections.Counter(k for r in v for k in r["keys"]),
                     by_len={b: (sum(1 for r in v if lo <= r["px"] < hi), float(np.mean([r["hops"] > 0 for r in v if lo <= r["px"] < hi] or [0])),
                                 float(np.sum([r["hops"] for r in v if lo <= r["px"] < hi]))) for b, lo, hi in
                             (("150-300", 150, 300), ("300-600", 300, 600), ("600+", 600, 1e9))})
            rep[f"{cn} {nm}"] = e
            print(f"{cn} {nm}: stretches {e['n']}, {px:.0f} px, {sec:.0f} s; hops {h} = one a {e['px_a_hop']:.0f} px / "
                  f"{e['s_a_hop']:.2f} s; stretches with a hop {e['with_hop']:.2f}; in the air {e['air']:.2f}; keys {dict(e['keys'])}")
            print("    length", qs(e["length"]), "| between hops px", qs(e["gap_px"]), "| s", qs(e["gap_s"]))
            print("    speed share: with hops", qs(e["v_hop"]), "| none", qs(e["v_nohop"]), "| by length (n, with a hop, hops)", e["by_len"])
    (OUT / "E" / "travel.json").write_text(json.dumps(dict(summary=rep, stretches=tr), default=num), encoding="utf-8")


if __name__ == "__main__":
    main()
