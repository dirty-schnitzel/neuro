"""THE CAREFUL RECORDING AGAINST K3, whole and by 5-minute blocks (a tail under 3 minutes goes with the last block).

    python tools/brain/cf_compare.py      -> careful/compare.json, prints; needs careful/hits.json's sources (cf_touch.py)

All rates are per PLAY minute or hour: a stretch of 2 s or more with no play key is a rest (mv_a_lib) and cut, on both captures.
touches = damage numbers + MISSes over us (cf_touch.py), PLAN-damage's touch. near-seconds = the time a live mob's body was within 60 px
(sideways, 110 px in height) of our feet. census = the mobs alive on the whole map (mob_census.py), in view = live tracks on the screen.
others = another player's tag in view (mv_i0_players.others). trips = the time between two floors (mv_a_lib's trip+ and trip-).
The interval of a difference: 90 %, the play cut into 60 s pieces, drawn 4,000 times on each side.
"""
import collections
import json

import cf_lib as L
import numpy as np

import cf_hits as CH
import mv_b2_lib as Z  # noqa: F401
import mv_b_alive as AL

GROUPS = {"shooting": ("shoot",), "trips": ("trip+", "trip-", "redo", "unmeant"), "approach": ("approach",), "run-up / pass": ("runup", "pass"),
          "search": ("search",), "still": ("wait0", "wait1"), "buff": ("buff",), "knock": ("knock",), "lost": ("lost",)}


def measure(s):
    h = CH.H(s)
    a, d, T = h.a, h.d, h.T
    dt = np.where(d.play, a.dt, 0.0)
    _, S, tot, _ = AL.census(L.mobs(s))
    st = T[np.arange(0, len(T), 30)][:len(S)]
    drunk = L.I.drunk(s)
    hpot = [t for (k, i), v in drunk.items() if i == 2010003 for t in v]
    mpot = [t for (k, i), v in drunk.items() if i != 2010003 for t in v]
    near = np.zeros(len(T), bool)
    for i in range(0, len(T), 3):
        near[i:i + 3] = any(m[5] in ("live", "hit", "tentative") and abs(m[2] - h.x[i]) - CH.HALF[m[1]] <= 60 and abs(m[3] - h.y[i]) < 110 for m in h.cp.mobs[i])
    ct = np.array([c["t"] for c in d.casts])
    tch = [e for e in h.touch if e["kind"] in ("hit", "miss")]
    ev = {"hits": [z["t"] for z in h.hits], "hits Ligator": [z["t"] for z in h.hits if z["kind"] == 29], "hits Jr. Necki": [z["t"] for z in h.hits if z["kind"] == 18],
          "HP lost": ([z["t"] for z in h.hits], [z["size"] for z in h.hits]), "touches": [e["t"] for e in tch], "HP potions": hpot, "MP potions": mpot,
          "kills": [k["t"] for k in d.kills], "kills Ligator": [k["t"] for k in d.kills if k["exp"] == 58], "kills Jr. Necki": [k["t"] for k in d.kills if k["exp"] == 39],
          "EXP": ([k["t"] for k in d.kills], [k["exp"] for k in d.kills]), "casts": ct, "casts dry": [c["t"] for c in d.casts if c["dry"]],
          "floor changes": [x["t0"] for x in a.X], "jumps": [j["t"] for j in d.jumps],
          "rope trips": [x["t0"] for x in a.X if x["ropes"]]}
    ev = {k: v if isinstance(v, tuple) else (list(v), [1] * len(v)) for k, v in ev.items()}

    def cut(t0, t1):
        m = (T >= t0) & (T < t1)
        play = float(dt[m].sum())
        r = {"play_s": play, "rest_s": float(np.where(~d.play, a.dt, 0)[m].sum())}
        for k, (t, w) in ev.items():
            t, w = np.asarray(t, float), np.asarray(w, float)
            r[k] = float(w[(t >= t0) & (t < t1)].sum())
        r["near_s"] = float(dt[m & near].sum())
        for g, c in GROUPS.items():
            r["t " + g] = float(dt[m & np.isin(a.cl, c)].sum())
        for f in (17, 50, 96, 47, 37, 43):
            r[f"floor {f}"] = float(dt[m & (a.floor == f)].sum())
        for k in ("place", "jump", "ground", "held", "move"):
            r["shot " + k] = sum(1 for c in d.casts if t0 <= c["t"] < t1 and c["kind"] == k)
        q = (st >= t0) & (st < t1)
        r["census_n"], r["census"], r["in_view"] = int(q.sum()), float(S[q].sum()), float(tot[q].sum())
        r["others_s"] = float(dt[m & (a.M["players"] > 0)].sum())
        r["moving_s"] = float(dt[m & (a.M["moving"] > 0)].sum())
        return r
    end = float(T[-1])
    n = max(1, int((end + 120) // 300))
    blocks = [cut(i * 300, end + 1 if i == n - 1 else i * 300 + 300) for i in range(n)]
    pieces = [cut(i, i + 60) for i in range(0, int(end), 60)]
    return dict(whole=cut(0, end + 1), blocks=blocks, pieces=pieces)


ROWS = [("play minutes", lambda r: r["play_s"] / 60), ("rest minutes", lambda r: r["rest_s"] / 60)]
for k in ("hits", "hits Ligator", "hits Jr. Necki", "touches", "HP lost", "HP potions", "MP potions"):
    ROWS.append((k + " / h", lambda r, k=k: r[k] / r["play_s"] * 3600))
ROWS += [("hits / kill", lambda r: r["hits"] / max(1, r["kills"])), ("touches / kill", lambda r: r["touches"] / max(1, r["kills"])),
         ("Ligator hits / Ligator kill", lambda r: r["hits Ligator"] / max(1, r["kills Ligator"])),
         ("Jr. Necki hits / Jr. Necki kill", lambda r: r["hits Jr. Necki"] / max(1, r["kills Jr. Necki"])),
         ("HP lost / kill", lambda r: r["HP lost"] / max(1, r["kills"])),
         ("near-seconds / min", lambda r: r["near_s"] / r["play_s"] * 60), ("hits / near-minute", lambda r: r["hits"] / max(1e-9, r["near_s"]) * 60)]
for k in ("kills", "kills Ligator", "kills Jr. Necki", "EXP", "casts", "floor changes", "rope trips", "jumps"):
    ROWS.append((k + " / min", lambda r, k=k: r[k] / r["play_s"] * 60))
ROWS += [("casts / kill", lambda r: r["casts"] / max(1, r["kills"])), ("dry casts share", lambda r: r["casts dry"] / max(1, r["casts"]))]
for g in GROUPS:
    ROWS.append(("time: " + g, lambda r, g=g: r["t " + g] / r["play_s"]))
for f in (17, 50, 96, 47, 37, 43):
    ROWS.append((f"on floor {f}", lambda r, f=f: r[f"floor {f}"] / r["play_s"]))
for k in ("place", "jump", "ground", "held", "move"):
    ROWS.append(("shot: " + k, lambda r, k=k: r["shot " + k] / max(1, r["casts"])))
ROWS += [("mobs on the map", lambda r: r["census"] / max(1, r["census_n"])), ("mobs in view", lambda r: r["in_view"] / max(1, r["census_n"])),
         ("another player in view", lambda r: r["others_s"] / r["play_s"]), ("a moving one", lambda r: r["moving_s"] / r["play_s"])]


def main():
    D = {s: measure(s) for s in ("K3", "CF")}
    rng = np.random.default_rng(5)
    keys = list(D["K3"]["whole"])
    M = {s: np.array([[p[k] for k in keys] for p in D[s]["pieces"]]) for s in D}
    draws = {s: [M[s][rng.integers(0, len(M[s]), len(M[s]))].sum(0) for _ in range(4000)] for s in D}
    out = {}
    f3 = lambda v: f"{v:.3f}" if abs(v) < 1.5 else f"{v:.1f}" if abs(v) < 100 else f"{v:.0f}"  # noqa: E731
    print(f"{'':32}{'K3':>8}{'CF':>8}   CF - K3 [90 %]            K3 blocks | CF blocks")
    for name, fn in ROWS:
        w = {s: fn(D[s]["whole"]) for s in D}
        b = {s: [fn(r) for r in D[s]["blocks"]] for s in D}
        df = [fn(dict(zip(keys, x))) - fn(dict(zip(keys, y))) for x, y in zip(draws["CF"], draws["K3"])]
        lo, hi = np.percentile(df, [5, 95])
        out[name] = dict(K3=w["K3"], CF=w["CF"], diff90=[float(lo), float(hi)], blocks=b)
        print(f"{name:32}{f3(w['K3']):>8}{f3(w['CF']):>8}   {f3(w['CF'] - w['K3']):>7} [{f3(lo)}, {f3(hi)}]   {' '.join(f3(v) for v in b['K3'])} | {' '.join(f3(v) for v in b['CF'])}")
    (L.CAREFUL / "compare.json").write_text(json.dumps(dict(rows=out, raw=D), indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
