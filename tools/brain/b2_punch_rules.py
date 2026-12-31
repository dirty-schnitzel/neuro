"""PLAN-utility 2b-2 offline, item 10 (`punch`): WHICH RULE SEPARATES A PUNCH FROM A THROW - candidate rules scored
on the user's casts from the ground (b2_punch_user.py's user_casts.json), then checked on the bot's (b2_punch_bot.py's
bot_casts.json, not used to choose). Reads only; prints the tables, writes OUT/rules.json.

    python tools/brain/b2_punch_rules.py

THE CASES: the user's rows whose outcome is known - U13's punch / throw (read off the frames by 2b-1); JJ2's throw (an
  MP step) and its no-MP rows only when not inside a swing (since the last cast-step >= SWING) and the frames confirm a
  punch (CONFIRMED: b2_punch_look.py's strips); every other no-MP row is listed apart (a key swallowed, or no cast with
  no mob near). Geometry at the attack key-down (`key`; `--at rel` = at the release, key + 0.125 s).
A RULE predicts a punch when ANY live mob with |dy| <= D (its feet against ours) satisfies it:
  A   today's old fact: the centre 0..65 px in front (game.punch_px's rule)
  A2  today's measured fact: the centre -11..+87 (game.punch_px 87, game.punch_back_px 11)
  B   the mob's body overlaps ours ([x - 15, x + 15]), either side
  C   the body reaches into [0, X] in front of our x (near edge <= X, far edge >= 0)
  D   the body reaches into [-Bk, X] (a rectangle in front and a little behind)
  E   the centre in [-Bk, X]
  F   the centre >= -Bk and the near edge <= X (a mix: behind by the centre, in front by the edge)
  G   the body reaches into [Y, X] in front of our x (near edge <= X, far edge >= Y; Y printed in the Bk column,
      swept -20..30: a box that starts in front of our x when Y > 0)
  M   meowdb's bare-hands punch box, 27..64 px out: the body reaches into [27, 64]
For C-F every X (and Bk) on a 1-px grid is tried; the best score's RANGE of X (and Bk) is printed: every value in it
scores the same, so no single px of it is meant.
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from b2_punch_user import OUT  # noqa: E402

SWING = 0.80
CONFIRMED = {("20261210_001917_1#0", 933.3156)}       # JJ2's no-MP casts the frames show as a punch (look/*.png)
DS = (20, 40, 60, 1e9)


def cases(at="key"):
    rows = json.loads((OUT / "user_casts.json").read_text(encoding="utf-8"))
    keep, apart = [], []
    for r in rows:
        o = r["outcome"]
        if o == "nomp":
            o = "punch" if (r["cap"], r["t"]) in CONFIRMED else None
        if o in ("punch", "throw"):
            keep.append(dict(r, y=o == "punch", ms=r[at]))
        else:
            apart.append(r)
    return keep, apart


def bot_cases(at="key"):
    """The bot's casts from the ground; a no-MP cast with no mob within 130 px and 60 px of height at the key is set
    apart (no cast with nothing to punch: step 2a's 395-397 s, the run-analyst's "out of stars")."""
    rows = json.loads((OUT / "bot_casts.json").read_text(encoding="utf-8"))
    keep = []
    for r in rows:
        if r["outcome"] == "nomp" and not any(abs(m["cx"]) <= 130 and abs(m["dy"]) <= 60 for m in r["key"]):
            continue
        keep.append(dict(r, y=r["outcome"] == "nomp", ms=r[at]))
    return keep


def rule(name, X=None, Bk=None):
    if name == "A":
        return lambda m: 0 <= m["cx"] <= 65
    if name == "A2":
        return lambda m: -11 <= m["cx"] <= 87
    if name == "A3":
        return lambda m: -26 <= m["cx"] <= 102
    if name == "B":
        return lambda m: m["overlap"] > 0
    if name == "C":
        return lambda m: m["near"] <= X and m["far"] >= 0
    if name == "D":
        return lambda m: m["near"] <= X and m["far"] >= -Bk
    if name == "E":
        return lambda m: -Bk <= m["cx"] <= X
    if name == "F":
        return lambda m: m["cx"] >= -Bk and m["near"] <= X
    if name == "G":
        return lambda m: m["near"] <= X and m["far"] >= Bk
    if name == "M":
        return lambda m: m["near"] <= 64 and m["far"] >= 27
    raise ValueError(name)


def predict(r, fn, D):
    return any(abs(m["dy"]) <= D and fn(m) for m in r["ms"])


def score(cs, fn, D):
    c = Counter()
    wrong = []
    for r in cs:
        p = predict(r, fn, D)
        c[(p, r["y"])] += 1
        if p != r["y"]:
            wrong.append(r)
    return c, wrong


def fmt_case(r):
    ms = [m for m in r["ms"] if abs(m["dy"]) <= 80][:2]
    s = "; ".join(f"{m['kind']} cx {m['cx']:+.0f} edges {m['near']:+.0f}..{m['far']:+.0f} ov {m['overlap']:.0f} "
                  f"dy {m['dy']:+.0f}" for m in ms) or "no mob within 80 px of height"
    who = r.get("run") or r["cap"][:8]
    return f"{who} {r['t']:.2f} {r['kind']} {'PUNCH' if r['y'] else 'throw'}: {s}"


def table(c):
    return (f"punch predicted & happened {c[(True, True)]}, predicted but threw {c[(True, False)]}, "
            f"threw & predicted throw {c[(False, False)]}, punched but predicted throw {c[(False, True)]}")


def sweep(cs, name, D, xs, bs=(None,)):
    res = []
    for Bk in bs:
        for X in xs:
            c, w = score(cs, rule(name, X, Bk), D)
            res.append((len(w), X, Bk))
    best = min(r[0] for r in res)
    hits = [(X, Bk) for e, X, Bk in res if e == best]
    return best, hits


def ranges(vals):
    vals = sorted(set(vals))
    out, s, p = [], vals[0], vals[0]
    for v in vals[1:]:
        if v != p + 1:
            out.append((s, p))
            s = v
        p = v
    out.append((s, p))
    return ", ".join(f"{a}..{b}" if a != b else f"{a}" for a, b in out)


def main(at="key"):
    cs, apart = cases(at)
    near = [r for r in cs if any(abs(m["cx"]) <= 150 and abs(m["dy"]) <= 80 for m in r["ms"])]
    print(f"AT {at}: {len(cs)} casts with a known outcome ({sum(r['y'] for r in cs)} punches); "
          f"{len(near)} of them with a mob within 150 px, |dy| <= 80; {len(apart)} set apart")
    for r in apart:
        print("   apart:", r["cap"][:8], r["t"], r["kind"], r["outcome"], "since", r["since_step"],
              [(m["kind"], m["cx"], m["dy"]) for m in r[at] if abs(m["dy"]) <= 80][:2])
    print("by kind (casts with that kind the nearest mob within 150 px):",
          dict(Counter((min(r["ms"], key=lambda m: abs(m["cx"]))["kind"], "punch" if r["y"] else "throw")
                       for r in near)))
    out = {}
    xs = range(0, 131)
    for D in DS:
        print(f"\n=== |dy| <= {D:g}")
        for nm in ("A", "A2", "B", "M"):
            c, w = score(cs, rule(nm), D)
            print(f" {nm}: {len(w)} wrong - {table(c)}")
            out[f"{nm}_{D:g}"] = len(w)
        for nm, bs in (("C", (None,)), ("D", range(0, 41)), ("E", range(0, 41)), ("F", range(0, 41)),
                       ("G", range(-20, 31))):
            best, hits = sweep(cs, nm, D, xs, bs)
            Xr = ranges([h[0] for h in hits])
            Br = ranges([h[1] for h in hits]) if hits[0][1] is not None else "-"
            print(f" {nm}: best {best} wrong; X in {Xr}; Bk in {Br}")
            out[f"{nm}_{D:g}"] = {"wrong": best, "X": Xr, "Bk": Br}
    # per kind: the casts whose nearest mob (|dy| <= 40) is of that kind; the front end (X) of F and G with the back
    # end held at its all-kinds value, and the back end with X held
    print("\n=== per kind (the nearest mob's kind, |dy| <= 40)")
    for kind in ("Stump", "Dark Stump", "Red Snail", "Snail"):
        sub = [r for r in cs if (lambda ms: ms and min(ms, key=lambda m: abs(m["cx"]))["kind"] == kind)(
            [m for m in r["ms"] if abs(m["dy"]) <= 40 and abs(m["cx"]) <= 150])]
        if not sub:
            continue
        n_p = sum(r["y"] for r in sub)
        line = [f" {kind}: n {len(sub)} ({n_p} punches)"]
        for nm, Bk in (("F", 10), ("G", 12)):
            best, hits = sweep(sub, nm, 40, xs, (Bk,))
            line.append(f"{nm} X in {ranges([h[0] for h in hits])} ({best} wrong)")
            best, hits = sweep(sub, nm, 40, (64,), range(-20, 41))
            line.append(f"{nm} back in {ranges([h[1] for h in hits])} ({best} wrong)")
        print("; ".join(line))
    (OUT / f"rules_{at}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    return cs


def detail(at, picks):
    cs, _ = cases(at)
    bots = bot_cases(at)
    for nm, X, Bk, D in picks:
        fn = rule(nm, X, Bk)
        c, w = score(cs, fn, D)
        print(f"\n--- {nm} X {X} Bk {Bk} |dy| <= {D:g} at {at}: the user's {len(w)} wrong; {table(c)}")
        for r in w:
            print("    ", fmt_case(r))
        cb, wb = score(bots, fn, D)
        print(f"   the bot's casts: {table(cb)}")
        for r in wb:
            print("    ", fmt_case(r), f"(since the last cast {r['since_step']} s)")


PICKS = [("A", None, None, 40), ("A2", None, None, 40), ("A3", None, None, 40), ("B", None, None, 40),
         ("M", None, None, 40), ("C", 63, None, 40), ("E", 92, 10, 40), ("F", 63, 10, 40), ("F", 64, 10, 40),
         ("F", 64, 17, 40), ("F", 64, 10, 1e9), ("G", 64, 12, 40), ("G", 64, 12, 20)]

if __name__ == "__main__":
    at = sys.argv[1] if len(sys.argv) > 1 else "key"
    main(at)
    detail(at, PICKS)
