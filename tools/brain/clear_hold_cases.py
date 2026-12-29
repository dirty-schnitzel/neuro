"""THE WATCHED HOLDS, one by one (clear_hold_watch.py's pickles): every planted key from its press to the cast after it, look by look, and what ended it.

    python tools/brain/clear_hold_cases.py [list | <file> <number>]"""
import pickle
import sys
from pathlib import Path

W = Path(r"F:\dev\maple-corpus\work\movement-plan\clear\hold\watch")


def holds(f) -> list:
    """[{"casts": [t ...] of the chain, "down", "up", "looks", "next": the cast after it}]"""
    d = pickle.load(open(f, "rb"))
    A, on = [], None
    for t, r, down in d["keys"]:
        if r == "attack":
            if down and on is None:
                on = t
            elif not down and on is not None:
                A.append((on, t))
                on = None
    C = [e for e in d["events"] if e[0] == "cast"]
    out = []
    for a, b in A:
        n = [k for k, e in enumerate(C) if a - 0.01 <= e[1] <= b + 0.01]
        L = [q for q in d["looks"] if q["what"] == "held_shot" and a - 0.4 <= q["t"] <= b + 1.2 and q["run"] is not None and abs(q["run"][0] - a) < 0.1 + 5 * (len(n) > 0)]
        if not n or not any(q["what"] == "held_shot" and q["planned"] >= 1 and a <= q["t"] <= b + 0.2 for q in L):
            continue
        k = n[-1]
        sw = C[k][7]
        tg = {e[2]: e for e in d["events"] if e[0] == "target"}
        out.append(dict(f=Path(f).stem, casts=[C[i][1] for i in n], sw=sw, down=a, up=b, looks=[q for q in d["looks"] if a - 0.3 <= q["t"] <= C[k][1] + sw + 0.8], ev=d["events"], C=C, k=k, next=C[k + 1] if k + 1 < len(C) else None, tg=tg))
    return out


def ends(h) -> list:
    """Every end of a swing in a hold: what the brain could and did choose there."""
    out = []
    for j, c in enumerate(h["casts"]):
        e = c + h["sw"]
        last = j == len(h["casts"]) - 1
        # the first choice after the cast began and before the next one
        till = h["casts"][j + 1] if not last else (h["next"][1] if h["next"] else e + 1.0)
        L = [q for q in h["looks"] if c + 0.02 < q["now"] and q["t"] < till and q["run"] and abs(q["run"][0] - c) < 0.05]
        ch = next((q for q in L if q["choices"]), None)
        due = next((q for q in L if q["now"] >= e - 0.2 - 1e-6), None)
        out.append(dict(j=j, c=c, e=e, last=last, looks=L, ch=ch, due=due))
    return out


def show(h):
    print(f"=== {h['f']} casts {[round(c, 3) for c in h['casts']]} swing {h['sw']:.2f} key {h['down']:.3f}-{h['up']:.3f} (up {h['up'] - h['casts'][-1]:+.3f} s after the last cast began)")
    kinds = {e[2]: e[3] for e in h["ev"] if e[0] == "birth"}
    for e in h["ev"]:
        if e[0] in ("cast", "hit", "kill", "touch") and h["down"] - 0.8 <= e[1] <= h["casts"][-1] + 2.0:
            print("   world", e[0], [round(x, 2) if isinstance(x, float) else x for x in e[1:8]], {"hit": lambda: kinds.get(e[3]), "kill": lambda: kinds.get(e[3])}.get(e[0], lambda: "")())
    for q in h["looks"]:
        k = q["key_until"]
        print(f"   t {q['t']:.3f} now {q['now']:.3f} free {q['free_at'] - q['now']:+.2f} {q['place']:5s} {q['state'] or '-':9s} key-up {'gone' if k is None else format(k - q['now'], '+.2f')} planted {q['planted']} plan/done {q['planned']}/{q['done']} box {q['box']} punch {q['punch']}"
              + (f" | hold as if p {[(o[0], o[6]) for o in q['as_if'] if o[6] > 0.02]}" if q["as_if"] else "")
              + (f" | CHOSE {q['choices'][0]['chosen']} at {q['choices'][0]['target']} of {[(o['name'], o['p']) for o in q['choices'][0]['options']]}" if q["choices"] else "") + (f" | acts {[(a['act'], a.get('ok')) for a in q['acts']]}" if q["acts"] else "") + (f" PLANT {q['plant']}" if q["plant"] is not None else ""))


if __name__ == "__main__":
    F = sorted(W.glob("*.pkl"))
    if len(sys.argv) > 2:
        f = next(f for f in F if f.stem.endswith(sys.argv[1]))
        for n in sys.argv[2].split(","):
            show(holds(f)[int(n)])
    else:
        for f in F:
            H = holds(f)
            print(f.stem, len(H))
            for i, h in enumerate(H):
                E = ends(h)
                print(f"  {i}: {h['down']:.2f} casts {len(h['casts'])} up {h['up'] - h['casts'][-1]:.2f}/{h['sw']:.2f}", [(None if x["ch"] is None else x["ch"]["choices"][0]["chosen"], None if x["due"] is None else x["due"]["planted"]) for x in E])
