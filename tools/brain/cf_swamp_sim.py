"""THE SWAMP SIMULATED: today's brain and Motor in tests/arena_floors.py on The Murky Swamp II, Beeperz as in play (his buffs his own to cast), read for the same rows as
the user's CFt and K3t. FAULTS ONLY (stuck, no way, a floor never visited); its kills and EXP are nothing of the game's.

    python tools/brain/cf_swamp_sim.py NAME SEEDS SECONDS [touch_s=4.8] [where.seen=...] [open=0] [cap=16] [--map 10003061]     -> swamp/sim_NAME.jsonl (a row a seed)
    python tools/brain/cf_swamp_sim.py table NAME [NAME ...]

SEEDS "1-6". open: one list (cf_swamp_open.py), its number the least belief that competes. HP 1232, and a pet that drinks 160 under 40 %. touch_s: the style's price of a touch; where.<term>: a weight of the style's choice of place. The floors are the joined ones; a visit = standing on one, air back onto
it does not end it, 0.5 s or more. HITS / TOUCHES by our body then: rope, top (1.0 s out of a rope), landing (0.5 s after coming down from another floor, or in that air), air, floor.
CIRCUIT: of the steps between floors of the ring 17 - 50 - 47 - 43 - 37 - 96 - 17, those that go on the same way as the step before.
"""
import ctypes
import json
import sys
from collections import Counter
from pathlib import Path

ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tests"), str(ROOT / "tools" / "brain")]
SW = Path(r"F:\dev\maple-corpus\work\movement-plan\careful\swamp")
RING = (17, 50, 47, 43, 37, 96)
JOIN = {60: 17, 83: 47, 100: 96}
SWAMP = 10003111


def ring_steps(seq):
    """[+1 / -1 / 0 a step] round the ring"""
    out = []
    for a, b in zip(seq, seq[1:]):
        if a in RING and b in RING:
            k = (RING.index(b) - RING.index(a)) % 6
            out.append(1 if k == 1 else -1 if k == 5 else 0)
    return out


def same_way(seq):
    s = ring_steps(seq)
    v = [a == b for a, b in zip(s, s[1:]) if a and b]
    return sum(v), len(v)


def visits(rows, least=0.5):
    """rows (t, place, node) -> [(floor, from, to)] of the stands"""
    out = []
    for t, p, n in rows:
        if p != "stand" or n is None:
            continue
        n = JOIN.get(n, n)
        if out and out[-1][0] == n:
            out[-1][2] = t
        else:
            out.append([n, t, t])
    v = [x for x in out if x[2] - x[1] >= least]
    m = []
    for x in v:
        if m and m[-1][0] == x[0]:
            m[-1][2] = x[2]
        else:
            m.append(x)
    return m


def one(seed, seconds, sets, map_id):
    from arena_floors import Floors

    class F(Floors):
        def tick(self):
            if self.hp < 0.4 * self.hp_max and self.died is None and self.wt >= self.pet_t:     # THE PET drinks (the arena has none: Beeperz's brain leaves the HP to it, and died)
                self.hp, self.pet_t, self.drunk = min(self.hp_max, self.hp + 160), self.wt + 0.5, self.drunk + 1
            b = self.body
            self.trail.append((self.ticks / self.fps, b.mode, b.node, b.x, b.y))
            return super().tick()

        def _touch(self, t, m):
            n = self.hits_taken
            super()._touch(t, m)
            b = self.body
            self.tlog.append((t, self.hits_taken > n, int(m["kind"]), len(self.trail)))
    cap = int(sets.pop("cap", 16))
    if "open" in sets:
        import cf_swamp_open
        cf_swamp_open.patch(sets.pop("open"), False, False, sets.pop("stay", 0.0))
    f = F("recorded/Beeperz-2026-12-22", map_id=map_id, seed=seed, cap=cap, live_buffs=True)
    f.trail, f.tlog, f.pet_t, f.drunk = [], [], 0.0, 0
    f.hp = f.hp_max = 1232
    c, st = f.brain.combat, f.brain.style
    if "touch_s" in sets:
        c.st = dict(c.st, touch_s=sets["touch_s"])
    for k, v in sets.items():
        if k.startswith("where."):
            w = c.where
            w.st = {**w.st, "habit_s": {**w.st["habit_s"], k[6:]: v}}
    f.run(seconds)
    from neuro.nav.body import AIR, ROPE, STAND
    nm = {AIR: "air", ROPE: "rope", STAND: "stand"}
    rows = [(t, nm.get(m, str(m)), n) for t, m, n, _, _ in f.trail]
    V = visits(rows)
    rope = sum(r[1] == "rope" for r in rows) / len(rows)
    sit = Counter()
    for t, hit, kind, i in f.tlog:
        i = min(i, len(rows) - 1)
        p = rows[i][1]
        back = rows[max(0, i - 45):i + 1]
        last = [JOIN.get(r[2], r[2]) for r in back if r[1] == "stand"]
        fl = [r for r in rows[max(0, i - 15):i + 1] if r[1] == "stand"]
        nxt = next((JOIN.get(r[2], r[2]) for r in rows[i:i + 60] if r[1] == "stand"), None)
        if p == "rope":
            s = "rope"
        elif any(r[1] == "rope" for r in rows[max(0, i - 30):i + 1]):
            s = "rope's top"
        elif len(set(last)) > 1 or (p == "air" and last and nxt is not None and nxt != last[-1]):
            s = "landing"
        else:
            s = "air" if p == "air" else "floor"
        sit[s] += 1
        if hit:
            sit["hit " + s] += 1
    seq = [v[0] for v in V]
    from math import isfinite
    r = f.floors()
    path = sum(abs(b[3] - a[3]) for a, b in zip(f.trail, f.trail[1:]) if isfinite(a[3]) and isfinite(b[3]))
    return dict(seed=seed, seconds=round(f.seconds, 1), arena=r, seq=seq, visits=[(v[0], round(v[1], 1), round(v[2] - v[1], 2)) for v in V], rope=round(rope, 4), sit=dict(sit),
                px_s=round(path / f.seconds, 1),
                kinds=dict(Counter(str(k) for _, h, k, _ in f.tlog if h)), lines=[x for x in f.lines if "way" in x[1] or "stuck" in x[1]][:12], down=f.let_go())


def table(names):
    import numpy as np
    for n in names:
        R = [json.loads(x) for x in open(SW / f"sim_{n}.jsonl", encoding="utf-8")]
        m = sum(r["seconds"] for r in R) / 60
        a = [r["arena"] for r in R]
        sp = lambda v: "%.1f [%.1f-%.1f]" % (np.mean(v), min(v), max(v))  # noqa: E731
        vs = [v for r in R for v in r["visits"]]
        sh = Counter()
        for v in vs:
            sh[v[0]] += v[2]
        k = Counter()
        for x in a:
            for g, c in x["grounds"].items():
                k[g] += c
        w = [same_way(r["seq"]) for r in R]
        sit = Counter()
        for r in R:
            sit.update(r["sit"])
        up = Counter()
        for r in R:
            s = r["seq"]
            for p, q in zip(s, s[1:]):
                up[(p, q)] += 1
        t43 = up[(43, 47)], up[(43, 37)]
        print(f"== {n}: {len(R)} runs of {R[0]['seconds']:.0f} s, stuck {sum(x['stuck'] or 0 for x in a)}, stop {[x['stop'] or x['late_stop'] for x in a if x['stop'] or x['late_stop']]}, fell {sum(bool(x['fell']) for x in a)}, died {sum(x['died'] is not None for x in a)}, down at the end {sum(bool(r['down']) for r in R)}, "
              f"links failed twice {sum(x['failed_twice'] or 0 for x in a)}")
        print("   kills/min", sp([x["kills"] / r["seconds"] * 60 for x, r in zip(a, R)]), " floor changes/min", sp([(len(r["seq"]) - 1) / r["seconds"] * 60 for r in R]), " touches/kill %.3f" % (sum(x["touches"] for x in a) / max(1, sum(x["kills"] for x in a))),
              " touches/h %.0f hits/h %.0f" % (60 * sum(x["touches"] for x in a) / m, 60 * sum(x["hits"] for x in a) / m), " casts/kill %.2f" % (sum(x["casts"] for x in a) / max(1, sum(x["kills"] for x in a))))
        print("   visit s p10/50/90", np.round(np.percentile([v[2] for v in vs], (10, 50, 90)), 1).tolist(), " share of the standing", {q: round(sh[q] / sum(sh.values()), 2) for q in (*RING, *[z for z in sh if z not in RING])},
              " runs that never stood on a floor", {q: sum(q not in r["seq"] for r in R) for q in RING})
        print("   kills by ground", dict(k.most_common()), " rope", sp([100 * r["rope"] for r in R]), "%  same way round", f"{sum(x for x, _ in w)}/{sum(y for _, y in w)}", " one side", Counter(z for r in R for z in ring_steps(r["seq"])), " 43>47 / 43>37", t43)
        print("   touches by place", {q: v for q, v in sit.most_common()}, " px/s", sp([r["px_s"] for r in R]), "lines", [x for r in R for x in r["lines"]][:4])
        print("   steps", dict(up.most_common(14)))


if __name__ == "__main__":
    if sys.argv[1] == "table":
        table(sys.argv[2:])
        sys.exit()
    name, sd, secs = sys.argv[1], sys.argv[2], float(sys.argv[3])
    sets, mp = {}, SWAMP
    A = sys.argv[4:]
    if "--map" in A:
        mp = int(A[A.index("--map") + 1])
        A = A[:A.index("--map")]
    for z in A:
        q, v = z.split("=")
        sets[q] = float(v)
    lo, hi = map(int, sd.split("-"))
    for seed in range(lo, hi + 1):
        r = one(seed, secs, dict(sets), mp)
        with open(SW / f"sim_{name}.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps(r, default=float) + "\n")
        print(seed, r["arena"]["kills"], r["arena"]["stuck"], len(r["seq"]), flush=True)
