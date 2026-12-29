"""MV-4 T: a stretch of a bot hunt, a line a look where something happens (mv4_t_extract.py's pickle): time, x, node, place, keys, intents, choice, goal, mobs.
    python tools/brain/mv4_t_show.py L1 T0 T1 [all]"""
import sys
import mv4_t_attr as A

def line(r, prev=None):
    us = r["us"] or [None] * 4
    w = r["terms"].get("where") or {}
    pk = w.get("pick")
    ks = " ".join(f"{k[1]}{'+' if k[2] else '-'}@{k[0]:.2f}" for k in r["keys"])
    ac = " ".join((a["act"] + ("" if a.get("side") is None else "<.>"[a["side"] + 1]) + ("m" if a.get("moving") else "") + (f"(to {a.get('to')} x{a.get('x')} {a.get('move')})" if a["act"] == "go" else "")) for a in r["acts"])
    ch = " ".join("{" + c["chosen"] + f" t{c['target']}: " + ", ".join(f"{o['name']} V{o['V']:.1f} h{o['habit']:.2f} p{o['p']:.2f}" for o in c["options"]) + "}" for c in r["choices"])
    mobs = " ".join(f"{m[0]}:{m[2] - (us[0] or 0):+.0f},{m[3] - (us[1] or 0):+.0f}{'' if m[5] == 'live' else '(' + m[5][:3] + ')'}{'' if m[6] else '?'}" for m in r["mobs"])
    rows = " ".join(f"[{q['place']} {q['tier'][0]}{q['seen']} g{q['gain']:.0f} w{q['way']:.1f} c{q['clear']:.1f} V{q['V']:.1f} hb{q['habit']:.2f} u{q['u']:.2f}]" for q in (w.get("rows") or [])[:4])
    return (f"{r['a']:8.2f} x{us[0]} y{us[1]} {us[2]} f{us[3]} n{((w.get('body') or {}).get('at') or [0]*4)[3]} | {ks} | {ac} | {ch} | goal {w.get('goal')} pick {pk and pk[0]} {pk and pk[2]} m{w.get('margin')} {r['terms'].get('state')} app{r['terms'].get('approach')} | {mobs} | {rows}")

if __name__ == "__main__":
    R, D, _ = A.load(sys.argv[1])
    a, b = float(sys.argv[2]), float(sys.argv[3])
    last = None
    for r in R:
        if a <= r["a"] <= b:
            g = (r["terms"].get("where") or {}).get("goal")
            if len(sys.argv) > 4 or r["keys"] or [x for x in r["acts"] if x["act"] != "go"] or r["choices"] or g != last or (r["terms"].get("where") or {}).get("rows"):
                print(line(r))
            last = g
