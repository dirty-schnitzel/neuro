"""`record --card` (neuro/card/record.py; PLAN-card-perception step 1): a recording read back = the bytes that came in,
the game window placed, the keys of `neuro forward` beside the frames on one clock; the beat and the looks' age."""
import json
import sys
import threading
import time
from pathlib import Path

import numpy as np
import pytest

from neuro.card import record, space
from neuro.card.keys import KeyTap
from neuro.perception import slots

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "perc"))
import frames as fr  # noqa: E402


def _desktop(at, seed: int) -> np.ndarray:
    """A card frame (H, W, 2): a desktop of 8 px blocks, the game window (blocks + the hotkey bar) at `at`."""
    rng = np.random.default_rng(seed)
    d = np.repeat(np.repeat(rng.integers(0, 256, (135, 240, 3), dtype=np.uint8), 8, 0), 8, 1)
    g = np.repeat(np.repeat(rng.integers(0, 256, (96, 171, 3), dtype=np.uint8), 8, 0), 8, 1)[:768, :1366]
    pan = slots.pack(2).panel
    region = g[slots.BY:slots.BY + pan.shape[0], slots.BX:slots.BX + pan.shape[1]]
    on = pan[..., 3] == 255
    region[on] = pan[..., 2::-1][on]                              # (RGB here)
    x, y = at
    d[y:y + 768, x:x + 1366] = g
    return space.yuyv(np.ascontiguousarray(d))


def paced(pics, fps=60.0):
    t0 = time.perf_counter()
    for i, p in enumerate(pics):
        left = t0 + i / fps - time.perf_counter()
        if left > 0:
            time.sleep(left)
        yield time.perf_counter(), p.reshape(-1)


def test_a_card_recording_reads_back_byte_for_byte_with_its_window_and_keys(tmp_path):
    pics = [_desktop((263, 142), i % 3) for i in range(50)]
    rv = tmp_path / "rv.json"
    tap = KeyTap(rv, say=lambda m: None)
    stop = threading.Event()

    def forward():                                    # what `neuro forward` does meanwhile: keys, its 30 ms poll
        q = (0x10, False)
        while not stop.is_set():
            t = time.perf_counter()
            tap.note(q, False, t)
            tap.note(q, True, t + 0.01)
            tap.poll()
            time.sleep(0.1)
        tap.close()

    th = threading.Thread(target=forward, daemon=True)
    th.start()
    rc = record.record_card(tmp_path / "card", frames=paced(pics), view=False, gop=10, chunk=20, rendezvous=rv,
                            looks_hz=30, say=lambda m: None)
    stop.set()
    th.join(2)
    assert rc == 0
    run = next((tmp_path / "card").iterdir())
    meta = json.loads((run / "video.json").read_text(encoding="utf-8"))
    assert meta["kind"] == "card" and meta["frames"] == 50 and meta["dropped"] == 0 and meta["counts"] == [20, 20, 10]
    v = fr.Video(run)
    assert len(v) == 50
    for i in (0, 19, 20, 21, 39, 40, 49, 3):                      # across the chunk files, and back
        assert np.array_equal(v.raw(i), pics[i]), i
    places = [json.loads(x) for x in (run / "window.jsonl").read_text(encoding="utf-8").splitlines()]
    assert places[0]["x"] == 263 and places[0]["y"] == 142 and places[0]["n"] <= 5     # its first look: the first frame
    assert np.array_equal(v.frame(30), space.k_of(pics[30], 263, 142))
    assert all(v.frame(i) is None for i in range(places[0]["n"]))                      # before it: not known
    keys = [json.loads(x) for x in (run / "keys.jsonl").read_text(encoding="utf-8").splitlines()]
    assert keys and [r["down"] for r in keys] == [True, False] * (len(keys) // 2)
    assert all(0 <= r["t"] <= v.t[-1] + 0.2 for r in keys)
    n = json.loads((run / "numbers.json").read_text(encoding="utf-8"))
    assert n["keys"]["lines"] == len(keys) and n["looks"]["n"] > 0
    v.close()
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "perc" / "card"))
    import step1                                                   # the gate's reader on this recording
    got = {r[0]: r for r in step1.rows(run, typed="q" * (len(keys) // 2))}
    assert got["read-back"][3] and got["video"][3] and got["keys"][3] and got["looks"][3]
    assert "50 of 50" in got["read-back"][1] and "(263, 142) odd" in got["window"][1]
    step1.sheet(run, tmp_path / "sheet.png")
    assert (tmp_path / "sheet.png").exists()


def test_the_beat_follows_a_slow_wander_and_counts_late_and_missing_frames():
    k = np.arange(36000.0)
    t = k / 59.996 + 0.008 * np.sin(k / 36000 * 2 * np.pi * 2)    # +-8 ms over 10 minutes (P4's 5-minute run)
    b = record.beat(t)
    assert b["missing"] == 0 and b["off_max_ms"] < 0.1 and b["off_over_2ms"] == 0
    assert 59.99 < b["fps"] < 60.0
    t2 = t.copy()
    t2[1000] += 0.004                                              # one frame 4 ms late
    t2 = np.delete(t2, 2000)                                       # one never came
    b = record.beat(t2)
    assert b["missing"] == 1 and b["off_over_2ms"] == 1 and 3.5 < b["off_max_ms"] < 4.1


def test_the_looks_age_is_the_time_since_the_frame_came():
    a = record.ages([(1.010, 1, 1.000), (1.043, 3, 1.004), (1.080, 3, 1.034)])
    assert a["n"] == 3 and a["over_34ms"] == 2 and a["ms"][2] == pytest.approx(46.0)


def test_a_frame_past_the_chunks_end_is_none_every_time(tmp_path):
    """Tape.raw: a frame the chunk file does not hold -> None, and the call after it (the decode ran out after a
    seek) neither crashes nor loses the frames that are there (code review of 2026-12-19)."""
    pics = [_desktop((263, 142), i % 3) for i in range(12)]
    rc = record.record_card(tmp_path / "card", frames=paced(pics), view=False, gop=4, chunk=20,
                            rendezvous=tmp_path / "rv.json", looks_hz=30, say=lambda m: None)
    assert rc == 0
    tape = record.Tape(next((tmp_path / "card").iterdir()))
    try:
        assert tape.raw(0, 15) is None and tape.raw(0, 16) is None and tape.raw(0, 30) is None
        assert np.array_equal(tape.raw(0, 5), pics[5].reshape(tape.raw(0, 5).shape))
    finally:
        tape.close()