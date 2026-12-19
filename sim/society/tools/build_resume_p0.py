"""P0 (コピー村) の個人の履歴書・職務経歴書と、村の評価シート・ダッシュボードとのつながりを 1 枚に。出力 app/resume_p0.html (P0 の数字を含むので公開リポジトリには入れない)。
使い方: SOC_DATA=sim/society/data_P0 python3.13 sim/society/tools/build_resume_p0.py 終わりの年 [名前 名前 ...]"""
import sys, html, pathlib, os, collections
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from p0_person_years import load, JOBS
R = pathlib.Path(__file__).resolve().parent.parent
E = html.escape
y1 = int(sys.argv[1]) if len(sys.argv) > 1 else 335
y0 = y1 - 4
Y, P, tot, bard, st = load(os.environ.get("SOC_DATA", R/"data_P0"), y0, y1)
names = sys.argv[2:] or [bard.get("name"), "オセ197", "キオ201"]
yrs = list(range(y0, y1 + 1))
import json as _j
_rf = os.environ.get("ROWS_JSON", "/tmp/rows_real.json")  # 村の人口 (build_village_sheet.py が書く)。なければ「—」
_pop = {int(k): v["人"] for k, v in _j.load(open(_rf, encoding="utf-8"))["rows"].items()} if os.path.exists(_rf) else {}
COL = {"畑仕事": "#5f8a6a", "水の道を掘る": "#2f6f8f", "水の作業場で働く": "#6a7fb0", "土器": "#b06a3b", "木から取る": "#9aa34a", "道具": "#8a6a4a", "燃える石を掘る": "#555", "住まい": "#c9a14a", "字を教える": "#a45a8a", "知らせを書く": "#7a5aa4", "頼み書き": "#5aa49a", "字を習う": "#c06060"}
import base64, io
FACE_DIR = pathlib.Path(os.environ.get("FACE_DIR", R/"refs_local/face_P0"))  # 3D モデルの顔 (<名前>.png)。なければ顔写真なし
def photo(n):
    f = FACE_DIR / f"{n}.png"
    if not f.exists(): return ""
    from PIL import Image
    im = Image.open(f).convert("RGB"); w, h = im.size
    im = im.crop((int(w * .08), int(h * .02), int(w * .92), int(h * .86))).resize((168, 176))
    b = io.BytesIO(); im.save(b, "JPEG", quality=88)
    return f'<img src="data:image/jpeg;base64,{base64.b64encode(b.getvalue()).decode()}" width="168" height="176" alt="{E(n)}の 3D モデルの顔" style="border-radius:6px;flex:none">'
def days(n, y): return {j: v for j, v in Y[y].get(n, {}).items() if j != "話す"}
def total_village(y): return sum(v for j, v in tot[y].items() if j != "話す")
def sheet(n):
    p = P[n]; born = p["born_day"] // 120; alive = p["alive"]
    rows = ""; cmp_ = ""
    for y in yrs:
        d = days(n, y); s = sum(d.values())
        top = "、".join(f"{j} {v} 日" for j, v in sorted(d.items(), key=lambda kv: -kv[1])[:3]) or "—"
        bar = "".join(f'<i style="width:{v/120*100:.1f}%;background:{COL.get(j, "#999")}" title="{j} {v} 日"></i>' for j, v in sorted(d.items(), key=lambda kv: -kv[1])) if s else ""
        age = y - born
        talk = Y[y].get(n, {}).get("話す", 0)
        story = sum(1 for e in (bard.get("log") or []) if e.get("day", 0) // 120 == y) if n == bard.get("name") else None
        extra = (f"語り {story} 回" if story is not None else (f"集まりで話した {talk} 回" if talk else ""))
        rows += f"<tr><td>{y}年</td><td>{age} 歳</td><td>{E(top)}</td><td><div class='bar'>{bar}</div></td><td>{s} 日</td><td>{extra or '—'}</td></tr>"
        share = "、".join(f"{j} {v/tot[y][j]*100:.2f}%" for j, v in sorted(d.items(), key=lambda kv: -kv[1])[:2] if tot[y].get(j)) or "—"
        cmp_ += f"<tr><td>{y}年</td><td>{s} 日</td><td>{(str(round(total_village(y)/_pop[y], 1)) + ' 日 (村の働いた日 ÷ 人口)') if y in _pop else '—'}</td><td>{E(share)}</td></tr>"
    role = "旅の語り手 (作る側が入れた人)" if n == bard.get("name") else "村の人"
    where = f"{born} 年に生まれた" if p.get("origin") == "生まれた" else f"{p.get('origin') or ''} (来た年 {born} 年ごろ)"
    return f'''<section class="sheet" id="{E(n)}"><h2>履歴書・職務経歴書 — {E(n)}</h2><div style="display:flex;gap:14px;align-items:flex-start;margin-top:8px">{photo(n)}<table class="k" style="flex:1;margin:0"><tr><th>氏名</th><td>{E(n)}</td><th>性別</th><td>{E(p["sex"])}</td></tr>
<tr><th>年れい</th><td>{p["age"]} 歳 ({"生きている" if alive else "亡くなった"})</td><th>出身</th><td>{E(where)}</td></tr>
<tr><th>家</th><td>{E(p.get("household") or "—")}</td><th>役目</th><td>{role}</td></tr></table></div>
<h3>職務経歴 (年ごとの仕事の日数)</h3><table><tr><th>年</th><th>年れい</th><th>おもな仕事</th><th>1 年 (120 日) の内わけ</th><th>働いた日</th><th>集まり・語り</th></tr>{rows}</table>
<h3>村全体との関わり (評価シートの「活動指標」「コスト」の元)</h3><table><tr><th>年</th><th>この人が働いた日</th><th>村人 1 人あたりの平均 (参考)</th><th>村全体のその仕事に占める割合</th></tr>{cmp_}</table></section>'''
rel = '''<section class="sheet"><h2>個人の履歴書と、村の評価シート・ダッシュボードのつながり</h2>
<p class="note">3 つは、同じ記録 (村の出来事) を、ちがう束ね方で見たものです。個人の履歴書を足し合わせると、評価シートの数字になり、ダッシュボードの図になります。</p>
<div class="flow"><div><b>① 毎日の出来事</b><br>「ムイ219 が畑で働いた」など。1 件 = 1 人の 1 日</div><span>→ 人ごと・年ごとに集める →</span><div><b>② 個人の履歴書</b><br>職務経歴 (年の仕事の日数)・役目</div><span>→ 村全体で足す →</span><div><b>③ 村の評価シート</b><br>活動指標・コスト・成果指標・評価 A〜D</div><span>→ 見せ方を選ぶ →</span><div><b>④ ダッシュボード</b><br>数字・目標の状態・サンキー図・折れ線・レーダー</div></div>
<table><tr><th>個人の履歴書の欄</th><th>村の評価シートの節</th><th>ダッシュボードの部品</th><th>自治体でいうと</th></tr>
<tr><td>氏名・生年・出身・家</td><td>1 概要「対象 (誰を)」(人口・大人の数)</td><td>上の数字 (人口・大人)</td><td>職員名簿・住民基本台帳</td></tr>
<tr><td>年ごとの仕事の日数 (職務経歴)</td><td>2 実績「活動指標」(どれだけやったか)・3 コスト (働いた人日)</td><td>働いた日数のながれ (サンキー図)・折れ線の畑仕事の割合</td><td>職員の担当事務と業務時間 → 事務事業の人件費 (職員数 × 時間)</td></tr>
<tr><td>役目 (代表・語り手など)</td><td>1 概要「手段」「特記」</td><td>注意書き (作る側が入れた人は印で分ける)</td><td>役職・担当</td></tr>
<tr><td>生まれた・亡くなった・年れい</td><td>2 実績「成果指標」(人口・生まれた・亡くなった・平均寿命)</td><td>5 年の動き・目標の状態 (d1〜d4)・レーダー</td><td>人口動態 (出生・死亡)・退職</td></tr>
<tr><td>その人の年の仕事 ÷ 村全体</td><td>(足し算の確かめ: 村の合計 = 全員の合計)</td><td>サンキー図の帯の太さ</td><td>事務事業の人件費の内わけ</td></tr>
<tr><td>家 (世帯)</td><td>(将来) 家ごとの評価シート</td><td>(将来) 家のくらべ (偏差値)</td><td>課・係</td></tr></table>
<p class="note">村にあって自治体にないもの: 「村人は AI が演じている」こと、記録の言葉に AI の言葉がまざること。自治体にあって村にまだないもの: 主観の指標 (住民アンケート)、お金のコスト。</p></section>'''
yr_total = "".join(f"<tr><td>{y}年</td><td>{total_village(y):,} 人日</td></tr>" for y in yrs)
page = f'''<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>P0 の履歴書と評価シート・ダッシュボード</title><style>
body{{font-family:system-ui,"Noto Sans JP",sans-serif;background:#edf1ec;color:#1d2520;margin:0;padding:12px;line-height:1.6}}
.w{{max-width:940px;margin:0 auto}} .sheet{{background:#fbfcfa;border:1px solid #cdd7ce;border-radius:10px;padding:16px;margin-bottom:14px}}
h1{{font-size:20px}} h2{{font-size:17px;margin:0 0 6px;border-bottom:2px solid #1d2520;padding-bottom:4px}} h3{{font-size:15px;border-left:5px solid #5f8a6a;padding-left:8px}}
table{{width:100%;border-collapse:collapse;font-size:13px;margin:6px 0}}th,td{{border:1px solid #cdd7ce;padding:4px 6px;text-align:left;vertical-align:top}}th{{background:#e3ebe4}}
.k th{{width:5em}} .bar{{display:flex;height:12px;background:#eef1ee;border-radius:3px;overflow:hidden;min-width:120px}} .bar i{{display:block}}
.note{{font-size:12px;color:#5a675e}} .flow{{display:flex;gap:6px;align-items:stretch;flex-wrap:wrap;margin:8px 0}} .flow div{{flex:1;min-width:150px;border:2px solid #5f8a6a;border-radius:10px;padding:8px;font-size:13px;background:#f3f8f4}} .flow span{{align-self:center;font-size:12px;color:#5a675e}}
nav a{{margin-right:8px}}
</style><body><div class="w"><h1>P0 の個人の履歴書と、村の評価シート・ダッシュボードのつながり</h1>
<p class="note">コピー村 P0 の記録 ({y0}〜{y1} 年) から作りました。村は実在せず、AI がつくった「シミュレーションの村」です。仕事の日数は、出来事 1 件 = 1 日として数えた近似です。村全体の数字と少しずれることがあります。顔は、村の記録から自動で決めた 3D モデル (VRoid の素体をもとにした作り物) を、顔の寄りで撮ったものです。年れいに合わせて、白髪まじり・しわ・肌のくすみを足しています (47〜52 歳なので、ほどほどです)。</p>
<nav>{" ".join(f'<a href="#{E(n)}">{E(n)}</a>' for n in names)} <a href="#rel">つながり</a></nav>
{rel.replace("<section class=\"sheet\">", "<section class=\"sheet\" id=\"rel\">",1)}
{"".join(sheet(n) for n in names)}
<section class="sheet"><h2>村全体 (足し算の確かめ)</h2><table><tr><th>年</th><th>村全体で働いた日 (出来事の数)</th></tr>{yr_total}</table><p class="note">評価シートの「働いた日数」とほぼ同じです (近似のため、ずれがあります)。</p></section>
</div></body></html>'''
out = R/"app/resume_p0.html"; out.write_text(page, encoding="utf-8"); print(out, len(page))
