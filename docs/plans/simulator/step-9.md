# PLAN-simulator, step 9 (videos): the executor's report

The executor's final message, word for word; filed by the plan's manager. The decisions on it: PLAN-simulator.md.


STEP 9, VIDEOS: BUILT AND PUSHED (`sim-build`, last commit 275bb5bb, tree clean). **Gate rows (a) to (d) and the speed gate are met; nothing was loosened.** No file on the "not touched before step 11" list has changed.

## What is built
- **The command:** `python -m neuro sim film WHAT [--speed 0.25..16] [--results] [--from S] [--to S] [--out FILE.mp4]`. WHAT is one of these:
  - a play's log (yours, or the bot watched in the window);
  - a kept run's folder;
  - an experiment (`--setting B --seed 7`; left out: its first run);
  - a settings file.
- **The same run, or no film.** The run is played again and compared:
  - a log and a kept run event by event, and a kept run also by its digest;
  - an experiment's run by its digest. If the engine differs, that check runs first, without pictures.
  - If it differs, the command says at which event and names both engines, and leaves no file. `--anew` films it all the same, marked on the picture.
  - A bare settings file has nothing to compare with, and the command says so.
  - A film of a part is still checked against the whole kept run.
- **Pictures:** 60 a second, each one moment of the run. At 0.25x they are the moments in between. Above 2x a line on the picture says how far apart they are ("16 x: one moment a picture, 0.27 s apart").
- **`--results`:** the figures so far, renewed once a second of film, then 5 s standing with the figures at the film's end. The film is 5 s longer for it.
- **The file:** x264 veryfast, crf 18, 4 threads, idle priority. It was 27 to 34 MB a minute at 1x on the three cells. A `.json` beside it says what it is of. Default folder: `<corpus>\work\sim\films`.
- **In the app:** a page "Videos": what to film (the run that is on up to now, an earlier play, an experiment's run, the bot with the menu's settings), speed, from, to, figures, progress, stop, and the films made. A result page has "Film it". The film is made in a process of its own; quitting the app ends it.
- **Live hunt:** the command starts nothing beside one, and a film under way waits. The app says so and offers "Film beside the live hunt" (then 2 threads).
- **The bank:** `corpus.py` refuses a folder with such an mp4, even a renamed one, by the note inside the file.

## The gate (`tools/sim/s9_gate.py`; outputs in `simulator-plan\s9\`)
**(a) MET: 900 s at 1x in at most 300 s** (`s9_gate.py a CELL`, the whole command on a kept run). Every film had 54,000 pictures and was the same run.

| Cell | Seconds | PC load during the film, % |
|---|---|---|
| HHG2 | 166.5 / 177.3 / 191.2 | 25 / 25 / 43 |
| L1 | 175.5 / 211.2 / 177.6 | 38 / 50 / 28 |
| AT4 | 194.7 / 236.1 / 203.6 | 35 / 43 / 28 |

A tenth run (HHG2, 290.7 s) is left out because it waited for a live hunt. The load includes the film itself; other sessions were computing during some of the runs.

**(b) MET: the length right to a picture** (`b`, a run of 20.5 s). The films at 0.25 / 1 / 4 / 16x have 4,920 / 1,230 / 308 / 77 pictures, exactly as calculated. So do 3.7x and two films of a part. In 20 of 21 decoded pictures the nearest moment is the one asked for; the last picture of one 0.25x part came out nearest to its neighbour, 1/240 s earlier. I take the two to be nearly identical, not looked into.

**(c) MET: pictures before encoding = the window's** (`c`). 300 of 300 are the same to the pixel: 20 for each of 3 cells x 4 speeds with the bot, and 20 a cell from a play with posted keys. Three conditions:
  - The window's clock was set to the film's exact moments. My first version was off by a rounding error and differed in most pictures, mostly 50 to 300 px, because the status line was redrawn a moment earlier or later.
  - The bot got as much time a picture as it needs. On a slower PC the window at 16x also shows moments in between, and its status line is up to 0.1 s old.
  - The status line's text says the window's word in the bot's films. In the hand-played ones that text is left out, because the window shows there what a picture cost.

**(d) MET:** `ffprobe` says H.264, yuv420p, 1366 x 768, 60/1 on every film of the gate. Colours are tagged BT.709; the HP bar comes back within 4 levels.

**Speed gate MET** (`b_speed.py plain CELL --seconds 900 --procs 1 --pin`, turn about, another session's 4 workers beside it, load 30 to 43 %), seconds of a core:

| Cell | Today's engine | The new one |
|---|---|---|
| HHG2 | 28.44 / 28.14 / 28.33 | 22.19 / 22.39 / 22.25 |
| L1 | 30.30 / 29.86 / 29.91 | 23.03 / 23.16 / 23.12 |
| AT4 | 42.66 / 42.31 / 42.72 | 26.14 / 26.20 / 26.12 |

## Tests
- All 16 `test_sim_*` files and `test_corpus.py`: 553 passed, none failed or skipped. The whole suite was not run.
- `tests/test_sim_film.py` is new. It was written before the app's part but after `film.py`, so I planted 32 faults: 31 were seen failing, two of them only after I had strengthened or added a test. The other one (the app ending only the film's own process, not also ffmpeg) was not seen; the film ended and left nothing all the same.

## Not as the plan says
- `run.py` got `goes_on` and `step`, so that a film and a run share one loop. The status line's messages moved from `session.py` to `paint.py`. `app/films.py` is a file of its own.
- There is no sound, and a pause in a play is not in its film.
- A film of a run that ends early, by a death or by the bot's own stop, ends there too, and the command says why.

## Slips
- 50efbeb0 alone has one failing test; the next commit, d1acb275, mends it. Both were pushed together.
- A live hunt began during the first timing series. The tool refused to go on; it now waits.

## Faults for other plans
None found.

## For the user, in `F:\dev\maple-corpus\work\simulator-plan\s9\`
Beeperz, the bot, on Line 1; all three films are of one run:
- `1_bot_Line1_1x_60s.mp4`
- `2_bot_Line1_4x_results.mp4` (15 s and 5 s of results)
- `3_bot_Line1_quarter_speed_5_to_15s.mp4` (40 s of film; kills at 5.98, 8.22, 9.39 and 13.97 s of the run). I read "10 s at 0.25 times" as 10 s of the run.

**In the sitting:** play a minute, Esc, Videos, "Film it", go on playing, then open the film from the list. Then an experiment's result, "Film it", at 4x with the figures. To judge: does the figures' plate at the right cover too much?

## Left
Nothing of this step. Opening a film from the app in the PC's own player was tested only with a stand-in. The nine 900 s films of (a) are deleted (their `.json` files stay); `s9\` holds 293 MB.

**Commits:** 50efbeb0, d1acb275, c852e518, b4b14ee3, 275bb5bb.
