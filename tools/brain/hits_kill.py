"""PLAN-utility step 2b-1c, THE HITS A KILL: what `track/measure.Hits` counts per kill, against the casts a kill took,
and what a per-(kind, skill) rule would have published before each kill. Reads only; no GPU, nothing pressed.

    python tools/brain/hits_kill.py events [CAP ...]     events.py + an instrumented Hits over the kept replay's
                                                          step-5 cache (replay_events.run) -> OUT/<cap>_kills.pkl
    python tools/brain/hits_kill.py kills                 the per-kill table per source -> OUT/kills_<src>.jsonl,
                                                          OUT/unit.txt (questions a-c)
    python tools/brain/hits_kill.py live [RUN]            damage_d4's kills rebuilt from its tick record (no events
                                                          or Hits were logged live) -> OUT/kills_d4.jsonl
    python tools/brain/hits_kill.py sim [--rules NAME ...] each rule over each source's kill sequence -> OUT/sim.txt,
                                                          OUT/sim.json (question d)

OUT = CORPUS/work/utility-plan/2b-1c. Sources: JJ2 = 20261210_001917_1#0 (JenkinsJob2), BZ = 20261210_103325_2#0
(Beeperz), each read against its recorded profile (profiles/recorded/); d4 = runs/v2/damage_d4 (JenkinsJob2, live).

DEFINITIONS (kept replays)
  KILL       a mob_died by us whose Hits record was counted (one skill alone): Hits.on_died's own decision.
  HITS_N     the count Hits added for it (its on_hit calls + the 1 on_died adds when the killing blow's skill is given).
  CASTS_N    the distinct cast numbers (`cast` = events.Cast.n, one per key-down / held rhythm) on our blows on that
             track id, the killing blow included. DOUBLE = the killing blow merged into a blow of the same cast that
             had already called on_hit (its `how` does not begin with 'die'): on_hit + on_died counted that cast twice.
  FIRST_HP   the track's first meter reading (frames cache `hp`), its time against our first blow.
  REBORN     the track was first seen within REBORN_S of a same-kind track that vanished WITHOUT dying (last seen), its
             first place within REBORN_DX px (x) and REBORN_DY px (y) of that vanished track's last place.
  PRE_METER  a meter was read on the track before our first blow on it (-0.05 s): someone hurt it under another id
             (the meter is drawn only for mobs we hit - the user).
  LOW_FIRST  the first meter reading after our first blow is under the kind's one-cast floor: 1 - LOW_K x (1 - the
             kind's median first reading on its clean kills) (another player's damage before ours).
  HURT       PRE_METER or LOW_FIRST; REBORN_HURT = HURT on a REBORN track (a REBORN track whose first reading came
             with our own first blow at the usual level is not hurt: that reading is our cast's).

THE RULES (sim): each takes the kind's past kills (their counts, oldest first) and returns the published value or None
(-> the style file's `casts_a_kill` for the character and kind, else 2.0, value.casts_left's own default). `old` =
measure._Value as built (the mean from the 5th kill, re-published at every 5th kill only when it moved by > 10 %).
Planned = value.casts_left(value, 1.0); compared with the kill's CASTS_N (and HITS_N, the unit Hits feeds).
"""
import argparse
import bisect
import json
import math
import pickle
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools" / "perc" / "track"))
sys.path.insert(0, str(ROOT))

from neuro.config import corpus_root  # noqa: E402

OUT = corpus_root() / "work" / "utility-plan" / "2b-1c"
CAPS = {"JJ2": "20261210_001917_1#0", "BZ": "20261210_103325_2#0"}
CHAR = {"JJ2": "JenkinsJob2", "BZ": "Beeperz", "d4": "JenkinsJob2"}
RUNS = Path("C:/Users/Yoav/dev/neuro/runs/v2")
REBORN_S, REBORN_DX, REBORN_DY = 3.0, 80.0, 30.0
LOW_K = 1.6


def _p(cap, what):
    return OUT / f"{cap.replace('#', '_')}_{what}"


# ------------------------------------------------------------------ events: the instrumented Hits
def cmd_events(caps):
    import replay_events as RE
    import oldpickle
    from neuro.track.measure import Hits
    OUT.mkdir(parents=True, exist_ok=True)
    orig = RE.path

    def path(cap, what):                         # the events file goes to OUT, never over the plan's own
        return orig(cap, what) if what == "frames" else _p(cap, what + ".pkl")
    RE.path = path

    class Rec(Hits):
        def __init__(self, facts):
            super().__init__(facts)
            self.log = []

        def on_hit(self, t, mid, kind, skill):
            self.log.append(("hit", t, mid, kind, skill))
            super().on_hit(t, mid, kind, skill)

        def on_died(self, t, mid, kind, skill=None):
            h = self.open.get(mid)
            before = dict(h[1]) if h else {}
            after = Counter(before)
            if skill is not None:
                after[skill] += 1
            counted = len(after) == 1
            sk, n = (next(iter(after.items())) if counted else (None, None))
            self.log.append(("died", t, mid, kind, skill, before, counted, sk, n))
            super().on_died(t, mid, kind, skill)

        def gone(self, mid):
            self.log.append(("gone", None, mid, None, None))
            super().gone(mid)

    import time
    for cap in caps:
        box = {}

        def prep(ev):
            ev.hits_measure = box["h"] = Rec(ev.facts)
        a = time.perf_counter()
        res = RE.run(cap, None, verbose=False, tag="_2b1c", prep=prep)
        secs = time.perf_counter() - a
        d = oldpickle.loads(orig(cap, "frames").read_bytes())
        tracks = {}                              # id -> dict(kind, t0, x0, y0, t1, x1, y1, hp=[(t, hp)], died)
        for n, t, hp, mpv, exp, me, place, recs, evs, cam in d["frames"]:
            for v in recs:
                mid, kind, conf, state, x, y, seen = v[:7]
                h = v[9]
                r = tracks.get(mid)
                if r is None:
                    if not seen:
                        continue
                    r = tracks[mid] = {"kind": kind, "t0": t, "x0": x, "y0": y, "hp": [], "states": Counter()}
                if seen:
                    r.update(t1=t, x1=x, y1=y)
                r["states"][state] += 1
                if h is not None and h == h and (not r["hp"] or r["hp"][-1][1] != h):
                    r["hp"].append((t, float(h)))
        casts = [{"n": c.n, "t": c.t, "skill": c.skill, "key": c.key, "how": c.how} for c in res["casts"]]
        wit = [{"t": r.t, "kind": r.kind, "id": r.id, "by": by, "cast": None if c is None else c.n,
                "reading": None if r.reading is None else float(r.reading[1])} for r, by, c in res["witnesses"]]
        out = {"cap": cap, "log": box["h"].log, "events": [e for e in res["events"] if e["ev"] in ("mob_hit", "mob_died",
               "mob_new", "mob_gone", "mob_lost")], "casts": casts, "witnesses": wit, "tracks": tracks,
               "hits_report": box["h"].report(), "secs": secs, "t": res["t"]}
        _p(cap, "kills.pkl").write_bytes(pickle.dumps(out, protocol=pickle.HIGHEST_PROTOCOL))
        print(f"{cap}: events.py over the cache in {secs:.0f} s; Hits {box['h'].report()}")


# ------------------------------------------------------------------ kills: the per-kill table
def kills_of(src) -> list:
    d = pickle.loads(_p(CAPS[src], "kills.pkl").read_bytes())
    blows = defaultdict(list)
    for e in d["events"]:
        if e["ev"] == "mob_hit" and e["by"] == "us":
            blows[e["id"]].append(e)
    W = defaultdict(list)
    for w in d["witnesses"]:
        W[w["id"]].append(w)
    tr = d["tracks"]
    vanished = [(r["t1"], r["x1"], r["y1"], r["kind"], i) for i, r in tr.items() if "t1" in r and not r["states"].get("dying")]
    vanished.sort()
    vt = [v[0] for v in vanished]
    died_ev = {e["id"]: e for e in d["events"] if e["ev"] == "mob_died"}
    out = []
    for x in d["log"]:
        if x[0] != "died" or not x[6]:
            continue
        _, t, mid, kind, skill, before, counted, sk, n = x
        bl = blows.get(mid, [])
        cs = sorted({b["cast"] for b in bl if b["cast"] is not None})
        kb = [b for b in bl if b["kill"]]
        double = bool(kb) and kb[-1]["how"][0] != "die" and skill is not None
        r = tr.get(mid, {})
        t_first_blow = min((b["t"] for b in bl), default=None)
        hp = r.get("hp", [])
        first_hp = hp[0] if hp else None
        pre_meter = first_hp is not None and t_first_blow is not None and first_hp[0] < t_first_blow - 0.05
        after = [h for h in hp if t_first_blow is not None and h[0] >= t_first_blow - 0.05]
        reb = None
        if "t0" in r:
            i0 = bisect.bisect_left(vt, r["t0"] - REBORN_S)
            for j in range(i0, len(vanished)):
                tv, xv, yv, kv, iv = vanished[j]
                if tv > r["t0"]:
                    break
                if kv == kind and iv != mid and abs(xv - r["x0"]) <= REBORN_DX and abs(yv - r["y0"]) <= REBORN_DY:
                    reb = iv
        out.append({"t": round(t, 3), "id": mid, "kind": kind, "skill": sk, "hits_n": n, "casts_n": len(cs),
                    "casts": cs, "double": double, "blows": len(bl), "first_hp": None if first_hp is None else
                    [round(first_hp[0], 3), round(first_hp[1], 3)], "first_hp_after": None if not after else
                    round(after[0][1], 3), "pre_meter": pre_meter, "reborn_of": reb, "reborn_hurt": None, "credit": died_ev.get(mid, {}).get("credit"),
                    "share": died_ev.get(mid, {}).get("share"), "t_first_blow": t_first_blow})
    # LOW_FIRST: the kind's one-cast floor from its clean kills
    for kind in {k["kind"] for k in out}:
        clean = [k["first_hp_after"] for k in out if k["kind"] == kind and k["first_hp_after"] is not None and
                 not k["pre_meter"] and k["reborn_of"] is None and k["casts_n"] > 1]
        med = float(np.median(clean)) if clean else None
        for k in out:
            if k["kind"] != kind:
                continue
            k["kind_first_med"] = None if med is None else round(med, 3)
            k["low_first"] = med is not None and k["first_hp_after"] is not None and \
                k["first_hp_after"] < 1 - LOW_K * (1 - med) and k["casts_n"] > 1
            k["hurt"] = bool(k["pre_meter"] or k["low_first"])
            k["reborn_hurt"] = k["hurt"] and k["reborn_of"] is not None
    out.sort(key=lambda k: k["t"])
    return out


def dist(v) -> str:
    c = Counter(v)
    return " ".join(f"{k}:{c[k]}" for k in sorted(c)) if c else "-"


def cmd_kills(names):
    lines = []
    from neuro import profile as P
    for src in names:
        K = kills_of(src) if src != "d4" else [json.loads(x) for x in open(OUT / "kills_d4.jsonl", encoding="utf-8")]
        with open(OUT / f"kills_{src}.jsonl", "w", encoding="utf-8") as fh:
            for k in K:
                fh.write(json.dumps(k) + "\n")
        if src == "d4":
            continue
        d = pickle.loads(_p(CAPS[src], "kills.pkl").read_bytes())
        died = [x for x in d["log"] if x[0] == "died"]
        lines.append(f"== {src} {CAPS[src]} ({CHAR[src]}): {len(d['casts'])} casts, deaths by us {len(died)}, counted by "
                     f"Hits {len(K)} (not counted: more than one skill {sum(1 for x in died if not x[6])})")
        lines.append(f"  Hits' own report: {d['hits_report']}")
        lines.append(f"  kills with the killing cast counted twice (DOUBLE): {sum(k['double'] for k in K)} of {len(K)}")
        lines.append(f"  hits_n - casts_n per kill: {dist(k['hits_n'] - k['casts_n'] for k in K)}")
        lines.append(f"  hurt: {sum(k['hurt'] for k in K)} of {len(K)} = {100 * sum(k['hurt'] for k in K) / max(1, len(K)):.1f} %"
                     f" (of them on a reborn track {sum(k['reborn_hurt'] for k in K)}, any reborn {sum(k['reborn_of'] is not None for k in K)},"
                     f" a meter before our first blow {sum(k['pre_meter'] for k in K)}, low first reading {sum(k['low_first'] for k in K)})")
        lines.append("  per (kind, skill): n | casts_n dist | hits_n dist | hits_n on the non-hurt | first reading after our "
                     "first blow p10/50/90 | hurt")
        g = defaultdict(list)
        for k in K:
            g[(k["kind"], k["skill"])].append(k)
        for key in sorted(g, key=lambda q: -len(g[q])):
            v = g[key]
            fr = [k["first_hp_after"] for k in v if k["first_hp_after"] is not None]
            q = np.percentile(fr, [10, 50, 90]).round(2).tolist() if fr else None
            lines.append(f"    kind {key[0]:>3} {key[1]:<12} n {len(v):>4} | casts {dist(k['casts_n'] for k in v):<28} | hits "
                         f"{dist(k['hits_n'] for k in v):<28} | clean hits {dist(k['hits_n'] for k in v if not k['hurt']):<24}"
                         f" | first {q} | hurt {sum(k['hurt'] for k in v)}")
        lines.append("")
    txt = "\n".join(lines)
    (OUT / "unit.txt").write_text(txt, encoding="utf-8")
    print(txt)


# ------------------------------------------------------------------ live: damage_d4 rebuilt
def cmd_live(run):
    """No events / Hits / meter per id in a utility run's record: rebuilt from timings.track (ids, kinds, states,
    seen) and the analyst's casts.json (every cast: its time and the target chosen, `reacted`). A KILL = a track
    whose state reached `dying`; its CASTS_N = casts whose chosen target was that id and that `reacted`, from 2.5 s
    before its first `hit` state to its death; this is the run's own record, not the tracker's blows."""
    R = RUNS / run
    ticks = [json.loads(x) for x in open(R / "ticks.jsonl", encoding="utf-8")]
    casts = json.load(open(R / "analyst" / "casts.json", encoding="utf-8"))
    tr = {}
    for d in ticks:
        t = d["facts"]["t"]
        mobs = d["timings"]["track"]["mobs"]
        for mid, kind, x, y, half, state, seen in mobs:
            r = tr.setdefault(mid, {"kind": kind, "t0": t, "states": []})
            if not r["states"] or r["states"][-1][1] != state:
                r["states"].append((t, state))
    kills = []
    for mid, r in tr.items():
        st = r["states"]
        td = next((t for t, s in st if s == "dying"), None)
        if td is None:
            continue
        th = next((t for t, s in st if s == "hit"), td)
        cs = [c for c in casts if c.get("target") == mid and th - 2.5 <= c["t"] <= td and c.get("reacted")]
        kills.append({"t": round(td, 3), "id": mid, "kind": r["kind"], "skill": "Lucky Seven", "casts_n": len(cs),
                      "casts_all_targeted": sum(1 for c in casts if c.get("target") == mid and c["t"] <= td),
                      "hits_n": None, "hurt": None})
    kills.sort(key=lambda k: k["t"])
    with open(OUT / "kills_d4.jsonl", "w", encoding="utf-8") as fh:
        for k in kills:
            fh.write(json.dumps(k) + "\n")
    g = defaultdict(list)
    for k in kills:
        g[k["kind"]].append(k)
    for kind, v in g.items():
        print(f"d4 kind {kind}: {len(v)} kills, casts (targeted + reacted) {dist(k['casts_n'] for k in v)}; targeted at all "
              f"{dist(k['casts_all_targeted'] for k in v)}")


# ------------------------------------------------------------------ sim: the rules
class _Reg:
    def __init__(self):
        self.v = None

    def measured(self, name, e, *a):
        self.v = e


def rule_old():
    from neuro.track.measure import _Value
    reg = _Reg()           # before 2b-1c: the mean, from the 5th kill, a new value when it moved by 10 %
    val = _Value(reg, "x", "", "", 5, lambda s: float(np.mean(s)) if len(s) else None, 2, 0.1)
    return (lambda: reg.v), (lambda n, t: val.add(n, t))


def rule_median(window, first):
    hist = []

    def get():
        if len(hist) < first:
            return None
        return float(np.median(hist[-window:]))
    return get, (lambda n, t: hist.append(n))


def rule_rank(window, k, first):
    """The k-th smallest count of the newest `window` kills; with fewer kills the same place in proportion
    (index ceil(k / window x n) - 1): one rule above the middle, so a kind split between two counts publishes
    the higher one once enough of the window took it."""
    hist = []

    def get():
        if len(hist) < first:
            return None
        w = sorted(hist[-window:])
        return float(w[max(0, math.ceil(k / window * len(w) - 1e-9) - 1)])
    return get, (lambda n, t: hist.append(n))


RULES = {"old": rule_old, "med9_1": lambda: rule_median(9, 1), "med9_3": lambda: rule_median(9, 3),
         "med11_1": lambda: rule_median(11, 1), "med11_3": lambda: rule_median(11, 3),
         **{f"rank9_{k}_{f}": (lambda k=k, f=f: rule_rank(9, k, f)) for k in (6, 7, 8) for f in (1, 3)},
         "built": lambda: rule_built()}


def rule_built():
    """The rule as built (2b-1c): neuro's own Hits, fed one kill at a time."""
    from neuro.track.measure import Hits
    reg = _Reg()
    reg.watch = lambda *a: None
    h = Hits(reg)
    mid = [0]

    def add(n, t):
        mid[0] += 1
        for _ in range(int(n) - 1):
            h.on_hit(t, mid[0], 0, "s")
        h.on_died(t, mid[0], 0, "s")
    return (lambda: reg.v), add


def simulate(K, rule, fallback, unit="casts_n", feed="hits_n"):
    """K: one (kind, skill)'s kills in time order. `rule()` -> (get, add); fed `feed` (what Hits counts: hits_n; a
    rebuilt Hits counting casts: casts_n), judged against `unit` (what the kill really took)."""
    from neuro.brain.utility import value
    get, add = rule()
    rows, first_at, flips, last = [], None, 0, "unset"
    for i, k in enumerate(K):
        v = get()
        if v is not None and first_at is None:
            first_at = i
        if v is not None and last not in ("unset", None) and v != last:
            flips += 1
        last = v
        use = v if v is not None else fallback
        plan = value.casts_left(use, 1.0)
        rows.append({"i": i, "value": v, "used": use, "plan": plan, "took": k[unit], "err": plan - k[unit]})
        add(k[feed], k["t"])
    return rows, first_at, flips


def cmd_sim(names, rules, feed):
    from neuro.brain.utility import style as S
    st = S.load("user") if hasattr(S, "load") else None
    if st is None:
        st = S.Style.load("user") if hasattr(S, "Style") and hasattr(S.Style, "load") else None
    res, lines = {}, []
    for src in names:
        K = [json.loads(x) for x in open(OUT / f"kills_{src}.jsonl", encoding="utf-8")]
        g = defaultdict(list)
        for k in K:
            if k.get(feed) is None or (src == "d4" and not k["casts_n"]):
                continue                         # d4: a kill no reacting cast of ours was aimed at is left out
            g[(k["kind"], k["skill"])].append(k)
        lines.append(f"== {src}: {sum(len(v) for v in g.values())} kills; fed {feed}, judged against casts_n")
        for name in rules:
            tot = Counter()
            first3 = Counter()
            per = []
            for key, v in sorted(g.items(), key=lambda kv: -len(kv[1])):
                fb = st.casts_a_kill(CHAR[src], key[0]) if st is not None else None
                rows, fa, fl = simulate(v, RULES[name], fb, feed=feed)
                errs = [r["err"] for r in rows]
                tot.update(n=len(rows), under=sum(e < 0 for e in errs), over=sum(e > 0 for e in errs),
                           exact=sum(e == 0 for e in errs), flips=fl)
                first3.update(Counter(r["err"] for r in rows[:3]))
                per.append({"kind": key[0], "skill": key[1], "n": len(v), "fallback": fb, "first_at": fa, "flips": fl,
                            "under": sum(e < 0 for e in errs), "over": sum(e > 0 for e in errs),
                            "first3_err": [r["err"] for r in rows[:3]], "values": [r["value"] for r in rows],
                            "plans": [r["plan"] for r in rows], "took": [r["took"] for r in rows]})
            res.setdefault(src, {})[name] = {"total": dict(tot), "per": per}
            n = max(1, tot["n"])
            lines.append(f"  {name:<8} planned<taken {100 * tot['under'] / n:5.1f} %  planned>taken {100 * tot['over'] / n:5.1f} %"
                         f"  exact {100 * tot['exact'] / n:5.1f} %  flips {tot['flips']}  first-3 errors {dict(sorted(first3.items()))}")
            for p in per:
                lines.append(f"      kind {p['kind']:>3} n {p['n']:>4} fallback {p['fallback']} first number at kill "
                             f"{p['first_at']} flips {p['flips']} under {p['under']} over {p['over']} first3 {p['first3_err']}")
        lines.append("")
    txt = "\n".join(lines)
    (OUT / f"sim_{feed}.txt").write_text(txt, encoding="utf-8")
    (OUT / f"sim_{feed}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(txt)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("events", "kills", "live", "sim"))
    ap.add_argument("args", nargs="*")
    ap.add_argument("--rules", nargs="*", default=list(RULES))
    ap.add_argument("--feed", default="hits_n", choices=("hits_n", "casts_n"))
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if a.cmd == "events":
        cmd_events(a.args or list(CAPS.values()))
    elif a.cmd == "kills":
        cmd_kills(a.args or ["JJ2", "BZ"])
    elif a.cmd == "live":
        cmd_live(a.args[0] if a.args else "damage_d4")
    else:
        cmd_sim(a.args or ["JJ2", "BZ"], a.rules, a.feed)


if __name__ == "__main__":
    main()
