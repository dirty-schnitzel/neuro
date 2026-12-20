"""PLAN card-hunt (planning measurement): HOW WRONG THE BRAIN'S FORECAST OF OUR PLACE AT THE CAST IS when the state it
holds is the card's - a frame ~L older than on the host. Reads only (kept replays / caches); no GPU, no game.

    python tools/card_hunt/forecast_age.py   -> F:/dev/maple-corpus/work/card-hunt-plan/forecast/forecast_age.json, .txt

THE DATA
  card  20261219_002407_card (record --card, the user's play through `neuro forward`, Neuralz, Henesys Hunting Ground
        II): looks at 30 a second = m4_lag_looks.py's table (F:/.../utility-plan/m4-amend/lag/looks_rec1.pkl: per look
        the ARRIVAL t on the keys' clock, our x / y / place by track/us.Us on the graph with the recording's own keys),
        the keys.jsonl's written times. L = 0.0633 s (tests/test_motor_card.py L_REC). State time = arrival - L.
        The take-off lag on the moved clock = the host's 0.038 s (MotorCheck.host_takeoff_lag_s: L is DEFINED so).
  host  20261210_001917_1#0 (JenkinsJob2, Perion Street Corner, 60 fps): the amend cache (capload / star_lib), every
        SECOND frame = 30 looks a second; state time = decision time = the frame's T. Lag = JJ2_pairs.json's 0.030 s.

PER ATTACK KEY-DOWN (the profile's attack role; the first down of a press - a held key's re-casts are not counted):
  decision look d = the last look whose DECISION time is before the key's written time (card: its arrival; host: T).
  moment tm (state clock) = key + at_key, at_key = lag - one frame period of the picture the lag was measured on
        (Situation's OurFacts.at_key: card 0.038 - 1/30, host 0.030 - 1/60).
  SEEN at tm = our x / y linearly between the two looks around tm (both seen, gap <= 0.1 s; else dropped, counted).
  FORECAST (Situation.of's kinematics, situation.py:610-646, from look d's state):
      x: air -> x + vx * min(h, air_left) (air_left from the last jump key-down sent by the state time + lag + air_s;
         no jump key known: h); ground with a walk key down AT THE STATE TIME (the keys the Motor hands the
         Situation are those up to t) -> x + vx * h (the moving jump-shot's x_off model: walk on at the speed); ground,
         no walk key -> x.  vx = least squares of our x over the looks of the last 0.2 s (track/us.py VEL_S).
      y: a jump-shot (a jump key-down before the attack key, its flight not over) -> the floor left - rise(attack key -
         jump key) (OurFacts.rise at the chord's offset: "the lags cancel"); otherwise -> y of look d.
      horizons: h_fresh = (key - decision time) + at_key  (the frame taken as fresh: what the Situation's `ahead`
                counts once the body is free); h_aged = (key - state time) + at_key (the frame's age counted). Host:
                equal. Card: h_aged = h_fresh + L.
  Error = forecast - seen (px; x: + = forecast further right; y: + = forecast lower).
  Activity at the key: air (look d in the air) / walk (on the ground, a walk key held at the key) / stand.

MOBS IN L (card only): the shadow tracker's mobs (kept replay rows' `shadow`) live and seen on two consecutive looks
  (<= 0.05 s apart): |dx| / dt x L, px per L, by kind; and the share of mob-looks that move at all (> 5 px/s).
"""
import bisect
import json
import pickle
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "brain"))
from neuro import profile as P  # noqa: E402
from neuro.track.facts import GRAVITY, JUMP_PX_S  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\card-hunt-plan\forecast")
LOOKS = Path(r"F:\dev\maple-corpus\work\utility-plan\m4-amend\lag\looks_rec1.pkl")
REC = Path(r"F:\dev\maple-corpus\card\20261219_002407_card")
KEPT = Path(r"F:\dev\maple-corpus\work\card-perception\replay\step4\20261219_002407_card")
PROF = ROOT / "profiles" / "recorded" / "Neuralz-2026-12-19.toml"
L_REC = 0.0633
HOST_LAG = 0.038
HOST_CAP = "20261210_001917_1#0"
VEL_S = 0.2
WALK = ("left", "right")


def jsonl(p):
    return [json.loads(s) for s in p.read_text(encoding="utf-8").splitlines() if s.strip()]


def presses(keys):
    out, down = defaultdict(list), {}
    for e in sorted(keys, key=lambda e: e["t"]):
        k = e["key"]
        if e["down"]:
            if k not in down:
                down[k] = e["t"]
        elif k in down:
            out[k].append((down.pop(k), e["t"]))
    for k, t0 in down.items():
        out[k].append((t0, None))
    return {k: sorted(v) for k, v in out.items()}


def held(pr, k, t):
    return any(a <= t and (b is None or b >= t) for a, b in pr.get(k, ()))


def pct(a):
    a = np.asarray(a, float)
    if not len(a):
        return {"n": 0}
    q = np.percentile(a, [10, 50, 90])
    return {"n": int(len(a)), "median": round(float(q[1]), 1), "p10": round(float(q[0]), 1),
            "p90": round(float(q[2]), 1), "min": round(float(a.min()), 1), "max": round(float(a.max()), 1),
            "mae": round(float(np.median(np.abs(a))), 1)}


def analyse(ts, td, x, y, place, seen, pr, attack, jump, lag, frame, v0):
    """ts state times, td decision times, arrays a look. -> (cases, dropped)."""
    at_key = max(0.0, lag - frame)
    air_s = 2 * v0 / GRAVITY
    rise = lambda tau: max(0.0, v0 * tau - GRAVITY * tau * tau / 2) if 0 < tau < air_s else 0.0  # noqa: E731
    jd = [a for a, _ in pr.get(jump, ())]
    cases, drop = [], Counter()
    for tk, _ in pr.get(attack, ()):
        d = bisect.bisect_left(td, tk) - 1
        if d < 1 or not seen[d] or place[d] not in ("stand", "air"):
            drop["decision look unseen / on a rope / none"] += 1
            continue
        tm = tk + at_key
        k = bisect.bisect_right(ts, tm)
        if k <= 0 or k >= len(ts) or not (seen[k - 1] and seen[k]) or ts[k] - ts[k - 1] > 0.1:
            drop["us not seen around the cast's moment"] += 1
            continue
        w = (tm - ts[k - 1]) / (ts[k] - ts[k - 1])
        sx, sy = x[k - 1] + w * (x[k] - x[k - 1]), y[k - 1] + w * (y[k] - y[k - 1])
        # vx: least squares over the last VEL_S of sightings up to look d
        j = d
        while j > 0 and ts[d] - ts[j - 1] <= VEL_S:
            j -= 1
        idx = [q for q in range(j, d + 1) if seen[q]]
        vx = float(np.polyfit([ts[q] for q in idx], [x[q] for q in idx], 1)[0]) if len(idx) >= 3 else 0.0
        # the keys the Situation holds: up to the state time
        walk_state = next((s for s in WALK if held(pr, s, ts[d])), None)
        walk_key = next((s for s in WALK if held(pr, s, tk)), None)
        jb = [t for t in jd if t <= ts[d]]
        air_left = (jb[-1] + lag + air_s - ts[d]) if jb and place[d] == "air" else None
        # a jump-shot: a jump key-down before the attack key with its flight not over at the key
        jk = [t for t in jd if t < tk]
        js = bool(jk) and tk - jk[-1] < lag + air_s
        act = "air" if place[d] == "air" else ("walk" if walk_key else "stand")
        row = {"tk": round(tk, 3), "act": act, "jump_shot": js, "dec_age": round(tk - td[d], 4),
               "state_age": round(tk - ts[d], 4), "vx": round(vx, 1), "seen": [round(sx, 1), round(sy, 1)],
               "walk_state": walk_state, "walk_key": walk_key}
        for name, h in (("fresh", tk - td[d] + at_key), ("aged", tk - ts[d] + at_key)):
            if place[d] == "air":
                fx = x[d] + vx * (min(h, max(0.0, air_left)) if air_left is not None else h)
            elif walk_state:
                fx = x[d] + vx * h
            else:
                fx = x[d]
            row["ex_" + name] = round(fx - sx, 1)
        if js:
            # the floor left: our y at the last standing look before the jump key-down's take-off
            q = bisect.bisect_right(ts, jk[-1] + lag) - 1
            while q > 0 and place[q] != "stand":
                q -= 1
            fy = y[q] - rise(tk - jk[-1])
        else:
            fy = y[d]
        row["ey"] = round(fy - sy, 1)
        row["offset"] = round(tk - jk[-1], 3) if js else None
        cases.append(row)
    return cases, drop


def card():
    looks = pickle.loads(LOOKS.read_bytes())["looks"]
    td = [r["t"] for r in looks]
    ts = [t - L_REC for t in td]
    x = [r["x"] if r["seen"] else np.nan for r in looks]
    y = [r["y"] if r["seen"] else np.nan for r in looks]
    pl = [r["place"] for r in looks]
    sn = [bool(r["seen"]) for r in looks]
    prof = P.load(PROF)
    roles = prof.roles()
    pr = presses(jsonl(REC / "keys.jsonl"))
    v0 = JUMP_PX_S * prof.jump
    return analyse(ts, td, x, y, pl, sn, pr, roles["attack"], roles["jump"], HOST_LAG, 1 / 30, v0), roles, v0


def host():
    import star_lib as S
    cp = S.cap_cached(HOST_CAP)
    lag = json.loads((S.M1B / "JJ2_pairs.json").read_text(encoding="utf-8"))["lag"]
    names = {cp.STAND: "stand", cp.AIR: "air", cp.ROPE: "rope"}
    ii = range(0, cp.n, 2)
    T = [float(cp.T[i]) for i in ii]
    x = [float(cp.me[i, 0]) for i in ii]
    y = [float(cp.me[i, 1]) for i in ii]
    pl = [names.get(int(cp.place[i])) for i in ii]
    sn = [not (np.isnan(a) or np.isnan(b)) for a, b in zip(x, y)]
    prof = cp.profile
    roles = prof.roles()
    pr = {k: [(a, b) for a, b in v] for k, v in cp.pr.items()}
    v0 = JUMP_PX_S * prof.jump
    return analyse(T, T, x, y, pl, sn, pr, roles["attack"], roles["jump"], lag, 1 / 60, v0), roles, v0, lag


def mobs():
    """px moved in L by the shadow tracker's live, seen mobs between consecutive looks, by kind."""
    rows = []
    for p in sorted(KEPT.glob("rows_*.pkl")):
        for r in pickle.loads(p.read_bytes()):
            rows.append((r["t"], {m["id"]: m for m in (r.get("shadow") or [])}))
    names = {}
    by = defaultdict(list)
    for (t0, a), (t1, b) in zip(rows, rows[1:]):
        dt = t1 - t0
        if not 0 < dt <= 0.05:
            continue
        for i, m in a.items():
            n = b.get(i)
            if n is None or m["state"] != "live" or n["state"] != "live" or m.get("unseen") or n.get("unseen"):
                continue
            k = int(m["mob"])
            by[k].append(abs(n["x"] - m["x"]) / dt * L_REC)
    for k in by:
        mj = ROOT / "assets" / "mcw" / "mobs" / str(k) / "mob.json"
        names[k] = json.loads(mj.read_text(encoding="utf-8")).get("name", str(k)) if mj.exists() else str(k)
    out = {}
    allv = []
    for k, v in sorted(by.items()):
        allv += v
        r = pct(v)
        r["moving_share"] = round(float(np.mean(np.asarray(v) > 5 * L_REC)), 3)
        r["p99"] = round(float(np.percentile(v, 99)), 1)
        out[f"{k} {names[k]}"] = r
    r = pct(allv)
    r["moving_share"] = round(float(np.mean(np.asarray(allv) > 5 * L_REC)), 3)
    r["p99"] = round(float(np.percentile(allv, 99)), 1)
    out["all"] = r
    return out


def tables(cases):
    out = {}
    groups = [("all", cases)] + [(a, [c for c in cases if c["act"] == a]) for a in ("stand", "walk", "air")] + \
             [("jump-shots", [c for c in cases if c["jump_shot"]]), ("ground shots", [c for c in cases if not c["jump_shot"]])]
    for name, cs in groups:
        out[name] = {"n": len(cs), "x_fresh": pct([c["ex_fresh"] for c in cs]), "x_aged": pct([c["ex_aged"] for c in cs]),
                     "y": pct([c["ey"] for c in cs]), "state_age": pct([1000 * c["state_age"] for c in cs]),
                     "dec_age": pct([1000 * c["dec_age"] for c in cs])}
    return out


def fmt(r):
    if not r.get("n"):
        return "-"
    return f"med {r['median']:+6.1f} p10 {r['p10']:+6.1f} p90 {r['p90']:+6.1f} min {r['min']:+7.1f} max {r['max']:+7.1f} MAE {r['mae']:5.1f}"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (cc, cd), croles, cv0 = card()
    (hc, hd), hroles, hv0, hlag = host()
    res = {"card": {"cap": REC.name, "L": L_REC, "lag": HOST_LAG, "roles": croles, "v0": cv0, "dropped": dict(cd),
                    "tables": tables(cc), "cases": cc},
           "host": {"cap": HOST_CAP, "lag": hlag, "roles": hroles, "v0": hv0, "dropped": dict(hd),
                    "tables": tables(hc), "cases": hc},
           "mobs_card": mobs()}
    lines = []
    for side in ("card", "host"):
        r = res[side]
        lines.append(f"=== {side} {r['cap']} lag {r['lag']} v0 {r['v0']:.1f} attack {r['roles']['attack']} "
                     f"jump {r['roles']['jump']}; dropped {r['dropped']}")
        for g, t in r["tables"].items():
            lines.append(f"  {g:13s} n {t['n']:4d}  state age ms {fmt(t['state_age'])}")
            lines.append(f"      x fresh {fmt(t['x_fresh'])}")
            lines.append(f"      x aged  {fmt(t['x_aged'])}")
            lines.append(f"      y       {fmt(t['y'])}")
        out = sorted(r["cases"], key=lambda c: -abs(c["ex_fresh"]))[:12]
        lines.append("  largest |x fresh| cases: " + "; ".join(
            f"{c['tk']}s {c['act']} js={c['jump_shot']} vx {c['vx']} fresh {c['ex_fresh']} aged {c['ex_aged']} y {c['ey']}"
            for c in out))
        outy = sorted(r["cases"], key=lambda c: -abs(c["ey"]))[:10]
        lines.append("  largest |y| cases: " + "; ".join(
            f"{c['tk']}s {c['act']} js={c['jump_shot']} off {c['offset']} y {c['ey']}" for c in outy))
    lines.append("=== mobs on the card recording, px moved in L = 0.0633 s (consecutive looks, live, seen)")
    for k, r in res["mobs_card"].items():
        lines.append(f"  {k:28s} {fmt(r)} p99 {r['p99']} moving {r['moving_share']}")
    (OUT / "forecast_age.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    (OUT / "forecast_age.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
