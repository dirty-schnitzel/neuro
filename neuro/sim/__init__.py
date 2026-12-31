"""The simulator (PLAN-simulator.md): one engine for play, experiments and training. Layers, each importing only the ones before it:

    rules     the game's formulas and numbers           luck      every random draw
    sheet     a character's numbers                     settings  everything that defines a run, in one JSON file
    events    what the world tells                      world     the map, us, the mobs, on a clock of its own
    look      what a player sees: the camera, the late picture, our place by the tracker
    players/  who presses the keys: keys.py the user; brain.py the bot, record.py what he did in a run; tape.py a recording's keys again, a few seconds at a time
    measures  the figures of a hunt, one definition for every player
    run       one run, from its settings to its folder
    experiment  many runs, two settings compared: python -m neuro sim run | compare
    hunt      a hunt of the bot read from its own files, a live one and a simulated one by the same lines
    exam      is it true? The engine against recordings and live hunts: python -m neuro sim exam
    env       the training seam: worlds for a program that presses keys and sees what the tracker would (docs/sim_env.md); no reward, no learner
    maps      what can be chosen: every map with a scene, with what the simulator does not do on it, and every character
    draw/     the picture (OpenCV, Qt; no torch); an experiment's table and chart (Pillow)
    app/      the window: python -m neuro sim (its --help says how to play and to watch the bot): session one run, setup the menu's copy of the settings, menu its pages, board how they are drawn,
              lab its experiments and saved settings, prefs the app's own file, window the clock, the keys, the mouse

Nothing here can press a key outside its own world, and none of the layers before draw/ loads Qt, OpenCV or torch (tests/test_sim_world.py, test_sim_look.py, test_sim_brain.py,
test_sim_app.py). With the bot his own Motor is loaded; what it presses with is the world's `key`."""
