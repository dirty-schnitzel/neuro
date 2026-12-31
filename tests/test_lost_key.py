"""tools/hw/lost_key.py: which taps reach the second PC after a pause - on a fake board and a fake Notepad, no
serial port and no card opened. Pauses and looks are short (seconds, real time)."""
import importlib.util
import json
import sys
import threading
import time
from pathlib import Path

import numpy as np
import pytest

from test_leonardo import FakeSerial

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("lost_key", ROOT / "tools" / "hw" / "lost_key.py")
lk = importlib.util.module_from_spec(_spec)
sys.modules["lost_key"] = lk
_spec.loader.exec_module(lk)

H, W = 1080, 1920
AREA = (380, 280, 200, 50)


class FakePC:
    """The second PC: Notepad's text and a USB link that falls asleep after `asleep_s` with no USB report; the report
    that comes while it sleeps is lost and wakes it (one guess for 2026-12-17). `drop`: the indices of key-downs to
    lose whatever the link's state. The board answers 0 for everything all the same (the firmware does)."""

    def __init__(self, asleep_s=None, drop=(), latency=0.03):
        self.asleep_s, self.drop, self.latency = asleep_s, set(drop), latency
        self.lock = threading.Lock()
        self.text, self.pending = [], []
        self.last_report = None
        self.downs = 0
        self.reports = []                            # (op, code, delivered)
        self.stop = False

    def report(self, op, code):
        now = time.perf_counter()
        with self.lock:
            lost = self.asleep_s is not None and (self.last_report is None or now - self.last_report > self.asleep_s)
            self.last_report = now
            if op == "D":
                lost = lost or self.downs in self.drop
                self.downs += 1
            self.reports.append((op, code, not lost))
            if not lost and op == "D":
                self.pending.append((now + self.latency, code))

    def _apply(self, now):
        with self.lock:
            for t, code in [p for p in self.pending if p[0] <= now]:
                if code == lk.M:
                    self.text.append("m")
                elif code == lk.BACKSPACE and self.text:
                    self.text.pop()
            self.pending = [p for p in self.pending if p[0] > now]
            return len(self.text)

    def frames(self, fps=60.0):
        pics = {}
        t0, i = time.perf_counter(), 0
        while not self.stop:
            i += 1
            left = t0 + i / fps - time.perf_counter()
            if left > 0:
                time.sleep(left)
            now = time.perf_counter()
            n, caret = self._apply(now), int(now / 0.1) % 2
            if (n, caret) not in pics:
                a = np.empty((H, W, 2), np.uint8)
                a[..., 0], a[..., 1] = 235, 128
                for c in range(n):
                    a[300:310, 400 + 12 * c:409 + 12 * c, 0] = 16
                if caret:
                    a[296:312, 398 + 12 * n, 0] = 16
                a[10:20, 100 + 12 * n:110 + 12 * n, 0] = 16          # the title / status bar: outside AREA
                pics[n, caret] = a
            yield now, pics[n, caret]


class PCSerial(FakeSerial):
    """The adapter with the board behind it: D / U / R also make a USB report to the fake PC."""

    def __init__(self, pc):
        super().__init__()
        self.pc = pc

    def write(self, b):
        for i in range(0, len(b), 6):
            op, a = chr(b[i + 1]), b[i + 2]
            if op in "DUR":
                self.pc.report(op, a)
        super().write(b)


class Rig:
    def __init__(self, pc):
        self.pc, self.ports = pc, []

    def open(self):
        s = PCSerial(self.pc)
        self.ports.append(s)
        return lk.Board("COMfake", serial_port=s, say=lambda m: None)


def make(pc, pauses, taps=3, closed=False, **k):
    rig = Rig(pc)
    r = lk.Run(rig.open, pc.frames(), pauses, taps=taps, gap=0.3, hold=0.03, see=0.2, closed=closed, settle=0.3,
               area=AREA, say=lambda m: None, **k)
    r.look_s, r.settle_s, r.rate_s = 0.3, 0.1, 0.2
    return r, rig


def finish(pc, r):
    res = r.run()
    pc.stop = True
    return res


def keys_sent(ser):
    return [(op, a) for op, a, _ in ser.frames() if op in "DU"]


def test_a_first_tap_after_a_pause_is_lost_and_the_later_ones_seen():
    pc = FakePC(asleep_s=0.8)
    r, rig = make(pc, [1.5])
    res = finish(pc, r)
    assert res["error"] == ""
    assert all(s["seen"] for s in res["starts"][:1])
    taps = res["blocks"][0]["taps"]
    assert [lk.symbol(t) for t in taps] == ["-", "M", "B"]
    lost = taps[0]
    assert lost["key"] == "M" and lost["down_status"] == 0 and lost["up_status"] == 0   # "done", and not there
    assert lost["seen_ms"] is None and lost["pause_s"] >= 1.5
    assert 20 < taps[1]["seen_ms"] < 120 and 20 < taps[2]["seen_ms"] < 120
    assert res["blocks"][0]["empty_after"] and pc.text == []
    assert "did not show: 1" in lk.table(res)


def test_a_status_0_with_no_picture_is_lost_not_seen():
    pc = FakePC(drop={4})                             # the start's 4 key-downs pass; the block's first M is dropped
    r, rig = make(pc, [0.3], taps=2)
    res = finish(pc, r)
    t = res["blocks"][0]["taps"]
    assert t[0]["down_status"] == 0 and not t[0]["seen"]
    assert t[1]["key"] == "M" and t[1]["seen"]
    assert res["error"] == ""


def test_a_backspace_only_for_an_m_that_showed():
    pc = FakePC(asleep_s=0.8)
    r, rig = make(pc, [1.5], taps=2)                  # M lost, M seen -> one Backspace, by the block's end
    res = finish(pc, r)
    blk = res["blocks"][0]
    assert [t["key"] for t in blk["taps"]] == ["M", "M"] and [t["seen"] for t in blk["taps"]] == [False, True]
    assert [t["key"] for t in blk["cleanup"]] == ["Backspace"] and blk["cleanup"][0]["seen"]
    sent = keys_sent(rig.ports[0])
    assert sum(1 for op, a in sent if op == "D" and a == lk.BACKSPACE) == 2 + 1     # the start's two, then one
    pc2 = FakePC()
    r2, rig2 = make(pc2, [0.3], taps=2)               # M, Backspace: no cleanup
    res2 = finish(pc2, r2)
    assert [lk.symbol(t) for t in res2["blocks"][0]["taps"]] == ["M", "B"] and res2["blocks"][0]["cleanup"] == []


def test_the_start_is_tried_again_when_its_first_m_is_lost():
    pc = FakePC(drop={0})
    r, rig = make(pc, [0.3], taps=1)
    res = finish(pc, r)
    tries = [s for s in res["starts"] if "attempt" in s]
    assert [s["seen"] for s in tries] == [False, True]
    assert "lost" in tries[0]["note"] and tries[0]["down_status"] == 0
    assert res["error"] == ""


def test_the_start_gives_up_after_three_lost_ms_and_sends_no_backspace(tmp_path):
    pc = FakePC(drop={0, 1, 2})
    r, rig = make(pc, [0.3])
    res = finish(pc, r)
    assert "did not show in 3 tries" in res["error"] and res["blocks"] == []
    assert all(a == lk.M for op, a in keys_sent(rig.ports[0]))
    assert rig.ports[0].frames()[-2][0] == "R" and rig.ports[0].closed
    assert json.loads(lk.save(res, tmp_path, "t").read_text(encoding="utf-8"))["error"] == res["error"]


def test_ctrl_c_in_a_pause_releases_everything_and_still_writes_the_file(tmp_path, monkeypatch):
    pc = FakePC()
    r, rig = make(pc, [5.0])
    real = r._idle_until

    def idle(t):
        if r.blocks:                                  # inside the pause, not the taps' own waits
            raise KeyboardInterrupt
        real(t)

    monkeypatch.setattr(r, "_idle_until", idle)
    res = finish(pc, r)
    assert res["error"] == "stopped by Ctrl+C" and len(res["blocks"]) == 1 and res["blocks"][0]["taps"] == []
    ser = rig.ports[0]
    assert ser.closed and [f[0] for f in ser.frames()][-2:] == ["R", "T"]           # release-all, then the port
    path = lk.save(res, tmp_path, "cc", r.watch.series)
    got = json.loads(path.read_text(encoding="utf-8"))
    assert got["error"] == "stopped by Ctrl+C" and len(got["starts"]) == 4
    assert Path(str(path).replace(".json", ".series.npy")).exists()


def test_closed_closes_the_port_in_each_pause_and_opens_it_again():
    pc = FakePC()
    r, rig = make(pc, [0.6, 0.6], taps=2, closed=True)
    res = finish(pc, r)
    assert res["error"] == ""
    assert res["opens"] == 3 and res["closes"] == 3 and len(rig.ports) == 3
    assert all(p.closed for p in rig.ports)
    for blk, port in zip(res["blocks"], rig.ports[1:]):
        assert [f[0] for f in port.frames()][:2] == ["R", "T"]                    # the reopen: R makes a USB report
        assert blk["reopened_t"] is not None
        first = blk["taps"][0]
        assert first["pause_s"] >= 0.6 and first["usb_quiet_s"] < first["pause_s"]
        assert [lk.symbol(t) for t in blk["taps"]] == ["M", "B"]


def test_expected_run_time_and_the_gap_check():
    s = lk.expected_s([180, 60, 30, 10, 180, 180], 5, 1.5)
    assert 690 < s < 720
    with pytest.raises(ValueError):
        lk.Run(None, iter(()), [1], gap=1.0, see=1.0)
