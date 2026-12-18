"""村の評価シート (試作): 自治体の「事務事業評価シート」(村上市の様式) の 5 つの節に、村の記録を当てはめる。
数字は step.py status の D1/S3/S4/I4/T5/語り の行から読む (見える 3 年ぶん)。評価の点は、下の式で数字から決める (AI の気分ではない)。
使い方: SOC_DATA=<村のデータ> python3.13 sim/society/tools/build_village_sheet.py [出力ファイル]
出力はコピー村 (P0) の数字を含むので、公開リポジトリには入れない (.gitignore)。"""
import os, re, subprocess, sys, html, pathlib
R = pathlib.Path(__file__).resolve().parent.parent
E = html.escape
txt = subprocess.run(["python3.13", str(R/"step.py"), "status"], capture_output=True, text=True, env={**os.environ, "PYTHONUTF8": "1"}).stdout
Y = {}
for ln in txt.splitlines():
    m = re.match(r"(D1|S3|S4|I4|T5|P4) / (\d+)年: (.*)", ln)
    if m: Y.setdefault(int(m.group(2)), {})[m.group(1)] = m.group(3)
yrs = sorted(Y)
def g(y, k, pat, cast=float, default=None):
    m = re.search(pat, Y[y].get(k, ""))
    return cast(m.group(1).replace(",", "")) if m else default
bard = re.search(r"語り / (.*)", txt); bard = bard.group(1) if bard else ""
rows = {}
for y in yrs:
    d = {}
    d["人"] = g(y, "D1", r"人 (\d+) \(", int); d["大人"] = g(y, "D1", r"大人 (\d+)", int)
    d["生"] = g(y, "D1", r"生まれた (\d+)", int); d["死"] = g(y, "D1", r"亡くなった (\d+)", int)
    d["蓄え"] = g(y, "D1", r"年の終わり (\d+) 日分", int); d["饉"] = g(y, "D1", r"ききん (\d+)", int)
    d["寿命"] = g(y, "D1", r"d1 平均寿命 ([\d.]+)"); d["増"] = g(y, "D1", r"自然増加 (-?[\d.]+)%"); d["出生"] = g(y, "D1", r"合計特殊出生率 ([\d.]+)")
    d["畑"] = g(y, "D1", r"畑仕事 ([\d.]+)%"); d["非食"] = g(y, "D1", r"食べ物でない仕事 ([\d.]+)%"); d["水"] = g(y, "D1", r"水の道 (\d+) 人日", int)
    d["丸"] = len(re.findall(r"d\d ?[^ ]* ?[^ ]* ?○", Y[y].get("D1", ""))) if False else None
    s = Y[y].get("D1", ""); marks = re.findall(r"\b(d[1-5])[^○×]*?(○|×)", s)
    d["d"] = {k: v for k, v in marks}; d["丸"] = sum(1 for v in d["d"].values() if v == "○")
    d["働"] = g(y, "S4", r"/(\d+) 人日", int); d["知"] = g(y, "I4", r"知らせ (\d+) 枚", int); d["読"] = g(y, "I4", r"読める大人 \d+/\d+ \(([\d.]+)%\)")
    d["町"] = g(y, "T5", r"果たした町の頼み (\d+)", int); d["板"] = g(y, "S3", r"板 ひいた (\d+)", int)
    rows[y] = d
def pt(v, cuts):  # cuts: 5,4,3,2 点のしきい値 (大きいほど良い)
    for p, c in zip((5, 4, 3, 2), cuts):
        if v >= c: return p
    return 1
def score(y):
    d = rows[y]; s = {}
    s["達成度"] = (pt(d["丸"], (5, 4, 3, 2)), f"村の決まり d1〜d5 のうち ○ が {d['丸']} 個")
    p = rows.get(y-1)
    if p: r = d["蓄え"]/p["蓄え"]-1; s["貢献度"] = (pt(r, (0, -0.05, -0.10, -0.20)), f"蓄えの前年比 {r*100:+.1f}%")
    else: s["貢献度"] = (None, "前の年の数字がない")
    k = d["蓄え"]/200; s["余裕"] = (pt(k, (3, 2, 1.5, 1)), f"蓄え {d['蓄え']} 日分は、基準 200 日の {k:.1f} 倍")
    vals = [v[0] for v in s.values() if v[0]]; a = sum(vals)/len(vals)
    s["総合"] = ("A" if a >= 4.5 else "B" if a >= 3.5 else "C" if a >= 2.5 else "D", f"点の平均 {a:.2f}")
    return s
S = {y: score(y) for y in yrs}
last = yrs[-1]; trend = [rows[y]["蓄え"] for y in yrs]
down = all(trend[i] > trend[i+1] for i in range(len(trend)-1))
if S[last]["総合"][0] == "A": way, why = "継続", "決まりの ○ がそろい、蓄えにも余裕がある。" + ("ただし蓄えが毎年減っているので、減り方を見守る。" if down else "")
elif S[last]["総合"][0] == "B": way, why = "継続 (条件つき)", "大きな問題はないが、進め方の見直しが要る。"
else: way, why = "再構築", "点が低い。やり方の見直しが要る。"
def th(): return "".join(f"<th>{y}年</th>" for y in yrs)
def tr(name, key, fmt="{}", unit="", target=""):
    return f"<tr><td>{name}</td><td>{target}</td>" + "".join(f"<td>{fmt.format(rows[y][key]) if rows[y][key] is not None else '—'}{unit}</td>" for y in yrs) + "</tr>"
def dcell(y, k): return rows[y]["d"].get(k, "—")
sc = "".join(f"<tr><td>{n}</td>" + "".join(f"<td>{S[y][n][0] if S[y][n][0] else '—'}<br><small>{E(S[y][n][1])}</small></td>" for y in yrs) + "</tr>" for n in ("達成度", "貢献度", "余裕", "総合"))
page = f'''<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>村の評価シート (試作)</title><style>
body{{font-family:system-ui,"Noto Sans JP",sans-serif;background:#edf1ec;color:#1d2520;margin:0;padding:12px;line-height:1.6}}
.w{{max-width:900px;margin:0 auto;background:#fbfcfa;border:1px solid #cdd7ce;border-radius:10px;padding:16px}}
h1{{font-size:20px;margin:0 0 4px}} h2{{border-left:5px solid #5f8a6a;padding-left:8px;font-size:16px;margin-top:22px}}
table{{width:100%;border-collapse:collapse;font-size:13px;margin:6px 0}} th,td{{border:1px solid #cdd7ce;padding:4px 6px;text-align:left;vertical-align:top}} th{{background:#e3ebe4}}
small{{color:#5a675e}} .note{{font-size:13px;color:#5a675e}} .big{{font-size:28px;font-weight:700}}
</style><body><div class="w">
<h1>村の評価シート (試作)</h1><p class="note">自治体の「事務事業評価シート」(村上市の様式の 5 つの節) に、コピー村 P0 の記録を当てはめた試作です。評価の点は下の式で数字から決めています。村は実在せず、AI がつくった「シミュレーションの村」です。見える年は {yrs[0]}〜{yrs[-1]}年 (3 年ぶん)。</p>
<h2>1 事業の概要</h2><table>
<tr><th>名称</th><td>川辺の村 (コピー村 P0) の暮らしの維持</td></tr>
<tr><th>位置づけ</th><td>政策: 人が絶えず、飢えず、増えすぎない村 / 施策: 食と暮らし (畑・水の道・住まい・知らせ) / 事務事業: 毎年の仕事の配分</td></tr>
<tr><th>対象 (誰を)</th><td>村の人 {rows[last]["人"]} 人 (大人 {rows[last]["大人"]} 人)</td></tr>
<tr><th>目的 (どんな状態に)</th><td>寿命・出生・蓄えが、村の決まり d1〜d5 の範囲に入っていること。ききんが 0 であること。</td></tr>
<tr><th>手段</th><td>畑仕事 {rows[last]["畑"]}%・水の道 {rows[last]["水"]} 人日・食べ物でない仕事 {rows[last]["非食"]}% (数字は {last}年)。知らせ板 {rows[last]["知"]} 枚。川下の町の頼み {rows[last]["町"]} 件。</td></tr>
<tr><th>特記</th><td>吟遊詩人: {E(bard)}</td></tr></table>
<h2>2 実績</h2><p class="note">活動指標 (どれだけやったか)</p><table><tr><th>指標</th><th>目安</th>{th()}</tr>
{tr("畑仕事の割合","畑","{:.1f}","%")}{tr("食べ物でない仕事の割合","非食","{:.1f}","%")}{tr("水の道 (人日)","水","{:,}")}{tr("知らせ板 (枚)","知")}{tr("町の頼みを果たした","町")}{tr("板をひいた","板","{:,}")}</table>
<p class="note">成果指標 (どんな状態になったか)</p><table><tr><th>指標</th><th>目標 (d の範囲)</th>{th()}</tr>
{tr("人口","人","{:,}")}{tr("生まれた","生")}{tr("亡くなった","死")}{tr("平均寿命 d1","寿命","{:.1f}","歳","28.0〜40.0")}{tr("自然増加 d3","増","{:.2f}","%/年","d3 ○")}{tr("合計特殊出生率 d4","出生","{:.2f}","","3.5〜5.0")}{tr("蓄え 年の終わり d5","蓄え","{:,}","日分","200 日以上")}{tr("ききん","饉","{}","","0")}{tr("読める大人","読","{:.1f}","%")}
<tr><td>決まり d1〜d5</td><td>5 つとも ○</td>{"".join(f"<td>{rows[y]['丸']}/5 が ○ ({' '.join(k+v for k,v in rows[y]['d'].items())})</td>" for y in yrs)}</tr></table>
<h2>3 コスト</h2><table><tr><th>項目</th>{th()}</tr>
<tr><td>村全体で働いた日数 (人日)</td>{"".join(f"<td>{rows[y]['働']:,}</td>" for y in yrs)}</tr>
<tr><td>村人 1 人あたり (人日 ÷ 人口)</td>{"".join(f"<td>{rows[y]['働']/rows[y]['人']:.1f} 日</td>" for y in yrs)}</tr></table>
<p class="note">自治体の「人件費 (職員数 × 平均額)」にあたるのは、村では「働いた人日」です。お金のかわりに食料の蓄え (日分) を、年のはじめと終わりで見ます。</p>
<h2>4 評価 (数字から決める)</h2><table><tr><th>観点</th>{th()}</tr>{sc}</table>
<p class="note">式: 達成度 = d1〜d5 の ○ の数 (5→5点、4→4、3→3、2→2、それ以下→1)。貢献度 = 蓄えの前年比 (0% 以上→5、−5% 以内→4、−10%→3、−20%→2、それ以下→1)。余裕 = 蓄え ÷ 200 日 (3 倍以上→5、2 倍→4、1.5 倍→3、1 倍→2)。総合 = 点の平均 (4.5 以上 A、3.5 以上 B、2.5 以上 C、それ未満 D)。式は試作の案です。</p>
<p>{last}年の総合評価: <span class="big">{S[last]["総合"][0]}</span> ({E(S[last]["総合"][1])})</p>
<h2>5 今後の方向性</h2><table><tr><th>方向性</th><td>{way}</td></tr><tr><th>理由</th><td>{why}</td></tr>
<tr><th>見守る点</th><td>蓄え {'→'.join(str(t) for t in trend)} 日分 / 決まりで × が出た年: {", ".join(f"{y}年 ({' '.join(k for k,v in rows[y]['d'].items() if v=='×')})" for y in yrs if rows[y]['丸']<5) or "なし"}</td></tr></table>
</div></body></html>'''
out = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else R/"app/village_sheet.html"
out.write_text(page, encoding="utf-8"); print(out, len(page))
