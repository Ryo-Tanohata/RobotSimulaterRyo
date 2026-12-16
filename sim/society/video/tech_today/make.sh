#!/usr/bin/env bash
# 話のはじめの「今回のテクノロジーツリー」(20〜30 秒) を作り、話の動画の頭に入れる (2026-12-14 りょうさんの希望。「最初がよい。文脈から」)。
# POS=end にすると、前のようにクレジットの前に入れる。
#   bash make.sh <話の json> <話の動画.mp4> <作業フォルダ> [VOICEVOX の保存先 (既定 /tmp/vv)] [クレジットの秒数 (既定 5.5)]
#   出力: <作業フォルダ>/tech_today.mp4 (この部分だけ) と <作業フォルダ>/with_tech.mp4 (話の動画に入れたもの)
# ページは sim/society/app/tech_tree.html (今の記録)。今日届いた箱だけを明るくする。数は json の文に書く
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(cd "$HERE/../../../.." && pwd)"
EP="$(realpath "$1")"; MAIN="$(realpath "$2")"; OUT="$3"; VV="${4:-/tmp/vv}"; CREDIT="${5:-5.5}"
mkdir -p "$OUT"; cd "$OUT"
"$VV/venv/bin/python" "$ROOT/tools/voicevox/synth.py" "$EP" voice "$VV" >/dev/null
TT_TITLE="${TT_TITLE:-今回のテクノロジーツリー}" NODE_PATH="${NODE_PATH:-$(npm root -g)}" node "$HERE/shots.cjs" "$EP" "$OUT"
V="-c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -r 24 -c:a aac -ar 48000 -ac 2 -b:a 160k"
rm -f seg_*.mp4 list.txt
for id in $(python3 -c "import json,sys;print(' '.join(l['id'] for l in json.load(open(sys.argv[1]))))" "$EP"); do
  ffmpeg -loglevel error -y -loop 1 -i "$id.png" -i "voice/$id.wav" -af "adelay=300|300,apad=pad_dur=0.7" -vf scale=1280:720 $V -shortest "seg_$id.mp4"
  echo "file 'seg_$id.mp4'" >> list.txt
done
ffmpeg -loglevel error -y -f concat -safe 0 -i list.txt -c copy raw.mp4
ffmpeg -loglevel error -y -i raw.mp4 -c:v copy -af loudnorm=I=-16:TP=-1.5:LRA=11 -c:a aac -ar 48000 -b:a 160k tech_today.mp4
if [ "${POS:-start}" = end ]; then
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$MAIN"); CUT=$(python3 -c "print(round($D-$CREDIT,3))")
ffmpeg -loglevel error -y -i "$MAIN" -i tech_today.mp4 -filter_complex \
  "[0:v]trim=0:$CUT,setpts=PTS-STARTPTS,fps=24[a];[0:a]atrim=0:$CUT,asetpts=PTS-STARTPTS,aresample=48000[aa];[1:v]fps=24,setpts=PTS-STARTPTS[b];[1:a]aresample=48000,asetpts=PTS-STARTPTS[ba];[0:v]trim=$CUT,setpts=PTS-STARTPTS,fps=24[c];[0:a]atrim=$CUT,asetpts=PTS-STARTPTS,aresample=48000[ca];[a][aa][b][ba][c][ca]concat=n=3:v=1:a=1[v][au]" \
  -map "[v]" -map "[au]" $V -movflags +faststart with_tech.mp4
else
ffmpeg -loglevel error -y -i tech_today.mp4 -i "$MAIN" -filter_complex \
  "[0:v]fps=24,setpts=PTS-STARTPTS[a];[0:a]aresample=48000,asetpts=PTS-STARTPTS[aa];[1:v]fps=24,setpts=PTS-STARTPTS[b];[1:a]aresample=48000,asetpts=PTS-STARTPTS[ba];[a][aa][b][ba]concat=n=2:v=1:a=1[v][au]" \
  -map "[v]" -map "[au]" $V -movflags +faststart with_tech.mp4
fi
echo "できた: $OUT/tech_today.mp4 ($(ffprobe -v error -show_entries format=duration -of csv=p=0 tech_today.mp4) 秒)、$OUT/with_tech.mp4 ($(ffprobe -v error -show_entries format=duration -of csv=p=0 with_tech.mp4) 秒)"
