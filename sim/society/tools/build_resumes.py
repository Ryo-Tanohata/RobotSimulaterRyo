"""履歴書ページ (app/resume.html): 村の人の職務経歴を、履歴書の形で。
顔は写真ではなく、名前から決まる「似顔絵 (SVG)」。画像ファイルは作らない。
使い方: python3.13 sim/society/tools/build_resumes.py [P002 P1780 P2360 ...]"""
import json, sys, hashlib, html, collections, pathlib
R = pathlib.Path(__file__).resolve().parent.parent
D = json.load(open(R/"app/work_data.json"))
P = {p["id"]: p for p in D["people"]}
import os, base64, io
# 3D モデルの顔写真: FACE_DIR/<モデル名>.png (モデルがある人だけ)。写真入りは app/resume_photo.html に出す (画像入りなのでリポジトリには入れない)
FACE_DIR = os.environ.get("FACE_DIR"); MODEL = {"P002": "sena", "P003": "tahi", "P004": "wiro", "P006": "nagi", "P007": "sol"}
IDS = sys.argv[1:] or (["P002", "P003", "P004"] if FACE_DIR else ["P002", "P1780", "P2360"])
E = html.escape

def h(s, n): return int(hashlib.sha256(f"{s}-{n}".encode()).hexdigest()[:8], 16)

def photo(p):
    f = pathlib.Path(FACE_DIR or ".") / f"{MODEL.get(p['id'], '-')}.png"
    if not f.exists(): return None
    from PIL import Image
    b = io.BytesIO(); Image.open(f).convert("RGB").resize((144, 180)).save(b, "JPEG", quality=88)
    return (f'<img src="data:image/jpeg;base64,{base64.b64encode(b.getvalue()).decode()}" width="144" height="180" '
            f'alt="{E(p["name"])}の 3D モデルの顔" style="border-radius:6px">')

def face(p):
    ph = photo(p)
    if ph: return ph
    s = p["id"]; last = p["years"][-1]["age"]
    skin = ["#f1c9a5", "#e6b88f", "#d9a577", "#c68e61"][h(s, 1) % 4]
    hair = "#d8d8d8" if last >= 65 else ["#2b211c", "#3b2a20", "#4a3526", "#1f1a1a"][h(s, 2) % 4]
    eye = 5 + h(s, 3) % 3; brow = h(s, 4) % 3
    mouth = h(s, 5) % 3; fem = p["sex"] == "女"
    hairsvg = (f'<path d="M20 60 Q20 14 60 14 Q100 14 100 60 Q100 36 60 34 Q30 36 20 60Z" fill="{hair}"/>'
               + (f'<path d="M18 60 Q14 100 28 112 L28 70Z M102 60 Q106 100 92 112 L92 70Z" fill="{hair}"/>' if fem else
                  f'<path d="M20 60 Q22 40 36 36 Q60 28 84 36 Q98 40 100 60 Q96 44 60 40 Q28 44 20 60Z" fill="{hair}"/>'))
    m = ['<path d="M48 88 Q60 96 72 88" stroke="#7a3d33" stroke-width="3" fill="none"/>',
         '<path d="M50 90 L70 90" stroke="#7a3d33" stroke-width="3"/>',
         '<path d="M48 92 Q60 84 72 92" stroke="#7a3d33" stroke-width="3" fill="none"/>'][mouth]
    wr = '<path d="M34 50 Q40 48 46 50 M74 50 Q80 48 86 50 M44 100 Q60 108 76 100" stroke="#0003" stroke-width="1.5" fill="none"/>' if last >= 55 else ""
    return (f'<svg viewBox="0 0 120 130" width="120" height="130" role="img" aria-label="{E(p["name"])}の似顔絵">'
            f'<rect width="120" height="130" fill="#dfe8e0"/><path d="M10 130 Q60 90 110 130Z" fill="#8a7a5a"/>'
            f'<rect x="52" y="96" width="16" height="20" fill="{skin}"/>'
            f'<ellipse cx="60" cy="62" rx="34" ry="40" fill="{skin}"/>{hairsvg}'
            f'<circle cx="46" cy="62" r="{eye*0.6:.1f}" fill="#222"/><circle cx="74" cy="62" r="{eye*0.6:.1f}" fill="#222"/>'
            f'<path d="M38 {52-brow} L54 {50+brow}M66 {50+brow} L82 {52-brow}" stroke="{hair}" stroke-width="3"/>'
            f'<path d="M60 66 L57 78 L63 78" stroke="#0004" stroke-width="2" fill="none"/>{m}{wr}</svg>')

def rows(p, step=5):
    ys = p["years"]; out = []
    for k in range(0, len(ys), step):
        seg = ys[k:k+step]; c = collections.Counter()
        for y in seg:
            for a, v in y["acts"].items(): c[a] += v
        tot = sum(c.values()) or 1
        top = "、".join(f"{a} {v*100//tot}%" for a, v in c.most_common(3))
        role = "・".join(x for x, f in (("集まりの代表", any(y["rep"] for y in seg)), ("長", any(y["leader"] for y in seg))) if f)
        laws = sum(y["laws"] for y in seg)
        out.append(f'<tr><td>{seg[0]["y"]}〜{seg[-1]["y"]}年</td><td>{seg[0]["age"]}〜{seg[-1]["age"]}歳</td><td>{E(top)}</td><td>{E(role) or "—"}</td><td>{laws or "—"}</td></tr>')
    return "\n".join(out)

def sheet(p):
    ys = p["years"]; c = collections.Counter()
    for y in ys:
        for a, v in y["acts"].items(): c[a] += v
    tot = sum(c.values()) or 1; mx = c.most_common(1)[0][1]
    bars = "".join(f'<div class="b"><span>{E(a)}</span><i style="width:{v*45//mx}%"></i><em>{v} 日 ({v*100//tot}%)</em></div>' for a, v in c.most_common())
    cause = p["cause"] or ""; cause = "年をとって" if cause == "年" else cause
    state = p["status"] + (f"・{cause}" if cause and p["status"] != "生きている" else "")
    return f'''<section class="sheet" id="{p["id"]}">
<header>{face(p)}<div><h2>{E(p["name"])}</h2>
<p>{E(p["sex"])}・{E(p["origin"])}・{E(state)}</p>
<p>家: {E(p["hh"] or "—")}</p>
<p>働いた記録: {ys[0]["y"]}〜{ys[-1]["y"]}年 ({ys[0]["age"]}〜{ys[-1]["age"]}歳)・仕事 {len(c)} 種類</p></div></header>
<h3>職務経歴</h3>
<table><tr><th>年</th><th>年れい</th><th>おもな仕事 (日数の割合)</th><th>役目</th><th>きまり</th></tr>{rows(p)}</table>
<h3>一生の仕事の日数</h3><div class="bars">{bars}</div></section>'''

page = f'''<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>川辺の村 履歴書</title><style>
body{{font-family:system-ui,"Hiragino Sans","Noto Sans JP",sans-serif;background:#edf1ec;color:#1d2520;margin:0;padding:12px;line-height:1.6}}
.note{{max-width:760px;margin:0 auto 12px;font-size:13px;color:#5a675e}}
.sheet{{max-width:760px;margin:0 auto 20px;background:#fbfcfa;border:1px solid #cdd7ce;border-radius:10px;padding:16px;page-break-after:always}}
header{{display:flex;gap:16px;align-items:center;border-bottom:2px solid #1d2520;padding-bottom:10px}}
header h2{{margin:0}} header p{{margin:2px 0;font-size:14px}}
h3{{border-left:5px solid #5f8a6a;padding-left:8px;font-size:16px}}
table{{width:100%;border-collapse:collapse;font-size:13px}} th,td{{border:1px solid #cdd7ce;padding:4px 6px;text-align:left}} th{{background:#e3ebe4}}
.b{{display:flex;align-items:center;gap:8px;font-size:13px;margin:2px 0}} .b span{{width:9em;flex:none}} .b i{{height:10px;background:#5f8a6a;border-radius:5px;display:block}} .b em{{font-style:normal;color:#5a675e;white-space:nowrap}} .b i{{flex:none}}
.tabs{{max-width:760px;margin:0 auto 12px;display:flex;gap:8px;flex-wrap:wrap}} .tabs a{{padding:4px 12px;border:1px solid #cdd7ce;border-radius:999px;background:#fbfcfa;color:inherit;text-decoration:none}}
</style><body>
<p class="note">これは、シミュレーションの中の「村の人」の履歴書です。実在の人ではありません。顔は、シミュレーションで作った 3D モデルの顔を撮ったものです (モデルがない人は、名前から作った似顔絵)。仕事の日数は村の記録 (work_data.json、266 年まで) から集計しています。</p>
<nav class="tabs">{"".join(f'<a href="#{i}">{E(P[i]["name"])}</a>' for i in IDS)}</nav>
{"".join(sheet(P[i]) for i in IDS)}</body></html>'''
OUT = "app/resume_photo.html" if FACE_DIR else "app/resume.html"
(R/OUT).write_text(page, encoding="utf-8")
print(OUT, len(page), "bytes")
