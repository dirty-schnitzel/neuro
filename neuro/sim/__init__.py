"""The simulator (PLAN-simulator.md): one engine for play, experiments and training. Layers, each importing only the ones before it:

    rules     the game's formulas and numbers           luck      every random draw
    sheet     a character's numbers                     settings  everything that defines a run, in one JSON file
    events    what the world tells                      world     the map, us, the mobs, on a clock of its own
    look      what a player sees: the camera, the late picture, our place by the tracker
    players/  who presses the keys: keys.py the user; brain.py the bot, record.py what he did in a run
    measures  the figures of a hunt, one definition for every player
    run       one run, from its settings to its folder
    experiment  many runs, two settings compared: python -m neuro sim run | compare
    draw/     the picture (OpenCV, Qt; no torch)        app/      the window: python -m neuro sim (its --help says how to play and to watch the bot)

Nothing here can press a key outside its own world, and none of the layers before draw/ loads Qt, OpenCV or torch (tests/test_sim_world.py, test_sim_look.py, test_sim_brain.py,
test_sim_app.py). With the bot his own Motor is loaded; what it presses with is the world's `key`."""
