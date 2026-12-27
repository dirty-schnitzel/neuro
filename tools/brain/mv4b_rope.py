"""PLAN-movement MV-4b part 4: THE WAIT UNDER A ROPE'S TOP - the user's own stops for the style, and the built rule played on the user's climbs.

    python tools/brain/mv4b_rope.py fit        the style's `exit` (styles/user.move.json): `under` = every stop of theirs under an exit with a mob near it, px under the top; `wait` =
                                               how long they waited there in all, s, a climb each; on CF and K3 (cf_rope_climbs.py's rope_climbs.json)
    python tools/brain/mv4b_rope.py play [CF|K3]       THE BUILT RULE (mover.at_exit, the stops and caps drawn as the mover draws them) on the climbs of CF and K3 on the mobs' real tracks;
                                               prints, -> mv4b/rope_4c*.txt (MV-4b's own numbers: rope.txt)

A PLAY (cf_rope_path.py's, its contact test): from the first frame under 150 px, 30 looks a second, a decision acts one look later; the mobs do not care what we do. At the cap we leap off
and are back at 150 px under the top BACK_S later (the user: 1.9-4.9 s), a new stop and a new cap drawn; never on up into it. CONTACT = a body over the rope's x while our feet are from 52 px
under the top to the exit + 0.3 s. THE END OF THE LONGEST WAIT (MV-4c, config `rope_through`; `Judge`): the brain's own answers on that frame of the recording - Combat of a
Beeperz on The Murky Swamp II, the mobs in the recording's picture, the place above = its own choice among the places of the floor at the rope's top, our HP the user's -: a leap for EXP, on up
through the body (its contacts are counted apart, `through`), or the wait goes on. A leap for EXP LED TO A CAST when one of its mobs can still be shot from its place as we get there; then
we are back at 150 px after the clearing and the way up; if not, at once after the way up, and the seconds waited count. A LEAP IN A ROW = a second off one rope with no such cast between.
`rope_through` off: the rule before. WAITING = the seconds hung, a share of the play; the leaps' own time beside it. 40 draws of every climb. Beside it: every climb with the other
recording's stops and waits (none of them its own).
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import mv4b_lib as L  # noqa: E402

CLIMBS = Path(r"F:\dev\maple-corpus\work\movement-plan\careful\rope_climbs.json")
BACK_S, V, OUT = 2.6, 128.0, []


def pr(*a):
    print(*a, flush=True)
    OUT.append(" ".join(map(str, a)))


def pool(caps) -> dict:
    d = json.loads(CLIMBS.read_text(encoding="utf-8"))
    v = [z for s in caps for z in d[s] if z["held"] and z["near"] and not z["rest"] and z["end"] == "top"]
    return {"under": sorted(round(float(q[2]), 1) for z in v for q in z["stops"] if 60 <= q[2] <= 150), "wait": sorted(round(float(z["wait"]), 2) for z in v)}


def fit():
    from tools.nav.replay_links import write_style
    p = pool(("CF", "K3"))
    print({k: (len(v), np.round(np.percentile(v, (10, 50, 90)), 2).tolist()) for k, v in p.items()})
    print(write_style({**p, "fitted": {"by": "tools/brain/mv4b_rope.py fit", "on": ["CF (20261226_233516_card#0)", "K3 (20261222_205124_card#0)"]}}, part="exit"))


class Judge:
    """What the brain says at the end of the longest wait, on a recording's frame."""

    def __init__(self, w):
        sys.path.insert(0, str(HERE.parents[1] / "tests"))
        from arena_floors import Floors
        self.w, self.f = w, Floors("recorded/Beeperz-2026-12-22", map_id=10003111, seed=1, active=("Haste", "Claw Booster"))
        self.c, self.rows = self.f.brain.combat, []
        self.whr = self.c.where
        self.rho = self.f.style.rho_for("Beeperz", 10003111)
        self.asked = {}

    def look(self, i, rope, y):
        from types import SimpleNamespace
        from neuro.brain.utility.situation import Situation
        w, cp, whr = self.w, self.w.cp, self.whr
        v = [(k, n, w.mobs[k]) for k, n in w.at_frame[i] if w.mobs[k].seen[n]]
        a = lambda q, t: np.array([q(k, n, z) for k, n, z in v], t)          # noqa: E731
        box = [self.f.reg.get(f"mob.{z.kind}.body_box") for _, _, z in v]
        x0, y0 = cp.cam[i]
        nodes = [next((m[4] for m in cp.mobs[i] if abs(m[2] - z.x[n]) < 0.6 and abs(m[3] - z.y[n]) < 0.6), 0) for _, n, z in v]
        n = len(v)
        return Situation(t=float(w.T[i]), period=1 / 30, seen=True, x=w.rx[rope], y=y, place="rope", node=rope, floor=0, f=whr.f, rho=self.rho, price=self.rho, hp=cp.hp[i], hp_max=cp.hp_max[i],
                         mob_id=a(lambda k, n, z: k, np.int64), mob_kind=a(lambda k, n, z: z.kind, np.int64), mob_x=a(lambda k, n, z: z.x[n], float), mob_y=a(lambda k, n, z: z.y[n], float),
                         mob_node=np.array([q or 0 for q in nodes], np.int64), mob_seen=np.ones(n, bool), mob_live=np.ones(n, bool), mob_hp=np.full(n, np.nan), mob_ok=np.ones(n, bool),
                         mob_half=a(lambda k, n, z: H[z.kind], float), mob_body=np.array([[b[0], b[1], b[2]] for b in box], float).reshape(n, 3), ground=self.f.graph,
                         view=((x0, y0, x0 + 1366.0, y0 + 700.0), ((x0, y0, x0 + 215.0, y0 + 195.0),)), records=[SimpleNamespace(state="live", vx=w.v(k, n)) for k, n, _ in v])

    def __call__(self, i, rope, u, leapt):
        """-> "through" / "wait" / (the Pick, when we are there, when we are back at 150 px, its mobs)"""
        key = i, rope, round(u), leapt
        if key not in self.asked:
            self.asked[key] = self._ask(i, rope, u, leapt)
        return self.asked[key]

    def _ask(self, i, rope, u, leapt):
        from types import SimpleNamespace
        c, whr = self.c, self.whr
        net, top = whr.ways.net, self.w.tops[rope]
        s = self.look(i, rope, top + u)
        out = next(k for k in net.out[rope] if k.kind == "top")
        whr.goal, whr.goal_for, whr.goal_x, whr.known, whr.barren = None, set(), None, {}, {}
        g, home = c.gaps(s.f), whr.home_places
        i_, cyc = whr.in_view(s), s.f.cycle(g["off"], g["move"])
        whr.home_places = whr.P.ground == whr.P.ground_of(out.dst)          # the place above: the best of that floor
        c.pick = whr.choose(s, c._counted(s, i_), cyc, g["move"], c._casts_of)
        whr.home_places = home
        if c.pick is None:
            c.pick = SimpleNamespace(gain=0.0, secs=u / net.motion.climb, clear=0.0)
        m = c._new_way(SimpleNamespace(node=out.dst, x=self.w.rx[rope], upto=None))
        by = [] if leapt else m._landings(s, SimpleNamespace(node=rope, y=top + u, t=s.t), net.motion.climb)
        got = c._off_for(s, [(k.dst, x, t) for k, _, x, t in by], rope, top + u) if by else None
        if got is None:
            return "through" if c.may_pass(s, top) else "wait"
        p = got[1]
        assert set(whr._leap_ids) <= {k for k, n in self.w.at_frame[i] if self.w.mobs[k].seen[n]} and whr._leap_ids      # THE GATE: a mob in view, shot from its landing's ground
        back = whr.ways.rest(p.node, p.x, rope, top + 150.0)
        return p, p.secs, back, whr._leap_ids

    def cast(self, i, p, ids) -> bool:
        s = self.look(i, -1, 0.0)
        n = [j for j, k in enumerate(s.mob_id.tolist()) if k in ids]
        at = np.flatnonzero((self.whr.P.point_node == p.node) & (np.abs(self.whr.P.px - p.x) < 1.0))
        return bool(n) and bool(self.whr.P.shots(s.f, s.mob_x[n], s.mob_y[n], s.mob_body[n])[at].any())


def play(w, c, i, u, takes, px, judge=None):
    """-> (contact, seconds hung, leaps, seconds the leaps took, gone through, a contact then, leaps with a cast, leaps in a row, the longest hang)"""
    from neuro.brain.utility.mover import AGAIN_S, GO_PX, at_exit
    n, hung, leaps, back, g, texit = len(w.T), 0.0, 0, 0.0, 999.0, None
    stop, cap = takes.exit()
    cap *= CAP
    on, had, go = False, 0.0, -1.0
    leapt, through, fired, row, most = False, False, 0, 0, 0.0
    while i < n - 2:
        t = float(w.T[i])
        if texit is None and u <= 0:
            texit = t
        if texit is not None and t - texit > 0.30:
            break
        if u <= 52:
            g = min(g, w.gap(i, c["rx"], c["top"]))
        dt = float(w.T[i + 2] - t)
        mobs = []
        for k, m in w.at_frame[i]:
            z = w.mobs[k]
            if abs(z.y[m] - c["top"]) < 40.0 and z.seen[m]:
                v, x = w.v(k, m), float(z.x[m])
                lo, hi = w.ends.get(int(z.floor[m]), (x - 1e6, x + 1e6))
                mobs.append((x, H[z.kind], v if abs(v) >= 15.0 else 0.0, min(lo, x), max(hi, x)))
        there = not through and u > GO_PX and u <= stop + V * dt and at_exit(mobs, c["rx"], u, V, dt, px)
        if judge is not None and there and had >= cap:
            q = judge(i, c["r"], u, leapt)
            if q == "through":
                there, on, through = False, False, True
            elif q != "wait":
                p, secs, home, ids = q
                there = min(n - 3, int(np.searchsorted(w.T, t + secs)))
                ok = judge.cast(there, p, ids)
                row += leapt
                leaps, fired, leapt, back = leaps + 1, fired + ok, not ok, back + secs + home + (p.clear if ok else 0.0)
                i, u, on = min(n - 3, int(np.searchsorted(w.T, t + secs + home + (p.clear if ok else 0.0)))), 150.0, False
                stop, new = takes.exit()
                if ok:
                    had, cap = 0.0, new * CAP
                continue
        if on:
            hung, had = hung + dt, had + dt
            most = max(most, had)
            if judge is None and there and had >= cap:                    # off, and up again
                leaps, back = leaps + 1, back + BACK_S
                i, u, on, had = min(n - 3, int(np.searchsorted(w.T, t + BACK_S))), 150.0, False, 0.0
                stop, cap = takes.exit()
                cap *= CAP
                continue
            on = there or had < 0.3
            go = t + AGAIN_S if not on else go
        else:
            u -= V * dt if u > 0 else 0.0
            on = there and t >= go
        i += 2
    return g <= 0, hung, leaps, back, through, through and g <= 0, fired, row, most


def graded(only=()):
    import cf_rope_climbs as RC
    import cf_rope_lib as R
    from neuro.brain.utility.mover import Takes
    from neuro.config import Config
    from neuro.humanize import Humanizer
    H.update(R.HALF)
    global CAP
    px, CAP = Config().utility.rope_wait_px, Config().utility.rope_cap
    for s, need, other in (("CF", 8, "K3"), ("K3", 6, "CF")):
        if only and s not in only:
            continue
        w = R.W(s)
        judge = Judge(w)
        C = []
        for c in w.climbs:
            z = RC.one(w, c)
            u = w.y[c["i0"]:c["i1"]] - c["top"]
            k = np.flatnonzero(u <= 150.0)
            if z["end"] != "top" or z["rest"] or not len(k):
                continue
            C.append((z, c["i0"] + int(k[0]), float(u[k[0]])))
        for name, caps in (("the style's stops and waits", ("CF", "K3")), (f"{other}'s alone", (other,))):
            for rule, j in (("MV-4c's end", judge), ("MV-4b's end", None)):
                rows, most = [], 0.0
                for seed in range(40):
                    takes = Takes({"exit": pool(caps)}, Humanizer(0.25, seed))
                    v = np.array([play(w, z, i, u, takes, px, j) for z, i, u in C], float)
                    rows.append(v.sum(axis=0))
                    most = max(most, v[:, 8].max())
                m, lo, hi = np.mean(rows, axis=0), np.min(rows, axis=0), np.max(rows, axis=0)
                share = 100 * m[1] / (3600 * w.play_h)
                more = f"; gone through {m[4]:.1f}, {m[5]:.1f} of them a contact, the other contacts {m[0] - m[5]:.1f}; leaps with a cast {m[6]:.1f}, in a row {hi[7]:.0f} at most; the longest wait of a climb {most:.1f} s"
                pr(f"{s}, {rule}, {len(C)} climbs to the top, {name}: contacts {m[0]:.1f} [{lo[0]:.0f}-{hi[0]:.0f}] (needed {need}); hung {m[1]:.0f} s = {share:.1f} % of play (needed 7.5); leaps off {m[2]:.1f}, "
                   f"their time {m[3]:.0f} s = {100 * m[3] / (3600 * w.play_h):.1f} %" + (more if j else "") + f"; straight on: contacts {sum(play(w, z, i, u, takes, -1e9)[0] for z, i, u in C)}")
    (L.OUT / f"rope_4c{'_' + '_'.join(only) if only else ''}.txt").write_text("\n".join(OUT), encoding="utf-8")


H: dict = {}
CAP = 1.0

if __name__ == "__main__":
    fit() if sys.argv[1:] == ["fit"] else graded(sys.argv[2:])
