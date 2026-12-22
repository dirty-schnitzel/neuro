"""`record --card` (neuro/card/record.py; PLAN-card-perception step 1): a recording read back = the bytes that came in,
the game window placed, the keys of `neuro forward` beside the frames on one clock; the beat and the looks' age."""
import json
import sys
import threading
import time
import zlib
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
    rc = record.record_card(tmp_path / "card", frames=paced(pics), view=False, rendezvous=rv,
                            looks_hz=30, say=lambda m: None)
    stop.set()
    th.join(2)
    assert rc == 0
    run = next((tmp_path / "card").iterdir())
    meta = json.loads((run / "video.json").read_text(encoding="utf-8"))
    rows = [json.loads(x) for x in (run / "frames.jsonl").read_text(encoding="utf-8").splitlines()]
    m = len(rows)                                                 # (the frames before the window's first find: none)
    assert meta["kind"] == "card" and meta["picture"] == "K" and (meta["w"], meta["h"]) == (1366, 768)
    assert 44 <= m <= 50 and meta["frames"] == m and meta["dropped"] == 0
    assert [r["n"] for r in rows] == list(range(m)) and all(r["at"] == [263, 142] for r in rows)
    places = [json.loads(x) for x in (run / "window.jsonl").read_text(encoding="utf-8").splitlines()]
    assert places == [{"n": 0, "t": places[0]["t"], "x": 263, "y": 142, "bar": places[0]["bar"]}]
    crc = np.load(run / "crc.npy")
    v = fr.Video(run)
    assert len(v) == m and v.raw(0) is None                       # the whole desktop is not kept (C11)
    for i in range(m):                    # (in order: cv2's jump misses on these random desktops, never on game footage)
        k = v.frame(i)
        assert np.array_equal(k, space.k_of(pics[50 - m + i], 263, 142)) and zlib.crc32(k) == crc[i], i
    keys = [json.loads(x) for x in (run / "keys.jsonl").read_text(encoding="utf-8").splitlines()]
    assert keys and [r["down"] for r in keys] == [True, False] * (len(keys) // 2)
    assert all(0 <= r["t"] <= v.t[-1] + 0.2 for r in keys)
    n = json.loads((run / "numbers.json").read_text(encoding="utf-8"))
    assert n["keys"]["lines"] == len(keys) and n["looks"]["n"] > 0
    v.close()


def test_a_window_never_found_ends_the_recording_after_the_limit(tmp_path):
    pics = [np.zeros((1080, 1920, 2), np.uint8)] * 90             # no game window on the desktop
    said = []
    rc = record.record_card(tmp_path / "card", frames=paced(pics), view=False,
                            rendezvous=tmp_path / "rv.json", say=said.append, lost_s=0.5, dash_prefix=None)
    assert rc == 0 and any("the recording ends: the game window was not seen for 0.5 s" in x for x in said)
    run = next((tmp_path / "card").iterdir())
    assert json.loads((run / "video.json").read_text(encoding="utf-8"))["frames"] == 0


def old_recording(run: Path, pics, at, chunk: int = 20, gop: int = 4) -> Path:
    """A whole-desktop card recording as `record --card` wrote it before PLAN-card-hunt step 4 (H.264 lossless 4:2:2 of
    the card's YUYV; video.json kind "card" at 1920x1080; window.jsonl): what `Tape` and tools/card_hunt/refile_card.py
    read."""
    import subprocess
    run.mkdir(parents=True)
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuyv422",
           "-s", "1920x1080", "-r", "60", "-i", "-", "-c:v", "libx264", "-preset", "ultrafast", "-qp", "0",
           "-pix_fmt", "yuv422p", "-g", str(gop), "-keyint_min", str(gop), "-sc_threshold", "0", "-f", "segment",
           "-segment_time", f"{chunk / 60:g}", "-segment_time_delta", f"{0.5 / 60:.4f}", "-reset_timestamps", "1",
           "-segment_start_number", "0", str(run / "frames_%04d.mkv")]
    p = subprocess.run(cmd, input=b"".join(np.ascontiguousarray(x).tobytes() for x in pics), capture_output=True)
    assert p.returncode == 0, p.stderr
    counts = [min(chunk, len(pics) - k) for k in range(0, len(pics), chunk)]
    (run / "video.json").write_text(json.dumps({"v": 1, "w": 1920, "h": 1080, "fps": 60, "gop": gop, "chunk": chunk,
                                                "pattern": "frames_%04d.mkv", "kind": "card", "closed": True,
                                                "frames": len(pics), "dropped": 0, "counts": counts, "error": None}))
    (run / "frames.jsonl").write_text("".join(json.dumps({"n": i, "t": round(i / 60, 4)}) + "\n"
                                              for i in range(len(pics))))
    (run / "window.jsonl").write_text("".join(json.dumps(x) + "\n" for x in at))
    (run / "crc.npy").write_bytes(b"")
    return run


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
    tape = record.Tape(old_recording(tmp_path / "old", pics, [{"n": 0, "t": 0.0, "x": 263, "y": 142}]))
    try:
        assert tape.raw(0, 15) is None and tape.raw(0, 16) is None and tape.raw(0, 30) is None
        assert np.array_equal(tape.raw(0, 5), pics[5].reshape(tape.raw(0, 5).shape))
    finally:
        tape.close()