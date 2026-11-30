// fen 30/11 12h11 "sao bài nháp máy con mất hết rồi": máy con mở app bằng link Cloudflare, link đổi mỗi lần máy shop khởi động lại
// -> trình duyệt như mới (chỉ có 1 nháp trống vừa tạo) -> trước đây trang đẩy nháp trống lên đè hết nháp trên máy.
// Thử trang (chung code với máy con): trình duyệt trống mở app -> lấy nháp trên máy, không đè; trình duyệt có nháp mới hơn
// -> đẩy lên nhưng vẫn giữ nháp có chữ chỉ máy có.   cd /home/claude/bug3 && bash reset.sh && node nhapdeui.js
const { chromium } = require('playwright');
const A = 'http://127.0.0.1:8790';
let ok = 0, bad = 0; const check = (n, c, x) => { c ? ok++ : bad++; console.log((c ? '✓ ' : '✗ ') + n + (c ? '' : ' ' + JSON.stringify(x))); };
const api = async (p, d) => (await fetch(A + p, d ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(d) } : {})).json();
(async () => {
  const t = Date.now(), id1 = 'nU1' + (t % 99999), id2 = 'nU2' + (t % 99999);
  await api('/api/nhap', { ds: [{ id: id1, kenh: 'laptop', brief: 'Bìa: TIPS PART 2 THỬ', t: t - 60000 }, { id: id2, kenh: 'ipad', chude: 'Chủ đề iPad thử', t: t - 50000 }], cur: id1 });
  const b = await chromium.launch();
  // 1) trình duyệt hoàn toàn mới (như link máy con vừa đổi)
  const c1 = await b.newContext({ viewport: { width: 1386, height: 990 } }); const p = await c1.newPage();
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto(A + '/#moi'); await p.waitForSelector('#bNew', { timeout: 15000 }); await p.waitForTimeout(1800);
  const sv = await api('/api/nhap');
  check('trình duyệt mới mở app: nháp trên máy còn đủ (không bị nháp trống đè)', sv.ds.some(x => x.id === id1) && sv.ds.some(x => x.id === id2), sv.ds.map(x => x.id));
  const tr = await p.evaluate(() => S.nhap.ds.map(x => x.id));
  check('trang hiện nháp của máy', tr.includes(id1) && tr.includes(id2), tr);
  // 2) trình duyệt có nháp riêng mới hơn + máy có nháp mà trình duyệt chưa có -> gộp, đẩy lên đủ
  const id3 = 'nU3' + (t % 99999);
  await p.evaluate(([id3]) => { localStorage.setItem('poly-nhap-ds', JSON.stringify({ ds: [{ id: id3, kenh: 'laptop', brief: 'Bìa: NHÁP CHỈ TRÌNH DUYỆT', t: Date.now() }], cur: id3 })); }, [id3]);
  await p.reload(); await p.waitForSelector('#bNew', { timeout: 15000 }); await p.waitForTimeout(1800);
  const sv2 = await api('/api/nhap'), ids = sv2.ds.map(x => x.id);
  check('trình duyệt mới hơn: đẩy lên nhưng giữ nháp chỉ máy có', ids.includes(id1) && ids.includes(id2) && ids.includes(id3), ids);
  check('trang có đủ 3 nháp', await p.evaluate(([a, b2, c]) => [a, b2, c].every(i => S.nhap.ds.some(x => x.id === i)), [id1, id2, id3]));
  // 3) máy mới hơn (máy khác vừa sửa): lấy bản trên máy như cũ
  await api('/api/nhap', { ds: [{ id: id1, kenh: 'laptop', brief: 'Bìa: TIPS PART 2 ĐÃ SỬA', t: Date.now() + 5000 }], cur: id1 });
  await p.reload(); await p.waitForSelector('#bNew', { timeout: 15000 }); await p.waitForTimeout(1500);
  check('máy mới hơn: trang lấy bản trên máy', await p.evaluate(([a]) => (S.nhap.ds.find(x => x.id === a) || {}).brief === 'Bìa: TIPS PART 2 ĐÃ SỬA', [id1]));
  // 4) Lịch sử brief: nháp bị mất ghi rõ
  await api('/api/nhap', { ds: [{ id: 'nU9' + (t % 99999), kenh: 'laptop', t: Date.now() + 9000 }], cur: '' });
  await p.click('#bLs'); await p.waitForSelector('#lsL .lshd', { timeout: 10000 }); await p.waitForTimeout(400);
  const txt = await p.evaluate(() => document.querySelector('#lsL').innerText);
  check('Lịch sử brief: dòng "Nháp bị mất (app tự cất lại)"', /Nháp bị mất \(app tự cất lại\)/.test(txt), txt.slice(0, 400));
  check('không lỗi trang', !errs.length, errs);
  await b.close();
  console.log('\n' + ok + ' đạt, ' + bad + ' lỗi'); process.exit(bad ? 1 : 0);
})();
