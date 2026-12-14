"""PLAN-wide-view M4: the coordinate table of what the bank stores (question 1), written as JSON + Markdown.
    python tools/wide/m4_tables.py   -> F:/dev/maple-corpus/work/wide-view-plan/m4/coords.json, coords.md
Classes: map (the map's own px), screen (px of the 1366x768 frame), minimap (px of the minimap), graph (node id),
none (time, keys, HUD numbers, counts). view = 'yes' where the content is shaped by the 1366x700 view (only recorded
while inside it, a time it entered / left it, a count over it), even when the unit is map px. Samples: the files named
(opened 2026-12-14); writers: file:line in the worktree `wide-view-plan` (dev) or origin/utility-build."""
import json
from pathlib import Path

OUT = Path("F:/dev/maple-corpus/work/wide-view-plan/m4")
S30 = "maps/Line 1 Area 1 (10003061)/2026-11-21_0002_farming_30m35s_s00"
KR = "work/20261213_101643_2#0/track/rows_000.pkl n=1800"
R = [
    # thing, field, coords, view, writer, sample
    ("stay video (.mkv)", "pixels", "screen (whole 1366x768 frame)", "is the view", "neuro/runtime/video.py:40 W,H=1366,768; ffmpeg -s 1366x768", "ffprobe: hevc 1366x768 gbrp 60/1"),
    ("video.json", "w, h, fps, chunk, counts, cmd", "none (w/h = the frame size)", "no", "neuro/runtime/video.py:99; tools/data/corpus.py:1144", S30 + "/video.json w 1366 h 768"),
    ("frames.jsonl", "n, t, h (sha), d, cut, drop", "none", "no", "neuro/runtime/video.py:183-185", '{"n": 0, "t": 0.0075, "cur": [947, 253]}'),
    ("frames.jsonl", "cur [x, y]", "screen (frame px; absent outside the picture); 2 frames ahead of the picture (HANDOFF)", "absent when outside the 1366 picture", "neuro/runtime/video.py:183; record.py:260 screen.cursor()", '"cur": [947, 253]'),
    ("frames.jsonl", "b (mouse buttons bits)", "none", "no", "neuro/runtime/video.py", "-"),
    ("keys.jsonl", "t, key, down, inj, end", "none", "no", "neuro/runtime/keylog.py:103", '{"t": 0.1127, "key": "right", "down": true}'),
    ("session.json", "config (nav px: jump_height 70, walk_speed 125, marker_dx...), keys, humanize", "map px (nav) / none", "no", "neuro/runtime/session.py", "sessions/20261121_000219_2/session.json"),
    ("session.json", "capture.picture", "text: 'game picture at x (0, 1366), 1366x768 native (no resize) (dxcam)'", "no", "neuro/runtime/record.py:227 session.write(capture={picture: where})", "sessions/20261121_000219_2/session.json"),
    ("manifest.jsonl / stay.json", "frames, n_frames, t, minutes, attacks, first_attack, marks, held, fades, files, bytes, job, level, map, labels", "none (no frame size field)", "no ('how': minimap = the stay was cut by the on-screen minimap)", "tools/data/corpus.py:884 _line", "manifest row 20261121_000219_2#0"),
    ("lie/<section>/lie.json", "t, frames, seen, presses", "none", "no", "tools/data/corpus.py (lie)", "lie/2026-11-18_233550_.../lie.json"),
    ("kept replay meta.json", "cap, map, frames, no_cam, chunk(s), t, observe_s, bytes, code, tracker_stats", "none (no frame size)", "tracker_stats counts (rejected_edge 14337) are view-shaped", "tools/perc/track/dump.py:217", "work/20261121_000219_2#0/track/meta.json"),
    ("kept replay row", "n, frame, t, ms, shadow_ms, sp_ms", "none", "no", "tools/perc/track/dump.py:174,207", KR),
    ("kept replay row", "C (scene_cam)", "map px of the screen's top-left corner (map = screen + C)", "clamped so the 1366x768 view stays inside vrBounds (measured: view x reaches vrBounds left/right exactly on 4 maps)", "dump.py:174 obs.scene_cam", "C (-20, 1179)"),
    ("kept replay row", "cam, cam_src", "map px (tracker camera)", "as C", "dump.py:174", "cam (-20.0, 1179.0) 'exact'"),
    ("kept replay row", "me", "screen (our feet / tag point)", "only while our tag is on screen", "dump.py:175 obs.me", "me (705.0, 548)"),
    ("kept replay row", "me_map", "map px (me + C)", "no (we are always in view)", "dump.py:175", "me_map (685.0, 1727.0)"),
    ("kept replay row", "map_pos / facts.map_pos, platform, rope", "map px derived from the MINIMAP dot (nav.localize)", "needs the minimap at its 1366 place; None on 118 of 120 sampled rows of the newest replay", "dump.py:175; facts.py:72", "null"),
    ("kept replay row", "mobs (world.py Track.as_dict): id, mob, kind, state, x, y, vx, platform, air, unseen, src, vis, score, anim, facing", "x, y, vx map px; platform = navmap platform id; sx, sy screen", "yes: tracks born / ended at the screen's edge (tracker_stats.rejected_edge), unseen counts time off view", "dump.py:175; neuro/perception/world.py", "{x 892, y 1725, sx 912, sy 546, platform 162, state dying}"),
    ("kept replay row", "shadow (track/mobs.py via replay_mobs.row_of): id, mob, state, x, y, sx, sy, src, unseen, cover, node, air, vis, facing, born_how, first_pose, born, can, hp, hp_t", "x, y map; sx, sy screen; node graph; can = map x range; hp = meter share", "yes: born_how 'came into view' (mobs.py:713, _edge at SW/PLAY_H), born time = when first in view, cover 'out of view', mob_left after offscreen_s", "tools/perc/track/replay_mobs.py:112-118; neuro/track/mobs.py:68 SW,PLAY_H,SH=1366,700,768", "{x 648, y 1725, sx 668, sy 546, node 186, born_how 'came into view', born 16.905}"),
    ("kept replay row", "shadow_ev, sp_ev", "none (ids, times)", "yes (events of entering / leaving view)", "dump.py:181,185", "[]"),
    ("kept replay row", "sp_view", "packed bits, one per spawn point: in view now", "yes (spawns.py:123 cx in [0,1366), cy in [0,700))", "replay_mobs.py:121-123", "bytes[5]"),
    ("kept replay row", "explained, world_px", "none (share / count over the 1366x700 play area)", "yes (pixel counts of the view)", "dump.py:195", "0.979, 873705"),
    ("kept replay row", "ev_check", "none (counts)", "no", "dump.py:204", "(n, same)"),
    ("FrameFacts (row.facts)", "t, v, tag_look, fit_ms, drops_ms, movers_ms, clouds_ms, meters_ms", "none", "no", "neuro/perception/facts.py:50-100", "v 8"),
    ("FrameFacts", "tag (x, y, w, h, score), tags [(x, y, w, h)]", "screen", "yes (only tags on screen)", "facts.py:52,76", "tag (667, 548, 76, 17, 0.894)"),
    ("FrameFacts", "hp, mp, exp_points", "none (HUD numbers; read at fixed 1366 places hud.py:49-51,139)", "HUD layout", "facts.py:54-56", "hp (369, 532), exp 3648"),
    ("FrameFacts", "slots {key: [kind, id, amount]}", "none (read at hud.py:15 SLOTS screen places)", "HUD layout", "facts.py:57", "shift [action, ...]"),
    ("FrameFacts", "dot", "minimap px relative to hud.MINIMAP_BOX (4, 66, 210, 186)", "minimap layout", "facts.py:68", "null"),
    ("FrameFacts", "scene_cam, scene_share", "map px / share", "as C", "facts.py:73-75", "(-20, 1179), 0.86"),
    ("FrameFacts", "lie (on, score, top-left)", "screen", "no", "facts.py:77", "(false, false, false)"),
    ("FrameFacts", "patches [(x, y, w, h, area)]", "screen", "yes (blobs of the 1366x700 difference)", "facts.py:78", "(1212, 0, 154, 50, 6684)"),
    ("FrameFacts", "fit [{type, pose, facing, feet, opacity, seen, absent, covered, n_inf, n_seen, votes, layer, tint, cloud, n_cloud}]", "feet screen; layer = map layer; counts in px", "yes (n_seen / covered count on-screen pixels)", "facts.py:80; neuro/perception/fit.py:80", "feet [1202, 310]"),
    ("FrameFacts", "fit_hints [{id, mob, sx, sy, pose, n_inf, n_seen, n_abs, o}]", "screen", "yes (fit.py:410: only feet inside -40..SW+40 x 0..PLAY_H+68)", "facts.py:82", "{sx 912, sy 546}"),
    ("FrameFacts", "drops [{item, f, box, feet, ring, dy, fh, layer, votes, kind, n_op, seen, ...}]", "box / feet screen; dy = map px to the foothold; fh foothold id", "yes (only on screen)", "neuro/perception/drops.py:515-518", "box [893, 523, 25, 25], feet [905, 548], fh 158"),
    ("FrameFacts", "movers [(back, X map, found, share)]", "map px", "no", "facts.py:87", "(2, ...)"),
    ("FrameFacts", "clouds [(id, pic, map x, map y, vx, vy, opacity, seen, share, px)]", "map px", "on screen only", "facts.py:93", "-"),
    ("FrameFacts", "meters [(x0, y0, fill, cols, cand)]", "screen", "yes", "facts.py:98", "[]"),
    ("kept replay bits_NNN.pkl", "(n, shows, world)", "screen bitmaps, (700, 1366) bool, packbits + zlib; size implicit (dump.py:52,86 constants)", "is the view", "dump.py:197", "119525 bytes unpacked = 956200 bits = 700x1366"),
    ("kept replay chains.pkl", "type, parts[pts (i,t,x,y,pose,face,o,tint,seen,cov,ns,sx,sy)], gaps (t, t, dx, dy, amb), start, end", "x, y map; sx, sy screen; gaps dx/dy map", "yes (oracle.py:25 edge(): sx<70 or >SW-70; start/end kinds at the view edge)", "tools/perc/track/cache.py:5; oracle.py:22", "work/20261120_235747_1#0/track/chains.pkl: 166 chains"),
    ("kept replay sound_cells.npz", "U, W, F (289x1015 int), origin (-592, -704), CELL 4", "map px grid (4 px cells)", "yes (counts of frames a place was in view)", "tools/perc/track/sound.py:136", "work/20261121_000219_2#0/track/sound_cells.npz"),
    ("kept replay today.jsonl", "n, mobs (world.py tracks on labelled frames)", "as row.mobs", "yes", "tools/perc/track/label_sets.py:1428", "{id 1, x 355, y 260, sx 87, sy 608}"),
    ("replay/loot3.jsonl (old replay)", "n, frame, t, cam, me, me_map, map_pos, mobs, ...", "as the kept replay row", "yes", "tools/perc/replay/run.py", "work/20261121_000219_2#0/replay/loot3.jsonl"),
    ("labels L1 (200 fr, 13 caps)", "mobs[{feet, type, cls, place, node}], unsure/false [[x,y]], us {feet, place, node}", "feet screen; node graph", "picked from the 1366 view; 10 of 1019 points have x outside 0..1366, 4 at y>=700", "tools/perc/track/label_sets.py write", "labels/20261121_000219_2#0/labels/L1.json n 24656"),
    ("labels L2 (100 fr, 13 caps)", "mobs[{feet, cover, track, can}]", "feet screen; can map x range", "yes: cover 'edge'; 17 of 100 feet x outside 0..1366, 11 y>=700", "label_sets.py", "L2 n 38380 feet [-30, 208] cover edge"),
    ("labels L3 (50 fr, 13 caps)", "mobs[{feet, born_how}], birth {how}", "feet screen", "yes: how 'view' = came into view at the 1366 edge", "label_sets.py", "L3 n 28531 feet [1390, 622] how view"),
    ("labels L4 (100 fr, 2 caps)", "mobs[{feet, who, pose}], hit_begin {t}", "feet screen", "no (who hit)", "label_sets.py", "L4 n 99425"),
    ("labels L5 (200 fr, 2 caps)", "tags[{box, class, place, node}]", "box screen; node graph", "only tags in view", "label_sets.py", "L5 n 67833"),
    ("labels L6 (50 fr, 12 caps)", "drop {item, x, y, feet, from, from_death {t, x, y, chain}}", "x, y map; feet screen", "deaths seen in view", "label_sets.py", "L6 n 95630 x 1690 y 73 feet [654, 551]"),
    ("labels L7 (100 fr, 43 caps)", "slots {key: 'Name amount'}", "none (HUD)", "HUD layout", "label_sets.py", "L7 n 66751"),
    ("labels L8 (40 fr, 13 caps)", "mobs[{feet, there, can}], remembered {track, can, there}", "feet screen; can map x range", "yes (remembered = out of sight)", "label_sets.py", "L8 n 108960"),
    ("labels L9 (112 fr, 12 caps)", "mobs[{feet, meter {fill, L, R, band}, band_at}]", "feet, band_at screen", "on-screen meters", "PLAN-tracker step 5a labellers", "L9 n 5729"),
    ("labels.json v2 old (300 fr, 1 cap 20261116_012059_1#0)", "mobs[{feet, type, cls}], unsure, false; cams.json {frame: C}; patches.json {C, patches, tracks}", "feet screen; cams map px", "cls 'x' (edge)", "tools/perc/labels/label.py", "labels/20261116_012059_1#0/labels.json"),
    ("gate cache runs/play/<run>/replay/fp_<fp>_<clip>.jsonl", "n, frame, t, cam, me, me_map, map_pos, mobs (x, y map; sx, sy screen), scene_cam, patches", "as the kept replay row", "yes; compared at |dsx|,|dsy| <= 20 screen px (gate.py:111)", "tools/perc/replay/run.py:103", "runs/play/20261116_085108_3/replay/fp_64effbeb30_line1.jsonl"),
    ("bench baseline tests/perf_baseline.json", "ms per part p50/p90, fps, frames 40, machine, date", "none (time) - over 1366x768 frames (bench.py:29 SCREEN)", "cost scales with the frame", "tools/perf/bench.py:139", "tick p50 18.4 ms, 54.3 fps, 2026-11-16"),
    ("track-plan step5 <cap>_frames.pkl", "frames (n, t, hp, mp, exp, me, place, recs (id,kind,confirmed,state,x,y,seen,pose,facing,hp,hp_t,vis,life), evs, cam), keys, stats", "me, x, y, cam map px", "yes (records only while tracked; stats 'out of view')", "tools/perc/track/replay_events.py:112-122", "step5/20261211_224146_1_0_frames.pkl"),
    ("track-plan step5 <cap>_events.pkl", "events {ev, t, id, kind, how, ...}, casts (me map), witnesses (x, y map), rules (reach (0, 430, -60, 90) px relative)", "map px / none", "yes: mob_new how 'came into view'/'there at entry', mob_left 'out of view', player_new/left, spawn_seen", "replay_events.py run", "step5/20261126_202434_4_0_events.pkl (2531 events)"),
    ("track-plan step4a <cap>.pkl (drops)", "lives {x, yf, fh, node, born_view, cover {edge, out, absent}, end {me}}, me, C, deaths", "map px", "yes: born_view, cover out/edge (track/drops.py:420 SW/PLAY_H)", "tools/perc/track (drops replay)", "step4a/20261120_235747_1_0.pkl (77 lives)"),
    ("utility-plan step2*/open_loop/<SPEC>_casts.json", "t, kind, f, tj, t_dec, tg {dx, dy, st, lag, id}, tdx, near, opts [{name, side, secs, gain, habit, V, row, ctx}]", "dx / near map px relative to us; none", "yes (a target exists only if tracked in view)", "origin/utility-build tools/brain/replay_combat.py", "step2b1/open_loop/REF_P3_casts.json (165 casts)"),
    ("utility-plan step2b1/casts.json", "t, us [x, y], mobs [{x, y, cx, gap, near, far, overlap, feet_dy, top_up, star_over}], target, witness, lines [['num', t, id, value, [x0,y0,x1,y1]]]", "us / mobs map px; gaps relative map px; lines' boxes SCREEN px", "yes (mobs tracked in view; damage numbers found in y<700, close_look.py:8)", "origin/utility-build tools/brain/close_casts.py", "step2b1/casts.json (229 casts, cap 20261213_101643_2#0)"),
    ("utility-plan threat/casts.json", "near_gap, near_close, near_ttc, n_near_floor, n_surv, side150", "map px relative; counts", "yes (counts of tracked mobs)", "origin/utility-build tools/brain/threat_casts.py", "threat/casts.json (2640 casts)"),
    ("utility-plan visits (amend_rests.py:366, proto_play.py:252)", "[node, t_start, t_end, i0, i1], live_in / live_out", "graph node; counts of live mobs", "live counts view-shaped", "origin/utility-build tools/brain/amend_rests.py, proto_play.py", "only inside the tools' JSON (amend/...); work/brain-plan/where.txt"),
    ("utility-plan amend cache (capload.py)", "T, me, cam, hp, mp, exp, mobs (id, kind, x, y, node, state, hp), drops (x, y, cls), players (id, x, y, node), place, node, vx, vy", "map px; node graph", "yes (mobs / drops / players only while in view)", "origin/utility-build tools/brain/capload.py:31", "work/utility-plan/amend/cache"),
    ("utility-plan keys_*.json, goals_*.json", "holds, chords, rhythm; goal shares, loot near_first", "none (keys, times); loot near_first = map px", "goal 'loot' / 'shoot' depend on tracked drops / mobs", "origin/utility-build tools/brain/keys_anatomy.py, goal_timeline.py", "keys_assassin.json, goals_assassin.json (3 caps)"),
]


def main():
    rows = [dict(zip(("thing", "field", "coords", "view_shaped", "writer", "sample"), r)) for r in R]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "coords.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    md = ["| thing | field | coordinate system | shaped by the view? | writer | sample |", "|---|---|---|---|---|---|"]
    md += ["| " + " | ".join(str(r[k]).replace("|", "/") for k in ("thing", "field", "coords", "view_shaped", "writer",
                                                                    "sample")) + " |" for r in rows]
    (OUT / "coords.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(len(rows), "rows ->", OUT)


if __name__ == "__main__":
    main()
