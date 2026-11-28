export const meta = {
  name: 'society2-seasons',
  description: 'Run Society 2.0 season by season (role-play per adult: representatives sonnet/opus, feelings haiku; haiku step runner) until a phase change, the end of a part (HOLD line), all deaths, or the step limit. From G7: mode year (answers only at the yearly meeting, zoom seasons and the autumn meeting)',
  phases: [{ title: 'Seasons', detail: 'season answers per adult, then step.py season' }],
}
// args.mode: 'season' (G6 まで。1 回 = 1 季節、毎季節答える。args.steps 回) / 'year' (G7 から。1 回 = 1 季節のまま、答えるのは年の集まりと寄る季節と毎年の秋の集まりだけ。
//   args.years 回の年の終わりをすぎたら止まる)。G7 なのに 'season' で、G6 なのに 'year' で動かしたら、進めずに止まる (docs/society_phase/G7_design.md 4.E.5)
const MODE = args.mode || 'season'
// ROOT はリポジトリの場所。args.root で渡す (本人の PC では、その PC のリポジトリの場所。渡さなければクラウドの /home/user/RobotSimulaterRyo)
const ROOT = args.root || '/home/user/RobotSimulaterRyo'
// PY は使う Python。args.py で渡す (本人の PC は 'py -3' = Python 3.13。3.11 だと食べ物の数の最後の桁がずれる。渡さなければ python3)
const PY = args.py || 'python3'
// DATA はデータの置き場所 (リポジトリからの道。2026-10-24。実験 C の試しの村は args.data = 'sim/society/data_C')。渡さなければ本物の村 'sim/society/data'
const DATA = args.data || 'sim/society/data'
// 2026-11-28: 写しの村だけ、args.records === false で記録づくり (records/。人が多いと約 13 GB) を止める (SOC_RECORDS=0)。本物の村では使わない (前と同じ)
const ENV = DATA === 'sim/society/data' ? '' : `SOC_DATA=${ROOT}/${DATA} SOC_DATA_REL=${DATA} ` + (args.records === false ? 'SOC_RECORDS=0 ' : '')
const pad = (n) => String(n).padStart(3, '0')
// 答えるモデル (2026-10-23 本人の決め「代表だけ sonnet/opus」)。季節の答え (家の代表とまとめ役) と、まわりの集落の集まりは sonnet、
// そのうち名前から決まる約 8 人に 1 人は opus (乱数なし。同じ人はずっと同じモデル)。気持ちだけ答える人と、コマンドを動かす係は haiku。
// args.models === 'haiku' で前と同じ (みな haiku)。使ったモデルは答えの置き場所の models.json に書く
// 2026-11-15 (G15。本人の希望「超優秀な人」): args.fable (名前の並び) に入れた人は、季節の答えも気持ちの答えも 'fable' で答える
//   (作る側が入れた新しい人。名前は step.py next_part の「* G15 の新しい人」の行と state の g7.g15.newcomer.name)。args.fable がなければ前と同じ
// --- models (tools/test_g7.py T_G15 が、この印のあいだを node で動かして確かめる) ---
const ALL_HAIKU = args.models === 'haiku'
const FABLE = new Set(Array.isArray(args.fable) ? args.fable.map(String) : [])
function fnv(s) { let x = 2166136261; for (const ch of s) { x ^= ch.codePointAt(0); x = Math.imul(x, 16777619) >>> 0 } return x }
const repModel = (n) => FABLE.has(n) ? 'fable' : ALL_HAIKU ? 'haiku' : fnv(n) % 8 === 0 ? 'opus' : 'sonnet'
const feelModel = (n) => FABLE.has(n) ? 'fable' : 'haiku'
const councilModel = () => ALL_HAIKU ? 'haiku' : 'sonnet'
// --- end models ---
function rp(d, n) {
  return `Read \`${ROOT}/${DATA}/prompts/day${pad(d)}/season/${n}.md\` and follow its instructions exactly: role-play that character and produce ONLY the JSON object it asks for. Write that JSON (nothing else) to \`${ROOT}/${DATA}/answers/day${pad(d)}/season/${n}.json\` with the Write tool. You MUST call the Write tool to create that file before replying. Do not read any other files. Reply "done".`
}
function rpf(d, n) {  // 代表でない大人: 気持ちと一言だけ (2026-10-09 本人の希望)
  return `Read \`${ROOT}/${DATA}/prompts/day${pad(d)}/feeling/${n}.md\` and follow its instructions exactly: role-play that character and produce ONLY the JSON object it asks for. Write that JSON (nothing else) to \`${ROOT}/${DATA}/answers/day${pad(d)}/feeling/${n}.json\` with the Write tool. You MUST call the Write tool to create that file before replying. Do not read any other files. Reply "done".`
}
function rc_(d, n) {  // G7: まわりの集落の集まり (分かれ目の年だけ。答えがなければ step.py が決まりで選ぶ)
  return `Read \`${ROOT}/${DATA}/prompts/day${pad(d)}/council/${n}.md\` and follow its instructions exactly: role-play that settlement's council and produce ONLY the JSON object it asks for. Write that JSON (nothing else) to \`${ROOT}/${DATA}/answers/day${pad(d)}/council/${n}.json\` with the Write tool. You MUST call the Write tool to create that file before replying. Do not read any other files. Reply "done".`
}
function ro_(d, n) {  // 2026-11-28 記録と案の係 (写しの村で g7.office があるときだけ。step.py who の OFFICE の行)
  return `Read \`${ROOT}/${DATA}/prompts/day${pad(d)}/office/${n}.md\` and follow its instructions exactly: role-play that character (the village's records-and-proposals clerk) and produce ONLY the JSON object it asks for. Write that JSON (nothing else) to \`${ROOT}/${DATA}/answers/day${pad(d)}/office/${n}.json\` with the Write tool. You MUST call the Write tool to create that file before replying. Do not read any other files. Reply "done".`
}
// 2026-11-17: 季節の歩が 10 分 (Bash の上限) をこえ、回す役が待たずに返して、途中で止まった (写しを 2 本同時に回した 200年のはじめ)。
// 季節の歩はうしろで動かしてログに書き、終わりの印 (STEPDONE) が出るまで、10 分より短い待ちをくり返す
function longRunner(pre, cmd, logf) {
  const fence = '```'
  return `Run these shell commands with the Bash tool, one call each, in this order, and nothing else. Do not edit any files.\n\n` +
    `1. Start it (it returns at once; the step keeps running in the background):\n${fence}\n${pre}rm -f ${logf}; (${cmd}; echo "STEPDONE rc=$?") > ${logf} 2>&1 < /dev/null &\n${fence}\n` +
    `2. Wait (Bash timeout 600000 ms). It prints FINISHED when the step is done, or WAITING if not yet:\n${fence}\ntimeout 560 tail -n +1 -f ${logf} | grep -q -m1 '^STEPDONE'; grep -q '^STEPDONE' ${logf} && echo FINISHED || echo WAITING\n${fence}\n` +
    `3. If step 2 printed WAITING, run the exact same step-2 command again. Repeat until it prints FINISHED. It can take up to 40 minutes: never give up, never reply early, and never run step 1 again.\n` +
    `4. Then run ${fence.slice(0, 1)}cat ${logf}${fence.slice(0, 1)} and reply with its complete output, verbatim.`
}
function runner(cmd) {
  return `Run exactly this one shell command with the Bash tool (timeout 600000 ms), and nothing else. Do not edit any files. Then reply with the command's complete output, verbatim.\n\n\`\`\`\n${cmd}\n\`\`\``
}
const log_ = []
const STEPS = MODE === 'year' ? (args.years || 1) * 12 : args.steps  // year: 1 年は 4 歩 (集まり直しがあると増える)。上限は年の 3 倍の歩
let years = 0
for (let k = 0; k < STEPS; k++) {
  // 状態は step.py who で読む (読むだけ。DAY・PHASE・HOLD・MODE・MEET・NAMES・FEEL・COUNCIL・ASKLOG の行)
  // 2026-11-06: 読む役 (haiku) が、集まりの歩で COUNCIL と ASKLOG の行を落として返した (17879 日目。4 集落が決まりで選ばれた)。
  // 最後の ASKLOG の行がないときは、2 回まで読み直す。それでもなければ止まる
  let st = ''
  for (let t = 0; t < 3; t++) {
    st = await agent(runner(`cd ${ROOT}/sim/society && ${ENV}PYTHONUTF8=1 PYTHONIOENCODING=utf-8 ${PY} step.py who`) + (t ? ' '.repeat(t) : ''), { label: `step ${k} status${t ? ' retry' : ''}`, model: 'haiku', phase: 'Seasons' })
    if (/ASKLOG (True|False)/.test(st || '') && /COUNCIL/.test(st || '')) break
  }
  if (!/ASKLOG (True|False)/.test(st || '') || !/COUNCIL/.test(st || '')) return { stopped: k, why: 'bad status (COUNCIL/ASKLOG line missing)', out: st, log: log_ }
  const dm = (st || '').match(/DAY (\d+) (\w+) (\w+)/), nm = (st || '').match(/NAMES[ \t]*([^\n`]*)/)  // 空の行 (集まりのない歩) は「NAMES」だけになることがある (行の終わりの空白が落ちても読む)
  if (!dm || dm[2] !== 'season' || dm[3] === 'True' || !nm) return { stopped: k, why: 'bad status', out: st, log: log_ }
  const mm = (st || '').match(/MODE (\w+)/), me = (st || '').match(/MEET (\S+)/), cm = (st || '').match(/COUNCIL[ \t]*([^\n`]*)/)
  if (!mm || mm[1] !== MODE) return { stopped: k, why: `mode: the world is in ${mm ? mm[1] : '?'} mode (run with mode ${mm ? mm[1] : '?'})`, out: st, log: log_ }
  const meet = MODE === 'season' || (me && me[1] !== 'none')  // year: 答えるのは集まりの歩だけ (MEET 年 / 寄る / 集まり直し / 秋 (毎年の秋の集まり))
  // 仕事の理由 (2026-10-14 本人が決めた: 次に村を進めるときから)。まだ一度も step.py ask_why を動かしていなければ、進めずに止まる (daily_run.md)
  // 2026-10-25: 読む役 (haiku) が、空の COUNCIL の行とそのあとの ASKLOG の行を落として返すことがあった (8669 日目)。はっきり「ASKLOG False」のときだけ止まる
  if (/ASKLOG False/.test(st)) return { stopped: k, why: 'ask_why not started: run step.py ask_why once, commit the prompts, then run again', out: st, log: log_ }
  const d = Number(dm[1]), names = nm[1].trim().split(/\s+/).filter(Boolean)
  const fm = (st || '').match(/FEEL[ \t]*([^\n`]*)/), feel = fm ? fm[1].trim().split(/\s+/).filter(Boolean) : []
  const council = cm ? cm[1].trim().split(/\s+/).filter(Boolean) : []
  if (meet && !names.length) return { stopped: d, why: 'no adults', log: log_ }
  // 2026-11-28 記録と案の係 (sim/society/office.py。写しの村で g7.office があるときだけ、step.py who が「OFFICE <係>」の行を出す)。
  // 本物の村では、この行は出ないので、ここは何もしない (前と同じ動き)。係の答え (1 回やり直す) → step.py office_read (案を掟の案に入れ、お題を書き直す) → 集まりの答え
  const om = meet ? (st || '').match(/^OFFICE[ \t]+(\S+)/m) : null
  if (om) {
    const on_ = om[1]
    for (let t = 0; t < 2; t++) {
      const lo = await agent(runner(`mkdir -p ${ROOT}/${DATA}/answers/day${pad(d)}/office && ls ${ROOT}/${DATA}/answers/day${pad(d)}/office/`), { label: `d${d} check (係)`, model: 'haiku', phase: 'Seasons' })
      if ((lo || '').includes(`${on_}.json`)) break
      await agent(ro_(d, on_) + (t ? ' ' : ''), { label: `d${d} 係 ${on_} (${repModel(on_)})${t ? ' retry' : ''}`, model: repModel(on_), phase: 'Seasons' })
    }
    const rd = await agent(runner(`cd ${ROOT}/sim/society && ${ENV}PYTHONUTF8=1 PYTHONIOENCODING=utf-8 ${PY} step.py office_read`), { label: `d${d} 係の案を読む`, model: 'haiku', phase: 'Seasons' })
    log_.push({ day: d, office: (rd || '').slice(0, 800) })
  }
  if (meet) {  // 答える歩 (season は毎回。year は MEET のある歩だけ)
    const pre = await agent(runner(`mkdir -p ${ROOT}/${DATA}/answers/day${pad(d)}/season ${ROOT}/${DATA}/answers/day${pad(d)}/feeling && ls ${ROOT}/${DATA}/answers/day${pad(d)}/season/ && echo FEELING: && ls ${ROOT}/${DATA}/answers/day${pad(d)}/feeling/`), { label: `d${d} have`, model: 'haiku', phase: 'Seasons' })
    const [preS, preF] = (pre || '').split('FEELING:')
    const todo = names.filter((n) => !(preS || '').includes(`${n}.json`))  // 再起動のあと: 答えのある人はとばす
    const todoF = feel.filter((n) => !(preF || '').includes(`${n}.json`))
    await parallel([...todo.map((n) => () => agent(rp(d, n), { label: `d${d} ${n} (${repModel(n)})`, model: repModel(n), phase: 'Seasons' })),
                    ...todoF.map((n) => () => agent(rpf(d, n), { label: `d${d} ${n} (気持ち)`, model: feelModel(n), phase: 'Seasons' }))])
    // 2026-11-07: ない答えだけを名前で書かせる (前は ls の一覧を読ませていたが、読む役が一覧をまとめて返し、19559 日目に代表 17 人・気持ち 53 人をみなやり直した)。
    // 「CHECKED」の行が読めなければ、だれもやり直さない (やり直しすぎるより安全。代表の答えがなければ step.py が前の予定で進める)
    const chk = [...names.map((n) => `[ -f season/${n}.json ] || echo MISS_S ${n}`), ...feel.map((n) => `[ -f feeling/${n}.json ] || echo MISS_F ${n}`)].join('; ')
    const ls = await agent(runner(`cd ${ROOT}/${DATA}/answers/day${pad(d)} && { ${chk}; }; echo CHECKED`), { label: `d${d} check`, model: 'haiku', phase: 'Seasons' })
    const okc = /CHECKED/.test(ls || '')
    const miss = okc ? names.filter((n) => new RegExp(`MISS_S ${n}(\\s|$)`).test(ls)) : []
    const missF = okc ? feel.filter((n) => new RegExp(`MISS_F ${n}(\\s|$)`).test(ls)) : []
    if (!okc) log(`day ${d}: check unreadable, no retries`)
    if (miss.length) log(`day ${d}: retry ${miss.join('、')}`)
    if (miss.length || missF.length) await parallel([...miss.map((n) => () => agent(rp(d, n) + ' ', { label: `d${d} ${n} retry`, model: repModel(n), phase: 'Seasons' })),
                                                     ...missF.map((n) => () => agent(rpf(d, n) + ' ', { label: `d${d} ${n} (気持ち) retry`, model: feelModel(n), phase: 'Seasons' }))])
    if (council.length) {  // G7: まわりの集落の集まり (1 回だけやり直す。なければ step.py が決まりで選ぶ)
      const once = async () => {
        const lc = await agent(runner(`mkdir -p ${ROOT}/${DATA}/answers/day${pad(d)}/council && ls ${ROOT}/${DATA}/answers/day${pad(d)}/council/`), { label: `d${d} check (集まり)`, model: 'haiku', phase: 'Seasons' })
        return council.filter((n) => !(lc || '').includes(`${n}.json`))
      }
      for (let t = 0; t < 2; t++) {
        const missC = await once()
        if (!missC.length) break
        await parallel(missC.map((n) => () => agent(rc_(d, n) + (t ? ' ' : ''), { label: `d${d} 集まり ${n}${t ? ' retry' : ''}`, model: councilModel(), phase: 'Seasons' })))
      }
    }
  } else {
    log(`day ${d}: no meeting (yearly plan)`)
  }
  // 使ったモデルを残す (季節の答えの置き場所のとなり。step.py は読まない)。2026-11-07: 書くのは季節を進める同じコマンドの頭で (前は別の読む役 1 体。中身は同じ)
  const mj = meet ? JSON.stringify({ season: Object.fromEntries(names.map((n) => [n, repModel(n)])), feeling: Object.fromEntries(feel.map((n) => [n, feelModel(n)])), council: Object.fromEntries(council.map((n) => [n, councilModel()])) }) : ''
  const pre_ = meet ? `printf '%s\\n' '${mj}' > ${ROOT}/${DATA}/answers/day${pad(d)}/models.json; ` : ''
  const out = await agent(longRunner(pre_, `${ENV}PY='${PY}' EXPECT_DAY=${d} CLAUDE_SESSION_URL=${args.session || ''} bash ${ROOT}/sim/society/tools/season_step.sh`, `/tmp/season_step${String(ROOT).replace(/[^A-Za-z0-9]/g, '_')}_${d}.log`), { label: `d${d} season step`, model: 'haiku', phase: 'Seasons' })
  log_.push({ day: d, out: (out || '').slice(0, 1200) })
  // exit=4: 生きている人がいない / exit=5: G7 の札の表 (よその便り) が変わった (直したなら step.py cards "<note>" のあとで、また動かす)
  // exit=6 (行の頭の「RECORDS failed …」): 季節は進んだが記録 (records/) を作れなかった。直して build_records.py で作り直してから、また動かす (2026-10-22)
  if (!out || !/season exit=0/.test(out)) return { stopped: d, why: /exit=4/.test(out || '') ? 'all dead' : /exit=5/.test(out || '') ? 'cards changed' : /exit=6/.test(out || '') || /^RECORDS failed/m.test(out || '') ? 'records failed' : 'season failed', out, log: log_ }
  if (/^RECORDS failed/m.test(out)) return { stopped: d, why: 'records failed', out, log: log_ }
  // 止まる合図 (docs/society_phase/G7_design.md 4.E.2): step.py は一時停止したとき、機械用の 1 行「HOLD …」を行の頭から出す。
  // 村の人の文 (掟など。表示は「* 」で始まる) からは出ないので、これで止まる。G1〜G5 のフェーズが進んだ (phase)・G6 の第 4 部の終わり (part_end)・
  // G7 からの部の終わり・次の G を待つ (wait)・工業の入口 (entrance)・止めて相談する (consult)。why の 'end' は「回数を終えた」に使っている
  // 2026-10-17: 前の合図 (「Society 2.0 が終わった」「フェーズが … に進んだ」の文) は外した。step.py の G6 の終わりの文から「Society 2.0 が終わった」を
  // 消したのと同じコミット (第 4 部の終わりは Society 2.0 の終わりではない)。G6 の終わりは、今は 'part end' で止まる (前は 'society2 end')
  const hold = (out || '').match(/^HOLD (part_end|wait|entrance|consult|phase)$/m)
  if (hold) return { stopped: d, why: { part_end: 'part end', wait: 'wait', entrance: 'entrance', consult: 'consult', phase: 'phase' }[hold[1]], out, log: log_ }
  // args.stop_on_town: 町の条件がそろったら止める (2026-10-15 本人が決めた: 町に届くか 45年までで止めて相談する)。状態の行は「町 43年120日目」のように日付になる
  if (args.stop_on_town && MODE === 'season' && /町 (?!まだ)[0-9]/.test(out)) return { stopped: d, why: 'town', out, log: log_ }
  log(`day ${d} season done`)
  // year: 年の終わり (年の最後の日まで進んだ歩) を args.years 回すぎたら止まる
  const end = (out || '').match(/(\d+) 日目まで進んだ/)
  if (MODE === 'year' && end && (Number(end[1]) + 1) % 120 === 0 && ++years >= (args.years || 1)) return { stopped: Number(end[1]), why: 'end', years, log: log_ }
}
return { stopped: 'steps', why: 'end', log: log_ }
