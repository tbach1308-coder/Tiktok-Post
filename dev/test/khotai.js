// fen 10/12 11h00 "sao kho máy nhảy update quài": có hôm tiện ích đọc trang kho Polysto lúc bảng chưa tải hết (chỉ được 9 laptop / 14 iPad
// đầu bảng thay vì 21 / 23). kho.js 0.13.4: đợi bảng đứng yên 3 giây + hết vòng xoay, kéo xuống cuối bảng cho trang tải thêm, trang 1 ít nhất
// 8 giây mới đọc, gửi kèm số máy trang ghi. 0.13.5 (thử thật 12h13: bảng kho là bảng cuộn ảo, chỉ vẽ ~10 dòng đang thấy): cuộn từ đầu tới
// cuối gom mọi dòng, dò cột # cho đủ. Trang kho giả (Playwright), không cần app thử:  node khotai.js
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const KHO = fs.readFileSync(fs.existsSync(path.resolve(__dirname, '../../tiktok-ext/kho.js')) ? path.resolve(__dirname, '../../tiktok-ext/kho.js') : '/home/claude/tiktok-post/tiktok-ext/kho.js', 'utf8');
let ok = 0, bad = 0; const check = (n, c, x) => { c ? ok++ : bad++; console.log((c ? '✓ ' : '✗ ') + n + (c ? '' : ' ' + JSON.stringify(x))); };
const HD = ['#', 'TÊN MÁY & SERI', 'CẤU HÌNH', 'T.TRẠNG', 'PIN', 'GIÁ BÁN', 'HH', 'GHI CHÚ', 'TRẠNG THÁI', ''];
const TEN0 = ['Dell Precision 5550', 'Dell Precision 5690', 'Dell Precision 5760', 'Dell Precision 5760 512', 'Dell Precision 5760 1TB', 'Dell Precision 5760 1TB b',
  'Dell XPS 13 9350', 'Dell XPS 15 9520', 'Gigabyte Aorus 15', 'HP EliteBook 8 G1i', 'HP EliteBook 1040 G10', 'HP Omen 16', 'HP ZBook Fury 17 G8', 'HP ZBook Studio G7',
  'Lenovo Legion 7a 2026', 'Lenovo Legion 7a 2026 b', 'Lenovo Legion Pro 5 R9', 'Lenovo Legion Pro 5 U9', 'Lenovo LOQ 15', 'ThinkPad P1 Gen 4', 'ThinkPad P1 Gen 6'];
const TEN = TEN0.concat(['ThinkPad P1 Gen 6 b', 'ThinkPad P1 Gen 8', 'ThinkPad P14s Gen 4', 'ThinkPad P15', 'ThinkPad T16 Gen 3', 'ThinkPad X1 Extreme Gen 2',
  'Razer Blade Stealth 13', 'Razer Blade 15', 'MSI Stealth 16']);       // 30 máy: bảng thường chỉ dùng 21 dòng đầu, bảng cuộn ảo dùng đủ 30
const ROWS = TEN.map((t, i) => [String(i + 1), t + '<br>SER' + (100000 + i) + 'AB', 'i7 · 16GB', '99%', '90%', (20 + i) + '.500.000', '300.000', 'Khách ' + i, 'Tồn kho', 'Sửa']);
// kieu: tai-dan (9 dòng rồi 3,5 giây sau thêm 12) / cuon (khung cuộn, kéo xuống cuối mới tải thêm 6 dòng) / xoay (9 dòng + vòng xoay 10 giây rồi đủ) / ngan (4 dòng)
const trang = kieu => `<!doctype html><meta charset=utf-8><title>POLY Store</title><style>#k{height:260px;overflow:auto}td{padding:6px}</style><body>
<div><button>Tất cả (40)</button><button>Tồn kho (${kieu === 'ngan' ? 4 : kieu === 'ao' ? 30 : 21})</button><button>Đã bán (19)</button></div><div id=k>Đang tải...</div><div id=xoay></div><script>
const HD = ${JSON.stringify(HD)}, R = ${JSON.stringify(ROWS)}, KIEU = ${JSON.stringify(kieu)};
let n = 0; window.__tai = [];
function ve(m){ n = m; window.__tai.push([m, Date.now()]); document.getElementById('k').innerHTML = '<table><thead><tr>' + HD.map(h => '<th>' + h + '</th>').join('') + '</tr></thead><tbody>' +
  R.slice(0, m).map(r => '<tr>' + r.map(c => '<td>' + c + '</td>').join('') + '</tr>').join('') + '</tbody></table>'; }
if (KIEU === 'tai-dan') { setTimeout(() => ve(9), 1000); setTimeout(() => ve(21), 4500); }
if (KIEU === 'ngan') setTimeout(() => ve(4), 1000);
if (KIEU === 'xoay') { setTimeout(() => { ve(9); document.getElementById('xoay').innerHTML = '<div class="animate-spin" style="width:20px;height:20px;border:2px solid #333"></div>'; }, 1000);
  setTimeout(() => { ve(21); document.getElementById('xoay').innerHTML = ''; }, 11000); }
// bảng cuộn ảo (như kho Polysto thật): 30 dòng, mỗi dòng cao 40px, chỉ vẽ ~9 dòng quanh chỗ đang cuộn, dòng đệm trên / dưới giữ chiều cao
if (KIEU === 'ao') { const k = document.getElementById('k'); const H = 40, N = 30;
  const veAo = () => { const dau = Math.max(0, Math.floor(k.scrollTop / H) - 1), cuoi = Math.min(N, dau + 9);
    const tb = k.querySelector('tbody'); tb.innerHTML = '<tr style="height:' + dau * H + 'px"></tr>' + R.slice(dau, cuoi).map(r => '<tr style="height:' + H + 'px">' + r.map(c => '<td>' + c + '</td>').join('') + '</tr>').join('') + '<tr style="height:' + (N - cuoi) * H + 'px"></tr>'; };
  setTimeout(() => { k.innerHTML = '<table><thead><tr>' + HD.map(h => '<th>' + h + '</th>').join('') + '</tr></thead><tbody></tbody></table>'; veAo(); k.addEventListener('scroll', () => requestAnimationFrame(veAo)); window.__tai.push([9, Date.now()]); }, 1000); }
if (KIEU === 'cuon') { setTimeout(() => ve(9), 1000); const k = document.getElementById('k');
  k.addEventListener('scroll', () => { if (n < 21 && k.scrollTop + k.clientHeight >= k.scrollHeight - 20 && !window.__dang) { window.__dang = 1;
    setTimeout(() => { const top = k.scrollTop; ve(Math.min(21, n + 6)); k.scrollTop = top; window.__dang = 0; }, 800); } }); }
</script>`;
(async () => {
  const b = await chromium.launch(); const errs = [];
  for (const kieu of ['ao', 'tai-dan', 'cuon', 'xoay', 'ngan']) {
    const ctx = await b.newContext({ viewport: { width: 1280, height: 700 } });
    await ctx.route('https://app.polystorevn.com/**', rt => rt.fulfill({ status: 200, contentType: 'text/html; charset=utf-8', body: trang(kieu) }));
    await ctx.addInitScript(KHO => {
      Object.defineProperty(window, 'chrome', { value: { runtime: { sendMessage: m => { if (m && m.data && m.data.tt !== 'vao') window.__kho = m; return Promise.resolve({}); } } }, configurable: true });
      window.__bd = Date.now(); new Function(KHO)();
    }, KHO);
    const p = await ctx.newPage(); p.on('pageerror', e => errs.push(kieu + ': ' + e.message));
    await p.goto('https://app.polystorevn.com/kho-may?loai=LAPTOP#poly_kho=abcdef123456&k=laptop');
    await p.waitForFunction(() => window.__kho, null, { timeout: 60000 }).catch(() => {});
    const r = await p.evaluate(() => ({ d: (window.__kho || {}).data || {}, giay: (Date.now() - window.__bd) / 1000, tai: window.__tai }));
    const n = (r.d.rows || []).length, can = kieu === 'ngan' ? 4 : kieu === 'ao' ? 30 : 21;
    const tg = k => ((r.d.tong || []).find(x => x.kieu === k) || {}).so;
    if (kieu === 'ao') {
      check('bảng cuộn ảo (chỉ vẽ ~9 dòng đang thấy, như kho Polysto): cuộn từ đầu tới cuối, đọc đủ 30 máy, đúng thứ tự', n === 30 && r.d.rows[0].ten === 'Dell Precision 5550' && r.d.rows[29].ten === 'MSI Stealth 16', { n, dau: (r.d.rows[0] || {}).ten, cuoi: (r.d.rows[29] || {}).ten });
      check('cuộn ảo: cột # đủ 1..30, không sót (gửi kèm để nhật ký ghi)', tg('dòng gom') === 30 && tg('# lớn nhất') === 30 && tg('# sót') === 0, r.d.tong);
    }
    if (kieu === 'tai-dan') check('bảng tải dần (9 dòng, 3,5 giây sau đủ 21): đọc đủ 21 máy', n === can, { n, tai: r.tai });
    if (kieu === 'cuon') check('bảng trong khung cuộn, kéo xuống cuối mới tải thêm: kéo tới hết, đọc đủ 21 máy', n === can && r.d.cuon >= 2, { n, cuon: r.d.cuon });
    if (kieu === 'xoay') check('còn vòng xoay đang tải 10 giây: chờ hết xoay, đọc đủ 21 máy', n === can && r.giay >= 11, { n, giay: r.giay });
    if (kieu === 'ngan') {
      check('bảng 4 máy (không tải thêm): đọc 4 máy, bảng hiện ít nhất 8 giây mới đọc', n === 4 && r.d.giay >= 9, { n, giay: r.d.giay });
      check('bảng ngắn: cột # đủ 1..4', tg('# lớn nhất') === 4 && tg('# sót') === 0, r.d.tong);
    }
    check(kieu + ': gửi kèm số máy trang ghi (Tồn kho / Tất cả) + giây đọc + trạng thái tab', (r.d.tong || []).some(x => x.kieu === 'tồn kho' && x.so === can) && (r.d.tong || []).some(x => x.kieu === 'tất cả' && x.so === 40)
      && r.d.giay > 0 && /visible|hidden/.test(r.d.an || ''), { tong: r.d.tong, giay: r.d.giay, an: r.d.an });
    check(kieu + ': không chép seri, HH, ghi chú', !JSON.stringify(r.d.rows || []).match(/SER10000|300\.000|Khách/), (r.d.rows || [])[0]);
    await ctx.close();
  }
  check('không lỗi JS', errs.length === 0, errs);
  await b.close(); console.log(`\n${ok} đạt, ${bad} lỗi`); process.exit(bad ? 1 : 0);
})();
