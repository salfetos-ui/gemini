# sheet.sh name t1 t2 ...   (splits into two processes)
S=/tmp/claude-0/s/355318394878/scratchpad; n=$1; shift; rm -rf $S/$n; mkdir -p $S/$n; A=(); B=(); i=0; for t in "$@"; do if ((i++%2)); then A+=($t); else B+=($t); fi; done
IFS=,; for l in "${A[*]}" "${B[*]}"; do timeout 175 python3 film.py $S/$n ${WH:-640x360} ${SPP:-8} "list:$l" 2>&1 | egrep -v "Saved|CUEW" | tail -12 & done; wait
cd $S/$n; ffmpeg -v error -y -pattern_type glob -i 't*.png' -vf "tile=4x$(( ($# +3)/4 ))" -frames:v 1 ../$n.png
