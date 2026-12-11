// Giao diện 👑 Toàn quyền (fen 11/12): node toanquyenui.js '{"tw","tb","jb","js","wid"}' (toanquyen.py tự gọi, Đăng TikTok máy con đang tạm dừng)
// tw = máy Win (toàn quyền), tb = máy Mac (thường), jb = bài iPad máy Mac, js = bài máy shop
const { chromium } = require('playwright');
const d = JSON.parse(process.argv[2]);
(async () => {
  const b = await chromium.launch({ args: ['--host-resolver-rules=MAP poly-thu.example 127.0.0.1'] }); const loi = []; const out = {};
  const khach = async (tok, ten) => {
    const p = await (await b.newContext({ viewport: { width: 1280, height: 860 }, extraHTTPHeaders: { 'X-Poly-Khach': tok } })).newPage();
    await p.context().addCookies([{ name: 'pdb_k', value: tok, url: 'http://poly-thu.example:8791' }]);
    p.on('pageerror', e => loi.push(ten + ': ' + e.message));
    await p.goto('http://poly-thu.example:8791/'); await p.waitForTimeout(2500); return p;
  };
  const nutTT = async (p, id) => {
    await p.evaluate(id => openJob(id), id); await p.waitForTimeout(1800);
    return p.evaluate(() => { const x = document.querySelector('#bDang'); return !x ? 'khong-thay' : (x.disabled || /tạm dừng/.test(x.textContent)) ? 'dung' : 'on'; });
  };
  const qt = async p => {
    await p.evaluate(() => document.querySelector('#bQt').click()); await p.waitForTimeout(800);
    const r = await p.evaluate(() => !!document.querySelector('#qtText') && !!document.querySelector('#qtGhi'));
    await p.evaluate(() => document.querySelector('#qtDong')?.click()); await p.waitForTimeout(300); return r;
  };
  const w = await khach(d.tw, 'win');
  out.w_ten = await w.evaluate(() => document.querySelector('#khc')?.textContent || '');
  out.w_tk = await w.evaluate(() => { const x = document.querySelector('#bThongKe'); return !!x && getComputedStyle(x).display !== 'none'; });
  out.w_chung = await w.evaluate(() => { const x = document.querySelector('#bChung'); return !!x && getComputedStyle(x).display !== 'none'; });
  out.w_loc = await w.evaluate(() => document.querySelectorAll('#sbMaySel option').length - 1);
  out.w_qt = await qt(w);
  out.w_tt = await nutTT(w, d.jb);
  await w.evaluate(() => document.querySelector('#bNew').click()); await w.waitForTimeout(2500);
  out.w_quet = await w.evaluate(() => !!document.querySelector('#gyQuet'));
  const m = await khach(d.tb, 'mac');
  out.b_tk = await m.evaluate(() => { const x = document.querySelector('#bThongKe'); return !!x && getComputedStyle(x).display !== 'none'; });
  out.b_qt = await qt(m);
  out.b_tt = await nutTT(m, d.jb);
  // máy shop: ô 👑 Toàn quyền trong ⇄ Dùng chung, bỏ tích máy Win
  const s = await b.newPage({ viewport: { width: 1280, height: 860 } }); s.on('pageerror', e => loi.push('admin: ' + e.message));
  await s.goto('http://127.0.0.1:8790/'); await s.waitForTimeout(2500);
  await s.evaluate(() => document.querySelector('#bChung').click()); await s.waitForTimeout(2000);
  out.s_full = await s.evaluate(wid => { const r = {}; document.querySelectorAll('[data-full]').forEach(x => { r[x.dataset.full === wid ? 'w' : 'b'] = x.checked; }); return r; }, d.wid);
  await s.evaluate(wid => { const x = document.querySelector(`[data-full="${wid}"]`); x.checked = false; x.dispatchEvent(new Event('change')); }, d.wid);
  await s.waitForTimeout(1500);
  // máy Win: lượt hỏi bài kế tiếp thấy bị bỏ toàn quyền -> tự tải lại trang khi rảnh
  await w.evaluate(() => { document.querySelectorAll('.modal').forEach(x => x.remove()); document.activeElement?.blur(); });
  for (let i = 0; i < 20; i++) { await w.waitForTimeout(1000); try { if (await w.evaluate(() => typeof FULL !== 'undefined' && FULL === false && !!S.khach)) break; } catch (e) {} }
  out.w_sau_bo = await w.evaluate(() => FULL).catch(() => 'loi');
  out.loi = loi; console.log(JSON.stringify(out)); await b.close();
})();
