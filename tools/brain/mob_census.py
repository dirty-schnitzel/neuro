"""HOW MANY MOBS LIVE ON THE WHOLE MAP (PLAN-movement MV-2 session 1): the census of evidence "B" (mv_b_alive.census: the mobs in view + for every
spawn point's stretch of floor out of view the mean number found there when it came back after as long away), for a recording with its kept
replay and for a HUNT'S OWN LOG (ticks.jsonl: the tracks the bot's live eyes wrote) - so a hunt nobody recorded can be counted too.

    python tools/brain/mob_census.py N5 H2 HUNT_FOLDER [...] [--skip HUNT_NAME_PART:a-b]

N5, H2 ...    a capture mv_i0_card knows (its mob tracks made: mv_i0_card.py mobs NAME)
HUNT_FOLDER   a hunt's folder; its looks 30 a second, the brain's own play only (mode CONTROL / PAUSED / AFTER / STOP cut)
--skip        seconds of that hunt left out of the mean (our tag was lost and nobody killed)
-> per source: the census (mean, sd, p10 / 50 / 90, by 2 minutes), the live mobs in view a look, the kills and the births seen a minute, and
   FILL = the mobs the map is filled up to: the census + half the kills between two rounds (a round fills the map up, then we kill until the next)."""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT)]
OUTSIDE = ("CONTROL", "PAUSED", "AFTER", "STOP")
ROUND_S = 7.083
FADE_NEAR = 60.0                        # px from a spawn point of its kind: a first sighting there, away from the picture's sides, is a birth


def from_log(folder: Path) -> dict:
    """A hunt's log as mv_b_data's dict (the fields the census reads)."""
    from neuro.track.graph import Graph
    from neuro.config import Config  # noqa: F401
    import re
    log = (folder / "log.txt").read_text(encoding="utf-8", errors="replace")
    g = Graph.for_map(int(re.search(r"map (\d{6,9})", log)[1]), ROOT / "assets" / "mcw", edges=False)
    T, cam, me, tracks, kinds, exp = [], [], [], {}, {}, []
    for line in open(folder / "ticks.jsonl", encoding="utf-8"):
        r = json.loads(line)
        if r.get("mode") in OUTSIDE:
            continue
        o, i = r["obs"], len(T)
        T.append(o["t"])
        cam.append(o.get("cam") or (np.nan, np.nan))
        me.append(o.get("me_map") or (np.nan, np.nan))
        exp.append(o.get("exp_points"))
        for m in o.get("mobs") or []:
            seen = m["state"] in ("live", "hit", "dying") and (m.get("unseen") or 0) < 0.05
            tracks.setdefault(m["id"], []).append((i, m["x"], m["y"], seen, 1 if m["state"] == "dying" else 0))
            kinds[m["id"]] = m["mob"]
    T = np.array(T)
    pts = [dict(i=int(g.spawn_index[k]), kind=int(g.spawn_kind[k]), x=float(g.spawn_x[k]), y=float(g.spawn_y[k]), node=int(g.spawn_node[k]))
           for k in range(len(g.spawn_kind))]
    # a track counts when it was seen on 6 looks or more (the shadow tracker's `mob_new` waits for as much)
    births = {i: dict(id=i, kind=kinds[i], t=float(T[v[0][0]]), x=v[0][1], y=v[0][2]) for i, v in tracks.items() if sum(q[3] for q in v) >= 6}
    tr = {i: tuple(np.array(z) for z in zip(*v)) for i, v in tracks.items()}
    ex = [x for x in exp if x is not None]
    return dict(name=folder.name, cap=None, T=T, cam=np.array(cam, float), me=np.array(me, float), births=births, tr=tr, pts=pts,
                kills=sum(b > a for a, b in zip(ex, ex[1:])))


def ui():
    """The minimap's window on Henesys Hunting Ground II as mv_b_rounds.ui_of reads it off N5's kept replay."""
    return UI


UI: list = []


def count(d: dict, skip=()) -> dict:
    import mv_b_alive as A
    den, S, tot, _ = A.census(d)
    t = d["T"][np.arange(0, len(d["T"]), 30)] - d["T"][0]
    ok = np.ones(len(t), bool)
    for a, b in skip:
        ok &= ~((t >= a) & (t < b))
    minutes = len(d["T"]) / 60 / (60 if d["cap"] else 30)
    kills = d.get("kills", len(d.get("deaths", ())))
    mean = float(S[ok].mean())
    return dict(name=d["name"], minutes=round(minutes, 1), census=round(mean, 2), sd=round(float(S[ok].std()), 2),
                p=[round(float(x), 1) for x in np.percentile(S[ok], (10, 50, 90))], in_view=round(float(tot[ok].mean()), 2),
                blocks=[round(float(S[ok & (t >= a) & (t < a + 120)].mean()), 1) for a in range(0, int(t[-1]) - 30, 120) if (ok & (t >= a) & (t < a + 120)).any()],
                kills_min=round(kills / minutes, 1), fill=round(mean + kills / minutes / 60 * ROUND_S / 2, 1),
                back={f"{A.BINS[b]}": [round(v[0], 2), v[1]] for b, v in den.items()})


def main():
    import mv_b2_lib as L
    names, skip = [], {}
    argv = sys.argv[1:]
    while argv:
        a = argv.pop(0)
        if a == "--skip":
            k, r = argv.pop(0).split(":")
            skip.setdefault(k, []).append(tuple(map(float, r.split("-"))))
        else:
            names.append(a)
    caps = [n for n in names if n in L.I.CARD or n in L.FIRST]
    sys.argv = [sys.argv[0], *caps]
    L.args(default=("N5",))
    import mv_b_alive as A
    import mv_b_data as B
    import mv_b_rounds as RO
    UI[:] = RO.ui_of(B.load("N5"))
    real = RO.ui_of
    A.ui_of = lambda d: real(d) if d["cap"] else ui()
    out = []
    for n in names:
        d = B.load(n) if n in caps else from_log(Path(n))
        r = count(d, next((v for k, v in skip.items() if k in d["name"]), ()))
        out.append(r)
        print(json.dumps(r))
    return out


if __name__ == "__main__":
    main()
