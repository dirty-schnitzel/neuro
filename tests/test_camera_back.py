"""The scene camera comes back after a loss, wherever the game's view is then (PLAN-dashboard step 11 B, gate G11.2): the
whole Perceiver on the bank's captures, by tools/perc/replay/camera_back.py. Needs the bank, the scene build and a GPU."""
import sys
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")
if not torch.cuda.is_available():
    pytest.skip("no GPU", allow_module_level=True)
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "perc" / "replay"))
import camera_back as cb  # noqa: E402
from neuro.config import corpus_root  # noqa: E402
from neuro.scene import Scene  # noqa: E402

PERION = "20261123_163821_2#0"


def _need(cap, map_id):
    if not (corpus_root() / "work" / cap / "track" / "meta.json").exists() or not Scene.have(map_id):
        pytest.skip(f"needs {cap}'s kept replay and its map's scene")


def test_the_camera_comes_back_after_the_recordings_hole():
    """20261118_232410_1#11: 6.4 s without frames, then 22 s blind before step 11."""
    _need(cb.HOLE, 10005073)
    r = cb.run_hole(after_s=4.0)
    assert r["blind_before"] == 0
    assert r["back_s"] is not None and r["back_s"] <= 2.0, r
    assert r["off_minimap_max"] <= 64, r


def test_the_camera_comes_back_700_px_from_where_it_was_lost():
    """The case of 20261221_123550_card_4, spliced: a hole, black frames, a window over the scene and the minimap."""
    _need(PERION, 10004040)
    res = cb.run_cap(PERION, 3, 700, 1)
    assert [r["kind"] for r in res] == ["hole", "black", "menu"] and all(r["started"] for r in res)
    assert all(r["back_s"] is not None and r["back_s"] <= 2.0 and not r["wrong_end"] for r in res), res


REC = "20261222_002159_card"            # the user's recording for step 11 (record --card, Neuralz, 2026-12-22)


def test_through_a_portal_to_a_look_alike_map_the_camera_stays_lost():
    """Henesys Hunting Ground II -> I at 163.1 s: the two share stretches of scenery (II's Perceiver matched 0.76 there),
    so the minimap decides - its canvas looked for again after a loss, as it is only on its own map."""
    rec = corpus_root() / "card" / REC
    if not rec.exists() or not Scene.have(10001011):
        pytest.skip(f"needs the bank's card recording {REC} and the map's scene")
    sys.path.insert(0, str(ROOT / "tools" / "dash" / "card"))
    import gate_11
    r = gate_11.camera(rec, "Neuralz", 10001011, 162.5, 170.0)
    assert r["looks"] > 150 and r["losses"][-1]["t"] < 163.2 and r["losses"][-1]["until"] is None, r["losses"]
