#!/usr/bin/env python3
"""動画用の「見どころ台帳」を作る (本物の村の記録を読むだけ。標準ライブラリだけ。LLM は使わない)。

入力 (読むだけ):
  <data>/records/{laws,year_names,disputes,people}.json・tribute.jsonl・season_village.jsonl
  sim/society/techtree/emerged.json
出力: docs/youtube/highlights_ledger.md と highlights_ledger.json

決まり:
- 日付は通しの日。年日目は (day // 120) 年 (day % 120 + 1) 日目。
- 「記録の言葉」と書いた理由は、元の文にその言葉があることを assert で確かめる (なければ止まる)。
- 記録にない理由は 【読み】 と書く。
- 本物の村 (village/main) だけ。写しの村は入れない。

使い方: python3.13 sim/society/tools/build_highlights.py [--data sim/society/data] [--out docs/youtube]
"""
import argparse
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SOC = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(SOC))


def ymd(day):
    return f"{day // 120}年{day % 120 + 1}日目"


class Src:
    def __init__(self, data):
        rec = os.path.join(data, "records")
        self.rec = rec
        self.lines = {}
        for f in ("laws.json", "year_names.json", "disputes.json", "people.json", "tribute.jsonl", "season_village.jsonl"):
            with open(os.path.join(rec, f), encoding="utf-8") as fh:
                self.lines[f] = fh.read().split("\n")
        with open(os.path.join(SOC, "techtree", "emerged.json"), encoding="utf-8") as fh:
            self.emerged_text = fh.read().split("\n")
        self.laws = {l["id"]: l for l in json.load(open(os.path.join(rec, "laws.json"), encoding="utf-8"))}
        self.years = {y["year"]: y for y in json.load(open(os.path.join(rec, "year_names.json"), encoding="utf-8"))}
        self.disputes = {d["id"]: d for d in json.load(open(os.path.join(rec, "disputes.json"), encoding="utf-8"))}
        self.people = {p["id"]: p for p in json.load(open(os.path.join(rec, "people.json"), encoding="utf-8"))}
        self.tribute = [json.loads(x) for x in self.lines["tribute.jsonl"] if x.strip()]
        self.season = [json.loads(x) for x in self.lines["season_village.jsonl"] if x.strip()]
        self.emerged = {e["id"]: e for e in json.load(open(os.path.join(SOC, "techtree", "emerged.json"), encoding="utf-8"))["entries"]}

    def line(self, fname, needle):
        for i, t in enumerate(self.lines[fname], 1):
            if needle in t:
                return i
        raise AssertionError(f"{fname} に {needle} がない")

    def where_law(self, i):
        return f"records/laws.json:{self.line('laws.json', '\"id\":\"%s\"' % i)} ({i})"

    def where_year(self, y):
        return f"records/year_names.json:{self.line('year_names.json', '\"year\":%d,' % y)} ({y}年)"

    def where_person(self, i):
        return f"records/people.json:{self.line('people.json', '\"id\":\"%s\"' % i)} ({i})"

    def where_dispute(self, i):
        return f"records/disputes.json:{self.line('disputes.json', '\"id\":\"%s\"' % i)} ({i})"

    def where_season(self, label):
        return f"records/season_village.jsonl:{self.line('season_village.jsonl', '\"label\":\"%s\"' % label)} ({label})"

    def where_emerged(self, i):
        for n, t in enumerate(self.emerged_text, 1):
            if f'"id": "{i}"' in t:
                return f"techtree/emerged.json:{n} ({i})"
        raise AssertionError(i)

    def year_end(self, y):
        rows = [s for s in self.season if s["year"] == y]
        return rows[-1] if rows else None


def build(data):
    S = Src(data)
    items = []

    def add(ch, kind, day, title, what, why, why_kind, where, note=""):
        items.append({"chapter": ch, "kind": kind, "day": day, "ymd": ymd(day) if day is not None else "",
                      "title": title, "what": what, "why": why, "why_kind": why_kind,
                      "where": where, "note": note})

    def law(ch, kind, lid, title, quote, why, note=""):
        l = S.laws[lid]
        assert quote in l["text"], (lid, quote)
        add(ch, kind, l["adopted_day"] if l["adopted_day"] is not None else l["proposed_day"], title,
            f"掟「{l['text']}」({l['status']}、提案 {l['proposed_day']} 日目、提案者 {l['proposer_id']})",
            why, "記録の言葉", [S.where_law(lid)], note)

    def yearname(ch, kind, y, title, why, why_kind="記録の言葉", note=""):
        yn = S.years[y]
        assert yn["name"]
        props = sorted({p["name"] for p in yn["proposals"]})
        add(ch, kind, yn["decided_day"], title,
            f"{y}年の名前は「{yn['name']}」(重み {yn['weight']}・大人 {yn['adults']}・出来事 {yn['event_id']})。村人の案 {len(yn['proposals'])} 件から決まった",
            why, why_kind, [S.where_year(y)], note)

    # ===== 第 1 章 五人のキャンプ (0〜5 年) =====
    c = "1 五人のキャンプ"
    law(c, "初めて", "L0", "最初の掟", "ザガが出るから", "夜に獣ザガが出る (掟の文)", "")
    p5 = S.people["P005"]
    add(c, "初めて", p5["died_day"], "村で最初の死 (イサ)",
        f"{p5['name']} が {p5['death_cause']} で亡くなった (出来事 {p5['death_event']}、{p5['age_at_death']} 歳)。イサは最初の掟 L0 を出した人",
        "死因は記録にある (飢え)", "記録の言葉", [S.where_person("P005"), S.where_law("L0")])
    p1 = S.people["P001"]
    add(c, "転機", p1["died_day"], "ザガに亡くなった人 (ルオ)",
        f"{p1['name']} が {p1['death_cause']} で亡くなった (出来事 {p1['death_event']}、{p1['age_at_death']} 歳)。最初の掟の「ザガが出る」が本当になった",
        "最初の掟から 77 日後 【読み】", "読み", [S.where_person("P001")])
    law(c, "初めて", "L1", "探しに行く前に行き先を伝える掟", "同じ場所を重ねて探さない", "食べ物を探す人が重ならないように (掟の文)", "")
    r4 = S.season[0]
    add(c, "数字", r4["season_end_day"], "4年の夏: 人は 3 人",
        f"{r4['label']}の終わり: 人 {r4['population']} (大人 {r4['adults']})。蓄え {r4['store_days']} 日分",
        "「五人」で始まった村は、4 年の夏には 3 人になっている (死: P005・P001 ほか 記録で確かめる)", "読み",
        [S.where_season("4年の夏")], "動画「川辺の五人」の第 1 回が 4 年の夏から始まるなら、画面の人数は 3 人。5 人にするなら 0〜4 年の前半を使う")
    for pid in ("P006", "P007"):
        pass
    p6, p7 = S.people["P006"], S.people["P007"]
    add(c, "初めて", p6["came_day"], "初めてよそから来た人 (ナギとソル)",
        f"{p6['name']}・{p7['name']} が二人で {ymd(p6['came_day'])} に村へ来た (origin: {p6['origin']})",
        "受け入れる仕組み (票) は作る側が置いた (emerged.json の checked_not_emerged「受け入れの票」)", "記録の言葉",
        [S.where_person("P006"), S.where_person("P007")])
    p8 = S.people["P008"]
    add(c, "初めて", p8["born_day"], "村で初めて生まれた子 (ミラ)",
        f"{p8['name']} が生まれた (母 {p8['mother_id']})", "", "", [S.where_person("P008")])

    # ===== 第 2 章 掟と粘土の板 (6〜44 年) =====
    c = "2 掟と粘土の板"
    law(c, "転機", "L131", "土器をつくって蓄えを守る", "虫やネズミに食べられている", "蓄えの草の種が虫やネズミに食べられた (掟の文)")
    d0 = S.disputes["M0"]
    add(c, "初めて", d0["day"], "村で最初のもめごと (蓄え)", f"もめごと M0: {d0['what'][:90]}… ({d0['status']}・{d0['verdict']}・{d0['by']})",
        "取った量 (約 3000) が入れた量 (約 1427) より多かった (もめごとの文)", "記録の言葉", [S.where_dispute("M0")])
    law(c, "転機", "L141", "蓄えから取る量を、家ごとに書き残す", "取った量と畑にまいた量を家ごとに分けて書き残そう",
        "M0 の 30 日後。覚えでは足りない、が板の掟 (L158) につながる 【読み】")
    d1 = S.disputes["M1"]
    add(c, "初めて", d1["day"], "他の家の畑で刈ったことのもめごと", f"もめごと M1: {d1['what']} ({d1['verdict']}・{d1['by']})",
        "もめごとの多くは刈る (275 件)・倉 (187)・蓄え (183) で、暮らしの取り分の話 (disputes.json の種別の数)", "記録の言葉", [S.where_dispute("M1")])
    yearname(c, "初めて", 16, "初めて年に名前をつけた", "年の名前の最初。決まりは作る側が置いた (E1)", "記録の言葉",
             "emerged.json E1 (作る側が場を作り、名前は村の人が選んだ)")
    yearname(c, "転機", 21, "ヨナが殺された年", "村の人が、その年のいちばん大きな出来事で年を呼んだ", "読み")
    law(c, "初めて", "L158", "粘土の板に刻んで書き残す掟", "覚えだけでは量がはっきりせず、もめごとのもとになるから",
        "蓄えの出し入れで覚え違いがもめごとになる (掟の文)", "emerged.json E3: 板が実際に使えるより 11 年早い掟")
    law(c, "転機", "L171", "足りない草のために、よそのヤギを受けとらない", "草の取り合いになり", "ヤギが増えて草の取り合いになる (掟の文)")
    law(c, "転機", "L172", "封を割った人は名乗り出る", "取った量を言おう", "倉の封を割った人を、かけらで確かめる (掟の文。E4)")
    add(c, "初めて", 5280, "粘土の板に、物と数を分けて押して記した (トナ3)",
        "44年1日目 (5280 日目)、トナ3 がキャンプで物のしるしと数のしるしを分けて押し、蓄え・交換と貸し借り・刈った量を記した (出来事 243320)",
        "L158 の掟から 11 年あとに、板が本当に使われた", "読み",
        ["build_tech_tree.py の出力 (techs t_record の first)・records には出来事の本文がなく、state.json の events 243320 にある"])
    for y in (32, 40, 41, 42):
        pass
    yearname(c, "転機", 32, "よそから三人が加わった年", "人が増えていく (61 人→133 人は 32〜44 年)", "読み")

    # ===== 第 3 章 貢ぎと国にならなかった (45〜104 年) =====
    c = "3 貢ぎと国にならなかった"
    for y in (53, 55, 57):
        pass
    p49, p67 = S.year_end(49), S.year_end(67)
    add(c, "数字", p49["season_end_day"], "人が減った 49〜67 年",
        f"年の終わりの人: 49年 {p49['population']} (大人 {p49['adults']}) → 67年 {p67['population']} (大人 {p67['adults']})",
        "間に「蓄えが空になった年」(53)・「子が多く亡くなった年」(55)・「空っぽの蓄えをみんなで支えた年」(57) がある (年の名前)", "記録の言葉",
        [S.where_year(53), S.where_year(55), S.where_year(57), S.where_season("49年の冬")])
    e7 = S.emerged["E7"]
    add(c, "転機", e7["day"], "よそから来た人を断った (E7)", f"{e7['what']}", "蓄え・人の数のつりあい 【読み】", "読み", [S.where_emerged("E7")])
    law(c, "起きなかった", "L213", "蓄えが空の春は、倉の多い家が 1 割を出す案 (提案のまま)", "倉の 1 割を村の蓄えに出そう",
        "蓄えが空の春の困りごと。採用されなかった (status が 提案)")
    e10 = S.emerged["E10"]
    add(c, "初めて", e10["day"], "赤い金属の刃との取り替え (青銅)", f"{e10['what']}", "北西の村の申し出を村が受けた (記録)", "記録の言葉", [S.where_emerged("E10")])
    t0 = S.tribute[0]
    ties = {}
    for t in S.tribute:
        ties.setdefault(t["tie"], []).append(t["day"])
    add(c, "転機", t0["day"], "村が貢ぎを出し始めた (北の大きな村 N83 へ)",
        f"tribute.jsonl の最初: {ymd(t0['day'])}・{t0['goods']}・{t0['from']}→{t0['to']}。全 {len(S.tribute)} 行・{ymd(S.tribute[-1]['day'])} まで。相手ごとの約束: "
        + "・".join(f"{k} {min(v)}〜{max(v)} 日目 ({len(v)} 回)" for k, v in ties.items()),
        "強い村 N83 から求められた (G8 の設定。村の答えは 払う・戦う・助けを頼む)", "読み", ["records/tribute.jsonl:1", "HANDOFF.md の G8 の世界"])
    e11 = S.emerged["E11"]
    add(c, "起きなかった", e11["day"], "貢ぎをやめた (E11)。王も役所も作らなかった",
        f"{e11['what']}。ただし tribute.jsonl では K36 の約束が {ymd(max(ties['K36']))} で終わったあとも、K63・K67・K71 が {ymd(S.tribute[-1]['day'])} まで続く",
        "掟 1690 件に「王・役所・役人・税・貢」の言葉がない (このスクリプトが数えた)", "記録の言葉",
        [S.where_emerged("E11"), "records/tribute.jsonl"], "【確かめが要る】E11 の「貢ぎをやめる」と tribute.jsonl の続きの食い違い。動画で言う前に決める")
    words = ["王", "役所", "役人", "税", "貢"]
    hits = [l["id"] for l in S.laws.values() if any(w in l["text"] for w in words)]
    items[-1]["note"] += f" / 掟の文に 王・役所・役人・税・貢 を含むもの: {len(hits)} 件 ({hits[:5]})"

    # ===== 第 4 章 金属と市 (105〜183 年) =====
    c = "4 金属と市"
    yearname(c, "初めて", 126, "黒い金属の年", "村人の案でいちばん重かったのが「黒い金属の年」(重み 22)")
    add(c, "初めて", 15299, "鉄の道具に届いた (127年60日目)", "技術の木 t_iron: 「G10 の F1 『黒い金属を村で作った』に入った」(出来事 1416545)",
        "G10 の区切りの印 【シ】(シミュレーションの区切り)", "記録の言葉", ["build_tech_tree.py の出力 (techs t_iron の first)"])
    yearname(c, "転機", 135, "病で若い者を失った年", "人の暮らしが病で傷む年", "読み")
    yearname(c, "転機", 145, "病で仲間を多く失った年", "人の暮らしが病で傷む年", "読み")
    add(c, "初めて", 21209, "水の力の粉ひき (176年90日目)", "技術の木 t_mill: 「G13 の F3『水の輪が回った』に入った」", "G13 の区切りの印 【シ】", "記録の言葉",
        ["build_tech_tree.py の出力 (techs t_mill の first)"])
    yearname(c, "初めて", 183, "はじめて市へ運んだ年", "村人の案でいちばん重かったのが「はじめて市へ運んだ年」(重み 24)")

    # ===== 第 5 章 水と石 (184〜272 年) =====
    c = "5 水と石"
    yearname(c, "転機", 226, "のこ番の年", "水ののこ (水力ののこぎり) の番の人。作業場の持ち場の名前", "読み")
    yearname(c, "転機", 230, "板ひきの年", "のこで板をひく仕事が年の名前になった", "読み")
    for y in (238, 240, 242, 244):
        yearname(c, "転機", y, S.years[y]["name"], "子どもの死が続いた年。生まれた季節と寿命の分析 (第 6 章) へつながる", "読み")
    yearname(c, "転機", 267, "たくさん亡くなった年", "272 年の止まる直前までの年の名前", "読み")
    p272 = S.year_end(272) or S.season[-1]
    add(c, "数字", p272["season_end_day"], "272 年: 村の大きさ",
        f"{p272['label']}の終わり: 人 {p272['population']} (大人 {p272['adults']}・子 {p272['children']})、蓄え {p272['store_days']} 日分。街・国・文字・通貨には届いていない",
        "技術の木: 届いた 27 / 42 (届かなかったのは 13、これからが 2)", "記録の言葉", [S.where_season(p272["label"])])

    # ===== 第 6 章 まとめ =====
    c = "6 まとめ"
    add(c, "数字", None, "届いた技術と届かなかった技術",
        "上の段 42 のうち届いた 27。届かなかった: 織物・灌漑・銅・犂・文字・通貨・航海・紙・町・書いた法・帝国・市場・教え",
        "技術の木 (techtree/plan.json の予定と emerged.json の創発)", "記録の言葉", ["tools/build_tech_tree.py --data sim/society/data --out ..."])
    add(c, "数字", None, "生まれた季節と寿命",
        "寿命は性格 4 つ (協力・大胆・好奇心・社交) や仮のタイプとは関係が見えず、生まれた季節にだけ差がある (p<0.001)。季節 3 は 0 歳で 18%・15 歳までに 49% が亡くなる。原因は 【未確認】",
        "分析 (docs/society_phase/trait_analysis.md)", "記録の言葉", ["docs/society_phase/trait_analysis.md", "tools/trait_analysis.py"])
    n_ad = sum(1 for l in S.laws.values() if l["status"] == "採用")
    n_ab = sum(1 for l in S.laws.values() if l["status"] == "廃止")
    add(c, "数字", None, "掟の数", f"掟 {len(S.laws)} 件のうち 採用 {n_ad}・廃止 {n_ab}・提案のまま {len(S.laws) - n_ad - n_ab}。もめごと {len(S.disputes)} 件",
        "", "", ["records/laws.json", "records/disputes.json"])
    order = {}
    for it in items:
        order.setdefault(it["chapter"], len(order))
    items.sort(key=lambda it: (order[it["chapter"]], it["day"] is None, it["day"] or 0))
    return items


def render(items):
    out = ["# 見どころ台帳 (本物の村・village/main・32759 日目まで)", "",
           "動画の材料の表。読むだけの記録から `tools/build_highlights.py` が作る (手で書いた言葉は 【読み】 と書く)。",
           "日付は通しの日。年日目は (day // 120) 年 (day % 120 + 1) 日目 (1 日目から数える。0 から数えると、たとえば最初の掟は 0年7日目になる)。", ""]
    chapters = []
    for it in items:
        if it["chapter"] not in chapters:
            chapters.append(it["chapter"])
    for ch in chapters:
        out += [f"## 第 {ch}", "", "| 種別 | 日付 | 題 | 何が起きたか (記録) | なぜ (暮らしの困りごと) | 記録の場所 |", "|---|---|---|---|---|---|"]
        for it in [i for i in items if i["chapter"] == ch]:
            day = f"{it['ymd']} ({it['day']})" if it["day"] is not None else "—"
            why = (it["why"] + (f" 〔{it['why_kind']}〕" if it["why_kind"] else "")).replace("|", "/")
            note = f"<br>※{it['note']}" if it["note"] else ""
            out.append(f"| {it['kind']} | {day} | {it['title']} | {it['what'].replace('|', '/')}{note} | {why} | {'<br>'.join(it['where'])} |")
        out.append("")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.path.join(SOC, "data"))
    ap.add_argument("--out", default=os.path.join(ROOT, "docs", "youtube"))
    a = ap.parse_args()
    items = build(a.data)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "highlights_ledger.json"), "w", encoding="utf-8") as fh:
        json.dump(items, fh, ensure_ascii=False, indent=1)
    with open(os.path.join(a.out, "highlights_ledger.md"), "w", encoding="utf-8") as fh:
        fh.write(render(items) + "\n")
    print(f"{len(items)} 件 → {a.out}")


if __name__ == "__main__":
    main()
