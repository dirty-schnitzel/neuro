"""Rest brief, part S, question 6: OTHER PLAYERS during the user's rests of 10 s or more (tracks: mv_i0_players.others).

    python tools/brain/rest_s_players.py     -> rest/s/players.json + a print

near = the smallest distance (the larger of sideways and up / down, px) of a player's track (1 s or longer) to where we rested; an ARRIVAL = a track
that comes within 100 px: how long before the rest's end, and any key of ours 0-3 s after it. rope = a track read on our own rope.
"""
import collections
import warnings

from rest_s_lib import OUT, json, load, np

warnings.simplefilter("ignore")
out = []
tot = collections.Counter()
for s in ("REF", "K1", "K2", "K3", "K4", "N5"):
    d = load(s)
    T = d["T"]
    for a, b, u in d["rests"]:
        if b - a < 10:
            continue
        i, j = np.searchsorted(T, a), np.searchsorted(T, b)
        ok = np.isfinite(d["x"][i:j])
        if not ok.any():
            print(s, round(a, 1), round(b - a, 1), "our place never known")
            continue
        x, y = np.median(d["x"][i:j][ok]), np.median(d["y"][i:j][ok])
        n, pl = collections.Counter(d["nd"][i:j].tolist()).most_common(1)[0][0], collections.Counter(d["pl"][i:j].tolist()).most_common(1)[0][0]
        near, rope, arr = [], [], []
        for pid, v in d["players"].items():
            w = [z for z in v if a <= z[0] <= b and np.isfinite(z[1])]
            if not w:
                continue
            D = np.array([max(abs(z[1] - x), abs(z[2] - y)) for z in w])
            k = int(D.argmin())
            near.append((round(float(D[k])), round(float(w[k][1] - x)), round(float(w[k][2] - y)), round(float(w[k][0]), 1)))
            on = [z[0] for z in w if n < 0 and z[4] == n and str(z[3]) == "r"]
            if len(on) >= 5:
                rope.append((round(on[0], 1), round(on[-1] - on[0], 1)))
            if D[k] <= 100:
                t = float(w[int(np.flatnonzero(D <= 100)[0])][0])
                keys = sorted((round(q[0] - t, 2), k2) for k2, z in d["pr"].items() for q in z if 0 <= q[0] - t <= 3)
                arr.append(dict(t=round(t, 1), left=round(float(b - t), 1), keys=keys[:4], stays=round(float((D <= 100).sum() / 60), 1)))
        near.sort()
        out.append(dict(s=s, a=float(a), len=float(b - a), place=int(pl), node=int(n), players=len(near), nearest=near[:3], same_rope=rope, arrivals=arr))
        tot.update(rests=1, secs=b - a, rope_rests=n < 0, with_player=bool(near), within100=bool(arr), same_rope=bool(rope), arrivals=len(arr), left_in_3s=sum(z["left"] <= 3 for z in arr))
        print(f"{s} {a:.1f} {b - a:.1f} s {'rope' if n < 0 else 'floor'} {n}: players {len(near)}, nearest {near[:2]}", "ON OUR ROPE" if rope else "", rope[:4], "arrivals", arr[:5])
print(dict(tot))
z = [r["nearest"][0][0] for r in out if r["nearest"]]
print("nearest px, a rest: min p10 p50 p90 max", np.percentile(z, [0, 10, 50, 90, 100]))
(OUT / "players.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
