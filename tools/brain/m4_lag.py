"""PLAN-motor M4 amendment: a key sent to the second PC -> the bot's own look (30 a second) that shows its effect.

    python tools/brain/m4_lag_looks.py     (first: the looks' tables)
    python tools/brain/m4_lag.py           -> OUT/lag.json, OUT/hist_<rec>_<row>.png, the tables printed

OUT = F:\\dev\\maple-corpus\\work\\utility-plan\\m4-amend\\lag. Reads only m4_lag_looks.py's tables (no GPU, no game).
Times: a key's t is this PC's key hook (keys.jsonl, under 0.1 ms before forward writes it to the board); a look's t is
its frame's ARRIVAL on this PC. So every lag below = the whole path (board, USB, the second PC, the game, HDMI, the
card, this PC) + the wait for the next look (0-33 ms) + the game's own reaction.

Common definitions:
  a press        a key-down with the key not already down (an auto-repeat down is not a press).
  the look before  the last look at or before the key-down; it must be under 0.1 s old (else the press is left out).
  a swing running  the cast model of tools/brain/m3_grade.py over the attack presses (Lucky Seven `space` and the
                 plain throw `q`, both held = re-cast every SWING s while down): a cast starts at a press made after
                 the last swing's end, or at that end while the key is held; a swing lasts SWING s (Lucky Seven's
                 busy time 0.749 s, the events' rules; the plain throw taken as the same).
Rows:
  jump   `shift` presses, the look before shows us seen and `stand` (track/us.py on the graph), no swing running, neither
         `up` nor `down` held (a rope grab / a drop through) -> the first look after it with place `air`, within 0.6 s.
         Counted only when every look from the press to that one has us seen by our exact tag, and the flight peaks >= HOP_PX above the
         floor within 0.5 s (a smaller hop = a knock-back, listed apart); no air look in 0.6 s with every look seen =
         NO EFFECT, with a look unseen = not seen.
  cast   `space` presses, no swing running, the HUD's MP on the look before >= 8 (Lucky Seven's price) -> the first look
         after it whose MP is below the MP of the look before (looks with no MP read are skipped), within 0.8 s; the
         step = that look's MP less the last read MP before it (exactly -8 = clean). Split by the place before.
  walk   `left` / `right` presses with no other walk key down, the look before `stand`, our x still for the 0.2 s before
         (every look's x within 1 px of the look before's), no walk key event in the 0.3 s before and
         no jump key-down within 0.3 s, no swing running -> the first look with x moved >= 2 px the
         key's way from x0 and >= 2 px more on the next look (the walk is ~4 px a look), within 0.6 s.
  stop   a walk key's key-up after >= 0.4 s down, no other walk key down then, the look before `stand` and moving
         (|dx| >= 2 px from the look before it), no swing running -> the first look whose |dx| from the look before
         it is < 1 px, within 0.6 s.
  no effect   jump / cast presses meeting the row's conditions with no effect inside the window: listed with context.
  pauses      gaps of >= 30 s with no key event (down or up): their length and the rows above on the first keys after.
"""
import json
import pickle
import sys
from pathlib import Path

import cv2
import numpy as np

OUT = Path(r"F:\dev\maple-corpus\work\utility-plan\m4-amend\lag")
SWING = 0.749
ATTACK = ("space", "q")
WALK = ("left", "right")
PRICE = 8
HOP_PX = 30                 # a jump peaks ~60-75 px over its floor (these recordings); a knock-back hops ~20
WIN = {"jump": 0.6, "cast": 0.8, "walk": 0.6, "stop": 0.6}


def presses(keys):
    """key -> [(down, up | None)], auto-repeats dropped."""
    out, down = {}, {}
    for e in sorted(keys, key=lambda e: e["t"]):
        k = e["key"]
        if e["down"]:
            if k not in down:
                down[k] = e["t"]
        elif k in down:
            out.setdefault(k, []).append((down.pop(k), e["t"]))
    for k, t in down.items():
        out.setdefault(k, []).append((t, None))
    return {k: sorted(v) for k, v in out.items()}


def cast_starts(P):
    att = sorted(p for k in ATTACK for p in P.get(k, []))
    casts, until = [], -1e9
    for d, u in att:
        u = 1e9 if u is None else u
        if d >= until - 1e-9:
            t = d
        elif u > until:
            t = until
        else:
            continue
        while True:
            casts.append(t)
            until = t + SWING
            if not u > until:
                break
            t = until
    return np.array(sorted(casts))


class Looks:
    def __init__(self, L):
        self.L = L
        self.t = np.array([r["t"] for r in L])

    def before(self, t):
        i = int(np.searchsorted(self.t, t, "right")) - 1
        return i if i >= 0 and t - self.t[i] < 0.1 else None

    def after(self, t):
        return int(np.searchsorted(self.t, t, "right"))


def held_at(P, key, t):
    return any(d < t and (u is None or u > t) for d, u in P.get(key, []))


def stats(v):
    v = np.asarray(v, float)
    if not len(v):
        return {"n": 0}
    q = lambda p: round(float(np.percentile(v, p)) * 1000, 1)
    return {"n": int(len(v)), "min": round(v.min() * 1000, 1), "p5": q(5), "p10": q(10), "p50": q(50), "p90": q(90),
            "p95": q(95), "max": round(v.max() * 1000, 1), "p90-p10": round(q(90) - q(10), 1),
            "mean": round(float(v.mean()) * 1000, 1)}


def hist(v, path, title):
    v = np.asarray(v, float) * 1000
    W, H, pad = 900, 420, 50
    img = np.full((H, W, 3), 255, np.uint8)
    if len(v):
        lo, hi = 0.0, max(400.0, float(v.max()) + 20)
        b = np.arange(lo, hi + 1e-9, 8.33)                    # an eighth of... a 60 fps frame's half: 8.33 ms bins
        c, e = np.histogram(v, b)
        sx = (W - 2 * pad) / (hi - lo)
        sy = (H - 2 * pad) / max(1, c.max())
        for k in range(len(c)):
            x0, x1 = int(pad + (e[k] - lo) * sx), int(pad + (e[k + 1] - lo) * sx) - 1
            cv2.rectangle(img, (x0, H - pad), (x1, int(H - pad - c[k] * sy)), (180, 120, 40), -1)
        for ms in range(0, int(hi) + 1, 50):
            x = int(pad + (ms - lo) * sx)
            cv2.line(img, (x, H - pad), (x, H - pad + 5), (0, 0, 0), 1)
            cv2.putText(img, str(ms), (x - 10, H - pad + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 1)
        for p, col in ((10, (0, 160, 0)), (50, (0, 0, 220)), (90, (0, 160, 0))):
            x = int(pad + (np.percentile(v, p) - lo) * sx)
            cv2.line(img, (x, pad), (x, H - pad), col, 1)
    cv2.putText(img, title, (pad, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    cv2.putText(img, "ms after the key-down (8.3 ms bins; lines p10 / p50 / p90)", (pad, H - 8),
                cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 1)
    cv2.imwrite(str(path), img)


def analyse(name):
    d = pickle.loads((OUT / f"looks_{name}.pkl").read_bytes())
    L, keys = d["looks"], d["keys"]
    LK = Looks(L)
    P = presses(keys)
    casts = cast_starts(P)

    def swinging(t):
        i = int(np.searchsorted(casts, t, "left")) - 1         # casts strictly before t (a press's own cast is at t)
        return i >= 0 and t - casts[i] < SWING

    def ctx(i):
        r = L[i]
        return {"place": r["place"], "x": r["x"], "y": r["y"], "mp": r["mp"], "hp": r["hp"], "tag": r["tag"] is not None}

    held = lambda t: sorted(k for k in P if held_at(P, k, t))
    res = {"rows": {}, "skipped": {}, "no_effect": {}, "cases": {}}

    # ---- jump
    def hp_drop(i, t):
        """HP lost between the look before and the looks up to 0.6 s after t (None: no HP read)."""
        h0 = L[i]["hp"]
        hs = [L[k]["hp"][0] for k in range(i, LK.after(t + 0.6)) if L[k]["hp"] is not None]
        return None if h0 is None or not hs else h0[0] - min(hs)

    lag, cases, skip, none, hops, unseen = [], [], {}, [], [], []
    for dn, up in P.get("shift", []):
        i = LK.before(dn)
        why = None
        if i is None:
            why = "no look within 0.1 s before"
        elif not L[i]["seen"] or L[i]["place"] != "stand":
            why = f"not standing ({L[i]['place']})"
        elif swinging(dn):
            why = "a swing running"
        elif held_at(P, "up", dn) or held_at(P, "down", dn):
            why = "up / down held"
        if why:
            skip[why] = skip.get(why, 0) + 1
            continue
        j, hit, gap = LK.after(dn), None, False
        while j < len(L) and L[j]["t"] - dn <= WIN["jump"]:
            if L[j]["place"] == "air":
                hit = j
                break
            gap |= L[j]["place"] is None or L[j]["tag"] is None     # our exact tag, not a list box
            j += 1
        c = {"t": round(dn, 4), "look_before_age_ms": round((dn - L[i]["t"]) * 1000, 1), "n_before": L[i]["n"],
             "hp_drop": hp_drop(i, dn)}
        if hit is None:
            c.update(ctx(i), held=held(dn), up_after=None if up is None else round(up - dn, 3),
                     places_after=[L[k]["place"] for k in range(LK.after(dn), min(len(L), LK.after(dn) + 18))])
            c["class"] = "not seen" if gap else "no effect"
            (none if not gap else unseen).append(c)
        else:
            ys = [L[k]["y"] for k in range(hit, min(len(L), hit + 16)) if L[k]["y"] is not None]
            peak = round(L[i]["y"] - min(ys), 1)
            c.update(lag=round(L[hit]["t"] - dn, 4), n_air=L[hit]["n"], n_prev=L[hit - 1]["n"],
                     rise_px=None if L[hit]["y"] is None else round(L[i]["y"] - L[hit]["y"], 1), peak_px=peak)
            if gap:
                c["class"] = "take-off not seen (a look unseen before the first air look)"
                unseen.append(c)
            elif peak < HOP_PX:
                c["class"] = f"a hop under {HOP_PX} px, not a jump"
                hops.append(c)
            else:
                c["class"] = "jump"
                lag.append(L[hit]["t"] - dn)
        cases.append(c)
    res["jump_hops"], res["jump_unseen"] = hops, unseen
    res["rows"]["jump"], res["skipped"]["jump"], res["no_effect"]["jump"] = stats(lag), skip, none
    res["cases"]["jump"] = cases

    # ---- cast
    def mp_of(k):
        m = L[k]["mp"]
        return None if m is None else m[0]

    lag, cases, skip, none, by = [], [], {}, [], {}
    for dn, up in P.get("space", []):
        i = LK.before(dn)
        why = None
        if i is None:
            why = "no look within 0.1 s before"
        elif swinging(dn):
            why = "a swing running"
        else:
            k = i
            while k >= 0 and mp_of(k) is None and dn - L[k]["t"] < 0.5:
                k -= 1
            m0 = mp_of(k) if k >= 0 else None
            if m0 is None:
                why = "no MP read before"
            elif m0 < PRICE:
                why = "MP under the price"
        if why:
            skip[why] = skip.get(why, 0) + 1
            continue
        j, hit, last = LK.after(dn), None, m0
        while j < len(L) and L[j]["t"] - dn <= WIN["cast"]:
            m = mp_of(j)
            if m is not None:
                if m < last:                    # a step down from the last MP read (a potion's rise may come between)
                    hit = (j, m - last)
                    break
                last = m
            j += 1
        c = {"t": round(dn, 4), "place": L[i]["place"], "mp_before": m0, "held_s": None if up is None else round(up - dn, 3)}
        if hit is None:
            c.update(ctx(i), held=held(dn),
                     mp_after=[mp_of(k) for k in range(LK.after(dn), min(len(L), LK.after(dn) + 27))])
            none.append(c)
        else:
            lg = L[hit[0]]["t"] - dn
            c.update(lag=round(lg, 4), step=hit[1], n_step=L[hit[0]]["n"])
            lag.append(lg)
            by.setdefault(str(L[i]["place"]), []).append(lg)
            by.setdefault("step " + ("-8" if hit[1] == -PRICE else "other"), []).append(lg)
        cases.append(c)
    res["rows"]["cast"], res["skipped"]["cast"], res["no_effect"]["cast"] = stats(lag), skip, none
    res["rows"]["cast_by"] = {k: stats(v) for k, v in by.items()}
    res["cases"]["cast"] = cases

    # ---- walk start
    lag, skip, cases = [], {}, []
    wp = sorted((d_, u_, k) for k in WALK for d_, u_ in P.get(k, []))
    for dn, up, k in wp:
        i = LK.before(dn)
        other = [w for w in WALK if w != k and held_at(P, w, dn)]
        why = None
        if i is None:
            why = "no look within 0.1 s before"
        elif other:
            why = "the other walk key down"
        elif any(dn - 0.3 <= e["t"] < dn and e["key"] in WALK for e in keys):
            why = "a walk key event in the 0.3 s before (a slide, a turn)"
        elif any(abs(e["t"] - dn) <= 0.3 and e["key"] == "shift" and e["down"] for e in keys):
            why = "a jump key-down within 0.3 s"
        elif L[i]["place"] != "stand" or L[i]["x"] is None:
            why = "not standing"
        elif swinging(dn):
            why = "a swing running"
        else:
            k0 = i
            while k0 > 0 and dn - L[k0 - 1]["t"] <= 0.2:
                k0 -= 1
            xs = [L[q]["x"] for q in range(k0, i + 1)]
            if any(x is None for x in xs) or max(xs) - min(xs) > 1.0:
                why = "not still in the 0.2 s before"
        if why:
            skip[why] = skip.get(why, 0) + 1
            continue
        x0, j, hit = L[i]["x"], LK.after(dn), None
        while j < len(L) and L[j]["t"] - dn <= WIN["walk"]:
            sg = 1 if k == "right" else -1
            nx = next((L[q]["x"] for q in range(j + 1, min(len(L), j + 3)) if L[q]["x"] is not None), None)
            if L[j]["x"] is not None and sg * (L[j]["x"] - x0) >= 2 and nx is not None and sg * (nx - L[j]["x"]) >= 2:
                hit = j                         # moved 2 px the key's way, and on along it on the next look
                break
            j += 1
        c = {"t": round(dn, 4), "key": k, "held_s": None if up is None else round(up - dn, 3)}
        if hit is not None:
            c["lag"] = round(L[hit]["t"] - dn, 4)
            lag.append(L[hit]["t"] - dn)
        cases.append(c)
    res["rows"]["walk"], res["skipped"]["walk"], res["cases"]["walk"] = stats(lag), skip, cases
    res["no_effect"]["walk"] = [c for c in cases if "lag" not in c]

    # ---- walk stop
    lag, skip, cases = [], {}, []
    for dn, up, k in wp:
        if up is None:
            continue
        i = LK.before(up)
        other = [w for w in WALK if w != k and held_at(P, w, up + 1e-6)]
        why = None
        if up - dn < 0.4:
            why = "down under 0.4 s"
        elif i is None or i == 0:
            why = "no look within 0.1 s before"
        elif other:
            why = "the other walk key down"
        elif L[i]["place"] != "stand" or L[i]["x"] is None or L[i - 1]["x"] is None:
            why = "not standing"
        elif abs(L[i]["x"] - L[i - 1]["x"]) < 2:
            why = "not moving"
        elif swinging(up):
            why = "a swing running"
        if why:
            skip[why] = skip.get(why, 0) + 1
            continue
        j, hit = LK.after(up), None
        while j < len(L) and L[j]["t"] - up <= WIN["stop"]:
            if L[j]["x"] is not None and L[j - 1]["x"] is not None and abs(L[j]["x"] - L[j - 1]["x"]) < 1:
                hit = j
                break
            j += 1
        c = {"t": round(up, 4), "key": k}
        if hit is not None:
            c["lag"] = round(L[hit]["t"] - up, 4)
            lag.append(L[hit]["t"] - up)
        cases.append(c)
    res["rows"]["stop"], res["skipped"]["stop"], res["cases"]["stop"] = stats(lag), skip, cases
    res["no_effect"]["stop"] = [c for c in cases if "lag" not in c]

    # ---- pauses
    ts = sorted(e["t"] for e in keys)
    pauses = []
    look = {r: {c["t"]: c for c in res["cases"][r]} for r in ("jump", "cast", "walk")}
    for a, b in zip(ts, ts[1:]):
        if b - a >= 30:
            after = [e for e in sorted(keys, key=lambda e: e["t"]) if b <= e["t"] < b + 5 and e["down"]][:8]
            first = []
            for e in after:
                row = {"shift": "jump", "space": "cast", "left": "walk", "right": "walk"}.get(e["key"])
                c = look.get(row, {}).get(round(e["t"], 4)) if row else None
                first.append({"t": e["t"], "key": e["key"], "row": row,
                              "judged": None if c is None else ("lag %.0f ms" % (c["lag"] * 1000) if "lag" in c
                                                                 else "NO EFFECT")})
            i = LK.before(b)
            pauses.append({"from": a, "to": b, "s": round(b - a, 2), "keys_after": first,
                           "look_before_first": None if i is None else ctx(i)})
    res["pauses"] = pauses
    res["looks"] = {"n": len(L), "t": [L[0]["t"], L[-1]["t"]]}
    for r in ("jump", "cast", "walk", "stop"):
        hist([c["lag"] for c in res["cases"][r] if "lag" in c], OUT / f"hist_{name}_{r}.png",
             f"{name} {r}: n {res['rows'][r].get('n')}")
    return res


def main():
    allr = {}
    for name in ("rec1", "rec2"):
        r = analyse(name)
        allr[name] = r
        print(f"\n===== {name} looks {r['looks']}")
        for k, v in r["rows"].items():
            print(" ", k, v)
        print("  skipped", r["skipped"])
        for k, v in r["no_effect"].items():
            print(f"  no effect {k}: {len(v)}")
            for c in v[:40]:
                print("     ", {q: c[q] for q in c if q not in ("places_after", "mp_after")})
                if "places_after" in c:
                    print("        places after:", c["places_after"])
                if "mp_after" in c:
                    print("        mp after:", c["mp_after"])
        print("  pauses >= 30 s:")
        for p in r["pauses"]:
            print("    ", p["from"], "->", p["to"], p["s"], "s; first keys:", p["keys_after"])
            print("        look before the first:", p["look_before_first"])
    (OUT / "lag.json").write_text(json.dumps(allr, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
