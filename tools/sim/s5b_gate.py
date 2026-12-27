"""PLAN-simulator STEP 5b'S GATE (a), and what was read again: the engine's touches against the recorded ones, our body and the mobs held where the tapes had them. Kept replays only: no game, no GPU.

    python tools/sim/s5_throw.py run [CAPTURE ...] --first N --tag _bN         the windows first, two seeds from N on (three repetitions: 0, 10, 20)
    python tools/sim/s5b_gate.py touches [_b0 _b10 _b20]                       -> simulator-plan/s5b/touches.json: a line a repetition, then the tapes one by one
    python tools/sim/s5b_gate.py kills [_b0:_r0 _b10:_r10 _b20:_r20]           what the rule and the test's own change do to the simulated kills, window by window
    python tools/sim/t_hits.py --more --to F:/dev/maple-corpus/work/simulator-plan/s5b/hits_more
                                                                               evidence T's touches with those 40, whose they were looked for 50 px over our feet; then
    python tools/sim/s5b_gate.py chance                                        the share of the touches that is a hit, step 4's pairs: as step 4 had it, with the 40, and with the hits
                                                                               whose number was not read, too -> simulator-plan/s5b/chance.json

THE COUNT is docs/plans/simulator/step-5-contacts.md's: the touches at 2-15 s of every window (a window every 5 s, so one counts several times). RECORDED: t/hits.json, and the 40 MISSes read
after it (s5/contacts/more_all.json). H1 has no texts read: it is not in it.
THE GATE, as the plan's manager wrote it before any of these runs: simulated / recorded, all eight tapes pooled, 0.90-1.10; and by itself on K1, K4, M2, JJ2, H2, on which the rule was not
measured. The median of the three repetitions. The interval: 95 % of 2,000 draws of whole 60 s blocks."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

PLAN = Path(r"F:\dev\maple-corpus\work\simulator-plan")
THROW, OUT = PLAN / "s5" / "throw", PLAN / "s5b"
MEASURED, CHECK = ("REF", "M1", "N5"), ("K1", "K4", "M2", "JJ2", "H2")
FROM_S, TO_S, LOW, HIGH = 2.0, 15.0, 0.90, 1.10


def rows(cap: str, tag: str) -> list:
    return [json.loads(x) for x in open(THROW / f"win_{cap}_both{tag}.jsonl", encoding="utf-8")]


def recorded(cap: str) -> np.ndarray:
    old = [r["t"] for r in json.loads((OUT / "hits_as_step_4" / "hits.json").read_text(encoding="utf-8")) if r["s"] == cap]             # (t/hits.json holds the 40 too since step 7)
    after = [e["t"] for e in json.loads((PLAN / "s5" / "contacts" / "more_all.json").read_text(encoding="utf-8")) if e["s"] == cap and e["miss"]]
    return np.sort(np.array(old + after))


def counted(cap: str, tag: str) -> dict:
    """{60 s block: [simulated, recorded]}."""
    real, out = recorded(cap), {}
    for r in rows(cap, tag):
        q = out.setdefault((cap, int(r["t0"] // 60)), np.zeros(2))
        a, b = np.searchsorted(real, (r["t0"] + FROM_S, r["t0"] + TO_S))
        q += sum(FROM_S <= t < TO_S for t in r["touches"]), b - a
    return out


def ratio(blocks: list) -> dict:
    v = np.array(blocks)
    k = np.random.default_rng(0).integers(0, len(v), (2000, len(v)))
    s = v[k].sum(1)
    return {"simulated": int(v[:, 0].sum()), "recorded": int(v[:, 1].sum()), "ratio": round(float(v[:, 0].sum() / v[:, 1].sum()), 3),
            "interval": [round(float(x), 3) for x in np.percentile(s[:, 0] / np.maximum(s[:, 1], 1), (2.5, 97.5))]}


def touches(tags: list) -> dict:
    out = {}
    for tag in tags:
        by = {c: list(counted(c, tag).values()) for c in MEASURED + CHECK}
        sets = {"all eight": MEASURED + CHECK, "measured on": MEASURED, "the check": CHECK, **{c: (c,) for c in by}}
        out[tag] = {n: ratio([b for c in caps for b in by[c]]) for n, caps in sets.items()}
    text = lambda q: f"{q['simulated']}/{q['recorded']} = {q['ratio']:.3f} [{q['interval'][0]:.2f}-{q['interval'][1]:.2f}]"  # noqa: E731
    for n in next(iter(out.values())):
        mid = float(np.median([q[n]["ratio"] for q in out.values()]))
        gate = "" if n not in ("all eight", "the check") else "  MET" if LOW <= mid <= HIGH else "  MISSED"
        print(f"{n:12s} median {mid:.3f}{gate}   " + "   ".join(text(q[n]) for q in out.values()))
    OUT.mkdir(exist_ok=True)
    (OUT / "touches.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    return out


def kills(pairs: list) -> None:
    for p in pairs:
        now, was = p.split(":")
        for c in MEASURED + CHECK + ("H1",):
            a, b = rows(c, now), rows(c, was)
            assert [(r["t0"], r["seed"]) for r in a] == [(r["t0"], r["seed"]) for r in b]
            name = lambda r: [(t, m) for t, m, *_ in r["sim"]]  # noqa: E731
            other = [(x, y) for x, y in zip(a, b) if name(x) != name(y)]
            print(f"{p:9s}{c:4s} simulated kills {sum(len(r['sim']) for r in b)} -> {sum(len(r['sim']) for r in a)}; windows with another kill or moment {len(other)} of {len(a)}, first: "
                  f"{[(x['t0'], x['seed'], sorted(set(name(x)) ^ set(name(y)))) for x, y in other[:2]]}")


def chance() -> dict:
    """Step 4's gate (b) once more: the touches since the patch, pairs of character and kind with 30 or more of them."""
    sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2])]
    import s4_gate as S4
    from neuro.sim.sheet import Sheet
    old, new = (json.loads(p.read_text(encoding="utf-8")) for p in (OUT / "hits_as_step_4" / "hits.json", OUT / "hits_more" / "hits.json"))
    out = {}
    for name, H, every in (("step 4", old, False), ("with the 40", new, False), ("and unread hits", new, True)):
        n = {}
        for h in H:
            if isinstance(h["kind"], int) and h["whole"] and (h["text"] or every) and h["s"] not in S4.BEFORE_THE_PATCH:
                n.setdefault((h["who"], h["kind"]), [0, 0])[h["what"] == "miss"] += 1
        q = out[name] = {}
        for (who, kind), (hit, miss) in sorted(n.items()):
            if hit + miss >= 30:
                lo, hi = S4.wilson(hit, hit + miss)
                q[f"{who} {kind}"] = [hit, hit + miss, hit / (hit + miss), lo, hi, Sheet(*S4.WHO[who]).against(kind).touch]
    for k in out["with the 40"]:
        print(f"{k:8s} " + " | ".join(f"{q[k][0]:3d}/{q[k][1]:3d} {100 * q[k][2]:5.1f} [{100 * q[k][3]:.0f}-{100 * q[k][4]:.0f}]{'' if q[k][3] <= q[k][5] <= q[k][4] else ' OUT'}" if k in q else "-" for q in out.values())
              + f" | calculated {100 * out['with the 40'][k][5]:.1f}")
    for who in ("BZ", "JJ"):                    # (Neuralz has no pair of 30)
        for name, q in out.items():
            v = [x for k, x in q.items() if k.startswith(who)]
            hit, e, sd = sum(x[0] for x in v), sum(x[1] * x[5] for x in v), sum(x[1] * x[5] * (1 - x[5]) for x in v) ** 0.5
            print(f"{who} {name:16s} {len(v)} pairs, {sum(x[1] for x in v)} touches: hits {hit} against {e:.1f} calculated = {100 * (hit / e - 1):+.1f} %, z {(hit - e) / sd:+.2f}")
    (OUT / "chance.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["touches", "kills", "chance"])
    ap.add_argument("args", nargs="*")
    a = ap.parse_args()
    if a.what == "chance":
        chance()
    elif a.what == "kills":
        kills(a.args or ["_b0:_r0", "_b10:_r10", "_b20:_r20"])
    else:
        touches(a.args or ["_b0", "_b10", "_b20"])


if __name__ == "__main__":
    main()
