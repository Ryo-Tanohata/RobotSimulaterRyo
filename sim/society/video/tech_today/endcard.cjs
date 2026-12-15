// ショートの終わりの 2〜3 秒の「テクノロジーツリー」の絵 (2026-12-16 りょうさんの案)。
//   増えた枝があるとき (grow): その箱だけを大きく。ないとき (state): その日までに届いた箱を明るくした、その時点の木。
//   node endcard.cjs <カードの json> <出力フォルダ>
//   json: [{"id":"day02_short1","type":"state","day":84,"tree":"#tree-tech"} | {"id":"...","type":"grow","box":"#t-t_settle","label":"定住","label_en":"Settlement","partLabel":null}]
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const [CARDS, OUT] = process.argv.slice(2);
const L = JSON.parse(fs.readFileSync(CARDS, 'utf8'));
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1280, height: 900 }, deviceScaleFactor: 2.5 });
  await p.goto('file://' + path.resolve(__dirname, '../../app/tech_tree.html'));
  await p.waitForTimeout(1500);
  await p.addStyleTag({ content: `.dimmed{opacity:.15!important;filter:grayscale(1)} .hl{outline:5px solid #e8590c!important;outline-offset:4px;border-radius:6px}
    .part{outline:4px dashed #e8590c!important;outline-offset:4px;border-radius:6px;opacity:.8!important}` });
  for (const c of L) {
    if (c.type === 'grow') {
      await p.evaluate(([box, label]) => {
        document.querySelectorAll('.it').forEach(e => e.classList.remove('dimmed', 'hl', 'part'));
        const e = document.querySelector(box);
        if (label) { const w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT); let n;
          while ((n = w.nextNode())) { if (n.nodeValue.includes('届いた')) n.nodeValue = n.nodeValue.replace('届いた', label); else if (/^\s*\d+年\s*$/.test(n.nodeValue)) n.nodeValue = ''; } }
      }, [c.box, c.partLabel]);
      await p.locator(c.box).screenshot({ path: path.join(OUT, `${c.id}_card.png`) });
    } else {
      // その日までに届いた箱 (決め手の要素の日 ≤ day) は明るく、要素だけ入った箱は点線、ほかは薄く
      await p.evaluate((day) => {
        const D = JSON.parse(document.getElementById('tt-data').textContent);
        const nodes = Object.fromEntries(D.nodes.map(n => [n.id, n]));
        for (const t of D.techs) {
          const e = document.getElementById('t-' + t.id); if (!e) continue;
          e.classList.remove('dimmed', 'hl', 'part');
          const kd = (nodes[t.key] && nodes[t.key].first) ? nodes[t.key].first.day : null;
          const any = t.elements.some(x => nodes[x] && nodes[x].first && nodes[x].first.day <= day);
          if (kd !== null && kd <= day) e.classList.add('hl'); else if (any) e.classList.add('part'); else e.classList.add('dimmed');
        }
      }, c.day);
      const r = await p.evaluate(s => { const e = document.querySelector(s); const r = e.getBoundingClientRect(); window.scrollTo(0, r.top + scrollY - 10); return true; }, c.tree || '#tree-tech');
      await p.waitForTimeout(200);
      await p.screenshot({ path: path.join(OUT, `${c.id}_card.png`), clip: { x: 0, y: 0, width: 640, height: 700 } });
    }
  }
  await b.close();
})();
