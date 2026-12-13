"""PLAN-utility 2b-0 (3b): AT WHICH MOMENT, FROM WHICH POINT - meowdb's band (and shape A) judged with our feet and the
mobs taken at the key-down + o, for o from -0.10 to +0.30 s, per source / capture / shot kind; and the floor we left.

    python tools/brain/star_moment.py      -> OUT/moment.txt

Counts: hits called hit / hits; overs explained / overs (star_eval's definitions). The pairs' captures each have their
own key-to-picture offset (HANDOFF open items: 0.013 / 0.035 / 0.080 s), so each capture is shown alone.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import star_eval as E  # noqa: E402
import star_fit as F  # noqa: E402
import star_lib as S  # noqa: E402

MOM = (-0.10, -0.05, -0.033, -0.017, 0.0, 0.017, 0.033, 0.05, 0.067, 0.083, 0.10, 0.125, 0.15, 0.20, 0.25, 0.30)


def jump(c):
    k = c.get("kind") or ""
    return k.startswith("jump") and k != "jump no take-off"


def main():
    cases = E.load()
    groups = {"rec jump-shots": [c for c in cases["rec"] if jump(c)],
              "rec from the ground": [c for c in cases["rec"] if not jump(c)]}
    for n in ("JJ2", "M1", "M2", "M3", "REF"):
        groups[f"pairs {n}"] = [c for c in cases["pairs"] if c["cap"] == n]
    groups["bot frames, jump-shots"] = [c for c in cases["bot"] if c["frames"] and jump(c)]
    groups["bot frames, ground/held"] = [c for c in cases["bot"] if c["frames"] and not jump(c)]
    lines = ["2b-0 (3b) THE MOMENT (star_moment.py): hits called hit / hits ; overs explained / overs. 'rel' = our feet "
             "at the moment, 'floor' = the floor we left (x and mobs at the moment)"]
    for gname, cs in groups.items():
        lines.append(f"=== {gname} ({len(cs)} casts)")
        for ref in ("rel", "floor"):
            for o in MOM:
                if ref == "floor" and o not in (0.0, 0.125):
                    continue
                fs = F.Fast(cs, o, ref)
                if fs.st.n == 0:
                    continue
                row = []
                for nme, ins in (("A", S.shape_a(fs.st.a)), ("meowdb", S.shape_b(fs.st.a, S.MEOW)),
                                 ("meowdb-step", S.shape_b(fs.st.a, S.MEOW_STEP))):
                    t, a = fs.judge(ins)
                    h = fs.st.hit
                    row.append(f"{nme} {int(t[h].sum())}/{int(h.sum())} ; {int((~a[~h]).sum())}/{int((~h).sum())}")
                lines.append(f"  {ref:5s} o {o:+.3f}: " + " | ".join(row))
    (S.OUT / "moment.txt").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
