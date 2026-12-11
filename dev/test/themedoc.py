# fen 11/12 17h19 "máy con chọn theme chạy lỗi ko ra hình": Claude Code không được đọc thư mục theme của app (theme-ps không nằm
# trong thư mục làm việc / --add-dir) -> bài dừng "chưa cấp quyền đọc luat-theme.md". App chép luật theme + .jsx/.json chữ vào thư mục
# bài, lệnh dựng / sửa / chạy tiếp chỉ đọc bản chép; build --theme vẫn trỏ file gốc.
#   cd /home/claude/bug3 && bash reset.sh && python3 themedoc.py
import json, os, time, urllib.request, urllib.error
APP = 'http://127.0.0.1:8790'; K = 'http://127.0.0.1:8791'; G = '/home/claude/bug3/tgl'
ok = [0, 0]


def check(n, c, x=''):
    ok[0 if c else 1] += 1
    print(('✓ ' if c else '✗ ') + n, '' if c else str(x)[:400])


def req(base, path, d=None, h=None):
    r = urllib.request.Request(base + path, data=json.dumps(d).encode() if d is not None else None,
                               headers=dict({'Content-Type': 'application/json'}, **(h or {})))
    try:
        with urllib.request.urlopen(r, timeout=60) as f:
            return dict(json.loads(f.read() or b'{}'), _code=f.status)
    except urllib.error.HTTPError as e:
        return dict(json.loads(e.read() or b'{}'), _code=e.code)


def cho_xong(base, jid, h=None, n=90):
    j = {}
    for _ in range(n):
        j = req(base, '/api/job/' + jid, h=h).get('job') or {}
        if j.get('status') in ('xong', 'loi', 'dung'):
            return j
        time.sleep(1)
    return j


def doc(jid, n):
    f = os.path.join(G, 'jobs', jid, 'prompt-%d.txt' % n)
    return open(f, encoding='utf-8').read() if os.path.isfile(f) else ''


k = int(time.time()) % 100000
req(APP, '/api/chung', {"bat": True})
for _ in range(20):
    r = req(APP, '/api/chung')
    if r['chay']:
        break
    time.sleep(0.5)
HOST = r['url'].split('//')[1]
ma = req(APP, '/api/chung', {"ma_moi": True})['ma']
TOK = req(K, '/api/chung/vao', {"ma": ma, "ten": "DESKTOP-0L5UJUJ thử"}, h={'Host': HOST})['token']
W = {'Host': HOST, 'X-Poly-Khach': TOK}
TH = 'anh-that-chu-thich'
GOC = os.path.join(G, 'theme-ps')

for ten, base, h in (('máy con', K, W), ('máy shop', APP, None)):
    jid = req(base, '/api/run', {"kenh": "ipad", "brief": "Bìa: AIR 4 THEME %s %d\nSlide 2 – Ý %d\nabc" % (ten, k, k),
                                 "theme_ps": TH}, h=h)['id']
    cho_xong(base, jid, h=h)
    ban = os.path.join(G, 'jobs', jid, 'theme-ps')
    check(ten + ': chép luật theme vào thư mục bài', os.path.isfile(os.path.join(ban, 'luat-theme.md')))
    check(ten + ': chép theme.jsx + theme.json của theme', all(os.path.isfile(os.path.join(ban, TH, f)) for f in ('theme.jsx', 'theme.json')))
    check(ten + ': chép file dùng chung _dong-co.jsx', os.path.isfile(os.path.join(ban, '_dong-co.jsx')))
    check(ten + ': không chép ảnh xem trước / ảnh theme', not os.path.isdir(os.path.join(ban, TH, 'xem')) and not os.path.isdir(os.path.join(ban, TH, 'anh')))
    check(ten + ': bản chép giống file gốc', open(os.path.join(ban, 'luat-theme.md'), 'rb').read() == open(os.path.join(GOC, 'luat-theme.md'), 'rb').read())
    p1 = doc(jid, 1)
    bp = ban.replace('\\', '/')
    check(ten + ': lệnh dựng bảo đọc bản chép', ('đọc "%s/luat-theme.md"' % bp) in p1 and 'KHÔNG đọc thư mục theme gốc' in p1, p1[p1.find('Theme Photoshop'):][:600])
    check(ten + ': build --theme vẫn trỏ file gốc', ('--theme "%s/%s/theme.jsx"' % (GOC.replace('\\', '/'), TH)) in p1)
    # Chạy tiếp (còn phiên): lượt mới cũng chỉ chỗ bản chép
    r = req(base, '/api/job/%s/chay-lai' % jid, {"tiep": True}, h=h)
    cho_xong(base, jid, h=h)
    p2 = doc(jid, 2)
    check(ten + ': Chạy tiếp kèm theme + bản chép', r.get('ok') and 'Theme Photoshop của bài (đọc lại' in p2 and bp in p2, (r, p2[-500:]))

# bài không theme: không chép gì
jid = req(APP, '/api/run', {"kenh": "ipad", "brief": "Bìa: KHÔNG THEME %d\nSlide 2 – Ý %d\nabc" % (k, k)})['id']
cho_xong(APP, jid)
check('bài không theme: không có thư mục theme-ps', not os.path.isdir(os.path.join(G, 'jobs', jid, 'theme-ps')))
check('bài không theme: lệnh ghi "(không, dựng theo theme của kênh"', '(không, dựng theo theme của kênh' in doc(jid, 1))
print('KẾT QUẢ: %d đạt, %d lỗi' % tuple(ok))
