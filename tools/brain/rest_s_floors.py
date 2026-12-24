"""Rest brief, part S, question 3: DO WALKING MOBS STAY ON THE FLOORS THEY SPAWN ON? And how far past a floor's ends do they reach?

    python tools/brain/rest_s_floors.py     -> rest/s/floors.json + a print

A mob's stand = 10 or more live frames in a row (every frame's record) with its feet within 3 px of one floor (graph floors, joined
chains one). own = a floor with a spawn point of its kind; other = none of its kind there (kind misread, knocked or dropped there).
changes = one track standing on two floors, by the kind of way. past = how far sideways beyond the floor's ends its feet were in the air.
"""
import collections

from rest_s_lib import MCW, NAMES, OUT, json, load, names, np
from rest_s_mobs import info
from rest_s_ropes import LIVE
from neuro.track.graph import Graph

N = names()
out = {}
for s in NAMES:
    d = load(s)
    if s == "SP":
        continue
    T, g = d["T"], Graph.for_map(d["map"], MCW, edges=False)
    sp = collections.defaultdict(set)
    for k, n in zip(g.spawn_kind, g.spawn_node):
        sp[int(g.floor_of([n])[0])].add(int(k))
    tr = collections.defaultdict(list)
    for i, ms in enumerate(d["mobs"]):
        for m in ms:
            if m[5] in LIVE and m[2] is not None and m[4] and m[4] > 0 and not info(m[1])["fly"]:
                tr[m[0]].append((i, m[1], m[2], m[3], m[4]))
    own = oth = 0
    odd, ch, past = collections.Counter(), [], []
    for id_, v in tr.items():
        a = np.array(v, float)
        fl = g.floor_of(a[:, 4].astype(int))
        off = g.surface_y(a[:, 4].astype(int), a[:, 2]) - a[:, 3]
        st = np.abs(off) <= 3
        seq, j = [], 0
        while j < len(a):
            e = j
            while e + 1 < len(a) and st[e + 1] and fl[e + 1] == fl[j]:
                e += 1
            if st[j] and e - j >= 9:
                k = int(a[j, 1])
                if k in sp[int(fl[j])]:
                    own += e - j + 1
                else:
                    oth += e - j + 1
                    odd[N[k], int(g.ids[np.flatnonzero(g.floor == fl[j])[0]]), "a floor with spawns" if sp[int(fl[j])] else "no spawn"] += e - j + 1
                if seq and seq[-1][0] != fl[j]:
                    ch.append((N[k], round(float(T[int(a[j, 0])]), 1), id_, int(a[seq[-1][1], 4]), int(a[j, 4]), round(float(a[j, 3] - a[seq[-1][1], 3])),
                               round(float(T[int(a[j, 0])] - T[int(a[seq[-1][1], 0])]), 2)))
                seq.append((fl[j], e))
            j = e + 1
    out[s] = dict(own=own, other=oth, odd=[[*k, v] for k, v in odd.most_common()], changes=ch)
    print(s, "stand frames on a floor with its kind's spawn", own, "on another", oth, f"({100 * oth / max(own + oth, 1):.2f} %)", odd.most_common(8))
    print("   floor changes in one track", len(ch), "of", len(tr), "tracks:", ch[:14])
(OUT / "floors.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
