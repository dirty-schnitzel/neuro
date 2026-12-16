"""A data pack for a dashboard mock-up from one decision tick of a utility hunt (dashboard plan, question 4).

usage: python tools/dash/data/mock_pack.py RUN_DIR N --out DIR
  then: python tools/data/unpack.py RUN_DIR <the tick's frame name> --out DIR   (frame.png; this script renames it)

Writes into DIR: tick.json (the whole ticks.jsonl record of tick N), u.json (its timings.u), log_tail.txt (the
last 20 lines of RUN_DIR/log.txt at or before the tick's obs.t - the log and obs.t share the hunt's clock: seconds
since the hunt's t0), status.json (a status line's values, each with where it came from), u_series.json (every
goal's G, the active goal and the Combat choice for the 300 ticks before tick N and N itself).
"""
import json
import os
import re
import sys


def main():
    run, n, out = sys.argv[1], int(sys.argv[2]), sys.argv[sys.argv.index("--out") + 1]
    os.makedirs(out, exist_ok=True)
    recs = []
    with open(os.path.join(run, "ticks.jsonl"), "rb") as f:
        for raw in f:
            r = json.loads(raw)
            if n - 300 <= r["n"] <= n:
                recs.append(r)
            if r["n"] > n:
                break
    tick = recs[-1]
    assert tick["n"] == n
    u = tick["timings"]["u"]
    t = tick["obs"]["t"]
    with open(os.path.join(out, "tick.json"), "w", encoding="utf-8") as f:
        json.dump(tick, f, indent=1)
    with open(os.path.join(out, "u.json"), "w", encoding="utf-8") as f:
        json.dump(u, f, indent=1)
    lines, head = [], {}
    with open(os.path.join(run, "log.txt"), encoding="utf-8", errors="replace") as f:
        for line in f:
            m = re.match(r"\s*(\d+\.\d+)s (.*)", line)
            if m and float(m.group(1)) <= t:
                lines.append(line.rstrip("\n"))
                msg = m.group(2)
                if msg.startswith("character "):
                    head.setdefault("character", msg.split()[1].rstrip(":"))
                mm = re.match(r"map recognised: (\d+) (.*), score", msg)
                if mm:
                    head["map"] = (int(mm.group(1)), mm.group(2))
    with open(os.path.join(out, "log_tail.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines[-20:]) + "\n")
    o, tm = tick["obs"], tick["timings"]
    status = {
        "map": {"value": head.get("map"), "from": "log.txt 'map recognised:' line (no map field in the tick record)"},
        "character": {"value": head.get("character"), "from": "log.txt 'character NAME (...toml)' line (not in the tick)"},
        "hp": {"value": [o["hp_now"], o["hp_max"]], "from": "obs.hp_now / obs.hp_max (also facts.hp)"},
        "mp": {"value": [o["mp_now"], o["mp_max"]], "from": "obs.mp_now / obs.mp_max (also facts.mp)"},
        "exp_points": {"value": o["exp_points"], "from": "obs.exp_points (the HUD's EXP points; no %, no level in the record)"},
        "position_map_px": {"value": tm["track"]["us"][:2], "from": "timings.track.us [x, y] (the Situation's; obs.me_map is the old Perceiver's)"},
        "place_facing": {"value": tm["track"]["us"][2:], "from": "timings.track.us [place, facing -1/+1]"},
        "node": {"value": None, "from": "not in the record (the Situation's floor; obs.platform is null under the tracker)"},
        "active_goal": {"value": u["fg"], "from": "timings.u.fg (mode = '%s')" % tick["mode"]},
        "rho_exp_s": {"value": u["rho"], "from": "timings.u.rho"},
        "tick_ms": {"value": tm["total_ms"], "from": "timings.total_ms (grab %s + perceive %s + brain %s ms)"
                    % (tm["grab_ms"], tm["perceive_ms"], tm["brain_ms"])},
        "brain_ms": {"value": u["ms"], "from": "timings.u.ms (the Situation + both tiers)"},
        "run_time_s": {"value": round(t, 2), "from": "obs.t (s since the hunt's t0; the log's clock)"},
        "mobs_tracked": {"value": len(tm["track"]["mobs"]), "from": "len(timings.track.mobs)"},
        "keys_down": {"value": tm["down"], "from": "timings.down (held: timings.held)"},
    }
    with open(os.path.join(out, "status.json"), "w", encoding="utf-8") as f:
        json.dump(status, f, indent=1)
    series = []
    for r in recs:
        uu = r["timings"].get("u") or {}
        cc = next((c for c in uu.get("choices") or () if c["goal"] == "combat"), None)
        series.append({"n": r["n"], "t": round(r["obs"]["t"], 4), "fg": uu.get("fg"),
                       "G": {g: row.get("G") for g, row in (uu.get("goals") or {}).items()},
                       "best": {g: row.get("best") for g, row in (uu.get("goals") or {}).items()},
                       "combat_chosen": None if cc is None else cc["chosen"]})
    with open(os.path.join(out, "u_series.json"), "w", encoding="utf-8") as f:
        json.dump(series, f, indent=1)
    print("tick", n, "t", round(t, 2), "frame", tick["frame"], "series", len(series))


if __name__ == "__main__":
    main()
