# -*- coding: utf-8 -*-
"""
POLY DUNG BAI - app nhap brief, bam Chay, Claude Code (plugin poly-carousel) tu dung slide.

Chay: pythonw server.py  (hoac bam icon "Poly Dung Bai" ngoai Desktop)
Mo:   http://127.0.0.1:8777  (cong 8765 la cua tool dang bai, khong dung chung)

Chi dung thu vien co san cua Python 3.12, khong can cai them gi.
Moi bai = 1 thu muc trong jobs/<id>/ : job.json, brief, anh fen gui, stream-N.jsonl (log Claude).
Trang thai luon doc lai tu file log, nen tat app giua chung roi mo lai van xem tiep duoc.
"""
import base64
import collections
import gzip
import io
import json
import math
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import traceback
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, unquote, urlparse

APP = os.path.dirname(os.path.abspath(__file__))
JOBS = os.path.join(APP, "jobs")
UI = os.path.join(APP, "ui")
PROMPTS = os.path.join(APP, "prompts")
mimetypes.add_type("font/woff2", ".woff2")
IS_WIN = os.name == "nt"
IS_MAC = sys.platform == "darwin"   # MacBook của fen (30/10): chạy đủ như máy shop; mọi nhánh Windows giữ nguyên
CREATE_NO_WINDOW = 0x08000000
CREATE_NEW_PROCESS_GROUP = 0x00000200

DEFAULT_CFG = {
    "port": 8777,
    "thu_muc_lam_viec": "E:\\Social Claude",
    "them_thu_muc": [
        "C:\\Users\\Dao\\Pictures\\PolySocial",
        "C:\\Users\\Dao\\Pictures\\Screenshots",
        "C:\\Users\\Dao\\Downloads",
        "E:\\Tool\\Anh",
    ],
    "che_do_quyen": "acceptEdits",
    # lenh duoc chay khong hoi (ngoai danh sach trong E:\Social Claude\.claude\settings.json); khong co lenh xoa
    "cho_phep_them": [
        "Bash(python *)", "Bash(python3 *)", "Bash(py *)", "Bash(node *)", "Bash(curl *)", "Bash(ls *)",
        "Bash(mkdir *)", "Bash(cp *)", "Bash(mv *)", "Bash(cat *)", "Bash(head *)", "Bash(tail *)",
        "Bash(wc *)", "Bash(find *)", "Bash(grep *)", "Bash(cd *)", "Bash(echo *)", "Bash(sleep *)",
        "Bash(stat *)", "Bash(du *)", "Bash(file *)", "Bash(sort *)", "Bash(diff *)",
        "PowerShell(python *)", "PowerShell(py *)", "PowerShell(Get-ChildItem *)", "PowerShell(Copy-Item *)",
        "PowerShell(Move-Item *)", "PowerShell(New-Item *)", "PowerShell(Test-Path *)",
        "PowerShell(Get-Content *)", "PowerShell(Start-Sleep *)", "WebSearch", "WebFetch",
        # connector Canva của tài khoản Claude (claude.ai > Customize > Connectors), fen nối 6/11
        "mcp__claude_ai_Canva",
    ],
    # thiết kế mẫu trên Canva cho "Dựng bằng Canva" (link canva.com/design/... hoặc mã D...), đặt ở Kiểm máy > Canva
    "canva_mau": {"ipad": "", "laptop": ""},
    "canva_thu_muc": "POLY Dựng Bài",
    "theme_thu_muc": "POLY Theme",       # kho theme Canva tự lấy mọi thiết kế trong thư mục Canva này (fen 10/11)
    # kho theme chung trên Google Drive (fen 10/11 15h51 "cài link đó làm kho mặc định, các app cài máy khác tự update"):
    # link chia sẻ công khai của file kho-theme-canva.json; máy nào cài cũng có sẵn, tự tải lại khi mở app và mỗi 2 giờ
    "kho_chung_link": "",
    # dùng chung (fen 12/11): máy khác (Mac) mở app của máy này qua mạng, không cần đăng nhập Claude
    "chung_bat": False, "chung_may": {},
    "model": "",
    "lenh_claude": [],
    # tài khoản Claude nào đăng nhập cũng làm được: mỗi lượt chạy app tự nạp plugin dựng bài + luật chung,
    # không phụ thuộc plugin đã cài theo user Windows hay CLAUDE.md riêng của máy
    "plugin_dir": "E:\\Social Claude\\_bo-dung-design\\plugin\\poly-carousel",
    "quy_tac": [
        "E:\\Social Claude\\POLY-quy-tac-lam-content.md",
        "E:\\Social Claude\\_bo-dung-design\\BAT-DAU-TU-DAY-DESIGN.md",
        "E:\\Social Claude\\_bo-dung-design\\noi-dung\\quy-tac-xay-kenh.md",
        "E:\\Social Claude\\_bo-dung-design\\noi-dung\\tep-nguoi-xem.md",
        "E:\\Social Claude\\_bo-dung-design\\hashtag-tiktok.md",
    ],
    "tu_chay": "C:\\Users\\Dao\\Pictures\\PolySocial\\_tu-chay",
    "thu_muc_bai": {"laptop": "E:\\Social Claude\\Laptop", "ipad": "E:\\Social Claude\\iPad"},
    "kenh": {
        "laptop": {"ten": "Laptop", "handle": "@polystorelaptop"},
        "ipad": {"ten": "iPad", "handle": "@poly.store"},
    },
}

# ---------------------------------------------------------------- máy Mac: thư mục (fen 30/10 "set tự cài đặt trong máy khỏi hỏi")
# Mac không có ổ E / user Dao: ~/Social Claude = E:\Social Claude (Laptop/, iPad/, _bo-dung-design/ …),
# ~/Pictures/PolySocial/_tu-chay = hàng chờ Photoshop, thư mục chứa server.py = E:\Tool\poly-dung-bai.
# Lần đầu mở app thì ghi 2 thư mục gốc vào config.json (mac_chuan_bi); muốn đổi thì sửa config.json rồi mở lại app.
# máy Windows khác máy shop (cài bằng "Poly Dung Bai Setup.exe", fen 6/11 "chuyển thành exe cho nhiều người sài"):
# không có E:\Social Claude / C:\Users\Dao thì app tự dùng thư mục trong máy này (như Mac) và đổi đường dẫn máy shop.
SHOP_GOC = "E:\\Social Claude"
SHOP_HANG_CHO = "C:\\Users\\Dao\\Pictures\\PolySocial\\_tu-chay"
WIN_GOC = os.path.join(os.path.expanduser("~"), "Social Claude")
WIN_HANG_CHO = os.path.join(os.path.expanduser("~"), "Pictures", "PolySocial", "_tu-chay")
PY_KEM = os.path.join(os.path.dirname(APP), "python")     # Python đi kèm bản cài .exe: <thư mục cài>\python, app ở <thư mục cài>\app
MAC_GOC = os.path.join(os.path.expanduser("~"), "Social Claude")
MAC_HANG_CHO = os.path.join(os.path.expanduser("~"), "Pictures", "PolySocial", "_tu-chay")
_WIN_DD = re.compile(r"^\s*(?:[A-Za-z]:[\\/]|\\\\)")


def la_duong_dan_win(p):
    """Đường dẫn của máy Windows (E:\\..., C:/..., \\\\máy\\...): trên Mac không dùng được."""
    return isinstance(p, str) and bool(_WIN_DD.match(p))


def _nfc(s):
    """Mac hay lưu tên file tiếng Việt dạng NFD: chuẩn hoá NFC trước khi so đường dẫn / tên thư mục."""
    import unicodedata
    return unicodedata.normalize("NFC", s) if isinstance(s, str) else s


def mac_bang(goc, hang_cho):
    """Bảng đổi đường dẫn máy shop -> máy này (dài trước ngắn sau). Luật, plugin, lệnh mẫu ghi đường dẫn máy shop."""
    return [
        ("C:/Users/Dao/Pictures/PolySocial/_tu-chay", hang_cho),
        ("E:/Tool/poly-dung-bai", APP),
        ("E:/Social Claude", goc),
        ("C:/Users/Dao", os.path.expanduser("~")),
    ]


_MAC_RE = {}


def mac_doi(text, bang):
    """Đổi gốc đường dẫn máy shop trong 1 đoạn chữ (lệnh giao Claude, luật chung, dòng THU_MUC_BAI=) sang đường dẫn máy này.
    Nhận cả \\ lẫn /, ổ đĩa hoa / thường; phần đường dẫn ngay sau gốc (tới dấu cách / ngoặc) đổi \\ thành /."""
    if not text:
        return text
    for win, mac in bang:
        r = _MAC_RE.get(win)
        if r is None:
            p = win.split("/")
            r = _MAC_RE[win] = re.compile(r"(?<![\w/\\])" + re.escape(p[0]) + r"[\\/]+" + r"[\\/]+".join(re.escape(x) for x in p[1:])
                                          + r"(?![\w-])((?:[\\/][^\s\"'`<>|*?\\/]*)*)", re.I)
        text = r.sub(lambda m: mac.rstrip("/") + m.group(1).replace("\\", "/"), text)
    return text


def mac_cfg(cfg):
    """Máy Mac: đổi các đường dẫn máy shop trong cấu hình (mặc định của app, hay config.json chép từ máy shop) sang thư mục
    trên Mac. Fen tự ghi đường dẫn Mac trong config.json thì giữ. Đường dẫn máy shop không có trên Mac (E:\\Tool\\Anh) thì bỏ."""
    goc = cfg.get("thu_muc_lam_viec")
    goc = os.path.expanduser(goc) if goc and not la_duong_dan_win(goc) else MAC_GOC
    q = cfg.get("tu_chay")
    q = os.path.expanduser(q) if q and not la_duong_dan_win(q) else MAC_HANG_CHO
    cfg["thu_muc_lam_viec"], cfg["tu_chay"] = goc, q
    bang = mac_bang(goc, q)

    def doi(v):
        if not isinstance(v, str) or not v:
            return v
        if not la_duong_dan_win(v):
            return os.path.expanduser(v)
        m = mac_doi(v, bang)
        return None if la_duong_dan_win(m) else m

    cfg["plugin_dir"] = doi(cfg.get("plugin_dir")) or ""
    cfg["quy_tac"] = [x for x in (doi(x) for x in cfg.get("quy_tac") or []) if x]
    cfg["thu_muc_bai"] = {k: doi(v) or "" for k, v in (cfg.get("thu_muc_bai") or {}).items()}
    tm = [x for x in (doi(x) for x in cfg.get("them_thu_muc") or []) if x]
    if not any((q + "/").startswith(x.rstrip("/") + "/") for x in tm):
        tm.append(q)
    cfg["them_thu_muc"] = tm
    for k in ("chrome_path", "chrome_user_data"):
        if la_duong_dan_win(cfg.get(k)):
            cfg.pop(k, None)
    if any(la_duong_dan_win(x) for x in cfg.get("lenh_claude") or []):
        cfg["lenh_claude"] = []
    return cfg


def win_cfg(cfg):
    """Máy Windows không phải máy shop (không có E:\\Social Claude, không có C:\\Users\\Dao): dùng ~\\Social Claude và
    ~\\Pictures\\PolySocial\\_tu-chay, đổi các đường dẫn máy shop trong cấu hình sang máy này. Máy shop không đổi gì."""
    if os.path.isdir(SHOP_GOC) or os.path.isdir("C:\\Users\\Dao"):     # máy shop: giữ nguyên mọi thứ
        return cfg
    k = lambda x: os.path.normcase(os.path.normpath(x or ""))
    goc, q = cfg.get("thu_muc_lam_viec") or SHOP_GOC, cfg.get("tu_chay") or SHOP_HANG_CHO
    cfg["thu_muc_lam_viec"] = goc = WIN_GOC if k(goc) == k(SHOP_GOC) else goc
    cfg["tu_chay"] = q = WIN_HANG_CHO if k(q) == k(SHOP_HANG_CHO) else q
    cfg["_may_moi"] = True
    bang = mac_bang(goc, q)

    def doi(v):
        if not isinstance(v, str) or not v:
            return v
        m = mac_doi(v, bang)
        return os.path.normpath(m) if m != v else v

    cfg["plugin_dir"] = doi(cfg.get("plugin_dir")) or ""
    cfg["quy_tac"] = [doi(x) for x in cfg.get("quy_tac") or [] if x]
    cfg["thu_muc_bai"] = {kk: doi(v) or "" for kk, v in (cfg.get("thu_muc_bai") or {}).items()}
    tm = [doi(x) for x in cfg.get("them_thu_muc") or [] if x]
    tm = [x for x in tm if os.path.isdir(x)]       # E:\\Tool\\Anh, Screenshots… máy này không có thì bỏ
    if not any(k(q) == k(x) or k(q).startswith(k(x) + os.sep) for x in tm):
        tm.append(os.path.dirname(q))
    cfg["them_thu_muc"] = tm
    if any(la_duong_dan_win(x) and not os.path.exists(x) for x in cfg.get("lenh_claude") or []):
        cfg["lenh_claude"] = []
    return cfg


def doi_goc():
    """Máy này phải đổi đường dẫn máy shop trong lệnh / luật (Mac, hay Windows máy mới cài bằng file .exe)."""
    return IS_MAC or bool(CFG.get("_may_moi"))


LOCK = threading.RLock()
STATE = {}  # job_id -> parsed state cache


# ---------------------------------------------------------------- tien ich
def load_cfg():
    cfg = json.loads(json.dumps(DEFAULT_CFG))
    p = os.path.join(APP, "config.json")
    if os.path.exists(p):
        try:
            with open(p, "r", encoding="utf-8-sig") as f:
                user = json.load(f)
            for k, v in user.items():
                if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                    cfg[k].update(v)
                else:
                    cfg[k] = v
        except Exception as e:  # config hong thi dung mac dinh
            log("config.json loi: %s" % e)
    if IS_MAC:
        cfg = mac_cfg(cfg)
    elif IS_WIN:
        cfg = win_cfg(cfg)
    return cfg


CFG = load_cfg()


def log(s):
    try:
        with open(os.path.join(APP, "app-log.txt"), "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + str(s) + "\n")
    except Exception:
        pass


def now():
    return time.time()


def read_json(p, default=None):
    for k in range(5):
        try:
            with open(p, "r", encoding="utf-8-sig") as f:  # -sig: file fen sửa bằng Notepad có BOM vẫn đọc được
                return json.load(f)
        except PermissionError:  # Windows: file đang bị ghi đè (os.replace) -> thử lại
            time.sleep(0.05)
        except Exception:
            return default
    return default


def write_json(p, data):
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    for k in range(20):  # Windows: luồng khác đang mở đọc file -> os.replace lỗi quyền, chờ chút thử lại
        try:
            os.replace(tmp, p)
            return
        except PermissionError:
            time.sleep(0.05)
    os.replace(tmp, p)


def job_dir(jid):
    if not re.fullmatch(r"[0-9a-zA-Z_-]{6,64}", jid or ""):
        raise ValueError("id sai")
    return os.path.join(JOBS, jid)


def load_job(jid):
    return read_json(os.path.join(job_dir(jid), "job.json"))


# ---------- nhớ job.json để đọc danh sách bài (fen 13/11 18h50 "tối ưu app") ----------
# Danh sách bài (mỗi máy mở app hỏi 5 giây/lần) và hàng chờ hẹn (15 giây/lần) trước đây mở + đọc lại ~230 job.json mỗi lần.
# Giờ nhớ theo giờ sửa + cỡ file: chỉ đọc lại bài vừa đổi. File vừa sửa trong 3 giây gần đây luôn đọc lại (ổ FAT/exFAT
# ghi giờ sửa thô, 2 lần ghi sát nhau có thể trùng giờ). CHỈ ĐỌC: nơi gọi không được sửa dict trả về (sửa thì load_job).
_JOB_NHO = {}
_JOB_NHO_KHOA = threading.Lock()


def job_nho(jid):
    p = os.path.join(JOBS, jid, "job.json")
    try:
        st = os.stat(p)
    except OSError:
        with _JOB_NHO_KHOA:
            _JOB_NHO.pop(jid, None)
        return None
    k = (st.st_mtime_ns, st.st_size)
    with _JOB_NHO_KHOA:
        c = _JOB_NHO.get(jid)
    if c and c[0] == k and time.time() - st.st_mtime > 3:
        return c[1]
    j = read_json(p)
    if isinstance(j, dict):
        with _JOB_NHO_KHOA:
            _JOB_NHO[jid] = (k, j)
    return j


def job_nho_don(con):
    """Bỏ khỏi bộ nhớ các bài không còn trong thư mục jobs (đã dời đi)."""
    with _JOB_NHO_KHOA:
        for jid in [x for x in _JOB_NHO if x not in con]:
            _JOB_NHO.pop(jid, None)


def save_job(job):
    write_json(os.path.join(job_dir(job["id"]), "job.json"), job)


def proc_start(pid):
    """Gio (epoch) tien trinh pid duoc tao, None neu khong doc duoc."""
    try:
        if IS_WIN:
            import ctypes

            k = ctypes.windll.kernel32
            h = k.OpenProcess(0x1000, False, int(pid))
            if not h:
                return None

            class FT(ctypes.Structure):
                _fields_ = [("lo", ctypes.c_uint32), ("hi", ctypes.c_uint32)]

            c, e, kk, u = FT(), FT(), FT(), FT()
            ok = k.GetProcessTimes(h, ctypes.byref(c), ctypes.byref(e), ctypes.byref(kk), ctypes.byref(u))
            k.CloseHandle(h)
            if not ok:
                return None
            return ((c.hi << 32) | c.lo) / 1e7 - 11644473600
        if IS_MAC:   # Mac không có /proc
            return mac_proc_start(pid)
        with open("/proc/%d/stat" % int(pid)) as f:
            ticks = int(f.read().rsplit(")", 1)[1].split()[19])
        with open("/proc/stat") as f:
            btime = next(int(l.split()[1]) for l in f if l.startswith("btime"))
        return btime + ticks / os.sysconf("SC_CLK_TCK")
    except Exception:
        return None


def pid_alive(pid, started=None):
    """started = gio app bat luot chay. PID con song nhung tao luc khac (lech > 60 giay) = tien trinh khac
    (Windows cap lai PID sau khi tat may) -> coi nhu luot da ket thuc."""
    if not pid:
        return False
    if started:
        t = proc_start(pid)
        if t and abs(t - started) > 60:
            return False
    if IS_WIN:
        import ctypes

        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, int(pid))  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        code = ctypes.c_ulong()
        ok = k.GetExitCodeProcess(h, ctypes.byref(code))
        k.CloseHandle(h)
        return bool(ok) and code.value == 259  # STILL_ACTIVE
    try:
        os.kill(int(pid), 0)
    except OSError:
        return False
    try:  # zombie (linux, khi chay thu) coi nhu da xong
        with open("/proc/%d/stat" % int(pid)) as f:
            if f.read().split(")")[-1].split()[0] == "Z":
                return False
    except Exception:
        pass
    return True


def kill_tree(pid):
    if not pid:
        return
    if IS_WIN:
        subprocess.call(
            ["taskkill", "/PID", str(pid), "/T", "/F"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=CREATE_NO_WINDOW,
        )
    elif IS_MAC:
        mac_kill_cay(pid)
    else:
        try:
            os.killpg(int(pid), 15)
        except Exception:
            try:
                os.kill(int(pid), 15)
            except Exception:
                pass


# ---------------------------------------------------------------- máy Mac: tiến trình
def _ps(*a):
    try:
        return subprocess.run(["ps"] + list(a), capture_output=True, text=True, timeout=10).stdout
    except Exception:
        return ""


def mac_proc_start(pid):
    """Giờ tiến trình được tạo = bây giờ - thời gian đã chạy (ps etime: [[dd-]hh:]mm:ss). None nếu không còn."""
    s = _ps("-o", "etime=", "-p", str(int(pid))).strip()
    m = re.fullmatch(r"(?:(\d+)-)?(?:(\d+):)?(\d+):(\d+)", s)
    if not m:
        return None
    d, h, mi, se = (int(x or 0) for x in m.groups())
    return time.time() - (((d * 24 + h) * 60 + mi) * 60 + se)


def mac_kill_cay(pid):
    """Dừng Claude + mọi tiến trình con (như taskkill /T của Windows): lấy cả cây con trước (cha chết thì con bị
    chuyển sang launchd, mất dấu), dừng cả nhóm tiến trình, rồi từng con; 3 giây sau còn sống thì giết hẳn."""
    pid = int(pid)
    con = {}
    for ln in _ps("-A", "-o", "pid=,ppid=").splitlines():
        x = ln.split()
        if len(x) == 2 and x[0].isdigit() and x[1].isdigit():
            con.setdefault(int(x[1]), []).append(int(x[0]))
    cay, i = [pid], 0
    while i < len(cay):
        cay += [c for c in con.get(cay[i], []) if c not in cay]
        i += 1
    try:
        os.killpg(pid, 15)
    except Exception:
        pass
    for p in cay:
        try:
            os.kill(p, 15)
        except Exception:
            pass
    for _ in range(30):
        time.sleep(0.1)
        if not any(_con_song(p) for p in cay):
            return
    for p in cay:
        try:
            os.kill(p, 9)
        except Exception:
            pass


def _con_song(p):
    try:
        os.kill(p, 0)
        return True
    except OSError:
        return False


# ---------------------------------------------------------------- tim Claude Code
_CLAUDE = {"cmd": None, "version": None, "err": None, "t": 0}


def resolve_claude():
    """Tra ve lenh goi Claude Code (list). Khong di qua cmd.exe neu tranh duoc."""
    if CFG.get("lenh_claude"):
        return list(CFG["lenh_claude"])
    home = os.path.expanduser("~")
    cands = []
    if IS_WIN:
        cands += [
            os.path.join(home, ".local", "bin", "claude.exe"),
            os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "claude", "claude.exe"),
        ]
    elif IS_MAC:
        cands += mac_cho_claude(home)
    for c in cands:
        if c and os.path.isfile(c):
            return [c]
    exe = shutil.which("claude.exe") if IS_WIN else None
    if exe:
        return [exe]
    # npm global: doc package.json de lay file chay that (cli.js hoac .exe)
    roots = []
    if IS_WIN and os.environ.get("APPDATA"):
        roots.append(os.path.join(os.environ["APPDATA"], "npm", "node_modules"))
    try:
        npm_root = subprocess.run(
            ["npm.cmd" if IS_WIN else "npm", "root", "-g"],
            capture_output=True, text=True, timeout=20,
            creationflags=CREATE_NO_WINDOW if IS_WIN else 0,
        ).stdout.strip()
        if npm_root:
            roots.append(npm_root)
    except Exception:
        pass
    node = shutil.which("node")
    for r in roots:
        pkg = os.path.join(r, "@anthropic-ai", "claude-code")
        pj = read_json(os.path.join(pkg, "package.json"), {}) or {}
        b = pj.get("bin")
        if isinstance(b, dict):
            b = b.get("claude") or next(iter(b.values()), None)
        cand = [b] if b else []
        cand += ["cli.js", "bin/claude.exe", "bin/claude"]
        for rel in cand:
            fp = os.path.normpath(os.path.join(pkg, rel))
            if not os.path.isfile(fp):
                continue
            if fp.lower().endswith((".js", ".mjs", ".cjs")):
                if node:
                    return [node, fp]
            elif fp.lower().endswith(".exe") or not IS_WIN:
                return [fp]
    c = shutil.which("claude")
    if c:
        if IS_WIN and c.lower().endswith((".cmd", ".bat")):
            # chi truyen co dinh qua cmd.exe; brief di qua stdin nen khong lo ky tu dac biet
            return [os.environ.get("COMSPEC", "cmd.exe"), "/d", "/c", c]
        return [c]
    return None


def mac_cho_claude(home):
    """Chỗ Claude Code hay nằm trên Mac (bản cài chính thức, Homebrew, npm, nvm): app mở từ Finder có thể thiếu PATH."""
    import glob
    ds = [os.path.join(home, ".local", "bin", "claude"), os.path.join(home, ".claude", "local", "claude"),
          "/opt/homebrew/bin/claude", "/usr/local/bin/claude", os.path.join(home, ".npm-global", "bin", "claude")]
    ds += sorted(glob.glob(os.path.join(home, ".nvm", "versions", "node", "*", "bin", "claude")), reverse=True)
    return [x for x in ds if os.access(x, os.X_OK)]


# ---------------------------------------------------------------- model từng việc (fen 29/10 19h31 "trong app khi làm fen tự chuyển model cần thiết")
MODEL_OK = ("", "opus", "sonnet", "haiku")        # "" = model mặc định của tài khoản
MODEL_VIEC = {   # khoá config: (mặc định, các model cho chọn). Fen chốt 29/10 19h47: "chọn opus mặc định đi, chậm xíu mà kĩ"
    # fen 10/11 (hết hạn mức tuần 9/11, 1 lượt Sửa Opus ~12 USD): Dựng bài + Viết brief giữ Opus, Sửa / Chạy tiếp / Chat / Caption
    # mặc định Sonnet; ô Sửa bài vẫn có chọn Opus cho lần sửa khó
    "model_dung": ("opus", ("", "opus", "sonnet")),       # dựng bài Photoshop
    "model_dung_canva": ("sonnet", ("", "opus", "sonnet")),   # dựng bài Canva (mẫu kênh / theme có sẵn bố cục; fen 10/11 15h22 chọn Sonnet)
    "model_sua": ("sonnet", ("", "opus", "sonnet")),      # sửa bài, chạy tiếp, trả lời câu hỏi Claude hỏi
    "model_brief": ("opus", ("", "opus", "sonnet")),      # Viết brief
    "model_chat": ("sonnet", ("", "opus", "sonnet", "haiku")),     # Chat sửa brief
    "model_caption": ("sonnet", ("", "opus", "sonnet", "haiku")),  # Viết caption
    "model_duyet": ("opus", ("", "opus", "sonnet")),      # agent duyệt + thiết kế bài Photoshop ("" = theo phiên chính)
    "model_duyet_canva": ("sonnet", ("", "opus", "sonnet")),  # agent duyệt bài Canva (fen 10/11 15h22)
    "model_quytac": ("sonnet", ("", "opus", "sonnet")),   # nút Quy tắc: ghi luật mới vào file quy tắc (30/10; 10/11 đổi Sonnet)
    "model_hoi": ("sonnet", ("", "opus", "sonnet", "haiku")),     # 💬 Hỏi app (fen 15/11 "thêm chat bot để hỏi")
    "model_goi_y": ("sonnet", ("", "opus", "sonnet")),     # 💡 Gợi ý bài từ kho Polysto (fen 15/11)
}
VIEC_AN = ("brief", "quy-tac", "hoi", "goi-y")   # việc ẩn, không phải bài: Viết brief / Chat brief, Ghi quy tắc, 💬 Hỏi app


def model_viec(k):
    mac, cho = MODEL_VIEC[k]
    if k in CFG:
        v = CFG.get(k)
    elif k == "model_dung" and CFG.get("model"):
        v = CFG.get("model")               # khoá cũ
    else:
        v = mac
    return v if v in cho else mac


def model_cai(data=None):
    """Kiểm máy > Model: model mặc định từng việc."""
    data = data or {}
    keys = {}
    for k, (mac, cho) in MODEL_VIEC.items():
        if k in data:
            v = (data.get(k) or "").strip().lower()
            if v not in cho:
                raise ValueError("Model không hợp lệ cho " + k)
            keys[k] = v
    if keys:
        save_cfg_keys(keys)
        CFG.update(keys)
    return {k: model_viec(k) for k in MODEL_VIEC}


AGENT_OPUS = 'luôn gọi với model "opus" (tham số model của Agent), kể cả khi phiên này chạy model khác.'


KHACH_MODEL = "sonnet"     # fen 13/11 15h22 "máy con sẽ ưu tiên chọn model làm nhanh"


def model_cho(job, k):
    """Model "Theo cài đặt" của 1 việc trong bài. Bài máy dùng chung: Opus / mặc định tài khoản đổi thành Sonnet (nhanh);
    máy đó tự chọn Opus trong ô Model thì vẫn theo lựa chọn (job.model / model_sua / model_duyet)."""
    m = model_viec(k)
    if (job or {}).get("khach") and m in ("", "opus"):
        return KHACH_MODEL
    return m


def cau_model_duyet(m):
    return ('luôn gọi với model "%s" (tham số model của Agent), kể cả khi phiên này chạy model khác.' % m) if m else \
        "gọi theo model của phiên này (không ghi tham số model của Agent)."


def env_claude():
    """Môi trường chạy Claude Code: luôn dùng tài khoản Claude đang đăng nhập (gói Pro / Max). Máy có biến ANTHROPIC_API_KEY /
    ANTHROPIC_AUTH_TOKEN thì Claude Code dùng key đó thay cho tài khoản (tính tiền API) -> app bỏ đi, trừ khi config "dung_api_key": true."""
    env = dict(os.environ)
    if CFG.get("dung_api_key") is not True:
        for k in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
            env.pop(k, None)
    if IS_WIN and os.path.isfile(os.path.join(PY_KEM, "python.exe")):   # bản cài .exe: lệnh python = Python đi kèm (có thư viện ảnh)
        cu = [x for x in (env.get("PATH") or "").split(os.pathsep) if x]
        env["PATH"] = os.pathsep.join([PY_KEM, os.path.join(PY_KEM, "Scripts")] + cu)
        env["POLY_PYTHON"] = os.path.join(PY_KEM, "python.exe")
    if CFG.get("_may_moi"):
        env["POLY_TU_CHAY"] = CFG.get("tu_chay") or WIN_HANG_CHO
    return env


def claude_info(force=False):
    if not force and _CLAUDE["t"] and now() - _CLAUDE["t"] < (300 if _CLAUDE.get("login") else 20):
        return _CLAUDE
    cmd = resolve_claude()
    _CLAUDE.update(cmd=cmd, version=None, err=None, t=now())
    if not cmd:
        _CLAUDE["err"] = "Không tìm thấy Claude Code trên máy (lệnh claude)."
        bao_mat_noi("claude", True, "không chạy được (không tìm thấy lệnh claude)", "auth")
        return _CLAUDE
    try:
        out = subprocess.run(
            cmd + ["--version"], capture_output=True, timeout=60,
            creationflags=CREATE_NO_WINDOW if IS_WIN else 0,
        )
        v = (out.stdout or b"").decode("utf-8", "replace").strip() or (out.stderr or b"").decode("utf-8", "replace").strip()
        _CLAUDE["version"] = v.splitlines()[0] if v else "?"
    except Exception as e:
        _CLAUDE["err"] = "Gọi Claude Code lỗi: %s" % e
    _CLAUDE["login"] = None
    _CLAUDE["tk"] = {}
    try:
        out = subprocess.run(
            cmd + ["auth", "status"], capture_output=True, timeout=60, env=env_claude(),
            creationflags=CREATE_NO_WINDOW if IS_WIN else 0,
        )
        txt = (out.stdout or b"").decode("utf-8", "replace")
        m = re.search(r"\{.*\}", txt, re.S)
        if m:
            st = json.loads(m.group(0))
            _CLAUDE["login"] = bool(st.get("loggedIn"))
            # tài khoản đang đăng nhập (chỉ hiện trong app trên máy này)
            _CLAUDE["tk"] = {k: st.get(k2) for k, k2 in (("email", "email"), ("goi", "subscriptionType"), ("to_chuc", "orgName"), ("kieu", "authMethod"))
                             if st.get(k2)} if _CLAUDE["login"] else {}
        else:
            _CLAUDE["login"] = out.returncode == 0
    except Exception:
        pass
    if _CLAUDE["login"] is False:            # fen 14/11: báo Telegram khi mất nối / nối lại
        bao_mat_noi("claude", True, "bị đăng xuất (chưa đăng nhập)", "auth")
    elif _CLAUDE["login"]:
        bao_mat_noi("claude", False, nguon="auth")
    return _CLAUDE


# ---------------------------------------------------------------- prompt
def read_prompt(name):
    with open(os.path.join(PROMPTS, name), "r", encoding="utf-8") as f:
        return f.read()


def fill(tpl, data):
    def rep(m):
        return str(data.get(m.group(1), ""))
    return re.sub(r"\{([a-z_]+)\}", rep, tpl)


def build_prompt_dung(job):
    so_bai_ghi(0)    # sổ bài chung mới nhất cho agent tổng quan-ly-bai (bước 2)
    k = CFG["kenh"].get(job["kenh"], {})
    anh = job.get("anh") or []
    data = {
        "kenh": job["kenh"],
        "kenh_ten": "%s (%s)" % (k.get("ten", job["kenh"]), k.get("handle", "")),
        # fen hay gõ ngày vào ô Tên bài: coi là ngày đăng, tên bài để Claude đặt theo brief
        "ten_bai": (job.get("ten_bai") if job.get("ten_bai") and not _LA_NGAY.match(job["ten_bai"]) else "") or "(tự đặt theo brief)",
        "ngay_dang": ten_hien(job)[1] or "(chưa có, ghi ngày làm bài)",
        "anh_list": "\n".join("- " + a for a in anh) if anh else "- (không có)",
        "brief": job.get("brief", "").strip(),
        "ghi_chu": job.get("ghi_chu") or "(không)",
        "thu_muc_kenh": CFG["thu_muc_bai"].get(job["kenh"], ""),
        "job_dir": job_dir(job["id"]),
    }
    if job.get("dung_bang") == "canva":
        data.update(canva_bien(job))
        return fill(read_prompt("dung-canva.txt"), data) + nhac_so_kho()
    data["theme_ps"] = theme_ps_bien(job)
    return fill(read_prompt("dung-bai.txt"), data) + nhac_so_kho()


HOI_RE = re.compile(r"^[\s*_`-]*(?:\d+[.)]\s*)?[*_`]*HOI_FEN[*_`]*\s*:\s*(.+?)\s*$", re.M)


def tach_hoi(text):
    """Dòng HOI_FEN: câu hỏi | lựa chọn đang dùng | lựa chọn khác [| ...] -> [{q, opts}] (tối đa 3 câu, 4 lựa chọn)."""
    hoi = []
    for m in HOI_RE.finditer(text or ""):
        parts = [x.strip(" *_`") for x in m.group(1).split("|")]
        parts = [x for x in parts if x]
        if len(parts) >= 3 and len(hoi) < 3:
            hoi.append({"q": parts[0], "opts": parts[1:5]})
    return hoi, HOI_RE.sub("", text or "").strip()


def build_prompt_tra_loi(job, hoi, chon):
    dong = []
    for i, h in enumerate(hoi):
        c = chon.get(str(i))
        if c is None:
            continue
        o = h["opts"][int(c)] if str(c).isdigit() and int(c) < len(h["opts"]) else str(c)
        dong.append("- %s → %s%s" % (h["q"], o, " (giữ như đang làm)" if str(c) == "0" else ""))
    return fill(read_prompt("tra-loi.txt"), {"thu_muc_bai": job.get("thu_muc_bai") or "", "tra_loi": "\n".join(dong)}) + nhac_so_kho()


def build_prompt_sua(job, text, slides, anh, resumed):
    data = {
        "kenh": job["kenh"],
        "yeu_cau": text.strip(),
        "slides": ", ".join("slide %s" % s for s in slides) if slides else "(fen không chọn, tự xác định)",
        "anh_list": "\n".join("- " + a for a in anh) if anh else "- (không có)",
        "thu_muc_bai": job.get("thu_muc_bai") or "(chưa biết, tìm theo tên bài)",
        "ten_bai": ten_hien(job)[0],
        "brief": job.get("brief", "").strip(),
    }
    if job.get("dung_bang") == "canva":     # bài dựng bằng Canva: sửa trên thiết kế Canva, xuất lại slide
        data.update(canva_bien(job))
        return fill(read_prompt("sua-canva.txt"), data) + nhac_so_kho()
    data["theme_ps"] = theme_ps_bien(job)       # bài dựng theo theme Photoshop: dựng lại cũng phải --theme
    tpl = read_prompt("sua-bai.txt" if resumed else "sua-bai-moi.txt")
    return fill(tpl, data) + nhac_so_kho()


# ---------------------------------------------------------------- doc log Claude
TOOL_VI = {
    "Read": "Đọc", "Write": "Ghi", "Edit": "Sửa", "MultiEdit": "Sửa", "NotebookEdit": "Sửa",
    "Glob": "Tìm file", "Grep": "Tìm trong file", "WebSearch": "Tìm trên mạng",
    "WebFetch": "Mở trang", "Skill": "Dùng skill", "ToolSearch": "Nạp công cụ",
}


def short(s, n=110):
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    return s if len(s) <= n else s[: n - 1] + "…"


def base(p):
    return os.path.basename(str(p).replace("\\", "/").rstrip("/")) or str(p)


def humanize(name, inp):
    inp = inp or {}
    if name in ("Agent", "Task"):
        d = inp.get("description") or inp.get("subagent_type") or "agent"
        t = inp.get("subagent_type")
        return "agent", "Giao việc: %s" % (inp.get("description") or (t or "agent").split(":")[-1])
    if name == "Bash" or name.endswith("device_bash") or name == "PowerShell":
        return "tool", "Chạy lệnh: " + short(inp.get("description") or inp.get("command"), 90)
    if name in ("Read", "Write", "Edit", "MultiEdit", "NotebookEdit"):
        return "tool", "%s %s" % (TOOL_VI[name], base(inp.get("file_path") or inp.get("notebook_path") or ""))
    if name in ("Glob", "Grep"):
        return "tool", "%s: %s" % (TOOL_VI[name], short(inp.get("pattern"), 60))
    if name == "WebSearch":
        return "tool", "Tìm trên mạng: " + short(inp.get("query"), 80)
    if name == "WebFetch":
        u = urlparse(str(inp.get("url", "")))
        return "tool", "Mở trang: " + (u.netloc or short(inp.get("url"), 60))
    if name == "Skill":
        return "tool", "Dùng skill " + str(inp.get("skill") or inp.get("command") or "")
    if "claude-in-chrome" in name or "Claude_Browser" in name:
        act = inp.get("action") or name.split("__")[-1]
        extra = inp.get("url") or inp.get("text") or ""
        return "tool", "Trình duyệt: %s %s" % (act, short(extra, 60))
    if name.startswith("mcp__"):
        return "tool", "Công cụ: " + name.split("__")[-1]
    if name in ("TaskOutput", "TaskGet", "TaskList", "ToolSearch"):
        return None, None
    return "tool", TOOL_VI.get(name, name)


SUB_VI = {
    "error_max_turns": "Claude làm quá nhiều bước nên tự dừng. Bấm Chạy tiếp để làm nốt.",
    "error_during_execution": "Claude gặp lỗi giữa chừng. Bấm Chạy tiếp để làm nốt.",
    "error_max_budget_usd": "Hết hạn mức của lượt này. Bấm Chạy tiếp để làm nốt.",
}

# thư mục bài: E:\Social Claude\<Laptop|iPad>\T<tháng>_<Tên>_<dd-mm> (chấp nhận / hoặc \, có/không dấu cách quanh)
PATH_RE = re.compile(r"(?:[A-Za-z]:|/[A-Za-z])[\\/]+Social Claude[\\/]+(?:Laptop|iPad)[\\/]+T\d{1,2}_[^\\/\"'`\s<>|*?]+", re.I)
MARK_RE = re.compile(r"THU_MUC_BAI[*_`\s]*=[*_`'\"\s]*([^\r\n]+)")


def new_state():
    return {
        "events": [], "tasks": {}, "task_order": [], "pending_tasks": {},
        "session_id": None, "results": [], "folder": None, "offsets": {},
        "agents": {}, "model": None, "last_new": now(), "gen": "%x" % int(time.time() * 1000),
    }


def add_event(st, kind, text, run, sub=False, t=None):
    st["events"].append({"i": len(st["events"]), "k": kind, "x": text, "r": run, "s": bool(sub), "t": t or now()})
    st["last_new"] = now()


def note_folder(st, s):
    """Dòng THU_MUC_BAI=<đường dẫn> (Claude in ra khi tạo thư mục và ở câu cuối) là chắc nhất: có rồi thì giữ."""
    if not s:
        return
    if IS_MAC:
        return mac_note_folder(st, s)
    if CFG.get("_may_moi"):      # Claude lỡ ghi đường dẫn máy shop (E:/Social Claude/...): đổi sang máy này
        s = mac_doi(s, mac_bang_cfg())
    for m in MARK_RE.finditer(s):
        rest = m.group(1)
        k = PATH_RE.search(rest)  # đường dẫn thư mục bài chuẩn (E:\ hoặc /e/), bỏ chữ đứng sau
        if k:
            p = k.group(0).replace("/", "\\").rstrip(".,;:)\\")
            p = re.sub(r"^\\([A-Za-z])\\", lambda x: x.group(1).upper() + ":\\", p)
        else:  # máy thử (đường dẫn Linux): lấy tới dấu ngoặc / khoảng trắng + chữ
            p = re.split(r"[`*'\"]| \(| [-–] |\. ", rest.strip())[0].strip().rstrip(".,;:)\\/ ")
            if not re.match(r"([A-Za-z]:|/)", p):
                continue
        if p:
            st["folder"], st["folder_chac"] = p, True


def note_folder_tool(st, name, inp):
    """Chưa có THU_MUC_BAI= thì đoán từ lệnh TẠO / GHI vào thư mục bài (mkdir, Write, Edit),
    không lấy từ lệnh đọc (Read, Grep, Glob, ls) vì Claude hay đọc bài cũ làm mẫu."""
    if st.get("folder_chac"):
        return
    if name in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        src = inp.get("file_path") or ""
    elif name in ("Bash", "PowerShell"):
        # chỉ lấy đường dẫn nằm ngay trong lệnh tạo thư mục (cùng lệnh có thể cp từ bài cũ)
        segs = re.findall(r"(?:^|[;&|(]|\s)(?:mkdir|md|New-Item)\s([^;&|\n]*)", inp.get("command") or "", re.I)
        if not segs:
            return
        src = " ".join(segs)
    else:
        return
    if IS_MAC:
        m = mac_bai_re().search(_nfc(mac_doi(src, mac_bang_cfg())))
        if m:
            st["folder"] = m.group(0).rstrip(".,;:)/")
        return
    if CFG.get("_may_moi"):
        src = mac_doi(src, mac_bang_cfg())
    m = PATH_RE.search(src)
    if m:
        p = m.group(0).replace("/", "\\").rstrip(".,;:)\\")
        p = re.sub(r"^\\([A-Za-z])\\", lambda x: x.group(1).upper() + ":\\", p)   # /e/Social Claude -> E:\Social Claude
        st["folder"] = p


def mac_bang_cfg():
    b = mac_bang(CFG.get("thu_muc_lam_viec") or MAC_GOC, CFG.get("tu_chay") or MAC_HANG_CHO)
    return [(w, m.replace("\\", "/")) for w, m in b] if IS_WIN else b    # Windows máy mới: ghi C:/Users/... (dấu /) trong lệnh


def mac_bai_re():
    """Máy Mac: thư mục bài = <thư mục kênh trong config>/T<tháng>_<Tên>_<dd-mm> (đường dẫn POSIX, có dấu cách trong gốc)."""
    goc = sorted({_nfc(v).rstrip("/") for v in (CFG.get("thu_muc_bai") or {}).values() if v}, key=len, reverse=True)
    if not goc:
        return re.compile(r"(?!)")
    return re.compile("(?:%s)/+T\\d{1,2}_[^\\\\/\"'`\\s<>|*?]+" % "|".join(re.escape(x) for x in goc))


def mac_note_folder(st, s):
    """Như note_folder, đường dẫn Mac. Claude lỡ ghi đường dẫn máy shop (E:\\Social Claude\\iPad\\...) thì đổi sang Mac."""
    for m in MARK_RE.finditer(s):
        rest = _nfc(mac_doi(m.group(1), mac_bang_cfg()))
        k = mac_bai_re().search(rest)
        if k:
            p = k.group(0).rstrip(".,;:)/")
        else:   # thư mục ngoài thư mục kênh: lấy tới dấu ngoặc / khoảng trắng + chữ như máy thử
            p = re.split(r"[`*'\"]| \(| [-–] |\. ", rest.strip())[0].strip().rstrip(".,;:)\\/ ")
            if not p.startswith("/"):
                continue
        if p:
            st["folder"], st["folder_chac"] = p, True


def handle_line(st, obj, run):
    typ = obj.get("type")
    sub = bool(obj.get("parent_tool_use_id"))
    if typ in ("assistant", "user") and not sub:
        st.setdefault("sau_kq", {})[run] = True  # còn làm sau result -> result đó chưa phải câu cuối
    if typ == "system":
        if obj.get("subtype") == "init":
            st["session_id"] = obj.get("session_id") or st["session_id"]
            st["model"] = obj.get("model") or st["model"]
            for sv in obj.get("mcp_servers") or []:      # connector Canva của tài khoản Claude (init của agent con có đủ)
                if isinstance(sv, dict) and sv.get("name") == "claude.ai Canva" and sv.get("status") in CANVA_TT_MA:
                    st.setdefault("canva_tt", {})[run] = sv["status"]
            if run not in st.setdefault("init_luot", set()):
                st["init_luot"].add(run)
                add_event(st, "info", "Claude bắt đầu làm", run)
        elif obj.get("subtype") in ("api_retry", "api_error"):
            add_event(st, "warn", "Mạng / API lỗi, Claude thử lại…", run)
        elif obj.get("subtype") == "compact_boundary":
            add_event(st, "info", "Claude gọn lại bộ nhớ hội thoại", run)
        return
    if typ == "assistant":
        msg = obj.get("message") or {}
        for b in msg.get("content") or []:
            bt = b.get("type")
            if bt == "text":
                txt = b.get("text") or ""
                if not sub:
                    note_folder(st, txt)
                show = re.sub(r"^[\s`*]*THU_MUC_BAI\s*=.*$", "", txt, flags=re.M).strip()
                if show and not sub:
                    add_event(st, "text", show, run)
            elif bt == "tool_use":
                name = b.get("name") or ""
                inp = b.get("input") or {}
                try:
                    note_folder_tool(st, name, inp)
                except Exception:
                    pass
                if name in ("TodoWrite", "TaskCreate") and not sub and st.get("task_run") != run:
                    # luot moi tu lap task list -> bo list cua luot truoc
                    st["tasks"], st["task_order"], st["task_run"] = {}, [], run
                if name == "TodoWrite" and not sub:
                    st["tasks"], st["task_order"] = {}, []
                    for i, td in enumerate(inp.get("todos") or []):
                        k = "td%d" % i
                        st["tasks"][k] = {"x": td.get("content") or td.get("activeForm") or "", "st": td.get("status", "pending")}
                        st["task_order"].append(k)
                    continue
                if name == "TaskCreate" and not sub:
                    st["pending_tasks"][b.get("id")] = inp.get("subject") or ""
                    continue
                if name == "TaskUpdate" and not sub:
                    tid = str(inp.get("taskId", ""))
                    t = st["tasks"].get(tid)
                    if t is None:
                        t = st["tasks"][tid] = {"x": inp.get("subject") or ("Việc " + tid), "st": "pending"}
                        if tid not in st["task_order"]:
                            st["task_order"].append(tid)
                    if inp.get("status"):
                        t["st"] = inp["status"]
                    if inp.get("subject"):
                        t["x"] = inp["subject"]
                    continue
                kind, text = humanize(name, inp)
                if kind:
                    if kind == "agent":
                        st["agents"][b.get("id")] = text
                    add_event(st, kind, text, run, sub)
        return
    if typ == "user":
        msg = obj.get("message") or {}
        content = msg.get("content")
        if not isinstance(content, list):
            return
        for b in content:
            if b.get("type") != "tool_result":
                continue
            tuid = b.get("tool_use_id")
            res = b.get("content")
            if isinstance(res, list):
                res = " ".join(x.get("text", "") for x in res if isinstance(x, dict))
            res = str(res or "")
            if tuid in st["pending_tasks"]:
                subj = st["pending_tasks"].pop(tuid)
                m = re.search(r"#(\d+)", res)
                tid = m.group(1) if m else "p%d" % len(st["tasks"])
                st["tasks"][tid] = {"x": subj, "st": "pending"}
                if tid not in st["task_order"]:
                    st["task_order"].append(tid)
            elif tuid in st["agents"] and not sub:
                add_event(st, "agentdone", "Xong: " + st["agents"][tuid].replace("Giao việc: ", ""), run)
            if b.get("is_error") and not sub:
                add_event(st, "info", "Công cụ báo lỗi, Claude tự xử lý: " + short(res, 140), run)
        return
    if typ == "result":
        r = {
            "run": run, "ok": not obj.get("is_error") and obj.get("subtype") == "success",
            "subtype": obj.get("subtype"), "text": obj.get("result") or "",
            "ms": obj.get("duration_ms"), "turns": obj.get("num_turns"),
            "session_id": obj.get("session_id"),
            "cost": _so(obj.get("total_cost_usd")), "cost_m": _dung_model(obj),
        }
        st["session_id"] = obj.get("session_id") or st["session_id"]
        note_folder(st, r["text"])
        den = obj.get("permission_denials") or []
        if den:
            names = []
            for x in den:
                nm = x.get("tool_name") or x.get("name") or "?"
                cmdx = (x.get("tool_input") or {}).get("command")
                names.append(nm + (": " + short(cmdx, 60) if cmdx else ""))
            add_event(st, "info", "Claude bị chặn %d lệnh (thường không ảnh hưởng bài): %s" % (len(den), "; ".join(names[:3])), run)
        st["results"].append(r)
        st.setdefault("sau_kq", {})[run] = False
        # 1 lượt có thể ra nhiều "result" (Claude chờ agent nền rồi chạy tiếp): dòng "Xong lượt này"
        # chỉ thêm khi tiến trình đã kết thúc (parse_job / _danh_dau_xong), không thêm ở đây
        if not r["ok"]:
            add_event(st, "error", SUB_VI.get(r["subtype"]) or ("Claude dừng vì lỗi: " + short(explain_err(r["text"] or r["subtype"] or ""), 200)), run)


# ---------------------------------------------------------------- hạn mức đã dùng (fen 11/11 "xem hạn mức từng bài")
# Claude trả total_cost_usd (quy đổi theo giá API, gói Max không trừ tiền) + modelUsage mỗi lượt: app ghi lại để ước tính
# hạn mức đã dùng từng bài và cả tuần. Chỉ tính việc chạy trong app này (app khác trên máy cùng tài khoản không thấy được).
DUNG_FILE = os.path.join(APP, "han-muc-dung.json")
DUNG_KHOA = threading.Lock()
# 9/11 16h35 tài khoản shop hết hạn mức tuần, báo "resets 6am" -> tuần mới lúc 06:00 10/11 (thứ Ba), mỗi 7 ngày
DUNG_MOC_RESET = 1794265200          # 2026-11-10 06:00 +07
DUNG_MOC_HET = 1794216900            # 2026-11-09 16:35 +07: lần hết hạn mức tuần đầu tiên


def _so(v):
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None


def _dung_model(o):
    m = {}
    for k, v in ((o or {}).get("modelUsage") or {}).items():
        ten = "opus" if "opus" in k else "sonnet" if "sonnet" in k else "haiku" if "haiku" in k else "fable" if "fable" in k else "khac"
        c = _so((v or {}).get("costUSD"))
        if c:
            m[ten] = round(m.get(ten, 0) + c, 4)
    return m


def _dung_tru(tong, tong_m, truoc):
    """Claude cộng dồn chi phí cả phiên khi chạy tiếp phiên cũ (Sửa, Chạy tiếp): lượt này = phần tăng so với lượt trước cùng phiên."""
    if not truoc:
        return round(tong, 4), dict(tong_m or {})
    c0, m0 = truoc
    return round(max(0.0, tong - c0), 4), {k: round(max(0.0, v - (m0 or {}).get(k, 0)), 4) for k, v in (tong_m or {}).items() if v - (m0 or {}).get(k, 0) > 0.0001}


def _dung_doc():
    d = read_json(DUNG_FILE, None)
    if isinstance(d, dict) and isinstance(d.get("ds"), list) and d.get("ban") == 2:
        return d
    if isinstance(d, dict) and d.get("ds"):         # sổ bản đầu (11/11 15h08) tính cộng dồn cả phiên: cất đi, ghi lại từ đầu
        try:
            bo = os.path.join(APP, "_to_delete")
            os.makedirs(bo, exist_ok=True)
            shutil.move(DUNG_FILE, os.path.join(bo, "han-muc-dung-ban1-%d.json" % int(now())))
        except OSError:
            pass
    return {"ban": 2, "ds": [], "muc_tuan": (d or {}).get("muc_tuan") if isinstance(d, dict) and d.get("ban") == 2 else None}


def ghi_dung(khoa, t, cost, cost_m, viec="", jid=None):
    """Ghi 1 lượt vào sổ (bỏ trùng theo khoá), giữ 60 ngày."""
    if cost is None:
        return
    with DUNG_KHOA:
        d = _dung_doc()
        if any(x.get("k") == khoa for x in d["ds"][-400:]):
            return
        d["ban"] = 2
        d["ds"].append({"k": khoa, "t": round(t or now()), "c": round(cost, 4), "m": cost_m or {}, "v": viec, "j": jid})
        d["ds"] = [x for x in d["ds"] if x.get("t", 0) > now() - 60 * 86400]
        write_json(DUNG_FILE, d)


def _dung_dau_tuan(t=None):
    """Mốc đầu tuần hạn mức chứa thời điểm t (tuần mới 06:00 thứ Ba theo lần reset đã biết; có lần hết hạn mức mới thì theo lần đó)."""
    t = t or now()
    moc = (read_json(DUNG_FILE, None) or {}).get("moc_reset") or DUNG_MOC_RESET
    tuan = 7 * 86400
    return moc + math.floor((t - moc) / tuan) * tuan


def dung_tuan():
    """Kiểm máy: tổng tuần này + mức lần hết trước (ước tính, chỉ việc trong app)."""
    d = _dung_doc()
    dau = _dung_dau_tuan()
    ds = [x for x in d["ds"] if x.get("t", 0) >= dau]
    tong, m = 0.0, {}
    for x in ds:
        tong += x.get("c") or 0
        for k, v in (x.get("m") or {}).items():
            m[k] = m.get(k, 0) + v
    muc = d.get("muc_tuan")
    if not muc:                      # chưa học được: tính từ lần hết hạn mức đầu tiên (9/11) nếu sổ có đủ lượt tuần đó
        dau_cu = _dung_dau_tuan(DUNG_MOC_HET)
        cu = [x for x in d["ds"] if dau_cu <= x.get("t", 0) <= DUNG_MOC_HET]
        if len(cu) >= 5:
            muc = round(sum(x.get("c") or 0 for x in cu), 2)
    pt = round(100 * tong / muc) if muc else None
    return {"tong": round(tong, 2), "m": {k: round(v, 2) for k, v in m.items()}, "so_luot": len(ds), "tu": dau,
            "toi": dau + 7 * 86400, "muc": muc, "pt": pt, "canh_bao": bool(pt and pt >= 80)}


def _dung_tuan_gon():
    try:
        x = dung_tuan()
        return {"tong": x["tong"], "muc": x["muc"], "pt": x["pt"]}
    except Exception:
        return None


def dung_hoc_muc():
    """Vừa hết hạn mức tuần: nhớ app đã dùng bao nhiêu trong tuần đó (mức để báo trước lần sau) + mốc reset mới."""
    with DUNG_KHOA:
        d = _dung_doc()
        dau = _dung_dau_tuan()
        tong = sum(x.get("c") or 0 for x in d["ds"] if x.get("t", 0) >= dau)
        if tong > 1:
            d["muc_tuan"] = round(tong, 2)
        if HAN_MUC.get("reset_t") and HAN_MUC.get("chu") == "tuần":
            d["moc_reset"] = HAN_MUC["reset_t"]
        write_json(DUNG_FILE, d)


def dung_bu_cu():
    """Mở app: lượt cũ (trước khi có sổ, 8 ngày gần nhất + tuần hết hạn mức 9/11) chưa ghi chi phí thì đọc đuôi stream để ghi."""
    if not os.path.isdir(JOBS):
        return
    tu = min(now() - 9 * 86400, _dung_dau_tuan(DUNG_MOC_HET))
    d = _dung_doc()
    co = set(x.get("k") for x in d["ds"])
    for jid in sorted(os.listdir(JOBS)):
        j = read_json(os.path.join(JOBS, jid, "job.json"))
        if not j:
            continue
        da_thay = {}
        if not any((r.get("started") or 0) >= tu for r in j.get("runs") or []):
            continue
        for r in j.get("runs") or []:          # đọc cả lượt cũ hơn mốc để trừ đúng phần cộng dồn của phiên
            if not r.get("ended"):
                continue
            duoi = log_luot_duoi(os.path.join(JOBS, jid, "stream-%d.jsonl" % r["n"]))     # bài cũ đã nén: đọc bản .gz
            if duoi is None:
                continue
            best = None
            for line in duoi.splitlines():
                if '"type":"result"' not in line.replace(" ", ""):
                    continue
                try:
                    o = json.loads(line)
                except Exception:
                    continue
                c = _so(o.get("total_cost_usd"))
                if c is not None and (best is None or c > best[0]):
                    best = (c, _dung_model(o), o.get("session_id") or "")
            if best:
                c, m = _dung_tru(best[0], best[1], da_thay.get(best[2]))
                if best[2]:
                    da_thay[best[2]] = (best[0], best[1])
                if "%s:%d" % (jid, r["n"]) not in co and (r.get("started") or 0) >= tu:
                    ghi_dung("%s:%d" % (jid, r["n"]), r.get("ended"), c, m, j.get("loai") or r.get("kind") or "", jid)
    log("han muc dung: da bu so cu")


# ---------------------------------------------------------------- hết hạn mức Claude (fen 10/11)
# 9/11 16h35 tài khoản hết hạn mức tuần: Claude trả "You've hit your weekly limit · resets 6am (Asia/Bangkok)" rồi thoát mã 1,
# app chỉ báo "lỗi" chung. Giờ: nhận ra, ghi lý do rõ + giờ reset, báo Telegram 1 lần, bài dựng / sửa tự chạy lại sau giờ reset.
HAN_MUC = {"het": False, "chu": "", "reset": "", "reset_t": None, "t": 0, "bao": False}
HAN_MUC_RE = re.compile(r"hit your (weekly |daily |5-hour |session )?(usage )?limit|usage limit (has been )?reached|out of (extra )?usage|"
                        r"weekly limit|exceeded your .{0,20}limit", re.I)
HAN_MUC_FILE = os.path.join(APP, "han-muc.json")


def han_muc_text(txt):
    """Chữ Claude trả có phải báo hết hạn mức không. Trả (loại, chữ reset) hoặc None."""
    t = (txt or "").strip()
    if len(t) > 400 or not HAN_MUC_RE.search(t):
        return None
    loai = "tuần" if re.search(r"weekly", t, re.I) else "ngày" if re.search(r"daily", t, re.I) else "5 giờ" if re.search(r"5-hour|session", t, re.I) else ""
    m = re.search(r"resets?\s*(?:at|on|in)?\s*([^\n·(]+)", t, re.I)
    return loai, (m.group(1).strip(" .") if m else "")


def han_muc_reset_t(chu):
    """'6am' / '3:30pm' / 'Nov 12 at 6am' / '12 Nov, 6am' -> mốc giây sắp tới. Không hiểu thì None."""
    m = re.search(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm)", chu, re.I)
    if not m:
        return None
    h, mi = int(m.group(1)) % 12 + (12 if m.group(3).lower() == "pm" else 0), int(m.group(2) or 0)
    lt = time.localtime()
    y, mo, d = lt.tm_year, lt.tm_mon, lt.tm_mday
    md = re.search(r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(\d{1,2})|(\d{1,2})\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)", chu, re.I)
    if md:
        thang = (md.group(1) or md.group(4)).lower()[:3]
        mo = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"].index(thang) + 1
        d = int(md.group(2) or md.group(3))
        if mo < lt.tm_mon:
            y += 1
    t = time.mktime((y, mo, d, h, mi, 0, 0, 0, -1))
    if not md and t <= time.time():
        t += 86400
    return t


def han_muc_ghi(loai, chu, jid=None):
    """Ghi trạng thái hết hạn mức; báo Telegram 1 lần cho mỗi đợt."""
    rt = han_muc_reset_t(chu)
    moi = not HAN_MUC["het"]
    HAN_MUC.update({"het": True, "chu": loai, "reset": chu, "reset_t": rt, "t": now()})
    write_json(HAN_MUC_FILE, HAN_MUC)
    if moi and loai == "tuần":
        try:
            dung_hoc_muc()
        except Exception as e:
            log("dung hoc muc loi: %s" % e)
    if moi and not HAN_MUC.get("bao"):
        HAN_MUC["bao"] = True
        msg = "⛔ Hết hạn mức Claude%s%s. Bài dựng / sửa đang dở sẽ tự chạy lại sau đó." % (
            " (" + loai + ")" if loai else "", (" · reset " + han_muc_gio()) if rt or chu else "")
        if CFG.get("telegram_token") and (CFG.get("tg_lenh_chat") or CFG.get("telegram_chat")):
            threading.Thread(target=_bao_tg, args=(msg,), kwargs={"chats": [c for c in (CFG.get("tg_lenh_chat"), CFG.get("telegram_chat")) if c]}, daemon=True).start()
    log("het han muc Claude (%s) reset %s%s" % (loai or "?", chu or "?", (" bai " + jid) if jid else ""))


# fen 14/11 12h13 "báo Telegram khi mất nối": 13/11 tối app mất nối Canva (chỉ ghi app-log + chip nhỏ, fen không biết).
# Giờ nhắn fen 1 lần mỗi đợt mất nối (Canva / Claude Code trên máy shop) và 1 tin khi nối lại. Nhớ đợt đang mất trong mat-noi.json
# (khởi động lại app không báo lặp). Claude Code kiểm mỗi 20 phút (lệnh auth status, không tốn lượt); Canva biết qua các lượt có dùng Canva.
MAT_NOI_F = os.path.join(APP, "mat-noi.json")
MAT_NOI = {k: v for k, v in (read_json(MAT_NOI_F, None) or {}).items()
           if (k in ("canva", "claude") and isinstance(v, (int, float))) or (k in ("canva_tu", "claude_tu") and isinstance(v, str))}
MAT_NOI_KHOA = threading.Lock()


def _gio_ngan(t):
    lt, hom = time.localtime(t), time.localtime()
    return time.strftime("%H:%M", lt) + ("" if (lt.tm_mday, lt.tm_mon) == (hom.tm_mday, hom.tm_mon) else time.strftime(" %d/%m", lt))


def bao_mat_noi(loai, mat, ly_do="", nguon=""):
    """loai: canva | claude. mat=True: vừa thấy mất nối (báo nếu đợt này chưa báo); False: đang nối được (báo nối lại nếu đã báo mất).
    nguon "auth" (lệnh auth status): mất nối do 1 lượt chạy báo lỗi đăng nhập (nguon "luot") thì auth status báo đã đăng nhập chưa đủ
    tin là nối lại (token hết hạn vẫn hiện loggedIn) — chờ 1 lượt chạy xong mới báo nối lại."""
    with MAT_NOI_KHOA:
        tu = MAT_NOI.get(loai)
        if bool(mat) == bool(tu):
            return False
        if not mat and nguon == "auth" and MAT_NOI.get(loai + "_tu") == "luot":
            return False
        if mat:
            MAT_NOI[loai], MAT_NOI[loai + "_tu"] = now(), nguon or ""
        else:
            MAT_NOI.pop(loai, None)
            MAT_NOI.pop(loai + "_tu", None)
        try:
            write_json(MAT_NOI_F, MAT_NOI)
        except OSError as e:
            log("ghi mat-noi loi: %s" % e)
    if loai == "canva":
        msg = ("⚠️ Canva trên máy shop mất nối%s. Bài làm bằng Canva và kho theme Canva tạm không chạy được. Nối lại: claude.ai "
               "(tài khoản Claude của máy shop) > Customize > Connectors > Canva bấm Connect, xong mở app Poly Dựng Bài kiểm lại Canva."
               % (" (thấy khi: " + ("kiểm Canva" if ly_do == "kiểm" else ly_do) + ")" if ly_do else "")) if mat else \
              "✅ Canva trên máy shop nối lại rồi (mất nối từ %s)." % _gio_ngan(tu)
    elif mat and "thanh toán" in (ly_do or ""):
        msg = ("⚠️ Gói Claude của máy shop đang trễ thanh toán, Claude từ chối chạy: Dựng bài, Viết brief (máy shop lẫn máy dùng chung), "
               "bài hẹn giờ và Remote Telegram tạm dừng. Fen gia hạn ở claude.ai > Settings > Billing (vừa trả thì chờ vài phút); "
               "Claude chạy lại được app sẽ nhắn.")
    else:
        msg = ("⚠️ Claude Code trên máy shop %s. Dựng bài, bài hẹn giờ và Remote Telegram tạm không chạy được. Mở app Poly Dựng Bài "
               "trên máy shop, bấm Đăng nhập." % (ly_do or "không chạy được")) if mat else \
              "✅ Claude Code trên máy shop chạy lại rồi (lỗi từ %s)." % _gio_ngan(tu)
    log("mat noi %s: %s%s" % (loai, "MAT" if mat else "noi lai", (" (" + ly_do + ")") if mat and ly_do else ""))
    chats = [c for c in (CFG.get("tg_lenh_chat"), CFG.get("telegram_chat")) if c]
    if CFG.get("telegram_token") and chats:
        threading.Thread(target=_bao_tg, args=(msg,), kwargs={"chats": list(dict.fromkeys(chats))}, daemon=True).start()
    return True


def _loi_dang_nhap(s):
    low = (s or "").lower()
    return "not logged in" in low or "/login" in low or "invalid api key" in low or "oauth token" in low or "authentication_error" in low


def canh_mat_noi():
    """Kiểm Claude Code trên máy mỗi 20 phút (claude_info tự báo mất / nối lại)."""
    while True:
        time.sleep(1200)
        try:
            claude_info(force=True)
        except Exception:
            log("canh mat noi loi: " + traceback.format_exc())


def han_muc_gio():
    rt = HAN_MUC.get("reset_t")
    if rt:
        lt = time.localtime(rt)
        hom = time.localtime()
        return time.strftime("%H:%M", lt) + ("" if (lt.tm_mday, lt.tm_mon) == (hom.tm_mday, hom.tm_mon) else time.strftime(" %d/%m", lt))
    return HAN_MUC.get("reset") or ""


def han_muc_ly_do():
    return "Hết hạn mức Claude%s%s. Bài tự chạy lại sau giờ đó (hoặc bấm Chạy lại)." % (
        " (" + HAN_MUC["chu"] + ")" if HAN_MUC.get("chu") else "", " · reset " + han_muc_gio() if han_muc_gio() else "")


def han_muc_xoa():
    if HAN_MUC["het"]:
        HAN_MUC.update({"het": False, "bao": False})
        write_json(HAN_MUC_FILE, HAN_MUC)
        log("han muc Claude da reset")


def han_muc_tt():
    """Cho /api/health, /api/jobs: {het, chu, reset, reset_t, gio}."""
    return {"het": HAN_MUC["het"], "chu": HAN_MUC.get("chu"), "reset": HAN_MUC.get("reset"), "reset_t": HAN_MUC.get("reset_t"), "gio": han_muc_gio() if HAN_MUC["het"] else ""}


def _han_muc_chay_lai():
    """Qua giờ reset: chạy lại các bài đã đánh dấu cho_han_muc (dựng / sửa / chạy tiếp), mỗi lúc 1 bài (như hẹn giờ)."""
    if not HAN_MUC["het"]:
        return
    rt = HAN_MUC.get("reset_t")
    if not rt or now() < rt + 90:
        return
    han_muc_xoa()
    for jid in sorted(os.listdir(JOBS)) if os.path.isdir(JOBS) else []:
        j = read_json(os.path.join(JOBS, jid, "job.json"))
        if not j or not j.get("cho_han_muc") or j.get("status") == "dang-chay":
            continue
        with LOCK:
            jj = load_job(jid)
            if not jj or jj.get("status") == "dang-chay":
                continue
            jj.pop("cho_han_muc", None)
            jj.pop("loi_chay", None)
            try:
                chay_lai_job(jj)
                log("het han muc: chay lai bai %s" % jid)
            except Exception as e:
                jj["status"], jj["loi_chay"] = "loi", str(e)
                save_job(jj)
        return      # 1 bài / lượt 15 giây: không dội cả loạt


def chay_lai_job(job, tiep=True):
    """Chạy lại 1 bài (nút Chạy lại / Chạy tiếp, và tự chạy lại sau hết hạn mức): còn phiên thì chạy tiếp, không thì dựng lại."""
    STATE.pop(job["id"], None)
    job.pop("loi_chay", None)
    sid = job.get("session_id")
    if sid and tiep:
        pr = read_prompt("chay-tiep-canva.txt" if job.get("dung_bang") == "canva" else "chay-tiep.txt")
        if job.get("dung_bang") != "canva" and job.get("theme_ps"):      # fen 11/12: lượt trước bị chặn đọc theme -> chỉ chỗ đọc bản chép
            pr += "\n\nTheme Photoshop của bài (đọc lại, đường dẫn mới): " + theme_ps_bien(job)
        start_run(job, pr, "tiep", sid)
    else:
        start_run(job, build_prompt_dung(job), "dung")


def _luot_xong(st, run):
    """Lượt đã kết thúc có tính là XONG không: result cuối ok, sau result đó Claude không làm gì thêm
    (CLI có thể ra result giữa chừng khi chờ agent nền), mã thoát 0 nếu biết, fen không bấm Dừng."""
    n = run["n"]
    res = [r for r in st["results"] if r["run"] == n]
    if not res or not res[-1]["ok"] or st.setdefault("sau_kq", {}).get(n):
        return False
    if run.get("exit") not in (None, 0) or run.get("ket_qua") == "dung":
        return False
    if han_muc_text(res[-1]["text"]):      # "You've hit your weekly limit" ra dạng result success + thoát mã 1
        return False
    return True


def _danh_dau_ket(st, run):
    """Dòng kết lượt (Xong / Fen đã dừng / dừng giữa chừng), mỗi lượt 1 lần, thêm lại được khi đọc lại từ đầu."""
    n = run["n"]
    dm = st.setdefault("ket_luot", set())
    if n in dm:
        return
    kq = run.get("ket_qua") or ("xong" if _luot_xong(st, run) else None)
    if kq == "xong":
        add_event(st, "done", "Xong lượt này", n)
    elif kq == "dung":
        add_event(st, "warn", "Fen đã dừng bài này", n)
    elif kq == "loi" and run.get("ly_do"):
        add_event(st, "error", run["ly_do"], n)
    else:
        return
    dm.add(n)


def _doc_luot(st, p, n):
    """Đọc tiếp phần mới của stream-n.jsonl (chỉ tới dòng hoàn chỉnh cuối). Bài cũ đã nén (stream-n.jsonl.gz): đọc hết 1 lần."""
    if not os.path.exists(p):
        if os.path.exists(p + ".gz") and not st.setdefault("gz", {}).get(str(n)):
            b = log_luot_doc(p)
            if b is not None:
                off = st["offsets"].get(n, 0)
                st["offsets"][n] = len(b)
                st["gz"][str(n)] = 1
                _doc_dong(st, b[off:], n)
        return
    off = st["offsets"].get(n, 0)
    size = os.path.getsize(p)
    if size <= off:
        return
    with open(p, "rb") as f:
        f.seek(off)
        chunk = f.read()
    last_nl = chunk.rfind(b"\n")
    if last_nl < 0:
        return
    body = chunk[: last_nl + 1]
    st["offsets"][n] = off + len(body)
    _doc_dong(st, body, n)


def _doc_dong(st, body, n):
    for line in body.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line.decode("utf-8", "replace"))
        except Exception:
            continue
        try:
            handle_line(st, obj, n)
        except Exception:
            log("parse loi: " + traceback.format_exc())


_BG_CAT = re.compile(r"Background tasks still running ([\d.]+\s*\w+) after the last turn(?: \(([^)]*)\))?")


def _xet_dung_do(jid, job, last, res):
    """fen 1/12 13h14 "chạy xong không xem được": lượt Dựng / Chạy tiếp / Sửa kết thúc "ok" nhưng Claude Code đã cắt agent nền
    (chờ quá giới hạn sau lượt cuối) hoặc Dựng xong mà chưa có slide nào -> không báo Xong: báo dừng giữa chừng (đỏ) và
    tự Chạy tiếp 1 lần (lượt tự chạy tiếp mà lại dừng thì để fen bấm). Gọi trong LOCK (parse_job)."""
    err = read_text(os.path.join(job_dir(jid), "stderr-%d.txt" % last["n"]))[-4000:]
    m = _BG_CAT.search(err)
    txt = (res[-1]["text"] if res else "") or ""
    chua_slide = last.get("kind") in ("dung", "tiep") and not list_slides(job.get("thu_muc_bai")) and "HOI_FEN:" not in txt
    if not m and not chua_slide:
        return
    if m:
        ten = re.search(r'"([^"]+)"', m.group(2) or "")
        ly = "Claude dừng giữa chừng: agent %s chạy quá %s nên bị Claude Code cắt, bài chưa làm xong." % (
            ("\"%s\"" % ten.group(1)) if ten else "nền", m.group(1).replace("m", " phút").replace("s", " giây"))
    else:
        ly = "Claude kết thúc lượt mà chưa dựng được slide nào."
    job["status"] = last["ket_qua"] = "loi"
    last["ly_do"] = job["loi_chay"] = short(ly, 300)
    tu = not last.get("tu_tiep") and bool(job.get("session_id"))
    log("dung do %s luot %d: %s%s" % (jid, last["n"], "agent nen bi cat (%s)" % m.group(0)[:160] if m else "chua co slide",
                                     " -> tu chay tiep" if tu else ""))
    if tu:
        last["tu_tiep_cho"] = True
        threading.Thread(target=_tu_chay_tiep, args=(jid, last["n"]), daemon=True).start()


def _tu_chay_tiep(jid, n):
    """Tự bấm Chạy tiếp 1 lần cho lượt vừa dừng giữa chừng (_xet_dung_do)."""
    time.sleep(3)
    try:
        with LOCK:
            job = load_job(jid)
            run = (job or {}).get("runs", [{}])[-1] if job else {}
            if not job or job.get("status") != "loi" or run.get("n") != n or not run.get("tu_tiep_cho") \
                    or job.get("cho_han_muc") or job.get("stop_req"):
                return
            if not resolve_claude():
                return
            chay_lai_job(job, True)
            job["runs"][-1].update(tu_tiep=True, label="Tự chạy tiếp")
            save_job(job)
        log("tu chay tiep %s sau luot %d" % (jid, n))
    except Exception as e:
        log("tu chay tiep %s loi: %s" % (jid, e))


def parse_job(jid):
    """Doc tiep phan log moi cua moi luot chay, cap nhat cache.
    Doc job.json TRONG LOCK: 2 luong cung luc (trang hoi + Dung) khong ghi de len nhau."""
    with LOCK:
        job = load_job(jid)
        if not job:
            return None, None
        st = STATE.get(jid)
        if st is None:
            st = STATE[jid] = new_state()
        for run in job.get("runs", []):
            n = run["n"]
            _doc_luot(st, os.path.join(job_dir(jid), "stream-%d.jsonl" % n), n)
            if run.get("ended"):
                _danh_dau_ket(st, run)
        da_thay = {}                       # hạn mức đã dùng từng lượt (fen 11/11 "xem hạn mức từng bài")
        for r in job.get("runs", []):
            if r.get("cost_tong") is None and r.get("ended"):
                kq = [x for x in st["results"] if x["run"] == r["n"] and x.get("cost") is not None]
                if kq:
                    best = max(kq, key=lambda x: x["cost"])
                    r["sess"] = best.get("session_id") or ""
                    r["cost_tong"], r["cost_tong_m"] = round(best["cost"], 4), best.get("cost_m") or {}
                    r["cost"], r["cost_m"] = _dung_tru(r["cost_tong"], r["cost_tong_m"], da_thay.get(r["sess"]))
                    ghi_dung("%s:%d" % (jid, r["n"]), r.get("ended") or now(), r["cost"], r["cost_m"],
                             job.get("loai") or r.get("kind") or "", jid)
                    st["_cost_doi"] = True
            if r.get("cost_tong") is not None and r.get("sess"):
                da_thay[r["sess"]] = (r["cost_tong"], r.get("cost_tong_m") or {})
            ct = st.get("canva_tt", {}).get(r["n"])
            if ct and (r.get("started") or 0) > CANVA_TT.get("t", 0):     # lượt mới hơn lần ghi trước mới tính
                canva_ghi_tt(CANVA_TT_MA[ct], "lượt " + short(r.get("label") or r["kind"], 30), t=r.get("started"))
        changed = bool(st.pop("_cost_doi", False))
        if st["folder"] and job.get("thu_muc_bai") != st["folder"]:
            job["thu_muc_bai"] = st["folder"]
            changed = True
        if st["session_id"] and job.get("session_id") != st["session_id"] \
                and (job.get("runs") or [{}])[-1].get("kind") not in ("canva", "caption"):   # lượt phụ không thay phiên dựng bài
            job["session_id"] = st["session_id"]
            changed = True
        # luot chay cuoi da ket thuc?
        runs = job.get("runs", [])
        if runs and job.get("status") == "dang-chay":
            last = runs[-1]
            if not pid_alive(last.get("pid"), last.get("started")):
                # _reap ghi mã thoát ~0,5 giây sau khi tiến trình chết rồi mới gọi parse_job; trang hỏi đúng lúc đó thì
                # chưa có "exit" -> trước đây coi như 0 (10/11: lượt hết hạn mức thành "xong"). Chờ _reap tối đa 5 giây.
                if "exit" not in last:
                    if not st.get("chet_luc"):
                        st["chet_luc"] = now()
                    if now() - st["chet_luc"] < 5:
                        return job, st
                st.pop("chet_luc", None)
                time.sleep(0.2)
                parse_tail(jid, st, job)
                res = [r for r in st["results"] if r["run"] == last["n"]]
                last["ended"] = last.get("ended") or now()
                if job.get("stop_req"):
                    job["status"] = last["ket_qua"] = "dung"
                elif _luot_xong(st, last):
                    job["status"] = last["ket_qua"] = "xong"
                    han_muc_xoa()        # chạy được = hạn mức còn
                    bao_mat_noi("claude", False)
                else:
                    job["status"] = last["ket_qua"] = "loi"
                    hm = han_muc_text(res[-1]["text"]) if res else None
                    chu_loi = (res[-1]["text"] if res else "") + "\n" + read_text(os.path.join(job_dir(jid), "stderr-%d.txt" % last["n"]))[-800:]
                    if _loi_thanh_toan(chu_loi):
                        bao_mat_noi("claude", True, "trễ thanh toán gói Claude", "luot")
                    elif _loi_dang_nhap(chu_loi):
                        bao_mat_noi("claude", True, "bị đăng xuất hoặc hết phiên đăng nhập", "luot")
                    if hm:
                        han_muc_ghi(hm[0], hm[1], jid)
                        last["ly_do"] = job["loi_chay"] = han_muc_ly_do()
                        if last.get("kind") in ("dung", "sua", "tiep") and job.get("loai") not in VIEC_AN:
                            job["cho_han_muc"] = True
                    elif not res or res[-1]["ok"]:
                        err = read_text(os.path.join(job_dir(jid), "stderr-%d.txt" % last["n"]))[-800:]
                        last["ly_do"] = "Claude dừng giữa chừng. " + short(explain_err(err), 300)
                if job["status"] == "xong" and job.get("dung_bang") == "canva" and last.get("kind") in ("dung", "tiep") \
                        and not list_slides(job.get("thu_muc_bai")):     # vd chưa nối Canva: không báo "Xong 0 slide"
                    txt = re.sub(r"^\s*THU_MUC_BAI\s*=.*$", "", (res[-1]["text"] if res else "") or "", flags=re.M).strip()
                    job["status"] = last["ket_qua"] = "loi"
                    last["ly_do"] = job["loi_chay"] = short(txt or "Dựng trên Canva chưa ra slide nào", 300)
                    if "Chưa nối được Canva" in txt:
                        canva_ghi_tt("chua", "Dựng bằng Canva", txt)
                if job["status"] == "xong" and job.get("dung_bang") != "canva" and last.get("kind") in ("dung", "tiep", "sua") \
                        and job.get("loai") not in VIEC_AN:
                    _xet_dung_do(jid, job, last, res)
                if last.get("kind") == "canva":
                    canva_chot(jid, job, last, res)
                _danh_dau_ket(st, last)
                job.pop("stop_req", None)
                changed = True
        if changed:
            save_job(job)
        return job, st


def parse_tail(jid, st, job):
    # doc not phan con lai (dong cuoi khong co \n)
    for run in job.get("runs", []):
        n = run["n"]
        p = os.path.join(job_dir(jid), "stream-%d.jsonl" % n)
        if not os.path.exists(p):
            continue
        off = st["offsets"].get(n, 0)
        with open(p, "rb") as f:
            f.seek(off)
            rest = f.read()
        st["offsets"][n] = off + len(rest)
        for line in rest.splitlines():
            try:
                handle_line(st, json.loads(line.decode("utf-8", "replace")), n)
            except Exception:
                pass


def read_text(p):
    try:
        with open(p, "rb") as f:
            return f.read().decode("utf-8", "replace")
    except Exception:
        return ""


# fen 14/11 12h13 "nén log bài cũ" (chọn "Bỏ bản gốc, giữ bản nén"): log Claude từng lượt (stream-N.jsonl, 13–22MB/bài) của bài đã
# xong / lỗi / dừng quá 7 ngày nén thành stream-N.jsonl.gz (~1/10). Bản gốc chỉ bỏ khi bản nén giải ra khớp từng byte.
# Mọi chỗ đọc log (trang bài, sổ hạn mức) đọc được cả 2 dạng. Chạy nền 10 phút sau khi mở app, rồi mỗi ngày 1 lần.
NEN_LOG_NGAY = 7
NEN_LOG = {"t": 0, "dang": False, "kq": None}
_LOG_TEN = re.compile(r"stream-\d+\.jsonl")


def log_luot_doc(p):
    """Nội dung log 1 lượt (bytes): file thường, không có thì bản nén p + ".gz"; không có cả 2 thì None."""
    try:
        with open(p, "rb") as f:
            return f.read()
    except OSError:
        pass
    try:
        with gzip.open(p + ".gz", "rb") as f:
            return f.read()
    except (OSError, EOFError):
        return None


def log_luot_duoi(p, n=400000):
    """n byte cuối của log 1 lượt (chữ), file thường hay bản nén đều được; không có thì None."""
    try:
        with open(p, "rb") as fh:
            fh.seek(0, 2)
            fh.seek(max(0, fh.tell() - n))
            return fh.read().decode("utf-8", "replace")
    except OSError:
        pass
    b = log_luot_doc(p)
    return None if b is None else b[-n:].decode("utf-8", "replace")


def _nen_1(f):
    """Nén 1 file log: ghi .gz.tam, giải ra so sha256 với bản gốc, khớp mới thay. Trả (cỡ trước, cỡ sau) hoặc None (file đang đổi)."""
    import hashlib
    s0 = os.stat(f)
    tam = f + ".gz.tam"
    h1, h2 = hashlib.sha256(), hashlib.sha256()
    try:
        with open(f, "rb") as src, gzip.open(tam, "wb", compresslevel=6) as dst:
            for k in iter(lambda: src.read(1 << 20), b""):
                h1.update(k)
                dst.write(k)
        with gzip.open(tam, "rb") as g:
            for k in iter(lambda: g.read(1 << 20), b""):
                h2.update(k)
        if h1.digest() != h2.digest():
            raise OSError("bản nén giải ra không khớp")
        with LOCK:            # trang bài đọc log trong LOCK: không ai đọc giữa lúc đổi file
            s1 = os.stat(f)
            if (s1.st_size, s1.st_mtime_ns) != (s0.st_size, s0.st_mtime_ns):
                return None
            os.replace(tam, f + ".gz")
            os.utime(f + ".gz", ns=(s0.st_atime_ns, s0.st_mtime_ns))
            os.remove(f)
        return s0.st_size, os.path.getsize(f + ".gz")
    finally:
        if os.path.exists(tam):
            os.remove(tam)        # file tạm của chính hàm này (nén dở / không khớp)


def nen_log_cu(ngay=NEN_LOG_NGAY):
    """Nén log các bài đã kết thúc (xong / lỗi / dừng, mọi lượt đã xong) mà lượt cuối xong quá `ngay` ngày."""
    kq = {"bai": 0, "file": 0, "truoc": 0, "sau": 0, "loi": 0}
    if not os.path.isdir(JOBS):
        return kq
    moc = now() - ngay * 86400
    for jid in sorted(os.listdir(JOBS)):
        d = os.path.join(JOBS, jid)
        if not re.fullmatch(r"[0-9a-zA-Z_-]{6,64}", jid) or not os.path.isdir(d):
            continue
        j = read_json(os.path.join(d, "job.json"))
        runs = (j or {}).get("runs") if isinstance(j, dict) else None
        if not runs or j.get("status") not in ("xong", "loi", "dung") or any(not r.get("ended") for r in runs) \
                or max(r.get("ended") or 0 for r in runs) > moc:
            continue
        co = False
        for fn in sorted(os.listdir(d)):
            if not _LOG_TEN.fullmatch(fn):
                continue
            try:
                r = _nen_1(os.path.join(d, fn))
            except Exception as e:
                kq["loi"] += 1
                log("nen log loi %s/%s: %s" % (jid, fn, e))
                continue
            if r:
                co = True
                kq["file"] += 1
                kq["truoc"] += r[0]
                kq["sau"] += r[1]
        kq["bai"] += co
    if kq["file"] or kq["loi"]:
        log("nen log: %d bai, %d file, %.1fMB -> %.1fMB%s" % (kq["bai"], kq["file"], kq["truoc"] / 1e6, kq["sau"] / 1e6,
                                                           ", %d loi" % kq["loi"] if kq["loi"] else ""))
    return kq


def nen_log_chay(ngay=NEN_LOG_NGAY):
    with LOCK:
        if NEN_LOG["dang"]:
            return False
        NEN_LOG["dang"] = True
    try:
        NEN_LOG["kq"] = nen_log_cu(ngay)
    except Exception:
        log("nen log loi: " + traceback.format_exc())
    finally:
        NEN_LOG.update(dang=False, t=now())
    return True


def nen_log_lich():
    time.sleep(600)               # mở app xong 10 phút mới nén (khỏi tranh đĩa lúc đang mở)
    while True:
        nen_log_chay()
        time.sleep(86400)


# fen 8/12 "máy con chưa viết bài dc": 5–7/12 gói Claude máy shop trễ thanh toán, Claude trả "Claude Code can't use your Claude
# subscription, usually because a payment is past due … or use an Anthropic API key instead" (403 oauth_org_not_allowed); app đọc
# chữ "API key" thành "chưa đăng nhập", không nhắn Telegram -> máy con tưởng phải đăng nhập lại.
LOI_THANH_TOAN = ("Gói Claude của máy shop đang trễ thanh toán nên Claude không chạy (không phải chưa đăng nhập). Fen gia hạn ở "
                  "claude.ai > Settings > Billing (vừa trả thì chờ vài phút), xong bấm chạy lại.")


def _loi_thanh_toan(s):
    low = (s or "").lower().replace("’", "'")
    return ("payment is past due" in low or "can't use your claude subscription" in low or "oauth_org_not_allowed" in low
            or "claude.ai/settings/billing" in low)


def explain_err(err):
    e = err or ""
    low = e.lower()
    if _loi_thanh_toan(e):
        return LOI_THANH_TOAN
    if "not logged in" in low or "/login" in low or "api key" in low or "authenticat" in low or "401" in low:
        return "Claude Code trên máy chưa đăng nhập. Bấm Đăng nhập, chọn tài khoản Claude của fen 1 lần là xong."
    if "rate limit" in low or "usage limit" in low or "limit reached" in low:
        return "Hết hạn mức Claude tạm thời (gói Pro / Max tính theo 5 giờ và theo tuần), chờ tới giờ reset rồi bấm Chạy lại."
    if "not found" in low and "command" in low:
        return "Không tìm thấy lệnh plugin poly-carousel. Kiểm tra plugin đã cài: claude plugin list."
    return e.strip() or "Không có thông báo lỗi."


# ---------------------------------------------------------------- san sang
def plugin_dir():
    d = CFG.get("plugin_dir") or ""
    return d if d and os.path.isfile(os.path.join(d, ".claude-plugin", "plugin.json")) else ""


# ---------------------------------------------------------------- Photoshop: app tự kiểm + tự mở (fen 24/11 chọn "Giữ POLYTool, app tự lo")
# Từ 19/11 hàng chờ Photoshop máy shop do POLYTool canh (dang-chay.txt "… polytool pid N", không có dòng ps=): app tự hỏi Windows
# Photoshop có đang chạy không để ô Kiểm máy báo đúng; Photoshop tắt mà có bài dựng bằng Photoshop (bắt đầu dựng / có .jsx chờ) thì
# app tự mở Photoshop (thu nhỏ). Máy thử: POLY_PS_GIA = file giả "Photoshop đang chạy", POLY_PS_EXE = chương trình giả mở Photoshop.
PS_TT = {"luc": 0, "chay": None, "mo_luc": 0, "mo_loi": "", "exe": "", "len_luc": 0}
PS_LOCK = threading.Lock()
PS_GIA = os.environ.get("POLY_PS_GIA") or ""
PS_CHO = int(os.environ.get("POLY_PS_CHO") or 240)       # giây chờ Photoshop lên sau khi mở
PS_LAI = int(os.environ.get("POLY_PS_LAI") or 180)       # không mở lại trong chừng này giây


def ps_dang_chay(moi=False):
    """Photoshop.exe có đang chạy không (Windows: tasklist, nhớ 15 giây). None = không hỏi được (Mac / lỗi)."""
    if not moi and time.time() - PS_TT["luc"] < 15:
        return PS_TT["chay"]
    chay = None
    if PS_GIA:
        chay = os.path.exists(PS_GIA)
    elif IS_WIN:
        try:
            r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq Photoshop.exe", "/NH", "/FO", "CSV"], capture_output=True,
                               timeout=20, creationflags=CREATE_NO_WINDOW)
            if r.returncode == 0:
                chay = b'"photoshop.exe"' in r.stdout.lower()
        except Exception as e:
            log("photoshop: khong hoi duoc tasklist: %s" % e)
    PS_TT.update(luc=time.time(), chay=chay)
    return chay


def ps_tim_exe():
    """Đường dẫn Photoshop.exe: config ps_exe, rồi App Paths của Windows, rồi bản mới nhất trong Program Files\\Adobe (như poly-tu-chay.vbs)."""
    for x in (CFG.get("ps_exe"), os.environ.get("POLY_PS_EXE")):
        if x and os.path.isfile(x):
            return x
    if not IS_WIN:
        return ""
    try:
        import winreg
        for goc in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
            try:
                with winreg.OpenKey(goc, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\Photoshop.exe") as k:
                    x = str(winreg.QueryValueEx(k, "")[0] or "").strip().strip('"')
                if x and os.path.isfile(x):
                    return x
            except OSError:
                pass
    except Exception:
        pass
    ds = []
    for pf in {os.environ.get("ProgramFiles") or r"C:\Program Files", os.environ.get("ProgramW6432") or r"C:\Program Files"}:
        g = os.path.join(pf, "Adobe")
        try:
            ds += [os.path.join(g, x, "Photoshop.exe") for x in os.listdir(g) if x.lower().startswith("adobe photoshop ")]
        except OSError:
            pass
    ds = [x for x in ds if os.path.isfile(x)]
    return max(ds, key=lambda x: os.path.basename(os.path.dirname(x)).lower()) if ds else ""


def ps_can_mo(ly):
    """Có bài cần Photoshop: Photoshop đang tắt thì mở (mỗi PS_LAI giây tối đa 1 lần). Trả True khi vừa mở."""
    if not (PS_GIA or IS_WIN) or CFG.get("ps_tu_mo") is False:
        return False
    with PS_LOCK:
        c = ps_dang_chay(moi=True)
        if c is None:
            return False
        if c:
            PS_TT["mo_loi"] = ""
            return False
        if time.time() - PS_TT["mo_luc"] < PS_LAI:
            return False
        PS_TT.update(mo_luc=time.time(), mo_loi="", len_luc=0)
        exe = ps_tim_exe()
        if not exe:
            PS_TT["mo_loi"] = "không thấy Photoshop.exe trên máy"
            log("photoshop: dang tat (%s) nhung khong thay Photoshop.exe" % ly)
            return False
        PS_TT["exe"] = exe
        try:
            kw = {"cwd": os.path.dirname(exe) or None, "stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
            if IS_WIN:
                si = subprocess.STARTUPINFO()
                si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                si.wShowWindow = 7              # thu nhỏ, không chiếm màn hình fen đang làm
                kw.update(startupinfo=si, creationflags=0x00000008 | CREATE_NEW_PROCESS_GROUP, close_fds=True)
            else:
                kw["start_new_session"] = True
            subprocess.Popen([exe], **kw)
        except Exception as e:
            PS_TT["mo_loi"] = short("không mở được Photoshop: %s" % e, 160)
            log("photoshop: mo loi: %s" % e)
            return False
        log("photoshop: dang tat ma co bai (%s) -> app tu mo %s" % (ly, exe))
    threading.Thread(target=_ps_cho_len, args=(time.time(),), daemon=True).start()
    return True


def _ps_cho_len(t0):
    while time.time() - t0 < PS_CHO:
        time.sleep(3)
        if ps_dang_chay(moi=True):
            PS_TT.update(len_luc=time.time(), mo_loi="")
            log("photoshop: da len sau %d giay" % (time.time() - t0))
            return
    PS_TT["mo_loi"] = "đã mở Photoshop nhưng %d phút chưa thấy lên (hộp đăng nhập / cập nhật Adobe?)" % max(1, PS_CHO // 60)
    log("photoshop: mo roi ma %d giay chua thay len" % PS_CHO)


def ps_canh_hang():
    """Vòng lịch 15 giây: có file .jsx chờ trong hàng chờ mà Photoshop tắt thì mở."""
    q = CFG.get("tu_chay") or ""
    try:
        co = q and any(f.lower().endswith(".jsx") for f in os.listdir(q))
    except OSError:
        return
    if co:
        ps_can_mo("co file .jsx cho trong hang cho")


def san_sang():
    """Kiểm máy có đủ đồ để tài khoản Claude nào đăng nhập cũng dựng được bài (hiện ở ô Kiểm máy)."""
    ds = []
    pd = plugin_dir()
    pj = read_json(os.path.join(pd, ".claude-plugin", "plugin.json"), {}) if pd else {}
    ds.append({"ma": "plugin", "ten": "Plugin dựng bài poly-carousel", "ok": bool(pd), "can": True,
               "ghi": ("bản %s" % pj.get("version")) if pd and pj.get("version") else ("" if pd else "không thấy " + (CFG.get("plugin_dir") or "(chưa đặt)"))})
    lc = os.path.isfile(os.path.join(PROMPTS, "luat-chung.md"))
    ds.append({"ma": "luat", "ten": "Luật chung của shop", "ok": lc, "can": False, "ghi": "" if lc else "thiếu prompts\\luat-chung.md"})
    qt = list(CFG.get("quy_tac") or [])
    thieu = [os.path.basename(x) for x in qt if not os.path.isfile(x)]
    ds.append({"ma": "quytac", "ten": "File quy tắc, cách làm", "ok": not thieu, "can": False,
               "ghi": ("đủ %d file" % len(qt)) if not thieu else "thiếu " + ", ".join(thieu)})
    ch, hs = tim_chrome(), CFG.get("chrome_profile") or ""
    ten_hs = next((x["ten"] + (" · " + x["email"] if x["email"] else "") for x in chrome_ho_so() if x["dir"] == hs), hs)
    ds.append({"ma": "chrome", "ten": "Chrome đăng TikTok", "ok": bool(ch), "can": False,
               "ghi": ("hồ sơ " + ten_hs if hs else "hồ sơ Chrome mở gần nhất") if ch else "không thấy Chrome, bấm Đăng TikTok bên dưới để chọn"})
    hb = os.path.join(CFG.get("tu_chay") or "", "dang-chay.txt")
    try:
        tuoi = now() - os.path.getmtime(hb)
    except OSError:
        tuoi = None
    # fen 17/11 "fix lại kết nối photoshop": bộ tự chạy máy shop ghi thêm dòng ps=1 / ps=0 (Photoshop tắt, có bài tự mở) /
    # ps=loi (tự mở không được). Bộ canh Mac / máy mới không ghi dòng này: báo như cũ.
    try:
        with open(hb, encoding="utf-8", errors="replace") as fh:
            nd = fh.read(300)
    except OSError:
        nd = ""
    m = re.search(r"^ps=(\w+)", nd, re.M)
    pst = m.group(1) if m else ""
    song = tuoi is not None and tuoi < 90
    # 24/11: POLYTool canh hàng chờ (không ghi ps=): app tự hỏi Windows Photoshop có chạy không
    pt = " (POLYTool)" if "polytool" in nd.lower() else ""
    if song and not pst:
        c = ps_dang_chay()
        if c is not None:
            pst = "1" if c else "0"
            if not c and PS_TT["mo_loi"] and time.time() - PS_TT["mo_luc"] < 900:
                pst = "loi"
    ghi = ("đang bật" + pt) if song else "chưa mở Photoshop (mở lên là tự bật, bài chờ được)"
    if song and pst == "1" and pt:
        ghi = "đang bật%s · Photoshop đang mở" % pt
    elif song and pst == "0":
        ghi = "đang bật%s · Photoshop đang tắt, có bài là tự mở lên" % pt
    elif song and pst == "loi":
        ml = PS_TT["mo_loi"] if pt and PS_TT["mo_loi"] else ""
        ghi = "Photoshop đang tắt, tự mở không được%s: fen mở Photoshop giúp" % (" (" + ml + ")" if ml else "")
    it = {"ma": "ps", "ten": "Photoshop tự chạy", "ok": song and pst != "loi", "can": False, "ghi": ghi}
    if pt:        # để soát máy: app tự mở Photoshop bằng file nào
        if time.time() - PS_TT.get("exe_luc", 0) > 600:
            PS_TT.update(exe=PS_TT["exe"] or ps_tim_exe(), exe_luc=time.time())
        it["exe"] = PS_TT["exe"]
    ds.append(it)
    if IS_MAC:
        mac_san_sang(ds, tuoi)
    return ds


def doi_tai_khoan():
    """Mở cửa sổ đăng xuất tài khoản Claude cũ rồi đăng nhập tài khoản khác (fen tự chọn trong trình duyệt)."""
    with LOCK:   # cả việc ẩn (Viết brief) và Viết caption: đăng xuất giữa chừng là lượt đó hỏng
        for jid in (os.listdir(JOBS) if os.path.isdir(JOBS) else []):
            if (read_json(os.path.join(JOBS, jid, "job.json")) or {}).get("status") == "dang-chay":
                raise ValueError("Đang có bài chạy (dựng, viết brief hay caption), chờ xong rồi đổi tài khoản.")
    cmd = resolve_claude()
    if not cmd:
        raise ValueError("Không tìm thấy Claude Code")
    if IS_MAC:   # cửa sổ Terminal thay cửa sổ đen
        mac_mo_terminal("doi-tai-khoan", ['echo "Đăng xuất tài khoản Claude cũ..."', mac_lenh(cmd + ["auth", "logout"]), "echo",
                                          'echo "Đăng nhập tài khoản mới: trình duyệt tự mở, chọn tài khoản Claude cần dùng."',
                                          mac_lenh(cmd + ["auth", "login"]), "echo", 'echo "Xong. Đóng cửa sổ này, quay lại app Poly Dựng Bài."',
                                          'read -n 1 -s -r -p "Bấm phím bất kỳ để đóng..."'])
        _CLAUDE["t"] = 0
        return {"ok": True}
    c = cmd[-1] if len(cmd) > 1 and cmd[0].lower().endswith("cmd.exe") else None
    lenh = ('call "%s"' % c) if c else " ".join('"%s"' % x for x in cmd)
    bat = os.path.join(APP, "doi-tai-khoan.bat")
    with open(bat, "w", encoding="utf-8", newline="") as f:     # tự ghi \r\n, không để Windows đổi thành \r\r\n
        f.write("@echo off\r\nchcp 65001 >nul\r\n"
                "echo Dang xuat tai khoan Claude cu...\r\n%s auth logout\r\n"
                "echo.\r\necho Dang nhap tai khoan moi: trinh duyet tu mo, chon tai khoan Claude can dung.\r\n%s auth login\r\n"
                "echo.\r\necho Xong. Dong cua so nay, quay lai app Poly Dung Bai.\r\npause\r\n" % (lenh, lenh))
    if IS_WIN:
        comspec = os.environ.get("COMSPEC", "cmd.exe")
        subprocess.Popen([comspec, "/c", "start", "Doi tai khoan Claude", comspec, "/c", bat], creationflags=CREATE_NO_WINDOW)
    _CLAUDE["t"] = 0
    return {"ok": True}


# ---------------------------------------------------------------- chay Claude
# fen 13/11 15h14 "chỉ có máy admin mới có quyền thay đổi" (quy tắc): bài / brief máy dùng chung yêu cầu thì Claude không ghi luật
KHACH_KHONG_LUAT = ("\n\nLƯU Ý QUYỀN: lượt này do 1 máy dùng chung (không phải máy shop của fen) yêu cầu. Chỉ làm / sửa đúng bài này. "
                    "KHÔNG ghi, KHÔNG sửa file luật / quy tắc (POLY-quy-tac-lam-content.md, SO-DO-LUAT.md, sổ dựng, plugin dựng bài, "
                    "lệnh mẫu của app, luat-chung.md) kể cả khi lệnh trên bảo ghi luật rút ra; mục \"Chung\" chỉ áp cho bài này. "
                    "Chỉ máy shop (admin) mới đổi quy tắc.")


def start_run(job, prompt, kind, resume=None, label=None, model=None, them_dir=None):
    cmd = resolve_claude()
    if not cmd:
        raise RuntimeError("Không tìm thấy Claude Code trên máy.")
    n = len(job.get("runs", [])) + 1
    d = job_dir(job["id"])
    if AGENT_OPUS in prompt:      # agent duyệt + thiết kế: theo lựa chọn của bài, không có thì theo Kiểm máy > Model
        md = job.get("model_duyet")
        prompt = prompt.replace(AGENT_OPUS, cau_model_duyet(md if md in MODEL_VIEC["model_duyet"][1] and md is not None
                                                            else model_cho(job, "model_duyet_canva" if job.get("dung_bang") == "canva" else "model_duyet")))
    if doi_goc():   # lệnh mẫu ghi đường dẫn máy shop (E:/Social Claude/...): đổi sang thư mục máy này (Mac / máy mới)
        prompt = mac_doi(prompt, mac_bang_cfg())
    if job.get("khach") and kind not in ("quy-tac", "hoi", "goi-y") and not chung_full((job.get("khach") or {}).get("id")):
        prompt += KHACH_KHONG_LUAT
    with open(os.path.join(d, "prompt-%d.txt" % n), "w", encoding="utf-8") as f:
        f.write(prompt)
    args = cmd + ["-p", "--output-format", "stream-json", "--verbose"]
    mode = CFG.get("che_do_quyen") or ""
    if mode:
        args += ["--permission-mode", mode]
    if model is None:
        if kind == "caption":
            model = model_cho(job, "model_caption")
        elif kind == "brief":
            model = job.get("model") if job.get("model") is not None else model_viec("model_brief")
            if job.get("khach") and not job.get("model") and model in ("", "opus"):
                model = KHACH_MODEL
        elif kind == "quy-tac":
            model = model_viec("model_quytac")
        elif kind in ("sua", "tiep"):      # fen 10/11 15h24: model chọn cho lần dựng không lan sang Sửa / Chạy tiếp
            model = job.get("model_sua") if job.get("model_sua") in MODEL_VIEC["model_sua"][1] and job.get("model_sua") else model_cho(job, "model_sua")
        else:
            model = job.get("model") or model_cho(job, "model_dung_canva" if job.get("dung_bang") == "canva" else "model_dung")
    if model not in MODEL_OK:
        model = ""
    if model:
        args += ["--model", model]
    if kind == "hoi":       # 💬 Hỏi app: chỉ đọc (hướng dẫn app), không sửa / chạy lệnh / Canva / kho, không nạp bộ dựng bài
        args += ["--allowedTools", "Read", "Glob", "Grep", "--disallowedTools"] + HOI_CAM
    elif kind == "goi-y":   # 💡 Gợi ý từ kho: chỉ 2 công cụ đọc kho POLY + đọc file, không sửa / chạy lệnh / Canva / ảnh máy
        args += ["--allowedTools", "Read", "Glob", "Grep", POLY_DOC[0], POLY_DOC[1], "--disallowedTools"] + [x for x in HOI_CAM if x != "mcp__claude_ai_POLY"] + [POLY_DOC[2]]
    else:
        them = list(CFG.get("cho_phep_them") or [])
        if "mcp__claude_ai_Canva" not in them:   # config.json fen tự ghi cho_phep_them riêng: vẫn cho công cụ Canva
            them.append("mcp__claude_ai_Canva")
        them += [t for t in POLY_DOC if t not in them]     # kho Polysto: chỉ 2 công cụ đọc
        args += ["--allowedTools"] + them
    if resume:
        args += ["--resume", resume]
    pd = plugin_dir() if kind not in ("hoi", "goi-y") else ""
    if pd:
        args += ["--plugin-dir", pd]          # chung tên plugin đã cài thì bản này thay (cùng thư mục nguồn)
    lc = os.path.join(PROMPTS, "luat-chung.md")
    if os.path.isfile(lc) and kind not in ("hoi", "goi-y"):
        if IS_MAC:   # bản cho Mac: đường dẫn Mac + bảng đổi đường dẫn, lệnh macOS (ghi kèm lượt chạy)
            lc = mac_luat_chung(lc, os.path.join(d, "luat-chung-%d.md" % n))
        elif CFG.get("_may_moi"):
            lc = win_luat_chung(lc, os.path.join(d, "luat-chung-%d.md" % n))
        args += ["--append-system-prompt-file", lc]
    # --add-dir nhan nhieu thu muc sau 1 co; de cuoi cung (brief di qua stdin nen khong bi nuot)
    dirs = [x for x in (CFG.get("them_thu_muc") or []) + list(them_dir or []) if os.path.isdir(x)] + [d]
    args += ["--add-dir"] + dirs
    cwd = CFG.get("thu_muc_lam_viec")
    if not cwd or not os.path.isdir(cwd):
        cwd = APP
    out = open(os.path.join(d, "stream-%d.jsonl" % n), "ab")
    err = open(os.path.join(d, "stderr-%d.txt" % n), "ab")
    env = env_claude()
    env["POLY_APP"] = "1"
    # chay ngam (-p) Claude Code tat cong cu danh sach viec; bat lai de app hien tien do tung buoc
    env["CLAUDE_CODE_ENABLE_TODO_TOOLS"] = "1"
    # trước nằm trong E:\Social Claude\.claude\settings.json (cần tin thư mục); app tự đặt để tài khoản / user nào cũng như nhau
    env.setdefault("PYTHONUTF8", "1")
    env.setdefault("CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS", "8")
    # fen 1/12 13h14 "chạy xong không xem được": chạy ngầm (-p) Claude Code chỉ chờ agent nền 10 phút sau lượt cuối rồi cắt
    # (agent tải ảnh chạy lâu -> bài dừng ở bước chờ ảnh, chưa có slide). Cho chờ tới 40 phút (config "cho_agent_nen_phut").
    env.setdefault("CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS", str(int(float(CFG.get("cho_agent_nen_phut") or 40) * 60000)))
    if IS_MAC:
        mac_env(env)
    kw = {}
    if IS_WIN:
        kw["creationflags"] = CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP
    else:
        kw["start_new_session"] = True
    # prompt đã ghi ra prompt-N.txt: mở file đó làm stdin (không ghi vào pipe lúc đang giữ LOCK,
    # claude.exe chậm đọc thì app cũng không đứng)
    pin = open(os.path.join(d, "prompt-%d.txt" % n), "rb")
    try:
        p = subprocess.Popen(args, cwd=cwd, stdin=pin, stdout=out, stderr=err, env=env, **kw)
    finally:
        pin.close()
        out.close()
        err.close()
    job.setdefault("runs", []).append({"n": n, "kind": kind, "label": label or {"dung": "Dựng bài", "sua": "Sửa bài", "tiep": "Chạy tiếp"}.get(kind, kind), "pid": p.pid, "started": now(), "resume": resume, "model": model or "mặc định"})
    job["status"] = "dang-chay"
    save_job(job)
    log("chay %s %s luot %d pid %d" % (kind, job["id"], n, p.pid))
    threading.Thread(target=_reap, args=(p, job["id"]), daemon=True).start()
    if kind in ("dung", "tiep", "sua") and job.get("dung_bang") != "canva":      # bài dựng bằng Photoshop: Photoshop tắt thì mở sẵn
        threading.Thread(target=ps_can_mo, args=("bai %s %s" % (job["id"], kind),), daemon=True).start()
    return n


def _reap(p, jid):
    try:
        code = p.wait()
    except Exception:
        code = None
    time.sleep(0.5)
    try:
        with LOCK:
            job = load_job(jid)
            for r in (job or {}).get("runs", []):
                if r.get("pid") == p.pid and "exit" not in r:
                    r["exit"] = code
                    save_job(job)
    except Exception:
        log(traceback.format_exc())
    try:
        parse_job(jid)
    except Exception:
        log(traceback.format_exc())
    try:
        _chay_lich()     # bài vừa xong: bài xếp hàng kế tiếp chạy luôn, không chờ vòng 15 giây
    except Exception:
        log(traceback.format_exc())


def save_images(d, images, sub="anh-fen-gui"):
    saved = []
    if not images:
        return saved
    folder = os.path.join(d, sub)
    os.makedirs(folder, exist_ok=True)
    for i, im in enumerate(images):
        name = re.sub(r"[^\w.\-]+", "_", im.get("name") or "anh-%d.jpg" % (i + 1), flags=re.U)[:80]
        data = im.get("data") or ""
        if "," in data[:100]:
            data = data.split(",", 1)[1]
        raw = base64.b64decode(data)
        if len(raw) > 40 * 1024 * 1024:
            continue
        stem, ext = os.path.splitext(name)
        if not ext:
            ext = ".jpg"
        fp = os.path.join(folder, "%02d-%s%s" % (len(os.listdir(folder)) + 1, stem, ext))
        with open(fp, "wb") as f:
            f.write(raw)
        saved.append(fp)
    return saved


def _dem_hang():
    """(số bài đang dựng / sửa, số bài đang chờ lượt: hẹn đã tới giờ hoặc xếp hàng). Không tính việc ẩn (brief, quy tắc)."""
    dang = cho = 0
    for jid in (os.listdir(JOBS) if os.path.isdir(JOBS) else []):
        j = read_json(os.path.join(JOBS, jid, "job.json"))
        if not j or j.get("loai") in VIEC_AN:
            continue
        if j.get("status") == "dang-chay":
            r = (j.get("runs") or [{}])[-1]
            if r.get("kind") in ("caption", "canva"):     # viết caption / Canva không dùng Photoshop: không bắt bài khác xếp hàng
                continue
            if pid_alive(r.get("pid"), r.get("started")):
                dang += 1
        elif j.get("status") == "hen" and (j.get("hen_luc") or 0) <= now() and not j.get("cho_admin"):    # bài trùng đang giữ: không tính
            cho += 1
    return dang, cho


# ---------- chặn gửi trùng + báo bài trùng giữa các máy (fen 21/11 12h58 + 13h01) ----------
# 12h52 máy con gửi 1 bài 2 lần cách 2 giây (bấm lại khi mạng chậm / mở 2 cửa sổ): ra 2 bài giống hệt, bài sau xếp hàng tốn thêm
# 1 lượt Opus, fen tưởng máy con hiện bài của máy admin.
# (1) Cùng 1 máy (máy shop / máy con / người Telegram) gửi lại đúng brief + kênh + ghi chú + cách dựng trong 60 giây: không tạo bài
#     mới, trả bài vừa tạo (2 lần gửi chen nhau thì lần sau chờ lần trước tạo xong).
# (2) fen 13h01 "phát hiện giữa các app có bài trùng nhau là báo liền": bài mới cùng kênh trùng tiêu đề (cùng chữ, không kể thứ tự,
#     vd "Air M3 hay Air M4?" = "Air M4 hay Air M3?") hoặc brief giống >= 80% với bài của máy khác (hoặc bài cùng máy trong 24 giờ)
#     -> nhắn Telegram fen ngay + ghi trung.json trong thư mục bài (danh sách / trang bài hiện ⚠️ Trùng). Máy con chỉ thấy "trùng 1 bài
#     máy khác", không thấy bài máy khác (mỗi máy chỉ thấy bài của mình). Luật dò trùng theo từng máy (13/11) giữ nguyên.
# (3) fen 13h05 "có bài trùng là báo admin, chờ xử lý xong mới được chạy": bài trùng không dựng ngay, giữ (cho_admin) tới khi
#     fen bấm Vẫn dựng / Huỷ trên máy shop (hen_job duyet_trung); máy con không bấm Chạy ngay được bài đang giữ.
#     -> fen 9/12 18h22 "bài trùng chỉ báo thôi chứ không cấm làm": bỏ giữ; bài trùng dựng / xếp hàng như thường, chỉ đánh dấu
#     trung_bao + nhắn Telegram + hiện ⚠️ Bài trùng. Bài cũ còn cho_admin (giữ từ trước) vẫn bấm Vẫn dựng / Huỷ được như cũ.
GUI_GAN, GUI_GAN_KHOA, GUI_GAN_S = {}, threading.Lock(), 60
TRUNG_BRIEF, TRUNG_CUNG_MAY_S = 0.8, 86400
_TRUNG = {}          # jid -> danh sách bài trùng (đọc trung.json 1 lần)


def _gui_khoa(data):
    kh = data.get("_khach") if isinstance(data.get("_khach"), dict) else {}
    tg = data.get("_tg_nguoi") if isinstance(data.get("_tg_nguoi"), dict) else {}
    return (str(kh.get("id") or "shop"), str(tg.get("id") or ""), str(data.get("kenh") or ""), (data.get("brief") or "").strip(),
            (data.get("ghi_chu") or "").strip(), str(data.get("dung_bang") or ""), str(data.get("theme_ps") or ""), str(data.get("theme_canva") or ""))


def create_job(data):
    """Tạo bài (chặn cùng máy gửi lại đúng bài đó trong 60 giây) rồi dò bài trùng giữa các máy (chạy nền, báo fen)."""
    khoa, het, cu = _gui_khoa(data), time.time() + 20, None
    while True:
        with GUI_GAN_KHOA:
            t0 = time.time()
            for k in [k for k, v in GUI_GAN.items() if v[1] and t0 - v[0] > GUI_GAN_S]:
                GUI_GAN.pop(k, None)
            cu = GUI_GAN.get(khoa)
            if not cu or cu[1] or t0 > het:      # chưa gửi / đã tạo xong / lần trước treo quá lâu: thôi chờ
                if not cu or not cu[1]:
                    GUI_GAN[khoa], cu = [t0, None], None
                break
        time.sleep(0.3)                          # lần gửi trước đang tạo bài: chờ xong rồi trả bài đó
    if cu:
        try:
            jc = load_job(cu[1])
        except Exception:
            jc = None
        if jc:
            log("gui trung %s: cung may gui lai dung bai nay trong %ds, khong tao bai moi" % (cu[1], GUI_GAN_S))
            return dict(jc, trung_gui=True)
        with GUI_GAN_KHOA:
            GUI_GAN[khoa] = [time.time(), None]
    try:
        job = _tao_job(data)
    except Exception:
        with GUI_GAN_KHOA:
            GUI_GAN.pop(khoa, None)
        raise
    with GUI_GAN_KHOA:
        GUI_GAN[khoa] = [time.time(), job["id"]]
    if job.get("cho_admin") or job.get("trung_bao"):
        threading.Thread(target=bao_trung_may, args=(job["id"],), daemon=True).start()
    return job


def _chu_td(s):
    return frozenset(re.sub(r"[^\w\s]", " ", (s or "").lower()).split())


def _chu_brief(s):
    return " ".join(re.sub(r"[^\w\s]", " ", (s or "").lower()).split())


def trung_cua(jid):
    """Danh sách bài trùng đã dò cho bài jid ([] = không trùng / chưa dò)."""
    if jid not in _TRUNG:
        v = read_json(os.path.join(job_dir(jid), "trung.json"), None)
        _TRUNG[jid] = v if isinstance(v, list) else []
    return _TRUNG[jid]


def tim_trung_may(job):
    """Bài cùng kênh của máy khác (hoặc cùng máy, tạo trong 24 giờ) trùng tiêu đề / brief với job. Không tính việc ẩn (Viết brief…)."""
    import difflib
    may, kenh, t = (job.get("khach") or {}).get("id"), job.get("kenh"), job.get("created") or now()
    td, br = _chu_td(job.get("tieu_de")), _chu_brief(job.get("brief"))
    out = []
    if not os.path.isdir(JOBS):
        return out
    for jid in sorted(os.listdir(JOBS), reverse=True)[:300]:
        if jid == job["id"]:
            continue
        j = job_nho(jid)
        if not j or j.get("loai") in VIEC_AN or j.get("an") or j.get("kenh") != kenh:
            continue
        cung = (j.get("khach") or {}).get("id") == may
        if cung and abs(t - (j.get("created") or 0)) > TRUNG_CUNG_MAY_S:
            continue                             # cùng máy, bài cũ: dò trùng theo máy (luật 13/11) đã lo
        kieu = ""
        if len(td) >= 2 and _chu_td(j.get("tieu_de")) == td:
            kieu = "tiêu đề"
        else:
            b2 = _chu_brief(j.get("brief"))
            if len(br) > 40 and len(b2) > 40:
                sm = difflib.SequenceMatcher(None, br, b2, autojunk=False)
                if sm.real_quick_ratio() >= TRUNG_BRIEF and sm.quick_ratio() >= TRUNG_BRIEF and sm.ratio() >= TRUNG_BRIEF:
                    kieu = "brief"
        if kieu:
            out.append({"id": jid, "td": short(ten_hien(j)[0] or j.get("tieu_de") or "", 70), "kenh": kenh, "kieu": kieu, "cung_may": cung,
                        "may": (j.get("khach") or {}).get("ten") or "máy shop", "t": j.get("created"), "st": j.get("status"),
                        "da_dang": bool(j.get("da_dang"))})
            if len(out) >= 5:
                break
    return out


def bao_trung_may(jid):
    """Chạy nền sau khi tạo bài trùng (đã dò + ghi trung.json lúc tạo): nhắn Telegram fen (chat lệnh Remote + nhóm nhận slide)."""
    try:
        job = load_job(jid)
        ds = trung_cua(jid)
        if not job or not ds:
            return
        ten_may = (job.get("khach") or {}).get("ten") or "máy shop"
        log("bai trung %s (%s): %s" % (jid, ten_may, ", ".join("%s %s" % (x["id"], x["kieu"]) for x in ds)))
        kenh = CFG["kenh"].get(job.get("kenh"), {}).get("ten", job.get("kenh"))
        dong = ["⚠️ Có bài trùng giữa các máy", "Bài mới: «%s» (%s · %s · %s)" % (short(ten_hien(job)[0] or job.get("tieu_de") or "", 70),
                                                                             kenh, ten_may, _gio_ngan(job.get("created") or now()))]
        for x in ds:
            dong.append("Trùng %s với: «%s» (%s · %s · %s)" % (x["kieu"], x["td"], "cùng máy" if x["cung_may"] else x["may"], _gio_ngan(x["t"] or 0),
                                                            "đã đăng" if x["da_dang"] else {"xong": "xong", "dang-chay": "đang dựng", "hen": "đang chờ",
                                                                                            "moi": "đang chờ"}.get(x["st"], x["st"] or "")))
        if job.get("cho_admin"):
            dong.append("⏸ Bài mới đang GIỮ, chưa dựng: mở app Poly Dựng Bài trên máy shop, vào bài đó bấm ▶️ Vẫn dựng hoặc Huỷ bài.")
        else:     # fen 9/12: chỉ báo, không cấm làm
            dong.append("▶️ Chỉ báo, bài mới vẫn dựng bình thường. Không muốn làm thì vào bài đó trên app bấm ⏹ Dừng / 🗑 Xoá bài.")
        chats = [c for c in (CFG.get("tg_lenh_chat"), CFG.get("telegram_chat")) if c]
        if CFG.get("telegram_token") and chats:
            _bao_tg("\n".join(dong), chats=list(dict.fromkeys(chats)))
    except Exception:
        log("do trung giua may loi: " + traceback.format_exc())


def _tao_job(data):
    kenh = data.get("kenh") if data.get("kenh") in CFG["kenh"] else "laptop"
    brief = (data.get("brief") or "").strip()
    if len(brief) < 5:
        raise ValueError("Brief trống")
    if not resolve_claude():
        raise ValueError("Không tìm thấy Claude Code trên máy. Bấm Kiểm lại ở góc trên, hoặc cài lại Claude Code.")
    jid = time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:4]
    d = job_dir(jid)
    os.makedirs(d, exist_ok=True)
    first = next((l.strip(" #*-\t") for l in brief.splitlines() if l.strip(" #*-\t")), "Bài mới")
    first = re.sub(r"^(slide\s*0?1|bìa|bia|thumbnail|thumb|tiêu đề|tieu de|title)\s*[:.\-–]\s*", "", first, flags=re.I) or first
    job = {
        "id": jid, "kenh": kenh, "brief": brief,
        "ten_bai": (data.get("ten_bai") or "").strip(),
        "tieu_de": (data.get("ten_bai") or "").strip() or short(first, 70),
        "ngay_dang": (data.get("ngay_dang") or "").strip(),
        "ghi_chu": (data.get("ghi_chu") or "").strip(),
        "created": now(), "status": "moi", "runs": [],
        # model fen chọn ở Bài mới ("" = theo Kiểm máy > Model); bản cũ "Chạy nhanh" = sonnet
        "model": (data.get("model") if data.get("model") in MODEL_VIEC["model_dung"][1] else ("sonnet" if data.get("nhanh") else "")),
    }
    if data.get("tu_tg"):      # fen bấm Chạy trên chat lệnh Telegram: xong / lỗi thì báo cả về chat đó
        job["tu_tg"] = True
    if isinstance(data.get("_khach"), dict):     # bài do máy dùng chung tạo (cổng khách tự gắn, trang không gửi được)
        job["khach"] = {"id": data["_khach"].get("id"), "ten": data["_khach"].get("ten")}
    if isinstance(data.get("_tg_nguoi"), dict) and data["_tg_nguoi"].get("id"):     # bấm Chạy trong nhóm Remote: gửi bài riêng người đó
        job["tg_nguoi"] = {"id": data["_tg_nguoi"]["id"], "ten": str(data["_tg_nguoi"].get("ten") or "")[:40]}
    if data.get("dung_bang") == "canva":     # fen 6/11: dựng trên Canva theo mẫu của kênh, không qua Photoshop
        km = (data.get("_khach") or {}).get("id") if isinstance(data.get("_khach"), dict) else None
        th = theme_tim_cho(data.get("theme_canva"), km)
        if th and (THEME_SUA.get(th["id"]) or {}).get("tt") == "dang" and (THEME_SUA[th["id"]].get("kieu") != "nhan-ban") \
                and now() - THEME_SUA[th["id"]].get("t", 0) < 1200:
            raise ValueError('Theme "%s" đang được chỉnh trên Canva (2–5 phút): chờ chỉnh xong rồi Chạy' % short(th.get("ten") or "", 40))
        if th:      # fen 10/11: chọn theme trong kho theme Canva thay cho mẫu của kênh
            job["theme_canva"] = {"id": th["id"], "ten": th.get("ten"), "link": th["link"]}
        if not th and not canva_mau(kenh, km):
            raise ValueError("Kênh %s chưa có mẫu Canva: vào Kiểm máy > Canva dán link thiết kế mẫu, hoặc chọn Dựng bằng Photoshop"
                             % CFG["kenh"].get(kenh, {}).get("ten", kenh))
        job["dung_bang"] = "canva"
    elif isinstance(data.get("_khach"), dict) and not data.get("theme_ps"):
        # fen 13/11 15h25 "máy con không sài chung theme shop, bắt chọn theme khác": máy dùng chung làm Photoshop phải chọn theme kho
        raise ValueError("Máy này phải chọn 1 theme trước khi chạy (theme mặc định của shop chỉ máy shop dùng): bấm ＋ Chọn theme")
    elif data.get("theme_ps"):      # fen 12/11: theme Photoshop trong kho chung (bộ phong cách phẳng)
        tp = theme_ps_tim(data.get("theme_ps"))
        if not tp:
            raise ValueError("Không thấy theme Photoshop này trong kho (có thể đã bị bỏ): chọn lại theme hoặc Không theme")
        job["theme_ps"] = {"id": tp["id"], "ten": tp["ten"]}
    with open(os.path.join(d, "brief.txt"), "w", encoding="utf-8") as f:
        f.write(brief)
    job["anh"] = save_images(d, data.get("anh") or [])
    # fen 9/12 18h22 "bài trùng chỉ báo thôi chứ không cấm làm" (trước: 21/11 giữ bài chờ admin): trùng bài khác -> chỉ báo, vẫn dựng
    tr = tim_trung_may(job)
    if tr:
        _TRUNG[jid] = tr
        write_json(os.path.join(d, "trung.json"), tr)
        job["trung_bao"] = now()
    hen = data.get("hen_luc")
    if hen:   # "Hẹn làm": chưa chạy, luồng lich() tự bắt đầu khi tới giờ (làm dần từng bài)
        try:
            job["hen_luc"] = float(hen)
        except Exception:
            raise ValueError("Giờ hẹn không đúng")
        job["status"] = "hen"
        with LOCK:
            save_job(job)
        log("hen %s luc %s" % (jid, time.strftime("%d/%m %H:%M", time.localtime(job["hen_luc"]))))
        return job
    if job.get("cho_admin"):
        job["status"], job["hen_luc"] = "hen", now()
        with LOCK:
            save_job(job)
        log("giu bai trung %s cho admin xu ly" % jid)
        return job
    # fen 30/10 15h30 "bấm chạy liên tục thì tự xếp hàng chờ không bị chồng lên": đang có bài dựng (hoặc còn bài đang
    # chờ lượt) thì bài này xếp hàng (status hen, hen_luc = lúc bấm, xep_hang), luồng lich() chạy lần lượt, mỗi lúc tối đa hen_toi_da bài
    with LOCK:
        dang, cho = _dem_hang()
        if dang >= int(CFG.get("hen_toi_da") or 1) or cho:
            job["status"], job["hen_luc"], job["xep_hang"] = "hen", now(), True
            save_job(job)
            log("xep hang %s (dang chay %d, cho %d)" % (jid, dang, cho))
            job["thu"] = cho + 1
            return job
        save_job(job)
        try:
            start_run(job, build_prompt_dung(job), "dung")
        except Exception as e:
            job["status"], job["loi_chay"] = "loi", str(e)
            save_job(job)
            log("khong bat duoc Claude: %s" % e)
            raise ValueError(str(e))
    return job


NHAP_KHOA = ("id", "kenh", "ten", "ngay", "brief", "note", "chude", "briefJob", "briefT", "briefNote", "nhanh", "t",
             "chat", "chatJob", "chatT", "briefTruoc", "kb", "model", "briefCd", "briefCdGui", "briefMay", "dung", "kho", "theme", "themeTu", "themeBo")


def _sach_nhap(x):
    if not isinstance(x, dict):
        return None
    o = {k: x.get(k) for k in NHAP_KHOA if x.get(k) not in (None, "")}
    for k in ("ten", "ngay", "chude", "briefJob"):
        if k in o:
            o[k] = str(o[k])[:300]
    for k in ("brief", "note", "briefNote", "briefTruoc"):
        if k in o:
            o[k] = str(o[k])[:30000]
    if "chatJob" in o:
        o["chatJob"] = str(o["chatJob"])[:64]
    if "chat" in o:
        # n_anh: số ảnh fen gửi kèm tin (9/11: trước bị bỏ khi lưu nháp nên tải lại trang là mất dấu ảnh)
        o["chat"] = [dict({"ai": bool(x.get("ai")), "text": str(x.get("text") or "")[:3000], "doi": bool(x.get("doi")), "t": x.get("t")},
                          **({"n_anh": x["n_anh"]} if isinstance(x.get("n_anh"), int) and 0 < x["n_anh"] < 100 else {}))
                     for x in (o["chat"] if isinstance(o["chat"], list) else []) if isinstance(x, dict)][-30:]
    o["id"] = re.sub(r"[^\w-]", "", str(x.get("id") or ""))[:40] or uuid.uuid4().hex[:8]
    o["kenh"] = x.get("kenh") if x.get("kenh") in CFG["kenh"] else "laptop"
    if o.get("kb") not in CFG["kenh"]:
        o.pop("kb", None)
    return o


def _kenh_brief(x):
    """Kênh của việc Viết brief / Chat sửa brief đã ghi vào nháp (khớp theo giờ bắt đầu briefT / chatT, lệch < 2 phút).
    Nháp cũ (trước 29/10 18h) chưa có "kb": bấm đổi kênh là đổi luôn kênh của nháp, brief Laptop bị dính sang iPad."""
    if x.get("kb") or not (x.get("brief") or "").strip():
        return x.get("kb")
    moc = [t / 1000.0 for t in (x.get("chatT"), x.get("briefT")) if isinstance(t, (int, float)) and t > 0]
    if not moc:
        return None
    k = tuple(moc)
    if k in _KB:
        return _KB[k]
    kq = None
    for jid in (sorted(os.listdir(JOBS), reverse=True)[:200] if os.path.isdir(JOBS) else []):
        j = read_json(os.path.join(JOBS, jid, "job.json"))
        if j and j.get("loai") == "brief" and any(abs((j.get("created") or 0) - m) < 120 for m in moc):
            kq = j.get("kenh") if j.get("kenh") in CFG["kenh"] else None
            break
    _KB[k] = kq
    return kq


_KB = {}


def _sua_kenh_nhap(ds):
    """Nháp mà brief viết cho kênh khác kênh đang chọn: trả về đúng kênh của brief (fen 29/10 18h16 "ipad bị dính bài laptop")."""
    doi = 0
    for x in ds:
        kb = _kenh_brief(x)
        if kb:
            x["kb"] = kb
            if x.get("kenh") != kb:
                x["kenh"] = kb
                x["t"] = int(now() * 1000)      # mới hơn bản trong trình duyệt -> trang tải lại lấy bản này
                doi += 1
    return doi


def nhap_doc(fn="nhap.json"):
    d = read_json(os.path.join(APP, fn), {}) or {}
    ds = [x for x in (d.get("ds") or []) if isinstance(x, dict)]
    if _sua_kenh_nhap(ds):
        with LOCK:
            write_json(os.path.join(APP, fn), {"ds": ds, "cur": d.get("cur") or "", "t": now()})
    return {"ds": ds, "cur": d.get("cur") or "", "co": bool(d)}


def _nhap_co_chu(x):
    return isinstance(x, dict) and (any(str(x.get(k) or "").strip() for k in ("brief", "chude", "ten", "note", "kho")) or bool(x.get("chat")))


def _brief_dau(b):
    return re.sub(r"\s+", " ", b or "").strip()[:60]


def _brief_vua_chay(gio=1800):
    """Đầu brief (60 chữ) của các bài tạo trong 30 phút qua: nháp thành bài thì trang bỏ nháp khỏi danh sách."""
    out = set()
    try:
        for jid in sorted(os.listdir(JOBS), reverse=True)[:40]:
            j = read_json(os.path.join(JOBS, jid, "job.json"), {}) or {}
            if now() - (j.get("created") or 0) <= gio and _brief_dau(j.get("brief")):
                out.add(_brief_dau(j.get("brief")))
    except OSError:
        pass
    return out


def _nhap_giu_mat(fn, cu, ds):
    """fen 30/11 12h11 "sao bài nháp máy con mất hết rồi": trang mới (link máy con đổi) đẩy 1 nháp trống lên đè hết nháp.
    Nháp có chữ mà danh sách mới không còn: cất vào nhap-bo.json (xem / lấy lại ở Lịch sử brief), trừ nháp fen bấm ✕ (đã cất);
    giữ thêm bản sao cả danh sách cũ ở nhap-sao/<tên file> (20 lần gần nhất). Gọi trong LOCK."""
    con = {x.get("id") for x in ds}
    mat = [x for x in cu if _nhap_co_chu(x) and x.get("id") not in con]
    if mat:      # nháp vừa bấm Chạy / Lên lịch thành bài (trang tự bỏ khỏi danh sách): đã có ở Lịch sử brief, không cất
        da_chay = _brief_vua_chay()
        mat = [x for x in mat if not (_brief_dau(x.get("brief")) and _brief_dau(x.get("brief")) in da_chay)]
    if not mat:
        return 0
    m = re.fullmatch(r"nhap-([\w-]+)\.json", fn)
    may = m.group(1) if m else None
    p = os.path.join(APP, "nhap-bo.json")
    bo = read_json(p, []) or []
    da = {(b.get("id"), b.get("t")) for b in bo if isinstance(b, dict)}
    vua = {b.get("id") for b in bo if isinstance(b, dict) and now() - (b.get("bo_luc") or 0) < 300}
    moi = 0
    for x in mat:
        if (x.get("id"), x.get("t")) in da or x.get("id") in vua:   # fen bấm ✕: trang đã cất trước khi lưu danh sách
            continue
        y = dict(x, bo_luc=now(), mat=True)
        if may:
            y["may"] = may
        bo.append(y)
        moi += 1
    if moi:
        write_json(p, bo[-100:])
    d = os.path.join(APP, "nhap-sao")
    os.makedirs(d, exist_ok=True)
    ps = os.path.join(d, fn)
    sao = read_json(ps, []) or []
    sao.append({"t": now(), "mat": [x.get("id") for x in mat], "ds": cu})
    write_json(ps, sao[-20:])
    log("nhap %s: %d nhap co chu khong con trong danh sach moi (%d cat vao Lich su brief) -> ban sao nhap-sao\\%s"
        % (fn, len(mat), moi, fn))
    return moi


def nhap_luu(data, fn="nhap.json"):
    """Các nháp ở Bài mới (mỗi nháp 1 brief riêng). Trang gửi cả danh sách mỗi lần sửa (chờ 0,6 giây). Máy dùng chung: file riêng."""
    ds = [y for y in (_sach_nhap(x) for x in (data.get("ds") or [])[:30]) if y]
    _sua_kenh_nhap(ds)
    with LOCK:
        p = os.path.join(APP, fn)
        cu = [x for x in ((read_json(p, {}) or {}).get("ds") or []) if isinstance(x, dict)]
        try:
            _nhap_giu_mat(fn, cu, ds)
        except Exception as e:
            log("nhap %s: loi giu nhap bi mat: %s" % (fn, e))
        write_json(p, {"ds": ds, "cur": str(data.get("cur") or "")[:40], "t": now()})
    return {"ok": True, "n": len(ds)}


def nhap_bo(data):
    """Fen bỏ 1 nháp: không xoá, cất vào nhap-bo.json (100 cái gần nhất), xem lại ở Lịch sử brief."""
    x = _sach_nhap(data.get("nhap") or {})
    if not x or not ((x.get("brief") or "").strip() or (x.get("chude") or "").strip()):
        return {"ok": True}
    with LOCK:
        p = os.path.join(APP, "nhap-bo.json")
        ds = read_json(p, []) or []
        x["bo_luc"] = now()
        if data.get("_may"):
            x["may"] = data["_may"]
        ds.append(x)
        write_json(p, ds[-100:])
    return {"ok": True}


def _chuan(t):
    return re.sub(r"\s+", " ", t or "").strip().lower()


def lich_su_brief(may=None):
    """Nút "Lịch sử brief": brief của mọi bài đã chạy, các lần bấm "Viết brief" (cả lần báo trùng) và nháp đã bỏ.
    Máy dùng chung chỉ thấy của máy đó; máy shop thấy hết (fen 12/11 "app gốc quản lý và xem dc bài làm của máy khác")."""
    import difflib
    ds = []
    for jid in (sorted(os.listdir(JOBS), reverse=True)[:400] if os.path.isdir(JOBS) else []):
        job = read_json(os.path.join(JOBS, jid, "job.json"))
        if not job or job.get("loai") == "quy-tac":
            continue
        if may and (job.get("khach") or {}).get("id") != may:
            continue
        if job.get("loai") == "brief":
            txt = read_text(os.path.join(JOBS, jid, "brief-viet.txt")).replace("\ufeff", "").strip()
            trung, goi_y = "", []
            if not txt and job.get("status") == "xong":
                try:
                    _, st = parse_job(jid)
                    fin = next((r["text"] for r in reversed(st["results"]) if r["ok"] and r["text"].strip()), "")
                except Exception:
                    fin = ""
                for l in fin.splitlines():
                    m = re.match(r"\s*TRUNG\s*:\s*(.+)", l, re.I)
                    if m and not trung:
                        trung = m.group(1).strip()
                    m = re.match(r"\s*GOI_Y\s*:\s*(.+)", l, re.I)
                    if m:
                        goi_y.append(m.group(1).strip())
            if not txt and not trung:      # đang viết / dừng / lỗi giữa chừng: không có gì để xem
                continue
            ds.append({"id": jid, "loai": "viet", "kenh": job.get("kenh"), "ten": job.get("chu_de") or job.get("tieu_de") or "",
                       "t": job.get("created"), "trang_thai": job.get("status"), "brief": txt, "trung": trung, "goi_y": goi_y[:3],
                       "chude": job.get("chu_de") or ""})
        else:
            b = (job.get("brief") or "").strip()
            if not b:                      # bài có sẵn (mở từ thư mục, không có brief)
                continue
            ten, ngay = ten_hien(job)
            ds.append({"id": jid, "loai": "bai", "kenh": job.get("kenh"), "ten": ten, "ngay": ngay, "t": job.get("created"),
                       "trang_thai": job.get("status"), "brief": b, "hen_luc": job.get("hen_luc")})
    for x in reversed(read_json(os.path.join(APP, "nhap-bo.json"), []) or []):
        if may and isinstance(x, dict) and x.get("may") != may:
            continue
        if isinstance(x, dict) and ((x.get("brief") or "").strip() or (x.get("chude") or "").strip()):
            ds.append({"id": "nhap-%s-%d" % (x.get("id"), int(x.get("bo_luc") or 0)), "loai": "nhap", "kenh": x.get("kenh"),
                       "ten": x.get("ten") or x.get("chude") or "", "t": x.get("bo_luc") or x.get("t"), "trang_thai": "bo",
                       "brief": (x.get("brief") or "").strip(), "chude": x.get("chude") or "", **({"mat": True} if x.get("mat") else {})})
    ds.sort(key=lambda x: -(x.get("t") or 0))
    # bản Claude viết đã đem đi dựng (fen có sửa ít nhiều): ghi tên bài đó
    bai = sorted([x for x in ds if x["loai"] == "bai"], key=lambda x: x["t"] or 0)
    for x in ds:
        if x["loai"] != "viet" or not x["brief"]:
            continue
        a = _chuan(x["brief"])[:600]
        for b in bai:
            if b["kenh"] == x["kenh"] and 0 <= (b["t"] or 0) - (x["t"] or 0) < 3 * 86400 and \
                    difflib.SequenceMatcher(None, a, _chuan(b["brief"])[:600]).ratio() >= 0.6:
                x["bai"], x["bai_ten"] = b["id"], b["ten"]
                break
    return {"ds": ds}


# ---------------------------------------------------------------- 💬 Hỏi app (fen 15/11 11h51 "thêm chat bot để hỏi", chọn
# "Cách dùng app + số liệu"): nút 💬 góc dưới phải, hỏi cách làm / bài nào chờ đăng / máy nào đăng mấy bài… Mỗi câu = 1 lượt Claude
# chỉ đọc (Read / Glob / Grep hướng dẫn app; số liệu app tính sẵn đưa vào lệnh), không làm thay. Máy dùng chung chỉ thấy số liệu máy đó.
HOI_CAM = ["Bash", "PowerShell", "Write", "Edit", "MultiEdit", "NotebookEdit", "WebFetch", "WebSearch", "Task", "Agent",
           "mcp__claude_ai_Canva", "mcp__claude_ai_POLY"]
HOI_LENH = """HỎI APP POLY DỰNG BÀI. Bạn là trợ lý trong app Poly Dựng Bài (app dựng bài carousel TikTok của shop Poly: kênh Laptop
@polystorelaptop, kênh iPad @poly.store). Người hỏi: %(ai)s. Trả lời câu hỏi cuối cùng bên dưới.

Cách trả lời:
- Tiếng Việt, gọi người hỏi là "fen", xưng "mình". Ngắn gọn (thường 2–6 dòng), đúng việc, không thuật ngữ lập trình, không nói tên file / mã lệnh.
- Hỏi cách làm / sao không được: tìm trong hướng dẫn app (dùng Grep / Read trên file hướng dẫn dưới đây, chỉ đọc đoạn liên quan), chỉ rõ bấm nút nào ở đâu.
- Hỏi số liệu (bài, máy, lịch, Telegram, hạn mức…): chỉ dùng SỐ LIỆU APP dưới đây, không đoán. Không có trong số liệu thì nói không có.
- Bạn chỉ trả lời, KHÔNG làm thay (không sửa file, không chạy gì, không đăng bài). Fen muốn làm gì thì chỉ cách bấm.
- Câu hỏi ngoài app / ngoài việc shop: trả lời 1 câu ngắn rồi nhắc bot này dùng để hỏi về app.
- Câu trả lời cuối cùng của bạn là thứ hiện trong khung chat (chữ thường, xuống dòng được, **đậm** được).

FILE HƯỚNG DẪN APP: %(hd)s

SỐ LIỆU APP (lúc %(luc)s):
%(so)s

CÁC CÂU TRƯỚC (cũ → mới):
%(ls)s

CÂU HỎI: %(cau)s
"""


def _hoi_gio(t):
    return time.strftime("%H:%M %d/%m", time.localtime(t)) if t else "?"


def hoi_so_lieu(may):
    """Số liệu gọn cho 💬 Hỏi app. may = None: máy shop (mọi máy); mã máy dùng chung: chỉ máy đó."""
    tk, out = thong_ke_bai(31), []
    dt = time.localtime()
    dau_ngay = time.mktime((dt.tm_year, dt.tm_mon, dt.tm_mday, 0, 0, 0, 0, 0, -1))
    mk = None
    if may:
        v = (CFG.get("chung_may") or {}).get(str(may)) or {}
        mk = may_khoa(v.get("ten"))
    may_ds = [m for m in tk["may"] if not mk or m["id"] == mk]
    out.append("Máy (bài đã đăng: hôm nay / 7 ngày / 30 ngày · chờ đăng · đang làm hoặc hẹn dựng · chỉ tiêu đăng mỗi ngày):")
    for m in may_ds:
        b = [x for x in tk["bai"] if x["may"] == m["id"]]
        dang = [x for x in b if x.get("dang") and x["dang"] <= now() + 86400 * 400]
        out.append("- %s%s: %d / %d / %d · chờ đăng %d · đang làm %d · chỉ tiêu %s" % (
            m["ten"], "" if m.get("con") else " (đã bỏ khỏi dùng chung)",
            sum(1 for x in dang if dau_ngay <= x["dang"] < dau_ngay + 86400), sum(1 for x in dang if x["dang"] >= dau_ngay - 6 * 86400),
            len(dang), sum(1 for x in b if x["st"] == "xong" and not x.get("dang")),
            sum(1 for x in b if x["st"] in ("dang-chay", "hen", "moi")), tk["chi_tieu"].get(m["id"]) or "chưa đặt"))
    jobs = [j for j in list_jobs() if not may or (j.get("khach") or {}).get("id") == str(may)]
    ten = lambda j: "%s [%s]%s" % (j.get("tieu_de") or "Bài", CFG["kenh"].get(j.get("kenh"), {}).get("ten", j.get("kenh") or ""),
                                   (" · máy " + ((j.get("khach") or {}).get("ten") or "")) if (j.get("khach") and not may) else "")
    cho = [j for j in jobs if j.get("status") == "xong" and not j.get("da_dang")]
    out.append("Bài chờ đăng (%d): %s" % (len(cho), "; ".join("%s, xong %s" % (ten(j), _hoi_gio(j.get("ended"))) for j in cho[:15]) or "không có"))
    dd = sorted([j for j in jobs if j.get("da_dang")], key=lambda j: -((j["da_dang"].get("lich") or j["da_dang"].get("t")) or 0))
    out.append("Đã đăng gần đây: %s" % ("; ".join("%s %s%s" % (_hoi_gio(j["da_dang"].get("lich") or j["da_dang"].get("t")), ten(j),
               " (TikTok hẹn giờ)" if (j["da_dang"].get("lich") or 0) > now() else "") for j in dd[:12]) or "không có"))
    lam = [j for j in jobs if j.get("status") in ("dang-chay", "hen", "moi")]
    out.append("Đang làm / hẹn dựng: %s" % ("; ".join("%s (%s)" % (ten(j), {"dang-chay": "đang chạy", "hen": "hẹn " + _hoi_gio(j.get("hen_luc"))}.get(j.get("status"), "mới")) for j in lam[:10]) or "không có"))
    loi = [j for j in jobs if j.get("status") in ("loi", "dung") and (j.get("ended") or j.get("created") or 0) > now() - 3 * 86400]
    out.append("Bài lỗi / dừng 3 ngày qua: %s" % ("; ".join(ten(j) for j in loi[:8]) or "không có"))
    hm = han_muc_tt()
    out.append("Hạn mức Claude: %s" % (("ĐANG HẾT, mở lại " + (hm.get("gio") or "?")) if hm.get("het") else "còn dùng được") +
               ("" if may else " · dùng tuần này: %s" % (json.dumps(_dung_tuan_gon(), ensure_ascii=False) if _dung_tuan_gon() else "?")))
    if not may:
        out.append("Telegram Remote: %s%s%s" % ("đang bật" if CFG.get("tg_lenh") else "đang tắt", " · đã nối" if tgl_noi() else " · chưa nối",
                   " (nhóm %s)" % (CFG.get("tg_lenh_ten") or "") if tgl_nhom() else ""))
        mt = may_tg_ds()
        nguoi = {str(x["id"]): x["ten"] for x in mt["nguoi"]}
        if mt["tg"]:
            out.append("Máy ↔ Telegram: " + "; ".join("%s → %s" % ("Máy shop" if k == "chu" else k[2:], nguoi.get(v, "người cũ")) for k, v in mt["tg"].items()))
        ct = chung_tt()
        out.append("Dùng chung (máy khác vào app máy shop): %s%s" % ("bật" if ct["bat"] else "tắt", (" · link " + ct["url"]) if ct.get("url") else ""))
        for m in ct["may"]:
            out.append("  - %s: vào %s, mở app gần nhất %s%s" % (m["ten"], _hoi_gio(m.get("t")), _hoi_gio(m.get("lan")) if m.get("lan") else "chưa thấy từ lúc mở app",
                       "" if m.get("ui_moi") is None else (" · giao diện bản mới" if m["ui_moi"] else " · giao diện bản cũ")))
        out.append("Tiện ích Poly TikTok bản mới nhất: %s" % (tien_ich_ban() or "?"))
    return "\n".join(out)


def hoi_app(data):
    cau = re.sub(r"\s+", " ", str(data.get("cau") or "")).strip()[:1500]
    if len(cau) < 2:
        raise ValueError("Gõ câu hỏi trước")
    if not resolve_claude():
        raise ValueError("Không tìm thấy Claude Code trên máy shop. Bấm Kiểm lại ở góc trên.")
    kh = data.get("_khach") if isinstance(data.get("_khach"), dict) and data["_khach"].get("id") else None
    ls = [x for x in (data.get("lich_su") or []) if isinstance(x, dict) and str(x.get("text") or "").strip()][-8:]
    hd = [os.path.join(APP, f).replace("\\", "/") for f in ("HUONG-DAN.txt", "HUONG-DAN-MAC.txt") if os.path.isfile(os.path.join(APP, f))]
    # mã "0hoi-…": xếp cuối thư mục jobs (các vòng đọc N bài mới nhất không bị câu hỏi chiếm chỗ của bài)
    jid = "0hoi-" + time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:4]
    os.makedirs(job_dir(jid), exist_ok=True)
    prompt = HOI_LENH % {
        "ai": ("máy dùng chung \"%s\" (chỉ thấy bài của máy này; đổi cài đặt / quy tắc chỉ máy shop làm được)" % kh.get("ten")) if kh else "fen, chủ shop, trên máy shop (thấy mọi máy)",
        "hd": " ; ".join(hd) or "(không có)", "luc": time.strftime("%H:%M %d/%m/%Y"), "so": hoi_so_lieu(kh["id"] if kh else None),
        "ls": "\n".join("%s: %s" % ("Bot" if x.get("ai") else "Fen", short(str(x.get("text")), 600)) for x in ls) or "(chưa có)", "cau": cau}
    job = {"id": jid, "kenh": "laptop", "loai": "hoi", "tieu_de": "Hỏi: " + short(cau, 60), "brief": "", "chu_de": cau,
           **({"khach": {"id": kh["id"], "ten": kh.get("ten")}} if kh else {}), "created": now(), "status": "moi", "runs": []}
    with LOCK:
        save_job(job)
        try:
            start_run(job, prompt, "hoi", None, "Hỏi app", model=model_viec("model_hoi") or "sonnet", them_dir=[APP])
        except Exception as e:
            job["status"], job["loi_chay"] = "loi", str(e)
            save_job(job)
            raise ValueError(str(e))
    return {"id": jid}


def hoi_ket_qua(jid, may=None):
    """GET /api/hoi/<id>: {tt: dang | xong | loi, tra}. Máy dùng chung chỉ đọc câu của máy đó."""
    j = load_job(jid)
    if not j or j.get("loai") != "hoi" or ((j.get("khach") or {}).get("id") or None) != (may or None):
        raise ValueError("Không thấy câu hỏi này")
    r = (j.get("runs") or [{}])[-1]
    tra, loi = "", False
    f = os.path.join(job_dir(jid), "stream-%s.jsonl" % r.get("n", 1))
    for line in (read_text(f).splitlines() if os.path.isfile(f) else []):
        if '"result"' in line:
            try:
                o = json.loads(line)
            except ValueError:
                continue
            if o.get("type") == "result":
                tra, loi = str(o.get("result") or ""), bool(o.get("is_error"))
    if tra:
        return {"tt": "loi" if loi else "xong", "tra": tra}
    if j.get("status") == "dang-chay" and "exit" not in r:
        return {"tt": "dang", "giay": int(now() - (r.get("started") or now()))}
    return {"tt": "loi", "tra": j.get("loi_chay") or "Chưa trả lời được (Claude trên máy shop dừng giữa chừng). Fen hỏi lại nha."}


# ---------------------------------------------------------------- 💡 Gợi ý bài từ hàng trong kho (fen 15/11 11h23 chọn "Gợi ý bài từ
# hàng mới về"): 1 lượt Claude (Sonnet) đọc kho Polysto bằng 2 công cụ đọc (tim_may theo hãng / dòng của 2 kênh), gom máy còn hàng theo
# dòng (không seri) + giá bán, so với bài 45 ngày qua, gợi ý 6–12 chủ đề. App nhớ ngày thấy mỗi dòng máy lần đầu (kho-snap.json) để đánh
# dấu 🆕 mới về (7 ngày; lần quét đầu coi là hàng cũ). Chỉ máy shop. Bấm "🔄 Quét kho" hoặc bật tự quét mỗi sáng 7h30 (mặc định tắt).
GOI_Y_FILE = os.path.join(APP, "goi-y-kho.json")
KHO_SNAP = os.path.join(APP, "kho-snap.json")
GOI_Y_LENH = """GỢI Ý BÀI TỪ HÀNG TRONG KHO POLYSTO. Việc: đọc kho Polysto (CHỈ ĐỌC) lấy các máy đang còn hàng của 2 kênh, rồi gợi ý chủ đề
bài TikTok carousel cho những máy đáng làm bài. Hôm nay %(ngay)s.

Công cụ: chỉ mcp__claude_ai_POLY__tim_may (tu_khoa = hãng / dòng; chỉ ra máy còn hàng) và, khi tim_may không có giá bán, mcp__claude_ai_POLY__du_lieu_may (seri) cho vài máy cần giá (tối đa 12 lần). Công cụ POLY nạp nền sau khi phiên mở: ToolSearch "POLY" chưa thấy thì ToolSearch lại (tối đa 6 lần), vẫn không có thì trả GOI_Y_LOI.
- Kênh Laptop: tim_may lần lượt %(laptop)s.
- Kênh iPad: tim_may lần lượt %(ipad)s.
%(link)s
Gom theo dòng máy (bỏ seri, gộp máy giống cấu hình): tên gọn kiểu "Dell Latitude 7420 i7 16GB 512GB", số máy còn, giá bán (đúng số kho; nhiều máy thì thấp nhất–cao nhất, vd "12,9–13,5 triệu"). KHÔNG ghi seri, giá vốn, HH, ghi chú, tên / SĐT khách.

Bài shop đã làm 45 ngày qua (tránh trùng chủ đề / trùng máy):
%(bai)s

Gợi ý 8–14 bài: ưu tiên dòng máy nhiều hàng, giá tốt, CHƯA có bài 45 ngày qua. Mỗi gợi ý: kênh (laptop / ipad), máy (tên gọn như trên), giá, chủ đề bài 1 câu kiểu chủ đề fen hay gõ (vd "Dell 7420 i7: laptop văn phòng bền nhất tầm 13 triệu?", "iPad Air 5 hay Air 4 cho sinh viên?"), lý do ngắn (vd "6 máy, chưa có bài").
%(mua)s

Câu trả lời cuối cùng: đúng 1 dòng bắt đầu bằng GOI_Y_JSON rồi 1 khoảng trắng rồi JSON 1 dòng:
{"may": [{"kenh": "laptop", "ten": "...", "so": 3, "gia": "..."}], "goi_y": [{"kenh": "laptop", "may": "...", "gia": "...", "chu_de": "...", "ly_do": "..."}]}
Không đọc được kho: 1 dòng GOI_Y_LOI <lý do ngắn>."""


# 💡 Ngày nào cũng có gợi ý (fen 16/11 11h45 "ngày nào cũng có gợi ý", chọn "Kho trống thì gợi ý chủ đề theo mùa"): kênh nào kho không có
# máy / máy đều đã có bài thì Claude vẫn đưa chủ đề theo mùa / chủ đề chung (không gắn máy kho, "loai": "mua"), mỗi kênh ít nhất 4.
GOI_Y_MUA = """MỖI KÊNH (Laptop, iPad) ÍT NHẤT 4 GỢI Ý, kể cả khi kho kênh đó trống hoặc máy đều đã có bài: bù bằng chủ đề theo mùa / chủ đề
chung hợp kênh, KHÔNG gắn máy kho ("may": "", "gia": "", "loai": "mua", lý do kiểu "Kho chưa có iPad · mùa Noel"). Chủ đề theo mùa: dịp sắp
tới tính từ hôm nay (Black Friday cuối tháng 11, Noel 24–25/12, Tết dương / Tết âm, mùa thi, nhập học / back to school, nghỉ hè), nhu cầu
người xem của kênh (học sinh / sinh viên, văn phòng, đồ hoạ, gaming, quà tặng), so sánh đời máy, mẹo dùng / giữ pin, chọn máy theo tầm
tiền; không trùng bài 45 ngày qua. Kho kênh nào có máy thì gợi ý theo máy trước, theo mùa sau."""


def _goi_y_khoa(ten):
    import unicodedata
    t = unicodedata.normalize("NFC", str(ten or "")).lower()
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s.]", " ", t)).strip()[:120]


def goi_y_doc():
    kho_web_het_gio()
    d = read_json(GOI_Y_FILE, {}) or {}
    jid = d.get("jid")
    if jid and d.get("dang"):
        goi_y_xong(jid)
        d = read_json(GOI_Y_FILE, {}) or {}
    snap = read_json(KHO_SNAP, {}) or {}
    moi_t = now() - 7 * 86400
    for x in (d.get("ds") or []):
        t = snap.get(_goi_y_khoa(x.get("may"))) if x.get("may") else None
        x["moi"] = bool(t and t >= moi_t)
    for x in (d.get("may") or []):
        t = snap.get(_goi_y_khoa(x.get("ten")))
        x["moi"] = bool(t and t >= moi_t)
    d["ds"] = sorted(d.get("ds") or [], key=lambda x: not x.get("moi"))
    d["link"] = kho_link_ds()
    d["cach"] = CFG.get("kho_cach") or "web"
    d["hs"] = CFG.get("kho_hs") or ""
    d["hs_ipad"] = CFG.get("chrome_profile") or ""
    try:
        ti = chrome_tien_ich_hs()
        d["ho_so"] = [{"dir": x["dir"], "ten": x["ten"], "ti": ti.get(x["dir"])} for x in chrome_ho_so()]
        d["hs_tu"] = kho_hs() or ""
    except Exception:
        d["ho_so"] = []
    d["co_poly"] = True
    d["tu_sang"] = CFG.get("kho_tu_sang") is not False
    tu = read_json(GOI_Y_TU, {}) or {}
    d["tu_luc"] = tu.get("luc") or 0
    return d


def goi_y_khach():
    """Máy dùng chung xem kho (fen 15/11 13h31 "kho poly chỉ đăng nhập ở máy admin, rồi có nút bấm update cho máy con"; chọn "Máy shop quét
    kho, máy con xem được"): bản máy shop bấm 🔄 Cập nhật kho gần nhất (tên máy, số máy, giá bán, gợi ý chủ đề), không mã lượt / lỗi chi tiết."""
    d = goi_y_doc()
    return {"luc": d.get("luc"), "dang": bool(d.get("dang")), "loi": "Máy shop chưa cập nhật được kho" if d.get("loi") and not d.get("may") else "",   # lỗi lần sau: máy con vẫn xem bản cũ
            "may": [{k: x.get(k) for k in ("kenh", "ten", "so", "gia", "moi")} for x in d.get("may") or []],
            "ds": [{k: x.get(k) for k in ("kenh", "may", "gia", "chu_de", "ly_do", "moi", "mua")} for x in d.get("ds") or []], "khach": True,
            "link": d.get("link") or {}}      # (không gửi hồ sơ Chrome máy shop cho máy con)


def goi_y_xong(jid):
    """Lượt quét xong: đọc dòng GOI_Y_JSON / GOI_Y_LOI ở kết quả, ghi goi-y-kho.json + ngày thấy dòng máy lần đầu."""
    j = load_job(jid)
    if not j:
        return
    r = (j.get("runs") or [{}])[-1]
    if j.get("status") == "dang-chay" and "exit" not in r:
        return
    tra, f = "", os.path.join(job_dir(jid), "stream-%s.jsonl" % r.get("n", 1))
    for line in (read_text(f).splitlines() if os.path.isfile(f) else []):
        if '"result"' in line:
            try:
                o = json.loads(line)
            except ValueError:
                continue
            if o.get("type") == "result":
                tra = str(o.get("result") or "")
    cu = read_json(GOI_Y_FILE, {}) or {}
    m = re.search(r"GOI_Y_JSON\s+(\{.*\})\s*$", tra, re.S | re.M)
    kq = None
    if m:
        try:
            kq = json.loads(m.group(1))
        except ValueError:
            kq = None
    if not isinstance(kq, dict):
        lo = re.search(r"GOI_Y_LOI\s*(.*)", tra)
        cu.update(dang=False, loi=short((lo.group(1) if lo else "") or "Chưa đọc được kho (Claude trên máy shop chưa nạp được POLY hoặc hết hạn mức). Thử lại sau ít phút.", 200), loi_t=now())
        write_json(GOI_Y_FILE, cu)
        if lo and "POLY" in lo.group(1).upper():
            poly_ghi_tt("chua", "quét gợi ý kho", lo.group(1))
        return
    s_ = lambda v, n=120: short(re.sub(r"\s+", " ", str(v or "")).strip(), n)
    kenh_ok = lambda k: k if k in CFG["kenh"] else "laptop"
    may = [{"kenh": kenh_ok(x.get("kenh")), "ten": s_(x.get("ten")), "so": x.get("so") if isinstance(x.get("so"), int) else None, "gia": s_(x.get("gia"), 40)}
           for x in (kq.get("may") or []) if isinstance(x, dict) and x.get("ten")][:200]
    if cu.get("web_may"):           # đọc kho qua Chrome: danh sách máy do app gom từ bảng kho (đúng số, đúng giá), Claude chỉ gợi ý
        may = cu["web_may"][:300]
    ds = [{"kenh": kenh_ok(x.get("kenh")), "may": s_(x.get("may")), "gia": s_(x.get("gia"), 40), "chu_de": s_(x.get("chu_de"), 160), "ly_do": s_(x.get("ly_do"), 100),
           "mua": x.get("loai") == "mua" or not s_(x.get("may"))}
          for x in (kq.get("goi_y") or []) if isinstance(x, dict) and x.get("chu_de")][:24]
    for x in ds:
        if x["mua"]:
            x["may"] = x["gia"] = ""
    snap = read_json(KHO_SNAP, {}) or {}
    dau = not snap          # lần quét đầu: chưa biết máy nào mới về, coi hết là hàng cũ
    for x in may + [{"ten": y["may"]} for y in ds if y["may"]]:
        k = _goi_y_khoa(x.get("ten"))
        if k and k not in snap:
            snap[k] = 0 if dau else int(now())
    write_json(KHO_SNAP, snap)
    write_json(GOI_Y_FILE, {"luc": now(), "jid": jid, "dang": False, "loi": "", "may": may, "ds": ds, "lan_dau": dau, "web": bool(cu.get("web_may")),
                            "canh": cu.get("web_canh") or ""})
    if may:
        poly_ghi_tt("noi", "quét gợi ý kho")
    log("goi y kho: %d dong may, %d goi y" % (len(may), len(ds)))


# ---- 🌐 Đọc kho qua Chrome (fen 15/11 13h49 "https://app.polystorevn.com/kho-may đọc qua link này là dc mầ", chọn "Đọc link qua
# Chrome đã đăng nhập"): trang kho cần đăng nhập (Mật khẩu + Mã PIN) nên app mở link kho đã lưu (🔗 Link kho) trong Chrome máy shop
# (hồ sơ Chrome iPad), tiện ích Poly TikTok (kho.js) đợi bảng hiện, CHỈ chép cột tên / cấu hình / tình trạng / giá bán (bỏ giá vốn,
# seri, khách, nhân viên…) rồi gửi về POST /api/kho-web (chỉ tiện ích trên chính máy này, đúng mã lượt) và đóng tab. App gom theo dòng máy
# (tên · số máy · giá bán), ghi kho-web.json, rồi 1 lượt Claude (không công cụ) gợi ý chủ đề từ danh sách đó. Chrome chưa đăng nhập:
# tiện ích báo về, tab để nguyên cho fen tự đăng nhập. Chỉ chạy khi fen bấm 🔄 Cập nhật kho / Kiểm lại.
KHO_WEB_F = os.path.join(APP, "kho-web.json")
KHO_WEB = {"tok": None}
APP_MO = time.time()     # lúc mở app: tự cập nhật kho buổi sáng chờ Chrome / tiện ích sẵn sàng sau khi bật máy (fen 24/11)
# fen 24/11 13h45 "kiểm tra app có lỗi gì ko" -> chọn "Sửa kho Polysto": đọc kho qua Chrome lúc được lúc không (23/11 khong-thay,
# 24/11 sáng Chrome chưa gửi về sau 3 phút; bấm lại thì được). Lỗi tạm (hết giờ / không thấy bảng / bảng trống) tự thử lại tối đa
# 2 lần (sau 1 phút, rồi 3 phút) rồi mới báo lỗi; tiện ích báo "đã vào trang kho" + chẩn đoán cấu trúc trang để nhật ký ghi rõ lý do.
# fen 10/12 11h00 "sao kho máy nhảy update quài" -> chọn "Chỉ mở lại trang bị lỗi, tối đa 1 lần" (trước: 2 lần, mỗi lần mở lại cả 2 trang).
KHO_THU_LAI = tuple(int(x) for x in (os.environ.get("POLY_KHO_THU") or "60").split(","))   # máy thử đặt ngắn
KHO_HET = int(os.environ.get("POLY_KHO_HET") or 180)
KHO_LAP = re.compile(r"dell|thinkpad|lenovo|legion|asus|rog|zenbook|vivobook|hp\b|elitebook|probook|omen|victus|msi|acer|predator|macbook|"
                     r"surface|lg gram|gram|razer|laptop|latitude|precision|xps|inspiron|vostro|zbook|yoga|ideapad", re.I)


def _kho_so(v):
    """Giá bán trong ô: CHỈ số đầu tiên (ô có thể có thêm số khác, không lấy); kho ghi theo nghìn ("42.000" = 42 triệu) thì nhân 1000."""
    m = re.search(r"\d[\d.,]*", str(v or ""))
    d = re.sub(r"[^\d]", "", m.group(0)) if m else ""
    if not d or len(d) > 10:
        return None
    n = int(d)
    if 1000 <= n < 1000000:
        n *= 1000
    return n if n >= 100000 else None


def _kho_tien(v):
    if v >= 1000000:            # 12.900.000 → "12,9 triệu", 13.990.000 → "13,99 triệu" (không làm tròn mất số)
        t = ("%.3f" % (v / 1e6)).rstrip("0").rstrip(".").replace(".", ",")
        return t + " triệu"
    return "{:,}".format(v).replace(",", ".") + "đ"


def kho_web_gom(rows, k_mac):
    """rows: [{"ten", "gia", "cau", "tinh", "pin"}] → [{kenh, ten, so, gia, tinh, pin}] gom theo tên + cấu hình (tình trạng / pin khác
    nhau từng máy không tách nhóm: ghi gọn "Like new, 99%" / "pin 88–95%"), giá thấp nhất–cao nhất."""
    nhom = collections.OrderedDict()
    for r in rows:
        cau = r.get("cau") if "cau" in r else r.get("them")
        ten = re.sub(r"\s+", " ", " ".join(x for x in (r.get("ten"), cau) if x)).strip()[:120]
        if not ten:
            continue
        kenh = k_mac if k_mac in ("laptop", "ipad") else ("ipad" if re.search(r"ipad", ten, re.I) else "laptop" if KHO_LAP.search(ten) else "")
        if not kenh:
            continue
        g = nhom.setdefault((kenh, ten.lower()), {"kenh": kenh, "ten": ten, "so": 0, "gia": [], "tinh": [], "pin": []})
        g["so"] += 1
        v = _kho_so(r.get("gia"))
        if v:
            g["gia"].append(v)
        if r.get("tinh") and r["tinh"] not in g["tinh"]:
            g["tinh"].append(r["tinh"])
        mp = re.search(r"(\d{1,3})\s*%", str(r.get("pin") or ""))
        if mp and 0 < int(mp.group(1)) <= 100:
            g["pin"].append(int(mp.group(1)))
    out = []
    for g in nhom.values():
        gs = sorted(set(g["gia"]))
        gia = "" if not gs else _kho_tien(gs[0]) if len(gs) == 1 else "%s–%s" % (_kho_tien(gs[0]).replace(" triệu", ""), _kho_tien(gs[-1]))
        ps = sorted(set(g["pin"]))
        pin = "" if not ps else "pin %d%%" % ps[0] if len(ps) == 1 else "pin %d–%d%%" % (ps[0], ps[-1])
        out.append({"kenh": g["kenh"], "ten": g["ten"], "so": g["so"], "gia": gia, "tinh": short(", ".join(g["tinh"][:3]), 40), "pin": pin})
    return out[:300]


def kho_web_bat(lan=1, tu=False):
    """Bấm Cập nhật kho: mở link kho trong Chrome, chờ tiện ích gửi bảng về. lan > 1: app tự thử lại sau lỗi tạm.
    tu: đợt tự cập nhật buổi sáng (đọc thiếu thì giữ kho cũ)."""
    lk = kho_link_ds()
    ds = []
    if lk["laptop"] and lk["ipad"] and lk["laptop"] != lk["ipad"]:
        ds = [("laptop", lk["laptop"]), ("ipad", lk["ipad"])]
    elif lk["laptop"] or lk["ipad"]:
        ds = [("ca", lk["laptop"] or lk["ipad"])]
    if not ds:
        raise ValueError("Chưa lưu link kho: bấm 🔗 Link kho, dán link trang kho Polysto")
    KHO_WEB.clear()
    KHO_WEB.update(tok=uuid.uuid4().hex[:16], ds=ds, i=0, rows=[], bat=now(), cot=[], lan=lan, vao=False, canh=[], tu=tu)
    try:
        _kho_web_mo()
    except Exception:
        KHO_WEB["tok"] = None
        raise
    cu = read_json(GOI_Y_FILE, {}) or {}
    cu.pop("web_may", None)
    write_json(GOI_Y_FILE, dict(cu, dang=True, jid=None, web=True, bat=now(), loi="",
                                buoc="Đang mở trang kho trên Chrome, đọc bảng máy… (dưới 1 phút)" + (" · thử lại lần %d" % lan if lan > 1 else "")))
    poly_ghi_tt("dang", "đọc web")
    log("kho web: mo %s%s" % (", ".join("%s=%s" % (k, short(u, 70)) for k, u in ds), " (thu lai lan %d)" % lan if lan > 1 else ""))
    return goi_y_doc()


_TI_HS = {"t": 0, "ds": {}}


def chrome_tien_ich_hs():
    """Hồ sơ Chrome nào cài tiện ích Poly TikTok (thư mục tiktok-ext của app) — đọc phần extensions trong Preferences / Secure Preferences
    của từng hồ sơ (chỉ đọc, chỉ xem tiện ích của app). {thư mục hồ sơ: True (đang bật) / False (có nhưng tắt)}. Nhớ 60 giây."""
    if now() - _TI_HS["t"] < 60:
        return _TI_HS["ds"]
    if IS_MAC:
        goc = CFG.get("chrome_user_data") or os.path.expanduser("~/Library/Application Support/Google/Chrome")
    else:
        goc = CFG.get("chrome_user_data") or os.path.join(os.environ.get("LOCALAPPDATA", ""), r"Google\Chrome\User Data")
    ext = os.path.normcase(os.path.normpath(os.path.join(APP, "tiktok-ext")))
    ds = {}
    for h in chrome_ho_so():
        for ten in ("Secure Preferences", "Preferences"):
            st = ((read_json(os.path.join(goc, h["dir"], ten), {}) or {}).get("extensions") or {}).get("settings") or {}
            for v in st.values():
                if isinstance(v, dict) and v.get("path") and (os.path.normcase(os.path.normpath(str(v["path"]))) == ext
                                                              or str(v["path"]).replace("\\", "/").rstrip("/").lower().endswith("/tiktok-ext")):
                    bat = not v.get("disable_reasons") and v.get("state", 1) != 0
                    ds[h["dir"]] = ds.get(h["dir"], False) or bat
    _TI_HS.update(t=now(), ds=ds)
    return ds


def kho_hs():
    """Hồ sơ Chrome đọc kho (fen 15/11 14h35: Chrome tự chọn hồ sơ mở gần nhất thì có khi mở nhầm hồ sơ không có tiện ích / chưa đăng nhập POLY):
    config kho_hs (chọn ở 🔗 Link kho), chưa chọn thì hồ sơ đăng TikTok iPad; cả 2 chưa chọn = None (bắt chọn)."""
    ds = [x["dir"] for x in chrome_ho_so()]
    if CFG.get("kho_hs") and (CFG["kho_hs"] in ds or not ds):
        return CFG["kho_hs"]
    try:                       # chưa chọn: hồ sơ đang bật tiện ích Poly TikTok (fen 14h45 "đọc bằng ai")
        ti = [k for k, bat in chrome_tien_ich_hs().items() if bat]
    except Exception:
        ti = []
    if CFG.get("chrome_profile") in ti or (len(ti) != 1 and CFG.get("chrome_profile") and (CFG["chrome_profile"] in ds or not ds)):
        return CFG["chrome_profile"]
    return ti[0] if ti else None


def _kho_web_mo():
    """Mở trang nhỏ /kho-mo của app trong Chrome trước (tiện ích có bản mới trong thư mục thì tự nạp lại ở đây), rồi trang đó chuyển sang link kho."""
    ch, hs = tim_chrome(), kho_hs()
    if not ch:
        raise ValueError("Không thấy Chrome trên máy. Mở Kiểm máy > Đăng TikTok, dán đường dẫn chrome.exe.")
    if not hs:
        raise ValueError("CHON_HS|Chọn hồ sơ Chrome đã đăng nhập POLY (🔗 Link kho → Hồ sơ Chrome) rồi bấm Cập nhật kho lại")
    url = "http://127.0.0.1:%d/kho-mo?tok=%s" % (CFG["port"], KHO_WEB["tok"])
    if IS_MAC:
        return mac_mo_chrome(ch, url, hs)
    subprocess.Popen([ch, "--profile-directory=" + hs, url], creationflags=CREATE_NO_WINDOW if IS_WIN else 0)


def kho_mo_trang(tok):
    if not KHO_WEB.get("tok") or tok != KHO_WEB["tok"]:
        return "<!doctype html><meta charset=utf-8><p style='font:15px system-ui;padding:30px'>Lượt đọc kho này hết hạn. Trong app bấm lại 🔄 Cập nhật kho.</p>"
    k, u = KHO_WEB["ds"][KHO_WEB["i"]]
    u = u.split("#")[0] + "#poly_kho=%s&k=%s" % (KHO_WEB["tok"], k)
    return """<!doctype html><meta charset="utf-8"><title>Poly · mở kho</title>
<body style="font:15px system-ui;padding:30px;background:#111;color:#eee"><p id="t">Poly Dựng Bài đang mở trang kho Polysto (chỉ đọc tên máy + giá bán)…</p>
<script>
const U = %s, TOK = %s; let nap = false;
addEventListener('message', e => { if (e.source === window && e.data && e.data.polyTiktokNap) nap = true; });
setTimeout(() => {
  if (!document.documentElement.dataset.polyTiktok) {
    document.getElementById('t').textContent = 'Chrome này chưa có tiện ích Poly TikTok nên chưa đọc được kho. Mở Chrome hồ sơ đăng TikTok iPad (đã cài tiện ích) rồi bấm lại Cập nhật kho.';
    fetch('/api/kho-web', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ tok: TOK, tt: 'chua-tien-ich' }) });
    return;
  }
  setTimeout(() => location.replace(U), nap ? 2500 : 200);
}, 1500);
</script>""" % (json.dumps(u), json.dumps(KHO_WEB["tok"]))


def kho_web_nhan(data):
    """POST /api/kho-web (tiện ích): {tok, k, tt: "ok" | "dang-nhap" | "khong-thay", cot, chon, rows: [{ten, gia, them}], trang}."""
    if not KHO_WEB.get("tok") or data.get("tok") != KHO_WEB["tok"]:
        raise ValueError("Mã đọc kho hết hạn: trong app bấm lại 🔄 Cập nhật kho")
    cot = [short(str(x), 40) for x in (data.get("cot") or [])][:30]
    tt = data.get("tt")
    if tt == "vao":            # tiện ích báo đã vào trang kho (0.13.3): nhật ký biết lỗi nằm ở Chrome hay ở trang
        KHO_WEB["vao"] = True
        log("kho web: tien ich da vao trang kho (%s)" % short(str(data.get("url") or ""), 60))
        return {"ok": True, "dong": False}
    if data.get("ct"):
        log("kho web: chan doan %s" % short(json.dumps(data.get("ct"), ensure_ascii=False), 400))
    if tt == "khong-thay" and _kho_web_thu_lai("không thấy bảng máy"):
        return {"ok": True, "dong": True}
    if tt != "ok":
        KHO_WEB["tok"] = None
        ly = ("Chrome chưa đăng nhập POLY: fen đăng nhập ở tab Polysto vừa mở trên Chrome (hồ sơ Chrome iPad) rồi bấm 🔄 Cập nhật kho lại"
              if tt == "dang-nhap" else
              ("Chrome hồ sơ «%s» chưa chạy tiện ích Poly TikTok trên trang app nên chưa đọc được kho: %s" % (
                  next((x["ten"] for x in chrome_ho_so() if x["dir"] == kho_hs()), kho_hs() or "?"),
                  ("tiện ích có ở hồ sơ " + ", ".join("«%s»%s" % (next((x["ten"] for x in chrome_ho_so() if x["dir"] == k), k), "" if b else " (đang tắt)")
                                                    for k, b in chrome_tien_ich_hs().items()) + ": chọn hồ sơ đó ở 🔗 Link kho (hoặc bấm ↻ tải lại tiện ích ở chrome://extensions)")
                  if chrome_tien_ich_hs() else "chưa thấy hồ sơ Chrome nào cài tiện ích (chrome://extensions → Tải tiện ích đã giải nén → thư mục tiktok-ext của app)"))
              if tt == "chua-tien-ich" else
              "Không thấy bảng máy trên trang kho (cột thấy: %s). Kiểm link kho đúng trang danh sách máy" % (", ".join(cot) or "không có"))
        cu = read_json(GOI_Y_FILE, {}) or {}
        cu.update(dang=False, loi=ly, loi_t=now(), buoc="")
        write_json(GOI_Y_FILE, cu)
        poly_ghi_tt("chua" if tt == "dang-nhap" else "loi", "đọc web", ly)
        log("kho web: %s (cot: %s)" % (tt, ", ".join(cot)))
        return {"ok": True, "dong": tt != "dang-nhap"}
    rows = [{"ten": short(str(r.get("ten") or ""), 120), "gia": short(str(r.get("gia") or ""), 30), "them": short(str(r.get("them") or ""), 80),
             "tt": short(str(r.get("tt") or ""), 30), **({"cau": short(str(r.get("cau") or ""), 80), "tinh": short(str(r.get("tinh") or ""), 30),
                                                          "pin": short(str(r.get("pin") or ""), 20)} if "cau" in r else {})}
            for r in (data.get("rows") or [])[:3000] if isinstance(r, dict)]
    tts = collections.Counter(r["tt"] for r in rows if r["tt"])
    if tts:
        log("kho web: trang thai %s" % ", ".join("%s=%d" % kv for kv in tts.most_common(8)))
    k = KHO_WEB["ds"][KHO_WEB["i"]][0]
    log("kho web: nhan %s %d dong (%s trang, cot: %s; chon: %s)" % (k, len(rows), data.get("trang") or 1, ", ".join(cot), json.dumps(data.get("chon") or {}, ensure_ascii=False)))
    tong = [x for x in (data.get("tong") or []) if isinstance(x, dict)][:6]
    log("kho web: %s doc trong %ss, keo xuong %s lan, trang %s, so may trang ghi: %s" % (
        k, data.get("giay", "?"), data.get("cuon", "?"), data.get("an") or "?",
        ", ".join("%s=%s" % (short(str(x.get("kieu")), 20), x.get("so")) for x in tong) or "khong thay"))
    # fen 10/12 "kho máy nhảy": có hôm đọc lúc bảng chưa tải hết, chỉ được mấy dòng đầu (9 laptop / 14 iPad thay vì 21 / 23).
    # Đọc thiếu = tụt dưới 60% lần trước (lần trước >= 6 máy): mở lại đúng trang đó 1 lần; vẫn thiếu thì đợt tự cập nhật sáng giữ kho cũ
    # của kênh đó, fen bấm 🔄 Cập nhật kho thì lấy số mới; cả 2 đều báo. Số máy trang ghi (tong) mới chỉ ghi nhật ký (chưa rõ trang ghi
    # theo loại máy hay cả kho).
    cu_ds, cu_so = _kho_web_cu(k)
    thieu = "lần trước %d máy" % cu_so if cu_so >= 6 and len(rows) < 0.6 * cu_so else ""
    ten_k = CFG["kenh"].get(k, {}).get("ten", k) if k != "ca" else "kho"
    if thieu and _kho_web_thu_lai("đọc thiếu trang %s (%d máy, %s)" % (k, len(rows), thieu)):
        return {"ok": True, "dong": True}
    if thieu and cu_ds and KHO_WEB.get("tu"):
        KHO_WEB["rows"] += cu_ds
        KHO_WEB.setdefault("canh", []).append("Kho %s đọc về %d máy, ít hơn hẳn %s nên giữ kho cũ; bấm 🔄 Cập nhật kho để đọc lại" % (ten_k, len(rows), thieu))
        log("kho web: doc thieu %s %d may (%s) -> giu kho cu %d may" % (k, len(rows), thieu, cu_so))
    else:
        if thieu:
            KHO_WEB.setdefault("canh", []).append("Kho %s chỉ đọc được %d máy, ít hơn hẳn %s: kiểm trang kho Polysto" % (ten_k, len(rows), thieu))
            log("kho web: doc thieu %s %d may (%s) -> fen bam nen lay so moi" % (k, len(rows), thieu))
        KHO_WEB["rows"] += kho_web_gom(rows, k)
    KHO_WEB["cot"] = cot
    KHO_WEB["i"] += 1
    if KHO_WEB["i"] < len(KHO_WEB["ds"]):
        _kho_web_mo()
        return {"ok": True, "dong": True}
    may = KHO_WEB["rows"]
    if not may and _kho_web_thu_lai("bảng kho trống"):
        return {"ok": True, "dong": True}
    KHO_WEB["tok"] = None
    if not may:
        cu = read_json(GOI_Y_FILE, {}) or {}
        cu.update(dang=False, loi="Đọc được trang kho nhưng không ra dòng máy nào (cột: %s)" % (", ".join(cot) or "?"), loi_t=now(), buoc="")
        write_json(GOI_Y_FILE, cu)
        poly_ghi_tt("loi", "đọc web", "bảng kho trống")
        return {"ok": True, "dong": True}
    write_json(KHO_WEB_F, {"luc": now(), "may": may, "cot": cot})
    so_kho_ghi()
    poly_ghi_tt("noi", "đọc web", "%d dòng máy" % len(may))
    threading.Thread(target=_kho_web_goi_y, args=(may,), daemon=True).start()
    return {"ok": True, "dong": True}


def kho_web_ds(kenh=None, n=150):
    d = read_json(KHO_WEB_F, {}) or {}
    ds = [x for x in d.get("may") or [] if not kenh or x.get("kenh") == kenh]
    return d.get("luc"), "\n".join("- %s · %s máy%s%s" % (x["ten"], x.get("so") or 1, " · " + x["gia"] if x.get("gia") else "",
                                                           "".join(" · " + x[k] for k in ("tinh", "pin") if x.get(k))) for x in ds[:n])


def kho_web_tiep(lan):
    """Thử lại (fen 10/12): chỉ mở lại trang đang lỗi (giữ các trang đã đọc xong); đọc hết trang mà bảng trống thì đọc lại từ đầu."""
    if not KHO_WEB.get("ds"):
        return kho_web_bat(lan)
    if KHO_WEB.get("i", 0) >= len(KHO_WEB["ds"]):
        KHO_WEB.update(i=0, rows=[])
    KHO_WEB.update(tok=uuid.uuid4().hex[:16], bat=now(), lan=lan, vao=False)
    try:
        _kho_web_mo()
    except Exception:
        KHO_WEB["tok"] = None
        raise
    k = KHO_WEB["ds"][KHO_WEB["i"]][0]
    cu = read_json(GOI_Y_FILE, {}) or {}
    cu.pop("web_may", None)
    write_json(GOI_Y_FILE, dict(cu, dang=True, jid=None, web=True, bat=now(), loi="",
                                buoc="Đang mở lại trang kho %s trên Chrome… · thử lại lần %d" % (CFG["kenh"].get(k, {}).get("ten", k) if k != "ca" else "", lan)))
    log("kho web: mo lai trang %s (thu lai lan %d)" % (k, lan))
    return goi_y_doc()


def _kho_web_cu(k):
    """Kho đã lưu lần trước của kênh k ("ca" = cả 2 kênh): (dòng máy đã gom, tổng số máy)."""
    ds = [x for x in ((read_json(KHO_WEB_F, {}) or {}).get("may") or []) if k == "ca" or x.get("kenh") == k]
    return ds, sum(int(x.get("so") or 1) for x in ds)


def _kho_web_goi_y(may):
    try:
        cu = read_json(GOI_Y_FILE, {}) or {}
        write_json(GOI_Y_FILE, dict(cu, web_may=may, web_canh="; ".join(KHO_WEB.get("canh") or []),
                                    buoc="Đã đọc %d dòng máy, Claude đang gợi ý chủ đề… (1–2 phút)" % len(may)))
        goi_y_quet(web=True)
    except Exception as e:
        cu = read_json(GOI_Y_FILE, {}) or {}
        cu.update(dang=False, loi=short("Đã đọc kho nhưng chưa gợi ý được: %s" % e, 200), loi_t=now(), buoc="")
        write_json(GOI_Y_FILE, cu)


def _kho_web_thu_lai(ly):
    """Lỗi tạm khi đọc kho qua Chrome: còn lượt thì hẹn tự mở lại trang kho (giữ trạng thái "đang cập nhật"), trả True."""
    lan = KHO_WEB.get("lan") or 1
    if lan > len(KHO_THU_LAI):
        return False
    cho = KHO_THU_LAI[lan - 1]
    KHO_WEB["tok"] = None
    cu = read_json(GOI_Y_FILE, {}) or {}
    cu.update(dang=True, web=True, jid=None, bat=now() + cho, loi="",
              buoc="Chrome chưa đọc được kho (%s), %d %s nữa app tự thử lại (lần %d)…" % (ly, cho // 60 or cho, "phút" if cho >= 60 else "giây", lan + 1))
    write_json(GOI_Y_FILE, cu)
    log("kho web: %s -> thu lai lan %d sau %ds" % (ly, lan + 1, cho))

    def lai():
        d = read_json(GOI_Y_FILE, {}) or {}
        if not d.get("dang") or not d.get("web") or KHO_WEB.get("tok"):      # fen đã bấm lại / đã có lượt khác
            return
        try:
            kho_web_tiep(lan + 1)
        except Exception as e:
            d.update(dang=False, loi=short("Thử lại đọc kho chưa được: %s" % str(e).split("|")[-1], 200), loi_t=now(), buoc="")
            write_json(GOI_Y_FILE, d)
            poly_ghi_tt("loi", "đọc web", d["loi"])
            log("kho web: thu lai loi: %s" % e)
    t = threading.Timer(cho, lai)
    t.daemon = True
    t.start()
    return True


def kho_web_het_gio():
    """Đang chờ Chrome mà quá 3 phút không thấy gửi về: báo lỗi (tiện ích chưa nạp bản mới, Chrome không mở, trang treo)."""
    cu = read_json(GOI_Y_FILE, {}) or {}
    if cu.get("dang") and cu.get("web") and not cu.get("jid") and not cu.get("web_may") and now() - (cu.get("bat") or 0) > KHO_HET:
        if KHO_WEB.get("tok") and _kho_web_thu_lai("hết 3 phút chưa gửi về, tiện ích %s vào trang kho" % ("đã" if KHO_WEB.get("vao") else "chưa")):
            return
        KHO_WEB["tok"] = None
        ly = ("Chrome chưa gửi kho về sau 3 phút: kiểm Chrome có mở trang kho không, đã đăng nhập POLY chưa; tiện ích Poly TikTok "
              "tự nạp bản mới khi mở trang app trong Chrome")
        cu.update(dang=False, loi=ly, loi_t=now(), buoc="")
        write_json(GOI_Y_FILE, cu)
        poly_ghi_tt("loi", "đọc web", ly)


GOI_Y_WEB_LENH = """GỢI Ý BÀI TỪ HÀNG TRONG KHO POLYSTO (kho app vừa đọc từ trang web Polysto lúc %(luc)s). KHÔNG dùng công cụ nào: chỉ dựa trên danh sách dưới. Hôm nay %(ngay)s.

Máy còn trong kho kênh Laptop (tên · số máy · giá bán):
%(laptop)s

Máy còn trong kho kênh iPad (tên · số máy · giá bán):
%(ipad)s

Bài shop đã làm 45 ngày qua (tránh trùng chủ đề / trùng máy):
%(bai)s

Gợi ý 8–14 bài: ưu tiên dòng máy nhiều hàng, giá tốt, CHƯA có bài 45 ngày qua. Mỗi gợi ý: kênh (laptop / ipad), máy (đúng tên trong danh sách, có thể rút gọn), giá (đúng như danh sách), chủ đề bài 1 câu kiểu chủ đề fen hay gõ (vd "Dell 7420 i7: laptop văn phòng bền nhất tầm 13 triệu?", "iPad Air 5 hay Air 4 cho sinh viên?"), lý do ngắn (vd "6 máy, chưa có bài"). KHÔNG ghi seri, giá vốn, tên khách.
%(mua)s

Câu trả lời cuối cùng: đúng 1 dòng bắt đầu bằng GOI_Y_JSON rồi 1 khoảng trắng rồi JSON 1 dòng:
{"goi_y": [{"kenh": "laptop", "may": "...", "gia": "...", "chu_de": "...", "ly_do": "..."}, {"kenh": "ipad", "may": "", "gia": "", "chu_de": "...", "ly_do": "...", "loai": "mua"}]}"""


def goi_y_quet(web=False, tu=False):
    """Bấm 🔄 Cập nhật kho. Cách đọc kho (fen 15/11 13h49): mặc định "web" = mở link kho trong Chrome (kho_web_bat), xong mới gọi lại
    với web=True để Claude gợi ý từ danh sách; "poly" (config kho_cach) = Claude đọc qua connector POLY như cũ."""
    if not web and (CFG.get("kho_cach") or "web") == "web":
        cu = read_json(GOI_Y_FILE, {}) or {}
        if cu.get("dang") and cu.get("web") and now() - (cu.get("bat") or 0) < 180:
            return goi_y_doc()
        return kho_web_bat(tu=tu)
    cu = read_json(GOI_Y_FILE, {}) or {}
    if not web and cu.get("dang") and cu.get("jid"):
        goi_y_xong(cu["jid"])
        cu = read_json(GOI_Y_FILE, {}) or {}
        if cu.get("dang") and now() - (cu.get("bat") or 0) < 900:
            return goi_y_doc()
    if not resolve_claude():
        raise ValueError("Không tìm thấy Claude Code trên máy. Bấm Kiểm lại ở góc trên.")
    if HAN_MUC.get("het"):
        raise ValueError("Đang hết hạn mức Claude, mở lại %s" % (han_muc_gio() or "sau"))
    bai = []
    for jid in (sorted(os.listdir(JOBS), reverse=True)[:400] if os.path.isdir(JOBS) else []):
        j = job_nho(jid)
        if not j or j.get("loai") in VIEC_AN or j.get("an") or (j.get("created") or 0) < now() - 45 * 86400:
            continue
        bai.append("- [%s] %s" % (CFG["kenh"].get(j.get("kenh"), {}).get("ten", j.get("kenh") or ""), ten_hien(j)[0]))
    jid = "0goi-" + time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:4]
    os.makedirs(job_dir(jid), exist_ok=True)
    lk = kho_link_ds()
    link = "\n".join("- Link kho %s fen lưu: %s" % (CFG["kenh"].get(k, {}).get("ten", k), v) for k, v in lk.items() if v)
    link = ("LINK KHO FEN LƯU (trang web Polysto cần đăng nhập, KHÔNG mở được: chỉ đọc tham số lọc trong link nếu có, vd loại máy / "
            "trạng thái / từ khoá, rồi gọi tim_may theo đúng phạm vi đó; link không có tham số = cả kho kênh đó, quét theo hãng như trên):\n"
            + link) if link else ""
    prompt = GOI_Y_LENH % {"ngay": time.strftime("%d/%m/%Y"), "laptop": KHO_HANG["laptop"], "ipad": KHO_HANG["ipad"], "bai": "\n".join(bai[:150]) or "(chưa có)",
                           "link": link, "mua": GOI_Y_MUA}
    if web:
        luc, lap = kho_web_ds("laptop")
        _, ipad = kho_web_ds("ipad")
        prompt = GOI_Y_WEB_LENH % {"ngay": time.strftime("%d/%m/%Y"), "luc": time.strftime("%H:%M %d/%m", time.localtime(luc or now())),
                                   "laptop": lap or "(không có)", "ipad": ipad or "(không có)", "bai": "\n".join(bai[:150]) or "(chưa có)", "mua": GOI_Y_MUA}
    job = {"id": jid, "kenh": "laptop", "loai": "goi-y", "tieu_de": "Gợi ý bài từ kho", "brief": "", "created": now(), "status": "moi", "runs": []}
    with LOCK:
        save_job(job)
        start_run(job, prompt, "goi-y", None, "Gợi ý từ kho", model=model_viec("model_goi_y") or "sonnet")
    write_json(GOI_Y_FILE, dict(cu, dang=True, jid=jid, bat=now(), loi="", web=bool(web)))
    log("goi y kho: quet %s%s" % (jid, " (tu web)" if web else ""))
    return goi_y_doc()


def kho_link_ds():
    """Link kho Polysto fen lưu cho từng kênh (fen 15/11 13h41 "kho cho nhập link vô lưu lại rồi có nút update mình bấm mới truy cập kho")."""
    lk = CFG.get("kho_link") if isinstance(CFG.get("kho_link"), dict) else {}
    return {k: str(lk.get(k) if k in lk else (KHO_LINK if k == "laptop" else "") or "") for k in ("laptop", "ipad")}


def goi_y_cai(data):
    """POST /api/goi-y: {quet: true} cập nhật kho ngay (chỉ khi fen bấm); {link: {laptop, ipad}} lưu link kho từng kênh."""
    if isinstance(data.get("link"), dict):
        lk = {}
        for k in ("laptop", "ipad"):
            v = re.sub(r"\s+", "", str(data["link"].get(k) or ""))[:500]
            if v and not re.match(r"https://([\w-]+\.)*polystorevn\.com(/|$)", v):
                raise ValueError("Link kho %s phải là link Polysto (https://app.polystorevn.com/…)" % CFG["kenh"].get(k, {}).get("ten", k))
            lk[k] = v
        save_cfg_keys({"kho_link": lk})
        log("kho link luu: %s" % ", ".join("%s=%s" % (k, short(v, 80)) for k, v in lk.items()))
    if "hs" in data:            # hồ sơ Chrome đọc kho
        hs = str(data.get("hs") or "")
        if hs and hs not in [x["dir"] for x in chrome_ho_so()]:
            raise ValueError("Không thấy hồ sơ Chrome này")
        save_cfg_keys({"kho_hs": hs})
    if "tu_sang" in data:       # 🌅 mỗi sáng tự cập nhật kho
        save_cfg_keys({"kho_tu_sang": bool(data["tu_sang"])})
    if data.get("cach") in ("web", "poly"):        # cách đọc kho: web = Chrome đã đăng nhập mở link kho (mặc định, fen 15/11 13h49); poly = connector POLY
        save_cfg_keys({"kho_cach": data["cach"]})
    if data.get("quet"):
        return goi_y_quet()
    return goi_y_doc()


GOI_Y_TU = os.path.join(APP, "goi-y-tu.json")
KHO_TU_GIO = 8          # mỗi sáng 8h


def goi_y_tu_sang():
    """🌅 Mỗi sáng tự cập nhật kho (fen 16/11 11h45 "ngày nào cũng có gợi ý", chọn "Mỗi sáng tự cập nhật kho"; trước đó 15/11 13h41 chỉ
    đọc kho khi fen bấm): từ 8h, hôm nay chưa cập nhật lần nào (fen bấm hoặc tự) thì cập nhật 1 lần như bấm 🔄 Cập nhật kho; máy shop mở
    app sau 8h thì cập nhật lúc mở (chờ 4 phút sau khi mở app). Mỗi ngày 1 lượt; lỗi tạm thì lượt đó tự thử lại 2 lần (24/11).
    Tắt ở 🔗 Link kho (config kho_tu_sang)."""
    if CFG.get("kho_tu_sang") is False:
        return False
    if time.time() - APP_MO < 240:      # vừa bật máy / mở app: chờ Chrome + tiện ích sẵn sàng (24/11 sáng mở ngay thì Chrome không gửi về)
        return False
    t = time.localtime()
    if t.tm_hour < KHO_TU_GIO:
        return False
    hom = time.strftime("%Y-%m-%d", t)
    tu = read_json(GOI_Y_TU, {}) or {}
    if tu.get("ngay") == hom:
        return False
    moc = time.mktime(time.strptime(hom + " %02d:00" % KHO_TU_GIO, "%Y-%m-%d %H:%M"))
    d = read_json(GOI_Y_FILE, {}) or {}
    if (d.get("luc") or 0) >= moc or d.get("dang"):       # hôm nay đã cập nhật / đang cập nhật
        return False
    write_json(GOI_Y_TU, {"ngay": hom, "luc": now()})
    try:
        goi_y_quet(tu=True)
        log("goi y kho: tu cap nhat sang %s" % hom)
    except Exception as e:
        log("goi y kho: tu cap nhat sang loi: %s" % e)
        cu = read_json(GOI_Y_FILE, {}) or {}
        cu.update(loi=short("Tự cập nhật sáng nay chưa được: %s" % str(e).split("|")[-1], 200), loi_t=now())
        write_json(GOI_Y_FILE, cu)
    return True


def goi_y_lich():
    """Mỗi phút: lượt quét đang chạy xong thì đọc kết quả; từ 8h sáng tự cập nhật kho 1 lần / ngày (goi_y_tu_sang)."""
    time.sleep(90)
    while True:
        try:
            d = read_json(GOI_Y_FILE, {}) or {}
            if d.get("dang") and d.get("jid"):
                goi_y_xong(d["jid"])
            kho_web_het_gio()          # không ai mở app cũng biết hết giờ -> tự thử lại / báo lỗi (24/11)
            goi_y_tu_sang()
        except Exception:
            log("goi y kho lich loi: " + traceback.format_exc())
        time.sleep(60)


def viet_brief(data):
    """Nút "Viết brief" ở form Bài mới: 1 lượt Claude viết brief từng slide từ chủ đề fen gõ (dò trùng bài cũ).
    Tạo 1 việc ẩn (loai=brief, không hiện ở danh sách bài); xong thì app đổ brief vào ô Brief cho fen sửa."""
    kenh = data.get("kenh") if data.get("kenh") in CFG["kenh"] else "laptop"
    chu_de = (data.get("chu_de") or "").strip()
    if len(chu_de) < 3:
        raise ValueError("Gõ chủ đề bài trước (vd: iPad cho sinh viên y)")
    if not resolve_claude():
        raise ValueError("Không tìm thấy Claude Code trên máy. Bấm Kiểm lại ở góc trên.")
    jid = time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:4]
    d = job_dir(jid)
    os.makedirs(d, exist_ok=True)
    k = CFG["kenh"].get(kenh, {})
    out = os.path.join(d, "brief-viet.txt")
    # 30/10 fen "nhận biết nội dung text gõ": cho Claude biết brief trong ô là của ai, viết cho chủ đề nào,
    # để chủ đề mới (vd "tìm chủ đề hot mẹo ipad") không bị kẹt lại bài cũ trong ô
    bcu = (data.get("brief") or "").strip()
    cd_cu = (data.get("chu_de_cu") or "").strip()
    if not bcu:
        nguon = "ô Brief trống"
    elif data.get("brief_cua") == "claude":
        nguon = 'Claude viết lần trước cho chủ đề "%s"%s' % (short(cd_cu, 120) or "?", ", fen có sửa thêm" if data.get("fen_sua") else ", fen chưa sửa")
    elif data.get("brief_cua") == "fen":
        nguon = "fen tự gõ / dán"
    else:
        nguon = "không rõ ai viết"
    prompt = fill(read_prompt("viet-brief.txt"), {
        "kenh_ten": "%s (%s)" % (k.get("ten", kenh), k.get("handle", "")),
        "chu_de": chu_de, "ngay": (data.get("ngay_dang") or "").strip() or "(chưa có)",
        "hom_nay": time.strftime("%d/%m/%Y"), "nguon_brief": nguon, "chu_de_cu": short(cd_cu, 120) or "(không có)",
        "ghi_chu": (data.get("ghi_chu") or "").strip() or "(không)",
        "brief_cu": bcu or "(trống)",
        "thu_muc_kenh": (CFG["thu_muc_bai"].get(kenh, "") or "").replace("\\", "/"),
        "do_trung": do_trung_cho(kenh, (data.get("_khach") or {}).get("id") if isinstance(data.get("_khach"), dict) else None),
        "kho": kho_khoi(data.get("kho"), kenh),
        "theme": theme_mo_ta(data.get("theme_canva")),
        "out": out.replace("\\", "/"),
    }) + nhac_so_kho()
    job = {"id": jid, "kenh": kenh, "loai": "brief", "brief": "", "ten_bai": "", "tieu_de": "Viết brief: " + short(chu_de, 60),
           **({"khach": {"id": data["_khach"].get("id"), "ten": data["_khach"].get("ten")}} if isinstance(data.get("_khach"), dict) else {}),
           "chu_de": chu_de, "ngay_dang": "", "ghi_chu": "", "created": now(), "status": "moi", "runs": []}
    with LOCK:
        save_job(job)
        try:
            start_run(job, prompt, "brief", None, "Viết brief")
        except Exception as e:
            job["status"], job["loi_chay"] = "loi", str(e)
            save_job(job)
            raise ValueError(str(e))
    return {"id": jid}


# Kho Polysto qua connector POLY của tài khoản Claude (fen 9/11 "thêm chỗ nhập link kho để lấy thông tin máy",
# "chỉ lấy thông tin máy và giá làm bài"): chỉ cho 2 công cụ ĐỌC (tìm máy, số liệu 1 máy). Công cụ khác của POLY
# (khách, đăng bài, ghi kết quả) không có trong --allowedTools nên lượt chạy không gọi được.
POLY_DOC = ["mcp__claude_ai_POLY__tim_may", "mcp__claude_ai_POLY__du_lieu_may",
            "mcp__claude_ai_POLY__anh_may"]     # anh_may: ảnh máy thật theo seri, khi POLY có công cụ này (fen 11/11)
KHO_LINK = "https://app.polystorevn.com/kho-may"
KHO_HANG = {"laptop": "Dell, ThinkPad, Lenovo, Legion, Asus, ROG, HP, MSI, Acer, MacBook, Surface, LG gram, Razer",
            "ipad": "iPad Pro, iPad Air, iPad mini, iPad Gen"}


def kho_khoi(kho, kenh):
    """Đoạn lệnh "KHO POLYSTO" cho Viết brief / chat sửa brief: fen dán link kho / seri ở ô Kho thì lấy máy + giá thật."""
    kho = re.sub(r"\s+", " ", str(kho or "")).strip()[:1500]
    dau = ('KHO POLYSTO: fen dán ở ô Kho: "%s" = fen muốn lấy máy thật đang có trong kho kèm giá bán để làm bài '
           '(fen 09/11: chỉ lấy thông tin máy và giá).' % kho) if kho else \
          "KHO POLYSTO: ô Kho trống. Chỉ đọc kho khi chủ đề / tin của fen nhắc kho, seri hay link kho Polysto."
    return dau + """
Cách đọc kho: connector POLY của tài khoản Claude, CHỈ 2 công cụ đọc: mcp__claude_ai_POLY__tim_may (tu_khoa = tên hoặc seri; chỉ máy còn hàng) và mcp__claude_ai_POLY__du_lieu_may (seri = số liệu 1 máy: tên, cấu hình, pin, ngoại hình, bảo hành, giá bán). Công cụ POLY nạp nền sau khi phiên mở (có khi 10–20 giây): ToolSearch "POLY" chưa thấy thì PHẢI chờ 5 giây bằng python -c "import time; time.sleep(5)" rồi ToolSearch lại, đủ 4 lần mới được coi là không đọc được.
- Có seri (gõ thẳng, hoặc trong link kiểu kho-anh?q=SERI): du_lieu_may từng seri.
- Link cả kho (%s) hay chỉ nói "kho": tim_may lần lượt theo hãng / dòng của kênh (%s), gom các dòng "Máy …" còn hàng, chọn máy hợp chủ đề, rồi du_lieu_may từng máy chọn.
- Brief chỉ dùng số có trong du_lieu_may; giá bán ghi đúng số kho (vd 38.800.000đ hoặc 38,8 triệu), không làm tròn khác đi. Không ghi seri, không lấy giá vốn, tên khách / nhân viên; không dùng công cụ POLY nào khác (không ghi, không sửa, không đăng gì trong Polysto).
- Không đọc được kho: không bịa máy, không đổi máy trong brief; câu trả lời cuối nói "Chưa đọc được kho (Claude trên máy này chưa nạp được POLY), fen thử lại sau ít phút"."""  % (
        KHO_LINK, KHO_HANG.get(kenh) or KHO_HANG["laptop"]) + kho_web_khoi(kenh)


def kho_web_khoi(kenh):
    """Danh sách kho app đọc từ trang web (🔄 Cập nhật kho qua Chrome) cho Viết brief: nguồn chính khi POLY chưa nối."""
    luc, ds = kho_web_ds(kenh)
    if not ds or not luc or now() - luc > 14 * 86400:
        return ""
    return ("\nKHO ĐỌC TỪ TRANG WEB POLYSTO (app chép lúc %s, chỉ tên máy · số máy · giá bán) kênh này:\n%s\n"
            "Danh sách này là nguồn chính: chọn máy hợp chủ đề / ô Kho từ đây, giá bán ghi đúng như danh sách. POLY có thì dùng thêm để lấy "
            "cấu hình chi tiết; POLY không có thì KHÔNG báo \"chưa đọc được kho\", dùng danh sách này." % (
                time.strftime("%H:%M %d/%m", time.localtime(luc)), ds))


def _anh_chat_cu(kenh, ls):
    """Ảnh fen gửi ở các tin chat trước: {thời điểm gửi (giây): [ảnh]} của việc chat cùng kênh, cùng tin, tạo ngay sau lúc gửi.
    1 lượt quét thư mục jobs cho cả lịch sử. Không cần dấu n_anh (nháp lưu trước 9/11 không có)."""
    ts = []
    for x in ls:
        try:
            t = float(x.get("t") or 0) / 1000.0
        except (TypeError, ValueError):
            t = 0
        if t > 0 and not x.get("ai"):
            ts.append(t)
    if not ts or not os.path.isdir(JOBS):
        return {}
    moc, viec = min(ts), {}
    for jid in sorted(os.listdir(JOBS), reverse=True)[:400]:
        j = read_json(os.path.join(JOBS, jid, "job.json"))
        if not j:
            continue
        c = j.get("created") or 0
        if c < moc - 120:
            break
        if j.get("chat") and j.get("kenh") == kenh and j.get("anh"):
            viec.setdefault(j.get("tieu_de") or "", []).append((c, j.get("anh")))
    out = {}
    for x in ls:
        if x.get("ai"):
            continue
        try:
            t = float(x.get("t") or 0) / 1000.0
        except (TypeError, ValueError):
            continue
        td = "Chat brief: " + short(str(x.get("text") or "").strip() or "(ảnh)", 60)
        for c, anh in viec.get(td, []):
            if t - 120 <= c <= t + 600:
                out[t] = [a for a in anh if isinstance(a, str) and os.path.isfile(a)]
                break
    return out


def _chep_anh(goc, d, da_co=0):
    """Chép ảnh tin trước vào <d>/anh-tin-truoc để lượt chat mới Read được (thư mục việc cũ không được đọc)."""
    out = []
    for a in goc[: max(0, 12 - da_co)]:
        dst = os.path.join(d, "anh-tin-truoc", "%02d-%s" % (da_co + len(out) + 1, os.path.basename(a)))
        try:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(a, dst)
            out.append(dst)
        except OSError:
            pass
    return out


def chat_brief(data):
    """Ô chat dưới Brief (fen 29/10 17h23 "có thêm phần chat sửa idea"): 1 lượt Claude ngắn sửa brief theo tin fen gõ.
    Việc ẩn loai=brief (như Viết brief): sửa thì ghi brief-viet.txt, chỉ hỏi / góp ý thì không ghi, câu trả lời ở final."""
    kenh = data.get("kenh") if data.get("kenh") in CFG["kenh"] else "laptop"
    tin = (data.get("tin") or "").strip()
    if len(tin) < 2 and not data.get("anh"):
        raise ValueError("Gõ tin nhắn trước đã")
    if not resolve_claude():
        raise ValueError("Không tìm thấy Claude Code trên máy. Bấm Kiểm lại ở góc trên.")
    jid = time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:4]
    d = job_dir(jid)
    os.makedirs(d, exist_ok=True)
    k = CFG["kenh"].get(kenh, {})
    ls, n_cu = [], 0
    # fen 9/11 "ghi nhớ trò chuyện để làm cho đúng": 20 tin trước (trước 8); tin fen giữ gần đủ chữ (yêu cầu nằm ở đó),
    # tin Claude rút gọn (giờ trả lời 1 câu)
    ds = [x for x in (data.get("lich_su") or [])[-20:] if isinstance(x, dict)]
    try:
        anh_cu = _anh_chat_cu(kenh, ds)
    except Exception as e:      # dò ảnh tin trước lỗi thì vẫn chạy lượt chat
        log("do anh tin truoc loi: %s" % e)
        anh_cu = {}
    for x in ds:
        if (x.get("text") or "").strip():
            dong = ("Claude: " if x.get("ai") else "Fen: ") + short(str(x.get("text")).replace("\n", " "), 300 if x.get("ai") else 1500)
            # fen 9/11 "lấy máy phù hợp trong list mình gửi": ảnh gửi ở tin trước, lượt sau không thấy (thư mục việc cũ
            # không được đọc) nên Claude đi lục Downloads / Telegram. Chép ảnh tin trước vào việc này, ghi đường dẫn sau tin.
            try:
                t = float(x.get("t") or 0) / 1000.0
            except (TypeError, ValueError):
                t = 0
            if not x.get("ai") and anh_cu.get(t) and n_cu < 12:
                ch = _chep_anh(anh_cu[t], d, n_cu)
                if ch:
                    n_cu += len(ch)
                    dong += " (kèm %d ảnh, xem bằng Read: %s)" % (len(ch), ", ".join('"%s"' % a.replace("\\", "/") for a in ch))
            ls.append(dong)
    out = os.path.join(d, "brief-viet.txt")
    # fen 3/11 12h22 "cho dán hình vào chat": ảnh dán / kéo vào ô chat lưu trong việc này, Claude xem bằng Read
    anh = save_images(d, data.get("anh") or [], "anh-chat")
    tin_gui = tin[:2000] or "(fen chỉ gửi ảnh)"
    if anh:
        tin_gui += "\n(Fen gửi kèm %d ảnh, xem hết bằng Read trước khi sửa / trả lời: %s)" % (len(anh), ", ".join('"%s"' % a.replace("\\", "/") for a in anh))
    prompt = fill(read_prompt("chat-brief.txt"), {
        "kenh_ten": "%s (%s)" % (k.get("ten", kenh), k.get("handle", "")),
        "chu_de": (data.get("chu_de") or "").strip() or "(chưa gõ)",
        "brief": (data.get("brief") or "").strip()[:20000] or "(trống)",
        "lich_su": "\n".join(ls) or "(chưa có)", "tin": tin_gui,
        "do_trung": do_trung_cho(kenh, (data.get("_khach") or {}).get("id") if isinstance(data.get("_khach"), dict) else None),
        "kho": kho_khoi(data.get("kho"), kenh),
        "theme": theme_mo_ta(data.get("theme_canva")),
        "out": out.replace("\\", "/"),
    }) + nhac_so_kho()
    job = {"id": jid, "kenh": kenh, "loai": "brief", "chat": True, "brief": "", "ten_bai": "", "tieu_de": "Chat brief: " + short(tin or "(ảnh)", 60), "anh": anh,
           **({"khach": {"id": data["_khach"].get("id"), "ten": data["_khach"].get("ten")}} if isinstance(data.get("_khach"), dict) else {}),
           "chu_de": (data.get("chu_de") or "").strip(), "ngay_dang": "", "ghi_chu": "", "created": now(), "status": "moi", "runs": [],
           "model": model_viec("model_chat")}       # chat cần nhanh: mặc định Sonnet (đổi ở Kiểm máy > Model)
    with LOCK:
        save_job(job)
        try:
            start_run(job, prompt, "brief", None, "Chat sửa brief")
        except Exception as e:
            job["status"], job["loi_chay"] = "loi", str(e)
            save_job(job)
            raise ValueError(str(e))
    return {"id": jid}


# ---------- nút "Quy tắc" (fen 30/10 11h04 "có chỗ nào trong app cho mình update các quy tắc mới"): ghi luật mới, không đụng bài
QT_PHAM_VI = {
    "chung": "Chung cả 2 kênh (Laptop @polystorelaptop và iPad @poly.store)",
    "laptop": "Chỉ kênh Laptop (@polystorelaptop): luật ghi [Laptop]",
    "ipad": "Chỉ kênh iPad (@poly.store): luật ghi [iPad]",
}


def ghi_quy_tac(data):
    text = (data.get("text") or "").strip()
    if len(text) < 3:
        raise ValueError("Gõ quy tắc muốn thêm trước đã")
    pv = data.get("pham_vi") if data.get("pham_vi") in QT_PHAM_VI else "chung"
    if not resolve_claude():
        raise ValueError("Không tìm thấy Claude Code trên máy. Bấm Kiểm lại ở góc trên.")
    jid = time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:4]
    d = job_dir(jid)
    os.makedirs(d, exist_ok=True)
    anh = save_images(d, data.get("anh") or [], "anh-quy-tac")
    prompt = fill(read_prompt("ghi-quy-tac.txt"), {
        "pham_vi": QT_PHAM_VI[pv], "text": text[:4000],
        "anh": ", ".join('"%s"' % a.replace("\\", "/") for a in anh) or "(không có)",
        "ngay": time.strftime("%d/%m/%Y %H:%M"),
    })
    job = {"id": jid, "kenh": pv if pv in CFG["kenh"] else "laptop", "loai": "quy-tac", "pham_vi": pv, "brief": "", "ten_bai": "",
           "tieu_de": "Quy tắc: " + short(text, 60), "qt_text": text, "anh": anh, "ngay_dang": "", "ghi_chu": "",
           "created": now(), "status": "moi", "runs": []}
    with LOCK:
        save_job(job)
        try:
            start_run(job, prompt, "quy-tac", None, "Ghi quy tắc", them_dir=[PROMPTS])
        except Exception as e:
            job["status"], job["loi_chay"] = "loi", str(e)
            save_job(job)
            raise ValueError(str(e))
    return {"id": jid}


def _lich_su_quy_tac(n=8):
    """Dòng đầu bảng "Lịch sử sửa" của file quy tắc (mới nhất trên cùng) để fen xem luật vừa thêm."""
    f = (CFG.get("quy_tac") or [""])[0]
    out = []
    try:
        s = read_text(f).replace("\r\n", "\n")
    except Exception:
        return out
    i = s.find("### Lịch sử sửa")
    if i < 0:
        return out
    for ln in s[i:].split("\n")[1:]:
        ln = ln.strip()
        if not ln.startswith("|"):
            if out:
                break
            continue
        o = [c.strip() for c in ln.strip("|").split("|")]
        if len(o) < 4 or set(o[0]) <= set("-: ") or o[0].lower() == "ngày":
            continue
        out.append({"ngay": o[0], "bai": o[1], "sua": " | ".join(o[2:-1]), "luat": o[-1]})
        if len(out) >= n:
            break
    return out


def quy_tac_ds():
    viec = []
    for jid in (sorted(os.listdir(JOBS), reverse=True)[:150] if os.path.isdir(JOBS) else []):
        j = read_json(os.path.join(JOBS, jid, "job.json"))
        if not j or j.get("loai") != "quy-tac":
            continue
        st = None
        if j.get("status") == "dang-chay":
            try:
                j, st = parse_job(jid)
            except Exception:
                pass
        final, loi = "", j.get("loi_chay") or ""
        if j.get("status") in ("xong", "loi", "dung"):
            if st is None:
                try:
                    _, st = parse_job(jid)
                except Exception:
                    st = None
            for r in reversed((st or {}).get("results") or []):
                if r.get("ok") and (r.get("text") or "").strip():
                    final = r["text"].strip()
                    break
            run = (j.get("runs") or [{}])[-1]
            if j.get("status") == "loi" and not loi:
                loi = run.get("ly_do") or "Claude dừng giữa chừng"
        viec.append({"id": jid, "t": j.get("created"), "pham_vi": j.get("pham_vi") or "chung", "text": j.get("qt_text") or "",
                     "n_anh": len(j.get("anh") or []), "status": j.get("status"), "final": final[:1500], "loi": loi[:400]})
        if len(viec) >= 10:
            break
    return {"viec": viec, "lich_su": _lich_su_quy_tac(), "file": ((CFG.get("quy_tac") or [""])[0]).replace("\\", "/"), "now": now()}


# fen 15/11 12h17 "cho chỗ này thành chat box hỏi với sửa bài đi": khung Sửa bài thành khung chat của bài. Tin fen gõ có thể là câu hỏi
# (Claude chỉ trả lời, không sửa, không dựng lại, cuối câu trả lời có dòng CHI_TRA_LOI) hoặc yêu cầu sửa (sửa như cũ). Quy tắc cho bài
# sau chỉ ghi khi fen nói rõ "lần sau / từ giờ / luôn / quy tắc" (trước đây ô sửa chung luôn ghi thành quy tắc).
# fen 19/11 19h11 "cho chỗ chat này thông minh như trợ lý poly" (Claude hiểu "phân tích làm 1 bài hoàn chỉnh đi" thành chỉ sửa slide 5):
# chat là trợ lý của bài, 4 cách: hỏi / phân tích (trả lời kỹ + HOI_FEN "làm theo gợi ý"), sửa cụ thể, làm lại cả bài (cả bài, không
# thu nhỏ), ý mơ hồ (hỏi lại bằng HOI_FEN); kèm mấy tin trước trong khung chat; trả lời được dài hơn khi phân tích.
CHAT_SUA = """

KHUNG CHAT CỦA BÀI: tin trên là fen gõ trong khung chat của bài này (kèm các ô "Slide N: …" fen ghi dưới từng slide nếu có).
Ở khung chat bạn là TRỢ LÝ CỦA FEN cho bài này (như Thư ký Poly nhưng làm được cả sửa bài): hiểu đúng ý fen trước khi làm,
nghĩ như người làm content TikTok bán máy giỏi, không làm máy móc theo câu chữ, không tự thu nhỏ việc fen nhờ.

Tin trước trong khung chat (cũ → mới), dùng để hiểu "cái đó", "như vậy", "làm tiếp" là gì:
%(ls)s

Đọc tin của fen, xác định fen muốn gì rồi làm đúng 1 trong 4 cách:
1. HỎI / NHỜ PHÂN TÍCH, ĐÁNH GIÁ, GÓP Ý (vd "thấy sao", "đúng chưa", "vì sao", "phân tích bài này", "nên … không", không bảo làm / sửa):
   KHÔNG sửa file, KHÔNG dựng lại, KHÔNG ghi quy tắc. Xem kỹ cả bài (ảnh slide mới nhất, brief, caption, luật kênh) rồi trả lời
   thẳng như người có nghề: điểm được, điểm yếu, chỉ rõ slide nào, vì sao, cách sửa cụ thể (đề xuất đổi chữ thì viết sẵn câu mới).
   Hỏi thông số / giá / máy thì kiểm (kho POLY, web) trước khi khẳng định. Có đề xuất sửa thì thêm 1 dòng
   "HOI_FEN: Làm theo gợi ý trên? | Chưa, để vậy | Làm hết gợi ý | <1 phần gợi ý, ≤ 8 chữ>" để fen bấm làm luôn.
   Dòng cuối cùng của câu trả lời ghi đúng chữ CHI_TRA_LOI.
2. NHỜ SỬA CỤ THỂ (đổi / thêm / bỏ chỗ nào): sửa đúng và đủ chỗ đó, dựng lại 1 lần; câu trả lời cuối tóm tắt đã sửa gì.
3. NHỜ LÀM LẠI / HOÀN CHỈNH / TỐI ƯU CẢ BÀI (vd "làm hoàn chỉnh", "phân tích rồi làm", "làm lại cho hay", "tối ưu bài", "chưa ổn làm lại"):
   phạm vi là CẢ BÀI, không thu về 1 slide. Phân tích trước: móc bìa đủ kéo người xem chưa, mạch các slide, thông tin đúng / đủ,
   chữ dài ngắn, ảnh, slide cuối kêu gọi, caption; so với brief + luật kênh. Rồi sửa hết chỗ yếu; được thêm / bớt / đổi thứ tự slide
   khi bài hay hơn (giữ ý chính, chữ fen viết rõ trong brief, giá, khuyến mãi), dựng lại 1 lần, duyệt 1 lần. Câu trả lời cuối:
   1–2 dòng vấn đề chính bạn thấy + mỗi slide đổi gì 1 dòng ngắn.
4. Ý fen hiểu được 2 cách khác hẳn nhau và làm sai thì tốn công (vd không rõ sửa 1 slide hay cả bài, không rõ đổi hướng bài):
   không tự chọn cách nhỏ nhất; nói ngắn 2 cách hiểu, thêm 1 dòng "HOI_FEN: <câu hỏi> | <cách 1> | <cách 2>", dòng cuối CHI_TRA_LOI.
Vừa hỏi vừa nhờ sửa: sửa, rồi trả lời câu hỏi trong câu trả lời cuối.
Trả lời trong khung chat (thay cho luật "1–3 câu" ở trên): tiếng Việt tự nhiên, gọi fen, xưng mình, không thuật ngữ lập trình,
không đường dẫn file; phân tích / góp ý được dài tới ~12 dòng, gạch đầu dòng, **đậm** được; báo sửa xong thì gọn.
Chỉ ghi vào file quy tắc cho bài sau khi fen nói rõ là quy tắc chung (vd "lần sau", "từ giờ", "luôn luôn", "quy tắc")."""


def chat_lich_su(job, st, n=6):
    """Mấy tin gần nhất trong khung chat của bài (fen gõ + câu Claude trả lời, rút gọn) để lượt chat mới hiểu ngữ cảnh."""
    dong = []
    for x in chat_bai(job, list((st or {}).get("results") or []))[-n:]:
        dong.append("- Fen: " + short(x.get("text"), 300))
        if x.get("tra"):
            dong.append("  Bạn: " + short(x["tra"], 400))
    return "\n".join(dong) or "(chưa có)"


def fix_job(jid, data):
    with LOCK:
        return _fix_job(jid, data)


def _fix_job(jid, data):
    job, st = parse_job(jid)
    if not job:
        raise ValueError("Không thấy bài")
    if job.get("status") == "dang-chay":
        raise ValueError("Bài đang chạy, chờ xong hoặc bấm Dừng trước")
    text = (data.get("text") or "").strip()
    if not text:
        raise ValueError("Chưa ghi cần sửa gì")
    slides = [int(s) for s in data.get("slides") or [] if str(s).isdigit()]
    anh = save_images(job_dir(jid), data.get("anh") or [], "anh-sua-%d" % (len(job.get("runs", [])) + 1))
    sid = job.get("session_id")
    resumed = bool(sid) and data.get("moi") is not True
    if "model" in data and (data.get("model") or "") in MODEL_VIEC["model_sua"][1]:
        job["model_sua"] = data.get("model") or ""      # fen đổi model ở ô Sửa bài: giữ cho các lượt sửa sau của bài (không đổi model dựng)
    chat = bool(data.get("chat"))
    ls = chat_lich_su(job, st) if chat else ""      # trước khi thêm tin mới
    job.setdefault("sua", []).append(dict({"t": now(), "text": text, "slides": slides, "anh": anh}, **({"chat": True} if chat else {})))
    lab = ("Chat" if chat else "Sửa") + (" slide " + ", ".join(str(x) for x in slides) if slides else "") + ": " + short(text, 50)
    start_run(job, build_prompt_sua(job, text, slides, anh, resumed) + (CHAT_SUA % {"ls": ls} if chat else ""), "sua", sid if resumed else None, lab)
    return job


def chat_bai(job, results):
    """Lịch sử khung chat của bài: mỗi lần fen gửi (job["sua"], cả lượt sửa cũ) + câu trả lời cuối của lượt sửa tương ứng."""
    res = {r["run"]: r for r in results}
    runs = [r for r in (job.get("runs") or []) if r.get("kind") == "sua"]
    out = []
    for i, x in enumerate(job.get("sua") or []):
        r = runs[i] if i < len(runs) else None
        rr = res.get(r["n"]) if r else None
        tra = re.sub(r"^\s*THU_MUC_BAI\s*=.*$", "", (rr or {}).get("text") or "", flags=re.M).strip()
        chi = "CHI_TRA_LOI" in tra
        tra = re.sub(r"\n?\s*CHI_TRA_LOI\s*$", "", tra).replace("CHI_TRA_LOI", "").strip()
        tra = tach_hoi(tra)[1]       # dòng HOI_FEN thành nút bấm trong khung chat, không hiện chữ thô
        out.append({"t": x.get("t"), "text": x.get("text") or "", "chat": bool(x.get("chat")), "n": r and r["n"],
                    "tra": tra[:2500], "ok": bool(rr and rr.get("ok")), "hoi": chi,
                    "dang": bool(r and not rr and r.get("ket_qua") is None and job.get("status") == "dang-chay"),
                    "loi": bool(r and r.get("ket_qua") in ("loi", "dung"))})
    return out[-30:]


def tra_loi_job(jid, data):
    """Fen bấm chọn ở ô "Claude hỏi fen". Toàn chọn "đang dùng" thì chỉ ghi nhận; có đổi thì chạy tiếp phiên cũ để sửa."""
    with LOCK:
        v = job_view(jid)
        if not v:
            raise ValueError("Không thấy bài")
        job, hoi = load_job(jid), v.get("hoi") or []
        if job.get("status") == "dang-chay":
            raise ValueError("Bài đang chạy, chờ xong rồi trả lời")
        if not hoi:
            raise ValueError("Không còn câu hỏi nào")
        chon = {str(k): str(x) for k, x in (data.get("chon") or {}).items()}
        job.setdefault("da_tra_loi", {})[str(v.get("hoi_luot"))] = chon
        doi = any(c != "0" for c in chon.values())
        if not doi:
            save_job(job)
            return {"ok": True, "chay": False}
        sid = job.get("session_id")
        job.setdefault("sua", []).append({"t": now(), "text": "Trả lời Claude: " + "; ".join(
            "%s → %s" % (h["q"], h["opts"][int(chon[str(i)])] if chon.get(str(i), "0").isdigit() and int(chon[str(i)]) < len(h["opts"]) else chon.get(str(i)))
            for i, h in enumerate(hoi) if chon.get(str(i), "0") != "0"), "slides": [], "anh": []})
        start_run(job, build_prompt_tra_loi(job, hoi, chon), "sua", sid, "Fen trả lời câu hỏi")
        return {"ok": True, "chay": True}


def stop_job(jid):
    with LOCK:
        job = load_job(jid)
        if not job or job.get("status") != "dang-chay":
            return job
        job["stop_req"] = True
        save_job(job)
        last = job["runs"][-1]
    if pid_alive(last.get("pid"), last.get("started")):
        kill_tree(last.get("pid"))
    time.sleep(0.8)
    parse_job(jid)
    return load_job(jid)


def list_slides(folder):
    if not folder or not os.path.isdir(folder):
        return []
    out = []
    for fn in os.listdir(folder):
        m = re.fullmatch(r"slide-?0*(\d+)\.png", fn, re.I)
        if m:
            fp = os.path.join(folder, fn)
            out.append({"n": int(m.group(1)), "name": fn, "path": fp, "mt": os.path.getmtime(fp)})
    out.sort(key=lambda x: x["n"])
    return out


# ---------------------------------------------------------------- đăng bài: caption, Telegram (Laptop), TikTok web (iPad)
# Fen chốt 28/10: kênh iPad đăng từ TikTok web (extension Poly TikTok điền sẵn, fen tự bấm Đăng);
# kênh Laptop chỉ làm ảnh, gửi slide + caption qua Telegram về điện thoại fen để đăng bằng app.
def caption_file(job):
    f = job.get("thu_muc_bai")
    return os.path.join(f, "caption.txt") if f else None


def _norm_cap(t):
    """Giữ đúng cấu trúc dòng (dòng 1 caption, dòng 2 ghim): bỏ BOM, đổi CRLF -> LF, chỉ bỏ khoảng trắng cuối file."""
    return (t or "").replace("\ufeff", "").replace("\r\n", "\n").replace("\r", "\n").rstrip()


# ---------- Your brand (Tiết lộ nội dung → Thương hiệu của bạn) theo từng bài. Fen chốt 30/10 12h54: mặc định TẮT như cài đặt
# gốc của TikTok cho mọi bài; bài nào cần thì fen bấm Bật ở ô Đăng bài -> job["brand_fen"]. Claude không tự xét.
def brand_bai(job):
    if job.get("brand_fen") in (True, False):
        return {"bat": job["brand_fen"], "nguon": "fen"}
    return {"bat": False, "nguon": "mac-dinh"}


def doi_brand(jid, data):
    v = data.get("bat")
    if v not in (True, False, None):
        raise ValueError("Giá trị không đúng")
    with LOCK:
        job = load_job(jid)
        if not job:
            raise ValueError("Không thấy bài")
        if v is None:
            job.pop("brand_fen", None)
        else:
            job["brand_fen"] = v
        save_job(job)
    return {"ok": True, "brand": brand_bai(job)}


def read_caption(job):
    p = caption_file(job)
    return _norm_cap(read_text(p)) if p and os.path.isfile(p) else ""


def tach_caption(text):
    """-> (caption dòng 1, câu ghim không kèm chữ 'Comment ghim:')."""
    ls = _norm_cap(text).split("\n")
    cap = ls[0].strip()
    ghim = "\n".join(x.strip() for x in ls[1:] if x.strip())
    ghim = re.sub(r"^(?:comment\s*ghim|ghim|cmt\s*ghim)\s*[:：-]\s*", "", ghim, flags=re.I).strip()
    return cap, ghim


def save_caption(jid, data):
    job = load_job(jid)
    if not job:
        raise ValueError("Không thấy bài")
    p = caption_file(job)
    if not p or not os.path.isdir(os.path.dirname(p)):
        raise ValueError("Bài chưa có thư mục, chưa lưu caption được")
    t = _norm_cap(data.get("text"))
    if t == read_caption(job):
        return {"ok": True, "doi": False}
    with open(p, "w", encoding="utf-8", newline="\n") as f:  # newline: Windows không đổi thành CRLF
        f.write(t + "\n")
    return {"ok": True, "doi": True}


def save_cfg_keys(keys):
    """Ghi vài khoá vào config.json của máy (giữ nguyên các khoá fen đã có)."""
    p = os.path.join(APP, "config.json")
    with LOCK:
        user = {}
        if os.path.exists(p):
            try:
                with open(p, "r", encoding="utf-8-sig") as f:
                    user = json.load(f)
            except Exception as e:  # file fen tự sửa bị lỗi cú pháp: KHÔNG ghi đè (mất cấu hình fen thêm)
                log("config.json lỗi khi lưu %s: %s" % (list(keys), e))
                raise ValueError("File config.json của app đang sai cú pháp (thường do thừa/thiếu dấu phẩy) nên chưa lưu được. Fen mở file sửa lại hoặc gửi Claude xem.")
            if not isinstance(user, dict):
                raise ValueError("File config.json của app đang sai dạng nên chưa lưu được. Fen gửi Claude xem.")
        user.update(keys)
        write_json(p, user)
        CFG.update(keys)


def _multipart(fields, files):
    b = "----poly" + uuid.uuid4().hex
    out = []
    for k, v in fields.items():
        out += [("--" + b).encode(), ('Content-Disposition: form-data; name="%s"' % k).encode(), b"", str(v).encode("utf-8")]
    for k, (fn, data) in files.items():
        out += [("--" + b).encode(), ('Content-Disposition: form-data; name="%s"; filename="%s"' % (k, fn)).encode(),
                b"Content-Type: application/octet-stream", b"", data]
    out += [("--" + b + "--").encode(), b""]
    return b"\r\n".join(out), "multipart/form-data; boundary=" + b


class TgTam(ValueError):
    """Mạng tới Telegram rớt tạm thời (timed out, handshake…): thử lại là được."""


def tg_call(method, fields=None, files=None, timeout=120):
    import urllib.request
    token = CFG.get("telegram_token")
    if not token:
        raise ValueError("Chưa cài Telegram")
    url = (CFG.get("telegram_api") or "https://api.telegram.org").rstrip("/") + "/bot%s/%s" % (token, method)
    gui = {k: v for k, v in (fields or {}).items() if not k.startswith("_")}
    if files:   # có file: multipart
        body, ctype = _multipart(gui, files)
    else:       # chỉ chữ: form thường (multipart rỗng bị máy chủ Telegram trả 400)
        from urllib.parse import urlencode
        body, ctype = urlencode({k: str(v) for k, v in gui.items()}).encode("utf-8"), "application/x-www-form-urlencoded"
    req = urllib.request.Request(url, data=body, headers={"Content-Type": ctype, "User-Agent": "PolyDungBai/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            res = json.loads(r.read().decode("utf-8"))
    except Exception as e:
        raw = b""
        try:
            raw = e.read() if hasattr(e, "read") else b""
        except Exception:
            pass
        try:
            res = json.loads(raw.decode("utf-8")) if raw else None
        except Exception:
            res = None
        if not res:
            code = getattr(e, "code", None)
            # 11/11 fen "Remote · lỗi": mạng tới Telegram hay rớt 1 lần (read / handshake timed out) rồi tự lại -> không ghi log từng lần,
            # vòng nghe lệnh tự thử lại, chỉ báo lỗi khi rớt nhiều lần liền
            if not code and re.search(r"timed out|timeout|handshake|reset by peer|Remote end closed|EOF occurred|temporar", str(e), re.I):
                if method != "getUpdates":
                    log("telegram %s: %s (mạng chập chờn)" % (method, e))
                raise TgTam("Mạng tới Telegram chập chờn, app tự thử lại.")
            log("telegram %s: %s | %s" % (method, e, raw[:300].decode("utf-8", "replace").replace("\n", " ")))
            if code:   # có trả lời từ máy chủ nhưng không phải dạng Telegram
                raise ValueError("Telegram trả lỗi %s khi %s (chi tiết trong app-log.txt). Chụp màn hình gửi Claude." % (code, method))
            raise ValueError("Không gửi được Telegram, fen kiểm mạng rồi bấm lại.")
    if not res.get("ok"):
        # nhóm thường được Telegram nâng lên siêu nhóm (vd cho bot làm admin) -> đổi mã chat mới, gửi lại 1 lần
        moi = (res.get("parameters") or {}).get("migrate_to_chat_id")
        if moi and fields and str(fields.get("chat_id")) == str(CFG.get("telegram_chat")) and not fields.get("_lai"):
            log("telegram: nhóm đổi mã %s -> %s" % (CFG.get("telegram_chat"), moi))
            save_cfg_keys({"telegram_chat": moi})
            return tg_call(method, dict(fields, chat_id=moi, _lai=1), files, timeout)
        if moi and fields and str(fields.get("chat_id")) == str(CFG.get("tg_lenh_chat")) and not fields.get("_lai"):
            log("telegram: nhóm Remote đổi mã %s -> %s" % (CFG.get("tg_lenh_chat"), moi))
            save_cfg_keys({"tg_lenh_chat": moi})
            return tg_call(method, dict(fields, chat_id=moi, _lai=1), files, timeout)
        raise ValueError(tg_loi(res.get("description") or "?", method))
    return res.get("result")


def tg_loi(desc, method=""):
    """Lỗi Telegram -> câu tiếng Việt. Lỗi do cài đặt (token, chat) thì mở lại hộp Cài Telegram (CAI_TELEGRAM|...)."""
    log("telegram %s báo: %s" % (method, desc))
    d = desc.lower()
    if "unauthorized" in d:
        return "CAI_TELEGRAM|Telegram không nhận token của bot (bot bị xoá hoặc đã đổi token). Fen dán lại token mới."
    if "chat not found" in d or "user not found" in d:
        return "CAI_TELEGRAM|Bot chưa nối với Telegram của fen. Nhắn 1 tin cho bot rồi bấm Kiểm."
    if "blocked" in d or "deactivated" in d:
        return "CAI_TELEGRAM|Fen đang chặn bot trên Telegram. Mở bot, bấm Bỏ chặn (Restart) rồi gửi lại."
    if "too large" in d or "too big" in d:
        return "Slide quá nặng cho Telegram (tối đa 50MB 1 file)."
    if "too many requests" in d or "retry after" in d:
        return "Telegram đang giới hạn, chờ 1 phút rồi bấm lại."
    return "Telegram báo lỗi: %s" % short(desc, 160)


def tg_cai(data):
    """Bước 1: lưu token bot (fen dán, chỉ lưu trên máy này). Bước 2 (kiem): tìm chat của fen sau khi fen nhắn bot 1 tin."""
    if data.get("token"):
        tok = data["token"].strip()
        if not re.fullmatch(r"\d{5,}:[\w-]{20,}", tok):
            raise ValueError("Token không đúng dạng (vd 123456789:ABC...)")
        old = CFG.get("telegram_token")
        CFG["telegram_token"] = tok
        try:
            me = tg_call("getMe", timeout=20)
        except ValueError as e:
            CFG["telegram_token"] = old
            if str(e).startswith("CAI_TELEGRAM|"):
                raise ValueError("Telegram không nhận token này. Fen copy lại đúng dòng token BotFather gửi (dạng 123456789:ABC...).")
            raise
        except Exception:
            CFG["telegram_token"] = old
            raise
        try:
            # bot mới: chat lệnh Remote ghép với bot cũ không dùng được nữa, ghép lại
            save_cfg_keys({"telegram_token": tok, "telegram_bot": me.get("username"), "telegram_chat": None, "telegram_ten": None,
                           "tg_lenh_chat": None, "tg_lenh_nguoi": None, "tg_lenh_ten": None, "tg_lenh_offset": 0, "tg_lenh_bang": None})
        except Exception:
            CFG["telegram_token"] = old  # chưa ghi được file thì giữ cài đặt cũ, không dở dang
            raise
        return {"ok": True, "bot": me.get("username")}
    if data.get("kiem"):
        TGL["tam_dung"] = now() + 25     # luồng Remote tạm ngừng đọc tin (2 nơi cùng đọc getUpdates thì Telegram báo lỗi)
        time.sleep(0.3 if not (TGL["luong"] and TGL["luong"].is_alive()) else 1.5)
        try:
            ups = tg_call("getUpdates", timeout=20) or []
        finally:
            TGL["tam_dung"] = now() + 2
        try:
            log("telegram getUpdates: %d tin %s" % (len(ups), [(k, (u[k].get("chat") or {}).get("type")) for u in ups[-8:] for k in u if k != "update_id" and isinstance(u[k], dict)]))
        except Exception:
            pass
        for u in reversed(ups):
            # tin nhắn riêng, lệnh /start trong nhóm, hoặc tin "bot được thêm vào nhóm"
            m = u.get("message") or u.get("edited_message") or u.get("my_chat_member") or {}
            c = m.get("chat") or {}
            if c.get("id"):
                nhom = c.get("type") in ("group", "supergroup")
                ten = c.get("title") if nhom else (c.get("first_name") or c.get("username") or "")
                ten = ten or ""
                save_cfg_keys({"telegram_chat": c["id"], "telegram_ten": ten})
                tg_call("sendMessage", {"chat_id": c["id"], "text": "Đã nối Poly Dựng Bài với %s. Bài xong bấm Gửi Telegram là slide + caption về đây." % (("nhóm " + ten) if nhom else ("Telegram của " + ten))}, timeout=20)
                return {"ok": True, "ten": ten}
        if not ups:
            try:  # bot đang có webhook (vd từng gắn với dịch vụ khác) thì getUpdates không nhận tin
                wh = tg_call("getWebhookInfo", timeout=20) or {}
                log("telegram webhook: %s, chờ %s" % (bool(wh.get("url")), wh.get("pending_update_count")))
            except Exception as e:
                log("telegram getWebhookInfo lỗi: %s" % e)
        b = CFG.get("telegram_bot") or "tên_bot"
        raise ValueError("Bot chưa nhận được tin nào. Gửi vào nhóm: gõ /start@%s trong nhóm. Gửi riêng: nhắn 1 tin cho @%s. Rồi bấm Kiểm lại." % (b, b))
    if "bao" in data:
        save_cfg_keys({"telegram_bao": bool(data.get("bao"))})
    return {"bot": CFG.get("telegram_bot"), "ten": CFG.get("telegram_ten"), "xong": bool(CFG.get("telegram_token") and CFG.get("telegram_chat")),
            "bao": CFG.get("telegram_bao") is not False}


GUI_DANG = set()  # bài đang gửi Telegram / mở TikTok: chặn bấm 2 lần ra 2 bộ ảnh


def chia_nhom(n, toi_da=10):
    """Chia n slide thành các nhóm đều nhau, mỗi nhóm <= 10 (Telegram: 1 nhóm ảnh 2–10 file). 11 -> [6, 5]."""
    if n <= 0:
        return []
    k = -(-n // toi_da)
    a, b = divmod(n, k)
    return [a + 1] * b + [a] * (k - b)


def _ghi_da_gui(jid, muc):
    with LOCK:
        j2 = load_job(jid)
        if j2:
            j2.setdefault("da_gui", []).append(muc)
            save_job(j2)


def gui_telegram(jid):
    with LOCK:
        if jid in GUI_DANG:
            raise ValueError("Đang gửi bài này, chờ chút.")
        GUI_DANG.add(jid)
    try:
        return _gui_telegram(jid)
    finally:
        with LOCK:
            GUI_DANG.discard(jid)


def _gui_telegram(jid):
    job = load_job(jid)
    if not job:
        raise ValueError("Không thấy bài")
    ng = tg_nguoi_cua(job)            # fen 12/11 20h04: bài của ai gửi riêng người đó
    if job.get("khach") and not ng:
        raise ValueError("Máy %s chưa gán Telegram nhận bài: trên máy shop vào 💻 Máy khác, chọn Telegram cho máy này"
                         % ((job.get("khach") or {}).get("ten") or "này"))
    if not (CFG.get("telegram_token") and (ng or CFG.get("telegram_chat"))):
        raise ValueError("CAI_TELEGRAM")
    sl = list_slides(job.get("thu_muc_bai"))
    if not sl:
        raise ValueError("Bài chưa có slide")
    chat = ng["id"] if ng else CFG["telegram_chat"]
    ten, _ = ten_hien(job)
    cap, ghim = tach_caption(read_caption(job))
    # Fen chốt 28/10 21h: gửi dạng ALBUM ẢNH như fen gửi tay (xem trước được trong nhóm), album không kèm chú thích.
    # Ảnh > 9,5MB (Telegram giới hạn ảnh 10MB) hoặc config "telegram_file": true thì gửi dạng file gốc.
    file_goc = bool(CFG.get("telegram_file")) or any(os.path.getsize(x["path"]) > 9.5e6 for x in sl)
    kieu = "document" if file_goc else "photo"
    da, i = 0, 0
    try:
        for c in chia_nhom(len(sl)):
            nhom = sl[i:i + c]
            i += c
            if len(nhom) == 1:   # 1 nhóm phải 2–10 món: còn lẻ 1 thì gửi riêng
                x = nhom[0]
                with open(x["path"], "rb") as f:
                    data = f.read()
                tg_call("sendDocument" if file_goc else "sendPhoto", {"chat_id": chat}, {kieu: (x["name"], data)}, timeout=300)
            else:
                media, files = [], {}
                for k, x in enumerate(nhom):
                    key = "f%d" % k
                    with open(x["path"], "rb") as f:
                        files[key] = (x["name"], f.read())
                    media.append({"type": kieu, "media": "attach://" + key})
                tg_call("sendMediaGroup", {"chat_id": chat, "media": json.dumps(media)}, files, timeout=300)
            da += len(nhom)
        # caption và câu ghim mỗi cái 1 tin riêng: fen giữ tin để copy thì không dính chữ "Comment ghim"
        if cap:
            tg_call("sendMessage", {"chat_id": chat, "text": cap}, timeout=30)
        if ghim:
            tg_call("sendMessage", {"chat_id": chat, "text": ghim}, timeout=30)
    except (ValueError, OSError) as e:
        m = str(e).split("|")[-1] if isinstance(e, ValueError) else "không đọc được file slide (vừa bị xoá hoặc đổi tên?)"
        if da:  # gửi được phần nào ghi phần đó, báo rõ cho fen
            _ghi_da_gui(jid, {"t": now(), "kieu": "telegram", "n": da, "tong": len(sl), "thieu": True})
            raise ValueError("Đã gửi %d/%d slide thì lỗi: %s" % (da, len(sl), m))
        if isinstance(e, OSError):
            raise ValueError("Chưa gửi được: " + m)
        raise
    _ghi_da_gui(jid, {"t": now(), "kieu": "telegram", "n": len(sl)})
    cv = canva_doc(jid)
    if cv:
        try:
            tg_call("sendMessage", {"chat_id": chat, "text": "🎨 Sửa trên Canva: " + cv["edit_url"]}, timeout=30)
        except (ValueError, OSError) as e:
            log("gui link canva loi: %s" % e)
    return {"ok": True, "n": len(sl)}


def kenh_thu_muc(f):
    """Kênh suy ra từ thư mục bài (nằm trong E:/Social Claude/Laptop hay /iPad), None nếu không rõ."""
    if not f:
        return None
    a = f.replace("/", "\\").lower().rstrip("\\") + "\\"
    if IS_MAC:
        a = _nfc(a)
    for k, r in (CFG.get("thu_muc_bai") or {}).items():
        r = (r or "").replace("/", "\\").lower().rstrip("\\")
        if IS_MAC:
            r = _nfc(r)
        if r and k in CFG["kenh"] and a.startswith(r + "\\"):
            return k
    return None


def doi_kenh(jid, data):
    """Fen đổi kênh của bài (iPad <-> Laptop): nút đăng đổi theo (iPad: TikTok web, Laptop: Telegram). Thư mục bài giữ nguyên.
    Chặn bấm nhầm (30/10: bài laptop bị gắn iPad): chuyển sang kênh khác thư mục bài thì phải xác nhận (ep=true)."""
    kenh = data.get("kenh")
    if kenh not in CFG["kenh"]:
        raise ValueError("Kênh không đúng")
    with LOCK:
        job = load_job(jid)
        if not job:
            raise ValueError("Không thấy bài")
        if job.get("status") == "dang-chay":
            raise ValueError("Bài đang chạy, chờ xong rồi đổi kênh")
        kt = kenh_thu_muc(job.get("thu_muc_bai"))
        if job.get("kenh") != kenh and kt and kt != kenh and not data.get("ep"):
            return {"ok": False, "hoi": True, "kenh_thu_muc": kt}
        if job.get("kenh") != kenh:
            job.setdefault("doi_kenh", []).append({"t": now(), "tu": job.get("kenh"), "sang": kenh})
            job["kenh"] = kenh
            save_job(job)
    return {"ok": True, "kenh": kenh}


# ---------------------------------------------------------------- Canva (fen 6/11 "app có cho thêm kết nối với canva")
# Claude dùng connector Canva của tài khoản Claude đang đăng nhập (công cụ mcp__claude_ai_Canva__*), chạy trên
# máy chủ Canva: không mở app Canva, không bấm gì trên máy. Kết quả mỗi bài ghi ở jobs/<id>/canva.json.
_CANVA_LINK = re.compile(r"^(?:D[A-Za-z0-9_-]{10}|https://(?:www\.)?canva\.(?:com|link)/\S+)$")


# trạng thái kết nối Canva cho ô "Canva" trên thanh trên cùng (fen 6/11 "thanh trạng báo cho biết đã kết nối với canva hay chưa")
# noi = đã nối, chua = chưa nối / cần đăng nhập lại, loi = kiểm lỗi, dang = đang kiểm, chua-kiem = chưa biết
CANVA_TT_F = os.path.join(APP, "canva-tt.json")
CANVA_TT_MA = {"connected": "noi", "needs-auth": "chua", "failed": "loi"}
CANVA_TT = {"tt": "chua-kiem", "t": 0}
CANVA_TT.update({k: v for k, v in (read_json(CANVA_TT_F, None) or {}).items() if k in ("tt", "t", "nguon", "ghi") and v != "dang"})
CANVA_KIEM = ('Kiểm kết nối Canva cho app Poly Dựng Bài. Làm thật nhanh, không đọc file, không làm việc gì khác.\n'
              '1. Dùng ToolSearch tìm "Canva". Chưa thấy công cụ mcp__claude_ai_Canva__search-designs thì chờ 5 giây bằng lệnh '
              'python -c "import time; time.sleep(5)" rồi tìm lại, tối đa 3 lần.\n'
              '2. Có công cụ: gọi search-designs 1 lần (limit 1, sort_by "modified_descending").\n'
              'Trả lời đúng 1 dòng: CANVA_OK nếu search-designs chạy được; CANVA_CHUA nếu không có công cụ Canva; '
              'CANVA_CHUA <lỗi ngắn> nếu công cụ báo cần đăng nhập / không có quyền; CANVA_LOI <lỗi ngắn> nếu lỗi khác.')


def canva_ghi_tt(tt, nguon, ghi="", t=None):
    if tt == CANVA_TT.get("tt") and nguon == CANVA_TT.get("nguon") and (t or now()) - CANVA_TT.get("t", 0) < 60:
        return
    cu = CANVA_TT.get("tt")
    CANVA_TT.update({"tt": tt, "t": t or now(), "nguon": nguon, "ghi": short(ghi, 200)})
    if tt != "dang":
        try:
            write_json(CANVA_TT_F, dict(CANVA_TT))
        except OSError as e:
            log("ghi canva-tt loi: %s" % e)
    # fen 14/11: báo Telegram. Chỉ trạng thái mới (đọc lại lượt cũ không tính); "loi" (Canva lỗi khác, có khi thoáng qua) phải 2 lần liền
    if (t or now()) > now() - 1800:
        if tt == "chua" or (tt == "loi" and cu == "loi"):
            bao_mat_noi("canva", True, nguon)
        elif tt == "noi":
            bao_mat_noi("canva", False)


def canva_tt(data=None):
    """GET: trạng thái Canva. POST {kiem: true}: chạy 1 lượt Claude rất ngắn (haiku) gọi thử Canva."""
    if data and data.get("kiem"):
        if CANVA_TT.get("tt") == "dang" and now() - CANVA_TT.get("t", 0) < 200:
            return dict(CANVA_TT)
        cmd = resolve_claude()
        if not cmd:
            raise ValueError("Không tìm thấy Claude Code trên máy. Bấm Kiểm lại ở góc trên.")
        canva_ghi_tt("dang", "kiểm", t=now())
        threading.Thread(target=_canva_kiem_chay, args=(cmd,), daemon=True).start()
    return dict(CANVA_TT)


def _canva_kiem_chay(cmd):
    args = cmd + ["-p", "--output-format", "stream-json", "--verbose", "--model", "haiku", "--max-turns", "12",
                  "--allowedTools", "mcp__claude_ai_Canva", "Bash(python *)"]
    env = env_claude()
    if IS_MAC:
        mac_env(env)
    kw = {"creationflags": CREATE_NO_WINDOW} if IS_WIN else {}
    kq, ma, ghi = "", None, ""
    try:
        p = subprocess.Popen(args, cwd=APP, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, **kw)
        try:
            out, err = p.communicate(CANVA_KIEM.encode("utf-8"), timeout=180)
        except subprocess.TimeoutExpired:
            p.kill()
            out, err = p.communicate()
            ghi = "kiểm quá 3 phút"
        for line in (out or b"").decode("utf-8", "replace").splitlines():
            try:
                o = json.loads(line)
            except Exception:
                continue
            if o.get("type") == "system" and o.get("subtype") == "init":
                for sv in o.get("mcp_servers") or []:
                    if isinstance(sv, dict) and sv.get("name") == "claude.ai Canva" and sv.get("status") in CANVA_TT_MA:
                        ma = CANVA_TT_MA[sv["status"]]
            elif o.get("type") == "result":
                kq = str(o.get("result") or "")
                ghi_dung("kiem-canva:" + str(o.get("session_id") or now()), now(), _so(o.get("total_cost_usd")), _dung_model(o), "kiem-canva")
        if _loi_thanh_toan(kq + "\n" + (err or b"").decode("utf-8", "replace")[-600:]):   # fen 8/12
            bao_mat_noi("claude", True, "trễ thanh toán gói Claude", "luot")
        if not kq and not ghi:
            ghi = short(explain_err((err or b"").decode("utf-8", "replace")[-600:]), 200)
    except Exception as e:
        log("kiem canva loi: %s" % e)
        ghi = str(e)
    m = re.search(r"CANVA_(OK|CHUA|LOI)\b[ :\-]*(.*)", kq)
    if m:
        tt = {"OK": "noi", "CHUA": "chua", "LOI": "loi"}[m.group(1)]
        ghi = m.group(2).strip()
    else:
        tt = ma or "loi"
        ghi = ghi or short(kq, 200) or "không đọc được kết quả"
    log("kiem canva: %s %s" % (tt, ghi))
    canva_ghi_tt(tt, "kiểm", ghi, t=now())


# ---------------------------------------------------------------- trạng thái kho Polysto (fen 15/11 13h10 "thêm trạng thái để biết kho
# poly đã được kết nối chưa"): chip "Kho Poly" trên thanh trên cùng như chip Canva. Kiểm = 1 lượt Claude haiku rất ngắn: nạp công cụ POLY,
# gọi tim_may 1 lần, chỉ trả 1 dòng POLY_OK / POLY_CHUA / POLY_LOI (không ghi số liệu kho). Quét 💡 Gợi ý từ kho cũng cập nhật trạng thái.
POLY_TT_F = os.path.join(APP, "poly-tt.json")
POLY_TT = {"tt": "chua-kiem", "t": 0}
POLY_TT.update({k: v for k, v in (read_json(POLY_TT_F, None) or {}).items() if k in ("tt", "t", "nguon", "ghi") and v != "dang"})
POLY_KIEM = ('Kiểm kết nối kho Polysto (connector POLY) cho app Poly Dựng Bài. Làm thật nhanh, không đọc file, không làm việc gì khác.\n'
             '1. Dùng ToolSearch tìm "POLY". Chưa thấy công cụ mcp__claude_ai_POLY__tim_may thì chờ 5 giây bằng lệnh '
             'python -c "import time; time.sleep(5)" rồi tìm lại, tối đa 3 lần.\n'
             '2. Có công cụ: gọi mcp__claude_ai_POLY__tim_may 1 lần với tu_khoa "iPad".\n'
             'Trả lời đúng 1 dòng, KHÔNG chép số liệu kho, tên khách hay giá: POLY_OK nếu tim_may chạy được; POLY_CHUA nếu không có công cụ POLY; '
             'POLY_CHUA <lỗi ngắn> nếu công cụ báo cần đăng nhập / không có quyền; POLY_LOI <lỗi ngắn> nếu lỗi khác.')


def poly_ghi_tt(tt, nguon, ghi="", t=None):
    POLY_TT.update({"tt": tt, "t": t or now(), "nguon": nguon, "ghi": short(ghi, 200)})
    if tt != "dang":
        try:
            write_json(POLY_TT_F, dict(POLY_TT))
        except OSError as e:
            log("ghi poly-tt loi: %s" % e)


def poly_tt(data=None):
    """GET: trạng thái kho Polysto. POST {kiem: true}: chạy 1 lượt Claude rất ngắn (haiku) gọi thử tim_may."""
    if data and data.get("kiem") and (CFG.get("kho_cach") or "web") == "web":      # đọc kho qua Chrome: Kiểm lại = Cập nhật kho
        goi_y_quet()
        return dict(POLY_TT, cach="web")
    if data and data.get("kiem"):
        if POLY_TT.get("tt") == "dang" and now() - POLY_TT.get("t", 0) < 200:
            return dict(POLY_TT)
        cmd = resolve_claude()
        if not cmd:
            raise ValueError("Không tìm thấy Claude Code trên máy. Bấm Kiểm lại ở góc trên.")
        poly_ghi_tt("dang", "kiểm")
        threading.Thread(target=_poly_kiem_chay, args=(cmd,), daemon=True).start()
    if POLY_TT.get("tt") == "dang" and POLY_TT.get("nguon") == "đọc web":
        kho_web_het_gio()
        if POLY_TT.get("tt") == "dang" and now() - POLY_TT.get("t", 0) > 600:
            poly_ghi_tt("loi", "đọc web", "lượt đọc kho bị ngắt (app khởi động lại?)")
    return dict(POLY_TT, cach=CFG.get("kho_cach") or "web")


def _poly_kiem_chay(cmd):
    args = cmd + ["-p", "--output-format", "stream-json", "--verbose", "--model", "haiku", "--max-turns", "12",
                  "--allowedTools", "ToolSearch", POLY_DOC[0], "Bash(python *)"]
    env = env_claude()
    if IS_MAC:
        mac_env(env)
    kw = {"creationflags": CREATE_NO_WINDOW} if IS_WIN else {}
    kq, ma, ghi, sv_poly, sv_ten = "", None, "", None, []
    try:
        p = subprocess.Popen(args, cwd=APP, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, **kw)
        try:
            out, err = p.communicate(POLY_KIEM.encode("utf-8"), timeout=180)
        except subprocess.TimeoutExpired:
            p.kill()
            out, err = p.communicate()
            ghi = "kiểm quá 3 phút"
        for line in (out or b"").decode("utf-8", "replace").splitlines():
            try:
                o = json.loads(line)
            except Exception:
                continue
            if o.get("type") == "system" and o.get("subtype") == "init":
                for sv in o.get("mcp_servers") or []:
                    if not isinstance(sv, dict):
                        continue
                    sv_ten.append("%s=%s" % (sv.get("name"), sv.get("status")))
                    if "POLY" in str(sv.get("name") or "").upper():
                        sv_poly = str(sv.get("status") or "")
                        ma = CANVA_TT_MA.get(sv_poly, ma)
            elif o.get("type") == "result":
                kq = str(o.get("result") or "")
                ghi_dung("kiem-poly:" + str(o.get("session_id") or now()), now(), _so(o.get("total_cost_usd")), _dung_model(o), "kiem-poly")
        if _loi_thanh_toan(kq + "\n" + (err or b"").decode("utf-8", "replace")[-600:]):   # fen 8/12
            bao_mat_noi("claude", True, "trễ thanh toán gói Claude", "luot")
        if not kq and not ghi:
            ghi = short(explain_err((err or b"").decode("utf-8", "replace")[-600:]), 200)
    except Exception as e:
        log("kiem poly loi: %s" % e)
        ghi = str(e)
    m = re.search(r"POLY_(OK|CHUA|LOI)\b[ :\-]*(.*)", kq)
    if m:
        tt = {"OK": "noi", "CHUA": "chua", "LOI": "loi"}[m.group(1)]
        ghi = short(m.group(2).strip(), 120)
    else:
        tt = ma or "loi"
        ghi = ghi or "không đọc được kết quả"
    if tt != "noi" and not ghi:      # fen 15/11 13h28 "kho poly kết nối ntn": ghi rõ lý do theo trạng thái connector lúc Claude mở
        ghi = {None: "tài khoản Claude trên máy này chưa có connector POLY (bấm Connect POLY)",
               "needs-auth": "POLY cần đăng nhập lại (bấm Connect / Reconnect POLY)",
               "failed": "POLY nối bị lỗi (bấm Reconnect POLY)",
               "connected": "POLY đã nối nhưng Claude chưa gọi được, bấm Kiểm lại"}.get(sv_poly, "POLY: " + str(sv_poly))
    log("kiem poly: %s %s [mcp: %s]" % (tt, ghi, ", ".join(sv_ten)[:300]))
    poly_ghi_tt(tt, "kiểm", ghi)


def canva_mau(kenh, may=None):
    """Mẫu Canva của kênh (Kiểm máy > Canva). Máy dùng chung có mẫu riêng (fen 12/11: mẫu fen đang dùng không áp cho máy khác)."""
    if may:
        return ((((CFG.get("chung_may") or {}).get(may) or {}).get("canva_mau") or {}).get(kenh) or "").strip()
    return ((CFG.get("canva_mau") or {}).get(kenh) or "").strip()


_CANVA_ID = re.compile(r"D[A-Za-z0-9_-]{10}")


def _la_link_canva(u):
    u = str(u or "")
    h = urlparse(u).netloc.lower() if u.startswith("https://") else ""
    return u if h in ("canva.com", "canva.link") or h.endswith(".canva.com") else ""


def canva_doc(jid):
    """{design_id, edit_url, view_url, so_trang, ten, nguon, lay_lai} Claude ghi sau khi đưa lên / dựng trên Canva, chưa có thì None.
    edit_url dựng lại từ mã thiết kế (link edit_url / view_url Canva trả về chỉ sống ~30 ngày)."""
    d = read_json(os.path.join(job_dir(jid), "canva.json"), None)
    if not isinstance(d, dict):
        return None
    did = str(d.get("design_id") or "")
    if not _CANVA_ID.fullmatch(did):
        did = ""
    edit = ("https://www.canva.com/design/%s/edit" % did) if did else _la_link_canva(d.get("edit_url") or d.get("view_url"))
    if not edit:
        return None
    so = d.get("so_trang")
    return {"design_id": did or None, "edit_url": edit, "view_url": _la_link_canva(d.get("view_url")) or None,
            "so_trang": so if isinstance(so, int) else None, "ten": str(d.get("ten") or "")[:120],
            "nguon": str(d.get("nguon") or "")[:30], "lay_lai": d.get("lay_lai") is True}


# ---------------------------------------------------------------- kho theme Canva (fen 10/11 "thêm trong app kho canva theme")
# Theme = 1 thiết kế Canva làm mẫu (fen tự làm, hoặc mẫu Canva có sẵn đã mở / copy về Canva của mình). Dựng bằng Canva mà chọn theme
# thì Claude lấy trang của theme thay cho mẫu của kênh. Lưu ở theme-canva.json (riêng từng máy, không lên git); ảnh xem trước ở theme-canva/.
THEME_CV_FILE = os.path.join(APP, "theme-canva.json")
THEME_CV_ANH = os.path.join(APP, "theme-canva")
THEME_DANG = [["so-sanh", "So sánh 2 máy"], ["top", "Top / danh sách máy"], ["meo", "Mẹo / lỗi"], ["gia", "Giới thiệu máy / bảng giá"], ["khac", "Khác"]]
# fen 14/11 12h13 "theme theo mùa": theme Black Friday / Christmas / Tết… chỉ hiện để chọn quanh mùa đó, hết mùa tự ẩn (Kho theme vẫn
# giữ, có nút hiện), tới mùa năm sau tự hiện lại. Mùa đoán theo tên theme; fen chỉnh ở ⋯ → Thông tin (t["mua"]: key | "" = cả năm).
# key: (tên, chữ trong tên theme, (tháng, ngày) từ, (tháng, ngày) đến); Tết theo âm lịch: 35 ngày trước mùng 1 tới mùng 10.
MUA = {
    "black-friday": ("Black Friday", r"black\s*friday|cyber\s*monday", (11, 10), (12, 2)),
    "christmas": ("Christmas", r"christmas|x-?mas|noel|gi[aá]ng\s*sinh", (11, 1), (12, 26)),     # fen 14/11 21h35 chọn "Noel từ 1/11" (trước 20/11)
    "tet": ("Tết", r"\bt[eế]t\b|lunar\s*new\s*year", None, None),
    "valentine": ("Valentine", r"valentine", (2, 1), (2, 15)),
    "halloween": ("Halloween", r"halloween", (10, 15), (11, 1)),
}
TET_MUNG_1 = {2026: (2, 17), 2027: (2, 6), 2028: (1, 26), 2029: (2, 13), 2030: (2, 3), 2031: (1, 23), 2032: (2, 11), 2033: (1, 31)}


def _doan_mua(ten):
    import unicodedata
    s = unicodedata.normalize("NFC", str(ten or ""))
    return next((k for k, v in MUA.items() if re.search(v[1], s, re.I)), None)


def mua_cua(t):
    """Mùa của theme: fen chọn (t["mua"], "" = cả năm) hoặc đoán theo tên. None = cả năm."""
    if "mua" in t:
        return t["mua"] if t["mua"] in MUA else None
    return _doan_mua(t.get("ten"))


def mua_khoang(k, hom=None):
    """Khoảng ngày (date từ, date đến) của mùa k đang diễn ra hoặc sắp tới nhất; không biết (Tết quá bảng) thì None."""
    import datetime
    hom = hom or datetime.date.today()
    ds = []
    if k == "tet":
        for y, (th, ng) in TET_MUNG_1.items():
            m1 = datetime.date(y, th, ng)
            ds.append((m1 - datetime.timedelta(days=35), m1 + datetime.timedelta(days=9)))
    elif k in MUA:
        (th1, ng1), (th2, ng2) = MUA[k][2], MUA[k][3]
        for y in (hom.year - 1, hom.year, hom.year + 1):
            a = datetime.date(y, th1, ng1)
            b = datetime.date(y + (1 if (th2, ng2) < (th1, ng1) else 0), th2, ng2)
            ds.append((a, b))
    ds = sorted(x for x in ds if x[1] >= hom)
    return ds[0] if ds else None


def theme_ngoai_mua(t, hom=None):
    """Theme có mùa mà hôm nay ngoài mùa (ẩn ở chỗ chọn theme, app không tự chọn)."""
    import datetime
    k = mua_cua(t or {})
    w = mua_khoang(k, hom) if k else None
    return bool(w) and not (w[0] <= (hom or datetime.date.today()) <= w[1])


def _mua_ra(t):
    k = mua_cua(t)
    w = mua_khoang(k) if k else None
    return {"mua": k or "", "mua_ten": MUA[k][0] if k else "", "mua_chon": "mua" in t, "mua_doan": _doan_mua(t.get("ten")) or "",
            "mua_tu": w[0].strftime("%d/%m") if w else "", "mua_den": w[1].strftime("%d/%m") if w else "", "ngoai_mua": theme_ngoai_mua(t)}


THEME_KHOA = threading.Lock()
THEME_XEM = {}      # id -> {"tt": dang|ok|loi, "t", "ghi"}
# fen 10/11 13h11 "kho theme không lấy về luôn được hả hay phải nhập link": thư mục Canva "POLY Theme" = kho theme.
# Fen bỏ thiết kế (mẫu có sẵn đã bấm dùng, hay tự làm) vào thư mục đó, app tự lấy về (mở Kho theme quá 30 phút thì tự đồng bộ).
THEME_DB = {"tt": "", "t": 0, "ghi": "", "moi": 0}
# 13/11: 2 lệnh lấy theme tới cùng lúc (mở Kho theme ở 2 cửa sổ) cùng qua được bước kiểm "đang lấy" -> Claude chạy 2 lần. Khoá bước kiểm + đánh dấu.
THEME_BAT_KHOA = threading.Lock()
# fen 10/11 13h20 "cho custom theme trong kho": nhân bản theme thành theme mới + chỉnh cơ bản ngay trong app (màu chủ đạo, màu nền,
# thay chữ, ghi chú) -> 1 lượt Claude (sonnet) làm trên Canva. Chỉnh theme có sẵn: copy bản cũ vào thư mục "POLY Theme cũ" trước.
THEME_SUA = {}      # id theme gốc -> {"tt": dang|ok|loi, "t", "ghi", "kieu": nhan-ban|sua}
_HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")


def _theme_yeu_cau(data):
    ds = []
    if _HEX.match(str(data.get("mau_chinh") or "")):
        ds.append("- Màu chủ đạo / màu nhấn (khung nhãn, nút, gạch trang trí, chữ tiêu đề có màu): đổi sang %s." % data["mau_chinh"])
    if _HEX.match(str(data.get("mau_nen") or "")):
        ds.append("- Màu nền các trang: đổi sang %s." % data["mau_nen"])
    for x in (data.get("thay_chu") or [])[:12]:
        if isinstance(x, (list, tuple)) and len(x) == 2 and str(x[0]).strip():
            ds.append('- Thay chữ "%s" thành "%s" ở mọi trang.' % (short(str(x[0]).strip(), 80), short(str(x[1]).strip(), 120)))
    for x in (data.get("sua_o") or [])[:80]:       # ô chữ fen sửa thẳng trong app (bảng các trang)
        if not isinstance(x, dict) or not isinstance(x.get("trang"), int) or not str(x.get("id") or "").strip():
            continue
        cu, moi = str(x.get("cu") or ""), str(x.get("moi") or "")
        if cu == moi:
            continue
        ds.append('- Trang %d, ô chữ %s: đổi thành đúng %s (chữ cũ: %s).' % (
            x["trang"], short(str(x["id"]).strip(), 60), json.dumps(moi[:400], ensure_ascii=False), json.dumps(cu[:400], ensure_ascii=False)))
    ghi = re.sub(r"\s+", " ", str(data.get("ghi") or "")).strip()[:600]
    if ghi:
        ds.append("- Ghi chú của fen: " + ghi)
    return ds


def theme_goi_y(kenh, chu):
    """Theme hợp kênh + dạng bài (đoán theo chủ đề / dòng đầu brief); nhiều theme cùng dạng thì lấy theme mới nhất. Không có thì None (dùng mẫu kênh)."""
    dg = _doan_dang(short(re.sub(r"\s+", " ", chu or ""), 300))
    if not dg:
        return None
    ds = [t for t in theme_cv_ds(kenh) if dg in (t.get("dang") or []) and not (t.get("nguon") == "kho-chung" and not t.get("chia_se"))
          and theme_thay(t) and not theme_ngoai_mua(t)]       # fen 14/11: theme hết mùa không tự chọn
    return max(ds, key=lambda t: t.get("t") or 0) if ds else None


def theme_mo_ta(tid):
    """Khối "Theme Canva" cho lệnh Viết brief / Chat sửa brief (fen 10/11 15h24: brief phải biết theme đã chọn)."""
    t = theme_cv_tim(tid) if tid else None
    if not t:
        return "Theme: không dùng theme (dựng như thường)."
    ten_dang = dict(THEME_DANG)
    dong = ['Theme Canva fen chọn: "%s"%s%s. Brief viết vừa khung theme này: số slide và kiểu từng slide theo các trang của theme '
            '(bìa, trang nội dung dùng lại được nhiều lần, trang cuối), chữ mỗi slide vừa các ô chữ của trang tương ứng (đếm số chữ ô mẫu), '
            'không thêm kiểu slide theme không có. Dạng bài của theme khác chủ đề thì vẫn viết đúng chủ đề, chỉ mượn khung.'
            % (t.get("ten") or "", " · dạng " + ", ".join(ten_dang.get(d, d) for d in t.get("dang") or []) if t.get("dang") else "",
               " · %d trang" % t["so_trang"] if isinstance(t.get("so_trang"), int) else "")]
    d = read_json(os.path.join(_theme_trang_dir(t["id"]), "trang.json"), None) or {}
    if d.get("trang") and not d.get("het"):
        for tr in d["trang"][:12]:
            o = [x for x in (tr.get("o") or []) if str(x.get("chu") or "").strip()]
            dong.append("- Trang %d: %s" % (tr.get("so"), " | ".join('"%s" (%d chữ)' % (short(re.sub(r"\s+", " ", x["chu"]).strip(), 60), len(x["chu"].split()))
                                                             for x in o[:6]) or "(không có chữ, trang ảnh)"))
    return "\n".join(dong)[:2500]


def _bai_dung_theme(tid):
    """Bài đang dựng / hẹn / xếp hàng dùng theme tid (để không chỉnh thiết kế theme giữa chừng)."""
    for j in list_jobs():
        th = j.get("theme_canva") if isinstance(j.get("theme_canva"), dict) else {}
        if th.get("id") == tid and j.get("status") in ("dang-chay", "hen"):
            return j
    return None


def theme_sua(data):
    """POST /api/theme-canva {nhan_ban|chinh: {id, ten, kenh, dang, mau_chinh, mau_nen, thay_chu: [[cũ, mới]], ghi}}."""
    kieu = "nhan-ban" if data.get("nhan_ban") else "sua"
    x = data.get("nhan_ban") or data.get("chinh") or {}
    t = theme_cv_tim(x.get("id"))
    if not t:
        raise ValueError("Không thấy theme")
    if (THEME_SUA.get(t["id"]) or {}).get("tt") == "dang" and now() - THEME_SUA[t["id"]].get("t", 0) < 1200:
        raise ValueError("Theme này đang được chỉnh, chờ xong đã")
    if kieu == "sua":
        dung = _bai_dung_theme(t["id"])
        if dung:
            raise ValueError('Bài "%s" đang dựng / hẹn dựng bằng theme này: chờ bài xong rồi chỉnh (hoặc bấm Nhân bản để chỉnh bản khác)'
                             % short(dung.get("tieu_de") or dung.get("ten_bai") or dung["id"], 40))
    if kieu == "sua" and t.get("nguon") == "kho-chung":
        raise ValueError("Theme lấy từ kho chung là thiết kế của fen: bấm Nhân bản để có bản riêng rồi chỉnh bản đó")
    yc = _theme_yeu_cau(x)
    if kieu == "sua" and not yc and not (x.get("ten") or "").strip():
        raise ValueError("Chưa chọn chỉnh gì")
    cmd = resolve_claude()
    if not cmd:
        raise ValueError("Không tìm thấy Claude Code trên máy. Bấm Kiểm lại ở góc trên.")
    ten_moi = short(str(x.get("ten") or "").strip(), 60) or (t["ten"] + (" (bản 2)" if kieu == "nhan-ban" else ""))
    kenh = x.get("kenh") if x.get("kenh") in CFG["kenh"] else ("" if "kenh" in x else t.get("kenh", ""))
    dang = [d for d in (x.get("dang") or t.get("dang") or []) if d in dict(THEME_DANG)]
    THEME_SUA[t["id"]] = {"tt": "dang", "t": now(), "ghi": "", "kieu": kieu}
    threading.Thread(target=_theme_sua_chay, args=(cmd, dict(t), kieu, yc, ten_moi, kenh, dang, x.get("_may") if kieu == "nhan-ban" else None),
                     daemon=True).start()


def _theme_sua_chay(cmd, t, kieu, yc, ten_moi, kenh, dang, may=None):
    os.makedirs(THEME_CV_ANH, exist_ok=True)
    id_moi = ("t" + uuid.uuid4().hex[:8]) if kieu == "nhan-ban" else t["id"]
    anh = os.path.join(THEME_CV_ANH, "%s.png" % id_moi)
    tm = CFG.get("theme_thu_muc") or "POLY Theme"
    if kieu == "nhan-ban":
        viec, b1 = "Nhân bản", ('copy-design mã %s (mọi trang) ra thiết kế mới X. search-folders "%s" (ownership owned; chưa có thì create-folder tên đó, '
                                'parent_folder_id "root") rồi move-item-to-folder X vào đó. Theme gốc giữ nguyên, không sửa.' % (t["ma"], tm))
    else:
        viec, b1 = "Chỉnh", ('Cất bản cũ trước khi sửa: copy-design mã %s ra bản sao, search-folders "%s cũ" (chưa có thì create-folder tên đó, parent '
                             '"root"), move-item-to-folder bản sao vào đó, đặt tên bản sao "%s (bản cũ %s)". X là chính thiết kế %s.'
                             % (t["ma"], tm, t.get("ten") or "theme", time.strftime("%d-%m %H:%M"), t["ma"]))
    lenh = fill(read_prompt("theme-canva-sua.txt"), {
        "viec": viec, "buoc1": b1, "link": t["link"], "ma": t["ma"], "ten": t.get("ten") or "", "thu_muc": tm, "thu_muc_cu": tm + " cũ",
        "ten_moi": ten_moi, "anh": anh.replace("\\", "/"), "yeu_cau": "\n".join(yc) or "(không chỉnh gì, chỉ " + ("nhân bản" if kieu == "nhan-ban" else "đổi tên") + ")"})
    args = cmd + ["-p", "--output-format", "stream-json", "--verbose", "--model", "sonnet", "--max-turns", "80",
                  "--allowedTools", "mcp__claude_ai_Canva", "Bash(curl *)", "Bash(python *)"]
    env = env_claude()
    if IS_MAC:
        mac_env(env)
    kw = {"creationflags": CREATE_NO_WINDOW} if IS_WIN else {}
    kq, ghi = "", ""
    try:
        p = subprocess.Popen(args, cwd=APP, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, **kw)
        try:
            out, _ = p.communicate(lenh.encode("utf-8"), timeout=1200)
        except subprocess.TimeoutExpired:
            p.kill()
            out, _ = p.communicate()
            ghi = "quá 20 phút"
        for line in (out or b"").decode("utf-8", "replace").splitlines():
            try:
                o = json.loads(line)
            except Exception:
                continue
            if o.get("type") == "result":
                kq = str(o.get("result") or "")
                ghi_dung("theme-sua:" + str(o.get("session_id") or now()), now(), _so(o.get("total_cost_usd")), _dung_model(o), "theme-sua")
    except Exception as e:
        ghi = str(e)
    m = re.search(r"THEME_OK\s*(\{.*?\})", kq)
    info = {}
    if m:
        try:
            info = json.loads(m.group(1))
        except Exception:
            info = {}
    ma = str(info.get("ma") or "")
    gm = re.search(r"GHI\s*:\s*(.+)", kq)
    if not re.fullmatch(r"D[A-Za-z0-9_-]{10}", ma):
        hm = han_muc_text(kq)
        loi = ghi or (han_muc_ly_do() if hm else "") or (re.sub(r"^.*THEME_LOI\s*", "", kq, flags=re.S).strip()[:160] if "THEME_LOI" in kq else short(kq or "Claude không trả kết quả", 160))
        if hm:
            han_muc_ghi(hm[0], hm[1])
        THEME_SUA[t["id"]] = {"tt": "loi", "t": now(), "ghi": loi, "kieu": kieu}
        log("theme %s %s loi: %s" % (t["id"], kieu, loi))
        return
    with THEME_KHOA:
        doc = _theme_doc()
        if kieu == "nhan-ban":
            doc["ds"].append({"id": id_moi, "ma": ma, "link": "https://www.canva.com/design/%s/edit" % ma, "ten": ten_moi, "kenh": kenh,
                              "dang": dang, "so_trang": info.get("so_trang") if isinstance(info.get("so_trang"), int) else t.get("so_trang"),
                              "t": now(), "nguon": "nhan-ban", "goc": t["id"]})
            if may:
                doc["ds"][-1]["may"] = may
        else:
            for y in doc["ds"]:
                if y.get("id") == t["id"]:
                    y["ten"] = ten_moi
                    if isinstance(info.get("so_trang"), int):
                        y["so_trang"] = info["so_trang"]
                    y["sua_luc"] = now()
        write_json(THEME_CV_FILE, doc)
    if kieu != "nhan-ban":
        ft = os.path.join(_theme_trang_dir(t["id"]), "trang.json")
        dt = read_json(ft, None)
        if isinstance(dt, dict) and dt.get("trang"):
            dt["het"] = True
            write_json(ft, dt)
    THEME_SUA[t["id"]] = {"tt": "ok", "t": now(), "ghi": short(gm.group(1).strip(), 200) if gm else "", "kieu": kieu, "moi": id_moi}
    _kho_chung_doi()
    log("theme %s %s xong -> %s" % (t["id"], kieu, ma))


def _doan_dang(x):
    x = (x or "").lower()
    if re.search(r"\btop\s*\d|danh sách|\b\d+\s*(máy|laptop|ipad)\b", x):
        return "top"
    if re.search(r"\bhay\b|\bvs\b|so sánh|compare", x):
        return "so-sanh"
    if re.search(r"bảng giá|\bgiá\b|giới thiệu|review|price|product", x):
        return "gia"
    if re.search(r"mẹo|cách|lỗi|trick|tip|thủ thuật|how to", x):
        return "meo"
    return ""


def theme_dong_bo_bat(ep=False):
    with THEME_BAT_KHOA:
        if THEME_DB.get("tt") == "dang" and now() - THEME_DB.get("t", 0) < 300:
            return
        if not ep and now() - THEME_DB.get("t", 0) < 1800 and THEME_DB.get("tt") == "ok":
            return
        cmd = resolve_claude()
        if not cmd:
            THEME_DB.update({"tt": "loi", "t": now(), "ghi": "chưa có Claude Code"})
            return
        THEME_DB.update({"tt": "dang", "t": now(), "ghi": "", "moi": 0})
    threading.Thread(target=_theme_dong_bo_chay, args=(cmd,), daemon=True).start()


def _theme_dong_bo_chay(cmd):
    """1 lượt haiku: liệt kê thiết kế trong thư mục Canva "POLY Theme"; thêm theme mới, bỏ theme đã rời thư mục.
    Ảnh xem trước lấy sau, từng theme (xuất trang 1): ảnh thu nhỏ của list-folder-items là link trang web, không phải ảnh."""
    os.makedirs(THEME_CV_ANH, exist_ok=True)
    tm = CFG.get("theme_thu_muc") or "POLY Theme"
    lenh = fill(read_prompt("theme-canva-dong-bo.txt"), {"thu_muc": tm})
    args = cmd + ["-p", "--output-format", "stream-json", "--verbose", "--model", "haiku", "--max-turns", "40",
                  "--allowedTools", "mcp__claude_ai_Canva", "Bash(python *)"]
    env = env_claude()
    if IS_MAC:
        mac_env(env)
    kw = {"creationflags": CREATE_NO_WINDOW} if IS_WIN else {}
    kq, ghi = "", ""
    try:
        p = subprocess.Popen(args, cwd=APP, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, **kw)
        try:
            out, _ = p.communicate(lenh.encode("utf-8"), timeout=300)
        except subprocess.TimeoutExpired:
            p.kill()
            out, _ = p.communicate()
            ghi = "quá 5 phút"
        for line in (out or b"").decode("utf-8", "replace").splitlines():
            try:
                o = json.loads(line)
            except Exception:
                continue
            if o.get("type") == "result":
                kq = str(o.get("result") or "")
                ghi_dung("theme-dong-bo:" + str(o.get("session_id") or now()), now(), _so(o.get("total_cost_usd")), _dung_model(o), "theme-dong-bo")
    except Exception as e:
        ghi = str(e)
    m = re.search(r"THEME_DS\s*(\[.*\])", kq, re.S)
    ds = None
    if m:
        try:
            ds = json.loads(m.group(1))
        except Exception:
            ds = None
    if not isinstance(ds, list):
        hm = han_muc_text(kq)
        if hm:
            han_muc_ghi(hm[0], hm[1])
        loi = ghi or (han_muc_ly_do() if hm else "") or (re.sub(r"^.*THEME_LOI\s*", "", kq, flags=re.S).strip()[:160] if "THEME_LOI" in kq else short(kq or "không đọc được thư mục", 160))
        THEME_DB.update({"tt": "loi", "t": now(), "ghi": loi})
        if "Chưa nối được Canva" in kq:
            canva_ghi_tt("chua", "Lấy kho theme", kq)
        log("theme dong bo loi: %s" % loi)
        return
    moi = 0
    with THEME_KHOA:
        doc = _theme_doc()
        co = {}
        for t in doc["ds"]:
            co.setdefault(t.get("ma"), t)
        trong = set()
        for x in ds:
            ma = str((x or {}).get("ma") or "")
            if not re.fullmatch(r"D[A-Za-z0-9_-]{10}", ma):
                continue
            trong.add(ma)
            ten = short(str(x.get("ten") or "Theme"), 60)
            t = co.get(ma)
            if t is None:
                dg = _doan_dang(ten)
                t = {"id": "t" + uuid.uuid4().hex[:8], "ma": ma, "link": "https://www.canva.com/design/%s/edit" % ma, "ten": ten,
                     "kenh": "ipad" if re.search(r"ipad", ten, re.I) else "laptop" if re.search(r"laptop|macbook", ten, re.I) else "",
                     "dang": [dg] if dg else [], "t": now(), "nguon": "thu-muc"}
                doc["ds"].append(t)
                moi += 1
            elif t.get("an") and t.get("nguon") == "thu-muc" and not t.get("bo"):
                t.pop("an", None)        # fen bỏ lại vào thư mục (theme fen bấm Bỏ thì không tự hiện lại)
                moi += 1
            if isinstance(x.get("so_trang"), int):
                t["so_trang"] = x["so_trang"]
            src = os.path.join(THEME_CV_ANH, ma + ".png")      # bản cũ của lệnh có tải ảnh thu nhỏ: chỉ nhận khi đúng là ảnh
            if os.path.isfile(src):
                try:
                    if _la_anh(src):
                        os.replace(src, os.path.join(THEME_CV_ANH, t["id"] + ".png"))
                    else:
                        bo = os.path.join(APP, "_to_delete", "theme-canva-loi")
                        os.makedirs(bo, exist_ok=True)
                        shutil.move(src, os.path.join(bo, "%s-%d.html" % (ma, int(now()))))
                except OSError:
                    pass
        for t in doc["ds"]:      # theme lấy từ thư mục mà fen đã đưa ra khỏi thư mục: ẩn (không xoá)
            if t.get("nguon") != "thu-muc":
                continue
            if t.get("ma") in trong:
                t.pop("vang", None)
            elif not t.get("an"):
                # 13/11: lượt haiku có lần chỉ liệt kê 3/7 thiết kế -> ẩn nhầm 4 theme. Chỉ ẩn khi 2 lượt liền nhau đều không thấy.
                t["vang"] = int(t.get("vang") or 0) + 1
                if t["vang"] >= 2:
                    t["an"] = now()
                    t.pop("vang", None)
        write_json(THEME_CV_FILE, doc)
    THEME_DB.update({"tt": "ok", "t": now(), "ghi": "", "moi": moi, "so": len(trong)})
    log("theme dong bo: %d thiet ke trong thu muc, %d moi" % (len(trong), moi))
    _kho_chung_doi()
    threading.Thread(target=_theme_anh_thieu, daemon=True).start()      # ảnh xem trước: xuất trang 1 từng theme


def _la_anh(f):
    """File đúng là ảnh (PNG / JPG / WebP)? 10/11: ảnh thu nhỏ của list-folder-items là link design.canva.ai, tải về ra trang HTML."""
    try:
        with open(f, "rb") as fh:
            h = fh.read(12)
    except OSError:
        return False
    return h.startswith(b"\x89PNG") or h[:3] == b"\xff\xd8\xff" or (h[:4] == b"RIFF" and h[8:12] == b"WEBP")


def _theme_anh_thieu():
    """Theme chưa có ảnh xem trước đúng: lấy lần lượt từng cái (xuất trang 1 qua export-design), không chạy song song."""
    cmd = resolve_claude()
    if not cmd:
        return
    ds = [t for t in theme_cv_ds() if not _la_anh(os.path.join(THEME_CV_ANH, "%s.png" % t["id"])) and (THEME_XEM.get(t["id"]) or {}).get("tt") != "dang"]
    for t in ds:
        THEME_XEM[t["id"]] = {"tt": "dang", "t": now(), "ghi": ""}
    for t in ds:
        THEME_XEM[t["id"]]["t"] = now()
        _theme_xem_chay(cmd, dict(t))


def _theme_doc():
    d = read_json(THEME_CV_FILE, None)
    return d if isinstance(d, dict) and isinstance(d.get("ds"), list) else {"ds": []}


def theme_cv_ds(kenh=None, ca_an=False):
    ds = [t for t in _theme_doc()["ds"] if isinstance(t, dict) and (ca_an or not t.get("an"))]
    if kenh:
        ds = [t for t in ds if not t.get("kenh") or t.get("kenh") == kenh]
    return ds


def theme_cv_tim(tid):
    return next((t for t in theme_cv_ds() if t.get("id") == tid), None) if tid else None


def theme_thay(t, may=None):
    """Mỗi máy 1 bộ theme riêng (fen 12/11 19h35 "chỉ sài trên kho chung, mỗi máy sẽ có 1 template sáng tạo tự làm riêng" → "Fen chọn
    theme vào kho chung"). Máy shop (may=None): theme của máy shop + theme tải từ kho chung (Drive). Máy dùng chung X: theme fen đã
    bấm "Vào kho chung" (kc) + theme tải từ kho chung + theme máy X tự thêm / nhân bản (may = X)."""
    if not t:
        return False
    if t.get("nguon") == "kho-chung":
        return True
    if may:
        return t.get("may") == may or (bool(t.get("kc")) and not t.get("may"))
    return not t.get("may")


def theme_cua(t, may=None):
    """Theme máy này được sửa / bỏ / chỉnh (theme kho chung của máy shop: máy khác chỉ dùng + nhân bản)."""
    return bool(t) and (t.get("may") or None) == (may or None) and not (may and t.get("nguon") == "kho-chung")


def theme_tim_cho(tid, may=None):
    t = theme_cv_tim(tid)
    return t if theme_thay(t, may) else None


def _theme_ra(t):
    o = {k: t.get(k) for k in ("id", "ten", "link", "ma", "kenh", "dang", "so_trang", "rong", "cao", "t")}
    f = os.path.join(THEME_CV_ANH, "%s.png" % t.get("id"))
    o["anh"] = ("/api/theme-canva/anh/%s?t=%d" % (t["id"], int(os.path.getmtime(f)))) if os.path.isfile(f) and _la_anh(f) else ""
    o["xem"] = THEME_XEM.get(t.get("id"))
    o["sua"] = THEME_SUA.get(t.get("id"))
    o["goc"] = t.get("goc")
    o["nguon"] = t.get("nguon") or ""
    o["kc"] = bool(t.get("kc")) or t.get("nguon") == "kho-chung"
    o["may"] = t.get("may") or ""
    o["link_chia_se"] = t.get("link_chia_se") or ""
    o["chia_se"] = bool(t.get("link_chia_se") or t.get("chia_se"))
    o.update(_mua_ra(t))          # fen 14/11 theme theo mùa: mua, mua_ten, mua_tu / mua_den (dd/mm), ngoai_mua
    return o


def theme_cv(data=None, may=None):
    """GET: {ds, dang}. POST {them:{link,ten,kenh,dang}} | {sua:{id,...}} | {xoa:id} | {xem:id} (lấy ảnh xem trước) | {kc:id, bat}.
    may: mã máy dùng chung (None = máy shop) — mỗi máy chỉ thấy / sửa theme của mình + kho chung (theme_thay / theme_cua)."""
    data = data or {}
    for k in ("xoa", "hien", "chinh", "sua"):          # mỗi máy chỉ sửa / bỏ theme của máy đó
        v = data.get(k)
        tid = v.get("id") if isinstance(v, dict) else v
        if v and not theme_cua(next((t for t in theme_cv_ds(ca_an=True) if t.get("id") == tid), None), may):
            raise ValueError("Theme kho chung chỉ máy shop sửa / bỏ được: bấm ⧉ Nhân bản để có bản riêng rồi chỉnh bản đó" if may
                             else "Không thấy theme")
    if may:
        for k in ("xem", "trang"):
            if data.get(k) and not theme_tim_cho(data.get(k), may):
                raise ValueError("Không thấy theme")
        if data.get("nhan_ban") and not theme_tim_cho((data.get("nhan_ban") or {}).get("id"), may):
            raise ValueError("Không thấy theme")
        if data.get("kc") or data.get("dong_bo"):
            data = {}                     # vào kho chung / lấy từ thư mục POLY Theme: chỉ máy shop
    elif data.get("kc"):
        with THEME_KHOA:
            doc = _theme_doc()
            t = next((y for y in doc["ds"] if y.get("id") == data["kc"] and not y.get("an") and not y.get("may")), None)
            if not t or t.get("nguon") == "kho-chung":
                raise ValueError("Không thấy theme")
            if data.get("bat", True):
                t["kc"] = True
            else:
                t.pop("kc", None)
            write_json(THEME_CV_FILE, doc)
        # 13/11 fen "tìm lỗi mất sao kho chung": ghi ngay từng lần bật / tắt (trước chỉ có dòng "kho chung dua" 15 giây sau)
        log("kho chung %s: %s %s" % ("bat" if data.get("bat", True) else "TAT", t["id"], short(str(t.get("ten") or ""), 50)))
    if data.get("nhan_ban"):
        data["nhan_ban"] = dict(data["nhan_ban"], _may=may)
    if data.get("them") or data.get("sua"):
        x = data.get("them") or data.get("sua")
        kenh = x.get("kenh") if x.get("kenh") in CFG["kenh"] else ""
        dang = [d for d in (x.get("dang") or []) if d in dict(THEME_DANG)]
        ten = short(str(x.get("ten") or "").strip(), 60)
        hien_lai = False
        with THEME_KHOA:
            doc = _theme_doc()
            if data.get("them"):
                link = _la_link_canva(str(x.get("link") or "").strip())
                m = _CANVA_ID.search(link)
                if not link or not m:
                    raise ValueError("Dán link thiết kế Canva (https://www.canva.com/design/D…/…)")
                if any(t.get("ma") == m.group(0) and not t.get("an") and theme_thay(t, may) for t in doc["ds"]):
                    raise ValueError("Thiết kế này đã có trong kho theme")
                cu = next((t for t in doc["ds"] if t.get("ma") == m.group(0) and (t.get("may") or None) == (may or None) and t.get("an")), None)
                if cu is not None:                  # theme fen đã bỏ: hiện lại
                    cu.pop("an", None)
                    cu.pop("bo", None)
                    if ten:
                        cu["ten"] = ten
                    cu["kenh"], cu["dang"] = kenh, dang
                    hien_lai = True
                    t = cu
                if not hien_lai:
                    t = {"id": "t" + uuid.uuid4().hex[:8], "ma": m.group(0), "link": "https://www.canva.com/design/%s/edit" % m.group(0),
                         "ten": ten or "Theme %d" % (len(doc["ds"]) + 1), "kenh": kenh, "dang": dang, "t": now()}
                    if may:
                        t["may"] = may
                    doc["ds"].append(t)
            else:
                t = next((y for y in doc["ds"] if y.get("id") == x.get("id") and not y.get("an")), None)
                if not t:
                    raise ValueError("Không thấy theme")
                if "mua" in x and x["mua"] != "auto" and x["mua"] != "" and x["mua"] not in MUA:
                    raise ValueError("Mùa không đúng")
                if ten:
                    t["ten"] = ten
                t["kenh"], t["dang"] = kenh, dang
                if "mua" in x:              # fen 14/11: "auto" = đoán theo tên, "" = cả năm, hoặc 1 mùa trong MUA
                    if x["mua"] == "auto":
                        t.pop("mua", None)
                    else:
                        t["mua"] = x["mua"]
                if "link_chia_se" in x:
                    v = _la_link_canva(str(x.get("link_chia_se") or "").strip()) if str(x.get("link_chia_se") or "").strip() else ""
                    if str(x.get("link_chia_se") or "").strip() and not v:
                        raise ValueError("Link chia sẻ: dán link Canva (https://www.canva.com/design/…)")
                    t["link_chia_se"] = v
            write_json(THEME_CV_FILE, doc)
        if data.get("them"):
            _theme_xem_bat(t)       # thêm xong tự lấy ảnh xem trước
    elif data.get("xoa"):
        with THEME_KHOA:
            doc = _theme_doc()
            for t in doc["ds"]:
                if t.get("id") == data["xoa"]:
                    t["an"] = now()          # không xoá hẳn: còn trong theme-canva.json
                    t["bo"] = True           # fen bấm Bỏ: lấy từ thư mục / kho chung cũng không tự hiện lại
            write_json(THEME_CV_FILE, doc)
    elif data.get("hien"):
        with THEME_KHOA:
            doc = _theme_doc()
            for t in doc["ds"]:
                if t.get("id") == data["hien"]:
                    t.pop("an", None)
                    t.pop("bo", None)
            write_json(THEME_CV_FILE, doc)
    elif data.get("xem"):
        t = theme_cv_tim(data["xem"])
        if not t:
            raise ValueError("Không thấy theme")
        _theme_xem_bat(t)
    elif data.get("dong_bo") and not may:
        theme_dong_bo_bat(ep=data.get("dong_bo") == "ep")
    elif data.get("nhan_ban") or data.get("chinh"):
        theme_sua(data)
    elif data.get("trang"):
        return theme_trang_bat(str(data["trang"]), ep=bool(data.get("ep")))
    if (data.get("them") or data.get("sua") or data.get("xoa") or data.get("hien") or data.get("kc")) and not may:
        _kho_chung_doi()
    elif not data and not may:
        kho_chung_tu_tai()        # mở Kho theme / Bài mới: máy khác tự lấy kho chung mới (tối đa 30 phút 1 lần)
    return {"ds": [_theme_ra(t) for t in theme_cv_ds() if theme_thay(t, may)], "dang": THEME_DANG, "db": dict(THEME_DB), "may": may or "",
            "mua_ds": [[k, v[0]] for k, v in MUA.items()],
            "bo_ds": [{"id": t["id"], "ten": t.get("ten") or ""} for t in theme_cv_ds(ca_an=True)
                      if t.get("an") and t.get("bo") and (t.get("may") or None) == (may or None)],
            "thu_muc": CFG.get("theme_thu_muc") or "POLY Theme"}


# ---- Kho theme chung trên Google Drive (fen 10/11 15h05 "lấy gg drive làm kho theme trực tiếp, ai cần bấm tải về trong app rồi là sài luôn";
# chọn: danh sách theme Canva chung). Theme vẫn nằm trên Canva; Drive giữ 1 file kho-theme-canva.json (tên, kênh, dạng, số trang,
# link Canva, ảnh bìa nhỏ). Máy fen (có Google Drive for Desktop) ghi thẳng vào thư mục Drive; máy khác tải bằng link chia sẻ
# công khai của file đó (không cần đăng nhập, không tốn lượt Claude).
KHO_CHUNG_TEN = "kho-theme-canva.json"
KHO_CHUNG_TM = "POLY Kho Theme"
KHO_CHUNG_TT = {"tai": {}, "dua": {}}


def kho_chung_drive():
    """Thư mục Google Drive trên máy (Drive for Desktop): <ổ>:\\My Drive (hoặc "Drive của tôi"), Mac ~/Library/CloudStorage/GoogleDrive-*."""
    cs = []
    if CFG.get("kho_chung_dir"):
        cs.append(os.path.dirname(CFG["kho_chung_dir"].rstrip("\\/")))
    if IS_WIN:
        for c in "GHIJKLMNOPQRSTUVWXYZDEF":
            for ten in ("My Drive", "Drive của tôi"):
                cs.append("%s:\\%s" % (c, ten))
    elif IS_MAC:
        import glob
        for g in sorted(glob.glob(os.path.expanduser("~/Library/CloudStorage/GoogleDrive-*"))):
            cs += [os.path.join(g, "My Drive"), os.path.join(g, "Drive của tôi")]
    for c in cs:
        try:
            if c and os.path.isdir(c):
                return c
        except OSError:
            continue
    return ""


def kho_chung_dir():
    if CFG.get("kho_chung_dir") and os.path.isdir(os.path.dirname(CFG["kho_chung_dir"].rstrip("\\/"))):
        return CFG["kho_chung_dir"]
    d = kho_chung_drive()
    return os.path.join(d, KHO_CHUNG_TM) if d else ""


def _kho_chung_url(link):
    link = (link or "").strip()
    m = re.search(r"drive\.google\.com/(?:file/d/|open\?id=|uc\?(?:[^#]*&)?id=)([A-Za-z0-9_-]{20,})", link) or \
        re.search(r"drive\.usercontent\.google\.com/.*[?&]id=([A-Za-z0-9_-]{20,})", link)
    if m:
        return "https://drive.usercontent.google.com/download?id=%s&export=download&confirm=t" % m.group(1)
    return link if re.match(r"https?://", link) else ""


def kho_chung_ra():
    d = kho_chung_dir()
    f = os.path.join(d, KHO_CHUNG_TEN) if d else ""
    return {"link": CFG.get("kho_chung_link") or "", "dir": d, "file": f, "co_drive": bool(d), "chu": bool(CFG.get("kho_chung_chu")),
            "co_file": bool(f and os.path.isfile(f)), "tai": dict(KHO_CHUNG_TT["tai"]), "dua": dict(KHO_CHUNG_TT["dua"])}


def kho_chung(data=None):
    """GET /api/kho-chung. POST {link} lưu link | {tai: true} tải về kho máy này | {dua: [id…] | true} đưa theme lên Drive."""
    data = data or {}
    if "link" in data:
        v = str(data.get("link") or "").strip()
        if v and not _kho_chung_url(v):
            raise ValueError("Dán link chia sẻ của file %s trên Google Drive (https://drive.google.com/file/d/…)" % KHO_CHUNG_TEN)
        save_cfg_keys({"kho_chung_link": v})
    if data.get("mo"):                                  # nút "Mở thư mục Drive" (bước chia sẻ file)
        d = kho_chung_dir()
        if not d:
            raise ValueError("Máy này chưa có ổ Google Drive")
        os.makedirs(d, exist_ok=True)
        mo_thu_muc(d)
    if data.get("dua"):
        kho_chung_dua(data["dua"])
        if not CFG.get("kho_chung_chu"):
            save_cfg_keys({"kho_chung_chu": True})      # máy fen bấm đưa lên = máy chính: từ giờ kho đổi là tự đưa
            CFG["kho_chung_chu"] = True
    if data.get("tai"):
        kho_chung_tai()
    return kho_chung_ra()


def _kho_chung_doi():
    """Kho theme máy này vừa đổi: máy chính thì tự đưa lên Drive."""
    try:
        kho_chung_tu_dua()
    except Exception:
        pass


def kho_chung_dua(chon):
    d = kho_chung_dir()
    if not d:
        raise ValueError("Máy này chưa có Google Drive cho máy tính (ổ Google Drive). Đưa lên kho chung làm ở máy shop.")
    os.makedirs(d, exist_ok=True)
    f = os.path.join(d, KHO_CHUNG_TEN)
    cu = read_json(f, None) if os.path.isfile(f) else None
    ds_cu = [x for x in ((cu or {}).get("ds") or []) if isinstance(x, dict) and x.get("ma")]
    cu_theo_ma = {x["ma"]: x for x in ds_cu}
    ds = [] if chon is True else [dict(x) for x in ds_cu]     # True: kho chung = đúng kho máy này
    theo_ma = {x["ma"]: x for x in ds}
    them = 0
    for t in theme_cv_ds():
        if t.get("nguon") == "kho-chung" or t.get("may") or (chon is True and not t.get("kc")) or \
                (chon is not True and t.get("id") not in (chon or [])):
            continue
        anh = ""
        fa = os.path.join(THEME_CV_ANH, "%s.png" % t["id"])
        if os.path.isfile(fa) and _la_anh(fa) and os.path.getsize(fa) < 900000:
            with open(fa, "rb") as fh:
                anh = base64.b64encode(fh.read()).decode("ascii")
        x = {"ma": t["ma"], "ten": t.get("ten") or "", "kenh": t.get("kenh") or "", "dang": t.get("dang") or [], "so_trang": t.get("so_trang"),
             "link": t.get("link_chia_se") or t.get("link"), "chia_se": bool(t.get("link_chia_se")), "anh": anh, "t": now()}
        if "mua" in t:            # fen chọn mùa tay (không có: máy khác tự đoán theo tên như máy shop)
            x["mua"] = t["mua"]
        c = cu_theo_ma.get(t["ma"])
        if c is None:
            them += 1
        elif all(c.get(k) == v for k, v in x.items() if k != "t"):
            x["t"] = c.get("t", x["t"])           # theme không đổi: giữ giờ cũ (để biết kho có đổi hay không)
        if t["ma"] not in theo_ma:
            ds.append(x)
            theo_ma[t["ma"]] = x
        else:
            theo_ma[t["ma"]].clear()
            theo_ma[t["ma"]].update(x)
    chua = sum(1 for x in ds if not x.get("chia_se"))
    if cu and cu.get("ver") == 1 and cu.get("ds") == ds:
        # fen 13/11 18h50 "tối ưu app": kho không đổi thì khỏi ghi lại (trước ghi mỗi lần đồng bộ, Drive phải tải lên lại; log còn báo "10 moi")
        KHO_CHUNG_TT["dua"] = {"tt": "ok", "t": now(), "so": len(ds), "moi": 0, "chua_chia_se": chua}
        log("kho chung dua: %d theme, khong doi -> khong ghi lai" % len(ds))
        return
    out = {"ver": 1, "t": now(), "ds": ds}
    with open(f, "w", encoding="utf-8") as fh:      # ghi đè tại chỗ: Drive giữ nguyên mã file nên link chia sẻ không đổi
        json.dump(out, fh, ensure_ascii=False)
    KHO_CHUNG_TT["dua"] = {"tt": "ok", "t": now(), "so": len(ds), "moi": them, "chua_chia_se": chua}
    log("kho chung dua: %d theme (%d moi) -> %s" % (len(ds), them, f))


KHO_CHUNG_HEN = {"t": None}


def kho_chung_tu_tai(ep=False):
    """Máy cài app (không phải máy chính của kho chung): tự tải kho chung, tối đa 1 lần / 30 phút (ép thì tải ngay)."""
    if CFG.get("kho_chung_chu") or not _kho_chung_url(CFG.get("kho_chung_link") or ""):
        return
    tt = KHO_CHUNG_TT.get("tai") or {}
    if tt.get("tt") == "dang" and now() - tt.get("t", 0) < 120:
        return
    if not ep and now() - tt.get("t", 0) < 1800:
        return
    KHO_CHUNG_TT["tai"] = dict(tt, tt="dang", t=now())

    def chay():
        try:
            kho_chung_tai()
        except Exception as e:
            if (KHO_CHUNG_TT.get("tai") or {}).get("tt") == "dang":
                KHO_CHUNG_TT["tai"] = {"tt": "loi", "t": now(), "ghi": short(str(e), 160)}
            log("kho chung tu tai loi: %s" % e)
    threading.Thread(target=chay, daemon=True).start()


def kho_chung_tu_dua():
    """Máy chính của kho chung (máy fen đã bấm Đưa kho lên Drive): kho đổi là tự đưa lên Drive, gom các thay đổi trong 15 giây."""
    if not CFG.get("kho_chung_chu") or not kho_chung_dir():
        return
    if KHO_CHUNG_HEN["t"] is not None:
        KHO_CHUNG_HEN["t"].cancel()

    def chay():
        KHO_CHUNG_HEN["t"] = None
        try:
            kho_chung_dua(True)
        except Exception as e:
            KHO_CHUNG_TT["dua"] = {"tt": "loi", "t": now(), "ghi": short(str(e), 160)}
            log("kho chung tu dua loi: %s" % e)
    KHO_CHUNG_HEN["t"] = threading.Timer(15, chay)
    KHO_CHUNG_HEN["t"].daemon = True
    KHO_CHUNG_HEN["t"].start()


def kho_chung_tai():
    url = _kho_chung_url(CFG.get("kho_chung_link") or "")
    if not url:
        raise ValueError("Chưa có link kho chung. Dán link file %s (fen gửi) vào ô Link kho chung." % KHO_CHUNG_TEN)
    import urllib.request
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 PolyDungBai"})
        with urllib.request.urlopen(req, timeout=40) as r:
            b = r.read(30 * 1024 * 1024)
    except Exception as e:
        KHO_CHUNG_TT["tai"] = {"tt": "loi", "t": now(), "ghi": "không tải được: %s" % short(str(e), 120)}
        raise ValueError("Không tải được kho chung (mạng hoặc link sai)")
    try:
        kho = json.loads(b.decode("utf-8-sig"))
    except Exception:
        KHO_CHUNG_TT["tai"] = {"tt": "loi", "t": now(), "ghi": "link chưa mở công khai"}
        raise ValueError("Link kho chung chưa mở cho mọi người: trên Google Drive, file %s → Chia sẻ → \"Bất kỳ ai có đường liên kết\"." % KHO_CHUNG_TEN)
    ds = [x for x in (kho.get("ds") or []) if isinstance(x, dict) and re.fullmatch(r"D[A-Za-z0-9_-]{10}", str(x.get("ma") or ""))]
    os.makedirs(THEME_CV_ANH, exist_ok=True)
    moi, co = 0, set()
    with THEME_KHOA:
        doc = _theme_doc()
        theo_ma = {}
        for t in doc["ds"]:
            theo_ma.setdefault(t.get("ma"), t)
        for x in ds:
            co.add(x["ma"])
            t = theo_ma.get(x["ma"])
            if t is not None and t.get("nguon") != "kho-chung":
                continue                 # thiết kế của chính máy này (thư mục POLY Theme / tự thêm): giữ bản của máy
            lk = str(x.get("link") or "")
            if not lk.startswith("https://www.canva.com/"):
                lk = "https://www.canva.com/design/%s/view" % x["ma"]
            if t is None:
                t = {"id": "t" + uuid.uuid4().hex[:8], "ma": x["ma"], "t": now(), "nguon": "kho-chung"}
                doc["ds"].append(t)
                moi += 1
            if not t.get("bo"):
                t.pop("an", None)
            t["chia_se"] = bool(x.get("chia_se"))
            t.update({"ten": short(str(x.get("ten") or "Theme"), 60), "link": lk, "kenh": x.get("kenh") if x.get("kenh") in CFG["kenh"] else "",
                      "dang": [k for k in (x.get("dang") or []) if k in dict(THEME_DANG)]})
            if isinstance(x.get("so_trang"), int):
                t["so_trang"] = x["so_trang"]
            if "mua" in x and (x["mua"] == "" or x["mua"] in MUA):
                t["mua"] = x["mua"]
            else:
                t.pop("mua", None)
            if x.get("anh"):
                try:
                    raw = base64.b64decode(x["anh"])
                    fa = os.path.join(THEME_CV_ANH, "%s.png" % t["id"])
                    with open(fa + ".tam", "wb") as fh:
                        fh.write(raw)
                    if _la_anh(fa + ".tam"):
                        os.replace(fa + ".tam", fa)
                    else:
                        os.remove(fa + ".tam")
                except Exception:
                    pass
        for t in doc["ds"]:              # theme fen đã bỏ khỏi kho chung: ẩn (không xoá)
            if t.get("nguon") == "kho-chung" and t.get("ma") not in co and not t.get("an"):
                t["an"] = now()
        write_json(THEME_CV_FILE, doc)
    KHO_CHUNG_TT["tai"] = {"tt": "ok", "t": now(), "so": len(ds), "moi": moi}
    log("kho chung tai: %d theme, %d moi" % (len(ds), moi))


def _theme_xem_bat(t):
    with THEME_BAT_KHOA:
        x = THEME_XEM.get(t["id"]) or {}
        if x.get("tt") == "dang" and now() - x.get("t", 0) < 240:
            return
        cmd = resolve_claude()
        if not cmd:
            THEME_XEM[t["id"]] = {"tt": "loi", "t": now(), "ghi": "chưa có Claude Code"}
            return
        THEME_XEM[t["id"]] = {"tt": "dang", "t": now(), "ghi": ""}
    threading.Thread(target=_theme_xem_chay, args=(cmd, dict(t)), daemon=True).start()


def _theme_xem_chay(cmd, t):
    """1 lượt haiku: đọc tên / số trang và xuất trang 1 làm ảnh xem trước (chỉ đọc + xuất, không sửa gì trên Canva)."""
    os.makedirs(THEME_CV_ANH, exist_ok=True)
    anh = os.path.join(THEME_CV_ANH, "%s.png" % t["id"])
    lenh = fill(read_prompt("theme-canva-xem.txt"), {"link": t["link"], "ma": t["ma"], "anh": anh.replace("\\", "/")})
    args = cmd + ["-p", "--output-format", "stream-json", "--verbose", "--model", "haiku", "--max-turns", "15",
                  "--allowedTools", "mcp__claude_ai_Canva", "Bash(curl *)", "Bash(python *)"]
    env = env_claude()
    if IS_MAC:
        mac_env(env)
    kw = {"creationflags": CREATE_NO_WINDOW} if IS_WIN else {}
    kq, ghi = "", ""
    try:
        p = subprocess.Popen(args, cwd=APP, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, **kw)
        try:
            out, _ = p.communicate(lenh.encode("utf-8"), timeout=240)
        except subprocess.TimeoutExpired:
            p.kill()
            out, _ = p.communicate()
            ghi = "quá 4 phút"
        for line in (out or b"").decode("utf-8", "replace").splitlines():
            try:
                o = json.loads(line)
            except Exception:
                continue
            if o.get("type") == "result":
                kq = str(o.get("result") or "")
                ghi_dung("theme-anh:" + str(o.get("session_id") or now()), now(), _so(o.get("total_cost_usd")), _dung_model(o), "theme-anh")
    except Exception as e:
        ghi = str(e)
    m = re.search(r"THEME_OK\s*(\{.*\})", kq)
    if m:
        try:
            info = json.loads(m.group(1))
        except Exception:
            info = {}
        with THEME_KHOA:
            doc = _theme_doc()
            for y in doc["ds"]:
                if y.get("id") == t["id"]:
                    for k in ("so_trang", "rong", "cao"):
                        if isinstance(info.get(k), (int, float)):
                            y[k] = int(info[k])
                    if info.get("ten") and y.get("ten", "").startswith("Theme "):
                        y["ten"] = short(str(info["ten"]), 60)
            write_json(THEME_CV_FILE, doc)
    ok = bool(m) and os.path.isfile(anh) and _la_anh(anh)
    hm = None if ok else han_muc_text(kq)
    if hm:
        han_muc_ghi(hm[0], hm[1])
    loi = ghi or (han_muc_ly_do() if hm else "") or (re.sub(r"^.*THEME_LOI\s*", "", kq, flags=re.S).strip()[:160] if "THEME_LOI" in kq else "") or ("" if ok else short(kq or "không ra ảnh", 160))
    THEME_XEM[t["id"]] = {"tt": "ok" if ok else "loi", "t": now(), "ghi": "" if ok else loi}
    if ok:
        _kho_chung_doi()          # ảnh bìa mới
    if "Chưa nối được Canva" in kq:
        canva_ghi_tt("chua", "Lấy ảnh theme", kq)
    log("theme canva %s xem: %s %s" % (t["id"], "ok" if ok else "loi", "" if ok else loi))


# ---- Chỉnh theme: tải đủ các trang (ảnh + từng ô chữ) để fen sửa chữ ngay trong app
# (fen 10/11 14h59 "không load template để sửa trực tiếp được hả" → chọn: tải trang, sửa chữ trong app).
# 1 lượt haiku chỉ đọc: read-design thumbnails + design_content (mở transaction rồi huỷ). App đọc thẳng kết quả công cụ
# trong stream-json, Claude không phải chép lại. Lưu ở theme-canva/<id>/trang.json + pNN.png.
THEME_TRANG = {}


def _theme_trang_dir(tid):
    return os.path.join(THEME_CV_ANH, tid)


def _theme_o_chu(els, ra):
    """Các ô chữ của 1 trang (cả ô nằm trong nhóm), theo thứ tự trên xuống, trái sang."""
    for e in els or []:
        if not isinstance(e, dict):
            continue
        if e.get("type") == "text" and e.get("locator_id"):
            vung = [r for r in (e.get("textRegions") or []) if isinstance(r, dict)]
            chu = "".join(str(r.get("characters") or "") for r in vung)
            if chu.strip():
                f = (vung[0].get("formatting") or {}) if vung else {}
                ra.append({"id": str(e["locator_id"]), "chu": chu, "vung": len(vung), "top": e.get("top") or 0, "left": e.get("left") or 0,
                           "w": e.get("width") or 0, "h": e.get("height") or 0, "co": f.get("fontSize"), "mau": f.get("color") or "",
                           "dam": f.get("fontWeight") == "bold", "can": f.get("textAlign") or "start", "dong": f.get("lineHeight")})
        for k in ("elements", "children"):
            if isinstance(e.get(k), list):
                _theme_o_chu(e[k], ra)
    return ra


def theme_trang_ra(tid):
    """GET /api/theme-canva/trang/<id>: {tt, ghi, het, trang: [{so, anh, o: [{id, chu, vung}]}]}."""
    x = dict(THEME_TRANG.get(tid) or {})
    d = read_json(os.path.join(_theme_trang_dir(tid), "trang.json"), None) or {}
    ds = []
    for tr in d.get("trang") or []:
        f = os.path.join(_theme_trang_dir(tid), "p%02d.png" % tr.get("so", 0))
        anh = ("/api/theme-canva/trang-anh/%s/%d?t=%d" % (tid, tr["so"], int(os.path.getmtime(f)))) if os.path.isfile(f) and _la_anh(f) else ""
        ds.append({"so": tr.get("so"), "anh": anh, "rong": tr.get("rong") or 1080, "cao": tr.get("cao") or 1440, "o": tr.get("o") or []})
    return {"tt": x.get("tt") or ("ok" if ds else ""), "ghi": x.get("ghi") or "", "t": d.get("t") or 0, "het": bool(d.get("het")), "trang": ds}


def theme_trang_bat(tid, ep=False):
    t = theme_cv_tim(tid)
    if not t:
        raise ValueError("Không thấy theme")
    x = THEME_TRANG.get(tid) or {}
    if x.get("tt") == "dang" and now() - x.get("t", 0) < 300:
        return theme_trang_ra(tid)
    d = read_json(os.path.join(_theme_trang_dir(tid), "trang.json"), None) or {}
    if d.get("trang") and not d.get("het") and not ep:
        return theme_trang_ra(tid)
    cmd = resolve_claude()
    if not cmd:
        raise ValueError("Không tìm thấy Claude Code trên máy. Bấm Kiểm lại ở góc trên.")
    THEME_TRANG[tid] = {"tt": "dang", "t": now(), "ghi": ""}
    threading.Thread(target=_theme_trang_chay, args=(cmd, dict(t)), daemon=True).start()
    return theme_trang_ra(tid)


def _theme_tai_anh(url, f):
    import urllib.request
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 PolyDungBai"})
        with urllib.request.urlopen(req, timeout=30) as r:
            b = r.read()
        tam = f + ".tam"
        with open(tam, "wb") as fh:
            fh.write(b)
        if _la_anh(tam):
            os.replace(tam, f)
            return True
        os.remove(tam)
    except Exception as e:
        log("theme trang tai anh loi: %s" % e)
    return False


def _theme_trang_chay(cmd, t):
    tid = t["id"]
    d = _theme_trang_dir(tid)
    os.makedirs(d, exist_ok=True)
    lenh = fill(read_prompt("theme-canva-trang.txt"), {"link": t["link"], "ma": t["ma"], "so_trang": t.get("so_trang") or "chưa biết"})
    args = cmd + ["-p", "--output-format", "stream-json", "--verbose", "--model", "haiku", "--max-turns", "25",
                  "--allowedTools", "mcp__claude_ai_Canva", "Bash(python *)"]
    env = env_claude()
    if IS_MAC:
        mac_env(env)
    kw = {"creationflags": CREATE_NO_WINDOW} if IS_WIN else {}
    kq, ghi = "", ""
    trang_id, anh, noi, co_trang = {}, {}, {}, {}     # id trang -> số trang; số trang -> url ảnh / danh sách ô / (rộng, cao)
    try:
        p = subprocess.Popen(args, cwd=APP, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, **kw)
        try:
            out, _ = p.communicate(lenh.encode("utf-8"), timeout=300)
        except subprocess.TimeoutExpired:
            p.kill()
            out, _ = p.communicate()
            ghi = "quá 5 phút"
        ket = []                                  # mọi kết quả công cụ (JSON) theo thứ tự
        for line in (out or b"").decode("utf-8", "replace").splitlines():
            try:
                o = json.loads(line)
            except Exception:
                continue
            if o.get("type") == "result":
                kq = str(o.get("result") or "")
                ghi_dung("theme-trang:" + str(o.get("session_id") or now()), now(), _so(o.get("total_cost_usd")), _dung_model(o), "theme-trang")
            if o.get("type") != "user":
                continue
            for b in ((o.get("message") or {}).get("content") or []):
                if not isinstance(b, dict) or b.get("type") != "tool_result":
                    continue
                res = b.get("content")
                if isinstance(res, list):
                    res = "".join(x.get("text", "") for x in res if isinstance(x, dict) and x.get("type") == "text")
                try:
                    j = json.loads(str(res or ""))
                except Exception:
                    continue
                if isinstance(j, dict):
                    ket.append(j)
        for j in ket:                              # lượt 1: số trang theo id trang + ảnh từng trang
            pm = j.get("page_metadata")
            if isinstance(pm, list):
                for x in pm:
                    if isinstance(x, dict) and x.get("id") and isinstance(x.get("index"), int):
                        trang_id[x["id"]] = x["index"]
            for x in j.get("thumbnails") or []:
                if isinstance(x, dict) and isinstance(x.get("page"), int) and re.match(r"https?://", str(x.get("url") or "")):
                    anh[x["page"]] = x["url"]
        for j in ket:                              # lượt 2: ô chữ (design_content trong transaction)
            dc = j.get("design_content")
            if not isinstance(dc, dict):
                continue
            pm = dc.get("page_metadata") or j.get("page_metadata")
            chiso = pm.get("returned_page_indices") if isinstance(pm, dict) else None
            for i, pg in enumerate(dc.get("pages") or []):
                if not isinstance(pg, dict):
                    continue
                so = trang_id.get(pg.get("id")) or (chiso[i] if isinstance(chiso, list) and i < len(chiso) and isinstance(chiso[i], int) else None)
                if not so:
                    continue
                o = _theme_o_chu(pg.get("elements"), [])
                o.sort(key=lambda z: (round(float(z["top"] or 0) / 20), float(z["left"] or 0)))
                dim = pg.get("dimensions") if isinstance(pg.get("dimensions"), dict) else {}
                co_trang[so] = (dim.get("width") or 1080, dim.get("height") or 1440)
                noi[so] = [{k: (round(z[k], 1) if isinstance(z[k], float) else z[k]) for k in ("id", "chu", "vung", "top", "left", "w", "h", "co", "mau", "dam", "can", "dong")} for z in o]
    except Exception as e:
        ghi = str(e)
    so_ds = sorted(set(noi) | set(anh))
    if not noi:
        hm = han_muc_text(kq)
        loi = ghi or (han_muc_ly_do() if hm else "") or (re.sub(r"^.*THEME_LOI\s*", "", kq, flags=re.S).strip()[:160] if "THEME_LOI" in kq else short(kq or "không đọc được các trang", 160))
        if hm:
            han_muc_ghi(hm[0], hm[1])
        if "Chưa nối được Canva" in kq:
            canva_ghi_tt("chua", "Tải trang theme", kq)
        THEME_TRANG[tid] = {"tt": "loi", "t": now(), "ghi": loi}
        log("theme %s trang loi: %s" % (tid, loi))
        return
    for so in so_ds:
        if anh.get(so):
            _theme_tai_anh(anh[so], os.path.join(d, "p%02d.png" % so))
    write_json(os.path.join(d, "trang.json"), {"t": now(), "ma": t["ma"], "trang": [{"so": so, "rong": (co_trang.get(so) or (1080, 1440))[0],
                                                                                      "cao": (co_trang.get(so) or (1080, 1440))[1], "o": noi.get(so) or []} for so in so_ds]})
    THEME_TRANG[tid] = {"tt": "ok", "t": now(), "ghi": ""}
    log("theme %s trang: %d trang, %d o chu" % (tid, len(so_ds), sum(len(v) for v in noi.values())))


# ---------------------------------------------------------------- theme Photoshop (kho chung)
# fen 12/11 20h57 "thiết kế template kho chung bằng photoshop" + "đừng 3d quá" (chọn: bộ phong cách): theme = màu, font, nền, thẻ phẳng
# (theme-ps/<id>/theme.json -> theme.jsx do theme-ps/tao.py tạo), bộ dựng ghép theme.jsx ngay sau thư viện (build.py --theme).
# Theme nằm trong thư mục app nên mọi máy dùng chung đều thấy, dùng được (kho chung); ảnh xem trước: theme-ps/<id>/xem/slide-0N.png.
THEME_PS_DIR = os.path.join(APP, "theme-ps")
_THEME_PS_ID = re.compile(r"[a-z0-9][a-z0-9-]{0,59}")


def theme_ps_ds():
    ds = []
    if not os.path.isdir(THEME_PS_DIR):
        return ds
    for ten in sorted(os.listdir(THEME_PS_DIR)):
        d = os.path.join(THEME_PS_DIR, ten)
        if not _THEME_PS_ID.fullmatch(ten) or not os.path.isfile(os.path.join(d, "theme.jsx")):
            continue
        t = read_json(os.path.join(d, "theme.json"), {}) or {}
        if not isinstance(t, dict):
            continue
        anh = []
        for n in (1, 2, 3):
            f = os.path.join(d, "xem", "slide-%02d.png" % n)
            if os.path.isfile(f) and _la_anh(f):
                anh.append("/api/theme-ps/anh/%s/%d?t=%d" % (ten, n, int(os.path.getmtime(f))))
        ds.append({"id": ten, "ten": str(t.get("ten") or ten)[:80], "kenh": t.get("kenh") if t.get("kenh") in CFG["kenh"] else "",
                   "mo_ta": str(t.get("mo_ta") or "")[:300], "anh": anh, "kc": True,
                   "kieu": str(t.get("kieu") or "")[:20] or ("glass" if t.get("nen_kieu") == "kinh" else "phẳng"),     # fen 21h26 "cho thêm theme kiểu glass"; 14/11 "ảnh thật"
                   "mau": ["#" + str(t[k]) for k in ("nen", "nhan", "vang") if re.fullmatch(r"[0-9A-Fa-f]{6}", str(t.get(k) or ""))],
                   "giu_kenh": t.get("dong_co") is False,       # fen 27/11 "Noel · Kiểu Poly": giữ kiểu bài kênh, theme chỉ thêm trang trí
                   **_mua_ra(dict(t, ten=t.get("ten") or ten))})      # fen 14/11 21h35 "kho theme phân theo mùa": theme Photoshop cũng có mùa (Noel…)
    return ds


def theme_ps_tim(tid):
    tid = str(tid or "")
    if not _THEME_PS_ID.fullmatch(tid):
        return None
    return next((t for t in theme_ps_ds() if t["id"] == tid), None)


def theme_ps_chep(job, t):
    """fen 11/12 17h19 "máy con chọn theme chạy lỗi ko ra hình": Claude Code chỉ cho đọc thư mục làm việc + --add-dir, thư mục theme
    của app (E:/Tool/poly-dung-bai/theme-ps) không nằm trong đó -> "chưa cấp quyền đọc luat-theme.md", Sonnet dừng (Opus trước đây
    đọc vòng bằng python). Chép luật theme + file .jsx / .json chữ (không ảnh) vào thư mục bài (đã được đọc) cho Claude đọc; lệnh build
    --theme vẫn trỏ file gốc (python đọc). Trả thư mục bản chép, lỗi thì "" (Claude vẫn thử file gốc như cũ)."""
    try:
        dich = os.path.join(job_dir(job["id"]), "theme-ps")
        os.makedirs(os.path.join(dich, t["id"]), exist_ok=True)
        for ten in os.listdir(THEME_PS_DIR):
            f = os.path.join(THEME_PS_DIR, ten)
            if os.path.isfile(f) and ten.lower().endswith((".md", ".jsx")) and os.path.getsize(f) < 400 * 1024:
                shutil.copyfile(f, os.path.join(dich, ten))
        for ten in ("theme.json", "theme.jsx"):
            f = os.path.join(THEME_PS_DIR, t["id"], ten)
            if os.path.isfile(f):
                shutil.copyfile(f, os.path.join(dich, t["id"], ten))
        return dich if os.path.isfile(os.path.join(dich, "luat-theme.md")) else ""
    except (OSError, KeyError) as e:
        log("theme ps: khong chep duoc ban doc cho %s: %s" % (job.get("id"), e))
        return ""


def theme_ps_bien(job):
    """Dòng {theme_ps} trong lệnh dựng Photoshop: không theme thì "(không)"."""
    th = job.get("theme_ps") if isinstance(job.get("theme_ps"), dict) else None
    t = theme_ps_tim((th or {}).get("id"))
    if not t:
        return "(không, dựng theo theme của kênh như thường)" if not th else \
            '(theme "%s" fen chọn đã bị bỏ khỏi kho: dựng theo theme của kênh như thường)' % short(th.get("ten") or "", 60)
    jsx = os.path.join(THEME_PS_DIR, t["id"], "theme.jsx").replace("\\", "/")
    luat = os.path.join(THEME_PS_DIR, "luat-theme.md").replace("\\", "/")
    ban = theme_ps_chep(job, t)
    if ban:
        luat = os.path.join(ban, "luat-theme.md").replace("\\", "/")
        doc = ("\nĐỌC theme ở bản chép trong thư mục bài: \"%s\" (luật theme, các file _*.jsx dùng chung, %s/theme.json + theme.jsx "
               "của theme này). KHÔNG đọc thư mục theme gốc của app (Claude không được cấp quyền đọc ở đó, đừng tìm cách đọc vòng); "
               "chỉ lệnh build mới trỏ file gốc qua --theme \"%s\"." % (ban.replace("\\", "/"), t["id"], jsx))
    else:
        doc = ""
    if t.get("giu_kenh"):
        return ('"%s" (kho chung, %s: %s)\n'
                "Dựng bằng theme này: đọc mục theme \"%s\" trong \"%s\" trước khi viết slide; ghép theme khi build: iPad thêm --theme \"%s\" vào lệnh ipad/build.py, "
                "Laptop thêm --theme \"%s\" vào lệnh code/build.py (mọi lần build, cả lần dựng lại). Theme này GIỮ NGUYÊN kiểu bài của kênh "
                "(màu, font, nền ảnh mờ, bg-thumb, khung, hiệu ứng, bìa theo luật kênh như bài không theme), chỉ tự thêm phần trang trí của theme: "
                "chừa trống chỗ trang trí ghi trong luật theme. Dặn agent thiết kế + agent duyệt: chấm theo luật kênh như thường, trang trí do theme tự thêm."
                % (t["ten"], t["kieu"], t["mo_ta"], t["ten"], luat, jsx, jsx)) + doc
    return ('"%s" (kho chung, %s: %s)\n'
            "Dựng bằng theme này: đọc \"%s\" trước khi viết slide; ghép theme khi build: iPad thêm --theme \"%s\" vào lệnh ipad/build.py, "
            "Laptop thêm --theme \"%s\" vào lệnh code/build.py (mọi lần build, cả lần dựng lại). Theme thắng phần màu, font, nền, thẻ, "
            "hiệu ứng của theme kênh (luật 15 nền ảnh mờ, phát sáng, kính mờ, bg-thumb không áp dụng); nội dung, bố cục, ảnh máy vẫn theo luật. "
            "Dặn agent thiết kế + agent duyệt: bài dùng theme Photoshop \"%s\" (đọc \"%s\"), chấm màu / font / nền theo theme, không theo theme kênh."
            % (t["ten"], t["kieu"], t["mo_ta"] or "nền phẳng", luat, jsx, jsx, t["ten"], luat)) + doc


def canva_bien(job):
    """Biến chung cho lệnh mẫu Canva (dựng, sửa, đưa lên)."""
    cv = canva_doc(job["id"]) or {}
    th = job.get("theme_canva") if isinstance(job.get("theme_canva"), dict) else None
    km = (job.get("khach") or {}).get("id")
    mau = (th or {}).get("link") or canva_mau(job["kenh"], km)
    khac = next((canva_mau(k, km) for k in CFG["kenh"] if k != job["kenh"] and canva_mau(k, km)), "")
    return {
        "mau": (mau + (' (theme "%s" fen chọn trong kho theme)' % th.get("ten") if th else "")) if mau else "(kênh này chưa có mẫu)",
        "mau_khung": mau or khac or "(chưa có mẫu nào: search-designs tìm thiết kế cỡ 1080x1440 của fen)",
        "thu_muc_canva": CFG.get("canva_thu_muc") or "POLY Dựng Bài",
        "canva_link": cv.get("edit_url") or "(chưa có)",
        "canva_id": cv.get("design_id") or "(chưa có)",
        "canva_json": os.path.join(job_dir(job["id"]), "canva.json").replace("\\", "/"),
    }


def canva_cai(data=None, may=None):
    """Kiểm máy > Canva: xem / lưu link thiết kế mẫu của từng kênh. Máy dùng chung: mẫu riêng của máy đó."""
    if data is not None:
        m = dict((((CFG.get("chung_may") or {}).get(may) or {}).get("canva_mau") if may else CFG.get("canva_mau")) or {})
        for k in CFG["kenh"]:
            if "mau_" + k not in data:
                continue
            v = (data.get("mau_" + k) or "").strip()
            if v and not _CANVA_LINK.match(v):
                raise ValueError("Mẫu %s: dán link thiết kế Canva (https://www.canva.com/design/...) hoặc mã thiết kế bắt đầu bằng D"
                                 % CFG["kenh"][k].get("ten", k))
            m[k] = v
        if may:
            ds = dict(CFG.get("chung_may") or {})
            if may in ds:
                ds[may] = dict(ds[may], canva_mau=m)
                save_cfg_keys({"chung_may": ds})
        else:
            save_cfg_keys({"canva_mau": m})
    return {"mau": {k: canva_mau(k, may) for k in CFG["kenh"]}, "thu_muc": CFG.get("canva_thu_muc") or "POLY Dựng Bài"}


def canva_chot(jid, job, run, res):
    """Lượt Canva (Đưa lên / Lấy lại) kết thúc: hỏng thì bài vẫn còn nguyên (status xong, ghi lỗi riêng ở canva_loi).
    Lấy lại: Claude tải trang về <bài>/_canva-moi; đủ trang mới đổi (slide cũ sang _to_delete), thiếu thì giữ slide cũ."""
    p = os.path.join(job_dir(jid), "canva.json")
    bat = run.get("started") or 0
    cv = os.path.isfile(p) and os.path.getmtime(p) >= bat and canva_doc(jid)   # Claude ghi trong lượt này
    lay = bool(run.get("lay"))
    viec = "Lấy lại từ Canva" if lay else "Đưa lên Canva"
    txt = re.sub(r"^\s*THU_MUC_BAI\s*=.*$", "", (res[-1]["text"] if res else "") or "", flags=re.M).strip()
    loi = "" if job["status"] == "xong" and cv else ("fen đã dừng" if job["status"] == "dung" else txt or run.get("ly_do") or "Claude chưa làm xong")
    f = job.get("thu_muc_bai")
    moi_dir = os.path.join(f, "_canva-moi") if f else ""
    if lay and not loi:
        moi = list_slides(moi_dir)
        so = cv.get("so_trang") or 0
        if not (so and [x["n"] for x in moi] == list(range(1, so + 1)) and all(x["mt"] >= bat - 1 for x in moi)):
            loi = "ảnh tải về chưa đủ (%d/%d trang)" % (len(moi), so)
        else:
            ts = time.strftime("%d%m-%H%M%S")
            try:
                bk = os.path.join(f, "_to_delete", "truoc-canva-" + ts)
                os.makedirs(bk, exist_ok=True)
                for x in list_slides(f):
                    shutil.move(x["path"], os.path.join(bk, x["name"]))
                for x in moi:
                    shutil.move(x["path"], os.path.join(f, "slide-%02d.png" % x["n"]))
                log("canva lay lai %s: %d slide (cu o %s)" % (jid, len(moi), bk))
            except OSError as e:
                log("canva lay lai loi %s: %s" % (jid, e))
                loi = "đổi slide bị lỗi (%s), slide cũ ở _to_delete/truoc-canva-%s" % (e, ts)
    if moi_dir and os.path.isdir(moi_dir):      # còn ảnh tải dở: cất vào _to_delete (không xoá hẳn)
        try:
            if os.listdir(moi_dir):
                shutil.move(moi_dir, os.path.join(f, "_to_delete", "canva-moi-" + time.strftime("%d%m-%H%M%S")))
            else:
                os.rmdir(moi_dir)
        except OSError:
            pass
    if loi:
        job["canva_loi"] = short("%s chưa được: %s%s" % (viec, loi, ". Slide cũ giữ nguyên" if lay else ""), 260)
        if "Chưa nối được Canva" in loi:
            canva_ghi_tt("chua", viec, loi)
    else:
        job.pop("canva_loi", None)
        canva_ghi_tt("noi", viec)
    if list_slides(f):
        job["status"] = "xong"


def dua_canva(jid, lay=False):
    """Nút "Đưa lên Canva": 1 lượt Claude ngắn tải slide lên Canva, gom thành 1 thiết kế (mỗi slide 1 trang).
    lay=True (nút "Lấy lại từ Canva"): fen sửa trên Canva xong, xuất lại ảnh về thay slide (slide cũ sang _to_delete)."""
    with LOCK:
        job, st = parse_job(jid)
        if not job:
            raise ValueError("Không thấy bài")
        if job.get("status") == "dang-chay":
            raise ValueError("Bài đang chạy, chờ xong rồi đưa lên Canva")
        f = job.get("thu_muc_bai")
        sl = list_slides(f)
        if not sl:
            raise ValueError("Bài chưa có slide")
        if not resolve_claude():
            raise ValueError("Không tìm thấy Claude Code trên máy. Bấm Kiểm lại ở góc trên.")
        if lay and not canva_doc(jid):
            raise ValueError("Bài chưa có thiết kế trên Canva")
        if jid in GUI_DANG:
            raise ValueError("Bài đang gửi Telegram / mở TikTok, chờ xong rồi làm")
        k = CFG["kenh"].get(job["kenh"], {})
        ten = ten_hien(job)
        data = canva_bien(job)
        data.update({
            "kenh_ten": "%s (%s)" % (k.get("ten", job["kenh"]), k.get("handle", "")),
            "ten_bai": ten[0], "thu_muc_bai": f.replace("\\", "/"), "so_slide": len(sl),
            "slides": "\n".join("%d. %s" % (i + 1, x["path"].replace("\\", "/")) for i, x in enumerate(sl)),
            "ten_canva": short("%s · %s%s" % (k.get("ten", job["kenh"]), ten[0], " · " + ten[1] if ten[1] else ""), 90),
        })
        job.pop("canva_loi", None)
        start_run(job, fill(read_prompt("lay-canva.txt" if lay else "dua-canva.txt"), data), "canva", None,
                  "Lấy lại từ Canva" if lay else "Đưa lên Canva", model="sonnet")
        if lay:
            job["runs"][-1]["lay"] = True
            save_job(job)
    return {"ok": True}


def viet_caption(jid, data=None):
    """Nút "Viết caption": 1 lượt Claude ngắn đọc slide (ảnh ghép) + luật hashtag, ghi caption.txt. Không đụng slide."""
    with LOCK:
        job, st = parse_job(jid)
        if not job:
            raise ValueError("Không thấy bài")
        if job.get("status") == "dang-chay":
            raise ValueError("Bài đang chạy, chờ xong rồi viết caption")
        f = job.get("thu_muc_bai")
        if not f or not list_slides(f):
            raise ValueError("Bài chưa có slide")
        if not resolve_claude():
            raise ValueError("Không tìm thấy Claude Code trên máy. Bấm Kiểm lại ở góc trên.")
        k = CFG["kenh"].get(job["kenh"], {})
        prompt = fill(read_prompt("viet-caption.txt"), {
            "kenh_ten": "%s (%s)" % (k.get("ten", job["kenh"]), k.get("handle", "")),
            "ten_bai": ten_hien(job)[0], "thu_muc_bai": f.replace("\\", "/"),
            "brief": (job.get("brief") or "").strip() or "(bài có sẵn, không có brief: đọc chữ trên slide)",
            "caption_cu": read_caption(job) or "(chưa có)",
        })
        sau = (data or {}).get("sau")
        if sau in ("tiktok", "telegram"):
            job["sau_caption"] = sau      # viết xong thì luồng lich() tự mở TikTok / gửi Telegram
        else:
            job.pop("sau_caption", None)
        start_run(job, prompt, "caption", None, "Viết caption")
    return {"ok": True, "sau": job.get("sau_caption")}


# ---------- báo vào Telegram khi bài xong / lỗi / đứng lâu (fen không phải ngồi canh máy) ----------
BAT_DAU = time.time()
DOI_RE = re.compile(r"^\s*[-*_]*\s*[*_]*Đã đổi so với brief[*_]*\s*:[*_\s]*(.+)$", re.M | re.I)


def _bao_tg(text, anh=None, chats=None, jid=None):
    """Báo 1 tin (kèm ảnh bìa nếu có) vào nhóm nhận slide, hoặc vào các chat trong `chats` (nhóm / chat lệnh Remote).
    jid: bài xong, chat lệnh Remote có thêm nút xem đủ slide + caption."""
    ok = False
    data = None
    for chat in (chats if chats is not None else [CFG.get("telegram_chat")]):
        f2 = {"chat_id": chat}
        if jid and (chat == CFG.get("tg_lenh_chat") or tg_rieng_co(chat)):
            f2["reply_markup"] = json.dumps({"inline_keyboard": [[{"text": "📷 Xem đủ slide + caption", "callback_data": "xem:" + jid}]]}, ensure_ascii=False)
        try:
            if anh and os.path.isfile(anh) and os.path.getsize(anh) < 9.5e6:
                if data is None:
                    with open(anh, "rb") as f:
                        data = f.read()
                tg_call("sendPhoto", dict(f2, caption=short(text, 1000)), {"photo": (os.path.basename(anh), data)}, timeout=120)
            else:
                tg_call("sendMessage", dict(f2, text=text), timeout=30)
            ok = True
        except Exception as e:
            log("bao telegram loi: %s" % e)
            if str(chat) in (CFG.get("tg_rieng") or {}) or (isinstance(chat, int) and chat > 0 and tgl_nhom()):
                tg_rieng_loi(chat, (CFG.get("tg_rieng") or {}).get(str(chat)), e)
    return ok


def _noi_bao(job):
    """Chat nhận báo bài xong / lỗi: nhóm (nếu bật báo), cộng chat lệnh Remote khi bài do fen bấm Chạy trên Telegram.
    Bài của 1 người (bấm Chạy trong nhóm Remote / máy dùng chung đã gán Telegram): chỉ chat riêng người đó (fen 12/11 20h04).
    Bài máy dùng chung chưa gán Telegram: không báo vào nhóm chung."""
    ng = tg_nguoi_cua(job)
    if ng:
        return [ng["id"]]
    if job.get("khach"):
        return []
    ds = []
    if CFG.get("telegram_chat") and CFG.get("telegram_bao") is not False:
        ds.append(CFG["telegram_chat"])
    if job.get("tu_tg") and CFG.get("tg_lenh_chat") and CFG["tg_lenh_chat"] not in ds:
        ds.append(CFG["tg_lenh_chat"])
    return ds


def _danh_dau_run(jid, n, key):
    """Ghi cờ đã báo vào lượt n (đọc lại job trong LOCK). Trả False nếu đã có cờ (luồng khác báo rồi)."""
    with LOCK:
        j = load_job(jid)
        for r in (j or {}).get("runs", []):
            if r.get("n") == n:
                if r.get(key):
                    return False
                r[key] = now()
                save_job(j)
                return True
    return False


def _bao_mot_bai(jid):
    job = read_json(os.path.join(JOBS, jid, "job.json"))
    if not job or not job.get("runs") or job.get("loai") in VIEC_AN:
        return
    st = None
    if job.get("status") == "dang-chay":
        job, st = parse_job(jid)            # Claude đã thoát thì parse_job chốt xong/lỗi
        if not job:
            return
    run = job["runs"][-1]
    if run.get("kind") in ("caption", "canva"):
        return
    noi = _noi_bao(job)
    if not noi:
        return
    ten, _ = ten_hien(job)
    kenh = CFG["kenh"].get(job["kenh"], {}).get("ten", job["kenh"])
    if job.get("status") == "dang-chay":
        idle = now() - ((st or {}).get("last_new") or now())
        if idle > (CFG.get("bao_dung_lau_giay") or 600) and _danh_dau_run(jid, run["n"], "bao_dung_lau"):
            _bao_tg("⏳ Bài %s (%s): %d phút chưa thấy tiến triển. Photoshop có thể đang treo hoặc mở hộp thoại, fen xem máy shop." % (ten, kenh, idle // 60), None, noi)
        return
    kq = run.get("ket_qua")
    if kq not in ("xong", "loi") or run.get("da_bao") or (run.get("ended") or 0) < BAT_DAU - 120:
        return
    if not _danh_dau_run(jid, run["n"], "da_bao"):
        return
    v = job_view(jid) or {}
    if kq == "xong" and run.get("kind") == "sua" and (v.get("chat") or [{}])[-1].get("hoi"):
        return              # khung chat của bài: lượt chỉ trả lời câu hỏi, không báo "Xong" lên Telegram
    phut = max(1, round(((run.get("ended") or now()) - run.get("started", now())) / 60))
    if kq == "xong":
        sl = v.get("slides") or []
        ls = ["✅ Xong: %s" % ten, "%s · %d slide · %d phút%s" % (kenh, len(sl), phut, "" if run.get("kind") == "dung" else " (" + (run.get("label") or "sửa") + ")")]
        m = DOI_RE.search(v.get("final") or "")
        if m:
            ls.append("Đã đổi so với brief: " + re.sub(r"[*_`]+", "", m.group(1)).strip())
        if v.get("hoi"):
            ls.append("Claude có %d câu hỏi, fen trả lời trong app." % len(v["hoi"]))
        ls.append("Mở app Poly Dựng Bài để xem và Đăng TikTok.")
        _bao_tg("\n".join(ls), sl[0]["path"] if sl else None, noi, jid if sl else None)
    else:
        _bao_tg("⚠️ Bài %s (%s) dừng giữa chừng sau %d phút: %s\n%s" % (ten, kenh, phut, short(v.get("ly_do") or run.get("ly_do") or "không rõ lý do", 300),
                "App đang tự Chạy tiếp, xong sẽ báo." if run.get("tu_tiep_cho") else "Mở app bấm Chạy tiếp."), None, noi)


def theo_doi():
    while True:
        time.sleep(CFG.get("theo_doi_giay") or 30)
        if not CFG.get("telegram_token") or not ((CFG.get("telegram_chat") and CFG.get("telegram_bao") is not False) or CFG.get("tg_lenh_chat")):
            continue
        try:
            for jid in sorted(os.listdir(JOBS), reverse=True)[:30]:
                try:
                    _bao_mot_bai(jid)
                except Exception:
                    log(traceback.format_exc())
        except Exception:
            log(traceback.format_exc())


# ---------- Chat lệnh Telegram, "Remote" (fen 30/10 16h15: "cần 1 chat mới để nhắn yêu cầu làm việc"; fen chọn: nhắn riêng với
# bot; viết brief từ chủ đề rồi bấm Chạy trên Telegram, ghi quy tắc mới, hỏi tình hình; "có nút bật remote control khi nào cần
# bật lên mới sài"). Chỉ nghe khi fen bật (config tg_lenh). Chỉ nhận tin nhắn RIÊNG từ đúng tài khoản Telegram đã ghép bằng mã
# hiện trong app (tg_lenh_chat + tg_lenh_nguoi); tin từ người khác, từ nhóm: bỏ qua. Chỉ làm việc app có sẵn (viết brief / chat
# sửa brief, dựng bài, ghi quy tắc, xem tình hình), không chạy lệnh máy, không đăng TikTok.
TGL = {"luong": None, "ma": "", "ma_luc": 0, "loi": "", "loi_luc": 0, "tam_dung": 0, "cho": {}, "album": {}, "lan_cuoi": 0, "bo_cu": False}
TGL_KHOA = threading.Lock()
TGL_KHOA_BANG = threading.Lock()
TGL_KHOA_XEM = threading.Lock()   # gửi slide 1 bài 1 lượt (không xen tin 2 bài), chạy nền để luồng nghe vẫn trả lời nút ngay
TGL_MA_HAN = 900          # mã ghép dùng được 15 phút
TGL_HELP = (   # fen 30/10 18h05 "giao diện gọn thôi nha": tin ngắn
    "📖 Cách dùng\n"
    "• Nhắn chủ đề → brief + nút ▶️ Chạy\n"
    "• Reply tin brief → sửa brief\n"
    "• quy tắc: … → ghi luật (kèm ảnh được)\n"
    "• /cho → coi slide + caption bài chờ đăng\n"
    "• /nhac → bài hẹn hôm nay + chờ lâu (8h sáng tự nhắc)\n"
    "• /tinhhinh · /bang · /tat · /bat")
TGL_PV = {"chung": "chung 2 kênh", "laptop": "chỉ Laptop", "ipad": "chỉ iPad"}


def tgl_huong_dan():
    if CFG.get("tg_lenh_nhom") and CFG.get("tg_lenh_chat"):   # nhóm: tin thường bot bỏ qua, gọi bot bằng "bài …" / @bot / lệnh /
        return TGL_HELP.replace("• Nhắn chủ đề → brief", "• bài: <chủ đề> (hoặc /brief <chủ đề>) → brief") + \
            "\nChuyện thường trong nhóm bot không đụng. Bật / tắt, quy tắc: chỉ %s." % tgl_ten_chu()
    return TGL_HELP


def _bo_dau(s):
    import unicodedata
    s = unicodedata.normalize("NFD", s or "")
    return "".join(c for c in s if unicodedata.category(c) != "Mn").replace("đ", "d").replace("Đ", "D").lower().strip()


def tgl_noi():
    return bool(CFG.get("tg_lenh_chat") and CFG.get("tg_lenh_nguoi"))


def tgl_trang_thai():
    ma = TGL["ma"] if TGL["ma"] and now() - TGL["ma_luc"] < TGL_MA_HAN else ""
    return {"bat": bool(CFG.get("tg_lenh")), "co_bot": bool(CFG.get("telegram_token")), "bot": CFG.get("telegram_bot") or "",
            "noi": tgl_noi(), "ten": CFG.get("tg_lenh_ten") or "", "ma": ma, "ma_con": max(0, int(TGL_MA_HAN - (now() - TGL["ma_luc"]))) if ma else 0,
            "chay": bool(TGL["luong"] and TGL["luong"].is_alive()),
            "loi": TGL["loi"] if TGL["loi"] and now() - TGL["loi_luc"] < 90 else "", "lan_cuoi": TGL["lan_cuoi"],
            "nhom": tgl_nhom(), "ma_nhom": bool(ma and TGL.get("ma_nhom")),
            "nguoi": [{"id": x["id"], "ten": x["ten"], "chu": x["id"] == str(CFG.get("tg_lenh_nguoi") or ""),
                       "quyen": x["id"] in tgl_quyen_ds()} for x in chung_nguoi()] if tgl_nhom() else []}


def tgl_cai(data):
    """POST /api/tg-lenh: {bat: true|false} bật / tắt nhận lệnh; {bo_noi: true} bỏ ghép tài khoản; {ma_moi: true} mã ghép mới."""
    if data.get("bo_noi"):
        if tgl_noi():
            tgl_gui("Đã bỏ nối app Poly Dựng Bài với Telegram này. Muốn dùng lại: bật Remote trong app, nhắn mã mới.")
        save_cfg_keys({"tg_lenh_chat": None, "tg_lenh_nguoi": None, "tg_lenh_ten": None, "tg_lenh_bang": None, "tg_lenh_nhom": False,
                       "tg_lenh_quyen": []})
        TGL["ma"], TGL["ma_nhom"] = "", False
        log("tg lenh: bo noi")
    if isinstance(data.get("quyen"), dict) and data["quyen"].get("id"):     # cho / bỏ quyền như fen (chỉ máy shop, CHUNG_CAM)
        uid, cho = str(data["quyen"]["id"]), bool(data["quyen"].get("bat"))
        if not tgl_nhom():
            raise ValueError("Cho quyền chỉ dùng khi Remote ở trong nhóm.")
        if uid == str(CFG.get("tg_lenh_nguoi") or ""):
            raise ValueError("Người nối bot đã có đủ quyền.")
        if cho and uid not in {x["id"] for x in chung_nguoi()}:
            raise ValueError("Người này chưa bấm Start với bot.")
        ds = [x for x in tgl_quyen_ds() if x != uid] + ([uid] if cho else [])
        if ds != tgl_quyen_ds():
            save_cfg_keys({"tg_lenh_quyen": ds})
            ten = (CFG.get("tg_rieng") or {}).get(uid) or uid
            log("tg lenh: %s quyen %s %s" % ("cho" if cho else "bo", uid, ten))
            if tgl_noi():
                threading.Thread(target=tgl_gui, args=(("🔑 %s được bật / tắt Remote, ghi quy tắc như %s." % (ten, CFG.get("tg_lenh_chu_ten") or "người nối bot"))
                                                        if cho else ("🔒 %s không còn quyền bật / tắt Remote, ghi quy tắc." % ten),), daemon=True).start()
    if "bat" in data:
        bat = bool(data.get("bat"))
        if bat and not CFG.get("telegram_token"):
            raise ValueError("CAI_TELEGRAM|Chưa cài bot Telegram. Cài bot trước rồi bật Remote.")
        doi = bat != bool(CFG.get("tg_lenh"))
        dang_nghe = bool(TGL["luong"] and TGL["luong"].is_alive())
        save_cfg_keys({"tg_lenh": bat})
        if doi and bat and not dang_nghe:
            TGL["bo_cu"] = now()     # tin nằm sẵn lúc không ai nghe (chưa nối / app tắt): bỏ, không tự làm việc cũ
        if doi:
            log("tg lenh: %s" % ("bat" if bat else "tat"))
        tgl_khoi()        # tắt mà đã nối thì vẫn nghe (chỉ nhận /bat); chưa nối mà tắt thì luồng tự dừng
        if doi and tgl_noi():
            threading.Thread(target=tgl_bang, kwargs={"ep": True}, daemon=True).start()
        if bat:
            if doi and tgl_noi():
                threading.Thread(target=tgl_gui, args=("🟢 Đã bật Remote.",), daemon=True).start()
        elif doi and tgl_noi():
            threading.Thread(target=tgl_gui, args=("⚪ Đã tắt Remote. Nhắn /bat để bật lại.",), daemon=True).start()
    if data.get("ma_nhom") is False:
        TGL["ma_nhom"] = False
        if tgl_noi():
            TGL["ma"] = ""
    if data.get("ma_nhom") and CFG.get("tg_lenh"):        # fen 12/11: nối vào nhóm (fen + nhân viên + bot), kể cả khi đang nối riêng
        import secrets
        TGL["ma"], TGL["ma_luc"], TGL["sai"], TGL["ma_nhom"] = "%06d" % secrets.randbelow(10 ** 6), now(), 0, True
        if tgl_noi() and not CFG.get("tg_lenh_chu_ten") and not CFG.get("tg_lenh_nhom"):
            save_cfg_keys({"tg_lenh_chu_ten": CFG.get("tg_lenh_ten")})
    elif CFG.get("tg_lenh") and not tgl_noi() and (data.get("ma_moi") or not TGL["ma"] or now() - TGL["ma_luc"] >= TGL_MA_HAN):
        import secrets
        TGL["ma"], TGL["ma_luc"], TGL["sai"], TGL["ma_nhom"] = "%06d" % secrets.randbelow(10 ** 6), now(), 0, False
    return tgl_trang_thai()


# ---- Bài gửi riêng từng người (fen 12/11 20h04 "telegram gửi bài là riêng cá nhân nha, để không gửi quá nhiều bài chung nhiều người 1 chat"
# → "Ai ra lệnh bài đó nhận riêng"): nhóm Remote chỉ để ra lệnh; bài xong / lỗi / 📷 xem slide / Gửi Telegram của bài ai bấm Chạy
# trong nhóm thì bot gửi vào chat riêng của người đó (mỗi người bấm Start bot 1 lần → CFG tg_rieng). Máy dùng chung: fen gán Telegram
# nhận bài cho từng máy (chung_may[id].tg). Bài làm trên máy shop: như cũ (nhóm nhận slide telegram_chat).
TGL_RIENG_NHAC = {}


def tg_rieng_co(uid):
    """Người này nhận được tin riêng từ bot: đã bấm Start (tg_rieng) hoặc là người nối Remote (fen, đã chat riêng với bot)."""
    return bool(uid) and (str(uid) in (CFG.get("tg_rieng") or {}) or str(uid) == str(CFG.get("tg_lenh_nguoi") or ""))


def tg_nguoi_cua(job):
    n = (job or {}).get("tg_nguoi")
    if isinstance(n, dict) and n.get("id"):
        return n
    k = ((job or {}).get("khach") or {}).get("id")
    uid = ((CFG.get("chung_may") or {}).get(k) or {}).get("tg") if k else (CFG.get("tg_may_chu") if job else None)
    if uid:
        return {"id": uid, "ten": (CFG.get("tg_rieng") or {}).get(str(uid)) or ""}
    return None


def theme_ps_may(kh, kenh):
    """Theme Photoshop máy dùng chung dùng gần nhất (ưu tiên cùng kênh; gộp máy theo tên), còn trong kho; không có: ""."""
    k, hop, khac = may_khoa((kh or {}).get("ten")), "", ""
    for jid in (sorted(os.listdir(JOBS), reverse=True)[:400] if os.path.isdir(JOBS) else []):
        j = read_json(os.path.join(JOBS, jid, "job.json"))
        if not j or not (j.get("khach") or {}).get("id") or may_khoa(j["khach"].get("ten")) != k or not (j.get("theme_ps") or {}).get("id"):
            continue
        if not theme_ps_tim(j["theme_ps"]["id"]):
            continue
        if j.get("kenh") == kenh:
            return j["theme_ps"]["id"]
        khac = khac or j["theme_ps"]["id"]
    return hop or khac


def tgl_khach_cua(fr):
    """fen 15/11 11h30 "quản lý máy nào link với telegram nào", chọn "Cả 2 chiều": người Telegram được gán cho 1 máy dùng chung
    ra lệnh (viết brief / Chạy) thì bài tính là của máy đó ({"id", "ten"} như bài máy đó tạo). Người gán cho máy shop, hoặc chưa gán
    máy nào: bài máy shop như cũ. 1 người gán nhiều máy: máy dùng gần nhất."""
    uid = str((fr or {}).get("id") or "")
    if not uid or uid == str(CFG.get("tg_may_chu") or ""):
        return None
    ds = [(k, v) for k, v in (CFG.get("chung_may") or {}).items() if isinstance(v, dict) and str(v.get("tg") or "") == uid]
    if not ds:
        return None
    k, v = max(ds, key=lambda kv: (CHUNG["lan"].get(kv[0]) or 0, kv[1].get("t") or 0))
    return {"id": k, "ten": v.get("ten") or "Máy khác"}


def tg_rieng_loi(uid, ten, e):
    """Gửi chat riêng không được (người đó chưa bấm Start bot): nhắc trong nhóm Remote, 10 phút / người 1 lần."""
    log("tg rieng %s loi: %s" % (uid, e))
    if not tgl_nhom() or now() - TGL_RIENG_NHAC.get(uid, 0) < 600:
        return
    TGL_RIENG_NHAC[uid] = now()
    tgl_gui("⚠️ %s chưa nhận được bài riêng: bấm vào @%s → Start (Bắt đầu) 1 lần, rồi bấm 📷 ở bài đó lại."
            % (ten or "Bạn", CFG.get("telegram_bot") or "bot"))


def tgl_dang_ky_rieng(c, fr, text):
    """Tin nhắn riêng với bot khi Remote đang ở nhóm: thành viên nhóm bấm Start = nhận bài riêng ở đây."""
    uid = fr.get("id")
    try:
        x = tg_call("getChatMember", {"chat_id": CFG["tg_lenh_chat"], "user_id": uid}, timeout=20) or {}
    except Exception as e:
        log("tg rieng kiem thanh vien loi: %s" % e)
        return
    if not isinstance(x, dict) or x.get("status") not in ("creator", "administrator", "member", "restricted"):
        log("tg lenh: bo qua tin rieng tu nguoi ngoai nhom %s" % uid)
        return
    ten = " ".join(y for y in (fr.get("first_name"), fr.get("last_name")) if y).strip() or fr.get("username") or "bạn"
    ds = dict(CFG.get("tg_rieng") or {})
    moi = str(uid) not in ds
    if moi or ds.get(str(uid)) != ten:
        ds[str(uid)] = ten
        save_cfg_keys({"tg_rieng": ds})
    if moi or text.startswith("/start"):
        tgl_gui("✅ Đã nối, %s. Bài bạn bấm Chạy trong nhóm %s sẽ gửi riêng vào đây (slide, caption, nút ✅ Đã đăng). Ra lệnh thì nhắn trong nhóm."
                % (ten, CFG.get("tg_lenh_ten") or ""), chat=c["id"])
    elif now() - TGL_RIENG_NHAC.get(("tin", uid), 0) > 300:
        TGL_RIENG_NHAC[("tin", uid)] = now()
        tgl_gui("Ra lệnh trong nhóm %s nha, ở đây bot chỉ gửi bài riêng của bạn." % (CFG.get("tg_lenh_ten") or ""), chat=c["id"])


def tgl_kiem_quyen_nhom():
    """Bot trong nhóm chỉ đọc được lệnh /… và tin trả lời bot; muốn đọc mọi tin (nhắn chủ đề, quy tắc) thì bot phải là quản trị viên."""
    try:
        bot_id = int(str(CFG.get("telegram_token") or "").split(":")[0])
        x = tg_call("getChatMember", {"chat_id": CFG["tg_lenh_chat"], "user_id": bot_id}, timeout=20) or {}
        if x.get("status") not in ("administrator", "creator"):
            tgl_gui("⚠ Để bot đọc được tin nhắn thường trong nhóm (nhắn chủ đề, quy tắc): vào nhóm → bấm tên nhóm → "
                    "Quản trị viên → Thêm quản trị viên → chọn bot (không cần bật quyền nào). Trước khi làm, chỉ lệnh /… và tin trả lời bot là bot đọc được.")
            return False
        return True
    except Exception as e:
        log("tg lenh kiem quyen nhom loi: %s" % e)
        return None


def tgl_gui(text, nut=None, tra_loi=None, markup=None, chat=None):
    """Gửi 1 tin vào chat lệnh (hoặc chat riêng `chat`). Trả message_id (None nếu lỗi / chưa nối)."""
    chat = chat or CFG.get("tg_lenh_chat")
    if not chat or not CFG.get("telegram_token"):
        return None
    f = {"chat_id": chat, "text": text[:4000], "disable_web_page_preview": "true"}
    if nut or markup:
        f["reply_markup"] = json.dumps(markup or {"inline_keyboard": nut}, ensure_ascii=False)
    if tra_loi:
        f["reply_to_message_id"], f["allow_sending_without_reply"] = tra_loi, "true"
    try:
        return (tg_call("sendMessage", f, timeout=30) or {}).get("message_id")
    except Exception as e:
        log("tg lenh gui loi: %s" % e)
        return None


def tgl_gui_dai(text):
    """Brief dài: chia nhiều tin (Telegram tối đa 4096 ký tự / tin), cắt ở chỗ xuống dòng."""
    ids, phan = [], ""
    for ln in text.split("\n"):
        if len(phan) + len(ln) + 1 > 3800 and phan:
            ids.append(tgl_gui(phan))
            phan = ""
        phan += ln[:3800] + "\n"
    if phan.strip():
        ids.append(tgl_gui(phan))
    return [x for x in ids if x]


def tgl_khoi():
    with TGL_KHOA:
        if TGL["luong"] and TGL["luong"].is_alive():
            return
        t = threading.Thread(target=tgl_vong, daemon=True)
        TGL["luong"] = t
        t.start()


def tgl_nhom_moi():
    """Nhóm Remote là nhóm thường (mã không bắt đầu -100) mà đã lên supergroup (vd vừa cho bot làm quản trị viên): hỏi Telegram,
    lỗi trả migrate_to_chat_id thì tg_call tự đổi tg_lenh_chat sang mã mới (fen 12/11 20h: tạo nhóm POLY Dựng Bài cho Quân)."""
    c = str(CFG.get("tg_lenh_chat") or "")
    if not CFG.get("tg_lenh_nhom") or not c.startswith("-") or c.startswith("-100"):
        return
    try:
        tg_call("sendChatAction", {"chat_id": c, "action": "typing"}, timeout=20)     # nhóm cũ đã lên supergroup: Telegram báo mã mới
    except Exception as e:
        log("tg lenh kiem nhom: %s" % e)


def tgl_vong():
    log("tg lenh: bat dau nghe")
    off = int(CFG.get("tg_lenh_offset") or 0)
    try:
        tgl_nhom_moi()
        tgl_xem_lai()
    except Exception:
        log(traceback.format_exc())
    tgl_menu()
    # fen 30/10 17h17 "lỡ quên bật remote trên pc": tắt mà đã nối thì vẫn nghe, chỉ nhận lệnh /bat từ Telegram của fen
    while CFG.get("telegram_token") and (CFG.get("tg_lenh") or tgl_noi()):
        if TGL["tam_dung"] > now():        # hộp Cài Telegram đang tìm chat (cũng đọc getUpdates)
            time.sleep(1)
            continue
        # vừa bật Remote: lấy ngay (không chờ) các tin đã nằm sẵn từ lúc tắt rồi bỏ hết; app mở lại khi Remote đang bật thì vẫn làm
        bo_cu = TGL.pop("bo_cu", False)
        try:
            ups = tg_call("getUpdates", {"offset": off, "timeout": 0 if bo_cu else 25, "allowed_updates": json.dumps(["message", "callback_query"])}, timeout=40) or []
            TGL["loi"], TGL["lien"] = "", 0
        except Exception as e:
            if bo_cu:
                TGL["bo_cu"] = bo_cu
            if TGL["tam_dung"] > now():
                continue
            if isinstance(e, TgTam):          # mạng rớt 1 lần: thử lại sau 3 giây, rớt 3 lần liền mới báo lỗi
                TGL["lien"] = TGL.get("lien", 0) + 1
                if TGL["lien"] >= 3:
                    if TGL["lien"] == 3:
                        log("telegram getUpdates: mạng tới Telegram rớt 3 lần liền, vẫn thử lại")
                    TGL["loi"], TGL["loi_luc"] = "Mạng tới Telegram chập chờn nhiều lần liền, app vẫn đang thử lại.", now()
                time.sleep(3 if TGL["lien"] < 3 else 15)
                continue
            s = str(e).split("|")[-1]
            if "conflict" in s.lower():
                s = "Bot đang bị chương trình khác đọc tin (webhook, hoặc app khác cùng token bot) nên chưa nhận lệnh được."
            TGL["loi"], TGL["loi_luc"] = s, now()
            time.sleep(15)
            continue
        bo = 0
        for u in ups:
            off = max(off, int(u.get("update_id") or 0) + 1)
            if bo_cu:
                m = u.get("message") or {}
                cu = bool(u.get("callback_query")) or (m.get("date") or 0) < int(bo_cu)   # tin gửi sau lúc bật thì vẫn làm
                if cu:
                    m = m or (u.get("callback_query") or {}).get("message") or {}
                    bo += (m.get("chat") or {}).get("id") == CFG.get("tg_lenh_chat")
                    continue
            try:
                if u.get("callback_query"):
                    tgl_bam(u["callback_query"])
                elif u.get("message"):
                    tgl_tin(u["message"])
            except Exception:
                log(traceback.format_exc())
        if ups:
            try:
                save_cfg_keys({"tg_lenh_offset": off})
            except Exception:
                pass
        if bo and tgl_noi():
            tgl_gui("Bỏ qua %d tin nhắn lúc Remote tắt, cần thì nhắn lại." % bo)
        try:
            tgl_bang()            # bảng ghim: sửa khi tình hình đổi
        except Exception:
            log(traceback.format_exc())
    log("tg lenh: dung nghe")


def tgl_menu():
    """Menu lệnh của bot trong chat lệnh (nút / cạnh ô nhắn)."""
    if not tgl_noi():
        return
    try:
        tg_call("setMyCommands", {"commands": json.dumps([{"command": "tinhhinh", "description": "Bài đang dựng, xếp hàng, chờ đăng"},
                                                          {"command": "cho", "description": "Bài chờ đăng: xem slide + caption"},
                                                          {"command": "bat", "description": "Bật Remote"},
                                                          {"command": "tat", "description": "Tắt Remote (vẫn nghe /bat)"},
                                                          {"command": "bang", "description": "Gửi lại bảng điều khiển (ghim)"},
                                                          {"command": "help", "description": "Xem việc nhắn được"}], ensure_ascii=False),
                                  "scope": json.dumps({"type": "chat", "chat_id": CFG["tg_lenh_chat"]})}, timeout=20)
    except Exception:
        pass


def tgl_xem_lai():
    """App vừa mở lại: brief / quy tắc nhờ từ Telegram mà chưa báo kết quả thì theo dõi tiếp."""
    for jid in (sorted(os.listdir(JOBS), reverse=True)[:60] if os.path.isdir(JOBS) else []):
        j = read_json(os.path.join(JOBS, jid, "job.json"))
        if j and j.get("loai") in VIEC_AN and isinstance(j.get("tg"), dict) and not j["tg"].get("bao") and now() - (j.get("created") or 0) < 6 * 3600:
            threading.Thread(target=tgl_cho_viec, args=(jid,), daemon=True).start()


def tgl_lay_anh(m):
    """Ảnh fen gửi kèm (ảnh thường hoặc file ảnh) -> [{name, data(base64)}] như ô dán ảnh của app."""
    import urllib.request
    ids = []
    if m.get("photo"):
        ids.append((m["photo"][-1]["file_id"], "anh-telegram.jpg"))
    dc = m.get("document") or {}
    if dc.get("file_id") and str(dc.get("mime_type") or "").startswith("image/"):
        ids.append((dc["file_id"], dc.get("file_name") or "anh-telegram.png"))
    out = []
    for fid, ten in ids:
        try:
            f = tg_call("getFile", {"file_id": fid}, timeout=30) or {}
            url = (CFG.get("telegram_api") or "https://api.telegram.org").rstrip("/") + "/file/bot%s/%s" % (CFG["telegram_token"], f["file_path"])
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "PolyDungBai/1.0"}), timeout=60) as r:
                raw = r.read(25 * 1024 * 1024)
            out.append({"name": ten, "data": base64.b64encode(raw).decode("ascii")})
        except Exception as e:
            log("tg lenh: tai anh loi %s" % type(e).__name__)   # không ghi lỗi gốc: đường dẫn có token bot
    return out


def tgl_cho_them(x):
    k = uuid.uuid4().hex[:8]
    x["t"] = now()
    TGL["cho"][k] = x
    for kk in [kk for kk, v in list(TGL["cho"].items()) if now() - v["t"] > 86400]:
        TGL["cho"].pop(kk, None)
    for g in [g for g, kk in list(TGL["album"].items()) if kk not in TGL["cho"]]:
        TGL["album"].pop(g, None)
    return k


def tgl_doan_kenh(s):
    t = _bo_dau(s)
    ip = bool(re.search(r"\bipad|\bipados|\bapple pencil\b", t))
    lt = bool(re.search(r"\blaptop|\bmacbook|\bthinkpad|\bwindows\b|\bdell\b|\bhp\b|\basus\b|\blenovo\b|\bacer\b|\bmsi\b|\bmay tram\b|\bgaming\b", t))
    return "ipad" if ip and not lt else "laptop" if lt and not ip else ""


def tgl_nhom():
    """Remote đang nối vào 1 nhóm (fen 12/11 "thêm vào chat": fen + Quân + bot chung 1 nhóm, ai trong nhóm cũng ra lệnh)."""
    return bool(tgl_noi() and CFG.get("tg_lenh_nhom"))


def tgl_quyen_ds():
    """Người được fen cho quyền như fen trong nhóm Remote (fen 13/11 16h11 "cho phần điều khiển giống mình cho quân")."""
    return [str(x) for x in (CFG.get("tg_lenh_quyen") or []) if x]


def tgl_chu(fr):
    """Người nối Remote (fen) + người fen cho quyền: bật / tắt Remote, ghi quy tắc (nhóm có người khác)."""
    uid = (fr or {}).get("id")
    return bool(uid) and (uid == CFG.get("tg_lenh_nguoi") or str(uid) in tgl_quyen_ds())


def tgl_ten_chu():
    """Tên những người có quyền bật / tắt, ghi quy tắc: người nối + người được cho quyền."""
    rieng = CFG.get("tg_rieng") or {}
    ds = [CFG.get("tg_lenh_chu_ten") or "người nối bot"] + [rieng.get(x) or x for x in tgl_quyen_ds() if x != str(CFG.get("tg_lenh_nguoi"))]
    return ", ".join(ds)


def tgl_tin(m):
    c, fr = m.get("chat") or {}, m.get("from") or {}
    nhom = c.get("type") in ("group", "supergroup")
    # nhóm Remote lên supergroup (cho bot làm quản trị viên, bật chủ đề…): Telegram đổi mã nhóm, theo mã mới
    if tgl_noi() and CFG.get("tg_lenh_nhom"):
        cu = str(CFG.get("tg_lenh_chat"))
        if m.get("migrate_to_chat_id") and str(c.get("id")) == cu:
            save_cfg_keys({"tg_lenh_chat": m["migrate_to_chat_id"]})
            log("tg lenh: nhom len supergroup %s -> %s" % (cu, m["migrate_to_chat_id"]))
            return
        if m.get("migrate_from_chat_id") and str(m["migrate_from_chat_id"]) == cu:
            save_cfg_keys({"tg_lenh_chat": c.get("id")})
            log("tg lenh: nhom len supergroup %s -> %s" % (cu, c.get("id")))
            return
    if (c.get("type") != "private" and not nhom) or fr.get("is_bot"):
        return
    text = (m.get("text") or m.get("caption") or "").strip()
    goi = False                               # trong nhóm: tin có gọi bot (gắn @bot, lệnh /…, trả lời tin bot, "bài …")
    if CFG.get("telegram_bot"):               # bỏ "@tên_bot" khi được gọi tên
        t2 = re.sub(r"@" + re.escape(CFG["telegram_bot"]) + r"\b", "", text, flags=re.I).strip()
        goi, text = t2 != text, t2
    ma = TGL["ma"] if TGL["ma"] and now() - TGL["ma_luc"] < TGL_MA_HAN else ""
    # mã thường: nối chat riêng (lúc chưa nối); mã nhóm (nút "Dùng trong nhóm"): nối nhóm, kể cả khi đang nối riêng
    if ma and ((nhom and TGL.get("ma_nhom")) or (not nhom and not tgl_noi())):
        mm = re.fullmatch(r"(?:/start\s*)?(\d{6})", re.sub(r"\s+", " ", text))
        so = mm.group(1) if mm else ""
        if so and so != ma:                     # đoán mã: sai 10 lần thì huỷ mã, fen bấm Mã mới trong app
            TGL["sai"] = TGL.get("sai", 0) + 1
            if TGL["sai"] >= 10:
                TGL["ma"], TGL["sai"] = "", 0
                log("tg lenh: sai ma 10 lan, huy ma")
            return
        if so and so == ma:   # "/start 123456" (link trong app), "/start@bot 123456" (thêm bot vào nhóm) hoặc gõ "123456"
            nguoi = " ".join(x for x in (fr.get("first_name"), fr.get("last_name")) if x).strip() or fr.get("username") or "fen"
            if nhom:
                save_cfg_keys({"tg_lenh_chat": c["id"], "tg_lenh_nguoi": fr["id"], "tg_lenh_ten": c.get("title") or "nhóm",
                               "tg_lenh_chu_ten": nguoi, "tg_lenh_nhom": True, "tg_lenh_bang": None})
            else:
                save_cfg_keys({"tg_lenh_chat": c["id"], "tg_lenh_nguoi": fr["id"], "tg_lenh_ten": nguoi, "tg_lenh_chu_ten": nguoi,
                               "tg_lenh_nhom": False, "tg_lenh_bang": None})
            TGL["ma"], TGL["ma_nhom"] = "", False
            log("tg lenh: da ghep %s %s" % ("nhom" if nhom else "tai khoan", c.get("id")))
            tgl_menu()
            tgl_gui(("✅ Đã nối app Poly Dựng Bài với nhóm này. Ai trong nhóm cũng ra lệnh được; bật / tắt Remote, ghi quy tắc: chỉ %s.\n\n" % nguoi
                     if nhom else "✅ Đã nối app Poly Dựng Bài.\n\n") + tgl_huong_dan())
            if nhom:
                tgl_kiem_quyen_nhom()
                tgl_gui("📩 Bài ai bấm Chạy thì bot gửi riêng cho người đó, không đổ vào nhóm. Mỗi người bấm vào @%s → Start (Bắt đầu) 1 lần để nhận."
                        % (CFG.get("telegram_bot") or "bot"))
            tgl_bang(moi=True)
            return
    if not tgl_noi():
        return
    if re.fullmatch(r"(?:/start\s*)?\d{6}", re.sub(r"\s+", " ", text)):     # mã nối gửi sai chỗ / hết hạn: không coi là chủ đề bài
        if c.get("id") == CFG.get("tg_lenh_chat"):
            tgl_gui("Mã này để nối bot vào nhóm: bấm nút \"Thêm bot vào nhóm\" trong app (Remote → Dùng trong nhóm), chọn nhóm.")
        return
    if tgl_nhom() and c.get("type") == "private":
        return tgl_dang_ky_rieng(c, fr, text)
    if c.get("id") != CFG.get("tg_lenh_chat") or (not tgl_nhom() and not tgl_chu(fr)):
        if c.get("type") == "private":
            log("tg lenh: bo qua tin tu tai khoan la %s" % fr.get("id"))
        return
    TGL["lan_cuoi"] = now()
    t0 = _bo_dau(text)
    lenh = (t0.split() or [""])[0].split("@")[0]
    rt = m.get("reply_to_message") or {}
    if tgl_nhom():
        mb0 = re.match(r"^\s*(?:b[aà]i|brief|ch[uủ]\s*đ[eề])\s*[:\-–]\s*", text, re.I)     # "bài: …" (có dấu :), chat thường "bài này…" không tính
        goi = goi or lenh.startswith("/") or bool((rt.get("from") or {}).get("is_bot")) or bool(mb0)
        if mb0:
            text, t0 = text[mb0.end():].strip(), _bo_dau(text[mb0.end():].strip())
    la_bat = lenh in ("/bat", "/on") or t0 in ("bat", "bat remote", "mo remote", "bat lenh", "on")
    if lenh in ("/bang", "/menu", "/start") or t0 in ("bang", "bang dieu khien", "menu"):
        return tgl_bang(moi=True)
    if lenh in ("/cho", "/chodang") or t0 in ("cho dang", "bai cho dang"):
        return tgl_ds_cho()
    if lenh == "/nhac" or t0 in ("nhac dang", "nhac bai"):      # 15/11: xem ngay lời nhắc sáng
        return nhac_cho_dang() or tgl_gui("☀️ Không có bài hẹn đăng hôm nay hay bài chờ quá 1 ngày.")
    if not CFG.get("tg_lenh"):            # Remote đang tắt: chỉ nhận lệnh bật
        if la_bat and tgl_chu(fr):
            tgl_cai({"bat": True})
        elif la_bat:
            tgl_gui("Chỉ %s bật Remote được." % tgl_ten_chu())
        elif (goi or not tgl_nhom()) and now() - TGL.get("ngu_bao", 0) > 300:
            TGL["ngu_bao"] = now()
            tgl_gui("⚪ Remote đang tắt, nhắn /bat để bật.")
        return
    if la_bat:
        return tgl_gui("🟢 Remote đang bật rồi.")
    anh = tgl_lay_anh(m) if (m.get("photo") or m.get("document")) else []
    g = m.get("media_group_id")
    if anh and g and not text and g in TGL["album"]:          # album nhiều ảnh: ảnh sau không có chữ, gộp vào việc của ảnh đầu
        p = TGL["cho"].get(TGL["album"][g])
        if p is not None:
            p.setdefault("anh", []).extend(anh)
            return
    rep_bj = tgl_tim_brief((m.get("reply_to_message") or {}).get("message_id")) if m.get("reply_to_message") else None
    if (m.get("photo") or m.get("document")) and not text and not rep_bj:
        if g or (tgl_nhom() and not goi):
            return
        return tgl_gui("Ảnh dùng khi ghi quy tắc: gửi lại kèm chữ \"quy tắc: …\".")
    if lenh in ("/help", "/huongdan", "help") or t0 in ("?", "huong dan", "giup", "lenh"):
        return tgl_gui(tgl_huong_dan())
    if lenh in ("/tinhhinh", "/status") or re.match(r"(tinh hinh|tinh trang|status)\b", t0):
        return tgl_gui(tgl_tinh_hinh())
    if lenh == "/tat" or t0 in ("tat", "tat remote", "tat lenh", "dung remote"):
        if not tgl_chu(fr):
            return tgl_gui("Chỉ %s bật / tắt Remote được." % tgl_ten_chu())
        tgl_cai({"bat": False})
        return
    mq = re.match(r"^\s*(?:/quytac(?:@\w+)?|quy\s*t[aắ]c(?:\s*m[oớ]i)?|lu[aậ]t(?:\s*m[oớ]i)?)\s*[:\-–]?\s*", text, re.I)
    hoi_qt = TGL.get("hoi_qt") and (m.get("reply_to_message") or {}).get("message_id") == TGL.get("hoi_qt")
    if (mq or hoi_qt) and not tgl_chu(fr):
        return tgl_gui("Ghi quy tắc chỉ %s làm được." % tgl_ten_chu())
    if mq or hoi_qt:
        nd = (text[mq.end():] if mq else text).strip()
        if len(nd) < 3:
            return tgl_gui("Gõ luật sau chữ quy tắc, vd: quy tắc: slide cuối không ghi địa chỉ")
        # fen 30/10 17h32 "luật mới đã update thì làm không cần hỏi": ghi luôn, không hỏi phạm vi. Chữ chỉ nhắc 1 kênh
        # (laptop / iPad) thì ghi cho kênh đó, còn lại ghi chung 2 kênh. Album nhiều ảnh: chờ 3 giây gom đủ ảnh rồi mới ghi.
        pv = tgl_doan_kenh(nd) or "chung"
        k = tgl_cho_them({"loai": "qt", "text": nd, "anh": anh})
        if g:
            TGL["album"][g] = k
            threading.Timer(3, lambda: tgl_bat_qt(TGL["cho"].pop(k, None), pv)).start()
            return
        return tgl_bat_qt(TGL["cho"].pop(k), pv)
    if rep_bj:              # reply tin brief (kèm ảnh được, fen 3/11): Claude sửa brief đó
        return tgl_sua_brief(rep_bj, text, anh)
    if tgl_nhom() and not goi:            # nhóm: chuyện thường giữa người với người, bot không đụng
        return
    mb = re.match(r"^\s*/brief(?:@\w+)?\s*", text, re.I)
    if lenh.startswith("/") and not mb:
        return tgl_gui("Lệnh lạ.\n\n" + tgl_huong_dan())
    chu_de = (text[mb.end():] if mb else text).strip()
    if len(chu_de) < 3:
        return tgl_gui("Gõ chủ đề bài, vd: laptop cho dân kiến trúc")
    kenh = tgl_doan_kenh(chu_de)
    kh = tgl_khach_cua(fr)
    if kenh:
        return tgl_bat_brief(kenh, chu_de, {"_khach": kh} if kh else None)
    k = tgl_cho_them({"loai": "brief", "text": chu_de, "kh": kh})
    tgl_gui("✍ Kênh nào? “%s”" % short(chu_de, 200),
            [[{"text": "💻 Laptop", "callback_data": "br:%s:laptop" % k}, {"text": "📱 iPad", "callback_data": "br:%s:ipad" % k}],
             [{"text": "✖ Bỏ", "callback_data": "huy:%s" % k}]])


def tgl_bam(q):
    fr, msg = q.get("from") or {}, q.get("message") or {}

    def tra(t=""):
        try:
            tg_call("answerCallbackQuery", {"callback_query_id": q["id"], "text": t[:190]}, timeout=15)
        except Exception:
            pass

    def bo_nut():
        try:
            tg_call("editMessageReplyMarkup", {"chat_id": (msg.get("chat") or {}).get("id"), "message_id": msg.get("message_id"),
                                               "reply_markup": json.dumps({"inline_keyboard": []})}, timeout=15)
        except Exception:
            pass

    rieng = bool(tgl_nhom() and (msg.get("chat") or {}).get("type") == "private" and (msg.get("chat") or {}).get("id") == fr.get("id")
                 and tg_rieng_co(fr.get("id")))
    if not tgl_noi() or (not rieng and ((not tgl_nhom() and not tgl_chu(fr)) or (msg.get("chat") or {}).get("id") != CFG.get("tg_lenh_chat"))):
        return tra()
    TGL["lan_cuoi"] = now()
    loai, _, du = (q.get("data") or "").partition(":")
    if rieng and loai not in ("xem", "dd", "cap"):
        return tra("Ra lệnh trong nhóm nha")
    # nhóm: slide / caption gửi vào chat riêng của người bấm (fen 12/11 20h04)
    toi = fr.get("id") if tgl_nhom() else None
    if loai == "bg":
        if du in ("bat", "tat", "qt") and not tgl_chu(fr):
            return tra("Chỉ %s làm việc này" % tgl_ten_chu())
        return tgl_bam_bang(du, tra)
    if loai in ("qt", "qtk") and not tgl_chu(fr):
        return tra("Ghi quy tắc chỉ %s làm được" % tgl_ten_chu())
    if loai == "xem" and re.fullmatch(r"[0-9a-zA-Z_-]{6,64}", du):     # chỉ xem: lúc Remote tắt vẫn xem được
        kx = "%s:%s" % (du, toi or "")          # chặn gửi trùng theo từng chat nhận (nhóm: mỗi người 1 chat riêng)
        dang, vua = TGL.setdefault("xem_dang", set()), TGL.setdefault("xem_luc", {}).get(kx, 0)
        if kx in dang:             # bấm 2 lần liền (bảng ghim + danh sách): không gửi album 2 lần
            return tra("Đang gửi bài này, chờ chút nha")
        if now() - vua < 60:
            return tra("Vừa gửi bài này lúc %s, kéo lên xem nha" % time.strftime("%H:%M", time.localtime(vua)))
        if toi and not tg_rieng_co(toi):
            tg_rieng_loi(toi, " ".join(y for y in (fr.get("first_name"), fr.get("last_name")) if y), "chua dang ky")
            return tra("Bấm @%s → Start 1 lần để nhận bài riêng" % (CFG.get("telegram_bot") or "bot"))
        dang.add(kx)
        tra(("Bài trước gửi xong sẽ tới bài này" if TGL_KHOA_XEM.locked() else "Đang gửi slide…") + (" (vào chat riêng với bot)" if toi and not rieng else ""))
        threading.Thread(target=tgl_xem_nen, args=(du, toi), daemon=True).start()
        return
    # ✅ Đã đăng xong: chỉ ghi sổ (app chuyển bài sang tab Đã đăng), lúc Remote tắt vẫn bấm được (fen 5/11)
    if loai == "dd" and re.fullmatch(r"[0-9a-zA-Z_-]{6,64}", du):
        try:
            danh_dau_dang(du, {})
        except ValueError as e:
            return tra(str(e))
        tra("Đã chuyển sang Đã đăng")
        bo_nut()
        tgl_gui("✅ Đã đăng: %s" % ten_hien(load_job(du) or {})[0], chat=fr.get("id") if rieng else None)
        return tgl_bang(ep=True)
    if not CFG.get("tg_lenh"):
        return tra("Remote đang tắt, nhắn /bat để bật rồi bấm lại")
    if loai in ("br", "qt", "gy"):
        k, _, gt = du.partition(":")
        p = TGL["cho"].pop(k, None)
        if not p:
            tra("Hết hạn rồi, fen nhắn lại nha")
            return bo_nut()
        tra()
        bo_nut()
        if loai == "br" and gt in CFG["kenh"]:
            kh = tgl_khach_cua(fr) or p.get("kh")
            return tgl_bat_brief(gt, p["text"], {"_khach": kh} if kh else None)
        if loai == "qt" and gt in QT_PHAM_VI:
            return tgl_bat_qt(p, gt)
        if loai == "gy":
            try:
                return tgl_bat_brief(p["kenh"], p["goi_y"][int(gt)])
            except (ValueError, IndexError, KeyError):
                return
        return
    if loai == "huy":
        TGL["cho"].pop(du, None)
        tra("Đã bỏ")
        return bo_nut()
    if loai == "cap" and re.fullmatch(r"[0-9a-zA-Z_-]{6,64}", du):
        try:
            viet_caption(du, {})
        except ValueError as e:
            return tra(str(e).split("|")[-1])
        tra("Claude đang viết caption…")
        bo_nut()
        tgl_gui("✍ Đang viết caption…", chat=fr.get("id") if rieng else None)
        return threading.Thread(target=tgl_cho_caption, args=(du, 900, fr.get("id") if rieng else None), daemon=True).start()
    if loai in ("chay", "chcv", "lai", "bo") and re.fullmatch(r"[0-9a-zA-Z_-]{6,64}", du):
        if loai == "bo":
            with LOCK:
                j = load_job(du)
                if j:
                    j.setdefault("tg", {})["bo"] = now()
                    save_job(j)
            tra("Đã bỏ brief này")
            return bo_nut()
        if loai == "lai":
            tra("Viết lại…")
            bo_nut()
            return tgl_viet_lai(du)
        return tgl_chay(du, tra, bo_nut, canva=loai == "chcv", fr=fr)
    tra()


def tgl_bat_brief(kenh, chu_de, them=None):
    d = {"kenh": kenh, "chu_de": chu_de}
    d.update(them or {})
    try:
        r = viet_brief(d)
    except ValueError as e:
        return tgl_gui("⚠️ Chưa viết brief được: " + str(e).split("|")[-1])
    tk = CFG["kenh"].get(kenh, {}).get("ten", kenh)
    mid = tgl_gui("✍ Đang viết brief %s: “%s”…" % (tk, short(chu_de, 150)))
    tgl_gan(r["id"], {"cho": mid})
    threading.Thread(target=tgl_cho_viec, args=(r["id"],), daemon=True).start()


def tgl_gan(jid, x):
    with LOCK:
        j = load_job(jid)
        if j:
            j.setdefault("tg", {}).update(x)
            save_job(j)


def tgl_brief_cua(jid):
    return read_text(os.path.join(job_dir(jid), "brief-viet.txt")).replace("\ufeff", "").strip()


def tgl_tim_brief(mid):
    """Tin fen trả lời (reply) thuộc brief nào (tin brief hoặc tin tóm tắt có nút Chạy)."""
    for jid in (sorted(os.listdir(JOBS), reverse=True)[:80] if os.path.isdir(JOBS) else []):
        j = read_json(os.path.join(JOBS, jid, "job.json"))
        tg = (j or {}).get("tg") if (j or {}).get("loai") == "brief" else None
        if isinstance(tg, dict) and tg.get("chat") == CFG.get("tg_lenh_chat") and (tg.get("msg") == mid or mid in (tg.get("msgs") or [])):
            return jid
    return None


def tgl_viet_lai(jid):
    j = load_job(jid)
    if not j or j.get("loai") != "brief":
        return tgl_gui("Không thấy brief đó nữa, fen nhắn lại chủ đề nha.")
    bv = tgl_brief_cua(jid)
    tgl_bat_brief(j.get("kenh"), j.get("chu_de") or j.get("tieu_de") or "", {
        "brief": bv, "brief_cua": "claude" if bv else "", "chu_de_cu": j.get("chu_de") or "",
        "ghi_chu": "Fen bấm Viết lại trên Telegram: viết bản khác (góc khác, bìa khác), vẫn đúng chủ đề này."})


def tgl_sua_brief(jid, tin, anh=None):
    """Fen reply tin brief: 1 lượt Chat sửa brief như ô chat dưới Brief trong app."""
    j = load_job(jid)
    if not j:
        return tgl_gui("Không thấy brief đó nữa.")
    tgl_gan(jid, {"bo": now()})        # bản cũ thôi dùng, nút Chạy đi theo bản sửa
    ls = list((j.get("tg") or {}).get("lich_su") or [])
    try:
        r = chat_brief({"kenh": j.get("kenh"), "tin": tin, "anh": anh or [], "chu_de": j.get("chu_de") or "", "brief": tgl_brief_cua(jid), "lich_su": ls})
    except ValueError as e:
        return tgl_gui("⚠️ Chưa sửa được: " + str(e).split("|")[-1])
    mid = tgl_gui("✏️ Đang sửa brief…")
    tgl_gan(r["id"], {"cho": mid, "goc": jid, "brief_goc": tgl_brief_cua(jid), "lich_su": (ls + [{"text": tin}])[-8:]})
    threading.Thread(target=tgl_cho_viec, args=(r["id"],), daemon=True).start()


def tgl_chay(jid, tra, bo_nut, canva=False, fr=None):
    with LOCK:
        j = load_job(jid)
        if not j or j.get("loai") != "brief":
            return tra("Không thấy brief này")
        tg = j.get("tg") or {}
        if tg.get("chay"):
            return tra("Brief này đã chạy rồi")
        if tg.get("bo"):
            return tra("Brief này đã bỏ / đã có bản sửa")
        bv = tgl_brief_cua(jid) or (tg.get("brief_goc") or "")
        if len(bv) < 5:
            return tra("Brief trống")
        j.setdefault("tg", {})["chay"] = "dang"
        save_job(j)
    th = theme_goi_y(j.get("kenh"), j.get("chu_de") or "\n".join([x for x in bv.splitlines() if x.strip()][:2])) if canva else None   # fen 10/11 15h24: Telegram dựng Canva dùng theme hợp dạng bài
    tra(("Bắt đầu dựng trên Canva theo theme \"%s\"…" % re.sub(r"^\s*carousel\s+tiktok\s*", "", th.get("ten") or "", flags=re.I) if th else "Bắt đầu dựng trên Canva…") if canva else "Bắt đầu dựng…")
    bo_nut()
    try:
        nguoi = ({"id": fr["id"], "ten": " ".join(y for y in (fr.get("first_name"), fr.get("last_name")) if y).strip() or fr.get("username") or ""}
                 if tgl_nhom() and fr and fr.get("id") else None)     # nhóm: bài xong gửi riêng người bấm Chạy
        kh = tgl_khach_cua(fr) or j.get("khach")       # người gán máy dùng chung: bài của máy đó (fen 15/11 "cả 2 chiều")
        tps = theme_ps_may(kh, j.get("kenh")) if kh and not canva else ""     # máy dùng chung phải có theme: theme máy đó dùng gần nhất
        if kh and not canva and not tps:
            raise ValueError("Máy %s chưa dùng theme Photoshop nào: mở app trên máy đó chọn theme cho 1 bài, hoặc bấm 🎨 Dựng Canva" % (kh.get("ten") or ""))
        job = create_job({"kenh": j.get("kenh"), "brief": bv, "tu_tg": True, "dung_bang": "canva" if canva else "",
                          "theme_canva": th["id"] if th else "", "_tg_nguoi": nguoi, **({"_khach": kh, "theme_ps": tps} if kh else {})})
    except ValueError as e:
        tgl_gan(jid, {"chay": None})
        return tgl_gui("⚠️ Chưa chạy được: " + str(e).split("|")[-1])
    tgl_gan(jid, {"chay": job["id"]})
    ten, tk = ten_hien(job)[0], CFG["kenh"].get(job.get("kenh"), {}).get("ten", job.get("kenh"))
    rg = " · xong bot gửi riêng cho %s" % job["tg_nguoi"]["ten"] if job.get("tg_nguoi") else ""
    tb = " · ⚠️ trùng bài đã có (chỉ báo)" if job.get("trung_bao") else ""
    if job.get("cho_admin"):
        tgl_gui("⏸ Bài trùng bài đã có, chưa dựng: %s (%s). Fen bấm ▶️ Vẫn dựng / Huỷ trên app máy shop." % (ten, tk))
    elif job.get("status") == "hen" and job.get("xep_hang"):
        tgl_gui("⏳ Xếp hàng thứ %d: %s (%s)%s%s" % (job.get("thu") or 1, ten, tk, rg, tb))
    else:
        tgl_gui("▶️ Đang dựng: %s (%s)%s%s" % (ten, tk, rg, tb))
    log("tg lenh: chay bai %s tu brief %s" % (job["id"], jid))
    tgl_bang(ep=True)


def tgl_bat_qt(p, pv):
    if not p:
        return
    try:
        r = ghi_quy_tac({"text": p["text"], "pham_vi": pv, "anh": p.get("anh") or []})
    except ValueError as e:
        return tgl_gui("⚠️ Chưa ghi được quy tắc: " + str(e).split("|")[-1])
    na = len(p.get("anh") or [])
    mid = tgl_gui("📏 Đang ghi quy tắc (%s%s): “%s”" % (TGL_PV.get(pv, pv), ", %d ảnh" % na if na else "", short(p["text"], 150)))
    tgl_gan(r["id"], {"cho": mid})
    threading.Thread(target=tgl_cho_viec, args=(r["id"],), daemon=True).start()


def tgl_cho_viec(jid, han=2400):
    """Chờ việc ẩn (brief / chat sửa brief / quy tắc) xong rồi báo kết quả về chat lệnh (1 lần)."""
    bd = now()
    while True:
        time.sleep(4)
        try:
            j, _ = parse_job(jid)          # Claude đã thoát mà chưa chốt thì parse_job chốt xong / lỗi
        except Exception:
            j = read_json(os.path.join(JOBS, jid, "job.json"))
        if not j:
            return
        if j.get("status") not in ("dang-chay", "moi"):
            break
        if now() - bd > han:
            return tgl_gui("⏳ Việc \"%s\" chạy quá %d phút chưa xong, fen mở app xem nha." % (short(j.get("tieu_de") or "", 60), han // 60))
    with LOCK:
        j = load_job(jid)
        if not j or (j.get("tg") or {}).get("bao"):
            return
        j.setdefault("tg", {})["bao"] = now()
        save_job(j)
    try:
        (tgl_bao_qt if j.get("loai") == "quy-tac" else tgl_bao_brief)(jid)
    except Exception:
        log(traceback.format_exc())


def _tgl_dong(ls, key):
    return [re.sub(r"[*_`]+", "", re.sub(r"^\W*%s\s*:\s*" % key, "", x, flags=re.I)).strip() for x in ls if re.match(r"^\W*%s\s*:" % key, x, re.I)]


def tgl_bao_brief(jid):
    v = job_view(jid) or {}
    j = v.get("job") or {}
    jj = load_job(jid) or {}
    tg = jj.get("tg") or {}
    tk = CFG["kenh"].get(j.get("kenh"), {}).get("ten", j.get("kenh"))
    ls = [x.strip() for x in (v.get("final") or "").splitlines() if x.strip()]
    bv, st = v.get("brief_viet") or "", j.get("status")
    if jj.get("chat") and (v.get("final") or "").strip():     # nhớ câu Claude trả lời cho lần fen reply sửa tiếp
        tgl_gan(jid, {"lich_su": (list(tg.get("lich_su") or []) + [{"ai": True, "text": short(v["final"], 300)}])[-8:]})
    if st == "dung":
        return tgl_gui("Đã dừng việc viết brief.")
    if st != "xong":
        return tgl_gui("⚠️ Chưa viết được brief: %s" % short(v.get("ly_do") or "Claude dừng giữa chừng", 300),
                       [[{"text": "🔄 Viết lại", "callback_data": "lai:" + (tg.get("goc") or jid)}]])
    if jj.get("chat") and not bv:      # chat sửa brief mà Claude chỉ trả lời / góp ý: bản gốc dùng tiếp
        goc = tg.get("goc")
        if goc:
            tgl_gan(goc, {"bo": None})
        return tgl_gui("💬 " + re.sub(r"[*_`]+", "", v.get("final") or "Claude không đổi brief.").strip()[:3000],
                       [[{"text": "▶️ Chạy bản đang có", "callback_data": "chay:" + goc}]] if goc else None)
    trung, goi_y = _tgl_dong(ls, "TRUNG"), _tgl_dong(ls, "GOI_Y")
    if not bv and trung:
        k = tgl_cho_them({"loai": "gy", "kenh": j.get("kenh"), "goi_y": goi_y[:4]})
        nut = [[{"text": "✍ " + short(x, 45), "callback_data": "gy:%s:%d" % (k, i)}] for i, x in enumerate(goi_y[:4])]
        return tgl_gui("⚠️ Trùng bài cũ: %s\nClaude không viết. %s" % (short(trung[0], 200), "Chủ đề chưa làm, bấm để viết:" if nut else "Fen gõ chủ đề khác nha."), nut or None)
    if not bv:
        return tgl_gui("⚠️ Claude chạy xong nhưng không ra brief: %s" % short(v.get("final") or "?", 300),
                       [[{"text": "🔄 Viết lại", "callback_data": "lai:" + jid}]])
    msgs = tgl_gui_dai("📝 Brief %s%s:\n\n%s" % (tk, " (đã sửa)" if jj.get("chat") else "", bv))
    hieu = next((re.sub(r"[*_`]+", "", x).strip() for x in ls if re.match(r"^\W*Chủ đề\s*:", x, re.I)), "")
    # 10/11: DANH_GIA / VI_SAO / KHAC_BAI_CU / RUI_RO (brief cũ: LOI_ICH / CAN_NHAC)
    mot = lambda k: (_tgl_dong(ls, k) or [""])[0]
    dg, vs, kc, cn = mot("DANH_GIA"), mot("VI_SAO"), mot("KHAC_BAI_CU"), mot("RUI_RO") or mot("CAN_NHAC")
    li = _tgl_dong(ls, "LOI_ICH")
    ts = ["✓ " + (hieu or ("Đã sửa: " + short(re.sub(r"[*_`]+", "", v.get("final") or ""), 300) if jj.get("chat") else "Brief xong"))]
    if dg:
        ts.append(("🟢 " if re.match(r"^nên làm", dg, re.I) else "🔴 " if re.match(r"^nên bỏ", dg, re.I) else "🟡 ") + dg)
    if vs:
        ts.append("• Vì sao: " + vs)
    if kc:
        ts.append("• Khác bài cũ: " + kc)
    ts += ["• " + x for x in li]
    if cn and not re.match(r"^không có\.?$", cn, re.I):
        ts.append("⚠️ " + cn)
    st_ = mot("SOAT_TRUNG")     # fen 4/12 agent tổng chống trùng
    if st_ and not re.match(r"^không\.?$", st_, re.I):
        ts.append("🔁 Trùng: " + st_)
    ts.append("↩️ Reply tin này để sửa")
    chay = [{"text": "▶️ Chạy Photoshop" if canva_mau(jj.get("kenh")) else "▶️ Chạy dựng bài", "callback_data": "chay:" + jid}]
    if canva_mau(jj.get("kenh")):     # fen 6/11 "cho nút chọn làm trên canva hoặc photoshop"
        chay.append({"text": "🎨 Chạy Canva", "callback_data": "chcv:" + jid})
    mid = tgl_gui("\n".join(ts), [chay, [{"text": "🔄 Viết lại", "callback_data": "lai:" + jid}, {"text": "✖ Bỏ", "callback_data": "bo:" + jid}]])
    tgl_gan(jid, {"msg": mid, "msgs": msgs, "chat": CFG.get("tg_lenh_chat")})


def tgl_bao_qt(jid):
    v = job_view(jid) or {}
    st = (v.get("job") or {}).get("status")
    if st == "xong" and (v.get("final") or "").strip():
        return tgl_gui("📏 " + re.sub(r"[*_`]+", "", v["final"]).strip()[:3500])
    if st == "dung":
        return tgl_gui("Đã dừng ghi quy tắc.")
    tgl_gui("⚠️ Chưa ghi được quy tắc: " + short(v.get("ly_do") or "Claude dừng giữa chừng", 300))


def _tgl_so_lieu(chi_tiet=True):
    """Số liệu cho /tinhhinh và bảng điều khiển ghim: bài đang dựng, xếp hàng, hẹn, chờ / đã đăng theo kênh."""
    ic = {"laptop": "💻", "ipad": "📱"}
    tenk = lambda k: "%s %s" % (ic.get(k, ""), CFG["kenh"].get(k, {}).get("ten", k))
    d = {"dang": [], "xep": [], "hen": [], "viet": [], "loi": 0, "cho_dang": {}, "cho_ds": [], "da_dang": {}, "da_nay": 0, "ic": ic, "tenk": tenk}
    hom_nay = time.strftime("%Y-%m-%d")
    for jid in (sorted(os.listdir(JOBS), reverse=True)[:300] if os.path.isdir(JOBS) else []):
        j = read_json(os.path.join(JOBS, jid, "job.json"))
        if not j or j.get("an"):
            continue
        k, s = j.get("kenh"), j.get("status")
        if j.get("loai") in VIEC_AN:
            if s == "dang-chay" and now() - (j.get("created") or 0) < 3600:
                d["viet"].append("%s %s" % (ic.get(k, ""), short(j.get("tieu_de") or "", 60)))
            continue
        ten = ten_hien(j)[0]
        if s == "dang-chay":
            r = (j.get("runs") or [{}])[-1]
            if not pid_alive(r.get("pid"), r.get("started")):
                continue
            ev = ""
            if chi_tiet:
                try:
                    v = job_view(jid, 0) or {}
                    ev = next((e.get("x") or "" for e in reversed(v.get("events") or []) if not e.get("s") and e.get("k") != "text"), "")
                except Exception:
                    pass
            d["dang"].append({"ten": ten, "k": k, "phut": max(1, int(now() - (r.get("started") or now())) // 60), "ev": ev})
        elif s == "hen":
            d["xep" if j.get("xep_hang") else "hen"].append((j.get("hen_luc") or 0, "%s %s" % (ic.get(k, ""), short(ten, 50))))
        elif s in ("loi", "dung"):
            if now() - (j.get("created") or 0) < 86400:
                d["loi"] += 1
        elif s == "xong":
            dd = j.get("da_dang")
            if dd:
                d["da_dang"][k] = d["da_dang"].get(k, 0) + 1
                t = dd.get("lich") or dd.get("t")
                if t and time.strftime("%Y-%m-%d", time.localtime(t)) == hom_nay:
                    d["da_nay"] += 1
            else:
                d["cho_dang"][k] = d["cho_dang"].get(k, 0) + 1
                d["cho_ds"].append((jid, k, ten))
    return d


def tgl_tinh_hinh():
    d = _tgl_so_lieu()
    tenk = d["tenk"]
    ls = ["📊 Tình hình lúc %s" % time.strftime("%H:%M %d/%m")]
    ls += ["▶️ %s (%s · %d phút%s)" % (short(x["ten"], 60), tenk(x["k"]), x["phut"], " · " + short(x["ev"], 50) if x["ev"] else "") for x in d["dang"]] \
        or ["Không có bài nào đang dựng."]
    if d["xep"]:
        ls.append("⏳ Xếp hàng (%d): %s" % (len(d["xep"]), " · ".join(x for _, x in sorted(d["xep"]))))
    if d["hen"]:
        ls.append("🗓 Hẹn làm (%d): %s" % (len(d["hen"]), " · ".join("%s lúc %s" % (x, time.strftime("%H:%M %d/%m", time.localtime(t))) for t, x in sorted(d["hen"]))))
    if d["viet"]:
        ls.append("✍ Đang viết: " + " · ".join(d["viet"]))
    if d["loi"]:
        ls.append("⚠️ %d bài dừng giữa chừng trong 24 giờ qua, mở app bấm Chạy tiếp." % d["loi"])
    ls.append("📮 Chờ đăng: " + " · ".join("%s %d" % (tenk(k), d["cho_dang"].get(k, 0)) for k in CFG["kenh"]))
    ls.append("✅ Đã đăng: " + " · ".join("%s %d" % (tenk(k), d["da_dang"].get(k, 0)) for k in CFG["kenh"]) + (" (hôm nay %d)" % d["da_nay"] if d["da_nay"] else ""))
    ci = claude_info()
    ls.append("Claude trên máy shop: " + ("đã đăng nhập ✓" if ci.get("login") else "CHƯA đăng nhập, mở app bấm Đăng nhập" if ci.get("login") is False else "chưa rõ"))
    return "\n".join(ls)


# ---------- bảng điều khiển ghim đầu chat lệnh (fen 30/10 17h22 "tạo giao diện điều khiển rồi ghi ở telegram", chọn "bảng điều khiển
# ghim đầu chat"): 1 tin có nút, app tự sửa tin đó khi tình hình đổi (bài chạy / xếp hàng / xong, bật tắt Remote)
BANG_CHO = 5   # số bài chờ đăng hiện tên ngay trên bảng ghim (fen 5/11 "coi được tên bài đang chờ để bấm gửi")


def tgl_bang_nut(cho=None):
    """cho: [(jid, kenh, tên)] bài chờ đăng mới trước; BANG_CHO bài đầu thành nút, bấm là gửi slide + caption (xem:)."""
    bat = bool(CFG.get("tg_lenh"))
    cho = cho or []
    ic = {"laptop": "💻", "ipad": "📱"}
    nut = [[{"text": "⚪ Tắt" if bat else "🟢 Bật", "callback_data": "bg:tat" if bat else "bg:bat"},
            {"text": "🔄", "callback_data": "bg:moi"}, {"text": "❓", "callback_data": "bg:help"}],
           [{"text": "✍ Brief", "callback_data": "bg:brief"}, {"text": "📏 Quy tắc", "callback_data": "bg:qt"}],
           [{"text": "📮 Tất cả %d bài chờ" % len(cho) if len(cho) > BANG_CHO else "📮 Chờ đăng", "callback_data": "bg:cho"},
            {"text": "📊 Tình hình", "callback_data": "bg:th"}]]
    return nut + [[{"text": "%s %s" % (ic.get(k, ""), short(ten, 40)), "callback_data": "xem:" + jid}] for jid, k, ten in cho[:BANG_CHO]]


def tgl_bang_chu():
    """(chữ bảng, dấu để biết tình hình đổi chưa: không tính số phút, giờ)."""
    d = _tgl_so_lieu(chi_tiet=False)
    ic = d["ic"]
    bat = bool(CFG.get("tg_lenh"))
    ls = ["🎛 Poly Dựng Bài · " + ("🟢 Remote bật" if bat else "⚪ Remote tắt")]
    ls += ["▶️ Đang dựng: %s (%s %d')" % (short(x["ten"], 45), ic.get(x["k"], ""), x["phut"]) for x in d["dang"]] \
        or ["▶️ Không có bài đang dựng"]
    phu = []
    if d["xep"]:
        phu.append("⏳ Xếp hàng %d" % len(d["xep"]))
    if d["hen"]:
        phu.append("🗓 Hẹn %d" % len(d["hen"]))
    if d["viet"]:
        phu.append("✍ Đang viết %d" % len(d["viet"]))
    if d["loi"]:
        phu.append("⚠️ Dừng %d" % d["loi"])
    if phu:
        ls.append(" · ".join(phu))
    ls.append("📮 Chờ đăng %s · ✅ Đã đăng %s" % (" ".join("%s%d" % (ic.get(k, k), d["cho_dang"].get(k, 0)) for k in CFG["kenh"]),
                                                " ".join("%s%d" % (ic.get(k, k), d["da_dang"].get(k, 0)) for k in CFG["kenh"])))
    if d["cho_ds"]:
        ls.append("👇 Bấm tên bài chờ đăng để nhận slide + caption")
    ci = _CLAUDE.get("login")
    if ci is False:
        ls.append("⚠️ Claude máy shop CHƯA đăng nhập")
    dau = json.dumps([bat, [(x["ten"], x["k"]) for x in d["dang"]], len(d["xep"]), len(d["hen"]), len(d["viet"]), d["loi"],
                      d["cho_dang"], d["da_dang"], ci, d["cho_ds"][:BANG_CHO]], ensure_ascii=False, sort_keys=True)
    ls.append("🕒 %s" % time.strftime("%H:%M %d/%m"))
    return "\n".join(ls), dau, d["cho_ds"]


def tgl_bang(moi=False, ep=False):
    """Gửi bảng mới + ghim (moi), hoặc sửa bảng đang ghim khi tình hình đổi / có bài đang dựng thì 5 phút 1 lần (ep: sửa luôn)."""
    if not tgl_noi():
        return
    with TGL_KHOA_BANG:
        chu, dau, cho = tgl_bang_chu()
        mid, chat = CFG.get("tg_lenh_bang"), CFG["tg_lenh_chat"]
        if not moi and mid and not ep and dau == TGL.get("bang_dau") and (now() - TGL.get("bang_luc", 0) < 300 or "Đang dựng:" not in chu):
            return
        nut = json.dumps({"inline_keyboard": tgl_bang_nut(cho)}, ensure_ascii=False)
        if mid and not moi:
            try:
                tg_call("editMessageText", {"chat_id": chat, "message_id": mid, "text": chu, "reply_markup": nut}, timeout=20)
                TGL["bang_dau"], TGL["bang_luc"] = dau, now()
                return
            except Exception as e:
                l = str(e).lower()
                if "not modified" in l:
                    TGL["bang_dau"], TGL["bang_luc"] = dau, now()
                    return
                if "not found" not in l and "can't be edited" not in l:
                    TGL["bang_luc"] = now()       # lỗi mạng: thử lại lượt sau, không gửi bảng mới
                    return
        moi_id = tgl_gui(chu, tgl_bang_nut(cho))
        if not moi_id:
            return
        try:
            tg_call("pinChatMessage", {"chat_id": chat, "message_id": moi_id, "disable_notification": "true"}, timeout=20)
        except Exception as e:
            log("tg lenh: ghim bang loi %s" % e)
        if mid and mid != moi_id:
            try:
                tg_call("unpinChatMessage", {"chat_id": chat, "message_id": mid}, timeout=20)
            except Exception:
                pass
        save_cfg_keys({"tg_lenh_bang": moi_id})
        TGL["bang_dau"], TGL["bang_luc"] = dau, now()


def tgl_ds_cho():
    """Nút 📮 Bài chờ đăng: danh sách bài xong chưa đăng (mới trước), bấm bài là gửi slide + caption về chat."""
    ic = {"laptop": "💻", "ipad": "📱"}
    ds = []
    for jid in (sorted(os.listdir(JOBS), reverse=True)[:300] if os.path.isdir(JOBS) else []):
        j = read_json(os.path.join(JOBS, jid, "job.json"))
        if j and j.get("loai") not in VIEC_AN and not j.get("an") and j.get("status") == "xong" and not j.get("da_dang"):
            ds.append(j)
    if not ds:
        return tgl_gui("📮 Không có bài chờ đăng.")
    nut = [[{"text": "%s %s" % (ic.get(j.get("kenh"), ""), short(ten_hien(j)[0], 48)), "callback_data": "xem:" + j["id"]}] for j in ds[:15]]
    tgl_gui("📮 Chờ đăng (%d%s):" % (len(ds), ", 15 bài mới nhất" if len(ds) > 15 else ""), nut)


# ---------------------------------------------------------------- nhắc bài chờ đăng (fen 15/11 10h chọn "Nhắc bài chờ đăng")
# Mỗi sáng (mặc định 8h, máy shop mở muộn thì nhắc ngay lúc mở, trước 12h) gửi 1 lần: album ảnh bìa + danh sách
# bài hẹn đăng hôm nay và bài xong chờ quá 1 ngày chưa đăng, bấm bài nhận đủ slide + caption (như /cho). Không có thì không nhắn.
# Bài máy dùng chung không tính (bài của người khác). config: "nhac_cho_dang": false để tắt, "nhac_cho_dang_gio": 8.
NHAC_CHO_FILE = os.path.join(APP, "nhac-cho-dang.json")


def nhac_cho_ds(luc=None):
    """(hẹn hôm nay, chờ quá 1 ngày): bài xong chưa đăng của máy shop. Hẹn sớm trước, chờ lâu trước."""
    luc = luc or now()
    hom = time.strftime("%Y-%m-%d", time.localtime(luc))
    hen, lau = [], []
    for jid in (sorted(os.listdir(JOBS), reverse=True)[:300] if os.path.isdir(JOBS) else []):
        j = read_json(os.path.join(JOBS, jid, "job.json"))
        if not j or j.get("loai") in VIEC_AN or j.get("an") or j.get("khach") or j.get("status") != "xong" or j.get("da_dang"):
            continue
        h = j.get("hen_dang")
        xong = ((j.get("runs") or [{}])[-1].get("ended")) or j.get("created") or luc
        if h and time.strftime("%Y-%m-%d", time.localtime(h)) == hom:
            hen.append(j)
        elif luc - xong > 86400:
            lau.append((xong, j))
    hen.sort(key=lambda j: j.get("hen_dang") or 0)
    return hen, [j for _, j in sorted(lau, key=lambda x: x[0])]


def nhac_cho_dang(luc=None):
    """Gửi lời nhắc sáng. Trả số bài đã nhắc (0: không có gì để nhắc / chưa nối Telegram)."""
    luc = luc or now()
    hen, lau = nhac_cho_ds(luc)
    if not hen and not lau:
        return 0
    ic = {"laptop": "💻", "ipad": "📱"}
    dong = ["☀️ Nhắc đăng bài sáng %s" % time.strftime("%d/%m", time.localtime(luc))]
    if hen:
        dong += ["", "⏰ Hẹn đăng hôm nay (%d):" % len(hen)] + ["• %s %s · %s" % (ic.get(j.get("kenh"), ""), short(ten_hien(j)[0], 60),
                time.strftime("%H:%M", time.localtime(j["hen_dang"]))) for j in hen[:10]]
    if lau:
        dong += ["", "🕰 Xong rồi, chờ quá 1 ngày chưa đăng (%d):" % len(lau)] + ["• %s %s · %d ngày" % (ic.get(j.get("kenh"), ""), short(ten_hien(j)[0], 60),
                max(1, int((luc - ((j.get("runs") or [{}])[-1].get("ended") or j.get("created") or luc)) // 86400))) for j in lau[:10]]
        if len(lau) > 10:
            dong.append("… và %d bài nữa (gõ /cho xem hết)" % (len(lau) - 10))
    ds = (hen + lau)[:10]
    lenh = CFG.get("tg_lenh_chat")
    chat = lenh or CFG.get("telegram_chat")
    if not chat or not CFG.get("telegram_token"):
        return 0
    # album ảnh bìa (slide 1) của tối đa 6 bài đầu danh sách
    bia = []
    for j in ds[:6]:
        sl = list_slides(j.get("thu_muc_bai"))
        if sl and os.path.getsize(sl[0]["path"]) < 9.5e6:
            bia.append((j, sl[0]))
    try:
        if len(bia) == 1:
            with open(bia[0][1]["path"], "rb") as f:
                tg_call("sendPhoto", {"chat_id": chat, "caption": short(ten_hien(bia[0][0])[0], 200)}, {"photo": (bia[0][1]["name"], f.read())}, timeout=120)
        elif bia:
            media, files = [], {}
            for k, (j, x) in enumerate(bia):
                with open(x["path"], "rb") as f:
                    files["f%d" % k] = (x["name"], f.read())
                media.append({"type": "photo", "media": "attach://f%d" % k, "caption": short(ten_hien(j)[0], 200)})
            tg_call("sendMediaGroup", {"chat_id": chat, "media": json.dumps(media, ensure_ascii=False)}, files, timeout=180)
    except Exception as e:
        log("nhac cho dang: gui anh bia loi %s" % e)
    nut = [[{"text": "📷 %s %s" % (ic.get(j.get("kenh"), ""), short(ten_hien(j)[0], 44)), "callback_data": "xem:" + j["id"]}] for j in ds] if lenh else None
    if nut:
        dong += ["", "Bấm bài để nhận đủ slide + caption."]
    gui = tgl_gui("\n".join(dong), nut, chat=chat)
    log("nhac cho dang: %d hen, %d cho lau%s" % (len(hen), len(lau), "" if gui else " (gui loi)"))
    return len(hen) + len(lau) if gui else 0


def nhac_cho_lich():
    """Mỗi phút xem: tới giờ nhắc (mặc định 8h) mà hôm nay chưa nhắc, và chưa quá 12h, thì nhắc 1 lần."""
    time.sleep(60)
    while True:
        try:
            gio = int(CFG.get("nhac_cho_dang_gio", 8) or 8)
            lt = time.localtime()
            hom = time.strftime("%Y-%m-%d", lt)
            if CFG.get("nhac_cho_dang", True) and gio <= lt.tm_hour < max(gio + 1, 12) and (read_json(NHAC_CHO_FILE, {}) or {}).get("ngay") != hom:
                write_json(NHAC_CHO_FILE, {"ngay": hom, "t": now(), "bai": nhac_cho_dang()})
        except Exception:
            log("nhac cho dang loi: " + traceback.format_exc())
        time.sleep(60)


def tgl_xem(jid, rieng=None):
    """Gửi đủ slide (album như nút Gửi Telegram) + caption + câu ghim của 1 bài về chat lệnh (hoặc chat riêng `rieng`), kèm nút Đã đăng."""
    j = load_job(jid)
    if not j:
        return tgl_gui("Không thấy bài này nữa.", chat=rieng)
    chat = rieng or CFG.get("tg_lenh_chat")

    def gui(text, nut=None):      # mọi tin của lượt xem này về cùng 1 chat
        return tgl_gui(text, nut, chat=chat)
    sl = list_slides(j.get("thu_muc_bai"))
    ten = ten_hien(j)[0]
    tk = CFG["kenh"].get(j.get("kenh"), {}).get("ten", j.get("kenh"))
    if not sl:
        return gui("Bài %s chưa có slide." % ten)
    if gui("📷 %s · %d slide" % (ten, len(sl))) is None and rieng:      # chưa bấm Start bot: nhắc trong nhóm
        tg_rieng_loi(rieng, (CFG.get("tg_rieng") or {}).get(str(rieng)), "khong gui duoc")
        return False
    file_goc = bool(CFG.get("telegram_file")) or any(os.path.getsize(x["path"]) > 9.5e6 for x in sl)
    kieu = "document" if file_goc else "photo"
    i = 0
    try:
        for c in chia_nhom(len(sl)):
            nhom = sl[i:i + c]
            i += c
            if len(nhom) == 1:
                with open(nhom[0]["path"], "rb") as f:
                    tg_call("sendDocument" if file_goc else "sendPhoto", {"chat_id": chat}, {kieu: (nhom[0]["name"], f.read())}, timeout=300)
            else:
                media, files = [], {}
                for k, x in enumerate(nhom):
                    with open(x["path"], "rb") as f:
                        files["f%d" % k] = (x["name"], f.read())
                    media.append({"type": kieu, "media": "attach://f%d" % k})
                tg_call("sendMediaGroup", {"chat_id": chat, "media": json.dumps(media)}, files, timeout=300)
    except (ValueError, OSError) as e:
        return gui("⚠️ Gửi được %d/%d slide thì lỗi: %s" % (i - c if i else 0, len(sl), (str(e).split("|")[-1] if isinstance(e, ValueError) else "không đọc được file slide")))
    cap, ghim = tach_caption(read_caption(j))
    if cap:            # mỗi cái 1 tin riêng để giữ tin copy
        gui(cap)
    if ghim:
        gui(ghim)
    nut = [[{"text": "✅ Đã đăng xong", "callback_data": "dd:" + jid}] + ([] if rieng else [{"text": "📮 Bài khác", "callback_data": "bg:cho"}])]
    if not cap:
        nut.insert(0, [{"text": "✍ Viết caption", "callback_data": "cap:" + jid}])
    cv = canva_doc(jid)
    gui(("Giữ tin để copy. Đăng xong bấm ✅." if cap else "Chưa có caption.") + ("\n🎨 Canva: " + cv["edit_url"] if cv else ""), nut)
    return True


def tgl_xem_nen(jid, chat=None):
    ok = False
    with TGL_KHOA_XEM:
        try:
            ok = tgl_xem(jid, chat) is True
        except Exception:
            log(traceback.format_exc())
    kx = "%s:%s" % (jid, chat or "")
    TGL["xem_luc"] = {k: v for k, v in TGL.get("xem_luc", {}).items() if now() - v < 60}
    if ok:
        TGL["xem_luc"][kx] = now()     # gửi xong: 1 phút sau mới gửi lại được
    TGL.setdefault("xem_dang", set()).discard(kx)   # lỗi (không thấy bài, thiếu slide, mạng): bấm lại được ngay


def tgl_cho_caption(jid, han=900, chat=None):
    bd = now()
    while now() - bd < han:
        time.sleep(4)
        try:
            j, _ = parse_job(jid)
        except Exception:
            j = read_json(os.path.join(JOBS, jid, "job.json"))
        if not j or j.get("status") != "dang-chay":
            break
    j = load_job(jid) or {}
    cap, ghim = tach_caption(read_caption(j))
    if not cap:
        return tgl_gui("⚠️ Chưa viết được caption, fen mở app bấm Viết caption.", chat=chat)
    tgl_gui(cap, chat=chat)
    if ghim:
        tgl_gui(ghim, chat=chat)
    tgl_gui("Giữ tin để copy. Đăng xong bấm ✅.", [[{"text": "✅ Đã đăng xong", "callback_data": "dd:" + jid}]
                                                   + ([] if chat else [{"text": "📮 Bài khác", "callback_data": "bg:cho"}])], chat=chat)


def tgl_bam_bang(viec, tra):
    if viec == "bat":
        tra("Đã bật Remote")
        return tgl_cai({"bat": True})
    if viec == "tat":
        tra("Đã tắt Remote")
        return tgl_cai({"bat": False})
    if viec == "moi":
        tra("Đã làm mới")
        return tgl_bang(ep=True)
    if viec == "help":
        tra()
        return tgl_gui(tgl_huong_dan())
    if viec == "th":
        tra()
        return tgl_gui(tgl_tinh_hinh())
    if viec == "cho":               # chỉ xem: lúc Remote tắt vẫn xem được
        tra()
        return tgl_ds_cho()
    if not CFG.get("tg_lenh"):
        return tra("Remote đang tắt, bấm 🟢 Bật Remote trước")
    tra()
    if viec == "brief":
        return tgl_gui("✍ Nhắn chủ đề bài:",
                       markup={"force_reply": True, "input_field_placeholder": "Chủ đề bài…"})
    if viec == "qt":
        mid = tgl_gui("📏 Nhắn quy tắc mới (kèm ảnh được):",
                      markup={"force_reply": True, "input_field_placeholder": "Quy tắc mới…"})
        if mid:
            TGL["hoi_qt"] = mid


def hen_job(jid, data, admin=True):
    """Bài đã hẹn: đổi giờ (hen_luc), sửa brief, hoặc làm ngay (lam_ngay). admin=False: máy dùng chung gọi.
    duyet_trung (chỉ máy shop): bài trùng đang giữ cho chạy (hẹn chưa tới giờ thì chờ giờ hẹn, không thì xếp hàng như thường)."""
    with LOCK:
        job = load_job(jid)
        if not job:
            raise ValueError("Không thấy bài")
        if job.get("status") != "hen":
            raise ValueError("Bài này không còn ở trạng thái hẹn")
        if job.get("cho_admin") and not admin and data.get("lam_ngay"):
            raise ValueError("Bài trùng đang chờ fen xử lý trên máy shop: fen bấm Vẫn dựng thì bài tự chạy")
        if data.get("duyet_trung"):
            if not admin:
                raise ValueError("Chỉ máy shop duyệt được bài trùng")
            if job.pop("cho_admin", None):
                job["duyet_trung"] = now()
                if (job.get("hen_luc") or 0) <= now():
                    job["xep_hang"] = True
                log("admin cho chay bai trung %s" % jid)
            save_job(job)
            return {"ok": True}
        if data.get("lam_ngay") and job.pop("cho_admin", None):     # máy shop bấm Làm ngay = duyệt luôn
            job["duyet_trung"] = now()
        if data.get("brief") is not None:
            b = (data.get("brief") or "").strip()
            if len(b) < 5:
                raise ValueError("Brief trống")
            job["brief"] = b
            with open(os.path.join(job_dir(jid), "brief.txt"), "w", encoding="utf-8") as f:
                f.write(b)
        if data.get("hen_luc"):
            job["hen_luc"] = float(data["hen_luc"])
            job.pop("xep_hang", None)     # bài xếp hàng mà fen đặt giờ thì thành bài hẹn
        if data.get("lam_ngay"):
            if not resolve_claude():
                raise ValueError("Không tìm thấy Claude Code trên máy. Bấm Kiểm lại ở góc trên.")
            job.pop("hen_bao", None)
            job["hen_chay"] = now()
            start_run(job, build_prompt_dung(job), "dung", None, "Dựng bài")
            return {"ok": True, "chay": True}
        save_job(job)
    return {"ok": True}


# ---------- lịch: bài hẹn tới giờ thì dựng (lần lượt từng bài), viết caption xong thì đăng tiếp ----------
_LICH_KHOA = threading.Lock()


def _chay_lich():
    # luồng lich() 15 giây/lần và _reap (bài vừa xong) cùng gọi: chỉ 1 luồng xét hàng chờ mỗi lúc, không chạy trùng / quá giới hạn
    if not _LICH_KHOA.acquire(blocking=False):
        return
    try:
        _chay_lich_1()
    finally:
        _LICH_KHOA.release()


def _chay_lich_1():
    _han_muc_chay_lai()
    chung_canh()
    if now() - (KHO_CHUNG_TT.get("tai") or {}).get("t", 0) > 7200:
        kho_chung_tu_tai()
    jobs = []
    ids = sorted(os.listdir(JOBS)) if os.path.isdir(JOBS) else []
    for jid in ids:
        j = job_nho(jid)                   # chỉ đọc (sửa thì load_job trong LOCK như dưới)
        if j:
            jobs.append(j)
    job_nho_don(set(ids))
    # a) viết caption xong -> mở TikTok / gửi Telegram như fen đã bấm
    for j in jobs:
        if j.get("sau_caption") and j.get("status") in ("xong", "loi", "dung"):
            with LOCK:
                jj = load_job(j["id"])
                act = jj.pop("sau_caption", None) if jj else None
                if jj:
                    save_job(jj)
            if not act or jj.get("status") != "xong":
                continue
            if not tach_caption(read_caption(jj))[0]:
                log("sau caption %s: van chua co caption" % jj["id"])
                continue
            if act == "tiktok" and jj.get("khach"):      # bài máy khác: TikTok mở trên máy đó (fen bấm lại), không mở trên máy shop
                log("sau caption %s: bai may khac, cho bam Dang TikTok tren may do" % jj["id"])
                continue
            try:
                (mo_tiktok if act == "tiktok" else gui_telegram)(jj["id"])
                log("sau caption %s: da %s" % (jj["id"], act))
            except Exception as e:
                log("sau caption %s loi: %s" % (jj["id"], e))
                if CFG.get("telegram_token") and CFG.get("telegram_chat"):
                    _bao_tg("⚠️ Bài %s: viết caption xong nhưng chưa %s được: %s" % (ten_hien(jj)[0], "mở TikTok" if act == "tiktok" else "gửi Telegram", str(e).split("|")[-1]))
    # (a2 tự mở TikTok để hẹn đã bỏ 29/10 17h50: điều khoản TikTok cấm script tự động; fen tự mở bài, tự bấm Schedule)
    # b) bài hẹn tới giờ: làm dần, mỗi lúc tối đa `hen_toi_da` bài đang chạy (mặc định 1)
    den = sorted([j for j in jobs if j.get("status") == "hen" and (j.get("hen_luc") or 0) <= now() and not j.get("cho_admin")],
                 key=lambda j: j.get("hen_luc") or 0)
    if not den:
        return
    dang = [j for j in jobs if j.get("status") == "dang-chay" and j.get("loai") not in VIEC_AN]
    if len(dang) >= int(CFG.get("hen_toi_da") or 1):
        return
    info = claude_info()
    if not resolve_claude() or info.get("login") is False:
        j = den[0]
        if not j.get("hen_bao"):   # báo 1 lần
            with LOCK:
                jj = load_job(j["id"])
                if jj:
                    jj["hen_bao"] = now()
                    save_job(jj)
            if CFG.get("telegram_token") and CFG.get("telegram_chat"):
                _bao_tg("⏰ Tới giờ dựng bài %s nhưng Claude Code trên máy shop %s. Mở app Poly Dựng Bài bấm Đăng nhập, bài sẽ tự chạy." % (ten_hien(j)[0], "chưa đăng nhập" if resolve_claude() else "không chạy được"))
        return
    with LOCK:
        jj = load_job(den[0]["id"])
        if not jj or jj.get("status") != "hen" or jj.get("cho_admin"):
            return
        jj.pop("hen_bao", None)
        jj["hen_chay"] = now()
        try:
            start_run(jj, build_prompt_dung(jj), "dung", None, "Dựng bài (xếp hàng)" if jj.get("xep_hang") else "Dựng bài (hẹn %s)" % time.strftime("%H:%M %d/%m", time.localtime(jj["hen_luc"])))
            log("lich: bat dau bai %s %s" % ("xep hang" if jj.get("xep_hang") else "hen", jj["id"]))
        except Exception as e:
            jj["status"], jj["loi_chay"] = "loi", str(e)
            save_job(jj)
            log("lich: khong chay duoc %s: %s" % (jj["id"], e))


def lich():
    while True:
        time.sleep(CFG.get("lich_giay") or 15)
        try:
            _chay_lich()
        except Exception:
            log(traceback.format_exc())
        try:
            ps_canh_hang()
        except Exception:
            log(traceback.format_exc())
        so_bai_ghi(600)      # sổ bài chung: 10 phút ghi lại 1 lần (trước mỗi lượt viết / dựng cũng ghi)
        try:                 # sổ kho (fen 11/12): kho-web.json mới hơn lần ghi trước (lúc mở app, kho cập nhật) thì ghi lại
            mt = os.path.getmtime(KHO_WEB_F) if os.path.isfile(KHO_WEB_F) else 0
            if mt and mt != _SO_KHO.get("mt"):
                _SO_KHO["mt"] = mt
                so_kho_ghi()
        except OSError:
            pass


TIKTOK_LINK = "https://www.tiktok.com/tiktokstudio/upload?from=webapp&tab=photo"   # fen chốt 29/10


def chrome_ho_so():
    """Các hồ sơ (profile) Chrome trên máy: [{dir, ten, email}] đọc từ Local State (chỉ đọc, không sửa gì của Chrome)."""
    if IS_MAC:
        goc = CFG.get("chrome_user_data") or os.path.expanduser("~/Library/Application Support/Google/Chrome")
    else:
        goc = CFG.get("chrome_user_data") or os.path.join(os.environ.get("LOCALAPPDATA", ""), r"Google\Chrome\User Data")
    ls = read_json(os.path.join(goc, "Local State"), {}) or {}
    info = ((ls.get("profile") or {}).get("info_cache") or {})
    ds = [{"dir": k, "ten": (v.get("name") or k), "email": v.get("user_name") or ""} for k, v in info.items() if isinstance(v, dict)]
    return sorted(ds, key=lambda x: (x["dir"] != "Default", x["dir"]))


def tiktok_cai(data=None):
    """Ô "Đăng TikTok" trong Kiểm máy: chọn Chrome / hồ sơ Chrome + link đăng (qua máy khác không mở nhầm)."""
    data = data or {}
    if data:
        keys = {}
        if "link" in data:
            link = (data.get("link") or "").strip()
            if link and not re.match(r"^https://(www\.)?tiktok\.com/", link):
                raise ValueError("Link đăng phải bắt đầu bằng https://www.tiktok.com/")
            keys["tiktok_upload"] = link
        if "ho_so" in data:
            hs = (data.get("ho_so") or "").strip()
            if hs and hs not in [x["dir"] for x in chrome_ho_so()]:
                raise ValueError("Không thấy hồ sơ Chrome này trên máy")
            keys["chrome_profile"] = hs
        if "ho_so_laptop" in data:     # fen 30/10 18h15: Laptop cũng đăng TikTok web, Chrome hồ sơ riêng (đăng nhập @polystorelaptop)
            hs = (data.get("ho_so_laptop") or "").strip()
            if hs and hs not in [x["dir"] for x in chrome_ho_so()]:
                raise ValueError("Không thấy hồ sơ Chrome này trên máy")
            keys["chrome_profile_kenh"] = dict(CFG.get("chrome_profile_kenh") or {}, laptop=hs)
        if "chrome" in data:
            c = (data.get("chrome") or "").strip().strip('"')
            if IS_MAC:
                c = c.strip("'").rstrip("/")
                if c and not mac_chrome_ok(c):
                    raise ValueError("Không thấy Google Chrome ở đường dẫn này (vd /Applications/Google Chrome.app)")
            elif c and not (os.path.isfile(c) and c.lower().endswith(".exe")):
                raise ValueError("Không thấy file chrome.exe ở đường dẫn này")
            keys["chrome_path"] = c
        if keys:
            save_cfg_keys(keys)
            CFG.update(keys)
        if data.get("thu"):
            mo_chrome(CFG.get("tiktok_upload") or TIKTOK_LINK, data.get("thu_kenh") if data.get("thu_kenh") in CFG["kenh"] else "ipad")
    return {"link": CFG.get("tiktok_upload") or "", "link_mac_dinh": TIKTOK_LINK, "chrome": tim_chrome() or "",
            "chrome_tu_chon": CFG.get("chrome_path") or "", "ho_so": chrome_ho_so(), "ho_so_chon": CFG.get("chrome_profile") or "",
            "ho_so_laptop": (CFG.get("chrome_profile_kenh") or {}).get("laptop") or ""}


def ho_so_kenh(kenh):
    """Hồ sơ Chrome đăng TikTok của kênh: iPad dùng chrome_profile (như cũ), Laptop dùng chrome_profile_kenh.laptop.
    None = chưa chọn (Laptop phải chọn, không mở nhầm hồ sơ @poly.store); "" = Chrome tự chọn."""
    if kenh == "laptop":
        hs = (CFG.get("chrome_profile_kenh") or {}).get("laptop")
        if hs and hs in [x["dir"] for x in chrome_ho_so()]:
            return hs
        # fen 14/11 18h15 "không bật qua chrome đăng liền": chưa chọn (hoặc hồ sơ đã chọn không còn) mà máy có đúng 1 hồ sơ Chrome
        # tên có chữ "laptop" -> dùng luôn hồ sơ đó và nhớ lại, không bắt fen mở Kiểm máy chọn
        ds = [x["dir"] for x in chrome_ho_so() if "laptop" in (x.get("ten") or "").lower()]
        if len(ds) == 1:
            try:
                save_cfg_keys({"chrome_profile_kenh": dict(CFG.get("chrome_profile_kenh") or {}, laptop=ds[0])})
                log("ho so Chrome Laptop tu chon: %s" % ds[0])
            except Exception:
                pass
            return ds[0]
        return hs or None
    return CFG.get("chrome_profile") or ""


def mo_chrome(url, kenh="ipad"):
    ch = tim_chrome()
    if not ch:
        raise ValueError(MAC_KHONG_CHROME if IS_MAC else "Không thấy Chrome trên máy. Mở Kiểm máy > Đăng TikTok, dán đường dẫn chrome.exe.")
    hs = ho_so_kenh(kenh)
    if hs is None:
        raise ValueError("CHON_HO_SO|Chọn hồ sơ Chrome đăng nhập %s (Kiểm máy > Đăng TikTok > Hồ sơ Chrome Laptop) rồi bấm lại."
                         % CFG["kenh"].get(kenh, {}).get("handle", kenh))
    if IS_MAC:
        return mac_mo_chrome(ch, url, hs)
    args = [ch] + (["--profile-directory=" + hs] if hs else []) + [url]
    subprocess.Popen(args, creationflags=CREATE_NO_WINDOW if IS_WIN else 0)


def tim_chrome():
    if IS_MAC:
        return mac_tim_chrome()
    c = CFG.get("chrome_path")
    if c and os.path.isfile(c):
        return c
    for p in [os.path.join(os.environ.get(k, ""), r"Google\Chrome\Application\chrome.exe") for k in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]:
        if os.path.isfile(p):
            return p
    return shutil.which("chrome") or shutil.which("google-chrome")


def mo_tiktok(jid):
    job = load_job(jid)
    if not job:
        raise ValueError("Không thấy bài")
    if not list_slides(job.get("thu_muc_bai")):
        raise ValueError("Bài chưa có slide")
    # fen chốt 29/10: đăng bằng link này (mở thẳng tab Photos); Chrome / hồ sơ Chrome chọn ở Kiểm máy > Đăng TikTok
    goc = CFG.get("tiktok_upload") or TIKTOK_LINK
    url = goc + ("&" if "?" in goc else "?") + "poly=" + jid
    if not tim_chrome():
        raise ValueError(MAC_KHONG_CHROME if IS_MAC else "Không thấy Chrome trên máy. Mở Kiểm máy > Đăng TikTok, dán đường dẫn chrome.exe.")
    with LOCK:
        # bấm đúp trong 5 giây chỉ mở 1 tab
        cu = [x for x in ((load_job(jid) or job).get("da_gui") or []) if x.get("kieu") == "tiktok"]
        if cu and now() - cu[-1].get("t", 0) < 5:
            return {"ok": True, "trung": True}
        mo_chrome(url, job.get("kenh"))
        _ghi_da_gui(jid, {"t": now(), "kieu": "tiktok"})
    return {"ok": True}


# gu fen chốt 29/10: hip hop. Kênh shop (tài khoản doanh nghiệp) chỉ có nhạc thương mại của TikTok, tên bài tiếng Anh,
# nên từ khoá tiếng Anh; "rap việt" gần như không có bài. Tiện ích lấy Favorites (fen thả tim) trước, rồi mới tìm.
NHAC_TU_KHOA = ["hip hop", "hip hop beat", "boom bap", "lofi hip hop", "trap beat"]
NHAC_RONG = ["chill", "pop", "happy", "lofi", "upbeat", "acoustic", "edm", "vlog", "piano", "funk", "hip hop", "r&b"]   # nhạc ngẫu nhiên (30/10 18h20)


def nhac_so():
    return read_json(os.path.join(APP, "nhac-da-dung.json"), []) or []


def tiktok_nhac(data):
    """Tiện ích báo bài nhạc vừa chọn -> sổ nhac-da-dung.json (lần sau không chọn lại)."""
    ten = short(str(data.get("ten") or "").strip(), 120)
    if not ten:
        raise ValueError("thiếu tên nhạc")
    with LOCK:
        jid0 = str(data.get("id") or "")
        # mỗi bài chỉ giữ 1 bài nhạc: bấm Điền lại chọn bài khác thì bỏ bài cũ (chưa đăng) khỏi sổ, không "chiếm" bài đó
        so = [x for x in nhac_so() if not (jid0 and x.get("bai") == jid0 and not x.get("dang"))]
        so.append({"t": now(), "ten": ten, "tacgia": short(str(data.get("tacgia") or "").strip(), 80),
                   "tu_khoa": short(str(data.get("tu_khoa") or ""), 40), "bai": str(data.get("id") or "")[:64]})
        write_json(os.path.join(APP, "nhac-da-dung.json"), so[-1000:])
        jid = str(data.get("id") or "")
        if re.fullmatch(r"[0-9a-zA-Z_-]{6,64}", jid):
            j = load_job(jid)
            if j:
                j["nhac"] = {"ten": ten, "tacgia": data.get("tacgia") or "", "t": now()}
                save_job(j)
    return {"ok": True}


def hen_dang_job(jid, data):
    """Hẹn giờ đăng TikTok: giờ này hiện sẵn trên nút ⏰ Hẹn giờ của tiện ích; fen bấm nút -> tiện ích chọn Schedule + ngày giờ,
    fen tự bấm Schedule (fen chốt 29/10 17h50). Trùng ngày với bài khác thì trả "trung" để app báo (luật 1 bài/ngày)."""
    with LOCK:
        j = load_job(jid)
        if not j:
            raise ValueError("Không thấy bài")
        if data.get("huy"):
            j.pop("hen_dang", None); j.pop("hen_dang_mo", None)
        else:
            try:
                luc = float(data.get("luc"))
            except Exception:
                raise ValueError("Giờ hẹn không đúng")
            if luc < now() + 20 * 60:
                raise ValueError("Hẹn đăng phải sau ít nhất 20 phút (TikTok cần tối thiểu 15 phút)")
            if luc > now() + 10 * 86400:
                raise ValueError("TikTok chỉ cho hẹn trong vòng 10 ngày")
            j["hen_dang"] = luc
            j.pop("hen_dang_mo", None)
        save_job(j)
    log("hen dang %s: %s" % (jid, "huy" if data.get("huy") else time.strftime("%H:%M %d/%m", time.localtime(j["hen_dang"]))))
    trung = _bai_theo_ngay(j.get("kenh"), jid, (j.get("khach") or {}).get("id")).get(time.strftime("%Y-%m-%d", time.localtime(j["hen_dang"])), []) if j.get("hen_dang") else []
    return {"ok": True, "hen_dang": j.get("hen_dang"), "trung": trung}


def danh_dau_dang(jid, data):
    """Fen đánh dấu đã đăng tay (bài Laptop đăng bằng điện thoại, hoặc bài fen tự đăng)."""
    with LOCK:
        j = load_job(jid)
        if not j:
            raise ValueError("Không thấy bài")
        if data.get("bo"):
            j.pop("da_dang", None)
        else:
            j["da_dang"] = {"t": now(), "kenh": j.get("kenh"), "tay": True}
        save_job(j)
    return {"ok": True}


def _cung_may(j, may):
    """fen 13/11 15h36 "bài máy nào tính trùng trên máy đó thôi, không tính tổng hết bài các máy": may = mã máy dùng chung, None = máy shop."""
    return ((j.get("khach") or {}).get("id") or None) == (may or None)


def _bai_theo_ngay(kenh, tru="", may=None):
    """Ngày "YYYY-MM-DD" -> ["20:00 Tên bài", ...] các bài của kênh đã hẹn / đã đăng (luật kênh 1 bài/ngày, fen chốt 29/10),
    chỉ bài của cùng máy (máy shop / từng máy dùng chung)."""
    out = {}
    for jid in (sorted(os.listdir(JOBS), reverse=True)[:300] if os.path.isdir(JOBS) else []):
        if jid == tru:
            continue
        j = read_json(os.path.join(JOBS, jid, "job.json"))
        if not j or j.get("kenh") != kenh or j.get("loai") in VIEC_AN or j.get("an") or not _cung_may(j, may):
            continue
        dd = j.get("da_dang") or {}
        t = dd.get("lich") or dd.get("t") or j.get("hen_dang")
        if not t or t < now() - 2 * 86400:
            continue
        out.setdefault(time.strftime("%Y-%m-%d", time.localtime(t)), []).append(
            "%s %s" % (time.strftime("%H:%M", time.localtime(t)), ten_hien(j)[0]))
    return out


def _bai_may(kenh, may):
    """[(tên bài, tên thư mục bài)] bài đã làm của kênh theo máy: may = mã máy dùng chung, None = máy shop; "*" = mọi máy dùng chung."""
    out = []
    for jid in (sorted(os.listdir(JOBS), reverse=True)[:400] if os.path.isdir(JOBS) else []):
        j = read_json(os.path.join(JOBS, jid, "job.json"))
        if not j or j.get("kenh") != kenh or j.get("loai") in VIEC_AN or j.get("an") or j.get("status") not in ("xong", "dang-chay", "hen", "dung", "loi"):
            continue
        if (may == "*" and not (j.get("khach") or {}).get("id")) or (may != "*" and not _cung_may(j, may)):
            continue
        out.append((ten_hien(j)[0], os.path.basename((j.get("thu_muc_bai") or "").replace("\\", "/").rstrip("/"))))
    return out


# ---------------------------------------------------------------- sổ bài chung (fen 4/12 14h24 "cần 1 agent tổng để quản lý tất cả bài viết
# để không trùng bài và trùng slide", chọn "Mọi máy, cùng kênh"): app tự ghi noi-dung/so-bai-<kênh>.md = mọi bài mọi máy (máy shop + máy
# dùng chung), mỗi bài: ngày, máy, trạng thái, tên, thư mục, bìa + tiêu đề từng slide + dòng nội dung đầu. Agent tổng quan-ly-bai,
# Viết brief, Chat brief, bước biên tập đọc file này để soát trùng bài + trùng slide (trước đây chỉ có tên thư mục, không thấy slide).
_SO_BAI = {"t": 0}
_SLIDE_RE = re.compile(r"^\s*slide\s*(\d+)\s*[–—\-:.]+\s*(.*)$", re.I)


def _tach_brief(b):
    """(bìa: [dòng], slide: [(số, tiêu đề, dòng nội dung đầu)]) từ brief kiểu "Slide N – TIÊU ĐỀ"; bỏ câu móc 👉, dòng Ảnh:, slide cuối Follow."""
    bia, sl, cur = [], [], None
    for l in (b or "").splitlines():
        l = l.strip().strip("*").strip()
        if not l:
            continue
        m = _SLIDE_RE.match(l)
        if m:
            cur = [int(m.group(1)), m.group(2).strip(), ""]
            sl.append(cur)
            continue
        if cur is None:
            if len(bia) < 3 and not l.startswith("👉"):
                bia.append(l)
        elif not cur[2] and not l.startswith("👉") and not re.match(r"(?i)ảnh\s*:", l):
            cur[2] = l
    return bia, [(n, t, y) for n, t, y in sl if not re.match(r"(?i)cuối\b", t)]


_SO_KHO = {}


def nhac_so_kho():
    """fen 11/12 14h07: lượt "kiểm tra bài viết" (chạy tiếp phiên cũ) vẫn trả "kho đang bị đăng xuất" dù đã có sổ kho + luật chung mới
    -> nhắc thẳng trong lệnh mỗi lượt (dựng, sửa, trả lời, Viết brief, chat brief): đường dẫn sổ, giờ cập nhật, số máy."""
    fp = so_kho_file()
    t = read_text(fp) if os.path.isfile(fp) else ""
    if not t:
        return ""
    luc = t.split("\n", 1)[0].split("cập nhật", 1)[-1].strip() or "?"
    dem = "; ".join(re.findall(r"^## (.+?),", t, re.M)) or "?"
    return ("\n\nSổ kho mới nhất (fen 11/12): \"%s\" (cập nhật %s; %s). Bài / brief có nêu máy cụ thể thì Read sổ này, đối chiếu tên, cấu hình, "
            "giá theo luật chung mục \"Sổ kho\": tên / cấu hình lệch sổ thì sửa theo sổ; giá hoặc chữ fen tự viết lệch sổ thì giữ, báo 1 dòng "
            "\"Kho: …\"; fen bảo kiểm / cập nhật theo kho thì sửa theo sổ cả giá. Không cần connector POLY, không nói kho bị đăng xuất, "
            "không dùng sổ / file kho cũ hay lời nhắn cũ trong phiên này về kho." % (fp.replace("\\", "/"), luc, dem))


def so_kho_file():
    return os.path.join(_so_bai_dir(), "kho-may.md")


def so_kho_ghi():
    """fen 11/12 12h25 "sao ô này không check dc kho để lấy thông tin đúng" (connector POLY bị đăng xuất, Claude không biết kho app vừa
    cập nhật nằm ở đâu), chọn "Đọc sổ kho app vừa cập nhật" + "Bài có máy / giá là tự đối chiếu": mỗi lần cập nhật kho (và lúc mở app)
    ghi sổ kho vào thư mục bài cho Claude đọc. Chỉ thông tin máy + giá bán (kho-web.json đã bỏ seri, HH, ghi chú, khách)."""
    d = read_json(KHO_WEB_F, {}) or {}
    may = [x for x in (d.get("may") or []) if isinstance(x, dict) and x.get("ten")]
    if not may:
        return
    luc = time.strftime("%H:%M %d/%m/%Y", time.localtime(float(d.get("luc") or now())))
    dong = ["# Kho máy Poly Store · cập nhật %s" % luc, "",
            "App đọc từ kho Polysto (máy đang tồn kho) mỗi lần bấm 🔄 Cập nhật kho / tự cập nhật buổi sáng. Mỗi dòng: tên + cấu hình · số máy · "
            "giá bán · tình trạng · pin. Chỉ thông tin máy + giá bán: không có seri, giá vốn, HH, ghi chú, khách.",
            "Sổ cũ hơn 1 ngày thì nhắc fen bấm 🔄 Cập nhật kho (💡 Gợi ý từ kho) rồi đối chiếu lại.", ""]
    kenh = [k for k in CFG["kenh"]] + sorted({x.get("kenh") for x in may} - set(CFG["kenh"]))
    for k in kenh:
        ds = [x for x in may if x.get("kenh") == k]
        if not ds:
            continue
        dong.append("## %s · %d máy, %d dòng" % (CFG["kenh"].get(k, {}).get("ten", k), sum(int(x.get("so") or 1) for x in ds), len(ds)))
        for x in ds:
            tinh, pin = str(x.get("tinh") or "").strip(), str(x.get("pin") or "").strip()
            phan = [str(x["ten"]).strip(), "%d máy" % int(x.get("so") or 1), str(x.get("gia") or "chưa có giá").strip()]
            if tinh:
                phan.append(tinh if re.search(r"[a-zà-ỹ]", tinh, re.I) else "ngoại hình " + tinh)
            if pin:
                phan.append(pin if pin.lower().startswith("pin") else "pin " + pin)
            dong.append("- " + " · ".join(phan))
        dong.append("")
    md, fp = "\n".join(dong), so_kho_file()
    try:
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        if read_text(fp) != md:
            with open(fp + ".tmp", "w", encoding="utf-8") as f:
                f.write(md)
            for i in range(6):
                try:
                    os.replace(fp + ".tmp", fp)
                    break
                except PermissionError:
                    if i == 5:
                        raise
                    time.sleep(0.5)
    except Exception as e:
        log("so kho: loi ghi %s" % e)


def _so_bai_dir():
    return os.path.join(CFG.get("thu_muc_lam_viec") or APP, "_bo-dung-design", "noi-dung")


def so_bai_file(kenh):
    return os.path.join(_so_bai_dir(), "so-bai-%s.md" % kenh)


def _so_bai_md(kenh):
    k = CFG["kenh"].get(kenh, {})
    ds, seen, tm_co = [], set(), set()
    for jid in (sorted(os.listdir(JOBS), reverse=True) if os.path.isdir(JOBS) else []):
        if jid.startswith("0"):
            continue
        j = read_json(os.path.join(JOBS, jid, "job.json"))
        if not j or j.get("kenh") != kenh or j.get("loai") in VIEC_AN:
            continue
        tm = (j.get("thu_muc_bai") or "").replace("\\", "/").rstrip("/")
        if j.get("status") in ("loi", "dung") and not list_slides(j.get("thu_muc_bai")):
            continue
        khoa = re.sub(r"\s+", " ", j.get("brief") or "").strip()[:160] or jid
        if khoa in seen:      # chạy lại / gửi trùng cùng brief: 1 bài
            continue
        seen.add(khoa)
        if tm:
            tm_co.add(os.path.basename(tm))
        ds.append(j)
    out = ["# Sổ bài kênh %s · mọi máy (app tự ghi lúc %s, đừng sửa tay)" % (k.get("ten") or kenh, time.strftime("%H:%M %d/%m/%Y")),
           "Fen 4/12: mọi máy cùng kênh tính trùng với nhau. Mới nhất ở trên. Dòng ## = 1 bài: ngày làm · máy · trạng thái · tên bài (thư mục).",
           "Dưới mỗi bài: bìa, rồi S<số>: tiêu đề slide · dòng nội dung đầu. Agent soát: plugin poly-carousel/agents/quan-ly-bai.md.", ""]
    for j in ds:
        dd = j.get("da_dang") or {}
        t = dd.get("lich") or dd.get("t")
        if t:
            tt = "đã đăng %s" % time.strftime("%d/%m", time.localtime(t))
        elif j.get("hen_dang"):
            tt = "hẹn đăng %s" % time.strftime("%d/%m", time.localtime(j["hen_dang"]))
        else:
            tt = {"xong": "xong, chưa đăng", "dang-chay": "đang dựng", "hen": "hẹn dựng"}.get(j.get("status"), j.get("status") or "")
        if j.get("cho_admin"):
            tt += ", đang giữ vì trùng"
        if j.get("an"):
            tt += ", đã dọn"
        tm = os.path.basename((j.get("thu_muc_bai") or "").replace("\\", "/").rstrip("/"))
        out.append("## %s · %s · %s · %s%s" % (time.strftime("%d/%m/%y", time.localtime(j.get("created") or 0)),
                                               (j.get("khach") or {}).get("ten") or "máy shop", tt, ten_hien(j)[0], " (%s)" % tm if tm else ""))
        bia, sl = _tach_brief(j.get("brief"))
        if bia:
            out.append("- Bìa: " + " / ".join(short(x, 70) for x in bia))
        for n, ti, y in sl[:12]:
            out.append("- S%d: %s%s" % (n, short(ti, 80), (" · " + short(y, 90)) if y else ""))
        out.append("")
    con = []
    goc = CFG["thu_muc_bai"].get(kenh) or ""
    try:
        con = sorted((f for f in os.listdir(goc) if not f.startswith(("_", ".")) and os.path.isdir(os.path.join(goc, f)) and f not in tm_co), reverse=True)
    except OSError:
        pass
    out.append("## Bài chỉ có tên (thư mục kênh làm ngoài app, chưa có trong app)")
    out.extend("- %s" % f for f in con[:200]) if con else out.append("- không có")
    out.append("")
    out.append("Bài cũ hơn chỉ có tên: noi-dung/danh-sach-content-22-10.md (bản chụp 22/10), noi-dung/danh-sach-content-da-don.md (bài tháng cũ đã dọn).")
    return "\n".join(out) + "\n"


_SO_BAI_KHOA = threading.Lock()


def so_bai_ghi(cho=10):
    """Ghi lại sổ bài 2 kênh (cách lần trước ít nhất `cho` giây; nội dung không đổi thì không ghi).
    9/12 14:23 2 brief bắt đầu cùng lúc -> 2 luồng cùng ghi 1 file .tmp, WinError 32: ghi lần lượt (khoá), file đang bị đọc thì thử lại."""
    with _SO_BAI_KHOA:
        if now() - _SO_BAI["t"] < cho:
            return
        _SO_BAI["t"] = now()
        try:
            os.makedirs(_so_bai_dir(), exist_ok=True)
            for kenh in CFG["kenh"]:
                md, fp = _so_bai_md(kenh), so_bai_file(kenh)
                cu = read_text(fp)
                if cu.split("\n", 1)[-1] != md.split("\n", 1)[-1]:
                    with open(fp + ".tmp", "w", encoding="utf-8") as f:
                        f.write(md)
                    for i in range(6):
                        try:
                            os.replace(fp + ".tmp", fp)
                            break
                        except PermissionError:      # Windows: sổ đang được Claude đọc đúng lúc đó
                            if i == 5:
                                raise
                            time.sleep(0.5)
        except Exception as e:
            log("so bai: loi ghi %s" % e)


def do_trung_cho(kenh, may):
    """Câu dặn dò trùng cho Viết brief / Chat brief. Fen 4/12 chọn "Mọi máy, cùng kênh" (bỏ luật 13/11 mỗi máy dò riêng):
    máy shop và máy dùng chung đều dò trên sổ bài chung của kênh (app tự ghi, có tiêu đề từng slide)."""
    so_bai_ghi(0)      # luôn ghi lại: bài vừa tạo cũng có trong sổ
    tm = (CFG["thu_muc_bai"].get(kenh, "") or "").replace("\\", "/")
    kb = (os.path.join(CFG.get("thu_muc_lam_viec") or APP, "_bo-dung-design", "plugin", "poly-carousel", "agents", "quan-ly-bai.md")).replace("\\", "/")
    return ("- Sổ bài chung MỌI MÁY của kênh (fen 4/12: bài máy shop và máy dùng chung cùng kênh đều tính trùng với nhau; app tự cập nhật, có bìa + tiêu đề "
            "từng slide): \"%s\". Đọc 1 lần, đủ để dò trùng bài và trùng slide.\n"
            "- Soát đúng các bước \"Cách soát\" của agent tổng quan-ly-bai: \"%s\" (đọc 1 lần, không gọi agent).\n"
            "- Bài cũ chỉ có tên: cuối sổ bài, \"E:/Social Claude/_bo-dung-design/noi-dung/danh-sach-content-22-10.md\", "
            "\"E:/Social Claude/_bo-dung-design/noi-dung/danh-sach-content-da-don.md\" nếu có. Sổ không đọc được thì dò bằng tên thư mục trong \"%s\" (1 lần Glob)."
            % (so_bai_file(kenh).replace("\\", "/"), kb, tm))


def goi_y_hen(job):
    """Giờ gợi ý cho nút Hẹn giờ của tiện ích: giờ hẹn trong app (còn ≥ 16 phút), không có thì 20:00 / 21:00 / 21:30 / 22:00
    của ngày đầu tiên chưa có bài (giờ đăng kênh 19–22h, 1 bài/ngày)."""
    h = job.get("hen_dang") or 0
    if h and h >= now() + 16 * 60:
        return h
    co = _bai_theo_ngay(job.get("kenh"), job.get("id"), (job.get("khach") or {}).get("id"))
    for d in range(0, 10):
        lt = time.localtime(now() + d * 86400)
        if time.strftime("%Y-%m-%d", lt) in co:
            continue
        for hh, mm in ((20, 0), (21, 0), (21, 30), (22, 0)):
            ts = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, hh, mm, 0, 0, 0, -1))
            if ts >= now() + 20 * 60:
                return ts
    return 0


def tiktok_dang(data):
    """Tiện ích báo đã bấm Đăng trên TikTok (hoặc đăng không được) -> ghi vào bài, báo Telegram nếu fen bật báo."""
    jid = str(data.get("id") or "")
    if not re.fullmatch(r"[0-9a-zA-Z_-]{6,64}", jid):
        raise ValueError("thiếu mã bài")
    ok, loi = bool(data.get("ok")), short(str(data.get("loi") or ""), 200)
    with LOCK:
        j = load_job(jid)
        if not j:
            raise ValueError("Không thấy bài")
        cu = j.get("da_dang") or {}
        bao = ok and now() - (cu.get("t") or 0) > 600      # tiện ích và lúc TikTok chuyển trang cùng báo: chỉ nhắn 1 lần
        if ok:
            gan = cu if now() - (cu.get("t") or 0) <= 600 else {}   # báo lần 2 (chuyển trang) thiếu lịch / brand thì giữ của lần 1
            j["da_dang"] = {"t": gan.get("t") or now(), "kenh": j.get("kenh"), "nhac": (j.get("nhac") or {}).get("ten", "")}
            try:
                if float(data.get("lich") or 0) > now():
                    j["da_dang"]["lich"] = float(data.get("lich"))     # TikTok giữ bài, tự đăng lúc này
                elif gan.get("lich"):
                    j["da_dang"]["lich"] = gan["lich"]
            except Exception:
                pass
            if "brand" in data or "brand" in gan:
                j["da_dang"]["brand"] = bool(data.get("brand")) if "brand" in data else gan.get("brand")   # đã bật Thương hiệu của bạn chưa
            so = nhac_so()
            for x in so:
                if x.get("bai") == jid:
                    x["dang"] = True          # bài nhạc này đã lên TikTok: Điền lại bài khác cũng không bỏ khỏi sổ
            write_json(os.path.join(APP, "nhac-da-dung.json"), so)
            if bao:
                lg = [t for t in (read_json(os.path.join(APP, "tiktok-da-dang.json"), []) or []) if now() - t < 86400]
                write_json(os.path.join(APP, "tiktok-da-dang.json"), lg + [now()])
        else:
            j["dang_loi"] = {"t": now(), "loi": loi}
        save_job(j)
    log("tiktok dang %s: %s" % (jid, "ok" if ok else "loi " + loi))
    if bao and CFG.get("telegram_token") and CFG.get("telegram_chat") and CFG.get("telegram_bao", True) is not False:
        lich = (j.get("da_dang") or {}).get("lich")
        threading.Thread(target=_bao_tg, args=(("🗓 Đã hẹn đăng TikTok %s: %s" % (time.strftime("%H:%M %d/%m", time.localtime(lich)), ten_hien(j)[0])) if lich else ("✅ Đã đăng TikTok: %s" % ten_hien(j)[0]),), daemon=True).start()
    return {"ok": True}


def tiktok_data(jid, base=None):
    """Extension Poly TikTok lấy slide + caption của bài để điền vào TikTok Studio. base: máy khác lấy ảnh qua đường nối."""
    job = load_job(jid)
    if not job:
        raise ValueError("Không thấy bài")
    k = CFG["kenh"].get(job["kenh"], {})
    base = base or "http://127.0.0.1:%d" % CFG["port"]
    return {
        "id": jid, "kenh": job["kenh"], "handle": k.get("handle", ""), "ten": ten_hien(job)[0],
        "caption": tach_caption(read_caption(job))[0],
        "brand": brand_bai(job)["bat"],   # Tiết lộ nội dung → Your brand: mặc định tắt, chỉ bật khi fen bấm Bật ở ô Đăng bài (30/10 12h54)
        # chọn nhạc (fen 30/10 18h20, cả 2 kênh): ngẫu nhiên, miễn không trùng bài đã đăng; từ khoá rộng xáo ngẫu nhiên khi For You /
        # Favorites hết bài mới. Kênh nào ghi trong config "nhac_theo_gu" (vd ["laptop"]) thì quay lại kiểu cũ: hip hop, xoay vòng từ khoá.
        "nhac_kieu": "theo-gu" if job["kenh"] in (CFG.get("nhac_theo_gu") or []) else "ngau-nhien",
        "nhac_tim": (lambda ds, k: ds[k:] + ds[:k])(list(CFG.get("nhac_tu_khoa") or NHAC_TU_KHOA), len(nhac_so()) % max(1, len(CFG.get("nhac_tu_khoa") or NHAC_TU_KHOA)))
        if job["kenh"] in (CFG.get("nhac_theo_gu") or []) else __import__("random").sample(NHAC_RONG, len(NHAC_RONG)),
        # fen chốt 29/10 17h50: tiện ích KHÔNG tự bấm Post/Schedule (điều khoản TikTok cấm script tự động); nút Hẹn giờ trong khung Poly
        # chỉ chọn Schedule + ngày giờ, fen tự bấm Schedule. Giờ gợi ý: giờ hẹn trong app, không có thì 19–22h ngày còn trống (1 bài/ngày).
        "hen_dang": job.get("hen_dang") or 0, "goi_y_hen": goi_y_hen(job),
        "ngay_co_bai": _bai_theo_ngay(job.get("kenh"), jid, (job.get("khach") or {}).get("id")),
        "nhac_da_dung": [re.sub(r"\s+", " ", "%s · %s" % (x.get("ten", ""), x.get("tacgia", ""))).strip().lower() for x in nhac_so()[-300:] if x.get("dang")],   # fen chốt 29/10 17h02: chỉ bài nhạc đã ĐĂNG mới tính là trùng
        "files": [{"name": x["name"], "url": base + "/file?p=" + quote(x["path"]) + "&t=%d" % x["mt"]} for x in list_slides(job.get("thu_muc_bai"))],
    }


def tiktok_soi(data):
    """Tiện ích Poly TikTok gửi cấu trúc trang Tải lên (chỉ tên nút / tab / ô nhập, chữ ngắn) -> _soi/*.json."""
    d = os.path.join(APP, "_soi")
    os.makedirs(d, exist_ok=True)
    nhan = re.sub(r"[^\w-]", "", str(data.get("nhan") or "trang"))[:20] or "trang"
    fn = os.path.join(d, "tiktok-%s-%s.json" % (time.strftime("%m%d-%H%M%S"), nhan))
    items = data.get("items") or []
    if not isinstance(items, list):
        raise ValueError("sai dạng")
    write_json(fn, {"t": now(), "nhan": nhan, "url": str(data.get("url") or "")[:200], "ban": str(data.get("ban") or ""), "items": items[:3000]})
    cu = sorted(f for f in os.listdir(d) if f.startswith("tiktok-"))
    for f in cu[:-30]:          # giữ 30 bản mới nhất (chuyển bản cũ vào _to_delete, không xoá hẳn)
        try:
            os.makedirs(os.path.join(APP, "_to_delete", "_soi"), exist_ok=True)
            os.replace(os.path.join(d, f), os.path.join(APP, "_to_delete", "_soi", f))
        except Exception:
            pass
    return {"ok": True}


def job_view(jid, since=0):
    job, st = parse_job(jid)
    if not job:
        return None
    with LOCK:
        ev = st["events"][since:]
        tasks = [dict(id=k, **st["tasks"][k]) for k in st["task_order"] if k in st["tasks"]]
        last_n = (job.get("runs") or [{}])[-1].get("n")
        if st.get("task_run") is not None and st.get("task_run") != last_n:
            tasks = []
        results = list(st["results"])
    final = ""
    for r in reversed(results):
        if r["ok"] and r["text"].strip():
            final = r["text"]
            break
    hoi = []
    if final:
        final = re.sub(r"^\s*THU_MUC_BAI\s*=.*$", "", final, flags=re.M).strip()
        hoi, final = tach_hoi(final)
    # câu hỏi chỉ hiện khi lượt cuối là lượt có câu hỏi và fen chưa trả lời lượt đó
    run_hoi = next((r["run"] for r in reversed(results) if r["ok"] and r["text"].strip()), None)
    if hoi and (job.get("da_tra_loi") or {}).get(str(run_hoi)):
        hoi = []
    run = job["runs"][-1] if job.get("runs") else None
    ly_do = ""
    if job.get("status") in ("loi", "dung"):
        with LOCK:
            for e in reversed(st["events"]):
                if e["k"] == "error":
                    ly_do = re.sub(r"^Claude dừng giữa chừng\.\s*", "", e["x"]) or e["x"]
                    break
        if not ly_do and job.get("status") == "loi" and run:
            err = read_text(os.path.join(job_dir(jid), "stderr-%d.txt" % run["n"]))[-800:]
            if err.strip():
                ly_do = short(explain_err(err), 300)
        if not ly_do and job.get("loi_chay"):
            ly_do = job["loi_chay"]
    return {
        "ly_do": ly_do,
        "job": dict({k: job.get(k) for k in ("id", "kenh", "tieu_de", "ten_bai", "ngay_dang", "brief", "ghi_chu", "status", "created", "thu_muc_bai", "session_id", "khach", "anh", "sua", "model", "model_sua", "hen_luc", "sau_caption", "hen_bao", "nhac", "da_dang", "dang_loi", "hen_dang", "xep_hang", "dung_bang", "canva_loi", "theme_canva", "theme_ps", "cho_admin", "trung_bao")},
                    **dict(zip(("tieu_de", "ngay_dang"), ten_hien(job)))),
        "run": run and {"n": run["n"], "kind": run["kind"], "started": run["started"], "ended": run.get("ended")},
        "runs": len(job.get("runs", [])),
        "run_list": [{"n": r["n"], "kind": r["kind"], "label": r.get("label") or r["kind"], "started": r["started"], "ended": r.get("ended"), "model": r.get("model") or "",
                      "cost": r.get("cost")} for r in job.get("runs", [])],
        "cost": round(sum(r.get("cost") or 0 for r in job.get("runs", [])), 2) if any(r.get("cost") is not None for r in job.get("runs", [])) else None,
        "dung_tuan": _dung_tuan_gon(),
        "idle": round(now() - st.get("last_new", now())),
        "events": ev, "next": since + len(ev), "tasks": tasks, "gen": st.get("gen"),
        "final": final, "hoi": hoi, "hoi_luot": run_hoi, "slides": list_slides(job.get("thu_muc_bai")), "chat": chat_bai(job, results),
        "caption": read_caption(job), "da_gui": job.get("da_gui") or [], "brand": brand_bai(job), "canva": canva_doc(jid),
        "telegram": bool(CFG.get("telegram_token") and CFG.get("telegram_chat")), "telegram_ten": CFG.get("telegram_ten") or "",
        "loai": job.get("loai") or "", "brief_viet": read_text(os.path.join(job_dir(jid), "brief-viet.txt")).replace("\ufeff", "").strip() if job.get("loai") == "brief" else "",
        "now": now(),
    }


# ---------- tên bài hiện ở danh sách: tiêu đề bìa, không phải ngày ----------
_LA_NGAY = re.compile(r"^\s*(t\d{1,2}\s*)?\d{1,2}\s*[/.\-]\s*\d{1,2}(\s*[/.\-]\s*\d{2,4})?\s*$", re.I)
_NHAN_SLIDE = re.compile(r"^(slide\s*0?\d+|s\d+|bìa|bia|thumbnail|thumb|cover|tiêu đề(\s*bìa)?|tieu de(\s*bia)?|title|slide cuối|phụ đề|phu de)"
                         r"(\s*[\(\[–-]?\s*(bìa|bia|thumbnail|cover)\s*[\)\]]?)?\s*([:.\-–]\s*|$)", re.I)
_TEN_RIENG = {"ipad": "iPad", "iphone": "iPhone", "macbook": "MacBook", "imac": "iMac", "thinkpad": "ThinkPad",
              "zbook": "ZBook", "elitebook": "EliteBook", "probook": "ProBook", "tiktok": "TikTok", "poly": "Poly",
              "apple": "Apple", "windows": "Windows", "dell": "Dell", "hp": "HP", "asus": "Asus", "acer": "Acer",
              "lenovo": "Lenovo", "rtx": "RTX", "ssd": "SSD", "ram": "RAM", "oled": "OLED", "wifi": "Wifi", "gb": "GB",
              "air": "Air", "pro": "Pro", "max": "Max", "gen": "Gen", "pencil": "Pencil", "surface": "Surface"}


def _bot_hoa(s, dau=True):
    """Câu VIẾT HOA (tiêu đề bìa) -> chữ thường dễ đọc, giữ tên riêng (iPad, MacBook...)."""
    chu = [c for c in s if c.isalpha()]
    if not chu or sum(c.isupper() for c in chu) < 0.6 * len(chu):
        return s
    t = s.lower()
    t = re.sub(r"[a-z]+", lambda m: _TEN_RIENG.get(m.group(0), m.group(0)), t)
    t = re.sub(r"\b(m\d|a\d{2}|\d+g)\b", lambda m: m.group(0).upper(), t)  # M4, A16, 5G
    if dau and not re.match(r"i[A-Z]", t):
        t = t[:1].upper() + t[1:]
    return t


def ten_tu_brief(brief):
    """Tiêu đề bìa = dòng đầu brief (bỏ nhãn "Slide 1:", "Bìa:"); dòng 2 ngắn, không phải nhãn slide thì ghép."""
    ls = [l.strip(" #*-•\t") for l in (brief or "").splitlines()]
    ls = [l for l in ls if l]
    while ls and not _NHAN_SLIDE.sub("", ls[0]).strip():  # dòng chỉ có nhãn "SLIDE 1" / "Bìa:"
        ls = ls[1:]
    if not ls:
        return ""
    a = _bot_hoa(_NHAN_SLIDE.sub("", ls[0]))
    if (len(ls) > 1 and len(a) <= 30 and a.rstrip()[-1:] not in "?!" and not _NHAN_SLIDE.match(ls[1])
            and len(ls[1]) <= 40 and not _LA_NGAY.match(ls[1])):
        a = a.rstrip() + ("" if a.rstrip()[-1:] in ",.:;" else ",") + " " + _bot_hoa(ls[1], dau=False)
    return short(a, 70)


def ten_hien(job):
    """(tên hiện, ngày đăng). Fen hay gõ ngày vào ô Tên bài: khi đó lấy tiêu đề bìa làm tên, ngày làm ngày đăng."""
    ten, ngay = (job.get("ten_bai") or "").strip(), (job.get("ngay_dang") or "").strip()
    if ten and _LA_NGAY.match(ten):
        ngay = ngay or ten
        ten = ""
    m = re.search(r"(\d{1,2})\s*[/.\-]\s*(\d{1,2})", ngay)
    if m:
        ngay = "%d/%02d" % (int(m.group(1)), int(m.group(2)))   # "29.10", "t10 29/10" -> "29/10"
    return (ten or ten_tu_brief(job.get("brief")) or job.get("tieu_de") or "Bài mới"), ngay


# ---------------------------------------------------------------- dọn bài tháng cũ (fen 10/11 "các bài post của tháng 10 xoá đi")
# Không xoá hẳn: thư mục bài T<tháng>_* chuyển vào <thư mục làm việc>/_to_delete/don-T<tháng>-<lúc>/<Kênh>/; bài trong app đánh dấu
# "an" (ẩn khỏi danh sách, Quản lý, Telegram, bài có sẵn), muốn xem lại thì bỏ cờ "an" trong jobs/<id>/job.json.
def don_thang(data):
    thang = int(data.get("thang") or 0)
    if not 1 <= thang <= 12:
        raise ValueError("Chọn tháng 1–12")
    nam = int(data.get("nam") or time.localtime().tm_year)
    lt = time.localtime()
    if (nam, thang) >= (lt.tm_year, lt.tm_mon):
        raise ValueError("Chỉ dọn tháng đã qua")
    tien = "T%d_" % thang
    luc = time.strftime("%d%m-%H%M%S")
    goc = os.path.join(CFG.get("thu_muc_lam_viec") or APP, "_to_delete", "don-T%d-%s" % (thang, luc))
    da_chuyen, loi, ghi_da_don = [], [], []
    for kenh, root in (CFG.get("thu_muc_bai") or {}).items():
        if not root or not os.path.isdir(root):
            continue
        for fn in sorted(os.listdir(root)):
            f = os.path.join(root, fn)
            if not fn.startswith(tien) or not os.path.isdir(f):
                continue
            dst = os.path.join(goc, os.path.basename(root.rstrip("\\/")), fn)
            try:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.move(f, dst)
                da_chuyen.append(f)
                ten, ngay = ten_thu_muc(fn)
                ghi_da_don.append("- %s · %s (%s)" % (ngay or "T%d" % thang, ten, CFG["kenh"].get(kenh, {}).get("ten", kenh)))
            except OSError as e:
                loi.append("%s: %s" % (fn, e))
    # bài trong app: thư mục bài bắt đầu T<tháng>_ (kể cả đã chuyển) hoặc tạo trong tháng đó cùng năm
    n_an = 0
    with LOCK:
        for jid in (os.listdir(JOBS) if os.path.isdir(JOBS) else []):
            j = load_job(jid)
            if not j or j.get("an") or j.get("status") == "dang-chay":
                continue
            tm = os.path.basename((j.get("thu_muc_bai") or "").rstrip("\\/"))
            c = time.localtime(j.get("created") or 0)
            if tm.startswith(tien) or (c.tm_year, c.tm_mon) == (nam, thang):
                j["an"] = {"luc": now(), "ly_do": "dọn tháng %d" % thang}
                save_job(j)
                n_an += 1
    # tên bài đã dọn vẫn phải có trong danh sách content (Claude dò trùng bằng tên thư mục): ghi thêm vào noi-dung/danh-sach-content-da-don.md
    if ghi_da_don:
        try:
            nd = os.path.join(CFG.get("thu_muc_lam_viec") or APP, "_bo-dung-design", "noi-dung")
            os.makedirs(nd, exist_ok=True)
            fp = os.path.join(nd, "danh-sach-content-da-don.md")
            moi = not os.path.exists(fp)
            with open(fp, "a", encoding="utf-8") as fh:
                if moi:
                    fh.write("# Bài đã dọn khỏi thư mục kênh (vẫn là bài ĐÃ LÀM, dò trùng như danh sách content)\n\n")
                fh.write("\n## Dọn tháng %d/%d (lúc %s)\n%s\n" % (thang, nam, time.strftime("%H:%M %d/%m/%Y"), "\n".join(ghi_da_don)))
        except OSError as e:
            loi.append("ghi danh sách đã dọn: %s" % e)
    log("don thang %d: chuyen %d thu muc -> %s, an %d bai%s" % (thang, len(da_chuyen), goc, n_an, (" | loi: " + "; ".join(loi)) if loi else ""))
    return {"ok": True, "thu_muc": len(da_chuyen), "bai": n_an, "den": goc if da_chuyen else "", "loi": loi}


# ---------------------------------------------------------------- nút 🗑 xoá bài (fen 21/11 14h03 "bấm vô ô xóa thì file trên window xóa luôn")
# Bài trong app: dời jobs/<id> vào _to_delete của app (như cũ). Thư mục slide của bài (thu_muc_bai): đưa vào Thùng rác
# (Windows Recycle Bin / Mac Trash, lấy lại được bằng Restore), chạy nền. Chỉ đưa thư mục bài nằm ngay trong thư mục kênh
# (E:\Social Claude\iPad\T11_…), không đụng thư mục kênh / thư mục "_…"; bài khác còn dùng chung thư mục thì giữ.
# Bài đã đăng: ghi tên vào noi-dung/danh-sach-content-da-don.md (dò trùng vẫn biết là bài đã làm, như các lần dọn trước).
# ---------------------------------------------------------------- mở thư mục, cửa sổ lên trước
# fen 27/11 14h50 "bấm nút này folder hiện lên trước luôn": app chạy ngầm nên Windows không cho cửa sổ File Explorer
# vừa mở lên trước (nằm sau trình duyệt, chỉ nháy ở thanh tác vụ). Mở xong thì tìm đúng cửa sổ (mới mở / tab mới đổi tên)
# rồi đưa lên trước: gắn vào luồng cửa sổ đang đứng trước -> mẹo phím Alt -> ít nhất đặt nằm trên cùng.
def _chon_cua_so(truoc, sau, ten):
    """truoc / sau: [(hwnd, tiêu đề)] cửa sổ File Explorer trước / sau khi mở. Chọn cửa sổ của thư mục `ten`:
    ưu tiên cửa sổ mới có tiêu đề chứa tên thư mục, rồi cửa sổ có tiêu đề chứa tên (Windows 11 mở tab mới trong cửa sổ cũ)."""
    ten = (ten or "").strip().lower()
    cu = {h for h, _ in truoc}
    khop = [h for h, t in sau if ten and ten in (t or "").lower()]
    moi = [h for h in khop if h not in cu]
    return (moi or khop or [None])[0]


def _win_explorer_ds():
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32
    ds = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def cb(h, _l):
        lop = ctypes.create_unicode_buffer(64)
        u.GetClassNameW(h, lop, 64)
        if lop.value == "CabinetWClass" and u.IsWindowVisible(h):
            t = ctypes.create_unicode_buffer(512)
            u.GetWindowTextW(h, t, 512)
            ds.append((h, t.value))
        return True
    u.EnumWindows(cb, 0)
    return ds


def _win_len_truoc(hwnd):
    import ctypes
    from ctypes import wintypes
    u, k = ctypes.windll.user32, ctypes.windll.kernel32
    u.GetForegroundWindow.restype = wintypes.HWND
    u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.c_void_p]
    for f in ("IsIconic", "ShowWindow", "BringWindowToTop", "SetForegroundWindow", "SetWindowPos"):
        getattr(u, f).argtypes = [wintypes.HWND] + {"ShowWindow": [ctypes.c_int],
                                                    "SetWindowPos": [wintypes.HWND] + [ctypes.c_int] * 4 + [wintypes.UINT]}.get(f, [])
    if u.IsIconic(hwnd):
        u.ShowWindow(hwnd, 9)                               # SW_RESTORE: đang thu nhỏ thì mở ra
    if u.GetForegroundWindow() == hwnd:
        return "san"
    fg = u.GetForegroundWindow()
    t_fg, t_me = u.GetWindowThreadProcessId(fg, None) if fg else 0, k.GetCurrentThreadId()
    gan = bool(t_fg and t_fg != t_me and u.AttachThreadInput(t_me, t_fg, True))
    try:
        u.BringWindowToTop(hwnd)
        u.SetForegroundWindow(hwnd)
    finally:
        if gan:
            u.AttachThreadInput(t_me, t_fg, False)
    if u.GetForegroundWindow() == hwnd:
        return "gan"
    u.keybd_event(0x12, 0, 0, 0)                            # mẹo phím Alt: Windows cho đổi cửa sổ trước
    u.SetForegroundWindow(hwnd)
    u.keybd_event(0x12, 0, 2, 0)
    if u.GetForegroundWindow() == hwnd:
        return "alt"
    nut = 0x0001 | 0x0002 | 0x0040                          # SWP_NOSIZE | SWP_NOMOVE | SWP_SHOWWINDOW
    u.SetWindowPos(hwnd, -1, 0, 0, 0, 0, nut)              # nằm trên cùng rồi thả ra: ít nhất hiện trên các cửa sổ khác
    u.SetWindowPos(hwnd, -2, 0, 0, 0, 0, nut)
    return "tren"


def _win_dua_len(p, truoc):
    ten = os.path.basename(os.path.normpath(p))
    try:
        for _ in range(40):                                 # chờ cửa sổ hiện (tối đa ~4 giây)
            time.sleep(0.1)
            h = _chon_cua_so(truoc, _win_explorer_ds(), ten)
            if h:
                time.sleep(0.15)                            # cửa sổ vừa vẽ xong
                log("mo thu muc %s: len truoc (%s)" % (ten, _win_len_truoc(h)))
                return
        log("mo thu muc %s: khong thay cua so File Explorer de dua len truoc" % ten)
    except Exception as e:
        log("mo thu muc %s: loi dua len truoc: %s" % (ten, e))


def mo_thu_muc(p):
    """Mở thư mục bằng File Explorer (Windows) / Finder (Mac), cửa sổ hiện lên trước."""
    if IS_WIN:
        try:
            truoc = _win_explorer_ds()
        except Exception:
            truoc = []
        os.startfile(p)  # noqa
        threading.Thread(target=_win_dua_len, args=(p, truoc), daemon=True).start()
    elif IS_MAC:
        subprocess.Popen(["open", p], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)    # Finder tự lên trước


def vao_thung_rac(p):
    """Đưa thư mục / file vào Thùng rác. Lỗi (Windows không đưa được, máy không có Thùng rác) thì raise OSError."""
    if IS_WIN:
        import ctypes
        from ctypes import wintypes

        class SHFILEOPSTRUCTW(ctypes.Structure):
            _fields_ = [("hwnd", wintypes.HWND), ("wFunc", wintypes.UINT), ("pFrom", wintypes.LPCWSTR), ("pTo", wintypes.LPCWSTR),
                        ("fFlags", ctypes.c_uint16), ("fAnyOperationsAborted", wintypes.BOOL), ("hNameMappings", ctypes.c_void_p),
                        ("lpszProgressTitle", wintypes.LPCWSTR)]
        # FO_DELETE + FOF_ALLOWUNDO (vào Thùng rác) + không hỏi / không hiện tiến trình; FOF_WANTNUKEWARNING: quá to không vào được
        # Thùng rác thì Windows hỏi trên máy shop chứ không tự xoá hẳn
        op = SHFILEOPSTRUCTW(None, 3, os.path.abspath(p) + "\0", None, 0x40 | 0x10 | 0x4 | 0x400 | 0x4000, False, None, None)
        r = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
        if r or op.fAnyOperationsAborted or os.path.exists(p):
            raise OSError("Windows chưa đưa vào Thùng rác được (mã %s)" % r)
    elif IS_MAC:
        r = subprocess.run(["osascript", "-e", 'tell application "Finder" to delete (POSIX file "%s" as alias)' % p.replace("\\", "\\\\").replace('"', '\\"')],
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=120)
        if r.returncode or os.path.exists(p):
            raise OSError("Finder chưa đưa vào Thùng rác được: %s" % (r.stderr or b"").decode("utf-8", "replace")[:200])
    elif os.environ.get("POLY_THUNG_RAC"):      # máy thử Linux: "Thùng rác" giả là 1 thư mục
        os.makedirs(os.environ["POLY_THUNG_RAC"], exist_ok=True)
        shutil.move(p, os.path.join(os.environ["POLY_THUNG_RAC"], os.path.basename(p.rstrip("\\/")) + "-" + uuid.uuid4().hex[:4]))
    else:
        raise OSError("Máy này không có Thùng rác")


def _thu_muc_bai_xoa_duoc(p):
    """Thư mục bài nằm ngay trong 1 thư mục kênh (không phải chính thư mục kênh, không phải thư mục "_…")."""
    if not p or not os.path.isdir(p) or os.path.basename(p.rstrip("\\/")).startswith(("_", ".")):
        return False
    rp = os.path.normcase(os.path.realpath(p))
    for root in (CFG.get("thu_muc_bai") or {}).values():
        if root and os.path.isdir(root) and os.path.normcase(os.path.dirname(rp)) == os.path.normcase(os.path.realpath(root)):
            return True
    return False


def _ghi_da_don(dong, tieu_de):
    nd = os.path.join(CFG.get("thu_muc_lam_viec") or APP, "_bo-dung-design", "noi-dung")
    os.makedirs(nd, exist_ok=True)
    fp = os.path.join(nd, "danh-sach-content-da-don.md")
    cu = read_text(fp) if os.path.exists(fp) else ""
    with open(fp, "a", encoding="utf-8") as fh:
        if not cu:
            fh.write("# Bài đã dọn khỏi thư mục kênh (vẫn là bài ĐÃ LÀM, dò trùng như danh sách content)\n")
        if tieu_de not in cu:
            fh.write("\n" + tieu_de + "\n")
        fh.write(dong + "\n")


def xoa_bai(jid):
    job = load_job(jid)
    if job and job.get("status") == "dang-chay":
        raise ValueError("Bài đang chạy, bấm Dừng trước rồi mới xoá")
    if not os.path.isdir(job_dir(jid)):
        raise ValueError("Không thấy bài (đã xoá rồi?)")
    tm = (job or {}).get("thu_muc_bai") or ""
    dst = os.path.join(APP, "_to_delete")
    os.makedirs(dst, exist_ok=True)
    shutil.move(job_dir(jid), os.path.join(dst, jid))       # không xoá hẳn: dời vào _to_delete của app
    with LOCK:
        STATE.pop(jid, None)
    out = {"ok": True, "thung_rac": False, "giu": ""}
    if not tm or not os.path.isdir(tm):
        return out
    if not _thu_muc_bai_xoa_duoc(tm):
        out["giu"] = "thư mục không nằm trong thư mục kênh"
        return out
    cung = []
    for x in (os.listdir(JOBS) if os.path.isdir(JOBS) else []):
        jx = job_nho(x) or {}
        if jx.get("thu_muc_bai") and not jx.get("an") and os.path.normcase(os.path.realpath(jx["thu_muc_bai"])) == os.path.normcase(os.path.realpath(tm)):
            cung.append(x)
    if cung:
        out["giu"] = "bài khác còn dùng thư mục này"
        log("xoa bai %s: giu thu muc %s (bai %s con dung)" % (jid, tm, ", ".join(cung[:3])))
        return out
    if job.get("da_dang"):
        try:
            ten, ngay = ten_thu_muc(os.path.basename(tm.rstrip("\\/")))
            _ghi_da_don("- %s · %s (%s)" % (ngay or time.strftime("%d/%m", time.localtime(job.get("created") or now())), ten_hien(job)[0] or ten,
                                           CFG["kenh"].get(job.get("kenh"), {}).get("ten", job.get("kenh"))),
                        "## Xoá bằng nút 🗑 trong app (đã đăng TikTok)")
        except Exception as e:
            log("ghi danh sach da don loi: %s" % e)

    def chay():
        try:
            vao_thung_rac(tm)
            log("xoa bai %s: thu muc %s vao Thung rac" % (jid, tm))
        except Exception as e:
            log("xoa bai %s: thu muc %s CHUA vao Thung rac: %s" % (jid, tm, e))
    threading.Thread(target=chay, daemon=True).start()
    out["thung_rac"] = True
    return out


def list_jobs():
    out = []
    if not os.path.isdir(JOBS):
        return out
    for jid in sorted(os.listdir(JOBS), reverse=True)[:200]:
        job = job_nho(jid)                 # nhớ theo giờ sửa: chỉ đọc lại bài vừa đổi (fen 13/11 "tối ưu app")
        if not job or job.get("loai") in VIEC_AN or job.get("an"):   # việc "Viết brief", "Ghi quy tắc" không phải bài; "an": đã dọn
            continue
        if job.get("status") == "dang-chay":
            try:
                job, _ = parse_job(jid)
            except Exception:
                pass
        it = {k: job.get(k) for k in ("id", "kenh", "tieu_de", "status", "created", "ngay_dang", "hen_luc", "hen_dang", "hen_dang_mo", "da_dang", "xep_hang", "dung_bang", "theme_canva", "theme_ps", "khach", "cho_admin")}
        it["tieu_de"], it["ngay_dang"] = ten_hien(job)
        lr = (job.get("runs") or [{}])[-1]
        it["started"], it["ended"] = lr.get("started"), lr.get("ended")
        gui = [x for x in (job.get("da_gui") or []) if x.get("kieu") in ("tiktok", "telegram")]
        it["gui"] = gui[-1] if gui else None
        it["bia"] = bia_bai(job) if job.get("status") == "xong" else ""
        it["trung"] = len(trung_cua(jid))          # ⚠️ trùng bài máy khác (fen 21/11)
        out.append(it)
    return out


_BIA = {}


def bia_bai(job):
    """Ảnh bìa nhỏ cho cột trái (slide 1). Nhớ theo giờ sửa thư mục bài để không đọc thư mục mỗi 5 giây."""
    f = job.get("thu_muc_bai")
    if not f:
        return ""
    try:
        mt = os.path.getmtime(f)
    except OSError:
        return ""
    c = _BIA.get(f)
    if c and c[0] == mt:
        return c[1]
    sl = list_slides(f)
    url = ("/file?p=" + quote(sl[0]["path"]) + "&t=%d&w=96" % sl[0]["mt"]) if sl else ""
    _BIA[f] = (mt, url)
    return url


# ---------- ảnh thu nhỏ (fen 13/11 "tối ưu": ảnh bìa 36x48 ở cột trái đang tải nguyên slide ~2MB, lưới slide mở 1 bài ~15MB) ----------
# /file?...&w=96|160|400 -> JPEG nhỏ, nhớ trong RAM (không ghi đĩa) theo giờ sửa + cỡ file; bấm xem to vẫn là ảnh gốc.
# Máy không có Pillow (thư viện ảnh) thì gửi ảnh gốc như cũ.
ANH_NHO_W = (96, 160, 400)
ANH_NHO_TOI_DA = 48 * 1024 * 1024
_ANH_NHO = {"d": collections.OrderedDict(), "byte": 0, "pil": None}
_ANH_NHO_KHOA = threading.Lock()


def anh_nho(p, w):
    """Bytes JPEG rộng w của ảnh p, None = gửi ảnh gốc (cỡ lạ, thiếu Pillow, ảnh gốc đã nhỏ hơn, lỗi đọc)."""
    try:
        w = int(w)
        st = os.stat(p)
    except (TypeError, ValueError, OSError):
        return None
    if w not in ANH_NHO_W or _ANH_NHO["pil"] is False:
        return None
    k = (os.path.normcase(os.path.realpath(p)), w)
    with _ANH_NHO_KHOA:
        c = _ANH_NHO["d"].get(k)
        if c and c[0] == st.st_mtime_ns and c[1] == st.st_size:
            _ANH_NHO["d"].move_to_end(k)
            return c[2]
    try:
        from PIL import Image
        _ANH_NHO["pil"] = True
    except ImportError:
        _ANH_NHO["pil"] = False
        return None
    try:
        with Image.open(p) as im:
            im.draft("RGB", (w, w * 4))
            if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
                a = im.convert("RGBA")
                ra = Image.new("RGB", a.size, (255, 255, 255))
                ra.paste(a, mask=a.split()[-1])
            else:
                ra = im.convert("RGB")
        if ra.width > w:
            ra.thumbnail((w, max(1, ra.height * w // ra.width + 1)))
        buf = io.BytesIO()
        ra.save(buf, "JPEG", quality=82, optimize=True)
        b = buf.getvalue()
    except Exception:
        return None
    if len(b) >= st.st_size:
        b = None
    with _ANH_NHO_KHOA:
        d = _ANH_NHO["d"]
        cu = d.pop(k, None)
        if cu:
            _ANH_NHO["byte"] -= len(cu[2] or b"")
        d[k] = (st.st_mtime_ns, st.st_size, b)
        _ANH_NHO["byte"] += len(b or b"")
        while _ANH_NHO["byte"] > ANH_NHO_TOI_DA and len(d) > 1:
            _, x = d.popitem(last=False)
            _ANH_NHO["byte"] -= len(x[2] or b"")
    return b


# ---------- mở bài có sẵn (làm trước khi có app / làm ở tab Design): để gửi Telegram, đăng TikTok, sửa ----------
_TU = re.compile(r"iPad|iPhone|MacBook|ThinkPad|EliteBook|ZBook|[A-Z]\d+(?:GB|TB)?|\d+(?:GB|TB|inch|Tr(?![a-z])|G(?![a-z]))?|[A-Z]?[a-z]+?(?=iPad|iPhone|[^a-z]|$)|[A-Z]+(?![a-z])")


def ten_thu_muc(fn):
    """T10_5ThaoTacLaptop_28-10 -> ("5 Thao Tac Laptop", "28/10")."""
    ps = fn.split("_")
    ngay = ""
    if len(ps) >= 3 and re.fullmatch(r"\d{1,2}-\d{1,2}", ps[-1]):
        a, b = ps[-1].split("-")
        ngay, ps = "%d/%02d" % (int(a), int(b)), ps[:-1]
    if ps and re.fullmatch(r"T\d{1,2}", ps[0]):
        ps = ps[1:]
    giua = " ".join(ps)
    ten = " ".join(_TU.findall(giua)) or giua
    return ten, ngay


def bai_co_san():
    da = {}
    for jid in (os.listdir(JOBS) if os.path.isdir(JOBS) else []):
        j = read_json(os.path.join(JOBS, jid, "job.json"))
        if j and j.get("thu_muc_bai"):
            da[khoa_thu_muc(j["thu_muc_bai"])] = jid
    out = []
    for kenh, root in (CFG.get("thu_muc_bai") or {}).items():
        if kenh not in CFG["kenh"] or not root or not os.path.isdir(root):
            continue
        for fn in os.listdir(root):
            f = os.path.join(root, fn)
            if not re.match(r"^T\d{1,2}_", fn) or not os.path.isdir(f):
                continue
            sl = list_slides(f)
            if not sl:
                continue
            ten, ngay = ten_thu_muc(_nfc(fn) if IS_MAC else fn)
            out.append({"kenh": kenh, "ten": ten, "ngay": ngay, "thu_muc": fn, "n": len(sl),
                        "mt": max(x["mt"] for x in sl), "job": da.get(khoa_thu_muc(f))})
    out.sort(key=lambda x: -x["mt"])
    return out[:60]


def mo_bai_co_san(data):
    kenh, fn = data.get("kenh"), data.get("thu_muc") or ""
    root = (CFG.get("thu_muc_bai") or {}).get(kenh)
    if not root or not re.fullmatch(r"T\d{1,2}_[^\\/:*?\"<>|]+", fn):
        raise ValueError("Không thấy thư mục bài")
    f = os.path.join(root, fn)
    if not os.path.isdir(f) or not list_slides(f):
        raise ValueError("Thư mục này chưa có slide (slide-01.png …)")
    with LOCK:
        for x in bai_co_san():
            if x["kenh"] == kenh and x["thu_muc"] == fn and x["job"]:
                return {"id": x["job"]}
        ten, ngay = ten_thu_muc(_nfc(fn) if IS_MAC else fn)
        jid = time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:4]
        os.makedirs(job_dir(jid), exist_ok=True)
        save_job({"id": jid, "kenh": kenh, "brief": "", "ten_bai": ten, "tieu_de": ten, "ngay_dang": ngay,
                  "ghi_chu": "", "created": now(), "status": "xong", "runs": [], "co_san": True, "thu_muc_bai": f})
    return {"id": jid}


def khoa_thu_muc(f):
    """Khoá so 2 đường dẫn thư mục bài (Mac: thêm chuẩn hoá NFC, tên tiếng Việt Finder lưu NFD)."""
    if IS_MAC:
        return _nfc(os.path.realpath(f))
    return os.path.normcase(os.path.realpath(f))


def allowed_path(p):
    if IS_MAC:
        return mac_allowed_path(p)
    try:
        rp = os.path.realpath(p)
    except Exception:
        return False
    roots = [JOBS, CFG.get("thu_muc_lam_viec") or ""] + list(CFG.get("thu_muc_bai", {}).values())
    for r in roots:
        if r and os.path.isdir(r):
            rr = os.path.realpath(r)
            if os.path.normcase(rp).startswith(os.path.normcase(rr + os.sep)) or os.path.normcase(rp) == os.path.normcase(rr):
                return True
    return False


# ---------------------------------------------------------------- máy Mac: Terminal, Chrome, luật chung, hàng chờ Photoshop
# (fen 30/10: Mac chạy đủ như máy shop: viết brief, dựng bài bằng Photoshop trên Mac, gửi Telegram, tiện ích TikTok)
MAC_KHONG_CHROME = ("Không thấy Google Chrome trên máy. Cài Chrome vào thư mục Ứng dụng (Applications), "
                    "hoặc mở Kiểm máy > Đăng TikTok, dán đường dẫn Google Chrome.app.")


def mac_dir(*a):
    """Thư mục _mac của app: file máy Mac tự tạo (lệnh python, cửa sổ đăng nhập, pid, nhật ký). Không đưa lên repo."""
    d = os.path.join(APP, "_mac", *a)
    os.makedirs(d, exist_ok=True)
    return d


def mac_lenh(args):
    import shlex
    return " ".join(shlex.quote(str(x)) for x in args)


def mac_mo_terminal(ten, dong):
    """Mở 1 cửa sổ Terminal chạy vài lệnh (thay cửa sổ đen của Windows): ghi _mac/<ten>.command rồi mở bằng Terminal."""
    f = os.path.join(mac_dir(), ten + ".command")
    bo = [] if CFG.get("dung_api_key") is True else ["unset ANTHROPIC_API_KEY ANTHROPIC_AUTH_TOKEN"]   # như env_claude()
    with open(f, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("#!/bin/bash\n# Poly Dung Bai tu tao luc %s\nclear\n%s\n" % (time.strftime("%d/%m %H:%M"), "\n".join(bo + list(dong))))
    os.chmod(f, 0o755)
    subprocess.Popen(["open", "-a", "Terminal", f], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


MAC_TEN_GOC = {
    "C:/Users/Dao/Pictures/PolySocial/_tu-chay": "hàng chờ Photoshop",
    "E:/Tool/poly-dung-bai": "app Poly Dựng Bài",
    "E:/Social Claude": "bộ luật, bộ dựng, bài Laptop / iPad, ảnh tải về",
    "C:/Users/Dao": "thư mục user (Downloads, Pictures, .claude)",
}
MAC_GHI_CHU = """

TRÊN MÁY NÀY: MacBook của fen (macOS). App Poly Dựng Bài tự thêm đoạn này, máy shop Windows không có.
Luật, plugin poly-carousel, sổ dựng và lệnh mẫu viết cho máy shop Windows. Đường dẫn trên máy này:
%s
- Thư mục khác của máy shop (E:\\Tool\\Anh, ảnh Telegram Desktop, Screenshots của Windows…) không có trên máy này: bỏ qua, không đi tìm.
File nào ghi đường dẫn E:/… hay C:\\Users\\Dao\\… thì hiểu theo bảng trên; trong lệnh và dòng THU_MUC_BAI= luôn ghi đường dẫn thật của máy này (dấu /).
- Sửa file luật, sổ dựng, plugin, lệnh mẫu của app (nút Quy tắc, "Chung", ghi luật rút ra): đường dẫn viết trong các file đó giữ kiểu máy shop (E:/Social Claude/…), không ghi đường dẫn Mac vào (các file này dùng chung với máy shop).
- Lệnh: Bash của macOS, không cmd, không PowerShell. Gõ python "…" như luật được (app trỏ lệnh python sang python3 của app).
- Photoshop: vẫn chỉ qua hàng chờ (chay_ps.py, tach_nen_ps.py tự biết hàng chờ của máy này qua biến POLY_TU_CHAY). Bộ canh hàng chờ trên Mac tự đổi đường dẫn E:/… trong file .jsx sang đường dẫn Mac. Không tự gọi osascript, không mở hay điều khiển Photoshop / app nào bằng tay (luật 11b).
- Hàng chờ không chạy (chay_ps.py báo CANH BAO hay QUA GIO): báo fen 1 câu "fen mở lại app Poly Dựng Bài và mở Photoshop", không tự xử lý.
- Chụp màn hình bài mẹo: máy này là Mac, không chụp màn hình máy này cho bài mẹo Windows hay iPad; dùng ảnh fen gửi hoặc ảnh tạm, hỏi fen bằng HOI_FEN (luật 11b, 18).
- Font: Mac không có Segoe UI. Log Photoshop ghi font đã dùng khác UTM-Cookies / UTMAvoBold / UTM-Avo / Source Serif thì máy này thiếu font: thêm 1 dòng cuối bài báo fen cài font.
"""


WIN_GHI_CHU = """

TRÊN MÁY NÀY: máy Windows khác máy shop (cài Poly Dựng Bài bằng file .exe). App Poly Dựng Bài tự thêm đoạn này, máy shop không có.
Luật, plugin poly-carousel, sổ dựng và lệnh mẫu viết cho máy shop. Đường dẫn trên máy này:
%s
- Thư mục khác của máy shop (E:\\Tool\\Anh, ảnh Telegram Desktop, Screenshots…) máy này không có: bỏ qua, không đi tìm.
File nào ghi đường dẫn E:/… hay C:\\Users\\Dao\\… thì hiểu theo bảng trên; trong lệnh và dòng THU_MUC_BAI= luôn ghi đường dẫn thật của máy này (dấu /).
- Sửa file luật, sổ dựng, plugin, lệnh mẫu của app (nút Quy tắc, "Chung", ghi luật rút ra): đường dẫn viết trong các file đó giữ kiểu máy shop (E:/Social Claude/…), không ghi đường dẫn máy này vào.
- Lệnh python "…" chạy Python đi kèm app (đã có pillow, numpy, scipy, opencv).
- Photoshop: vẫn chỉ qua hàng chờ (chay_ps.py, tach_nen_ps.py tự biết hàng chờ của máy này qua biến POLY_TU_CHAY). Bộ canh hàng chờ của app tự đổi đường dẫn E:/… trong file .jsx sang máy này. Máy chưa cài Photoshop thì báo fen 1 câu "máy này chưa có Photoshop, chọn Làm bằng Canva", không tự cài.
- Font: log Photoshop ghi font đã dùng khác UTM-Cookies / UTMAvoBold / UTM-Avo / Source Serif thì máy này thiếu font: thêm 1 dòng cuối bài báo fen cài font.
"""


def win_luat_chung(src, dst):
    """Luật chung cho lượt chạy trên Windows máy mới: đường dẫn máy shop đổi sang máy này + đoạn "TRÊN MÁY NÀY"."""
    bang = mac_bang_cfg()
    dong = "\n".join("- %s (%s) = %s : %s" % (w, w.replace("/", "\\"), m, MAC_TEN_GOC.get(w, "")) for w, m in bang)
    t = read_text(src).replace("\r\n", "\n")
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        f.write(mac_doi(t, bang).rstrip() + WIN_GHI_CHU % dong)
    return dst


def mac_luat_chung(src, dst):
    """Luật chung cho lượt chạy trên Mac: đường dẫn máy shop đổi sang Mac + đoạn "TRÊN MÁY NÀY" (bảng đổi đường dẫn, lệnh macOS)."""
    bang = mac_bang_cfg()
    dong = "\n".join("- %s (%s) = %s : %s" % (w, w.replace("/", "\\"), m, MAC_TEN_GOC.get(w, "")) for w, m in bang)
    t = read_text(src).replace("\r\n", "\n")
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        f.write(mac_doi(t, bang).rstrip() + MAC_GHI_CHU % dong)
    return dst


def mac_env(env):
    """Môi trường Claude trên Mac: lệnh python (luật ghi python "…", Mac chỉ có python3), hàng chờ Photoshop của máy này,
    chỗ cài hay gặp của node / claude / Homebrew (app mở từ Finder có thể thiếu PATH)."""
    b = mac_dir("bin")
    py = os.path.join(b, "python")
    noi = '#!/bin/sh\n# Poly Dung Bai: may Mac khong co lenh python -> python3 cua app\nexec %s "$@"\n' % mac_lenh([sys.executable or "python3"])
    try:
        if read_text(py) != noi:
            with open(py, "w", encoding="utf-8", newline="\n") as f:
                f.write(noi)
        os.chmod(py, 0o755)
    except OSError as e:
        log("mac: khong ghi duoc lenh python: %s" % e)
    cu = [x for x in (env.get("PATH") or "/usr/bin:/bin:/usr/sbin:/sbin").split(os.pathsep) if x and x != b]
    them = [x for x in ("/opt/homebrew/bin", "/usr/local/bin", os.path.expanduser("~/.local/bin")) if os.path.isdir(x) and x not in cu]
    env["PATH"] = os.pathsep.join([b] + cu + them)
    env["POLY_TU_CHAY"] = CFG.get("tu_chay") or MAC_HANG_CHO
    env["POLY_PYTHON"] = sys.executable or "python3"
    return env


def mac_chrome_ok(c):
    c = os.path.expanduser(c or "")
    if c.endswith(".app"):
        return os.path.isdir(os.path.join(c, "Contents", "MacOS"))
    return os.path.isfile(c) and os.access(c, os.X_OK)


def mac_tim_chrome():
    c = CFG.get("chrome_path")
    if c and mac_chrome_ok(c):
        return os.path.expanduser(c)
    for p in ("/Applications/Google Chrome.app", os.path.expanduser("~/Applications/Google Chrome.app")):
        if mac_chrome_ok(p):
            return p
    return shutil.which("google-chrome") or shutil.which("chrome")


def mac_mo_chrome(ch, url, ho_so=None):
    ho_so = CFG.get("chrome_profile") if ho_so is None else ho_so
    hs = ["--profile-directory=" + ho_so] if ho_so else []
    if ch.endswith(".app"):
        # -n: Chrome đang mở vẫn nhận đúng hồ sơ + link (không có -n thì Mac bỏ --args khi Chrome đang chạy)
        args = ["open", "-na", ch, "--args"] + hs + [url]
    else:
        args = [ch] + hs + [url]
    subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def mac_allowed_path(p):
    """Như allowed_path, so sau khi chuẩn hoá NFC (Mac không phân biệt NFC / NFD khi mở file nhưng chuỗi khác nhau)."""
    try:
        rp = _nfc(os.path.realpath(p))
    except Exception:
        return False
    for r in [JOBS, CFG.get("thu_muc_lam_viec") or ""] + list(CFG.get("thu_muc_bai", {}).values()):
        if r and os.path.isdir(r):
            rr = _nfc(os.path.realpath(r)).rstrip("/")
            if rp == rr or rp.startswith(rr + "/"):
                return True
    return False


_MAC_TV = {"t": 0, "thieu": None}


def mac_thu_vien_thieu():
    """Thư viện ảnh các công cụ soi / tách nền cần (như cai-dat.ps1 máy shop): pillow, numpy, scipy, opencv-python."""
    if _MAC_TV["thieu"] is not None and now() - _MAC_TV["t"] < 120:
        return _MAC_TV["thieu"]
    ten = {"PIL": "pillow", "numpy": "numpy", "scipy": "scipy", "cv2": "opencv-python"}
    try:
        r = subprocess.run([sys.executable, "-c", "import importlib.util as u\nprint(' '.join(m for m in ('PIL', 'numpy', 'scipy', 'cv2') if u.find_spec(m) is None))"],
                           capture_output=True, text=True, timeout=30)
        thieu = [ten[m] for m in r.stdout.split() if m in ten] if r.returncode == 0 else ["?"]
    except Exception:
        thieu = ["?"]
    _MAC_TV.update(t=now(), thieu=thieu)
    return thieu


def mac_san_sang(ds, tuoi):
    """Ô Kiểm máy trên Mac: chữ đúng máy Mac + Python / thư viện ảnh + thư mục đang dùng."""
    home = os.path.expanduser("~")
    for x in ds:
        if x["ma"] == "ps":
            x["ten"] = "Photoshop tự chạy (hàng chờ)"
            if not x["ok"]:
                x["ghi"] = "hàng chờ chưa chạy: tắt app rồi mở lại bằng Poly Dung Bai. Có bài là Photoshop tự mở"
        elif x["ma"] == "chrome" and not x["ok"]:
            x["ghi"] = "không thấy Google Chrome: cài Chrome, hoặc dán đường dẫn ở Đăng TikTok bên dưới"
        elif x["ma"] == "plugin" and not x["ok"]:
            x["ghi"] = "không thấy %s: chép thư mục social-claude của app thành ~/Social Claude" % (CFG.get("plugin_dir") or "plugin").replace(home, "~")
    thieu = mac_thu_vien_thieu()
    ds.append({"ma": "python", "ten": "Python + thư viện ảnh", "ok": not thieu, "can": False,
               "ghi": ("Python %d.%d, đủ thư viện" % sys.version_info[:2]) if not thieu else
               "chưa cài thư viện ảnh (Claude cần để soi ảnh, tách nền): tắt app, mở lại bằng Poly Dung Bai, bấm Cài"})
    goc, q = CFG.get("thu_muc_lam_viec") or "", CFG.get("tu_chay") or ""
    ds.append({"ma": "thu_muc", "ten": "Thư mục trên máy Mac", "ok": os.path.isdir(os.path.join(goc, "_bo-dung-design")), "can": False,
               "ghi": "bộ luật + bài: %s · hàng chờ Photoshop: %s (đổi trong config.json)" % (goc.replace(home, "~", 1), q.replace(home, "~", 1))})


def mac_tu_chay_file():
    for g in (CFG.get("thu_muc_lam_viec") or "", os.path.join(APP, "social-claude")):
        f = os.path.join(g, "_bo-dung-design", "tu-chay", "poly-tu-chay-mac.py")
        if os.path.isfile(f):
            return f
    return ""


def mac_canh_hang_cho():
    """Như scheduled task 5 phút + Startup của máy shop: bộ canh hàng chờ Photoshop (poly-tu-chay-mac.py) chưa chạy / chết
    (dang-chay.txt cũ hơn 20 giây) thì bật lại. Bộ canh có khoá nên bật thừa cũng chỉ 1 bản chạy."""
    con = []
    while True:
        con = [p for p in con if p.poll() is None]      # dọn tiến trình con đã thoát (không để zombie)
        try:
            q = CFG.get("tu_chay") or MAC_HANG_CHO
            try:
                tuoi = now() - os.path.getmtime(os.path.join(q, "dang-chay.txt"))
            except OSError:
                tuoi = None
            f = mac_tu_chay_file()
            if f and (tuoi is None or tuoi > 20):
                os.makedirs(q, exist_ok=True)
                with open(os.path.join(q, "poly-tu-chay-mac.log"), "ab") as lg:
                    con.append(subprocess.Popen([sys.executable, f, "--hang-cho", q, "--goc", CFG.get("thu_muc_lam_viec") or MAC_GOC, "--app", APP],
                                                stdin=subprocess.DEVNULL, stdout=lg, stderr=lg, cwd=q, start_new_session=True))
                log("mac: bat bo canh hang cho Photoshop %s" % q)
        except Exception:
            log(traceback.format_exc())
        time.sleep(CFG.get("mac_canh_giay") or 30)


# ---------------------------------------------------------------- tự bật app khi mở máy (fen 10/11: máy khởi động lại, app không tự lên)
TU_BAT_LNK = os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs\Startup", "Poly Dung Bai.lnk") if IS_WIN else ""


def tu_bat_tt():
    return {"bat": bool(CFG.get("tu_bat", True)), "co": bool(TU_BAT_LNK and os.path.isfile(TU_BAT_LNK)), "lnk": TU_BAT_LNK}


def win_tu_bat():
    """Ghi / xoá lối tắt trong thư mục Startup của tài khoản Windows (không cần admin): mở máy là app tự chạy ngầm
    (vbs với tham số "ngam": chỉ bật máy chủ, không mở cửa sổ). config.json "tu_bat": false thì xoá lối tắt."""
    if not TU_BAT_LNK:
        return
    vbs = os.path.join(APP, "Poly Dung Bai.vbs")
    muon = bool(CFG.get("tu_bat", True)) and os.path.isfile(vbs)
    co = os.path.isfile(TU_BAT_LNK)
    if muon == co:
        return
    try:
        if not muon:
            os.remove(TU_BAT_LNK)
            log("tu bat: da xoa loi tat Startup")
            return
        os.makedirs(os.path.dirname(TU_BAT_LNK), exist_ok=True)
        ps = ("$s = (New-Object -ComObject WScript.Shell).CreateShortcut('%s'); $s.TargetPath = 'wscript.exe'; "
              "$s.Arguments = '//nologo \"%s\" ngam'; $s.WorkingDirectory = '%s'; $s.IconLocation = '%s'; "
              "$s.Description = 'Poly Dung Bai - tu bat khi mo may'; $s.Save()") % (
            TU_BAT_LNK.replace("'", "''"), vbs.replace("'", "''"), APP.replace("'", "''"), os.path.join(APP, "ui", "poly.ico").replace("'", "''"))
        subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", ps],
                       capture_output=True, timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        log("tu bat: %s loi tat Startup" % ("da ghi" if os.path.isfile(TU_BAT_LNK) else "KHONG ghi duoc"))
    except Exception as e:
        log("tu bat loi: %s" % e)


def win_chuan_bi():
    """Windows máy mới (cài bằng file .exe), như mac_chuan_bi: ghi 2 thư mục gốc vào config.json, chép bộ luật (social-claude
    của app) thành ~\\Social Claude nếu chưa có, tạo Laptop / iPad / hàng chờ, bật bộ canh hàng chờ Photoshop."""
    p = os.path.join(APP, "config.json")
    user = read_json(p, None) if os.path.exists(p) else {}
    if isinstance(user, dict):
        keys = {k: CFG[k] for k in ("thu_muc_lam_viec", "tu_chay") if not user.get(k)}
        if keys:
            try:
                save_cfg_keys(keys)
                log("may moi: ghi thu muc vao config.json: %s" % keys)
            except Exception as e:
                log("may moi: chua ghi duoc config.json: %s" % e)
    goc, q = CFG["thu_muc_lam_viec"], CFG["tu_chay"]
    nguon = os.path.join(APP, "social-claude")
    try:
        if not os.path.isdir(os.path.join(goc, "_bo-dung-design")) and os.path.isdir(os.path.join(nguon, "_bo-dung-design")):
            os.makedirs(goc, exist_ok=True)
            for fn in sorted(os.listdir(nguon)):      # chỉ chép cái chưa có, không ghi đè file nào
                sp, dp = os.path.join(nguon, fn), os.path.join(goc, fn)
                if os.path.lexists(dp):
                    continue
                if os.path.isdir(sp):
                    shutil.copytree(sp, dp)
                else:
                    shutil.copy2(sp, dp)
            log("may moi: chep bo luat %s -> %s" % (nguon, goc))
        for sub in ("Laptop", "iPad", "Anh tai ve"):
            os.makedirs(os.path.join(goc, sub), exist_ok=True)
        os.makedirs(os.path.join(q, "_da-chay"), exist_ok=True)
    except Exception:
        log(traceback.format_exc())
    threading.Thread(target=win_canh_hang_cho, daemon=True).start()


def win_canh_hang_cho():
    """Windows máy mới: giữ bộ canh hàng chờ Photoshop (tu-chay-win.py của app, đổi đường dẫn E:/ trong .jsx rồi gọi Photoshop
    qua COM) luôn chạy, như Startup + scheduled task của máy shop. Bộ canh có khoá nên bật thừa cũng chỉ 1 bản."""
    f = os.path.join(APP, "tu-chay-win.py")
    py = sys.executable or "python"
    pyw = os.path.join(os.path.dirname(py), "pythonw.exe")
    if os.path.isfile(pyw):
        py = pyw
    con = []
    while True:
        con = [x for x in con if x.poll() is None]
        try:
            q = CFG.get("tu_chay") or WIN_HANG_CHO
            try:
                tuoi = now() - os.path.getmtime(os.path.join(q, "dang-chay.txt"))
            except OSError:
                tuoi = None
            if os.path.isfile(f) and (tuoi is None or tuoi > 20):
                os.makedirs(q, exist_ok=True)
                with open(os.path.join(q, "poly-tu-chay-win.log"), "ab") as lg:
                    con.append(subprocess.Popen([py, f, "--hang-cho", q, "--goc", CFG.get("thu_muc_lam_viec") or WIN_GOC, "--app", APP],
                                                stdin=subprocess.DEVNULL, stdout=lg, stderr=lg, cwd=q,
                                                creationflags=CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP))
                log("may moi: bat bo canh hang cho Photoshop %s" % q)
        except Exception:
            log(traceback.format_exc())
        time.sleep(CFG.get("mac_canh_giay") or 30)


def cai_claude():
    """Windows chưa có Claude Code: mở 1 cửa sổ PowerShell cài Claude Code bản chính thức (claude.ai/install.ps1), cài Git for
    Windows nếu thiếu (Claude Code cần Git Bash), rồi đăng nhập. Người dùng thấy và làm theo trong cửa sổ đó."""
    if not IS_WIN:
        raise ValueError("Chỉ dùng trên Windows")
    d = os.path.join(APP, "_win")
    os.makedirs(d, exist_ok=True)
    ps1 = os.path.join(d, "cai-claude.ps1")
    noi = "\r\n".join([
        "$ErrorActionPreference = 'Continue'",
        "$Host.UI.RawUI.WindowTitle = 'Cai Claude Code - Poly Dung Bai'",
        "Write-Host 'CAI CLAUDE CODE CHO POLY DUNG BAI (can mang, vai phut)' -ForegroundColor Cyan",
        "if (-not (Get-Command git -ErrorAction SilentlyContinue)) {",
        "  Write-Host '1. Cai Git for Windows (Claude Code can). Windows hoi cho phep thi bam Yes.' -ForegroundColor Yellow",
        "  winget install --id Git.Git -e --source winget --accept-package-agreements --accept-source-agreements",
        "} else { Write-Host '1. Da co Git.' -ForegroundColor Green }",
        "Write-Host '2. Cai Claude Code...' -ForegroundColor Yellow",
        "irm https://claude.ai/install.ps1 | iex",
        "$c = Join-Path $env:USERPROFILE '.local\\bin\\claude.exe'",
        "if (-not (Test-Path $c)) { $g = Get-Command claude -ErrorAction SilentlyContinue; if ($g) { $c = $g.Source } }",
        "if (Test-Path $c) {",
        "  Write-Host '3. Dang nhap: trinh duyet tu mo, chon tai khoan Claude (goi Pro / Max) roi bam cho phep.' -ForegroundColor Yellow",
        "  & $c auth login",
        "  Write-Host 'XONG. Dong cua so nay, quay lai app Poly Dung Bai (app tu nhan).' -ForegroundColor Green",
        "} else { Write-Host 'CHUA CAI DUOC Claude Code. Chup man hinh cua so nay gui nguoi ho tro.' -ForegroundColor Red }",
        "Read-Host 'Bam Enter de dong'",
        ""])
    with open(ps1, "w", encoding="utf-8-sig", newline="") as fh:
        fh.write(noi)
    comspec = os.environ.get("COMSPEC", "cmd.exe")
    subprocess.Popen([comspec, "/c", "start", "Cai Claude Code", "powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps1],
                     creationflags=CREATE_NO_WINDOW)
    _CLAUDE["t"] = 0
    return {"ok": True}


def mac_chuan_bi():
    """Mở app trên Mac (fen 30/10 "set tự cài đặt trong máy khỏi hỏi luôn"): lần đầu ghi 2 thư mục gốc vào config.json,
    chép bộ luật (social-claude của app) thành ~/Social Claude nếu chưa có, tạo Laptop / iPad / hàng chờ, bật bộ canh hàng chờ."""
    p = os.path.join(APP, "config.json")
    user = read_json(p, None) if os.path.exists(p) else {}
    if isinstance(user, dict):      # config.json sai cú pháp: không ghi đè (save_cfg_keys cũng chặn)
        keys = {k: CFG[k] for k in ("thu_muc_lam_viec", "tu_chay") if not user.get(k) or la_duong_dan_win(user.get(k))}
        if keys:
            try:
                save_cfg_keys(keys)
                log("mac: ghi thu muc vao config.json: %s" % keys)
            except Exception as e:
                log("mac: chua ghi duoc config.json: %s" % e)
    goc, q = CFG["thu_muc_lam_viec"], CFG["tu_chay"]
    nguon = os.path.join(APP, "social-claude")
    try:
        if not os.path.isdir(os.path.join(goc, "_bo-dung-design")) and os.path.isdir(os.path.join(nguon, "_bo-dung-design")) \
                and khoa_thu_muc(nguon) != khoa_thu_muc(goc):
            os.makedirs(goc, exist_ok=True)
            for fn in sorted(os.listdir(nguon)):      # chỉ chép cái chưa có, không ghi đè file nào
                s, dd = os.path.join(nguon, fn), os.path.join(goc, fn)
                if os.path.lexists(dd):
                    continue
                if os.path.isdir(s):
                    shutil.copytree(s, dd)
                else:
                    shutil.copy2(s, dd)
            log("mac: chep bo luat %s -> %s" % (nguon, goc))
        for sub in ("Laptop", "iPad", "Anh tai ve"):
            os.makedirs(os.path.join(goc, sub), exist_ok=True)
        os.makedirs(os.path.join(q, "_da-chay"), exist_ok=True)
        with open(os.path.join(mac_dir(), "hang-cho.txt"), "w", encoding="utf-8") as f:   # Tat Poly Dung Bai.command đọc
            f.write(q + "\n")
    except Exception:
        log(traceback.format_exc())
    threading.Thread(target=mac_canh_hang_cho, daemon=True).start()


# ---------------------------------------------------------------- HTTP
# ---------------------------------------------------------------- dùng chung: máy khác (Mac) mở app của máy này qua mạng
# fen 12/11 16h14 "file cài trên máy mac sài dc, không cần đăng nhập kết nối sài chung với mình" → "Đi đâu cũng dùng" (đường nối
# Cloudflare tạm, không cần tài khoản); 16h26 "máy khác vẫn sài được full chức năng, nhưng không cần đăng nhập gì hết, máy mình
# đóng vai là máy chủ". Cổng khách riêng (cổng app + 1, chỉ 127.0.0.1, chỉ cloudflared nối vào); máy khác vào 1 lần bằng mã 6 số
# fen bấm ở hộp 💻 Máy khác (dùng 1 lần, 15 phút, sai 10 lần huỷ) → mã thiết bị (cookie pdb_k / header X-Poly-Khach), không đăng
# nhập gì. Máy khác làm được mọi việc như máy shop, trừ CHUNG_CAM: việc mở cửa sổ / thư mục / Chrome trên chính máy shop
# (máy kia không thấy), tắt app, quản lý dùng chung (tránh tự khoá mình). Mọi việc chạy trên máy này bằng tài khoản Claude của fen.
CHUNG = {"srv": None, "pid": 0, "pid_t": 0, "url": "", "loi": "", "dang": "", "ma": "", "ma_luc": 0, "sai": 0, "thu": [],
         "khoi": 0, "kiem": 0, "rot": 0, "lan": {}, "ui": {}, "ep_ui": 0, "drive": "", "drive_t": 0}
CHUNG_KHOA = threading.Lock()
CHUNG_DIR = os.path.join(APP, "_cf")
CHUNG_MA_HAN = 900
CHUNG_CAM = {"GET": (r"/api/chung", r"/api/chung/may", r"/api/bai-co-san", r"/api/thong-ke", r"/api/poly-tt", r"/kho-mo"),
             "POST": (r"/api/tat", r"/api/login", r"/api/thong-ke", r"/api/goi-y", r"/api/poly-tt", r"/api/kho-web", r"/api/cai-claude", r"/api/chung", r"/api/tiktok-(soi|dang|nhac)", r"/api/quy-tac", r"/api/tg-lenh",
                      r"/api/job/[\w-]+/(mo|tiktok)", r"/api/bai-co-san")}
# fen 11/12 "cấp full như máy chính", chọn "Toàn quyền như máy shop" + "Chỉ DESKTOP-0L5UJUJ": máy dùng chung fen tích 👑 Toàn quyền
# (⇄ Dùng chung) được mở thêm các việc này trong CHUNG_CAM: 📊 Số bài (xem, chỉ tiêu, máy ↔ Telegram), cập nhật kho / 🔗 Link kho,
# chip Kho Poly, quy tắc, bài có sẵn. Vẫn chỉ máy shop: quản lý dùng chung (mã thêm máy, bỏ máy), Telegram Remote, đăng nhập Claude,
# tắt app, mở thư mục / Chrome / TikTok trên máy shop, tiện ích gửi kho.
CHUNG_FULL_MO = {"GET": (r"/api/thong-ke", r"/api/poly-tt", r"/api/bai-co-san"),
                 "POST": (r"/api/thong-ke", r"/api/goi-y", r"/api/poly-tt", r"/api/quy-tac", r"/api/bai-co-san")}
CHUNG_TM = {}       # mã máy -> (lúc, [thư mục bài của máy đó]) để kiểm /file nhanh


def chung_full(may):
    """Máy dùng chung có 👑 Toàn quyền (fen 11/12): thấy / sửa / xoá bài mọi máy (cả bài quá 1 tuần), Vẫn dựng bài trùng,
    đổi quy tắc, cập nhật kho, xem 📊 Số bài, Đăng TikTok dù máy con đang tạm dừng. Cờ "full" trong config chung_may."""
    v = (CFG.get("chung_may") or {}).get(str(may or ""))
    return isinstance(v, dict) and bool(v.get("full"))


def chung_bai_cua(may, jid):
    """Máy dùng chung chỉ mở / sửa bài máy đó làm (fen 12/11: máy shop quản lý, xem hết bài các máy)."""
    j = load_job(jid) if re.fullmatch(r"[\w-]{1,80}", jid or "") else None
    return bool(j) and (j.get("khach") or {}).get("id") == may


def chung_khong_xoa(jid):
    """fen 8/12 17h43 "giới hạn thời gian xóa file bài viết là 1 tuần", chọn "Chỉ xoá được bài ≤ 1 tuần" + "Chỉ máy con":
    máy dùng chung bấm 🗑 chỉ xoá được bài làm trong 7 ngày (bài cũ hơn giữ cho sổ bài chống trùng); máy shop xoá như cũ.
    Bài hẹn dựng chưa chạy (chưa có bài) vẫn huỷ / xoá được. Trả lý do không xoá được, hoặc "" khi xoá được."""
    j = load_job(jid) or {}
    ngay = float(CFG.get("khach_xoa_ngay") or 7)
    if j.get("status") == "hen" or not j.get("created") or now() - float(j["created"]) <= ngay * 86400:
        return ""
    return ("Bài làm quá %s ngày, máy dùng chung không xoá được (giữ lại cho sổ bài chống trùng). Cần xoá thì nhờ fen xoá trên máy shop."
            % ("%g" % ngay))


def chung_file_cua(may, pth):
    """/file trên cổng khách: chỉ file trong thư mục bài (jobs/<id>, thư mục slide) của bài máy đó làm."""
    f = os.path.normcase(os.path.realpath(pth or ""))
    tat_ca = chung_full(may)           # máy toàn quyền: file của bài mọi máy
    may = "*" if tat_ca else may
    c = CHUNG_TM.get(may)
    if c and any(f == d or f.startswith(d + os.sep) for d in c[1]):
        return True
    if not c or now() - c[0] > 1:             # bài mới / thư mục mới: dò lại (tối đa 1 lần / giây)
        ds = []
        for jid in (sorted(os.listdir(JOBS), reverse=True)[:400] if os.path.isdir(JOBS) else []):
            j = read_json(os.path.join(JOBS, jid, "job.json"))
            if j and (tat_ca or (j.get("khach") or {}).get("id") == may):
                ds.append(os.path.normcase(os.path.realpath(os.path.join(JOBS, jid))))
                if j.get("thu_muc_bai"):
                    ds.append(os.path.normcase(os.path.realpath(j["thu_muc_bai"])))
        c = CHUNG_TM[may] = (now(), ds)
    return any(f == d or f.startswith(d + os.sep) for d in c[1])
CF_GH = "https://api.github.com/repos/cloudflare/cloudflared/releases/latest"
APP_MAC_ZIP = os.path.join(APP, "dist", "Poly-Dung-Bai-dung-chung-Mac.zip")
APP_WIN_EXE = os.path.join(APP, "dist", "Poly-Dung-Bai-dung-chung.exe")


def chung_tai_app(he):
    """File app dùng chung để tải (fen 12/11 "có làm link tải exe dc không cho tiện"): gắn sẵn link hiện tại của máy chủ
    (exe: dòng "POLYLINK:" ở cuối file; Mac: Contents/Resources/link.txt) để máy kia mở là chỉ hỏi mã."""
    import io
    import zipfile
    url = CHUNG["url"] if re.fullmatch(r"https://[a-z0-9-]+\.trycloudflare\.com", CHUNG["url"] or "") else ""
    if he == "win":
        with open(APP_WIN_EXE, "rb") as f:
            b = f.read()
        return b + (("\nPOLYLINK:%s\n" % url).encode() if url else b""), "Poly-Dung-Bai-dung-chung.exe", "application/vnd.microsoft.portable-executable"
    with open(APP_MAC_ZIP, "rb") as f:
        goc = f.read()
    if not url:
        return goc, os.path.basename(APP_MAC_ZIP), "application/zip"
    ra = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(goc)) as zi, zipfile.ZipFile(ra, "w", zipfile.ZIP_DEFLATED) as zo:
        app = ""
        for it in zi.infolist():
            zo.writestr(it, zi.read(it.filename))
            if it.filename.endswith(".app/Contents/Resources/"):
                app = it.filename
        if app:
            zl = zipfile.ZipInfo(app + "link.txt", time.localtime()[:6])
            zl.create_system, zl.external_attr, zl.compress_type = 3, 0o100644 << 16, zipfile.ZIP_DEFLATED
            zo.writestr(zl, url + "\n")
    return ra.getvalue(), os.path.basename(APP_MAC_ZIP), "application/zip"


def chung_trang_tai():
    """Trang /tai (không cần mã): tải app Windows / Mac."""
    co_w, co_m = os.path.isfile(APP_WIN_EXE), os.path.isfile(APP_MAC_ZIP)
    nut = lambda href, ten, he, co: ('<a class="b" data-he="%s" href="%s">%s</a>' % (he, href, ten)) if co else ""
    return ("""<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Tải app Poly Dựng Bài</title><link rel="icon" href="/ui/poly.png"><style>
:root{color-scheme:dark}body{margin:0;background:#141414;color:#eee;font:15px/1.55 system-ui,-apple-system,Segoe UI,sans-serif}
.c{max-width:460px;margin:9vh auto;padding:24px;border:1px solid #2c2c2c;border-radius:14px;background:#1b1b1b;box-sizing:border-box;width:calc(100% - 32px)}
h1{font-size:20px;margin:0 0 6px}p{color:#aaa;margin:8px 0}.b{display:block;text-align:center;margin:10px 0;padding:12px;border-radius:10px;
background:#262626;color:#eee;text-decoration:none;font-weight:600;border:1px solid #333}.b.on{background:#1f9d55;border-color:#1f9d55;color:#fff}
ol{padding-left:20px;color:#bbb}small{color:#888}</style></head><body><div class="c">
<h1>Poly Dựng Bài · dùng chung</h1>
<p>App chạy trên máy shop, máy này không cần đăng nhập gì. Tải app cho máy này:</p>
{NUT}
<ol><li>Mở file vừa tải (Windows hiện "Windows đã bảo vệ PC" thì bấm "Thông tin thêm" → "Vẫn chạy"; Mac: giải nén, chuột phải → Mở).</li>
<li>Nhập mã 6 số fen đưa (máy shop: 💻 Máy khác → Thêm máy) + tên máy. Chỉ lần đầu.</li>
<li>Lần sau bấm biểu tượng Poly Dựng Bài là vào.</li></ol>
<p><small>Không cài app cũng được: <a href="/" style="color:#7bd88f">mở app ngay trên trình duyệt</a>.</small></p></div>
<script>const m=/Mac/.test(navigator.platform||navigator.userAgent)?'mac':'win';document.querySelectorAll('[data-he]').forEach(a=>{if(a.dataset.he===m)a.classList.add('on')});</script>
</body></html>""").replace("{NUT}", nut("/tai-app-win", "⬇ Tải cho Windows", "win", co_w) + nut("/tai-app-mac", "⬇ Tải cho Mac", "mac", co_m))


def _chung_cong():
    return int(CFG.get("chung_cong") or (int(CFG.get("port") or 8777) + 1))


def _chung_bam(tok):
    import hashlib
    return hashlib.sha256(("poly-dung-chung|" + tok).encode("utf-8")).hexdigest()


def chung_may_tim(tok):
    import hmac
    if not tok or not re.fullmatch(r"[\w-]{30,80}", tok):
        return None
    h = _chung_bam(tok)
    for mid, m in (CFG.get("chung_may") or {}).items():
        if isinstance(m, dict) and hmac.compare_digest(str(m.get("h") or ""), h):
            return {"id": mid, "ten": m.get("ten") or "Máy khác"}
    return None


def cf_exe():
    return CFG.get("chung_cf") or os.path.join(CHUNG_DIR, "cloudflared.exe" if IS_WIN else "cloudflared")


def _cf_song():
    return bool(CHUNG["pid"] and pid_alive(CHUNG["pid"], CHUNG["pid_t"] or None))


def chung_nguoi():
    """Người nhận bài Telegram chọn được cho máy dùng chung: người đã bấm Start bot (nhóm Remote) + người nối Remote."""
    ds = {str(k): v for k, v in (CFG.get("tg_rieng") or {}).items()}
    if CFG.get("tg_lenh_nguoi") and str(CFG["tg_lenh_nguoi"]) not in ds:
        ds[str(CFG["tg_lenh_nguoi"])] = CFG.get("tg_lenh_chu_ten") or (CFG.get("tg_lenh_ten") if not CFG.get("tg_lenh_nhom") else "") or "Fen"
    return [{"id": k, "ten": v or k} for k, v in ds.items()]


def ui_ban():
    """Bản giao diện hiện tại (giờ sửa ui/index.html): trang so với số này để biết có bản mới."""
    try:
        return int(os.path.getmtime(os.path.join(UI, "index.html")))
    except OSError:
        return 0


def chung_tt():
    ma = CHUNG["ma"] if CHUNG["ma"] and now() - CHUNG["ma_luc"] < CHUNG_MA_HAN else ""
    song = _cf_song()
    uiv = str(ui_ban())
    # ui_moi: máy con đang mở app bản giao diện mới nhất chưa (None = chưa thấy máy đó mở app từ lúc máy shop mở app)
    ds = [{"id": k, "ten": v.get("ten") or "Máy khác", "t": v.get("t"), "lan": CHUNG["lan"].get(k), "tg": str(v.get("tg") or ""),
           "ui_moi": (CHUNG["ui"].get(k) == uiv) if CHUNG["ui"].get(k) else None, "full": bool(v.get("full"))}
          for k, v in (CFG.get("chung_may") or {}).items() if isinstance(v, dict)]
    return {"bat": bool(CFG.get("chung_bat")), "url": CHUNG["url"] if song else "", "chay": song and bool(CHUNG["url"]),
            "dang": CHUNG["dang"], "loi": CHUNG["loi"], "ma": ma, "ma_con": max(0, int(CHUNG_MA_HAN - (now() - CHUNG["ma_luc"]))) if ma else 0,
            "may": sorted(ds, key=lambda x: x.get("t") or 0), "co_cf": os.path.isfile(cf_exe()), "app_mac": os.path.isfile(APP_MAC_ZIP),
            "app_win": os.path.isfile(APP_WIN_EXE), "nguoi": chung_nguoi(), "ep_ui": CHUNG["ep_ui"], "drive": CHUNG["drive"],
            "tiktok_khach": not tiktok_khach_dung()}


# ---------------------------------------------------------------- số bài theo máy (fen 15/11 10h53 "thêm 1 tab để quản lý số lượng
# bài đăng của từng máy", chọn "Thống kê + chỉ tiêu"): trang 📊 Số bài theo máy đếm bài của máy shop + từng máy dùng chung theo ngày,
# chỉ tiêu bài đăng / ngày mỗi máy lưu ở config "chi_tieu_may" {mã máy: số} (máy shop: "chu"). Chỉ máy shop xem (CHUNG_CAM).
def may_khoa(ten):
    """Khoá gộp máy theo tên ("t:<tên thường>"): 1 máy vào lại dùng chung (mã mới) vẫn là 1 dòng, chỉ tiêu không mất."""
    import unicodedata
    t = unicodedata.normalize("NFC", str(ten or "Máy khác")).replace("\u2019", "'").lower()
    return "t:" + re.sub(r"\s+", " ", t).strip()


def thong_ke_bai(ngay=62):
    """Bài của `ngay` ngày gần nhất, rút gọn: máy (khoá gộp theo tên, máy shop "chu"), kênh, trạng thái, lúc tạo, lúc xong,
    lúc đăng (giờ hẹn nếu Schedule). Kèm danh sách máy (đang dùng chung trước) và chỉ tiêu."""
    mo, out, ten = now() - ngay * 86400, [], {}
    for k, v in (CFG.get("chung_may") or {}).items():
        if isinstance(v, dict):
            ten.setdefault(may_khoa(v.get("ten")), {"ten": v.get("ten") or "Máy khác", "con": True})
    for jid in (sorted(os.listdir(JOBS), reverse=True) if os.path.isdir(JOBS) else []):
        try:
            t0 = time.mktime(time.strptime(jid[:15], "%Y%m%d-%H%M%S"))
        except ValueError:
            continue
        if t0 < mo - 30 * 86400:       # thư mục bài xếp theo ngày tạo: cũ hơn nhiều thì dừng (bài làm lâu rồi mới đăng vẫn tính 30 ngày)
            break
        j = job_nho(jid)
        if not j or j.get("loai") in VIEC_AN or j.get("an"):
            continue
        dd, kh, lr = j.get("da_dang") or {}, j.get("khach") or {}, (j.get("runs") or [{}])[-1]
        mk = may_khoa(kh.get("ten")) if kh.get("id") else "chu"
        r = {"id": jid, "may": mk, "kenh": j.get("kenh") or "", "st": j.get("status") or "",
             "tao": j.get("created") or t0, "xong": lr.get("ended") if j.get("status") == "xong" else None,
             "dang": (dd.get("lich") or dd.get("t")) if dd else None}
        if max(r["tao"] or 0, r["xong"] or 0, r["dang"] or 0) >= mo or r["st"] in ("dang-chay", "hen", "moi"):
            out.append(r)
            if mk != "chu":
                ten.setdefault(mk, {"ten": kh.get("ten") or "Máy khác", "con": False})
    ds = sorted(ten.items(), key=lambda kv: (not kv[1]["con"], kv[1]["ten"].lower()))
    return {"bai": out, "may": [{"id": "chu", "ten": "Máy shop", "con": True}] + [dict(v, id=k) for k, v in ds],
            "chi_tieu": {str(k): int(v) for k, v in (CFG.get("chi_tieu_may") or {}).items() if str(v).isdigit()}, "luc": now(),
            **may_tg_ds()}


def may_tg_ds():
    """Máy ↔ Telegram (fen 15/11 11h30): {"tg": {khoá máy: mã người}, "nguoi": [người chọn được], "tg_noi", "tg_nhom"}.
    Máy dùng chung gộp theo tên như bảng Số bài (các mã của cùng 1 tên gán cùng người)."""
    tg = {"chu": str(CFG.get("tg_may_chu") or "")} if CFG.get("tg_may_chu") else {}
    for k, v in (CFG.get("chung_may") or {}).items():
        if isinstance(v, dict) and v.get("tg"):
            tg.setdefault(may_khoa(v.get("ten")), str(v["tg"]))
    return {"tg": tg, "nguoi": chung_nguoi() if tgl_noi() else [], "tg_noi": bool(tgl_noi()), "tg_nhom": bool(tgl_nhom())}


def may_tg_cai(data):
    """{"may": "chu" | khoá máy, "nguoi": mã người Telegram | "" (bỏ gán)}."""
    may, uid = str(data.get("may") or ""), str(data.get("nguoi") or "")
    if uid and uid not in {str(x["id"]) for x in chung_nguoi()}:
        raise ValueError("Người này chưa bấm Start bot (chưa nhận được tin riêng)")
    if may == "chu":
        save_cfg_keys({"tg_may_chu": int(uid) if uid.lstrip("-").isdigit() else None})
        return thong_ke_bai()
    ds, co = dict(CFG.get("chung_may") or {}), False
    for k, v in ds.items():
        if isinstance(v, dict) and may_khoa(v.get("ten")) == may:
            ds[k], co = dict(v, tg=int(uid) if uid.lstrip("-").isdigit() else None), True
    if not co:
        raise ValueError("Máy này không còn trong dùng chung (đã bỏ), không gán Telegram được")
    save_cfg_keys({"chung_may": ds})
    return thong_ke_bai()


def chi_tieu_cai(data):
    """{"may": khoá máy ("chu" / may_khoa), "so": bài/ngày (0 = bỏ chỉ tiêu)}."""
    may, so = str(data.get("may") or ""), data.get("so")
    if not re.fullmatch(r"chu|t:.{1,80}", may):
        raise ValueError("Mã máy không đúng")
    try:
        so = max(0, min(200, int(so or 0)))
    except (TypeError, ValueError):
        raise ValueError("Chỉ tiêu phải là số bài")
    ct = dict(CFG.get("chi_tieu_may") or {})
    if so:
        ct[may] = so
    else:
        ct.pop(may, None)
    save_cfg_keys({"chi_tieu_may": ct})
    return thong_ke_bai()


def chung_xem_may(mid):
    """fen 13/11 15h03 "bấm vô chỗ máy Quân thấy Quân đang làm gì": máy shop xem 1 máy dùng chung: lần dùng gần nhất,
    bản nháp đang viết (nhap-<máy>.json), bài đang làm / gần đây của máy đó. Chỉ cổng app gốc (máy khách bị chặn ở CHUNG_CAM)."""
    v = (CFG.get("chung_may") or {}).get(str(mid))
    if not isinstance(v, dict):
        raise ValueError("Không thấy máy này (có thể đã bị bỏ khỏi dùng chung)")
    nh = nhap_doc("nhap-%s.json" % mid)
    nhap = []
    for x in nh["ds"]:
        bf, cd, ten = str(x.get("brief") or "").strip(), str(x.get("chude") or "").strip(), str(x.get("ten") or "").strip()
        if not (bf or cd or ten):
            continue
        nhap.append({"id": x.get("id"), "kenh": x.get("kenh"), "chude": short(cd, 160), "ten": short(ten, 80), "brief": bf[:500],
                     "t": x.get("t"), "dang_viet": bool(x.get("briefJob") or x.get("chatJob")), "cur": bool(x.get("id")) and x.get("id") == nh.get("cur")})
    nhap.sort(key=lambda x: (not x["cur"], -(x.get("t") or 0)))
    bai = [j for j in list_jobs() if (j.get("khach") or {}).get("id") == str(mid)]
    return {"id": str(mid), "ten": v.get("ten") or "Máy khác", "vao": v.get("t"), "lan": CHUNG["lan"].get(str(mid)), "nhap": nhap[:5], "bai": bai[:12]}


def chung_cai(data=None):
    """GET/POST /api/chung (chỉ cổng app gốc): {bat: true|false}, {ma_moi: true}, {bo: <mã máy>}, {cap_nhat: true}."""
    import secrets
    data = data or {}
    if data.get("cap_nhat"):
        # fen 13/11 20h26 "app con không cần bấm update, mình cho nút chủ động bấm update luôn": máy con đang mở app thấy số này
        # tăng thì tự tải bản giao diện mới (đang dở tay: ảnh chưa gửi, đang gõ, thì tải ngay khi rảnh), không phải bấm Cập nhật
        CHUNG["ep_ui"] = now()
        log("dung chung: day cap nhat giao dien cho may con (ban %s)" % ui_ban())
        return chung_tt()
    if "tiktok_khach" in data:          # fen 11/12: cho / tạm dừng Đăng TikTok (web) trên máy dùng chung
        tat = not data["tiktok_khach"]
        save_cfg_keys({"tiktok_khach_tat": tat})
        CFG["tiktok_khach_tat"] = tat
        if tat:
            with LOCK:
                CHUNG_VE.clear()
        log("dung chung: dang tiktok may con %s" % ("TAM DUNG" if tat else "bat lai"))
    if isinstance(data.get("tg"), dict) and data["tg"].get("may"):     # gán Telegram nhận bài riêng cho 1 máy
        ds = dict(CFG.get("chung_may") or {})
        mid, uid = str(data["tg"]["may"]), data["tg"].get("nguoi")
        if mid in ds:
            ok_ds = {str(x["id"]) for x in chung_nguoi()}
            ds[mid] = dict(ds[mid], tg=int(uid) if uid and str(uid) in ok_ds else None)
            save_cfg_keys({"chung_may": ds})
    if isinstance(data.get("full"), dict) and data["full"].get("may"):    # fen 11/12: 👑 Toàn quyền như máy shop cho 1 máy
        ds = dict(CFG.get("chung_may") or {})
        mid = str(data["full"]["may"])
        if mid in ds and isinstance(ds[mid], dict):
            bat = bool(data["full"].get("bat"))
            ds[mid] = dict(ds[mid], full=bat)
            if not bat:
                ds[mid].pop("full", None)
            save_cfg_keys({"chung_may": ds})
            CHUNG_TM.pop("*", None)
            log("dung chung: may %s %s toan quyen" % (ds[mid].get("ten") or mid, "BAT" if bat else "tat"))
    if data.get("bo"):
        ds = dict(CFG.get("chung_may") or {})
        m = ds.pop(str(data["bo"]), None)
        if m is not None:
            save_cfg_keys({"chung_may": ds})
            log("dung chung: bo may %s" % data["bo"])
    if "bat" in data:
        if data["bat"]:
            save_cfg_keys({"chung_bat": True})
            CHUNG["loi"] = ""
            threading.Thread(target=chung_khoi, daemon=True).start()
        else:
            save_cfg_keys({"chung_bat": False})
            chung_tat()
    if CFG.get("chung_bat") and (data.get("ma_moi") or (data.get("bat") and not (CFG.get("chung_may") or {}))):
        CHUNG["ma"], CHUNG["ma_luc"], CHUNG["sai"] = "%06d" % secrets.randbelow(10 ** 6), now(), 0
    return chung_tt()


def chung_vao(data):
    """Cổng khách POST /api/chung/vao: {ma, ten} (mã 6 số fen đưa) → cấp mã thiết bị mới; {token} (app Mac mở trang kèm #vao=…)."""
    import hmac
    import secrets
    tok = str(data.get("token") or "")
    if tok:
        m = chung_may_tim(tok)
        if not m:
            raise ValueError("Máy này chưa vào hoặc đã bị fen bỏ khỏi dùng chung: nhập mã 6 số mới")
        return tok, m
    with CHUNG_KHOA:
        t = now()
        CHUNG["thu"] = [x for x in CHUNG["thu"] if t - x < 60]
        if len(CHUNG["thu"]) >= 20:
            raise ValueError("Thử quá nhiều lần, chờ 1 phút rồi nhập lại")
        CHUNG["thu"].append(t)
        ma = CHUNG["ma"] if CHUNG["ma"] and t - CHUNG["ma_luc"] < CHUNG_MA_HAN else ""
        so = re.sub(r"\D", "", str(data.get("ma") or ""))[:6]
        if not ma:
            raise ValueError("Mã hết hạn hoặc chưa có: nhờ fen bấm 💻 Máy khác > Mã mới trên máy shop")
        if not hmac.compare_digest(so, ma):
            CHUNG["sai"] += 1
            if CHUNG["sai"] >= 10:
                CHUNG["ma"], CHUNG["sai"] = "", 0
                log("dung chung: sai ma 10 lan, huy ma")
            raise ValueError("Sai mã")
        CHUNG["ma"], CHUNG["sai"] = "", 0          # mã dùng 1 lần
    ten = re.sub(r"[\x00-\x1f<>\"'`]", "", str(data.get("ten") or "")).strip()[:40] or "Máy khác"
    tok = secrets.token_urlsafe(32)
    mid = "m" + uuid.uuid4().hex[:8]
    ds = dict(CFG.get("chung_may") or {})
    ds[mid] = {"ten": ten, "h": _chung_bam(tok), "t": now()}
    save_cfg_keys({"chung_may": ds})
    log("dung chung: them may %s" % mid)
    if tgl_noi():
        try:
            tgl_gui("💻 Máy mới vào dùng chung app: %s. Không phải máy của mình thì vào app > 💻 Máy khác > Bỏ." % ten)
        except Exception:
            pass
    return tok, {"id": mid, "ten": ten}


def _cf_tai():
    """Tải cloudflared bản mới nhất từ GitHub của Cloudflare; kiểm mã kiểm (sha256 GitHub ghi) + chữ ký Cloudflare (Windows / Mac)."""
    import hashlib
    import platform
    if IS_WIN:
        ten = "cloudflared-windows-amd64.exe"
    elif IS_MAC:
        ten = "cloudflared-darwin-%s.tgz" % ("arm64" if platform.machine() == "arm64" else "amd64")
    else:
        raise ValueError("Máy này chưa hỗ trợ tự tải đường nối")
    CHUNG["dang"] = "Đang tải đường nối Cloudflare (khoảng 60 MB, lần đầu)…"
    req = urllib.request.Request(CF_GH, headers={"User-Agent": "PolyDungBai/1.0", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        rel = json.loads(r.read().decode("utf-8"))
    a = next((x for x in rel.get("assets") or [] if x.get("name") == ten), None)
    if not a:
        raise ValueError("Không thấy bản cloudflared cho máy này trên GitHub")
    dg = str(a.get("digest") or "")
    url = a.get("browser_download_url") or ""
    if not url.startswith("https://github.com/cloudflare/cloudflared/releases/download/"):
        raise ValueError("Link tải cloudflared lạ, không tải")
    os.makedirs(CHUNG_DIR, exist_ok=True)
    tam = os.path.join(CHUNG_DIR, ten + ".part")
    h = hashlib.sha256()
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "PolyDungBai/1.0"}), timeout=60) as r, open(tam, "wb") as f:
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            h.update(b)
            f.write(b)
    if dg.startswith("sha256:") and dg[7:].lower() != h.hexdigest():
        _cf_bo(tam)
        raise ValueError("File cloudflared tải về không khớp mã kiểm của GitHub, đã bỏ")
    if IS_MAC:
        import tarfile
        with tarfile.open(tam) as tf:
            m = next((x for x in tf.getmembers() if x.isfile() and os.path.basename(x.name) == "cloudflared"), None)
            if not m:
                raise ValueError("Gói cloudflared không có file chạy")
            src = tf.extractfile(m)
            exe_tam = os.path.join(CHUNG_DIR, "cloudflared.part2")
            with open(exe_tam, "wb") as f:
                shutil.copyfileobj(src, f)
        _cf_bo(tam)
        os.chmod(exe_tam, 0o755)
        tam = exe_tam
    ok, ly_do = _cf_ky(tam, bool(dg.startswith("sha256:")))
    if not ok:
        _cf_bo(tam)
        raise ValueError("cloudflared tải về không có chữ ký của Cloudflare (%s), đã bỏ" % ly_do)
    os.replace(tam, cf_exe())
    log("dung chung: da tai cloudflared %s" % rel.get("tag_name"))


def _cf_bo(p):
    """Không xoá hẳn: dời file hỏng vào _to_delete."""
    try:
        d = os.path.join(APP, "_to_delete", "cloudflared")
        os.makedirs(d, exist_ok=True)
        shutil.move(p, os.path.join(d, time.strftime("%Y%m%d-%H%M%S-") + os.path.basename(p)))
    except Exception:
        pass


def _cf_ky(p, co_ma_kiem):
    if IS_WIN:
        ps = "$s = Get-AuthenticodeSignature -LiteralPath $env:POLY_CF; $s.Status.ToString() + '|' + $(if ($s.SignerCertificate) { $s.SignerCertificate.Subject } else { '' })"
        try:
            r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], env=dict(os.environ, POLY_CF=p),
                               capture_output=True, text=True, timeout=90, creationflags=CREATE_NO_WINDOW)
            out = (r.stdout or "").strip()
        except Exception as e:
            return False, "không kiểm được chữ ký: %s" % e
        st, _, ai = out.partition("|")
        if st == "Valid":
            return ("Cloudflare" in ai), ai[:80]
        if st == "NotSigned" and co_ma_kiem:     # bản không ký: chỉ nhận khi đã khớp mã kiểm sha256 GitHub ghi cho đúng file này
            return True, "không ký, khớp mã kiểm GitHub"
        return False, st or "không đọc được"
    if IS_MAC:
        r = subprocess.run(["codesign", "-dv", "--verbose=2", p], capture_output=True, text=True, timeout=60)
        return (r.returncode == 0 and "Cloudflare" in (r.stderr or "") + (r.stdout or "")), "codesign"
    return co_ma_kiem or bool(CFG.get("chung_cf")), "máy thử"


def _cf_luu():
    write_json(os.path.join(CHUNG_DIR, "cf.json"), {"pid": CHUNG["pid"], "t": CHUNG["pid_t"], "url": CHUNG["url"]})


def _cf_chay():
    """Bật cloudflared (đường nối tạm trycloudflare.com) trỏ vào cổng khách. App tắt / khởi động lại: cloudflared vẫn chạy,
    app mở lại thì nhận lại (giữ link cũ); chỉ khi cloudflared chết mới bật mới (link đổi, báo Remote Telegram)."""
    os.makedirs(CHUNG_DIR, exist_ok=True)
    cu = read_json(os.path.join(CHUNG_DIR, "cf.json"), {}) or {}
    if cu.get("pid") and cu.get("url") and pid_alive(cu["pid"], cu.get("t") or None):
        CHUNG.update(pid=cu["pid"], pid_t=cu.get("t") or 0, url=cu["url"], dang="", loi="")
        chung_link_drive()
        return
    if not os.path.isfile(cf_exe()):
        _cf_tai()
    CHUNG["dang"] = "Đang mở đường nối…"
    nk = os.path.join(CHUNG_DIR, "cf.log")
    with open(nk, "wb") as f:
        kw = {"creationflags": CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP} if IS_WIN else {"start_new_session": True}
        p = subprocess.Popen([cf_exe(), "tunnel", "--no-autoupdate", "--url", "http://127.0.0.1:%d" % _chung_cong()],
                             stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, cwd=CHUNG_DIR, **kw)
    t0 = now()
    CHUNG.update(pid=p.pid, pid_t=t0, url="")
    url = ""
    while now() - t0 < 45:
        time.sleep(1)
        m = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", read_text(nk))
        if m:
            url = m.group(0)
            break
        if p.poll() is not None:
            break
    if not url:
        kill_tree(p.pid)
        CHUNG.update(pid=0, pid_t=0)
        cuoi = " | ".join(l.strip() for l in read_text(nk).splitlines()[-4:])[-300:]
        raise ValueError("Không mở được đường nối Cloudflare (mạng chặn hoặc Cloudflare bận). %s" % cuoi)
    if not CFG.get("chung_bat"):          # fen tắt lúc đang mở
        kill_tree(p.pid)
        CHUNG.update(pid=0, pid_t=0, url="", dang="")
        return
    CHUNG.update(url=url, dang="", loi="", rot=0, kiem=now())
    _cf_luu()
    log("dung chung: duong noi moi")
    chung_link_drive()
    if cu.get("url") != url and tgl_noi():
        try:
            tgl_gui("🔗 Link app dùng chung đổi: %s\nMáy Mac mở app Poly Dựng Bài (dùng chung), app hỏi link thì dán link này." % url)
        except Exception:
            pass


# ---- Link cố định cho máy dùng chung (fen 15/11 11h23 chọn "Link cố định cho máy kia" + "Bật chia sẻ file link"): máy shop khởi động
# lại là đường nối Cloudflare tạm đổi link, máy kia (Phú) hỏng ("Không mở được link cũ"). Máy shop ghi link hiện tại vào file
# poly-link.json trong thư mục Drive "POLY Kho Theme" (Drive for Desktop; file fen chia sẻ "ai có link xem được", mã file cố định
# CHUNG_LINK_DRIVE ghi sẵn trong app Mac / Windows dùng chung). App máy kia mở link cũ không được thì tải file đó lấy link mới.
# Chỉ ghi đè file có sẵn (ghi đè tại chỗ Drive giữ mã file); chưa thấy file (Drive chưa tải về) thì 5 phút sau thử lại, không tạo mới
# (tạo mới là file khác mã, máy kia không đọc được).
CHUNG_LINK_TEN = "poly-link.json"
CHUNG_LINK_DRIVE = "https://drive.usercontent.google.com/download?id=11X_oAOULhg6vYOgwF8B1KIdAt8kGzFC1&export=download&confirm=t"


def chung_link_drive():
    url = CHUNG.get("url") or ""
    CHUNG["drive_t"] = now()
    if not CFG.get("kho_chung_chu") or not re.fullmatch(r"https://[a-z0-9-]+\.trycloudflare\.com", url):
        return
    try:
        d = kho_chung_dir()
        f = os.path.join(d, CHUNG_LINK_TEN) if d else ""
        if not f or not os.path.isfile(f):
            if CHUNG.get("drive") != "chua-co":
                log("dung chung: chua thay %s trong thu muc Drive, chua ghi link" % CHUNG_LINK_TEN)
            CHUNG["drive"] = "chua-co"
            return
        if (read_json(f, {}) or {}).get("chung_url") == url:
            CHUNG["drive"] = "ok"
            return
        with open(f, "w", encoding="utf-8") as fh:
            json.dump({"chung_url": url, "t": int(now()), "ghi": "Link app Poly Dung Bai (dung chung) cua may shop. App may shop tu ghi lai khi link doi."}, fh)
        CHUNG["drive"] = "ok"
        log("dung chung: ghi link moi len Drive (%s)" % CHUNG_LINK_TEN)
    except Exception as e:
        CHUNG["drive"] = "loi"
        log("dung chung: ghi link Drive loi: %s" % e)


def chung_srv():
    """Cổng khách (127.0.0.1, cổng app + 1): chỉ cloudflared trên máy này nối vào."""
    if CHUNG["srv"]:
        return
    s = Srv(("127.0.0.1", _chung_cong()), HK)
    s.daemon_threads = True
    CHUNG["srv"] = s
    threading.Thread(target=s.serve_forever, daemon=True).start()
    log("dung chung: mo cong khach %d" % _chung_cong())


def chung_khoi():
    with CHUNG_KHOA:
        if not CFG.get("chung_bat"):
            return
        CHUNG["khoi"] = now()
        try:
            chung_srv()
            if not _cf_song():
                _cf_chay()
            if not CFG.get("chung_bat"):
                chung_tat()
        except Exception as e:
            CHUNG["loi"], CHUNG["dang"] = str(e) if isinstance(e, ValueError) else "Lỗi: %s" % e, ""
            log("dung chung loi: %s" % e)


def chung_tat():
    # không chờ khoá: lượt bật có thể đang tải cloudflared vài phút; lượt đó tự thấy chung_bat tắt rồi dừng
    if CHUNG["pid"]:
        kill_tree(CHUNG["pid"])
    CHUNG.update(pid=0, pid_t=0, url="", dang="", loi="", ma="")
    try:
        _cf_luu()
    except Exception:
        pass
    s, CHUNG["srv"] = CHUNG["srv"], None
    if s:
        threading.Thread(target=lambda: (s.shutdown(), s.server_close()), daemon=True).start()
    log("dung chung: tat")


def chung_canh():
    """Luồng lich() 15 giây/lần: đang bật mà cloudflared chết thì bật lại (chờ 60 giây giữa 2 lần thử);
    10 phút/lần thử mở link từ ngoài vào, rớt 3 lần liền thì bật đường nối mới."""
    if not CFG.get("chung_bat") or CHUNG_KHOA.locked():
        return
    if not _cf_song() or not CHUNG["srv"]:
        if now() - CHUNG["khoi"] > 60:
            threading.Thread(target=chung_khoi, daemon=True).start()
        return
    if CHUNG["url"] and now() - CHUNG["drive_t"] > 300:      # Drive mở chậm sau khởi động / file vừa tải về: thử ghi lại
        chung_link_drive()
    if CHUNG["url"] and now() - CHUNG["kiem"] > 600:
        CHUNG["kiem"] = now()
        try:
            with urllib.request.urlopen(urllib.request.Request(CHUNG["url"] + "/api/ping", headers={"User-Agent": "PolyDungBai/1.0"}), timeout=20) as r:
                ok = r.status == 200
        except Exception:
            ok = False
        CHUNG["rot"] = 0 if ok else CHUNG["rot"] + 1
        if CHUNG["rot"] >= 3:
            log("dung chung: link khong vao duoc 3 lan, mo duong noi moi")
            with CHUNG_KHOA:
                kill_tree(CHUNG["pid"])
                CHUNG.update(pid=0, pid_t=0, rot=0)
            threading.Thread(target=chung_khoi, daemon=True).start()


# fen 12/11 20h28 "check lại các phần không dùng tới xóa đi": file chạy 1 lần còn sót trên máy shop -> _to_delete/don-12-11
# (không xoá hẳn). Chạy lúc mở app, không có file thì thôi.
DON_THUA = ("don-thua-28-10.bat", "don-thua-28-10.log", "tao-icon.bat", "tao-icon.ps1", "tao-icon.log",
            "dev/thu-co-moi.bat", "dev/thu-co-moi.log", "dev/fake_claude.py")


def don_file_thua():
    d = os.path.join(APP, "_to_delete", "don-12-11")
    for f in DON_THUA:
        p = os.path.join(APP, *f.split("/"))
        if os.path.isfile(p):
            try:
                os.makedirs(d, exist_ok=True)
                shutil.move(p, os.path.join(d, f.replace("/", "_")))
                log("don file thua: %s -> _to_delete/don-12-11" % f)
            except Exception as e:
                log("don file thua %s loi: %s" % (f, e))


# ---------- Đăng TikTok (web) trên máy khác (fen 14/11 18h07 "cho máy phú có chức năng này và file extion": máy Phú = Mac dùng chung)
# Máy khác bấm Đăng TikTok -> app cấp 1 vé (12 giờ, chỉ cho 1 bài của máy đó) -> trang app báo vé cho tiện ích Poly TikTok (bản 0.11+,
# cài trong cửa sổ Chrome của app dùng chung) -> trang app mở TikTok Studio ngay trên máy đó (?poly=<mã bài>, không kèm vé hay link app).
# Tiện ích gọi về đường nối Cloudflare kèm header X-Poly-Ve: chỉ đọc bài đó (slide + caption), báo nhạc / đã đăng của bài đó, soi trang.
CHUNG_VE = {}
CHUNG_VE_HAN = 12 * 3600
TIEN_ICH_DIR = os.path.join(APP, "tiktok-ext")


# fen 11/12 16h28 "tạm dừng chức năng đăng tiktok tự động ở máy con": máy dùng chung không lấy được vé Đăng TikTok (web), vé đang có hết
# hiệu lực, nút trên máy con mờ + báo; máy shop vẫn đăng như cũ; Gửi Telegram vẫn dùng được. Bật lại ở ⇄ Dùng chung (máy shop).
TIKTOK_KHACH_DUNG = "Fen đang tạm dừng Đăng TikTok trên máy dùng chung. Bài vẫn bấm 📩 Gửi Telegram để đăng bằng điện thoại được."


def tiktok_khach_dung():
    return bool(CFG.get("tiktok_khach_tat"))


def tiktok_ve(jid, may):
    """Vé cho tiện ích trên máy khác đọc bài jid của máy may (bấm đúp trong 5 giây dùng lại vé vừa cấp)."""
    import secrets
    full = chung_full((may or {}).get("id"))
    if tiktok_khach_dung() and not full:
        raise ValueError(TIKTOK_KHACH_DUNG)
    job = load_job(jid)
    if not job or (not full and (job.get("khach") or {}).get("id") != (may or {}).get("id")):
        raise ValueError("Không thấy bài (bài của máy khác)")
    if not list_slides(job.get("thu_muc_bai")):
        raise ValueError("Bài chưa có slide")
    if not tach_caption(read_caption(job))[0]:
        raise ValueError("Bài chưa có caption: bấm ✍ Viết caption (hoặc gõ caption) rồi bấm lại")
    goc = CFG.get("tiktok_upload") or TIKTOK_LINK
    with LOCK:
        for k in [k for k, v in CHUNG_VE.items() if now() - v["t"] > CHUNG_VE_HAN]:
            CHUNG_VE.pop(k, None)
        ve = next((k for k, v in CHUNG_VE.items() if v["jid"] == jid and v["may"] == may["id"] and now() - v["t"] < 5), None)
        if not ve:
            ve = secrets.token_urlsafe(24)
            CHUNG_VE[ve] = {"jid": jid, "may": may["id"], "t": now()}
            _ghi_da_gui(jid, {"t": now(), "kieu": "tiktok", "may": may.get("ten") or ""})
    return {"ok": True, "url": goc + ("&" if "?" in goc else "?") + "poly=" + jid, "ve": ve, "ban": tien_ich_ban()}


def tiktok_ve_tim(ve):
    v = CHUNG_VE.get(ve or "")
    if not v or now() - v["t"] > CHUNG_VE_HAN:
        return None
    m = (CFG.get("chung_may") or {}).get(v["may"])
    if not isinstance(m, dict):          # máy đã bị fen bỏ khỏi dùng chung
        return None
    return dict(v, ten=m.get("ten") or "Máy khác")


def tien_ich_ban():
    return (read_json(os.path.join(TIEN_ICH_DIR, "manifest.json"), {}) or {}).get("version") or ""


def tien_ich_zip():
    """File tiện ích Poly TikTok (giải nén ra thư mục poly-tiktok, Chrome > Tiện ích > Tải tiện ích đã giải nén)."""
    import zipfile
    ra = io.BytesIO()
    with zipfile.ZipFile(ra, "w", zipfile.ZIP_DEFLATED) as z:
        for fn in sorted(os.listdir(TIEN_ICH_DIR)):
            fp = os.path.join(TIEN_ICH_DIR, fn)
            if os.path.isfile(fp) and fn.endswith((".json", ".js")):
                z.write(fp, "poly-tiktok/" + fn)
    return ra.getvalue(), "Poly-TikTok-tien-ich-%s.zip" % tien_ich_ban()


def chung_zip(jid):
    """Khách tải về: slide-NN.png + caption.txt (dòng 1 caption, dòng 2 câu ghim)."""
    import io
    import zipfile
    job = load_job(jid)
    if not job:
        raise ValueError("Không thấy bài")
    sl = list_slides(job.get("thu_muc_bai"))
    if not sl:
        raise ValueError("Bài chưa có slide")
    cap, ghim = tach_caption(read_caption(job))
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_STORED) as z:
        for x in sl:
            z.write(x["path"], "slide-%02d.png" % x["n"])
        z.writestr("caption.txt", "﻿" + (cap or "") + ("\r\n\r\nCâu ghim:\r\n" + ghim if ghim else ""))
    ten = re.sub(r"[^\w-]+", "-", _bo_dau(ten_hien(job)[0] or jid)).strip("-")[:50] or jid
    return b.getvalue(), ten + ".zip"


# ---------------------------------------------------------------- 📱 Ảnh story / reel (fen 15/11 12h36 "thay ô này thành ô chức năng làm
# ảnh story reel", chọn "Từ bài đã làm"): từ slide 3:4 của bài làm ảnh dọc 9:16 (1080×1920) cho Story / Reel: slide thu vừa vùng giữa,
# chừa trên 250px / dưới 340px (chỗ chữ, nút của TikTok / Facebook / Instagram), nền phẳng màu viền slide (hoặc nền mờ của chính slide).
# Làm bằng Pillow trên máy shop (vài giây, không tốn Claude). Ảnh ở "<thư mục bài>/story/story-NN.jpg"; ảnh cũ không dùng nữa dời _cu/.
STORY_W, STORY_H, STORY_TREN, STORY_DUOI = 1080, 1920, 250, 340


def story_ds(job):
    f = (job or {}).get("thu_muc_bai")
    d = os.path.join(f, "story") if f else ""
    out = []
    for fn in (os.listdir(d) if d and os.path.isdir(d) else []):
        m = re.fullmatch(r"story-0*(\d+)\.jpg", fn, re.I)
        if m:
            fp = os.path.join(d, fn)
            out.append({"n": int(m.group(1)), "name": fn, "path": fp, "mt": os.path.getmtime(fp)})
    out.sort(key=lambda x: x["n"])
    return out


def story_ra(job):
    return {"story": [{"n": x["n"], "name": x["name"], "url": "/file?p=" + quote(x["path"]) + "&t=%d" % x["mt"]} for x in story_ds(job)],
            "slides": len(list_slides(job.get("thu_muc_bai"))), "nen": job.get("story_nen") or "mau"}


def story_lam(jid, data):
    try:
        from PIL import Image, ImageFilter
    except ImportError:
        raise ValueError("Máy này chưa có Pillow (thư viện ảnh của Python) nên chưa làm được ảnh story")
    job = load_job(jid)
    if not job:
        raise ValueError("Không thấy bài")
    sl = list_slides(job.get("thu_muc_bai"))
    if not sl:
        raise ValueError("Bài chưa có slide")
    chon = {int(x) for x in (data.get("slides") or []) if str(x).isdigit()}
    sl = [x for x in sl if not chon or x["n"] in chon]
    nen = "mo" if data.get("nen") == "mo" else "mau"
    d = os.path.join(job["thu_muc_bai"], "story")
    os.makedirs(d, exist_ok=True)
    giu = set()
    for x in sl:
        with Image.open(x["path"]) as im0:
            im = im0.convert("RGB")
        w, h = im.size
        k = min(STORY_W / w, (STORY_H - STORY_TREN - STORY_DUOI) / h)
        nw, nh = max(1, round(w * k)), max(1, round(h * k))
        if nen == "mo":
            k2 = max(STORY_W / w, STORY_H / h)
            bg = im.resize((max(STORY_W, round(w * k2)), max(STORY_H, round(h * k2))))
            l, t = (bg.width - STORY_W) // 2, (bg.height - STORY_H) // 2
            bg = bg.crop((l, t, l + STORY_W, t + STORY_H)).filter(ImageFilter.GaussianBlur(40))
            bg = Image.blend(bg, Image.new("RGB", bg.size, (0, 0, 0)), 0.35)
        else:
            nho = im.resize((24, 32))
            px = [nho.getpixel((i, j)) for i in range(24) for j in range(32) if i in (0, 23) or j in (0, 31)]
            bg = Image.new("RGB", (STORY_W, STORY_H), tuple(sum(c[i] for c in px) // len(px) for i in range(3)))
        bg.paste(im.resize((nw, nh), Image.LANCZOS), ((STORY_W - nw) // 2, STORY_TREN + (STORY_H - STORY_TREN - STORY_DUOI - nh) // 2))
        ten = "story-%02d.jpg" % x["n"]
        bg.save(os.path.join(d, ten), "JPEG", quality=92, optimize=True)
        giu.add(ten)
    if not chon:      # làm cả bài: ảnh story cũ của slide không còn thì dời vào _cu (không xoá)
        for x in story_ds(job):
            if x["name"] not in giu:
                os.makedirs(os.path.join(d, "_cu"), exist_ok=True)
                shutil.move(x["path"], os.path.join(d, "_cu", "%d-%s" % (int(now()), x["name"])))
    with LOCK:
        j = load_job(jid)
        if j:
            j["story_nen"] = nen
            save_job(j)
            job = j
    log("story %s: %d anh (nen %s)" % (jid, len(sl), nen))
    return story_ra(job)


def story_zip(jid):
    import zipfile
    job = load_job(jid)
    if not job:
        raise ValueError("Không thấy bài")
    ds = story_ds(job)
    if not ds:
        raise ValueError("Bài chưa có ảnh story: bấm Làm ảnh story trước")
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_STORED) as z:
        for x in ds:
            z.write(x["path"], x["name"])
    ten = re.sub(r"[^\w-]+", "-", _bo_dau(ten_hien(job)[0] or jid)).strip("-")[:50] or jid
    return b.getvalue(), ten + "-story.zip"


def story_tg(jid):
    """Gửi ảnh story của bài vào Telegram (cùng nơi nhận như nút Gửi Telegram), dạng album ảnh, không kèm chữ."""
    job = load_job(jid)
    if not job:
        raise ValueError("Không thấy bài")
    ng = tg_nguoi_cua(job)
    if job.get("khach") and not ng:
        raise ValueError("Máy %s chưa gán Telegram nhận bài (máy shop: 📊 Số bài → Máy ↔ Telegram)" % ((job.get("khach") or {}).get("ten") or "này"))
    if not (CFG.get("telegram_token") and (ng or CFG.get("telegram_chat"))):
        raise ValueError("CAI_TELEGRAM")
    ds = story_ds(job)
    if not ds:
        raise ValueError("Bài chưa có ảnh story: bấm Làm ảnh story trước")
    chat = ng["id"] if ng else CFG["telegram_chat"]
    i = 0
    for c in chia_nhom(len(ds)):
        nhom = ds[i:i + c]
        i += c
        if len(nhom) == 1:
            with open(nhom[0]["path"], "rb") as f:
                tg_call("sendPhoto", {"chat_id": chat}, {"photo": (nhom[0]["name"], f.read())}, timeout=300)
        else:
            media, files = [], {}
            for k, x in enumerate(nhom):
                with open(x["path"], "rb") as f:
                    files["f%d" % k] = (x["name"], f.read())
                media.append({"type": "photo", "media": "attach://f%d" % k})
            tg_call("sendMediaGroup", {"chat_id": chat, "media": json.dumps(media)}, files, timeout=300)
    tg_call("sendMessage", {"chat_id": chat, "text": "📱 Ảnh story / reel: %s (%d ảnh 9:16)" % (ten_hien(job)[0], len(ds))}, timeout=30)
    _ghi_da_gui(jid, {"t": now(), "kieu": "story-tg", "n": len(ds)})
    return {"ok": True, "n": len(ds)}


# ---------------------------------------------------------------- 📱 Thư viện mẫu story (fen 15/11 13h07 "phần này cho thư viện template tạo
# riêng, để gắn ảnh vô chạy, cho điền text"; chọn "App tự vẽ, mẫu có sẵn" + "Có: ảnh nền + chọn bố cục"): mẫu = nền (màu / ảnh) + các ô
# (ảnh, chữ, hình trang trí). Fen chọn mẫu, gắn ảnh, điền chữ → app vẽ bằng Pillow ảnh 1080×1920 (vài giây, không tốn Claude).
# Mẫu có sẵn ở STORY_MAU_SAN; mẫu fen thêm (ảnh nền 9:16 + bố cục STORY_BO_CUC) ở story-mau/<id>/mau.json + nen.jpg.
# Ảnh làm ra: máy shop "<thư mục làm việc>/Story/<năm-tháng>/", máy dùng chung "story-mau/_khach/<máy>/" (không lẫn).
# Chữ: Be Vietnam Pro 500 / 700 / 800 (story-mau/fonts). Vùng chữ / ảnh nằm trong khoảng y 250–1580 (chừa chỗ chữ, nút của app).
STORY_MAU_DIR = os.path.join(APP, "story-mau")
STORY_FONT = {500: "BeVietnamPro-500.ttf", 700: "BeVietnamPro-700.ttf", 800: "BeVietnamPro-800.ttf"}
# 🔤 thư viện chữ (fen 15/11 14h18 "cho thư viện chữ đẹp đi, font phù hợp nhiều mùa, chủ đề"): font Google (OFL, có tiếng Việt),
# trình duyệt dùng ui/fonts/tv/<khoá>-latin|vietnamese.woff2 (family 'tv-<khoá>'), Pillow dùng story-mau/fonts/tv-<khoá>.ttf (ghép 2 phần)
STORY_FONT_TV = ("montserrat", "lexend", "anton", "oswald", "bungee", "paytone", "playfair", "lobster", "charm", "dancing", "pacifico",
                 "baloo", "pangolin", "patrick", "alfa", "spartan", "nghieng")
_SM_FONT = {}


def _sm_font(nang, co, ff=None):
    k = (nang, co, ff)
    if k not in _SM_FONT:
        from PIL import ImageFont
        f = os.path.join(STORY_MAU_DIR, "fonts", ("tv-%s.ttf" % ff) if ff in STORY_FONT_TV else (STORY_FONT.get(nang) or STORY_FONT[700]))
        cands = [f] + ([os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts", "segoeuib.ttf")] if IS_WIN else []) + \
            ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
        for c in cands:
            if os.path.isfile(c):
                _SM_FONT[k] = ImageFont.truetype(c, co)
                break
        else:
            _SM_FONT[k] = ImageFont.load_default(co)
    return _SM_FONT[k]


def _sm_c(o, nhan, mac, x, y, w, h, co, nang=800, mau="#ffffff", **k):
    return dict({"k": o, "loai": "chu", "nhan": nhan, "mac": mac, "x": x, "y": y, "w": w, "h": h, "co": co, "font": nang, "mau": mau}, **k)


def _sm_a(o, nhan, x, y, w, h, **k):
    return dict({"k": o, "loai": "anh", "nhan": nhan, "x": x, "y": y, "w": w, "h": h}, **k)


STORY_MAU_SAN = [
    {"id": "may-moi-ve", "ten": "Máy mới về", "nen": "#0f2a1d", "o": [
        {"loai": "tron", "x": 960, "y": 300, "r": 260, "mau": "#14402a"},
        _sm_c("nhan", "Nhãn", "MÁY MỚI VỀ", 90, 270, 900, 70, 36, 800, "#10251a", nen="#f5c542", bo=35, pad=26, om=True, dien=True),
        _sm_a("anh", "Ảnh máy", 90, 380, 900, 720, bo=32, the="#ffffff", pad=36),
        _sm_c("ten", "Tên máy", "iPad Air 5 64GB", 90, 1130, 900, 170, 80, 800, dong=2),
        _sm_c("mo_ta", "Mô tả", "Máy đẹp 99%, pin 90%, bảo hành 6 tháng", 90, 1305, 900, 110, 40, 500, "#bfe3cc", dong=2),
        _sm_c("gia", "Giá", "11.200.000đ", 90, 1440, 900, 104, 64, 800, "#10251a", nen="#f5c542", bo=22, pad=30, om=True)]},
    {"id": "gia-soc", "ten": "Giá sốc", "nen": "#a61e1e", "o": [
        {"loai": "hcn", "x": 0, "y": 250, "w": 1080, "h": 16, "mau": "#f5c542"},
        _sm_c("nhan", "Nhãn", "GIÁ SỐC HÔM NAY", 90, 300, 900, 120, 92, 800, "#ffffff", canh="giua", dien=True),
        _sm_a("anh", "Ảnh máy", 140, 450, 800, 640, bo=30, the="#ffffff", pad=30),
        _sm_c("ten", "Tên máy", "MacBook Air M2 13 inch", 90, 1120, 900, 140, 66, 800, canh="giua", dong=2),
        _sm_c("gia_cu", "Giá cũ (gạch)", "18.990.000đ", 90, 1270, 900, 70, 44, 500, "#f3c6c6", canh="giua", gach=True),
        _sm_c("gia", "Giá mới", "16.490.000đ", 190, 1350, 700, 130, 84, 800, "#7a0f0f", nen="#f5c542", bo=26, canh="giua", pad=34, om=True),
        _sm_c("ghi", "Ghi chú", "Chỉ 3 máy · Hết là thôi", 90, 1500, 900, 64, 36, 700, "#ffffff", canh="giua")]},
    {"id": "so-sanh", "ten": "So sánh 2 máy", "nen": "#13151c", "o": [
        _sm_c("tieu_de", "Câu hỏi", "Bạn chọn máy nào?", 90, 270, 900, 150, 80, 800, canh="giua", dong=2, dien=True),
        _sm_a("anh1", "Ảnh máy trái", 70, 470, 450, 600, bo=26, the="#ffffff", pad=24),
        _sm_a("anh2", "Ảnh máy phải", 560, 470, 450, 600, bo=26, the="#ffffff", pad=24),
        {"loai": "tron", "x": 540, "y": 770, "r": 64, "mau": "#f5c542"},
        _sm_c("vs", "Chữ giữa", "VS", 476, 730, 128, 80, 48, 800, "#13151c", canh="giua", co_dinh=True),
        _sm_c("ten1", "Tên máy trái", "iPad Air 5", 70, 1100, 450, 130, 52, 800, canh="giua", dong=2),
        _sm_c("ten2", "Tên máy phải", "iPad Gen 10", 560, 1100, 450, 130, 52, 800, canh="giua", dong=2),
        _sm_c("gia1", "Giá máy trái", "11.200.000đ", 70, 1240, 450, 70, 40, 700, "#f5c542", canh="giua"),
        _sm_c("gia2", "Giá máy phải", "8.490.000đ", 560, 1240, 450, 70, 40, 700, "#f5c542", canh="giua"),
        _sm_c("cuoi", "Dòng cuối", "Comment máy bạn chọn nhé", 90, 1420, 900, 80, 44, 700, "#c9ccd6", canh="giua", dien=True)]},
    {"id": "feedback", "ten": "Feedback khách", "nen": "#f3ede2", "o": [
        _sm_c("nhan", "Nhãn", "KHÁCH NÓI GÌ VỀ POLY", 90, 270, 900, 64, 36, 800, "#ffffff", nen="#1f6b46", bo=32, pad=26, om=True, dien=True),
        _sm_a("anh", "Ảnh khách / máy", 90, 380, 900, 700, bo=34, phu=True),
        _sm_c("ngoac", "Dấu ngoặc", "“", 90, 1030, 220, 300, 240, 800, "#1f6b46", co_dinh=True),
        _sm_c("loi", "Lời khách", "Chép đúng lời khách nhắn / bình luận", 90, 1200, 900, 230, 50, 700, "#1d2420", dong=4),
        _sm_c("ten", "Tên khách", "— Tên khách · máy đã mua", 90, 1450, 900, 64, 36, 500, "#5d6b62")]},
    {"id": "thong-bao", "ten": "Thông báo", "nen": "#101a33", "o": [
        {"loai": "hcn", "x": 90, "y": 270, "w": 120, "h": 12, "mau": "#f5c542"},
        _sm_c("nhan", "Nhãn", "THÔNG BÁO", 90, 300, 900, 70, 44, 800, "#f5c542", dien=True),
        _sm_c("tieu_de", "Tiêu đề", "Poly mở cửa xuyên Tết", 90, 390, 900, 330, 104, 800, dong=3),
        _sm_c("noi_dung", "Nội dung", "Từ 25 tháng Chạp đến mùng 6 Tết, mở cửa 9h–21h mỗi ngày. Ghé shop xem máy, nhận lì xì đầu năm.", 90, 760, 900, 480, 50, 500, "#c8d2ee", dong=7),
        _sm_a("anh", "Ảnh (không bắt buộc)", 90, 1270, 900, 290, bo=26, phu=True, bo_qua=True),
        _sm_c("cuoi", "Dòng cuối", "Poly Store · Hẹn gặp bạn tại shop", 90, 1270, 900, 60, 34, 500, "#8e9bc4", chi_khi_trong="anh", dien=True)]},
    {"id": "noel", "ten": "Noel", "nen": "#8e1b1f", "o": [
        {"loai": "tron", "x": 60, "y": 300, "r": 10, "mau": "#f7e3c6"}, {"loai": "tron", "x": 1020, "y": 270, "r": 7, "mau": "#f7e3c6"},
        {"loai": "tron", "x": 100, "y": 660, "r": 8, "mau": "#f7e3c6"}, {"loai": "tron", "x": 990, "y": 600, "r": 11, "mau": "#f7e3c6"},
        {"loai": "tron", "x": 60, "y": 1080, "r": 7, "mau": "#f7e3c6"}, {"loai": "tron", "x": 1025, "y": 1020, "r": 9, "mau": "#f7e3c6"},
        {"loai": "tron", "x": 110, "y": 1470, "r": 6, "mau": "#f7e3c6"}, {"loai": "tron", "x": 975, "y": 1440, "r": 8, "mau": "#f7e3c6"},
        {"loai": "hcn", "x": 0, "y": 1560, "w": 1080, "h": 360, "mau": "#f7f2ea"},
        _sm_c("nhan", "Nhãn", "MERRY CHRISTMAS", 90, 280, 900, 80, 52, 800, "#f7e3c6", canh="giua", dien=True),
        _sm_c("tieu_de", "Tiêu đề", "Ưu đãi Giáng Sinh", 90, 370, 900, 130, 88, 800, "#ffffff", canh="giua", dien=True),
        _sm_a("anh", "Ảnh máy", 150, 530, 780, 640, bo=30, the="#ffffff", pad=30),
        _sm_c("ten", "Tên máy", "iPad Pro M1 11 inch", 90, 1200, 900, 110, 64, 800, canh="giua"),
        _sm_c("gia", "Giá", "13.990.000đ", 240, 1320, 600, 110, 64, 800, "#8e1b1f", nen="#ffffff", bo=24, canh="giua", pad=30, om=True),
        _sm_c("ghi", "Ghi chú", "Tặng kèm bút + ốp đến 25/12", 90, 1460, 900, 60, 36, 700, "#f7e3c6", canh="giua")]},
]
# 📘 Mẫu reel Facebook (fen 15/11 14h19 "clone theme reel facebook", chọn "Mẫu story kiểu reel Facebook"): bố cục chừa đúng vùng Facebook
# che (trên ~270px tên trang, dưới từ ~1250px chú thích + nút, phải ~140px nút thích / bình luận / chia sẻ) → "vung" để khung design vẽ vạch.
STORY_VUNG_FB = {"tren": 270, "duoi": 1250, "phai": 940, "ten": "Facebook Reels"}
STORY_MAU_SAN += [
    {"id": "fb-moi-ve", "ten": "Reel FB · Máy mới về", "nen": "#111111", "vung": STORY_VUNG_FB, "o": [
        _sm_a("anh", "Ảnh nền (máy)", 0, 0, 1080, 1920, phu=True),
        {"loai": "hcn", "x": 0, "y": 240, "w": 1080, "h": 330, "mau": "#000000a6"},
        _sm_c("nhan", "Nhãn", "MỚI VỀ", 60, 280, 500, 70, 40, 800, "#111111", nen="#ffd60a", om=True, pad=24, bo=10, dien=True),
        _sm_c("ten", "Tên máy", "iPad Air 5 M1 64GB", 60, 370, 860, 170, 74, 800, "#ffffff", dong=2, ff="montserrat"),
        _sm_c("gia", "Giá", "11.200.000đ", 60, 1060, 700, 120, 84, 400, "#ffd60a", ff="anton", vien="#000000"),
        _sm_c("ghi", "Dòng cuối", "Inbox hoặc ghé shop xem máy", 60, 1185, 860, 56, 36, 700, "#ffffff", bong="#000000aa", dien=True)]},
    {"id": "fb-top3", "ten": "Reel FB · Top 3 máy", "nen": "#0b1220", "vung": STORY_VUNG_FB, "o": [
        _sm_c("tieu_de", "Tiêu đề", "Top 3 laptop sinh viên dưới 15 triệu", 60, 280, 880, 200, 70, 800, "#ffffff", dong=2, ff="montserrat", dien=True)] + [
        x for i, y in enumerate((510, 750, 990), 1) for x in (
            _sm_a("anh%d" % i, "Ảnh máy %d" % i, 60, y, 260, 210, bo=20, phu=True),
            {"loai": "tron", "x": 92, "y": y + 32, "r": 30, "mau": "#facc15"},
            _sm_c("so%d" % i, "Số %d" % i, str(i), 62, y + 8, 60, 50, 36, 800, "#0b1220", canh="giua", co_dinh=True),
            _sm_c("ten%d" % i, "Tên máy %d" % i, ("Dell Latitude 7420 i7", "ThinkPad T14 Gen 2", "HP EliteBook 840 G8")[i - 1], 350, y + 14, 590, 112, 50, 800, "#ffffff", dong=2),
            _sm_c("gia%d" % i, "Giá máy %d" % i, ("12.900.000đ", "13.500.000đ", "11.900.000đ")[i - 1], 350, y + 136, 420, 60, 42, 700, "#facc15", ff="oswald"))]},
    {"id": "fb-sale", "ten": "Reel FB · Flash sale", "nen": "#dc2626", "vung": STORY_VUNG_FB, "o": [
        {"loai": "hcn", "x": 0, "y": 250, "w": 1080, "h": 14, "mau": "#ffe600"},
        _sm_c("nhan", "Nhãn", "FLASH SALE", 60, 290, 880, 160, 150, 400, "#ffe600", canh="giua", ff="anton", vien="#000000", dien=True),
        _sm_a("anh", "Ảnh máy", 140, 470, 720, 520, bo=30, the="#ffffff", pad=24),
        _sm_c("ten", "Tên máy", "MacBook Air M2 13 inch", 60, 1005, 880, 90, 56, 800, "#ffffff", canh="giua"),
        _sm_c("gia_cu", "Giá cũ (gạch)", "18.990.000đ", 60, 1095, 880, 54, 40, 500, "#fecaca", canh="giua", gach=True),
        _sm_c("gia", "Giá mới", "16.490.000đ", 190, 1150, 700, 98, 70, 400, "#dc2626", nen="#ffe600", om=True, pad=26, bo=18, canh="giua", ff="anton")]},
    {"id": "fb-review", "ten": "Reel FB · Review khách", "nen": "#f8f5ef", "vung": STORY_VUNG_FB, "o": [
        _sm_a("anh", "Ảnh khách / máy", 60, 270, 880, 560, bo=32, phu=True),
        _sm_c("ngoac", "Dấu ngoặc", "“", 60, 770, 220, 300, 240, 800, "#16a34a", co_dinh=True, ff="playfair"),
        _sm_c("loi", "Lời khách", "Chép đúng lời khách nhắn / bình luận", 60, 945, 880, 220, 46, 700, "#1c1917", dong=4),
        _sm_c("ten", "Tên khách", "— Tên khách · máy đã mua", 60, 1175, 880, 56, 34, 500, "#57534e")]},
]
# ✨ Kho icon decor (fen 17/11 10h45 gửi ảnh thẻ theme "Noel · Ảnh thật" + "thêm story có icon decor như này, hình nền tự thêm", chọn "Cả 2"
# + dịp Noel / Black Friday · Sale / Tết / Ngày thường): PNG nền trong ở story-mau/decor/<bộ>/ (story-mau/decor/tao-decor.py vẽ; Noel lấy
# thêm ảnh có sẵn của theme Noel kho Photoshop). Khung design có nút ✨ Decor thả icon lên story bất kỳ; ô ảnh dùng icon ghi src "decor/<bộ>/<file>".
STORY_DECOR_DIR = os.path.join(STORY_MAU_DIR, "decor")
STORY_DECOR = [
    ("noel", "🎄 Noel", [("day-den.png", "Dây đèn", 640), ("chau-do.png", "Châu đỏ", 150), ("chau-vang.png", "Châu vàng", 150),
                         ("chau-xanh.png", "Châu xanh", 150), ("chau-trang.png", "Châu bạc", 150), ("keo-gay.png", "Kẹo gậy", 110),
                         ("sao-vang.png", "Sao vàng", 180), ("hop-qua.png", "Hộp quà", 220), ("bong-tuyet.png", "Bông tuyết", 150),
                         ("nhua-ruoi.png", "Lá nhựa ruồi", 240), ("mu-noel.png", "Mũ Noel", 240), ("tuyet.png", "Tuyết đáy", 1088)]),
    ("sale", "🛍 Black Friday · Sale", [("nhan-sale.png", "Nhãn SALE", 280), ("black-friday.png", "BLACK FRIDAY", 640), ("flash-sale.png", "FLASH SALE", 620),
                                       ("nhan-hot.png", "Nhãn HOT", 240), ("tia-set.png", "Tia sét", 150), ("tag-gia.png", "Tag giá (trống)", 380),
                                       ("tui-mua-sam.png", "Túi mua sắm", 200), ("phao-giay.png", "Pháo giấy", 1080)]),
    ("tet", "🧧 Tết", [("den-long.png", "Đèn lồng", 170), ("li-xi.png", "Bao lì xì", 170), ("canh-mai.png", "Cành mai", 460),
                       ("canh-dao.png", "Cành đào", 460), ("day-phao.png", "Dây pháo", 110), ("dong-xu.png", "Đồng xu vàng", 140),
                       ("chuc-mung.png", "Chúc Mừng Năm Mới", 820)]),
    ("thuong", "✨ Ngày thường", [("moi-ve.png", "Nhãn MỚI VỀ", 300), ("mui-ten.png", "Mũi tên cong", 260), ("vong-tron.png", "Vòng khoanh đỏ", 440),
                                  ("gach-chan.png", "Gạch chân", 520), ("tia-sang.png", "Tia sáng", 180), ("tim.png", "Tim", 170),
                                  ("sao.png", "Sao", 160), ("bong-chat.png", "Bóng chat", 460)]),
]
_SM_DECOR_TI = {}


def _sm_decor_duong(src):
    """'decor/<bộ>/<file>.png' -> đường file (chỉ đúng bộ + tên trong danh sách); 'decor/xem/<bộ>.jpg' = nền mờ mặc định của mẫu."""
    mx = re.fullmatch(r"decor/xem/([a-z]+)\.jpg", str(src or ""))
    if mx:
        f = os.path.join(STORY_DECOR_DIR, "xem", mx.group(1) + ".jpg")
        return f if any(b == mx.group(1) for b, _, _ in STORY_DECOR) and os.path.isfile(f) else None
    m = re.fullmatch(r"decor/([a-z]+)/([a-z0-9-]+\.png)", str(src or ""))
    if not m or not any(b == m.group(1) and any(f == m.group(2) for f, _, _ in ds) for b, _, ds in STORY_DECOR):
        return None
    f = os.path.join(STORY_DECOR_DIR, m.group(1), m.group(2))
    return f if os.path.isfile(f) else None


def _sm_decor_ti(src):
    """cao / rộng của icon (đọc đầu file)."""
    f = _sm_decor_duong(src)
    if not f:
        return 1.0
    k = (f, os.path.getmtime(f))
    if k not in _SM_DECOR_TI:
        try:
            from PIL import Image
            with Image.open(f) as im:
                _SM_DECOR_TI[k] = im.height / im.width
        except Exception:
            _SM_DECOR_TI[k] = 1.0
    return _SM_DECOR_TI[k]


def _sm_decor_url(src):
    f = _sm_decor_duong(src)
    return "/api/story-mau/%s?t=%d" % (src, int(os.path.getmtime(f))) if f else ""


def story_decor_ds():
    out = []
    for b, ten, ds in STORY_DECOR:
        it = []
        for f, nhan, w in ds:
            src = "decor/%s/%s" % (b, f)
            u = _sm_decor_url(src)
            if u:
                it.append({"src": src, "ten": nhan, "w": w, "h": round(w * _sm_decor_ti(src)), "url": u})
        if it:
            out.append({"id": b, "ten": ten, "ds": it})
    return out


def _sm_d(k, nhan, src, cx, cy, w, xoay=0, **kw):
    """icon decor trong mẫu: rộng w, tâm (cx, cy)."""
    h = round(w * _sm_decor_ti(src))
    return dict({"k": k, "loai": "anh", "nhan": nhan, "x": round(cx - w / 2), "y": round(cy - h / 2), "w": w, "h": h, "src": src,
                 "trang_tri": True, "bo_qua": True}, **dict({"xoay": xoay} if xoay else {}, **kw))


def story_mau_decor():
    """Mẫu "ảnh của fen + decor": ô ảnh nền phủ kín (fen tự gắn ảnh), lớp tối mờ dần sau chữ, decor quanh mép, chữ trong vùng 250–1580."""
    D = lambda b, f: "decor/%s/%s" % (b, f)
    toi_duoi = {"loai": "hcn", "x": 0, "y": 1000, "w": 1080, "h": 920, "mau": "#000000e0", "mo_dan": True, "khoa": True}
    nen = lambda: _sm_a("anh", "Ảnh nền (của fen)", 0, 0, 1080, 1920, phu=True, bo_qua=True)   # chưa gắn thì dùng nền mờ của mẫu
    ds = [
        {"id": "dc-noel", "ten": "Noel · Ảnh của fen", "nen": "#0f2a1d", "o": [
            nen(), toi_duoi,
            _sm_d("den1", "Dây đèn trái", D("noel", "day-den.png"), 300, 52, 660, 2),
            _sm_d("den2", "Dây đèn phải", D("noel", "day-den.png"), 790, 46, 660, -3),
            {"loai": "hcn", "x": 959, "y": 0, "w": 2, "h": 190, "mau": "#c9a24a", "nhom": "c1"},
            _sm_d("chau1", "Châu đỏ", D("noel", "chau-do.png"), 960, 250, 130, nhom="c1"),
            {"loai": "hcn", "x": 853, "y": 0, "w": 2, "h": 132, "mau": "#c9a24a", "nhom": "c2"},
            _sm_d("chau2", "Châu vàng", D("noel", "chau-vang.png"), 854, 175, 92, nhom="c2"),
            {"loai": "hcn", "x": 109, "y": 0, "w": 2, "h": 160, "mau": "#c9a24a", "nhom": "c3"},
            _sm_d("chau3", "Châu xanh", D("noel", "chau-xanh.png"), 110, 212, 104, nhom="c3"),
            _sm_d("tuyet", "Tuyết đáy", D("noel", "tuyet.png"), 540, 1830, 1088, khoa=True),
            _sm_d("keo", "Kẹo gậy", D("noel", "keo-gay.png"), 1000, 1660, 96, 14),
            _sm_d("qua", "Hộp quà", D("noel", "hop-qua.png"), 92, 1690, 150, -8),
            _sm_c("nho_tren", "Dòng nhỏ", "POLY STORE · MERRY CHRISTMAS", 60, 1090, 960, 50, 30, 800, "#f5c542", gian=4),
            _sm_c("tieu_de", "Tiêu đề", "Noel lên đời\nmáy xịn", 60, 1150, 960, 230, 96, 400, "#ffffff", dong=2, ff="alfa", lech=5, bong="#0a1e14", dien=True),
            _sm_c("phu", "Dòng phụ", "iPad · MacBook · laptop giá tốt đến 25/12", 60, 1390, 960, 64, 38, 700, "#ffffff", dien=True),
            _sm_c("gia", "Giá / ưu đãi", "Giảm đến 500K", 60, 1470, 520, 92, 52, 800, "#7a0f0f", nen="#ffffff", om=True, pad=28, bo=46)]},
        {"id": "dc-sale", "ten": "Black Friday · Ảnh của fen", "nen": "#111111", "o": [
            nen(), toi_duoi,
            _sm_d("phao", "Pháo giấy", D("sale", "phao-giay.png"), 540, 300, 1080),
            _sm_d("bf", "BLACK FRIDAY", D("sale", "black-friday.png"), 430, 330, 700),
            _sm_d("sale", "Nhãn SALE", D("sale", "nhan-sale.png"), 905, 500, 270, 10),
            _sm_d("set", "Tia sét", D("sale", "tia-set.png"), 985, 1040, 120, 12),
            _sm_c("tieu_de", "Tiêu đề", "Sale sập sàn cuối tháng 11", 60, 1130, 960, 220, 92, 400, "#ffffff", dong=2, ff="anton", dien=True),
            _sm_c("ten", "Tên máy", "MacBook Air M2 13 inch", 60, 1352, 960, 60, 42, 700, "#ffffff"),
            _sm_d("tag", "Tag giá", D("sale", "tag-gia.png"), 260, 1512, 420),
            _sm_c("gia", "Giá", "16.490.000đ", 120, 1475, 360, 80, 52, 400, "#111111", ff="anton", canh="giua"),
            _sm_c("gia_cu", "Giá cũ (gạch)", "18.990.000đ", 500, 1487, 500, 60, 40, 500, "#d4d4d4", gach=True)]},
        {"id": "dc-tet", "ten": "Tết · Ảnh của fen", "nen": "#7a0f0f", "o": [
            nen(), dict(toi_duoi, mau="#5a0a0ae6"),
            _sm_d("mai", "Cành mai", D("tet", "canh-mai.png"), 230, 300, 470),
            _sm_d("den1", "Đèn lồng phải", D("tet", "den-long.png"), 960, 250, 150),
            _sm_d("den2", "Đèn lồng giữa", D("tet", "den-long.png"), 820, 200, 110),
            _sm_d("dao", "Cành đào", D("tet", "canh-dao.png"), 850, 1700, 460, 180),
            _sm_d("lixi", "Bao lì xì", D("tet", "li-xi.png"), 110, 1700, 150, -12),
            _sm_d("chuc", "Chúc Mừng Năm Mới", D("tet", "chuc-mung.png"), 540, 1110, 760),
            _sm_c("tieu_de", "Tiêu đề", "Tết này lên đời máy mới", 60, 1180, 960, 220, 92, 400, "#ffd45a", dong=2, ff="lobster", canh="giua", vien="#7a0f0f", dien=True),
            _sm_c("phu", "Dòng phụ", "Lì xì đến 300K khi mua máy tại Poly", 60, 1410, 960, 64, 40, 700, "#ffffff", canh="giua", dien=True),
            _sm_c("cuoi", "Dòng cuối", "Mở cửa xuyên Tết · Poly Store", 60, 1490, 960, 56, 32, 500, "#ffe2a8", canh="giua")]},
        {"id": "dc-moi", "ten": "Máy mới về · Ảnh của fen", "nen": "#111827", "o": [
            nen(), toi_duoi,
            _sm_d("moi", "Nhãn MỚI VỀ", D("thuong", "moi-ve.png"), 220, 330, 330),
            _sm_d("sang1", "Tia sáng", D("thuong", "tia-sang.png"), 960, 330, 170),
            _sm_d("ten_mt", "Mũi tên cong", D("thuong", "mui-ten.png"), 860, 1010, 230, 150),
            _sm_c("ten", "Tên máy", "iPad Air 5 M1 64GB", 60, 1130, 960, 220, 96, 800, "#ffffff", dong=2, ff="montserrat", dien=True),
            _sm_c("mo_ta", "Mô tả", "Máy đẹp 99%, pin 90%, bảo hành 6 tháng", 60, 1375, 960, 64, 38, 600, "#e5e7eb", dong=1, dien=True),
            _sm_c("gia", "Giá", "11.200.000đ", 60, 1465, 560, 96, 60, 800, "#111111", nen="#ffd60a", om=True, pad=30, bo=24),
            _sm_d("tim", "Tim", D("thuong", "tim.png"), 960, 1520, 120, 12)]},
    ]
    for m, bo in zip(ds, ("noel", "sale", "tet", "thuong")):
        m["nhom"] = "decor"
        m["nen_mau"], m["nen"] = m["nen"], "anh"
        m["nen_tep"] = "decor/xem/%s.jpg" % bo
        m["t"] = max([int(os.path.getmtime(f)) for f in (_sm_decor_duong(x.get("src")) for x in m["o"] + [{"src": m["nen_tep"]}]) if f] or [1])
    return ds


# bố cục cho mẫu fen tự thêm (ảnh nền của fen, chữ trắng / đen): giữ ô của mẫu có sẵn, bỏ nền + trang trí
STORY_BO_CUC = [("anh-giua", "Ảnh giữa + tên + giá", "may-moi-ve"), ("so-sanh", "So sánh 2 ảnh", "so-sanh"),
                ("anh-loi", "Ảnh + lời khách", "feedback"), ("chi-chu", "Chỉ chữ (tiêu đề + nội dung)", "thong-bao")]


def _sm_mau_bo_cuc(bc, chu):
    goc = next((m for m in STORY_MAU_SAN if m["id"] == dict((a, c) for a, _, c in STORY_BO_CUC).get(bc)), STORY_MAU_SAN[0])
    sang = chu != "den"
    o = []
    for x in goc["o"]:
        if x["loai"] in ("tron", "hcn"):
            continue
        x = dict(x)
        if x["loai"] == "chu":
            if x.get("nen"):
                x["nen"], x["mau"] = ("#ffffff", "#111111") if sang else ("#111111", "#ffffff")
            else:
                x["mau"] = "#ffffff" if sang else "#111111"
        if x["loai"] == "anh" and x.get("the"):
            x["the"] = None
        o.append(x)
    return o


# ---- 🎨 Mẫu story theo kho theme Photoshop (fen 15/11 14h43 "cho theme giống style kho photoshop"): mỗi theme trong theme-ps/ (theme.json)
# thành 1 mẫu "Theme · <tên>" bố cục giống trang bìa bộ dựng: dòng nhỏ POLY STORE, dòng trên, TIÊU ĐỀ to màu theme, dòng phụ + câu, 2 thông số
# + nhãn (màu pill của theme), ảnh máy, dòng cuối. Theme "kính" / ảnh thật: nền = ảnh làm mờ + tối (ô "Ảnh nền", để trống = ảnh máy làm mờ,
# độ mờ / tối theo anh_mo / anh_toi của theme); theme phẳng: nền màu + thẻ màu "the" sau ảnh máy. Font UTM của Photoshop → font gần giống
# trong thư viện chữ (Impact / Bebas → Anton, Times nghiêng → Playfair, Cookies → Baloo, Alberta → Paytone, Ink Free → Patrick Hand, còn lại Montserrat).
def _ps_ff(ds):
    n = " ".join(ds or []).lower() if isinstance(ds, list) else str(ds or "").lower()
    for k, ff in (("alberta", "alfa"), ("cooper", "alfa"), ("erie", "alfa"), ("script", "dancing"), ("futura", "spartan"), ("impact", "anton"), ("bebas", "anton"), ("condensed", "anton"), ("swiss", "anton"), ("times", "nghieng"), ("italic", "nghieng"),
                  ("cookies", "baloo"), ("alberta", "paytone"), ("inkfree", "patrick"), ("ink free", "patrick"), ("neo", "montserrat"),
                  ("avo", "montserrat"), ("helve", "montserrat")):
        if k in n:
            return ff
    return "montserrat"


def _ps_hex(v, mac):
    v = str(v or "").strip().lstrip("#")
    return "#" + v if re.fullmatch(r"[0-9a-fA-F]{6}", v) else mac


def _ps_sang(hexv):
    v = hexv.lstrip("#")
    r, g, b = int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16)
    return (r * 299 + g * 587 + b * 114) / 1000 > 150


# ---- 🎄 Mẫu story Noel (fen 16/11 11h23 "story theme same kho pts" + "tạo theme christmas", gửi ảnh 5 theme Noel của kho Photoshop):
# theme có "_noel.jsx" thành mẫu story dựng y như trang bìa biaNoel / biaNoelAnh của _noel.jsx, khung 1080x1920 (cùng bề ngang nên cỡ chữ,
# phiếu, châu giữ như Photoshop, phần cao thêm cho ảnh máy). Ảnh trang trí lấy thẳng từ theme-ps/<id>/anh (châu, kẹo gậy, dây đèn, tuyết,
# phiếu giấy kem viền thư máy bay, tem, dấu bưu điện); nền lá thông / đỏ nhung / đêm xanh / trắng tuyết vẽ lại khổ dọc ở
# story-mau/ps/<id>/nen-story.jpg (story-mau/ps/tao-nen-noel.py), theme Noel mới chưa có thì lấy nền 3:4 của theme cắt giữa.
# Chữ sọc kẹo = màu sọc của soc-*.png; font: tiêu đề Alfa Slab One (gần UTM Alberta Heavy), chữ đậm Montserrat, chữ viết tay Dancing Script.
NOEL_SOC = {"soc-trang.png": "#FFFFFF5F", "soc-xanh.png": "#BFE3CF", "soc-hong.png": "#FFC9CF", "soc-xanh-duong.png": "#C8DAF7", "soc-vang.png": "#FFFFFF6E"}
NOEL_BAN = 3        # đổi bố cục mẫu Noel -> trình duyệt bỏ bản đang sửa cũ (v)
_NOEL_TI = {}


def _noel_ti(tid, ten, mac):
    """Tỉ lệ cao / rộng ảnh trang trí của theme (đọc đầu file PNG)."""
    f = os.path.join(APP, "theme-ps", tid, "anh", ten)
    try:
        k = (f, os.path.getmtime(f))
        if k not in _NOEL_TI:
            from PIL import Image
            with Image.open(f) as im:
                _NOEL_TI[k] = im.height / im.width
        return _NOEL_TI[k]
    except Exception:
        return mac


def story_mau_noel(t, tid):
    W, H, x0 = STORY_W, STORY_H, 60
    hx = lambda k, mac: _ps_hex(t.get(k), mac)
    do = hx("do", "#E23B32")
    xanh, xanh_dam = hx("noel_xanh", "#1F5A3A"), hx("noel_xanh_dam", "#16402B")
    bong = hx("noel_bong", "#0A1E14")
    t1 = t.get("noel_t1") if isinstance(t.get("noel_t1"), list) and len(t["noel_t1"]) == 2 else [do.lstrip("#"), "soc-trang.png"]
    t2 = t.get("noel_t2") if isinstance(t.get("noel_t2"), list) and len(t["noel_t2"]) == 2 else ["FFFFFF", "soc-xanh.png"]
    chu, nhan = hx("noel_chu", "#FFFFFF"), hx("noel_nhan", do)
    uu = hx("noel_uu", hx("vang", "#F5C542"))
    cb = t.get("noel_chau_bia") if isinstance(t.get("noel_chau_bia"), list) and len(t["noel_chau_bia"]) >= 3 else ["chau-do.png", "chau-trang.png", "chau-xanh.png"]
    tuyet = t.get("noel_tuyet") or "tuyet.png"
    keo, day = t.get("noel_keo") is not False, hx("noel_day", "#C9A24A")
    xem = t.get("xem") if isinstance(t.get("xem"), dict) else {}
    anh_that = not t.get("noel_nen") and t.get("nen_kieu") == "kinh"
    b = xem.get("bia_noel_anh" if anh_that else "bia_noel") or xem.get("bia_noel") or {}
    ft, fb, fs = "alfa", "montserrat", "dancing"
    chan = str(t.get("noel_chan") or "")

    def dat(k, nhan_, ten, cx, cy, w, ti, xoay=0, **kw):         # noelDat: ảnh rộng w, tâm (cx, cy), xoay độ
        h = round(w * _noel_ti(tid, ten, ti))
        return _sm_a(k, nhan_, round(cx - w / 2), round(cy - h / 2), w, h, src=ten, trang_tri=True, bo_qua=True, **dict({"xoay": xoay} if xoay else {}, **kw))

    def chau(k, ten, cx, cy, w, treo):                             # noelChau: châu + dây treo mảnh từ mép trên
        a = dat(k, "Châu", ten, cx, cy, w, 1.177, nhom=k)
        return ([{"loai": "hcn", "x": round(cx) - 1, "y": 0, "w": 2, "h": a["y"] + 4, "mau": day, "nhom": k}] if treo else []) + [a]

    def chu_(k, nhan_, mac, x, y_base, w, co, ff, mau, h=None, **kw):   # chữ đặt theo đường chân chữ như THEME_TEXT0 của Photoshop
        lui = {"alfa": 1.10, "montserrat": 1.03, "dancing": 1.07}.get(ff, 1.03)
        return _sm_c(k, nhan_, mac, round(x), round(y_base - lui * co), round(w), round(h or co * 1.3), co, 800, mau, ff=ff, **kw)

    def tieu(k, nhan_, mac, y_base, co, mau_soc, w, **kw):
        mau, soc = mau_soc
        return chu_(k, nhan_, mac, x0, y_base, w, co, ft, _ps_hex(mau, "#FFFFFF"), soc=NOEL_SOC.get(soc, "#FFFFFF5F"), bong=bong, lech=5, **kw)

    def phieu(n, p, l, tp, w):                                     # noelPhieu: phiếu ưu đãi (nhóm, kéo đi cả phiếu)
        k, h, g = w / 466, round(w * 280 / 480), "phieu%d" % n
        o = [_sm_a(g, "Phiếu %d" % n, round(l), round(tp), w, h, src="phieu.png", trang_tri=True, bo_qua=True, nhom=g),
             chu_("p%d_chu" % n, "Phiếu %d · chữ" % n, p.get("chu") or "Mua iPad giảm", l + 36 * k, tp + 66 * k, w * 0.6, round(30 * k), fs, xanh, nhom=g),
             chu_("p%d_gia" % n, "Phiếu %d · giá" % n, p.get("gia") or "200K", l + 32 * k, tp + 160 * k, w * 0.6, round(84 * k), ft, do, nhom=g)]
        tw = round(90 * k)
        tx, ty = l + w - round(34 * k) - tw, tp + round(30 * k)
        th = round(tw * _noel_ti(tid, "tem-xanh.png", 1.192))
        cx, cy = tx + tw / 2, ty + th / 2
        o += [_sm_a(g + "_tem", "Tem", round(tx), round(ty), tw, th, src="tem-do.png" if p.get("mau") == "do" else "tem-xanh.png",
                    trang_tri=True, bo_qua=True, nhom=g),
              chu_(g + "_uu", "Tem · chữ nhỏ", "ƯU ĐÃI", tx + 6, cy - 14 * k, tw - 12, round(13 * k), fb, "#FFFFFF", canh="giua", co_dinh=True, nhom=g),
              chu_("p%d_tem" % n, "Phiếu %d · tem" % n, p.get("tem") or "HSSV", tx + 11 * k, cy + 16 * k, tw - 22 * k, round(25 * k), fb, "#FFFFFF",
                   canh="giua", nhom=g)]
        dx, dy, dw = l + w - 96 * k, tp + h - 82 * k, round(92 * k)
        o += [_sm_a(g + "_dau", "Dấu bưu điện", round(dx - dw / 2), round(dy - dw / 2), dw, dw, src="dau-buu-dien.png", trang_tri=True, bo_qua=True, nhom=g),
              chu_(g + "_d1", "Dấu · chữ", "NOEL", dx - dw / 2, dy - 2 * k, dw, round(14 * k), fb, "#7E857F", canh="giua", co_dinh=True, nhom=g),
              chu_(g + "_d2", "Dấu · năm", str(time.localtime().tm_year), dx - dw / 2, dy + 16 * k, dw, round(14 * k), fb, "#7E857F", canh="giua",
                   co_dinh=True, nhom=g),
              {"loai": "hcn", "x": round(l + 36 * k), "y": round(tp + h - 78 * k), "w": round(w * 0.6 - 36 * k), "h": 2, "mau": "#CDBFA8", "nhom": g},
              chu_(g + "_ky", "Phiếu · ký", "— Poly Store", l + 36 * k, tp + h - 40 * k, w * 0.6, round(24 * k), fs, xanh, co_dinh=True, nhom=g)]
        return o

    nho = str(b.get("nho") or "NOEL *LÊN ĐỜI*\rMÁY XỊN").replace("\r", "\n")
    o = []
    if anh_that:      # biaNoelAnh: ảnh thật phủ kín, đáy tối dần, dây đèn trên, châu treo 2 góc, chữ xếp từ dưới lên trên tuyết
        o.append(_sm_a("anh", "Ảnh thật (phủ kín)", 0, 0, W, H, phu=True, toi=int(b.get("toi") if b.get("toi") is not None else 12), mau_xem="may-mau.png"))
        o.append({"loai": "hcn", "x": 0, "y": 980, "w": W, "h": H - 980, "mau": "#000000E6", "mo_dan": True, "khoa": True})
        o.append(dat("den1", "Dây đèn trái", "day-den.png", 300, 46, 640, 0.197, 2))
        o.append(dat("den2", "Dây đèn phải", "day-den.png", W - 300, 40, 640, 0.197, -3))
        o += chau("chau1", cb[0], W - 118, 236, 104, True) + chau("chau2", cb[1], W - 228, 176, 70, True) + chau("chau3", cb[2], 96, 206, 80, True)
        o.append(dat("tuyet", "Tuyết đáy", tuyet, W / 2, H - 95, W + 8, 0.176, khoa=True))
        if keo:
            o.append(dat("keo", "Kẹo gậy", "keo-gay.png", W - 70, H - 236, 80, 2.47, 14))
        co, cn, y = int(t.get("bia_co") or 140), 60, 1560
        o.append(chu_("uu_dai", "Dòng ưu đãi", b.get("uu_dai") or "ƯU ĐÃI HỌC SINH · SINH VIÊN", x0, y, 960, 28, fb, uu, ke=uu))
        y -= round(0.71 * 28) + 34
        o.append(chu_("nho", "Dòng đậm (*chữ đỏ*)", nho, x0, y - 70, 900, cn, fb, chu, h=150, mau2=nhan, dong=2))
        y -= 70 + 70 + round(cn * 0.15)
        o.append(tieu("t2", "Tiêu đề dòng 2", b.get("t2") or "CHRISTMAS", y, co, t2, W - 2 * x0 - 10))
        y -= round(0.78 * co) + round(co * 0.1)
        o.append(tieu("t1", "Tiêu đề dòng 1", b.get("t1") or "POLY", y, co, t1, W - 2 * x0 - 120, vach=do))
        o.append(chu_("hieu", "Thương hiệu", "POLY STORE", x0, 300, 400, 22, fb, "#FFFFFF"))
    else:             # biaNoel: tiêu đề 2 dòng sọc kẹo, dòng đậm *chữ đỏ*, dòng ưu đãi, 2 phiếu, châu cạnh dòng đậm, ảnh máy trên tuyết
        o.append(dat("tuyet", "Tuyết đáy", tuyet, W / 2, H - 95, W + 8, 0.176, khoa=True))
        o.append(dat("den", "Dây đèn", "day-den.png", 300, H - 168, 620, 0.197, -3))
        if keo:
            o.append(dat("keo", "Kẹo gậy", "keo-gay.png", W - 74, H - 250, 86, 2.47, 14))
        ct = t.get("noel_chau") if isinstance(t.get("noel_chau"), list) and t["noel_chau"] and isinstance(t["noel_chau"][0], list) else [["chau-trang.png", "chau-do.png"]]
        c0 = ct[0] + ["chau-do.png"] * (2 - len(ct[0]))
        o += chau("chau_t1", c0[0], W - 212, 112, 78, True) + chau("chau_t2", c0[1], W - 112, 168, 116, True)    # châu treo góc trên (khoảng TikTok)
        co, cn = int(t.get("bia_co") or 150), int(t.get("bia_co_phu") or 64)
        y = 290 + round(0.78 * co)
        o.append(tieu("t1", "Tiêu đề dòng 1", b.get("t1") or "POLY", y, co, t1, W - 2 * x0 - 120, vach=do))
        y += round(co * 0.1) + round(0.78 * co)
        o.append(tieu("t2", "Tiêu đề dòng 2", b.get("t2") or "CHRISTMAS", y, co, t2, W - 2 * x0 - 10))
        yn = y + 40
        o.append(chu_("nho", "Dòng đậm (*chữ đỏ*)", nho, x0, yn + cn, 740, cn, fb, chu, h=round(cn * 2.5), mau2=nhan, dong=2))
        o += chau("chau1", cb[0], W - 132, yn + 28, 112, False) + chau("chau2", cb[1], W - 236, yn - 4, 74, False) + chau("chau3", cb[2], W - 52, yn + 88, 84, False)
        y = yn + 2 * round(cn * 1.16) + 18 + 28
        o.append(chu_("uu_dai", "Dòng ưu đãi", b.get("uu_dai") or "ƯU ĐÃI HỌC SINH · SINH VIÊN", x0, y, 960, 28, fb, uu, ke=uu))
        y += 26
        ps = [p for p in (b.get("phieu") or [{"chu": "Mua iPad giảm", "gia": "200K", "tem": "HSSV", "mau": "xanh"},
                                             {"chu": "Mua laptop giảm", "gia": "300K", "tem": "HSSV", "mau": "do"}]) if isinstance(p, dict)][:2]
        pw = (W - 2 * x0 + 10 - 24) // 2
        for i, p in enumerate(ps):
            o += phieu(i + 1, p, x0 - 5 + i * (pw + 24), y, pw)
        y += (round(pw * 280 / 480) + 22) if ps else 0
        o.append(_sm_a("anh", "Ảnh máy (nền trong)", 150, y + 6, W - 300, H - 112 - y - 6, day=True, mau_xem="may-mau.png"))
    if chan:
        o.append(chu_("chan", "Địa chỉ / hotline", chan, 40, H - 30, W - 80, 24, fb, xanh_dam, canh="giua"))
    nen_tep = "nen-story.jpg" if os.path.isfile(os.path.join(STORY_MAU_DIR, "ps", tid, "nen-story.jpg")) else \
        (t["noel_nen"][0] if isinstance(t.get("noel_nen"), list) and t["noel_nen"] else "")
    mt = int(max(os.path.getmtime(os.path.join(APP, "theme-ps", tid, "theme.json")),
                 os.path.getmtime(os.path.join(STORY_MAU_DIR, "ps", tid, "nen-story.jpg")) if nen_tep == "nen-story.jpg" else 0))
    m = {"id": "ps-" + t["id"], "ten": str(t.get("ten") or t["id"]), "nhom": "noel", "o": o, "t": mt, "v": NOEL_BAN,
         "nen": "anh" if nen_tep else _ps_hex(t.get("nen"), "#0F2A1C"), "nen_mau": _ps_hex(t.get("nen"), "#0F2A1C")}
    if nen_tep:
        m["nen_tep"] = nen_tep
    return m


# ---- 🎨 Mẫu story theo trang bìa từng theme Photoshop (fen 16/11 12h05 "theme glass nữa đi", 12h07 "theme pts story xóa làm lại cái mới"):
# thay mẫu "Theme · …" chung 15/11 bằng mẫu dựng lại đúng trang bìa của theme (cùng hàm bìa trong _dong-co.jsx), khổ 1080x1920: phần trên
# 250 / dưới 1580 chừa cho TikTok, chữ đặt theo đỉnh / chân chữ như Photoshop (đo bằng font thật), ảnh nền tĩnh vẽ sẵn bằng
# story-mau/ps/tao-nen-ps.py. PS_BAN đổi -> trình duyệt bỏ bản đang sửa cũ.
PS_BAN = 2
_SM_DINH = {}


def _sm_dinh(ff, nang=800):
    """(đỉnh chữ hoa, chân chữ) / cỡ chữ của font (Pillow vẽ ở y + 0.06·cỡ trong ô)."""
    k = (ff or "", nang)
    if k not in _SM_DINH:
        try:
            b = _sm_font(nang, 100, ff or None).getbbox("H")
            _SM_DINH[k] = (b[1] / 100, b[3] / 100)
        except Exception:
            _SM_DINH[k] = (0.27, 0.97)
    return _SM_DINH[k]


def _ps_cao(ff, co, nang=800, chu=None):
    """Cao chữ từ đỉnh chữ hoa tới đáy nét (có chữ mẫu thì tính cả dấu / chân chữ g, ẹ như bb() của Photoshop)."""
    a, b = _sm_dinh(ff, nang)
    if chu:
        try:
            b = max(b, _sm_font(nang, 100, ff or None).getbbox(str(chu))[3] / 100)
        except Exception:
            pass
    return round((b - a) * co)


def _ps_chu(k, nhan, mac, x, w, co, ff, mau, tren=None, chan=None, nang=800, h=None, dong=1, **kw):
    """Ô chữ đặt như THEME_TEXT0 của Photoshop: theo đỉnh chữ hoa (tren) hoặc chân chữ dòng đầu (chan)."""
    a, b = _sm_dinh(ff, nang)
    y = (tren - (0.06 + a) * co) if tren is not None else (chan - (0.06 + b) * co)
    return _sm_c(k, nhan, mac, round(x), round(y), round(w), round(h or co * 1.22 * dong + 6), co, nang, mau, dong=dong, **dict({"ff": ff} if ff else {}, **kw))


def _ps_tep(tid, ten):
    return os.path.isfile(os.path.join(STORY_MAU_DIR, "ps", tid, ten))


def story_mau_glass(t, tid):
    """Bìa kiểu quảng cáo sản phẩm (biaSanPham, theme Glass): POLY STORE, dòng máy, TÊN MÁY rất to màu bia_mau, 2 dòng slogan, 2 thông số
    (số to + nhãn viền trắng), 1–3 máy xoè quạt giữa trang + bóng mờ dưới máy, dòng nhỏ cuối. Nền: nền theme + đốm màu loang; gắn ảnh
    nền thì ảnh làm mờ + lớp màu theme + đốm (như bgPhoto của theme kính)."""
    W, H, cx = STORY_W, STORY_H, STORY_W // 2
    b = (t.get("xem") or {}).get("bia_sp") or {}
    mau = _ps_hex(t.get("bia_mau"), _ps_hex(t.get("vang"), "#FDE047"))
    tf, fb, trang = _ps_ff(t.get("font_bia") or t.get("font_tieu_de")), "montserrat", "#FFFFFF"
    o = [_sm_a("nen_anh", "Ảnh nền (trống = nền theme)", 0, 0, W, H, phu=True, bo_qua=True, mo=int(t.get("anh_mo") or 14),
               toi=int(min(60, (t.get("anh_toi") or 58) * 0.6)))]
    if _ps_tep(tid, "phu-kinh.png"):
        o.append(_sm_a("phu_kinh", "Lớp kính (khi có ảnh nền)", 0, 0, W, H, src="phu-kinh.png", phu=True, trang_tri=True, bo_qua=True, khoa=True,
                       chi_khi_co="nen_anh"))
    o.append(_ps_chu("hieu", "Thương hiệu", "POLY STORE", 96, 500, 22, fb, trang, chan=272, gian=4))
    y = 300
    o.append(_ps_chu("dong", "Dòng máy", b.get("dong") or "iPad", 90, 900, 50, fb, trang, tren=y, canh="giua"))
    y += _ps_cao(fb, 50, chu=b.get("dong") or "iPad") + 6
    o.append(_ps_chu("ten", "Tên máy (rất to)", b.get("ten") or "GEN 11", 40, 1000, 200, tf, mau, tren=y, canh="giua"))
    y += _ps_cao(tf, 200, chu=b.get("ten") or "GEN 11") + 44
    o.append(_ps_chu("sl1", "Slogan 1", b.get("sl1") or "Rẻ, nhẹ, bền", 90, 900, 46, "", trang, tren=y, nang=500, canh="giua"))
    y += _ps_cao("", 46, 500, chu=b.get("sl1") or "Rẻ, nhẹ, bền") + 14
    o.append(_ps_chu("sl2", "Slogan 2", b.get("sl2") or "Đủ cho con học online", 90, 900, 56, fb, trang, tren=y, canh="giua"))
    y += _ps_cao(fb, 56, chu=b.get("sl2") or "Đủ cho con học online")
    y2 = y
    for k, ten, x, v in (("trai", "trái", 290, b.get("trai")), ("phai", "phải", W - 290, b.get("phai"))):
        if not (isinstance(v, list) and len(v) == 2):
            continue
        g = "so_" + k
        o.append(_ps_chu("so_%s" % k, "Thông số %s · số" % ten, v[0], x - 160, 320, 60, tf, trang, tren=y + 50, canh="giua", nhom=g))
        vb = y + 50 + _ps_cao(tf, 60)
        o.append(_sm_c("nhan_%s" % k, "Thông số %s · nhãn" % ten, v[1], x - 150, vb + 18, 300, 52, 26, 800, trang, ff=fb, canh="giua",
                       nen="#FFFFFF1F", khung="#FFFFFFE6", om=True, pad=24, bo=26, nhom=g))
        y2 = max(y2, vb + 18 + 52)
    top, bot = y2 + 50, 1500
    may = b.get("may") if isinstance(b.get("may"), list) else ["may.png"]
    if _ps_tep(tid, "bong-may.png"):
        o.append(_sm_a("bong", "Bóng dưới máy", cx - 390, bot - 80, 780, 160, src="bong-may.png", trang_tri=True, bo_qua=True))
    if len(may) >= 3:
        o.append(_sm_a("may_trai", "Ảnh máy trái (nền trong, nếu có)", 40, top + 70, cx, bot - 30 - top - 70, xoay=-8, bo_qua=True, mau_xem="may-mau2.png"))
        o.append(_sm_a("may_phai", "Ảnh máy phải (nền trong, nếu có)", cx - 40, top + 70, W - 40 - cx + 40, bot - 30 - top - 70, xoay=8, bo_qua=True,
                       mau_xem="may-mau3.png"))
    elif len(may) == 2:
        o.append(_sm_a("may_phai", "Ảnh máy phải (nền trong, nếu có)", cx - 80, top + 50, W - 30 - cx + 80, bot - 20 - top - 50, xoay=8, bo_qua=True,
                       mau_xem="may-mau2.png"))
    l = 150 if len(may) >= 2 else 60
    o.append(_sm_a("anh", "Ảnh máy giữa (nền trong)", l, top, W - 2 * l, bot - top, mau_xem="may-mau.png"))
    if b.get("chan") is not False:
        o.append(_ps_chu("chan", "Dòng nhỏ cuối", b.get("chan") or "Máy likenew, có sẵn tại POLY STORE", 100, 880, 24, fb, "#FFFFFFCC", chan=1575, canh="giua"))
    nen = _ps_tep(tid, "nen-story.jpg")
    mt = int(os.path.getmtime(os.path.join(APP, "theme-ps", tid, "theme.json")))
    m = {"id": "ps-" + t["id"], "ten": str(t.get("ten") or t["id"]), "nhom": "ps", "o": o, "t": mt, "v": PS_BAN,
         "nen": "anh" if nen else _ps_hex(t.get("nen"), "#121212"), "nen_mau": _ps_hex(t.get("nen"), "#121212")}
    if nen:
        m["nen_tep"] = "nen-story.jpg"
    return m


def _ps_track(t, k, co):
    return int(round((t.get(k) or 0) / 1000 * co))


def _ps_vien(v, mac_co=4):
    """bia_vien {"hex", "size", "op"} của theme -> (màu #rrggbb[aa], độ dày)."""
    if not isinstance(v, dict) or not v.get("hex"):
        return None, None
    a = v.get("op")
    return _ps_hex(v["hex"], "#141414") + ("%02X" % round(255 * a / 100) if a and a < 100 else ""), int(v.get("size") or mac_co)


def _ps_mau(t, k, mac):
    return _ps_hex(t.get(k), mac)


def _ps_mau_xem(tid, anh):
    return ("xem:" + os.path.basename(str(anh))) if anh else "may-mau.png"


def story_mau_anh(t, tid):
    """Bìa ảnh thật (biaAnhThat, theme Ảnh thật · Chữ nghiêng / Chữ vàng / Đáy tối): ảnh thật phủ kín trang, lớp tối (bia_toi), đáy tối dần
    (bia_day), POLY STORE, dòng nhỏ trên tiêu đề (tren), tiêu đề 1–2 dòng rất to, dòng nghiêng; cả cụm giữa / trên / dưới, canh giữa / trái."""
    W, H, cx = STORY_W, STORY_H, STORY_W // 2
    b = (t.get("xem") or {}).get("bia_anh") or {}
    trai = t.get("bia_can") == "trai"
    x0 = int(t.get("bia_x") or 84)
    canh = "trai" if trai else "giua"
    ft, fk, fp, fb = _ps_ff(t.get("font_tieu_de")), _ps_ff(t.get("font_kicker") or t.get("font_tieu_de")), _ps_ff(t.get("font_phu") or t.get("font_than")), "montserrat"
    toi = b.get("toi") if b.get("toi") is not None else (t.get("bia_toi") or 0)
    o = [_sm_a("anh", "Ảnh thật (phủ kín)", 0, 0, W, H, phu=True, mau_xem=_ps_mau_xem(tid, b.get("anh")))]
    if toi:
        o.append({"loai": "hcn", "x": 0, "y": 0, "w": W, "h": H, "mau": "#000000%02X" % round(255 * toi / 100), "khoa": True, "chi_khi_co": "anh"})
    if isinstance(t.get("bia_day"), list) and len(t["bia_day"]) == 2:
        cao = int(t["bia_day"][0] * H / 1440)
        o.append({"loai": "hcn", "x": 0, "y": H - cao, "w": W, "h": cao, "mau": "#000000%02X" % round(255 * t["bia_day"][1] / 100), "mo_dan": True, "khoa": True,
                  "chi_khi_co": "anh"})
    o.append(_ps_chu("hieu", "Thương hiệu", "POLY STORE", x0 if trai else cx - 250, 500, 22, fb, "#FFFFFF", chan=272, gian=4, canh=canh))
    co = int(b.get("co") or t.get("bia_co") or 150)
    vien, vien_co = _ps_vien(t.get("bia_vien"))
    vienp, vienp_co = _ps_vien(t.get("bia_vien_phu"), 2)
    it = []         # [ô chữ, cao, khoảng cách sau]
    lw = W - 140 if not trai else W - x0 - 60
    lx = 70 if not trai else x0
    if b.get("tren"):
        ck = int(t.get("bia_co_tren") or 34)
        it.append([_ps_chu("tren", "Dòng nhỏ trên tiêu đề", b["tren"], lx, lw, ck, fk, _ps_mau(t, "bia_mau_tren", _ps_mau(t, "vang", "#FFD400")), tren=0,
                           gian=_ps_track(t, "bia_track_tren", ck) if t.get("bia_track_tren") is not None else round(0.2 * ck), canh=canh),
                   _ps_cao(fk, ck, chu=b["tren"]), t.get("bia_cach_tren") if t.get("bia_cach_tren") is not None else 20])
    for i, k in enumerate(("t1", "t2")):
        if not b.get(k):
            continue
        mau = _ps_mau(t, "bia_mau", "#FFFFFF") if i == 0 else _ps_mau(t, "bia_mau2", _ps_mau(t, "bia_mau", "#FFFFFF"))
        kw = {"vien": vien, "vien_co": vien_co} if vien else {}
        it.append([_ps_chu(k, "Tiêu đề dòng %d" % (i + 1), b[k], lx, lw, co, ft, mau, tren=0, gian=_ps_track(t, "bia_track", co), canh=canh, **kw),
                   _ps_cao(ft, co, chu=b[k]), t.get("bia_gian") or 10])
    if b.get("nho"):
        cp = int(t.get("bia_co_phu") or 60)
        kw = {"vien": vienp, "vien_co": vienp_co} if vienp else {}
        if it:
            it[-1][2] = t.get("bia_cach_phu") if t.get("bia_cach_phu") is not None else 24
        it.append([_ps_chu("nho", "Dòng nghiêng", b["nho"], lx, lw, cp, fp, _ps_mau(t, "bia_mau_phu", "#FFFFFF"), tren=0, canh=canh, **kw),
                   _ps_cao(fp, cp, chu=b["nho"]), 0])
    tong = sum(c[1] for c in it) + sum(c[2] for c in it[:-1])
    vt = b.get("vi_tri") or t.get("bia_vi_tri") or "giua"
    y = 330 if vt == "tren" else (1560 - tong if vt == "duoi" else round((250 + 1580 - tong) / 2 + (t.get("bia_lech") or 0)))
    for c, cao, gap in it:
        a, _ = _sm_dinh(c.get("ff"), c.get("font") or 800)
        c["y"] = round(y - (0.06 + a) * c["co"])
        o.append(c)
        y += cao + gap
    return _ps_mau_ra(t, tid, o)


def story_mau_khung(t, tid):
    """Bìa ảnh trong khung sáng (biaAnhKhung, theme Ảnh thật · Nền sáng): nền kem, ảnh thật trong ô bo góc phía trên, dưới là tiêu đề chữ hẹp
    đen rất to canh trái + vạch vàng tô nửa dưới 1 dòng + dòng nghiêng xám."""
    W, H = STORY_W, STORY_H
    b = (t.get("xem") or {}).get("bia_khung") or {}
    k = t.get("bia_khung") or {}
    le, rad, x0 = int(k.get("le") or 60), int(k.get("rad") or 28), int(k.get("x") or 84)
    top, bot = 310, 1140
    mc = _ps_mau(t, "bia_chu", "#141414")
    ft, fp, fb = _ps_ff(t.get("font_tieu_de")), _ps_ff(t.get("font_phu") or t.get("font_than")), "montserrat"
    o = [_sm_a("anh", "Ảnh thật (trong khung)", le, top, W - 2 * le, bot - top, phu=True, bo=rad, mau_xem=_ps_mau_xem(tid, b.get("anh"))),
         _ps_chu("hieu", "Thương hiệu", "POLY STORE", x0, 500, 22, fb, mc, chan=272, gian=4)]
    co = int(b.get("co") or t.get("bia_co") or 150)
    vach = b.get("vach") or (2 if b.get("t2") else 1)
    it = []
    for i, kk in enumerate(("t1", "t2")):
        if not b.get(kk):
            continue
        mau = _ps_mau(t, "bia_mau", mc) if i == 0 else _ps_mau(t, "bia_mau2", _ps_mau(t, "bia_mau", mc))
        kw = {"to": _ps_mau(t, "vach", _ps_mau(t, "vang", "#FFD400"))} if i + 1 == vach else {}
        it.append([_ps_chu(kk, "Tiêu đề dòng %d" % (i + 1), b[kk], x0, W - 2 * x0, co, ft, mau, tren=0, gian=_ps_track(t, "bia_track", co), **kw),
                   _ps_cao(ft, co, chu=b[kk]), t.get("bia_gian") or 8])
    if b.get("nho"):
        cp = int(t.get("bia_co_phu") or 54)
        if it:
            it[-1][2] = t.get("bia_cach_phu") if t.get("bia_cach_phu") is not None else 26
        it.append([_ps_chu("nho", "Dòng nghiêng", b["nho"], x0, W - 2 * x0, cp, fp, _ps_mau(t, "bia_mau_phu", "#3F3F46"), tren=0),
                   _ps_cao(fp, cp, chu=b["nho"]), 0])
    tong = sum(c[1] for c in it) + sum(c[2] for c in it[:-1])
    y = round(bot + (1580 - bot - tong) / 2 - 8)
    for c, cao, gap in it:
        a, _ = _sm_dinh(c.get("ff"), c.get("font") or 800)
        c["y"] = round(y - (0.06 + a) * c["co"])
        o.append(c)
        y += cao + gap
    m = _ps_mau_ra(t, tid, o)
    m["nen"], m["nen_mau"] = _ps_mau(t, "bia_nen", "#F5F2EB"), _ps_mau(t, "bia_nen", "#F5F2EB")
    m.pop("nen_tep", None)
    return m


def _ps_mau_ra(t, tid, o, nen_mac=None):
    nen = _ps_tep(tid, "nen-story.jpg")
    mt = int(os.path.getmtime(os.path.join(APP, "theme-ps", tid, "theme.json")))
    m = {"id": "ps-" + t["id"], "ten": str(t.get("ten") or t["id"]), "nhom": "ps", "o": o, "t": mt, "v": PS_BAN,
         "nen": "anh" if nen else _ps_hex(t.get("nen"), nen_mac or "#121212"), "nen_mau": _ps_hex(t.get("nen"), nen_mac or "#121212")}
    if nen:
        m["nen_tep"] = "nen-story.jpg"
    return m


def _ps_ff_nang(ds):
    """Font + độ đậm: font "thường" (Neo Sans Intel không Bold, Avo) -> Be Vietnam Pro 500, còn lại theo _ps_ff (đậm)."""
    n = (ds[0] if isinstance(ds, list) and ds else str(ds or "")).lower()
    if ("neo" in n or "avo" in n) and "bold" not in n:
        return "", 500
    return _ps_ff(ds), 800


def story_mau_tn(t, tid):
    """Bìa kiểu tính năng (biaTinhNang, theme Phẳng thân xanh dương / Phẳng xanh đêm / Tối xanh băng): nền tối của theme + trang trí,
    POLY STORE, SỐ / CHỮ RẤT TO mờ phía sau, 2 dòng tiêu đề giữa (thường: dòng 1 màu nhấn, dòng 2 trắng; "nho-to": dòng 1 nhỏ trắng,
    dòng 2 rất to màu nhấn chuyển sắc), 2 dòng mô tả, 1–2 máy to nghiêng tràn mép dưới."""
    W, H, cx = STORY_W, STORY_H, STORY_W // 2
    b = (t.get("xem") or {}).get("bia_tn") or {}
    tf, tn = _ps_ff_nang(t.get("font_bia") or t.get("font_tieu_de"))
    mau, fb = _ps_mau(t, "bia_mau", _ps_mau(t, "vang", "#FFD60A")), "montserrat"
    nt = b.get("kieu") == "nho-to"
    o = [_ps_chu("hieu", "Thương hiệu", "POLY STORE", 96, 500, 22, fb, "#FFFFFF", chan=272, gian=4)]
    y = 330
    if b.get("so"):
        so_mo = t.get("so_mo") or 7
        o.append(_ps_chu("so", "Số / chữ to mờ phía sau", b["so"], -200, W + 400, 760, tf, _ps_mau(t, "so_mau", "#FFFFFF") + "%02X" % round(255 * so_mo / 100),
                         tren=y + 390, nang=tn, canh="giua", co_dinh=False))
    c1, c2 = (54, 128) if nt else (92, 92)
    o.append(_ps_chu("t1", "Tiêu đề dòng 1", b.get("t1") or "", 60, 960, c1, tf, "#FFFFFF" if nt else mau, tren=y, nang=tn, canh="giua"))
    y += _ps_cao(tf, c1, tn, chu=b.get("t1")) + (18 if nt else 14)
    kw = {"sac": ["#" + str(t["bia_sac"][0]).lstrip("#"), "#" + str(t["bia_sac"][1]).lstrip("#")]} if nt and isinstance(t.get("bia_sac"), list) and len(t["bia_sac"]) == 2 else {}
    o.append(_ps_chu("t2", "Tiêu đề dòng 2", b.get("t2") or "", 60, 960, c2, tf, mau if nt else "#FFFFFF", tren=y, nang=tn, canh="giua", **kw))
    y += _ps_cao(tf, c2, tn, chu=b.get("t2")) + 34
    if b.get("mo"):
        ls = str(b["mo"]).replace("\r", "\n").split("\n")
        o.append(_ps_chu("mo", "Mô tả", "\n".join(ls), 110, 860, 38, "", "#FFFFFFEB", tren=y, nang=700, canh="giua", dong=max(2, len(ls))))
        y += _ps_cao("", 38, 700, chu=ls[-1]) + round(38 * 1.22) * (len(ls) - 1)
    top = max(y + 70, 760)
    may = b.get("may") if isinstance(b.get("may"), list) else ["may.png"]
    if len(may) >= 2:
        o.append(_sm_a("anh", "Ảnh máy trái (nền trong)", -330, top + 40, 930, 1060, xoay=-14, mau_xem="may-mau.png"))
        o.append(_sm_a("may_phai", "Ảnh máy phải (nền trong, nếu có)", 330, top + 140, W + 30, 1030, xoay=16, bo_qua=True, mau_xem="may-mau2.png"))
    else:
        l, r = int(b.get("may_trai") if b.get("may_trai") is not None else -40), int(b.get("may_phai") if b.get("may_phai") is not None else 260)
        o.append(_sm_a("anh", "Ảnh máy (nền trong)", l, top + 20, W + r - l, 1040, xoay=int(b.get("xoay") if b.get("xoay") is not None else -10),
                       mau_xem="may-mau.png"))
    return _ps_mau_ra(t, tid, o)


def story_mau_tg(t, tid):
    """Bìa tối giản (biaToiGian, theme Tối giản đen): nền đen, TÊN MÁY chữ mảnh to canh trái, 2 gạch ngắn kẹp 2–4 dòng mô tả nhỏ,
    ảnh cận 1 góc máy (cụm camera) rất to tràn góc dưới phải."""
    W, H = STORY_W, STORY_H
    b = (t.get("xem") or {}).get("bia_tg") or {}
    tf, tn = _ps_ff_nang(t.get("font_bia") or t.get("font_tieu_de"))
    fr, rn = _ps_ff_nang(t.get("font_thuong") or ["Avo"])
    x, y = int(b.get("x") or 210), 330
    h = b.get("hop") if isinstance(b.get("hop"), list) and len(b["hop"]) == 3 else [230, 560, 2600]
    o = [_sm_a("anh", "Ảnh cận máy (to, tràn góc)", h[0], h[1] + 180, h[2], H - h[1] - 180, rong=True, mau_xem="may-mau.png"),
         _ps_chu("hieu", "Thương hiệu", "POLY STORE", 96, 500, 22, "montserrat", "#FFFFFF", chan=272, gian=4),
         _ps_chu("ten", "Tên máy", b.get("ten") or "iPad Pro M4", x, W - x - 60, 128, tf, "#FFFFFF", tren=y, nang=tn)]
    y += _ps_cao(tf, 128, tn, chu=b.get("ten") or "iPad Pro M4") + 52
    mo = b.get("mo") if isinstance(b.get("mo"), list) else []
    if mo:
        o.append({"loai": "hcn", "x": x, "y": y, "w": 70, "h": 3, "mau": "#FFFFFF", "nhom": "mo"})
        y += 44
        for i, d in enumerate(mo[:4]):
            o.append(_ps_chu("mo%d" % (i + 1), "Mô tả %d" % (i + 1), d, x, 700, 32, fr, "#FFFFFF", chan=y + 30, nang=rn, nhom="mo"))
            y += 52
        y += 18
        o.append({"loai": "hcn", "x": x, "y": y, "w": 70, "h": 3, "mau": "#FFFFFF", "nhom": "mo"})
    return _ps_mau_ra(t, tid, o, "#000000")


PS_TIEM_BOT = 1260        # = TIEM_BOT của story-mau/ps/tao-nen-ps.py


def story_mau_tiem(t, tid):
    """Bìa tiệm vẽ tay (biaTiem): ảnh tiệm đúng loại máy ở trên (mép dưới lượn như mái hiên, viền nâu), dưới là giấy be: tiêu đề 2 dòng chữ
    tròn xanh lá 2 lớp viền (kem trong, nâu ngoài) + dòng nhỏ nâu, cả cụm giữa dải dưới."""
    W, H, cx = STORY_W, STORY_H, STORY_W // 2
    b = (t.get("xem") or {}).get("bia_tiem") or {}
    loai = b.get("loai") if _ps_tep(tid, "tiem-%s.png" % (b.get("loai") or "")) else "chung"
    tf = _ps_ff(t.get("font_bia") or t.get("font_tieu_de"))
    mau, nau, kem = _ps_mau(t, "bia_mau", _ps_mau(t, "bang", "#2F5B3B")), _ps_mau(t, "vien_nau", "#4A3631"), _ps_mau(t, "kem", "#F3EBDC")
    o = []
    if _ps_tep(tid, "tiem-%s.png" % loai):
        o.append(_sm_a("tiem", "Ảnh tiệm vẽ tay", 0, 0, W, PS_TIEM_BOT + 8, src="tiem-%s.png" % loai, trang_tri=True, bo_qua=True, phu=True))
    it = []
    for k, nh in (("t1", "Tiêu đề dòng 1"), ("t2", "Tiêu đề dòng 2")):
        if b.get(k):
            it.append([_ps_chu(k, nh, b[k], 60, 960, 88, tf, mau, tren=0, canh="giua", vien=kem, vien_co=9, vien2=nau, vien2_co=18),
                       _ps_cao(tf, 88, chu=b[k]) + 18, 6])
    if b.get("nho"):
        it.append([_ps_chu("nho", "Dòng nhỏ", b["nho"], 90, 900, 38, "montserrat", nau, tren=0, canh="giua"), _ps_cao("montserrat", 38, chu=b["nho"]), 0])
        if len(it) > 1:
            it[-2][2] = 20
    tong = sum(c[1] for c in it) + sum(c[2] for c in it[:-1])
    y = round((PS_TIEM_BOT + 12 + 1580) / 2 - tong / 2) + 9
    for c, cao, gap in it:
        a, _ = _sm_dinh(c.get("ff"), c.get("font") or 800)
        c["y"] = round(y - (0.06 + a) * c["co"])
        o.append(c)
        y += cao + gap
    return _ps_mau_ra(t, tid, o, "#D8BBAD")


def story_mau_bang(t, tid):
    """Bìa bảng xanh (biaBang): nền bảng phấn kẻ ô, dải giấy xé trắng có tên máy chữ tròn xanh + tab POLY STORE, ảnh máy giữa, nhãn cọ trắng
    (dung lượng · giá), dòng khuyến mãi trắng có *chữ vàng*, băng rôn trắng ghi giá phụ kiện (chữ có chân)."""
    W, H, cx = STORY_W, STORY_H, STORY_W // 2
    b = (t.get("xem") or {}).get("bia_bang") or {}
    xanh, tab = _ps_mau(t, "bx_chu", "#1F5A3A"), _ps_mau(t, "bx_tab", "#15432A")
    vang, den = _ps_mau(t, "bx_vang", _ps_mau(t, "vang", "#F2D13B")), _ps_mau(t, "bx_den", "#1B1B1B")
    tf, fr, fb = _ps_ff(t.get("font_tieu_de")), "alfa", "montserrat"      # băng rôn: chữ có chân đậm, số thẳng hàng (UTM Centur Bold)
    pt, pb = 302, 492
    o = [_sm_a("giay", "Giấy xé", -24, pt, W + 48, pb - pt, src="giay-xe.png", trang_tri=True, bo_qua=True, phu=True, nhom="dau"),
         _sm_c("ten", "Tên máy", b.get("ten") or "iPad Pro M1 - 11inch", 85, pt + 20, W - 170, pb - pt - 30, int(b.get("co") or 96), 800, xanh, ff=tf,
               canh="giua", giua_doc=True, nhom="dau")]
    if b.get("tab") != "":
        o.append(_sm_c("tab", "Tab", b.get("tab") or "POLY STORE", cx - 200, pt + 2 - 26, 400, 52, 24, 800, "#FFFFFF", ff=fb, canh="giua", nen=tab,
                       om=True, pad=30, bo=8, gian=4, nhom="dau"))
    y, y_anh = 1570, 1560
    if b.get("ruy"):
        o.append(_sm_a("ruy", "Băng rôn", 40, y - 150, W - 80, 150, src="ruy-bang.png", trang_tri=True, bo_qua=True, phu=True, nhom="ruy"))
        o.append(_sm_c("ruy_chu", "Băng rôn · chữ", b["ruy"], 150, y - 150 + 22, W - 300, 90, int(b.get("co_ruy") or 62), 800, den, ff=fr, canh="giua",
                       giua_doc=True, nhom="ruy"))
        y -= 172
        y_anh = y
    if b.get("km"):
        ckm = int(b.get("co_km") or 34)
        o.append(_ps_chu("km", "Dòng khuyến mãi (*chữ vàng*)", b["km"], 70, W - 140, ckm, fb, "#FFFFFF", chan=y, canh="giua", mau2=vang))
        y -= 62
        y_anh = y
    if b.get("nhan"):
        cn = int(b.get("co_nhan") or 34)
        try:
            nw = max(420, _sm_font(800, cn, fb).getlength(b["nhan"]) + 170)
        except Exception:
            nw = 520
        o.append(_sm_a("co", "Nhãn cọ", round(cx - nw / 2), y - 100, round(nw), 96, src="co-trang.png", trang_tri=True, bo_qua=True, phu=True, nhom="nhan"))
        o.append(_sm_c("nhan", "Nhãn cọ · chữ", b["nhan"], round(cx - nw / 2) + 40, y - 100, round(nw) - 80, 96, cn, 800, den, ff=fb, canh="giua",
                       giua_doc=True, nhom="nhan"))
        y_anh = y - 110
    o.append(_sm_a("anh", "Ảnh máy (nền trong)", 130, pb + 26, W - 260, y_anh - 14 - pb - 26, mau_xem=_ps_mau_xem(tid, b.get("anh"))))
    return _ps_mau_ra(t, tid, o, "#1E5A3B")


def story_mau_ct(t, tid):
    """Bìa ảnh thật chú thích tay (biaChuThich): nền xám tối có quầng sáng + hạt giấy, ảnh món đồ giữa trang, tiêu đề viết tay 2 dòng có gạch
    chân vẽ tay, các chú thích viết tay (tên + giá có 2 gạch chân) với mũi tên cong chỉ vào món (vị trí + nét vẽ tính sẵn trong chu-thich.json)."""
    W, H = STORY_W, STORY_H
    b = (t.get("xem") or {}).get("bia_ct") or {}
    j = read_json(os.path.join(STORY_MAU_DIR, "ps", tid, "chu-thich.json"), {}) or {}
    tay = _ps_ff(t.get("font_tay") or t.get("font_tieu_de"))
    mau = _ps_hex(b.get("mau") or t.get("tay_mau"), "#FFFFFF")
    dy = j.get("dy") or 206
    cy = (b.get("cy") or 720) + dy
    o = [_sm_a("anh", "Ảnh món đồ", 40, cy - 500, W - 80, 1000, mo_vien=40, mau_xem=_ps_mau_xem(tid, b.get("anh"))),
         _ps_chu("hieu", "Thương hiệu", "POLY STORE", int(t.get("bia_x") or 64), 500, 22, "montserrat", mau, chan=272, gian=4)]
    td = j.get("tieu") or {}
    for k, nh in (("t1", "Tiêu đề dòng 1"), ("t2", "Tiêu đề dòng 2")):
        if b.get(k) and td.get(k):
            o.append(_ps_chu(k, nh, b[k], td[k]["x"], W - 2 * td[k]["x"], td[k]["co"], tay, mau, tren=td[k]["tren"], nang=400, nhom="tieu" if k == "t2" else None))
    if b.get("nho") and td.get("nho"):
        o.append(_ps_chu("nho", "Dòng nhỏ", b["nho"], td["nho"]["x"], W - 2 * td["nho"]["x"], td["nho"]["co"], "montserrat", mau, tren=td["nho"]["tren"]))
    for n in j.get("nhan") or []:
        canh = {"phai": "phai", "giua": "giua"}.get(n.get("can"), "trai")
        x, w = n["x"] - (8 if canh == "phai" else 0), n["w"] + 8
        if n.get("chu"):
            o.append(_ps_chu(n["k"], "Chú thích %s · chữ" % n["k"][2:], n["chu"], x, w, n["co"], tay, mau, tren=n["tren"], nang=400, canh=canh, nhom=n["k"],
                             dong=n["chu"].count("\n") + 1))
        if n.get("gia"):
            o.append(_ps_chu(n["k"] + "_gia", "Chú thích %s · giá" % n["k"][2:], n["gia"], x, w, n["co"], tay, mau, tren=n["gia_tren"], nang=400, canh=canh,
                             nhom=n["k"]))
    for p in j.get("png") or []:
        if _ps_tep(tid, p["ten"]):
            o.append(_sm_a(p["k"], "Nét vẽ tay", p["x"], p["y"], p["w"], p["h"], src=p["ten"], trang_tri=True, bo_qua=True, phu=True, nhom=p.get("nhom")))
    for x in o:
        if x.get("nhom") is None:
            x.pop("nhom", None)
    return _ps_mau_ra(t, tid, o, "#131313")


PS_BIA = {"bia_sp": story_mau_glass, "bia_anh": story_mau_anh, "bia_khung": story_mau_khung, "bia_tn": story_mau_tn, "bia_tg": story_mau_tg,
          "bia_tiem": story_mau_tiem, "bia_bang": story_mau_bang, "bia_ct": story_mau_ct}


def story_mau_ps():
    """Mẫu story sinh từ kho theme Photoshop (đọc theme-ps/*/theme.json mỗi lần, theme mới / sửa là có ngay)."""
    goc = os.path.join(APP, "theme-ps")
    out = []
    for tid in sorted(os.listdir(goc)) if os.path.isdir(goc) else []:
        t = read_json(os.path.join(goc, tid, "theme.json"), None)
        if not isinstance(t, dict) or not t.get("id"):
            continue
        if t.get("dong_co") is False:       # theme giữ kiểu bài kênh ("Noel · Kiểu Poly" 27/11): không có bìa riêng -> không làm mẫu story
            continue
        if "_noel.jsx" in (t.get("them") or []) and t["id"] == tid:
            try:
                out.append(story_mau_noel(t, tid))
                continue
            except Exception:
                log("story mau noel %s loi: %s" % (tid, traceback.format_exc()))
        bia = next((k for k in PS_BIA if k in (t.get("xem") or {})), None)
        if bia and t["id"] == tid:
            try:
                out.append(PS_BIA[bia](t, tid))
                continue
            except Exception:
                log("story mau ps %s loi: %s" % (tid, traceback.format_exc()))
        nen = _ps_hex(t.get("nen"), "#121212")
        sang = _ps_sang(nen)
        vang = _ps_hex(t.get("vang"), "#FFD60A")
        do = _ps_hex(t.get("do"), "#E23B32")
        chinh = "#1C1917" if sang else "#FFFFFF"
        phu = _ps_hex(t.get("bia_mau_phu"), "#44403C" if sang else "#E5E7EB")
        tieu = _ps_hex(t.get("bia_mau"), do if sang else vang)
        if sang and not _ps_hex(t.get("bia_mau"), ""):
            tieu = do
        kinh = t.get("nen_kieu") == "kinh"
        if kinh and not _ps_sang(tieu) and _ps_hex(t.get("bia_mau"), ""):
            # theme ảnh thật nền sáng (chữ tối): nền story sáng, ảnh nền không làm tối
            nen, sang, chinh = "#EFEEEC", True, "#1C1917"
            phu = _ps_hex(t.get("bia_mau_phu"), "#44403C")
        tren = _ps_hex(t.get("bia_mau_tren"), chinh)
        if isinstance(t.get("pill"), list) and len(t["pill"]) == 2:
            pn, pc = _ps_hex(t["pill"][0], vang), _ps_hex(t["pill"][1], nen)
        else:                               # theme không có màu nhãn: nhãn màu tiêu đề, chữ trắng / đen theo độ sáng
            pn = tieu
            pc = "#141414" if _ps_sang(pn) else "#FFFFFF"
        ff_tieu = _ps_ff(t.get("font_tieu_de") or t.get("font_kicker") or t.get("font_than"))
        ff_than = _ps_ff(t.get("font_than"))
        o = []
        if kinh:
            o.append(_sm_a("nen_anh", "Ảnh nền (trống = ảnh máy làm mờ)", 0, 0, 1080, 1920, phu=True, bo_qua=True, nguon="anh",
                           mo=int(min(60, max(10, (t.get("anh_mo") or 20) * 1.6))),
                           toi=0 if sang else int(min(80, max(15, t.get("anh_toi") or t.get("bia_toi") or 45)))))
        else:
            the = _ps_hex(t.get("the"), "")
            if the and the.lower() != nen.lower():
                o.append({"loai": "hcn", "x": 60, "y": 975, "w": 960, "h": 540, "mau": the, "bo": 40})
        if "noel" in t["id"]:               # tuyết rơi như phần Noel của theme
            for i, (x, y, rr) in enumerate(((70, 300, 9), (1010, 280, 6), (40, 560, 7), (1035, 640, 10), (95, 900, 6), (990, 930, 8),
                                            (60, 1250, 8), (1020, 1300, 6), (130, 1560, 7), (950, 1580, 9), (520, 255, 5), (300, 1600, 6))):
                o.append({"loai": "tron", "x": x, "y": y, "r": rr, "mau": "#FFFFFFb3" if not sang else "#C9C2B5"})
        o += [
            _sm_c("kicker", "Dòng nhỏ", "POLY STORE", 90, 270, 900, 56, 36, 800, tren, canh="giua", ff=ff_than, dien=True),
            _sm_c("dong_tren", "Dòng trên", "iPad", 90, 330, 900, 84, 66, 800, chinh, canh="giua", ff=ff_than),
            _sm_c("tieu_de", "Tiêu đề to", "GEN 11", 40, 405, 1000, 210, 200, 800, tieu, canh="giua", ff=ff_tieu),
            _sm_c("phu", "Dòng phụ", "Rẻ, nhẹ, bền", 90, 615, 900, 70, 52, 500, phu, canh="giua"),
            _sm_c("cau", "Câu chính", "Đủ cho con học online", 90, 685, 900, 86, 62, 800, chinh, canh="giua", ff=ff_than),
            _sm_c("so1", "Thông số 1", "A16", 90, 790, 430, 100, 92, 400, chinh, canh="giua", ff="anton"),
            _sm_c("nhan1", "Nhãn 1", "Chip mạnh", 145, 895, 320, 64, 36, 700, pc, canh="giua", nen=pn, om=True, pad=26, bo=32),
            _sm_c("so2", "Thông số 2", "128GB", 560, 790, 430, 100, 92, 400, chinh, canh="giua", ff="anton"),
            _sm_c("nhan2", "Nhãn 2", "Bộ nhớ", 615, 895, 320, 64, 36, 700, pc, canh="giua", nen=pn, om=True, pad=26, bo=32),
            _sm_a("anh", "Ảnh máy", 90, 990, 900, 510, bo=24),
            _sm_c("cuoi", "Dòng cuối", "Máy likenew, có sẵn tại POLY STORE", 60, 1512, 960, 56, 34, 700, phu, canh="giua", dien=True)]
        mt = int(os.path.getmtime(os.path.join(goc, tid, "theme.json")))
        out.append({"id": "ps-" + t["id"], "ten": "Theme · " + str(t.get("ten") or t["id"]), "nen": nen, "nhom": "ps", "o": o, "t": mt})
    return out


def story_mau_ds(may=None):
    ds = [dict(m, san=True, nhom=m.get("nhom") or ("fb" if m["id"].startswith("fb-") else "co-ban")) for m in STORY_MAU_SAN]
    try:
        ps = [dict(m, san=True) for m in story_mau_ps()]
        ds = [m for m in ps if m.get("nhom") == "noel"] + ds + [m for m in ps if m.get("nhom") != "noel"]      # mùa Noel: mẫu Noel lên đầu
    except Exception:
        log("story mau ps loi: " + traceback.format_exc())
    try:
        ds = [dict(m, san=True) for m in story_mau_decor()] + ds        # ✨ ảnh của fen + decor (17/11) lên đầu
    except Exception:
        log("story mau decor loi: " + traceback.format_exc())
    d = STORY_MAU_DIR
    for ten in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        m = read_json(os.path.join(d, ten, "mau.json"), None) if not ten.startswith("_") and ten != "fonts" else None
        if isinstance(m, dict) and m.get("id") == ten:
            ds.append(dict(m, san=False, nhom="fen"))
    return ds


def story_mau_tim(mid):
    return next((m for m in story_mau_ds() if m["id"] == mid), None)


SM_XEM_BAN = 2       # đổi cách vẽ ảnh xem trước (16/11: chữ sọc kẹo, xoay ảnh, khối mờ dần) -> vẽ lại ảnh nhỏ


def story_mau_ra(m):
    """Mẫu gửi cho trang: tên, các ô điền (ảnh / chữ) + chữ mẫu, đường ảnh xem trước."""
    o = [{"k": x["k"], "loai": x["loai"], "nhan": x.get("nhan") or x["k"], "mac": x.get("mac") or "", "dong": x.get("dong") or 1,
          "bo_qua": bool(x.get("bo_qua")), "dien": bool(x.get("dien"))} for x in m["o"]
         if x.get("k") and x["loai"] in ("anh", "chu") and not x.get("co_dinh") and not x.get("src")]
    tep = "/api/story-mau/tep/%s/" % m["id"]
    t = int(m.get("t") or 1)
    phang = isinstance(m.get("nen"), str) and m["nen"].startswith("#")
    ve = {"vung": m.get("vung") or None, "nen": m["nen"] if phang else (m.get("nen_mau") or ""),
          "nen_url": "" if phang else (_sm_decor_url(m["nen_tep"]) if str(m.get("nen_tep") or "").startswith("decor/") else tep + (m.get("nen_tep") or "nen.jpg") + "?t=%d" % t),
          "o": [dict({k: v for k, v in x.items() if k != "src"}, **({"src_url": _sm_decor_url(x["src"]) if str(x["src"]).startswith("decor/") else
                                                                   tep + x["src"] + ("?t=%d" % t if m["id"].startswith("ps-") else "")}
                                                                  if x.get("src") else {})) for x in m["o"]]}
    return {"id": m["id"], "ten": m.get("ten") or m["id"], "san": m.get("san", True), "nhom": m.get("nhom") or "", "o": o, "ve": ve, "tk": bool(m.get("tk")),
            "v": int(m.get("v") or 0), "xem": "/api/story-mau/xem/%s?t=%d&v=%d" % (m["id"], t, SM_XEM_BAN)}


def _sm_anh_data(v):
    from PIL import Image
    if not v:
        return None
    try:
        if isinstance(v, str) and v.startswith("data:"):
            raw = base64.b64decode(v.split(",", 1)[1])
            if len(raw) > 25 * 1024 * 1024:
                return None
            im = Image.open(io.BytesIO(raw))
            im.load()
            return im
    except Exception:
        return None
    return None


def _sm_bo_goc(im, r):
    """Bo góc ảnh RGBA."""
    from PIL import Image, ImageDraw
    if not r:
        return im
    mk = Image.new("L", im.size, 0)
    ImageDraw.Draw(mk).rounded_rectangle((0, 0, im.width - 1, im.height - 1), r, fill=255)
    a = im.getchannel("A") if im.mode == "RGBA" else Image.new("L", im.size, 255)
    from PIL import ImageChops
    im = im.convert("RGBA")
    im.putalpha(ImageChops.multiply(a, mk))
    return im


def _sm_xuong_dong(d, chu, font, w, sach=None, gian=0):
    out = []
    do = lambda t: d.textlength(t, font=font) + gian * len(t)
    for doan in str(chu).split("\n"):
        tu, dong = doan.split(" "), ""
        for t in tu:
            thu = (dong + " " + t).strip()
            if do(sach(thu) if sach else thu) <= w or not dong:
                dong = thu
            else:
                out.append(dong)
                dong = t
        out.append(dong)
    return out


def _sm_rgba(v):
    """#rgb / #rrggbb / #rrggbbaa -> (r, g, b, a)."""
    v = str(v or "").lstrip("#")
    if len(v) == 3:
        v = "".join(c * 2 for c in v)
    try:
        return (int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16), int(v[6:8], 16) if len(v) >= 8 else 255)
    except ValueError:
        return (255, 255, 255, 255)


def _sm_doan(l, st, nhan):
    if not nhan:
        return [(l, 0)]
    out = []
    for j, p in enumerate(l.split("*")):
        if j:
            st ^= 1
        if p:
            out.append((p, st))
    return out


def _sm_chu(im, d, x, chu):
    """Vẽ 1 ô chữ: xuống dòng trong khung, tự thu nhỏ tới khi vừa (tối đa x["dong"] dòng), canh trái / giữa / phải, nền bo góc.
    Mẫu Noel (16/11): mau2 = màu chữ trong *dấu sao*, soc = sọc kẹo chéo trên chữ, lech = bóng cứng lệch, vach = 3 tia cạnh dòng đầu,
    ke = vạch kẻ sau dòng cuối. Mẫu theo theme Photoshop (16/11): gian = giãn chữ (px), khung = viền nền chữ, vien_co = độ dày viền chữ,
    sac = [màu trái, màu phải] chữ chuyển sắc, màu có độ trong (#rrggbbaa: số to mờ, nền nhãn kính). Cùng cách vẽ với khung design trình duyệt."""
    from PIL import Image, ImageDraw, ImageChops
    chu = str(chu or "").strip()
    if not chu:
        return
    nhan = bool(x.get("mau2"))
    sach = (lambda t: t.replace("*", "")) if nhan else None
    gian = int(x.get("gian") or 0)
    sac = x.get("sac") if isinstance(x.get("sac"), list) and len(x["sac"]) == 2 else None
    trong = any(len(str(x.get(k) or "")) == 9 for k in ("mau", "mau2", "nen", "bong", "khung", "vien", "to", "vien2"))
    goc = im
    if trong:                                     # màu có độ trong: vẽ lớp riêng rồi trộn (ImageDraw ghi đè chứ không trộn)
        im = Image.new("RGBA", goc.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
    pad = int(x.get("pad") or 0)
    w, h = x["w"] - 2 * pad, x["h"]
    co, toi_da = int(round(x["co"])), max(1, int(x.get("dong") or 1))
    while True:
        f = _sm_font(x.get("font") or 700, co, x.get("ff"))
        ls = _sm_xuong_dong(d, chu, f, w, sach, gian)
        cao = co * 1.22
        if (len(ls) <= toi_da and len(ls) * cao <= h + 2 and max(d.textlength(sach(l) if sach else l, font=f) + gian * len(sach(l) if sach else l) for l in ls) <= w) \
                or co <= max(14, x["co"] * 0.45):
            break
        co -= 2
    ls = ls[:toi_da]
    rong_d = lambda l: d.textlength(sach(l) if sach else l, font=f) + gian * len(sach(l) if sach else l)
    rong = max(rong_d(l) for l in ls)
    tong = len(ls) * cao
    canh = x.get("canh") or "trai"
    if x.get("nen"):
        bw = (rong + 2 * pad) if x.get("om") else x["w"]
        bh = max(tong + pad * 0.9, co * 1.5) if x.get("om") else h
        bx = x["x"] + ((x["w"] - bw) / 2 if canh == "giua" and x.get("om") else (x["w"] - bw if canh == "phai" and x.get("om") else 0))
        by = x["y"] + (h - bh) / 2 if not x.get("om") else x["y"]
        d.rounded_rectangle((bx, by, bx + bw, by + bh), x.get("bo") or 0, fill=x["nen"])
        if x.get("khung"):                        # nhãn viền (thông số bìa Glass)
            d.rounded_rectangle((bx + 1, by + 1, bx + bw - 1, by + bh - 1), max(0, (x.get("bo") or 0) - 1), outline=x["khung"], width=2)
        y0 = by + (bh - tong) / 2
        lx0, lw = bx + pad, bw - 2 * pad
    else:
        y0 = x["y"] + ((h - tong) / 2 if x.get("giua_doc") else 0)
        lx0, lw = x["x"] + pad, w
    dong, st = [], 0
    for i, l in enumerate(ls):
        tw = rong_d(l)
        lx = lx0 + ((lw - tw) / 2 if canh == "giua" else (lw - tw if canh == "phai" else 0))
        ly = y0 + i * cao + (cao - co * 1.1) / 2
        dong.append((l, tw, lx, ly, _sm_doan(l, st, nhan)))
        if nhan:
            st = (st + l.count("*")) % 2

    def chay(dd, lch, mau=None, **k):
        _, _, lx, ly, ps = lch
        px = lx
        for t, a in ps:
            m = mau or (x["mau2"] if a else (x.get("mau") or "#ffffff"))
            if gian:
                for ch in t:
                    dd.text((px, ly), ch, font=f, fill=m, **k)
                    px += dd.textlength(ch, font=f) + gian
            else:
                dd.text((px, ly), t, font=f, fill=m, **k)
                px += dd.textlength(t, font=f)
    if x.get("to"):                               # vạch tô (bút dạ quang) nửa dưới dòng chữ, nằm sau chữ (bìa Ảnh thật · Nền sáng)
        hb = f.getbbox("H")
        cap = hb[3] - hb[1]
        for l, tw, lx, ly, ps in dong:
            d.rectangle((lx - 12, ly + hb[3] - cap * 0.5, lx + tw + 12, ly + hb[3] + 8), fill=x["to"])
    if x.get("bong") and x.get("lech"):          # bóng cứng lệch (tiêu đề Noel)
        for lch in dong:
            l, tw, lx, ly, ps = lch
            chay(d, (l, tw, lx + x["lech"], ly + x["lech"], ps), x["bong"])
    elif x.get("bong"):                           # bóng chữ (Pillow: lệch xuống, không nhoè)
        for lch in dong:
            l, tw, lx, ly, ps = lch
            chay(d, (l, tw, lx, ly + max(2, co * 0.06), ps), x["bong"])
    vien = {"stroke_width": int(x.get("vien_co") or max(2, int(co * 0.06))), "stroke_fill": x["vien"]} if x.get("vien") else {}
    if x.get("vien2"):                            # viền ngoài (chữ tròn 2 lớp viền, bìa Tiệm vẽ tay)
        for lch in dong:
            chay(d, lch, x["vien2"], stroke_width=int(x.get("vien2_co") or co * 0.2), stroke_fill=x["vien2"])
    if x.get("soc") or sac:                       # sọc kẹo / chuyển sắc: vẽ chữ lớp riêng, màu chỉ hiện trong nét chữ
        if vien:
            for lch in dong:
                chay(d, lch, x["vien"], **vien)
        L = Image.new("RGBA", im.size, (0, 0, 0, 0))
        dl = ImageDraw.Draw(L)
        for lch in dong:
            chay(dl, lch)
        bx0 = min(c[2] for c in dong) - 10
        bw0 = max(c[2] + c[1] for c in dong) + 10 - bx0
        if sac:
            a1, a2 = _sm_rgba(sac[0]), _sm_rgba(sac[1])
            g = Image.linear_gradient("L").rotate(90, expand=True).resize((max(1, int(bw0)), max(1, int(tong + 20))))
            S0 = Image.composite(Image.new("RGBA", g.size, a2), Image.new("RGBA", g.size, a1), g)
            S = Image.new("RGBA", im.size, (0, 0, 0, 0))
            S.paste(S0, (int(bx0), int(y0 - 10)))
            S.putalpha(ImageChops.multiply(S.getchannel("A"), L.getchannel("A")))
            im.alpha_composite(S)
        else:
            k = max((bw0 + 60) / 1200, (co * 0.75 + 40) / 300, 0.35)
            b, kh = 26 * k, 58 * k
            S = Image.new("RGBA", im.size, (0, 0, 0, 0))
            ds = ImageDraw.Draw(S)
            mau_s = _sm_rgba(x["soc"])
            xx = bx0 - tong - kh
            while xx < bx0 + bw0 + kh:
                ds.polygon([(xx, y0 + tong), (xx + b, y0 + tong), (xx + b + tong, y0), (xx + tong, y0)], fill=mau_s)
                xx += kh
            S.putalpha(ImageChops.multiply(S.getchannel("A"), L.getchannel("A")))
            im.alpha_composite(L)
            im.alpha_composite(S)
        d = ImageDraw.Draw(im)
    else:
        for lch in dong:
            chay(d, lch, **vien)
    for l, tw, lx, ly, ps in dong:
        if x.get("gach"):
            gy = ly + co * 0.62
            d.line((lx - 4, gy, lx + tw + 4, gy), fill=x.get("mau") or "#ffffff", width=max(2, co // 12))
    tam = lambda lch: lch[3] + co * 0.56
    if x.get("vach") and dong:                    # 3 tia cạnh tiêu đề (noelVach)
        k = co / 150
        l, tw, lx, ly, ps = dong[0]
        x1 = lx + tw + 30 * k
        for i in (-1, 0, 1):
            g = math.radians(i * 26)
            y1 = tam(dong[0]) + i * 16 * k
            d.line((x1, y1, x1 + math.cos(g) * 38 * k, y1 + math.sin(g) * 38 * k), fill=x["vach"], width=max(2, round(7 * k)))
    if x.get("ke") and dong:                      # kẻ ngang sau dòng ưu đãi
        l, tw, lx, ly, ps = dong[-1]
        a, b = lx + tw + co * 0.7, min(x["x"] + x["w"], lx + tw + co * 7.7)
        t = max(2, round(co * 0.1))
        if b > a + 10:
            d.rectangle((a, tam(dong[-1]) - t / 2, b, tam(dong[-1]) + t / 2), fill=x["ke"])
    if trong:
        goc.alpha_composite(im)


def _sm_dan(im, a, x, y):
    """Dán ảnh RGBA lên im tại (x, y), phần thò ra ngoài khung (toạ độ âm / quá mép) cắt bỏ (Pillow cũ không nhận toạ độ âm)."""
    x, y = int(x), int(y)
    l, t = max(0, -x), max(0, -y)
    r, b = min(a.width, im.width - x), min(a.height, im.height - y)
    if r <= l or b <= t:
        return
    im.alpha_composite(a.crop((l, t, r, b)) if (l, t, r, b) != (0, 0, a.width, a.height) else a, (x + l, y + t))


def _sm_anh(im, x, anh, nho=False):
    from PIL import Image, ImageDraw
    if anh is None and (x.get("bo_qua") or not nho):
        return
    d = ImageDraw.Draw(im)
    if x.get("the"):
        d.rounded_rectangle((x["x"], x["y"], x["x"] + x["w"], x["y"] + x["h"]), x.get("bo") or 0, fill=x["the"])
    if anh is None:
        if not x.get("the"):
            lop = Image.new("RGBA", im.size, (0, 0, 0, 0))
            ImageDraw.Draw(lop).rounded_rectangle((x["x"], x["y"], x["x"] + x["w"], x["y"] + x["h"]), x.get("bo") or 0, fill=(0, 0, 0, 70))
            im.alpha_composite(lop)
            d = ImageDraw.Draw(im)
        f = _sm_font(500, 34)
        t = "Ảnh: " + (x.get("nhan") or "")
        d.text((x["x"] + (x["w"] - d.textlength(t, font=f)) / 2, x["y"] + x["h"] / 2 - 20), t, font=f, fill="#8a8a8a")
        return
    pad = x.get("pad") or 0
    bw, bh = int(x["w"] - 2 * pad), int(x["h"] - 2 * pad)
    a = anh.convert("RGBA")
    if x.get("mo") or x.get("toi"):          # làm mờ / tối (nền kiểu kính của theme Photoshop)
        from PIL import ImageFilter
        k0 = max(bw / a.width, bh / a.height) if x.get("phu") else min(bw / a.width, bh / a.height)
        a = a.resize((max(1, round(a.width * k0)), max(1, round(a.height * k0))), Image.LANCZOS)
        if x.get("mo"):
            a = a.filter(ImageFilter.GaussianBlur(x["mo"]))
        if x.get("toi"):
            a = Image.alpha_composite(a, Image.new("RGBA", a.size, (0, 0, 0, int(255 * min(90, x["toi"]) / 100))))
    if x.get("rong"):       # theo bề ngang khung, canh trên (ảnh cận máy tràn xuống, bìa Tối giản)
        k = bw / a.width
        a = a.resize((max(1, round(a.width * k)), max(1, round(a.height * k))), Image.LANCZOS)
        px, py = pad + (bw - a.width) // 2, pad
    else:                   # phủ kín khung (cắt bớt) / vừa trong khung; zoom + vị trí ax / ay như tkAnhDo của trình duyệt
        z = max(1.0, min(4.0, (x.get("zoom") or 100) / 100.0))
        k = (max(bw / a.width, bh / a.height) if x.get("phu") else min(bw / a.width, bh / a.height)) * z
        a = a.resize((max(1, round(a.width * k)), max(1, round(a.height * k))), Image.LANCZOS)
        ux = (x["ax"] if x.get("ax") is not None else 500) / 1000.0
        uy = (x["ay"] if x.get("ay") is not None else (1000 if x.get("day") else 500)) / 1000.0
        l = int((a.width - bw) * ux) if a.width > bw else 0
        t = int((a.height - bh) * uy) if a.height > bh else 0
        if a.width > bw or a.height > bh:      # to hơn khung: cắt phần thừa
            a = a.crop((l, t, l + min(bw, a.width), t + min(bh, a.height)))
        px = pad + (int((bw - a.width) * ux) if a.width < bw else 0)
        py = pad + (int((bh - a.height) * uy) if a.height < bh else 0)
    a = _sm_bo_goc(a, max(0, (x.get("bo") or 0) - pad // 2) if x.get("phu") or not x.get("the") else 0)
    mv = int(x.get("mo_vien") or 0)
    if mv and a.width > 4 * mv and a.height > 4 * mv:       # mép ảnh mờ dần vào nền (ảnh món đồ bìa Chú thích tay)
        from PIL import ImageChops, ImageFilter
        mk = Image.new("L", a.size, 0)
        ImageDraw.Draw(mk).rectangle((mv, mv, a.width - mv, a.height - mv), fill=255)
        a.putalpha(ImageChops.multiply(a.getchannel("A"), mk.filter(ImageFilter.GaussianBlur(mv / 2))))
    px, py = int(px), int(py)       # day: sát đáy khung (ay mặc định 1000)
    if x.get("xoay"):           # xoay quanh tâm khung (kẹo gậy, dây đèn mẫu Noel); trình duyệt xoay chiều kim đồng hồ
        k = Image.new("RGBA", (max(int(x["w"]), a.width), max(int(x["h"]), a.height)), (0, 0, 0, 0))
        _sm_dan(k, a, px + (k.width - int(x["w"])) // 2, py + (k.height - int(x["h"])) // 2)
        k = k.rotate(-x["xoay"], resample=Image.BICUBIC, expand=True)
        _sm_dan(im, k, x["x"] + x["w"] / 2 - k.width / 2, x["y"] + x["h"] / 2 - k.height / 2)
        return
    _sm_dan(im, a, x["x"] + px, x["y"] + py)


def story_mau_ve(m, chu=None, anh=None, nho=False):
    """Vẽ 1 mẫu. chu = {ô: chữ} (thiếu thì chữ mẫu khi nho=True, không thì để trống), anh = {ô: PIL Image}."""
    from PIL import Image, ImageDraw, ImageChops
    chu, anh = chu or {}, anh or {}
    nen = m.get("nen")
    if isinstance(nen, str) and nen.startswith("#"):
        im = Image.new("RGBA", (STORY_W, STORY_H), nen)
    else:
        f = _sm_tep_duong(m["id"], m.get("nen_tep") or "nen.jpg")
        im = Image.open(f).convert("RGBA") if f and os.path.isfile(f) else Image.new("RGBA", (STORY_W, STORY_H), m.get("nen_mau") or "#222222")
        if im.size != (STORY_W, STORY_H):       # phủ kín 9:16, cắt giữa (như trình duyệt)
            k = max(STORY_W / im.width, STORY_H / im.height)
            im = im.resize((max(STORY_W, round(im.width * k)), max(STORY_H, round(im.height * k))), Image.LANCZOS)
            l, t = (im.width - STORY_W) // 2, (im.height - STORY_H) // 2
            im = im.crop((l, t, l + STORY_W, t + STORY_H))
    d = ImageDraw.Draw(im)

    def co_anh(k):
        y = next((y for y in m["o"] if y["loai"] == "anh" and y.get("k") == k), None)
        return bool(y) and (anh.get(k) is not None or (nho and bool(y.get("mau_xem")) and bool(_sm_tep_duong(m["id"], y["mau_xem"]))))
    for x in m["o"]:
        if (x.get("chi_khi_co") and not co_anh(x["chi_khi_co"])) or (x.get("chi_khi_trong") and x["loai"] != "chu" and co_anh(x["chi_khi_trong"])):
            continue
        if x["loai"] == "hcn" and x.get("mo_dan"):          # khối mờ dần lên trên (lớp tối dưới ảnh thật mẫu Noel)
            r, g, b, a = _sm_rgba(x.get("mau") or "#000000")
            hh, ww = max(1, int(x["h"])), max(1, int(x["w"]))
            grad = Image.linear_gradient("L").resize((ww, hh))
            lop = Image.new("RGBA", (ww, hh), (r, g, b, 255))
            lop.putalpha(grad.point(lambda v: v * a // 255))
            if x.get("bo"):
                mk = Image.new("L", (ww, hh), 0)
                ImageDraw.Draw(mk).rounded_rectangle((0, 0, ww - 1, hh - 1), x["bo"], fill=255)
                lop.putalpha(ImageChops.multiply(lop.getchannel("A"), mk))
            _sm_dan(im, lop, x["x"], x["y"])
            d = ImageDraw.Draw(im)
        elif x["loai"] in ("tron", "hcn") and len(str(x.get("mau") or "")) == 9:      # màu có độ trong: vẽ lớp riêng rồi trộn
            lop = Image.new("RGBA", im.size, (0, 0, 0, 0))
            dl = ImageDraw.Draw(lop)
            if x["loai"] == "tron":
                dl.ellipse((x["x"] - x["r"], x["y"] - x["r"], x["x"] + x["r"], x["y"] + x["r"]), fill=x["mau"])
            else:
                dl.rounded_rectangle((x["x"], x["y"], x["x"] + x["w"], x["y"] + x["h"]), x.get("bo") or 0, fill=x["mau"])
            im.alpha_composite(lop)
            d = ImageDraw.Draw(im)
        elif x["loai"] == "tron":
            d.ellipse((x["x"] - x["r"], x["y"] - x["r"], x["x"] + x["r"], x["y"] + x["r"]), fill=x["mau"])
        elif x["loai"] == "hcn":
            d.rounded_rectangle((x["x"], x["y"], x["x"] + x["w"], x["y"] + x["h"]), x.get("bo") or 0, fill=x["mau"])
        elif x["loai"] == "anh":
            a = anh.get(x["k"])
            if a is None and x.get("nguon"):
                a = anh.get(x["nguon"])
            if a is None and nho and x.get("mau_xem"):       # ảnh nhỏ của mẫu: ô ảnh trống thì dùng ảnh máy mẫu (nếu máy có)
                f = _sm_tep_duong(m["id"], x["mau_xem"])
                try:
                    a = Image.open(f) if f and os.path.isfile(f) else None
                except Exception:
                    a = None
            if a is None and x.get("src"):
                f = _sm_tep_duong(m["id"], x["src"])
                try:
                    a = Image.open(f) if f and os.path.isfile(f) else None
                except Exception:
                    a = None
            _sm_anh(im, x, a, nho)
            d = ImageDraw.Draw(im)
        elif x["loai"] == "chu":
            if x.get("chi_khi_trong") and anh.get(x["chi_khi_trong"]) is not None:
                continue
            v = chu.get(x["k"])
            _sm_chu(im, d, x, x.get("mac") if (not v and (nho or x.get("co_dinh"))) else v)
    return im.convert("RGB")


def story_mau_xem(mid):
    """Ảnh xem trước nhỏ (chữ mẫu), nhớ ở story-mau/_xem/."""
    m = story_mau_tim(mid)
    if not m:
        raise ValueError("Không thấy mẫu")
    d = os.path.join(STORY_MAU_DIR, "_xem")
    f = os.path.join(d, "%s-%d-v%d.jpg" % (mid, int(m.get("t") or 1), SM_XEM_BAN))
    if not os.path.isfile(f):
        os.makedirs(d, exist_ok=True)
        im = story_mau_ve(m, nho=True)
        im.thumbnail((360, 640))
        im.save(f, "JPEG", quality=84)
    with open(f, "rb") as fh:
        return fh.read()


def _sm_thu_muc(may):
    if may:
        return os.path.join(STORY_MAU_DIR, "_khach", re.sub(r"[^\w-]", "", str(may))[:40])
    return os.path.join(CFG.get("thu_muc_lam_viec") or APP, "Story", time.strftime("%Y-%m"))


def story_mau_lam(data, may=None):
    try:
        from PIL import Image  # noqa
    except ImportError:
        raise ValueError("Máy này chưa có Pillow (thư viện ảnh của Python) nên chưa làm được ảnh story")
    m = story_mau_tim(str(data.get("id") or ""))
    if not m:
        raise ValueError("Không thấy mẫu này")
    bo_emoji = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]")      # font không có emoji: bỏ, khỏi ra ô vuông
    chu = {str(k): bo_emoji.sub("", str(v)).strip()[:600] for k, v in (data.get("chu") or {}).items()}
    anh = {}
    for k, v in (data.get("anh") or {}).items():
        a = _sm_anh_data(v)
        if v and a is None:
            raise ValueError("Ảnh ở ô %s không đọc được (gửi ảnh JPG / PNG dưới 25MB)" % k)
        anh[str(k)] = a
    for x in m["o"]:
        if x["loai"] == "anh" and not x.get("bo_qua") and not x.get("src") and anh.get(x["k"]) is None:
            raise ValueError("Gắn ảnh vào ô \"%s\" trước" % (x.get("nhan") or x["k"]))
    im = story_mau_ve(m, chu, anh)
    d = _sm_thu_muc(may)
    os.makedirs(d, exist_ok=True)
    ten = "story-%s-%s.jpg" % (time.strftime("%Y%m%d-%H%M%S"), m["id"])
    f = os.path.join(d, ten)
    im.save(f, "JPEG", quality=92, optimize=True)
    log("story mau %s -> %s" % (m["id"], f))
    b = io.BytesIO()
    im.save(b, "JPEG", quality=88)
    return {"ten": ten, "anh": "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode("ascii"), "thu_muc": "" if may else d}


def story_mau_them(data):
    """Fen thêm mẫu: {ten, nen: ảnh (data URL), bo_cuc, chu: "trang" | "den"}. Ảnh nền cắt vừa 9:16 1080×1920."""
    from PIL import Image
    ten = short(str(data.get("ten") or "").strip(), 40)
    if not ten:
        raise ValueError("Đặt tên cho mẫu")
    bc = data.get("bo_cuc") if data.get("bo_cuc") in [a for a, _, _ in STORY_BO_CUC] else "anh-giua"
    a = _sm_anh_data(data.get("nen"))
    if a is None:
        raise ValueError("Chọn ảnh nền (JPG / PNG, nên dọc 9:16)")
    a = a.convert("RGB")
    k = max(STORY_W / a.width, STORY_H / a.height)
    a = a.resize((max(STORY_W, round(a.width * k)), max(STORY_H, round(a.height * k))), Image.LANCZOS)
    l, t = (a.width - STORY_W) // 2, (a.height - STORY_H) // 2
    a = a.crop((l, t, l + STORY_W, t + STORY_H))
    mid = "f" + uuid.uuid4().hex[:8]
    d = os.path.join(STORY_MAU_DIR, mid)
    os.makedirs(d, exist_ok=True)
    a.save(os.path.join(d, "nen.jpg"), "JPEG", quality=92)
    m = {"id": mid, "ten": ten, "nen": "anh", "bo_cuc": bc, "chu": "den" if data.get("chu") == "den" else "trang",
         "o": _sm_mau_bo_cuc(bc, data.get("chu")), "t": int(now())}
    write_json(os.path.join(d, "mau.json"), m)
    log("story mau them %s (%s, %s)" % (mid, ten, bc))
    return story_mau_ra(dict(m, san=False))


# ---- 🎨 Khung design kéo thả (fen 15/11 13h58 "cho có công cụ design cơ bản như canva", chọn "Kéo thả trên ảnh"; 13h57 "cho preview
# trực tiếp trước khi làm"): trang vẽ thẳng trên khung 9:16 (canvas trên trình duyệt, cùng font Be Vietnam Pro), ảnh xuất 1080×1920
# vẽ ở trình duyệt rồi gửi về đây lưu (POST {luu}). Lưu thành mẫu (POST {them_tk} / {sua_tk}): bản vẽ JSON cùng dạng mẫu có sẵn
# (chu / anh / hcn / tron), ảnh trong bản vẽ tách ra file e<n>.png|jpg, nền ảnh = nen.jpg.
SM_KIEU = {"chu": ("x", "y", "w", "h", "co", "font", "mau", "nen", "bo", "pad", "om", "canh", "gach", "dong", "giua_doc", "co_dinh", "dien", "k", "nhan", "mac",
                   "ff", "vien", "bong", "mau2", "soc", "lech", "vach", "ke", "nhom", "khung", "gian", "vien_co", "sac", "to", "vien2", "vien2_co",
                   "chi_khi_trong", "chi_khi_co"),
           "anh": ("x", "y", "w", "h", "bo", "the", "pad", "phu", "k", "nhan", "bo_qua", "nguon", "mo", "toi", "xoay", "day", "khoa", "nhom", "trang_tri", "rong", "mo_vien",
                   "ax", "ay", "zoom", "chi_khi_trong", "chi_khi_co"),
           "hcn": ("x", "y", "w", "h", "mau", "bo", "mo_dan", "khoa", "nhom", "chi_khi_trong", "chi_khi_co"),
           "tron": ("x", "y", "r", "mau", "nhom", "chi_khi_trong", "chi_khi_co")}


def _sm_so(v, lo=-4000, hi=6000):
    try:
        return int(max(lo, min(hi, round(float(v)))))
    except (TypeError, ValueError):
        return 0


def _sm_mau_hop(v):
    v = str(v or "")
    return v if re.fullmatch(r"#[0-9a-fA-F]{3,8}", v) else None


def story_tk_sach(o_ds, thu_muc=None):
    """Làm sạch bản vẽ từ trình duyệt: chỉ giữ khoá biết, số trong khoảng, màu #hex; ảnh (src data URL) ghi file vào thu_muc."""
    out = []
    for i, x in enumerate((o_ds or [])[:80]):
        if not isinstance(x, dict) or x.get("loai") not in SM_KIEU:
            continue
        y = {"loai": x["loai"]}
        for k in SM_KIEU[x["loai"]]:
            if k not in x or x[k] is None:
                continue
            v = x[k]
            if k == "ff":
                if v not in STORY_FONT_TV:
                    continue
            elif k in ("mau", "nen", "the", "vien", "bong", "mau2", "soc", "vach", "ke", "khung", "to", "vien2"):
                v = _sm_mau_hop(v)
                if v is None:
                    continue
            elif k == "sac":
                v = [_sm_mau_hop(c) for c in v] if isinstance(v, list) and len(v) == 2 else None
                if not v or None in v:
                    continue
            elif k in ("k", "nhan", "canh", "nguon", "nhom", "chi_khi_trong", "chi_khi_co"):
                v = short(str(v), 40)
            elif k == "mac":
                v = str(v)[:600]
            elif k in ("om", "gach", "giua_doc", "co_dinh", "dien", "phu", "bo_qua", "day", "khoa", "mo_dan", "trang_tri", "rong"):
                v = bool(v)
            elif k in ("lech", "xoay", "gian", "vien_co", "vien2_co"):
                v = _sm_so(v, -360, 360)
            elif k in ("ax", "ay"):         # vị trí ảnh trong khung ‰ (fen 17/11 dời ảnh trong ô)
                v = _sm_so(v, 0, 1000)
            elif k == "zoom":               # phóng to ảnh trong khung %
                v = _sm_so(v, 100, 400)
            elif k == "font":
                v = int(v) if v in (400, 500, 600, 700, 800, "400", "500", "600", "700", "800") else 700
            else:
                v = _sm_so(v)
            y[k] = v
        if y["loai"] in ("chu", "anh") and not y.get("k"):
            y["k"] = "%s%d" % (y["loai"][0], i + 1)
        src = x.get("src")
        if thu_muc and y["loai"] == "anh" and isinstance(src, str) and src.startswith("data:"):
            a = _sm_anh_data(src)
            if a is not None:
                ten = "e%d.png" % i if a.mode in ("RGBA", "LA", "P") else "e%d.jpg" % i
                a.thumbnail((1600, 1600))
                (a.save(os.path.join(thu_muc, ten), "PNG") if ten.endswith(".png") else a.convert("RGB").save(os.path.join(thu_muc, ten), "JPEG", quality=90))
                y["src"] = ten
        elif thu_muc and y["loai"] == "anh" and isinstance(x.get("src_tep"), str) and re.fullmatch(r"e\d+\.(png|jpg)", x["src_tep"]):
            y["src"] = x["src_tep"]
        elif y["loai"] == "anh" and isinstance(src, str) and _sm_decor_duong(src):      # ✨ icon decor: giữ đường kho decor
            y["src"] = src
        out.append(y)
    return out


def story_tk_luu(data, may=None):
    """POST {luu: {anh: data URL JPEG/PNG (ảnh trình duyệt vẽ), mau: id}}: lưu ảnh story vào thư mục Story như Làm ảnh."""
    from PIL import Image
    a = _sm_anh_data(data.get("anh"))
    if a is None:
        raise ValueError("Ảnh gửi lên không đọc được, bấm Lưu ảnh lại")
    a = a.convert("RGB")
    if a.size != (STORY_W, STORY_H):
        a = a.resize((STORY_W, STORY_H), Image.LANCZOS)
    mid = re.sub(r"[^\w-]", "", str(data.get("mau") or "tk"))[:30] or "tk"
    d = _sm_thu_muc(may)
    os.makedirs(d, exist_ok=True)
    ten = "story-%s-%s.jpg" % (time.strftime("%Y%m%d-%H%M%S"), mid)
    a.save(os.path.join(d, ten), "JPEG", quality=92, optimize=True)
    log("story tk luu %s" % ten)
    return {"ten": ten, "thu_muc": "" if may else d}


def story_tk_mau(data, sua=None):
    """Lưu bản vẽ thành mẫu của fen: {ten, nen: "#màu" | data URL ảnh | "giu" (giữ nền ảnh cũ khi sửa), o: [...]}."""
    from PIL import Image
    ten = short(str(data.get("ten") or "").strip(), 40)
    if not ten:
        raise ValueError("Đặt tên cho mẫu")
    if sua:
        if not re.fullmatch(r"f[0-9a-f]{8}", sua) or not os.path.isdir(os.path.join(STORY_MAU_DIR, sua)):
            raise ValueError("Chỉ sửa được mẫu fen tự thêm")
        mid, d = sua, os.path.join(STORY_MAU_DIR, sua)
        cu = read_json(os.path.join(d, "mau.json"), {}) or {}
    else:
        mid = "f" + uuid.uuid4().hex[:8]
        d = os.path.join(STORY_MAU_DIR, mid)
        os.makedirs(d, exist_ok=True)
        cu = {}
    nen = data.get("nen")
    if isinstance(nen, str) and nen.startswith("data:"):
        a = _sm_anh_data(nen)
        if a is None:
            raise ValueError("Ảnh nền không đọc được")
        a = a.convert("RGB")
        k = max(STORY_W / a.width, STORY_H / a.height)
        a = a.resize((max(STORY_W, round(a.width * k)), max(STORY_H, round(a.height * k))), Image.LANCZOS)
        l, t = (a.width - STORY_W) // 2, (a.height - STORY_H) // 2
        a.crop((l, t, l + STORY_W, t + STORY_H)).save(os.path.join(d, "nen.jpg"), "JPEG", quality=92)
        nen = "anh"
    elif nen == "giu" and cu.get("nen") == "anh":
        nen = "anh"
    else:
        nen = _sm_mau_hop(nen) or "#222222"
    o = story_tk_sach(data.get("o"), d)
    if not o:
        raise ValueError("Bản vẽ trống")
    vung = data.get("vung") if isinstance(data.get("vung"), dict) else None
    vung = {k: _sm_so(vung[k], 0, 1920) for k in ("tren", "duoi", "phai") if vung and k in vung} or None
    if vung and isinstance((data.get("vung") or {}).get("ten"), str):
        vung["ten"] = short(data["vung"]["ten"], 30)
    m = {"id": mid, "ten": ten, "nen": nen, "tk": True, "o": o, "t": int(now()), **({"vung": vung} if vung else {})}
    write_json(os.path.join(d, "mau.json"), m)
    log("story mau %s %s (%s, %d lớp)" % ("sua" if sua else "luu tk", mid, ten, len(o)))
    return {"mau": story_mau_ra(dict(m, san=False)), "ds": [story_mau_ra(x) for x in story_mau_ds()]}


def _sm_tep_duong(mid, ten):
    """File ảnh của mẫu: mẫu fen thêm story-mau/f<8 hex>/; mẫu theo kho theme Photoshop ps-<theme>: story-mau/ps/<theme>/ (nền 9:16)
    rồi theme-ps/<theme>/anh/ (ảnh trang trí của theme: châu, kẹo gậy, tuyết, phiếu…); mẫu có sẵn khác: story-mau/<id>/."""
    ten = str(ten or "")
    if ten.startswith("decor/"):        # ✨ icon decor dùng chung mọi mẫu
        return _sm_decor_duong(ten)
    m = re.fullmatch(r"ps-([a-z0-9][a-z0-9-]{0,59})", str(mid or ""))
    if m and ten.startswith("xem:") and re.fullmatch(r"[\w .()-]{1,120}\.(png|jpe?g)", os.path.basename(ten[4:]), re.I):
        # ảnh bìa mẫu của theme: thư mục xem của theme, rồi "Anh tai ve" của thư mục làm việc (ảnh bộ dựng đã tải)
        for f in (os.path.join(APP, "theme-ps", m.group(1), "xem", "tai-nguyen", "anh-that", os.path.basename(ten[4:])),
                  os.path.join(CFG.get("thu_muc_lam_viec") or APP, "Anh tai ve", os.path.basename(ten[4:]))):
            if os.path.isfile(f):
                return f
        return None
    ten = os.path.basename(ten)
    if not re.fullmatch(r"[\w][\w.-]{0,80}\.(png|jpg)", ten):
        return None
    mm = re.fullmatch(r"may-mau(\d?)\.png", ten)
    if m and mm:            # ảnh máy mẫu của ảnh xem trước theme (chỉ có trên máy đã dựng xem trước), dùng cho ảnh nhỏ của mẫu
        f = os.path.join(APP, "theme-ps", m.group(1), "xem", "tai-nguyen", "anh-that", "may%s.png" % mm.group(1))
        return f if os.path.isfile(f) else None
    if m:
        for f in (os.path.join(STORY_MAU_DIR, "ps", m.group(1), ten), os.path.join(APP, "theme-ps", m.group(1), "anh", ten)):
            if os.path.isfile(f):
                return f
        return None
    if not re.fullmatch(r"[\w-]{1,60}", str(mid or "")):
        return None
    return os.path.join(STORY_MAU_DIR, mid, ten)


def story_mau_tep(mid, ten):
    if re.fullmatch(r"f[0-9a-f]{8}", mid):
        if not re.fullmatch(r"(nen|e\d+)\.(jpg|png)", ten):
            raise ValueError("Không thấy file")
        f = os.path.join(STORY_MAU_DIR, mid, ten)
    elif mid.startswith("ps-") and re.fullmatch(r"[a-z0-9][a-z0-9-]{0,60}\.(jpg|png)", ten):
        f = _sm_tep_duong(mid, ten)
    else:
        raise ValueError("Không thấy file")
    if not f or not os.path.isfile(f):
        raise ValueError("Không thấy file")
    with open(f, "rb") as fh:
        return fh.read(), "image/png" if ten.endswith(".png") else "image/jpeg"


def story_mau_cai(data, may=None):
    """POST /api/story-mau: {lam: {...}} vẽ ảnh; {them: {...}} thêm mẫu (máy shop); {bo: id} bỏ mẫu fen thêm (dời _to_delete);
    {tg: tên ảnh} gửi Telegram; {mo: true} mở thư mục ảnh story (máy shop)."""
    if isinstance(data.get("lam"), dict):
        return story_mau_lam(data["lam"], may)
    if isinstance(data.get("luu"), dict):          # 🎨 ảnh vẽ ở khung kéo thả
        return story_tk_luu(data["luu"], may)
    if isinstance(data.get("them_tk"), dict) or isinstance(data.get("sua_tk"), dict):
        if may:
            raise ValueError("Lưu mẫu làm trên máy shop")
        return story_tk_mau(data.get("them_tk") or data["sua_tk"], (data.get("sua_tk") or {}).get("id"))
    if isinstance(data.get("them"), dict):
        if may:
            raise ValueError("Thêm mẫu làm trên máy shop")
        return story_mau_them(data["them"])
    if data.get("bo"):
        if may:
            raise ValueError("Bỏ mẫu làm trên máy shop")
        mid = str(data["bo"])
        if not re.fullmatch(r"f[0-9a-f]{8}", mid) or not os.path.isdir(os.path.join(STORY_MAU_DIR, mid)):
            raise ValueError("Chỉ bỏ được mẫu fen tự thêm")
        dst = os.path.join(APP, "_to_delete", "story-mau")
        os.makedirs(dst, exist_ok=True)
        shutil.move(os.path.join(STORY_MAU_DIR, mid), os.path.join(dst, "%s-%d" % (mid, int(now()))))
        return {"ds": [story_mau_ra(m) for m in story_mau_ds()]}
    if data.get("tg"):
        ten = os.path.basename(str(data["tg"]))
        f = os.path.join(_sm_thu_muc(may), ten)
        if not re.fullmatch(r"story-[\w-]+\.jpg", ten) or not os.path.isfile(f):
            raise ValueError("Không thấy ảnh này (làm lại rồi gửi)")
        ng = tg_nguoi_cua({"khach": {"id": may}} if may else {"_": 1})
        if may and not ng:
            raise ValueError("Máy này chưa gán Telegram nhận bài (máy shop: 📊 Số bài → Máy ↔ Telegram)")
        if not (CFG.get("telegram_token") and (ng or CFG.get("telegram_chat"))):
            raise ValueError("CAI_TELEGRAM")
        with open(f, "rb") as fh:
            tg_call("sendPhoto", {"chat_id": ng["id"] if ng else CFG["telegram_chat"]}, {"photo": (ten, fh.read())}, timeout=120)
        return {"ok": True}
    if data.get("mo"):
        if may:
            raise ValueError("Mở thư mục làm trên máy shop")
        d = _sm_thu_muc(None)
        os.makedirs(d, exist_ok=True)
        mo_thu_muc(d)
        return {"ok": True, "thu_muc": d}
    return {"ds": [story_mau_ra(m) for m in story_mau_ds()], "bo_cuc": [{"id": a, "ten": b} for a, b, _ in STORY_BO_CUC], "decor": story_decor_ds()}


def _chung_cookie(h, tok):
    an = "https" in (h.headers.get("X-Forwarded-Proto") or "") + (h.headers.get("Cf-Visitor") or "")
    return "pdb_k=%s; Path=/; Max-Age=31536000; HttpOnly; SameSite=Lax%s" % (tok, "; Secure" if an else "")


class H(BaseHTTPRequestHandler):
    khach = None

    def may(self):
        """Mã máy dùng chung đang gọi (cổng khách), None = máy shop."""
        return (self.khach or {}).get("id")

    def xem(self):
        """Lọc bài / quyền như máy shop: None = máy shop hoặc máy dùng chung 👑 Toàn quyền (fen 11/12), không thì mã máy."""
        m = self.may()
        return None if (m and chung_full(m)) else m

    server_version = "PolyDungBai/1.0"

    def log_message(self, *a):
        pass

    def send(self, code, body, ctype="application/json; charset=utf-8", extra=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        # trước đây luôn gửi thêm "no-store" nên "max-age" của ảnh không có tác dụng (trình duyệt tải lại ảnh hoài)
        if not any(k.lower() == "cache-control" for k in (extra or {})):
            self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > 400 * 1024 * 1024:
            raise ValueError("Gửi quá lớn")
        raw = self.rfile.read(n) if n else b"{}"
        return json.loads(raw.decode("utf-8") or "{}")

    def local_only(self):
        # chi nhan tu chinh may nay; chan trang web khac goi vao
        host = (self.headers.get("Host") or "").split(":")[0]
        if host not in ("127.0.0.1", "localhost"):
            self.send(403, {"err": "chỉ mở trên máy này"})
            return False
        origin = self.headers.get("Origin")
        # extension Poly TikTok (Chrome) chỉ được đọc slide + caption của bài, không gọi lệnh khác
        if origin and origin.startswith("chrome-extension://") and self.command == "GET" and \
                re.match(r"^/(api/tiktok/[\w-]+|file)(\?|$)", self.path):
            return True
        # ... và gửi cấu trúc trang TikTok (tên nút, tab, ô nhập) để Claude soi giao diện thật
        if origin and origin.startswith("chrome-extension://") and self.command == "POST" and self.path in ("/api/tiktok-soi", "/api/tiktok-nhac", "/api/tiktok-dang", "/api/kho-web"):
            return True
        if origin and not re.match(r"^http://(127\.0\.0\.1|localhost):%d$" % CFG["port"], origin):
            self.send(403, {"err": "origin lạ"})
            return False
        return True

    def do_GET(self):
        if not self.local_only():
            return
        u = urlparse(self.path)
        q = parse_qs(u.query)
        try:
            if u.path in ("/", "/index.html"):
                with open(os.path.join(UI, "index.html"), "rb") as f:
                    return self.send(200, f.read(), "text/html; charset=utf-8")
            if u.path.startswith("/ui/"):
                fp = os.path.normpath(os.path.join(UI, unquote(u.path[4:])))
                if not fp.startswith(UI + os.sep) or not os.path.isfile(fp):
                    return self.send(404, {"err": "không có"})
                with open(fp, "rb") as f:
                    # font / icon không bao giờ đổi: trình duyệt nhớ 1 ngày (trước "no-store": mỗi lần mở app tải lại ~170KB font,
                    # máy con qua mạng càng chậm; fen 13/11 19h02 "đảm bảo máy admin và máy con chạy trơn")
                    return self.send(200, f.read(), mimetypes.guess_type(fp)[0] or "application/octet-stream",
                                     None if fp.endswith(".html") else {"Cache-Control": "max-age=86400"})
            if u.path == "/api/ping":
                return self.send(200, {"ok": True})
            if u.path == "/api/chung":
                return self.send(200, chung_tt())
            if u.path == "/api/chung/may":
                return self.send(200, chung_xem_may((q.get("id") or [""])[0]))
            if u.path == "/api/chung/toi":
                return self.send(200, {"khach": False})
            if u.path in ("/tai-app-mac", "/tai-app-win"):
                if not os.path.isfile(APP_MAC_ZIP if u.path.endswith("mac") else APP_WIN_EXE):
                    return self.send(404, {"err": "Chưa có file app trong thư mục dist của app"})
                b, ten, kieu = chung_tai_app(u.path[-3:])
                return self.send(200, b, kieu, {"Content-Disposition": 'attachment; filename="%s"' % ten})
            if u.path == "/tai":
                return self.send(200, chung_trang_tai(), "text/html; charset=utf-8")
            if u.path == "/kho-mo":       # 🌐 đọc kho qua Chrome: trang trung gian (fen 15/11 13h49)
                return self.send(200, kho_mo_trang((q.get("tok") or [""])[0]).encode("utf-8"), "text/html; charset=utf-8")
            if u.path == "/tai-tien-ich":
                b, ten = tien_ich_zip()
                return self.send(200, b, "application/zip", {"Content-Disposition": 'attachment; filename="%s"' % ten})
            if u.path == "/api/health":
                ci = claude_info(force=q.get("force") == ["1"])
                return self.send(200, {
                    "claude": ci.get("cmd") and " ".join(ci["cmd"]), "version": ci.get("version"),
                    "err": ci.get("err"), "login": ci.get("login"),
                    "cwd": CFG.get("thu_muc_lam_viec"), "cwd_ok": os.path.isdir(CFG.get("thu_muc_lam_viec") or ""),
                    "mode": CFG.get("che_do_quyen"), "kenh": CFG["kenh"],
                    "tk": ci.get("tk") or {}, "san_sang": san_sang(),
                    "os": "mac" if IS_MAC else "win" if IS_WIN else "khac",   # giao diện đổi chữ hướng dẫn theo máy (⌘, Terminal…)
                    "han_muc": han_muc_tt(), "tu_bat": tu_bat_tt() if IS_WIN else None, "dung": dung_tuan(),
                })
            m = re.fullmatch(r"/api/tiktok/([\w-]+)", u.path)
            if m:
                return self.send(200, tiktok_data(m.group(1)))
            if u.path == "/api/telegram":
                return self.send(200, tg_cai({}))
            if u.path == "/api/tg-lenh":
                return self.send(200, tgl_cai({}))
            if u.path == "/api/bai-co-san":
                return self.send(200, {"bai": bai_co_san()})
            if u.path == "/api/lich-su-brief":
                return self.send(200, lich_su_brief(self.xem()))
            if u.path == "/api/tiktok-cai":
                return self.send(200, tiktok_cai())
            if u.path == "/api/model-cai":
                return self.send(200, model_cai())
            if u.path == "/api/canva-cai":
                return self.send(200, canva_cai(None, self.may()))
            if u.path == "/api/theme-canva":
                return self.send(200, theme_cv(None, self.may()))
            if u.path == "/api/theme-ps":       # fen 12/11: kho theme Photoshop (kho chung, mọi máy thấy)
                return self.send(200, {"ds": theme_ps_ds()})
            m = re.fullmatch(r"/api/theme-ps/anh/([a-z0-9][a-z0-9-]{0,59})/([1-3])", u.path)
            if m:
                f = os.path.join(THEME_PS_DIR, m.group(1), "xem", "slide-%02d.png" % int(m.group(2)))
                if not os.path.isfile(f) or not _la_anh(f):
                    return self.send(404, {"err": "chưa có ảnh"})
                with open(f, "rb") as fh:
                    return self.send(200, fh.read(), "image/png", {"Cache-Control": "max-age=86400"})
            if u.path == "/api/kho-chung":
                return self.send(200, kho_chung())
            if u.path == "/api/nen-log":
                return self.send(200, dict(NEN_LOG))
            m = re.fullmatch(r"/api/theme-canva/(?:trang|trang-anh|anh)/(t[0-9a-f]{8}).*", u.path)
            if m and self.may() and not theme_tim_cho(m.group(1), self.may()):
                return self.send(404, {"err": "Không thấy theme"})
            m = re.fullmatch(r"/api/theme-canva/trang/(t[0-9a-f]{8})", u.path)
            if m:
                return self.send(200, theme_trang_ra(m.group(1)))
            m = re.fullmatch(r"/api/theme-canva/trang-anh/(t[0-9a-f]{8})/(\d{1,2})", u.path)
            if m:
                f = os.path.join(_theme_trang_dir(m.group(1)), "p%02d.png" % int(m.group(2)))
                if not os.path.isfile(f) or not _la_anh(f):
                    return self.send(404, {"err": "chưa có ảnh"})
                with open(f, "rb") as fh:
                    return self.send(200, fh.read(), "image/png", {"Cache-Control": "max-age=86400"})
            m = re.fullmatch(r"/api/theme-canva/anh/(t[0-9a-f]{8})", u.path)
            if m:
                f = os.path.join(THEME_CV_ANH, m.group(1) + ".png")
                if not os.path.isfile(f) or not _la_anh(f):
                    return self.send(404, {"err": "chưa có ảnh"})
                with open(f, "rb") as fh:
                    return self.send(200, fh.read(), "image/png", {"Cache-Control": "max-age=86400"})
            if u.path == "/api/canva-tt":
                return self.send(200, canva_tt())
            if u.path == "/api/poly-tt":
                return self.send(200, poly_tt())
            if u.path == "/api/quy-tac":
                return self.send(200, quy_tac_ds())
            if u.path == "/api/nhap":
                return self.send(200, nhap_doc())
            if u.path == "/api/thong-ke":
                return self.send(200, thong_ke_bai())
            if u.path == "/api/goi-y":      # máy dùng chung: chỉ xem bản kho máy shop cập nhật (fen 15/11 13h31)
                return self.send(200, goi_y_khach() if self.xem() else goi_y_doc())
            if u.path == "/api/story-mau":
                return self.send(200, story_mau_cai({}, self.may()))
            m = re.fullmatch(r"/api/story-mau/tep/([\w-]+)/([\w.-]+)", u.path)
            if m:
                b, kieu = story_mau_tep(m.group(1), m.group(2))
                return self.send(200, b, kieu, {"Cache-Control": "max-age=86400"})
            m = re.fullmatch(r"/api/story-mau/(decor/[a-z]+/[a-z0-9-]+\.(png|jpg))", u.path)
            if m:                                   # ✨ icon decor + nền mờ mẫu decor (17/11)
                f = _sm_decor_duong(m.group(1))
                if not f:
                    return self.send(404, {"err": "Không thấy icon"})
                with open(f, "rb") as fh:
                    return self.send(200, fh.read(), "image/png" if f.endswith(".png") else "image/jpeg", {"Cache-Control": "max-age=86400"})
            m = re.fullmatch(r"/api/story-mau/xem/([\w-]+)", u.path)
            if m:
                return self.send(200, story_mau_xem(m.group(1)), "image/jpeg", {"Cache-Control": "max-age=86400"})
            m = re.fullmatch(r"/api/job/([\w-]+)/story(\.zip)?", u.path)
            if m:
                if m.group(2):
                    b, ten = story_zip(m.group(1))
                    return self.send(200, b, "application/zip", {"Content-Disposition": "attachment; filename=\"%s\"" % ten})
                j = load_job(m.group(1))
                if not j:
                    return self.send(404, {"err": "Không thấy bài"})
                return self.send(200, story_ra(j))
            m = re.fullmatch(r"/api/hoi/([\w-]+)", u.path)
            if m:
                try:
                    return self.send(200, hoi_ket_qua(m.group(1), self.may()))
                except ValueError as e:
                    return self.send(404, {"err": str(e)})
            if u.path == "/api/jobs":
                # "ui": ban giao dien hien tai, trang tu tai lai khi doi (fen khoi phai dong mo app)
                uiv = ui_ban()
                ds = list_jobs()
                if self.xem():           # máy dùng chung: chỉ bài máy đó làm; máy shop (và máy 👑 Toàn quyền) thấy hết
                    ds = [j for j in ds if (j.get("khach") or {}).get("id") == self.may()]
                return self.send(200, {"jobs": ds, "ui": uiv, "ep_ui": CHUNG["ep_ui"], "han_muc": han_muc_tt(), "dung": _dung_tuan_gon(),
                                       "tiktok_dung": tiktok_khach_dung() and not (self.may() and not self.xem()),
                                       "full": bool(self.may() and not self.xem()),
                                       "remote": {"bat": bool(CFG.get("tg_lenh")), "noi": tgl_noi(), "loi": bool(tgl_trang_thai()["loi"])},
                                       "chung": {"bat": bool(CFG.get("chung_bat")), "chay": bool(CHUNG["url"]) and _cf_song(), "loi": bool(CHUNG["loi"])}})
            m = re.fullmatch(r"/api/job/([\w-]+)", u.path)
            if m:
                v = job_view(m.group(1), int((q.get("since") or ["0"])[0]))
                if v:     # bài trùng (fen 21/11): máy dùng chung không thấy bài máy khác, chỉ biết có trùng
                    tr = trung_cua(m.group(1))
                    v["trung"] = tr if not self.xem() else [{"cung_may": x["cung_may"], "kieu": x["kieu"],
                                                              **({"id": x["id"], "td": x["td"], "t": x["t"]} if x["cung_may"] else {})} for x in tr]
                return self.send(200 if v else 404, v or {"err": "không thấy bài"})
            if u.path == "/file":
                p = (q.get("p") or [""])[0]
                if not allowed_path(p) or not os.path.isfile(p):
                    return self.send(404, {"err": "không mở được file"})
                ctype = mimetypes.guess_type(p)[0] or "application/octet-stream"
                if not ctype.startswith(("image/", "text/")):
                    return self.send(403, {"err": "loại file không cho xem"})
                # link có giờ sửa file (&t=) thì sửa file là đổi link: trình duyệt nhớ 1 ngày khỏi tải lại; &w= ảnh thu nhỏ
                nho = {"Cache-Control": "max-age=86400" if q.get("t") else "max-age=5"}
                if q.get("w") and ctype.startswith("image/"):
                    b = anh_nho(p, q["w"][0])
                    if b:
                        return self.send(200, b, "image/jpeg", nho)
                with open(p, "rb") as f:
                    return self.send(200, f.read(), ctype, nho)
            m = re.fullmatch(r"/api/job/([\w-]+)/log", u.path)
            if m:
                d = job_dir(m.group(1))
                parts = []
                for fn in sorted(os.listdir(d)):
                    if fn.startswith(("stderr-", "prompt-")):
                        parts.append("===== %s =====\n%s" % (fn, read_text(os.path.join(d, fn))[-20000:]))
                return self.send(200, "\n\n".join(parts) or "(trống)", "text/plain; charset=utf-8")
            return self.send(404, {"err": "không có"})
        except ValueError as e:  # lỗi đã viết sẵn câu cho fen (vd "Không thấy bài")
            return self.send(400, {"err": str(e)})
        except Exception as e:
            log(traceback.format_exc())
            return self.send(500, {"err": "Có lỗi trong app, chi tiết đã ghi vào app-log.txt. Thử lại, vẫn lỗi thì chụp màn hình gửi Claude."})

    def do_POST(self):
        if not self.local_only():
            return
        u = urlparse(self.path)
        try:
            data = self.body()
            if u.path == "/api/tat":
                # tat may chu app (de cap nhat ban moi); bai dang chay van chay tiep, mo lai app la thay
                self.send(200, {"ok": True})
                threading.Timer(0.3, lambda: os._exit(0)).start()
                return
            if u.path == "/api/cai-claude":
                return self.send(200, cai_claude())
            if u.path == "/api/login" and data.get("doi"):
                return self.send(200, doi_tai_khoan())
            if u.path == "/api/login":
                cmd = resolve_claude()
                if not cmd:
                    raise ValueError("Không tìm thấy Claude Code")
                if IS_WIN:
                    # mo 1 cua so dang nhap rieng; claude auth login tu mo trinh duyet
                    comspec = os.environ.get("COMSPEC", "cmd.exe")
                    subprocess.Popen([comspec, "/c", "start", "Dang nhap Claude Code", comspec, "/k"] + cmd + ["auth", "login"],
                                     creationflags=CREATE_NO_WINDOW)
                elif IS_MAC:   # mở 1 cửa sổ Terminal đăng nhập; claude auth login tự mở trình duyệt
                    mac_mo_terminal("dang-nhap", ['echo "Đăng nhập Claude Code: trình duyệt tự mở, chọn tài khoản Claude của fen rồi bấm cho phép."',
                                                  mac_lenh(cmd + ["auth", "login"]), "echo",
                                                  'echo "Xong. Đóng cửa sổ này, quay lại app Poly Dựng Bài (app tự nhận)."'])
                _CLAUDE["t"] = 0
                return self.send(200, {"ok": True})
            if u.path == "/api/tiktok-soi":
                return self.send(200, tiktok_soi(data))
            if u.path == "/api/kho-web":       # tiện ích Poly TikTok gửi bảng kho đọc trên Chrome (fen 15/11 13h49)
                return self.send(200, kho_web_nhan(data))
            if u.path == "/api/tiktok-dang":
                return self.send(200, tiktok_dang(data))
            if u.path == "/api/tiktok-nhac":
                return self.send(200, tiktok_nhac(data))
            if u.path == "/api/viet-brief":
                return self.send(200, viet_brief(data))
            if u.path == "/api/chat-brief":
                return self.send(200, chat_brief(data))
            if u.path == "/api/quy-tac":
                return self.send(200, ghi_quy_tac(data))
            if u.path == "/api/nhap":
                return self.send(200, nhap_luu(data))
            if u.path == "/api/nhap/bo":
                data.pop("_may", None)
                return self.send(200, nhap_bo(data))
            if u.path == "/api/tiktok-cai":
                return self.send(200, tiktok_cai(data))
            if u.path == "/api/model-cai":
                return self.send(200, model_cai(data))
            if u.path == "/api/don-thang":
                return self.send(200, don_thang(data))
            if u.path == "/api/theme-canva":
                return self.send(200, theme_cv(data, self.may()))
            if u.path == "/api/kho-chung":
                return self.send(200, kho_chung(data))
            if u.path == "/api/canva-cai":
                return self.send(200, canva_cai(data, self.may()))
            if u.path == "/api/canva-tt":
                return self.send(200, canva_tt(data))
            if u.path == "/api/poly-tt":
                return self.send(200, poly_tt(data))
            if u.path == "/api/nen-log":          # nén log bài cũ ngay (bình thường tự chạy mỗi ngày); {ngay}: bài xong quá mấy ngày
                if self.xem():
                    raise ValueError("Chỉ máy shop")
                ngay = data.get("ngay")
                ngay = NEN_LOG_NGAY if not isinstance(ngay, (int, float)) or ngay < 0 else ngay
                if not NEN_LOG["dang"]:
                    threading.Thread(target=nen_log_chay, args=(ngay,), daemon=True).start()
                return self.send(200, {"bat": True})
            if u.path == "/api/run":
                job = create_job(data)
                return self.send(200, {"id": job["id"], "xep_hang": bool(job.get("xep_hang") and job.get("status") == "hen"), "thu": job.get("thu") or 0,
                                       "trung_gui": bool(job.get("trung_gui")), "cho_admin": bool(job.get("cho_admin")),
                                       "trung_bao": bool(job.get("trung_bao"))})
            if u.path == "/api/telegram":
                return self.send(200, tg_cai(data))
            if u.path == "/api/tg-lenh":
                return self.send(200, tgl_cai(data))
            if u.path == "/api/chung":
                return self.send(200, chung_cai(data))
            if u.path == "/api/thong-ke":
                return self.send(200, may_tg_cai(data["tg"]) if isinstance(data.get("tg"), dict) else chi_tieu_cai(data))
            if u.path == "/api/goi-y":
                return self.send(200, goi_y_cai(data))
            if u.path == "/api/story-mau":       # 📱 thư viện mẫu story (fen 15/11 13h07)
                return self.send(200, story_mau_cai(data, self.may()))
            m = re.fullmatch(r"/api/job/([\w-]+)/story(-tg)?", u.path)
            if m:            # 📱 ảnh story / reel (fen 15/11)
                return self.send(200, story_tg(m.group(1)) if m.group(2) else story_lam(m.group(1), data))
            if u.path == "/api/hoi":        # 💬 Hỏi app: máy dùng chung tự gắn máy (chỉ số liệu máy đó)
                data.pop("_khach", None)
                if self.khach:
                    data["_khach"] = dict(self.khach)
                return self.send(200, hoi_app(data))
            if u.path == "/api/bai-co-san":
                return self.send(200, mo_bai_co_san(data))
            m = re.fullmatch(r"/api/job/([\w-]+)/(caption|telegram|tiktok)", u.path)
            if m:
                jid, act = m.groups()
                return self.send(200, save_caption(jid, data) if act == "caption" else gui_telegram(jid) if act == "telegram" else mo_tiktok(jid))
            m = re.fullmatch(r"/api/job/([\w-]+)/viet-caption", u.path)
            if m:
                return self.send(200, viet_caption(m.group(1), data))
            m = re.fullmatch(r"/api/job/([\w-]+)/canva", u.path)
            if m:
                return self.send(200, dua_canva(m.group(1), bool(data.get("lay"))))
            m = re.fullmatch(r"/api/job/([\w-]+)/hen-dang", u.path)
            if m:
                return self.send(200, hen_dang_job(m.group(1), data))
            m = re.fullmatch(r"/api/job/([\w-]+)/da-dang", u.path)
            if m:
                return self.send(200, danh_dau_dang(m.group(1), data))
            m = re.fullmatch(r"/api/job/([\w-]+)/hen", u.path)
            if m:
                return self.send(200, hen_job(m.group(1), data, admin=not self.xem()))
            m = re.fullmatch(r"/api/job/([\w-]+)/kenh", u.path)
            if m:
                return self.send(200, doi_kenh(m.group(1), data))
            m = re.fullmatch(r"/api/job/([\w-]+)/brand", u.path)
            if m:
                return self.send(200, doi_brand(m.group(1), data))
            m = re.fullmatch(r"/api/job/([\w-]+)/tra-loi", u.path)
            if m:
                return self.send(200, tra_loi_job(m.group(1), data))
            m = re.fullmatch(r"/api/job/([\w-]+)/(sua|dung|chay-lai|mo|xoa)", u.path)
            if m:
                jid, act = m.groups()
                if act == "sua":
                    fix_job(jid, data)
                    return self.send(200, {"ok": True})
                if act == "dung":
                    stop_job(jid)
                    return self.send(200, {"ok": True})
                if act == "chay-lai":
                    with LOCK:
                        job = load_job(jid)
                        if job.get("status") == "dang-chay":
                            raise ValueError("Bài đang chạy")
                        job.pop("cho_han_muc", None)
                        chay_lai_job(job, data.get("tiep") is not False)
                    return self.send(200, {"ok": True})
                if act == "mo":
                    job = load_job(jid)
                    p = data.get("p") or job.get("thu_muc_bai") or job_dir(jid)
                    if not allowed_path(p):
                        raise ValueError("Không mở được thư mục này")
                    mo_thu_muc(p)
                    return self.send(200, {"ok": True})
                if act == "xoa":
                    return self.send(200, xoa_bai(jid))
            return self.send(404, {"err": "không có"})
        except ValueError as e:
            return self.send(400, {"err": str(e)})
        except Exception as e:
            log(traceback.format_exc())
            return self.send(500, {"err": "Có lỗi trong app, chi tiết đã ghi vào app-log.txt. Thử lại, vẫn lỗi thì chụp màn hình gửi Claude."})


class HK(H):
    """Cổng khách (dùng chung, fen 12/11): cùng các trang / lệnh của app, phải có mã thiết bị; chặn CHUNG_CAM.
    Nháp riêng từng máy (2 máy cùng sửa 1 danh sách nháp sẽ đè nhau), bài máy khách tạo ghi tên máy."""
    khach = None

    # fen 13/11 19h02 "đảm bảo máy admin và máy con chạy trơn": máy con nhận trang / dữ liệu qua mạng (đường nối Cloudflare,
    # mạng tải lên của shop) -> nén gzip chữ / JSON: trang app ~250KB -> ~60KB, danh sách bài ~19KB -> ~4KB mỗi lần hỏi.
    # Ảnh, font, file tải về đã nén sẵn: gửi nguyên. Trình duyệt không nhận gzip thì gửi nguyên như cũ.
    NEN_LOAI = ("application/json", "text/", "application/javascript")

    def send(self, code, body, ctype="application/json; charset=utf-8", extra=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        if len(body) > 1400 and ctype.startswith(self.NEN_LOAI) and "gzip" in (self.headers.get("Accept-Encoding") or "").lower() \
                and not any(k.lower() == "content-encoding" for k in (extra or {})):
            body = gzip.compress(body, 6)
            extra = dict(extra or {}, **{"Content-Encoding": "gzip", "Vary": "Accept-Encoding"})
        return H.send(self, code, body, ctype, extra)

    ve = None

    def local_only(self):
        self.ve = self.khach = None          # 1 kết nối (keep-alive qua cloudflared) có thể chở yêu cầu của nhiều máy: xoá dấu của yêu cầu trước
        host = self.headers.get("Host") or ""
        origin = self.headers.get("Origin")
        p0 = urlparse(self.path).path
        if self.headers.get("X-Poly-Ve") is not None or (origin or "").startswith("chrome-extension://"):
            # tiện ích Poly TikTok trên máy khác (fen 14/11): chỉ có vé mới vào, chỉ đọc / báo đúng bài của vé
            v = tiktok_ve_tim(self.headers.get("X-Poly-Ve") or "")
            if tiktok_khach_dung() and not (v and chung_full(v["may"])):   # fen 11/12: tạm dừng Đăng TikTok trên máy con -> vé đang có cũng thôi dùng
                self.send(403, {"err": TIKTOK_KHACH_DUNG})
                return False
            if not v:
                self.send(401, {"err": "Vé đăng TikTok hết hạn hoặc máy chủ vừa khởi động lại: trong app bấm lại Đăng TikTok (web)"})
                return False
            ok = (self.command == "GET" and (p0 == "/api/tiktok/" + v["jid"] or (p0 == "/file" and chung_file_cua(v["may"], (parse_qs(urlparse(self.path).query).get("p") or [""])[0])))) \
                or (self.command == "POST" and p0 in ("/api/tiktok-dang", "/api/tiktok-nhac", "/api/tiktok-soi"))
            if not ok:
                self.send(403, {"err": "Vé này chỉ dùng cho bài đang đăng"})
                return False
            self.khach, self.ve = {"id": v["may"], "ten": v["ten"]}, v
            return True
        if origin and origin.rstrip("/") not in ("https://" + host, "http://" + host) and not (CHUNG["url"] and origin.rstrip("/") == CHUNG["url"]):
            self.send(403, {"err": "origin lạ"})
            return False
        p = urlparse(self.path).path
        if self.command == "GET" and (p in ("/", "/index.html", "/api/ping", "/tai", "/tai-app-mac", "/tai-app-win") or p.startswith("/ui/")):
            return True
        if self.command == "POST" and p == "/api/chung/vao":
            return True
        tok = self.headers.get("X-Poly-Khach") or ""
        if not tok:
            m = re.search(r"(?:^|;\s*)pdb_k=([\w-]+)", self.headers.get("Cookie") or "")
            tok = m.group(1) if m else ""
        m = chung_may_tim(tok)
        if not m:
            self.send(401, {"err": "Máy này chưa vào dùng chung: nhập mã 6 số fen đưa", "chua_vao": True})
            return False
        self.khach = m
        CHUNG["lan"][m["id"]] = now()
        if self.headers.get("X-Poly-Ui"):
            CHUNG["ui"][m["id"]] = str(self.headers.get("X-Poly-Ui"))[:20]
        full = chung_full(m["id"])
        if any(re.fullmatch(r, p) for r in CHUNG_CAM.get(self.command, ())) \
                and not (full and any(re.fullmatch(r, p) for r in CHUNG_FULL_MO.get(self.command, ()))):
            self.send(403, {"err": "Việc này mở trên chính máy shop (máy này không thấy): làm trên máy shop"})
            return False
        mj = re.fullmatch(r"/api/(?:job|tiktok)/([\w-]+)(?:/.*)?", p)
        if mj and not full and not chung_bai_cua(m["id"], mj.group(1)):
            self.send(404, {"err": "Không thấy bài (bài của máy khác)"})
            return False
        if mj and not full and self.command == "POST" and p == "/api/job/%s/xoa" % mj.group(1):
            ly = chung_khong_xoa(mj.group(1))
            if ly:
                log("may %s xoa bai %s: chan (qua han xoa)" % (m.get("ten") or m["id"], mj.group(1)))
                self.send(403, {"err": ly})
                return False
        if p == "/file" and not chung_file_cua(m["id"], (parse_qs(urlparse(self.path).query).get("p") or [""])[0]):
            self.send(404, {"err": "Không thấy file"})
            return False
        return True

    def do_GET(self):
        if not self.local_only():
            return
        u = urlparse(self.path)
        q = parse_qs(u.query)
        try:
            if u.path == "/api/chung/toi":
                full = chung_full(self.khach["id"])
                return self.send(200, {"khach": True, "ten": self.khach["ten"], "id": self.khach["id"], "ti_ban": tien_ich_ban(),
                                       "tiktok_dung": tiktok_khach_dung() and not full, "full": full})
            m = re.fullmatch(r"/api/tiktok/([\w-]+)", u.path)
            if m:      # ảnh slide lấy qua đường nối của máy này (máy khác không gọi được 127.0.0.1 của máy shop)
                return self.send(200, tiktok_data(m.group(1), (CHUNG["url"] or "https://" + (self.headers.get("Host") or "")).rstrip("/")))
            if u.path == "/tai-tien-ich":
                b, ten = tien_ich_zip()
                return self.send(200, b, "application/zip", {"Content-Disposition": 'attachment; filename="%s"' % ten})
            if u.path == "/api/nhap":
                return self.send(200, nhap_doc("nhap-%s.json" % self.khach["id"]))
            m = re.fullmatch(r"/api/job/([\w-]+)/zip", u.path)
            if m:
                b, ten = chung_zip(m.group(1))
                return self.send(200, b, "application/zip", {"Content-Disposition": "attachment; filename=\"%s\"" % ten})
        except ValueError as e:
            return self.send(400, {"err": str(e)})
        except Exception:
            log(traceback.format_exc())
            return self.send(500, {"err": "Có lỗi trong app máy shop. Thử lại, vẫn lỗi thì báo fen."})
        return H.do_GET(self)

    def do_POST(self):
        if not self.local_only():
            return
        u = urlparse(self.path)
        try:
            if self.ve:          # tiện ích trên máy khác: báo nhạc / đã đăng chỉ cho bài của vé
                data = self.body()
                if u.path == "/api/tiktok-soi":
                    return self.send(200, tiktok_soi(data))
                if str(data.get("id") or "") != self.ve["jid"]:
                    return self.send(403, {"err": "Vé này chỉ dùng cho bài đang đăng"})
                return self.send(200, (tiktok_dang if u.path == "/api/tiktok-dang" else tiktok_nhac)(data))
            m = re.fullmatch(r"/api/job/([\w-]+)/tiktok-ve", u.path)
            if m:
                return self.send(200, tiktok_ve(m.group(1), self.khach))
            if u.path == "/api/chung/vao":       # chưa có mã thiết bị: chỉ nhận thân nhỏ
                if int(self.headers.get("Content-Length") or 0) > 4096:
                    return self.send(413, {"err": "Gửi quá lớn"})
                tok, m = chung_vao(self.body())
                return self.send(200, {"ok": True, "ten": m["ten"], "token": tok}, extra={"Set-Cookie": _chung_cookie(self, tok)})
            if u.path in ("/api/nhap", "/api/run", "/api/nhap/bo", "/api/viet-brief", "/api/chat-brief"):
                data = self.body()
                if u.path == "/api/nhap":
                    return self.send(200, nhap_luu(data, "nhap-%s.json" % self.khach["id"]))
                if u.path == "/api/nhap/bo":
                    data["_may"] = self.khach["id"]
                    return self.send(200, nhap_bo(data))
                if u.path in ("/api/viet-brief", "/api/chat-brief"):
                    data["_khach"] = dict(self.khach)
                    return self.send(200, (viet_brief if u.path == "/api/viet-brief" else chat_brief)(data))
                data.pop("tu_tg", None)
                data.pop("_tg_nguoi", None)
                data["_khach"] = dict(self.khach)
                job = create_job(data)
                return self.send(200, {"id": job["id"], "xep_hang": bool(job.get("xep_hang") and job.get("status") == "hen"), "thu": job.get("thu") or 0,
                                       "trung_gui": bool(job.get("trung_gui")), "cho_admin": bool(job.get("cho_admin")),
                                       "trung_bao": bool(job.get("trung_bao"))})
        except ValueError as e:
            return self.send(400, {"err": str(e)})
        except Exception:
            log(traceback.format_exc())
            return self.send(500, {"err": "Có lỗi trong app máy shop. Thử lại, vẫn lỗi thì báo fen."})
        return H.do_POST(self)


class Srv(ThreadingHTTPServer):
    # Windows: SO_REUSEADDR cho nhieu ban cung nghe 1 cong -> chi cho 1 ban duy nhat
    allow_reuse_address = not IS_WIN

    def server_bind(self):
        if IS_WIN:
            import socket
            self.socket.setsockopt(socket.SOL_SOCKET, getattr(socket, "SO_EXCLUSIVEADDRUSE", -5), 1)
        super().server_bind()


def main():
    os.makedirs(JOBS, exist_ok=True)
    port = int(CFG.get("port") or 8777)
    try:
        srv = Srv(("127.0.0.1", port), H)
    except OSError:
        print("App da chay san o cong %d" % port)
        return
    srv.daemon_threads = True
    if IS_MAC:   # lần đầu: ghi thư mục vào config.json, chép bộ luật, bật bộ canh hàng chờ Photoshop
        mac_chuan_bi()
    elif CFG.get("_may_moi"):     # Windows máy mới (cài bằng file .exe): như Mac
        win_chuan_bi()
    if IS_WIN:
        threading.Thread(target=win_tu_bat, daemon=True).start()
    threading.Thread(target=dung_bu_cu, daemon=True).start()     # sổ hạn mức: ghi bù lượt cũ
    threading.Thread(target=nen_log_lich, daemon=True).start()   # fen 14/11: nén log bài cũ (10 phút sau khi mở, rồi mỗi ngày)
    threading.Thread(target=canh_mat_noi, daemon=True).start()   # fen 14/11: kiểm Claude Code mỗi 20 phút, mất nối thì báo Telegram
    threading.Thread(target=nhac_cho_lich, daemon=True).start()
    threading.Thread(target=goi_y_lich, daemon=True).start()     # fen 15/11: 💡 gợi ý bài từ kho (tự quét 7h30 nếu bật)  # fen 15/11: 8h sáng nhắc bài hẹn đăng hôm nay + chờ quá 1 ngày
    hm =read_json(HAN_MUC_FILE, None)
    if isinstance(hm, dict) and hm.get("het") and (hm.get("reset_t") or 0) > now():   # mở lại app giữa đợt hết hạn mức: nhớ tiếp
        HAN_MUC.update({k: hm.get(k) for k in ("het", "chu", "reset", "reset_t", "t")})
        HAN_MUC["bao"] = True
    log("mo app cong %d" % port)
    try:      # 13/11: ghi theme đang ở kho chung lúc mở app, so với lần tắt / bật cuối để biết kho chung có bị đổi khi app không chạy
        kc = [t["id"] for t in theme_cv_ds() if t.get("kc") and not t.get("may") and t.get("nguon") != "kho-chung"]
        log("kho chung luc mo app: %d theme Canva %s" % (len(kc), ",".join(kc)))
    except Exception:
        pass
    print("Poly Dung Bai: http://127.0.0.1:%d" % port)
    threading.Thread(target=claude_info, daemon=True).start()
    threading.Thread(target=theo_doi, daemon=True).start()
    threading.Thread(target=lich, daemon=True).start()
    if CFG.get("telegram_token") and (CFG.get("tg_lenh") or tgl_noi()):
        tgl_khoi()
    if CFG.get("chung_bat"):     # dùng chung: mở cổng khách, nhận lại đường nối cũ (link giữ nguyên) hoặc mở mới
        threading.Thread(target=chung_khoi, daemon=True).start()
    try:
        don_file_thua()
    except Exception:
        log(traceback.format_exc())
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
