"""tools/brain/mv4_gate.py: MV-4's live rows read from a made-up hunt on marks."""
import json
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools" / "brain"))
import mv4_gate as mg  # noqa: E402

MCW = Path(__file__).resolve().parents[1] / "assets" / "mcw"
pytestmark = pytest.mark.skipif(not (MCW / "maps").exists(), reason="no assets/mcw")


def hunt(folder, looks, keys=(), log=()):
    """looks: [(x, [mobs (id, x, state, platform)], shot on offer)] 30 a second on Ant Tunnel IV's platform 231, both platforms marked."""
    rows = []
    for i, (x, mobs, shot) in enumerate(looks):
        t = round(i / 30, 4)
        opts = [{"name": "ground shot left", "target": 7, "blows": 2.0}] if shot else [{"name": "linger", "target": None}]
        rows.append(json.dumps({"mode": "COMBAT", "obs": {"t": t, "me_map": [x, -100.0], "mobs": [{"id": n, "mob": 19, "kind": "mob", "state": s, "x": mx, "y": -100.0, "platform": p}
                                                                                                    for n, mx, s, p in mobs]},
                                "timings": {"u": {"fg": "combat", "options": opts, "goals": {"combat": {"terms": {"free_at": None, "state": "wait", "where": {"off": None}}}}}}}))
    folder.mkdir()
    (folder / "ticks.jsonl").write_text("\n".join(rows), encoding="utf-8")
    (folder / "keys.jsonl").write_text("\n".join(json.dumps({"t": t, "key": k, "down": d}) for t, k, d in keys), encoding="utf-8")
    (folder / "log.txt").write_text("hunt 1 on map 10005063, the game window\nthe area: nodes 194, 231; rests off\ncharacter Beeperz: the keys\n" + "\n".join(log), encoding="utf-8")
    return folder


def test_the_empty_time_and_the_share_stood_of_it(tmp_path):
    walk = [(-400.0 + 5 * k, [], False) for k in range(60)]                 # 2 s walking, 2 s standing, then 2 s with a mob on the marks
    stand = [(-100.0, [], False)] * 60
    mob = [(-100.0, [(1, 50.0, "live", 194)], False)] * 60
    r = mg.read(hunt(tmp_path / "h", walk + stand + mob), "space")
    assert r["empty s"] == pytest.approx(4.0, abs=0.1) and r["still s"] == pytest.approx(2.0, abs=0.3)
    got = mg.rows([r])
    assert got["standing"].startswith("reported") and got["standing %"] == pytest.approx(50, abs=7)
    assert mg.rows([r] * 40)["standing"] == "MISSED"                        # (160 s of it: now it is a row)


def test_a_mob_elsewhere_leaves_the_marks_empty_and_a_dying_one_too(tmp_path):
    for state, platform, empty in (("live", 477, True), ("dying", 194, True), ("offscreen", 194, True), ("live", 231, False)):
        r = mg.read(hunt(tmp_path / f"{state}{platform}", [(0.0, [(1, 50.0, state, platform)], False)] * 60), "space")
        assert (r["empty s"] > 1) == empty, (state, platform)


def test_an_attack_with_nothing_in_reach_counts_and_one_at_a_dying_mob_does_not(tmp_path):
    key = [(1.0, "space", True), (1.1, "space", False)]
    for n, (mobs, bad) in enumerate((([], 1), ([(1, 300.0, "dying", 194)], 0), ([(1, 900.0, "dying", 194)], 1))):
        assert len(mg.read(hunt(tmp_path / str(n), [(0.0, mobs, False)] * 60, key), "space")["attacks"]) == bad


def test_the_places_gone_to_the_changes_the_turns_and_the_kinds(tmp_path):
    log = ["1.00s go at 0.90 s: from 231 x 1 to 194.1 (node 194 x -400; idle, 0 EXP, the way 1.6 s)", "2.00s go at 1.90 s: from 194 x 1 to 468.1 (node 468 x 5; seen, 41 EXP, the way 1.6 s)",
           "1.60s cast at 1.50 s: ground shot left at mob 7 -> hit"]
    keys = [(0.5, "left", True), (0.7, "left", False), (0.8, "right", True), (0.9, "right", False), (1.7, "left", True)]
    r = mg.read(hunt(tmp_path / "h", [(0.0, [], True)] * 60, keys, log), "space")
    assert r["changes"] == 1 and [g[1] for g in r["gone off"]] == [468] and r["turns"] == 1 and r["kinds"] == {"2": {"ground": 1}}
