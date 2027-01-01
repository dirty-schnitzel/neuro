"""PLAN-motor M4 amendment, the lag measurement's first half: one table of the bot's looks for each card recording.

    python tools/brain/m4_lag_looks.py            -> OUT/looks_<name>.pkl for the two recordings below

OUT = F:\\dev\\maple-corpus\\work\\utility-plan\\m4-amend\\lag. Reads only; no GPU, no game.

Per look (30 a second): t (the frame's ARRIVAL on this PC, the keys' clock), n, the screen tag box, the scene camera C,
the HUD's HP / MP, and our place by the tracker's own Us (neuro/track/us.py) on the map's graph (track/graph.py: stand
= a surface within 3 px of our feet, 5 on a slope; rope; else air), run here with the RECORDING'S OWN keys, unshifted
(a rope needs a grab key; nothing else of the place reads a key).
  rec1  20261219_002407_card (record --card): the kept replay F:\\dev\\maple-corpus\\work\\card-perception\\replay\\step4
        (carddump.py rec --step 2: the even video frames), rows' facts.
  rec2  card-build runs\\card\\20261218_234219_card_1 (serve --card --observe): ticks.jsonl's facts, as perceived live.
"""
import json
import pickle
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from neuro.config import Config  # noqa: E402
from neuro.track.graph import PLACES, Graph  # noqa: E402
from neuro.track.us import Us  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\utility-plan\m4-amend\lag")
REC1 = Path(r"F:\dev\maple-corpus\card\20261219_002407_card")
KEPT1 = Path(r"F:\dev\maple-corpus\work\card-perception\replay\step4\20261219_002407_card")
REC2 = Path(r"C:\Users\Yoav\dev\neuro\runs\_from_deleted_worktrees\card-build\card\20261218_234219_card_1")
MAPS = {"rec1": 10001011, "rec2": 10001070}


class F:
    """The FrameFacts fields Us reads."""

    def __init__(self, t, C, facts):
        self.t, self.scene_cam = t, (tuple(C) if C is not None else None)
        self.fit, self.drops, self.tag = facts.get("fit"), facts.get("drops"), facts.get("tag")
        self.tags, self.patches = facts.get("tags"), facts.get("patches")
        self.slots = facts.get("slots") or {}
        self.hp, self.mp, self.exp_points = facts.get("hp"), facts.get("mp"), facts.get("exp_points")


def jsonl(p: Path) -> list:
    return [json.loads(s) for s in p.read_text(encoding="utf-8").splitlines() if s.strip()]


def rows1():
    for p in sorted(KEPT1.glob("rows_*.pkl")):
        for r in pickle.loads(p.read_bytes()):
            yield r["n"], r["t"], r["C"], r["facts"]


def rows2():
    for r in jsonl(REC2 / "ticks.jsonl"):
        f = r.get("facts") or {}
        yield r["n"], r["obs"]["t"], f.get("scene_cam"), f


def build(name: str, rows, keys: list) -> list:
    cfg = Config()
    mj = json.loads((ROOT / "assets" / "mcw" / "maps" / str(MAPS[name]) / "map.json").read_text(encoding="utf-8"))
    us = Us(Graph(mj, track=cfg.track, edges=False), cfg.track)
    keys = sorted(keys, key=lambda k: k["t"])
    ki, out = 0, []
    for n, t, C, facts in rows:
        k0 = ki
        while ki < len(keys) and keys[ki]["t"] <= t:
            ki += 1
        us.update(F(t, C, facts), keys[k0:ki])
        p = us.place
        seen = bool(us.seen and p is not None and p.x is not None)
        out.append({"n": n, "t": t, "C": None if C is None else tuple(C), "tag": facts.get("tag"),
                    "hp": facts.get("hp"), "mp": facts.get("mp"), "seen": seen,
                    "place": PLACES[p.place] if seen else None, "x": p.x if seen else None,
                    "y": p.y if seen else None, "node": p.node if seen else None,
                    "box": us.box[:4] if us.box is not None else None})
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, rows, kp in (("rec1", rows1(), REC1 / "keys.jsonl"), ("rec2", rows2(), REC2 / "keys.jsonl")):
        keys = jsonl(kp)
        L = build(name, rows, keys)
        (OUT / f"looks_{name}.pkl").write_bytes(pickle.dumps({"looks": L, "keys": keys}))
        from collections import Counter
        print(name, len(L), "looks", Counter(r["place"] for r in L), "keys", len(keys), flush=True)


if __name__ == "__main__":
    main()
