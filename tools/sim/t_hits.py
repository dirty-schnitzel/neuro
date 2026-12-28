"""T: EVERY HIT ON US AND EVERY MISS OVER US, WITH THE MOB, against the calculated damage and chance (t_lib.py). One thread, no video.

    python tools/sim/t_hits.py [--more] [--below 62] [--to DIR]     -> hits.json (rows), damage.json, chance.json, gaps.json (+ printed) in DIR (t/: what step 4 rests on, never written over)
          --more: with the MISSes read afterwards (s5/contacts/more_all.json: PLAN-simulator step 5b); --below 32: whose the texts were, as step 4 had it

HIT = a fall of the HUD's HP that is no misread and no skill's cost: damage_hits_lib.hits_of (JenkinsJob2, Beeperz on the host, the bot's runs) or rest_s_lib's list (K1-K4, N5: the pet's potion given
  back); H2, STAR, A1, A2: threat_lib.hp_falls' rule here (A1, A2: a fall in the same reading as a potion is wrong, so they are left out of the damage table).
TEXT = the number / MISS drawn over us: t/text_<NAME>.json (t_scan.py: the whole capture) where it is, else the older purple_*.json. A hit's text = the last event 0.15-0.8 s before the HP fall.
MISS = an event with no HP fall 0-1.0 s after it and size >= 800 px or violet >= 500 px (the older rule), 0.9 s or more after the last text.
  A capture read by t_scan.py: MISS from 700 px or violet 460, never under violet 200 = our own critical numbers (looked at: t/sheet_doubt.png); M1, M2, REF have larger numbers: a number = its HP fall, any other violet text of 300 px a MISS
  (t/sheet_M1.png: 18 numbers and 22-23 MISSes by eye); with a pet a clear number (violet 200-460) with no HP fall is a hit of unknown size (t/sheet_A1.png).
THE MOB = at the text's first frame (-0.10 .. +0.05 s; a hit with no text: 0.55-0.35 s before the HP fall): the seen mobs (live / hit / tentative) whose standing body box holds our feet's x (12 px to
  spare each side) and whose top .. feet + 50 px holds our feet's y (12 px to spare; + 20 px until step 5b). All of one kind: that kind. Two kinds: `two`, none: `none` - both left out of the tables by kind and counted."""
import os
for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_k] = "1"
import argparse  # noqa: E402
import ctypes  # noqa: E402
import json  # noqa: E402
import pickle  # noqa: E402
import sys  # noqa: E402
from collections import Counter, defaultdict  # noqa: E402
from pathlib import Path  # noqa: E402

ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
sys.path[:0] = ["tools/sim", "tools/brain", "tools/perc", "."]
import numpy as np  # noqa: E402
import damage_hits_lib as L  # noqa: E402
import t_lib as TL  # noqa: E402
from t_regen import Cap  # noqa: E402
from t_scan import BELOW_PX, IDS, OUT, filled  # noqa: E402

U = Path(r"F:\dev\maple-corpus\work\utility-plan")
L.BOT["bot-d6"] = "damage_d6"
OLD = {"REF": "BZ-REF", "M1": "BZ-M1", "M2": "BZ-M2", "M3": "BZ-M3", "JJ2": "JJ2-ref", "CLOSE": "JJ2-close", "SLOPE": "JJ2-slope", "BK": "JJ2-bk", "12a": "JJ2-1212a", "12b": "JJ2-1212b",
       "12c": "JJ2-1212c", "12d": "JJ2-1212d", "12e": "JJ2-1212e"}
BIG = ("M1", "M2", "REF")                        # the damage numbers drawn larger (a number on us: 550-750 violet px)
PET = ("K1", "K2", "K3", "K4", "A1", "A2")        # a pet drinks
LIVE = ("live", "hit", "tentative")
_B = {}


def box(k):
    if k not in _B:
        d = json.loads((TL.ROOT / "assets/mcw/mobs" / str(k) / "mob.json").read_text(encoding="utf-8"))
        f = (d["frames"].get("stand") or d["frames"].get("fly") or d["frames"].get("move"))[0]
        _B[k] = (*f["lt"], *f["rb"])
    return _B[k]


def who_on(T, me, mobs, a, b, below=BELOW_PX):
    kinds = {}
    for i in range(int(np.searchsorted(T, a)), min(len(T), int(np.searchsorted(T, b)) + 1)):
        x, y = me[i]
        if not np.isfinite(x):
            continue
        for m in mobs[i]:
            if m[5] not in LIVE:
                continue
            l, t, r, _ = box(int(m[1]))
            if m[2] + l - 12 <= x <= m[2] + r + 12 and m[3] + t - 12 <= y <= m[3] + below:
                kinds.setdefault(int(m[1]), set()).add(m[0])
    return kinds


def load(s):
    """T, me, mobs, hits [(t, size)], texts [(t, size, violet or None)], level, whether the whole capture was read for text"""
    f = OUT / f"text_{s}.json"
    if s in OLD or s.startswith("bot"):
        n = OLD.get(s, s)
        src = L.source(n)
        T, me, mobs, hmax = src.T, src.me, src.mobs, src.hp_max
        hits = [(h["t"], h["size"]) for h in L.hits_of(src)[0]]
        g = next((p for p in (U / "damage/d5/touch" / f"purple_{n}.json", U / "damage/d6/live" / f"purple_{n}.json", U / "damage/hits" / f"purple_{n}.json") if p.exists()), None)
        old = [(e["t"], e["size"], e.get("violet")) for e in json.loads(g.read_text(encoding="utf-8"))["events"]] if g else []
    else:
        c = Cap(IDS[s])
        T, me, mobs, hmax, old = c.T, c.me, c.mobs, c.hp_max, []
        q = U / "rest/s/cache" / f"{s}.pkl"
        if q.exists():
            d = pickle.loads(q.read_bytes())
            hits = [(h["t"], h["size"]) for h in d["hits"]]
            z = json.loads((U / "rest/s" / f"purple_{s}.json").read_text(encoding="utf-8"))["rows"]
            for k in range(2, len(z)):
                if z[k][1] >= 60 and z[k - 1][1] < 60 and min(z[k - 1][1], z[k - 2][1]) < 40 and z[k][0] - z[k - 1][0] < 0.2 and not (old and z[k][0] - old[-1][0] < 0.3):
                    w = [r for r in z[k:k + 7] if r[0] - z[k][0] <= 0.3]
                    old.append((z[k][0], max(r[1] for r in w), max(r[2] for r in w)))
        else:
            import threat_lib as tl
            pr = lambda ks: sorted(p[0] for k in ks for p in c.pr.get(k, []))  # noqa: E731
            use = {"H2": (("delete",), ()), "STAR": (("delete",), ())}.get(s, (("delete", "insert"), ("2",)))
            hits = [(h["t"], h["size"]) for h in tl.hp_falls(T, c.hp, c.hp_max, pr(use[0]), pr(use[1]))[0]]
    full = f.exists()
    text = [(e["t"], e["size"], e["violet"]) for e in json.loads(f.read_text(encoding="utf-8"))["events"]] if full else old
    whole = full or s in OLD or s.startswith("bot")
    return np.asarray(T), filled(np.asarray(T), np.asarray(me, float), 0.3), mobs, hits, text, hmax, whole


def level_of(s, hmax, i):
    m = hmax[min(i, len(hmax) - 1)] or next(q for q in hmax if q)
    return {1210: "BZ33", 1232: "BZ34", 510: "JJ13", 532: "NZ14" if s in ("N5",) else "JJ14", 554: "NZ15" if s == "H2" else "JJ15"}[int(m)]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--more", action="store_true")
    ap.add_argument("--below", type=int, default=BELOW_PX)
    ap.add_argument("--to", type=Path, default=OUT)
    a = ap.parse_args()
    below, to = a.below, a.to
    if (to / "hits.json").exists():
        sys.exit(f"{to / 'hits.json'} is there already")
    more = [e for e in json.loads((OUT.parent / "s5" / "contacts" / "more_all.json").read_text(encoding="utf-8")) if e["miss"]] if a.more else []
    rows, gaps, note = [], [], {}
    names = [n for n in list(IDS) + list(L.BOT) if n != "bot-d4" or True]
    for s in names:
        try:
            T, me, mobs, hits, text, hmax, whole = load(s)
            text = sorted(text + [(e["t"], e["size"], e["violet"]) for e in more if e["s"] == s]) if more else text
        except Exception as e:  # noqa: BLE001
            note[s] = f"not loaded: {e!r}"[:160]
            continue
        used, cnt, mine = {}, [], []
        for t, size in hits:
            k = [j for j, e in enumerate(text) if 0.15 <= t - e[0] <= 0.8 and j not in used and e[1] < 800 and (e[2] is None or e[2] < (760 if s in BIG and (OUT / f'text_{s}.json').exists() else 500))]
            e = text[k[-1]] if k else None
            if k:
                used[k[-1]] = 1
            a, b = (e[0] - 0.10, e[0] + 0.05) if e else (t - 0.55, t - 0.35)
            mine.append(dict(s=s, t=float(e[0] if e else t - 0.45), what="hit", size=float(size), text=bool(e), px=e and e[1], violet=e and e[2], kinds=who_on(T, me, mobs, a, b, below), hud=float(t)))
        for j, e in enumerate(text):
            if j in used or any(0 <= t - e[0] <= 1.0 for t, _ in hits):
                continue
            full = (OUT / f"text_{s}.json").exists()
            if full and s in PET and 200 <= e[2] < 460 and e[1] < 700:      # a clear number with no HP fall of its own: the pet's potion came in the same reading
                mine.append(dict(s=s, t=float(e[0]), what="hit", size=0.0, text=True, px=e[1], violet=e[2], kinds=who_on(T, me, mobs, e[0] - 0.10, e[0] + 0.05, below), hud=None))
            elif (e[2] >= 200 and (e[1] >= 700 or e[2] >= (300 if s in BIG else 460))) if full else (e[1] >= 800 or (e[2] or 0) >= 500):
                mine.append(dict(s=s, t=float(e[0]), what="miss", size=0.0, text=True, px=e[1], violet=e[2], kinds=who_on(T, me, mobs, e[0] - 0.10, e[0] + 0.05, below), hud=None))
        mine.sort(key=lambda r: r["t"])
        last = -9
        for r in mine:
            if r["t"] - last < 0.9 and r["hud"] is None:
                continue
            r["who"] = level_of(s, hmax, int(np.searchsorted(T, r["t"])))
            r["kind"] = next(iter(r["kinds"])) if len(r["kinds"]) == 1 else "two" if r["kinds"] else "none"
            r["whole"] = whole
            r["kinds"] = {k: len(v) for k, v in r["kinds"].items()}
            if r["text"] and cnt and cnt[-1]["text"]:
                gaps.append((s, cnt[-1]["what"], r["what"], round(r["t"] - cnt[-1]["t"], 3), cnt[-1]["kind"], r["kind"]))
            last = r["t"]
            cnt.append(r)
            rows.append(r)
        other = sum(1 for j, e in enumerate(text) if j not in used and 500 <= e[1] < 800 and e[2] is None)
        note[s] = dict(hits=len(hits), with_text=sum(r["text"] for r in cnt if r["what"] == "hit"), miss=sum(r["what"] == "miss" for r in cnt), kinds=dict(Counter(str(r["kind"]) for r in cnt)), whole=whole,
                       doubtful_500_800=other)
        print(f"{s:9s}", note[s], flush=True)
    dam = defaultdict(list)
    for r in rows:
        if r["what"] == "hit" and isinstance(r["kind"], int) and r["s"] not in ("A1", "A2") and r["size"] > 0:
            dam[r["who"], r["kind"]].append(r)
    print("\n== 1. THE DAMAGE OF A HIT: seen against calculated")
    D = []
    for (w, k), v in sorted(dam.items()):
        st = TL.stats(w)
        lo, hi, mean = TL.rng_(st, k)
        z = np.array([r["size"] for r in v])
        out = [(r["s"], round(r["t"], 1), r["size"], r["text"]) for r in v if not lo <= r["size"] <= hi]
        D.append(dict(who=w, kind=TL.mob(k)["name"], n=len(z), seen=[float(z.min()), float(np.median(z)), float(z.max()), float(z.mean())], calculated=[lo, hi, mean], outside=out))
        print(f"  {w} {TL.mob(k)['name']:18s} n {len(z):4d} seen {z.min():.0f} / {np.median(z):.0f} / {z.max():.0f} mean {z.mean():.1f}   calculated {lo}-{hi} mean {mean:.1f}   today's 1.15 x PAD "
              f"{1.15 * TL.mob(k)['PADamage']:.0f}   outside {len(out)} {out[:6]}")
    print("\n== 2. A TOUCH IS A HIT: hits with a text / (those + MISSes), whole captures only")
    ch = defaultdict(lambda: [0, 0])
    for r in rows:
        if r["whole"] and r["text"]:
            ch[r["who"], r["kind"]][0 if r["what"] == "hit" else 1] += 1
    C = []
    for (w, k), (h, m) in sorted(ch.items(), key=str):
        a, b = TL.wilson(h, h + m)
        q = TL.chance(TL.stats(w), k) if isinstance(k, int) else None
        C.append(dict(who=w, kind=TL.mob(k)["name"] if q is not None else k, hits=h, misses=m, share=h / (h + m), ci=[a, b], calculated=q))
        print(f"  {w} {C[-1]['kind']:18s} hits {h:3d} MISS {m:3d}  {100 * h / (h + m):5.1f} % [{100 * a:.0f}-{100 * b:.0f}]" + (f"   calculated {100 * q:.1f} %  (without the + 8 %: {100 * TL.chance(TL.stats(w), k, False):.1f})" if q is not None else ""))
    print("  pooled by character: hits seen against the sum of the calculated chances")
    for w in ("BZ", "JJ", "NZ"):
        q = [c for c in C if c["who"].startswith(w) and c["calculated"] is not None]
        n, h = sum(c["hits"] + c["misses"] for c in q), sum(c["hits"] for c in q)
        if not n:
            continue
        for lab, fl in (("with the + 8 %", True), ("without it", False)):
            p = [(c["hits"] + c["misses"], TL.chance(TL.stats(c["who"]), next(k for (a, k) in ch if a == c["who"] and isinstance(k, int) and TL.mob(k)["name"] == c["kind"]), fl)) for c in q]
            e, sd = sum(a * b for a, b in p), sum(a * b * (1 - b) for a, b in p) ** 0.5
            print(f"    {w}: touches {n}, hits {h} = {100 * h / n:.1f} %; calculated {lab} {e:.1f} = {100 * e / n:.1f} %  ({(h - e) / sd:+.1f} sd)")
    print("\n== 6. FROM ONE COUNTED TOUCH TO THE NEXT, s")
    for a in ("hit", "miss"):
        for b in ("hit", "miss"):
            g = np.sort([q[3] for q in gaps if q[1] == a and q[2] == b and q[3] < 4])
            if len(g):
                print(f"  {a} -> {b}: n {len(g)} under 4 s; the least {np.round(g[:8], 2)}; under 1.45 s {sum(g < 1.45)}, 1.45-1.60 {sum((g >= 1.45) & (g < 1.6))}, 1.6-2.0 {sum((g >= 1.6) & (g < 2))}, 2-4 {sum(g >= 2)}")
    for n, v in (("hits", rows), ("damage", D), ("chance", C), ("gaps", gaps), ("sources", note)):
        to.mkdir(parents=True, exist_ok=True)
        (to / f"{n}.json").write_text(json.dumps(v, default=float, indent=0), encoding="utf-8")


if __name__ == "__main__":
    main()
