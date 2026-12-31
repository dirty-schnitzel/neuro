"""PLAN-utility step 5 (Rest), measurement H: per stop, what it ended on, the way to it, the start after it. Needs rest_h_stops.py.

    python tools/brain/rest_h_more.py               # -> <rest\\h>\\more.json + more.txt

  avail     a live mob within the reach sideways and in height: standing -130..+80 px of our feet; on a rope from 130 px over the
            rope's top to 80 px under its foot (the floors it joins). Holes under 0.5 s are bridged.
  arrivals  how often avail went from false (0.5 s or more) to true inside the stop, more than 1.5 s before its end = mobs that came
            and were not answered; `there_s` = the seconds of the stop with one there, without the last 1.5 s
  ended     came = avail began in the last 1.5 s; there = it was true longer; none = not true at the first play key
  way       from the last cast's key to the stop's start: s, floors (floor changes in it), `rope_s` = from the last grab of the rested rope
            to the stop, `entry` = foot / top / side (where the rope was grabbed: within 40 px of an end's height, else side),
            `dir` = up / down from the grab to the resting place; `nearest` = the rank of this rope among the ropes by the walk |dx| at the
            last cast, only ropes that join the floor stood on then (top or foot within 60 px of it, x within its ends +- 30)
  used      grabs of that rope before in the capture / of all ropes
  after     first floor stood on after it: back = the floor stood on before it; `goes` = up / down / side leap; seconds to the first cast
"""
import bisect
import json

import numpy as np

import rest_h_stops as L

OUT = L.OUT


def avail(c, j, rope):
    i = min(j * 6, len(c["T"]) - 1)
    x, y = (rope[1], None) if rope else (c["lx"][i], c["ly"][i])
    lo, hi = (rope[2] - 130, rope[3] + 80) if rope else (y - 130, y + 80)
    return sum(m[5] in L.LIVE and abs(m[2] - x) <= c["reach"] and lo <= m[3] <= hi for m in c["mobs6"][j])


def bridge(f, k=5):
    f = f.copy()
    i = 0
    while i < len(f):
        if not f[i]:
            j = i
            while j < len(f) and not f[j]:
                j += 1
            if 0 < i and j < len(f) and j - i < k:
                f[i:j] = True
            i = j
        else:
            i += 1
    return f


def grabs(c):
    r = c["pl"] == c["P"]["ROPE"]
    g = np.flatnonzero(r[1:] & (~r[:-1] | (c["nd"][1:] != c["nd"][:-1]))) + 1
    out = []
    for i in g:                                              # a hole of under 0.3 s on the same rope is no new grab
        k = max(0, i - 18)
        if (c["pl"][k:i] == c["P"]["ROPE"]).any() and c["nd"][k:i][c["pl"][k:i] == c["P"]["ROPE"]][-1] == c["nd"][i]:
            continue
        out.append(int(i))
    return out


def joined(c, floor):
    if floor not in c["outl"]:
        return []
    ox, oy = c["outl"][floor]
    out = []
    for r in c["ropes"]:
        if ox.min() - 30 <= r[1] <= ox.max() + 30:
            fy = np.interp(r[1], ox, oy)
            if abs(r[2] - fy) <= 60 or abs(r[3] - fy) <= 60 or r[2] < fy < r[3] + 60:
                out.append(r)
    return out


def main():
    R = json.loads((OUT / "stops.json").read_text(encoding="utf-8"))
    res, txt = {}, []
    for s in L.NAMES:
        c = L.load(s)
        G = grabs(c)
        for r in [q for q in R if q["cap"] == s]:
            a, b = r["t"], r["t"] + r["s"]
            rope = c["ropeof"].get(r["node"]) if r["place"] == "rope" else None
            j0, j1 = np.searchsorted(c["t6"], a), min(np.searchsorted(c["t6"], b), len(c["t6"]) - 1)
            f = np.array([avail(c, j, rope) for j in range(max(0, j0 - 100), j1 + 1)])
            g = bridge(f > 0)
            off = j0 - max(0, j0 - 100)
            now = bool(g[-3:].any())
            k = len(g) - 1
            while k > 0 and (g[k] or k > len(g) - 3):
                k -= 1
            ag = (len(g) - 1 - k) * 0.1 if now else 0.0
            inside = g[off:max(off, len(g) - 15)]
            m = dict(avail_share=round(float(g[off:].mean()), 2) if len(g) > off else None, avail0=int(f[off:off + 3].max()) if len(f) > off else 0,
                     there_s=round(float(inside.sum()) * 0.1, 1), arrivals=int((np.diff(inside.astype(int)) == 1).sum()),
                     age=round(ag, 1), ended="none" if not now else "came" if ag <= 1.5 else "there")
            i0 = L.ix(c, a)
            q = bisect.bisect_right(c["casts"], a + 0.1) - 1
            if q >= 0:
                tc = c["casts"][q]
                ic = L.ix(c, tc)
                fl = c["floor"][ic:i0 + 1]
                m["way_s"], m["way_floors"] = round(a - tc, 1), int((np.diff(fl) != 0).sum())
                m["cast_x"], m["floor_cast"] = round(float(c["lx"][ic])), int(c["floor"][ic])
                if rope:
                    J = joined(c, int(c["floor"][ic]))
                    d = sorted((abs(z[1] - c["lx"][ic]), z[0]) for z in J)
                    ids = [z[1] for z in d]
                    fy = c["ly"][ic]
                    up = [z[1] for z in d if c["ropeof"][z[1]][2] < fy - 60]
                    m.update(joined=len(ids), nearest=ids.index(r["node"]) + 1 if r["node"] in ids else None,
                             nearest_up=up.index(r["node"]) + 1 if r["node"] in up else None,
                             dx=round(abs(rope[1] - float(c["lx"][ic]))), dists=[round(float(z[0])) for z in d][:4])
            if rope:
                gg = [i for i in G if i <= i0 + 6 and c["nd"][i] == r["node"]]
                if gg:
                    i = gg[-1]
                    y = float(c["ly"][i])
                    m["rope_s"] = round(a - float(c["T"][i]), 2)
                    m["entry"] = "foot" if y > rope[3] - 40 else "top" if y < rope[2] + 40 else "side"
                    m["entry_y"] = [round(y - rope[2]), round(rope[3] - y)]
                    m["dir"] = "down" if r["y"] > y + 4 else "up" if r["y"] < y - 4 else "none"
                m["used"] = [len(gg) - 1, sum(i < i0 for i in G)]
            i1 = L.ix(c, b)
            nxt = next((i for i in range(i1, min(i1 + 900, len(c["T"]))) if c["pl"][i] == c["P"]["STAND"]), None)
            if nxt is not None and not (r["edge"] == "end"):
                m["floor_before"], m["floor_after"] = int(c["floor"][i0]), int(c["floor"][nxt])
                m["back"] = m["floor_before"] == m["floor_after"]
                if rope:
                    fa = c["outl"].get(m["floor_after"])
                    y1 = float(c["ly"][nxt])
                    m["goes"] = "up" if y1 < rope[2] + 25 else "down" if y1 > rope[3] - 25 else "between"
                    m["leap"] = next((round(t, 2) for t, k in r["next_keys"] if k == "shift"), None)
            m["first"] = r["next_keys"][0][1] if r["next_keys"] else None
            b1 = [(t, k) for t, k in r["next_keys"] if k in ("1", "2")]
            m["buffs10"] = [round(z["t"] - b, 1) for z in c["keys"] if z["down"] and z["key"] in ("1",) and b <= z["t"] < b + 10][:1] + \
                           [round(z["t"] - b, 1) for z in c["keys"] if z["down"] and z["key"] in ("2",) and b <= z["t"] < b + 10][:1] if b1 or True else []
            res[f"{s}#{r['n']}"] = m
            txt.append(f"{s:>3}#{r['n']:<2} {r['s']:6.1f} {r['place']:6} av0 {m['avail0']} sh {m['avail_share']} there {m['there_s']:6.1f} arr {m['arrivals']:2} end {m['ended']:5} {m['age']:5.1f} | way {m.get('way_s')} fl {m.get('way_floors')} "
                       + (f"rope {r['node']} rank {m.get('nearest')}/{m.get('joined')} up {m.get('nearest_up')} dx {m.get('dx')} of {m.get('dists')} grab->stop {m.get('rope_s')} {m.get('entry')} {m.get('entry_y')} {m.get('dir')} used {m['used']} | " if rope else "| ")
                       + f"{m['first']} back {m.get('back')} goes {m.get('goes')} leap {m.get('leap')} cast +{r['to_cast']} buffs {m['buffs10']}")
        print(s, "grabs", len(G), "at the end of the capture:", {k: v for k, v in dict(place=int(c["pl"][-30]), node=int(c["nd"][-30])).items()},
              "last key", round(float(c["T"][-1]) - max(k["t"] for k in c["keys"]), 1), "s before the end")
    (OUT / "more.json").write_text(json.dumps(res, indent=0), encoding="utf-8")
    (OUT / "more.txt").write_text("\n".join(txt), encoding="utf-8")
    print("\n".join(txt))


if __name__ == "__main__":
    main()
