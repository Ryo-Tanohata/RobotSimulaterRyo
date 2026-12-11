#!/usr/bin/env python3
"""性格・MBTI 風の仮ラベル・星座 (10 日区切りの仮)・生まれた季節と、寿命・子の数・日々の動きの関係を見る (読むだけ。村のデータは変えない)。

使い方: python3.13 tools/trait_analysis.py --data sim/society/data --out docs/society_phase/trait_analysis
  --data: 村のデータ (records/ と state.json がある所)。出力: <out>.md と <out>.json

決まり:
- 性格は村の人の 4 つの数 (協力・大胆・好奇心・社交。0〜1)。MBTI は村にない。「MBTI 風」は 4 つを中央値で High/Low に分けた仮ラベル (社交 High=E・好奇心 High=N・協力 High=F・大胆 High=P)。本物の MBTI ではない。
- 星座は村にない。村の 1 年は 120 日なので、生まれた日 % 120 を 10 日ずつ 12 区切り (仮の星座 1〜12) にしただけ。生まれた季節は 30 日ずつ 4 区切り。
- 寿命は、村で生まれて (born_day_exact)、完全に追えた世代 (生まれが 95 年前より前) の、亡くなった人の age_at_death。村を出た人・生きている人は入れない。
- 時代でちがうので、寿命は「生まれた 10 年ごとの平均からのずれ」(z 値) でも見る。
- 検定は並べかえ検定 (乱数の種は固定)。比べた数が多いので、p < 0.001 くらいでなければ「偶然かもしれない」と読む。
"""
import argparse, json, math, collections, os, sys
import numpy as np

YEAR = 120
RNG = np.random.default_rng(7)
TRAITS = ["協力", "大胆", "好奇心", "社交"]
LETTER = {"社交": ("E", "I"), "好奇心": ("N", "S"), "協力": ("F", "T"), "大胆": ("P", "J")}


def spearman(x, y):
    rx = np.argsort(np.argsort(x)); ry = np.argsort(np.argsort(y))
    if rx.std() == 0 or ry.std() == 0:
        return float("nan")
    return float(np.corrcoef(rx, ry)[0, 1])


def perm_corr_p(x, y, n=2000):
    r = spearman(x, y)
    if math.isnan(r):
        return r, float("nan")
    cnt = 0
    ry = np.argsort(np.argsort(y)).astype(float)
    rx = np.argsort(np.argsort(x)).astype(float)
    for _ in range(n):
        if abs(np.corrcoef(rx, RNG.permutation(ry))[0, 1]) >= abs(r):
            cnt += 1
    return r, (cnt + 1) / (n + 1)


def group_test(labels, y, n=2000):
    """群ごとの平均のちらばり (分散) を、ラベルをならべかえて比べる。返り値: 群ごと (人数, 平均), p"""
    labels = np.asarray(labels); y = np.asarray(y, float)
    keys = sorted(set(labels.tolist()))
    def stat(lab):
        ms = [y[lab == k].mean() for k in keys if (lab == k).sum() > 0]
        return float(np.var(ms))
    obs = stat(labels)
    cnt = sum(1 for _ in range(n) if stat(RNG.permutation(labels)) >= obs)
    rows = [(k, int((labels == k).sum()), float(y[labels == k].mean())) for k in keys]
    return rows, (cnt + 1) / (n + 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    D = a.data
    state = json.load(open(os.path.join(D, "state.json"), encoding="utf-8"))
    rec = json.load(open(os.path.join(D, "records", "people.json"), encoding="utf-8"))
    sp = state["people"]
    assert len(sp) == len(rec), (len(sp), len(rec))
    bad = sum(1 for s, r in zip(sp, rec) if s["name"] != r["name"])
    assert bad == 0, f"名前が合わない {bad}"
    last = state["day"]
    cutoff = last - 95 * YEAR  # この日より前に生まれた人は、ほぼ生き終わっている
    ids = {r["id"]: i for i, r in enumerate(rec)}
    n_child = collections.Counter()
    for r in rec:
        for pid in (r.get("parent_ids") or []):
            n_child[pid] += 1
        if not r.get("parent_ids") and r.get("mother_id"):
            n_child[r["mother_id"]] += 1

    rows = []
    for s, r in zip(sp, rec):
        pe = s["personality"]
        rows.append(dict(id=r["id"], sex=r["sex"], born=r["born_day"], exact=r["born_day_exact"], status=r["status"],
                         age=r.get("age_at_death"), left=r.get("left_day"), children=n_child.get(r["id"], 0),
                         **{t: pe[t] for t in TRAITS}))
    med = {t: float(np.median([x[t] for x in rows])) for t in TRAITS}
    for x in rows:
        x["mbti"] = "".join(LETTER[t][0] if x[t] >= med[t] else LETTER[t][1] for t in ["社交", "好奇心", "協力", "大胆"])
        x["zodiac"] = int(x["born"] % YEAR // 10) + 1 if x["born"] >= 0 else None
        x["season"] = int(x["born"] % YEAR // 30) + 1 if x["born"] >= 0 else None

    out = {"day": last, "people": len(rows), "median": med, "cutoff_born_day": cutoff}
    # --- 寿命 ---
    life = [x for x in rows if x["exact"] and x["born"] >= 0 and x["born"] <= cutoff and x["status"] == "亡くなった" and x["age"] is not None]
    out["lifespan_n"] = len(life)
    # 生まれた 10 年ごとの平均・ばらつきで z 値
    dec = collections.defaultdict(list)
    for x in life:
        dec[x["born"] // (10 * YEAR)].append(x["age"])
    for x in life:
        v = np.array(dec[x["born"] // (10 * YEAR)], float)
        x["z"] = (x["age"] - v.mean()) / (v.std() or 1.0)
    out["lifespan_mean"] = float(np.mean([x["age"] for x in life]))
    out["by_decade"] = {int(k): (len(v), float(np.mean(v))) for k, v in sorted(dec.items())}
    ages = np.array([x["age"] for x in life], float); z = np.array([x["z"] for x in life])
    # 15 歳まで生きた人だけ (子ども時代の死をのぞく)
    adult = [x for x in life if x["age"] >= 15]
    za = np.array([x["z"] for x in adult])
    res = {}
    for t in TRAITS:
        v = np.array([x[t] for x in life])
        r1, p1 = perm_corr_p(v, z)
        va = np.array([x[t] for x in adult]); r2, p2 = perm_corr_p(va, za)
        res[t] = dict(r_all=r1, p_all=p1, r_adult=r2, p_adult=p2)
    out["lifespan_trait_corr"] = res
    out["lifespan_groups"] = {}
    for key in ["mbti", "season", "sex"]:
        lab = [str(x[key]) for x in life]
        g, p = group_test(lab, z)
        ga, pa = group_test([str(x[key]) for x in adult], za)
        out["lifespan_groups"][key] = dict(all=dict(rows=g, p=p), adult=dict(rows=ga, p=pa))
    ib = {}
    for sn in (1, 2, 3, 4):
        g = [x for x in life if x["season"] == sn]
        ib[sn] = dict(n=len(g), die0=sum(1 for x in g if x["age"] < 1) / len(g), die15=sum(1 for x in g if x["age"] < 15) / len(g), mean_age=float(np.mean([x["age"] for x in g])))
    out["season_mortality"] = ib
    births = collections.Counter(x["born"] % YEAR for x in life)
    out["birth_days_of_year"] = {int(k): int(v) for k, v in sorted(births.items())}
    # --- 子の数: 45 歳まで生きた女性・男性 (生き終えた世代) ---
    fert = [x for x in life if x["age"] >= 45 and x["sex"] == "女"]  # 子は母の記録だけがある (父はなし)。女性だけ
    out["children_n"] = len(fert)
    out["children_mean"] = float(np.mean([x["children"] for x in fert])) if fert else None
    ch = np.array([x["children"] for x in fert], float)
    cres = {}
    for t in TRAITS:
        r, p = perm_corr_p(np.array([x[t] for x in fert]), ch)
        cres[t] = dict(r=r, p=p)
    out["children_trait_corr"] = cres
    out["children_groups"] = {}
    for key in ["mbti", "season"]:
        g, p = group_test([str(x[key]) for x in fert], ch)
        out["children_groups"][key] = dict(rows=g, p=p)
    # --- 日々の動き: season_person の days_by_activity を人ごとに足す ---
    sdir = os.path.join(D, "records", "season_person")
    act = collections.defaultdict(lambda: collections.Counter())
    for fn in sorted(os.listdir(sdir)):
        with open(os.path.join(sdir, fn), encoding="utf-8") as f:
            for line in f:
                try:
                    d = json.loads(line)
                except Exception:
                    continue
                if d.get("child"):
                    continue
                for k, v in (d.get("days_by_activity") or {}).items():
                    act[d["person_id"]][k] += v
    tot = collections.Counter()
    for c in act.values():
        tot.update(c)
    top = [k for k, _ in tot.most_common(8)]
    out["activities_top"] = {k: int(tot[k]) for k in top}
    adults = [x for x in rows if x["id"] in act and sum(act[x["id"]].values()) >= 360]
    out["activity_n"] = len(adults)
    ares = {}
    for k in top:
        share = np.array([act[x["id"]][k] / sum(act[x["id"]].values()) for x in adults])
        ares[k] = {}
        for t in TRAITS:
            r, p = perm_corr_p(np.array([x[t] for x in adults]), share, n=500)
            ares[k][t] = dict(r=r, p=p)
    out["activity_trait_corr"] = ares
    mb = [x["mbti"] for x in adults]
    out["activity_mbti_top"] = {}
    for k in top[:5]:
        g, p = group_test(mb, np.array([act[x["id"]][k] / sum(act[x["id"]].values()) for x in adults]), n=500)
        out["activity_mbti_top"][k] = dict(p=p, best=max(g, key=lambda r: r[2]), worst=min(g, key=lambda r: r[2]))
    json.dump(out, open(a.out + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
    write_md(out, a.out + ".md")
    print("done", out["lifespan_n"], out["children_n"], out["activity_n"])


def star(p):
    return "★★" if p < 0.001 else ("★" if p < 0.01 else "")


def write_md(o, path):
    L = []
    L.append(f"# 性格・仮の MBTI・仮の星座・生まれた季節と、寿命・子・日々の動き (本物の村 {o['day']} 日目まで)\n")
    L.append("読むだけの分析です (村のデータは変えていません)。村に MBTI も星座もありません。**仮のラベル**です。\n")
    L.append("- 性格 = 村の人が持つ 4 つの数 (協力・大胆・好奇心・社交。0〜1)。MBTI 風 = 4 つを中央値で分けた仮ラベル (社交 High=E / Low=I・好奇心 High=N / Low=S・協力 High=F / Low=T・大胆 High=P / Low=J)。")
    L.append("- 仮の星座 = 生まれた日 % 120 (村の 1 年 = 120 日) を 10 日ずつ 12 区切り。生まれた季節 = 30 日ずつ 4 区切り (1 が年のはじめの季節)。")
    L.append("- 寿命: 村で生まれ、完全に追えた世代 (生まれが 95 年前より前) の、亡くなった人。時代でちがうので、生まれた 10 年ごとの平均からのずれ (z 値。+なら同じ世代より長生き) で比べる。")
    L.append("- 検定は並べかえ検定。比べた数が多いので、★ (p<0.01)・★★ (p<0.001) のものだけ、偶然でないかもしれないと読む。\n")
    L.append(f"人 {o['people']}・寿命の人数 {o['lifespan_n']}・平均寿命 {o['lifespan_mean']:.1f} 歳。性格の中央値: " + "・".join(f"{k} {v:.2f}" for k, v in o["median"].items()) + "\n")
    L.append("## 1. 寿命 (z 値)\n")
    L.append("### 性格の数と寿命 (順位相関 r。全員 / 15 歳まで生きた人)\n")
    L.append("| 性格 | r (全員) | p | r (15 歳〜) | p |\n|---|---|---|---|---|")
    for t, v in o["lifespan_trait_corr"].items():
        L.append(f"| {t} | {v['r_all']:+.3f} | {v['p_all']:.3f}{star(v['p_all'])} | {v['r_adult']:+.3f} | {v['p_adult']:.3f}{star(v['p_adult'])} |")
    L.append("")
    names = {"mbti": "MBTI 風 (16 通り)", "season": "生まれた季節 = 仮の星座 (4 つだけ)", "sex": "男女"}
    L.append("**注意**: 寿命の人たちは、ほとんどが季節の終わりの日 (生まれた日 % 120 が 29・59・89・119) に生まれている (人数: " + "・".join(f"{k}日={v}" for k, v in sorted(o["birth_days_of_year"].items(), key=lambda kv: -kv[1])[:6]) + " ...)。なので 12 区切りの仮の星座は、4 つの季節と同じ (3・6・9・12 番目だけに人がいる)。星座は季節と分けて見られない。\n")
    for key, v in o["lifespan_groups"].items():
        L.append(f"### {names[key]} (平均 z。全員 p={v['all']['p']:.3f}{star(v['all']['p'])}・15 歳〜 p={v['adult']['p']:.3f}{star(v['adult']['p'])})\n")
        L.append("| 区分 | 人数 | 平均 z (全員) |\n|---|---|---|")
        for k, n, m in v["all"]["rows"]:
            L.append(f"| {k} | {n} | {m:+.3f} |")
        L.append("")
    L.append("### 生まれた季節ごとの死ぬ年齢 (寿命の人の中で)\n")
    L.append("| 季節 | 人数 | 0 歳で死んだ割合 | 15 歳までに死んだ割合 | 平均寿命 |\n|---|---|---|---|---|")
    for k, v in o["season_mortality"].items():
        L.append(f"| {k} | {v['n']} | {v['die0']*100:.1f}% | {v['die15']*100:.1f}% | {v['mean_age']:.1f} |")
    L.append("")
    L.append(f"## 2. 子の数 (45 歳まで生きた女性 {o['children_n']} 人。平均 {o['children_mean']:.2f} 人。子は母の記録だけがあり、男性は数えられない)\n")
    L.append("| 性格 | r | p |\n|---|---|---|")
    for t, v in o["children_trait_corr"].items():
        L.append(f"| {t} | {v['r']:+.3f} | {v['p']:.3f}{star(v['p'])} |")
    L.append("")
    for key, v in o["children_groups"].items():
        L.append(f"### {names[key]} (平均の子の数。p={v['p']:.3f}{star(v['p'])})\n")
        L.append("| 区分 | 人数 | 平均 |\n|---|---|---|")
        for k, n, m in v["rows"]:
            L.append(f"| {k} | {n} | {m:.2f} |")
        L.append("")
    L.append(f"## 3. 日々の動き (大人で 360 人日以上の {o['activity_n']} 人。動きごとの割合と性格の順位相関)\n")
    L.append("多い動き: " + "・".join(f"{k} {v}" for k, v in o["activities_top"].items()) + "\n")
    L.append("| 動き | " + " | ".join(TRAITS) + " |\n|---|" + "---|" * len(TRAITS))
    for k, v in o["activity_trait_corr"].items():
        L.append(f"| {k} | " + " | ".join(f"{v[t]['r']:+.2f}{star(v[t]['p'])}" for t in TRAITS) + " |")
    L.append("")
    L.append("### MBTI 風で割合がいちばん高い群・低い群 (多い動き 5 つ)\n")
    L.append("| 動き | p | いちばん高い群 | いちばん低い群 |\n|---|---|---|---|")
    for k, v in o["activity_mbti_top"].items():
        L.append(f"| {k} | {v['p']:.3f}{star(v['p'])} | {v['best'][0]} ({v['best'][2]:.3f}・{v['best'][1]} 人) | {v['worst'][0]} ({v['worst'][2]:.3f}・{v['worst'][1]} 人) |")
    open(path, "w", encoding="utf-8").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
