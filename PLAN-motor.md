# PLAN-motor: the execution layer - humanized input
<!-- status: kept by this plan's manager, read by /director (claude_architecture.md, section 10) -->
## Status
- **Plan:** motor - DONE 2026-12-20 (APPROVED 2026-11-29; amended 2026-12-06, 2026-12-10 and 2026-12-19)
- **Home:** `utility-build` (`.claude/worktrees/utility-build`); `motor-build` is merged into it whole (f4feccb, 2026-12-19)
- **Updated:** 2026-12-20 20:15 (the plan manager, at its close: no manager is open on this plan)
- **Now:** the plan is DONE - M5 closed 2026-12-20 ("Step M5": every row met but the held key and the run's median gap, both ACCEPTED by the user as explained, "(a)")
- **Running:** nobody (M5's executor ended 2026-12-20)
- **Waiting on the user:** nothing (the hunt on the second PC is PLAN-card-hunt.md, planned by the user in its own session, 2026-12-20)
- **Blocked by:** nothing - the card perception (PLAN-card-perception, done 2026-12-19) and PLAN-second-pc's P4 exist
- **Needs:** nothing
- **Next:** no step of this plan; the hunt on the second PC is PLAN-card-hunt.md (what this plan left to it: a forwarder inside the bot's process, PLAN-utility's live gates there, the reaction's share of the card's lateness, PLAN-card-perception step 4's kills graded again with L)
- **Touches other plans:** M5 found for PLAN-utility ("Step M5", "Found, not fixed"): the style draws a negative chord offset, the part `back` can start under a platform, a server echo of the MP reads as one more cast; M4b changed `neuro/motor/motor.py` (`Motor.lateness`, 0 on the host: the stream identical to the digit); PLAN-second-pc gets M4a's findings (P7, the lost key); a perception change M4b or M5 would need goes to PLAN-card-perception (stop rule 9); PLAN-utility's live rows use this plan's likeness statistics - the re-check of 2026-12-12 found the tick row's 2.98 is all the key-ups', to look at before they do ("Step M3"); the landing row missed is the tracker's
- **Done:** M1, M1b, M2, M3 = phase 1, 2026-12-11; M4a, M4b, M5 = phase 2, 2026-12-20 (reports: still in this file - moving them to `docs/plans/motor/` was offered to the user and not asked for)
<!-- /status -->

## Decisions in force
- **Nothing is added to M2's fitted or graded stretches:** the approved gate's ranges stand (E5 e); a wider range for JenkinsJob2
  only on the user's word (the plan manager's prompts of 2026-12-11 and 2026-12-12, in git at f4feccb; "Step M2").
- **The tick-phase bound of every live row is n x R^2 <= 4.6** (the user, 2026-12-13; "Step M3").
- **Phase 2, the user (2026-12-19):** M5 runs on Neuralz at Henesys Hunting Ground II; P7 is inside M4 (M4a's rows); the
  firmware may be flashed for the lost-key fix alone, "careful and ... revertable" (stop rule 7's exception).
- **The lost key is not tested further (the user, 2026-12-19, to the manager):** "lets skip the lost key testing, if we
  ever have an issue remind me about device manager suspend check. You can check it but no extensive tests" - a key
  lost in any phase-2 run: stop and remind the user of the second PC's keyboard device's "Allow the computer to turn
  off this device to save power" (Device Manager) before anything else (M4a's row).
- **The user sits at this PC (PC 1) while phase 2's tests run on the second PC (the user, 2026-12-20):** "I want to be
  at the keys of pc1 while the plan runs tests on pc2". Where a row or a prompt says "the user at both PCs", this
  holds: the user watches the second PC by the card's window here and stops a run with F8 here. Whatever needs hands
  on the second PC (the game or Notepad put in front, a setting, a cable) is named by the executor as one list BEFORE
  a run starts, never asked in the middle of one; a row that cannot be run so is said, not worked around.
- **M5's held-key row passes on 4 or 5 MP steps for its 4 casts (the user, 2026-12-20: "accepted your recommendation"):**
  a fifth is shown with its frames (M4a's holds gave 6 / 5 / 4: a cast starting at the key-up is a race of a few ms).
- **M5's take-off median row: within 0.030 s of L + 0.038 s, on the strict "standing" judge** (the user, 2026-12-20,
  to M5's executor: the manager's recommendation; "Step M4b", its last paragraph - a median of 6-9 presses is good to
  about +-20 ms). Strict = `m5_lag_check.py`'s: the look before the key seen and `stand`, no attack key down a swing
  before, us seen on every look to the take-off, a hop and not a knock-back.
- **The serial cable and the HDMI cable are reachable from the user's seat at PC 1** (the user, 2026-12-20: "everything
  is reachable from my seat"): M4b's cable rows run as written.
- **Phase 2's amendment of 2026-12-19, APPROVED by the user 2026-12-20 ("plan approved"; D1-D5 as written):** the board's answer is no proof that a key arrived - the picture
  is (stop rule 11); the frames' times are moved by the card's lateness, measured in the game by each run's own jumps,
  never by a constant (stop rule 12); the two-PC forwarder is `neuro forward` as it is - M4 builds none.

**Progress: M1, M1b, M2, M3 DONE (2026-12-11: phase 1 complete; each step's section below). Phase 2 (M4a, M4b, M5)
is approved (2026-12-20); M4a is next.**

**AMENDED 2026-12-19 (the amendment session of phase 2, Fable; APPROVED by the user 2026-12-20, "plan approved"):** M4 and M5 as the card,
the board and the second PC turned out to be - not a redesign, E1-E7 stand. What it changes: "The key path" (three
cells of its table), the steps' table (M4 is now M4a and M4b; M5), the new section "Phase 2 as it turned out" below
it (what was measured, the decisions D1-D5), stop rules 7 and 9 and the new 11 and 12, the questions' last block, the
three session prompts. Where an older paragraph of this file speaks of M4's "two inputs", a delay "fixed before the
session" or a forwarder M4 builds, the steps' table and that section are what holds.

**Status: APPROVED 2026-11-29 (the user: questions 1-3 "yes yes yes"; `motor-build` starts from the current
`tracker-build`, rebased onto a33531f). Proposed 2026-11-28** by the utility-brain plan session (branch `utility-plan`, worktree
`.claude/worktrees/utility-plan`, off `tracker-build` at 79e1d02). Nothing is built in `neuro/`. It is one of two
plans written together: this one is the body (how keys are pressed), `PLAN-utility.md` is the brain (which keys, when).
The measurements and prototypes are in `tools/brain/` (`keys_anatomy.py`, `keydriver_timing.py`,
`proto_motor_clock.py`, `jumpshot.py`); their outputs are in `F:\dev\maple-corpus\work\utility-plan\`.

**AMENDED 2026-12-06 (the user): the keys leave through the Arduino Leonardo, in two phases - "The key path" below.**
What it changes: "In short", measurement 5 (new), E1, E2, E5's device statistics, E6, the steps (M1-M3 = phase 1,
M4-M5 = phase 2, new), stop rules 2 and 6-9, questions 4-5, the session prompts. The two phases are the user's
decision. What this file derives from them - the clock as a thread, the gates' numbers of M1 and M3-M5 - is
**PROPOSED until the user's OK**. The gestures, the tempo, the anchors, the hand rules and the likeness score (E3, E4,
E5) stand as approved. Nothing of the Motor is built; the board's side exists (branch `serve-arduino`, `docs/arduino.md`),
so `motor-build` no longer starts from `tracker-build` alone: "Steps" says from what.

**AMENDED 2026-12-10 (the amendment session, Fable; APPROVED by the user 2026-12-10, "approved both", with the
answers under "Questions"): the character is a variable, and the
bot looks 30 times a second.** Measured first, on five captures: JenkinsJob2's reference, Beeperz's three with the claw
Meba, and his 80.9-minute reference at the terminal attack speed ("What was measured", parts 6-9; the scripts
`tools/brain/amend_*.py`, their outputs `F:\dev\maple-corpus\work\utility-plan\amend\`). What it changes in this file:
"In short" (the rhythm is the swing's, not the jump's); E2 (no clock of ours makes a grid); E3 (instances by recorded
state, the gaps after the body is free); E4 (the anchor "free", the expectations' windows); E5 (dithering, the check
against the bot's own ticks, the fit and the grade, the gate through the board); the new **E7, "The character as a
variable"** (which number is read from where, in what unit, and the final state's values); the steps (a new **M1b, the
character's facts**; M2 and M3 rewritten for JenkinsJob2 and the 30-a-second bot); stop rules 3 and 6 and the new 10;
questions 5-9; the prompts of M1b, M2 and M3. Decided things are not reopened; E1 and the key path stand. The character
files exist since this session: `profiles/JenkinsJob2.toml`, and `profiles/recorded/` - each character as it was in
its captures, frozen.

**STARTED 2026-12-08 (the user):** "OK let's start the plan". PLAN-second-pc's hold is lifted ("arduino work is done,
challenge server initial phase passed"; the key path as it is - the USB-to-TTL adapter, the board, its 8 ms grid - "is
good enough to proceed and doesn't require more work for now"). The clock as a thread: "yes" (question 4). M1 runs
with its gate as written below: "lets start with these gate numbers and re evaluate after first run" (the user,
2026-12-08) - so after M1's first timing run on the board the executor reports every number, met or missed, and the
user re-evaluates the gate; the executor itself never loosens one (stop rule 1). The gates' numbers of M3-M5 stay
proposed until each step's turn. The MS2130 is on
its way: phase 2 (M4-M5) waits for it. The bank is not re-recorded for the card: the hand's statistics and the
game's timings do not depend on how the picture reaches this PC. The package is `neuro/` since the rename (this file
said `maplebrain/` until today).

**DECIDED 2026-12-08, after M1's timing run 1 (the user, to the plan manager).** These override the text below
where it says otherwise; the places that changed say so.
1. **M1's gate accepted** as written (run 1 met every row), and **M1's four small differences accepted** (Step M1,
   "What differs from the plan's text"). M1's live 3 minutes are next; they are not blocked by anything below.
2. **The characters.** Every live run on this PC - through the board or through SendInput - is on **JenkinsJob2**
   (Thief, level 13, the claw Garnier: attackSpeed 5, no Booster; Keen Eyes 6; its profile does not exist yet).
   **Beeperz is only recorded: no live runs.** M1's and M3's live runs are on JenkinsJob2 through the board.
3. **PLAN-utility's live gates run through SendInput** on this PC (no `--arduino`; the Motor's own path when it has
   no link). Keys flagged injected are always OK on this PC, "as long as it doesn't hurt the end goal of arduino
   keys + card". The board path is checked live by M1 and M3 here, and on the challenge server by M4-M5.
4. **No grid and no other real work on the SendInput path**: E2's 7.5 ms grid for the SendInput fallback is dropped
   (the repeat M1 built stays: it exists). **No software dead-man** for SendInput either (a hung loop on SendInput
   keeps its keys held, as the KeyDriver does today; stop rule 5 still stops a run that leaves a key down).
5. **M2's simulations through the board** (the user's idea): the synthesized key stream played through the board
   (as `tools/hw/motor_bench.py` does), so the grid is the board's real one and no grid is simulated. How the
   development runs and the gate's runs are split, and what this does to question 5, is the amendment session's.
6. **The character as a variable** (the user): attack speed, range, move speed and jump height differ by character
   and level - JenkinsJob2 slower, fewer jump-shots, shorter range; a higher-level character faster with a longer
   range - "but the core principles and gameplay stay". The low level is temporary: "the full speed (even faster than
   Beeper's) will be the more final state, so the low level fitting is less important". What the plans write as
   Beeperz's constants (the 0.705 s cycle, the 85 px hop, the shooting distances in px, the gates measured on him) is
   to be read from the facts registry or made relative to the character: **an amendment session (Fable) of this plan
   and PLAN-utility** - its prompt is under "Session prompts". **M2 waits for it**; M1 does not.
7. **The order:** the user records JenkinsJob2's reference footage, then Beeperz's 30-minute reference (PLAN-utility),
   then the amendment session runs.
8. **The final attack speed (the user's game knowledge):** in Classic World no claw above level 25 matches the Meba's
   Very Fast (3); every standard claw of levels 30-70 is Fast (4). **Fast (4) + Claw Booster is the terminal attack
   speed** and is prioritized. So **Beeperz's 30-minute reference is recorded with a Fast (4) claw + Claw Booster**
   (labels assassin, farming, reference, claw4; the claw: **Steel Titans**, 1472001, attackSpeed 4 - the user,
   2026-12-10; into his profile); the Meba captures stay as they are
   (attack speed 3 + Booster). By the swing rule (not measured on our footage) tier 2 makes the swing ~9 % longer than
   tier 1 - possibly longer than the 0.705 s jump cycle. **Speed and jump** change with Haste and items: **the
   character file lists every item and buff that changes them, and they are calculated from it, not measured.**
9. **The final state (the user, 2026-12-10):** "Max haste, max keen eyes, max booster, Speed 4 claw - basically
   attack speed exactly like Beeperz reference recording but with faster speed and jump due to haste". So the
   reference's attack-speed-bound statistics are the final ones; what depends on walk speed and jump scales with them.
10. **JenkinsJob2 (the user, 2026-12-10):** Lucky Seven 1, Nimble Body 3, Keen Eyes 6; keys: jump shift, Lucky Seven
   space, the plain attack q, HP potion delete, MP potion end; weapon Beginner's Garnier (1472022, attackSpeed 5).
   Its live maps could be Perion Street Corner, Line 1 <Area 1> or The Hill East of Henesys.
   **The reference's 149 s at 46:02 (2762-2911 s):** "I was resting on a platform and the name is obstructed, you can
   treat it as a rest until I move."
11. **The characters' numbers (the user, 2026-12-10, to the amendment session):** Beeperz wears no Speed or Jump items
   (100 / 100; Haste 1 and Claw Booster 1, as his HUD costs show), Claw Mastery 11, Nimble Body max. JenkinsJob2's
   key 1 is Nimble Feet (-10 MP, Speed +10 for 30 s, a cooldown of 3 minutes), its key 2 Recovery (-15 MP, 72 HP over
   30 s, a cooldown of 2 minutes). **The final state is at the game's caps: Speed 140, Jump 120.**

## The user's goal (2026-11-28, their words)
"Design a two tier (hierarchical) Utility AI as the project's brain ... **design the execution part too, humanized
input**." "The behavior should be maximizing exp/hour while remaining humanlike." The project's first goal (CLAUDE.md):
"the most realistic software in the world that automatically plays in a 2D combat game setting". Standing rules kept
(`.claude/rules/brain.md`): no fixed timings; only input a real hand could make ("change WHAT keys are pressed rather
than how the driver emits them"); one press = one swing; our facing is a belief.

## The key path: two phases (the user, 2026-12-06)
"First goal is to use arduino keys just like in serve today." "P2 is using a second PC with the same arduino setup but
keys are sent there, P2 would require a perception overhaul for capture card perception (WIP)."
```
 phase 1 (M1-M3)  brain -> Motor -> key clock -> keyboard._send -> leonardo.Leonardo(COM8) -> USB-to-TTL adapter
                  -> the Leonardo -> USB HID -> THIS PC: the game here, grabbed by dxcam (today's perception)
 phase 2 (M4-M5)  the same up to the Leonardo; its USB plug sits in THE SECOND PC: the game there, seen by this PC
                  only through the HDMI capture card (PLAN-card-perception.md, done 2026-12-19: `neuro/card/`)
```
- **Phase 1, the first goal:** one PC. The Motor's keys leave exactly as `serve --arduino COM8` sends them today
  (`docs/arduino.md`): through `keyboard._send` to the board, which this PC sees as a USB keyboard. `--forward-keys`
  (the user's own keys through the same board) keeps working beside it. Without `--arduino` the same code sends with
  SendInput (tests, a PC without the board): no gate is measured there.
- **Phase 2** (the user's "P2"; not PLAN-second-pc's test P2, which is the link): the same board, adapter and
  commands - only the board's USB plug moves to the second PC, which carries no software of ours (PLAN-second-pc.md).
  This PC then sees the game only through the capture card. **Both of phase 2's inputs exist since 2026-12-19:** the
  card perception (PLAN-card-perception.md, every step closed; `serve --card --observe`, merged into `utility-build`)
  and the delay from a key to its picture (PLAN-second-pc P4). What they turned out to be, and what it changes in
  M4-M5: "Phase 2 as it turned out" below the steps' table.
- PLAN-second-pc.md held this plan (2026-11-29) for a re-evaluation against its findings. For the key path that
  re-evaluation is the table below, from the link's numbers on the board as it is flashed today (measurement 5).
  Its picture tests (P1, P4-P7) feed phase 2.

| What was approved on 2026-11-29 | Phase 1: the board in this PC (measurement 5) | Phase 2: the board in the second PC |
|---|---|---|
| The report grid is made in software: the clock sends on a 7.5 ms grid, within 0.1 ms (answer 1) | The board makes it. Its keyboard endpoint is polled every 8 ms (the value of the Logitech receiver it enumerates as), so this PC sees every key of the board on that grid whatever the bot's timing. A software grid in front of it would beat against it: **none is made**; the firmware's own 7.5 ms tick (`--arduino-tick`) stays off | the same board, the same grid; nothing can be read back there |
| The clock is its own process (answer 2): for the grid's 0.1 ms, and for a dead-man that outlives the bot | Both reasons moved to the board. What is left for the clock is to write each command at its due time, and an error there shows only as a key landing one poll (8 ms) later. **Proposed: a thread of the bot's process, gated on the board in M1; the process is the fallback** (question 4) | the same |
| The clock re-sends a held key (a keyboard's repeat) | Windows repeats the board's held key itself, as any keyboard's; `Leonardo.send` drops a key-down for a key already down. **No repeat is sent** | the second PC's own repeat (its delay and rate set by hand as this PC's: PLAN-second-pc, "The setup") |
| The dead-man lives in the clock: no heartbeat for 1.0 s, or its pipe closed | The board's: every key up 1.001-1.008 s after the last command. It covers the bot dead, the cable out, and - with the heartbeat tied to the Motor's tick (E2) - the hunt loop hung | the same; it is the only one that can act there |
| The focus guard before each send | stays (`Keyboard.focused`: the game in front on this PC; a lost link counts as "not focused") | no window of this PC to ask: the guard becomes "the card's picture shows the game in its place" (M4) |
| "Sent" = the SendInput time | the command's write time + the link's delay: 5.3 ms at the median, 9.0 at most (the poll's phase is not known per key) | the same; only the picture confirms that a key arrived - the board's answer does not (2026-12-17: it answers "done" for a key the second PC never got; stop rule 11) |
| Windows marks our keys injected (E6: not a goal) | not marked: all 62 key names arrive as a keyboard's keys, none flagged injected | the same |
| A frame's time = its grab | holds | its arrival minus **the card's lateness**, measured in the game by each run's own jumps ("Phase 2 as it turned out", 2) - not a constant, and not Notepad's key -> picture delay |
| The bot's keys are compared with the user's own keyboard's (the bank, a 7.5 ms grid) | the hand's statistics as approved; the keyboard's own statistics only between streams of one device - the user's keys forwarded through the board (E5, question 5) | the user's keys on the second PC exist on record only when forwarded from this PC: `neuro forward` writes them into a card recording (21 minutes on record since 2026-12-19) |

## In short
- **What your hands do, measured** (21.5 minutes of assassin keys, 41 minutes of spearman keys): every key event sits
  on a **7.5 ms clock** (your keyboard's own report rate); a jump-shot is a **chord** - the attack key goes down 37 ms
  after the jump key, the two holds move together (correlation 0.63) and either may come up first (349 / 356); one
  press's length predicts the next of the same key (correlation 0.25-0.45: a tempo); a change of direction has both
  walk keys down for a moment in a third of the cases; loot is tapped in bursts at one press per 172 ms.
- **What today's input layer does, measured** (`runtime/keys.py`, no game needed): it sends each key-down a median
  8.3 ms late (up to 16) and its holds are off by a median 7.6 ms, because its thread waits on Windows' 15.6 ms timer:
  **the holds it sends sit on a 15.6 ms grid** where yours sit on a 7.5 ms one. Its timings come from one skewed
  random factor per press, so the chord's two holds are unrelated and there is no tempo.
- **The design, three parts.** (1) **The key path** (amended 2026-12-06): a small **key clock** writes every key event
  to the Arduino board at its due time; the board is the keyboard - its USB poll is the report grid (8 ms), Windows
  repeats its held keys, and it releases every key by itself 1 s after the bot stops talking to it (the dead-man
  release), also when the bot dies. As approved on 2026-11-29 the clock was a process of its own making a 7.5 ms grid
  in software within 0.1 ms (as a thread the same code slipped 1.4 ms at the median and 9.4 ms at worst under load):
  with the board making the grid that is the fallback, not the first build (question 4). (2) A **gesture library**
  cut from your own recordings: a jump-shot, a turn, a loot burst are drawn as whole patterns (smoothed, never replayed twice the same, carried by a tempo), so what one hand
  does across keys is kept. (3) The **Motor**: the brain's one door to the keys - it places gestures on predicted
  moments (the next jump-shot is timed from the moment the body is free - the later of the swing's end and the landing
  we expect; inside a run your next jump press comes a median 0.09-0.15 s after it. Amended 2026-12-10: with Meba the
  two moments fell together, and the landing was taken for the cause), adds reaction delays, and refuses key combinations your hands never make.
- **How it is graded: a likeness score.** The same statistics tool reads your keys and the bot's; a small classifier
  is trained to tell 5-second windows of one from the other. The gate is that it cannot do so better than it tells
  two of your own captures apart. Then a short live check that the game takes the gestures as it takes yours.
- **Steps.** Phase 1, through the Arduino on this PC: M1 the Motor's shell and its key clock under today's brain; M2
  the style file, the gesture library and the likeness score (offline); M3 a short live check of the gestures. Phase
  2, the second PC, when the card perception exists: M4 the Motor with no game window on this PC; M5 the gestures there.

## Words
- **Key event:** one key going down or up. **Press:** a down and its up. **Hold:** the time between them.
- **Chord:** two keys pressed as one movement of the hand (jump + attack).
- **Gesture:** a short pattern of key events with their relative times: a jump-shot (with or without a walk key), a
  jump, a ground shot, a turn, a loot burst, a potion tap, a buff cast (the key tapped until it takes).
- **Intent:** what the brain asks for, with no timings: "jump-shot to the right, moving".
- **Anchor:** the moment a gesture is placed against: now, or an expected event (the landing, the swing's end).
- **Report grid:** a keyboard reports its keys on its own clock; the PC sees events only on that clock's ticks
  (yours: every 7.5 ms; the board's: every 8 ms, its USB poll).
- **The board, the link:** the Arduino Leonardo that a PC sees as a USB keyboard, and the serial line this PC
  commands it over (`neuro/leonardo.py`, a USB-to-TTL adapter, `--arduino COM8`; `docs/arduino.md`).
- **Phase 1 / phase 2:** the board's USB plug in this PC / in the second PC ("The key path").
- **Tempo:** a slow state that makes neighbouring presses alike (a fast stretch, a slow stretch).
- **Overlay:** a gesture played beside another without disturbing it (a potion tap during a flight).
- **Dead-man release:** no message from the bot for about a second -> every key up.
- **Style file:** one file per player and class holding their distributions and gesture instances
  (`styles/<name>.json`), built from the bank; the class profile (`profiles/<character>.toml`) says which key does what.
- **Likeness score:** how well a classifier separates the bot's key stream from the user's (AUC: 0.5 = cannot, 1.0 =
  always), beside the per-statistic distances.

---

## What was measured (2026-11-28)

### 1. Your key stream (`keys_anatomy.py`; assassin: `20261126_200826_2#0`, `20261126_202434_4#0`, `20261127_235920_1#2`; spearman: `20261121_000219_2#0`, `20261120_235747_1#0`, `20261128_194822_4#0`)
| What | Assassin (21.5 min, 7,851 events) | Spearman (41.0 min, 10,460 events) |
|---|---|---|
| the clock the events sit on (the period whose phases cluster most; R = 1 is perfect) | **7.5 ms, R 0.98** on the gaps (0.94-0.98 on the times of each capture) | 7.5 ms, R 0.97 on the gaps; over 30 minutes the phase drifts against the PC's clock (R 0.37 on the times) |
| holds, median (p10-p90) s | jump 0.18 (0.13-0.23), attack 0.14 (0.09-0.17), loot 0.09 (0.06-0.11), HP potion 0.11, MP 0.12, buffs 0.09 | attack q 0.10 (0.07-0.15), loot 0.08, jump 0.17, potions 0.11-0.14 |
| one hold against the next of the same key (correlation of the logs) | jump 0.41, loot 0.34, attack 0.31, potions 0.29-0.34; walk keys 0.01-0.12 | attack 0.33, loot 0.25, jump 0.31, potions 0.38-0.45; walk keys 0.05 |
| a log-normal's fit to a hold (KS distance; 0 = exact) | 0.19-0.24 for jump / loot / attack: not log-normal | 0.13-0.20 |
| the chord: attack-down minus jump-down | p10 0.007, **p50 0.037**, p90 0.090 s (n 705 of 803 attack presses; the attack first on 13) | (65 of 1,558: the spearman rarely shoots in a jump) |
| which of the chord's keys comes up first; its two holds | attack 349, jump 356; correlation 0.63 | - |
| what is held at a jump press | left or right 71 %, nothing 18 %, with up or down 6 % | - |
| a change of direction: new key down minus old key up | p10 -0.037, p50 +0.060, p90 +0.338 s; both down on 156 of 472 | both down on 183 of 506 |
| walk presses under 0.2 s (a turn or a nudge) | 283 of 937 | 291 of 1,334 |
| loot: presses in a burst; the gap inside a burst | median 7 (up to 50); p10 0.150, **p50 0.172**, p90 0.195 s | the same 0.172 s |
| attack presses inside a swing (a gap under 0.45 s) | 89 of 803 | 868 of 1,558 (the held-key habit) |
| key events a second | 6.1 (23 % of seconds hold 9 or more) | 4.3 |
| which keys go down while another is down | attack while jump is down 86 %; jump while a walk key 80 %; loot while a walk key 55 %, never with jump or attack; a buff key never with jump or attack; a potion key: nothing else down 36 %, a walk key 42 %, inside a chord 5 % | - |
| a potion press, seconds after the last jump press | p10 0.10, p50 0.57, p90 0.95: late in the flight or at the landing | - |

### 2. The jump (capture `20261126_200826_2#0`, with the tracker's state; `jumpshot.py`)
394 jump presses: 360 took off (19 pressed with nothing happening, 12 from a rope). On the same platform: air time
0.58 s, apex 79 px, 85 px forward at 153 px/s when a walk key is held (202 of 286), straight up otherwise (84). From
the press to the take-off: p50 0.049 s. From the landing to the next jump press: p10 -0.03, p30 0.06, p50 0.12, p70
0.38, p90 1.05 s (148 of 337 within 0.1 s). A cast's MP step shows 0.14 s after the attack press (p10 0.05, p90
0.24). Cast -> cast: 134 of 286 gaps lie in 0.55-0.80 s, their median **0.705 s** - the steady rhythm of a run of
jump-shots = 0.049 + 0.58 + about 0.08 s from the landing to the next press. (2026-12-10: one capture's numbers. The
press -> take-off delay is that capture's own offset, and the rhythm is the swing + the user's gap: parts 7 and 8.)

### 3. Today's KeyDriver (`keydriver_timing.py`: its real thread and clock, humanizing off, a send that only notes the time)
| Run | Key-down sent late by (ms) p50 / max | The hold's length off by (ms) p50 / max | The grid of the holds as sent |
|---|---|---|---|
| idle | 8.3 / 16.2 | 7.6 / 16.7 | **15.55 ms, R 0.95** |
| the main thread busy (10 ms of Python in every 16) | 9.2 / 22.3 | 9.6 / 23.9 | 16.6 ms, R 0.47 |
| the same, with a 1 ms Windows timer | 4.0 / 7.8 | 2.2 / 7.9 | none (R 0.30) |
Its thread waits with `Event.wait`, which wakes on Windows' 15.6 ms timer. `serve --arduino` runs this same thread in
front of the board today: its lateness is still there, then rounded up to the board's 8 ms poll. How that looks to
this PC is not measured - it is M1's "before" number.

### 4. A key clock that keeps time (`proto_motor_clock.py`: 300 events on a 7.5 ms grid, sleep then spin)
| Where it runs | Sent late after its tick (ms) p50 / p99 / max | The grid of the sent times |
|---|---|---|
| a thread of the bot's process, idle | 0.001 / 0.036 / 0.074 | 7.5 ms, R 1.00 |
| a thread, the main thread busy | 1.4 / 9.4 / 9.5 | lost (R 0.49) |
| **its own process, idle or busy** | **0.001 / 0.02-0.04 / 0.09** | **7.5 ms, R 1.00** |
`time.perf_counter()` is the same clock in both processes (checked: a child's reading lies between two of the parent's).

### 5. The Arduino link (added 2026-12-06; measured 2026-12-05 / 06 by the `serve-arduino` sessions - `docs/arduino.md`, tools in `tools/hw/`)
The board enumerates as the user's Logitech receiver; its commands come over the adapter (COM8, latency timer 1 ms).
| What | n | Measured |
|---|---|---|
| a key command -> the board's answer, each sent at once | 2,000 | median 1.87 ms, 90 % 2.27, max 2.58 |
| a key command -> Windows sees the key | 1,000 | **median 5.27 ms**, 90 % 8.15, **max 8.97** |
| the keyboard endpoint's poll (the report grid this PC sees) | - | **every 8 ms** (the receiver's descriptor; a stock Arduino: 1 ms) |
| the dead-man: the last command -> every key up | 5 | 1.001-1.008 s, each reported |
| release-all -> the key up | 5 | 7.9-8.0 ms |
| press / release pairs lost | 1,000 | 0 |
| key names arriving with the scan code SendInput sends, one down and one up, none flagged injected | 62 | 62 |
| the user's keys forwarded, 60 s of typing: typed by the board / came back / refused | 316 | 316 / 316 / 0; no key of the user's own keyboard got through (458 of 458 events let through were the board's) |
| live, `serve --arduino COM8`, today's KeyDriver and brain v2, 217 s: attack press -> the first hit sign | 49 | median 414 ms (two SendInput hunts: 425 / 430); the user: "indistinguishable from previous serves" |

Not measured: the grid and the holds as this PC's key hook sees them for a scripted key stream on today's firmware
(PLAN-second-pc P3 was taken on the stock firmware), with or without the perception running; a recording made with
`--forward-keys`; anything on the second PC.

### 6. The hands on three character states (added 2026-12-10; `amend_hands.py` -> `amend\hands\summary.md`, 153 rows)
The captures: **JJ2** = JenkinsJob2's reference `20261210_001917_1#0` (16.6 min; a swing of 0.75 s); **Meba** = M1
`20261126_200826_2#0` + M2 `20261126_202434_4#0` (0.55 s with the Booster) and M3 `20261127_235920_1#2`; **REF** =
Beeperz's reference `20261210_103325_2#0` (80.9 min; 0.60 s with the Booster), cut into 8 parts of 9.8 minutes of
play. Two floors say what "the same" means: M1 against M2, and REF's parts against each other. A distance is
Kolmogorov-Smirnov's D on a 30 ms lattice (part 9 says why).
| Statistic: median (p10-p90), n | JJ2 | Meba (M1 + M2) | REF | The floors: M1-M2; REF's parts, median / max | Reading |
|---|---|---|---|---|---|
| hold, jump (s) | 0.188 (0.150-0.241), 480 | 0.180 (0.127-0.225), 738 | 0.165 (0.128-0.225), 2,768 | 0.19; 0.22 / 0.59 | the hand's: every pair of states is nearer (D 0.07-0.25) than REF's own parts are |
| hold, attack | 0.135 (0.112-0.187), 417 | 0.135 (0.090-0.165), 600 | 0.127 (0.090-0.157), 1,751 | 0.15; 0.25 / 0.71 | the hand's (D 0.07-0.21) |
| hold, loot; the gap inside a loot burst | 0.090; 0.180 | 0.083; 0.173 | 0.082; 0.165 | 0.08; 0.16 / 0.41 | the hand's: one 7.5 ms step apart |
| one hold against the next (correlation): attack / loot / jump | 0.24 / 0.26 / 0.10 | 0.30 / 0.28 / 0.39 | 0.29 / 0.34 / 0.24 | attack 0.05; 0.15 / 0.40 | the tempo is there on every state (the jump's moves most: M1-M2 alone 0.29) |
| loot, or a buff key, with jump or attack down | 0-0.1 %; 0 of 192 on every state | | | | the hand rules hold everywhere |
| a change of direction: new-down minus old-up; both down | 0.007 s; 49 % | 0.060; 33 % | 0.060; 34 % | 0.06; 0.09 / 0.15 | JJ2 turns on the spot (30 % of its jumps have no walk key held, REF 5 %): drawn by context |
| the chord: attack-down minus jump-down | **0.067** (0.023-0.135), 370 | **0.037** (0.007-0.090), 560 | **0.052** (0.015-0.158), 1,491 | 0.02; 0.07 / 0.13 | **grows with the swing** (0.056-0.067 on REF without the Booster): drawn by recorded state |
| the gap between attack key-downs inside a run | 0.952 | 0.705-0.728 | 0.788 (0.922 without the Booster, n 44) | | **the swing + 0.15-0.22 s** on every state: part 8 |
| jumps with a shot | 77 % | 76 % | 54 % | 5.5; 4 / 10 | the map's (REF: 872 travel jumps, 382 on ropes) |
| attack presses a minute (minutes with play) | 26.5 | 43.1 | 25.7 | | the map's and the mobs' |
REF drifts inside itself more than the states differ: the attack hold's median by part is 0.113, 0.120, 0.113, 0.120,
0.128, 0.131, 0.157, 0.141 s; the walk hold's goes from 0.45 to 0.97 s. Double taps (two attack presses under 0.3 s
apart): M1 51 of 297, REF 57 of 1,366, JJ2 4 of 341. The attack key held 0.5 s or more: JJ2 31 holds (108 s), M3 22,
REF 10, M1 + M2 3. `keys_anatomy.py`'s "inside a swing" (a gap under 0.45 s) counted only double taps. A run of casts
is "gaps under 1.6 swings": a 1 s cut splits JJ2's runs at random (169 of its 341 gaps lie in 0.9-1.1 s).

### 7. The character's facts against the rule (added 2026-12-10; `amend_move_q1.py`: 1,624 jumps fitted with a parabola, walking and climbing as fitted lines)
| What | JJ2 (Speed 100, Jump 100) | Beeperz without Haste | Beeperz with Haste 1 (110 / 101) | The rule (docs/game_rules.md A1, A3) |
|---|---|---|---|---|
| walking, px/s (n stretches) | 150.7 (77) | 150.6 (76) | 162.7 (484; M1-M3: 160.6-161.9) | 125 x (Speed + 20) / 100 = 150, 162.5: **holds within 0.5 %** (`config.Nav.walk_speed` says 125) |
| climbing up, px/s | 120.1 (13) | 119.9 (12) | 129.7 (55) | fits Speed + 20 (no source has a rule) |
| the air time, fitted (s) | 0.564 (0.560-0.568) | 0.566 | 0.569-0.571 | 0.555 at Jump 100 |
| the apex, px | 77.3 | 77.3 | 78.9-79.9 | 77.0, 78.6 |
| gravity; the take-off speed, fitted | 1,944 px/s^2; 548 px/s | | 1,949-1,961; 554 | 2,000; 555. **The fit is 1,947 and 5.485 x Jump**: the air time and the apex both agree with it |
| sideways in the air with a walk key; such a jump's distance | 148.1 px/s; 85 px | 148.6 | 161.3; 88-94 px | = the walk speed; distance / (walk speed x air time) = 1.005-1.032 when the key is held to the landing |
| the swing: the lowest gaps between two casts' key-downs (n) | 0.765, 0.772, 0.773 (397); held casts 0.767-0.783 apart | M1 0.607-0.645 (82); REF 0.735-0.743 (138) | M2 0.615 (225); REF 0.607, 0.637 (1,435) | 0.75; 0.65 / 0.70; 0.55 / 0.60: never under the rule's |
| MP a cast; MP back | 8; +3 every 10.0 s | 16; +3 every 10.0 s | | the client files' `mpCon` |
| a touch: HP lost (a minute) | 37-69 of 510 (0.3) | REF 50-60 of 1,210 (0.8) | M1 102-139 (2.6) | - |
**Every key -> picture interval carries its capture's own offset:** the same jump takes off 0.013 s after the logged
press on JJ2, 0.033-0.038 s on M1-M3 and 0.080 s on REF, and the MP step's delay moves with it (0.111 / 0.14-0.16 /
0.194 s). Key -> key and picture -> picture intervals do not. So this plan's 0.049 s "press to take-off" and 0.14 s
"press to MP step" were one capture's numbers: such a delay is measured on the run itself (E7).

### 8. The rhythm, and what it is made of (added 2026-12-10; `amend_move_q2.py`, `amend_move_followup.py`; on the key log's clock)
| Inside runs of jump-shots: median (p10-p90) | JJ2 (166 cycles) | M1 (124) | M2 (105) | REF with the Booster (326) | REF without (20) |
|---|---|---|---|---|---|
| the swing by the rule | 0.75 | 0.55 (0.65 without the Booster: 30 % of M1) | 0.55 | 0.60 | 0.70 |
| cast to cast | **0.915** (0.85-0.98) | **0.728** (0.65-0.84) | 0.742 | **0.796** (0.73-0.95) | 0.817 |
| the landing (jump press + air time) minus the previous swing's end | -0.253 | -0.032 | -0.017 | -0.076 | -0.179 |
| the next jump press minus the later of the two | 0.094 (0.03-0.165) | 0.109 (0.04-0.23) | 0.147 (0.095-0.25) | 0.142 (0.08-0.255) | 0.039 (0.01-0.19) |
| the attack press minus the previous swing's end | 0.165 (0.10-0.23) | 0.155 (0.10-0.28) | 0.192 | 0.196 (0.13-0.35) | 0.117 |
| on the ground between two jumps (the picture only) | 0.349 | 0.147 | 0.165 | 0.215 | 0.201 |
| the steady rhythm (the median inside the gap histogram's main peak; its window) | 0.945 (0.82-1.10) | 0.705 (0.64-0.80) | 0.727 | 0.780 (0.70-0.88) | 0.784 |
- **The swing's end is the later moment in 795 of 807 cycles** (the 12 others on Meba, within 0.014 s). With Meba and
  the Booster the two fell together (0.02-0.03 s apart), which is why 2026-11-28 read the rhythm as "the jump's own
  cycle". It is **the swing + your gap**: 0.75 + 0.165 = 0.915, 0.60 + 0.196 = 0.796, 0.55 + 0.155 = 0.705.
- **No jump is pressed before the swing's end** (the earliest: -0.035 s, on every state). With a swing longer than the
  jump (JJ2) you add no jump and shoot no earlier: you stand 0.35 s and jump 0.09 s after the swing's end.
- **With no swing in the way** (travel jumps: no attack since 0.25 s before the press, no cast in the second before):
  the next jump press comes a median 0.13-0.25 s after the landing (p10 -0.04 to +0.07; before the landing on 2-19 %).
  Not a chain: 3 travel jumps in a row happen 1-6 times a capture.
- Not decided by these captures: whether a Booster is 1 tier or 2 by the footage alone (REF's lowest gap, 0.607 s, is
  under tier 3's 0.65, so 2 fits); the swing to better than about 0.03 s (the MP step jitters by 0.2 s).

### 9. The device and the rate (added 2026-12-10; `amend_rate.py grids | retime | rhythm | bot | moments`)
- **The grid:** 7.5000 ms on the gaps of all five captures (R 0.95-0.99). R on the times is no device statistic: the
  keyboard's phase steps across a pause (REF: 0.32 over the capture, 0.97-0.99 within a minute). November's captures
  sit on 2 of the grid's 4 phases in every 30 ms (holds of 82.5, 90, 112.5, 120 ms ...), December's on all 4, so a
  raw distance between the two groups is inflated (the jump hold: D 0.17 raw, 0.07 on a 30 ms lattice).
- **A different grid alone** (REF's events re-timed onto an 8 ms poll, the board's): the attack key's hold moves by
  D 0.131, loot's by 0.120, the gap inside a loot burst by 0.171 - 3 to 4 times the sampling floor (0.04); on M1 up to
  0.279. **After each stream's times are dithered by half its own grid's period** every statistic is at or under
  0.021 (M1: 0.070; with a 30 ms lattice on top: 0.031). Rounding alone does not do it.
- **A rhythm at the looking rate.** Your keys show none: R at 33.33 ms is 0.004-0.020 (random: 0.007-0.015), z over 3
  in 0-7 % of 60 s windows; your loot rhythm puts its own peaks near it (172 ms / 6 = 28.7 ms: R 0.19-0.24 on the
  loot presses alone). **The bot's keys in M1's live run are locked to its own ticks:** the phase of a key inside its
  tick has R 0.170 (n 336; random p95 0.091), downs and ups alike - brain v2's reaction pause is 5-30 ms wide on a 21
  ms tick; on an even 33.3 ms tick the same pause gives R 0.30 by arithmetic. A fixed-period test does not see it at
  uneven ticks (R 0.063 at the median period).
- **Looking 30 times a second** (the kept replays of M1 and JJ2 at every frame and at every second frame): the
  take-off is seen 0.012-0.016 s later at the median (JJ2's press -> air, p95: 0.053 -> 0.071-0.073 s); the MP step
  0-0.016 s later; **the landing 0.017-0.033 s later, because the tracker's stand test counts the fall since the last
  frame** (`graph.place`: at 30 every landing is one frame late and the air time reads 0.600 s for 0.582) - the rate
  session's to settle (`docs/prompts/bot-fps.md`, `stand_step`). A landing predicted as the take-off + the air time
  is within -0.07 .. +0.03 s of the landing seen on JJ2 (p5-p95), with long tails on Ant Tunnel IV (a flight cut
  short by another platform: -0.41 s).

---

## The design

### E1. Where it sits
```
the brain's action (PLAN-utility tier 2) or an old skill (brain/moves.py, travel.py)
   -> Motor (neuro/motor/motor.py):  play(intent, anchor) | hold(keys) | tap(key, secs, after)
        reaction delay or anchor -> the gesture player (gestures.py + library.py): key events with due times
   -> THE KEY CLOCK (motor/clock.py, a thread): each event written at its due time; the focus guard; the heartbeat
   -> keyboard._send -> leonardo.Leonardo (`--arduino PORT`): a 6-byte command on the serial line, as serve today
   -> THE BOARD: the key's USB report on its 8 ms poll; Windows' repeat of a held key; the dead-man release
   -> the game: on this PC (phase 1), on the second PC (phase 2)
   <- what was written and when, + the link's delay -> keys.jsonl of the run (the recorder's format, "inj": true),
      -> the tracker (our keys: the rope rule, "we took it", the measurers), -> the Motor's expectations (in the air
      until, swing until, facing)
```
(Amended 2026-12-06. As approved the clock was its own process behind a local pipe and its last hop was SendInput.)
The Motor has the KeyDriver's verbs (`hold`, `tap`, `busy`, `cancel_taps`, `held`, `release_all`, `lost_focus`, `want`,
`sent`), so brain v2, `goto` and `moves.py` run on it unchanged. `runtime/keys.py` stays until PLAN-utility's switch.

### E2. The key clock and the board (amended 2026-12-06)
- **The clock** is a thread of the bot's process, started by the Motor (`motor/clock.py`). It holds the events to
  come (id, key, down or up, due time), sleeps until ~1.5 ms before the next one and spins to it
  (`proto_motor_clock.py`'s loop), then sends it through `keyboard.Keyboard` -> `keyboard._send` -> the `Leonardo`:
  the path of `serve --arduino` today, so `--forward-keys`, the board's counters in a hunt's log and the pause on a
  lost link work unchanged. Events due together go out in their order. Cancel (ids) and release-all act at once.
- **No grid of its own.** The board's 8 ms poll is the report grid. The style file's period (7.5 ms, the user's own
  keyboard) is applied only where no board is in the path: the fake clock of the offline tests (E5) and the SendInput
  fallback - there as approved: an event goes out on the first tick at or after its due time, the grid's phase drawn at
  start and drifting slowly, a small jitter per send, both rates measured from the recordings in step M2.
  **2026-12-08 (the user): no grid on the SendInput path, and M2's simulations go through the board (DECIDED
  2026-12-08, 4-5); whether the offline fake clock keeps one is the amendment session's.**
  **2026-12-10: it keeps none.** No clock of ours makes a grid: an 8 ms poll moves the hand's statistics by 3-4 times
  their floor and dithering both streams takes that out (part 9), so the grid is the device's and comparing across
  devices is the likeness score's work (E5).
- **No repeat of its own** behind a board: Windows repeats the board's held key. (The SendInput fallback repeats as
  the KeyDriver does today, with the delay and rate read from Windows' own keyboard settings, `SystemParametersInfoW`.)
- **The focus guard** (phase 1): before each send the game must be the foreground window, else every key up and
  "focus lost"; a lost link counts the same (`Keyboard.focused`, as today). Phase 2 has no such window: M4.
- **The dead-man release: two links of one chain.** While a hunt runs, the board's heartbeat is sent from
  `motor.tick` (once a tick), not by the link's own free-running thread: a hunt loop that hangs stops feeding it, and
  the board lets go 1 s later - as it does when the bot's process dies or the cable is out. `motor.tick` itself
  releases everything first when its last call was over `deadman_s` (1.0 s) ago. Outside a hunt (serve idle, the
  user's forwarded keys) the link's own heartbeat runs as today. Today a hung loop keeps our keys held (REWORKS.md,
  "Execution": the idea taken from another bot) - behind the board too, because its heartbeat thread keeps beating.
- **"Sent"** = the command's write time + `Motor.link_ms` (config: 5.3 ms, measurement 5's median; the poll's phase
  is not known per key, so a key's time is known to about +-4 ms; re-measured when the board, the adapter or its
  latency timer changes). The Motor's expectations, the tracker and the measurers get this time.
- **Its log:** every write as a `keys.jsonl` line (`t` = "sent" on the run's clock, `key`, `down`, `"inj": true` =
  the bot's own key - Windows itself does not flag the board's keys - and `late` when the write was 0.5 ms or more
  after its due time), so `keys_anatomy.py` reads the bot's stream as it reads yours. Commands the board refused or
  did not answer and a dead-man are in the hunt's log line, as today.
- **The fallback, built only on stop rule 2:** the clock as approved on 2026-11-29 - its own process
  (`python -m neuro.motor.clock`, started with `subprocess`, a `multiprocessing.connection` pipe; events, cancel,
  release-all and a heartbeat in, the sent times out; no torch, no perception: it shares no GIL with the frame's
  work), which then owns the serial port, the `Leonardo` and, with `--forward-keys`, the forwarder's hook.

### E3. The style file and the gesture library
`tools/brain/style_fit.py CAP[@T0-T1] [CAP ...] --out styles/<name>.json` reads the bank's keys and each capture's kept
replay **with the character as it was recorded** (the file of `profiles/recorded/` that names the capture; a capture
no file names is refused) and writes (amended 2026-12-10: E7 says in what unit each part is kept):
- **device:** the grid's period, jitter and drift; the share of events that share a tick. It describes the keyboard
  the capture was typed on (the user's own: 7.5 ms). Behind a board the Motor does not apply it (E2).
- **gestures:** per kind, every recorded instance as its context and its times relative to the anchor key's down:
  | Kind | An instance holds | Context it is drawn by | Recorded today |
  |---|---|---|---|
  | jump-shot | attack-down offset, both holds, the walk key's own up or down inside it | walk key held or not; first of a run or continuing | 705 |
  | jump (no shot) | the hold; up-down offset and hold when it grabs a rope | travelling, grabbing a rope, dropping down | 253 |
  | ground shot | the hold | a walk key held or not | 98 |
  | held attack | the hold's length against the casts it gave (the key kept down: the game casts again with no new press) | the target needs 2 casts or more | 22 of 0.5 s or more on `20261127_235920_1#2` (median 1.1 s), 3 on `20261126_200826_2#0` |
  | turn | new-down minus old-up (negative: both down); a tap's hold | in a chord or between gestures | 472 changes, 283 taps |
  | loot burst | the number of presses, each hold and gap | walking or standing | 78 bursts, 838 presses |
  | potion tap | the hold; its place after the last jump press | in a flight, walking, standing | 171 |
  | buff cast | holds and gaps of the taps until the cast's HUD step | - | 12 casts, 45 taps |
- **tempo:** per key family, the correlation of one press with the next (measurement 1).
- **after the body is free** (2026-12-10; it was "anticipation"): the gap from `free_at` - the later of the swing's
  end and the landing (E7) - to the next jump press (a median 0.09-0.15 s on five states, p10 0.03-0.095, p90
  0.165-0.255) and to the next attack press (0.155-0.196 s), by "continuing a run" or not; after a jump with no shot,
  the gap from its landing (0.13-0.25 s). All on the key log's clock: the landing is the jump press + the air time,
  never a frame's time (part 7's offset).
- **reaction:** stimulus -> first key delays. Measured so far: a mob in the hit box in front with no swing running ->
  the cast: p50 0.11, p70 0.22, p90 0.70 s. The others (a drop landing near, HP falling under the line, a platform
  cleared) are fitted in PLAN-utility's step 6 from the events; until then one default (a normal with an
  exponential tail, never under 0.08 s).
- **the hand table:** which keys go down while which are down, and how often (measurement 1's last rows).

**A draw** (`library.py`) = a smoothed bootstrap: one recorded instance of the wanted context and of the attack-speed tier nearest
to ours (E7) chosen at random (never
the one used last), each of its times moved by a small random amount scaled to that time's spread among the
instances, then stretched by the tempo. The tempo is one slow number per key family that moves a little at every
press (an autoregression whose strength is the measured correlation), so a stretch of quick presses stays quick for a
while. Whole instances keep what a per-key distribution loses: the chord's 37 ms, the two holds moving together,
which key comes up first. Nothing is replayed verbatim, and no grid is added: the board makes its own (E2).
With humanizing off (tests): each kind's most central instance, no grid, no reaction delay.
**As built, three differences from the text above - each ACCEPTED in the gate session of 2026-12-11 (APPROVED with
the gate, E5 e):** (1) *the instance is taken by rank under one hand tempo*, not at random and then stretched: every
instance is still taken equally often, so the holds' distribution, the chord's offset and which key comes up first
stay the recorded ones, where a stretch would scale all of an instance's times together (its offset too); one tempo
for the jump and the attack key because a chord's jump hold predicts the next chord's attack hold almost as well as
its own. (2) *"follows a jump" ends 0.6 swings after the landing*, not 1.5 s: it is the horizon that makes an attack
press continue a run (1.6 swings); later than that the next gesture is the brain's decision, not a drawn gap. (3) *a
jump key held 0.5 s or more is a held key the brain owns* (`hold`): the game hops again while it is down, so its
length is a decision, not a gesture's timing. The jump presses that do nothing are played (`noop_jumps`, the user,
2026-12-11).

### E4. The Motor: the brain's one door to the keys
```python
motor.play(intent, anchor=None)   # JumpShot(side, moving), Jump(side, moving), GroundShot(side), Turn(side),
                                  # HeldShot(side), LootBurst(n), Tap(role), BuffCast(role)  -> a handle (done / cancelled / refused)
motor.hold(keys)                  # the walk and climb keys to keep down (replaces the last set)
motor.tap(key, secs, after=0.0)   # the old verb (brain v2, moves.py)
motor.cancel(handle), motor.busy(role), motor.held(), motor.release_all()
motor.expect                      # what follows from the keys really sent: in the air until t, swing until t, facing
motor.tick(now)                   # once a tick: the heartbeat; reads what the clock sent -> motor.sent_events
```
- **Roles, never keys:** an intent names a role of the class profile (attack, jump, loot, an item's `use`, a buff's
  skill); the Motor looks the key up (`profiles/<character>.toml`).
- **Anchors** (amended 2026-12-10): `anchor=None` = now + a reaction delay (half a frame period and the tick's own
  time taken off it: E7). `anchor=("free", gap)` = `motor.expect.free_at` - the later of the swing's end (the cast's
  "sent" time + `us.swing_s`) and the landing (the take-off + `us.air_s`; the take-off = the jump's "sent" time +
  `us.takeoff_lag_s`, corrected by the first air frame) - + a gap drawn from the style's table; `("landing", gap)` and
  `("swing_end", gap)` name one of the two. So a run of jump-shots keeps your rhythm - the swing + your gap: 0.915 s
  on JenkinsJob2, 0.796 s on the reference - without waiting to SEE a landing, on any character. When perception then
  shows otherwise (knocked back, no floor), the brain cancels the handle and plans again.
- **The hand rules:** a gesture needing a combination the hand table never shows is held back until it fits: no
  loot press while jump or attack is down, no buff key in a chord; a potion tap is placed in its own window of the
  flight (0.10-0.95 s after the jump press) and not within 60 ms of a chord's downs - unless the brain marks it
  urgent, when it goes at once.
- **The game's own rules stay** (rules/brain.md): one press = one swing; a direction key released during a swing is
  dropped, so a turn is sent before the chord, never inside a swing; a held attack key casts again with no new
  press (the profile's `hold`).
- **Expectations, checked by the brain** (windows amended 2026-12-10): each cast expects its MP step - the skill's
  cost from the facts - within `us.cast_lag_s` + 0.2 s + one frame period (0.35 s + a period until measured); each
  jump its take-off within `us.takeoff_lag_s` + 0.05 s + a period (0.12 s until measured); the facing follows the walk
  keys sent. A miss is an event for the brain, not a retry inside the Motor.

### E5. The likeness score (`tools/brain/likeness.py`)
- **The statistics:** `keys_anatomy.py`'s, per stream: the grid's period and R, each key's hold quantiles, the hold-
  to-next-hold correlations, the chord's offset and which key comes up first, the correlation of its holds, the
  direction change's gap and overlap share, the loot burst's period and sizes, events a second.
- **The distances:** per statistic, the two-sample distance (KS) between a bot stream and a user stream.
- **The classifier:** a logistic regression on the statistics of 5-second windows (numpy or torch: the environment
  has no scikit-learn), trained on some captures, graded on others. Reported as AUC, always beside **the same
  classifier telling two of the user's own captures apart**: that number is the floor (a player differs from
  session to session), and the gate is set against it.
- **The re-synthesis test (offline):** the intents are cut from a capture of the user's (a jump-shot here in this
  context, a loot burst of 7 there, a walk key from t1 to t2); the Motor plays them on a fake clock; its stream is
  compared with that capture's own keys and with a capture it was not fitted on. Today's KeyDriver is put through
  the same test for the "before" number.
- **The hand's statistics and the keyboard's (2026-12-06).** The grid's period and R and the share of events on one
  tick describe the keyboard, not the hand: the bank's captures were typed on the user's own keyboard (7.5 ms), the
  bot's keys come from the board (8 ms). They are reported for every stream, but they enter the distances' gate and
  the classifier only between streams of one device. Offline both sides have the recordings' grid (the fake clock
  applies it), so M2 is graded as approved. Live, the bot's stream is what this PC's key hook saw
  (`runtime/keylog.py`), and its device side is graded against a recording of the user's own play through the board
  (`serve --arduino PORT --forward-keys`, F5 / F6: question 5); until that recording exists the live likeness is
  gated on the hand's statistics and the two grids are only reported. In phase 2 no hook can run on the game's PC:
  the bot's stream there is the Motor's own log.

- **Amended 2026-12-10.** (a) **Every stream is dithered before its hand statistics are taken:** each event's time is
  moved by a uniform plus or minus half that stream's own grid period (3.75 ms for the bank's, 4 ms for the board's,
  3.75 ms for the fake clock's, which has none), and the distances are taken on a 30 ms lattice - part 9's
  measurement (an 8 ms poll alone: D up to 0.28; prepared so: at most 0.03). So the hand's statistics are graded
  across devices, and question 5's recording is not needed for them. The device's statistics are reported, never
  gated: the period and R **on the gaps**, the share of events that share one report (yours 0.8-1.1 %; an 8 ms poll
  1.4-1.9 %).
  (b) **The check against the bot's own ticks:** the phase of each key event inside the tick it follows (the run's
  `ticks.jsonl`; offline: the harness's ticks) has R at most sqrt(3 / n), the 95th percentile of random phases (M1's
  live run with brain v2: 0.170 against 0.091). And blind, as another program would test it: R of the key times at the
  looking period over 60 s windows, z over 3 in at most 10 % of the windows (yours: 0-7 %).
  (c) **The fit and the grade** (stop rule 3 as amended): fitted on REF's parts 1, 2, 4, 5, 7, 8, on JJ2's first and
  last thirds, on M1 and M3; graded on REF's parts 3 and 6, JJ2's middle third and M2. Each graded stretch is
  re-synthesized with the facts of its own recorded state and held against the floor of its own state (the graded
  stretch against the fitted stretches of that state). The harness hands the Motor its intents only at ticks, 30 a
  second, as the live brain will.
  (d) **Through the board for the gate** (DECIDED 2026-12-08, 5): development and the three states' tables run on the
  fake clock; the gate's last row plays REF's part 3 re-synthesized (9.8 minutes) through the real clock and the board
  in two runs of at most 5 minutes (stop rule 6; the keys typed as F13-F24 and read back by this PC's hook) and grades
  the stream the hook saw.

- **(e) The gate against the user's own range - APPROVED 2026-12-11 (the user: "OK on the gate as PROPOSED")** (it replaces "within the
  floor + 0.05" for the hand statistics, the AUC and the rhythm; decision 1 of "Step M2"; the user: "the motor shouldn't
  attempt to be an exact 1:1 match of my own keys"). Words: *the user's own range* of a row, for a graded stretch G =
  the values that row takes when each OTHER stretch of the user's in that state (REF: the 7 others, JJ2 and M: the 2
  others) is re-sampled in 30 s blocks to G's length and held against G, 1,000 times a stretch
  (`tools/brain/m2_gate.py`, the table `work\motor\m2\gate\null.md`). *The bot's value* of a row = the median over
  the seeds of the bot's distance to G (the seeds together, never one seed).
  - **The hand:** a graded stretch passes when at most 2 of its judged hand rows are *unusual* (the bot's value above
    95 % of the user's own range) AND no row is *beyond* it (above the largest value in the range). **A row is judged
    only when at least 5 % of its range's re-samples are judged** (the user, 2026-12-11, decision 1 of "Step M2": a
    range of almost no values says nothing - JJ2-2's `hold.buff` had 2 of 2,000; `m2_gate.RANGE_MIN_SHARE`).
  - **The classifier:** the bot's AUC against G (the median over the seeds) is not above 95 % of the user's own range
    of AUCs against G.
  - **The steady rhythm:** the bot's median (over the seeds) lies inside the middle 99 % of the user's own rhythm
    medians of that state (G's own re-samples included). It is a check of the Motor's rule of the rhythm; it tells no
    stream from another (the KeyDriver replays the user's times and sits 0.01-0.02 s from G).
  - **The machine tells stay strict and are judged by the arithmetic of random key times, not by the user's range:**
    the tick-phase check on the events of a stretch's seeds taken together: n x R^2 at most 4.6 (random phases pass it
    99 times in 100; the old bound, 3.0 a seed, failed a random stream once in 20 - on 12 runs, one miss in two gates);
    the blind check: the sum of n x R^2 over the 60 s windows of the seeds together at most the 99th percentile of
    Gamma(N windows, 1) (each window's value is Exp(1) for random phases - measured on the user's 109 windows: mean
    0.973, 4.6 % over 3; the old "10 % of windows over 3" failed three of the user's four graded stretches on one
    window). Nothing replayed: 0. Deterministic with humanizing off. A draw's cost. As they were.
  - **How it was kept blind:** the range, the rule and its thresholds were set from the user's 14 stretches and
    today's KeyDriver alone; `m2_gate.py` and `m2_gate_rules.py` open no stream of the Motor and no `grade*.json`. The
    planner had read the old gate's table of the bot (it is in "Step M2"); no candidate rule was scored on the bot
    before the OK.
  - **What it cannot see** (the price of the user's direction): a steady 10 % change of the holds, and a chord's two
    holds made independent, lie inside the user's own spread from stretch to stretch (the power table, "Step M2").

### E6. What this plan does not do
The mouse (PLAN-mouse-logger.md is another session's; the board has mouse commands, the Motor sends none); fatigue
over hours (wanted later - the user, 2026-12-10: "I want to model this but later down the line when we have a working
product"; their design: the hold time moving inside a slightly moving range, rising up to a point and falling after
rests, and the rests growing as the session lengthens - "sounds very human to me"; the reference's drift, "Questions"
6, read by the user as "setting into a relaxed pace"); typing chat; a second keyboard layout. Hiding that input is injected was "not a goal" on 2026-11-29;
through the board no key is marked injected - a property of the path (measurement 5), nothing this plan builds. The
board's firmware, its USB identity and the forwarder's rule (`forward.py`'s docstring) are `serve-arduino`'s: used as
they are (stop rule 7). The card perception and the second PC's own measurements are PLAN-card-perception's and
PLAN-second-pc's: phase 2 uses their results. The closed-loop movement skills (`moves.py`, `travel.py`) keep their
logic and only send their keys through the Motor.

### E7. The character as a variable: which number is read from where (2026-12-10, APPROVED)
The user (2026-12-08): "I imagined the attack speed, range, move speed, jump height to be variable, not a model matched
exactly on Beeper's state ... But the core principles and gameplay stay." So no number of one character is written
into the code or into a gate. Each comes from one of three places.

**1. The character file and the client files -> the facts registry (`track/facts.py`): calculated, never tuned.**
`profiles/<character>.toml` lists the weapon, every skill with its level, and the Speed and Jump its items give; a
running buff adds its bonus while it runs (DECIDED 2026-12-08, 8). Checked against the footage in part 7.
| Fact | How it is calculated | JenkinsJob2 (level 13) | Beeperz, the reference | The final state (DECIDED 9, 11) |
|---|---|---|---|---|
| `us.speed`, `us.jump` | the file's base + the bonus of each passive and each running buff | 100, 100 (Speed 110 for 30 s after Nimble Feet) | 110, 101 with Haste 1 | 140, 120: the caps |
| `us.walk_speed` px/s | 125 x (Speed + 20) / 100 | 150 | 162.5 | 200 |
| `us.climb_speed` px/s | Speed + 20 | 120 | 130 | 160 |
| `us.jump_speed` px/s; `game.gravity` | 5.485 x Jump; 1,947 px/s^2 (both measured: part 7; the rule's 5.55 and 2,000 kept beside them) | 548 | 554 | 658 |
| `us.air_s`; `us.apex_px` | 2 x jump speed / gravity; jump speed^2 / (2 x gravity) | 0.563 s; 77 px | 0.569 s; 79 px | 0.676 s; 111 px (no footage above Jump 101) |
| `us.hop_px`: a jump with a walk key held to its landing | walk speed x air time | 85 | 92 | 135 |
| `us.attack_speed`; `us.swing_s` | the weapon's tier + a running Booster's change; 0.80 s x (10 + tier) / 16 | 5; 0.75 s | 2; 0.60 s (4; 0.70 s without the Booster) | 2; 0.60 s |
| `us.throw_px`, the reach R | 200 + Keen Eyes' `range` at its level | 300 | 400 | 400 |
| the throw's shape, `us.throw_band` (**rewritten 2026-12-14: PLAN-utility "2b-0, measured", line 8, approved by the user 2026-12-13**) | **the band:** a mob's body box overlapping a band that begins 65 px in front of our x, its centre line 28 px above our feet, its half height 12.25 px at the start + 1 px per 4 px forward, ending at R - from our x and feet **where the game takes the attack key** (the key-down + `us.takeoff_lag_s`), standing or in the air; a mob on the platform above is reached by the band's widening, from our feet at the attack key (meowdb's numbers, graded on our footage: `docs/game_rules.md` F3). **Replaced for the brain, kept as the tracker's (`us.throw_box`; `track/events.py` credits hits with it):** sideways a mob's body box inside 0..R in front; up and down 75 px above to 110 px below our feet at the cast's moment - "in a jump our feet are up, so a mob on the platform above can be hit" (PLAN-utility measurement 7) | top 99 px up, bottom 43 px down at R 300 | 124 / 68 at R 400 | 124 / 68 |
| a cast's MP; a buff's length and cooldown | `skills.json` at the skill's level | 8; no buff to keep up (Nimble Feet and Recovery have cooldowns) | 16; 100 s | 16; 300 s |
| `game.punch_px`, `game.punch_back_px` | **87 and 11, MEASURED (2026-12-13, PLAN-utility "2b-1, measured"; approved by the user):** a cast from the ground punches with a mob's centre up to 87 px in front of our x and up to 11 px behind it. Replaced: 65 (the user, 2026-11-28; meowdb), kept beside the fact as its rule | | | |

**2. The run itself: measured live, a `fact` with its n, never copied from a recording.** The delay from a key's "sent"
time to what the picture shows - `us.takeoff_lag_s` (jump press -> the first air frame) and `us.cast_lag_s` (attack
press -> the MP step) - because it holds the path's own lag (part 7: 0.013-0.080 s between three recordings on one
PC) and a frame's age; a mob kind's casts a kill; a potion's step; EXP a second. Each starts from a config value and
takes the run's median after 5 cases.

**3. The style file (`styles/<name>.json`: the player), in units that hold no character:**
- **Seconds, for what the hand does** - the same on both characters within one capture's own drift (part 6): every
  key's hold, the tempo, the loot burst, the reaction delays, the gaps after the body is free (part 8).
- **Whole instances, by recorded state.** A jump-shot's instance keeps the capture it was cut from and that capture's
  facts (`profiles/recorded/<character>-<date>.toml` names the capture). A draw takes instances of the attack-speed
  tier nearest to ours (the chord's offset is 0.037 / 0.052 / 0.067 s at a swing of 0.55 / 0.60 / 0.75 s); a kind with
  under 30 instances at that tier takes the next tier's too. The final state's tier is the reference's: 1,491 chords.
- **Fractions of a fact, for space:** a distance in units of R, a jump's travel in units of the hop.
- **Situations, for choices** (PLAN-utility B5): never a share per map or per character.

**The rule of the rhythm** (it replaces "the jump cycle"): the body is free at `free_at` = the later of the swing's end
(the cast's press + `us.swing_s`) and the landing (the take-off + `us.air_s`); the next gesture of a run starts a
drawn gap after it. On JenkinsJob2 the swing ends 0.25 s after the landing, on the reference 0.08 s after it. **At the
final state the landing comes 0.03-0.04 s after the swing's end** (0.676 s in the air against 0.052 + 0.60 s) - a case
no footage holds (question 8): the same gap is used after it, giving a cycle of about 0.80 s, and the first footage
with Haste 10 or more checks it.

**The rate** (the user, 2026-12-10: the bot looks 30 times a second, `--bot-fps`; recordings stay 60):
- Every window in this plan is in seconds; nothing counts frames or ticks; the rate is the one config value the rate
  session builds (`docs/prompts/bot-fps.md`, branch `bot-fps`; M3 needs it merged).
- A frame is up to one period old when the brain sees it. Where a delay is drawn from the user's (a reaction), half a
  period and the tick's own time are taken off it, never under 0.02 s; where a delay is measured on the run (the lags
  above), the frame's age is already in it. A landing is never waited for: it is the take-off (the first air frame's
  time minus half a period) + `us.air_s`.
- **No key event is due at a fixed lag after a frame.** Every due time is an anchor plus a draw whose spread is at
  least one frame period; what would be due sooner (a key let go at once) gets a uniform 0..1 period added. The
  likeness score checks it against the run's own ticks (E5).

---

## Steps (one executor session each: Opus; branch `motor-build`)
Every step: its own tests green (`tests/test_motor_*.py`; the whole suite when `runtime/` changes), the `bot speed`
line reported, the numbers written under the step in this file, live runs only with the user watching. A gate
missed: stop (stop rules). **The branch** `motor-build` exists since 2026-12-08: off `dev` at 84ce845
(the tracker and the Arduino key path are both in `dev`), with `utility-plan` merged in (this file, PLAN-utility.md,
`tools/brain/`); its worktree is `.claude/worktrees/motor-build` (no `runs\`, no `assets\scene` there: the bench's
replay and the live runs use the main folder's - claude_architecture.md, "What a worktree lacks here").
**Phase 1** = M1-M3, on this PC through the board (done). **Phase 2** = M4a, M4b, M5, the second PC: on
`utility-build`, where `motor-build` and the card perception are merged; their rows were rewritten on 2026-12-19
("Phase 2 as it turned out", below the table) and **APPROVED 2026-12-20**.

| # | What | Gate | Effort |
|---|---|---|---|
| **M1** | **Phase 1. The Motor's shell and its key clock, through the board.** `motor/clock.py` (the thread: due times, sleep then spin, cancel, its log), `motor/motor.py` with the old verbs, the heartbeat from `motor.tick`, `--motor new` for `run` / `serve` / `goto` beside `--arduino PORT [--forward-keys]`; `tools/hw/motor_bench.py` (a scripted key stream through the Motor and the board, read back by this PC's key hook; `--driver old` = today's KeyDriver); our sent keys handed to the tracker (`Us.update(..., keys=)`, the measurers, the events of `track/events.py`: casts and our hits need them - PLAN-tracker step 9's duty, the user 2026-11-29) | **Tests** (a fake serial port: no board, no game): the old verbs' behaviour as `tests/test_keys.py` states it; behind a board no second key-down for a held key; focus lost or the link lost -> every key up within one tick; no heartbeat once the ticks stop, so the fake board's dead-man fires 1.0 s later, and a `motor.tick` after a gap over 1.0 s releases first; no key left down after stop; the bot's release leaves a key the user holds through the forwarder; `tests/test_leonardo.py` and `test_forward.py` green, unchanged. **Timing on the board** (no game: the board in this PC, Notepad in front, the user's hands off, the real perception running in the main process - `tools/perf/bench.py`'s replay, in the main folder; 5 minutes of the keys of `20261126_202434_4#0`): a command written after its due time p99 <= 1.0 ms, max <= 8 ms (one poll); seen by this PC's hook after its due time: p50 / p99 / max reported beside measurement 5's 5.27 / 8.97 ms, no key over 18 ms; a hold as seen within 9 ms of the hold asked on >= 99 % of presses; 0 keys lost, doubled or out of order; 0 flagged injected; the grid as seen (period, R) and the same numbers for today's KeyDriver (`--driver old`, the "before") reported. **Live** (`serve --arduino COM8 --motor new`, brain v2, 3 minutes on the map and character of the comparison hunt `runs\v2\20261205_233507_1`): the hunt runs as before by the user's eye; `keys.jsonl` written; 0 keys down longer than 3 s but walk keys; the board's line: 0 refused, dead-man 0; `late` p99 <= 1.0 ms; F8 during a held walk key leaves nothing down (the stuck key of 2026-12-06), once more with `--forward-keys`. `bot speed` not slower than the baseline | high |
| **M1b** | **The character's facts** (new 2026-12-10; no key is pressed). `track/facts.py` calculates what E7's first table lists from the profile and the client files (walk, climb, jump speed, air time, apex, hop, the reach, the throw's box; gravity and the jump's factor as measured, the rule's numbers beside them), and again whenever a buff is cast or runs out: the buffs running (the events' buff casts + each buff's length from the files) are handed to `add_profile(active=)`, so `us.speed`, `us.jump`, `us.attack_speed` and what follows from them change as `fact` events. The live lags (`us.takeoff_lag_s`, `us.cast_lag_s`) join `track/measure.py`; a measured walk or air time that leaves its calculated value by over 3 % is a log line naming the fact (the profile lacks an item or a buff), not a new value. `config.Events`' reach and flight, measured for one character, come from the facts: the box of E7, and the hit and die poses' delay as a share of the swing + the star's flight a px + the path's lag (fitted in this step on the five kept replays; this session's first look: 0.58 and 0.76 of the swing, 1.1-1.4 ms a px). `tools/brain/capload.py` gives a capture its recorded character | **Tests:** the three recorded states give E7's table (walk 150 / 162.5, air 0.563 / 0.569, apex 77 / 79, hop 85 / 92, swing 0.75 / 0.55 / 0.60, reach 300 / 400) and the final state's column; Haste cast and run out = two `fact` events for each of speed, walk, climb, hop; a Booster's for the swing; Nimble Feet's 30 s; a buff whose level is "?" adds nothing and is named. **Against the footage** (the five kept replays, no GPU): the calculated walk within 1 % of part 7's, the air time within 0.01 s, the apex within 2 px, the hop within 5 %, climbing within 2 %; no gap between two casts under `us.swing_s` but the double MP steps part 7 names, each listed; the mob that reacted inside the box on >= 99 % of casts. **The events** (`tools/perc/track/replay_events.py`): on the two Ant Tunnel IV captures every row of PLAN-tracker step 5b as it was, or one case apart with the case named; on JJ2's and REF's kept replays the casts confirmed, our hits and "by us" by chance reported, by chance <= 1.5 % (step 5b: 0.97 / 0.88 %). `bot speed` not slower than the baseline | high |
| **M2** | **Phase 1. The style file, the gestures, the likeness score** (amended 2026-12-10; needs M1b). `tools/brain/style_fit.py` (each capture with its recorded state: E3, E7), `motor/library.py` (instances by tier), `motor/gestures.py`, the anchor "free", the hand rules and the frame rule in `motor.py`, `tools/brain/likeness.py` (dithering, the 30 ms lattice, the classifier, the two tick checks), the re-synthesis harness with its 30 ticks a second | **Fit and grade** as E5 (c) (stop rule 3). **Per graded state** (REF's parts 3 and 6; JJ2's middle third; M2), on the fake clock: every hand statistic of E5 within that state's floor + 0.05 (the table printed); the classifier's AUC <= that state's floor AUC + 0.05, today's KeyDriver's beside it; the steady rhythm (the median of the cast -> cast gaps between the swing + 0.07 s and the swing + 0.33 s) within 0.03 s of the graded stretch's own; the tick-phase R <= sqrt(3 / n) and the blind check (E5 b); a landing predicted from the take-off at every second frame within 0.035 s of the landing seen at every frame on >= 90 % of JJ2's same-platform jumps. **The final state** (no footage: arithmetic only): with E7's last column, 10 synthesized minutes hold no jump key-down before `free_at`, no attack key-down inside a swing beyond the user's double-tap rate, and a steady rhythm = the later of the swing's end and the landing + the drawn gaps, within 0.03 s. No instance replayed: in 10 synthesized minutes no three neighbouring events share their gaps to 0.1 ms with a recorded instance. Deterministic with humanizing off. A draw costs <= 0.05 ms. **Through the board** (E5 d; the user's go, Notepad in front, two runs of at most 5 minutes): the stream this PC's hook saw passes the same statistics table and AUC as the fake clock's for REF's part 3; `late` p99 <= 1.0 ms; 0 keys lost, doubled or out of order; the grid as seen and the share of events in one report reported | xhigh |
| **M3** | **Phase 1. The gestures live, through the board, on JenkinsJob2** (amended 2026-12-10; needs the rate session merged: the bot at 30 a second). `python -m neuro motor-check --character JenkinsJob2 --arduino COM8` on Perion Street Corner (its reference's map; question 9), about 90 s on a quiet stretch of the long floor, the user watching: walk both ways 3 s each, turns, 6 jumps in place, 6 with a walk key, a run of 12 jump-shots at nothing, 3 ground shots, the attack key held through 4 casts | **Works on any character** (pass / fail; every number from the facts of the profile in use): a take-off after >= 95 % of the jump presses made standing with no swing running, inside the run's own median lag +- (one frame period + 0.02 s), the median <= 0.12 s; an MP step of the skill's cost after >= 95 % of the attack presses made with MP for a cast and no swing running, within 0.35 s + a period; the held key casts every `us.swing_s` +- 0.05 s; in the run of 12 no jump key-down before the swing's end, and the median cast -> cast gap within 0.04 s of `us.swing_s` + the style's two gaps for that state (JenkinsJob2: 0.75 + 0.094 + 0.067 = 0.91 s; the user's own: 0.915); measured against calculated: the walk within 3 %, the air time within 0.02 s, a walking jump's distance within 8 % (150 px/s, 0.563 s, 85 px); the facing belief right on every shot (the star flies where we believe: by the user's eye); the tick-phase R <= sqrt(3 / n) (E5 b); the board's line: 0 refused, dead-man 0; `late` p99 <= 1.0 ms; nothing down at the end. **Like the user** (reported beside JJ2's reference, not gated): the live stream's hand statistics by M2's table (this PC's key hook's log, dithered), the chord's offset beside the user's 0.067 s, the grid as seen | medium |
| **M4a** | **Phase 2. The second PC's key path made trustworthy** (new 2026-12-19; no code in `neuro/`; the user at both PCs, about an hour; the board's USB plug in the second PC, `neuro forward` closed). What the Motor's live rows rest on: the key lost after a pause ("Phase 2 as it turned out", 3), PLAN-second-pc's P7 (the user, 2026-12-19: "Folded into M4") and the day's numbers. Tools: `tools/hw/lost_key.py` (exists, tested), `tools/hw/delay.py`, a new `tools/hw/p7_keys.py` (exact key sequences written straight to the board; in the game beside `record --card`, which keeps the frames) | **The lost key: no test series (the user, 2026-12-19: "lets skip the lost key testing, if we ever have an issue remind me about device manager suspend check. You can check it but no extensive tests").** The runs of 2026-12-19 ("Phase 2 as it turned out", 3: nothing lost) stand and no pause runs are added; at most one short look (the setting below read by the user; one pause's first tap with `lost_key.py`), never a series. A key seen lost in any run of M4a-M5 (stop rule 11): stop and remind the user of the first thing to check - on the second PC, by the user's hand, the keyboard device's own "Allow the computer to turn off this device to save power" (Device Manager; the power plan's USB selective suspend was already off on 2026-12-17: the user). The firmware (stop rule 7's exception) only on the user's word after that. **P7, in Notepad** (`p7_keys.py`, read from the card's picture): M held 3.0 s - the characters counted and the first repeat's delay give the second PC's repeat delay and rate, each within 10 % of this PC's (PLAN-second-pc, "The setup": set by hand as this PC's), else the user sets it and the row runs again; four letter keys down 20 ms apart and up together - each shows once before any repeat, 5 of 5. **P7, in the game** (Neuralz on Henesys Hunting Ground II's bottom floor, stars and MP stocked, `record --card` running, the user watching its window): the attack key held 3.0 s - an MP step of the skill's price for each `us.swing_s` in it (4), 3 of 3; a walk key held 3.0 s - 450 px within 3 % and no look without movement inside it, 3 of 3; a chord, the attack key 37 ms after the jump key - a take-off for each and an MP step for at least 9 of 10, the one without named with its frames; both walk keys down (one, the other 0.2 s later, the first let go 1 s after that) - what the character does on each of 5, a row of frames each, beside the bank's own cases of that pattern (the user's keyboard on this PC: a third of the user's turns): the user's word that it is the same. **The day's numbers:** `delay.py keys COM8 card`, 3 x 60 presses, the game behind Notepad: every press seen, p90 <= 150 ms and p90 - p10 <= 30 ms (PLAN-second-pc stop rule 2), the presses over 200 ms counted (2026-12-17: 7 of 1,560 at 403-476 ms, none with the game open); the card's rate 59.9-60.1 a second (off: its USB cable replugged, then read again). Numbers into PLAN-second-pc.md ("Findings", P7 and the lost key) and under "Step M4a" here | medium |
| **M4b** | **Phase 2. The Motor with no game window on this PC** (needs M4a closed). `motor-check --card --arduino PORT`: M3's script on the card's loop - `neuro/card/live.py`'s reader, pacer, `CardPerceiver` and play window (the card is the second PC's only screen: the user watches by it); no window of this PC is looked for, focused or guarded; F8 on this PC stops it (`neuro forward` is not running then: it holds the board's port; a busy port is said and nothing is pressed). In `motor.py` and the loop three things, each off on the host: **(1) the guard** - the `focused()` handed to the Motor = the link alive, the card's newest frame under 0.1 s old, its rate 59.9-60.1 and the game window found at its last look; else every key up, and nothing pressed by itself when it is back. **(2) The card's lateness L** ("Phase 2 as it turned out", 2): every frame's time handed on is its arrival - L (the perceiver, the tracker and its events, the script, `motor.tick`, `motor.confirm`; our keys go to the tracker up to that time, as today); an open expectation is given up only L after its window's end; the tick's own time is counted from the arrival, so nothing of L is taken off a reaction (decision D2). **(3) The part `late`**, first in every run that sends keys through the card: 12 jumps in place, each asked when the one before has landed; L = the median of key written -> first air look, less the host's 0.038 s (a new config value, `MotorCheck.host_takeoff_lag_s`: M3's two runs, 47 take-offs); set for the rest of the run and logged; outside 0.030-0.110 s the run ends there (stop rule 12). **Not built:** a forwarder inside the bot's process (`neuro forward` exists; the two never run together in M4-M5), anything in `forward.py` or the firmware, the reaction's share of the lateness (PLAN-utility step 6), a hunt through the card (decided after M5) | **Tests** (no board, no card): with L = 0 and the window's guard the Motor is today's to the digit - `tests/test_motor*.py`, `test_motor_check.py`, `test_m3_grade.py` unchanged and green, M2's deterministic stream and the arena's numbers the same; the whole suite (`motor.py` is the hunt's). The guard: the frames stop, the window is not found, the rate is off, the link is lost - each: every key up within one tick, nothing pressed when it is back. The lateness, on the kept replay of the card recording `20261219_002407_card` with its own keys (227 judged jump presses): L from its first 12 jumps is within 0.010 s of the whole recording's (0.063); with it every judged take-off falls inside its expectation's window and none is given up before its frame comes; the landing predicted from a confirmed take-off, less the landing seen, has its median within 0.015 s of the same number on M3's run 2 (the host: `runs\motor\m3-live\20261211_125528`); with L = 0 it is off by L (the test fails - shown once, then restored); a reaction drawn with L = 0.063 equals the one drawn with L = 0 (same seed). **Live** (the user at both PCs; Neuralz on Henesys Hunting Ground II's bottom floor, standing at x -9..1076; `neuro forward` closed; one run at a time): the part `late` twice, 5 minutes apart - 24 of 24 jump presses with a take-off, both L inside 0.030-0.110 s and within 0.010 s of each other, reported beside the day's Notepad delay. A walk key held, then the bot's process killed: the character's place once it stands (read by the next start's first looks) within `us.walk_speed` x (1.0 s + L + 0.1 s) + 20 px of its place at the bot's last look, 3 of 3; the serial cable pulled: the same bound from the look at which the link was lost, and every key up in the Motor's log within one tick, 3 of 3 (PLAN-second-pc stop rule 3). F8 during a held walk key: no movement on any look from 0.5 s to 2.5 s after it, 5 of 5. `motor-check` started while `neuro forward` runs: it names the busy port and presses nothing; forward started again afterwards types as before (the user, 10 keys into Notepad). The run's speed with the Motor and the window in the process: 30.0 looks a second, the tick's p99 <= 31 ms and at most 1 in 1,000 over 33.3 without the looks of a lost tag (PLAN-card-perception step 3's bar); `late` p99 <= 1.0 ms. **Last, the HDMI cable pulled** with a walk key held: every key up in the Motor's log within 0.5 s of the first frame without the game, 3 of 3, nothing pressed when the picture is back (afterwards the game is started again and the card's rate read: 2026-12-16, 12-17). `bot speed` not slower than the baseline | high |
| **M5** | **Phase 2. The gestures on the second PC** (needs M4b closed): M3's list through the card, `python -m neuro motor-check OUT --card --character Neuralz --arduino COM8`, on **Neuralz at Henesys Hunting Ground II** (the user, 2026-12-19; map 10001011): the bottom floor (y -85, level for 1,385 px, x -309..1076; the list fits from any standing x of -9..1076, the part `back` too), the user watching the play window, about 110 s (the part `late`, then the list). Before it, by the user: the floor cleared through `neuro forward`, then forward closed; throwing stars and MP potions stocked (M3's run 1 was void: no stars); the profile's levels as on the day | **Every number from the facts of the profile in use and from this run's own L.** A take-off after >= 95 % of the jump presses made standing with no swing running and with us seen on every look up to it: within the run's median lag +- (one frame period + 0.02 s); that median within 0.015 s of L + 0.038 s; the presses left out for a lost tag <= 10 % (the recording of this map: 3 %; over it: stop rule 9). An MP step of the skill's price after >= 95 % of the attack presses made with MP and no swing running, within 0.35 s + a period + L. The held key: 4 or 5 MP steps for the 4 casts asked (the user, 2026-12-20: a fifth - the race at the key-up, "Step M4a" - is shown with its frames and is no miss; 3 or fewer, or 6 or more, is), the mean of their gaps within 0.05 s of `us.swing_s` (M3's reading, accepted 2026-12-11: single gaps cannot be read from the MP step). The run of 12: no jump key-down before the swing's end (the keys' own times); its median cast -> cast gap inside 0.886-0.962 s (one run's own p5-p95 at this tier: M3's table of 100 runs; decision D4). Measured against calculated: the walk within 3 %, the air time within 0.02 s (the parabola), a walking jump's distance within 8 % (stop rule 10). The facing belief right on every shot (the user's eye, by the window). The tick-phase n x R^2 <= 4.6 (the user, 2026-12-13), the key-downs' and the key-ups' own beside it. **Arrival, from the picture** (stop rule 11): the run's first key and the first key after its longest pause have their effect; no two presses in a row without theirs. The board's line: 0 refused, dead-man 0 (reported: it is no proof of arrival); `late` p99 <= 1.0 ms; nothing down at the end - the Motor's log, and no movement on the last 2 s of looks. **Reported, not gated:** key written -> first air look (p10 / p50 / p90 / max) beside the forwarded recording's 83 / 101 / 120 / 144 ms; the frame's age and the tick's time (p50 / p99); the looks a second and the late ticks; like the user - the Motor's own log by M2's hand table beside the two forwarded recordings and JenkinsJob2's range ("Phase 2 as it turned out", 4) | medium |

**M2's gate, APPROVED 2026-12-11 (it replaces the row's text from "Per graded state" to
"the blind check (E5 b)", and the final state's first clause).** Per graded stretch (REF3, REF6, JJ2-2, M2), the seeds
1-3 together, on the fake clock: the hand, the classifier and the steady rhythm by E5 (e) - at most 2 judged hand
rows unusual and none beyond the user's own range, the AUC not above 95 % of the user's own, the rhythm inside the
user's own; today's KeyDriver's result beside each. The two tick checks by E5 (e), strict. The landing row as it was
(MISSED until `bot-fps` is merged: decision 5). **The final state:** no jump key-down before the body is free of the
gesture before it, beyond the user's own rate of jump presses that do nothing (fitted: 7.0 % of jump presses come
before the body is free, 4.8 % are let go before it is), each of the bot's let go before the landing; a chord whose
attack key goes down first is the chord (the user's 2.3 %); the attack row and the rhythm row as they were. Nothing
replayed, deterministic, a draw's cost: as they were. **Through the board:** the hook's stream of REF3 is judged by
the same rule as one seed. A stretch that does not pass names its rows: they are decision 2's real differences, fixed
as mechanism; the gate is not touched again.

M1b comes before M2 and before PLAN-utility's step 1: both read the facts. M2 is offline but for its last row and can
run beside PLAN-utility's step 1 (different files). Loot bursts, potion taps and
buff casts are checked live inside PLAN-utility's steps (they need drops, damage and a buff running out). **Phase 2
blocks nothing of phase 1 or of PLAN-utility**, whose steps and live gates all run on this PC through the board. M4a
can start as soon as the amendment of 2026-12-19 is OK'd (its inputs exist). Whether a hunt runs on the second PC -
PLAN-utility's live gates repeated there, a forwarder inside the bot's process, the reaction's share of the card's
lateness - is decided after M5.

## Phase 2 as it turned out (the amendment of 2026-12-19: APPROVED 2026-12-20)
An amendment, not a redesign: E1-E7 stand as built and gated in phase 1. It rewrites M4 (now M4a and M4b) and M5,
stop rules 7 and 9, the new rules 11 and 12 and the three prompts to what the card, the board and the second PC turned
out to be. Measured for it: on what is already recorded, by three helpers (their scripts `tools/brain/m4_*.py`, the
outputs `F:\dev\maple-corpus\work\utility-plan\m4-amend\`), and on the second PC with the user (`tools/hw/lost_key.py`,
new, with `tests/test_lost_key.py`). The user's answers: "Questions", "Answered 2026-12-19".

**1. The inputs exist.** PLAN-card-perception has four steps, all closed on 2026-12-19 (the old row waited for a "step
5"): `serve --card --observe` perceives the second PC's game at 30 looks a second (the tick's p99 27.5 ms, live) and runs
the trackers and the events with the keys of `neuro forward`. PLAN-second-pc's P4 is measured: key -> first card frame
p50 89.6 ms, p90 99.1, max 115 (n 200, Notepad).

**2. The card's lateness L: what the Motor needs is not P4's number, and it is no constant.**
- Notepad's key -> picture delay read 70, 90 and 107 ms (p50) between replugs and restarts, steady within an hour
  (+0.6 ms an hour over 13 medians); 88.7 on 2026-12-19, right after the recording of the second row below.
- In the game, on the user's own forwarded play (`m4_lag.py`; a key's time = this PC's hook, under 0.1 ms before the
  command is written; a jump press made standing, with no swing running and us seen on every look up to the take-off):

  | Jump key written -> | n | p10 | p50 | p90 | max |
  |---|---|---|---|---|---|
  | the first air look, 30 a second: Henesys Hunting Ground II, 2026-12-19 (`20261219_002407_card`) | 227 | 83 | 101 | 120 | 144 ms |
  | the same presses on every card frame, 60 a second | 227 | 81 | 96 | 108 | 128 |
  | the first air look: The Rain-Forest East of Henesys, 2026-12-18 (live, `20261218_234219_card_1`) | 226 | 87 | 104 | 128 | 144 |
  | the host: M3's run 2, JenkinsJob2 through the board, 30 looks a second | 23 | - | 39 | - | 67 (min 11) |

- So the card shows a key's effect **0.063 s later than the host's grab would** (101 less 38), on a day when Notepad
  said 0.089: Notepad draws a key about 26 ms slower than the game shows a take-off. **L is defined on the game:** the
  median of key written -> first air look, less the host's 0.038 s (M3's two runs, 47 take-offs). With every frame's
  time moved by L a key and its effect stand to each other as on the host, so the Motor's windows, the landing it
  predicts from a take-off seen, the facts' two lags and the events' windows keep their host values. Moved by
  Notepad's 0.089 instead, the earliest take-offs (69 ms) land on the edge of the Motor's window (it opens 0.02 s
  before the key); not moved at all, every landing predicted from a take-off - and each gesture anchored on it - is
  0.063 s late.
- **L is measured by each run's own first 12 jumps** (M4b's part `late`; the median of 12 is good to about 5 ms; the
  recording's four quarters show no drift). That is also the Motor's own key -> picture path, measured: from the
  command's write on it is `neuro forward`'s path, before the write it is the Motor's `late`, after the frame it is the
  look's wait and the tick - all three logged in every run.
- **The tail.** 7 of 1,560 Notepad presses took 403-476 ms (2026-12-17, the game closed; the cause not known); none of
  the 453 judged jumps in the game did (max 144). An effect that comes after its window is an expectation missed, as
  on the host: counted by M5's 95 % rows, never retried.
- The MP step is no clock on the card either: 77-332 ms after the key (p50 190, n 192; standing and in the air alike).

**3. The lost key.**
- **2026-12-17** (PLAN-second-pc, "The delay over an hour, and the false starts"): the first start after each pause
  of about 3 minutes failed, 13 of 13 - at least one M of a start's M, Backspace, M, Backspace did not show - while
  the board answered 0 ("done") for every command. Read from the firmware: it drops `USB_Send`'s result, so its answer
  says only that the command came over the serial wire. The user (2026-12-19): the power plan's USB selective suspend
  was already off in that test.
- **2026-12-19, 23:17-23:45, with the user: not reproduced** (`tools/hw/lost_key.py COM8 --area 556,212,40,20`; an empty
  Notepad in front, the game closed; the card 60.00 frames a second; outputs `...\m4-amend\lost_key\`). Each tap is the
  key that changes the picture (M, then Backspace); "shown" = the card's frame shows it within 1 s:

  | Run | Quiet before the first tap | First tap | All taps | Key -> card frame, ms |
  |---|---|---|---|---|
  | One M by hand (`one.py`), 23:17:46 | not known (minutes) | shown | 2 of 2 | - |
  | The link kept open, as the bot keeps it (`open1`): its start | 173 s, the port closed | shown | - | - |
  | ... its pauses 180, 60, 30, 10, 180, 180 s | no USB report at all in the pause | shown, 6 of 6 | 30 of 30 | 59-82 (by block: 63, 75, 65, 73, 67, 82 -> 66) |
  | The port closed in each pause, a new link 2.6 s before the tap, as on 2026-12-17 (`closed1`): 180, 180, 240 s | the link's opening sends one all-keys-up report 2.6 s before | shown, 3 of 3 | 15 of 15 | 70-89 |

  The board's line said "0 refused" in every run, as it did on 2026-12-17: it tells nothing either way.
- **What differs from 2026-12-17 is not known.** The same tool family, the same Notepad, the game closed on both days,
  pauses as long or longer. The path's state differs: key -> card frame read about 89 ms then and 59-89 today (the
  slow and the fast state of PLAN-second-pc's "The second PC's settings", whose cause is not known either).
- **In play:** neither forwarded recording has a pause of 3 minutes; after 58 s the first key (Esc) closed the
  inventory 71.5 ms later, after 134 s the first key acted (`m4_lag.py`, part e).
- **For M4-M5:** the loss can come back with the path's state, and the board cannot report it. So arrival is read
  from the picture in every live row (stop rule 11). **The user, 2026-12-19: no lost-key test series in M4a** (its
  row); when a key is lost again the user is reminded of the second PC's Device Manager setting first, the firmware
  after it on their word.

**4. The forwarder exists; the user's play through it.** `neuro forward` (`forward.run_remote`) types the user's keys
on the second PC and writes them into a card recording's keys.jsonl (`neuro/card/keys.py`). Verified by use: 4,430
lines of the user's play in the two recordings above, 0 of 453 judged jump presses without a take-off, the four walk
presses without effect each explained (seated on a chair, a knock-back); the user (2026-12-16): "completely playable".
M4 builds no forwarder. One board has one serial port: forward and a bot run never hold it together, and while the
bot plays the user's keyboard is this PC's own (F8 works).
- **Against the user's own range** (E5 e, JenkinsJob2's state: the same swing; `m4_fwd_gate.py`, 1,000 re-samples): the
  recording of 2026-12-18 lies inside it as one more of the user's stretches would (its pieces pass 3 times in 6; the
  user's own thirds: 3 in 6). The one of 2026-12-19 passes 2 in 6 and differs on three rows: the chord's two holds
  moving together (r 0.07; the range 0.35-0.58), the attack key up first (14 %; 23-33 %), both walk keys down at a turn
  (31 %; 45-54 %). The classifier tells neither from the user's play (AUC 0.62 and 0.67; two of the user's own thirds:
  up to 0.72). The character, the map and the build differ from the reference, and the two forwarded sessions differ
  from each other as much (AUC 0.70): **nothing here separates the forwarder and the card from the map and the build.**
- These logs are the user's keyboard before the board (a 7.5 ms grid, R 0.98), as the Motor's own log is the bot's
  keys before the board: like for like, and all that M5 reports (no hook can run on the second PC).

**5. The character and the map.** Neuralz (`profiles/Neuralz.toml`: a Thief, Speed 100 and Jump 100, the Beginner's
Garnier - so JenkinsJob2's facts: walk 150 px/s, air 0.563 s, hop 84.5 px, swing 0.75 s; Lucky Seven 3 costs 8 MP by
the recording). Henesys Hunting Ground II by motor-check's own rule (`m4_floors.py`; Perion Street Corner's known
stretches reproduced first): the list needs 807 px of level floor, 568.5 one way and 238.5 the other. The bottom floor
(y -85, x -309..1076, 1,385 px; a wall at its left end, a slope at its right) and the next one (y -325, 1,338 px) take
the whole list with the part `back`; the two above take it without `back`. The mobs' touch damage is 5-17 (the four
Green Mushrooms, 54, only on the top platform).

**6. Why the Motor changes in three places and no more** (read in `motor.py`). An expectation is given up when its
window's end has passed on the real clock; with the frames' times moved, the frame that confirms it arrives L later -
so the end waits L. The tick's own time (frame -> the brain's call, taken off a reaction, capped at 0.1 s) would
swallow L if counted from the moved time - so it is counted from the arrival. The guard is already a function handed
in (`Motor(send, focused, ...)`). Due times, the anchors, the hand rules, the frame rule and the clock are untouched:
the anchors are predictions from the keys' own times and the facts, and hold as they are once a frame's time is moved.

**7. The amendment's own decisions, for the user's OK (D1-D5).**
- **D1. M4 in two sessions:** M4a (the hardware: about an hour with the user, no code) before M4b (the build, then
  20-30 minutes with the user). A firmware change, if one is needed, then never lands in the middle of the build.
- **D2. Nothing of the card's lateness is taken off a reaction.** The text of 2026-12-06 took "the path's delay" off
  the drawn reaction delays. Of the 0.063-0.089 s only the card's own share is lateness of what we see (about 0.040 s
  by PLAN-second-pc's loop test, which needs the cables moved: not measurable in a session); the rest a human at the
  second PC's own keyboard has too. Left on, the bot reacts as the user does through the forwarder and the window
  (their play has this lateness and 4 ms more); it costs about 0.04 s a reaction and needs no number that cannot be
  measured. M4b and M5 play a scripted list with no stimulus in it; fitting reactions is PLAN-utility step 6's, which
  can take the card's share off there if a hunt on the second PC is wanted.
- **D3. L from each run's own 12 jumps in place** - not Notepad's delay, not a config value, not typed in.
- **D4. M5's rows where they leave M3's letter:** (a) the take-off row judges the presses with us seen on every look
  (the live tag reader lost us at 18 % of the take-offs on The Rain-Forest, at 3 % on Henesys Hunting Ground II: over
  10 % is perception's, stop rule 9); (b) the held row is M3's accepted reading - 4 steps for 4 casts and the mean
  gap; (c) the run's median gap is judged against one run's own p5-p95 (0.886-0.962 s) and not 0.908 +- 0.04, which
  one run in five to six misses by its draws alone (M3's table; M3's own 0.951 was accepted as that).
- **D5. The firmware's conditions** as stop rule 7's exception states them (the old firmware flashed back first, so
  the way back is proven before the new one goes on).

**8. Found, not looked into.** Seven of 199 Lucky Seven presses made with MP and no swing gave no MP step: 3 at the
moment the stars ran out, 4 not explained (86.71, 193.82, 585.44, 587.53 s of `20261219_002407_card`; most chorded
with a jump) - M4a's chord row and M5's 95 % allow for it. At 60 frames a second the first air frame comes 96 ms after
the key where P4's row d read 145.6 (its rule: a rise of 7 px): one path, two rules. Seated on a chair, Right did not
stand us up three times and Left did. PLAN-card-perception step 4's "32 % of the whole-EXP kills not ours" was graded
with the keys moved by Notepad's 88.7 ms and with no window for the plain throw: to grade again with L before a hunt
on the second PC. The card's rate (61.3 a second until replugged, 2026-12-17) is read at every start
(`live.RATE_OK`).

## Step M1 (2026-12-08 / 10): DONE - every gate row met (the live run: below, "The live run")
**Built** (branch `motor-build`): `neuro/motor/clock.py` (`KeyClock`: the events to come with their due times, a
high-resolution wait that a new earlier event ends, then a 1.5 ms spin; the focus guard before every send; no grid;
its own repeat only without a board, at Windows' own delay and rate), `motor.py` (`Motor`: the KeyDriver's verbs,
each key event's due time decided when the verb is called; `tick`), `motor/__init__.py` `make_driver`, config `Motor`,
`--motor new` on run / serve / goto, `Leonardo.own_beat` / `beat()` (the heartbeat only), `keyboard.sender()`,
`tools/hw/motor_bench.py`. Our keys to the tracker: `Perceiver.observe(..., keys=)` -> `Us.update(f, keys)` and
`_ours` (`track/measure.SelfMeasure`, `track/events.Events` with `Hits`; part `ours`, `our_events`; in the shadow
like the rest, <= 0.2 ms a frame on the fixture). A Motor hunt writes `keys.jsonl`, so `tools/data/corpus.py` now
tells a bot hunt by its keys all being `inj` (`bot_keys`).

**What differs from the plan's text, each small (accepted by the user, 2026-12-08):**
- The heartbeat from `motor.tick` goes out at most every 0.1 s (`Motor.beat_s`), not on every tick: a tick is
  15-25 ms, and 50 commands a second would sit on the wire the keys use. The dead-man's chain is the same (the
  board lets go 1.0 s after the last command, so 0.9-1.0 s after a hang).
- Who feeds the board: the Motor takes the heartbeat with its first verb or tick and gives it back to the link's
  own thread at `release_all` (a pause, a stop, the time between two hunts: nothing of ours is down), so a focus
  pause makes no dead-man line and does not drop the keys the user holds through the forwarder.
- A tap still waiting when its key is asked held is dropped (the KeyDriver played it after the hold ended).
- The 7.5 ms grid for the SendInput fallback and the offline tests is left to M2, where its rates are measured.
  (2026-12-08: the SendInput grid is dropped; the offline one is the amendment session's - DECIDED 2026-12-08, 4-5.)
- `Motor.switch_s` (Python's thread switch interval while the Motor runs) exists and is off: see the numbers.

**Tests** (`tests/test_motor.py` 30, `tests/test_motor_bench.py` 4; the gate's test rows each have one): the old
verbs as `tests/test_keys.py` states them; behind a board no second key-down; focus lost / the link lost -> every
key up within one tick; the heartbeat from the ticks, none once they stop, the fake board's dead-man 1.0 s after
the last command, the next tick releases first; nothing down after stop; the bot's release leaves the user's
forwarded key; a hunt on the Motor (the real loop, a stand-in Perceiver) writes keys.jsonl and hands the same
keys to the Perceiver. `tests/test_leonardo.py` and `test_forward.py` green, unchanged. The whole suite green.

**No board, nothing pressed** (`motor_bench.py none`: the keys of `20261126_202434_4#0` as taps with exact due
times, humanizing off, a send that only notes the time; a write after its due time, ms):
| Main thread | Driver | n | p50 | p99 | max |
|---|---|---|---|---|---|
| the perception's replay, back to back (60 s; tick p50 12.2-12.6 ms) | Motor | 292 | 0.009 | 0.013 | 0.015 |
| the same | Motor, `switch_s` 0.5 ms | 292 | 0.024 | 0.337 | 0.431 (the tick 3 % slower: 12.61 against 12.25 ms) |
| the same | KeyDriver | 292 | 11.6 | 29.9 | 31.2 |
| 10 ms of pure Python in every 16 (40 s) | Motor | 214 | 0.63 | 8.83 | 9.06 |
| the same | Motor, `switch_s` 0.5 ms | 214 | 0.020 | 0.088 | 0.112 |
| the same | KeyDriver | 214 | 14.5 | 34.7 | 36.6 |
| idle (5 ms sleeps) | Motor | 214 | 0.010 | 0.025 | 0.028 |
So the thread's risk of measurement 4 (9.4 ms under a pure-Python main thread) is real but not what the
perception does: it gives the interpreter up often enough. `switch_s` is the lever if a live hunt shows otherwise.

**The timing on the board, run 1 (2026-12-08; `motor_bench.py COM8`, the board in this PC, 5 minutes of the keys of
`20261126_202434_4#0` = 856 presses, 1,712 key events typed as F13..F24, the perception's replay back to back in
the main thread: tick p50 12.2 ms, p90 18.0, max 104; outputs `F:\dev\maple-corpus\work\motor\m1\run1_new\`,
`run1_old\`). Every gate row MET; the gate accepted as written by the user, 2026-12-08 (DECIDED 2026-12-08, 1).**
| Gate row | Gate | The Motor | Today's KeyDriver (`--driver old`, the "before") |
|---|---|---|---|
| a command written after its due time, ms: p50 / p99 / max | p99 <= 1.0, max <= 8 | 0.13 / **0.54** / **7.35** (met) | 11.8 / 29.1 / 33.2 |
| seen by this PC's hook after its due time, ms: p50 / p99 / max | reported (measurement 5: 5.27 / - / 8.97) | 5.11 / 8.91 / 15.5 | 16.9 / 35.7 / 41.1 |
| keys seen over 18 ms after their due time | 0 | **0** (met) | 759 of 1,712 |
| a hold as seen within 9 ms of the hold asked | >= 99 % of presses | **99.65 %** (met; p50 2.6 ms, p99 7.5, max 11.8) | 56.3 % (p50 7.7, p99 20.5, max 27.5) |
| keys lost / doubled / out of order | 0 | **0 / 0 / 0** (met) | 0 / 0 / 0 |
| flagged injected | 0 | **0** (met) | 0 |
| the grid as seen: period, R (the holds' too) | reported | 8.0 ms, 0.997 | 8.0 ms, 0.996 |
| the grid of the writes' gaps | - | 7.5 ms, R 0.98 (the recording's own) | 15.75 ms, R 0.92 (Windows' timer) |
| the write -> the hook (the link), ms: p50 / p99 / max | - | 4.94 / 8.78 / 15.4 | 4.99 / 14.3 / 16.9 |
| the board's line | - | 4,579 commands, 4,579 answered, 0 refused, dead-man 0 | 2,290 / 2,290 / 0 / 0 |
- The Motor's max is ONE event (a key-up 7.3 ms late at 307 s; the next 2.5, 2.5, 2.1 ms; 9 of 1,712 over 1 ms; 23
  at 0.5 ms or more). Its cause is not known. Not run on the board: `switch_s` 0.5 ms (on the user's word).
- "Written" is taken after the serial write returns: ~0.12 ms more than the no-board table's.
- One key of each run reached the hook 15-17 ms after its write (measurement 5's max: 8.97 ms on 1,000).
- The user typed during run 1's first seconds (136 other key events in the hook's log, none injected): they are
  not the board's F-keys and not in the numbers; all 1,712 of the board's came back.
- The KeyDriver's own repeats of a held key are no writes (`Leonardo.send` drops them): `run1_old` was analysed
  again with them left out (`report.json` keeps the first analysis), and the bench now leaves them out itself.

**The live run (2026-12-10; the user watching; `serve --arduino COM8 --motor new --character JenkinsJob --weapon
claw --attack-speed 5 --basic-attack q`: JenkinsJob2 on the spearman's profile and keys, no JenkinsJob2 profile yet;
with 1658114, a claw's box 0-250 px; Perion Street Corner; brain v2; graded by the run-analyst agent, script
`scratchpad\m1_grade.py`, not kept). Hunts `runs\motor\m1-live\20261210_000627_1` (31 s), `..._000713_2` (128 s),
`..._000952_1` (4.4 s, `--forward-keys`, the second F8 check). Every gate row MET:**
| Gate row | Gate | Result |
|---|---|---|
| the hunt runs as before | the user's eye | yes (the user); 15 kills in 128 s. 159 s in all, not 3 min: accepted by the user ("go with 2m") |
| `keys.jsonl` written | - | 94 / 336 / 2 events, all `inj`, in order, every down paired with an up, nothing down at the end |
| keys down over 3 s but walk keys | 0 | 0 (two `right` holds: 3.34 s, 6.48 s - the walk stopped by F8) |
| the board's line | 0 refused, dead-man 0 | 310 / 1,486 / 11 commands, 0 refused, dead-man 0 (1-2 unanswered = the last release still on the wire) |
| `late` p99 | <= 1.0 ms | 0.48 ms (the Motor's line: p50 0.12, max 0.73; 3 of 432 writes at 0.5 ms or more) |
| F8 during a held walk key | nothing down | met twice: `right` up 27 ms (plain) and 23 ms (`--forward-keys`) after the last tick |
| `bot speed` | not slower than the baseline | 18.1 ms a tick (p90 19.6) against the baseline's 18.4 (`bench.py` on `motor-build`, 2026-12-10, the game open) |
- Not the Motor's (to HANDOFF's open items): the map not recognised at the start (`runs\motor\m1-live\unknown_map_20261210_000608.png`: Perion Street Corner 0.316,
  "two maps look alike" 0.565 / 0.558; after the 2026-12-09 client patch, the cause not looked into); run 1 lost our place for 5.4 s, then the scene camera to its end
  (no frames); brain v2 taps of 6-24 ms (22 under 30 ms) - under the board's 8 ms poll the game may miss some: for
  M2, no gesture's hold under the user's shortest.
- Two focus pauses (the terminal in front) released nothing because nothing was down; no ticks are written while
  focus is lost.

## Step M1b (2026-12-10): DONE - two gate rows missed on the throw's box and ACCEPTED as measured (the user, 2026-12-10)
**DECIDED 2026-12-10 (the user, to the plan manager): "Keep the box as the plan has it and accept both rows as
measured."** E7's box stays (75 px above to 110 below our feet at the star's release); the two rows below stand at
98.35 % and at 5-6 kills a capture judged another's on Ant Tunnel IV; nothing is re-measured or tuned, and no gate
of a later step is changed by it. Re-run by the plan manager the same day: `replay_throw.py box` 1,369 of 1,392 =
98.35 %, the step's 87 tests green (the timing test `test_a_changed_jump_height_rebuilds_the_edges_on_the_worker`
failed once in 8 runs, on its `took` line - a busy machine; step 6's test, not this step's). M2 is next.
**The decision as it was asked.** E7's box for a throw - the mob's feet 75 px above to 110 px below ours at the
star's release - holds on 98.35 % of the casts on the five kept replays (the gate: >= 99 %), and with it the events
lose 5-6 kills a capture on the two Ant Tunnel IV captures that step 5b's box gave us (the gate: one case apart).
Nothing was tuned. The two ways on: (1) the box stays as E7 has it and the two rows stand as measured; (2) the band
is re-measured from these captures and E7's table changed (a what-if, not built: 110 above to 130 below gives 99.35 %
- JJ2, M1, M2 100 %, REF 99.2 %, M3 98.0 % = 1 of 50, a mob 427 px out at R 400). Either way the tools re-run both
rows in minutes.

**Built** (branch `motor-build`; no key is pressed, nothing reads it but the tracker's shadow):
- `neuro/track/facts.py`: `motion(Speed, Jump)` = E7's first table (walk, climb, the jump's take-off speed, air time,
  apex, hop), `throw()` (R = 200 + the `range` of each passive that has one), `us.throw_box`, `game.punch_px`, each
  skill's `mp` / `time_s` / `cooldown_s`; the gravity 1,947 and the 5.485 a Jump point with the rule's 2,000 and 5.55
  beside them; `Buffs` (a `cast` event of a buff + its Skill.img time -> `add_profile(active=)`: every value that moved
  is a `fact` event; the fact `us.buffs`). `neuro/profile.py`: the caps (Speed 140, Jump 120), `buff_time`,
  `recorded(capture)` and a profile's `captures`.
- `neuro/track/measure.py`: `us.takeoff_lag_s` and `us.cast_lag_s` (config.Events' start values, the run's median after
  5 cases, a frame's age in them); the walk, the climb, the air time and the apex are kept BESIDE the calculated facts
  (`us.walk_seen` ...) and no longer replace them; the 3 % line (`lines`, printed by the Perceiver).
- `neuro/track/events.py`, `config.Events`: a throw = an attack skill with no box, cast with a weapon that throws; its
  box = `us.throw_box` against the mob's body, with our feet and the mob's AT THE STAR'S RELEASE (the key-down +
  `us.cast_lag_s`: measurement 7's box was measured there, `amend_shot_dy.py` - at the key-down a mob on the platform
  above is 78-121 px over our feet); its pose window = share x the cast's swing + b x the distance + `us.takeoff_lag_s`
  +- 0.12 s (`flight`, by the weapon's class). `config.Events.reach` is gone.
- `perception/perceiver.py` `_ours`: the casts to the lags and to `Buffs`; a re-read profile keeps the running buffs.
  `tools/brain/capload.py`: `cap.profile`, `cap.facts(active=)`. Tools: `tools/brain/m1b_facts.py table | run`,
  `tools/perc/track/replay_throw.py pairs | fit | box`, `replay_events_diff.py`, `replay_events.py --tag / --kept`
  (the character = `profile.recorded`); outputs `F:\dev\maple-corpus\work\motor\m1b\`, the events runs
  `...\track-plan\step5\<cap>_events_m1b.pkl` (step 5b's own files untouched; `_m1b_base` = today's code before the
  change: capture 1's chance 0.97 %, as step 5b). New step-5 caches: JJ2, REF (840 s), M3 (`--kept mmask`).

**Tests** (`tests/test_track_registry.py`, `test_profile.py`, `test_track_events.py`: 87 in all; the facts' and the
measurers' written first and seen failing, the throw's after the fit - the release test proven by switching the lag
off): E7's table for the three recorded states and the final
state (walk 150 / 162.5 / 200, air 0.563 / 0.569 / 0.676, apex 77 / 79 / 111, hop 84.5 / 92.5 / 135.2, swing 0.75 /
0.55 / 0.60, reach 300 / 400); Haste cast and run out = two `fact` events for each of speed, walk, climb, hop; a
Booster's for the swing; Nimble Feet's 30 s; a buff of level "?" adds nothing and is named; the lags after 5 cases;
the 3 % line once, and none after a buff moved the calculated value. The whole suite: green but 8 of
`tests/test_corpus.py`, which need `assets/mcw/maps/10006141` (in `dev`'s 12-09 assets, not in this branch).

**Against the footage** (`m1b_facts.py table`: part 7's fitted numbers, `q1_<NAME>.json`):
| Row | Gate | Result |
|---|---|---|
| walk, climb, air time, apex, hop, by capture and by Haste | 1 %, 2 %, 0.01 s, 2 px, 5 % | **MET on all 29 rows with 10 or more cases** (the walk -0.38 .. +0.48 %, climbing -0.42 .. +0.05 %, the air time -0.0001 .. +0.006 s, the apex +0.03 .. +1.15 px, the hop -0.66 .. +0.57 %). 11 rows have under 10 cases and are not judged; 3 of them are outside: M2's walk (3 stretches, 1.2 s: -1.16 %) and M3's "no Haste" walk, apex and hop (+8.0 %, +2.2 px, +10 %; n 9, 9, 3) - Haste was running before that capture's first frame (the 3 % line said so at 33 s; its first cast in view: 67.3 s) |
| no gap between two casts under `us.swing_s` | but the double MP steps, each listed | **1 of 2,354 gaps** (both casts by a key-down): M1 at 12.86 s, 0.645 s against 0.649 (JJ2 0 of 368, M2 0 of 215, M3 0 of 151, REF 0 of 1,355; the lowest gap minus the swing +0.016, -0.004, +0.066, +0.026, +0.009 s). MP steps of the cast's cost that no cast explains: JJ2 8 (five 0.28-0.83 s apart at 641.8-644.2 s with no attack key-down; one 0.462 s after a cast, a key-down 0.322 s after it; 732.7 s; 764.9 s), M3 2 (24.5 s, 315.7 s), REF 1 (1,452.0 s), M1 and M2 0 |
| the mob that reacted inside the box | >= 99 % of casts | **MISSED: 1,369 of 1,392 = 98.35 %** - JJ2 242 / 242, M1 70 / 73 (95.9 %), M2 72 / 74 (97.3 %), M3 49 / 50, REF 936 / 953 (98.2 %) (`replay_throw.py box`: a cast's first pose within 0.12 s of the line, the amendment's candidates, the places at the release). Outside: lower than 110 px (Ant Tunnel IV: 113-122; REF 117-185), higher than 75 px (REF 80-125: the platform above; M1 89), farther than R + half the body (M3 427, REF 459 and 476 at R 400). The same box with the places at the key-down: REF 860 / 953 |

**The flight line** (`replay_throw.py fit`; stop rule 3: fitted on M3, JJ2's thirds 1 and 3, REF's parts 1, 3, 5, 7;
graded on M1, M2, JJ2's middle third, REF's even parts; delay - the capture's `us.takeoff_lag_s`):
| Pose | The line (built into `config.Events.flight`) | n fitted | The median off the line on the graded stretches (n) |
|---|---|---|---|
| hit | 0.566 x swing + 1.36 ms a px | 146 | JJ2 -0.010 s (43), M1 -0.022 (20), M2 -0.020 (10), REF -0.009 (9) |
| die | 0.717 x swing + 1.40 ms a px | 488 | JJ2 -0.011 (26), M1 +0.017 (63), M2 +0.010 (67), REF +0.003 (547) |
p5..p95 on the graded stretches within -0.105 .. +0.084 s; 0.12-0.20 s off the line: 14 of 1,462 pairs (4 of them
JJ2's hit poses, late). A free constant
is not identified by swings of 0.55-0.75 s (hit: 0.69 x swing - 0.09 s; die: 0.56 x swing + 0.11 s fit as well).
**The lags as the run measures them** (n): take-off 0.030 s (431) on JJ2, 0.052-0.054 on M1-M3, 0.095 (2,029) on REF;
cast 0.113, 0.145 / 0.159 / 0.166, 0.195 s - part 7's 0.013 / 0.033-0.038 / 0.080 and 0.111 / 0.14-0.16 / 0.194 with a
frame's age.

**The events** (`replay_events.py run CAP --tag _m1b`, `replay_events_diff.py`):
| Row | Gate | Result |
|---|---|---|
| Ant Tunnel IV, the casts and every HUD step's cause | as step 5b | **identical** (293 and 246 casts; 373 + 37 + 199 and 314 + 34 + 175 steps) |
| Ant Tunnel IV, hits, deaths, by chance | as step 5b, or one case apart | **MISSED.** Capture 1: our blows 243 -> 240, deaths ours 173 -> 171, 9 deaths changed owner (5 ours -> theirs, 3 theirs -> ours, 1 unknown -> theirs), by chance 0.97 -> 1.48 %. Capture 2: 199 -> 196, 159 -> 156, 9 deaths (6 and 3), 0.88 -> 1.35 %. Every "ours -> theirs" death lies on the die line (+0.006 .. +0.047 s) with the mob 112-127 px below our feet at the release (59-81 px at the key-down), but capture 1's frame 13243 (89 px above) and 20553 (our feet not seen at the release); frames 13243, 20553, 24301, 26026, 26067 and 404, 4065, 7296 (+0.121 s off the line), 14671, 14771, 21135. The whole-EXP kills not ours: 23 -> 25 and 18 -> 21 |
| JJ2 and REF: casts confirmed | reported | JJ2 508 Lucky Seven (398 by a key-down, 106 held, 2 late, 2 the server's), Nimble Feet 2, Recovery 3; REF 1,658 (1,497 / 16 / 116 / 29), Haste 39, Claw Booster 40 |
| JJ2 and REF: our hits, "by us" by chance | <= 1.5 % | **MET: 0.54 % and 0.32 %** (our blows 407 and 1,458; the killing blows 123 of 142 and 1,436 of 1,739). With step 5b's constants JJ2 gave 1.86 %. M3: 0.57 % |
| `bot speed` | not slower than the baseline | **did not move: 18.9 ms a tick before and after** (`bench.py`, 7 runs each in turns against a worktree at 6dfab95: before 18.5-19.1, after 18.7-19.6; the suite's line 18.8 ms, p90 21.3). The baseline of 2026-11-16 says 18.4: both sides are 0.5 ms over it today. Nothing of this step runs on the bench's path each frame; with our keys `_ours` costs <= 0.1 ms at p90 |

**The 3 % line on the five captures** (`m1b_facts.py run`): 9 lines. Five name a buff the tracker did not see cast:
M1's apex and climb at 17 s and 36 s (Haste's first cast in view: 39.4 s), M3's walk and climb at 33 s and 53 s (67.3 s),
REF's walk at 278 s (159.9 against 150: not looked into - a Haste cast events.py did not confirm?). **Four are false:**
the air time twice (M1 0.581, REF 0.583 against 0.563: it reads 0.012-0.020 s long everywhere, the landing seen a frame
late - part 9, the rate session's `stand_step`), and M1's walk twice (171.9 against 162.5, 156.6 against 150, on 20
windows of 0.25 s each: Ant Tunnel IV has 3 s of clean walking). JJ2 and M2: no line.

**Found, not looked into:** a buff cast before the run's first frame is not known (the 3 % line is its only sign);
`us.jump_vx`, `us.jump_reach` and `us.jump_height` stay config's fitted numbers, so the graph's edges follow Speed and
Jump only through the walk, the climb and the take-off speed; our feet at the release are the nearest sighting within
1 s when the tag is hidden (one lost kill); the real Perceiver's `_ours` has no test (checked by hand on the bench's
frames with keys, both characters: no error, <= 0.1 ms a frame at p90); JJ2's hit poses run late (p95 +0.113 s).

## Step M2 (2026-12-10 / 11): DONE - the fake-clock gate MET on three stretches (REF3, REF6, M2); JJ2-2 MISSED on the hand row and ACCEPTED by the user as explained; the landing row MISSED (the tracker's late landing frame - not the Motor's); the board row MET
**The decisions (waiting on the user).** The words: a *graded stretch* is one of the four pieces of the user's play the
fit never read (REF3, REF6 = parts 3 and 6 of Beeperz's 80.9-minute reference; JJ2-2 = the middle third of
JenkinsJob2's; M2 = the capture `20261126_202434_4#0`); the *floor* of a statistic is the distance between that
stretch and the user's fitted stretches of the same state; a row is met when the bot's distance to the stretch is at
most the floor + 0.05; a *seed* is one random run of the bot. Picture sheets: `F:\dev\maple-corpus\work\motor\m2\sheets\`.
1. **The gate cannot tell the bot from the user's own spread: keep it, or send it back to the planner?** Measured with
   the user's data alone (no bot in it; "The noise reference" below): the floor moves by 0.05 to 0.37 (p5-p95) when the
   stretch is re-sampled - more than the 0.05 slack on all 20 statistics of all four stretches; and one of the user's
   own fitted stretches put in the bot's place misses 3 to 11 of the 16-20 judged hand rows, the AUC row in 8 of 16
   cases and the rhythm row in 7 of 16. No stretch of the user's passes the gate. Options: (a) the gate stays as written
   and M2 stays MISSED - no executor can pass it; (b) a short planner session (Fable) rewrites E5's gate from these
   numbers (for example: a row is missed when the bot lies outside the spread of the user's own stretches, judged over
   the seeds together) and M2's gate is re-run, nothing else changed. **Recommended: (b).** The executor loosens nothing.
2. **The differences that are real whatever the gate: fixed in a second M2 session?** These miss on all three seeds
   while the user's own stretches seldom or never miss them: JenkinsJob2's `chord.corr_holds` (the two holds of a
   jump-shot move together at r 0.58 in the user's stretch and 0.46 in the fitted ones; the bot 0.17 / 0.23 / 0.38 -
   sheet `chord_holds_JJ2-2.png`), JenkinsJob2's `hold.attack`, `hold.loot`, `turn.gap` and `turn.overlap`, REF3's
   `turn.gap` and `hold.walk`, M2's `hold.loot`, `loot.burst_gap` and `lag1.loot`, and the walk presses that merge
   (the bot makes 2-15 % fewer walk presses than the user). None was looked into. **Recommended: yes, after decision
   1** - the new gate says which of them count.
3. **The jump presses that do nothing: on or off?** 219 of the 3,132 fitted jump presses (7.0 %) come before the body
   is free by the key-clock model, 150 of them (4.8 %) let go before it is - a second press in flight, a jump off a
   rope. The instances keep them; the Motor does not play them (`config.Motor.noop_jumps` off) because the final
   state's gate row says "no jump key-down before `free_at`". That is against answer 3 of 2026-11-29 ("keep presses that
   do nothing, at the user's rate"). Options: (a) the row is read as the attack key's is - "beyond the user's own
   rate" - and the presses are switched on; (b) they stay off. **Recommended: (a).** It changes `hold.jump`, `lag1.jump`
   and the events a second; by how much is not measured.
4. **The final state's row by the letter: accept?** In 10 synthesized minutes no jump key-down comes before the body
   is free of the gesture before it (0 of 304), but 5 follow their own chord's attack key by 0.7-16 ms: a chord whose
   attack key goes down first, as 43 of the user's 1,837 fitted chords do (2.3 %). By the letter that is a jump
   key-down inside a swing. **Recommended: accept** - the row then reads "before the body is free of the gesture
   before"; forbidding them would remove a habit of the user's.
5. **The landing row (66 % and 62 % within 0.035 s; the gate 90 %): where is it fixed?** The prediction's error has
   three values: +3 ms, +20 ms and +36 ms - the tracker sees a landing one frame late (part 9, the rate session's
   `stand_step`). With that frame taken off: 89.4 % and 89.7 %, still under 90 %. **Recommended: the row stays MISSED
   and is re-run when branch `bot-fps` is merged** (M3 needs it anyway); nothing of the Motor is changed for it.
6. **Three small fixes for that second session: OK?** (i) One seed does not give one stream: the bot's stream changes
   with Python's per-process hash seed (a set of key names is walked somewhere in the Motor or the harness; the same
   `PYTHONHASHSEED` gives the same stream) - run 2 is not run 1 to the digit, and two of JJ2-2's rows flipped on seed 2.
   (ii) The one replayed gesture: the library's own check covers a chord's four events, the gate's also its double-tap
   presses. (iii) Two docstrings say "1.5 s" where the code has 0.6 swings. **Recommended: yes.**
7. **What differs from the plan's text (the list below): accept E3 as built?** The instance by rank under one hand
   tempo, "follows a jump" at 0.6 swings, a jump key held 0.5 s as a held key. **Recommended: with decision 1's planner
   session** - it is E3's text, the planner's to change.
**Answered 2026-12-11 (the user, to the plan manager), decisions 3 and 4:** "the motor shouldn't attempt to be an exact
1:1 match of my own keys, exactly to the very accurate percentage, to me the results seem good. I want to keep the
missed jumps and quirks like these exactly for humaness." So **3 (a)**: the jump presses that do nothing are switched
on (`noop_jumps`), the row read as "beyond the user's own rate"; **4 accept**: a chord whose attack key goes down first
stays. The first sentence is the user's direction for decision 1's gate.
**Answered 2026-12-11, the rest: "yes to all"** as recommended - **1 (b)** the gate is rewritten from the noise
reference (the user on its finding: "1. is very good actually no?" - the bot lies inside the user's own spread, the
KeyDriver does not); **2 yes**; **5** the landing row stays MISSED and is re-run when `bot-fps` is merged; **6 yes**
(the three fixes); **7** E3 as built is settled with the gate. The user's change to the recommendation: no separate
planner session - **the gate is planned and executed in ONE session (Fable, high)**, prompt given by the plan manager.
**The gate session (2026-12-11, Fable): decision 6's fixes and decision 3 are in (a401b93 and the commit after it:
one seed is one stream under any hash seed - the Motor's `hold` walked sets of key names; the library's
nothing-replayed check reads a chord's double-tap presses; `noop_jumps` on; 79 motor tests green). The new gate is
PROPOSED (E5 e; the steps' table, "M2's gate, PROPOSED") and waits for the user's OK - its power, measured with no
stream of the Motor** (`tools/brain/m2_gate.py`, a subagent's measurement: 68 pairs of the user's stretches x 1,000
re-samples; `m2_gate_rules.py`; outputs `F:\dev\maple-corpus\work\motor\m2\gate\`):

| Who stands in the bot's place | Cases | Pass the hand + AUC rule | What catches it |
|---|---|---|---|
| The user's own stretches (each against each other one of its state) | 68 | **53 (78 %)**: REF 48 of 56 (86 %), JJ2 3 of 6, M 1 of 6 | REF7 fails 7 of 7 (its jump and attack holds are beyond every other REF stretch's) and REF3 against REF7; in JJ2 and M the range of this test comes from ONE other stretch (the third is the candidate), so it is narrow: 8 of 12 fail, 7 of them on a row beyond it. The bot's range there has two stretches - still few: **the gate is tighter than the user's true spread on JJ2-2 and M2, if anything** |
| ... of them: a fitted stretch against a graded one | 16 | 11 | REF7 against REF3 and REF6; JJ2-1 and JJ2-3 against JJ2-2; M3 against M2 |
| Today's KeyDriver, seeds 1-3 together, each of the 14 stretches | 14 | **1** (REF1's: 1 unusual row, AUC at the range's 90 %); **0 of 14 with the tick checks** | `hold.attack` beyond the range on 9 of 14 (unusual on 10), `hold.mp`, `hold.walk`; AUC 0.77-0.99 (median 0.93); tick-phase n x R^2 29-132 against 4.6; blind p <= 3e-6 |
| ... on the four graded stretches | 4 | **0** | 3-7 unusual rows each |
| A user's stretch, each key's holds shuffled within its key (the per-key distributions kept, everything joint lost) | 68 | 3 | `turn.gap` 68 of 68, `lag1.jump`, `chord.corr_holds` |
| ..., every chord's offset set to its median | 68 | 31 | `chord.offset` 67 of 68 (beyond the range on 34) |
| ..., jump and attack holds x 1.50 / x 1.25 / x 1.10 | 68 | 12 / 40 / 51 | `hold.jump`, `hold.attack`; x 1.10 is not seen |
| ..., a chord's two holds made independent | 68 | 52 | not seen (`chord.corr_holds` unusual on 19, beyond on 6) |
| ..., key times snapped to the 33 ms tick; or a fixed lag after it through an 8 ms device | 68 | 48; 48 | not by the hand rows (the dither and the 30 ms lattice hide it) - **by both tick checks, every case**: n x R^2 = n and 0.82 n |

The user's own keys on the new tick checks: blind p 0.13-0.90 on the 14 stretches, 0.14 or more on every three
stretches taken as three seeds (the old rule failed REF3, REF6 and M2). **JenkinsJob2's stretch in `grade_run2`**
(the old checks, seeds 1 / 2 / 3): tick-phase R 0.066 (missed, bound 0.057) / 0.020 / 0.011; blind 1 of 5 windows
over 3 (missed) / 0 / 0. Together: R is at most 0.032 whatever the phases, under the new bound 0.041 (n about
2,770) - one seed over a 5 % bound in three is what random phases give; 1 window of 15 over 3 is the expected 0.75.
The exact numbers come with the re-run.
**The approved gate's run (2026-12-11; `tools/brain/m2_grade.py`, seeds 1-3 together; outputs `...\m2\gate\run_a.md`,
identical after the merge of `dev`: `run_merged.md`): REF3, REF6 and M2 PASS every fake-clock row; JJ2-2 MISSES the
hand row - stopped for the user (the two decisions below), nothing changed for it, the board row not run.**

| Stretch | The hand (at most 2 unusual, none beyond) | AUC, seeds -> median (the range's p95) | Rhythm, s (the stretch's own) | Tick-phase n x R^2 (<= 4.6) | Blind, p of the sum (>= 0.01) | Replayed | Today's KeyDriver, together |
|---|---|---|---|---|---|---|---|
| REF3 | 0 of 19: met | 0.631 / 0.597 / 0.542 -> 0.597 (0.862): met | 0.792 (0.772): met | 1.03 (n 5,480): met | 0.97, 0 of 21 windows over 3: met | 0 / 0 / 0 | 4 unusual; AUC 0.855 (met); tick 52.2; blind 2e-15 |
| REF6 | 0 of 19: met | 0.692 / 0.747 / 0.714 -> 0.714 (0.880): met | 0.813 (0.825): met | 1.10 (n 5,170): met | 0.68, 1 of 24: met | 0 / 0 / 0 | 3 unusual, 2 beyond; AUC 0.959; tick 41.9; blind 6e-10 |
| JJ2-2 | **4 unusual of 18 (`hold.loot`, `loot.burst_gap`, `chord.corr_holds`, `hold.buff`), 1 beyond (`hold.buff`): MISSED** | 0.691 / 0.626 / 0.678 -> 0.678 (0.734): met | 0.938 (0.915): met | 1.53 (n 2,760; per seed 4.38 / 0.39 / 0.11): met | 0.14, 1 of 15: met | 0 / 0 / 0 | 7 unusual, 3 beyond; AUC 0.872; tick 28.8; blind 3e-6 |
| M2 | 0 of 20: met | 0.619 / 0.639 / 0.582 -> 0.619 (0.832): met | 0.726 (0.735): met | 0.22 (n 7,612): met | 0.38, 2 of 21: met | 0 / 0 / 0 | 5 unusual, 2 beyond; AUC 0.988; tick 78.8; blind 5e-22 |

The other rows: **the final state** (reworded) met - 14 of 318 jump key-downs before the body is free = 4.4 % (the
user's 214 of 2,185 = 9.8 % by the same model on the fitted reference), none held past the free moment; 5 chords with
the attack key first; attack key-downs inside a swing 3.5 % (the user's 5.0 %); the rhythm 0.8538 s = the arithmetic;
nothing replayed 0 of 375. A draw 0.002 ms. Deterministic with humanizing off, and one seed is one stream under three
hash seeds. **The landing row, re-run with `dev` merged (the rate in): still MISSED, unchanged - 257 of 387 = 66.4 %
(even frames), 239 of 387 = 61.8 % (odd); with the landing seen a frame earlier 89.4 % / 89.7 %** - `resynth.py
landing` reads the kept replay's landings as before; not the Motor's to fix (decision 5).
**Decision 3 measured** (`--noop off` against on): 2-50 more key events a run; `hold.jump` moves by at most 0.06 (M2:
0.04 / 0.12 / 0.04 -> 0.10 / 0.16 / 0.10), `lag1.jump` by at most 0.14 (M2 seed 3: 0.06 -> 0.20), `ev.per_sec` by at
most 0.013; no row changes its verdict.

**JJ2-2's four rows, each diagnosed (two subagents; `tools/brain/m2_chord_*.py`, `m2_loot_*.py`, outputs
`...\m2\chord\`, `...\m2\loot\`) - none is a fault of the Motor, which changed 0 holds and 0 gaps after the draw:**
- **`hold.buff`, beyond the range: the range is 2 values.** JJ2-1 has 1 buff press and JJ2-3 has 2, so only 2 of the
  2,000 re-samples are judged (0.167, 0.217). The bot (0.58) draws JenkinsJob2's 12 presses from a pool of 70 casts,
  67 of them Beeperz's (the style holds 3 of JenkinsJob2's); today's KeyDriver is beyond it too.
- **`chord.corr_holds` (the user's addition 1; not gated): nothing is lost.** r is the same within noise from the
  style's pools (0.31-0.50) to the instances drawn, the smoothed draws and the keys sent (0.25 / 0.42 / 0.53). The
  gap is two single chords at n about 100: the user's one chorded held shot at 659 s (holds 0.608 and 0.548 s) - with
  it the user's r is 0.60, without it 0.33; and the bot's copy of it, a `HeldShot(jump=True)` whose jump hold is
  filled in from a jump-shot draw because the fitted stretches hold no chorded held shot (0 of 56) - with it the bot
  is 0.16 / 0.23 / 0.39, without it 0.25 / 0.42 / 0.53. r per stretch and seed, the bot beside the user: REF3 0.42 /
  0.37 / 0.38 (0.37; the fitted 0.15-0.42); REF6 0.41 / 0.38 / 0.56 (0.24); JJ2-2 0.17 / 0.22 / 0.38 (0.58; the
  fitted 0.35, 0.57); M2 0.74 / 0.70 / 0.75 (0.37; the fitted 0.62, 0.72). One chord moves this r by 0.1-0.27 on
  almost every stretch, the user's included (REF3 0.38 -> 0.17 without its most influential pair). No fix: the one
  case is in a graded stretch (stop rule 3).
- **`loot.burst_gap`: another session's bursts in the pool.** JenkinsJob2 has 21 fitted loot bursts at its tier,
  under 30, so E7's rule adds the next tier's - 24 of Beeperz's. The gap between loot presses is 0.180 s in all of
  JJ2 (and in M3) and 0.165 s in REF: 15 ms, across an edge of the 30 ms lattice. With JJ2's bursts alone the row is
  0.051 (the range's p50 0.056), unusual on 0 of 20 seeds (as built: median 0.195, 55 % of 20 seeds).
- **`hold.loot`: the stretch is the user's own outlier.** 14 % of JJ2-2's loot holds are under 0.08 s, 39-46 % in
  every other stretch of the user's; with JJ2's bursts alone the row is still 0.40 (the range's p50 0.32, p95 0.46).

**Waiting on the user (2026-12-11), two decisions - by the user's addition 2 nothing was chased:**
1. **A row whose range has almost no values: judged or not?** `hold.buff` on JJ2-2 is "beyond" a range of 2
   re-samples. Proposed: a row is judged only when at least 5 % of its re-samples are judged (100 of 2,000) - the
   old gate's "under 10 cases: not judged", applied to the range. It touches the gate's runner, so it needs the OK.
   With it JJ2-2 has 3 unusual rows of 17, none beyond: still one over the limit.
2. **JJ2-2's loot rows: accept the miss as explained, or change the pool?** (a) Accept: M2's fake-clock gate is
   met on three stretches and missed on JJ2-2 by rows that are the stretch's own (`hold.loot`), one chord
   (`chord.corr_holds`) and a 15 ms difference between two sessions (`loot.burst_gap`), with a range of two
   stretches of ONE capture - so it holds no session-to-session spread; the board row then runs on REF3, which
   passes. (b) A change of mechanism: a burst's pool (loot, buff) stays with its own recorded state and is not
   widened to another tier's - measured: `loot.burst_gap` inside on 20 of 20 seeds, `hold.loot` unusual on 15 % of
   seeds; JJ2-2 would then likely pass with decision 1. It goes against E7's "the hand's seconds hold no character",
   which this 15 ms contradicts only between sessions. **Recommended: 1 yes; 2 (a)** - the difference is the user's
   own from session to session, and the Motor should not be bent to one capture.
**Answered 2026-12-11 (the user):** **1 YES** - a row is judged only when at least 5 % of its range's re-samples are
judged (E5 e gains the rule; `m2_gate.RANGE_MIN_SHARE`, `score()`; test
`test_a_row_whose_range_has_almost_no_values_is_not_judged`, seen to fail with the rule taken out). **2 (a)** - JJ2-2
stays MISSED on the hand row and is ACCEPTED as explained; no pool is changed.
**The closing run (2026-12-11; `m2_grade.py --seeds 1 2 3 --tag decision1` -> `...\m2\gate\run_decision1.md / .json`):
REF3, REF6, M2 PASS every fake-clock row as before; JJ2-2 MISSES the hand row with 3 unusual of 17 judged, none
beyond** - `hold.loot` (0.486; the range's p95 0.457, share at or above 0.027), `chord.corr_holds` (0.357; p95 0.298,
0.004), `loot.burst_gap` (0.237; p95 0.164, 0.006): the three diagnosed above (the stretch's own short loot holds,
one chorded held shot, 15 ms between two sessions). `hold.buff` is not judged (2 of 2,000 re-samples, 0.1 %); every
other row of the four stretches has 50 % or more of its re-samples judged (the lowest: JJ2-2's `loot.burst_size`
52 %) or none (`hold.hp` on REF3, REF6, JJ2-2 and `hold.mp` on JJ2-2 - not judged before either: too few cases in
the stretch), so nothing else is touched. Against `run_merged.json` nothing else changed: every other row, AUC, rhythm,
tick and blind number of the bot and of today's KeyDriver identical (REF6's `lag1.walk` at the 16th digit). Today's
KeyDriver: still missed on all four (JJ2-2: 6 unusual of 17, 2 beyond).
**The board row (2026-12-11, the user's go; MET).** REF3 as the fake clock's seed 1 re-synthesized it (1,836 key events,
384.9 s of keys; `tools/brain/m2_board.py prepare`) cut where no key is down into two runs (193 s, 191 s) and played
through the Motor's real clock and the board (`tools/hw/motor_bench.py COM8 --stream ... --out m2_board_1 / _2`:
every key typed as F13-F24 into Notepad, the user's hands off, the perception's replay in the main thread, release-all
at the end of each); the hook's two streams mapped back to REF3's keys and clock and judged as one seed
(`m2_board.py grade` -> `...\m2\board\board.md / .json`; the runs' own files `...\motor\m1\m2_board_1\`, `_2\`):

| Row | Gate | Through the board | The fake clock's seed 1 alone |
|---|---|---|---|
| the hand | at most 2 unusual, none beyond | 0 unusual of 19, 0 beyond: met | 0 of 19 |
| AUC | not above the user's own p95 (0.862) | 0.639: met | 0.631 |
| the steady rhythm | inside the user's own | 0.8080 s: met | 0.8040 s |
| tick-phase n x R^2 (the harness's ticks) | <= 4.6 | 0.91 (n 1,836): met | 0.71 |
| blind | p of the sum >= 0.01 | 0.82, 0 of 7 windows over 3: met | 0.75 |
| `late` (written after its due time), run 1 / 2 | p99 <= 1.0 ms | p99 0.459 / 0.548 ms, max 1.93 / 1.46: met | - |
| lost, doubled, out of order (one key, two keys) | 0 | 0 / 0 / 0 and 0 / 0 / 0: met | - |
| the board | - | 2,759 / 2,750 commands, 0 refused, dead-man 0; 0 presses never taken; 0 flagged injected; 0 other keys in the hook's log | - |
| reported: the grid as seen | - | 8.0 ms, R on the gaps 0.996 / 0.997 (at 7.5 ms 0.18 / 0.04) | - |
| reported: events in one report | - | 0.0 % (the user's keyboard 0.8-1.1 %, an 8 ms poll measured 1.4-1.9 %) | - |
| reported: seen after due | - | p50 5.09 / 5.17 ms, p99 11.9 / 12.8, max 16.0 / 16.2 (none over 18); holds within 9 ms of the asked 98.7 % / 98.9 % | - |

1,836 events seen of 1,836 sent. **Found, not looked into:** no two events of the Motor's stream shared one report
(0.0 %), where a poll of 8 ms gave 1.4-1.9 % on the user's own forwarded keys (part 9); a device statistic, reported
and never gated (E5 a) - two events due inside one poll are likely written as two reports by the clock's one command
at a time. And the holds within 9 ms (98.7 / 98.9 %) sit just under M1's 99 % - not a row of M2's gate.

**Built** (branch `motor-build`, e01701d + 0260b4a by the first session; nothing is wired into the hunt loop):
- `tools/brain/style_fit.py`: `cut()` reads a key stream as gestures (jump-shot, held shot, ground shot, jump, tap,
  turn, loot burst, potion, buff, basic), each with the swing of its recorded state (`profiles/recorded/`), what it
  follows and its gap after the body was free, all on the key log's clock; `--set fit` -> `styles/yoav-thief-m2fit.json`
  (E5 c's ten fitted stretches: 1,837 jump-shots, 1,173 jumps, 243 ground shots, 56 held shots, 1,407 turns, 363 taps,
  264 loot bursts, 304 potions, 82 buff casts; the tempo per key family; the hand table; the device).
- `neuro/motor/library.py` (the draw: the pool by attack-speed tier and context, the instance by the tempo, the
  smoothing, nothing replayed), `gestures.py` (the intents by role, an instance -> key events), `motor.py` `play` /
  `cancel` / `expect` / `confirm` / `missed` (the anchors "free", "landing", "swing_end"; the hand rules; the frame
  rule), config `Motor.style`, `frame_s`, `smooth`, `noop_jumps`.
- `tools/brain/likeness.py` (the hand statistics dithered and on a 30 ms lattice, the classifier, the two tick
  checks, the steady rhythm, nothing replayed) and `tools/brain/resynth.py grade | final | landing | cost | run` (the
  scripted brain that hands the intents at 30 ticks a second; `--driver old` = today's KeyDriver).
- By the closing session (2026-12-11): `tools/brain/m2_noise.py` (the noise reference), `m2_replayed.py`, `m2_sheet.py`.
- Outputs: `F:\dev\maple-corpus\work\motor\m2\` - `grade_run1.md / .json` (2026-12-10), `grade_run2.md / .json`
  (2026-12-11, the numbers below), `grade_dry.md` (the harness on fitted stretches), `final.json`, `landing.json`,
  `cost.json`, `streams\`, `noise\noise.md / .json`, `sheets\`.

**Tests:** `tests/test_motor_gestures.py` and `test_motor_style.py` with M1's two files: 76 green. The whole suite on
0260b4a: green but the 8 of `tests/test_corpus.py` that need `assets/mcw/maps/10006141` (in `dev` only). **`bot speed`:
14.9 ms a tick (p90 16.6) at the suite's end, 14.7 (p90 16.2) by `bench.py` alone afterwards** - faster than M1b's
18.9 ms and the baseline's 18.4; nothing of M2 runs on the bench's path, so it is the machine's state that day, not
looked into (the suite's number was taken while this session's own gate run was computing).

**The gate on the fake clock, run 2** (`resynth.py grade --seeds 1 2 3`; X = missed on that seed). The noise columns
are the user's data alone: the floor when the graded stretch is re-sampled 1,000 times in 30 s blocks (its location is
biased upward by the re-sampling: read its width), the floor under 100 other dither seeds, and how many of the user's
own fitted stretches would miss the row if they stood in the bot's place.
**REF3** (9.8 min; the floor = this stretch against REF1, REF2, REF4, REF5, REF7, REF8):

| Statistic | Floor | Gate (floor + 0.05) | The bot, seeds 1 / 2 / 3 | Result | Noise: the floor re-sampled, p5-p95 (min-max) | Noise: the dither alone, min-max | The user's own stretches in the bot's place: missed |
|---|---|---|---|---|---|---|---|
| hold.jump | 0.222 | 0.272 | 0.209 / 0.232 / 0.140 | met | 0.183-0.290 (0.148-0.359) | 0.211-0.256 | 1 of 6 |
| hold.attack | 0.193 | 0.243 | 0.217 / 0.239 / 0.218 | met | 0.165-0.307 (0.121-0.378) | 0.181-0.221 | 2 of 6 |
| hold.loot | 0.067 | 0.117 | 0.210 **X** / 0.100 / 0.030 | **MISSED on 1 of 3** | 0.015-0.118 (0.003-0.272) | 0.010-0.092 | 4 of 6 |
| hold.walk | 0.037 | 0.087 | 0.098 **X** / 0.111 **X** / 0.100 **X** | **MISSED** | 0.041-0.091 (0.028-0.155) | 0.036-0.042 | 3 of 6 |
| hold.updown | 0.107 | 0.157 | 0.069 / 0.051 / 0.086 | met | 0.094-0.193 (0.072-0.266) | 0.095-0.110 | 1 of 6 |
| hold.hp | - | - | - / - / - | not judged (under 10 cases) | 0.059-0.490 (0.059-0.824) | - | - |
| hold.mp | 0.051 | 0.101 | 0.190 **X** / 0.048 / 0.238 **X** | **MISSED on 2 of 3** | 0.062-0.267 (0.028-0.412) | 0.037-0.101 | 5 of 5 |
| hold.buff | 0.323 | 0.373 | 0.308 / 0.231 / 0.308 | met | 0.220-0.470 (0.058-0.553) | 0.246-0.448 | 3 of 6 |
| lag1.jump | 0.158 | 0.208 | 0.039 / 0.003 / 0.092 | met | 0.078-0.232 (0.033-0.302) | 0.150-0.185 | 0 of 6 |
| lag1.attack | 0.255 | 0.305 | 0.107 / 0.020 / 0.006 | met | 0.158-0.344 (0.019-0.464) | 0.232-0.279 | 1 of 6 |
| lag1.loot | 0.104 | 0.154 | 0.011 / 0.068 / 0.133 | met | 0.008-0.222 (0.000-0.744) | 0.015-0.134 | 3 of 6 |
| lag1.walk | 0.214 | 0.264 | 0.038 / 0.054 / 0.065 | met | 0.088-0.334 (0.001-0.429) | 0.208-0.217 | 0 of 6 |
| chord.offset | 0.067 | 0.117 | 0.122 **X** / 0.067 / 0.048 | **MISSED on 1 of 3** | 0.040-0.111 (0.024-0.148) | 0.056-0.075 | 0 of 6 |
| chord.attack_up_first | 0.082 | 0.132 | 0.085 / 0.122 / 0.103 | met | 0.037-0.131 (0.001-0.178) | 0.078-0.086 | 3 of 6 |
| chord.corr_holds | 0.012 | 0.062 | 0.022 / 0.028 / 0.017 | met | 0.012-0.369 (0.000-0.514) | 0.000-0.057 | 4 of 6 |
| turn.gap | 0.072 | 0.122 | 0.125 **X** / 0.136 **X** / 0.126 **X** | **MISSED** | 0.050-0.145 (0.032-0.229) | 0.050-0.092 | 1 of 6 |
| turn.overlap | 0.036 | 0.086 | 0.110 **X** / 0.102 **X** / 0.085 | **MISSED on 2 of 3** | 0.003-0.096 (0.001-0.183) | 0.026-0.050 | 1 of 6 |
| loot.burst_gap | 0.052 | 0.102 | 0.048 / 0.095 / 0.190 **X** | **MISSED on 1 of 3** | 0.022-0.148 (0.009-0.387) | 0.013-0.103 | 3 of 6 |
| loot.burst_size | 0.115 | 0.165 | 0.000 / 0.000 / 0.000 | met | 0.119-0.376 (0.087-0.666) | 0.114-0.115 | 5 of 6 |
| ev.per_sec | 0.167 | 0.217 | 0.041 / 0.044 / 0.044 | met | 0.034-0.363 (0.020-0.516) | 0.163-0.167 | 3 of 6 |

**REF6** (9.8 min; the floor = this stretch against REF1, REF2, REF4, REF5, REF7, REF8):

| Statistic | Floor | Gate (floor + 0.05) | The bot, seeds 1 / 2 / 3 | Result | Noise: the floor re-sampled, p5-p95 (min-max) | Noise: the dither alone, min-max | The user's own stretches in the bot's place: missed |
|---|---|---|---|---|---|---|---|
| hold.jump | 0.201 | 0.251 | 0.164 / 0.206 / 0.130 | met | 0.141-0.259 (0.083-0.304) | 0.173-0.227 | 2 of 6 |
| hold.attack | 0.095 | 0.145 | 0.070 / 0.133 / 0.069 | met | 0.039-0.180 (0.012-0.236) | 0.062-0.119 | 4 of 6 |
| hold.loot | 0.146 | 0.196 | 0.167 / 0.096 / 0.193 | met | 0.085-0.276 (0.037-0.362) | 0.126-0.203 | 3 of 6 |
| hold.walk | 0.086 | 0.136 | 0.097 / 0.115 / 0.076 | met | 0.067-0.125 (0.051-0.202) | 0.076-0.087 | 2 of 6 |
| hold.updown | 0.043 | 0.093 | 0.036 / 0.036 / 0.036 | met | 0.059-0.155 (0.037-0.235) | 0.036-0.050 | 4 of 6 |
| hold.hp | - | - | - / - / - | not judged (under 10 cases) | 0.333-1.000 (0.200-1.000) | - | - |
| hold.mp | 0.188 | 0.238 | 0.357 **X** / 0.357 **X** / 0.143 | **MISSED on 2 of 3** | 0.110-0.384 (0.063-0.670) | 0.131-0.234 | 3 of 5 |
| hold.buff | 0.197 | 0.247 | 0.312 **X** / 0.125 / 0.250 **X** | **MISSED on 2 of 3** | 0.058-0.347 (0.019-0.450) | 0.042-0.226 | 2 of 6 |
| lag1.jump | 0.069 | 0.119 | 0.063 / 0.029 / 0.058 | met | 0.005-0.120 (0.000-0.196) | 0.046-0.076 | 0 of 6 |
| lag1.attack | 0.287 | 0.337 | 0.146 / 0.009 / 0.023 | met | 0.086-0.400 (0.003-0.443) | 0.261-0.331 | 1 of 6 |
| lag1.loot | 0.180 | 0.230 | 0.024 / 0.026 / 0.389 **X** | **MISSED on 1 of 3** | 0.011-0.239 (0.000-0.368) | 0.058-0.181 | 3 of 6 |
| lag1.walk | 0.114 | 0.164 | 0.028 / 0.015 / 0.011 | met | 0.028-0.254 (0.000-0.336) | 0.109-0.117 | 0 of 6 |
| chord.offset | 0.052 | 0.102 | 0.092 / 0.060 / 0.105 **X** | **MISSED on 1 of 3** | 0.043-0.118 (0.028-0.187) | 0.036-0.066 | 1 of 6 |
| chord.attack_up_first | 0.212 | 0.262 | 0.271 **X** / 0.222 / 0.244 | **MISSED on 1 of 3** | 0.156-0.290 (0.108-0.349) | 0.205-0.231 | 2 of 6 |
| chord.corr_holds | 0.140 | 0.190 | 0.193 **X** / 0.154 / 0.322 **X** | **MISSED on 2 of 3** | 0.018-0.361 (0.000-0.458) | 0.105-0.231 | 0 of 6 |
| turn.gap | 0.064 | 0.114 | 0.076 / 0.060 / 0.057 | met | 0.047-0.155 (0.027-0.242) | 0.042-0.095 | 0 of 6 |
| turn.overlap | 0.069 | 0.119 | 0.025 / 0.044 / 0.024 | met | 0.012-0.147 (0.001-0.204) | 0.054-0.076 | 1 of 6 |
| loot.burst_gap | 0.036 | 0.086 | 0.067 / 0.112 **X** / 0.045 | **MISSED on 1 of 3** | 0.020-0.152 (0.009-0.590) | 0.024-0.088 | 3 of 6 |
| loot.burst_size | 0.209 | 0.259 | 0.000 / 0.000 / 0.000 | met | 0.115-0.447 (0.113-0.635) | 0.205-0.209 | 4 of 6 |
| ev.per_sec | 0.150 | 0.200 | 0.022 / 0.034 / 0.020 | met | 0.045-0.326 (0.017-0.489) | 0.150-0.153 | 4 of 6 |

**JJ2-2** (5.54 min; the floor = this stretch against JJ2-1, JJ2-3):

| Statistic | Floor | Gate (floor + 0.05) | The bot, seeds 1 / 2 / 3 | Result | Noise: the floor re-sampled, p5-p95 (min-max) | Noise: the dither alone, min-max | The user's own stretches in the bot's place: missed |
|---|---|---|---|---|---|---|---|
| hold.jump | 0.038 | 0.088 | 0.097 **X** / 0.042 / 0.019 | **MISSED on 1 of 3** | 0.029-0.118 (0.017-0.186) | 0.021-0.064 | 0 of 2 |
| hold.attack | 0.155 | 0.205 | 0.241 **X** / 0.220 **X** / 0.220 **X** | **MISSED** | 0.091-0.267 (0.044-0.353) | 0.095-0.200 | 0 of 2 |
| hold.loot | 0.333 | 0.383 | 0.471 **X** / 0.514 **X** / 0.471 **X** | **MISSED** | 0.226-0.385 (0.160-0.454) | 0.276-0.354 | 0 of 2 |
| hold.walk | 0.079 | 0.129 | 0.130 **X** / 0.122 / 0.097 | **MISSED on 1 of 3** | 0.058-0.150 (0.043-0.204) | 0.079-0.079 | 0 of 2 |
| hold.updown | 0.108 | 0.158 | 0.200 **X** / 0.267 **X** / 0.133 | **MISSED on 2 of 3** | 0.115-0.452 (0.076-0.774) | 0.108-0.108 | 2 of 2 |
| hold.hp | - | - | - / - / - | not judged (under 10 cases) | - | - | - |
| hold.mp | - | - | - / - / - | not judged (under 10 cases) | 0.200-0.767 (0.100-0.933) | - | - |
| hold.buff | - | - | 0.583 / 0.667 / 0.500 | not judged (under 10 cases) | - | - | - |
| lag1.jump | 0.026 | 0.076 | 0.076 **X** / 0.010 / 0.013 | **MISSED on 1 of 3** | 0.009-0.239 (0.000-0.427) | 0.001-0.050 | 1 of 2 |
| lag1.attack | 0.284 | 0.334 | 0.082 / 0.101 / 0.081 | met | 0.131-0.306 (0.005-0.357) | 0.277-0.308 | 0 of 2 |
| lag1.loot | 0.031 | 0.081 | 0.005 / 0.187 **X** / 0.129 **X** | **MISSED on 2 of 3** | 0.013-0.420 (0.000-0.763) | 0.026-0.179 | 0 of 2 |
| lag1.walk | 0.082 | 0.132 | 0.091 / 0.132 **X** / 0.030 | **MISSED on 1 of 3** | 0.013-0.259 (0.001-0.370) | 0.073-0.084 | 1 of 2 |
| chord.offset | 0.163 | 0.213 | 0.153 / 0.199 / 0.211 | met | 0.062-0.265 (0.028-0.359) | 0.119-0.186 | 1 of 2 |
| chord.attack_up_first | 0.064 | 0.114 | 0.124 **X** / 0.056 / 0.085 | **MISSED on 1 of 3** | 0.006-0.204 (0.000-0.290) | 0.037-0.074 | 0 of 2 |
| chord.corr_holds | 0.114 | 0.164 | 0.409 **X** / 0.349 **X** / 0.197 **X** | **MISSED** | 0.019-0.390 (0.001-0.539) | 0.109-0.172 | 1 of 2 |
| turn.gap | 0.119 | 0.169 | 0.186 **X** / 0.201 **X** / 0.181 **X** | **MISSED** | 0.079-0.225 (0.052-0.413) | 0.100-0.132 | 0 of 2 |
| turn.overlap | 0.053 | 0.103 | 0.186 **X** / 0.118 **X** / 0.127 **X** | **MISSED** | 0.004-0.152 (0.004-0.361) | 0.045-0.061 | 0 of 2 |
| loot.burst_gap | 0.048 | 0.098 | 0.237 **X** / 0.220 **X** / 0.051 | **MISSED on 2 of 3** | 0.020-0.126 (0.016-0.208) | 0.016-0.115 | 0 of 2 |
| loot.burst_size | 0.143 | 0.193 | 0.000 / 0.000 / 0.000 | met | 0.157-0.464 (0.143-0.714) | 0.143-0.143 | 0 of 1 |
| ev.per_sec | 0.150 | 0.200 | 0.057 / 0.033 / 0.036 | met | 0.037-0.352 (0.020-0.535) | 0.147-0.151 | 1 of 2 |

**M2** (6.54 min; the floor = this stretch against M1, M3):

| Statistic | Floor | Gate (floor + 0.05) | The bot, seeds 1 / 2 / 3 | Result | Noise: the floor re-sampled, p5-p95 (min-max) | Noise: the dither alone, min-max | The user's own stretches in the bot's place: missed |
|---|---|---|---|---|---|---|---|
| hold.jump | 0.104 | 0.154 | 0.027 / 0.120 / 0.043 | met | 0.082-0.165 (0.057-0.207) | 0.094-0.150 | 1 of 2 |
| hold.attack | 0.093 | 0.143 | 0.110 / 0.134 / 0.109 | met | 0.080-0.137 (0.069-0.172) | 0.082-0.132 | 2 of 2 |
| hold.loot | 0.015 | 0.065 | 0.162 **X** / 0.122 **X** / 0.162 **X** | **MISSED** | 0.014-0.118 (0.005-0.161) | 0.008-0.070 | 1 of 2 |
| hold.walk | 0.138 | 0.188 | 0.056 / 0.065 / 0.051 | met | 0.080-0.216 (0.043-0.284) | 0.137-0.138 | 0 of 2 |
| hold.updown | 0.085 | 0.135 | 0.031 / 0.078 / 0.078 | met | 0.081-0.191 (0.076-0.290) | 0.085-0.085 | 2 of 2 |
| hold.hp | 0.159 | 0.209 | 0.214 **X** / 0.143 / 0.214 **X** | **MISSED on 2 of 3** | 0.131-0.442 (0.115-0.469) | 0.140-0.357 | 1 of 2 |
| hold.mp | 0.320 | 0.370 | 0.467 **X** / 0.367 / 0.333 | **MISSED on 1 of 3** | 0.147-0.455 (0.078-0.613) | 0.207-0.340 | 1 of 2 |
| hold.buff | 0.036 | 0.086 | 0.176 **X** / 0.235 **X** / 0.412 **X** | **MISSED** | 0.053-0.327 (0.036-0.443) | 0.036-0.185 | 2 of 2 |
| lag1.jump | 0.312 | 0.362 | 0.084 / 0.062 / 0.056 | met | 0.231-0.374 (0.158-0.421) | 0.287-0.331 | 0 of 2 |
| lag1.attack | 0.087 | 0.137 | 0.001 / 0.139 **X** / 0.125 | **MISSED on 1 of 3** | 0.012-0.181 (0.000-0.280) | 0.052-0.108 | 0 of 2 |
| lag1.loot | 0.032 | 0.082 | 0.126 **X** / 0.121 **X** / 0.137 **X** | **MISSED** | 0.008-0.328 (0.000-0.641) | 0.003-0.108 | 0 of 2 |
| lag1.walk | 0.128 | 0.178 | 0.023 / 0.006 / 0.021 | met | 0.013-0.211 (0.001-0.277) | 0.121-0.133 | 1 of 2 |
| chord.offset | 0.022 | 0.072 | 0.059 / 0.077 **X** / 0.095 **X** | **MISSED on 2 of 3** | 0.023-0.130 (0.020-0.203) | 0.026-0.066 | 0 of 2 |
| chord.attack_up_first | 0.188 | 0.238 | 0.102 / 0.094 / 0.118 | met | 0.115-0.259 (0.025-0.343) | 0.177-0.197 | 1 of 2 |
| chord.corr_holds | 0.294 | 0.344 | 0.228 / 0.265 / 0.294 | met | 0.189-0.404 (0.093-0.514) | 0.260-0.322 | 1 of 2 |
| turn.gap | 0.070 | 0.120 | 0.103 / 0.091 / 0.138 **X** | **MISSED on 1 of 3** | 0.039-0.147 (0.020-0.215) | 0.048-0.085 | 0 of 2 |
| turn.overlap | 0.016 | 0.066 | 0.035 / 0.021 / 0.085 **X** | **MISSED on 1 of 3** | 0.003-0.087 (0.000-0.143) | 0.000-0.029 | 0 of 2 |
| loot.burst_gap | 0.045 | 0.095 | 0.115 **X** / 0.111 **X** / 0.125 **X** | **MISSED** | 0.030-0.150 (0.015-0.220) | 0.026-0.090 | 1 of 2 |
| loot.burst_size | 0.145 | 0.195 | 0.000 / 0.000 / 0.000 | met | 0.152-0.354 (0.095-0.481) | 0.145-0.145 | 1 of 2 |
| ev.per_sec | 0.122 | 0.172 | 0.026 / 0.041 / 0.026 | met | 0.072-0.155 (0.048-0.225) | 0.112-0.128 | 1 of 2 |

| Row | Gate | REF3, seeds 1 / 2 / 3 | REF6 | JJ2-2 | M2 | Noise (the user's data alone) |
|---|---|---|---|---|---|---|
| the hand statistics, judged rows missed | 0 | **6 / 3 / 4 of 19** | **4 / 2 / 4 of 19** | **11 / 9 / 6 of 17** | **6 / 6 / 8 of 20** | the user's own stretches in the bot's place: 3-10 of 19, 4-9 of 19, 3-4 of 17, 5-11 of 20 |
| the classifier's AUC | <= the floor + 0.05: 0.631, 0.730, 0.627, 0.700 | **0.660 X** / 0.615 / 0.562 | 0.684 / **0.761 X** / 0.703 | **0.674 X / 0.643 X / 0.684 X** | 0.588 / 0.618 / 0.581 (met) | the floor re-sampled p5-p95: 0.610-0.773, 0.620-0.764, 0.556-0.766, 0.615-0.767; the dither alone 0.571-0.592, 0.665-0.690, 0.532-0.591, 0.644-0.677; the user's own stretches 0.444-0.819 (3 of 6 over), 0.606-0.818 (3 of 6), 0.544 and 0.722 (1 of 2), 0.590 and 0.749 (1 of 2) |
| today's KeyDriver's AUC (the "before") | reported | 0.869 | 0.962 | 0.872 | 0.978 | |
| the steady rhythm | within 0.03 s of the stretch's own: 0.7724, 0.8251, 0.915, 0.7349 s | **0.804 X** / 0.792 / 0.790 | 0.818 / 0.801 / 0.813 (met) | **0.958 X** / 0.937 / 0.938 | 0.718 / 0.737 / 0.726 (met) | the stretch's own median re-sampled p5-p95: 0.743-0.796, 0.795-0.866, 0.893-0.960, 0.728-0.757; the user's own stretches outside 0.03 s: 1 of 6, 5 of 6, 1 of 2, 0 of 2 |
| the tick-phase R | <= sqrt(3 / n): 0.041, 0.042, 0.057, 0.035 | 0.019 / 0.029 / 0.012 (met) | 0.032 / 0.027 / 0.024 (met) | **0.066 X** / 0.020 / 0.011 | 0.015 / 0.008 / 0.004 (met) | - |
| blind: 60 s windows over 3 | <= 10 % | 0 / 0 / 0 % of 7 (met) | 0 / 0 / **12 % X** of 8 | **20 % X** / 0 / 0 of 5 | **14 % X / 14 % X** / 0 of 7 | the user's own keys: 14 %, 12.5 %, 0 %, 14 % - one window in 5-8 is 12-20 points; re-sampled p95 29, 22, 20, 14 % |
| gestures replayed | 0 | **1** / 0 / 0 of 376 | 0 | 0 | 0 | - |

Run 1 against run 2 (the same code, another process): identical but for the walk keys' rows and what follows from
them - JJ2-2's `turn.gap` and `turn.overlap` (seed 2: met in run 1, missed in run 2), JJ2-2's AUC 0.688 / 0.633 / 0.694
-> 0.674 / 0.643 / 0.684, the third digit elsewhere (decision 6 i).

| Row | Gate | Result |
|---|---|---|
| the final state (Speed 140, Jump 120; 10 synthesized minutes of REF3's intents) | no jump key-down before `free_at` | **0 of 304 before the body is free of the gesture before; 5 follow their own chord's attack key by 0.7-16 ms: MISSED by the letter** (decision 4) |
| | no attack key-down inside a swing beyond the user's rate | met: 6 of 173 = 3.5 % (the user's 70 of 1,403 = 5.0 %) |
| | the rhythm = the later of the swing's end and the landing + the drawn gaps, within 0.03 s | met: 41 cycles, median 0.8538 s against 0.8538 by the arithmetic (the largest difference 0.0000); the landing is the later moment in 62 % of them |
| no instance replayed | 0 | final state 0 of 375; the graded stretches: 1 of 376 on REF3 seed 1, 0 on the other eleven runs |
| deterministic with humanizing off | - | met (the tests); with humanizing on one seed is not one stream (decision 6 i) |
| a draw's cost | <= 0.05 ms | met: 0.002-0.021 ms by kind |
| a landing predicted from the take-off at every second frame | within 0.035 s on >= 90 % of JJ2's same-platform jumps | **MISSED: 257 of 387 = 66.4 % (even frames), 239 of 387 = 61.8 % (odd)**; seen minus predicted p5 / p50 / p95 -0.030 / +0.020 / +0.038 s; with the tracker's one late frame taken off 89.4 % and 89.7 % (decision 5) |
| through the board | the hook's stream passes the fake clock's table | NOT RUN in run 2 - **run 2026-12-11 under the approved gate: MET** ("The board row", above) |

**The noise reference** (`tools/brain/m2_noise.py --reps 1000 --dither-seeds 100`, a subagent's measurement; no bot
stream in it; its point floors, floor AUCs and rhythms reproduce `grade_run1.json`):
- **A, the floor re-sampled:** each graded stretch cut into 10-17 blocks of about 30 s at moments with no key down,
  drawn with replacement 1,000 times, the floor taken again against the same fitted stretches. The p5-p95 width is over
  0.05 on every statistic of every stretch (the narrowest: `hold.walk` 0.051 on REF3; the widest: `chord.corr_holds`
  0.34-0.37, `lag1.loot` up to 0.41); blocks of 15 s and 60 s say the same. The floor AUC's width is 0.14-0.21. The
  re-sampling itself raises a distance (the floor AUC's median 0.66-0.70 against the points 0.58-0.68): the width is
  the result, not the place.
- **B, the dither alone** (100 other seeds, no re-sampling): under 0.01 on the counts and the long holds; over the slack
  on the short holds and the loot rows - M2's `hold.buff` 0.036-0.185 (the gate's point floor, 0.036, is the lowest of
  the 101), M2's `hold.hp` 0.140-0.357, REF6's `hold.buff` 0.042-0.226, JJ2-2's `lag1.loot` 0.026-0.179, REF3's
  `loot.burst_gap` 0.013-0.103. The floor AUC moves by 0.02-0.06.
- **C, the user in the bot's place:** each fitted stretch against the graded one by the gate's own rule. Hand rows
  missed: against REF3 7, 6, 3, 8, 10, 9 of 18-19 (REF1, 2, 4, 5, 7, 8); against REF6 9, 9, 6, 4, 7, 4; against JJ2-2 3
  and 4 of 16-17; against M2 5 (M1) and 11 (M3) of 20. The stretches are as long as the graded ones or longer, and each
  is itself part of the floor's reference, so the counts are low if anything. Where a statistic comes from the
  stretch's own content the bot has it for nothing (`loot.burst_size` 0.000, `ev.per_sec` 0.02-0.06 - it replays that
  stretch's intents) while the user's other stretches score 0.12-0.38.
- Found by it: `blind` on the user's own keys is over the 10 % gate on three of the four stretches (one window of 7
  or 8); the classifier gives 0.44 and 0.47 for two of the user's stretches against REF3 (about +-0.1 of noise at
  these window counts); the rhythm row fails 5 of the user's 6 REF stretches against REF6, whose own median (0.825 s)
  is high among REF1-8 (0.77-0.84 s).

**The one replayed gesture** (`tools/brain/m2_replayed.py`): REF3, seed 1, the jump-shot the user made at 1371.25 s,
drawn from the instance recorded at 392.14 s (swing 0.60 s) with two double-tap attack presses. Its events 4-6 - the
jump key's up, the second attack press's down and up - have the gaps 76.295 and 75.066 ms; a chord recorded at 806.06 s
on JenkinsJob2 (swing 0.75 s: another tier, never in this draw's pool) has 76.2 and 75.1 ms between its attack-down,
jump-up and attack-up. A chance match across two gestures, not a replay of the drawn instance: the library's own
check (`_fresh`) covers a chord's four events and not its double-tap presses, the gate's check covers both.

**What differs from the plan's text** (the first session's reasons as its code and commits give them):
- **E3, which instance:** by rank on one speed score under a single hand tempo, not a random instance stretched by a
  tempo. The reason (`library.py`): in the recordings a chord's jump hold predicts the next chord's attack hold almost
  as well as its own next one, so one tempo carries the jump and the attack key; and a rank pick takes every instance
  equally often, so the holds' distribution, the chord's offset and which key comes up first stay the recorded ones
  where a stretch would move them. In the numbers: `lag1.jump` and `lag1.attack` are met on 22 of 24 runs; JenkinsJob2's
  `chord.corr_holds` is missed on all three seeds (decision 2) - whether the pick causes that is not known.
- **"Follows a jump":** from 0.3 s before the landing to 0.6 swings after it, not 1.5 s (`style_fit.AFTER_JUMP`): 0.6
  swings is the horizon that makes an attack press continue a run, and jumps with no shot are no chain (part 8) - later
  than that the next gesture is the brain's decision. **A jump key held 0.5 s or more** is a held key the brain owns
  (hop after hop while it is down), not a gesture. What either changes in the numbers: not measured.
- **Jump presses before the body is free:** kept in the instances (`xj`: 118 presses on 94 instances), not played
  (decision 3).
- **The final state's row by the letter** (decision 4). **The landing row** (decision 5).
- **Walk presses merge:** the bot's stream has 198 / 197 / 200 walk presses against the user's 231 on REF3, 189 / 177 /
  185 against 206 on REF6, 111 / 113 / 115 against 131 on JJ2-2, 269 / 279 / 274 against 285 on M2 (2-15 % fewer; the
  first session's count: 11-19 %). The cause is not established; `hold.walk` is missed on REF3 on all three seeds.
- **The docstrings** of `resynth.py` and `style_fit.py` still say "within 1.5 s of a jump's landing".

**Found, not looked into:** the tick-phase R and the blind check each miss on one or two of the twelve runs with no
pattern by seed; 1-6 intents refused a run; the bot's `hold.buff` on JenkinsJob2 is drawn from a pool of 3
fitted casts (not judged).

## Step M3 (2026-12-11): DONE - 11 rows MET (the facing row by the user's eye); the run's median gap MISSED by 3 ms and the held key's spacing MISSED on the MP step's own scatter, both ACCEPTED by the user as explained
**Built** (branch `motor-build`, 91f8c6d): `python -m neuro motor-check OUT --character NAME --arduino PORT`
(`neuro/runtime/motor_check.py`, config `MotorCheck`): a script asks the Motor for the row's list as a brain will,
only at ticks - `place` (a walk to where the list fits, when it does not where we stand), `walk` (a walk key 3 s one
way, one `hold` call for the swap, 3 s back), `turns` (4 `Turn`), `jumps` (6 `Jump` in place, one run: each asked with
`("free", None)` once the one before has begun), `walk_jumps` (3 + 3 `Jump(side, moving)`, the walk key down 0.5-0.7 s
before the first), `shots` (a run of 12 `JumpShot` to the side we do not face), `ground` (3 `GroundShot`, the sides in
turn), `held` (`HeldShot` of 4 casts), `end`. It does the brain's part of E4: the first air frame after a standing one
-> `motor.confirm("takeoff")`, an MP step of the skill's cost -> `motor.confirm("cast")`, `motor.missed` logged. MP
under a part's casts -> `Tap("mp")` first. Safety as a hunt (Lie Detector, HP, focus), and: not seen for 0.3 s ->
every key up and the part again; a walk key down 60 px from the floor's end -> stopped. The run's folder: `ticks.jsonl`
(`timings.us`: the tracker's place of us and the HUD's MP), `keys.jsonl` (the Motor's), `hook.jsonl` (this PC's key
hook, **in its own process** - `python -m neuro.runtime.keylog PATH T0` - so it never waits for the perception's
interpreter), `check.json` (the facts of the profile in use, the style's two gaps, every gesture's planned presses,
casts and believed facing, the board's and the Motor's lines). **The grader:** `tools/brain/m3_grade.py RUN [--like]`
-> `m3.md`, `m3.json`; every number from `check.json` (its docstring states each row's measurement).
- **The list is laid on level ground** (found by this step: Perion Street Corner's long floor is level for 743, 900,
  810, 180 and 743 px, slopes between): the first walk and the first walking jumps go where the level stretch is
  longer, and `place` walks to the start from which the list's reach (567 px one way, 238 the other at JenkinsJob2's
  facts) stays on it; the grader leaves out a walk window whose height changes and a jump that does not land at its
  take-off height. **The user stands anywhere on the middle level stretch, x -448..447** (the low part between the two
  slopes).
- **How two rows are measured** (the row gives no method): the air time by PLAN-motor part 7's way - a parabola through
  our feet's height on the air frames, the time between its crossings of the take-off height (the tracker's own
  frame count is printed beside it: it reads long while a landing is seen a frame late, HANDOFF's open item); a
  walking jump's distance = the sideways speed fitted on the air frames x that air time, the walk key down from 0.4 s
  before the jump key to the last air frame.
- **The run of 12 goes one way** (the row's list); the gesture's own turn is played by its first shot, by each ground
  shot and by the held shot (the stars: LEFT x 12, then RIGHT, LEFT, RIGHT, then LEFT - or mirrored; the log names
  them). A turn inside a run (between two shots, a swing running) is not in M3's list: PLAN-utility step 2's.

**Tests** (`tests/test_motor_check.py` 16, `tests/test_m3_grade.py` 10; with the motor, runner, key-log and profile
files 166 green): the real Motor on a fake clock against a small simulated game (the game's rules of E4) plays the
list in order, nothing down at its end, every take-off and cast confirmed, every star where believed, the run's
rhythm; unseen -> every key up and the part again; short of MP -> a potion; no room -> refused; the floor's end ->
stopped; an unseen take-off named. The grader: a clean run meets every row, and each fault fails its own (two ignored
jump presses, a cast without its MP step, a walk 10 % off the fact, a swing the facts do not have, a key left down,
keys a fixed lag after the ticks, the board's line). The live loop end to end with stand-ins (a fake window, the
simulated game, the real clock thread). The real style on JenkinsJob2's calculated facts: the list whole, 0 refused.
**The whole suite** (after the live runs, on the user's word): 859 green; `bot speed` tick 16.6 ms (p90 18.6)
against the baseline's 18.4 - not slower (the run-analyst agent was reading a run beside it).

**Measured before the live run, with no game** (the script on the real Motor, `styles/yoav-thief-m2fit.json`,
JenkinsJob2's calculated facts, the simulated game; 100 seeds; the script in this section's test harness):
| What | Number |
|---|---|
| the style's two gaps at JenkinsJob2's tier (the standing jump-shots that follow a shot: 89 instances, all of swing 0.75) | gap 0.090 s, offset 0.0676 s: **the row's target 0.75 + 0.090 + 0.068 = 0.908 s** (the row's text: 0.91) |
| the Motor's cast -> cast gap, all 1,100 gaps of 100 runs | median 0.925 s, mean 0.927 (p5 0.814, p95 1.066) |
| ONE run's median (11 gaps), over the 100 runs | median 0.926; p5 0.886, p95 0.962; min 0.877, max 0.973 |
| **runs whose median is within 0.04 s of the target** | **82 of 100** - one run in five to six misses the row by its draws alone |
| jump key-downs before the swing's end of the shot before | 0 of 1,100 |
| chords with the attack key first (M2's decision 4; no take-off follows: the jump press falls in the swing) | 26 in 1,200 shots (2.2 %; the user's 2.3 %) |
| the tick-phase n x R^2 of a run (n about 108) | median 0.55; over 3 (the row's `R <= sqrt(3 / n)`): 2 of 100; over 4.6 (E5 e): 0 of 100 |
| the list's length | 54-55 s |
**Asked of the user before the run, and answered (2026-12-11):** (1) the run row: "As written" - a miss is reported
beside this table and decided then; (2) the tick row's bound - the row's `sqrt(3 / n)`, or E5 (e)'s 4.6 that replaced
it in M2's gate: **not answered**; judged by the row's letter, both numbers given. **Answered 2026-12-13 (the user,
to "the tick-phase bound of the live rows (3 or 4.6)"): "4.6"** - the live rows' tick-phase bound is n x R^2 <= 4.6,
E5 (e)'s, in this plan and in PLAN-utility's live gates.

**The live runs (2026-12-11; the user watching; started from this session's elevated console on the user's go;
`motor-check ...\runs\motor\m3-live --character JenkinsJob2 --arduino COM8`; the map recognised at the start, 0.99;
JenkinsJob2 level 14 on the middle level stretch of Perion Street Corner's long floor; graded by
`tools/brain/m3_grade.py`, each run's `m3.md`; read again by the run-analyst agent, each run's `analyst\`).**
- **Run 1, `20261211_125141`: void for the two cast rows - the character was out of throwing stars** (the user):
  the MP stayed at 422 through all 16 attack presses, so no cast was made. What needs no cast was as run 2's: 21 of
  21 take-offs (lag 0.037 s), the run's median key gap 0.924 s (no cast: the keys' own times), the walk 150.1 px/s,
  the air time 0.559 s, the hop 84.5 px, tick n x R^2 1.17, `late` p99 0.476 ms, 0 refused, nothing down. Five hits
  by one Dark Stump (HP 252 -> 51, one HP potion): three jump presses fell 0.03-0.11 s into a knock-back and took off
  nothing (not made standing). **The run-analyst's read** (`analyst\`): the chat line said "You have used up all of
  your throwing-stars." from 9.9 s, before the first key; the game played the attack animation on all 16 presses,
  facing the side asked, no star, no MP. It reproduced the take-off lags (0.013 / 0.037 / 0.063 s), the run's 11 key
  gaps and the frame-count air time to the digit, the walk at 150.4 px/s by its own windows (the grader: 150.1), and
  found all 110 sent key events in the hook's log (seen less sent -4.6 / 0.05 / 8.0 ms). Its parabola over ALL air
  frames gives 0.571 s (0.562-0.583, rms 1.2-3.9 px) where the grader's, which leaves out the frames within 3 px of
  the ground (a landed frame still labelled air), gives 0.559 (rms 0.47): both inside the row.
- **Run 2, `20261211_125528` (stars restocked): THE GATE'S RUN.**

| Gate row | Gate (from the facts of the profile in use) | Run 2 | |
|---|---|---|---|
| a take-off after a jump press made standing, no swing running | >= 95 % within the run's median lag +- 0.053 s (a period + 0.02); the median <= 0.12 s | 23 of 23; lag 0.039 s (0.011-0.067); 1 press not judged (in the air) | MET |
| an MP step of the skill's cost (8) after an attack press made with MP, no swing running | >= 95 % within 0.383 s (0.35 + a period) | 16 of 16; delay 0.19 s (0.04-0.26) | MET |
| the held key casts every `us.swing_s` | 0.75 +- 0.05 s | 4 MP steps of 4 casts; gaps 0.866, 0.734, 0.667 s (mean 0.756) | **MISSED - ACCEPTED** |
| the run of 12: no jump key-down before the swing's end | 0 | 0 (the jump key 0.049-0.280 s after it) | MET |
| ... its median cast -> cast gap | 0.908 +- 0.04 s (0.75 + the style's 0.090 + 0.068) | 0.951 s (0.897-1.098, 11 gaps) | **MISSED by 0.003 s - ACCEPTED** |
| the walk against `us.walk_speed` | 150.0 px/s +- 3 % | 150.3 px/s (24 windows) | MET |
| the air time against `us.air_s` | 0.563 +- 0.02 s | 0.559 s by the parabola (0.554-0.578, 23 jumps, fit rms 0.46 px); by the tracker's frames 0.600 | MET |
| a walking jump's distance against `us.hop_px` | 84.5 px +- 8 % | 84.1 px (84.2, 83.8, -35.8, 84.2, 84.1: the third turned round by a hit at its take-off; the fifth not judged - its key came 4 ms before the landing frame) | MET |
| the facing belief right on every shot | the user's eye | 12 LEFT, then RIGHT, LEFT, RIGHT, the held 4 LEFT: **"yes" (the user)** | MET |
| the tick-phase R | <= sqrt(3 / n) = 0.1682 | R 0.1677, n 106 (n x R^2 2.98; E5 e's 4.6); the hook's stream R 0.134 | MET |
| the board's line | 0 refused, dead-man 0 | 551 commands, 551 answered, 0 refused, dead-man 0 | MET |
| `late` p99 | <= 1.0 ms | 0.342 ms (p50 0.107, max 0.344; 106 key events) | MET |
| nothing down at the end | none | none at the list's end, none at the exit, none closed by the hook | MET |
- **The run row's miss is the draws'**, as the table above this one has it: every key went out as planned (the jump
  key after the swing's end = the gap drawn, to the millisecond); run 2 drew a median gap of 0.143 s where the
  style's median is 0.090 (the hand tempo's slow part), and 0.951 lies inside one run's p5-p95 (0.886-0.962). Run 1's
  keys: 0.924. **ACCEPTED by the user ("accept", 2026-12-11).**
- **The held row cannot be resolved by the MP step.** A cast's moment is seen only by its MP step (no pose of ours is
  read), and that step's own delay after the cast was 0.04-0.26 s in this run (sd 0.069; in the air 0.12-0.26,
  standing 0.04-0.14): gaps between steps scatter by about +- 0.1 s. Their mean, 0.756 s, is the swing to 6 ms; 4
  steps for 4 casts asked. **ACCEPTED by the user as not measurable to +- 0.05 s so ("accept", 2026-12-11).**
  **Measured after that by the run-analyst from our pose** (`facts.patches` of every tick - the box of moving pixels
  around us changes shape with the pose, and a crescent beside it marks the star leaving the hand; checked by eye on
  the frames; `analyst\throws.py`, `patches.py`, `throws.json`): the four casts begin at 58.786, 59.553, 60.286 and
  61.052 s - **gaps 0.767, 0.733, 0.766 s (22-23 ticks; mean 0.755), every one inside 0.75 +- 0.05**; the star leaves
  0.433 s after each. By that signal the row is met; the MP step trails a cast's first pose by 0.033-0.134 s. A row
  that needs a cast's moment (PLAN-utility's) should take it from the pose, not from the MP step.
- **The run-analyst's read of run 2** (`analyst\`; `q4_stars.png` = a row of frames a throw): every star flew the
  way believed on all 16 shots (the star patches lie on one side only, 4-19 a throw; none undecidable) - beside the
  user's "yes"; it reproduced the take-off lags (0.0105 / 0.0392 / 0.0669 s, n 23), the 16 MP-step delays, the run's
  11 gaps (each = 0.75 + the gap drawn for that shot, to the millisecond) and the frame-count air time to the digit;
  the walk 150.7 px/s by its own stretches (the grader: 150.3); the air time by its parabolas 0.562 (gravity free)
  and 0.564 (gravity fixed at the facts' 1,947) where the grader has 0.5585 - all inside the row. Two faults of the
  grader's report it found are fixed (the run row's two halves are judged apart; a hop counts the way its walk key
  points) - no verdict changed.
- **Reported, not gated - like the user** (the hook's stream of run 2): the chord's offset 0.064 s (0.024-0.128; the
  style's median 0.068, the user's 0.067); holds - jump 0.200 s, attack 0.128, walk 0.176; the hook saw every key the
  Motor sent (106 of 106), none flagged injected, seen less sent 0.1 ms at the median (-4.5 to 7.6: the board's 8 ms
  poll); `us.takeoff_lag_s` measured 0.038 s (24 cases), `us.cast_lag_s` 0.191 (16). The rate: 30.0 a second, 4 late
  ticks of 1,600 (0.25 %), the longest gap 107.6 ms (the cloud finder: `docs/prompts/bot-fps.md`); tick work p50
  21.5 ms. `--like` (likeness.py's hand table against JJ2's reference) was not run: a scripted list is not play.
- **Found, not looked into:** the stretch was not quiet in either run (run 2: three hits, at 13.8, 32.4 and 34.0 s;
  one walking jump of 35.8 px and one left out); the tracker's own 3 % line fired on the air time in both runs (0.594
  and 0.593 s seen against 0.563: the landing seen a frame late, HANDOFF's open item - at 30 looks a second it reads
  0.03 s long); the tick row passed its letter at 2.98 of 3 - with E5 (e)'s 4.6 it is not close; motor-check does not
  notice a cast that costs no MP (run 1: every "expected cast" line, no stop), nor the user's own keys during
  `settle` (run 1: `down`, `right` and right Shift at 9.9-14.6 s, the character taken off a rope - all before the
  Motor's first key). **By the run-analyst on run 1:** the first jump-shot of the run drifted 87 px - its own turn tap
  (`right` 47.824-47.913) was still down at the jump key (47.886), the other 11 moved 0 px; a `Turn` tap of 0.13-0.18 s
  walks us 24-33 px, the held shot's turn tap of 0.225 s 38 px; `place` overshot its 81 px by 20; a knock-back is 9
  ticks in the air with a rise of 19 px, and the HUD's HP follows the damage number by 0.17-0.50 s; the tag reader
  lost us for 0.33 s while the camera scrolled after a fall (frames 156-162), and our first second on a rope was
  placed `air`. **By the run-analyst on run 2:** shot 1 of the run was again a moving jump (its turn tap `left`
  38.540-38.765 across the jump key at 38.753: 90 px) - so on both runs the gesture's own turn makes the first
  jump-shot travel a hop; the HUD's MP step follows the key by 0.087-0.262 s for the 12 presses made in the air
  (median 0.213) and 0.041-0.137 s for the 4 made standing, while the star leaves the hand 0.47-0.53 s after the key
  in both (the step, not the cast, is late in the air; n 4 standing); two attack animations exist (the usual one, and
  an upright one with a low throw: held cast 3, jump-shot 9); the run's stars killed the Dark Stump at 47.3 s (5 hits
  by us in the tracker's events); the turn taps before two ground shots slid us about 20 px while the attack ran.
- **Re-checked by the plan manager (2026-12-12; a run-analyst agent, its own script on run 2's raw files, not the
  grader: `analyst\manager\recheck.py`, `recheck.json`, `extra.py`, `extra2.py`): every verdict and every number of
  the table above stands.** 10 rows recomputed to the printed digit (`late` on 98 of the 106 events - the 8 walk-key
  events have no planned time in check.json: p99 0.303 ms); the board's line has no raw record in the run's folder (only
  check.json's text; the hook saw 106 of 106); the facing row not re-checked. Two differences, both in the text beside
  the table: the MP step's delay "in the air 0.12-0.26, standing 0.04-0.14" is not reproduced - by the tick before
  the press: in the air 0.087-0.262, standing 0.041-0.252 (three jump-shots pressed on the last standing frame); by
  gesture: jump-shots 0.087-0.262, ground and held 0.041-0.137; sd 0.071-0.074, not 0.069. **Found, for the open
  question on the tick row's bound: the row's 2.98 is all the key-UPS'** - the 53 key-downs alone are uniform (R 0.056,
  n x R^2 0.17), the 53 key-ups alone give R 0.32, n x R^2 5.48, over both bounds (3 and 4.6); their phase clusters
  (median 0.40). Not looked into (a scripted list; the holds' ends seem tied to the ticks): to look at before
  PLAN-utility's live rows use the statistic.

## Step M4a (2026-12-20, 00:50-01:30): DONE - every row MET but the attack key held (6 / 5 / 4 casts against 4), ACCEPTED by the user as explained; both walk keys "the same as this pc" (the user)
**The user's answers, 2026-12-20:** the attack row (a) - accepted as explained (four swings to 4 ms in 3.0 s, a
knock-back in hold 1, the MP step no clock); the both-walk-keys row: "the same as this pc". M4a is closed; M4b next.
The user at this PC's keys, the second PC set up by hand before each run (one list each). Tools: `tools/hw/p7_keys.py`
(new, e3ce014: `rate`, `notepad`, `game`; tests `tests/test_p7_keys.py`, 16 on a fake board and drawn strips),
`tools/hw/p7_grade.py` and `tools/brain/p7_bank_both.py` (c306929, the graders). Outputs
`F:\dev\maple-corpus\work\second-pc\p7\` (`notepad_20261220_010259.json` + PNGs, `game_20261220_011628.json`,
`rec\20261220_011622_card` (150 s, 0 dropped), `grade\`, `bank\`) and `...\second-pc\delay\m4a_20261220\r1-3\`.
- **The card's rate:** 59.97 (20 s, before anything), 60.01 (the Notepad run), 60.003 (the recording): inside 59.9-60.1. MET.
- **The lost key: no test run (the user).** No key was seen lost in any run (the Notepad run's first M, every trial,
  180 delay presses, the game's first key: an MP step 0.147 s after it). The Device Manager setting was not read.
- **P7 in Notepad** (Notepad not maximized: the line read from x 557 to 1441; Consolas, an advance of 8 px):

  | Row | Measured | This PC's (delay 1, speed 31) | |
  |---|---|---|---|
  | M held 3.0 s, 2 times | 77 / 77 characters; the repeat delay 516.6 / 499.8 ms; the rate 30.3 / 30.2 a second; the first character 76 / 71 ms after the key | 500 ms, 30.0 a second | within 10 %: MET |
  | H, N, U, W down 20 ms apart, up together 0.25 s after the last | 4 characters, 5 of 5 (by the steps and by the line's end; the picture reads "hnuw"); shown 64-78 ms after the first down, 128-149 after it the last | - | MET |
- **The day's delay** (`delay.py keys COM8 card --presses 60 --area 556,212,40,20`, 3 starts, the game behind Notepad):
  180 of 180 seen; p10 63.4, **p50 70.9, p90 80.2**, max 86.9 ms; **p90 - p10 16.8**; over 200 ms: 0 (starts: p50 69.0 /
  76.5 / 69.9). MET (p90 <= 150, spread <= 30). The fast state of 2026-12-16 (70-72), not the 89 of 2026-12-17.
- **P7 in the game** (Neuralz, Henesys Hunting Ground II's bottom floor; the keys written into the recording's key log
  by `neuro/card/keys.py`'s rendezvous, 72 events; graded from a kept replay at 30 looks a second, `carddump.py rec
  ... --step 2`, our tag seen on 2,310 of 2,310 looks; times after the key-down as written):
  - **The attack key held 3.0 s: MISSED by the letter.** MP steps of -8: **hold 1: 6** (0.147, 1.013, 1.747, 2.347,
    2.880, 3.113 - a knock-back at +1.18, 89 px, by an Orange Mushroom; 2.880 and 3.113 only 0.23 s apart, not
    explained), **hold 2: 5** (0.313, 1.013, 1.780, 2.346, 3.080 - the last 0.08 s after the key-up was written),
    **hold 3: 4** (0.146, 0.846, 1.679, 2.479). Two MP rises (+11, +3) inside holds, not determined. What the row did not
    allow for: 3.0 s is four swings to 4 ms (4 x 0.749 = 2.996 s), so whether a fifth cast starts at the key-up is a
    race of a few ms, and the MP step is no clock (77-332 ms after a cast: "Phase 2 as it turned out", 2). Casts were
    not counted by pose.
  - **A walk key held 3.0 s:** +462 / -462 / +458 px (436.5-463.5); 0 looks without movement inside a hold; started
    0.146-0.147 s after the key, still 0.28 s after its up. MET, 3 of 3.
  - **The chord, the attack key 37 ms after the jump key:** a take-off 10 of 10 (0.078-0.118 s after the jump key,
    peaks 77-78 px), an MP step 10 of 10 (0.093-0.305 s after the attack key). MET.
  - **Both walk keys** (one, the other 0.2 s later, the first up 1.0 s after that, the second 0.5 s later), 5 of 5 the
    same: we walk the first way 33-38 px, **stand still for all ~0.8 s with both keys down**, then walk the second way
    from 0.105-0.139 s after the first key's up (78-85 px). Sheet `grade\both_sheet.png`. **The bank's cases
    (`bank\both_bank_sheet.png`, `both_bank_longest_sheet.png`):** the user's keyboard never holds both walk keys that
    long - 378 overlaps in JenkinsJob2's 8 captures, both down for at most 0.33 s; in the reference 94 of 192 turns
    overlap (49 %, not a third), both down p50 0.030 s, max 0.060. The one longer level case (0.238 s, `20261211_224146_1#0`
    140.31 s) slows to a stop while both are down (x 212, 206, 205), as here; v83 (HeavenClient PlayerStates.cpp
    33-41): both down = no walk. **The row's comparison has no like case in the bank: the user's word is asked.**
- **Found:** the user's "both walk keys down" is a roll of 0.007-0.06 s, not a hold: the scripted 1.0 s is no human
  case (it tests the game only).

## Step M4b (2026-12-20): DONE - every row MET or decided by the user (the part `late`'s two L 17.4 ms apart ACCEPTED as measured; the HDMI row on 1 run)
**Built** (`utility-build`): `python -m neuro motor-check OUT --card --arduino PORT --character NAME [--only PART ...]`
(`neuro/runtime/motor_card.py`; `--card` without `--arduino` is refused - SendInput would type on this PC; a port
another program holds is named "BUSY ... (`neuro forward`?)" and nothing is pressed). M3's script on the card's loop:
`card/live.py`'s reader, `Frames`, `Viewer` (the play window), `Maps` -> `CardPerceiver`, the Pacer at 30 looks a
second; the window finder with `lose=1` (one missed look of the bar = searched again at once; found at the same place =
kept). F8 here = every key up and the run's end (GetAsyncKeyState). No key hook (the board's keys never come back here).
- **(1) The guard** (`CardGuard`, the Motor's `focused()`): the link `ok`, the newest frame under 0.1 s old, the card's
  rate over its last 300 frames by the beat (a missing frame counted: one drop does not move it; not known before 300 =
  off) inside 59.9-60.1, the game window found at its parity. Off -> the key clock lets go of everything (it asks before
  every write and every 0.05 s) and **the run ends** - nothing is pressed again by itself; a new run is the user's word
  (the second PC may need the user's hands: stop rule 8).
- **(2) L** in `motor.py` (`Motor.lateness`, 0 = the host): an open expectation is given up when its window's end + L
  has passed; the tick's own time = now - t0 - (t + L). Nothing else of the Motor changed. In the loop: until L is
  measured the frames' times are their arrival and **the perceiver gets none of our keys** (`track/measure.py` keeps
  its newest 200 take-off lags: the part `late`'s 12 would teach it the card's lateness as `us.takeoff_lag_s`); from L
  on every frame's time handed on is its arrival - L, our keys go to the tracker up to it, and the looks not later than
  the last one handed on are passed over (2 at the switch).
- **(3) The part `late`** (`Script(card=True)`, first after `settle`; config `MotorCheck.late_jumps` 12,
  `host_takeoff_lag_s` 0.038, `late_band_s` 0.030-0.110, `late_takeoff_s` 0.6): each `Jump` asked once the one before
  has landed and we stood `settle_s`; its key-down's "sent" time (keys.jsonl's `t`, the write + `link_ms`: the clock
  the host's 0.038 was measured on - M3's `us.takeoff_lag_s`, key "sent" -> first air frame) -> the first air look's
  arrival. L = the median less 0.038, logged, set; outside the band the run ends (stop rule 12); a jump with no take-off
  in 0.6 s ends it (stop rule 11). `--only late` plays it alone.
- **After any stop** (F8, the guard, the list's end): `MotorCheck.after_s` = 3 s more looks with nothing pressed (mode
  `after`): the stop rows' "where we stand once every key is up" (not in the row's text: the row reads looks after F8).
- ticks.jsonl: `obs.t` = the time handed on, `timings.arrival`, `timings.L`, `age_ms`, `tick_ms` (the cut + observe);
  check.json: the host's fields + `card` (rate, L, the part `late`'s jumps, the guard's last word, the looks' numbers).

**Tests** (`tests/test_motor_card.py`, 19; no board, no card):
- **With L = 0 the Motor is today's to the digit:** `tools/brain/m4b_golden.py` wrote, on c6d6a7e before any change, the
  real Motor's whole stream on M3's simulated game for 5 cases (seeds 1 and 7; a second unseen; the part `back`; two
  jump presses the game ignores = 2 expectations given up): every key event's time, every gesture's anchor, casts and
  end, the missed, the tick's own time. After `motor.py`'s change, lateness 0 and an always-true guard: identical
  (json's exact floats). `tests/test_motor*.py`, `test_motor_check.py`, `test_m3_grade.py` unchanged: 140 green on the
  Motor's change alone, before anything else was changed.
- The Motor: an expectation given up at its window's end + 0.03 s with L 0, only after + 0.063 with L 0.063; the tick's
  own time the same with the frames moved by L (to 1e-12 s: (t - L) + L is no exact float); a reaction drawn with L
  0.063 = the one with L 0, same seed (exact).
- **The guard** (the real Motor and clock on a fake clock, a walk key down): the frames stop (every key up 0.1 s + at
  most a tick after the last frame), the window not found, the rate off (61.3), the link lost (each: within one tick) -
  then everything back for 2 s: nothing pressed. Off until the card's rate is known.
- **The part `late`** on the simulated game with a card's 0.06 s: L 0.045 + 0.06 + the look's wait - 0.038, set in the
  Motor and the script, each jump asked after the one before landed; L outside the band (a card's 0.13) ends the run
  with nothing down; a jump the game ignores ends it (stop rule 11).
- **The kept replay of `20261219_002407_card` with its own keys** (the amendment's looks table and its 227 judged jump
  presses): L from its first 12 jumps **0.0665 s**, the whole recording's 0.0633 (within 0.010: met). With L every
  judged take-off inside its expectation's window, **227 of 227**, each by its own first air look, **none given up
  before its frame came**; with L = 0 (shown once, then restored): **114 of 227**, the other 113 given up before their
  frame came. The landing predicted from a confirmed take-off less the landing seen (on the key clock: its look's
  arrival - 0.063): median **-0.0566 s** (n 162 level jumps, p10 / p90 -0.0575 / -0.0565) against the host's **-0.0533**
  (M3's run 2, n 23, -0.086..-0.020): 3.3 ms apart, met; with L = 0 **+0.0099** (83 jumps): off by L, as asked.
- **The card loop end to end** with stand-ins (a 60-a-second card, a board whose keys reach M3's simulated game 0.06 s
  late, the tracker's parts on that game): `--only late jumps` -> L in the band, every tick before it at its arrival
  and none of our keys to the perceiver, every tick after it at arrival - L, the times handed on never back, 0 missed
  after `late`, the 3 s after with nothing down; F8 during the walk -> "stopped by F8", nothing down, standing still on
  the looks after. The command line: `--card` without `--arduino` refused; a busy port named, nothing pressed; `--only
  late` without `--card` refused.

**The live rows, 2026-12-20 11:59-12:24 (STOPPED: two rows missed; the HDMI row not run).** The user at this PC's keys,
Neuralz on Henesys Hunting Ground II's bottom floor; runs `C:\Users\Yoav\dev\neuro\runs\motor\m4b-live\` (15 folders).
Three faults of the build found and fixed on the way, each with its test (commits after 028fc38): **the guard's rate**
read 67.33 on a card at 60.01 in the first run (the arrivals came in bursts while the map loaded; counting the gaps by the
beat took each late gap for several frames) - now 1 / the slope of a line through (the frame's number, its arrival) over
300 frames, read again on 300 frames after the load; nothing was pressed. **F8 missed once** (the user pressed, the walk
went on: looked at once a look, a short press fell between two) - now its own thread every 5 ms. `--late-jumps N` added:
**the user, 2026-12-20: 2 jumps for the cable and HDMI runs** (L enters their bound at 150 px/s: 10 ms = 1.5 px).
- **The busy port: MET.** `neuro forward` running -> "the port is BUSY - another program holds it (`neuro forward`?):
  close it first; nothing was pressed"; no run folder. Forward closed, started again: 10 keys into Notepad, 10 shown (the user).
- **The part `late` twice: MISSED (the two L 17.4 ms apart, the row 10).** Run 1 (12:02, `120221`): 12 of 12 take-offs,
  key -> first air look median 114.5 ms (98-137), **L 76.6 ms**; run 2 (12:23, `122333`): 12 of 12, median 97.2 (66-136),
  **L 59.2 ms**; both inside 30-110. Every walk run measured L too - the eleven of 12 jumps in time order: 76.6, 67.8,
  58.5, 57.2, 54.0, 61.0, 52.0, 57.3, 62.8, 59.5, 59.2 ms (the 2-jump ones 65.5, 53.7, 68.2): L moves by ~25 ms in 20
  minutes, run 1 the high one; "the median of 12 is good to about 5 ms" (the amendment, from one recording) does not
  hold between runs. Run 2 was not quiet: a mob knocked us 90 px back (HP -6), its jump 2 landed on the platform above
  (y -148, node 34) and jumps 3-12 were made there; its `place` then stopped at that platform's end (the edge rule).
  The day's Notepad delay (M4a, 00:50-01:30): p50 70.9, p90 80.2 ms.
- **A walk key held, the process killed (TerminateProcess, 0.7 s into the walk): MET, 3 of 3.** Moved from the last look
  to where the next start's first looks stand: 174 / 169 / 177 px against `us.walk_speed` x (1.0 + L + 0.1) + 20 =
  195 / 194 / 194 px.
- **F8 during a held walk key: MET, 5 of 5** (after the fix; the missed press is the run `120947`). The key-up in the
  Motor's log 2-8 ms after F8 was seen; the last movement 0.21-0.24 s after; 0.5-2.5 s after: 60 of 60 looks seen,
  0 px moved, each.
- **The serial cable pulled** (the USB-to-TTL adapter's USB plug at this PC; a first try with the wrong cable played to
  its end, `121828`): **MET, 3 of 3.** The link lost (twice a read error, once a write timeout), the guard stopped the
  run at its next tick, the key-up in the Motor's log 2-7 ms after; moved from the look at the stop to where we stood:
  102 / 177 / 165 px against 195 / 193 / 195 (the board's dead-man let go 1.1-1.2 s after). Run 1: a mob hit us at
  the same moment (HP -8, a knock-back of ~20 px), then the walk went on until the dead-man.
- **The speed: MISSED on the share over 33.3 ms and the rate.** 30 of 7,507 looks (without the 1 of a lost tag a run)
  over 33.3 = 4.0 in 1,000 (the bar: 1); looks a second 29.1-29.8 a run (late ticks 0.23-2.2 %). The tick's p99 26.6-28.8
  ms a run (one short cable run 60.7: 5 of its 267) - met (31); `late` p99 0.23-0.59 ms - met. Where the 30+ fall: the
  first 1-4 looks of every run (the GPU's first passes: fit 34, diff 18 ms) and ONE look ~4.5 s into every run with
  `track` or `world` 30-37 ms - Python's full garbage collection, which `card/live.py` takes out with `gc.freeze`
  (`Collections`): **left out of `motor_card.py` - the build's omission.**
- **No key was lost** (every jump of every part `late` took off, 0 refused, 0 dead-man in every run's board line).
- **Not run: the HDMI cable** (last; stopped before it).

**The user's answers (2026-12-20, 12:27):** the part `late`'s row - "(a)": **ACCEPTED as measured** (both L inside the
band, 24 of 24 take-offs; L moves ~25 ms between runs: each run measures its own, D3); the speed - "fix and proceed";
the HDMI row - "ok", then **"change it to 1 run and not 3"**.
- **The speed, again, after the fix** (9709df4: the run's own perceiver looks at 8 frames before the script's first
  look; garbage collection frozen for the run, `card/live.py`'s `Collections`): two runs of `--only walk turns jumps
  walk_jumps` (`123038`, `123204`; L 59.0 / 56.7 ms; 24 + 24 jump presses, every one after L confirmed): **30.0 looks
  a second, 0 late ticks of 1,535 and 1,514, 0 of 3,046 looks over 33.3 ms; the tick's p99 27.2 / 26.6 ms, max 30.4 /
  29.4; `late` p99 0.41 ms: MET.**
- **The HDMI cable pulled** (at the capture card's input; `--late-jumps 2`; 1 run, the user's word; `123420`): the
  card went on at 60 frames a second, black; the first black frame arrived between 34.849 and 34.882 s (the looks on
  each side), the window finder lost the game, the guard stopped the run and the `right` key-up was written at 35.028 s
  - **0.15-0.18 s after the first frame without the game (the row: 0.5 s): MET, 1 of 1.** Nothing pressed after it (the
  run ended). The HDMI back: the card's rate 59.996 a second (7 s, nothing pressed), the game window found at (545, 0)
  (before: (551, 12)).
- **`bot speed`** (the whole suite on the build, 1,334 passed): tick 15.5 ms (p90 17.6) against the baseline's 18.4 -
  not slower (the two references before it 14.5 / 14.7: no perception code changed).
- **M4b: every row MET or decided by the user** - the part `late`'s two L 17.4 ms apart ACCEPTED as measured; the HDMI
  row on 1 run. Found and not fixed: the card's key -> first air look in the part `late` ranged 64-137 ms within runs
  and L 51-77 ms between runs within 30 minutes (the amendment's "good to about 5 ms" was one recording's); mobs on the
  bottom floor near x 0-100 hit us twice (the cable run 1, the part `late` run 2) and once knocked us onto the platform
  above (y -148): the part `late` judges every take-off of a jump key, a knock-back's too (M5's floor is to be cleared).

**Before M5, the manager's check (2026-12-20; a helper, `tools/brain/m5_lag_check.py [--loose]`, outputs
`F:\dev\maple-corpus\work\utility-plan\m4-amend\m5_lag_check\`): M5's row "that median within 0.015 s of L + 0.038 s"
on M4b's two runs with jumps after the part `late`** (`123038`, `123204`; the lag = key sent -> the first air look's
arrival, the part `late`'s own clock; a press judged when the look before the key is seen and `stand`, no attack key
0.749 s before, us seen on every look to the take-off): the later presses' median less (L + 0.038) = **+6.5 ms (n 7)**
and **-10.5 ms (n 8)** - inside 15, but one press decides it: with the 4 presses whose landing was read one look late
(`air` at the floor's height) taken in, `123204` reads **-20.2 ms (n 9)**. Why: 11 of the 26 later jump presses are
not made standing (the script chains them at the landing: 5 still 4-10 px up, 4 the landing read late, 2 the gesture's
own second press), and a median of 6 is good to about +-20 ms, not 5 - the first 6 against the last 6 jumps of the 14
parts `late` of 12: median 8.3 ms apart, max 21.9, 3 of 14 over 15 (the lags' spread within a part: sd 8.5-20.9 ms).
No drift inside a run (+0.28, -0.32 ms/s). The 2-jump run `123420` gave L 46.5 ms (the day's range is 46-77, not
51-77). **The row's bound is the user's to decide before M5 (the status block).**

## Step M5 (2026-12-20): DONE - every row MET but two, both ACCEPTED by the user as explained (the held key: the HUD's server echo counted as a fifth step; the run's median gap 0.8 ms under the band: the draws)
**Built** (`utility-build`, 0025b5e + the fixes after the run): `tools/brain/m3_grade.py` grades a card run (check.json
`card`) by M5's rows - every frame at its arrival - L, the take-off row on the strict judge after the part `late` with
the median within 0.030 s of L + the host's lag (the user, 2026-12-20) and the lost-tag share, the held key's 4 or 5
steps on the mean gap, the run's gap in one run's p5-p95 (`RUN_BAND`), the tick on the looks' arrivals at 4.6, the new
arrival row, nothing down by the Motor's log and the last 2 s of looks (`md_card`; the docstring's "A CARD RUN"); tests
`tests/test_m3_grade.py` (+20; each changed row failing on its own fault). **Found on the way:** `cast_model` held an
attack press with no key-up forever - a test that took the log's last key-up out grew to 87 GB (the user saw it,
killed); now held to the run's last look, with a unit test. On M4b's runs `123038` / `123204`: every row played met,
the take-off median off by +0.7 ms (n 11) and -10.1 ms (n 12) - the "look before" on the moved clock keeps more presses
than `m5_lag_check.py`'s arrival clock (n 7 / 8). `profiles/Neuralz.toml`: the HP / MP potion keys delete / end (the user).
**After the run, two faults of the new rows fixed** (each with its test; the arrival one shown failing without the
fix): the arrival row judged a jump key inside a swing (a chord with the attack key first: the game takes no jump);
nothing down asked for the script's look at the list's `end`, which a run stopped in a part never reaches.

**The live run, 2026-12-20 15:44 (`C:\Users\Yoav\dev\neuro\runs\motor\m5-live\20261220_154435_card`; the user at this
PC, Neuralz on Henesys Hunting Ground II's bottom floor; graded `m3.md`, read by the run-analyst `analyst\`).** The list
whole through `held`; stopped in the part `back` (PLAN-utility 2a's, not M5's gate: below). L = **78.2 ms** (part `late`:
12 of 12, key -> first air look median 116.2 ms, 91-128).

| Row | Gate | The run | |
|---|---|---|---|
| take-off, made standing (strict), after the part `late` | >= 95 % within median +- 0.053 s; median within 0.030 s of L + 0.038; lost tag <= 10 % | 25 of 25; lag (moved) 0.0276 s (0.011-0.051), **off -10.4 ms**; lost tag 0; not judged: 1 not standing, 1 in a swing | MET |
| an MP step of 8 after an attack press with MP | >= 95 % within 0.383 s (+ L = 0.462 from the key to the arrival) | 17 of 17; lag 0.148 s (0.025-0.247) | MET |
| the held key | 4 or 5 MP steps for 4 casts, mean gap 0.75 +- 0.05 s | 5 steps, gaps 0.567 / 0.533 / 0.233 / 0.800, mean 0.533 | **MISSED** |
| the run of 12: no jump key-down before the swing's end | 0 | 0 (the jump key 0.005-0.281 s after it) | MET |
| ... its median cast -> cast gap | 0.886-0.962 s | **0.8852** (0.790-1.086, 11 gaps) | **MISSED by 0.8 ms** |
| the walk / the air time / a walking jump | 150 px/s +- 3 % / 0.563 +- 0.02 s / 84.5 px +- 8 % | 150.2 (34 windows) / 0.560 (23 jumps) / 84.2 (6) | MET |
| the facing belief | the user's eye | 12 RIGHT, then LEFT, RIGHT, LEFT, the held RIGHT: as asked | the user's |
| the tick phase (arrivals) | n x R^2 <= 4.6 | 1.87 (n 148); downs 1.32, ups 0.64 | MET |
| arrival, from the picture | the first key, the first after the longest pause (3.18 s); no two in a row without | 70 of 70 judged presses with their effect | MET |
| the board / `late` p99 / nothing down | 0 refused, dead-man 0 / <= 1.0 ms / none, still | 805 commands, 0 refused, dead-man 0 / 0.43 ms / none down, 0.0 px on the last 61 looks | MET |

**Reported:** key sent -> first air look (arrival) p10 / p50 / p90 / max 93 / 110 / 126 / 129 ms (n 37; the forwarded
recording's 83 / 101 / 120 / 144); the frame's age p50 / p99 0.02 / 0.09 ms; the tick 22.7 / 29.5 ms; 30.0 looks a second,
0 late ticks of 2,420 (the loop's count), 5 of 2,418 looks over 33.3 ms.

**Why the two rows missed (the run-analyst, on the frames):**
- **The held key: the character cast 4 times, not 5.** The 275 between 264 and 267 is a TRUE HUD value (the frame
  `frames\002064.jpg` reads 275/397, the bar rose 2 px with it): the server showed 272 + a +3 MP recovery before it had
  charged cast 2, then charged it (the tracker's own events: "shown back by a server value (+3)", "subtracted again by
  the server"; 280 - 4 x 8 + 3 = 251). The grader counts that echo's second -8 as a step. By our pose (M3's method,
  `analyst\throws.py`) the four throws are 0.733 / 0.767 / 0.733 s apart (mean 0.744), each cast within a look of the
  plan's 93.695 / 94.445 / 95.195 / 95.945; no fifth (standing still to 97.3 s). With the echo's pair taken as the +3
  it is: 4 steps, mean gap 0.711 s - inside. The same echo (-8 / +11 / -8) came in the part `shots` too (84.5-84.8 s);
  the +3 recoveries 10.17 and 9.97 s apart.
- **The run's gap: the draws.** Every sent gap is the planned one to 0.2 ms (the board's link 5.4-5.6 ms), the game
  threw each star on its key's beat (throw gap less key gap -24..+29 ms, mean -0.9); the drawn gap's median 0.0816 and
  offset's 0.0571 against the style's 0.090 / 0.0676 - one run's draws at the band's low edge, as M3's 0.951 was at its
  high one.

**Found, not fixed:** the style draws a negative chord offset (shot 3: the attack key 32 ms before the jump key) - that
jump-shot cannot take off and cast from the ground (M2 decision 4's 2.3 %; the run's 4 negative gaps were folded to
their absolute value by the gesture); the part `back` starts at x -84 under the hay bales (node 34, ~66 px above the
floor, x ~-36..+20, under our 77 px apex): its first hop landed on them and the floor's-end rule stopped the run (the
level-stretch check in `motor_check.py` sees no platform above); the part `late`'s 7 "expected take-off not seen"
lines are its own lags (94-128 ms) against the 0.12 s window before L is set.

**The user's answer (2026-12-20): "(a)"** - both rows ACCEPTED as explained; M5 is closed and the plan is done.

## Stop rules
1. A gate missed: stop with the numbers. No workaround, no lowered gate.
2. M1's timing gate missed with the clock as a thread: stop with the profile and the bench's numbers. The next try,
   on the user's word, is the clock as approved on 2026-11-29 - its own process, owning the serial port (E2, "The
   fallback") - not a looser gate.
3. What is fitted on one capture is graded on another, never on itself. (2026-12-10, proposed - question 6: where a
   state has one capture, a stretch of it that the fit never read counts as another: REF's parts, JJ2's thirds.)
4. Anything the game does with our keys that the user's own keys do not show (a dropped press, a swing that does not
   start): stop with the frames and the key log, read by the `run-analyst` agent.
5. A key left down after a stop, a focus loss or a crash test: stop - it is the layer's first duty.
6. One live run at a time; nothing presses keys while the user records or plays. The board types into whatever
   window is in front: a bench run starts only on the user's word, with Notepad (or the tool's own sink window) in
   front, never the terminal; it lasts at most 5 minutes and ends with release-all. (M2's gate plays two such runs: E5 d.)
7. A step would need a change in the firmware, the board's USB identity or the forwarder's rule: stop and ask - they
   are measured as they are (`docs/arduino.md`). `leonardo.py`'s heartbeat is M1's to change, nothing else of it;
   the forwarder for two PCs exists (`neuro forward`) and M4-M5 change nothing of it.
   **One exception (the user, 2026-12-19: "reflash but careful and make sure it's revertable"):** M4a may flash a
   firmware change that does nothing but the lost-key fix - a failed or suspended USB send answered with its own
   status, the link woken and waited for before the first key - and only when the second PC's own setting did not
   cure the loss. Careful and revertible means, in this order: (a) the diff shown to the user and OK'd before
   anything is flashed; (b) the firmware as flashed today built again from its commit and kept as a .hex beside the
   new one (`F:\dev\maple-corpus\work\second-pc\firmware\`), and that old .hex flashed FIRST and checked - so the way
   back is proven before the new one goes on; (c) flashed with the board's USB plug in THIS PC (`firmware/build.ps1`,
   `docs/arduino.md` "Flashing"), nothing on the second PC; (d) after each flash, before anything else: the USB
   identity as `docs/arduino.md` has it (`usb_dump.py`, `hid_caps.py`), `keys_check.py`'s 62 keys, the dead-man's
   time (1.001-1.008 s), and M1's timing rows by `motor_bench.py` (0 keys lost, doubled or out of order, `late` and
   the seen delay inside M1's gate); any of them off = the old .hex back and stop; (e) `tests/test_leonardo.py`
   and `test_forward.py` green with `leonardo.py` reading the new status.
8. Phase 2: nothing is installed or run on the second PC, and nothing is sent to it while the user's hands are on it
   but the user's own forwarded keys (PLAN-second-pc stop rules 4 and 5).
9. Phase 2: a step would need the card perception to behave differently (our tag lost at a take-off more often
   than M5's row allows, a tick over its bar): stop and ask - the fix goes into PLAN-card-perception. M4b started
   before M4a is closed, or M5 before M4b: stop and say which is missing.
10. A fact calculated from the character file leaves what the footage or the run shows by more than its tolerance
    (M1b, M3): stop with both numbers. The profile lacks an item or a buff, or a rule is wrong: no constant is tuned,
    and no fact is replaced by a measured value, to make a gate pass.
11. Phase 2 (2026-12-19): the board's answer is never taken for a key's arrival - "0 refused" means the board got the
    command over the serial wire. Arrival is read from the picture. A key whose effect the picture must show and
    does not - the run's first key, the first key after a pause, or two presses in a row: every key up, stop with
    the frames and the key log. No retry is built around a lost key, and no key is sent only to keep the link awake
    (`.claude/rules/brain.md`: only input a real hand could make).
12. Phase 2 (2026-12-19): the card's lateness outside 0.030-0.110 s, Notepad's key -> picture p90 over 150 ms or its
    p90 - p10 over 30 ms (PLAN-second-pc stop rule 2), or the card's rate outside 59.9-60.1 a second: stop. The fix is
    the hardware's state (the card's USB cable replugged for the rate; PLAN-second-pc, "The second PC's settings"),
    never a wider window, and no lateness is typed in by hand to make a row pass.

## Questions for the user
**Answered 2026-11-29: all three "yes"** - the 7.5 ms grid, the clock as its own elevated process, the presses that do
nothing kept at the user's rate. **Since the amendment of 2026-12-06:** answer 1 holds only where no board is in the
path (the offline tests, the SendInput fallback) - behind the board the grid is its 8 ms poll, the value the user
chose with its USB identity (2026-12-05: "8ms"); answer 2 is asked again as question 4; answer 3 stands.

1. **The 7.5 ms report grid: should the bot's keys sit on it too?** Recommended: yes. It is what your keyboard does
   to your own presses, the period is read from your recordings into the style file, and 0 switches it off. It
   changes when a key is sent by at most 7.5 ms, never which keys or how long.
2. **The clock as its own process** (a second small Python process, elevated like the bot): OK? It is what gives the
   0.1 ms timing and a dead-man release that survives a crash of the bot. The alternative (a thread) measured 1.4 ms
   late at the median and 9.4 ms at worst under load.
3. **A press that does nothing** (19 of your 394 jump presses took off nothing; 89 of 803 attack presses fell inside
   a swing): should the library keep these as you make them (recommended: yes, at your rate - they are part of your
   stream), or only presses that act?

**Open (2026-12-06):**

4. **ANSWERED 2026-12-08: "yes"** - the clock is a thread, gated by M1's timing on the board; the process stays the
   fallback of stop rule 2. The same day the user: the Arduino key path as it is (the USB-to-TTL adapter, the board,
   its 8 ms grid) "is good enough to proceed and doesn't require more work for now". The question as asked:
   **The clock as a thread of the bot's process, not its own process?** Recommended: yes, gated by M1's timing on
   the board. The process was approved for two things the board now does itself: the grid (its 8 ms poll, whatever
   the bot's timing) and a dead-man that outlives the bot (1 s, in the firmware). A thread keeps the key path exactly
   as `serve --arduino` has it today and leaves the forwarder where it was debugged. What a thread risks, measured on
   2026-11-28 with a busy main thread (10 ms of pure Python in every 16): a write 1.4 ms late at the median and
   9.4 ms at worst - behind the board that moves about one key in six to the next poll (8 ms later), and at worst
   by two polls. What the real perception does to it is M1's first number. If M1's gate fails, the process is
   built (stop rule 2); it must then own the serial port and the forwarder's hook too.
5. (2026-12-08, later: M2's simulations go through the board - DECIDED 2026-12-08, 5 - so this recording is what would
   make the grid comparable too; asked again, not answered: the amendment session asks it.)
   (2026-12-08, the user: the utility plan's 30-minute reference is made with `record` on the user's own keyboard,
   "no card no arduino, like before" - it is not this recording. The question stays open; it matters at M3.)
   **A recording of your own play through the board** (`serve --arduino COM8 --forward-keys`, F5 / F6; 10 minutes of
   assassin farming, or the utility plan's 30-minute reference itself)? With it the bot's live keys are graded
   against yours from the same device, grid included. It needs one check first (a recording made with
   `--forward-keys` has not been run live: `docs/arduino.md`, "Not checked yet") and your word that play through the
   forwarder is your normal play ("1-2 dropped keys" were possible on 2026-12-06). Without it the live likeness is
   gated on the hand's statistics and the two grids are only reported (E5).

**Answered 2026-12-10 (the user, to the plan manager):** 5 agree (not now; 10 minutes of JenkinsJob2 before M4). 6
agree. 7 yes (M1b). 8 yes ("recording will come in due time"). 9 ok (Perion Street Corner; the live steps pass
`--map 10004040` while the map is not recognised at the start - the plan manager's note). On 6's drift the user:
"was I getting more sluggish as the session grew longer? we could implement something like that down the line" - a
later idea (E6 keeps fatigue out of this plan); what the reference shows: the attack hold's median by 10-minute part
0.113, 0.120, 0.113, 0.120, 0.128, 0.131, 0.157, 0.141 s, the walk hold 0.45 -> 0.97 s, the double taps and the MP
potions a minute falling, the rhythm (the swing + the gap) without a trend - one session, so fatigue, the map's state
and a change of habit are not told apart.

**Open (2026-12-10, the amendment):**

5. (asked again) **A recording of your own play through the board?** What changed: the hand's statistics no longer need
   it (E5 a: dithering takes a grid's effect out - measured). It would still give the device's side like for like (the
   share of events in one report) and show that the forwarder does not change your play. Recommended: not now; 10
   minutes on JenkinsJob2 before M4, where your forwarded keys are the only record of you anyway.
6. **Stop rule 3 read by stretches** where a state has one capture (REF's 80.9 minutes in 8 parts, JenkinsJob2's 16.6
   in thirds): OK? Recommended: yes. REF drifts inside itself (the attack hold's median 0.113 -> 0.157 s), so a fit on
   its first hour graded on its end would grade the drift; the fitted and the graded parts are interleaved instead.
7. **A new step M1b before M2** (the facts calculated from the character file; the events' reach and flight from
   them): OK? It is where "Speed and jump are calculated, not measured" is built and checked on the footage.
8. **The final state's rhythm is an extrapolation:** at Jump 120 the landing comes 0.03-0.04 s after the swing's end,
   and no footage has the landing as the later moment inside a run. The plan uses your same gap after it. OK to go on
   so, with a recording asked for when a character has Haste 10 or more?
9. **JenkinsJob2's live map: Perion Street Corner** - the only one of the three with its own reference (the same
   character on the same map: every "like the user" number has a baseline with nothing else changed), a long flat
   floor, mobs of 1 to 5 casts, 5 touches in your 16.6 minutes. Its risk is perception's, not this plan's: M1's live
   run did not recognise the map at its start (after the client patch of 2026-12-09). OK - with Line 1 <Area 1> next,
   when JenkinsJob2 outgrows it?

**Answered 2026-12-19 (the user, to the amendment session of phase 2):** M5 runs on **Neuralz at Henesys Hunting
Ground II**; the lost-key check may end in a firmware reflash - "reflash but careful and make sure it's revertable"
(stop rule 7's exception); P7 is "Folded into M4" (M4a's rows); "usb selective suspend (in advanced power options) was
disabled during the 12/12 lost keys test, no need to retest". **Answered earlier, found recorded:** the tick-phase
bound of the live rows is n x R^2 <= 4.6 (the user, 2026-12-13: "Step M3", PLAN-utility "Decisions"). **Question 5 is
closed for phase 2:** 21 minutes of the user's play through the board on the second PC are on record
(`F:\dev\maple-corpus\card\20261219_002407_card`, `runs\card\20261218_234219_card_1` in the card-build worktree) and
measured against the user's own range ("Phase 2 as it turned out", 4); the recording through the board on THIS PC
(the board's own grid as a PC's hook sees it) was never made and nothing in M4-M5 needs it.
**Answered 2026-12-20 (to the plan manager):** the amendment's decisions D1-D5 ("Phase 2 as it turned out", 7) -
"plan approved"; no lost-key test series, and the user at this PC's keys during the second PC's tests ("Decisions in
force").

## Session prompts (ready to paste; Opus; each ends with the `handoff` skill)
(The plan manager's prompt was here, last as of 2026-12-12: in git at f4feccb. The manager's role is now
`.claude/skills/manager/SKILL.md` - `/manager PLAN-motor.md`; where the plan stands: the status block.)
(The amendment session's prompt was here: run on 2026-12-10; in git at 21fa860.)
```text
Motor, step M1b (the character's facts; Opus, high). The amendment of 2026-12-10 is APPROVED (question 7: yes).
Read PLAN-motor.md - "What was measured" parts 7-8, E7, step M1b, stop rules 1, 3 and 10 - PLAN-utility.md measurement 7
(the throw's box, the reaction's delay), neuro/track/facts.py, measure.py and events.py (docstrings), neuro/profile.py,
config.Events, profiles/ and profiles/recorded/, tests/test_track_registry.py and test_profile.py,
tools/perc/track/replay_events.py, tools/brain/amend_move_q1.py and amend_shot.py (how each fact was measured; their
outputs: F:\dev\maple-corpus\work\utility-plan\amend\move\ and shot\). Branch motor-build, in its worktree. Tests
first. Build: the facts of E7's first table, calculated in track/facts.py from the profile and the client files and
again when a buff starts or runs out; the two live lags in track/measure.py; the 3 % line; config.Events' reach and
flight from the facts; capload.py's recorded character. No game, no GPU: the gate is the tests, the five kept replays
and replay_events. A calculated fact that leaves the footage by more than its tolerance: stop with both numbers (stop
rule 10) - nothing is tuned. Numbers into the plan under "Step M1b".
```
```text
Motor, step M1 (phase 1: the Motor's shell and its key clock, through the Arduino board). Needs the user's answer 4.
Read PLAN-motor.md - "The key path", Words, measurements 3-5, E1, E2, E4's verbs, step M1, the stop rules -
docs/arduino.md, .claude/rules/brain.md, neuro/runtime/keys.py with tests/test_keys.py, neuro/keyboard.py,
leonardo.py and forward.py (their docstrings) with tests/test_leonardo.py and test_forward.py,
tools/brain/proto_motor_clock.py and keydriver_timing.py, tools/hw/forward_bench.py. Branch motor-build, in its worktree
.claude/worktrees/motor-build (other sessions use the main folder; what the worktree lacks: the plan's "Steps"). Build
neuro/motor/clock.py (a thread: due times, sleep then spin, no grid and no repeat of its own behind a board) and
motor.py with the KeyDriver's verbs, the heartbeat from motor.tick, `--motor new` for run / serve / goto beside
`--arduino PORT [--forward-keys]`, tools/hw/motor_bench.py, our sent keys to the tracker (us, the measurers and
track/events.py). The firmware, the board's identity and forward.py's rule are not touched. Tests first. Then the gate
in its order: tests; the timing on the board (the user plugs it into this PC and says go - Notepad in front, hands
off, at most 5 minutes a run, release-all at its end; the perception's replay runs in the main folder, the user told
before a speed number is taken); the live 3 minutes with the user. Numbers into the plan under "Step M1"; a gate
missed: stop.
```
```text
Motor, step M2 (phase 1: the style file, the gestures, the likeness score; Opus, xhigh). Needs M1b and the user's
answers 1, 3 and 6. Read PLAN-motor.md - "What was measured" parts 1, 6, 8 and 9, E3-E5, E7, step M2, the stop rules -
and tools/brain/keys_anatomy.py, jumpshot_kinds.py, capload.py, amend_hands.py, amend_move_lib.py (a cycle on the key
log's clock), amend_rate.py (re-timing, the tick phase). Branch motor-build. Build tools/brain/style_fit.py
(-> styles/<name>.json: every capture with its recorded state), neuro/motor/library.py and gestures.py, the anchor
"free", the hand rules and the frame rule in motor.py, tools/brain/likeness.py (numpy or torch only), the re-synthesis
harness with 30 ticks a second. Fit and grade exactly as E5 (c). Everything on the fake clock first (no grid
anywhere); then the gate's last row through the board: ask the user for the go, Notepad in front, hands off, two runs
of at most 5 minutes, release-all at the end of each. Numbers and the statistics tables into the plan under "Step M2";
a gate missed: stop.
```
```text
Motor, step M3 (phase 1: the gestures live, through the board, on JenkinsJob2; Opus, medium). M2 is DONE (2026-12-11)
and the rate is merged (57338d4: the bot looks 30 times a second). Needs the map recognised at F7 (it was on
2026-12-10 21:54, score 0.98; if it is not: stop - it is perception's - unless the user says to go on with
`--map 10004040`, reported); and the user at the game with JenkinsJob2 on Perion Street Corner, the board plugged in,
its profile's levels checked by the user that day. Read PLAN-motor.md - "The key path", E2, E4, E5 (with e), E7, step
M3, "Step M1" (the live run and how the hook logged it), stop rules 4-6 and 10 - docs/arduino.md, docs/prompts/
bot-fps.md "State" (the cloud finder's long tick once a second on cloud maps), tools/hw/motor_bench.py. Branch
motor-build, in its worktree C:\Users\Yoav\dev\neuro\.claude\worktrees\motor-build (utility step 1's close runs beside
you in utility-build's: one live run and one speed number at a time - ask the user before either). Tests first. Build
`python -m neuro motor-check` (`--character`, `--arduino PORT`; this PC's key hook logs the run) on the Motor's
gestures as M2 built them (`motor.play`, the anchors, the style file), run it with the user watching (an elevated
console, any running bot stopped first, about 90 s on a quiet stretch of the long floor), read the run with the
run-analyst agent. Every gate number comes from the facts of the profile in use, none from this prompt. Numbers into
the plan under "Step M3"; a gate missed: stop with the numbers, no workaround. End with the `handoff` skill.
```
```text
Motor, step M4a (phase 2: the second PC's key path made trustworthy; Opus, medium; no code in neuro/). Needs the
user for under an hour, at THIS PC's keys ("Decisions in force": what needs hands on the second PC is listed for the
user before a run, never in the middle of one): the board's USB plug in the second PC, the adapter on COM8, the card free
(card_view, serve --card and neuro forward closed), an empty Notepad in front on the second PC. Read PLAN-motor.md -
the status block, "Decisions in force", "Phase 2 as it turned out", step M4a's row, stop rules 6-8, 11, 12 -
PLAN-second-pc.md ("The delay over an hour, and the false starts", row P7, its stop rules), docs/arduino.md, the
docstrings of tools/hw/lost_key.py and delay.py. Worktree .claude/worktrees/utility-build (no .venv there: the main
folder's .venv\Scripts\python.exe, run from the worktree). Order: the card's rate; NO lost-key test series (the
user, 2026-12-19: the row - at most one short look); a key seen lost in any run -> stop and remind the user of the
second PC's Device Manager setting the row names, the firmware only on their word under stop rule 7's exception;
then P7 (write tools/hw/p7_keys.py test-first on a fake board, then Notepad, then the
game with record --card and the user watching); then the day's delay. Every run that types starts on the user's
word, hands off, at most 5 minutes without a word, and ends with release-all. Nothing is
installed or run on the second PC. Numbers under "Step M4a" here and in PLAN-second-pc.md's Findings; a row missed:
stop with the numbers. End with the handoff skill.
```
```text
Motor, step M4b (phase 2: the Motor with no game window on this PC; Opus, high). Needs M4a closed - else stop (stop
rule 9). Read PLAN-motor.md - the status block, "Decisions in force", "The key path", "Phase 2 as it turned out",
E2, E4, step M4b's row, "Step M3" (what motor-check is and how it was graded), the stop rules - the docstrings of
neuro/motor/motor.py, neuro/runtime/motor_check.py, neuro/card/live.py, source.py, keys.py and perceiver.py,
neuro/forward.py (run_remote), tools/brain/m4_lag.py (how a take-off was judged on a card recording). Worktree
.claude/worktrees/utility-build (python: the main folder's .venv). Tests first. Build `motor-check --card`: M3's
script on the card's loop with its play window; the guard handed to the Motor; the card's lateness (the frames'
times, the expectations' end, the tick's own time counted from the arrival); the part `late`. With L = 0 and a
window the Motor must be today's to the digit: prove it before anything else is changed. Nothing in forward.py, the
firmware or the card perception (a change it would need: stop rule 9). Other plans' executors (PLAN-damage,
PLAN-utility) have this worktree as their home: before the first edit check `git status` and their status blocks'
"Running" lines - if one is running here, stop and ask for an own worktree; commit only your own files, never
`git add -A`; no speed number while another session computes on the GPU. Then the live rows with the user at THIS
PC's keys ("Decisions in force": the user watches by the card's window and stops with F8 here; before the first run
give ONE list of everything that needs hands on the second PC or on a cable - the game in front, Neuralz on Henesys
Hunting Ground II's bottom floor at x -9..1076 with the floor cleared (M4a: a knock-back by an Orange Mushroom
spoiled a hold), stars and MP potions stocked, which end of the serial cable and of the HDMI cable is pulled and
when (both are reachable from the user's seat: the user, 2026-12-20)), neuro forward closed, one run at a
time on the user's word, hands off this PC's keyboard and the Claude window while a run plays, the HDMI row last.
From "Step M4a": the day's Notepad delay was p50 70.9 ms (the fast state) and the card's rate 59.97-60.01; no key
was lost; a key seen lost in any run: stop and remind the user of the Device Manager setting ("Decisions in force").
Runs are read by the run-analyst agent. Numbers under "Step M4b"; a row missed: stop with the numbers, no
workaround. End with the handoff skill.
```
```text
Motor, step M5 (phase 2: the gestures on the second PC; Opus, medium). Needs M4b closed - else stop. Read
PLAN-motor.md - the status block, "Decisions in force", "Phase 2 as it turned out", step M5's row, "Step M3" (the
rows, the grader, what its two runs found), "Step M4b", stop rules 4-6 and 8-12 - tools/brain/m3_grade.py,
profiles/Neuralz.toml, neuro/runtime/motor_card.py's docstring, tools/brain/m5_lag_check.py (how a card run's
take-off lag was read on the part `late`'s own clock, and which presses count as made standing). Worktree
.claude/worktrees/utility-build (python: the main folder's .venv; other plans' executors share it: check `git status`
first, commit only your own files). Tests first: m3_grade.py reads a card run (the frames' times less the run's L,
the rows as M5 states them and as "Decisions in force" changed them - the held key's 4 or 5 steps, the take-off
median's bound), each changed row failing on its own fault; M4b's runs `runs\motor\m4b-live\...123038` and `123204`
(the main folder) are real card runs to try it on. The user sits at THIS PC's keys ("Decisions in force"): before
the run ONE list of what the second PC needs - Neuralz on the bottom floor of Henesys Hunting Ground II at x
-9..1076, the floor cleared right before (M4b: mobs near x 0-100 knocked us back twice, once onto the platform
above), stars and MP potions stocked, the profile's levels and potion keys as on the day, neuro forward closed,
hands off the keyboard and the Claude window while it runs. Run `motor-check OUT --card --character Neuralz
--arduino COM8` (the part `late` at its 12 jumps) with the user watching its window; F8 here stops it; a void run (no
stars, a Lie Detector, a hit or knock-back that ends or spoils a part) is said and run again, a missed row is not. A
key seen lost: stop and remind the user of the Device Manager setting ("Decisions in force"). Read the run with the run-analyst agent. Every gate number from the facts of the profile
in use and the run's own L, none from this prompt. Numbers under "Step M5"; a row missed: stop with the numbers.
End with the handoff skill.
```

## Commands (from the repo root, `.venv\Scripts\python`; no game, no GPU, nothing pressed)
```powershell
tools\brain\keys_anatomy.py CAP [CAP ...] [--roles assassin|spearman] [--out FILE.json]   # measurement 1
tools\brain\jumpshot.py "20261126_200826_2#0"                                              # measurement 2
tools\brain\keydriver_timing.py [--load] [--res-1ms]                                       # measurement 3
tools\brain\proto_motor_clock.py [--where thread|process] [--load]                         # measurement 4
tools\brain\amend_hands.py ; amend_move_q1.py ; amend_move_q2.py ; amend_rate.py grids|retime|rhythm|bot|moments   # 6-9 (2026-12-10)
```
Measurement 5's tools (`tools\hw\`, the Arduino branches: `p2_link.py`, `keys_check.py`, `forward_bench.py`) type
through the board into whatever window is in front: stop rule 6, never while the user plays.
