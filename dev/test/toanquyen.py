# fen 11/12 "them máy con chạy ổn hết chưa cấp full như máy chính", chọn "Toàn quyền như máy shop" + "Chỉ DESKTOP-0L5UJUJ":
# máy dùng chung fen tích 👑 Toàn quyền ở ⇄ Dùng chung: thấy / sửa / xoá bài mọi máy (cả bài quá 1 tuần), Vẫn dựng bài trùng,
# quy tắc, 📊 Số bài, cập nhật kho, Đăng TikTok dù máy con tạm dừng; vẫn KHÔNG: quản lý dùng chung, Remote, mở thư mục / tắt app.
#   cd /home/claude/bug3 && POLY_THUNG_RAC=/home/claude/bug3/thungrac bash reset.sh && python3 toanquyen.py
import json, os, subprocess, time, urllib.request, urllib.error
APP = 'http://127.0.0.1:8790'; K = 'http://127.0.0.1:8791'; G = '/home/claude/bug3/tgl'; HERE = os.path.dirname(os.path.abspath(__file__))
EXT = 'chrome-extension://abcdefghijklmnopabcdefghijklmnop'
ok = [0, 0]


def check(n, c, x=''):
    ok[0 if c else 1] += 1
    print(('✓ ' if c else '✗ ') + n, '' if c else str(x)[:400])


def req(base, path, d=None, h=None):
    r = urllib.request.Request(base + path, data=json.dumps(d).encode() if d is not None else None,
                               headers=dict({'Content-Type': 'application/json'}, **(h or {})))
    try:
        with urllib.request.urlopen(r, timeout=60) as f:
            b = f.read()
            try:
                return dict(json.loads(b or b'{}'), _code=f.status)
            except Exception:
                return {'_code': f.status, '_raw': len(b)}
    except urllib.error.HTTPError as e:
        b = e.read()
        try:
            return dict(json.loads(b or b'{}'), _code=e.code)
        except Exception:
            return {'_code': e.code}


def cho_xong(base, jid, h=None, n=90):
    j = {}
    for _ in range(n):
        j = req(base, '/api/job/' + jid, h=h).get('job') or {}
        if j.get('status') in ('xong', 'loi', 'dung'):
            return j
        time.sleep(1)
    return j


def sua_job(jid, **kw):
    f = os.path.join(G, 'jobs', jid, 'job.json')
    j = json.load(open(f, encoding='utf-8'))
    j.update(kw)
    json.dump(j, open(f, 'w', encoding='utf-8'), ensure_ascii=False)
    time.sleep(1.1)


def prompt_co_khoa(jid):
    d = os.path.join(G, 'jobs', jid)
    return any('LƯU Ý QUYỀN' in open(os.path.join(d, f), encoding='utf-8').read() for f in os.listdir(d) if f.startswith('prompt-'))


k = int(time.time()) % 100000
req(APP, '/api/chung', {"bat": True})
for _ in range(20):
    r = req(APP, '/api/chung')
    if r['chay']:
        break
    time.sleep(0.5)
HOST = r['url'].split('//')[1]


def vao(ten):
    ma = req(APP, '/api/chung', {"ma_moi": True})['ma']
    return req(K, '/api/chung/vao', {"ma": ma, "ten": ten}, h={'Host': HOST})['token']


TW, TB = vao("DESKTOP-0L5UJUJ thử"), vao("Mac mini thử")
W, B = {'Host': HOST, 'X-Poly-Khach': TW}, {'Host': HOST, 'X-Poly-Khach': TB}
WID = req(K, '/api/chung/toi', h=W)['id']
jb = req(K, '/api/run', {"kenh": "ipad", "brief": "Bìa: BÀI MÁY MAC %d\nSlide 2 – Ý B %d\nabc" % (k, k), "theme_ps": "phang-xanh-dem"}, h=B)['id']
jc = req(K, '/api/run', {"kenh": "laptop", "brief": "Bìa: BÀI MAC CŨ %d\nSlide 2 – Ý C %d\nabc" % (k, k), "theme_ps": "phang-xanh-dem"}, h=B)['id']
js = req(APP, '/api/run', {"kenh": "laptop", "brief": "Bìa: BÀI MÁY SHOP %d\nSlide 2 – Ý S %d\nabc" % (k, k)})['id']
for x, h in ((jb, B), (jc, B)):
    cho_xong(K, x, h=h)
cho_xong(APP, js)
req(K, '/api/job/%s/caption' % jb, {"text": "Caption bài máy Mac #ipad\nComment ghim: hỏi gì cứ hỏi"}, h=B)
sua_job(jc, created=time.time() - 8 * 86400)

# 1) chưa toàn quyền: như máy con thường
t = req(K, '/api/chung/toi', h=W)
check('chưa tích: /api/chung/toi full = false', t.get('full') is False, t)
check('chưa tích: không mở được bài máy khác', req(K, '/api/job/' + jb, h=W)['_code'] == 404)
check('chưa tích: danh sách không có bài máy khác', not any(x['id'] in (jb, js) for x in req(K, '/api/jobs', h=W)['jobs']))
check('chưa tích: 📊 Số bài bị chặn', req(K, '/api/thong-ke', h=W)['_code'] == 403)
check('chưa tích: quy tắc bị chặn', req(K, '/api/quy-tac', {"text": "x"}, h=W)['_code'] == 403)

# 2) máy shop tích 👑 Toàn quyền cho máy Win
r = req(APP, '/api/chung', {"full": {"may": WID, "bat": True}})
check('máy shop bật toàn quyền: danh sách máy ghi full', any(x['id'] == WID and x.get('full') for x in r.get('may') or []), r.get('may'))
check('máy kia không bị bật theo', not any(x['id'] != WID and x.get('full') for x in r.get('may') or []), r.get('may'))
lg = open(G + '/app-log.txt', encoding='utf-8', errors='replace').read()
check('app-log ghi bật toàn quyền', 'toan quyen' in lg and 'BAT' in lg)
t = req(K, '/api/chung/toi', h=W)
check('máy Win: /api/chung/toi full = true', t.get('full') is True, t)
jl = req(K, '/api/jobs', h=W)
check('máy Win thấy bài mọi máy (máy Mac + máy shop)', {jb, js} <= {x['id'] for x in jl['jobs']}, [x['id'] for x in jl['jobs']][:6])
check('/api/jobs báo full cho máy Win', jl.get('full') is True)
v = req(K, '/api/job/' + jb, h=W)
check('máy Win mở được bài máy Mac (slide)', v['_code'] == 200 and v.get('slides'), v.get('_code'))
f = (v.get('slides') or [{}])[0]
fp = f.get('path') if isinstance(f, dict) else f
check('máy Win xem được ảnh slide bài máy Mac', bool(fp) and req(K, '/file?p=' + urllib.request.quote(fp), h=W)['_code'] == 200, fp)
check('máy Win sửa được bài máy shop (caption)', req(K, '/api/job/%s/caption' % js, {"text": "Caption máy shop sửa từ máy Win"}, h=W)['_code'] == 200)
check('📊 Số bài mở được', req(K, '/api/thong-ke', h=W)['_code'] == 200)
g = req(K, '/api/goi-y', h=W)
check('Gợi ý kho: bản máy shop (không phải bản xem của máy con)', g['_code'] == 200 and not g.get('khach'), g)
check('lịch sử brief thấy hết như máy shop', req(K, '/api/lich-su-brief', h=W)['_code'] == 200)
q = req(K, '/api/quy-tac', {"text": "Thử quy tắc từ máy Win %d" % k}, h=W)
check('ghi quy tắc được (không bị chặn)', q['_code'] != 403, q)

# 3) xoá bài quá 1 tuần + Vẫn dựng bài trùng
r = req(K, '/api/job/%s/xoa' % jc, {}, h=W)
check('máy Win xoá bài 8 ngày (của máy Mac): được', r['_code'] == 200 and r.get('ok'), r)
jh = req(K, '/api/run', {"kenh": "laptop", "brief": "Bìa: BÀI HẸN %d\nSlide 2 – Ý H %d\nabc" % (k, k), "theme_ps": "phang-xanh-dem", "hen_luc": time.time() + 86400}, h=B)['id']
sua_job(jh, cho_admin=True)
r = req(K, '/api/job/%s/hen' % jh, {"duyet_trung": True}, h=W)
check('máy Win bấm ▶️ Vẫn dựng bài trùng: được', r['_code'] == 200 and r.get('ok'), r)
r = req(K, '/api/job/%s/hen' % jh, {"duyet_trung": True}, h=B)
check('máy Mac (thường) không duyệt được bài trùng', r['_code'] != 200, r)

# 4) Đăng TikTok khi máy con đang tạm dừng
req(APP, '/api/chung', {"tiktok_khach": False})
check('tạm dừng: máy Mac thấy tiktok_dung', req(K, '/api/jobs', h=B).get('tiktok_dung') is True)
check('tạm dừng: máy Win không bị dừng', req(K, '/api/jobs', h=W).get('tiktok_dung') is False)
r = req(K, '/api/job/%s/tiktok-ve' % jb, {}, h=B)
check('tạm dừng: máy Mac xin vé bị chặn', r['_code'] == 400 and 'tạm dừng' in (r.get('err') or ''), r)
r = req(K, '/api/job/%s/tiktok-ve' % jb, {}, h=W)
check('tạm dừng: máy Win xin vé bài máy Mac được', r['_code'] == 200 and r.get('ve'), r)
V = {'Host': HOST, 'Origin': EXT, 'X-Poly-Ve': r.get('ve') or 'x'}
r2 = req(K, '/api/tiktok/' + jb, h=V)
check('tiện ích máy Win đọc bài bằng vé (dù đang tạm dừng)', r2['_code'] == 200 and (r2.get('caption') or '').startswith('Caption') and r2.get('files'), r2.get('_code'))
fs = r2.get('files') or []
u0 = (fs[0].get('url') if fs and isinstance(fs[0], dict) else fs[0] if fs else '') or ''
if '/file?' in u0:
    check('tiện ích máy Win tải ảnh slide bài máy Mac', req(K, '/file?' + u0.split('/file?', 1)[1], h=V)['_code'] == 200, u0)

# 5) vẫn chỉ máy shop
for path, d, ten in [('/api/chung', None, 'xem dùng chung'), ('/api/chung', {"ma_moi": True}, 'lấy mã thêm máy'),
                     ('/api/tg-lenh', {"bat": False}, 'Telegram Remote'), ('/api/tat', {}, 'tắt app'),
                     ('/api/job/%s/mo' % js, {}, 'mở thư mục trên máy shop'), ('/api/kho-web', {"x": 1}, 'tiện ích gửi kho')]:
    check('vẫn chặn: ' + ten, req(K, path, d, h=W)['_code'] == 403)

# 6) luật: bài máy Win không còn khoá luật, máy Mac vẫn khoá
jw = req(K, '/api/run', {"kenh": "ipad", "brief": "Bìa: BÀI MÁY WIN %d\nSlide 2 – Ý W %d\nabc" % (k, k), "theme_ps": "phang-xanh-dem"}, h=W)['id']
cho_xong(K, jw, h=W)
check('bài máy Win: không kèm "chỉ máy shop đổi quy tắc"', not prompt_co_khoa(jw))
check('bài máy Mac: vẫn kèm khoá quy tắc', prompt_co_khoa(jb))

# 7) máy Mac thường không đổi gì
check('máy Mac: không mở được bài máy shop', req(K, '/api/job/' + js, h=B)['_code'] == 404)
check('máy Mac: /api/chung/toi full = false', req(K, '/api/chung/toi', h=B).get('full') is False)
check('máy Mac: 📊 Số bài vẫn bị chặn', req(K, '/api/thong-ke', h=B)['_code'] == 403)

# 8) giao diện
ra = subprocess.run(['node', os.path.join(HERE, 'toanquyenui.js'), json.dumps({"tw": TW, "tb": TB, "jb": jb, "js": js, "wid": WID})],
                    capture_output=True, text=True, timeout=180)
try:
    ui = json.loads(ra.stdout.strip().splitlines()[-1])
except Exception:
    ui = {}
    print(ra.stdout[-800:], ra.stderr[-800:])
check('máy Win: chip tên ghi 👑 toàn quyền', '👑' in (ui.get('w_ten') or ''), ui.get('w_ten'))
check('máy Win: có nút 📊 Số bài', ui.get('w_tk') is True, ui)
check('máy Win: có chọn lọc bài theo máy (máy shop / máy Mac)', (ui.get('w_loc') or 0) >= 2, ui)
check('máy Win: Gợi ý kho có 🔄 Cập nhật kho', ui.get('w_quet') is True, ui)
check('máy Win: quy tắc có ô ghi + nút Ghi quy tắc', ui.get('w_qt') is True, ui)
check('máy Win: bài máy Mac có nút Đăng TikTok bấm được dù tạm dừng', ui.get('w_tt') == 'on', ui)
check('máy Win: vẫn không có nút 💻 dùng chung', ui.get('w_chung') is False, ui)
check('máy Mac: không có 📊 Số bài, không có ô ghi quy tắc', ui.get('b_tk') is False and ui.get('b_qt') is False, ui)
check('máy Mac: nút Đăng TikTok mờ khi tạm dừng', ui.get('b_tt') == 'dung', ui)
check('máy shop: ô 👑 Toàn quyền đúng từng máy', ui.get('s_full') == {"w": True, "b": False}, ui.get('s_full'))
check('bỏ tích trên máy shop: máy Win tự tải lại, hết 👑', ui.get('w_sau_bo') is False, ui)
check('không lỗi trang', not ui.get('loi'), ui.get('loi'))
req(APP, '/api/chung', {"tiktok_khach": True})

# 9) bỏ toàn quyền
r = req(APP, '/api/chung', {"full": {"may": WID, "bat": False}})
check('bỏ toàn quyền: máy Win không mở được bài máy Mac nữa', req(K, '/api/job/' + jb, h=W)['_code'] == 404)
check('bỏ toàn quyền: /api/chung/toi full = false', req(K, '/api/chung/toi', h=W).get('full') is False)
print('KẾT QUẢ: %d đạt, %d lỗi' % tuple(ok))
