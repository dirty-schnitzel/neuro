"""Letter n: n/stars.csv, one row a star given to a cast, all captures (from stars_<S>.json).   python tools/sim/n_csv.py REF JJ2 ...
`clean` = in the damage tables (n_table.py: the pair on the lag line, over a sure target, a value this character can do); `miss`
is 0 everywhere: none was ever drawn; `cast_killed` = the cast took the kill; `killed` = the star whose number brought the mob's
running sum to its maxHP (blank where the mob's numbers are not all ours to add up: another mob within 70 px, a number hidden)."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
from n_lib import OUT, np, json
import collections, csv
with open(OUT / "stars.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow("capture cast cast_t star lag_s dist_px kind number critical miss cast_killed killed clean mob t0 looks rms".split()); n = 0
    for s in sys.argv[1:]:
        D = json.loads((OUT / f"stars_{s}.json").read_text(encoding="utf-8")); fit = D["fit"]; hp = {v["name"]: v["maxHP"] for v in D["KD"].values()}
        M, kill = collections.defaultdict(list), {}
        for r in D["rows"]:
            if r["mob"] is not None: M[r["mob"]].append(r)
        for q in M.values():
            q.sort(key=lambda r: r["t0"]); run = 0
            if not all(r["alone"] and (r["both"] or r["cast"] is None) and r["name"] == q[0]["name"] for r in q) or q[0]["name"] not in hp: continue
            tot = sum(r["v"] for r in q)
            for r in q:
                kill[id(r)] = int(run < hp[r["name"]] <= run + r["v"]) if tot >= hp[r["name"]] else ""; run += r["v"]
        ok = [r for r in D["rows"] if r["cast"] is not None and r["how"] in ("kill", "react") and abs(r["lag"] - fit["a"] - fit["b"] * max(r["dist"], 0) - .115 * (r["star"] == 2)) <= .12]
        med = {k: np.median([r["v"] for r in ok if r["name"] == k and not r["crit"]] or [np.nan]) for k in {r["name"] for r in ok}}; ids = {id(r) for r in ok}
        for r in D["rows"]:
            if r["cast"] is None: continue
            clean = id(r) in ids and .65 * med[r["name"]] <= r["v"] <= (1.85 if r["crit"] else 1.45) * med[r["name"]]; n += 1
            w.writerow([s, r["cast"], r["key"], r["star"], r["lag"], r["dist"], r["name"], r["v"], r["crit"], 0, int(r["castkill"]), kill.get(id(r), ""), int(clean), r["mob"], round(r["t0"], 3), r["looks"], r["e"]])
print(n, "rows")
