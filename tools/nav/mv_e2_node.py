"""Movement plan, wave 2, measurement E2: (1) the moves that touch a half-blind node: how many, how much of each was unseen, against
the rest; (2) why a climb is slower than the facts: its seconds split; (3) the plain throws (`c`, no MP) that fall in moves / hops.

    python tools/nav/mv_e2_node.py K3 60 [M3 REF ...]        # first the capture and its node, then others for (2)
"""
import collections
import json
import sys

import numpy as np

import mv_e2_lib as Z

if __name__ == "__main__":
    s, node = sys.argv[1], int(sys.argv[2])
    E = Z.use([s] + sys.argv[3:])
    from amend_move_lib import q, qs
    d = json.loads((Z.OUT / f"rows_{s}.json").read_text(encoding="utf-8"))
    ok = [r for r in d["moves"] if not (r["group"].startswith("jump") and r["secs"] < (r["ideal"] or .3) - .03)]
    say = lambda nm, v: print(f"  {nm}: n {len(v)}, joined ground {sum(r['seam'] for r in v)}; {dict(collections.Counter(r['group2'] for r in v).most_common())}\n"  # noqa: E731
                              f"      hole in our place > 0.1 s {np.mean([r['ygap'] > .1 for r in v] or [0]):.2f}, > 0.3 s {np.mean([r['ygap'] > .3 for r in v] or [0]):.2f}; "
                              f"landing computed, not seen {np.mean([r['syn'] for r in v] or [0]):.2f}; hole s {qs(q([r['ygap'] for r in v], 2))}")
    say(f"start on {node}", [r for r in ok if r["src"] == node])
    say(f"end on {node}", [r for r in ok if r["dst"] == node])
    say("neither", [r for r in ok if node not in (r["src"], r["dst"])])
    for k in ("rope_up", "drop", "jump_off", "fall", "jump_across"):
        for nm, f in (("touching", lambda r: node in (r["src"], r["dst"])), ("rest", lambda r: node not in (r["src"], r["dst"]))):
            v = [r for r in ok if r["group2"] == k and r["rest"] < 2 and f(r)]
            print(f"    {k} {nm}: secs {qs(q([r['secs'] for r in v], 2))} | over the flight {qs(q([r['secs'] - r['ideal'] for r in v if r['ideal'] is not None], 2))}"
                  + (f" | px before the rope {qs(q([r['to_rope'] for r in v if 0 < r['to_rope'] < 140], 0))}" if k == "rope_up" else ""))
    print("  (3) plain throws", len(d["plain"]), "in moves", sum(any(r["t"] - .1 <= t <= r["t"] + r["secs"] for r in ok) for t in d["plain"]),
          "in hops", sum(any(h["t"] - .1 <= t <= h["t"] + .7 for h in d["hops"]) for t in d["plain"]))
    for c in [s] + sys.argv[3:]:
        u, dd = E.load(c), json.loads((Z.OUT / f"rows_{c}.json").read_text(encoding="utf-8"))
        rows = []
        for r in dd["moves"]:
            if r["group2"] != "rope_up" or not r.get("rope_s") or r["climb_px"] < 60 or r["rest"] >= 2:
                continue
            w = [(R["i0"], R["i1"]) for R in u.runs if R["k"] == "rope" and r["a"] < R["i0"] <= r["b"]]
            i0, i1 = w[-1]
            up = u.d.heldarr["up"][i0:i1 + 1]
            y = u.y[i0:i1 + 1]
            step = np.r_[0, np.abs(np.diff(y))]
            still = np.array([y[max(0, i - 3)] - y[min(len(y) - 1, i + 3)] < 2 for i in range(len(y))])
            rows.append(dict(px=r["climb_px"], extra=r["rope_s"] - r["climb_px"] / r["climb_v"], wait=r["grab_wait"] or 0, still=still.sum() / 60,
                             noup=(~up).sum() / 60, late=float(up[0] == 0)))
        print(f"  (2) {c} climbs of 60 px or more: n {len(rows)}, px {qs(q([x['px'] for x in rows], 0))}\n      seconds over px / the facts' climb {qs(q([x['extra'] for x in rows], 2))}"
              f" | first 4 px after {qs(q([x['wait'] for x in rows], 2))} | not moving {qs(q([x['still'] for x in rows], 2))} | up not down {qs(q([x['noup'] for x in rows], 2))}")
        print("      over 0.15 s extra:", np.mean([x["extra"] > .15 for x in rows]).round(2), "of them up let go", np.mean([x["noup"] > .05 for x in rows if x["extra"] > .15] or [0]).round(2))
