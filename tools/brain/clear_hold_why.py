"""WHAT ENDED EACH HELD CAST'S HOLD, by the brain's own choice there: the watched simulated hunts (clear_hold_watch.py) and the live ones (their ticks.jsonl).

    python tools/brain/clear_hold_why.py

At the end of every held cast (from the second cast of a hold on; at the first one nothing is chosen: the key is planted for two casts and the body counts as busy for both), one of:
  went on            the hold was chosen, the key stayed down
  key up too soon    a mob for the hold was in the box, but the planned key-up lay before the look the choice is made on: "hold" was not on offer
  chosen, too late   the hold was chosen and the key was up by the time it reached the Motor (`Motor.keep` said no)
  another won        the hold was on offer, tier 2 drew something else (its probability is noted)
  no mob for it      no mob that will live in the star's band in front; punch zone: a mob in it
  hit, else          a hit or a pause in between
"""
import pickle
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clear_gaps_brain as B  # noqa: E402
import clear_hold_cases as K  # noqa: E402
import clear_hold_lib as H  # noqa: E402
import numpy as np  # noqa: E402

CAUSES = ("went on", "key up too soon", "chosen, too late", "another won", "punch zone", "no mob for it", "hit, else")


def watched(files) -> list:
    out = []
    for f in files:
        for h in K.holds(f):
            for x in K.ends(h):
                if x["j"] == 0:
                    continue
                q = x["ch"] or x["due"]
                r = dict(f=h["f"], t=x["c"], n=x["j"], up=h["up"] - x["c"] if x["last"] else None, sw=h["sw"], h=h, x=x, p=None, other=None)
                if q is None:
                    r["why"] = "hit, else"
                    out.append(r)
                    continue
                o = [a for a in q["as_if"] or () if a[0].startswith("hold")]
                r["p"] = o[0][6] if o else None
                r["asif"] = q["as_if"]
                ch = q["choices"][0] if q["choices"] else None
                r["other"] = ch and ch["chosen"]
                r["on"] = bool(ch) and any(a["name"].startswith("hold") for a in ch["options"])
                r["why"] = ("went on" if not x["last"] else "hit, else" if ch is None or any(e[0] == "touch" and x["c"] - 0.3 < e[1] < x["e"] for e in h["ev"]) else "chosen, too late" if ch["chosen"].startswith("hold") else "another won" if r["on"]
                            else "punch zone" if q["punch"] and q["box"] else "key up too soon" if o else "no mob for it")
                out.append(r)
    return out


def live(names) -> list:
    out = []
    for n in names:
        h = H.load(n)[0]
        R, lag = B.ticks(n), h.z.lag
        T = np.array([r["t"] if r["t"] is not None else -1.0 for r in R])
        for r in H.rows(h):
            if not r["n"] or not r["play"]:
                continue
            c, till = r["p"]["t"] - lag, (r["q"]["t"] if r["q"] else r["e"] + 1) - lag
            i, j = np.searchsorted(T, c + 0.05), np.searchsorted(T, till)
            q = next((R[k] for k in range(i, j) if any(a.get("goal") == "combat" for a in R[k]["choices"])), None)
            z = dict(f=n, t=r["p"]["t"], n=r["n"], up=r["up"] - r["p"]["t"] if not r["on"] else None, sw=r["p"]["sw"], row=r, p=None, other=None, tick=q)
            ch = q and next(a for a in q["choices"] if a.get("goal") == "combat")
            o = [a for a in ch["options"] if a["name"].startswith("hold")] if ch else []
            z["p"], z["other"], z["on"] = o[0]["p"] if o else None, ch and ch["chosen"], bool(o)
            z["why"] = ("went on" if r["on"] else "hit, else" if ch is None or r["hit"] else "chosen, too late" if ch["chosen"].startswith("hold") else "another won" if o else
                        "key up too soon" if r["tgt"] else "no mob for it")
            out.append(z)
    return out


def main():
    F = sorted(K.W.glob("*.pkl"))
    S = {"simulated, old claw (3 x 300 s)": watched([f for f in F if "recorded" in f.name]), "simulated, new claw (3 x 300 s)": watched([f for f in F if "recorded" not in f.name]),
         "live, H7 H4 H3 (old claw)": live(("H7", "H4", "H3")), "live, N3 N1 N2 (new claw)": live(("N3", "N1", "N2"))}
    print(f"{'the ends of held casts':34s}" + "".join(f"{c:>18s}" for c in CAUSES))
    for n, v in S.items():
        c = Counter(r["why"] for r in v)
        print(f"{n:34s}" + "".join(f"{c[k]:>10d} {100 * c[k] / max(1, len(v)):>4.0f} %" for k in CAUSES) + f"   n {len(v)}")
        t = [r for r in v if r["why"] not in ("no mob for it", "hit, else", "punch zone")]
        print(f"{'  a mob for it was there':34s}" + "  ".join(f"{k} {H.wilson(sum(r['why'] == k for r in t), len(t))};" for k in CAUSES[:4]))
        e = [r for r in t if r["why"] != "went on"]
        print("     what was done instead: ", {k: dict(Counter(a["other"].rsplit(" ", 1)[0] for a in e if a["why"] == k)) for k in CAUSES[1:4]})
        for k in CAUSES[:4]:
            u = [r["up"] for r in t if r["why"] == k and r["up"] is not None]
            p = [r["p"] for r in t if r["why"] == k and r["p"] is not None]
            print(f"     {k:18s} the key-up after the last cast's start p10 p50 p90 {np.percentile(u, [10, 50, 90]).round(2) if u else '-'}; the hold's probability (had it been on offer) mean {np.mean(p) if p else 0:.2f} n {len(p)}")
        p = [r["p"] for r in t if r["p"] is not None]
        print(f"     had the hold always been on offer: goes on in {np.mean(p) if p else 0:.2f} of {len(p)}")
    pickle.dump({n: [{k: x for k, x in r.items() if k not in ("h", "x", "row", "tick")} for r in v] for n, v in S.items()}, open(H.OUT / "why.pkl", "wb"))


if __name__ == "__main__":
    main()
