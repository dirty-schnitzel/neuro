"""tools/sim/s5_throw.py's held worlds (PLAN-simulator step 5's gate (a), 5b): our body and the mobs are where a recording had them. Whom a mob of the tape may touch; the stars are not asked."""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from neuro.nav.body import STAND
from neuro.sim import world as W
from neuro.sim.sheet import Sheet

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools" / "sim"))
HG2, SECONDS, FPS = 10001011, 6.0, 60


@pytest.fixture(scope="module")
def held():
    """We stand still for 6 s, a mob on us. `live`: at which frames the tracker saw it alive; `died`: when it fell there."""
    pytest.importorskip("s4_gate")
    import s5_throw as S
    m = W.map_of(HG2)
    f = m.terrain.floors[m.start]
    x, n = (f.left + f.right) / 2, int(SECONDS * FPS)
    kind = next(k for k, v in m.files.items() if v["frames"].get("move"))

    def make(live, died=None):
        T, i = np.arange(n) / FPS, np.arange(n)
        r = SimpleNamespace(lag=0.05, off=0.0, place=np.full(n, STAND), node=np.full(n, m.start), x=np.full(n, x), y=np.full(n, f.y(x)))
        v = SimpleNamespace(id=7, kind=kind, f=i, x=np.full(n, x), y=np.full(n, f.y(x)), n=np.full(n, m.start), live=live(T), lf=i[live(T)], t0=0.0, t1=SECONDS, died=died)
        tape = SimpleNamespace(name="N5", map_id=HG2, r=r, T=T, keys=[], cp=SimpleNamespace(), order=[v], last={}, blow={}, rid=lambda i: i, c=SimpleNamespace(swing=lambda t: 0.6))
        w = S.Held(tape, Sheet("Neuralz"))
        w.begin(0.0, 1, w.body, (), 1, -W.INF, [], [], "right")
        assert w.put(v, 0, 0.0, 0, None) is not None
        return w
    return make


def touches(w, until=SECONDS - 0.1) -> list:
    w.run(until)
    return [e.t for e in w.events if e.what == "touch"]


def test_a_mob_the_tracker_sees_alive_touches_every_1_5_s(held):
    assert touches(held(lambda t: t >= 0)) == pytest.approx([0.0, 1.5, 3.0, 4.5], abs=0.03)


def test_one_that_has_died_on_the_tape_touches_nobody_and_the_stars_still_find_it(held):
    w = held(lambda t: t < 2.0, died=2.0)
    assert touches(w, 5.0) == pytest.approx([0.0, 1.5], abs=0.03)
    assert w.mobs[7].phase != W.DYING and w.mobs[7].hp > 0


def test_one_that_is_not_seen_for_a_while_touches_again_when_it_is(held):
    w = held(lambda t: (t < 1.0) | (t >= 4.0))
    assert touches(w) == pytest.approx([0.0, 4.0, 5.5], abs=0.03)
