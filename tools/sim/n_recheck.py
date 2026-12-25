"""Letter n: the critical numbers of a numbers_<S>.jsonl made before n_read.py's "most seen" rule are read once more at their 2nd
look; a changed value is written back into its sightings.    python tools/sim/n_recheck.py JJ2 M1 ..."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
from n_read import *
import n_assign as NA
for s in sys.argv[1:]:
    c = Cap(s); R = Reader(SMALL[s], bool(c.card)); tr = [z for z in NA.tracks(s, False) if z["c"]]; fix, lost = [], 0
    for z in tr:
        i = z["i0"] + (2 if z["n"] > 1 else 0); f = c.fr.read(c.clip.run, c.name[i]); sx = c.cam[z["i0"]] - c.cam[i]
        q = [r for r in R.read(f) if r[1] and abs(r[2] - z["X"] - sx[0]) < 14 and abs(r[3] - z["Y"] - sx[1]) < 14]
        if not q: lost += 1; print(s, "not read again", z["v"], z["t0"], z["n"]); continue
        if q[0][0] != z["v"]: fix.append((z, q[0][0])); print(s, z["t0"], z["v"], "->", q[0][0])
    p = OUT / f"numbers_{s}.jsonl"; L = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines()]
    for r in L:
        for z, v in fix:
            if r["v"] == z["v"] and r["c"] and z["i0"] <= r["i"] <= z["i1"]: r["v"] = v; break
    p.write_text("\n".join(json.dumps(r) for r in L) + "\n", encoding="utf-8"); print(s, "critical tracks", len(tr), "changed", len(fix), "not read again", lost, flush=True)
