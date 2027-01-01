# Challenge Server bans

A running record of every ban (or disconnect-suspected-as-ban) on the private
MapleStory challenge server. One entry per incident, in chronological order.
Private server, not retail GMS / Classic World. Kept to feed the research
paper's detection section and so no detail of how the server catches the bot
is lost between sessions.

What goes in: the message word-for-word, the timestamp, the account's state at
disconnect, what the bot and the user were doing in the hours before,
hardware state, every candidate cause with the evidence that supports or
weakens it, what we changed afterwards, and every open question the entry did
not answer. The file is appended to, never rewritten.

---

## Entry #1 - Neuralz, 2026-12-20 / 2026-12-21

### The ban message

> This account has been blocked for being involved in botting activities.
> You can log in after 12/21/2026 03:21 UTC.
> The game will now close.

- Unblock time: 03:21 UTC 12-21 = 05:21 local (Israel winter UTC+2).
- Duration: not printed. Retail Nexon usually spells out "3 days / 7 days /
  permanent"; the challenge server strips or rewrites that field.
- Screenshot: `C:\Users\Yoav\Downloads\ban.png` (written 2026-12-21 09:40:49).
- The text is not found on any public page (web search 12-21). Either the
  challenge server wrote its own wording, or it uses a MapleStory-standard
  message with the duration field removed.

### When

- Noticed: morning of 12-21 local, between 08:33 and 09:00 (the user woke).
- Fired: unknown. The dialog closes the client ("The game will now close"),
  so by the time the user looked the client was down. From our files we can
  only bound it: after 23:22 local on 12-20 (last PC2 activity of the night)
  and at or before 05:21 local on 12-21 if the unblock equals fire-plus-a-
  fixed-duration (not confirmed for this server).
- Last PC2-side activity before the ban: 2026-12-20 23:22:05 local ("stopped
  by the dashboard's Exit", PLAN-card-hunt step 1).
- First PC1 write targeting PC2 afterwards: 2026-12-21 08:33:18.
- Hands-off window on PC2: 23:22 local 12-20 to 08:33 local 12-21 - no
  `motor-check`, no `serve --card --arduino`, no `record --card`, no
  `neuro forward`. No key reached PC2 in that window.

### Who, where, state

- Character: Neuralz, on PC2.
- At disconnect: logged in, AFK on a rope or floor in Henesys Hunting Ground
  II (map 10001011), per the user. Approximately 8 hours logged in with no
  input.
- Prior GM visit: a GM silently checked Neuralz the week before and said
  nothing, did nothing.
- No whispers to Neuralz on 12-20, no arguments, no reports the user knows
  of.
- Scope: only Neuralz is banned; no other accounts on PC2 or on the same
  internet connection are affected per the user.
- The user is confident it is not a ban wave - one-time incident.
- Earlier-in-the-week disconnect on PC2, dismissed at the time as a
  connection loss but reconsidered after this ban: not in any `neuro` log
  (no recording was running at that moment). Day and map unknown to the
  file right now.

### What the bot and the user were doing on 12-20 on PC2

Bot-driven play on PC2 (keys through the Arduino board):

| Drill | Start-End local | Duration | Runs                      | Bot key events | Folder                                                                 |
|-------|-----------------|----------|---------------------------|----------------|------------------------------------------------------------------------|
| M4a   | 00:50 - 01:30   | ~40 min  | Hardware tools (not runs) | a few hundred (not logged) | `tools/hw/lost_key.py`, `tools/hw/p7_keys.py` - no `runs/motor/` folder |
| M4b   | 12:00 - 12:34   | ~35 min  | 19 runs                   | 489            | `.claude/worktrees/utility-build/runs/motor/m4b-live/`                  |
| M5    | 15:44 - 15:46   | 107 s    | 1 run                     | 148            | `.claude/worktrees/utility-build/runs/motor/m5-live/`                   |

Every drill begins with `late_jumps`: 12 standing jumps in a row with a
**hardcoded 0.5 s settle** between each (`neuro/runtime/motor_check.py`
`_late`, `neuro/card/hunt.py` `_run`). The press times are humanized; the
settle is not.

User-driven play on PC2 for the day (through the capture card):

- 10:34 - 10:40 (6 min): dashboard captures C and D.
- 14:25 - 14:37 (12 min): dashboard step 6a captures.
- 18:23 and 19:35: five probe clips, under 2 s each.
- 18:57 - 20:16 (~80 min): card-hunt observation hooks, user watching. No
  keys sent to PC2.
- 23:08:56 - 23:22:05 (13 min): PLAN-card-hunt step 1, 11 runs, 391
  user-pressed keystrokes through `neuro forward` + the board, observation
  only on the bot side.

Totals for Neuralz on PC2 for the week 2026-12-15 - 2026-12-21:

- Bot keys through the board: ~637 counted (M4b 489 + M5 148), plus an
  unmeasured sub-500 from M4a, across 17 wall-clock minutes of key-sending.
- User keys through the board (`neuro forward`): 447 counted (391 on 12-20
  night + 56 on 12-21 morning after the ban).
- Direct-keyboard play by the user on PC2 (not routed through PC1): not
  countable from our files; roughly 30 - 40 min of capture-card recordings
  earlier in the week.
- AFK logged in overnight 12-20 to 12-21: ~8 hours.

### Hardware state on PC2

- Arduino Pro Micro answering as a Logitech receiver (VID 046D, PID C52B).
  Firmware and descriptors: `docs/arduino.md` ("The USB identity").
- Per the user: never plugged into PC2 with its stock Arduino identity
  (VID 2341, "Arduino Leonardo"), never reset with a double tap on PC2.
  Left plugged into PC2 overnight.
- Windows' own device-install record on PC2: not yet pulled. A prompt for a
  Claude Code session on PC2 was drafted in-session to read
  `HKLM\SYSTEM\CurrentControlSet\Enum\USB\VID_2341*` and `VID_046D*`,
  `C:\Windows\INF\setupapi.dev.log`, and the Event Viewer device-install
  channels.

### Timeline, final hours (local time, UTC+2)

```
12-20 20:16         Observation hooks end on PC1 (no keys to PC2).
12-20 23:08:56      `serve --card --arduino` opens g1 for PLAN-card-hunt step 1.
12-20 23:09 - 23:22 11 runs of card_N on PC2; user moves HHG II <-> HHG I.
12-20 23:22:05      Last PC2 keystroke of the night ("stopped by the dashboard's Exit").
12-20 23:22:19      g1.json summary written on PC1. Last file touching PC2 until morning.
12-20 23:53 - 23:59 D-6 hunt on PC1 only (JenkinsJob2 at Perion Street Corner, SendInput).
12-21 00:00 - 05:00 PC1 edits / tests on card-hunt-build; no PC2 bytes.
12-21 05:21         Unblock time printed on the ban screen (= 03:21 UTC).
12-21 08:33:18      First PC1 write of the morning (`board.jsonl` opens).
12-21 08:35:23      `serve --card --arduino` observes. Game window at (190, 213),
                    DIFFERENT from (550, 35) all evening on 12-20 - the client was
                    closed and reopened sometime overnight.
12-21 08:36:41      "the game window is not seen" at t=77 s.
12-21 08:37:30      Same at t=126 s.
12-21 09:00:38      Observe run ends; user gives up.
12-21 09:03 - 09:48 Step-2 wiring tests on PC1 against the dead client.
12-21 09:40:49      Ban screenshot file saved.
```

### Ranked causes

1. **AFK overnight at a known farming spot, flagged by a GM or player
   report.** Most likely. HHG II is a classic bot spot; 8 hours on a rope
   at any spot is itself a bot shape. A GM had already checked the
   character once. The wording "involved in botting activities" fits a GM
   verdict, not an auto-detect kick. Private-server message rewrite
   explains the missing duration field. The user's earlier-in-the-week
   disconnect that we have no log of matches a prior silent GM touch.

2. **The 12-standing-jumps drill signature, cached and reviewed.**
   Plausible. 17 minutes of bot play is small, but every drill opens with
   a dead-regular 12-count on a fixed 0.5 s settle - a textbook
   inter-arrival autocorrelation hit (general MMORPG literature;
   US20130123008). The drills ran at 01:25, 12:00-12:34 and 15:44 on
   12-20; the ban is hours after M5, consistent with a deferred review
   rather than a live trigger.

3. **Lie Detector escalation.** Low. Per the user, an unanswered LD sends
   the character to a black room for 5 min (escalating), not an instant
   ban. Our recorder reports zero pauses in every PC2 capture this week.
   A chain big enough to end in a ban would have left many disconnects.

4. **Setup latency / packet timing seen server-side.** Low. +90 ms card
   path is inside player jitter; the board's 8 ms grid is below jitter.
   The rhythm case is the drill signature above, not the latency.

5. **The board detected as not-a-receiver via USB on PC2.** Very low. The
   firmware mimics a Logitech receiver; the user says no stock-Arduino
   enumeration on PC2; v83 clients are not known to enumerate USB and
   compare descriptors. Possible, no supporting evidence. A PC2 Claude
   session will pull Windows' USB record to settle it.

### What would decide each cause

| Cause | What would decide it                                                                 |
|-------|--------------------------------------------------------------------------------------|
| 1     | The client's chat buffer and system messages on PC2 for the hour before DC; the challenge server runner's audit log and ban reason. |
| 2     | A rerun of the same drill pattern on a fresh disposable account; a similar ban at a similar interval confirms auto-detection. |
| 3     | The server runner's LD history on Neuralz.                                           |
| 4     | Folds into 2 (same source).                                                          |
| 5     | PC2's `HKLM\SYSTEM\CurrentControlSet\Enum\USB\VID_*`, `setupapi.dev.log`, Event Viewer device channels. |

### Changes advised before any account plays through the card again

- Never leave a bot account logged in AFK. Log out at session end; add a
  watchdog that logs out after N seconds without a keypress. HHG II in
  particular is off the list for an overnight character.
- Kill the 12-jumps opener. `MotorCheck.late_jumps` with `settle_s=0.5` is
  a fingerprint. Either drop the warmup or scatter 0-3 jumps through the
  humanizer.
- Randomize every inter-gesture gap through the humanizer. No fixed 0.5 s
  constants on the key path.
- Separate drill accounts from hunt accounts. A drill character is
  disposable and never hunts.
- A card-side Lie Detector watch on PC2 (our siren does not cross).
- Confirm the board's USB history on PC2 (PC2 Claude session prompt
  drafted in-session on 12-21).
- Record the client's chat buffer and system messages on PC2 into each
  hunt run. Cheap OCR over the chat rect catches the pre-DC line.

### Changes actually made so far

- (None as of this entry.)

### References

- Ban screenshot: `C:\Users\Yoav\Downloads\ban.png`.
- Timeline agent's report on PC1 for 2026-12-15 - 2026-12-21 (summarised in
  this entry). The session transcript on PC1.
- PC2-side files:
  - `.claude/worktrees/utility-build/runs/motor/m4b-live/`
  - `.claude/worktrees/utility-build/runs/motor/m5-live/`
  - `runs/_from_deleted_worktrees/card-hunt-build/card_hunt/g1/`
- Earlier recordings this week:
  - `F:\dev\maple-corpus\work\card-perception\step1\`
  - `F:\dev\maple-corpus\card\`
- Fingerprint code:
  - `neuro/runtime/motor_check.py` (`_late`, `settle_s=0.5`)
  - `neuro/card/hunt.py` (`_run`, same opener)
- Hardware: `docs/arduino.md`.
- Lie Detector mechanics: `docs/meowdb.md`, `docs/game_rules.md`.
- Ban-wording web search (12-21): nothing matched the exact text; retail
  Nexon's wording usually prints a duration. NamuWiki confirms the LD-fail
  penalty is a "truth room" / black room.

### Open questions for the user

- Which day was the "earlier this week" disconnect on, and which map was
  Neuralz on at the time?
- Was the client already up with the ban dialog in the morning, or did
  you open it yourself? (Window position moved 550,35 -> 190,213.)
- Can the challenge server's runner share the ban's internal reason, the
  exact fire time and the account's LD / flag history?

### Outcome

- Neuralz unusable for the duration of the ban at least.
- PLAN-card-hunt blocked until the user either unbans Neuralz and wants to
  risk resuming on it, or sets up a fresh character on PC2.
- Changes above pending the user's OK before step 2 runs.
