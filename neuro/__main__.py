"""python -m neuro run <out_dir> --character NAME [--seconds 60]
   python -m neuro record [OUT]                  (you play, everything is recorded as lossless video; PLAN-data.md)
   python -m neuro play                          (the second PC's game: the dashboard + the bot program; PLAN-card-hunt)
   python -m neuro assets build [--export DIR]   (game data from the client export, see assets/README.md)

Must run elevated (the game is elevated; Windows drops simulated keys from a lower-integrity process).
"""
import argparse
import sys
from pathlib import Path

from .config import Keys, corpus_root


CHARACTER_HELP = ("the character played: its profile profiles/NAME.toml gives the game keys, the skills and the "
                  "name tag perception finds us by (default: the environment variable MAPLE_CHARACTER, else "
                  "JenkinsJob)")
BOT_FPS_HELP = ("how many times a second the bot looks (default 30, config Perception.bot_fps): a divisor of the "
                "game's 60 - 60, 30, 20, 15, 12 or 10; only 30 is gated, the others are experiments. Recordings "
                "stay at 60")
ARDUINO_HELP = ("send every key through an Arduino Leonardo on this serial port (COM7) instead of SendInput: the "
                "board is a real USB keyboard (neuro/leonardo.py; firmware/leonardo_hid on branch second-pc)")
FORWARD_HELP = ("with --arduino: every key you press on your own keyboard is swallowed and typed by the board "
                "instead, so the game gets your play from the same USB device as the bot's (forward.py); the mouse "
                "is left alone")
ARDUINO_TICK_HELP = ("with --arduino: the firmware sends keys on its own clock of this period (7.5 = the user's "
                     "keyboard); default 0 = each key at once")
WALK_ON_HELP = ("the walk to the next place does not begin before the last kill's swing is over "
                "(config Utility.walk_on; PLAN-movement V7)")
BODY_LOGS_HELP = ("the body model beside the tracker only logs - its flags, its forecasts and our place by it while our name "
                  "tag is hidden are written down, not acted on (config Utility.body_acts; PLAN-movement V8: the first live minutes with it)")
REST_FLAGS = (                          # the bot's rests and the hunt's limit (PLAN-utility step 5) -> config.Utility
    ("--no-rest", "rest", {"action": "store_true"}, "no rests; the hunt's limit holds all the same"),
    ("--rest-test", "rest_test", {"action": "store_true"}, "for the live check only: rests of 10-25 s after 40-70 s of play"),
    ("--dark-sight", "dark_sight", {"action": "store_true"}, "a character that has it (Beeperz) rests hidden by Dark Sight on a map with no safe place; off "
     "until it has been seen live"),
    ("--limit", "limit", {"default": None, "metavar": "MINUTES|off"},
     "each hunt's limit, counted from its start; left out: drawn anew for each from 150-180 min; `off` = none, MINUTES = that long (for the "
     "live check)"),
    ("--no-exit-game", "exit_game", {"action": "store_true"}, "the bot never exits the game: at the hunt's limit and at an end that is not yours the alarm, and the "
     "game stays open; left out: it exits by your recorded keys (Esc, Up, Enter, Enter: runtime/exit_game.py)"),
    ("--exit-game", "exit_game", {"action": "store_true"}, "the exit from the game is on: the default, the flag is still taken"),
)
LIKENESS_HELP = ("the likeness dial, 0 (EXP only) .. 1 (plays like the user); default: the "
                 "style file's own")
AREA_HELP = ("the graph nodes to hunt on, comma separated (track/graph.py's ids; serve marks "
             "them with F9 in platform mode); default: the whole map")
VIDEO_HELP = ("every frame into a lossless video in the run folder (frames_0000.mkv ..., ~0.2-0.7 GB a minute) "
              "instead of frame files; with --frames-png the PNG files are written too")


def hunt_flags(p) -> None:
    """What `run` and `serve` can be told about a hunt."""
    p.add_argument("--likeness", type=float, default=None, metavar="L", help=LIKENESS_HELP)
    p.add_argument("--area", default=None, metavar="NODES", help=AREA_HELP)
    p.add_argument("--no-walk-on", action="store_true", help=WALK_ON_HELP)
    p.add_argument("--body-logs", action="store_true", help=BODY_LOGS_HELP)
    for flag, _, kw, text in REST_FLAGS:
        p.add_argument(flag, help=text, **kw)


def take_hunt_flags(ap, a, cfg) -> None:
    """`hunt_flags` into config.Utility. A hunt is refused here with a character the bot cannot play and with a style file that does not read; the flags are refused
    with `--observe`, where nothing hunts."""
    u = cfg.utility
    if getattr(a, "observe", False):
        given = [f for f, v in (("--likeness", a.likeness), ("--area", a.area), ("--no-walk-on", a.no_walk_on), ("--body-logs", a.body_logs)) if v not in (None, False)]
        given += [flag for flag, *_ in REST_FLAGS if getattr(a, flag[2:].replace("-", "_"))]
        if given:
            ap.error(f"{', '.join(given)}: a hunt's - with --observe nothing hunts")
    else:
        from .brain.utility import style as styles
        from .profile import active
        from .runtime.hunt_utility import cannot_play
        if why := cannot_play(active(), cfg):
            ap.error(why)
        try:
            styles.load(u.style)
        except styles.StyleError as e:
            ap.error(str(e))
    if a.likeness is not None and not 0 <= a.likeness <= 1:
        ap.error(f"--likeness {a.likeness:g} is not 0..1")
    u.likeness = a.likeness
    try:
        u.area = tuple(int(x) for x in a.area.split(",") if x.strip()) if a.area else ()
    except ValueError:
        ap.error(f"--area {a.area!r}: graph node ids, comma separated (--area 12,31)")
    u.walk_on, u.body_acts = not a.no_walk_on, not a.body_logs
    u.rest, u.rest_test, u.exit_game, u.limit = not a.no_rest, a.rest_test, not a.no_exit_game, a.limit
    u.dark_sight = a.dark_sight
    if a.no_rest and a.rest_test:
        ap.error("--no-rest and --rest-test together")
    if a.no_exit_game and a.exit_game:
        ap.error("--no-exit-game and --exit-game together")
    if a.limit not in (None, "off"):
        try:
            u.limit = float(a.limit)
        except ValueError:
            u.limit = 0.0
        if not 0 < u.limit < 1000:
            ap.error(f"--limit {a.limit}: minutes or `off`")


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else list(argv)
    if argv[:1] == ["dash"]:                                 # the dashboard: its own arguments (neuro/dash/app.py)
        from .dash.app import main as dash
        return dash(argv[1:])
    if argv[:1] == ["play"]:                                 # the dashboard, and by it the bot program (PLAN-card-hunt C9)
        from .dash.app import play
        return play(argv[1:])
    if argv[:1] == ["sim"]:                                  # the simulator's window (PLAN-simulator): its own arguments
        from .sim.app import main as sim
        return sim(argv[1:])
    ap = argparse.ArgumentParser(prog="neuro")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="hunt live (elevated)")
    r.add_argument("out", type=Path)
    r.add_argument("--seconds", type=float, default=60)
    r.add_argument("--character", default=None, metavar="NAME", help=CHARACTER_HELP)
    r.add_argument("--map", type=int, default=None, help="Classic World map id (42 = Snail Hunting Ground III); "
                   "default: recognised from the minimap at the start")
    r.add_argument("--no-focus", action="store_true", help="don't bring the game to front; wait for you to")
    r.add_argument("--frames-every", type=int, default=3, help="save every Nth frame (1 = all, for tracker tests)")
    r.add_argument("--frames-png", action="store_true", help="save the frames lossless (PNG, ~1.1 MB each) instead "
                   "of JPEG: reference recordings")
    r.add_argument("--video", action="store_true", help=VIDEO_HELP)
    r.add_argument("--bot-fps", type=int, default=None, metavar="N", help=BOT_FPS_HELP)
    r.add_argument("--arduino", default=None, metavar="PORT", help=ARDUINO_HELP)
    r.add_argument("--arduino-tick", type=float, default=0.0, metavar="MS", help=ARDUINO_TICK_HELP)
    hunt_flags(r)
    v = sub.add_parser("serve", help=f"stay loaded; {Keys.start.upper()} starts hunting, {Keys.stop.upper()} stops (elevated, game focused); "
                                     f"between hunts {Keys.mode.upper()} = mode (auto / platform), {Keys.mark.upper()} = mark the platform you stand on; "
                                     f"at any moment {Keys.rec_start.upper()} = record every frame + the keys, "
                                     f"{Keys.rec_stop.upper()} = end it and file it into the corpus")
    v.add_argument("out", type=Path, nargs="?", default=Path("runs/manual"), help="one folder per hunt in here")
    v.add_argument("--character", default=None, metavar="NAME", help=CHARACTER_HELP)
    v.add_argument("--map", type=int, default=None, help="fix the map; default: recognised from the minimap on every start")
    v.add_argument("--start-key", default=Keys.start)
    v.add_argument("--stop-key", default=Keys.stop)
    v.add_argument("--frames", action="store_true", help="also save every 3rd frame (~50 MB per 10 min)")
    v.add_argument("--frames-every", type=int, default=None, help="save every Nth frame (implies --frames; 1 = all)")
    v.add_argument("--frames-png", action="store_true", help="save the frames lossless (PNG, ~1.1 MB each, ~3.3 GB "
                   "per 5 min; implies --frames) instead of JPEG: reference recordings")
    v.add_argument("--video", action="store_true", help=VIDEO_HELP)
    v.add_argument("--bot-fps", type=int, default=None, metavar="N", help=BOT_FPS_HELP)
    v.add_argument("--arduino", default=None, metavar="PORT", help=ARDUINO_HELP)
    v.add_argument("--arduino-tick", type=float, default=0.0, metavar="MS", help=ARDUINO_TICK_HELP)
    hunt_flags(v)
    v.add_argument("--forward-keys", action="store_true", help=FORWARD_HELP)
    v.add_argument("--observe", action="store_true", help="record only: you play, the bot presses no keys")
    v.add_argument("--no-dash", action="store_true", help="no channel for the dashboard (neuro/dash/): for measuring "
                   "what it costs")
    v.add_argument("--card", action="store_true", help="the second PC's game through the capture card (neuro/card/live.py), a "
                   "look's record of each map by itself. With --arduino PORT: F7 / Hunt hunts through the board; this program "
                   "holds it and forwards your keys (Print Screen = keyboard to this PC / the game; neuro/card/hands.py, "
                   "PLAN-card-hunt) - with --observe too it looks and forwards, and never hunts. With --observe alone: nothing "
                   "is pressed, your keys through `neuro forward` in another console. Default OUT: runs/card")
    v.add_argument("--card-name", default="USB3 Video", help="--card: the card's DirectShow name")
    v.add_argument("--seconds", type=float, default=0.0, help="--card: end by itself after this long of looking")
    v.add_argument("--no-view", action="store_true", help="--card: no window (Ctrl+C ends it)")
    v.add_argument("--borderless", action="store_true", help="--card: the window without a title bar")
    v.add_argument("--x", type=int, default=None, help="--card: the window's left edge on the desktop")
    v.add_argument("--y", type=int, default=None, help="--card: the window's top edge on the desktop")
    c = sub.add_parser("record", help=f"you play, everything the game shows is recorded as lossless video + your keys "
                                      f"(no perception, nothing pressed); {Keys.start.upper()} starts a recording, "
                                      f"{Keys.stop.upper()} ends it (game focused, native 1366x768 window)")
    c.add_argument("out", type=Path, nargs="?", default=None,
                   help="one folder per recording in here (default: the corpus' incoming folder)")
    c.add_argument("--corpus", type=Path, default=None, metavar="DIR",
                   help=f"where the recordings go: the corpus folder, recordings land in DIR\\incoming (default: "
                        f"{corpus_root()} = CORPUS in neuro/config.py, or the environment variable MAPLE_CORPUS)")
    c.add_argument("--character", default=None, metavar="NAME", help=CHARACTER_HELP + " - kept with the recording")
    c.add_argument("--start-key", default=Keys.start)
    c.add_argument("--stop-key", default=Keys.stop)
    c.add_argument("--note-key", default=Keys.note, help="the marker key: a key the game does not use, pressed when "
                   "something makes you change what you do (its presses are listed per map by the corpus)")
    c.add_argument("--label", action="append", default=[], metavar="NAME", help="a label for what you set out to "
                   "do (exploration, expiry, pickups; give it again for a second label): kept with each recording "
                   "and written into its captures' names, beside the label the tool works out (farming, traveling)")
    c.add_argument("--no-file", action="store_true", help="do not file a recording into the corpus when it stops "
                   "(default: the stop key starts tools/data/corpus.py add on it, in the background)")
    c.add_argument("--card", action="store_true", help="the second PC's game through the capture card instead "
                   "(neuro/card/record.py, PLAN-card-perception step 1): records at once, every card frame lossless "
                   "+ where the game window is + the keys played through `neuro forward`, with a window to play by; "
                   "closing the window ends it. Default OUT: the corpus' card folder")
    c.add_argument("--card-name", default="USB3 Video", help="--card: the card's DirectShow name")
    c.add_argument("--seconds", type=float, default=0.0, help="--card: end by itself after this long")
    c.add_argument("--no-view", action="store_true", help="--card: no window (Ctrl+C ends it)")
    c.add_argument("--borderless", action="store_true", help="--card: the window without a title bar")
    c.add_argument("--x", type=int, default=None, help="--card: the window's left edge on the desktop")
    c.add_argument("--y", type=int, default=None, help="--card: the window's top edge on the desktop")
    c.add_argument("--looks", type=float, default=0.0, metavar="HZ", help="--card: look at the newest frame HZ times "
                   "a second and keep each look's age (looks.npy; the gate's 30)")
    c.add_argument("--log", type=Path, default=None, metavar="FILE.npz", help="--card: each frame's arrival and "
                   "the window's present times (tools/hw/delay.py)")
    c.add_argument("--no-dash", action="store_true", help="--card: no channel for the dashboard (neuro/card/share.py)")
    c.add_argument("--source", default=None, help=argparse.SUPPRESS)       # fake:NAME = tools/hw/delay.py fake
    mc = sub.add_parser("motor-check", help="PLAN-motor M3: the Motor's gestures live - a scripted list (walks, "
                        "turns, jumps, a run of jump-shots, ground shots, a held shot, backward jump-shots) on a quiet "
                        "stretch of a long floor, about a minute and a half, recorded for tools/brain/m3_grade.py "
                        "(elevated; the user watching)")
    mc.add_argument("out", type=Path, help="the run's folder is made in here (<date_time>)")
    mc.add_argument("--character", default=None, metavar="NAME", help=CHARACTER_HELP)
    mc.add_argument("--map", type=int, default=None, help="fix the map; default: recognised from the minimap")
    mc.add_argument("--style", default=None, metavar="NAME", help="the style file styles/NAME.json the gestures are "
                    "drawn from (default: config Motor.style, else MotorCheck.style)")
    mc.add_argument("--seconds", type=float, default=None, help="the run's cap (default: config MotorCheck.seconds)")
    mc.add_argument("--no-focus", action="store_true")
    mc.add_argument("--frames-every", type=int, default=3, help="save every Nth frame of the bot's (1 = all)")
    mc.add_argument("--video", action="store_true", help=VIDEO_HELP)
    mc.add_argument("--bot-fps", type=int, default=None, metavar="N", help=BOT_FPS_HELP)
    mc.add_argument("--arduino", default=None, metavar="PORT", help=ARDUINO_HELP + "; without it SendInput: no "
                    "gate of M3 is measured so")
    mc.add_argument("--arduino-tick", type=float, default=0.0, metavar="MS", help=ARDUINO_TICK_HELP)
    from .runtime.motor_check import PARTS
    mc.add_argument("--only", nargs="+", default=None, choices=PARTS + ("late",), metavar="PART",
                    help="play only these parts of the list (with the settling, the placing and the end they need): "
                    + ", ".join(PARTS) + "; with --card also `late` (it comes first in every --card run)")
    mc.add_argument("--late-jumps", type=int, default=None, metavar="N", help="--card: the part `late`'s jumps (default "
                    "config MotorCheck.late_jumps, 12; the user, 2026-12-20: 2 for M4b's cable and HDMI runs)")
    mc.add_argument("--card", action="store_true", help="PLAN-motor M4b: the game on the SECOND PC - the keys through "
                    "the board (--arduino PORT: its USB plug in that PC), the picture through the capture card; no window "
                    "of this PC is used; F8 here stops it; `neuro forward` must be closed (it holds the port)")
    fw = sub.add_parser("forward", help="your keyboard types on ANOTHER PC, the one the Arduino's USB plug is in "
                        "(no game window, no bot; forward.py run_remote): Print Screen = off / on, Ctrl+C = quit while off; "
                        "the mouse is not forwarded. On one PC use serve --arduino PORT --forward-keys")
    fw.add_argument("--arduino", required=True, metavar="PORT", help="the USB-to-TTL adapter's serial port on THIS "
                    "PC (COM8)")
    fw.add_argument("--arduino-tick", type=float, default=0.0, metavar="MS", help=ARDUINO_TICK_HELP)
    from .forward import SWITCH_KEYS
    fw.add_argument("--switch-key", default="printscreen", choices=list(SWITCH_KEYS), help="the key that switches the forwarding off / on; it "
                    "reaches neither PC (default printscreen: the Keychron has no Pause)")
    sub.add_parser("play", help="one command for the second PC's game (PLAN-card-hunt C9): the dashboard, and by it the bot "
                   "program with the card and the board (its own --help); elevated", add_help=False)
    sub.add_parser("dash", help="the dashboard (PLAN-dashboard.md): `neuro dash --mode card|local|window "
                   "[--character NAME]` (its own --help); elevated, beside serve or record", add_help=False)
    sub.add_parser("sim", help="play the simulator: a character on a map in a window of its own, no game and no key sent "
                   "(PLAN-simulator.md; its own --help says how)", add_help=False)
    w = sub.add_parser("watch", help="no hunt: siren if the Lie Detector shows up (keep running between runs)")
    w.add_argument("out", type=Path, nargs="?", default=Path("runs/watch"))
    w.add_argument("--seconds", type=float, default=4 * 3600)
    w.add_argument("--every", type=float, default=1.0, help="seconds between looks (the Lie Detector gives 10+ s)")
    w.add_argument("--gpu", action="store_true", help="match on the GPU (CUDA) instead of the CPU")
    s = sub.add_parser("assets", help="rebuild assets/mcw from the client export (tools/cwdata/export.ps1; "
                       "see assets/README.md)")
    s.add_argument("action", choices=["build", "scene", "look"], help="build: assets/mcw (maps, mobs; in git). scene: the "
                   "scene model's pictures per map -> assets/scene (large, not in git; PLAN-perception.md step 1). look: "
                   "the simulator's pictures -> assets/look (not in git; after tools/cwdata/export_look.ps1)")
    s.add_argument("maps", type=int, nargs="*", help="scene, look: these map ids (default: every map with mob spawns; "
                   "look: the first ones `neuro sim` offers)")
    s.add_argument("--all", action="store_true", help="look: every map with a scene (about 3.5 minutes, 470 MB)")
    s.add_argument("--parts", action="store_true", help="look: no map, only what the characters are put together from")
    s.add_argument("--export", type=Path, default=None, help="the export folder (default: export.ps1's)")
    a = ap.parse_args(argv)
    if a.cmd == "forward":
        from .forward import run_remote
        return run_remote(a.arduino, a.arduino_tick, switch=a.switch_key)
    if a.cmd == "serve" and a.card and (a.forward_keys or not (a.observe or a.arduino)):
        ap.error("--card: add --observe (your keys through `neuro forward` in another console) or --arduino PORT (this "
                 "program holds the board and forwards your keys itself, PLAN-card-hunt); --forward-keys is the one-PC "
                 "path, not the card's")
    if a.cmd in ("run", "serve", "watch", "record", "motor-check"):   # before any Config(): its game keys come from
        from .profile import ProfileError, load, set_active   # this profile (--character, MAPLE_CHARACTER, else
        try:                                                  # JenkinsJob): one that does not read is named here
            set_active(a.character) if getattr(a, "character", None) else load()
        except ProfileError as e:
            ap.error(str(e))
    if a.cmd in ("run", "serve", "watch", "record", "motor-check") and not (a.cmd == "record" and a.card):   # beside the game: a background process, else on the slow cores
        from .procperf import prefer_performance
        print(prefer_performance())
    if a.cmd in ("run", "serve", "motor-check") and a.arduino and not (a.cmd == "serve" and a.card):
        # every key through the Leonardo, not SendInput (`serve --card` opens the board itself: card/hands.py)
        import atexit
        from . import keyboard
        from .leonardo import Leonardo
        try:
            leo = Leonardo(a.arduino, tick_ms=a.arduino_tick)
        except Exception as e:
            if "PermissionError" in repr(e) or "Access is denied" in str(e):    # (pyserial's word for a held port)
                ap.error(f"--arduino {a.arduino}: the port is BUSY - another program holds it (`neuro forward`?): "
                         f"close it first; nothing was pressed ({e})")
            ap.error(f"--arduino {a.arduino}: {e}")
        keyboard.use_sender(leo)
        atexit.register(lambda: (leo.close(), print(leo.stats())))
        print(f"keys: Arduino Leonardo on {a.arduino}, " + (f"on its own {a.arduino_tick:g} ms tick"
                                                           if a.arduino_tick else "each sent at once"))
        if getattr(a, "forward_keys", False):                # the user's own keys through the board too
            from .forward import Forwarder, KeyHook
            hook = KeyHook(Forwarder(leo)).start()
            if hook.error:
                ap.error(f"--forward-keys: {hook.error}")
            keyboard.use_forwarder(hook)
            atexit.register(lambda: (hook.stop(), print(hook.fwd.stats() + f"; hook lag max {hook.lag_max} ms"
                                                        + (f"; error {hook.error}" if hook.error else ""))))
            print("keys: your own keyboard is forwarded through the board (the mouse is not)")
    elif getattr(a, "forward_keys", False):
        ap.error("--forward-keys needs --arduino PORT")
    if a.cmd == "watch":
        from .runtime.runner import watch
        return watch(a.out, a.seconds, a.every, a.gpu)
    if a.cmd == "record" and a.card:                 # the second PC's game through the card (high priority, as P4)
        from .card.record import main as record_card
        from .config import Config
        return record_card(a, Config())
    if a.cmd == "record":
        from .config import Config
        from .runtime.record import record
        from .runtime.runner import VK
        for k in (a.start_key, a.stop_key):
            if k not in VK:
                ap.error(f"hotkeys must be F1-F12, got {k!r}")
        cfg = Config()
        cfg.keys.start, cfg.keys.stop, cfg.keys.note = a.start_key, a.stop_key, a.note_key
        from .dash.link import open_link                      # the dashboard's channel (PLAN-dashboard.md D1)
        return record(a.out or (a.corpus or corpus_root()) / "incoming", cfg, labels=a.label, file=not a.no_file,
                      link=open_link("record"))
    if a.cmd == "motor-check" and a.card and not a.arduino:
        ap.error("--card sends its keys through the board on the second PC: add --arduino PORT (SendInput would type "
                 "on this PC)")
    if a.cmd == "motor-check":
        from .config import Config
        from .keyboard import validate
        from .runtime.motor_check import motor_check
        from .runtime.pace import every
        cfg = Config()
        if miss := cfg.keys.unbound(("attack", "jump")):
            ap.error(miss)
        for k in (cfg.keys.attack, cfg.keys.jump):
            validate(k)
        cfg.perception.map_id = a.map
        if a.bot_fps is not None:
            cfg.perception.bot_fps = a.bot_fps
        try:
            every(cfg.perception.bot_fps)
        except ValueError as e:
            ap.error(f"--bot-fps: {e}")
        if a.style:
            cfg.motor.style = a.style
        if a.seconds is not None:
            cfg.check.seconds = a.seconds
        if a.only:
            from .runtime.motor_check import phases_of
            try:
                phases_of(tuple(a.only), a.card)
            except ValueError as e:
                ap.error(f"--only: {e}")
            cfg.check.only = tuple(a.only)
        if a.late_jumps is not None:
            cfg.check.late_jumps = max(1, a.late_jumps)
        if a.card:
            from .runtime.motor_card import card_check
            return card_check(a.out, cfg, frames_every=a.frames_every, video=a.video)
        return motor_check(a.out, cfg, focus=not a.no_focus, frames_every=a.frames_every, video=a.video)
    if a.cmd == "assets":
        from .gamedata import EXPORT, ROOT, build
        if a.action == "scene":
            from .scene import build_scenes
            n = build_scenes(a.export or EXPORT, ROOT, a.maps or None)
            print(f"{n} scenes built")
            return 0
        if a.action == "look":
            from .sim.draw.build import build_look
            from .sim.maps import maps as every
            print(f"{build_look(a.export or EXPORT, [] if a.parts else every() if a.all else a.maps or None)} maps drawn")
            return 0
        build(a.export or EXPORT)
        return 0
    if a.cmd == "serve" and a.card:                  # the second PC's game through the card, perceived (nothing pressed)
        from .card.live import main as serve_card
        from .config import Config
        from .runtime.pace import every
        cfg = Config()
        cfg.perception.bot_fps = a.bot_fps or cfg.perception.bot_fps
        try:
            every(cfg.perception.bot_fps)
        except ValueError as e:
            ap.error(f"--bot-fps: {e}")
        a.out = Path("runs/card") if a.out == Path("runs/manual") else a.out
        take_hunt_flags(ap, a, cfg)
        return serve_card(a, cfg)
    if a.cmd in ("run", "serve"):
        from .config import Config
        from .keyboard import validate
        from .runtime.runner import VK, run, serve
        cfg = Config()
        if not getattr(a, "observe", False):
            if miss := cfg.keys.unbound(("attack", "jump", "hp_potion", "mp_potion")):   # the hunt's
                ap.error(miss)
            for k in (cfg.keys.attack, cfg.keys.jump):
                validate(k)
        take_hunt_flags(ap, a, cfg)
        cfg.perception.map_id = a.map
        if a.bot_fps is not None:
            cfg.perception.bot_fps = a.bot_fps
        from .runtime.pace import every
        try:
            every(cfg.perception.bot_fps)
        except ValueError as e:
            ap.error(f"--bot-fps: {e}")
        if a.cmd == "run":
            return run(a.out, a.seconds, cfg, focus=not a.no_focus, frames_every=a.frames_every,
                       frames_png=a.frames_png, video=a.video)
        for k in (a.start_key, a.stop_key):
            if k not in VK:
                ap.error(f"hotkeys must be F1-F12, got {k!r}")
        cfg.keys.start, cfg.keys.stop = a.start_key, a.stop_key
        if {a.start_key, a.stop_key} & {cfg.keys.rec_start, cfg.keys.rec_stop}:
            ap.error(f"{cfg.keys.rec_start.upper()} / {cfg.keys.rec_stop.upper()} start and end serve's recording: "
                     "pick other hotkeys")
        if a.video and (a.frames or a.frames_every is not None) and not a.frames_png:
            ap.error("--video already holds every frame, lossless: JPEG frame files beside it are not written "
                     "(--frames-png adds PNG files of every Nth frame)")
        every = a.frames_every if a.frames_every is not None else (3 if a.frames or a.frames_png else 0)
        from .dash.link import open_link                      # the dashboard's channel (PLAN-dashboard.md D1)
        return serve(a.out, cfg, frames=every, observe=a.observe, frames_png=a.frames_png, video=a.video,
                     link=None if a.no_dash else open_link("serve"))
    return 2


if __name__ == "__main__":
    sys.exit(main())
