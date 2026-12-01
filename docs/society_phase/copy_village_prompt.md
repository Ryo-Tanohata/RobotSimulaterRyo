# 写しの村を、別のアカウントのセッションで回すときのお題 (はりつけ用)

2026-12-01。本人「職場のトークンが余っているのでそちらも使いたい」。Claude Code のクラウドのセッション (リポジトリ Ryo-Tanohata/RobotSimulaterRyo、
ブランチ claude/physics-engine-robot-simulator-xmyxdn) を開き、下の 〈 〉 を埋めて、本人がそのままはりつける。

- そのアカウントの GitHub から、非公開の Ryo-Tanohata/forking-paths に書きこめる必要がある (forking-paths の Settings → Collaborators で、そのアカウントの GitHub を招く)。
- 〈枝〉は forking-paths のブランチ名 (親のセッションが作る。例 P0 = 係なし、P1 = 係あり)。

---

forking-paths (Ryo-Tanohata/forking-paths) をつないで、写しの村 〈枝〉 を 5 年回してください。

準備:
1. forking-paths を push できる形でつなぎ、`git clone --depth 1 -b 〈枝〉 https://github.com/Ryo-Tanohata/forking-paths /home/user/RobotSimulaterRyo/sim/society/data_〈枝〉` (時間がかかるので、タイムアウトは長く)。
2. メモリの足し: `fallocate -l 4G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile`。
3. 自分のセッションの URL を調べる。

回す: Workflow ツールで `sim/society/tools/society2_seasons_workflow.js` を、args `{"mode":"year","years":1,"py":"python3.13","data":"sim/society/data_〈枝〉","session":"<自分のセッションの URL>","fable":["オセ78"]}` で、1 年ずつ 5 回。
- 季節ごとに `tools/season_step.sh` が data_〈枝〉 (forking-paths のブランチ) にコミットして送る。RobotSimulaterRyo には何もコミットしない (年報も作らない)。
- 止まって相談になったら `SOC_DATA=/home/user/RobotSimulaterRyo/sim/society/data_〈枝〉 python3.13 sim/society/step.py status` を見て、d1〜d5 が ○ なら `SOC_DATA=… python3.13 sim/society/step.py resume` で続ける。× や HOLD は止めて報告する。
- 機械が再起動したら swap を作り直し、ワークフローを resumeFromRunId で続ける。Chrome や動画は動かさない。state.json は手で直さない。

終わったら: 最後の日・人の数・回った年・(係ありなら) 係の案の数と決まった数を、日本語で短く報告する。
