# fps30: the second batch of kept replays, after run_all.sh (one GPU job at a time). Before each dump the assets'
# fingerprint (git HEAD of assets/, the scene files of every map) goes into logs/assets.log: 60 and 30 must agree.
cd /c/Users/Yoav/dev/neuro
P=.venv/Scripts/python.exe
L=F:/dev/maple-corpus/work/fps30/logs
TAG=F:/dev/maple-corpus/work/20261126_200826_2#0/self_tag_gray.npy
fp() { echo "$(date +%T) $1 $(git log -1 --format=%h -- assets) $(cat assets/scene/*/scene.json | md5sum | cut -c1-12) $(cat assets/scene/10005063/scene.png assets/scene/10003061/scene.png | md5sum | cut -c1-12)" >> $L/assets.log; }
while [ ! -f $L/done.txt ]; do sleep 30; done
fp A1_r60; $P tools/perc/fps/dump_rate.py "20261126_200826_2#0" --step 1 --self-tag "$TAG" > $L/A1_r60.log 2>&1
fp A1_r60b; $P tools/perc/fps/dump_rate_b.py "20261126_200826_2#0" --self-tag "$TAG" > $L/A1_r60b.log 2>&1
for c in 20261120_235747_1#0 20261118_232410_1#0 20261118_232410_1#1 20261118_232410_1#2 20261118_232410_1#3 20261118_232410_1#4 20261118_232410_1#5 20261118_232410_1#7 20261118_232410_1#9 20261118_232410_1#12 20261118_232410_1#13 20261119_204522_1#4; do
  for s in 1 2; do
    fp "${c}_s$s"; $P tools/perc/fps/dump_rate.py "$c" --step $s > "$L/${c}_s$s.log" 2>&1
  done
done
echo DONE2 > $L/done2.txt
for s in 1 2; do
  fp "MH_s$s"; $P tools/perc/fps/dump_rate.py "20261128_194822_4#0" --step $s > "$L/MH_s$s.log" 2>&1
done
fp end
echo DONE3 > $L/done3.txt
