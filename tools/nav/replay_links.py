"""THE LINKS AND THEIR PRICES (neuro/nav/links.py) GRADED ON RECORDED PLAY (PLAN-movement MV-2, session 2): the user's own moves between grounds
against the net built with the recorded character's facts. No game, no GPU.

    python tools/nav/replay_links.py links|prices|takeoff|all CAPTURE [...] [--part 0-0.5] [--out FILE.json] [--list]
    python tools/nav/replay_links.py fit                          the hand's constants on REF's first half -> styles/user.move.json (M8)
    python tools/nav/replay_links.py takes [REF K1]               how the user takes off, for the mover -> the same file (M8: REF and K1 alone)
    python tools/nav/replay_links.py pool FILE.json [...]         the gate's rows, pooled over the captures of those files
    python tools/nav/replay_links.py ways                         the five maps with every character's facts: a way between all grounds with
                                                                  spawn points; the seconds a rebuild takes
    python tools/nav/replay_links.py tick                         the bot's tick (tools/perf/bench.py's, on its frames) with rebuilds running beside
                                                                  it on their worker, and without: passes in turn (needs the GPU, alone)

CAPTURE  as replay_body's: REF (its first half was fitted on: graded on the second unless --part), K1 K2 K3 K4 N5 JJ2 M1 M2 M3, and H2 = MV-1's
hunt 2, the BOT's play (our name tag was lost 180-253 s into it: left out).

THE MOVES are the first wave's steps from support to support (mv_e_lib) with mv_f2_graph's names put right, less - as there - the steps
that are the extractor's or the tracker's error (its `flags`) and those with our place lost over 0.35 s. A step within one ground (two
nodes that a walk joins) is no move between grounds and is left out; so is a throw by a mob (no key of ours made it), told beside it.

  links     HAS A LINK: the net holds one of that kind and side (or straight up) between the two grounds and the take-off lies in its window +- 8 px
            (the first wave's rule). INSIDE: the take-off itself in the window at its own speed, `slack` px allowed: what the recording cannot tell
            (one frame's walk, as the feet leave between two frames, and the whole pixel); of ALL moves with a window (jump, grab, leap,
            drop), one with no link counted as outside. GROUND: the flight from the take-off at its own speed comes down on the ground landed on
  prices    the price of the whole move from the user's take-off (the capture's key delay once + hand + flight + climb + hand ...) against its seconds, from
            the commitment (the key; of a double tap the one that made the move; a fall: the last frame on the floor, no delay) to the first
            standing frame; out at a rope's top by the FEET, not the tracker's label. A move with a rest (2 s with no play key) is left out
  takes     what the mover draws from ("Decisions in force", 2026-12-24): a rope [seconds of walk before the window's last good point, the up key s after
            the jump key]; a jump up, a jump off or across: the share of the window, 0 = the end walked to first; a drop [its share, the down key s from
            the jump key, held s]; a leap: its share from the rope's top, the side key's lead, when the climb key comes up from the jump key;
            `at the top`: of the times they got onto the floor at a rope's top, how many by a leap
  takeoff   where in the link's window the user takes off, 0 = the end walked to first, 1 = the far one: p10 / p50 / p90 by kind
"""
import argparse
import collections
import json
import re
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent / "brain"), str(ROOT)]
from neuro.config import Body as Rules  # noqa: E402
from neuro.nav.body import ROPE, STAND, Motion, Terrain  # noqa: E402
from neuro.nav.links import STYLES, Hand, Net, Nets, hand  # noqa: E402

LEFT_OUT = {"H2": ((180.0, 253.0),)}
SLACK = 1.0                             # px: the feet's x is a whole pixel; + one frame's walk
NEAR = 8.0                              # px: mv_f_graph's "taken off inside its window"
WINDOWED = ("jump", "grab", "leap", "drop")
GROUPS = ("jump", "drop", "fall", "rope up", "rope up, taken standing", "rope left by a jump", "rope taken downwards")
MAPS = {"Line 1": 10003061, "Transfer Area": 10003062, "The Murky Swamp II": 10003111, "Ant Tunnel IV": 10005063, "Henesys Hunting Ground II": 10001011}


class Rec:
    """One capture: its moves, and the net of its character's facts at each of them."""

    def __init__(self, name: str, hand_: Hand, cfg: Rules | None = None):
        argv, sys.argv = sys.argv, [sys.argv[0]] + [name]           # (mv_f2_graph reads the card captures' names there)
        try:
            import mv_e_lib as E
            import mv_f2_graph as F
            F.I.register(*([name] if name in F.I.CARD else []))
            E.CAPS.setdefault("JJ2", E.L.CAPS["JJ2"])
            self.F, self.u = F, F.load(name)
        finally:
            sys.argv = argv
        u = self.u
        self.name, self.g, self.T, self.hand = name, u.g, u.T, hand_
        F.relabel(u, self.g)
        self.bad = F.flags(u, self.g)
        self.map = Terrain(self.g, cfg or Rules())
        self.nets = {}
        self.lag = float(np.median([j["to_fit"] for j in u.d.jumps() if j.get("fit") and j["rms"] < 1.5]))

    def net(self, haste: bool) -> Net:
        f = self.u.fh if haste else self.u.f
        m = Motion(f["us.walk_speed"], f["us.climb_speed"], f["us.jump_speed"], f["game.gravity"])
        if m not in self.nets:
            self.nets[m] = Net(self.map, m, self.hand)
        return self.nets[m]

    def ok(self, a: float, b: float, span) -> bool:
        t0, d = self.T[0], self.T[-1] - self.T[0]
        lo, hi = span or ((0.5, 1.0) if self.name == "REF" else (0.0, 1.0))
        return t0 + lo * d <= a and b <= t0 + hi * d + 1e-3 and not any(a < q and b > p for p, q in LEFT_OUT.get(self.name, ()))

    def step(self, s) -> dict | None:
        """A step as a take-off of the net: kind, node, its x (y on a rope), side, the speed as a share of the walk. None: no such take-off."""
        gk, sub = self.F.gkind(s), s["sub"]
        kind = {"exit": "top", "let_go": "off", "descend": "down"}.get(gk, gk)
        if s["kind"] == "step_on" and sub == "foot":
            kind = "hold"
        elif s["kind"] == "catch" and sub != "drop":
            kind = "catch"                                          # out of a fall, no jump key
        side = int(s["dir"]) if kind in ("jump", "grab", "leap", "fall") else 0
        w = self.net(s["haste"]).motion.walk
        v = min(max(s["vx0"] * side / w, 0.0), 1.0) if side else 0.0
        x = s["x0"]
        if s["src"] < 0:                                            # a leap leaves where its key acts: the tracker calls it `rope` 0.06 s longer
            i = min(self.u.at(s["jk"] + self.lag), s["a"]) if kind == "leap" and s["jk"] is not None else s["a"]
            x = float(self.u.y[i]) - 1.0                            # (the feet are read 1 px low)
        if s["src"] > 0:
            f = self.map.floors[s["src"]]
            x = min(max(x, f.left + 0.01), f.right - 0.01)
        else:
            r = self.map.ropes[-1 - s["src"]]
            x = min(max(x, r.top + 1.0), r.bottom)
        return dict(kind=kind, node=int(s["src"]), x=float(x), side=side, v=v)

    def fly(self, n: Net, z: dict, to: int):
        """Its flight; a leap holds up when it ended on a rope."""
        kind = "leap up" if z["kind"] == "leap" and to < 0 else z["kind"]
        x = z["x"]
        if kind == "fall":
            f = self.map.floors[z["node"]]
            x = f.right if z["side"] > 0 else f.left
        return n.fly(kind, z["node"], x, z["side"], max(z["v"], 0.05) if kind == "fall" else z["v"])

    def moves_between(self, span) -> tuple:
        """-> ([(step, its take-off)] between two grounds, what was left out)"""
        out, left = [], collections.Counter()
        for s in self.u.steps:
            if s["src"] == s["dst"] or not self.ok(s["t0"], s["t1"], span):
                continue
            n = self.net(s["haste"])
            if n.ground.get(s["src"], s["src"]) == n.ground.get(s["dst"], s["dst"]):
                left["within one ground"] += 1
            elif s["gap"] > 0.35 and not s["B"]["syn"]:
                left["our place lost"] += 1
            elif id(s) in self.bad:
                left[self.bad[id(s)]] += 1
            elif s["kind"] == "knock" or s["kind"] == "fall" and s["hit"]:
                left["thrown by a mob"] += 1
            else:
                out.append((s, self.step(s)))
        return out, left


# ---------------------------------------------------------------------------------------------------- the gradings
def links(r: Rec, span=None, listed=False) -> dict:
    steps, left = r.moves_between(span)
    has, inside, ground = collections.defaultdict(lambda: [0, 0]), collections.defaultdict(lambda: [0, 0]), collections.defaultdict(lambda: [0, 0])
    exact, missing, wrong = [0, 0], [], []
    for s, z in steps:
        n, kind = r.net(s["haste"]), z["kind"]
        k = None
        for side in dict.fromkeys((z["side"], 0)) if kind in ("jump", "grab") else (z["side"],):
            k = k or n.find(kind, z["node"], z["x"], side, s["dst"], z["v"], NEAR)
        has[kind][0] += k is not None
        has[kind][1] += 1
        row = [round(s["t0"] - r.T[0], 2), kind, s["src"], s["dst"], z["side"], round(z["x"]), round(z["v"], 2)]
        off = None
        if kind in WINDOWED:
            off = INFTY
            if k is not None:
                lo, hi = n.window(k, z["v"])
                off = max(lo - z["x"], z["x"] - hi, 0.0)
            slack = SLACK + (n.motion.climb if s["src"] < 0 else n.motion.walk) / 60
            inside[kind][0] += off <= slack
            inside[kind][1] += 1
            exact[0] += off <= 0
            exact[1] += 1
        if k is None or off is not None and off > SLACK + n.motion.walk / 60:
            missing.append(row + ["no link" if k is None else f"{off:.1f} px outside", round(s["x1"]), round(s["y1"] - s["y0"])])
        if s["src"] > 0 and s["dst"] > 0 and kind in ("drop", "fall", "jump"):
            q = r.fly(n, z, s["dst"])
            good = q.mode == STAND and n.ground[q.node] == n.ground[s["dst"]]
            name = kind if kind != "jump" or z["side"] else "jump straight up"
            ground[name][0] += good
            ground[name][1] += 1
            if not good:
                wrong.append(row + ["the flight", q.node, round(q.x), "was at", round(s["x1"])])
    out = dict(has=dict(has), inside=dict(inside), inside_exactly=exact, ground=dict(ground), left_out=dict(left))
    if listed:
        out.update(missing=missing, wrong=wrong)
    return out


INFTY = float("inf")


def timed(r: Rec, span) -> list:
    """Every floor -> floor move between two grounds that is the user's own: [(move, its seconds, its steps' take-offs)]"""
    out, u = [], r.u
    for m in u.moves:
        n = r.net(m["haste"])
        if n.ground[m["src"]] == n.ground[m["dst"]] and not m["ropes"] or not r.ok(m["t0"], m["t1"], span) or m["rest"] >= 2:
            continue
        ss = m["steps"]
        if any(id(s) in r.bad or s["kind"] == "knock" or s["hit"] or s["gap"] > 0.35 and not s["B"]["syn"] for s in ss):
            continue
        f, e, tc, end = ss[0], ss[-1], m["tc"], m["t1"]
        if f["jk"] is not None and (r.T[m["a"]] + r.T[m["a"] + 1]) / 2 - tc < 0.04:     # tapped twice: the first tap made it
            k = u.between(u.jd, r.T[m["a"]] - 0.2, r.T[m["a"]] + 0.05)
            if len(k) and r.T[m["a"]] - k[0] > 0.04:
                tc = float(k[0])
        if e["kind"] == "exit":                                     # by the feet: the first frame at the rope's end, and one more
            b, top = m["b"], r.map.ropes[-1 - e["src"]].top
            i = next((j for j in range(max(ss[0]["b"], b - 40), b + 1) if u.y[j] <= top), b)
            end = float(r.T[min(i + 1, b)])
        out.append((m, end - tc, [r.step(s) for s in ss]))
    return out


def group(m, zs) -> str:
    if not m["ropes"]:
        return zs[0]["kind"]
    if zs[-1]["kind"] == "top":
        return "rope up, taken standing" if zs[0]["kind"] == "hold" else "rope up" if zs[0]["kind"] != "down" else "rope taken downwards"
    return "rope taken downwards" if m["steps"][-1]["y0"] > m["steps"][0]["y1"] + 8 or zs[0]["kind"] == "down" else "rope left by a jump"


def parts(r: Rec, m, zs) -> tuple:
    """The move's seconds by the flight alone, and the kinds of its links (each owes the hand's constant); None: the flight ends elsewhere."""
    n, secs, y = r.net(m["haste"]), 0.0, None
    for s, z in zip(m["steps"], zs):
        if z["kind"] == "catch" or z["kind"] == "walk":
            return None, ()
        if y is not None:                                           # on the rope: from where the flight left us to where the user left it
            secs += abs((r.map.ropes[-1 - s["src"]].top if z["kind"] == "top" else r.map.ropes[-1 - s["src"]].bottom if z["kind"] == "off" else z["x"]) - y) / n.motion.climb
        if z["kind"] == "top":
            y = None
            continue
        q = r.fly(n, z, s["dst"])
        if q.mode != (ROPE if s["dst"] < 0 else STAND) or s["dst"] < 0 and q.node != s["dst"] or s["dst"] > 0 and n.ground[q.node] != n.ground[s["dst"]]:
            return None, ()
        secs += q.t + q.pull
        y = q.y if s["dst"] < 0 else None
    return secs, tuple(z["kind"] for z in zs)


def rows_of(r: Rec, span) -> list:
    """[(group, the user's seconds, the flight's with the key's delay, its kinds, px to the first rope, time)]"""
    out = []
    for m, secs, zs in timed(r, span):
        base, kinds = parts(r, m, zs)
        far = abs(r.map.ropes[-1 - m["ropes"][0]].x - m["x0"]) if m["ropes"] else 0.0
        if base is not None and kinds[0] != "fall":
            base += r.lag
        out.append((group(m, zs), float(secs), base, kinds, float(far), round(float(m["t0"] - r.T[0]), 2)))
    return out


def prices(r: Rec, span=None, listed=False) -> dict:
    """The errors of the price, price - user, by group: [error, px to the rope, time, the user's seconds]"""
    err, none = collections.defaultdict(list), collections.Counter()
    for g, secs, base, kinds, far, t in rows_of(r, span):
        if base is None:
            none[g] += 1
        else:
            err[g].append([round(base + sum(r.hand.get(k, 0.0) for k in kinds) - secs, 4), round(far), t, round(secs, 3)])
    return dict(err=dict(err), no_price=dict(none), lag=round(r.lag, 4))


def takeoff(r: Rec, span=None, listed=False) -> dict:
    """[where in the window, its width, the speed] of every take-off with a link, by kind."""
    out = collections.defaultdict(list)
    for s, z in r.moves_between((0.0, 1.0))[0]:
        kind = z["kind"]
        if kind not in WINDOWED:
            continue
        n = r.net(s["haste"])
        k = n.find(kind, z["node"], z["x"], z["side"], s["dst"], z["v"], NEAR)
        if k is None:
            continue
        lo, hi = n.window(k, z["v"])
        a = min(max((z["x"] - lo) / (hi - lo), 0.0), 1.0)
        dy = s["y1"] - s["y0"]
        name = kind if kind != "jump" else "jump up" if dy < -4 else "jump off or across"
        name += "" if z["side"] or kind == "drop" else ", straight up"
        out[name].append([round(1 - a if z["side"] < 0 and kind != "leap" else a, 3), round(hi - lo, 1), round(z["v"], 2)])
    return dict(out)


def takes(r: Rec, span=None) -> dict:
    """The take-offs and the keys about them, one by one (the module's text, `takes`)."""
    out = {"grab": [], "jump up": [], "jump off or across": [], "drop": [], "leap": {"share": [], "side_s": [], "up_s": [], "down_s": []}}
    pr = {k: sorted(r.u.pr.get(k, ())) for k in ("up", "down", "left", "right")}
    tops = [0, 0]                           # onto the floor at a rope's top: by a leap, of all
    for s, z in r.moves_between(span or (0.0, 1.0))[0]:
        kind, jk = z["kind"], s["jk"]
        if s["src"] < 0 < s["dst"] and kind in ("top", "leap"):
            n = r.net(s["haste"])
            top = r.map.ropes[-1 - s["src"]].node
            if top and n.ground[top] == n.ground[s["dst"]]:
                tops[0] += kind == "leap"
                tops[1] += 1
        if kind not in WINDOWED or jk is None:
            continue
        n = r.net(s["haste"])
        k = n.find(kind, z["node"], z["x"], z["side"], s["dst"], z["v"], NEAR)
        if k is None:
            continue
        lo, hi = n.window(k, z["v"])
        a = min(max((z["x"] - lo) / (hi - lo), 0.0), 1.0)
        a = round(1 - a if z["side"] < 0 and kind != "leap" else a, 4)
        if kind == "grab" and z["side"]:
            up = [d for d, u in pr["up"] if u > jk + 0.02 and d < s["t1"]]
            if up:
                back = hi - z["x"] if z["side"] > 0 else z["x"] - lo
                out["grab"].append([round(back / n.motion.walk, 4), round(up[-1] - jk, 4)])
        elif kind == "jump" and z["side"]:
            out["jump up" if s["y1"] - s["y0"] < -4 else "jump off or across"].append(a)
        elif kind == "drop":
            dn = [(d, u) for d, u in pr["down"] if u > jk and d < jk]
            if dn:
                out["drop"].append([a, round(dn[-1][0] - jk, 4), round(dn[-1][1] - dn[-1][0], 4)])
        elif kind == "leap" and z["side"]:
            q = out["leap"]
            q["share"].append(a)
            q["side_s"] += [round(jk - d, 4) for d, u in pr["left" if z["side"] < 0 else "right"] if d < jk < u and jk - d < 1.0][-1:]
            q["up_s"] += [round(u - jk, 4) for d, u in pr["up"] if d < jk < u][-1:] if s["dst"] > 0 else []
            q["down_s"] += [round(u - jk, 4) for d, u in pr["down"] if jk - 0.7 < u < jk][-1:]
    out["leap"]["at the top"] = [tops]
    return out


WHAT = dict(links=links, prices=prices, takeoff=takeoff)


# ---------------------------------------------------------------------------------------------------- the fit
def fit(r: Rec | None = None) -> dict:
    """The hand's constants, medians on REF's first half, its key delay taken off. jump, drop, fall: the move's seconds over the flight's; leap: from its
    own key; grab, hold, down: what is left of the whole moves - up from a jump, up from standing, down to a leap - when the flight, the climb and the
    leap are taken off (the tracker's first frame on the rope is no moment of the game's: its label comes within 7 px of the rope)."""
    r = r or Rec("REF", Hand())
    v, ms = collections.defaultdict(list), timed(r, (0.0, 0.5))
    for m, secs, zs in ms:
        n, ss, z = r.net(m["haste"]), m["steps"], zs[0]
        q = r.fly(n, z, ss[0]["dst"])
        ends = q.mode == (ROPE if ss[0]["dst"] < 0 else STAND) and (q.node == ss[0]["dst"] or n.ground.get(q.node) == n.ground.get(ss[0]["dst"], 0))
        if ends and z["kind"] in ("jump", "drop", "fall"):
            v[z["kind"]].append(secs - q.t - (0.0 if z["kind"] == "fall" else r.lag))
        for s, z in zip(ss, zs):
            if z["kind"] == "leap" and s["jk"] is not None:
                q = r.fly(n, z, s["dst"])
                if q.mode == (ROPE if s["dst"] < 0 else STAND) and (q.node == s["dst"] or s["dst"] > 0 and n.ground[q.node] == n.ground[s["dst"]]):
                    v["leap"].append(s["t1"] - s["jk"] - r.lag - q.t - q.pull)
    out = {k: float(np.median(x)) for k, x in v.items()}
    out["top"] = 0.0                                                # (the climb's end is the floor)
    for kind, first, last in (("grab", "grab", "top"), ("hold", "hold", "top"), ("down", "down", "leap")):
        for m, secs, zs in ms:
            base, kinds = parts(r, m, zs)
            if base is not None and kinds == (first, last):
                v[kind].append(secs - base - r.lag - sum(out[k] for k in kinds if k != kind))
        out[kind] = float(np.median(v[kind])) if v[kind] else 0.0
    out["walk"], out["off"] = 0.0, out["fall"]                      # (off a rope's lower end: once in this half; no key makes it, as a fall)
    say = {k: dict(n=len(x), p10_p50_p90=[round(float(q), 3) for q in np.percentile(x, (10, 50, 90))]) for k, x in v.items() if x}
    return dict(hand_s={k: round(x, 4) for k, x in sorted(out.items())}, fitted=dict(by="tools/nav/replay_links.py fit", on="REF, its first half", its_key_delay_s=round(r.lag, 4), spread=say))


def write_style(d: dict, name="user", part="links") -> Path:
    f = STYLES / f"{name}.move.json"
    was = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"v": 1, "name": name}
    text = json.dumps({**was, part: d}, indent=1)
    text = re.sub(r"\[[^{}]*?\](?=,?\n +[\"}])", lambda m: re.sub(r"\s+", " ", m[0]).replace("[ ", "[").replace(" ]", "]"), text)      # (a list: one line)
    f.write_text(text + "\n", encoding="utf-8", newline="\n")
    return f


def merged(parts: list) -> dict:
    """The take-offs of several captures as one description, sorted."""
    out = {}
    for k, v in parts[0].items():
        out[k] = {q: sorted(x for p in parts for x in p[k][q]) for q in v} if isinstance(v, dict) else sorted(x for p in parts for x in p[k])
    return out


# ---------------------------------------------------------------------------------------------------- the gate's rows
def share(a, b) -> str:
    return f"{a:.0f} of {b} = {100 * a / b:.1f} %" if b else "-"


def pool(res: dict) -> None:
    caps = list(res)
    print("captures", caps)

    def table(title, what, pick):
        print(f"\n== {title}")
        for k in sorted({k for c in caps for k in res[c]["links"][what]}):
            v = [res[c]["links"][what].get(k, [0, 0]) for c in caps]
            print(f"  {k:18s} ALL {share(sum(a for a, _ in v), sum(b for _, b in v)):24s} | " + " | ".join(share(*x) for x in v))
        v = [[sum(x[i] for k, x in res[c]["links"][what].items() if pick(k)) for i in (0, 1)] for c in caps]
        print(f"  {'POOLED':18s} ALL {share(sum(a for a, _ in v), sum(b for _, b in v)):24s} | " + " | ".join(share(*x) for x in v))
    if all("links" in res[c] for c in caps):
        table("the user's moves that have a link", "has", lambda k: True)
        table("the take-off inside its window (of all moves with a window)", "inside", lambda k: True)
        v = [res[c]["links"]["inside_exactly"] for c in caps]
        print(f"  with no slack      ALL {share(sum(a for a, _ in v), sum(b for _, b in v))}")
        table("the ground landed on told by the flight", "ground", lambda k: True)
        print("  left out:", {c: res[c]["links"]["left_out"] for c in caps})
    if all("prices" in res[c] for c in caps):
        print("\n== |price - user|, s: p50 / p90, signed p50 (n)")

        def say(v):
            e = np.array([x[0] for x in v])
            return f"{np.median(abs(e)):.3f} / {np.percentile(abs(e), 90):.3f}, {np.median(e):+.3f} ({len(e)})" if len(e) else "-"
        E = {c: res[c]["prices"]["err"] for c in caps}
        for name, gs in (("jumps, drops, falls", GROUPS[:3]), ("ropes, all kinds", GROUPS[3:]), *((g, (g,)) for g in GROUPS)):
            v = [[x for g in gs for x in E[c].get(g, [])] for c in caps]
            print(f"  {name:26s} ALL {say(sum(v, [])):34s} | " + " | ".join(say(x) for x in v))
        ups = [x for c in caps for x in E[c].get("rope up", [])]
        for a, b in ((0, 70), (70, 85), (85, 999)):
            print(f"  rope up jumped at from {a}-{b} px   {say([x for x in ups if a <= x[1] < b])}")
        for name, gs in (("jumps, drops, falls", GROUPS[:3]), ("ropes", GROUPS[3:])):
            w = sorted((x for c in caps for g in gs for x in E[c].get(g, [])), key=lambda x: x[3])[-max(1, sum(len(E[c].get(g, [])) for c in caps for g in gs) // 10):]
            print(f"  the slowest tenth, {name}: {say(w)}")
        print("  no price (the flight ends elsewhere):", {c: res[c]["prices"]["no_price"] for c in caps}, " key delays", {c: res[c]["prices"]["lag"] for c in caps})
    if all("takeoff" in res[c] for c in caps):
        print("\n== the take-off in its window, 0 = the end reached first, 1 = the far one: p10 / p50 / p90 (n), the windows' width p50")
        for k in sorted({k for c in caps for k in res[c]["takeoff"]}):
            print(f"  {k:28s} " + " | ".join(f"{c} " + (lambda v: "/".join(f"{q:.2f}" for q in np.percentile([x[0] for x in v], (10, 50, 90))) + f" ({len(v)}) {np.median([x[1] for x in v]):.0f} px"
                                                                if len(v) else "-")(res[c]["takeoff"].get(k, [])) for c in caps))
        print("\n== one description of the take-off for the four maps?")
        describe(res)


DESCRIBED = {"Line 1": ("REF", "K1"), "Ant Tunnel IV": ("K4", "M1", "M2"), "The Murky Swamp II": ("K3", "M3"), "Henesys Hunting Ground II": ("N5",)}


def describe(res: dict, least: int = 10) -> dict:
    """Does one description (p10 / p50 / p90) cover the user's take-offs on the four maps within 0.15 of the window? By kind, in the window's own units and
    in px before its far end (the last good point, told in shares of the window too): how far each map is off Line 1's own description - the style is
    fitted on REF and K1 (stop rule M8) - and by how much the best one description of all would be off."""
    out = {}
    for kind in ("grab", "jump up", "jump off or across", "drop", "leap"):
        q = {}
        for m, cs in DESCRIBED.items():
            v = np.array([x for c in cs for x in res.get(c, {}).get("takeoff", {}).get(kind, [])], float)
            if len(v) >= least:
                w = float(np.median(v[:, 1]))
                q[m] = (np.percentile(v[:, 0], (10, 50, 90)), np.percentile((1 - v[:, 0]) * v[:, 1], (10, 50, 90)), w, len(v))
        if "Line 1" not in q or len(q) < 2:
            continue
        a, b = q["Line 1"][:2]
        off = {m: (np.abs(u - a).max(), (np.abs(x - b) / w).max()) for m, (u, x, w, _) in q.items() if m != "Line 1"}
        U = np.array([u for u, *_ in q.values()])
        out[kind] = dict(maps={m: dict(n=n, window_px=round(w), units=u.round(2).tolist(), px=x.round().tolist()) for m, (u, x, w, n) in q.items()},
                         off_line_1={m: [round(float(z), 2) for z in o] for m, o in off.items()}, best_one_off=round(float((U.max(0) - U.min(0)).max() / 2), 2))
        print(f"  {kind}: off Line 1's description at most, in the window's units / in px before its far end: "
              + ", ".join(f"{m} {o[0]:.2f} / {o[1]:.2f} ({q[m][3]})" for m, o in off.items()) + f" | the best one description of all: {out[kind]['best_one_off']}")
        for m, (u, x, w, n) in q.items():
            print(f"      {m:26s} n {n:3d}, window {w:3.0f} px: " + " / ".join(f"{z:.2f}" for z in u) + "   " + " / ".join(f"{z:.0f}" for z in x) + " px")
    return out


# ---------------------------------------------------------------------------------------------------- the ways
def ways() -> dict:
    from test_links import characters
    from neuro.brain.utility.places import Places
    from neuro.config import Config
    from neuro.track.graph import Graph
    out = {}
    for name, i in MAPS.items():
        g = Graph.for_map(i, ROOT / "assets" / "mcw", edges=False)
        t, p = Terrain(g), Places(g, Config().utility)
        p.cut(400.0)
        pts = list(zip(p.point_node.tolist(), p.px.tolist()))
        ns = None
        for who, m in characters().items():
            if ns is None:
                ns, secs = Nets(t, m, hand(), pts), None
            else:                                                   # as in a hunt: asked for, built beside, taken
                t0 = time.perf_counter()
                ns.follow(m)
                ns.wait()
                secs = round(time.perf_counter() - t0, 2)
                ns.follow(m)
                assert ns.failed is None and ns.now.net.motion == m, ns.failed
            tab = ns.now
            spawn = sorted({p.ground_of(int(n)) for n in g.spawn_node} - {None})
            first = [next(j for j, (n, _) in enumerate(pts) if p.ground_of(n) == s) for s in spawn]
            D = np.array([tab.secs(*pts[j])[first] for j in first])
            out[f"{name}, {who}"] = dict(grounds=len(spawn), no_way=int((~np.isfinite(D)).sum()), links=len(tab.net.links), rebuild_s=secs,
                                         longest_s=round(float(D[np.isfinite(D)].max()), 1))
            print(f"{name}, {who}:", out[f"{name}, {who}"], flush=True)
    return out


def tick(passes: int = 40) -> dict:
    """The tick's ms, every other pass over the bench's frames with one rebuild after another on the worker."""
    sys.path.insert(0, str(ROOT / "tools" / "perf"))
    import bench
    import cv2
    from test_links import characters
    from neuro.brain.utility.places import Places
    from neuro.capture import normalize
    from neuro.config import Config
    from neuro.nav.sim import SimDriver
    from neuro.procperf import prefer_performance
    from neuro.track.graph import Graph
    print(prefer_performance())
    g = Graph.for_map(MAPS["Line 1"], ROOT / "assets" / "mcw", edges=False)         # the largest table of the five
    p = Places(g, Config().utility)
    p.cut(400.0)
    who = list(characters().values())
    ns = Nets(Terrain(g), who[0], hand(), list(zip(p.point_node.tolist(), p.px.tolist())))
    per, me, brain, rig = bench.build(bench.ANT4)
    imgs = [cv2.imread(str(f)) for f in bench.fixture_frames()]
    big, drv, t, rows, built = cv2.resize(imgs[0], bench.SCREEN), SimDriver(), 0.0, {False: [], True: []}, 0
    for n in range(passes):
        on = n % 2 == 1
        for i, img in enumerate(imgs):
            if on and not ns.building:                              # the facts change and change again
                ns._kept.clear()
                ns.follow(who[1 + built % (len(who) - 1)]._replace(walk=150.0 + built % 7))
                built += 1
            t += 0.06
            t0 = time.perf_counter()
            normalize(big)
            obs = per.observe(img, t)
            drv.keys(t)
            brain.step(t, obs, me.update(t, obs.me_map, obs.map_pos, drv.want), drv)
            if n > 1 and i:
                rows[on].append(1000 * (time.perf_counter() - t0))
        ns.wait()
    out = {("with a rebuild" if on else "without"): dict(ticks=len(v), **{f"p{q}": round(float(np.percentile(v, q)), 1) for q in (50, 90, 99)}, max=round(max(v), 1))
           for on, v in rows.items()}
    print(json.dumps({**out, "rebuilds": built}, indent=1))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=[*WHAT, "all", "fit", "takes", "pool", "ways", "tick"])
    ap.add_argument("captures", nargs="*")
    ap.add_argument("--part", default=None)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--list", action="store_true", help="the missing and the wrong ones, one by one")
    a = ap.parse_args(argv)
    if a.what == "fit":
        d = fit()
        print(json.dumps(d, indent=1), "\n->", write_style(d))
        return d
    if a.what == "takes":
        names = a.captures or ["REF", "K1"]
        d = merged([takes(Rec(c, hand())) for c in names])
        v = d["leap"]["at the top"]
        d["leap"]["at the top"] = round(sum(a for a, _ in v) / max(1, sum(b for _, b in v)), 3)
        d["fitted"] = dict(by="tools/nav/replay_links.py takes", on=names)
        print({k: len(v) for k, v in d.items() if isinstance(v, list)}, {k: len(v) if isinstance(v, list) else v for k, v in d["leap"].items()}, "->", write_style(d, part="takeoff"))
        return d
    if a.what == "pool":
        res = {}
        for f in a.captures:
            for c, v in json.loads(Path(f).read_text(encoding="utf-8")).items():
                res.setdefault(c, {}).update(v)
        pool(res)
        return res
    if a.what in ("ways", "tick"):
        sys.path.append(str(ROOT / "tests"))
        return ways() if a.what == "ways" else tick()
    res = {}
    f = STYLES / "user.move.json"
    for name in a.captures:
        t0 = time.perf_counter()
        r = Rec(name, hand() if f.exists() else Hand())
        span = None if a.part is None else tuple(map(float, a.part.split("-")))
        for w in WHAT if a.what == "all" else [a.what]:
            res.setdefault(name, {})[w] = WHAT[w](r, span, a.list)
        print(f"   {name}: {time.perf_counter() - t0:.0f} s", flush=True)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(res, default=float), encoding="utf-8")
    pool(res)
    return res


if __name__ == "__main__":
    main()
