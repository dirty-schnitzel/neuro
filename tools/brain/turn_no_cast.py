"""TURNS MADE WITH NO CAST BETWEEN THEM, in the user's play (PLAN-utility "The turn mark", 2026-12-13; filed by 2b-1b
from the forked session's scratch script, its logic unchanged). The question: how often does the user turn to a
side, turn back and only then cast - "just turn again, no cast" - and how often because a mob they were about to
attack had passed them? Keys + the kept replay's state; no video, no GPU, nothing pressed.

    python tools/brain/turn_no_cast.py CAPTURE MINUTES        # the plan's: "20261210_103325_2#0" 25

THE DEFINITION. A facing flip = a walk key-down of the other key than the walk key-down before it. An ORDINARY TURN =
a flip followed by an attack key-down within CAST_S (1.0 s) with no other flip between. A TURN - TURN BACK - CAST =
a flip to side A, the next flip (back to B) within PAIR_S (1.0 s), no attack key-down between the two nor in the
0.15 s before the first, an attack key-down within CAST_S after the second, and we are on no rope at either flip.
For each: "crossed" = a live mob within NEAR (200 px) of our x and BAND (110 px) of our height that was in front on
side A at the first flip and behind A at the second (it passed us, or we it); "no mob on the first side" = none
such in front of A at the first flip. Limits: the reach is 400 px and mobs are counted within 200; a held key's
re-casts are not counted as casts.

THE NUMBERS (the first 25 minutes of Beeperz's `20261210_103325_2#0`; PLAN-utility "The turn mark"): 640 casts; an
ordinary turn then a cast 206; a turn and a turn back with no cast between, then a cast: 50 (2.0 a minute) - 41 of
them with no mob within 200 px on the side turned to first (a median 16 px moved, the turns 0.41 s apart: the step
away or the backward shot, PLAN-damage's), 4 with a mob in front that was behind us at the turn back (0.16 a minute;
633.94 s: 26 px in front -> 91 behind; 644.44 s: 53 -> 56). Decided on them (the user, 2026-12-13): the turn mark
clears at the first cast after the turn; "just turn again, no cast" is not built (4 cases: nothing to fit).
"""
import bisect
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "brain"))
from capload import Cap, LIVE  # noqa: E402

CAP, MINUTES = sys.argv[1], float(sys.argv[2])
PAIR_S, CAST_S, BAND, NEAR = 1.0, 1.0, 110.0, 200.0

cp = Cap(CAP)
roles = cp.profile.roles()
atk, jump = roles["attack"], roles["jump"]
t0 = cp.T[0]
t_end = t0 + MINUTES * 60.0
print(f"{CAP}: map {cp.stay.get('map')}, {cp.dur / 60:.1f} min, read {MINUTES:.0f} min; attack key {atk!r}, jump {jump!r}")

W = [w for w in cp.walk_presses() if w[0] <= t_end]
A = sorted(x[0] for x in cp.pr.get(atk, []) if x[0] <= t_end)
# the facing flips: a walk key-down of the other key than the last one
flips, last = [], None
for d, u, k in W:
    if last is not None and k != last:
        flips.append((d, u, k))
    last = k
ft = [f[0] for f in flips]


def n_casts(a, b):
    return bisect.bisect_left(A, b) - bisect.bisect_right(A, a)


def next_cast(t):
    j = bisect.bisect_right(A, t)
    return A[j] if j < len(A) else None


def mobs_at(t):
    i = cp.at(t)
    x, y = cp.me[i]
    if np.isnan(x):
        return i, None, {}
    return i, x, {m[0]: m[2] - x for m in cp.mobs[i] if m[5] in LIVE and abs(m[3] - y) <= BAND and abs(m[2] - x) <= NEAR}


turn_cast = 0           # a flip followed by a cast within CAST_S (any flip): the ordinary turn
events = []
for n, (d, u, k) in enumerate(flips):
    c = next_cast(d)
    nxt = ft[n + 1] if n + 1 < len(ft) else None
    if c is not None and c - d <= CAST_S and (nxt is None or nxt > c):
        turn_cast += 1
    if nxt is None or nxt - d > PAIR_S or n_casts(d, nxt) or n_casts(d - 0.15, d):
        continue
    c2 = next_cast(nxt)
    if c2 is None or c2 - nxt > CAST_S:
        continue
    i1, x1, m1 = mobs_at(d)
    i2, x2, m2 = mobs_at(nxt)
    if x1 is None or x2 is None or cp.place[i1] == cp.ROPE or cp.place[i2] == cp.ROPE:
        continue
    sA = 1 if k == "right" else -1      # the side turned to first; then back to -sA
    prev = A[bisect.bisect_left(A, d) - 1] if bisect.bisect_left(A, d) else None
    crossed = [(mid, round(m1[mid], 0), round(m2[mid], 0)) for mid in m1 if mid in m2
               and m1[mid] * sA > 0 and m2[mid] * sA < 0]                      # in front of A, then behind it
    front_a = sorted(v * sA for v in m1.values() if v * sA > 0)
    front_b = sorted(-v * sA for v in m2.values() if -v * sA > 0)
    events.append(dict(t=d - t0, dt=nxt - d, tap=(u - d) if u else None, moved=x2 - x1, to_cast=c2 - nxt,
                       since_cast=(d - prev) if prev else None, crossed=crossed,
                       front_a=front_a[:1], front_b=front_b[:1], jump=any(d - 0.3 <= j[0] <= c2 for j in cp.pr.get(jump, []))))

casts = len(A)
print(f"casts (attack key-downs) {casts}; facing flips {len(flips)}; a flip then a cast within {CAST_S} s, no flip "
      f"between: {turn_cast}")
print(f"TURN - TURN BACK - CAST with no cast between the two turns (the two within {PAIR_S} s, the cast within "
      f"{CAST_S} s after, not on a rope): {len(events)} = {100 * len(events) / max(casts, 1):.2f} % of the casts, "
      f"{len(events) / MINUTES:.2f} a minute")
in_fight = [e for e in events if e["since_cast"] is not None and e["since_cast"] <= 2.0]
cross = [e for e in events if e["crossed"]]
a_empty = [e for e in events if not e["front_a"]]
print(f"  in a fight (a cast within 2 s before the first turn): {len(in_fight)}")
print(f"  a mob in front of the first side that was BEHIND it at the turn back (crossed our x): {len(cross)}")
print(f"  no mob within {NEAR:.0f} px on the first side at the first turn: {len(a_empty)}")
print(f"  the first turn's press: p10 / p50 / p90 {np.percentile([e['tap'] for e in events if e['tap']], [10, 50, 90]).round(3) if events else None} s; "
      f"between the turns {np.percentile([e['dt'] for e in events], [10, 50, 90]).round(3) if events else None} s; "
      f"we moved {np.percentile([abs(e['moved']) for e in events], [10, 50, 90]).round(0) if events else None} px")
for e in events[:40]:
    print(f"   {e['t']:7.2f} s: turns {e['dt']:.3f} s apart (first press {e['tap'] if e['tap'] is None else round(e['tap'], 3)}), "
          f"moved {e['moved']:+.0f} px, cast {e['to_cast']:.3f} s after, last cast {None if e['since_cast'] is None else round(e['since_cast'], 2)} s before, "
          f"jump {e['jump']}, nearest in front first side {e['front_a']}, then on the other {e['front_b']}, crossed {e['crossed']}")
