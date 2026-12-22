"""A card recording = the game window (PLAN-card-hunt C11, step 4, G4's tests): the one writer (neuro/card/record.py
CutVideo) cuts every card frame to the card picture K where the window is - byte for byte `space.k_of` of the frame, at an
even and an odd column, through a drag and a loss - into a lossless 1366x768 video; a loss over `rec_lost_s` ends it.
`corpus.py add` files such a recording under its map with `source: card` (the map named on K made back into BGR, as the
card program names it), and its frames read back equal to the recording's CRCs. On real card frames of
`20261222_101349_card` (Henesys Hunting Ground II; tools/card_hunt/step4_fixture.py keeps 6 of them: skipped without)."""
import json
import sys
import zlib
from datetime import datetime
from pathlib import Path

import numpy as np
import pytest

from neuro.card import record, space

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "data"))
sys.path.insert(0, str(ROOT / "tools" / "perc"))
import corpus  # noqa: E402
import frames as fr  # noqa: E402

from test_corpus import home  # noqa: E402,F401 - (the fixture)
from test_video import needs_encoder  # noqa: E402

FIXTURE = Path(r"F:\dev\maple-corpus\work\card-hunt-plan\step4\fixture_101349.npz")
HHG2 = 10001011
needs_fixture = pytest.mark.skipif(not FIXTURE.exists(), reason=f"no {FIXTURE} (tools/card_hunt/step4_fixture.py)")


def real():
    """(the 6 card frames (6, 1080, 1920, 2), the window's place)."""
    z = np.load(FIXTURE)
    return z["raw"], tuple(int(x) for x in z["at"])


def lines(path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]


@needs_encoder
@needs_fixture
def test_the_cut_is_k_of_the_card_frame_byte_for_byte_at_odd_and_even_through_a_drag_and_a_loss(tmp_path):
    raw, at = real()
    assert at[0] % 2 == 1                                        # the recording's window: an odd column
    even = (at[0] - 1, at[1])
    v = record.CutVideo(tmp_path / "rec", chunk=120)
    plan = []                                                    # (frame, where it must be cut, lost)
    t = 0.0
    for i in range(150):                                         # (two chunk files)
        if i == 0:
            v.place(t, at)
        if i == 60:
            v.place(t, even)                                     # dragged one column: the other parity
        if i == 90:
            v.place(t, None)                                     # not seen (a portal): the cut goes on there
        if i == 125:
            v.place(t, (300, 90))                                # found again elsewhere
        f = raw[i % len(raw)]
        assert v.cut(t, f.reshape(-1))                           # (the reader's packets are flat buffers)
        plan.append((f, at if i < 60 else even if i < 125 else (300, 90), 90 <= i < 125))
        t += 1 / 60
    meta = v.close()
    assert meta["frames"] == 150 and not meta["error"] and meta["kind"] == "card" and meta["picture"] == "K"
    assert (meta["w"], meta["h"]) == (1366, 768)
    run = tmp_path / "rec"
    crc = np.load(run / "crc.npy")
    rows = lines(run / "frames.jsonl")
    vid = fr.Video(run)
    try:
        assert len(vid) == 150 and vid.raw(0) is None             # the whole desktop is not kept
        for i in [*range(150), 3, 130, 61, 0]:                   # forward, then jumps back and on
            f, where, lost = plan[i]
            k = vid.frame(i)
            assert np.array_equal(k, space.k_of(f, *where)), i
            assert zlib.crc32(k) == crc[i], i
            assert rows[i]["at"] == list(where) and bool(rows[i].get("lost")) == lost, (i, rows[i])
    finally:
        vid.close()
    w = lines(run / "window.jsonl")
    assert [(x["n"], x.get("x"), x.get("lost", False)) for x in w] == \
        [(0, at[0], False), (60, even[0], False), (90, None, True), (125, 300, False)]


def blank(k: int) -> bytes:
    """A card frame whose bytes differ from frame to frame."""
    a = np.zeros(1080 * 1920 * 2, np.uint8)
    a[(k * 4097) % 1_000_000:(k * 4097) % 1_000_000 + 64] = (k % 250) + 1
    return a.tobytes()


@needs_encoder
def test_a_loss_over_the_limit_ends_the_recording_and_a_shorter_one_goes_on(tmp_path):
    v = record.CutVideo(tmp_path / "rec", lost_s=5.0)
    v.place(0.0, (100, 50))
    t, k = 0.0, 0
    for _ in range(10):                                          # seen
        assert v.cut(t, blank(k))
        t, k = t + 0.1, k + 1
    v.place(t, None)                                             # a portal: 0.3 s
    for _ in range(3):
        assert v.cut(t, blank(k))
        t, k = t + 0.1, k + 1
    v.place(t, (100, 50))
    lost_at = t
    v.place(t, None)                                             # the Cash Shop: 5.5 s
    went = 0
    while t - lost_at <= 5.0:
        assert v.cut(t, blank(k))
        t, k, went = t + 0.25, k + 1, went + 1
    assert not v.cut(t, blank(k)) and "not seen for 5 s" in v.why
    assert not v.cut(t + 1, blank(k + 1))                        # ended: nothing more
    meta = v.close()
    assert meta["frames"] == 13 + went
    rows = lines(tmp_path / "rec" / "frames.jsonl")
    assert sum(1 for r in rows if r.get("lost")) == 3 + went


@needs_encoder
def test_nothing_is_written_before_the_window_is_seen_and_a_window_never_seen_ends_it(tmp_path):
    v = record.CutVideo(tmp_path / "a", lost_s=1.0)
    for k in range(5):                                           # no place yet
        assert v.cut(k * 0.1, blank(k))
    v.place(0.5, (10, 20))
    assert v.cut(0.5, blank(5)) and v.cut(0.6, blank(6))
    meta = v.close()
    rows = lines(tmp_path / "a" / "frames.jsonl")
    assert meta["frames"] == 2 and [r["n"] for r in rows] == [0, 1] and rows[0]["t"] == 0.5
    v = record.CutVideo(tmp_path / "b", lost_s=1.0)
    assert all(v.cut(k * 0.25, blank(k)) for k in range(5))       # 1.0 s: not over it yet
    assert not v.cut(1.25, blank(5)) and "not seen" in v.why
    assert v.close()["frames"] == 0


# ============================================================================== the bank
BLACK = np.tile(np.array([16, 128], np.uint8), (1080, 1920, 1))     # the card's frame of a loading screen


def card_recording(run: Path, n: int = 180, at=None, facts=None, black=()):
    """A card recording as the card program writes it now: the fixture frames cut where the window is, at 60 a second;
    the frames `black` a loading screen's."""
    raw, where = real()
    v = record.CutVideo(run, chunk=120, note={"by": "the card program"})
    v.place(0.0, at or where)
    for i in range(n):
        assert v.cut(i / 60, BLACK if i in black else raw[i % len(raw)])
    v.close()
    (run / "keys.jsonl").write_text(json.dumps({"t": 0.5, "key": "q", "down": True, "owner": "user"}) + "\n")
    (run / "session.json").write_text(json.dumps(facts or {"v": 2, "by": "serve --card --arduino", "labels": ["ui-recording"],
                                                            "epoch": 1797000000.0, "hunts": [], "kind": "card"}))
    (run / "log.txt").write_text("   0.00s recording -> here; map 10003061 in a line of the program\n")
    return v


@needs_encoder
@needs_fixture
def test_add_files_a_card_recording_under_its_map_with_source_card_and_it_reads_back_by_its_crc(home):
    run = home / "card" / "20261222_101349_card"                # (where the card's recordings are written)
    card_recording(run)
    crc = np.load(run / "crc.npy")
    (line,) = corpus.add(run, say=lambda s: None)
    assert line["map"] == HHG2 and line["name"] == "Henesys Hunting Ground II" and line["how"] == "minimap"
    assert line["source"] == "card" and line["by"] == "card" and line["frames"] == [0, 179]
    assert line["path"].startswith("maps/Henesys Hunting Ground II (10001011)/") and "ui-recording" in line["labels"]
    assert not run.exists() and corpus.load() == [line]
    dest = home / line["path"]
    meta = json.loads((dest / "video.json").read_text(encoding="utf-8"))
    assert meta["kind"] == "card" and meta["picture"] == "K"
    rows = lines(dest / "frames.jsonl")
    assert len(rows) == 180 and all(r["at"] == [551, 36] for r in rows)       # the parity goes with every frame
    v = fr.Video(dest)
    try:
        assert all(zlib.crc32(v.frame(i)) == crc[rows[i]["n"]] for i in range(0, 180, 7))
    finally:
        v.close()
    ses = home / "sessions" / "20261222_101349_card"
    assert (ses / "window.jsonl").exists()
    with pytest.raises(SystemExit, match="card picture K"):
        fr.clip(line["seg"], tool="test")                       # never taken for a host BGR picture
    c = fr.clip(line["seg"], tool="test", card=True)
    k = c.read("000005.png")
    assert k.shape == (768, 1366, 3) and fr.is_card(c.run)
    bgr = fr.picture(c.run, "000005.png")
    assert bgr.shape == k.shape and not np.array_equal(bgr, k)
    assert corpus.verify(frames=True, say=lambda s: None) == 0


@needs_encoder
@needs_fixture
def test_a_whole_desktop_recording_is_cut_filed_proven_and_only_then_deleted(home, tmp_path, monkeypatch):
    """C11's answer 3: tools/card_hunt/refile_card.py on a recording of the old kind - a loss over 5 s splits it into two
    pieces, the frames of that loss are not filed, every filed frame = k_of of the original's, the original goes."""
    from test_card_record import old_recording
    sys.path.insert(0, str(ROOT / "tools" / "card_hunt"))
    import refile_card
    raw, at = real()
    pics = [raw[i % len(raw)] for i in range(240)]
    run = old_recording(tmp_path / "card" / "20261222_101349_card", pics,
                        [{"n": 0, "t": 0.0, "x": at[0], "y": at[1]}, {"n": 60, "t": 3.0, "lost": True},
                         {"n": 170, "t": 8.5, "x": at[0], "y": at[1]}], chunk=18000, gop=120)
    (run / "frames.jsonl").write_text("".join(json.dumps({"n": i, "t": round(i * 0.05, 4)}) + "\n" for i in range(240)))
    np.save(run / "crc.npy", np.array([zlib.crc32(np.ascontiguousarray(p)) for p in pics], np.uint32))
    (run / "session.json").write_text(json.dumps({"v": 2, "by": "record --card", "labels": ["window-loss"],
                                                  "epoch": 1797000000.0}))
    (run / "keys.jsonl").write_text(json.dumps({"t": 8.7, "key": "q", "down": True}) + "\n")
    work = tmp_path / "work"
    monkeypatch.setattr(sys, "argv", ["refile_card.py", str(run), "--work", str(work), "--delete"])
    refile_card.main()
    r = json.loads((work / "refile.json").read_text(encoding="utf-8"))["20261222_101349_card"]
    assert r["crc_bad"] == 0 and r["crc_checked"] == 240
    assert r["not_filed"] == {"before the window was found": 0, "a loss over 5 s": 9}       # t 8.05 .. 8.45
    assert [p["frames"] for p in r["pieces"]] == [[0, 160], [170, 239]]
    assert all(p["proof"]["bad"] == 0 and p["proof"]["all"] for p in r["pieces"])
    assert r["proper"] and r["deleted"] and not run.exists() and not any(work.glob("*_card"))
    lines = corpus.load()
    assert len(lines) == 2 and len({l["session"] for l in lines}) == 2   # (each piece its own session)
    assert all(l["map"] == HHG2 and l["source"] == "card" and "window-loss" in l["labels"] for l in lines)
    second = next(l for l in lines if l["t"][0] == 0.0 and l["n_file"] == 70)
    keys = (home / second["path"] / "keys.jsonl").read_text(encoding="utf-8")
    assert json.loads(keys)["t"] == pytest.approx(0.2)                  # 8.7 s of the original = 0.2 s of its piece


@needs_encoder
@needs_fixture
def test_a_card_recording_through_a_portal_is_cut_at_its_loading_screen_and_filed_by_moving_its_files(home, monkeypatch):
    """As `record` does on the host: K's black frames are marked, the next map's files begin at the 4th of them, and
    filing moves the files into one stay per map (no frame written again), the original removed from card/."""
    from test_corpus import _maps
    run = home / "card" / "20261222_002159_card"
    card_recording(run, n=300, black=range(100, 112))
    rows = lines(run / "frames.jsonl")
    meta = json.loads((run / "video.json").read_text(encoding="utf-8"))
    assert meta["pieces"] and meta["counts"] == [103, 120, 77]                   # the 4th black frame begins the 2nd file
    assert [r["n"] for r in rows if r.get("d")] == list(range(100, 112)) and [r["n"] for r in rows if r.get("cut")] == [103]
    crc = np.load(run / "crc.npy")
    _maps(monkeypatch, HHG2, 10001010)
    a, b = corpus.add(run, say=lambda s: None)
    assert (a["map"], b["map"]) == (HHG2, 10001010) and a["source"] == b["source"] == "card"
    assert a["frames"] == [0, 69] and b["frames"][0] == 142     # (FADE_S: 0.5 s of fading off each side) and a["n_file"] + b["n_file"] == 300
    assert not run.exists()
    for l in (a, b):
        d = home / l["path"]
        assert json.loads((d / "video.json").read_text(encoding="utf-8"))["moved"]
        rs = [r for r in lines(d / "frames.jsonl") if not r.get("drop")]
        v = fr.Video(d)
        try:
            assert fr.is_card(d) and all(zlib.crc32(v.frame(i)) == crc[r["n"]] for i, r in enumerate(rs))
        finally:
            v.close()


@needs_encoder
@needs_fixture
def test_two_recordings_begun_in_one_minute_as_long_get_stays_named_to_the_second(home):
    """Three UI clips of 2026-12-20 19:35, each under a second: the same minute, labels and length gave one stay name,
    and the second one was refused ("exists already"). On a clash the name carries the seconds too."""
    facts = {"v": 2, "by": "serve --card --arduino", "labels": ["ui-recording"], "kind": "card"}
    a, b = home / "incoming" / "20261220_193529_card", home / "incoming" / "20261220_193536_card"
    card_recording(a, n=70, facts={**facts, "epoch": datetime(2026, 12, 20, 19, 35, 29).timestamp()})
    card_recording(b, n=70, facts={**facts, "epoch": datetime(2026, 12, 20, 19, 35, 36).timestamp()})
    (la,) = corpus.add(a, say=lambda s: None)
    (lb,) = corpus.add(b, say=lambda s: None)
    assert la["stay"] == "2026-12-20_1935_ui-recording_traveling_0m01s_s00"
    assert lb["stay"] == "2026-12-20_193536_ui-recording_traveling_0m01s_s00"
    assert lb["path"].endswith("/" + lb["stay"]) and (home / lb["path"] / "stay.json").exists()
    assert json.loads((home / lb["path"] / "stay.json").read_text(encoding="utf-8")) == lb


@needs_encoder
def test_check_refuses_a_whole_desktop_card_recording_with_the_way_to_cut_it(home, tmp_path):
    run = tmp_path / "20261219_002302_card"
    run.mkdir()
    (run / "video.json").write_text(json.dumps({"kind": "card", "w": 1920, "h": 1080, "fps": 60, "chunk": 18000,
                                                "pattern": "frames_%04d.mkv", "closed": True, "frames": 1}))
    (run / "frames.jsonl").write_text('{"n": 0, "t": 0.0}\n')
    with pytest.raises(corpus.Problem, match="whole desktop.*refile_card.py"):
        corpus.check(run)
