"""MV-4 T, follow-up, questions 1-3: THE MOB BEHIND US, user (mv4_t_looks.py's rows) and bot (the live hunts' own option table), one rule.
   python tools/brain/mv4_t_behind.py            -> t\\behind.json (every episode) and the tables
A LOOK is "behind" for side d when: we go to d (the walk key d has been down 0.15 s or more; or we are in the air at half the walk speed or more to d), the body is free or will be
within 0.2 s, no shot is on offer to d, one is on offer to -d (Combat's own offers: a mob our stars in flight will kill is no target; the hold is not counted).
AN EPISODE = such looks with one d, holes of up to 0.15 s closed; a new one with the same target within 1.5 s of the last one's start is the same episode.
ANSWERED within T = a cast to -d whose attack key is in (start - 0.1, start + T]; `first` = its first key less the start: the walk key -d, the jump key or the attack key, the first
of them after start - 0.3 (a key before the start: the answer had begun). Start: the user's = the picture's time (their keys are on that clock); the bot's = the look's ARRIVAL.
BACK ONLY (question 2): the body free as above, whatever we do: shots on offer, all of them backward ones; episodes closed the same way (one target).
"""
import json, pickle, re, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv4_t_count as K, mv4_t_attr as A
PLAY = dict(REF=62.3, K1=24.9, N5=9.7, K2=27.7, K3=28.3, K4=25.0, L1=20.1, HH=15.0)
ROW = {"moving jump-shot": "jump", "jump-shot in place": "place", "backward jump-shot": "back", "ground shot": "ground", "hold": "held"}
SR = {"single.jump.moving": "jump", "single.jump.place": "place", "single.jump.back": "back", "single.ground": "ground", "single.hold": "held"}


def user(s):
    d = pickle.load(open(K.OUT / f"looks_{s}.pkl", "rb"))
    L = [dict(t=r[0], x=r[1], y=r[2], place=r[4], node=r[5], vx=r[8], free=r[9], exp=r[11], offers=[(SR[o[0]], o[1], o[2], o[4], o[5], o[6]) for o in r[10] if o[0] != "single.hold"]) for r in d["rows"]
         if not any(a <= r[0] < b for a, b in d["out"])]
    casts = [dict(t=c["t"], kind="jump" if c["kind"] == "move" else c["kind"], side=c["f"]) for c in d["casts"] if not c["out"] and c["f"]]
    return L, casts, d["keys"], d["reach"], d["speed"]


def bot(n):
    R, D, ks = A.load(n)
    keys, held = defaultdict(list), {}
    nm = {"shift": "jump", "space": "attack"}
    for t, k, dn in ks:
        if dn and k not in held: held[k] = t
        elif not dn and k in held: keys[nm.get(k, k)].append((held.pop(k), t))
    for v in keys.values(): v.sort()
    L, fl, prev, at = [], None, None, {}
    for r in R:
        us = r["us"]
        for c in r["choices"]:
            if c["goal"] == "combat" and "shot" in c["chosen"]: at[c["target"]] = r["a"]
        if us and us[2] == "stand": fl = us[1]
        vx = 0. if not us or prev is None or r["a"] - prev[0] > .1 or r["a"] == prev[0] else (us[0] - prev[1]) / (r["a"] - prev[0])
        prev = (r["a"], us[0]) if us else None
        mob = {m[0]: m for m in r["mobs"]}
        o = []
        for q in r["opts"]:
            k = ROW.get(q["name"].rsplit(" ", 1)[0])
            if k and k != "held" and us:
                m = mob.get(q["target"])
                if m: o.append((k, q["side"], q["target"], (m[2] - us[0]) * q["side"], m[3] - (fl if fl is not None else us[1]), "l" if r["a"] - at.get(q["target"], -9e9) < 20 and at.get(q["target"]) != r["a"] else "f"))
        fr = r["terms"].get("free_at")
        L.append(dict(t=r["a"], x=us and us[0], y=us and us[1], place=us and us[2], node=((r["terms"].get("where") or {}).get("body") or {}).get("at", [0] * 4)[3] if ((r["terms"].get("where") or {}).get("body") or {}).get("at") else None, vx=vx, free=(fr or -9e9) - r["a"], exp=r["exp"], offers=o))
    casts = []
    for l in open(K.HUNTS[n] / "log.txt", encoding="utf-8"):
        m = re.search(r"cast at ([\d.]+) s: (.+?) (left|right) at mob (\d+)", l)
        if m: casts.append(dict(t=float(m[1]), kind=ROW.get(m[2], m[2]), side=-1 if m[3] == "left" else 1, tg=int(m[4])))
    casts.sort(key=lambda c: c["t"])
    # the log's time is the picture's: the attack key itself
    a = np.array([p[0] for p in keys["attack"]])
    for c in casts: c["t"] = float(a[np.argmin(abs(a - c["t"]))])
    return L, casts, keys, 400. if n == "L1" else 250., 162.5 if n == "L1" else 150.


def going(L, keys, speed):
    ev = sorted([(p[0], 1, s) for s, k in ((-1, "left"), (1, "right")) for p in keys[k]] + [(p[1] or p[0], 0, s) for s, k in ((-1, "left"), (1, "right")) for p in keys[k]])
    out, i, down = [], 0, {}
    for r in L:
        while i < len(ev) and ev[i][0] <= r["t"]:
            if ev[i][1]: down[ev[i][2]] = ev[i][0]
            else: down.pop(ev[i][2], None)
            i += 1
        g = 0
        if r["place"] == "air" and abs(r["vx"] or 0) >= .5 * speed: g = 1 if r["vx"] > 0 else -1
        elif down:
            s = max(down, key=down.get)
            if r["t"] - down[s] >= .15: g = s
        out.append(g)
    return out


def episodes(L, test):
    """test(look index) -> None or (key, side to shoot); [(first look, last look, key)]"""
    out, cur = [], None
    for i, r in enumerate(L):
        k = test(i)
        if k is None: continue
        if cur and cur[2][:1] == k[:1] and r["t"] - L[cur[1]]["t"] <= .17: cur[1] = i
        else:
            if cur: out.append(cur)
            cur = [i, i, k]
    if cur: out.append(cur)
    keep = []
    for e in out:
        if keep and keep[-1][2] == e[2] and L[e[0]]["t"] - L[keep[-1][0]]["t"] < 1.5: keep[-1][1] = e[1]; continue
        keep.append(e)
    return keep


def answer(casts, ct, keys, t0, side, T=1.5):
    """the first cast after t0 -> (dt, kind, side, first key's dt)"""
    k = np.searchsorted(ct, t0 - .1)
    if k >= len(casts) or ct[k] > t0 + T: return None
    c = casts[k]
    f = [p[0] for p in keys["left" if c["side"] < 0 else "right"] + keys["jump"] + keys["attack"] if t0 - .3 < p[0] <= c["t"] + .03]
    # the walk key toward the cast's side, the jump and the attack key; a key of the shot before (its attack within 0.1 s) is none of it
    pa = ct[k - 1] if k else -9
    f = [x for x in f if x > pa + .05]
    return c["t"] - t0, c["kind"], c["side"], (min(f) if f else c["t"]) - t0


def q(v, n=2): return "-" if not len(v) else "/".join(f"{x:.{n}f}" for x in np.percentile(v, (10, 50, 90)))


def main():
    K.idle(); res = {}
    names = [s for s in ("L1", "HH", "K1", "REF", "K2", "K3", "K4", "N5") if s in K.HUNTS or (K.OUT / f"looks_{s}.pkl").exists()]
    for s in names:
        L, casts, keys, reach, speed = (bot if s in K.HUNTS else user)(s)
        G = going(L, keys, speed); ct = np.array([c["t"] for c in casts]); h = PLAY[s] / 60
        def behind(i):
            r, d = L[i], G[i]
            if not d or r["free"] > .2 or not r["offers"] or any(o[1] == d for o in r["offers"]): return None
            return (-d, min((o for o in r["offers"]), key=lambda o: o[3])[2])
        E = []
        for a, b, k in episodes(L, behind):
            r = L[a]; o = [x for x in r["offers"] if x[1] == k[0]]; n = min(o, key=lambda x: x[3])
            an = answer(casts, ct, keys, r["t"], k[0])
            E.append(dict(t=round(r["t"], 2), len=round(L[b]["t"] - r["t"], 2), side=k[0], only_back=all(x[0] == "back" for x in o), dist=n[3] / reach, dy=n[4], first=n[5], air=r["place"] == "air", ans=an))
        yes = lambda e, T: e["ans"] is not None and e["ans"][2] == e["side"] and e["ans"][0] <= T
        def row(X):
            if not X: return "n 0"
            Y = [e for e in X if yes(e, 1.5)]
            return f"n {len(X):4d} ({len(X) / h:4.0f}/h) answered .5/1/1.5 s: " + " ".join(f"{np.mean([yes(e, T) for e in X]):.2f}" for T in (.5, 1., 1.5)) + f" | a cast onward first {np.mean([e['ans'] is not None and e['ans'][2] != e['side'] for e in X]):.2f}, none in 1.5 s {np.mean([e['ans'] is None for e in X]):.2f} | first key s {q([e['ans'][3] for e in Y])} | with {dict(Counter(e['ans'][1] for e in Y).most_common())}"
        print("=====", s, "looks behind", sum(behind(i) is not None for i in range(len(L))))
        print("  all          ", row(E))
        for nm, f in (("offer >= .10 s", lambda e: e["len"] >= .095), ("offer < .10 s", lambda e: e["len"] < .095), ("only backward", lambda e: e["only_back"]), ("a turning one too", lambda e: not e["only_back"]), ("under 1/4 reach", lambda e: e["dist"] < .25), ("1/4 - 1/2", lambda e: .25 <= e["dist"] < .5), ("over 1/2", lambda e: e["dist"] >= .5),
                      ("own floor", lambda e: abs(e["dy"]) <= 25), ("above", lambda e: e["dy"] < -25), ("below", lambda e: e["dy"] > 25), ("cast at before", lambda e: e["first"] == "l"), ("not yet", lambda e: e["first"] != "l"), ("in the air", lambda e: e["air"]), ("on the ground", lambda e: not e["air"]),
                      ("own floor, turning", lambda e: abs(e["dy"]) <= 25 and not e["only_back"]), ("above, only backward", lambda e: e["dy"] < -25 and e["only_back"]), ("above, turning", lambda e: e["dy"] < -25 and not e["only_back"])):
            print(f"   {nm:21s}", row([e for e in E if f(e)]))
        def only(i):
            r = L[i]
            if r["free"] > .2 or not r["offers"] or any(o[0] != "back" for o in r["offers"]): return None
            n = min(r["offers"], key=lambda o: o[3]); return (n[1], n[2])
        B = []
        for a, b, k in episodes(L, only):
            r = L[a]; an = answer(casts, ct, keys, r["t"], k[0]); g = G[a]
            B.append(dict(t=round(r["t"], 2), len=round(L[b]["t"] - r["t"], 2), side=k[0], going=0 if not g else 1 if g == k[0] else -1, ans=an, dy=min(r["offers"], key=lambda o: o[3])[4]))
        for nm, f in (("all", lambda e: 1), ("offer >= .10 s", lambda e: e["len"] >= .095), ("going away from it", lambda e: e["going"] < 0), ("going to it", lambda e: e["going"] > 0), ("standing", lambda e: not e["going"])):
            X = [e for e in B if f(e)]
            if X:
                c = Counter("none in 1.5 s" if e["ans"] is None else "backward" if e["ans"][1] == "back" and e["ans"][2] == e["side"] else "another, same side" if e["ans"][2] == e["side"] else "another, other side" for e in X)
                print(f"  BACK ONLY {nm:19s} n {len(X):4d} ({len(X) / h:.0f}/h)", {k: f"{v / len(X):.2f}" for k, v in c.most_common()}, "backward /h %.0f" % (c["backward"] / h))
        print("  backward shots in all /h %.0f, casts /h %.0f" % (sum(c["kind"] == "back" for c in casts) / h, len(casts) / h))
        # ---- question 3
        t = np.array([r["t"] for r in L]); ex = [r["exp"] for r in L]
        W = sorted((p[0], p[1] or p[0], -1 if k == "left" else 1) for k in ("left", "right") for p in keys[k])
        S = []
        for i, c in enumerate(casts):
            na = ct[i + 1] if i + 1 < len(casts) else 1e9
            a, b = np.searchsorted(t, c["t"] + .15), np.searchsorted(t, min(c["t"] + 1.05, na + .45))
            e0 = next((e for e in ex[max(a - 6, 0): a + 1][::-1] if e is not None), None)
            if e0 is None or not any(e is not None and e > e0 for e in ex[a:b]): continue          # (no EXP step: no kill)
            free = c["t"] + (.6 if s not in ("N5", "HH") else .75)
            n = next((w for w in W if min(w[1], na) - max(w[0], free) >= .3 and w[0] < c["t"] + 2.), None)
            if n is None: continue
            p = [w for w in W if w[0] < c["t"] - .6]                                                 # the way before the shot
            S.append(dict(t=c["t"], kind=c["kind"], same=n[2] == c["side"], before=None if not p else p[-1][2] * c["side"], walk_from=n[0] - c["t"], there=None if not p else p[-1][2] == n[2]))
        print("  Q3 last kills with a walk after", len(S), "| the walk goes on to the shot's side %.2f" % np.mean([x["same"] for x in S]))
        for nm, X in (("same side", [x for x in S if x["same"]]), ("other side", [x for x in S if not x["same"]])):
            c = Counter(x["kind"] for x in X); print(f"     next walk {nm:10s} n {len(X):4d}", {k: f"{c[k] / len(X):.2f}" for k in ("jump", "place", "ground", "back", "held")}, "the walk key s after the attack", q([x["walk_from"] for x in X]))
        print("     the walk goes the other way, by kind", {k: f"{np.mean([not x['same'] for x in S if x['kind'] == k]):.2f} of {sum(x['kind'] == k for x in S)}" for k in ("jump", "place", "ground", "back", "held") if any(x["kind"] == k for x in S)})
        TB = [x for x in S if x["before"] == -1]; ON = [x for x in S if x["before"] == 1]
        for nm, X in (("shot TURNED against the way before", TB), ("shot along it", ON)):
            print(f"     {nm} n {len(X)}: then the other side than the shot {np.mean([not x['same'] for x in X]):.2f};", "moving jump when so %.2f, when on %.2f" % (np.mean([x["kind"] == "jump" for x in X if not x["same"]] or [0]), np.mean([x["kind"] == "jump" for x in X if x["same"]] or [0])))
        res[s] = dict(E=E, B=B, S=S)
    json.dump(res, open(K.OUT / "behind.json", "w"), default=lambda o: o.item() if hasattr(o, "item") else str(o))


if __name__ == "__main__": main()
