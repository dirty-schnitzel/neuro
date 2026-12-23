"""Movement plan, wave 2, measurement E2: one capture's moves between floors, by the first wave's own code (mv_e_lib,
mv_e_moves.rows, mv_e_fail.rope_attempts / others / travel), plus what its scripts only printed or never kept.

    python tools/nav/mv_e2_rows.py K1 [K2 REF ...]        # -> E2/rows_<capture>.json; one process a capture is fine

moves     mv_e_moves.rows + `cast` (a Lucky Seven MP fall whose key lies in commitment -0.02 .. landing; a held key's
          next throws counted too, their key time = the fall less the median press -> fall)
attempts  a rope tried from the air (mv_e_fail)
hops      every hop back on the same floor: `press` = the attack key in -0.1 .. landing (the first wave's test), `cast` = an
          MP fall's key in it, mob in reach (400 px, -100..+50), moving > 40 px
attempts' misses also: `rising` = on the rope with up down only while still going up (no catch then); `swing` = a throw's
          swing running there
group2    the group with a top exit whose landing was not read put back from rope_up_off into rope_up
hang      casts (MP falls) and attack presses on a frame hanging on a rope, with the seconds to the rope's end
seam      the move goes between two graph nodes that are one ground (mv_e2_lib.seams)
A double-tapped jump key: the tap that made the move (mv_e2_lib.makers); --last = the first wave's, the last tap.
play      minutes outside stretches of 2 s without a play key
"""
import bisect
import json
import sys

import numpy as np

import mv_e2_lib as Z


LAST = False
MP_OUT = {"N5": [(101, 128)]}                                # MP under one cast's cost: left out where casts are counted
SKIP = {"K4": [(350, 400), (1220, 1230)]}                    # seconds left out: the user typed in chat


def cut(s, out):
    """out without everything that begins inside SKIP, its play time without theirs"""
    z = SKIP.get(s, [])
    inside = lambda t: any(a <= t < b for a, b in z)  # noqa: E731
    for k in ("moves", "attempts", "undone", "late", "rope_back", "travel", "hops", "hang", "leaps"):
        out[k] = [r for r in out[k] if not inside(r["t"])]
    out["drop_failed"] = [t for t in out["drop_failed"] if not inside(t)]
    return out


def gaps(iv, t0, least):
    """the stretches without a play key of `least` s or more, seconds into the capture"""
    out, t = [], t0
    for d, e in iv:
        if d - t >= least:
            out.append((t - t0, d - t0))
        t = max(t, e)
    return out


def span(u, n):
    """the frames of the supports on node n and of the holes / flights that start and end there"""
    k = np.zeros(u.n, bool)
    for a, b in zip(u.runs, u.runs[1:] + [None]):
        if a["node"] == n:
            k[a["i0"]:(b["i0"] if b and b["node"] == n else a["i1"] + 1)] = True
    return np.flatnonzero(k)


def one(s, E):
    import mv_e_fail as F
    import mv_e_moves as M
    import mv_i0_card as I
    reach = I.THIEF.get(s, {}).get("reach", 400)
    u = E.load(s)
    T = u.T
    moved = [] if LAST else Z.makers(u)
    fixed = Z.drops(u)
    rep, pairs, meet, other = Z.seams(u)
    fl, lag = Z.falls(u)
    ct = np.array(sorted(k for k, _, _ in fl))
    rs = M.rows(u)
    mv = [m for m in u.moves if m["src"] != m["dst"]]
    assert len(mv) == len(rs)
    g = u.g
    for r, m in zip(rs, mv):
        r["cast"] = int(len(u.between(ct, m["tc"] - 0.02, m["t1"])))
        r["hop_px"] = round(Z.hop(u, r["haste"]), 1)
        r["mp_out"] = any(a <= r["t"] < b for a, b in MP_OUT.get(s, []))
        # a rope left at its top, by the FEET: the first frame they are at the floor's height. The tracker keeps the label `rope` up
        # to 0.15 s longer on some tops, and mv_e_lib's landing waits for the label.
        e = m["steps"][-1]
        if m["ropes"] and e["kind"] in ("exit", "off_rope?") and e["dst"] > 0:
            k = np.arange(m["steps"][0]["b"], m["b"] + 1)
            k = k[(u.y[k] <= m["y1"] + 1) & u.ok[k]]
            if len(k):
                k = int(k[0])
                r["secs_feet"] = round(float(T[k] - m["tc"]), 3)
                j = k
                while j + 1 < u.n and T[j] < T[k] + 3 and abs(u.x[j] - u.x[k]) < 5:
                    j += 1
                nx = [T[j]] + list(u.between(u.jd, T[k] - .05, T[k] + 3)[:1]) + [c for c in u.casts if T[k] - .05 <= c <= T[k] + 3][:1]
                r["after_feet"] = round(float(max(0, min(nx) - T[k])), 3)
        i = M.ideal(r, u.fh if r["haste"] else u.f)
        r["ideal"] = None if i is None else round(float(i), 3)
        r["seam"] = rep[m["src"]] == rep[m["dst"]] and not m["ropes"]
        r["ygap"] = round(u._gap(m["a"], min(u.n - 1, m["b"] + 1)), 2)          # the longest hole in our place inside the move
        r["how"] = m["steps"][0]["kind"]
        r["sub"] = m["steps"][0]["sub"]
        r["leave_kind"] = m["steps"][-1]["kind"]
        k = g.index[m["src"]]
        r["open_end"] = bool(g.open_right[k] if r["dir"] > 0 else g.open_left[k])
        if m["ropes"]:
            p = g.ropes[-1 - m["ropes"][-1]]
            f, e = m["steps"][0], m["steps"][-1]
            r["rope_top"], r["rope_bottom"] = float(p.top), float(p.bottom)
            r["on_y"], r["off_y"] = float(f["y1"]), float(e["y0"])
            # over the top with our tag unread there (the first wave calls it left by a jump): no jump key, the top's floor
            r["group2"] = "rope_up" if e["kind"] == "off_rope?" and e["jk"] is None and abs(e["y1"] - p.top) <= 12 else r["group"]
        else:
            r["group2"] = r["group"]
    at = F.rope_attempts(u)
    for a in at:
        x = u.steps[a.pop("n")]
        if not a["ok"]:                                       # on the rope with up down: was it still rising all the time?
            p = g.ropes[-1 - a["rope"]]
            fr = np.arange(x["a"] + 1, x["b"] + 1)
            nr = fr[(np.abs(u.x[fr] - p.x) <= 10) & (u.y[fr] >= p.top) & (u.y[fr] <= p.bottom + 10) & u.d.heldarr["up"][fr]]
            a["rising"] = bool(len(nr) and (u.vy[nr] < -30).all())
            a["swing"] = bool(len(nr) and any(c <= T[nr[-1]] and T[nr[0]] < c + u.d.swing(c) for c in ct))
    o = F.others(u)
    kill = lambda ms: [dict(t=m["t0"] - T[0], src=m["src"], dst=m["dst"], kind=m["kind"]) for m in ms]
    late = [dict(t=x["t0"] - T[0], src=x["src"], dst=x["dst"], after=x["jk"] - x["t0"]) for x in o["late"]]
    sp = np.array(sorted(d for k in ("space", "c") for d, _ in u.pr.get(k, [])))
    hops = []
    for m in u.moves:
        if m["src"] == m["dst"] and m["kind"].startswith("jump"):
            i = m["a"]
            near = any(z[5] in ("live", "hit", "tentative") and abs(z[2] - u.x[i]) <= reach and -100 <= z[3] - u.y[i] <= 50
                       for z in u.c.mobs[i])
            hops.append(dict(mp_out=any(a <= m["tc"] - T[0] < b for a, b in MP_OUT.get(s, [])), t=m["tc"] - T[0], node=m["src"], press=bool(len(u.between(sp, m["tc"] - .1, m["t1"]))),
                             cast=bool(len(u.between(ct, m["tc"] - .1, m["t1"]))), near=bool(near), dx=abs(m["x1"] - m["x0"])))
    hang = []
    for R in u.runs:
        if R["k"] != "rope":
            continue
        a, b = T[R["i0"]], T[R["i1"]]
        for nm, v in (("cast", ct), ("press", sp)):
            for t in u.between(v, a, b):
                hang.append(dict(what=nm, t=t - T[0], after=t - a, before=b - t, rope=R["node"]))
    steps = dict()
    for x in u.steps:
        k = x["kind"] + (":" + x["sub"] if x["sub"] else "")
        steps[k] = steps.get(k, 0) + 1
    ropeS = sum(T[R["i1"]] - T[R["i0"]] for R in u.runs if R["k"] == "rope")
    # leaps off ropes and what they carried
    leaps = []
    for x in u.steps:
        if x["src"] < 0 and x["kind"] == "leap" and x["jk"] is not None and x["dir"]:
            r = g.ropes[-1 - x["src"]]
            leaps.append(dict(mp_out=any(a <= x["t0"] - T[0] < b for a, b in MP_OUT.get(s, [])), t=x["t0"] - T[0], rope=x["src"], dst=x["dst"], cast=int(len(u.between(ct, x["jk"] - .02, x["t1"]))),
                              share=(x["y0"] - r.top) / max(1, r.bottom - r.top), foot=r.bottom - x["y0"]))
    # play: outside >= 2 s without a play key
    iv = sorted((d, e) for k in E.PLAY for d, e in u.pr.get(k, []))
    rest, t = 0.0, float(T[0])
    lost = 0.0                                                # play time inside SKIP
    for a, b in SKIP.get(s, []):
        lost += b - a - sum(max(0.0, min(d2, b) - max(d1, a)) for d1, d2 in gaps(iv, float(T[0]), E.REST_S))
    for d, e in iv + [(float(T[-1]), float(T[-1]))]:
        if d - t >= E.REST_S:
            rest += d - t
        t = max(t, e)
    plain = [t - T[0] for t, _ in u.pr.get("c", [])]
    mobs = u.c.mobs                                           # mv_e_fail.travel's 400 px is written in it: hide the mobs past our reach
    if reach < 400:
        u.c.mobs = [[z for z in v if abs(z[2] - u.x[i]) <= reach] for i, v in enumerate(mobs)]
    trav = F.travel(u)
    u.c.mobs = mobs
    out = dict(cap=s, reach=reach, taps_moved=[[u.steps[i]["t0"] - T[0], a - b] for i, a, b in moved], seams=pairs, seams_near=meet, plain=plain,
               hidden={int(n): [float(np.mean(~u.ok[k])), len(k) / 60] for n in np.unique(u.lab[u.lab > 0]) for k in [span(u, n)]}, min=(T[-1] - T[0]) / 60, play=(T[-1] - T[0] - rest - lost) / 60, falls=len(fl),
               falls_unpressed=sum(1 for f in fl if not f[2]), presses=len(u.pr.get("space", [])), press_to_fall=lag,
               steps=steps, dropped=len(u.dropped), landings_in_gaps=u.syn, rope_s=float(ropeS), moves=rs, attempts=at,
               undone=kill(o["undone"]), late=late, late_run=o["run"], drop_tried=o["drop_tried"],
               drop_failed=[t - T[0] for t in o["drop_fails"]], retry=len(o["retry"]), rope_back=kill(o["rope_back"]),
               rope_visits=len(o["rope_all"]), travel=trav, hops=hops, hang=hang, leaps=leaps,
               ropes=[[r.x, r.top, r.bottom, bool(r.ladder)] for r in g.ropes],
               facts=dict(walk=u.f["us.walk_speed"], walk_h=u.fh["us.walk_speed"], climb=u.f["us.climb_speed"],
                          climb_h=u.fh["us.climb_speed"], jump=u.f["us.jump_speed"], jump_h=u.fh["us.jump_speed"]))
    out = cut(s, out)
    Z.OUT.mkdir(parents=True, exist_ok=True)
    (Z.OUT / f"rows_{s}.json").write_text(json.dumps(out, default=lambda v: v.item()), encoding="utf-8")
    print(s, "moves", len(rs), "tries", len(at), "hops", len(hops), "min", round(out["min"], 1), "play", round(out["play"], 1),
          "MP falls", len(fl), "without their own press", out["falls_unpressed"], "press->fall", round(lag, 3), "hang", len(hang),
          "facts", out["facts"], "hop px", round(Z.hop(u, False), 1), round(Z.hop(u, True), 1))
    print("   drops that were called jumps off:", fixed, "| maker tap put for the last one:", len(moved), "| floors joined", pairs, "| meet but never crossed", sorted(set(meet) - set(pairs)),
          "| crossed in 0.15 s but apart", other)
    print("   steps", dict(sorted(steps.items(), key=lambda z: -z[1])))


if __name__ == "__main__":
    LAST = "--last" in sys.argv                               # the first wave's key: the last tap before the feet leave
    names = [n for n in sys.argv[1:] if n != "--last"]
    E_ = Z.use(names)
    for n in names:
        one(n, E_)
