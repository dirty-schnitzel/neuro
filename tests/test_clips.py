"""tools/play/clips.py: the blind clips' choice (no video)."""
import importlib.util
import json
import random
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("clips", Path(__file__).resolve().parents[1] / "tools" / "play" / "clips.py")
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)


def k(t, down, key="left"):
    return {"t": t, "key": key, "down": down}


def test_a_rest_is_three_seconds_with_no_key_down():
    keys = [k(1.0, True), k(6.0, False), k(8.0, True), k(8.1, True, "space"), k(8.2, False), k(12.0, False, "space"), k(15.5, True), k(15.6, False)]
    assert C.rests(keys, 0.0, 20.0) == [(12.0, 15.5), (15.6, 20.0)]        # (held for 5 s: play)


def test_the_clips_lie_in_the_free_spans_and_never_overlap():
    free = C.spans([(0.0, 200.0)], [(30.0, 40.0), (100.0, 104.0), (110.0, 111.0)], 15.0)
    assert free == [(0.0, 30.0), (40.0, 100.0), (111.0, 200.0)]
    for seed in range(20):
        got = C.pick(free, 7, 15.0, random.Random(seed))
        assert len(got) == 7 and all(any(a <= t and t + 15.0 <= b for a, b in free) for t in got)
        assert all(b - a >= 15.0 for a, b in zip(got, got[1:]))
    with pytest.raises(SystemExit):
        C.pick([(0.0, 40.0)], 7, 15.0, random.Random(1))


def test_the_score_leaves_out_what_the_user_remembers(tmp_path):
    (tmp_path / C.KEY).write_text(json.dumps({"clips": {"clip_01": {"bot": True}, "clip_02": {"bot": False}, "clip_03": {"bot": True}}}))
    a = tmp_path / "answers.txt"
    a.write_text("01 bot sure\n02 bot\n03 bot remembered\n")
    assert "1 of 2 right" in C.score(tmp_path, a)
