#!/usr/bin/env python3
"""Chỗ duy nhất ghi hồ sơ, kết quả chấm và kết quả tra công ty.

data.py profile F.json   kiểm tra rồi lưu hồ sơ
data.py todo             tin chưa chấm, công ty chưa tra hoặc quá 30 ngày, tin ITviec cần kiểm tra
data.py company TÊN      kết quả đã lưu và link gợi ý của một công ty
data.py apply F.json     F = {"jobs": {url: {...}}, "companies": {tên: {...}}}, gộp vào dữ liệu cũ
data.py --selftest
"""
import datetime, json, pathlib, re, sys

from build import CO, ENUMS, LIVE
from common import CLOSED, CONTACT, TODAY, check_profile, company_key, has, load, profile, read_json, save, strings, visible

JOB = {"summary", "fit", "fit_why", "english", "years", "salary_jd", "posted", "status", "company"}
LINKS = pathlib.Path(__file__).resolve().parent.parent / "data/company-links.json"


def stale(c):
    return (datetime.date.fromisoformat(TODAY) - datetime.date.fromisoformat(c["checked"])).days > 30


def merge(jobs, companies, new):
    """Kiểm tra hết rồi mới ghi, để một dòng sai không làm hỏng dữ liệu."""
    bad, cos = [f"mục lạ {k}" for k in new.keys() - {"jobs", "companies"}], {}
    for u, v in new.get("jobs", {}).items():
        if u not in jobs:
            bad.append(f"không có tin {u}")
        bad += [f"{u}: trường lạ {k}" for k in v.keys() - JOB]
        bad += [f"{u}: {k} = {v[k]}" for k, ok in ENUMS.items() if k in v and v[k] not in ok]
    for n, v in new.get("companies", {}).items():
        full = cos[n] = {**companies.get(n, {}), "checked": TODAY, **v}
        bad += [f"{n}: thiếu {k}" for k in CO + ["match"] if full.get(k) in (None, "")]
        if full.get("live") not in LIVE[:3]:
            bad.append(f"{n}: live = {full.get('live')}")
        bad += [f"{n}: link lạ {s.get('url')}" for s in full.get("sources") or [] if not s.get("name") or not re.match(r"https://|$", s.get("url", "x"))]
    if any(CONTACT.search(s) for s in strings([[{k: x for k, x in v.items() if k != "sources"} for v in d.values()] for d in new.values()])):
        bad.append("có email hoặc số điện thoại, bỏ ra")
    if bad:
        sys.exit("KHÔNG GHI:\n" + "\n".join(bad))
    companies.update(cos)
    for u, v in new.get("jobs", {}).items():
        jobs[u].update(v)
        if "status" in v:
            jobs[u]["last_seen"] = TODAY


def links(name):
    return [f"{l['source']} {l['url']}" for c in read_json(LINKS)["companies"].values() if any(has(m, name) for m in c["match"]) for l in c["links"]]


def todo(jobs, companies, p):
    jobs = {u: j for u, j in jobs.items() if visible(j, p)}
    print("== CHƯA CHẤM")
    for u, j in jobs.items():
        if not j["fit"]:
            ask = "" if j["company"] else "\nCẦN ĐIỀN company và salary_jd"
            print(f"\n{u}\n{j['title']} | {j['company']} | {j['years']} | {','.join(j['stack'])}{ask}\n{j['jd'][:2500]}")
    live = [j for j in jobs.values() if j["status"] != CLOSED and j["company"]]
    order = {"cao": 0, "vừa": 1, "": 2}
    names = {}
    for j in live:
        if j["fit"] in order and not company_key(j["company"], companies):
            names[j["company"]] = min(order[j["fit"]], names.get(j["company"], 9))
    print("\n== CÔNG TY CHƯA TRA, tin khớp cao đứng trước")
    for n in sorted(names, key=names.get):
        print(f"{n} | {'; '.join(links(n)) or 'chưa có link gợi ý'}")
    used = {company_key(j["company"], companies) for j in live}
    print("\n== QUÁ 30 NGÀY, tra lại:", ", ".join(k for k, c in companies.items() if k in used and stale(c)) or "không")
    print("\n== ITVIEC CẦN KIỂM TRA CÒN MỞ:")
    print("\n".join(u for u, j in jobs.items() if "itviec.com" in u and j["status"] != CLOSED and j["last_seen"] != TODAY) or "không")


def check_links(d):
    bad, seen = [], set()
    for name, c in d["companies"].items():
        if set(c) != {"match", "links"} or not c["match"] or not c["links"]:
            bad.append(f"{name}: chỉ gồm match và links, không được trống")
        for l in c.get("links", []):
            if set(l) != {"source", "url"} or not l["url"].startswith("https://") or (name, l["url"]) in seen:
                bad.append(f"{name}: link sai hoặc trùng {l}")
            seen.add((name, l.get("url")))
    return bad


def selftest():
    jobs, cos = {"u": {"fit": "", "status": "mới"}}, {}
    co = dict(match=["a"], review="r", interview="i", live="có", salary_said="s", sources=[{"name": "VOZ", "url": "https://voz.vn/t/x.515355/post-44553387"}])
    merge(jobs, cos, {"jobs": {"u": {"fit": "cao", "status": "đang mở"}}, "companies": {"A": co}})
    assert jobs["u"]["fit"] == "cao" and jobs["u"]["last_seen"] == TODAY and cos["A"]["checked"] == TODAY and not stale(cos["A"])
    for wrong in ({"jobs": {"x": {}}}, {"jobs": {"u": {"fit": "tốt"}}}, {"companies": {"B": {"match": ["b"]}}}, {"tin": {}},
                  {"companies": {"B": {**co, "review": "gọi 0901234567"}}}, {"companies": {"B": {**co, "sources": [{"name": "x", "url": "javascript:1"}]}}}):
        try:
            merge(jobs, cos, wrong)
        except SystemExit:
            assert "B" not in cos
            continue
        raise AssertionError(wrong)
    assert not check_links(read_json(LINKS)), check_links(read_json(LINKS))
    assert check_links({"companies": {"A": {"match": ["a"], "links": [{"source": "x", "url": "http://a"}]}}})
    print("data ok")


def main():
    cmd, args = (sys.argv[1:2] or [""])[0], sys.argv[2:]
    if cmd == "--selftest":
        selftest()
    elif cmd == "profile" and args:
        save("profile.json", check_profile(read_json(args[0])))
        print("đã lưu hồ sơ")
    elif cmd == "todo":
        todo(load("jobs.json"), load("companies.json"), profile())
    elif cmd == "company" and args:
        name, companies = " ".join(args), load("companies.json")
        k = company_key(name, companies)
        print(json.dumps({k: companies[k]}, ensure_ascii=False, indent=1) + ("\nQUÁ 30 NGÀY, tra lại" if stale(companies[k]) else "") if k else "chưa tra")
        print("Link gợi ý:", "; ".join(links(name)) or "không có")
    elif cmd == "apply" and args:
        jobs, companies, new = load("jobs.json"), load("companies.json"), read_json(args[0])
        merge(jobs, companies, new)
        save("jobs.json", jobs)
        save("companies.json", companies)
        print(f"đã ghi {len(new.get('jobs', {}))} tin, {len(new.get('companies', {}))} công ty")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
