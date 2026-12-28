#!/usr/bin/env python3
"""Quét LinkedIn, VietnamWorks, awesome-jobs theo hồ sơ, gộp vào jobs.json, đánh dấu tin đã đóng.

scan.py                quét và cập nhật
scan.py count F.json   đếm nhanh số tin cho từng role gợi ý; F = {"locations": [...], "skip_titles": [...], "roles": [...]}
scan.py import F.json  nạp tin lấy bằng Chrome (danh sách tin, ví dụ ITviec)
scan.py check URL...   kiểm tra tin còn mở không
scan.py --selftest
"""
import datetime, html, json, re, sys, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

from common import CLOSED, CONTACT, PLACES, SAMPLE, TODAY, UNKNOWN, check_role, has, job_places, load, places, profile, read_json, save

UA = "Mozilla/5.0 (compatible; job-scout-vietnam)"
LI = "https://www.linkedin.com/jobs-guest/jobs/api/"
VNW = "https://ms.vietnamworks.com/job-search/v1.0/search"
AWESOME = "https://api.github.com/repos/awesome-jobs/vietnam/issues"
MAX_AGE = 60  # ngày; awesome-jobs có hơn 1.000 tin cũ không ai đóng


def get(url, data=None):
    """Trả về (mã HTTP, nội dung). Gặp 429 thì chờ rồi thử lại."""
    headers = {"User-Agent": UA}
    if data is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(data).encode()
    code = 0
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data, headers), timeout=30) as r:
                return r.status, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            code = e.code
            if code != 429:
                return code, ""
            time.sleep(15 * (attempt + 1))
        except OSError:
            time.sleep(5)
    return code, ""


def text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def grab(pattern, s):
    m = re.search(pattern, s, re.S)
    return text(m[1]) if m else ""


def title_ok(title, p):
    return not any(has(t, title) for t in p["skip_titles"]) and any(has(t, title) for r in p["roles"] for t in r["title"])


def role(title, jd, p):
    """Role đầu tiên khớp tên tin; role có "must" thì tên hoặc JD phải có ít nhất một từ trong đó."""
    for r in p["roles"]:
        if any(has(t, title) for t in r["title"]) and (not r.get("must") or any(has(m, f"{title} {jd}") for m in r["must"])):
            return r["name"]
    return None


def years(jd):
    # Bỏ câu kể thành tích công ty ("over 20 years"): chỉ nhận số <= 15.
    for m in re.finditer(r"(?<![\d.])(\d{1,2}(?:\.\d)?)\s*(?:[-–]\s*(\d{1,2}))?\s*\+?\s*(?:years?|yrs|yoe|năm)", jd, re.I):
        if float(m[1]) <= 15 and not re.search(r"(over|last|past|(?<!look )(?<!looking )\bfor)\s*(the last\s*)?$", jd[max(0, m.start() - 15):m.start()], re.I):
            return m[1] + ("-" + m[2] if m[2] else "+")
    return UNKNOWN


def linkedin_id(url):
    return re.search(r"(\d{10})", url)[1]


def key(url):
    """VietnamWorks đổi phần giữa của link theo ngày, chỉ mã cuối là cố định."""
    m = re.search(r"vietnamworks\.com/.*?(\d+)-jv", url)
    return m[1] if m else url


def linkedin_cards(p, warn, pages=(0, 10, 20), terms=None):
    """{id: tin}. LinkedIn bỏ qua bộ lọc remote khi không đăng nhập, nên thêm chữ remote vào từ khoá."""
    cards = {}
    for place in p["locations"]:
        for kw in terms or dict.fromkeys(s for r in p["roles"] for s in r["search"]):
            for start in pages:
                q = {"keywords": f"{kw} remote" if place == "remote" else kw, "location": PLACES[place][1], "f_TPR": "r2592000", "start": start}
                code, r = get(f"{LI}seeMoreJobPostings/search?{urllib.parse.urlencode(q)}")
                time.sleep(2)
                if code != 200:
                    warn.append(f"LinkedIn '{kw}' ở {PLACES[place][0]}: HTTP {code}")
                    break
                items = r.split("<li>")[1:]
                for b in items:
                    m = re.search(r'linkedin\.com/jobs/view/[^"?]*?(\d{10})', b)
                    title = grab(r'base-search-card__title">(.*?)</', b)
                    if not m or not title_ok(title, p):
                        continue
                    cards.setdefault(m[1], dict(
                        url=f"https://www.linkedin.com/jobs/view/{m[1]}/", title=title, source="LinkedIn", salary_jd="không ghi",
                        posted=grab(r'datetime="([^"]+)"', b) or UNKNOWN, places=places(f"{title} " + grab(r'job-search-card__location">(.*?)<', b))))
                if len(items) < 10:
                    break
    return cards


def linkedin_details(ids):
    # 3 luồng: nhanh hơn mà chưa thấy LinkedIn trả 429 liên tục.
    with ThreadPoolExecutor(3) as pool:
        return dict(zip(ids, pool.map(linkedin_detail, ids)))


def linkedin_detail(job_id):
    code, r = get(f"{LI}jobPosting/{job_id}")
    time.sleep(1)
    if code == 404:
        return {"closed": True}
    if code != 200:
        return None  # không rõ, giữ nguyên trạng thái cũ
    return {
        "closed": "No longer accepting" in r or "closed-job" in r,
        "company": grab(r"topcard__org-name-link[^>]*>(.*?)</a>", r) or grab(r'topcard__flavor">(.*?)<', r),
        "location": grab(r"topcard__flavor--bullet[^>]*>(.*?)<", r),
        "jd": grab(r"show-more-less-html__markup[^>]*>(.*?)</div>", r),
    }


def scan_linkedin(p, known, warn):
    out, cards = [], linkedin_cards(p, warn)
    todo = [i for i, c in cards.items() if c["url"] not in known]
    for i, d in linkedin_details(todo).items():
        if d is None or (not d["closed"] and not (d["company"] and d["jd"])):
            warn.append(f"không đọc được chi tiết LinkedIn {i}")
        elif not d["closed"]:
            c = cards[i]
            out.append({**c, "company": d["company"], "jd": d["jd"], "role": role(c["title"], d["jd"], p),
                        "places": [k for k in PLACES if k in {*c["places"], *job_places(d["location"], d["jd"])}]})
    return out


def scan_vnw(p, warn):
    out, ok = {}, True
    for kw in dict.fromkeys(s for r in p["roles"] for s in r["search"]):
        code, r = get(VNW, {"query": kw, "page": 0, "hitsPerPage": 50})
        if code != 200:
            warn.append(f"VietnamWorks '{kw}': HTTP {code}")
            ok = False
            continue
        for j in json.loads(r)["data"]:
            if not title_ok(j["jobTitle"], p):
                continue
            jd = text(f"{j.get('jobDescription') or ''} {j.get('jobRequirement') or ''}")
            where = " ".join(l.get("cityName") or "" for l in j.get("workingLocations") or []) + " " + j["jobTitle"]
            out[j["jobUrl"]] = dict(url=j["jobUrl"], title=j["jobTitle"], company=j["companyName"], role=role(j["jobTitle"], jd, p), jd=jd,
                                    places=job_places(where, jd), salary_jd=j.get("prettySalary") or "không ghi",
                                    posted=(j.get("approvedOn") or "")[:10] or UNKNOWN, source="VietnamWorks")
    return out, ok


def awesome_job(i, p):
    body = i.get("body") or ""
    title = i["title"]
    # Một issue có thể gộp nhiều job: tên issue không khớp thì tìm trong các dòng ngắn của nội dung.
    lines = [title] + [l.strip(" #*-•>|") for l in body.splitlines() if len(l) < 90]
    hit = next((l for l in lines if title_ok(l, p) and role(l, body, p)), None)
    if not hit or any(has(t, title) for t in p["skip_titles"]):
        return None
    # company và salary_jd để trống: tin viết tự do, Claude đọc rồi điền; build.py chặn nếu quên.
    return dict(url=i["html_url"], title=title, company="", role=role(hit, body, p), jd=text(body),
                places=[k for k in PLACES if k in job_places(title, body) or k != "remote" and k in places(body)],
                salary_jd="", posted=i["created_at"][:10], source="awesome-jobs")


def scan_awesome(p, warn):
    out, live = {}, set()
    oldest = (datetime.date.today() - datetime.timedelta(days=MAX_AGE)).isoformat()
    for page in range(1, 11):
        code, r = get(f"{AWESOME}?state=open&sort=created&direction=desc&per_page=100&page={page}")
        if code != 200:
            warn.append(f"awesome-jobs: HTTP {code}" + (" (GitHub giới hạn 60 lượt mỗi giờ)" if code == 403 else ""))
            return out, live, False
        issues = json.loads(r)
        fresh = [i for i in issues if i["created_at"][:10] >= oldest and "pull_request" not in i]
        for i in fresh:
            live.add(i["html_url"])
            j = awesome_job(i, p)
            if j:
                out[j["url"]] = j
        if len(issues) < 100 or issues[-1]["created_at"][:10] < oldest:
            break
    return out, live, True


def add(jobs, j, p):
    jd = CONTACT.sub("[ẩn]", j.pop("jd", ""))
    jobs[j["url"]] = {
        **j, "jd": jd[:6000], "years": j.get("years") or years(f"{j['title']} {jd}"),
        "stack": [s for s in p["strong"] + p["some"] + p["missing"] if has(s, jd)],
        "summary": "", "fit": "", "fit_why": "", "english": "", "first_seen": TODAY, "last_seen": TODAY, "status": "mới",
    }


def is_closed(url):
    """True, False, hoặc None nếu không biết."""
    if "linkedin.com" in url:
        d = linkedin_detail(linkedin_id(url))
        return d and d["closed"]
    if "github.com" in url:
        code, r = get(url.replace("https://github.com", "https://api.github.com/repos"))
        return json.loads(r)["state"] == "closed" if code == 200 else True if code in (404, 410) else None
    if "vietnamworks.com" in url:
        code, _ = get(url)
        return True if code in (404, 410) else False if code == 200 else None
    return None  # ITviec: kiểm tra bằng Chrome


def refresh(jobs, vnw, awesome, awesome_ok, warn):
    closed = 0
    due = [u for u, j in jobs.items() if j["status"] != CLOSED and j["last_seen"] != TODAY]
    details = linkedin_details([linkedin_id(u) for u in due if "linkedin.com" in u])
    for url in due:
        if "linkedin.com" in url:
            d = details[linkedin_id(url)]
            gone = d and d["closed"]
        elif "github.com" in url:
            gone = url not in awesome if awesome_ok else None
        elif "vietnamworks.com" in url:
            # Vắng trong 50 kết quả đầu chưa chắc là đóng, nên hỏi lại chính trang tin.
            gone = False if url in vnw else is_closed(url)
        else:
            continue
        if gone is None:
            warn.append(f"không kiểm tra lại được: {url}")
        elif gone:
            jobs[url]["status"], closed = CLOSED, closed + 1
        else:
            jobs[url].update(status="đang mở", last_seen=TODAY)
    return closed


def keep(found, jobs, p):
    return [j for j in found if j["url"] not in jobs and j["role"] and set(j["places"]) & set(p["locations"])]


def scan(p, jobs, warn):
    with ThreadPoolExecutor(3) as pool:  # ba trang khác nhau, chạy cùng lúc
        li = pool.submit(scan_linkedin, p, jobs, warn)
        vn = pool.submit(scan_vnw, p, warn)
        aw = pool.submit(scan_awesome, p, warn)
        (vnw, _), (awesome, live, ok) = vn.result(), aw.result()
        known = {key(u): u for u in jobs}
        vnw = {known.get(key(u), u): j for u, j in vnw.items()}
        found = li.result() + [{**j, "url": u} for u, j in vnw.items()] + list(awesome.values())
    return keep(found, jobs, p), refresh(jobs, vnw, live, ok, warn)


def count(draft, warn):
    p = {"skip_titles": [], **draft}
    bad = [m for r in p["roles"] for m in check_role(r)] + [f"địa điểm lạ {x}" for x in set(p["locations"]) - set(PLACES)]
    if bad:
        sys.exit("\n".join(bad))
    awesome = scan_awesome(p, warn)[0].values()
    for r in p["roles"]:
        one = {**p, "roles": [r]}
        li = [c for c in linkedin_cards(one, warn, pages=(0, 10), terms=r["search"][:1]).values() if set(c["places"]) & set(p["locations"])]
        vn = keep(scan_vnw(one, warn)[0].values(), {}, one)
        aw = keep([j for j in awesome if j["role"] == r["name"]], {}, one)
        print(f"{r['name']}: ít nhất {len(li) + len(vn) + len(aw)} tin (LinkedIn {len(li)}, VietnamWorks {len(vn)}, awesome-jobs {len(aw)})")


def selftest():
    assert years("Over 20 years of trust. We need 3+ years of Go") == "3+"
    assert years("3–6 years of experience") == "3-6" and years("no number") == UNKNOWN
    assert years("What We’re Looking For 5+ years") == "5+" and years("At least 2.5 years of DevOps") == "2.5+"
    assert years("Senior Java 6+ YOE") == "6+"
    p = SAMPLE
    assert role("Backend Engineer", "we use Go and Kafka", p) == "Backend Go" and role("Backend Engineer", "Java. Go to market fast", p) is None
    assert title_ok("Golang Dev", p) and not title_ok("Golang Intern", p) and not title_ok("Designer", p)
    issue = dict(html_url="https://github.com/awesome-jobs/vietnam/issues/1", created_at=TODAY + "T00:00:00Z", title="We are hiring in HCMC",
                 body="- Senior Golang Engineer\n- QA\nLiên hệ hr@x.vn 0901234567")
    j = awesome_job(issue, p)
    assert j["role"] == "Backend Go" and j["places"] == ["hcm"] and awesome_job({**issue, "body": "QA only"}, p) is None
    assert len(keep([j], {}, p)) == 1 and not keep([j], {j["url"]: 1}, p) and not keep([{**j, "places": ["hanoi"]}], {}, p)
    assert key("https://www.vietnamworks.com/a-1795079437102986972-2133194-jv") == key("https://www.vietnamworks.com/a-2133194-jv") == "2133194"
    jobs = {}
    add(jobs, dict(j), p)
    saved = jobs[j["url"]]
    assert "hr@x.vn" not in saved["jd"] and "0901234567" not in saved["jd"] and saved["status"] == "mới"
    saved["last_seen"] = "2000-01-01"
    assert refresh(jobs, {}, set(), False, []) == 0 and saved["status"] == "mới"  # nguồn lỗi thì không được đánh dấu đóng
    assert refresh(jobs, {}, set(), True, []) == 1 and saved["status"] == CLOSED
    print("scan ok")


def main():
    cmd, args = (sys.argv[1:2] or ["scan"])[0], sys.argv[2:]
    warn = []
    if cmd == "--selftest":
        return selftest()
    if cmd == "check":
        for u in args:
            c = is_closed(u)
            print({True: CLOSED, False: "còn mở", None: "không biết"}[c], u)
        return
    if cmd == "count" and args:
        count(read_json(args[0]), warn)
    elif cmd in ("scan", "import"):
        p, jobs, closed = profile(), load("jobs.json"), 0
        if cmd == "import":
            raw = [{**j, "places": job_places(f"{j['title']} {j['location']}", j["jd"]), "role": role(j["title"], j["jd"], p)} for j in read_json(args[0])]
            for j in raw:
                del j["location"]
            found = keep(raw, jobs, p)
        else:
            found, closed = scan(p, jobs, warn)
        for j in found:
            add(jobs, j, p)
        save("jobs.json", jobs)
        print(f"mới {len(found)} | đóng {closed} | tổng {len(jobs)}")
        for j in found:
            s = jobs[j["url"]]
            print(f"{s['role']} | {s['title']} | {s['company'] or '?'} | {s['years']} | {s['salary_jd'] or '?'} | {s['url']}")
    else:
        sys.exit(__doc__)
    for w in warn:
        print("CẢNH BÁO:", w)


if __name__ == "__main__":
    main()
