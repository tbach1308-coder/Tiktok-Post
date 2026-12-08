# fen 8/12 16h17 "máy con chưa viết bài dc update lại": 5–7/12 gói Claude máy shop trễ thanh toán, Claude trả "can't use your Claude
# subscription, usually because a payment is past due … or use an Anthropic API key instead" -> app báo nhầm "chưa đăng nhập", không nhắn.
# Thử: máy dùng chung Viết brief / máy shop dựng bài khi trễ thanh toán -> lý do đúng "trễ thanh toán", Telegram nhắn 1 tin mỗi đợt,
# auth status (vẫn loggedIn) không tính là chạy lại, kiểm Canva cũng thấy; trả xong lượt chạy được -> nhắn "chạy lại rồi".
#   cd /home/claude/bug3 && bash reset.sh && python3 thanhtoan.py
import json, os, time, urllib.request, urllib.error
APP = 'http://127.0.0.1:8790'; K = 'http://127.0.0.1:8791'; G = '/home/claude/bug3/tgl'
TGLOG = '/home/claude/bug3/tglfake.log'; MN = G + '/mat-noi.json'; F = G + '/FAKE_THANH_TOAN'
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
        v = req(base, '/api/job/' + jid, h=h)
        if (v.get('job') or {}).get('status') in ('xong', 'loi', 'dung'):
            return v
        time.sleep(1)
    return v


def tin(chua):
    out = []
    for l in open(TGLOG, encoding='utf-8'):
        o = json.loads(l)
        if o['meth'] in ('sendMessage', 'sendPhoto') and chua in (o['vals'].get('text') or o['vals'].get('caption') or ''):
            out.append(o['vals'])
    return out


def cho_tin(chua, n=1, s=8):
    for _ in range(int(s * 10)):
        if len(tin(chua)) >= n:
            break
        time.sleep(0.1)
    return tin(chua)


def mn():
    try:
        return json.load(open(MN))
    except Exception:
        return {}


K_ = int(time.time()) % 100000
for f in ('NOLOGIN', 'FAKE_CANVA_LOI', 'FAKE_THANH_TOAN'):
    if os.path.exists(os.path.join(G, f)):
        os.remove(os.path.join(G, f))
if os.path.exists(MN):
    os.remove(MN)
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
time.sleep(1)
open(TGLOG, 'w').close()
MAT, LAI = '⚠️ Gói Claude của máy shop đang trễ thanh toán', '✅ Claude Code trên máy shop chạy lại rồi'

# 1) máy dùng chung Viết brief khi trễ thanh toán
open(F, 'w').close()
v = req(K, '/api/viet-brief', {"kenh": "ipad", "chu_de": "Các cài đặt giúp iPad tiện lợi hơn"}, h=T)
check('máy dùng chung gửi Viết brief được', v.get('id'), v)
vv = cho_xong(K, v['id'], h=T)
ly = (vv.get('ly_do') or '') + ' ' + json.dumps(vv.get('events') or vv.get('job', {}).get('events') or '', ensure_ascii=False)
check('Viết brief báo lỗi', (vv.get('job') or {}).get('status') == 'loi', vv.get('job'))
check('lý do: trễ thanh toán, không phải "chưa đăng nhập"', 'trễ thanh toán' in ly and 'chưa đăng nhập. Bấm Đăng nhập' not in ly, ly[:400])
check('lý do chỉ cách gia hạn (Billing)', 'Billing' in ly, ly[:400])
t1 = cho_tin(MAT)
check('nhắn Telegram 1 tin trễ thanh toán', len(t1) == 1, t1)
check('tin không bảo bấm Đăng nhập', t1 and 'bấm Đăng nhập' not in t1[0]['text'] and 'máy dùng chung' in t1[0]['text'], t1)
check('mat-noi.json nhớ đợt (nguồn lượt chạy)', mn().get('claude') and mn().get('claude_tu') == 'luot', mn())

# 2) máy shop dựng bài vẫn trễ: không nhắn lặp; auth status (vẫn đăng nhập) không tính là chạy lại
a = req(APP, '/api/run', {"kenh": "ipad", "brief": "Bìa: TRỄ THANH TOÁN THỬ %d\nSlide 2: ý thử %d" % (K_, K_)})
va = cho_xong(APP, a['id'])
check('dựng bài báo lỗi trễ thanh toán', va['job']['status'] == 'loi' and 'trễ thanh toán' in (va.get('ly_do') or ''), (va['job']['status'], va.get('ly_do')))
req(APP, '/api/health?force=1')
time.sleep(1.5)
check('không nhắn lặp + auth status không báo chạy lại', len(tin(MAT)) == 1 and not tin(LAI) and mn().get('claude'), (len(tin(MAT)), len(tin(LAI)), mn()))

# 3) kiểm Canva lúc trễ thanh toán (mở app) cũng nhận ra, không nhắn lặp
req(APP, '/api/canva-tt', {"kiem": True})
for _ in range(60):
    c = req(APP, '/api/canva-tt')
    if c.get('tt') not in ('dang',):
        break
    time.sleep(0.5)
lg = open(G + '/app-log.txt', encoding='utf-8', errors='replace').read()
check('app-log ghi mất nối do trễ thanh toán', 'mat noi claude: MAT (trễ thanh toán gói Claude)' in lg)
check('kiểm Canva: không nhắn lặp', len(tin(MAT)) == 1, len(tin(MAT)))

# 4) trả tiền xong: máy dùng chung Viết brief lại chạy được -> nhắn chạy lại 1 tin
os.remove(F)
v2 = req(K, '/api/viet-brief', {"kenh": "ipad", "chu_de": "Các cài đặt giúp iPad tiện lợi hơn"}, h=T)
vv2 = cho_xong(K, v2['id'], h=T)
check('Viết brief lại: xong', (vv2.get('job') or {}).get('status') == 'xong', vv2.get('job'))
t2 = cho_tin(LAI)
check('nhắn 1 tin Claude chạy lại', len(t2) == 1, t2)
check('mat-noi.json bỏ đợt', not mn().get('claude'), mn())

# 5) lỗi đăng nhập thật vẫn báo như cũ
src = open(G + '/server.py', encoding='utf-8').read()
ns = {}
exec(src[src.index('LOI_THANH_TOAN = ('):src.index('def explain_err')], ns)
check('chữ "Not logged in" không bị coi là trễ thanh toán', not ns['_loi_thanh_toan']('Not logged in · Please run /login'))
check('dấu nháy cong (’) vẫn nhận ra', ns['_loi_thanh_toan']('Claude Code can’t use your Claude subscription'))
print('KẾT QUẢ: %d đạt, %d lỗi' % tuple(ok))
