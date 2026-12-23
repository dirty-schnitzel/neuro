"""PLAN-movement, measurement H, wave 2: the first wave's movement features (mv_h_features.py, unchanged) on the card
captures beside all of the first wave's streams, for windows of 60, 30 and 15 s of play.

    python tools/brain/mv_h2_features.py K1 K2 [K3 K4] [--raw]      -> <H2>/windows_<win>_<aligned|raw>.json (+ _t, _loot
                                                                      a window), events_*.json, capture_*.json

What differs from mv_h_features.py:
  a cast's time    the FIRST press of a chain (presses under 0.25 s apart): on the card recordings the user taps the attack
                   key twice (24 % / 48 % of presses) and the first wave's reader blamed the second tap, 0.09 s late; the
                   casts whose MP fall the pet's potion hid (+150 - 16 / 13) are put back. Every claw capture is read so.
  --short          the rests under 10 s stay in the play, for every stream (platform mode waits for spawns)
  AH1.., AR1..     brain v2's hunts on Ant Tunnel IV of 110 s or more, held to platforms / roaming (ANT)
  a floor          graph nodes that are one ground to a player are joined (Transfer Area's slopes); --rawnodes: not
  the plain throw  (key c, no MP) counts as an attack on the card captures (K3: 25 presses)
  _blind           share of the window spent on a floor where our position is often hidden (BLIND); _missing its holes
  _loot            loot key presses in the window (the pet loots on the card captures)
  --raw            the card's keys as recorded (0.05 s less key -> picture than aligned); the host captures are the same
  REFlate          REF with its own keys 0.05 s earlier: a picture 0.05 s later behind the keys, nothing else changed
                   (what the card's delay alone does)
The old streams (bots, spearman, runs/play) are read from the first wave's cache, never rebuilt.
"""
import bisect
import json
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv_i0_card as I  # noqa: E402
import mv_h_features as F  # noqa: E402
import mv_h_lib as H  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\H2")
OLD = Path(r"F:\dev\maple-corpus\work\movement-plan\H\streams")
CLAWS = ("REF", "M1", "M2", "M3", "JJ2")
CHAIN = 0.25
BLIND = {"K3": (60,), "M3": (60,)}          # The Murky Swamp II's ground floor: grass hides our tag 31 % of the time
SHORT = "--short" in sys.argv               # rests under 10 s stay in the play (waits for a spawn), files ..._short.json
DROP = {"K4": ((350, 400), (1220, 1230))}   # the user typed in the chat
ANT = {   # brain v2 on Ant Tunnel IV, every hunt of 110 s or more: held to marked platforms / free to roam
    "AH1": "20261115_201626_3", "AH2": "20261115_200927_1", "AH3": "20261115_015246_2", "AH4": "20261115_201302_2",
    "AH5": "20261117_094333_1", "AH6": "20261117_111248_1", "AH7": "20261117_093228_1",
    "AR1": "air1/20261109_085235_6", "AR2": "20261109_003124_1", "AR3": "20261109_013258_1", "AR4": "react1", "AR5": "air1/fix3",
    "AR6": "press1", "AR7": "20261109_014315_2", "AR8": "air1/20261109_090901_12", "AR9": "air1/20261109_091830_21",
    "AR10": "air1/20261109_091302_15", "AR11": "20261109_013910_2"}
H.BOT.update({k: (v, "ant hold" if k[1] == "H" else "ant roam", "melee", 139) for k, v in ANT.items()})
SEAMS = "--rawnodes" not in sys.argv        # off: the graph's nodes as they are (the first wave's), files ..._rawnodes.json


def casts(c, pr, cost):
    """every fall of the MP by the cost (less 0 / 3 / 6), also under a potion of 150; its time = the first press of the
    chain at most 0.6 s before it, else the fall less 0.2 s (REF's median)"""
    dn = sorted(d for d, _ in pr)
    out, last, used, npress = [], None, set(), 0
    for i, v in enumerate(c.mp):
        if v is None:
            continue
        if last is not None and (last - v in (cost, cost - 3, cost - 6)
                                 or (cost == 16 and v - last in (134, 137, 140))):
            t = float(c.T[i])
            j = bisect.bisect_right(dn, t) - 1
            while j > 0 and dn[j] - dn[j - 1] < CHAIN and t - dn[j - 1] <= 0.6:
                j -= 1
            if j >= 0 and t - dn[j] <= 0.6 and j not in used:
                used.add(j)
                out.append(dn[j])
                npress += 1
            else:
                out.append(t - 0.2)
        last = v
    return sorted(out), npress


def stream(name, card, align):
    """_stream with one ground cut into several graph nodes joined into one floor (mv_a2_lib's seams)"""
    s = _stream(name, card, align)
    raw = s.node
    own = name in H.PLAY or (name in H.BOT and H.BOT[name][1] != "utility")     # brain v2's own platforms: its place jumps
    s.seams = seams(s, a2_seams(name, card)) if SEAMS and not own else []       # floor to floor with no air between
    if s.seams:
        for a, b in s.seams:
            s.node = np.where(s.node == b, a, s.node)
        s = H.derive(s)
    s.rawnode = raw
    if SHORT or name in DROP:
        replay_time(s, DROP.get(name, ()))
    return s


def replay_time(s, drop):
    """the play time again: the chat out; with --short the rests under 10 s back in (our position known all through)"""
    rest = s.rest.copy()
    if SHORT:
        lost = (s.place == "?") | np.isnan(s.x)
        for a, b in H.runs_of(s.rest):
            if (b - a) * H.DT < 10 and not lost[a:b].any():
                rest[a:b] = False
    for a, b in drop:
        rest[(s.t >= a) & (s.t <= b)] = True
    s.travel = s.travel & ~rest
    s.rest, s.play = rest, ~rest
    s.pt = np.cumsum(s.play) * H.DT
    s.win = np.where(s.play, (s.pt // H.WIN_S).astype(int), -1)
    s.nwin = int(s.pt[-1] // H.WIN_S)
    s.win[s.win >= s.nwin] = -1


def events(s):
    """mv_h_features' events; "the last mob here is dead" only where our position is known from the kill to 0.8 s after it (with
    no position no mob is in reach: on K3's ground floor 5 of 12 cases were that)"""
    E = F.events(s)
    E["go"] = [e for e in E["go"] if np.isfinite(s.x[e[0]:e[0] + 17]).all()]
    return E


def on_ground(s, W):
    """the no-walk stretches with the rope time cut out of them (a climb needs no walk key), windows' p50 / p90 / share"""
    off = [[] for _ in W]
    for a, b in H.runs_of(~s.walk & s.play):
        n = (s.place[a:b] != "r").sum() * H.DT
        if n > 0 and s.win[a] >= 0:
            off[s.win[a]].append(n)
    for i, (w, v) in enumerate(zip(W, off)):
        m = s.win == i
        w["_off_p50"], w["_off_p90"] = (float(q) for q in np.percentile(v, [50, 90])) if v else (np.nan, np.nan)
        w["_off_share"] = float((~s.walk[m] & (s.place[m] != "r")).sum() / max(1, (s.place[m] != "r").sum()))


def a2_seams(name, card):
    """the pairs mv_a2_lib joined on this capture (its 60-a-second visits), kept in H2/seams.json"""
    if name not in card and name not in ("REF", "M1", "M2", "M3"):
        return []
    f = OUT / "seams.json"
    d = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    if name not in d:
        import mv_a2_lib as A2
        d[name] = [[int(a), int(b)] for a, b in A2.load(name).merged]
        f.write_text(json.dumps(d), encoding="utf-8")
    return d[name]


def seams(s, known=()):
    """[(kept node, joined node)]: two floors we walked between with no air and no rope (standing on one, 0.05 s later on
    the other, no step of 25 px or more in height), as mv_a2_lib's; each group under its smallest node"""
    i = np.flatnonzero((s.place[1:] == "s") & (s.place[:-1] == "s") & (s.node[1:] != s.node[:-1]) & (s.node[1:] > 0)
                       & (s.node[:-1] > 0) & (np.abs(np.diff(s.y)) < 25) & (np.abs(np.diff(s.x)) < 25))
    rep = {}

    def top(v):
        while rep.get(v, v) != v:
            v = rep[v]
        return v
    for p, q in [(s.node[k], s.node[k + 1]) for k in i] + list(known):
        a, b = sorted((top(int(p)), top(int(q))))
        if a != b:
            rep[b] = a
    return [(top(v), v) for v in rep]


def _stream(name, card, align):
    """a Stream, the cast times put right for the claws; cached in H2/streams"""
    if name in CLAWS or name in card:
        tag = "raw" if name in card and not align else "aligned"
        f = OUT / "streams" / f"{name}_{tag}.pkl"
        if not f.exists():
            I.register(*card, align=align)
            from capload import Cap
            old = H.CACHE / f"{name}.pkl"
            if name in card:
                H.load(name)                            # made by the adapter's own way when it is not there yet
            s = pickle.loads((old if name in card else OLD / f"{name}.pkl").read_bytes())
            capid, _, _, ak, cost = H.USER[name]
            c = Cap(capid)
            s.atk_old = s.atk
            a, s.npress = casts(c, [p for k in ak for p in c.pr.get(k, [])], cost)
            throws = sorted(d for d, _ in c.pr.get("c", []) if not any(a <= d <= b for a, b in DROP.get(name, ()))) if name in card else []       # the plain throw: no MP
            a += [t for i, t in enumerate(throws) if not i or t - throws[i - 1] >= CHAIN]
            s.nplain = len(a) - s.npress
            s.atk = np.array(sorted(a))
            s.loot = np.array(sorted(d for d, _ in c.pr.get("z", [])))
            s.attack_presses = np.array(sorted(d for k in ak for d, _ in c.pr.get(k, [])))
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(pickle.dumps(s, protocol=pickle.HIGHEST_PROTOCOL))
        return H.derive(pickle.loads(f.read_bytes()))
    if name in ANT:
        f = OUT / "streams" / f"{name}.pkl"
        if not f.exists():
            was, H.CACHE = H.CACHE, OUT / "streams"
            try:
                H.bot(name)
            finally:
                H.CACHE = was
        return H.derive(pickle.loads(f.read_bytes()))
    if name == "REFlate":
        s = pickle.loads((OUT / "streams" / "REF_aligned.pkl").read_bytes())
        for k in "LRUD":
            a = getattr(s, k)
            setattr(s, k, np.r_[a[1:], a[-1:]])         # the key comes one grid step earlier
        s.atk, s.keydown = s.atk - 0.05, s.keydown - 0.05
        return H.derive(s)
    return H.derive(pickle.loads((OLD / f"{name}.pkl").read_bytes()))


def one(a):
    name, card, align, win = a
    H.WIN_S = float(win)
    s = stream(name, card, align)
    E = events(s)
    W = F.windows(s, E)
    on_ground(s, W)
    lw = s.win[np.searchsorted(s.t, s.loot).clip(0, len(s.t) - 1)] if hasattr(s, "loot") and len(s.loot) else np.zeros(0, int)
    k = np.where((s.place == "s") & (s.rawnode > 0), np.arange(len(s.t)), 0)
    last = s.rawnode[np.maximum.accumulate(k)]             # the floor we stood on last (through the air and the holes)
    for i, w in enumerate(W):
        w["_loot"] = int((lw == i).sum())
        m = s.win == i
        w["_blind"] = float(np.isin(last[m], BLIND.get(name, ())).mean())
        w["_missing"] = float((s.place[m] == "?").mean())
    ev = {"_go": [[int(e[0]), 6.0 if np.isnan(e[1]) else round(float(e[1]), 2)] for e in E["go"]],
          "_react": [[int(e[0]), None if np.isnan(e[1]) else round(float(e[1]), 2), bool(e[2])] for e in E["react"]],
          "_kill_change": [round(float(e[1]), 3) for e in E["kill"]],
          "_kill_leave": [round(6.0 if np.isnan(e[2]) else float(e[2]), 2) for e in E["kill"]],
          "_jump_rise": [round(e[5]["rise"], 1) for e in E["jump"]],
          "atk": len(s.atk), "kills": len(s.kt)}
    return name, W, ev, F.capture(s, E) if win == 60 else None


def main():
    card = [a for a in sys.argv[1:] if not a.startswith("--")]
    align = "--raw" not in sys.argv
    tag = ("aligned" if align else "raw") + ("" if SEAMS else "_rawnodes") + ("_short" if SHORT else "")
    I.register(*card, align=align)
    names = list(CLAWS) + card + (["REFlate"] if align else []) + (
        ["SP", "SP2", "SPC"] + list(H.PLAY) + list(H.BOT) if align else [])
    for n in ANT if align else ():
        stream(n, card, align)
    for n in names[:len(CLAWS) + len(card)]:
        print(n, "joined nodes", stream(n, card, align).seams)       # the caches, one process
    for win in (60, 30, 15):
        rows, evs, caps = [], {}, {}
        with ProcessPoolExecutor(4) as ex:
            for n, W, ev, c in ex.map(one, [(n, card, align, win) for n in names]):
                rows += [dict(src=n, k=i, **w) for i, w in enumerate(W)]
                evs[n], caps[n] = ev, c
        (OUT / f"windows_{win}_{tag}.json").write_text(json.dumps({"features": F.FEATURES, "rows": rows}), encoding="utf-8")
        if win == 60:
            (OUT / f"events_{tag}.json").write_text(json.dumps(evs), encoding="utf-8")
            (OUT / f"capture_{tag}.json").write_text(json.dumps(caps, indent=1), encoding="utf-8")
        print(win, tag, {n: sum(r["src"] == n for r in rows) for n in names})


if __name__ == "__main__":
    main()
