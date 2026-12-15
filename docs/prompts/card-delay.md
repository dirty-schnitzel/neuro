# The delay of playing through the card and the Arduino (2026-12-15; before PLAN-card-perception step 1)

The user plays the second PC from this one: `neuro forward --arduino COM8` for the keys, ffplay on the MS2130 for the
picture. "Noticeable delay (still playable)"; with the recording's own preview "horrible latency wise, even worse than just
ffplay". The session finds where the time goes and what can be cut. Opus, medium, in the worktree `card-p1`.

```text
Investigate the delay of playing the second PC from this one, and whether it can be cut. You are in the worktree
.claude/worktrees/card-p1, branch card-p1. Python = C:\Users\Yoav\dev\neuro\.venv\Scripts\python.exe, run from here.
Read docs/prompts/card-delay.md, PLAN-second-pc.md (row P4, the stop rules, P1's findings), docs/arduino.md (the board, "Timing",
the user's own keys), the docstrings of neuro/forward.py and neuro/leonardo.py, tools/hw/p1_grab.py, and finding 6 of
PLAN-card-perception.md.

The chain: a key on this PC -> forward's hook -> COM8 -> the board -> its 8 ms USB poll -> the second PC (very old) -> HDMI
-> the MS2130 -> USB -> the viewer -> this PC's screen. Known, on this PC, without forward's hook: command -> Windows sees
the key 5.3 ms median, 9.0 max. Nothing else is measured. The user's viewer:
ffplay -hide_banner -nostats -loglevel error -f dshow -pixel_format yuyv422 -video_size 1920x1080 -framerate 60
-rtbufsize 200M -fflags nobuffer -flags low_delay -framedrop -i video="USB3 Video"

1. Measure, p50 / p90 / max and n for each, all on one clock (perf_counter):
   a. the hook -> the board's answer;
   b. key -> the first card frame that shows it: 200 presses into Notepad on the second PC, at random moments;
   c. key -> this PC's screen shows it, the same presses, for the user's ffplay command (grab this PC's screen; say what
      the grab itself adds). ffplay and our own reader cannot hold the card at the same time: b and c are separate runs;
   d. in the game: the user jumps about 100 times by hand through the forwarding, press -> the first take-off frame on the card.
      On this PC that gap is 49 ms at p50 (PLAN-second-pc, P4).
2. Say which part holds the time, then try what can be cut on this PC only: leaner ffplay options, ffmpeg's library
   (PyAV) with a window that shows the newest frame only. PyAV may be installed in .venv (the user's OK; pin it in
   requirements.txt); ask before any other package. Measure each as in c. A viewer prototype stays in tools/hw/.
   Also try the recording case: a lossless file written while the window shows the newest frame. Its bar: no slower than
   the user's ffplay at p50 and p90.
3. The board: say what a 1 ms poll instead of 8 would save, from the numbers. Do not change or flash the firmware: the 8 ms
   is the user's choice (the receiver's own value).
4. The second PC: nothing is installed or run there. List what the user could change by hand there if b shows the time is there.

Rules: build nothing in neuro/; tools in tools/hw/, outputs in F:\dev\maple-corpus\work\second-pc\delay\. Never start or stop the
user's ffplay or `neuro forward` yourself: ask (your tool needs COM8 and the card free). Keys are sent only on the user's
word, with Notepad in front on the second PC, and every run ends with release-all; nothing is sent while the user's hands
are on it. Prepare everything first, then ask for the user's time at once (about 20 minutes). No timing number while
another session computes: wait for the plan manager's all-clear, which the user passes on.

Stop and say so if the delay key -> picture is over 150 ms at p90 or its spread over 30 ms (PLAN-second-pc, stop rule 2).
End: the table of parts, the command or tool the user should play with from now on, and each remaining saving in ms. Write
it into PLAN-second-pc.md under "Findings", as P4. Do not edit PLAN-card-perception.md or HANDOFF.md (the plan manager
works on them in this same folder); commit only your own files, by name, and push on card-p1.
```
