"""The Combat goal (PLAN-utility.md B5, B6, B12; PLAN-movement V1-V7) - a FOREGROUND goal, it owns the body: which shot, to
which side, when, the walk up to a mob on our own floor, what a shot must be followed by, and - with no shot on offer -
where to go (WHERE TO GO, below; the choice of a place itself: where.py).

THE SHOTS ARE GENERATED, NOT WRITTEN OUT (B16; `shots_of`). The profile's skill on the attack role, by its `use` and
by what the facts say it allows: a `single` skill whose reach is a THROW (the registry's `us.throw_px` and
`us.throw_band`) can be cast standing or in a jump, and - the profile's `hold` - its held key casts again. That gives
five kinds of shot (for Lucky Seven: the ones of B6 and step 2a's; a skill the profile lacks, or one with no rule for
its reach - a melee swing, an `area` or a `mobility` skill: B16, not built - gives none):
    moving jump-shot     the chord with the side's walk key down: we land one hop on (`us.hop_px`)
    jump-shot in place   the chord, straight up
    backward jump-shot   the chord with the walk key AWAY from the side down at the jump key and the side's own
                         pressed in the air (PLAN-utility step 2a; the Motor's BackShot): the hop goes away, the star
                         to the side - we land one hop BEHIND. Not offered when the hands' style holds none
    ground shot          the attack key alone
    hold                 the ground shot's key kept down: the game casts again at the swing's end with no new press

THE OPTIONS, on every tick (tier 1 scores the goal by its best one), each with a gain in EXP and a time (B3, B6):
  a shot of kind k to side s  offered when a seen live mob is in the box that shot will have on s: its body box
      overlaps THE STAR'S BAND (the registry's `us.throw_band`, the Situation's text; PLAN-utility 2b-0) taken from
      our x and our feet where the game takes that shot's attack key - a ground shot's on the floor (the Situation's
      `box_floor`), a jump-shot's by THE ATTACK KEY TIMED IN THE JUMP (below) -; in each a mob whose CENTRE is behind
      us there is no target of that side - it is the other side's, a turn: PLAN-utility 2b-1 -, nor one THE LIP hides
      (a mob up a slope past its edge: the Situation's text, PLAN-damage D-5 - for a jump-shot at each offset, so a
      later key lifts the hand over the edge; the step's places, `_shot_from`, ask it too), and:
        ground shot   no mob in THE PUNCH ZONE of s (`_punches`): a seen live mob at the floor's height whose centre
                      is from `game.punch_back_px` behind our x to `game.punch_px` in front of it on s - the style's
                      margin added at both ends -, from where the cast will find us. There a claw cast from the
                      ground punches: no star, no MP (never offered: B5; measured, PLAN-utility 2b-1)
        moving jump   its band is taken from where its own walk and the hop have carried us by ITS attack key (from
                      the Situation's `x_off` on at the walk speed - a mob we will have passed is no target), and the
                      floor goes on one hop + the margin on s FROM WHERE THE HOP
                      WILL TAKE OFF (`_room` from the Situation's `x_off`: our x + what a walk key that is down
                      carries us on after a swing + what the gesture itself walks before its take-off - the walk
                      key's lead before the jump key and the take-off lag; no moving jump off the floor's end).
                      THE GAP DRAWN TO FIT THE FLOOR (`_gap`; PLAN-utility 2b-2, PLAN-damage D-2's fall): handed over
                      in a swing or a flight with that side's walk key down, we walk from the free moment through the
                      hands' gap to the jump key, and `x_off` holds their median gap - the Motor draws one of the
                      user's own, up to 0.70 s at the 0.6 s tier (+112 px at the final state's walk). With the floor's
                      end near, the span of gaps that keep a hop + the margin from the take-off goes with the `Play`,
                      and the Motor draws one of the user's instances inside it (the crossing's lead does the same);
                      with the end far, none - the draw is as ever. No offer is taken away
        a jump with a walk key about   a jump-shot that must TURN first needs a hop's room on s too: its own turn
                      tap can still be down at the jump key, and then it travels a hop (PLAN-motor M3's finding).
                      So does a jump-shot in place made while a walk key is down or planned and not yet let go (the
                      Situation's `drift`: the doubt turn tap, a walk we are about to stop) - room to THAT key's
                      side, as a turning one's; the jump is not held back for the key (PLAN-utility 2b-1b)
        backward      its band is taken from where its hop has carried us BACK by its attack key (`x_cast` less the
                      walk speed x its offset, less what `x_cast` holds of a move that way already); its target must be
                      in front of our feet where we stand now too (the user, 2026-12-12); the floor goes on one hop
                      + the margin BEHIND us, on -s (no backward hop off the floor's end);
                      made facing -s it is the target's one turn (the turn's time is added); no approach saving
        hold          only to the side of the ground shot whose key is down, at a decision made while that swing
                      runs, and - a cast from the ground - with no mob in the punch zone of s. It is no option at
                      the start (B6): a hold begins as a ground shot (below, THE HOLD)
        a turning shot   a jump-shot in place or a ground shot to the side we do not face is judged from where the
                      game takes ITS attack key: its own turn tap is a walk key and walks us toward that side first -
                      its band, its near end, the target's distance and - a ground shot - the punch zone are read from
                      there (PLAN-utility 2b-1b, the sixth change: a mob 65-90 px in front at the choice is nearer
                      than the band's start where the key is taken). A ground shot's: the Situation's `x_turn`; a
                      jump-shot's: THE TURN TAP FITTED TO THE MOBS (below)
        a turn        a shot that must turn is not offered at a target we already turned for while no cast has
                      begun since that turn: ONE TURN, THEN A CAST, before another turn at the same mob - no
                      left-right-left (rules/brain.md). THE TURN MARK (`turned`) is set when a turning shot is
                      handed over and clears at the first cast after it, hit or miss, whatever that cast reached
                      (the user's rule, 2026-12-13; "just turn again with no cast" is not built). A turn with no
                      shot (the doubt tap) sets none; a turning shot the Motor refused or the Door took back before
                      any of its keys went out never turned us - its mark goes with it. A turn costs its time and
                      the habit is against it
      THE ATTACK KEY TIMED IN THE JUMP (`aims`; PLAN-damage D3): the jump lifts our feet, and the band with them, so
              which mobs a jump-shot can hit hangs on its offset, the jump key -> the attack key. The band is asked for at
              every offset of the pool the Motor draws this gesture from (the hands' own, in the gesture's context; a
              chord whose attack key comes before config `off_min_s` starts no jump and is left out): a mob is a
              target when a share `off_share` or more of them bring the band onto it - `off_deep_px` deep where that
              share does. The span of those offsets goes with the `Play`, and the Motor draws one of the player's
              instances inside it, by their tempo as ever: early at a low mob close by, late at one on a platform
              above. The shot's distance is read at the span's middle, its depth is the median of the span's.
              One array operation for every jump-shot and side
              NONE TOO EARLY FOR ITS OWN TURN (config Motor.turn_alone; motor.py, THE TURN BEFORE THE THROW): a throw flies the new way only when its arrow has been down alone for a step of the game.
              The tap and the attack key are drawn apart, and the shortest tap - the player's own that begins 15 ms after the jump key, chosen because it hardly walks - was asked with an attack
              key from 7 ms on. So with the switch on an offset before the chosen tap has turned us is none of that shot's, a backward shot's offsets are those of the instances that turn in
              time, a tap that never can is left out, and of the moments at a step's end only those that turn us are drawn
      THE TURN TAP FITTED TO THE MOBS (`tap`, `hop_of`; PLAN-damage D3, its speed D-6): on the ground the tap pushes
              at the game's walk force from its down + `game.walk_start_s` while it is down (the walk drag slows us when
              it is up); at THE JUMP'S MOMENT (`game.kick_s` after the jump key) a tap still down adds `game.jump_kick` x
              the walk speed, capped at it (RU's rule), and the air keeps that speed. So a tap held through the jump
              hops about a hop whatever its lead, and one let go before it hardly moves; sliding away at its down (a walk
              key away from it let go first: the user's own turn) the kick cancels the slide. Of seven of the hands' own turn
              taps, by their lead, the SHORTEST ONES that end on the fewest surviving mobs are kept; their span of
              leads goes with the `Play` (none when every tap is as good), and where the shot is cast and where it
              ends are read at their middle
              TWO SORTS (PLAN-movement MV-4d; config `turn_sorts`): a tap HELD THROUGH THE JUMP is kicked off and hops, one LET GO
              BEFORE IT hardly moves (168 and 34 of the user's 202: 74-120 px, 24-69). Told apart by their lead alone the
              forecast was one tap's and the Motor drew one of the other sort: about half of the turning shots "in place" of
              two live hunts came down over 30 px from it. So the seven are taken of each sort; the sort with a tap that ends on
              the fewest surviving mobs is chosen - as good: the user's usual one, held -, foretold, and named to the Motor by
              the key's up as well
      A HOP FROM A STAND OR A TURN (`_go_off`; PLAN-movement MV-4d; config `hop_real`): a moving jump-shot whose side's walk key is not down yet
              presses it the hands' lead (about 0.1 s) before the jump key. Its take-off and its speed are the turn tap's physics
              with the key kept down: a walk the other way is slid out first, then the push, then the kick. Foretold at the
              full walk speed it came down 45 and 54 px (p50) short on two live hunts, after a walk the other way
      target  = the nearest seen live mob of that box
      gain    = the chance it lands (value.chance: the style's margins at the band's far end and at its upper and
                lower edges - how deep the target's body is inside it) x the cast's worth - the
                mob kind's EXP / the casts it still needs (value.casts_left: the run's `hits.<kind>.<skill>` fact,
                else the style's value for that recorded character and kind, else 2, x its HP meter's share)
                A CAST IN FLIGHT COUNTS (`flights`: each cast's star until its effect is seen - its mob's meter
                steps, or the mob is dying or gone - or config `flight_seen_s` after the flight line's moment, a
                miss: a killing star's die pose is seen 0.03-0.13 s after that moment, and a mob dropped at it was
                shot at again - 2b-2 offline, `dying`): its mob needs one cast less, and a mob our stars in flight
                will kill is no target - the next one in the box is (none: no shot to that side); the step away,
                the crossing and the touches read the same count. `trust` False (a comparison in open loop) counts none.
                + (a moving jump) rho x the walk seconds the hop saves toward the next mob beyond the reach on s
                - rho x the style's `touch_s` (x config `touch_times`) x THE TOUCHES (PLAN-damage D2, `_touching`): one for every seen live
                  mob at the floor's height that will SURVIVE - it still needs a cast after the ones in flight and
                  this one - and whose body is within `touch_px` of where THE SHOT'S OWN MOVEMENT ENDS: a moving
                  jump one hop on from its take-off; a backward one one hop behind; a turning ground shot where its
                  turn tap has walked us; a turning jump-shot "in place" where its tap carries the jump; any other
                  where the cast finds us. THE BODY IS TAKEN WHERE IT WILL BE THEN (MV-4b; `walked`, `_ends`): walked on at the
                  mob's own speed until that movement ends - a jump-shot's landing, a shot from the ground its swing's end -,
                  config `touch_ahead_s` at most, turned at its floor's ends; one that stands or was just hit stays. The choice is
                  made about 1 s before the landing, and of 49 real landings by a survivor 15 were missed because it had moved.
                  THE SHOT'S OWN TARGET WALKS ON ONLY UNTIL OUR STAR IS THERE (MV-4d; `_star_in`; config `touch_star`): the first
                  one in the air at it, else this shot's own, by the flight line - it stops it. Foretold as every other mob, it
                  had walked on past us: 8 of 52 jump-shot hits of a hunt were by such a one.
                  At a jump-shot's landing "within" is config `touch_land_px`, the harm's edge
      time    = a jump-shot: the cycle - the body's free moment (the later of the swing's end and the landing) +
                the player's gap (a backward one: its own offset and gap, the hands' `back_shot`); a ground shot:
                the swing + their gap; the hold: the swing; + a turn's time
      habit   = the user's share of that kind in the situation (style.habit: the cast before a ground shot whose
                swing runs | moving in the second before | the first cast at this target or a later one | the
                target's distance in fifths of the reach) x the side's (`keep` for the side faced, 1 - keep for a
                turn), divided by the largest of the offered shots' - so the most usual shot competes with the
                approach and the wait on its value alone
  approach m on side s   m = the nearest seen live mob on OUR floor beyond the reach on s: the walk key held until
      its distance is the one DRAWN for this approach - from the user's first casts after an approach whose walk
      began with its target beyond the reach (the walks begun inside it are no approach of ours), in units of
      the reach, narrowed toward the box's far end by the likeness dial (B11) - then the shots take over (until
      then a shot at m is held back: the drawn distance and "shoot once it is inside" are one habit). The distance
      is DRAWN BEFORE THE APPROACH IS OFFERED, as the step away's, and kept until an approach begins (then drawn
      again): the walk priced is the walk made (PLAN-damage D-6: priced at the median, drawn after, D-4's walked 283 px
      through a Stump where the priced one stopped 114 px on).
      gain = the cast's worth on m - rho x `touch_s` for every other mob on our floor that will survive and whose
      body (+ `touch_px`) the walk reaches (PLAN-damage D2); time = the walk + one cycle
      THE APPROACH IS KEPT (`_approaching`): once drawn it is an action under way, like a jump - its side and its
      drawn distance stand while its mob is seen, alive, on our floor and beyond that distance. Until then tier 2
      chooses nothing while no NEW shot is offered - a shot at a mob that was on offer when the approach was chosen
      (`passed`) has been weighed against it already - and while its walk, priced on every tick from the places as
      they are now (to its mob's present place), reaches no more surviving mobs than it was chosen with (`priced`: a
      target that walks away lengthens the walk, a mob walks into it - `damage_d6` 195.86 s: the target walked 64 px
      away, the walk followed it 218 px into a Stump its shots had been passed over for); when either changes it
      chooses between the shots and going on: the wait and the other side's approach are not offered. With its mob gone,
      or at the drawn distance, every option is offered again. (Drawn again on every tick of a free body, a wait,
      the other side or a shot passed over a tick before won within a few ticks: the walk key was tapped - the live
      run of 2026-12-11.)
        TOO LOW FOR THE BAND (config `approach_low`; `_low`): a mob of our own floor within the reach sideways, at a slope's foot or its head, that the band does not reach
        from here: walked up to as well, as far as the first place on the way whose throw reaches it (its height and the lip asked there), no further. Standing, and only while where.py,
        asked, has no place for us - never against one it chose - or nobody tells us the picture.
  step away to side s    (PLAN-damage D4; `_steps`) A MOB TOO CLOSE THAT WILL SURVIVE: walk off a little and shoot back.
      m = the nearest mob behind (not on s) that will survive our stars in flight, its body within config
      `step_near_px` of where the cast would find us. THE STEP is one of the user's own (the style's `step_px`: about 32 px
      whatever the mob's distance), drawn BEFORE it is offered and drawn again once made: the option is about the step
      the hand will make, never about a median - and so is the floor, which must hold its end + `edge_px`. Offered
      when from its end on, `step_max_px` at most, some place has a shot at m (`_shot_from`: the floor's own surface
      there, the star's band at a tenth of the hands' offsets, or from the ground outside the punch zone); on the
      ground, or in a flight we planned and about to end; not while an approach is under way; not twice with no cast
      between; and while a shot is on offer not with another live mob within the reach on s (the user: 0 of 24).
      gain = the cast's worth on m - rho x `touch_s` for every surviving mob the walk reaches or ends beside;
      time = the walk to that place + a turn + one cycle; habit = the style's `step_habit` beside the most usual shot's 1 (config `step_refit`: its `step_refit`, the same number
      fitted again on this character's newer play, at the price a touch has now; the older recordings left out give 0.286 at that price too. It holds for that character and that price only:
      tests/test_utility_combat.py's guard is on the price)
      (Its end foretold, and a step whose mob dies: WHAT WE SEE COMING, THE END OF A STEP.)
      PLAYED as a `Walk`: its key may go down inside a swing - held through the end it walks us from that end on (31 of
      the user's 31). Nothing is chosen until the drawn step is walked (`_step_over`); then the shots choose, they alone (no
      wait, no approach: the user never waits there, 0 of 10); none on offer: on, until one is, `step_max_px` at most and never past the floor's end
      A STEP LEADS TO A SHOT (config `step_true`, off; the clearing loop's round 5)   the place promised is judged for m where it will be when we get there, walked on as for the touches
      (`_shot_from`, `when`), and a jump-shot is promised only where the floor holds a hop and its margin on either side, as the shot itself asks (`_room`). A place that holds only for the mob where it will
      be is not "on offer" since the choice (THE END OF A STEP). And no step from a mob whose shot was just declined (A MOB BEHIND US, `passing`): it is let be, unless its body will be on us (`_comes`)
      BACKING OFF (PLAN-movement MV-4d; `_back`; config `back_off`): from a mob BESIDE us - its body under the style's `back.near_px` (60)
      from where the cast would find us - 32 px end by it still, and the shot back comes down on it (of 63 live hits after a shot
      priced with a touch 19 came right after such a step, in 21 another mob on that side forbade one). There the step is one of the
      user's own backing-offs from a mob so near (`back.px`): of the ones the floor holds, those that end on the fewest surviving
      mobs, each where it will be by then, a jump's landing margin away; of these the one at a quantile drawn once a step. Its
      habit is their own (`back.habit`). Another mob on that side forbids it no more: what the walk reaches or ends beside is paid
      THE SAFE TIME (PLAN-movement MV-4d; config `safe_time`): for `safe_s` after a touch no mob can touch us. A hit is known by our HP's fall,
      `hurt_seen_s` after it (one of a buff's own cost is none; a MISS shows nothing). Until it is over a step from the mob nearest us, one of the
      backing-offs, is open either way - off it or through it, whoever else stands there, a step made before the hit or not -: what the
      walk goes through is free as far as the safe time covers it, only its end counts, beyond the mob. Once a hit
  cross to side s        (PLAN-damage D4, the user's answer 5; `_cross`) with no shot on offer and no step away: A JUMP
      OVER the nearest such mob on s - the hands' own moving `Jump` -, then the turn and the shot. Only with the body
      free and no walk key down, so that the walk key's lead is all that decides where it takes off. Of seven of the
      hands' leads the ones that land past the mob's centre, on the floor, its end `edge_px` away, with a shot at it from
      there on; of those the shortest that touch the fewest surviving mobs: their span goes with the `Play`, so
      whatever is drawn fits the floor. A touch = a body the arc does not clear (`arc`: the jump's curve over the
      floor's surface against the body's top) or that the landing is beside. Time, habit, "not twice", the walk on
      after the landing: as the step's
  wait                   nothing held, for one spawn round, worth nothing; offered always but while an approach is under way -
      while the brain has no picture of the map only (`Situation.view` None: the open loop, one floor); else `linger`
  go to a place, linger  WHERE TO GO, below
Tier 2 (tiers.choose) picks at a DECISION POINT: `lead_s` (0.2 s) before the body is free - so the next shot is
handed to the Motor with the anchor "free" and a run keeps the swing + the player's gap on any character (PLAN-motor
E4, E7) - and on every tick while the body is free. NOTHING IS RE-PLANNED IN THE AIR OR IN A SWING: before that
moment no decision is made (the legs are held; potions still fire beside it). A shot that must turn while a swing
runs waits for the swing's end (or is timed from it: WHAT WE SEE COMING): the game drops a direction key tapped inside a swing - so does an approach's walk
key (not first pressed inside a swing) and the turn tap of a doubted facing. Before a shot to the other side the
walk key that is down is let go first: never both walk keys down at a chord. A BACKWARD shot lets a walk key toward
its mob go first; the one away from it (walking away) is the gesture's own - it lets it go -, and after it no walk
key is ours and we face its side (the Motor's planned keys: its side's key pressed in the air). The side we face is
the Situation's: with the Motor, the side its PLANNED walk keys give (the keys sent lag a gesture just handed over by
a tick or two). NOT SURE OF IT (the Situation's `unsure`; config Motor.turn_unsure): an arrow was alone for less than the game's step, so neither side is believed; a shot to either
presses its arrow and is judged as one that turns, neither with the better habit. The turn mark holds: the arrow pressed again to the side it was pressed to is no second turn, the other side's is.

WHAT WE SEE COMING (PLAN-movement MV-4f; `answers` in the style: the user's own, 0.02-0.6 s from the moment to the attack
key). A shot whose moment is known before it comes is timed from that moment by one of the user's own answers (the Motor's
anchor "answer": none of its keys before the moment, an answer too fast for the gesture or for what we have seen drawn again),
not by the reaction a surprise gets; a step's end by one whole moment of theirs (the anchor "change"):
  A TURN IN THE SWING (config `answer_turn`)   a shot that must turn, chosen before the body is free, is handed over then; the
      moment is the body's free one, and its turn tap walks us whole from there on (the forecasts: `cap`). A backward shot turns
      in the air: as ever
  THE END OF A STEP (config `foresee_end`; `_foresee`; the clearing loop's round 2)   the step away is our own walk: when it will have made the drawn px is known from our place, our speed and the
      push of the walk key (the Situation's `reach`), never past `step_max_px` or the floor's end. What follows is done as in ONE MOMENT OF THE USER'S OWN (the style's `changes`, their steps walked to the
      end on the ground; drawn when the step begins, `_moment`): the walk key comes up at that end, the shot's own goes down so long after it - mostly before it is up, no stand between them -, the
      attack key so long after it, and the shot's walk key is a tap as long as theirs (a moving shot keeps it down); where theirs was slow, it is their tap and their short stand. While it is
      told the shots are the ones on offer FROM THERE BY THAT MOMENT (the look as if decided then, `Situation.change`; a moving hop with our walk slid out first, `_go_off`), and from `lead_s` before it the
      one chosen is handed over at once (the anchor "step_end"); none on offer: another moment is drawn for the next look. ONLY WHAT WE COULD SEE COMING: that one end is told, the drawn length's, the
      longest step's or the floor's, whichever is first - once it has come with no shot handed over nothing is told of this step any more -; the shot turns by its own walk key, at a mob known when the step
      began, and it has been on offer from that end for one of the user's reactions before its first key (`_came`; `Step.react`, drawn a step); no hit since the step began, the facing not doubted.
      Everything else is chosen at the end, as a surprise, with its reaction (a choice that keeps the walk key: again among such). Taken back, the step goes on.
      And A STEP IS OVER when no mob that will outlive our stars in flight has its body within `step_near_px` of the way it has walked (`_beside`), a walk after a crossing too: then everything is
      chosen, as a surprise. The end of an approach is not foretold: its walk key goes toward the mob, there is no change of keys in it, and where it ends is the mob's walk as much as ours
  A ROPE'S TOP (config `answer_top`; `_topped`, `Mover.out`)   the first shot after a climb out at a rope's top, at a mob that was in view from
      the rope; the moment is the last look that shows us on the rope, as the user's answers were read. Only when a shot is on offer
      the moment the way can be left: one that comes on offer later is a surprise
  and THE CHOICE IS MADE AGAIN (`_recheck`; an intent `TakeBack`) when, before its first key is out, a mob has hit us - thrown up
  with no jump of ours, or our HP fell -, or by our fall as it is now we shall not be down when its jump or attack key is due, or the mob it is for is gone, dying, behind us or out of the star's band - or, for a
  shot from the ground, a mob is in the punch zone - or, before a step's end, a mob nobody knew of is there. The new one is chosen on the next look.

THE HOLD (B6, measurement 7: a hold starts standing, with a ground shot). At a ground shot's press the brain asks
tier 2's own rule whether, as things stand, the hold would win at this cast's end (`_plant`: the hold against the
other shots, with the target one cast further); if so the finger is PLANTED - the Motor's held shot, two casts - else
it is a tap; a target that needs one cast only is always a tap (B6), and so is a press with a mob in the punch zone
(the hold is not offered there, so it cannot win). The press may be one handed over in the air of our own jump, for after its
landing (config `plant_air`; looked at again like WHAT WE SEE COMING). While a planted key is down, each decision point chooses between
"hold" - the key stays down one more cast (`Keep`) - and any other option, which lets the key go (`LetGo`); the hold
also ends when no mob it can hit is left in the box in front, or when a mob is inside the punch zone - the key's
next cast would punch (PLAN-utility 2b-1; 2a's live run, 30.46 s) -: it is then not offered. A mob that comes into the zone
after that decision ends it too, on any look before the key's next cast (`go_on`; MV-4b).
In OPEN LOOP (the user's keys are ours, nobody plays our intents) the hold is offered at every decision made while a
ground shot's swing runs, whatever the key does: the user's own key state would give their choice away.

WHERE TO GO (PLAN-movement MV-1; only with a picture of the map, `Situation.view`). ANY SHOT ON OFFER BEATS EVERY WAY: with one
the list is the one above, `linger` in it for the wait. With none, a step away; with no step the goal ASKS (`_ask`):
where.py's `choose` gets the live mobs in view that will outlive our stars in flight (`_counted`) and answers one place or
none. The answer is ONE option:
  approach               the place is on our own floor, chosen for a mob we see beyond the reach on that side: the approach above
  go to P                the way to it (mover.py): an intent a tick (`go_on` -> `Go`), its keys the way's own; in a swing its first
                         walk key goes down `walk_on_s` before the body is free. The walk key that was down is handed over with the body: ended,
                         the way lets go of what it held, and of that key when it had asked for nothing yet (`loose`), another goal taking the body on
                         that very look too (`stop`)
  linger                 no answer - no place is worth going to: the player's idle moves (idle.py) - legs along the floor, stands, a change to another marked
                         platform (a `go` like any, its place `Where.change`'s) -; what comes on offer meanwhile is answered after their delay;
                         worth the births believed on the place we stand on in one round
  out of hiding          our name tag is hidden longer than the body model's place is good and no way is under way (`_hidden`):
                         back the way we came, and not out after some seconds the other way
ASKED ONLY AT A YIELD POINT (and by THE WALK THROUGH THE LAST KILL, below): standing or on a rope with the body free, never in the air (an answer from before a jump is
forgotten there), and on a way only where the mover can be left (`Mover.leavable`: not between a jump key and the
landing); again when the live mobs in view change, every config `where_again_s`, and at once after a way or a shot. A way
is left for a shot, a step or an approach that comes on offer, for another place - only when where.py's margin gives it up
- and to stay. A move of it that fails or lands elsewhere is a line (`links`: how often each did), plans again from where we
are and bans nothing. A way that ends where the band reaches a mob and still no shot is on offer (a lip, the punch zone):
that mob is not counted from that place for a while (`Where.no_shot`).
THE WALK GOES ON THROUGH THE LAST KILL (V7; `_walk_on`; config `walk_on`, off by `--no-walk-on`): with it on, where.py is asked
WHILE THE LAST STAR FLIES too - in the last `walk_on_s` before the body is free, in a swing or a flight - when nothing is left
to do here: no shot, step or crossing on offer, no way, step, approach or hold under way, nothing
handed over on this tick. The answer (kept until the mobs that will survive change, or `where_again_s`) gives one thing only:
the SIDE of its way's first walk - toward the take-off DRAWN for its first move, or along our own floor - and that key goes down
now: held through the swing's end it walks us from there on, as the user's does; the same place chosen at the yield point goes on with that very
way and that take-off, so the walk does not turn round again (PLAN-movement, the amendment, section 3). Not when our floor ends close by on that side or a mob that will survive is in the way (`_walk_blocked`). What is gone to is still chosen at the
yield point, by the same margin: the way takes the key over; a shot that has come on offer, or staying, ends it.
A MOB BEHIND US (PLAN-movement MV-4; `_behind`): with a walk or a hop of ours going to one side and shots on offer only to the other, the bot turned round for 91 % of
the mobs, the user for half of them, and it threw backward for every one that only a backward shot could reach. So whether it is shot at is drawn once a meeting, at the
user's own rate (the style's `behind`: a mob on our own floor, on another; where ONLY backward shots are on offer - standing too - the rate of those). One passed is let be
while it is there and `behind_s` longer, and not counted for where to go unless there is no other. Never passed: a mob that has reacted to a cast of ours, and (config
`step_true`) while a step away is under way the mob it is from: the step was chosen to shoot back at it. Every other mob behind us is met by our walk as any is. At likeness 0
every shot is taken, in open loop nothing is drawn, and without a map there is nowhere to go on to.
THE MARKS (platform mode, `Where.home`) fence what is GONE TO: every place chosen is on them, and off them no approach is
offered. A shot is not fenced by its MOB: from a mark at a neighbour's mob, and on the way home. But on the marks a jump-shot
is judged by where it LANDS (`_stays`): one whose hop - or whose jump straight up, under a low step - comes down on a floor
that is not marked is not offered. OFF THE MARKS (a fall, a throw by a mob,
a move that landed elsewhere) the way home is the answer; past the drawn leash no shot is taken any more: how long the user still shot after a fall
off their platforms (the style's `leash`: 9-25 s). They shoot while they go, and were nearly home at that last shot (the style's `leash_left`, 2.7 s of the way), so
the seconds of the way still ahead of us beyond those count with it. Config `leash_own` off: `leash_s`, and the way's seconds come after it.

THE EXPECTATIONS (B12; each a line for the hunt's log, `lines`) - from the casts our keys began (Situation.casts):
  the MP step   a cast with MP for it expects an MP fall of the skill's cost (the registry's; up to config
                `mp_recover` less: the recovery tick in one repaint) within `us.cast_lag_s` + 0.2 s + a frame period
                (0.35 s + a period until the lag is measured). Another fall: a `profile` line - the cost is not the
                profile's; `bad_cost_stop` running: a stop. None: the cast is counted; a step of the cost that comes
                after its window, up to `mp_late_s` after its key-down, is its LATE step and the count starts again
                (a regen tick in the same repaint, a key-down the swing swallowed: 2a's live run, steps 0.43-0.74 s
                late). `no_cast_stop` running AND no step of the cost for `no_cast_quiet_s` -> out of stars: a stop
                (stars gone = the game throws nothing; the user, 2026-12-13). A CAST THAT MAY HAVE PUNCHED IS NO EVIDENCE
                ABOUT THE STARS (PLAN-movement MV-4b): a punch throws no star and costs no MP. One with no step is judged
                config `punch_look_s` after its key; with a tracked mob in the punch zone (the facts', from our place and side
                of the same look) at any look until then it is not counted: it adds nothing to the casts running and does not start
                their count again. A punch is a cast FROM THE GROUND: looks in a jump of ours do not ask for the zone, and a cast whose
                first look config `punch_air_s` after its key is in one was thrown from the air - it counts, whoever we land beside
                (with the stars gone nothing dies, the mobs gather and every jump-shot over them ends in the zone: up to 37 s to
                the stop). Standing at that look the chord's jump never left the ground.
  the reaction  a cast with a mob in the box in front expects that mob to react - its HP meter appearing or
                falling, or its death - by the flight line's moment (config Events.flight: the hit pose's share of
                the swing + the star's flight to it + the run's lag) + `react_margin_s`. None on `dry_casts` casts
                running: the facing is DOUBTED (a belief: the game drops direction keys) -> a turn tap to the side
                we believe we face, then on.
  stuck         `stuck_s` with no cast, no move and no EXP while a mob is known: a `stuck` line (a gate counts it). Not while
                we stay on the marks (platform mode: `linger` with no place worth going to) nor on a climb or waiting under a rope's top, nor in a rest (`hold`:
                while the Rest goal has the body this goal offers nothing, and no clock of it runs).

FOR THE LOG (PLAN-dashboard D1; nothing here reads them back): `rows` = what an option's row carries on every tick -
a shot's and a move's `x` (where the game takes its attack key) and `x_end` (where its own movement ends: the place its
touches are counted at, above; PLAN-damage D-6) among them;
the terms, as they stood when this tick's options were made, before its choice: `turned` = the turn mark, `due` = a
choice is due, `state` = what the goal is doing (`state`), `step_end` = when a step's walk key is foretold to come up (only then); `events` = ONE LINE A CAST - the shot handed over last and its mob, and
the result by THE REACTION above: hit, no reaction, no mob in the box, or not judged (a pause, the hunt's end).
"""
import copy
import math
import statistics
from collections import Counter
from dataclasses import dataclass, field
from typing import NamedTuple

import numpy as np

from ...motor.gestures import MIN_GAP, MIN_SD, alone_of
from . import value
from .situation import OUT, band_depths, walk_on
from .idle import Idle
from .mover import EXIT_PX, TOP_PX, Mover, walked
from .tiers import Go, Goal, Halt, Keep, LetGo, Option, Play, TakeBack, Walk, choose
from .where import Counted

INF = float("inf")
SIDES = {-1: "left", 1: "right"}
BANDS = 5                       # the habit's distance bands: fifths of the reach (the last: beyond)
SAME_FLOOR_PX = 40.0            # a mob's feet this near the height of our floor: on "our own floor", as the player's meetings were counted
OFFS = 40                       # of a pool's offsets, at most: evenly by their rank
SLIDE = 5.0                     # px/s: how finely the speed we slide away with is told apart (half a px at the take-off)
TAPS = 7                        # of the hands' turn taps, and of their moving jumps: evenly by their lead
GRID_PX = 8.0                   # a place with a shot is looked for this finely
LOW_PX = 10.0                   # how finely the way to a mob too low for the band is tried
AT_FLOOR_PX = 10.0              # in the air this near a floor's line: at it
EPS = 1e-6
MOMENT_SMOOTH = 0.25            # a drawn moment's times are moved by this share of their spread (as the library's `smooth`)
JUMP_AFTER = 0.005              # s: at a step's end the jump key comes this long after the keys' change at the least
UP_S = 0.05                     # the recorded steps' px are read this long after their key-up
FLIGHT = (0.58, 0.0013)         # the hit pose: its share of the swing, s a px (config Events.flight has the weapon's)


@dataclass(frozen=True)
class Shot:
    """One kind of shot a skill gives. `row`: its row in the habit (style.py), named by the skill's `use` and what the
    hand does - never by the skill (B16)."""
    name: str
    skill: str
    use: str
    jump: bool = False
    moving: bool = False
    held: bool = False
    back: bool = False              # the backward jump-shot: the hop away from the side shot

    @property
    def row(self) -> str:
        return f"{self.use}." + ("hold" if self.held else "ground" if not self.jump else
                                 "jump.moving" if self.moving else "jump.back" if self.back else "jump.place")


class Aim(NamedTuple):
    """A mob a jump-shot can be drawn to hit (the module's text, THE ATTACK KEY TIMED IN THE JUMP)."""
    i: int                          # its index in the Situation
    lo: float                       # the span of offsets that bring the band onto it, s
    hi: float
    depth: float                    # how deep its body is inside the band there, px (their median)
    x: float                        # where the game takes the attack key, at their middle


class Tap(NamedTuple):
    """The turn tap of a turning jump-shot in place (the module's text, THE TURN TAP FITTED TO THE MOBS)."""
    lead: tuple | None              # the span of leads to draw from, s, and of ups when only one sort will do (None: any of the hands')
    x: float                        # where the jump takes off, how fast (px/s, toward the side turned to) and where it
    v: float                        # ends, at their middle
    end: float
    least: float = 0.0              # the soonest attack key it has turned us for, s after the jump key (config Motor.turn_alone)


@dataclass(eq=False)
class Step:
    """A step away, or the walk after a jump over a mob, UNDER WAY (`Combat.step`), from its choice to its end - also while the shot that follows it is handed over (`Combat.kept`), which gives it back when that
    is taken back. Made in `_take_step` alone, with everything `_foresee`, `_beside` and `_step_over` ask of it."""
    side: int
    px: float                       # the drawn length (a crossing: none, on until a shot is on offer)
    until: float                    # over then in any case
    t: float                        # chosen then
    mobs: frozenset                 # ... the mobs known then
    x0: float | None                # where its walk begins (None: a jump over a mob that has not landed)
    stood: bool                     # have we been seen on the ground since it was chosen (then the air is a throw, no landing told late)
    of: int | None = None           # the mob a step away is from: the shot back at it is never declined (`_behind`, config `step_true`); a jump over a mob: None
    moment: tuple | None = None     # the player's moment its end is foretold by (`_moment`; None: nothing is foretold) ...
    next: tuple | None = None       # ... another one, from the next look on
    asked: float | None = None      # ... drawn on that look
    since: dict = field(default_factory=dict)       # mob id -> since when a shot back at it has been on offer from the foretold end (`_came`) ...
    react: float = 0.0              # ... and how long before its first key it must have been: a reaction of the player's
    plain: str | None = None        # why its end is not foretold (None: it is)
    over: bool = False              # nobody is left to step from


def _pushed(v: float, dt: float, force: float, top: float) -> tuple:
    """A walk key down for dt s: pushed at `force` up to `top` (a speed above it is kept) -> (px, the speed then)."""
    if v >= top or force <= 0:
        return v * dt, v
    t = min(dt, (top - v) / force)
    v1 = v + force * t
    return v * t + force * t * t / 2 + v1 * (dt - t), v1


def _slid(v: float, dt: float, drag: float) -> tuple:
    """No walk key for dt s: the walk drag slows us toward 0 -> (px, the speed then)."""
    if drag <= 0 or v == 0:
        return v * dt, v
    sg = 1.0 if v > 0 else -1.0
    t = min(dt, abs(v) / drag)
    return v * t - sg * drag * t * t / 2, v - sg * drag * t


def hop_of(v0: float, lead: float, up: float, f, cap: float = INF) -> tuple:
    """THE TURN TAP'S HOP (the module's text, THE TURN TAP FITTED TO THE MOBS; PLAN-damage D-6): a walk key down `lead` s
    before the jump key and up `up` s after it (< 0: before), our speed toward its side `v0` at its down (< 0: sliding
    away). On the ground it pushes at `game.walk_force` from its down + `game.walk_start_s` (not more than `cap` before
    the jump key: a gesture handed over before the body is free) while it is down; up, the walk drag slows us. At THE
    JUMP'S MOMENT, `game.kick_s` after the jump key, a key still down adds `game.jump_kick` x the walk speed, capped at
    the walk speed (RU's rule; a speed above it is kept), and the air keeps that speed - no air control. -> (px from the
    key's down to the jump's moment, the jump's speed; both toward the key's side)."""
    top, force, drag = f.walk_speed or 0.0, f.walk_force or 0.0, f.drag or 0.0
    tau, push0 = f.kick_s or 0.0, max(-lead + (f.walk_start_s or 0.0), -cap)
    px, v = 0.0, v0
    for a, b, on in ((-lead, push0, False), (push0, up, True), (max(up, push0), tau, False)):
        a, b = max(a, -lead), min(b, tau)
        if b > a:
            dx, v = _pushed(v, b - a, force, top) if on else _slid(v, b - a, drag)
            px += dx
    if up > tau and -lead < tau and f.jump_kick:
        v = max(v, min(top, v + f.jump_kick * top))
    return px, v


def shots_of(profile, registry) -> tuple:
    """The kinds of shot the profile's attack skill gives (the module's text): () for a profile with no skill on
    the attack role, or one whose reach has no rule here."""
    key = registry.get("key.role.attack")
    sk = next((s for s in profile.skills if s.key and s.key == key and s.use == "single"), None)
    if sk is None or registry.get("us.throw_px") is None or registry.get("us.throw_band") is None:
        return ()
    out = [Shot("moving jump-shot", sk.name, sk.use, jump=True, moving=True),
           Shot("jump-shot in place", sk.name, sk.use, jump=True),
           Shot("backward jump-shot", sk.name, sk.use, jump=True, back=True), Shot("ground shot", sk.name, sk.use)]
    if sk.hold:
        out.append(Shot("hold", sk.name, sk.use, held=True))
    return tuple(out)


def hand_gaps(lib, swing: float, st: dict) -> dict:
    """The player's gaps at our swing's tier, s: `stand` / `move` = the body's free moment -> the next jump key of a
    run of jump-shots in place / moving, `back` = ... of a backward jump-shot (its own instances), `ground` = the
    swing's end -> the next ground shot, `off` / `back_off` = the chord's jump key -> attack key, of a jump-shot / of
    a backward one; `lead` = a moving jump-shot's own walk key -> its jump key (the instances that press that key
    inside the gesture and leave it down), `react` = a decision -> the first key of a gesture handed to a free body
    (the style's reaction). The medians of the Motor's own style (`lib`: motor/library.Library), so the brain's times
    and the hands' are one; with none, the brain style's first values (no lead, the gap for the reaction).
    `turn` = THE TURN TAPS, not a median: {"jump": ((lead, up), ...), "ground": ...} - of every instance the Motor
    draws a turning jump-shot's / ground shot's own walk tap from (the ones that press the walk key inside the gesture
    and let it go), that key's down before the gesture's anchor and its up after it (a ground shot's: the Situation's
    `turn_walk` takes the median of what each walks; a jump-shot's: `Combat.tap` picks among them); with no style:
    none. `move_span` = (the least, the largest) gap the Motor can draw for a moving jump-shot after a shot - its pool's
    range, which its smoothing keeps every draw inside (None: no style)."""
    out = {"stand": st.get("gap_s", 0.12), "move": st.get("gap_s", 0.12), "ground": st.get("gap_s", 0.12),
           "back": st.get("gap_s", 0.12), "off": st.get("off_s", 0.06), "back_off": st.get("off_s", 0.06),
           "lead": 0.0, "react": st.get("gap_s", 0.12), "turn": {"jump": (), "ground": ()}, "move_span": None}
    if lib is None:
        return out
    out["react"] = lib.reaction_median()
    for name, kind in (("jump", "jump_shot"), ("ground", "ground_shot")):
        p = lib.pool(kind, swing, has=("lead", "wup")) or lib.pool("jump_shot", swing, has=("lead", "wup"))
        if p is not None:                       # (the Motor's own order: the gesture's instances, else a jump-shot's)
            out["turn"][name] = tuple((i["lead"], i["wup"]) for i in p.items)
    p = lib.pool("jump_shot", swing, has=("lead",), lacks=("wup",))
    if p is not None:
        out["lead"] = max(0.0, statistics.median(i["lead"] for i in p.items))
    for name, kind, walk in (("stand", "jump_shot", 0), ("move", "jump_shot", 1), ("ground", "ground_shot", 0),
                             ("back", "back_shot", 0)):
        p = lib.pool(kind, swing, {"walk": walk, "after": "shot"})
        items = [] if p is None else list(p.items)
        own = [i["gap"] for i in items if i.get("after") == "shot" and "gap" in i]
        if own:
            out[name] = max(0.0, statistics.median(own))
        if name == "move" and p is not None and "gap" in p.hi:
            out["move_span"] = (p.lo["gap"], p.hi["gap"])
        if name in ("stand", "back") and items:
            out["off" if name == "stand" else "back_off"] = statistics.median(i["off"] for i in items if "off" in i)
    return out


class Combat(Goal):
    name = "combat"
    rows = ("side", "turn", "gain0", "touch", "kind_habit", "side_habit", "blows", "x", "x_end")

    def __init__(self, style, cfg, hz, registry, profile, likeness: float | None = None, hands=None):
        """`style`: the brain's (style.py, its `combat` part); `cfg`: config.Config; `hands`: the Motor's style
        library (the player's gaps), or None."""
        self.style, self.st, self.cfg, self.hz, self.registry, self.hands = style, style.combat, cfg.utility, hz, registry, hands
        self.events_cfg = cfg.events
        self.turn_s = cfg.motor.turn_step_s + cfg.motor.turn_wire_s if cfg.motor.turn_alone else 0.0         # how long a shot's own arrow is down alone before its throw (THE TURN BEFORE THE THROW; 0: not asked)
        self.likeness = style.likeness if likeness is None else likeness
        self.set_profile(profile)
        self.last: Play | None = None           # the last body gesture asked for
        self.again_t = -INF                     # no new decision before this (a gesture nobody played: asked again)
        self.run = None                         # the last cast our keys began: (when, on the ground, the side)
        self.shot_at: dict = {}                 # mob id -> when we last cast at it
        self.turned: set = set()                # THE TURN MARK: the mobs we turned for, no cast begun since
        self.turn_play = None                   # ... the turning shot that set the last mark (taken back: no turn)
        self.walk = 0                           # the walk key we asked down
        self.away = 0                           # ... the one a backward shot was handed to let go of (0: none was down)
        self.approach = None                    # (mob id, the shooting distance drawn for it, in units of the reach)
        self.passed: set = set()                # the shot targets this approach was chosen over (no choice again for them)
        self.priced = 0                         # ... and the touches its walk was priced with then (more: chosen again)
        self.hold_planned = self.hold_done = 0  # a planted key: the casts it is down for, the ones begun
        self.opts: list = []                    # this tick's options (the open loop reads them)
        self.lines: list = []                   # the expectations' lines, for the hunt's log (drained by it)
        self.events: list = []                  # a line a cast with its result (drained by the hunt: Utility.events)
        self.drawn = None                       # (the shot handed over last, its mob)
        self.unjudged: dict = {}                # when a cast began -> its words, until its result is known
        self.stop_reason = None
        self.stats = Counter()
        self.live = True                        # False (open loop): the expectations stop nothing
        self.trust = True                       # a cast in flight counts: its mob needs one cast less
        self._gaps: dict = {}
        self._exp: dict = {}
        self._far: dict = {}
        self._offs: dict = {}
        self._taps: dict = {}
        self._leaps: dict = {}
        self._aimed = (None, None, {})          # (the Situation, its turn tap, `aims` of it)
        self.kept: dict | None = None           # the shot handed over ahead of its moment, no key of it out yet (WHAT WE SEE COMING)
        self.hung = self.exit = None            # (the rope we hang on, this look, the mobs in view there); out at its top, nothing chosen yet: (that look, those mobs)
        self.step = None                        # the step away or the crossing under way (`Step`)
        self.pool, self.used = None, None       # the player's moments at a step's end: their spreads; the one used last (`_moment`)
        self.fore = None                        # ... its end foretold on this look: (when, the look as decided then) (`_foresee`)
        self.stepped = False                    # one was made and no cast has begun since
        self.safe, self.hp_was = -INF, None     # nothing touches us until then (THE SAFE TIME); the HP read last
        self.hurt_t = -INF                      # the last touch our HP told of
        self.shoot = None                       # the shooting distance drawn for the next approach, units of the reach
        self.flights: list = []                 # our stars in flight: [counted until, its mob, the meter at the cast]
        self.waiting: list = []                 # the casts whose MP step is awaited: [when, until, a mob in the punch zone since, thrown in a jump]
        self._survive = (None, {}, [])          # the mobs that will outlive our stars in flight, of this look (`_survivors`)
        self.unproved: list = []                # ... whose window passed with none: not counted yet (they may have punched)
        self.late: list = []                    # ... whose window passed: when (a late step may still settle them)
        self.step_t = -INF                      # the last MP step of the cast's cost
        self.watching: list = []                # ... whose mob's reaction is awaited: [when, until, id, hp before]
        self.no_mp = self.bad_cost = self.dry = 0
        self.doubt = False
        self.mp_was = None
        self.still = None                       # (since, x, exp): nothing happened since
        # ---- where to go (the module's text; None: no picture, no style for it - one floor, as in step 2)
        self.where = None                       # where.Where, set by the brain
        self.low = None                         # the mob of the approach under way, too low for the band (`_low`)
        self.nowhere = False                    # where.py, asked last, had no place for us
        self.pick = None                        # its last answer (None: stay)
        self.way = None                         # the way under way (mover.Mover) ...
        self.early = None                       # the way whose walk began in the last kill's swing: (its Pick, it)
        self.loose = False                      # a way ended, a shot refused: a key may be down that is nobody's
        self.idle = Idle(style, hz, self.likeness)      # what to do with nothing to shoot (idle.py)
        self.met: dict = {}                     # (a mob behind us, the side we were going; 0: only a backward shot) -> (when last on offer, is it shot at)
        self.moves: list = []                   # every move the ways of this run made (mover.Mover.moves' rows) ...
        self.told = 0                           # ... and how many of them the log has
        self.trip = None                        # ... and what it was begun for: {"place", "name", "since", "foretold"}
        self.asked = (-INF, None)               # when it was last asked, the mobs in view then
        self.asked_now = False                  # ... on this tick (the log's rows)
        self.next = (-INF, None, 0, None)       # the walk through the last kill: asked when, the mobs then, the side, the place and the way
        self.hurt: set = set()                  # the mobs that reacted to a cast of ours
        self.links = Counter()                  # the moves that failed or landed elsewhere, by their link
        self.off = None                         # off the marks: {"since", "leash", "said"}
        self.resting = False                    # the Rest goal has the body (`hold`)
        self.came, self.out = None, None        # the side we last walked to, seen (0: none; None: not seen since the start or a pause); our tag hidden and nothing under way: [when we walk on, the side]

    def set_profile(self, profile) -> None:
        self.profile = profile
        self.buff_hp = {int(v) for x in profile.skills if x.use == "buff" and (v := self.registry.get(f"skill.{x.name}.hp"))}      # what our own buffs cost
        shots = shots_of(profile, self.registry)
        if self.hands is not None and self.hands.pool("back_shot") is None:
            shots = tuple(x for x in shots if not x.back)       # hands that hold none cannot make it (the Motor refuses)
        self.shots = shots
        self.sure = [q for q in (self.st.get("changes") or {}).get("step", ()) if self._turns(*q)] if self.turn_s else []
        self.hold_shot = next((x for x in self.shots if x.held), None)
        self.jumps = [x for x in self.shots if x.jump]
        self.in_place = next((x for x in self.jumps if not (x.moving or x.back)), None)
        self.step_px = self._draw_step()        # the next step away, px
        self.step_u = self._draw_u()            # ... and which of the backing-offs that fit it is

    @property
    def turns_timed(self) -> bool:
        """Is a shot that turns, chosen before the body is free, timed from that moment (WHAT WE SEE COMING)?"""
        return self.cfg.answer_turn and bool((self.st.get("answers") or {}).get("turn"))

    @property
    def steps_told(self) -> bool:
        """Is a step's end foretold (WHAT WE SEE COMING, THE END OF A STEP): with the switch on and a style that holds the player's changes of key?"""
        return self.cfg.foresee_end and bool(self.st.get("changes"))

    def _moment(self) -> tuple:
        """One recorded moment of the player's at a step's end, whole: (the walk key toward the mob after the other one is up, the attack key after that, how long that walk key is a tap), s. Drawn as the
        library draws a gesture (motor/library.py): never the one used last, each time moved by a quarter of its spread among theirs, 3 ms at the least, mirrored back inside their range. One whose key was
        kept down lends a tap from another (for a shot that does not go on)."""
        v = self.st["changes"]["step"]
        if self.turn_s:                         # (theirs that turn us before the throw)
            v = self.sure or v
        if self.hz.jitter <= 0:
            change, whole, hold = v[len(v) // 2]
            return change, whole, hold or next(q[2] for q in v if q[2])
        if self.pool is None or self.pool[0] is not v:
            w = [[q[k] for q in v if q[k] is not None] for k in range(3)]
            iqr = [float(np.subtract(*np.percentile(x, [75, 25]))) / 1.349 for x in w]
            self.pool = (v, [(min(x), max(x), max(MIN_SD, MOMENT_SMOOTH * sd)) for x, sd in zip(w, iqr)], w[2])
        r, taps = self.hz.rng, self.pool[2]
        k = r.randrange(len(v))
        k = self.used = (k + 1) % len(v) if k == self.used else k
        out = []
        for x, (lo, hi, sd) in zip((*v[k][:2], v[k][2] or taps[r.randrange(len(taps))]), self.pool[1]):
            x += r.gauss(0.0, sd)
            x = 2 * lo - x if x < lo else 2 * hi - x if x > hi else x           # (mirrored back inside: none piles up at an end)
            out.append(min(max(x, lo), hi))
        if self.turn_s and self.sure and not self._turns(*out):         # (moved too near: another one)
            return self._moment()
        return tuple(out)

    def _turns(self, change: float, whole: float, hold: float | None) -> bool:
        """Is the new walk key of a moment at a step's end down alone long enough before its attack key?"""
        return min(whole, INF if hold is None else change + hold) - max(change, 0.0) >= self.turn_s

    def _draw_step(self) -> float:
        px = self.st["step_px"]
        return px[self.hz.rng.randrange(len(px))] if self.hz.jitter > 0 else px[len(px) // 2]

    def _draw_u(self) -> float:
        return self.hz.rng.random() if (self.cfg.back_off or self.cfg.safe_time) and self.hz.jitter > 0 else 0.5      # (off: no draw, so every other one stays as it was)

    def reset(self) -> None:
        """After a pause: nothing is waited for, nothing of ours is down."""
        self.finish("a pause")
        self.last, self.again_t, self.run, self.walk, self.approach = None, -INF, None, 0, None
        self.waiting, self.watching, self.flights, self.still, self.doubt = [], [], [], None, False
        self.late, self.unproved = [], []
        self.hold_planned = self.hold_done = 0
        self.step, self.stepped, self.safe, self.hp_was = None, False, -INF, None
        self.fore = None
        self.kept = self.hung = self.exit = None
        self.came = self.out = None
        self.way = self.trip = self.pick = self.early = None
        self.asked, self.next, self.loose = (-INF, None), (-INF, None, 0, None), False
        self.met = {}
        self.idle.reset()
        if self.where is not None:
            self.where.ways.forget()

    def hold(self, dt: float | None) -> None:
        """The Rest goal has the body for these `dt` s (None: it has not): its time counts nowhere here - not as `stuck`, nor off the marks, nor for
        "the marks are dry" - and nothing is offered."""
        self.resting = dt is not None
        if dt:
            if self.off is not None:
                self.off["since"] += dt
            if self.where is not None and self.where.mark_birth is not None:
                self.where.mark_birth += dt

    def finish(self, why: str) -> None:
        """The casts not judged yet get their line (a pause, the hunt's end)."""
        for tc in list(self.unjudged):
            self._result(tc, f"not judged: {why}")

    def _result(self, tc: float, what: str) -> None:
        words = self.unjudged.pop(tc, None)
        if words is not None:
            self.events.append(f"cast at {tc:.2f} s: {words} -> {what}")

    # ---- what our keys did: the run, the targets, the expectations ---------------------------------------------
    def _in_front(self, s, side: int, air: bool) -> list:
        """The mobs a cast that begins NOW can hit on that side, nearest first: the box at our feet now, then the
        one from our forecast place (a jump-shot's: our feet up by the jump's curve at the hands' median offset)."""
        out = []
        if s.x_cast is None:                    # we are not seen
            return out
        for box in (s.box[side], s.in_band(s.x_cast, s.floor_y - s.rise, side) if air else s.box_floor[side]):
            for j in box[:4]:
                if int(j) not in out:
                    out.append(int(j))
        return out

    def _track(self, s) -> None:
        f, c = s.f, self.cfg
        h = None if self.turn_play is None else self.turn_play.handle
        if s.casts or (h is not None and (getattr(h, "refused", False) or getattr(h, "cancelled", False))):
            self.turned.clear()                 # THE TURN MARK: the first cast after the turn; a turn never made
            self.turn_play = None
        p = self.last
        if self.turn_s and p is not None and p.what == "jump_shot" and p.moving and getattr(p.handle, "refused", False):
            self.last = None                    # a shot the Motor refused left no walk key down
            if self.walk == p.side:
                self.walk, self.loose = 0, True
        if self.turn_s and self.away and p is not None and p.what == "back_shot" and getattr(p.handle, "refused", False):
            self.away, self.loose = 0, True     # ... nor did a backward one let go of the key it was to: we do
        if s.hp is not None:
            fall, self.hp_was = 0 if self.hp_was is None else self.hp_was - s.hp, s.hp
            if fall > 0 and c.safe_time and fall not in self.buff_hp:
                self.safe, self.stepped = s.t - c.hurt_seen_s + c.safe_s, False
            if fall > 0 and fall not in self.buff_hp:
                self.hurt_t = s.t - c.hurt_seen_s
        if s.casts:
            self.stepped = False                # a cast since the step away: the next one is open
            if self.where is not None:
                self.where.ways.cast()
        p = self.last
        if self.step is not None and p is not None and p.what == "jump" and getattr(p.handle, "refused", False):
            self.last = self.step = None        # a jump the Motor refused: no crossing, no walk key of it
            self.stepped, self.walk = False, 0
        for tc, held, air in s.casts:
            side = s.facing
            self.run = (tc, not air, side)
            if self._planted(s):
                self.hold_done += 1
            front = self._in_front(s, side, air) if side else []
            i = front[0] if front else None
            if s.mp is not None and f.cast_mp and (self.mp_was if self.mp_was is not None else s.mp) >= f.cast_mp:
                lag = self.registry.fact("us.cast_lag_s").n if "us.cast_lag_s" in self.registry else None
                self.waiting.append([tc, tc + ((f.cast_lag_s or 0.0) + 0.2 if lag else 0.35) + s.period, False, None])
            if i is not None:
                mid = int(s.mob_id[i])
                self.shot_at[mid] = tc
                share, per_px = (self.events_cfg.flight.get(self.registry.get("us.weapon_class")) or {}).get("hit", FLIGHT)
                due = tc + share * f.swing_s + per_px * abs(float(s.mob_x[i]) - s.x) + (f.takeoff_lag_s or 0.0)
                self.flights.append([due + s.period + c.flight_seen_s, mid, float(s.mob_hp[i])])
                self.watching.append([tc, due + c.react_margin_s + s.period, mid, float(s.mob_hp[i]),
                                      {int(s.mob_id[j]): float(s.mob_hp[j]) for j in front}])
            self.stats["casts"] += 1
            self.stats["casts with no mob in the box"] += i is None
            self.unjudged[tc] = "a shot the brain did not ask for" if self.drawn is None else "{} at mob {}".format(*self.drawn)
            if i is None:
                self._result(tc, "no mob in the box")
        if self.flights:                        # a star is in flight until its mob's meter shows the hit (the oldest
            where = {int(m): k for k, m in enumerate(s.mob_id)}         # star's first), its mob is dying or gone, or
            keep, landed = [], set()                                    # `flight_seen_s` past the flight line's moment
            for fl in self.flights:
                k = where.get(fl[1])
                if fl[0] <= s.t or k is None or not s.mob_live[k]:
                    continue
                hp = float(s.mob_hp[k])
                if fl[1] in landed:
                    fl[2] = hp
                elif hp == hp and (fl[2] != fl[2] or hp < fl[2] - 1e-6):
                    landed.add(fl[1])
                    continue
                keep.append(fl)
            self.flights = keep
        # ---- the MP step of a cast
        if self.waiting or self.unproved:       # (the module's text, A CAST THAT MAY HAVE PUNCHED)
            fly, close = s.place == "air" and s.t < s.air_until, self._in_punch_zone(s)
            for w in (*self.waiting, *self.unproved):
                w[2] |= close and s.t <= w[0] + c.punch_look_s
                if w[3] is None and s.seen and s.t >= w[0] + c.punch_air_s:
                    w[3] = fly
        if s.mp is not None:
            fall, cost = (self.mp_was - s.mp - s.mp_buff, f.cast_mp or 0) if self.mp_was is not None else (0, 0)
            fits = lambda k: k * cost - k * c.mp_recover <= fall <= k * cost + 1            # noqa: E731
            if fall > 0 and cost and (fits(1) or fits(2)):
                self.step_t = s.t               # a step of the cost, awaited or not: stars are being thrown
            if fall > 0 and (self.waiting or self.late):
                n = next((k for k in (1, 2) if k <= len(self.waiting) and fits(k)), 0)   # (2: two casts, one repaint)
                if n:
                    del self.waiting[:n]
                    self.no_mp = self.bad_cost = 0
                elif self.late and cost and fits(1):    # a LATE step: a cast whose window passed (config mp_late_s)
                    tc = self.late.pop(0)
                    self.unproved = [w for w in self.unproved if w[0] != tc]
                    self.no_mp = self.bad_cost = 0
                    self.stats["casts with a late MP step"] += 1
                    self.lines.append(f"expected: the MP step of the cast at {tc:.2f} s came late, +{s.t - tc:.2f} s")
                elif self.waiting:
                    del self.waiting[:1]
                    self.bad_cost += 1
                    self.no_mp = 0
                    self.lines.append(f"profile: a cast's MP step is {fall}, the profile's cost of {f.attack} is "
                                      f"{cost} (`skill.{f.attack}.mp`: its level in the character's file?)")
                    if self.bad_cost >= c.bad_cost_stop and self.live:
                        self.stop_reason = (f"{self.bad_cost} casts running cost {fall} MP, not the profile's {cost}: "
                                            f"edit the character's file (it is read again while the bot runs)")
            self.mp_was = s.mp
        self.late = [tc for tc in self.late if s.t - tc <= c.mp_late_s]
        while self.waiting and self.waiting[0][1] < s.t:
            self.unproved.append(self.waiting.pop(0))
            self.late.append(self.unproved[-1][0])      # its step may still come late (config mp_late_s)
            self.stats["casts with no MP step"] += 1
        while self.unproved and (self.unproved[0][2] or self.unproved[0][3] or s.t > self.unproved[0][0] + c.punch_look_s):
            tc, _, punched, thrown = self.unproved.pop(0)
            if punched and not thrown:
                self.stats["casts that may have punched"] += 1
                self.lines.append(f"expected: the MP step of the cast at {tc:.2f} s was not seen, a mob in the punch zone: not counted")
                continue
            self.no_mp += 1
            self.lines.append(f"expected: the MP step of the cast at {tc:.2f} s was not seen ({self.no_mp} running)")
            if self.no_mp >= c.no_cast_stop and self.live and s.t - self.step_t >= c.no_cast_quiet_s:
                self.stop_reason = (f"{self.no_mp} casts running with MP enough and no MP step, none of the cost for "
                                    f"{s.t - self.step_t:.1f} s: out of stars")
        # ---- the reaction of the mob a cast went at
        if self.watching:
            where = {int(m): k for k, m in enumerate(s.mob_id)}
            keep = []
            for w in self.watching:
                hit = False                     # the star hits the nearest in its way: any mob that stood in the box
                for mid, was in w[4].items():
                    k = where.get(mid)
                    hp = None if k is None else float(s.mob_hp[k])
                    if k is None or not s.mob_live[k] or (hp == hp and (was != was or hp < was - 1e-6)):
                        hit = True
                        self.hurt.add(mid)
                        break
                if hit:
                    self.dry = 0                # one died, or its meter appeared or fell: we face where we believe
                    self._result(w[0], "hit")
                elif s.t > w[1]:
                    self.dry += 1
                    self.stats["casts with no reaction"] += 1
                    self._result(w[0], "no reaction")
                    if self.dry >= c.dry_casts and not self.doubt:
                        self.doubt = True
                        self.lines.append(f"expected: no reaction on {self.dry} casts running with a mob in the box "
                                          f"in front -> the facing is doubted, a turn to the side we believe we face")
                else:
                    keep.append(w)
            self.watching = keep
        # ---- stuck
        if s.x is not None:
            st = self.still
            if (st is None or s.casts or abs(s.x - st[1]) > c.stuck_px or s.exp != st[2] or not len(s.mob_id)
                    or self.resting or self._elsewhere(s)):
                self.still = (s.t, s.x, s.exp)
            elif s.t - st[0] > c.stuck_s:
                self.stats["stuck"] += 1
                self.lines.append(f"stuck: {c.stuck_s:g} s with no cast, no move and no EXP while "
                                  f"{len(s.mob_id)} mobs are known")
                self.still = (s.t, s.x, s.exp)
        if len(self.shot_at) > 64:
            ids = set(int(m) for m in s.mob_id)
            self.shot_at = {m: t for m, t in self.shot_at.items() if m in ids}
            self.turned &= ids
            self.hurt &= ids

    # ---- the pieces of an option's value -------------------------------------------------------------------------
    def gaps(self, f) -> dict:
        key = round(f.swing_s, 3)
        g = self._gaps.get(key)
        if g is None:
            g = self._gaps[key] = hand_gaps(self.hands, f.swing_s, self.st)
        return g

    def _hand(self, s) -> dict:
        """`gaps`; for a look at a step's foretold end (`Situation.change`) with the times of the moment drawn: from that end to the jump or attack key, and the walk key's lead before it."""
        g = self.gaps(s.f)
        if s.change is None:
            return g
        change, whole, _ = s.change
        off = max(0.0, min(g["off"], whole - JUMP_AFTER, whole - change - JUMP_AFTER))
        return {**g, "off": off, "stand": whole - off, "move": whole - off, "ground": whole, "lead": whole - change - off}

    def ahead(self, f) -> tuple:
        """(the chord's offset, the body's free moment -> the next cast's key-down), s: the player's, at our tier."""
        g = self.gaps(f)
        return g["off"], g["move"] + g["off"]

    def _offsets(self, f) -> tuple:
        """The offsets of the pools the Motor draws a jump-shot and a backward one from, kept by the facts they go with:
        ({(backward, a walk key down, what it follows): its row}, the offsets a row, s, our rise at each, px, how many
        of the row count, its largest)."""
        key = (round(f.swing_s, 3), f.jump_speed, f.gravity, f.air_s)
        got = self._offs.get(key)
        if got is None:
            least, at, rows = self.cfg.off_min_s, {}, []
            for back in (False, True):
                kind = "back_shot" if back else "jump_shot"
                for walk in (0, 1):
                    for after in (None, "shot"):
                        if self.hands is None:
                            v = [self.gaps(f)["back_off" if back else "off"]]
                        else:
                            p = self.hands.pool(kind, f.swing_s, {"walk": walk, "after": after})
                            v = [] if p is None else sorted(i["off"] for i in p.items if i.get("off", -1.0) >= least and not (back and self.turn_s and alone_of(i) < self.turn_s))
                        n = min(len(v), OFFS)
                        at[back, walk, after] = len(rows)
                        rows.append(([v[int((k + 0.5) * len(v) / n)] for k in range(n)], n, v[-1] if v else 0.0))
            q = np.zeros((len(rows), max(1, max(n for _, n, _ in rows))))
            for r, (v, n, _) in enumerate(rows):
                q[r, :n] = v
            rise = np.vectorize(f.rise, otypes=[float])(q)
            got = self._offs[key] = (at, q, rise, np.array([n for _, n, _ in rows]), np.array([hi for _, _, hi in rows]))
        return got

    def tap(self, s, near) -> Tap | None:
        """THE TURN TAP FITTED TO THE MOBS `near` (`_survivors`; the module's text); None: we face no side, or the hands
        hold none."""
        f, g = s.f, self._hand(s)
        taps, v = g["turn"]["jump"], f.walk_speed or 0.0
        if not s.turn or not taps or not v:
            return None
        if s.change is not None:                            # (THE END OF A STEP: the player's own tap, of the moment drawn)
            px, v0 = hop_of(self._slide(s, s.turn, g), g["lead"], max(s.change[2] - g["lead"], MIN_GAP - g["lead"]), f)
            return Tap(None, s.x_cast + s.turn * px, v0, s.x_cast + s.turn * (px + v0 * (f.air_s or 0.0)))
        cap = g["stand"] if s.now < s.free_at and not self.turns_timed else INF     # handed over before the body is free: no push before that
        # our speed toward the side at the tap's down: a walk key AWAY from it that is down is let go first, and the tap
        # goes down the hands' reaction later - the walk drag slows the slide until then (the user's own turn, the key
        # let go at the tap: the kick cancels what is left); else from rest - standing free, or stopped by the swing or
        # the landing
        slide = 0.0
        if s.walk == -s.turn and s.place == "stand" and s.now >= s.free_at:
            react = max(0.0, g["react"] - s.period / 2)
            slide = min(0.0, SLIDE * round((max(-v, s.vx * s.turn) + (f.drag or 0.0) * react) / SLIDE))
        key = (id(taps), v, f.walk_force, f.drag, f.air_s, f.walk_start_s, f.kick_s, f.jump_kick, round(cap, 3), slide)
        sorts = self._taps.get(key)                         # [(its picks, its ups)], the larger sort first
        if sorts is None:
            rows, kick, most = ([], []), f.kick_s or 0.0, float(self._offsets(f)[4].max()) if self.turn_s else INF
            for lead, up in taps:
                played = max(up, MIN_GAP - lead)            # (as the gesture plays it)
                held = played > kick
                if self.cfg.turn_sorts and held and up <= kick:
                    continue                                # (its recorded up names the other sort)
                if lead + min(played, most) < self.turn_s:
                    continue                                # (no throw of this jump would find us turned)
                px, v0 = hop_of(slide, lead, played, f, cap)
                rows[self.cfg.turn_sorts and not held].append((lead, px, v0, px + v0 * (f.air_s or 0.0), up))
            sorts = []
            for v, low in zip(rows, (False, True)):
                v.sort()
                n = min(TAPS, len(v))
                if n:
                    ups = [r[4] for r in v]
                    sorts.append(([v[round(k * (len(v) - 1) / max(n - 1, 1))] for k in range(n)], (min(ups), kick) if low else (kick, max(ups)), len(v)))
            sorts.sort(key=lambda q: -q[2])
            self._taps[key] = sorts
        if not sorts:
            return None
        land, pad = (self._ends(s, g)["stand"], self._pad) if near else (0.0, 0.0)
        hits = [[self._touching(near, s.x_cast + s.turn * r[3], (), land, pad) if near else 0 for r in picks] for picks, *_ in sorts]
        k = min(range(len(sorts)), key=lambda k: min(hits[k]))
        (picks, ups, _), hit = sorts[k], hits[k]
        a = b = hit.index(min(hit))
        while b + 1 < len(hit) and hit[b + 1] == hit[a]:
            b += 1
        mid, px, v0, end, _ = picks[(a + b) // 2]
        whole = a == 0 and b == len(hit) - 1
        lead = (picks[a][0], picks[b][0])
        if len(sorts) > 1 and not (whole and all(h == hit[a] for v in hits for h in v)):
            lead += ups                                     # (only this sort will do)
        elif whole:
            lead = None
        return Tap(lead, s.x_cast + s.turn * px, v0, s.x_cast + s.turn * end, self.turn_s - mid if self.turn_s else 0.0)

    def _slide(self, s, side: int, g: dict) -> float:
        """Our speed toward `side` when a walk key for it goes down, px/s (<= 0): a walk key AWAY from it that is down is let go first, and the new one goes
        down the hands' reaction later - the walk drag slows us until then; else from rest."""
        if s.walk != -side or s.place != "stand" or s.now < s.free_at:
            return 0.0
        react = max(0.0, g["react"] - s.period / 2 if s.change is None else s.change[0])
        return min(0.0, SLIDE * round((max(-(s.f.walk_speed or 0.0), s.vx * side) + (s.f.drag or 0.0) * react) / SLIDE))

    def _go_off(self, s, side: int, g: dict) -> tuple | None:
        """(where a moving jump-shot to that side takes off, how fast, px/s) by the module's text, A HOP FROM A STAND OR A TURN; None: its key is down already."""
        f = s.f
        if not (self.cfg.hop_real or s.change is not None) or s.walk == side or not f.walk_speed or not f.walk_force or not g["lead"]:
            return None
        cap = g["stand"] if s.now < s.free_at and not (self.turns_timed and side == s.turn) else INF
        key = ("go", g["lead"], f.walk_speed, f.walk_force, f.drag, f.walk_start_s, f.kick_s, f.jump_kick, round(cap, 3), self._slide(s, side, g))
        got = self._taps.get(key) if s.change is None else hop_of(key[-1], g["lead"], INF, f, cap)
        if got is None:
            got = self._taps[key] = hop_of(key[-1], g["lead"], INF, f, cap)
        return s.x_cast + side * got[0], got[1]

    def _near(self, s) -> np.ndarray:
        """The live mobs that a shot from here, a hop or a turn tap away could reach sideways."""
        return s.mob_ok & (np.abs(s.mob_x - s.x) <= s.f.reach + s.mob_half + 2 * (s.f.walk_speed or 0.0))

    def aims(self, s, tap: Tap | None = None) -> dict:
        """THE ATTACK KEY TIMED IN THE JUMP (the module's text): {(a jump-shot's name, the side): [Aim, ...]}, nearest
        first from where its attack key is taken. `tap`: the turn tap (None: the one fitted to the mobs now)."""
        tap = tap or self.tap(s, self._survivors(s, self._flying()))
        if self._aimed[0] is s and self._aimed[1] == tap:
            return self._aimed[2]
        out = {}
        self._aimed = (s, tap, out)
        f, c = s.f, self.cfg
        v = f.walk_speed or 0.0
        if not len(s.mob_ok) or not self.jumps:
            return out
        near = self._near(s)
        at, q, rise, count, most = self._offsets(f)
        # (a mob of another floor, too high or too low for the band at any of the offsets: it cannot be deep below)
        x0, x1, up, half, widen = f.band
        half, dy = half + widen * (x1 - x0), s.mob_y - s.floor_y
        near = np.flatnonzero(near & (dy + rise.max() >= -up - half) & (dy + s.mob_body[:, 1] + rise.min() <= half - up))
        if not len(near):
            return out
        after, on = "shot" if s.now < s.free_at else None, f.at_key(s.period) - (f.takeoff_lag_s or 0.0)
        rows, pool, x0s, v0s = [], [], [], []   # (the shot, the side); its pool's row, where we take off, how fast
        for shot in self.jumps:
            for side in (-1, 1):
                walk = int(s.walk == (-side if shot.back else side)) if shot.back or shot.moving else 0
                if shot.moving:
                    off = self._go_off(s, side, self._hand(s))
                    x0, v0 = (s.x_off.get(side, s.x_cast) + side * v * on, side * v) if off is None else (off[0] + side * off[1] * on, side * off[1])
                elif shot.back:
                    x0, v0 = s.x_cast + side * max(0.0, (s.x - s.x_cast) * side), -side * v
                elif side == s.turn and tap is not None:
                    x0, v0 = tap.x, side * tap.v
                else:
                    x0, v0 = s.x_cast, 0.0
                rows.append((shot, side, (shot.name, side)))
                pool.append(at[shot.back, walk, after])
                x0s.append(x0)
                v0s.append(v0)
        pool, sides = np.array(pool), np.array([r[1] for r in rows], float)
        q, n = q[pool], count[pool]
        x = np.array(x0s)[:, None] + np.array(v0s)[:, None] * q
        for r, (shot, side, _) in enumerate(rows):
            if shot.back and (s.x - s.x_cast) * side > 0:   # (walking away already: `x_cast` holds that much of it)
                x[r] = np.minimum(x[r] * side, s.x_cast * side) * side
        left, top, right = s.mob_body[near].T
        plus = (sides > 0)[:, None]
        d = (s.mob_x[near][:, None] - x[:, None, :]) * sides[:, None, None]
        dy = (s.mob_y[near] - s.floor_y)[:, None] + rise[pool][:, None, :]
        lo, hi = np.where(plus, left, -right)[:, :, None], np.where(plus, right, -left)[:, :, None]
        depth = band_depths(f.band, d + lo, d + hi, dy + top[:, None], dy)
        depth[d < 0] = OUT                      # THE NEAR END: its centre behind us where the key is taken
        depth[np.broadcast_to(np.arange(q.shape[1]) >= n[:, None, None], depth.shape)] = OUT
        if s.change is not None:                # (a chord whose jump key would come before our walk's end or its own walk key: not at this moment)
            late = q > min(s.change[1], s.change[1] - s.change[0]) - JUMP_AFTER
            depth[np.broadcast_to((late & np.array([r[1] == s.turn and not r[0].back for r in rows])[:, None])[:, None, :], depth.shape)] = OUT
        if tap is not None and tap.least > 0:   # (THE TURN BEFORE THE THROW: too early for that tap)
            depth[np.broadcast_to(((q < tap.least) & np.array([r[1] == s.turn and not (r[0].back or r[0].moving) for r in rows])[:, None])[:, None, :], depth.shape)] = OUT
        if s.lip_line is not None:              # THE LIP (situation.py): a later key lifts the hand over the edge
            depth[s.lip(near[None, :, None], x[:, None, :], (s.floor_y - rise[pool])[:, None, :], depth >= 0)] = OUT
        least = np.maximum(n * c.off_share, 1)[:, None] - 1e-6
        deep = (depth >= c.off_deep_px).sum(axis=2) >= least
        r, k = np.nonzero((depth >= 0).sum(axis=2) >= least)
        if not len(r):
            return out
        line = depth[r, k]
        use = line >= np.where(deep[r, k], c.off_deep_px, 0.0)[:, None]
        half = use.sum(axis=1) // 2             # a span's middle: of its offsets, and of their depths
        i = np.arange(len(r))
        first, last = use.argmax(axis=1), use.shape[1] - 1 - use[:, ::-1].argmax(axis=1)
        mid = (use.cumsum(axis=1) > half[:, None]).argmax(axis=1)
        lo = np.where(first == 0, c.off_min_s, q[r, first])
        if tap is not None and tap.least > 0:
            lo = np.maximum(lo, [tap.least if rows[a][1] == s.turn and not (rows[a][0].back or rows[a][0].moving) else 0.0 for a in r.tolist()])
        hi = np.where(last == n[r] - 1, most[pool[r]], q[r, last])
        deeps = np.sort(np.where(use, line, np.inf), axis=1)[i, half]
        mx = s.mob_x[near][k]
        far = np.abs(mx - x[r, mid])
        # (a mob behind us that a backward hop carries us onto is no target: 2a's rule)
        ok = ~np.array([row[0].back for row in rows])[r] | ((mx - s.x_cast) * sides[r] >= 0)
        order = np.argsort(far, kind="stable")
        order = order[ok[order]]
        for a, *v in zip(r[order].tolist(), near[k[order]].tolist(), lo[order].tolist(), hi[order].tolist(),
                         deeps[order].tolist(), x[r, mid][order].tolist()):
            out.setdefault(rows[a][2], []).append(Aim(*v))
        return out

    def _left(self, s, i: int, less: int = 0) -> int:
        """The casts mob i still needs (`less`: after that many more of ours)."""
        return value.casts_left(self._casts_of(int(s.mob_kind[i]), s.f.attack), s.mob_hp[i]) - less

    def _worth(self, s, i: int, left: int) -> float:
        kind = int(s.mob_kind[i])
        exp = self._exp.get(kind)
        if exp is None:
            exp = self._exp[kind] = float(self.registry.get(f"mob.{kind}.exp") or 0.0)
        return exp / max(left, 1)

    def _ground_run(self, s) -> bool:
        """The cast before was a ground shot's or a hold's, and its swing still runs."""
        r = self.run
        return r is not None and r[1] and s.t < r[0] + s.f.swing_s

    def _planted(self, s) -> bool:
        """A key of ours is planted: the Motor's held shot, its attack key still down."""
        p = self.last
        return (p is not None and p.what == "held_shot" and p.handle is not None
                and not getattr(p.handle, "refused", False) and (p.key_until or -INF) > s.t)

    def _hold_side(self, s) -> int:
        """The side the hold is offered to now (0: not offered) - the module's text, THE HOLD."""
        if self.hold_shot is None or s.place != "stand" or not self._ground_run(s):
            return 0
        if self.last is not None and self.last.handle is not None:      # our keys are the Motor's: is one planted?
            return self.last.side if self._planted(s) else 0
        return self.run[2]                                              # open loop

    def _room(self, s, side: int, f, x0: float | None = None) -> bool:
        """The floor goes on one hop + the margin on that side, from `x0` - where the hop takes off (a moving
        jump-shot's: the Situation's `x_off`); None: from where the next cast's key will find us (`x_cast`). On the marks:
        and the hop comes down on them (`_stays`)."""
        end, x = s.floor_hi if side > 0 else s.floor_lo, s.x_cast if x0 is None else x0
        return (end is None or (end - x) * side >= (f.hop_px or 0.0) + self.st["edge_px"]) and self._stays(s, side, x)

    def _stays(self, s, side: int, x: float) -> bool:
        """Platform mode: a jump from x to `side` (0: straight up) does not take us off the marks (the module's text)."""
        return self.where is None or s.view is None or s.floor is None or not self.where.hop_leaves(s.floor, x, side)

    def _gap(self, s, side: int, f, g: dict) -> tuple | None:
        """THE GAP DRAWN TO FIT THE FLOOR (the module's text, the moving jump): handed over in a swing or a flight with
        that side's walk key down, the walk goes on from the free moment through the hands' gap to the jump key, and
        `x_off` (what `_room` judged) holds their median gap. -> the span of gaps (s) that keep a hop + the margin of
        floor from the take-off, when the hands can draw a longer one; None: any of theirs keeps it."""
        end = s.floor_hi if side > 0 else s.floor_lo
        span = g.get("move_span")
        if end is None or span is None or s.walk != side or s.now >= s.free_at or not f.walk_speed:
            return None
        hi = g["move"] + ((end - s.x_off[side]) * side - (f.hop_px or 0.0) - self.st["edge_px"]) / f.walk_speed
        return (span[0], hi) if hi < span[1] else None

    def _in_punch_zone(self, s) -> bool:
        """A mob's centre is in the punch zone - the facts', with no margin, to the side we face - and we are not in a jump of ours: a punch is a cast from the
        ground. (In the air by no jump of ours: the throw of the very mob that stood on us, often seen only then; a landing seen late.)"""
        f = s.f
        if not len(s.level) or not (s.facing or s.unsure) or not f.punch_px or s.place == "air" and s.t < s.air_until:
            return False
        d = (s.mob_x[s.level] - s.x) * (s.facing or 1)
        if not s.facing:                        # (not sure of our side: on either)
            return bool((np.abs(d) <= f.punch_px).any())
        return bool(((d >= -(f.punch_back_px or 0.0)) & (d <= f.punch_px)).any())

    def _punches(self, s, side: int, x0: float | None = None) -> bool:
        """A cast from the ground to that side would punch (the module's text, THE PUNCH ZONE): a seen live mob at
        the floor's height - the Situation's `level`, either side; not the star's band, which begins beyond most
        of the zone - has its centre inside the zone, from where the cast will find us (`x0`: a turning ground
        shot's own place, the Situation's `x_turn`; None: `x_cast`)."""
        f, m = s.f, self.st["punch_px"]
        lo, hi = -(f.punch_back_px or 0.0) - m, (f.punch_px or 0.0) + m
        x = s.x_cast if x0 is None else x0
        out = max(hi, -lo) + abs(x - s.x_cast)
        for j in s.level:                       # (nearest first, from `x_cast`)
            mx = float(s.mob_x[j])
            if lo <= (mx - x) * side <= hi:
                return True
            if abs(mx - s.x_cast) > out:
                break
        return False

    def _shots(self, s, prev: str, hold_side: int, hit: int | None = None) -> list:
        """The shot options now. `prev`: the habit's first key (g: a ground shot's swing runs); `hit`: a mob index
        counted as one cast further (the look ahead of `_plant`)."""
        if not self._near(s).any():             # (nobody near enough for any shot: the usual look on empty marks)
            return []
        if s.unsure:                            # (NOT SURE OF OUR SIDE: to either it is a shot that turns; on the side of the last arrow the turn mark says nothing, it is no turn back)
            out = [o for side in (-1, 1) for o in self._shots_to(s.turned_from(side), (side,), prev, hold_side, hit, side != s.unsure)]
        else:
            out = self._shots_to(s, (-1, 1), prev, hold_side, hit)
        if hit is None and out:
            out = self._behind(s, out)
        # THE SIDE FIRST, THEN THE KIND: within a side the most usual kind carries the side's habit whole
        for side in (-1, 1):
            mine = [o for o in out if o.data["side"] == side]
            top = max((o.data["kind_habit"] for o in mine), default=0.0)
            for o in mine:
                o.habit = o.data["side_habit"] * o.data["kind_habit"] / top if top > 0 else 0.0
        top = max((o.habit for o in out), default=0.0)
        if top > 0:
            for o in out:
                o.habit /= top
        return out

    def _shots_to(self, s, sides: tuple, prev: str, hold_side: int, hit: int | None, marked: bool = True) -> list:
        """The shots to `sides`, their habits not yet put together. `marked`: the turn mark holds."""
        f, st = s.f, self.st
        R, hop, rho = f.reach, f.hop_px or 0.0, s.rho
        g = self._hand(s)
        mov = "m" if s.moving else "s"
        x = s.x_cast
        flying = self._flying()
        near = self._survivors(s, flying)
        ends = self._ends(s, g) if near else None
        walkers = {n[0] for n in near if n[4]} if self.cfg.touch_star else ()
        keys = self._keys_in(s, g) if walkers else None
        tap = self.tap(s, near)
        aims = self.aims(s, tap)
        out = []
        for side in sides:
            turn = bool(s.facing) and side != s.facing
            side_habit = 1.0 if not s.facing else (1.0 - st["keep"] if turn else st["keep"])
            punches = None                      # would a cast from the ground to this side punch (asked once)
            for shot in self.shots:
                # a ground shot that turns first is judged from where its own turn tap has walked us (`x_turn`)
                own = turn and not shot.jump and not shot.held and s.x_turn is not None
                box = aims.get((shot.name, side), ()) if shot.jump else s.box_turn[side] if own else s.box_floor[side]
                if not len(box) or (shot.back and not self._room(s, -side, f)):
                    continue                    # (a backward hop needs the floor behind us)
                xs, aim = s.x_turn if own else x, None
                i = left = None
                for a in box:                   # the nearest mob our casts in flight will not have killed
                    j = a.i if shot.jump else int(a)
                    n = self._left(s, j, flying.get(int(s.mob_id[j]), 0) + (1 if hit == j else 0))
                    if n >= 1:
                        i, left = j, n
                        if shot.jump:
                            aim, xs = a, a.x
                        break
                if i is None:
                    continue
                mid, half = int(s.mob_id[i]), float(s.mob_half[i])
                d = abs(float(s.mob_x[i]) - xs)
                if shot.held:
                    if hold_side != side:
                        continue
                elif turn and marked and mid in self.turned:
                    continue
                elif self.approach is not None and self.approach[0] == mid and d - half > self.approach[1] * R:
                    continue                    # walking up to it: not yet at the distance drawn for this approach
                if not shot.jump:               # from the ground - a tap, a planted key's next cast: THE PUNCH ZONE
                    if own:
                        if self._punches(s, side, xs):
                            continue
                    else:
                        if punches is None:
                            punches = self._punches(s, side)
                        if punches:
                            continue
                gap = None
                if shot.jump and not shot.back:     # a jump that travels, or may: the floor's end
                    if shot.moving:
                        if not self._room(s, side, f, s.x_off.get(side)):
                            continue
                        gap = self._gap(s, side, f, g)
                    elif ((turn and not self._room(s, side, f)) or (s.drift and not self._room(s, s.drift, f))
                          or not self._stays(s, 0, s.x_cast)):
                        continue
                depth = aim.depth if aim is not None else s.depth(i, xs, s.floor_y, side)
                p = value.chance(d, half, R, st["far_R"] * R, depth, st["band_px"])
                gain = p * self._worth(s, i, left)
                secs = (f.swing_s if shot.held else f.cycle(g["back_off"], g["back"]) if shot.back else
                        f.cycle(g["off"], g["move" if shot.moving else "stand"]) if shot.jump else f.swing_s + g["ground"])
                if turn and not shot.held:
                    secs += st["turn_s"]
                more = [(i, 1)] + ([(hit, 1)] if hit is not None else [])       # this cast, the one looked ahead over
                turns = turn and shot.jump and not (shot.back or shot.moving)
                off = self._go_off(s, side, g) if shot.moving else None
                end = (off[0] + side * off[1] * (f.air_s or 0.0) if off is not None else s.x_off.get(side, x) + side * hop if shot.moving else x - side * hop if shot.back else
                       (x if tap is None else tap.end) if turns else xs)
                kind = "hold" if shot.held else "ground" if not shot.jump else "back" if shot.back else "move" if shot.moving else "stand"
                touch = 0 if not near else self._touching(near, end, more, ends[kind], self._pad if shot.jump else 0.0,
                                                          (i, self._star_in(s, i, xs, keys[kind])) if i in walkers else None)
                saved = 0.0
                if shot.moving and f.walk_speed:
                    far = self._beyond(s, side)
                    if far is not None:
                        saved = min(hop, far[1]) / f.walk_speed
                band = min(BANDS, int(d / R * BANDS))
                first = "l" if (mid in self.shot_at or hit == i or s.mob_hp[i] == s.mob_hp[i]) else "f"
                blows = self._casts_of(int(s.mob_kind[i]), f.attack) or value.CASTS
                kind_habit = self.style.habit(shot.row, prev, mov, first, band, blows)
                o = Option(f"{shot.name} {SIDES[side]}", gain + rho * (saved - self.touch_s * touch), secs,
                           kind_habit * side_habit,
                           data={"do": "shot", "shot": shot, "side": side, "target": mid, "i": i, "turn": turn,
                                 "gain0": gain + rho * saved, "touch": touch, "kind_habit": kind_habit,
                                 "side_habit": side_habit, "ctx": f"{prev}|{mov}|{first}|{band}", "blows": blows,
                                 "x": float(xs), "x_end": float(end), "off": (aim.lo, aim.hi) if aim is not None and self.hands is not None else None,
                                 "lead": tap.lead if turns and tap is not None else None, "gap": gap})
                out.append(o)
        return out

    def _behind(self, s, out: list) -> list:
        """A MOB BEHIND US (the module's text): of the shots `out` the ones the player would take."""
        rate, L = self.st.get("behind"), self.likeness
        if not rate or not L or not self.live or self.where is None or s.view is None:
            return out
        way = self.way.side if self.way is not None else self.walk
        way = way or (0 if abs(s.vx) < 0.5 * (s.f.walk_speed or INF) else 1 if s.vx > 0 else -1)
        ahead = any(o.data["side"] == way for o in out)
        back = all(o.data["shot"].back for o in out)
        if not back and (not way or ahead):
            return out
        keep, hold = [], self.cfg.behind_s
        self.met = {k: v for k, v in self.met.items() if s.t - v[0] <= hold}
        for o in out:
            mid, i = o.data["target"], o.data["i"]
            if mid in self.hurt or o.data["shot"].held or self.cfg.step_true and self.step is not None and mid == self.step.of:
                keep.append(o)
                continue
            key, p = ((mid, 0), rate["backward"]) if back else ((mid, way), rate["own floor" if abs(float(s.mob_y[i]) - s.floor_y) <= SAME_FLOOR_PX else "another floor"])
            met = self.met.get(key)
            if met is None:                     # drawn once a meeting, which lasts while the shot is on offer
                p = 1.0 - L * (1.0 - p)
                met = (s.t, self.hz.rng.random() < p if self.hz.jitter > 0 else p >= 0.5)
                self.stats[f"a mob behind: {'shot at' if met[1] else 'passed'}"] += 1
            self.met[key] = (s.t, met[1])
            if met[1]:
                keep.append(o)
        return keep

    def passing(self, t: float) -> set:
        """The mobs behind us that we are walking on past."""
        return {k[0] for k, (last, shot) in self.met.items() if not shot and t - last <= self.cfg.behind_s}

    # ---- the step away, the jump over a mob (the module's text) ----------------------------------------------------
    def _shot_from(self, s, m: int, xs, when=None) -> np.ndarray:
        """From which places `xs` on the floor under us mob m can be shot, standing there: a jump-shot in place by a tenth
        of the hands' offsets, or from the ground outside the punch zone - the band `off_deep_px` deep on it. With config `step_true` a jump-shot only where the floor holds one (`_room`, either
        way: our walk may still carry us), and `when`: how long after this look we are at each, s - the mob walked on till then, as `_reached` has it (None: where it is)."""
        f, c = s.f, self.cfg
        at, q, rise, count, _ = self._offsets(f)
        r = at[False, 0, None]
        left, top, right = s.mob_body[m]
        mx, my = float(s.mob_x[m]), float(s.mob_y[m])
        if when is not None and c.step_true:
            v, lo, hi = next((n[4:] for n in self._survivors(s, self._flying()) if n[0] == m), (0.0, 0.0, 0.0))
            if v:
                on = np.array([walked(mx, v, lo, hi, min(t, c.touch_ahead_s)) for t in when])
                if s.floor is not None and int(s.mob_node[m]) == int(s.floor):       # (up and down our own floor with it)
                    my = my + s.surface(on) - s.surface([mx])
                mx = on
        d = mx - np.asarray(xs, float)
        feet = s.surface(xs)
        dy = my - feet
        plus = d >= 0
        far = np.abs(d)
        lo, hi = far + np.where(plus, left, -right), far + np.where(plus, right, -left)
        margin = self.st["punch_px"]
        ground = (band_depths(f.band, lo, hi, dy + top, dy) >= c.off_deep_px) & (far > (f.punch_px or 0.0) + margin)
        lip = s.lip_line is not None            # THE LIP (situation.py)
        if lip and ground.any():
            ground &= ~s.lip(m, np.asarray(xs, float), feet, ground)
        if self.in_place is None or not count[r]:
            return ground
        up = dy[:, None] + rise[r, :count[r]][None, :]
        deep = band_depths(f.band, lo[:, None], hi[:, None], up + top, up) >= c.off_deep_px
        if lip and deep.any():
            deep &= ~s.lip(m, np.asarray(xs, float)[:, None], feet[:, None] - rise[r, :count[r]][None, :], deep)
        jump = deep.sum(axis=1) >= max(count[r] * c.off_share, 1) - 1e-6
        if c.step_true:
            jump &= [bool(j) and self._room(s, -1, f, x) and self._room(s, 1, f, x) for j, x in zip(jump, np.asarray(xs, float).tolist())]
        return ground | jump

    def _place(self, s, m: int, side: int, x: float, when: float) -> float | None:
        """How far on from x, where we are `when` s after this look, to that side the nearest place with a shot at mob m is, px (None: none within `step_max_px`
        of where the cast would find us, or the floor ends before it)."""
        most = self.cfg.step_max_px - abs(x - s.x_cast) if (x - s.x_cast) * side > 0 else self.cfg.step_max_px
        on = np.arange(0.0, max(most, 0.0) + 0.1, GRID_PX)
        end = s.floor_hi if side > 0 else s.floor_lo
        if end is not None:
            on = on[(end - x) * side - on >= self.st["edge_px"]]
        if not len(on):
            return None
        ok = self._shot_from(s, m, x + side * on, when + on / s.f.walk_speed)
        return float(on[ok.argmax()]) if ok.any() else None

    def _steps(self, s, shot: bool) -> list:
        """The step away to each side and - with none, and no shot on offer (`shot`) - the jump over a mob."""
        f, c, out = s.f, self.cfg, []
        if (self.stepped or self.step is not None or not f.walk_speed or s.place == "rope" or self._approaching(s) is not None
                or (s.place == "air" and s.t >= s.free_at)
                or (self.live and (s.now < s.free_at - c.lead_s or s.t < self.again_t))):     # (nothing is chosen then)
            return out
        near, free = self._survivors(s, self._flying()), max(s.late, s.free_at - s.t)
        gone = self.passing(s.t) if c.step_true else ()         # (declined just now: let be, as `_counted` lets it, unless it will be on us)
        close = [(n[0], n[1]) for n in near if abs(n[1] - s.x_cast) - float(s.mob_half[n[0]]) <= c.step_near_px and (int(s.mob_id[n[0]]) not in gone or self._comes(s, n, free))]
        if not close:
            return out
        own, safe = self.st.get("back") if c.back_off or c.safe_time else None, 0.0
        if own is not None and c.safe_time and s.now < self.safe:
            m, mx = min(close, key=lambda q: abs(q[1] - s.x_cast) - float(s.mob_half[q[0]]))
            if abs(mx - s.x_cast) - float(s.mob_half[m]) < own["near_px"]:
                safe = self.safe - s.t
        for side in (-1, 1) if safe else ():
            px = self._back(s, side, near, own["px"], safe, m)
            on = None if px is None else self._place(s, m, side, s.x_cast + side * px, free + px / f.walk_speed)
            if on is not None:
                need = px + on
                out.append(self._move(s, "step", side, m, self._reached(s, side, near, need, safe), need / f.walk_speed, own["habit"], px=px, need=need,
                                      x_end=float(s.x_cast + side * need)))
        if safe and out:
            return out
        own = own if c.back_off else None
        for side in (-1, 1):
            m = next((j for j, mx in close if (mx - s.x_cast) * side <= 0), None)
            if m is None:
                continue
            back = own is not None and abs(float(s.mob_x[m]) - s.x_cast) - float(s.mob_half[m]) < own["near_px"]
            if shot and not back and any(0 < (float(s.mob_x[j]) - s.x_cast) * side <= f.reach for j in s.level):
                continue
            px = self._back(s, side, near, own["px"]) if back else self.step_px
            on = None if px is None else self._place(s, m, side, s.x_cast + side * px, free + px / f.walk_speed)
            if on is None:
                continue
            need = px + on
            touch = self._reached(s, side, near, need) if back else sum(
                1 for j, mx, r, *_ in near if abs(mx - s.x_cast - side * need) <= r or 0 < (mx - s.x_cast) * side <= need + r)
            out.append(self._move(s, "step", side, m, touch, need / f.walk_speed, own["habit"] if back else None, px=px, need=need,
                                  x_end=float(s.x_cast + side * need)))
        if not out and not shot:
            out = [o for side in (-1, 1) for o in self._cross(s, side, near, close)]
        return out

    def _comes(self, s, n: tuple, free: float) -> bool:
        """Will the body of this mob (a row of `_survivors`) be on us within `touch_ahead_s`, it walked on and we too with the walk key that is down, from `free` s on? Sideways only: its own hop, a throw of
        us or a mob nobody sees are not foretold."""
        _, mx, r, _, v, lo, hi = n
        for k in range(31):                     # (every 30 ms or so)
            t = self.cfg.touch_ahead_s * k / 30
            if abs((walked(mx, v, lo, hi, t) if v else mx) - s.x_cast - s.walk * s.f.walk_speed * max(0.0, t - free)) <= r:
                return True
        return False

    def _reached(self, s, side: int, near: list, px: float, safe: float = 0.0) -> int:
        """The surviving mobs a walk of px to that side goes into or ends beside, each where it will be at its end. `safe`: nothing touches us for so long, s."""
        over = max(s.late, s.free_at - s.t) + px / s.f.walk_speed
        n, t = 0, min(over, self.cfg.touch_ahead_s)
        for _, mx, r, _, v, lo, hi in near:
            was, d = (mx - s.x_cast) * side, ((walked(mx, v, lo, hi, t) if v and t else mx) - s.x_cast) * side
            n += abs(d - px) <= r + self._pad or 0 < was and d <= px and over > safe
        return n

    def _back(self, s, side: int, near: list, lengths: list, safe: float = 0.0, m: int | None = None) -> float | None:
        """How far we back off to that side, px (the module's text, BACKING OFF); None: the floor holds none of the user's. In THE SAFE TIME: one that ends beyond mob m."""
        end, n = s.floor_hi if side > 0 else s.floor_lo, min(TAPS, len(lengths))
        some = [lengths[round(k * (len(lengths) - 1) / max(n - 1, 1))] for k in range(n)]
        if end is not None:
            some = [px for px in some if (end - s.x_cast) * side - px >= self.st["edge_px"]]
        if not some:
            return None
        if m is not None:
            some = [px for px in some if (float(s.mob_x[m]) - s.x_cast) * side < px]
            if not some:
                return None
        touch = [self._reached(s, side, near, px, safe) for px in some]
        fit = [px for px, k in zip(some, touch) if k == min(touch)]
        return fit[min(len(fit) - 1, int(self.step_u * len(fit)))]

    def _move(self, s, do: str, side: int, m: int, touch: int, secs: float, habit: float | None = None, **data) -> Option:
        g = self.gaps(s.f)
        worth = self._worth(s, m, max(1, self._left(s, m)))
        return Option(f"{do} {SIDES[side]}", worth - s.rho * self.touch_s * touch,
                      secs + self.st["turn_s"] + s.f.cycle(g["off"], g["stand"]), self.step_habit if habit is None else habit,
                      data={"do": do, "side": side, "target": int(s.mob_id[m]), "gain0": worth, "touch": touch, **data})

    def arc(self, s, x0, side: int, v, js) -> tuple:
        """Jumps from the floor at each x0 at each speed v (px/s, to that side): (where each lands, after how long, s, by how
        much each clears the body of each mob of `js`, px - under 0: it goes through it; NaN: never over it)."""
        f = s.f
        x0, v = np.atleast_1d(np.asarray(x0, float)), np.atleast_1d(np.asarray(v, float))
        y0, up, g = s.surface(x0), f.jump_speed, f.gravity
        t = np.full(len(x0), 2.0 * up / g)
        for _ in range(6):                      # (the floor where it lands is lower or higher than where it left)
            t = (up + np.sqrt(np.maximum(up * up + 2.0 * g * (s.surface(x0 + side * v * t) - y0), 0.0))) / g
        clear = np.full((len(x0), len(js)), np.nan)
        for k, j in enumerate(js):
            left, top, right = s.mob_body[j]
            a, b = (left, right) if side > 0 else (-right, -left)
            d, go = (float(s.mob_x[j]) - x0) * side, np.maximum(v, 1e-6)
            t0, t1 = np.maximum((d + a) / go, 0.0), np.minimum((d + b) / go, t)
            low = np.minimum(up * t0 - g * t0 * t0 / 2, up * t1 - g * t1 * t1 / 2)      # (a curve is lowest at an end)
            clear[:, k] = np.where(t0 <= t1, float(s.mob_y[j]) + top - y0 + low, np.nan)
        return x0 + side * v * t, t, clear

    def _leads(self, f) -> list:
        """[(the walk key's lead before the jump key, s, what it walks before the take-off, px, how fast then)] of seven of the
        hands' moving jumps, by their lead ([]: they hold none)."""
        key = (round(f.swing_s, 3), f.walk_speed, f.walk_force, f.walk_start_s)
        got = self._leaps.get(key)
        if got is None:
            p = None if self.hands is None else self.hands.pool("jump", f.swing_s, has=("lead",), lacks=("wup",))
            v = [] if p is None else sorted(i["lead"] for i in p.items)
            n = min(TAPS, len(v))
            got = [v[round(k * (len(v) - 1) / max(n - 1, 1))] for k in range(n)]
            got = self._leaps[key] = [(x, *walk_on(0.0, f.walk_force, f.walk_speed, x - (f.walk_start_s or 0.0))) for x in got]
        return got

    def _cross(self, s, side: int, near: list, close: list) -> list:
        f = s.f
        m = next((j for j, mx in close if (mx - s.x_cast) * side > 0), None)
        leads = self._leads(f) if m is not None and f.jump_speed and f.gravity else ()
        if not len(leads) or s.place != "stand" or s.now < s.free_at or s.walk or s.drift or self.walk:
            return []
        lead, px, v = (np.array(x) for x in zip(*leads))
        js = [j for j, *_ in near]
        land, secs, clear = self.arc(s, s.x_cast + side * px, side, v, js)
        end = s.floor_hi if side > 0 else s.floor_lo
        ok = (land - float(s.mob_x[m])) * side > 0
        if end is not None:
            ok &= (end - land) * side >= self.st["edge_px"]
        mx, r = np.array([n[1] for n in near]), np.array([n[2] for n in near])
        touch = ((clear < 0) | (np.abs(land[:, None] - mx) <= r)).sum(axis=1)
        if not ok.any():
            return []
        a = b = int(np.flatnonzero(ok & (touch == touch[ok].min()))[0])
        while b + 1 < len(lead) and ok[b + 1] and touch[b + 1] == touch[a]:
            b += 1
        k = (a + b) // 2
        on = self._place(s, m, side, float(land[k]), max(s.late, s.free_at - s.t) + float(lead[k] + (f.takeoff_lag_s or 0.0) + secs[k]))
        if on is None:
            return []
        return [self._move(s, "cross", side, m, int(touch[k]), float(lead[k] + (f.takeoff_lag_s or 0.0) + secs[k]) + on / f.walk_speed,
                           lead=(float(lead[a]), float(lead[b])), land=float(land[k]), x_end=float(land[k]),
                           land_max=float(max(land[a:b + 1] * side) * side), clear=float(clear[k, js.index(m)]))]

    def _beside(self, s, w: Step) -> bool:
        """Is a mob that will outlive our stars in flight still near: its body within `step_near_px` of the way this step has walked, seen on this look or not."""
        lo, hi = min(w.x0, s.x), max(w.x0, s.x)
        dy = s.mob_y - s.floor_y
        off = np.maximum(np.maximum(lo - s.mob_x, s.mob_x - hi), 0.0) - s.mob_half
        flying = self._flying()
        return any(self._left(s, j, flying.get(int(s.mob_id[j]), 0)) >= 1 for j in
                   np.flatnonzero(s.mob_live & (dy >= s.f.level[0]) & (dy <= s.f.level[1]) & (off <= self.cfg.step_near_px)).tolist())

    def _foresee(self, s) -> tuple | None:
        """THE END OF A STEP (the module's text): (when its walk key comes up, on the keys' clock; this look as if decided then: `Situation.change`); None: not foretold. There is ONE
        end: the drawn length, or the longest step or the floor's end before it."""
        w, f, c = self.step, s.f, self.cfg
        if not self.steps_told or not self.live or w.x0 is None or not s.seen or s.x is None or s.floor_y is None:
            return None
        w.over = f.level is not None and not self._beside(s, w)
        # (thrown: in the air after we have stood; a landing of our own that is told a look or two late is none)
        w.stood = w.stood or s.place == "stand"
        if w.plain is None and (self.hurt_t > w.t or s.place == "rope" or s.place == "air" and w.stood):
            w.plain = "a hit"
        if w.over or w.plain or s.place == "air" and s.t >= s.air_until or not s.walk == w.side == self.walk == s.facing or s.going is None:
            return None
        w.moment, w.next = w.next or w.moment, None
        side, k, v = w.side, f.at_key(s.period), f.walk_speed
        change, whole, hold = w.moment
        slid = min(max(UP_S - k, 0.0), v / f.drag) if f.drag else 0.0
        slid = v * slid - (f.drag or 0.0) * slid * slid / 2     # (as `_step_over` reads the recorded steps' px)
        soon = s.now + s.period - min(change, 0.0)              # (the soonest end that moment can still be made at)
        most = w.x0 + side * (c.step_max_px - slid)
        edge = s.floor_hi if side > 0 else s.floor_lo
        if edge is not None:
            most = side * min(most * side, edge * side - self.st["edge_px"] - (v * v / (2 * f.drag) if f.drag else 0.0))
        at = min(s.reach(w.x0 + side * (w.px - slid)), s.reach(most)) - k
        if at < soon - EPS:                                     # it has come with no shot handed over: the walk goes on, and what comes on offer from here on is a surprise
            w.plain = "no shot in time"
            return None
        x, fast = s.on(at + min(change, 0.0) + k)               # (both keys down push nowhere)
        x += side * _slid(fast, max(change, 0.0), f.drag or 0.0)[0]
        e = copy.copy(s)
        e.late, e.x, e.x_cast, e.vx, e.place, e.change = at - s.t, x, x, side * fast, "stand", w.moment
        e.y = e.floor_y = float(s.surface([x])[0])
        g = self._hand(e)
        after = {side: g["react"], -side: g["lead"]}            # (the walk's own side: its shots are not timed from here)
        e.x_off = {sd: x + sd * v * (after[sd] + (f.takeoff_lag_s or 0.0)) for sd in (-1, 1)}
        lead, v0 = whole - change, self._slide(e, e.turn, g)    # a shot from the ground: the tap, then what is left of its walk, until the attack key
        on = min(lead, max(hold, MIN_GAP))
        begin = min(on, f.walk_start_s or 0.0)
        a, v0 = _slid(v0, begin, f.drag or 0.0)
        b, v0 = _pushed(v0, on - begin, f.walk_force or 0.0, v)
        e.x_turn = x + e.turn * (a + b + _slid(v0, lead - on, f.drag or 0.0)[0])
        if len(e.mob_id) and f.band is not None:
            e.set_boxes()
        return at, e

    def _came(self, s, out: list) -> None:
        """Since when a shot back at each mob has been on offer from the foretold end (`Step.since`). One stays on offer while its mob will outlive our stars in flight and there is a place for a shot at it
        there, whether this look's moment makes one or not."""
        w, e = self.step, self.fore[1]
        now = {o.data["target"] for o in out if self._rolls(o.data)}
        if w.since.keys() - now:
            at = {int(e.mob_id[n[0]]): n[0] for n in self._survivors(e, self._flying())}
            w.since = {m: t for m, t in w.since.items() if m in now or m in at and bool(self._shot_from(e, at[m], [e.x])[0])}
        for m in now:
            w.since.setdefault(m, s.now)

    def _rolls(self, d: dict) -> bool:
        """Does this shot change the keys at a step's end: its own walk key, the other side's than the step's, goes down before its throw?"""
        return d["turn"] and not d["shot"].back and d["side"] == -self.step.side

    def _step_over(self, s) -> bool:
        """The step away, or the walk after a crossing's landing, has come to its end: the drawn step is walked and a shot
        is on offer, or `step_max_px` are, or the floor's end is near, or nobody is left to step from - or a shot is on offer from its foretold end (the module's text)."""
        w, f, v = self.step, s.f, s.f.walk_speed or 0.0
        if s.t >= w.until or w.over:
            return True
        if not s.seen or s.x is None:
            return False
        shot = any(o.data["do"] == "shot" for o in self.opts)
        if self.fore is not None:
            if self.fore[0] > s.now + self.cfg.lead_s:          # (not before it is time to hand over)
                return False
            if any(o.data["do"] == "shot" and self._rolls(o.data) for o in self.opts):
                return True
            now = w.moment
            if w.asked != s.t:                  # (no turning shot by that moment - a mob in the punch zone, out of the band, no time for the chord -: another one from the next look on ...
                w.next, w.asked = self._moment(), s.t
            return shot and self.fore[0] < s.now + 2 * s.period - min(now[0], 0.0)              # ... while there is one before this end)
        if self.steps_told and w.plain is None and (s.place == "air" or s.walk != w.side):
            shot = False                        # (the walk has not begun: on the way to where we land no px of it are made)
        if w.x0 is None:                        # a crossing: from its landing on
            if s.place != "stand":
                return shot
            w.x0 = s.x
        # where the recorded steps' px were read, UP_S after their key-up: a key let go now is sent within a period and acts
        # `at_key` later, then we slide
        k = f.at_key(s.period)
        slide = min(max(UP_S - k, 0.0), v / f.drag) if f.drag else 0.0
        went = (s.x - w.x0) * w.side + v * (s.period / 2 + k + slide) - (f.drag or 0.0) * slide * slide / 2
        end = s.floor_hi if w.side > 0 else s.floor_lo
        return (went >= self.cfg.step_max_px or (end is not None and (end - s.x_cast) * w.side < self.st["edge_px"])
                or (went >= w.px and shot))

    # ---- the touches (the module's text) -------------------------------------------------------------------------
    def _flying(self) -> dict:
        """{mob id: our stars in flight at it} (none where a cast in flight is not trusted)."""
        return Counter(fl[1] for fl in self.flights) if self.trust else {}

    def _survivors(self, s, flying) -> list:
        """[(index, x, how near its centre is a touch, the casts it needs after the ones in flight, the speed it walks on at (0: it stays), its floor's
        ends)] of the mobs at the floor's height that will outlive our stars in flight."""
        made = self._survive                    # (asked by the shots, the turn tap and the steps of one look)
        if made[0] is s and made[1] == flying:
            return made[2]
        px, out, g, slow, ahead = self.st["touch_px"], [], s.ground, self.cfg.touch_slow, self.cfg.touch_ahead_s
        for j in s.level.tolist():
            left = self._left(s, j, flying.get(int(s.mob_id[j]), 0))
            if left >= 1:
                x, v, lo, hi = float(s.mob_x[j]), s.speed(j) if ahead else 0.0, -INF, INF
                if -slow < v < slow:
                    v = 0.0
                else:
                    k = None if g is None else g.index.get(int(s.mob_node[j]))
                    if k is not None and k < len(g.left):
                        lo, hi = float(g.left[k]), float(g.right[k])
                    else:                       # (no floor known: on as it walks)
                        lo, hi = x - 1e6, x + 1e6
                out.append((j, x, float(s.mob_half[j]) + px, left, v, lo, hi))
        self._survive = (s, dict(flying), out)
        return out

    @property
    def _pad(self) -> float:
        """How much further than the style's `touch_px` a jump-shot's landing keeps from a body."""
        return max(0.0, self.cfg.touch_land_px - self.st["touch_px"]) if self.cfg.touch_ahead_s else 0.0

    def _ends(self, s, g: dict) -> dict:
        """How long after this look each kind of shot's movement ends, s, as far as a mob's place is foretold (the module's text, THE TOUCHES)."""
        f, most = s.f, self.cfg.touch_ahead_s
        free = max(s.late, s.free_at - s.t)
        land, swing = free + (f.takeoff_lag_s or 0.0) + (f.air_s or 0.0), free + (f.swing_s or 0.0)
        return {"stand": min(most, land + g["stand"]), "move": min(most, land + g["move"]), "back": min(most, land + g["back"]),
                "ground": min(most, swing + g["ground"]), "hold": min(most, swing)}

    @property
    def step_habit(self) -> float:
        """The habit of a step away and of a jump over a mob, beside the most usual shot's 1 (config `step_refit`: as fitted on the newer play)."""
        again = self.st.get("step_refit") if self.cfg.step_refit else None
        return self.st["step_habit"] if again is None else again["habit"]

    @property
    def touch_s(self) -> float:
        """What a touch costs, s."""
        return self.st["touch_s"] * self.cfg.touch_times

    def _keys_in(self, s, g: dict) -> dict:
        """How long after this look each kind of shot's attack key goes down, s."""
        free = max(s.late, s.free_at - s.t)
        return {"stand": free + g["stand"] + g["off"], "move": free + g["move"] + g["off"], "back": free + g["back"] + g["back_off"], "ground": free + g["ground"], "hold": free}

    def _star_in(self, s, i: int, x: float, key: float) -> float:
        """How long after this look the first star of ours is at mob i, s: of those in the air at it, else of the shot whose key goes down at x in `key` s."""
        mid = int(s.mob_id[i])
        due = min((fl[0] for fl in self.flights if fl[1] == mid), default=None) if self.trust else None
        if due is not None:
            return max(0.0, due - s.period - self.cfg.flight_seen_s - s.t)
        share, per_px = (self.events_cfg.flight.get(self.registry.get("us.weapon_class")) or {}).get("hit", FLIGHT)
        return key + share * s.f.swing_s + per_px * abs(float(s.mob_x[i]) - x) + (s.f.takeoff_lag_s or 0.0)

    @staticmethod
    def _touching(near, x: float, more=(), t: float = 0.0, pad: float = 0.0, star: tuple | None = None) -> int:
        """How many of the mobs `near` (`_survivors`) touch us at x, `t` s from now, `pad` px further off than the style's margin; `more`:
        [(index, casts)] more casts at a mob - one they kill touches nobody; `star`: (index, s) the shot's own target, stopped then."""
        n = 0
        for j, mx, r, left, v, lo, hi in near:
            if v and t:
                mx = walked(mx, v, lo, hi, min(t, star[1]) if star is not None and star[0] == j else t)
            if abs(mx - x) <= r + pad and left - sum(k for i, k in more if i == j) >= 1:
                n += 1
        return n

    def _walked_into(self, s, side: int, px: float, target: int | None = None) -> int:
        """The mobs on our floor that will outlive our stars in flight and whose body a walk of `px` to that side
        reaches - the one we walk up to (`target`, an index) apart."""
        d = (s.mob_x - s.x) * side
        ok = (s.mob_seen & s.mob_live & (s.mob_node == int(s.floor)) & (d > 0)
              & (d - s.mob_half - self.st["touch_px"] <= px))
        if target is not None:
            ok[target] = False
        if not ok.any():
            return 0
        flying = self._flying()
        return sum(1 for j in np.flatnonzero(ok).tolist() if self._left(s, j, flying.get(int(s.mob_id[j]), 0)) >= 1)

    def _beyond(self, s, side: int):
        """(index, how far beyond the reach its body is) of the nearest seen live mob on our floor beyond the reach
        on that side; None."""
        memo = self._far
        if memo.get("s") is not s:              # once a tick, both sides
            memo.clear()
            memo["s"] = s
            if len(s.mob_id):
                ok = s.mob_seen & s.mob_live & (s.mob_node == int(s.floor))
                dx = s.mob_x - s.x
                for sd in (-1, 1):
                    d = np.where(ok, dx * sd - s.mob_half, np.inf)
                    d[d <= s.f.reach] = np.inf
                    j = int(np.argmin(d))
                    if d[j] < np.inf:
                        memo[sd] = (j, float(d[j]) - s.f.reach)
        return memo.get(side)

    def _low(self, s, side: int):
        """TOO LOW FOR THE BAND (the module's text): (index, how far to walk, what then lies between us and its body in units of the reach) of the nearest one to that side; None."""
        plat = None if not self.cfg.approach_low or s.place != "stand" or s.floor is None else getattr(s.ground, "platforms", {}).get(int(s.floor))
        if plat is None or not len(s.mob_id):
            return None
        d, half, n = (s.mob_x - s.x) * side, s.mob_half, int(s.floor)
        ok = s.mob_seen & s.mob_live & (s.mob_node == n) & (d > 0) & (d - half <= s.f.reach)
        end = (plat.right - s.x if side > 0 else s.x - plat.left) - LOW_PX
        if not ok.any() or end <= LOW_PX:
            return None

        def can(px):
            x = min(max(s.x + side * px, plat.left), plat.right)            # (we can stand a hair past our floor's end)
            return s.in_band(float(x), float(plat.y_at(x)), side)
        now = set(can(0.0).tolist())
        for j in sorted(np.flatnonzero(ok).tolist(), key=lambda j: d[j]):
            for px in () if j in now else np.arange(LOW_PX, min(end, float(d[j])), LOW_PX).tolist():
                if j in can(px) and j in can(px + LOW_PX):          # (a step further too: not the very edge of it)
                    return j, px + LOW_PX, (float(d[j]) - px - LOW_PX - float(half[j])) / s.f.reach
        return None

    def shoot_R(self, u: float | None = None) -> float:
        """A shooting distance for one approach, in units of the reach: the user's own at the quantile u (drawn when
        None; the median with humanizing off), narrowed toward the box's far end by the likeness dial, cut to the
        box."""
        if u is None:
            u = self.hz.rng.random() if self.hz.jitter > 0 else 0.5
        return min(1.0, 1.0 + self.likeness * (self.style.approach_R(u) - 1.0))

    # ---- the goal ------------------------------------------------------------------------------------------------
    def options(self, s) -> list:
        out = self._options(s)
        if self.idle.act is not None and self.way is None and s.seen and s.x is not None and s.view is not None:
            new = any(o.data["do"] != "linger" and (o.data["do"] != "go" or o.data["pick"].tier != "idle") for o in out)
            if self.idle.holds(s.t, new):       # something to do, not answered yet: what we were at goes on
                self.opts = out = [Option("linger", *self.where.linger(s), data={"do": "linger"})]
        return out

    def _options(self, s) -> list:
        self._track(s)
        self.opts, self.fore = [], None
        f, w = s.f, self.where if s.view is not None else None
        self.asked_now = False
        if not self.shots or f.reach is None or f.band is None or not f.swing_s:
            return self.opts
        if w is not None:
            self._topped(s)
            w.observe(s)
            self.lines += w.lines
            w.lines = []
        if self.resting:
            return self.opts
        if w is not None:
            self._follow(s)
            if self.way is not None and (not s.seen or s.x is None or s.place in ("air", "rope")
                                         or not self.way.leavable(s.t, s.place)):
                self._ask(s)                    # (on a rope; in the air and unseen it asks nothing)
                self.opts = self._go()
                return self.opts
        if s.seen and s.x is not None:
            self.out = None
            self.came = (self.came or 0) if abs(s.vx) < 20.0 else 1 if s.vx > 0 else -1
        elif w is not None and s.place != "rope" and self._hidden(s):
            self.opts = [Option("out of hiding", 0.0, self.cfg.round_s, data={"do": "out"})]
            return self.opts
        if not s.seen or s.x is None or s.floor_y is None or s.place == "rope":
            if w is not None and s.seen and s.x is not None and s.place == "rope":
                self._ask(s)
                self.opts = self._go()
            return self.opts
        prev = "g" if self._ground_run(s) else "-"
        self.fore = None if self.step is None else self._foresee(s)
        out = self._shots(s, prev, self._hold_side(s)) if self.fore is None else self._shots(self.fore[1], "-", 0)
        if self.fore is not None:
            self._came(s, out)
        if self.step is not None and self.step.plain == "the keys stay":
            out = [o for o in out if not self._rolls(o.data)] or out        # (the choice at the foretold end was one of these)
        if w is not None and out and self._past_leash(s):
            out = []
        if not out:
            self.exit = None                    # (a shot that comes on offer from here on is a surprise)
        if self.step is not None and out:       # a step away or a crossing under way: at its end the shots choose
            self.opts = out
            return out
        g = self.gaps(f)
        on = self._approaching(s)
        sides, steps, home, lows = (-1, 1), None, w is None or w.home(s.floor), False
        if w is not None:
            if not home:                        # the marks fence the approach
                sides, on = (), None
            if not out:                         # no shot: a step away, else where to go
                steps = [] if self._past_leash(s) else self._steps(s, False)
                if s.place == "air":            # nothing is chosen in the air: the last answer is not acted on there
                    self.pick, self.nowhere = None, False
                if not steps:
                    self._ask(s)
                    p, sides = self.pick, ()
                    if self.nowhere and p is None and home and self.cfg.approach_low:      # (asked, and it has no place: one too low for the band)
                        sides, lows, on = (-1, 1), True, on if on is not None and self.approach[0] == self.low else None
                    if p is not None:
                        side = 1 if p.x > s.x else -1
                        if p.own and p.tier == "seen" and home and (
                                (on is not None and self.walk == side) or self._beyond(s, side) is not None):
                            sides, on = (side,), on if self.walk == side else None
                        else:
                            self.opts = self._go()
                            return self.opts
        for side in sides:
            if not f.walk_speed:
                break
            if on is not None:                  # an approach under way: going on is the only option beside a shot
                if side != self.walk:
                    continue
                j, px = on
            else:
                far, low = None if lows else self._beyond(s, side), None
                if far is None:
                    low = None if not (lows or w is None) or any(o.data["do"] == "shot" for o in out) else self._low(s, side)
                    if low is None:
                        continue
                    far = low[0], low[1] - (1.0 - low[2]) * f.reach
                if low is None and self.shoot is None:          # drawn before it is offered: priced as it will be walked
                    self.shoot = self.shoot_R()
                j, px = far[0], far[1] + (1.0 - (self.shoot if low is None else low[2])) * f.reach
            touch = self._walked_into(s, side, px, j)
            out.append(Option(f"approach {SIDES[side]}", self._worth(s, j, self._left(s, j))
                              - s.rho * self.touch_s * touch,
                              px / f.walk_speed + f.cycle(g["off"], g["move"]),
                              data={"do": "approach", "side": side, "target": int(s.mob_id[j]), "touch": touch,
                                    "x_end": float(s.x + side * px), **({} if on is not None or low is None else {"low": low[2]})}))
        out += self._steps(s, any(o.data["do"] == "shot" for o in out)) if steps is None else steps
        if on is None and (w is None or steps is None or not out):      # (a mob of ours to walk up to: no staying)
            out.append(Option("wait", 0.0, self.cfg.round_s, data={"do": "wait"}) if w is None
                       else Option("linger", *w.linger(s), data={"do": "linger"}))
        self.opts = out
        return out

    # ---- where to go (the module's text) -------------------------------------------------------------------------
    def _follow(self, s) -> None:
        """The way under way: its failed moves told, its end; on the marks or off them."""
        if self.way is not None:
            if self.cfg.answer_top:
                self.way.out(s)
            if self.way.turned is not None:
                self._leapt(s)
            for link, what in self.way.news():
                name = "the walk" if link is None else f"{link.kind} {link.src}>{link.dst}"
                self.links[name] += 1
                self.stats["moves that failed"] += 1
                self.stats["links that failed twice"] += link is not None and self.links[name] == 2
                self.lines.append(f"go: {name} {what} (at {s.node}, x {0 if s.x is None else s.x:.0f}, y "
                                  f"{0 if s.y is None else s.y:.0f}; {self.links[name]} in this run) -> planned again, kept in use")
            if self.way.status != "run":
                if self.way.status == "failed" and self.trip is not None:
                    self.where.give_up(self.trip["place"], s.t)
                self._end_trip(s, "there" if self.way.status == "done" else f"given up: {self.way.reason}")
                self.loose = self.way.keys is None or bool(self.way.held)       # (None: it asked for nothing, and the key from before it is still down)
                self.idle.arrived()
                self.walk, self.way, self.asked = 0, None, (-INF, None)
                if s.place == "stand" and s.seen and s.floor_y is not None and self.pick is not None and self.pick.tier == "seen":
                    self.where.no_shot(s)
        if s.seen and s.place == "stand":
            if self.where.home(s.floor):
                if self.off is not None:
                    self.lines.append(f"home on the marks after {s.t - self.off['since']:.1f} s off them")
                self.off = None
            elif self.off is None:
                self.off = {"since": s.t, "leash": self._leash(), "said": False}
                self.lines.append(f"off the marks: on node {s.floor} at x {s.x:.0f} -> home")
                self.stats["off the marks"] += 1

    def _hidden(self, s) -> bool:
        """Our tag has been hidden for longer than the model's place is good, and no way is under way: somebody has to walk us out of it. Back the way we
        came first - there we were seen -; not out after some seconds, the other way."""
        gone, c = self.where.model.hidden, self.cfg
        if gone <= self.where.model.c.hidden_s or self.came is None:
            return False
        if self.out is None:
            self.out = [s.t + self.hz.between(*c.out_s), 0]
        if s.t < self.out[0]:
            return self.out[1] != 0
        self.out = [s.t + self.hz.between(*c.out_turn_s), -self.out[1] or -self.came or -s.facing or 1]
        self.stats["walked out of hiding"] += 1
        return True

    def _leash(self) -> float:
        """How long shots may hold us off the marks this time, s (the module's text, OFF THE MARKS)."""
        own = self.st.get("leash") if self.cfg.leash_own else None
        if not own:
            return self.hz.between(*self.cfg.leash_s)
        if self.hz.jitter <= 0:
            return own[len(own) // 2]
        r = self.hz.rng                         # between two of theirs that follow each other
        k = r.random() * (len(own) - 1)
        return own[int(k)] + (k - int(k)) * (own[int(k) + 1] - own[int(k)])

    def _past_leash(self, s) -> bool:
        o = self.off
        if o is None:
            return False
        if not o["said"]:
            ahead = max(0.0, self.where.way_home(s) - self.st.get("leash_left", 0.0)) if self.cfg.leash_own and self.st.get("leash") else 0.0
            if s.t - o["since"] + ahead <= o["leash"]:
                return False
        if not o["said"]:
            o["said"] = True
            self.lines.append(f"off the marks for {s.t - o['since']:.0f} s: the leash - home, no more shots on the way")
        return True

    def _elsewhere(self, s) -> bool:
        """Standing still is no sign of being stuck: the marks hold us and none of them is worth going to, or we climb."""
        return self.where is not None and s.view is not None and (
            (self.where.home_grounds is not None and self.pick is None and any(o.data["do"] == "linger" for o in self.opts))
            or (s.place == "rope" and (abs(s.vy) > 20.0 or self.way is not None and self.way.waiting)))

    def _ask(self, s) -> None:
        """Where to go, asked again at a yield point: when the live mobs in view change, each `where_again_s`, and at the end
        of a way or a shot."""
        if s.place == "air" or not s.seen or s.now < s.free_at - self.cfg.lead_s or s.t < self.again_t:
            return
        if self.way is not None and not self.way.leavable(s.t, s.place):
            return
        i = self.where.in_view(s)
        ids = frozenset(s.mob_id[i].tolist())
        if ids == self.asked[1] and s.t - self.asked[0] < self.cfg.where_again_s:
            return
        self.asked, self.asked_now = (s.t, ids), True
        self.stats["where: asked"] += 1
        g = self.gaps(s.f)
        self.pick = self.where.choose(s, self._counted(s, i), s.f.cycle(g["off"], g["move"]), g["move"], self._casts_of)
        self.nowhere = self.pick is None
        if self.idle.pick is not None and (self.pick is None or self.pick.tier == "back"):
            self.pick = self.idle.pick          # (a change of platform under way: on its rope, too)

    def _counted(self, s, i) -> list:
        """Of the mobs `i` the ones that will outlive our stars in flight, as `Where.choose` takes them; the ones we are passing only when there is no other."""
        flying, out, gone = self._flying(), [], self.passing(s.t)
        for j in i.tolist():
            mid = int(s.mob_id[j])
            left = self._left(s, j, flying.get(mid, 0))
            if left >= 1:
                out.append(Counted(j, left, mid in self.hurt))
        return [m for m in out if int(s.mob_id[m.i]) not in gone] or out

    def _casts_of(self, kind: int, attack: str | None = None) -> float | None:
        """The casts a kill of this kind: this run's, else the player's with this character on a recording, else None."""
        per = self.registry.get(f"hits.{kind}.{attack or self.where.f.attack}")
        return self.style.casts_a_kill(self.profile.name, kind) if per is None else per

    def _go(self) -> list:
        p = self.pick
        return [] if p is None else [Option(f"go {p.name}", p.gain, p.secs, data={"do": "go", "pick": p, "x": p.x})]

    def _same(self, p) -> bool:
        """Is it the place the way under way leads to (a few px either way: the mob it is for walks)?"""
        return self.way is not None and p.node == self.way.node and abs(p.x - self.way.x) <= self.cfg.where_same_px

    def _take_go(self, s, p, acts: list) -> None:
        self._let_go(s, acts)
        self.approach, self.step, self.doubt, self.dry = None, None, False, 0      # (its own walk key turns us)
        if self._same(p):
            return
        if self.way is None or self.trip["place"] != p.place:
            self._end_trip(s, "another place")
            self.trip = {"place": p.place, "name": p.name, "since": s.t, "foretold": p.secs}
            self.stats[f"go: {p.tier}"] += 1
            self.stats["go: another floor"] += not p.own
            self.events.append(f"go at {s.t:.2f} s: from {s.node} x {s.x:.0f} to {p.name} (node {p.node} x {p.x:.0f}; "
                               f"{p.tier}, {p.gain:.0f} EXP, the way {p.secs:.1f} s)")
        if self.way is not None:
            acts.append(Halt(self.way, self.name))
        ahead, self.early = self.early, None    # (its walk began in the swing: the same way, the take-off drawn then)
        self.way = ahead[1] if ahead is not None and ahead[0].node == p.node and abs(ahead[0].x - p.x) <= self.cfg.where_same_px else self._new_way(p)
        self.loose = False

    def _new_way(self, p) -> Mover:
        m = Mover(self.where.ways, self.where.model, p.node, p.x, self.hz, moves=self.moves, upto=p.upto)
        m.allowed, m.off_for, m.may_pass = self.where.home, self._off_for, self.may_pass
        return m

    # ---- the end of a wait under a rope's top (mover.py has the rule)
    def _off_for(self, s, leaps, rope: int, y: float) -> tuple | None:
        """Is there EXP below that outweighs the place we climb to: (which leap, its place)."""
        if self.pick is None:
            return None
        g = self.gaps(s.f)
        return self.where.leap_for(s, self._counted(s, self.where.in_view(s)), s.f.cycle(g["off"], g["move"]), g["move"], leaps, rope, y, self.pick, self.st["touch_s"])

    def may_pass(self, s, top: float) -> bool:
        """May we take the worst touch of a mob on the floor at this height: our HP stays over the critical line after it (HP not read: no)."""
        at = np.flatnonzero(s.mob_seen & s.mob_live & (np.abs(s.mob_y - top) < EXIT_PX))
        worst = max((float(self.registry.get(f"mob.{int(k)}.touch_damage") or 0.0) for k in s.mob_kind[at]), default=0.0) * self.cfg.touch_most
        return s.hp is not None and bool(s.hp_max) and s.hp - worst >= self.cfg.hp_critical * s.hp_max

    def _leapt(self, s) -> None:
        """The way leaped off its rope for a place below: that is where we go now."""
        p, self.way.turned = self.way.turned, None
        self._end_trip(s, "left by a leap off the rope")
        self.trip, self.pick = {"place": p.place, "name": p.name, "since": s.t, "foretold": p.secs}, p
        self.where.turned(p)
        self.stats["go: by a leap for EXP"] += 1
        self.events.append(f"go at {s.t:.2f} s: by a leap off a rope to {p.name} (node {p.node} x {p.x:.0f}; seen, {p.gain:.0f} EXP, the way {p.secs:.1f} s)")

    def _end_trip(self, s, why: str) -> None:
        if self.trip is not None:
            self.events.append(f"go to {self.trip['name']}: {why} after {s.t - self.trip['since']:.1f} s "
                               f"(foretold {self.trip['foretold']:.1f})")
            self.trip = None

    def _leave_way(self, s, why: str, acts: list) -> None:
        """The way ends here: only its walk key stays down, and it is ours now."""
        if self.way is not None:
            self._end_trip(s, why)
            acts.append(Halt(self.way, self.name))
            self.walk, self.way = self.way.side, None
            acts.append(Walk(self.walk, self.name))
        self.asked = (-INF, None)

    def go_on(self, s, acts: list) -> None:
        """One look of the way under way, our tag seen or not (the mover knows for how long our place is good without it)."""
        self._recheck(s, acts)
        if self.kept is None and self._planted(s) and self.hold_planned > self.hold_done and s.seen and self._punches(s, self.last.side):
            self._let_go(s, acts)               # (a mob in the punch zone before the held key's next cast)
            self.stats["hold: let go, a mob in the punch zone"] += 1
        self._walk_on(s, acts)
        if self.loose and self.way is None:
            self.loose = False
            acts.append(Walk(self.walk, self.name))
        waits = self.where.ways.waits if self.where is not None else ()
        if waits:
            self.events += waits
            self.stats["waits under a rope's top"] += len(waits)
            waits.clear()
        if self.where is not None and self.where.ways.told:
            self.lines += self.where.ways.told
            self.stats["take-offs refused again and again"] += len(self.where.ways.told)
            self.where.ways.told.clear()
        if self.way is None or s.now < s.free_at - (self.cfg.walk_on_s if self.cfg.walk_on else 0.0):
            return
        self.walk = 0                           # the walk key is the way's from here on
        acts.append(Go(self.way, s, self.name))

    def _topped(self, s) -> None:
        """Are we out at a rope's top (the module's text, WHAT WE SEE COMING)?"""
        if not s.seen:
            return
        if s.place == "rope":
            self.hung, self.exit = (int(s.node), s.t, frozenset(s.mob_id[s.mob_seen & s.mob_live].tolist()) if len(s.mob_id) else frozenset()), None
        elif self.hung is not None:
            (node, t, mobs), self.hung = self.hung, None
            ropes = self.where.ways.map.ropes
            if s.place == "stand" and 0 <= -1 - node < len(ropes) and s.y - ropes[-1 - node].top <= TOP_PX:
                self.exit = (t, mobs)
        elif s.place != "stand":
            self.exit = None

    def _recheck(self, s, acts: list) -> None:
        """The shot handed over ahead of its moment: is it still right (the module's text, WHAT WE SEE COMING)? If not it is taken back."""
        k = self.kept
        if k is None or k["play"].handle is None:
            return
        p = k["play"]
        if getattr(p.handle, "refused", False) or p.first is None or s.now + s.period >= p.first:
            self.kept = None                    # (its first key goes down before our next look could stop it)
            if k["step"] is not None and getattr(p.handle, "refused", False):
                self.walk = 0                   # (nobody ends the walk but us)
                acts.append(Walk(0, self.name))
            return
        why = "a hit or a later landing" if getattr(p.handle, "cancelled", False) else self._changed(s, k)
        if why is None:
            return
        self.kept, self.again_t, self.walk = None, -INF, k["walk"]
        self.hold_planned = self.hold_done
        if k["step"] is not None:               # the step goes on, and what follows it is chosen at its end like a surprise
            self.step = k["step"]
            self.step.plain = why
        acts += [TakeBack(p, why, self.name), Walk(self.walk, self.name)]
        self.stats[f"chosen again: {why}"] += 1

    def _changed(self, s, k: dict) -> str | None:
        """What has changed since that shot was chosen, or None."""
        if self.hurt_t > k["t"]:
            return "a hit"
        if s.seen and s.place == "air" and not k["air"]:
            return "a hit"
        if k["step"] is not None and any(int(s.mob_id[j]) not in k["mobs"] for j in s.level):
            return "a new mob"
        if s.seen and s.floor_y is not None and not (abs(s.y - k["y"]) <= AT_FLOOR_PX < s.floor_y - k["y"]):
            k["y"] = s.floor_y                  # (the floor under us now - but told a px through the one we land on, the next one down is not it)
        if s.seen and s.place == "air" and s.f.gravity:         # (thrown in our jump, or its landing lies lower than it was foretold)
            g, h = s.f.gravity, max(0.0, k["y"] - s.y)
            if s.t + (math.sqrt(s.vy * s.vy + 2 * g * h) - s.vy) / g > k["play"].act + s.period:
                return "a hit or a later landing"
        i = next((i for i, m in enumerate(s.mob_id) if int(m) == k["target"]), None)
        if i is None or not s.mob_live[i]:
            return "its mob is gone"
        if not s.seen or not s.mob_seen[i]:
            return None                         # (one look without it, or without us, says nothing)
        d = k["data"]
        if not d["shot"].jump and self._punches(s, k["side"], d["x"]):
            return "a mob in the punch zone"
        ups = [0.0] if not d["shot"].jump else [s.f.rise(o) for o in (*d["off"], sum(d["off"]) / 2)] if d["off"] else [s.rise]
        return None if any(i in s.in_band(d["x"], k["y"] - up, k["side"]) for up in ups) else "its mob is out of reach"

    def _walk_on(self, s, acts: list) -> None:
        """The walk goes on through the last kill (the module's text): the walk key to the next place goes down now."""
        c = self.cfg
        if (not c.walk_on or not self.live or self.where is None or s.view is None or not s.seen or s.x is None
                or s.floor not in self.where.ways.map.floors    # (off a rope with no floor known below: the rope's number)
                or s.place not in ("stand", "air") or not s.free_at - c.walk_on_s <= s.now < s.free_at
                or self.step is not None or self.approach is not None or self.hold_planned > self.hold_done
                or self.way is not None
                or any(isinstance(a, (Play, Walk, Go, Keep)) for a in acts)
                or any(o.data["do"] in ("shot", "step", "cross") for o in self.opts)):
            return
        mobs = self._counted(s, self.where.in_view(s))
        ids = frozenset(int(s.mob_id[m.i]) for m in mobs)
        if ids != self.next[1] or s.t - self.next[0] >= c.where_again_s:
            g = self.gaps(s.f)
            p = self.where.choose(s, mobs, s.f.cycle(g["off"], g["move"]), g["move"], self._casts_of)
            way = None if p is None else self._new_way(p)
            x = s.x if s.x_cast is None else s.x_cast
            self.next = (s.t, ids, 0 if p is None else way.first_side(int(s.floor), float(x)), None if p is None else (p, way))
            self.stats["where: asked in a swing"] += 1
        side = self.next[2]
        if side and not self._walk_blocked(s, side):
            self.early = self.next[3]
            if side != self.walk:               # (a moving shot's key already goes there: it stays down)
                self.walk = side
                acts.append(Walk(side, self.name))
                self.stats["walked on through a kill"] += 1

    def _walk_blocked(self, s, side: int) -> bool:
        """Our floor's end is near on that side, or a mob that will survive is in the way."""
        c, v = self.cfg, s.f.walk_speed
        p, x = self.where.ways.map.floors[int(s.floor)], s.x if s.x_cast is None else s.x_cast
        return ((p.right - x if side > 0 else x - p.left) < c.walk_on_edge_s * v
                or self._walked_into(s, side, c.walk_on_clear_s * v) > 0)

    def _approaching(self, s):
        """(the index of the mob we are walking up to, how far it still is beyond the distance drawn for it) while an
        approach is UNDER WAY - its walk key asked down, its mob seen, alive, on our floor and not yet at that
        distance; else None (the module's text, THE APPROACH IS KEPT)."""
        if self.approach is None or not self.walk:
            return None
        k = next((k for k, m in enumerate(s.mob_id) if int(m) == self.approach[0]), None)
        if k is None or not s.mob_seen[k] or not s.mob_live[k] or int(s.mob_node[k]) != int(s.floor):
            return None
        over = (float(s.mob_x[k]) - s.x) * self.walk - float(s.mob_half[k]) - self.approach[1] * s.f.reach
        return (k, over) if over > 0 else None

    def at_yield(self, s) -> bool:
        return s.place != "air" and s.now >= s.free_at and (self.way is None or self.way.leavable(s.t, s.place))

    def decision_due(self, s) -> bool:
        if s.now < s.free_at - self.cfg.lead_s or s.t < self.again_t:
            return False                        # in the air, in a swing: nothing is re-planned
        if self.step is not None:               # a step away, a crossing: to its end
            if not self._step_over(s):
                return False
            if self.fore is None:               # (a foretold end: `take` ends it)
                if self.steps_told:
                    self.stats[f"a step's end not foretold: {'nobody is left' if self.step.over else self.step.plain or 'no end told in time'}"] += 1
                self.step = None
        if self.way is not None:                # a way under way: for a shot, for another place, to stay - never in the air
            return (s.place != "air" and s.seen and self.way.leavable(s.t, s.place)
                    and any(o.data["do"] != "go" or not self._same(o.data["pick"]) for o in self.opts))
        if self._approaching(s) is not None and not any(
                (o.data["do"] == "shot" and o.data["target"] not in self.passed)
                or (o.data["do"] == "approach" and (o.data["touch"] > self.priced or o.data["side"] != self.walk))
                or o.data["do"] in ("go", "linger") for o in self.opts):
            return False                        # an approach under way, no new shot, its walk no worse: nothing is
        #                                         chosen again
        if s.place == "air" and self.where is not None and s.view is not None and all(
                o.data["do"] in ("linger", "approach") for o in self.opts):
            return False                        # (where to go is chosen on the ground)
        if self.opts and self.opts[0].data["do"] == "out":
            return True                         # (hidden: "air" is only where we were last seen)
        return not (s.place == "air" and s.t >= s.free_at)        # an air we did not plan (a knock-back, a fall;
                                                                  # the frame's place: its own time `t`)

    def state(self, s) -> str:
        """What the goal is doing on this tick, for the log - `decision_due`'s own reasons, in its order: "unseen" (no
        options: we are not seen, or on a rope), "rest" (the Rest goal has the body), "go" (a way under way), "air" / "swing" (the body is not free yet), "again" (a gesture was
        just asked for), "approach" (under way, no new shot), "deciding" (a choice is due), "wait" (it is, and
        waiting is the only option)."""
        if not self.opts:
            return "rest" if self.resting else "unseen"
        if self.way is not None:
            return "go"
        if self.decision_due(s):
            return "wait" if all(o.data["do"] in ("wait", "linger") for o in self.opts) else "deciding"
        if s.now < s.free_at - self.cfg.lead_s:
            return "swing" if s.place != "air" and s.t < s.swing_until else "air"
        if s.t < self.again_t:
            return "again"
        return "approach" if self._approaching(s) is not None else "air"

    def context(self, s) -> str:
        return ("g" if self._ground_run(s) else "-") + "|" + ("m" if s.moving else "s")

    def terms(self, s) -> dict:
        r = lambda v: None if v is None or abs(v) == INF else round(v, 3)      # noqa: E731
        aimed = self._aimed[2] if self._aimed[0] is (s if self.fore is None else self.fore[1]) else {}       # (a step's end foretold: the shots from there)
        place = next((x.name for x in self.jumps if not (x.moving or x.back)), None)
        return {"free_at": r(s.free_at), "facing": s.facing, "walk": self.walk, "hold": self._hold_side(s),
                "step": None if self.step is None else [self.step.side, round(self.step.px, 1)],
                "approach": None if self.approach is None else [self.approach[0], round(self.approach[1], 3)],
                **({} if self.fore is None else {"step_end": r(self.fore[0])}), "dry": self.dry, "no_mp": self.no_mp, "box": [len(aimed.get((place, sd), ())) for sd in (-1, 1)],
                "state": self.state(s), "due": bool(self.opts) and self.decision_due(s), "turned": sorted(self.turned),
                **self._where_terms(s)}

    def _where_terms(self, s) -> dict:
        if self.where is None or s.view is None:
            return {}
        p, w = self.pick, self.where.terms()
        w["pick"] = None if p is None else [p.name, p.node, round(p.x, 1), p.tier, p.own]
        w["off"] = None if self.off is None else round(s.t - self.off["since"], 2)
        w["passing"] = sorted(self.passing(s.t))
        a = self.idle.act
        w["idle"] = None if a is None else [a["do"], *(round(a[k], 2) for k in ("x", "until") if k in a)]
        w["body"] = self.where.model.terms()
        if self.told < len(self.moves):
            w["moves"], self.told = self.moves[self.told:], len(self.moves)
        if self.asked_now:
            w["rows"] = self.where.rows
        return {"where": w}

    def _plant(self, s, o: Option) -> bool:
        """At a ground shot's press: would the hold win at this cast's end, as things stand (the module's text)?"""
        d = o.data
        if self.hold_shot is None or s.place != "stand" and not (self.cfg.plant_air and s.place == "air" and s.t <= s.air_until + s.period):
            return False
        if self._left(s, d["i"], sum(1 for fl in self.flights if fl[1] == d["target"]) if self.trust else 0) < 2:
            return False                        # (B6: a hold begins at a target that needs 2 casts or more)
        opts = self._shots(s, "g", d["side"], hit=d["i"])
        if not any(x.data["shot"].held for x in opts):
            return False
        for x in opts:
            x.V = value.net(x.gain, x.secs, s.rho)
        best = choose(opts, self.style.tau(self.name, s.rho), self.style.kappa(self.name), self.likeness, self.hz)
        return best.data["shot"].held

    def _stop_walk(self, acts: list) -> None:
        if self.walk:
            self.walk = 0
            acts.append(Walk(0, self.name))

    def _let_go(self, s, acts: list) -> None:
        if self._planted(s) and self.hold_planned > self.hold_done:
            acts.append(LetGo(self.last, self.name))
            self.hold_planned = self.hold_done

    def take(self, s, option: Option, acts: list) -> None:
        d, exit = option.data, self.exit
        if d["do"] not in ("linger", "wait"):   # (a look more on the spot: the first shot is still to come)
            self.exit = None
        if not self.live:                       # open loop: nobody plays our intents - nothing of ours is under way
            self.doubt = False
            return
        if d["do"] != "linger" and (d["do"] != "go" or d["pick"].tier != "idle"):
            self.idle.reset()                   # (something to do: the next empty stretch begins anew)
        if d["do"] == "go":
            self._take_go(s, d["pick"], acts)
            return
        if self.way is not None:
            self._leave_way(s, {"linger": "to stay"}.get(d["do"], f"left for {'an' if d['do'][0] == 'a' else 'a'} {d['do']}"), acts)
        elif d["do"] != "linger":
            self.asked = (-INF, None)           # after it: where to go is asked anew
        if d["do"] in ("step", "cross"):
            self._take_step(s, d, option.secs, acts)
            return
        fore = self.fore if d["do"] == "shot" and self.step is not None else None
        late = fore is not None and fore[0] + min(fore[1].change[0], 0.0) < self.step.since.get(d["target"], INF) + self.step.react
        if fore is not None and (self.doubt or not self._rolls(d) or d["target"] not in self.step.mobs or late):
            # a surprise, or no change of keys to foretell: it ends as it always did, the shot chosen then
            self.step.plain = "the facing is doubted" if self.doubt else "the keys stay" if not self._rolls(d) else "a new mob" if d["target"] not in self.step.mobs else "on offer too late"
            return
        if self.doubt:                          # the facing is doubted: first a tap to the side we believe we face
            if s.t < s.swing_until:             # (never inside a swing: the game drops it)
                self._let_go(s, acts)
                self.again_t = s.swing_until
                return
            self.doubt, self.dry = False, 0
            self.stats["doubt: a turn tap"] += 1
            if s.facing and not self._planted(s):
                self._stop_walk(acts)
                self.last = Play("turn", s.facing, goal=self.name)
                acts.append(self.last)
                self.again_t = s.t + self.hz.between(*self.st["again_s"])
                return
        if d["do"] == "out":
            self._let_go(s, acts)
            self.approach = None
            if self.walk != self.out[1]:
                self.walk = self.out[1]
                acts.append(Walk(self.walk, self.name))
            return
        if d["do"] in ("wait", "linger"):
            self._let_go(s, acts)
            self.approach = None
            what, arg = self.idle.step(s, lambda: self.where.change(s), lambda side: self._room(s, side, s.f)) if self._on_marks(s) else ("stand", None)
            if what == "go":
                self.pick = arg                 # (offered as a `go` from the next look on)
            elif what == "stand":
                self._stop_walk(acts)
            elif s.t < s.swing_until and self.walk != arg:
                return                          # a walk key first pressed inside a swing may be dropped: at its end
            else:
                if self.walk != arg:
                    self.walk = arg
                    acts.append(Walk(arg, self.name))
                if what == "hop" and s.place == "stand" and s.now >= s.free_at:
                    self.last = Play("jump", arg, True, None, 0, self.name)
                    acts.append(self.last)
                    self.again_t = s.t + self.hz.between(*self.st["again_s"])
                    self.stats["idle: a hop"] += 1
            return
        if d["do"] == "approach":
            self._let_go(s, acts)
            if s.t < s.swing_until and self.walk != d["side"]:
                return                          # a walk key first pressed inside a swing may be dropped: at its end
            offered = {o.data["target"] for o in self.opts if o.data["do"] == "shot"}
            if self.approach is None or self.approach[0] != d["target"]:
                drawn = d["low"] if "low" in d else self.shoot if self.shoot is not None else self.shoot_R()
                self.low = None
                if "low" in d:
                    self.low = d["target"]
                    self.stats["approach: too low for the band"] += 1
                self.approach, self.passed, self.shoot = (d["target"], drawn), offered, None
            else:
                self.passed |= offered          # going on: the shots on offer now were weighed against it
            self.priced = d["touch"]            # ... and so was the walk, with these touches
            if self.walk != d["side"]:
                self.walk = d["side"]
                acts.append(Walk(self.walk, self.name))
            return
        shot, side = d["shot"], d["side"]
        self.again_t = s.t + self.hz.between(*self.st["again_s"])
        if shot.held:
            self.drawn = (option.name, d["target"])
            self.stats["hold: one more cast"] += 1
            if self.hold_planned <= self.hold_done:
                self.hold_planned = self.hold_done + 1
                acts.append(Keep(self.last, 1, self.name))
            return
        early = fore is None and self.turns_timed and d["turn"] and not shot.back and s.now < s.free_at
        if d["turn"] and not shot.back and s.t < s.swing_until and not early and fore is None:     # a turn tapped inside a swing is dropped by
            self._let_go(s, acts)                                   # the game: at its end (a backward shot turns in
            self.again_t = s.swing_until                            # the air, after its jump key)
            return
        self._let_go(s, acts)
        if shot.back:
            if self.walk == side:
                self._stop_walk(acts)            # a walk key toward its mob: let go first
            self.away, self.walk = self.walk, 0  # the one away is the gesture's own: it lets it go
        elif fore is None and self.walk and (not shot.moving or self.walk != side):
            self._stop_walk(acts)                # (the other side's walk key first: never both down at the chord)
        what, casts = ("back_shot", 1) if shot.back else ("jump_shot", 1) if shot.jump else ("ground_shot", 1)
        if not shot.jump and self._plant(s if fore is None else fore[1], option):
            what, casts = "held_shot", 2
        self.last = Play(what, side, shot.moving, "free" if s.now < s.free_at else None, casts, self.name, off=d["off"],
                         lead=d["lead"], gap=d.get("gap"))
        if fore is not None:
            self.last.anchor, self.last.change, self.last.ref, self.last.since = "step_end", fore[1].change, fore[0], self.step.since[d["target"]]
        elif early:
            self.last.anchor, self.last.answers = "turn", self.st["answers"]["turn"]
        elif self.cfg.answer_top and exit is not None and d["target"] in exit[1] and s.now >= s.free_at and self.st.get("answers"):
            self.last.anchor, self.last.answers, self.last.ref = "top", self.st["answers"]["top"], exit[0]
        self.kept = None
        if self.last.answers is not None or fore is not None or what == "held_shot" and s.place == "air":
            self.last.watched = True
            self.kept = {"play": self.last, "t": s.t, "side": side, "target": d["target"], "data": d, "y": s.floor_y, "walk": self.walk,
                         "air": s.place == "air", "step": None}
            if fore is not None:                # (the step goes on if it is taken back)
                self.kept.update(y=fore[1].floor_y, step=self.step, mobs=frozenset(s.mob_id.tolist()))
                self.step, self.walk = None, 0  # (the walk key ends by the gesture's own change of keys)
            self.stats[f"seen coming: {'a hold after the landing' if self.last.anchor in (None, 'free') else self.last.anchor}"] += 1
        self.drawn = (option.name, d["target"])
        self.hold_planned, self.hold_done = (casts, 0) if what == "held_shot" else (0, 0)
        acts.append(self.last)
        if shot.moving:
            self.walk = side                     # the gesture leaves the side's walk key down
        if d["turn"]:
            self.turned.add(d["target"])
            self.turn_play = self.last
        self.approach = None
        self.stats[shot.name] += 1

    def _on_marks(self, s) -> bool:
        """Platform mode, on one of its floors: here the wait has the player's idle moves."""
        return self.where is not None and s.view is not None and self.where.home_grounds is not None and self.where.home(s.floor)

    def _take_step(self, s, d: dict, secs: float, acts: list) -> None:
        side, walk_s = d["side"], self.cfg.step_max_px / s.f.walk_speed + 0.5
        self.doubt, self.dry = False, 0         # (its own walk key turns us)
        self._let_go(s, acts)
        self.approach, self.stepped = None, True
        cross = d["do"] == "cross"
        self.step = Step(side, 0.0 if cross else d["px"], (s.t + secs if cross else max(s.now, s.free_at)) + walk_s, s.t, frozenset(s.mob_id.tolist()), None if cross else s.x_cast, s.place == "stand" and not cross, None if cross else d["target"],
                         plain="a crossing" if cross else None)
        if self.steps_told and not cross:
            self.step.moment = self._moment()
            self.step.react = self.gaps(s.f)["react"] if self.hands is None else self.hands.reaction()
            if d["need"] <= d["px"] and (not self.cfg.step_true or self._shot_from(s, s.mob_id.tolist().index(d["target"]), [d["x_end"]])[0]):
                self.step.since[d["target"]] = s.now        # (the step was chosen because a shot back at its mob is on offer from there - for the mob where it is, not only where it will be)
        if cross:
            self.last = Play("jump", side, True, None, 0, self.name, lead=d["lead"])
            acts.append(self.last)
            self.walk = side                    # the gesture leaves the side's walk key down
            self.again_t = s.t + self.hz.between(*self.st["again_s"])
            self.stats["a jump over a mob"] += 1
            return
        if self.walk != side:
            self.walk = side
            acts.append(Walk(side, self.name))
        self.step_px, self.step_u = self._draw_step(), self._draw_u()
        self.stats["a step away"] += 1

    def stop(self, s, acts: list) -> None:
        """Another goal takes the body: nothing of ours stays down."""
        self.idle.reset()
        self.step = None
        self._let_go(s, acts)
        self._leave_way(s, "another goal", acts)
        if self.loose:                          # (found on this very look: `go_on`, which lets go of it, is not asked any more)
            self.loose, self.walk = False, 0
            acts.append(Walk(0, self.name))
        self._stop_walk(acts)
        self.approach = None
