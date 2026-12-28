#!/usr/bin/env python3
"""Sinh index.html từ jobs.json và companies.json. build.py | build.py --selftest"""
import json, pathlib, sys

from common import CLOSED, DIR, PLACES, SAMPLE, TODAY, company_key, load, profile, visible

FIELDS = ["url", "title", "company", "role", "summary", "fit", "fit_why", "years", "english", "salary_jd", "source", "posted", "first_seen", "status"]
ENUMS = {"fit": ["cao", "vừa", "thấp"], "status": ["mới", "đang mở", CLOSED]}
CO = ["review", "interview", "live", "salary_said", "sources", "checked"]
LIVE = ["không", "chưa rõ", "có", "chưa tra"]


def rows(jobs, companies, p):
    bad, out = [], []
    for u, j in jobs.items():
        if not visible(j, p):
            continue
        bad += [f"{u}: thiếu {f}" for f in FIELDS if not j.get(f)]
        bad += [f"{u}: {f} = {j.get(f)}" for f, ok in ENUMS.items() if j.get(f) and j[f] not in ok]
        if not u.startswith("https://"):
            bad.append(f"{u}: link lạ")
        out.append({**{f: j.get(f) for f in FIELDS}, "places": [PLACES[k][0] for k in j["places"]], "co": company_key(j["company"], companies)})
    if bad:
        sys.exit("DỮ LIỆU THIẾU:\n" + "\n".join(bad))
    live = lambda r: 0 if p["live_coding"] == "không ngại" else LIVE.index(companies[r["co"]]["live"]) if r["co"] else 3
    out.sort(key=lambda r: r["posted"] if r["posted"][:1] == "2" else "", reverse=True)
    out.sort(key=lambda r: (r["status"] == CLOSED, ENUMS["fit"].index(r["fit"]), live(r)))
    return out


def page(jobs, companies, p, template):
    data = {"updated": TODAY, "avoid_live": p["live_coding"] == "tránh", "jobs": rows(jobs, companies, p),
            "companies": {k: {f: c[f] for f in CO} for k, c in companies.items()}}
    # "<" thành \u003c để nội dung cào về không đóng được thẻ <script>.
    return template.replace("/*DATA*/", json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")), len(data["jobs"])


def selftest():
    j = {f: "x" for f in FIELDS} | {"fit": "cao", "status": "mới", "company": "Zalopay", "title": "</script><b>", "role": "Backend Go", "places": ["hcm"]}
    c = {f: "x" for f in CO} | {"live": "có", "match": ["zalo"], "sources": []}
    html, n = page({"https://a": j}, {"Zalo": c}, SAMPLE, "/*DATA*/")
    assert n == 1 and "</script>" not in html and '"co": ""' in html  # "zalo" không được ăn nhầm "Zalopay"
    two = {"https://a": {**j, "company": "Zalo", "posted": "2026-02-02"}, "https://b": {**j, "company": "Khác", "posted": "2026-01-01"},
           "https://c": {**j, "status": CLOSED}}
    cos = {"Zalo": c, "Khác": {**c, "match": ["khác"], "live": "không"}}
    order = lambda pref: [r["company"] for r in rows(two, cos, {**SAMPLE, "live_coding": pref})]
    assert order("tránh") == ["Khác", "Zalo", "Zalopay"] and order("không ngại") == ["Zalo", "Khác", "Zalopay"]
    try:
        page({"https://a": {**j, "fit_why": ""}}, {}, SAMPLE, "")
    except SystemExit as e:
        assert "thiếu fit_why" in str(e)
    else:
        raise AssertionError("phải báo thiếu trường")
    print("build ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
    else:
        tpl = (pathlib.Path(__file__).resolve().parent.parent / "assets/template.html").read_text(encoding="utf-8")
        html, n = page(load("jobs.json"), load("companies.json"), profile(), tpl)
        (DIR / "index.html").write_text(html, encoding="utf-8")
        print(f"{n} tin -> {DIR / 'index.html'}")
