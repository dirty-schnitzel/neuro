"""The tracker's rules are in seconds, not in frames (docs/prompts/bot-fps.md step 1; the user, 2026-12-10: the live
bot looks 30 times a second, recordings stay at 60): the same motion fed at 60 and at 30 frames a second gives the
same tracks. The two rules that counted frames (F:/dev/maple-corpus/work/fps30/REPORT.md, Part 3, 1-2):
  - the player tag's gate was a flat tag_gate px a FRAME for a track seen on the frame before, so a tag falling
    at under tag_vy broke out of it at 30 (23 px a look against 16);
  - a player's sideways speed came from the sighting 5 back, only when that was 0.03-0.15 s ago: 0.167 s at 30,
    so every player's vx read 0 there."""
import pytest

from test_track_players import body, frame, tracker

RATES = (60, 30)


def feed(trk, fps, t0, seconds, tag_at):
    """`tag_at(t)` -> the tag's (x, y) at time t; a 60 px name with a player's body on it. -> the last frame's t."""
    t = t0
    for i in range(1, int(round(seconds * fps)) + 1):
        t = t0 + i / fps
        x, y = (int(round(v)) for v in tag_at(t))
        f, ev = frame(t, [(x, y, 60, 17)], [body(x, 60, 70, top=y)])
        trk.update(f, ev)
    return t


@pytest.mark.parametrize("fps", RATES)
def test_a_falling_tag_stays_on_its_track(fps):
    """A player falling at 700 px/s (config tag_vy allows 800): one track for the whole fall at either rate - the
    tag followed from look to look, not lost at each and taken back as "the same tag coming back"."""
    trk = tracker(keep=True)
    assert 700 < trk.cfg.tag_vy
    t0 = feed(trk, fps, 0.0, 0.2, lambda t: (400, 120))             # known before it falls
    feed(trk, fps, t0, 0.45, lambda t: (400, 120 + 700 * (t - t0)))
    tracks = trk.finish()
    assert len(tracks) == 1, [(tr.id, tr.seen) for tr in tracks]
    assert tracks[0].seen == round(0.2 * fps) + round(0.45 * fps)
    assert trk.next_id == 2 and not trk.stats["absorbed: back"]     # no other track was ever born
    assert tracks[0].vy == pytest.approx(700, rel=0.05)


@pytest.mark.parametrize("fps", RATES)
def test_a_walking_players_speed_is_the_same_at_either_rate(fps):
    """150 px/s along the floor: vx reads ~150, not 0 (whole pixels over a window of 0.067-0.083 s: within one
    pixel of the true step each end, +-15 %)."""
    for v in (150, -150):
        trk = tracker()
        feed(trk, fps, 0.0, 0.6, lambda t: (600 + v * t, 501))
        (p,) = trk.records
        assert p.vx == pytest.approx(v, rel=0.15), p.vx


@pytest.mark.parametrize("fps", RATES)
def test_a_tag_that_jumps_farther_than_it_could_move_is_another_track(fps):
    """The gate still holds at either rate: 200 px sideways from one look to the next is not the same tag (tag_vx
    260 px/s: 0.7 s away), nor "the same tag back" within the 0.3 s it is watched."""
    trk = tracker(keep=True)
    t0 = feed(trk, fps, 0.0, 0.3, lambda t: (400, 501))
    feed(trk, fps, t0, 0.3, lambda t: (600, 501))
    assert len(trk.finish()) == 2 and not trk.stats["absorbed: back"]
