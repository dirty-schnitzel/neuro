"""The second mock-up's extra data (after mock_pack.py): the key log, the EXP rates, the tick's budget and the brain's
events up to one tick of a utility hunt. Every value comes from the run's own files, nothing is made up.

usage: python tools/dash/data/mock_extra.py RUN_DIR N --out DIR      -> DIR/extra.json

- keys: the Motor's keys.jsonl as presses [t down, key, held seconds or null (still down)], and the keys down at N.
- exp: points now and at the start, the session's rate and the last 5 minutes' (no level-up in this run: asserted).
- ticks: the 300 ticks to N: [gap to the tick before in ms, perceive ms, brain ms]; parts: N's timings.parts.
- events: [t, words] - casts (analyst/casts.json: the drawn shot, its target, `reacted` = the mob's reaction seen;
  a cast younger than 0.9 s has no result yet), the active goal's changes (timings.u.fg), falls of obs.hp_now that
  are still there 0.5 s later (a hit on us; the HUD's misreads come back).
"""
import json
import sys
from pathlib import Path


def rows(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def main():
    run, n, out = Path(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[sys.argv.index("--out") + 1])
    ticks = []
    for r in rows(run / "ticks.jsonl"):
        o, tm = r["obs"], r["timings"]
        ticks.append((r["n"], o["t"], o["exp_points"], o["hp_now"], (tm.get("u") or {}).get("fg"),
                      tm.get("perceive_ms"), tm.get("brain_ms"), tm.get("parts") if r["n"] == n else None))
        if r["n"] >= n + 30:                       # half a second and more past N, for the HP falls' check
            break
    i = next(k for k, r in enumerate(ticks) if r[0] == n)
    t = ticks[i][1]

    presses, down = [], {}
    for e in rows(run / "keys.jsonl"):
        if e["t"] > t:
            break
        if e["down"]:
            down[e["key"]] = len(presses)
            presses.append([e["t"], e["key"], None])
        elif e["key"] in down:
            p = presses[down.pop(e["key"])]
            p[2] = round(e["t"] - p[0], 4)

    pts = [(r[1], r[2]) for r in ticks[:i + 1] if r[2] is not None]
    assert all(b[1] >= a[1] for a, b in zip(pts, pts[1:])), "the points fell: a level-up or a misread"
    back = next(p for p in pts if p[0] >= t - 300)
    exp = {"points": pts[-1][1], "total": pts[-1][1] - pts[0][1],
           "session_h": (pts[-1][1] - pts[0][1]) / (t - pts[0][0]) * 3600,
           "last5_h": (pts[-1][1] - back[1]) / (t - back[0]) * 3600}

    ev = []
    for c in json.loads((run / "analyst" / "casts.json").read_text(encoding="utf-8")):
        if c["t"] <= t:
            res = "in the air" if t - c["t"] < 0.9 else "hit" if c["reacted"] else "no reaction"
            ev.append([c["t"], f"cast: {c['chosen']} at {c['target']} -> {res}"])
    for a, b in zip(ticks[:i], ticks[1:i + 1]):
        if a[4] != b[4]:
            ev.append([b[1], f"goal: {a[4] or 'none'} -> {b[4] or 'none'}"])
    for k in range(1, i + 1):
        a, b = ticks[k - 1][3], ticks[k][3]
        later = next((r[3] for r in ticks[k:] if r[1] >= ticks[k][1] + 0.5), None)
        if a is not None and b is not None and later is not None and b < a and later < a:
            ev.append([ticks[k][1], f"hit on us: HP {a} -> {b}"])
    ev.sort()
    last = ticks[i - 299:i + 1]
    prev = ticks[i - 300:i]
    extra = {"t": t, "keys": presses[-40:], "down": sorted(down), "exp": exp, "parts": ticks[i][7],
             "ticks": [[round((b[1] - a[1]) * 1000, 2), b[5], b[6]] for a, b in zip(prev, last)], "events": ev}
    (out / "extra.json").write_text(json.dumps(extra, indent=1), encoding="utf-8")
    print("t", t, "down", sorted(down), "exp", exp, "events", len(ev))
    print("gaps ms max", max(x[0] for x in extra["ticks"]), "over 40:", sum(x[0] > 40 for x in extra["ticks"]))
    for e in ev[-25:]:
        print(e)
    print(presses[-12:])


if __name__ == "__main__":
    main()
