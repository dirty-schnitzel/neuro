"""PLAN-damage: DO THE FITTED DRAWS STILL LOOK LIKE THE USER'S HANDS? The arena's jump-shots with the prototype's
draws (the offset and the turn tap limited to what fits the target) and with today's free draws, beside the user's own
(the style's pool at that tier): the chord's offset, its two holds, the turn tap's lead - medians, p10 / p90, and the
AUC of telling one from the other (0.5 = not at all). The likeness gate itself is PLAN-motor M2's.

    python tools/brain/damage_hands.py      -> .../damage/proto/hands.txt   (from a copy of commit 0bf444a: damage_proto.py)

The real brain's fitted draws since step D-2: tools/brain/damage_fitted.py hands.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import damage_proto as P  # noqa: E402


def auc(a, b) -> float:
    a, b = np.asarray(a), np.asarray(b)
    return float(((a[:, None] > b[None, :]).mean() + 0.5 * (a[:, None] == b[None, :]).mean()))


def main():
    import arena_gate as G
    lines = []
    for who in ("JenkinsJob2", "the reference"):
        got = {}
        for name, on in (("free draws", []), ("fitted draws", ["timed", "step", "ends", "tap"])):
            P.install(on, touch=4.0 if on else None)
            rows = []
            for seed in (1, 2):
                ar = G.WHO[who](seed=seed)
                if on:
                    ar.style.choice["combat"]["tau_s"] = 4.0
                ar.run(600.0)
                rows += [dict(p.handle.draw, turn=p.side) for _, p in ar.plays if p.what == "jump_shot" and p.handle.draw]
            got[name] = rows
            pool = ar.lib.pool("jump_shot", float(ar.reg["us.swing_s"])).items
        for f in ("off", "jh", "ah", "lead"):
            u = [i[f] for i in pool if f in i and (f != "lead" or "wup" in i)]
            s = f"{who:14} {f:4} the user p10/50/90 {np.percentile(u, [10, 50, 90]).round(3)} (n {len(u)})"
            for name, rows in got.items():
                v = [r[f] for r in rows if f in r and (f != "lead" or "wup" in r)]
                s += f" | {name} {np.percentile(v, [10, 50, 90]).round(3)} (n {len(v)}) AUC {auc(v, u):.3f}"
            lines.append(s)
            print(s, flush=True)
    (P.OUT / "hands.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
