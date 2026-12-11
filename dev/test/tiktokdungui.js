// Giao diện tạm dừng Đăng TikTok trên máy con (fen 11/12): node tiktokdungui.js '{"tok","jid"}' (tiktokkhach.py tự gọi khi đang tạm dừng)
const { chromium } = require('playwright');
const d = JSON.parse(process.argv[2]);
(async () => {
  const b = await chromium.launch({ args: ['--host-resolver-rules=MAP poly-thu.example 127.0.0.1'] }); const loi = [], out = {};
  const q = await (await b.newContext({ viewport: { width: 1280, height: 900 }, extraHTTPHeaders: { 'X-Poly-Khach': d.tok } })).newPage();
  await q.context().addCookies([{ name: 'pdb_k', value: d.tok, url: 'http://poly-thu.example:8791' }]);
  q.on('pageerror', e => loi.push('khach: ' + e.message));
  await q.goto('http://poly-thu.example:8791/'); await q.waitForTimeout(2500);
  await q.evaluate(id => openJob(id), d.jid); await q.waitForTimeout(2500);
  Object.assign(out, await q.evaluate(() => { const n = document.querySelector('#bDang'); const pn = document.querySelector('.post .pst');
    return { nut: n ? n.textContent : null, nut_mo: n ? n.disabled : null, bao: pn ? pn.textContent : '' }; }));
  const p = await b.newPage({ viewport: { width: 1280, height: 900 } }); p.on('pageerror', e => loi.push('admin: ' + e.message));
  await p.goto('http://127.0.0.1:8790/'); await p.waitForTimeout(2500);
  await p.evaluate(() => chungDlg()); await p.waitForTimeout(2500);
  Object.assign(out, await p.evaluate(() => { const o = document.querySelector('#chTiktok'); return { o_tich: o ? o.checked : null, o_bao: o ? o.closest('#chSt').textContent : '' }; }));
  out.loi = loi; console.log(JSON.stringify(out)); await b.close();
})();
