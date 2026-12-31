"""Rest brief, part S: rest_s_purple.py's reading on REF (a host recording: BGR frames), every 3rd frame of all its hanging-still seconds on a rope.

    python tools/brain/rest_s_purple_ref.py [REF JJ2 ...]     -> rest/s/purple_hang_<name>.json: the events [(t, purple px, violet px, feet under the rope's top)]
"""
import ctypes
import sys

from rest_s_lib import MCW, OUT, json, load, np
from rest_s_ropes import still
import rest_s_sheet as S
import frames as F
from damage_hits_purple import text_counts
from keys_anatomy import stay_dir
from neuro.track.graph import Graph

ctypes.windll.kernel32.SetProcessAffinityMask(ctypes.c_void_p(-1), ctypes.c_size_t(0xF0))
for s in sys.argv[1:]:
    d = load(s)
    T, g = d["T"], Graph.for_map(d["map"], MCW, edges=False)
    run = stay_dir(d["cap"])[0]
    S.pic(d, 0)
    t, n = S._n[s]
    use = np.flatnonzero((d["pl"] == 3) & still(d) & np.isfinite(d["x"]) & np.isfinite(d["cam"][:, 0]) & (d["nd"] < 0))
    ev, last = [], (-9.0, 0)
    for i in use[::3]:
        v = text_counts(F.read(run, f"{n[int(np.argmin(np.abs(t - T[i])))]:06d}.png"), d["x"][i] - d["cam"][i][0], d["y"][i] - d["cam"][i][1])
        if v and v[0] >= 60:
            if T[i] - last[0] > 0.3:
                ev.append([float(T[i]), v[0], v[1], float(d["y"][i] - g.rope_top[-1 - int(d["nd"][i])])])
            ev[-1][1], ev[-1][2] = max(ev[-1][1], v[0]), max(ev[-1][2], v[1])
            last = (T[i], v[0])
    (OUT / f"purple_hang_{s}.json").write_text(json.dumps(ev), encoding="utf-8")
    print(s, "hanging frames read", len(use) // 3, "events", ev, flush=True)
