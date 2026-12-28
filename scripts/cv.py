#!/usr/bin/env python3
"""Việc máy móc khi sửa CV theo tin. Chấm và viết lại là việc của Claude.

cv.py jd URL             in JD (LinkedIn, hoặc tin đã có trong jobs.json)
cv.py text CV            in chữ máy đọc được trong CV (pdf, html, md, txt)
cv.py find CV TỪ...      từ khoá nào có, từ nào không có trong CV
cv.py new CŨ MỚI         số, tên riêng, công nghệ có ở bản mới mà bản cũ không có
cv.py pdf F.html F.pdf   xuất PDF bằng Chrome, Chromium hoặc Edge
cv.py --selftest
"""
import os, pathlib, re, shutil, subprocess, sys, tempfile

from common import CONTACT, has, load
from scan import key, linkedin_detail, text as strip_tags

BROWSERS = [
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "chrome", "msedge",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]


def jd(url):
    if "linkedin.com" in url:
        m = re.search(r"\d{10}", url)
        d = m and linkedin_detail(m[0])
        if d and d.get("jd"):
            return ("TIN ĐÃ ĐÓNG\n" if d["closed"] else "") + f"{d['company']} | {d['location']}\n{CONTACT.sub('[ẩn]', d['jd'])}"
        url = f"https://www.linkedin.com/jobs/view/{m[0]}/" if m else url
    j = next((j for u, j in load("jobs.json").items() if key(u) == key(url)), None)
    if not j:
        sys.exit("KHÔNG ĐỌC ĐƯỢC JD. Mở trang bằng công cụ khác, hoặc nhờ người dùng dán JD vào.")
    return f"{j['title']} | {j['company']} | {j['status']}\n{j['jd']}"


def pdf_text(path):
    if shutil.which("pdftotext"):
        return subprocess.run(["pdftotext", "-enc", "UTF-8", str(path), "-"], capture_output=True, check=True).stdout.decode("utf-8")
    try:
        from pypdf import PdfReader
    except ImportError:
        sys.exit("KHÔNG CÓ CÔNG CỤ ĐỌC CHỮ TRONG PDF (pdftotext hoặc pypdf).")
    return "\n".join(p.extract_text() for p in PdfReader(path).pages)


def cv_text(path):
    path = pathlib.Path(path)
    if path.suffix.lower() == ".pdf":
        return pdf_text(path)
    s = path.read_text(encoding="utf-8")
    if path.suffix.lower() in (".html", ".htm"):
        s = re.sub(r"<(style|script|title)\b.*?</\1>|<!--.*?-->", " ", s, flags=re.S | re.I)
        s = "\n".join(filter(None, map(strip_tags, re.split(r"</?(?:p|div|li|ul|h\d|br|section|header)\b[^>]*>", s))))
    return s


def added(old, new):
    """Chỉ xét chữ có số hoặc viết hoa: đó là chỗ dễ bịa nhất, còn chữ thường thì đổi cách viết là bình thường."""
    words = lambda s: dict.fromkeys(w.strip(".-/") for w in re.findall(r"[\w.+#/%-]+", s))
    seen = {w.lower() for w in words(old)}
    return [w for w in words(new) if re.search(r"\d", w) or w != w.lower() if w.lower() not in seen]


def to_pdf(src, out):
    src, out = pathlib.Path(src).resolve(), pathlib.Path(out).resolve()
    exe = next((p for p in map(shutil.which, filter(None, [os.environ.get("JOB_SCOUT_CHROME"), *BROWSERS])) if p), None)
    if not exe:
        sys.exit(f"KHÔNG THẤY CHROME. Mở {src} bằng trình duyệt rồi in ra PDF, tắt Headers and footers.")
    out.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) if sys.version_info >= (3, 10) else tempfile.TemporaryDirectory() as tmp:
        cmd = [exe, "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={tmp}", f"--print-to-pdf={out}", src.as_uri()]
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            cmd.insert(1, "--no-sandbox")  # Chrome không chạy được dưới root nếu thiếu cờ này; trang là file mình tự viết
        r = subprocess.run(cmd, capture_output=True, timeout=90)
    if not out.exists():
        sys.exit("XUẤT PDF LỖI:\n" + r.stderr.decode("utf-8", "replace")[-800:])
    print(f"{out} ({out.stat().st_size // 1024} KB)")


def selftest():
    old, new = "Go, Kafka. 3 services, 20% faster", "Built 3 services in Go and gRPC, 45% faster, with kafka"
    assert added(old, new) == ["Built", "gRPC", "45%"], added(old, new)
    with tempfile.TemporaryDirectory() as d:
        f = pathlib.Path(d, "a.html")
        f.write_text("<style>p{color:red}</style><h2>Kỹ năng</h2><p>Go &amp; <b>Kafka</b></p><!-- ẩn -->", encoding="utf-8")
        assert cv_text(f) == "Kỹ năng\nGo & Kafka"
    print("cv ok")


def main():
    cmd, args = (sys.argv[1:2] or [""])[0], sys.argv[2:]
    if cmd == "--selftest":
        selftest()
    elif cmd == "jd" and len(args) == 1:
        print(jd(args[0]))
    elif cmd == "text" and len(args) == 1:
        s = cv_text(args[0])
        if len(s.strip()) < 200:
            print("CẢNH BÁO: gần như không có chữ, có thể CV là ảnh. Máy lọc sẽ không đọc được.")
        print(s)
    elif cmd == "find" and len(args) > 1:
        s = cv_text(args[0])
        for t in args[1:]:
            print("có   " if has(t, s) else "KHÔNG", t)
    elif cmd == "new" and len(args) == 2:
        print("\n".join(added(cv_text(args[0]), cv_text(args[1]))) or "không có gì mới")
    elif cmd == "pdf" and len(args) == 2:
        to_pdf(*args)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
