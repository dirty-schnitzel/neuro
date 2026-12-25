P=/c/Users/Yoav/dev/neuro/.venv/Scripts/python.exe
V=full,donor,both,mobs,body
$P -u tools/sim/c_windows.py K1 N5 M1 M2 K4 JJ2 H2 --seeds 2 --variants $V
$P -u tools/sim/c_windows.py REF --every 10 --seeds 2 --variants $V
