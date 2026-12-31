"""Gates G1.3 and G1.6 of PLAN-dashboard step 1 on a finished utility hunt: what the dashboard cost each tick, and
whether the log's new lines and fields say what the hunt's own counters, keys.jsonl and threat_lib's rule say.

    python tools/dash/gate_hunt.py RUN [--snaps FILE] [--beside RUN2] [--out FILE]

--snaps: the snapshots a client kept of the hunt (client.py watch --out; the whole hunt: started before F7, until after
F8): their key events against keys.jsonl, their EXP and choices against the record. --beside: a hunt of the same day
with `--no-dash`: the late ticks' share and the Motor's `late` line beside this one's. A run made before the log grew:
only the hits' rule and the record's size.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "brain"))
from neuro import profile  # noqa: E402
from neuro.runtime.exp_meter import ExpMeter  # noqa: E402
from neuro.runtime.hits import HitWatch  # noqa: E402
from neuro.runtime.hunt_utility import exp_now, keys_of  # noqa: E402


def q(v, p):
    v = sorted(v)
    return v[min(len(v) - 1, int(p * len(v)))]


def spread(v, nd=3):
    return (f"n {len(v)}, min {min(v):.{nd}f} / p50 {q(v, .5):.{nd}f} / p99 {q(v, .99):.{nd}f} / max {max(v):.{nd}f}"
            if v else "n 0")


class Run:
    def __init__(self, path):
        self.path = Path(path)
        self.log = (self.path / "log.txt").read_text(encoding="utf-8", errors="replace")
        self.ticks, self.size, self.u_size = [], [], []
        with open(self.path / "ticks.jsonl", encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                tm = r["timings"]
                self.size.append(len(line))
                self.u_size.append(len(json.dumps(tm.get("u"))))
                r["timings"] = {k: tm.get(k) for k in ("parts", "keys", "exp", "serve", "gap_ms", "u", "paused")}
                r.pop("facts", None)
                r["obs"] = {k: r["obs"][k] for k in ("t", "hp_now", "hp_max", "exp_points")}
                self.ticks.append(r)
        self.keys = [json.loads(x) for x in (self.path / "keys.jsonl").read_text("utf-8").splitlines() if x.strip()]
        self.new = self.ticks[0]["timings"]["exp"] is not None

    def find(self, pat):
        m = re.search(pat, self.log)
        return m.group(1) if m else None

    def count(self, pat) -> int:
        return len(re.findall(pat, self.log, re.M))


ROWS = []


def row(name, ok, text):
    ROWS.append((name, ok, text))
    print(f"{'MET   ' if ok else 'MISSED' if ok is not None else '      '} {name}: {text}")


def cost(run, beside):
    at = {0: [], 1: [], 2: []}
    for r, nxt in zip(run.ticks, run.ticks[1:]):            # a record carries the tick before's
        p = (nxt["timings"]["parts"] or {}).get("publish")
        if p is not None:
            at[r["timings"]["serve"]["dash"]].append(p)
    for k, name, a, b in ((0, "no dashboard", 0.10, 0.25), (1, "a dashboard watching, no picture", None, None),
                          (2, "frames wanted", 0.40, 0.80)):
        v = at[k]
        row(f"G1.3 publish, {name}", None if a is None or not v else q(v, .5) <= a and q(v, .99) <= b,
            spread(v) + " ms" + (f" (p50 <= {a}, p99 <= {b})" if a else ""))
    for name, pat in (("late ticks", r"late ticks (\d+ of \d+ = [\d.]+ %)"), ("the Motor", r"motor: (\d+ key events.*)"),
                      ("a tick's work", r"speed: (tick work p50 [\d.]+ ms, p90 [\d.]+)")):
        row(f"G1.3 {name}", None, f"{run.find(pat)}" + (f"   beside {beside.find(pat)}" if beside else ""))


def hits(run, prof):
    import threat_lib as tl
    T = [r["obs"]["t"] for r in run.ticks]
    hp, mx = [r["obs"]["hp_now"] for r in run.ticks], [r["obs"]["hp_max"] for r in run.ticks]
    hp_k, bf_k = keys_of(prof, "hp"), keys_of(prof, "buff")
    downs = [sorted(k["t"] for k in run.keys if k["down"] and k["key"] in ks) for ks in (hp_k, bf_k)]
    want = [(round(h["t"], 2), h["before"], h["after"]) for h in tl.hp_falls(T, hp, mx, *downs)[0]]
    w, got, at = HitWatch(), [], [0, 0]
    for t, h in zip(T, hp):
        new = []
        for i, d in enumerate(downs):
            j = at[i]
            while j < len(d) and d[j] <= t:
                j += 1
            new.append(d[at[i]:j])
            at[i] = j
        got += w.update(t, h, new[0], [(d, "buff") for d in new[1]])     # (no cost known: hp_falls' own rule)
    got = [(round(h["t"], 2), h["before"], h["after"]) for h in got + w.finish()]
    row("G1.6 the live rule on this run", got == want, f"{len(got)} hits, threat_lib.hp_falls {len(want)}")
    if run.new:
        said = [(float(a), int(b), int(c)) for a, b, c in re.findall(r"hit on us at ([\d.]+) s: HP (\d+) -> (\d+)", run.log)]
        row("G1.6 the hits said", said == want, f"{len(said)} lines, threat_lib.hp_falls {len(want)}"
            + ("" if said == want else f"; only said {sorted(set(said) - set(want))}, only there {sorted(set(want) - set(said))}"))


def events(run):
    st = json.loads(run.find(r"s combat (\{.*?\});"))
    pots = json.loads(run.find(r"s potions (\{.*\}); taps"))
    for what, pat, n in (("casts", r"s cast at [\d.]+ s: ", st.get("casts", 0)),
                         ("no reaction", r"s cast at .*-> no reaction$", st.get("casts with no reaction", 0)),
                         ("no mob in the box", r"s cast at .*-> no mob in the box$", st.get("casts with no mob in the box", 0))):
        row(f"G1.6 {what}", run.count(pat) == n, f"{run.count(pat)} lines, the end line {n}")
    row("      the casts' results", None, f"hit {run.count(r's cast at .*-> hit$')}, not judged {run.count('-> not judged')}")
    for use, p in pots.items():
        U = use.upper()
        asked, steps = run.count(rf"-> {U} potion \d"), run.count(rf"{U} potion: its step")
        presses = asked - run.count(rf"{U} potion: its key never") + run.count(rf"{U} potion: a press nobody")
        row(f"G1.6 the {U} potion", (asked, presses, steps) == (p["asked"], p["presses"], p["steps"]),
            f"lines: asked {asked}, presses {presses}, steps {steps}; the end line {p}")


def fields(run, snaps):
    sent = sorted((k["t"], k["key"], k["down"]) for k in run.keys)
    rec = sorted(tuple(x) for r in run.ticks for x in r["timings"]["keys"])
    tail = [k for k in sent if k not in set(rec)]
    last = run.ticks[-1]["obs"]["t"]
    row("G1.6 the record's keys", len(set(rec)) == len(rec) and all(k[0] > last - 0.05 for k in tail),
        f"{len(rec)} of keys.jsonl's {len(sent)}, each once; {len(tail)} after the last tick (the release)")
    m, bad, paused = ExpMeter(), 0, run.count(r"PAUSED: (?!scene)")
    for r in run.ticks:
        m.update(r["obs"]["t"], r["obs"]["exp_points"])
        mine, its = exp_now(m), r["timings"]["exp"]
        bad += mine["total"] != its["total"] or (not paused and mine != its)
    row("G1.6 the EXP figures", bad == 0, f"{bad} of {len(run.ticks)} ticks differ from ExpMeter's" + (
        f" (the hunt was paused {paused} time(s): the totals only)" if paused else ""))
    states = {}
    for r in run.ticks:
        u = r["timings"]["u"]
        if u and u["goals"].get("combat"):
            s = u["goals"]["combat"]["terms"]["state"]
            states[s] = states.get(s, 0) + 1
    row("      Combat's states", None, json.dumps(states))
    flags = [f for r in run.ticks for f in r.get("flags") or ()]
    lines = [int(x) for x in re.findall(r"FLAG (\d+)$", run.log, re.M)]
    row("G1.4 the flags", flags == lines, f"in the records {flags}, in the log {lines}")
    if snaps:
        S = [json.loads(x) for x in Path(snaps).read_text("utf-8").splitlines()]
        S = [s for s in S if s.get("hunt") == S[-1].get("hunt")]
        n = [s["tick"] for s in S]
        row("G1.6 the snapshots", n == list(range(n[0], n[0] + len(n))) and S[-1].get("end", False),
            f"{len(n)} from tick {n[0]} to {n[-1]} of {len(run.ticks)} + the closing one; missed {n[-1] - n[0] + 1 - len(n)}")
        got = [tuple(x) for s in S for x in s["keys"]]
        first = next(r["obs"]["t"] for r in run.ticks if r["n"] == n[0])
        want = [k for k in sent if k[0] > first - 0.034]
        row("G1.6 the snapshots' keys", sorted(got)[-len(want):] == want and len(set(got)) == len(got),
            f"{len(got)} of keys.jsonl's {len(sent)}, every one once")
        by = {r["n"]: r["timings"] for r in run.ticks}
        bad = sum(s["u"] != by[s["tick"]]["u"] or s["exp"] != by[s["tick"]]["exp"] or s["parts"] != by[s["tick"]]["parts"]
                  for s in S if not s.get("end"))
        row("G1.6 the snapshots are the record", bad == 0, f"{bad} differ (u, exp, parts)")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("run")
    ap.add_argument("--snaps")
    ap.add_argument("--beside")
    ap.add_argument("--out")
    a = ap.parse_args()
    run, beside = Run(a.run), Run(a.beside) if a.beside else None
    prof = profile.load(run.find(r"character (\S+): the keys"))
    print(f"{run.path}: {len(run.ticks)} ticks, {run.ticks[-1]['obs']['t']:.0f} s, {prof.name}")
    row("      a tick's record, bytes", None, f"{spread(run.size, 0)}; the brain's log in it {spread(run.u_size, 0)}")
    if run.new:
        cost(run, beside)
        events(run)
        fields(run, a.snaps)
    hits(run, prof)
    if a.out:
        Path(a.out).write_text("\n".join(f"{'' if ok is None else 'MET' if ok else 'MISSED'}\t{n}\t{t}" for n, ok, t in ROWS),
                               encoding="utf-8")
    return sum(ok is False for _, ok, _ in ROWS)


if __name__ == "__main__":
    sys.exit(main())
