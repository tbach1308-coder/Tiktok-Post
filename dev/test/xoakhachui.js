// Giao diện giới hạn xoá bài máy con (fen 8/12): node xoakhachui.js '{"tok","a","d","s"}' (xoakhach.py tự gọi)
// a = bài máy con 8 ngày, d = bài máy con hôm nay, s = bài máy shop 8 ngày
const { chromium } = require('playwright');
const d = JSON.parse(process.argv[2]);
(async () => {
  const b = await chromium.launch({ args: ['--host-resolver-rules=MAP poly-thu.example 127.0.0.1'] }); const loi = []; const out = {};
  const xem = async (p, id, pre) => {
    // 🗑 cột trái dùng đúng hàm xoaKhoa() với dòng bài trong danh sách (dòng có thể đang ở tab / lọc máy khác nên không dò DOM)
    out[pre + '_xoa'] = await p.evaluate(id => { const j = S.jobs.find(x => x.id === id); return j ? j.status !== 'dang-chay' && !xoaKhoa(j) : 'khong-co'; }, id);
    await p.evaluate(id => { document.querySelectorAll('.menu').forEach(x => x.remove()); openJob(id); }, id); await p.waitForTimeout(1500);
    await p.evaluate(() => { const b = document.querySelector('#bMore'); if (b) b.click(); }); await p.waitForTimeout(300);
    const m2 = await p.evaluate(() => { const x = document.querySelector('.menu [data-a="del"]'); return x ? { d: x.disabled, t: x.title } : null; });
    out[pre + '_menu'] = m2 ? (m2.d ? 'disabled' : 'on') : 'khong-thay'; out[pre + '_menu_title'] = m2 ? m2.t : '';
    const dong = await p.evaluate(id => [...document.querySelectorAll('[data-xj]')].map(x => x.dataset.xj).includes(id), id);
    out[pre + '_dom'] = dong;
  };
  const q = await (await b.newContext({ viewport: { width: 1280, height: 860 }, extraHTTPHeaders: { 'X-Poly-Khach': d.tok } })).newPage();
  await q.context().addCookies([{ name: 'pdb_k', value: d.tok, url: 'http://poly-thu.example:8791' }]);
  q.on('pageerror', e => loi.push('khach: ' + e.message));
  await q.goto('http://poly-thu.example:8791/'); await q.waitForTimeout(2500);
  await xem(q, d.a, 'k_a'); await xem(q, d.d, 'k_d');
  const p = await b.newPage({ viewport: { width: 1280, height: 860 } }); p.on('pageerror', e => loi.push('admin: ' + e.message));
  await p.goto('http://127.0.0.1:8790/'); await p.waitForTimeout(2500);
  out.s_a_xoa = await p.evaluate(id => { const j = S.jobs.find(x => x.id === id); return j ? !xoaKhoa(j) : 'khong-co'; }, d.a);
  await xem(p, d.s, 's_s');
  out.loi = loi; console.log(JSON.stringify(out)); await b.close();
})();
