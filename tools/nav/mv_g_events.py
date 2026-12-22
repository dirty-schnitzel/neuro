"""Movement plan, measurement G: the events that break a prediction, found WITHOUT the forward model (from HP, the
tracker's feet and the keys), each with the frame where the picture first shows it.

  knockbacks(tr)   every HP fall that is not our own Booster (-30 at its key). The HUD shows the fall 0.25-0.7 s after the
                   throw, so the onset is the first frame in [HP - 0.75 s, HP + 0.1 s] where the feet's speed breaks: up by
                   > 100 px/s against gravity with no jump key-down behind it, or sideways by > 100 px/s in the air,
                   or a landing-free sideways push against no key. None found: `on` None (a hit with no throw seen).
  ignored(tr)      a jump key-down standing with no take-off within 0.15 s, by why (a swing running, at a rope's top,
                   unexplained); a walk key held >= 0.3 s with no motion (a swing running, a wall, unexplained)
  missed(tr)       up down in the air while the feet cross a rope's x (within 24 px, inside its height) and no rope
                   caught before the landing

    python tools/nav/mv_g_events.py [CAP ...]     -> <out>/G/events_<cap>.json and a print of the cases
"""
import json
import sys

import numpy as np

from mv_g_model import A, OUT, R, S, Track1


def slope(T, v, a, b):
    t, x = T[a:b], v[a:b]
    ok = np.isfinite(x)
    if ok.sum() < 3:
        return None
    t, x = t[ok] - t[ok].mean(), x[ok]
    return float((t * x).sum() / (t * t).sum())


def knockbacks(tr):
    c, T, me, pl = tr.c, tr.T, tr.me, tr.place
    out = []
    downs = [a for a, _ in c.pr["shift"]]
    for mid, show, size, h in c.hpch:
        if size >= 0:
            continue
        if abs(size + 30) < 4 and any(-0.05 < show - t < 1.7 for t in c.buff["booster"]):
            continue
        i0, i1 = np.searchsorted(T, show - 0.75), np.searchsorted(T, show + 0.1)
        on, how, hole = None, "", 0.0
        rope = [int(pl[k]) for k in range(int(i0), int(i1)) if pl[k] >= 0]
        for k in range(int(i0), int(i1)):
            pre = [q for q in range(k - 1, max(0, k - 8), -1) if pl[q] >= 0][:4][::-1]
            post = [q for q in range(k, min(tr.n, k + 22)) if pl[q] >= 0][:4]
            if len(pre) < 4 or len(post) < 4 or pre[-1] != k - 1 or T[post[-1]] - T[post[0]] > 0.12:
                continue
            (x0, y0, t0), (x1, y1, t1) = [(slope(T, me[:, 0], q[0], q[-1] + 1), slope(T, me[:, 1], q[0], q[-1] + 1),
                                           float(np.mean(T[q]))) for q in (pre, post)]
            if None in (x0, y0, x1, y1):
                continue
            gone = float(T[post[0]] - T[pre[-1]])
            jump = any(-0.05 < T[k] - tr.lag - d < 0.12 + gone for d in downs)
            was_air = pl[pre[-1]] == A and pl[pre[-2]] == A
            exp = min(670.0, y0 + 1947.0 * (t1 - t0)) if was_air else 0.0
            if pl[pre[-1]] == R or any(pl[q] == R for q in range(k, min(tr.n, k + 9))):
                continue                                     # leaving or catching a rope, not a throw
            if not jump and pl[post[1]] == A and y1 - exp < -130 and y1 < -60:
                on, how = k, "thrown up"
            elif was_air and pl[post[0]] in (A, R) and abs(x1 - x0) > 110 and pl[post[1]] == A:
                on, how = k, "turned in the air"
            elif gone > 0.04 and pl[post[0]] in (S, A) and abs(x1 - x0) > 150 and not (jump and pl[post[1]] == A):
                on, how = k, "turned while hidden"
            if on is not None:
                hole = gone
                break
        if on is None:
            how = "on a rope: no throw" if rope and np.mean(np.array(rope) == R) > 0.5 else "none seen"
        out.append(dict(t=float(T[on]) if on is not None else None, hp_t=float(show), size=float(size), how=how, hole=hole,
                        frame=None if on is None else int(on), place=int(pl[h])))
    return out


def ignored(tr):
    c, T, me, pl = tr.c, tr.T, tr.me, tr.place
    out = []
    for d, u in c.pr["shift"]:
        i = c.at(d + tr.lag)
        if i + 12 >= tr.n or not (pl[i - 1:i + 2] == S).all() or not (pl[i:i + 10] == S).all():
            continue
        k = i
        while k > 0 and pl[k] == S and T[i] - T[k] < 0.12:
            k -= 1
        why = "swing" if tr.pinned(d) or tr.pinned(d - 0.01) else "rope top" if pl[k] == R else "unexplained"
        out.append(dict(kind="jump", why=why, t=float(d + tr.lag), keys="down" if c.held(d, "down") else ""))
    for k, s in (("left", -1), ("right", 1)):
        for a, b in c.pr.get(k, []):
            i, j = c.at(a + tr.lag + 0.07), c.at(b + tr.lag)
            q = i
            while q < j:                       # each stretch of standing still for 0.3 s under the held key
                e = q
                while e < j and pl[e] == S and np.isfinite(me[e, 0]) and abs(me[e, 0] - me[q, 0]) <= 1:
                    e += 1
                if e < tr.n and T[e] - T[q] >= 0.3 and not c.held(T[q], "right" if s < 0 else "left"):
                    m = (T[q] + T[e]) / 2 - tr.lag
                    x = me[q, 0]
                    nd = tr.byid.get(int(tr.node[q]))
                    end = nd is not None and min(abs(x - nd[1]), abs(x - nd[2])) < 30
                    why = "swing" if tr.pinned(m) or tr.pinned(T[q] - tr.lag + 0.05) else \
                        "floor's end / wall" if end else "unexplained"
                    out.append(dict(kind="walk", why=why, t=float(T[q]), dur=float(T[e] - T[q])))
                q = max(e, q + 1)
    return out


def missed(tr):
    """flights with up down inside a rope's reach and height, falling, and no catch in that flight."""
    c, T, me, pl = tr.c, tr.T, tr.me, tr.place
    out, i, n = [], 1, tr.n
    # flying past a rope with up down, the tracker says `rope` for a few frames (its 7 px + the key): not a catch
    pl = pl.copy()
    e = np.flatnonzero(np.diff(np.concatenate([[0], (pl == R).astype(int), [0]])))
    for p, q in zip(e[::2], e[1::2]):
        v = me[p:q, 1]
        if q - p <= 6 and q < n and pl[q] == A and p > 0 and pl[p - 1] in (A, -1):
            pl[p:q] = A
    caught = left = 0
    while i < n - 1:
        if pl[i] != A or pl[i - 1] == A:
            i += 1
            continue
        a = i
        while i < n - 1 and pl[i] in (A, -1):
            i += 1
        b = i
        near, first, best = None, None, 1e9
        for k in range(a + 2, b):
            if not np.isfinite(me[k, 0]) or not c.held(T[k] - tr.lag, "up"):
                continue
            for r in tr.ropes:
                if r[1] <= me[k, 1] - 5 <= r[2] + 3 and abs(me[k, 0] - 1 - r[0]) <= 24:
                    dx = abs(me[k, 0] - 1 - r[0])
                    if dx < best:
                        best = dx
                    if first is None:
                        first, near = k, r
        if pl[b] == R:
            caught += 1
            continue
        if any(pl[q] == R for q in range(max(0, a - 6), a)) and (slope(T, me[:, 1], a, a + 7) or 0) > -330:
            left += first is not None                         # leapt off a rope (half a jump's speed) with up still down: no try
            continue
        if first is not None:
            vy = slope(T, me[:, 1], first - 2, first + 2) or 0.0
            up = [(x - T[first] + tr.lag, y - T[first] + tr.lag) for x, y in c.pr["up"]
                  if x <= T[b] and y >= T[a] - 0.1]
            fall = [k for k in range(a, b) if np.isfinite(me[k, 0]) and c.held(T[k] - tr.lag, "up")
                    and near[1] <= me[k, 1] - 5 <= near[2] and abs(me[k, 0] - 1 - near[0]) <= 24
                    and (slope(T, me[:, 1], k - 2, k + 2) or -1) >= 0]
            pin = [tr.pinned(T[k] - tr.lag) for k in fall]
            why = ("passed or let go before the apex" if not fall else "a swing running" if all(pin) else "in reach, falling")
            out.append(dict(t=float(T[first]), dx=float(best), vy=round(vy), why=why, land=int(pl[b]),
                            ti=float(T[b]), up=[[round(float(x), 2), round(float(y), 2)] for x, y in up]))
    return out, caught, left


def main():
    from collections import Counter
    for s in sys.argv[1:] or ["REF", "JJ2"]:
        tr = Track1(s)
        kb, ig, (mi, ca, le) = knockbacks(tr), ignored(tr), missed(tr)
        print(f"== {s}: hits {len(kb)}, throws seen {sum(k['t'] is not None for k in kb)}",
              Counter(k["how"] for k in kb), "HP shown after the throw s:",
              np.round(np.percentile([k["hp_t"] - k["t"] for k in kb if k["t"]] or [0], [0, 10, 50, 90, 100]), 2))
        print("   hits with no throw:", [(round(k["hp_t"], 2), k["size"], k["place"]) for k in kb if not k["t"]])
        print("   ignored:", Counter((k["kind"], k["why"]) for k in ig))
        print("   unexplained:", [(k["kind"], round(k["t"], 2), round(k.get("dur", 0), 2)) for k in ig
                                  if k["why"] == "unexplained"][:40])
        print(f"   caught from the air {ca}, leapt off with up down {le}, missed {len(mi)}", Counter(k["why"] for k in mi))
        for k in mi[:30]:
            print("      ", {a: (round(b, 2) if isinstance(b, float) else b) for a, b in k.items()})
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f"events_{s}.json").write_text(json.dumps(dict(knock=kb, ignored=ig, missed=mi, caught=ca), indent=1),
                                              encoding="utf-8")


if __name__ == "__main__":
    main()
