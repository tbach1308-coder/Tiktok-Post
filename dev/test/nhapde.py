# fen 30/11 12h11 "sao bài nháp máy con mất hết rồi": máy con mở app bằng link Cloudflare, link đổi mỗi lần máy shop khởi động lại
# -> trình duyệt mới chỉ có 1 nháp trống -> đẩy lên đè hết nháp trên máy shop. Thử phía máy chủ (nhap_luu):
# nháp có chữ bị bỏ khỏi danh sách -> cất vào nhap-bo.json (Lịch sử brief, có dấu "mat") + bản sao nhap-sao/<file>;
# nháp fen bấm ✕ (đã cất qua /api/nhap/bo) không cất trùng. Chạy trên app thử vừa khởi động lại:
#   cd /home/claude/bug3 && bash reset.sh && python3 nhapde.py
import json, os, time, urllib.request, urllib.error
APP = 'http://127.0.0.1:8790'; K = 'http://127.0.0.1:8791'; G = '/home/claude/bug3/tgl'
ok = [0, 0]


def check(n, c, x=''):
    ok[0 if c else 1] += 1
    print(('✓ ' if c else '✗ ') + n, '' if c else x)


def req(base, path, d=None, h=None):
    r = urllib.request.Request(base + path, data=json.dumps(d).encode() if d is not None else None,
                               headers=dict({'Content-Type': 'application/json'}, **(h or {})))
    try:
        with urllib.request.urlopen(r, timeout=30) as f:
            return f.status, json.loads(f.read() or b'{}')
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b'{}')


def bo():
    return json.load(open(G + '/nhap-bo.json', encoding='utf-8')) if os.path.exists(G + '/nhap-bo.json') else []


def log_co(chu, tu):
    return any(chu in l and l[:19] >= tu for l in open(G + '/app-log.txt', encoding='utf-8', errors='replace').read().splitlines()[-300:])


t0 = time.strftime('%Y-%m-%d %H:%M:%S')
# máy con
r = req(APP, '/api/chung', {"bat": True})[1]
for _ in range(20):
    r = req(APP, '/api/chung')[1]
    if r['chay']:
        break
    time.sleep(0.5)
HOST = r['url'].split('//')[1]
ma = req(APP, '/api/chung', {"ma_moi": True})[1]['ma']
s, b = req(K, '/api/chung/vao', {"ma": ma, "ten": "Mac mini thử"}, h={'Host': HOST})
TOK = b['token']; T = {'Host': HOST, 'X-Poly-Khach': TOK}
MID = req(K, '/api/chung/toi', h=T)[1].get('id') or next(m['id'] for m in req(APP, '/api/chung')[1]['may'] if m['ten'] == 'Mac mini thử')
FN = G + '/nhap-%s.json' % MID
n0 = len(bo())

# 1) máy con có 2 nháp có chữ + 1 nháp trống
t = int(time.time() * 1000)
ds = [{"id": "nA%d" % (t % 99999), "kenh": "laptop", "brief": "Bìa: TIPS NGƯỜI MỚI PART 2\nSlide 2: x", "t": t - 5000},
      {"id": "nB%d" % (t % 99999), "kenh": "ipad", "chude": "iPad cho sinh viên", "t": t - 4000},
      {"id": "nC%d" % (t % 99999), "kenh": "laptop", "t": t - 3000}]
s, b = req(K, '/api/nhap', {"ds": ds, "cur": ds[0]['id']}, h=T)
check('máy con lưu 3 nháp', s == 200 and b['n'] == 3, (s, b))
check('nháp máy con ở file riêng', len(json.load(open(FN, encoding='utf-8'))['ds']) == 3)

# 2) trang mới (link đổi) đẩy 1 nháp trống lên: 2 nháp có chữ được cất lại
s, b = req(K, '/api/nhap', {"ds": [{"id": "nTrong", "kenh": "laptop", "t": t + 1000}], "cur": "nTrong"}, h=T)
moi = bo()[n0:]
check('nháp có chữ bị đè: cất vào nhap-bo (2 cái, của đúng máy, dấu mat)',
      len(moi) == 2 and all(x.get('may') == MID and x.get('mat') for x in moi) and {x['id'] for x in moi} == {ds[0]['id'], ds[1]['id']}, moi)
check('nháp trống không bị cất', not any(x['id'] == ds[2]['id'] for x in moi))
sao = json.load(open(G + '/nhap-sao/nhap-%s.json' % MID, encoding='utf-8'))
check('bản sao danh sách cũ ở nhap-sao', len(sao) == 1 and len(sao[0]['ds']) == 3 and set(sao[0]['mat']) == {ds[0]['id'], ds[1]['id']}, sao)
check('nhật ký ghi lại', log_co('nhap nhap-%s.json: 2 nhap co chu khong con' % MID, t0))
ls = req(K, '/api/lich-su-brief', h=T)[1]['ds']
x = next((y for y in ls if y['loai'] == 'nhap' and 'TIPS NGƯỜI MỚI PART 2' in y.get('brief', '')), None)
check('Lịch sử brief máy con thấy nháp bị mất (dấu mat)', x and x.get('mat'), [y for y in ls if y['loai'] == 'nhap'])
ls0 = req(APP, '/api/lich-su-brief')[1]['ds']
check('máy shop cũng thấy (quản lý hết)', any('TIPS NGƯỜI MỚI PART 2' in y.get('brief', '') for y in ls0 if y['loai'] == 'nhap'))

# 3) fen bấm ✕ 1 nháp: trang cất qua /api/nhap/bo rồi lưu danh sách -> không cất trùng
d2 = [{"id": "nD%d" % (t % 99999), "kenh": "laptop", "brief": "Bìa: NHÁP SẼ XOÁ", "t": t + 2000}, {"id": "nTrong", "kenh": "laptop", "t": t + 1000}]
req(K, '/api/nhap', {"ds": d2, "cur": "nTrong"}, h=T)
n1 = len(bo())
req(K, '/api/nhap/bo', {"nhap": d2[0]}, h=T)
req(K, '/api/nhap', {"ds": [d2[1]], "cur": "nTrong"}, h=T)
moi = bo()[n1:]
check('bấm ✕: chỉ 1 dòng nhap-bo (không cất trùng, không dấu mat)', len(moi) == 1 and not moi[0].get('mat'), moi)

# 4) lưu bình thường (sửa chữ, thêm nháp): không cất gì
n2 = len(bo())
d3 = [{"id": "nE%d" % (t % 99999), "kenh": "ipad", "brief": "Bìa: A", "t": t + 3000}]
req(K, '/api/nhap', {"ds": d3, "cur": "nE"}, h=T)
d3[0]['brief'] = 'Bìa: AB'
req(K, '/api/nhap', {"ds": d3 + [{"id": "nF", "kenh": "ipad", "t": t + 4000}], "cur": "nF"}, h=T)
check('sửa / thêm nháp: không cất gì', len(bo()) == n2, bo()[n2:])

# 5) máy shop (nhap.json) cũng được giữ
req(APP, '/api/nhap', {"ds": [{"id": "nS0", "kenh": "laptop", "t": t}], "cur": "nS0"})   # bỏ nháp còn lại của test khác trước
n3 = len(bo())
S1 = "nS1x%d" % (t % 99999)
req(APP, '/api/nhap', {"ds": [{"id": S1, "kenh": "laptop", "chude": "Nháp máy shop", "t": t}], "cur": S1})
req(APP, '/api/nhap', {"ds": [{"id": "nS2", "kenh": "laptop", "t": t + 1}], "cur": "nS2"})
moi = bo()[n3:]
check('máy shop: nháp bị đè cũng được cất (không gắn máy)', len(moi) == 1 and moi[0]['id'] == S1 and not moi[0].get('may') and moi[0].get('mat'), moi)
# 6) bấm Chạy 1 nháp: nháp thành bài, trang bỏ khỏi danh sách -> không cất vào Lịch sử brief (đã có dòng bài)
n4 = len(bo())
BR = "Bìa: NHÁP THÀNH BÀI %d\nSlide 2: x" % (t % 99999)
req(APP, '/api/nhap', {"ds": [{"id": "nR1", "kenh": "laptop", "brief": BR, "t": t + 10}], "cur": "nR1"})
r = req(APP, '/api/run', {"kenh": "laptop", "brief": BR})[1]
req(APP, '/api/nhap', {"ds": [{"id": "nR2", "kenh": "laptop", "t": t + 11}], "cur": "nR2"})
check('bấm Chạy nháp: không cất "nháp bị mất" (bài đã có ở Lịch sử brief)', r.get('id') and len(bo()) == n4, (r, bo()[n4:]))
for _ in range(60):     # chờ bài thử xong cho test sau
    if req(APP, '/api/job/' + r['id'])[1]['job']['status'] != 'dang-chay':
        break
    time.sleep(1)
print('KẾT QUẢ: %d đạt, %d lỗi' % tuple(ok))
