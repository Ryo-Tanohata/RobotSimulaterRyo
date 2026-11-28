"""記録と案の係: くらべる 2 つの写しの村の数え方 (前もって決めた数え方。docs/society_phase/office_prereg.md の 4.)。トークン 0。読むだけ

  PYTHONUTF8=1 python3.13 sim/society/tools/office_measure.py --run O0=sim/society/data_O0 --run O1=sim/society/data_O1 [--years 5] [--out <file.json>]

- はじめの日は、写しの office_start.json の day (年の集まりの歩)。数える年は、その次の年から --years 年 (はじめの日が 32759 なら 273〜277年)。
- 年ごとの数は office.year_facts と同じ数え方 (出来事と日ごとの数。しまった年は archive/ から): 生まれた子・亡くなった人 (うち子)・
  冬のいちばん少ない日の蓄えの日数の目安・年の終わりの蓄え・蓄えが尽きた日 (ききん)・新しいもめごと (収まった)・決まった掟・村を出た家。
- 決める段のうつりかわり: office_start.json のはじめの数と、いまの state の数 (G5 の段・まとめ役・裁き・罰の掟・板に書いた掟・役の段・採用の掟の数)。
- 係の数 (係のある村だけ): 出た案・採用・採用の割合・根拠なし・読まなかった歩・話題ごと、採用した案の「その後」(前の年 → 案の年)。
- records/ がなくても数えられる (写しを SOC_RECORDS=0 で回したとき)。
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent)]
import era2  # noqa: E402
import office  # noqa: E402

YEAR = era2.YEAR
KEYS = ("births", "deaths", "kid_deaths", "store_min_winter", "store_end", "famine", "disputes_new", "disputes_settled", "laws_adopted", "left")
STAGE_KEYS = ("g5_stage", "leader", "judged", "settled", "penalty_laws", "penalties", "g7_written_laws", "g7_office_levels", "g7_levels", "fissions")


def measure(name, path, years=5):
    path = Path(path)
    st = json.loads((path / "state.json").read_text(encoding="utf-8"))
    start = json.loads((path / "office_start.json").read_text(encoding="utf-8")) if (path / "office_start.json").exists() else None
    D0 = start["day"] if start else (((st["era2"]["g7"].get(office.KEY) or {}).get("day")) if st.get("era2", {}).get("g7") else None)
    if D0 is None:
        sys.exit(f"{name}: はじめの日がわからない (office_start.json がない)")
    y0 = (D0 + 1) // YEAR
    done_to = (st["day"] + 1) // YEAR - 1  # 終わった年のうち、いちばん新しい年
    rows = []
    for y in range(y0, y0 + years):
        if y > done_to:
            rows.append({"year": y, "done": False})
            continue
        f = office.year_facts(st, y, data=path) or {"year": y}
        rows.append({"done": True, **{k: f.get(k) for k in ("year",) + KEYS}})
    done = [r for r in rows if r["done"]]
    tot = {k: sum(r[k] or 0 for r in done) for k in ("births", "deaths", "kid_deaths", "famine", "disputes_new", "laws_adopted", "left")}
    wins = [r["store_min_winter"] for r in done if r.get("store_min_winter") is not None]
    tot["store_min_winter_min"] = min(wins) if wins else None
    tot["low_winters"] = sum(1 for v in wins if v < 30)  # 冬のいちばん少ない日が 30 日分より少ない年
    ind = (st.get("era_info") or {}).get("indicators") or {}
    stage = {"start": {k: (start or {}).get("indicators", {}).get(k) for k in STAGE_KEYS} if start else None,
             "end": {k: ind.get(k) for k in STAGE_KEYS},
             "laws_adopted_start": (start or {}).get("laws_adopted"),
             "laws_adopted_end": sum(1 for lw in st["laws"] if lw["status"] == "採用")}
    out = {"run": name, "start_day": D0, "end_day": st["day"], "years": rows, "total": tot, "stage": stage, "office": None}
    o = ((st.get("era2") or {}).get("g7") or {}).get(office.KEY)
    if o:
        s = office.summary(o)
        by = {}
        for pr in o["props"]:
            if pr["status"] in ("採用", office.WITHDRAWN):
                t = by.setdefault(pr["topic"], [0, 0])
                t[0] += 1
                t[1] += pr["status"] == "採用"
        out["office"] = {**s, "by_topic": by, "clerks": o.get("clerks", []),
                         "adopted": [{"law": pr["law"], "year": pr["year"], "topic": pr["topic"], "text": pr["text"], "after": office.after_text(o, pr)}
                                     for pr in o["props"] if pr["status"] == "採用"],
                         "props_rows": [{k: pr.get(k) for k in ("id", "law", "year", "topic", "status", "yes", "no", "text", "because")} for pr in o["props"]]}
    return out


def table(res):
    lines = ["| 数 | " + " | ".join(r["run"] for r in res) + " |", "|---|" + "---|" * len(res)]
    keys = [("亡くなった人", "deaths"), ("うち子", "kid_deaths"), ("生まれた子", "births"), ("ききん (蓄えが尽きた日)", "famine"),
            ("冬の蓄えのいちばん少ない日 (日分)", "store_min_winter_min"), ("冬が 30 日分より少ない年", "low_winters"),
            ("新しいもめごと", "disputes_new"), ("決まった掟", "laws_adopted"), ("村を出た家", "left")]
    for w, k in keys:
        lines.append(f"| {w} | " + " | ".join(str(r["total"].get(k)) for r in res) + " |")
    for k in STAGE_KEYS:
        lines.append(f"| 決める段: {k} (はじめ→いま) | " + " | ".join(f"{(r['stage']['start'] or {}).get(k)}→{r['stage']['end'].get(k)}" for r in res) + " |")
    lines.append("| 係の案 (出た・採用・割合) | " + " | ".join(
        (f"{r['office']['props']}・{r['office']['adopted']}・" + (f"{round(r['office']['rate'] * 100)}%" if r["office"]["rate"] is not None else "-")) if r["office"] else "係なし"
        for r in res) + " |")
    lines.append("| 数えた年 | " + " | ".join(f"{sum(y['done'] for y in r['years'])} / {len(r['years'])}" for r in res) + " |")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="append", required=True, help="名前=置き場所")
    ap.add_argument("--years", type=int, default=5)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    res = [measure(*r.split("=", 1), years=a.years) for r in a.run]
    print(table(res))
    if a.out:
        Path(a.out).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"書いた: {a.out}")
    return res


if __name__ == "__main__":
    main()
