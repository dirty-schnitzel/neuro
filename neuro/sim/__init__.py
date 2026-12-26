"""The simulator (PLAN-simulator.md): one engine for play, experiments and training. Layers, each importing only the ones before it:

    rules     the game's formulas and numbers           luck      every random draw
    sheet     a character's numbers                     settings  everything that defines a run, in one JSON file
    events    what the world tells                      world     the map, us, the mobs, on a clock of its own
    players/  who presses the keys: keys.py, the user
    draw/     the picture (OpenCV, Qt; no torch)        app/      the window: python -m neuro sim (its --help says how to play)

Nothing here can press a key outside its own world, and none of the layers before draw/ loads Qt, OpenCV or torch (tests/test_sim_world.py, test_sim_app.py)."""
