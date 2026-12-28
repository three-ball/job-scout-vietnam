# Đọc nguồn qua Chrome

Chỉ dùng khi phiên có công cụ `mcp__claude-in-chrome__*` và Chrome đang kết nối. Mở tab mới, xong thì đóng. Không đăng nhập thay người dùng, không vượt captcha.

Chuỗi trả về từ `javascript_tool` bị cắt ở khoảng 1000 ký tự. Muốn đọc dài: gán vào `window.out`, rồi
`document.body.innerHTML='<main><pre></pre></main>';document.querySelector('pre').textContent=window.out`, sau đó gọi `get_page_text`.
Việc dài thì chạy nền trong trang (`(async()=>{...;window.done=1})()`) rồi chờ `window.done`.

## ITviec

Mở `https://itviec.com/it-jobs` rồi chạy trong trang. Fetch lần lượt, nghỉ khoảng 900ms, vì gọi nhiều cùng lúc bị 429. Thay `KEYS` bằng từ khoá của role, `CITIES` bằng `ho-chi-minh-hcm`, `ha-noi`, `da-nang` theo hồ sơ.

```js
const KEYS=['golang'],CITIES=['ho-chi-minh-hcm'];
const slugs=new Set();for(const c of CITIES)for(const k of KEYS)for(const pg of [1,2]){const d=new DOMParser().parseFromString(await(await fetch(`/it-jobs/${k}/${c}?page=${pg}`)).text(),'text/html');d.querySelectorAll('[data-search--job-selection-job-slug-value]').forEach(e=>slugs.add(e.getAttribute('data-search--job-selection-job-slug-value')));await new Promise(r=>setTimeout(r,900))}
[...slugs].join('\n')
```

- **Tin**: `/it-jobs/<slug>`. HTTP 410 là đã đóng. Lương chỉ hiện khi người dùng đang đăng nhập; không hiện thì ghi "không hiện". Lấy lương từ chính tin đó, vì cụm "up to" đầu tiên trong trang có thể là quảng cáo. "x days ago" cũng vậy, nên ngày đăng ghi "chưa rõ".
- **Review**: `/companies/<slug>/review`. Kiểm tra tên trong `h1`, vì slug sai có thể chuyển sang công ty khác. Chữ bị làm mờ là chữ giả, bỏ qua. "Newest reviews from other companies" là của công ty khác.

File để `scan.py import`:

```json
[{"url": "https://itviec.com/it-jobs/<slug>", "title": "...", "company": "...", "location": "Ho Chi Minh", "jd": "...", "salary_jd": "không hiện", "posted": "chưa rõ", "source": "ITviec"}]
```

## Telegram

`https://web.telegram.org/a/`, khi người dùng đã đăng nhập sẵn. Bấm ô tìm kiếm, gõ tên công ty, chờ 3 giây, đọc mục Messages và chỉ giữ kết quả thuộc các nhóm trong `telegram_groups` của hồ sơ. Kết quả chứa link nhiều tham số có thể bị công cụ chặn; bỏ các ký tự `?&=;` trước khi trả về.

Chỉ gõ tìm và đọc. Không nhắn, không vào nhóm, không bấm link, không mở tin nhắn, vì mở ra có thể làm nó thành đã đọc. Global Search là kênh lạ, bỏ qua. Nguồn ghi `{"name": "Telegram, nhóm riêng", "url": ""}`, không ghi tên nhóm hay người đăng.
