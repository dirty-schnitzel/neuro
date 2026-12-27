"""THE HABIT OF THE KIND OF SHOT, FITTED AND GRADED (PLAN-movement MV-4, part c): the `combat.habit`, `combat.keep`, `combat.touch_s`, `combat.casts_a_kill` and
`choice.combat` of the brain's style file, from the user's casts on ten recordings of three characters. No game, no GPU, no replay: it reads the records of
mv4_c_replay.py (the real Combat over every recording, one record a cast: F:/dev/maple-corpus/work/movement-plan/mv4/c/dec_<NAME>_live.pkl).

    python tools/brain/shot_habit.py kills              each recording's casts a kill by mob kind -> mv4/c/kills.json (one process a recording, about 3 minutes)
    python tools/brain/shot_habit.py fit [--dry]        on all ten -> styles/<style>.brain.json
    python tools/brain/shot_habit.py behind [--dry]     the style's `behind`: how often the user shoots at a mob behind them (mv4_t_behind.py's meetings)
    python tools/brain/shot_habit.py grade              the gate: each recording with its family (its map; the other characters alone) left out of the fit

THE FIT (mv4_c_fit.py, its form L3)
  habit       a multinomial logit of the kind on style.INPUTS, by the user's own shot where Combat offered it, a recording weighing 1 / sqrt(its choices)
  keep        the share of casts to the side already faced when both sides held a shot
  tau_s, kappa   by maximum likelihood on the user's shot among the offered, over the habit just fitted, together with a price of a touch of its own
  touch_s     THE PRICE OF A TOUCH IS NO FIT'S: it is the user's decision, kept as the style holds it (4.8 s: the user, 2026-12-27; PLAN-damage 3) by `fit` and by
              `grade`. The likelihood's own (1.38 s) is printed and noted in `fitted`: in the arena it gave 21-41 % more touches a kill and no kills
  casts_a_kill   a character's median casts a kill of each mob kind, from their newest recording with `LEAST_KILLS` of it (another claw: other blows)
THE GRADE goes through styles.parse and Style.habit, the brain's own code:
  kind        half the sum of |expected - the user's| share over moving jump (backward with it), in place, ground, held: 0.12 at most on K3, K4, N5
  spot        the next cast from the last one's place (30 px), expected - the user's, points: 15 at most on K1-K4, N5
  own spot    ... with the brain's own cast before it, not the user's: 7 at most on K3, K4, N5 (the limit set 2026-12-26, after the numbers were seen)
  hops        moving jumps that end on a mob that survives: the user's / expected
BEHIND  fitted on K1 and REF (Line 1), a meeting = a walk or hop to one side, shots on offer only to the other; shot at = a cast at that side within 1.5 s; "own floor" = its
feet within 40 px of our floor's height. Graded on K2, K3, K4, N5, by the share of all their meetings answered.
The step away's habit rests on these numbers: `replay_combat.py step` after a fit.
"""
import argparse
import json
import statistics
import subprocess
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import mv4_c_fit as F  # noqa: E402

from neuro.brain.utility import style as styles  # noqa: E402

KILLS = F.OUT / "kills.json"
OLD_TO_NEW = ("M1", "M2", "M3", "JJ2", "REF", "K1", "K2", "K3", "K4", "N5")
LEAST_KILLS = 10
GATE = {"kind": (0.12, ("K3", "K4", "N5")), "spot": (15.0, ("K1", "K2", "K3", "K4", "N5")), "own spot": (7.0, ("K3", "K4", "N5"))}


def kills_one(name: str) -> dict:
    import mv_i0_card as I
    import mv_s2_lib as L
    import replay_brain
    if name in I.CARD:
        I.register(name)
        replay_brain.CAPS[name] = I.CARD[name]
    else:
        I.register()
    d, who = L.load(name, need_a=False), replay_brain.cap_of(name).profile
    v = defaultdict(list)
    for k in d.kills:
        if k["mob"] is not None and k["chain"] and k["ekind"] is not None and k["sure"]:
            v[int(k["ekind"])].append(int(k["sure"]))
    return {"character": who.name, "kinds": {k: sorted(x) for k, x in v.items()}}


def casts_a_kill(kills: dict) -> list:
    """The style's rows: {recording: {"character", "kinds": {kind: [casts of each kill]}}}, the oldest recording first."""
    out = {}
    for name in kills:
        for kind, v in kills[name]["kinds"].items():
            if len(v) >= LEAST_KILLS:
                out[kills[name]["character"], int(kind)] = {"character": kills[name]["character"], "kind": int(kind), "casts": float(statistics.median(v)),
                                                            "n": len(v), "on": name}
    return [out[k] for k in sorted(out)]


def weights(hab) -> dict:
    """mv4_c_fit's coefficients as the style's: a row's score beside the moving jump-shot's, in style.INPUTS' order."""
    B = hab.B - hab.B[:, :1]
    assert len(B) == len(styles.INPUTS)
    return {k: [round(float(x), 4) for x in B[i]] for i, k in enumerate(styles.INPUTS)}


def into(d: dict, hab, b) -> dict:
    """The fit's numbers into the style `d`; its price of a touch stays as decided (the module's text)."""
    d["combat"]["habit"] = {"rows": [F.ROWS[k] for k in F.KINDS], "most_blows": 3, "weights": weights(hab)}
    d["combat"]["keep"] = round(hab.keep, 4)
    d["combat"].pop("alpha", None)              # (the counted table's, before 2026-12-26)
    d["choice"]["combat"] = {"tau_s": round(float(1 / b[0]), 4), "kappa": round(float(b[2]), 4)}
    return d


class Brains(F.Habit):
    """The habit as the brain reads it, out of a style."""

    def __init__(self, style):
        self.style, self.keep = style, style.combat["keep"]

    def kind(self, o):
        p, m, f, band = o["c"]
        return self.style.habit(o["row"], p, m, f, band, o["b"])


def fit(a):
    path = styles.path_of(a.style)
    d = json.loads(path.read_text(encoding="utf-8"))
    D = {s: F.load(s) for s in F.S}
    hab, b = F.fit(D, F.S, "L3")
    d = into(d, hab, b)
    d["combat"]["casts_a_kill"] = casts_a_kill({k: v for k, v in sorted(json.loads(KILLS.read_text(encoding="utf-8")).items(), key=lambda x: OLD_TO_NEW.index(x[0]))})
    T = [r for s in F.S for r in D[s] if r["y"] is not None]
    d.setdefault("fitted", {})["combat"] = {
        "by": "tools/brain/shot_habit.py fit", "date": date.today().isoformat(), "on": list(F.S), "n": {"choices": len(T), **{s: sum(r["s"] == s for r in T) for s in F.S}},
        "price": round(float(b[1]), 4), "decided": f"touch_s {d['combat']['touch_s']} (the user, 2026-12-27); the likelihood's own, {b[1] / b[0]:.4f} s, is not used",
        "first_values": "touch_px, turn_s, far_R, band_px, punch_px, edge_px, again_s, gap_s, off_s: nothing was fitted to them"}
    st = styles.parse(d, path)
    top = max(abs(Brains(st).kind(o) - hab.kind(o)) for s in F.S for r in D[s][:50] for o in r["shots"])
    assert top < 1e-3, f"the style's habit is not the fit's: {top}"
    print(f"{len(T)} choices; tau_s {d['choice']['combat']['tau_s']}, kappa {d['choice']['combat']['kappa']}, touch_s {d['combat']['touch_s']} as decided (the likelihood's {b[1] / b[0]:.2f}), keep "
          f"{d['combat']['keep']}")
    for r in d["combat"]["casts_a_kill"]:
        print("  ", r)
    if not a.dry:
        path.write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8")
    print(path, "- NOT WRITTEN (--dry)" if a.dry else "written")


def grade(a) -> int:
    import mv4_c_tables as T
    D, base, out = {s: F.load(s) for s in F.S}, json.loads(styles.path_of(a.style).read_text(encoding="utf-8")), {}
    for fam in sorted(set(F.FAMILY.values())):
        hab, b = F.fit(D, [s for s in F.S if F.FAMILY[s] != fam], "L3")
        st = styles.parse(into(json.loads(json.dumps(base)), hab, b))
        c = st.choice["combat"]
        use = np.array([1 / c["tau_s"], st.combat["touch_s"] / c["tau_s"], c["kappa"]])
        cal = T.cal(D, fam)
        for s in [s for s in T.NEED if F.FAMILY[s] == fam]:
            R = [r for r in D[s] if r["shots"]]
            m = T.measures(R, [F.probs(r, Brains(st), use, None, None) for r in R], cal)
            out[s] = {"n": m["n"], "kind": m["miss4"], "spot": round(m["spot"][1] - m["spot"][0], 1), "own spot": round(m["free"]["spot"][1] - m["free"]["spot"][0], 1),
                      "hops": m["hop"][1:], "expected": m["mix"], "user": m["real"]}
    bad = [(k, s, out[s][k]) for k, (lim, on) in GATE.items() for s in on if abs(out[s][k]) > lim]
    for s in T.NEED:
        print(f"{s:4} n {out[s]['n']:4}  kind {out[s]['kind']:.3f}  spot {out[s]['spot']:+5.1f}  own spot {out[s]['own spot']:+5.1f}  hops {out[s]['hops']}  expected "
              f"{'/'.join(f'{x:.0f}' for x in out[s]['expected'])}  the user {'/'.join(f'{x:.0f}' for x in out[s]['user'])}")
    print("THE GATE:", "MET" if not bad else f"MISSED {bad}")
    (F.OUT / "gate.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    return 1 if bad else 0


def behind(a):
    E = json.loads((F.OUT.parent / "t" / "behind.json").read_text(encoding="utf-8"))
    yes = lambda e: e["ans"] is not None and e["ans"][0] <= 1.5 and e["ans"][2] == e["side"]        # noqa: E731
    own = lambda e: abs(e["dy"]) <= 40                                                              # noqa: E731
    rate = lambda v: sum(map(yes, v)) / len(v)                                                      # noqa: E731
    met = [e for s in ("K1", "REF") for e in E[s]["E"] if not e["only_back"]]
    back = [e for s in ("K1", "REF") for e in E[s]["B"]]
    got = {"own floor": round(rate([e for e in met if own(e)]), 3), "another floor": round(rate([e for e in met if not own(e)]), 3),
           "backward": round(sum(yes(e) and e["ans"][1] == "back" for e in back) / len(back), 3)}
    print(got, "on", {"own floor": sum(map(own, met)), "another floor": len(met) - sum(map(own, met)), "backward": len(back)})
    for s in ("K2", "K3", "K4", "N5"):
        v = [e for e in E[s]["E"] if not e["only_back"]]
        print(f"  {s}: foretold {sum(got['own floor' if own(e) else 'another floor'] for e in v) / len(v):.2f}, the user {rate(v):.2f} of {len(v)}")
    path = styles.path_of(a.style)
    d = json.loads(path.read_text(encoding="utf-8"))
    d["combat"]["behind"] = got
    d.setdefault("fitted", {})["behind"] = {"by": "tools/brain/shot_habit.py behind", "date": date.today().isoformat(), "on": ["K1", "REF"], "n": {"meetings": len(met), "only backward": len(back)}}
    styles.parse(d, path)
    if not a.dry:
        path.write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8")
    print(path, "- NOT WRITTEN (--dry)" if a.dry else "written")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=("kills", "fit", "behind", "grade"))
    ap.add_argument("name", nargs="?")
    ap.add_argument("--style", default="user")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    if a.what == "kills":
        if a.name:
            print(json.dumps(kills_one(a.name)))
            return 0
        got = {}
        for s in OLD_TO_NEW:                    # (mv_i0_card registers once a process)
            got[s] = json.loads(subprocess.run([sys.executable, __file__, "kills", s], capture_output=True, text=True, check=True).stdout.splitlines()[-1])
            print(s, got[s]["character"], {k: (len(v), statistics.median(v)) for k, v in got[s]["kinds"].items()}, flush=True)
        KILLS.write_text(json.dumps(got), encoding="utf-8")
        return 0
    return (fit(a) if a.what == "fit" else behind(a) if a.what == "behind" else grade(a)) or 0


if __name__ == "__main__":
    sys.exit(main())
