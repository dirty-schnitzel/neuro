"""After hook_read.py: (1) B's looks pooled by key rate (0 / 3 / 10 presses a second; tick_ms from the run's ticks.jsonl,
looks of a lost tag = parts.self_wide > 0), (2) per DIR the keys whose hook call came after SendInput had returned (Windows
gave up waiting for the hook: the key went on to this PC unswallowed) and every key over 20 ms, (3) keys never seen and
how long before / after the bot's end they were sent.

    python tools/card_hunt/hook_extra.py        -> F:\\dev\\maple-corpus\\work\\card-hunt-plan\\hook\\hook_summary.json
"""
import glob
import json
from pathlib import Path

import numpy as np

H = Path(r"F:\dev\maple-corpus\work\card-hunt-plan\hook")


def match(b, i):
    seen, by, j = b["seen"], {}, 0
    for k, e in enumerate(i["events"]):
        for jj in range(j, min(j + 50, len(seen))):
            if seen[jj][2] == e[0] % 250 + 1 and bool(seen[jj][3]) == bool(e[1]):
                by[k], j = seen[jj], jj + 1
                break
    return by


def main():
    out = {"speed_B": {}, "slow": {}, "reads": {}}
    b = json.loads((H / "B" / "bot.json").read_text(encoding="utf-8"))
    i = json.loads((H / "B" / "inject.json").read_text(encoding="utf-8"))
    run = np.array(max(b["looks"].values(), key=len), dtype=np.int64)
    rows = [json.loads(x) for x in open(glob.glob(str(H / "B" / "runs" / "*" / "ticks.jsonl"))[0], encoding="utf-8")]
    tk = np.array([r["timings"]["tick_ms"] for r in rows])
    lost = np.array([r["timings"]["parts"].get("self_wide", 0) > 0 for r in rows])
    for rate in (0.0, 3.0, 10.0):
        m, secs = np.zeros(len(run), bool), 0.0
        for rt, b0, b1 in i["blocks"]:
            if rt == rate:
                m |= (run[:, 0] >= b0) & (run[:, 0] < b1)
                secs += (b1 - b0) / 1e9
        t, tl = tk[m], tk[m & ~lost]
        out["speed_B"][f"{rate:g}"] = {"looks": int(m.sum()), "seconds": round(secs, 1), "looks_per_s": round(m.sum() / secs, 2),
                                      "tick_p50_p90_p99_max": [round(float(x), 2) for x in np.percentile(t, (50, 90, 99, 100))],
                                      "over_33": int((t > 33.3).sum()), "lost_tag_looks": int((m & lost).sum()),
                                      "without_lost_tag_p50_p99_max": [round(float(x), 2) for x in np.percentile(tl, (50, 99, 100))],
                                      "without_lost_tag_over_33": int((tl > 33.3).sum())}
    for d in ["A", "B", "C1", "C2", "C3", "C4", "C5", "try_C"]:
        b = json.loads((H / d / "bot.json").read_text(encoding="utf-8"))
        i = json.loads((H / d / "inject.json").read_text(encoding="utf-8"))
        by, t0 = match(b, i), b["t_start"]
        ev = i["events"]
        out["slow"][d] = {
            "sent": len(ev), "seen": len(by),
            "over_20ms": [{"at_ms": round((e[2] - t0) / 1e6), "d1_ms": round((by[k][0] - e[2]) / 1e6, 1),
                           "sendinput_returned_ms": round((e[3] - e[2]) / 1e6, 1)}
                          for k, e in enumerate(ev) if k in by and by[k][0] - e[2] > 20e6],
            "hook_after_sendinput_returned": sum(1 for k, e in enumerate(ev) if k in by and by[k][0] > e[3]),
            "never_seen_ms_before_bot_end": [round((b["t_end"] - e[2]) / 1e6) for k, e in enumerate(ev) if k not in by],
            "perceiver_marks": [[round((m[1] - t0) / 1e6), round((m[2] - m[1]) / 1e6)] for m in b["marks"] if m[0] == "perceiver"]}
    for f in ("read_A.json", "read_B.json", "read_C.json", "gil.json"):
        p = H / f
        if p.exists():
            out["reads"][f] = json.loads(p.read_text(encoding="utf-8"))
    (H / "hook_summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({"speed_B": out["speed_B"], "slow": {k: {x: v[x] for x in ("sent", "seen", "hook_after_sendinput_returned",
                                                                                 "never_seen_ms_before_bot_end")}
                                                          for k, v in out["slow"].items()}}, indent=1))


if __name__ == "__main__":
    main()
