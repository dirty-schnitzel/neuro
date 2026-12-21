"""2b-2 offline, item `dying`: casts and steps away decided at a mob that a star already in flight is about to kill
(PLAN-utility 2b-2's list, "stars launched after the mob died"; PLAN-damage D-4's reading). Read only.

    C:\\Users\\Yoav\\dev\\neuro\\.venv\\Scripts\\python.exe tools\\brain\\b2_dying_case.py
-> F:\\dev\\maple-corpus\\work\\utility-plan\\step2b2\\offline\\dying\\case.txt, case.json

THE RECORDS: runs\\v2\\damage_d4 and damage_d6 - each run's analyst\\ticks.pkl (timings.track: us, mobs [id, kind, x, y,
half, state, seen]; obs cam; facts.meters [x0, y0, fill, n, cand]), casts.json (t = the attack key-down, act_t = the
decision, kind, the LOGGED target) and dN_steps.json (the steps away: t = the decision, mob, mob_died).
THE BRAIN'S HIT LINE of a cast (combat.py `_track`, as built): key-down + 0.566 x swing 0.75 + 0.00136 x |dx| +
`us.takeoff_lag_s` (the base fact 0.045: the run's own lag is not in the record) + one tick (1/30) - from then on the
brain no longer counts that star against its mob, unless its meter fell first ("landed").
THE SEEN EFFECT of a cast at its logged target (what the brain can see in the mob record): the first of
  meter  - a meter over the target (matched by place: its box's middle within 6 px of the mob's screen x, its top 75-90
           px over the feet; calibrated on both runs: -2..+2 / 81..84 px) read with a fill lower than the last one read
           before, or the first one read at all (the brain's `landed`: the record's hp only changes when a meter teaches it)
  die    - the first tick of the target's state "dying"
  gone   - the target's record ends (no dying seen)
  after key-down + 0.2 s and up to key-down + 1.6 s; per mob, the casts in their order take the effects in theirs
  (the oldest star first, as `_track`), each effect taken once. lag = effect - hit line.
THE SURPLUS casts: dying2.py's classes on the LOGGED target ("dying at key", "killed in flight"; analyst\\obs\\
dying2.py of D-4's reading, imported, unchanged) and its WASTED (no other live mob in the box in front at the key-down
that outlives the star). THEIR CAUSE: K = the earlier cast at that mob whose effect is its death (the killer).
  (iii) held / committed - the surplus cast is a held re-cast, or it was decided before K's key-down (a chord or a
        Play already handed over when K was thrown)
  (i)   the window       - decided at or after K's hit line and before the die pose was seen: no star counted
  (ii)  casts left       - decided while K was still counted: the brain expected the mob to need a cast after K
  (iv)  other            - no killer of ours found (not seen dying from a star of ours, another player's, a miss read)
THE STEPS AWAY: the same for the step's mob m at its decision: a star of ours at m in flight (key-down before the step,
effect after it) - counted (step < its hit line) or in the window (hit line <= step < its effect) - and whether m died.
THE OPPOSITE ERROR: casts whose target showed no effect at all (a miss, a meter not read) - a star counted longer is
counted longer on those; and the stars that did not kill (meter) whose effect came after the hit line.
"""
import bisect
import importlib.util
import json
import pickle
import statistics as stt
from collections import Counter, defaultdict
from pathlib import Path

V2 = Path("C:/Users/Yoav/dev/neuro/runs/v2")
OUT = Path("F:/dev/maple-corpus/work/utility-plan/step2b2/offline/dying")
SW, HIT, PX, LAG, TICK = 0.75, 0.566, 0.00136, 0.045, 1.0 / 30
DIE_A, DIE_B = 0.717, 0.00140
KN = {2: "Snail", 3: "Blue Snail", 5: "Red Snail", 6: "Stump", 11: "Dark Stump"}

spec = importlib.util.spec_from_file_location("dying2", V2 / "damage_d4" / "analyst" / "obs" / "dying2.py")
dying2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dying2)


def q(v):
    v = sorted(x for x in v if x is not None)
    if not v:
        return "n 0"
    p = lambda f: v[min(len(v) - 1, int(round(f * (len(v) - 1))))]     # noqa: E731
    return (f"n {len(v)} min {v[0]:+.3f} p10 {p(.1):+.3f} median {p(.5):+.3f} p90 {p(.9):+.3f} p95 {p(.95):+.3f} "
            f"max {v[-1]:+.3f}")


def meter_reads(T) -> dict:
    """{mob id: [(t, fill)]} - the meters read over a tracked mob, matched by place (one mob alone)."""
    reads = defaultdict(list)
    for t in T:
        tr = t["track"] or {}
        if not t["meters"] or not t["cam"]:
            continue
        cx, cy = t["cam"]
        for x0, y0, fill, _, _ in t["meters"]:
            if fill is None:
                continue
            hit = [m for m in tr.get("mobs") or [] if abs(x0 + 26 - (m[2] - cx)) <= 6 and 75 <= (m[3] - cy) - y0 <= 90]
            if len(hit) == 1:
                reads[hit[0][0]].append((t["t"], float(fill)))
    return reads


def run(name, say):
    a = V2 / name / "analyst"
    T = pickle.load(open(a / "ticks.pkl", "rb"))["ticks"]
    TT = [t["t"] for t in T]
    at = lambda t: max(0, bisect.bisect_right(TT, t) - 1)       # noqa: E731
    casts = sorted(json.loads((a / "casts.json").read_text(encoding="utf-8")), key=lambda c: c["t"])
    steps = json.loads((a / (("d4" if name.endswith("4") else "d6") + "_steps.json")).read_text(encoding="utf-8"))
    # ---- per mob: meter reads, the dying onset, the last record
    reads, onset, last = meter_reads(T), {}, {}
    for t in T:
        for m in (t["track"] or {}).get("mobs") or []:
            last[m[0]] = t["t"]
            if m[5] == "dying" and m[0] not in onset:
                onset[m[0]] = t["t"]
    events = {}                                 # mob -> [(t, what)] the effects the record shows
    for mid in set(reads) | set(onset) | set(last):
        ev, was = [], None
        for t, f in reads.get(mid, []):
            if was is None or f < was - 0.005:
                ev.append((t, "meter"))
            was = f
        if mid in onset:
            ev.append((onset[mid], "die"))
        elif mid in last and last[mid] < TT[-1] - 1.0:
            ev.append((last[mid] + 0.034, "gone"))
        events[mid] = sorted(ev)

    # ---- each cast: its hit line and its effect
    rows, used = [], defaultdict(set)
    for c in casts:
        mid, tc = c.get("target"), c["t"]
        r = dict(t=round(tc, 3), act=round(c["act_t"], 3), kind=c["kind"], target=mid)
        rows.append(r)
        if mid is None:
            continue
        i = at(tc)
        us = (T[i]["track"] or {}).get("us")
        m = next((m for m in (T[i]["track"] or {}).get("mobs") or [] if m[0] == mid), None)
        if not us or m is None:
            continue
        dx = abs(m[2] - us[0])
        r.update(dx=round(dx, 1), mob_kind=KN.get(m[1], m[1]), kind_i=m[1], state_key=m[5],
                 H=round(tc + HIT * SW + PX * dx + LAG + TICK, 3), D=round(tc + DIE_A * SW + DIE_B * dx + LAG, 3))
        for k, (te, what) in enumerate(events.get(mid, [])):
            if k in used[mid] or not (tc + 0.2 < te <= tc + 1.6):
                continue
            used[mid].add(k)
            r.update(E=round(te, 3), eff=what, lag=round(te - r["H"], 3))
            break
    # ---- the surplus casts, dying2's classes
    s = dying2.bot(name)
    d2rows, _ = dying2.analyse(s)
    cls = {round(x["t"], 3): x.get("L") for x in d2rows}
    for r in rows:
        e = cls.get(r["t"]) or {}
        r["cls"], r["wasted"] = e.get("cls"), e.get("cls") in ("dying at key", "killed in flight") and not e.get("other_front_key")
    bym = defaultdict(list)
    for r in rows:
        if r["target"] is not None:
            bym[r["target"]].append(r)

    def killer(mid, before):
        return next((p for p in reversed(bym[mid]) if p["t"] < before and p.get("eff") == "die"), None)

    for r in rows:
        if r["cls"] not in ("dying at key", "killed in flight"):
            continue
        k = killer(r["target"], r["t"])
        r["killer"] = None if k is None else k["t"]
        on = onset.get(r["target"])
        if k is None:
            r["cause"] = "(iv) other"
        elif r["kind"] == "held" or r["act"] < k["t"]:
            r["cause"] = "(iii) held / committed"
        elif r["act"] >= k["H"]:
            r["cause"] = "(i) the window"
        else:
            r["cause"] = "(ii) casts left"
        r["act_minus_H"] = None if k is None else round(r["act"] - k["H"], 3)
        r["onset_minus_act"] = None if on is None else round(on - r["act"], 3)

    # ---- the steps away
    srows = []
    for st in steps:
        mid, td = st["mob"], st["t"]
        fl = [p for p in bym.get(mid, []) if p["t"] < td and p.get("E") is not None and p["E"] > td]
        on = onset.get(mid)
        died = on is not None and td < on <= td + 1.5
        k = next((p for p in fl if p.get("eff") == "die"), None)
        if k is not None:
            why = "(i) the window" if td >= k["H"] else "(ii) counted, expected to survive it"
        elif died:
            why = "(iv) died, no star of ours seen to kill it"
        else:
            why = "survived"
        srows.append(dict(t=td, mob=mid, kind=st.get("mob_kind"), walked=st.get("walked"), died=died,
                          onset_minus_t=None if on is None else round(on - td, 3), in_flight=len(fl),
                          counted=sum(1 for p in fl if td < p["H"]), killer_H_minus_t=None if k is None else round(k["H"] - td, 3),
                          why=why))

    # ---- the report
    n = len(rows)
    withe = [r for r in rows if r.get("H") is not None]
    say(f"===== {name}: casts {n}, with a logged target placed at the key-down {len(withe)}")
    say(f"  effects: {dict(Counter(r.get('eff', 'none') for r in withe))}")
    for what in ("die", "meter", "gone"):
        say(f"  hit line -> seen {what:5}: {q([r['lag'] for r in withe if r.get('eff') == what])}")
    say(f"  die pose seen - the die line (Events.flight die): {q([r['E'] - r['D'] for r in withe if r.get('eff') == 'die'])}")
    for lo, hi in ((0, 100), (100, 200), (200, 400)):
        say(f"    die, dx {lo}-{hi}: {q([r['lag'] for r in withe if r.get('eff') == 'die' and lo <= r['dx'] < hi])}")
    for kd in sorted({r["kind"] for r in withe}):
        say(f"    die, {kd:9}: {q([r['lag'] for r in withe if r.get('eff') == 'die' and r['kind'] == kd])}")
    for kd in ("Stump", "Dark Stump"):
        say(f"    die, {kd:10}: {q([r['lag'] for r in withe if r.get('eff') == 'die' and r.get('mob_kind') == kd])}")
    noeff = [r for r in withe if r.get("eff") is None]
    say(f"  no effect seen (a miss, a meter not read, the star took another mob): {len(noeff)} of {len(withe)}; their "
        f"targets' state at the key {dict(Counter(r['state_key'] for r in noeff))}")
    sur = [r for r in rows if r["cls"] in ("dying at key", "killed in flight")]
    say(f"  SURPLUS (dying2, logged target) {len(sur)} of {n} = {len(sur) / n:.3f}; WASTED {sum(r['wasted'] for r in sur)} "
        f"of {n} = {sum(r['wasted'] for r in sur) / n:.3f}")
    say(f"    by cause: {dict(Counter(r['cause'] for r in sur))}; wasted by cause "
        f"{dict(Counter(r['cause'] for r in sur if r['wasted']))}")
    say(f"    (i) decision - the killer's hit line: {q([r['act_minus_H'] for r in sur if r['cause'] == '(i) the window'])}")
    say(f"    (i) the die pose seen - the decision: {q([r['onset_minus_act'] for r in sur if r['cause'] == '(i) the window'])}")
    say(f"    (ii) decision - the killer's hit line: {q([r['act_minus_H'] for r in sur if r['cause'] == '(ii) casts left'])}")
    for r in sur:
        say(f"      {r['t']:8.2f} {r['kind']:9} mob {r['target']} {r.get('mob_kind')} {r['cls']:16} decided {r['act']} killer "
            f"{r.get('killer')} act-H {r.get('act_minus_H')} onset-act {r.get('onset_minus_act')} wasted {r['wasted']} -> "
            f"{r['cause']}")
    say(f"  STEPS AWAY {len(srows)}: {dict(Counter(x['why'] for x in srows))}; died within 1.5 s {sum(x['died'] for x in srows)}")
    for x in srows:
        if x["died"] or x["in_flight"]:
            say(f"      {x['t']:8.2f} mob {x['mob']} {x['kind']} walked {x['walked']} in flight {x['in_flight']} counted "
                f"{x['counted']} killer H - t {x['killer_H_minus_t']} onset - t {x['onset_minus_t']} -> {x['why']}")
    nk = [r for r in withe if r.get("eff") == "meter"]
    say(f"  OPPOSITE: stars that did not kill, meter seen after the hit line: {sum(1 for r in nk if r['lag'] > 0)} of {len(nk)}")
    kills = []                                  # (the die pose seen, the kind, our casts at it up to the killer)
    for mid, rr in bym.items():
        k = next((p for p in rr if p.get("eff") == "die"), None)
        if k is not None:
            kills.append((k["E"], k["kind_i"], sum(1 for p in rr if p["t"] <= k["t"])))
    return dict(rows=rows, steps=srows, kills=sorted(kills))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    lines = []
    say = lambda x: (lines.append(x), print(x, flush=True))     # noqa: E731
    res = {name: run(name, say) for name in ("damage_d4", "damage_d6")}
    allr = [r for v in res.values() for r in v["rows"] if r.get("H") is not None]
    say("===== both runs")
    for what in ("die", "meter"):
        say(f"  hit line -> seen {what:5}: {q([r['lag'] for r in allr if r.get('eff') == what])}")
    say(f"  hit line -> seen, any: {q([r['lag'] for r in allr if r.get('eff') in ('die', 'meter')])}")
    json.dump(res, open(OUT / "case.json", "w", encoding="utf-8"), indent=1, default=str)
    (OUT / "case.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
