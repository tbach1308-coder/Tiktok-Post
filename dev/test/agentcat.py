# fen 1/12 13h14 "chạy xong không xem được": bài dựng bằng Photoshop báo Xong mà chưa có slide. Claude giao agent tải ảnh chạy nền
# rồi chờ; Claude Code chạy ngầm (-p) chỉ chờ agent nền 10 phút sau lượt cuối rồi cắt ("Background tasks still running 10m ...").
# Sửa: app cho chờ 40 phút (CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS), lượt bị cắt agent / dựng xong mà chưa có slide -> dừng giữa
# chừng (đỏ) + tự Chạy tiếp 1 lần (lượt tự chạy tiếp lại dừng thì để fen bấm). Claude giả: brief AGENTCAT / KHONGSLIDE, file FAKE_AGENTCAT.
#   cd /home/claude/bug3 && bash reset.sh && python3 agentcat.py
import json, os, time, urllib.request, urllib.error
A = 'http://127.0.0.1:8790'; G = '/home/claude/bug3/tgl'
ok = [0, 0]


def check(n, c, x=''):
    ok[0 if c else 1] += 1
    print(('✓ ' if c else '✗ ') + n, '' if c else x)


def req(p, d=None):
    r = urllib.request.Request(A + p, data=json.dumps(d).encode() if d is not None else None, headers={'Content-Type': 'application/json'})
    try:
        return json.loads(urllib.request.urlopen(r, timeout=60).read())
    except urllib.error.HTTPError as e:
        return dict(json.loads(e.read() or b'{}'), _code=e.code)


def log_co(chu, tu):
    return next((l for l in open(G + '/app-log.txt', encoding='utf-8', errors='replace').read().splitlines()[-500:] if chu in l and l[:19] >= tu), '')


def job(jid):
    v = req('/api/job/' + jid)
    try:      # chi tiết từng lượt (kết quả, lý do, tự chạy tiếp) chỉ có trong job.json
        v['job']['runs'] = json.load(open(os.path.join(G, 'jobs', jid, 'job.json'), encoding='utf-8')).get('runs') or []
    except Exception:
        v['job']['runs'] = []
    return v


def cho(jid, dk, n=90):
    for _ in range(n):
        v = job(jid)
        if dk(v):
            return v
        time.sleep(1)
    return job(jid)


def chay(brief):
    r = req('/api/run', {"kenh": "laptop", "brief": brief})
    return r.get('id'), r


CAT = os.path.join(G, 'FAKE_AGENTCAT')
if os.path.exists(CAT):
    os.remove(CAT)
t0 = time.strftime('%Y-%m-%d %H:%M:%S'); k = int(time.time()) % 100000

# 1) agent nền bị cắt ở lượt dựng -> dừng giữa chừng + tự Chạy tiếp -> xong có slide
jid, r = chay("Bìa: GIÁ THÁNG 12 AGENTCAT %d\nSlide 2: x" % k)
check('bắt đầu dựng', bool(jid), r)
v = cho(jid, lambda v: len(v['job'].get('runs') or []) >= 2 or v['job']['status'] in ('xong',) and len(v['job'].get('runs') or []) == 1, 60)
r1 = (v['job'].get('runs') or [{}])[0]
check('lượt 1 không báo Xong: dừng giữa chừng, lý do agent bị cắt', r1.get('ket_qua') == 'loi' and 'agent "Tải ảnh Omen, TUF, nền mờ" chạy quá 10 phút' in (r1.get('ly_do') or ''), r1)
check('nhật ký: dung do + tu chay tiep', log_co('dung do %s luot 1: agent nen bi cat' % jid, t0) and log_co('tu chay tiep %s sau luot 1' % jid, t0), log_co(jid, t0))
v = cho(jid, lambda v: v['job']['status'] == 'xong', 90)
rs = v['job'].get('runs') or []
check('tự Chạy tiếp 1 lần (lượt 2 "Tự chạy tiếp", chạy tiếp phiên cũ)', len(rs) == 2 and rs[1].get('kind') == 'tiep' and rs[1].get('label') == 'Tự chạy tiếp' and rs[1].get('tu_tiep') and rs[1].get('resume'), rs)
check('lượt tự chạy tiếp xong: bài Xong, có slide', v['job']['status'] == 'xong' and len(v.get('slides') or []) >= 1, (v['job']['status'], len(v.get('slides') or [])))
check('Claude chạy với chờ agent nền 40 phút (2400000 ms)', open(G + '/env-bg.txt').read().strip() == '2400000', open(G + '/env-bg.txt').read())
ev = [e for e in v.get('events') or [] if e.get('k') in ('done', 'warn', 'err', 'info')]
check('dòng sự kiện không có "Xong lượt này" ở lượt 1', not any(e.get('k') == 'done' and e.get('r') == 1 for e in v.get('events') or []), ev[-6:])

# 2) lượt tự chạy tiếp cũng bị cắt -> dừng, không tự chạy tiếp lần 2
open(CAT, 'w').close()
jid2, _ = chay("Bìa: CẮT HOÀI %d\nSlide 2: x" % k)
v = cho(jid2, lambda v: len(v['job'].get('runs') or []) >= 2 and v['job']['status'] != 'dang-chay', 90)
time.sleep(6)
v = job(jid2); rs = v['job'].get('runs') or []
check('tự chạy tiếp cũng bị cắt: dừng giữa chừng, chỉ 2 lượt (không lặp)', v['job']['status'] == 'loi' and len(rs) == 2 and rs[1].get('ket_qua') == 'loi', [(x.get('label'), x.get('ket_qua')) for x in rs])
check('lý do hiện ở bài (để fen bấm Chạy tiếp)', 'bị Claude Code cắt' in (v.get('ly_do') or v['job'].get('loi_chay') or ''), (v.get('ly_do'), v['job'].get('loi_chay')))
check('nhật ký lượt 2 không tự chạy tiếp nữa', log_co('dung do %s luot 2' % jid2, t0) and not log_co('tu chay tiep %s sau luot 2' % jid2, t0))
os.remove(CAT)
# fen bấm Chạy tiếp tay: chạy được, xong
req('/api/job/%s/chay-lai' % jid2, {"tiep": True})
v = cho(jid2, lambda v: v['job']['status'] == 'xong', 60)
check('fen bấm Chạy tiếp: xong', v['job']['status'] == 'xong' and len(v['job'].get('runs') or []) == 3, [(x.get('label'), x.get('ket_qua')) for x in v['job'].get('runs') or []])

# 3) dựng xong mà chưa có slide (không có agent bị cắt) -> cũng dừng giữa chừng + tự chạy tiếp
jid3, _ = chay("Bìa: KHONGSLIDE %d\nSlide 2: x" % k)
v = cho(jid3, lambda v: v['job']['status'] == 'xong', 90)
rs = v['job'].get('runs') or []
check('chưa có slide: lượt 1 dừng giữa chừng "chưa dựng được slide nào", tự chạy tiếp xong',
      len(rs) == 2 and rs[0].get('ket_qua') == 'loi' and 'chưa dựng được slide nào' in (rs[0].get('ly_do') or '') and v['job']['status'] == 'xong', [(x.get('label'), x.get('ket_qua'), x.get('ly_do')) for x in rs])

# 4) bài bình thường: 1 lượt, Xong, không đụng gì
jid4, _ = chay("Bìa: BÀI THƯỜNG %d\nSlide 2: x" % k)
v = cho(jid4, lambda v: v['job']['status'] != 'dang-chay', 90)
check('bài thường: Xong 1 lượt', v['job']['status'] == 'xong' and len(v['job'].get('runs') or []) == 1, (v['job']['status'], len(v['job'].get('runs') or [])))
print('KẾT QUẢ: %d đạt, %d lỗi' % tuple(ok))
