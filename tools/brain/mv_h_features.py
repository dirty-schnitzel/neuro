"""PLAN-movement, measurement H, task 1-2: THE MOVEMENT FEATURES per 60 s window of play and per event, for every
stream of mv_h_lib (the user's captures, the old brain's hunts, the utility brain's).

    python tools/brain/mv_h_features.py            -> <H>/windows.json (one row a window), events.json (per stream the
                                                      event samples' spread), capture.json (what needs a whole stretch)

A window = 60 s of PLAY: the stretches of 3 s or more with nothing pressed and no movement are cut out and the rest is
put end to end. FEATURES says of each: what it needs (P = our position alone, K = our walk / up / down keys, A = when we
attack, M = the mobs, X = the EXP reading) and its text. "travel" = moving, no attack within 1 s, no live mob in reach.
"""
import json
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv_h_lib as H  # noqa: E402

DT = H.DT
FEATURES = {   # name: (needs, what)
    "turns_k": ("K", "changes of the walk key's side, a minute"),
    "turns_p": ("P", "changes of the moving direction (over 50 px/s), a minute"),
    "lrl_k": ("K", "left-right-left within 1 s, a minute"),
    "lrl_p": ("P", "the same from the position"),
    "walk_share": ("K", "share of play a walk key is down"),
    "move_share": ("P", "share of play moving sideways over 30 px/s"),
    "nowalk_p50": ("K", "median length of the stretches without a walk key, s"),
    "nowalk_p90": ("K", "90th percentile of the same, s"),
    "nowalk_n": ("K", "stretches without a walk key, a minute"),
    "walkrun_p50": ("K", "median length of one walk hold to one side, s"),
    "walkrun_cv": ("K", "spread / mean of those lengths"),
    "pauses": ("P", "still on a floor for 0.3-3 s with no attack within 0.8 s before, a minute"),
    "jumps": ("P", "take-offs (feet rise 35 px or more), a minute"),
    "air_share": ("P", "share of play in the air"),
    "jump_run": ("P", "share of the jumps taken at a run (over 60 px/s)"),
    "jump_travel": ("PAM", "take-offs per minute of travel"),
    "hop_travel": ("PAM", "take-offs in travel that come down on the same floor (no need of them), per minute of travel"),
    "hop_chain": ("P", "share of the jumps taken within 0.25 s of the last landing"),
    "land_to_jump": ("P", "median time from a landing to the next take-off (up to 3 s), s"),
    "rope_share": ("P", "share of play on ropes"),
    "rope_stops": ("P", "stops of 0.15 s or more on a rope, per second of rope"),
    "visits": ("P", "floors reached, a minute"),
    "backtrack": ("P", "share of floor changes that go back to the floor left before, within 3 s"),
    "distinct": ("P", "different floors / floors reached"),
    "hesit": ("PAM", "stops of 0.2-2 s inside travel, per minute of travel"),
    "travel_turn": ("PAM", "turns inside travel, per minute of travel"),
    "speed_cv": ("P", "spread / mean of the sideways speed while moving"),
    "kill_change": ("KX", "median time from our kill to the next change of the walk / up / down keys or a take-off, s"),
    "kill_leave": ("PX", "median time from our kill to being 100 px away or on another floor (up to 6 s), s"),
    "kill_leave_iqr": ("PX", "its interquartile range, s"),
    "kill_instant": ("KX", "share of kills followed by a key change within 0.15 s"),
    "go": ("KMX", "the last mob here dead: median time to the walk that leaves (up to 6 s), s"),
    "go_iqr": ("KMX", "its interquartile range, s"),
    "react": ("KAM", "median time from a mob coming within 500 px on our level (none there for 1 s) to the first key "
                     "toward it or attack (up to 4 s), s"),
    "react_already": ("KAM", "share of those we were already walking toward"),
    "casts_kill": ("AX", "attacks per kill of ours"),
    "extra": ("AXM", "attacks from 0.35 s before to 1 s after a kill with no other mob in reach, per kill"),
    "dry": ("AM", "share of attacks with no live mob in reach"),
    "gap_iqr": ("AM", "interquartile range of the distance to the nearest mob at the first attack of a run / reach"),
    "gap_p50": ("AM", "the median of the same / reach"),
    "atk_moving": ("PA", "share of attacks started while moving over 50 px/s or in the air"),
    "atk_air": ("PA", "share of attacks started in the air"),
    "atk_share": ("A", "share of play within 0.8 s after an attack start"),
    "exp_h": ("X", "EXP an hour"),
    "kills": ("X", "kills of ours a minute"),
}


def med(v):
    return float(np.median(v)) if len(v) else np.nan


def events(s):
    """every event of the stream: {kind: [(grid index, value, ...)]}"""
    t, n = s.t, len(s.t)
    E = defaultdict(list)
    st = np.stack([s.L, s.R, s.U, s.D])
    chg = np.flatnonzero((st[:, 1:] != st[:, :-1]).any(0)) + 1
    chg_t = np.sort(np.r_[t[chg], s.jt])
    ix = lambda a: int(min(n - 1, max(0, np.searchsorted(t, a, "right") - 1)))  # noqa: E731
    for i in s.turn_k:
        E["turn_k"].append((i,))
    for i in s.turn_p:
        E["turn_p"].append((i,))
    for name, tr in (("lrl_k", s.turn_k), ("lrl_p", s.turn_p)):
        for a, b in zip(tr[:-1], tr[1:]):
            if (b - a) * DT <= 1.0:
                E[name].append((b,))
    for a, b in H.runs_of(~s.walk & s.play):
        E["nowalk"].append((a, (b - a) * DT))
    for side in (-1, 1):
        for a, b in H.runs_of((s.dirk == side) & s.play):
            E["walkrun"].append((a, (b - a) * DT))
    after = H.near_times(t, s.atk, 0.0, 0.8)
    still = (s.place == "s") & (np.abs(np.nan_to_num(s.v, nan=99)) < 20)
    for a, b in H.runs_of(still & ~after):
        if 0.3 <= (b - a) * DT <= 3.0:
            E["pause"].append((a, (b - a) * DT))
    # jumps
    lands = np.array([e["j"] for e in s.airs if e["land"] == "s"])
    for e in s.jumps:
        i = e["i"]
        k = np.searchsorted(lands, i, "right") - 1
        gap = (i - lands[k]) * DT if k >= 0 else 99
        q = i - 1
        while q > 0 and still[q] and (i - q) * DT < 3:
            q -= 1
        E["jump"].append((i, abs(e["v0"]) > 60, bool(s.travel[max(0, i - 4)] or s.travel[min(n - 1, i + 4)])
                          and not s.nearatk[i], gap, (i - 1 - q) * DT, e))
    # travel: hesitations and turns
    for a, b in H.runs_of(still & ~s.nearatk & ~s.inreach & s.play):
        if 0.2 <= (b - a) * DT <= 2.0:
            pre, post = s.v[max(0, a - 10):a], s.v[b:b + 10]
            if len(pre) and len(post) and np.nanmax(np.abs(np.r_[pre, 0])) > 50 and np.nanmax(np.abs(np.r_[post, 0])) > 50:
                E["hesit"].append((a, (b - a) * DT))
    for i in s.turn_p:
        if s.travel[i]:
            E["travel_turn"].append((i,))
    # rope stops
    for a, b in H.runs_of((s.place == "r") & (np.abs(np.nan_to_num(s.vy)) < 10)):
        if (b - a) * DT >= 0.15 and s.play[a]:
            E["rope_stop"].append((a, (b - a) * DT))
    # floors reached
    V = s.visits
    for k in range(1, len(V)):
        back = k >= 2 and V[k][0] == V[k - 2][0] and (V[k][1] - V[k - 2][2]) * DT <= 3.0
        E["visit"].append((V[k][1], V[k][0], back))
    # our kills
    for kt in s.kt:
        i = ix(kt)
        j = np.searchsorted(chg_t, kt, "right")
        c = chg_t[j] - kt if j < len(chg_t) else 99
        x0, n0 = s.x[i], s.node[i]
        lv = np.nan
        for q in range(i + 1, min(n, i + int(6 / DT))):
            if (s.place[q] in "sr" and s.node[q] != n0 and s.node[q] != 0 and n0 != 0 and s.place[i] != "a") \
                    or abs(s.x[q] - x0) > 100:
                lv = (q - i) * DT
                break
        near = s.atk[(s.atk > kt - 0.35) & (s.atk <= kt + 1.0)]
        ex = 0
        for a in near:
            m = s.mobs[ix(a)]
            c_in = 0 if m is None or not len(m) else int(((np.abs(m[:, 0] - s.x[ix(a)]) <= s.reach)
                                                          & (np.abs(m[:, 1] - s.y[ix(a)]) <= 70)).sum())
            ex += c_in <= (1 if a < kt else 0)
        E["kill"].append((i, min(c, 5.0), lv, ex))
        # the last mob here is dead (none in reach 0.3-0.8 s later): until the walk that leaves - 0.4 s or more to one
        # side - begins; 0 = already walking
        # (round: int(0.3 / 0.05) is 5. Until 2026-12-28 the window began at 0.25 s and missed about a tenth of the cases,
        # more on short captures: PLAN-movement's numbers of 2026-12-22 / 23 are so. The stored files of H, H2 and
        # careful/swamp are of the right window since then, the old ones beside them as <name>.window-0.25s.<ending>;
        # still old, made before K4's keys were put right or without K3 and K4: in H2 ant_short, hold_K4, more, test_*,
        # windows_*_rawnodes and its folders K1K2 .. N5)
        w = slice(i + round(0.3 / DT), i + round(0.8 / DT))
        if w.stop < n - 130 and not s.inreach[w].any() and s.place[i] != "r":
            go = np.nan
            for q in range(i, i + int(6 / DT)):
                if s.dirk[q] and (s.dirk[q:q + 8] == s.dirk[q]).all():
                    go = (q - i) * DT
                    break
            E["go"].append((i, go))
    # a mob coming into reach of the eye: none on our level within 500 px for 1 s, then one
    for a, b in H.runs_of(s.infloor):
        k = int(1.0 / DT)
        if a < k or s.infloor[a - k:a].any() or np.isnan(s.x[a - k:a]).any() or not s.play[a] or s.place[a] == "r":
            continue
        if (b - a) * DT < 0.5 or not (s.place[a - k:a + 1] == "s").all() or len(set(s.node[a - k:a + 1])) > 1:
            continue                                        # it came to us: we stood or walked on one floor
        side = 1 if s.mdx[a] > 0 else -1
        if s.dirk[a] == side:
            E["react"].append((a, np.nan, True))
            continue
        lat = np.nan
        for q in range(a + 1, min(n, a + int(4 / DT))):
            if s.dirk[q] == side:
                lat = (q - a) * DT
                break
        fa = s.atk[(s.atk >= t[a]) & (s.atk < t[a] + 4)]
        if len(fa):
            lat = np.nanmin([lat, fa[0] - t[a]])
        E["react"].append((a, lat, False))
    # attacks
    last = -9.0
    for a in s.atk:
        i = ix(a)
        first = a - last > 1.2
        last = a
        d = s.mdx[i]
        E["atk"].append((i, bool(s.inreach[i]), abs(d) / s.reach if first and np.isfinite(d) and abs(d) <= 1.5 * s.reach
                         else np.nan, abs(np.nan_to_num(s.v[i])) > 50 or s.place[i] == "a", s.place[i] == "a"))
    return E


def windows(s, E):
    rows = []
    W = {k: np.array([s.win[e[0]] for e in v], int) if v else np.zeros(0, int) for k, v in E.items()}
    kx = np.array([s.win[min(len(s.t) - 1, np.searchsorted(s.t, a))] for a, _ in s.kills] or [-1])
    kd = np.array([d for _, d in s.kills] or [0])
    for w in range(s.nwin):
        m = s.win == w
        ev = lambda k: [e for e, q in zip(E.get(k, []), W.get(k, [])) if q == w]  # noqa: E731,B023
        f = {}
        for k in ("turn_k", "turn_p"):
            f[k.replace("turn", "turns")] = len(ev(k))
        f["lrl_k"], f["lrl_p"] = len(ev("lrl_k")), len(ev("lrl_p"))
        f["walk_share"] = float(s.walk[m].mean())
        v = np.abs(s.v[m])
        v = v[np.isfinite(v)]
        f["move_share"] = float((v > 30).mean())
        nw = [e[1] for e in ev("nowalk")]
        f["nowalk_p50"], f["nowalk_n"] = med(nw), len(nw)
        f["nowalk_p90"] = float(np.percentile(nw, 90)) if nw else np.nan
        wr = [e[1] for e in ev("walkrun")]
        f["walkrun_p50"] = med(wr)
        f["walkrun_cv"] = float(np.std(wr) / np.mean(wr)) if len(wr) >= 5 else np.nan
        f["pauses"] = len(ev("pause"))
        J = ev("jump")
        f["jumps"] = len(J)
        f["air_share"] = float((s.place[m] == "a").mean())
        f["jump_run"] = float(np.mean([e[1] for e in J])) if len(J) >= 3 else np.nan
        tr = s.travel[m].sum() * DT / 60
        f["jump_travel"] = sum(e[2] for e in J) / tr if tr > 0.05 else np.nan
        f["hop_travel"] = sum(e[2] and e[5]["land"] == "s" and e[5]["n1"] == e[5]["n0"] for e in J) / tr if tr > 0.05 \
            else np.nan
        f["hop_chain"] = float(np.mean([e[3] <= 0.25 for e in J])) if len(J) >= 3 else np.nan
        f["land_to_jump"] = med([e[3] for e in J if e[3] <= 3])
        rs = (s.place[m] == "r").sum() * DT
        f["rope_share"] = rs / H.WIN_S
        f["rope_stops"] = len(ev("rope_stop")) / rs if rs > 1 else np.nan
        V = ev("visit")
        f["visits"] = len(V)
        f["backtrack"] = float(np.mean([e[2] for e in V])) if len(V) >= 3 else np.nan
        f["distinct"] = len({e[1] for e in V}) / len(V) if len(V) >= 3 else np.nan
        f["hesit"] = len(ev("hesit")) / tr if tr > 0.05 else np.nan
        f["travel_turn"] = len(ev("travel_turn")) / tr if tr > 0.05 else np.nan
        mv = v[v > 30]
        f["speed_cv"] = float(mv.std() / mv.mean()) if len(mv) > 40 else np.nan
        K = ev("kill")
        f["kill_change"] = med([e[1] for e in K]) if len(K) >= 2 else np.nan
        lv = [6.0 if np.isnan(e[2]) else e[2] for e in K]
        f["kill_leave"] = med(lv) if len(K) >= 2 else np.nan
        f["kill_leave_iqr"] = float(np.subtract(*np.percentile(lv, [75, 25]))) if len(K) >= 4 else np.nan
        f["kill_instant"] = float(np.mean([e[1] < 0.15 for e in K])) if len(K) >= 3 else np.nan
        g = [6.0 if np.isnan(e[1]) else e[1] for e in ev("go")]
        f["go"] = med(g) if len(g) >= 2 else np.nan
        f["go_iqr"] = float(np.subtract(*np.percentile(g, [75, 25]))) if len(g) >= 4 else np.nan
        Rv = ev("react")
        f["react"] = med([4.0 if np.isnan(e[1]) else e[1] for e in Rv if not e[2]])
        f["react_already"] = float(np.mean([e[2] for e in Rv])) if len(Rv) >= 3 else np.nan
        A = ev("atk")
        f["casts_kill"] = len(A) / len(K) if len(K) >= 2 else np.nan
        f["extra"] = float(np.mean([e[3] for e in K])) if len(K) >= 2 else np.nan
        f["dry"] = float(np.mean([not e[1] for e in A])) if len(A) >= 4 else np.nan
        g = [e[2] for e in A if np.isfinite(e[2])]
        f["gap_iqr"] = float(np.subtract(*np.percentile(g, [75, 25]))) if len(g) >= 4 else np.nan
        f["gap_p50"] = med(g) if len(g) >= 2 else np.nan
        f["atk_moving"] = float(np.mean([e[3] for e in A])) if len(A) >= 4 else np.nan
        f["atk_air"] = float(np.mean([e[4] for e in A])) if len(A) >= 4 else np.nan
        f["atk_share"] = float(s.inatk[m].mean())
        f["exp_h"] = float(kd[kx == w].sum() * 3600 / H.WIN_S)
        f["kills"] = len(K)
        f["_t"] = float(s.t[np.flatnonzero(m)[0]])
        rows.append(f)
    return rows


def rope_tries(s):
    """a jump for a rope: up held in the air (not carried off another rope), a rope within 90 px sideways whose foot is
    in reach. ok = on a rope at the air's end or within 0.4 s of it (the floor's rope foot is climbed standing)"""
    R, out = H.ropes(s.map), []
    for e in s.airs:
        a, b = e["i"], e["j"]
        if e["rise"] < 12 or not s.U[a:b + 1].any() or (s.place[max(0, a - 10):a] == "r").any():
            continue
        c = [r for r in range(len(R)) if R[r, 1] < e["y"] - 40 and e["y"] - 110 < R[r, 2] < e["y"] + 40
             and abs(R[r, 0] - e["x"]) <= 90]
        if not c:
            continue
        r = min(c, key=lambda r: abs(R[r, 0] - e["x"]))
        q = a
        while q > 0 and s.place[q - 1] == "s" and abs(s.x[q - 1] - R[r, 0]) <= 40 and (a - q) * DT < 6:
            q -= 1
        out.append(dict(i=a, t=e["t"], r=r, ok=bool(e["land"] == "r" or (s.place[b:b + 8] == "r").any()),
                        dx=e["x"] - R[r, 0], dy=e["y"] - e["yl"], dwell=(a - q) * DT))
    return out


def capture(s, E):
    """what needs a whole stretch: the spread of take-off places, grabs, failures, the route, the evenness, the rests"""
    out = {}
    # take-off places per link floor -> another floor / rope (5 jumps or more): the spread of x
    by = defaultdict(list)
    for e in s.jumps:
        if e["n0"] and e["n1"] and e["n1"] != e["n0"]:
            by[(e["n0"], e["n1"], int(np.sign(e["xl"] - e["x"])))].append(e["x"])
    sd = {k: (len(v), float(np.std(v)), float(np.subtract(*np.percentile(v, [75, 25])))) for k, v in by.items()
          if len(v) >= 5}
    out["links_5"] = len(sd)
    out["_takeoffs"] = [[k[0], k[1], k[2], [round(x, 1) for x in v]] for k, v in by.items()]
    out["takeoff_iqr"] = H.q([v[2] for v in sd.values()], 1)
    out["takeoff_n"] = sum(v[0] for v in sd.values())
    tr = rope_tries(s)
    tries, fails = len(tr), sum(not c["ok"] for c in tr)
    again, last_fail = 0, {}
    for c in tr:
        again += c["r"] in last_fail and c["t"] - last_fail[c["r"]] < 4
        if c["ok"]:
            last_fail.pop(c["r"], None)
        else:
            last_fail[c["r"]] = c["t"]
    off, gy = [c["dx"] for c in tr if c["ok"]], [c["dy"] for c in tr if c["ok"]]
    dwell = [c["dwell"] for c in tr if c["ok"]]
    out["rope_tries"], out["rope_fails"], out["rope_again"] = tries, fails, again
    out["rope_fail_rate"] = round(fails / tries, 3) if tries else None
    out["rope_x_at_takeoff"] = H.q(off, 1)
    out["rope_grab_height"] = H.q(gy, 1)
    out["rope_dwell"] = H.q(dwell, 2)
    # jumps up to a floor: a try that comes back down, then the same jump again within 3 s and 60 px that gets there
    ok, miss = 0, 0
    J = [e for e in s.jumps if e["land"] == "s"]
    for k, e in enumerate(J):
        if e["n1"] and e["n1"] != e["n0"] and e["yl"] < e["y"] - 15:
            ok += 1
            q = k - 1
            while q >= 0 and e["t"] - J[q]["t"] < 3 * (k - q) and J[q]["n1"] == J[q]["n0"] == e["n0"] \
                    and abs(J[q]["x"] - e["x"]) < 60 and not ((s.atk > J[q]["t"] - 0.3) & (s.atk < J[q]["t"] + 0.6)).any():
                miss += 1
                q -= 1
    out["upjumps"], out["upjump_misses"] = ok, miss
    out["upjump_miss_rate"] = round(miss / (ok + miss), 3) if ok + miss else None
    # the route: blocks of 40 floors reached
    seq = [v[0] for v in s.visits]
    H2, rep, aba = [], [], []
    for a in range(0, len(seq) - 39, 40):
        b = seq[a:a + 40]
        pairs = Counter(zip(b[:-1], b[1:]))
        frm = Counter(b[:-1])
        H2.append(-sum(c / 39 * np.log2(c / frm[p[0]]) for p, c in pairs.items()))
        tri = list(zip(b[:-2], b[1:-1], b[2:]))
        c3 = Counter(tri)
        rep.append(sum(v for v in c3.values() if v > 1) / len(tri))
        aba.append(np.mean([x[0] == x[2] for x in tri]))
    out["route_blocks"] = len(H2)
    out["route_entropy_bits"], out["route_repeat3"], out["route_aba"] = H.q(H2), H.q(rep), H.q(aba)
    out["_route"] = [[round(float(a), 3) for a in v] for v in (H2, rep, aba)]
    # evenness: variance / mean of the counts per 60 s of play
    for nm, tm in (("kills", s.kt), ("moves", s.t[[v[1] for v in s.visits]] if s.visits else []), ("jumps", s.jt)):
        ii = s.win[np.searchsorted(s.t, tm).clip(0, len(s.t) - 1)] if len(tm) else np.zeros(0, int)
        c = np.bincount(ii[ii >= 0], minlength=max(1, s.nwin))[:max(1, s.nwin)]
        out[f"fano_{nm}"] = round(float(c.var(ddof=1) / c.mean()), 2) if s.nwin >= 5 and c.mean() > 0 else None
    dur = (s.t[-1] - s.t[0])
    out["minutes"], out["play_share"] = round(dur / 60, 1), round(float(s.play.mean()), 3)
    out["rests_per_10min"], out["rest_len"] = round(len(s.restlen) / dur * 600, 1), H.q(s.restlen, 1)
    out["knocks_per_min"] = round(s.knocks / (s.play.sum() * DT / 60), 1)
    out["exp_h"] = round(s.exptot / dur * 3600)
    out["jump_dwell_standing"] = H.q([e[4] for e in E["jump"] if e[4] >= 0.1 and not s.nearatk[e[0]]], 2)
    return out


def one(name):
    s = H.load(name)
    E = events(s)
    W = windows(s, E)
    ev = {"kill_change": H.q([e[1] for e in E["kill"]]), "kill_leave": H.q([6.0 if np.isnan(e[2]) else e[2] for e in E["kill"]], 2),
          "go": H.q([6.0 if np.isnan(e[1]) else e[1] for e in E["go"]], 2),
          "go_walking_already": round(float(np.mean([e[1] == 0 for e in E["go"]] or [np.nan])), 3),
          "go_in_0.3s": round(float(np.mean([0 < e[1] <= 0.3 + 1e-9 for e in E["go"]] or [np.nan])), 3),
          "_go": [6.0 if np.isnan(e[1]) else round(float(e[1]), 2) for e in E["go"]],
          "react": H.q([e[1] for e in E["react"] if not e[2]], 2),
          "react_none": round(float(np.mean([np.isnan(e[1]) for e in E["react"] if not e[2]] or [np.nan])), 3),
          "react_already": round(float(np.mean([e[2] for e in E["react"]] or [np.nan])), 3),
          "hesit_len": H.q([e[1] for e in E["hesit"]], 2), "pause_len": H.q([e[1] for e in E["pause"]], 2),
          "gap": H.q([e[2] for e in E["atk"]], 2), "extra_per_kill": round(float(np.mean([e[3] for e in E["kill"]] or [np.nan])), 3),
          "_kill_change": [round(float(e[1]), 3) for e in E["kill"]],
          "_kill_leave": [round(6.0 if np.isnan(e[2]) else float(e[2]), 2) for e in E["kill"]],
          "_react": [None if np.isnan(e[1]) else round(float(e[1]), 2) for e in E["react"] if not e[2]]}
    return name, dict(fam=s.fam, cls=s.cls, map=s.map, bot=s.bot, tick=getattr(s, "tick", 1 / 60)), W, ev, capture(s, E)


def main():
    names = list(H.USER) + list(H.PLAY) + list(H.BOT)
    meta, wins, evs, caps = {}, [], {}, {}
    with ProcessPoolExecutor(8) as ex:
        for n, m, W, ev, c in ex.map(one, names):
            meta[n], evs[n], caps[n] = m, ev, c
            wins += [dict(src=n, k=i, **w) for i, w in enumerate(W)]
    H.OUT.mkdir(parents=True, exist_ok=True)
    (H.OUT / "windows.json").write_text(json.dumps({"meta": meta, "features": FEATURES, "rows": wins}), encoding="utf-8")
    (H.OUT / "events.json").write_text(json.dumps(evs), encoding="utf-8")
    (H.OUT / "capture.json").write_text(json.dumps(caps, indent=1), encoding="utf-8")
    show = ["turns_k", "turns_p", "lrl_k", "walk_share", "move_share", "nowalk_p50", "nowalk_p90", "pauses", "jumps",
            "jump_run", "jump_travel", "hop_travel", "hop_chain", "visits", "backtrack", "hesit", "travel_turn", "speed_cv", "kill_change",
            "kill_leave", "kill_instant", "react", "react_already", "casts_kill", "extra", "dry", "gap_iqr", "gap_p50",
            "atk_moving", "atk_air", "kills"]
    print("window medians\n" + " " * 7 + " ".join(f"{k[:8]:>8s}" for k in show))
    for n in names:
        r = [w for w in wins if w["src"] == n]
        print(f"{n:6s} " + " ".join(f"{np.nanmedian([w[k] for w in r]) if any(np.isfinite(w[k]) for w in r) else np.nan:8.2f}"
                                    for k in show), len(r))
    print()
    for n in names:
        c = caps[n]
        g = lambda k: (c[k].get("p50"), c[k]["n"])  # noqa: E731,B023
        e = evs[n]
        print(f"{n:6s} go {e['go'].get('n')} p10/50/90 {e['go'].get('p10')} {e['go'].get('p50')} {e['go'].get('p90')} already "
              f"{e['go_walking_already']} <0.3 {e['go_in_0.3s']} | react {e['react']['n']} {e['react'].get('p10')} "
              f"{e['react'].get('p50')} {e['react'].get('p90')} none {e['react_none']} already {e['react_already']} | knocks/min "
              f"{c['knocks_per_min']}")
        print(f"{n:6s} {c['minutes']:5.1f}min play {c['play_share']} rests/10 {c['rests_per_10min']} | takeoffIQR {g('takeoff_iqr')} "
              f"n{c['takeoff_n']} | rope {c['rope_tries']} fail {c['rope_fail_rate']} again {c['rope_again']} x {c['rope_x_at_takeoff'].get('p10')}..{c['rope_x_at_takeoff'].get('p90')} "
              f"dwell {g('rope_dwell')} | up {c['upjumps']} miss {c['upjump_miss_rate']} | H2 {g('route_entropy_bits')} rep3 {g('route_repeat3')} aba {g('route_aba')} "
              f"| fano k {c['fano_kills']} m {c['fano_moves']} j {c['fano_jumps']} | exp/h {c['exp_h']}")


if __name__ == "__main__":
    main()
