"""u: the table of every user of the old simulators -> F:/dev/maple-corpus/work/simulator-plan/u/users.json (one object a file).

Joins u_scan.py's import scan of movement-build (scan_movement.json) with judgements written here by hand (plan, step, gate, suggestion), read from
the plans and the code. Also counts how many "move" files read each name of the surface (u_attrs.py's attrs.json + the hand additions below).

    python tools/sim/u_table.py
"""
import json
import subprocess
from collections import Counter
from pathlib import Path

D = Path(r"F:\dev\maple-corpus\work\simulator-plan\u")
MB = r"C:\Users\Yoav\dev\neuro\.claude\worktrees\movement-build"
scan = {r["file"]: r for r in json.loads((D / "scan_movement.json").read_text(encoding="utf-8"))}
attrs = json.loads((D / "attrs.json").read_text(encoding="utf-8"))
tracked = set(subprocess.run(["git", "-C", MB, "ls-files"], capture_output=True, text=True).stdout.split("\n"))

MOVE, DEL, UNSURE, SAME = "move", "delete with the old code", "unsure", "no change (does not load a simulator)"
T = {}


def add(files, uses, plan, state, gate, sug, why=""):
    for f in files.split():
        T[f] = dict(uses=uses, plan=plan, closed=state, open_gate=gate, suggestion=sug, why=why)


B = "tools/brain/"
# the simulators themselves
add("tests/arena.py", "defines Arena, Us, final_profile, constants", "PLAN-utility B13 / step 2; PLAN-movement MV-2", "step closed", "MV-4 (through arena_floors), references of utility 'Decisions in force'", DEL, "replaced by the engine")
add("tests/arena_floors.py", "arena: Arena, ASSETS, DT, POTION", "PLAN-movement MV-1, MV-2", "closed", "MV-3, MV-4; utility 5 (live part)", DEL, "replaced by the engine")
add("tests/mover_world.py", "defines World, Vary (its own small world, no arena)", "PLAN-movement MV-3", "open", "MV-3", MOVE, "the engine must offer a mobs-free, brain-free mode with scripted faults")
add("neuro/nav/sim.py", "defines Sim, SimDriver, Body, FALL_SPEED, WALK_FORCE", "PLAN-motor M1 / v2 era", "closed", "none", DEL, "after facts.py's constants and the key stub are moved")
# tests
add("tests/test_arena_floors.py", "arena_floors: Floors, two_marks, module constants (HIT_SHARE ...)", "MV-1, MV-2", "closed", "MV-4 (regression)", MOVE, "pins the engine's rules; heavy on private methods")
add("tests/test_sim_exam.py", "arena_floors.Floors; sim_exam, sim_forecast, sim_clocks, mob_census", "MV-2", "closed", "MV-3 (exam of the forecast)", MOVE)
add("tests/test_utility_combat.py", "arena: Arena, final_profile, ASSETS, HIT_SHARE; private _world/_key/_land/_mobs_step", "utility step 2, 2b; damage D-1..D-6", "closed", "none named (regression)", MOVE)
add("tests/test_utility_buff.py", "arena.Arena", "utility step 3a", "closed", "none", MOVE)
add("tests/test_utility_where.py", "arena.final_profile only", "MV-1", "closed", "MV-3, MV-4 tests", MOVE, "a one-line import change")
add("tests/test_links.py", "arena.final_profile only (inside characters())", "MV-2", "closed", "none", MOVE, "a one-line import change")
add("tests/test_utility_mover.py", "mover_world.World", "MV-3", "open", "MV-3", MOVE)
add("tests/test_mover_tools.py", "mover_world: World, Vary; sim_links, sim_movers, takeoff_spread (movement-build only)", "MV-3", "open", "MV-3", MOVE)
add("tests/test_utility_rest.py", "mover_world.World", "utility step 5", "open (live part)", "utility 5; MV-3 (its climb check)", MOVE)
add("tests/test_travel.py", "nav.sim: Sim, SimDriver", "PLAN-motor M1 era", "closed", "none", MOVE, "brain/travel.py survives step 7 as written (goto uses it); goes only if goto goes")
add("tests/test_brain_v2.py", "nav.sim: Sim, SimDriver (subclass Drv); exports _hunt, Drv to v3 tests and tools/v3/gate.py", "brain v2", "closed", "utility step 7 deletes brain v2", DEL, "step 7 (open); before deleting, move its tests of brain/reach.py (swing, weapon, reach), which track/facts.py and events.py still use")
add("tests/test_v3_area.py", "nav.sim: Sim, Body; test_brain_v2 helpers", "brain v3", "closed", "utility step 7 deletes brain v3", DEL, "step 7")
add("tests/test_v3_planner.py", "test_brain_v2 helpers (Drv -> SimDriver); no Sim", "brain v3", "closed", "utility step 7", DEL, "step 7")
# tools: forecast and gates
add(B + "sim_forecast.py", "arena.final_profile; arena_floors: Floors, two_marks", "MV-2 (amendment sections 8, 9)", "tool closed, gate use open", "MV-3 (forecast of live runs), MV-4 (standing share on Ant Tunnel IV marks)", MOVE)
add(B + "sim_exam.py", "no import: reads a finished run (film, exp_steps, sent, graph.map_id, reg['us.throw_px'], lines)", "MV-2", "tool closed, use open", "MV-3; requirement 10's result definitions", MOVE)
add(B + "sim_clocks.py", "no import: runs kept by sim_forecast --keep, read through sim_exam", "MV-2", "closed", "MV-3 (before a forecast is compared)", MOVE)
add(B + "sim_movers.py", "arena_floors: subclass of Floors (__init__, _move), Floors of --root CHECKOUT; two_marks", "MV-3", "open", "MV-3 'new against old on Line 1'", MOVE, "old side imports the old checkout's own tests/arena_floors.py")
add("tools/nav/sim_links.py", "mover_world: World, Vary; arena.final_profile", "MV-3", "open", "MV-3 'every kind of link'", MOVE)
add("tools/nav/takeoff_spread.py", "through replay_links (NEAR); reads sim_movers hunts", "MV-3", "open", "MV-3 take-off spread 0.8", MOVE, "movement-build only")
add("tools/nav/replay_links.py", "nav.sim.SimDriver (bot-speed part, brain v2 rig); test_links.characters -> arena.final_profile", "MV-2", "closed", "takeoff_spread (MV-3) imports it", MOVE, "drop the brain v2 speed part at step 7")
add(B + "arena_gate.py", "arena: Arena, final_profile; report() rows", "utility step 2; damage", "closed", "Combat's one-floor references (utility 'Decisions in force'), recorded again once", MOVE, "WHO is imported by b2_* and rest_same")
add(B + "rest_same.py", "arena_floors.Floors; arena_gate", "utility step 5", "offline closed", "none; proof that a change leaves the references unchanged", UNSURE, "a useful old/new same-keys comparer (hash of sent keys), but its cells are step 5's")
add(B + "rest_sim.py", "arena_floors: subclass of Floors (_mobs_step, tick; another hunter), two_marks", "utility step 5", "open (live part)", "utility 5: offline rows met; re-run only if step 5 changes", UNSURE, "delete once step 5 closes; cited by PLAN-utility, git keeps it")
add(B + "rest_after.py", "arena_floors.Floors", "utility step 5", "one-off", "none", DEL, "cited by PLAN-utility 'Step 5, the build'; git keeps it")
add(B + "replay_buff.py", "arena.Arena (`arena` subcommand only)", "utility step 3a", "closed", "none", UNSURE, "fit / grade need no simulator: drop or port the `arena` subcommand")
add(B + "where_arena.py", "arena.final_profile; arena_floors: Floors, two_marks; exports calm()", "MV-1", "closed; the plan says 'no longer run'", "none", DEL, "first move calm() out: replay_where.py imports it")
add(B + "replay_where.py", "where_arena.calm (which imports the simulators at top)", "MV-1", "closed", "none", MOVE, "not a simulator user after calm() moves")
# closed one-off measurements of utility / damage
add(B + "arena_air.py " + B + "arena_fall.py " + B + "arena_forecast.py", "arena: Arena, final_profile; patches nav.sim globals (dead since MV-2)", "utility 2b-0 / 2b-1b", "closed", "none", DEL, "cited in PLAN-utility; git keeps them")
add(B + "b2_gapfall_case.py " + B + "b2_gapfall_dead.py", "arena: Arena, final_profile, DEAD_PX; patches nav.sim globals (dead)", "utility 2b-2 offline pass", "closed", "none", DEL)
add(B + "b2_lip_case.py " + B + "b2_walksaway_arena.py", "arena (module / Arena); arena_gate.WHO", "utility 2b-2 offline", "closed", "none", DEL)
add(B + "b2_early_case.py " + B + "b2_lip_early.py " + B + "b2_approach_seeds.py", "arena_gate (WHO / module) -> arena", "utility 2b-2 offline", "closed", "none", DEL)
add(B + "b2_approach_arena.py", "no import: reads two arena.json of arena_gate", "utility 2b-2 offline", "closed", "none", DEL)
add(B + "b2_approach_replay.py " + B + "b2_dying_replay.py " + B + "b2_walksaway_replay.py", "through damage_d6_replay (ASSETS only)", "utility 2b-2 offline", "closed", "none", DEL, "replay tools, not simulator runs; they go only with damage_d6_replay")
add(B + "back_arena_ab.py", "arena as module: Arena, patches arena.Config; report()['approach']", "utility 2a", "closed", "none", DEL, "cited in PLAN-utility")
add(B + "damage_proto.py " + B + "damage_fit.py " + B + "damage_onto.py " + B + "damage_step.py " + B + "damage_hands.py " + B + "damage_fitted.py", "arena through arena_gate / damage_proto (subclass of Arena in damage_proto)", "PLAN-damage D-1..D-3", "closed (plan DONE)", "none", DEL, "cited in PLAN-damage and docs/plans/damage; git keeps them")
add(B + "damage_bot_replay.py", "arena.ASSETS; damage_proto", "PLAN-damage", "closed", "none", DEL, "cited; git keeps it")
add(B + "damage_d5_cross.py", "arena.Arena for the registry and combat only", "PLAN-damage D-5", "closed", "none", DEL, "cited in step-D-5.md")
add(B + "damage_d6_arc.py " + B + "damage_d6_replay.py", "arena.ASSETS / through damage_d5_cross", "PLAN-damage D-6", "closed", "none", DEL, "cited in step-D-6.md")
add("tools/dash/same_decisions.py", "no import: reads arena_gate's arena.json", "PLAN-dashboard step 1 (G1.2)", "closed", "none", UNSURE, "keep if arena_gate keeps writing arena.json; otherwise delete")
add(B + "m2_board.py", "motor_bench only", "PLAN-motor M2", "closed", "none", SAME, "follows motor_bench")
mv = [f for f in scan if f.startswith(B + "mv_") ]
add(" ".join(mv), "only arena.final_profile, lazily, inside mv_c_sim.char_facts('final'); mv_c_sim has its own World (not ours)", "PLAN-movement measurements (evidence C, D, D2, R)", "closed", "none", DEL, "closed measurements; git keeps them. Or keep and point the one import at the new home of final_profile")
# speed and hardware tools
add("tools/perf/bench.py", "nav.sim.SimDriver inside bench() (drives brain v2)", "bench / utility step 7", "open (step 7 re-bases it)", "utility step 7 'bench not slower'", MOVE, "rewritten on the utility brain at step 7; needs a key stub, not a world")
add("tools/hw/motor_bench.py", "nav.sim.SimDriver as the load's key stub (brain v2 rig from bench)", "PLAN-motor M1-M5", "closed", "none", MOVE)
add("tools/perc/card/cardspeed.py tools/perc/ld/ld_speed.py", "nav.sim.SimDriver (brain v2 rig from bench)", "card perception / perception step 2", "closed", "none", UNSURE, "they time brain v2, which step 7 deletes: port or delete then")
add("tools/nav/sim_tour.py", "nav.sim: Sim, SimDriver (and brain/travel.py)", "movement, pre-PLAN-movement (M1)", "closed", "none", UNSURE, "only worth keeping while goto/travel live; nav/sim physics differs from the game (docs/game_rules.md)")
add("tools/v3/gate.py", "test_brain_v2._hunt (nav.sim)", "brain v3", "closed", "utility step 7", DEL, "step 7")
add("neuro/track/facts.py", "nav.sim.FALL_SPEED, nav.sim.WALK_FORCE (two constants, lines 205, 207)", "PLAN-tracker step 6", "closed", "none", MOVE, "live code: move the two constants before nav/sim.py is deleted")
# importlib loaders: they load a user of nav.sim
add("tests/test_perf.py tests/test_fit_path.py tests/test_card_perceiver.py", "load tools/perf/bench.py (test_perf also runs it: bench() -> SimDriver)", "bench", "closed", "utility step 7", MOVE, "follow bench.py")
add("tools/perc/replay/run.py tools/perc/replay/camera_back.py", "load bench.py for build() only (no SimDriver)", "perception gate", "closed", "utility step 7", SAME, "follow bench.build")
add("tests/test_motor_bench.py tests/test_v3_gate.py", "load motor_bench.py / v3/gate.py by path; no simulator run", "motor / v3", "closed", "test_v3_gate: utility step 7", SAME, "test_v3_gate is deleted with gate.py")

rows = []
for f in sorted(set(scan) | set(T)):
    s = scan.get(f, {})
    t = T.get(f)
    if t is None:
        t = dict(uses="imports helpers of " + ", ".join(sorted(s.get("via", {}))) + " (no arena import runs from those helpers)",
                 plan=", ".join(s.get("plan_refs", [])) or "none", closed="-", open_gate="-", suggestion=SAME, why="")
    date = s.get("date") or subprocess.run(["git", "-C", MB, "log", "-1", "--format=%ad", "--date=short", "--", f], capture_output=True, text=True).stdout.strip()
    rows.append({"file": f, "for": s.get("doc", ""), **t, "imports": s.get("direct", {}), "through": s.get("via", {}), "last_change": date,
                 "pytest": f.startswith("tests/test_"), "tracked_in_git": f in tracked, "reads": attrs.get(f, {})})
(D / "users.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
print(len(rows), Counter(r["suggestion"] for r in rows), "untracked:", [r["file"] for r in rows if not r["tracked_in_git"]])
for k in (MOVE, DEL, UNSURE, SAME):
    print(k, ":", " ".join(r["file"] for r in rows if r["suggestion"] == k))

# the surface: per name, how many MOVE files (tests and tools, not the simulators) read it
moved = {r["file"] for r in rows if r["suggestion"] in (MOVE, UNSURE)}
extra = {B + "sim_exam.py": ["film", "exp_steps", "sent", "graph.map_id", "reg", "lines"], B + "rest_sim.py": ["_mobs_step", "tick", "run", "sent", "casts", "rests", "brain.rest", "brain.rested", "floors", "let_go", "mobs", "rng", "_later", "deaths_since", "picture", "seconds", "kills", "hits_taken", "stop", "fell", "died", "events_log", "lines", "graph", "sim.b", "wt"],
         B + "sim_movers.py": ["_move", "body", "film", "run", "floors", "brain.combat", "let_go", "seconds"], B + "arena_gate.py": ["run", "report", "reg"],
         B + "where_arena.py": []}
use = Counter()
for f in moved:
    names = set(extra.get(f, []))
    for v in attrs.get(f, {}).values():
        names |= {(v["class"], a) for a in ()} and set() or {a for a in v["attrs"]}
    cut = {".".join(n.split(".")[:2]) if n.split(".")[0] in ("sim", "brain", "body", "graph", "nav", "reg", "ways", "motor", "m", "model") else n.split(".")[0] for n in names}
    use.update(cut)
(D / "surface.json").write_text(json.dumps(use.most_common(), indent=1), encoding="utf-8")
print(use.most_common())

# ---- the surface again, by which simulator a kept file drives (the list above mixes three different objects)
FAM = {"whole-map (Floors / Arena)": "tests/test_arena_floors.py tests/test_sim_exam.py tests/test_utility_combat.py tests/test_utility_buff.py " + " ".join(
           B + n + ".py" for n in "sim_forecast sim_exam sim_movers arena_gate rest_sim rest_same replay_buff".split()),
       "mover world": "tests/test_utility_mover.py tests/test_mover_tools.py tests/test_utility_rest.py tools/nav/sim_links.py",
       "nav.sim": "tests/test_travel.py tools/nav/sim_tour.py tools/perf/bench.py tools/hw/motor_bench.py tools/nav/replay_links.py "
                  "tools/perc/card/cardspeed.py tools/perc/ld/ld_speed.py"}
extra[B + "sim_forecast.py"] = ["run", "floors", "let_go", "film", "cap", "seconds"]
extra[B + "rest_same.py"] = ["run", "sent", "kills", "touches"]
extra[B + "replay_buff.py"] = ["run", "report", "stop", "motor.held", "seconds"]
HAND = {B + "sim_forecast.py", B + "rest_same.py", B + "rest_sim.py", B + "sim_exam.py", B + "sim_movers.py", B + "arena_gate.py", B + "replay_buff.py"}
surface = {}
for fam, files in FAM.items():
    use = {}
    for f in files.split():
        names = set(extra.get(f, []))
        if f not in HAND:
            for var, v in attrs.get(f, {}).items():
                if not (f == "tests/test_utility_rest.py" and var == "r"):          # (`r` there is the test's own rig)
                    names |= set(v["attrs"])
        if f == "tools/hw/motor_bench.py" or f == "tools/nav/replay_links.py":
            names |= {"keys", "want"}
        for n in names:
            p = n.split(".")
            k = ".".join(p[:2]) if p[0] in ("sim", "brain", "body", "graph", "nav", "reg", "ways", "motor", "m", "model", "b") and len(p) > 1 else p[0]
            if f not in use.setdefault(k, []):
                use[k].append(f)
    surface[fam] = {"files": len(files.split()), "names": {k: [len(v), v] for k, v in sorted(use.items(), key=lambda kv: (-len(kv[1]), kv[0]))}}
    print(fam, len(files.split()), " ".join(f"{k}:{len(v)}" for k, v in sorted(use.items(), key=lambda kv: (-len(kv[1]), kv[0]))))
(D / "surface.json").write_text(json.dumps(surface, indent=1), encoding="utf-8")
