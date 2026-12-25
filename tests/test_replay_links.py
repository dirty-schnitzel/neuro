"""tools/nav/replay_links.py (PLAN-movement MV-2, session 2): its gradings on a made-up recording whose moves are the net's own come out right; a move
from outside its window, one that lands elsewhere and one that is no move of ours are told as that; the fit gives the hand back that played."""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools" / "nav"))
sys.path.append(str(Path(__file__).resolve().parent))
import replay_links as RL  # noqa: E402
from neuro.config import Body as Rules  # noqa: E402
from neuro.nav.body import Terrain  # noqa: E402
from neuro.nav.links import Hand, Net  # noqa: E402
from neuro.track.graph import Graph  # noqa: E402
from test_body import fh  # noqa: E402
from test_links import M, the_map  # noqa: E402

LAG = 0.08
PLAYED = Hand({"jump": 0.03, "drop": 0.05, "fall": 0.04, "grab": 0.02, "hold": 0.0, "down": 0.25, "top": 0.0, "leap": 0.06, "off": 0.04, "walk": 0.0})
FLOORS = (fh(1, 0, 300, 600, 300), fh(2, 200, 240, 400, 240), fh(4, 440, 100, 700, 100), fh(5, 700, 101, 900, 101))
FACTS = {"us.walk_speed": M.walk, "us.climb_speed": M.climb, "us.jump_speed": M.jump, "game.gravity": M.gravity}
KIND = {"down": ("step_on", "top"), "hold": ("step_on", "foot"), "top": ("exit", ""), "off": ("let_go", "")}


class Play:
    """A recording made move by move: its frames are the moments the tool asks for."""

    def __init__(self, secs=PLAYED):
        g = Graph(the_map(*FLOORS, ropes=((500, 100, 240),)), edges=False)
        self.net = Net(Terrain(g, Rules()), M, secs)
        self.t, self.steps, self.moves, self.jd, self.y = 0.0, [], [], [], []
        self.hand = secs

    def step(self, what, src, x, side=0, v=1.0, to=None, t0=None, **kw):
        """One step begun at x; the frames of its ends are written"""
        n, kind = self.net, what
        name = "leap up" if kind == "leap" and to is not None and to < 0 else kind
        if kind == "top":
            q = SimpleNamespace(node=n.map.ropes[-1 - src].node, x=n.map.ropes[-1 - src].x, y=n.map.ropes[-1 - src].top, t=0.0, pull=0.0)
        else:
            q = n.fly(name, src, x, side, v)
        t0 = self.t if t0 is None else t0
        y0 = x + 1.0 if src < 0 else n.map.y(src, x)
        a = len(self.y)
        self.y += [y0, q.y + 1.0 if q.node < 0 else q.y]
        self.frames = getattr(self, "frames", []) + [t0, t0 + q.t + q.pull]
        ekind, sub = KIND.get(kind, (kind, ""))
        s = dict(kind=ekind, sub=sub, src=src, dst=q.node if to is None else to, dir=side, vx0=side * v * M.walk, haste=False, hit=False, gap=0.0, a=a, b=a + 1, t0=t0,
                 t1=t0 + q.t + q.pull, x0=float(n.map.ropes[-1 - src].x if src < 0 else x), y0=y0, x1=q.x, y1=q.y, jk=t0 - LAG if kind in ("jump", "drop", "grab", "leap") else None,
                 down=False, A={"i1": a}, B={"syn": False})
        s.update(kw)
        self.steps.append(s)
        return s

    def move(self, *steps, secs=None, tc=None):
        """The steps as one move of the user, its seconds told"""
        f, e = steps[0], steps[-1]
        base = sum(self.hand[k] for k in kinds(steps))
        tc = f["t0"] - LAG if tc is None and f["kind"] != "fall" else f["t0"] if tc is None else tc
        m = dict(src=f["src"], dst=e["dst"], steps=list(steps), a=f["a"], b=e["b"], t0=f["t0"], t1=e["t1"] + base if secs is None else tc + secs, tc=tc, x0=f["x0"], haste=False, rest=0.0,
                 ropes=[s["dst"] for s in steps if s["dst"] < 0])
        m["secs"] = m["t1"] - m["tc"]
        self.frames[e["b"]] = m["t1"]
        self.moves.append(m)
        self.t = m["t1"] + 1.0
        return m

    def rec(self, hand=PLAYED):
        r = RL.Rec.__new__(RL.Rec)
        T = np.array(self.frames + [max(self.frames) + 10.0])
        jd = np.array(sorted(s["jk"] for s in self.steps if s["jk"] is not None) + self.jd)
        jd.sort()
        r.u = SimpleNamespace(steps=self.steps, moves=self.moves, f=FACTS, fh=FACTS, y=np.array(self.y + [0.0]), jd=jd, at=lambda t: int(np.searchsorted(T, t + 1e-9, "right")) - 1,
                              between=lambda a, lo, hi: a[np.searchsorted(a, lo):np.searchsorted(a, hi, "right")])
        r.F = SimpleNamespace(gkind=lambda s: {"step_on": "descend" if s["sub"] == "top" else "grab", "exit": "exit", "let_go": "let_go", "knock": "fall"}.get(s["kind"], s["kind"]))
        r.name, r.T, r.map, r.hand, r.bad, r.lag, r.nets = "made up", T, self.net.map, hand, {}, LAG, {}
        return r


def kinds(steps):
    return [{v: k for k, v in KIND.items()}.get((s["kind"], s["sub"]), s["kind"]) for s in steps]


def played(n=12):
    """Every kind of move, from points of their windows"""
    p = Play()
    for i in range(n):
        u = 0.1 + 0.8 * i / (n - 1)
        for kind, src, dst, side in (("jump", 1, 2, 0), ("jump", 1, 2, 1), ("drop", 2, 1, 0)):
            k = next(k for k in p.net.links if (k.kind, k.src, k.dst, k.side) == (kind, src, dst, side))
            p.move(p.step(kind, src, k.lo + u * (k.hi - k.lo), side))
        p.move(p.step("fall", 2, 400.0, 1))
        k = next(k for k in p.net.links if (k.kind, k.src, k.dst, k.side) == ("grab", 1, -1, 1))
        a = p.step("grab", 1, k.sure[0] + u * (k.sure[1] - k.sure[0]), 1)      # up by the rope, out at its top
        climb = (a["y1"] - 100) / M.climb
        p.move(a, p.step("top", -1, 101.0, t0=a["t1"] + climb))
        a = p.step("down", 4, 505.0)                                        # down it, and off by a leap
        y = 130.0 + 60 * u
        p.move(a, p.step("leap", -1, y, -1, 0.0, t0=a["t1"] + (y - a["y1"]) / M.climb))
    return p


def test_moves_that_are_the_nets_own_are_all_found_inside_and_told_right():
    q = RL.links(played().rec(), (0.0, 1.0))
    assert {k: v[0] == v[1] for k, v in q["has"].items()} == dict.fromkeys(("jump", "drop", "fall", "grab", "top", "down", "leap"), True)
    assert all(a == b >= 12 for a, b in q["inside"].values()) and set(q["inside"]) == {"jump", "drop", "grab", "leap"}
    assert q["ground"]["jump"] == [12, 12] and q["ground"]["drop"] == [12, 12] and q["ground"]["fall"] == [12, 12] and q["inside_exactly"][0] == q["inside_exactly"][1]


def test_a_take_off_outside_its_window_and_a_landing_elsewhere_are_told():
    p = Play()
    k = next(k for k in p.net.links if (k.kind, k.src, k.dst, k.side) == ("jump", 1, 2, 1))
    p.step("jump", 1, k.lo - 6.0, 1, to=2)                                  # it has a link (8 px), but is not inside
    p.step("jump", 1, k.lo - 2.0, 1, to=2)                                  # inside: 1 px + a frame's walk
    p.step("jump", 1, k.lo - 30.0, 1, to=2)                                 # no link
    q = RL.links(p.rec(), (0.0, 1.0))
    assert q["has"]["jump"] == [2, 3] and q["inside"]["jump"] == [1, 3] and q["inside_exactly"] == [0, 3] and q["ground"]["jump"] == [0, 3]


def test_what_is_no_move_between_grounds_is_left_out():
    p = Play()
    p.step("jump", 4, 660.0, 1, to=5)                                       # 4 and 5: one ground
    p.step("jump", 1, 300.0, to=2, gap=0.5)
    p.step("fall", 2, 400.0, 1, kind="knock")
    s = p.step("jump", 1, 300.0)
    r = p.rec()
    r.bad = {id(s): "too short"}
    q = RL.links(r, (0.0, 1.0))
    assert q["left_out"] == {"within one ground": 1, "our place lost": 1, "thrown by a mob": 1, "too short": 1} and not q["has"]


def test_the_price_is_the_delay_once_the_hand_and_the_flight():
    q = RL.prices(played().rec(), (0.0, 1.0))
    assert set(q["err"]) == {"jump", "drop", "fall", "rope up", "rope taken downwards"} and not q["no_price"]
    assert all(abs(e[0]) < 2e-3 for v in q["err"].values() for e in v), {k: [e[0] for e in v] for k, v in q["err"].items()}
    slow = Hand({**PLAYED, "jump": PLAYED["jump"] + 0.1})
    assert np.median([e[0] for e in RL.prices(played().rec(slow), (0.0, 1.0))["err"]["jump"]]) == pytest.approx(0.1, abs=2e-3)


def test_of_a_double_tap_the_first_makes_the_move():
    p = Play()
    p.t = 1.0
    s = p.step("jump", 1, 300.0)
    p.jd.append(s["t0"] - LAG)
    s["jk"] = s["t0"] - 0.01                                                # the second tap, as the feet leave
    m = p.move(s, tc=s["t0"] - 0.01)
    m["a"], m["t1"] = s["a"], s["t1"] + PLAYED["jump"]
    p.frames[s["b"]] = s["t0"] + 1 / 60                                     # (the first frame in the air)
    (_, secs, _), = RL.timed(p.rec(), (0.0, 1.0))
    assert secs == pytest.approx(LAG + s["t1"] - s["t0"] + PLAYED["jump"], abs=1e-6)


def test_the_fit_gives_the_hand_back_that_played():
    d = RL.fit(played(30).rec(Hand()))["hand_s"]
    assert {k: d[k] for k in ("jump", "drop", "fall", "grab")} == {k: pytest.approx(PLAYED[k], abs=2e-3) for k in ("jump", "drop", "fall", "grab")}
    assert d["down"] + d["leap"] == pytest.approx(PLAYED["down"] + PLAYED["leap"], abs=2e-3)     # (the made-up leap shows its hand at the move's end only)


def test_the_take_off_is_told_from_the_end_reached_first():
    p = Play()
    for side in (1, -1):
        k = next(k for k in p.net.links if (k.kind, k.src, k.dst, k.side) == ("grab", 1, -1, side))
        near = k.hi if side > 0 else k.lo                                   # the window's end nearest the rope: the far one of the walk
        p.step("grab", 1, near - side * 0.2 * (k.hi - k.lo), side, to=-1)
    v = RL.takeoff(p.rec())["grab"]
    assert [x[0] for x in v] == [pytest.approx(0.8, abs=0.01)] * 2


def test_the_pool_adds_the_captures_up(capsys):
    a = RL.links(played().rec(), (0.0, 1.0))
    b = {**a, "has": {"jump": [5, 10]}, "inside": {"jump": [5, 10]}, "ground": {"jump": [5, 10]}, "inside_exactly": [5, 10]}
    RL.pool({"A": {"links": a}, "B": {"links": b}})
    has = sum(v[0] for v in a["has"].values())
    assert f"{has + 5} of {has + 10}" in capsys.readouterr().out


def test_one_description_is_judged_against_line_1s_own():
    even = [[u, 80.0, 1.0] for u in np.linspace(0, 1, 101)]
    late = [[0.5 + u / 2, 80.0, 1.0] for u in np.linspace(0, 1, 101)]
    d = RL.describe({"REF": {"takeoff": {"grab": even}}, "K3": {"takeoff": {"grab": even}}, "K4": {"takeoff": {"grab": late}}, "N5": {"takeoff": {"grab": even[:3]}}})["grab"]
    assert d["off_line_1"] == {"Ant Tunnel IV": [0.45, 0.45], "The Murky Swamp II": [0.0, 0.0]} and d["best_one_off"] == pytest.approx(0.225, abs=0.011)


def test_the_style_file_holds_a_constant_for_every_kind():
    from neuro.nav.links import KINDS, hand
    h = hand()
    assert set(h) == set(KINDS) and all(-0.1 < v < 0.4 for v in h.values())


def test_the_take_offs_of_the_style_a_rope_in_seconds_before_the_windows_last_point_with_its_up_key_the_others_by_their_share():
    p, press = Play(), {"up": [], "down": [], "left": [], "right": [], "shift": []}
    k = next(k for k in p.net.links if (k.kind, k.src, k.dst, k.side) == ("grab", 1, -1, 1))
    j = next(k for k in p.net.links if (k.kind, k.src, k.dst, k.side) == ("jump", 1, 2, 1))
    d = next(k for k in p.net.links if (k.kind, k.src, k.dst) == ("drop", 2, 1))
    for i in range(8):
        a = p.step("grab", 1, k.hi - 10 - 5 * i, 1)
        p.move(a, p.step("top", -1, 101.0, t0=a["t1"] + 1.0))
        press["up"].append((a["jk"] + 0.05 + 0.01 * i, a["t1"] + 1.0))
        p.move(p.step("jump", 1, j.lo + 0.1 * (i + 1) * (j.hi - j.lo), 1))
        b = p.step("drop", 2, d.lo + 0.1 * (i + 1) * (d.hi - d.lo))
        p.move(b)
        press["down"].append((b["jk"] - 0.1, b["jk"] + 0.2))
        a = p.step("down", 4, 505.0)
        p.move(a, p.step("leap", -1, 150.0, -1, 0.0, t0=a["t1"] + (150.0 - a["y1"]) / M.climb))
        leap = p.steps[-1]
        press["down"].append((a["t0"], leap["jk"] - 0.2))
        press["left"].append((leap["jk"] - 0.15, leap["jk"] + 0.4))
    r = p.rec()
    r.u.pr = press
    q = RL.takes(r)
    assert [x[0] * M.walk for x in q["grab"]] == pytest.approx([10 + 5 * i for i in range(8)], abs=0.2)
    assert [x[1] for x in q["grab"]] == pytest.approx([0.05 + 0.01 * i for i in range(8)], abs=2e-3)
    assert q["jump up"] == pytest.approx([0.1 * (i + 1) for i in range(8)], abs=2e-3)
    assert [x[0] for x in q["drop"]] == pytest.approx([0.1 * (i + 1) for i in range(8)], abs=2e-3) and q["drop"][0][1:] == pytest.approx([-0.1, 0.3], abs=1e-3)
    assert q["leap"]["side_s"] == pytest.approx([0.15] * 8, abs=1e-3) and q["leap"]["down_s"] == pytest.approx([-0.2] * 8, abs=1e-3) and len(q["leap"]["share"]) == 8
    assert q["leap"]["at the top"] == [[0, 8]]                              # (the eight leaps come down on the ground)
