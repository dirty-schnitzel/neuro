"""Rest brief, part S, question 5: HOW A LIVE BOT WOULD NOTICE A HIT. K1-K4 (a pet that drinks) and N5 (none).

    python tools/brain/rest_s_notice.py     -> rest/s/notice.json + a print

The hits (truth): the purple number drawn over us (rest_s_purple.py: an event = 60 px or more after under 40, 0.1 s before) with a number's violet top half (150 px or more: our own pink critical
numbers over a mob beside us have none; 21 of 21 such false events fell out, 284 of 287 hits' numbers stayed), AND the hits of the
movement plan (HP falls + the falls the pet's potion hid). Both lists are joined when a number starts 0-1.0 s before the HP change.
touch = the number's first frame (it is drawn at the touch), else the fall - 0.43 s.
Signals, each at the first frame a live bot could read it:
  a  HP falls (any size but Claw Booster's 30 within 1.7 s of key 2)
  b  HP or MP rises by 20 or more with no press of a potion key in the 1.5 s before
  c  our body thrown: mv_g_events.knockbacks' test (speed breaks with no key behind it)
  d  an HP / MP potion slot's count falls with no press of its key in the 1.5 s before
  e  the purple number itself; e+ = number or MISS (a touch that cost nothing)
False = a signal with no touch 1.2 s before .. 0.1 s after it, a minute of the capture (a-d); for e only the frames read count: the rests and
the 12 random stretches of 8 s a capture (rest_s_purple.py), which also show the touches no HP change tells of.
"""
import collections

from rest_s_lib import OUT, json, load, np
import mv_i0_card as I
from rest_s_ropes import real_hits

HPKEY, MPKEY = ("delete", "insert"), ("end", "home")


def events(s):
    """[(t, size, violet, 'number' / 'miss' / 'small')] of the purple text"""
    z = json.loads((OUT / f"purple_{s}.json").read_text(encoding="utf-8"))["rows"]
    ev = []
    for k in range(2, len(z)):
        t, v, _ = z[k]
        if v >= 60 and z[k - 1][1] < 60 and (z[k - 1][1] < 40 or z[k - 2][1] < 40) and t - z[k - 1][0] < 0.2:
            w = [q for q in z[k:k + 7] if q[0] - t <= 0.3]
            a, b = max(q[1] for q in w), max(q[2] for q in w)
            if ev and t - ev[-1][0] < 0.3:
                continue
            ev.append((t, a, b, "miss" if a >= 800 or b >= 500 else "number" if b >= 150 else "small"))
    return ev


def throws(s):
    """times of the knockback test's answers over the whole capture (its window moved in steps), none where a hit is asked for"""
    f = OUT / "cache" / f"throws_{s}.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    I.register(s)
    import mv_g_events as GE
    from mv_g_model import Track1
    tr = Track1(s)
    tr.c.hpch = [(t, t, -1.0, int(np.searchsorted(tr.T, t))) for t in np.arange(tr.T[0] + 1, tr.T[-1] - 1, 0.8)]
    out = sorted({k["t"] for k in GE.knockbacks(tr) if k["t"] is not None})
    f.write_text(json.dumps(out), encoding="utf-8")
    return out


def main():
    out = {}
    pool = collections.defaultdict(list)
    for s in ("K1", "K2", "K3", "K4", "N5"):
        d = load(s)
        T = d["T"]
        ev = events(s)
        hits, used, only = [], set(), []
        for h in real_hits(d):
            k = [e for e in ev if h["t"] - 1.0 <= e[0] <= h["t"] + 0.05 and e[0] not in used and e[3] == "number"]
            if k:
                used.add(k[-1][0])
            hits.append(dict(fall=h["t"], size=h["size"], num=k[-1][0] if k else None, touch=k[-1][0] if k else h["t"] - 0.43))
        lone = [e for e in ev if e[0] not in used]
        numbers = [e[0] for e in lone if e[3] == "number"]
        miss = [e[0] for e in lone if e[3] == "miss"]
        W = [w for w in json.loads((OUT / f"purple_{s}.json").read_text(encoding="utf-8"))["pieces"]]
        part = {k: [w for w in W if w[2] == k] for k in ("rest", "sample")}
        secs = {k: sum(b - a for a, b, _ in v) for k, v in part.items()}
        inn = lambda t, k: any(a <= t <= b for a, b, _ in part[k])  # noqa: E731
        pr = d["pr"]
        near = lambda t, keys, w=1.5: any(t - w <= p[0] <= t + 0.05 for k in keys for p in pr.get(k, []))  # noqa: E731
        hp, mp = d["hp"], d["mp"]
        step = lambda v: [(float(T[i]), float(v[i] - v[i - 1])) for i in np.flatnonzero(np.abs(np.diff(np.nan_to_num(v))) > 0) + 1 if np.isfinite(v[i]) and np.isfinite(v[i - 1])]  # noqa: E731
        H, M = step(hp), step(mp)
        sig = dict(a=[t for t, v in H if v < 0 and not (abs(v + 30) < 4 and near(t, ("2",), 1.7))],
                   b=[t for t, v in H + M if v >= 20 and not near(t, HPKEY + MPKEY)],
                   c=throws(s), e=[e[0] for e in ev if e[3] == "number"], e_miss=[e[0] for e in ev if e[3] != "small"])
        sig["d"] = [t for (k, item), ts in I.drunk(s).items() for t in ts if not near(t, (k,))]
        sig["a|b"] = sig["a"] + sig["b"]
        sig["a|d"] = sig["a"] + sig["d"]
        sig["a|c"] = sig["a"] + sig["c"]
        sig["a|e"] = sig["a"] + sig["e"]
        sig = {k: np.sort(np.array(v, float)) for k, v in sig.items()}
        tt = np.array(sorted([h["touch"] for h in hits] + miss + numbers))
        mins = (T[-1] - T[0]) / 60
        r = dict(hits=len(hits), with_number=sum(h["num"] is not None for h in hits), lone_numbers=numbers, misses=miss, minutes=mins,
                 number_to_fall=[h["fall"] - h["num"] for h in hits if h["num"] is not None])
        for k, v in sig.items():
            lag = [next((float(q - h["touch"]) for q in v if h["touch"] - 0.06 <= q), 99.0) for h in hits]
            r[k] = dict(n=len(v), in01=sum(x <= 0.1 for x in lag), in05=sum(x <= 0.5 for x in lag), in1=sum(x <= 1.0 for x in lag), lag=lag,
                        false=int(sum(not ((tt >= q - 1.2) & (tt <= q + 0.1)).any() for q in v)))
            pool[k].append((r[k]["in01"], r[k]["in05"], r[k]["in1"], len(hits), r[k]["false"], mins))
        r["read"] = {k: dict(s=secs[k], hits=sum(inn(h["touch"], k) for h in hits), miss=[t for t in miss if inn(t, k)], number_no_hit=[t for t in numbers if inn(t, k)],
                             signals={q: int(sum(inn(t, k) for t in sig[q])) for q in ("a", "b", "c", "d")}) for k in part}
        out[s] = r
        nf = np.array(r["number_to_fall"])
        print(f"{s}: hits {len(hits)}, number seen for {r['with_number']}, numbers with no hit {len(numbers)} {[round(x, 1) for x in numbers[:8]]}, MISS {len(miss)}, small {sum(e[3] == 'small' for e in ev)};"
              f" number -> HUD fall p10 p50 p90 {np.round(np.percentile(nf, [10, 50, 90]), 2) if len(nf) else ''}")
        print("    read:", {k: {a: (round(b) if a == "s" else b) for a, b in v.items()} for k, v in r["read"].items()})
        print("   ", {k: (r[k]["in01"], r[k]["in05"], r[k]["in1"], "false", r[k]["false"]) for k in sig})
    print("\nall: within 0.1 / 0.5 / 1 s of the touch, false a minute")
    for k, v in pool.items():
        a = np.array(v)
        q = a.sum(0)
        print(f"  {k:7s} {q[0]:.0f} {q[1]:.0f} {q[2]:.0f} of {q[3]:.0f} = {100 * q[2] / q[3]:.0f} %   false {q[4]:.0f} = {q[4] / q[5]:.2f} a minute")
    (OUT / "notice.json").write_text(json.dumps(out, default=float), encoding="utf-8")


if __name__ == "__main__":
    main()
