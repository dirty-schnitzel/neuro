"""One table of question 3's runs (the JSON files ui_web.py / ui_qt.py wrote in ...\\dashboard-plan\\ui)."""
import json
from pathlib import Path

OUT = Path(r"F:\dev\maple-corpus\work\dashboard-plan\ui")


def mon(m, g):
    s = m.get(g, {})
    return (f"{g}: cpu p50 {s.get('cpu_p50')} max {s.get('cpu_max')} mean {s.get('cpu_mean')} (n {s.get('n')}) "
            f"rss {s.get('rss_mb_last')} MB private {s.get('private_mb_last')} MB procs {s.get('procs')}")


for f in sorted(OUT.glob("web_*_dpr1.json")) + [OUT / "qt.json"]:
    if not f.exists() or f.name.endswith("_mon.json"):
        continue
    r = json.loads(f.read_text(encoding="utf-8"))
    print("==", f.name)
    for k in ("encode_ms", "jpeg_kb", "achieved_fps_after_5s", "page_drawn_fps_per_s", "paint_fps_per_s_after_5s",
              "paint_ms", "tick_gap_ms", "late", "state_calls_per_s", "page", "frames_mb"):
        if k in r:
            print(" ", k, r[k])
    m = r["monitor"]
    for g in m:
        if g == "machine_pct":
            print("  machine % of all cores:", {k: m[g][k] for k in ("cpu_p50", "cpu_max", "cpu_mean")})
        else:
            print("  " + mon(m, g))
