"""Movement plan, G2 questions 3 and 6: how soon each failure shows by the first wave's flag (the gap over 10 px on 2 looks running
at 30 looks a second; at 60: 8 px), on card captures beside REF.

    python tools/nav/mv_g2_fail.py [REF K1 K2 ...]      -> G2/fail.json

REAL cases: a jump key-down in a swing (the game ignores it) and one ignored with no reason found, the model believing it; a walk key
held in a swing; a rope missed, the model believing the catch; a throw by a mob (mv_g_events.knockbacks). MADE UP (the first wave's way: the
model is not told of a press that worked - the same gap, mirrored): a jump key lost, a walk key-down lost, a walk key-up lost, an
up key lost before a catch; 150 drawn of each (seed 0). REF: its second half (throws: all of REF).
Ways: `60`; `30` every 2nd frame as recorded - on a card capture this IS the card's real delay, its real jitter with it; `30late`
the first wave's, a made-up error of +-15 ms on every picture's time on top.
The four clocks of a flag:
  shown   s after the frame where the picture shows (or would show) the event: key + lag, the first wave's number
  key     s after the key-down as RECORDED: shown + the capture's whole key -> picture delay (REF 0.080, K1 0.132, K2 0.134 / 0.146)
A throw has no key: its `shown` only, and after the HP number (`hp`; minus = before it).
"""
import json

import numpy as np

from mv_g2_lib import A, R, S, V, args, extra, part, pc, save, track, txt

WAYS = ("60", "30", "30late")


def main():
    for s in args():
        tr, e = track(s)
        c = tr.c
        a0, _ = part(s)
        half = tr.T[0] + a0 * (tr.T[-1] - tr.T[0])
        res = {}
        for way in WAYS:
            rng = np.random.default_rng(0)
            print(f"== {s} {way}: lag {tr.lag:.3f} + {extra(s, 1):.3f}")

            def rep(name, v, times):
                """v: seconds after `shown` | None | 'blind'; times: the shown time (aligned) of each"""
                n = sum(x != "blind" for x in v)
                w = [(x, t) for x, t in zip(v, times) if x not in (None, "blind")]
                shown = pc([x for x, _ in w])
                key = pc([x + tr.lag + extra(s, t - tr.lag) for x, t in w])
                res[f"{way}: {name}"] = dict(n=n, blind=len(v) - n, flagged=len(w), within_03=sum(x <= 0.3 for x, _ in w), shown=shown, key=key,
                                             missed=[round(float(t), 2) for x, t in zip(v, times) if x is None][:20])
                print(f"  {name:46s} {len(w)}/{n} (blind {len(v) - n}; within 0.3 s {res[f'{way}: {name}']['within_03']})  shown {txt(shown)}"
                      f"   key {key.get('p50')} / {key.get('p90')}")

            ig = [k for k in e["ignored"] if k["t"] > half and k.get("keys") != "down"]
            for why in ("swing", "unexplained"):
                z = [k for k in ig if k["kind"] == "jump" and k["why"] == why]
                rep(f"REAL a jump key ignored, {why}", [V.first_flag(tr, way, k["t"], k["t"], q, naive=k["t"] - 0.03) for q, k in enumerate(z)],
                    [k["t"] for k in z])
            z = [k for k in ig if k["kind"] == "walk" and k["why"] == "swing"][:150]
            rep("REAL a walk key held in a swing", [V.first_flag(tr, way, k["t"], k["t"], q, naive=k["t"]) for q, k in enumerate(z)], [k["t"] for k in z])
            z = [k for k in e["missed"]]
            rep("REAL a rope missed (all of the file)", [V.first_flag(tr, way, k["t"], k["t"], q, naive=k["t"] - 0.01) for q, k in enumerate(z)],
                [k["t"] for k in z])
            jumps = [j for j in c.jumps() if j["kind"] == "jump" and j["t"] > half and j["ud"] is False]
            jumps = [jumps[i] for i in rng.permutation(len(jumps))[:150]]
            rep("made up: a jump key lost", [V.first_flag(tr, way, j["t"] + tr.lag, j["t"] + tr.lag, q, skip=("shift", j["t"], j["u"]))
                                             for q, j in enumerate(jumps)], [j["t"] + tr.lag for j in jumps])
            walks = [(a, b, k) for k in ("left", "right") for a, b in c.pr[k] if a > half and b - a > 0.4
                     and tr.place[c.at(a + tr.lag)] == S and tr.place[c.at(a + tr.lag + 0.3)] == S
                     and not tr.pinned(a) and not tr.pinned(a + 0.3)]
            walks = [walks[i] for i in rng.permutation(len(walks))[:150]]
            rep("made up: a walk key-down lost", [V.first_flag(tr, way, a + tr.lag, a + tr.lag, q, skip=(k, a, a)) for q, (a, b, k) in enumerate(walks)],
                [a + tr.lag for a, _, _ in walks])
            stops = [(a, b, k) for k in ("left", "right") for a, b in c.pr[k] if b > half and b - a > 0.4
                     and all(tr.place[c.at(b + tr.lag + z)] == S for z in (0, 0.1, 0.25)) and not tr.pinned(b)
                     and not tr.pinned(b + 0.15) and not c.held(b + 0.2, "left") and not c.held(b + 0.2, "right")]
            stops = [stops[i] for i in rng.permutation(len(stops))[:150]]
            rep("made up: a walk key-up lost", [V.first_flag(tr, way, b + tr.lag, b + tr.lag, q, skip=(k, b, b)) for q, (a, b, k) in enumerate(stops)],
                [b + tr.lag for _, b, _ in stops])
            ups = []
            for a, b in c.pr["up"]:
                i = c.at(a + tr.lag)
                k = next((q for q in range(i, min(tr.n - 9, i + 60)) if tr.place[q] == R), None)
                if a > half and k is not None and tr.place[i] == A and (tr.place[k:k + 8] == R).all():
                    ups.append((a, b, float(tr.T[k])))
            ups = [ups[i] for i in rng.permutation(len(ups))[:150]]
            rep("made up: an up key lost, from the catch", [V.first_flag(tr, way, t, t, q, skip=("up", a, b)) for q, (a, b, t) in enumerate(ups)],
                [t for _, _, t in ups])
            # the throws, on one run of the whole capture
            lim, runs = V.CH[way]
            r = V.look(tr, way, limit=lim, runs=runs)
            F = r["t"][r["flag"]]
            for name, sel in (("in sight", lambda k: k["hole"] <= 0.04), ("hidden", lambda k: k["hole"] > 0.04)):
                v, hp, miss = [], [], []
                z = [k for k in e["knock"] if k["t"] and sel(k)]
                for k in z:
                    f = next((x for x in F if -0.03 <= x - k["t"] <= 0.6 + (k["hole"] if name == "hidden" else 0)), None)
                    if f is None:
                        miss.append((round(k["t"], 2), k["how"], k["size"]))
                    else:
                        v.append(f - k["t"])
                        hp.append(f - k["hp_t"])
                res[f"{way}: REAL thrown, {name}"] = dict(n=len(z), flagged=len(v), within_03=sum(x <= 0.3 for x in v), shown=pc(v), after_hp=pc(hp), missed=miss)
                print(f"  REAL thrown by a mob, {name:24s} {len(v)}/{len(z)} (within 0.3 s {sum(x <= .3 for x in v)})  shown {txt(pc(v))}   after the HP number "
                      f"{txt(pc(hp))}  missed {miss}")
        save("fail", s, res)


if __name__ == "__main__":
    main()
