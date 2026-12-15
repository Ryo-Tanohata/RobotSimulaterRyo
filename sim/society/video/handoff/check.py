"""受け渡しの札の、出す前の確かめ (時空ツアーの tools/village/gate.py と同じ 6 つ + 札の形)。
   python3 check.py day01.json   → 問題がなければ「通過」、あれば「止める」と理由 (終わりの番号 1)"""
import json
import sys

AI_WORDS = ("AI を使って作", "AIを使って作", "AI で作", "AIで作", "AI を使って制作", "AIを使って制作")
KINDS = ("話", "ショート", "章のまとめ", "長尺")


def check_item(it):
    t, d = it.get("title", ""), it.get("description", "")
    p = []
    if not t.startswith("川辺の五人"): p.append("題の頭が「川辺の五人」でない")
    if "架空のシミュレーション" not in t + d: p.append("題にも概要欄にも「架空のシミュレーション」がない")
    if not any(w in d for w in AI_WORDS): p.append("概要欄に AI で作っている旨がない")
    if len(t) > 100: p.append("題が 100 字を超える")
    if len(d.encode("utf-8")) > 5000: p.append("概要欄が 5000 バイトを超える")
    if "<" in t + d or ">" in t + d: p.append("< > がある")
    if it.get("kind") not in KINDS: p.append(f"種類が {KINDS} のどれでもない")
    if not it.get("file"): p.append("動画のファイル名がない")
    if not it.get("youtube") and not (it.get("drive_url") or it.get("handoff")): p.append("まだ上げていないのに、受け渡しの場所 (handoff か drive_url) がない")
    return p


def main(path):
    c = json.load(open(path, encoding="utf-8"))
    out, bad = [], False
    for i, it in enumerate(c.get("items", []), 1):
        p = check_item(it)
        bad |= bool(p)
        out.append({"n": i, "file": it.get("file"), "verdict": "止める" if p else "通過", "problems": p})
    print(json.dumps({"day": c.get("day"), "verdict": "止める" if bad or not out else "通過", "items": out}, ensure_ascii=False, indent=1))
    return 1 if bad or not out else 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
