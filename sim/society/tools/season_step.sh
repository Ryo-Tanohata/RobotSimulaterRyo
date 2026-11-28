#!/bin/bash
# Society 2.0: 1 季節を進めて (step.py season)、データをコミットする。ワークフロー (society2_seasons_workflow.js) から呼ぶ
# 作者は Ryo-Tanohata、Claude は共同作者 (本人の決まり)
cd "$(dirname "$0")/../../.."
# PY: 使う Python (クラウドは PY=python3.13 を渡す (python3 は 3.11)。本人の PC は PY="py -3" = Python 3.13。2026-10-09: 3.11 で進めると食べ物の数の最後の桁がずれる (3.12 から sum() の足し方が変わった))
PY=${PY:-python3}
# データの置き場所 (2026-10-24): SOC_DATA_REL (リポジトリからの道) を渡すと、そこを進める (実験 C の試しの村 sim/society/data_C)。渡さなければ本物の村
DATA=${SOC_DATA_REL:-sim/society/data}
export SOC_DATA="$PWD/$DATA"
TAG=""; [ "$DATA" != "sim/society/data" ] && TAG="試しの村 ${DATA##*/}: "
export PYTHONIOENCODING=utf-8 PYTHONUTF8=1  # Windows でも記録を UTF-8 で読む
D=$($PY -c "import json;print(json.load(open('$DATA/state.json', encoding='utf-8'))['day'])")
# G7 から: コミットの文に、この歩が年の集まり・寄る季節・集まり直し・秋の集まりかをそえる (集まりのない季節と G6 までは「季節」のまま)
K=$($PY -c "import json;g=(json.load(open('$DATA/state.json', encoding='utf-8')).get('era2') or {}).get('g7');print({'年': '年の集まり', '寄る': '寄る季節', '集まり直し': '集まり直し', '秋': '秋の集まり'}.get((g or {}).get('ask'), '季節'))")
# 2026-11-06: 回す役 (haiku) がこのスクリプトを 2 回動かし、次の年の集まりを答えなしで進めてしまった (18569 日目 → 18599 日目)。
# EXPECT_DAY (ワークフローが渡す、この歩の日) とちがう日なら進めない
if [ -n "$EXPECT_DAY" ] && [ "$D" != "$EXPECT_DAY" ]; then echo "season_step: いまは $D 日目で、この歩は $EXPECT_DAY 日目のはず。進めない (2 回目の呼び出し?)"; exit 4; fi
# 2026-11-24: 人が 900 人をこえて、記録づくり (build_records、約 12 GB) が季節のプロセス (state を持ったまま) の下でメモリ不足で止まる (終わりのコード -9)。
#   そのときだけ、季節のプロセスが終わってから記録づくりだけをもう 1 回動かす。できたら記録の失敗の行を消して、終わりのコードを 0 にする (世界は同じ。記録は state から作り直すだけ)
SO=$(mktemp); $PY sim/society/step.py season >"$SO" 2>&1; rc=$?
if [ "$rc" = 6 ] && grep -qx 'RECORDS failed build_-9' "$SO"; then
  if $PY sim/society/tools/build_records.py --data "$DATA" --quiet; then grep -vx 'RECORDS failed build_-9' "$SO"; echo "記録: 季節のあとで、記録だけを作り直した (メモリ不足のやり直し)"; rc=0; else cat "$SO"; fi
else cat "$SO"; fi
rm -f "$SO"; echo "season exit=$rc"
# テクノロジーツリー (2026-10-28。docs/tech_tree.md): 季節のあとに、記録を読むだけでページを作り直す (別のプロセスなので state.json は変わらない。
#   写しで確かめた: 入れても入れなくても、季節のあとの data/ は 1 バイトも同じ)。本物の村のときだけ。作れなくても季節とコミットは止めない
if [ "$DATA" = "sim/society/data" ]; then
  $PY sim/society/tools/build_tech_tree.py --data "$DATA" --quiet || echo "テクノロジーツリー: 作れなかった (季節は進んだ。あとで $PY sim/society/tools/build_tech_tree.py で作り直せる)"
  git add sim/society/app/tech_tree.html
fi
# 2026-11-28 (本人の決め): 村のデータは非公開の Ryo-Tanohata/forking-paths に置く。データの置き場所が自分の git (forking-paths の clone) なら、
#   そこでコミットして送る (写しの村はそのブランチ)。そうでなければ前と同じく、このリポジトリにコミットする
if [ -d "$DATA/.git" ]; then
  git -C "$DATA" add -A . && git -C "$DATA" -c user.name=Ryo-Tanohata -c user.email=39688846+Ryo-Tanohata@users.noreply.github.com commit -q -m "社会シミュレーション: ${TAG}${D} 日目から (${K:-季節})" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>${CLAUDE_SESSION_URL:+
Claude-Session: $CLAUDE_SESSION_URL}" && echo committed
  for t in 1 2 3 4; do git -C "$DATA" push -q origin HEAD 2>&1 | grep -v -e '^remote: warning' -e '^remote: *$' ; [ "${PIPESTATUS[0]}" = 0 ] && { echo pushed; break; }; sleep $((t * 5)); done
  [ "$DATA" = "sim/society/data" ] && git add sim/society/app/tech_tree.html && git -c user.name=Ryo-Tanohata -c user.email=39688846+Ryo-Tanohata@users.noreply.github.com commit -q -m "テクノロジーツリー: ${D} 日目から" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" 2>/dev/null
  exit 0
fi
git add "$DATA" && git -c user.name=Ryo-Tanohata -c user.email=39688846+Ryo-Tanohata@users.noreply.github.com commit -q -m "社会シミュレーション: ${TAG}${D} 日目から (${K:-季節})" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>${CLAUDE_SESSION_URL:+
Claude-Session: $CLAUDE_SESSION_URL}" && echo committed
