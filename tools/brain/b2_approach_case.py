"""2b-2 offline, item `approach`: the approach walks right up to a far mob - the case, on the user's recordings and on
the bot's live runs.

    python tools/brain/b2_approach_case.py user        -> user.txt / user.json: the pool `approach_R` as it is built
                                                          (replay_combat.user_casts' `opening`), each opening with
                                                          where its walk BEGAN, the kind of its first cast, and
                                                          whether the walk key was still down at it
    python tools/brain/b2_approach_case.py bot RUN ... -> bot_<RUN>.txt / .json: every approach of a live run (a run of
                                                          ticks with terms.approach set and its walk key down), the
                                                          distance drawn for it, the ticks it held, and the first cast
                                                          after it at its target: the distance, the kind
Outputs: F:\\dev\\maple-corpus\\work\\utility-plan\\step2b2\\offline\\approach\\.

THE USER'S OPENINGS are the pool's own (replay_combat.user_casts: a cast with a target, no cast in the 1.5 s before,
our x moved >= 40 px toward the target in those 1.5 s; its distance = the target's CENTRE distance at the attack key
over the capture's R). THE WALK of an opening (runs\\v2\\damage_d4\\analyst\\obs\\openings.py's rule): the walk key
toward the target down at the cast's first key (the jump key, else the attack key) or let go in the 1.5 s before it;
its chain = that press and the presses of the same key before it with gaps under 0.35 s; its START = the chain's first
key-down. WHERE IT BEGAN = the target's distance at that start, in R: its body's near EDGE (centre - the kind's half,
the registry's body box - the brain's `_beyond` rule for an approach: edge > R) and its centre. Bands by the edge:
"inside" (<= 1 R), "1-1.5", "1.5-2.5", "further"; "no walk" = no walk key toward it in the window. IN = the time
from the first frame of the walk from which the target's edge stayed <= R, to the attack key; IN_PX = our x walked
from there to the first key.
THE BOT: the run's analyst\\ticks.pkl (timings.track, terms) and casts.json (t, kind, target); R = JenkinsJob2's
329.8 px (D-6's approach rows). An approach = consecutive ticks with terms.approach = [mob, drawn] and terms.walk set;
FROM FAR = the target's edge beyond R at its first tick (the brain's own rule). Its first cast = the first cast of
casts.json at that mob after the approach's first tick, within 1.5 s of its last.
"""
import bisect
import json
import pickle
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import replay_combat as rc  # noqa: E402
from replay_brain import FIT, GRADE, cap_of, registry_of  # noqa: E402

OUT = Path("F:/dev/maple-corpus/work/utility-plan/step2b2/offline/approach")
V2 = Path("C:/Users/Yoav/dev/neuro/runs/v2")
BOT_R = 329.8
BANDS = ("inside", "1-1.5", "1.5-2.5", "further", "no walk")


def band(e):
    if e is None:
        return "no walk"
    return "inside" if e <= 1.0 else "1-1.5" if e <= 1.5 else "1.5-2.5" if e <= 2.5 else "further"


def q(v):
    v = sorted(x for x in v if x is not None)
    if not v:
        return "n 0"
    p = lambda f: v[min(len(v) - 1, int(round(f * (len(v) - 1))))]     # noqa: E731
    return f"n {len(v):3} p10 {p(.1):.3f} p50 {p(.5):.3f} p90 {p(.9):.3f} min {v[0]:.3f} max {v[-1]:.3f}"


def q3(v):
    v = sorted(v)
    return [round(float(np.percentile(v, p)), 3) for p in (10, 50, 90)] if v else None


def user_openings(spec):
    name = spec.partition(":")[0]
    cp = cap_of(name)
    reg = registry_of(cp)
    R = float(rc.rows_of(name)["R"])
    halves = {}

    def half(kind):
        if kind not in halves:
            b = reg.get(f"mob.{int(kind)}.body_box")
            halves[kind] = 0.0 if not b else float(max(-b[0], b[2], 0))
        return halves[kind]

    T = cp.T
    at = lambda t: max(0, int(np.searchsorted(T, t, side="right")) - 1)     # noqa: E731
    W = cp.walk_presses()

    def mob(i, mid):
        return next((m for m in cp.mobs[i] if m[0] == mid), None)

    out = []
    for r in rc.user_casts(spec):
        if not r["ok"] or r["opening"] is None:
            continue
        ik = at(r["t"])
        mk = mob(ik, r["tid"])
        xk = cp.me[ik, 0]
        h = half(mk[1]) if mk is not None else half(r.get("tkind") or 0)
        row = dict(spec=spec, cap=name, character=cp.profile.name, t=round(r["t"], 3), tid=r["tid"],
                   kind=r["kind"], kind7=r["kind7"], dist_R=round(r["opening"], 4), half=h, R=R,
                   edge_R=round((abs(r["tdx"]) - h) / R, 4))
        side = 1 if (mk is not None and mk[2] > xk) or (mk is None and r["f"] > 0) else -1
        key = "right" if side > 0 else "left"
        fk = r["tj"] if r.get("tj") is not None else r["t"]
        mine = [w for w in W if w[2] == key and w[0] <= fk and (w[1] is None or w[1] >= fk - 1.5)]
        if not mine:
            row.update(walk=False, start_edge_R=None, start_R=None, band="no walk", moving=False)
            out.append(row)
            continue
        w = mine[-1]
        ws = [p for p in W if p[2] == key and p[0] <= w[0]]
        start = w[0]
        for p in reversed(ws[:-1]):
            if p[1] is not None and start - p[1] < 0.35:
                start = p[0]
            else:
                break
        moving = w[1] is None or w[1] >= fk
        i_s = at(start)
        j = i_s
        ms = mob(j, r["tid"])
        while (ms is None or np.isnan(cp.me[j, 0])) and j < ik:
            j += 1
            ms = mob(j, r["tid"])
        if ms is None or np.isnan(cp.me[j, 0]):
            row.update(walk=True, start_edge_R=None, start_R=None, band="no walk", moving=moving)
            out.append(row)
            continue
        dc = abs(ms[2] - cp.me[j, 0])
        row.update(walk=True, moving=moving, stop=None if moving else round(fk - w[1], 3), walk_s=round(fk - start, 3),
                   start_R=round(dc / R, 4), start_edge_R=round((dc - h) / R, 4), band=band((dc - h) / R))
        first = None
        for jj in range(i_s, ik + 1):
            m_ = mob(jj, r["tid"])
            if m_ is None or np.isnan(cp.me[jj, 0]):
                continue
            first = (first if first is not None else jj) if abs(m_[2] - cp.me[jj, 0]) - h <= R else None
        if first is not None:
            xe = cp.me[at(fk), 0]
            row["in_s"] = round(r["t"] - float(T[first]), 3)
            row["in_px"] = None if np.isnan(xe) else round(float((xe - cp.me[first, 0]) * side), 1)
        out.append(row)
    return out


def user():
    OUT.mkdir(parents=True, exist_ok=True)
    lines = []
    say = lambda z: (lines.append(z), print(z, flush=True))     # noqa: E731
    rows = []
    for spec in FIT + GRADE:
        rows += [dict(r, role="fit" if spec in FIT else "grade") for r in user_openings(spec)]
    pool = sorted(r["dist_R"] for r in rows if r["role"] == "fit")
    st = json.loads((HERE.parents[1] / "styles" / "user.brain.json").read_text(encoding="utf-8"))["combat"]["approach_R"]
    say(f"(a) THE POOL as built (fit stretches {', '.join(FIT)}): n {len(pool)}  p10/50/90 {q3(pool)}; the style file's "
        f"n {len(st)} {q3(st)} (same rows: {len(pool) == len(st)})")
    fit = [r for r in rows if r["role"] == "fit"]
    say("    by the character and the capture: " + ", ".join(f"{k} {v}" for k, v in sorted(Counter(
        f"{r['character']}/{r['cap']}" for r in fit).items())))
    say("    by where the walk began (the target's EDGE at the walk's start, in R):")
    for b in BANDS:
        v = [r for r in fit if r["band"] == b]
        say(f"      {b:8} {q([r['dist_R'] for r in v])}   chars {dict(Counter(r['character'] for r in v))}")
    lo = [r for r in fit if r["dist_R"] < 0.5]
    say(f"    of the pool's {len(lo)} openings under 0.5 R: by band {dict(Counter(r['band'] for r in lo))}, by character "
        f"{dict(Counter(r['character'] for r in lo))}")
    say("")
    say("(b) THE USER'S FIRST CASTS AFTER AN APPROACH, by capture and by where the walk began (edge, R); dist = the "
        "target's centre at the attack key in R")
    for cap in ("JJ2", "REF", "M1", "M2", "M3"):
        cr = [r for r in rows if r["cap"] == cap]
        if not cr:
            continue
        say(f"  ===== {cap} ({cr[0]['character']}, R {cr[0]['R']:.0f}): openings {len(cr)}")
        for b in BANDS + ("FAR (edge > 1 R)",):
            v = [r for r in cr if (r["band"] in ("1-1.5", "1.5-2.5", "further") if b.startswith("FAR") else r["band"] == b)]
            if not v:
                continue
            mv = sum(1 for r in v if r.get("moving"))
            say(f"    {b:16} dist {q([r['dist_R'] for r in v])}")
            say(f"    {'':16} edge {q([r['edge_R'] for r in v])}; kinds {dict(Counter(r['kind'] for r in v))}; walk key "
                f"down at the first key {mv} of {len(v)}")
            if b.startswith("FAR"):
                say(f"    {'':16} in the reach before the attack key, s {q([r.get('in_s') for r in v])}")
                say(f"    {'':16} px walked inside the reach {q([r.get('in_px') for r in v])}")
    say("")
    for role in ("fit", "grade"):
        v = [r for r in rows if r["role"] == role]
        far = [r["dist_R"] for r in v if r["band"] in ("1-1.5", "1.5-2.5", "further")]
        near = [r["dist_R"] for r in v if r["band"] not in ("1-1.5", "1.5-2.5", "further")]
        say(f"  {role.upper():5} stretches: all {q3([r['dist_R'] for r in v])} (n {len(v)}); FAR {q3(far)} (n {len(far)}); "
            f"near or no walk {q3(near)} (n {len(near)})")
    (OUT / "user.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    (OUT / "user.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


# ------------------------------------------------------------------------------------------------------------- bot
def bot(run):
    a = V2 / run / "analyst"
    d = pickle.load(open(a / "ticks.pkl", "rb"))
    T = d["ticks"]
    TT = [t["t"] for t in T]
    casts = sorted(json.loads((a / "casts.json").read_text(encoding="utf-8")), key=lambda c: c["t"])
    ct = [c["t"] for c in casts]
    from replay_brain import ROOT
    from neuro.config import Config
    from neuro.track import facts as F
    from neuro.track.kinds import kinds
    reg = F.base(Config())
    m = json.loads((ROOT / "assets" / "mcw" / "maps" / "10004040" / "map.json").read_text(encoding="utf-8"))
    kinds({s["id"]: json.loads((ROOT / "assets" / "mcw" / "mobs" / str(s["id"]) / "mob.json").read_text(encoding="utf-8"))
           for s in m.get("mobs") or []}, [], reg)

    def half(kind):
        b = reg.get(f"mob.{int(kind)}.body_box")
        return 0.0 if not b else float(max(-b[0], b[2], 0))

    eps, i = [], 0
    while i < len(T):
        tm = T[i]["terms"] or {}
        ap, walk = tm.get("approach"), tm.get("walk")
        if not (ap and walk):
            i += 1
            continue
        j = i
        while j + 1 < len(T) and ((T[j + 1]["terms"] or {}).get("approach") or [None])[0] == ap[0] and \
                (T[j + 1]["terms"] or {}).get("walk"):
            j += 1
        eps.append((i, j, int(ap[0]), float(ap[1]), int(walk)))
        i = j + 1
    rows = []
    for i, j, mid, drawn, side in eps:
        def pos(k):
            tr = T[k]["track"] or {}
            us = tr.get("us")
            mm = next((x for x in tr.get("mobs") or [] if x[0] == mid), None)
            return (None if not us else us[0]), mm
        x0, m0 = pos(i)
        if x0 is None or m0 is None:
            continue
        h = half(m0[1])
        e0 = ((m0[2] - x0) * side - h) / BOT_R
        k = bisect.bisect_left(ct, TT[i])
        first = next((c for c in casts[k:] if c["t"] <= TT[j] + 1.5 and c.get("target") == mid), None)
        if first is None:
            nxt = next((c for c in casts[k:] if c["t"] <= TT[j] + 1.5), None)
        row = dict(run=run, t0=round(TT[i], 2), t1=round(TT[j], 2), ticks=j - i + 1, mob=mid, drawn=round(drawn, 3),
                   start_edge_R=round(e0, 3), far=e0 > 1.0)
        if first is not None:
            kc = max(0, bisect.bisect_right(TT, first["t"]) - 1)
            xc, mc = pos(kc)
            if xc is not None and mc is not None:
                row.update(cast_t=round(first["t"], 2), cast_kind=first.get("kind"), cast_what=first.get("what"),
                           dist_R=round(abs(mc[2] - xc) / BOT_R, 3), edge_R=round((abs(mc[2] - xc) - h) / BOT_R, 3))
        else:
            row["other"] = None if nxt is None else (round(nxt["t"], 2), nxt.get("target"), nxt.get("kind"))
        rows.append(row)
    return rows


def bots(runs):
    OUT.mkdir(parents=True, exist_ok=True)
    lines = []
    say = lambda z: (lines.append(z), print(z, flush=True))     # noqa: E731
    allr = []
    for run in runs:
        rows = bot(run)
        allr += rows
        say(f"===== {run}: approaches {len(rows)}, from far (edge > R at the start) {sum(r['far'] for r in rows)}")
        for r in rows:
            say(f"  {r['t0']:7.2f}-{r['t1']:7.2f} mob {r['mob']:3} drawn {r['drawn']:.3f} start edge {r['start_edge_R']:.3f} R "
                f"ticks {r['ticks']:3} | first cast " + (f"{r['cast_t']:7.2f} {r['cast_kind']:12} dist {r['dist_R']:.3f} R "
                                                         f"edge {r['edge_R']:.3f}" if 'dist_R' in r else f"none (next {r.get('other')})"))
    for lab, sel in (("FAR", [r for r in allr if r["far"]]), ("near", [r for r in allr if not r["far"]])):
        say(f"{lab}: approaches {len(sel)}; drawn {q([r['drawn'] for r in sel])}")
        say(f"   first cast at the target: dist {q([r.get('dist_R') for r in sel])}; edge {q([r.get('edge_R') for r in sel])}; "
            f"kinds {dict(Counter(r.get('cast_kind') for r in sel if 'dist_R' in r))}")
    (OUT / f"bot_{'_'.join(runs)}.json").write_text(json.dumps(allr, indent=1), encoding="utf-8")
    (OUT / f"bot_{'_'.join(runs)}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1] == "user":
        user()
    elif sys.argv[1] == "bot":
        bots(sys.argv[2:])
