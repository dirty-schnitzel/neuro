"""What a kept replay of real card footage holds, against the same map's exact replay (PLAN-card-perception question 4).

    python tools/perc/card/replaystats.py DIR [DIR ...]       folders with rows_*.pkl"""
import json
import pickle
import sys
from collections import Counter
from pathlib import Path

import numpy as np

for d in map(Path, sys.argv[1:]):
    R = [r for p in sorted(d.glob("rows_*.pkl")) for r in pickle.loads(p.read_bytes())]
    m = json.loads((d / "meta.json").read_text(encoding="utf-8"))
    F = [r["facts"] for r in R]
    p = lambda v: " / ".join(f"{np.percentile(v, q):.3f}" for q in (1, 50, 99)) if len(v) else "-"            # noqa: E731
    ev = Counter((e.get("ev") or e.get("event") or e.get("type")) if isinstance(e, dict) else str(e[0]) for r in R for e in r.get("shadow_ev") or [])
    ids = {x["id"]: (x["mob"], x["born_how"]) for r in R for x in r.get("shadow") or []}
    seen = [x for r in R for x in r.get("shadow") or []]
    tag = [f["tag"] for f in F]
    jumps = [max(abs(a["me_map"][0] - b["me_map"][0]), abs(a["me_map"][1] - b["me_map"][1])) for a, b in zip(R, R[1:]) if a["me_map"] and b["me_map"]]
    print(f"== {d.parent.name}/{d.name}: map {m['map']}, {len(R)} looks over {R[-1]['t'] - R[0]['t']:.0f} s, no camera {m['no_cam']}")
    print(f"   camera share p1/50/99 {p([f['scene_share'] or 0 for f in F])}; explained {p([r['explained'] for r in R if r['explained'] is not None])}; world {np.median([r['world_px'] for r in R if r['world_px']]) / 956200:.3f}")
    print(f"   fit mobs a look {np.mean([len(f['fit'] or []) for f in F]):.2f}, SEEN share p1/50/99 {p([q['seen'] for f in F for q in f['fit'] or []] or [0])}, kinds {Counter(q['type'] for f in F for q in f['fit'] or []).most_common()}")
    print(f"   tracker: {len(ids)} ids, {dict(Counter(v[1] for v in ids.values()))}; records a look {len(seen) / len(R):.2f}, not seen {sum(x['src'] != 'acq' for x in seen) / max(1, len(seen)):.3f}; events {dict(ev)}")
    print(f"   our tag found {sum(t is not None for t in tag) / len(R):.4f}, score p1/50 {p([t[4] for t in tag if t])}; longest step px a look {max(jumps):.0f}, over 40 px: {sum(j > 40 for j in jumps)}")
    for k, nm in (("hp", "HP"), ("mp", "MP"), ("exp_points", "EXP")):
        v = [f[k] for f in F]
        back = sum(1 for a, b, c in zip(v, v[1:], v[2:]) if None not in (a, b, c) and a == c != b)
        print(f"   {nm} read {sum(x is not None for x in v) / len(v):.4f}, values {len(set(map(str, v)))}, one-look flickers {back}", end=";")
    print(f"\n   drops a look {np.mean([len(f['drops'] or []) for f in F]):.2f} {Counter((q['item'], q['kind']) for f in F for q in f['drops'] or []).most_common(6)}; meters {sum(len(f['meters'] or []) for f in F)} "
          f"with a fill {sum(x[2] is not None for f in F for x in f['meters'] or [])}; lie {sum(bool(f['lie'] and f['lie'][0]) for f in F)}; slots unread {Counter(k for f in F for k, v in (f['slots'] or {}).items() if v is None).most_common(4)}")
