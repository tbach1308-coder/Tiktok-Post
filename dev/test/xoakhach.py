# fen 8/12 17h43 "giới hạn thời gian xóa file bài viết là 1 tuần", chọn "Chỉ xoá được bài ≤ 1 tuần" + "Chỉ máy con":
# máy dùng chung chỉ xoá được bài làm trong 7 ngày (🗑 ẩn, ⋯ Xoá bài mờ, máy shop chặn lại lần nữa); bài hẹn dựng chưa chạy vẫn xoá được;
# máy shop xoá bài cũ như cũ.
#   cd /home/claude/bug3 && POLY_THUNG_RAC=/home/claude/bug3/thungrac bash reset.sh && python3 xoakhach.py
import json, os, subprocess, time, urllib.request, urllib.error
APP = 'http://127.0.0.1:8790'; K = 'http://127.0.0.1:8791'; G = '/home/claude/bug3/tgl'; HERE = os.path.dirname(os.path.abspath(__file__))
ok = [0, 0]


def check(n, c, x=''):
    ok[0 if c else 1] += 1
    print(('✓ ' if c else '✗ ') + n, '' if c else x)


def req(base, path, d=None, h=None):
    r = urllib.request.Request(base + path, data=json.dumps(d).encode() if d is not None else None,
                               headers=dict({'Content-Type': 'application/json'}, **(h or {})))
    try:
        with urllib.request.urlopen(r, timeout=60) as f:
            return dict(json.loads(f.read() or b'{}'), _code=f.status)
    except urllib.error.HTTPError as e:
        return dict(json.loads(e.read() or b'{}'), _code=e.code)


def cho_xong(base, jid, h=None, n=90):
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
    time.sleep(1.1)          # app nhớ bài theo giờ sửa file


k = int(time.time()) % 100000
req(APP, '/api/chung', {"bat": True})
for _ in range(20):
    r = req(APP, '/api/chung')
    if r['chay']:
        break
    time.sleep(0.5)
HOST = r['url'].split('//')[1]
ma = req(APP, '/api/chung', {"ma_moi": True})['ma']
TOK = req(K, '/api/chung/vao', {"ma": ma, "ten": "Mac mini Phú thử"}, h={'Host': HOST})['token']
T = {'Host': HOST, 'X-Poly-Khach': TOK}

TAM = 8 * 86400
a = req(K, '/api/run', {"kenh": "laptop", "brief": "XOÁ CŨ %d\nbài máy con 8 ngày\n\nSlide 2 – Ý A %d\nabc" % (k, k), "theme_ps": "phang-xanh-dem"}, h=T)['id']
d = req(K, '/api/run', {"kenh": "laptop", "brief": "XOÁ MỚI %d\nbài máy con hôm nay\n\nSlide 2 – Ý D %d\nabc" % (k, k), "theme_ps": "phang-xanh-dem"}, h=T)['id']
h = req(K, '/api/run', {"kenh": "laptop", "brief": "XOÁ HẸN %d\nbài hẹn chưa dựng\n\nSlide 2 – Ý H %d\nabc" % (k, k), "theme_ps": "phang-xanh-dem", "hen_luc": time.time() + 86400}, h=T)['id']
s = req(APP, '/api/run', {"kenh": "ipad", "brief": "XOÁ SHOP CŨ %d\nbài máy shop 8 ngày\n\nSlide 2 – Ý S %d\nabc" % (k, k)})['id']
for x in (a, d):
    cho_xong(K, x, h=T)
cho_xong(APP, s)
now = time.time()
sua_job(a, created=now - TAM)
check('bài hẹn mai (máy con) đang hẹn', (req(K, '/api/job/' + h, h=T).get('job') or {}).get('status') == 'hen')
sua_job(h, created=now - TAM)
sua_job(s, created=now - TAM)

# 1) máy shop chặn máy con xoá bài cũ
r = req(K, '/api/job/%s/xoa' % a, {}, h=T)
check('máy con xoá bài 8 ngày: bị chặn', r['_code'] == 403 and 'quá 7 ngày' in (r.get('err') or ''), r)
check('bài cũ còn nguyên', os.path.isdir(os.path.join(G, 'jobs', a)))
lg = open(G + '/app-log.txt', encoding='utf-8', errors='replace').read()
check('app-log ghi lần chặn', 'xoa bai %s: chan (qua han xoa)' % a in lg)

# 2) giao diện máy con / máy shop
ra = subprocess.run(['node', os.path.join(HERE, 'xoakhachui.js'), json.dumps({"tok": TOK, "a": a, "d": d, "s": s})],
                    capture_output=True, text=True, timeout=120)
try:
    ui = json.loads(ra.stdout.strip().splitlines()[-1])
except Exception:
    ui = {}
    print(ra.stdout[-800:], ra.stderr[-800:])
check('máy con: bài cũ không có 🗑', ui.get('k_a_xoa') is False, ui)
check('máy con: bài mới vẫn có 🗑', ui.get('k_d_xoa') is True, ui)
check('máy con: ⋯ Xoá bài của bài cũ mờ + có lý do', ui.get('k_a_menu') == 'disabled' and 'quá 1 tuần' in (ui.get('k_a_menu_title') or ''), ui)
check('máy con: ⋯ Xoá bài của bài mới bấm được', ui.get('k_d_menu') == 'on', ui)
check('máy shop: bài cũ máy shop vẫn có 🗑 + ⋯ Xoá bài', ui.get('s_s_xoa') is True and ui.get('s_s_menu') == 'on', ui)
check('máy shop: bài cũ máy con vẫn có 🗑', ui.get('s_a_xoa') is True, ui)
check('không lỗi trang', not ui.get('loi'), ui.get('loi'))

# 3) xoá được: bài mới máy con, bài hẹn chưa dựng (cũ), bài cũ trên máy shop
r = req(K, '/api/job/%s/xoa' % d, {}, h=T)
check('máy con xoá bài hôm nay: được', r['_code'] == 200 and r.get('ok'), r)
r = req(K, '/api/job/%s/xoa' % h, {}, h=T)
check('máy con xoá bài hẹn chưa dựng (8 ngày): được', r['_code'] == 200 and r.get('ok'), r)
r = req(APP, '/api/job/%s/xoa' % s, {})
check('máy shop xoá bài 8 ngày của máy shop: được', r['_code'] == 200 and r.get('ok'), r)
r = req(APP, '/api/job/%s/xoa' % a, {})
check('máy shop xoá bài 8 ngày của máy con: được', r['_code'] == 200 and r.get('ok'), r)
print('KẾT QUẢ: %d đạt, %d lỗi' % tuple(ok))
