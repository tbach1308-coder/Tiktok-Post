// Ảnh HEIC tự đổi sang JPG lúc gửi (fen 11/12 17h33): node heicui.js (app thử 8790 đang chạy, dùng chung bật)
// Chọn ảnh .heic ở ô ảnh bài mới, ô chat sửa brief, ô quy tắc; dán ảnh HEIC; máy con qua cổng khách. thu.heic: 800x600 (pillow-heif).
const { chromium } = require('playwright');
const path = require('path');
const HEIC = path.join(__dirname, 'thu.heic');
const ok = [0, 0];
const check = (n, c, x) => { ok[c ? 0 : 1]++; console.log((c ? '✓ ' : '✗ ') + n, c ? '' : JSON.stringify(x || '').slice(0, 300)); };
const anh = (p, bt) => p.evaluate(bt => { const a = eval(bt) || []; const x = a[a.length - 1]; return x ? new Promise(ok => { const i = new Image(); i.onload = () => ok({ten: x.name, kieu: x.data.slice(0, 15), w: i.naturalWidth, h: i.naturalHeight, n: a.length}); i.onerror = () => ok({ten: x.name, kieu: x.data.slice(0, 15), w: 0, n: a.length}); i.src = x.data; }) : null; }, bt);
(async () => {
  const b = await chromium.launch({ args: ['--host-resolver-rules=MAP poly-thu.example 127.0.0.1'] }); const loi = [];
  const p = await b.newPage({ viewport: { width: 1280, height: 860 } }); p.on('pageerror', e => loi.push(e.message));
  await p.goto('http://127.0.0.1:8790/'); await p.waitForTimeout(2500);
  check('Chromium thử không tự đọc được HEIC (đi đường bộ đổi heic2any)', await p.evaluate(async () => { try { await createImageBitmap(await (await fetch('data:image/heic;base64,AAAA')).blob()); return false; } catch (e) { return true; } }));
  await p.evaluate(() => document.querySelector('#bNew').click()); await p.waitForTimeout(1200);
  check('ô chọn ảnh nhận cả .heic', await p.evaluate(() => (document.querySelector('#file').accept || '').includes('.heic')));
  await p.setInputFiles('#file', HEIC); await p.waitForTimeout(6000);
  let a = await anh(p, 'S.form.anh');
  check('bài mới: ảnh HEIC thành JPG 800x600, tên .jpg', a && a.kieu === 'data:image/jpeg' && a.w === 800 && a.h === 600 && /\.jpg$/.test(a.ten), a);
  check('bài mới: bộ đổi chỉ tải 1 lần', await p.evaluate(() => document.querySelectorAll('script[src="/ui/heic2any.min.js"]').length) === 1);
  check('bài mới: ô ảnh hiện thumbnail', await p.evaluate(() => { const i = document.querySelector('#drop .th img'); return !!i && i.naturalWidth > 0; }));
  // dán ảnh HEIC (Ctrl+V) vào ô ảnh bài mới
  const b64 = require('fs').readFileSync(HEIC).toString('base64');
  await p.evaluate(async b64 => { const u = Uint8Array.from(atob(b64), c => c.charCodeAt(0)); const f = new File([u], 'IMG_0001.HEIC', { type: 'image/heic' });
    const dt = new DataTransfer(); dt.items.add(f); document.activeElement && document.activeElement.blur && document.activeElement.blur(); dispatchEvent(new ClipboardEvent('paste', { clipboardData: dt })); }, b64);
  await p.waitForTimeout(3000);
  a = await anh(p, 'S.form.anh');
  check('dán ảnh HEIC: thành JPG, giữ thứ tự (ảnh 2)', a && a.n === 2 && a.ten === 'IMG_0001.jpg' && a.kieu === 'data:image/jpeg' && a.w === 800, a);
  // ảnh thường vẫn như cũ
  const PNG = [path.join(__dirname, 'tgl', 'ui', 'poly.png'), path.join(__dirname, '..', '..', 'ui', 'poly.png')].find(f => require('fs').existsSync(f));
  await p.setInputFiles('#file', PNG); await p.waitForTimeout(1500);
  a = await anh(p, 'S.form.anh');
  check('ảnh PNG thường: giữ nguyên PNG', a && a.n === 3 && a.kieu === 'data:image/png;' && a.ten === 'poly.png', a);
  // file HEIC hỏng: báo lỗi, không thêm ảnh
  await p.evaluate(() => { const f = new File([new Uint8Array([1, 2, 3, 4, 5])], 'hong.heic', { type: 'image/heic' }); readFiles([f], S.form.anh, () => {}); });
  await p.waitForTimeout(3000);
  check('HEIC hỏng: không thêm ảnh, có báo', await p.evaluate(() => S.form.anh.length === 3 && /Không đổi được ảnh «hong\.heic»/.test(document.body.innerText)), await p.evaluate(() => S.form.anh.length));
  // ô chat sửa brief
  const coChat = await p.evaluate(() => !!document.querySelector('#chatFile'));
  if (coChat) { await p.setInputFiles('#chatFile', HEIC); await p.waitForTimeout(4000); a = await anh(p, 'S.form._chatAnh');
    check('ô chat sửa brief: HEIC thành JPG', a && a.kieu === 'data:image/jpeg' && a.w === 800, a); }
  // ô quy tắc
  await p.evaluate(() => document.querySelector('#bQt').click()); await p.waitForTimeout(800);
  await p.setInputFiles('#qtFile', HEIC); await p.waitForTimeout(4000); a = await anh(p, 'QT.anh');
  check('ô quy tắc: HEIC thành JPG', a && a.kieu === 'data:image/jpeg' && a.w === 800, a);
  await p.evaluate(() => document.querySelector('#qtDong')?.click());
  // máy con qua cổng khách (tải bộ đổi qua đường nối)
  if (process.argv[2]) {
    const q = await (await b.newContext({ viewport: { width: 1280, height: 860 }, extraHTTPHeaders: { 'X-Poly-Khach': process.argv[2] } })).newPage();
    await q.context().addCookies([{ name: 'pdb_k', value: process.argv[2], url: 'http://poly-thu.example:8791' }]);
    q.on('pageerror', e => loi.push('khach: ' + e.message));
    await q.goto('http://poly-thu.example:8791/'); await q.waitForTimeout(2500);
    await q.evaluate(() => document.querySelector('#bNew').click()); await q.waitForTimeout(1200);
    await q.setInputFiles('#file', HEIC); await q.waitForTimeout(6000);
    a = await anh(q, 'S.form.anh');
    check('máy con: HEIC thành JPG 800x600', a && a.kieu === 'data:image/jpeg' && a.w === 800 && a.h === 600, a);
  }
  check('không lỗi trang', !loi.length, loi);
  console.log(ok[0] + ' đạt, ' + ok[1] + ' lỗi'); await b.close(); process.exit(ok[1] ? 1 : 0);
})();
