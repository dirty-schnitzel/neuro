"""tools/hw/motor_bench.py: the stream cut from a recording and the report's arithmetic (no board, no hook)."""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "motor_bench", Path(__file__).resolve().parents[1] / "tools" / "hw" / "motor_bench.py")
mb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mb)


def test_the_stream_is_the_recordings_whole_presses_typed_as_f13_and_up():
    ev = [{"t": 5.0, "key": "left", "down": True}, {"t": 5.1, "key": "z", "down": True},
          {"t": 5.15, "key": "z", "down": False}, {"t": 5.3, "key": "z", "down": True},
          {"t": 5.4, "key": "z", "down": False}, {"t": 6.0, "key": "left", "down": False},
          {"t": 6.5, "key": "x", "down": True}, {"t": 30.0, "key": "x", "down": False}]
    stream, keymap, out = mb.presses_of(ev, 10.0)
    assert keymap["z"] == "f13" and set(keymap) == {"z", "left", "x"} and out == []
    assert [(round(t, 2), k, round(h, 2)) for t, k, h in stream] == [
        (0.0, keymap["left"], 1.0), (0.1, "f13", 0.05), (0.3, "f13", 0.1)]       # x never came up in the slice


def _case():
    asked = [{"key": "f13", "t": 1.0, "secs": 0.1, "fed_late": False},
             {"key": "f14", "t": 1.05, "secs": 0.2, "fed_late": False},
             {"key": "f13", "t": 1.5, "secs": 0.1, "fed_late": True}]
    sent = [{"t": 1.0002, "key": "f13", "down": True}, {"t": 1.0501, "key": "f14", "down": True},
            {"t": 1.1001, "key": "f13", "down": False}, {"t": 1.2501, "key": "f14", "down": False},
            {"t": 1.502, "key": "f13", "down": True}, {"t": 1.6001, "key": "f13", "down": False}]
    seen = [dict(e, t=e["t"] + 0.005) for e in sent]
    return asked, sent, seen


def test_the_report_pairs_asked_sent_and_seen_by_key():
    asked, sent, seen = _case()
    r = mb.analyse(asked, sent, seen)
    assert r["presses_asked"] == 3 and r["asked_late"] == 1 and r["events_not_sent_or_extra"] == 0
    assert r["written_after_due_ms"]["n"] == 6 and r["written_after_due_ms"]["max"] == 2.0
    assert r["seen_after_written_ms"]["p50"] == 5.0 and r["seen_after_due_ms"]["max"] == 7.0
    assert r["lost"] == r["doubled"] == r["out_of_order_one_key"] == r["out_of_order_two_keys"] == 0
    assert r["flagged_injected"] == 0 and r["seen_after_due_over_18ms"] == 0 and r["holds_within_9ms"] == 1.0


def test_the_report_counts_a_lost_key_a_doubled_one_an_injected_one_and_a_swap():
    asked, sent, seen = _case()
    r = mb.analyse(asked, sent, seen[:-1])                           # the last key-up never arrived
    assert r["lost"] == 1 and r["doubled"] == 0
    r = mb.analyse(asked, sent, seen + [dict(seen[-1], t=2.0, inj=True)])
    assert r["doubled"] == 1 and r["flagged_injected"] == 1 and r["out_of_order_one_key"] == 1
    swapped = [seen[1], seen[0]] + seen[2:]                          # two keys written 50 ms apart, seen reversed
    r = mb.analyse(asked, sent, swapped)
    assert r["out_of_order_two_keys"] == 1 and r["out_of_order_two_keys_written_apart_ms"]["max"] == 49.9
    slow = [dict(e, t=e["t"] + 0.02) if i == 2 else e for i, e in enumerate(seen)]
    r = mb.analyse(asked, sent, slow)
    assert r["seen_after_due_over_18ms"] == 1 and r["holds_within_9ms"] < 1.0


def test_without_a_board_only_the_writes_are_reported():
    asked, sent, _ = _case()
    r = mb.analyse(asked, sent, None)
    assert r["written_after_due_ms"]["n"] == 6 and "lost" not in r


def test_a_window_of_a_stream_and_the_hooks_events_mapped_back_to_its_keys_and_clock():
    ev = [{"t": 100.0, "key": "shift", "down": True}, {"t": 100.2, "key": "shift", "down": False},
          {"t": 110.0, "key": "space", "down": True}, {"t": 110.1, "key": "space", "down": False},
          {"t": 111.0, "key": "z", "down": True}, {"t": 111.08, "key": "z", "down": False}]
    stream, keymap, _ = mb.presses_of(ev, 5.0, 109.0)                # only what lies in [109, 114]
    assert [(round(t, 3), round(h, 3)) for t, _, h in stream] == [(1.0, 0.1), (2.0, 0.08)] and set(keymap) == {"space", "z"}
    base_t = 7.5                                                      # the run's base, from its t0
    seen = [{"t": base_t + t + 0.006, "key": k, "down": True} for t, k, _ in stream]
    back = mb.back_to_stream(seen + [{"t": 3.0, "key": "f24", "down": True}], keymap, base_t, 109.0)
    assert [(round(e["t"], 3), e["key"]) for e in back] == [(110.006, "space"), (111.006, "z")]   # an unknown key dropped
