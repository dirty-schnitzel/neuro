"""Movement plan, wave 2, measurement E2: the tables, one column a capture, from E2/rows_<capture>.json (mv_e2_rows.py first).

    python tools/nav/mv_e2_tables.py REF K1 K2 [--same REF K1]      # -> E2/tables_<names>.json / .txt

--same A B: two captures of one map, link by link (n >= 5 in both): the difference of the medians of the seconds and of the
take-off's x, its SD within a capture, and a permutation test of the difference (2,000 shuffles, the share as large by chance);
beside it the first capture's first half against its second half, the same way (what one day differs from itself by).
FALSE JUMPS are left out of every table, on every capture: a jump up / across / off that took less than the game's own flight
(ideal - 0.03 s): a walk over the end of a slope that overlaps the next floor, with the key of the NEXT hop taken for its own.
"""
import argparse
import collections
import json

import numpy as np

import mv_e2_lib as Z

KINDS = (("rope_up", "rope up, left at the top"), ("rope_up_off", "rope up, left by a jump"), ("rope_down", "rope down, left by a jump"),
         ("drop", "drop"), ("jump_up", "jump up"), ("jump_across", "jump across"), ("jump_off", "jump off"), ("fall", "walk off"))
RES, LINES = {}, []


def say(*a):
    s = " ".join(str(x) for x in a)
    LINES.append(s)
    print(s)


def q3(v, nd=2):
    v = [x for x in v if x is not None and np.isfinite(x)]
    if not v:
        return "n 0"
    p = np.percentile(v, [0, 10, 50, 90, 100])
    return f"{p[1]:.{nd}f} / {p[2]:.{nd}f} / {p[3]:.{nd}f} ({len(v)}; {p[0]:.{nd}f}..{p[4]:.{nd}f})"


def share(v):
    v = list(v)
    return f"{100 * np.mean(v):.0f} % ({int(np.sum(v))} of {len(v)})" if v else "- (0)"


def table(title, rows, names):
    say(f"\n## {title}")
    say("| |", " | ".join(names), "|")
    for nm, f in rows:
        cells = []
        for s in names:
            cells.append(f(D[s]))
        RES.setdefault(title, {})[nm] = dict(zip(names, cells))
        say(f"| {nm} |", " | ".join(cells), "|")


def perm(a, b, n=2000):
    rng = np.random.default_rng(1)
    d = abs(np.median(a) - np.median(b))
    z = np.r_[a, b]
    k = 0
    for _ in range(n):
        rng.shuffle(z)
        k += abs(np.median(z[:len(a)]) - np.median(z[len(a):])) >= d - 1e-9
    return k / n


def same(A, B):
    """the same links on two captures, and A's halves"""
    say(f"\n## The same links, {A} against {B} (n >= 5 in both); then {A}'s two halves")
    ga = lambda rs: [r for r in rs if r["rest"] < 2]  # noqa: E731
    half = D[A]["min"] * 60 / 2
    ma = ga(D[A]["moves"])
    sets = {f"{B} - {A}": (ma, ga(D[B]["moves"])),
            f"{A} 2nd half - 1st": ([r for r in ma if r["t"] < half], [r for r in ma if r["t"] >= half])}
    for sn, (x, y) in sets.items():
        for what, key, val, ok in (
                ("seconds", lambda r: (r["src"], r["dst"], r["group2"]), lambda r: r["secs"], lambda r: True),
                ("rope take-off, px before the rope", lambda r: (r["src"], r["ropes"][0], r["dir"]), lambda r: r["to_rope"],
                 lambda r: bool(r["ropes"]) and r["kind"].startswith("rope:jump") and 0 < r["to_rope"] <= 140),
                ("jump off / across take-off, px before the end", lambda r: (r["src"], r["dst"], r["dir"]), lambda r: r["to_end"],
                 lambda r: r["group"] in ("jump_off", "jump_across") and r["to_end"] < 150),
                ("jump up take-off x", lambda r: (r["src"], r["dst"], r["dir"]), lambda r: r["x0"], lambda r: r["group"] == "jump_up"),
                ("drop x", lambda r: (r["src"], r["dst"]), lambda r: r["x0"], lambda r: r["group"] == "drop")):
            bx, by = collections.defaultdict(list), collections.defaultdict(list)
            for r in x:
                if ok(r):
                    bx[key(r)].append(val(r))
            for r in y:
                if ok(r):
                    by[key(r)].append(val(r))
            ks = [k for k in bx if len(bx[k]) >= 5 and len(by.get(k, [])) >= 5]
            if not ks:
                say(f"{sn}, {what}: no link with 5 in both")
                continue
            nd = 3 if what == "seconds" else 0
            rows = []
            for k in sorted(ks, key=lambda k: -len(by[k])):
                a, b = np.array(bx[k]), np.array(by[k])
                rows.append(dict(link=str(k), n=[len(a), len(b)], med=[float(np.median(a)), float(np.median(b))], diff=float(np.median(b) - np.median(a)),
                                 iqr=[float(np.subtract(*np.percentile(a, [75, 25]))), float(np.subtract(*np.percentile(b, [75, 25])))],
                                 sd=[float(a.std()), float(b.std())], p=perm(a, b)))
            RES.setdefault("same links", {})[f"{sn} {what}"] = rows
            d = np.array([r["diff"] for r in rows])
            sd = np.array([np.sqrt((r["sd"][0] ** 2 + r["sd"][1] ** 2) / 2) for r in rows])
            say(f"\n{sn}, {what}: {len(rows)} links; |difference of the medians| {q3(np.abs(d), nd)}; mean signed {d.mean():+.{nd}f}; SD within "
                f"a capture p50 {np.median(sd):.{nd}f}; |difference| / SD p50 {np.median(np.abs(d) / np.maximum(sd, 1e-6)):.2f}; "
                f"p < 0.05 on {sum(r['p'] < .05 for r in rows)}, < 0.01 on {sum(r['p'] < .01 for r in rows)}")
            if sn.startswith(B):
                for r in rows:
                    say(f"   {r['link']}: n {r['n'][0]} / {r['n'][1]}, median {r['med'][0]:.{nd}f} / {r['med'][1]:.{nd}f}, diff {r['diff']:+.{nd}f}, "
                        f"SD {r['sd'][0]:.{nd}f} / {r['sd'][1]:.{nd}f}, p {r['p']:.3f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="+")
    ap.add_argument("--same", nargs=2)
    ap.add_argument("--join", action="store_true", help="leave out the moves along one ground cut into nodes (rows' `seam`)")
    ap.add_argument("--not-node", type=int, nargs="*", default=[], help="leave out the moves, tries and hops that touch these nodes")
    ap.add_argument("--rows", default="", help="a subfolder of E2 to read the rows from (last_tap)")
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    N = a.names
    for s in set(N) | set(a.same or []):
        parts = [json.loads((Z.OUT / a.rows / f"rows_{x}.json").read_text(encoding="utf-8")) for x in s.split("+")]
        D[s] = parts[0]                                       # "M1+M2": captures of one map pooled
        for p in parts[1:]:
            for k, v in p.items():
                if isinstance(v, (list, int, float)) and k not in ("ropes", "press_to_fall"):
                    D[s][k] = D[s][k] + v
        ok = [r for r in D[s]["moves"] if not (r["group"].startswith("jump") and r["secs"] < (r["ideal"] or .3) - .03)]
        D[s]["false"], D[s]["moves"] = len(D[s]["moves"]) - len(ok), ok
        if a.join:
            D[s]["moves"] = [r for r in ok if not r["seam"]]
        if a.not_node:
            no = set(a.not_node)
            D[s]["moves"] = [r for r in D[s]["moves"] if not {r["src"], r["dst"]} & no]
            D[s]["hops"] = [h for h in D[s]["hops"] if h["node"] not in no]
            D[s]["travel"] = [r for r in D[s]["travel"] if r["node"] not in no]
            D[s]["late"] = [r for r in D[s]["late"] if r["src"] not in no]
            D[s]["attempts"] = [r for r in D[s]["attempts"] if r["src"] not in no and r.get("dst") not in no]
    M = lambda d, k=None, g="group2": [r for r in d["moves"] if r["rest"] < 2 and (k is None or r[g] == k)]  # noqa: E731
    table("Size", [("minutes / play minutes", lambda d: f"{d['min']:.1f} / {d['play']:.1f}"),
                   ("moves floor to floor", lambda d: str(len(d["moves"]))),
                   ("false jumps left out (see the docstring)", lambda d: str(d["false"])), ("hit by a mob inside", lambda d: share(r["hit"] for r in d["moves"])),
                   ("a play minute", lambda d: f"{len(d['moves']) / d['play']:.1f}"),
                   ("facts: a running hop px, plain / Haste", lambda d: f"{d['facts']['walk'] * d['facts']['jump'] / 1000:.1f} / {d['facts']['walk_h'] * d['facts']['jump_h'] / 1000:.1f}")], N)
    table("1. The mix, share of moves", [(n, lambda d, k=k: f"{100 * sum(r['group2'] == k for r in d['moves']) / len(d['moves']):.0f} % ({sum(r['group2'] == k for r in d['moves'])})")
                                         for k, n in KINDS], N)
    table("1. Seconds, commitment to standing: p10 / p50 / p90 (n; min..max)", [(n, lambda d, k=k: q3([r["secs"] for r in M(d, k)])) for k, n in KINDS] +
          [("rope up, left at the top, BY THE FEET", lambda d: q3([r.get("secs_feet") for r in M(d, "rope_up")])), ("rope up, left by a jump, first-wave grouping", lambda d: q3([r["secs"] for r in M(d, "rope_up_off", "group")])),
           ("walk off, 20 px down or more", lambda d: q3([r["secs"] for r in M(d, "fall") if r["dy"] <= -20]))], N)
    table("1. Seconds over the game's own flight", [(n, lambda d, k=k: q3([r["secs"] - r["ideal"] for r in M(d, k) if r["ideal"] is not None])) for k, n in KINDS if k in
                                                   ("drop", "jump_up", "jump_across", "jump_off", "fall")], N)
    allk = lambda d: [r for r in M(d) if r["group2"] in dict(KINDS)]  # noqa: E731
    table("2. Committed at 80 % or more of the walk speed", [("all", lambda d: share(r["vx"] >= .8 for r in allk(d)))] +
          [(n, lambda d, k=k: share(r["vx"] >= .8 for r in M(d, k))) for k, n in KINDS], N)
    table("2. Standing still 0.1 s or more in the last 0.5 s before", [("all", lambda d: share(r["still"] >= .1 for r in allk(d)))] +
          [(n, lambda d, k=k: share(r["still"] >= .1 for r in M(d, k))) for k, n in KINDS], N)
    table("2. The next action within 0.05 s of the landing", [("rope tops, by the feet", lambda d: share(r["after_feet"] <= .05 for r in M(d, "rope_up") if "after_feet" in r)), ("all but rope tops", lambda d: share(r["after"] <= .05 for r in allk(d) if r["group2"] != "rope_up")), ("all", lambda d: share(r["after"] <= .05 for r in allk(d)))] +
          [(n, lambda d, k=k: share(r["after"] <= .05 for r in M(d, k))) for k, n in KINDS], N)
    table("2. Seconds from the landing to the next action", [(n, lambda d, k=k: q3([r["after"] for r in M(d, k)])) for k, n in KINDS], N)
    jr = lambda d: [r for r in d["moves"] if r["group"].startswith("rope_up") and r["kind"].startswith("rope:jump") and 0 < r.get("to_rope", 0) <= 140]  # noqa: E731

    def sds(d, key, val, ok, n=6):
        by = collections.defaultdict(list)
        for r in d["moves"]:
            if ok(r):
                by[key(r)].append(val(r))
        return q3([np.std(v) for v in by.values() if len(v) >= n], 1)
    okr = lambda r: r["group"].startswith("rope_up") and r["kind"].startswith("rope:jump") and 0 < r.get("to_rope", 0) <= 140  # noqa: E731
    offs = lambda r: r["group"] in ("jump_off", "jump_across") and r["to_end"] < 150  # noqa: E731
    table("3. Take-off points", [
        ("a rope from a jump: px before the rope", lambda d: q3([r["to_rope"] for r in jr(d)], 0)),
        ("the same in running hops (92.5 px Haste, 84.5 plain: the first wave's, scaled to the character)", lambda d: q3([r["to_rope"] / (r["hop_px"] * 1.0275) for r in jr(d)])),
        ("SD on one floor, rope and side (n >= 6 each)", lambda d: sds(d, lambda r: (r["src"], r["ropes"][0], r["dir"]), lambda r: r["to_rope"], okr)),
        ("jump off / across: px before the end", lambda d: q3([r["to_end"] for r in d["moves"] if offs(r)], 0)),
        ("the same in running hops", lambda d: q3([r["to_end"] / (r["hop_px"] * 1.0275) for r in d["moves"] if offs(r)])),
        ("SD on one link and side", lambda d: sds(d, lambda r: (r["src"], r["dst"], r["dir"]), lambda r: r["to_end"], offs)),
        ("jump up: SD of x on one link and side", lambda d: sds(d, lambda r: (r["src"], r["dst"], r["dir"]), lambda r: r["x0"], lambda r: r["group"] == "jump_up")),
        ("drop: SD of x on one link", lambda d: sds(d, lambda r: (r["src"], r["dst"]), lambda r: r["x0"], lambda r: r["group"] == "drop")),
        ("walk off: px before the end", lambda d: q3([r["to_end"] for r in d["moves"] if r["group"] == "fall" and not r["hit"]], 0))], N)
    gj = lambda d: [r for r in M(d) if r["kind"].startswith("rope:jump")]  # noqa: E731
    down = lambda d: [r for r in d["moves"] if r["group"] == "rope_down"]  # noqa: E731
    ln = lambda r: r["rope_bottom"] - r["rope_top"]  # noqa: E731
    table("4. A rope", [
        ("up key after the jump key, s", lambda d: q3([r["up_key"] for r in gj(d) if r["up_key"] is not None], 3)),
        ("up already down at the jump key", lambda d: share(r["up_key"] is not None and r["up_key"] < 0 for r in gj(d))),
        ("jump key to the catch, s", lambda d: q3([r["to_grab"] for r in gj(d)])),
        ("caught px over the floor", lambda d: q3([r["grab_rise"] for r in gj(d) if 0 < r["grab_rise"] < 120], 0)),
        ("climb px/s, Haste", lambda d: q3([r["climb_px"] / r["rope_s"] for r in M(d) if r["group"] == "rope_up" and r["haste"] and r["climb_px"] > 60 and r["rope_s"] > .3], 1)),
        ("climb px/s, plain", lambda d: q3([r["climb_px"] / r["rope_s"] for r in M(d) if r["group"] == "rope_up" and not r["haste"] and r["climb_px"] > 60 and r["rope_s"] > .3], 1)),
        ("climb over the facts' climb", lambda d: q3([r["climb_px"] / r["rope_s"] / r["climb_v"] for r in M(d) if r.get("rope_s") and r["climb_px"] > 60 and r["rope_s"] > .3])),
        ("seconds from over the top / off the rope to standing", lambda d: q3([r["leave_s"] for r in M(d, "rope_up")])),
        ("ways down: drops + walk offs + jumps off / ladders down", lambda d: " + ".join(str(sum(r["group"] == k for r in d["moves"])) for k in ("drop", "fall", "jump_off")) + f" / {len(down(d))}"),
        ("a ladder down: taken from (step at the top / caught in the air)", lambda d: f"{sum(r['how'] == 'step_on' for r in down(d))} / {sum(r['how'] != 'step_on' for r in down(d))}"),
        ("a ladder down: left by", lambda d: str(dict(collections.Counter(r["leave_kind"] for r in down(d))))),
        ("a ladder down: left at this share of the rope from its top", lambda d: q3([(r["off_y"] - r["rope_top"]) / ln(r) for r in down(d)])),
        ("a ladder down: px over its foot when left", lambda d: q3([r["rope_bottom"] - r["off_y"] for r in down(d)], 0)),
        ("rope up left by a jump: share of the rope still over us", lambda d: q3([(r["off_y"] - r["rope_top"]) / ln(r) for r in M(d, "rope_up_off")]))], N)
    ms = lambda d: [x for x in d["attempts"] if not x["ok"]]  # noqa: E731

    def cause(x):
        return "short of it" if x["why"] == "short" else "up not down on it" if x["why"] == "no up" else "still rising on it" if x["rising"] else \
            "in a throw's swing" if x["swing"] else x["why"]
    table("5. Mistakes", [
        ("rope tries from the air", lambda d: str(len(d["attempts"]))), ("not caught", lambda d: share(not x["ok"] for x in d["attempts"])),
        ("the first wave's causes", lambda d: str(dict(collections.Counter(x["why"] for x in ms(d)).most_common()))),
        ("causes, `rising` split off", lambda d: str(dict(collections.Counter(cause(x) for x in ms(d)).most_common()))),
        ("not caught though the body crossed the rope (without `short`)", lambda d: f"{sum(x['why'] != 'short' for x in ms(d))} of {sum(x['ok'] or x['why'] != 'short' for x in d['attempts'])} = "
         f"{100 * sum(x['why'] != 'short' for x in ms(d)) / max(1, sum(x['ok'] or x['why'] != 'short' for x in d['attempts'])):.1f} %"),
        ("then the same rope caught within 5 s, s", lambda d: q3([x["then_s"] for x in ms(d)])),
        ("jump key after the floor's end / running jumps in its last 40 px", lambda d: f"{len(d['late'])} / {d['late_run']} = {100 * len(d['late']) / max(1, len(d['late']) + d['late_run']):.0f} %"),
        ("how late, s", lambda d: q3([x["after"] for x in d["late"]], 3)),
        ("down + jump tried / no drop", lambda d: f"{d['drop_tried']} / {len(d['drop_failed'])} = {100 * len(d['drop_failed']) / max(1, d['drop_tried']):.1f} %"),
        ("moves undone within 1.5 s, no throw, no kill", lambda d: f"{len(d['undone'])} of {len(d['moves'])} = {100 * len(d['undone']) / len(d['moves']):.1f} %"),
        ("mistakes a play minute (ropes + late jumps + drops)", lambda d: f"{(len(ms(d)) + len(d['late']) + len(d['drop_failed'])) / d['play']:.2f}")], N)
    cs = lambda k: (lambda d: share(r["cast"] > 0 for r in d["moves"] if r["group"] in k and not r.get("mp_out")))  # noqa: E731
    cp = lambda k: (lambda d: share(r["casts"] > 0 for r in d["moves"] if r["group"] in k and not r.get("mp_out")))  # noqa: E731
    table("6. Casts in moves (an MP fall whose key is between the commitment and the landing)", [
        ("jumps off", cs(("jump_off",))), ("jumps up and across", cs(("jump_up", "jump_across"))), ("jumps up", cs(("jump_up",))), ("jumps across", cs(("jump_across",))),
        ("drops", cs(("drop",))), ("walk offs", cs(("fall",))), ("rope leaps (every leap off a rope with a direction)", lambda d: share(x["cast"] > 0 for x in d["leaps"] if not x.get("mp_out"))),
        ("moves with a rope climbed and left by a jump, the first wave's \"rope leaps\"", cp(("rope_up_off",))), ("jumps off, the first wave's test (a matched press)", cp(("jump_off",))), ("jumps up and across, the same", cp(("jump_up", "jump_across"))), ("drops, the same", cp(("drop",))),
        ("moves with a rope left by a jump, the same", lambda d: share(r["casts"] > 0 for r in d["moves"] if r["group"] in ("rope_up_off", "rope_down") and r["leave_kind"] == "leap")),
        ("casts keyed on a hanging frame", lambda d: str(sum(h["what"] == "cast" for h in d["hang"]))),
        ("of them more than 0.17 s before the rope's end", lambda d: str(sum(h["what"] == "cast" and h["before"] > .17 for h in d["hang"]))),
        ("attack presses on a hanging frame / over 0.17 s before the end", lambda d: f"{sum(h['what'] == 'press' for h in d['hang'])} / {sum(h['what'] == 'press' and h['before'] > .17 for h in d['hang'])}"),
        ("share of all casts that fall inside a move", lambda d: f"{100 * sum(r['cast'] for r in d['moves']) / d['falls']:.0f} %")], N)
    trv = lambda d, c: [r for r in d["travel"] if (r["clear"] if c else not r["clear"])]  # noqa: E731
    table("7. Hops on the same floor", [
        ("hops / a play minute", lambda d: f"{len(d['hops'])} / {len(d['hops']) / d['play']:.1f}"),
        ("with a throw (press, the first wave's test)", lambda d: share(h["press"] for h in d["hops"])), ("with a cast (MP fall)", lambda d: share(h["cast"] for h in d["hops"] if not h.get("mp_out"))),
        ("px travelled", lambda d: q3([h["dx"] for h in d["hops"]], 0)), ("over half a running hop", lambda d: share(h["dx"] > .5 * d["facts"]["walk"] * d["facts"]["jump"] / 1000 for h in d["hops"])),
        ("bare hops, no press", lambda d: f"{sum(not h['press'] for h in d['hops'])}; a mob in reach {sum(not h['press'] and h['near'] for h in d['hops'])}, none {sum(not h['press'] and not h['near'] for h in d['hops'])}"),
        ("moving over 40 px, of all", lambda d: share(h["dx"] > 40 for h in d["hops"])),
        ("travel stretches (150 px+, no cast), no mob in reach", lambda d: f"{len(trv(d, 1))}, {sum(r['s'] for r in trv(d, 1)):.0f} s"),
        ("bare hops in them / one per s", lambda d: f"{sum(r['hops'] for r in trv(d, 1))} / {sum(r['s'] for r in trv(d, 1)) / max(1, sum(r['hops'] for r in trv(d, 1))):.0f}"),
        ("travel stretches with a mob in reach", lambda d: f"{len(trv(d, 0))}, {sum(r['s'] for r in trv(d, 0)):.0f} s"),
        ("bare hops in them / one per s", lambda d: f"{sum(r['hops'] for r in trv(d, 0))} / {sum(r['s'] for r in trv(d, 0)) / max(1, sum(r['hops'] for r in trv(d, 0))):.0f}")], N)
    if a.same:
        same(*a.same)
        A, B = a.same
        say(f"\n## Mistakes on the ropes both used (floor + rope tried 5 times or more in both), {A} / {B}")
        ta = collections.defaultdict(lambda: [0, 0, 0, 0])
        for j, s in enumerate((A, B)):
            for x in D[s]["attempts"]:
                ta[(x["src"], x["rope"])][2 * j] += 1
                ta[(x["src"], x["rope"])][2 * j + 1] += not x["ok"]
        w = {k: v for k, v in ta.items() if v[0] >= 5 and v[2] >= 5}
        t = np.sum(list(w.values()), axis=0)
        say(f"{len(w)} pairs: tries {t[0]} / {t[2]}, missed {t[1]} ({100 * t[1] / t[0]:.1f} %) / {t[3]} ({100 * t[3] / t[2]:.1f} %)")
        exp = sum(v[2] * v[1] / v[0] for v in w.values())
        say(f"   {B}'s misses expected from {A}'s rate rope by rope: {exp:.1f}")
        for k, v in sorted(w.items(), key=lambda z: -z[1][3]):
            say(f"   floor {k[0]} rope {k[1]}: {v[1]} of {v[0]} / {v[3]} of {v[2]}")
        RES["ropes both"] = {str(k): v for k, v in w.items()}
        la, lb = (collections.Counter((x["src"]) for x in D[s]["late"]) for s in (A, B))
        say(f"   late jump keys by floor: {A} {dict(la)} / {B} {dict(lb)}")
        fa = collections.Counter((r["src"], r["dst"], r["group2"]) for r in D[A]["moves"])
        fb = collections.Counter((r["src"], r["dst"], r["group2"]) for r in D[B]["moves"])
        both = set(fa) & set(fb)
        say(f"   links used: {A} {len(fa)}, {B} {len(fb)}, both {len(both)}; the share of {B}'s moves on links {A} used too {sum(fb[k] for k in both) / sum(fb.values()):.2f}; "
            f"the links' shares correlate {np.corrcoef([fa[k] / sum(fa.values()) for k in set(fa) | set(fb)], [fb[k] / sum(fb.values()) for k in set(fa) | set(fb)])[0, 1]:.2f}")
    nm = "_".join(N).replace("+", "") + a.tag
    (Z.OUT / f"tables_{nm}.json").write_text(json.dumps(RES, indent=1, default=lambda v: v.item()), encoding="utf-8")
    (Z.OUT / f"tables_{nm}.txt").write_text("\n".join(LINES), encoding="utf-8")


D = {}
if __name__ == "__main__":
    main()
