# fps30: part2.py over the 12 other sound captures at both rates, each as soon as its kept replay is written
cd /c/Users/Yoav/dev/neuro
P=.venv/Scripts/python.exe
L=F:/dev/maple-corpus/work/fps30/logs
W=F:/dev/maple-corpus/work/fps30
for c in 20261120_235747_1#0 20261118_232410_1#0 20261118_232410_1#1 20261118_232410_1#2 20261118_232410_1#3 20261118_232410_1#4 20261118_232410_1#5 20261118_232410_1#7 20261118_232410_1#9 20261118_232410_1#12 20261118_232410_1#13 20261119_204522_1#4; do
  for r in r60 r30; do
    while [ ! -f "$W/$c/$r/meta.json" ]; do sleep 20; done
    $P tools/perc/fps/part2.py "$c" $r --what mobs,events,drops,players > "$L/part2_${c}_$r.log" 2>&1
    echo "$c $r exit $?" >> $L/part2_sound.txt
  done
done
echo ALL >> $L/part2_sound.txt
