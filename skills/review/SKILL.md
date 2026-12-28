---
name: review
description: Tra review một công ty IT ở Việt Nam, gồm môi trường làm việc, các vòng phỏng vấn, có live coding không, lương người ta kể, kèm link nguồn. Dùng khi người dùng hỏi "công ty X thế nào", "review công ty X", "phỏng vấn X mấy vòng", "lương X bao nhiêu", hoặc khi job-scout cần tra công ty cho bảng.
---

# Tra công ty

Trả lời bằng ngôn ngữ và cách xưng hô người dùng đang dùng. `$S` = `${CLAUDE_PLUGIN_ROOT}/scripts`. Máy không có `python3` thì dùng `python`.

Xem đã có gì chưa: `python3 "$S/data.py" company "<tên>"`. Có rồi và chưa quá 30 ngày thì dùng luôn.

## Tìm ở đâu

Dùng WebSearch, 2-4 lượt mỗi công ty, thêm tên role nếu cần:

- `<công ty> review phỏng vấn voz`
- `<công ty> interview Glassdoor NodeFlair Vietnam`
- `<công ty> note8 review lương`
- `<công ty> levels.fyi Vietnam salary` với công ty lớn

| Nguồn | Cách đọc |
|---|---|
| VOZ | Chỉ dùng đoạn WebSearch trả về, kèm link để người dùng tự đọc. **Không mở trang VOZ** bằng WebFetch, script hay Chrome: `robots.txt` của họ cấm bot Claude. Người dùng dán nội dung vào thì tóm tắt giúp. |
| Glassdoor, Indeed, NodeFlair, Reddit, levels.fyi | Chỉ dùng đoạn WebSearch trả về |
| note8.vn, Viblo, trang tuyển dụng của công ty | WebSearch tìm link, WebFetch đọc trang |
| ITviec | Có Chrome thì theo [references/chrome.md](references/chrome.md), không thì chỉ WebSearch |
| Telegram | Chỉ khi hồ sơ có `telegram_groups` và có Chrome |

Thread tổng hợp nằm trong mục `threads` của `${CLAUDE_PLUGIN_ROOT}/data/company-links.json`, đưa cho người dùng khi họ muốn đọc thêm.

Không dùng Blind (cấm bot), 1900.com.vn (đã đổi chủ), Facebook (đòi đăng nhập). Trang nào chặn thì dừng, không tìm đường vòng, và nói là không đọc được.

## Tránh ghi nhầm

- Đối chiếu tên công ty trong tiêu đề hoặc URL của từng kết quả. Phần tóm tắt của công cụ tìm kiếm từng gán review của công ty khác.
- Tên trùng nhau (Zalo và Zalopay, công ty mẹ ở nước ngoài và chi nhánh Việt Nam) thì tách riêng và ghi rõ.
- note8 là nguồn phụ, vài bài giống văn máy viết lại. Không kết luận chỉ từ note8.
- Lời kể cũ hơn 2 năm thì ghi năm.

## Ghi kết quả

`python3 "$S/data.py" apply F.json`

```json
{"jobs": {}, "companies": {"Tên": {"match": ["tên viết thường có trong tên công ty"], "review": "...", "interview": "...", "live": "chưa rõ", "salary_said": "...", "sources": [{"name": "VOZ", "url": "https://voz.vn/t/x.515355/post-44553387"}]}}}
```

- `live` là viết code trước mặt người phỏng vấn. Bài test online hay bài mang về không tính, ghi trong `interview`. "không" chỉ khi có nguồn nói vậy, hoặc JD liệt kê đủ vòng mà không có vòng code. "có" khi nguồn nói về cả công ty hoặc đúng loại vị trí. Lời kể của vị trí khác thì để "chưa rõ" và ghi trong `interview`.
- `salary_said`: kèm vị trí và năm. Không tự ước lượng.
- Tra mà không thấy thì ghi "chưa rõ". Nguồn bị chặn thì ghi "không đọc được <nguồn>", không ghi như đã tra xong.
- Viết lại bằng lời mình, một hai câu, có link. Không chép nguyên văn, không ghi tên người đăng hay tên nhân viên.
- `match` đủ dài để không dính công ty khác.

## Trả lời

Người dùng hỏi riêng một công ty thì ghi dữ liệu trước, rồi tin nhắn cuối phải chứa đủ kết quả: review, các vòng phỏng vấn, live coding, lương, link từng nguồn. Không kết thúc bằng câu "đã lưu". Nói rõ đây là lời kể ẩn danh chưa kiểm chứng.
