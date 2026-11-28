# 記録と案の係 (村の小さな役所) の設計

書いたのは Claude (2026-11-28)。本人 (Ryo) が決めた目標「村の中で、決まりにもとづいて書く係 (官僚のエージェント) を試す。決めるのは人」のための設計。
官僚のエージェント → 会社の OS → 町の OS へ進む、はじめの小さな一歩。人類史シミュレーターの「国 (国家) が生まれる道」の続きでもある。

- 本物の村 (`sim/society/data`) には入れない。**写しの村だけ** で使う (2. の切り替え)。
- 道具: `sim/society/office.py` (係のすべての決まり)・`step.py office` / `step.py office_read`・`tools/office_setup.py` (写しを作る)・
  `tools/office_measure.py` (数え方)・`tools/year_report.py` の節「係の案・採否・その後」・`tools/test_office.py` (試し)。
- くらべ方と、前もって決めた読み方は `office_prereg.md`。

**印**: 【文献】出典を開いて読んだ / 【未確認】出典の本文まで確かめられていない / 【仮定】Claude が決めた数や決まり。

## 1. なぜ「記録と案の係」か (出典)

| 考え | 出典 (題名・出した所・URL・見た日) | この設計で使うところ |
|---|---|---|
| 最初の字は、ことばを書くためでなく、**倉の出し入れと人の働きを書きとめる帳** のために使われた。ウルクの原楔形文字の板の約 85% は管理の書きもの | 【文献】Wikipedia「Proto-cuneiform」(Englund・Nissen の言葉を引く)。https://en.wikipedia.org/wiki/Proto-cuneiform (2026-11-28 に見た)。Englund「As an accounting system, proto-cuneiform served above all to communicate and store administrative data」 | 係の書きつけは「量・人・出来事の数」だけにする (3.)。よい悪いの言葉は書かない |
| 最初の書きものは「ほとんどが帳で、経済の管理のはたらきを表す」。使い道がせまかったことが、字が生まれたことと結びついている | 【文献】Peter Damerow「The Origins of Writing as a Problem of Historical Epistemology」Cuneiform Digital Library Journal 2006:1 (Max Planck Institute for the History of Science)。https://cdli.earth/articles/cdlj/2006-1 (2026-11-28 に見た。§5・§8.7) | 係は「村の記録」という、せまい務めだけをもつ。命じる・集める仕事はもたない |
| 書く人 (書記) がどんな身分で、どう選ばれたか | 【未確認】Damerow 2006 は書記の身分や選ばれ方を書いていない (学校の練習らしい板があることだけ)。ほかの出典は読めていない | 係の選び方は【仮定】(2.2) |
| ランクの社会 (首長の社会) は、平等の社会と、身分の分かれた社会のあいだにある (Fried の 平等 → ランク → 身分 → 国 の順) | 【文献】Wikipedia「Chiefdom」(Fried『The Evolution of Political Society』McGraw-Hill、Service『Primitive Social Organization』を引く)。https://en.wikipedia.org/wiki/Chiefdom (2026-11-28 に見た) | 係は「国の役所」の手前の形。決める力は集まりに残す |
| ランクの社会のまとめ役は「呼びかけるが、従わせる力は弱い」 | 【未確認】era2.py の G5 の注 (前に書いた【文献】Fried) にある。今回、Fried の本文は開けていない (Wikipedia の Fried と Rank society の項には、この点が書いていない) | 係は呼びかけ (案) だけ。命じない |
| 首長に「強いる力」を集めさせない社会 | 【文献】Wikipedia「Society Against the State」(Pierre Clastres、Les Éditions de Minuit 1974)。https://en.wikipedia.org/wiki/Society_Against_the_State (2026-11-28 に見た) 「tribal societies reject the centralization of coercive power」 | 係の案に罰・取り立ての欄をつけない (4.) |
| 共有の資源をうまく守る村の決まり: 決まりで影響を受ける人の多くが、決まりの直しに加われる (原則 3)。見張る人は、使う人に対して責任をもつ (原則 4) | 【文献】Wikipedia「Elinor Ostrom」(Ostrom『Governing the Commons』Cambridge University Press 1990, pp. 90–102)。https://en.wikipedia.org/wiki/Elinor_Ostrom (2026-11-28 に見た) | 決めるのは家の代表の集まり (原則 3)。係の書きつけは集まりのお題にそのまま出す (原則 4: 係は村に見られる) |
| 官僚の型: 決めること・力は決まりで定められ、限られる | 【文献】Wikipedia「Bureaucracy」(Weber『Economy and Society』1921 を引く)。https://en.wikipedia.org/wiki/Bureaucracy (2026-11-28 に見た) 「all decisions and powers specified and restricted by regulations」 | 係の務めと、できないことを office.py の決まりで定める (2.・4.) |
| 日本の中世の惣村: 寄合で村の掟 (惣掟) を定めた。今堀日吉神社文書には「地縁共同体の内部規範を示す掟類が多数」、帳簿類が約 30 点 | 【文献】Wikipedia「惣村」https://ja.wikipedia.org/wiki/惣村 (2026-11-28 に見た)。文化庁 文化遺産オンライン「今堀日吉神社文書」https://online.bunka.go.jp/db/heritages/detail/201253 (2026-11-28 に見た) | 村の集まり (寄合) が掟を決め、書いたもの (帳・掟) を残す、という形の近い例 |
| 惣村の寄合で、だれが帳や掟を書いたか (書く役がいたか) | 【未確認】文化庁の解説には書いていない | 書く役を村の人の中に置くのは【仮定】 |

## 2. 係の決まり

### 2.1 切り替え (スイッチ)

- 鍵 `state["era2"]["g7"]["office"]` があるときだけ働く。鍵がなければ、`office.py` のどの関数も何もしない (お題・state・出来事・乱数が 1 バイトも同じ)。
- 鍵を書くのは `step.py office` だけ。**本物の村の置き場所 (sim/society/data) では、state を読む前に断る**。G10 の読み書きのない村・実験 3/4 の写し・season でない段階でも断る。
  入れたら外さない (1 回の走りの中で変えない)。
- 実験 3・4 と同じ形 (写しは `SOC_DATA=sim/society/data_O1` で指す)。

### 2.2 係を選ぶ (【仮定】)

- 係は **村の人** (外の AI ではない)。読み書きできる大人 (G10 の `readers`) のうち、20〜55 歳で、まとめ役でない人。
- そのうち、この 1 年に「字を習う・字を教える・知らせを書く・帳をつける・記録をつける」をした日がいちばん多い人。同じなら年上、それも同じなら名前の順 (乱数なし)。
- 係が亡くなる・村を出る・60 歳をこえる と、年の終わりに選び直す。かわった日と、わけを `clerks` に残し、出来事「係」に書く。
- 係の人も、ふだんの仕事・家の代表としての答えは今までどおり (係の仕事のために、仕事の日・物は動かさない。【仮定】書く手間は数えない)。
- 集まりが係を選ぶ・やめさせる決まりは、まだない (9. の開いた問い)。

### 2.3 一年の流れ

1. 年の最後の日の季節の終わり (`step.py season`): 係が、その年の **書きつけ** を書く (3.)。係を確かめる (2.2)。
2. 年の集まりのお題を書くとき、係にも **係のお題** を書く (`prompts/dayN/office/<係>.md`)。
3. ワークフローは `step.py who` の `OFFICE <係>` の行を見て、**集まりの答えより先に** 係に答えさせる (`answers/dayN/office/<係>.json`)。
4. `step.py office_read`: 係の答えを読み、案を **掟の案** として `state["laws"]` に入れ、その歩の集まりのお題を書き直す (節「記録と案の係の案」が足される)。
   集まりの答えがもうあるときは断る (その年は「読まなかった」と残す)。
5. 家の代表が答える。係の案も、ほかの掟の案と同じに `votes` で賛成・反対を書く。
6. `step.py season`: 集まり (今までの `knowledge.settle_meeting`。大人の半分をこえる賛成で採用) のあと、係の案が **採用** か **取り下げ** かを残す。
   取り下げの案は、掟の表から外れる (status「取り下げ」。案は 1 回の集まりだけ)。採用の案は、ほかの掟と同じ (あとで大人の半分の反対で廃止もできる)。

## 3. 書きつけの形 (記録)

1 年に 1 行。番号は「記」と年 (例: 記273)。みな state から数えた事実 (出来事と日ごとの数。しまった年は archive/ から)。

| 欄 | 中身 |
|---|---|
| births / deaths / kid_deaths | 生まれた子 / 亡くなった人 / そのうち 15 歳より下 (出来事「生まれる」「死」) |
| store_min_winter | 冬のいちばん少ない日の村の蓄えの日数の目安 (日ごとの数の 蓄え ÷ (人数 × 大人 1 人の 1 日分)) |
| store_end | 年の終わりの村の蓄えの日数の目安 (同じ数え方) |
| famine | 蓄えが尽きた日 (出来事「蓄えが尽きる」) |
| disputes_new / disputes_settled | その年に起きたもめごと / そのうち収まったもの |
| laws_adopted | その年に採用された掟 (出来事「掟」) |
| left | 村を出た家 (出来事「去る」) |
| pop・adults・children・hungry・disputes_open・g5_stage・leader | 年の終わりの日の人数・おなかがすいた大人・残っているもめごと・G5 の段・まとめ役 (年の終わりに書いたときだけ) |

係の人は、書きつけに一言 (book、120 字まで) と、拾った困りごと (troubles、3 つまで) をそえる。数にないことは「聞いた」「見た」と分けて書くように、お題で頼む。

## 4. 案の形と、できないこと

- 係のお題の答え: `{"book": "...", "troubles": [...], "proposals": [{"text", "topic", "because", "why"}], "feeling": "..."}`。
- 案は 2 つまで。text は 120 字まで。topic は 蓄え / もめごと / 病と死 / 子 / 畑と仕事 / その他。
- **because (もとにした記録) が要る**: お題に出ている書きつけの番号 (記…)・掟の番号 (L…)・もめごとの番号 (M…) を 1 つ以上。
  なければ「根拠なし」として集まりに出さない (数には残す)。
- **係は命じない・集めない・取り立てない・罰を決めない**: 案には罰 (penalty)・取り立て (tax)・換算 (rate) の欄がない。
  係の案は、集まりが採用しても、文の決まり (掟) になるだけ。物を動かす仕組みは足さない。
- 集まりのお題の節 (「## いま」の前):「係は命じたり、物を集めたり取り立てたりしない。決めるのはこの集まり」と書き、去年の書きつけ・係の一言・困りごと・案 (番号・わけ・もと) を出す。

## 5. 集まりの決め方

- 今までの掟とまったく同じ (`knowledge.vote` と `knowledge.settle_meeting`): 答えた家の代表の票が家の大人みんなの票になり、見本でない家は手本の家の票をまねる。
  生きている大人の半分をこえる賛成で採用。
- 採否のほかに、その集まりで **答えた代表** の賛成・反対の数を残す (`vote_log` の、その日の行)。

## 6. 測るもの (くわしくは office_prereg.md)

亡くなった人 (子)・冬の蓄えの少なさ (ききん)・もめごとの数・係の案の数・採用の割合・採用した案のその後 (書きつけで、前の年 → 案の年)・決める段 (G5 の段・まとめ役・裁き・罰の掟・板に書いた掟・役の段) のうつりかわり。

## 7. ほかのファイルに足したつなぎ (みな「係がなければ何もしない」)

| ファイル | つなぎ |
|---|---|
| step.py `write_prompts` | 季節のお題に `office.apply` (係の案の節)。季節の段階で `office.write_prompt` (係のお題) |
| step.py `season` | `g7.apply_year` の前に `office.before_meeting`、あとに `office.after_meeting`。季節の終わりに `office.season_end` |
| step.py `who` / `status` | 係のお題を書いた歩だけ `OFFICE <係>` の行 (ASKLOG の前)。status に係の 1 行 |
| step.py のコマンド | `office` (係を置く)・`office_read` (係の答えを読む)。どちらも本物の村では state を読む前に断る |
| tools/society2_seasons_workflow.js | `OFFICE` の行があるときだけ、係の答え (1 回やり直す) と `office_read` を、集まりの答えより先に。写しの村だけ `records: false` で記録づくりを止められる |
| tools/year_report.py | g7.office があるときだけ、節「係の案・採否・その後」(確か・説・わかっていない に分ける) |

## 8. トークンと時間の見込み (【仮定】)

- 係のお題は 1 年に 1 通 (書きつけ 5 行・掟 20 本・もめごと 8 件・聞いた話・知らせ板。数千字で、家の代表のお題 (約 70 万字) よりずっと短い)。答えは数百字。
- ふえる呼び出し: 係 1 体 (代表と同じモデルの決め方) + 読む役 (haiku) 2 回。集まりのお題は 1 通あたり 1〜2 千字ふえる。
- 1 年に数万〜10 万トークンほど (村の 1 年は約 1,600 万トークン。1% より少ない)。時間は 1 年に数分 (お題の書き直しと app_data の書き出し)。

## 9. 開いた問い

- 集まりが係を選ぶ・やめさせる決まり (今は決まりで選ぶ)。
- 係の書く手間を仕事の日として数えるか。
- 係の案の「その後」は、1 つの村の前と後のくらべだけ。係のない写し (O0) と並べて読む (prereg)。
