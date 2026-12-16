"""吟遊詩人 (歌い語る人) が語る話の台帳を、本物の村の記録から作る (読むだけ。村のデータは変えない)。

出力: sim/society/bard/stories.json
- 話は Society 1.0 の記録 (0〜489 日目) と、最初の 5 人の最後の 1 人の死だけ。
- 本文は記録の言葉をそのまま使う (掟の文は laws.json の text。亡くなった人は people.json の欄から決まった型で書く)。
  掟の文が台帳の本文に入っていることを assert で確かめる (記録にない言葉を語らせない)。
- 使い方: python3.13 sim/society/tools/build_bard_stories.py [--data sim/society/data]
"""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
# (番号, 題, 掟の番号)。題は短く。掟の文は記録のまま
LAWS = [
    ("B01", "最初の掟", "L0"),
    ("B02", "行き先を伝える", "L1"),
    ("B03", "帰ったら話そう", "L10"),
    ("B04", "狩りと採集に分かれる", "L15"),
    ("B05", "空腹の人に気づく", "L18"),
    ("B06", "冬は北の林へ", "L28"),
    ("B07", "ザガを火で遠ざける", "L38"),
    ("B08", "雨の夜と屋根", "L44"),
    ("B09", "採集に失敗した日", "L56"),
    ("B10", "集めた人が空腹では", "L67"),
]
# (番号, 題, 人の番号)。亡くなった日・原因・年は people.json の欄
DEATHS = [
    ("B11", "村で最初の死", "P005"),
    ("B12", "ザガに亡くなった人", "P001"),
    ("B13", "最初の 5 人の、さいごのひとり", "P002"),
]
MAXLEN = 190  # 語りの本文の長さ (era2 の 1 回の話は 200 字まで)


def build(data):
    laws = {r["id"]: r for r in json.loads((data / "records" / "laws.json").read_text(encoding="utf-8"))}
    people = {r["id"]: r for r in json.loads((data / "records" / "people.json").read_text(encoding="utf-8"))}
    out = []
    for sid, title, lid in LAWS:
        r = laws[lid]
        text = r["text"].strip()
        spoken = text if len(text) <= MAXLEN else text[:MAXLEN - 1] + "…"
        assert spoken.rstrip("…") in text, (sid, "記録にない言葉")
        out.append({"id": sid, "title": title, "text": spoken, "day": r["adopted_day"], "kind": "掟",
                    "source": f"records/laws.json {lid} (提案 {r['proposed_day']} 日目・採用 {r['adopted_day']} 日目)"})
    for sid, title, pid in DEATHS:
        r = people[pid]
        d, why, age = r["died_day"], r["death_cause"], r["age_at_death"]
        assert d is not None and r["status"] == "亡くなった", (sid, pid)
        why = {"年": "年をとって"}.get(why, why)  # 記録の死因の「年」は、年をとって亡くなったこと
        text = f"{r['name']}は、{d} 日目に、{age} 歳で亡くなった (記録の死因: {why})"
        out.append({"id": sid, "title": title, "text": text, "day": d, "kind": "亡くなった人",
                    "source": f"records/people.json {pid} ({r['name']})"})
    return sorted(out, key=lambda x: (x["day"], x["id"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(HERE / "data"))
    a = ap.parse_args()
    rows = build(Path(a.data))
    (HERE / "bard").mkdir(exist_ok=True)
    (HERE / "bard" / "stories.json").write_text(json.dumps(
        {"about": "吟遊詩人 (歌い語る人) が語る話。Society 1.0 の記録のまま。tools/build_bard_stories.py が records から作る",
         "stories": rows}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for r in rows:
        print(r["id"], r["day"], r["title"], "|", r["text"][:40])


if __name__ == "__main__":
    main()
