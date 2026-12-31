"""fps30: why the new tracker's records (the Perceiver's shadow rows) of run A are not found in run B on a frame both
hold - per missed record: B has a record of ANOTHER kind there (the kind vote went the other way), B has one of the
same kind only farther than 20 px, B has nothing confirmed within 60 px, or B's is tentative / unseen there.

    python tools/perc/fps/shadow_miss.py CAP [--a r60] [--b r30]
"""
import argparse
from collections import Counter

from compare_perc import load_rows, runs_of


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cap")
    ap.add_argument("--a", default="r60")
    ap.add_argument("--b", default="r30")
    a = ap.parse_args()
    for x, y in ((a.a, a.b), (a.b, a.a)):
        _, RA = load_rows(a.cap, x)
        _, RB = load_rows(a.cap, y)
        B = {r["n"]: r for r in RB}
        why, ex, tot = Counter(), {}, 0
        for r in RA:
            b = B.get(r["n"])
            if b is None or r["shadow"] is None or b["shadow"] is None:
                continue
            for m in r["shadow"]:
                if m["state"] == "tentative" or m["src"] == "none" or not (0 <= m["sx"] < 1366 and 0 <= m["sy"] < 700):
                    continue
                tot += 1
                near = [p for p in b["shadow"] if abs(p["sx"] - m["sx"]) <= 20 and abs(p["sy"] - m["sy"]) <= 20]
                ok = [p for p in near if p["mob"] == m["mob"] and p["state"] != "tentative" and p["src"] != "none"]
                if ok:
                    continue
                if any(p["mob"] != m["mob"] and p["state"] != "tentative" for p in near):
                    k = "another kind there (kind vote)"
                elif any(p["mob"] == m["mob"] and p["state"] == "tentative" for p in near):
                    k = "same kind, tentative there"
                elif any(p["mob"] == m["mob"] and p["src"] == "none" for p in near):
                    k = "same kind, not sighted there (remembered)"
                elif any(p["mob"] == m["mob"] and abs(p["sx"] - m["sx"]) <= 60 and abs(p["sy"] - m["sy"]) <= 60
                         for p in b["shadow"]):
                    k = "same kind 20-60 px away"
                else:
                    k = "nothing there"
                why[k] += 1
                ex.setdefault(k, []).append(r["n"])
        print(f"{a.cap}: {x} sighted confirmed records not found in {y}: {sum(why.values())} of {tot}")
        for k, v in why.most_common():
            print(f"   {v:6d}  {k}; longest stretches (first n, last n, frames): {runs_of(ex[k], 2)[:5]}")


if __name__ == "__main__":
    main()
