"""PLAN-movement MV-4, measurement D (`linger`): THE USER'S ACTS WHILE NOTHING CAN BE SHOT in platform mode (Ant Tunnel IV, floors 194 and 231).

    python tools/brain/mv4_d_acts.py            -> mv4/d/acts.json (one row an act), stretches.json, course.json; prints
    from mv4_d_acts import D; d = D("K4")       the frame labels, the stretches and the acts (the other mv4_d_* files use it)

  captures  K4 (without its two chat stretches), A1 = the whole of it, `clean` on a row = after 317 s (the chat box closed; it never
            covers the two floors while the user is on them: look_chat_A1.png)
  EMPTY     per frame, the user's last floor being 194 or 231: "both" = no live mob in view whose floor is 194 or 231, and none in the throw's band
            from where the user is (mv_a_lib's `shootable`); "other" = none in the band, none on the floor stood on, one or more on the other floor.
            A mob counts until the key of the cast that kills it. Holes under 0.2 s are bridged; a stretch starts at the end of the cast cycle it began
            in; 0.5 s or more. It ends by: a mob | the chat or the recording's end | the user leaving the two floors.
  ACTS      leg = moving one way on one floor (over 40 px/s, 12 px or more; standing gaps under 0.2 s and running hops inside it): `walk` with no hop
            in it, `hops` with one or more running hops (32 px or more in the air); hop0 = a hop in place; stand = feet still on a floor, 0.2 s or
            more; change = last frame on one marked floor -> first on the other, its still time on the rope cut out as `hang` (0.5 s or more
            on a rope at under 15 px/s); climb = on a rope (the jump onto it and off it too) and back to the same floor, or up to its hang; buff; shot = a cast's cycle, land = the rest of that jump-shot's hop; knock = thrown by a hit;
            off = on the way out of the two floors.
  ended     turn (the next act is a leg the other way) | mob (the stretch ended in it: cut, not a whole act) | the next act's name
"""
import collections
import ctypes
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv_a2_empty as ME  # noqa: E402
import mv_a2_lib as ML  # noqa: E402
from mv_a_lib import LIVE, q, qs  # noqa: E402,F401

OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\mv4\d")
HOME, REACH, ROPE_X = (194, 231), 400.0, -538.0
runs = ME.runs


class D:
    def __init__(self, s):
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x40)
        self.s = s
        self.e = e = ME.E(s, list(HOME))
        self.a = a = e.a
        self.clean_from = 317.0 if s == "A1" else 0.0
        self.on = np.isin(a.floor, HOME) & ~e.chat
        shoot, own = a.M["shoot"] > 0, a.M["own_live"] > 0
        self.both = self.on & (e.hm == 0) & ~shoot
        self.other = self.on & ~shoot & ~own & (e.hm > 0)
        self.label()
        ok = np.isfinite(a.x)
        a.x = np.interp(a.T, a.T[ok], a.x[ok])                      # (a hole over 1 s: only the act's px need a number)
        self.S = {k: self.stretches(m) for k, m in (("both", self.both), ("other", self.other))}
        self.acts, self.st = [], []
        for k, v in self.S.items():
            for n, (i, j) in enumerate(v):
                self.cut(k, n, i, j)

    def stretches(self, m, least=.5):
        a, m = self.a, m.copy()
        for i, j in runs(~m):
            if a.T[min(j, a.n - 1)] - a.T[i] < .2 and self.on[i:j].all():
                m[i:j] = True
        out = []
        for i, j in runs(m):
            while i < j and a.cyc[i]:
                i += 1
            if j - i > 2 and a.T[j - 1] - a.T[i] >= least:
                out.append((i, j))
        return out

    # ---- one label a frame: (name, direction)
    def label(self):
        a, cp, n = self.a, self.a.cp, self.a.n
        T = a.T
        lab, dr = np.full(n, "", "U8"), np.zeros(n, int)
        vy = np.zeros(n)
        vy[6:-6] = np.abs(a.y[12:] - a.y[:-12]) / (T[12:] - T[:-12])
        v = self.e.v
        rope, air, stand = a.pl == cp.ROPE, a.pl == cp.AIR, a.pl == cp.STAND
        for i, j in runs(rope & (np.nan_to_num(vy, nan=99) < 15)):
            if T[j - 1] - T[i] >= .5:
                lab[i:j] = "hang"
        for h in a.hits:
            if h["onset"]:
                k = slice(a.ix(h["onset"]), a.ix(h["back"]))
                lab[k][lab[k] == ""] = "knock"
        for x in a.X:
            k = slice(x["i0"], x["i1"])
            z = "change" if x["a"] in HOME and x["b"] in HOME else "off"
            lab[k] = np.where(lab[k] == "", z, lab[k])
        lab[(lab == "") & rope] = "climb"
        self.hops = []
        sh = a.cp.pr.get("shift", [])
        for i, j in runs(air):
            if i and j < n and (rope[i - 1] or rope[j]):                 # the jump onto a rope or off it, back to the same floor
                lab[i:j] = np.where(lab[i:j] == "", "climb", lab[i:j])
            if i and j < n and stand[i - 1] and stand[j] and (lab[i:j] == "").all():
                dx = a.x[j] - a.x[i - 1]
                t1 = T[j]
                held = any(d < T[i] + .05 and (u is None or u >= t1 - .03) for d, u in sh)
                run = abs(dx) >= 32
                if a.cyc[max(i - 1, 0):j].any():                    # a jump-shot's own hop: its landing is no act of the empty time
                    lab[i:j] = np.where(a.cyc[i:j], "shot", "land")
                    continue
                lab[i:j], dr[i:j] = ("hop" if run else "hop0"), (np.sign(dx) if run else 0)
                self.hops.append(dict(i=i, j=j, dx=float(dx), held=held, fell=not any(T[i] - .35 <= d <= T[i] + .05 for d, _ in sh)))
        k = (lab == "") & a.cyc
        lab[k] = "shot"
        for x, y, _ in a.buffruns:
            k = slice(a.ix(x), a.ix(y))
            lab[k] = np.where((lab[k] == "") & (np.abs(v[k]) < 40), "buff", lab[k])
        g = (lab == "") & np.isfinite(a.x)
        mv = g & (np.abs(v) > 40)
        lab[mv], dr[mv] = "walk", np.sign(v[mv]).astype(int)
        lab[g & ~mv] = "stand"
        lab[lab == ""] = "unseen"
        self.lab, self.dr = lab, dr

    def cut(self, kind, n, i, j):
        """a stretch -> its acts"""
        a, T = self.a, self.a.T
        k = [i] + [z for z in range(i + 1, j) if self.lab[z] != self.lab[z - 1] or self.dr[z] != self.dr[z - 1]] + [j]
        seg = [[str(self.lab[x]), int(self.dr[x]), x, y] for x, y in zip(k, k[1:])]
        # a leg: walk + hop the same way, still gaps under 0.2 s inside; a move under 12 px is standing
        out = []
        for z in seg:
            nm, d, x, y = z
            if nm in ("walk", "hop"):
                z = dict(act="leg", d=d, i=x, j=y)
                gap = out and out[-1]["act"] == "stand" and T[min(y, a.n) - 1] is not None and T[out[-1]["j"] - 1] - T[out[-1]["i"]] < .2
                if out and out[-1]["act"] == "leg" and out[-1]["d"] == d:
                    out[-1]["j"] = y
                    continue
                if gap and len(out) > 1 and out[-2]["act"] == "leg" and out[-2]["d"] == d:
                    out.pop()
                    out[-1]["j"] = y
                    continue
                out.append(z)
            else:
                if out and out[-1]["act"] == nm:
                    out[-1]["j"] = y
                else:
                    out.append(dict(act=nm, d=0, i=x, j=y))
        px = lambda z: float(abs(a.x[z["j"] - 1] - a.x[z["i"]]))  # noqa: E731
        for z in out:
            if z["act"] == "leg" and px(z) < 12:
                z["act"], z["d"] = "stand", 0
        # neighbours alike joined, short stands and scraps given to the act before
        m = []
        for z in out:
            s = T[z["j"] - 1] - T[z["i"]]
            if m and (m[-1]["act"] == z["act"] and m[-1]["d"] == z["d"] or z["act"] in ("stand", "unseen", "climb", "shot", "land") and s < .2):
                m[-1]["j"] = z["j"]
            else:
                m.append(z)
        if len(m) > 1 and m[0]["act"] == "stand" and T[m[0]["j"] - 1] - T[m[0]["i"]] < .2:
            m[1]["i"] = m[0]["i"]
            m.pop(0)
        t0, t1 = float(T[i]), float(T[j - 1])
        nxt = min(j + 1, a.n - 1)
        why = "end" if j >= a.n - 3 or self.e.chat[nxt] else "off" if not np.isin(a.floor[nxt], HOME) else "mob"
        mobs = [z for z in a.cp.mobs[max(i - 3, 0)] if z[5] in LIVE]
        lastk = [k["vic"] for k in a.kills if k["vic"] and k["cast"] is not None and a.casts[k["cast"]]["t"] < t0 + .02]
        lx = self.lastseen(i)
        sid = f"{self.s}-{kind}-{n}"
        self.st.append(dict(id=sid, cap=self.s, kind=kind, t=round(t0, 2), s=round(t1 - t0, 2), i=i, j=j, floor=int(a.floor[i]), x=round(float(a.x[i])), why=why,
                            clean=t0 >= self.clean_from, last_mob_x=lx, mobs=len(mobs), kills=len(lastk)))
        prev = "shot" if a.cyc[max(i - 2, 0)] else str(self.lab[max(i - 1, 0)])
        prev = {"hop": "leg", "walk": "leg"}.get(prev, prev)
        for n_, z in enumerate(m):
            x, y = z["i"], z["j"]
            f = int(a.floor[x])
            nx = m[n_ + 1] if n_ + 1 < len(m) else None
            H = [h for h in self.hops if x <= h["i"] < y and abs(h["dx"]) >= 32]
            r = dict(id=sid, cap=self.s, kind=kind, clean=t0 >= self.clean_from, n=n_, act=z["act"], t=round(float(T[x]), 2), after=round(float(T[x]) - t0, 2),
                     s=round(float(T[min(y, a.n - 1)] - T[x]), 2), px=round(px(z)), reach=round(px(z) / REACH, 3), d=z["d"], floor=f, x0=round(float(a.x[x])), x1=round(float(a.x[y - 1])),
                     before=prev, carried=n_ == 0 and prev == {"walk": "leg"}.get(z["act"], z["act"]))
            if z["act"] == "leg":
                r["act"] = "hops" if H else "walk"
                l, rr = a.outl[f][:2]
                mid = (l + rr) / 2
                r.update(hops=len(H), held=sum(h["held"] for h in H), air=round(float(np.isin(self.lab[x:y], ("hop",)).mean()), 2),
                         to_end=round((rr - r["x1"]) if z["d"] > 0 else (r["x1"] - l)), mid_x=mid, to_mid=bool((mid - r["x0"]) * z["d"] > 0),
                         crosses_mid=bool((r["x0"] - mid) * (r["x1"] - mid) < 0), to_rope=bool((ROPE_X - r["x0"]) * z["d"] > 0),
                         to_last=None if lx is None else bool((lx - r["x0"]) * z["d"] > 0))
            if z["act"] == "change":
                X = next((c for c in a.X if c["i0"] < y and c["i1"] > x), None)
                r["move"], r["to"] = (X["kind"], X["b"]) if X else (None, None)
            r["ended"] = (why if nx is None else "turn" if nx["act"] == "leg" and z["act"] == "leg" else nx["act"])
            prev = r["act"]
            self.acts.append(r)

    def lastseen(self, i):
        """x of the last live mob of the two floors seen in the 1.5 s before (the cast's victim included)"""
        a = self.a
        for k in range(i, max(i - 90, 0), -3):
            v = [z for z in a.cp.mobs[k] if z[5] in LIVE and a.rep.get(int(z[4] or 0)) == a.floor[i]]
            if v:
                return float(min(v, key=lambda z: abs(z[2] - a.x[i]))[2])
        return None


def km(v, cut):
    """Kaplan-Meier: p10/p50/p90 of the whole length when some were cut by a mob"""
    o = np.argsort(v)
    v, cut = np.asarray(v, float)[o], np.asarray(cut)[o]
    s, n, out = 1.0, len(v), []
    for k, (x, c) in enumerate(zip(v, cut)):
        if not c:
            s *= 1 - 1 / (n - k)
        out.append(s)
    p = [next((round(float(x), 2) for x, z in zip(v, out) if z <= 1 - g), None) for g in (.1, .5, .9)]
    return p


BINS = ((0, 2), (2, 5), (5, 10), (10, 1e9))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ds = [D(s) for s in ("K4", "A1")]
    acts, st = [r for d in ds for r in d.acts], [r for d in ds for r in d.st]
    (OUT / "acts.json").write_text(json.dumps(acts, indent=0, default=lambda z: z.item()), encoding="utf-8")
    (OUT / "stretches.json").write_text(json.dumps(st, indent=0, default=lambda z: z.item()), encoding="utf-8")
    R = {}
    p = lambda v, nd=2: "-" if not len(v) else f"n {len(v)}: " + " | ".join(str(round(float(z), nd)) for z in np.percentile(v, (0, 10, 50, 90, 100)))  # noqa: E731
    for cap, kind in (("K4", "both"), ("A1", "both"), ("K4", "other"), ("A1", "other")):
        S = [z for z in st if z["cap"] == cap and z["kind"] == kind]
        A = [z for z in acts if z["cap"] == cap and z["kind"] == kind]
        tot = sum(z["s"] for z in S)
        print(f"\n######## {cap} {kind}: stretches {p([z['s'] for z in S])}, sum {tot:.0f} s, clean {sum(z['s'] for z in S if z['clean']):.0f} s; ended by {dict(collections.Counter(z['why'] for z in S))}; floors {dict(collections.Counter(z['floor'] for z in S))}")
        r = R[f"{cap} {kind}"] = {}
        for act in ("walk", "hops", "change", "stand", "hang", "climb", "hop0", "buff", "shot", "land", "knock", "off", "unseen"):
            v = [z for z in A if z["act"] == act]
            if not v:
                continue
            sec = [z["s"] for z in v]
            c = [z["ended"] in ("mob", "end", "off") for z in v]
            r[act] = dict(n=len(v), share=round(100 * sum(sec) / tot, 1), after=q([z["after"] for z in v]), s=q(sec), s_km=km(sec, c), cut=sum(c))
            print(f"-- {act}: {100 * sum(sec) / tot:.1f} % of the time; began after {p([z['after'] for z in v])}; s {p(sec)}; whole (KM) {km(sec, c)}, cut {sum(c)}; carried in {sum(z['carried'] for z in v)}")
            print("     after:", dict(collections.Counter(z["before"] for z in v).most_common()), " ended:", dict(collections.Counter(z["ended"] for z in v).most_common()))
            if act in ("walk", "hops"):
                px = [z["px"] for z in v]
                r[act].update(px=q(px, 0), px_km=km(px, c), reach=q([z["reach"] for z in v]))
                print(f"     px {p(px, 0)}; whole (KM) {km(px, c)}; reach {p([z['reach'] for z in v])}")
                for nm in ("to_mid", "crosses_mid", "to_rope", "to_last"):
                    w = [z[nm] for z in v if z.get(nm) is not None]
                    r[act][nm] = [sum(w), len(w)]
                    print(f"     {nm} {sum(w)}/{len(w)}", end="")
                tn = [z["to_end"] for z in v if z["ended"] == "turn"]
                en = [z["to_end"] for z in v if z["ended"] not in ("mob", "change", "off", "end")]
                r[act]["turned: px before the end ahead"] = q(tn, 0)
                print(f"\n     turned: px before the end ahead {p(tn, 0)}, within 60 px {sum(t < 60 for t in tn)}; any own end {p(en, 0)}, within 60 {sum(t < 60 for t in en)}")
            if act == "hops":
                print("     hops a leg", dict(collections.Counter(z["hops"] for z in v)), "held at landing", sum(z["held"] for z in v), "of", sum(z["hops"] for z in v), "air share", p([z["air"] for z in v]))
                r[act]["hops a leg"], r[act]["held"] = dict(collections.Counter(z["hops"] for z in v)), [sum(z["held"] for z in v), sum(z["hops"] for z in v)]
            if act == "change":
                r[act]["moves"] = dict(collections.Counter(f"{z['floor']}>{z['to']} {z['move']}" for z in v))
                print("    ", r[act]["moves"])
        print("-- what comes next, by the time empty at the act's start (row: the act before)")
        for lo, hi in BINS:
            t = collections.defaultdict(collections.Counter)
            for z in A:
                if z["n"] > 0 and lo <= z["after"] < hi:
                    t[z["before"]][z["act"]] += 1
            r[f"next {lo}-{hi}"] = {k: dict(v) for k, v in t.items()}
            print(f"   {lo}-{hi} s:", {k: dict(v.most_common()) for k, v in t.items()})
            sec = collections.Counter()
            for z in A:
                x, y = max(z["after"], lo), min(z["after"] + z["s"], hi)
                if y > x:
                    sec[z["act"]] += y - x
            w = sum(sec.values())
            r[f"time {lo}-{hi}"] = dict(s=round(w, 1), **{k: round(100 * v / w) for k, v in sec.most_common()}) if w else {}
            print("        time:", r[f"time {lo}-{hi}"])
        first = collections.Counter((z["act"] + (" (carried in)" if z["carried"] else "")) for z in A if z["n"] == 0)
        r["first"] = dict(first)
        print("-- the first act:", dict(first.most_common()))
        one = [z for z in S if sum(y["id"] == z["id"] for y in A) == 1]
        print("-- stretches of one act:", len(one), dict(collections.Counter(next(y["act"] for y in A if y["id"] == z["id"]) for z in one)))
    (OUT / "course.json").write_text(json.dumps(R, indent=1, default=lambda z: z.item() if hasattr(z, "item") else str(z)), encoding="utf-8")


if __name__ == "__main__":
    main()
