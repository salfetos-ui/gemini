# strip.sh name cols t1 t2 ...  small quick motion strip, 2 processes
S=${S:-/tmp/claude-0/s/355318394878/scratchpad}; n=$1; c=$2; shift 2; WH=${WH:-426x240} SPP=${SPP:-3} bash sheet.sh $n "$@" >/dev/null 2>&1
cd $S/$n; ffmpeg -v error -y -pattern_type glob -i 't*.png' -vf "tile=${c}x$(( ($#+c-1)/c ))" -frames:v 1 -update 1 ../$n.png; ls | wc -l
