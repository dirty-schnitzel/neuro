"""THE PICTURE of a simulated world (PLAN-simulator step 2): the game's own pictures, 1366 x 768, drawn on the CPU. Nothing outside draw/ and app/ loads it.

    python -m neuro assets look     build.py: the client's export -> assets/look (not in git)
    figure.Figure(ids)              a character put together from the client's parts
    show.Show(world)                what is on show: the world followed by its events and the game's camera. No drawing library
    art.Art(world)                  every picture a map and a character need;  art.compose(show) -> what is on the picture now, as a list of commands
    paint.Painter(art)              .picture(commands) -> a QImage, with the word SIMULATION on it, always

THE PICTURE OF A MOMENT DEPENDS ON THE MOMENT ALONE: not on how many pictures were made before it. A window that drops one and a video at 16 times show the same."""
