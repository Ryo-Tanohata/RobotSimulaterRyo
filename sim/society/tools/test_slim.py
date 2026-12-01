"""お題を短くする印 (g7.slim。step.py slim_prompts。2026-12-01 本人の決め「1 年の走りを安くする」) の試し

  PYTHONUTF8=1 python3.13 sim/society/tools/test_slim.py

- 印なし: お題は 1 文字も変わらない (prompt_slim.apply はそのまま返す)
- 印あり: 短くなる。それでも、代表の家の人・答えの形 (JSON)・場所の一覧・答えに書く番号 (もめごと・申し出・掟) は残る
- 小さな作りものの state と、お題の形をまねた文で試す。本物の村 (data/state.json) があれば、年の集まりのお題でも試す (読むだけ。メモリの中の写しに印を立てる)
"""
import copy
import os
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOC = HERE.parent
sys.path[:0] = [str(SOC), str(HERE)]
import era2  # noqa: E402
import prompt_slim  # noqa: E402

REAL = Path(os.environ.get("SOC_REAL_DATA") or (SOC / "data"))
HOMES = [f"イ{i}の家" for i in range(14)]


def person(name, age, house, sex="女", child=False, mother=None):
    q = {"name": name, "age": age, "sex": sex, "household": house, "alive": True, "child": child, "heard": [], "trust": {},
         "skills": {"採集": 0.95, "狩り": 0.5, "道具": 0.2, "火": 0.1}}
    if mother:
        q["mother"] = mother
    return q


def fixture():
    """家 14 (大人 2 人ずつ)。代表は イ0a (イ0の家)。子 3 人。畑 20 枚。年の名前 40 年"""
    ppl = []
    for i, h in enumerate(HOMES):
        ppl += [person(f"イ{i}a", 70 - i, h, sex="男"), person(f"イ{i}b", 30 + i, h)]
    ppl += [person("コ1", 3, "イ0の家", child=True, mother="イ0b"), person("コ2", 13, "イ5の家", child=True, mother="イ5b"),
            person("コ3", 8, "イ6の家", sex="男", child=True, mother="イ6b")]
    ppl[0]["heard"] = [{"day": 1, "from": "イ7b", "text": "秋はまこう", "event": 5}]
    ppl[0]["trust"] = {"イ9a": 0.4}
    fields = [{"id": i, "seed": 1000 if i % 2 else 300, "state": "実った", "harvested": 0, "yield": 9000 if i % 2 else 2700,
               "owner": HOMES[i % 14], "day": 0, "work": 0} for i in range(20)]
    fields.append({"id": 99, "seed": 500, "state": "刈った", "harvested": 4000, "yield": 4000, "owner": HOMES[0], "day": 0, "work": 0})
    return {"day": 1000, "people": ppl, "laws": [],
            "era2": {"rep_mode": True, "fields": fields, "goats": [{"sex": "メス", "owner": HOMES[3]}, {"sex": "オス", "owner": HOMES[3]}],
                     "homes": {HOMES[0]: {"size": 20, "built": 10, "work": 400}, HOMES[1]: {"size": 80, "built": 5, "work": 999},
                               HOMES[2]: {"size": 20, "built": None, "work": 100}},
                     "house": {HOMES[0]: {"store": [{"kind": "草の種", "kcal": 50000.0}], "keep": True},
                               HOMES[4]: {"store": [{"kind": "草の種", "kcal": 900000.0}], "keep": True}},
                     "g5": {"leader": "イ2a", "votes": {"day": 900, "votes": {"イ2a": 10, "なし": 2}, "adults": 28}},
                     "g7": {"ask": "年"}}}


def prompt(st):
    """年の集まりのお題の形をまねた文 (行の形は g7.year_prompt・era2 の節と同じ)"""
    ads = [q for q in st["people"] if not q["child"]]
    rep = ads[0]
    others = [q["name"] for q in ads if q is not rep]
    kids = [q for q in st["people"] if q["child"]]
    seals = "家の印: イ13の家 (30 日目から)。印のない家: " + "、".join(HOMES[:13])
    flow = ("前の季節の、家ごとの村の蓄えへの出し入れ (記録はない。みんなの覚えでは、だいたい。大人の分。草の種にして): "
            + "、".join(f"{h} 入れた {'ほとんどなし' if i % 3 else f'約 {i * 100}〜{i * 200} つかみ'}・取った 約 {i * 1000}〜{i * 1500} つかみ" for i, h in enumerate(HOMES)))
    readers = "・".join(q["name"] for q in ads)
    years = "\n".join(f"- {y * 120}〜{y * 120 + 119} 日目の年: 「{'刈り入れの年' if y % 2 else f'年{y}'}」" for y in range(40))
    fields = "、".join(f"実って刈れる畑 (まいた種 {f['seed']} つかみ、残り 約 {f['yield'] - f['harvested']} つかみ)" for f in st["era2"]["fields"] if f["state"] == "実った")
    return f"""あなたは、ある小さな世界に暮らす一人の人間を演じます。

あなたは {rep['name']} (男、70 歳)。今は 1001 日目 (夏)。
キャンプのそばに、種から育った木の実の木が 30 本ある ({'・'.join(f'キ{i}' for i in range(12))} が種を埋めた木・殻を捨てた所から育った木 3 本)。今ついている実は 約 10 つかみ
仲間への信頼 (-1〜+1): {'、'.join(f"{n} {rep['trust'].get(n, 0.0):+.1f}" for n in others)}
畑: 蓄えの草の種を、秋にキャンプのそばの畑にまくと、夏のはじめに実り、刈れる
家族の住まい: 村の住まい (キャンプのまん中) で眠れるのは 12 人まで

## 村のようす
村の大人: {'、'.join(f"{q['name']} ({q['sex']}、{q['age']} 歳)" for q in ads)}
村の子: {'、'.join(f"{c['name']} ({c['sex']}、{c['age']} 歳、母 {c['mother']})" for c in kids)}
村の蓄え: 草の種 11291801 つかみ (今の人数で 約 393 日分)
畑: {fields}
飼っているヤギ: 2 頭 (メス 1・オス 1)
家族の住まい: {'、'.join(f'{h} (まだない)' for h in HOMES)}
村の住まい (キャンプのまん中) で眠るのは 20 人 (12 人まで)
家ごとの持ち物: {'、'.join(f'{h} (倉: 持たない、なし、ヤギ 0 頭)' for h in HOMES)}

## あなたの家族 (イ0の家)
- イ0b (女、30 歳。採集 0.95、狩り 0.50。おなか 満腹)
- 子: コ1 (女、3 歳、母 イ0b)

## 集団の掟 (1 年に 1 回の村の集まりで、みんなで決める)
- [L0] 夜はキャンプから離れない (採用、イ1a が提案)
- [L7] 秋は種をまこう (提案、イ3b が提案)

## 村で覚えている年の名前
村では、年を、その年いちばん大きな出来事の名前で呼び、口で伝えて覚えている (古い年から)。
{years}

## 村の集まり (もめごと・祭り・まとめ役)
村の家族: {len(HOMES)} つ ({'、'.join(HOMES)})
まとめ役: イ2a (イ2の家。800 日目から)
900 日目の集まりで、まとめ役に名前があがった人: イ2a (大人 10 人分)、なし (大人 2 人分) (大人 28 人)
まだ収まっていないもめごと:
- [M5] (倉) イ3の家が言い出した。相手はイ0の家 (前の季節の終わりに起きた。この季節の集まりで話し合う): イ0の家の人がイ3の家の倉から取った (草の種にして 約 300 つかみ 分) [出来事 9]

## ほかの村・印・記録
知っているほかの村:
- [N1] 南の村 (川にそって南へ歩いて 1 日): よその村。人 約 10 人
この季節の集まりで決める申し出 (trade。返す申し出は、決めずに受けとる):
- [T12] 南の村: ヤギ 3 頭 を出すので、土器 3 個 がほしい
{seals}
{flow}

## 黒い金属と音の字
- 字を読み書きできる人: {readers}。字を習っている人: イ13b
- 止まっている水の輪 (M19): 直す手がなかったので止まった。あと 10 人日直せば、また回る
- 止まっている水の輪 (M20): 直す手がなかったので止まった。あと 10 人日直せば、また回る
- 止まっている水の輪 (M21): 直す手がなかったので止まった。あと 10 人日直せば、また回る

## いま
1001 日目、夏。1 年に 1 回の村の集まり。
2. 季節ごとの主な仕事を決める (year の 夏・秋・冬・春 のそれぞれに job)。仕事は 採集 / 狩り から 1 つ、場所は下の一覧の id から 1 つ、一緒に行きたい人 ({'、'.join(others)}) がいれば書く
7. 村の集まり
   もめごと: まだ収まっていないもめごとの収め方を、番号ごとに「つぐなう」か「ゆるす」で書く (judge)
8. ほかの村・印・記録
   申し出: 申し出の番号ごとに、村の物で受けるなら "村"、受けないなら false (trade)

場所の一覧:
- camp: キャンプ
- 東林12: 東の林 (キャンプから約 300 m)

## 答えの形 (JSON)
{{"say": [{{"to": "みんな", "text": "..."}}],
 "year": {{"夏": {{"job": {{"activity": "採集", "place": "camp", "with": []}}, "family": {{"イ0b": {{"activity": "採集", "place": "camp"}}}}, "pick": 0}}}},
 "keep": false, "judge": {{"M5": "..."}}, "trade": {{"T12": "..."}},
 "votes": [{{"id": "L0", "agree": true}}],
 "feeling": "..."}}"""


def slim(st):
    s = copy.deepcopy(st)
    s["era2"]["g7"]["slim"] = s["day"]
    return s


class T(unittest.TestCase):
    def test_off_same(self):
        st = fixture()
        t = prompt(st)
        before = copy.deepcopy(st)
        self.assertEqual(prompt_slim.apply(st, st["people"][0], t), t)  # 印なし: そのまま
        self.assertEqual(st, before)  # state は変えない
        st["era2"].pop("g7")
        self.assertEqual(prompt_slim.apply(st, st["people"][0], t), t)  # G7 のない村も、そのまま

    def test_on_shorter_keeps_needed(self):
        st = slim(fixture())
        t = prompt(st)
        before = copy.deepcopy(st)
        s = prompt_slim.apply(st, st["people"][0], t)
        self.assertEqual(st, before)  # state は読むだけ
        self.assertLess(len(s), len(t) * 0.8)
        for need in ("## 答えの形 (JSON)", '"judge": {"M5"', '"trade": {"T12"', '"family": {"イ0b"', "[M5]", "[T12]", "[L0]", "[L7]", "[N1]",
                     "場所の一覧:\n- camp: キャンプ\n- 東林12:", "## あなたの家族 (イ0の家)", "- イ0b (女、30 歳", "村の蓄え: 草の種 11291801 つかみ",
                     "飼っているヤギ: 2 頭", "村の住まい (キャンプのまん中) で眠るのは 20 人", "畑: 蓄えの草の種を", "家族の住まい: 村の住まい (キャンプのまん中) で眠れるのは"):
            self.assertIn(need, s, need)
        sec = s.split("## 村のようす\n")[1].split("\n## ")[0]
        self.assertIn("村の大人: 28 人", sec)
        self.assertIn("あなたの家の大人: イ0a (男、70 歳)、イ0b (女、30 歳)", sec)
        self.assertIn("イ2a", sec)  # まとめ役
        self.assertIn("イ7b", sec)  # 話を聞いた人
        self.assertIn("イ9a", sec)  # 信頼が 0 でない人
        self.assertNotIn("イ11b", sec)  # ほかの人の名前は出ない
        self.assertIn("村の子: 3 人", sec)
        self.assertIn("あなたの家の子: コ1 (女、3 歳、母 イ0b)", sec)
        self.assertNotIn("コ2", sec)
        self.assertIn("実って刈れる畑 20 枚 (まいた種 合わせて 13000 つかみ、残り 約 117000 つかみ)", sec)
        self.assertIn("あなたの家の畑: 実って刈れる畑 2 枚", sec)
        self.assertIn("あなたの家 (イ0の家): できている、広さ 約 20 m²", sec)
        self.assertIn("あなたの家 イ0の家 (倉: 持つ、草の種", sec)
        self.assertIn("イ4の家 (倉: 持つ", sec)  # 倉の食べ物の多い家
        self.assertIn("ヤギの多い家: イ3の家 2 頭", sec)
        self.assertIn("仲間への信頼 (-1〜+1): イ9a +0.4。ほかの仲間 26 人は +0.0", s)
        self.assertIn("キ0・キ1・キ2・キ3・キ4・キ5・キ6・キ7 ほか 4 人 が種を埋めた木", s)
        # 年の名前: 古い 3 年と新しい 20 年、あいだはまとめ
        yn = s.split("## 村で覚えている年の名前\n")[1].split("\n## ")[0]
        self.assertIn("「年0」", yn)
        self.assertIn("4680〜4799 日目の年", yn)
        self.assertNotIn("1200〜1319 日目の年", yn)
        self.assertIn("そのあいだの 17 年の名前は略した", yn)
        self.assertIn("村の家族: 14 つ (あなたの家は イ0の家。", s)
        self.assertIn("印のない家: 13 家 (あなたの家 イ0の家 も印がない)", s)
        self.assertIn("あなたの家 イ0の家 入れた", s)
        self.assertIn("多く取った家: イ13の家", s)
        self.assertIn("- 字を読み書きできる人: 28 人 (あなたの家の: イ0a・イ0b。", s)
        self.assertIn("。字を習っている人: イ13b", s)
        self.assertIn("- 止まっている水の輪 3 つ (M19・M20・M21): どれも、直す手がなかったので止まった", s)
        self.assertIn("一緒に行きたい人 (村の大人の名前。たとえば イ0b、イ2a、イ7b、イ9a。ほかの大人の名前も書ける) がいれば書く", s)

    def test_on_twice_same(self):
        st = slim(fixture())
        t = prompt(st)
        s = prompt_slim.apply(st, st["people"][0], t)
        self.assertEqual(prompt_slim.apply(st, st["people"][0], s), s)  # 短くした文は、もう変わらない

    def test_day_zero_is_on(self):
        st = fixture()
        st["era2"]["g7"]["slim"] = 0
        self.assertTrue(prompt_slim.on(st))

    def test_short_lists_unchanged(self):
        """並びが短ければ (小さな村)、その行は変えない"""
        st = slim(fixture())
        line = "- 字を読み書きできる人: イ0a・イ1a"
        self.assertEqual(prompt_slim._readers(prompt_slim._ctx(st, st["people"][0]), line), line)
        self.assertEqual(prompt_slim._seals(prompt_slim._ctx(st, st["people"][0]), "家の印: まだない"), "家の印: まだない")


@unittest.skipUnless((REAL / "state.json").exists() and os.environ.get("SOC_SLIM_REAL", "1") != "0", "本物の村がない")
class Real(unittest.TestCase):
    """本物の村 (読むだけ): 年の集まりの歩なら、代表 1 人のお題を印なし・印ありで作る"""

    def test_real(self):
        import json
        import g7
        st = json.loads((REAL / "state.json").read_text(encoding="utf-8"))
        g = st["era2"].get("g7")
        if not g or g.get("ask") != "年" or g.get("slim") is not None:
            self.skipTest("年の集まりの歩でない・もう印がある")
        first = g7.since(st)
        who = set(era2.answerers(st))
        p = next(q for q in st["people"] if q["alive"] and not q.get("child") and q["name"] in who)
        import exp3
        import exp4
        import office
        base = g7.year_prompt(st, p, first)
        saved = REAL / "prompts" / f"day{st['day']}" / "season" / f"{p['name']}.md"
        if saved.exists():  # 印なし: 書いてあるお題と同じ (step.py write_prompts と同じ道で)
            self.assertEqual(office.apply(st, p, exp4.apply(st, p, exp3.apply(st, p, base))), saved.read_text(encoding="utf-8"))
        sl = copy.deepcopy(st)
        sl["era2"]["g7"]["slim"] = sl["day"]
        q = next(x for x in sl["people"] if x["name"] == p["name"])
        s = g7.year_prompt(sl, q, first)
        self.assertLess(len(s), len(base))
        self.assertEqual(g7.answer_form_check(sl, s), [])
        for need in ("## 答えの形 (JSON)", "場所の一覧:", f"あなたは {p['name']} ", "## 集団の掟"):
            self.assertIn(need, s)
        for pl in sl["places"]:
            self.assertIn(f"- {pl['id']}: {pl['label']}", s)
        for d in (sl["era2"].get("g5") or {}).get("disputes", []):
            if d["status"] == era2.OPEN:
                self.assertIn(f'"{d["id"]}"', s)
        for o in (sl["era2"].get("g6") or {}).get("offers", []):
            if o["kind"] != "返す":
                self.assertIn(f'"{o["id"]}"', s)
        for f in era2.family(sl, p["name"]):
            self.assertIn(f["name"], s)
        st2 = copy.deepcopy(st)
        p2 = next(x for x in st2["people"] if x["name"] == p["name"])
        self.assertEqual(era2.season_prompt(st, p, first), era2.season_prompt(st2, p2, first))  # 寄る季節のお題も、印なしは同じ
        self.assertLess(len(era2.season_prompt(sl, q, first)), len(era2.season_prompt(st, p, first)))


if __name__ == "__main__":
    unittest.main()
