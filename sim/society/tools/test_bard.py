"""吟遊詩人 (bard.py) の試験。python3.13 sim/society/tools/test_bard.py

- 話の台帳: 番号は重ならず、本文は長さの上限内。本物の村の記録があれば、掟の本文が記録の言葉のままかも確かめる
- 印のない村は何も変わらない (expand_say がそのまま返す・refusal が入れない)
- 語る人の話の番号は記録の言葉に置きかわる。一覧にない番号・語る人でない人・番号のない言葉は、そのまま
- BARD_TEST_STATE=<state.json の写しの道> を渡すと、本物の state で入れて確かめる (入れるのは写しだけ。元は変えない)
"""
import copy
import json
import os
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import bard  # noqa: E402


def fake(marked=True):
    st = {"day": 100, "era2": {"g7": {"g15": {}}}, "people": [{"name": "ア", "alive": True}, {"name": "イ", "alive": True}]}
    if marked:
        st["era2"]["g7"]["bard"] = {"name": "ア", "household": "アの家", "day": 99, "stories": sorted(bard.stories()), "told": {}, "log": []}
    return st


class Stories(unittest.TestCase):
    def test_ledger(self):
        s = bard.stories()
        self.assertGreaterEqual(len(s), 10)
        for sid, r in s.items():
            self.assertRegex(sid, r"^B\d\d$")
            self.assertTrue(r["text"].strip() and len(r["text"]) <= 190, sid)
            self.assertTrue(r["title"] and r["source"].startswith("records/"), sid)

    def test_texts_are_in_the_records(self):
        """本物の村の記録があれば、掟の本文は laws.json の言葉のまま、亡くなった人は people.json の日と合う"""
        data = Path(os.environ.get("SOC_REAL_DATA", HERE / "data"))
        lf, pf = data / "records" / "laws.json", data / "records" / "people.json"
        if not (lf.exists() and pf.exists()):
            self.skipTest("本物の村の記録がない")
        laws = {r["id"]: r for r in json.loads(lf.read_text(encoding="utf-8"))}
        people = {r["id"]: r for r in json.loads(pf.read_text(encoding="utf-8"))}
        for sid, r in bard.stories().items():
            ref = r["source"].split()[1]
            if r["kind"] == "掟":
                self.assertIn(r["text"].rstrip("…"), laws[ref]["text"], sid)
            else:
                self.assertIn(f"{people[ref]['died_day']} 日目", r["text"], sid)


class Say(unittest.TestCase):
    def test_unmarked_state_is_untouched(self):
        st = fake(marked=False)
        self.assertEqual(bard.expand_say(st, "ア", "【B01】おしゃべり", "イ"), ("【B01】おしゃべり", None, "イ"))
        self.assertFalse(bard.on(st))
        self.assertEqual(bard.lines(st), [])

    def test_story_becomes_the_record_words(self):
        st = fake()
        text, sid, to = bard.expand_say(st, "ア", "【B01】火を絶やすな", "イ")
        self.assertEqual((sid, to), ("B01", "みんな"))
        self.assertIn(bard.stories()["B01"]["text"], text)
        self.assertIn("火を絶やすな", text)
        self.assertEqual(st["era2"]["g7"]["bard"]["told"], {"B01": 1})
        bard.expand_say(st, "ア", "【B01】", "みんな")
        self.assertEqual(st["era2"]["g7"]["bard"]["told"], {"B01": 2})

    def test_own_words_are_cut(self):
        st = fake()
        text, sid, _ = bard.expand_say(st, "ア", "【B01】" + "あ" * 200, "みんな")
        self.assertLessEqual(text.count("あ"), bard.SAY_MAX)

    def test_not_a_story_stays_as_is(self):
        st = fake()
        for who, t in (("ア", "【B99】ない話"), ("ア", "ふつうの一言"), ("イ", "【B01】語る人ではない")):
            self.assertEqual(bard.expand_say(st, who, t, "ウ"), (t, None, "ウ"))
        self.assertEqual(st["era2"]["g7"]["bard"]["told"], {})

    def test_log_is_capped(self):
        st = fake()
        for _ in range(bard.LOG_MAX + 10):
            bard.expand_say(st, "ア", "【B01】", "みんな")
        self.assertEqual(len(st["era2"]["g7"]["bard"]["log"]), bard.LOG_MAX)

    def test_block_lines_only_for_the_bard(self):
        st = fake()
        self.assertEqual(bard.block_lines(st, {"name": "イ"}), [])
        rows = bard.block_lines(st, {"name": "ア"})
        self.assertTrue(rows[0].startswith("語り:"))
        self.assertEqual(sum(1 for r in rows if r.strip().startswith("B")), len(bard.stories()))


class Refusal(unittest.TestCase):
    def test_refusals(self):
        self.assertIn("G7", bard.refusal({"era2": {}}, "x"))
        self.assertIn("G15", bard.refusal({"era2": {"g7": {}}}, "x"))
        self.assertIn("もう", bard.refusal(fake(), "x"))
        self.assertIn("--why", bard.refusal(fake(marked=False), " "))
        self.assertIsNone(bard.refusal(fake(marked=False), "本人の言葉"))


@unittest.skipUnless(os.environ.get("BARD_TEST_STATE"), "BARD_TEST_STATE がない")
class Real(unittest.TestCase):
    def test_mark_on_a_copy(self):
        import era2
        import g15
        st = json.loads(Path(os.environ["BARD_TEST_STATE"]).read_text(encoding="utf-8"))
        before = era2.answerers(copy.deepcopy(st))
        self.assertIsNone(bard.refusal(st, "試し"))
        m = bard.mark(st, "試し")
        self.assertIn(m["name"], era2.answerers(st), "語る人は答える家になる")
        self.assertEqual(len(era2.answerers(st)), len(before) + 1)
        self.assertIn(m["household"], g15.key_houses(st))
        p = next(q for q in st["people"] if q["name"] == m["name"])
        self.assertIn("語り:", era2.season_prompt(st, p, True))
        raw = json.dumps({"job": {"activity": "畑仕事", "place": "camp", "with": []}, "say": [{"to": "みんな", "text": "【B07】火を絶やすな"}],
                          "feeling": "語りたい"}, ensure_ascii=False)
        era2.apply_answers(st, {m["name"]: raw}, how="集まり")
        self.assertEqual(m["told"], {"B07": 1})
        heard = [q for q in st["people"] if q["alive"] and q["name"] != m["name"] and q["heard"] and q["heard"][-1]["from"] == m["name"]]
        self.assertGreater(len(heard), 100, "語りは村の大人みんなに届く")


if __name__ == "__main__":
    unittest.main(verbosity=2)
