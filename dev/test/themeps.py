# Thử kho theme Photoshop (fen 12/11 "thiết kế template kho chung bằng photoshop"): danh sách, ảnh xem trước,
# Chạy bài với theme -> lệnh Claude có dòng theme (đường dẫn theme.jsx, luật), sửa slide cũng mang theme, máy dùng chung thấy theme.
import json, time, urllib.request, urllib.error, os, re
APP = 'http://127.0.0.1:8790'; K = 'http://127.0.0.1:8791'
TGL = '/home/claude/bug3/tgl'
ok = [0, 0]
def check(n, c, x=''):
    ok[0 if c else 1] += 1; print(('✓ ' if c else '✗ ') + n, '' if c else x)
def req(base, path, d=None, h=None, raw=False):
    r = urllib.request.Request(base + path, data=json.dumps(d).encode() if d is not None else None, headers=dict({'Content-Type': 'application/json'}, **(h or {})))
    try:
        with urllib.request.urlopen(r, timeout=30) as f:
            b = f.read(); return f.status, (b if raw else json.loads(b) if b[:1] in (b'{', b'[') else b), dict(f.headers)
    except urllib.error.HTTPError as e:
        b = e.read()
        try: return e.code, json.loads(b), dict(e.headers)
        except Exception: return e.code, b, dict(e.headers)
    except Exception as e:
        return 0, str(e), {}
def cho_xong(jid, n=90):
    for _ in range(n):
        j = (req(APP, '/api/job/' + jid)[1] or {}).get('job') or {}
        if j.get('status') in ('xong', 'loi', 'dung'): return j
        time.sleep(1)
    return j
# bài thử lần chạy trước dời ra chỗ khác: không thì bài mới trùng tiêu đề bài cũ cùng máy, bị giữ chờ máy shop (fen 21/11), lệnh không chạy
import shutil
_CU = os.path.join(TGL, '_to_delete', 'themeps'); os.makedirs(_CU, exist_ok=True)
for _j in os.listdir(os.path.join(TGL, 'jobs')):
    try:
        _b = json.load(open(os.path.join(TGL, 'jobs', _j, 'job.json'), encoding='utf-8')).get('brief') or ''
    except Exception:
        continue
    if _b.split('\n')[0] in ('Bìa: CHÚ THÍCH', 'Bìa: GLASS', 'Bìa: KHÔNG THEME', 'Bìa: MÁY KHÁC', 'Bìa: THEME PHẲNG', 'Bìa: x') or _b.startswith('Bìa: NOEL KIỂU POLY'):
        shutil.move(os.path.join(TGL, 'jobs', _j), os.path.join(_CU, _j))
def prompt():
    return open(os.path.join(TGL, 'last-prompt.txt'), encoding='utf-8').read()

s, b, _ = req(APP, '/api/theme-ps')
ds = b.get('ds', []) if s == 200 else []
ids = [t['id'] for t in ds]
check('GET /api/theme-ps: 19 theme kho chung', s == 200 and ids == ['anh-that-chu-nghieng', 'anh-that-chu-thich', 'anh-that-chu-vang', 'anh-that-day-toi', 'anh-that-nen-sang', 'bang-xanh-giay-xe', 'glass-tim-hong', 'glass-xanh-ngoc', 'noel-anh-that', 'noel-dem-xanh', 'noel-do-nhung', 'noel-kieu-poly', 'noel-poly-christmas', 'noel-trang-tuyet', 'phang-than-xanh-duong', 'phang-xanh-dem', 'tiem-ve-tay', 'toi-gian-den', 'toi-xanh-bang'] and all(t['kc'] for t in ds), (s, b))
check('kiểu theme: ảnh thật / glass / phẳng / kiểu bài shop', [t['kieu'] for t in ds] == ['ảnh thật', 'ảnh thật', 'ảnh thật', 'ảnh thật', 'ảnh thật', 'phẳng', 'glass', 'glass', 'ảnh thật', 'phẳng', 'phẳng', 'kiểu bài shop', 'phẳng', 'phẳng', 'phẳng', 'phẳng', 'phẳng', 'phẳng', 'phẳng'], [t.get('kieu') for t in ds])
check('mỗi theme 3 ảnh xem trước + tên + màu', all(len(t['anh']) == 3 and t['ten'] and len(t['mau']) == 3 for t in ds), ds)
t0 = next((t for t in ds if t['id'] == 'phang-xanh-dem'), ds[0] if ds else None)
s, b, h = req(APP, t0['anh'][0].split('?')[0], raw=True) if t0 else (0, b'', {})
check('ảnh xem trước tải được (png)', s == 200 and b[:8] == b'\x89PNG\r\n\x1a\n' and h.get('Content-Type') == 'image/png', (s, h))
for p in ['/api/theme-ps/anh/phang-xanh-dem/4', '/api/theme-ps/anh/khong-co/1', '/api/theme-ps/anh/..%2Fui/1', '/api/theme-ps/anh/_dong-co/1']:
    check('ảnh sai đường dẫn: 404 (%s)' % p, req(APP, p, raw=True)[0] == 404)

# Chạy bài Photoshop với theme
s, b, _ = req(APP, '/api/run', {"kenh": "ipad", "brief": "Bìa: THEME PHẲNG\nSlide 2: thử theme", "theme_ps": "phang-xanh-dem"})
check('Chạy với theme Photoshop: tạo bài', s == 200 and b.get('id'), (s, b))
jid = b.get('id')
j = cho_xong(jid)
check('bài ghi theme_ps', (j.get('theme_ps') or {}).get('id') == 'phang-xanh-dem' and j.get('theme_ps', {}).get('ten') == 'Phẳng · Xanh lá đêm', j.get('theme_ps'))
check('bài vẫn là Photoshop (không dung_bang canva)', j.get('dung_bang') != 'canva', j.get('dung_bang'))
pr = prompt()
check('lệnh dựng có dòng Theme Photoshop + tên theme + kiểu', 'Theme Photoshop: "Phẳng · Xanh lá đêm" (kho chung, phẳng:' in pr, pr[:600])
check('lệnh dựng có --theme đúng file theme.jsx', '--theme "%s/theme-ps/phang-xanh-dem/theme.jsx"' % TGL in pr, pr[:900])
# 11/12: đọc bản chép luật theme trong thư mục bài (Claude không được đọc thư mục theme gốc của app)
check('lệnh dựng dặn đọc luật theme + agent chấm theo theme', re.search(re.escape(TGL) + r'/jobs/[\w-]+/theme-ps/luat-theme\.md', pr) is not None and 'agent duyệt' in pr, pr[:900])
s, b, _ = req(APP, '/api/jobs')
it = next((x for x in b.get('jobs', []) if x['id'] == jid), {})
check('danh sách bài có theme_ps (nhãn 🖌)', (it.get('theme_ps') or {}).get('id') == 'phang-xanh-dem', it)

# sửa slide: lệnh sửa cũng mang theme
s, b, _ = req(APP, '/api/job/%s/sua' % jid, {"text": "đổi chữ slide 2", "slides": [2]})
check('Sửa slide bài có theme: chạy được', s == 200, (s, b))
cho_xong(jid)
pr = prompt()
check('lệnh sửa slide có theme của bài + --theme', 'Theme Photoshop của bài: "Phẳng · Xanh lá đêm"' in pr and '--theme' in pr, pr[:700])

# bài không theme
s, b, _ = req(APP, '/api/run', {"kenh": "laptop", "brief": "Bìa: KHÔNG THEME\nSlide 2: x"})
jid2 = b.get('id'); j2 = cho_xong(jid2)
pr = prompt()
check('bài không theme: lệnh ghi "(không, dựng theo theme của kênh…)"', 'Theme Photoshop: (không, dựng theo theme của kênh' in pr and '--theme' not in pr, pr[:600])
check('bài không theme: không có theme_ps', not j2.get('theme_ps'), j2.get('theme_ps'))

# theme sai / Canva
s, b, _ = req(APP, '/api/run', {"kenh": "ipad", "brief": "Bìa: x\nSlide 2: y", "theme_ps": "khong-co"})
check('theme không có trong kho: 400 báo chọn lại', s == 400 and 'Không thấy theme Photoshop' in b.get('err', ''), (s, b))
s, b, _ = req(APP, '/api/run', {"kenh": "ipad", "brief": "Bìa: x\nSlide 2: y", "theme_ps": "../ui"})
check('theme id lạ: 400', s == 400, (s, b))

# máy dùng chung thấy kho theme Photoshop
r = req(APP, '/api/chung', {"bat": True})[1]
for _ in range(20):
    r = req(APP, '/api/chung')[1]
    if r.get('chay'): break
    time.sleep(0.5)
HOST = r['url'].split('//')[1]; ma = req(APP, '/api/chung', {"ma_moi": True})[1]['ma']
TOK = req(K, '/api/chung/vao', {"ma": ma, "ten": "Máy thử theme"}, h={'Host': HOST})[1].get('token')
T = {'Host': HOST, 'X-Poly-Khach': TOK}
s, b, _ = req(K, '/api/theme-ps', h=T)
check('máy dùng chung: thấy 19 theme Photoshop kho chung', s == 200 and len(b.get('ds', [])) == 19, (s, b))
s, b, _ = req(K, '/api/theme-ps/anh/phang-xanh-dem/2', h=T, raw=True)
check('máy dùng chung: xem ảnh theme', s == 200 and b[:4] == b'\x89PNG', s)
s, b, _ = req(K, '/api/run', {"kenh": "ipad", "brief": "Bìa: MÁY KHÁC\nSlide 2: x", "theme_ps": "phang-than-xanh-duong"}, h=T)
check('máy dùng chung: chạy bài với theme Photoshop', s == 200 and b.get('id'), (s, b))
jk = cho_xong(b.get('id'))
check('bài máy khác ghi theme + khách', (jk.get('theme_ps') or {}).get('id') == 'phang-than-xanh-duong' and (jk.get('khach') or {}).get('ten') == 'Máy thử theme', jk)
req(APP, '/api/chung', {"bat": False})

# fen 27/11 "Noel · Kiểu Poly": theme giữ kiểu bài kênh -> lệnh dặn giữ luật kênh (nền ảnh mờ, bg-thumb), không "theme thắng màu, font, nền"
s, b, _ = req(APP, '/api/run', {"kenh": "ipad", "brief": "Bìa: NOEL KIỂU POLY %d\nSlide 2: x" % (time.time() % 100000), "theme_ps": "noel-kieu-poly"})
cho_xong(b.get('id')); pr_np = prompt()
check('theme Noel · Kiểu Poly: lệnh có --theme, dặn GIỮ NGUYÊN kiểu bài kênh, không dặn theme thắng màu / font / nền',
      'noel-kieu-poly/theme.jsx' in pr_np and 'GIỮ NGUYÊN kiểu bài của kênh' in pr_np and 'Theme thắng phần màu' not in pr_np, pr_np[:900])
# file theme.jsx đúng dạng (THEME + động cơ)
for i in ids:
    js = open(os.path.join(TGL, 'theme-ps', i, 'theme.jsx'), encoding='utf-8').read()
    if i == 'noel-kieu-poly':       # fen 27/11: giữ nguyên kiểu bài shop -> không ghép động cơ (không đổi font, màu, bóng), chỉ thêm thông + tuyết
        check('theme.jsx noel-kieu-poly: chỉ THEME + phần Noel nhẹ, không động cơ', js.startswith('// theme.jsx tự tạo') and 'var THEME = {' in js and 'function themeNen()' not in js
              and 'fxGlow = function' not in js and 'function npVe()' in js and 'var THEME_LOG' in js)
        continue
    check('theme.jsx %s: có THEME + nền phẳng + bỏ bóng' % i, js.startswith('// theme.jsx tự tạo') and 'var THEME = {' in js and 'function themeNen()' in js and 'fxGlow = function () {};' in js)
s, b, _ = req(APP, '/api/run', {"kenh": "ipad", "brief": "Bìa: GLASS\nSlide 2: x", "theme_ps": "glass-tim-hong"})
cho_xong(b.get('id')); pr = prompt()
check('chạy theme glass: lệnh ghi kiểu glass + --theme glass', '(kho chung, glass:' in pr and 'glass-tim-hong/theme.jsx' in pr, pr[:700])
js = open(os.path.join(TGL, 'theme-ps', 'glass-tim-hong', 'theme.jsx'), encoding='utf-8').read()
check('theme glass có nền ảnh mờ + thẻ kính + 3 kiểu bìa', '"nen_kieu": "kinh"' in js and 'function themeAnhMo' in js and 'function biaSanPham' in js and 'function biaTinhNang' in js and 'function biaToiGian' in js and 'function themeChuyenSac' in js)
check('theme ảnh thật có lớp tối đáy, khung sáng, bìa ảnh trong khung', 'function themeDayToi' in js and 'function themeKhungSang' in js and 'function biaAnhKhung' in js and 'F.K = pick' in js)
# fen 14/11 15h24 "cái này làm theme riêng đi không áp dụng tất cả": chú thích vẽ tay chỉ ở theme có "ve_tay": true
for i in ids:
    js = open(os.path.join(TGL, 'theme-ps', i, 'theme.jsx'), encoding='utf-8').read()
    tj = json.load(open(os.path.join(TGL, 'theme-ps', i, 'theme.json'), encoding='utf-8'))
    co = all(k in js for k in ('function biaChuThich(', 'function anhChuThich(', 'function chuThich(', 'function tayMuiTen(', 'function tayGach(', 'function tayVienMon(', '["InkFree"'))
    if tj.get('ve_tay'):
        check('theme %s (ve_tay) có chú thích vẽ tay: bìa, ảnh có chú thích, mũi tên, gạch chân, viền món, font Ink Free' % i, co)
    else:
        check('theme %s không có chú thích vẽ tay' % i, 'anhChuThich' not in js and 'tayMuiTen' not in js and 'FTAY' not in js)
check('chỉ 1 theme có ve_tay: anh-that-chu-thich', [i for i in ids if json.load(open(os.path.join(TGL, 'theme-ps', i, 'theme.json'), encoding='utf-8')).get('ve_tay')] == ['anh-that-chu-thich'])
# fen 14/11 17h59 banner POLY CHRISTMAS + 21h "thêm theme christmas" (4 theme): theme Noel ghép _noel.jsx ("them"), mọi ảnh theme.json nhắc tới có trong anh/, theme khác không có
NOEL = ['noel-anh-that', 'noel-dem-xanh', 'noel-do-nhung', 'noel-poly-christmas', 'noel-trang-tuyet']
check('5 theme Noel ghép _noel.jsx', [i for i in ids if '_noel.jsx' in (json.load(open(os.path.join(TGL, 'theme-ps', i, 'theme.json'), encoding='utf-8')).get('them') or [])] == NOEL)
for i in ids:
    js = open(os.path.join(TGL, 'theme-ps', i, 'theme.jsx'), encoding='utf-8').read()
    tj = json.load(open(os.path.join(TGL, 'theme-ps', i, 'theme.json'), encoding='utf-8'))
    if i in NOEL:
        anh = sorted(os.listdir(os.path.join(TGL, 'theme-ps', i, 'anh')))
        can = set(['chau-do.png', 'keo-gay.png', 'day-den.png', 'tuyet.png', 'phieu.png', 'tem-xanh.png', 'tem-do.png', 'dau-buu-dien.png', 'soc-trang.png', 'soc-xanh.png'])
        can |= set(tj.get('noel_nen', ['nen-1.jpg', 'nen-2.jpg']))
        for k in ('noel_t1', 'noel_t2'):
            if tj.get(k): can.add(tj[k][1])
        for k in ('noel_soc_tieu', 'noel_tuyet'):
            if tj.get(k): can.add(tj[k])
        for c in tj.get('noel_chau', []): can |= set(c)
        can |= set(tj.get('noel_chau_bia', []))
        thieu = sorted(can - set(anh))
        check('theme Noel %s: có biaNoel, biaNoelAnh, phiếu, chữ sọc kẹo + đủ ảnh theme.json nhắc tới' % i, all(k in js for k in ('function biaNoel(', 'function biaNoelAnh(', 'function noelPhieu(', 'function noelSoc(', 'function noelTrangTri(')) and not thieu, thieu)
    else:
        check('theme %s không có phần Noel' % i, 'biaNoel' not in js and 'noelSoc' not in js)
tj = json.load(open(os.path.join(TGL, 'theme-ps', 'noel-trang-tuyet', 'theme.json'), encoding='utf-8'))
check('Noel Trắng tuyết: nền sáng đổi chữ trắng trên nền sang xanh thông, chip xem tiếp đặc', tj.get('noel_sang') is True and tj.get('noel_chu') == '16402B' and 'Chip xem tiếp - nền' in open(os.path.join(TGL, 'theme-ps', 'noel-trang-tuyet', 'theme.jsx'), encoding='utf-8').read())
check('Noel Ảnh thật: nền kính (ảnh của bài), bìa ảnh thật phủ kín', tj and json.load(open(os.path.join(TGL, 'theme-ps', 'noel-anh-that', 'theme.json'), encoding='utf-8')).get('nen_kieu') == 'kinh' and 'bia_noel_anh' in json.load(open(os.path.join(TGL, 'theme-ps', 'noel-anh-that', 'theme.json'), encoding='utf-8'))['xem'])
# fen 14/11 "theme này nữa nha" (thẻ sản phẩm bảng xanh giấy xé): chỉ theme bang-xanh-giay-xe có biaBang
for i in ids:
    js = open(os.path.join(TGL, 'theme-ps', i, 'theme.jsx'), encoding='utf-8').read()
    if i == 'bang-xanh-giay-xe':
        anh = sorted(os.listdir(os.path.join(TGL, 'theme-ps', i, 'anh')))
        check('theme Bảng xanh: biaBang, giấy xé sau tiêu đề trang trong, font Cookies + đủ ảnh', all(k in js for k in ('function biaBang(', 'function bxTab(', '"Giấy xé"', '"UTM-Cookies"')) and
              all(a in anh for a in ('nen-1.jpg', 'nen-2.jpg', 'giay-xe.png', 'giay-xe-2.png', 'co-trang.png', 'ruy-bang.png')), anh)
    else:
        check('theme %s không có phần Bảng xanh' % i, 'biaBang' not in js and 'bxKeo' not in js)
luat = open(os.path.join(TGL, 'theme-ps', 'luat-theme.md'), encoding='utf-8').read()
check('luật theme: mục chú thích vẽ tay ghi CHỈ theme Ảnh thật · Chú thích tay', '## Chú thích vẽ tay: CHỈ theme "Ảnh thật · Chú thích tay"' in luat and 'biaChuThich' in luat)
pr_ct = None
s, b, _ = req(APP, '/api/run', {"kenh": "ipad", "brief": "Bìa: CHÚ THÍCH\nSlide 2: x", "theme_ps": "anh-that-chu-thich"})
cho_xong(b.get('id')); pr_ct = prompt()
check('chạy theme chú thích tay: lệnh có --theme + mô tả biaChuThich / anhChuThich', 'anh-that-chu-thich/theme.jsx' in pr_ct and 'biaChuThich' in pr_ct and 'anhChuThich' in pr_ct, pr_ct[:900])
print('KẾT QUẢ: %d đạt, %d lỗi' % tuple(ok))
