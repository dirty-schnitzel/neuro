"""T: hunt 1 of 2026-12-24 (Neuralz, level 14, Henesys Hunting Ground II; no video kept in the bank): every fall of the HUD's HP beside the mob on us, from its ticks. One thread.
    python tools/sim/t_hunt1.py       -> t/hunt1.json"""
import json
import sys
from collections import defaultdict

sys.path[:0] = ["tools/sim", "."]
import t_lib as TL  # noqa: E402

B = r"C:\Users\Yoav\dev\neuro\.claude\worktrees\movement-build\runs\card_hunt\20261224_092642_card_hunt_1\ticks.jsonl"
R = []
for q in open(B, encoding="utf-8"):
    d = json.loads(q)
    o = d["obs"]
    cam = o.get("cam") or o.get("scene_cam")
    me = o.get("me_map") or ([o["me"][0] + cam[0], o["me"][1] + cam[1]] if o.get("me") and cam else None)
    if me is None and o.get("me") and o["mobs"]:
        m = o["mobs"][0]
        me = [o["me"][0] + m["x"] - m["sx"], o["me"][1] + m["y"] - m["sy"]]
    R.append((o["t"], me, o.get("hp_now"), [(m["mob"], m["x"], m["y"], m["state"]) for m in o["mobs"]]))


def box(k):
    f = json.loads((TL.ROOT / "assets/mcw/mobs" / str(k) / "mob.json").read_text(encoding="utf-8"))["frames"]
    f = (f.get("stand") or f.get("move"))[0]
    return (*f["lt"], *f["rb"])


out, last = [], None
for i, (t, me, hp, mobs) in enumerate(R):
    if hp is None:
        continue
    if last is not None and hp < last:
        kinds = set()
        for (u, p, _, ms) in R[max(0, i - 25):i]:
            if p and 0.28 <= t - u <= 0.62:
                for k, x, y, st in ms:
                    l, tp, r, _ = box(k)
                    if st in ("live", "hit", "tentative") and x + l - 12 <= p[0] <= x + r + 12 and y + tp - 12 <= p[1] <= y + 32:
                        kinds.add(k)
        out.append((round(t, 2), last - hp, sorted(kinds)))
    last = hp
by = defaultdict(list)
for t, s, k in out:
    by[k[0] if len(k) == 1 else "two" if k else "none"].append(s)
st = TL.stats("NZ14")
for k, v in by.items():
    print(TL.mob(k)["name"] if isinstance(k, int) else k, len(v), sorted(v), "calculated", TL.rng_(st, k)[:2] if isinstance(k, int) else "")
(TL.OUT / "hunt1.json").write_text(json.dumps(out), encoding="utf-8")
