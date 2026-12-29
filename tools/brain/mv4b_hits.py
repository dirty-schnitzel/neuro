"""PLAN-movement MV-4b part 2: THE HITS THE PET'S POTION HIDES, found by the live rule (neuro/runtime/hits.py) on finished hunts and on the user's recordings.

    python tools/brain/mv4b_hits.py        prints; -> mv4b/hits.json

The rule is fed look by look (30 a second) with what the hunt had: the HP, the hotkey bar's counts, our keys. Beside it the hits read afterwards from the same two numbers with
the potion's gift known (hunt 5's analyst/hits.py: damage = 160 less the rise; the user's K4 and A1 by its rule, damages of 60-200): found = one of the rule's within 0.4 s;
false = one of the rule's with none within 0.4 s.
"""
import glob
import json
import pickle
import sys
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import mv4b_lib as L  # noqa: E402

from neuro import profile  # noqa: E402
from neuro.runtime.hits import HitWatch, PetSlots  # noqa: E402

GIVES, NEAR = 160, 0.4
CAPS = {"K4": "20261222_230306_card#0", "A1": "20261225_092856_card#0"}


def hunt(name):
    """(the looks (t, hp, hp_max, {key: (item, count)}), our key-downs, hits read afterwards [(t, damage)])"""
    ids = {}
    for ln in open(L.RUNS / L.HUNTS[name] / "ticks.jsonl", encoding="utf-8"):
        ids = {k: v[1] for k, v in ((json.loads(ln).get("facts") or {}).get("slots") or {}).items() if v and v[0] == "item"}
        if ids:
            break
    looks = [(r["t"], r["hp"], r["hp_max"], {k: (ids.get(k), n) for k, n in r["slots"].items()}) for r in L.load(name)]
    downs = [(e["t"], e["key"]) for e in map(json.loads, open(L.RUNS / L.HUNTS[name] / "keys.jsonl", encoding="utf-8")) if e["down"]]
    ev = json.loads((L.RUNS / L.HUNTS["A5"] / "analyst" / "hits.json").read_text(encoding="utf-8"))[L.HUNTS[name]]
    return looks, sorted(downs), [(e[0], e[2]) for e in ev if e[1] != "potion" and e[2] >= 60]


def capture(name):
    looks, pot = [], sorted((t, k, v) for t, k, _, v in pickle.load(open(rf"F:\dev\maple-corpus\work\movement-plan\I0\slots_{name}.pkl", "rb")) if v and v[0] == "item" and v[2] is not None)
    i, now, H, last = 0, {}, [], -1.0
    for f in sorted(glob.glob(rf"F:\dev\maple-corpus\work\{CAPS[name]}\track\rows_*.pkl")):
        for r in pickle.load(open(f, "rb")):
            t, hp = r.get("t"), (r.get("facts") or {}).get("hp")
            if t is None:
                continue
            hp, top = hp if isinstance(hp, (tuple, list)) else (hp, None)
            if hp is not None and (not H or H[-1][1] != hp):
                H.append((t, hp))
            if t - last < 0.03:                 # (the recording is 60 a second, the hunt looks 30)
                continue
            last = t
            while i < len(pot) and pot[i][0] <= t:
                now = {**now, pot[i][1]: (pot[i][2][1], pot[i][2][2])}
                i += 1
            looks.append((t, hp, top, now))
    S = [(t, v[2]) for t, k, v in pot if k == "insert"]                 # analyst/user_hits.py's rule
    fell, used, ref = [(b[0], a[1] - b[1]) for a, b in zip(S, S[1:]) if a[1] > b[1]], set(), []
    for a, b in zip(H, H[1:]):
        d, p = b[1] - a[1], None
        near = [(abs(q[0] - b[0]), k) for k, q in enumerate(fell) if k not in used and abs(q[0] - b[0]) < 0.75]
        if near and d > 14:
            p = min(near)[1]
            used.add(p)
        lost = GIVES * fell[p][1] - d if p is not None else -d
        if 60 < lost < 200:
            ref.append((b[0], lost))
    return looks, [], ref


def main() -> None:
    out = {}
    for name in ("A5", "A1h", "A2", "A3", "A6", "K4", "A1"):
        looks, downs, ref = capture(name) if name in CAPS else hunt(name.rstrip("h"))
        prof = profile.load("Beeperz")
        pet, w, old, got, was, k = PetSlots(prof, {}), HitWatch(), HitWatch(), [], [], 0
        buffs = {s.key for s in prof.skills if s.use == "buff" and s.key}
        for t, hp, top, slots in looks:
            k1 = k
            while k1 < len(downs) and downs[k1][0] <= t:
                k1 += 1
            now, k = downs[k:k1], k1
            b = [(a, key) for a, key in now if key in buffs]
            got += w.update(t, hp, (), b, pet.update(t, {q: SimpleNamespace(kind="item", id=v[0], amount=v[1]) for q, v in slots.items()}, now), top)
            was += old.update(t, hp, (), b)
        got, was = got + w.finish(), was + old.finish()
        got = [h for h in got if h["hidden"] or h["before"] - h["after"] >= 60 or not name.startswith(("K", "A1")) or name == "A1h"]
        found = [r for r in ref if any(abs(h["t"] - r[0]) <= NEAR for h in got)]
        wrong = [h for h in got if not any(abs(h["t"] - r[0]) <= NEAR for r in ref)]
        first = sum(any(abs(h["t"] - r[0]) <= NEAR for h in was) for r in ref)
        out[name] = {"hits": len(ref), "found": len(found), "false": len(wrong), "before": first}
        print(f"{name:4} {looks[-1][0] / 60:.1f} min: {len(ref)} hits, found {len(found)} (by the falls alone {first}), false {len(wrong)}; the potion gives {w.pet.gives}; missed "
              f"{[(round(a, 1), d) for a, d in ref if (a, d) not in found][:8]}; false {[(round(h['t'], 1), h['before'], h['after'], h['hidden']) for h in wrong][:8]}", flush=True)
    (L.OUT / "hits.json").write_text(json.dumps(out), encoding="utf-8")


if __name__ == "__main__":
    main()
