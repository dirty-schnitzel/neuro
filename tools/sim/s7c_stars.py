"""PLAN-simulator 7c: OUR DAMAGE NUMBERS ON THE TWO RECORDINGS OF THE MURKY SWAMP II, by letter n's own reader and rules (n_read.py, n_assign.py, n_csv.py: nothing of them changed but the folders), with the
casts of the replays with the new tag reader. No game, no graphics card.

    python tools/sim/s7c_stars.py read K3|CF     every number after a cast, off the video (one thread; it goes on where it stopped) -> s7c/n/numbers_<NAME>.jsonl
    python tools/sim/s7c_stars.py assign         whose star each is -> s7c/n/stars_<NAME>.json, stars.csv
    python tools/sim/s7c_stars.py write          the numbers, the casts a kill (s4_gate.py's rules) and the touches (s7c_touch.py hits) -> neuro/sim/data/sim_seen.json, "beside the gate"
    python tools/sim/s7c_stars.py sheet          a sheet of 42 numbers of each, drawn by chance, to be read by eye -> s7c/n/sheet_<NAME>.png, .json (the reader's reading)"""
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import n_lib as N  # noqa: E402

PREP = N.CORPUS / "work" / "simulator-plan" / "s7c"
N.OUT, N.S2, N.KEPT = PREP / "n", PREP / "prep" / "S2", "track_tag"
(N.OUT / "cache").mkdir(parents=True, exist_ok=True)


def go(script: str, *args) -> None:
    was, sys.argv = sys.argv, [script, *map(str, args)]
    try:
        runpy.run_path(str(HERE / script), run_name="__main__")
    finally:
        sys.argv = was


def write() -> None:
    """How often each number was seen, by the stretches of recordings.json."""
    import csv
    import json
    import pickle
    from collections import Counter
    sys.path.insert(0, str(N.ROOT))
    from neuro.sim import exam as X
    from neuro.sim.settings import mob_name
    part = lambda cap, t: [n for n, q in X.MORE.items() if q[0] == cap and float(t) >= X.FROM[n]][-1]                              # noqa: E731
    stars, casts, touches, kinds = {}, {}, {}, {}
    for r in csv.DictReader(open(N.OUT / "stars.csv", encoding="utf-8")):
        if not kinds:
            kinds = {mob_name(k): str(k) for k in (18, 29)}                     # (the two that live there)
        if r["clean"] == "1" and r["number"].isdigit() and r["kind"] in kinds:
            q = stars.setdefault(part(r["capture"], r["cast_t"]), {}).setdefault(kinds[r["kind"]], {"normal": Counter(), "critical": Counter()})
            q["critical" if r["critical"] == "1" else "normal"][int(r["number"])] += 1
    for cap in X.MORE_TAPES:
        d = pickle.loads((N.S2 / f"casts_{cap}.pkl").read_bytes())
        for k in d["kills"]:
            hits, kind = sum(not d["casts"][i]["dry"] for i in k.get("chain") or ()), int(k.get("kind") or k.get("ekind") or 0)
            if (k.get("sure") or 0) >= 1 and hits and str(kind) in kinds.values():
                casts.setdefault(part(cap, k["t"]), {}).setdefault(str(kind), Counter())[hits] += 1
    for r in json.loads((PREP / "t" / "hits.json").read_text(encoding="utf-8")):
        if isinstance(r["kind"], int):
            q = touches.setdefault(part(r["s"], r["t"]), {}).setdefault(str(r["kind"]), {"damage": Counter(), "hit": 0, "miss": 0})
            if r["what"] == "hit" and r["size"] > 0:
                q["damage"][int(r["size"])] += 1
            if r["text"]:
                q[r["what"]] += 1
    f = X.DATA / "sim_seen.json"
    out = json.loads(f.read_text(encoding="utf-8")) | {"beside the gate": {"what": "the two recordings of The Murky Swamp II, by tools/sim/s7c_stars.py write", "stars": stars, "casts a kill": casts, "touches": touches}}
    f.write_text(json.dumps(out, separators=(",", ":"), sort_keys=True).replace('},"', '},\n"') + "\n", encoding="utf-8", newline="\n")
    print({s: {k: sum(sum(c.values()) for c in v.values()) for k, v in q.items()} for s, q in stars.items()}, casts, {s: {k: (v["hit"], v["miss"]) for k, v in q.items()} for s, q in touches.items()})


if __name__ == "__main__":
    what, *names = sys.argv[1:]
    names = names or ["K3", "CF"]
    if what == "read":
        for s in names:
            go("n_read.py", s)
    elif what == "assign":
        for s in names:
            go("n_assign.py", s)
        go("n_csv.py", *names)
    elif what == "write":
        write()
    elif what == "sheet":
        for i, s in enumerate(names):
            go("n_sheet.py", s, 42, 7 + i, s)
