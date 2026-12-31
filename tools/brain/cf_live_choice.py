"""WHAT THE BRAIN KNEW for every jump-shot of SW, hit or not: the look it was chosen on, every option's touch / V / habit, and why the touch came.

    python tools/brain/cf_live_choice.py        -> careful/live/choice.txt, choice.json

CHOICE    the last look with a `jump_shot` / `back_shot` choice at or before the attack key (0.02 s slack, 1.2 s back) whose name is the log's kind and side
x_end     where the brain thought the shot ends; xr = where we landed (a hit in the air: the contact)
NEAR      real gap under 30 px to a body that survives this star (not dying within 0.95 s of the key)
WHY of a near landing or a hit  (h = the mob's half, pad 30 px = config touch_land_px)
  priced    touch >= 1 at the choice
  blows     touch 0, and the mob, where it stood or walked on by 0.9 s, was within 30 px of x_end: the brain took it for dead by the stars in flight + this one
  moved     the mob elsewhere than walked on; our landing as planned     ours = our landing > 30 px from x_end, the mob as walked on     both = neither alone
  unseen    the mob was not in the brain's list at the choice
"""
import bisect
import collections
import json

import cf_live_table as T
import cf_live_lib as V
import numpy as np

import cf_bot_shots as SH

B = V.B
NAMES = {"moving jump-shot": "moving", "jump-shot in place": "in place", "backward jump-shot": "backward"}


def records(z):
    """every combat choice whose chosen option is a jump-shot: (t, row index, option)"""
    out = []
    for k, r in enumerate(z.R):
        for c in r["ch"] or []:
            if c.get("goal") == "combat" and c.get("chosen") and "jump-shot" in c["chosen"]:
                o = next((o for o in r["opts"] or [] if o["name"] == c["chosen"]), None)
                if o:
                    out.append((r["t"], k, o))
    return out


def attach(z, Q):
    rec = records(z)
    ts = [r[0] for r in rec]
    n = 0
    for q in Q:
        nm = f"{q['asked']} {'right' if q['side'] > 0 else 'left'}"
        j = bisect.bisect_right(ts, q["t"] + 0.02) - 1
        while j >= 0 and q["t"] - ts[j] < 1.2 and rec[j][2]["name"] != nm:
            j -= 1
        if j < 0 or q["t"] - ts[j] >= 1.2:
            continue
        n += 1
        t, k, o = rec[j]
        r = z.R[k]
        q.update(tdec=t, k=k, o=o, opts=[p for p in r["opts"] if p.get("p") is not None], rho=r["rho"])
        q["why"] = why(z, q, r)
    print("shots", len(Q), "with their choice", n)
    return Q


def floor_ends(z, i):
    f = z.fl[i]
    return z.ends(int(f)) if f >= 0 else (-1e9, 1e9)


def why(z, q, r):
    m1 = q["hm"] if q.get("hm") else q["gm"] if q["g"] < 30 else None
    if m1 is None:
        return None
    o = q["o"]
    if (o.get("touch") or 0) >= 1:
        return "priced"
    m0 = next((m for m in r["mobs"] if m[0] == m1[0]), None)
    if m0 is None:
        return "unseen"
    h = m1[4]
    j = z.at(r["t"])
    v = next((m[6] for m in z.mobs[j] if m[0] == m1[0]), 0.0)
    walked = m0[2] + v * min(0.9, q["t1"] - r["t"])
    q["walked"], q["m0x"], q["m1x"] = walked, m0[2], m1[2]
    gap = lambda x, me: max(0.0, abs(x - me) - h)  # noqa: E731
    if min(gap(walked, o["x_end"]), gap(m0[2], o["x_end"])) <= 30:
        return "blows"
    a, b = gap(m1[2], o["x_end"]) <= 30, gap(walked, q["xr"]) <= 30
    return "moved" if a and not b else "ours" if b and not a else "both"


def main():
    out = []

    def pr(*a):
        print(*a, flush=True)
        out.append(" ".join(str(v) for v in a))
    z = T.load("SW")
    z, Q = SH.shots("SW")
    hit_by = {}
    for q in Q:
        if q["hit"]:
            h = next(h for h in z.hits if h["t"] == q["ht"])
            q["n"] = h["n"]
            hit_by[h["n"]] = q
            j = z.at(h["t"])
            q["hm"] = next((m for i in range(j, max(0, j - 12), -1) for m in z.mobs[i] if m[0] == h["mob"]), None)
    attach(z, Q)
    pr("each air hit: #n t eye | asked, turn, go (real sideways speed), chosen s before the contact | x at choice -> x_end meant, landed | the mob then -> at the hit | touch, p, V, habit | the other options (name touch V p)")
    for h in z.hits:
        q = hit_by.get(h["n"])
        if q is None:
            continue
        o = q.get("o")
        if o is None:
            pr(f"#{h['n']} {h['t']:.2f} {h['eye']} asked {q['asked']} NO RECORD")
            continue
        pr(f"#{h['n']:2} {h['t']:7.2f} {h['eye']}/{h['ewho']} fl {h['fl']:3} {'L' if h['ekind'] == 29 else 'N'}{h['mob']}{'=target' if o['target'] == h['mob'] else ''} | {o['name']}{' TURN' if o.get('turn') else ''} {'travels' if q['go'] else 'stays'} v {q['v']:.0f} dec {h['t'] - q['tdec']:.2f}s | "
           f"take-off {q['x0']:.0f} x_end {o['x_end']:.0f} landed {q['xr']:.0f} | mob {q.get('m0x') and round(q['m0x'])} walked {q.get('walked') and round(q['walked'])} hit {q['hm'] and round(q['hm'][2])} | {q['why']} touch {o['touch']} p {o['p']:.2f} V {o['V']:.0f} blows {o.get('blows')} | "
           + "; ".join(f"{p['name']} {p.get('touch')} {p['V']:.0f} {p['p']:.2f}" for p in q["opts"] if p["name"] != o["name"]))
    R = [q for q in Q if q.get("o")]
    pr("\nall shots by the asked kind: n, really travelled, |landed - x_end| p50/90, touch priced, hits")
    for nm in NAMES:
        for turn in (False, True):
            v = [q for q in R if q["asked"] == nm and bool(q["o"].get("turn")) == turn]
            if not v:
                continue
            e = [abs(q["xr"] - q["o"]["x_end"]) for q in v if not q["hit"]]
            pr(f"  {nm:20} {'turning' if turn else 'as faced':9} n {len(v):4} travelled {sum(q['go'] for q in v):4} error {np.round(np.percentile(e, [50, 90]))} touch priced {sum((q['o']['touch'] or 0) >= 1 for q in v):3} hits {sum(q['hit'] for q in v):3} ({sum(q['hit'] for q in v) / len(v):.0%}); without a touch priced {sum(q['hit'] for q in v if not q['o']['touch'])} of {sum(not q['o']['touch'] for q in v)}")
    pr("\ntouch priced x hit:")
    for a, nm in ((True, "touch priced"), (False, "no touch priced")):
        v = [q for q in R if ((q["o"]["touch"] or 0) >= 1) == a]
        pr(f"  {nm}: {len(v)} shots, hits {sum(q['hit'] for q in v)} ({sum(q['hit'] for q in v) / len(v):.0%}), really under 30 px {sum(q['g'] < 30 for q in v)}")
    W = [q for q in R if q["hit"] or q["g"] < 30]
    c = collections.Counter(q["why"] for q in W)
    pr("why, all near landings and hits:", {k: f"{v} ({sum(q['hit'] for q in W if q['why'] == k)} hit)" for k, v in c.most_common()})
    # what else was on offer when a touch was priced and taken
    P = [q for q in R if (q["o"]["touch"] or 0) >= 1]
    shot = lambda p: "shot" in p["name"]  # noqa: E731
    pr("\npriced and taken:", len(P), "hits", sum(q["hit"] for q in P))
    sets = dict(a_shot_without=lambda q: any(shot(p) and not p.get("touch") for p in q["opts"]), a_ground_shot_without=lambda q: any("ground" in p["name"] and not p.get("touch") for p in q["opts"]),
                a_step_or_cross_without=lambda q: any(p["name"].split()[0] in ("step", "cross", "approach") and not p.get("touch") for p in q["opts"]), linger=lambda q: any(p["name"] in ("linger", "wait") for p in q["opts"]))
    for nm, f in sets.items():
        pr(f"  {nm}: {sum(f(q) for q in P)} of {len(P)}; among the hits {sum(f(q) for q in P if q['hit'])} of {sum(q['hit'] for q in P)}")
    pr("  only touching options, no linger / step:", sum(not any(f(q) for f in sets.values()) for q in P))
    pr("  p it was drawn with p10/50/90", np.round(np.percentile([q["o"]["p"] for q in P], [10, 50, 90]), 2))
    (V.LIVE_DIR / "choice.txt").write_text("\n".join(out), encoding="utf-8")
    (V.LIVE_DIR / "choice.json").write_text(json.dumps(Q, default=lambda q: q.item() if hasattr(q, "item") else str(q)), encoding="utf-8")


if __name__ == "__main__":
    main()
