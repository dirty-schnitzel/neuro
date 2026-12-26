"""THE BODY MODEL (neuro/nav/body.py) GRADED ON RECORDED PLAY (PLAN-movement MV-2): our keys replayed through it, the tracker's place the truth.
No game, no GPU.

    python tools/nav/replay_body.py ends|flags|holes|delay|exam|all CAPTURE [...] [--part 0-0.5] [--set field=value] [--out FILE.json] [--list]

CAPTURE  REF (its first half was fitted on: graded on the second unless --part), K1 K2 K3 K4 N5 JJ2 M1 M2 M3, and H2 = MV-1's hunt 2, the BOT's play
         (our name tag was lost 180-253 s into it: left out)
--set    another value of a config `Body` field, this run only (a fit is made on REF 0-0.5 alone: stop rule M8)
Looks = every second frame (30 a second), the keys' clock and the delay as the capture's own (tools/brain/mv_i0_card.py; mv_g_model.Track1).

  ends   where a jump ends, told 2 frames after its take-off, the user's later keys known: floors and ropes right; the real missed ropes told
  flags  false flags a minute of play without a mob's throw; the throws in sight flagged; jump keys and walk keys the game ignored in a swing,
         the model believing them: flagged, and how soon
  holes  our tag hidden 0.75 s (made up, no hit inside): the model's place usable = the right ground, or both in the air, and within 20 px
  delay  the delay measured by the run's own level jumps (body.Delay) against the capture's: within 15 ms after 20 jumps, from every start
  exam   THE BODY'S OWN EXAM: every floor change (jump, drop, fall, leap) and every rope try, told BEFORE its key: the right ground. Jumps that come
         down on the floor they left are left out (and told beside it), as are flights with a mob's hit in them

The truth is the tracker's, less its false `rope` frames (a flight past a rope with up or down held: mv_g2_ends.cleaned). The same ground = the same
rope, the same floor, or a floor within 5 px of the landing's height.
"""
import argparse
import dataclasses
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent / "brain"), str(ROOT)]
from neuro.config import Body as Rules  # noqa: E402
from neuro.nav.body import AIR, ROPE, STAND, Body, Delay, Follow, KeyLog, Motion, Terrain, forecast  # noqa: E402

LEFT_OUT = {"H2": ((180.0, 253.0),)}
# the entries of the first wave's lists of missed ropes that are no miss, read off the tracks and the keys (G2/sheet_missed_K1.png, _K2.png): the
# rope caught and left by a leap at once (K1's two; K2 1630.61 at the rope's foot), a mob's hit in the flight (K2 1130.00). What is left on K1-K4
# and N5 = the 31 of PLAN-movement ("G again"). Two of them are arguable and stay in: K1 526.85 (up still down from a climb, a jump-shot
# away from the rope), K2 957.86 (up let go as the rope came into reach)
NOT_REAL = {"K1": (476.46, 1028.15), "K2": (1130.0, 1630.61)}


class Rec:
    """One capture as the body meets it."""

    def __init__(self, name: str, cfg: Rules):
        argv, sys.argv = sys.argv, [sys.argv[0], "--rshift"]        # (key code 133 of a card recording = a second jump key: "G again")
        try:
            import mv_g2_ends as ends
            import mv_g2_lib as lib
            if name in lib.I.CARD:
                lib.I.register(name)
            tr, self.ev = lib.track(name)
        finally:
            sys.argv = argv
        self.lib, self.ends_, self.name, self.tr, self.cfg = lib, ends, name, tr, cfg
        self.T, self.x, self.y, self.place, self.node = tr.T, tr.me[:, 0], tr.me[:, 1], tr.place, tr.node
        self.off, self.lag, self.n = tr.off, float(tr.lag), tr.n
        self.true, self.false_ropes = ends.cleaned(tr)
        self.map = Terrain(tr.g, cfg)
        self.log = KeyLog()
        self.log.ev = [(t, "jump" if k == "shift" else k, d) for t, k, d in tr.ev]
        for t, k, d in self.log.ev:
            self.log.by[k].append((t, d))
        self.log.holds = [tuple(p) for p in tr.pins]
        self.gravity = tr.grav
        self.jumps = [d for d, _ in tr.c.pr["shift"]]
        ok = lib.V.normal(tr, self.ev, tr.T)
        for a, b in LEFT_OUT.get(name, ()):
            ok &= ~((tr.T >= a) & (tr.T <= b))
        self.ok = ok

    def motion(self, t: float) -> Motion:
        return Motion(*self.tr.speeds(t - self.lag), self.gravity)

    def look(self, f: Follow, i: int, hidden=False):
        m = self.motion(self.T[i])
        if m != f.motion:
            f.set(motion=m)
        seen = self.place[i] >= 0 and not hidden
        return f.look(float(self.T[i]), (self.x[i], self.y[i] - self.off + self.cfg.feet_px) if seen else None, int(self.place[i]), int(self.node[i]))

    def follow(self, i0: int, i1: int, step=2, log=None, want=()):
        """-> (the ticks' frames, what each look said, {frame: the middle copy after that look} for the frames `want`)"""
        f = Follow(self.map, log or self.log, self.motion(self.T[i0]), self.lag, self.cfg)
        ix, out, snap, want = list(range(i0, i1, step)), [], {}, set(want)
        for i in ix:
            out.append(self.look(f, i))
            if i in want:
                snap[i] = f.copies[1].clone() if f.copies else None
        return np.array(ix), out, snap

    def same(self, place, node, y, k) -> bool:
        """This end is the one of frame k."""
        if self.true[k] == ROPE:
            return place == ROPE and node == self.node[k]
        return place == STAND and (node == self.node[k] or abs(y - self.y[k] + self.off) <= 5)

    def seat(self, i: int) -> Body | None:
        """The body from the track alone, standing or hanging at frame i."""
        v = [q for q in range(max(0, i - 7), i + 1) if self.place[q] == self.place[i] and np.isfinite(self.x[q])]
        if not v or self.place[i] not in (STAND, ROPE):
            return None
        b = Body(self.map, self.log, self.motion(self.T[i]), self.lag, self.cfg)
        b.sync(float(self.T[i]))
        t = self.T[v] - np.mean(self.T[v])
        vx = float((t * self.x[v]).sum() / max((t * t).sum(), 1e-9)) if len(v) > 3 else 0.0
        n = int(self.node[i])
        if self.place[i] == ROPE:
            b.put(ROPE, self.map.ropes[-1 - n].x, self.y[i] - self.off, node=n)
        elif n in self.map.floors:
            b.put(STAND, self.x[i], self.map.y(n, self.x[i]), max(-b.motion.walk, min(b.motion.walk, vx)), node=n)
        else:
            return None
        return b


# ---------------------------------------------------------------------------------------------------- the five gradings
def part(r: Rec, span) -> tuple:
    a, b = span or ((0.5, 1.0) if r.name == "REF" else (0.0, 1.0))
    d = r.T[-1] - r.T[0]
    return int(np.searchsorted(r.T, r.T[0] + a * d)), int(np.searchsorted(r.T, r.T[0] + b * d + 1e-3))


def ends(r: Rec, i0, i1, listed=False) -> dict:
    J = [(d, k, e) for d, k, e in r.ends_.jumps(r.tr, lambda i: i < r.n and r.ok[i], r.true) if i0 <= k and e < i1 and r.ok[k + 1:e + 1].all()]
    at = {k: k + 2 - (k - i0) % 2 for _, k, _ in J}                 # the first look at or after the flight's 2nd air frame
    _, _, snap = r.follow(i0, i1, want=at.values())
    got, late, wrong = {"floor": [0, 0], "rope": [0, 0]}, 0, []
    unsure = false_miss = 0
    for d, k, e in J:
        b = snap.get(at[k])
        if b is None or b.mode != AIR:
            late += 1
            continue
        q = forecast(b)
        kind = "rope" if r.true[e] == ROPE else "floor"
        good = r.same(q.place, q.node, q.y, e)
        got[kind][0] += good
        got[kind][1] += 1
        unsure += not q.sure
        false_miss += kind == "rope" and (q.place != ROPE or not q.sure)
        if not good:
            wrong.append([round(float(r.T[k]), 2), kind, q.place, q.node, int(r.node[e]), round(q.x - float(r.x[e])), q.sure])
    miss = [m for m in r.ev["missed"] if i0 <= np.searchsorted(r.T, m["t"]) < i1 and round(m["t"], 2) not in NOT_REAL.get(r.name, ())
            and not any(p <= m["t"] <= q for p, q in LEFT_OUT.get(r.name, ()))]
    told = []
    for m in miss:
        i = im = int(np.searchsorted(r.T, m["t"]))
        while i > 0 and r.place[i - 1] in (AIR, ROPE, -1) and r.T[im] - r.T[i] < 0.9:
            i -= 1
        j = int(np.searchsorted(r.T, r.T[i] - 1.5))
        w = i + 2 + (i - j) % 2
        b = r.follow(j, w + 1, want=[w])[2].get(w)
        q = None if b is None or b.mode != AIR else forecast(b)
        told.append([round(m["t"], 2), m["why"], "not started" if q is None else "catch" if q.place == ROPE and q.sure else "unsure" if not q.sure else "miss"])
    out = dict(floors=got["floor"], ropes=got["rope"], not_started=late, unsure=unsure, catches_called_miss_or_unsure=false_miss,
               missed=[sum(t[2] in ("miss", "unsure") for t in told), len(told)])
    if listed:
        out.update(wrong=wrong, told=told)
    return out


def _first(r: Rec, t, log, back=1.2, on=1.0):
    """The first flag from t on, in a run begun `back` s before; "blind": it flagged just before."""
    i, j = np.searchsorted(r.T, (t - back, t + on))
    ix, look, _ = r.follow(int(i), int(j), log=log)
    f = [k.t for k in look if k.flag]
    if any(t - 0.3 < x < t - 0.02 for x in f):
        return "blind"
    return next((x - t for x in f if x >= t - 0.02), None)


def _say(v) -> list:
    v = [x for x in v if x != "blind"]
    w = [x for x in v if x is not None]
    return [len(w), len(v), round(float(np.median(w)), 3) if w else None]


def flags(r: Rec, i0, i1, listed=False) -> dict:
    ix, look, _ = r.follow(i0, i1)
    f = np.array([k.flag for k in look])
    ok, t = r.ok[ix], r.T[ix]
    minutes = float(np.diff(t, append=t[-1])[ok].sum()) / 60
    gap = np.array([np.nan if k.gap is None else k.gap for k in look])
    seen, hid = [], []
    for k in r.ev["knock"]:
        if k["t"] and t[0] < k["t"] < t[-1] - 1:
            g = [x - k["t"] for x in t[f] if -0.03 <= x - k["t"] <= 0.6 + k["hole"]]
            (hid if k["hole"] > 0.04 else seen).append(g[0] if g else None)
    ign = {}
    for kind, most in (("jump", 80), ("walk", 80)):
        z = [k for k in r.ev["ignored"] if k["kind"] == kind and k["why"] == "swing" and r.T[i0] < k["t"] < r.T[i1 - 1] - 1.0][:most]
        v = []
        for k in z:                                                 # the model is not told of the swing: it believes the key
            q = KeyLog()
            q.ev, q.by = r.log.ev, r.log.by
            q.holds = [h for h in r.log.holds if h[1] < k["t"] - r.lag - 0.03 or h[0] > k["t"] - r.lag + 0.5]
            v.append(_first(r, k["t"], q))
        ign[kind] = _say(v)
    out = dict(false_a_minute=round(float((f & ok).sum()) / minutes, 2), minutes=round(minutes, 1), gap_p50_p90=[round(float(x), 2) for x in np.nanpercentile(gap[ok], (50, 90))],
               throws=_say(seen), throws_hidden=_say(hid), ignored_jump=ign["jump"], ignored_walk=ign["walk"])
    if listed:
        out["false"] = [[round(k.t, 2), round(k.dx), round(k.dy)] for k, o in zip(look, ok) if k.flag and o]
    return out


def holes(r: Rec, i0, i1, listed=False, secs=0.75, most=400) -> dict:
    rng, n = np.random.default_rng(0), int(round(secs * 60))
    n += n % 2
    hits = np.array(sorted(k["t"] if k["t"] else k["hp_t"] - 0.45 for k in r.ev["knock"]) or [-1e9])
    jobs = []
    for i in rng.permutation(np.arange(i0 + 120, i1 - n - 10, 2)):
        a, b = r.T[i], r.T[i + n]
        if (r.place[i - 6:i + 1] >= 0).all() and r.place[i + n] >= 0 and b - a < secs + 0.1 and r.ok[i:i + n + 1].all() and not ((hits > a - 0.03) & (hits < b + 0.02)).any():
            jobs.append(int(i))
            if len(jobs) == most:
                break
    use = []
    for i in jobs:
        f = Follow(r.map, r.log, r.motion(r.T[i]), r.lag, r.cfg)
        for j in range(i - 60, i + 1, 2):
            r.look(f, j)
        for j in range(i + 2, i + n + 1, 2):
            r.look(f, j, hidden=True)
        w, k = f.where(), i + n
        if w is None:
            use.append(False)
        elif r.place[k] == AIR:
            use.append(w.place == AIR and max(abs(w.x - r.x[k]), abs(w.y - r.y[k] + r.off)) <= 20)
        else:
            use.append(r.same(w.place, w.node, w.y, k) and abs(w.x - r.x[k]) <= 20)
    return dict(usable=[int(sum(use)), len(use)], share=round(float(np.mean(use)), 3) if use else None)


def delay(r: Rec, i0, i1, listed=False) -> dict:
    d = Delay(r.cfg.delay_most_s, r.cfg)
    got = []
    for a, _ in r.tr.c.pr["shift"]:
        i, j = np.searchsorted(r.T, (a - 0.1, a + 1.1))
        if not i0 <= i < i1:
            continue
        i += (i - i0) % 2
        look = [(float(r.T[k]), float(r.x[k]), float(r.y[k]), int(r.place[k]), int(r.node[k])) for k in range(int(i), min(int(j), r.n), 2) if r.place[k] >= 0]
        v = d.jump(a, look)
        if v is not None:
            got.append(v)
    if len(got) < 25:
        return dict(jumps=len(got))
    v = np.array(got) * 1000
    m = np.array([np.median(v[k:k + 20]) for k in range(len(v) - 19)]) - np.median(v)
    one = np.abs(v - np.median(v)) <= 15
    return dict(jumps=len(v), ms=round(float(np.median(v)), 1), capture_ms=round(r.lag * 1000, 1), one_within_15=round(float(one.mean()), 3),
                median20_within_15=round(float((np.abs(m) <= 15).mean()), 3))


def exam(r: Rec, i0, i1, listed=False) -> dict:
    pl, F, used = r.true, [], np.zeros(r.n, bool)
    c = r.tr.c
    for d, k, e in r.ends_.jumps(r.tr, lambda i: i < r.n and r.ok[i], pl):
        if i0 <= k and e < i1 and r.ok[k - 3:e + 1].all():
            used[k:e + 1] = True
            F.append(["leap" if pl[k - 1] == ROPE else "drop" if c.held(d, "down") else "jump", d + r.lag - 0.004, k, e])
    i = max(i0, 10)
    while i < i1 - 5:                                               # off a floor's end, or a rope's: no key of its own
        if not (pl[i] == AIR and pl[i - 1] in (STAND, ROPE)) or used[i]:
            i += 1
            continue
        a = i
        while i < r.n - 1 and pl[i] in (AIR, -1) and r.T[i] - r.T[a] < 2.5:
            i += 1
        if (i - a >= 6 and pl[i] in (STAND, ROPE) and r.ok[a - 8:i + 1].all() and (pl[a - 6:a] == STAND).all()
                and not any(r.T[a] - 0.2 < x + r.lag < r.T[i] for x in r.jumps) and not (pl[i] == STAND and r.y[i] - r.y[a - 1] < 8)):
            F.append(["fall", float(r.T[a - 4]), a, i])
    for f in F:                                                     # a landing named on the floor we drop from: the tracker's one-frame error
        if f[0] in ("drop", "fall"):
            n0, b = r.node[f[2] - 4], f[3]
            while b < r.n - 1 and (pl[b] in (AIR, -1) or pl[b] == STAND and r.node[b] == n0) and r.T[b] - r.T[f[2]] < 2.5:
                b += 1
            f[3] = b if r.T[b] - r.T[f[2]] < 2.5 else f[3]
    miss = [m["t"] for m in r.ev["missed"] if round(m["t"], 2) not in NOT_REAL.get(r.name, ())]
    for f in F:
        k = int(np.searchsorted(r.T, f[1], "right")) - 1            # the last look before the key acts (a fall: 4 frames before it)
        while k > f[2] - 14 and r.place[k] not in (STAND, ROPE):
            k -= 1
        f.append(k - (k - i0) % 2)
    _, _, snap = r.follow(i0, i1, want=[f[4] for f in F])
    kinds, wrong, stay, tracked, errors = {}, [], [0, 0], 0, []
    for what, t, k, e, at in F:
        b = snap.get(at)
        if b is None or b.mode not in (STAND, ROPE) or b.mode != r.place[at]:
            b = r.seat(at)                                          # (the model was not running: from the track alone)
            tracked += 1
            if b is None:
                continue
        q = forecast(b, most=max(3.0, float(r.T[e] - r.T[at]) + 0.5))
        good = r.same(q.place, q.node, q.y, e)
        if good and pl[e] == STAND:
            errors.append([round(float(r.x[e]) - q.x, 1), round(float(r.y[e] - r.off) - q.y, 1)])
        try_ = pl[e] == ROPE or any(r.T[k] - 0.03 <= m <= r.T[e] + 0.02 for m in miss)
        moved = pl[e] == ROPE or r.node[e] != r.node[at] or pl[at] == ROPE
        if not moved and not try_:
            stay[0] += good
            stay[1] += 1
            continue
        n = kinds.setdefault("rope try" if try_ else what, [0, 0])
        n[0] += good
        n[1] += 1
        if not good:
            wrong.append([round(float(r.T[k]), 2), "rope try" if try_ else what, int(r.node[at]), "said", q.place, q.node, "was", int(pl[e]), int(r.node[e]), round(q.x - float(r.x[e]))])
    a, n = sum(v[0] for v in kinds.values()), sum(v[1] for v in kinds.values())
    out = dict(right=[a, n], share=round(a / max(n, 1), 4), by_kind=kinds, same_floor=stay, from_the_track_alone=tracked)
    if errors:                                                      # [px in x, in y] each landing was off (tools/nav/sim_links.py --errors)
        out["landing_off_px"] = errors
    if listed or r.name == "H2":
        out["wrong"] = wrong
    return out


WHAT = dict(ends=ends, flags=flags, holes=holes, delay=delay, exam=exam)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=[*WHAT, "all"])
    ap.add_argument("captures", nargs="+")
    ap.add_argument("--part", default=None)
    ap.add_argument("--set", action="append", default=[])
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--list", action="store_true", help="the wrong ones, one by one")
    a = ap.parse_args(argv)
    kw = {s.split("=")[0]: type(getattr(Rules(), s.split("=")[0]))(eval(s.split("=")[1], {})) for s in a.set}
    cfg = dataclasses.replace(Rules(), **kw)
    res = {}
    for name in a.captures:
        t0 = time.perf_counter()
        r = Rec(name, cfg)
        i0, i1 = part(r, None if a.part is None else tuple(map(float, a.part.split("-"))))
        for w in WHAT if a.what == "all" else [a.what]:
            res.setdefault(name, {})[w] = WHAT[w](r, i0, i1, a.list)
            print(name, w, json.dumps(res[name][w], default=float), flush=True)
        print(f"   {name}: {time.perf_counter() - t0:.0f} s", flush=True)
    if a.out:
        a.out.write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")
    return res


if __name__ == "__main__":
    main()
