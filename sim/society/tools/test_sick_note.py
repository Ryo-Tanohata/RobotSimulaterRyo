"""archive.note_sick の確かめ: state を変えない・同じ年は 2 回書かない・当たった年が変われば足す・印がなければ何もしない"""
import copy, json, sys, tempfile, unittest, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import archive


class T(unittest.TestCase):
    def st(self, g):
        return {"era2": {"g7": {"sick": g} if g else {}}, "day": 1}

    def test_all(self):
        with tempfile.TemporaryDirectory() as d:
            s = self.st({"year": 335, "season": "夏", "p": 0.15, "day": 40199, "logged": 40200}); before = copy.deepcopy(s)
            self.assertTrue(archive.note_sick(s, d)); self.assertEqual(s, before)  # state は変えない
            self.assertFalse(archive.note_sick(s, d))  # 同じ年は足さない
            s2 = self.st({"year": 340, "season": "冬", "p": 0.15, "day": 41399})
            self.assertTrue(archive.note_sick(s2, d))
            j = json.load(open(pathlib.Path(d) / archive.DIR / archive.SICK_FILE, encoding="utf-8"))
            self.assertEqual(list(j["sick"]), ["335", "340"]); self.assertEqual(j["sick"]["340"]["season"], "冬")
            self.assertFalse(archive.note_sick(self.st(None), d))  # 印がなければ何もしない
            self.assertFalse(archive.note_sick({"day": 1}, d))


if __name__ == "__main__":
    unittest.main()
