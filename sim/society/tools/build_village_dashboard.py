"""村の評価ダッシュボード (試作)。build_village_sheet.py が書き出した数字 (ROWS_JSON) から 1 枚の HTML を作る。
画面は、デジタル庁の地域幸福度ダッシュボード (選ぶ欄→レーダー→折れ線)、チームみらいの OKR (達成・順調・注意・未着手の 4 段) と
まる見え政治資金 (サンキー図) を参考にした。出力はコピー村 P0 の数字を含むので、公開リポジトリには入れない。
使い方: ROWS_JSON=/tmp/rows.json python3.13 sim/society/tools/build_village_dashboard.py [出力]"""
import json, os, sys, pathlib
R = pathlib.Path(__file__).resolve().parent.parent
D = json.load(open(os.environ.get("ROWS_JSON", "/tmp/rows.json"), encoding="utf-8"))
yrs = D["years"][-5:]
SPECS = {}
if os.environ.get("SAMPLE"):  # サンプルの数字 (村の記録ではない。形を見せるための作り物)
    yrs = [101, 102, 103, 104, 105]
    mk = lambda p, b, l, e, f, g, h, dd: {"人": p, "大人": int(p*.7), "生": 38, "死": 33, "蓄え": b, "饉": 0, "寿命": l, "余命": 45.0, "増": e, "出生": f, "畑": g, "非食": h, "水": int((100-g-h)/100*106000), "働": 106000, "読": 80-dd, "知": 50, "町": 6, "板": 6000, "d": {"d1": "○", "d2": "○", "d3": "○", "d4": "○", "d5": "○"}, "丸": 5}
    D = {"years": yrs, "rows": {"101": mk(1200, 900, 34.0, .25, 4.2, 66, 4.5, 0), "102": mk(1215, 870, 35.2, .30, 4.0, 68, 5.0, 1), "103": mk(1230, 840, 36.0, .12, 3.9, 69, 5.4, 2), "104": mk(1228, 760, 34.8, .05, 3.7, 67, 5.8, 3), "105": mk(1236, 690, 33.5, -.02, 3.6, 66, 6.2, 5)}, "bard": "(サンプル) 旅の語り手: 昔の話を、集まりで 1 つずつ語る人", "bard_year": 103}
    D["rows"]["105"]["d"]["d3"] = "×"; D["rows"]["105"]["丸"] = 4
data = {"years": yrs, "rows": {str(y): D["rows"][str(y)] for y in yrs}, "bard": D["bard"], "bardYear": D["bard_year"]}
HTML = r'''<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>村の評価ダッシュボード (P0 の実データ)</title><style>
:root{--bg:#edf1ec;--sf:#fbfcfa;--fg:#1d2520;--mu:#5a675e;--ln:#cdd7ce;--ok:#2aa58b;--good:#8fcfb9;--warn:#f0a030;--bad:#d9534f;--none:#c3c9c4;--bl:#2f6f8f;--or:#b06a3b}
body{font-family:system-ui,"Noto Sans JP",sans-serif;background:var(--bg);color:var(--fg);margin:0;padding:12px;line-height:1.6}
.w{max-width:980px;margin:0 auto}.card{background:var(--sf);border:1px solid var(--ln);border-radius:12px;padding:16px;margin-bottom:14px}
h1{font-size:20px;margin:0 0 2px} h2{font-size:16px;margin:0 0 8px;border-left:5px solid var(--ok);padding-left:8px} .mu{color:var(--mu);font-size:13px}
.sel{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:8px 0} .sel button{font:inherit;padding:5px 14px;border:1px solid var(--ln);border-radius:999px;background:var(--sf);color:var(--fg);cursor:pointer}
.sel button.on{background:var(--fg);color:#fff} .sel select{font:inherit;padding:4px 8px;border:1px solid var(--ln);border-radius:8px}
.kp{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}.kp div{border-top:3px solid var(--ln);padding-top:6px}.kp b{font-size:28px;display:block;line-height:1.2}.kp span{font-size:12px;color:var(--mu)}
.grade{display:inline-block;font-size:34px;font-weight:700;border:3px solid var(--ok);color:var(--ok);border-radius:12px;padding:0 14px;margin-left:8px}
.bar{display:flex;height:14px;border-radius:7px;overflow:hidden;margin:6px 0}.bar i{display:block}
.legend{display:flex;gap:14px;flex-wrap:wrap;font-size:13px}.legend span:before{content:"";display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:5px;background:var(--c)}
.goals{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin-top:10px}.goal{border:1px solid var(--ln);border-radius:10px;padding:8px 10px;border-top:5px solid var(--c)}
.goal b{font-size:20px}.goal .st{font-size:12px;font-weight:700;color:var(--c)}
.g2{display:grid;grid-template-columns:repeat(auto-fit,minmax(310px,1fr));gap:12px}svg{max-width:100%}
.note{font-size:12px;color:var(--mu)}
.spec{border:2px dashed #8aa;background:#f3f8f7;border-radius:10px;padding:10px 12px;margin:8px 0 12px;font-size:13px}.spec table{border-collapse:collapse;width:100%}.spec th{width:6.5em;text-align:left;vertical-align:top;color:#33564f;padding:3px 6px 3px 0}.spec td{padding:3px 0}.chip{display:inline-block;font-size:11px;border-radius:999px;padding:0 8px;margin-right:4px;color:#fff}.c-q{background:#2f6f8f}.c-m{background:#b06a3b}.c-s{background:#5a675e}
.sample{background:#fff3cd;border:1px solid #e6c667;border-radius:8px;padding:6px 10px;font-size:13px;margin:8px 0}
</style><body><div class="w">
<div class="card"><h1>村の評価ダッシュボード (P0 の実データ)</h1>
<div class="mu">コピー村 P0 の記録をもとにした試作です。村は実在せず、AI がつくった「シミュレーションの村」です。順位は出しません。基準は、この 5 年の平均です。</div>
<div class="sel" id="ysel"></div><!--SPEC:top-->
<div class="kp" id="kp"></div></div>
<div class="card"><h2>目標の状態 (村の決まり d1〜d5)</h2><!--SPEC:goals--><div class="bar" id="sbar"></div><div class="legend" id="slg"></div><div class="goals" id="goals"></div>
<p class="note">状態の分け方: 達成=○で、基準から十分にはなれている / 順調=○ / 注意=○だが基準の端に近い (範囲の幅の 30% 未満) / 未達成=×。これは試作の案です。</p></div>
<div class="card"><h2>働いた日数のながれ</h2><!--SPEC:sankey--><div id="sankey"></div><p class="note">帯の太さが日数です (人日 = 1 人が 1 日働いたこと)。細かい仕事 (狩り・採集・土器など) の内わけは、まだ出していません。</p></div>
<div class="card"><h2>5 年の動き</h2><!--SPEC:lines--><div class="g2" id="lines"></div><p class="note">赤くぬった年は、「病がはやる年」(その年の 1 つの季節で、子の死と大人の病の死が 3 倍になる決まり。年ごとの 15% の抽選) です。点線は、作る側が吟遊詩人を入れた年です (作る側が入れたこと。村の人が決めたことではありません)。</p></div>
<div class="card"><h2>まちの特徴 (偏差値のレーダー)</h2><!--SPEC:radar--><div class="sel">見る年 <select id="r1"></select> くらべる年 <select id="r2"></select></div><div id="radar"></div>
<p class="note">偏差値 = 50 + 10 × (その年 − 5 年の平均) ÷ 5 年のばらつき。5 年ぶんの小さな基準なので、わずかな差が大きく見えます。順位づけではなく、形を見るためのものです。実線=見る年、点線=くらべる年。</p></div>
<div class="card"><h2>この画面を読むときの注意</h2><!--SPEC:notes--><ul class="note"><li>ここはシミュレーションの村で、実在しません。</li><li>相関や前後の比べは、原因を示しません。吟遊詩人など「作る側が入れたこと」は、印をつけて分けています。</li><li>「記録の言葉」と「AI が書いた言葉」は、この画面では混ぜていません (数字だけを出しています)。</li><li id="bardnote"></li></ul></div>
<!--SPEC:src--></div><script>
const D=__DATA__;const Y=D.years,R=D.rows;let cur=Y[Y.length-1];
const C={ok:'#2aa58b',good:'#8fcfb9',warn:'#f0a030',bad:'#d9534f',none:'#c3c9c4'};
const fmt=(v,d=0)=>v==null?'—':v.toLocaleString('ja-JP',{minimumFractionDigits:d,maximumFractionDigits:d});
function status(y){const r=R[y];const m=[];
 const rng=(v,lo,hi)=>{const w=hi-lo;const e=Math.min(v-lo,hi-v)/w;return v<lo||v>hi?'bad':e<0.3?'warn':e<0.45?'good':'ok'};
 m.push({k:'d1',n:'平均寿命',v:fmt(r['寿命'],1)+' 歳',t:'28〜40 歳',s:r.d.d1=='×'?'bad':rng(r['寿命'],28,40)});
 m.push({k:'d2',n:'15 歳の平均余命',v:fmt(r['余命'],1)+' 年',t:'(範囲は決まりのとおり)',s:r.d.d2=='×'?'bad':'good'});
 m.push({k:'d3',n:'自然増加',v:fmt(r['増'],2)+' %/年',t:'決まり d3',s:r.d.d3=='×'?'bad':(r['増']<=0.05?'warn':'good')});
 m.push({k:'d4',n:'合計特殊出生率',v:fmt(r['出生'],2),t:'3.5〜5.0',s:r.d.d4=='×'?'bad':rng(r['出生'],3.5,5.0)});
 const k=r['蓄え']/200;m.push({k:'d5',n:'蓄え (年の終わり)',v:fmt(r['蓄え'])+' 日分',t:'200 日以上',s:r.d.d5=='×'?'bad':(k>=3?'ok':k>=2?'good':'warn')});
 return m}
const SL={ok:'達成',good:'順調',warn:'注意',bad:'未達成'};
function head(){const r=R[cur];const sc=status(cur);const sc2=sc.filter(x=>x.s=='bad').length?'D':sc.filter(x=>x.s=='warn').length>=2?'B':'A';
 document.getElementById('kp').innerHTML=`<div><b>${fmt(r['人'])}</b><span>人口 (大人 ${fmt(r['大人'])})</span></div><div><b>${fmt(r['蓄え'])}<small style="font-size:14px"> 日分</small></b><span>蓄え (年の終わり)</span></div><div><b>${r['丸']}/5</b><span>決まりの ○</span></div><div><b>${r['饉']}</b><span>ききん</span></div><div><b style="font-size:20px;color:${r['病']?'#b03a36':'inherit'}">${r['病']?'病の年 ('+r['病']+'の季節)':(r['病']===null?'—':'なし')}</b><span>病がはやる年か (3 倍の季節)</span></div><div><b>${sc2}<span class="grade" style="font-size:0;border:0;padding:0;margin:0"></span></b><span>総合 (注意が 2 つ以上なら B)</span></div>`;
 const cnt={ok:0,good:0,warn:0,bad:0};sc.forEach(x=>cnt[x.s]++);
 document.getElementById('sbar').innerHTML=['ok','good','warn','bad'].map(s=>`<i style="width:${cnt[s]*20}%;background:${C[s]}"></i>`).join('');
 document.getElementById('slg').innerHTML=['ok','good','warn','bad'].map(s=>`<span style="--c:${C[s]}">${SL[s]} <b>${cnt[s]}</b></span>`).join('')+`<span class="mu" style="margin-left:auto">${cur}年</span>`;
 document.getElementById('goals').innerHTML=sc.map(x=>`<div class="goal" style="--c:${C[x.s]}"><div class="mu">${x.k.toUpperCase()} ${x.n}</div><b>${x.v}</b><div class="mu">基準 ${x.t}</div><div class="st">${SL[x.s]}</div></div>`).join('')}
function sankey(){const r=R[cur];const tot=r['働'];const parts=[['畑仕事',r['畑']/100*tot,'#5f8a6a'],['水の道',r['水'],'#2f6f8f'],['食べ物でない仕事',r['非食']/100*tot,'#b06a3b']];
 const rest=tot-parts.reduce((a,p)=>a+p[1],0);if(rest>tot*0.005)parts.push(['そのほか',rest,'#9aa89e']);
 const W=900,H=260,x0=170,x1=640,bw=18,pad=14,scale=(H-40-pad*(parts.length-1))/tot;let y0=20,o=`<svg viewBox="0 0 ${W} ${H}" width="100%"><rect x="${x0-bw}" y="20" width="${bw}" height="${tot*scale+pad*(parts.length-1)}" fill="#4a5568"/><text x="${x0-bw-8}" y="${20+tot*scale/2}" text-anchor="end" font-size="14">働いた日数</text><text x="${x0-bw-8}" y="${20+tot*scale/2+18}" text-anchor="end" font-size="13" fill="#5a675e">${fmt(tot)} 人日</text>`;
 let ys=20;parts.forEach(p=>{const h=p[1]*scale;const yd=y0;const c1=(x0+x1)/2;o+=`<path d="M${x0} ${ys} C${c1} ${ys},${c1} ${yd},${x1} ${yd} L${x1} ${yd+h} C${c1} ${yd+h},${c1} ${ys+h},${x0} ${ys+h} Z" fill="${p[2]}" opacity=".35"><title>${p[0]} ${fmt(p[1])} 人日</title></path><rect x="${x1}" y="${yd}" width="${bw}" height="${Math.max(h,2)}" fill="${p[2]}"/><text x="${x1+bw+8}" y="${yd+h/2+4}" font-size="14">${p[0]}</text><text x="${x1+bw+8}" y="${yd+h/2+22}" font-size="12" fill="#5a675e">${fmt(p[1])} 人日 (${fmt(p[1]/tot*100,1)}%)</text>`;ys+=h;y0+=h+pad});
 document.getElementById('sankey').innerHTML=o+'</svg>'}
function line(key,title,unit,d=0){const W=440,H=160,L=48,T=26;const vs=Y.map(y=>R[y][key]);let lo=Math.min(...vs),hi=Math.max(...vs);const p=(hi-lo)||1;lo-=p*.2;hi+=p*.25;
 const X=i=>L+i*(W-L-18)/(Y.length-1),V=v=>T+(hi-v)*(H-T-26)/(hi-lo);let o=`<svg viewBox="0 0 ${W} ${H}"><text x="4" y="14" font-size="12">${title}</text><text x="${W-4}" y="14" font-size="11" text-anchor="end" fill="#5a675e">${unit}</text>`;
 const bi=Y.indexOf(D.bardYear);if(bi>=0)o+=`<line x1="${X(bi)}" x2="${X(bi)}" y1="${T}" y2="${H-26}" stroke="#b06a3b" stroke-dasharray="4 3"/><text x="${X(bi)+3}" y="${H-30}" font-size="10" fill="#b06a3b">吟遊詩人が加わる</text>`;
 else if(D.bardYear<Y[0])o+=`<text x="${L}" y="${H-30}" font-size="10" fill="#b06a3b">← 吟遊詩人は ${D.bardYear} 年に加わった</text>`;
 o+=`<polyline fill="none" stroke="#2f6f8f" stroke-width="2" points="${vs.map((v,i)=>X(i)+','+V(v)).join(' ')}"/>`;
 Y.forEach((y,i)=>{if(R[y]['病']){o+=`<rect x="${X(i)-14}" y="${T}" width="28" height="${H-26-T}" fill="#d9534f" opacity=".10"/><text x="${X(i)}" y="${H-30}" font-size="10" text-anchor="middle" fill="#b03a36">病の年</text>`}});
 vs.forEach((v,i)=>{o+=`<circle cx="${X(i)}" cy="${V(v)}" r="${Y[i]==cur?5.5:3.5}" fill="${Y[i]==cur?'#1d2520':'#2f6f8f'}" stroke="#fbfcfa" stroke-width="2"/><text x="${X(i)}" y="${V(v)-8}" font-size="10" text-anchor="middle">${fmt(v,d)}</text><text x="${X(i)}" y="${H-8}" font-size="10" text-anchor="middle" fill="#5a675e">${Y[i]}</text>`});return o+'</svg>'}
function lines(){document.getElementById('lines').innerHTML=[line('蓄え','蓄え (年の終わり)','日分'),line('人','人口','人'),line('寿命','平均寿命','歳',1),line('出生','合計特殊出生率','',2),line('読','読める大人','%',1),line('畑','畑仕事の割合','%',1)].join('')}
const AX=[['人','人口',0],['蓄え','蓄え',0],['寿命','平均寿命',1],['出生','出生率',2],['増','自然増加',2],['読','読める大人',1]];
function dev(y,k){const vs=Y.map(a=>R[a][k]);const m=vs.reduce((a,b)=>a+b,0)/vs.length;const sd=Math.sqrt(vs.reduce((a,b)=>a+(b-m)**2,0)/vs.length);return sd?50+10*(R[y][k]-m)/sd:50}
function radar(){const a=+document.getElementById('r1').value,b=+document.getElementById('r2').value;const S=360,c=S/2,rad=130,n=AX.length;
 const pt=(i,v)=>{const ang=-Math.PI/2+i*2*Math.PI/n;const r=rad*Math.max(0,Math.min(80,v)-20)/60;return [c+r*Math.cos(ang),c+r*Math.sin(ang)]};
 let o=`<svg viewBox="0 0 ${S} ${S}" width="420">`;[30,40,50,60,70].forEach(g=>{o+=`<polygon points="${AX.map((_,i)=>pt(i,g).join(',')).join(' ')}" fill="none" stroke="${g==50?'#8a948d':'#d8dfd9'}"/><text x="${c+3}" y="${pt(0,g)[1]-2}" font-size="9" fill="#8a948d">${g}</text>`});
 AX.forEach((x,i)=>{const [px,py]=pt(i,78);o+=`<line x1="${c}" y1="${c}" x2="${pt(i,80)[0]}" y2="${pt(i,80)[1]}" stroke="#d8dfd9"/><text x="${px}" y="${py}" font-size="12" text-anchor="middle">${x[1]}</text>`});
 const poly=(y,st)=>`<polygon points="${AX.map((x,i)=>pt(i,dev(y,x[0])).join(',')).join(' ')}" fill="${st.f}" stroke="${st.s}" stroke-width="2" ${st.d?'stroke-dasharray="5 4"':''}/>`;
 if(b!=a)o+=poly(b,{f:'none',s:'#2f6f8f',d:1});o+=poly(a,{f:'rgba(255,140,40,.18)',s:'#e07b00'});
 document.getElementById('radar').innerHTML=o+'</svg><table class="note" style="border-collapse:collapse;margin:4px 0"><tr><th></th>'+AX.map(x=>`<th style="padding:2px 8px">${x[1]}</th>`).join('')+'</tr><tr><td>'+a+'年 偏差値</td>'+AX.map(x=>`<td style="padding:2px 8px">${dev(a,x[0]).toFixed(0)}</td>`).join('')+'</tr>'+(b!=a?'<tr><td>'+b+'年 偏差値</td>'+AX.map(x=>`<td style="padding:2px 8px">${dev(b,x[0]).toFixed(0)}</td>`).join('')+'</tr>':'')+'</table>'}
function all(){head();sankey();lines();radar();[...document.querySelectorAll('#ysel button')].forEach(b=>b.classList.toggle('on',+b.dataset.y==cur))}
document.getElementById('ysel').innerHTML='見る年 '+Y.map(y=>`<button data-y="${y}">${y}年</button>`).join('');
document.querySelectorAll('#ysel button').forEach(b=>b.onclick=()=>{cur=+b.dataset.y;document.getElementById('r1').value=cur;all()});
['r1','r2'].forEach((id,j)=>{document.getElementById(id).innerHTML=Y.map(y=>`<option value="${y}">${y}年</option>`).join('');document.getElementById(id).value=j?Y[0]:cur;document.getElementById(id).onchange=radar});
document.getElementById('bardnote').textContent='吟遊詩人: '+D.bard;all();
</script></html>'''

def spec(rows, tags):
    t = "".join(f'<span class="chip {c}">{n}</span>' for n, c in tags)
    return '<div class="spec"><div style="margin-bottom:4px"><b>テンプレート (この枠の中が設計。下の絵が見え方)</b> ' + t + '</div><table>' + "".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in rows) + '</table></div>'
Q, M = "c-q", "c-m"
SPECS = {
 "top": spec([
  ("目的", "村が「いま健全か」を、1 枚で、毎年同じ見方で確認する。見る人: 作る側 (いじる前後を比べる)・動画や論文を見る人。"),
  ("問い", "決まりの範囲に入っているか / 去年から何が変わったか / 働きはどう配られたか / 作る側が入れたことの前後で何が違うか"),
  ("集めるもの", "人口・大人の数・蓄え (日分)・決まり d1〜d5 の○×・ききん。<br>出所: 村の記録 (step.py status の D1 行)。頻度: 年に 1 回 (年の集まりのあと)。単位: 人 / 日分 / 個。"),
  ("見せ方", "年のボタン (見る年を選ぶ) + 大きな数字 5 つ + 総合 A〜D。"),
  ("引用", "年を選ぶ欄: デジ庁ダッシュボード (調査年度の選択、ガイドブック p.48-49)。総合 A〜D: 村上市 事務事業評価シート (総合評価 A〜D)。目標つきの数字: 東京都「データでわかる東京」(政策目標を数字で添える)。")],
  [("引用: デジ庁", Q), ("引用: 村上市", Q), ("引用: 東京都", Q)]),
 "goals": spec([
  ("目的", "「決まり (目標) に対して、いまどの状態か」を、色と言葉で一目にする。"),
  ("集めるもの", "村の決まり d1 平均寿命 (28〜40 歳) / d2 15 歳の平均余命 / d3 自然増加 / d4 合計特殊出生率 (3.5〜5.0) / d5 蓄え (200 日以上)。<br>出所: 村の記録 D1 行。基準 (範囲) は、村を作る側が先に決めた決まり。"),
  ("状態の分け方", "達成 / 順調 / 注意 (範囲の端に近い) / 未達成 (×)。<b>この分け方は村用の案</b>。"),
  ("見せ方", "状態の色棒 (全体の内わけ) + 目標ごとのカード (数字・基準・状態)。"),
  ("引用", "4 段の状態と色の棒: チームみらい OKR ページ (達成・順調・注意・未着手)。目標と実績を並べる: 村上市 記載要領 (目標・実績の欄)。目標の中身: 村の決まり d1〜d5 (自作)。")],
  [("引用: チームみらい", Q), ("引用: 村上市", Q), ("自作: 目標と分け方", M)]),
 "sankey": spec([
  ("目的", "「働いた日数 (村のコスト) が、どの仕事に流れたか」を見せる。自治体の評価シートの「コスト (人件費)」にあたる。"),
  ("集めるもの", "働いた人日の合計 / 畑仕事の割合 / 水の道の人日 / 食べ物でない仕事の割合。<br>出所: 村の記録 (D1・S4 行)。頻度: 年 1 回。単位: 人日。"),
  ("見せ方", "サンキー図 (帯の太さ = 日数)。今後: 仕事の内わけ (狩り・採集・土器) を足す。"),
  ("引用", "サンキー図: チームみらい「まる見え政治資金」(収入と支出の流れ)。コストの考え方: 村上市 記載要領 (人件費 = 職員数 × 平均額 → 村では人日)。")],
  [("引用: チームみらい", Q), ("引用: 村上市", Q)]),
 "lines": spec([
  ("目的", "「5 年の変化」と、「作る側が入れたこと」の前後を見る。"),
  ("集めるもの", "蓄え・人口・平均寿命・出生率・読める大人・畑仕事の割合 (5 年ぶん)。作る側が入れたことの年 (例: 旅の語り手)。病がはやった年 (村の記録 g7.sick。過去の保存から読む)。<br>出所: 村の記録 (年ごとの D1・I4 行)。古い年は、過去の保存からも取り出せる。"),
  ("見せ方", "折れ線 (1 指標 1 枚) + 入れた年に点線。数字を点の上に出す。"),
  ("引用", "年ごとの折れ線: デジ庁ダッシュボード (客観・主観データの折れ線、ガイドブック p.52-54)。目標・実績を年で並べる: 村上市 記載要領 (H23〜H26 の欄)。作る側が入れたことの印: 自作。")],
  [("引用: デジ庁", Q), ("引用: 村上市", Q), ("自作: 入れた年の印", M)]),
 "radar": spec([
  ("目的", "村の「形 (得意・不得意)」を、単位のちがう指標を同じ物差しにして見る。順位をつけない。"),
  ("集めるもの", "人口・蓄え・平均寿命・出生率・自然増加・読める大人 (客観 6 指標)。<br>基準: この 5 年の平均とばらつき (今後は、ほかのコピー村・昔の村も選べるように)。"),
  ("計算", "偏差値 = 50 + 10 × (値 − 平均) ÷ 標準偏差。悪いほうが大きい指標は符号を反転。"),
  ("見せ方", "レーダー (実線 = 見る年、点線 = くらべる年) + 偏差値の表。"),
  ("引用", "偏差値の式と、凹凸で特徴を読む考え方: デジ庁ガイドブック p.16。レーダー: 同 p.50。比べる年や自治体を足す: 同 p.58。「ランキングではなく個性を磨く」: 同 導入目的。")],
  [("引用: デジ庁", Q), ("自作: 基準を自分の過去に", M)]),
 "notes": spec([
  ("目的", "見る人が、この画面を誤って読まないようにする。"),
  ("書くこと", "実在しないこと / 順位ではなく特徴を読むこと / 相関は原因ではないこと / 作る側が入れたことは印で分けること / 記録の言葉と AI の言葉を混ぜないこと。"),
  ("引用", "順位づけをしない: デジ庁 (目的外の利用は慎む)。なぜ公開するかを画面に書く: チームみらい OKR・まる見え政治資金。作る側の印・AI の言葉の区別は村用の自作。")],
  [("引用: デジ庁", Q), ("引用: チームみらい", Q), ("自作", M)]),
 "src": """<div class="card"><h2>出典 (どこから引用したか)</h2><ol class="note">
<li>◎ デジタル庁「地域幸福度 (Well-Being) 指標 ガイドブック フルバージョン」Ver.2025-01 (p.16 偏差値、p.48-49 画面、p.50 レーダー、p.52-54 折れ線、p.58 比較) <a href="https://well-being.digital.go.jp/downloads/guidebook/Well-Being_guidebook_full.pdf">URL</a> / 見た日 2026-12-18</li>
<li>◎ 村上市「事務事業評価シート 記載要領」(平成 26 年 10 月) と「行政評価制度マニュアル 付録」(総合評価 A〜D、活動指標・成果指標、コスト) <a href="https://www.city.murakami.lg.jp/uploaded/attachment/16436.pdf">URL1</a> <a href="https://www.city.murakami.lg.jp/uploaded/attachment/27563.pdf">URL2</a> / 2026-12-18</li>
<li>◎ 総務省「地方公共団体における行政評価の取組状況等に関する調査結果」(平成 29 年 6 月) 3 層 (政策・施策・事務事業)、成果指標・活動指標の定義 <a href="https://www.soumu.go.jp/main_content/000491777.pdf">URL</a> / 2026-12-18</li>
<li>△ 東京都「データでわかる東京」(2050東京戦略の政策目標と進捗。グラフは外部サービスで描かれ、中身は未確認) <a href="https://tdb.metro.tokyo.lg.jp/">URL</a> / 2026-12-18</li>
<li>◎ チームみらい「OKR」(達成・順調・注意・未着手)、「まる見え政治資金」(サンキー図) <a href="https://okr.team-mir.ai/">OKR</a> <a href="https://marumie.team-mir.ai/">まる見え</a> / 2026-12-18</li></ol>
<p class="note">印: 引用=他のページのつくりを借りた / 自作=村のために作った。調べものの全文: docs/society_phase/gov_evaluation_sheet_survey.md、village_dashboard_design.md。</p></div>""",
}
HTML = HTML.replace("<!--SPEC:top-->", ("" if not os.environ.get("SAMPLE") else '<div class="sample"><b>サンプルデータです。</b>数字は形を見せるための作り物で、村の記録ではありません。点線の枠が「テンプレート」(目的・集めるもの・見せ方・引用)です。</div>') + (SPECS["top"] if os.environ.get("SPEC") else ""))
for k, v in SPECS.items():
    if k != "top": HTML = HTML.replace(f"<!--SPEC:{k}-->", v if os.environ.get("SPEC") else "")

out = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else R/"app/village_dashboard.html"
if os.environ.get("SAMPLE"):
    HTML = HTML.replace("コピー村 P0 の記録をもとにした試作です。村は実在せず", "これはテンプレートの見本です (サンプルの数字)。村は実在せず").replace("村の評価ダッシュボード (試作)", "村の評価ダッシュボード テンプレート (サンプル)")
out.write_text(HTML.replace("__DATA__", json.dumps(data, ensure_ascii=False)), encoding="utf-8"); print(out)
