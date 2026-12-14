"""What it costs to record, per tick, WHY NO SHOT is offered at each mob the brain knows (dashboard plan, the
"Why no shot" widget).

usage: python tools/dash/data/why_no_shot.py [--code DIR] [--spec JJ2:1] --out JSON

The real utility brain (its code from DIR: by default the `git archive` of utility-build at 5932bcc - the files
combat.py / situation.py / tiers.py are byte-identical at 378be5b) is driven over a capture's kept replay by the
open-loop harness tools/brain/replay_combat.replay (the user's keys as ours, 30 ticks a second, no GPU), twice:
  A  the brain as it is (Utility.step's own cost per tick: brain.ms)
  B  Combat._shots replaced by `shots_why` below: the SAME code line for line, plus a note at every `continue` /
     target choice of the mob it concerns -> Combat._why {mob id: [[code, kind, side, a, b], ...]}. After every step,
     `classify` (timed alone) gives every known mob with no shot offered its reasons: the notes, or - a mob in no box
     the shots read - where its body sits against the star's band (the band's own numbers), and json.dumps (timed).
The codes (a, b = the numbers that explain it; dx / dy in px, + = in front / lower than the reference feet):
  unseen     the tracker holds it, not seen on this frame (no box takes it: situation.py `alive`)
  dying      its state is dying (no box takes it)
  near       its body ends before the band's start (a = how far its far edge is, b = the start, 65 px)
  far        its body begins beyond the reach R (a = its near edge, b = R)
  above / below   in the band's span sideways, but over / under it (a = dy of its feet, b = px outside the band)
  behind     its centre is behind the x the shot is judged from, on both sides (a = dx)
  -- the notes, per shot kind (m moving, p in place, b backward, g ground, h hold) and side:
  nearer     in the box, but a nearer mob is that shot's target (a = the target's id)
  flight     in the box, our stars in flight will kill it (a = the casts it needs after them, b = stars in flight)
  turned     the target of a shot that must turn, and we already turned for it (the turn mark)
  approach   the target, but an approach to it is under way and it is not yet at the drawn distance (a = d - half,
             b = the drawn distance, px)
  punch      the target of a ground shot / hold, and a mob is inside the punch zone (a = that mob's id, b = its dx)
  room       the target of a jump that travels, and the floor ends within a hop + the margin (a = px to the end,
             b = the px needed)
  room_back  in a backward shot's box, no floor behind us for its hop (a, b as room)
  hold_side  the hold's target, the hold not offered to this side now (only kept when it is the mob's only note)
Tick states (no per-mob list): "no options" with the cause (us unseen / rope / no facts) when Combat.options
returns early. Open loop: Combat.take returns early, so the turn mark and the approach are never set here - their
codes cannot appear in this replay (they can live).
"""
import argparse
import json
import os
import sys
import time
from collections import Counter

import numpy as np

DEF_CODE = r"F:\dev\maple-corpus\work\dashboard-plan\data\code_5932bcc"


def pct(a, nd=3):
    a = np.asarray(a, float)
    if not len(a):
        return None
    return {"n": int(len(a)), "min": round(float(a.min()), nd), "p50": round(float(np.percentile(a, 50)), nd),
            "mean": round(float(a.mean()), nd), "p90": round(float(np.percentile(a, 90)), nd),
            "p99": round(float(np.percentile(a, 99)), nd), "max": round(float(a.max()), nd)}


def make_shots_why(cm):
    """Combat._shots of module `cm` (combat.py at 5932bcc, lines 478-572) with the notes added; nothing else changed."""
    Counter_, Option, value, SIDES, BANDS = cm.Counter, cm.Option, cm.value, cm.SIDES, cm.BANDS
    KIND = lambda shot: "h" if shot.held else "m" if shot.moving else "b" if shot.back else "p" if shot.jump else "g"  # noqa: E731

    def punch_who(self, s, side, x0=None):
        """_punches, returning the index of the mob in the zone (None: no punch)."""
        f, m = s.f, self.st["punch_px"]
        lo, hi = -(f.punch_back_px or 0.0) - m, (f.punch_px or 0.0) + m
        x = s.x_cast if x0 is None else x0
        out = max(hi, -lo) + abs(x - s.x_cast)
        for j in s.level:
            mx = float(s.mob_x[j])
            if lo <= (mx - x) * side <= hi:
                return int(j)
            if abs(mx - s.x_cast) > out:
                break
        return None

    def shots_why(self, s, prev, hold_side, hit=None):
        rec = hit is None                       # (_plant's look ahead is not this tick's offer)
        why = self._why = {} if rec else getattr(self, "_why", {})

        def note(j, code, kind, side, a=None, b=None):
            if rec:
                why.setdefault(int(s.mob_id[j]), []).append(
                    [code, kind, side, None if a is None else round(float(a), 1), None if b is None else round(float(b), 1)])

        f, st = s.f, self.st
        R, hop, rho = f.reach, f.hop_px or 0.0, s.rho
        g = self.gaps(f)
        mov = "m" if s.moving else "s"
        x = s.x_cast
        flying = Counter_(fl[1] for fl in self.flights) if self.trust else {}
        out = []
        for side in (-1, 1):
            turn = bool(s.facing) and side != s.facing
            side_habit = 1.0 if not s.facing else (1.0 - st["keep"] if turn else st["keep"])
            punches = None
            pwho = None
            for shot in self.shots:
                kd = KIND(shot)
                own = ("jump" if shot.jump else "ground") if turn and not (shot.back or shot.moving or shot.held) else None
                own = own if own in s.x_turn else None
                box = (s.box_back if shot.back else s.box_move if shot.moving else s.box_turn[own] if own
                       else s.box_jump if shot.jump else s.box_floor)[side]
                if not len(box):
                    continue
                if shot.back and not self._room(s, -side, f):
                    if rec:
                        end = s.floor_hi if -side > 0 else s.floor_lo
                        for j in box:
                            note(j, "room_back", kd, side, None if end is None else (end - s.x_cast) * -side,
                                 (f.hop_px or 0.0) + st["edge_px"])
                    continue
                xs = (s.x_back.get(side, x) if shot.back else s.x_move.get(side, x) if shot.moving else
                      s.x_turn[own] if own else x)
                i = left = None
                for k, j in enumerate(box):
                    j = int(j)
                    n = self._left(s, j, flying.get(int(s.mob_id[j]), 0) + (1 if hit == j else 0))
                    if n >= 1:
                        i, left = j, n
                        if rec:
                            for jj in box[k + 1:]:
                                note(jj, "nearer", kd, side, s.mob_id[j], None)
                        break
                    note(j, "flight", kd, side, n, flying.get(int(s.mob_id[j]), 0))
                if i is None:
                    continue
                mid, half = int(s.mob_id[i]), float(s.mob_half[i])
                d = abs(float(s.mob_x[i]) - xs)
                if shot.held:
                    if hold_side != side:
                        note(i, "hold_side", kd, side, hold_side, None)
                        continue
                elif turn and mid in self.turned:
                    note(i, "turned", kd, side)
                    continue
                elif self.approach is not None and self.approach[0] == mid and d - half > self.approach[1] * R:
                    note(i, "approach", kd, side, d - half, self.approach[1] * R)
                    continue
                if not shot.jump:
                    if own:
                        w = punch_who(self, s, side, xs)
                        if w is not None:
                            note(i, "punch", kd, side, s.mob_id[w], (float(s.mob_x[w]) - xs) * side)
                            continue
                    else:
                        if punches is None:
                            pwho = punch_who(self, s, side)
                            punches = pwho is not None
                        if punches:
                            note(i, "punch", kd, side, s.mob_id[pwho], (float(s.mob_x[pwho]) - x) * side)
                            continue
                if shot.jump and not shot.back:
                    if shot.moving:
                        if not self._room(s, side, f, s.x_off.get(side)):
                            end = s.floor_hi if side > 0 else s.floor_lo
                            note(i, "room", kd, side, (end - s.x_off.get(side, x)) * side, hop + st["edge_px"])
                            continue
                    elif (turn and not self._room(s, side, f)) or (s.drift and not self._room(s, s.drift, f)):
                        sd = side if (turn and not self._room(s, side, f)) else s.drift
                        end = s.floor_hi if sd > 0 else s.floor_lo
                        note(i, "room", kd, side, (end - x) * sd, hop + st["edge_px"])
                        continue
                y0 = s.floor_y - (s.rise_back if shot.back else s.rise if shot.jump else 0.0)
                p = value.chance(d, half, R, st["far_R"] * R, s.depth(i, xs, y0, side), st["band_px"])
                gain = p * self._worth(s, i, left)
                secs = (f.swing_s if shot.held else f.cycle(g["back_off"], g["back"]) if shot.back else
                        f.cycle(g["off"], g["move" if shot.moving else "stand"]) if shot.jump else f.swing_s + g["ground"])
                if turn and not shot.held:
                    secs += st["turn_s"]
                x_end = s.x_off.get(side, x) + side * hop if shot.moving else x - side * hop if shot.back else x
                saved = 0.0
                if shot.moving and f.walk_speed:
                    far = self._beyond(s, side)
                    if far is not None:
                        saved = min(hop, far[1]) / f.walk_speed
                touch = 0
                for j in s.level:
                    j = int(j)
                    if abs(float(s.mob_x[j]) - x_end) <= float(s.mob_half[j]) + st["touch_px"] and (j != i or left > 1):
                        touch += 1
                band = min(BANDS, int(d / R * BANDS))
                first = "l" if (mid in self.shot_at or hit == i or s.mob_hp[i] == s.mob_hp[i]) else "f"
                kind_habit = self.style.habit(shot.row, prev, mov, first, band)
                o = Option(f"{shot.name} {SIDES[side]}", gain + rho * (saved - st["touch_s"] * touch), secs,
                           kind_habit * side_habit,
                           data={"do": "shot", "shot": shot, "side": side, "target": mid, "i": i, "turn": turn,
                                 "gain0": gain + rho * saved, "touch": touch, "kind_habit": kind_habit,
                                 "side_habit": side_habit, "ctx": f"{prev}|{mov}|{first}|{band}"})
                out.append(o)
        for side in (-1, 1):
            mine = [o for o in out if o.data["side"] == side]
            top = max((o.data["kind_habit"] for o in mine), default=0.0)
            for o in mine:
                o.habit = o.data["side_habit"] * o.data["kind_habit"] / top if top > 0 else 0.0
        top = max((o.habit for o in out), default=0.0)
        if top > 0:
            for o in out:
                o.habit /= top
        return out

    return shots_why


def tick_state(s, c):
    """Why Combat.options returned [] (its line 605): None when it did not."""
    f = s.f
    if not c.shots:
        return "no shots"
    if not s.seen or s.x is None:
        return "us unseen"
    if s.place == "rope":
        return "rope"
    if s.floor_y is None or f.reach is None or f.band is None or not f.swing_s:
        return "no facts"
    return None


def classify(brain, band_depth):
    """-> (state, [[mob id, on our floor 0/1, [[code, kind, side, a, b], ...]], ...], offered ids) for this tick."""
    s, c = brain.situation, brain.combat
    st = tick_state(s, c)
    if st is not None:
        return st, [], ()
    offered = {o.data["target"] for o in c.opts if o.data.get("do") == "shot"}
    why = getattr(c, "_why", {})
    out = []
    f = s.f
    x0b, x1b = f.band[0], f.band[1]
    for k in range(len(s.mob_id)):
        mid = int(s.mob_id[k])
        if mid in offered:
            continue
        fl = int(int(s.mob_node[k]) == int(s.floor))
        if not s.mob_seen[k]:
            out.append([mid, fl, [["unseen", "", 0, None, None]]])
            continue
        if not s.mob_live[k]:
            out.append([mid, fl, [["dying", "", 0, None, None]]])
            continue
        nn = why.get(mid)
        if nn:
            real = [n for n in nn if n[0] != "hold_side"]
            seen, keep = set(), []
            for n in (real or nn):              # one note per (code, kind, side)
                key = (n[0], n[1], n[2])
                if key not in seen:
                    seen.add(key)
                    keep.append(n)
            out.append([mid, fl, keep])
            continue
        # in no box the shots read: where its body sits against the band, from the place each shot is judged from
        left, top, right = s.mob_body[k]
        best = None
        for side in (-1, 1):
            turn = bool(s.facing) and side != s.facing
            for jump in (False, True):
                own = ("jump" if jump else "ground") if turn else None
                xr = s.x_turn[own] if own and own in s.x_turn else s.x_cast
                y0 = s.floor_y - (s.rise if jump else 0.0)
                d = (float(s.mob_x[k]) - xr) * side
                if d < 0:
                    continue                    # the near end: its centre behind us is the other side's
                lo, hi = (d + left, d + right) if side > 0 else (d - right, d - left)
                dy = float(s.mob_y[k]) - y0
                dep = band_depth(f.band, lo, hi, dy + top, dy)
                if hi < x0b:
                    cand = (-1e9 + hi, ["near", "p" if jump else "g", side, hi, x0b])
                elif lo > x1b:
                    cand = (-1e9 - lo, ["far", "p" if jump else "g", side, lo, x1b])
                else:
                    x_up, half_, widen = f.band[2], f.band[3], f.band[4]
                    h = half_ + widen * (min(hi, x1b) - x0b)
                    code = "above" if dy + x_up + h < 0 else "below"
                    cand = (dep, [code, "p" if jump else "g", side, dy, -dep])
                if best is None or cand[0] > best[0]:
                    best = cand
        if best is None:
            out.append([mid, fl, [["behind", "", 0, round(float(s.mob_x[k]) - s.x_cast, 1), None]]])
        else:
            n = best[1]
            out.append([mid, fl, [[n[0], n[1], n[2], round(float(n[3]), 1), round(float(n[4]), 1)]]])
    return None, out, offered


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--code", default=DEF_CODE)
    ap.add_argument("--spec", default="JJ2:1")
    ap.add_argument("--out", required=True)
    ap.add_argument("--examples", type=int, default=40)
    a = ap.parse_args()
    sys.path.insert(0, a.code)
    sys.path.insert(0, os.path.join(a.code, "tools", "brain"))
    import replay_combat as rc
    from neuro.brain.utility import combat as cm
    from neuro.brain.utility import style as styles
    from neuro.brain.utility.situation import band_depth

    style = styles.load("user")
    hands = rc.hands_lib()

    # ---- pass A: the brain as it is
    t0 = time.perf_counter()
    brainA = rc.replay(a.spec, style, hands, lambda t, b: None)
    took_a = time.perf_counter() - t0
    offersA = []

    # ---- pass B: the notes inside _shots, the classification + JSON after the step
    orig = cm.Combat._shots
    cm.Combat._shots = make_shots_why(cm)
    pc = time.perf_counter
    cls_us, dump_us, nbytes, nmobs, nwhy = [], [], [], [], []
    states = Counter()
    code_any, code_first, combos, kinds_of = Counter(), Counter(), Counter(), Counter()
    mobticks = 0
    from collections import defaultdict
    floor_by = defaultdict(lambda: [0, 0])
    examples = []
    same_opts = []

    def on_tick(t, brain):
        nonlocal mobticks
        if brain.situation is None or not brain.log or brain.log.get("stop"):
            return
        q0 = pc()
        st, rows, offered = classify(brain, band_depth)
        q1 = pc()
        js = json.dumps({"state": st, "why": rows}, separators=(",", ":"))
        q2 = pc()
        cls_us.append(1e6 * (q1 - q0))
        dump_us.append(1e6 * (q2 - q1))
        nbytes.append(len(js))
        nmobs.append(len(brain.situation.mob_id))
        nwhy.append(len(rows))
        same_opts.append(tuple(o.name for o in brain.combat.opts))
        states[st or "options"] += 1
        for mid, fl, notes in rows:
            mobticks += 1
            floor_by[notes[0][0]][fl] += 1
            codes = sorted({n[0] for n in notes})
            for cd in codes:
                code_any[cd] += 1
            code_first[notes[0][0]] += 1
            combos["+".join(codes)] += 1
            for n in notes:
                kinds_of[f"{n[0]}:{n[1]}"] += 1
        if rows and len(examples) < a.examples and int(t * 30) % 300 == 0:
            examples.append({"t": round(t, 3), "x_cast": round(brain.situation.x_cast, 1),
                             "facing": brain.situation.facing, "offered": sorted(offered), "why": rows})

    t0 = time.perf_counter()
    brainB = rc.replay(a.spec, style, hands, on_tick)
    took_b = time.perf_counter() - t0
    cm.Combat._shots = orig

    # the instrumented copy must offer exactly what the original offers: pass A again, options compared
    optsA = []
    rc.replay(a.spec, style, hands, lambda t, b: optsA.append(tuple(o.name for o in b.combat.opts))
              if b.situation is not None and b.log and not b.log.get("stop") else None)
    identical = optsA == same_opts

    msA, msB = np.asarray(brainA.ms), np.asarray(brainB.ms)
    n = min(len(msA), len(msB))
    diff_us = 1000 * (msB[:n] - msA[:n])
    tot = max(mobticks, 1)
    out = {
        "code": a.code, "spec": a.spec, "ticks": int(len(msA)), "took_s": [round(took_a, 1), round(took_b, 1)],
        "offers_identical_to_original": identical, "ticks_compared": len(optsA),
        "step_ms_passA": pct(msA, 4), "step_ms_passB_with_notes": pct(msB, 4),
        "step_diff_us_B_minus_A_paired": pct(diff_us, 2),
        "classify_us": pct(cls_us, 2), "json_dumps_us": pct(dump_us, 2),
        "classify_plus_dump_us": pct(np.asarray(cls_us) + np.asarray(dump_us), 2),
        "bytes_compact": pct(nbytes, 1), "mobs_known_per_tick": pct(nmobs, 1), "mobs_no_shot_per_tick": pct(nwhy, 1),
        "tick_states": dict(states), "mob_ticks_no_shot": mobticks,
        "share_any_code": {k: round(v / tot, 4) for k, v in code_any.most_common()},
        "share_first_code": {k: round(v / tot, 4) for k, v in code_first.most_common()},
        "combos_top": {k: [v, round(v / tot, 4)] for k, v in combos.most_common(25)},
        "notes_by_code_kind": dict(kinds_of.most_common()),
        "first_code_by_floor_other_ours": {k: v for k, v in floor_by.items()},
        "examples": examples,
    }
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "examples"}, indent=1))


if __name__ == "__main__":
    main()
