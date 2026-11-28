"""掟の直し (g7.law_fix。2026-11-28 本人の決め「直す」「掟を短く」) の試し。小さな作りものの state だけ使う

  PYTHONUTF8=1 python3.13 sim/society/tools/test_law_fix.py

- law_fix なし: 1 人 1 票のまま (前と同じ)。お題の掟の一覧も前と同じ
- law_fix あり: 家の代表の票を家の大人の数で重く数える。お題の提案は、この 1 年のものだけ (流れた数を書く)
"""
import copy
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import characters  # noqa: E402
import knowledge  # noqa: E402


def person(name, age, house):
    return {"name": name, "age": age, "household": house, "alive": True, "child": False, "heard": [], "trust": {}}


def fixture():
    """家 3 つ (大人 4・3・2 = 9 人)。答えるのは家の代表 3 人 (いちばん年上)"""
    ppl = [person("アキ", 50, "A"), person("イネ", 30, "A"), person("ウタ", 25, "A"), person("エマ", 20, "A"),
           person("オト", 45, "B"), person("カヤ", 30, "B"), person("キコ", 22, "B"),
           person("クミ", 40, "C"), person("ケン", 20, "C")]
    laws = [{"id": "L0", "text": "古い掟", "proposer": "アキ", "day": 0, "status": "採用", "votes": {}, "because": []},
            {"id": "L1", "text": "ずっと前の提案", "proposer": "オト", "day": 100, "status": "提案", "votes": {}, "because": []},
            {"id": "L2", "text": "この年の提案", "proposer": "クミ", "day": 950, "status": "提案", "votes": {}, "because": []}]
    return {"day": 1000, "people": ppl, "laws": laws, "era2": {"rep_mode": True, "g7": {}}}


def vote_and_settle(st, yes):
    for n in yes:
        knowledge.vote(st, {"name": n}, [{"id": "L2", "agree": True}])
    return knowledge.settle_meeting(st)


class T(unittest.TestCase):
    def test_off_one_vote_each(self):
        st = fixture()
        vote_and_settle(st, ["アキ", "オト"])  # 2 票 / 大人 9: 決まらない (前と同じ)
        self.assertEqual(st["laws"][2]["status"], "提案")

    def test_on_weighted(self):
        st = fixture(); st["era2"]["g7"]["law_fix"] = 999
        vote_and_settle(st, ["アキ", "オト"])  # 4 + 3 = 7 / 9: 決まる
        self.assertEqual(st["laws"][2]["status"], "採用")

    def test_on_minority(self):
        st = fixture(); st["era2"]["g7"]["law_fix"] = 999
        vote_and_settle(st, ["クミ"])  # 2 / 9: 決まらない
        self.assertEqual(st["laws"][2]["status"], "提案")

    def test_no_rep_mode_unchanged(self):
        st = fixture(); st["era2"]["rep_mode"] = False; st["era2"]["g7"]["law_fix"] = 999
        vote_and_settle(st, ["アキ", "オト"])  # rep_mode でなければ 1 人 1 票
        self.assertEqual(st["laws"][2]["status"], "提案")

    def test_laws_text(self):
        st = fixture()
        before = characters._laws(copy.deepcopy(st), with_pending=True, short=True)
        self.assertIn("L1", before)
        self.assertEqual(characters._laws(st, with_pending=True), characters._laws(copy.deepcopy(st), with_pending=True))  # short でない文は変わらない
        st["era2"]["g7"]["law_fix"] = 999
        after = characters._laws(st, with_pending=True, short=True)
        self.assertNotIn("[L1]", after)
        self.assertIn("[L2]", after)
        self.assertIn("[L0]", after)
        self.assertIn("前の年までの提案 1 本は、決まらないまま流れた", after)
        self.assertEqual(characters._laws(st, with_pending=True), characters._laws(fixture(), with_pending=True))  # G6 までの文は直しでも同じ


if __name__ == "__main__":
    unittest.main()
