// 話のはじめの「今回のテクノロジーツリー」(20〜30 秒) の絵を撮る (2026-12-14 りょうさんの希望。はじめに置くのもりょうさんの決め)。
// 題は TT_TITLE (既定「今日のテクノロジーツリー」)。
// 今日届いた箱 (hl) だけを明るく、ほかは薄くする。要素が入っただけの箱 (part) は点線で囲む。
//   node shots.cjs <話の json (ep1.json など)> <出力フォルダ>
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const [EP, OUT] = process.argv.slice(2);
const L = JSON.parse(fs.readFileSync(EP, 'utf8'));
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1.5 });
  await p.goto('file://' + path.resolve(__dirname, '../../app/tech_tree.html'));
  await p.waitForTimeout(1500);
  await p.addStyleTag({ content: `#capbar{position:fixed;left:0;right:0;bottom:0;background:rgba(20,24,32,.88);color:#fff;font:600 24px/1.45 "Noto Sans CJK JP","IPAGothic",sans-serif;padding:14px 40px 16px;z-index:99999;text-align:center}
  #ttitle{position:fixed;left:18px;top:14px;background:#e8590c;color:#fff;font:700 22px "Noto Sans CJK JP","IPAGothic",sans-serif;padding:6px 16px;border-radius:8px;z-index:99999}
  .dimmed{opacity:.18!important;filter:grayscale(1)}
  .hl{outline:5px solid #e8590c!important;outline-offset:4px;border-radius:6px;opacity:1!important;filter:none!important}
  .part{outline:4px dashed #e8590c!important;outline-offset:4px;border-radius:6px;opacity:.75!important;filter:none!important}` });
  await p.evaluate((title) => { for (const [id, t] of [['capbar', ''], ['ttitle', title]]) { const d = document.createElement('div'); d.id = id; d.textContent = t; document.body.appendChild(d); } }, process.env.TT_TITLE || '今日のテクノロジーツリー');
  for (const l of L) {
    const a = l.act;
    await p.evaluate(([hl, part, label]) => {
      document.querySelectorAll('.it').forEach(e => { e.classList.remove('hl', 'part'); e.classList.add('dimmed'); });
      for (const s of hl) { const e = document.querySelector(s); e.classList.remove('dimmed'); e.classList.add('hl'); }
      for (const s of part || []) {
        const e = document.querySelector(s); e.classList.remove('dimmed'); e.classList.add('part');
        // 今の記録の「届いた」と年を、その日の様子 (partLabel、例「要素 1/6」) に置きかえる
        const w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT); let n;
        while ((n = w.nextNode())) { if (n.nodeValue.includes('届いた')) n.nodeValue = n.nodeValue.replace('届いた', label || '途中'); else if (/^\s*\d+年\s*$/.test(n.nodeValue)) n.nodeValue = ''; }
      }
    }, [a.hl || [], a.part || [], a.partLabel]);
    await p.evaluate(s => { const e = document.querySelector(s); window.scrollTo(0, e.getBoundingClientRect().top + scrollY - 60); }, a.tree);
    await p.evaluate(t => { document.getElementById('capbar').textContent = t; }, l.text);
    await p.waitForTimeout(300);
    await p.screenshot({ path: path.join(OUT, `${l.id}.png`) });
  }
  await b.close();
})();
