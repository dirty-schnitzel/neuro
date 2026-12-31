"""Movement plan, measurement E (user), questions 1-3: every floor -> floor move of the user with its seconds, take-off,
landing, stops, corrections, casts, and where the time goes.

    python tools/nav/mv_e_moves.py        # -> E/moves.json (a row a move), E/kinds.json, E/links.json, and a print

GROUPS: walk; jump_up / jump_across / jump_off (lands higher / level / lower, +-4 px); drop; fall; rope_up (left at the
top), rope_up_off (climbed, left by a jump), rope_down (a ladder taken downwards), rope_pass (caught, hardly climbed).
SECONDS. secs = the commitment -> the first standing frame on B. The commitment: the jump key-down (jump, drop, a grab
from a jump), the up / down key-down (a rope taken standing), the last standing frame (fall, walk).
trip_cast = the last cast's key-down on this visit of A -> standing on B; trip = the same from the last cast or EXP
rise (a kill), whichever is later. Moves with a rest (2 s without a play key) in the span are left out of the seconds.
STOP: standing still (|vx| < 20 px/s) or no walk key for 0.1 s or more within the last 0.5 s before the commitment.
REVERSAL: the walk key's direction changing between 1 s before the commitment and the landing.
"""
import collections
import json

import numpy as np

from mv_e_lib import CAPS, OUT, L, load

q, qs = L.q, L.qs


def num(o):
    """numpy scalars for json"""
    return o.item()


def group(m):
    k = m["kind"]
    if not k.startswith("rope"):
        return k.replace("jump:", "jump_").replace("jump?", "jump_nokey")
    first, last = m["steps"][0], m["steps"][-1]
    net = first["y1"] - last["y0"]
    if last["kind"] == "exit":
        return "rope_up"
    return "rope_up_off" if net > 8 else "rope_down" if net < -8 else "rope_pass"


def rows(u):
    T, out = u.T, []
    exp = u.c.exp
    kills = [float(T[i]) for i in range(1, u.n) if exp[i] is not None and exp[i - 1] is not None and exp[i] > exp[i - 1]]
    lr = sorted([(d, up, -1) for d, up in u.pr.get("left", [])] + [(d, up, 1) for d, up in u.pr.get("right", [])])
    L_, R_ = u.d.heldarr["left"], u.d.heldarr["right"]
    one = L_ ^ R_
    visit0 = float(T[0])
    for m in u.moves:
        if m["src"] == m["dst"]:
            continue
        t0, tc, t1, a, b = m["t0"], m["tc"], m["t1"], m["a"], m["b"]
        f = m["steps"][0]
        g = u.g
        k = g.index[m["src"]]
        ic = min(u.at(tc), a)
        r = dict(cap=u.s, t=round(t0 - T[0], 2), a=a, b=b, src=m["src"], dst=m["dst"], ropes=m["ropes"], group=group(m),
                 kind=m["kind"], haste=m["haste"], x0=round(m["x0"], 1), y0=m["y0"], x1=round(m["x1"], 1), y1=m["y1"],
                 secs=round(m["secs"], 3), rest=round(m["rest"], 2), hit=m["hit"], gap=round(m["gap"], 2),
                 syn=bool(m["steps"][-1]["B"]["syn"]), dy=round(m["y0"] - m["y1"], 1))
        d = f["dir"] or int(np.sign(m["x1"] - m["x0"])) or 1
        r["dir"] = d
        r["to_end"] = round(float(g.right[k] - m["x0"] if d > 0 else m["x0"] - g.left[k]), 1)
        if m["ropes"]:
            r["to_rope"] = round(float(g.ropes[-1 - m["ropes"][0]].x - m["x0"]) * (1 if d >= 0 else -1), 1)
        # stops before the move
        w0 = u.at(tc - 0.5)
        still = (np.abs(u.vx[w0:ic + 1]) < 20) & (u.lab[w0:ic + 1] > 0)
        nokey = ~one[w0:ic + 1]
        run = lambda z: max([0] + [len(s) for s in "".join("1" if v else " " for v in z).split()]) / 60
        r["still"], r["nokey"] = round(run(still), 3), round(run(nokey), 3)
        r["stand_run"] = round(tc - T[max(m["steps"][0]["A"]["i0"], 0)], 3)     # standing since the last landing
        r["vx"] = round(float(abs(np.mean(u.vx[max(0, ic - 8):max(1, ic - 1)]))) / u.walk_v(t0), 2)   # share of the walk speed
        # corrections
        ds = [z for dn, up, z in lr if tc - 1.0 <= dn <= t1]
        pre = [z for dn, up, z in lr if dn < tc - 1.0 and up >= tc - 1.0][-1:]
        seq = pre + ds
        r["reversals"] = sum(1 for x, y in zip(seq, seq[1:]) if x != y)
        dm = [z for dn, up, z in lr if tc < dn <= t1]
        now = [z for dn, up, z in lr if dn <= tc and up >= tc][-1:]
        sq = now + dm
        r["rev_in"] = sum(1 for x, y in zip(sq, sq[1:]) if x != y)
        r["jumps"] = int(len(u.between(u.jd, tc - 0.001, t1 - 0.05)))
        # casts on the way
        cs = [c for c in u.casts if tc - 0.02 <= c <= t1]
        r["casts"] = len(cs)
        r["casts_rope"] = sum(1 for c in cs if u.lab[u.at(c)] < 0)
        # the trip
        lc = [c for c in u.casts if visit0 - 0.7 <= c <= tc + 0.02]
        lk = [c for c in kills if visit0 <= c <= tc]
        r["passing"] = not lc and not lk
        for name, ref in (("trip_cast", lc[-1] if lc else None),
                          ("trip", max(lc[-1:] + lk[-1:]) if lc or lk else None), ("trip_all", visit0)):
            if ref is None:
                r[name] = None
                continue
            i = u.at(ref)
            r[name] = round(t1 - ref, 3)
            r[name + "_px"] = round(float(abs(m["x0"] - u.x[i])), 1)
            r[name + "_rest"] = round(u.rest_in(ref, t1), 2)
            r[name + "_x"] = round(float(u.x[i]), 1)
        r["visit"] = round(t0 - visit0, 2)
        visit0 = t1
        # inside
        tk = (T[a] + T[a + 1]) / 2
        r["key_to_air"] = round(tk - tc, 3) if f["jk"] is not None else None
        if m["ropes"]:
            s0, s1 = m["steps"][0], m["steps"][-1]
            i0, i1 = s0["b"], s1["a"]
            r["to_grab"] = round(float(T[i0] - tc), 3)
            mv = np.flatnonzero(np.abs(u.y[i0:i1 + 1] - u.y[i0]) >= 4)
            r["grab_wait"] = round(float(T[i0 + mv[0]] - T[i0]), 3) if len(mv) else None
            r["rope_s"] = round(float(T[i1] - T[i0]), 3)
            r["climb_px"] = round(float(u.y[i0] - u.y[i1]), 1)
            r["climb_v"] = round(u.climb_v(t0), 1)
            r["leave_s"] = round(float(t1 - T[i1]), 3)
            r["grab_rise"] = round(m["y0"] - float(u.y[i0]), 1)
            up = [dn for dn, _ in u.pr.get("up", []) if tc - 1 < dn <= T[i0] + 0.02]
            r["up_key"] = round(up[-1] - tc, 3) if up else None
        # the stop after the landing: till the feet move 5 px, or the next jump or throw
        j = b
        while j + 1 < u.n and T[j] < t1 + 3 and abs(u.x[j] - u.x[b]) < 5 and u.lab[j] != 0:
            j += 1
        nx = [T[j]] + list(u.between(u.jd, t1 - 0.05, t1 + 3)[:1]) + [c for c in u.casts if t1 - 0.05 <= c <= t1 + 3][:1]
        r["after"] = round(float(max(0, min(nx) - t1)), 3)
        out.append(r)
    return out


def ideal(r, f):
    """the game's own seconds for the move with this character's facts: nothing waited"""
    v, g_, cl = f["us.jump_speed"], 2000.0, f["us.climb_speed"]

    def fall(h):                                             # seconds to fall h px from rest
        h1 = 670 ** 2 / 4000
        return np.sqrt(2 * h / g_) if h <= h1 else 670 / g_ + (h - h1) / 670
    apex = v * v / 4000
    k = r["group"]
    if k.startswith("jump") and r["dy"] < apex:
        return v / g_ + fall(max(0, apex - r["dy"]))
    if k in ("drop", "fall"):
        return fall(max(0, -r["dy"]))
    if k == "rope_up":
        return None
    return 0.0 if k == "walk" else None


def main():
    allr = []
    for s in CAPS:
        u = load(s)
        rs = rows(u)
        for r in rs:
            f = u.fh if r["haste"] else u.f
            i = ideal(r, f)
            r["ideal"] = None if i is None else round(float(i), 3)
        allr += rs
    d = OUT / "E"
    d.mkdir(parents=True, exist_ok=True)
    (d / "moves.json").write_text(json.dumps(allr, default=num), encoding="utf-8")
    kinds = {}
    sets = {"REF": ("REF",), "ANT": ("M1", "M2"), "M3": ("M3",), "ALL": tuple(CAPS)}
    for sn, cs in sets.items():
        by = collections.defaultdict(list)
        for r in allr:
            if r["cap"] in cs:
                by[r["group"]].append(r)
        for k, v in by.items():
            e = dict(n=len(v))
            nr = [r for r in v if r["rest"] < 2]
            e["rest_inside"] = len(v) - len(nr)
            e["secs"] = q([r["secs"] for r in nr])
            for h in (True, False):
                e[f"secs_haste_{h}"] = q([r["secs"] for r in nr if r["haste"] == h])
            e["over_ideal"] = q([r["secs"] - r["ideal"] for r in nr if r["ideal"] is not None])
            for t in ("trip", "trip_cast", "trip_all"):
                e[t] = q([r[t] for r in v if r[t] is not None and r[t + "_rest"] < 2])
                e[t + "_px"] = q([r[t + "_px"] for r in v if r[t] is not None and r[t + "_rest"] < 2], 0)
            e["passing"] = float(np.mean([r["passing"] for r in v]))
            for z in ("to_end", "to_rope", "key_to_air", "to_grab", "grab_wait", "rope_s", "leave_s", "after", "grab_rise",
                      "vx", "up_key", "stand_run"):
                e[z] = q([r[z] for r in nr if r.get(z) is not None])
            e["climb_share"] = q([r["climb_px"] / r["rope_s"] / r["climb_v"] for r in nr if r.get("rope_s") and
                                  abs(r["climb_px"]) > 20])
            e["stops"] = float(np.mean([r["still"] >= 0.1 for r in nr])) if nr else None
            e["key_released"] = float(np.mean([r["nokey"] >= 0.1 for r in nr])) if nr else None
            e["reversal_share"] = float(np.mean([r["reversals"] > 0 for r in nr])) if nr else None
            e["rev_in_share"] = float(np.mean([r["rev_in"] > 0 for r in nr])) if nr else None
            e["casts_share"] = float(np.mean([r["casts"] > 0 for r in v]))
            e["casts_rope"] = int(sum(r["casts_rope"] for r in v))
            e["hit"] = float(np.mean([r["hit"] for r in v]))
            kinds[f"{sn}/{k}"] = e
    (d / "kinds.json").write_text(json.dumps(kinds, indent=1, default=num), encoding="utf-8")
    links = {}
    by = collections.defaultdict(list)
    for r in allr:
        by[({"M1": "ANT", "M2": "ANT"}.get(r["cap"], r["cap"]), r["src"], r["dst"], r["group"])].append(r)
    for (c, a, b, k), v in sorted(by.items(), key=lambda z: -len(z[1])):
        nr = [r for r in v if r["rest"] < 2]
        links[f"{c} {a}>{b} {k}"] = dict(
            n=len(v), secs=q([r["secs"] for r in nr]), trip=q([r["trip"] for r in v if r["trip"] and r["trip_rest"] < 2]),
            to_end=q([r["to_end"] for r in v], 0), to_rope=q([r["to_rope"] for r in v if "to_rope" in r], 0),
            x0=q([r["x0"] for r in v], 0), x1=q([r["x1"] for r in v], 0), x0_sd=float(np.std([r["x0"] for r in v])),
            x1_sd=float(np.std([r["x1"] for r in v])), ropes=collections.Counter(str(r["ropes"]) for r in v).most_common(3))
    (d / "links.json").write_text(json.dumps(links, indent=1, default=num), encoding="utf-8")
    for k, e in kinds.items():
        if e["n"] < 4:
            print(k, "n", e["n"])
            continue
        print(f"\n{k}: n {e['n']}, rest inside {e['rest_inside']}, passing through {e['passing']:.2f}, hit {e['hit']:.2f}, "
              f"stops {e['stops']:.2f}, key released {e['key_released']:.2f}, reversal {e['reversal_share']:.2f} / inside "
              f"{e['rev_in_share']:.2f}, cast on the way {e['casts_share']:.2f} (rope {e['casts_rope']})")
        for z in ("secs", "secs_haste_True", "secs_haste_False", "over_ideal", "trip", "trip_px", "trip_cast", "trip_all",
                  "to_end", "to_rope", "grab_rise", "key_to_air", "up_key", "to_grab", "grab_wait", "rope_s",
                  "climb_share", "leave_s", "after", "vx"):
            if e[z].get("n"):
                print("   ", z, qs(e[z]).replace("np.float64", ""))
    print("\nLINKS")
    for k, e in list(links.items())[:70]:
        print(f"{k}: n {e['n']} secs {qs(e['secs'])} | trip {qs(e['trip'])} | x0 sd {e['x0_sd']:.0f} x1 sd {e['x1_sd']:.0f}")


if __name__ == "__main__":
    main()
