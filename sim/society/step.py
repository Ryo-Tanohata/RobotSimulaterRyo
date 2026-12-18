"""社会シミュレーションを 1 段階ずつ進めるコマンド (スケジュール実行の Claude が使う)。

  python sim/society/step.py init [--seed 1]     新しい世界。0 日目の夜のお題を作る
  python sim/society/step.py status              今どの段階か (次に何をするか) を表示
  python sim/society/step.py day                 1 日を進める → 夕方のお題を作る
  python sim/society/step.py evening             夕方の答えを反映 (話す・分ける・食事・夜の危険) → 夜のお題を作る
  python sim/society/step.py night               夜の答えを反映 (知識・掟・明日の予定) → フェーズの判定 → アプリ用のデータを書き出す
  python sim/society/step.py resume              フェーズが進んで一時停止しているのを解く (本人が評価したあと)
  python sim/society/step.py resume --push "<本人の言葉>" [--levers food,ws,coal,ws2,house]  2026-11-16: G15 の相談 (198年60日目 = 23819 日目から) で止まっているときだけ、止まりを解いて
                                                 作る側の反実仮想の後押しを始める (印 g7.g15.push。村の人のお題には出さない。docs/society_phase/G15_push.md)
  python sim/society/step.py resume --unpush "<本人の言葉>" --years 3  2026-11-17: G15 の入口 (HOLD entrance) で、後押しをしているときだけ (1 回だけ)、
                                                 後押しを止めて (push.ended)、印 g7.g15.after を書き、止まりを解いて G15 のまま村の人だけで N 年回す。
                                                 最後の年の終わりに HOLD consult で止まる (村の人のお題には出さない。docs/society_phase/G15_push.md 7.)
  python sim/society/step.py resume --i4 "<本人の言葉>"  2026-11-21: S4 のあと (26999 日目から。S4 の相談で止まっているか、止まりのないとき。1 回だけ)、
                                                 印 g7.i4 を書いて Society 4.0 フェーズ 1 (読み書きと知らせ板) を始め、S4 を閉じ (g7.s4.closed)、止まりを解き、
                                                 この歩のお題を書き直す (答えがまだないときだけ。docs/society_phase/I4_design.md)
  python sim/society/step.py resume --p4 "<本人の言葉>"  2026-11-21: i4 のあと (27839 日目から。I4 の相談で止まっているか、止まりのないとき。1 回だけ)、
                                                 印 g7.p4 を書いて Society 3.0 フェーズ 4 (頼み書きと町) を始め、i4 の相談を閉じ (g7.i4.closed)、止まりを解き、
                                                 この歩のお題を書き直す (答えがまだないときだけ。docs/society_phase/P4_design.md)
  python sim/society/step.py resume --p4fix "<本人の言葉>"  2026-11-21: P4 の相談 (HOLD consult。28079 日目から) で、頼み書きの直し 1 (燃える石 100 kg から・板 5 束から・
                                                 家のまき集めを燃える石の kg で見せる) を、この日のお題から使う (印 g7.p4.fix1。お題を書き直す。P4_design.md 9.)
  python sim/society/step.py resume --t5 "<本人の言葉>"  2026-11-22: p4 のあと (28319 日目から。P4 の相談で止まっているか、止まりのないとき。1 回だけ)、
                                                 印 g7.t5 を書いて Society 3.0 フェーズ 5 (川下の町と鉄の道具) を始め、P4 の相談を閉じ (g7.p4.closed)、川下の町の頼みを板に出し、
                                                 止まりを解き、この歩のお題を書き直す (答えがまだないときだけ。docs/society_phase/T5_design.md)
  python sim/society/step.py resume --t5fix "<本人の言葉>"  2026-11-22: T5 の相談 (HOLD consult。28679 日目から) で、町の払いの直し 1 (鎌から子の病の手当て
                                                 (子の薬と手当ての書きつけ) に) を、この日のお題から使う (印 g7.t5.fix1。お題を書き直す。T5_design.md 7.)
  python sim/society/step.py resume --d1 "<本人の言葉>" [--d1scen S2|S1]  2026-11-22: T5 の相談 (HOLD consult。29039 日目から。1 回だけ) で、人口の決まりの直し 1
                                                 (案 A: 大人の死と生まれる見込みを昔の村に近づける) を書き (印 g7.d1。書かなければ筋 S2)、T5 の入口と相談を閉じ (g7.t5.closed)、
                                                 止まりを解き、この歩のお題を書き直す (答えがまだないときだけ。中身は変わらない。docs/society_phase/A_design.md)
  python sim/society/step.py resume --d1fix "<本人の言葉>"  2026-11-23: D1 の相談 (HOLD consult。29399 日目から。1 回だけ) で、人口の決まりの相談の直し 1
                                                 (d1・d4 の「2 年つづけて線の外」は 5 年まとめがそろう 246年の終わりから見る) を書き (印 g7.d1.fix1)、止まりを解き、
                                                 この歩のお題を書き直す (答えがまだないときだけ。中身は変わらない。docs/society_phase/A_check.md 9.)
  python sim/society/step.py resume --d1info "<本人の言葉>"  2026-11-23: D1 の相談 (HOLD consult。29879 日目から。1 回だけ) で、蓄えの知らせ 1
                                                 (お題の村のようすに、年の終わりの蓄えのうつりかわりと夏の刈り入れの倍を 1 行) を書き (印 g7.d1.info1)、止まりを解き、
                                                 この歩のお題を書き直す (答えがまだないときだけ。その 1 行がふえる。docs/society_phase/A_check.md 10.)
  python sim/society/step.py resume --s4fix "<本人の言葉>"  2026-11-20 (s4-b): S4 の相談 (26519 日目から) で、町の家を選ばないわけを調べた直しを、この日のお題から使う (印 g7.s4.fix。お題を書き直す)
  python sim/society/step.py resume --s4ask "<本人の言葉>"  2026-11-20 (s4-c): S4 の相談 (26639 日目から。年の集まり) で、年の集まりのお題の上のほうで家ごとに町の家を聞く節を、この日のお題から 3 年 (印 g7.s4.ask。お題を書き直す)
  python sim/society/step.py resume --s4 "<本人の言葉>"  2026-11-20: S3 のあと (25919 日目から。S3 の相談・入口か、止まりのないとき。1 回だけ)、
                                                 印 g7.s4 を書いて Society 4.0 (分業と町) を始め、止まりを解き、この歩のお題を書き直す (docs/society_phase/S4_design.md)
  python sim/society/step.py resume --s3 "<本人の言葉>" [--parts a,b,c,d]  2026-11-17: 後押しなしの確かめが終わって HOLD consult で止まっているときだけ (1 回だけ)、
                                                 印 g7.s3 を書いて Society 3.0 (案 A) を始め、止まりを解き、この歩のお題を書き直す (村の人のお題には印も言葉も出さない。
                                                 docs/society_phase/S3_design.md)
  python sim/society/step.py ask_why [on|off]    季節のお題で、主な仕事にした理由を一言たずねる (off でやめる。理由は世界の計算には使わない)
  python sim/society/step.py next_part [--fill F] 部の終わり (か次の G を待つ) で止まっているときだけ、次の部 (次の G) に入る (本人と決めてから 1 回だけ。
                                                 G7 なら F は地域の人数を K の何割にするか。書かなければ 0 = 今のまま、集落を置かない)
  python sim/society/step.py next_part --closed-by-decision "<本人の言葉>" [--fill F]
                                                 G6 を、町の条件がそろわないまま本人の決めで閉じたとき (2026-10-17) に、G7 に入る。
                                                 閉じたことを出来事「フェーズ」と g6.closed に残してから入る (止まっていなくてよい。G6 のときだけ)
                                                 G7 から G8 (g7.closed)、G8 から G9 (2026-10-29。g7.closed8。重い押しを切り、G9 の仕組みを入れる) も同じ形。
                                                 G9 から G10 (2026-11-04。g7.closed9。第 5 部もここで終わる。G10 の仕組みを入れ、黒い金属と音の字の札を入る日に開く) も同じ形。
                                                 本人の言葉は、打つときに書く (docs/society_phase/G10_design.md 0.・HANDOFF.md)
                                                 G10 から G11 (2026-11-05。g7.closed10。部は終わらない。印のかたまり・市の日の仕組みを入れる。docs/society_phase/G11_design.md 0.)
                                                 G11 から G12 (2026-11-10。g7.closed11。部は終わらない。倉の約束・倉から助ける・帳の仕組みを入れる。docs/society_phase/G12_design.md 0.)
                                                 G12 から G13 (2026-11-12。G12 は 3 つの条件がそろって第 6 部が終わり HOLD part_end。--closed-by-decision なしで打つ。
                                                 g7.closed12 に閉じた記録。粉ひき・水の道・水の輪・約束の働き手の仕組みを入れる。docs/society_phase/G13_design.md 0.)
                                                 G13 から G14 (2026-11-14。G13 は 3 つの条件がそろって HOLD wait。--closed-by-decision なしで打つ。部は 7 のまま。
                                                 g7.closed13 に閉じた記録。市へ運ぶ・書きつけ・仲間の仕組みと病の札を入れる。docs/society_phase/G14_design.md 0.)
                                                 G14 を閉じる (2026-11-14。G14 の相談 = HOLD consult で止まっているときだけ。g7.closed14 に閉じた記録。
                                                 次の G はないので、第 7 部の終わり HOLD part_end で止まる。docs/society_phase/G14_design.md 14.)
  python sim/society/step.py heavy on             G8 の続き「重い押し」を入れる (2026-10-25 本人の決め。docs/society_phase/G8_heavy_design.md。G8 のときだけ。
                                                 入れたら消さない)。強い集落の村への求めを「村の去年の刈り入れの 2 割」にする。年の集まりの歩で、
                                                 まだ答えがなければ、その日に「増やせ」の求めを出して、お題を書き直す (ほかの日なら、次の年の終わりに出す)
  python sim/society/step.py far_rate 0.5         G9 の遠くの町の運ぶ人の 1 年の見込み (重み。はじめ 0.1) を、今日から 0.5 にする (2026-10-29 本人の決め「来る見込みを 5 割に」。
                                                 G9 のときだけ。同じ重みなら何も変えない)。g7.g9.far_rate と出来事「目盛り」(村は見ない) に残す。年の終わりの日に
                                                 次の年の便りをもう引いていれば、差の分だけ遠くの商人を引き足す (別の乱数の列)。お題は変わらない
  python sim/society/step.py exp3 A2 [--note "<わけ>"]  論文 2・実験 3 (2026-10-30。docs/research/humanity/paper2_exp3_prereg.md): 写しの村 (SOC_DATA=…) だけで、
                                                 季節の集まりのお題に「あなたの家の暮らし」(A1・A2) と「村のまわりの様子」(A2) の節を足す組を残す
                                                 (g7.exp3。A0 はくらべる組で、お題は今のまま)。本物の村では断る。世界・乱数・出来事は変えない。
                                                 まだ答えがなければ、今の歩のお題を書き直す。1 回の走りの中では組を変えない
  python sim/society/step.py exp4 B0 [--note "<わけ>"]  論文 2・実験 4 (2026-10-31。docs/research/humanity/paper2_exp4_prereg.md): 写しの村 (SOC_DATA=…) だけで、
                                                 ひどく空腹の人がよその家の倉から自動で取る決まりを止め、家の倉が 30 日分より少ない家の大人に、取るか
                                                 (取らない / 村の蓄え / よその家の倉) を答えで選ばせる組を残す (g7.exp4。B1 は実験 3 の A1 の暮らしの節も足す)。
                                                 本物の村と実験 3 の写しでは断る。まだ答えがなければ、今の歩のお題を書き直す。1 回の走りの中では組を変えない
  python sim/society/step.py office [on] [--note "<わけ>"]  2026-11-28 記録と案の係 (docs/society_phase/office_design.md): 写しの村 (SOC_DATA=…) だけで、
                                                 読み書きできる大人 1 人を係にし (g7.office)、年の終わりの集まりの歩なら係のお題を書く。本物の村では state を読む前に断る。入れたら外さない
  python sim/society/step.py office_read          係の答えを読み、案を掟の案に入れて、この歩の集まりのお題を書き直す (集まりの答えがまだないときだけ。写しの村だけ)
  python sim/society/step.py refresh_prompts --why "<わけ>"  2026-11-05 (G10 の直し。docs/society_phase/G10_stall.md 7.): 集まりの歩で、まだだれも答えていないときだけ、
                                                 その日のお題 (季節・気持ち・まわりの集落) を今のコードで書き直す。日は進めない。出来事「区切り」(村の人には見せない) にわけを残し、
                                                 G10 の直しの日 (g10.G10_FIX_FROM) からは、黒い金属を作れる人・札を試している人の家を答える家に足す (g7.g10_sample_add)。
                                                 アプリのデータと記録も作り直す
  python sim/society/step.py slim_app --why "<わけ>"  2026-11-05 (docs/society_phase/data_size_plan.md 案 A): APP_SLIM_FROM の日の歩で、まだだれも答えていないときだけ、
                                                 app_data.json を軽い形 (信頼の表の 0 を外す) で今から書き直す。印 (state の app_slim) を残し、アプリのデータと記録を作り直す。
                                                 お題・日・世界は変えない (APP_SLIM_FROM より後の日は、印がなくてもいつも軽い形)
  python sim/society/step.py slim_trust --why "<わけ>"  2026-11-06 (docs/society_phase/state_size_plan.md 案 A): TRUST_SPARSE_FROM の日 (年の集まり) の歩で、まだだれも答えていないときだけ、
                                                 state.json の信頼の表 (people[].trust) から 0 を外し、印 (state の trust_sparse) を残す。そのあとは 0 を足さない (ない名前 = 0.0)。
                                                 お題・日・世界は変えない (お題の「仲間への信頼」は前と 1 文字も同じ)。アプリのデータと記録も作り直す (同じになる)
  python sim/society/step.py slim_prompts         2026-12-01 (本人の決め「1 年の走りを安くする」。docs/society_phase/slim_prompts.md): G7 からの集まりのお題の長い並び
                                                 (村の大人みな・子みな・畑の 1 枚ずつ・家ごとの住まいと持ち物・年の名前みな・字の読める人みな など) を、代表 1 人に要る分
                                                 (自分の家は全部・村は数とまとめ) にする印 g7.slim に日を残す。入れたら外さない。世界・乱数・答えの読み方は変えない。
                                                 すでに書いたお題は変わらないので、step.py refresh_prompts --why "..." で書き直す
  python sim/society/step.py who                 ワークフローのための、読むだけの状態の行 (DAY・PHASE・HOLD・MODE・MEET・NAMES・FEEL・COUNCIL・ASKLOG)

お題は data/prompts/日/段階/名前.md、答えは data/answers/日/段階/名前.json に置く。
段階は state.json の phase に記録するので、途中で止まっても続きから再開できる。
フェーズ (狩猟採集 → 農耕、docs/society_phase_plan.md) が進むと state.json の hold が立ち、day は進まなくなる。
環境変数 SOC_DATA でデータの置き場所を変えられる (試験用)。
古い年の記録 (出来事など) は data/archive/ の年ごとのファイルにしまう (2026-10-10。archive.py。1 回だけの移行 tools/archive_records.py のあと、
季節の終わりに 1 年分ずつ。SOC_ARCHIVE=0 で止められる)。
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import archive  # noqa: E402
import characters  # noqa: E402
import era2  # noqa: E402
import exp3  # noqa: E402
import exp4  # noqa: E402
import knowledge  # noqa: E402
import office  # noqa: E402  (記録と案の係。写しの村で g7.office があるときだけ働く。なければ、どの関数も何もしない)
import phase  # noqa: E402
import resume  # noqa: E402
import world  # noqa: E402

import hashlib  # noqa: E402
import os  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402

try:
    import records  # noqa: E402  (ダッシュボードの内側の記録。読むだけで、世界の進み方には使わない)
except Exception as _ex:  # 記録の仕組みがこわれていても、季節は進める
    records = None
    print(f"記録: 記録の仕組みを読めなかった ({type(_ex).__name__}: {_ex})")

DATA = Path(os.environ["SOC_DATA"]) if os.environ.get("SOC_DATA") else Path(__file__).parent / "data"
STATE = DATA / "state.json"
RECORDS_ON = os.environ.get("SOC_RECORDS", "1") != "0"  # 0 なら記録を作らない (試し用)
RECORDS_FAILED = []  # この歩で記録 (控え・作り直し) に失敗したわけ。歩の終わりに「RECORDS failed」の 1 行と終わりのコード 6 で知らせる (_records_exit)
ARCHIVE_ON = os.environ.get("SOC_ARCHIVE", "1") != "0"  # 0 なら古い年をしまわない (試し用)


def load():
    return json.loads(STATE.read_text(encoding="utf-8"))


def save(state):
    DATA.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def _snap(state, before, first):
    """季節のあとの控え (records/snapshots.jsonl の 1 行。docs/dashboard_records_spec.md 2.)。state は読むだけ。失敗しても季節は進んだまま"""
    try:  # 書きとめを空にするのも、この中で (失敗で、保存の前に止まらないように)
        notes = era2.take_notes() if hasattr(era2, "take_notes") else None
        if not RECORDS_ON:
            return None
        return records.snapshot(state, meeting_first=before, event_first=first, notes=notes)
    except Exception as ex:  # 記録の失敗で、世界を止めない
        print(f"記録: 季節の終わりの控えを作れなかった ({type(ex).__name__}: {ex})")
        RECORDS_FAILED.append("snapshot")
        return None


def _records(snap):
    """控えを 1 行足して、記録を作り直す (保存のあと。別のプロセスで動かすので state にさわれない。失敗しても季節は進んだまま。終わりのコードも変えない)"""
    if not RECORDS_ON:
        return
    try:
        if snap:
            records.append_snapshot(DATA, snap)
        sys.stdout.flush()  # 表示の順を保つ (別のプロセスの表示より前に)
        r = subprocess.run([sys.executable, str(Path(__file__).parent / "tools" / "build_records.py"), "--data", str(DATA), "--quiet"],
                           timeout=900)
        if r.returncode:
            print(f"記録: 記録を作れなかった (終わりのコード {r.returncode})。python3 sim/society/tools/build_records.py で作り直せる")
            RECORDS_FAILED.append(f"build {r.returncode}")
    except Exception as ex:
        print(f"記録: 記録を作れなかった ({type(ex).__name__}: {ex})。python3 sim/society/tools/build_records.py で作り直せる")
        RECORDS_FAILED.append(type(ex).__name__)


def _records_exit():
    """記録に失敗していたら、機械用の 1 行「RECORDS failed …」を行の頭から出して、終わりのコード 6 で終わる (世界は進んで保存したまま)。
    2026-10-22: 前は表示だけで終わりのコードが 0 のままだったので、ワークフロー (tools/society2_seasons_workflow.js) が古い記録のままコミットして進んでいた"""
    if RECORDS_FAILED:
        print("RECORDS failed " + " ".join(x.replace(" ", "_") for x in RECORDS_FAILED))
        sys.exit(6)


def _archive(state):
    """年が変わっていれば、古い年の記録を data/archive/ の年ごとのファイルに移す (保存の前。1 回だけの移行のあと ("archive" がある) だけ。
    失敗しても季節は進んだまま。state はしまう前のまま)"""
    if not ARCHIVE_ON or "archive" not in state:
        return
    try:
        ys = archive.move(state, DATA)
        if ys:
            print(f"記録: {ys[0]}年" + (f"〜{ys[-1]}年" if len(ys) > 1 else "") + f"の記録を {DATA.name}/{archive.DIR}/ にしまった")
        h, n = archive.slim(state, DATA)  # 2026-11-26: 亡くなった人の聞いた話と、しまった年の話の中身も出す (archive.slim)
        if h or n:
            print(f"記録: 亡くなった人・村を出た人 {h} 人の聞いた話と、しまった年の話 {n} 件の中身を {DATA.name}/{archive.DIR}/ に出した")
    except Exception as ex:  # しまえなくても、世界を止めない
        print(f"記録: 古い年をしまえなかった ({type(ex).__name__}: {ex})。state.json はしまう前のまま")
    try:  # 2026-12-18: 病がはやる年の控え (state は読むだけ)
        if archive.note_sick(state, DATA):
            print(f"記録: 病がはやる年の控えを {DATA.name}/{archive.DIR}/{archive.SICK_FILE} に足した")
    except Exception as ex:
        print(f"記録: 病の年の控えを書けなかった ({type(ex).__name__}: {ex})")


def _hold_text(state):
    """一時停止のわけ: (HOLD の言葉, 人が読む文)。止まっていなければ (None, "")。G6 は g6.end、G7 からは e2.g7.hold を見る (era2.hold_why)"""
    if not state.get("era2"):
        return ("phase", f"フェーズ {state.get('era')} に進んだので評価待ち (再開は resume)") if state.get("hold") else (None, "")
    return era2.hold_why(state)


def _g12_lines(state, i):
    """G12 (2026-11-10) の行: 条件と F・約束と助けと帳・道の見張り (選べた人の名前も)・報告 (止めない)"""
    import g12  # noqa: E402
    G = state["era2"]["g7"]["g12"]
    out = [f"G12 / 条件: 倉の約束の輪 {_yd(i['g12_c1_day']) if i['g12_c1_day'] is not None else 'まだ'} (約束 {i['g12_pacts']}・この年 約束どおり出した {i['g12_paid']}・"
           f"届いた年 {i['g12_c1_years']}) / 倉から地域を養う {_yd(i['g12_c2_day']) if i['g12_c2_day'] is not None else 'まだ'} (この年 {i['g12_relief_settlements']} 集落・"
           f"{i['g12_relief_amount']} つかみ分。まだ出せる {i['g12_cap_left']}) / 人と倉の帳 {_yd(i['g12_c3_day']) if i['g12_c3_day'] is not None else 'まだ'} "
           f"(この年 {i['g12_census_houses']} 家{'・そろった' if i['g12_census_done'] else ''}・読める大人 {i['g12_readers']}) / F {'・'.join(sorted(G['reached'])) or 'まだ'} / "
           f"刈り手 {i['g12_hands_days']} 人日 / 都の大きさ {round(i['g12_city'] * 100)}% / できなかった {i['g12_fails']} 回"]
    pw = G.get("path") or {}
    if pw:
        y, row = max(pw.items(), key=lambda kv: int(kv[0]))
        who = "・".join(f"{k} {'・'.join(v[:4])}" for k, v in sorted((row.get("who") or {}).items()))
        out.append(f"G12 / 道の見張り ({y}年): 集まり {row['meetings']} 回。選べた答える人 (のべ) 条件 1 {row['c1']}・条件 2 {row['c2']}"
                   + ("" if row.get("need2") else " (苦しい村がない)") + f"・条件 3 {row['c3']}・選んだ {row['chose']}・できなかった {row.get('failed', 0)}"
                   + (f" ({who})" if who else ""))
    out += [f"G12 / 報告: {t}" for t in g12.report_lines(state)]
    return out


def _g13_lines(state, i):
    """G13 (2026-11-12) の行: 条件と F・水の輪と水の道と約束の分・道の見張り (選べた人の名前も)・報告 (止めない)"""
    import g13  # noqa: E402
    G = state["era2"]["g7"]["g13"]
    out = [f"G13 / 条件: 水の力の粉ひき {_yd(i['g13_c1_day']) if i['g13_c1_day'] is not None else 'まだ'} (水の輪 {i['g13_mills']}・回っている {i['g13_mills_running']}・"
           f"この年 回った {i['g13_mill_days']} 日・粉の {round(i['g13_mill_share'] * 100)}%・試す進み {i['g13_try']}{'・できる' if i['g13_mill_ready'] else ''}・"
           f"札を知る大人 {i['g13_knowers']}) / 水の来る畑 {_yd(i['g13_c2_day']) if i['g13_c2_day'] is not None else 'まだ'} (水の来る畑 {i['g13_canal_cap']} つかみ分・"
           f"この年の秋 {round(i['g13_water_frac'] * 100)}%・半分の年 {i['g13_c2_years']}) / 務め {_yd(i['g13_c3_day']) if i['g13_c3_day'] is not None else 'まだ'} "
           f"(この年 出した {i['g13_paid']} / {i['g13_settlements']} 集落・半分以上の年 {i['g13_c3_years']}) / F {'・'.join(sorted(G['reached'])) or 'まだ'} / "
           f"粉ひき {i['g13_grind_hours']} 時間 / できなかった {i['g13_fails']} 回"]
    pw = G.get("path") or {}
    if pw:
        y, row = max(pw.items(), key=lambda kv: int(kv[0]))
        who = "・".join(f"{k} {'・'.join(v[:4])}" for k, v in sorted((row.get("who") or {}).items()))
        out.append(f"G13 / 道の見張り ({y}年): 集まり {row['meetings']} 回。選べた答える人 (のべ) 条件 1 {row['c1']}・条件 2 {row['c2']}・条件 3 {row['c3']}・"
                   f"選んだ {row['chose']}・できなかった {row.get('failed', 0)}・札を知る大人 {row.get('knowers', 0)}" + (f" ({who})" if who else ""))
    out += [f"G13 / 報告: {t}" for t in g13.report_lines(state)]
    return out


def _g14_lines(state, i):
    """G14 (2026-11-14) の行: 条件と F・町の家と市と書きつけと仲間・道の見張り (選べた人の名前も)・報告 (止めない)"""
    import g14  # noqa: E402
    G = state["era2"]["g7"]["g14"]
    out = [f"G14 / 条件: 町の家 {_yd(i['g14_c1_day']) if i['g14_c1_day'] is not None else 'まだ'} (町の家 {i['g14_town_houses']}・{i['g14_town_people']} 人・"
           f"地域の {round(i['g14_town_share'] * 100, 1)}%・1 割の年 {i['g14_c1_years']}) / 書きつけ {_yd(i['g14_c2_day']) if i['g14_c2_day'] is not None else 'まだ'} "
           f"(まだ払われていない {i['g14_notes']}・この年 払った {i['g14_notes_paid']} 集落・3 集落の年 {i['g14_c2_years']}) / 仲間 "
           f"{_yd(i['g14_c3_day']) if i['g14_c3_day'] is not None else 'まだ'} (仲間 {i['g14_guilds']}・続いた年 {i['g14_c3_years']}) / "
           f"F {'・'.join(sorted(G['reached'])) or 'まだ'} / 市へ運ぶ この年 {i['g14_market_trips']} 回・草の種 {i['g14_market_grain']} / 読める大人 {i['g14_readers']} / "
           f"できなかった {i['g14_fails']} 回"]
    pw = G.get("path") or {}
    if pw:
        y, row = max(pw.items(), key=lambda kv: int(kv[0]))
        who = "・".join(f"{k} {'・'.join(v[:4])}" for k, v in sorted((row.get("who") or {}).items()))
        out.append(f"G14 / 道の見張り ({y}年): 集まり {row['meetings']} 回。選べた答える人 (のべ) 条件 1 {row['c1']}・条件 2 {row['c2']}・条件 3 {row['c3']}・"
                   f"選んだ {row['chose']}・できなかった {row.get('failed', 0)}・読める大人 {row.get('readers', 0)}" + (f" ({who})" if who else ""))
    tw = G["town"].get(str(state["day"] // era2.YEAR)) or G["town"].get(str(state["day"] // era2.YEAR - 1))
    if tw:
        out.append(f"G14 / 町の家 ({'答えた家 ' + '・'.join(tw['answered']) if tw['answered'] else '答えた家 なし'} / "
                   f"{'写って動いた家 ' + '・'.join(tw['copied']) if tw['copied'] else '写って動いた家 なし'})")
    out += [f"G14 / 報告: {t}" for t in g14.report_lines(state)]
    import g7  # noqa: E402
    out += [f"G14 / {t}" for t in g7.gpath_lines(state)]  # 第 8 部の前の直し 3 (g7.fix8 のあとだけ記録がある)
    return out


def _g15_lines(state, i):
    """G15 (2026-11-15) の行: 入口の 5 つと F・作業場と燃える石と板・道の見張り (選べた人・選んだ人の名前も)・新しい人・写しの記録・報告 (止めない)"""
    import g7  # noqa: E402
    import g15  # noqa: E402
    G = state["era2"]["g7"]["g15"]
    n, ok = g15.entrance_count(state)
    out = [f"G15 / 入口: " + " / ".join(f"{k} {g15.ES[k]} {_yd(i[f'g15_{k}_day']) if i.get(f'g15_{k}_day') is not None else 'まだ'}" for k in g15.ES)
           + f" / 届いた {n} (3 つ以上でそのうち 1 つが e1 か e3 なら入口) / F {'・'.join(sorted(G['reached'])) or 'まだ'}"]
    out.append(f"G15 / 作業場と燃える石: 作業場 {i['g15_ws']} (作っている途中 {i['g15_ws_building']}・{'・'.join(f'{k} {v['tool']}' for k, v in sorted(G['ws'].items())) or 'なし'})・"
               f"8 人の日 (前の年) {i['g15_big_days']}・続いた年 {i['g15_e3_years']} / 燃える石 {'置いた' if G['coal']['placed'] else '置かない'}: 火と力の {round(i['g15_coal_share'] * 100, 1)}%・"
               f"石のかまどの家 {i['g15_stoves']}・倉 {i['g15_coal_stock']} kg / 板 {i['g15_planks']} 束 / 1 人 1 日 {i['g15_kcal_pc']} kcal / 1 人あたりの作ったもの {i['g15_output_pc']} "
               f"(上がった年 {i['g15_e4_rises']}) / 地域の食べ物の仕事 {round(i['g15_region_food'] * 100, 1)}% / 読める大人 {i['g15_readers']}・腕のある人 {i['g15_smiths']} / できなかった {i['g15_fails']} 回")
    pw = G.get("path") or {}
    if pw:
        y, row = max(pw.items(), key=lambda kv: int(kv[0]))
        who = "・".join(f"{k} {'・'.join(v[:4])}" for k, v in sorted((row.get("who") or {}).items()))
        out.append(f"G15 / 道の見張り ({y}年): 集まり {row['meetings']} 回。選べた答える人 (のべ) e1 {row.get('e1', 0)}・e3 {row.get('e3', 0)}・選んだ {row['chose']} "
                   f"({'・'.join(row.get('chose_who') or []) or 'なし'})・workshop を書いた {row.get('ws_written', 0)} (例と同じ {row.get('same_ex', 0)})・"
                   f"できなかった {row.get('failed', 0)}・読める大人 {row.get('readers', 0)}" + (f" ({who})" if who else ""))
    nc = G.get("newcomer")
    if nc:
        last = max(nc["years"].items(), key=lambda kv: int(kv[0])) if nc["years"] else None
        out.append(f"G15 / 作る側が入れた人: {nc['name']} ({nc['household']}。{_yd(nc['day'])}から。答えるモデル {nc['model']})"
                   + (f" / {last[0]}年: 自分の家 {'・'.join(f'{k} {v}' for k, v in last[1]['own'].items()) or 'G の仕事なし'}・写って動いた家 {len(last[1]['copied'])}"
                      f" ({'・'.join(last[1]['followers'][:4]) or '手本にした家なし'})" if last else ""))
    out += [f"G15 / {t}" for t in g7.gpath_lines(state)]
    out += [f"G15 / 作る側の後押し: {t}" for t in g15.push_lines(state)]
    out += [f"G15 / 後押しなしの確かめ: {t}" for t in g15.after_lines(state)]
    if "s3" in state["era2"]["g7"]:  # 2026-11-17: Society 3.0 (印 g7.s3 のあとだけ)
        import s3  # noqa: E402
        out += [f"S3 / {t}" for t in s3.lines(state)]
    if "s4" in state["era2"]["g7"]:  # 2026-11-20: Society 4.0 (印 g7.s4 のあとだけ)
        import s4  # noqa: E402
        out += [f"S4 / {t}" for t in s4.lines(state)]
    if "i4" in state["era2"]["g7"]:  # 2026-11-21: Society 4.0 フェーズ 1 (印 g7.i4 のあとだけ)
        import i4  # noqa: E402
        out += [f"I4 / {t}" for t in i4.lines(state)]
    if "p4" in state["era2"]["g7"]:  # 2026-11-21: Society 3.0 フェーズ 4 (印 g7.p4 のあとだけ)
        import p4  # noqa: E402
        out += [f"P4 / {t}" for t in p4.lines(state)]
    if "t5" in state["era2"]["g7"]:  # 2026-11-22: Society 3.0 フェーズ 5 (印 g7.t5 のあとだけ)
        import t5  # noqa: E402
        out += [f"T5 / {t}" for t in t5.lines(state)]
    if "bard" in state["era2"]["g7"]:  # 2026-12-16: 吟遊詩人 (印 g7.bard のあとだけ。bard.py)
        import bard  # noqa: E402
        out += [f"語り / {t}" for t in bard.lines(state)]
    if "d1" in state["era2"]["g7"]:  # 2026-11-22: 人口の決まりの直し 1 (印 g7.d1 のあとだけ)
        import d1  # noqa: E402
        out += [f"D1 / {t}" for t in d1.lines(state)]
    out += [f"G15 / 報告: {t}" for t in g15.report_lines(state)]
    return out


def _next_part_refusal(state, fill, closed=None, decided=None):
    """next_part ができないわけ (できるなら None)。docs/society_phase/G7_design.md 4.E.1 の 1。
    closed: G6 を本人の決めで閉じたときの本人の言葉 (このときは止まっていなくてよい。G6 で、町がそろっていないときだけ)"""
    if not state.get("era2") or state["phase"] != "season":
        return f"段階が season でない (今は {state['phase']})"
    if closed is not None:
        if not closed.strip():
            return "--closed-by-decision に本人の言葉がない"
        g7s = (state["era2"].get("g7") or {})
        if state.get("era") == "G14":  # 2026-11-14: G14 は相談 (HOLD consult) で止まっているときだけ、本人の決めで閉じて第 7 部を終える (次の G はない。G14_design.md 14.)
            if "g14" not in g7s:
                return "G14 の仕組みがない"
            if g7s.get("closed14") or "G14" in (g7s.get("ends") or {}):
                return "G14 はもう閉じている (第 7 部はもう終わっている)"
            code, why = _hold_text(state)
            if code != "consult":
                return f"G14 を本人の決めで閉じるのは、G14 の相談 (HOLD consult) で止まっているときだけ (今は {'HOLD ' + code if code else '止まっていない'})"
            have = [f.name for kind in ("season", "feeling", "council") for f in sorted(pdir(state, kind, "answers").glob("*.json"))]
            if have:
                return f"{state['day']} 日目の答えがもうある ({len(have)} 通)"
            if fill is not None:
                return "--fill は G7 に入るときだけ"
            return None
        if not ((state.get("era") == "G6" and not g7s) or (state.get("era") in ("G7", "G8", "G9", "G10", "G11") and g7s)):  # 2026-10-25: G7 から G8 も。2026-10-29: G8 から G9 も。2026-11-04: G9 から G10 も。2026-11-05: G10 から G11 も。2026-11-10: G11 から G12 も
            return f"本人の決めで閉じて入れるのは G6 から G7、G7 から G8、G8 から G9、G9 から G10、G10 から G11、G11 から G12 だけ (G14 は相談で止まっているときに閉じて第 7 部を終える) (今は {state.get('era')})"
        if state.get("hold"):
            return "一時停止している (部の終わりなら --closed-by-decision なしの next_part で入る)"
        if state["era"] == "G6" and ((state["era2"].get("g6") or {}).get("end") or (state["era2"].get("g6") or {}).get("closed")):
            return "G6 はもう閉じている"
        if state["era"] == "G7" and (g7s.get("closed") or g7s.get("ends")):
            return "G7 はもう閉じている"
        if state["era"] == "G8" and (g7s.get("closed8") or "G8" in (g7s.get("ends") or {})):
            return "G8 はもう閉じている"
        if state["era"] == "G9" and (g7s.get("closed9") or "G9" in (g7s.get("ends") or {}) or "g9" not in g7s):
            return "G9 はもう閉じている (か、G9 の仕組みがない)"
        if state["era"] == "G10" and (g7s.get("closed10") or "G10" in (g7s.get("ends") or {}) or "g10" not in g7s):
            return "G10 はもう閉じている (か、G10 の仕組みがない)"
        if state["era"] == "G11" and (g7s.get("closed11") or "G11" in (g7s.get("ends") or {}) or "g11" not in g7s):
            return "G11 はもう閉じている (か、G11 の仕組みがない)"
    elif not state.get("hold"):
        return "一時停止していない"
    code, why = _hold_text(state)
    if code == "entrance":
        return "工業の入口では、次の部には進まない (Society 2.0 のまとめと、その先を本人と相談する)"
    if code not in ("part_end", "wait") and closed is None:
        return f"部の終わりか次の G を待つで止まっていない ({why})"
    if state.get("era") == "G14" and closed is None:  # 2026-11-15: 第 7 部の終わりから G15 (第 8 部) に入るのは、本人の決めのしるし (--decided) があるときだけ (G15_design.md 12. の 1)
        if not (decided or "").strip():
            return 'G15 (第 8 部) に入るのは、本人の決めのしるし (--decided "<本人の言葉>") があるときだけ'
        if not (state["era2"].get("g7") or {}).get("closed14"):
            return "G14 を閉じた記録 (g7.closed14) がない"
    elif decided is not None:
        return "--decided は G14 の終わりから G15 に入るときだけ"
    i = era2.ORDER2.index(state["era"])
    if i + 1 >= len(era2.ORDER2):
        return f"次の G ({state['era']} の次) のコードがまだない"
    nxt = era2.ORDER2[i + 1]
    have = [f.name for kind in ("season", "feeling") for f in sorted(pdir(state, kind, "answers").glob("*.json"))]
    if have:
        return f"{state['day']} 日目の答えがもうある ({len(have)} 通。前の部のお題への答え)"
    if fill is not None and nxt != "G7":
        return "--fill は G7 に入るときだけ"
    if fill is not None and not 0 <= fill <= 0.9:
        return f"--fill は 0 から 0.9 まで (今 {fill})"
    if nxt == "G7":
        import g7  # noqa: E402
        return g7.can_enter(state)
    return None


def _refresh_refusal(state, why):
    """refresh_prompts ができないわけ (できるなら None): わけがある・G7 からの集まりの歩・止まっていない・その日の答えがまだない"""
    if not (why or "").strip():
        return '--why "<わけ>" がない'
    if not state.get("era2") or state["phase"] != "season" or "g7" not in state["era2"]:
        return "G7 からの季節の段階でない"
    if not state["era2"]["g7"].get("ask"):
        return "この歩は集まらない (お題がない)"
    if state.get("hold"):
        return "一時停止している"
    have = [f.name for kind in ("season", "feeling", "council") for f in sorted(pdir(state, kind, "answers").glob("*.json"))]
    if have:
        return f"{state['day']} 日目の答えがもうある ({len(have)} 通)"
    return None


def region_dist(o):
    import region  # noqa: E402
    return region.dist(tuple(o["cell"]), region.VILLAGE)


def _yd(day):
    """通しの日 → 「16年90日目 (2009 日目)」(本人に見せる日の書き方。daily_run.md の冒頭)"""
    return f"{day // era2.YEAR}年{day % era2.YEAR + 1}日目 ({day} 日目)"


def pdir(state, phase, kind):
    return DATA / kind / f"day{state['day']:03d}" / phase


def _g7(state):
    """G7 から働く仕組み (g7.py)。G7 に入ったあと (state["era2"] に "g7" がある) だけ読みこむ。G6 までは None"""
    if "g7" not in (state.get("era2") or {}):
        return None
    import g7  # noqa: E402
    return g7


def write_prompts(state, phase):
    g7 = _g7(state) if phase == "season" else None
    if g7 and not state["era2"]["g7"].get("ask"):  # G7: 集まりのない季節はお題を書かない (年の予定と方針で進む。docs/society_phase/G7_design.md 4.A.2)
        print("お題: この季節は集まらない (年の集まりの予定と方針で進む)。次: season")
        return
    first = g7.since(state) if g7 else (state.get("era2") or {}).get("last_first", 0)  # G7: この前の集まりの歩から
    d = pdir(state, phase, "prompts")
    d.mkdir(parents=True, exist_ok=True)
    who = set(era2.answerers(state)) if phase == "season" else None
    missing = {}  # 第 8 部の前の直し 2: 答えの形 (JSON) に、お題が書けと言っている欄がそろっているか (読むだけ。state もお題も変えない)
    for p in state["people"]:
        if not p["alive"]:
            continue
        if p.get("child") or (who is not None and p["name"] not in who):
            continue
        if phase == "season":
            text = (g7.year_prompt(state, p, first) if g7 and state["era2"]["g7"]["ask"] == "年"  # G7 の年の集まり (寄る季節は季節のお題)
                    else era2.season_prompt(state, p, first))
            text = exp3.apply(state, p, text)  # 論文 2・実験 3 (写しの村だけ。組がない・A0 なら、そのまま返す)
            text = exp4.apply(state, p, text)  # 論文 2・実験 4 (写しの村だけ。組がなければ、そのまま返す)
            text = office.apply(state, p, text)  # 記録と案の係 (写しの村だけ。係がない・この集まりに案がなければ、そのまま返す)
        elif phase == "evening":
            text = characters.evening_prompt(state, p)
        else:
            text = characters.night_prompt(state, p, state.get("tonight", {}).get(p["name"], []),
                                           characters.gifts_for(state, p["name"]))
        (d / f"{p['name']}.md").write_text(text, encoding="utf-8")
        if g7 and phase == "season":
            for k in g7.answer_form_check(state, text):
                missing.setdefault(k, []).append(p["name"])
    if missing:  # 大きな声で知らせる (標準エラー。ワークフローの読む行 (HOLD など) とはまざらない)。答えを集める前に直す
        for k, names in sorted(missing.items()):
            print(f"!! 答えの形 (JSON) に欄 \"{k}\" がない: {len(names)} 通 ({'・'.join(names[:6])}{' ほか' if len(names) > 6 else ''})。"
                  "お題は書けと言っているのに、答えの形にないと、だれも書かない (第 7 部の学び 2)。答えを集める前に直す", file=sys.stderr)
    a = pdir(state, phase, "answers")
    a.mkdir(parents=True, exist_ok=True)
    print(f"お題: {d.relative_to(DATA.parent)}  →  答えの置き場所: {a.relative_to(DATA.parent)}/<名前>.json")
    if g7 and phase == "season":  # G7: まわりの集落の集まり (分かれ目の年だけ、集落ごとに 1 体。docs/society_phase/G7_design.md 4.B.6)
        ask = ((state["era2"]["g7"].get("region") or {}).get("councils") or {}).get("ask") or []
        if ask and (state["era2"]["g7"]["region"]["councils"].get("day") == state["day"]):
            cd, ca = pdir(state, "council", "prompts"), pdir(state, "council", "answers")
            cd.mkdir(parents=True, exist_ok=True)
            ca.mkdir(parents=True, exist_ok=True)
            for sid in ask:
                (cd / f"{sid}.md").write_text(g7.council_prompt(state, sid), encoding="utf-8")
            print(f"集まりのお題: {cd.relative_to(DATA.parent)}  →  答えの置き場所: {ca.relative_to(DATA.parent)}/<番号>.json ({len(ask)} 通)")
    if phase == "season" and office.on(state):  # 記録と案の係 (写しの村だけ): 年の終わりの集まりの歩で、係のお題を書く (係がなければ何もしない)
        f = office.write_prompt(state, lambda kind: pdir(state, kind, "prompts"))
        if f:
            pdir(state, office.KIND, "answers").mkdir(parents=True, exist_ok=True)
            print(f"係のお題: {f.relative_to(DATA.parent)}  →  答えの置き場所: {pdir(state, office.KIND, 'answers').relative_to(DATA.parent)}/{f.stem}.json "
                  "(答えたら step.py office_read。集まりの答えより前に)")
    if phase == "season" and era2.feelers(state):  # 代表でない大人は、気持ちと一言だけ答える (2026-10-09 本人の希望)
        fd, fa = pdir(state, "feeling", "prompts"), pdir(state, "feeling", "answers")
        fd.mkdir(parents=True, exist_ok=True)
        fa.mkdir(parents=True, exist_ok=True)
        for n in era2.feelers(state):
            p = next(q for q in state["people"] if q["name"] == n)
            (fd / f"{n}.md").write_text(exp4.apply_feeling(state, p, era2.feeling_prompt(state, p, first)), encoding="utf-8")  # 実験 4 (組がなければ、そのまま)
        print(f"気持ちのお題: {fd.relative_to(DATA.parent)}  →  答えの置き場所: {fa.relative_to(DATA.parent)}/<名前>.json")


def read_councils(state):
    """まわりの集落の集まりの答え {番号: 答えの文} (G7。分かれ目の年だけ。ない集落は決まりの手)"""
    c = (((state.get("era2") or {}).get("g7") or {}).get("region") or {}).get("councils") or {}
    if c.get("day") != state["day"]:
        return {}
    d = pdir(state, "council", "answers")
    out = {sid: (d / f"{sid}.json").read_text(encoding="utf-8") for sid in c.get("ask", []) if (d / f"{sid}.json").exists()}
    missing = [sid for sid in c.get("ask", []) if sid not in out]
    if missing:
        print("集まりの答えがない集落 (決まりで選ぶ):", "、".join(missing))
    return out


def read_feelings(state):
    """代表でない大人の、気持ちと一言の答え (ない人は、気持ちが前のまま)"""
    d = pdir(state, "feeling", "answers")
    out = {}
    for n in era2.feelers(state):
        f = d / f"{n}.json"
        if f.exists():
            out[n] = f.read_text(encoding="utf-8")
    missing = [n for n in era2.feelers(state) if n not in out]
    if missing:
        print("気持ちの答えがない人:", "、".join(missing))
    return out


def read_answers(state, phase):
    d = pdir(state, phase, "answers")
    out, missing = {}, []
    who = set(era2.answerers(state)) if phase == "season" else None
    for p in state["people"]:
        if not p["alive"] or p.get("child") or (who is not None and p["name"] not in who):
            continue
        f = d / f"{p['name']}.json"
        if f.exists():
            out[p["name"]] = f.read_text(encoding="utf-8")
        else:
            missing.append(p["name"])
    if missing:
        print("答えがない人 (その人は何もしなかった扱い):", "、".join(missing))
    return out


ACT_BY_EVENT = {"採集": "採集", "探索": "探索", "休む": "休む", "道具": "道具づくり", "火": "火おこし", "種まき": "種まき",
                "畑仕事": "畑仕事", "ヤギの世話": "ヤギの世話", "ヤギを捕まえる": "ヤギを捕まえる", "土器": "土器づくり", "住まい": "住まいを建てる",
                "交換に行く": "交換に行く", "記録をつける": "記録をつける",
                "守る": "守る", "取り立てる": "取り立てる", "戦に出る": "戦に出る", "試す": "試す",
                "黒い金属を作る": "黒い金属を作る", "字を習う": "字を習う",
                "印のかたまりを作る": "印のかたまりを作る",
                "帳をつける": "帳をつける", "水の道を掘る": "水の道を掘る", "水の輪を建てる": "水の輪を建てる", "市へ運ぶ": "市へ運ぶ", "水の輪を直す": "水の輪を直す",
                "水の作業場を作る": "水の作業場を作る", "水の作業場で働く": "水の作業場で働く", "燃える石を掘る": "燃える石を掘る", "かまどを作りかえる": "かまどを作りかえる",
                "字を教える": "字を教える", "知らせを書く": "知らせを書く"}  # 2 つは 2026-11-21 (Society 4.0 フェーズ 1。印 g7.i4 のあとだけ出る)  # Society 2.0 の仕事 (交換に行く・記録をつけるは G6 から、守る〜試すは G7 から、黒い金属・字は G10 から、印のかたまりは G11 から、帳は G12 から、水の道・水の輪は G13 から、市へ運ぶは G14 から)


def day_labels(state, extra=()):
    return sorted(list(state["places"]) + list(extra), key=lambda p: -len(p["label"]))  # G6: ほかの村へ行く人は、地図の端へ歩く


def day_summaries(state, extra=(), days=None):
    """3D 再生用: 日ごとに、誰がどの活動でどの場所へ行ったか (出来事の記録から組み立てる)。days: 作る日 (なければ 1 日目から今日まで)
    (2026-10-10: 出来事を日ごとに分けてから組み立てる。前は 日 × 出来事 を見て 1 分以上かかった。中身は前と同じ)"""
    labels = day_labels(state, extra)
    by_day = {}
    for e in state["events"]:
        by_day.setdefault(e["day"], []).append(e)
    out = {}
    for d in (range(1, state["day"] + 1) if days is None else days):
        rows = {}
        for e in by_day.get(d, ()):
            names = e.get("data", {}).get("hunters") if e["type"] == "狩り" else [e["who"]]
            # G6: 向こうの村で交換した日も、その村にいる (集まりでの交換は who がない)
            act = "狩り" if e["type"] == "狩り" else "交換に行く" if e["type"] == "交換" and e.get("who") else ACT_BY_EVENT.get(e["type"])
            if not act or not names:
                continue
            pid = next((p["id"] for p in labels if p["label"] in e["text"]), "camp")
            for n in names:
                rows.setdefault(n, {"name": n, "activity": act, "place": pid})
        out[d] = list(rows.values())
    return out


def _export_archive(whole, extra, upto):
    """しまった年の、アプリ用の目次 (年ごとの出来事の数) と、3D の再生がどの日でも使う出来事 (亡くなった・畑にまいた・住まいができた)。
    しまった年の再生の行は data/archive/days_YYYY.json に書く (まだないか、場所の名前が変わったときだけ。その年をしまうとき archive.move が前のものを消すので、
    state.json を戻してやり直した世界でも作り直す。出来事は events_YYYY.jsonl をそのまま読む)"""
    since = (upto + 1) * era2.YEAR
    labels = day_labels(whole, extra)
    sig = hashlib.sha1(json.dumps([[p["id"], p["label"]] for p in labels], ensure_ascii=False).encode("utf-8")).hexdigest()[:16]
    count, keep = {}, []
    for e in whole["events"]:
        if e["day"] >= since:
            break
        count[e["day"] // era2.YEAR] = count.get(e["day"] // era2.YEAR, 0) + 1
        if e["type"] == "死" or (e["type"] == "畑" and "をまいた" in e["text"]) or (e["type"] == "住まい" and "住まいができた" in e["text"]):
            keep.append(e)  # replay3d.js の 亡くなった日・畑 (sowings)・住まい (built) と同じ選び方
    todo = []
    for y in range(upto + 1):
        f = archive.days_path(DATA, y)
        try:
            ok = json.loads(f.read_text(encoding="utf-8")).get("labels") == sig
        except (OSError, ValueError):
            ok = False
        if not ok:
            todo.append(y)
    if todo:
        rows = day_summaries(whole, extra, [d for y in todo for d in range(max(1, y * era2.YEAR), (y + 1) * era2.YEAR)])
        for y in todo:
            f = archive.days_path(DATA, y)
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps({"labels": sig, "days": {d: rows[d] for d in range(max(1, y * era2.YEAR), (y + 1) * era2.YEAR)}},
                                    ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return {"upto": upto, "since": since, "dir": archive.DIR + "/",
            "years": [{"year": y, "first_day": max(1, y * era2.YEAR), "last_day": (y + 1) * era2.YEAR - 1, "events": count.get(y, 0)}
                      for y in range(upto + 1)],
            "keep": keep}


APP_SLIM_FROM = 17039  # 2026-11-05 (docs/society_phase/data_size_plan.md 案 A。142年の年の集まり): この日より後の export は app_data.json を軽くする
# (people[] に trust を入れない (だれも読まない)・resumes[].trust は 0 でないものだけ)。この日は、step.py slim_app が印 (state["app_slim"]) を書いたあとだけ。
# だから、この日を作った歩 (17009 日目から) までのやり直しは、app_data.json も前と 1 バイトも同じ (g10.G10_FIX_FROM と g7.g10.fix と同じ考え)。
# もどすときも、この日は消さない (この日より後の歩のやり直しが合わなくなるので)


def app_slim(state):
    """app_data.json を軽い形で書くか: APP_SLIM_FROM より後の日はいつも。APP_SLIM_FROM の日は、slim_app の印があるときだけ"""
    return state["day"] > APP_SLIM_FROM or (state["day"] == APP_SLIM_FROM and "app_slim" in state)


def _slim_refusal(state, why):
    """slim_app ができないわけ (できるなら None): わけがある・APP_SLIM_FROM の日・止まっていない・その日の答えがまだない"""
    if not (why or "").strip():
        return '--why "<わけ>" がない'
    if state["day"] != APP_SLIM_FROM:
        return (f"{APP_SLIM_FROM} 日目 (APP_SLIM_FROM) の歩でない (今 {state['day']} 日目。"
                + ("この日より後は、印がなくてもいつも軽い形)" if state["day"] > APP_SLIM_FROM else "この日より前は前の形のまま)"))
    if state.get("hold"):
        return "一時停止している"
    have = [f"{kind}/{f.name}" for kind in ("season", "feeling", "council", "evening", "night") for f in sorted(pdir(state, kind, "answers").glob("*.json"))]
    if have:
        return f"{state['day']} 日目の答えがもうある ({len(have)} 通)"
    return None


TRUST_SPARSE_FROM = 17639  # 2026-11-06 (docs/society_phase/state_size_plan.md 案 A。147年の年の集まり): この日の歩で step.py slim_trust が
# state.json の信頼の表から 0 を外し、印 state["trust_sparse"] を書く (era2.trust_sparse)。世界は印だけを見るので、印のない前の歩のやり直しは前と 1 バイトも同じ。
# この日を作った歩 (17609 日目から) のコミットは前の形の state.json のまま (slim_trust は別のコミット)。もどすときも、この日と読み方 (.get(名前, 0.0)) は消さない


def _trust_refusal(state, why):
    """slim_trust ができないわけ (できるなら None): わけがある・TRUST_SPARSE_FROM の日・年の集まり・止まっていない・その日の答えがまだない"""
    if not (why or "").strip():
        return '--why "<わけ>" がない'
    if state["day"] != TRUST_SPARSE_FROM:
        return f"{TRUST_SPARSE_FROM} 日目 (TRUST_SPARSE_FROM) の歩でない (今 {state['day']} 日目)"
    if (state["day"] + 1) % era2.YEAR:
        return "年の集まりの日でない"
    if state.get("hold"):
        return "一時停止している"
    have = [f"{kind}/{f.name}" for kind in ("season", "feeling", "council", "evening", "night") for f in sorted(pdir(state, kind, "answers").glob("*.json"))]
    if have:
        return f"{state['day']} 日目の答えがもうある ({len(have)} 通)"
    return None


def slim_trust(state, why):
    """信頼の表から 0 を外し (名前の順はそのまま)、印を書く。世界・お題は変えない。外した組の数を返す"""
    n = 0
    for p in state["people"]:
        t = p.get("trust")
        if t is None:
            continue
        keep = {k: v for k, v in t.items() if v}
        n += len(t) - len(keep)
        p["trust"] = keep
    state["trust_sparse"] = {"day": state["day"], "why": why.strip()}
    return n


def export(state):
    """アプリ (Web ページ) 用のデータ。古い年をしまったあと (2026-10-10) は、しまっていない年の出来事と再生の行だけを入れ、
    しまった年の分は、アプリがその年を見るときに data/archive/ の年ごとのファイル (events_YYYY.jsonl・days_YYYY.json) を読む"""
    whole = archive.full(state, DATA)  # 履歴書・グラフ・知識の移り変わりは、しまった年もふくめた全部から (しまう前と同じ)
    upto = (state.get("archive") or {}).get("upto", -1)
    since = (upto + 1) * era2.YEAR  # この日からの出来事と再生の行を app_data.json に入れる
    ev_recent = [e for e in whole["events"] if e["day"] >= since]  # しまっていない年のすべての日 (過去の日の 3D 再生と動画のため)
    extra = era2.g6_places(state)  # G6: 知っているほかの村の、地図の端の場所 (G6 の前は空)
    left = {f["household"]: f["day"] for f in ((state.get("era2") or {}).get("g5") or {}).get("fissions", [])}  # 村を出た家 (3D でその日から描かない)
    slim = app_slim(state)  # 2026-11-05 (APP_SLIM_FROM): 信頼の表の 0 を外す (人の数の 2 乗で増え、app_data.json の 3 分の 2 が 0 だった)
    pkeys = tuple(k for k in ("name", "alive", "age", "sex", "mass", "personality", "skills", "hunger", "fatigue",
                              "injured", "items", "trust", "plan", "feeling", "feeling_day", "child", "mother", "origin", "left", "household", "born_day")
                  if not (slim and k == "trust"))  # 軽い形では people[] に trust を入れない (アプリ・動画はどこも読まない。履歴書の trust を読む)
    resumes = resume.build(whole)
    if slim:
        for r in resumes:
            r["trust"] = {k: v for k, v in r["trust"].items() if v}
    data = {
        "day": state["day"], "season": world.season(max(1, state["day"])), "phase": state["phase"],
        "map": {"w": world.W, "h": world.H, "cell": world.CELL, "terrain": state["terrain"], "legend": world.TERRAIN},
        "camp": state["camp"], "places": state["places"] + extra,
        "plants": [{"x": q["x"], "y": q["y"], "kind": q["kind"], "amount": round(q["amount"], 1), "sown": q.get("sown", False)}
                   for q in state["plants"]],
        "herds": state["herds"], "predators": state["predators"], "planted": state["planted"],
        "people": [{k: p.get(k) for k in pkeys}
                   | {"since": p.get("born_day", 0) if p.get("origin") == "生まれた" else resume._joined_day(whole, p["name"]) if p.get("origin") == "よそから来た" else 0}
                   | {"food": sum(f["kcal"] for f in p["food"]), "food_words": world.food_words(world.holdings(p)), "today": p.get("today"),
                      "knowledge": p.get("knowledge", [])} for p in state["people"]],
        # 掟の投票の記録 (vote_log) はアプリが使わないので入れない (2026-10-10。12 MB あった)
        "events": ev_recent, "laws": [{k: v for k, v in law.items() if k != "vote_log"} for law in state.get("laws", [])],
        "knowledge_log": whole.get("knowledge_log", [])[-300:], "stats": whole["stats"],
        "days": day_summaries(whole, extra, range(max(1, since), state["day"] + 1)),
        "era": state.get("era_info") or {"era": "F1", "name": phase.ERAS["F1"]}, "era_log": state.get("era_log", []),
        "hold": bool(state.get("hold")), "store": world.food_words(phase._store_kinds(state)),
        "resumes": resumes,
        # G の中の小さな区切り F (G1・G2 は記録から決めた日、G3 からは見つけた日)
        "substeps": era2.RETRO_SUBSTEPS + (state.get("era2") or {}).get("substeps", []),
        # 家族の住まい (G3 から): 3D の再生で、家族ごとの家を描く
        # (2026-10-09 本人と決めた: 家ごと村を出た家は、出た日から描かない。left は村を出た家だけにつける)
        "houses": [{"household": h, "x": v["x"], "y": v["y"], "start": v["start"], "built": v["built"], "sizes": v["sizes"]}
                   | ({"left": left[h]} if h in left else {})
                   for h, v in sorted((state.get("era2") or {}).get("homes", {}).items())],
        **({"g6": era2.g6_export(state)} if (state.get("era2") or {}).get("g6") else {}),  # G6: ほかの村・印・記録 (G6 の前は鍵がない)
        **({"hold_why": _hold_text(state)[1]} if (state.get("era2") or {}).get("g7") else {}),  # G7 から: 一時停止のわけ (G6 までは鍵を足さない)
        # しまった年の目次 (古い年をしまう前は鍵がない)。アプリは「archive/」を app_data.json と同じ場所から読む
        **({"archive": _export_archive(whole, extra, upto)} if upto >= 0 else {}),
    }
    (DATA / "app_data.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("アプリ用のデータ:", (DATA / "app_data.json").relative_to(DATA.parent))


FAR_RATE_NOTE = "本人の決め 2026-10-29: 来る見込みを 5 割に"  # step.py far_rate の記録の言葉
EXP3_NOTE = "論文 2・実験 3 (docs/research/humanity/paper2_exp3_prereg.md)"  # step.py exp3 の記録の言葉 (--note がないとき)
EXP4_NOTE = "論文 2・実験 4 (docs/research/humanity/paper2_exp4_prereg.md)"  # step.py exp4 の記録の言葉 (--note がないとき)
REAL_DATA = Path(__file__).parent / "data"  # 本物の村の置き場所 (写しの村だけのコマンドが断るため)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["init", "status", "day", "evening", "night", "export", "resume", "start2", "season", "ask_why", "next_part", "who", "cards", "heavy", "far_rate", "exp3", "exp4", "refresh_prompts", "slim_app", "slim_trust", "office", "office_read", "law_fix", "slim_prompts", "bard_add"])
    ap.add_argument("onoff", nargs="?", help="ask_why で、たずねる (on。書かなければ on) か、やめる (off)。cards では、札の表を直したわけ (note)。heavy では on。far_rate では重み (0.5 など)。exp3 では組 (A0・A1・A2)。exp4 では組 (B0・B1)")
    ap.add_argument("--note", default=None, help="exp3・exp4 で、組を入れたわけ (記録に残す)")
    ap.add_argument("--why", default=None, help="refresh_prompts で、お題を書き直すわけ (出来事「区切り」に残す)。slim_app で、軽い形にするわけ (state の app_slim に残す)。slim_trust で、信頼の表の 0 を外すわけ (state の trust_sparse に残す)")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--force", action="store_true", help="init で既存の世界を上書きする")
    ap.add_argument("--closed-by-decision", dest="closed", default=None,
                    help="next_part で、G6 を本人の決めで閉じて G7 に入るとき: 本人の言葉 (記録に残す)")
    ap.add_argument("--push", default=None, help="resume で、G15 の相談 (198年60日目から) のとき (2026-11-16): 作る側の反実仮想の後押しを始める本人の言葉 (印 g7.g15.push に残す。docs/society_phase/G15_push.md)")
    ap.add_argument("--unpush", default=None, help="resume で、G15 の入口 (HOLD entrance) のとき (2026-11-17): 後押しを止めて村の人だけで確かめる本人の言葉 (印 g7.g15.after に残す。docs/society_phase/G15_push.md 7.)")
    ap.add_argument("--years", type=int, default=None, help="resume --unpush で、後押しなしで回す年の数 (1〜10)")
    ap.add_argument("--s3fix", default=None, help="resume で、S3 の相談 (HOLD consult) のとき (2026-11-19): 燃える石の行の直しを、この日のお題から使う本人の言葉 (印 g7.s3.coal_fix。お題を書き直す)")
    ap.add_argument("--s3more", default=None, help="resume で、S3 の入口 (HOLD entrance) のとき (2026-11-18): そのまま --years 年 (書かなければ 3) 確かめる本人の言葉 (印 g7.s3.more。終わりに HOLD consult)")
    ap.add_argument("--s3", default=None, help="resume で、後押しなしの確かめが終わった相談 (HOLD consult) のとき (2026-11-17): Society 3.0 (案 A) を始める本人の言葉 (印 g7.s3 に残す。docs/society_phase/S3_design.md)")
    ap.add_argument("--s4", default=None, help="resume で、S3 のあと (25919 日目から。S3 の相談・入口で止まっているか、止まりのないとき) (2026-11-20): Society 4.0 (分業と町) を始める本人の言葉 (印 g7.s4 に残す。docs/society_phase/S4_design.md)")
    ap.add_argument("--s4fix", default=None, help="resume で、S4 の相談 (HOLD consult。26519 日目から) のとき (2026-11-20。ブランチ s4-b): 町の家を選ばないわけを調べた直し (s4.fixed) を、この日のお題から使う本人の言葉 (印 g7.s4.fix。お題を書き直す)")
    ap.add_argument("--s4ask", default=None, help="resume で、S4 の相談 (HOLD consult。26639 日目から。年の集まり) のとき (2026-11-20。ブランチ s4-c): 年の集まりで家ごとに町の家を聞く節 (s4.ask_block) を、この日のお題から 3 年使う本人の言葉 (印 g7.s4.ask。お題を書き直す)")
    ap.add_argument("--i4", default=None, help="resume で、S4 のあと (26999 日目から。S4 の相談で止まっているか、止まりのないとき) (2026-11-21): Society 4.0 フェーズ 1 (読み書きと知らせ板) を始める本人の言葉 (印 g7.i4 に残す。S4 を閉じる。docs/society_phase/I4_design.md)")
    ap.add_argument("--p4", default=None, help="resume で、i4 のあと (27839 日目から。I4 の相談で止まっているか、止まりのないとき) (2026-11-21): Society 3.0 フェーズ 4 (頼み書きと町) を始める本人の言葉 (印 g7.p4 に残す。i4 の相談を閉じる。docs/society_phase/P4_design.md)")
    ap.add_argument("--p4fix", default=None, help="resume で、P4 の相談 (HOLD consult。28079 日目から) のとき (2026-11-21): 頼み書きの直し 1 (燃える石 100 kg から・板 5 束から・家のまき集めを燃える石の kg で見せる) を、この日のお題から使う本人の言葉 (印 g7.p4.fix1。お題を書き直す。docs/society_phase/P4_design.md 9.)")
    ap.add_argument("--t5fix", default=None, help="resume で、T5 の相談 (HOLD consult。28679 日目から) のとき (2026-11-22): 町の払いの直し 1 (鎌から子の病の手当て (子の薬と手当ての書きつけ) に) を、この日のお題から使う本人の言葉 (印 g7.t5.fix1。お題を書き直す。docs/society_phase/T5_design.md 7.)")
    ap.add_argument("--d1", default=None, help="resume で、T5 の相談 (HOLD consult。29039 日目から) のとき (2026-11-22): 人口の決まりの直し 1 (案 A: 大人の死と生まれる見込みを昔の村に近づける) をつける本人の言葉 (印 g7.d1 に残す。T5 を閉じる。docs/society_phase/A_design.md)")
    ap.add_argument("--d1fix", default=None, help="resume で、D1 の相談 (HOLD consult。29399 日目から) のとき (2026-11-23): 人口の決まりの相談の直し 1 (d1・d4 の「2 年つづけて線の外」は 5 年まとめがそろってから見る) をつける本人の言葉 (印 g7.d1.fix1 に残す。docs/society_phase/A_check.md 9.)")
    ap.add_argument("--d1info", default=None, help="resume で、D1 の相談 (HOLD consult。29879 日目から) のとき (2026-11-23): 蓄えの知らせ 1 (お題の村のようすに、蓄えのうつりかわりと刈り入れの倍を 1 行) をつける本人の言葉 (印 g7.d1.info1 に残す。docs/society_phase/A_check.md 10.)")
    ap.add_argument("--d1scen", default=None, help="resume --d1 の筋 (S2 か S1。書かなければ S2。d1.SCEN)")
    ap.add_argument("--t5", default=None, help="resume で、p4 のあと (28319 日目から。P4 の相談で止まっているか、止まりのないとき) (2026-11-22): Society 3.0 フェーズ 5 (川下の町と鉄の道具) を始める本人の言葉 (印 g7.t5 に残す。P4 の相談を閉じる。docs/society_phase/T5_design.md)")
    ap.add_argument("--parts", default=None, help="resume --s3 で入れる部分 (コンマでつなぐ。a,b,c,d。書かなければみな。s3.PARTS)")
    ap.add_argument("--levers", default=None, help="resume --push で選ぶ後押しの手 (コンマでつなぐ。food,ws,coal,ws2,house。書かなければみな。g15.LEVERS)")
    ap.add_argument("--decided", default=None, help="next_part で G14 の終わり (第 7 部の終わり) から G15 (第 8 部) に入るとき (2026-11-15): 本人の決めの言葉 (しるし。g7.g15.decided に残す)")
    ap.add_argument("--fill", type=float, default=None,
                    help="next_part で G7 に入るとき: 地域の人数 (村を除く) を、暮らせる人数 K の合計の何割にするか (0〜0.9。書かなければ 0 = 今のまま)")
    ap.add_argument("--world", default=None,
                    help="next_part で G7 に入るとき (2026-10-24。実験 C): 世界の選び。desert (草原を砂地に) と no_flee (逃げ場なし) をコンマでつなぐ")
    ap.add_argument("--count", default=None, help="next_part で G7 に入るとき (2026-10-24。実験 C): 決める段の数え方 (v2 = 村もまわりの集落と同じに数える)")
    a = ap.parse_args()
    if (a.world is not None or a.count is not None) and a.cmd != "next_part":
        sys.exit("--world と --count は next_part のときだけ書く")
    if a.why is not None and a.cmd not in ("refresh_prompts", "slim_app", "slim_trust", "bard_add"):
        sys.exit("--why は refresh_prompts・slim_app・slim_trust・bard_add のときだけ書く")
    if a.push is not None and a.cmd != "resume":
        sys.exit("--push は resume のときだけ書く")
    if a.levers is not None and a.push is None:
        sys.exit("--levers は resume --push のときだけ書く")
    if a.unpush is not None and (a.cmd != "resume" or a.push is not None):
        sys.exit("--unpush は resume のときだけ書く (--push とは一緒に書かない)")
    if a.years is not None and a.unpush is None and a.s3more is None:
        sys.exit("--years は resume --unpush か --s3more のときだけ書く")
    if a.s3 is not None and (a.cmd != "resume" or a.push is not None or a.unpush is not None):
        sys.exit("--s3 は resume のときだけ書く (--push・--unpush とは一緒に書かない)")
    if a.parts is not None and a.s3 is None:
        sys.exit("--parts は resume --s3 のときだけ書く")
    if a.s4fix is not None and (a.cmd != "resume" or any(x is not None for x in (a.push, a.unpush, a.s3, a.s3more, a.s3fix, a.s4))):
        sys.exit("--s4fix は resume のときだけ書く (--push・--unpush・--s3・--s3more・--s3fix・--s4 とは一緒に書かない)")
    if a.s4ask is not None and (a.cmd != "resume" or any(x is not None for x in (a.push, a.unpush, a.s3, a.s3more, a.s3fix, a.s4, a.s4fix))):
        sys.exit("--s4ask は resume のときだけ書く (--push・--unpush・--s3・--s3more・--s3fix・--s4・--s4fix とは一緒に書かない)")
    if a.s4 is not None and (a.cmd != "resume" or a.push is not None or a.unpush is not None or a.s3 is not None or a.s3more is not None or a.s3fix is not None):
        sys.exit("--s4 は resume のときだけ書く (--push・--unpush・--s3・--s3more・--s3fix とは一緒に書かない)")
    if a.i4 is not None and (a.cmd != "resume" or any(x is not None for x in (a.push, a.unpush, a.s3, a.s3more, a.s3fix, a.s4, a.s4fix, a.s4ask))):
        sys.exit("--i4 は resume のときだけ書く (--push・--unpush・--s3・--s3more・--s3fix・--s4・--s4fix・--s4ask とは一緒に書かない)")
    if a.p4 is not None and (a.cmd != "resume" or any(x is not None for x in (a.push, a.unpush, a.s3, a.s3more, a.s3fix, a.s4, a.s4fix, a.s4ask, a.i4))):
        sys.exit("--p4 は resume のときだけ書く (--push・--unpush・--s3・--s3more・--s3fix・--s4・--s4fix・--s4ask・--i4 とは一緒に書かない)")
    if a.p4fix is not None and (a.cmd != "resume" or any(x is not None for x in (a.push, a.unpush, a.s3, a.s3more, a.s3fix, a.s4, a.s4fix, a.s4ask, a.i4, a.p4))):
        sys.exit("--p4fix は resume のときだけ書く (--push・--unpush・--s3・--s3more・--s3fix・--s4・--s4fix・--s4ask・--i4・--p4 とは一緒に書かない)")
    if a.t5 is not None and (a.cmd != "resume" or any(x is not None for x in (a.push, a.unpush, a.s3, a.s3more, a.s3fix, a.s4, a.s4fix, a.s4ask, a.i4, a.p4, a.p4fix))):
        sys.exit("--t5 は resume のときだけ書く (--push・--unpush・--s3・--s3more・--s3fix・--s4・--s4fix・--s4ask・--i4・--p4・--p4fix とは一緒に書かない)")
    if a.t5fix is not None and (a.cmd != "resume" or any(x is not None for x in (a.push, a.unpush, a.s3, a.s3more, a.s3fix, a.s4, a.s4fix, a.s4ask, a.i4, a.p4, a.p4fix, a.t5))):
        sys.exit("--t5fix は resume のときだけ書く (--push・--unpush・--s3・--s3more・--s3fix・--s4・--s4fix・--s4ask・--i4・--p4・--p4fix・--t5 とは一緒に書かない)")
    if a.d1 is not None and (a.cmd != "resume" or any(x is not None for x in (a.push, a.unpush, a.s3, a.s3more, a.s3fix, a.s4, a.s4fix, a.s4ask, a.i4, a.p4, a.p4fix, a.t5, a.t5fix))):
        sys.exit("--d1 は resume のときだけ書く (--push・--unpush・--s3・--s3more・--s3fix・--s4・--s4fix・--s4ask・--i4・--p4・--p4fix・--t5・--t5fix とは一緒に書かない)")
    if a.d1scen is not None and a.d1 is None:
        sys.exit("--d1scen は resume --d1 のときだけ書く")
    if a.d1fix is not None and (a.cmd != "resume" or any(x is not None for x in (a.push, a.unpush, a.s3, a.s3more, a.s3fix, a.s4, a.s4fix, a.s4ask, a.i4, a.p4, a.p4fix, a.t5, a.t5fix, a.d1))):
        sys.exit("--d1fix は resume のときだけ書く (--push・--unpush・--s3・--s3more・--s3fix・--s4・--s4fix・--s4ask・--i4・--p4・--p4fix・--t5・--t5fix・--d1 とは一緒に書かない)")
    if a.d1info is not None and (a.cmd != "resume" or any(x is not None for x in (a.push, a.unpush, a.s3, a.s3more, a.s3fix, a.s4, a.s4fix, a.s4ask, a.i4, a.p4, a.p4fix, a.t5, a.t5fix, a.d1, a.d1fix))):
        sys.exit("--d1info は resume のときだけ書く (--push・--unpush・--s3・--s3more・--s3fix・--s4・--s4fix・--s4ask・--i4・--p4・--p4fix・--t5・--t5fix・--d1・--d1fix とは一緒に書かない)")
    if a.note is not None and a.cmd not in ("exp3", "exp4", "office"):
        sys.exit("--note は exp3・exp4・office のときだけ書く")
    if a.onoff and a.cmd not in ("ask_why", "cards", "heavy", "far_rate", "exp3", "exp4", "office"):
        sys.exit(f"on / off は ask_why のときだけ書く ({a.cmd} {a.onoff} とは書けない)")
    if a.cmd == "ask_why" and a.onoff not in (None, "on", "off"):
        sys.exit(f"ask_why には on か off を書く ({a.onoff} とは書けない)")
    if a.fill is not None and a.cmd != "next_part":
        sys.exit("--fill は next_part のときだけ書く")
    if a.closed is not None and a.cmd != "next_part":
        sys.exit("--closed-by-decision は next_part のときだけ書く")

    if a.cmd == "init":
        if STATE.exists() and not a.force:
            sys.exit("世界はもうある (上書きするなら --force)")
        state = world.generate(a.seed)
        knowledge.init(state)
        state["phase"] = "night"
        state["tonight"] = {}
        save(state)
        write_prompts(state, "night")
        export(state)
        return

    if a.cmd in ("office", "office_read"):  # 2026-11-28 記録と案の係: 本物の村なら、state を読む前に断る (何も読まない・変えない)
        why = office.path_refusal(DATA, REAL_DATA)
        if why:
            print(f"{a.cmd} はできない: {why} (何も変えない)")
            sys.exit(3)
        if a.cmd == "office" and a.onoff not in (None, "on"):
            sys.exit(f"office には on を書く (書かなくてもよい。{a.onoff} とは書けない。係は入れたら外さない)")

    state = load()
    if a.cmd == "status":
        nxt = {"day": "day (1 日を進める)", "evening": "夕方の答えを集めて evening", "night": "夜の答えを集めて night",
               "season": "季節の答えを集めて season (30 日進む)"}[state["phase"]]
        alive = [p["name"] for p in state["people"] if p["alive"]]
        print(f"{state['day']} 日目 / 段階 {state['phase']} / 次: {nxt} / 生きている人: {'、'.join(alive)}")
        info = state.get("era_info") or {}
        era = state.get("era", "F1")
        print(f"フェーズ: {era} {phase.ERAS.get(era) or era2.NAMES2.get(era)} / 次の条件: {info.get('next', '-')}")
        if state.get("hold"):
            print(f"一時停止中: {_hold_text(state)[1]}")
        g7 = (state.get("era2") or {}).get("g7")
        if g7:  # G7 から: 次の答え (年 1 回の答え。docs/society_phase/G7_design.md 4.A.2) と、G7 の行
            ask = {"年": "年の集まり", "寄る": "寄る季節", "集まり直し": "集まり直し", "秋": "秋の集まり"}.get(g7.get("ask"), "いらない")
            fl = (g7.get("region") or {}).get("fill")
            print(f"次の答え: {ask} / G7 に入った日 {_yd(g7['start'])} / 史実のずれの直し {g7['fix_from']} 日目から / "
                  f"まわりの集落 {len(era2._g6(state)['others'])} (はじめに置いた集落 {len(fl['placed']) if fl else 0})"
                  + (f" / 世界の選び {'・'.join(sorted(g7['world']))}" if g7.get("world") else "") + (f" / 段の数え方 {g7['count']}" if g7.get("count") else "")
                  + (f" / 重い押し {_yd(g7['heavy']['day'])}から (去年の刈り入れの {round(g7['heavy']['share'] * 10)} 割)"
                     + (f"、{_yd(g7['heavy']['end'])}に切った" if g7["heavy"].get("end") is not None else "") if g7.get("heavy") else ""))
        if (g7 or {}).get("g12"):  # G12 (2026-11-10): 条件・約束・助け・帳・道の見張り (G12_design.md 6.)
            ind = era2.indicators(state)
            for t in (_g12_lines(state, ind) if not g7.get("g13") else _g12_lines(state, ind)[:1]):  # G13 では、G12 の条件の行だけ (ならべて測る)
                print(t)
            if g7.get("g13"):  # G13 (2026-11-12): 条件・水の輪・水の道・約束の分・道の見張り・報告 (G13_design.md 6.)
                for t in (_g13_lines(state, ind) if not g7.get("g14") else _g13_lines(state, ind)[:1]):  # G14 では、G13 の条件の行だけ (ならべて測る)
                    print(t)
            if g7.get("g14"):  # G14 (2026-11-14): 条件・町の家・市・書きつけ・仲間・道の見張り・報告 (G14_design.md 6.)
                for t in (_g14_lines(state, ind) if not g7.get("g15") else _g14_lines(state, ind)[:1]):  # G15 では、G14 の条件の行だけ (ならべて測る)
                    print(t)
            if g7.get("g15"):  # G15 (2026-11-15): 入口・作業場と燃える石・道の見張り・新しい人・報告 (G15_design.md 6.)
                for t in _g15_lines(state, ind):
                    print(t)
        fr = ((g7 or {}).get("g9") or {}).get("far_rate")
        if fr:  # G9: 遠くの町の運ぶ人の重みを切り替えた (2026-10-29 本人の決め。step.py far_rate)
            print(f"遠くの町の運ぶ人の重み: {fr[-1]['rate']} ({_yd(fr[-1]['day'])}から。前は {fr[-1]['was']})")
        x3 = (g7 or {}).get("exp3")
        if x3:  # 論文 2・実験 3 の写しの村 (step.py exp3)
            print(f"実験 3 の組: {x3['arm']} ({exp3.ARM_WORDS.get(x3['arm'], '?')}。{_yd(x3['day'])}から)")
        x4 = (g7 or {}).get("exp4")
        if x4:  # 論文 2・実験 4 の写しの村 (step.py exp4)
            print(f"実験 4 の組: {x4['arm']} ({exp4.ARM_WORDS.get(x4['arm'], '?')}。{_yd(x4['day'])}から)。いまの選び: "
                  + ("、".join(f"{n} {c['take']}" for n, c in sorted(x4['choice'].items()) if c['take'] != exp4.NONE) or "みな取らない"))
        if office.on(state):  # 記録と案の係の写しの村 (step.py office)
            print(office.status_line(state))
        if state.get("era2"):  # 仕事の理由 (段階 1。2026-10-14 本人が決めた: 次に村を進めるときから。daily_run.md)
            log = state["era2"].get("ask_why_log")
            print(f"仕事の理由: {'たずねている' if state['era2'].get('ask_why') else 'たずねていない'} ({log[-1][0]} 日目のお題から)" if log
                  else "仕事の理由: まだ始めていない (村を進める前に step.py ask_why を 1 回動かす)")
        if state["phase"] in ("evening", "night", "season"):
            print(f"お題: {pdir(state, state['phase'], 'prompts').relative_to(DATA.parent)}")
        return
    if a.cmd == "export":
        export(state)
        return
    if a.cmd == "resume" and a.d1 is not None:  # 2026-11-22: 人口の決まりの直し 1 (印 g7.d1。docs/society_phase/A_design.md) を、いまの T5 の相談の日から使う
        why = "G7 より前" if not (state.get("era2") or {}).get("g7") else None
        if why is None:
            import d1  # noqa: E402
            why = d1.refusal(state, a.d1, a.d1scen or "S2")
        if why:
            print(f"resume --d1 はできない: {why} (何も変えない)")
            sys.exit(3)
        g = d1.mark(state, a.d1, a.d1scen or "S2")
        state["hold"] = False
        state["era2"]["g7"]["hold"] = None
        for kind in ("season", "feeling"):  # この歩のお題 (答えはまだない) を書き直す (直しはお題に出ないので、中身は前と同じ。出来事には残さない)
            d = pdir(state, kind, "prompts")
            if d.exists() and not any(pdir(state, kind, "answers").glob("*.json")):
                shutil.rmtree(d)
        save(state)
        if state["era2"]["g7"].get("ask"):
            write_prompts(state, "season")
        export(state)
        s_ = d1.SCEN[g["scen"]]
        print(f"* {d1.D1_NAME} を {_yd(state['day'])}につけた ({g['start_year']}年から数える)。筋 {g['scen']} {s_['name']}: "
              f"15〜39 歳の病の死 {d1.BASE['a']} → {g['a']}・40〜54 歳 {d1.BASE['b']} → {g['b']}・55 歳からの年寄りの死 × {g['old']}・生まれる見込み {d1.BASE['birth']} → {g['birth']} (1 季節)")
        print(f"* わけ (印 g7.d1.why): {g['why']}")
        print(f"* Society 3.0 フェーズ 5 (川下の町と鉄の道具。T5) の入口と相談は {_yd(state['day'])} で閉じた (町の頼み・子の手当て・知らせ板・手習いは続く。読める大人が 1 人以下なら止まる)")
        print(f"* 止まるのは D1 の相談 (蓄えが {d1.D5_STORE} 日分を切った年・ききん・人が {g['pop0']} 人の {round(d1.POP_KEEP * 100)}% を切った年・d1 か d4 が 2 年つづけて線の外・"
              f"3 年ごと ({g['start_year'] + 2}年の終わりから)) だけ。印と本人の言葉は、村の人のお題にも出来事にも出さない")
        print("再開した")
        return
    if a.cmd == "resume" and a.d1fix is not None:  # 2026-11-23: 人口の決まりの相談の直し 1 (印 g7.d1.fix1。A_check.md 9.) を、いまの D1 の相談の日から使う
        why = "G7 より前" if not (state.get("era2") or {}).get("g7") else ("人口の決まりの直し 1 の印 (g7.d1) がない" if "d1" not in state["era2"]["g7"] else None)
        if why is None:
            import d1  # noqa: E402
            why = d1.fix1_refusal(state, a.d1fix)
        if why:
            print(f"resume --d1fix はできない: {why} (何も変えない)")
            sys.exit(3)
        f = d1.mark_fix1(state, a.d1fix)
        state["hold"] = False
        state["era2"]["g7"]["hold"] = None
        for kind in ("season", "feeling"):  # この歩のお題 (答えはまだない) を書き直す (直しはお題に出ないので、中身は前と同じ。出来事には残さない)
            d = pdir(state, kind, "prompts")
            if d.exists() and not any(pdir(state, kind, "answers").glob("*.json")):
                shutil.rmtree(d)
        save(state)
        if state["era2"]["g7"].get("ask"):
            write_prompts(state, "season")
        export(state)
        print(f"* {d1.FIX1_NAME} を {_yd(state['day'])}につけた")
        print(f"* わけ (印 g7.d1.fix1.why): {f['why']}")
        print(f"* 「d1 か d4 が {d1.OUT_YEARS} 年つづけて線の外」の相談は {f['out_from']}年の終わりから ({f['out_from'] - 1}年と {f['out_from']}年の行で見る)。"
              f"線・世界の見込み・ほかの相談 (蓄えが {d1.D5_STORE} 日分を切った年・ききん・人 {round(d1.POP_KEEP * 100)}%・3 年ごと) は変えない。印と本人の言葉は、村の人のお題にも出来事にも出さない")
        print("再開した")
        return
    if a.cmd == "resume" and a.d1info is not None:  # 2026-11-23: 蓄えの知らせ 1 (印 g7.d1.info1。A_check.md 10.) を、いまの D1 の相談の日のお題から使う
        why = "G7 より前" if not (state.get("era2") or {}).get("g7") else ("人口の決まりの直し 1 の印 (g7.d1) がない" if "d1" not in state["era2"]["g7"] else None)
        if why is None:
            import d1  # noqa: E402
            why = d1.info1_refusal(state, a.d1info)
        if why:
            print(f"resume --d1info はできない: {why} (何も変えない)")
            sys.exit(3)
        f = d1.mark_info1(state, a.d1info)
        state["hold"] = False
        state["era2"]["g7"]["hold"] = None
        for kind in ("season", "feeling"):  # この歩のお題 (答えはまだない) を、知らせの 1 行のある形で書き直す (出来事には残さない)
            d = pdir(state, kind, "prompts")
            if d.exists() and not any(pdir(state, kind, "answers").glob("*.json")):
                shutil.rmtree(d)
        save(state)
        if state["era2"]["g7"].get("ask"):
            write_prompts(state, "season")
        export(state)
        print(f"* {d1.INFO1_NAME} を {_yd(state['day'])} のお題から使う")
        print(f"* わけ (印 g7.d1.info1.why): {f['why']}")
        print(f"* お題の 1 行: {d1.store_info(state).strip()}")
        print(f"* 世界の決まり・線・相談 (蓄えが {d1.D5_STORE} 日分を切った年・ききん・人 {round(d1.POP_KEEP * 100)}%・3 年ごと) は変えない。印と本人の言葉は、村の人のお題にも出来事にも出さない")
        print("再開した")
        return
    if a.cmd == "resume" and a.t5fix is not None:  # 2026-11-22: T5 の直し 1 (印 g7.t5.fix1。T5_design.md 7.) を、いまの T5 の相談の日のお題から使う
        why = "G7 より前" if not (state.get("era2") or {}).get("g7") else ("T5 の印がない" if "t5" not in state["era2"]["g7"] else None)
        if why is None:
            import t5  # noqa: E402
            why = t5.fix1_refusal(state, a.t5fix)
        if why:
            print(f"resume --t5fix はできない: {why} (何も変えない)")
            sys.exit(3)
        f = t5.mark_fix1(state, a.t5fix)
        state["hold"] = False
        state["era2"]["g7"]["hold"] = None
        for kind in ("season", "feeling"):  # この歩のお題 (答えはまだない) を、直しのあとの形で書き直す (出来事には残さない)
            d = pdir(state, kind, "prompts")
            if d.exists() and not any(pdir(state, kind, "answers").glob("*.json")):
                shutil.rmtree(d)
        save(state)
        if state["era2"]["g7"].get("ask"):
            write_prompts(state, "season")
        export(state)
        print(f"* {f['why']} を {_yd(state['day'])} のお題から使う ({f['start_year']}年から数える。「2 年 0」と 3 年ごとの相談は {f['start_year']}年から数え、"
              f"いちばん早い相談は {f['start_year'] + 1}年の終わり。村の人のお題には出さない)")
        print("* 板の上の川下の町の頼みの払いを書きかえた: " + " / ".join(f"頼み{o['id']} {o['want']} {o['n']} {t5.unit(o['want'])} ← {o['pay']} {o['pn']} {t5.MED_UNIT}"
                                                       for o in t5.town_open(state)))
        print("再開した")
        return
    if a.cmd == "resume" and a.t5 is not None:  # 2026-11-22: Society 3.0 フェーズ 5 (川下の町と鉄の道具) を始める (印 g7.t5。docs/society_phase/T5_design.md)
        why = "G7 より前" if not (state.get("era2") or {}).get("g7") else ("P4 の印がない" if "p4" not in state["era2"]["g7"] else None)
        if why is None:
            import t5  # noqa: E402
            why = t5.refusal(state, a.t5)
        if why:
            print(f"resume --t5 はできない: {why} (何も変えない)")
            sys.exit(3)
        g = t5.mark(state, a.t5)
        state["hold"] = False
        state["era2"]["g7"]["hold"] = None
        for kind in ("season", "feeling"):  # この歩のお題 (答えはまだない) を、印のあとの形で書き直す (出来事には残さない)
            d = pdir(state, kind, "prompts")
            if d.exists() and not any(pdir(state, kind, "answers").glob("*.json")):
                shutil.rmtree(d)
        save(state)
        if state["era2"]["g7"].get("ask"):
            write_prompts(state, "season")
        export(state)
        print(f"* {g['why']} を {_yd(state['day'])}から始めた ({g['start_year']}年から数える)。部分: " + " / ".join(f"{k} {v}" for k, v in t5.PARTS.items()))
        print(f"* 川下の町の頼みを板に出した: " + " / ".join(f"頼み{o['id']} {o['want']} {o['n']} {t5.unit(o['want'])} ← {o['pay']} {o['pn']} 本" for o in t5.town_open(state)))
        print(f"* Society 3.0 フェーズ 4 (頼み書きと町。P4) の相談は {_yd(state['day'])} で閉じた (頼み書き・約束の帳・知らせ板・手習いは続く。読める大人が 1 人以下なら止まる)")
        print("* 印と本人の言葉は、村の人のお題にも出来事にも出さない。止まるのは T5 の入口 (HOLD entrance) と相談 (HOLD consult) だけ")
        print("再開した")
        return
    if a.cmd == "resume" and a.p4fix is not None:  # 2026-11-21: 頼み書きの直し 1 (印 g7.p4.fix1。P4_design.md 9.) を、いまの P4 の相談の日のお題から使う
        why = "G7 より前" if not (state.get("era2") or {}).get("g7") else ("P4 の印がない" if "p4" not in state["era2"]["g7"] else None)
        if why is None:
            import p4  # noqa: E402
            why = p4.fix1_refusal(state, a.p4fix)
        if why:
            print(f"resume --p4fix はできない: {why} (何も変えない)")
            sys.exit(3)
        f = p4.mark_fix1(state, a.p4fix)
        state["hold"] = False
        state["era2"]["g7"]["hold"] = None
        for kind in ("season", "feeling"):  # この歩のお題 (答えはまだない) を、直しのあとの形で書き直す (出来事には残さない)
            d = pdir(state, kind, "prompts")
            if d.exists() and not any(pdir(state, kind, "answers").glob("*.json")):
                shutil.rmtree(d)
        save(state)
        if state["era2"]["g7"].get("ask"):
            write_prompts(state, "season")
        export(state)
        print(f"* {f['why']} を {_yd(state['day'])} のお題から使う ({f['start_year']}年から数える。「2 年 0」の相談は {f['start_year']}年から数え、"
              f"次の相談は {f['start_year'] + 1}年の終わり。村の人のお題には出さない)")
        print("再開した")
        return
    if a.cmd == "resume" and a.p4 is not None:  # 2026-11-21: Society 3.0 フェーズ 4 (頼み書きと町) を始める (印 g7.p4。docs/society_phase/P4_design.md)
        why = "G7 より前" if not (state.get("era2") or {}).get("g7") else None
        if why is None:
            import p4  # noqa: E402
            why = p4.refusal(state, a.p4)
        if why:
            print(f"resume --p4 はできない: {why} (何も変えない)")
            sys.exit(3)
        g = p4.mark(state, a.p4)
        state["hold"] = False
        state["era2"]["g7"]["hold"] = None
        for kind in ("season", "feeling"):  # この歩のお題 (答えはまだない) を、印のあとの形で書き直す (出来事には残さない)
            d = pdir(state, kind, "prompts")
            if d.exists() and not any(pdir(state, kind, "answers").glob("*.json")):
                shutil.rmtree(d)
        save(state)
        if state["era2"]["g7"].get("ask"):
            write_prompts(state, "season")
        export(state)
        print(f"* {g['why']} を {_yd(state['day'])}から始めた ({g['start_year']}年から数える)。部分: " + " / ".join(f"{k} {v}" for k, v in p4.PARTS.items()))
        print(f"* Society 3.0 フェーズ 3 (読み書きと知らせ板。I4) の相談は {_yd(state['day'])} で閉じた (知らせ板・手習い・年の行は続く。読める大人が 1 人以下なら止まる)")
        print("* 印と本人の言葉は、村の人のお題にも出来事にも出さない。止まるのは P4 の入口 (HOLD entrance) と相談 (HOLD consult) だけ")
        print("再開した")
        return
    if a.cmd == "resume" and a.i4 is not None:  # 2026-11-21: Society 4.0 フェーズ 1 (読み書きと知らせ板) を始める (印 g7.i4。docs/society_phase/I4_design.md)
        why = "G7 より前" if not (state.get("era2") or {}).get("g7") else None
        if why is None:
            import i4  # noqa: E402
            why = i4.refusal(state, a.i4)
        if why:
            print(f"resume --i4 はできない: {why} (何も変えない)")
            sys.exit(3)
        g = i4.mark(state, a.i4)
        state["hold"] = False
        state["era2"]["g7"]["hold"] = None
        for kind in ("season", "feeling"):  # この歩のお題 (答えはまだない) を、印のあとの形で書き直す (出来事には残さない)
            d = pdir(state, kind, "prompts")
            if d.exists() and not any(pdir(state, kind, "answers").glob("*.json")):
                shutil.rmtree(d)
        save(state)
        if state["era2"]["g7"].get("ask"):
            write_prompts(state, "season")
        export(state)
        print(f"* {g['why']} を {_yd(state['day'])}から始めた ({g['start_year']}年から数える)。部分: " + " / ".join(f"{k} {v}" for k, v in i4.PARTS.items()))
        print(f"* Society 3.0 フェーズ 2 (分業と町。S4) は {_yd(state['day'])} で閉じた (S4 の止まり・お題の節・答えの欄は出さない。年の行は数えつづける)")
        print("* 印と本人の言葉は、村の人のお題にも出来事にも出さない。止まるのは I4 の入口 (HOLD entrance) と相談 (HOLD consult) だけ")
        print("再開した")
        return
    if a.cmd == "resume" and a.s4 is not None:  # 2026-11-20: Society 4.0 (分業と町) を始める (印 g7.s4。docs/society_phase/S4_design.md)
        why = "G7 より前" if not (state.get("era2") or {}).get("g7") else None
        if why is None:
            import s4  # noqa: E402
            why = s4.refusal(state, a.s4)
        if why:
            print(f"resume --s4 はできない: {why} (何も変えない)")
            sys.exit(3)
        g = s4.mark(state, a.s4)
        state["hold"] = False
        state["era2"]["g7"]["hold"] = None
        for kind in ("season", "feeling"):  # この歩のお題 (答えはまだない) を、印のあとの形で書き直す (出来事には残さない)
            d = pdir(state, kind, "prompts")
            if d.exists() and not any(pdir(state, kind, "answers").glob("*.json")):
                shutil.rmtree(d)
        save(state)
        if state["era2"]["g7"].get("ask"):
            write_prompts(state, "season")
        export(state)
        print(f"* {g['why']} を {_yd(state['day'])}から始めた ({g['start_year']}年から数える)。部分: " + " / ".join(f"{k} {v}" for k, v in s4.PARTS.items()))
        print("* 印と本人の言葉は、村の人のお題にも出来事にも出さない。S3 の仕組みはそのまま動く。止まるのは S4 の入口 (HOLD entrance) と相談 (HOLD consult) だけ")
        print("再開した")
        return
    if a.cmd == "resume" and a.s4fix is not None:  # 2026-11-20 (s4-b): 町の家を選ばないわけを調べた直し (s4.fixed) を、いまの相談の日のお題から使う
        h = ((state.get("era2") or {}).get("g7") or {}).get("hold") or {}
        ok = bool((state.get("era2") or {}).get("g7", {}).get("s4"))
        if ok:
            import s4  # noqa: E402
            ok = s4.on(state) and state["day"] >= s4.FIX_DAY and not s4._g(state).get("fix")
        if not ok or h.get("why") != "consult" or not str(h.get("what", "")).startswith("S4:") or not a.s4fix.strip():
            print("resume --s4fix はできない: S4 の相談 (HOLD consult。26519 日目から) で止まっていない・もうつけた・言葉がない (何も変えない)")
            sys.exit(3)
        s4._g(state)["fix"] = {"day": state["day"], "words": a.s4fix.strip()}
        state["hold"] = False
        state["era2"]["g7"]["hold"] = None
        for kind in ("season", "feeling"):  # この歩のお題 (答えはまだない) を、直しのあとの形で書き直す (出来事には残さない)
            d = pdir(state, kind, "prompts")
            if d.exists() and not any(pdir(state, kind, "answers").glob("*.json")):
                shutil.rmtree(d)
        save(state)
        if state["era2"]["g7"].get("ask"):
            write_prompts(state, "season")
        export(state)
        print(f"* 町の家を選ばないわけを調べた直し (事実の行と書き方の例・はねた答えを「できなかったこと」に) を {_yd(state['day'])} のお題から使う (本人の言葉 2026-11-20 「{a.s4fix.strip()}」。村の人のお題には出さない)")
        print("再開した")
        return
    if a.cmd == "resume" and a.s4ask is not None:  # 2026-11-20 (s4-c): 年の集まりで家ごとに町の家を聞く節 (s4.ask_block) を、いまの相談の日のお題から使う
        g7s = (state.get("era2") or {}).get("g7") or {}
        h = g7s.get("hold") or {}
        ok = bool(g7s.get("s4"))
        if ok:
            import s4  # noqa: E402
            ok = (s4.on(state) and state["day"] >= s4.ASK_DAY and not s4._g(state).get("ask") and g7s.get("ask") == "年"
                  and not any(pdir(state, "season", "answers").glob("*.json")))
        if not ok or h.get("why") != "consult" or not str(h.get("what", "")).startswith("S4:") or not a.s4ask.strip():
            print("resume --s4ask はできない: S4 の相談 (HOLD consult。26639 日目から。年の集まり) で止まっていない・もうつけた・答えがもうある・言葉がない (何も変えない)")
            sys.exit(3)
        s4._g(state)["ask"] = {"day": state["day"], "words": a.s4ask.strip()}
        state["hold"] = False
        state["era2"]["g7"]["hold"] = None
        for kind in ("season", "feeling"):  # この歩のお題 (答えはまだない) を、聞く節のある形で書き直す (出来事には残さない)
            d = pdir(state, kind, "prompts")
            if d.exists() and not any(pdir(state, kind, "answers").glob("*.json")):
                shutil.rmtree(d)
        save(state)
        write_prompts(state, "season")
        export(state)
        print(f"* 年の集まりで家ごとに町の家を聞く節を {_yd(state['day'])} のお題から {s4.ASK_YEARS} 回使う (本人の言葉「{a.s4ask.strip()}」。村の人のお題には出さない)。"
              f"聞く年は「選ぶ人 2 年 0 人」で止めず、{_yd(s4.ask_start(state) + s4.ASK_YEARS * s4.YEAR)} に止めて相談する")
        print("再開した")
        return
    if a.cmd == "resume" and a.s3fix is not None:  # 2026-11-19: 燃える石の行の直し (s3.coal_fixed) を、いまの相談の日のお題から使う
        import s3  # noqa: E402
        h = ((state.get("era2") or {}).get("g7") or {}).get("hold") or {}
        if not s3.on(state) or h.get("why") != "consult" or s3._g(state).get("coal_fix") or not a.s3fix.strip():
            print("resume --s3fix はできない: S3 の相談 (HOLD consult) で止まっていない・もうつけた・言葉がない (何も変えない)")
            sys.exit(3)
        s3._g(state)["coal_fix"] = {"day": state["day"], "words": a.s3fix}
        state["hold"] = False
        state["era2"]["g7"]["hold"] = None
        for kind in ("season", "feeling"):  # この歩のお題 (答えはまだない) を、直しのあとの形で書き直す (出来事には残さない)
            d = pdir(state, kind, "prompts")
            if d.exists() and not any(pdir(state, kind, "answers").glob("*.json")):
                shutil.rmtree(d)
        save(state)
        if state["era2"]["g7"].get("ask"):
            write_prompts(state, "season")
        export(state)
        print(f"* 燃える石の行の直しを {_yd(state['day'])} のお題から使う (本人の言葉 2026-11-19 「{a.s3fix}」。村の人のお題には出さない)")
        print("再開した")
        return
    if a.cmd == "resume" and a.s3more is not None:  # 2026-11-18: S3 の入口から、そのまま何年か確かめる (印 g7.s3.more)
        import s3  # noqa: E402
        years = 3 if a.years is None else a.years
        why = s3.more_refusal(state, a.s3more, years) if (state.get("era2") or {}).get("g7") else "G7 より前"
        if why:
            print(f"resume --s3more はできない: {why} (何も変えない)")
            sys.exit(3)
        m = s3.mark_more(state, a.s3more, years)
        state["hold"] = False
        state["era2"]["g7"]["hold"] = None
        save(state)
        export(state)
        print(f"* S3 の入口から、{m['why']}。{m['from_year']}年〜{m['to_year']}年をそのまま回し、{_yd(m['until_day'])} の終わりに HOLD consult で止まる (村の人のお題には出さない)")
        print("再開した")
        return
    if a.cmd == "resume" and a.s3 is not None:  # 2026-11-17: Society 3.0 (案 A) を始める (印 g7.s3。docs/society_phase/S3_design.md)
        why = None
        parts = None
        if not (state.get("era2") or {}).get("g7") or "g15" not in state["era2"]["g7"]:
            why = "G15 でないので、Society 3.0 は始められない"
        else:
            import s3  # noqa: E402
            why = s3.refusal(state, a.s3)
            try:
                parts = s3.parse_parts(a.parts)
            except ValueError as ex:
                why = why or str(ex)
        if why:
            print(f"resume --s3 はできない: {why} (何も変えない)")
            sys.exit(3)
        g = s3.mark(state, a.s3, parts)
        state["hold"] = False
        state["era2"]["g7"]["hold"] = None
        for kind in ("season", "feeling"):  # この歩のお題 (答えはまだない) を、印のあとの形で書き直す (出来事には残さない)
            d = pdir(state, kind, "prompts")
            if d.exists() and not any(pdir(state, kind, "answers").glob("*.json")):
                shutil.rmtree(d)
        save(state)
        if state["era2"]["g7"].get("ask"):
            write_prompts(state, "season")
        export(state)
        print(f"* {g['why']} を {_yd(state['day'])}から始めた ({g['start_year']}年から数える)。部分: " + " / ".join(f"{k} {s3.PARTS[k]}" for k in g["parts"]))
        print("* 印と本人の言葉は、村の人のお題にも出来事にも出さない。止まるのは S3 の入口 (HOLD entrance) と相談 (HOLD consult) だけ")
        print("再開した")
        return
    if a.cmd == "resume" and a.unpush is not None:  # 2026-11-17: G15 の入口で、後押しを止めて村の人だけで確かめる (印 g7.g15.after。docs/society_phase/G15_push.md 7.)
        import g15  # noqa: E402
        years = 3 if a.years is None else a.years
        why = g15.unpush_refusal(state, a.unpush, years) if (state.get("era2") or {}).get("g7") else "G7 より前なので、後押しは止められない"
        if why:
            print(f"resume --unpush はできない: {why} (何も変えない)")
            sys.exit(3)
        af = g15.mark_unpush(state, a.unpush, years)
        state["hold"] = False
        state["era2"]["g7"]["hold"] = None
        save(state)
        export(state)
        print(f"* 作る側の後押しを {_yd(state['day'])}で止めた。{af['why']}。作業場・石のかまど・倉の燃える石・板・住まいは、そのまま残る (村の人のお題には出さない)")
        print(f"* {af['from_year']}年〜{af['to_year']}年の {years} 年を村の人だけで回す (G15 のまま。入口は記録に残っているので、もう止まらない)。"
              f"{_yd(af['until_day'])} の終わりに HOLD consult で止まる")
        print("再開した")
        return
    if a.cmd == "resume":
        code, why = _hold_text(state)
        if code in ("part_end", "wait", "entrance"):  # 部の終わり・待ち・入口では resume しない (G6 のまま止まらずに進まないように。4.E.2)
            print(f"一時停止中: {why}。resume では進めない (何も変えない)" + ("。次へは next_part (本人と決めてから)" if code != "entrance" else ""))
            sys.exit(3)
        if a.push is not None:  # 2026-11-16: G15 の 5 年の相談から、作る側の反実仮想の後押しを始める (印 g7.g15.push。docs/society_phase/G15_push.md)
            import g15  # noqa: E402
            why = g15.push_refusal(state, a.push) if (state.get("era2") or {}).get("g7") else "G7 より前なので、後押しはできない"
            try:
                levers = g15.parse_levers(a.levers)
            except ValueError as ex:
                why = why or str(ex)
            if why:
                print(f"resume --push はできない: {why} (何も変えない)")
                sys.exit(3)
            pu = g15.mark_push(state, a.push, levers)
        state["hold"] = False
        if (state.get("era2") or {}).get("g7"):
            state["era2"]["g7"]["hold"] = None
        save(state)
        export(state)
        if a.push is not None:
            print(f"* {pu['why']} を {_yd(state['day'])}から始めた。村の人の選んだことではない (村の人のお題には出さない)。"
                  f"手を回すのは「休む」の大人・「狩り」「採集」の半分まで・冬と春の「畑仕事」の 4 分の 1 まで (答えた人本人は動かさない)")
            print(f"* 後押しの手 (levers {','.join(pu['levers'])}): " + " / ".join(f"{k} {g15.LEVERS[k]}" for k in pu["levers"]))
        print("再開した")
        return
    if a.cmd == "who":  # 読むだけ (ワークフローのため。docs/society_phase/G7_design.md 4.E.5)
        e2 = state.get("era2") or {}
        g7 = e2.get("g7")
        code = _hold_text(state)[0]
        season_ok = bool(e2) and state["phase"] == "season"
        print(f"DAY {state['day']} {state['phase']} {bool(state.get('hold'))}")
        print(f"PHASE {state.get('era')}")
        print(f"HOLD {code or 'none'}")
        print(f"MODE {'year' if g7 else 'season'}")
        print(f"MEET {(g7.get('ask') or 'none') if g7 else '季節' if season_ok else 'none'}")
        meet = season_ok and (not g7 or bool(g7.get("ask")))  # G7: 答える人がいるのは集まりの歩だけ
        print("NAMES " + (" ".join(era2.answerers(state)) if meet else ""))
        print("FEEL " + (" ".join(era2.feelers(state)) if meet else ""))
        c = ((g7 or {}).get("region") or {}).get("councils") or {}  # G7: まわりの集落の集まり (分かれ目の年の、年の終わりの歩だけ)
        print("COUNCIL " + (" ".join(sorted(c.get("ask", []), key=lambda x: int(x[1:]))) if meet and c.get("day") == state["day"] else ""))
        ow = office.waiting(state) if meet else None
        if ow and (pdir(state, office.KIND, "prompts") / f"{ow}.md").exists():  # 記録と案の係 (写しの村で係のお題を書いた歩だけ。本物の村では出ない): ワークフローは、この人の答えと step.py office_read を先にする
            print(f"OFFICE {ow}")  # ASKLOG の前に出す (読む役が最後の行を落としても、ASKLOG があれば、この行も届いている)
        print(f"ASKLOG {'ask_why_log' in e2}")
        return
    if a.cmd == "next_part":  # 部の終わり (か次の G を待つ) から、次の部 (次の G) に入る (docs/society_phase/G7_design.md 4.E.1)
        why = _next_part_refusal(state, a.fill, a.closed, a.decided)
        if why:
            print(f"next_part はできない: {why} (何も変えない)")
            sys.exit(3)
        import g7  # noqa: E402  (G7 から働く仕組み。G6 までは読みこまない)
        if a.closed is not None and state["era"] == "G14":  # G14 を本人の決めで閉じる (2026-11-14 G14_design.md 14.): 次の G には入らず、第 7 部の終わり (HOLD part_end) で止める
            if a.world is not None or a.count is not None:
                print("next_part はできない: --world と --count は G7 に入るときだけ (何も変えない)")
                sys.exit(3)
            c = g7.close_g14(state, a.closed.strip())
            save(state)
            export(state)
            _records(None)  # 記録を作り直す (控えの行は足さない)
            print(f"* G14 (町と商業): 3 つの条件はそろわないまま、本人の決めで閉じた ({_yd(c['day'])}。第 {c['part_end']} 部「{era2.PARTS.get(c['part_end'], '')}」もここで終わった。"
                  + "・".join(f"{k} {_yd(c['c'][k]) if c['c'][k] is not None else 'まだ'}" for k in ("c1", "c2", "c3"))
                  + f"・F {'・'.join(k for k, v in sorted(c['reached'].items()) if v is not None) or 'まだ'}・"
                  f"町の家 {(c['town'] or {}).get('houses', 0)} ({(c['town'] or {}).get('people', 0)} 人)・市へ運んだ {c['market']['trips']} 回・"
                  f"書きつけ {sum(c['notes'].values())}・仲間 {c['guilds']['active']}・水の輪 {c['mills']} (回っている {c['mills_running']})・"
                  f"読める人 {'・'.join(c['readers']) or 'いない'})")
            print(f"* 第 {c['part_end']} 部の終わり (G14): 本人の決めで閉じた → 一時停止 (第 {c['part_end']} 部のまとめ待ち。次の G のコードはまだない)。"
                  f"この日のお題 ({state['day']} 日目) はそのまま (答えは集めない)")
            print("HOLD part_end")  # ワークフローが読む機械用の 1 行
            _records_exit()
            return
        nxt = era2.ORDER2[era2.ORDER2.index(state["era"]) + 1]
        if a.closed is not None and state["era"] == "G7":  # G7 を本人の決めで閉じた (2026-10-23 本人の決め。8519 日目): 閉じたことを残してから G8 に入る
            c = g7.close_g7(state, a.closed.strip())
            print(f"* G7 (王と役所): 3 つの条件はそろわないまま、本人の決めで閉じた ({_yd(c['day'])})")
        elif a.closed is not None and state["era"] == "G8":  # G8 を本人の決めで閉じた (2026-10-28 本人の決め。12599 日目): 閉じたことを残してから G9 に入る
            c = g7.close_g8(state, a.closed.strip())
            print(f"* G8 (外からの押し): 3 つの条件はそろわないまま、本人の決めで閉じた ({_yd(c['day'])})")
        elif a.closed is not None and state["era"] == "G9":  # G9 を本人の決めで閉じた (2026-11-04 本人の決め「お任せします」): 閉じたことを残してから G10 に入る
            c = g7.close_g9(state, a.closed.strip())
            print(f"* G9 (遠くとの商い): 3 つの条件はそろわないまま、本人の決めで閉じた ({_yd(c['day'])}。第 5 部もここで終わった。"
                  f"c1 {_yd(c['c1']) if c['c1'] is not None else 'まだ'}・F1 {_yd(c['f1']) if c['f1'] is not None else 'まだ'}・運ぶ人 {c['visits']} 回・"
                  f"替えた {c['deals']}・約束 {c['promises']}・赤い金属の道具 {c['tools']})")
        elif a.closed is not None and state["era"] == "G10":  # G10 を本人の決めで閉じた (2026-11-05 本人の決め「お任せします」): 閉じたことを残してから G11 に入る
            c = g7.close_g10(state, a.closed.strip())
            print(f"* G10 (鉄と広い国): 3 つの条件はそろわないまま、本人の決めで閉じた ({_yd(c['day'])}。部は終わらない。"
                  f"c1 {_yd(c['c'].get('c1')) if c['c'].get('c1') is not None else 'まだ'} (黒い金属のいちばん多い年 {round(c['iron_share_best'] * 10, 1):g} 割)・"
                  f"c2 {_yd(c['c'].get('c2')) if c['c'].get('c2') is not None else 'まだ'}・c3 {_yd(c['c'].get('c3')) if c['c'].get('c3') is not None else 'まだ'}・"
                  f"F {'・'.join(sorted(c['reached'])) or 'まだ'}・黒い金属の鎌 {c['made']} 本・作れる人 {'・'.join(c['smiths']) or 'いない'}・"
                  f"読める人 {'・'.join(c['readers_alive']) or 'いない'})")
        elif a.closed is not None and state["era"] == "G11":  # G11 を本人の決めで閉じた (2026-11-10 本人の決め): 閉じたことを残してから G12 に入る
            c = g7.close_g11(state, a.closed.strip())
            fl = sum(r.get("all", 0) for r in c["flows"].values())
            print(f"* G11 (お金と市場): 3 つの条件はそろわないまま、本人の決めで閉じた ({_yd(c['day'])}。部は終わらない。"
                  + "・".join(f"{k} {_yd(c['c'][k]) if c['c'][k] is not None else 'まだ'}" for k in ("c1", "c2", "c3"))
                  + f"・F {'・'.join(k for k, v in sorted(c['reached'].items()) if v is not None) or 'まだ'}・印のかたまり {c['made']} 個・"
                  f"よその集落との出し入れ {fl} 回・市 {c['markets']} 回・村の印 {(c['mark'] or {}).get('text') or 'なし'})")
        elif a.closed is None and state["era"] == "G12":  # G12 は 3 つの条件がそろって第 6 部が終わった (HOLD part_end。2026-11-12): 閉じた記録を残してから G13 に入る
            c = g7.close_g12(state)
            print(f"* G12 (大きな都と帝国): 3 つの条件がそろって終わった (第 6 部の終わり。{_yd((c['end'] or {}).get('day', c['day']))}。"
                  + "・".join(f"{k} {_yd(c['c'][k]) if c['c'][k] is not None else 'まだ'}" for k in ("c1", "c2", "c3"))
                  + f"・F {'・'.join(k for k, v in sorted(c['reached'].items()) if v is not None) or 'まだ'}・続いている倉の約束 {c['pacts']}・"
                  f"読める人 {'・'.join(c['readers']) or 'いない'}・村の人は地域の {round(c['city'] * 100)}%)")
        elif a.closed is None and state["era"] == "G13":  # G13 は 3 つの条件がそろって HOLD wait (2026-11-14): 閉じた記録を残してから G14 に入る
            c = g7.close_g13(state)
            print(f"* G13 (帝国のあとの農業社会): 3 つの条件がそろって終わった ({_yd((c['end'] or {}).get('day', c['day']))}。"
                  + "・".join(f"{k} {_yd(c['c'][k]) if c['c'][k] is not None else 'まだ'}" for k in ("c1", "c2", "c3"))
                  + f"・F {'・'.join(k for k, v in sorted(c['reached'].items()) if v is not None) or 'まだ'}・水の輪 {c['mills']} (回っている {c['mills_running']})・"
                  f"水の来る畑 {c['canal_cap']} つかみ分・続いている倉の約束 {c['pacts']}・読める人 {'・'.join(c['readers']) or 'いない'})")
        elif a.closed is not None:  # G6 を本人の決めで閉じた (町の条件がそろわないまま。2026-10-17): 閉じたことを残してから G7 に入る
            c = g7.close_g6(state, a.closed.strip())
            print(f"* 第 4 部の終わり (G6): 町の条件はそろわないまま、本人の決めで閉じた ({_yd(c['day'])}。記録の条件 "
                  f"{_yd(c['record']) if c['record'] is not None else 'まだ'})")
        if nxt == "G7":
            wo = [x.strip() for x in (a.world or "").split(",") if x.strip()]
            if set(wo) - set(g7.WORLD_KEYS) or (a.count is not None and a.count not in g7.COUNTS):
                print(f"next_part はできない: --world は {'・'.join(g7.WORLD_KEYS)}、--count は {'・'.join(g7.COUNTS)} だけ (何も変えない)")
                sys.exit(3)
            g = g7.enter(state, a.fill or 0.0, {k: True for k in wo} or None, a.count)
            if a.closed is not None:
                state["era_log"][-1]["g6_closed"] = state["day"]
        else:
            if a.world is not None or a.count is not None:
                print("next_part はできない: --world と --count は G7 に入るときだけ (G8 の世界は決まっている。g7.G8_WORLD) (何も変えない)")
                sys.exit(3)
            was = state["era"]
            g7.enter_next(state, a.decided.strip() if a.decided else None)
            g = state["era2"]["g7"]
            if a.closed is not None:
                state["era_log"][-1]["g7_closed" if was == "G7" else "g8_closed" if was == "G8" else "g9_closed" if was == "G9" else "g10_closed" if was == "G10"
                                      else "g11_closed"] = state["day"]
        for kind in ("season", "feeling"):  # 前の部のお題 (もうコミットしてある) を消して、新しい部のお題を書く (ask_why の作り直しと同じ)
            d = pdir(state, kind, "prompts")
            if d.exists():
                shutil.rmtree(d)
        save(state)
        write_prompts(state, "season")
        export(state)
        _records(None)  # 記録を作り直す (控えの行は足さない。控えは季節の終わりだけ)
        fl = (g.get("region") or {}).get("fill")
        print(f"* フェーズ {state['era']} ({era2.NAMES2[state['era']]}) に入った ({_yd(state['day'])}。G7 の史実のずれの直しは {g['fix_from']} 日目から)")
        if nxt == "G8":
            so = next(o for o in era2._g6(state)["others"] if o["id"] == g["strong"])
            print(f"* G8 の世界: 草原を砂地・逃げ場なし・悪い年 {g['world']['bad']}・段の数え方 {g['count']}。強い集落 {so['name']} ({so['id']}) {so['people']} 人 (ます {tuple(so['cell'])}。村から {region_dist(so)} ます)")
        if nxt == "G9":
            g9s = g["g9"]
            so = next((o for o in era2._g6(state)["others"] if o["id"] == g.get("strong")), None)
            print(f"* G9 の世界: G8 のまま (草原を砂地・逃げ場なし・悪い年 {g['world']['bad']}・段の数え方 {g['count']})。"
                  + (f"{so['name']} ({so['id']}) {so['people']} 人は残る。" if so else "")
                  + ("重い押しは切った (求めはふつうの量)。" if (g.get("heavy") or {}).get("end") == state["day"] else "")
                  + f"村の赤い金属の道具 {len(g9s['tools'])}。よその便りの札 2 枚を足した")
        if nxt == "G10":
            g10s = g["g10"]
            so = next((o for o in era2._g6(state)["others"] if o["id"] == g.get("strong")), None)
            import hints  # noqa: E402
            print(f"* G10 の世界: G9 のまま (草原を砂地・逃げ場なし・悪い年 {g['world']['bad']}・段の数え方 {g['count']}・遠くの町の運ぶ人の重み {hints.far_weight(state)})。"
                  + (f"{so['name']} ({so['id']}) {so['people']} 人は残る。" if so else "")
                  + f"村の赤い金属の道具 {len([t for t in g['g9']['tools'] if t['gone'] is None])} ({g['g9']['use']['choice']})。よその便りの札 1 枚を足した。"
                  + f"入る日に開いた札: {'・'.join(g10s['opened']) or 'なし'}")
        if nxt == "G11":
            g11s = g["g11"]
            so = next((o for o in era2._g6(state)["others"] if o["id"] == g.get("strong")), None)
            import hints  # noqa: E402
            import g10  # noqa: E402
            print(f"* G11 の世界: G10 のまま (草原を砂地・逃げ場なし・悪い年 {g['world']['bad']}・段の数え方 {g['count']}・遠くの町の運ぶ人の重み {hints.far_weight(state)})。"
                  + (f"{so['name']} ({so['id']}) {so['people']} 人は残る。" if so else "")
                  + f"黒い金属の鎌 {len(g10.iron_tools(state))} 本・作れる人 {'・'.join(g10.smiths_now(state)) or 'いない'}・読める人 {'・'.join(g10.readers(state)) or 'いない'}。"
                  + f"印のかたまりは入る日から作れる。札は足さない。答える家 {len(era2.answerers(state))} 人")
        if nxt == "G12":
            import hints  # noqa: E402
            import g10  # noqa: E402
            import g12  # noqa: E402
            print(f"* G12 の世界: G11 のまま (草原を砂地・逃げ場なし・悪い年 {g['world']['bad']}・段の数え方 {g['count']}・遠くの町の運ぶ人の重み {hints.far_weight(state)}。"
                  f"地域の貢ぎは 1 回払えないと切れるまま)。黒い金属の鎌 {len(g10.iron_tools(state))} 本・作れる人 {'・'.join(g10.smiths_now(state)) or 'いない'}・"
                  f"読める人 {'・'.join(g10.readers(state)) or 'いない'}。倉の約束・倉から助ける・帳は入る日から。札は足さない。答える家 {len(era2.answerers(state))} 人")
            print(f"* G12 の入る日: 村の倉 草の種 {era2._g6_have(state, '村', '草の種')} つかみ ({era2.store_days(state)} 日分)・"
                  f"この年に倉から出せる {g12.cap_left(state)[0]} つかみ・いま苦しい村 {len(g12.needy(state))}・倉の約束を受けてくれそうな村 {len(g12.candidates(state))} "
                  f"({'・'.join(o['id'] for o in g12.candidates(state))})")
        if nxt == "G13":
            import hints  # noqa: E402
            import g10  # noqa: E402
            import g12  # noqa: E402
            import g13  # noqa: E402
            print(f"* G13 の世界: G12 のまま (草原を砂地・逃げ場なし・悪い年 {g['world']['bad']}・段の数え方 {g['count']}・遠くの町の運ぶ人の重み {hints.far_weight(state)}。"
                  f"地域の貢ぎは 1 回払えないと切れるまま)。倉の約束 {sum(1 for p in g['g12']['pacts'].values() if g12._active(p))}・"
                  f"読める人 {'・'.join(g10.readers(state)) or 'いない'}。粉ひき・水の道・水の輪・約束の働き手は入る日から。札は足さない。答える家 {len(era2.answerers(state))} 人")
            print(f"* G13 の入る日: 札「{g13._card_name()}」[{g13.CARD}] {'を開いた' if g['g13']['opened'] is not None else 'は開いていない'}・"
                  f"知っている大人 {'・'.join(g13.knowers_alive(state)) or 'いない'}・粉ひきの手 1 日 約 {g13.grind_people(state)} 人分・"
                  f"秋にまいた草の種 {g13._sown_last(state)} つかみ・地域の集落 {len(g13.settlements(state))}・答える家に足した家 {'・'.join(g13.key_houses(state)) or 'なし'}")
        if nxt == "G14":
            import g10  # noqa: E402
            import g13  # noqa: E402
            import g14  # noqa: E402
            import hints  # noqa: E402
            town, ppl, reg, _ = g14.town_now(state)
            print(f"* G14 の世界: G13 のまま (草原を砂地・逃げ場なし・悪い年 {g['world']['bad']}・段の数え方 {g['count']}・遠くの町の運ぶ人の重み {hints.far_weight(state)}。"
                  f"地域の貢ぎは 1 回払えないと切れるまま)。水の輪 {len(g['g13']['mill']['mills'])}・水の来る畑 {g['g13']['canal']['cap']} つかみ分・"
                  f"読める人 {'・'.join(g10.readers(state)) or 'いない'}。市へ運ぶ・書きつけ・仲間は入る日から。病の札 {g14.CARD_PLAGUE} を足した "
                  f"(札の表 {g['hints']['cards_sha'][:12]}…)。答える家 {len(era2.answerers(state))} 人")
            print(f"* G14 の入る日: 町の家 {len(town)} ({ppl} 人。地域の人 {reg})・いま市へ運べる村 {len(g14.market_places(state))} "
                  f"({'・'.join(o['id'] for o in g14.market_places(state)[:8])})・書きつけを受けてくれそうな村 {len(g14.note_places(state))}・"
                  f"仲間を結べる仕事 {'・'.join(f'{j} {len(e)} 人' for j, e in g14.open_jobs(state).items()) or 'なし'}・"
                  f"札「職人の誓い」を知っている大人 {'・'.join(g14.knowers_alive(state)) or 'いない'}・"
                  f"村の倉の土器 {era2._g6_have(state, '村', '土器')}・鎌 {era2._g6_have(state, '村', '鎌')}・答える家に足した家 {'・'.join(g14.key_houses(state)) or 'なし'}")
        if nxt == "G15":
            import g10  # noqa: E402
            import g13  # noqa: E402
            import g15  # noqa: E402
            import hints  # noqa: E402
            t = g["g15"]
            nc = t.get("newcomer") or {}
            print(f"* G15 の世界: G14 のまま (草原を砂地・逃げ場なし・悪い年 {g['world']['bad']}・段の数え方 {g['count']}・遠くの町の運ぶ人の重み {hints.far_weight(state)})。"
                  f"燃える石の層を {t['coal']['place'] or '置かない'} に置いた ({t['coal']['why']})。話の札 3 枚 (H14-03〜05) を足した (札の表 {g['hints']['cards_sha'][:12]}…)。"
                  f"本人の決め: {t.get('decided')}")
            print(f"* G15 の新しい人: {nc.get('name', 'なし')} ({nc.get('sex', '-')}・{nc.get('age', '-')} 才。{nc.get('household', '-')} を立てた。{nc.get('why', '')}。"
                  f"答えるモデル {nc.get('model', '-')}。読み書きできる・札「{g13._card_name()}」[{g13.CARD}] を知っている → 水の輪を建てられる {g13.mill_ready(state)})")
            print(f"* G15 の入る日: 水の輪 {len(g['g13']['mill']['mills'])} (回っている {len(g13.mills_running(state))}・粉ひきに残す {g15.grind_need(state)})・"
                  f"作業場にできる輪 {len(g15.candidates(state))}・読める人 {'・'.join(g10.readers(state)) or 'いない'}・黒い金属の腕のある人 {'・'.join(g10.smiths_now(state)) or 'いない'}・"
                  f"答える家 {len(era2.answerers(state))} 人・答える家に足した家 {'・'.join(g15.key_houses(state)) or 'なし'}")
        if nxt == "G7":
            print(f"* まわりの集落: {len(era2._g6(state)['others'])} (はじめに置いた集落 {len(fl['placed'])}・{fl['people']} 人。地域の人数を K の {fl['share']:.0%} に)"
                  if fl else f"* まわりの集落: {len(era2._g6(state)['others'])} (はじめの集落は置かなかった。--fill なし = 今のまま)")
        print("次: 答えを集めて season")
        _records_exit()
        return
    if a.cmd == "refresh_prompts":  # 2026-11-05 (本人の決め「直して 5 年続ける」): 答えのない集まりの歩のお題を、今のコードで書き直す (日は進めない)
        why = _refresh_refusal(state, a.why)
        if why:
            print(f"refresh_prompts はできない: {why} (何も変えない)")
            sys.exit(3)
        import g7  # noqa: E402
        import g10  # noqa: E402
        if g10.on(state):
            g10.mark_fix(state, a.why.strip())  # 直しの日 (g10.G10_FIX_FROM) なら、この歩から直しを入れる (g7.g10.fix)
        if "g11" in state["era2"]["g7"]:  # G10 までは g11.py を読みこまない
            import g11  # noqa: E402
            g11.mark_fix(state, a.why.strip())  # 2026-11-06: G11 の直しの日 (g11.G11_FIX_FROM) なら、この歩から直し ①〜③ を入れる (g7.g11.fix)
            g11.mark_trust_fix(state, a.why.strip())  # 2026-11-06: 信頼の直しの日 (era2.TRUST_FIX_FROM) なら、この歩からお題の行を直す (g7.g11.trust_fix)
        if "g12" in (state["era2"].get("g7") or {}):  # G11 までは g12.py を読みこまない
            import g12  # noqa: E402
            g12.mark_prompt_fix(state, a.why.strip())  # 2026-11-11: G12 のお題の直しの日 (g12.G12_PROMPT_FROM) なら、この歩から「いま」の前の短い節を入れる (g7.g12.prompt_fix)
        if "g14" in (state["era2"].get("g7") or {}):  # G13 までは g14.py を読みこまない
            import g14  # noqa: E402
            g14.mark_prompt_fix(state, a.why.strip())  # 2026-11-14: G14 のお題の直しの日 (g14.G14_PROMPT_FROM) なら、この歩から短い節の直しと note・guild の欄を入れる (g7.g14.prompt_fix)
            g14.mark_keep_fix(state, a.why.strip())  # 2026-11-14: 続けることの年の直しの日 (g14.G14_KEEP_FROM) なら、この歩から年の集まりの「続けること」を次の年の残りにする (g7.g14.keep_fix)
        g7.mark_method8(state, a.why.strip())  # 2026-11-15: 第 8 部の前の方法の直し (g7.METHOD8_FROM 以後。G15 に入れば印なしでも効く)。この歩から年の数・答えの形の欄・写しの記録・水の輪の直しを入れる (g7.method8)
        g7.mark_feel_cap(state, a.why.strip())  # 2026-11-07: 気持ちの席の日 (g7.FEEL_CAP_FROM) なら、この歩から気持ちのお題を席の数までにする (g7.feel_cap)
        added = g7.g10_sample_add(state) if g10.fixed(state) else []  # ③ 作れる人・試している人の家を、答える家に足す (年の終わりの見本の選びのあとと同じ)
        if added:
            g7.donors(state)
        world.log(state, "区切り", None, f"お題を書き直した ({a.why.strip()})", refresh=True, why=a.why.strip(), added=added)
        for kind in ("season", "feeling"):  # 前のお題 (答えはない) を消して書き直す (next_part と同じ)
            d = pdir(state, kind, "prompts")
            if d.exists():
                shutil.rmtree(d)
        save(state)
        write_prompts(state, "season")
        export(state)
        _records(None)  # 記録を作り直す (控えの行は足さない)
        print(f"* {_yd(state['day'])}のお題を書き直した ({a.why.strip()})" + (f"。答える家に足した: {'・'.join(added)}" if added else "")
              + (f"。答える人 {len(era2.answerers(state))}・気持ち {len(era2.feelers(state))}" if g7.feel_capped(state) else ""))
        _records_exit()
        return
    if a.cmd == "slim_app":  # 2026-11-05 (docs/society_phase/data_size_plan.md 案 A): APP_SLIM_FROM の日に、app_data.json を今から軽い形にする (日・お題・世界は変えない)
        why = _slim_refusal(state, a.why)
        if why:
            print(f"slim_app はできない: {why} (何も変えない)")
            sys.exit(3)
        if "app_slim" in state:
            print(f"app_data.json は、もう軽い形 ({state['app_slim']['day']} 日目から。何も変えない)")
            return
        state["app_slim"] = {"day": state["day"], "why": a.why.strip()}  # 印だけ。世界の進み方・お題は読まない (export だけが読む)
        save(state)
        export(state)
        _records(None)  # 記録を作り直す (控えの行は足さない。人の季節の行は年ごとのファイルになる)
        print(f"* {_yd(state['day'])}から app_data.json を軽い形にした ({a.why.strip()})")
        _records_exit()
        return
    if a.cmd == "slim_trust":  # 2026-11-06 (docs/society_phase/state_size_plan.md 案 A): TRUST_SPARSE_FROM の日に、state.json の信頼の表から 0 を外す (日・お題・世界は変えない)
        if "trust_sparse" in state:
            print(f"信頼の表は、もう 0 を外した形 ({state['trust_sparse']['day']} 日目から。何も変えない)")
            return
        why = _trust_refusal(state, a.why)
        if why:
            print(f"slim_trust はできない: {why} (何も変えない)")
            sys.exit(3)
        n = slim_trust(state, a.why)
        save(state)
        export(state)
        _records(None)  # 記録を作り直す (控えの行は足さない。信頼の表は読まないので同じになる)
        print(f"* {_yd(state['day'])}から信頼の表の 0 を外した ({n} 組。{a.why.strip()})")
        _records_exit()
        return
    if a.cmd == "cards":  # G7: よその便りの札の表を足した・直したとき (docs/society_phase/G7_design.md 4.C.1)。出来事「区切り」と新しいハッシュを残す
        if not (state.get("era2") or {}).get("g7"):
            sys.exit("G7 に入っていないので、札の表のハッシュはまだない (G7 に入る日に残す)")
        if not (a.onoff or "").strip():
            sys.exit('札の表を直したわけを書く (step.py cards "<note>")')
        import hints  # noqa: E402
        if not hints.cards_changed(state):
            print("札の表は変わっていない (何も変えない)")
            return
        why = hints.cards_note(state, a.onoff.strip())
        if why:
            sys.exit(why)
        save(state)
        export(state)
        print(f"札の表のハッシュを新しくした ({state['era2']['g7']['hints']['cards_sha'][:12]}…)。出来事「区切り」に残した")
        return
    if a.cmd == "law_fix":  # 2026-11-28 (本人の決め「直す」): 掟の票を家の大人の数で重くして数え、お題の提案はこの 1 年のものだけにする。g7.law_fix に日を残す
        g = state["era2"].get("g7")
        if g is None:
            sys.exit("law_fix は G7 から (家の代表だけが答える村) の直し")
        if g.get("law_fix") is not None:
            print(f"掟の直しは、もう入っている ({g['law_fix']} 日目から。何も変えない)")
            return
        g["law_fix"] = state["day"]
        save(state)
        print(f"掟の直しを入れた ({state['day']} 日目から): 掟の票は家の大人の数で重く数える・お題の提案はこの 1 年のものだけ。"
              "すでに書いたお題には入っていないので、step.py refresh_prompts で書き直す")
        return
    if a.cmd == "bard_add":  # 2026-12-16 (本人「吟遊詩人的なのも欲しい」「お任せします」): 作る側が語り継ぐ人を 1 人入れる (印 g7.bard。bard.py)。1 回だけ
        import bard  # noqa: E402
        why = bard.refusal(state, a.why)
        if why:
            sys.exit(f"bard_add は入れない: {why}")
        m = bard.mark(state, a.why)
        save(state)
        print(f"* 語り継ぐ人 {m['name']} ({m['sex']}・{m['age']} 才。{m['household']} を立てた) を {state['day'] + 1} 日目から入れた。{m['setting']}。"
              f"語れる話 {len(m['stories'])} 種。本人の言葉: {m['why']}。すでに書いたお題には入っていないので、step.py refresh_prompts --why \"...\" で書き直す")
        return
    if a.cmd == "slim_prompts":  # 2026-12-01 (本人の決め「1 年の走りを安くする」): お題の長い並びを短くする (prompt_slim.py)。g7.slim に日を残す
        g = state["era2"].get("g7")
        if g is None:
            sys.exit("slim_prompts は G7 から (家の代表だけが答える村) の直し")
        if g.get("slim") is not None:
            print(f"お題を短くする印は、もう入っている ({g['slim']} 日目から。何も変えない)")
            return
        g["slim"] = state["day"]
        save(state)
        print(f"お題を短くする印を入れた ({state['day']} 日目から): 村の大人・子・畑・家ごとの並びと年の名前などを、代表 1 人に要る分にする。"
              "すでに書いたお題には入っていないので、step.py refresh_prompts --why \"...\" で書き直す")
        return
    if a.cmd == "heavy":  # 2026-10-25 (本人の決め): G8 の続き「重い押し」。g7.heavy に残し、出来事「集落」を書く。世界の乱数は引かない
        import g7  # noqa: E402
        if a.onoff != "on":
            sys.exit("heavy には on を書く (step.py heavy on。重い押しは、入れたら 1 回の走りの中では消さない)")
        why = g7.heavy_refusal(state)
        if why:
            print(f"heavy はできない: {why} (何も変えない)")
            sys.exit(3)
        if state["era2"]["g7"].get("heavy"):
            print(f"重い押しは、もう入っている ({_yd(state['era2']['g7']['heavy']['day'])}から。何も変えない)")
            return
        answered = any(pdir(state, "season", "answers").glob("*.json")) or any(pdir(state, "feeling", "answers").glob("*.json"))
        q = g7.heavy_on(state, g7.HEAVY_SHARE, answered)
        save(state)
        if not answered:
            write_prompts(state, "season")  # 今の歩のお題を書き直す (重い押しの出来事と、「増やせ」の求め)
        export(state)
        _records(None)  # 記録を作り直す (控えの行は足さない)
        print(f"* 重い押しを入れた ({_yd(state['day'])}): 強い集落の村への求めは、村の去年の刈り入れの {round(g7.HEAVY_SHARE * 10)} 割")
        print(f"* {q['to']} への「増やせ」の求め [{q['id']}]: 毎年 草の種 {q['what']['草の種']} つかみ (いま [{q['raise']}] で {q['old']['草の種']} つかみ。"
              f"この 1 年の刈り入れ {q['harvest']} つかみ)。この年の集まりで答える" if q else
              "* 「増やせ」の求めは、次の年の終わりに出す (今は年の集まりの答えを待つ歩でないか、もう答えがある。か、村が払っていない・強さが足りない)")
        _records_exit()
        return
    if a.cmd == "far_rate":  # 2026-10-29 (本人の決め「来る見込みを 5 割に」): 遠くの町の運ぶ人の重み。g7.g9.far_rate に残し、出来事「目盛り」(村は見ない) を書く
        #   世界の乱数の列にはさわらない。お題は変わらない (お題の文は「ときどき来る」のまま。便りは次の季節の終わりから届く) ので書き直さない
        try:
            rate = float(a.onoff)
        except (TypeError, ValueError):
            sys.exit("far_rate には重みを書く (step.py far_rate 0.5)")
        if not (state.get("era2") or {}).get("g7") or "g9" not in state["era2"]["g7"]:
            print(f"far_rate はできない: 遠くの町の運ぶ人の見込みは G9 のときだけ (今は {state.get('era')}) (何も変えない)")
            sys.exit(3)
        import g9  # noqa: E402
        why = g9.far_rate_refusal(state, rate)
        if why:
            print(f"far_rate はできない: {why} (何も変えない)")
            sys.exit(3)
        row = g9.set_far_rate(state, rate, FAR_RATE_NOTE)
        if row is None:
            print(f"遠くの町の運ぶ人の重みは、もう {rate} (何も変えない)")
            return
        save(state)
        export(state)
        _records(None)  # 記録を作り直す (控えの行は足さない)
        t = row.get("topup")
        print(f"* 遠くの町の運ぶ人の 1 年の見込み (重み) を {row['was']} から {rate} にした ({_yd(state['day'])}から)")
        print(f"* この日に引いた次の年の便りに、差 {t['lam']} で遠くの商人を引き足した: {t['n']} 人" + (f" ({'・'.join(t['rows'])})" if t["rows"] else "")
              if t else "* 次の年の便りは、次の年の終わりに新しい重みで引く")
        print("お題は書き直していない (変わらない)")
        _records_exit()
        return
    if a.cmd == "office":  # 2026-11-28 記録と案の係: 写しの村だけ。係を g7.office に置く (乱数・世界の物にはさわらない。docs/society_phase/office_design.md)
        why = office.refusal(state, DATA, REAL_DATA)
        if why:
            print(f"office はできない: {why} (何も変えない)")
            sys.exit(3)
        row = office.turn_on(state, a.note or office.NOTE, DATA)
        if row is None:
            print("係は、もういる (何も変えない)")
            return
        f = office.write_prompt(state, lambda kind: pdir(state, kind, "prompts")) if not state.get("hold") else None
        if f:
            pdir(state, office.KIND, "answers").mkdir(parents=True, exist_ok=True)
        save(state)
        print(f"* 記録と案の係を置いた ({_yd(state['day'])}から)。係: {row['clerk'] or 'いない (読み書きできる大人がいない)'}。"
              f"書きつけ {len(row['book'])} 年分" + (f"。係のお題: {f.relative_to(DATA.parent)} (答えたら step.py office_read)" if f else ""))
        return
    if a.cmd == "office_read":  # 2026-11-28 記録と案の係: 係の答えを読み、案を掟の案に入れて、この歩のお題を書き直す (集まりの答えがまだないときだけ)
        if not office.on(state):
            print("office_read はできない: 係のいない村 (何も変えない)")
            sys.exit(3)
        who = office.waiting(state)
        if not who or not (pdir(state, office.KIND, "prompts") / f"{who}.md").exists():
            print("office_read はできない: この歩に読む係の答えはない (もう読んだか、係のお題がない。何も変えない)")
            sys.exit(3)
        have = [f.name for kind in ("season", "feeling") for f in sorted(pdir(state, kind, "answers").glob("*.json"))]
        if have:
            print(f"office_read はできない: 集まりの答えがもうある ({len(have)} 通)。係の案は出さずに進む (season が「読まなかった」と残す)")
            sys.exit(3)
        f = pdir(state, office.KIND, "answers") / f"{who}.json"
        rows = office.read_answer(state, f.read_text(encoding="utf-8") if f.exists() else "")
        save(state)
        write_prompts(state, "season")  # 係の案の節を足して、この歩のお題を書き直す (係のお題は書き直さない)
        export(state)
        print(f"* 係 {who} の答えを読んだ" + ("" if f.exists() else " (答えがなかった)") + f": 案 {sum(r['status'] == '出した' for r in rows)} つを集まりに出した"
              + (f" (根拠なしで出さなかった {sum(r['status'] == '根拠なし' for r in rows)})" if any(r['status'] == '根拠なし' for r in rows) else ""))
        for r in rows:
            print(f"* [{r['law'] or '-'}] {r['status']}: {r['text'][:80]}")
        return
    if a.cmd == "exp4":  # 2026-10-31 論文 2・実験 4: 写しの村だけ。取るかを選ぶ組を g7.exp4 に残す (乱数・出来事にはさわらない)
        why = exp4.refusal(state, a.onoff, DATA, Path(__file__).parent / "data")
        if why:
            print(f"exp4 はできない: {why} (何も変えない)")
            sys.exit(3)
        row = exp4.set_arm(state, a.onoff, a.note or EXP4_NOTE)
        if row is None:
            print(f"組は、もう {a.onoff} (何も変えない)")
            return
        save(state)
        answered = any(pdir(state, "season", "answers").glob("*.json"))
        if not answered:
            write_prompts(state, "season")  # 今の歩のお題を書き直す (足りない家の人に、選びの節と欄を足す)
        print(f"* 実験 4 の組を {a.onoff} ({exp4.ARM_WORDS[a.onoff]}) にした ({_yd(state['day'])}から)。"
              + ("今の歩のお題を書き直した" if not answered else "今の歩はもう答えがあるので、お題は次の歩から"))
        return
    if a.cmd == "exp3":  # 2026-10-30 論文 2・実験 3: 写しの村だけ。お題の節の組を g7.exp3 に残す (世界・乱数・出来事にはさわらない)
        why = exp3.refusal(state, a.onoff, DATA, Path(__file__).parent / "data")
        if not why and exp4.on(state):  # 2026-10-31: 実験 4 の写しには、実験 3 の組を入れない
            why = f"実験 4 の組 {exp4.arm(state)} の写しには入れない"
        if why:
            print(f"exp3 はできない: {why} (何も変えない)")
            sys.exit(3)
        row = exp3.set_arm(state, a.onoff, a.note or EXP3_NOTE)
        if row is None:
            print(f"組は、もう {a.onoff} (何も変えない)")
            return
        save(state)
        answered = any(pdir(state, "season", "answers").glob("*.json"))
        if not answered:
            write_prompts(state, "season")  # 今の歩のお題を書き直す (A0 なら前と同じ文)
        print(f"* 実験 3 の組を {a.onoff} ({exp3.ARM_WORDS[a.onoff]}) にした ({_yd(state['day'])}から)。"
              + ("今の歩のお題を書き直した" if not answered else "今の歩はもう答えがあるので、お題は次の歩から"))
        return
    if a.cmd == "ask_why":  # 2026-10-14 (本人が決めた。docs/humanity の D09 の段階 1): 季節のお題で、主な仕事にした理由を一言たずねる
        #   このコマンドは世界 (乱数・出来事・蓄え) を変えない。why は世界の計算には使わない (同じ答えなら同じ世界。お題が変わるので、村の人の答えは変わりうる)。
        #   まだだれも答えていなければ、今の季節のお題から
        e2 = state.get("era2")
        if not e2:
            sys.exit("Society 2.0 が始まっていないので、仕事の理由はたずねられない")
        on = a.onoff != "off"
        what = "仕事の理由をたずねる" if on else "仕事の理由をたずねるのをやめる"
        past = e2.get("ask_why_log") or []  # 切り替えの控え: [その日のお題から, たずねるか] の並び (記録が、季節ごとにお題に理由の欄があったかを読む)
        if bool(e2.get("ask_why")) == on:
            print(f"仕事の理由は、もうたずねている ({past[-1][0] if past else '?'} 日目のお題から。何も変えない)" if on
                  else "仕事の理由は、たずねていない (何も変えない)")
            return
        now = state["phase"] == "season" and not any(pdir(state, "season", "answers").glob("*.json"))
        # もう答えがあれば、お題はそのままで、次の季節のはじめのお題 (季節の終わりの日に書く) から。途中で集まり直しても、記録は季節のはじめの答えから読む
        day = state["day"] if now else (state["day"] + 1) // era2.SEASON_DAYS * era2.SEASON_DAYS + era2.SEASON_DAYS - 1
        e2["ask_why"] = on
        e2["ask_why_log"] = past + [[day, on]]
        save(state)
        if now:
            write_prompts(state, "season")  # 今の季節のお題を作り直す (気持ちのお題は前と同じ)
        print(f"{what}: {day} 日目のお題から" + ("" if now else " (今の季節は、もう答えがあるので、お題はそのまま)"))
        return
    if a.cmd == "start2":  # Society 2.0 を始める (F6 の世界を引きつぐ)
        if state.get("era2"):
            sys.exit("Society 2.0 はもう始まっている")
        era2.start(state)
        state["era2"]["last_first"] = state["next_event"]
        era2.check(state)
        save(state)
        write_prompts(state, "season")
        export(state)
        return
    if a.cmd == "season":
        if state["phase"] != "season":
            sys.exit(f"今の段階は {state['phase']} です")
        if state.get("hold"):
            code, why = _hold_text(state)
            print(f"一時停止中: {why}。進めない")
            print(f"HOLD {code}")  # ワークフローが読む機械用の 1 行 (行の頭から。4.E.2)
            sys.exit(3)
        if (state.get("era2") or {}).get("g7"):  # G7: 札の表 (よその便り) が G7 に入った日 (か step.py cards の日) と同じか (docs/society_phase/G7_design.md 4.C.1)
            import hints  # noqa: E402
            why = hints.cards_changed(state)
            if why:
                print(f"{why}。直したなら、わけを書いて step.py cards \"<note>\" を動かしてから進める (何も変えない)")
                sys.exit(5)
        before = state["next_event"]  # G5: 季節の集まりで起きたこと (収める・裁き・罰・祭り・まとめ役) は、30 日を進める前の出来事
        if hasattr(era2, "take_notes"):
            try:
                era2.take_notes()  # 記録のための書きとめ: 前のものを捨てる
            except Exception as ex:  # 記録の失敗で、世界を止めない
                print(f"記録: 書きとめを空にできなかった ({type(ex).__name__}: {ex})")
        g7 = _g7(state)
        met = not g7 or bool(state["era2"]["g7"].get("ask"))  # G7: 集まりの歩 (年の集まり・寄る季節・集まり直し・秋の集まり) か
        if g7 and not met:  # G7 の答えのない季節: 年の答えの、この季節の予定と 1 年の方針で進む (docs/society_phase/G7_design.md 4.A.6)
            print(f"この季節は集まらない (年の集まり {g7.plan_day(state)} 日目の予定と方針で進む)")
            g7.apply_plan(state)
        else:
            feels = read_feelings(state)  # 代表を決める前の顔ぶれで読む (集まりで、まとめ役が変わることがあるため)
            if g7:  # G7 の集まりの歩: 見本の家の答えを、見本でない家に広げる (まわりの集落の集まりの答えも、ここで先に読む)
                ans = read_answers(state, "season")
                exp4.read_choices(state, ans, feels)  # 実験 4: お題に欄があった人の選び (組がなければ何もしない)
                office.before_meeting(state)  # 記録と案の係: 係の答えを読まなかった歩を残す (係がなければ何もしない)
                g7.apply_year(state, ans, read_councils(state))
                office.after_meeting(state)  # 記録と案の係: 係の案が決まったか・取り下げか (係がなければ何もしない)
                exp4.spread(state)  # 実験 4: 見本でない家の大人に、手本の家の代表の選びを広げる (組がなければ何もしない)
            else:
                era2.apply_answers(state, read_answers(state, "season"))
            era2.apply_feelings(state, feels)
        first = era2.simulate_season(state)
        state["era2"]["last_first"] = first
        if g7:
            g7.after_season(state, first, met)
        exp4.season_end(state)  # 実験 4: この歩で取った量を残す (組がなければ何もしない)
        office.season_end(state)  # 記録と案の係: 年の終わりなら書きつけと係の交代 (係がなければ何もしない)
        if not any(p["alive"] for p in state["people"]):
            snap = _snap(state, before, first)
            _archive(state)
            save(state)
            export(state)
            _records(snap)
            gone = [p for p in state["people"] if p.get("left")]
            print("生きている人がいない (亡くなった人と、村を出た人" + (f" {len(gone)} 人" if gone else " 0 人") + ")")
            sys.exit(4)
        r = era2.check(state)
        hold = None  # 一時停止したときの、機械用の言葉 (最後に「HOLD …」の 1 行で出す。4.E.2)
        if r == "end" and state["era"] == "G6":  # G6: 町と記録がそろった (「フェーズが…に進んだ」とは書かない。"end" も真なので、先に見る)
            state["hold"] = True
            g = state["era2"]["g6"]["end"]
            # 2026-10-16: 本人が「G を付け足していく。工業社会に行き着くまで」と決めた (2026-10-15) ので、残す文は「Society 2.0 の終わり」ではなく「第 4 部の終わり」にする
            #   (state.json は手で直さないので、G7 を足す前に変えておく。docs/society2_extension_plan.md)
            world.log(state, "フェーズ", None, f"第 4 部の終わり (G6): 町 ({g['town']} 日目) と記録 ({g['record']} 日目) がそろった (先にそろったのは {g['first']})。Society 2.0 は G7 から続ける")
            # 2026-10-17: ワークフローは、最後の機械用の 1 行「HOLD part_end」で止まる (tools/society2_seasons_workflow.js と同じコミットで変えた)。
            #   前の合図「Society 2.0 が終わった」は、もう出さない (第 4 部の終わりは Society 2.0 の終わりではない。2026-10-15 本人「G を付け足していく」)
            print(f"* 第 4 部の終わり (G6): 町 ({_yd(g['town'])}) と記録 ({_yd(g['record'])}) がそろった → 一時停止 (第 4 部のまとめ待ち。次の部へは next_part)")
            hold = "part_end"
        elif r is True:
            state["hold"] = True
            e = state["era_log"][-1]
            world.log(state, "フェーズ", None, f"フェーズが {e['era']} ({era2.NAMES2[e['era']]}) に進んだ")
            print(f"* フェーズが {e['era']} ({era2.NAMES2[e['era']]}) に進んだ → 一時停止 (評価待ち)")
            hold = "phase"
        elif r:  # G7 から: 部の終わり ("end")・工業の入口 ("entrance")・次の G を待つ ("wait")・止めて相談する ("consult")
            state["hold"] = True
            hold = _hold_text(state)[0]
            h = state["era2"]["g7"]["hold"]
            if r in ("end", "entrance"):  # 部の終わりは、G6 と同じく出来事に残す (待ちと相談は、作る側の都合なので残さない)
                n = era2.PART_END[h["era"]]
                world.log(state, "フェーズ", None, f"第 {n} 部の終わり ({h['era']}): {h['era']} の条件がそろった" + ("。工業の入口に着いた" if r == "entrance" else ""))
            print({"end": f"* 第 {era2.PART_END.get(h['era'])} 部の終わり ({h['era']}): {h['era']} の条件がそろった → 一時停止 (第 {era2.PART_END.get(h['era'])} 部のまとめ待ち。次の部へは next_part)",
                   "entrance": "* 工業の入口に着いた: Society 2.0 のまとめと、その先を本人と相談する → 一時停止 (next_part は受けつけない)",
                   "wait": f"* {h['era']} の条件がそろった: 次の G を作るまで一時停止 (次の G のコードを入れてから next_part)",
                   "consult": f"* 止めて相談する: {h.get('what', '')} → 一時停止 (相談のあと、続けるなら resume)"}[r])
        snap = _snap(state, before, first)  # 保存の前に読む (保存するのと同じ state)
        _archive(state)  # 年が変わっていれば、古い年をしまう (お題・控え・出来事の表示は、しまう前と同じ)
        save(state)
        write_prompts(state, "season")
        export(state)
        _records(snap)
        for e in state["events"]:
            if (e["id"] >= first and e["type"] in ("掟", "死", "生まれる", "加わる", "去る", "訪れる", "畑", "ヤギ", "大人になる", "フェーズ", "家族", "虫", "受けつぎ", "区切り",
                                                   "年の集まり", "よその便り", "きっかけ", "取り立て", "病")) \
                    or (e["id"] >= before and (e["type"] in era2.G5_EVENTS + era2.G6_EVENTS + era2.G7_EVENTS or e["type"] == "年の名前")):
                print("*", e["text"][:120])
        harv = sum((e.get("data") or {}).get("amount", 0) for e in state["events"] if e["id"] >= first and e["type"] == "収穫")
        if harv:
            print(f"* 畑で刈った草の種: 合わせて {harv} つかみ")
        i = state["era_info"]["indicators"]
        print(f"{state['day']} 日目まで進んだ / 人 {i['population']} (大人 {i['adults']}・子 {i['children']}) / ヤギ {i['goats']} / 育てた食べ物 {i['farm_share']}")
        if i.get("g5_stage"):
            print(f"G5 第 {i['g5_stage']} 段 / 家族 {i['households']} / まとめ役 {i['leader'] or 'いない'} / もめごと 残り {i['disputes_open']} "
                  f"(まとめ役なしで収めた {i['settled']}・まとめ役の裁き {i['judged']}) / 罰のある掟 {i['penalty_laws']}・罰 {i['penalties']} / "
                  f"祭り {i['feasts']} / 分かれた家 {i['fissions']} / 共同の仕事 {i['joint']} / 第 1 段 {'済み' if i['stage1'] else 'まだ'}")
        if i.get("g6_on"):
            print(f"G6 / 人 {i['population']} (大人 {i['adults']}) / 知っている村 {i['g6_known']} (この 4 季節に交換した村 {i['g6_partners']}・いちばん大きい相手 {i['g6_biggest']} 人) / "
                  f"交換の続いた季節 {i['g6_run']} / 交換 {i['g6_exchanges']}・返されていない貸し借り {i['g6_debts_open']} / G6 で加わった人 {i['g6_joined']} / "
                  f"印 {i['g6_seals']} 家・封のかけら {i['g6_sealings']} (封をした季節 {i['g6_seal_seasons']}) / 記録の道具 {i['g6_tools']} / 記録した季節 {i['g6_records']} / "
                  f"確かめた {i['g6_checked']} (板 {i['g6_checked_tablet']})・覚え違い {i['g6_misremember']} / 食べ物をとらない人 {i['g6_nonfood']} / "
                  f"町 {_yd(i['g6_town_day']) if i['g6_town_day'] is not None else 'まだ'} / 記録 {_yd(i['g6_record_day']) if i['g6_record_day'] is not None else 'まだ'}")
        if "g9_c1_day" in i:  # G9 (2026-10-29): G9 の条件と F (G7 の物差しは下の 2 行に、ならべて出す)
            G9 = state["era2"]["g7"]["g9"]
            print(f"G9 / 条件: 赤い金属の道具を使う {_yd(i['g9_c1_day']) if i['g9_c1_day'] is not None else 'まだ'} (この年 {i['g9_used_year']} 人日) / "
                  f"商人の家 {_yd(i['g9_c2_day']) if i['g9_c2_day'] is not None else 'まだ'} (交換に行った日のいちばん多い家 {i['g9_trip_days_max']} 日) / "
                  f"遠くとの約束を書く {_yd(i['g9_c3_day']) if i['g9_c3_day'] is not None else 'まだ'} / F {'・'.join(sorted(G9['reached'])) or 'まだ'} / "
                  f"赤い金属の道具 {i['g9_tools']} ({i['g9_use']}) / 遠くの運ぶ人 {i['g9_far_visits']} 回・約束 {i['g9_promises']} (書いた {i['g9_written']}・守り合った {i['g9_kept']})")
        if "g10_c1_day" in i:  # G10 (2026-11-04): G10 の条件と F (G9 の行と G7 の物差しは、ならべて出す)
            G10 = state["era2"]["g7"]["g10"]
            print(f"G10 / 条件: 黒い金属の道具を使う {_yd(i['g10_c1_day']) if i['g10_c1_day'] is not None else 'まだ'} (この年 刈った {i['g10_reap_all']} 人日のうち 黒い金属 {i['g10_reap_iron']}・赤い金属 {i['g10_reap_bronze']}) / "
                  f"字を読み書きできる人 {_yd(i['g10_c2_day']) if i['g10_c2_day'] is not None else 'まだ'} (読める大人 {i['g10_readers']}・記録をつける家の外 {i['g10_outside_readers']}) / "
                  f"広いまとまり {_yd(i['g10_c3_day']) if i['g10_c3_day'] is not None else 'まだ'} (いちばん深い段 {i['g10_region_maxD']}・{i['g10_region_top']}・{i['g10_region_members']} 集落) / "
                  f"F {'・'.join(sorted(G10['reached'])) or 'まだ'} / 黒い金属の鎌 {i['g10_iron_made']} 本 (使える {i['g10_iron_tools']}) / 字で比べた {i['g10_letters']} 回")
            pw = G10.get("path") or {}
            if pw and "g11_c1_day" not in i:
                y, row = max(pw.items(), key=lambda kv: int(kv[0]))
                print(f"G10 / 道の見張り ({y}年): 集まり {row['meetings']} 回のうち、条件 1 の道が出た {row['c1']} 回・条件 2 の道が出た {row['c2']} 回")
        if "g11_c1_day" in i:  # G11 (2026-11-05): G11 の条件と F・道の見張り (G10 の行はならべて出す)
            import g11  # noqa: E402
            G11 = state["era2"]["g7"]["g11"]
            print(f"G11 / 条件: 印のかたまりで払う {_yd(i['g11_c1_day']) if i['g11_c1_day'] is not None else 'まだ'} (この年 出し入れ {i['g11_flows_all']} 回のうち 印 {i['g11_flows_coin']}) / "
                  f"市の日 {_yd(i['g11_c2_day']) if i['g11_c2_day'] is not None else 'まだ'} (市の日 {i['g11_market_day'] or 'なし'}・この年 替えた市 {i['g11_markets']}) / "
                  f"印で貸して字で書く {_yd(i['g11_c3_day']) if i['g11_c3_day'] is not None else 'まだ'} (読める大人 {i['g11_readers']}) / "
                  f"F {'・'.join(sorted(G11['reached'])) or 'まだ'} / 村の印 {i['g11_mark'] or 'まだ'} / 印のかたまり 村 {i['g11_coins_village']}・印なし {i['g11_coins_unmarked']}・"
                  f"よそ {i['g11_coins_others']} (作った {i['g11_made']}) / 払い方 {G11['pay']['choice']}・引きかえ {G11['redeem']['choice']} / できなかった {i['g11_fails']} 回")
            pw = G11.get("path") or {}
            if pw and "g12_c1_day" not in i:  # G12 では、G11 の道の見張りは数えるだけ (止めない。行も出さない)
                y, row = max(pw.items(), key=lambda kv: int(kv[0]))
                who = "・".join(f"{k} {'・'.join(v[:4])}" for k, v in sorted((row.get("who") or {}).items()))
                print(f"G11 / 道の見張り ({y}年): 集まり {row['meetings']} 回。選べた答える人 (のべ) 条件 1 {row['c1']}・条件 2 {row['c2']}・条件 3 {row['c3']}・選んだ {row['chose']}"
                      + (f" ({who})" if who else ""))
            for t in (g11.report_lines(state) if "g12_c1_day" not in i else []):
                print(f"G11 / 報告: {t}")
        if "g12_c1_day" in i:  # G12 (2026-11-10): G12 の条件と F・道の見張り・報告 (G11 の条件の行はならべて出す)
            for t in (_g12_lines(state, i) if "g13_c1_day" not in i else _g12_lines(state, i)[:1]):  # G13 では、G12 の条件の行だけ (ならべて測る)
                print(t)
        if "g13_c1_day" in i:  # G13 (2026-11-12): G13 の条件と F・道の見張り・報告 (G14 では条件の行だけ)
            for t in (_g13_lines(state, i) if "g14_c1_day" not in i else _g13_lines(state, i)[:1]):
                print(t)
        if "g14_c1_day" in i:  # G14 (2026-11-14): G14 の条件と F・道の見張り・報告 (G15 では条件の行だけ)
            for t in (_g14_lines(state, i) if "g15_e1_day" not in i else _g14_lines(state, i)[:1]):
                print(t)
        if "g15_e1_day" in i:  # G15 (2026-11-15): 入口の 5 つと F・道の見張り・報告
            for t in _g15_lines(state, i):
                print(t)
        if i.get("g7_on"):
            print(f"{state['era']} / 役の人 {i['g7_role_people']} / まわりの集落 {i['g7_others']} (人 約 {i['g7_region_people']}) / "
                  f"{'G7 の物差し (ならべて測る)' if 'g9_c1_day' in i else '条件'}: 決める段 3 {_yd(i['g7_f3_day']) if i['g7_f3_day'] is not None else 'まだ'} / "
                  f"取り立ての記録 2 年 {_yd(i['g7_tribute2_day']) if i['g7_tribute2_day'] is not None else 'まだ'} / "
                  f"書いた決まりで裁く {_yd(i['g7_f4_day']) if i['g7_f4_day'] is not None else 'まだ'}")
            G = state["era2"]["g7"]
            led = (G.get("hints") or {}).get("ledger", [])
            ask = [k for k, v in sorted((G.get("stall") or {}).items()) if v.get("ask") and not v.get("done")]
            print(f"{state['era']} / 決める段 {i.get('g7_levels', 0)} (村は{i.get('g7_village', '外')}) / 取り立てを全部残せた年 {i.get('g7_tribute_years', 0)} / "
                  f"板に書いた掟 {i.get('g7_written_laws', 0)} / F {'・'.join(sorted(G.get('reached') or {})) or 'まだ'} / "
                  f"よその便り (村) 届いた {sum(1 for r in led if r['to'] == 'V0' and r['status'] in ('届いた', '忘れられた'))}・"
                  f"これから {sum(1 for r in led if r['to'] == 'V0' and r['status'] == '待つ')}"
                  + (f" / 8 年進まない条件 {'・'.join(ask)} (5 年ごとの報告で相談)" if ask else ""))
        if hold:
            print(f"HOLD {hold}")  # ワークフローが読む機械用の 1 行 (行の頭から。村の人の文 (出来事は「* 」で始まる) からは出ない。4.E.2)
        _records_exit()
        return
    if a.cmd == "day" and not any(p["alive"] for p in state["people"]):
        print("生きている人がいないので、進めない")
        sys.exit(4)
    if a.cmd == "day" and state.get("hold"):
        print(f"一時停止中: フェーズ {state.get('era')} に進んだので評価待ち。進めない (再開は resume)")
        sys.exit(3)
    if a.cmd != state["phase"]:
        sys.exit(f"今の段階は {state['phase']} です ({a.cmd} はまだできない)")
    if state.get("archive"):  # Society 1.0 の段階 (今は使わない) は、出来事をすべて読むので、しまった記録を戻してから (保存すると、しまう前の形になる)
        state = archive.full(state, DATA)

    if a.cmd == "day":
        ids = world.simulate_day(state)
        print(f"{state['day']} 日目: 出来事 {len(ids)} 件")
        state["phase"] = "evening"
        save(state)
        write_prompts(state, "evening")
    elif a.cmd == "evening":
        gives, tonight, stores, takes = characters.apply_evening(state, read_answers(state, "evening"))
        world.evening(state, gives, stores, takes)
        state["tonight"] = {n: h for n, h in tonight.items()}
        state["phase"] = "night"
        save(state)
        write_prompts(state, "night")
    elif a.cmd == "night":
        characters.apply_night(state, read_answers(state, "night"))
        state["phase"] = "day"
        state["tonight"] = {}
        if phase.check(state):
            state["hold"] = True
            e = state["era_log"][-1]
            world.log(state, "フェーズ", None, f"フェーズが {e['era']} ({phase.ERAS[e['era']]}) に進んだ")
            print(f"* フェーズが {e['era']} ({phase.ERAS[e['era']]}) に進んだ → 一時停止 (評価待ち)")
        save(state)
        export(state)
        for e in state["events"]:
            if e["day"] == state["day"] and e["type"] in ("掟", "死", "育つ"):
                print("*", e["text"])


if __name__ == "__main__":
    main()
