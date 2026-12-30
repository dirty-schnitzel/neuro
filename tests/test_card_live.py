"""`serve --card --observe` (neuro/card/live.py; PLAN-card-perception step 3) on a made-up desktop at the card's pace, the
perception a stand-in: which frames it gets, cut where the game window is, with the keys of `neuro forward`; a run per map;
the window dragged to the other column parity; the Lie Detector's siren; nothing lost when the card stops."""
import json
import threading
import time
from types import SimpleNamespace

import numpy as np

from neuro.card import live, source
from neuro.card.keys import KeyTap
from neuro.card.perceiver import cut
from neuro.config import Config
from neuro.perception.facts import FrameFacts
from neuro.perception.perceiver import Observation
from test_card_record import _desktop, paced


class FakePerceiver:
    """Records what each look gets; `camera(look)` -> the camera it finds, `lie(look)`."""

    def __init__(self, camera=lambda i: (0, 0), lie=lambda i: False):
        self.got, self.camera, self.lie = [], camera, lie
        self.mob_events, self.our_events = [], []
        self.mob_tracker, self.shadow_error, self.picture = object(), None, np.zeros((4, 4, 3), np.uint8)

    def observe(self, raw, t, cursor=None, keys=None):
        i = len(self.got)
        self.got.append((t, raw, keys))
        self.parts, self.facts = {"fit": 1.0}, FrameFacts(t=t)
        self.facts.lie = (self.lie(i), 0.9, None)
        return Observation(t=t, scene_cam=self.camera(i), lie_detector=self.lie(i))


class FakeMaps:
    def __init__(self, pers, ids):
        self.pers, self.ids, self.made = list(pers), list(ids), []

    def picture(self, raw, at):
        return np.zeros((4, 4, 3), np.uint8)

    def which(self, pictures):
        return SimpleNamespace(map_id=self.ids.pop(0) if len(self.ids) > 1 else self.ids[0], why="")

    def warm(self, map_id, reader, finder):
        self.warmed = getattr(self, "warmed", 0) + 1
        return False

    def perceiver(self, map_id, parity):
        self.made.append((map_id, parity))
        return (self.pers.pop(0) if len(self.pers) > 1 else self.pers[0]), None


def _serve(tmp_path, pics, maps, **kw):
    said = []
    rc = live.serve_card(tmp_path / "out", Config(), frames=paced(pics), view=False, maps=maps, say=said.append,
                         rendezvous=tmp_path / "rv.json", **kw)
    runs = sorted((tmp_path / "out").iterdir())
    return rc, runs, said


def _ticks(run):
    return [json.loads(x) for x in (run / "ticks.jsonl").read_text(encoding="utf-8").splitlines()]


def test_every_second_frame_is_looked_at_cut_at_the_window_with_the_keys(tmp_path):
    at = (263, 142)
    pics = [_desktop(at, s) for s in range(3)]
    per = FakePerceiver()
    tap, stop = KeyTap(tmp_path / "rv.json", say=lambda m: None), threading.Event()

    def forward():
        while not stop.is_set():
            t = time.perf_counter()
            tap.note((0x10, False), False, t)
            tap.note((0x10, False), True, t + 0.01)
            tap.poll()
            time.sleep(0.1)
        tap.close()

    th = threading.Thread(target=forward, daemon=True)
    th.start()
    rc, runs, said = _serve(tmp_path, [pics[i % 3] for i in range(150)], FakeMaps([per], [104]))
    stop.set()
    th.join(2)
    assert rc == 0 and len(runs) == 1
    ticks = _ticks(runs[0])
    assert len(ticks) == len(per.got) >= 40
    gaps = np.diff([g[0] for g in per.got])
    assert abs(np.median(gaps) - 1 / 30) < 0.003                                 # 30 looks a second, on the frames' arrivals
    wants = [cut(p, *at).tobytes() for p in pics]
    assert all(g[1].shape == (768, 1368, 2) and g[1].tobytes() in wants for g in per.got[::7])
    keys = [k for g in per.got if g[2] for k in g[2]]
    lines = [json.loads(x) for x in (runs[0] / "keys.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(keys) > 10 and keys == [{k: x[k] for k in ("t", "key", "down")} for x in lines][:len(keys)]     # each once
    assert all(k["t"] <= g[0] + 0.1 for g in per.got for k in g[2] or ())
    n = json.loads((runs[0] / "numbers.json").read_text(encoding="utf-8"))
    assert n["map"] == 104 and n["looks"] == len(ticks) and n["over_33"] == 0 and n["keys"]["lines"] == len(lines)
    assert max(n["age"]) < 34 and ticks[0]["timings"]["age_ms"] >= 0
    assert "nothing is pressed" in (runs[0] / "log.txt").read_text(encoding="utf-8")


def test_without_forward_the_keys_are_not_known_and_it_is_said(tmp_path):
    per = FakePerceiver()
    _, runs, _ = _serve(tmp_path, [_desktop((276, 148), 0)] * 240, FakeMaps([per], [104]))
    assert {g[2] for g in per.got} == {None}
    assert "NO KEYS" in (runs[0] / "log.txt").read_text(encoding="utf-8")


def test_another_map_ends_the_run_and_the_next_one_starts(tmp_path, monkeypatch):
    monkeypatch.setattr(live, "LOST_S", 0.3)
    a, b = FakePerceiver(camera=lambda i: (0, 0) if i < 20 else None), FakePerceiver()
    maps = FakeMaps([a, b], [104, 105])
    _, runs, _ = _serve(tmp_path, [_desktop((263, 142), 0)] * 240, maps)
    assert maps.made == [(104, 1), (105, 1)] and len(runs) == 2 and maps.warmed == 2
    assert 28 <= len(a.got) <= 33 and len(b.got) > 20                            # 20 looks, then 0.3 s without a camera
    assert "another map (105)" in (runs[0] / "log.txt").read_text(encoding="utf-8")


def test_the_window_dragged_to_the_other_parity_goes_on_with_that_paritys_parts(tmp_path):
    a, b = FakePerceiver(), FakePerceiver()
    maps = FakeMaps([a, b], [104])
    _, runs, _ = _serve(tmp_path, [_desktop((263, 142), 0)] * 100 + [_desktop((100, 50), 0)] * 160, maps)
    assert maps.made == [(104, 1), (104, 0)] and len(runs) == 1
    assert b.got and b.got[-1][1].tobytes() == cut(_desktop((100, 50), 0), 100, 50).tobytes()


def test_a_lie_detector_sounds_the_siren_once_until_it_is_gone(tmp_path):
    heard = []

    def alarm(there):
        a = time.perf_counter()
        while there():
            time.sleep(0.01)
        heard.append(time.perf_counter() - a)

    per = FakePerceiver(lie=lambda i: 10 <= i < 25)
    _, runs, _ = _serve(tmp_path, [_desktop((263, 142), 0)] * 150, FakeMaps([per], [104]), alarm=alarm)
    time.sleep(0.05)
    assert len(heard) == 1 and 0.35 < heard[0] < 0.7
    assert (runs[0] / "log.txt").read_text(encoding="utf-8").count("LIE DETECTOR") == 1
    assert len(per.got) > 40                                                     # the looks went on


def test_seconds_ends_it_and_a_dead_card_is_told(tmp_path):
    per = FakePerceiver()
    rc, runs, _ = _serve(tmp_path, [_desktop((263, 142), 0)] * 400, FakeMaps([per], [104]), seconds=1.0)
    assert rc == 0 and 27 <= len(per.got) <= 33 and len(runs) == 1

    def dies():
        yield from paced([_desktop((263, 142), 0)] * 90)
        raise OSError("the device is gone")

    said = []
    rc = live.serve_card(tmp_path / "b", Config(), frames=dies(), view=False, maps=FakeMaps([FakePerceiver()], [104]),
                         say=said.append, rendezvous=tmp_path / "rv.json")
    assert rc == 1 and any("the device is gone" in s for s in said)


def test_the_reader_wakes_the_window_and_the_looks():
    r = source.Reader(iter([(0.0, np.zeros(8, np.uint8))]))
    e = r.subscribe()
    r.start()
    r.thread.join(2)
    wait = lambda h: source.k32.WaitForSingleObject(source.w.HANDLE(h), 0)       # noqa: E731
    assert wait(e) == 0 and wait(r.event) == 0


def test_what_is_loaded_is_left_out_of_the_collections():
    import gc
    loaded = [{"i": i} for i in range(200_000)]
    c = live.Collections().start()
    a = time.perf_counter()
    gc.collect()
    took = 1000 * (time.perf_counter() - a)
    n = c.stop()
    assert took < 5 and n["n"] >= 1 and n["over_5ms"] == 0 and len(loaded) == 200_000
    assert gc.get_freeze_count() == 0 and c._seen not in gc.callbacks


def test_a_key_line_half_written_waits_for_its_end(tmp_path):
    p = tmp_path / "keys.jsonl"
    tail = live.KeysTail(p)
    assert tail.read() is None
    with open(p, "w", encoding="utf-8") as f:
        f.write('{"t": 1.0, "key": "q", "down": true}\n{"t": 1.1, "key"')
        f.flush()
        assert tail.read() == [{"t": 1.0, "key": "q", "down": True}]
        f.write(': "q", "down": false, "end": true}\n')
        f.flush()
        assert tail.read() == [{"t": 1.1, "key": "q", "down": False}] and tail.read() == []
    tail.close()


def test_with_the_board_held_the_users_keys_reach_the_looks_and_the_programs_keys_act(tmp_path):
    """`serve --card --arduino` (PLAN-card-hunt step 1): the hook's keys straight into the looks and keys.jsonl, no
    `neuro forward`; Print Screen switches the keyboard to this PC, F7 is said and does nothing; the board closed at the
    end, every command in board.jsonl, never two owners."""
    from neuro.card.hands import BoardLog, Hands, check_board
    from neuro.forward import LLKHF_UP
    from test_leonardo import link
    leo, ser, _ = link(clock=time.perf_counter)
    told = []                                                         # (open_hands gives it the program's own `say`)
    hands = Hands(leo, BoardLog(tmp_path / "board.jsonl"), told.append, signal=None)
    stop, n = threading.Event(), [0]

    def user():
        while not stop.is_set():
            hands.hook.handle(0x51, 0x10, 0)                          # q down, up: forwarded while the owner is user
            hands.hook.handle(0x51, 0x10, LLKHF_UP)
            n[0] += 1
            if n[0] == 12:
                hands.hook.handle(0x76, 0, 0)                         # F7
                hands.hook.handle(0x76, 0, LLKHF_UP)
            if n[0] == 20:
                hands.hook.handle(0x2C, 0x37, 0)                      # Print Screen: the keyboard to this PC
                hands.hook.handle(0x2C, 0x37, LLKHF_UP)
            time.sleep(0.05)

    pics = [_desktop((263, 142), s % 3) for s in range(240)]
    th = threading.Thread(target=user, daemon=True)
    th.start()
    per = FakePerceiver()
    rc, runs, said = _serve(tmp_path, pics, FakeMaps([per], [104]), hands=hands, hunts=False)
    stop.set()
    th.join(2)
    assert rc == 0 and len(runs) == 1 and ser.closed
    keys = [k for g in per.got if g[2] for k in g[2]]
    lines = [json.loads(x) for x in (runs[0] / "keys.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(keys) >= 6 and keys == [{k: x[k] for k in ("t", "key", "down")} for x in lines][:len(keys)]
    assert {k["key"] for k in keys} == {"q"} and all(0 <= k["t"] <= 9 for k in keys)
    assert hands.owner == "pc1" and any("keys -> this PC" in s for s in told)
    assert any("hunt (F7): this program only looks (--observe) - nothing done" in s for s in said) and any("WITH THE KEYBOARD FORWARDED" in s for s in said)
    assert any("the hook:" in s and "the longest wait" in s for s in said)
    board = [json.loads(x) for x in (tmp_path / "board.jsonl").read_text(encoding="utf-8").splitlines()]
    got = check_board(board)
    assert got["ok"] and got["switches"] == 1 and got["downs"] >= 6
    cmds = [r for r in board if "op" in r]
    assert cmds[-1]["op"] == "T" and any(r.get("op") == "R" and r["by"] == "close" for r in cmds)
    assert any("hunt (F7)" in r.get("say", "") for r in board)          # the program's lines on the board's clock
    assert any(r.get("say", "").startswith("the hook:") for r in board)
    n = json.loads((runs[0] / "numbers.json").read_text(encoding="utf-8"))
    opened = next(r["t"] for r in board if r.get("say", "").startswith("the card is open"))
    assert 0 <= n["t0_perf"] - opened < 2                                # one clock: the run began just after
    assert json.loads((runs[0] / "keys.json").read_text(encoding="utf-8"))["by"] == "serve --card --arduino"
