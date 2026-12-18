"""P0 (コピー村) の人ごと・年ごとの仕事の日数を、出来事から数える (読むだけ)。出来事 1 件 = 1 人が 1 日その仕事をした、とみなす (近似)。
使い方: from p0_person_years import load; Y, P = load('sim/society/data_P0', 329, 336)"""
import json, os, collections, pathlib
JOBS = ("畑仕事", "水の道を掘る", "水の作業場で働く", "土器", "木から取る", "道具", "燃える石を掘る", "住まい", "字を教える", "知らせを書く", "頼み書き", "字を習う")


def load(data, y0, y1):
    data = pathlib.Path(data)
    st = json.load(open(data / "state.json", encoding="utf-8"))
    P = {p["name"]: p for p in st["people"]}
    ev_by = {}
    for y in range(y0, y1 + 1):
        f = data / "archive" / f"events_{y:04d}.jsonl"
        if f.exists():
            ev_by[y] = (json.loads(l) for l in open(f, encoding="utf-8"))
    mem = collections.defaultdict(list)
    for e in st["events"]:
        if y0 <= e["day"] // 120 <= y1:
            mem[e["day"] // 120].append(e)
    Y = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))  # Y[年][名前][仕事] = 日
    tot = collections.defaultdict(collections.Counter)  # 村全体
    for y in range(y0, y1 + 1):
        it = ev_by.get(y) or mem.get(y) or []
        for e in it:
            t = e["type"]
            if t in JOBS or t == "話す":
                n = e.get("who")
                if n:
                    Y[y][n][t] += 1
                    tot[y][t] += 1
    bard = (st["era2"]["g7"].get("bard") or {})
    return Y, P, tot, bard, st
