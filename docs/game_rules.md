# Game rules: our footage, then meowdb, then v83 code

Written 2026-11-21 (branch `rules`) from v83 code; meowdb's Classic World guides put over it 2026-11-25. The
rulebook for the tracker redesign (how a mob can move, be thrown, die and respawn between two frames) and for the
simulator's engine (how the world advances from our input). Every rule is taken from a source below; where no
source has a rule it says **NOT FOUND** and the question is in table 3. Nothing is guessed. No code was changed for
it, except one line of `tools/cwdata/export.ps1` (below).

**Which source wins (the user, 2026-11-24 and 2026-11-25):** (1) **what we measured on our own footage**, then (2)
**MW**, meowdb's guides to Classic World itself, then (3) v83 code: RU over HC for our character, CO for the server.
Where a higher one replaces a lower one, the lower one's rule stays written below it, marked "(v83, replaced)", as
its source.

## Sources

| Short | What | Where | Commit |
|---|---|---|---|
| **HC** | HeavenClient, a fan re-implementation of the v83 client (C++). Movement of our character and of mobs, camera, drops in flight, damage numbers | `C:\Users\Yoav\dev\v83-ref\HeavenClient` (github.com/gmh5225/MapleStory-HeavenClient) | `0daa69d718c7e68623ca130d7e65070af8e82848` |
| **CO** | Cosmic, a GMS v83 server emulator (Java). Respawn, controller and aggro, damage checks, EXP, drops, potions | `C:\Users\Yoav\dev\v83-ref\Cosmic` (github.com/P0nk/Cosmic), paths below are under `src/main/java/` | `fec53bc7714dc0f1ae3f50b2986cdf2727e0912a` |
| **RU** | github.com/neeerp/RustMS/issues/295: v83 player physics read out of the original client's movement code (`CVecCtrl`, a MapleLegends client). Read through a fetch that returned a structured account, not the verbatim text | the issue page | - |
| **CW** | Our Classic World client files: `C:\Users\Yoav\dev\cw-data\export\` (XML) and `assets/mcw/` | - | export re-run 2026-11-21 |
| **MW** | meowdb.com's MapleStory Classic guides (one author, a fan database; the user: "a very reputable source"). What each page says, its method and date, and each claim against our measurements: **`docs/meowdb.md`** | https://meowdb.com/msclassic/guides | read 2026-11-25; eight pages re-read 2026-12-13 |

Both clones are reading material (AGPL-3.0): nothing was built or run from them. Rules are in my own words.

**How much each source can be trusted.** RU is the original client's code, so for our character's movement it
wins over HC. HC is a re-implementation: its structure is right, several of its numbers are its author's
approximations (it says so itself in places, e.g. `CharStats.cpp:215` "need to find the actual formula"). CO is a
server emulator descended from HeavenMS: packet handling is v83, but some policies are its authors' own design
(the respawn rate by player count, the aggro bookkeeping) and its timers are config values. Each such place is
marked **(source's own design)** and listed in table 3. **MW** is about Classic World itself, which v83 code is
not; where it can be checked it matches the client files to the pixel (the spear's reach, F3) and our measured
swing (F1). Its spawn page names no source, and its respawn round is off our footage (E2). It is one author's.

**The export was extended (a small job):** `tools/cwdata/export.ps1` now also writes `Skill\130.img.xml` (Spearman)
and `String\Skill.img.xml` (skill names). Re-run clean ("failed: 0", 57 s). `assets build` was not re-run.

## Decided by the user (2026-11-21)

- **Our character's speeds: our values are the rule** (question 1). The user: Classic World raised the base jump
  and move speed, so where our fitted numbers differ from v83's (`Nav.jump_vx` 155 px/s against the source's cap
  at 125, `Nav.jump_reach`, the rope-leap numbers of `config.py:98-115`) ours stand. The v83 formulas of
  section A stay as the shape of the rule; its constants are not to be copied over ours.
- **The swing length: ours for now**, `(10 + attackSpeed) / 16` (question 10) - to be recalculated from the
  tracker once it exists.
- **Server data is parked:** nothing further on Cosmic's side (respawn numbers, aggro, drop lifetime, EXP
  tables: sections D2, E, G, H and their questions) until a job needs it. The questions stay listed, unanswered.
- **2026-11-25: meowdb over v83 code where it has a rule; what we measured still over both.** Put in: A1 (walking
  150 px/s), A3, A7, B1, E1-E2 (capacity, `mobRate`; the round stays our measured ~7.1 s, and since 2026-12-23
  the footage also replaces its 5 s cooldown, its one mob a point and its 100 px block by any mob: E1), F1
  (the swing length = ours; the 60 / 40 split), F3, F4 (the damage formula), F6 (Rush), G (Classic World's EXP
  table), K and the tables.

## Units and conversions

- Map pixels = screen pixels (sprites are 1:1). x grows right, **y grows down**. A mob's or character's position is
  its feet.
- **HC's update step ("tick") is 8 ms** (`Constants.h:29` `TIMESTEP = 8`; the loop in `MapleStory.cpp:92-109` runs
  one update per 8 ms of real time and draws in between, interpolated). So: speed in px/tick x 125 = px/s; force or
  acceleration in px/tick^2 x 15,625 = px/s^2; N ticks x 0.008 = seconds.
- `Physics.img` (CW, `Map\Physics.img.xml`) stores forces x 100: RU says the client divides forces by the shoe's
  mass 100. So `walkForce 140000` = 1400 px/s^2. Speeds (`walkSpeed`, `jumpSpeed`, `fallSpeed`) are px/s as stored.
- Terms. **Foothold**: one straight piece of ground (x1,y1)-(x2,y2) with a link to the piece before and after it
  (`prev` / `next`); a platform is a chain of footholds. **Stance**: the animation state of a character or mob
  (stand, move, hit ...). **Controller**: the one player whose client simulates a given mob and reports its
  movement to the server; every other client replays what it is told.
- "Ours" at the end of an entry = what our code does today for the same thing, with one word: **same** (as the
  source named), **differs**, **missing**.

---

## A. Our character's movement

### A1. Walking: force, drag, top speed, the speed stat
- **The rule (MW, Classic World; measured by its author frame by frame on video):** top speed = 125 x (Speed +
  20) / 100 px/s - Classic World adds 20 to the Speed stat inside - so **150 px/s at Speed 100**, 1.25 px/s a
  point, **200 px/s at the cap 140**. Speed 100 here walks like v83's 120. RU's force and drag below keep their
  shape; only the top speed moves. Agrees with our fitted jump (A3).
- **RU's push and drag hold on Classic World** (the body model's `Body.walk_force` 1400 and `Body.walk_drag` 800 px/s^2: gap to the tracker
  while walking p50 0.4-0.9 px on six captures and two characters, PLAN-movement G), in a swing the drag alone. **A walk key from rest pushes
  from the moment a jump key would have taken off** (0 ms after it, -12..+16) and for as long as it was held (132 taps on nine captures;
  `...\movement-plan\review\physics-check\taps.txt`).
- **RU (original client) (v83, replaced for the top speed):** holding left or right pushes with `walkForce` 1400 px/s^2 until the top speed
  `walkSpeed` 125 px/s x the speed stat; with no key held the character slows by `walkDrag` 800 px/s^2. The speed
  stat is clamped to 80-140 % (so top speed 100-175 px/s). Reaching 125 px/s takes 0.089 s; stopping from it takes
  0.156 s and 9.8 px. The position advances by the average of the old and new speed in a step.
  Source: RU "What v83 does" (walking `FUN_007f21d2`, shoe `FUN_007a4dec`). Fields: Physics.img `walkForce`,
  `walkSpeed`, `walkDrag`.
- **HC:** force per tick = `0.05 + 0.11 x speed/100` px/tick^2 (0.16 at 100 % = 2,500 px/s^2), against a friction
  of 0.2 x speed per tick on flat ground; the two balance at 5 x force = 0.8 px/tick = **100 px/s** at 100 %. No
  clamp on the stat. With no key the speed shrinks x0.8 per tick and is set to 0 below 0.1 px/tick (12.5 px/s):
  a stop from full speed takes ~0.08 s and ~3 px.
  Source: HC `Character/Player.cpp:465-468` (`get_walkforce`), `Character/PlayerStates.cpp:163-189`,
  `Gameplay/Physics/Physics.cpp:22-28, 66-103`.
- The two disagree (125 vs 100 px/s, constant drag vs proportional friction). RU is the original client and its
  constants are exactly our Physics.img's, so RU is the rule.
- Ours: `tests/old_sim.py:12` (1400 / 125 / 800), `brain/moves.py:14-15` (WALK 125, DRAG 800), `config.py:102`
  `Nav.walk_speed 125` - same as RU, **differs** from MW's 150 (125 is Physics.img's, not a measurement of ours;
  our own walk speed from the bank's feet tracks would settle it). The speed stat is **missing**.

### A2. Slopes
- **The body model walks at the walk speed ALONG the foothold** (its sideways part x 1 / sqrt(1 + slope^2)), and across a floor's end onto
  another floor within `Body.same_px` 4 px of its height (PLAN-movement G; no case of a taller step walked up).
- **RU:** walking works on the speed along the foothold; the push is scaled by 1 +/- slant^2 (more downhill, less
  uphill). A foothold steeper than `walkSlant` 0.9 cannot be stood on: the character slides (`slipForce` 600
  px/s^2, `slipSpeed` 120 px/s are the Physics.img fields for it; RU names the 0.9 threshold but not how the slide
  uses those two fields -> the slide's formula is **NOT FOUND**).
- **HC:** friction per tick = `(0.5 + 0.1 x (1 - slope x v/3)) x v/3`, slope = dy/dx of the foothold clamped to
  +/-0.5: slower uphill, faster downhill. Source: `Physics.cpp:82-90`. No sliding.
- Fields: map.json `footholds` (x1,y1,x2,y2); Physics.img `slipForce`, `slipSpeed`.
- Ours: `tests/old_sim.py:79-80` same force and cap on any slope - **differs** (no slope term).
- **A ramp whose low end stands above the floor is not walked onto (footage + the user, 2026-12-23):** on Transfer
  Area the metal ramps' low ends stand 12-13 px over the floors, which run on 31 px under them; the user walked
  past a low end with no jump 11 times and stayed on the floor every time, and all 35 ways up were jumps
  (`20261222_173034_card#0`; `tools/nav/mv_q7_sheet.py`). The user tried it in the game: "walking indeed stays
  on the platform and goes past this ramp type".

### A3. The jump: force, the jump stat
- **MW (Classic World):** jumping "works the old way": take-off 555 px/s at Jump 100, 77 px high, 0.555 s in the
  air; +5.55 px/s a Jump point; **the cap is 120** (RU's 123): 666 px/s, 110.9 px, 0.666 s. So RU below stands,
  with the cap 120 and MW's walking speed: RU's sideways cap (the walking speed) is then **150 px/s** - our fitted
  `Nav.jump_vx` 155 (question 1) is what MW's walking gives, not a quirk.
- **A throw's key behind a jump's key does not keep him on the floor, however soon it comes - measured** (PLAN-simulator step 7e; the four long card hunts of 2026-12-26 and 27, every jump of the bot's judged by
  `card/lateness.py`): of 576 jump keys with the attack key 5 to 15 ms after them none showed no take-off, of all 4,152 none. The game takes the keys in their order. Under 5 ms: one case. The simulator:
  `neuro/sim/world.py` `_leaving` (until then 44 of its 336 such jumps stayed down: its jump takes effect at the 30 ms step (K), its throw did not wait for it).
- **RU:** take-off speed = `jumpSpeed` 555 px/s x the jump stat, clamped to 80-123 %. At 100 %: peak 77 px after
  0.2775 s, back at the take-off height after 0.555 s. **Holding a direction when jumping adds 80 % of the top
  walking speed to the horizontal speed, capped at the top walking speed** (so a jump is never faster sideways
  than walking). Source: RU jump `FUN_007f1bb0`. Fields: Physics.img `jumpSpeed`, `gravityAcc`.
- **HC:** take-off = `1.0 + 3.5 x jump/100` px/tick = 4.5 px/tick = 562.5 px/s at 100 %; no sideways kick; a jump
  is only possible standing or walking, not mid-attack. Source: `Player.cpp:470-473`, `PlayerStates.cpp:93-104,
  142-152`.
- Ours: `tests/old_sim.py:13, 65-66` take-off 555 - **same** as RU. Sideways: `sim.py:18-19` multiplies the speed by
  155/125 at take-off (`config.py:105` `Nav.jump_vx 155`, calibrated on footage) - **differs** from RU's cap at the
  walking speed (question 1). The jump stat is **missing**.
- **The body model's (PLAN-movement MV-2, config `Body`; the character's own speeds are the registry's):** the kick is `Body.kick` 0.8 x the walk
  speed (RU's rule; the user's 1,551 moves on five captures); the side that counts is the one down `Body.kick_s` 0.0225 s after the jump key
  (measured: PLAN-damage D-6, 495 standing jumps, leave-one-capture-out 0.0225-0.025). **A jump key in a swing is lost, though it stays down -
  but for the swing's last `Body.swing_late_s` 0.020 s**: there the game took it 12 times of 14, earlier 0 of 13 (N5; `tools/nav/mv_g2_free.py`).

### A4. In the air: control, gravity, the fall-speed cap
- **Measured (PLAN-movement G, six captures):** no air control (1 px/s, n 24), the fall's cap `Body.fall_cap` 670 px/s as RU's.
- **With no sideways speed a walk key moves us 9 px/s its way - measured** (PLAN-simulator, the repair 7b; `tools/sim/s7b_moves.py drift`; eleven recordings): in drops with the key down all the way
  9.1 px/s (n 41; p2 to p98 8.1 to 10.9), with none 0.0 (n 23): RU's 8.9, below. The simulator's body does it (`neuro/sim/world.py` `Ours`); `nav/body.py`, the bot's own model, does not.
- **RU:** gravity `gravityAcc` 2000 px/s^2 down, up to `fallSpeed` 670 px/s (reached 0.335 s after the peak, 112
  px below it). A held direction accelerates at 2 x `floatDrag2` = 200 px/s^2 toward
  (`walkSpeed` / `walkForce`) x `floatDrag2` = 8.9 px/s - so from a standing jump a direction key moves us
  almost not at all. Whether a sideways speed already above 8.9 px/s in the held direction is kept or braked is
  **NOT FOUND** in the account I read (question 2). With no key the sideways speed drags at `floatDrag1` x
  `floatCoefficient` = 10 px/s^2, or at `floatDrag2` = 100 px/s^2 once falling at the cap.
  Source: RU falling `FUN_007f2a1c`. Fields: Physics.img `gravityAcc`, `fallSpeed`, `floatDrag1`, `floatDrag2`,
  `floatCoefficient`.
- **HC:** gravity 0.14 px/tick^2 = 2,187.5 px/s^2, **no fall-speed cap**, no sideways drag in the air; holding
  the direction against the motion brakes by 0.025 px/tick^2 = 391 px/s^2, holding along it does nothing.
  Source: `Physics.cpp:22, 93-96`, `PlayerStates.cpp:211-227`.
- Ours: `tests/old_sim.py:13, 122` gravity 2000, cap 670 - **same** as RU. Air control and air drag: **missing** (the
  sideways speed is frozen at take-off, `sim.py:123`).
- **Measured on Classic World (2026-12-12, PLAN-utility step 2a; `tools/brain/backshot_today.py` ->
  `work\utility-plan\step2a\today*.json`; JenkinsJob2, Perion Street Corner, five stays, 128 casts): the hop keeps the
  walk direction of the take-off - the other direction key pressed in the air turns the facing (the star flies that
  way) and leaves the flight going on: 109 backward flights, a median 80 px back (p10 59; 25-131) against a forward
  hop of 73-86 px. **The key that turns us must come one game frame (1/60 s) or more after the jump key-down**,
  or the take-off can see both direction keys and the hop goes nowhere (or forward). The turning key (A) against the
  jump key-down, with the away key (B) down at the jump key-down:
  | A down | Flew back | In place | Forward |
  |---|---|---|---|
  | before the jump key | 2 | 5 | 0 |
  | 0 to +16 ms | 10 | 2 | 1 |
  | +16 to +30 ms | 6 | 0 | 0 |
  | over +30 ms | 91 | 0 | 1 (its take-off frame logged before its key) |
  On BK (`20261211_231719_1#0`) the same: A before the jump key 1 back, 2 in place. Used by: config `Motor.back_after_s`
  (the backward jump-shot's cut and draws, `tools/brain/style_fit.py`, `neuro/motor/library.py`).

### A5. Landing, stopping, turning
- **A landing keeps `Body.land_keep` 0.44 of the sideways speed on level ground - measured** (p10 / p50 / p90 0.38 / 0.44 / 0.53, n 156, Ant
  Tunnel IV; PLAN-movement, K4's G). On a slope it is simply uncertain: 0.57 downhill, 0 to 0.40 uphill, spreads of 0 to 0.95 (n 51).
- **A jump key held through a landing jumps again only when it has been down `Body.rejump_s` 0.4 s or more:** down 0.5 s or more 8 of 8,
  under 0.2 s 1 of 19 (REF, K1, K2; `tools/nav/mv_g2_rejump.py`; long holds again on K3 and K4, 10 of 10).
- **HC:** we land when the fall crosses the foothold under us (`FootholdTree.cpp:121-138`); on landing the state
  becomes stand, or lying down if down is held with no direction (`PlayerStates.cpp:229-237`). Facing follows the
  direction key at once, **except during an attack: direction and stance are frozen until the attack animation
  ends** (`Player.cpp:206-223`), and the walk key adds no force meanwhile (`PlayerStates.cpp:168-169`).
- **A turn takes effect at the game's 30 ms step - measured** (PLAN-simulator, step 7: `docs/plans/simulator/step-7-wasted-throws.md`; found on the bot's two hunts on The Murky Swamp II, checked on
  three other hunts and 14 recordings of the user, the side read off the pictures): **at each step he faces the side of the walk key that is down ALONE, unless a swing runs; else he keeps his side.** A
  throw goes to the side he faces when its key goes down. So a new walk key alone in force for e ms before the throw turns it in e of 30 cases under 30 ms (foretold 29.8 of the casts under 30 ms, seen 35)
  and always from 30 ms on (292 of 293); pressed after the throw's key 0 of 29; both down in the air, 8 to 60 ms, 0 of 17; the old key let go while the new one is held counts from the release (211 of 223
  in the air, 16 of 18 on the ground); pressed inside a swing it counts from the swing's end (19 of 21). A4's backward throws agree: the user lets the old key go 7 to 68 ms before the throw.
  The simulator: `neuro/sim/world.py` `_face`; what the bot believes of itself: `neuro/facing.py`.
- **Both walk keys down, longer and on the ground too: the same rule - measured** (2026-12-28; 20 recordings, 9 of them the bot's hunts; the side read off every picture by a reader right on 2,543 of 2,574
  pictures it had not learned from; `work\movement-plan\facing\`): **he keeps the side he had for as long as both are down** - 150 stretches of 53 to 420 ms, on the ground 71 (median 113 ms), in the air 79:
  486 of 496 pictures, every stretch but one wholly, but for single pictures at its ends; that one had been alone with the old key for 20 ms only and never turned to it. Held 1.0 s on the ground, 5 of 5
  (`both_1s_ground.png`; he stands still: PLAN-motor P7). **He turns when the first key is let go**, as soon as a key pressed alone would turn him: 118 of 118 readable, the median within 2 ms of that, 8 of 10 within 18.
  **A key tapped while the other is held turns nobody:** 20 of 20 taps of 8 to 121 ms, 449 of 449 pictures, and the walk goes on at its speed. By "the last arrow pressed" the side is wrong afterwards in 16 of those 20.
  **NOT SEEN:** a held attack key's next cast after the walk key changed (380 held casts of the user, never another side down alone at the swing's end; played by the same rule). A rope may keep the side like a
  swing: he left one over its top, both keys down, not to the side of the key held alone on it (1 case).
- RU: nothing beyond A1's drag. Ours: `tests/old_sim.py:128-130` lands with speed 0 - **differs** (the source keeps
  the sideways speed and drags it). The frozen facing during a swing matches memory "facing is a belief".

### A6. Dropping through a platform (down + jump)
- **A drop leaves the floor one step of 30 ms (K) later than a jump would - measured** (PLAN-simulator, the repair 7b; `tools/sim/s7b_moves.py drops`): 570 drops on eleven recordings, 27 ms after
  the recording's own delay of a jump (quartiles 18 and 35; the medians of the eight recordings with 9 or more 23 to 39); a walk goes on for it: 4.4 px (n 351). In the simulator; not in `nav/body.py`.
- **A drop begins with a hop of `Body.drop_hop_px` 10.5 px up and no sideways speed - measured** (PLAN-movement G, REF's first half; HC,
  replaced: from speed 0).
- **The next floor must be at most `Body.drop_deep_px` 600 px below, else down + jump does nothing** - HC's rule (below), **confirmed by the user,
  2026-12-24** ("No doesnt work", asked about a floor more than 600 px below); no case on footage, the exact limit not measured.
- **Beside a rope's top down takes the rope, so down + jump does not drop us there - measured (PLAN-movement MV-2, session 2):** with a rope that
  begins at our floor within 18 px the user's down + jump (or down) took it 85 times of 86, from 18 to 40 px away it dropped past 17 times of
  18 (seven captures; the one within: down 0.022 s before the jump key). The link builder makes no drop within `Body.rope_ground_px` 22 px.
- **HC:** allowed when another foothold lies under the one we stand on and **less than 600 px below it**
  (`FootholdTree.cpp:205-221`, the flag `enablejd`). Pressing jump with down held, while walking or lying down,
  moves the feet 1 px under the platform and starts a fall from speed 0 (`PlayerStates.cpp:154-160, 246-257`).
  Standing with down held first becomes lying down, then the same rule applies.
- RU: not covered. Our map.json marks footholds `forbidFallDown` (17,271 of 82,632) and `cantThrough` (150): by
  their names they bear on this, and **no rule found reads them** - HC has only the 600 px rule (question 3).
- Ours: `tests/old_sim.py:58-63` drops when any platform is below, no 600 px limit - **differs**.
- **`forbidFallDown` refuses the drop (the user's try in the game, 2026-12-23):** on Transfer Area's railway
  floor, all of it marked `forbidFallDown`, "down + jump does not work". One floor, one try; no case on footage
  (33 jumps on that floor in `20261222_173034_card#0`, none with down held). Answers question 3 for this flag.

### A7. Ropes and ladders
- **Grab (HC):** each tick, while not attacking, sitting or already climbing: with **up** held (and not down) the
  ladder is taken if its x is near ours and the point 5 px above our feet is between its y1 and y2; with **down**
  held, if the point 5 px below our feet is. On the grab our x snaps to the rope's x and both speeds become 0.
  Source: `Gameplay/Stage.cpp:159-168, 235-242`, `Gameplay/MapleMap/MapInfo.cpp:126-136`, `Player.cpp:439-463`.
  Field: map.json `ladderRopes` (x, y1, y2, isLadder = the client's `l`).
  **Measured on our footage (PLAN-movement.md, measurements G and "E again", 2026-12-22 / 23; put in on the user's
  word, 2026-12-23: "update the rules by the footage"):**
  - **The reach is about 25 px**, not 10: the pull onto the rope begins p50 20-24 px, p90 25-27 px, at most 30 px
    from it (344 catches from the air on five captures, `tools/nav/mv_g_rules.py`). (HC, replaced: within 10 px.)
  - **In the air a rope is caught only from the jump's top on:** 0 of the 344 catches while rising faster than
    90 px/s; up held while the body passes the rope on the way up catches nothing (11 of 24 missed tries on the
    80.9-minute Line 1 capture). (HC, replaced: "works in the air too", with no such limit.)
  - **Never in a swing** (as HC's "while not attacking"): 4 of 74 missed tries on three captures had one running.
  - **After leaving a rope:** over its TOP there is no wait - a rope is taken again under 1 s in 67 of 158 exits on
    three captures, the shortest 0.03-0.12 s. After a LEAP a grab with **down** at another rope's top came at
    0.50-0.92 s (4 cases). A grab with **up** after a leap was never seen under 1.03 s (26 cases) and never seen
    refused either - no try within 0.95 s exists in six captures. So HC's `climb_cooldown` (no grab for 1 s after
    leaving a rope by a jump or off its end) is refuted for the top exit and for the down grab, and **neither
    shown nor refuted for an up grab after a leap** (`tools/nav/mv_e2_regrab.py`). **The user, 2026-12-23:
    "ropes can be picked up immediately after leaping off"** - their word, still no case on footage.
  - **A jump key within 0.05 s of climbing out at a rope's top is lost** (5 of 5; `Body.rope_top_s` 0.06), and the feet stand there
    `Body.rope_stand_s` 0.033 s before they walk (seen 0.10-0.12 s until they are 2 px off: REF, K1, K2; `tools/nav/mv_g2_top.py`).
  - **The body model's reach** (`tools/nav/mv_g2_reach.py`, six captures): in the air a rope ahead of the flight is caught `Body.rope_ahead_px`
    24 px off (seen to 24-29), one already behind it `Body.rope_behind_px` 19 px (nothing further on any capture; 15-25 px cannot be told),
    standing `Body.rope_ground_px` 22 px; the pull onto it is `Body.rope_pull` 700 px/s. In height: the point `Body.rope_hand_px` 5 px over our
    feet (with down: under them) between its ends (HC's), and in the air the feet at most `Body.rope_low_px` under its lower end; standing, up
    takes a rope that hangs down to `Body.rope_up_px` 16 px over our feet.
  - **A leap off a rope:** `Body.leap_up` 0.5 x the jump speed up, `Body.leap_side` 1.3 x the walk speed sideways (RU's, below; the user's
    moves agree: PLAN-movement G).
  - **A buff cast on a rope holds the climb** while it runs (K3 10 casts, K4 4 of 4).
- **Climbing speed: Speed + 20 px/s (MW) - confirmed by the footage:** 121.2 px/s without Haste and 130.4 with it
  (the facts: 120 and 130; `tools/nav/mv_e_moves.py`), and 1.01 / 0.99 / 0.99 of the facts' value on three
  captures (n 94 / 43 / 57, `mv_e2_tables.py`). 120 at Speed 100, 160 at the cap, ladders the same, Haste counts.
  (Replaced: our one-rope measurement of 128 px/s; HC, v83: speed stat / 100 px/tick = 125 px/s at 100 %, 0 with
  no key or both keys, `Player.cpp:475-478`, `PlayerStates.cpp:381-394`. RU does not give it.)
- **Off the ends (HC):** climbing ends (a fall starts) when our y + 5 is above the rope's top, or, going down, our
  y + 5 is below its bottom (`MapInfo.cpp:138-143`, `PlayerStates.cpp:411-419`).
- **Jumping off:** needs jump + left or right. **Measured: with down held the leap is refused** (0 of 21 against
  134 of 136 with down not held, five captures, `mv_g_rules.py`).
  RU (original): up-speed = half the jump speed = 277.5 px/s, sideways 1.3 x the walking speed = 162.5 px/s.
  HC: up 4.5/1.5 = 3 px/tick = 375 px/s, sideways 8 x walk force = 1.28 px/tick = 160 px/s
  (`PlayerStates.cpp:396-408`). RU is the rule.
- No attack on a rope or ladder (`Player.cpp:230-241`).
- Ours: `tests/old_sim.py:14-17` climb 125 **differs** (Speed + 20); grab within 10 px **differs** (about 25 px, from
  the jump's top on); rope jump 300 up / 125 sideways **differs** (277.5 / 162.5); the leap refused with down held
  **missing**; `config.py:108-115` (`rope_grab`, `rope_leap` ...) are measured numbers with no counterpart in the
  sources. PLAN-movement.md's body model (`neuro/nav/body.py`) replaces `tests/old_sim.py` for the utility brain and the simulator.

### A8. Lying down
- **HC:** down held on the ground with no direction key and not up = lying (prone). Any direction key starts a
  walk, up or releasing down stands up. No skills while lying; a plain attack lying down is the `proneStab`
  stance (box in D/F). The touch box in HC is **not** lowered while lying (B1). Source:
  `PlayerStates.cpp:125-126, 245-279`, `Player.cpp:237, 261-265`.
- Ours: `tests/old_sim.py:78` (down held = no walking) - **same** as far as it goes.

### A9. Map edges
- The body model holds a flight `Body.side_px` 25 px inside the outermost footholds (HC's, below): without it a mob's throw carried us out
  of the map in the simulator. **The client's 25 px stubs under a floor's ends stop nothing** (the user flies through them: PLAN-movement, F on
  N5); a wall that rises over a floor's end does.
- **HC:** we cannot walk past x = (leftmost foothold x of the map) + 25 or (rightmost) - 25, and not through a
  wall (a vertical foothold) that overlaps the 50 px above our feet; y is clamped to (top foothold - 300) ..
  (bottom foothold + 100). Source: `Gameplay/Physics/FootholdTree.cpp:91-92, 97-147, 243-277`.
- CO has its own limits for placing drops (`MapleMap.calcDropPos`, H2).
- Ours: `tests/old_sim.py:93-94, 132-134` (stops at a closed platform end, walls stop us in the air) - **differs**
  (no +/-25 px map walls).

---

## B. Being hit

### B1. Touching a mob
- **HC:** every tick, unless we are invincible (B3), dead, or hidden by Dark Sight: the first living mob whose
  current frame's body box (mob.json frame `lt`/`rb`, at the mob's position) overlaps our box hits us, if the
  mob's `bodyAttack` is 1. Our box = from our x of the last tick to our x now, and from 50 px above our feet to
  our feet. The mob's attack value = a random whole number in [0.8 x `PADamage`, `PADamage`].
  Source: `Stage.cpp:180-190`, `MapMobs.cpp:126-160`, `Mob.cpp:572-582, 596-605`.
  Fields: mob.json info `bodyAttack`, `PADamage`; frames `lt`, `rb`.
- **Damage against our defence (MW, Classic World):** raw = the mob's attack x (1.2 + 0.2 x uniform(0, 1));
  taken = raw x (1 - DEF / (DEF + 300 + 2 x raw)) - (DEF / 25 + our level / 10), whole, at least 1. Our WDEF from
  STR = floor(STR / 4). A shield's guard: max(0.05, shield WDEF / (shield WDEF + 500)).
  (v83, replaced: HC's formula `attack/2 + attack/defence` is marked by its author as a placeholder,
  `CharStats.cpp:213-224`; CO takes the number our client sends, `TakeDamageHandler.java:73`.)
- **Whether it hits us (MW):** G = max(0, our level - the mob's); a = the mob's ACC x 100 / (5 x (G + 51)); e =
  our EVA / (1 + EVA / 80) / (1 + G / 40); f = 0.15 + 0.20 / (1 + exp((a - e) / 12)); it hits when a x uniform(1 -
  f, 1 + f) >= e; when e > a x (1 + f) still exp((a - e) / 18) x 0.03 held to 2-3 %; then the chance + (1 - it) x
  0.08. Our EVA = floor(LUK / 3) + floor(DEX / 6) + 5 + gear. (v83, replaced: HC has no avoid roll; CO reads -1
  from the client as a miss, `TakeDamageHandler.java:191`.) Whether touch damage uses this check or only attacks
  do: MW does not say.
- **Both checked on touches** (PLAN-simulator, evidence T; `tools/sim/s4_gate.py b`): the damage of 468 of 470 hits is inside the calculated
  least and most (23 pairs of character and kind); the share that hits is inside the recorded 95 % interval for each of the ten pairs with 30
  touches or more. So touch damage uses the check. HP and MP at their most (`docs/meowdb.md` 10, + gear): exact at levels 13, 14, 15, 33, 34.
- MW also lists each pose's body box per mob (a knocked-back or attacking mob's box is often far taller / wider than
  standing), one box per frame - the same thing as the client's frame `lt` / `rb` above, which we have (not
  compared box by box; `docs/meowdb.md` section 6).
- **Our body, measured** (PLAN-simulator, `docs/plans/simulator/step-5-contacts.md`: eight recordings with every number and MISS drawn over us, 671 touches):
  - **It reaches 50 px over our feet**, as in HC: on ropes, 0.05 s before the text, the mob's feet are 55 px over ours in the median (n 57, the middle half 51-58); the best fit is
    50-55. (Until then the simulator had 20, and the reader of the texts looked no further either: 40 MISSes from there had not been counted.)
  - **Sideways** the mob's standing box is right: half of the contacts tell a touch at 0-3 px inside it. **The text comes about 0.05 s after the contact.**
  - **OPEN: a mob's top edge.** Flat kinds touch in 29 of 31 passes 12 px or deeper under their top, in 6 of 16 at 0-8 px: the edge is 4-8 px lower, or a touch needs a moment. The
    simulator keeps the box as it is. About 20 slow jumps over a Stump would tell. Also open: each picture's own box (a Bubbling's hop pictures end 16-17 px over its feet).
- **A mob that our stars are about to kill touches nobody** (the same check): touches a second of contact 11.8 before the killing cast's key, 2.8 from the key to its first star, 0.8 from
  there to the die pose, 0.04 in it (K2, K3: 10.9 / 2.4 / 0.3 / 0.08). A mob that was hit and lives touches on (27 of 44). The cut fits best 0.05-0.15 s before the first star's calculated
  time, on both halves of the recordings: the simulator takes 0.10 s. NOT FOUND: whether it is the star's real arrival (that time may be late, both of us closing in after the throw), and
  whether a mob that a punch kills does the same (in the simulator it touches until it falls).
- Ours: `neuro/sim` computes it (`rules.py`, "a mob's body on us"); on the game we read our HP from the HUD.

### B2. The knockback
- **Measured** (PLAN-damage 1: 13 captures, 6 bot runs; PLAN-movement G): the throw is `Body.throw_px_s` 264 px/s sideways, `Body.throw_up_px` 19 px up, `Body.throw_held` a third of the sideways part with a walk key held against
  it - about 75 px in 0.28 s, from the ground and from the air alike. (HC, replaced: below.)
- **Which way: against our motion relative to the mob** (PLAN-simulator 7d; `tools/sim/s7d_side.py`): our sideways speed less the mob's, both in that moment; so past its middle we are
  thrown back, and one that walks into us takes us along. With less than 20 px/s between the two: away from its middle. Measured on eight recordings: right in 149 of 175 throws ("away from the
  mob's middle", the rule before, 119); on four never used for it 125 of 142 (100), on the bot's older hunts 28 of 31 (21). A mob thrown back counts with the speed it slides at, a held one
  stands. **NOT FOUND:** what decides when neither moves (13 throws: 7 and 5 right). Ours: `neuro/sim/rules.py` `thrown_to`.
- **HC:** on a hit that did damage, unless we are on a rope / ladder or dead, and unless the Stance chance
  (Iron Will's `prop` in CW) saves us: sideways speed is set to **1.5 px/tick = 187.5 px/s away from the mob**
  (left if the mob's x is greater than ours) and an upward push of 3.5 px/tick = 437.5 px/s is applied. With
  HC's gravity that is a hop 44 px high, 0.4 s long, ~75 px sideways; with RU's gravity (2000) 48 px, 0.44 s,
  ~82 px. Source: `Player.cpp:343-363`. Note HC applies the upward push as a ground force (`vforce`), which its
  physics uses only when we stand on ground: a hit taken in the air changes the sideways speed only.
- **On a rope a hit does not throw us off** (the user's OK, 2026-12-24) - as HC. On our footage 5 clear cases, one hanging
  still and 4 climbing; in the other 55 rope hits a jump or the climb-out came in the same moment
  (`tools/brain/rest_s_ropes.py`, PLAN-utility measurement 8).
- RU: knockback is not covered. The original client's numbers: **NOT FOUND** (question 4).
- Ours: `brain/moves.py:125-132` recognises a knockback (thrown against the held key, or up in the air off a
  node); no model of its size - **missing**.

### B3. The time we cannot be hit again
- **HC:** 2 s after any hit shown on us (`Char.cpp:192-201` `invincible.set_for(2000)`), during which the
  character blinks darker; the "alert" pose stays 5 s. Checked before the touch test (`Stage.cpp:180`).
- CO: no timer of its own found for touch damage.
- **Measured: 1.50 s, after a hit and after a MISS alike** (PLAN-simulator, `docs/plans/simulator/step-5-contacts.md`): the gaps between two touches under 2 s pile up at 1.50-1.55 s after both
  (34 of 92 after a hit, 40 of 110 after a MISS); under 1.45 s there are 3 and 2, probably misread. The clock's step is 0.05 s. Ours: `neuro/sim/rules.py` `TOUCH_S`.

### B3b. Our death, in the simulator
- At 0 HP he lies there, every buff is gone (CO `client/Character.java` `playerDead`: `cancelAllBuffs`) and nothing touches him. **In an experiment the death is counted and the run
  ends there; in the window he starts again on the first floor** with everything full (the user, 2026-12-26: "accepted"; after 5 s, and nothing touches him for 2 s: made up). The EXP a
  death costs (LUK lowers it, MW without a number): **NOT FOUND**.

### B4. A mob's own attacks (attack1.., skill1..)
- **HC: not implemented** - its `Mob.cpp` has stand, move, jump, hit, die only; `attack` / `skill` animations are
  never loaded.
- **CO:** per mob, each `attackN` has an MP cost (`info/conMP`), a cooldown (`info/attackAfter`) and a length =
  the sum of its frames' `delay`; the controller's client announces an attack inside its movement report and the
  server only checks MP and cooldown (`server/life/LifeFactory.java:220-229`,
  `net/server/channel/handlers/MoveLifeHandler.java:84-115`). Mob skills likewise (`MoveLifeHandler.java:90-135`).
  The attack's reach, when in the animation it lands, and when a mob chooses to attack: **NOT FOUND** (client
  logic neither source has; question 5).
- Fields: mob.json info `attack` (26 mobs), `skill` (18 mobs); framebooks `attack1-3`, `skill1-2`.
- Ours: **missing**.

---

## C. Mobs' movement

All of it is HC `Gameplay/MapleMap/Mob.cpp` + `Gameplay/Physics/Physics.cpp`. Only the controller's client decides
(C2); every client moves the mob by the same physics from the stance it is in.

### C1. Speed
- **Walkers:** push per tick = (`speed` + 100) x 0.001 px/tick^2 toward the facing, against the ground friction
  0.2 x v. Top speed = 5 x push = **(speed + 100) x 0.625 px/s**: speed 0 -> 62.5 px/s, -65 -> 21.9, -50 -> 31.3,
  +5 -> 65.6. It is reached quickly (63 % after 5 ticks = 0.04 s) and on a slope by the A2 formula.
  Source: `Mob.cpp:45, 77-78, 214-217`, `Physics.cpp:82-90`. Field: mob.json info `speed` (107 of 128 mobs; absent = 0).
- **Flyers** (mobs with a `fly` animation): push = (`flySpeed` + 100) x 0.0005 px/tick^2, friction 0.05 x v on
  both axes: top speed **(flySpeed + 100) x 1.25 px/s** (0 -> 125 px/s), reached slowly (63 % after 20 ticks =
  0.16 s). Source: `Mob.cpp:46, 80-84, 200-213`, `Physics.cpp:27, 105-123`. Field: `flySpeed` (13 mobs).
- **Measured on Classic World (2026-11-23, PLAN-tracker.md measurement 4; `tools/perc/track/proto_feet.py`):**
  the seven walking kinds in the bank move at **1.97-1.99 x this rule** while in a move pose (Bubbling 137.0
  px/s against 68.75, Slime / Green / Horny Mushroom 98.7-99.1 against 50, Zombie Mushroom 124.0 against 62.5,
  Evil Eye 111.0 and Drake 110.6 against 56.25); the flyer Stirge reaches 185.6 px/s (p99) against 100. A mob's
  hop takes off at ~555 px/s (apex 78 px, 0.56 s; C4 says 625), a knockback moves a Bubbling 19 px (D1: ~27)
  and the hit pose lasts 0.55 s (D1: 0.248 s). The tracker uses the measured values (a fact with its source).
- Ours: `perception/world.py:24` `vmax 160` px/s as one generous cap for every mob - **differs** (the rule
  gives a cap per mob type: 62.5 px/s at speed 0); `tests/test_brain_v2.py:487` FakeMobs walk at 40 px/s -
  **differs**.

### C2. When a mob decides, and the odds
- A decision is taken only by the controller's client, when **more than 200 ticks (1.6 s) have passed since the
  last decision AND the current animation has just ended** (so: every 1.6 s rounded up to the end of a stand /
  move animation loop). From a hit: after 31 ticks (D1). From a jump: on landing.
- The choice: coming from **stand or hit -> always move**, facing left or right 50 / 50. Coming from **move or
  jump ->** if the mob can jump and is on the ground, 25 % jump; otherwise 1/3 stand, 1/3 move left, 1/3 move
  right. A mob with no `move` (and no `fly`) animation always stands. The decision and the position are reported
  to the server.
- Source: `Mob.cpp:235-260` (the timer), `271-316` (`next_move`). Fields: mob.json framebooks `move`, `jump`,
  `fly`; frames `delay`.
- Ours: `world.py:26` `v_half_s 0.6` ("mobs stop / turn ~every 1.6 s") - **same** rhythm, no odds;
  `test_brain_v2.py:510` FakeMobs turn with 0.2 % per step and never stand - **differs**.

### C3. Platform ends, the walk range, `fs`
- **HC:** a walking mob stops at the end of its foothold chain (where `prev` / `next` is 0, looking up to two
  footholds ahead) or at a wall, and **turns round on the next tick** (if it was in the hit pose it goes to
  stand). It does not walk off a platform. Source: `FootholdTree.cpp:108-118, 279-313` (`TURNATEDGES`),
  `Mob.cpp:185-195`.
- **A one-way joint between two footholds - measured on two maps** (PLAN-movement.md,
  K3's and K4's B, 2026-12-23: `tools/brain/mv_b2_cross.py`, `mv_b2_valves.py`, `mv_b2_valve_check.py`). Where
  foothold f names g as its neighbour but g names another foothold back, AND the side the mobs come back to is a
  dead end, mobs walk across in one direction only and turn round on the other side: on The Murky Swamp II at x
  about 304 24 crossings one way, 0 the other, 164 turned back; at x 1,044 8, 0 and 128. Mobs collect on the
  closed side. Without the dead end the joint is no valve: on Ant Tunnel IV's two such joints mobs crossed both
  ways (19 and 19). The map files have a joint with a dead end on 20 of our 243 maps with mobs (none on Ant Tunnel
  IV, Perion Street Corner or Line 1 <Area 1>). The player walks over them both ways. It fits HC's rule above (a
  mob stops where `next` is 0 or leads nowhere back).
  **The rule in the simulator** (PLAN-simulator 7d; `neuro/sim/rules.py` `one_way`, `tools/sim/s7d_joint.py`): a floor whose last foothold names one of another floor leads its mobs on to that
  floor, which is theirs from then on; nobody comes back, for on the other floor the neighbour there is another. Walking, following us, thrown back or in a hop alike. 178 such joints on 63 of our 243
  maps; on 45 maps the floor that ends there has spawn points (63 floors). Two kinds:
  - *beside the joint the other floor ends within a foothold* (41 on 20 maps): seen on the Swamp, K3 and CF: 51 over, 0 back, 480 turned round. One thrown back over the joint slid to the stub's
    very end (x 290) and stopped there.
  - *beside it the other floor goes on* (137 on 48 maps), under the first within 0.2 px on most: seen on Perion Street Corner (floor 83 over 134, four recordings): on 134 five turned exactly
    20 px inside its own end, on ground that goes on under 83; 21 came from beyond the joint and none went on along 83. Few; the same rule. Ant Tunnel IV's two are a 7 px stub with no spawn point over a
    floor that goes on: no mob is ever on it, and that they "cross both ways" is a walk along the one floor.
  - *not built:* two floors whose ends touch with no link at all (19 in all our maps): a mob stops there, HC's rule, no footage.
  The number of places a map has (E1, E2) is the whole map's: a mob that crosses takes its own along.
- **The walk range `rx0` / `rx1` (our `walkAreaX1/X2`): no rule found reads it.** HC never loads it; CO stores
  it (`server/life/AbstractLoadedLife.java:33-92`) and never uses it (question 6).
- **`fs`: no rule found reads it** in either source (question 6).
- Ours: `test_brain_v2.py:510` turns 10 px inside the platform end - close to **same**; `gamedata.py:140`
  documents walkAreaX1/X2 as "the x range the mob may wander" - not supported by either source.

### C4. Jumpers
- A mob with a `jump` animation, on the ground, jumps on 25 % of its decisions out of move (C2): upward push 5
  px/tick = 625 px/s, i.e. a hop **89 px high and 0.57 s long** with HC's gravity (98 px / 0.625 s with 2000),
  keeping its walking speed sideways (36 px at speed 0). The next decision comes on landing.
  Source: `Mob.cpp:51, 228-230, 246-247, 284-286`. Field: framebooks `jump` (47 mobs).
- **Measured: a hop is 78 px high on level ground** (up to 89 on slopes), the same for all four jumping kinds seen: Bubbling
  (n 1,976), Zombie Mushroom (301), Orange Mushroom (49), Slime (45). It replaces HC's 89 px (the user's OK, 2026-12-24;
  `tools/brain/rest_s_mobs.py`, PLAN-utility measurement 8).
- **How often - measured** (PLAN-simulator step 5; `tools/sim/s5_hops.py`): **0.09 hops a second, standing or walking alike, and after 15 % of the hops
  another at once** - the same for every jumping kind and recording looked at (Bubbling 6.4 a minute on REF, where it was read, and 6.4 on K1; Zombie
  Mushroom 5.8 and 5.3, Slime 5.9, Orange Mushroom 5.3; 2,642 hops); as often when the mob follows us as when it was never hit. A hop out of a walk goes on at the walking speed
  (755 of 798), one from a stand goes straight up (575 of 630); on landing it stands, goes on or turns a third each. (Replaced: HC's 25 % of the
  decisions after a move, which gave 2.8 a minute.) 6 % of the hops (92 of 1,428) end on another floor: which and when is **NOT FOUND**, the engine's
  hops stay on theirs.
- Ours: `world.py:29` `jump_h 140` ("Pigs jump ~45-100 px") - **same** order; `gate_y_air 90`.

### C5. Flyers
- No gravity, no footholds: on each move decision a flyer also picks straight / up / down with 1/3 each, and is
  pushed by the same force on y. Its stand animation is its fly animation. Source: `Mob.cpp:55-59, 200-213,
  309-310`.
- Ours: nothing special for flyers - **missing**.

### C6. Which animation plays, and for how long
- stand <-> `stand` frames, move <-> `move` (flyers: `fly` for both), jump <-> `jump`, hit <-> `hit1`, death <->
  `die1`; each frame shows for its `delay` ms (mob.json frames), the loop restarts at the end. A stance change
  restarts its animation at frame 0. The sprite is stored facing left and is mirrored when the mob faces right,
  unless `noFlip`. Source: `Mob.cpp:55-68, 118-139, 338`.
- The stance number sent over the network: move 2, stand 4, jump 6, hit 8, die 10, +1 when facing left
  (`Mob.h:40-69`).
- The name tag and HP bar over a mob show for 2 s after a hit (`Mob.cpp:407-426`).
- Ours: `perception` matches frames by picture; lengths come from mob.json - **same** data.

---

## D. A mob that was hit

### D1. The knockback
- **Rule (HC):** a hit knocks a mob back when **the damage of that hit line >= the mob's `pushed`**, and only on
  the client that controls the mob (others see it through the controller's movement report). The mob turns to
  **face the attacker** and enters the hit stance; while in it a mob that can move is pushed **away** with 0.2
  px/tick^2 on the ground (0.1 in the air). The hit stance lasts **31 ticks = 0.248 s** (the decision counter is
  set to 170 and the next decision comes above 200); then it always starts moving, direction 50 / 50 (C2).
- In numbers: the push balances the friction at 1.0 px/tick = 125 px/s; over the 31 ticks the mob travels
  **~27 px**, then coasts ~4 px more if it stands (speed x0.8 per tick). A second hit during the hit stance
  restarts the 31 ticks. At a platform end it stops (C3).
- Source: `Mob.cpp:44, 220-227, 243-245, 554-570`; `Combat.cpp:260-268` (applied at the hit's landing time, F2).
  Field: mob.json info `pushed`.
- **`pushed` holds - measured** (PLAN-simulator step 5, `tools/sim/s5_pushed.py`; JenkinsJob2's Lucky Seven, a star 19 to 36): a Dark Stump (`pushed` 25) hit by two stars
  under 25 showed its hit pose 0 times of 29, by one of 25 or more 115 of 119; a Stump (`pushed` 1) by two stars under 25 17 of 18. In the simulator a hit too weak to throw it back
  still makes it follow us (D2; not checked).
- **HC's 0.248 s is not the `hit1` animation's length** (600 ms for many mobs in mob.json): HC ends the stance
  by its counter. Which one the original client uses: **NOT FOUND** (question 7).
- Ours: `brain/v2/combat.py:76` `KNOCK_PX 30` per tick as the sign of a knockback - **same** size;
  `world.py:38` `hit_s 0.6` (the `hit1` animation) - **differs** from HC's 0.248 s; FakeMobs
  (`test_brain_v2.py:501`) hold the hit 0.6 s and do not move the mob - **differs**.

### D2. Turning on the attacker and following (aggro), the controller
- **Who controls (CO):** when a mob spawns, or its controller leaves, the server gives it to the living, visible
  player on the map who controls the **fewest** mobs (`server/life/Monster.java:1834-1871, 1959-1971`). The
  controller's client is told "you control this mob", with or without aggro (`Monster.java:2102-2104`); HC:
  mode 1 = control, 2 = control with aggro (`Mob.cpp:352-356`).
- **When it changes (CO):** on every damaging hit the server adds the damage to that attacker's aggro entry. If
  the attacker is not the controller and is the leading damage dealer on that mob, **control moves to the
  attacker, with aggro**; otherwise the present controller gets aggro (`Monster.java:2074-2100`,
  `net/server/coordinator/world/MonsterAggroCoordinator.java:150-199, 295-325`). When a player leaves the map
  the mob is re-assigned as above.
- **For how long (CO, source's own design):** aggro entries are aged every 5 s (`config.yaml:332`
  `MOB_STATUS_AGGRO_INTERVAL`); an entry's damage instances expire on a schedule that starts from 120 s / 5 s
  rounds and halves with each instance and each expiry; when a non-boss mob's last entry expires its aggro is
  cleared (`MonsterAggroCoordinator.java:110-148, 201-269`). CO's comment says the damage-based leader is its
  own choice over "first come first served" (`Monster.java:2078`).
- **How a mob we hit follows us - measured** (PLAN-simulator, evidence H: 11 recordings, about 1,800 stretches between a hit the mob outlived and the
  next one; `tools/sim/h_*.py`; the engine: `neuro/sim/world.py` `_follow`, graded by `tools/sim/s5_follow.py`). When the hit pose ends it sets out to
  our side at its own speed (93 %; 7 % the wrong way), does not stop on us, walks on past us, turns 0.8-2.0 s after it has passed and only from about
  80 px off, turns about at its floor's end, goes back 0.3-0.9 s and comes again. **On our floor it never gives up** (0 endings in 1,603 s; sure up to
  4 s on five maps, beyond that mostly Stumps and Dark Stumps); when we have left its floor it goes on under or over us and gives up after 1-12 s (30
  endings). Checked on three recordings it was not measured on (REF, K1, the bot's hunt 2; 83 stretches): the median distance from the real mob after 2 s
  14 px (the old rule, 0.7-4 s of coming, 78), after 4 s 26 (111). It hops no more often than a mob never hit. How a FLYING kind follows, and whether
  another player's hit draws it: **NOT FOUND**.
- How it picks an attack: **NOT FOUND.** HC stores the aggro flag and never reads it (`Mob.cpp:355`, as HISTORY.md noted); CO leaves the
  movement to the client. Question 5.
- `firstAttack` (16 mobs: mobs that attack unprovoked): CO loads it (`LifeFactory.java:155-164`); its use is
  the auto-aggro option, off by default (`config.yaml:333` `USE_AUTOAGGRO_NEARBY: false`).
- Ours: no notion of a controller or aggro - **missing**.

### D3. HP
- **CO:** HP goes down by the damage of each line the attacker's client reports; the server keeps, per attacker,
  the total damage dealt (for EXP and for the drop's owner) and sends the mob's HP as a percentage to the
  attacker (`Monster.java:354-477`). In CO a mob heals only through mob skills (`Monster.java:483`);
  `hpRecovery` / `mpRecovery` (27 / 24 mobs): **no rule found reads them.**
- Field: mob.json info `maxHP`.
- Ours: FakeMobs die after 3 hits (`test_brain_v2.py:487`) - **differs** (HP and damage are not modelled).

### D4. Death
- **CO:** at the killing hit the mob is removed from the server's map at once; EXP is given, drops are created
  (H1), the spawn point is told the death with the `die1` animation's length, and every client is told "killed,
  with animation 1" (`server/maps/MapleMap.java:1345-1444`, `Monster.java:778-851, 927`). The `die1` length =
  the sum of its frames' `delay`, 500 ms when there is none (`server/life/MonsterStats.java:133-139`,
  `LifeFactory.java:173-178`).
- **HC:** animation 1 = the mob stops moving and plays `die1` once; **the body is gone when `die1`'s last
  frame ends**. Animation 2 = fades out over 40 ticks = 0.32 s. Animation 0 = vanishes at once (leaving view).
  A dying mob no longer touches us and cannot be targeted (`Mob.cpp:146-178, 388-405, 584-594`). For our own
  hit the death is shown when the hit lands (F2), not when the key is pressed (`Mob.cpp:558-561`).
- **Measured** (PLAN-tracker.md "Step 3b, try 3", 899 deaths seen on 13 captures, the fit's opacity): the die pose
  starts at **full opacity** (the first die sighting >= 0.97 on 99.1 %) and **stays there ~21 frames = 0.35 s**
  (p50; p90 25 frames), then fades out. So a death is the die pose at full opacity, not a fade - a fade-out alone
  shows only from ~0.35 s on. (Whether the fade is `die1`'s own frame alpha or a client fade: not looked into.)
- A mob with `revive` spawns its listed mobs at its place after the `die1` length (`Monster.java:782-843`; 2 of
  our mobs).
- Ours: `world.py:39` `die_sure`; FakeMobs dying 0.8 s (`test_brain_v2.py:515`) - **differs** (the rule is the
  mob's own `die1` length).

---

## E. Spawning

Our footage first (PLAN-tracker.md "Step 3b, 2026-11-25"), then MW's spawn page (`docs/meowdb.md` section 2; it
names no source), then CO. CO's periods are config values of the emulator (`config.yaml`), so they describe v83
servers of its family, not Classic World's.

### E1. Spawn points and `mobTime`
- Every mob entry of a map (`life`, type m) is a spawn point: mob id, x, y (moved down to the foothold under it,
  -1 px), foothold, facing `f`, `hide`, `mobTime` (CO `server/maps/MapFactory.java:59-83, 116-129`,
  `MapleMap.java:3013-3021`). **Measured:** a new mob appears ON its point (p50 0.0 px from it, 30 of 30 by eye);
  a flyer at the point's `spriteY`, not at `y`.
- **When a point is ready - measured** (PLAN-movement.md, measurement B, 2026-12-22: `tools/brain/mv_b_points.py`,
  `mv_b_extra.py`, the table `F:\dev\maple-corpus\work\movement-plan\B\extra.json`; three captures of Line 1
  <Area 1> and two of Ant Tunnel IV; put in on the user's word, 2026-12-23). A `mobTime` = 0 point (8,268 of our
  8,623 spawns, MW's "wave" points) spawns at a round (E2), and:
  - **No cooldown after a death.** A free point whose mob died less than 5 s before the round spawns at it as often
    as one dead for longer: 23 of 228 (10.1 %) against 30 of 436 (6.9 %) on the 80.9-minute Line 1 capture; 10.4 /
    8.3 % and 31 / 38 % on two more. (MW, replaced: ready "5 s after the death".)
  - **It is blocked only by a mob of its OWN kind within 100 px.** With one there a point spawned on 0.7-5.7 % of
    the rounds watched (31 of 2,514 on the five captures); with only a mob of ANOTHER kind there on 26 % and 33 %
    (22 of 85, 17 of 52: Ant Tunnel IV, the only one of these maps with two kinds) - as often as a free point on
    that map (33 %, 29 %). Again on The Murky Swamp II (two kinds, the user alone; `mv_b2_kinds.py`): own kind
    within 100 px 1 of 89 point-rounds, only the other kind within 100 px 6 of 37 (16.2 %; a free point there
    16.9 %; p 0.003). (MW, replaced: "not while another mob stands within 100 px of it".)
  - **It may refill while the mob it spawned earlier still lives** elsewhere (29 spawns at 411 such points and
    rounds on the five captures, 11 of them checked by eye): a point is not tied to its mob. (Replaced: "a spawn point holds at most
    one living mob", CO `SpawnPoint.java:69-74`.)
- `mobTime` > 0 (MW): death + `mobTime` **seconds**, at the first round after it (a 300 s boss ~304 s on average).
  `mobTime` < 0 (CO; MW silent): spawned once when the map loads, never again. (v83, replaced: CO frees a
  `mobTime` 0 point after the mob's `die1` length, `SpawnPoint.java:89-96`, and has no distance rule.)
  In the simulator (PLAN-simulator step 5): a point with its own time has its mob when we come, a new one at a moment drawn in the round after death + `mobTime`, and
  under 0 never again; it stands beside the map's fill. **NOT FOUND:** whether such a mob takes one of the capacity's places. None of our recordings has one.
- Not looked into: on one point the time between two spawns seen p10 / p50 / p90 7.1 / 120.5 / 655 s, min 0.47 s.
- Fields: map.json mobs `mobTime`, `footholdId`, `flip`, `hidden`, `x`, `y`, `spriteY`.

### E2. How often the server refills, how many, which points
- **The round waits on a full map - measured** (PLAN-movement.md, "B again" and K3's B, 2026-12-23:
  `tools/brain/mv_b2_clock.py`, `mv_b2_kinds.py`; put in on the user's word of that day, "update the rules by the
  footage"). A round falls 7.08 s after the last one only if the map has lost a mob since. On a full map it waits,
  and falls **0 to 1 s after the next death** (spread evenly: a server tick of about 1.01 s, 7 ticks a round - the
  tick is an inference from the phase jumps). Tested where the user was alone on the map (The Murky Swamp II, 2 of
  521 deaths not ours): after a pause of 7.08 s or more in the killing, the next births came 0-0.92 s after the
  first death in 12 of 13 pauses; a fixed beat explains 0 of the 13 (chance 18 %). On Line 1 with one player 3 of 3,
  on Transfer Area 7 of 10. It explains the drift noted below: the phase holds while mobs keep dying and jumps at
  every pause.
- **The round: every ~7.1 s while mobs die - measured** (7.08-7.20 s, R 0.99-1.00 on 10 of 12 captures, on 30
  minutes 7.084 s; no 10 s beat). MW says **7.56 s** for the whole server; we searched 6.5-7.6 s and 7.56 lost, so the measured
  round is the rule. (v83, replaced: CO every 10 s, `config.yaml:175` `RESPAWN_INTERVAL`, `RespawnTask.java`.)
  Checked against chance (the plan manager, 2026-11-25; every confirmed faded-in birth): the best period in
  6.5-7.6 s is 7.01-7.20 s on all 13 captures (12 maps: Line 1, 10 dungeons / caves, Southern Forest III's
  dungeon); the same search at other periods (4.5-12 s) finds far less, and 200 sets of random times over each
  capture's span never reach its fit (p 0.005 on each). Pooled (each capture its own phase): the peak is 7.08 s
  (Rayleigh Z 448) against 15 at 10 s (median over 4-13 s: 13). The 8 maps with 17+ spawns show it alone; the 5
  with 5-11 only agree. No open field map yet. On the 30-minute capture the beat drifts (R 0.75 at 7.084 s).
- **How many (MW):** at a round a map under its **capacity** gets up to one mob from every ready point (E1), all
  appearing together; so a map cleared at once refills in one wave at the next round.
  **Measured (PLAN-movement.md, measurement B): the refill is driven by kills.** Each round fills the map back up
  to its capacity, on free points; where no death was seen for 5 rounds, 3 of 231 free points spawned (1.3 %), and
  a free point's chance at a round grows with the deaths of the 7 s before it (2.0 % after none, 11.6 % after six
  or more, the 80.9-minute Line 1 capture). So mobs pile up where nobody kills, and a spot gives a steady flow
  only while mobs die somewhere on the map. **With one player on the map the births equal the kills:** 0 spawns
  in 406 free-point rounds with no kill of ours before them (Line 1, the user nearly alone), and births seen /
  births expected from our own kills 155 / 155.4 (The Murky Swamp II, alone; PLAN-movement.md, K3's B).
  **The capacity is one number shared by all the map's kinds** (as MW says), measured on The Murky Swamp II (16;
  the census 15.1 +- 1.9 = 4.9 Jr. Neckis + 10.3 Ligators): in rounds where only Jr. Neckis had died, 18 Ligator
  births were seen (16.3 expected if the kinds share the free points, 0 if each kind kept its own number), and 54
  where only Ligators had died (54.3 / 103.5). What spawns follows the free points, not what was killed.
  - **capacity = floor(W x (H - 450) x `mobRate` / 128,000)**, W = the map's left-to-right span - 40 px, H = its
    top-to-bottom span + 330 px, W at least 800, H - 450 at least 600, then held to **1..40**. One capacity for
    all mob kinds of the map. **The spans are those of the footholds WITHOUT the walls** (the vertical footholds
    left out; MW does not say which coordinates): that reading gives all six solo capacities the page lists, the
    footholds with their walls two of them, the VR bounds one (`tools/brain/mv_b_capacity.py`). Examples
    (solo): Ant Tunnel III 99 points, mobRate 0.6 -> 26 (the page of 2026-12-10; it said 0.5 -> 21 before);
    Henesys Hunting Ground I 39, 0.9 -> 18. Ours by it: **Line 1 <Area 1> 16** (64 points), **Ant Tunnel IV 33**
    (64), Perion Street Corner 16 (40), The Murky Swamp II 16 (26). Against a count of the mobs alive in the
    footage: 16.8 / 16.7 / 13.7 on three Line 1 captures, 36.2 / 27.5 on two of Ant Tunnel IV (other players
    present on all five).
  - **never more mobs than ready points.**
  - **players:** up to six share one player's capacity; each further player adds 0.75 mob, rounded down (MW says
    "past five" in one place and "from the seventh" in another). Timed bosses ignore the player count.
  - Which ready points when there are more than the gap: **a random draw - measured** (no order found: p 0.10-0.83
    against random draws of the free points, five captures; MW does not say; CO: the points shuffled, the first
    ones used).
  - (v83, replaced: CO's target = ceil((0.70 + 0.05 x min(6, players)) x the number of points), 75 % of the points
    solo **(source's own design**, `MapleMap.java:3519-3574`); to spawn = target - mobs alive.)
- A map with no player on it does not respawn (CO; MW silent).
- **`mobRate`** (0.3-1.9 on the maps, 1.0 the most common): multiplies the capacity (MW). (CO stores it and reads
  it nowhere, `MapleMap.java:134, 198`; HC does not load it.)
- `info.fixedMobCapacity` (CO default 500) and `info.createMobInterval` (CO: a `mobTime` 0 point's first-spawn
  delay, default 5000 ms; `MapFactory.java:160, 312`, `SpawnPoint.java:105-107`): none of our maps has them.

### E3. How a new mob appears
- **The fade-in: 0.82 s - measured** (PLAN-tracker.md "Step 3b, try 2": 612 spawns seen on 13 captures, the fit's
  opacity per frame; a straight line fits 593 of them with R^2 >= 0.999; its length p10 / p50 / p90 0.803 / 0.816 /
  0.827 s = ~49 frames at 60 a second). The opacity rises on 604 of the 612 from their first sightings. (v83,
  replaced: HC fades in over 40 ticks = 0.32 s, opacity +0.025 per tick, `Mob.cpp:162-171`.)
- **What a fading mob does to us and we to it - measured** (PLAN-simulator step 5; the user, 2026-12-26: "a mob fading can't hit or be hit"; seven
  recordings, 2,627 births). It touches nobody: of the new mobs that stood on us while they faded, with nothing on us for 1.5 s, the next touch was told
  0.77-0.89 s after the birth 21 times in the 60 looked at, before it 5 times (0.62-0.74 s). **It can be aimed at:** where the nearest mob in the
  throw's band still faded when the game took the key, it was the one hit 45 times of 52 (seen by eye on 11:
  `F:\dev\maple-corpus\work\simulator-plan\s5\fading_mobs_hit.png`) - by a star that came when the fade was over. The two whose star would have come before
  0.7 s of its life hit nobody. So a star is given to a fading mob, and does nothing to it if it comes too early.
- A mob that was already there when we arrive is drawn at once (HC `Mob.cpp:103-112`; our footage agrees: "there at
  entry" births are not faint).
- It starts **on** its spawn point (measured: E1), in the stance the server sends; if we control it, it decides at
  once (C2). **Measured:** many move while still fading - of 612 spawns, 53 had walked 20-105 px and 50 had hopped
  35-50 px straight up by their first sighting (the fit sees a fading mob from ~0.14 opacity on, ~0.12 s in); a
  Bubbling landing from that hop is squashed, and the fit can read the squash as `die1_2` (PLAN-tracker.md "Step 3b,
  try 3": the mob tracker no longer takes a die pose with the opacity rising as a death).
- CO sends new spawns with the appear effect -2 and existing ones with -1 (`tools/PacketCreator.java:1432-1442`).
- **`summonType`: no rule found reads it** (question 6).

### E4. The first spawn on an empty map
- When a map is loaded (the first player of the channel enters it), every spawn point that may spawn does so at
  once: the map starts **full** (`MapleMap.java:3013-3021`; `mobTime` -1 points too). After that only E2 applies,
  and E2 is skipped while nobody is on the map, so a map left empty stays as it was left.
- Ours: FakeMobs respawn at their own spawn 6-9 s after death (`test_brain_v2.py:472`) - **differs** (the rule:
  at the next ~7.1 s round, at a random free point with no mob of its own kind within 100 px, up to the map's
  capacity; the model of it: `tools/brain/mv_b_model.py`).

---

## F. Our attacks

### F1. From the key press to the swing
- **HC:** an attack starts only when no attack is running, we are not on a rope / ladder or sitting, and a
  weapon is equipped. Holding the attack key starts the next one on the first tick after the last animation
  ends (`Stage.cpp:159-174`, `Combat.cpp:78-96`, `Player.cpp:230-233`). While it runs we cannot turn, walk-push,
  jump or start another (A5).
- **Which animation:** a plain attack picks at random from the weapon's attack type list. For a **spear**
  (attack type 2): `stabT1` or `swingP1`; lying down: `proneStab` (`Character/Look/CharLook.cpp:450-510`). HC's
  list is shorter than the weapon data: CW's `Afterimage\spear.img` also has `stabT2`, `swingP2`, `swingT2` and
  the finishers `stabTF`, `swingPF`. **MW: a plain attack swings 60 % and stabs 40 %** (sword, axe, blunt, spear,
  polearm, dagger; a bow always swings, a crossbow 50 / 50); Power Strike, Slash Blast and Final Attack's extra hit
  the same. Which swing or stab stance within each half: **NOT FOUND** (question 9). MW names the Final Attack
  stances "full sweep" (144 px) and "deep thrust" (124 px) = `swingPF`, `stabTF` by their reach (F3).
- **The swing's length:** the stance's frame delays (CW `Character\00002000.img`: `stabT1` / `stabT2` 300 + 100 +
  350 = **750 ms**, `swingP1` / `swingP2` / `swingT2` 300 + 150 + 350 = **800 ms**, `stabTF` / `swingPF` 100 + 200
  x 3 = 700 ms, `proneStab` 300 + 400 = 700 ms), played faster or slower by the attack speed.
  - **The rule (MW, "confirmed"): each frame lasts trunc(its delay x (10 + tier) / 16)**, tier = the weapon's
    `attackSpeed` + the Booster's change (a matching Booster = 2 tiers faster), held to 0..10; the length = the
    sum. The time MW shows players = that rounded up to 30 ms ("a model"). **This is `brain/reach.py`'s factor**,
    which neither v83 source has: question 10 is settled - ours is the rule. Its table, an ordinary attack by
    tier: 4 720 ms, 5 750, 6 810, 7 870, **8 900** (the live polearm swing ends 0.89-0.92 s), 9 960; a spear's stab
    at 4 660, 6 750, 7 810. From the stance delays above at tier 6: swing 800, stab 750 ms; at 4: 700 / 656 (MW's
    rounded 720 / 660). Spear 6-7, polearm 7-8 by weapon (MW).
  - **HC's factor (v83, replaced):** the animation advances by 8 ms x (1.7 - attackSpeed / 10) per tick, attackSpeed = the
    weapon's `attackSpeed` + the booster's change, i.e. **length = delays / (1.7 - attackSpeed / 10)**
    (`Char.cpp:147-152`, `Player.cpp:191-204`). At attackSpeed 6: / 1.1 -> stab 682 ms, swing 727 ms; at 4: / 1.3
    -> 577 / 615 ms.
  - **`brain/reach.py`'s factor, (10 + attackSpeed) / 16:** at 6: x 1.0 -> 750 / 800 ms; at 4: x 0.875 -> 656 /
    700 ms. **This formula is in neither HC nor CO** (CO never computes a swing length). The two cross near
    attackSpeed 8 (a polearm's usual: 900 ms ours, 889 ms HC - the live swing ends of 0.89-0.92 s fit both) and
    part below it: at a spear's 6 they are 68-73 ms apart (table 3, question 10). MW's formula is ours.
  - **Observed (2026-11-28, PLAN-tracker step 6b; a held key, casts by their MP step):** Power Strike on a polearm
    at attackSpeed 8: **0.836 s** a cast over a 13.07 s hold (16 casts); Slash Blast **0.894 s** (13 casts); Lucky
    Seven on a claw at 3: **0.664 s** (15 casts), with Claw Booster lv 1 **0.596 s** (14 casts). Both polearm skills
    mix stabs and swings (our pose, frame by frame). Power Strike held starts again sooner than even its stab (842 ms
    frame-exact): the rule's stance length does not give a held skill's rhythm. **Claw Booster lv 1 made Lucky Seven
    1 tier faster** (tier 3 -> 2: 648 / 660 -> 599 / 600 ms), not the 2 its Skill.img text and meowdb say. The MP
    step trails the press by 0.15-0.24 s and jitters by ~0.3 s, so one gap cannot decide frame-exact against rounded:
    not decided by the footage. **The user (2026-11-28): close enough - the rule from the files is used** (a Booster
    = its Skill.img change; the swing = the longest stance x (10 + tier) / 16); not checked further. meowdb's Lucky
    Seven (docs/meowdb.md 4: 660 ms on a tier-3 claw, 570 with Booster = 2 tiers) against ours: 0.664 s without (fits),
    0.596 s with (26 ms over its 570, 4 ms off tier 2's 600); the line fitted through every cast gives 0.660 / 0.582
    (12 ms over 570, 18 under 600; ~6-10 ms uncertainty each) - 14 casts cannot tell 1 tier from 2. A 60 s Booster hold
    (~100 casts, < 1 ms) would; not wanted (the user, 2026-11-28: "stay with close enough") - the files' 2 tiers stand. Weapon ids: Classic World names 1442004 "Mithril Pole Arm" (v83: 1442001, in CW "Iron Ball").
  - **Observed (2026-11-29, PLAN-tracker step 5b; the assassin, two captures):** **a key pressed inside a swing and
    still down when it ends casts then** (a press 0.637 s after a Lucky Seven cast, let go 0.12 s later: an MP step
    0.15 s after it) - the hold of HC's first bullet, for a press as for a held key. **A buff's own action** (Haste,
    Claw Booster: Skill.img `action` alert2, `Character\00002000.img` 3 x 200 ms) **fits the rule at the weapon's own
    tier, 486 ms at 3**, also with Claw Booster running (a press 0.472 s after Haste did not cast; the boosted 411 ms
    would have let it) - the Booster speeds the attacks, not the buff's action (the cases bracket it only to 0.472-0.539
    s; HC paces a skill's action by the attack speed, `Char.cpp:247-253`). With Claw Booster running Lucky Seven's
    held casts come every <= 0.578 s (4 in a 1.73 s hold) - the boosted rule's 549 ms fits; its time (Skill.img 100 s at
    level 1) is not confirmed by the footage (the user rebuffed after 67-161 s).
  - **With too few MP or stars nothing happens** (HC `Gameplay/Combat/Skill.cpp:291, 305`, `RegularAttack.cpp:71`: a skill is refused with a message, no swing, when the MP or
    the stars left are fewer than it costs; so is a plain throw with no star). Not checked on footage. Claw Mastery's `prop` (15 % at level 11) is the client's
    "chance to retrieve used throwing stars"; in the simulator each star comes back so often. A stack holds `slotMax` (500 to 1,000); how many he carries is
    in no file.
  - **A cast's MP are gone 0 to 0.22 s after the game has taken its key - measured** (PLAN-simulator step 7e; `F:\dev\maple-corpus\work\movement-plan\S2`; the key + the recording's own delay from a jump key to
    the picture): as likely early as late. The mean / 5 / 95 % of M1, M2, M3 and JJ2 (1,123 casts by a press): 0.110 / 0.010 / 0.215 s; checked on REF, N5, K1, K2, K3 and K4 (5,807 casts): 0.101 to 0.107 / -0.005
    to 0.005 / 0.212 to 0.218. One cast says nothing of the next (r -0.12 to 0.14). About 1 fall in 100 comes later still: not played.
  - **When a held throw casts again - measured** (PLAN-simulator step 5; six recordings, the MP step after the swing's end with the key still down): as
    late after the end as after a fresh press - Ant Tunnel IV 0.197 s (61) against 0.195 (913); so the swing began `lag` after the hand and ends so. In
    the AIR too: 13 of 13 swings that ended before the landing with the key down cast before it. (Replaced: only on the ground, with no lag.)
- Fields: `assets/mcw/attacks.json` `stance_ms`, `items` (weapon id -> type, `attackSpeed`); skill 1301002 Spear
  Booster `x` = -2.
- Ours: `brain/reach.py:94` - **same** as MW (the per-frame truncation and the 30 ms display rounding aside);
  differs from HC.

### F2. When in the swing the hit lands
- **HC:** the targets and their damage are decided **at the press** (from the positions at that tick); the
  result is shown - damage number, hit sound, knockback or death - after a delay = **the sum of the stance's
  frame delays before the frame at which the weapon's trail picture starts**, divided by the speed factor
  (`Char.cpp:154-161`, `CharLook.cpp:589-604`, `Character/Look/Afterimage.cpp:45-54`, `Combat.cpp:356-381`).
  For the spear the trail starts at frame 2 (`stabT1`, `stabT2`, `swingP1`, `swingP2`, `swingT2`), frame 3
  (`stabTF`, `swingPF`), frame 1 (`proneStab`): **400 ms for a stab, 450 ms for a swing, 500 ms for a finisher,
  300 ms lying down** at factor 1; with HC's factor at attackSpeed 6: 364 / 409 / 455 / 273 ms.
- CO: the attack packet carries a per-target delay which the server uses to delay the drop (H1); it does not
  compute it.
- **Observed, a throw (2026-11-29, PLAN-tracker step 5b; Lucky Seven on a claw at tier 3, two Ant Tunnel IV
  captures, the key-down to the mob's reaction against the mob's feet in front of ours at the key-down):** the hit
  pose begins **0.353 s + 1.305 ms a px** (n 61), the die pose **0.473 s + 1.400 ms a px** (n 244), both within
  +-0.11 s - the star flies at ~720-770 px/s; **the HP meter appears 0.215-0.80 s after the key-down at any distance**
  (n 55, no trend): the server's answer, so far out the meter shows before the star lands. The mobs hit stood 5-430
  px in front (Lucky Seven 200 + Keen Eyes 15's 200), their feet 55 px above to 90 px below ours (a jump shot's feet
  are in the air). `config.Events` `flight`, `reach`.
- **The star's clock is the game's, not the hand's - measured** (PLAN-simulator step 5; `tools/sim/s5_gate.py stars`; 12 recordings, 6,192 reactions of a target
  known). Counted from when the game takes the key (the key + the recording's own lag to its picture, 13-81 ms), the first star is at its mob after **0.57 x
  the swing + 1.3-1.4 ms a px**, and the mob falls at the second, **0.12 s later**. The medians, recorded less this rule: Beeperz +0.000 s (flinch) and +0.003
  (death), Neuralz -0.003 and +0.001, JenkinsJob2 +0.012 and +0.005; on the five recordings it was never read from (K2, K3, M3, the bot's hunts 1 and 2) +0.004
  and +0.013, +0.001 and +0.002. Without the lag two recordings of one swing disagree by 65 ms. (MW's 262-327 ms + 1.5 ms a px from 30 px on is 50-90 ms
  earlier: not taken.)
- **When a mob's HP meter shows a cast - measured** (PLAN-simulator, the repair 7b; `tools/sim/s7b_meter.py`; the engine: `World._tell`). ONE step for both stars, counted from when the game takes
  the key: median 0.484 s, quartiles 0.444 and 0.548 (227 casts on K4, N5, M2), the same at every distance (-0.01 ms a px) and swing: the server's answer, not the star. So at 0-80 px it comes
  0.07 s after the mob's hit pose, at 320-450 px 0.37 s before it. In the simulator evenly drawn from 0.39 to 0.60 s. Checked on nine other recordings: median 0.504 (403 casts), by recording
  0.492-0.531. **A cast that kills shows no step of its own:** 785 of 794, and 3,741 of 3,752 on the other nine; the meter stays as it was and goes when the mob falls. **Two casts in the air at one
  mob** tell each its own: 212 and 215 of 220 pairs that left it alive. (Replaced: what each star left, when it landed.)
  **How often the tracker never reads such a step: 18 of 2,524 casts = 0.7 %** (the mob told all through and alive; both hunts on The Murky Swamp II 4 of 868, three on Henesys Hunting Ground II and one on Ant
  Tunnel IV 6 of 582, eight recordings; JJ2 apart, 7-8 %, NOT FOUND why; `docs/plans/simulator/step-7-unnoticed-hits.md`). The repair 7b had 6.2 % of 1,344: it took no step before 0.30 s for one, and 2.5 to 3.5 % of
  them come 0.20 to 0.30 s after the take; and it kept casts whose mob was itself not told (nothing read at 5 to 20 % of those), which is counted apart: `data/mob_holes.json`.
- Ours: `brain/reach.py:27` `SWING_LAND_S 0.45` - **same** as a swing at factor 1 (a stab lands 50 ms earlier).
  That the targets are fixed at the press, not at the landing: **missing** in FakeMobs
  (`test_brain_v2.py:490-499` tests reach at the landing time).

### F3. Which mobs an attack hits
- **The box:** the weapon type's box for the stance, from `Afterimage\<type>.img\<weapon level / 10>\<stance>`
  `lt`, `rb`, relative to our feet, mirrored when we face right (`Afterimage.cpp:28-41`, `Combat.cpp:111-132`).
  Spear, level tier 0 (all 11 tiers were not compared here), facing left, (left, top) - (right, bottom):

  | Stance | lt | rb | Reach ahead | Above / below feet |
  |---|---|---|---|---|
  | stabT1 | -130, -33 | -36, -4 | 36..130 px | 33 up .. 4 up |
  | stabT2 | -111, -46 | -24, 0 | 24..111 | 46 up .. 0 |
  | stabTF | -124, -34 | -10, -1 | 10..124 | 34 up .. 1 up |
  | swingP1 | -133, -120 | -51, 24 | 51..133 | 120 up .. 24 down |
  | swingP2 | -116, -122 | -47, 20 | 47..116 | 122 up .. 20 down |
  | swingPF | -144, -123 | -67, 23 | 67..144 | 123 up .. 23 down |
  | swingT2 | -120, -125 | -52, 20 | 52..120 | 125 up .. 20 down |
  | proneStab | -113, -17 | -23, 11 | 23..113 | 17 up .. 11 down |

  Note the box does not start at our body: a mob closer than the box's near edge is outside it unless its own
  body box reaches in.
  **MW's weapon-reach page gives the same far edges** (from "the game's own data"): overhead swing 133, side
  swing 120, short swing 116, thrust 1 130, thrust 2 111, crouched 113, Final Attack's full sweep 144 and deep
  thrust 124 - our client's boxes to the pixel. Its reach for every other weapon family: `docs/meowdb.md` section 5.
- **A mob is in reach** when its current frame's body box (`lt` / `rb` at its position) overlaps the attack box,
  and it is alive (not dying) (`Mob.cpp:596-605`).
- **How many:** the mobs in reach are sorted by the distance from our feet to theirs and the closest N are hit;
  N = 1 for a plain attack, the skill's `mobCount` otherwise (`Combat.cpp:168-210`,
  `RegularAttack.cpp:29-39`, `Skill.cpp:176-249`). A skill with its own `lt` / `rb` uses that box instead; a
  skill's `range` (percent) scales the box's **far** edge (`Combat.cpp:113`, `Data/SkillData.cpp:65`).
- CO checks only that the number of mobs is not above the skill's `mobCount` and that each mob is within a
  generous distance (squared distance 200,000 = 447 px for a plain attack) (`AbstractDealDamageHandler.java:
  180-253`).
- Ours: `brain/reach.py:43-70, 99` builds the boxes from the same data against the mob's body box - **same**;
  targeting is "strict closest" (memory, session 8) - **same** as the closest-N rule.
- **A claw's throw at close range (MEASURED on our footage, 2026-12-13:** the capture `20261213_101643_2#0`, 229
  casts of Lucky Seven by JenkinsJob2 at level 14; `tools/brain/close_*.py`, the tables and sheets in
  `F:\dev\maple-corpus\work\utility-plan\step2b1\`; PLAN-utility "2b-1, measured"**):**
  - **The punch zone:** a cast FROM THE GROUND with a mob's centre close in front of our x punches instead of
    throwing - no star, no MP, one damage number 0.34-0.38 s after the key-down. Punches reach a centre of 87 px in
    front (the nearest throw that hit: 74 px - both happen between) and 11 px BEHIND us while the mob's body is over
    ours. The facts: `game.punch_px` 87, `game.punch_back_px` 11. **Replaced:** 65 px (the user, 2026-11-28; meowdb),
    kept beside the fact as its rule.
  - **The zone on ten other recordings** (PLAN-simulator step 5, `tools/sim/s5_close.py`; every press from the ground with no jump key near it): with a mob's middle from 10 px behind
    to 89 in front 32 of 34 were punches; from 90 to 109 6 of 17, beyond 0 of 20.
  - **The punch in the engine** (PLAN-simulator step 5): its number comes when the client's stab does, 350 of 800 ms into the swing after the game has taken
    the key (0.33 s at this claw's 0.75 s: the numbers above less the recording's lag), and reaches a body that is 15 to 30 px over our feet, the client's box of
    a claw's stab (`attacks.json` swordOL `stabO1`, 84 px out). Its damage: F4.
  - **The near end of a throw:** a mob whose centre is behind our x when the star is let go is not hit by a throw to
    that side, however far its body reaches past us (0 of 10 casts; MP spent, nothing drawn).
  - **A jump-shot at a mob within 60 px** (edge) flies over it or hits with no clean line on one variable (the
    table: PLAN-utility "2b-1, measured"); beyond 60 px every jump-shot hit (49 of 49). Explained by the band
    below: 48 of the capture's 54 dry casts at a mob that close.
- **Which mob a claw's throw takes: the band (MEASURED on our footage, 2026-12-13; approved by the user the same
  day; PLAN-utility "2b-0, measured"; `tools/brain/star_*.py`, outputs in
  `F:\dev\maple-corpus\work\utility-plan\step2b0\`).** The fact `us.throw_band`.
  - **Ours, first:** on the capture `20261213_101643_2#0` (120 hits, 74 dry casts - MP spent, no number), the five
    captures' stored pairs (1,371 hits) and the bot's four runs with frames (361 hits, 207 dry casts), a throw
    takes a live mob whose BODY BOX overlaps a band in front of us: it begins 65 px in front of our x, its centre
    line is 28 px above our feet, its half height is 12.25 px at the start and grows 1 px per 4 px forward, and it
    ends at the reach R (`us.throw_px`: 200 + Keen Eyes' range; at R 300 the band's top is 99 px above our feet
    and its bottom 43 px below, at 400: 124 / 68). It explains 66 of the capture's 74 dry casts and 161 of the
    bot's 207 and keeps 112 of 120 and 323 of 361 hits (the stored pairs: 1,311 of 1,371).
  - **The moment:** the band is taken from our x and our feet where the game takes the attack key - the key-down +
    the path's lag (`us.takeoff_lag_s`) -, standing or in the air; not at the star's release and not from the floor
    we left (the capture's jump-shots: 100 of 106 hits right at the key-down, 28 at the release). It agrees with
    F2: a cast's targets are fixed at the press. So a jump-shot is not "raised" by the jump up to the release: a
    mob on a platform above is reached by the band's own widening far out, and a low mob close by is under the
    band from the jump's first frames (its bottom edge is 16 px above our feet at 65 px). A jump-shot's rise at
    the attack key = the jump's curve at the chord's offset (the same lag on both keys; checked on six captures:
    a median error of +0.1..+1.0 px, PLAN-utility "2b-0, the build, again").
  - **meowdb, second (`docs/meowdb.md` section 5b):** the numbers are its page's - the target search begins 65 px
    ahead, 28 px above the feet, in 20 px steps, 1 px wider up and down per 4 px forward; a target's body must
    overlap a step. The page does not call it the hit area and says nothing of a jump, of where the 65 px is
    measured from, or of a mob nearer than 65 px. Ours: the 12.25 px start (its arithmetic: 96 px at 400 less 335 /
    4), continuous in place of the steps (our casts do not tell them apart), the moment. A free fit on our casts
    was no better on any graded part: the 65-70 px start holds (it is what explains the close dry casts); the
    centre, the start's height and the widening are not contradicted and not confirmed.
  - **Replaced, and kept as the tracker's:** the rectangle (the fact `us.throw_box`; PLAN-motor E7, step 5b's
    measure) - a mob's body inside 0..R in front, its feet 75 px above to 110 px below ours at the star's
    release. It calls the hits hits (117 of 120; M1b: 1,369 of 1,392) but explains 18 of the capture's 74 dry
    casts, none of the 54 at a mob within 60 px. `track/events.py` still credits a hit with it (the band at one
    fixed moment holds fewer of the stored hits); the brain is offered shots by the band.
  - **A mob our earlier cast has killed is passed over, though it still stands there - measured** (PLAN-simulator step 5; `tools/sim/s5_doomed.py`): with
    that mob the nearest in the band and another in it, the next cast went to the other 94 times, to nobody 13 times, to the doomed one twice (K2, K3, M3); on
    the nine tapes the engine is graded on 113, 22 and 2. The damage is settled at the key (F2) and the server's answer is there before the next cast.
  - **Of several the nearest by its centre** is right in 85 % (748 casts on K2, K3, M3) and 91 % (1,018 on seven others); the near edge of its body 86 and
    91 %: where the two differ the edge named the mob hit 13 times against 5. Not settled; the centre is kept (`tools/sim/s5_which.py`).
  - **The mob's body is the one of the picture it stands in, down to that picture's own bottom - measured** (PLAN-simulator, the repair 7b; `tools/sim/s7b_band.py bodies`; v83 has it for every
    attack: `Mob.cpp:596-605`, "its current frame's body box", above). A Bubbling or a Slime is off the ground for 0.4 s of each 1.05 s of its walk (66 px up, 16 over its feet), a Stirge's body
    ends 20 px over its feet. Casts with one mob alone at the band's upper edge, hit when it was 0-20 px inside / up to 20 px outside: with the standing body 10 of 31 / 0 of 28 on K1, K2, K3, M3
    and 25 of 34 / 7 of 21 on seven others; with its picture's 47 of 48 / 3 of 35 and 37 of 43 / 5 of 23. (Replaced: the standing picture's body, always, and down to its feet.)
  - **A mob below us that a floor hides is not hit - measured** (the same repair; `s7b_band.py hidden`): when the way from our hand (28 px over our feet, the band's centre line) down to the TOP of the
    mob's body goes through any floor, a thin one too - the hay of Henesys Hunting Ground II, the trolley of Line 1. Of 36 such casts on eleven recordings 33 did not hit it; with nothing across 1,817 of
    2,078 did. Where the hand and the way's end lie was asked on two halves of the recordings apart: both say 28 px and the top (17 of 18, 16 of 18). Casts it was not read from: 4 of 4 of the bot on
    Perion Street Corner, 44 of 53 in the live hunts 1, 2, a and b. A floor over the way UP to a mob hides nobody (327 of 366 hit, with nothing across 2,921 of 3,253). v83: NOT FOUND.
  - **NOT explained by either shape (footage asked: `--label star-shape`):** a mob above us on a slope or at a
    lip (the band wrongly holds 20 of the bot's 34 dry casts at a mob 0-75 px above our feet; built as the lip, `us.throw_lip`).
  - Our star never drew "MISS" in the capture (mobs of level 1-11, we 14); the purple "MISS" over our own head is a
    MOB's miss on us.

### F4. The damage range, the mob's defence, hit or miss
**The rule (MW, Classic World; the site's calculator method, `docs/meowdb.md` section 7).** S = the skill's
damage % / 100 (1 for a plain attack); WATK = all weapon attack worn; P / Q = STR / DEX for a spear or polearm; A =
Attack Power from buffs (0 without).
- **Mastery:** M = (the mastery skill's `mastery` / 10 + 0.1) x 0.7, `mastery` held to 0..10 - Classic World's
  1-10 scale (F6): 0.07 with none, 0.14 / 0.42 / 0.77 at Spear Mastery level 1 / 10 / 20.
- **MIN = S x WATK x (0.8 + (P x M x W + Q + 2A) / 100); MAX = S x WATK x (1.0 + (P x W + Q + 2A) / 100)**; a
  hit = S x WATK x (uniform(0.8, 1.0) + (uniform(P x M, P) x W + Q) / 100 + A / 50).
- **W by the action: spear swing 1.5, stab 3.5; polearm swing 3.5, stab 1.5** (with F1's 60 / 40: spear 2.30,
  polearm 2.70 on average). The other weapons' W: `docs/meowdb.md` section 7. A crouched attack: W 1.0, the stat
  part / 300, the base 0.2-0.3.
- **Against the mob, in order:** x 100 / (`PDDamage` + 100); x the element (0 .. 1.5); x the level gap scale (gap
  = mob level - ours: <= 0: 1; 1-9: 1 / (1 + gap^2 x 0.005); >= 10: 1 / (1 + gap x 0.05)); x a critical (1 +
  d; base chance c 5 %, d 20 %, more from Precise Strikes' `crtX`); whole, held to 1..99,999.
- **Our hit chance:** L = max(0, mob level - ours); a = our ACC x 100 / (10 L + 255); f = 0.15 + 0.20 / (1 +
  exp((a - `eva`) / 12)); a hit when a x uniform(1 - f, 1 + f) >= `eva`, so with q = `eva` / a: P(hit) = 1 when q
  <= 1 - f, 0 when q >= 1 + f, else (1 + f - q) / (2f); always a hit when a - `eva` >= 25 + L x (15 + 0.5 x our
  level). A warrior's ACC = floor((1.2 DEX + 2 x level + 0.6 LUK) / 2.5 + 10) + gear + Precise Strikes' `accX`.
- **Checked for a claw's Lucky Seven on our footage** (PLAN-simulator, evidence N; 7,180 stars, 3 characters, `tools/sim/s4_gate.py a`): the
  formula with `PDDamage` as DEF gives the mean hit of every kind within 3 %; W 3.0, M 0.5; Claw Mastery's `x` is Attack Power; a critical's
  chance is 5 % + the gear's `incCRT`, x 1.2; made whole to the NEAREST (cut or up fits far worse: `n_round.py`). The two stars of a cast draw
  damage and critical apart. A mob dies when the sum reaches maxHP and falls at the second star's number, also when the first was enough.
- **`fixedDamage`** (Delinquent Rudolph: 25): every star takes exactly that, whoever throws it (footage; three kinds have the field).
- **Checked for a claw's punch** (PLAN-simulator step 5, `tools/sim/s5_punch.py`; the 25 normal numbers of the capture `20261213_101643_2#0`, read by eye:
  `F:\dev\maple-corpus\work\simulator-plan\s5\punches.png`): MW's rule for a ranged weapon used close - W 1.0, the stat part / 300, Attack Power / 150, M by the mastery -
  with the CLAW's weapon attack alone, the stars' left out, and cut to whole: seen 230 in all, calculated 234; none outside. A punch can be critical (2 of 27).
- **A thief's ACC** = floor((1.2 DEX + 2 x level + 0.6 LUK) / 4 + 15) + gear + Nimble Body's `accX` (MW, `docs/meowdb.md`'s appendix). No star of
  the 7,180 missed, and the rule foretells none there; a mob above our level was never thrown at: the level gap's factor and a miss are MW's word only.
- **The points of a thrower** (the user, 2026-12-26): DEX to 5 x floor(level / 5), STR and INT 4, the rest LUK; the four add up to 20 + 5 x level.

**v83 (replaced), kept as the source it was:**
- **Our range (HC):** max = (STR x 5.0 + DEX) x weapon attack / 100; min = (STR x 5.0 x 0.9 x mastery + DEX) x
  weapon attack / 100, mastery = 0.5 + the mastery skill's `mastery` / 100 (`CharStats.cpp:65-137, 192-195`,
  `Character/PassiveBuffs.cpp:64-65`). 5.0 is HC's multiplier for both spear and polearm. A skill multiplies both
  by its `damage` percent (`Skill.cpp:195-196`).
- **CO's check** of what the client reports: max = ceil((STR x multiplier + DEX) / 100 x weapon attack), the
  multiplier 5.0 for a spear and for a polearm (`client/Character.java:792-809`,
  `client/inventory/WeaponType.java:37-40`, `server/ItemInformationProvider.java:618`). CO's weapon list also has
  3.0 for a spear swing and a polearm stab - the well-known split - but assigns every spear the 5.0 type. So
  **both sources ignore the stab / swing split**; the per-stance multiplier is NOT FOUND as a rule in code
  (question 11).
- **The mob's defence and the level difference (HC):** d = max(0, mob level - our level); min' = min x (1 - 0.01
  x d) - `PDDamage` x 0.6; max' = max x (1 - 0.01 x d) - `PDDamage` x 0.5; each at least 1; the damage of a
  line is uniform between them, x 1.5 on a critical, cut at 999,999 (`Mob.cpp:464-482, 529-552`).
- **Hit or miss (HC):** hit chance = our accuracy / ((1.84 + 0.07 x d) x `eva` + 1), at least 1 %; accuracy =
  DEX x 0.8 + LUK x 0.5 + equipment; a miss shows the "MISS" picture and counts as 0 damage
  (`Mob.cpp:453-462`, `CharStats.cpp:85-91`). With `eva` 0 nothing ever misses.
- CO takes every damage line from the client and only compares it with its maximum (`AbstractDealDamageHandler.
  java:833-870`).
- Fields: mob.json info `PDDamage`, `eva`, `level`; our stats and the weapon's attack are not in our data
  (question 12).
- Ours: nothing computes damage - **missing**.

### F5. The damage digits
- **HC:** one number per damage line, created at the press and shown at the landing time (F2). It appears at
  the mob's head position (the frame's `head` point), each further line of the same attack 30 px higher (36 px
  for a critical). It rises 0.25 px/tick = **31 px/s** and fades: fully opaque for 250 ms, then fading to
  nothing over 500 ms - **750 ms in all**. The digits alternate 2 px up / down; a digit is 20-24 px wide in
  HC's table, the first one drawn in the larger set (`Gameplay/Combat/DamageNumber.cpp:26-80, 129-190`,
  `DamageNumber.h:53`, `Combat.cpp:385-401`). Pictures: `Effect/BasicEff.img` `NoRed0/1` (ours on a mob),
  `NoCri0/1` (critical), `NoViolet0/1` (damage on us, starts 60 px above our feet, 10 px left).
- HC's widths are for the normal digit size; our standard setting is the **small** damage numbers (HANDOFF,
  2026-11-21), which HC does not have (question 13).
- Ours: the scene model treats digits as "off the model" pixels; no digit rule - **missing**.

### F6. Skills in the client files (Classic World)
`Skill\100.img.xml` (Warrior) and `Skill\130.img.xml` (Spearman), names from `String\Skill.img.xml`. **Classic
World's skill list is not v83's** (v83: 1001003 Iron Body, 1001004 Power Strike, 1001005 Slash Blast, 1301004
Iron Will, 1301005 Hyper Body; no active Final Attack, no Rush at second job): ids, names and several effects
differ, so HC's and CO's per-skill code does not apply by id (table 3). Values: level 1 / middle / max.

| Id | Name | Kind | MP (HP) cost | Damage % | Mobs | Box | Timing |
|---|---|---|---|---|---|---|---|
| 1000000 | Improved HP Recovery (15) | passive | - | - | - | - | `y` 20 / 34 / 50 |
| 1000001 | Max HP Increase (15) | passive | - | - | - | - | `mhpR` 10 / 17 / 25 % |
| 1000002 | Precise Strikes (15) | passive | - | - | - | - | `accX` 5 / 12 / 20, `crtX` 1 / 3 / 5 |
| 1001000 | Iron Body (20) | buff | 15 | - | - | - | action `alert2` (3 x 200 = 600 ms); lasts 300 / 450 / 600 s; defence +20 / 30 / 40 % |
| 1001001 | Power Strike (20) | attack | 4 / 7 / 12 | 160 / 210 / 260 | 1 | none of its own: the weapon's box (F3) | no action of its own: the plain attack's stance and length (F1, F2) |
| 1001002 | Slash Blast (20) | attack | 6 / 9 / 14 MP + 8 / 11 / 16 HP | 70 / 100 / 130 | 6 | the weapon's box, far edge x `range` 130 / 150 / 150 % | as Power Strike |
| 1300000 | Spear Mastery (20) | passive, spear | - | - | - | - | `mastery` 1 / 5 / 10, `prop` 1 / 11 / 20 % (ignore defence) |
| 1300001 | Polearm Mastery (20) | passive, polearm | - | - | - | - | `mastery` 1 / 5 / 10, `x` 1 / 11 / 20 (speed) |
| 1301000 | Final Attack: Spear (30) | attack, usable for 60 s after a 25 % roll on attack skills | 8 / 12 / 16 | 260 / 305 / 350 | 1 | none of its own | no action of its own |
| 1301001 | Final Attack: Polearm (30) | same, polearm | 8 / 12 / 16 | 260 / 305 / 350 | 1 | none | none |
| 1301002 | Spear Booster (20) | buff, spear | 30 / 20 / 10 MP + 30 / 20 / 10 HP | - | - | - | action `alert2` 600 ms; lasts 100 / 200 / 300 s; attackSpeed `x` -2 |
| 1301003 | Polearm Booster (20) | buff, polearm | same | - | - | - | same |
| 1301004 | Iron Will (30) | buff | 10 / 17 / 25 | - | - | - | action `alert2` 600 ms; lasts 150 / 225 / 300 s; defence +20 / 35 / 50; `prop` 5 / 20 / 35 % no knockback |
| 1301005 | Rush (20) | attack, moves us | 35 / 25 / 15 | 60 / 69 / 80 | 6 | own: lt (-200, -50) rb (0, 0) at level 1, lt (-220, -50) from level 11; `range` 130 / 150 / 150 % | action `rushT` / `rushO`: 100 + 300 = 400 ms; cooldown `cooltime` 2 s. MW: 450 ms on a tier-8 polearm, 360 at tier 4, 300 with Booster (F1's factor on the 400) |

- Rush in HC: we slide to the last hit mob's x during the attack's delay, stopping at a platform end
  (`Player.cpp:322-330`, `Combat.cpp:239-247`) - HC has it for the fourth-job Rush ids only.
- MP costs are checked by CO against the skill's `mpCon` (`AbstractDealDamageHandler.java:177`).
- **Which key is which:** in the 30-minute capture `q` was pressed 835 times, `e` 130, `w` 30 (HANDOFF). The
  files cannot say what is on a key (question 14).

---

## G. EXP and levels

- **The EXP of a kill (CO):** on death, each player who damaged the mob gets `exp` x (their damage) / (the
  mob's max HP + anything it healed). **A solo player (no party)** gets exactly that share: x (0.8 x own level /
  own level + 0.2) = x 1.0. Killing a mob alone = the full `exp`. The last hit does not matter; a player who
  left the map still "owns" their share and nobody gets it. Then the server's EXP rate and buffs multiply it.
  Source: `server/life/Monster.java:602-690` (`distributeExperience`), `535-546`, `728-758`.
- **In a party (CO):** the party's damage is pooled: pool = `exp` x party damage / max HP. Each member on the map
  gets pool x (0.8 x member level / sum of the members' levels + 0.2 for the member who did the most damage),
  plus a bonus of 5 % x the number of members on top (members > 1). Options limit sharers to within 5 levels of
  the mob or of a damaging member (`Monster.java:548-600`, `config.yaml:293-297`). CO credits a GMS formula page
  for it (`Monster.java:665`).
- **The level table (MW, Classic World):** EXP from level L to L + 1 = (floor(L^2 / 2) + 15) x L for L 1-5;
  with q = floor(L^2 / 3), (q + 19) x q for L 6-50; trunc(the last x 1.0548) for 51-89; trunc(the last x 2.1) for
  90-99 (100 is the cap). E.g. 9: 1,242, 10: 1,716, 20: 20,216, 25: 47,216, 27: 63,666, 30: 95,700, 31: 108,480,
  35: 174,216, 40: 294,216, 50: 709,716, 70: 2,062,925. Every level: `docs/meowdb.md` section 8. With the EXP
  points our HUD reader gives, it turns EXP per hour into the time to a level.
- **The level table (CO) (v83, replaced - it parts from MW's at level 9):** EXP needed to go from level L to L + 1, `constants/game/ExpTable.java:25`:
  1: 15, 2: 34, 3: 57, 4: 92, 5: 135, 6: 372, 7: 560, 8: 840, 9: 1,144, 10: 1,242, 11: 1,573, 12: 2,144, 13:
  2,800, 14: 3,640, 15: 4,700, 16: 5,893, 17: 7,360, 18: 9,144, 19: 11,120, 20: 13,477, 21: 16,268, 22: 19,320,
  23: 22,880, 24: 27,008, 25: 31,477, 26: 36,600, 27: 42,444, 28: 48,720, 29: 55,813, 30: 63,800, **31: 86,784**,
  32: 98,208, 33: 110,932, 34: 124,432, 35: 139,372 (to 200 in the file). Classic World's own table is not in
  our client export (question 15: MW's above).
- **Grinding EXP / hour that players log** (MW; a human yardstick for the benchmark, not a rule): Line 1 <Area 1>
  19K-32K at Lv 27, Ant Tunnel maps 34K-81K, The Cave of Evil Eye III 68K-85K (`docs/meowdb.md` section 8).
- **A level-up fills HP and MP** (seen on REF at 3,509.9 s: 587 -> 1232 HP, 425 -> 1021 MP at once; PLAN-simulator, evidence T). In the simulator his new points go by the user's
  rule (F4: DEX every fifth level, the rest LUK; points given by hand stay and LUK gets the five); skill points are not spent.
- Field: mob.json info `exp` (120 of 128 mobs).
- Ours: memory "EXP is split by damage" - **same**; the HUD's EXP is read, no table - **missing**.

---

## H. Drops

### H1. When a drop appears
- **CO:** the drops are rolled at the killing hit, on the server, and announced with a **delay = the attack's
  per-target delay** that the killer's client sent (so they appear when the killing hit lands, F2)
  (`AbstractDealDamageHandler.java:521, 761`, `MapleMap.java:1275-1301, 1421-1427`). The owner = the player who
  did the most damage, else the killer (`Monster.java:849-850, 978`).
- Each table entry is rolled alone: chance x drop rate out of 1,000,000 (`MapleMap.java:665-669`).

### H2. The flight and where it lands
- **Where (CO):** the k-th drop of a kill (k = 1, 2, 3 ...) lands at the mob's x + 0, +25, -25, +50, -50 ... px
  (40 px steps for an "explosive reward" mob), on the foothold found below the point 85 px above the mob's
  feet, x clamped to the map's limits; if that is outside the map, at the mob's place
  (`MapleMap.java:564-581, 665-698`).
- **The flight (HC):** it starts at the mob's position (4 px up), with 5 px/tick = 625 px/s upward and a
  sideways speed of (landing x - start x) / 48 px/tick, falls by the normal gravity (A4), **spins** 0.2 rad per
  tick, and when it meets the ground it is put exactly on the landing point. On level ground that is ~0.57 s
  (HC's gravity) after it appears. Then it **bobs**: 5 px up and down, one cycle per 251 ticks = 2.0 s
  (`Gameplay/MapleMap/Drop.cpp:22-81`).
- Ours: `perception/drops.py` finds resting and flying drops by picture; no flight model - **missing** (not
  needed by perception; the engine needs it).

### H3. How long it lies
- **CO:** a drop expires **180 s** after it was dropped (`config.yaml:316` `ITEM_EXPIRE_TIME`, "recommended to be
  set up to 3 minutes"), and expired drops are removed by a task that runs **every 10 s** (`config.yaml:322`
  `ITEM_EXPIRE_CHECK`): so each drop goes 180-190 s after it fell, and drops go in rounds 10 s apart
  (`MapleMap.java:865, 920-960`).
- **Next to our footage** (PLAN-loot.md section 13: 40 of 40 drops went 118.5-128.5 s after coming to rest, in
  rounds ~10.1 s apart): the **same mechanism** - a lifetime plus a 10 s sweep - with **120 s** where Cosmic's
  config has 180 s. The 180 is a config value of the emulator, not client code; the user's rule "a drop is
  expected for 2 minutes, at most 130 s" stands.
- **How it goes (HC):** removal type 0 (expired) = fades out in place over 48 ticks = **0.38 s**; type 1 =
  vanishes at once (`Drop.cpp:83-126`). Our footage showed ~1 s (question 16).

### H4. Who may take it, and when that changes
- **CO:** for the first **15 s** only the owner (or the owner's party) may take it; after 15 s anyone. A mob
  with `publicReward` or `explosiveReward` drops free-for-all at once (`server/maps/MapItem.java:123-157`,
  `MapleMap.java:739`). Nobody may take a drop in its **first 400 ms** (`client/Character.java:1983`).
- Classic World (memory "drops are private"): other players' drops are not even shown to us without a party.
  CO has an option in that direction for quest items only (`MapleMap.java:1068-1080`); a fully private drop is
  a Classic World rule v83 code does not have (table 3).

### H5. The pickup: reach, the animation, when a press takes nothing
- **Reach (HC):** with the pickup key held, each tick one drop is taken whose 32 x 32 px box contains our feet:
  the box runs from the drop's position (its top-left; the resting drop is drawn 4 px above its landing point
  and bobs) 32 px right and 32 px down (`Drop.cpp:128-134`, `MapDrops.cpp:109-130`, `Stage.cpp:176-177,
  244-251`). So in HC we must stand **0-32 px to the right of the drop's left edge** - narrower than what our
  footage shows (pickups from within ~50 px). The original client's box: **NOT FOUND** (question 17).
- **The server's side (CO):** refuses when the drop is younger than 400 ms, not ours yet (H4), already taken,
  farther than 800 px sideways or 600 px up / down, or the inventory has no room; a refusal just re-enables our
  actions, nothing shows (`ItemPickupHandler.java:53-61`, `Character.java:1977-2060`).
- **A press that takes nothing** (309 of 679 presses took a drop in the capture): by the rules above = no drop's
  box under our feet at that tick, or one of the server's refusals. Also: no pickup while attacking, climbing or
  sitting (`Stage.cpp:159`).
- **The animation (HC):** removal type 2 (taken by a player) = the drop hops up at 4.5 px/tick = 562 px/s, flies
  toward the taker (sideways speed = half the taker's + (distance - 16) / 48 per tick) and fades over 48 ticks =
  **0.38 s** (`Drop.cpp:83-103, 118-124`). Our footage: a hop toward us ~0.5 s, then a short fade - same shape.
- Ours: `brain` presses the pickup key by sight (`--loot --loot-sight`); no reach rule in code - **missing**.

### H6. A pet's pickup, meso amounts, drop tables
- **Pet (CO):** a summoned pet picks up through the same server checks; mesos need the Meso Magnet equip, items
  the Item Pouch (`net/server/channel/handlers/PetLootHandler.java:44-84`). The removal is shown with type 5
  (flies to the pet). HC has no pet pickup.
- **Meso amount (CO):** a random whole number from the table entry's minimum up to (not including) its maximum,
  x the meso rate (`MapleMap.java:675-688`). **The picture (HC):** below 50 the bronze coin, 50-99 gold, 100-999
  the bundle, 1,000 and more the bag (`MapDrops.cpp:67-72`).
- **Drop tables are server data.** Cosmic keeps them in its database: table `drop_data` (schema
  `src/main/resources/db/tables/009-drop.sql`, rows `src/main/resources/db/data/152-drop-data.sql`, global drops
  `151-global-drop-data.sql`), read by `server/life/MonsterInformationProvider.java`. None copied. They are
  Cosmic's, not Classic World's.

---

## I. Potions and recovery

- **What a potion restores (CO):** from the item's `spec` in `Item.wz`: `hp`, `mp` (points), `hpR`, `mpR`
  (percent of the maximum), `time` for buffs (`server/StatEffect.java:241-245`). Classic World's own are in
  `assets/mcw/equips.json`, `potions` (Red Potion 100 HP, Meat 160, Lemon 150 MP, Blue Potion 200 MP: the steps seen on our footage); which are on
  the keys: a profile's `[potions]`. Improved HP Recovery (1000000) "boosts HP recovery from items" by its `y` - the formula is
  NOT FOUND.
- **What a pet gives - measured** (PLAN-simulator step 7e; Beeperz, the bot's hunts of 2026-12-26 and 27, the HUD's numbers and the hotkey bar's counts): **HP: one potion after every touch, a hit OR a MISS, that finds
  him under the share set in the game's menu** - 188 of 188 touches under 60 %, 0 of 88 over it (the 52-minute hunt on The Murky Swamp II, its MISSes read by eye); 70 % in the hunts before it, on Line 1, the
  Swamp and Ant Tunnel IV (the highest that drank 0.695, the lowest that did not 0.70). It comes with the hit's own number: 270 of 277 in one look, the others 0.2 s later. Nothing else makes it drink: not a
  buff's HP cost, not time. **MP: one potion 0.30 to 0.63 s after a cast that the game has taken and that leaves him under its share** (50 %: 324 drinks in three hunts; the key -> its step 0.34 / 0.52 / 0.66 s
  at 5 / 50 / 95 %). Used by: `neuro/sim/world.py` `_pet_looks`; the shares and the items: the profile's `[pet]` `seen`.
- **A pet's hunger** (PLAN-utility step 5c; Beeperz's Black Kitty). **Under fullness 30 it looks sad until it is fed, but only while it stands:** the client's `hungry` pose; walking and jumping it looks as
  always (the user, 2026-12-29; seen on `20261229_174959_card`, fullness 30 -> 14: sad on 84 of 288 looks, 28 s without one at most). **At 0 it disappears** (the user, the same day, in the game; v83's 5 is
  replaced). **One point goes every 37.5 s of play, every 75 s AFK** (the user; the pet menu filmed: 38.8 and 74.3 s, two bot hunts 40.5 and 40.6): from 100 to 30 it is 44 minutes of play, from 30 to 0
  19. **Its food:** the client's file gives +30 (`assets/mcw/slots/pack.json`, Pet Food); the count on the hotkey bar falls 0.42 to 0.83 s after the key (13 of the user's), and presses that follow faster
  than that are not all taken (10 in 1.9 s: 3 foods). That it stops at 100 and that food at 100 costs closeness is v83's and meowdb's, not checked. Used by: `neuro/perception/pet.py`,
  `neuro/brain/utility/feed.py`.
- **Natural recovery:** it is computed by the client, which reports "I healed N" to the server; CO only limits
  it: not more often than every 1.5 s, and HP at most 77 x the map's `recovery` x 1.5 per report
  (`net/server/channel/handlers/HealOvertimeHandler.java:46-72`). HC does not implement it.
  **Measured** (PLAN-simulator, evidence T, `tools/sim/t_regen.py`, `t_still.py`; levels 13 to 34 alike): **MP +3 every 10.02 s, always** (1,701 beats on
  16 captures: walking, throwing, on a rope); **HP +10 every 10 s of standing still on the ground** (the first 10.5 s after the last step: N5 seven in a row),
  never on a rope (0 in 1,505 s); a throw begins the ten seconds anew (one stand of K4, one of JenkinsJob2). Sitting on a chair +50 HP every 10 s (one sitting
  of 50 s). With Improved HP Recovery: NOT FOUND.
- **Recovery** (skill 1001): the client's text: 24 / 48 / 72 HP in 30 s, its `x` 4 / 8 / 12: `x` HP every 5 s (CO `client/Character.java:4493`, 5,000 ms). Not checked
  on footage.
- **What a buff costs is asked for twice.** At the key: the MP it costs, and more HP than it costs (HC `Gameplay/Combat/Skill.cpp:288-292`). At the step, when the cost is taken: a dead
  character casts nothing (CO `net/server/channel/handlers/SpecialMoveHandler.java:135`), and a cost that would leave 0 HP or less, or less than 0 MP, is refused: nothing is paid and no
  buff comes (CO `client/Character.java:8962-8975`, `server/StatEffect.java:969-972`); its cooldown has begun all the same (`SpecialMoveHandler.java:83-93`). An attack whose MP are gone
  by then pays nothing and still hits (`AbstractDealDamageHandler.java:176-191`). Not seen on our footage. Used by: `neuro/sim/world.py` `_buffed`, `_hidden`, `_pay`.
- **What was begun before a death gives and takes nothing after it.** A death cancels every buff (CO `client/Character.java:7449-7461`, once more at the new start `:7571`), and Recovery's beat
  is stopped with its buff (`:3764-3768`; a beat that finds no such buff ends itself, `:4505-4516`). A dead character's potion is refused (`net/server/channel/handlers/UseItemHandler.java:46-49`,
  before one is taken from the stack), his pet's too (`client/processor/action/PetAutopotProcessor.java:84-87`), and his attack: it costs no MP and hits nobody (`AbstractDealDamageHandler.java:182`,
  `:212-214`; the star itself CO takes from the stack before it asks, `RangedAttackHandler.java:194`: the simulator does not). An attack taken before the death has done its damage in v83 at
  that moment: in the simulator its stars fly on and hit. What a request does that is still on its way when he has started again, and whether the ten seconds of standing still begin anew
  then: **NOT FOUND** (the simulator: nothing, and anew). Not seen on our footage. Used by: `neuro/sim/world.py` `_died`.
- Field: map.json info `recovery` (2 maps, 2.0).
- Ours: `config.py:62-63` drink at HP < 50 %, MP < 10 % - a policy, not a rule.

---

## J. The camera

- **MEASURED (2026-12-24, PLAN-movement MV-2; `tools/nav/camera_rule.py`; the rule as code: `neuro/nav/camera.py`; it answers question 20):** the
  camera wants our feet at **x 684, y 519 of the 1366 x 768 window** and every 0.030 s goes **a 28th of the way there in whole px, rounded towards 0**,
  so with less than 28 px left it stays: our feet rest at x 656 or 712 and y 491 or 547, by the side we came from (the commonest resting places on
  all seven captures, five maps). It never shows beyond the map's `vrBounds`. Read off REF's first half; run along the feet of seven captures it is
  0-6 px off the real camera in the middle, 5-17 px at p90, on each axis. (HC, replaced: below - centred on our feet, 0.51-0.91 s, a 5 px dead zone.)
- **A map narrower than the window stands in its middle - MEASURED (2026-12-27, PLAN-simulator step 8):** on Dungeon, Southern Forest III (800 px between
  `VRLeft` and `VRRight`) the picture's left edge is 283 px left of `VRLeft` = (1366 - 800) / 2 in 12 of 12 frames of the capture of 2026-11-19, wherever we
  stood (the simulator's scenery found in the frame, score 0.90-1.00). HC's pin to the left edge, below, is replaced. 24 of our 243 maps with a scene are so
  narrow. One is lower than the window (Cabin of the Forsaken, 749 px): the same is assumed there, not seen. `neuro/nav/camera.py` still pins; the simulator
  hands it the wider edges (`neuro/sim/rules.py` `shown`).
- **HC:** the camera's target puts our feet at the centre of the view on both axes. Each tick, per axis, if the
  camera is 5 px or more off its target it moves by (distance) x 12 / (view size in px): a smooth chase with a
  time constant of view / 12 ticks - 1024 px wide: 85 ticks = 0.68 s; **1366 wide: 114 ticks = 0.91 s; 768
  high: 64 ticks = 0.51 s**. Within 5 px it does not move (a dead zone). On entering a map the camera is put on
  the target at once (`Gameplay/Camera.cpp:33-83`, `Stage.cpp:99-108, 157`).
- **Where it stops:** the view never shows beyond the map's `VRLeft / VRTop / VRRight / VRBottom`; a map without
  them uses the foothold limits of A9 (left + 25, right - 25, top - 300, bottom + 100). If the map is narrower
  (or lower) than the view, the camera is pinned to the left (top) bound (`Camera.cpp:56-64, 85-89`,
  `MapInfo.cpp:22-35`).
- So "what the screen shows" = a 1366 x 768 window centred on our feet, clamped to the VR bounds, lagging our
  motion by the chase above. **HC's centring and its 12 / view-size speed are its author's numbers** for an 800 or
  1024 px client; the original client's vertical offset of the character and its follow speed: **NOT FOUND**
  (question 20).
- Fields: map.json `vrBounds` (356 of 364 maps), info `VRLeft/Top/Right/Bottom`.
- Ours: `neuro/scene.py` finds the camera from the picture each frame (exact to the pixel) and uses
  `vrBounds` only for the rendered area (`scene.py:35, 98-100`) - the follow rule is **missing** (not needed by
  perception; the engine and the viewer need it).
- **How the scenery is drawn over that view** (for the viewer): **HC** places a background at
  `rx x (centre - view) / 100` (our `scene.py` uses the same formula with the client's integer arithmetic), moves a
  back of type 4-7 along the map by `rx / 16` px per 8 ms step (= 7.8 x rx px a second), and reads the map's
  `cloud` flag without drawing anything (`MapBackgrounds.cpp:54-153`, `MapInfo.cpp:41`). On Classic World footage
  the moving backs go at `5 x rx` px a second, their row is rounded differently from a still back's, the `cloud`
  flag means 7 weather cloud pictures drifting over the field, and a back picture with `blend 1` is added to what
  is under it - **measured, not from a source**: PLAN-moving-scenery.md, "What was measured" 2-4 (added 2026-11-21).

---

## K. Clocks

| Clock | Value | Source |
|---|---|---|
| The client's update step | 8 ms (125 per second), drawing interpolated between steps | HC `Constants.h:29`, `MapleStory.cpp:92-109` |
| When a movement key takes effect | **at the game's next step of 30 ms (measured)**: of 3,185 level jumps on eleven recordings each key's delay lies evenly from 15 ms before its recording's own to 15 after (quartiles -8 and +8, p10 and p90 -15 and +14; the parabola's own error in it) | PLAN-simulator, the repair 7b, `tools/sim/s7b_moves.py jumps`; the simulator's `World._works` |
| A mob's decision | every > 1.6 s, at an animation end | HC `Mob.cpp:244-251` |
| A mob's hit stance | 0.248 s | HC `Mob.cpp:244, 565` |
| A new mob's fade-in | **0.82 s (measured)**; HC 0.32 s | PLAN-tracker.md "Step 3b, try 2"; HC `Mob.cpp:162-171` |
| A death at full opacity before it fades | **~0.35 s (measured**, 21 frames p50, 25 p90) | PLAN-tracker.md "Step 3b, try 3" |
| Our time safe from hits | 2 s | HC `Char.cpp:200` |
| No rope grab after leaving one | 1 s | HC `Player.cpp:455-458` |
| A damage number | 0.75 s | HC `DamageNumber.cpp:79, 181-184` |
| Another player's attack shown | 400 ms after its packet | HC `Combat.cpp:270-273` |
| Respawn round | **every ~7.1 s (measured)**; MW 7.56 s; CO 10 s (config) | PLAN-tracker.md "Step 3b"; MW; CO `config.yaml:175` |
| A spawn point free again | 5 s after the death and no mob within 100 px (mobTime 0), or mobTime s after it | MW (CO: the `die1` length, `SpawnPoint.java:89-96`) |
| An attack's length | each frame's delay x (10 + tier) / 16, truncated | MW = `brain/reach.py` (HC: / (1.7 - tier / 10)) |
| Drop expiry | 180 s (config; our footage: 120 s), swept every 10 s | CO `config.yaml:316, 322` |
| A drop is the owner's | 15 s; untouchable its first 0.4 s | CO `MapItem.java:131-133`, `Character.java:1983` |
| Aggro bookkeeping | every 5 s (config) | CO `config.yaml:332` |
| Natural recovery report | at most every 1.5 s | CO `HealOvertimeHandler.java:49` |
| Mob status effects | every 200 ms (config) | CO `config.yaml:329` |

---

## L. Resting, Dark Sight, leaving the game (PLAN-utility step 5, 2026-12-24; all measured on our footage)

- **Where no mob reaches us on a rope:** our body is a line about 55 px tall over our feet; a mob's body box, 78 px more where it hops (C4), is what
  it reaches. Feet 60 px and more under a platform with mobs on it, and out of reach from below: no touch in 946 s of the user's own hanging
  (`tools/brain/rest_s_rule.py grade`; read by `neuro/brain/utility/safe.py`). A flying kind has no limit we have seen.
- **Dark Sight** (skill 4001001; a toggle, "cannot be attacked and cannot attack while hidden"): one press; its MP step 0.17-0.31 s after the key (43 at
  level 8), its icon at the top right 0.5-0.75 s after it. No length in the client's files; seen up to 131 s, ended each time by the first Lucky
  Seven. In the simulator: no touch while it runs; its key again ends it, and a throw, which flies; it starts standing or on a rope. One cast of five took its MP and showed its icon for under 0.25 s. Its Speed stands in the files without its sign: 13 at level 8 is -13. Not
  seen: whether a buff's cast ends it (`tools/brain/rest_s_dark.py`, five casts on K2 and K4).
- **Leaving the game by the keyboard** (three recordings of the user's, `20261224_173555_card`, `_173648_card`, `_173748_card`;
  `tools/brain/rest_exit.py grade`): Esc opens the menu on its first line (readable 0.22-0.23 s after the key), Up goes round to its last ("EXIT GAME"),
  Enter opens the box "Are you sure you want to quit?" (0.07-0.09 s after the key), Enter; the game's window goes 5.3-5.5 s later. With another window
  open Esc may close that one instead: not recorded.

---

# Table 1. Every field -> the rule that reads it

### mob.json `info` (128 mobs; count = mobs having the field)

| Field | Count | Rule |
|---|---|---|
| level | 128 | F4 (level difference in damage and hit chance); G (party EXP ranges); HC name tag colour at +/-10 levels (`Mob.cpp:411-416`) |
| maxHP | 128 | D3, G (the EXP share's denominator) |
| maxMP | 128 | B4 (CO: MP for mob skills / attacks) |
| PADamage | 128 | B1 (touch damage 80-100 % of it) |
| PDDamage | 128 | F4 (defence against our hits) |
| MADamage, MDDamage | 128 | HC loads both; MDDamage in the magic damage formula (`Mob.cpp:466-479`); MADamage: no rule found reads it |
| acc | 128 | HC loads it (`Mob.cpp:42`); no rule found uses it (it belongs to the mob's chance to hit us: B1 NOT FOUND) |
| eva | 128 | F4 (our hit chance) |
| pushed | 128 | D1 (knockback when a hit line >= it) |
| bodyAttack | 127 | B1 (touching hurts) |
| summonType | 127 | no rule found reads it |
| fs | 126 | no rule found reads it |
| exp | 120 | G |
| speed | 107 | C1 |
| undead | 102 | HC and CO load it; no rule of this document uses it |
| hideLevel | 101 | no rule found reads it |
| elemAttr | 80 | CO elemental weakness / resistance (`LifeFactory.java:189`): not for a warrior's plain hits |
| link | 45 | our build: frames borrowed from another mob; neither source needs it |
| hpRecovery, mpRecovery | 27, 24 | no rule found reads it |
| attack | 26 | B4 (CO: `conMP`, `attackAfter`, the animation length); the rest NOT FOUND |
| skill | 18 | B4 (CO mob skills) |
| boss | 16 | CO: boss drop rate, aggro never cleared, HP bar |
| firstAttack | 16 | D2 (CO loads it; auto-aggro option, off) |
| mobType | 15 | no rule found reads it |
| flySpeed | 13 | C1 |
| category | 9 | no rule found reads it |
| hideName | 6 | no rule found reads it |
| invincible | 5 | no rule found reads it |
| revive | 2 | D4 |
| notAttack | 1 | HC loads it (`Mob.cpp:50`), never uses it |
| noFlip | 1 | C6 (never mirrored) |
| default | 1 | a picture node, not a stat |
| damagedByMob, PDRate, MDRate, fixedDamage | 1 each | no rule found reads it (post-v83 fields; CO has `removeAfter`, `dropItemPeriod` below) |
| dropItemPeriod | 1 | CO: a mob that drops items on a timer (`LifeFactory.java:165`) |
| removeAfter | 1 | CO: the mob leaves by itself after this many seconds (`LifeFactory.java:129`) |
| (frames) lt, rb | - | B1, F3 (the body box); (frames) head: F5; delay: C6, D4; framebooks move / jump / fly: C2-C5 |

### map.json

| Field | Rule |
|---|---|
| mobs: id, x, y, footholdId, flip (`f`) | E1, E3 (measured: a flyer appears at `spriteY`) |
| mobs: mobTime | E1 |
| mobs: walkAreaX1 / X2 (`rx0` / `rx1`) | no rule found reads it (C3) |
| mobs: hidden (`hide`) | CO loads it (`MapFactory.java:80`); no spawn rule found uses it |
| mobs: spriteY (`cy`), index | CO loads `cy`; no rule |
| mobs: forcedZPage, forcedZMass, limitedname, useDay, useNight | no rule found reads it (not v83 fields) |
| footholds (x1, y1, x2, y2, prev, next, layer) | A1-A6, A9, C3, H2 |
| footholds: forbidFallDown (17,271), cantThrough (150), piece, groupId | no rule found reads it (A6, question 3) |
| ladderRopes (x, y1, y2, isLadder) | A7 |
| vrBounds / info VRLeft, VRTop, VRRight, VRBottom | J; CO: the map area for drop placement (`MapFactory.java:171`) |
| mobRate / info.mobRate | E2: x the map's capacity (MW; no v83 rule reads it) |
| info.town, isTown | HC loads it; CO: return-map logic. No movement rule |
| info.swim | HC: swimming physics in place of walking (`MapInfo.cpp:45`, `Physics.cpp:125-146`); 0 of our maps have it set |
| info.fly | no rule found reads it (HC flies only when `swim`) |
| info.recovery | I (CO heal limit) |
| info.returnMap, forcedReturn | CO map changes (death, scrolls) |
| info.fieldLimit | HC loads it, CO: which actions are barred (jump skills, potions ...) |
| info.timeLimit | CO: forced return after N seconds |
| info.cloud, bgm, mapMark, hideMinimap | HC: clouds, music, the minimap. No game rule |
| info.MRLeft / MRTop / MRRight / MRBottom, LBBottom | no rule found reads it (not v83 fields) |
| info.limitSpeedAndJump (33 maps) | no rule found reads it - by its name it bears on A1 / A3 (question 21) |
| info.moveLimit, fieldType, fieldLimit2, fieldLimit_tw, version, standAlone, partyStandAlone, quarterView, noMapCmd, AmbientBGM, AmbientBGMv, fieldScript, onFirstUserEnter, onUserEnter, mapDesc, personalShop, hiredMerchant, genReturnMap, syncEffectObjectOnEnter, miniMapOnOff, housing, reviveCurField, noChair, limitUseShop, limitUseTrunk, offSoulAbsorption, noHekatonEffect, blockScriptItem, vanishPet, vanishAndroid, vanishDragon, limitUserEffectField, limitUI | no rule found reads it (scripts, shops and post-v83 flags; `onUserEnter` / `fieldScript` run server scripts in CO) |
| (absent in all our maps) info.fixedMobCapacity, createMobInterval | CO defaults: 500 mobs, 5000 ms (E2) |
| footholds' and VR bounds' extent | E2: W and H of the capacity (MW; which of the two: not said) |
| portals, npcs, miniMap, cover | not rules of this document |

### Physics.img (raw value -> in our units)

| Field | Raw | Ours | Rule |
|---|---|---|---|
| walkForce | 140000 | 1400 px/s^2 | A1 |
| walkSpeed | 125 | 125 px/s | A1 (x (Speed + 20) / 100: 150 px/s at Speed 100, MW), A3 (the jump's sideways cap), A4 |
| walkDrag | 80000 | 800 px/s^2 | A1 |
| slipForce | 60000 | 600 px/s^2 | A2 (named; its use NOT FOUND) |
| slipSpeed | 120 | 120 px/s | A2 (same) |
| floatDrag1 | 100000 | 1000 px/s^2 | A4 (x floatCoefficient = 10 px/s^2 air drag with no key) |
| floatDrag2 | 10000 | 100 px/s^2 | A4 (air control 2 x it; drag at the fall cap) |
| floatCoefficient | 0.01 | 0.01 | A4 |
| swimForce | 120000 | 1200 px/s^2 | no rule found reads it (RU does not cover swimming; HC swims by its own constants) |
| swimSpeed | 140 | 140 px/s | same |
| swimSpeedDec | 0.9 | 0.9 | same |
| flyForce | 120000 | 1200 px/s^2 | no rule found reads it |
| flySpeed | 200 | 200 px/s | no rule found reads it |
| flyJumpDec | 0.35 | 0.35 | no rule found reads it |
| gravityAcc | 2000 | 2000 px/s^2 | A3, A4 |
| fallSpeed | 670 | 670 px/s | A4 |
| jumpSpeed | 555 | 555 px/s | A3, A7 (rope jump = half) |
| maxFriction | 2 | 2 | no rule found reads it (foothold friction; RU sets walkAcc and walkDrag to 1) |
| minFriction | 0.05 | 0.05 | same |

HC reads none of Physics.img (its constants are in `Physics.cpp:22-28` and `Player.cpp:465-483`).

---

# Table 2. Our code against the rules

Here and under every rule "Ours: `tests/old_sim.py`" is the walker brain v2 was tested on (until 2026-12-28 `neuro/nav/sim.py`; it goes with PLAN-utility step 7). What plays by these rules
today is `neuro/nav/body.py` (our body, its numbers in config `Body`) and `neuro/sim/` (the whole game: `rules.py`, `world.py`).

| Ours | Value | The rule | Verdict |
|---|---|---|---|
| `tests/old_sim.py:12` WALK_FORCE / SPEED / DRAG | 1400 / 125 / 800 | A1: MW 150 px/s at Speed 100 (RU 125) | differs (the speed); the speed stat missing |
| `tests/old_sim.py:13` GRAVITY / FALL_SPEED / JUMP_SPEED | 2000 / 670 / 555 | A3, A4 (RU) | same; the jump stat missing |
| `tests/old_sim.py:18-19, 66` JUMP_VX | speed x 155 / 125 at take-off | A3: + 80 % of top speed, capped at the walking speed = 150 px/s with MW's walking | close (155 measured; question 1) |
| `tests/old_sim.py:123` air | sideways speed frozen | A4: air control 200 px/s^2 toward 8.9 px/s, drag 10 px/s^2 | differs |
| `tests/old_sim.py:128-130` landing | speed set to 0 | A5: speed kept, then dragged at 800 | differs |
| `tests/old_sim.py:58-63` drop through | any platform below | A6: only when the next foothold is < 600 px below | differs |
| `tests/old_sim.py:14` CLIMB_SPEED | 125 | A7: measured 128 px/s (one rope); MW 120; HC 125 | same as measured |
| `tests/old_sim.py:15` GRAB_DX | 10 | A7: within 10 px | same |
| `tests/old_sim.py:16-17` ROPE_JUMP_VY / VX | 300 / 125 | A7 (RU): 277.5 / 162.5 | differs |
| `tests/old_sim.py:117` rope grab in the air | up held, not in the first instant of a jump | A7: any tick with up held; no grab for 1 s after leaving a rope | differs |
| `tests/old_sim.py:79-80` slopes | flat rule everywhere | A2 | differs |
| `config.py:102-104` Nav.walk_speed / jump_speed / gravity | 125 / 555 / 2000 | A1 (MW 150), A3, A4 | walk_speed differs; the rest same |
| `config.py:98` Nav.jump_height 70 | measured 60-80 | A3: peak 77 px at 100 % jump | same (within its margin) |
| `config.py:100, 105` Nav.jump_reach 85, jump_vx 155 | measured | A3 with MW's walking: 150 px/s x 0.555 s = 83 px on level ground (RU's 125: 69) | close (question 1) |
| `config.py:110` Nav.climb_speed | 125 | A7 | same |
| `config.py:108, 111-115` rope_grab, grab_body, rope_leap, leap_drop, leap_land | measured | A7 gives the take-off speeds (277.5 up, 162.5 sideways) they follow from | not derived from the rule |
| `brain/moves.py:14-15` WALK, DRAG | 125, 800 | A1 | same |
| `brain/moves.py:16` LAG | 0.1 s | our own pipeline's delay: no game rule | - |
| `perception/world.py:21, 24` gate_x 30 + vmax 160 x time | one cap for all mobs | C1: (speed + 100) x 0.625 px/s per mob (62.5 at speed 0), flyers (flySpeed + 100) x 1.25; D1: knockback up to 125 px/s for 0.25 s (~27 px) | differs: far looser than the rule for walkers |
| `world.py:22-23, 29` gate_y 24, gate_y_air 90, jump_h 140 | - | C4: a jump is 89-98 px high, 0.57-0.63 s | same order |
| `world.py:26` v_half_s 0.6 | - | C2: a decision every > 1.6 s; 1/3 stand, 1/3 each way; always moves after a stand or a hit | rhythm same, odds missing |
| `world.py:38` hit_s | 0.6 s | D1: HC 0.248 s; the `hit1` animation 0.6 s | differs (question 7) |
| `world.py:32-37, 45` lose_s, covered_s, fight_s, offscreen_s, hidden_s | timeouts | no game rule (perception limits); E3: a new mob fades in 0.32 s; D4: a body lasts its `die1` length | - |
| `world.py:39` die_sure | - | D4 | - |
| `brain/reach.py:94` swing length | stance ms x (10 + attackSpeed) / 16 | F1: MW each frame x (10 + tier) / 16, truncated (HC: / (1.7 - attackSpeed / 10)) | same as MW (question 10) |
| `brain/reach.py:27` SWING_LAND_S | 0.45 s | F2: 450 ms swing, 400 ms stab (factor 1) | same for swings |
| `brain/v2/combat.py:73` SWING_MARGIN_S 0.02 | live 0.89-0.92 vs 0.90 (polearm) | F1: at attackSpeed 8 ours gives 900 ms, HC 889 ms | fits both factors: it does not decide between them |
| `brain/v2/combat.py:76` KNOCK_PX | 30 px in a tick | D1: ~27 px over 0.25 s | same |
| `tests/test_brain_v2.py:487` FakeMobs speed | 40 px/s | C1: Bubbling's `speed` -> (speed + 100) x 0.625 | differs |
| `test_brain_v2.py:510` FakeMobs turning | 0.2 % per step, never stand | C2 | differs |
| `test_brain_v2.py:498-501` FakeMobs hit | reach tested at landing, 0.6 s hit, no push, 3 hits to die | F2 (targets fixed at the press), D1 (pushed ~27 px, 0.25 s), D3 (HP) | differs |
| `test_brain_v2.py:515` FakeMobs dying | 0.8 s | D4: the mob's `die1` length | differs |
| `test_brain_v2.py:472` FakeMobs respawn | own spawn, 6-9 s | E1-E2: the next ~7.1 s round at least 5 s after the death, a ready point with no mob within 100 px, up to the map's capacity | differs |
| `config.py:62-63` potions at 50 % / 10 % | policy | I | - |
| the tracker's drop rule (HANDOFF: 2 minutes, 130 s at most) | from footage | H3: lifetime + 10 s sweep (Cosmic 180 s) | same mechanism |
| `gamedata.py:140` "walkAreaX1/X2 = the x range the mob may wander" | a comment | C3: no rule found reads it | unsupported |

---

# Table 3. Questions for the user

**NOT FOUND in any source**
1. **ANSWERED: our values (see "Decided by the user").** The jump's sideways speed. RU: holding a direction adds 80 % of the top walking speed, capped at the
   walking speed (125 px/s at 100 %). Our `Nav.jump_vx` is 155 px/s, fitted on footage. Is the character's speed
   stat above 100 % (shoes, a skill)? If not, the two disagree and the engine needs your call.
2. **Air control:** RU's account says a held direction "accelerates at 200 px/s^2 toward 8.9 px/s". Whether a
   faster speed in the held direction is kept or braked is not in what I could read of the issue.
3. **Dropping through:** which platforms refuse it? Our footholds carry `forbidFallDown` (a fifth of them) and
   `cantThrough`, which no source reads; HC only has "another foothold less than 600 px below".
4. **Our knockback** in the original client (HC: 187.5 px/s away, 437.5 px/s up - its author's numbers?).
5. **Aggro movement and mob attacks:** how a mob that has aggro moves (chases us, turns), when it uses
   `attack1` / a skill, the attack's reach and landing time. HC has the flag and no behaviour (as HISTORY.md
   noted); CO leaves it to the client. This is the largest gap for the engine.
6. **`rx0` / `rx1` (walkAreaX1/X2), `fs`, `summonType`:** no source reads them. HC keeps mobs on their foothold
   chain instead.
7. **The hit pose's length:** HC 0.248 s by a counter vs the `hit1` animation (0.6 s) our tracker uses.
8. **ANSWERED by MW (E2): `mobRate` multiplies the map's capacity.** Stored by CO, read by nothing.
9. **Half ANSWERED by MW (F1): swing 60 % / stab 40 %.** Which attack stance a spear's plain attack plays and with
   what odds (HC: `stabT1` or `swingP1`, 50 / 50; the data has five more) - which stance within each half is open.
10. **ANSWERED: ours, and MW has the same formula (F1).** Before: ours for now, recalculated with tracking. The swing-length factor: HC `/ (1.7 - attackSpeed / 10)` vs our `(10 + attackSpeed) / 16`, which is in
    neither source. The live polearm swing ends (0.89-0.92 s) fit both; with the spear (attackSpeed 6, or 4
    under Booster) they differ by ~70-80 ms. Which is the rule?
11. **ANSWERED by MW (F4): Classic World's own formula** - W spear swing 1.5 / stab 3.5, polearm 3.5 / 1.5, mastery
    M = (`mastery` / 10 + 0.1) x 0.7 on the 1-10 scale. Before: **Spear / polearm damage:** both sources use x 5.0 for every hit; the stab (x 3.0 polearm, x 5.0 spear) /
    swing split exists only as unused constants in CO. And Classic World's `mastery` values (1-10) are not
    v83's (10-60): HC's `0.5 + mastery / 100` would give 0.51-0.60.
12. **Our own stats** (STR, DEX, weapon attack, accuracy, the speed and jump stats, the weapon's id and
    attackSpeed): needed for F4, A1, A3; not in any file.
13. **Small damage numbers:** HC only has the normal size (digit widths 20-24 px, rows 30 px).
14. **Which key is which skill:** `q` (835 presses), `e` (130), `w` (30) against table F6. And the skill levels.
15. **ANSWERED by MW (G).** Classic World's level table (CO's is v83's; they part at level 9).
16. **A drop's fade when it expires:** HC 0.38 s, our footage ~1 s.
17. **The pickup's reach:** HC's box is 0-32 px to the right of the drop's left edge; our footage shows ~50 px
    around.
18. **The potions on your keys** (item ids) - and their `spec` (hp / mp) is not in our export: extending
    `export.ps1` to write it is another small job, if you want it.
19. ~~Natural HP / MP recovery: amounts and period~~ - measured (I).
20. **The camera** in the original client: where the character sits vertically, the follow speed (HC: centred,
    12 / view size per tick, 5 px dead zone).
21. **`limitSpeedAndJump`** (33 maps): no source reads it.
- Also NOT FOUND, smaller: the slope slide's formula (A2); Improved HP Recovery's effect on potions (I). (A
  mob's damage on us and our avoid chance: MW's, B1.)

**Where the sources and our footage disagree (2026-11-25)**
- The respawn round: measured ~7.1 s, MW 7.56 s, CO 10 s. Taken: measured.
- Walking: MW 150 px/s at Speed 100 vs RU / Physics.img 125 and our code's 125 (not a measurement). Taken: MW
  until we measure our own walk.
- Climbing: measured 128 px/s on one rope vs MW 120. Taken: measured.
- MW's spawn page contradicts itself on the player count (extra mobs "past five" / "from the seventh" player).

**Where the sources disagree**
- Walking: RU 125 px/s, 1400 / 800 px/s^2 vs HC 100 px/s with proportional friction. Taken: RU (it is the
  original client and equals our Physics.img); its top speed is now MW's 150 px/s (A1).
- Jump: RU 555 px/s vs HC 562.5; gravity RU 2000 vs HC 2187.5; fall cap RU 670 vs HC none; rope jump RU 277.5 up
  / 162.5 sideways vs HC 375 / 160. Taken: RU.
- **Mobs move by HC's physics** (gravity 2187.5, friction 0.2 x v): there is no original-client source for mob
  movement, so C and D carry HC's approximations. If mob speeds matter to the pixel, that is where a difference
  would show.
- Drop lifetime: CO 180 s (a config value) vs our footage 120 s.

**The source's own design, not v83 client code** (CO, inherited from HeavenMS)
- The respawn target by player count (75 % of the spawn points with one player .. 100 % with six) and the 10 s
  round are CO's config and heuristics - both replaced (E2: MW's capacity, the measured ~7.1 s round).
- The aggro bookkeeping (damage-based leader, the expiry schedule).

**Classic World fields and rules v83 code does not know**
- The whole Warrior / Spearman skill list (F6): ids and effects differ from v83 (Precise Strikes, active Final
  Attack, Rush at second job, Iron Will's id), `mastery` on a 1-10 scale.
- Private drops (other players' drops invisible without a party).
- mob.json: `PDRate`, `MDRate`, `fixedDamage`, `damagedByMob`, `hideLevel`, `category`, `mobType`.
- map.json: `MRLeft..MRBottom`, `LBBottom`, `limitSpeedAndJump`, `fieldLimit2`, the `vanish*` / `limit*` flags,
  spawn fields `forcedZPage`, `forcedZMass`, `limitedname`, `useDay`, `useNight`.
- The export run on 2026-11-21 listed 129 mobs; `assets/mcw` has 128 (not looked into).
