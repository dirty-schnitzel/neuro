"""The replayer of a finished hunt (tools/dash/replay.py; PLAN-dashboard G1.5): every tick once and in order for a
reader at the dashboard's rate - the last one too -, the lines, the keys; an old run's missing fields empty."""
import importlib.util
import json
import os
import threading
import time
from pathlib import Path

from neuro.dash import channel as C
from neuro.dash.link import Link

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("dash_replay", ROOT / "tools" / "dash" / "replay.py")
R = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R)


def a_run(out, n=30):
    out.mkdir()
    u = {"t": 0, "fg": "combat", "goals": {}, "choices": []}
    with open(out / "ticks.jsonl", "w", encoding="utf-8") as f:
        for i in range(1, n + 1):
            f.write(json.dumps({"n": i, "frame": None, "mode": "COMBAT", "timings": {"u": u, "down": [], "total_ms": 20},
                                "obs": {"t": i / 30, "hp_now": 5, "hp_max": 9, "mp_now": 1, "mp_max": 2}}) + "\n")
    keys = [(0.11, "a", True), (0.2, "a", False), (n / 30 + 0.01, "b", False)]
    (out / "keys.jsonl").write_text("".join(json.dumps({"t": t, "key": k, "down": d}) + "\n" for t, k, d in keys), "utf-8")
    (out / "log.txt").write_text("map 42 A / B\n   0.01s character Thief: the keys of its potions {}\n"
                                 f"   0.50s cast\n{n / 30 + 0.2:7.2f}s ok\nvideo: none\n", "utf-8")
    return out, keys


def test_a_reader_at_the_dashboards_rate_gets_every_tick_once_the_last_too(tmp_path):
    run, keys = a_run(tmp_path / "run")
    prefix = f"neuro.dash.test.{os.getpid()}.replay"
    link, r = Link(C.Publisher(prefix), "replay"), C.Reader(prefix, retry_s=0)
    assert r.attach()
    got, lines, done = [], [], threading.Event()

    def look():
        nxt = time.perf_counter()
        while not done.is_set():
            s = r.state()
            got.extend([json.loads(s[2])] if s else [])
            lines.extend(x for _, x in r.lines())
            nxt += 1 / 60
            time.sleep(max(0.0, nxt - time.perf_counter()))
    th = threading.Thread(target=look)
    th.start()
    out = R.replay(run, link)
    time.sleep(0.1)
    done.set()
    th.join()
    link.close()
    r.close()
    assert out["ticks"] == 31 and [s["tick"] for s in got] == list(range(1, 32)) and got[-1]["end"]
    assert [tuple(k) for s in got for k in s["keys"]] == keys
    assert got[0]["character"] == "Thief" and got[0]["map"] == 42 and got[0]["exp"] is None
    assert lines == (run / "log.txt").read_text("utf-8").splitlines()
