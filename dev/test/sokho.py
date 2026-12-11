# fen 11/12 12h25 "sao ô này không check dc kho để lấy thông tin đúng" (ô Hỏi / sửa bài: connector POLY bị đăng xuất, Claude không biết kho
# app vừa cập nhật nằm đâu), chọn "Đọc sổ kho app vừa cập nhật" + "Bài có máy / giá là tự đối chiếu". Thử (trong tiến trình, không cần app chạy):
# sổ kho kho-may.md ghi từ kho-web.json (giờ, 2 kênh, số máy, giá, tình trạng, pin, không seri / HH / ghi chú), vòng lịch ghi lại khi kho đổi,
# luật chung + kiểm thông tin + luật 16e trỏ tới sổ.   cd /home/claude/bug3 && python3 sokho.py
import json, os, sys, time
T = '/home/claude/bug3/tgl'
os.chdir(T); sys.path.insert(0, T); sys.argv = ['x']
import server as S
ok = bad = 0
def check(n, c, x=None):
    global ok, bad
    ok += bool(c); bad += (not c)
    print(('✓ ' if c else '✗ ') + n + ('' if c else ' ' + json.dumps(x, ensure_ascii=False, default=str)[:500]))
SK = S.so_kho_file()
if os.path.exists(SK): os.remove(SK)
cu = S.read_json(S.KHO_WEB_F, None)
luc = time.mktime((2026, 12, 11, 12, 18, 0, 0, 0, -1))
S.write_json(S.KHO_WEB_F, {"luc": luc, "cot": ["#", "Tên máy & seri", "Giá bán", "HH", "Ghi chú"], "may": [
    {"kenh": "laptop", "ten": "Lenovo ThinkPad P15 i7 - 10750H ·Quadro RTX 4000 8GB 32GB ·1TB", "so": 1, "gia": "21,8 triệu", "tinh": "99%", "pin": ""},
    {"kenh": "laptop", "ten": "Lenovo ThinkPad T16 Gen 3 Ultra 5 125U ·16GB", "so": 2, "gia": "23,5 triệu", "tinh": "cận 99%", "pin": "pin 90%"},
    {"kenh": "ipad", "ten": "iPad Gen 11 128GB ·Blue ·Wifi", "so": 8, "gia": "9,7–10,5 triệu", "tinh": "99% Fullbox", "pin": "96%"}]})
S.so_kho_ghi()
sk = open(SK, encoding='utf-8').read() if os.path.exists(SK) else ''
check('ghi sổ kho ở thư mục bài: noi-dung/kho-may.md', SK.replace('\\', '/').endswith('_bo-dung-design/noi-dung/kho-may.md') and sk, SK)
check('dòng đầu có giờ cập nhật kho (12:18 11/12/2026)', sk.startswith('# Kho máy Poly Store · cập nhật 12:18 11/12/2026'), sk[:80])
check('mỗi kênh 1 mục, có tổng số máy', '## Laptop · 3 máy, 2 dòng' in sk and '## iPad · 8 máy, 1 dòng' in sk, sk)
check('dòng máy: tên + cấu hình · số máy · giá · tình trạng · pin', '- Lenovo ThinkPad P15 i7 - 10750H ·Quadro RTX 4000 8GB 32GB ·1TB · 1 máy · 21,8 triệu · ngoại hình 99%' in sk
      and '- Lenovo ThinkPad T16 Gen 3 Ultra 5 125U ·16GB · 2 máy · 23,5 triệu · cận 99% · pin 90%' in sk
      and '- iPad Gen 11 128GB ·Blue ·Wifi · 8 máy · 9,7–10,5 triệu · 99% Fullbox · pin 96%' in sk, sk)
check('sổ ghi rõ không có seri / HH / ghi chú / khách, nhắc cập nhật khi cũ', 'không có seri, giá vốn, HH, ghi chú, khách' in sk and '🔄 Cập nhật kho' in sk)
t0 = os.path.getmtime(SK)
time.sleep(1.1); S.so_kho_ghi()
check('kho không đổi: không ghi lại sổ', os.path.getmtime(SK) == t0)
# vòng lịch: kho-web.json mới hơn -> ghi lại
d = S.read_json(S.KHO_WEB_F, {}); d["may"].append({"kenh": "ipad", "ten": "iPad Air 4 256G ·Pink ·4G", "so": 1, "gia": "10,7 triệu"})
time.sleep(1.1); S.write_json(S.KHO_WEB_F, d)
mt = os.path.getmtime(S.KHO_WEB_F)
if mt != S._SO_KHO.get("mt"):
    S._SO_KHO["mt"] = mt; S.so_kho_ghi()
check('kho đổi: sổ ghi lại (máy mới có trong sổ)', '- iPad Air 4 256G ·Pink ·4G · 1 máy · 10,7 triệu' in open(SK, encoding='utf-8').read())
src = open(T + '/server.py', encoding='utf-8').read()
check('vòng lịch tự ghi sổ kho khi kho-web.json đổi', '_SO_KHO["mt"] = mt' in src and 'so_kho_ghi()' in src.split('def lich_loop')[1] if 'def lich_loop' in src else '_SO_KHO["mt"] = mt' in src)
lc = open(T + '/prompts/luat-chung.md', encoding='utf-8').read()
check('luật chung (nạp mọi lượt): đọc sổ kho, tự đối chiếu khi bài có máy, không tìm kho chỗ khác', 'noi-dung/kho-may.md' in lc and 'tự đọc sổ, đối chiếu tên, cấu hình, giá' in lc
      and 'Không đi tìm kho ở chỗ khác (thư mục E:/Tool' in lc and 'giá hoặc chữ fen tự viết lệch sổ thì giữ' in lc, lc[lc.find('Sổ kho'):lc.find('Sổ kho') + 300])
KIT = '/home/claude/tiktok-post/social-claude'
kt = open(KIT + '/_bo-dung-design/plugin/poly-carousel/agents/kiem-thong-tin.md', encoding='utf-8').read()
q = open(KIT + '/POLY-quy-tac-lam-content.md', encoding='utf-8').read()
check('agent kiểm thông tin + luật 16e trỏ tới sổ kho', 'noi-dung\\kho-may.md' in kt and '**Sổ kho do app ghi (11/12):**' in q)
# fen 11/12 14h07: phiên chạy tiếp vẫn nói "kho đăng xuất" -> mỗi lệnh (sửa, dựng, trả lời, Viết brief, chat brief) nhắc thẳng sổ kho
job = {"id": "thu-sokho", "kenh": "laptop", "brief": "Slide 5 – ThinkPad P15", "thu_muc_bai": T + "/ws/Laptop/T12_Thu"}
for ten, p in (("sửa (phiên mới)", S.build_prompt_sua(job, "check kho lại", [], [], False)), ("sửa (chạy tiếp phiên)", S.build_prompt_sua(job, "kiểm tra bài viết", [], [], True)),
               ("dựng", S.build_prompt_dung(dict(job, anh=[]))), ("trả lời câu hỏi", S.build_prompt_tra_loi(job, [{"q": "a?", "opts": ["x", "y"]}], {"0": "1"}))):
    check('lệnh %s: nhắc sổ kho (đường dẫn, giờ, số máy), không cần POLY' % ten, 'Sổ kho mới nhất (fen 11/12): "' in p and 'noi-dung/kho-may.md' in p
          and 'cập nhật 12:18 11/12/2026; Laptop · 3 máy; iPad · 9 máy' in p and 'Không cần connector POLY' in p, p[-700:])
os.remove(SK)
check('chưa có sổ kho: lệnh không nhắc', 'Sổ kho mới nhất' not in S.build_prompt_sua(job, "x", [], [], True))
S.so_kho_ghi()
if cu is not None: S.write_json(S.KHO_WEB_F, cu)
print("\n%d đạt, %d lỗi" % (ok, bad)); sys.exit(1 if bad else 0)
