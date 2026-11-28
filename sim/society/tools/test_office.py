"""記録と案の係 (office.py・step.py office / office_read・季節のつなぎ・年報の節・数え方・ワークフロー) の試し。小さな作りものの state だけ使う
(本物の data の state は読まない。本物の村で断るかは、state を読む前に断ることを確かめる)

  PYTHONUTF8=1 python3.13 sim/society/tools/test_office.py

- 係なし: どのつなぎも何もしない (state もお題の文も 1 字も変わらない)。step.py who に OFFICE の行は出ない。年報の節も出ない
- 係あり: 係を選ぶ (読み書きできる大人・年・まとめ役でない・字の仕事の日) / 書きつけ / 係のお題 / 案を読む (根拠のない案は出さない) /
  集まりのお題に節を足す・strip で戻る / 集まりで決まる (採用・取り下げ) / 係の交代 / 年報の節 / 数え方
- 断る: 本物の村 (state を読まない)・実験 3/4 の写し・G10 のない村・season でない段階
- ワークフロー: OFFICE の行がないと係のことは何もしない / あると、係の答えと office_read が集まりの答えより先
"""
import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOC = HERE.parent
sys.path[:0] = [str(SOC), str(HERE)]
import era2  # noqa: E402
import knowledge  # noqa: E402
import office  # noqa: E402

YEAR = era2.YEAR
D_END = 3 * YEAR - 1  # 3 年目の終わりの日 (年の集まりの歩)
PROMPT = "# 決まり\nあれこれ\n\n## 集団の掟\n- [L0] 夜はキャンプから離れない\n\n## いま\n360 日目、夏。\n\n## 答えの形 (JSON)\n{\"feeling\": \"...\"}"


def person(name, age, house, child=False, alive=True):
    return {"name": name, "age": age, "sex": "女", "household": house, "alive": alive, "child": child, "hunger": 0.0, "heard": [], "trust": {}}


def fixture():
    """小さな村: 大人 6 人 (読める人 4)・子 2 人。2 年分の出来事と日ごとの数"""
    ppl = [person("アキ", 40, "アキの家"), person("イネ", 30, "アキの家"), person("ウタ", 25, "ウタの家"),
           person("エマ", 58, "ウタの家"), person("オト", 35, "オトの家"), person("カヤ", 50, "オトの家"),
           person("キコ", 5, "アキの家", child=True), person("クミ", 8, "オトの家", child=True)]
    ev, stats, n = [], [], 0
    for y in (1, 2):
        lo = y * YEAR
        for d, t, txt in ((lo + 5, "生まれる", "アキ に子が生まれた"), (lo + 70, "死", "ケン (4 歳) が病で亡くなった"),
                          (lo + 80, "死", "ロク (61 歳) が年をとって亡くなった"), (lo + 90, "掟", "掟「冬の前に倉を見る」が採用された (賛成 4 / 6)")):
            ev.append({"id": n, "day": d, "type": t, "who": None, "text": txt})
            n += 1
        for d in range(lo, lo + YEAR):
            stats.append({"day": d, "alive": 6, "store": (300 if d % YEAR < 60 else 100 * y) * era2.DAY_FOOD * 6})
    st = {"day": D_END, "phase": "season", "era": "G15", "people": ppl, "events": ev, "stats": stats, "next_event": n,
          "laws": [{"id": "L0", "text": "夜はキャンプから離れない", "proposer": "アキ", "day": 0, "status": "採用", "votes": {}, "because": [], "label": "伝承", "changed": 0}],
          "next_law": 1, "store": [{"kind": "草の種", "kcal": 1000.0}],
          "era2": {"g5": {"stage": 2, "leader": "アキ", "disputes": [
              {"id": "M0", "kind": "倉", "from": "ウタの家", "against": "オトの家", "day": 2 * YEAR + 40, "status": era2.OPEN, "what": "ウタの家の人がオトの家の倉から取った"},
              {"id": "M1", "kind": "ヤギ", "from": "アキの家", "against": "オトの家", "day": 2 * YEAR + 10, "status": "収まった", "what": "ヤギが畑を荒らした"}]},
                   "g7": {"ask": "年", "g10": {"readers": {"アキ": 0, "イネ": 10, "ウタ": 20, "エマ": 30}},
                          "past": [{"days": {"ウタ": {"字を教える": 3, "畑仕事": 20}, "イネ": {"帳をつける": 5}}}]}}}
    return st


def adopt(state, law_id, yes_names, no_names):
    """集まりで票を入れて決める (今までの掟と同じ決まり)"""
    for nm in yes_names:
        knowledge.vote(state, {"name": nm}, [{"id": law_id, "agree": True}])
    for nm in no_names:
        knowledge.vote(state, {"name": nm}, [{"id": law_id, "agree": False}])
    knowledge.settle_meeting(state)


class Off(unittest.TestCase):
    def test_hooks_noop(self):
        s = fixture()
        before = json.dumps(s, ensure_ascii=False, sort_keys=True)
        self.assertFalse(office.on(s))
        self.assertIs(office.apply(s, s["people"][0], PROMPT), PROMPT)
        office.season_end(s)
        office.before_meeting(s)
        office.after_meeting(s)
        self.assertIsNone(office.waiting(s))
        self.assertFalse(office.due(s))
        self.assertIsNone(office.write_prompt(s, lambda k: Path("/nonexistent")))
        self.assertIsNone(office.status_line(s))
        self.assertEqual(json.dumps(s, ensure_ascii=False, sort_keys=True), before)

    def test_real_prompt_unchanged(self):
        """本物の年の集まりのお題 1 通 (読むだけ) も、係がなければ 1 字も変わらない"""
        d = SOC / "data" / "prompts" / "day32639" / "season"
        fs = sorted(d.glob("*.md"))[:1] if d.exists() else []
        if not fs:
            self.skipTest("本物のお題がない")
        t = fs[0].read_text(encoding="utf-8")
        self.assertIs(office.apply(fixture(), {"name": "x"}, t), t)
        self.assertEqual(t.count(office.ANCHOR), 1)  # 係があるときに節を足す見出しは 1 つだけ

    def test_report_none(self):
        import year_report as YR
        self.assertIsNone(YR.office_part(fixture(), 2))


class On(unittest.TestCase):
    def setUp(self):
        self.s = fixture()
        self.o = office.turn_on(self.s, "試し")

    def test_clerk_choice(self):
        # 読める大人 (アキ・イネ・ウタ・エマ) のうち、アキはまとめ役、エマは 55 歳をこえる。字の仕事の日はイネ 5・ウタ 3 → イネ
        self.assertEqual(self.o["clerk"], "イネ")
        self.assertEqual(self.o["clerks"][0]["house"], "アキの家")
        self.assertTrue(any(e["type"] == "係" for e in self.s["events"]))
        self.assertIsNone(office.turn_on(self.s, "もう一度"))

    def test_book(self):
        b = self.o["book"]
        self.assertEqual(sorted(b), ["1", "2"])
        f = b["2"]
        self.assertEqual((f["births"], f["deaths"], f["kid_deaths"], f["laws_adopted"]), (1, 2, 1, 1))
        self.assertEqual(f["store_min_winter"], 200)  # 冬は 100 × 2 年目 = 200 日分
        self.assertEqual((f["disputes_new"], f["disputes_settled"], f["disputes_open"]), (2, 1, 1))
        self.assertEqual(f["pop"], 8)
        self.assertIn("記2 (2年)", office.book_line(f))

    def test_prompt_and_read(self):
        self._read()

    def _read(self):
        self.assertTrue(office.due(self.s))
        with tempfile.TemporaryDirectory() as t:
            f = office.write_prompt(self.s, lambda k: Path(t) / k)
            txt = f.read_text(encoding="utf-8")
        self.assertEqual(f.name, "イネ.md")
        for w in ("記録と案の係", "## 係の書きつけ", "- 記2 (2年)", "[M0]", "[L0]", "## 答えの形 (JSON)", "命じない"):
            self.assertIn(w, txt)
        self.assertEqual(office.waiting(self.s), "イネ")
        before = json.dumps(self.s, ensure_ascii=False, sort_keys=True)
        office.clerk_prompt(self.s)  # お題を書いても state は変わらない
        self.assertEqual(json.dumps(self.s, ensure_ascii=False, sort_keys=True), before)
        ans = json.dumps({"book": "2 年目は子が 1 人亡くなった", "troubles": ["倉のもめごと"],
                          "proposals": [{"text": "冬の前に、読める大人が村の倉の量を板に書いて知らせよう", "topic": "蓄え", "because": ["記2", "M0"], "why": "冬に減る"},
                                        {"text": "根拠のない案", "topic": "?", "because": ["記99"], "why": ""},
                                        {"text": "3 つ目は数えない", "topic": "その他", "because": ["記2"]}]}, ensure_ascii=False)
        rows = office.read_answer(self.s, ans)
        self.assertEqual([r["status"] for r in rows], ["出した", "根拠なし"])
        self.assertEqual(rows[1]["topic"], "その他")
        lw = self.s["laws"][-1]
        self.assertEqual((lw["proposer"], lw["status"], lw["office"]["id"]), ("イネ", "提案", "O3-1"))
        self.assertNotIn("penalty", lw)
        self.assertFalse(office.due(self.s))
        self.assertIsNone(office.waiting(self.s))
        self.assertEqual(self.o["notes"]["2"], "2 年目は子が 1 人亡くなった")
        # 集まりのお題に節を足す・strip で戻る
        out = office.apply(self.s, self.s["people"][1], PROMPT)
        self.assertNotEqual(out, PROMPT)
        self.assertLess(out.index(office.HEAD), out.index("## いま"))
        self.assertIn(f"[{lw['id']}]", out)
        self.assertEqual(office.strip(out), PROMPT)
        with self.assertRaises(ValueError):
            office.apply(self.s, self.s["people"][1], PROMPT.replace("## いま", "## 今"))
        return lw

    def test_adopt(self):
        lw = self._read()
        adopt(self.s, lw["id"], ["アキ", "イネ", "ウタ", "エマ"], ["オト"])
        office.after_meeting(self.s)
        pr = self.o["props"][0]
        self.assertEqual((pr["status"], pr["yes"], pr["no"]), ("採用", 4, 1))
        self.assertEqual(lw["status"], "採用")
        self.assertEqual(office.summary(self.o)["rate"], 1.0)

    def test_withdraw(self):
        lw = self._read()
        adopt(self.s, lw["id"], ["アキ"], ["オト", "カヤ"])
        office.after_meeting(self.s)
        self.assertEqual(self.o["props"][0]["status"], office.WITHDRAWN)
        self.assertEqual(lw["status"], office.WITHDRAWN)
        self.assertNotIn(lw["id"], office.section(self.s))  # 取り下げた案は節に出ない
        self.assertIn("取り下げ", self.s["events"][-1]["text"])

    def test_missed(self):
        office.before_meeting(self.s)
        self.assertEqual(self.o["missed"][0]["clerk"], "イネ")
        self.assertFalse(office.due(self.s))
        self.assertEqual(office.today_props(self.s), [])

    def test_empty_answer(self):
        self.assertEqual(office.read_answer(self.s, ""), [])
        self.assertEqual(self.o["missed"][-1]["why"], "答えがない・読めない")

    def test_replace_clerk(self):
        next(p for p in self.s["people"] if p["name"] == "イネ")["alive"] = False
        office.ensure_clerk(self.s)
        self.assertEqual(self.o["clerk"], "ウタ")
        self.assertEqual(self.o["clerks"][0]["why"], "亡くなった")

    def test_season_end_year(self):
        self.s["day"] = 4 * YEAR - 1
        self.s["stats"] += [{"day": d, "alive": 6, "store": 50 * era2.DAY_FOOD * 6} for d in range(3 * YEAR, 4 * YEAR)]
        office.season_end(self.s)
        self.assertEqual(self.o["book"]["3"]["store_min_winter"], 50)
        self.s["day"] = 4 * YEAR + 29  # 年の途中では書かない
        n = len(self.o["book"])
        office.season_end(self.s)
        self.assertEqual(len(self.o["book"]), n)

    def test_report_and_measure(self):
        lw = self._read()
        adopt(self.s, lw["id"], ["アキ", "イネ", "ウタ", "エマ"], [])
        office.after_meeting(self.s)
        import year_report as YR
        q = YR.office_part(self.s, 3)
        self.assertEqual(len(q["rows"]), 2)
        h = []
        YR.office_html(q, h.append)
        page = "".join(h)
        for w in ("係の案・採否・その後", "確か", "説", "わかっていない", "採用"):
            self.assertIn(w, page)
        import office_measure as OM
        with tempfile.TemporaryDirectory() as t:
            self.s["day"] = 4 * YEAR - 1
            self.s["stats"] += [{"day": d, "alive": 6, "store": 20 * era2.DAY_FOOD * 6} for d in range(3 * YEAR, 4 * YEAR)]
            (Path(t) / "state.json").write_text(json.dumps(self.s, ensure_ascii=False), encoding="utf-8")
            (Path(t) / "office_start.json").write_text(json.dumps({"arm": "O1", "day": D_END, "indicators": {"g5_stage": 2}, "laws_adopted": 1}), encoding="utf-8")
            r = OM.measure("O1", t, years=2)
        self.assertEqual([y["done"] for y in r["years"]], [True, False])
        self.assertEqual(r["total"]["store_min_winter_min"], 20)
        self.assertEqual(r["total"]["low_winters"], 1)
        self.assertEqual(r["office"]["adopted"][0]["law"], lw["id"])
        self.assertIn("係の案", OM.table([r]))


class Refuse(unittest.TestCase):
    def test_refusals(self):
        s = fixture()
        real = SOC / "data"
        self.assertIn("本物の村", office.refusal(s, real, real))
        self.assertIsNone(office.refusal(s, Path("/tmp/x"), real))
        t = copy.deepcopy(s)
        t["era2"]["g7"]["exp4"] = {"arm": "B0"}
        self.assertIn("実験 4", office.refusal(t, Path("/tmp/x"), real))
        t = copy.deepcopy(s)
        del t["era2"]["g7"]["g10"]
        self.assertIn("字", office.refusal(t, Path("/tmp/x"), real))
        t = copy.deepcopy(s)
        t["phase"] = "night"
        self.assertIn("season", office.refusal(t, Path("/tmp/x"), real))

    def _run(self, data, *args):
        env = dict(os.environ, SOC_DATA=str(data), PYTHONUTF8="1", PYTHONIOENCODING="utf-8", SOC_RECORDS="0", SOC_ARCHIVE="0")
        return subprocess.run([sys.executable, str(SOC / "step.py"), *args], env=env, capture_output=True, text=True, timeout=120)

    def test_step_real_refused(self):
        real = SOC / "data"
        st = real / "state.json"
        m = st.stat().st_mtime_ns if st.exists() else None
        for cmd in ("office", "office_read"):
            r = self._run(real, cmd)
            self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
            self.assertIn("本物の村", r.stdout)
        if m is not None:
            self.assertEqual(st.stat().st_mtime_ns, m)

    def test_step_copy(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / "data_O1"
            d.mkdir()
            (d / "state.json").write_text(json.dumps(fixture(), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            r = self._run(d, "office", "--note", "試し")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("係: イネ", r.stdout)
            st = json.loads((d / "state.json").read_text(encoding="utf-8"))
            self.assertEqual(st["era2"]["g7"]["office"]["clerk"], "イネ")
            self.assertTrue((d / "prompts" / f"day{D_END:03d}" / "office" / "イネ.md").exists())
            r = self._run(d, "office")
            self.assertIn("もういる", r.stdout)
            # 集まりの答えがあると office_read は断る (係の案は出さない)
            a = d / "answers" / f"day{D_END:03d}" / "season"
            a.mkdir(parents=True)
            (a / "アキ.json").write_text("{}", encoding="utf-8")
            r = self._run(d, "office_read")
            self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
            self.assertIn("答えがもうある", r.stdout)


class Setup(unittest.TestCase):
    def test_setup_src(self):
        """tools/office_setup.py --src: 2 つの写し (O0 はもとと同じ・O1 は係と係のお題)。作った写しは消す"""
        names = "data_Otest0_tmp,data_Otest1_tmp"
        dirs = [SOC / n for n in names.split(",")]
        for d in dirs:
            self.assertFalse(d.exists())
        try:
            with tempfile.TemporaryDirectory() as t:
                src = Path(t) / "data"
                (src / "prompts" / f"day{D_END:03d}" / "season").mkdir(parents=True)
                (src / "prompts" / f"day{D_END:03d}" / "season" / "アキ.md").write_text(PROMPT, encoding="utf-8")
                (src / "state.json").write_text(json.dumps(fixture(), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
                (src / "answers" / f"day{D_END:03d}" / "season").mkdir(parents=True)
                (src / "answers" / f"day{D_END:03d}" / "season" / "アキ.json").write_text("{}", encoding="utf-8")
                r = subprocess.run([sys.executable, str(HERE / "office_setup.py"), "--src", str(src), "--names", names],
                                   capture_output=True, text=True, timeout=120, env=dict(os.environ, PYTHONUTF8="1"))
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertIn("確かめ", r.stdout)
                self.assertEqual((dirs[0] / "state.json").read_text(encoding="utf-8"), (src / "state.json").read_text(encoding="utf-8"))
                self.assertFalse((dirs[0] / "answers").exists())  # 答えは写さない
                s1 = json.loads((dirs[1] / "state.json").read_text(encoding="utf-8"))
                self.assertEqual(s1["era2"]["g7"]["office"]["clerk"], "イネ")
                self.assertTrue((dirs[1] / "prompts" / f"day{D_END:03d}" / "office" / "イネ.md").exists())
                self.assertEqual(json.loads((dirs[0] / "office_start.json").read_text(encoding="utf-8"))["arm"], "O0")
                # もうあれば作らない
                r = subprocess.run([sys.executable, str(HERE / "office_setup.py"), "--src", str(src), "--names", names], capture_output=True, text=True, timeout=60)
                self.assertNotEqual(r.returncode, 0)
        finally:
            for d in dirs:
                shutil.rmtree(d, ignore_errors=True)

    def test_check_state(self):
        import office_setup as OS
        s = fixture()
        self.assertIsNone(OS.check_state(s))
        self.assertIn("HOLD", OS.check_state(dict(s, hold=True)))
        self.assertIn("年の最後", OS.check_state(dict(s, day=D_END - 30)))


WF_MOCK = r"""
const fs = require('fs')
const src = fs.readFileSync(process.argv[2], 'utf8').replace('export const meta', 'const meta')
const office = process.argv[3] === '1'
const calls = []
const status = `DAY 359 season False\nPHASE G15\nHOLD none\nMODE year\nMEET 年\nNAMES アキ\nFEEL \nCOUNCIL \n` + (office ? 'OFFICE イネ\n' : '') + 'ASKLOG True\n'
async function agent(p, o) {
  calls.push(o.label)
  if (/step\.py who/.test(p)) return status
  if (/season_step\.sh/.test(p)) return 'season exit=0\n359 日目まで進んだ'
  if (/CHECKED/.test(p)) return 'CHECKED'
  if (/office_read/.test(p)) return '* 係 イネ の答えを読んだ'
  if (/answers\/day359\/office && ls/.test(p)) return calls.filter((c) => /係 イネ/.test(c)).length ? 'イネ.json' : ''
  return 'done'
}
async function parallel(fs_) { for (const f of fs_) await f() }
const AF = Object.getPrototypeOf(async function () {}).constructor
new AF('args', 'agent', 'parallel', 'log', src)({ mode: 'year', years: 1, data: 'sim/society/data_O1', py: 'python3.13' }, agent, parallel, () => {})
  .then((r) => console.log(JSON.stringify({ calls, why: r.why })))
"""


class Workflow(unittest.TestCase):
    def _go(self, on):
        if not shutil.which("node"):
            self.skipTest("node がない")
        with tempfile.TemporaryDirectory() as t:
            m = Path(t) / "mock.js"
            m.write_text(WF_MOCK, encoding="utf-8")
            r = subprocess.run(["node", str(m), str(HERE / "society2_seasons_workflow.js"), "1" if on else "0"], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout.strip().splitlines()[-1])

    def test_no_office_line(self):
        out = self._go(False)
        self.assertFalse(any("係" in c for c in out["calls"]))
        self.assertEqual(out["why"], "end")

    def test_office_first(self):
        out = self._go(True)
        c = out["calls"]
        i_clerk = next(i for i, x in enumerate(c) if x.startswith("d359 係 イネ"))
        i_read = c.index("d359 係の案を読む")
        i_rep = next(i for i, x in enumerate(c) if x.startswith("d359 アキ"))
        self.assertLess(i_clerk, i_read)
        self.assertLess(i_read, i_rep)
        self.assertEqual(sum(x.startswith("d359 係 イネ") for x in c), 1)  # 答えがあればやり直さない


if __name__ == "__main__":
    unittest.main(verbosity=2)
