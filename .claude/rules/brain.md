---
paths:
  - "neuro/brain/**"
  - "neuro/motor/**"
  - "neuro/runtime/hunt_utility.py"
  - "neuro/runtime/door.py"
  - "neuro/keyboard.py"
  - "neuro/humanize.py"
---
# Brain, combat and input: standing rules

The logic itself is documented in the code and must stay true there: `brain/utility/__init__.py` holds ONE TICK end to end,
`brain/utility/combat.py` the shots, and every other part's header states its own step. Update them in the same change as
the code; a header describes the logic as a whole, not a history of patches.

- **No fixed timings.** Every press length, pause and wait goes through `Humanizer.vary` (humanize.py, config
  `Humanize`) or is drawn from the user's own recorded gestures (`motor/library.py`). Tests must allow for the jitter.
- **One press = one cast**, or two when the key is planted (the Motor's held shot). The next press is decided at the
  swing's end. What the game does with keys (measured live): a key-down starts a swing only if none is going on;
  key-downs during a swing are ignored, not queued; a direction key released during a swing is dropped.
- **Only input a real hand could make** (the user, 2026-11-05: input tampering is one way bots are caught).
  Change WHAT keys are pressed rather than how the driver emits them.
- **Our facing is a belief**, built from the walk keys we sent; nothing on screen tells it. The game drops
  direction keys during a swing and in knockback, so the belief can be wrong: when combat looks wrong, check
  facing first (a mob "in front" that never reacts = we face the other way).
- **No left-right-left-right** (the user, 2026-12-13): one turn, then a cast, before another turn at the same mob - the
  turn mark clears at the first cast after the turn, hit or miss, whatever that cast reached; "just turn again with no
  cast" is not built (`brain/utility/combat.py`, THE TURN MARK).
- **Rests** (`brain/utility/rest.py`): 5-9 % of a hunt, 8-90 s each, on a rope or a floor where no mob reaches us,
  begun in a lull; a hit ends one; never hang with the head above the platform at a ladder's top. Nothing to shoot
  is a wait, not a rest: short walks and stands (`idle.py`).
- **A change is a score term, a table rule, a state or a parameter with its data source** - never a special
  case in `step`, never a new rule layer ("track must be proven" was rejected).
- Attack every mob; no kill-steal avoidance. A kill is ours by the last hit only.
- Other players' drops are invisible in Classic World (outside a party): every drop on screen is ours.
- Our fitted movement values stand over v83's constants (Classic World raised jump and move speed); the swing
  length stays `(10 + attackSpeed) / 16` until the tracker work recalculates it (the user, 2026-11-21).
- The user's own play on Line 1 is the reference for timing and routes: HISTORY.md, "FARMING EXAMPLE".
