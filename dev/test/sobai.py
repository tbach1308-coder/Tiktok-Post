# fen 4/12 14h24 "cần 1 agent tổng để quản lý tất cả bài viết để không trùng bài và trùng slide", chọn "Mọi máy, cùng kênh".
# Thử: app tự ghi sổ bài chung noi-dung/so-bai-<kênh>.md (mọi bài máy shop + máy dùng chung, bìa + tiêu đề từng slide, bỏ slide Cuối,
# bỏ việc ẩn, bài gửi trùng 1 dòng, thư mục kênh làm ngoài app); lệnh Viết brief của máy shop lẫn máy dùng chung trỏ tới sổ chung
# + agent tổng quan-ly-bai (không còn "chỉ bài máy này"); câu trả lời có dòng SOAT_TRUNG -> Telegram / trang thấy.
#   cd /home/claude/bug3 && bash reset.sh && python3 sobai.py
import json, os, time, urllib.request, urllib.error
APP = 'http://127.0.0.1:8790'; K = 'http://127.0.0.1:8791'; G = '/home/claude/bug3/tgl'
ND = G + '/_bo-dung-design/noi-dung'; SB = ND + '/so-bai-laptop.md'
ok = [0, 0]


def check(n, c, x=''):
    ok[0 if c else 1] += 1
    print(('✓ ' if c else '✗ ') + n, '' if c else x)


def req(base, path, d=None, h=None):
    r = urllib.request.Request(base + path, data=json.dumps(d).encode() if d is not None else None,
                               headers=dict({'Content-Type': 'application/json'}, **(h or {})))
    try:
        with urllib.request.urlopen(r, timeout=60) as f:
            return json.loads(f.read() or b'{}')
    except urllib.error.HTTPError as e:
        return dict(json.loads(e.read() or b'{}'), _code=e.code)


def cho_xong(base, jid, h=None, n=90):
    for _ in range(n):
        j = req(base, '/api/job/' + jid, h=h).get('job') or {}
        if j.get('status') not in ('dang-chay', None):
            return j
        time.sleep(1)
    return j


def so():
    return open(SB, encoding='utf-8').read() if os.path.exists(SB) else ''


k = int(time.time()) % 100000
# bài thử lần chạy trước dời ra chỗ khác (không thì bài mới bị giữ vì trùng bài thử cũ)
import shutil
CU = G + '/_to_delete/sobai'
os.makedirs(CU, exist_ok=True)
for jid in os.listdir(G + '/jobs'):
    try:
        jb = json.load(open(os.path.join(G, 'jobs', jid, 'job.json'), encoding='utf-8'))
    except Exception:
        continue
    if any(x in (jb.get('brief') or '') + (jb.get('chu_de') or '') + (jb.get('tieu_de') or '') for x in ('ỔN ÁP LAPTOP', 'TIPS NGƯỜI MỚI PART', 'BÀI MỚI SỔ', 'SOATTRUNG')):
        shutil.move(os.path.join(G, 'jobs', jid), os.path.join(CU, jid))
# máy dùng chung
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

# 1) bài máy shop + bài máy dùng chung cùng kênh Laptop
BA = "ỔN ÁP LAPTOP %d\nSạc sao cho bền\n\nSlide 2 – SẠC 80%% CHO PIN BỀN\nMyASUS > Battery Health Charging.\n👉 Còn nhiệt độ?\n\nSlide 3 – MÁY NÓNG THÌ PIN CHAI NHANH\nKê cao đáy máy 2cm.\n👉 Xem tiếp\n\nSlide 7 – Cuối (chỉ chữ)\nFollow Poly để giữ pin bền" % k
BB = "TIPS NGƯỜI MỚI PART %d\nNewbie làm đúng 12 bước\n\nSlide 2 – TẠO ĐIỂM KHÔI PHỤC\nBật System Restore.\n👉 Máy khởi động chậm?\n\nSlide 3 – TẮT APP TỰ MỞ\nCtrl + Shift + Esc > Startup apps.\n👉 Còn bảo mật?" % k
a = req(APP, '/api/run', {"kenh": "laptop", "brief": BA})
b = req(K, '/api/run', {"kenh": "laptop", "brief": BB, "theme_ps": "phang-xanh-dem"}, h=T)
check('tạo bài máy shop + bài máy dùng chung', a.get('id') and b.get('id'), (a, b))
cho_xong(APP, a['id']); cho_xong(K, b['id'], h=T)
os.makedirs(G + '/ws/Laptop/T11_BaiNgoaiApp%d_01-11' % k, exist_ok=True)

# 2) Viết brief máy shop -> sổ bài ghi lại trước khi viết
v = req(APP, '/api/viet-brief', {"kenh": "laptop", "chu_de": "SOATTRUNG mẹo sạc laptop %d" % k})
check('Viết brief máy shop chạy', v.get('id'), v)
vj = cho_xong(APP, v['id'])
s = so()
check('sổ bài Laptop có tiêu đề "mọi máy"', s.startswith('# Sổ bài kênh Laptop · mọi máy'), s[:120])
check('có bài máy shop + từng slide', ('ỔN ÁP LAPTOP %d' % k) in s and '- S2: SẠC 80% CHO PIN BỀN · MyASUS > Battery Health Charging.' in s and '- S3: MÁY NÓNG THÌ PIN CHAI NHANH' in s, s[:1500])
check('có bài máy dùng chung (tên máy)', ('Mac mini Phú thử' in s) and ('TIPS NGƯỜI MỚI PART %d' % k) in s and '- S2: TẠO ĐIỂM KHÔI PHỤC' in s, s[:1500])
check('bìa ghi 1 dòng, không câu móc 👉, không slide Cuối', ('- Bìa: ỔN ÁP LAPTOP %d / Sạc sao cho bền' % k) in s and '👉' not in s and 'Cuối' not in s.split('## Bài chỉ có tên')[0])
check('không ghi việc ẩn (Viết brief)', 'Viết brief' not in s.split('## Bài chỉ có tên')[0] and 'SOATTRUNG' not in s)
check('thư mục kênh làm ngoài app: mục "Bài chỉ có tên"', ('T11_BaiNgoaiApp%d_01-11' % k) in s.split('## Bài chỉ có tên')[1])
check('trỏ tới danh sách content cũ', 'danh-sach-content-da-don.md' in s)
p = open(G + '/prompt-soattrung.txt', encoding='utf-8').read()
check('lệnh Viết brief: sổ bài chung mọi máy + agent tổng', 'so-bai-laptop.md' in p and 'quan-ly-bai.md' in p and 'MỌI MÁY' in p and 'SOAT_TRUNG' in p, p[p.find('Dò trùng'):p.find('Dò trùng') + 600])
vv = req(APP, '/api/job/' + v['id'])
check('câu trả lời có dòng SOAT_TRUNG', 'SOAT_TRUNG: Slide 3 đổi vì trùng' in (vv.get('final') or ''), vv.get('final'))

# 3) máy dùng chung Viết brief: dò trùng trên sổ chung (không còn "chỉ bài máy này")
os.remove(G + '/prompt-soattrung.txt')
v2 = req(K, '/api/viet-brief', {"kenh": "laptop", "chu_de": "SOATTRUNG mẹo pin %d" % k}, h=T)
cho_xong(K, v2['id'], h=T)
p2 = open(G + '/prompt-soattrung.txt', encoding='utf-8').read()
check('máy dùng chung: dò trùng trên sổ chung mọi máy', 'so-bai-laptop.md' in p2 and 'MÁY NÀY' not in p2, p2[p2.find('Dò trùng'):p2.find('Dò trùng') + 400])

# 4) gửi lại đúng brief cũ (chạy lại) -> sổ vẫn 1 dòng bài; bài mới -> sổ có ngay khi dựng
c = req(APP, '/api/run', {"kenh": "laptop", "brief": "BÀI MỚI SỔ %d\nx\n\nSlide 2 – Ý MỚI TOANH\nabc" % k})
time.sleep(3)
check('bắt đầu dựng bài mới: sổ có bài đó ngay', ('BÀI MỚI SỔ %d' % k) in so(), so()[:600])
cho_xong(APP, c['id'])
time.sleep(11)
req(APP, '/api/viet-brief', {"kenh": "laptop", "chu_de": "SOATTRUNG lần 3 %d" % k})
time.sleep(4)
check('mỗi bài 1 dòng ## (không lặp)', so().count('ỔN ÁP LAPTOP %d' % k) == 1)
check('sổ iPad cũng được ghi (kênh khác, không lẫn bài Laptop)', os.path.exists(ND + '/so-bai-ipad.md') and ('ỔN ÁP LAPTOP %d' % k) not in open(ND + '/so-bai-ipad.md', encoding='utf-8').read())
# 5) fen 9/12: 2 brief bắt đầu cùng lúc (14:23 máy shop WinError 32 ở so-bai-laptop.md.tmp): ghi lần lượt, không lỗi
import threading
LG = G + '/app-log.txt'
n0 = open(LG, encoding='utf-8', errors='replace').read().count('so bai: loi ghi')
for vong in range(3):
    ts = [threading.Thread(target=req, args=(APP, '/api/viet-brief', {"kenh": "laptop", "chu_de": "SOATTRUNG cùng lúc %d %d %d" % (k, vong, i)})) for i in range(3)]
    [t.start() for t in ts]
    [t.join() for t in ts]
time.sleep(3)
check('nhiều brief bắt đầu cùng lúc: sổ bài không lỗi ghi', open(LG, encoding='utf-8', errors='replace').read().count('so bai: loi ghi') == n0)
check('không còn file .tmp sót', not [f for f in os.listdir(ND) if f.endswith('.tmp')], os.listdir(ND))
print('KẾT QUẢ: %d đạt, %d lỗi' % tuple(ok))
