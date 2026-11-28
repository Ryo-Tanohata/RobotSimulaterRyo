#!/usr/bin/env python3
"""川辺の村の年報 (1 年に 1 枚の HTML)。本人にスマホで見てもらう、やさしい日本語のページを作る。

使い方:
  python3.13 sim/society/tools/year_report.py --data sim/society/data --year 119 [--tokens 6123456] [--decide "決めてほしいこと"] \
      --out sim/society/reports/year119.html

  --data    state.json と records/ のあるフォルダ (読むだけ。何も書かない)
  --year    年 (Y年 = 通しの日 Y*120 〜 Y*120+119。118年120日目 = 14279 日目)
  --tokens  この 1 年に使ったトークンの数 (あれば見出しに出す)
  --decide  本人に決めてほしいこと (なければ「なし」と出す)
  --no-tech テクノロジーの節を作らない (テクノロジーツリーの計算に 20 秒ほどかかるので、急ぐとき)
  --out     書く HTML のファイル。sim/society/data/ の下には書かない

読むもの: data/state.json (しまった年の出来事は data/archive/ から)・data/records/ (season_village.jsonl・people.json・laws.json・snapshots/)・
  techtree/ (tools/build_tech_tree.py の build をそのまま使う)。G9・G10・G11 の条件の数え方は g9.py・g10.py・g11.py の決まり (目標の数) をそのまま使う。
出すもの: 1 つの HTML (CSS も図も中に入れる。外のファイルを読まない)。
出さないもの: 接地度・答えた人の数・よその便りの札の番号と史実の出どころなど。
  (2026-11-22 本人の決め「【シ】の数を札つきで出す」: いちばん上のダッシュボードには、村の会計 (村の生産)・持ち物の差 (ジニ係数) なども
   札「シ」をつけて出す。計算は tools/stats_calc.py (統計のページ app/stats.html と同じ)。数の定義は tools/stats_indicators.json)
  (ダッシュボードとちがい、本人むけの報告なので、人の名前・年齢・人数・条件の物差しは出す。)
"""
import argparse
import collections
import html
import json
import os
import re
import sys
import time
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
SOC = os.path.dirname(HERE)
sys.path.insert(0, SOC)
sys.path.insert(0, HERE)
import archive  # noqa: E402
import era2  # noqa: E402
import g9 as G9  # noqa: E402
import g10 as G10  # noqa: E402
import g11 as G11  # noqa: E402
import g12 as G12  # noqa: E402  (読むのは数の決まりだけ。state は変えない)
import g13 as G13  # noqa: E402  (読むのは数の決まりだけ。state は変えない)
import g14 as G14  # noqa: E402  (読むのは数の決まりだけ。state は変えない)
import g15 as G15  # noqa: E402  (同じ。G15 の棒と節・作る側が入れた人の 1 年)
import records  # noqa: E402
import stats_calc as SC  # noqa: E402  (2026-11-22: 統計の計算。年報のダッシュボードと統計のページで同じ数にする)

YEAR = era2.YEAR
SC_TAGS = {"村": "村の人がつけた帳", "調": "考古学で分かる跡", "シ": "シミュレーションだけが知る本当の数"}
PROTECTED = os.path.realpath(os.path.join(SOC, "data"))
SEASONS = ("夏", "秋", "冬", "春")
DEATH_WORD = {"病": "病気で", "子": "小さいうちに", "年": "年をとって", "ザガ": "ザガ (村をおそう獣) におそわれて", "飢え": "飢えて"}
yd = records.day_label  # 通しの日 → 「118年120日目」


# ---------------------------------------------------------------- 読む

def _json(p, tries=5):
    """読むだけ。ワークフローが書いている最中なら少し待って読み直す"""
    for i in range(tries):
        try:
            return json.loads(Path(p).read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            if i == tries - 1:
                raise
            time.sleep(2)


def _jsonl(p):
    if not Path(p).exists():
        return []
    with open(p, encoding="utf-8") as fh:
        return [json.loads(x) for x in fh if x.strip()]


def year_list(state, data, kind, y):
    """その年の events / knowledge_log。しまった年は data/archive/ のファイル (その年が全部そろう) から読む"""
    up = (state.get("archive") or {}).get("upto")
    if up is not None and y <= up:
        return archive._read(archive.path(data, kind, y))
    lo, hi = y * YEAR, y * YEAR + YEAR - 1
    return [x for x in state.get(kind, []) if lo <= x.get("day", -1) <= hi]


def snap_end(data, y):
    """その年の最後の季節の終わりの控え (なければ None)"""
    rows = _jsonl(records.snap_path(data, y * YEAR + YEAR - 1))
    rows = [r for r in rows if r.get("day", -1) // YEAR == y]
    return max(rows, key=lambda r: r["day"]) if rows else None


def load(data, y):
    data = Path(data)
    st = _json(data / "state.json")
    sv = _jsonl(data / "records" / "season_village.jsonl")
    by_year = {}
    for r in sv:
        by_year.setdefault(r["year"], []).append(r)
    people = {p["id"]: p for p in _json(data / "records" / "people.json")}
    laws = _json(data / "records" / "laws.json")
    return {"state": st, "data": data, "seasons": by_year, "people": people, "laws": laws,
            "events": year_list(st, data, "events", y), "knowledge": year_list(st, data, "knowledge_log", y),
            "snap": snap_end(data, y), "snap_prev": snap_end(data, y - 1)}


# ---------------------------------------------------------------- 数える

def phase_of_year(D, y):
    rows = D["seasons"].get(y, [])
    eras = [r.get("era_end") or r.get("era") for r in rows if r.get("era_end") or r.get("era")]  # era は季節のはじめ、era_end は季節の終わりのフェーズ
    if eras:
        return max(set(eras), key=lambda e: (eras.count(e), eras.index(e)))
    log = D["state"].get("era_log") or []
    lo = y * YEAR
    cur = None
    for x in log:
        if x["day"] <= lo:
            cur = x["era"]
    return cur or D["state"].get("era")


def people_part(D, y):
    rows = sorted(D["seasons"].get(y, []), key=lambda r: r["season_end_day"])
    prev = sorted(D["seasons"].get(y - 1, []), key=lambda r: r["season_end_day"])
    P = D["people"]
    births, deaths, joined, left = [], [], [], []
    for r in rows:
        births += r.get("births") or []
        deaths += [d["id"] for d in r.get("deaths") or []]
        joined += r.get("joined") or []
        left += r.get("left") or []
    end, start = (rows[-1] if rows else None), (prev[-1] if prev else None)
    dl = []
    for pid in deaths:
        p = P.get(pid) or {}
        dl.append({"name": p.get("name", pid), "age": p.get("age_at_death"), "cause": p.get("death_cause"), "day": p.get("died_day")})
    harvest = sum((r.get("fields") or {}).get("harvested") or 0 for r in rows)
    sown = sum((r.get("fields") or {}).get("seed") or 0 for r in rows)
    return {"rows": rows, "start": start, "end": end, "births": births, "deaths": dl, "joined": joined, "left": left,
            "harvest": harvest, "sown": sown, "complete": len(rows) == 4 and rows[-1]["season_end_day"] == y * YEAR + YEAR - 1}


def pop_history(D, y, n=10):
    out = []
    for yy in range(y - n, y + 1):
        rows = sorted(D["seasons"].get(yy, []), key=lambda r: r["season_end_day"])
        if rows:
            out.append({"year": yy, "adults": rows[-1]["adults"], "children": rows[-1]["children"], "population": rows[-1]["population"]})
    return out


def ind(snap):
    return ((snap or {}).get("era_info") or {}).get("indicators") or {}


def _g7(st):
    return (st.get("era2") or {}).get("g7") or {}


def g9_data(st):
    """G9 の帳簿: G9 のあいだは g7.g9、G10 に入ったあとは閉じたときの写し (g7.closed9) と g7.before.G9.g9"""
    g7 = _g7(st)
    live = g7.get("g9") or {}
    closed = g7.get("closed9") or {}
    before = ((g7.get("before") or {}).get("G9") or {}).get("g9") or {}
    used = dict(live.get("used") or {})
    used.update(closed.get("used") or {})
    # G10 に入ったあとも G9 の物差しは「ならべて測る」ので、g7.g9 の c・reached は入った日に空にしてから数え直している。
    # G9 のあいだの値は、閉じたときの写しから読む (なければ、いまの値)
    c = dict(before.get("c") or {}) or dict(closed.get("c") or {}) or dict(live.get("c") or {})
    reached = dict(before.get("reached") or {}) or dict(closed.get("reached") or {}) or dict(live.get("reached") or {})
    return {"used": used, "c": c, "reached": reached, "closed": closed}


def g10_data(st):
    """G10 の帳簿: G11 に入ったあとは g7.g10 の c・path を入った日に空にして数え直している (ならべて測る) ので、
    G10 のあいだの c・reached・道の見張りは、入った日の写し (g7.before.G10.g10) から読む (なければ、いまの値)"""
    live = _g7(st).get("g10") or {}
    before = ((_g7(st).get("before") or {}).get("G10") or {}).get("g10")
    if not before:
        return live
    g = dict(live)
    g["c"], g["reached"] = dict(before.get("c") or {}), dict(before.get("reached") or {})
    g["path"] = {**(live.get("path") or {}), **(before.get("path") or {})}
    return g


def _g11_law(st, key, end):
    """その年の終わりまでに決まっていた掟 (key のあるもの) のうち、いちばん新しいもの"""
    return next((l for l in reversed(st.get("laws", [])) if l.get("status") == "採用" and l.get(key) and (l.get("day") or 0) <= end), None)


def _g11_year(g, st, y):
    """y 年の G11 の数 (g11.season_end・g11.progress と同じ数え方を、その年の帳簿から)"""
    end = y * YEAR + YEAR - 1
    on = (lambda d: d is not None and d <= end)
    ys = str(y)
    row = (g.get("flows") or {}).get(ys) or {"all": 0, "coin": 0}
    mk = (g.get("markets") or {}).get(ys) or []
    deals = sum(1 for r in mk if r["deals"] > 0)  # g11.markets_with_deals
    run = 0
    while ((g.get("credit") or {}).get(str(y - run)) or {}).get("written", 0) >= 1:
        run += 1
    rch = g.get("reached") or {}
    mark = g.get("mark") if g.get("mark") and on(g["mark"].get("day")) else None
    md = _g11_law(st, "market_day", end)
    vf = g.get("market_day")  # 2026-11-06 直し ① (g11.G11_FIX_FROM から): 年の集まりで決めた市の日 (掟より新しければ、こちら。g11.market_day と同じ)
    if vf and vf["day"] <= end and (not md or vf["day"] >= (md.get("changed") or md.get("day") or 0)):
        md = {"market_day": vf["n"]}
    begun = g.get("start") is not None and g["start"] <= end
    s1 = 4 if on(rch.get("F3")) else 3 if on(rch.get("F1")) else 2 if mark else 1 if begun else 0
    s2 = 2 if on(rch.get("F2")) else 1 if md else 0
    s3 = 2 if on(rch.get("F4")) else 1 if on(rch.get("F3")) else 0
    return {"row": row, "mk": mk, "deals": deals, "run": run, "mark": mark, "md": md["market_day"] if md else None,
            "prog": {"c1": (s1, round(1000 * row["coin"] / row["all"]) if row["all"] else 0), "c2": (s2, deals), "c3": (s3, run)}}


def _bar(label, value, goal, unit, done_day, note="", y_end=None):
    hit = done_day is not None and (y_end is None or done_day <= y_end)
    return {"label": label, "value": value, "goal": goal, "unit": unit, "done": hit, "done_day": done_day if hit else None, "note": note}


def conditions(D, y, phase):
    """条件ごとの進み (棒) と F の目盛りと、去年からの動き (+1 近づいた / 0 同じ / -1 遠のいた)"""
    st, I, Ip = D["state"], ind(D["snap"]), ind(D["snap_prev"])
    end = y * YEAR + YEAR - 1
    out = {"phase": phase, "bars": [], "fs": [], "moves": {}, "extra": [], "path": None}
    if phase == "G9":
        g = g9_data(st)
        u, up = g["used"].get(str(y), I.get("g9_used_year", 0)), g["used"].get(str(y - 1), 0)
        tm, tmp = I.get("g9_trip_days_max", 0), Ip.get("g9_trip_days_max", 0)
        wr, wrp = I.get("g9_written", 0), Ip.get("g9_written", 0)
        out["bars"] = [
            _bar("条件 1 赤い金属 (青銅) の道具を使う", u, G9.C1_DAYS, "人日", g["c"].get("c1"),
                 f"この年に赤い金属の道具で刈った、のべの日数。目標は 1 年に {G9.C1_DAYS} 人日", end),
            _bar("条件 2 商人の家", tm, G9.MERCHANT_DAYS + 1, "日", g["c"].get("c2"),
                 f"1 年に交換に出かけた日がいちばん多い家の日数。目標は {G9.MERCHANT_DAYS} 日をこえる家が 1 つ", end),
            _bar("条件 3 遠くとの約束を書く", wr, 1, "回", g["c"].get("c3"), "遠くの町の運ぶ人との約束を粘土の板に書いた回数", end)]
        out["moves"] = {"c1": (u > up) - (u < up), "c2": (tm > tmp) - (tm < tmp), "c3": (wr > wrp) - (wr < wrp)}
        out["fs"] = [(k, v, g["reached"].get(k) if (g["reached"].get(k) or end + 1) <= end else None) for k, v in G9.FS.items()]
        out["extra"] = [f"赤い金属の道具: {I.get('g9_tools', '?')} 本 / 遠くの町の運ぶ人が来た回数 (はじめから): {I.get('g9_far_visits', '?')} 回 / "
                        f"約束: {I.get('g9_promises', 0)} 回 (書いたのは {wr} 回)"]
        if (g["closed"] or {}).get("day") is not None and g["closed"]["day"] <= end and g["closed"]["day"] >= y * YEAR:
            out["extra"].append(f"G9 は {yd(g['closed']['day'])} に、本人の決めで閉じた (条件 2・3 は届かないまま)")
    elif phase == "G10":
        g = g10_data(st)
        row = (g.get("reap") or {}).get(str(y)) or {"all": I.get("g10_reap_all", 0), "iron": I.get("g10_reap_iron", 0), "bronze": I.get("g10_reap_bronze", 0)}
        rowp = (g.get("reap") or {}).get(str(y - 1)) or {"all": 0, "iron": 0}
        goal1 = max(G10.C1_MIN, -(-row["all"] * G10.C1_SHARE // 1))
        share = (row["iron"] / row["all"]) if row["all"] else 0
        orr, orp = I.get("g10_outside_readers", 0), Ip.get("g10_outside_readers", 0)
        md, mem = I.get("g10_region_maxD", 0), I.get("g10_region_members", 0)
        mdp, memp = Ip.get("g10_region_maxD", 0), Ip.get("g10_region_members", 0)
        reg = g.get("region") or {}
        n = reg.get("settlements") if reg.get("day") == end else None
        if n is None:
            last = (D["seasons"].get(y) or [{}])[-1]
            k = (last.get("g7") or {}).get("settlements")  # 記録の数は、よその集落だけ。g10 は村もふくめて数える (g7._setts)
            n = (k + 1) if k is not None else (reg.get("settlements") or 0)
        made_y = sum(1 for m in g.get("made") or [] if m["day"] // YEAR == y)
        cs = g.get("c") or {}
        out["bars"] = [
            _bar("条件 1 黒い金属の道具を使う", row["iron"], int(goal1), "人日", cs.get("c1"),
                 f"刈った人日 {row['all']} のうち、村で作った黒い金属の鎌で刈ったのは {row['iron']} ({round(share * 100)}%)。"
                 f"目標は半分以上で、少なくとも {G10.C1_MIN} 人日", end),
            _bar("条件 2 字を読み書きできる人", orr, G10.C2_READERS, "人", cs.get("c2"),
                 f"記録をつける家の外で、字を読み書きできる大人の数 (読み書きできる大人はぜんぶで {I.get('g10_readers', 0)} 人)", end),
            _bar("条件 3 広いまとまり (段)", md, G10.C3_D, "段", cs.get("c3"),
                 f"地域でいちばん深いまとまりの決める段。目標は {G10.C3_D} 段以上", end),
            _bar("条件 3 広いまとまり (集落の数)", mem, max(1, int(-(-n * G10.C3_SHARE // 1))) if n else 1, "集落", cs.get("c3"),
                 f"そのまとまりに入る集落の数。目標は地域の集落 {n} (村もふくむ) の半分以上。段と集落の数の両方がそろうと届く", end)]
        out["moves"] = {"c1": (row["iron"] > rowp["iron"]) - (row["iron"] < rowp["iron"]), "c2": (orr > orp) - (orr < orp),
                        "c3": ((md, mem) > (mdp, memp)) - ((md, mem) < (mdp, memp))}
        rch = g.get("reached") or {}
        out["fs"] = [(k, v, rch.get(k) if (rch.get(k) or end + 1) <= end else None) for k, v in G10.FS.items()]
        out["extra"] = [f"村で作った黒い金属の鎌: この年 {made_y} 本 (はじめから {I.get('g10_iron_made', len(g.get('made') or []))} 本・いま使えるのは {I.get('g10_iron_tools', 0)} 本)"
                        + (f" / 字で書いて量を比べた回数 (はじめから): {I.get('g10_letters')} 回" if I.get("g10_letters") else "")]
        p = (g.get("path") or {}).get(str(y))
        cons = [c for c in (_g7(st).get("consulted") or []) if str(c.get("why", "")).startswith("path_") and c.get("year") == y]
        out["path"] = {"row": p, "consult": cons, "start": g.get("start")}
    elif phase == "G11":
        g = _g7(st).get("g11") or {}
        Y, P = _g11_year(g, st, y), _g11_year(g, st, y - 1)
        row, cs = Y["row"], g.get("c") or {}
        goal1 = max(G11.C1_MIN, int(-(-row["all"] * G11.C1_SHARE // 1)))
        cr = (g.get("credit") or {}).get(str(y)) or {"coin": 0, "written": 0}
        out["bars"] = [
            _bar("条件 1 印のかたまりで払う", row["coin"], goal1, "回", cs.get("c1"),
                 f"この年の、よその集落との出し入れ {row['all']} 回のうち、印のかたまりで払ったか受けたのは {row['coin']} 回。"
                 f"目標は半分以上で、少なくとも {G11.C1_MIN} 回", end),
            _bar("条件 2 市の日", Y["deals"], G11.C2_MARKETS, "回", cs.get("c2"),
                 (f"掟の市の日 (季節ごとの {Y['md']} 日目) に、よその集落の人が来て替えた市の数" if Y["md"] else "市の日はまだ掟で決まっていない")
                 + f" (去年 {P['deals']} 回)。目標は 1 年 {G11.C2_MARKETS} 回以上を {G11.C2_YEARS} 年つづける", end),
            _bar("条件 3 印のかたまりで貸し、字で書く", Y["run"], G11.C3_YEARS, "年", cs.get("c3"),
                 f"よその村への貸し・返しを印のかたまりでして、量を字で書いた年が、つづいた数 (この年: 印でした貸し・返し {cr.get('coin', 0)} 回、"
                 f"字で書いたのは {cr.get('written', 0)} 回)。目標は {G11.C3_YEARS} 年つづける", end)]
        out["moves"] = {k: (Y["prog"][k] > P["prog"][k]) - (Y["prog"][k] < P["prog"][k]) for k in ("c1", "c2", "c3")}
        rch = g.get("reached") or {}
        out["fs"] = [(k, v, rch.get(k) if (rch.get(k) or end + 1) <= end else None) for k, v in G11.FS.items()]
        out["g11"] = g11_lines(g, st, y, Y)
        p = (g.get("path") or {}).get(str(y))
        cons = [c for c in (_g7(st).get("consulted") or []) if str(c.get("why", "")).startswith("g11_path_") and c.get("year") == y]
        out["path"] = {"row": p, "consult": cons, "start": g.get("start"), "g": "G11"}
    elif phase == "G12":
        g = _g7(st).get("g12") or {}
        ys, ysp = str(y), str(y - 1)
        cs = g.get("c") or {}
        paid = (g.get("paid") or {}).get(ys) or {}
        n_paid = sum(1 for v in paid.values() if v == "出した")
        c1y = [x for x in g.get("c1_years") or [] if x <= y]
        rel, relp = (g.get("relief") or {}).get(ys) or {}, (g.get("relief") or {}).get(ysp) or {}
        cen = (g.get("census") or {}).get(ys) or {}
        run = 0
        while ((g.get("census") or {}).get(str(y - run)) or {}).get("done"):
            run += 1
        led = next((r for r in g.get("ledger") or [] if r.get("year") == y), {})
        out["bars"] = [
            _bar("条件 1 倉の約束の輪 (約束どおり出した村)", n_paid, G12.C1_MIN, "村", cs.get("c1"),
                 f"この年の終わりに、倉の約束どおり村に出した集落の数 (約束 {led.get('pacts', '?')})。目標は {G12.C1_MIN} つ以上の年が {G12.C1_TIMES} 回 "
                 f"(届いた年: {'・'.join(map(str, c1y)) or 'まだ'})", end),
            _bar("条件 2 倉から地域を養う (集落)", len(rel), G12.C2_SETTLEMENTS, "集落", cs.get("c2"),
                 f"この年に村の倉から出した先の集落の数 (去年 {len(relp)})。目標は 1 年に {G12.C2_SETTLEMENTS} 集落以上で、合わせて {G12.C2_AMOUNT} つかみ以上", end),
            _bar("条件 2 倉から地域を養う (量)", sum(rel.values()), G12.C2_AMOUNT, "つかみ", cs.get("c2"),
                 f"この年に村の倉から出した量 (草の種のつかみにしたねうち。去年 {sum(relp.values())})", end),
            _bar("条件 3 人と倉の帳", run, G12.C3_YEARS, "年", cs.get("c3"),
                 f"家の人の数・村の倉・倉の約束を字で書いた帳がそろった年が、つづいた数 (この年 {len(cen.get('houses', []))} 家を書いた"
                 + ("・そろった" if cen.get("done") else "") + f")。目標は {G12.C3_YEARS} 年つづける", end)]
        pv = sum(1 for v in ((g.get("paid") or {}).get(ysp) or {}).values() if v == "出した")
        out["moves"] = {"c1": (n_paid > pv) - (n_paid < pv), "c2": (sum(rel.values()) > sum(relp.values())) - (sum(rel.values()) < sum(relp.values())),
                        "c3": (bool(cen.get("done")) - bool(((g.get("census") or {}).get(ysp) or {}).get("done")))}
        rch = g.get("reached") or {}
        out["fs"] = [(k, v, rch.get(k) if (rch.get(k) or end + 1) <= end else None) for k, v in G12.FS.items()]
        out["g12"] = g12_lines(g, st, y, led)
        p = (g.get("path") or {}).get(str(y))
        cons = [c for c in (_g7(st).get("consulted") or []) if str(c.get("why", "")).startswith("g12_path_") and c.get("year") == y]
        out["path"] = {"row": p, "consult": cons, "start": g.get("start"), "g": "G12"}
    elif phase == "G13":
        g = _g7(st).get("g13") or {}
        ys, ysp = str(y), str(y - 1)
        cs = g.get("c") or {}
        my, myp = (g.get("mill") or {}).get("year", {}).get(ys) or {}, (g.get("mill") or {}).get("year", {}).get(ysp) or {}
        share = (my.get("milled", 0) / my["need"]) if my.get("need") else 0
        wa, wap = (g.get("water") or {}).get(ys) or {}, (g.get("water") or {}).get(ysp) or {}
        wf = round(100 * wa.get("water", 0) / wa["sown"]) if wa.get("sown") else 0
        wfp = round(100 * wap.get("water", 0) / wap["sown"]) if wap.get("sown") else 0
        run = 0
        while (y - run) in (g.get("c2_years") or []):
            run += 1
        c3 = (g.get("c3_rows") or {}).get(ys) or {}
        c3p = (g.get("c3_rows") or {}).get(ysp) or {}
        c3y = [x for x in g.get("c3_years") or [] if x <= y]
        led = next((r for r in g.get("ledger") or [] if r.get("year") == y), {})
        out["bars"] = [
            _bar("条件 1 水の力の粉ひき (回った日)", my.get("days", 0), G13.C1_DAYS, "日", cs.get("c1"),
                 f"この年に村の水の輪が回った日 (水の輪 {led.get('mills', len((g.get('mill') or {}).get('mills') or []))}・"
                 f"回っている {led.get('mills_running', sum(1 for x in (g.get('mill') or {}).get('mills') or [] if not x.get('stopped')))})。"
                 f"目標は 1 年に {G13.C1_DAYS} 日以上回り、村の粉ひきの半分以上を引き受ける", end),
            _bar("条件 1 水の力の粉ひき (粉の割合)", round(100 * share), round(100 * G13.C1_SHARE), "%", cs.get("c1"),
                 f"この年に村の人が食べた粉のうち、水の輪がひいた割合 (去年 {round(100 * myp['milled'] / myp['need']) if myp.get('need') else 0}%)", end),
            _bar("条件 2 水の来る畑", wf, round(100 * G13.C2_SHARE), "%", cs.get("c2"),
                 f"この年の秋にまいた草の種 {wa.get('sown', 0)} つかみのうち、水の来る畑にまいた割合 (去年 {wfp}%。半分以上の年が、いま {run} 年つづいている)。"
                 f"目標は半分以上の年が {G13.C2_YEARS} 年つづく", end),
            _bar("条件 3 務め (出した集落)", c3.get("paid", 0), max(1, -(-c3.get("settlements", 0) * 1 // 2)) if c3 else 1, "集落", cs.get("c3"),
                 f"この年の終わりに、村に約束の分か働き手を出した集落 (地域の集落 {c3.get('settlements', _setts_now(st))})。目標は半分以上の年が {G13.C3_TIMES} 回 "
                 f"(届いた年: {'・'.join(map(str, c3y)) or 'まだ'})", end)]
        out["moves"] = {"c1": (my.get("days", 0) > myp.get("days", 0)) - (my.get("days", 0) < myp.get("days", 0)), "c2": (wf > wfp) - (wf < wfp),
                        "c3": (c3.get("paid", 0) > c3p.get("paid", 0)) - (c3.get("paid", 0) < c3p.get("paid", 0))}
        rch = g.get("reached") or {}
        out["fs"] = [(k, v, rch.get(k) if (rch.get(k) or end + 1) <= end else None) for k, v in G13.FS.items()]
        out["g13"] = g13_lines(g, st, y, led)
        p = (g.get("path") or {}).get(str(y))
        cons = [c for c in (_g7(st).get("consulted") or []) if str(c.get("why", "")).startswith("g13_path_") and c.get("year") == y]
        out["path"] = {"row": p, "consult": cons, "start": g.get("start"), "g": "G13"}
    elif phase == "G14":
        g = _g7(st).get("g14") or {}
        ys, ysp = str(y), str(y - 1)
        cs = g.get("c") or {}
        tw, twp = (g.get("town") or {}).get(ys) or {}, (g.get("town") or {}).get(ysp) or {}
        nt, ntp = (g.get("notes") or {}).get("year", {}).get(ys) or {}, (g.get("notes") or {}).get("year", {}).get(ysp) or {}
        gy, gyp = (g.get("guild_year") or {}).get(ys) or {}, (g.get("guild_year") or {}).get(ysp) or {}
        gd = max((r["days"] for r in (gy.get("rows") or {}).values()), default=0)
        gdp = max((r["days"] for r in (gyp.get("rows") or {}).values()), default=0)
        paid, paidp = len(set(nt.get("paid") or [])), len(set(ntp.get("paid") or []))
        led = next((r for r in g.get("ledger") or [] if r.get("year") == y), {})
        sh, shp = round(100 * tw.get("share", 0), 1), round(100 * twp.get("share", 0), 1)
        out["bars"] = [
            _bar("条件 1 町の家 (地域の人のうち)", sh, round(100 * G14.C1_SHARE), "%", cs.get("c1"),
                 f"この年の終わりに、家の大人の働いた日の半分以上が食べ物でない仕事だった家 (町の家 {tw.get('houses', 0)}) に住む人 {tw.get('people', 0)} 人 / "
                 f"地域の人 {tw.get('region', '-')} 人 (去年 {shp}%)。目標は 1 割以上の年が {G14.C1_YEARS} 年つづく (届いた年: "
                 f"{'・'.join(map(str, [x for x in g.get('c1_years') or [] if x <= y])) or 'まだ'})", end),
            _bar("条件 2 書きつけ (払った集落)", paid, G14.C2_PLACES, "集落", cs.get("c2"),
                 f"この年の終わりに、書きつけのとおり村に草の種を払った集落 (去年 {paidp})。目標は {G14.C2_PLACES} 集落以上の年が {G14.C2_TIMES} 回 (届いた年: "
                 f"{'・'.join(map(str, [x for x in g.get('c2_years') or [] if x <= y])) or 'まだ'})", end),
            _bar("条件 3 仲間 (仲間の人日)", gd, G14.C3_DAYS, "人日", cs.get("c3"),
                 f"この年に、いちばん大きな仲間の人がその仕事をした人日 (去年 {gdp})。目標は {G14.C3_PEOPLE} 人・{G14.C3_HOUSES} 家以上で {G14.C3_DAYS} 人日以上の仲間が "
                 f"{G14.C3_YEARS} 年つづく", end)]
        out["moves"] = {"c1": (sh > shp) - (sh < shp), "c2": (paid > paidp) - (paid < paidp), "c3": (gd > gdp) - (gd < gdp)}
        rch = g.get("reached") or {}
        out["fs"] = [(k, v, rch.get(k) if (rch.get(k) or end + 1) <= end else None) for k, v in G14.FS.items()]
        out["g14"] = g14_lines(g, st, y, led)
        p = (g.get("path") or {}).get(str(y))
        cons = [c for c in (_g7(st).get("consulted") or []) if str(c.get("why", "")).startswith("g14_path_") and c.get("year") == y]
        out["path"] = {"row": p, "consult": cons, "start": g.get("start"), "g": "G14"}
    elif phase == "G15":
        g = _g7(st).get("g15") or {}
        es = g.get("e") or {}
        led = next((r for r in g.get("ledger") or [] if r.get("year") == y), {})
        ledp = next((r for r in g.get("ledger") or [] if r.get("year") == y - 1), {})
        big = max((r.get("big", 0) for r in (led.get("ws") or {}).values()), default=0)
        bigp = max((r.get("big", 0) for r in (ledp.get("ws") or {}).values()), default=0)
        sh = round(100 * (led.get("energy") or {}).get("coal_share", 0), 1)
        shp = round(100 * (ledp.get("energy") or {}).get("coal_share", 0), 1)
        avg = {int(k): v for k, v in ((g.get("out") or {}) and _g15_avg(g)).items()}
        kc, kcp = (led.get("energy") or {}).get("per_day", 0), (ledp.get("energy") or {}).get("per_day", 0)
        fd = round(100 * led.get("region_food_share", 1.0), 1)
        out["bars"] = [
            _bar("e3 水の作業場 (8 人の日)", big, G15.E3_DAYS, "日", es.get("e3"),
                 f"この年に、1 つの作業場で 3 家以上の大人 8 人以上が同じ日に働いた日 (去年 {bigp})。目標は 1 年に {G15.E3_DAYS} 日の年が {G15.E3_YEARS} 年つづく "
                 f"(届いた年: {'・'.join(map(str, [x for x in g.get('e3_years') or [] if x <= y])) or 'まだ'})", end),
            _bar("e1 燃える石 (火と力のうち)", sh, round(100 * G15.E1_SHARE), "%", es.get("e1"),
                 (f"この年の火と力 (kcal) のうち、燃える石の熱 (去年 {shp}%。石のかまどの家 {len(led.get('stoves') or [])})。目標は半分以上の年が {G15.E1_YEARS} 年つづく"
                  if (g.get("coal") or {}).get("placed") else "燃える石を置かない世界なので、この道はない"), end),
            _bar("e4 作ったもの (3 年の平均が上がった回)", len([x for x in g.get("e4_rises") or [] if x <= y]), G15.E4_RISES, "回", es.get("e4"),
                 f"1 人あたりの作ったもの {led.get('output_pc', '-')} つかみ (3 年の平均 {avg.get(y, '-')}・去年の平均 {avg.get(y - 1, '-')})。目標は 3 年の平均が {G15.E4_RISES} 回つづけて上がる", end),
            _bar("e2 食べ物の仕事 (地域の働いた日のうち)", fd, round(100 * G15.E2_SHARE), "%", es.get("e2"),
                 f"まわりの集落の大人はみな食べ物の仕事と数える (村だけなら {round(100 * led.get('village_food_share', 1.0), 1)}%)。目標は半分未満 (いまの世界では届かない見込み)", end),
            _bar("e5 火と力 (1 人 1 日)", kc, G15.E5_KCAL, "kcal", es.get("e5"),
                 f"火と力の帳簿の合わせ ÷ 人 ÷ 日 (去年 {kcp})。表 (まき 1 人 1 日 {G15.WOOD_KG} kg など) しだい。目標は 3 万 kcal (届かない見込み)", end)]
        out["moves"] = {"e3": (big > bigp) - (big < bigp), "e1": (sh > shp) - (sh < shp), "e5": (kc > kcp) - (kc < kcp)}
        rch = g.get("reached") or {}
        out["fs"] = [(k, v, rch.get(k) if (rch.get(k) or end + 1) <= end else None) for k, v in G15.FS.items()]
        out["g15"] = g15_lines(g, st, y, led)
        out["newcomer"] = newcomer_lines(g, st, y)
        out["push"] = push_lines(g, st, y)
        out["after"] = after_lines(g, st, y)
        import s3 as S3
        out["s3"] = S3.lines(st) if S3.on(st) else []
        if "s4" in _g7(st):  # 2026-11-20: Society 4.0 (印 g7.s4 のあとだけ)
            import s4 as S4
            out["s4"] = [x.replace(S4.S4_NAME, getattr(S4, "S4_LABEL", S4.S4_NAME)) for x in S4.lines(st)]  # 2026-11-20 (s4-c): 人が読む呼び名は Society 3.0 フェーズ 2
        if "i4" in _g7(st):  # 2026-11-21: Society 4.0 フェーズ 1 (読み書きと知らせ板。印 g7.i4 のあとだけ)
            out["i4"] = i4_part(st, y)
        if "p4" in _g7(st):  # 2026-11-21: Society 3.0 フェーズ 4 (頼み書きと町。印 g7.p4 のあとだけ)
            out["p4"] = p4_part(st, y)
        if "t5" in _g7(st):  # 2026-11-22: Society 3.0 フェーズ 5 (川下の町と鉄の道具。印 g7.t5 のあとだけ)
            out["t5"] = t5_part(st, y)
        if "d1" in _g7(st):  # 2026-11-22: 人口の決まりの直し 1 (案 A。印 g7.d1 のあとだけ)
            out["d1"] = d1_part(D, y)
        p = (g.get("path") or {}).get(str(y))
        cons = [c for c in (_g7(st).get("consulted") or []) if str(c.get("why", "")).startswith("g15_") and c.get("year", (c.get("day", 0) + 1) // YEAR - 1) == y]
        out["path"] = {"row": p, "consult": cons, "start": g.get("start"), "g": "G15"}
    else:
        out["extra"] = [f"この年のフェーズ {phase} の条件の棒は、まだ作っていない。条件: {(st.get('era_info') or {}).get('next', '-')}"]
    return out


def i4_part(st, y):
    """Society 4.0 フェーズ 1 (読み書きと知らせ板) の節の中身: 年ごとの i1〜i4 の行・この年の知らせ・教えた日と子・読めるようになった人"""
    import i4 as I4
    g = I4._g(st)
    rows = [g["rows"][k] for k in sorted(g["rows"], key=int) if int(k) <= y]
    import g10 as G10
    new = sorted(n for n, d in G10._g(st)["readers"].items() if d is not None and d // YEAR == y)
    return {"head": [x.replace(I4.I4_NAME, I4.I4_LABEL) for x in I4.lines(st)[:1]], "rows": rows, "notes": I4.notes_of(st, y), "new": new, "taught": (g["taught"].get(str(y)) or {}),
            "used": (g["used"].get(str(y)) or {}), "learning": len(g["kids"])}


def office_part(st, y):
    """2026-11-28 記録と案の係 (写しの村で g7.office があるときだけ。本物の村の年報には出ない): この年に出た案・採否・その後。
    確か = state から数えた事実 (案・票・採否・書きつけの数)。説 = 読み方 (案が効いたかもしれない、など。数のくらべだけでは言えない)。
    わかっていない = 数からは分からないこと (案がなくても同じだったか)"""
    import office as OF
    o = _g7(st).get(OF.KEY)
    if not o:
        return None
    rows = OF.year_rows(o, y)
    s = OF.summary(o)
    book = o["book"].get(str(y))
    terms = [c for c in o.get("clerks", []) if c["from"] <= y * YEAR + YEAR - 1 and (c.get("to") is None or c["to"] >= y * YEAR - 1)]
    return {"rows": rows, "sum": s, "book": OF.book_line(book) if book else None, "note": o["notes"].get(str(y)),
            "troubles": o["troubles"].get(str(y)) or [], "clerks": terms,
            "missed": [m for m in o.get("missed", []) if (m["day"] + 1) // YEAR == y]}


def office_html(q, w):
    """記録と案の係の節 (q = office_part)"""
    w('<section class="card"><h2>係の案・採否・その後</h2>')
    w('<p class="note">記録と案の係は、村の読み書きできる大人が受け持つ役です。掟と毎年の出来事を書きつけ、困りごとを拾い、書きつけをもとに案を年の集まりに出します。'
      '決めるのは集まり (今までの掟と同じ、大人の半分をこえる賛成) で、係は命じたり取り立てたりしません。</p>')
    who = "・".join(f"{c['name']} ({c.get('house') or '家なし'})" for c in q["clerks"]) or "いない"
    s = q["sum"]
    w(f'<p><b>確か</b> (記録から数えたこと)</p><ul class="note"><li>この年の係: {e(who)}</li>'
      f'<li>これまでに集まりに出た係の案 {s["props"]} つ・決まった {s["adopted"]} つ'
      + (f" (採用の割合 {round(s['rate'] * 100)}%)" if s["rate"] is not None else "") + f'・根拠 (書きつけの番号) がなくて出さなかった案 {s["no_ground"]} つ</li>'
      + (f'<li>この年の書きつけ: {e(q["book"][2:])}</li>' if q["book"] else "")
      + (f'<li>係の一言: 「{e(q["note"])}」</li>' if q["note"] else "")
      + (f'<li>係が拾った困りごと: {e(" / ".join(q["troubles"]))}</li>' if q["troubles"] else "")
      + "".join(f'<li>係の答えを集まりの前に読めなかった ({e(yd(m["day"]))}。{e(m["why"])})</li>' for m in q["missed"]) + "</ul>")
    if q["rows"]:
        w('<table><tr><td>案</td><td>採否 (答えた代表の賛成・反対)</td><td>その後 (書きつけの数。前の年→この年)</td></tr>')
        for r in q["rows"]:
            w(f"<tr><td>[{e(r['law'] or '-')}] {e(r['text'])}<br><span class='note'>{e(r['topic'])}。わけ: {e(r['why'] or '-')}。もと: {e('・'.join(r['because']) or 'なし')}</span></td>"
              f"<td>{e(r['status'])}" + (f" ({r.get('yes', 0)}・{r.get('no', 0)})" if r["status"] in ("採用", "取り下げ") else "") + "</td>"
              f"<td>{e((r.get('after') or '-').replace('その後: ', ''))}</td></tr>")
        w("</table>")
    else:
        w('<p class="note">この年の集まりに出た係の案はない。</p>')
    w('<p><b>説</b> (読み方。たしかめていない)</p><ul class="note"><li>決まった案のあとで数が良くなっていれば、案が役に立ったのかもしれない。'
      'ただし、同じ年の天気・病・人の数でも数は動く。係のいない写しの村 (くらべる村) と並べて読む。</li></ul>')
    w('<p><b>わかっていない</b></p><ul class="note"><li>案がなくても同じことが起きたか (1 つの村の 1 年からは分からない)。</li>'
      '<li>村の人が案の文を読んで、ふだんの仕事を変えたか (答えの文を読まないと分からない)。</li></ul></section>')


def p4_part(st, y):
    """Society 3.0 フェーズ 4 (頼み書きと町) の節の中身: 年ごとの p1〜p4 の行・この年の頼み書き・約束の帳・よその家のために働いた家・まき集めと家の倉の石"""
    import p4 as P4
    g = P4._g(st)
    rows = [g["rows"][k] for k in sorted(g["rows"], key=int) if int(k) <= y]
    yr = (g.get("yr") or {}).get(str(y)) or {}
    pd = yr.get("pd") or {}
    out = {"head": P4.lines(st)[:1], "rows": rows, "orders": P4.orders_of(st, y), "book": P4.book_of(st, y),
           "town": sorted(pd.items(), key=lambda kv: (-kv[1], kv[0])), "yr": yr}
    if "fix1" in g:  # 2026-11-21: 頼み書きの直し 1 (印 g7.p4.fix1 のあとだけ。P4_design.md 9.)
        out["fix1"] = g["fix1"]
    return out


def t5_part(st, y):
    """Society 3.0 フェーズ 5 (川下の町と鉄の道具) の節の中身: 年ごとの t1〜t4 の行・この年の町の頼み・帳・町の鎌 (鉄の鎌)"""
    import t5 as T5
    g = T5._g(st)
    rows = [g["rows"][k] for k in sorted(g["rows"], key=int) if int(k) <= y]
    out = {"head": T5.lines(st)[:1], "rows": rows, "orders": T5.orders_of(st, y), "book": T5.book_of(st, y),
           "tools": {h: len(v) for h, v in sorted(g["tools"].items()) if v}, "yr": (g.get("yr") or {}).get(str(y)) or {}}
    if "fix1" in g:  # 2026-11-22: 町の払いの直し 1 (子の病の手当て。印 g7.t5.fix1 のあとだけ。T5_design.md 7.)
        cg = g["care"]
        out["fix1"] = g["fix1"]
        out["care"] = {"meds": dict(sorted(cg["meds"].items())), "sheets": sorted(cg["sheets"]), "yr": (cg.get("yr") or {}).get(str(y)) or {}}
    return out


def d1_base(ctx, start, n=10):
    """人口の決まりの直し 1 の前の n 年 (241年までの 10 年) の、ボズラップの目印の幅 (統計の計算 stats_calc と同じ読みもの)"""
    out = {"seed_w": [], "field_share": [], "nonfood_share": [], "canal_pd": [], "town_takers": []}
    for yy in range(start - n, start):
        aut = [r for r in ctx.srows(yy) if r.get("season") == "秋"]
        if aut:
            a = aut[-1].get("by_age_class") or {}
            w = (a.get("大人") or 0) + 0.5 * (a.get("手伝える子") or 0)
            if w and (aut[-1].get("fields") or {}).get("seed") is not None:
                out["seed_w"].append(round(aut[-1]["fields"]["seed"] / w))
        J = ctx.hh["jobs"].get(yy) or {}
        work = sum(v for k, v in J.items() if k not in SC.REST)
        if work:
            out["field_share"].append(round((J.get("畑仕事", 0) + J.get("種まき", 0)) / work, 4))
            out["canal_pd"].append(J.get("水の道を掘る", 0))
        nf = SC.nonfood_of(SC._phase_row(ctx, yy))
        if nf is not None:
            out["nonfood_share"].append(nf)
        t5r = ctx.g7rows("t5").get(str(yy))
        if t5r:
            out["town_takers"].append(t5r.get("taker_n"))
    return {k: ([min(v), max(v), len(v)] if v else None) for k, v in out.items()} | {"years": [start - n, start - 1]}


def d1_part(D, y):
    """人口の決まりの直し 1 (案 A) の節の中身: 年ごとの d1〜d6 の行・直す前の 10 年のボズラップの目印の幅"""
    import d1 as M
    st = D["state"]
    g = M._g(st)
    rows = [g["rows"][k] for k in sorted(g["rows"], key=int) if int(k) <= y]
    return {"head": M.lines(st)[:2 if "fix1" in g else 1], "rows": rows,  # head: 2026-11-23 相談の直し 1 (印 g7.d1.fix1) の行も
            "base": d1_base(_sc_ctx(D), g["start_year"]), "scen": g["scen"], "start": g["start_year"],
            "bands": {"d1": M.D1_E0, "d2": M.D2_E15, "d3": M.SCEN[g["scen"]]["d3"], "d4": M.SCEN[g["scen"]]["d4"], "d5": M.D5_STORE},
            "consult": [c for c in (_g7(st).get("consulted") or []) if str(c.get("why", "")).startswith("d1_") and c.get("year") == y]}


def g11_lines(g, st, y, Y):
    """G11 のこの年のようす (やさしい日本語の箇条)"""
    lo, end = y * YEAR, y * YEAR + YEAR - 1
    out = []
    m = Y["mark"]
    out.append(f"村の印: 「{m['text']}」 ({yd(m['day'])}に、集まりで決めた)" if m else "村の印: まだ決まっていない (決まるまでの印のかたまりは、払いに使えない)")
    pay, red = g.get("pay") or {}, g.get("redeem") or {}
    pc = pay.get("choice", "物") if (pay.get("day") or 0) <= end else "物"
    rc = red.get("choice", "引きかえる") if (red.get("day") or 0) <= end else "引きかえる"
    out.append(f"払い方: 村の物で払うときは「{pc}」で払う" + (" (まだ印のかたまりで払うとは決めていない)" if pc == "物" else "")
               + f"。よその村が持って来た印のかたまりは「{rc}」と決めている")
    led = next((r for r in g.get("ledger") or [] if r.get("year") == y), None)
    made_y = sum(r["n"] for r in g.get("made") or [] if lo <= r["day"] <= end)
    made_all = sum(r["n"] for r in g.get("made") or [] if r["day"] <= end)
    if led:
        have = f"年の終わりに村に {led['village']} 個" + (f" (印のないもの {led['unmarked']} 個)" if led.get("unmarked") else "") + \
               f"・よその村に {sum((led.get('others') or {}).values())} 個。作れる人 {led.get('smiths', 0)} 人"
    else:
        c = g.get("coins") or {}
        have = f"いま村に {c.get('village', 0)} 個・よその村に {sum((c.get('others') or {}).values())} 個"
    out.append(f"印のかたまりを作った数: この年 {made_y} 個 (はじめから {made_all} 個)。{have}")
    mk = Y["mk"]
    if Y["md"]:
        came = sum(1 for r in mk if r["came"])
        out.append(f"市: 季節ごとの {Y['md']} 日目が市の日。この年の市 {len(mk)} 回 (よその人が来た {came} 回・替えた {Y['deals']} 回)"
                   + ("" if g.get("market") else "。市の方針 (何を出し、何を受けるか) はまだない"))
    else:
        out.append("市: 市の日はまだ掟で決まっていないので、この年は市が立たなかった")
    fl = [f for f in g.get("flow_log") or [] if lo <= f["day"] <= end]
    row = Y["row"]
    t = f"よその集落との出し入れ: この年 {row['all']} 回 (印のかたまりで {row['coin']} 回・物で {row['all'] - row['coin']} 回)"
    if fl:
        kinds = {}
        for f in fl:
            k = kinds.setdefault(f["kind"], [0, 0])
            k[0] += 1
            k[1] += f["coin"]
        t += "。" + "・".join(f"{k} {a} 回" + (f" (印 {n} 個)" if n else "") for k, (a, n) in kinds.items())
    out.append(t)
    cr = (g.get("credit") or {}).get(str(y)) or {}
    out.append(f"印のかたまりの貸し・返し: この年 {cr.get('coin', 0)} 回 (字で書いたのは {cr.get('written', 0)} 回)" if cr.get("coin") else
               "印のかたまりの貸し・返し: この年はなかった")
    ref = [d for d in g.get("refused") or [] if lo <= d <= end]
    fa = [f for f in g.get("fails") or [] if f.get("year") == y]  # g11.fails_year
    if ref or fa:
        t = (f"引きかえを断った・できなかった: {len(ref)} 回。" if ref else "") + (f"選んだのにできなかったこと {len(fa)} 回: " + " / ".join(clean(f["why"], 60) for f in fa[:3]) if fa else "")
        out.append(t)
    else:
        out.append("断ったこと・選んだのにできなかったこと: なかった")
    return out


def g12_lines(g, st, y, led):
    """G12 のこの年のようす (やさしい日本語の箇条)"""
    lo, end = y * YEAR, y * YEAR + YEAR - 1
    out = []
    pacts = g.get("pacts") or {}
    made = [p for p in pacts.values() if lo <= p["day"] <= end]
    ended = [p for p in pacts.values() if p.get("end") is not None and lo <= p["end"] <= end]
    alive = [p for p in pacts.values() if p["day"] <= end and (p.get("end") is None or p["end"] > end)]
    out.append(f"倉の約束: 年の終わりに {len(alive)} 村 (この年に結んだ {len(made)}・切れた {len(ended)})"
               + ("。切れたわけ: " + " / ".join(clean(p.get("why") or "", 60) for p in ended[:3]) if ended else ""))
    paid = (g.get("paid") or {}).get(str(y)) or {}
    if paid:
        kinds = {}
        for v in paid.values():
            kinds[v] = kinds.get(v, 0) + 1
        out.append("年の終わりの約束の出し入れ: " + "・".join(f"{k} {n} 村" for k, n in kinds.items()))
    rl = [r for r in g.get("relief_log") or [] if lo <= r["day"] <= end]
    if rl:
        gr = sum(r["goods"].get("草の種", 0) for r in rl)
        out.append(f"倉から出した: {len(rl)} 回・{len({r['other'] for r in rl})} 集落・草の種 {gr} つかみ"
                   + (f"・ヤギ {sum(r['goods'].get('ヤギ', 0) for r in rl)} 頭" if any(r['goods'].get('ヤギ') for r in rl) else "")
                   + (f"・黒い金属の鎌 {sum(r['goods'].get(G12.IRON, 0) for r in rl)} 本" if any(r['goods'].get(G12.IRON) for r in rl) else ""))
    else:
        out.append("倉から出した: この年はなかった")
    hd = (g.get("hands") or {}).get(str(y)) or {}
    if hd:
        out.append(f"刈り手: のべ {hd.get('days', 0)} 人日が来て、草の種 {hd.get('grain', 0)} つかみを刈った (村の蓄えから {hd.get('ate', 0)} つかみを食べた)")
    cen = (g.get("census") or {}).get(str(y)) or {}
    out.append(f"帳: {len(cen.get('houses', []))} 家を書いた (のべ {cen.get('days', 0)} 日。書いた人 {'・'.join(sorted(cen.get('by') or {})) or 'いない'})"
               + ("。この年の帳はそろった" if cen.get("done") else "") if cen else "帳: この年はだれも帳をつけなかった")
    if led:
        out.append(f"ならべて測るもの: 都の大きさ (村の人 ÷ 地域の人) {round(100 * led.get('city', 0))}% / 虫やネズミに食べられた 約 {led.get('pests', 0)} つかみ / "
                   f"刈らずに落ちた 約 {led.get('fallen', 0)} つかみ / ヤギ {led.get('goats', '?')} 頭 / 読める大人 {led.get('readers', '?')} 人")
    fa = [f for f in g.get("fails") or [] if f.get("year") == y]
    out.append(f"受けなかった・減らした・切れた・休んだ: {len(fa)} 回" + (": " + " / ".join(clean(f["why"], 60) for f in fa[:3]) if fa else ""))
    return out


def g13_lines(g, st, y, led):
    """G13 のこの年のようす (やさしい日本語の箇条)"""
    out = []
    gr = (g.get("grind") or {}).get(str(y)) or {}
    if led:
        out.append(f"粉ひき: 手でひいたのは のべ 約 {led.get('grind_days', 0)} 人日 (6 時間働く大人で)・水の輪がひいた分は 約 {led.get('water_days', 0)} 人日分"
                   f" (人でない力の割合 {round(100 * led.get('water_share', 0))}%)")
    elif gr:
        out.append(f"粉ひき: 手でひいたのは のべ 約 {round(gr.get('hours', 0) / 6)} 人日")
    m = g.get("mill") or {}
    built = [x for x in m.get("mills") or [] if x["day"] // YEAR == y]
    out.append(f"水の輪: 建った輪 {len(m.get('mills') or [])} (この年に建った {len(built)})" + (f"・試す進み {led.get('try')}" if led and not led.get("try_done") else "")
               + (f"・この年に直した {led.get('mill_repair', 0)} 人日" if led else ""))
    c = g.get("canal") or {}
    out.append(f"水の道: この年に掘った {c.get('dug', {}).get(str(y), 0)} 人日・水の来る畑は 秋にまく草の種 {led.get('canal_cap', c.get('cap', 0))} つかみ分"
               + (f"・泥でうまってへった {sum(x['lost'] for x in c.get('lost') or [] if x['year'] == y)} つかみ分" if any(x["year"] == y for x in c.get("lost") or []) else ""))
    pr = (g.get("protected") or {}).get(str(y))
    if pr:
        out.append(f"村の悪い年に、水の来る畑が守った刈り入れ: 約 {pr} つかみ")
    wk = (g.get("workers") or {}).get(str(y)) or {}
    if wk:
        out.append(f"約束の働き手: 刈った {wk.get('reap', 0)} 人日・水の道を掘った {wk.get('dig', 0)} 人日 ({'・'.join(sorted(wk.get('from') or {}))})")
    fa = [f for f in g.get("fails") or [] if f.get("year") == y]
    out.append(f"休んだ・へった・止まった: {len(fa)} 回" + (": " + " / ".join(clean(f["why"], 60) for f in fa[:3]) if fa else ""))
    return out


def _setts_now(st):
    """いまの地域の集落 (人のいる集落) の数 (年の途中で、年の終わりの行がまだないとき。G14_design.md 9. の 1)"""
    return sum(1 for o in ((st.get("era2") or {}).get("g6") or {}).get("others", []) if not o.get("gone") and o.get("people", 0) > 0)


def _g15_avg(g):
    """1 人あたりの作ったものの 3 年の平均 (g15.output_avg と同じ数え方。state を読むだけ)"""
    o = {int(k): v for k, v in (g.get("out") or {}).items()}
    y0 = g.get("start", 0) // YEAR + 1
    return {str(y): round(sum(o[y - i] for i in range(G15.E4_WIN)) / G15.E4_WIN, 2) for y in sorted(o)
            if all((y - i) in o and y - i >= y0 for i in range(G15.E4_WIN))}


def g15_lines(g, st, y, led):
    """G15 のこの年のようす (やさしい日本語の箇条)"""
    out = []
    ws = g.get("ws") or {}
    if ws:
        out.append("水の作業場: " + "・".join(f"{k} {v['tool']} ({'使える' if v.get('done') is not None else '作っている途中 ' + str(round(v.get('work', 0))) + ' 人日'})"
                                             for k, v in sorted(ws.items())))
    for k, r in sorted((led.get("ws") or {}).items()):
        out.append(f"作業場 {k}: 働いた {r.get('days', 0)} 人日・8 人の日 {r.get('big', 0)} 日 (答えた家の人がいない日 {r.get('big_noans', 0)})・板 {r.get('planks', 0)} 束・"
                   f"槌の日 {r.get('iron', 0)} (腕のある人のいない日 {r.get('no_smith', 0)})・家 {len(r.get('houses') or {})}")
    if not ws:
        out.append("水の作業場: まだない")
    if (g.get("coal") or {}).get("placed"):
        out.append(f"燃える石 (作る側が置いた土地): 掘った {round(led.get('coal_dug', 0))} kg・燃やした {round(led.get('coal_burned', 0))} kg・"
                   f"石のかまどの家 {len(led.get('stoves') or [])} / {led.get('homes', '-')}")
    en = led.get("energy") or {}
    if en:
        out.append(f"火と力の帳簿 (kcal・1 日あたりでなく 1 年): 食べ物 {en.get('food', 0):,}・まき {en.get('wood', 0):,}・燃える石 {en.get('coal', 0):,}・窯 {en.get('kiln', 0):,}・"
                   f"炭 {en.get('char', 0):,}・水の輪 {en.get('mill', 0):,} (1 人 1 日 {en.get('per_day', 0):,} kcal。燃える石の割合はまき 1・1.5・2 kg の表で "
                   + "・".join(f"{round(100 * v, 1)}%" for v in (led.get("e1_alt") or {}).values()) + ")")
    if led:
        out.append(f"板: ひいた {led.get('planks_made', 0)} 束・使った {led.get('planks_used', 0)} 束 / 黒い金属の鎌を作った {led.get('iron_made', 0)} 本 / "
                   f"読める大人 {len(led.get('readers') or [])} ({'・'.join(led.get('readers') or []) or 'いない'})・腕のある人 {len(led.get('smiths') or [])} / "
                   f"水の輪 {led.get('mills', 0)} (回っている {led.get('mills_running', 0)}・粉をひく {led.get('grind_mills', 0)})・この年に直した {led.get('mill_repair', 0)} 人日")
    fa = [f for f in g.get("fails") or [] if f.get("year") == y]
    out.append(f"休んだ・できなかった: {len(fa)} 回" + (": " + " / ".join(clean(f["why"], 60) for f in fa[:3]) if fa else ""))
    return out


def newcomer_lines(g, st, y):
    """作る側が入れた人 (本人の希望 2026-11-15) のこの年: 答えの仕事と欄 workshop・その人の家が答えて動いた G の仕事・手本にして写って動いた家 (写しの記録 g7.gpath から)"""
    nc = g.get("newcomer")
    if not nc:
        return []
    r = (nc.get("years") or {}).get(str(y))
    head = f"作る側が入れた人 {nc['name']} ({nc['household']}。{nc['why']}。答えるモデル {nc['model']})"
    if not r:
        return [head + ": この年の記録はまだない"]
    out = [head + ("" if r.get("alive", True) else " (亡くなった)")]
    for d, a in sorted((r.get("answers") or {}).items(), key=lambda kv: int(kv[0])):
        out.append(f"{d} 日目の答え: 仕事 " + ("・".join(f"{k} {v}" for k, v in (a.get("jobs") or {}).items()) or "なし")
                   + f" / workshop {'・'.join(f'{x[0]} {x[1]}' for x in a.get('workshop') or []) or 'なし'}")
    out.append("その人の家が答えて動いた G の仕事: " + ("・".join(f"{k} {v} 人日" for k, v in (r.get("own") or {}).items()) or "なし"))
    cp = r.get("copied") or {}
    out.append(f"手本にした家 {len(r.get('followers') or [])} (" + ("・".join(r.get("followers") or []) or "なし") + ")・写って動いた G の仕事: "
               + ("・".join(f"{h} {'・'.join(f'{k} {v}' for k, v in acts.items())}" for h, acts in sorted(cp.items())) or "なし"))
    return out


def push_lines(g, st, y):
    """作る側の反実仮想の後押し (2026-11-16 本人の言葉。docs/society_phase/G15_push.md) のこの年: 印・季節ごとの手・写しの記録の後押しの人日。村の人の選んだことではない"""
    pu = g.get("push")
    if not pu or y < (pu["day"] + 1) // YEAR:
        return []
    out = G15.push_lines(st, y)
    if (pu.get("ended") or {}).get("day") is not None and y > pu["ended"]["day"] // YEAR:  # 2026-11-17: 後押しを止めた年のあと (印と止めた行だけ)
        return out
    gp = ((_g7(st).get("gpath") or {}).get(str(y))) or {}
    days = {act: sum((r.get("push") or {}).values()) for act, r in sorted(gp.items()) if r.get("push")}
    if days:
        out.append("後押しで動いた人日 (この年): " + "・".join(f"{k} {v}" for k, v in days.items()))
    led = next((r for r in g.get("ledger") or [] if r.get("year") == y), {})
    bp = sum((w.get("big_push", 0)) for w in (led.get("ws") or {}).values())
    if led:
        out.append(f"作業場の 8 人の日のうち、後押しの人がいた日 {bp}・答えた家の人のいない日 {sum(w.get('big_noans', 0) for w in (led.get('ws') or {}).values())}。"
                   f"使った板 {led.get('planks_used', 0)} 束 (作ったものに 1 束 {G15.OUT_VALUE['板']} つかみで数える)・燃やした燃える石 {round(led.get('coal_burned', 0))} kg")
    return out


def after_lines(g, st, y):
    """後押しなしの確かめ (2026-11-17 本人の言葉「後押しなしで確かめる」。docs/society_phase/G15_push.md 7.) のこの年:
    作業場ごとの 8 人・3 家の日 (答えた家・写って動いた家の人がいたか)・燃える石・かまど・作ったもの・蓄え・ききん・読める大人・G15 の道を選んだ人。
    e1 のよう・e3 のようが、後押しなしで続いたかを書く"""
    a = g.get("after")
    if not a or y < a["from_year"] - 1 or y > a["to_year"]:
        return []
    out = G15.after_lines(st, y)
    if y >= a["from_year"] and str(y) not in a["rows"]:
        out.append(f"{y}年の行は、年の終わりに足す (まだ年が終わっていない)")
    return out


def g14_lines(g, st, y, led):
    """G14 のこの年のようす (やさしい日本語の箇条)"""
    out = []
    tw = (g.get("town") or {}).get(str(y)) or {}
    if tw:
        out.append(f"町の家: {tw.get('houses', 0)} 家・{tw.get('people', 0)} 人 (答えた家 {len(tw.get('answered') or [])}・写って動いた家 {len(tw.get('copied') or [])})。"
                   f"村の大人の働いた日のうち、食べ物でない仕事 {round(100 * tw.get('nonfood', 0) / tw['worked']) if tw.get('worked') else 0}%")
    mk = (g.get("market") or {}).get("year", {}).get(str(y)) or {}
    out.append(f"市へ運ぶ: {mk.get('trips', 0)} 回・のべ {mk.get('days', 0)} 人日・受けた草の種 {mk.get('grain', 0)} つかみ"
               + (f" (土器 {mk.get('土器', 0)} 個・鎌 {mk.get('鎌', 0)} 本)" if mk.get("trips") else ""))
    nt = (g.get("notes") or {}).get("year", {}).get(str(y)) or {}
    out.append(f"書きつけ: 書いた {nt.get('written', 0)}・受けた {nt.get('accepted', 0)}・受けなかった {nt.get('refused', 0)}・払った {len(set(nt.get('paid') or []))} 集落"
               f"・おくれた {len(nt.get('late') or [])}・破れた {len(nt.get('broken') or [])}")
    gl = [x for x in (g.get("guilds") or {}).get("list") or [] if x.get("status") != "終わった"]
    out.append("仲間: " + ("・".join(f"{x['job']} {len(x['people'])} 人 ({x['status']})" for x in gl) if gl else "まだない"))
    if led:
        out.append(f"続けること: 水の輪 {led.get('mills', 0)} (回っている {led.get('mills_running', 0)})・この年に直した {led.get('mill_repair', 0)} 人日・"
                   f"水の道を掘った {led.get('canal_dug', 0)} 人日" + (f"・へった {led.get('canal_lost')} つかみ分" if led.get("canal_lost") else "")
                   + f"・読める大人 {led.get('readers', 0)}")
    fa = [f for f in g.get("fails") or [] if f.get("year") == y]
    out.append(f"できなかった・受けなかった・おくれた: {len(fa)} 回" + (": " + " / ".join(clean(f["why"], 60) for f in fa[:3]) if fa else ""))
    return out


def path_line(C, y):
    p = C.get("path")
    if not p:
        return None
    r = p["row"]
    if not r:
        return f"道の見張り: この年 ({y}年) は、まだ村の集まりがなかった (数える年は {(p['start'] + 1) // YEAR}年から)"
    if p.get("g") == "G15":
        t = (f"道の見張り: この年の村の集まり {r['meetings']} 回で、答える人のうち、その道を自分で選べた人は、のべで e3 (水の作業場) {r.get('e3', 0)} 人、"
             f"e1 (燃える石) {r.get('e1', 0)} 人。実際に選んだ人は {r.get('chose', 0)} 人 (workshop を書いた {r.get('ws_written', 0)} 人・例と同じ {r.get('same_ex', 0)} 人。"
             f"読める大人 {r.get('readers', 0)} 人)。{G15.PATH_YEARS} 年つづけて 0 人なら、止めて相談する")
        return t + ("。この年の終わりに、止めて相談することになった" if p["consult"] else "")
    if p.get("g") == "G14":
        t = (f"道の見張り: この年の村の集まり {r['meetings']} 回で、答える人のうち、その道を自分で選べた人は、のべで条件 1 (町の家・市へ運ぶ) {r['c1']} 人、"
             f"条件 2 (書きつけ) {r['c2']} 人、条件 3 (仲間) {r['c3']} 人。実際に選んだ人は {r.get('chose', 0)} 人"
             f" (読める大人 {r.get('readers', 0)} 人)。{G14.PATH_YEARS} 年つづけて 0 人なら、止めて相談する")
        return t + ("。この年の終わりに、止めて相談することになった" if p["consult"] else "")
    if p.get("g") == "G13":
        t = (f"道の見張り: この年の村の集まり {r['meetings']} 回で、答える人のうち、その道を自分で選べた人は、のべで条件 1 (水の輪を試す・建てる) {r['c1']} 人、"
             f"条件 2 (水の道を掘る) {r['c2']} 人、条件 3 (約束の分・働き手) {r['c3']} 人。実際に選んだ人は {r.get('chose', 0)} 人"
             f" (札を知っている大人 {r.get('knowers', 0)} 人)。{G13.PATH_YEARS} 年つづけて 0 人なら、止めて相談する")
        return t + ("。この年の終わりに、止めて相談することになった" if p["consult"] else "")
    if p.get("g") == "G12":
        t = (f"道の見張り: この年の村の集まり {r['meetings']} 回で、答える人のうち、その道を自分で選べた人は、のべで条件 1 (倉の約束) {r['c1']} 人、"
             f"条件 2 (倉から助ける) {r['c2']} 人" + ("" if r.get("need2", True) else " (苦しい村がなかった)") + f"、条件 3 (帳をつける) {r['c3']} 人。"
             f"実際に選んだ人は {r.get('chose', 0)} 人。{G12.PATH_YEARS} 年つづけて 0 人なら、止めて相談する")
        return t + ("。この年の終わりに、止めて相談することになった" if p["consult"] else "")
    if p.get("g") == "G11":
        t = (f"道の見張り: この年の村の集まり {r['meetings']} 回で、答える人のうち、その道を自分で選べた人は、のべで条件 1 (印を決める・作る・印で払う) {r['c1']} 人、"
             f"条件 2 (市の日を決める) {r['c2']} 人、条件 3 (字の読める村で印で貸す) {r['c3']} 人。実際に選んだ人は {r.get('chose', 0)} 人。"
             f"{G11.PATH_YEARS} 年つづけて 0 人なら、止めて相談する")
        return t + ("。この年の終わりに、止めて相談することになった" if p["consult"] else "")
    t = (f"道の見張り: この年の村の集まり {r['meetings']} 回のうち、条件 1 の道 (黒い金属を試す・作る) がお題に出たのは {r['c1']} 回、"
         f"条件 2 の道 (音の字を試す・習う) は {r['c2']} 回。{G10.PATH_YEARS} 年つづけて 0 回なら、止めて相談する")
    if p["consult"]:
        t += "。この年の終わりに、止めて相談することになった"
    return t


def laws_part(D, y):
    lo, hi = y * YEAR, y * YEAR + YEAR - 1
    ad = [l for l in D["laws"] if l.get("adopted_day") is not None and lo <= l["adopted_day"] <= hi]
    pr = [l for l in D["laws"] if lo <= (l.get("proposed_day") or -1) <= hi]
    ab = [l for l in D["laws"] if l.get("abolished_day") is not None and lo <= l["abolished_day"] <= hi]
    return ad, pr, ab


def year_name(st, y):
    return next((x["name"] for x in (st.get("era2") or {}).get("year_names") or [] if x.get("year") == y), None)


# ---------------------------------------------------------------- 出来事を選ぶ

_TAG = re.compile(r"\s*\[[A-Z]{1,2}\d+\]")
_VOTE = re.compile(r"\s*\([^()]*(?:/ 大人 \d+|賛成 \d+ / \d+)[^()]*\)")


def clean(t, n=80):
    t = re.sub(r"\[D\d+\] の分として", "前に借りた分として", t or "")
    t = _VOTE.sub("", _TAG.sub("", t)).strip()
    return t if len(t) <= n else t[:n - 1] + "…"


def pick_events(D, y, limit=15):
    """大事な出来事を選ぶ (点の高いものから limit まで。並びは日の順)。生まれた・亡くなったは「人と暮らし」に出すので、ここには入れない"""
    cand = []
    pests = sum((e.get("data") or {}).get("amount", 0) for e in D["events"] if e["type"] == "虫")
    disputes = [e for e in D["events"] if e["type"] == "もめごと"]
    goats_lost = 0
    for e in D["events"]:
        t, tx, dt = e["type"], e.get("text") or "", e.get("data") or {}
        s = 0
        if t == "フェーズ":
            s = 10
        elif t == "目盛り":
            s = 9
        elif t in ("年の名前", "試す", "分かれる"):
            s = 8
        elif t == "交換" or (t == "よその村" and dt.get("far")):
            s = 7
        elif t == "道具" and ("金属" in tx or dt.get("tool") or dt.get("iron")):
            s = 7
        elif t in ("加わる", "貸し借り", "覚え", "祭り", "まとめ役", "裁き"):
            s = 6
        elif t == "字を習う" and dt.get("reader"):
            s = 6
        elif t == "よその便り":
            s = 5
        elif t in ("訪れる", "去る") and "受け入れられず" in tx:
            s = 4
        elif t == "ヤギ" and "いなくなった" in tx:
            m = re.search(r"ヤギ (\d+) 頭", tx)
            goats_lost += int(m.group(1)) if m else 0
        elif t == "けが" and "ザガ" in tx:
            s = 2
        if s:
            cand.append((s, e["day"], e["id"], clean(tx)))
    ad, _, ab = laws_part(D, y)
    for l in ad:
        cand.append((7, l["adopted_day"], 0, "掟が決まった: " + clean(l["text"], 70)))
    for l in ab:
        cand.append((5, l["abolished_day"], 0, "掟をやめた: " + clean(l["text"], 70)))
    kn = [k for k in D["knowledge"] if k.get("label") == "創発" and k.get("op") == "追加"]
    if kn:  # 村の人が自分で書いた知恵は多いので、数と、はじめの 1 つだけ
        k = kn[0]
        cand.append((5, k["day"], 0, f"村の人が自分で見つけた知恵 (創発) が {len(kn)} つ。たとえば: {clean(k['text'], 50)} ({k.get('who') or '?'})"))
    if disputes:
        cand.append((4, disputes[0]["day"], disputes[0]["id"], f"もめごとが {len(disputes)} 件あった"))
    if goats_lost:
        cand.append((3, y * YEAR + YEAR - 1, 10 ** 9 - 1, f"飼っていたヤギが、草や世話が足りず、1 年にのべ {goats_lost} 頭いなくなった"))
    if pests:
        cand.append((1, y * YEAR + YEAR - 1, 10 ** 9, f"蓄えの草の種が、虫やネズミで約 {round(pests):,} つかみ傷んだ (1 年分)"))
    seen, uniq = set(), []
    for c in sorted(cand, key=lambda c: (-c[0], c[1], c[2])):
        key = c[3][:30]
        if key in seen:
            continue
        seen.add(key)
        uniq.append(c)
    top = sorted(uniq[:limit], key=lambda c: (c[1], c[2]))
    return [(yd(c[1]), c[3]) for c in top], len(uniq)


# ---------------------------------------------------------------- テクノロジー

def tech_embedded(data, upto_day):
    """季節ごとに作り直すテクノロジーツリーのページ (app/tech_tree.html) に埋めてある中身。
    村の data で、upto_day まで数えてあるときだけ使う (なければ None)。btt.build は state と出来事の archive を全部読むので
    大きな記憶がいる (2026-11-22 に 8 GB ほど使い、村の歩とぶつかった)。埋めてある中身を読めば、それがいらない"""
    if os.path.realpath(str(data)) != PROTECTED:
        return None
    p = Path(SOC) / "app" / "tech_tree.html"
    try:
        m = re.search(r'<script type="application/json" id="tt-data">(.*?)</script>', p.read_text(encoding="utf-8"), re.S)
        out = json.loads(m.group(1).replace("<\\/", "</")) if m else None
    except (OSError, json.JSONDecodeError):
        return None
    if not out or ((out.get("asof") or {}).get("day") or -1) < upto_day:
        return None
    return out


def tech_part(data, y):
    out = tech_embedded(data, y * YEAR + YEAR - 1)
    if out is None:  # 埋めてある中身がまだその年の終わりまで来ていない・ほかの data のとき (大きな記憶がいる)
        import build_tech_tree as btt
        out, _ = btt.build(str(data), quiet=True)
    lo, hi = y * YEAR, y * YEAR + YEAR - 1
    nodes = [(n["first"]["day"], n["name"], n.get("does") or "") for n in out["nodes"]
             if n.get("status") == "届いた" and lo <= ((n.get("first") or {}).get("day") or -1) <= hi]
    techs = [(x["first"]["day"], x["name"]) for x in out["techs"] if x.get("status") == "届いた" and lo <= ((x.get("first") or {}).get("day") or -1) <= hi]
    firsts = [(f["day"], f["cat"], f["name"], clean(f.get("text"), 70)) for f in out["firsts"]
              if lo <= f["day"] <= hi and f["cat"] != "よその便り (札)"]  # 札の番号 (どの史実の札か) は【シ】なので出さない
    emerged = [(e["day"], e["name"], e.get("kind"), e.get("what") or "") for e in out["emerged"] if lo <= e["day"] <= hi]
    c = out["counts"]
    return {"nodes": sorted(nodes), "techs": sorted(techs), "firsts": sorted(firsts), "emerged": sorted(emerged),
            "total": (c["届いた"], c["nodes"])}


# ---------------------------------------------------------------- 文を作る

def headline(PP, C, phase):
    """ひとことで言うと (1〜2 文): 条件ごとに近づいた / 同じ / 遠のいた と、村が大丈夫か"""
    w = {1: "近づいた", 0: "同じ", -1: "遠のいた"}
    parts = []
    for i, k in enumerate(("c1", "c2", "c3"), 1):
        if k in C["moves"]:
            bar = next((b for b in C["bars"] if b["label"].startswith(f"条件 {i}")), None)
            parts.append(f"条件 {i} は{'届いている' if bar and bar['done'] else w[C['moves'][k]]}")
    s1 = (f"今年、{phase} の目標には、" + "・".join(parts) + "。") if parts else ""
    a, b = PP["start"]["population"] if PP["start"] else None, PP["end"]["population"] if PP["end"] else None
    starve = any(d["cause"] == "飢え" for d in PP["deaths"])
    low = PP["end"] and (PP["end"].get("store_days") or 0) < 60
    if a is not None and b is not None:
        trend = "ふえた" if b > a else "へった" if b < a else "変わらない"
        s2 = f"人は {a} 人から {b} 人に{trend if trend == '変わらない' else trend}。" + \
             ("飢えた人がいた。" if starve else "飢えはなかった。") + ("蓄えが少ないので注意。" if low else "村は大丈夫。" if not starve else "")
    else:
        s2 = ""
    return s1 + s2


def highlights(y, PP, C, ad, emer_k, T, far, phase_change, yname):
    hs = []
    if PP["start"] and PP["end"]:
        hs.append(f"人は {PP['start']['population']} 人 → {PP['end']['population']} 人 (生まれた子 {len(PP['births'])} 人・亡くなった人 {len(PP['deaths'])} 人)")
    for b in C["bars"]:
        if b["done_day"] is not None and b["done_day"] >= y * YEAR:
            hs.append(f"{b['label']} に届いた ({yd(b['done_day'])})")
    for k, v, d in C["fs"]:
        if d is not None and d >= y * YEAR:
            hs.append(f"目盛り {k}「{v}」に届いた")
    if phase_change:
        hs.append(phase_change)
    if T and (T["nodes"] or T["techs"]):
        hs.append("新しく届いた技術: " + "・".join([n[1] for n in T["techs"]] + [n[1] for n in T["nodes"]][:4]))
    if ad:
        hs.append(f"新しい掟が {len(ad)} つ決まった")
    if far:
        hs.append(far)
    if emer_k:
        hs.append(f"村の人が自分で見つけた知恵 (創発) が {emer_k} つ")
    if yname:
        hs.append(f"村の人は、この年を「{yname}」と呼んだ")
    return hs[:5]


def next_lines(C, y, phase_next, nxt_era=None):
    out = []
    if phase_next:
        out.append(phase_next)
    if nxt_era == "G10":  # 年の終わりに G10 に入った: 新しい条件の、はじめの一歩を見る
        out += ["黒い金属の鎌を、村で作れるようになるか (作り方を試せるようになった)",
                "音の字 (音 1 つに字 1 つ) ができて、字を読み書きできる人が出るか"]
        return out[:3]
    if nxt_era:
        return out[:3]
    if C["phase"] == "G10":
        b = {i: x for i, x in enumerate(C["bars"], 1)}
        rch = dict((k, d) for k, _, d in C["fs"])
        if not b[1]["done"]:
            out.append("黒い金属の鎌が村で作れるか (作り方を試す人が出るか)" if not rch.get("F1") else
                       f"黒い金属の鎌で刈る日が、刈る日の半分をこえるか (今年 {b[1]['value']} / 目標 {b[1]['goal']} 人日)")
        if not b[2]["done"]:
            out.append("音の字 (音 1 つに字 1 つ) ができるか" if not rch.get("F2") else
                       f"記録の家の外で、字を読める大人が {G10.C2_READERS} 人になるか (いま {b[2]['value']} 人)")
        if not b[3]["done"]:
            out.append(f"まわりの集落とのまとまりが深くなるか (いま {b[3]['value']} 段・{b[4]['value']} 集落。目標は {G10.C3_D} 段で半分以上)")
        p = (C.get("path") or {}).get("row")
        zero = [k[1:] for k in ("c1", "c2") if p and p[k] == 0 and not b[int(k[1:])]["done"]]
        if zero:  # 止めて相談になるかもしれないので、いちばん上に出す
            out.insert(1 if phase_next else 0,
                       f"道の見張り: 今年、条件 {'・'.join(zero)} の道がお題に出なかった。来年も 0 回なら、止めて相談になる")
    elif C["phase"] == "G15":
        b = {i: x for i, x in enumerate(C["bars"], 1)}
        rch = dict((k, d) for k, _, d in C["fs"])
        if not b[1]["done"]:
            out.append("答える人が水の輪を作業場にするか (答えの workshop)" if not rch.get("F1") else f"作業場の 8 人の日が 1 年に 30 日になるか (今年 {b[1]['value']} 日)")
        if not b[2]["done"] and "置かない" not in b[2]["note"]:
            out.append("家のかまどを石のかまどにして、燃える石を燃やすか" if not rch.get("F2") else f"燃える石が火と力の半分をこえる年が 2 年つづくか (今年 {b[2]['value']}%)")
        if not b[3]["done"]:
            out.append(f"1 人あたりの作ったものの 3 年の平均が上がりつづけるか (いま {b[3]['value']} 回)")
    elif C["phase"] == "G14":
        b = {i: x for i, x in enumerate(C["bars"], 1)}
        rch = dict((k, d) for k, _, d in C["fs"])
        if not b[1]["done"]:
            out.append("家の代表が、家の大人の仕事を土器・道具・市へ運ぶにするか" if not rch.get("F4") else f"町の家に住む人が地域の 1 割をこえる年が 2 年つづくか (今年 {b[1]['value']}%)")
        if not b[2]["done"]:
            out.append("読める人が書きつけを書くか (答えの note)" if not rch.get("F2") else f"書きつけのとおり払う村が 1 年に 3 つ以上になるか (今年 {b[2]['value']} 集落)")
        if not b[3]["done"]:
            out.append("ちがう家の答える人が、同じ仕事の仲間を書くか (答えの guild)" if not rch.get("F3") else f"仲間が 1 年 90 人日以上つづくか (今年 {b[3]['value']} 人日)")
    elif C["phase"] == "G13":
        b = {i: x for i, x in enumerate(C["bars"], 1)}
        rch = dict((k, d) for k, _, d in C["fs"])
        if not b[1]["done"]:
            out.append("札を知っている人が水の輪を試すか (仕事「試す」)" if not rch.get("F2") else
                       "水の輪を建てて、1 年に 90 日回すか" if not rch.get("F3") else f"水の輪が村の粉の半分以上をひく年が来るか (今年 {b[2]['value']}%)")
        if not b[3]["done"]:
            out.append("だれかが「水の道を掘る」を選ぶか" if not rch.get("F1") else f"秋のまきつけの半分以上に水が来る年が 2 年つづくか (今年 {b[3]['value']}%)")
        if not b[4]["done"]:
            out.append(f"地域の集落の半分以上が、約束の分か働き手を出す年が 2 回来るか (今年 {b[4]['value']} 集落)")
    elif C["phase"] == "G12":
        b = {i: x for i, x in enumerate(C["bars"], 1)}
        rch = dict((k, d) for k, _, d in C["fs"])
        if not b[1]["done"]:
            out.append("近くの村と倉の約束を結ぶか (答えの pact)" if not rch.get("F1") else
                       f"倉の約束どおり出す村が {G12.C1_MIN} つ以上の年が来るか (今年 {b[1]['value']} 村)")
        if not b[2]["done"]:
            out.append("いま苦しい村に、村の倉から助けを出すか (答えの help)" if not rch.get("F2") else
                       f"1 年に {G12.C2_SETTLEMENTS} 集落・{G12.C2_AMOUNT} つかみまで倉から出すか (今年 {b[2]['value']} 集落・{b[3]['value']} つかみ)")
        if not b[4]["done"]:
            out.append("字を読める人が「帳をつける」を選ぶか" if not rch.get("F3") else "家と倉と約束を書いた帳が 2 年つづくか")
    elif C["phase"] == "G11":
        b = {i: x for i, x in enumerate(C["bars"], 1)}
        rch = dict((k, d) for k, _, d in C["fs"])
        if not b[1]["done"]:
            out.append("村の印を打った印のかたまりができるか (作れる人が「印のかたまりを作る」を選ぶか)" if not rch.get("F1") else
                       "村が印のかたまりで払うと決めて (pay)、よその集落との出し入れの半分以上を印のかたまりでするか" if not rch.get("F3") else
                       f"よその集落との出し入れの半分以上を印のかたまりでするか (今年 {b[1]['value']} / 目標 {b[1]['goal']} 回)")
        if not b[2]["done"]:
            out.append("掟で市の日が決まり、よその集落の人が来て替える市が立つか" if not rch.get("F2") else
                       f"よその人が来て替える市が、1 年 {G11.C2_MARKETS} 回以上つづくか (今年 {b[2]['value']} 回)")
        if not b[3]["done"]:
            out.append("よその村への貸し・返しを印のかたまりでして、その量を字で書くか")
    elif C["phase"] == "G9":
        for i, x in enumerate(C["bars"], 1):
            if not x["done"]:
                out.append(f"{x['label']}: いま {x['value']} {x['unit']} (目標 {x['goal']} {x['unit']})")
    return out[:3]


# ---------------------------------------------------------------- 図 (SVG。1 つの図に 1 つの目盛り)

INK, INK2, MUTED, GRID, S1, S2, GOOD = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#2a78d6", "#eb6834", "#1a8f5a"


def _nice(v):
    for s in (5, 10, 20, 25, 50, 100, 200, 250, 500, 1000):
        if v / s <= 5:
            return s
    return 10 ** len(str(int(v)))


def svg_pop(hist):
    if not hist:
        return ""
    W, H, L, R, T, B = 360, 190, 34, 60, 12, 26
    top = max(max(h["adults"], h["children"]) for h in hist)
    step = _nice(top)
    ymax = step * (-(-top // step))
    n = len(hist)
    x = lambda i: L + (W - L - R) * (i / max(1, n - 1))
    yv = lambda v: T + (H - T - B) * (1 - v / ymax)
    s = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="人数のうつりかわり (大人と子)">']
    v = 0
    while v <= ymax:
        s.append(f'<line x1="{L}" x2="{W - R}" y1="{yv(v):.1f}" y2="{yv(v):.1f}" stroke="{GRID}" stroke-width="1"/>'
                 f'<text x="{L - 4}" y="{yv(v) + 4:.1f}" text-anchor="end" font-size="10" fill="{MUTED}">{v}</text>')
        v += step
    for i, h in enumerate(hist):
        if i % 2 == (n - 1) % 2:
            s.append(f'<text x="{x(i):.1f}" y="{H - 8}" text-anchor="middle" font-size="10" fill="{MUTED}">{h["year"]}年</text>')
    ly = {k: yv(hist[-1][k]) + 4 for k in ("adults", "children")}
    if abs(ly["adults"] - ly["children"]) < 13:  # 端の名前が重ならないように、上下に離す
        hi_k, lo_k = ("adults", "children") if hist[-1]["adults"] >= hist[-1]["children"] else ("children", "adults")
        mid = (ly["adults"] + ly["children"]) / 2
        ly[hi_k], ly[lo_k] = mid - 6.5, mid + 6.5
    for key, col, lab in (("adults", S1, "大人"), ("children", S2, "子ども")):
        pts = " ".join(f"{x(i):.1f},{yv(h[key]):.1f}" for i, h in enumerate(hist))
        s.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2" stroke-linejoin="round"/>')
        for i, h in enumerate(hist):
            s.append(f'<circle cx="{x(i):.1f}" cy="{yv(h[key]):.1f}" r="3" fill="{col}" stroke="#fff" stroke-width="1.5">'
                     f'<title>{h["year"]}年の終わり: {lab} {h[key]} 人</title></circle>')
        s.append(f'<text x="{x(n - 1) + 6:.1f}" y="{ly[key]:.1f}" font-size="11" fill="{INK2}">{lab} {hist[-1][key]}</text>')
    s.append("</svg>")
    return "".join(s)


def svg_store(rows):
    if not rows:
        return ""
    W, H, L, R, T, B = 360, 160, 34, 10, 18, 24
    vals = [r.get("store_days") or 0 for r in rows]
    step = _nice(max(vals) or 1)
    ymax = step * (-(-max(vals) // step)) or 1
    yv = lambda v: T + (H - T - B) * (1 - v / ymax)
    bw = (W - L - R) / 4
    s = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="季節の終わりの村の蓄え (いまの人数で何日分)">']
    v = 0
    while v <= ymax:
        s.append(f'<line x1="{L}" x2="{W - R}" y1="{yv(v):.1f}" y2="{yv(v):.1f}" stroke="{GRID}"/>'
                 f'<text x="{L - 4}" y="{yv(v) + 4:.1f}" text-anchor="end" font-size="10" fill="{MUTED}">{v}</text>')
        v += step
    for i, r in enumerate(rows):
        v = vals[i]
        x0 = L + bw * i + bw * 0.22
        w = bw * 0.56
        y0 = yv(v)
        hgt = max(0.0, yv(0) - y0)
        s.append(f'<path d="M{x0:.1f},{yv(0):.1f} V{y0 + 4:.1f} Q{x0:.1f},{y0:.1f} {x0 + 4:.1f},{y0:.1f} H{x0 + w - 4:.1f} '
                 f'Q{x0 + w:.1f},{y0:.1f} {x0 + w:.1f},{y0 + 4:.1f} V{yv(0):.1f} Z" fill="{S1}">'
                 f'<title>{r["label"]}の終わり: 蓄え {v} 日分</title></path>' if hgt > 4 else
                 f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{w:.1f}" height="{hgt:.1f}" fill="{S1}"/>')
        s.append(f'<text x="{x0 + w / 2:.1f}" y="{y0 - 4:.1f}" text-anchor="middle" font-size="10" fill="{INK2}">{v}</text>'
                 f'<text x="{x0 + w / 2:.1f}" y="{H - 8}" text-anchor="middle" font-size="11" fill="{MUTED}">{r.get("season", "")}</text>')
    s.append("</svg>")
    return "".join(s)


# ---------------------------------------------------------------- HTML

CSS = """
*{box-sizing:border-box}
body{margin:0;background:#f7f6f2;color:#1b1b1a;font-family:-apple-system,"Hiragino Sans","Hiragino Kaku Gothic ProN","Noto Sans JP","IPAGothic",sans-serif;
 font-size:16px;line-height:1.7;-webkit-text-size-adjust:100%}
main{max-width:520px;margin:0 auto;padding:14px 14px 40px}
h1{font-size:22px;line-height:1.35;margin:6px 0 4px}
h2{font-size:17px;margin:0 0 8px;padding-bottom:4px;border-bottom:2px solid #e1e0d9}
.sub{color:#52514e;font-size:14px}
.card{background:#fff;border:1px solid #e6e4dc;border-radius:12px;padding:12px 14px;margin:12px 0}
.decide{border:2px solid #eb6834;background:#fff8f3}
.decide h2{border-color:#f6c9b2}
.lead{font-size:16.5px}
ul{margin:4px 0;padding-left:1.2em}
li{margin:3px 0}
details summary{cursor:pointer;font-weight:600}
details ol{margin:6px 0 0;padding-left:1.4em}
.bar{margin:10px 0 12px}
.bar .t{display:flex;justify-content:space-between;gap:8px;font-size:14.5px;font-weight:600}
.bar .t span:last-child{white-space:nowrap;font-weight:500;color:#52514e}
.track{height:12px;background:#ecebe5;border-radius:6px;overflow:hidden;margin:4px 0 2px}
.fill{height:100%;background:#2a78d6;border-radius:6px}
.fill.ok{background:#1a8f5a}
.note{font-size:13px;color:#52514e}
.ok-tag{color:#1a8f5a;font-weight:700}
.fs{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0}
.fs span{font-size:13px;border:1px solid #d8d6cc;border-radius:999px;padding:2px 9px;background:#faf9f6}
.fs span.on{border-color:#1a8f5a;color:#14663f;background:#eef8f2;font-weight:600}
table{border-collapse:collapse;width:100%;font-size:14.5px}
td{padding:4px 2px;border-bottom:1px solid #efede6;vertical-align:top}
td:last-child{text-align:right;white-space:nowrap}
.ev li{font-size:14.5px}
.ev .d{color:#898781;font-size:12.5px;display:block;line-height:1.3}
svg{width:100%;height:auto;display:block;margin:4px 0}
.legend{font-size:13px;color:#52514e}
.legend i{display:inline-block;width:10px;height:10px;border-radius:2px;margin:0 4px 0 10px;vertical-align:-1px}
.foot{font-size:12px;color:#898781;margin-top:18px}
"""


def e(t):
    return html.escape(str(t), quote=False)


def fmt_tokens(n):
    if n >= 10 ** 4:
        return f"約 {n / 10 ** 4:,.0f} 万 ({n:,})"
    return f"{n:,}"


def p4_html(q, w):
    """年報の節「Society 3.0 フェーズ 4 (頼み書きと町)」の HTML (render から)"""
    ok = lambda b: "○" if b else "×"  # noqa: E731
    w('<p style="margin:10px 0 2px"><b>Society 3.0 フェーズ 4 (頼み書きと町): 字で書いた頼みと約束で、家と家が仕事を受けあうか</b></p>')
    w('<ul class="note">' + "".join(f"<li>{e(x)}</li>" for x in q["head"]) + "</ul>")
    f1 = q.get("fix1")
    if f1:  # 2026-11-21: 頼み書きの直し 1 (P4_design.md 9.)
        w(f'<p class="note">直し 1 ({f1["start_year"]}年から): 燃える石は 100 kg から・板は 5 束から頼める。お題の頼み書きの行に、家の去年のまき集めが燃える石で何 kg かと、その家に合った小さな書き方の例を出す。'
          f'「2 年 0」の相談は {f1["start_year"]}年から数え、次の相談は {f1["start_year"] + 1}年の終わり (本人の言葉 「{e(f1["words"])}」)。</p>')
    if q["rows"]:
        w('<table><tr><td>年</td><td>p1 果たした頼み (4 件・頼んだ家 2・受けた家 2)</td><td>p2 よその家の頼みで 30 人日の家 (2 家)</td><td>p3 食べ物でない仕事 (22% 以上)</td>'
          '<td>p4 暮らしを守る</td><td>書いた家・受けた家</td><td>まき集め</td></tr>')
        for r in q["rows"]:
            w(f"<tr><td>{r['year']}</td><td>{ok(r['p1_like'])} {r['done']} 件 (頼んだ家 {r['req_houses']}・受けた家 {r['taker_houses']})</td>"
              f"<td>{ok(r['p2_like'])} {r['town_n']} 家 (頼みの仕事 {r['pd']} 人日)</td><td>{ok(r['p3_ok'])} {round(r['p3_share'] * 100, 1)}%</td>"
              f"<td>{ok(r['p4_ok'])} ききん {r['famine']}・蓄え {r['store_min']} 日分・人 {r['pop']}・読める大人 {round(r['r_share'] * 100, 1)}%</td>"
              f"<td>{r['wrote']}・{r['took']}</td><td>{r['fire_pd']} 人日</td></tr>")
        w("</table>")
    yr = q["yr"]
    w(f'<p class="note">頼みで掘った燃える石 {round(yr.get("coal_dug", 0))} kg・作業場の板 {round(yr.get("planks_made", 0), 1)} 束 / 家から家へ動いた燃える石 {round(yr.get("coal_moved", 0))} kg・板 {round(yr.get("planks_moved", 0), 1)} 束 / '
      f'果たせなかった {yr.get("failed", 0)}・板から消えた {yr.get("gone", 0)} / 手間返し {yr.get("back_days", 0)} 人日 / 頼みのことを話で使った回 {yr.get("used", 0)}</p>')
    if q["orders"]:
        w('<p style="margin:6px 0 2px"><b>この年の頼み書き</b></p><ul class="note">'
          + "".join(f"<li>頼み{o['id']} {e(o['season'])} {e(o['house'])} ({e(o['by'])}): {e(o['want'])} {o['n']} ← {e(o['pay'])} {o['pn']} ({e(o['status'])})</li>" for o in q["orders"]) + "</ul>")
    else:
        w('<p class="note">この年の頼み書き: なし</p>')
    if q["book"]:
        w('<p style="margin:6px 0 2px"><b>約束の帳</b></p><ul class="note">'
          + "".join(f"<li>頼み{o['id']} {e(o['house'])} → {e(o.get('taker') or '-')}: 働いた {o.get('pd', 0)} 人日・渡した {round(o.get('made', 0))} / {o['n']} "
                    f"(家の倉から {round(o.get('stock', 0))})・{e(o['status'])}"
                    + (f"・手間返し {o['back']['done']}/{o['back']['need']} 人日" if o.get("back") else "") + "</li>" for o in q["book"]) + "</ul>")
    if q["town"]:
        w('<p class="note">よその家の頼みで働いた家 (人日の多い順): ' + e("・".join(f"{h} {d}" for h, d in q["town"][:10])) + "</p>")


def t5_html(q, w):
    """年報の節「Society 3.0 フェーズ 5 (川下の町と鉄の道具)」の HTML (render から)。村の人に見せる呼び名は「町の鎌」"""
    ok = lambda b: "○" if b else "×"  # noqa: E731
    w('<p style="margin:10px 0 2px"><b>Society 3.0 フェーズ 5 (川下の町と鉄の道具): 川下の町が燃える石と板を頼み、鉄の鎌 (村の言葉で「町の鎌」) で払う</b></p>')
    w('<ul class="note">' + "".join(f"<li>{e(x)}</li>" for x in q["head"]) + "</ul>")
    if q["rows"]:
        w('<table><tr><td>年</td><td>t1 果たした町の頼み (4 件・受けた家 2)</td><td>t2 町かよその家の頼みで 30 人日の家 (2 家)</td><td>t3 食べ物でない仕事 (22% 以上)</td>'
          '<td>t4 暮らしを守る</td><td>町の鎌 (払った・傷んだ・年の終わりに家に)</td><td>鎌で多く刈った草の種</td></tr>')
        for r in q["rows"]:
            w(f"<tr><td>{r['year']}</td><td>{ok(r['t1_like'])} {r['done']} 件 (受けた家 {r['taker_n']}。出した {r['posted']} 枚・果たせなかった {r['failed']}・消えた {r['gone']})</td>"
              f"<td>{ok(r['t2_like'])} {r['t2_n']} 家 (町の頼みの仕事 {r['town_pd']} 人日・運ぶ {r['carry']})</td><td>{ok(r['t3_ok'])} {round(r['t3_share'] * 100, 1)}%</td>"
              f"<td>{ok(r['t4_ok'])} ききん {r['famine']}・蓄え {r['store_min']} 日分・人 {r['pop']}・読める大人 {round(r['r_share'] * 100, 1)}%</td>"
              f"<td>{r['paid']}・{r['worn']}・{r['tools_now']} 本 ({r['tool_houses']} 家)</td><td>{r['reap_extra']} つかみ (刈る {r['days_saved']} 日分・使った日 {r['reap_uses']})</td></tr>")
        w("</table>")
    yr = q["yr"]
    w(f'<p class="note">町に渡した燃える石 {round(yr.get("coal", 0))} kg・板 {round(yr.get("planks", 0), 1)} 束 / 運んだ日 {yr.get("carry", 0)} / '
      f'町の鎌を持つ家: {e("・".join(f"{h} {n}" for h, n in list(q["tools"].items())[:12]) or "なし")}{" ほか" if len(q["tools"]) > 12 else ""}</p>')
    if q.get("fix1"):  # 2026-11-22: 町の払いの直し 1 (子の病の手当て)
        f, cq = q["fix1"], q["care"]
        w(f'<p style="margin:6px 0 2px"><b>直し 1: 町の払いを子の病の手当て (子の薬と手当ての書きつけ) に ({f["start_year"]}年から)</b></p>')
        hr = [r for r in q["rows"] if "h1_like" in r]
        if hr:
            w('<table><tr><td>年</td><td>h1 手当てが届いた子 (子 × 季節 40・家 2)</td><td>子の薬 (町が書いた・払った・使った・年の終わりに家に)</td><td>書きつけ (渡した・読める大人のいる家)</td>'
              '<td>亡くなった 0〜4 歳 (手当てのあった子)</td><td>生まれた子</td><td>0〜4 歳 千人・年あたりの死 (5 年でならして)</td><td>見込みで救えた子 (直しから)</td></tr>')
            for r in hr:
                w(f"<tr><td>{r['year']}</td><td>{ok(r['h1_like'])} {r['care_cs']} ({r['care_house_n']} 家。薬 {r['med_cs']}・書きつけ {r['sheet_cs']})</td>"
                  f"<td>{r['posted_meds']}・{r['paid_meds']}・{r['meds_used']}・{r['meds_now']} 包み ({r['med_houses']} 家)</td><td>{r['sheets_given']}・{r['sheet_houses']} 家</td>"
                  f"<td>{r['u5_dead']} 人 ({r['care_dead']})</td><td>{r['births']}</td><td>{r['u5_rate']} ({r.get('u5_rate_avg')})</td><td>{r['saved']} 人 ({r.get('saved_sum')})</td></tr>")
            w("</table>")
        w(f'<p class="note">子の薬を持つ家: {e("・".join(f"{h} {n}" for h, n in list(cq["meds"].items())[:12]) or "なし")}{" ほか" if len(cq["meds"]) > 12 else ""} / '
          f'手当ての書きつけのある家: {e("・".join(cq["sheets"][:12]) or "なし")}{" ほか" if len(cq["sheets"]) > 12 else ""}</p>')
    if q["orders"]:
        w('<p style="margin:6px 0 2px"><b>この年の町の頼み</b></p><ul class="note">'
          + "".join(f"<li>頼み{o['id']} {e(o['season'])}: {e(o['want'])} {o['n']} ← {e((o.get('was') or o)['pay'])} {(o.get('was') or o)['pn']} 本"
                    + (f" (直し 1 の日に {e(o['pay'])} {o['pn']} 包みに書きかえ)" if o.get("was") else f" 包み" if o["pay"] == "子の薬" else "") + f" ({e(o['status'])}"
                    + (f"。受けた家 {e(o.get('taker'))}・働いた {o.get('pd', 0)} 人日・家の倉から {round(o.get('stock', 0))}" if o.get("taker") else "") + ")</li>" for o in q["orders"]) + "</ul>")
    else:
        w('<p class="note">この年の町の頼み: なし</p>')


# ---------------------------------------------------------------- ダッシュボード (2026-11-22 本人の言葉「ダッシュボードの様に視覚的に分かりやすくしてください」)
# 年報のいちばん上に、数のタイル・小さなうつりかわりの図・いまのフェーズの物差しの棒を出す。下の節の文はそのまま。
# 数は state の年ごとの行 (g7.i4/p4/t5 の rows) と季節の記録から読むだけ。ない年は点を打たない (作らない)。

DASH_CSS = """
.dash{--surface:#fcfcfb;--ink:#0b0b0b;--ink2:#52514e;--muted:#898781;--grid:#e1e0d9;--axis:#c3c2b7;--s1:#2a78d6;--track:#ecebe5;
 --good:#0ca30c;--good-t:#006300;--bad:#d03b3b;--ring:rgba(11,11,11,.10)}
.dash h2{border:0;margin:0 0 6px;padding:0}
.dash .dsub{font-size:12.5px;color:var(--ink2);margin:0 0 8px;line-height:1.5}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:8px}
.kpi{background:var(--surface);border:1px solid var(--ring);border-radius:10px;padding:8px 10px;line-height:1.3}
.kpi .k{font-size:12.5px;color:var(--ink2)}
.kpi .v{font-size:25px;font-weight:600;color:var(--ink);margin:2px 0}
.kpi .v small{font-size:13px;font-weight:500;color:var(--ink2);margin-left:2px}
.kpi .d{font-size:12px;color:var(--muted)}
.kpi .d.up{color:var(--good-t)} .kpi .d.down{color:var(--bad)}
.kpi .x{font-size:11.5px;color:var(--muted);margin-top:3px}
.trends{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:8px;margin-top:10px}
.tr{background:var(--surface);border:1px solid var(--ring);border-radius:10px;padding:8px 10px 4px}
.tr b{font-size:13.5px;color:var(--ink)} .tr .x{font-size:11.5px;color:var(--muted);line-height:1.35}
.tr svg{margin:2px 0 0;max-width:380px}
.tr .empty{font-size:12.5px;color:var(--muted);padding:18px 0}
.dash .gl{stroke:var(--grid);stroke-width:1} .dash .ax{stroke:var(--axis);stroke-width:1}
.dash .ref{stroke:var(--muted);stroke-width:1}
.dash .ln{fill:none;stroke:var(--s1);stroke-width:2;stroke-linejoin:round;stroke-linecap:round}
.dash .dot{fill:var(--s1);stroke:var(--surface);stroke-width:2}
.dash .hit{fill:transparent;cursor:default} .dash .hit:hover{fill:var(--s1);fill-opacity:.15}
.dash .tm{fill:var(--muted);font-size:10px} .dash .tv{fill:var(--ink);font-size:11px;font-weight:600}
.ph{background:var(--surface);border:1px solid var(--ring);border-radius:10px;padding:8px 10px;margin-top:10px}
.ph>b{font-size:14px;color:var(--ink)}
.yd{margin:9px 0}
.yd .t{display:flex;justify-content:space-between;gap:8px;font-size:13.5px;color:var(--ink);line-height:1.35}
.yd .t span:last-child{white-space:nowrap}
.yd .ok{color:var(--good-t);font-weight:700} .yd .ng{color:var(--ink2);font-weight:700}
.yd .tk{height:10px;background:var(--track);border-radius:5px;margin:4px 0 2px;overflow:hidden}
.yd .fl{height:100%;border-radius:5px;background:var(--s1)} .yd .fl.ok{background:var(--good)}
.yd .x{font-size:12px;color:var(--ink2);line-height:1.4}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}
.chips span{font-size:12.5px;color:var(--ink);border:1px solid var(--ring);border-radius:8px;padding:3px 8px;background:var(--surface);line-height:1.35}
.chips span b{font-size:15px;margin-left:3px}
.dash .tag{display:inline-block;font-size:10.5px;line-height:1.4;border:1px solid var(--ring);border-radius:5px;padding:0 4px;color:var(--ink2);margin-left:4px;vertical-align:1px;font-weight:500}
.fdet{margin-top:10px;background:var(--surface);border:1px solid var(--ring);border-radius:10px;padding:8px 10px}
.fdet summary{font-size:14px;color:var(--ink)}
.flds{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:8px;margin-top:6px}
.fd{border-top:2px solid var(--grid);padding-top:4px}
.fd .fn{font-size:13.5px;font-weight:700;color:var(--ink)}
.fv{display:flex;justify-content:space-between;gap:8px;font-size:12.5px;color:var(--ink2);line-height:1.45}
.fv b{color:var(--ink);font-weight:600;text-align:right}
.fo{font-size:11.5px;color:var(--muted);border-radius:6px;padding:1px 6px;margin-top:3px;
 background:repeating-linear-gradient(135deg,var(--track) 0 6px,transparent 6px 12px)}
@media (prefers-color-scheme:dark){
 .dash{--surface:#1a1a19;--ink:#f0efec;--ink2:#c3c2b7;--grid:#2c2c2a;--axis:#383835;--s1:#3987e5;--track:#2c2c2a;--good-t:#0ca30c;--bad:#e66767;
  --ring:rgba(255,255,255,.10)}
 body{background:#0d0d0d;color:#f0efec}
 .card{background:#1a1a19;border-color:#2c2c2a}
 h2{border-color:#2c2c2a} .sub,.note,.legend,.bar .t span:last-child{color:#c3c2b7}
 .track{background:#2c2c2a} td{border-color:#2c2c2a}
 .decide{background:#2a1d16;border-color:#d95926} .decide h2{border-color:#5a3423}
 .fs span{background:#1a1a19;border-color:#383835} .fs span.on{background:#12301f;color:#7fd99a;border-color:#0ca30c}
 .ok-tag{color:#0ca30c}
 svg line[stroke="#e1e0d9"]{stroke:#2c2c2a} svg text[fill="#52514e"]{fill:#c3c2b7} svg circle[stroke="#fff"]{stroke:#1a1a19}
 a{color:#86b6ef}
}
"""


def _rowsof(st, key):
    return ((_g7(st).get(key) or {}).get("rows")) or {}


def _sc_ctx(D):
    """統計の計算 (tools/stats_calc.py) の読むもの。年報が読んだ state・季節の行・人をそのまま渡す (読み直さない)"""
    if "_sc" not in D:
        D["_sc"] = SC.Ctx(D["data"], state=D["state"], seasons=D["seasons"], people=D["people"])
    return D["_sc"]


def dash_series(D, y, n=12):
    """y-n+1〜y 年の 1 年 1 行 (統計のページと同じ計算 stats_calc.headline)。ない数は None (図では点を打たない)"""
    ctx = _sc_ctx(D)
    out = []
    for yy in range(y - n + 1, y + 1):
        if yy < SC.S2_FIRST:
            out.append({"year": yy})
            continue
        h = SC.headline(ctx, yy)
        if yy == y and h.get("famine") is None:
            h["famine"] = sum(1 for x in D["events"] if x.get("type") == "蓄えが尽きる")
        h["store"] = h.get("store_min")
        h["readers_share"] = h.get("literacy")
        out.append(h)
    return out


def _prev_tokens(y):
    p = Path(SOC) / "reports" / f"year{y - 1}.html"
    try:
        m = re.search(r"使ったトークン: [^<(]*\(([\d,]+)\)", p.read_text(encoding="utf-8"))
        return int(m.group(1).replace(",", "")) if m else None
    except OSError:
        return None


def _kpi(label, val, unit, cur, prev, kind="num", up_good=True, extra="", scale=1, tag="", fmt=None):
    """数のタイル。kind: num (そのまま) / pct (割合。差はポイント)。tag: 数の出どころの札 (村・調・シ)。up_good=None は色をつけない"""
    if cur is None:
        v, unit, d = "—", "", '<div class="d">記録なし</div>'
    else:
        v = val
        if prev is None:
            d = '<div class="d">去年の記録なし</div>'
        else:
            diff = (cur - prev) * (100 if kind == "pct" else 1) / scale
            ps = f"{prev * 100:.1f}%" if kind == "pct" else (fmt(prev) if fmt else f"{prev / scale:,.0f}{unit if scale > 1 else ''}")
            if abs(diff) < (0.05 if kind == "pct" else (0.05 if fmt else 0.5)):
                d = f'<div class="d">― 去年と同じ ({ps})</div>'
            else:
                ds = f"{diff:+.1f} ポイント" if kind == "pct" else (f"{(cur - prev) / abs(prev) * 100:+.1f}%" if fmt and prev else f"{diff:+,.0f}")
                cls = "" if up_good is None else (" up" if (diff > 0) == up_good else " down")
                d = (f'<div class="d{cls}">{"▲" if diff > 0 else "▼"} {ds} '
                     f'<span style="color:var(--muted)">(去年 {ps})</span></div>')
    tg = f'<span class="tag" title="数の出どころ: {e(SC_TAGS.get(tag, ""))}">{e(tag)}</span>' if tag else ""
    return (f'<div class="kpi" title="{e(label)}: {e(v)}{e(unit)}"><div class="k">{e(label)}{tg}</div>'
            f'<div class="v">{v}<small>{e(unit)}</small></div>{d}' + (f'<div class="x">{e(extra)}</div>' if extra else "") + "</div>")


def svg_trend(pts, fmt, label, goal=None, goal_label="", lo0=True, brk=None):
    """小さな線の図 (1 本・目盛り 1 つ)。pts: [(年, 値 or None)]。値のない年は線を切る。brk: [(年, わけ)] の区切り (点線。2026-11-22)"""
    have = [(yy, v) for yy, v in pts if v is not None]
    if not have:
        return '<div class="empty">この年までの記録がない</div>'
    W, H, L, R, T, B = 300, 118, 34, 44, 10, 20
    vals = [v for _, v in have] + ([goal] if goal is not None else [])
    hi, lo = max(vals), (0 if lo0 else min(vals))
    span = (hi - lo) or (abs(hi) * 0.1 or 1)
    step = next(m * 10 ** k for k in range(-2, 7) for m in (1, 2, 2.5, 5) if span / (m * 10 ** k) <= 3)  # 目盛りはきりのよい数 (3 つか 4 つ)
    vmin = 0 if lo0 else step * (lo // step)
    vmax = step * -(-hi // step)
    if vmax <= hi and not lo0:
        vmax += step
    ticks = [vmin + step * i for i in range(int(round((vmax - vmin) / step)) + 1)]
    ys = [p[0] for p in pts]
    x = lambda yy: L + (W - L - R) * ((yy - ys[0]) / max(1, ys[-1] - ys[0]))  # noqa: E731
    yv = lambda v: T + (H - T - B) * (1 - (v - vmin) / (vmax - vmin))  # noqa: E731
    s = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{e(label)}">']
    for v in ticks:
        s.append(f'<line class="{"ax" if v == vmin else "gl"}" x1="{L}" x2="{W - R}" y1="{yv(v):.1f}" y2="{yv(v):.1f}"/>'
                 f'<text class="tm" x="{L - 4}" y="{yv(v) + 3.5:.1f}" text-anchor="end">{e(fmt(v, True))}</text>')
    if goal is not None:
        s.append(f'<line class="ref" x1="{L}" x2="{W - R}" y1="{yv(goal):.1f}" y2="{yv(goal):.1f}"/>'
                 f'<text class="tm" x="{L + 3}" y="{yv(goal) - 3:.1f}">{e(goal_label)}</text>')
    for yy in (ys[0], ys[-1]):
        s.append(f'<text class="tm" x="{x(yy):.1f}" y="{H - 5}" text-anchor="{"start" if yy == ys[0] else "end"}">{yy}年</text>')
    for yy, why in brk or ():  # 区切りの年のはじめ (前の年の終わりとのあいだ) に点線
        bx = x(yy - 0.5)
        s.append(f'<line class="ref" stroke-dasharray="3 3" x1="{bx:.1f}" x2="{bx:.1f}" y1="{T}" y2="{H - B}"><title>{yy}年から: {e(why)}</title></line>')
    seg = []
    for yy, v in pts + [(None, None)]:
        if v is None:
            if len(seg) > 1:
                s.append(f'<polyline class="ln" points="{" ".join(seg)}"/>')
            elif len(seg) == 1:
                s.append(f'<circle class="dot" cx="{seg[0].split(",")[0]}" cy="{seg[0].split(",")[1]}" r="3"/>')
            seg = []
        else:
            seg.append(f"{x(yy):.1f},{yv(v):.1f}")
    ly, lv = have[-1]
    s.append(f'<circle class="dot" cx="{x(ly):.1f}" cy="{yv(lv):.1f}" r="4"/>')
    s.append(f'<text class="tv" x="{x(ly) + 7:.1f}" y="{yv(lv) + 4:.1f}">{e(fmt(lv, False))}</text>')
    for yy, v in have:  # なぞると数が出る (的は線より大きく)
        s.append(f'<circle class="hit" cx="{x(yy):.1f}" cy="{yv(v):.1f}" r="9"><title>{yy}年: {e(fmt(v, False))}</title></circle>')
    s.append("</svg>")
    return "".join(s)


def d1_html(q, w):
    """年報の節「人口の決まりの直し (案 A)」の HTML (render から。印 g7.d1 のあとだけ)"""
    ok = lambda b: "○" if b else "×"  # noqa: E731
    pc = lambda v: "—" if v is None else f"{v * 100:.1f}%"  # noqa: E731
    B = q["bands"]
    w(f'<p style="margin:10px 0 2px"><b>人口の決まりの直し (案 A): 大人の死と生まれる見込みを、江戸時代の村の記録に近づけた ({q["start"]}年から。筋 {e(q["scen"])})</b></p>')
    w('<ul class="note">' + "".join(f"<li>{e(x)}</li>" for x in q["head"]) + "</ul>")
    for c in q["consult"]:
        w(f'<p class="note">この年の終わりに止めて相談: {e(c["text"])}</p>')
    if q["rows"]:
        w(f'<table><tr><td>年</td><td>人 (55 歳から)</td><td>生まれた子</td><td>亡くなった (子・大人・年寄り)</td><td>d1 平均寿命 ({B["d1"][0]:g}〜{B["d1"][1]:g} 歳)</td>'
          f'<td>d2 15 歳の平均余命 ({B["d2"][0]:g}〜{B["d2"][1]:g} 年)</td><td>d3 自然増加 ({B["d3"][0]:g}〜{B["d3"][1]:g}%/年)</td><td>d4 合計特殊出生率 ({B["d4"][0]:g}〜{B["d4"][1]:g})</td>'
          f'<td>d5 蓄え・ききん ({B["d5"]} 日分以上・0)</td><td>まとめた年</td></tr>')
        import d1 as M
        for r in q["rows"]:
            w(f"<tr><td>{r['year']}</td><td>{r['pop']} ({r['old']})</td><td>{r['births']}</td><td>{r['deaths']} ({r['kid_dead']}・{r['adult_dead']}・{r['old_dead']})</td>"
              f"<td>{ok(r['d1_ok'])} {_f(r['e0'], 1)}</td><td>{ok(r['d2_ok'])} {_f(r['e15'], 1)}</td><td>{ok(r['d3_ok'])} {_f(r['nat'], 2)}</td><td>{ok(r['d4_ok'])} {_f(r['tfr'], 2)}</td>"
              f"<td>{ok(r['d5_ok'])} {r['store_end']} 日分 (いちばん少ない {r['store_min']})・{r['famine']}</td><td>{e(M.win_text(r))}</td></tr>")
        w("</table>")
        w('<p class="note">d1〜d4 は村の中の数え (季節の終わりごとに人を 1/4 年ずつ数える)。統計のページの数 (日ごとの数え) と少しちがうことがある。'
          '5 年まとめは直した年からの年だけで作る (241年までの数と混ぜない)。1 年の死は数十人なので、5 年たつまでは大きくゆれる</p>')
        b = q["base"]
        rng = lambda k, f: "—" if not b.get(k) else f"{f(b[k][0])}〜{f(b[k][1])}"  # noqa: E731
        w('<p style="margin:6px 0 2px"><b>d6 ボズラップの目印 (見るだけ。線なし)</b></p>'
          '<table><tr><td>年</td><td>働き手 1 人あたりの秋の種まき</td><td>畑仕事の人日の割合</td><td>食べ物でない仕事</td><td>水の道の手入れ</td><td>町の頼みを受けた家</td></tr>')
        w(f"<tr><td>{b['years'][0]}〜{b['years'][1]}年の幅</td><td>{rng('seed_w', lambda v: f'{v:,}')} つかみ</td><td>{rng('field_share', pc)}</td><td>{rng('nonfood_share', pc)}</td>"
          f"<td>{rng('canal_pd', lambda v: f'{v:,}')} 人日</td><td>{rng('town_takers', str)} 家</td></tr>")
        for r in q["rows"]:
            w(f"<tr><td>{r['year']}</td><td>{_f(r['seed_w'])} つかみ</td><td>{pc(r['field_share'])}</td><td>{pc(r['nonfood_share'])}</td><td>{_f(r['canal_pd'])} 人日</td><td>{_f(r['town_takers'])} 家</td></tr>")
        w("</table>")
    else:
        w('<p class="note">まだ年の行がない (直した年の終わりから)</p>')


def _yard(code, name, ok, frac, now, goal, note=""):
    tag = '<span class="ok">○ 届いた</span>' if ok else '<span class="ng">× まだ</span>'
    pct = max(2, min(100, round(100 * frac))) if frac else 2
    return (f'<div class="yd" title="{e(code)} {e(name)}: {e(now)} (めやす {e(goal)})"><div class="t"><span>{e(code)} {e(name)}</span><span>{tag}</span></div>'
            f'<div class="tk"><div class="fl{" ok" if ok else ""}" style="width:{pct}%"></div></div>'
            f'<div class="x">いま {e(now)} ・ めやす {e(goal)}' + (f"<br>{e(note)}" if note else "") + "</div></div>")


def _safe(r, ok, store, popr, readers=None):
    """「暮らしを守る」の 4 つ (3 つ) の決まりのうち、守れた数の割合と、その文"""
    need = -(-popr * r.get("pop0", 0) // 1)
    chk = [r.get("famine", 0) == 0, r.get("store_min", 0) >= store, r.get("pop", 0) >= popr * r.get("pop0", 0)]
    txt = [f"ききん {r.get('famine', 0)} 回 (0 回)", f"蓄え {r.get('store_min')} 日分 ({store} 日分以上)", f"人 {r.get('pop')} ({need:.0f} 人以上)"]
    if readers is not None:
        chk.append(r.get("r_share", 0) >= readers)
        txt.append(f"読める大人 {r.get('r_share', 0) * 100:.1f}% ({readers * 100:.0f}% 以上)")
    return sum(chk) / len(chk), f"{sum(chk)} / {len(chk)} 守れた", "・".join(("○ " if c else "× ") + t for c, t in zip(chk, txt))


def phase_panel(st, y):
    """いまのフェーズ (T5 → P4 → I4 の順で、その年の行があるもの) の物差しの棒と数。なければ空"""
    g7 = _g7(st)
    for key in ("d1", "t5", "p4", "i4"):
        r = ((g7.get(key) or {}).get("rows") or {}).get(str(y))
        if r:
            break
    else:
        return ""
    pc = lambda v: f"{v * 100:.1f}%"  # noqa: E731
    Y, chips = [], []
    if key == "d1":  # 2026-11-22: 人口の決まりの直し 1 (案 A)
        import d1 as M
        title = "人口の決まりの直し (案 A) の物差し"
        s = M.SCEN[r["scen"]]
        wt = M.win_text(r)
        for code, name, v, band, unit in (("d1", "平均寿命", r["e0"], M.D1_E0, "歳"), ("d2", "15 歳の平均余命", r["e15"], M.D2_E15, "年"),
                                          ("d3", "自然増加 (5 年平均)", r["nat"], s["d3"], "%/年"), ("d4", "合計特殊出生率", r["tfr"], s["d4"], "")):
            Y.append(_yard(code, name, r[f"{code}_ok"], 1.0 if r[f"{code}_ok"] else 0.5, f"{_f(v, 2 if code in ('d3', 'd4') else 1)} {unit} ({wt})",
                           f"{band[0]:g}〜{band[1]:g} {unit}", "線の中なら ○ (見通しの幅。外に出たら見通しとちがう動き)"))
        Y.append(_yard("d5", "蓄え (守り)", r["d5_ok"], min(1.0, r["store_end"] / M.D5_STORE), f"年の終わり {r['store_end']} 日分・ききん {r['famine']}",
                       f"{M.D5_STORE} 日分以上・ききん 0"))
        chips = [("人", r["pop"], f"人 (はじめ {r['pop0']})"), ("55 歳から", r["old"], "人"), ("生まれた子", r["births"], "人"),
                 ("亡くなった", r["deaths"], f"人 (子 {r['kid_dead']}・大人 {r['adult_dead']}・年寄り {r['old_dead']})"), ("秋の種まき 1 人あたり", r["seed_w"], "つかみ")]
    elif key == "t5":
        import t5 as M
        title = "フェーズ 5 (川下の町と鉄の道具) の物差し"
        Y.append(_yard("t1", "果たした町の頼み", r["t1_like"], min(r["done"] / M.T1_DONE, r["taker_n"] / M.T1_HOUSES),
                       f"{r['done']} 件・受けた家 {r['taker_n']}", f"{M.T1_DONE} 件・受けた家 {M.T1_HOUSES}"))
        Y.append(_yard("t2", "よそのために働いた家", r["t2_like"], r["t2_n"] / M.T2_HOUSES, f"{r['t2_n']} 家", f"{M.T2_HOUSES} 家",
                       f"町かよその家の頼みで {M.T2_DAYS} 人日 (1 人 1 日の仕事 × 日数) 以上働いた家"))
        Y.append(_yard("t3", "食べ物でない仕事", r["t3_ok"], r["t3_share"] / M.T3_SHARE, pc(r["t3_share"]), f"{M.T3_SHARE * 100:.0f}% 以上",
                       "働いた日のうち、畑やヤギなど食べ物の仕事でない日の割合"))
        f, now, note = _safe(r, r["t4_ok"], M.T4_STORE, M.T4_POP, M.T4_READERS)
        Y.append(_yard("t4", "暮らしを守る", r["t4_ok"], f, now, "4 つ全部", note))
        chips = [("町の頼み 出した", r["posted"], "枚"), ("果たした", r["done"], "件"), ("果たせなかった", r["failed"], "件"), ("消えた", r["gone"], "件"),
                 ("鉄の鎌 いま", r["tools_now"], f"本 ({r['tool_houses']} 家)"), ("鎌で刈った日", r["reap_uses"], "日")]
        if "h1_like" in r:  # 2026-11-22: 町の払いの直し 1 (子の病の手当て)
            Y.append(_yard("h1", "手当てが届いた子", r["h1_like"], min(r["care_cs"] / M.H1_CS, r["care_house_n"] / M.H1_HOUSES),
                           f"{r['care_cs']} 人・季節・{r['care_house_n']} 家", f"{M.H1_CS} 人・季節・{M.H1_HOUSES} 家",
                           "子の薬か手当ての書きつけで守られた 0〜4 歳の子 (1 人 1 季節を 1 と数える)"))
            chips += [("子の薬 使った", r["meds_used"], "包み"), ("亡くなった 0〜4 歳", r["u5_dead"], "人"), ("見込みで救えた子", r["saved"], "人")]
    elif key == "p4":
        import p4 as M
        title = "フェーズ 4 (頼み書きと町) の物差し"
        Y.append(_yard("p1", "果たした頼み", r["p1_like"], min(r["done"] / M.P1_DONE, r["req_houses"] / M.P1_HOUSES, r["taker_houses"] / M.P1_HOUSES),
                       f"{r['done']} 件・頼んだ家 {r['req_houses']}・受けた家 {r['taker_houses']}", f"{M.P1_DONE} 件・各 {M.P1_HOUSES} 家"))
        Y.append(_yard("p2", "よその家のために働いた家", r["p2_like"], r["town_n"] / M.P2_HOUSES, f"{r['town_n']} 家", f"{M.P2_HOUSES} 家",
                       f"よその家の頼みで {M.P2_DAYS} 人日 (1 人 1 日の仕事 × 日数) 以上働いた家"))
        Y.append(_yard("p3", "食べ物でない仕事", r["p3_ok"], r["p3_share"] / M.P3_SHARE, pc(r["p3_share"]), f"{M.P3_SHARE * 100:.0f}% 以上",
                       "働いた日のうち、畑やヤギなど食べ物の仕事でない日の割合"))
        f, now, note = _safe(r, r["p4_ok"], M.P4_STORE, M.P4_POP, M.P4_READERS)
        Y.append(_yard("p4", "暮らしを守る", r["p4_ok"], f, now, "4 つ全部", note))
        chips = [("頼み書き 書いた", r["wrote"], "枚"), ("受けた", r["took"], "件"), ("果たした", r["done"], "件"), ("果たせなかった", r["failed"], "件"),
                 ("消えた", r["gone"], "件"), ("頼みの仕事", r["pd"], "人日")]
    else:
        import i4 as M
        title = "フェーズ 3 (読み書きと知らせ板) の物差し"
        Y.append(_yard("i1", "読める大人", r["i1_like"], r["i1_share"] / M.I1_SHARE, f"{pc(r['i1_share'])} ({r['readers']}/{r['adults']} 人)",
                       f"{M.I1_SHARE * 100:.0f}% 以上"))
        Y.append(_yard("i2", "知らせ板", r["i2_like"], min(r["notes"] / M.I2_NOTES, r["note_houses"] / M.I2_HOUSES),
                       f"{r['notes']} 枚・{r['note_houses']} 家", f"{M.I2_NOTES} 枚・{M.I2_HOUSES} 家"))
        Y.append(_yard("i3", "字の仕事", r["i3_like"], r["i3_share"] / M.I3_SHARE, f"{r['i3_share'] * 100:.2f}%", f"{M.I3_SHARE * 100:.0f}% 以上",
                       "働いた日のうち、字を教える・書く・帳をつける日の割合"))
        f, now, note = _safe(r, r["i4_ok"], M.I4_STORE, M.I4_POP)
        Y.append(_yard("i4", "暮らしを守る", r["i4_ok"], f, now, "3 つ全部", note))
        chips = [("教えた", r["teach_days"], "人日"), ("教わった子", r["kids_taught"], "人"), ("新しく読める人", r["new_readers"], "人"),
                 ("知らせを使った", r["used"], "回")]
    met = sum(1 for x in Y if '"ok"' in x)
    return (f'<div class="ph"><b>{e(title)}</b><div class="dsub" style="margin:0">({met} / {len(Y)} 届いた。棒は、めやすまでどこまで来たか)</div>' + "".join(Y)
            + '<div class="chips">' + "".join(f'<span>{e(a)}<b>{b}</b> {e(c)}</span>' for a, b, c in chips) + "</div></div>")


def _f(v, d=0):
    return "—" if v is None else f"{v:,.{d}f}"


def fields_html(o, defs):
    """12 分野の見出しの数 (1 分野 2〜3 つ) と、まだこの村にない数 (灰色)。統計のページの表紙と同じ数"""
    pc = lambda v: "—" if v is None else f"{v * 100:.1f}%"  # noqa: E731
    fp = o.get("fbs") or {}
    gp = o.get("gdp_parts") or {}
    F = {
        "pop": [("総人口", f"{_f(o.get('pop'))} 人", "シ"), ("世帯", f"{_f(o.get('households'))} 家・1 家 {_f(o.get('hh_size'), 1)} 人", "シ"),
                ("村の帳の人数", f"{_f(o.get('count_people'))} 人 ({pc(o.get('count_ratio'))})" if o.get("count_people") is not None else "—", "村")],
        "vital": [("出生・死亡", f"{_f(o.get('births'))} 人・{_f(o.get('deaths'))} 人", "シ"),
                  ("平均寿命 (5 年)", f"{_f(o.get('e0'), 1)} 歳", "シ"), ("合計特殊出生率 (5 年)", _f(o.get("tfr"), 2), "シ")],
        "econ": [("村の生産", f"大人 {_f(o.get('gdp'))} 人分", "シ"), ("1 人あたり", f"大人 {_f(o.get('gdp_pc'), 2)} 人分", "シ"),
                 ("成長率", "—" if o.get("gdp_growth") is None else f"{o['gdp_growth'] * 100:+.1f}%", "シ")],
        "work": [("働いた人日", f"{_f(o.get('work_days'))} 人日", "シ"),
                 ("食べ物・物を作る・そのほか", f"{pc(o.get('work_food'))}・{pc(o.get('work_make'))}・{pc(o.get('work_other'))}", "シ"),
                 ("休んだ日", pc(o.get("rest_share")), "シ")],
        "food": [("刈った草の種", f"{_f(o.get('harvest'))} つかみ (種の {_f(o.get('yield'), 1)} 倍)", "シ"),
                 ("1 人 1 日食べた", f"{_f(o.get('kcal_pc'))} kcal", "シ"), ("食料自給率 (熱量)", pc(o.get("self_suff")), "シ")],
        "price": [("交換の割合", "統計のページ (読みとり)", "シ")],
        "living": [("持ち物の差 (ジニ係数)", _f(o.get("wealth_gini"), 3), "シ"), ("倉を持つ家の中だけ", f"{_f(o.get('store_gini'), 3)} ({_f(o.get('store_houses'))} 家)", "シ"),
                   ("雨の夜に外にいた人", f"{_f(o.get('rain_out'))} 人", "シ")],
        "edu": [("読める大人", f"{pc(o.get('literacy'))} ({_f(o.get('readers'))}/{_f(o.get('lit_adults'))} 人)", "シ"), ("手習いの子", f"{_f(o.get('kids_taught'))} 人", "シ")],
        "health": [("乳児死亡率", f"{_f(o.get('imr'))}‰ (5 年 {_f(o.get('imr5'))}‰)", "シ"), ("病で亡くなった人", f"{_f(o.get('sick_deaths'))} 人", "シ"),
                   ("けがで休んだ", f"{_f(o.get('injured'))} 人日", "シ")] + ([("手当てが届いた 0〜4 歳の子", f"{_f(o.get('care_kids'))} 人・季節 (見込みで救えた子 {_f(o.get('care_saved'), 2)} 人)", "シ")]
                                                                       if o.get("care_kids") is not None else []),
        "ext": [("よそから入った草の種", f"{_f(o.get('trade_in'))} つかみ", "シ"), ("相手の村 (4 季節)", f"{_f(o.get('partners'))} 村", "シ"),
                ("果たした町の頼み", f"{_f(o.get('town_done'))} 件", "シ")],
        "rules": [("生きている掟", f"{_f(o.get('laws'))} 件", "村"), ("新しいもめごと", f"{_f(o.get('disputes'))} 件", "シ")],
        "env": [("燃やした燃える石", f"{_f(o.get('coal_burned'))} kg", "シ"), ("水の道を掘った", f"{_f(o.get('canal_days'))} 人日", "シ")],
    }
    off = collections.defaultdict(list)
    for i in defs["indicators"]:
        if i["status"] == "―":
            off[i["field"]].append(i)
    H = ['<div class="flds">']
    for fd in defs["fields"]:
        cells = "".join(f'<div class="fv"><span>{e(a)}<span class="tag">{e(t)}</span></span><b>{e(b)}</b></div>' for a, b, t in F.get(fd["key"], []))
        greys = "".join(f'<div class="fo" title="{e(i["unlock"])}">{e(i["name"])}: まだこの村にはない</div>' for i in off.get(fd["key"], []))
        H.append(f'<div class="fd"><div class="fn">{e(fd["name"])}</div>{cells}{greys}</div>')
    H.append("</div>")
    if gp:
        H.insert(0, f'<p class="dsub" style="margin:8px 0 4px">村の生産の中身 (大人 1 年分): 食べ物 {gp.get("food", 0):,.0f}・土器と鎌 {gp.get("goods", 0):,.0f}・'
                    f'ヤギ {gp.get("goats", 0):,.0f}・住まい {gp.get("homes", 0):,.0f}'
                    + (f'。使い道: 食べた {o.get("exp_cons", 0):,.0f}・蓄えの増え {o.get("exp_stock", 0):+,.0f}・よそへ出した差 {o.get("exp_net", 0):+,.1f}' if o.get("exp_cons") is not None else "")
                    + (f'。食べ物の国内消費仕向量 {fp["supply"]:,.0f}' if fp else "") + "</p>")
    return "".join(H)


# ---------------------------------------------------------------- 構成比の円 (2026-11-22 本人の言葉「ダッシュボードでは円グラフで各種類も見たいです」)
# 国の統計の円グラフと帯グラフの決まり [統計のページの出典 21・22]。数は stats_calc.compositions (統計のページと同じ)。
# 年報には 3 つ: 年齢 3 区分・仕事の種類・食べ物の生産。円の横に表 (大きい順)、下に 12 年の 100% の帯。なぞると種類と量と % (title)。
DASH_COMPO = ("age", "work", "food")
COMPO_CSS = """
.dash{--c1:#2a78d6;--c2:#eb6834;--c3:#1baf7a;--c4:#eda100;--c5:#e87ba4;--c6:#008300;--c7:#6250d6;--c8:#e34948;--oa1:#86b6ef;--oa2:#2a78d6;--oa3:#104281;
 --ob1:#86b6ef;--ob2:#5598e7;--ob3:#2a78d6;--ob4:#1c5cab;--ob5:#104281}
.cps{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:8px;margin-top:10px}
.cp{background:var(--surface);border:1px solid var(--ring);border-radius:10px;padding:8px 10px}
.cp b{font-size:13.5px;color:var(--ink)} .cp .x{font-size:11.5px;color:var(--muted);line-height:1.35}
.cp svg{display:block;width:100%;height:auto;max-width:300px;margin:0 auto}
.cp .dl1{font-size:11px;fill:var(--ink);font-weight:600} .cp .dl2{font-size:10px;fill:var(--ink2)}
.cp .dc1{font-size:17px;font-weight:600;fill:var(--ink)} .cp .dc2{font-size:10.5px;fill:var(--ink2)}
.cp .ld{stroke:var(--axis);stroke-width:1;fill:none}
.cp table{width:100%;border-collapse:collapse;font-size:12px;margin:2px 0 4px}
.cp td{border-bottom:1px solid var(--grid);padding:1px 3px;color:var(--ink2)} .cp td.n{text-align:right;white-space:nowrap;color:var(--ink)}
.cp i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:4px;vertical-align:-1px}
.cp .sel{fill:var(--ink)}
@media (prefers-color-scheme:dark){
 .dash{--c1:#3987e5;--c2:#d95926;--c3:#199e70;--c4:#c98500;--c5:#d55181;--c6:#0ca30c;--c7:#9085e9;--c8:#e66767;--oa1:#184f95;--oa2:#3987e5;--oa3:#9ec5f4;
  --ob1:#184f95;--ob2:#256abf;--ob3:#3987e5;--ob4:#6da7ec;--ob5:#9ec5f4}
}
"""


def _cp_colors(sp):
    if sp["kind"] == "ordinal":
        n = len(sp["parts"])
        return [f"var(--{'oa' if n <= 3 else 'ob'}{i + 1})" for i in range(n)]
    return [f"var(--c{k + 1})" for k in sp["slots"]]


def _cp_amt(sp, v):
    if sp["unit"] == "大人 1 年分":
        return f"{v:,.{1 if abs(v) < 10 else 0}f} 人分"
    return f"{v:,.0f} {sp['unit']}"


def _arc(cx, cy, R, r, a0, a1):
    import math
    if a1 - a0 >= 2 * math.pi - 1e-6:
        a1 = a0 + 2 * math.pi - 1e-4
    p = lambda rad, a: f"{cx + rad * math.sin(a):.2f},{cy - rad * math.cos(a):.2f}"  # noqa: E731
    big = 1 if a1 - a0 > math.pi else 0
    return f"M{p(R, a0)}A{R},{R} 0 {big} 1 {p(R, a1)}L{p(r, a1)}A{r},{r} 0 {big} 0 {p(r, a0)}Z"


def svg_donut(sp, rows, y):
    """円 (ドーナツ)。決まった順 (235 年を通して大きい順・「その他」は最後) に 12 時から時計回り。5% 以上の切れの外に % と量。まん中に合計"""
    import math
    col = _cp_colors(sp)
    tot = sum(v for _, v in rows)
    W, H, cx, cy, R, r = 300, 200, 150, 100, 66, 42
    aria = f"{y}年 {sp['title']}: " + "、".join(f"{n} {v / tot * 100:.1f}%" for n, v in rows if v > 0)
    s = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{e(aria)}">']
    a, labs = 0.0, []
    for i, (n, v) in enumerate(rows):
        if v <= 0:
            continue
        da, sh = v / tot * 2 * math.pi, v / tot
        s.append(f'<path d="{_arc(cx, cy, R, r, a, a + da)}" fill="{col[i]}" stroke="var(--surface)" stroke-width="2" stroke-linejoin="round">'
                 f'<title>{e(n)}: {e(_cp_amt(sp, v))} ({sh * 100:.1f}%)</title></path>')
        if sh >= 0.05:
            m = a + da / 2
            labs.append({"m": m, "side": 1 if math.sin(m) >= 0 else -1, "y": cy - (R + 14) * math.cos(m),
                         "t1": f"{sh * 100:.{1 if sh < 0.1 else 0}f}%", "t2": _cp_amt(sp, v)})
        a += da
    for sd in (1, -1):  # ラベルが重ならないように片側ずつ 24 あける
        L = sorted([l for l in labs if l["side"] == sd], key=lambda l: l["y"])
        for k, l in enumerate(L):
            l["ty"] = max(l["y"], L[k - 1]["ty"] + 24 if k else 14)
        for k in range(len(L) - 1, -1, -1):
            lim = H - 14 if k == len(L) - 1 else L[k + 1]["ty"] - 24
            L[k]["ty"] = min(L[k]["ty"], lim)
    for l in labs:
        ex, ey = cx + (R + 2) * math.sin(l["m"]), cy - (R + 2) * math.cos(l["m"])
        tx = cx + l["side"] * (R + 22)
        anc = "start" if l["side"] > 0 else "end"
        s.append(f'<polyline class="ld" points="{ex:.1f},{ey:.1f} {cx + l["side"] * (R + 14):.1f},{l["ty"]:.1f} {tx:.1f},{l["ty"]:.1f}"/>'
                 f'<text class="dl1" x="{tx + l["side"] * 3:.1f}" y="{l["ty"] - 1:.1f}" text-anchor="{anc}">{e(l["t1"])}</text>'
                 f'<text class="dl2" x="{tx + l["side"] * 3:.1f}" y="{l["ty"] + 11:.1f}" text-anchor="{anc}">{e(l["t2"])}</text>')
    s.append(f'<text class="dc1" x="{cx}" y="{cy + 2}" text-anchor="middle">{tot:,.0f}</text>'
             f'<text class="dc2" x="{cx}" y="{cy + 16}" text-anchor="middle">合計 {e("人分" if sp["unit"] == "大人 1 年分" else sp["unit"])}</text></svg>')
    return "".join(s)


def svg_stack(sp, series, y):
    """12 年の 100% の帯 (縦の棒)。parts の順に下から積む。なぞるとその年の割合"""
    col = _cp_colors(sp)
    W, H, Lm, Rm, T, B = 300, 112, 30, 6, 6, 18
    cw = (W - Lm - Rm) / len(series)
    bw = min(16, cw - 2)
    yv = lambda f: T + (H - T - B) * (1 - f)  # noqa: E731
    s = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{e(sp["title"])} の割合のうつりかわり ({series[0][0]}〜{series[-1][0]}年)">']
    for f in (0, 0.5, 1):
        s.append(f'<line class="{"gl" if f else "ax"}" x1="{Lm}" x2="{W - Rm}" y1="{yv(f):.1f}" y2="{yv(f):.1f}"/>'
                 f'<text class="tm" x="{Lm - 4}" y="{yv(f) + 3.5:.1f}" text-anchor="end">{f * 100:.0f}%</text>')
    for k, (yy, rows) in enumerate(series):
        x = Lm + k * cw + (cw - bw) / 2
        if not rows:
            continue
        tot = sum(v for _, v in rows)
        acc, tip = 0.0, []
        for i, (n, v) in enumerate(rows):
            if v <= 0:
                continue
            f0, f1 = acc / tot, (acc + v) / tot
            acc += v
            h = max(0.0, yv(f0) - yv(f1) - (2 if f1 < 0.9999 else 0))
            s.append(f'<rect x="{x:.1f}" y="{yv(f1):.1f}" width="{bw:.1f}" height="{h:.1f}" fill="{col[i]}"/>')
        tip = "・".join(f"{n} {v / tot * 100:.1f}%" for n, v in rows)
        s.append(f'<rect class="hit" x="{Lm + k * cw:.1f}" y="{T}" width="{cw:.1f}" height="{H - T - B}"><title>{yy}年: {e(tip)}</title></rect>')
        if yy == y:
            s.append(f'<path class="sel" d="M{Lm + k * cw + cw / 2:.1f},{H - B + 2}l-4,6h8z"/>')
    s.append(f'<text class="tm" x="{Lm}" y="{H - 3}">{series[0][0]}年</text><text class="tm" x="{W - Rm}" y="{H - 3}" text-anchor="end">{series[-1][0]}年</text></svg>')
    return "".join(s)


def compo_html(D, y, n=12):
    """年報のダッシュボードの円 3 つ (年齢・仕事・食べ物)。統計のページの円と同じ計算・同じ色"""
    ctx = _sc_ctx(D)
    xv = _xv(D)
    rows = {yy: (SC.year_row(ctx, yy).get("compo") or {}) for yy in range(max(SC.S2_FIRST, y - n + 1), y + 1)}
    out = []
    for sp in SC.COMPO:
        if sp["key"] not in DASH_COMPO:
            continue
        cur = rows[y].get(sp["key"])
        if not cur or sum(v for _, v in cur) <= 0:
            continue
        col = _cp_colors(sp)
        tot = sum(v for _, v in cur)
        order = list(enumerate(cur))
        if sp["kind"] != "ordinal":  # 表はこの年の大きい順 (「その他」「そのほか」は大きくても最後)
            order.sort(key=lambda t: (t[1][0] in ("その他", "そのほか"), -t[1][1], t[0]))
        tbl = "<table>" + "".join(f'<tr><td><i style="background:{col[i]}"></i>{e(nm)}</td><td class="n">{v / tot * 100:.1f}%</td><td class="n">{e(_cp_amt(sp, v))}</td></tr>'
                                  for i, (nm, v) in order) + "</table>"
        leg = '<div class="x">' + "・".join(f'<i style="background:{col[i]}"></i>{e(nm)}' for i, nm in enumerate(sp["parts"])) + "</div>"
        series = [(yy, rows[yy].get(sp["key"])) for yy in sorted(rows)]
        out.append(f'<div class="cp"><b>{e(sp["title"])} の割合</b><div class="x">{e(sp["note"])}</div>{svg_donut(sp, cur, y)}{tbl}'
                   f'<div class="x">割合のうつりかわり (100% の帯・{series[0][0]}〜{y}年。▲ がこの年)</div>{leg}{svg_stack(sp, series, y)}{xv.under("c_" + sp["key"])}</div>')
    if not out:
        return ""
    return ('<div class="cps">' + "".join(out) + "</div>"
            '<p class="dsub" style="margin-top:6px">円は国の統計の円グラフの形 (内わけを 12 時から時計回り、「その他」は最後)。年ごとの変化は帯 (100% の棒) を並べて見る。'
            '色は種類ごとに決まっていて、年が変わっても同じ。ほかの分野の円 (家の人数・死因・村の生産の中身) は統計のページにある。</p>')


def _xv(D):
    """解説の係の部品 (tools/explain_view.py)。D["explain"] がなければ空の部品 (どれも "" を返す)"""
    if "_xv" not in D:
        import explain_view as XV
        D["_xv"] = XV.View(D.get("explain"))
    return D["_xv"]


def dash_html(D, PP, y, tokens):
    """年報のいちばん上のダッシュボード (国の統計の形。統計のページ app/stats.html と同じ計算 tools/stats_calc.py)"""
    S = dash_series(D, y)
    cur, prev = S[-1], (S[-2] if len(S) > 1 else {})
    pv = lambda k: prev.get(k)  # noqa: E731
    pt = _prev_tokens(y)
    defs = SC.defs()
    full = SC.year_row(_sc_ctx(D), y)
    gp = cur.get("gdp_parts") or {}
    g = cur.get("gdp")
    gfmt = lambda v: f"{v:,.0f}"  # noqa: E731
    gx = (f"中身: 食べ物 {gp.get('food', 0):,.0f}・土器と鎌 {gp.get('goods', 0):,.0f}・ヤギ {gp.get('goats', 0):,.0f}・住まい {gp.get('homes', 0):,.0f}"
          f"。1 人あたり {cur['gdp_pc']:.2f}" if g is not None and cur.get("gdp_pc") is not None else "")
    tiles = [
        _kpi("人口 (年の終わり)", f"{cur['pop']:,}" if cur.get("pop") is not None else "—", "人", cur.get("pop"), pv("pop"), up_good=None, tag="シ"),
        _kpi("村の生産 (GDP にあたる)", f"{g:,.0f}" if g is not None else "—", "人分", g, pv("gdp") if prev.get("gdp_full_year") and cur.get("gdp_full_year") else None,
             extra=("大人 1 年分の食べ物に直した量。" + gx) if gx else "", tag="シ", fmt=gfmt),
        _kpi("蓄え (いちばん少ない日)", f"{cur['store']}" if cur.get("store") is not None else "—", "日分", cur.get("store"), pv("store"),
             extra="いまの人数で何日食べられるか", tag="シ"),
        _kpi("食べ物でない仕事", f"{cur['nonfood'] * 100:.1f}" if cur.get("nonfood") is not None else "—", "%", cur.get("nonfood"), pv("nonfood"), kind="pct",
             extra="働いた日のうち、畑・ヤギ以外の割合", tag="シ"),
        _kpi("読める大人", f"{cur['literacy'] * 100:.1f}" if cur.get("literacy") is not None else "—", "%", cur.get("literacy"), pv("literacy"), kind="pct",
             extra=f"大人 {cur['lit_adults']} 人のうち {cur['readers']} 人" if cur.get("lit_adults") else "", tag="シ"),
        _kpi("乳児死亡率 (5 年の平均)", f"{cur['imr5']:,.0f}" if cur.get("imr5") is not None else "—", "/出生千", cur.get("imr5"), pv("imr5"), up_good=False,
             extra=(f"この年だけ {cur['imr']:,.0f} (出生 {cur['births']} 人・1 歳前の死亡 {cur['infant_deaths']} 人)" if cur.get("imr") is not None else ""), tag="シ"),
        _kpi("ききん", f"{cur['famine']}" if cur.get("famine") is not None else "—", "回", cur.get("famine"), pv("famine"), up_good=False,
             extra="村の蓄えが尽きた回数 (0 がよい)", tag="シ"),
        _kpi("この年のトークン", f"{tokens / 10 ** 4:,.0f}" if tokens is not None else "—", "万", tokens, pt, up_good=None,
             extra="AI の村人が考えるのに使った量", scale=10 ** 4) if tokens is not None else
        _kpi("この年のトークン", "—", "", None, None),
    ]
    pts = lambda k, m=1: [(r["year"], None if r.get(k) is None else r[k] * m) for r in S]  # noqa: E731
    num = lambda v, ax: f"{v:,.0f}"  # noqa: E731
    pct = lambda v, ax: f"{v:.0f}%" if ax else f"{v:.1f}%"  # noqa: E731
    gpts = [(r["year"], r.get("gdp") if r.get("gdp_full_year") else None) for r in S]
    brk = [(yy, why) for yy, why in sorted(_sc_ctx(D).breaks().items()) if S[0]["year"] < yy <= y] or None  # 2026-11-22: 統計の区切り (案 A)
    charts = [
        ("人", "年の終わりの人数", svg_trend(pts("pop"), num, "人のうつりかわり", lo0=False, brk=brk)),
        ("村の生産 (大人 1 年分)", "食べ物・土器と鎌・ヤギ・住まいの合計。種と損と割れた分を引く", svg_trend(gpts, num, "村の生産のうつりかわり", lo0=False, brk=brk)),
        ("蓄え (日分)", "1 年でいちばん少なかった日。めやす 120 日分", svg_trend(pts("store"), num, "蓄えのうつりかわり", goal=120, goal_label="めやす 120", brk=brk)),
        ("読める大人 (%)", "大人のうち、字が読める人。めやす 25%", svg_trend(pts("literacy", 100), pct, "読める大人の割合のうつりかわり", goal=25, goal_label="めやす 25%", brk=brk)),
        ("食べ物でない仕事 (%)", "燃える石・板・字など。めやす 22%", svg_trend(pts("nonfood", 100), pct, "食べ物でない仕事の割合のうつりかわり", goal=22, goal_label="めやす 22%", brk=brk)),
    ]
    H = [f'<section class="card dash"><h2>{y}年 川辺の村の統計 (ひと目で見る)</h2>'
         f'<p class="dsub">数えた日: {e(yd(min(D["state"]["day"], y * YEAR + YEAR - 1)))} まで ・ 次に出す日: {y + 1}年の終わり (年に 1 回、年報で出す)。<br>'
         '▲▼ は去年からの動き (割合は「ポイント」、量は数か %。緑はよい向き、赤はわるい向き、良い悪いのない数は色なし)。'
         '札 <span class="tag">シ</span> はシミュレーションだけが知る数、<span class="tag">村</span> は村の人がつけた帳、<span class="tag">調</span> は跡で分かる数。'
         '図の点を指でさわると、その年の数が出る。'
         + ("".join(f"<br>点線は区切り: {yy}年から{e(why)}。平均寿命・合計特殊出生率・乳児死亡率の 5 年まとめは、区切りの前の年と混ぜない。" for yy, why in brk) if brk else "")
         + '</p>']
    xv = _xv(D)  # 2026-11-24: 解説の係 (reports/explain/year<年>.json があるときだけ。なければ何も足さない)
    H.append(xv.top3())
    H.append('<div class="kpis">' + "".join(tiles) + "</div>")
    kb = xv.bubbles("k_pop", "k_gdp", "k_store", "k_nonfood", "k_lit", "k_imr", "k_famine")
    if kb:
        H.append(f'<div class="xbs">{kb}</div>')
    tid = ("t_pop", "t_gdp", "t_store", "t_lit", "t_nonfood")
    H.append('<div class="trends">' + "".join(f'<div class="tr"><b>{e(a)}</b><div class="x">{e(b)}</div>{c}{xv.under(tid[i])}</div>' for i, (a, b, c) in enumerate(charts)) + "</div>")
    H.append(compo_html(D, y))  # 2026-11-22: 構成比の円 (年齢・仕事・食べ物)
    ph_x = xv.under("phase")
    H.append(xv.rest())
    H.append('<details class="fdet"><summary>分野ごとの数 (12 分野・国の統計の形)</summary>' + fields_html(full, defs)
             + '<p class="dsub" style="margin-top:6px">しま模様は「まだこの村にはない」数 (0 ではない)。指でさわると、何が起きたら点くかが出る。'
             '数の決まり (式・出どころ・国の数とのちがい・出典) と長いうつりかわりは、統計のページ <a href="../app/stats.html">app/stats.html</a> にある。</p></details>')
    H.append(phase_panel(D["state"], y))
    H.append(ph_x)
    H.append("</section>")
    return "".join(H)


def _xcss(D):
    if not D.get("explain"):
        return ""
    import explain_view as XV
    return XV.CSS


def render(y, D, PP, C, ev, ev_total, T, tokens, decide):
    st = D["state"]
    phase = C["phase"]
    pname = era2.NAMES2.get(phase, phase)
    lo, hi = y * YEAR, y * YEAR + YEAR - 1
    ad, pr, ab = laws_part(D, y)
    emer_k = sum(1 for k in D["knowledge"] if k.get("label") == "創発" and k.get("op") == "追加")
    far_tr = [x for x in D["events"] if x["type"] == "交換" and (x.get("data") or {}).get("far")]
    far = f"遠くの町の運ぶ人と {len(far_tr)} 回取り替えた" if far_tr else ""
    ph_ev = [x for x in D["events"] if x["type"] == "フェーズ"]
    nxt_era = next((x["era"] for x in st.get("era_log") or [] if lo < x["day"] <= hi + 1 and x["era"] != phase), None)
    phase_change = (f"年の終わりに {phase} を閉じて、{nxt_era}「{era2.NAMES2.get(nxt_era, '')}」に入った" if nxt_era else
                    ("フェーズの区切り: " + clean(ph_ev[-1]["text"], 50)) if ph_ev else "")
    phase_next = (f"次の年から {nxt_era}「{era2.NAMES2.get(nxt_era, '')}」の条件で測る (新しい条件の棒は来年の年報から)" if nxt_era else "")
    yname = year_name(st, y)
    hs = highlights(y, PP, C, ad, emer_k, T, far, phase_change, yname)
    nl = next_lines(C, y, phase_next, nxt_era)
    H = []
    w = H.append
    w('<!doctype html><html lang="ja"><head><meta charset="utf-8">'
      '<meta name="viewport" content="width=device-width,initial-scale=1">'
      f"<title>川辺の村 {y}年の年報</title><style>{CSS}{DASH_CSS}{COMPO_CSS}{_xcss(D)}</style></head><body><main>")
    # 見出し
    w(f"<h1>川辺の村 {y}年の年報</h1>")
    w(dash_html(D, PP, y, tokens))  # 2026-11-22: いちばん上のダッシュボード
    # あなたが決めること
    w('<section class="card decide"><h2>あなたが決めること</h2>'
      + (f"<p>{e(decide)}</p>" if decide else "<p>なし (読むだけで大丈夫です)</p>") + "</section>")
    # ひとことで言うと
    w(f'<section class="card"><h2>ひとことで言うと</h2><p class="lead">{e(headline(PP, C, phase))}</p>')
    w('<details><summary>この年報の見かた</summary><ol>'
      "<li>この村は、AI の村人が、人の歴史と同じように技術やくらしのしくみを生み出すかを試す村です。</li>"
      "<li>フェーズごとに、歴史で起きたことを目標 (条件) にしています。</li>"
      "<li>見るのは 3 つ: ① 条件の棒が進んだか ② 村が無事か (人数・食べ物) ③ 何かおかしなことがないか。</li></ol></details></section>")
    w(f'<section class="card"><h2>この年報について</h2><div class="sub">フェーズ {e(phase)}「{e(pname)}」<br>{e(yd(lo))} 〜 {e(yd(hi))} (通しの日 {lo}〜{hi})'
      + (f"<br>この 1 年に使ったトークン: {e(fmt_tokens(tokens))}" if tokens is not None else "")
      + (f"<br>村の人の呼び名: 「{e(yname)}」" if yname else "") + "</div></section>")
    if not PP["complete"]:
        w('<div class="card"><b>この年はまだ終わっていない</b> (記録のある季節だけで数えた)</div>')
    # ひとことで (箇条)
    w('<section class="card"><h2>今年の大事なこと</h2><ul>' + "".join(f"<li>{e(h)}</li>" for h in hs) + "</ul></section>")
    # 条件
    w(f'<section class="card"><h2>{e(phase)} の条件の進み</h2>')
    for b in C["bars"]:
        pct = 100 if b["done"] else min(100, round(100 * (b["value"] or 0) / b["goal"])) if b["goal"] else 0
        tag = f'<span class="ok-tag">届いた ({e(yd(b["done_day"]))})</span>' if b["done"] else f"{b['value']} / {b['goal']} {e(b['unit'])}"
        if b["done"]:
            tag = f'<span class="ok-tag">✓ 届いた</span> {b["value"]} {e(b["unit"])}'
        w(f'<div class="bar"><div class="t"><span>{e(b["label"])}</span><span>{tag}</span></div>'
          f'<div class="track"><div class="fill{" ok" if b["done"] else ""}" style="width:{max(pct, 1)}%"></div></div>'
          f'<div class="note">{e(b["note"])}' + (f"。届いた日: {e(yd(b['done_day']))}" if b["done"] else "") + "</div></div>")
    if C["fs"]:
        w('<div class="note">小さな目盛り (F):</div><div class="fs">'
          + "".join(f'<span class="{"on" if d is not None else ""}">{"✓ " if d is not None else ""}{e(k)} {e(v)}</span>' for k, v, d in C["fs"]) + "</div>")
    pl = path_line(C, y)
    if C.get("g15"):
        w('<p style="margin:10px 0 2px"><b>水の作業場と燃える石 (この年)</b></p><ul class="note">' + "".join(f"<li>{e(x)}</li>" for x in C["g15"]) + "</ul>")
    if C.get("newcomer"):
        w('<p style="margin:10px 0 2px"><b>作る側が入れた人 (この年に選んだこと・写った家)</b></p><ul class="note">' + "".join(f"<li>{e(x)}</li>" for x in C["newcomer"]) + "</ul>")
    if C.get("push"):
        w('<p style="margin:10px 0 2px"><b>作る側の反実仮想の後押し (村の人の選んだことではない)</b></p><ul class="note">' + "".join(f"<li>{e(x)}</li>" for x in C["push"]) + "</ul>")
    if C.get("after"):
        w('<p style="margin:10px 0 2px"><b>後押しなしの確かめ (作る側の後押しを止めて、村の人だけで回した年)</b></p><ul class="note">' + "".join(f"<li>{e(x)}</li>" for x in C["after"]) + "</ul>")
    if C.get("s3"):
        w('<p style="margin:10px 0 2px"><b>Society 3.0 (案 A): 村の人が見て・選んで・続ける仕事</b></p><ul class="note">' + "".join(f"<li>{e(x)}</li>" for x in C["s3"]) + "</ul>")
    if C.get("s4"):
        w('<p style="margin:10px 0 2px"><b>Society 3.0 フェーズ 2 (分業と町): 町の家・掘り場・川下の町の市</b></p><ul class="note">' + "".join(f"<li>{e(x)}</li>" for x in C["s4"]) + "</ul>")
    if C.get("i4"):  # 2026-11-21: Society 4.0 フェーズ 1 (読み書きと知らせ板)
        q = C["i4"]
        w('<p style="margin:10px 0 2px"><b>Society 3.0 フェーズ 3 (読み書きと知らせ板): 字で書いたことが、会わない人にも同じ形で届くか</b></p>')
        w('<ul class="note">' + "".join(f"<li>{e(x)}</li>" for x in q["head"]) + "</ul>")
        if q["rows"]:
            w('<table><tr><td>年</td><td>i1 読める大人 (25% 以上)</td><td>i2 知らせ (6 枚・4 家以上)</td><td>i3 字の仕事 (4% 以上)</td><td>i4 暮らしを守る</td><td>教えた</td><td>読めるようになった</td></tr>')
            for r in q["rows"]:
                ok = lambda b: "○" if b else "×"  # noqa: E731
                w(f"<tr><td>{r['year']}</td><td>{ok(r['i1_like'])} {r['readers']}/{r['adults']} ({round(r['i1_share'] * 100, 1)}%)</td>"
                  f"<td>{ok(r['i2_like'])} {r['notes']} 枚 ({r['note_houses']} 家)・使った {r['used']}</td><td>{ok(r['i3_like'])} {round(r['i3_share'] * 100, 2)}%</td>"
                  f"<td>{ok(r['i4_ok'])} ききん {r['famine']}・蓄え {r['store_min']} 日分・人 {r['pop']}</td>"
                  f"<td>{r['teach_days']} 人日 (子 {r['kids_taught']} 人)</td><td>{r['new_readers']} (子 {r['kid_readers']})</td></tr>")
            w("</table>")
        t = q["taught"]
        w(f'<p class="note">この年に教えた日 {t.get("days", 0)} 人日・教わった子 {len(t.get("kids") or [])} 人 (のべ {t.get("kid_days", 0)} 日)・'
          f'字を習う大人の 2 日分 {t.get("adult_days", 0)} 日・いま習っている子 {q["learning"]} 人。'
          f'読めるようになった人: {e("・".join(q["new"][:20]) or "なし")}{" ほか" if len(q["new"]) > 20 else ""}。知らせの文を話・知識・掟で使った回 {q["used"].get("n", 0)}</p>')
        if q["notes"]:
            w('<p style="margin:6px 0 2px"><b>この年の知らせ</b></p><ul class="note">'
              + "".join(f"<li>{e(x['season'])} {e(x['house'])} ({e(x['by'])}。書いたのは {e(x['writer'])}): 「{e(x['text'])}」</li>" for x in q["notes"]) + "</ul>")
        else:
            w('<p class="note">この年の知らせ: なし</p>')
    if C.get("p4"):  # 2026-11-21: Society 3.0 フェーズ 4 (頼み書きと町)
        p4_html(C["p4"], w)
    if C.get("t5"):  # 2026-11-22: Society 3.0 フェーズ 5 (川下の町と鉄の道具)
        t5_html(C["t5"], w)
    if C.get("d1"):  # 2026-11-22: 人口の決まりの直し 1 (案 A)
        d1_html(C["d1"], w)
    if C.get("branches"):
        w('<p style="margin:10px 0 2px"><b>反実仮想の枝 (写しを 2 本回して、良いほうを本物の村の続きにした)</b></p><ul class="note">' + "".join(f"<li>{e(x)}</li>" for x in C["branches"]) + "</ul>")
    if C.get("g14"):
        w('<p style="margin:10px 0 2px"><b>町と市と仲間 (この年)</b></p><ul class="note">' + "".join(f"<li>{e(x)}</li>" for x in C["g14"]) + "</ul>")
    if C.get("g13"):
        w('<p style="margin:10px 0 2px"><b>水と畑と務め (この年)</b></p><ul class="note">' + "".join(f"<li>{e(x)}</li>" for x in C["g13"]) + "</ul>")
    if C.get("g12"):
        w('<p style="margin:10px 0 2px"><b>倉と約束と帳 (この年)</b></p><ul class="note">' + "".join(f"<li>{e(x)}</li>" for x in C["g12"]) + "</ul>")
    if C.get("g11"):
        w('<p style="margin:10px 0 2px"><b>印のかたまりと市 (この年)</b></p><ul class="note">' + "".join(f"<li>{e(x)}</li>" for x in C["g11"]) + "</ul>")
    for x in C["extra"] + ([pl] if pl else []):
        w(f'<p class="note">{e(x)}</p>')
    w("</section>")
    # 人と暮らし
    S, E = PP["start"] or {}, PP["end"] or {}
    w('<section class="card"><h2>人と暮らし</h2><table>')
    w(f"<tr><td>人数 (年のはじめ → 終わり)</td><td>{S.get('population', '?')} → <b>{E.get('population', '?')}</b> 人</td></tr>")
    w(f"<tr><td>　大人</td><td>{S.get('adults', '?')} → {E.get('adults', '?')} 人</td></tr>")
    w(f"<tr><td>　子ども</td><td>{S.get('children', '?')} → {E.get('children', '?')} 人</td></tr>")
    w(f"<tr><td>生まれた子</td><td>{len(PP['births'])} 人</td></tr>")
    w(f"<tr><td>よそから加わった人 / 村を出た人</td><td>{len(PP['joined'])} 人 / {len(PP['left'])} 人</td></tr>")
    w(f"<tr><td>刈り入れ (草の種)</td><td>{PP['harvest']:,.0f} つかみ</td></tr>")
    st_end = (E.get("store") or {}).get("草の種")
    w(f"<tr><td>年の終わりの村の蓄え</td><td>{(st_end or 0):,.0f} つかみ<br><span class='note'>いまの人数で {E.get('store_days', '?')} 日分</span></td></tr>")
    w(f"<tr><td>ヤギ (年の終わり)</td><td>{(E.get('goats') or {}).get('count', '?')} 頭</td></tr></table>")
    if PP["deaths"]:
        w(f'<p style="margin:10px 0 2px"><b>亡くなった人 ({len(PP["deaths"])} 人)</b></p><ul>'
          + "".join(f"<li>{e(d['name'])} ({d['age']} 歳) — {e(DEATH_WORD.get(d['cause'], '亡くなった'))}"
                    f"<span class='note'> {e(yd(d['day']))}</span></li>" for d in sorted(PP["deaths"], key=lambda d: d["day"] or 0)) + "</ul>")
    else:
        w("<p>亡くなった人はいなかった。</p>")
    hist = pop_history(D, y)
    w(f'<p style="margin:12px 0 0"><b>人数のうつりかわり ({hist[0]["year"] if hist else y}〜{y}年の終わり)</b></p>'
      f'<div class="legend"><i style="background:{S1}"></i>大人<i style="background:{S2}"></i>子ども</div>' + svg_pop(hist))
    w('<p style="margin:12px 0 0"><b>この年の食べ物: 季節の終わりの蓄え</b> <span class="note">(いまの人数で何日分)</span></p>' + svg_store(PP["rows"]))
    w("</section>")
    if C.get("office"):  # 2026-11-28 記録と案の係 (写しの村で g7.office があるときだけ。本物の村の年報は前と同じ)
        office_html(C["office"], w)
    # 起きたこと
    w('<section class="card ev"><h2>起きたこと</h2>')
    if ev:
        w("<ul>" + "".join(f'<li><span class="d">{e(d)}</span>{e(t)}</li>' for d, t in ev) + "</ul>")
        if ev_total > len(ev):
            w(f'<p class="note">ほかに {ev_total - len(ev)} 件 (小さいものは省いた)</p>')
    else:
        w("<p>大きな出来事はなかった。</p>")
    if pr:
        w(f'<p class="note">掟の案が {len(pr)} つ出た (決まったのは {len(ad)} つ)。</p>')
    w("</section>")
    # テクノロジー
    w('<section class="card"><h2>テクノロジー</h2>')
    if T is None:
        w('<p class="note">(この年報では作らなかった)</p>')
    else:
        items = [f"<li><b>{e(n)}</b> (大きな技術)</li>" for _, n in T["techs"]]
        items += [f"<li><b>{e(n)}</b> — {e(clean(d, 50))}</li>" for _, n, d in T["nodes"]]
        items += [f"<li>はじめての{e(c)}: 「{e(n)}」 — {e(t)}</li>" for _, c, n, t in T["firsts"]]
        items += [f"<li>創発 ({e(k)}): {e(n)} — {e(clean(wh, 60))}</li>" for _, n, k, wh in T["emerged"]]
        w(("<ul>" + "".join(items) + "</ul>") if items else "<p>この年に新しく届いた技術はなかった。</p>")
        w(f'<p class="note">テクノロジーツリーで届いた要素: ぜんぶで {T["total"][0]} / {T["total"][1]}</p>')
    w("</section>")
    # 次の年に見ること
    w('<section class="card"><h2>次の年に見ること</h2><ul>' + "".join(f"<li>{e(x)}</li>" for x in nl) + "</ul></section>")
    w(f'<div class="foot">作った日: 記録の {e(yd(st["day"]))} まで。tools/year_report.py</div></main></body></html>')
    return "\n".join(H)


def main(argv=None):
    ap = argparse.ArgumentParser(description="川辺の村の年報 (1 枚の HTML)")
    ap.add_argument("--data", default=os.path.join(SOC, "data"))
    ap.add_argument("--year", type=int, required=True)
    ap.add_argument("--tokens", type=int)
    ap.add_argument("--decide")
    ap.add_argument("--no-tech", action="store_true")
    ap.add_argument("--out", required=True)
    # 2026-11-17 (G15 の反実仮想。本人の言葉「複数のシナリオをサブエージェントで一斉に回し良い結果を進める」): 回した写し (枝) のくらべと、選んだわけ。1 行 1 項目の文字のファイル。なければ前と同じ
    ap.add_argument("--branches")
    # 2026-11-24 解説の係: reports/explain/year<年>.json (tools/explainer_workflow.js が出す) があれば、ダッシュボードに図の見かた・案内役の吹き出し・
    # その年の大事なこと 3 つを足す。読むのは本物の村の data のときだけ (--explain でファイルを渡せば、それを使う)。なければ前と同じ
    ap.add_argument("--explain")
    ap.add_argument("--no-explain", action="store_true")
    a = ap.parse_args(argv)
    out = os.path.realpath(a.out)
    if out == PROTECTED or out.startswith(PROTECTED + os.sep):
        sys.exit("sim/society/data/ の下には書かない (--out を変える)")
    y = a.year
    # テクノロジーの節を先に作る (埋めてある中身がないときの btt.build は大きいので、年報の state を読む前に済ませて手放す)
    T = None if a.no_tech else tech_part(a.data, y)
    D = load(a.data, y)
    if not a.no_explain:
        if a.explain:
            D["explain"] = json.loads(Path(a.explain).read_text(encoding="utf-8"))
        elif os.path.realpath(str(a.data)) == PROTECTED:
            import explain_data as XD
            D["explain"] = XD.load_explain(y)
    if y * YEAR > D["state"]["day"]:
        sys.exit(f"{y}年はまだ始まっていない (いまは {yd(D['state']['day'])})")
    PP = people_part(D, y)
    phase = phase_of_year(D, y)
    C = conditions(D, y, phase)
    if a.branches:
        C["branches"] = [x.strip() for x in Path(a.branches).read_text(encoding="utf-8").splitlines() if x.strip()]
    q = office_part(D["state"], y)  # 記録と案の係 (g7.office がなければ None で、年報は前と同じ)
    if q:
        C["office"] = q
    ev, n = pick_events(D, y)
    page = render(y, D, PP, C, ev, n, T, a.tokens, a.decide)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(page, encoding="utf-8")
    print(f"{out} を書いた ({y}年・{phase}・{len(page) // 1024} KB)")


if __name__ == "__main__":
    main()
