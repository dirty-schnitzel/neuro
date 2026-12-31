"""The maps a card program visits (neuro/card/live.py `Maps`): only the map we are on is on the GPU. Until 2026-12-30 every visited
map stayed there, ~1.4 GB each: after ten maps the 16 GB were full, Windows moved the rest to the PC's memory and a look on The
Burnt Land I took 113 ms in place of 22. Needs the scene build (not in git) and a GPU: skipped without."""
import gc
import weakref

import pytest

from neuro.card import live
from neuro.config import Config
from test_card_live import FakeMaps, FakePerceiver, _serve
from test_card_record import _desktop

SWAMP_1, SWAMP_2 = 10003110, 10003111


def _maps():
    torch = pytest.importorskip("torch")
    from neuro.scene import Scene
    if not torch.cuda.is_available() or not (Scene.have(SWAMP_1) and Scene.have(SWAMP_2)):
        pytest.skip(f"needs a GPU and python -m neuro assets scene {SWAMP_1} {SWAMP_2}")
    cfg = Config()
    cfg.perception.drops = False                        # (one pass a program, not a map's: 10 s to build)
    return torch, live.Maps(cfg, lambda line: None)


def test_a_map_we_left_is_off_the_gpu():
    torch, maps = _maps()
    per, why = maps.perceiver(SWAMP_1, 0)
    assert per is not None, why
    old = [weakref.ref(x) for x in (per.kit.scene, per.kit.fitter, maps.rig.kit.fitter)]
    del per
    per, _ = maps.perceiver(SWAMP_2, 0)
    assert [r() for r in old] == [None] * 3
    assert {k[0] for k in maps.kits} == set(maps.rig.maps) == {SWAMP_2}
    del per
    seen = []
    for m in (SWAMP_1, SWAMP_2, SWAMP_1, SWAMP_2):
        maps.perceiver(m, 0)
        gc.collect()
        seen.append(torch.cuda.memory_reserved() / 2 ** 20)
    assert seen[3] < seen[1] + 100, seen                # there and back again costs nothing more


def test_the_same_map_again_is_not_made_again():
    _, maps = _maps()
    kit = maps.perceiver(SWAMP_1, 0)[0].kit
    assert maps.perceiver(SWAMP_1, 0)[0].kit is kit
    maps.perceiver(SWAMP_1, 1)                          # the window dragged to the other parity and back
    assert maps.perceiver(SWAMP_1, 0)[0].kit is kit


def test_the_program_lets_go_of_the_old_map_before_the_next_is_made(tmp_path, monkeypatch):
    """serve_card's own hold on the last run's Perceiver: with it the old map would stay beside the new one."""
    monkeypatch.setattr(live, "LOST_S", 0.3)
    given, held = [], []

    class OneByOne(FakeMaps):
        def perceiver(self, map_id, parity):
            gc.collect()
            held.append(sum(r() is not None for r in given))
            self.made.append((map_id, parity))
            n = len(given)
            per = FakePerceiver(camera=(lambda i: (0, 0) if i < 20 else None) if n == 0 else (lambda i: (0, 0)))
            given.append(weakref.ref(per))
            return per, None

    _serve(tmp_path, [_desktop((263, 142), 0)] * 240, OneByOne([None], [104, 105]))
    assert len(held) == 2 and held == [0, 0]
