"""The gate of a change of perception, tools/perc/replay/card_same.py: what it calls the same and what it calls different (its replay itself needs the bank and a GPU: run by hand)."""
import pickle
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "perc" / "replay"))
import card_same as S  # noqa: E402


@dataclass
class Thing:
    a: float = 1.0
    b: list = field(default_factory=lambda: [1, 2])
    graph: object = None


def test_a_digest_is_of_every_field_and_leaves_the_map_out():
    one = S.digest([Thing(), {"k": np.arange(4)}])
    assert one == S.digest([Thing(graph=object()), {"k": np.arange(4)}])
    for other in ([Thing(a=1.0000001), {"k": np.arange(4)}], [Thing(b=[2, 1]), {"k": np.arange(4)}], [Thing(), {"k": np.arange(5)}], [Thing(), {"q": np.arange(4)}]):
        assert S.digest(other) != one


def _kept(path, change=None, n=5):
    rows = []
    for i in range(n):
        d = {k: f"{k}{i}" for k in S.WHAT}
        d["n"] = {"mob records": 3, "fit": 2, "players": 0, "our events": 1, "in the record": 2 + (change == "the record"), "camera": i > 0, "rows": True}
        if change in S.WHAT and i == 3:
            d[change] = "another"
        rows.append((100 + i, d, 20.0, {}))
    path.write_bytes(pickle.dumps({"root": "", "commit": "x", "stays": {"A": rows}}))
    return path


def test_one_look_that_differs_in_one_thing_is_named_and_fails(tmp_path, capsys):
    a = _kept(tmp_path / "a")
    assert S.compare(a, _kept(tmp_path / "b")) == 0 and "THE SAME IN EVERY LOOK" in capsys.readouterr().out
    for what in S.WHAT:
        assert S.compare(a, _kept(tmp_path / "b", what)) == 1
        out = capsys.readouterr().out
        assert "1 differ, the first at frame 103" in out and f"'{what}': 1" in out
    assert S.compare(a, _kept(tmp_path / "b", n=4)) == 1 and "NOT THE SAME FRAMES" in capsys.readouterr().out


def test_the_records_mobs_are_counted_apart(tmp_path, capsys):
    """`obs.mobs` may change its source; what the bot sees may not."""
    assert S.compare(_kept(tmp_path / "a"), _kept(tmp_path / "b", "the record")) == 0
    assert "mobs a look 2.000 -> 3.000 (x 1.500)" in capsys.readouterr().out
