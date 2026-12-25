P=/c/Users/Yoav/dev/neuro/.venv/Scripts/python.exe
O=/f/dev/maple-corpus/work/simulator-plan/c
until [ -f $O/batch1.done ]; do sleep 5; done
$P -u tools/sim/c_windows.py H1 --seeds 2 --variants full,donor,both,mobs,body
$P -u tools/sim/c_windows.py N5 M1 M2 K4 JJ2 --seeds 2 --variants both+need
$P -u tools/sim/c_supply.py K1 N5 K4 REF --seeds 10
$P -u tools/sim/c_supply.py K4 --seeds 10 --foreign
$P -u tools/sim/c_self.py N5 15 K1 16
echo ALLDONE
