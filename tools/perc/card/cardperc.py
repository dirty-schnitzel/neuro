"""The card's Perceiver for the tools of this folder: neuro/card/perceiver.CardPerceiver on the rig tools/perf/bench.py
builds (until 2026-12-17 this file was the prototype's own Perceiver; PLAN-card-perception step 3 moved it to neuro/card).

    per = build(map_id, x0, self_tag)        the window's left edge on desktop column x0 (its parity is what matters)
    per.observe(K, t)                        K = the card picture of the game window (footage.frames / Card.sim), or the
                                             raw window's bytes (perceiver.cut)
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for p in (ROOT, ROOT / "tools" / "perc", ROOT / "tools" / "perc" / "replay", Path(__file__).resolve().parent):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from neuro.card.drops import CardDropFinder  # noqa: E402
from neuro.card.fit import CardFitConfig, CardFitter  # noqa: E402, F401
from neuro.card.perceiver import CardPerceiver, card_kit, cut  # noqa: E402, F401
from neuro.card.scene import CardMovers, CardScene  # noqa: E402, F401
from neuro.card.space import TOL, Card  # noqa: E402, F401

_drops = {}


def build(map_id: int, x0: int = 263, self_tag=None, drops: bool = True):
    import run as replay
    host, _, _, rig = replay.bench_module().build(map_id, self_tag=self_tag)
    card = Card(x0)
    if drops and x0 & 1 not in _drops:
        _drops[x0 & 1] = CardDropFinder(card)
    kit = card_kit(host.kit, card, _drops[x0 & 1] if drops else None)
    per = CardPerceiver(host.cfg, rig.self_tag, kit, card, lie_detector=rig.lie, locator=rig.locator)
    per.cscene = kit.scene
    return per
