"""Plans' amendment (2026-12-10), measurement RESTS: the user's rests and pauses, the rope time, the visits, the time
shares, the potion and buff contexts - per capture. Nothing decoded: the kept replay's cache (capload.Cap) and keys.

    python tools/brain/amend_rests.py extract CAP [CAP ...]     # -> <OUT>/ev_<cap>.pkl + rests_<cap>.json, prints
    (then amend_rests_windows.py for the 5- / 10-minute windows, amend_rests_draw.py for the pictures)

Definitions (the keys are the profile's, below):
  play keys   walk, up / down, jump, attack, loot, buffs / skills. NOT play keys: potions (an instant) and menu / chat
              keys (i, esc, s, k, enter, pageup ...): they are listed inside a rest but do not end it.
  rest (a)    no play key held for 2 s or more (from the last play key's release to the next play key's press).
  rest (b)    play keys held, but only up and / or down, with no other play key pressed and our feet still (moved
              <= STILL_PX within +-0.1 s on every tick; feet unknown = not still): hanging on a rope holding up/down.
              A rest run = the maximal run of ticks (0.05 s) that are (a) or (b); its (b) seconds are reported.
  strict      no key down at all (any key, menus and potions too) - the plan's earlier definition, for comparison.
  pause       a rest run of 0.5-2 s (counts and lengths only); "outside shooting" = not inside a shooting run
              (goal_timeline's runs: attack presses with gaps under 1.0 s, + 0.7 s).
  cast        an attack press followed within 0.35 s by an MP fall of the skill's cost (cost-3 .. cost).
  buff cast   (Beeperz) an MP fall of 12-15 (Haste) within 1.6 s after a key-1 tap, of 27-30 (Claw Booster) within
              1.6 s after a key-2 tap; neither within 0.35 s after an attack press.
  EXP step    a rise of the EXP reading; a fall of more than half = the level-up.
  potion      a press of the HP / MP potion key; its step = the first HP / MP rise within 1.0 s after it.
  visit       (proto_play.py) consecutive standing frames on one node; air / rope frames between two stands on the
              same node do not end it.
"""
import bisect
import collections
import json
import pickle
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from capload import Cap, LIVE, CORPUS  # noqa: E402
from goal_timeline import runs, SHOOT_GAP_S, LOOT_GAP_S, BUFF_GAP_S, IDLE_S, SWING_S  # noqa: E402
from jumpshot_kinds import classify  # noqa: E402

OUT = Path(CORPUS) / "work" / "utility-plan" / "amend" / "rests"
DT = 0.05
STILL_PX = 3.0
SHORT = {"20261210_001917_1#0": "JJ2", "20261126_200826_2#0": "M1", "20261126_202434_4#0": "M2",
         "20261127_235920_1#2": "M3", "20261210_103325_2#0": "REF", "20261121_000219_2#0": "SP"}
BEEPERZ = dict(attack=("space",), cost=16, jump=("shift",), loot=("z",), hp=("delete",), mp=("end", "home"),
               buff=("1", "2"), walk=("left", "right"), ud=("up", "down"), other=("c",), reach=400)
PROF = {
    "JJ2": dict(BEEPERZ, cost=8, other=("q",), reach=300, buff=("1", "2")),
    "M1": BEEPERZ, "M2": BEEPERZ, "M3": BEEPERZ, "REF": BEEPERZ,
    "SP": dict(attack=("q", "c", "w"), cost=None, jump=("shift",), loot=("z",), hp=("delete", "pagedown"),
               mp=("end",), buff=(), walk=("left", "right"), ud=("up", "down"), other=("e",), reach=None),
}


def pct(v, nd=2):
    v = [x for x in v if x is not None and not (isinstance(x, float) and np.isnan(x))]
    if not v:
        return {"n": 0}
    a = np.asarray(v, float)
    return {"n": len(a), "min": round(float(a.min()), nd), "p10": round(float(np.percentile(a, 10)), nd),
            "p50": round(float(np.percentile(a, 50)), nd), "p90": round(float(np.percentile(a, 90)), nd),
            "max": round(float(a.max()), nd)}


def filt(vals):
    """A reading list (None = not read) -> float array, carried forward, with a 5-reading running median."""
    a = np.array([np.nan if v is None else float(v) for v in vals])
    ok = ~np.isnan(a)
    if not ok.any():
        return a
    idx = np.where(ok, np.arange(len(a)), 0)
    np.maximum.accumulate(idx, out=idx)
    a = a[idx]
    a[:np.argmax(ok)] = np.nan
    pad = np.pad(a, 2, mode="edge")
    return np.median(np.lib.stride_tricks.sliding_window_view(pad, 5), axis=1)


class Ev:
    """Everything this measurement needs from one capture, small enough to keep (no frames' mob lists)."""


def extract(cap):
    name = SHORT.get(cap, cap)
    P = PROF[name]
    cp = Cap(cap)
    e = Ev()
    e.cap, e.name, e.dur, e.has_state = cap, name, cp.dur, cp.has_state
    e.pr = {k: [list(x) for x in v] for k, v in cp.pr.items()}
    e.keys = cp.keys
    play = set(P["walk"] + P["ud"] + P["jump"] + P["attack"] + P["loot"] + P["buff"] + P["other"])
    pots = set(P["hp"] + P["mp"])
    e.play = sorted(play)
    # ------------------------------------------------------------ held play keys on the tick grid
    grid = np.arange(0, e.dur, DT)
    ng = len(grid)
    held_any = np.zeros(ng, bool)          # any play key
    held_nonud = np.zeros(ng, bool)        # a play key other than up / down
    held_ud = np.zeros(ng, bool)
    down_nonud = np.zeros(ng, bool)        # a play key other than up / down goes down in the tick
    strict = np.zeros(ng, bool)            # any key at all
    for k, v in cp.pr.items():
        for t0, t1 in v:
            a = int(t0 / DT)
            b = int((t1 if t1 is not None else e.dur) / DT) + 1
            strict[a:b] = True
            if k in play:
                held_any[a:b] = True
                if k in P["ud"]:
                    held_ud[a:b] = True
                else:
                    held_nonud[a:b] = True
                    if a < ng:
                        down_nonud[a] = True
    e.grid = grid
    # ------------------------------------------------------------ the state on the grid
    fi = np.clip(np.searchsorted(cp.T, grid, side="right") - 1, 0, cp.n - 1) if cp.has_state else None
    if cp.has_state:
        me = cp.me
        e.place = cp.place[fi]
        e.node = cp.node[fi]
        e.me = me[fi]
        hpf, mpf = filt(cp.hp), filt(cp.mp)
        hpm, mpm = filt(cp.hp_max), filt(cp.mp_max)
        e.hps, e.mps = (hpf / hpm)[fi], (mpf / mpm)[fi]
        e.hp, e.mp = hpf[fi], mpf[fi]
        # the minimap's reading where the feet are unknown
        mpos = np.full((ng, 2), np.nan)
        lastm = None
        k = 0
        for g in range(ng):
            while k <= fi[g]:
                if cp.mpos[k] is not None:
                    lastm = (cp.T[k], cp.mpos[k])
                k += 1
            if lastm is not None and grid[g] - lastm[0] < 1.0:
                mpos[g] = lastm[1]
        e.mpos = mpos
        # still: feet moved <= STILL_PX within +-0.1 s (2 ticks)
        a, b = np.roll(e.me, 2, 0), np.roll(e.me, -2, 0)
        mv = np.maximum(np.hypot(*(e.me - a).T), np.hypot(*(b - e.me).T))
        e.still = mv <= STILL_PX                     # NaN -> False
        e.move = mv > STILL_PX
        e.mv = mv
        # mobs: nearest live, live within 400 px / within reach, live on our node (at the grid ticks; slow part)
        near = np.full(ng, np.nan)
        n400 = np.zeros(ng, np.int16)
        onnode = np.zeros(ng, np.int16)
        lastfeet = np.array([np.nan, np.nan])
        e.lastfeet = np.full((ng, 2), np.nan)
        for g in range(ng):
            f = e.me[g]
            if not np.isnan(f[0]):
                lastfeet = f
            elif not np.isnan(mpos[g, 0]):
                lastfeet = mpos[g]
            e.lastfeet[g] = lastfeet
            ms = [m for m in cp.mobs[fi[g]] if m[5] in LIVE]
            if ms and not np.isnan(lastfeet[0]):
                d = [np.hypot(m[2] - lastfeet[0], m[3] - lastfeet[1]) for m in ms]
                near[g] = min(d)
                n400[g] = sum(1 for x in d if x <= 400)
            if e.place[g] == cp.STAND:
                onnode[g] = sum(1 for m in ms if m[4] == e.node[g])
        e.near, e.n400, e.onnode = near, n400, onnode
        e.STAND, e.AIR, e.ROPE = cp.STAND, cp.AIR, cp.ROPE
        # live mobs on each node at each tick are needed for the visits' ends: kept per visit below
    # ------------------------------------------------------------ casts, buffs, EXP, potions
    att = sorted(t0 for k in P["attack"] for t0, _ in cp.pr.get(k, []))
    e.att = att
    if cp.has_state and P["cost"]:
        c = P["cost"]
        e.casts = [t for t in att if (s := cp.step(cp.mp, t, 0.35, -1)) and c - 3 <= s[0] <= c]
    else:
        e.casts = list(att)
    e.jumps = sorted(t0 for k in P["jump"] for t0, _ in cp.pr.get(k, []))
    e.loots = sorted(t0 for k in P["loot"] for t0, _ in cp.pr.get(k, []))
    e.hp_pr = sorted(t0 for k in P["hp"] for t0, _ in cp.pr.get(k, []))
    e.mp_pr = sorted(t0 for k in P["mp"] for t0, _ in cp.pr.get(k, []))
    e.buff_pr = sorted((t0, k) for k in P["buff"] for t0, _ in cp.pr.get(k, []))
    e.exp_steps, e.levelups, e.buffs = [], [], []
    if cp.has_state:
        ex = filt(cp.exp)
        d = np.diff(ex)
        for i in np.flatnonzero(d != 0):
            if d[i] > 0:
                e.exp_steps.append((float(cp.T[i + 1]), float(d[i])))
            elif d[i] < -0.5 * ex[i]:
                e.levelups.append(float(cp.T[i + 1]))
        if name != "JJ2" and name != "SP":
            mpf = filt(cp.mp)
            dm = np.diff(mpf)
            k1 = sorted(t0 for t0, _ in cp.pr.get("1", []))
            k2 = sorted(t0 for t0, _ in cp.pr.get("2", []))
            for i in np.flatnonzero(dm < 0):
                t, s = float(cp.T[i + 1]), -dm[i]
                ja = bisect.bisect_right(att, t) - 1
                if ja >= 0 and t - att[ja] <= 0.35 and s <= 16:
                    continue
                for key, ts, lo, hi in (("1", k1, 12, 15), ("2", k2, 27, 30)):
                    j = bisect.bisect_right(ts, t) - 1
                    if lo <= s <= hi and j >= 0 and t - ts[j] <= 1.6:
                        e.buffs.append((t, key))
    # ------------------------------------------------------------ rests
    rest_tick = ~held_any.copy()
    if cp.has_state:
        rest_tick |= held_ud & ~held_nonud & e.still
    # a down of a non-up/down play key ends it (held_nonud covers it)
    e.rest_tick = rest_tick
    e.ud_tick = held_ud & ~held_nonud & rest_tick & held_any
    runs_ = []
    g = 0
    while g < ng:
        if rest_tick[g]:
            h = g
            while h < ng and rest_tick[h]:
                h += 1
            runs_.append((g, h))
            g = h
        else:
            g += 1
    e.rest_runs = [(grid[a], grid[b - 1] + DT, int(e.ud_tick[a:b].sum()) * DT) for a, b in runs_]
    sr = []
    g = 0
    while g < ng:
        if not strict[g]:
            h = g
            while h < ng and not strict[h]:
                h += 1
            sr.append((grid[g], grid[h - 1] + DT))
            g = h
        else:
            g += 1
    e.strict_runs = sr
    # shooting runs (goal_timeline)
    e.shoot = runs(att, SHOOT_GAP_S, SWING_S)
    return e, cp


def at(e, t):
    return max(0, min(len(e.grid) - 1, int(t / DT)))


def describe_rest(e, cp, t0, t1, ud_s):
    """One rest's row."""
    P = PROF[e.name]
    r = dict(t=round(t0, 2), len=round(t1 - t0, 2), ud_s=round(ud_s, 2))
    g0, g1 = at(e, t0 + 0.05), at(e, t1 - 0.05)
    if e.has_state:
        pl = collections.Counter(int(x) for x in e.place[g0:g1 + 1])
        names = {-1: "?", e.STAND: "stand", e.AIR: "air", e.ROPE: "rope", 2: "fly"}
        r["place"] = {names.get(k, k): round(v * DT, 1) for k, v in pl.most_common()}
        known = [int(x) for x in e.place[g0:g1 + 1] if x >= 0]
        main = collections.Counter(known).most_common(1)
        r["where"] = names[main[0][0]] if main else "?"
        nodes = collections.Counter(int(n) for n, p in zip(e.node[g0:g1 + 1], e.place[g0:g1 + 1]) if p >= 0)
        r["node"] = nodes.most_common(1)[0][0] if nodes else None
        f = e.me[g0]
        if not np.isnan(f[0]):
            r["pos"], r["pos_from"] = [round(float(f[0])), round(float(f[1]))], "feet"
        else:
            mm = [m for m in e.mpos[g0:g1 + 1] if not np.isnan(m[0])]
            if mm:
                r["pos"], r["pos_from"] = [round(float(mm[0][0])), round(float(mm[0][1]))], "minimap"
            else:
                lf = e.lastfeet[g0]
                r["pos"] = None if np.isnan(lf[0]) else [round(float(lf[0])), round(float(lf[1]))]
                r["pos_from"] = "last known"
        r["feet_known"] = round(float(np.mean(~np.isnan(e.me[g0:g1 + 1, 0]))), 2)
        r["hp_s"], r["mp_s"] = round(float(e.hps[g0]), 2), round(float(e.mps[g0]), 2)
        r["hp_s_end"], r["mp_s_end"] = round(float(e.hps[g1]), 2), round(float(e.mps[g1]), 2)
        r["edge"] = "capture start" if t0 < 0.5 else "capture end" if t1 > e.dur - 0.5 else None
        hp = e.hp[g0:g1 + 1]
        r["hp_lost"] = int(np.nansum(np.clip(-np.diff(hp), 0, None)))
        r["near"] = None if np.isnan(e.near[g0]) else round(float(e.near[g0]))
        r["n400"] = int(e.n400[g0])
        r["on_node"] = int(e.onnode[g0]) if e.place[g0] == e.STAND else None
        k = bisect.bisect_right(e.casts, t0) - 1
        r["since_cast"] = round(t0 - e.casts[k], 1) if k >= 0 else None
        xs = [t for t, _ in e.exp_steps]
        k = bisect.bisect_right(xs, t0) - 1
        r["since_exp"] = round(t0 - xs[k], 1) if k >= 0 else None
        r["buff_near"] = [(round(t - t0, 1), key) for t, key in e.buffs if t0 - 10 <= t <= t1 + 10]
        # the end
        ge = at(e, t1)
        r["end_near"] = None if np.isnan(e.near[min(ge, len(e.grid) - 1)]) else round(float(e.near[ge]))
        gb = at(e, t1 - 2)
        r["end_hp_fell"] = bool(np.nanmax(e.hp[gb:ge + 1]) - e.hp[ge] > 0) if ge > gb else False
        reach = P["reach"] or 400
        r["end_mob_came"] = bool(not np.isnan(e.near[ge]) and e.near[ge] <= reach and
                                 (np.isnan(e.near[gb]) or e.near[gb] > reach))
    r["pots_before"] = [round(t - t0, 1) for t in e.hp_pr + e.mp_pr if t0 - 10 <= t < t0]
    r["pots_in"] = [(round(t - t0, 1), "hp" if t in e.hp_pr else "mp") for t in sorted(e.hp_pr + e.mp_pr)
                    if t0 <= t < t1]
    play = set(e.play)
    r["menu_in"] = [x["key"] for x in e.keys if x["down"] and t0 <= x["t"] < t1 and x["key"] not in play
                    and x["key"] not in PROF[e.name]["hp"] + PROF[e.name]["mp"]]
    nxt = [x for x in e.keys if x["down"] and x["t"] >= t1 - 0.06 and x["key"] in play]
    r["end_key"] = nxt[0]["key"] if nxt else None
    a5 = lambda ts: sum(1 for t in ts if t1 <= t < t1 + 5)  # noqa: E731
    walks = sorted(t0_ for k in ("left", "right") for t0_, _ in e.pr.get(k, []))
    uds = sorted(t0_ for k in ("up", "down") for t0_, _ in e.pr.get(k, []))
    r["after5"] = dict(casts=a5(e.casts), attack=a5(e.att), jumps=a5(e.jumps), loot=a5(e.loots), walk=a5(walks),
                       updown=a5(uds), pots=a5(e.hp_pr + e.mp_pr), buffs=a5([t for t, _ in e.buff_pr]))
    r["after_first"] = [x["key"] for x in e.keys if x["down"] and t1 - 0.06 <= x["t"] < t1 + 5][:6]
    return r


def rope_time(e):
    """REF / JJ2: what the rope time is made of (ticks with place = rope)."""
    if not e.has_state:
        return None
    rope = e.place == e.ROPE
    tot = rope.sum() * DT
    inrest = np.zeros(len(e.grid), bool)
    for t0, t1, _ in e.rest_runs:
        if t1 - t0 >= 2:
            inrest[at(e, t0):at(e, t1)] = True
    out = {"rope_s": round(tot, 1), "share_of_time": round(float(rope.mean()), 3),
           "of_known_place": round(float(rope.sum() / max(1, (e.place >= 0).sum())), 3)}
    mv = e.mv
    still = rope & (mv <= STILL_PX)
    moving = rope & (mv > STILL_PX)
    unk = rope & np.isnan(mv)
    out["moving_s"], out["still_s"], out["feet_unknown_s"] = [round(x.sum() * DT, 1) for x in (moving, still, unk)]
    out["still_in_rest2s_s"] = round((still & inrest).sum() * DT, 1)
    out["still_not_rest_s"] = round((still & ~inrest).sum() * DT, 1)
    # keys held on rope ticks, split by moving / still
    keyset = collections.Counter()
    for k in ("up", "down", "left", "right", "shift", "space", "z"):
        pass
    held = {}
    for k in ("up", "down", "left", "right", "shift", "space", "z"):
        h = np.zeros(len(e.grid), bool)
        for t0, t1 in e.pr.get(k, []):
            h[int(t0 / DT):int((t1 if t1 is not None else e.dur) / DT) + 1] = True
        held[k] = h
    combos = collections.Counter()
    for g in np.flatnonzero(rope):
        ks = "+".join(k for k in ("up", "down", "left", "right", "shift", "space", "z") if held[k][g]) or "none"
        combos[("moving" if moving[g] else "still" if still[g] else "unknown", ks)] += 1
    out["by_keys"] = {f"{a}|{b}": round(v * DT, 1) for (a, b), v in combos.most_common(16)}
    # casts on a rope tick
    out["casts_on_rope"] = sum(1 for t in e.casts if rope[at(e, t)])
    out["casts"] = len(e.casts)
    # rope stays: contiguous rope ticks (gaps of unknown place under 0.5 s bridged)
    stays, g, ng = [], 0, len(e.grid)
    while g < ng:
        if rope[g]:
            h = g
            while h < ng and (rope[h] or (e.place[h] == -1 and h - g < 10 and h + 1 < ng and rope[h + 1])):
                h += 1
            st = still[g:h].sum() * DT
            stays.append(((h - g) * DT, st))
            g = h
        else:
            g += 1
    L = [a for a, _ in stays]
    out["stays"] = {"n": len(stays), "length": pct(L, 1),
                    "seconds_in_stays": {"<2 s": round(sum(x for x in L if x < 2), 1),
                                         "2-10 s": round(sum(x for x in L if 2 <= x < 10), 1),
                                         ">=10 s": round(sum(x for x in L if x >= 10), 1)},
                    "n_ge10": sum(1 for x in L if x >= 10)}
    return out


def visits(e, cp):
    if not e.has_state:
        return None
    pl, nd, T = cp.place, cp.node, cp.T
    V = []
    for i in np.flatnonzero(pl == cp.STAND):
        n = int(nd[i])
        if V and V[-1][0] == n:
            V[-1][2], V[-1][4] = T[i], i
        else:
            V.append([n, T[i], T[i], i, i])
    rope = pl == cp.ROPE
    xs = [t for t, _ in e.exp_steps]
    rows = []
    for k, (n, ta, tb, ia, ib) in enumerate(V):
        left = sum(1 for m in cp.mobs[ib] if m[5] in LIVE and m[4] == n)
        nxt = V[k + 1][3] if k + 1 < len(V) else ib
        rope_after = float(np.sum(rope[ib:nxt]) / 60.0)
        rows.append(dict(node=n, t=round(float(ta), 2), len=round(float(tb - ta), 2),
                         casts=sum(1 for t in e.casts if ta <= t <= tb), exp=sum(1 for t in xs if ta <= t <= tb),
                         left_live=left, rope_after=round(rope_after, 2)))
    long_ = [r for r in rows if r["len"] >= 1.0]
    summ = {"n_all": len(rows), "n_ge1s": len(long_), "len_ge1s": pct([r["len"] for r in long_], 1),
            "casts": pct([r["casts"] for r in long_], 0), "exp": pct([r["exp"] for r in long_], 0),
            "ended_with_live": sum(1 for r in long_ if r["left_live"] > 0),
            "ended_empty": sum(1 for r in long_ if r["left_live"] == 0),
            "rope_between_s": pct([r["rope_after"] for r in rows if r["rope_after"] > 0], 1),
            "rope_between_total_s": round(sum(r["rope_after"] for r in rows), 1),
            "share_of_time_in_visits_ge1s": round(sum(r["len"] for r in long_) / e.dur, 3),
            "casts_in_visits_ge1s": sum(r["casts"] for r in long_), "casts_total": len(e.casts),
            "visits_per_min": round(len(long_) / e.dur * 60, 2)}
    return summ, rows


def shares(e):
    """goal_timeline's labels on its own 0.05 s grid (idle: no key down at all for IDLE_S = 1.0 s)."""
    grid = np.arange(0, e.dur, 0.05)
    lab = np.full(len(grid), "move", dtype=object)
    by = {"loot": e.loots, "buff": [t for t, _ in e.buff_pr]}
    loot = runs(by["loot"], LOOT_GAP_S, 0.1)
    buff = runs(by["buff"], BUFF_GAP_S, 0.3)
    idle = [(a, b) for a, b in e.strict_runs if b - a >= IDLE_S]

    def paint(eps, name):
        for x in eps:
            lab[int(x[0] / 0.05):int(x[1] / 0.05) + 1] = name
    paint(idle, "idle")
    paint(loot, "loot")
    paint(e.shoot, "shoot")
    paint(buff, "buff")
    return lab[:len(grid)]


def shot_kinds(e):
    class _C:
        pass
    c = _C()
    c.pr = e.pr
    c.walk_presses = lambda: sorted((t0, t1, k) for k in ("left", "right") for t0, t1 in e.pr.get(k, []))
    c.held = lambda t, k: any(t0 <= t and (t1 is None or t1 >= t) for t0, t1 in e.pr.get(k, []))
    jt = sorted(t0 for k in PROF[e.name]["jump"] for t0, _ in e.pr.get(k, []))
    out = []
    for ta in sorted(t0 for t0, _ in e.pr.get("space", [])):
        j = bisect.bisect_right(jt, ta + 0.25) - 1
        if j < 0 or abs(ta - jt[j]) > 0.25:
            out.append((ta, "ground"))
        else:
            out.append((ta, classify(c, jt[j], ta)[0]))
    return out


def pot_ctx(e, cp, kind):
    """The HP / MP share at each potion press; matched step = the first rise within 1.0 s."""
    prs = e.hp_pr if kind == "hp" else e.mp_pr
    vals, mx = (cp.hp, cp.hp_max) if kind == "hp" else (cp.mp, cp.mp_max)
    sh, matched, sizes = [], 0, []
    for t in prs:
        i = cp.at(t - 0.02)
        if vals[i] is None or not mx[i]:
            continue
        sh.append(vals[i] / mx[i])
        s = cp.step(vals, t, 1.0, +1)
        if s:
            matched += 1
            sizes.append(s[0])
    return {"presses": len(prs), "share": pct(sh, 3), "matched_step": matched, "step_size": pct(sizes, 0)}


def buff_recasts(e):
    rows = []
    for key in ("1", "2"):
        ts = [t for t, k in e.buffs if k == key]
        for a, b in zip(ts, ts[1:]):
            g = at(e, b)
            cb = sum(1 for t in e.casts if b - 2 <= t < b)
            ca = sum(1 for t in e.casts if b < t <= b + 2)
            rows.append(dict(key=key, t=round(b, 1), since=round(b - a, 1), casts_2s_before=cb, casts_2s_after=ca,
                             n_reach=int(e.n400[g]), near=None if np.isnan(e.near[g]) else round(float(e.near[g])),
                             place={e.STAND: "stand", e.AIR: "air", e.ROPE: "rope"}.get(int(e.place[g]), "?")))
    return rows


def main():
    caps = sys.argv[2:] if sys.argv[1] == "extract" else sys.argv[1:]
    OUT.mkdir(parents=True, exist_ok=True)
    for cap in caps:
        e, cp = extract(cap)
        res = {"cap": cap, "name": e.name, "dur_s": round(e.dur, 1)}
        rows = [describe_rest(e, cp, a, b, u) for a, b, u in e.rest_runs if b - a >= 2.0]
        res["rests"] = rows
        L = [r["len"] for r in rows]
        mins = e.dur / 60
        summ = {"n": len(rows), "per_10min": round(len(rows) / mins * 10, 2), "length": pct(L, 1),
                "n_ge": {s: sum(1 for x in L if x >= s) for s in (2, 5, 10, 30, 60)},
                "seconds_total": round(sum(L), 1), "share_of_time": round(sum(L) / e.dur, 3),
                "pure_b": sum(1 for r in rows if r["ud_s"] >= r["len"] - 0.06),
                "with_b_part": sum(1 for r in rows if r["ud_s"] > 0)}
        if e.has_state:
            summ["where"] = dict(collections.Counter(r["where"] for r in rows))
            summ["where_ge5"] = dict(collections.Counter(r["where"] for r in rows if r["len"] >= 5))
            summ["hp_lost"] = sum(1 for r in rows if r["hp_lost"] > 0)
            summ["mobs_400"] = sum(1 for r in rows if r["n400"] > 0)
        res["summary"] = summ
        sp = [b - a for a, b, _ in e.rest_runs if 0.5 <= b - a < 2.0]
        sp_out = [b - a for a, b, _ in e.rest_runs if 0.5 <= b - a < 2.0 and not
                  any(s0 <= a <= s1 for s0, s1, _ in e.shoot)]
        res["pauses_0.5_2"] = {"n": len(sp), "per_min": round(len(sp) / mins, 2), "length": pct(sp, 2),
                               "outside_shooting": {"n": len(sp_out), "per_min": round(len(sp_out) / mins, 2),
                                                    "length": pct(sp_out, 2)}}
        st = [b - a for a, b in e.strict_runs]
        res["strict_no_key"] = {"ge2": sum(1 for x in st if x >= 2), "ge2_lengths": sorted(round(x, 1) for x in st if x >= 2),
                                "0.5-2_per_min": round(sum(1 for x in st if 0.5 <= x < 2) / mins, 2)}
        # held-but-nothing diagnostics: walk key held, feet still, >= 2 s; attack held with no cast >= 2 s
        if e.has_state:
            diag = {}
            for k in ("left", "right", "space", "up", "down"):
                n = []
                for t0, t1 in e.pr.get(k, []):
                    if t1 is None or t1 - t0 < 2:
                        continue
                    g0, g1 = at(e, t0 + 0.2), at(e, t1)
                    path = np.nansum(np.hypot(*np.diff(e.me[g0:g1 + 1], axis=0).T))
                    nc = sum(1 for t in e.casts if t0 <= t <= t1)
                    n.append((round(t0, 1), round(t1 - t0, 1), round(float(path)), nc))
                diag[k] = n
            res["long_holds"] = diag
            res["rope"] = rope_time(e)
            v = visits(e, cp)
            res["visits"] = v[0]
            res["visit_rows"] = v[1]
            if e.name in ("REF", "JJ2", "M1", "M2", "M3"):
                res["potions"] = {"hp": pot_ctx(e, cp, "hp"), "mp": pot_ctx(e, cp, "mp")}
            if e.name in ("REF", "M1", "M2", "M3"):
                res["buff_recasts"] = buff_recasts(e)
                res["buff_casts"] = {"1": sum(1 for _, k in e.buffs if k == "1"),
                                     "2": sum(1 for _, k in e.buffs if k == "2")}
        lab = shares(e)
        res["shares"] = {k: round(v / len(lab), 4) for k, v in collections.Counter(lab).items()}
        res["counts"] = {"attack_presses": len(e.att), "casts": len(e.casts), "exp_steps": len(e.exp_steps),
                         "levelups": e.levelups, "hp_presses": len(e.hp_pr), "mp_presses": len(e.mp_pr),
                         "jumps": len(e.jumps), "loot": len(e.loots), "buff_presses": len(e.buff_pr)}
        e.labels = lab
        e.kinds = shot_kinds(e)
        safe = cap.replace("#", "_")
        (OUT / f"rests_{e.name}.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
        del cp
        with open(OUT / f"ev_{e.name}.pkl", "wb") as fh:
            pickle.dump(e.__dict__, fh, protocol=pickle.HIGHEST_PROTOCOL)
        print(f"\n=== {e.name} {cap} {e.dur / 60:.1f} min -> rests_{e.name}.json ({safe})")
        print(json.dumps({k: res[k] for k in ("summary", "pauses_0.5_2", "strict_no_key", "shares", "counts")},
                         default=str))
        for r in rows:
            print("  ", {k: r.get(k) for k in ("t", "len", "edge", "where", "node", "pos", "hp_s", "mp_s", "mp_s_end",
                                              "since_cast", "since_exp", "n400", "on_node", "hp_lost", "pots_before",
                                              "pots_in", "menu_in", "buff_near", "end_key", "end_hp_fell",
                                              "end_mob_came", "after5")})
        if "rope" in res:
            print("rope", json.dumps(res["rope"]))
            print("visits", json.dumps(res["visits"]))
            print("long holds", json.dumps(res["long_holds"]))
        for k in ("potions", "buff_casts"):
            if k in res:
                print(k, json.dumps(res[k]))


if __name__ == "__main__":
    main()
