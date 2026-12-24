"""EACH CHARACTER'S BLOWS A KILL AS ON ITS RECORDINGS -> tests/world/blows.json (PLAN-movement MV-2): the input of the arena's mobs.

    python tools/brain/world_blows.py

Read off measurement S's cast chains (F:/dev/maple-corpus/work/movement-plan/S2/casts_<capture>.pkl, made by tools/brain/mv_s2_lib.py): the casts
given to one mob to its kill THAT HIT (a cast with no reaction is a miss: the arena draws those apart), of the kills with a sure cast. A character = its recorded
profile, so another claw is another row. {profile: {"captures", "blows": {mob kind: {casts: kills}}}}; a kind with fewer than 5 kills is left out."""
import json
import pickle
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
S2 = Path("F:/dev/maple-corpus/work/movement-plan/S2")
WHOSE = {"recorded/Neuralz-2026-12-22": ("N5",), "recorded/JenkinsJob2-2026-12-10": ("JJ2",), "recorded/Beeperz-2026-12-10": ("REF",),
         "recorded/Beeperz-2026-12-22": ("K1", "K2", "K3", "K4")}


def main():
    out = {}
    for who, caps in WHOSE.items():
        n = defaultdict(Counter)
        for c in caps:
            d = pickle.loads((S2 / f"casts_{c}.pkl").read_bytes())
            for k in d["kills"]:
                hits = sum(not d["casts"][i]["dry"] for i in k.get("chain") or ())
                if (k.get("sure") or 0) >= 1 and hits:
                    n[int(k.get("kind") or k.get("ekind") or 0)][hits] += 1
        out[who] = {"captures": list(caps), "blows": {str(k): dict(sorted(v.items())) for k, v in sorted(n.items()) if k and sum(v.values()) >= 5}}
    f = ROOT / "tests" / "world" / "blows.json"
    f.write_text(json.dumps(out, indent=1), encoding="utf-8")
    for w, r in out.items():
        print(w, {k: v for k, v in r["blows"].items()})


if __name__ == "__main__":
    main()
