"""M3 of PLAN-wide-view: the audit's table of 1366x768 assumptions, written by hand from reading the code (the
greps of m3_grep.py found the candidates). Writes assumptions.json + assumptions.md to
F:/dev/maple-corpus/work/wide-view-plan/m3/.

kind: 1 size constant / alias / buffer, 2 fixed screen rectangle or anchor, 3 screen-edge rule / screen<->map,
      4 cost tied to the pixel count, 5 file format storing or assuming a size.
becomes: DERIVE = derives from W/H once those are a variable; MEASURE = a new measured place (needs a 1920 frame);
         SAME = unchanged (map px / relative to a body); RETHINK = a rule to re-think.

    .venv\\Scripts\\python.exe tools\\wide\\m3_table.py
"""
import json
from pathlib import Path

OUT = Path("F:/dev/maple-corpus/work/wide-view-plan/m3")
D, M, S, R = "DERIVE", "MEASURE", "SAME", "RETHINK"

ROWS = [
    # module, file:line, branch, assumes, kind, becomes, note, reach
    ("capture", "neuro/capture.py:24", "dev", "W, H = 1366, 768: THE frame size", 1, D,
     "every grab is normalize()d to it", "window.py, runner.py, record.py import it; Screen used by every loop"),
    ("capture", "neuro/capture.py:61-66", "dev", "normalize(): any picture not 768x1366 is cv2.resize(INTER_AREA) to 1366x768", 1, R,
     "today a 1920x1080 client picture is SHRUNK to 1366x768 (resampled: the scene model cannot register it); "
     "question: no resize at all when the window is the target size", "Screen.grab / grab_numbered: every frame"),
    ("capture", "neuro/capture.py:50-58", "dev", "game_columns(): want = round(h * 1366/768): the picture is 16:9; pillarbox detection", 1, R,
     "1920x1080 is 16:9 too, so want == w and the whole width is taken; holds only if the game keeps 16:9", "calibrate()"),
    ("capture", "neuro/capture.py:164-165", "dev", "Screen.check(): client area != (1366, 768) -> state 'size'", 1, D,
     "LOUD: window.guard raises WindowLost on every grab -> the hunt pauses forever", "pace.checked_grab, Aim.ok, every loop"),
    ("capture", "neuro/capture.py:234-236", "dev", "cursor(): scale = box height / 768, frame coords 0..W, 0..H", 1, D,
     "frames.jsonl 'cur' and the Lie Detector clicks read it", "hunt_v2, goto, record (frames.jsonl)"),
    ("runtime", "neuro/runtime/window.py:18,40-41,80", "dev", "imports capture W, H; messages and re-aim wait for a 1366x768 client", 1, D,
     "pause until the client is 1366x768 again", "every loop with a guard"),
    ("runtime", "neuro/runtime/runner.py:35,222-224", "dev", "refuse(): picture != SCREEN_W x SCREEN_H (1366x768) -> no hunt", 1, D,
     "LOUD: a hunt / goto is refused with 'set the game windowed at exactly 1366x768'", "run, serve F7, goto, motor-check (ub)"),
    ("runtime", "neuro/runtime/record.py:174-179", "dev+ub(161)", "_native(): picture != 1366x768 -> nothing recorded", 5, D,
     "LOUD: record / serve F5 refuse", "record, serve"),
    ("runtime", "neuro/runtime/video.py:40,59,84", "dev", "W, H = 1366, 768: the encoder's -s size (defaults; no caller passes w, h)", 5, D,
     "SILENT if frames were bigger: ffmpeg rawvideo pipe of 1366x768 fed 1920x1080 bytes = a garbled video; "
     "BACKLOG 120 frames '~375 MB' becomes ~750 MB", "VideoWriter: record.py x2, recorder.py, tools/data/corpus.py"),
    ("runtime", "neuro/runtime/video.py:51", "dev", "is_dark(): mean of every 16th pixel < 1.0", 4, S, "a share, size-free", "record (loading-screen cuts)"),
    ("runtime", "neuro/runtime/record.py:16 / frames.jsonl", "dev", "'cur' = the mouse in frame px of a 1366x768 frame", 5, R,
     "the bank holds no size per capture: a 1920 capture needs the size written (frames.jsonl / note)", "tools/perc/ld/cursor_delay.py, corpus.py"),
    ("config", "neuro/config.py:1", "dev+ub", "docstring: 'All pixel values are in the normalized 1366x768 game frame'", 1, R,
     "most pixel values are map px or body-relative (SAME); the screen-border ones are listed below", "-"),
    ("config", "neuro/config.py:272 (ub 274) Track.edge_px", "dev+ub", "(70, 70, 10, 60): 'came into view' = feet within this of the left/right/bottom/top", 3, D,
     "the margins are px from the borders (sizes of a body / a walk), the borders move with W / PLAY_H", "track/mobs.py:748 (_edge, births)"),
    ("config", "neuro/config.py:300,318 look_edge, look_out (20, 8, 40)", "dev", "a drop's look: share on screen; feet past the sides / top / bottom", 3, D,
     "relative to the screen border", "track/drops.py:419"),
    ("config", "neuro/config.py:319 landed_px (30, 60, 10)", "dev", "'landed in view': this far inside the sides / under the top / over the bottom", 3, D,
     "relative to the screen border", "track/drops.py:364"),
    ("config", "neuro/config.py:341 tag_edge = 6", "dev", "a tag box within 6 px of the screen's border / a UI rect is cut", 3, D,
     "relative to the border", "track/players.py:404, 489"),
    ("config", "neuro/config.py:369 log_rows (602, 14, 6, 1363, 1369, 1000)", "dev", "the message log's tag boxes: first row y 602, right edge x 1363-1369, centre right of x 1000", 2, M,
     "read on a 1920 frame: where the message log's rows sit (bottom-anchored? right-anchored?)", "track/players.py:295"),
    ("config", "neuro/config.py:242-244 margin, offscreen_s 4.0", "dev", "old tracker: unseen out of view kept 4 s", 3, R,
     "a wider view sees a mob for longer; the 4 s was fitted on 1366 (state_model.md 199-201)", "perception/world.py"),
    ("config", "neuro/config.py:227 gate_y_jump (14, 700)", "dev", "700 here is px/s of a jumper, NOT the play height", 1, S, "false positive of the grep", "-"),
    ("scene", "neuro/scene.py:40", "dev", "W, H, PLAY_H = 1366, 768, 700", 1, D,
     "the play area's height 700 = 768 - the 68-px status bar: the bar's height at 1080 must be read", "scene.py (expected, marks, register, locate, diff, Camera, Movers), clouds.py, 6 tools/tests"),
    ("scene", "neuro/scene.py:41,268-283,346,366", "dev", "WOFF, HOFF = 683, 468: the background parallax formula's 'screen centre' (683 = W/2; 468 = 768 - 300)", 1, M,
     "fit again on 1920 frames (tools/perc/redesign/exp_backfit.py): expected 960 and 780 if the rule holds - MEASURE, the docstring calls them 'a constant of the client'",
     "every background layer's place: Scene.expected, Movers"),
    ("scene", "neuro/scene.py:387,397,306", "dev", "background groups pre-drawn over the 4 corner cameras: meta w - W, h - H; planes W x H", 1, D,
     "a map narrower than the view (w - W < 0) is not foreseen", "Scene._compose at load"),
    ("scene", "neuro/scene.py:540,562,599,632,656,690", "dev", "defaults w = W, h = PLAY_H for expected / marks / register / locate / diff / Camera", 1, D,
     "callers pass nothing", "perceiver, fit, drops, tools"),
    ("scene", "neuro/scene.py:562-583", "dev", "marks(): n = 6000 edge marks, one per 16x16 cell, spread over the view", 4, R,
     "the same 6000 over ~2x the area = half the density (register's precision / cost)", "Camera.update every tick"),
    ("scene", "neuro/scene.py:777-779,815", "dev", "Movers: tiles canvas padded by one screen (H, W) each side", 1, D, "-", "Movers (cloud / mover maps)"),
    ("scene", "neuro/scene.py:42 PAD = 200; neuro/cover.py:19", "dev", "the rendered scene = footholds / vrBounds + 200 px", 3, R,
     "HC pins the camera to the left / top bound when the map is narrower / lower than the view: 97 of 241 scene maps are under 1920 wide "
     "(24 under 1366), 14 under 1080 high (m3_vr.py) - the view then reaches past right bound + 200? what the client shows there: MEASURE", "scene build (assets scene) + cover"),
    ("scene", "neuro/scene.py:843 / 838", "dev", "Movers.find: f = frame[:PLAY_H]", 1, D, "-", "perceiver"),
    ("cover", "neuro/cover.py:147", "dev", "visible(..., w = 1366, h = 700) default", 1, D, "own literal, not scene.W", "perception (front scenery)"),
    ("livemap", "neuro/livemap.py:89", "dev", "the console map's screen span = C[0] .. C[0] + 1366", 3, D, "literal", "livemap console"),
    ("perception/vote", "neuro/perception/vote.py:39", "dev", "PLAY_H, SW = 700, 1366 (second definition)", 1, D,
     "the source for perceiver, fit, drops (+ tools)", "neuro: 3 modules; 5 files in all"),
    ("perception/vote", "neuro/perception/vote.py:172,231,314-315,336", "dev", "vote plane (SW + 2 pad) x (PLAY_H + 2 pad); cell grid -(-SW // cell)", 4, D,
     "GPU memory and time scale with the area (~2.0x for 1920 x ~1012)", "Voter (the fit)"),
    ("perception/fit", "neuro/perception/fit.py:177,210-226,313,347,379,421,439,489-490", "dev", "warm-up frame zeros((PLAY_H, SW)); stage buffers; taken (PLAY_H+2P, SW+2P); feet window -40..SW+40 x 0..PLAY_H+68", 1, D,
     "the -40 / +68 margins are body-relative (SAME)", "Fitter: every tick"),
    ("perception/drops", "neuro/perception/drops.py:41,120-133,227-238,319-320,389-390,408", "dev", "buffers (PLAY_H, SW), g_arange (PLAY_H-1)*(SW-1), window clipping", 1, D, "-", "drop finder (shadow)"),
    ("perception/clouds", "neuro/perception/clouds.py:29,31,78,109-174,196,233,242", "dev", "imports scene PLAY_H, W as SW; coarse grid S = 4 -> (175, 342) cells; buffers (PLAY_H, SW)", 4, D,
     "cost already 15-58 ms once a second at 1366 (HANDOFF): ~2x pixels", "Perion-region maps"),
    ("perception/meters", "neuro/perception/meters.py:39,98", "dev", "PLAY_H = 700 (third definition)", 1, D, "DX / offsets are body-relative (SAME)", "track/mobs _meters"),
    ("perception/world", "neuro/perception/world.py:16,193,196,233-234", "dev", "SCREEN_W, SCREEN_H, PLAY_H = 1366, 768, 700; _in_view: -40 <= sx < 1366+40, 0 <= sy < 700+40; occlusion plane", 3, D,
     "fourth definition; the old tracker that the live brain v2 reads", "brain v2 via Perceiver"),
    ("perception/perceiver", "neuro/perception/perceiver.py:278", "dev", "slot reader runs only if frame.shape[:2] == (768, 1366)", 1, D,
     "SILENT: on another size the hotkeys are never read (no potion counts, no error)", "us.slots -> utility Potion goal (ub)"),
    ("perception/perceiver", "neuro/perception/perceiver.py:314", "dev", "tag search near the edge: not 150 < x < frame.shape[1] - 150", 3, S, "already from the frame's width", "-"),
    ("perception/perceiver", "neuro/perception/perceiver.py:362-366", "dev", "camera seed = minimap map_pos - our tag's screen px", 3, S,
     "screen <-> map is C (map = screen + C) everywhere; no centre constant", "Scene camera"),
    ("perception/perceiver", "neuro/perception/perceiver.py:452,502-510", "dev", "shadow UI = UI_RECTS; world mask = ui[:CHAT_WORLD[3]] - the play height taken from the chat rect's bottom (700)", 2, M,
     "a hidden second source of PLAY_H", "fit + drops world mask"),
    ("perception/hud", "neuro/perception/hud.py:8-9 UI_RECTS", "dev", "minimap (0,0,215,195), quest helper (1140,45,1366,160), chat (285,630,850,768), keycaps (930,620,1085,705), status bar (285,700,1366,768)", 2, M,
     "read each on a 1920 frame: which are left-, right-, bottom-anchored, and their sizes (UI drawn 1:1 or scaled?)", "ui_mask: perceiver, selfpos, tags, scene, players; 38 files"),
    ("perception/hud", "neuro/perception/hud.py:11,15-16 QUICKSLOT_RECT, SLOTS", "dev", "keycap cells at (942..1047, 631/665), 28x25", 2, M, "the old slot test", "slot_filled (brain v2)"),
    ("perception/hud", "neuro/perception/hud.py:14 CHAT_WORLD", "dev", "(285, 630, 850, 700): the minimized chat's rect counted as world", 2, M, "-", "perceiver._world_ui"),
    ("perception/hud", "neuro/perception/hud.py:18 MINIMAP_BOX", "dev", "(4, 66, 210, 186): the minimap dot's box", 2, M, "top-left anchored: likely the same, to check", "minimap_dot (old path)"),
    ("perception/hud", "neuro/perception/hud.py:22-28 minimap_rect", "dev", "measured window + 5 px right, 14 below, panels to (0,0)", 2, S, "relative to the measured window", "-"),
    ("perception/hud", "neuro/perception/hud.py:49-51,139-141 HP_TEXT, MP_TEXT, NUM_Y, EXP_TEXT", "dev", "HP x 505-612, MP x 613-720, row y 740, EXP at (749, 740) (1 px left of the stretched-era place)", 2, M,
     "read the status bar's text places on a 1920 frame", "HP / MP / EXP readers -> potions, exp_meter"),
    ("perception/slots", "neuro/perception/slots.py:49", "dev", "BX, BY = 933, 588: the QuickSlot panel's corner", 2, M, "the panel itself is the client's picture (1:1)", "perceiver (guarded by the shape test)"),
    ("perception/liedetector", "neuro/perception/liedetector.py:77", "dev", "GPU warm-up with zeros((768, 1366, 3))", 1, D,
     "the look itself is a whole-frame template search (size-free), cost ~2x pixels", "LD every ~0.3 s"),
    ("perception/selfpos", "neuro/perception/selfpos.py:89", "dev", "warm-up zeros((768, 1366)); the rest uses frame.shape", 1, D, "-", "our tag"),
    ("perception/selfpos", "neuro/perception/selfpos.py:42-63,116-130", "dev", "find_self radius 220 / edge search from frame width", 3, S, "-", "-"),
    ("nav/localize", "neuro/nav/localize.py:27", "dev", "SEARCH = (0, 40, 470, 520): where the minimap window can be", 2, M,
     "top-left anchored: check the minimap's place and size at 1920", "identify.py, MinimapLocator"),
    ("nav/localize", "neuro/nav/localize.py:171", "dev", "comment: sub-pixel jitter from 3440 -> 1366 scaling", 1, S, "historical", "-"),
    ("nav/identify", "neuro/nav/identify.py:95,202", "dev", "map name crop relative to the minimap window", 2, S, "relative to the measured window", "-"),
    ("track/evidence", "neuro/track/evidence.py:24,62,78-91,154-155,205", "dev", "PLAY_H, SW = 700, 1366; flat index y * 1366 + x into the bitmaps", 5, D,
     "fifth definition; SILENT with a wrong SW", "mobs, players, drops of the new tracker; 3 tools/tests import it"),
    ("track/mobs", "neuro/track/mobs.py:68,246-247", "dev", "SW, PLAY_H, SH = 1366, 700, 768; share of the body on screen (R.on)", 3, D, "-", "the mob tracker"),
    ("track/mobs", "neuro/track/mobs.py:654-659", "dev", "_crosses_edge: box past x 0 / 1366 or below y 768 (SH, not PLAY_H)", 3, D, "bottom = the window, not the play area", "tested tracks"),
    ("track/mobs", "neuro/track/mobs.py:747-749", "dev", "_edge: born within edge_px of the borders", 3, D, "-", "births ('came into view')"),
    ("track/players", "neuro/track/players.py:60,173,376,405", "dev", "SW, SH, PLAY_H = 1366, 768, 700; tag rows > 712 or < 85 not a body; _why cut at the border", 3, D, "85 = a body over the tag: relative", "players, pets, our tag"),
    ("track/drops", "neuro/track/drops.py:56,365,420", "dev", "SW, PLAY_H = 1366, 700; landed / out-of-view tests", 3, D, "-", "drops tracker"),
    ("track/spawns", "neuro/track/spawns.py:29,123", "dev", "SW, PLAY_H = 1366, 700; spawn point on screen", 3, D, "-", "spawn points"),
    ("track (concept)", "docs/state_model.md:83-85, 199-201", "dev", "view = the play area 1366 x 700; out of view kept 4 s", 3, R,
     "the data model names the view's size; ML features that encode 'in view' change meaning with the view", "the model"),
    ("brain v2 / v3", "neuro/brain/v2/scene.py:36,76; v3/model.py:28,155", "dev", "dx in screen px when both seen this frame, else map px", 3, S, "a difference: size-free", "brain v2"),
    ("brain utility", "neuro/brain/utility/combat.py:419; style.py edge_px", "ub", "edge_px = px from a FLOOR's end (map px)", 3, S, "not a screen edge", "utility Combat"),
    ("brain utility", "neuro/brain/utility/style.py (approach_R, keep, band, casts_a_kill)", "ub", "habits fitted from the user's casts recorded with a 1366-wide view", 3, R,
     "with more of the map in view the user's choices (which side, how far) may change: re-fit on 1920 footage?", "Combat's habit / value terms"),
    ("brain utility", "tests/arena.py", "ub", "no screen px found (map px world)", 3, S, "-", "-"),
    ("runtime (ub)", "neuro/runtime/hunt_utility.py:258, motor_check.py:707, pace.py:114-129", "ub", "grab via checked_grab -> window.guard", 1, D, "LOUD (WindowLost) as dev", "utility hunts, motor-check"),
    ("assets", "neuro/gamedata.py; assets/mcw/*", "dev", "no view size in the client export (map.json, mobs, items, minimap.png in map / canvas px)", 5, S, "-", "assets build"),
    ("assets", "assets/scene/<map>/scene.json, scene.png", "dev", "map coordinates; area = footholds / vrBounds + PAD 200; backs stored unplaced", 5, S,
     "only PAD vs a view wider than the map (scene row above)", "assets scene"),
    ("assets", "assets/*.npy (self_tag, exp_digits, hud_slash, lie_detector_*)", "dev", "templates cut 1:1 from 1366 native frames", 2, M,
     "valid only if the client draws UI / tags at the same pixel size at 1920", "selfpos, hud, liedetector"),
    ("tools/perc/track", "tools/perc/track/dump.py:22-34,52,82-86", "dev", "kept replay bits_NNN.pkl: packbits of (700, 1366), unpacked [:700*1366].reshape(700, 1366); no size stored", 5, R,
     "SILENT: a 1920 replay unpacked with these constants is garbage; the format needs its size", "every step of PLAN-tracker; ~35 files read dump"),
    ("tools/perc/replay", "tools/perc/replay/gate.py:40", "dev", "CLIPS: native 1366x768 PNG clips; base jsonl per fingerprint", 5, R, "the gate's clips are all 1366: a 1920 gate needs new clips", "perception gate"),
    ("tools/perf", "tools/perf/bench.py:29,77; tests/perf_baseline.json", "dev", "SCREEN = (1366, 768); fixture perf_ant4 = 45 frames 1366x768; baseline ms of that size", 5, R,
     "the 'bot speed' line is a 1366 number; a 1920 bench needs 1920 fixture frames and a new baseline", "every pytest (conftest)"),
    ("tools/data", "tools/data/corpus.py:58,422-423,480,533,739,956,1063-1064", "dev+ub", "the bank refuses a video not 1366x768; luma of rows :700; corner sheet 768 high", 5, D,
     "LOUD on filing a 1920 capture", "corpus add / check / every reader"),
    ("tools/livemap", "tools/livemap/proto.py:36,218-452", "dev", "W, H, PLAY_H redefined; viewer frame (PLAY_H, W)", 1, D, "-", "the viewer prototype"),
    ("tools/perc", "tools/perc/scene_check.py:90; frames.py:307,315", "dev", "h, w = PLAY_H, 1366; ok/tot arrays of 1366 columns", 1, D, "-", "scene check, frames tool"),
    ("tools/combat", "tools/combat/probe/bot_presses.py:108; mark.py:126; sheet.py:12-13", "dev", "crop clamps to 1366 / 768; default centre (683, 500)", 1, D, "picture sheets only", "probe tools"),
    ("tools/brain (ub)", "tools/brain/close_bot.py:272; close_sheet.py:57; close_look.py:54", "ub", "crop clamps to 1366 / 700", 1, D, "picture sheets only", "2b-1 measurement tools"),
    ("tools (other)", "28 more tools redefine SW, PLAY_H = 1366, 700 (list (a))", "dev", "own copies of the constants", 1, D, "~100 tool files with literals in tools/loot, perc/scenery, perc/redesign, perc/synth, perc/fit, perc/track", "offline only"),
    ("labels", "tools/perc/labels/*.jsonl, tools/loot/labels/*.json, bank labels\\", "dev", "boxes in screen px of a 1366x768 frame, no size field", 5, R,
     "a label file does not say its frame size: 1920 labels need one", "label_eval.py, synth, loot tools"),
    ("tests", "tests/fixtures (perf_ant4 45, look_snails 4, 8 single) + 47 test files", "dev+ub", "np.zeros/full((768, 1366, 3)) x ~25, (PLAY_H, SW) x ~11, monitor geometry 1366 in test_capture*.py, synth fixtures in 1366 coords", 1, D,
     "see the tests section of the report", "pytest"),
    ("rules", ".claude/rules/perception.md:12-14; CLAUDE.md Environment; HANDOFF", "dev", "'a window that is not native 1366x768 does not start a hunt'", 1, R, "a stated rule", "-"),
    ("rules", "docs/game_rules.md:787-806 (J. The camera)", "dev", "HC: camera centred on our feet, chase speed 12 / view px (1366: 0.91 s, 768: 0.51 s), pinned left/top when the map is smaller than the view", 3, R,
     "the view size enters the chase speed; the original client's numbers are NOT FOUND (question 20)", "viewer / engine, not perception"),
]

FIELDS = ("module", "file_line", "branch", "assumes", "kind", "becomes", "note", "reach")


def main():
    rows = [dict(zip(FIELDS, r)) for r in ROWS]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "assumptions.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")
    lines = ["| module | file:line | branch | assumes | kind | becomes | note | reach |", "|---" * 8 + "|"]
    for r in rows:
        lines.append("| " + " | ".join(str(r[k]).replace("|", "/") for k in FIELDS) + " |")
    (OUT / "assumptions.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    from collections import Counter
    print(len(rows), "rows; kinds", dict(sorted(Counter(r["kind"] for r in rows).items())),
          "becomes", dict(Counter(r["becomes"] for r in rows)))
    print("modules", dict(Counter(r["module"].split("/")[0].split(" ")[0] for r in rows)))


if __name__ == "__main__":
    main()
