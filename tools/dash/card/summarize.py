"""One table from feed_bench.py's logs (out\\log_*.txt hold each run's printed summary JSON)."""
import json
import sys
from pathlib import Path

out = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / "out")
for f in sorted(out.glob("log_*.txt")):
    txt = f.read_text(encoding="utf-8", errors="replace")
    i = txt.find("{")
    try:
        s = json.loads(txt[i:])
    except Exception as e:
        print(f.name, "unparsed", e, txt[:300])
        continue
    if "error" in s:
        print(f.name, "ERROR", s["error"], s.get("ffmpeg_log"))
        continue
    g, c, d, td = s["gap_ms"], s["cpu"], s["dec_or_read_ms"], s["thumb_diff"]
    ld = [x for x in c["machine_busy_pct_5s_samples"] if x is not None]
    print(f"{f.stem[4:]:28s} n={s['frames']:5d} fps={s['fps']:6.2f} gap ms p1/p50/p99/max="
          f"{g['p1']}/{g['p50']}/{g['p99']}/{g['max']} >25:{g['n_over_25']} >50:{g['n_over_50']} <8:{g['n_under_8']} "
          f"exact_rep={s['exact_repeats']} thumb<0.05={td['n_lt_0.05']} thumb_p50={td['p50']} "
          f"dec/read ms p50/p99/max={d['p50']}/{d['p99']}/{d['max']} "
          f"cpu py={c['python_s']}s ff={c['ffmpeg_s']}s path={c['path_pct_of_one_core']}%core "
          f"({c['path_pct_of_machine']}% of {c['logical_cpus']}) machine={c['machine_busy_pct_whole_run']}% "
          f"[{min(ld) if ld else '-'}-{max(ld) if ld else '-'}] bad={s.get('bad_packets')} got={s.get('got')} "
          f"fflog={len(s.get('ffmpeg_log', []))}")
