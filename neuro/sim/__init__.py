"""The simulator (PLAN-simulator.md): one engine for play, experiments and training. Layers, each importing only the ones before it:

    rules     the game's formulas and numbers           luck      every random draw
    sheet     a character's numbers                     settings  everything that defines a run, in one JSON file
    events    what the world tells                      world     the map, us, the mobs, on a clock of its own

Nothing here can press a key, and none of these layers loads Qt, OpenCV or torch (tests/test_sim_world.py)."""
