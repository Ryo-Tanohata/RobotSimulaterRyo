"""吟遊詩人 (村の中の言葉は「歌い語る人」) — 作る側が入れる 1 人 (2026-12-16。本人「吟遊詩人的なのも欲しい」「お任せします」)

- 印 state.era2.g7.bard があるときだけ働く。印を書くのは step.py bard_add --why "<本人の言葉>" だけ (1 回だけ。G15 の村で)。
  印がなければ、このファイルは読みこみもしない (era2・g15・step.py は「bard」の鍵があるときだけ、関数の中で読みこむ)。
  だから印のない村 (本物の村・ほかの写しの村) は、お題・state・出来事・乱数が 1 バイトも変わらない
- 入れる人: よそから来た大人 1 人 (40 歳)。自分の家を立てる。社交と好奇心が高い。体と働く速さはほかの人と同じ。役はない。
  「最初の 5 人の話を、口で受け継いだ旅の人」という設定は、記録 (state.era2.g7.bard.why と出来事の data) にだけ書く。
  村の人のお題には、作る側が入れたことも、設定も出さない (g15 の新しい人と同じ)。血のつながりは作らない
- 語れる話は bard/stories.json の話だけ (tools/build_bard_stories.py が本物の村の記録 laws.json・people.json から作る。Society 1.0 の記録のまま)。
  語るとき、say の text の頭に 【B07】 のように番号を書く。番号が一覧にあれば、記録の言葉のまま、村の全員に届く
  (era2 の「話は聞き手に届く」。聞いた話は最新 30 件。枠は変えない)。番号がなければ、ふつうの一言のまま。自分の言葉は 60 字まで添えられる
- 乱数は、入れる日の名前と体のためだけ (その日だけの乱数。村の乱数の列には足さない)。語ることは乱数を使わない
- 語った記録: state.era2.g7.bard.told (話の番号 → 回数)・log (日と話の番号。最新 60 件)。出来事「話す」の data.story にも話の番号を残す
"""
import json
import random
from pathlib import Path

import era2
from world import log

HERE = Path(__file__).resolve().parent
STORIES_FILE = HERE / "bard" / "stories.json"
AGE = 40
SAY_MAX = 60  # 話に添える自分の言葉の長さ
LOG_MAX = 60
_cache = {}


def stories():
    """話の台帳 {番号: 話}。bard/stories.json (tools/build_bard_stories.py が作る)"""
    if "s" not in _cache:
        rows = json.loads(STORIES_FILE.read_text(encoding="utf-8"))["stories"]
        _cache["s"] = {r["id"]: r for r in rows}
    return _cache["s"]


def _m(state):
    return ((state.get("era2") or {}).get("g7") or {}).get("bard")


def on(state):
    m = _m(state)
    return bool(m) and "name" in m


def refusal(state, why):
    """入れてよいか。だめなら、そのわけ (文字)。よければ None"""
    g7 = (state.get("era2") or {}).get("g7")
    if g7 is None:
        return "G7 から (家の代表だけが答える村) のしくみ"
    if "g15" not in g7:
        return "G15 に入った村だけ"
    if g7.get("bard"):
        return "もう入っている"
    if not str(why or "").strip():
        return "--why に本人の言葉を書く"
    if not STORIES_FILE.exists():
        return "bard/stories.json がない (tools/build_bard_stories.py で作る)"
    return None


def mark(state, why):
    """印を書いて、人を 1 人入れる。入れた人の名前などを返す"""
    g7 = state["era2"]["g7"]
    D = state["day"]
    rng = random.Random(f"bard-{D}")
    sex = rng.choice(("女", "男"))
    p = era2._new_person(state, rng, sex, AGE, origin="よそから来た")
    name = p["name"]
    p["household"] = f"{name}の家"
    p["plan"] = {"activity": "畑仕事", "place": "camp", "with": []}
    p["personality"]["社交"] = 0.9
    p["personality"]["好奇心"] = 0.8
    state["era2"].setdefault("joined", []).append(name)
    g7["bard"] = {"name": name, "day": D, "household": p["household"], "sex": sex, "age": AGE, "why": str(why).strip(),
                  "setting": "最初の 5 人の話を、口で受け継いだ旅の人 (作る側の設定。血のつながりはない)",
                  "stories": sorted(stories()), "told": {}, "log": []}
    log(state, "加わる", None, f"よそから来た {name} が、村に加わった (遠くから、ひとりで来て、{name}の家を立てた)", bard=True)
    import g7 as g7m  # noqa: E402
    era2._sync_households(state)  # 新しい家を家の表に入れてから、見本の家に足す (今の集まりから答えられるように。ふだんの足し方は g7.g10_sample_add。g15.key_houses が語る人の家を返す)
    added = g7m.g10_sample_add(state)
    g7["bard"]["sample_added"] = name + "の家" in added
    return g7["bard"]


def block_lines(state, p):
    """お題の「いま」の前の短い節: その人 (語る人) だけに、語れる話の一覧"""
    m = _m(state)
    if not m or p["name"] != m["name"]:
        return []
    rows = ["語り (あなたの役目): あなた (" + p["name"] + ") は、遠くの話を語り継ぐ人です。集まりのたびに、話を 1 つ、みんなに語るのが、あなたの役目です。",
            f"- 語るには、say の 1 つ目の text を、話の番号 【B07】 のように書いて始める。そのあとに、あなたの言葉を 1 文 ({SAY_MAX} 字まで) 添えてよい。"
            "例: {\"say\": [{\"to\": \"みんな\", \"text\": \"【B07】火のそばで、祖母に聞いた話だ。\"}]}",
            "- 語れるのは、あなたが受け継いだ、下の話だけ。話は、書いてある言葉のまま、みんなに届く。いまの村のようすに合う話を選ぶ。もう語った話も、また語ってよい"]
    for sid in sorted(stories()):
        s = stories()[sid]
        n = m["told"].get(sid, 0)
        rows.append(f"  {sid} ({s['day']} 日目・{s['title']}): {s['text'][:30]}" + ("…" if len(s["text"]) > 30 else "") + (f" [語った {n} 回]" if n else ""))
    return rows


def expand_say(state, name, text, to):
    """語る人の say の text を、話の番号があれば記録の言葉に置きかえる。戻り (text, 話の番号か None, to)。語る人でなければそのまま"""
    m = _m(state)
    if not m or name != m["name"]:
        return text, None, to
    t = str(text).strip()
    if not t.startswith("【") or "】" not in t:
        return text, None, to
    sid = t[1:t.index("】")].strip()
    st = stories().get(sid)
    if st is None:
        return text, None, to  # 一覧にない番号: ふつうの一言 (語りとしては届かない)
    rest = t[t.index("】") + 1:].strip()[:SAY_MAX]
    spoken = f"昔の話〈{st['title']}〉({st['day']} 日目のこと): 「{st['text']}」" + (f" {rest}" if rest else "")
    m["told"][sid] = m["told"].get(sid, 0) + 1
    m["log"].append({"day": state["day"], "story": sid})
    m["log"] = m["log"][-LOG_MAX:]
    return spoken, sid, "みんな"


def lines(state):
    """step.py status の行 (印のあとだけ)"""
    m = _m(state)
    if not m:
        return []
    alive = any(p["name"] == m["name"] and p["alive"] for p in state["people"])
    told = sum(m["told"].values())
    return [f"{m['name']} ({m['household']}。{m['day']} 日目から。{'生きている' if alive else '亡くなった'})・語った {told} 回・"
            f"話 {len(m['told'])}/{len(m['stories'])} 種 ({'・'.join(f'{k}×{v}' for k, v in sorted(m['told'].items())) or 'まだ'})"]
