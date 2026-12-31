"""2b-2 offline, item `walksaway`: what the USER does when the mob they walk toward walks away (a rough count).

    python b2_walksaway_user.py [JJ2 REF]

An approach of the user's = a walk key held 0.4 s or more, begun standing, with a live mob on our floor (the kept
replay's node) beyond the reach (`us.throw_px`; the body's half taken as 30 px) on that side: the nearest such is its
TARGET. It "walks away" when the target's x moved 30 px or more away from us by the walk key's up. "Another in the
path" = a live mob on our floor between us and the target at the key-down. What ended it: the first cast key-down
from the key-down to 0.3 s after the key-up (a jump key within -0.35..+0.30 s of it = a jump-shot; the walk key
still down at it = moving), and that cast's mob = the nearest live mob in front of us within the reach at the cast
(the target, another, none); no cast = the walk stopped with no shot.
"""
import bisect
import statistics as stt
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from capload import Cap  # noqa: E402

CAPS = {"JJ2": "20261210_001917_1#0", "REF": "20261210_103325_2#0"}
HALF = 30.0
LIVE = ("live", "hit")


def main(names):
    for name in names:
        cp = Cap(CAPS[name])
        prof = cp.profile
        cast = next(s.key for s in prof.skills if s.use == "single")
        jump = next(a.key for a in prof.basic_actions if a.name == "jump")
        R = float(cp.facts()["us.throw_px"])
        casts = sorted(p[0] for p in cp.pr.get(cast, []))
        jumps = sorted(p[0] for p in cp.pr.get(jump, []))
        rows = []
        for key, side in (("left", -1), ("right", 1)):
            for t0, t1 in cp.pr.get(key, []):
                if t1 is None or t1 - t0 < 0.4:
                    continue
                i0 = min(bisect.bisect_left(cp.T, t0), cp.n - 1)
                i1 = min(bisect.bisect_left(cp.T, t1), cp.n - 1)
                if cp.place[i0] != cp.STAND or not cp.me[i0][0] == cp.me[i0][0]:
                    continue
                x0, node = float(cp.me[i0][0]), int(cp.node[i0])
                ahead = [(float(m[2] - x0) * side, m) for m in cp.mobs[i0] if m[5] in LIVE and m[4] == node]
                far = sorted((d, m) for d, m in ahead if d - HALF > R)
                if not far:
                    continue
                dt, tgt = far[0]
                path = [m[0] for d, m in ahead if 0 < d < dt]
                m1 = next((m for m in cp.mobs[i1] if m[0] == tgt[0]), None)
                away = None if m1 is None else float(m1[2] - tgt[2]) * side
                c = next((t for t in casts if t0 <= t <= t1 + 0.3), None)
                what, at, walked = "no cast", None, float(cp.me[i1][0] - x0) * side
                if c is not None:
                    ic = min(bisect.bisect_left(cp.T, c), cp.n - 1)
                    walked = float(cp.me[ic][0] - x0) * side
                    j = bisect.bisect_left(jumps, c - 0.35)
                    jumped = j < len(jumps) and jumps[j] <= c + 0.30
                    moving = c <= t1
                    what = ("moving jump-shot" if moving else "jump-shot") if jumped else ("ground shot, walking" if moving else "ground shot")
                    xc = float(cp.me[ic][0])
                    front = sorted((float(m[2] - xc) * side, m[0]) for m in cp.mobs[ic]
                                   if m[5] in LIVE and m[4] == node and 0 < float(m[2] - xc) * side <= R + HALF)
                    at = "none" if not front else ("target" if front[0][1] == tgt[0] else "another")
                rows.append({"t": round(t0, 2), "side": side, "away": away, "path": path, "what": what, "at": at,
                             "walked": None if walked != walked else round(walked), "hold": round(t1 - t0, 2)})
        print(f"== {name} ({CAPS[name]}): the user's approaches (a walk key >= 0.4 s from standing, a mob beyond the "
              f"reach {R:.0f} px on that side) {len(rows)}")
        known = [r for r in rows if r["away"] is not None]
        aw = sorted(r["away"] for r in known)
        if aw:
            print(f"   the target's own walk during it (+ = away): min {aw[0]:.0f} median {stt.median(aw):.0f} max {aw[-1]:.0f};"
                  f" target lost by the key-up {len(rows) - len(known)}")
        for label, sel in (("target walked away >= 30 px", [r for r in known if r["away"] >= 30]),
                           ("... and another mob in the path", [r for r in known if r["away"] >= 30 and r["path"]]),
                           ("target did not walk away", [r for r in known if r["away"] < 30])):
            ends = Counter(f"{r['what']} at {r['at']}" if r["at"] else r["what"] for r in sel)
            wk = sorted(r["walked"] for r in sel if r["walked"] is not None)
            print(f"   {label}: n {len(sel)}; walked median {stt.median(wk) if wk else None}; ended by {dict(ends.most_common())}")
        for r in [r for r in known if r["away"] >= 30]:
            print(f"      {r['t']:8.2f} side {r['side']:+d} hold {r['hold']} away {r['away']:.0f} walked {r['walked']} "
                  f"path {r['path'] or '-'} -> {r['what']} at {r['at']}")


if __name__ == "__main__":
    main(sys.argv[1:] or ["JJ2", "REF"])
