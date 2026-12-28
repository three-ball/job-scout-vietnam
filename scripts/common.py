"""Phần dùng chung: thư mục dữ liệu, đọc ghi JSON, so khớp từ khoá, hồ sơ, địa điểm."""
import datetime, json, os, pathlib, re, sys, unicodedata

DIR = pathlib.Path(os.environ.get("JOB_SCOUT_DIR") or "~/.job-scout").expanduser()
TODAY = datetime.date.today().isoformat()
UNKNOWN = "chưa rõ"
CLOSED = "đã đóng"
PLACES = {  # khoá trong hồ sơ: (nhãn trên bảng, tên để tìm trên LinkedIn, mẫu nhận diện)
    "hcm": ("HCM", "Ho Chi Minh City, Vietnam", r"ho chi minh|hồ chí minh|hcm|sài gòn|sai gon|saigon|thủ đức|quận \d"),
    "hanoi": ("Hà Nội", "Hanoi, Vietnam", r"ha noi|hà nội|hanoi|\bhn\b"),
    "danang": ("Đà Nẵng", "Da Nang, Vietnam", r"da nang|đà nẵng|danang"),
    "remote": ("Remote", "Vietnam", r"\bremote\b|làm việc từ xa"),
}
REMOTE_JD = re.compile(r"(fully|100%)[\s-]*remote|remote[\s-]*(first|position|role|job)\b|(location|mode|type|địa điểm|hình thức)\W{0,4}remote|work from anywhere|làm việc từ xa hoàn toàn", re.I)
CONTACT = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+|(?<![\d/])(?:\+?84|0)[\s.-]?\d{2,3}(?:[\s.-]?\d{3}){2}(?!\d)")

for stream in (sys.stdout, sys.stderr):  # Windows mặc định không phải UTF-8
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")


def load(name):
    p = DIR / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def save(name, data):
    DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
    tmp = DIR / (name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(DIR / name)


def read_json(path):
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))


def has(term, s):
    """Khớp nguyên từ. "back end" khớp cả backend, back-end. "Go" phân biệt hoa thường để không dính "go to"."""
    if term.lower() == "go":
        return bool(re.search(r"\bGo\b(?!-| to\b| live\b| beyond\b)|\bGOLANG\b|\b[Gg]olang\b", s))
    body = r"[\s-]*".join(re.escape(w) for w in re.split(r"[\s-]+", term.strip()))
    return bool(re.search(rf"(?<!\w){body}(?!\w)", s, re.I))


def places(s):
    s = unicodedata.normalize("NFC", s)
    return [k for k, (_, _, pat) in PLACES.items() if re.search(pat, s, re.I)]


def job_places(head, jd):
    """head là tên tin và địa điểm. JD hay nhắc "remote 1 ngày/tuần", nên chỉ nhận cách nói rõ là làm remote."""
    found = places(head)
    if "remote" not in found and REMOTE_JD.search(jd):
        found.append("remote")
    return found


def company_key(name, companies):
    return next((k for k, c in companies.items() if any(has(m, name) for m in c["match"])), "")


def visible(j, profile):
    """Đổi role hay địa điểm trong hồ sơ thì tin cũ chỉ ẩn đi, không bị xoá."""
    return (j["role"] in {r["name"] for r in profile["roles"]}
            and bool(set(j["places"]) & set(profile["locations"]))
            and not any(has(c, j["company"]) for c in profile["current_company"]))


def strings(x):
    if isinstance(x, dict):
        x = list(x.values())
    return [s for i in x for s in strings(i)] if isinstance(x, list) else [str(x)]


def check_profile(p):
    lists = ["strong", "some", "missing", "locations", "current_company", "skip_titles", "avoid", "telegram_groups"]
    bad = [f"{k} phải là danh sách chữ" for k in lists
           if not isinstance(p.get(k), list) or not all(isinstance(x, str) and x.strip() for x in p[k])]
    bad += [f"thiếu {k}" for k in ("years", "english", "salary") if p.get(k) in (None, "")]
    bad += [f"trường lạ {k}" for k in p.keys() - {*lists, "years", "english", "salary", "live_coding", "roles"}]
    if p.get("live_coding") not in ("tránh", "không ngại"):
        bad.append('live_coding phải là "tránh" hoặc "không ngại"')
    if not p.get("locations") or set(p["locations"]) - set(PLACES):
        bad.append(f"locations phải chọn trong {list(PLACES)}")
    roles = p.get("roles")
    if not isinstance(roles, list) or not 1 <= len(roles) <= 3:
        bad.append("roles phải có 1 đến 3 role")
    else:
        bad += [m for r in roles for m in check_role(r)]
    if any(CONTACT.search(s) for s in strings(p)):
        bad.append("có email hoặc số điện thoại, bỏ ra")
    if bad:
        sys.exit("HỒ SƠ SAI, KHÔNG GHI:\n" + "\n".join(bad))
    return p


def check_role(r):
    bad = [f"role {r.get('name')}: thiếu {k}" for k in ("name", "search", "title") if not r.get(k)]
    bad += [f"role {r.get('name')}: {k} phải là danh sách" for k in ("search", "title", "must") if not isinstance(r.get(k, []), list)]
    return bad


def profile():
    p = load("profile.json")
    if not p:
        sys.exit("CHƯA CÓ HỒ SƠ. Chạy /job-scout:profile trước.")
    return check_profile(p)


SAMPLE = dict(years=3, strong=["Go"], some=[], missing=[], english="đọc tốt", salary="không nêu", live_coding="tránh",
              locations=["hcm"], current_company=["Acme"], skip_titles=["intern"], avoid=[], telegram_groups=[],
              roles=[dict(name="Backend Go", search=["golang"], title=["golang", "back end"], must=["golang", "go"])])


def selftest():
    assert has("back end", "Senior Backend Dev") and has("back end", "Back-End") and not has("java", "JavaScript")
    assert has("go", "We use Go and Kafka") and not has("go", "Go to market") and has("go", "golang")
    assert has("c++", "C++ dev") and has(".net", "Senior .NET Engineer") and has("c#", "C#/.NET")
    assert places("Quận 1, Ho Chi Minh City") == ["hcm"] and places("Hanoi or remote") == ["hanoi", "remote"]
    assert places(unicodedata.normalize("NFD", "Đà Nẵng")) == ["danang"]
    assert job_places("Dev, Hanoi", "Hybrid: Remote 1 ngày/tuần") == ["hanoi"] and job_places("Dev (Remote)", "") == ["remote"]
    assert job_places("Dev, HCM", "Working mode: #Remote") == ["hcm", "remote"]
    assert CONTACT.sub("", "gọi 0901 234 567 hoặc a.b@c.vn") == "gọi  hoặc " and not CONTACT.search("lương 30.000.000 - 50.000.000")
    check_profile(SAMPLE)
    for wrong in ({"locations": ["hue"]}, {"roles": []}, {"english": "a@b.vn"}, {"ten": "x"}, {"live_coding": "ghét"}, {"strong": "Go"}):
        try:
            check_profile({**SAMPLE, **wrong})
        except SystemExit:
            continue
        raise AssertionError(wrong)
    j = dict(role="Backend Go", places=["hcm"], company="Foo")
    assert visible(j, SAMPLE) and not visible({**j, "company": "ACME Corp"}, SAMPLE) and not visible({**j, "places": ["hanoi"]}, SAMPLE)
    print("common ok")


if __name__ == "__main__":
    selftest()
