"""WHAT IS DONE WITH A MOB CLOSE AND NO SHOT ON OFFER, the user beside the bot (clear_close.py read them; nothing here reads the game).

    python tools/brain/clear_close_table.py [--bot off] [--live N3,N1,N2,H3]

A MOMENT   the first look of the case (clear_close.py) between two casts, from 0.2 s before the body is free on, with no shot on offer on any look before it since then. One a pair of casts at most.
           Its START = the later of that look and the body's free moment. The bot live: its own log's options, the same rule.
THE MOB    the one the step on offer is from (of two the nearer), its body's gap from where the cast would find us.
WHAT CAME  between the start and the next star's beginning (its jump key, or its attack key from the ground), by the first line that fits:
  floor        we hung on a rope, or the next star is from a floor 60 px higher or lower
  punch        an attack key on the ground, the body free, that threw no star, with a mob's centre -11..87 px before us
  hop past / hop off / hop in    a flight without a cast: over or through the mob, away from it, toward it
  step, shot back / walk on      12 px or more away from the mob; the next star back to its side / the other way
  through / walk in              12 px or more toward it: past its centre / not
  at once      under 12 px, the next star within 0.35 s;   stood    ... later. Each by the star's side: at the mob's / the other
SECONDS    from the start to the next star's key; and to the next star that hit a mob (the user: by mv_s2_lib's kills and reactions; simulated: the world's own)
HITS       taken from the start to 2.5 s after it
95 %: the minutes drawn again"""
import argparse
import bisect
import glob
import pickle
import sys
from collections import Counter, defaultdict
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\clear\r4\close")
MAPS = {"10003111": "the Swamp", "10003061": "Line 1"}
LEAD, MOVED, SOON, AFTER = 0.2, 12.0, 0.35, 2.5
KINDS = ("floor", "punch", "hop past", "hop off", "hop in", "step, shot back", "walk on", "through", "walk in", "at once", "stood")


def filled(place) -> np.ndarray:
    p = np.array(list(place))
    for i in range(1, len(p)):
        if p[i] == "?":
            p[i] = p[i - 1]
    return p


def bridged(t, v) -> np.ndarray:
    v = np.asarray(v, float)
    ok = np.isfinite(v)
    return np.interp(t, np.asarray(t)[ok], v[ok])


def user(s: str) -> NS:
    d = pickle.loads((OUT / f"user_{s}.pkl").read_bytes())
    t = np.asarray(d["T"], float)
    h = NS(name=s, who="user", minutes=d["minutes"], t=t, x=bridged(t, d["x"]), y=bridged(t, d["y"]), place=filled(d["place"]), hits=np.array(sorted(d["hits"])), kills=len(d["kills"]),
           keys={k: sorted((a, 1e9 if b is None else b) for a, b in v) for k, v in d["keys"].items()}, buffs=[])
    h.casts = [dict(t=c["t"], sw=c["sw"], side=c["f"] or 1, held=c["kind"] == "held", target=c["tg"], hit=c["how"] in ("kill", "react"), s2=c["kind"]) for c in d["casts"]]
    h.rows, h.cases = d["looks"], {c["t"]: c for c in d["cases"]}
    h.clock = 0                                                 # (a look's time: the row's own `t`)
    return h


def sim(f) -> NS:
    d = pickle.loads(Path(f).read_bytes())
    t = np.array(d["T"])
    F = d["fields"]
    col = lambda k: [u[F.index(k)] for u in d["us"]]                                         # noqa: E731
    hit = {e[2] for e in d["events"] if e[0] == "hit"}
    to = {e[2]: e[3] for e in d["events"] if e[0] == "target"}
    h = NS(name=d["name"], who="sim", minutes=d["minutes"], t=t, x=np.array(col("x"), float), y=np.array(col("y"), float), place=np.array(col("place")), hits=np.array([e[1] for e in d["events"] if e[0] == "touch" and e[4]]),
           kills=sum(e[0] == "kill" for e in d["events"]), keys={k: sorted(v) for k, v in d["keys"].items()}, exp=d["figures"]["EXP an hour"])
    h.casts = [dict(t=e[1], sw=e[7], side=e[4], held=e[3], target=to.get(e[2]), hit=e[2] in hit) for e in d["events"] if e[0] == "cast"]
    h.punches = [e[1] for e in d["events"] if e[0] == "act" and e[2] == "punch"]
    h.rows, h.cases, h.clock = d["looks"], {c["now"]: c for c in d["cases"]}, 1
    return h


def live(n: str) -> NS:
    """A live hunt of the bot: its log's options, the picture's places."""
    import clear_gaps_brain as B
    import clear_gaps_lib as G
    g, R = G.live(n), [r for r in B.ticks(n) if r["t"] is not None]
    h = NS(name=n, who="live", minutes=float(np.asarray(g.old.play).mean() * (g.t[-1] - g.t[0]) / 60), t=g.t, x=bridged(g.t, g.x), y=bridged(g.t, g.y), place=filled(np.where(np.isin(g.place, ("s", "a", "r")), g.place, "?")), hits=np.sort(np.asarray(g.hits)),
           kills=int(sum(bool(g.old.play[min(len(g.t) - 1, np.searchsorted(g.t, k))]) for k in g.kills)), keys=g.keys, clock=0, rows=[], cases={})
    h.casts = [dict(t=c["t"], sw=c["sw"], side=c["side"], held=c["held"], target=c["target"], hit=None) for c in g.casts]
    for r in R:
        do = [o["name"].split(" ")[0] for o in r["options"]]
        what = "" if not do else "s" if any("shot" in o["name"] or o["name"].startswith("hold") for o in r["options"]) else "c" if "step" in do or "cross" in do else "o"
        # (its clock is the keys', the row's time the picture's: `L` older)
        h.rows.append((r["t"], r["t"], None, None, r["x_cast"], None, r["free_at"] - (r["L"] or 0.0) if r["free_at"] is not None else -1e9, what, []))
        if what == "c":
            i = G.at(g, r["t"])
            mobs = {m[0]: m for m in g.z.mobs[i]}
            x = r["x_cast"] if r["x_cast"] is not None else g.x[i]
            h.cases[r["t"]] = {"x_cast": x, "other": sorted(set(do) - {"step", "cross"}), "steps": [{"do": o["name"].split(" ")[0], "side": o["side"], "target": o["target"]} for o in r["options"] if o["name"].split(" ")[0] in ("step", "cross")], "due": r["due"],
                               "mobs": [{"id": k, "kind": m[1], "dx": m[2] - x, "dy": m[3] - g.y[i], "half": G.HALF.get(m[1], 25.0), "why": {}, "level": abs(m[3] - g.y[i]) < 60, "live": m[5] in G.P.LIVE, "left": None} for k, m in mobs.items()]}
    return h


def kinds(h) -> None:
    import clear_gaps_lib as G
    G._kinds(h)


def moments(h) -> list:
    """The hunt's moments (the module's text)."""
    kinds(h)
    at = lambda t: min(len(h.t) - 1, int(np.searchsorted(h.t, t)))                            # noqa: E731
    C, out = h.casts, []
    ct = [c["t"] for c in C]
    T = [r[h.clock] for r in h.rows]
    for k in range(len(C) - 1):
        a, b = bisect.bisect_right(T, ct[k] + 0.03), bisect.bisect_left(T, ct[k + 1])
        first, before = None, False
        for i in range(a, b):
            r = h.rows[i]
            if T[i] < r[6] - LEAD - 1e-6:
                continue
            if r[7] == "c":
                first = i
                break
            before |= r[7] == "s"
        if first is None:
            continue
        t0, free, case = T[first], h.rows[first][6], h.cases[T[first]]
        M = {m["id"]: m for m in case["mobs"]}
        near = sorted((abs(M[s["target"]]["dx"]) - M[s["target"]]["half"], s["target"]) for s in case["steps"] if s["target"] in M)
        if not near:
            continue
        m = M[near[0][1]]
        u, q, p = max(t0, free), C[k + 1], C[k]
        if u >= q["t"]:
            u = min(u, q["t"])
        begin = max(u, q["jump"] if q["jump"] is not None and q["jump"] < q["t"] else q["t"])
        i, j = at(u), at(begin)
        side = 1 if m["dx"] >= 0 else -1
        off = -(h.x[j] - h.x[i]) * side
        mx = case["x_cast"] + m["dx"]
        past = (h.x[j] - mx) * side > 0
        jumps = [x for x, _ in h.keys.get("jump", []) if u - 0.1 < x < begin - 0.15]
        flew = (h.place[at(u + 0.05):max(at(u + 0.05), at(begin - 0.03))] == "a").sum() / 30 * (1 if h.who == "sim" else 0.5) > 0.1 and bool(jumps)
        if h.who == "sim":
            punch = any(u - 0.05 <= x < q["t"] for x in h.punches)
        else:
            punch = any(u - 0.03 <= x < q["t"] - 0.4 and h.place[at(x)] == "s" and any(-11 <= (case["x_cast"] + w["dx"] - h.x[at(x)]) * (1 if m["dx"] >= 0 else -1) <= 87 for w in case["mobs"] if w["level"]) for x, _ in h.keys.get("attack", []) + h.keys.get("plain", []))
        ground = lambda n: h.y[n]                                                             # noqa: E731
        if (h.place[i:j + 1] == "r").any() or abs(ground(j) - ground(i)) > 60 and h.place[j] == "s":
            what = "floor"
        elif punch:
            what = "punch"
        elif flew:
            what = "hop past" if past else "hop off" if off >= 0 else "hop in"
        elif off >= MOVED:
            what = "step, shot back" if q["side"] == side else "walk on"
        elif off <= -MOVED:
            what = "through" if past else "walk in"
        else:
            what = "at once" if q["t"] - u <= SOON else "stood"
        land = at(q["t"] + 0.12)                                # where the next star's flight comes down
        while land < len(h.t) - 1 and h.place[land] == "a" and h.t[land] < q["t"] + 1.2:
            land += 1
        good = next((c["t"] for c in C[k + 1:] if c["hit"]), None) if q["hit"] is not None else None
        # how we came to be here: a second before the free moment, or the cast before
        w = at(max(u - 1.0, p["jump"] or p["t"], p["t"] - 0.1))
        wasx = mob_at(h, m["id"], h.t[w])
        us, it = (h.x[i] - h.x[w]) * side, None if wasx is None else -(mx - wasx) * side
        gap1 = None if wasx is None else abs(wasx - h.x[w]) - m["half"]
        cause = ("came to a floor" if (h.place[at(u - 1.5):i] == "r").any() or abs(h.y[at(u - 1.5)] - h.y[i]) > 60 and h.place[at(u - 1.5)] != "a" else "not seen a second before" if wasx is None else "close already" if gap1 <= 60 else
                 "our jump-shot's landing" if us >= it and p["jump"] is not None and p["kind"] in ("move", "back", "place") else "our walk" if us >= it else "the mob walked in")
        out.append(dict(h=h, k=k, t0=t0, u=u, gap=near[0][0], m=m, side=side, what=what, off=off, shots_before=before, only=not [x for x in case["other"] if x not in ("wait",)], case=case, wait=q["t"] - u, good=None if good is None else good - u, q=q, p=p,
                        at_mob=q["side"] == side, hit=bool(((h.hits > u - 0.02) & (h.hits <= u + AFTER)).any()), land=(h.x[land] - mx) * side, cause=cause, since=u - p["t"] - p["sw"], minute=(h.name, int(u // 60)), cross=any(s["do"] == "cross" for s in case["steps"])))
    return out


def mob_at(h, mid: int, t: float):
    """Where the look at t had the mob, or None."""
    if h.who == "live":
        import clear_gaps_lib as G
        z = h.z if hasattr(h, "z") else setattr(h, "z", G.live(h.name).z) or h.z
        return next((m[2] for m in z.mobs[min(len(z.T) - 1, int(np.searchsorted(z.T, t)))] if m[0] == mid), None)
    if not hasattr(h, "T"):
        h.T = [r[h.clock] for r in h.rows]
    i = min(len(h.T) - 1, bisect.bisect_left(h.T, t))
    return next((m[2] for n in (i, i - 1, i + 1) if 0 <= n < len(h.rows) for m in h.rows[n][8] if m[0] == mid), None)


# ---- the tables -------------------------------------------------------------------------------------------------------------
def draws(M, f, n=1000):
    by = defaultdict(list)
    for m in M:
        by[m["minute"]].append(m)
    K, rng = list(by), np.random.default_rng(1)
    v = np.array([f([m for k in rng.integers(0, len(K), len(K)) for m in by[K[k]]]) for _ in range(n)], float)
    return np.nanpercentile(v, (2.5, 97.5))


mean = lambda v: float(np.mean(v)) if len(v) else float("nan")                                # noqa: E731
CAP = 6.0


def told(name: str, M: list, minutes: float) -> None:
    if not M:
        return print(f"{name}: none")
    W, G = [min(m["wait"], CAP) for m in M], [min(m["good"], CAP) for m in M if m["good"] is not None]
    lo, hi = draws(M, lambda q: mean([min(m["wait"], CAP) for m in q]))
    a, b = draws(M, lambda q: 100 * mean([m["hit"] for m in q]))
    print(f"{name}: {len(M)} moments = {len(M) / minutes:.2f} a minute of {minutes:.0f}; to the next star {mean(W):.2f} s [{lo:.2f} {hi:.2f}], p50 {np.median(W):.2f}" + (f"; to the next that hits {mean(G):.2f}, p50 {np.median(G):.2f}" if G else "") + f"; hit within 2.5 s {100 * mean([m['hit'] for m in M]):.0f} % [{a:.0f} {b:.0f}]; "
          f"the gap to its body p10 50 90 {' '.join(f'{x:.0f}' for x in np.percentile([m['gap'] for m in M], (10, 50, 90)))}")
    n = Counter(m["what"] for m in M)
    for w in KINDS:
        v = [m for m in M if m["what"] == w]
        if v:
            s = Counter(f"{m['q']['kind']}{'' if m['at_mob'] else ' the other way'}" for m in v)
            g = [min(m["good"], CAP) for m in v if m["good"] is not None]
            print(f"    {w:16s}{n[w]:4d} = {100 * n[w] / len(M):4.1f} %   moved {np.median([abs(m['off']) for m in v]):4.0f} px, to the next star {mean([min(m['wait'], CAP) for m in v]):.2f} s (p50 {np.median([m['wait'] for m in v]):.2f})" + (f", to one that hits {mean(g):.2f}" if g else "") + f", hit {sum(m['hit'] for m in v):3d} = {100 * mean([m['hit'] for m in v]):3.0f} %;  the star: "
                  + ", ".join(f"{k} {c}" for k, c in s.most_common(5)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bot", default="off")
    ap.add_argument("--live", default="N3,N1,N2,H3,H7")
    a = ap.parse_args()
    H = {}
    for s in ("CFt", "K3t", "K4", "K1", "K2", "REF", "N5"):
        if (OUT / f"user_{s}.pkl").exists():
            H[s] = [user(s)]
    for m, w in MAPS.items():
        F = sorted(glob.glob(str(OUT / f"sim_{a.bot}_{m}_*.pkl")))
        if F:
            H[f"bot sim, {w}"] = [sim(f) for f in F]
    for n in a.live.split(",") if a.live else ():
        H[f"bot live, {n}"] = [live(n)]
    M = {k: [m for h in v for m in moments(h)] for k, v in H.items()}
    pickle.dump({k: [{x: y for x, y in m.items() if x != "h"} | {"name": m["h"].name} for m in v] for k, v in M.items()}, open(OUT / "moments.pkl", "wb"), 4)
    mins = {k: sum(h.minutes for h in v) for k, v in H.items()}
    groups = {"THE USER, the Swamp (CF, K3)": ("CFt", "K3t"), "THE USER, the others": ("K4", "K1", "K2", "REF", "N5"), **{k: (k,) for k in H if k.startswith("bot sim")}, "BOT LIVE, new claw (N3 N1 N2)": tuple(k for k in H if k[-2:] in ("N1", "N2", "N3")), "BOT LIVE, old claw (H3 H7)": ("bot live, H3", "bot live, H7")}
    first = lambda v: [m for m in v if not m["shots_before"]]                                 # noqa: E731
    print("A. EVERY MOMENT (no shot on offer since the body was free), then with nothing else on offer either")
    for g, ks in groups.items():
        v = first([m for k in ks for m in M.get(k, [])])
        t = sum(mins.get(k, 0) for k in ks)
        if t:
            told(g, v, t)
            told("  ... nothing but the step on offer", [m for m in v if m["only"]], t)
    print("\nB. EACH RECORDING")
    for k in H:
        v = first(M[k])
        print(f"  {k:22s} {len(v):4d} = {len(v) / mins[k]:.2f} a minute (and {len(M[k]) - len(v)} after a shot had been on offer); to the next star {mean([min(m['wait'], CAP) for m in v]):.2f} s, hit {100 * mean([m['hit'] for m in v]):.0f} %;  " + ", ".join(f"{w} {c}" for w, c in Counter(m["what"] for m in v).most_common(6)))
    print("\nB2. WITHOUT A CHANGE OF FLOOR")
    for g, ks in groups.items():
        v, t = [m for m in first([m for k in ks for m in M.get(k, [])]) if m["what"] != "floor"], sum(mins.get(k, 0) for k in ks)
        if t:
            W, X = lambda q: mean([min(m["wait"], CAP) for m in q]), lambda q: mean([min(m["good"], CAP) for m in q if m["good"] is not None])
            back = [m for m in v if m["what"] in ("step, shot back", "walk on")]
            print(f"  {g:34s}{len(v):4d} = {len(v) / t:.2f} a minute; to the next star {W(v):.2f} [{' '.join(f'{x:.2f}' for x in draws(v, W))}], to one that hits {X(v):.2f}" + (f" [{' '.join(f'{x:.2f}' for x in draws(v, X))}]" if X(v) == X(v) else "")
                  + f", hit {100 * mean([m['hit'] for m in v]):.0f} % [{' '.join(f'{x:.0f}' for x in draws(v, lambda q: 100 * mean([m['hit'] for m in q])))}]; of them walked off: {len(back)}, {W(back):.2f} s [{' '.join(f'{x:.2f}' for x in draws(back, W))}], {np.median([m['off'] for m in back]):.0f} px; the cast before had such a moment too: "
                  + f"{100 * mean([(m['minute'][0], m['k'] - 1) in {(x['minute'][0], x['k']) for x in v} for m in v]):.0f} %")
    print("\nC. BY THE GAP TO ITS BODY: moments a minute, seconds to the next star, hit %")
    for g, ks in groups.items():
        v, t = first([m for k in ks for m in M.get(k, [])]), sum(mins.get(k, 0) for k in ks)
        if t:
            print(f"  {g:34s}" + "   ".join(f"{a}-{b}: {len(q) / t:.2f} {mean([min(m['wait'], CAP) for m in q]):.2f}s {100 * mean([m['hit'] for m in q]):3.0f}%" for a, b in ((-99, 0), (0, 30), (30, 60), (60, 151)) for q in [[m for m in v if a <= m["gap"] < b]]))
    print("\nD. HOW WE CAME THERE, moments a minute")
    for g, ks in groups.items():
        v, t = first([m for k in ks for m in M.get(k, [])]), sum(mins.get(k, 0) for k in ks)
        if t:
            print(f"  {g:34s}" + ", ".join(f"{w} {c / t:.2f}" for w, c in Counter(m["cause"] for m in v).most_common()))
    print("\nE. WHY NO SHOT AT THE MOB (the user's recordings and the simulated bot)")
    for g, ks in groups.items():
        v = [m for m in first([m for k in ks for m in M.get(k, [])]) if m["m"]["why"]]
        if v:
            for shot in ("jump-shot in place", "moving jump-shot", "backward jump-shot", "ground shot"):
                print(f"  {g:34s}{shot:20s} " + ", ".join(f"{w} {100 * c / len(v):.0f} %" for w, c in Counter(m["m"]["why"].get((shot, m["side"]), "?") for m in v).most_common()))
    name = {"move": "moving jump-shot", "place": "jump-shot in place", "back": "backward jump-shot", "ground": "ground shot", "hold": "hold"}
    print("\nF. THE USER'S SHOT AT ONCE ('at once'): which, at whom, did it hit, where they came down from the mob, and why the brain did not have it")
    v = [m for k in ("CFt", "K3t", "K4", "K1", "K2", "REF", "N5") for m in first(M.get(k, [])) if m["what"] == "at once"]
    Q = defaultdict(list)
    for m in v:
        q = m["q"]
        t = next((w for w in m["case"]["mobs"] if w["id"] == q["target"]), None)
        r = "?" if t is None else t["why"].get((name.get(q["kind"], ""), q["side"]), "?")
        Q[q["kind"], "at the mob" if q["target"] == m["m"]["id"] else "another mob" if t is not None else "nobody known", r].append(m)
    for key, w in sorted(Q.items(), key=lambda z: -len(z[1])):
        print(f"   {len(w):3d}  {' | '.join(key):60s} hit {sum(bool(m['q']['hit']) for m in w):3d}; came down {np.median([m['land'] for m in w]):5.0f} px past its centre, touched {sum(m['hit'] for m in w)}")


if __name__ == "__main__":
    main()
