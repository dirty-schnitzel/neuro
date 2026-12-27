"""CASTS THAT SHOW NO REACTION, taken apart (PLAN-simulator, the repair 7b, B): the bot's live hunts and the engine's runs with the same brain, by the same lines. No game, no GPU.

    python tools/sim/s7b_casts.py runs HUNT SEED ...    the engine plays that hunt (neuro/sim/data/hunts.json) with the brain it was played with; what the brain was told, look by look
                                                        -> simulator-plan/s7b/runs_<hunt>/<seed>.pkl
    python tools/sim/s7b_casts.py say HUNT ...          every cast of the log that says "no reaction" gets the first reason below that fits; live | the engine, per 100 casts -> casts_<hunt>.json

THE REASONS, by what the bot's own files say (the tracker's mobs, the meters, the EXP and MP numbers); T is the time a look is dated:
  no cast          no MP fell within 0.7 s of the key: the game took no key, or the brain counts one that was none
  told late        a mob in front of him reacted when a star would have made it (the meter's step, the hit pose, the fall), but the brain had given up or was watching others
  the wrong way    he faced the other way than the brain believed: by the keys really sent (a walk key turns him, but not in a swing), or a mob on the other side reacted
  dying already    the mob the game's rule gives this cast (in the band where he and it really were when the game took the key) fell to an earlier cast before this one's stars were there
  fading in        that mob was under 0.9 s old when the stars came
  none in the band no mob was in the band then, to the side he believed he faced
  its body then    the standing mob would be in the band, the body it had in that picture (a hop of its walk, a bat's wings) was not (live: the fit names the picture; the engine's: not told)
  behind a floor   the way from his hand down to the top of its body goes through a floor (s7b_band.py)
  no reason seen   a mob in the band, alive, and nothing happened: both stars missed, or something the files do not say (s7b_sheet.py shows them)"""
import argparse
import functools
import json
import pickle
import subprocess
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\s7b")


# ---- the engine's runs ------------------------------------------------------------------------------------------------------
def watched(settings: dict) -> SimpleNamespace:
    """A run as s7b_live.live tells a hunt, and what the world knows of it (`events`). Called in the hunt's own tree."""
    from neuro.sim.events import row
    from neuro.sim.run import Run
    from neuro.sim.settings import Settings
    s = Settings.from_dict(settings)
    r = Run(s)
    r.film = []
    h = SimpleNamespace(name="", T=[], arrival=[], L=[], us=[], tag=[], mobs=[], hpof=[], hp=[], mp=[], exp=[], mode=[], fit=None)
    look, brain = r.player.look, r.player.brain
    tell = look.tell

    def told(t, events):
        q = tell(t, events)
        u = q.us
        h.T.append(q.t), h.arrival.append(t), h.L.append(look.L), h.us.append((u["x"], u["y"], u["place"], u["facing"]) if u["seen"] else None), h.tag.append(q.at)
        h.mobs.append([(m.id, m.kind, m.x, m.y, 0, m.state, m.seen) for m in q.mobs]), h.hpof.append({m.id: m.hp for m in q.mobs if m.hp is not None})
        h.hp.append(u["hp"][0]), h.mp.append(u["mp"][0]), h.mode.append((brain.__dict__.get("fg") or "COMBAT"))
        return q
    look.tell = told
    r.run()
    h.keys = [(x["t"], x["role"], x["down"]) for x in r.sent]
    h.lines = [x for _, x in r.lines + r.events_log]
    h.moves = [(q["obs"]["t"], m) for q in r.film for m in ((q["timings"]["u"]["goals"]["combat"]["terms"] if "u" in q.get("timings", {}) else {}).get("where") or {}).get("moves") or ()]
    steps, exp, k = sorted(r.exp_steps), 0, 0
    for t in h.T:
        while k < len(steps) and steps[k][0] <= t:
            exp, k = exp + steps[k][1], k + 1
        h.exp.append(exp)
    h.events, h.lag = [row(e) for e in r.world.events if e.what in ("cast", "target", "star", "kill", "birth", "hit", "act")], r.world.lag
    r.close()
    return h


def runs(a) -> None:
    sys.path[:0] = [str(HERE), str(ROOT)]
    from neuro.sim import exam as X
    q = next(h for h in X.hunts()["hunts"] if h["name"] == a.names[0])
    d = OUT / f"runs_{a.names[0]}{a.tag}"
    d.mkdir(parents=True, exist_ok=True)
    code = (f"import pickle, runpy; from neuro.sim.settings import Settings\nplay = runpy.run_path(r'{Path(__file__).resolve()}')['watched']\n"
            f"for seed in {[int(s) for s in a.names[1:]]!r}:\n    h = play({{**{q['settings']!r}, 'seed': seed}})\n    open(rf'{d}\\{{seed}}.pkl', 'wb').write(pickle.dumps(h, protocol=4))\n    print(seed, len(h.T), flush=True)")
    sys.exit(subprocess.call([sys.executable, "-c", code], cwd=X.tree_of(q["commit"]), creationflags=0x40))


# ---- a cast and what came of it ---------------------------------------------------------------------------------------------
class Hunt:
    """One hunt, live or simulated, ready to be asked."""

    def __init__(self, h, sheet, active=(), map_id: int = 0):
        import s7b_live as V
        self.map = map_id

        self.h, self.sheet, self.now = h, sheet, sheet.now(active)
        self.T, self.kt = np.array(h.T), [k[0] for k in h.keys]

        self.box, self.top = {}, {}
        for ms in h.mobs:
            for m in ms:
                if m[1] not in self.box:
                    self.box[m[1]] = _box(m[1])
        self.casts = getattr(h, "casts", None) or [{"t": float(m[1]), "what": m[2], "mob": m[3], "says": m[4].strip()} for s in h.lines if (m := V.CAST.search(s))]
        self.tracks: dict = {}                      # mob -> [(look, x, y, state, seen)]
        for i, ms in enumerate(h.mobs):
            for m in ms:
                self.tracks.setdefault(m[0], []).append((i, m[1], m[2], m[3], m[5], m[6]))
        self.first = {i: v[0][0] for i, v in self.tracks.items()}
        self.hpof = h.hpof if hasattr(h, "hpof") else self._meters()
        self.faced = self._faced()
        self.turns = {}                             # mob -> [(when, what)]: "hit", "dying", "meter"
        was, had = {}, {}
        for i, ms in enumerate(h.mobs):
            for m in ms:
                if m[5] in ("hit", "dying") and was.get(m[0]) != m[5]:
                    self.turns.setdefault(m[0], []).append((float(self.T[i]), m[5]))
                was[m[0]] = m[5]
            for k, v in self.hpof[i].items():
                if v is not None and had.get(k) != v:
                    if k not in had or v < had[k] - 1e-6:
                        self.turns.setdefault(k, []).append((float(self.T[i]), "meter"))
                    had[k] = v



    def _faced(self) -> dict:
        """{a cast's time: the way he faced, by the keys really sent}: the engine's own rule (world.World._move)."""
        ends = sorted(c["t"] for c in self.casts)
        marks = sorted([(k[0], 1, k) for k in self.h.keys if k[1] in ("left", "right")] + [(t, 2, None) for t in ends] + [(t + self.now.swing, 0, None) for t in ends], key=lambda m: m[:2])
        out, down, f, busy, last = {}, set(), 1, -1.0, "right"

        def turned(t):
            if t < busy - 1e-6 or not down:
                return f
            return 1 if (last if len(down) == 2 else next(iter(down))) == "right" else -1
        for t, what, k in marks:
            f = turned(t)
            if what == 1:
                (down.add if k[2] else down.discard)(k[1])
                last = k[1] if k[2] else last
                f = turned(t)
            elif what == 2:
                out[t], busy = f, t + self.now.swing
        return out

    def body(self, i: int, m: tuple) -> tuple | None:
        """(left, top, right, bottom) round its feet of the picture mob m was drawn with in look i; None: not told."""
        near = [g for g in (self.h.fit[i] if self.h.fit else ()) if g[0] == m[1] and abs(g[3] - m[2]) < 8 and abs(g[4] - m[3]) < 14]
        if not near:
            return None
        g = min(near, key=lambda g: abs(g[3] - m[2]) + abs(g[4] - m[3]))
        return body_of(m[1], g[1], g[2])

    def _meters(self) -> list:
        """Whose is each meter of a live look? The mob's whose body it is over."""
        out = []
        for ms, mt in zip(self.h.mobs, self.h.meters):
            q = {}
            for x, y, v in mt:
                near = [(abs(m[2] - x) + abs(m[3] + self.box[m[1]][1] - 30 - y), m[0]) for m in ms if m[6] and abs(m[2] - x) < 30 and abs(m[3] + self.box[m[1]][1] - 30 - y) < 22]
                if near and v is not None:
                    q[min(near)[1]] = v
            out.append(q)
        return out

    def at(self, t: float) -> int:
        return int(np.clip(np.searchsorted(self.T, t, "right") - 1, 0, len(self.T) - 1))

    def feet(self, t: float):
        """Our feet at t: between the looks beside it."""
        i = self.at(t)
        a, b = self.h.tag[i], self.h.tag[min(len(self.T) - 1, i + 1)]
        if a is None:
            return b
        if b is None or self.T[min(len(self.T) - 1, i + 1)] <= self.T[i]:
            return a
        w = min(1.0, max(0.0, (t - self.T[i]) / (self.T[i + 1] - self.T[i])))
        return a[0] + w * (b[0] - a[0]), a[1] + w * (b[1] - a[1])


@functools.lru_cache(None)
def _frames(kind: int) -> dict:
    from neuro.sim.world import ASSETS
    return json.loads((ASSETS / "mobs" / str(kind) / "mob.json").read_text(encoding="utf-8")).get("frames") or {}


def body_of(kind: int, pose: str, facing: str) -> tuple | None:
    """(left, top, right, bottom) round its feet in the picture "move_2" ...; None: it has none."""
    a, _, n = pose.rpartition("_")
    fr = _frames(kind).get(a) or []
    if int(n) >= len(fr) or not fr[int(n)].get("lt"):
        return None
    (left, top), (right, low) = fr[int(n)]["lt"], fr[int(n)]["rb"]
    return (left, top, right, low) if facing == "left" else (-right, top, -left, low)


def _box(kind: int) -> tuple:
    fr = _frames(kind)
    q = (fr.get("stand") or fr.get("move") or fr.get("fly") or [{}])[0]
    (left, top), (right, _) = q.get("lt") or (-30, -50), q.get("rb") or (30, 0)
    return float(left), float(top), float(right)


def lag_of(q: Hunt) -> float:
    """The key -> when the game took it, in the looks' own time: from the hit poses of the casts that did something."""
    from neuro.sim import rules as R
    late = []
    for c in q.casts:
        if c["says"] != "hit" or not (c["mob"] or "").isdigit():
            continue
        m, i = int(c["mob"]), q.at(c["t"] + 0.04)
        here, us = next((x for x in q.h.mobs[i] if x[0] == m), None), q.feet(c["t"] + 0.04)
        if here is None or us is None:
            continue
        first, _ = R.star_lands(abs(here[2] - us[0]), q.now.swing, q.sheet.flight)
        late += [t - c["t"] - first for t, what in q.turns.get(m, ()) if what == "hit" and abs(t - c["t"] - first - 0.05) < 0.15][:1]
    return float(np.median(late)) if late else 0.05


def judged(q: Hunt, says=("hit", "no reaction", "no mob in the box")) -> list:
    """Every cast of the log: where he and the mobs were when the game took it, each mob's edges and what lies across the way to it (s7b_band.py), and whether it reacted when this cast's star came."""
    from neuro.sim import rules as R
    from s7b_band import HAND, across, edges, grounds
    h, lag, g, out = q.h, lag_of(q), grounds(q.map), []
    for c in q.casts:
        if c["says"] not in says:
            continue
        tk = c["t"] + lag
        i, us = q.at(tk), q.feet(tk)
        if us is None or h.us[i] is None:
            out.append({**c, "us": None, "near": []})
            continue
        f, near = q.faced.get(c["t"], h.us[i][3]), []
        for m in h.mobs[i]:
            if m[5] not in ("live", "hit", "hidden", "dying", "offscreen"):
                continue
            d, y = (m[2] - us[0]) * f, m[3]
            first, last = R.star_lands(abs(d), q.now.swing, q.sheet.flight)
            got = [w for t, w in q.turns.get(m[0], ()) if (w == "meter" and 0.33 < t - tk < 0.75) or (w == "hit" and abs(t - tk - first) < 0.13) or (w == "dying" and abs(t - tk - last) < 0.13)]
            fell = [t - tk for t, w in q.turns.get(m[0], ()) if w == "dying" and t > c["t"] - 0.9]
            stands = (*q.box[m[1]], 0.0)
            body = q.body(i, m) or stands
            near.append({"mob": m[0], "kind": m[1], "state": m[5], "x": m[2], "y": y, "d": d, "dy": y - us[1], "body": body, "edges": edges(d, body, y - us[1], f, q.now.band),
                         "standing": edges(d, stands, y - us[1], f, q.now.band), "across": "nothing" if y + body[1] <= us[1] - HAND else across(g, us[0], us[1] - HAND, m[2], y + body[1]),
                         "reacts": bool(got), "fell": min(fell) if fell else None, "last": last, "age": float(q.T[i] - q.T[q.first[m[0]]]), "there from the start": q.first[m[0]] <= 30})
        out.append({**c, "us": us, "place": h.us[i][2], "believed": h.us[i][3], "faced": f, "near": near, "paid": _paid(q, c["t"])})
    return out


def _paid(q: Hunt, t: float) -> bool:
    mp = [x for x in q.h.mp[q.at(t - 0.03):q.at(t + 0.7) + 1] if x is not None]
    return any(a - b >= q.sheet.cost - 3 for a, b in zip(mp, mp[1:]))


def why(r: dict) -> str:
    """The first reason that fits a cast of `judged` that says "no reaction"."""
    if r["us"] is None:
        return "our place not known"
    alive = [m for m in r["near"] if m["state"] in ("live", "hit", "hidden") and not (m["fell"] is not None and m["fell"] < m["last"] - 0.13)]
    ahead = sorted((m for m in alive if m["d"] > -20), key=lambda m: m["d"])
    if not r["paid"]:
        return "no cast"
    if r["faced"] != r["believed"]:
        return "the wrong way"
    if any(m["reacts"] for m in r["near"] if m["d"] > -20):
        return "told late"
    if any(m["reacts"] for m in r["near"]):
        return "the wrong way"
    dead = [m for m in r["near"] if m not in alive and min(m["standing"]) >= 0]
    inside = [m for m in ahead if min(m["standing"]) >= 0]
    if not inside:
        return "dying already" if dead else "none in the band"
    its = [m for m in inside if min(m["edges"]) >= 0]
    if not its:
        return "its body then"
    free = [m for m in its if m["across"] != "a floor, going down"]
    if not free:
        return "behind a floor"
    return "fading in" if all(m["age"] + m["last"] < 0.9 and not m["there from the start"] for m in free) else "no reason seen"


def hunt(name: str) -> Hunt:
    """A live hunt of neuro/sim/data/hunts.json, ready to be asked."""
    import s7b_live as V
    return Hunt(V.live(name), *_who(name))


def _who(name: str) -> tuple:
    from neuro.sim import exam as X
    from neuro.sim.settings import Settings
    s = Settings.from_dict(next(h for h in X.hunts()["hunts"] if h["name"] == name)["settings"])
    sheet = X._sheet(s)
    return sheet, tuple(sheet.buffs) if s.player.options.get("buffs") else (), s.map


WHYS = ("no cast", "told late", "the wrong way", "dying already", "fading in", "none in the band", "its body then", "behind a floor", "no reason seen", "our place not known")


def say(a) -> None:
    sys.path[:0] = [str(HERE), str(ROOT)]
    for name in a.names:
        who, rows, casts = _who(name), {"live": [], "engine": []}, Counter()
        for w, h in [("live", hunt(name))] + [("engine", Hunt(pickle.loads(p.read_bytes()), *who)) for p in sorted((OUT / f"runs_{name}{a.tag}").glob("*.pkl"))]:
            q = judged(h)
            casts[w] += len(q)
            rows[w] += [{**r, "why": why(r)} for r in q if r["says"] == "no reaction"]
        n, m = casts["live"], max(1, casts["engine"])
        print(f"HUNT {name}: live {len(rows['live'])} of {n} casts with no reaction = {100 * len(rows['live']) / n:.1f} %; the engine {len(rows['engine'])} of {casts['engine']} = {100 * len(rows['engine']) / m:.1f} %")
        x, y = (Counter(r["why"] for r in rows[w]) for w in ("live", "engine"))
        for w in WHYS:
            print(f"    {w:22s} live {x[w]:3d} = {100 * x[w] / n:5.2f} %   the engine {y[w]:4d} = {100 * y[w] / m:5.2f} %")
        (OUT / f"casts_{name}{a.tag}.json").write_text(json.dumps(rows, default=float), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["runs", "say"])
    ap.add_argument("names", nargs="+")
    ap.add_argument("--tag", default="", help="of the engine's runs: runs_<hunt><tag>")
    a = ap.parse_args()
    {"runs": runs, "say": say}[a.what](a)


if __name__ == "__main__":
    main()
