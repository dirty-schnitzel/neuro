cd /c/Users/Yoav/dev/neuro
P=.venv/Scripts/python.exe
L=F:/dev/maple-corpus/work/fps30/logs
TAG=F:/dev/maple-corpus/work/20261126_200826_2#0/self_tag_gray.npy
$P tools/perc/fps/dump_rate.py "20261126_200826_2#0" --step 1 --self-tag "$TAG" > $L/A1_r60.log 2>&1
$P tools/perc/fps/dump_rate.py "20261126_200826_2#0" --step 2 --self-tag "$TAG" > $L/A1_r30.log 2>&1
$P tools/perc/fps/dump_rate.py "20261121_000219_2#0" --step 2 > $L/W30_r30.log 2>&1
$P tools/perc/fps/dump_rate.py "20261121_000219_2#0" --step 1 > $L/W30_r60.log 2>&1
echo ALLDONE > $L/done.txt
