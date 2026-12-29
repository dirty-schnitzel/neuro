"""WHAT THE BOT'S BRAIN WAS AT, look by look, in the gaps of a live hunt: its ticks.jsonl cut down to what a gap needs, and the gaps told by it (clear_gaps_lib.py has the gaps).

    import clear_gaps_brain as B;  B.ticks("H3") -> {"t", "rows"}; a row: (t, mode, fg, state, due, free_at, walk, hold, step, approach, turned, dry, options, acts, choices, seen?)
an option: (name, V, habit, u, p, x, touch, ctx); kept once read."""
import json
import pickle
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clear_gaps_lib as G  # noqa: E402


def ticks(name: str) -> dict:
    to = G.OUT / "brain" / f"{name}.pkl"
    if to.exists():
        return pickle.load(open(to, "rb"))
    rows = []
    for ln in open(G.P.HUNTS / "runs" / "card_hunt" / G.FOLDERS[name] / "ticks.jsonl", encoding="utf-8"):
        try:
            r = json.loads(ln)
        except json.JSONDecodeError:
            break
        u, tr = r["timings"].get("u") or {}, r["timings"].get("track") or {}
        c = ((u.get("goals") or {}).get("combat") or {}).get("terms") or {}
        rows.append(dict(t=r["obs"]["t"], mode=r["mode"], fg=u.get("fg"), L=r["timings"].get("L"), us=tr.get("us"), x_cast=tr.get("x_cast"), **{k: c.get(k) for k in ("state", "due", "free_at", "facing", "walk", "hold", "step", "approach", "turned", "dry", "box")},
                         best=((u.get("goals") or {}).get("combat") or {}).get("best"), pick=(c.get("where") or {}).get("pick"), passing=(c.get("where") or {}).get("passing"), moves=(c.get("where") or {}).get("moves"),
                         options=u.get("options") or [], acts=u.get("acts") or [], fired=u.get("fired") or [], choices=u.get("choices") or [], keys=r["timings"].get("keys") or []))
    to.parent.mkdir(parents=True, exist_ok=True)
    pickle.dump(rows, open(to, "wb"), 4)
    return rows


if __name__ == "__main__":
    from collections import Counter
    for n in sys.argv[1:]:
        R = ticks(n)
        print(n, len(R), Counter(r["fg"] for r in R).most_common(8), Counter(r["state"] for r in R).most_common(12))
        print(Counter(tuple(sorted(a)) + (a["act"],) for r in R for a in r["acts"]).most_common(20))
        k = [r for r in R if any(a["act"] not in ("go", "walk") for a in r["acts"])][40:46]
        for r in k:
            print(json.dumps(r)[:1500])
