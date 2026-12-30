"""Every tunable in one place. All pixel values are in the normalized 1366x768 game frame."""
import os
from dataclasses import dataclass, field
from pathlib import Path

CORPUS = "F:/dev/maple-corpus"  # WHERE THE RECORDINGS GO: the recording corpus (PLAN-data.md). F: (an SSD) for now,
                                # E: later (the user, 2026-11-18); never C: (this repo's drive is nearly full).
                                # Change it here, or name another folder for one command with the environment
                                # variable MAPLE_CORPUS / `record --corpus DIR` / `corpus.py --corpus DIR`.


def corpus_root() -> Path:
    """The corpus folder: `record` writes into its incoming/, tools/data/corpus.py files recordings into it."""
    return Path(os.environ.get("MAPLE_CORPUS") or CORPUS)


def _game_key(role: str):
    """A game key's default: what the ACTIVE character's profile binds to that role (neuro/profile.py); None
    when it binds nothing there - a command checks the roles it uses (`Keys.unbound`)."""
    def get() -> str | None:
        from .profile import active
        return active().roles().get(role)
    return field(default_factory=get)


ROLES = ("attack", "basic_attack", "jump", "pickup", "hp_potion", "mp_potion")


@dataclass
class Keys:
    """The GAME keys are not set here: they are filled from the active character's profile (profiles/<name>.toml,
    `--character`; PLAN-tracker.md design 9 - the user, 2026-11-27: "Hotkeys should be fully modular"). This file
    keeps only the bot's own keys (F7-F12). The brain reads the six roles below until PLAN-tracker step 9."""
    attack: str = _game_key("attack")               # the main attack: the profile's first `single` skill
    basic_attack: str = _game_key("basic_attack")   # the plain attack, no MP: used while out of MP with no MP
                                                    # potions left (the user)
    jump: str = _game_key("jump")
    pickup: str = _game_key("pickup")               # the profile's `loot`
    hp_potion: str = _game_key("hp_potion")         # the profile's first hp item
    mp_potion: str = _game_key("mp_potion")         # ... first mp item
    start: str = "f7"         # serve: starts a hunt (F1-F12)
    stop: str = "f8"          # serve: stops it
    mark: str = "f9"          # serve, platform mode, no hunt running: marks / unmarks the platform we stand on
    mode: str = "f10"         # serve, no hunt running: next mode (auto -> platform -> auto; path mode later)
    rec_start: str = "f5"     # serve: starts a recording of every frame + the keys, in a hunt or between hunts
    rec_stop: str = "f6"      # serve: ends it; it is then filed into the corpus (runtime/record.py Tape)
    note: str = "f12"         # record: the marker key - "something made me change what I do here" (PLAN-data.md edit 9).
                              # Never sent and never acted on: its presses are in keys.jsonl like every key, the
                              # corpus lists them per map, the user writes one line each in RUN/notes.txt afterwards
    old_attacks: tuple = ("space", "c")   # attack keys of older recordings: only the tools reading recordings use
                                          # these (c = JenkinsJob's plain attack until the user moved it to space,
                                          # 2026-11-28)

    @property
    def swing_keys(self) -> tuple:
        """Every key that means a swing in a recording (tools/combat, tools/play), each once."""
        return tuple(k for k in dict.fromkeys((self.attack, self.basic_attack, *self.old_attacks)) if k)

    def unbound(self, roles=ROLES) -> str | None:
        """None when every one of `roles` has a key, else what to tell the user (Profile.roles() names the rule)."""
        miss = [r for r in roles if not getattr(self, r)]
        if not miss:
            return None
        from .profile import active
        p = active()
        return (f"{p.path or p.name}: nothing is bound for {', '.join(f'`{r}`' for r in miss)} (Profile.roles(): "
                f"attack = the first `single` skill, the basic actions attack / jump / loot, the first hp / mp item)")


@dataclass
class Perception:
    bot_fps: int = 30               # the live bot looks this many times a second (the user, 2026-12-10; --bot-fps;
                                    # runtime/pace.py): a divisor of the game's 60 - only 30 is gated, any other
                                    # is an experiment. Recordings stay at 60; no rule counts frames
    pet_every_s: float = 2.0        # the look for our pet this often, while the Feed goal wants it (perception/pet.py): +0.5 ms on that look
    self_min_score: float = 0.66    # own name tag (high-passed), full-frame search; others <= 0.59
    self_wide_every_s: float = 0.25 # own tag lost: the full-frame search this often (the minimap meanwhile; runs/kd2: every
                                    # frame cost 120-155 ms while hidden on ladders - the loop's 2nd-worst stall)
    self_near_score: float = 0.64   # own name tag, near last position (own median 0.91)
    map_id: int | None = None       # Classic World map id (42 = Snail Hunting Ground III); None: recognised at F7
    scene_tol: int = 4              # scene camera (scene.SceneCamera, clean maps with `assets scene`): a landmark matches
                                    # within this many levels - native PNG frames are exact (+-4); the bench's JPEG 30
    scene_reach: int = 64           # ... the minimap's camera is rough, never this many px off (53 at most, 12,700 looks):
                                    # a lost scene camera is looked for this far around it (SceneCamera)
    scene_sure: float = 0.5         # ... a match under this share could be another place's (one floor tile over: 0.31 at
                                    # most; a game window over the scene leaves the true one 0.31-0.45): the minimap is
                                    # then read every tick, and a match farther than scene_reach from it is refused
    scene_diff: bool = True         # scene camera found: D = frame - expected scene -> FrameFacts.patches (step 3.1;
                                    # nothing reads them yet); tolerance = scene_tol
    mover_samples: int = 4000       # scene.MoverFollow (PLAN-moving-scenery.md design 2): opaque pixels of a mover's
                                    # picture looked at per place tried; a sample matches within scene_tol levels
    mover_near: int = 3             # ... places tried each frame: its law's prediction +- this many px
    mover_peak: tuple = (30, 15, 4.0)  # ... found = the best place's matching samples >= [0] and >= the next best
                                    # + max([1], [2] x sqrt(next best)) (the prototype's peak rule, fastpipe.py)
    mover_lost_s: float = 1.0       # ... never found, or not found for this long: every place of its period is tried
                                    # (one mover a frame), again at most this often; found by the same peak rule
    cloud_near: int = 2             # perception/clouds.py (PLAN-moving-scenery.md design 3): a followed cloud is checked
                                    # within this many px of where its speed puts it (+-cloud_near_new while it has
                                    # under 2 fixes: its speed not known yet)
    cloud_near_new: int = 14
    cloud_ok: tuple = (0.5, 150)    # ... confirmed: this share of its informative sample pixels explained by the exact
                                    # blend, of at least this many
    cloud_gone: tuple = (0.15, 400, 3)   # ... the frame shows the scene where it should be (share under [0] of >= [1]
                                    # informative pixels) on [2] checks in a row: dropped
    cloud_new: tuple = (0.6, 300)   # a new cloud (the coarse finder's candidate checked at full size): share, pixels
    cloud_whitened_px: int = 1200   # the finder runs only while this many pixels are still whitened (a^ > 0.1) where no
                                    # followed cloud explains them ...
    cloud_find_gap_s: tuple = (0.2, 5.0, 1.0, 4.0)   # ... at most every [0] s for the stay's first [1] s, then every
                                    # [2] s, doubling up to [3] while it finds nothing (step 4's gate: <= once a second)
    cloud_thick: float = 0.9        # design 4 (step 5): under a cloud thicker than this (alpha) the frame is not undone -
                                    # the pixel is not valid, "covered by cloud" (the clouds' thickest pixel is ~0.88)
    minimap_every_s: float = 1.0   # the scene camera holding and our tag seen: the minimap is read this often (the
                                    # camera's seed); every tick otherwise (step 2.6)
    lie_gpu: bool = True            # the Lie Detector look on the uploaded frame (liedetector.GpuLieLook, ~3.5 ms each
                                    # `every_s`) instead of the CPU thread (step 2.8)
    lie_gone_s: float = 5.0         # `serve` records every Lie Detector it sees, `record` every one met between its
                                    # recordings (runtime/record.py record_lie): the clip
                                    # ends once no look has seen it for this long (the warning panel and the mini-game
                                    # can be seconds apart: corpus.py LIE_JOIN_S) ...
    lie_clip_max_s: float = 300.0   # ... or after this long at most
    rec_lost_s: float = 5.0         # a card recording (card/record.py CutVideo) ends once the game window has not been seen
                                    # for longer than this; a shorter loss is cut at the last place (the user, 2026-12-22:
                                    # a portal's 0.25 s goes on, the Cash Shop's 5.5 s ends it)
    drops: bool = True              # drops on the ground (perception/drops.py, PLAN-loot.md; in shadow: FrameFacts.drops,
                                    # nothing reads them): a CUDA graph beside the fit, on clean maps
    meters: bool = True             # the HP meters over the mobs WE hit (perception/meters.py, PLAN-tracker step 5a; in
                                    # shadow: FrameFacts.meters -> the mob tracker's hp): looked for around the fit's mobs
    meter_tol: tuple = (10, 10)     # ... in a band this far around a mob's expected box (x, y px; the fit's pose frame
                                    # one off moves a meter up to ~9 px: Horny Mushroom hit1)
    meter_tie: tuple = (3, 2)       # ... a meter this close to a mob's expected box names that mob (`cand`; the rule
                                    # puts 99.6 % of single-mob meters exactly there, the rest are the fit's pose noise)


@dataclass
class Hidden:
    """Our place while our name tag is not read whole: by its visible part and our body (perception/ourselves.py; PLAN-tracker "The hidden
    name tag"). Tuned on K1 and K2 of 2026-12-22, graded on the others."""
    on: bool = True
    r_sure: tuple = (0.75, 0.25)    # the tag's visible part, this share of it or more, correlates with its picture by [0]: our place, whatever
                                    # the body says
    r_alone: float = 0.6            # ... or by this much, or less of it visible, when its pixels have the values the tag's own drawing gives them:
    law: tuple = (0.2, 30)          # ... this share of those that say something, and this many
    visible: float = 0.08           # ... of this share of the tag at least; under it nothing of the tag "can be seen"
    few: tuple = (0.2, 0.12)        # ... and under this share of its LETTERS - our motion known: or [1] of the tag - it is no place: a strip of ours fits
    few_px: float = 2.0             # and the pet's; but this near where our motion puts us it is
    r_both: float = 0.3             # ... and by this much where the body fits too
    share: float = 0.8              # the body fits: this share of its informative pixels seen, `seen` of them at least
    seen: int = 250
    sure: float = 0.95              # ... for certain: this share of them, and no other place fits this nearly as well
    loose_px: tuple = (3.0, 8.0)    # the body alone is our place only this near where our motion puts us (px sideways, up and down: another pose's
                                    # head fits 5 to 13 px to the side, a fall is mostly up and down), ...
    near_px: float = 10.0           # ... when it fits for certain this near ...
    dot_near: tuple = (18, 40)      # ... or, when it fits for certain, this near the minimap's dot (px sideways, up and down), our motion known or not;
                                    # a place that was certain is held for as long as it is this near the dot and the body fits there
    dot_floor: float = 24.0         # px: our floor is looked for this far above and below the dot's place while we have stood on none yet
    tied_s: float = 0.8             # ... sideways from the last place the TAG gave, moving on as then for up to this long
    bare: tuple = (0.2, 60)         # ... and only with at most this share of the tag's box - or this many pixels - showing the bare scenery
    inform: float = 14.0            # grey levels: a pixel says something where the picture and the scene differ by more
    tol: float = 9.0                # ... and is seen within this many levels of the picture
    track_s: float = 0.25           # s: our motion tells where we are for this long after our last place
    track_px: tuple = (14, 18)      # px left and right / up and down of it that are searched, + track_v x the time since
    track_v: tuple = (120, 240)
    lost_px: tuple = (36, 56)       # ... around the minimap's dot when our motion does not (the dot: 25 px off sideways at p99.9, 50 in a fall)
    dot_px: tuple = (45, 70)        # a place farther than this from the dot is refused
    wide_s: float = 1.0             # nothing of us seen, the tag looked for around the dot: the whole screen's look (40 ms) this often
    places: int = 5                 # the body's best places looked at in full
    sample: int = 56                # pixels of each picture for the first look over all places
    body: tuple = (136, 104)        # px: the body's window above the tag (a throw moves the body 25 px beside its tag)
    near_look: tuple = (90, 0.07)   # px, s: the whole tag is looked for this far around a place at most this old, 220 px around any other (it
                                    # moves 26 px a look at most: 276,744 pairs of looks; 90 px reach 62, for a third of the time)
    learn_s: tuple = (0.1, 0.4)     # s: an exact look is learned from at most this often, and this often while the pose is well known; all the
                                    # hunt long (mostly in the first minute: K1's ladders 91.9 -> 86.5 % known, for 0.1 ms a look)
    learn_score: float = 0.8        # ... with this score (selfpos.find_self) at least
    same: tuple = (0.8, 0.6)        # a look is a picture known already: this share of the picture seen, this share of the look's body in it
    pictures: int = 80              # pictures kept, the unproven among them
    keep: bool = True               # what we look like is kept in memory for the next Perceiver (a hunt's start and end, another map); a replay
                                    # starts from nothing (tools/perf/bench.py `build`)


@dataclass
class Safety:
    hp_stop: float = 0.45           # no HP potions left and HP below this -> stop + alarm
    hp_potion_at: float = 0.15      # HP below this and potions in the HP potion's quickslot -> drink (the user, 2026-12-06; was 0.50)
    mp_potion_at: float = 0.10


@dataclass
class Combat:
    """Brain-v2 combat. Reach comes from the client's attack boxes for this weapon type (brain/reach.py),
    never a constant here."""
    weapon: str | None = None       # attacks.json weapon type for one run (--weapon); None = the character's weapon:
                                    # its profile names it, assets/mcw/weapons.json gives the type (Mithril Pole Arm:
                                    # poleArm)
    attack_speed: int | None = None  # the weapon's attackSpeed for one run (--attack-speed; 2 fastest .. 9, a Booster
                                    # takes 2 off); None = the profile's weapon's (Mithril Pole Arm 8). Sets the swing
                                    # length (brain/reach.py swing_s: polearm 0.90 s)
    throw_px: float = 250.0         # a claw's reach in brain v2: its throw's box 0..this px in front of us (the user,
                                    # 2026-12-09: a default until the skill's own box is wired - PLAN-utility; step 5b
                                    # measured Lucky Seven's 0-430 px: track/events.py, config Events.reach)
    skill_mp: int = 12              # MP the attack skill needs (Power Strike lv 20: 12); below it, with no MP potions,
                                    # swing with keys.basic_attack


@dataclass
class Humanize:
    """No fixed intervals between actions: every press length, pause and wait is randomized."""
    jitter: float = 0.25            # each wait / press length is scaled by a random factor in 1 +- jitter
    drift: float = 0.08             # a slow session tempo: every wait also scaled by a wandering 1 +- drift
    tap_gap_s: float = 0.035        # pause after a tap (varied)
    react_min_s: float = 0.005      # pause before a new key goes down: uniform in [min, max]
    react_max_s: float = 0.030
    release_min_s: float = 0.0      # KeyDriver: pause before a dropped key comes up: uniform [min, max]
    release_max_s: float = 0.015
    repeat_delay_s: float = 0.5     # KeyDriver: a held key auto-repeats like a keyboard: after ~0.5 s ...
    repeat_s: float = 0.033         # ... every ~33 ms (only the most recently pressed key)
    seed: int | None = None         # set for reproducible runs/tests


@dataclass
class Nav:
    """Map geometry (nav/navmap.py) and our position on it (nav/localize.py). Map px = screen px (sprites are 1:1).
    Jump numbers measured in runs/jump/20261101_234718_2 (the user jumping around Perion for 58 s, observe mode)."""
    jump_height: float = 70         # a platform at most this far above our feet: jump up through it. Seen: 60 / 64 px
                                    # platform jumps every time; ground hops peak 64-80 px (minimap: 16 px steps)
    jump_reach: float = 85          # walking jump: lands about this far ahead (single hops 80-112 px, ~0.6 s air;
                                    # a 44 px gap 186 -> 162 crossed with 112)
    walk_speed: float = 125         # px/s walking (route costs)
    jump_speed: float = 555         # Physics.img jumpSpeed (px/s up at take-off)
    gravity: float = 2000           # Physics.img gravityAcc
    jump_vx: float = 155            # a walking jump's horizontal speed: calibrated to the hops seen (level hop ~86 px in
                                    # 0.555 s; the walk speed alone would give 69 - the reach depends on the height,
                                    # NavMap.arc)
    rope_grab: float = 80           # a rope's bottom end at most this far over our feet: jump + up grabs it (seen: 41
                                    # and 43 px from the ground - ropes 1808 / -980 - grabbed 0.3-0.4 s after take-off)
    climb_speed: float = 125        # px/s up a rope (rope 1808: 160 px in 1.25 s)
    grab_body: float = 50           # jumping at a rope we catch it about this far over our feet
    rope_leap: float = 110          # jump sideways off a rope: the next rope up to this far away is caught (seen
                                    # single leaps 80-112 px: -355 -> -275, 151 -> 252, 252 -> 362, 362 -> 470)
    leap_drop: float = 40           # ...about this much lower on it (seen 16-96)
    leap_land: float = 60           # jump off a rope onto a platform: lands about this far out (seen 48-80)
    surface_tol: float = 14         # our map y within this of a platform's surface: we stand on it (dot = 8 px steps)
    rope_tol: float = 12            # our map x within this of a rope, between platforms: on the rope
    marker_dx: float = 1.2          # our minimap marker sits this far (minimap px) left/above our feet, fitted on
    marker_dy: float = 7.25         # 7053 recorded Perion frames with each run's sub-pixel canvas origin: y on the
                                    # floors (median 2.4 px off), x on the ropes (median 1.8 px off)
    canvas_score: float = 0.4       # minimap canvas template match (Perion 0.53-0.75; Rain-Forest 0.49: small, busy)
    spawn_bw: float = 300          # spawn density = sum of gaussians this wide (map px) around each spawn point
    spawn_home: float = 300         # farther than this from the densest spot: walk there instead of standing
    spawn_level: float = 80         # only spawns within this height of our feet count (our floor / its pits)


@dataclass
class Track:
    """The tracker (neuro/track, PLAN-tracker.md). Placement = its design 3 / docs/state_model.md section 2,
    measured in PLAN-tracker.md measurement 3 (tools/perc/track/proto_feet.py, 918 hops)."""
    stand_tol: float = 3.0          # stand: the feet within this of a flat surface (px; mobs' feet sit on it to the
                                    # pixel, us and players 1 px under it: the name tag's offset)...
    stand_tol_slope: float = 5.0    # ... of a sloped one (a foothold not level: mobs' feet 3.6-4.4 px off a slope; the
                                    # user, 2026-11-24: "allow 5 px", PLAN-tracker step 3's answers)...
    stand_step: float = 1.0         # ...and the step since the last frame within this up or down + the surface's own
                                    # rise over the sideways step, in whole px (track/graph.py; the user, 2026-11-25)
    rope_tol: float = 7.0           # climbers: the feet within this of a rope's x, and of its ends in y (today's
                                    # SelfTracker value for our exact tag; nav/selfstate.py)
    grab_s: float = 0.1             # us: a rope we were not on is a grab only with up / down down within this before
                                    # the frame (the user, 2026-11-26: "grabbed by pressing up or down"; step 4b try 3:
                                    # L1 us the same for 0-0.5 s). No speed test - us, players (L5: the same with it)
    # ---- mobs (track/mobs.py; PLAN-tracker design 4 = the prototype tools/perc/track/proto_mobs.py, its Cfg and the
    # numbers inline in it, measurement 1). Mob speed: the kind's top speed from the client files x the measured
    # factor 2.0, which lives in the facts registry (track/facts.py MOB_SPEED_X, `mob.speed_x`), not here.
    shadow: bool = True             # the Perceiver runs the mob tracker beside world.py (step 3: nothing reads it)
    knock_v: float = 125.0          # px/s: the frame-to-frame bound of any mob (a knockback), x the speed factor
    solid_seen: float = 0.25        # a sighting with this share of the kind's full size seen ...
    solid_on: float = 0.3           # ... and this share of its body box on screen confirms a track (a mob)
    confirm_s: float = 0.5          # ... or sightings over this long
    tentative_s: float = 0.3        # a tentative track unseen this long is dropped (no event)
    settle_tol: float = 1.5         # a look-alike reading "stands" for the first choice when this close to a surface
    under_tol: float = 3.0          # a reading this far under the floor the track stands on / jumped from: dropped
    alt_cost: float = 2.0           # px added to a pairing that takes a look-alike pose's other reading
    facing_cost: float = 8.0        # px added to a pairing that flips the mob's facing
    other_type: float = 12.0        # px added to a pairing with a sighting of another kind
    remembered_cost: float = 3.0    # px added to a pairing with a track not seen on the last frame
    gate: float = 6.0               # px a mob seen on the last frame may be off its place, + gate_v x its bound x time
    gate_v: float = 1.5
    gate_y: tuple = (10.0, 200.0)   # px + px/s x time a walker seen on the last frame may be off in y
    gate_y_jump: tuple = (14.0, 700.0)  # ... a jumper
    mem_dy: float = 12.0            # px a remembered walker's sighting may be off in y (a jumper: mem_dy_jump)
    mem_dy_jump: float = 110.0
    mem_jump_x: float = 40.0        # px more sideways a remembered jumper may be found on another node
    mem_fly_x: float = 16.0         # px more a remembered flyer's set reaches
    mem_vx_s: float = 0.4           # a remembered track's motion is taken this long at most for the pairing cost
    dy_cap: float = 40.0            # px: the vertical part of the pairing cost is half of at most this
    ballistic_s: float = 0.1        # a track seen this recently is predicted on its own vertical motion (a hop)
    vx_s: float = 0.25              # its speed: over the sightings of this long
    vx_min_s: float = 0.05          # ... taken when they span at least this
    vy_s: float = 0.05              # its vertical speed: from the last sighting if this recent
    vote_min: float = 0.05          # a sighting's vote for its kind: its seen share, at least this
    abs_share: float = 0.4          # this share of the body's core showing the scene: the mob is not there
    set_step: int = 4               # px between the places of a possible set
    knock: float = 35.0             # px: one knockback's travel (game_rules D1: ~27 + ~4), the set's first half width
    margin: float = 6.0             # px beyond the set + half a body a sighting may be
    drawn_s: float = 4.0            # unseen with something drawn over its places: kept this long at most
    offscreen_s: float = 4.0        # unseen with nothing to check (out of view, behind the UI): kept this long
    die_revert_s: float = 0.2       # a live pose on a "dying" track this soon after its first die pose: it lives
    die_revert_px: float = 8.0      # ... within this of where it died
    die_extra_s: float = 0.1        # a dying track is gone this long after its die1 animation's length
    fly_r: float = 160.0            # a flyer's set is kept within this of its last place; past it: lost
    fly_step: int = 8               # px between a flyer's places (two directions)
    fly_start: float = 12.0         # px: a flyer's first set, either way
    jump_h: int = 96                # a jumper is looked for up to this far over its platform (game_rules C4: 89-98)
    jump_dh: int = 16               # ... every this many px
    fade_o: float = 0.9             # a sighting under this opacity is fading in (a spawn)
    fade_s: float = 0.4             # a mob last seen fading in is not checked for this long (the fade-in: 0.32 s)
    # The fade's direction (PLAN-tracker "Step 3b, try 3"; the user, 2026-11-25: "dying needs falling opacity, a spawn
    # needs rising"). Measured on the 13 sound captures: a death's die pose starts at full opacity (99.1 % >= 0.97;
    # it fades out from frame ~20), a spawn fades in over 0.82 s (+0.023 a frame, p1 0.007).
    die_full_o: float = 0.99        # a die pose at this opacity or more turns a track dying, checked first (a death
                                    # starts at full: >= 0.99 on 887 of 896; a spawn's die misread reaches 0.973)
    fade_eps: float = 0.005         # under die_full_o, from two NEIGHBOURING sightings: the opacity fallen more than
                                    # this = a death, else the live mob; on a track not seen on the frame before the
                                    # die pose is held one sighting (the user, 2026-11-25)
    fade_rise: float = 0.02         # a faint birth is "faded in" once its opacity rose more than this over its first
    fade_k: int = 3                 # ... this many sightings; else it was born by how it came into sight otherwise
    # Spawn points (PLAN-tracker "Step 3b"; track/spawns.py): a mob born faded in, traced back to its point (rule (c),
    # measured: 98.0 % of 597 faded-in births on the 13 sound captures)
    spawn_fade_s: float = 0.827     # the fade-in's length on Classic World (p90; p50 0.816; v83: 0.32 s): the time
                                    # since it appeared = its first sighting's opacity x this
    spawn_slack: float = 10.0       # px: the fit's feet against the point
    spawn_hop: float = 78.0         # px: one hop's apex (measurement 3) - a jumper first seen up to this over its node
    entry_s: float = 0.5            # a track born this soon after the first frame with a camera: "there at entry"
    edge_px: tuple = (70, 70, 10, 60)   # "came into view": the feet within this of the left / right / bottom / top
    check_share: float = 0.5        # a place can be checked when this share of its core is world (shows a mob)
    cover_share: float = 0.3        # what is over the nearest place: the box over more than this share of its core
    us_box: tuple = (-34, -80, 34, 12)  # our body around our tag (centre x, top y), for `cover`
    player_box: tuple = (-24, -70, 24, 0)   # a player's body around its tag (centre x, top y)
    # ---- drops (track/drops.py; PLAN-tracker design 5 = the prototype tools/perc/track/proto_drops.py, measurement
    # 5: the 30-minute capture unless said; each constant's measurement is in the prototype's header)
    drop_band: tuple = (-5, 6)      # a resting drop's feet y - its foothold's y (measured -4 .. +5, 1 px of slack)
    drop_new_lo: int = -4           # a REST sighting above this is no birth (a pickup hop's first frame reads -7 / -6)
    drop_y_step: float = 2.0        # no bob fit yet: |y - last y| <= this + drop_y_rate x the seconds since
    drop_y_rate: float = 8.0
    bob_t: float = 2.0              # s: the bob's period (147 drops fitted: a cosine of 5 px, rounding noise 0.29 px)
    bob_tau: float = 8.0            # s: the bob's fit forgets with this time constant
    bob_min_n: int = 40             # sightings ...
    bob_min_s: float = 1.5          # ... and seconds before the fit is trusted (3/4 of a period)
    bob_amp: tuple = (1.2, 4.5)     # px: a fit whose amplitude is outside this is not a bob (yet)
    bob_tol: float = 1.25           # px a sighting may be off the fitted bob (830,167 sightings: p99.99 1.0)
    bob_far: float = 1700.0         # px: unsighted with us farther than this, its bob may have begun anew (the client
                                    # drops far things): any height of its band, the fit learnt again
    drop_confirm_s: float = 0.25    # s of sightings before a tentative drop is a drop (drop_new)
    drop_tentative_s: float = 0.10  # a tentative drop unsighted this long is forgotten (no event)
    hop_gap: float = 0.07           # s between a pickup hop's sightings (a game frame is ~33 ms)
    hop_dx: int = 8                 # px a hop sighting may be from the last one sideways ...
    hop_up: int = 24                # ... and up
    hop_gone: int = 12              # px risen: it left (the hop is seen)
    look_abs: float = 0.50          # its place shows the scenery on more than this share of the WHOLE picture, at
                                    # every resting height and frame: not there (calib: a drop there <= 43.1 %)
    look_dy: int = 7                # px around the heights it was sighted at that the look tries
    look_edge: float = 0.7          # the look: under this share of the picture on screen = "edge"
    look_ui: float = 0.3            # ... this share not world (the UI, animated scenery) = "ui"
    look_front: float = 0.3         # ... this share under front scenery of its layer = "scenery"
    look_out: tuple = (20, 8, 40)   # px: the feet this far past the sides / over the top / under the bottom = "out"
    absent_s: float = 0.15          # s the look must say "not there" without a break (a meso's edge-on frame ~0.08 s)
    drop_life_s: float = 130.0      # s: gone this old (the user, 2026-11-21: 2 min + the server's 10 s rounds)
    in_view_s: float = 1.5          # gone this soon after its last sighting = in view (else "found gone")
    pick_s: float = 0.75            # "we took it": our pickup key DOWN at some moment from this long before its last
                                    # resting frame (185 pickups whose hop was seen: p99 0.54 s, max 0.62) ...
    pick_after_s: float = 0.02      # ... to this long after it ...
    reach_x: float = 32.0           # ... with our feet within this sideways of it then (p99 21, max 25) ...
    reach_up: float = 12.0          # ... and from this above its foothold ...
    reach_down: float = 36.0        # ... to this below it (181 of 185 within -1 .. +2)
    me_hold_s: float = 2.0          # our tag missed: where we were this recently stands for our feet
    from_s: tuple = (0.6, 1.8)      # s: from_mob = a death (its first die pose) this long before the first resting
    from_mid_s: float = 1.39        # sighting (p5 1.09, p50 1.39, p95 1.54); several: the one nearest the usual delay
    from_dx: float = 110.0          # px: ... within this sideways of the drop (|landing - death| max 107) ...
    from_up: float = 100.0          # ... from this above its foothold (a mob killed in the air) ...
    from_down: float = 88.0         # ... to this below it (it lands on the foothold under 85 px above the mob)
    landed_s: tuple = ((0.1, 0.25), (0.4, 0.6))     # "landed in view": its place was on screen in both windows
    landed_px: tuple = (30, 60, 10)                 # ... this far inside the sides / under the top / over the bottom
    pet_box: tuple = (-20, -40, 20, 0)  # a pet's body around its tag (35-45 px high: proto_players' col_body)
    # ---- the HP meter (track/mobs.py `_meters`; PLAN-tracker step 5a): a meter teaches its mob's hp when it names ONE
    # sighting (perception's `cand`) and its fill was read (step 5a, close: the candidate decides). A track NOT seen on
    # this frame (remembered, hidden, tentative unseen) that can stand over that mob is COUNTED, not a refusal (for
    # step 5). Overlapping = the body boxes' x ranges meet (a remembered track: anywhere it can be) with the feet
    # within meter_same_dy px up or down.
    meter_same_dy: float = 40.0
    # ---- other players (track/players.py; PLAN-tracker design 6 = the prototype tools/perc/track/proto_players.py,
    # measurement 7: its constants)
    player_cover_s: float = 2.0     # a player whose tag is not found is kept this long while its place is in view
                                    # (the user, 2026-11-24, question 5: was 1 s)
    tag_gate: float = 16.0          # px a tag may be off its track's place when the track was seen tag_gate_s ago (one
    tag_gate_s: float = 1 / 60      # frame at 60 a second: the gate was measured there) + tag_vx / tag_vy x the time
                                    # since its last sighting beyond that
    tag_vx: float = 260.0
    tag_vy: float = 800.0
    tag_w_tol: int = 1              # px: "the same width" = the same name (78 % of whole sightings exact, 1 % 1-2 px)
    tag_join: int = 6               # px: two boxes on one row this close are pieces of one tag (a ladder's rail)
    tag_confirm: int = 3            # whole sightings before a track's width counts
    tag_min_seen: int = 6           # sightings before a track gets a class
    tag_edge: int = 6               # px: a box this close to the screen's border / a UI rectangle is cut there
    body_tall: int = 55             # px: what stands on a tag reaches this far over it = a character (a pet ~40) -
                                    # D's blob test (a pattern on a character's clothes); the class uses pet_line
    pet_q: int = 75                 # a track is a pet when this percentile of its body heights over the stay (whole,
    pet_line: int = 50              # alone sightings; else every reading) is under pet_line px. Measured (step 4b try
                                    # 2, L5's tracks of their own name): pets 35-41 px, players 57-120 (p50 68); a
                                    # player's attack stance reads 10-22 px between the legs on up to ~20 % of its
                                    # sightings - p75 keeps it 64-68; the user: slack for larger pets, always shorter
    tag_medal_h: int = 21           # a tag box this tall grew UP (a medal): feet = its bottom - 18; any other height
                                    # grew down (descenders, 19-22 px) or not at all: feet = its top - 1 (the user,
                                    # 2026-11-26, on try 2's measurement)
    body_reach: int = 120           # px over the tag read for the body, in 2 body_half + 1 columns over its centre ...
    body_half: int = 8
    body_gap: int = 8               # ... upward until a break of more than this many rows
    # Clean sightings teach, crowded ones only follow (PLAN-tracker design 1; the user, 2026-11-26): a tag is ALONE
    # when no other tag (or our own) is within alone_gap px of it on its rows and no other tag's owner's body could
    # stand in its column: another tag's centre within alone_dx px sideways and from alone_dy[0] px over it to
    # alone_dy[1] px under it (the body column reads body_reach px up; a body is ~70 px tall). Only alone sightings
    # teach a track its name's width, its body's height and its class.
    alone_gap: int = 12
    alone_dx: int = 32              # body_half (8) + a player's half width (player_box: 24)
    alone_dy: tuple = (-120, 70)
    split_rest: int = 20            # px: a box split with one track: the rest is another tag's piece from this wide
                                    # on; narrower, the box is a wider tag over the track (not split)
    body_settled: int = 30          # a pet / player track with this many alone body readings is not asked again
                                    # (the ms: the body question costs ~0.4 ms a frame live - step 4b try 2)
    ours_list_s: float = 2.0        # our tag taken from the tag list only this long after our own tag was last found
    ours_edge: float = 2.0          # px: ... and only by an edge this near where our own motion puts that edge of our tag
                                    # (measured 2026-12-24 on K1-K4 and N5: 93 of the 212 right boxes of our width or
                                    # less are, and 2 of the 103 wrong ones; at 4 px 102 and 9)
    ours_v_s: tuple = (0.05, 0.12)  # s: our sideways speed for it = over the exact sightings of the last 0.12 s, 0.05 s
                                    # of them at least
    mob_tag_n: int = 20             # a mob kind's own tag ("Lv. N name") box is known after this many sightings
    log_rows: tuple = (602, 14, 6, 1363, 1369, 1000)   # the message log's tag boxes: first row's top y, pitch, rows,
                                    # right edge range, the x a line's centre is right of (fixed on the screen)


@dataclass
class Events:
    """The events (neuro/track/events.py; PLAN-tracker design 8, step 5). The numbers are measurement 6's
    (tools/perc/track/proto_events.py, the 30-minute capture), step 5a's (the HP meter) and step 5b's (the assassin:
    Lucky Seven's flight and box, tools/perc/track/replay_ranged.py; the warrior's meter windows widened); per SKILL
    NAME, never a key (the keys are the profile's). A skill not named here takes the `*_default`."""
    settle_s: float = 1.0           # a hit, a death or a HUD step is decided this long after it happened (every cast
                                    # that can own it confirmed by its MP step by then: <= server_by after its key-down)
    mp_shown: tuple = (0.0, 0.30)   # key-down -> the client's own MP step (seen 0.03-0.28 s, flat)
    server_by: float = 0.75         # what caused it -> the server's value on the HUD, at the latest
    potion_lag: tuple = (0.20, 0.75)    # an item's key-down -> its HUD step
    land: dict = field(default_factory=lambda: {"Power Strike": (0.45, 0.72), "Slash Blast": (0.45, 0.95),
                                                "Rush": (0.03, 0.90)})    # key-down -> a hit / die pose begins
    land_default: tuple = (0.30, 0.95)
    meter_win: dict = field(default_factory=lambda: {"Power Strike": (0.20, 0.80), "Slash Blast": (0.20, 1.00),
                                                     "Rush": (0.15, 0.90), "Lucky Seven": (0.20, 0.85)})
                                    # key-down -> its HP meter appears or falls (step 5a: 144 new meters; Rush and Slash
                                    # Blast widened from the multi-hit capture - step 5's stop rule 7, the user 2026-11-29;
                                    # Lucky Seven step 5b: new 0.215-0.80 s on 55, falls 0.34-0.82 on 5, no distance trend)
    meter_default: tuple = (0.20, 0.80)
    flight: dict = field(default_factory=lambda: {"claw": {"hit": (0.566, 0.00136), "die": (0.717, 0.00140)}})
                                    # a throw, by the weapon's class: key-down -> its hit / die pose begins = share x
                                    # the cast's swing + b x dx + the path's lag (the share, s a px; dx = the mob's
                                    # feet in front of ours at the key-down: the star's flight, ~715-735 px/s; the
                                    # swing by the rule at the attack speed then; the lag = the fact
                                    # `us.takeoff_lag_s`, the run's own). PLAN-motor step M1b
                                    # (tools/perc/track/replay_throw.py fit): fitted on Murky Swamp II and on parts
                                    # of the two references (hit 146, die 488 pairs; swings of 0.55-0.75 s), graded
                                    # on the parts and captures the fit never read: the median off the line -0.022
                                    # .. +0.017 s on each
    flight_tol: tuple = (-0.12, 0.12)   # around the flight line (the residuals: -0.11..+0.09, nothing just outside)
                                    # A throw's BOX is calculated, not configured: the fact `us.throw_box` (track/
                                    # facts.py: 0..200 + Keen Eyes' range in front against the mob's body, its feet
                                    # 75 px above to 110 px below ours at the cast's moment)
    own_swing: dict = field(default_factory=lambda: {"Rush": (0.43, 0.45)})   # a skill with its own action (no
                                    # weapon stance): (busy, swing) s measured (Rush: the next cast 0.45 s on)
    busy_share: float = 0.995       # x the rule's shortest stance: a key-down this soon after a cast is inside it
    hold_early_s: float = 0.05      # a held key may recast this much sooner than the rule's stance (Power Strike's
                                    # 0.836 s against 0.842: step 6b finding 2)
    same_blow_s: float = 0.25       # a hit pose that turns into the die pose within this = the killing blow itself
    pose_noise_s: float = 0.1       # another's hit pose seen for under this, a living pose right after: pose noise
                                    # (the prototype counted another's hit poses from 0.1 s; 32 such on the truth)
    corpse_dx: float = 30.0         # a new track first seen within this sideways ...
    corpse_dy: float = 20.0         # ... and up or down of a dying mob's place ...
    corpse_s: float = 0.5           # ... from its die pose to its die1's end + this: the dead body read as a live pose
    merge_s: float = 0.35           # another's reactions on one mob this close = one blow (its meter and its pose)
    meter_fall: float = 0.03        # the green share falling by more than this = a hit (the fill within 3 points)
    meter_misread_s: float = 0.5    # a fall the meter takes back (a rise to its level before) within this = a misread,
                                    # no hit (a meter never rises: step 5b, 0.91 -> 0.28 .. 0.11 on 4 frames -> 0.91)
    reach_pad: float = 25.0         # px on every side of a skill's box: the mob walks on until the hit lands (not
                                    # around a `reach` box: measured at the key-down, the walk is in it)
    first_seen_s: float = 0.4       # a mob first seen this soon after a key-down (under our skill's effect before):
                                    # its first sighting stands for its place at the key-down (the reach)
    ranged_reach: tuple = (0.0, 360.0, -110.0, 60.0)   # a throw with no box (a claw) and none in `reach`: front px
                                    # lo..hi, y lo..hi (the assassin's meters came at 0-354 px: step 5a try 2)
    exp_die: tuple = (-0.33, 0.07)  # the EXP step - the die pose's begin (the offline grader, solo)
    touch_s: float = 0.75           # a hurt: a mob's body was over ours within this before the HP step
    touch_tol: float = 4.0          # px around the body boxes
    recovery_share: float = 0.05    # an HP / MP rise no potion or cast explains, up to this share of the max =
                                    # the recovery tick (HP +10, MP +3 every ~10 s on the 30-minute capture)
    takeoff_lag_s: float = 0.045    # the path's lag, START values only (PLAN-motor E7, 2): a jump press -> the first
    cast_lag_s: float = 0.15        # air frame, an attack press -> its MP step. Each run measures its own
                                    # (track/measure.py: the median after 5 cases -> the facts `us.takeoff_lag_s`,
                                    # `us.cast_lag_s`); three recordings on one PC gave 0.02 / 0.04-0.05 / 0.09 s and
                                    # 0.11 / 0.14-0.16 / 0.19 s, so no recording's number is a constant
    hits_window: int = 9            # THE CASTS A KILL (track/measure.Hits, PLAN-utility 2b-1c): the newest this many
    hits_rank: int = 7              # kills of a (kind, skill), published = the hits_rank-th smallest of them (fewer
    hits_first: int = 3             # kills: the same place in proportion), from the hits_first-th kill on, on every
                                    # kill (tools/brain/hits_kill.py sim on JJ2, BZ and damage_d4: the 7th of 9 from the
                                    # 3rd kill is short least of the window rules - 5.7 / 1.3 / 4.8 % of kills - and
                                    # over 14.6 / 0 / 42.9 % against the mean rounded up's 29.3 / 0 / 64.3 %)
    hits_hurt_filter: float = 0.15  # a kill whose count began on a mob already hurt is left out only when such kills
                                    # are this share or more: measured 4.1 % (JJ2) and 1.2 % (BZ), so no filter is built
    throw_show_s: float = 0.4       # the dashboard's throw area (neuro/dash/draw.py) is drawn this long after a throw:
                                    # about a star's flight (the user, 2026-12-28: "a few hundred milliseconds", to refine)


@dataclass
class Utility:
    """The utility brain (PLAN-utility.md; neuro/brain/utility/, runtime/hunt_utility.py). Only what is decided or
    is the game's lives here. What is the PLAYER's (the potion lines' distributions, the margins, the stays, rho per
    map) is in the style file; what is the CHARACTER's comes from the facts registry (PLAN-motor E7) - no number of
    one character in this class or in the brain's code (PLAN-utility stop rule 10)."""
    use: bool = True                # the hunt loop is runtime/hunt_utility.py; False: brain v2's, which no program asks for since 2026-12-30
    style: str = "user"             # the player's style: styles/<name>.brain.json (neuro/brain/utility/style.py)
    likeness: float | None = None   # `--likeness`: the dial, 0 (EXP only) .. 1 (the user); None = the style's own
    area: tuple = ()                # `--area`: the graph nodes to hunt on (run); serve: the F9 marks. () = all
    hp_critical: float = 0.28       # the critical HP line, a share of the HP the HUD shows: under it the potion
                                    # always wins (the user, 2026-11-29, question 6: "0.28, but dial also"; question
                                    # 12, 2026-12-10: "stay with percent range" - shares, not touches left)
    potion_step_s: float = 0.6      # a potion's HUD step is awaited this long after its key went down (+ one frame
                                    # period); none: one more press (PLAN-utility B8; seen 0.46-0.51 s after the key)
    potion_down_s: float = 0.25     # our tap's key-down is expected this soon after it was asked for; none (the hand
                                    # refused it, the focus was lost): asked again
    buff_tries: int = 3             # a buff's casts running with no HUD step before it is put off by the longest lead
                                    # (brain/utility/buff.py; a step is awaited `potion_step_s`: 79 casts of the user's on
                                    # the reference show it 0.06-0.44 s after the key)
    buff_clear: bool = False        # THE SWITCH of MV-4d b, NOT KEPT (still 1.7 casts a run beside a mob): no buff is begun while a mob can touch us during its cast (brain/utility/buff.py, BESIDE A
                                    # MOB); one that ran out waits for it no longer than the style's longest lead (off: at its end, whoever stands there)
    # ---- Feed (PLAN-utility step 5c; brain/utility/feed.py) ----
    pet_foods: int = 3              # a sad pet gets this many foods (the user, 2026-12-29: "always 3")
    pet_delay_s: tuple = (2.0, 10.0)  # ... the first this long after it was seen sad, in the next lull (chosen: from under 30 to 0 it is 19 minutes)
    pet_wait_s: tuple = (150.0, 210.0)  # ... and with no lull this long after it was seen sad the foods still owed are given without one (the user, 2026-12-29: about 3 minutes)
    pet_gap_s: tuple = (0.3, 1.0)   # ... the next this long after the count fell for the last one (the user's: 0.31-0.62 s)
    pet_step_s: float = 1.5         # the count's fall is awaited this long after the key (seen 0.42-0.83 s after it: 13 of the user's)
    pet_tries: int = 3              # presses running with no fall before it is given up and said
    pet_again_s: float = 300.0      # ... and then the pet is not looked at for this long (chosen)
    pet_sleep_s: float = 2100.0     # nor for this long after a feeding: 35 min; from 90 to 30 it takes 37 at 37.5 s a point
    rho_window_s: float = 120.0     # rho = our EXP a second over this long (PLAN-utility B3)
    round_s: float = 7.1            # the spawn round, s (docs/game_rules.md E2: the server's 10 s round, 7.1 s
                                    # measured on Classic World) - a map's platform rate with no style value
    # ---- Combat (PLAN-utility step 2; brain/utility/combat.py) ----
    hands: str = "yoav-thief-m2fit"  # the Motor's style (styles/<name>.json: the gestures) when config Motor.style
                                    # names none - the brain's own part of the style is `style` above
    lead_s: float = 0.2             # tier 2 chooses the next shot this long before the body is free (B6, the rhythm)
    off_share: float = 0.10         # a mob is a jump-shot's target when this share or more of the offsets (jump key ->
                                    # attack key) in the pool the Motor draws it from brings the star's band onto it:
                                    # under it the hand has too few instances to draw from (PLAN-damage D3)
    off_deep_px: float = 4.0        # ... this deep inside the band where that share of the offsets is (the mob walks)
    off_min_s: float = 0.007        # a jump-shot's attack key is asked no sooner than this after its jump key: with it
                                    # or before it no jump starts (PLAN-damage 4: 56 cases)
    touch_ahead_s: float = 0.9      # THE SWITCH of MV-4b part 3, and its horizon: whether a surviving mob will touch us where a shot ends is
                                    # judged by where it will be then, walked on at its own speed for this long at most (0: its present place,
                                    # and the style's `touch_px`, as before). On two live hunts and the user's play there the landings by a mob
                                    # seen at the choice: 60 with no walk, 72 at 0.6 s, 87 at 0.9, 86 at 1.2 (tools/brain/mv4b_touch.py)
    touch_land_px: float = 30.0     # ... a jump-shot's landing this near a body or nearer is a touch: the harm's edge on the user's recordings
                                    # (hit in 26 of 74 under it, 0 of 50 at 30-60 px)
    touch_slow: float = 15.0        # px/s: a mob slower than this stands
    touch_star: bool = True         # THE SWITCH of MV-4d a (kept with `turn_sorts` and `touch_times` 2, not by itself): the mob a shot is for is walked on only until our star is there - the first one in the
                                    # air at it, else this shot's own -: it stops it (off: as every other mob, `touch_ahead_s`)
    touch_times: float = 2.0        # THE SWITCH of MV-4d a's price: a touch costs this x the style's `touch_s` where a shot, a step or an
                                    # approach is priced (not how a wait under a rope's top ends: where.py)
    step_near_px: float = 150.0     # the step away is from a surviving mob whose body is this near or nearer (PLAN-damage
                                    # D4: the user's own steps begin at 13-149 px)
    step_refit: bool = True         # THE SWITCH of the clearing loop's round 4, ON since 2026-12-29, kept by the user (docs/plans/movement/clear-loop.md): the habit of a step away as fitted again on this character's newer play (the style's
                                    # `step_refit`, 0.04, on K1 and K3; off, or a style without it: its `step_habit`, 0.285). The price a touch has now is only a part of the change: M1, M2, M3 and
                                    # JJ2, left out of the fit, give 0.286 at today's price too. For another character it is to be fitted again
    step_true: bool = False         # THE SWITCH of the clearing loop's round 5, NOT KEPT (no EXP beyond chance) (docs/plans/movement/clear-loop.md; combat.py, A STEP LEADS TO A SHOT): the place a step promises a shot from is judged with
                                    # its mob walked on to our arrival and with floor enough for the jump; and no step from a mob whose shot was just declined, unless it will be on us;
                                    # and while a step is under way the shot back at its mob is not declined (combat.py, A MOB BEHIND US)
    step_max_px: float = 160.0      # ... and walks this far at most until a shot is on offer
    back_off: bool = False          # THE SWITCH of MV-4d c, NOT KEPT (EXP -4.9 %, more touches): from a surviving mob beside us (the style's `back`: its body under 60 px off) the step is one
                                    # of the user's own backing-offs, one that ends clear of it (off: `step_px`, about 32 px, as from a mob further off)
    hop_real: bool = False          # THE SWITCH of MV-4d g, NOT KEPT (the landing is foretold right, no fewer touches): a moving jump-shot whose walk key goes down for it takes off as fast as that key makes us
                                    # by then, our walk the other way stopped first (combat.py, A HOP FROM A STAND OR A TURN; off: at full speed)
    safe_time: bool = False         # THE SWITCH of MV-4d e, NOT KEPT (no fewer touches): after a hit nothing can touch us for `safe_s`: until then the step away may go through a mob,
                                    # either way, and only where it ends counts (combat.py, THE SAFE TIME)
    safe_s: float = 1.5             # ... docs/game_rules.md B3 (sim-build's): the gaps between two touches pile up at 1.50-1.55 s
    hurt_seen_s: float = 0.42       # ... our HP on the HUD falls this long after the touch (12 hits; 0.30-0.53)
    turn_sorts: bool = True         # THE SWITCH of MV-4d d (kept with `touch_star` and `touch_times` 2, not by itself): a turn tap held through the jump (it hops) and one let go before it are two sorts: one is
                                    # chosen, foretold and named to the Motor (off: seven taps by their lead, whichever sort each is)
    answer_turn: bool = True        # THE SWITCH of MV-4f, 1: a shot that turns, chosen inside the swing, is handed over then and timed from the swing's end by one of the player's own
                                    # turned answers (the style's `answers`; combat.py, WHAT WE SEE COMING; off: put off to the swing's end, chosen anew there, answered like a surprise)
    answer_top: bool = True         # THE SWITCH of MV-4f, 2: at a rope's top the first shot, at a mob in view from the rope, is timed from the exit by one of the player's own answers there
                                    # (off: answered like a surprise, from the first look at which the way can be left)
    plant_air: bool = True          # THE SWITCH of MV-4f, 3: a hold may begin with a ground shot handed over in our jump, before it lands (off: only with one handed over standing, half of them)
    foresee_end: bool = True        # THE SWITCH of the clearing loop's round 2, ON since 2026-12-29, kept by the user (docs/plans/movement/clear-loop.md; combat.py, THE END OF A STEP): a step away's end is foretold from our own walk and the
                                    # shot after it handed over before it, the keys of both as in one of the player's own moments (the style's `changes`; one without it: as off);
                                    # and a step ends when no mob that will live is near any more
    run_swings: float = 1.6         # a run: casts under this many swings apart (PLAN-utility Words)
    react_margin_s: float = 0.5     # a mob's reaction is awaited until the flight line's moment (config Events.flight:
                                    # the hit pose at its share of the swing + the star's flight + the run's own lag)
                                    # + this (B12; the HP meter is read a moment after the pose begins)
    flight_seen_s: float = 0.122    # a star in flight counts against its mob until its effect is seen (the meter's
                                    # step, the mob dying or gone) or this long after its hit line (the flight line's
                                    # moment + a tick): a killing star's die pose comes later than a hit's - the hit
                                    # line -> the die pose seen, p95 of 67 kills on runs\v2\damage_d4 + damage_d6 (min
                                    # 0.033, median 0.072, max 0.945; 2b-2 offline `dying`, tools/brain/b2_dying_case.py)
    dry_casts: int = 2             # no reaction on this many casts running with a mob in the box in front -> the
                                    # facing is doubted: a turn tap to the side we believe we face (B12; v2's rule)
    no_cast_stop: int = 3           # this many casts running with MP enough and no MP step -> out of stars: a stop
    mp_late_s: float = 1.0          # ... a step of the cost after a cast's window, this long after its key-down at most,
                                    # is that cast's LATE step: the count starts again (2a's live run: steps 0.43-0.74 s
                                    # late, after a regen tick or a key-down the swing swallowed; the user, 2026-12-13)
    no_cast_quiet_s: float = 2.0    # ... and the stop needs no MP fall of the cost at all this long too: stars gone =
                                    # the game throws nothing (the user, 2026-12-13)
    punch_look_s: float = 0.9       # a cast with a mob in the punch zone up to this long after its key may have been a punch,
                                    # which throws no star: it says nothing about them (PLAN-movement MV-4b: 20 of the 20
                                    # punches of five hunts; at the key alone 16)
    punch_air_s: float = 0.15       # ... but for a cast at whose first look this long after its key we are in a jump of ours: by then
                                    # its own jump has begun, and no mob has thrown us yet (at 0.26 s in the case seen)
    bad_cost_stop: int = 3          # this many casts running whose MP step is not the profile's cost -> a stop (B12)
    mp_recover: int = 4             # a cast's MP step may show this much less than its cost (the recovery tick in the
                                    # same repaint: track/events.py) or 1 more
    stuck_s: float = 10.0           # no kill, no move and no shot this long while mobs are known -> a `stuck` line
    stuck_px: float = 20.0          # ... "a move" = this far from where the wait began
    # ---- where to go (PLAN-movement MV-1; brain/utility/places.py, where.py, mover.py, model.py) ----
    body_acts: bool = True          # `--body-logs`: the body model beside the tracker only logs - its flags, its forecasts and our place by it
                                    # while our tag is hidden are written down and not acted on (a first live look at it: PLAN-movement MV-3)
    place_edge_px: float = 24.0     # a place's standing points keep this far off their ground's ends: the mover stops within
                                    # 10 px of where it is sent (mover.TOL)
    out_s: tuple = (0.2, 0.9)       # our tag hidden and no way under way: we walk back out this long after the model has lost us too
    out_turn_s: tuple = (3.0, 5.0)  # ... and, not out by then, the other way
    rope_wait_px: float = 20.0      # THE SWITCH of MV-4b part 4 (0: straight on up, as before): under a rope's top the climb waits while a
                                    # mob's body will be this near the rope's x or nearer as we come out (brain/utility/mover.py, UNDER A
                                    # ROPE'S TOP; the user's careful play: with a body there 6 of 27 exits touched, 19 of 25 without waits)
    rope_cap: float = 1.5           # ... and the longest wait there, times the user's own drawn one: "I would wait just a little bit more for the
                                    # croc to move" (the user on the Swamp hunt of 2026-12-27: 18 of 36 waits ended in a leap off). On the
                                    # recorded climbs a quarter fewer leaps, as many contacts (tools/brain/mv4b_rope.py)
    rope_through: bool = True       # THE SWITCH of MV-4c: that longest wait over and the body still there, we leap off only for EXP in view that
                                    # outweighs the place above, else go on up through it (off: a leap off whenever there is a landing); "jump to
                                    # platform only if there is exp to be had there that outweighs the mobs above, else go through the mob and
                                    # take damage as I do" (the user, 2026-12-27)
    touch_most: float = 1.4         # a touch takes at most this x the kind's `touch_damage` (docs/game_rules.md B1: the attack x 1.2-1.4, less
                                    # what our defence takes off: no fact, left out)
    leash_s: tuple = (36.0, 44.0)   # off the marks: shots at what is there hold us this long at most, then home (PLAN-utility's
                                    # leash; V5), drawn anew each time ...
    leash_own: bool = True          # ... THE SWITCH of MV-4b part 5: drawn from how long the user still shot after a fall off their platforms (the
                                    # brain style's `leash`), not from `leash_s`; a style without it: `leash_s`
    where_again_s: float = 0.5      # going or staying: the place is chosen again this often, and at once when the mobs in
                                    # view change (at a yield point only)
    where_same_px: float = 40.0     # a place chosen again whose point moved less than this keeps its way (the mob walks)
    walk_on: bool = True            # THE WALK GOES ON THROUGH THE LAST KILL (PLAN-movement V7; combat.py): the next place is
                                    # chosen and its walk key goes down while the last star flies. `--no-walk-on`: off
    walk_on_s: float = 0.45         # ... this long before the body is free at most (the amendment's forecast was made
                                    # with it: walking at 63 % of the last kills, the user on N5 57 %)
    walk_on_edge_s: float = 0.4     # ... not with our floor's end this near on that side (s at our walk speed, as the one below)
    walk_on_clear_s: float = 1.0    # ... nor with a mob there that will survive, its body this near or nearer
    behind_s: float = 1.5           # a mob behind us that we walk on past is let be until it was this long not behind us with a shot on offer (the player's
    #                                 meetings were counted so: tools/brain/mv4_t_behind.py)
    hop_off_s: float = 0.1          # on the marks a jump-shot's landing is judged from this much walk either side of where it
                                    # is planned to take off
    where_seen_s: float = 0.35      # a live mob is in view while its last sighting is this young (a frame or two missed)
    respawn_s: float = 7.083        # births come this long after the last ones, when something died since (docs/
                                    # game_rules.md E2: p50 7.08-7.12 on five captures; `round_s` above stays the platform
                                    # rate's own)
    block_px: float = 100.0         # a spawn point fills only with no mob of its own kind this near (game_rules E1; N5:
                                    # 0.35 % of the free ones and 0.00 % of the blocked ones a round)
    where_rounds: int = 5           # r = the births a free spawn point in view a round, over this many rounds (V1); with no
                                    # birth on the marks for as many the marks are dry (V5)
    where_rate: float = 0.1         # ... r before anything is seen (R4: 0.06-0.35 by map; one player alone 0.05-0.1) ...
    where_rate_n: float = 10.0      # ... weighing as many free points as this
    where_unseen_rounds: int = 3    # a place never in view yet: the rounds it is believed to have filled for (decided)
    where_walk_s: float = 3.0       # a walker's x out of view is trusted this long, its ground for good (V1)
    where_look_s: float = 0.5       # a place in view this long is seen: what is on it, what is not (R4's arrivals)
    where_gone_s: float = 2.0       # ... out of view this long is out of view (R4)
    where_back_share: float = 0.9   # ... "in view" = this share of its standing points in the picture
    where_memory_s: float = 150.0   # c = mobs found / expected over the arrivals of the last this long (R4)
    where_barren_s: float = 7.083   # sent to a place and no shot there at the mobs counted: they are not counted from it
                                    # for a round (the lip, a mob in the punch zone)
    where_just_left: bool = True    # THE SWITCH of the clearing loop's round 1, ON since 2026-12-29, kept by the user (docs/plans/movement/clear-loop.md; where.py, THE GROUND JUST LEFT): a mob seen only on a
                                    # ground we left a few respawn rounds ago no longer hides the places out of view. How many rounds and what such a ground weighs: the style's
                                    # `where.left`; a style without it: as off
    where_forget_old: bool = False  # THE SWITCH, OFF: it changes how the bot plays and has to be measured first (docs/refinement.md). On: a walker not seen for `where_rounds` rounds of `respawn_s` is
                                    # forgotten (where.py, `known`): the births of older rounds do not count either; that number for this use is not measured. Off: only once its whole ground was looked at,
                                    # which may never come on one wider than the picture - mobs lost and seen again under new ids pile up (live, 16 minutes: 5 -> 69 remembered)
    approach_low: bool = True       # THE SWITCH, ON since 2026-12-29, a repair: a mob of our own floor within the reach sideways but too low or too high for the star's band (a slope's foot) is walked up to, as
                                    # far as the first place it can be shot from (combat.py, TOO LOW FOR THE BAND; the one-floor test's `stuck` run)
    buff_taken: bool = True         # THE SWITCH, ON since 2026-12-29, a repair: a buff's action is dated by the tap the game took, not by the first one (brain/utility/buff.py, THE TAP THE GAME TOOK): thrown into the
                                    # air at the first, the body was held believed free too soon, and two dead jump keys ended a simulated hunt (docs/plans/movement/clear-loop.md)
    rope_top_kept: bool = True      # THE SWITCH, ON since 2026-12-29, a repair: hung a pixel or two under a rope's top, up let go too soon, no shot is taken before up was pressed again (mover.py, HUNG JUST UNDER
                                    # A ROPE'S TOP): two jump-shots from the rope ended two simulated hunts (docs/plans/movement/clear-loop.md)
    refused_reseat: int = 12        # THE SWITCH, and its number (0: off), ON since 2026-12-29, a repair: so many take-offs refused running by their forecasts, none begun, and the model's body is taken from the
                                    # picture again, with a line in the log (mover.py, REFUSED AGAIN AND AGAIN). In six whole hunts 0 to 8 were refused in all; the hunts that paced: 64 to 260 running
    floor_end_held: bool = True     # THE SWITCH, ON since 2026-12-29, a repair: on a floor this way has already walked off with its take-off still ahead, the other walk key is held until the picture shows
                                    # the landing (mover.py, OFF ITS END AGAIN): the Swamp's rope at x 1177, up to 39 s of the same circle
    floor_end_s: float = 0.25       # ... s of walk: an end this near counts
    walk_on_joined: bool = False    # THE SWITCH, OFF: it changes how the bot plays and has to be measured first (docs/refinement.md). On: the walk through the last kill begins on a floor of two joined
                                    # nodes too, when the way goes on over the seam (mover.py, `first_side`). Off: there we stand until the body is free
    # ---- Rest and the hunt's limit (PLAN-utility step 5, B10; brain/utility/safe.py, rest.py) ----
    rest_body_px: float = 55.0      # our body on a rope: a line this tall over our feet (measurement 8, the rests: 60 hits)
    rest_margin_px: float = 5.0     # ... and this much more kept off a mob's body box
    rest_hop_px: float = 78.0       # A GAME RULE: a mob's hop on level ground (docs/game_rules.md C4: four kinds, n 2,371)
    rest_drift_px: float = 65.0     # ... and how far aside it goes in one, off an open end too
    rest_rope_px: float = 20.0      # a piece of a rope this long is a resting place; shorter, a climb does not stop in it
    rest_floor_px: float = 40.0     # ... and this much of a floor nobody stands on
    rest: bool = True               # `--no-rest`: no rests; the hunt's limit holds all the same
    rest_test: bool = False         # `--rest-test`, for the live check only: short rests, often (the two spans below)
    rest_share: tuple = (0.05, 0.09)    # the share of a hunt that is rest (the user, 2026-12-24: "a changing rate between
                                    # 5-9%, to model a more focused player"), drawn ...
    rest_share_s: tuple = (1800.0, 3600.0)  # ... and drawn again this often
    rest_length_s: tuple = (8.0, 90.0)  # a rest's length: the user's shortest; the cap (the user, 2026-12-10), kept
    rest_early: tuple = (0.3, 1.7)  # a rest is due when the bank holds this much of its length, drawn a rest: the play before
                                    # a rest goes with its length as loosely as the user's (rho 0.56; theirs 0.46)
    rest_play_s: float = 80.0       # ... and never before this much play since the last one, waits not counted (the user's
                                    # shortest: 81.5 s, n 19)
    dark_sight: bool = False        # `--dark-sight`: on a map with no safe place, and for the last rest with none near, a
                                    # character that has it rests hidden by it; off until the user has seen it live
    rest_late_s: float = 120.0      # due and no lull this long: urgent, at the next yield point (6 of the user's 27 began with a
                                    # mob in reach)
    rest_near_s: float = 8.0        # the places this many seconds away or less are near: one of them is taken (the user's way:
                                    # 4.0 s p50, 18 at most) ...
    rest_hop_s: float = 4.0         # ... a place hops reach costs this much more (a first value: PLAN-utility B10)
    rest_tries: int = 3             # tries at one place ...
    rest_way_s: float = 20.0        # ... and seconds, before it is left for this rest (a far one: twice its foretold seconds)
    rest_places: int = 2            # places tried in one rest before it is given up ...
    rest_again_s: float = 80.0      # ... and asked for again this much later
    rest_hit_s: float = 0.6         # a hit's HP number comes 0.42 s after it (N5): one shown this soon is the climb's
    limit: object = None            # `--limit`: None = drawn at each hunt's start, "off", or minutes (HuntBody.limit)
    limit_min: tuple = (150.0, 180.0)   # one hunt's limit, minutes from its start (the user, 2026-12-24: "a changing number
                                    # between 150-180 mins")
    limit_camera_s: float = 120.0   # our place not known for this long - the scene camera lost, our name tag hidden - ends a hunt where we stand (the user,
                                    # 2026-12-29); it holds the limit back this long at most
    window_wait_s: float = 15.0     # a card hunt: the game's window not seen in the bot's own play is waited for this long, every key up, then the
                                    # alarm (the user, 2026-12-29; it came back after 0.27-14.0 s, 9 of 9); under Control with no end
    exit_game: bool = True          # at the limit, and at an end nobody is there for, the game is exited by the user's recorded keys
                                    # (runtime/exit_game.py); `--no-exit-game`: never - the alarm, the game stays open
    exit_siren_s: tuple = (10.0, 30.0)  # an end on the spot (no safe place reached, or none to go to; an error, the tracker, ...): the siren this long
                                    # where we stand, then the exit (PLAN-utility step 5b)
    safe_end: bool = True           # an end that is not the user's goes to a safe place first (PLAN-utility step 5b; brain/utility/rest.py,
                                    # THE SAFE END); off - the simulator's own runs - the hunt stops where we stand
    safe_casts: int = 10            # ... with no MP potion left it begins when the MP is for fewer casts than this (the user: "about 10")
    gone_s: float = 1.0             # ... a last potion, or that little MP, counts once it was read so for this long: a misread moment does not
    safe_wait_s: tuple = (120.0, 600.0)     # ... and waits there this long before the exit (the user, 2026-12-29: "within 10 minutes")
    safe_way_s: float = 180.0       # ... no still hang this long since it began, or since the last one ended: where we stand (two
                                    # places of `rest_tries` tries each fit in it)
    lie_go_s: tuple = (5.0, 8.0)    # a Lie Detector is announced: this long at most on the way to a safe place, then the bot stops where it is (the
                                    # announcement lasts about 10 s; the user reached his spot 3.2, 4.5 and 6.6 s after it came)
    flee_floor_s: float = 1.0       # ... a floor counts as so much further than a rope: on one we may be pushed on
    limit_late_s: float = 60.0      # the hunt's limit has come and no lull this long: the last rest at the next yield point
    limit_way_s: float = 20.0       # the last rest: the cheapest safe place within this
    limit_still_s: tuple = (5.0, 30.0)  # ... still for this long, then the game is exited (the user, 2026-12-24: "5-30 secs")
    rest_test_play_s: tuple = (40.0, 70.0)  # `--rest-test`: the play before each ...
    rest_test_s: tuple = (10.0, 25.0)   # ... and its length


@dataclass
class Motor:
    """The execution layer (PLAN-motor.md; neuro/motor/): the key clock and the Motor."""
    use: str = "new"                # the Motor; "old": the KeyDriver (runtime/keys.py), brain v2's, which no program asks for since 2026-12-30
    link_ms: float = 5.3            # behind the board: a command's write -> Windows sees the key, the median
                                    # (PLAN-motor measurement 5: 5.27, max 8.97; the board's 8 ms poll). Re-measure
                                    # when the board, the adapter or its latency timer changes
    deadman_s: float = 1.0          # a tick this long after the last one releases everything first (the firmware's
                                    # own dead-man: 1 s without a command)
    beat_s: float = 0.1             # the board's heartbeat from `motor.tick`: at most this often
    link_retry_s: float = 0.5       # a board that does not answer is asked again for this long before its link is lost (leonardo.py; the
                                    # user, 2026-12-29: "about 0.5 s"; the one real fault answered 0.10 s after it was asked)
    spin_s: float = 0.0015          # the clock sleeps until this long before an event, then spins
    late_s: float = 0.0005          # a write this long after its due time is marked `late` in keys.jsonl
    switch_s: float = 0.0           # Python's thread switch interval while the Motor runs (0 = left as it is, 5 ms):
                                    # how long the clock's thread can wait for the interpreter while the hunt loop
                                    # holds it. Measured with no board (tools/hw/motor_bench.py none, 2026-12-08),
                                    # written after the due time p99 / max: the real perception 0.013 / 0.015 ms as
                                    # it is, 0.34 / 0.43 at 0.5 ms (and the tick 3 % slower); 10 ms of pure Python
                                    # in every 16 (`--load burn`) 8.8 / 9.1 ms as it is, 0.09 / 0.11 at 0.5 ms
    timer_ms: int = 0               # Windows' timer resolution asked for while the Motor runs (winmm.timeBeginPeriod;
                                    # 0 = left as it is): measured under `--load burn`, no gain beside switch_s
    style: str = ""                 # the style file the gestures are drawn from (`styles/<name>.json`, built by
                                    # tools/brain/style_fit.py); "" = none: the Motor is its shell, the old verbs only
    frame_s: float = 1 / 30         # the bot's frame period for the Motor's frame rule (PLAN-motor E7): the bot looks
                                    # 30 times a second (the rate session's `bot_fps`, branch bot-fps, when merged)
    smooth: float = 0.25            # a draw's times are moved by this x their spread among the instances (library.py)
    noop_jumps: bool = True         # a gesture also makes the jump presses that do nothing which its recorded
                                    # instance holds (a second press in mid-flight: 2-8 % of the user's jump presses),
                                    # so at the user's own rate, each let go before the landing. On: the user,
                                    # 2026-12-11 ("keep the missed jumps and quirks like these exactly for humaness")
    swing_end_s: float = 0.04       # a swing's end is known this well (PLAN-movement V8): a jump at a told moment (the mover's)
                                    # is pressed this long after it at the least - in the swing the game loses it
    turn_step_s: float = 0.03       # A GAME RULE (docs/game_rules.md A5): a walk key turns us at the game's next 30 ms step, so a throw goes the new way for certain only when its key
                                    # comes this long after it (measured: 292 of 293): an answer's gesture (motor.py, AN ANSWER) that has them nearer is drawn again
    turn_wire_s: float = 0.008      # ... and what the path to the game can take off it: the board hands its keys on every 8 ms (docs/arduino.md), so two of them can come up to 8 ms nearer than they were sent
    turn_alone: bool = True         # THE SWITCH, ON since 2026-12-29, a repair (motor.py, THE TURN BEFORE THE THROW): no shot of any kind that has to turn us is thrown before its side's walk key has been down alone for
                                    # `turn_step_s` + `turn_wire_s`; the brain offers no shot at an offset too early for its own turn (combat.py, THE ATTACK KEY TIMED IN THE JUMP). Off: only an answer's
    turn_unsure: bool = True        # THE SWITCH, ON since 2026-12-29, a repair (neuro/facing.py, NOT SURE): a walk key alone for less than `turn_step_s` leaves the side we face not sure, and the next shot presses its arrow. Off:
                                    # it turns us at once
    back_after_s: float = 1 / 60    # A GAME RULE (docs/game_rules.md A4, measured 2026-12-12): the backward jump-shot's
                                    # turning key one game frame or more after the jump key-down, or the take-off sees
                                    # both direction keys and the hop can go nowhere. The cut (tools/brain/style_fit.py)
                                    # and the draws (library.py) leave out an instance with it earlier (the user,
                                    # 2026-12-12: PLAN-utility step 2a, answers 3 and 2 - this gesture only)


@dataclass
class MotorCheck:
    """`python -m neuro motor-check` (runtime/motor_check.py; PLAN-motor step M3): the scripted run's list. Every
    press's own timing is the Motor's (the style file); these are only what is asked and the waits between parts."""
    style: str = "yoav-thief-m2fit"  # the style file when config Motor.style names none (`styles/<name>.json`)
    seconds: float = 150.0          # the run's cap (the list takes about a minute; M3: "about 90 s")
    walk_s: float = 3.0             # a walk key down at least this long, each way ...
    walk_more: float = 1.08         # ... drawn up to this x longer
    turns: int = 4                  # taps of a walk key, the sides in turn
    jumps: int = 6                  # jumps in place, one run
    walk_jumps: int = 6             # jumps with a walk key down: half to each side, each half one run
    shots: int = 12                 # the run of jump-shots at nothing
    ground_shots: int = 3           # the attack key alone, the sides in turn (the facing belief, by the user's eye)
    held_casts: int = 4             # the attack key kept down through this many casts
    back_shots: int = 12            # the part `back` (PLAN-utility step 2a; the user's OK 2026-12-12): backward jump-shots
                                    # (gestures.BackShot), half to each side - `back_run` hops one way, as many back;
                                    # of each side's, the first half fresh (the gesture presses the walk key away),
                                    # the rest walking away (that key held `lead_walk_s` before each is asked)
    back_run: int = 6               # the backward hops one way before the part turns back (6: all of a side's at once)
    only: tuple = ()                # the parts played (`--only back`), with settle, place and end; () = the whole list
    pause_s: tuple = (0.7, 1.4)     # between two parts (drawn)
    turn_gap_s: tuple = (0.35, 0.8)  # between two gestures that do not follow each other (drawn)
    lead_walk_s: tuple = (0.5, 0.7)  # a walk key is down this long before the first walking jump is asked (drawn):
                                    # the hop is `us.hop_px` only from the walk's full speed
    settle_s: float = 0.5           # a part begins once we are seen standing this long
    lost_s: float = 0.3             # we are not seen this long (our tag, or the scene camera) -> every key up, and
                                    # the part starts again when we are seen standing
    edge_px: float = 60.0           # a walk key down this near the floor's end ahead -> every key up, stopped
    place_tol: float = 0.15         # the list starts within this x `us.walk_speed` px (a second's share) of its spot
    potion_wait_s: float = 2.0      # an MP potion's step is waited for this long at most
    # ---- the card (`motor-check --card`, PLAN-motor M4b: the game on the second PC, seen through the capture card)
    late_jumps: int = 12            # the part `late`, first in every run through the card: jumps in place, each asked
                                    # once the one before has landed; L = the median of key -> first air look ...
    host_takeoff_lag_s: float = 0.038   # ... less the host's own (M3's two runs, 47 take-offs: the key's "sent" time
                                    # -> the first air frame, as `us.takeoff_lag_s`)
    late_band_s: tuple = (0.030, 0.110)  # L outside it: the run ends there (PLAN-motor stop rule 12)
    late_takeoff_s: float = 0.6     # a jump key made standing with no take-off seen this long after it: the run ends
                                    # (stop rule 11: a key the picture must show and does not)
    # ---- a hunt's L through the card, no start jumps (card/lateness.py; PLAN-card-hunt C5b): the band, the host's lag and
    # `late_takeoff_s` above are its too
    late_start_s: float = 0.065     # begun here when there is no last hunt's value (21 hunts of 2026-12-21: 55-86 ms)
    late_weight: int = 6            # the start value counts as this many jumps in the median
    late_step_s: float = 0.001      # L moves by this much a look at most
    late_stop_n: int = 12           # from this many jumps in play on, their median outside the band ends the hunt
    after_s: float = 3.0            # looks kept after the run has stopped (F8, the guard, the list's end), nothing
                                    # pressed: where we stand once every key is up (M4b's stop rows)


@dataclass
class Body:
    """OUR BODY'S RULES (neuro/nav/body.py; PLAN-movement V8): the game's, the same for every character - each with its line in
    docs/game_rules.md, where it was measured and on what (its section is named here). What is the CHARACTER's - the walk,
    climb and jump speeds, with the gravity - comes from the facts registry (`body.motion_of`), never from here."""
    walk_force: float = 1400.0      # px/s^2: a walk key pushes (A1) ...
    walk_drag: float = 800.0        # ... and with none, or in a swing, the body slows (A1)
    fall_cap: float = 670.0         # px/s (A4)
    kick: float = 0.8               # x the walk speed: what a side held at the jump adds, the walk speed at most (A3)
    kick_s: float = 0.0225          # s after the jump key: the keys down THEN are the jump's (A3)
    land_keep: float = 0.44         # x the sideways speed: kept at a landing on level ground (A5)
    rejump_s: float = 0.4           # s: a jump key down at a landing jumps again when it has been down this long (A5)
    swing_late_s: float = 0.020     # s: a jump key in a swing is lost, but for the swing's last ... (A3)
    drop_hop_px: float = 10.5       # px up: down + jump begins with a small hop, no sideways speed (A6)
    drop_deep_px: float = 600.0     # px: the next floor under us at most this far down (A6)
    same_px: float = 4.0            # px: a floor's end this near another floor's height is walked across (A2)
    side_px: float = 25.0           # px inside the map's outermost footholds: a flight is held there (A9)
    rope_ahead_px: float = 24.0     # px: in the air a rope still ahead of us is caught this far off (A7) ...
    rope_behind_px: float = 19.0    # ... one already behind us (A7)
    rope_ground_px: float = 22.0    # ... standing (A7)
    rope_hand_px: float = 5.0       # px over our feet: that point must be under the rope's top end (A7)
    rope_low_px: float = 0.5        # px: in the air our feet are at most this far under its lower end (A7)
    rope_up_px: float = 16.0        # px over our feet: standing, up takes a rope that hangs down to there (A7)
    rope_pull: float = 700.0        # px/s: the pull onto the rope (A7)
    rope_top_s: float = 0.06        # s after climbing out at a rope's top in which a jump key is lost (A7) ...
    rope_stand_s: float = 0.033     # ... and a walk key moves nothing (A7)
    leap_side: float = 1.3          # x the walk speed: a leap off a rope, sideways (A7) ...
    leap_up: float = 0.5            # x the jump speed: ... and up (A7)
    throw_px_s: float = 264.0       # px/s: a mob's hit throws us sideways, away from it (B2) ...
    throw_up_px: float = 19.0       # ... px up (B2) ...
    throw_held: float = 1 / 3       # ... x the sideways speed with a walk key held against it (B2)
    # ---- the model's own, no rule of the game (body.OURS) ----
    step_s: float = 0.0085          # s: the longest step; a key, a swing's end, a landing and a jump's top cut it
    unsure_px: tuple = (15.0, 25.0)  # px a rope is behind us: whether it is caught there cannot be told (six captures: nothing
                                    # beyond 19 px behind, and no clean limit): the forecast says "unsure"
    spread_s: float = 0.028         # s: beside the tracker three copies run, the keys this much earlier and later in two of them
                                    # (the delay believed 13-15 ms wrong then costs nearly no false flag: "G again")
    climb_told: bool = True         # THE SWITCH, ON since 2026-12-29, a repair: up or down that our key log has let go of is let go of in the copy the forecasts start from too (body.py, A KEY TOLD LATE)
    flag_px: float = 10.0           # px: a flag = the nearest copy further off than this ...
    flag_looks: int = 2             # ... on this many looks running (8 px doubles the false flags)
    seat_looks: int = 4             # looks, all in one state: the body is taken from the picture by them ...
    seat_s: float = 0.25            # ... seen within this many seconds
    blind_s: float = 0.3            # s hidden: after more the next sightings seat the body again, no flag
    hidden_s: float = 1.0           # s hidden with no change of HP: up to here the model's place is ours (89-95 % of holes)
    pull: float = 0.25              # x the gap a look: the copies are drawn to the picture
    pull_v: float = 4.0             # 1/s: ... and a flight's sideways speed by it
    feet_px: float = 1.0            # px: the tag reader puts our feet this far under the floor
    delay_n: int = 20               # the key-to-picture delay = the median of the run's last this many level jumps
    delay_rms_px: float = 1.5       # px: a level jump counts when its parabola fits this well ...
    delay_looks: float = 0.7        # ... and this share of the flight's looks saw us
    delay_most_s: float = 0.25      # s: a take-off later than this after the key is not that key's
    # ---- the link builder's (neuro/nav/links.py, PLAN-movement MV-2 session 2) ----
    link_px: float = 10.0           # px: a take-off window narrower than this is no link
    link_edge_px: float = 5.0       # px inside its window's ends: where a way counts on a take-off (a look's walk, the delay's
                                    # error and the tag's together)


@dataclass
class Config:
    check: MotorCheck = field(default_factory=MotorCheck)
    motor: Motor = field(default_factory=Motor)
    body: Body = field(default_factory=Body)
    keys: Keys = field(default_factory=Keys)
    perception: Perception = field(default_factory=Perception)
    hidden: Hidden = field(default_factory=Hidden)
    safety: Safety = field(default_factory=Safety)
    humanize: Humanize = field(default_factory=Humanize)
    nav: Nav = field(default_factory=Nav)
    track: Track = field(default_factory=Track)
    events: Events = field(default_factory=Events)
    combat: Combat = field(default_factory=Combat)
    utility: Utility = field(default_factory=Utility)
