"""The mob path in the Perceiver (PLAN-perception.md step 3.4; the only one since 2026-11-17): on the perf fixture (45
native frames, Ant Tunnel IV) through the live rig (tools/perf/bench.build), every frame with the scene camera gets
the fit's mobs as the tracker's sightings; a frame without the camera has no camera and no mobs. Needs the scene build (`python -m neuro assets scene 10005063`), assets/mcw
and a GPU: skipped without."""
import importlib.util
import json
import sys
from pathlib import Path

import cv2
import pytest

torch = pytest.importorskip("torch")
if not torch.cuda.is_available():
    pytest.skip("no GPU", allow_module_level=True)

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("perf_bench", ROOT / "tools" / "perf" / "bench.py")
bench = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bench)


def _run(n: int = 10):
    from neuro.scene import Scene
    if not Scene.have(bench.ANT4):
        pytest.skip(f"needs python -m neuro assets scene {bench.ANT4}")
    sys.path.insert(0, str(ROOT / "tools" / "perc"))
    import frames as rec
    per = bench.build(bench.ANT4)[0]
    fs = bench.fixture_frames()[:n]
    shift = rec.xshift(fs[0].parent)
    out = []
    for i, p in enumerate(fs):
        obs = per.observe(rec.unshift(cv2.imread(str(p)), shift), 0.06 * i)
        out.append((obs, per.facts, dict(per.parts), list(per.mob_tracker.records)))
    return per, out


def test_the_fit_feeds_the_tracker_and_the_record_holds_its_mobs():
    """Every mob the record says is seen on this tick is one the fit found there; the record's rows are the tracker's confirmed records."""
    per, on = _run()
    assert per.fitter is not None and per.shadow_error is None
    n_fit = 0
    for obs, f, parts, records in on:
        if f.scene_cam is None:
            assert obs.mobs == [] and obs.cam is None and f.fit is None and "fit" not in parts
            continue
        n_fit += 1
        assert "fit" in parts and "track" in parts and obs.cam_src == "exact" and obs.cam == f.scene_cam
        json.dumps(f.as_dict())                                         # strict JSON
        assert obs.mobs == [m.row() for m in records if m.confirmed] and all(m["state"] != "tentative" for m in obs.mobs)
        for m in obs.mobs:
            if m["src"] == "acq":
                # (the Zombie Mushroom's stand_1 is its move_2 four px aside: the tracker takes the reading that stands on the floor)
                assert any(x["type"] == m["mob"] and abs(x["feet"][0] - m["sx"]) <= 4 and x["feet"][1] == m["sy"] for x in f.fit), (f.t, m)
    assert n_fit >= len(on) - 1 and any(o.mobs for o, *_ in on)         # the first frame may have no camera yet


def test_a_frame_without_the_scene_camera_has_no_camera_and_no_mobs():
    """The scene camera lost (here: a frame of another place): no camera, no mobs that tick - the tracks wait as
    they are (the hunt pauses on it) and the next good frame goes on with them."""
    per, on = _run(6)
    before = [m.id for m in per.mob_tracker.records]
    import numpy as np
    obs = per.observe(np.full((768, 1366, 3), 40, np.uint8), 0.06 * 6)
    assert obs.scene_cam is None and obs.cam is None and obs.mobs == [] and per.facts.fit is None
    assert before and [m.id for m in per.mob_tracker.records] == before
