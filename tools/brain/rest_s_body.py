"""Rest brief, part S: HOW TALL AND WIDE OUR BODY IS FOR A TOUCH, from the hits. No video.

    python tools/brain/rest_s_body.py     -> rest/s/body.json + a print

tall   the climbs that ended in a hit by a walker on the platform above which had stood within its half width of our x from our feet
       90 px under its feet on: our head met it, so the depth of our feet under its feet at the touch = our height. Touch = the
       HUD's fall - the lag of the thrown hits (p10 / p50 / p90): the depth is given for the three.
wide   every thrown hit's onset: the mob nearest to touching; |its x - ours| - its half width (negative = overlap).
"""
from rest_s_lib import NAMES, OUT, json, load, np
from rest_s_mobs import info
from rest_s_ropes import LIVE

R = json.loads((OUT / "ropes_hits.json").read_text(encoding="utf-8"))
lag = json.loads((OUT / "ropes.json").read_text(encoding="utf-8"))["lag"]
A, G = [], []
for s in NAMES:
    if s == "SP":
        continue
    d = load(s)
    T = d["T"]
    for r in R:
        if r["s"] != s or not r["rope_hit"] or r["hang"] or r.get("side") != "above":
            continue
        i = r["frame"]
        for m in d["mobs"][i]:
            hw = info(m[1])["walk_box"][0]
            if m[5] not in LIVE or info(m[1])["fly"] or abs(m[2] - d["x"][i]) > hw or not 5 < d["y"][i] - m[3] < 95:
                continue
            j = i                                                      # back while it stays over our x
            while j > 0:
                q = next((z for z in d["mobs"][j - 1] if z[0] == m[0]), None)
                if q is None or not np.isfinite(d["x"][j - 1]) or abs(q[2] - d["x"][j - 1]) > hw or d["y"][j - 1] - q[3] > 92:
                    break
                j -= 1
            q = next(z for z in d["mobs"][j] if z[0] == m[0])
            if d["y"][j] - q[3] >= 85:
                A.append(dict(s=s, t=r["t"], kind=info(m[1])["name"], depth=[float(d["y"][np.searchsorted(T, r["t"] - v)] - m[3]) for v in (lag[1], lag[2], lag[3])]))
                break
    for h in d["hits"]:
        if h["onset"] is None:
            continue
        best = None
        for i in range(np.searchsorted(T, h["onset"] - 0.1), np.searchsorted(T, h["onset"] + 0.02)):
            for m in d["mobs"][i]:
                if m[5] in LIVE and np.isfinite(d["x"][i]):
                    b = info(m[1])["walk_box"]
                    gx, gy = abs(m[2] - d["x"][i]) - b[0], max((d["y"][i] - 50) - (m[3] - b[2]), (m[3] - b[1]) - d["y"][i])
                    k = max(gx, 0) + max(gy, 0)
                    if best is None or k < best[0]:
                        best = (k, gx, gy)
        if best:
            G.append(best)
D = np.array([a["depth"] for a in A])
print("lag", np.round(lag, 2), "climbs", len(A))
for j, n in enumerate(("touch = fall - p10", "- p50", "- p90")):
    print(n, "depth min p10 p50 p90 max", np.round(np.percentile(D[:, j], [0, 10, 50, 90, 100])), "mean", round(D[:, j].mean(), 1), "se", round(D[:, j].std() / len(D) ** .5, 1))
g = np.array(G)
print("thrown hits", len(g), "sideways gap p10 50 75 90 95 max", np.round(np.percentile(g[:, 1], [10, 50, 75, 90, 95, 100])), "outside", int((g[:, 1] > 0).sum()),
      "| up/down gap p50 90 95 max", np.round(np.percentile(g[:, 2], [50, 90, 95, 100])))
(OUT / "body.json").write_text(json.dumps(dict(climbs=A, wide=G), default=float), encoding="utf-8")
