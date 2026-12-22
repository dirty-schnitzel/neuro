"""Movement plan, measurement F2: the tables of mv_f2_graph.py's results, one column a capture.

    python tools/nav/mv_f2_tables.py REF K1 K2 [M1 M2 M3 ...]      # prints, and -> F2/tables_<captures>.json

M1-M3 and other host captures have their own key -> picture delay (mv_i0's measure: REF 82 ms, M1 39, M2 33): a move
that starts with a key then reads shorter by the difference. `|err| on REF's delay` takes that out where it is known.
"""
import collections
import json
import sys

import numpy as np

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from pathlib import Path  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\F2")
LAG = {"M1": 0.039 - 0.082, "M2": 0.033 - 0.082}              # added to nothing here: the user's seconds are too short by it
KEYED = ("jump_up", "jump_across", "jump_off", "drop", "rope_up")
caps = sys.argv[1:]
D = {c: json.loads((OUT / f"{c}.json").read_text(encoding="utf-8")) for c in caps}
res = {}


def q(v, k=2):
    v = np.array([z for z in v if z is not None], float)
    if not len(v):
        return "-"
    return f"n{len(v)} " + "/".join(f"{x:.{k}f}" for x in (v.min(), *np.percentile(v, (10, 50, 90)), v.max()))


def table(title, names, f):
    print("\n== " + title)
    res[title] = {}
    for n in names:
        r = {c: f(c, n) for c in caps}
        if any(v not in (None, "-", 0, "0") for v in r.values()):
            res[title][str(n)] = r
            print(f"  {str(n):44s} | " + " | ".join(str(r[c]) for c in caps))


print("columns:", caps, "| spreads are n min/p10/p50/p90/max")
table("the capture", ["name", "minutes", "facts", "leaps"], lambda c, n: D[c][n] if n != "minutes" else round(D[c][n], 1))
S = lambda c: D[c]["links"]["stats"]  # noqa: E731
table("1. steps by level", ["steps", "linked", "no link", "other kind", "other side", "outside its take-off", "skipped, same node",
                            "skipped, our place lost"], lambda c, n: f"{S(c).get(n, 0)} ({S(c).get(n, 0) / S(c)['steps']:.3f})")
kinds = ("walk", "drop", "jump", "fall", "grab", "descend", "exit", "let_go", "leap")
table("1. linked share by kind", kinds, lambda c, n: (lambda b: b and f"{b.get('linked', 0)} of {sum(b.values())}")(D[c]["links"]["by_kind"].get(n)))
cl = ("far jump off", "fall across", "rope beyond reach", "rope out of air", "rope above/below", "leap", "other")
table("1. not linked, by class (n, share of steps)", cl, lambda c, n: f"{D[c]['links']['classes'].get(n, 0)} ({D[c]['links']['classes'].get(n, 0) / S(c)['steps']:.3f})")
table("1. linked, without the steps that are no real move", ["share"], lambda c, n: (lambda z: f"{z['linked']} of {z['steps']} = {z['linked'] / z['steps']:.3f}")(D[c]["links"]["clean"]))
table("1. not linked and no real move", ["unseen landing wrong", "rope's foot", "too short", "blind floor"], lambda c, n: D[c]["links"]["art"].get(n, 0))
table("1. not linked and real, by class", cl, lambda c, n: f"{D[c]['links']['real'].get(n, 0)} ({D[c]['links']['real'].get(n, 0) / D[c]['links']['clean']['steps']:.3f})")
table("1. 'other' by kind / level", sorted({(m["kind"], m["level"]) for c in caps for m in D[c]["links"]["missing"] if m["cls"] == "other"}),
      lambda c, n: sum((m["kind"], m["level"]) == n for m in D[c]["links"]["missing"] if m["cls"] == "other"))
table("1. sizes", ["far jump off: px down", "far jump off: px across", "fall across: px across", "rope beyond reach: px to the rope",
                   "other, outside its take-off: px outside"],
      lambda c, n: q([m["dy"] if "down" in n else m["dx"] if "across" in n.split(":")[1] else m["to_rope"] if "rope" in n else m["off"]
                      for m in D[c]["links"]["missing"] if m["cls"] == n.split(":")[0].split(",")[0] and ("outside" not in n or m["level"].startswith("outside"))], 0))
print("\n== 1. the missing steps, link by link (class, kind, from > to): n on each capture")
cnt = {c: collections.Counter((m["cls"], m["kind"], m["src"], m["dst"]) for m in D[c]["links"]["missing"] if not m["art"]) for c in caps}
res["missing links"] = {}
for m in sorted({D[c]["map"] for c in caps}):
    cs = [c for c in caps if D[c]["map"] == m]
    al = sum((cnt[c] for c in cs), collections.Counter())
    print(f"  {D[cs[0]]['name']}: columns {cs}")
    for k, _ in sorted(al.items(), key=lambda z: (z[0][0], -z[1])):
        ex = [z for c in cs for z in D[c]["links"]["missing"] if not z["art"] and (z["cls"], z["kind"], z["src"], z["dst"]) == k]
        res["missing links"][f"{m} {k}"] = [cnt[c][k] for c in cs]
        print(f"    {k[0]:18s} {k[1]:7s} {k[2]:>5}>{k[3]:<5} {[cnt[c][k] for c in cs]}  {ex[0]['level']}; has {ex[0]['has']}; dy {np.median([z['dy'] for z in ex]):.0f} "
              f"dx {np.median([z['dx'] for z in ex]):.0f} rope {ex[0]['to_rope']} off {ex[0]['off'] and round(ex[0]['off'])} facts graph {sum(z['facts_graph'] for z in ex)} t {[z['t'] for z in ex[:3]]}")
    if len(cs) > 1:
        a = set(cnt[cs[0]])
        for c in cs[1:]:
            b = cnt[c]
            print(f"    -> {c}: {sum(v for k, v in b.items() if k in a)} of {sum(b.values())} missing steps are on links missing on {cs[0]} too "
                  f"({sum(k in a for k in b)} of {len(b)} links)")
for fr in ("frequented", "visited"):
    table(f"2. links between {fr} nodes: used / never / of them impossible by the facts", kinds,
          lambda c, n: (lambda z: z and f"{z.get('used', 0)} / {z.get('never', 0)} / {z.get('never, and no take-off lands there by the facts', 0)}")(D[c]["unused"]["counts"][fr].get(n)))
G_ = ("ALL", "rope_up", "drop", "jump_up", "jump_across", "jump_off", "fall", "walk", "rope_up_off", "rope_down", "rope_pass", "jump_nokey", "knock")


def sec(c, n, k):
    v = [(z[k], z["user"]) for z in D[c]["seconds"] if z[k] is not None and n in ("ALL", z["group"])]
    if len(v) < 1:
        return None
    a = np.array(v)
    return f"n{len(v)} {np.median(a[:, 0]):.2f} / {np.median(a[:, 1]):.2f} r {a[:, 0].sum() / max(1e-9, a[:, 1].sum()):.2f}"


table("3. the graph's seconds / the user's, p50, and r = the summed ratio (config's values)", G_, lambda c, n: sec(c, n, "today"))
table("3. the same, the graph on the character's facts", G_, lambda c, n: sec(c, n, "facts"))


def pr(c, n, f):
    v = [r for r in D[c]["price"] if r["price"] is not None and n in ("ALL", r["group"])]
    return f(v) if v else None


P_ = ("ALL", "rope_up", "drop", "jump_up", "jump_across", "jump_off", "fall")
table("3. the new price: summed ratio price / user", P_, lambda c, n: pr(c, n, lambda v: f"{sum(r['price'] for r in v) / sum(r['secs'] for r in v):.3f}"))
table("3. moves the new price covers", ["n", "seconds"], lambda c, n: (lambda v: f"{sum((1 if n == 'n' else r['secs']) for r in v if r['price'] is not None) / sum((1 if n == 'n' else r['secs']) for r in v):.3f}")(D[c]["price"]))
table("4. price - user, s", P_, lambda c, n: pr(c, n, lambda v: q([r["err"] for r in v])))
table("4. |error| p50 / p90 (n), share over 0.1 s", P_, lambda c, n: pr(c, n, lambda v: (lambda e: f"{np.median(e):.3f} / {np.percentile(e, 90):.3f} ({len(e)}) {np.mean(e > .1):.2f}")(np.abs([r["err"] for r in v]))))
table("4. |error| p50 / p90 (n), share over 0.1 s: the real moves, from the tap that made them", P_, lambda c, n: pr(c, n, lambda v: (lambda e: f"{np.median(e):.3f} / {np.percentile(e, 90):.3f} ({len(e)}) {np.mean(e > .1):.2f}")(np.abs([r["err2"] for r in v if not r["art"]]))))
table("4. a rope up: price - user by how it was caught", ["within 10 px of the top of the jump (rise >= 68)", "lower (rise < 68)"],
      lambda c, n: (lambda v: q([r["err"] for r in v]))([r for r in D[c]["price"] if r["price"] is not None and r["group"] == "rope_up" and (r["grab_rise"] >= 68) == n.startswith("within")]))
table("4. the same, Haste running", P_, lambda c, n: pr(c, n, lambda v: (lambda e: len(e) and f"{np.median(e):.3f} / {np.percentile(e, 90):.3f} ({len(e)})")(np.abs([r["err"] for r in v if r["haste"]]))))
table("4. the same, no Haste", P_, lambda c, n: pr(c, n, lambda v: (lambda e: len(e) and f"{np.median(e):.3f} / {np.percentile(e, 90):.3f} ({len(e)})")(np.abs([r["err"] for r in v if not r["haste"]]))))
if any(c in LAG for c in caps):
    table("4. |error| p50 / p90 on REF's key delay (M1, M2 corrected)", P_[1:], lambda c, n: pr(c, n, lambda v: (lambda e: f"{np.median(e):.3f} / {np.percentile(e, 90):.3f} ({len(e)})")(np.abs([r["err"] + (LAG.get(c, 0) if n in KEYED else 0) for r in v]))))
whys = collections.Counter((r["group"], r["why"]) for c in caps for r in D[c]["price"] if r.get("why"))
table("4. moves off by > 0.1 s: the first cause (n too dear, n too cheap)", sorted(whys),
      lambda c, n: (lambda v: f"{sum(r['err'] > 0 for r in v)}, {sum(r['err'] < 0 for r in v)}" if v else 0)([r for r in D[c]["price"] if r.get("why") == n[1] and r["group"] == n[0]]))
R = lambda c: [r for r in D[c]["price"] if r["price"] is not None and r["group"] == "rope_up"]  # noqa: E731
table("4. a rope up, its parts", ["to_grab", "grab_rise", "grab_wait", "leave_s", "climb_px"], lambda c, n: q([r.get(n) for r in R(c)], 0 if n in ("grab_rise", "climb_px") else 2))
table("4. a jump / drop: key to air", ["drop", "jump_up", "jump_across", "jump_off"], lambda c, n: q([r["key_to_air"] for r in D[c]["price"] if r["group"] == n], 3))


def land(c, n):
    v = [z for z in D[c]["landings"] if z["kind"] == n[0] and (n[0] != "jump" or z["d"]) and (n[1] == "all" or not z["syn"])]
    return v and f"n{len(v)} graph {np.mean([z['graph'] == z['dst'] for z in v]):.3f} flight {np.mean([z['arc'] == z['dst'] for z in v]):.3f}"


table("5. the floor landed on is the graph's / a real flight's", [(k, s) for k in ("drop", "fall", "jump") for s in ("all", "seen")], land)
table("5. the same, real moves only", ["drop", "fall", "jump"], lambda c, n: (lambda v: v and f"n{len(v)} graph {np.mean([z['graph'] == z['dst'] for z in v]):.3f} flight {np.mean([z['arc'] == z['dst'] for z in v]):.3f}" + (f" graph with its search run to the end {np.mean([z['more'] == z['dst'] for z in v]):.3f}" if n == "jump" else ""))([z for z in D[c]["landings"] if z["kind"] == n and not z["art"] and (n != "jump" or z["d"])]))
table("5. px farther than the graph says (floor right)", ["drop", "fall", "jump"], lambda c, n: q([z["dx"] for z in D[c]["landings"] if z["kind"] == n and z["graph"] == z["dst"] and (n != "jump" or z["d"])], 0))
table("5. px farther than the flight says (floor right)", ["drop", "fall", "jump"], lambda c, n: q([z["arc_dx"] for z in D[c]["landings"] if z["kind"] == n and z["arc"] == z["dst"] and (n != "jump" or z["d"])], 0))
table("5. a fall lands past the floor's end, px", ["fall"], lambda c, n: q([z["past"] for z in D[c]["landings"] if z["kind"] == n], 0))
print("\n== 5. wrong floors (kind, from, landed, graph, flight): n")
for c in caps:
    print("  ", c, collections.Counter((z["kind"], z["src"], z["dst"], z["graph"], z["arc"]) for z in D[c]["landings"]
                                       if not z["art"] and (z["graph"] != z["dst"] or z["arc"] != z["dst"]) and (z["kind"] != "jump" or z["d"])).most_common(25))
(OUT / f"tables_{'_'.join(caps)}.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
