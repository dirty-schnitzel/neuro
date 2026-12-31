# PLAN-second-pc - PROPOSED 2026-11-29 (rewritten the same day as a prototype plan)

**2026-12-08 (the user): the hold on PLAN-motor is lifted.** "arduino work is done, challenge server initial phase
passed - we can now focus on humanlike behavior using the current arduino infrastructure, the keys setup (usb to ttl
to arduino, 8ms grid) is good enough to proceed and doesn't require more work for now." PLAN-motor (amended
2026-12-06, "The key path") and PLAN-utility start now, on this PC through the board (branch `motor-build`). The
link's and the key grid's numbers (this plan's P2, P3) are in `docs/arduino.md` and PLAN-motor's measurement 5, not
under "Findings" here. Left of this plan: the picture tests (P1, P4-P7). They wait for the MS2130 (on its way; the
card on hand is the MS2109: stop rule 1). The bank is not re-recorded for the card: it stays the exact reference
that card footage is graded against (PLAN-card-perception, "Simulated footage").

**The user's decision (2026-11-29), as it stood until 2026-12-08:** PLAN-motor is held. A second-PC prototype with the challenge server comes
first - live tests of the picture's quality, the frame delay, the key delay and the key grid, and more - and
PLAN-motor is re-evaluated against what is found. This plan takes precedence.

The private-server security challenge ("my friend's server": pass its server-side humanness checks and its Lie
Detectors) is played on a second PC that carries **no software of ours** (the user: "only human emulation"). This
PC sees it through an HDMI capture card and drives it through an Arduino Leonardo that the second PC sees as a
USB keyboard and mouse. **The whole of neuro is to run through this path** (the user), not only the Lie
Detector solver - so the card's picture must carry today's perception, or the plan stops there with numbers.

**This plan measures; it builds nothing in `neuro/`.** Its tools live in `tools/hw/`, its firmware in
`firmware/leonardo_hid/`, its outputs in `F:\dev\maple-corpus\work\second-pc\`. It ends with a report and a list
of changes for PLAN-motor. The real capture source and the real sender are built after that re-evaluation.

## The setup
```
 THIS PC (neuro)                                   SECOND PC (challenge client [+ server])
   capture card (USB)  <-------- HDMI ----------------  graphics output, 1920x1080 @ 60, RGB full range
   USB-to-TTL adapter  -- TX/RX/GND --> Leonardo pins 0/1 (Serial1);  Leonardo USB --> a USB port (HID)
```
- **Hardware (the user's):** an HDMI capture card (AliExpress), an Arduino Leonardo, a USB-to-TTL adapter, cables.
- **The second PC, set by hand once:** the game windowed at 1366x768 on a 1920x1080 desktop at 100 % scale, always
  in front; "Enhance pointer precision" off; the keyboard's repeat delay and rate as on this PC; the game's
  graphics settings as `.claude/rules/perception.md`. No network beyond what the challenge server needs.
- **Wiring:** adapter TX -> Leonardo pin 0 (RX1), adapter RX <- pin 1 (TX1), GND - GND. **VCC not connected** (the
  Leonardo is powered by the second PC). The Leonardo's TX is 5 V: the adapter's level is checked first (P2).

## What the card probably is (P1 confirms)
Cheap HDMI sticks are nearly all one of two chips. MS2109 (USB 2, `534d:2109`): 1080p only as MJPEG, in practice
30 frames a second - lossy. MS2130 (USB 3, `345f:2130`): 1080p60 uncompressed YUY2 - brightness at full
resolution, colour at half horizontal resolution. Neither is RGB 4:4:4, which the scene model's pixel difference
was built on. The ways out, should P1 say so: a 4:4:4 card, or the scene model put through the card's own colour
transform before the comparison (a perception plan of its own).

## The tests
Each is run by an executor (Opus, medium) with the user at the two PCs; numbers under "Findings" in this file.

| # | Test | What is reported | Tells the motor / perception plans |
|---|---|---|---|
| P1 | **The picture, still.** The chip (USB id), its formats. The user opens test PNGs full screen on the second PC by hand (colour bars, 1 px lines and text, a saved native game frame); 600 raw frames grabbed (`cv2.VideoCapture`, no conversion) | Per format: frames a second really delivered; per channel the error against the PNG (mean / p99 / max) on flat areas and on edges; frames repeated, torn or dropped; the desktop's pixels 1:1 or scaled | Whether today's perception can run at all (**stop rule 1**) |
| P2 | **The link.** The adapter's chip and voltage checked, then wired. A prototype firmware: key down / up, mouse move / button, release-all, heartbeat, a 1 s dead-man; every command answered with the Leonardo's own clock (`micros`). Two modes to compare: send at once, and send on the firmware's own 7.5 ms tick | Command -> answer: p50 / p99 / max at 115,200 and 500,000 baud; 10,000 press pairs typed into Notepad: lost or reordered; the drift between the two clocks; the dead-man's time with the cable pulled | Where the report grid must live (this PC or the firmware); how early a command must leave |
| P3 | **The key grid as a PC sees it** (a bench PC with our recorder's key hook - question 2): the Leonardo types 5 minutes of a recorded key stream, both modes of P2 | `keys_anatomy.py`'s grid (period, R) and holds, against the same stream as the user typed it; the events are not marked injected | Whether E2's software grid, its repeat and its jitter model are needed on this path |
| P4 | **The delay, key to picture.** Notepad: answer -> the first frame showing the character, 200 times. Then in the game on the challenge server: jump press -> the take-off frame, 100 times (on this PC that gap is p50 0.049 s, PLAN-motor measurement 2: the difference is the path's delay) | p50 / p90 / max and the spread; frame arrival gaps (p50 / p99 / max) over 10 minutes | The number to subtract from every frame's time (the Motor's expectations, the tracker's event windows, the reaction delays); **stop rule 2** |
| P5 | **The game's picture, moving.** 5 minutes of the user's own play on the challenge server (a map the bank holds), grabbed through the card into its own folder; today's perception replayed on it offline | The scene camera's lock; the share of unexplained pixels; mobs and our place against by-eye labels of 30 frames - each beside the same map's local capture | What perception loses on this path, in its own measures |
| P6 | **The mouse.** Moves of 1..127 counts, 50 targets, clicks, on the desktop and in the game window (the game draws its own cursor) | Counts to pixels; the cursor found in the captured picture or not, and how late; the report rate the firmware can hold (125 - 1000 a second) | What a pointer channel can assume (PLAN-motor has no mouse today) |
| P7 | **The held key and the hand's cases:** a key held 3 s (the second PC's own repeat), 4 keys down at once, both walk keys down, a chord 37 ms apart | What the game does, by the picture and by the user's eye, against the same on this PC | The repeat and the chord on a real keyboard device |

Order: P1 and P2 first (no game needed, beside each other), then P4, P5, P6, P7; P3 when a bench PC is agreed.

## Stop rules
1. P1 finds the picture lossy beyond what P5 could survive (MJPEG only, under 50 frames a second, or scaled):
   stop with the numbers - the user chooses another card or a perception plan; nothing else here is worth running.
2. The delay key -> picture over 150 ms at p90, or its spread over 30 ms: stop with the numbers.
3. A key or button ever left held on the second PC after this PC stops sending: stop - the dead-man is broken.
4. A test would need anything installed or run on the second PC: stop and ask.
5. One live test at a time; nothing is sent to the second PC while the user's hands are on it.
6. No workaround for a missed number: it is a finding, written down as it is.

## How it ends: the re-evaluation
`REPORT-second-pc.md`: the findings table, and for PLAN-motor one line per assumption it makes about a local game -
the grid made in software (E2), the clock re-sending a held key, the focus guard before each send, the dead-man in
the clock alone, "sent" = the SendInput time, frame times = now, no mouse (E6) - each marked holds / changes / open,
with the measured number. Then the user decides how PLAN-motor is amended and what is built first.

## What this plan does NOT do
- No capture source or sender in `neuro/`; no Lie Detector solver; no mouse style (PLAN-mouse-logger.md feeds it).
- Nothing changes for play on this PC. No use against Classic World: the card and the Leonardo serve the second PC.

## Open questions for the user
1. **Is the server on the second PC too**, or only the client? Is the challenge client installed and playable
   there today (P4's second half, P5 and P7 need it; P1, P2, P6 do not)?
2. **The bench PC for P3:** this PC with the game closed, a third machine, or P3 left out? (The second PC cannot
   log its own keys: no software of ours there.)
3. **The adapter's chip** (FTDI, CH340, CP2102 - Device Manager shows it) and whether it has a 3.3 V / 5 V jumper.
4. **PLAN-motor's M2** (the style file and the likeness score, offline, from your recordings) does not depend on
   any of this: held too, or may it run meanwhile?

## Session prompts
**P2 + P3, the link and the key grid (Opus, medium; no capture card needed; written 2026-12-04 - the user has the
Leonardo, the USB-to-TTL adapter and the cables; the card on hand is the MS2109, the MS2130 is on order):**
```text
Second PC, tests P2 and P3 (the link, then the key grid). Read PLAN-second-pc.md - the setup, the wiring, rows P2
and P3, the stop rules - and PLAN-motor.md's measurements 1, 3, 4 and E2 (`git show origin/utility-plan:PLAN-motor.md`),
tools/brain/keys_anatomy.py and proto_motor_clock.py, neuro/runtime/keylog.py. Work in a worktree on a branch
`second-pc` off dev. Build nothing in neuro/: tools in tools/hw/, the firmware in firmware/leonardo_hid/,
outputs in F:\dev\maple-corpus\work\second-pc\.

Ask the user first: (1) the bench - recommended: the Leonardo's USB plugged into THIS PC with the game closed, so
our own key hook logs what a PC sees (P3) and Notepad's text can be read back (P2); or a third machine; (2) how the
firmware is flashed (Arduino IDE or arduino-cli on this PC: ask before installing anything).

Order: 1. The adapter: its chip and COM port (Get-PnpDevice), its TX level measured or read from its jumper BEFORE
it is wired to the Leonardo (the Leonardo's TX is 5 V; VCC is never connected). 2. The firmware: key down / up,
mouse move / button, release-all, heartbeat, a 1 s dead-man, every command answered with micros(); two modes - send
at once, and send on the firmware's own 7.5 ms tick. Its first test is the dead-man and release-all, before any
long run. 3. P2's numbers: command -> answer p50 / p99 / max at 115,200 and 500,000 baud; 10,000 press pairs into
Notepad, lost or reordered; the drift between the two clocks over 10 minutes; the dead-man's time with the serial
cable pulled (the user pulls it). 4. P3's numbers: 5 minutes of a recorded key stream (the keys of
20261126_202434_4#0) typed in both modes, logged by our key hook, read by keys_anatomy.py: the grid's period and
R, the holds against the same stream as the user typed it, and whether the events are marked injected.

Safety: the Leonardo types into whatever window is in front. Each run starts only on the user's word, with Notepad
(or the hook's own sink window) focused, never the terminal; a run is at most 5 minutes and ends with release-all.
Stop rules 3, 4, 5, 6 apply. Numbers into PLAN-second-pc.md under "Findings", P2 and P3, and for PLAN-motor one line
each: where the report grid must live (this PC or the firmware), how early a command must leave, whether E2's
software grid, repeat and jitter model are needed on this path. End with the `handoff` skill.
```

## Findings

### P1, the picture, still: DONE 2026-12-15 (the MS2130, `345f:2130`, "USB3 Video")
Tools `tools/hw/p1_charts.py` (the test pictures), `p1_grab.py`, `p1_model.py`; outputs
`F:\dev\maple-corpus\work\second-pc\p1\` (charts, grabs, `model.json`, `model.txt`). The pictures were shown by Chrome,
F11, on the second PC. Uncompressed YUY2, 1920x1080; MJPEG was not graded (not needed with this card).
- **Stop rule 1 is not met:** 1920x1080 YUY2 at 59.9-60.0 frames a second, the desktop's pixels 1:1.
- **No noise:** on each of the four still pictures 600 of 600 frames were byte for byte the same.
- **What the card does** (`p1_model.card`): RGB -> BT.709 limited range (the driver's label says BT.601: wrong),
  colour about 3 % weaker than the standard; the colour halved at the even pixel with 1/4 1/2 1/4 along the row;
  **the brightness sharpened along the row**, `Y + 0.227 (2 Y - left - right)`, clipped to 0..255, exactly linear.
  The sharpening is the card's: it gives Y under 16 and over 235, which no RGB picture of the second PC can.
- **The model on game frames it was not fitted on** (two native bank frames, left edge on an even and on an odd
  column, the 1366x768 window only): Y mean 0.43-0.57, p99 2, max 3; U / V mean 0.66-0.82, p99 1-2, max 2. Without the
  two filters: Y p99 30-32, max 74, 39-44 % of the window's pixels over 2. PLAN-card-perception step 1's gate (p99 <= 2)
  is met on these two frames.
- **Repeated frames:** the live game, 30 s: 2 of 1,800 equal to the one before. An earlier 10 s recording, on the card's first USB
  port: 23 of 600, most within frames 331-401 (cause not looked into).
- **Torn frames:** 0 of 1,800 on the motion picture (a counter at five heights). It cannot count dropped frames: its
  counter moved by 2-5 at a time and only 683 different pictures came in 30 s, most likely Chrome decoding a 1920x1080
  animated PNG too slowly - the live game through the same card gave 1,798 different frames of 1,800.
- **For P4:** read through cv2 (DirectShow) the frames arrive evenly (gaps p50 16.7, p99 17.5, max 18.6 ms over 600
  frames); through an ffmpeg pipe they do not (19.9 / 32 / 33.5 ms). The driver offers no sharpness setting by cv2.
- **The sharpening can be undone on the incoming frame** (`p1_undo.py`, the two game frames): brightness back to mean
  0.53-0.56, p99 1.2, max 1.5 of the native frame's, without growing errors (the inverse's row sum is 1.0), 0.23 ms on
  the GPU untuned - except beside clipped pixels (Y 0 or 255: 1.4-1.7 % of the window, 5.3-7.5 % with their 3 px
  neighbours), where 23-29 % stay more than 4 off.
- **Later the same day (PLAN-card-perception, findings 2 and 6):** the brightness arithmetic is known exactly, every byte of
  pictures 3 and 4 (`card_exact.py`; U / V within 1). **cv2's DirectShow read gives converted BGR whatever is asked, never
  the raw YUY2**: the even gaps above are of that converted stream.
- **Not measured:** the delay (P4); a long run.

### P4, the delay, key to picture: 2026-12-15 / 16 (the MS2130, the user's 1920x1080 60 Hz screen)
Tools: `tools/hw/delay.py` (presses, the user's forwarding with times, the table), `delay_jump.py` (the take-offs),
`card_view.py` (the viewer); outputs `F:\dev\maple-corpus\work\second-pc\delay\`. One clock (perf_counter). Notepad over
the running game on the second PC; M and Backspace at random moments; 1,100 presses counted, none unseen. In ms, from
the key command written to the board:

| What | n | p50 | p90 | max | p90 - p10 |
|---|---|---|---|---|---|
| a. the hook called -> the board's answer (the hook itself: under 0.1) | 585 | 1.9 | 2.3 | 2.5 | 0.8 |
| b. key -> the first card frame with it, in our hands | 200 | 89.6 | 99.1 | 115.1 | 18.0 |
| c. key -> this PC's screen, **the user's ffplay** (4 starts) | 200 | 112.2 | 129.5 | 147.1 | 29.1 |
| ffplay, `-sync ext` added | 100 | 117.6 | 131.5 | 141.7 | 24.3 |
| ffplay, `-vf setpts=PTS/2` added | 100 | 101.3 | 112.9 | 133.0 | 19.8 |
| the same and no vsync (`SDL_RENDER_VSYNC=0`) | 100 | 102.2 | 112.5 | 121.8 | 21.5 |
| **`card_view.py`** | 200 | **93.4** | **102.3** | 120.1 | 18.9 |
| **`card_view.py --record`** (lossless, the bar: ffplay's) | 200 | **93.3** | **104.2** | 120.7 | 22.0 |
| d. in the game, jump press -> take-off frame on the card | 105 | 145.6 | 164.7 | 181.2 | 35.7 |

- **c's clock:** the desktop's own time of the picture that holds the change (`LastPresentTime`); the grab had it 1.5-1.8 ms
  later (p50), which is not in the numbers. After it comes the monitor, not measured: up to one refresh (17 ms), then its panel.
- **d against this PC:** the same gap here is p30 / p50 / p90 40 / 49 / 64 (capture `20261126_200826_2#0`), so the path adds about 97 at
  p50 and 101 at p90: b's number, from another program. 163 presses in the user's normal play (Perion, 5 minutes); 56 left
  out (not at a steady height before the press), 2 without a jump.
- **Stop rule 2:** not met by key -> picture (b: p90 99, spread 18; the viewer's c: 102, 19; ffplay's spread 29 is at the limit). d's raw
  p90 is over 150 and its spread over 30, with the game's own 49 ms and its spread inside.
- **The card alone** (`delay.py loop`: the card's HDMI input on this PC's own output, 1920x1080 60 Hz, this tool drawing the
  character): drawn -> composed p50 12.1 (n 200), drawn -> the frame in our hands 47.8-64.8 by start (10 starts, 800 presses). So
  composed -> in hand is **36-53 ms, about 40 in the middle of the starts**: the cable, the card, USB and our reader. It moves by up
  to one frame (17 ms) between starts and can move inside one: 2 of 8 starts by 6-10 ms within 20 s; in the game the jumps of the
  first 50 s read 163 at p50 (n 17), later ones 142-148 (n 85). What moves it was not looked into; nothing seen here chooses the good one. The card offers no mode above 60 Hz at
  1920x1080 (its list of modes), so a faster refresh is no way out.
- **Where the time is** (b's 90, p50): the board to Windows 5 (docs/arduino.md), **the second PC about 45** (by subtraction: key
  in -> its desktop composed; 32-49 over the card's range), the card about 40; then the viewer 4 (ffplay 23). In the game the
  second PC is slow too: 146 less 5 and 40 leaves about 100 from key to picture, against 49 on this PC.
- **What is left to save, p50:** the second PC up to about 45 in Notepad and 50 in the game, how much of it by settings is not known;
  the card's wandering, up to 17, by luck only; the board's poll 3.5; the viewer at most 4.
- **The second PC, by hand, nothing installed** (tried on 2026-12-16: "The second PC's settings" below; one at a time, each read again by `delay.py keys COM8 card --presses 100
  --area X,Y,W,H`, a minute, the area being the caret's place in Notepad): (1) its graphics driver's panel: low latency mode on / ultra (older
  drivers: maximum pre-rendered frames 1), power management at maximum performance, vertical sync off; (2) Windows'
  power plan at high performance; (3) the programs in its task bar that draw or update closed; (4) the card its only
  screen, not a duplicate of another one; (5) hardware-accelerated GPU scheduling the other way, if its Windows shows it.
- **The card's port is not the limit:** it hangs directly on this PC's USB 3 root hub, and all 60 frames a second arrive evenly.
- **The user's word on the viewer (2026-12-16, 5 minutes of play):** "It did feel faster and completely playable"; a torn line was seen, "it
  disappeared".
- **ffplay's share is 23 ms and changes with each start** (p50 by start 123 / 106 / 114 / 108): it shows every frame on the
  stream's clock, so what piled up while it opened stays. The viewer keeps the newest frame only.
- **The viewer's one trap:** without DXGI's tearing flag Windows queued its frames on the 60 Hz screen: 35-59 ms from a drawn
  picture to the desktop, 9-12 with it. Its price: a torn line may show.
- **PyAV answers PLAN-card-perception's open item (raw bytes at an even rate):** gaps over 5 minutes of the game, 18,032 frames,
  with the window and the recording running: p1 16.50, p50 16.66, p99 16.89, max 18.08; 0 not shown, 0 dropped by the recorder,
  never one waiting; frame arrived -> shown 1.3 (p50), 3.8 (p99). A recording read back = the bytes that came in (168
  frames, of a black picture only).
- **A 1 ms poll on the board instead of 8** would save the mean wait, 4 -> 0.5: about 3.5 ms at p50 and 6-7 at p90 (computed from the
  poll, not measured). Not done: the 8 ms is the user's choice.

#### The second PC's settings, 2026-12-16 (by hand, the user; nothing installed there)
**The lowest delay so far: key -> first card frame 70.4 ms p50, 77.9 p90 (HDMI, 10:38), against 107.0 / 117.6 the same morning. What
brought it down is NOT known: no single setting is proven.**
The second PC: an old laptop, i7-4710HQ, 16 GB, Intel HD 4600 + GeForce GTX 850M; CPU 8-10 % with the game running. dxdiag shows the
Intel chip as the display and the GeForce as "Render" only (seen on HDMI). Measured by `delay.py keys COM8 card --area 296,200,40,20`, an
empty Notepad over the running game, 3 starts each; "middle" = the start with the middle p50. No key unseen. In ms:

| State, in the order measured | Presses a start | p50 of the 3 starts | p90 of the 3 starts | Middle p50 / p90 | Keep or undo |
|---|---|---|---|---|---|
| Before, HDMI (10:06) | 60 | 107.0 / 110.3 / 104.8 | 117.6 / 117.0 / 113.8 | 107.0 / 117.6 | - |
| Power plan High performance, HDMI (10:13) | 60 | 108.0 / 105.6 / 106.4 | 117.0 / 114.7 / 116.8 | 106.4 / 116.8 | not proven (0.6); left on |
| The card on DisplayPort (10:36) | 20 | 80.0 / 78.3 / 67.9 | 85.6 / 82.1 / 75.3 | 78.3 / 82.1 | not the cause: see the next row |
| **Back on HDMI (10:38)** | 20 | 67.7 / 76.6 / 70.4 | 73.6 / 84.8 / 77.9 | **70.4 / 77.9** | **keep: the lowest so far** |
| 2026-12-17, after the user's restart, no game running (about 08:30) | 60 | 87.2 / 87.4 / 91.1 | 98.5 / 98.7 / 99.8 | 87.4 / 98.7 | - |
| **2026-12-17, the game behind Notepad (08:35)** | 60 | 73.5 / 71.7 / 70.9 | 85.0 / 79.6 / 83.0 | **71.7 / 79.6** | **the gain holds, at full length** |

- **The second PC's own share** (key in -> its picture composed; a subtraction, the plan manager: the p50 less the board's 5 and
  the card's 40, so off by up to the card's wandering, 17): **about 45 on 2026-12-15, 62 before and 61 with the power plan, 33 on
  DisplayPort, 25 back on HDMI.** In the game (2026-12-15 only): about 100 from key to take-off picture, 49 of it the game's own.
- **The drop, 36 ms, came between 10:15 and 10:35** and stayed when the cable went back to HDMI. In that time: the game was started again, the
  Arduino was unplugged and plugged in again, the card's cable was plugged in again. Not answered by the user: whether the
  Arduino went into the same USB port, whether a program was closed or a setting changed, which power plan was on before and
  whether it was still on in the "before" runs (a "Create a Power Plan" window was open then).
- **The two fast rows are short tests** (20 presses a start). The 8 ms between them is under the 10 ms limit: no port is proven faster.
- **Not tried:** the NVIDIA panel (not found on that PC, only GeForce Experience; Notepad is probably not drawn by the GeForce, so
  this test could not show it); background programs closed (not confirmed: Chrome and GeForce Experience were open in the fast rows); transparency and
  animations off. The card as the only screen was already so. No jump was measured in the game: the user wants Notepad only.
- **After the cable was plugged back, the game drew itself shifted in its own window** (about 8 px left, 31 up, black bands right and
  below): start the game again before the card perception reads it. DisplayPort's picture had HDMI's exact brightness on Notepad's parts;
  colours and the game's picture were not compared.
- **The Arduino's link was lost about 10:30.** At 10:31:40 the board did not answer, then answered with its clock at 0.38 s (just
  started: a replug or a lost power, not known which); after that 160 of 160 commands in 40 s. `neuro forward` must be started again after a replug.
- **The restart test, 2026-12-17: the gain holds** (the last two rows; all 180 presses with the game behind: p50 71.9, p90 83.6, max 92.4, none
  unseen). What brought it down is still not known. The second PC's share by the same subtraction: about 27 with the game, 42 without.
- **Without the game it was about 17 ms slower** (all 180: p50 88.9, p90 98.7), and 2 presses took 426 and 453 ms (none with the game). One
  pair of runs, minutes apart, and the card alone wanders by up to 17: not proven; the laptop's power saving is a guess, not tested. So
  compare runs only with the game behind Notepad, as in the rows of 2026-12-16 (the caret's area follows Notepad: 529,243,40,20 in the last row).
- **Open: before these runs two tries failed** (08:26, 08:27): the board answered every command, 0 refused, but no character showed in
  Notepad while the card's picture was live. Then a single M showed and every later press was seen; nothing was changed here. It came back after
  every pause: "The delay over an hour, and the false starts" below.
- **Not tried, only if the delay goes up again,** one at a time: the Arduino replugged, the card's cable replugged.
- Results: `F:\dev\maple-corpus\work\second-pc\delay\settings\` (`0_before_r1-3`, `1a_power_r1-3`, `5_dp_short_r1-3`,
  `6_hdmi_again_short_r1-3`, `7_pc2_restart_r1-3`, `8_pc2_restart_game_r1-3`); the run of 2026-12-15 (90 ms) is kept in `delay\baseline\`.

#### The delay over an hour, and the false starts (2026-12-17)
**No trend: about 89 ms for the whole hour, the game closed.** 13 measurements, one every 5 minutes, an empty Notepad in front, `delay.py keys
COM8 card --presses 60 --area 529,243,40,20`, 3 starts each, of which the first always failed (below): 120 presses a row. In ms:

| Time | Minute | p50 | p50 of the 2 starts | p90 | Max | Over 130 |
|---|---|---|---|---|---|---|
| 08:48 | 0 | 89.6 | 89.7 / 89.3 | 100.2 | 108 | 0 |
| 08:53 | 5 | 90.2 | 87.5 / 92.9 | 101.7 | 107 | 0 |
| 08:58 | 10 | 89.2 | 88.7 / 90.0 | 100.0 | 108 | 0 |
| 09:03 | 15 | 87.9 | 88.2 / 86.7 | 98.2 | 105 | 0 |
| 09:08 | 20 | 88.6 | 90.5 / 86.7 | 101.0 | 476 | 1 |
| 09:13 | 25 | 88.3 | 90.8 / 85.7 | 99.9 | 425 | 1 |
| 09:18 | 30 | 88.4 | 87.9 / 88.5 | 100.9 | 106 | 0 |
| 09:23 | 35 | 88.9 | 89.7 / 88.0 | 98.1 | 427 | 1 |
| 09:28 | 40 | 91.4 | 92.0 / 91.2 | 99.7 | 431 | 3 |
| 09:33 | 45 | 89.4 | 89.2 / 89.6 | 97.4 | 104 | 0 |
| 09:38 | 50 | 90.3 | 88.0 / 91.6 | 98.8 | 105 | 0 |
| 09:43 | 55 | 90.2 | 91.1 / 89.7 | 98.9 | 107 | 0 |
| 09:48 | 60 | 88.7 | 88.4 / 90.6 | 99.2 | 403 | 1 |
| **All** | | **89.2** | 85.7 to 92.9 | **99.5** | 476 | **7 of 1,560** |

- **The slope of the 13 medians: +0.6 ms an hour, standard error 0.9** = none seen. No measured press was unseen. Time alone did not move the delay towards the
  107 or the 70 of 2026-12-16.
- **With the game behind Notepad it read 72 the same morning, below all 13:** the game open probably makes it faster, but that is still one run with the game.
- **Rare slow presses:** 7 of 1,560 (0.4 %) took 403-476 ms, none between 108 and 403. The cause is not known. None in the 180 presses with the game: too few to tell.

**The false starts: a key is lost after a pause.** The first start after each pause (about 3 minutes of no keys) ended with "the character was not found", 13 of 13;
the second and third always worked. The same at 08:26 and 08:27, before the first runs of the day.
- **What it proves:** a start types M, Backspace, M, Backspace to learn the character, and M must show both times. So at least one M was lost, probably the
  first; not that all four were. A failed start times nothing: the delays above are not touched by it.
- **Our firmware hides the loss (read from the code):** `LogiHID_::keyboard` (logi_hid.cpp) drops what the core's `USB_Send` returns (-1 = not sent) and
  `act` (leonardo_hid.ino) answers status 0 all the same. "Answered, 0 refused" = the board got the command over the serial wire, NOT that the PC got
  the key. The bot would take a lost key for a pressed one. The heartbeat makes no USB traffic to the second PC, so it keeps nothing awake.
- **The cause is NOT known.** Guess 1: Windows there suspends the quiet USB keyboard and the key that wakes it is lost. Guess 2: the waking goes wrong on the
  board's side (our firmware has no code for it; the core asks for the wake-up and writes the report at once). Against a plain "pause = loss":
  the 08:27 start failed soon after the user had typed through the board, and a single M worked about a minute after that failure. The one run
  with the game open (08:35) lost nothing.
- **Next (the user, 2026-12-17: later):** (1) no reflash: pauses of 10, 30, 60 and 180 s, then single Ms, which of them show; then the same with USB power
  saving off for the keyboard on the second PC (Device Manager, the user's hand), and with the game open. (2) The firmware, whatever the cause: answer a failed
  send or a suspended USB link with its own status; if it is the suspend, wake the link and wait before the first key. A reflash, not OK'd yet.
- Data: `F:\dev\maple-corpus\work\second-pc\delay\settings\9_over_time\` (`series.jsonl`: one line a measurement; `scripts\`: the series, the single-M check, the fit).

#### The card ran at 61.3 frames a second, 2026-12-17
**The card's rate can jump by itself, and only cutting its power put it right.** Read from the arrival times of every kept run (`card_*.series.npy`)
and by a bare PyAV loop (20 to 90 s):

| State | Frames a second |
|---|---|
| Every run of 2026-12-15 to 12-17 09:29 (`9_over_time` m08_r2 is the last) | 59.97-60.01 |
| From m08_r3 (09:29) to the series' end, 9 runs | 61.22-61.30 |
| 10:44, two reads | 61.28 / 61.31 |
| 10:51, the second PC's output set from 59.940 to 60 Hz | 61.29 / 61.26 |
| The card's video device disabled and enabled again in this PC's Windows | 61.28 / 61.31 |
| **10:54, its USB cable unplugged and plugged back in** | **59.97 / 60.00** |

- **What it shows:** the state sat in the card (or in what the replug makes the card and the second PC agree on again), not in our reader or
  this PC's driver. What set it off is NOT known: nobody reported touching anything at 09:29.
- **How to tell:** the arrivals' rate; the driver's own timestamp is a counter and hides it (60.017 in the fast state, 60.000 in the good one). The frames came evenly in
  both. So the rate is read before any footage or timing; off 60 = replug the card's USB cable.
- **The delay of the same hour did not change with it:** p50 87.9-90.2 before the jump, 88.7-91.4 from the row it falls in.

### Footage through the card: the walk of 2026-12-15 (for PLAN-card-perception's planner)
`F:\dev\maple-corpus\work\second-pc\20261215_card_walk\walk3.mkv` (9.9 GB; H.264 lossless, yuv422p = the card's YUY2
planes, exact on 120 frames; the whole 1920x1080 desktop, the game's client area at 263,142). Neuralz, Rogue lv 11, from
The Hill East of Henesys through Ellinia's forest to Perion Street Corner. `check\`: `scan.json`, `sheet0-2.jpg` (one
picture every 10 s), `dmg.png`.
- 50,738 frames in 845.6 s, 60.0 a second, no gap in the timestamps; 17 loading screens.
- **898 game pictures equal to the one before (1.8 %)**, 493 of them outside the loading screens, in bursts (seconds 67,
  197, 209, 281-283, 501-502, 525-538, 563-572: up to 34 of 60). The user (2026-12-15): the second PC is very old, the stutters are probably its own.
  `farm2.mkv` through the same card has none outside its loading screens.
- The minimap is collapsed for about the first 50 s, the chat minimized throughout.
- **Damage numbers at the normal size, not the small one** (`dmg.png`: the bank's at the left, the walk's beside it).
- Perion Street Corner only from second 760 to the end: about 85 s (so `farm2.mkv`).

`farm2.mkv`, beside it (4.2 GB, the same format; `check_farm2\`): 21,780 frames in 363 s, 60.0 a second, no gap in the
timestamps; 66 repeated pictures (0.3 %), no run of 4 or more outside the two loading screens (237 and 240 s). Farming on
Perion Street Corner. A quest window, then the settings window are open until about second 80: from there the damage
numbers are small and the effects' opacity is lowered. Delinquent Rudolphs from about second 150. MP is 380 of 380 in
every sample (no skill seen), HP 245-275 of 466. No keys were recorded with either file. Recorded by ffmpeg
(`-f dshow -pixel_format yuyv422 ... -c:v libx264 -preset ultrafast -qp 0`), the challenge server (the user).

### P7, the lost key and the day's delay: 2026-12-20 (inside PLAN-motor M4a; every number: PLAN-motor.md, "Step M4a")
- **The held key and the hand's cases** (`tools/hw/p7_keys.py`, exact sequences written to the board, read from the
  card): the second PC's repeat delay 516.6 / 499.8 ms and rate 30.3 / 30.2 a second against this PC's 500 ms / 30
  (within 10 %); four keys down 20 ms apart, up together: 4 characters, 5 of 5. In the game: a walk key held 3.0 s
  458-462 px with no stall, 3 of 3; the chord at 37 ms: a take-off and an MP step 10 of 10; both walk keys down: we stand
  still while both are down, 5 of 5 (the user's own play never holds both that long: PLAN-motor's "Step M4a"); the
  attack key held 3.0 s: 6 / 5 / 4 casts by the MP steps against 4 - accepted as explained (the user, 2026-12-20); the
  both-walk-keys case "the same as this pc" (the user). P7 is DONE.
- **The lost key:** no test series (the user, 2026-12-19); nothing lost in any run of the day.
- **The day's delay** (`delay.py keys COM8 card`, 3 x 60, the game behind Notepad, `...\delay\m4a_20261220\`): 180 of 180
  seen, p50 70.9, p90 80.2, p90 - p10 16.8, max 86.9 ms, none over 200: the fast state of 2026-12-16. The card's rate
  59.97-60.01.

## Status
2026-12-08: P2 and P3 done outside this file (`docs/arduino.md`); the hold on PLAN-motor lifted (the top of this
file). 2026-12-15: the MS2130 is here and P1 is done (Findings, on the user's OK). **P4 is DONE**
(2026-12-15 / 16, Findings): key -> picture 90 ms on 2026-12-15, 70 at the lowest on 2026-12-16 (why is not known). The user plays with
`tools/hw/card_view.py` in place of ffplay. P5-P7 are still PROPOSED.
Open from P4, none of it needed by PLAN-card-perception step 1: (1) does the 70 ms hold after a restart: **yes, 2026-12-17, 72 ms
with the game behind Notepad** ("The second PC's settings"); (2) the game shifted in its own window after the cable was replugged: started
again before any card footage, and the second PC's output checked: 1920x1080, 60 Hz, RGB, full range; (3) **a key is lost after a pause, and the
board still answers "done"** (2026-12-17, "The delay over an hour, and the false starts", with the next steps; to settle before the bot plays there).
For step 1 (for the plan manager): the raw frames at an even rate are answered (PyAV, pinned in requirements.txt on `card-p1` as
av==19.1.0, installed in .venv); `card_view.py` is the starting point of the live window and of the recorder; the delay prompt
the delay prompt is used up and deleted (2026-12-16). The restart test (1) is done (2026-12-17).
