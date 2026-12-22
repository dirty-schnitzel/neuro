"""PLAN-movement, measurement H, task 3, beside mv_h_players.py: (1) 5 s windows, the longest most tracks give: how
many, and what they tell between other players, the user and the bot; (2) what length the tracks have while WE stand
still (the user's rests on the reference): does a still camera make them long enough?

    python tools/brain/mv_h_players2.py     -> <H>/players2.json
"""
import json
import sys
import warnings
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv_h_lib as H  # noqa: E402
import mv_h_players as PL  # noqa: E402

warnings.simplefilter("ignore")
PL.WIN = 5.0
F5 = ("move_share", "turns_p", "lrl_p", "jumps", "air_share", "speed_cv", "still_p90")
caps = {p.name.replace("_t4b4.pkl", ""): p for p in sorted(PL.OLD.glob("*_t4b4.pkl"))}
caps |= {p.stem: p for p in sorted(PL.NEW.glob("*.pkl"))}
W, info = [], {}
for c, p in caps.items():
    r, by, end, dur = PL.tracks(p)
    info[c] = (r["map"], by)
    for i, v in by.items():
        t = np.array([a[0] for a in v])
        if t[-1] - t[0] < 5:
            continue
        W += [dict(cap=c, map=r["map"], track=i, **f) for f in PL.windows(PL.Pos(
            t, np.array([a[1] for a in v], float), np.array([a[2] for a in v], float), np.array([a[3] for a in v]),
            np.array([a[4] for a in v])))]
mv = lambda ws: [w for w in ws if w["move_share"] >= 0.2]  # noqa: E731
U = {n: PL.windows(PL.Pos(s.t, s.x, s.y, s.place, s.node)) for n in list(H.USER) + list(H.PLAY) + list(H.BOT)
     for s in [H.load(n)]}
fam = lambda *f: [w for n in H.BOT if H.BOT[n][1] in f for w in U[n]]  # noqa: E731
G = {"players": mv(W), "players L1": mv([w for w in W if w["map"] == 10003061]), "user REF": mv(U["REF"]),
     "user spear L1": mv([w for n in ("SP", "SP2", "PL1") for w in U[n]]), "bot v2 spear L1": mv(fam("v2spear")),
     "bot utility": mv(fam("utility"))}
out = {"n": {g: len(w) for g, w in G.items()}, "players_all_5s": len(W),
       "tracks": len({(w["cap"], w["track"]) for w in G["players"]}), "dist": {}, "auc": {}}
print("5 s windows:", len(W), "of players, moving", len(G["players"]), "from", out["tracks"], "tracks; moving time",
      round(len(G["players"]) * 5 / 60, 1), "min")
for g, ws in G.items():
    out["dist"][g] = {f: H.q([w[f] for w in ws], 2) for f in F5}
    print(f"{g:16s}", {f: (d.get("p10"), d.get("p50"), d.get("p90")) for f, d in out["dist"][g].items()}, len(ws))
for a, b in (("players L1", "user REF"), ("players L1", "user spear L1"), ("bot v2 spear L1", "players L1"),
             ("bot v2 spear L1", "user spear L1"), ("user spear L1", "user REF")):
    out["auc"][f"{a} | {b}"] = d = {f: round(H.auc([w[f] for w in G[a]], [w[f] for w in G[b]]), 2) for f in F5}
    print("AUC", a, "|", b, d)
# (2) while we stand still
s = H.load("REF")
by = info["20261210_103325_2_0"][1]
still = H.runs_of((np.abs(np.nan_to_num(s.v, nan=99)) < 5) & (np.abs(np.nan_to_num(s.vy, nan=99)) < 5))
still = [(s.t[a], s.t[b - 1]) for a, b in still if (b - a) * H.DT >= 20]
tot = sum(b - a for a, b in still)
seg, sec = [], 0.0
for v in by.values():
    t = np.array([a[0] for a in v])
    x = np.array([a[1] for a in v])
    for a, b in still:
        m = (t >= a) & (t <= b)
        if m.sum() > 5:
            seg.append((t[m][-1] - t[m][0], float(np.ptp(x[m]))))
L = np.array([a for a, _ in seg])
Mv = np.array([a for a, d in seg if d > 100])
out["our_still_time"] = dict(stretches=len(still), minutes=round(tot / 60, 1), pieces=len(L), life=H.q(L, 1),
                             track_min=round(float(L.sum()) / 60, 1), moving_life=H.q(Mv, 1),
                             moving_track_min=round(float(Mv.sum()) / 60, 1), per_minute=round(float(L.sum()) / max(tot, 1), 2))
print("\nwhile we stand still for 20 s or more:", out["our_still_time"])
(H.OUT / "players2.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
