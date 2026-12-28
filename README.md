# job-scout-vietnam

Plugin Claude Code giúp dân IT Việt Nam tìm việc: đọc CV, hỏi vài câu, gợi ý role, quét tin tuyển dụng, tra review công ty, rồi gom vào một bảng HTML trên máy bạn.

*A Claude Code plugin for IT job hunting in Vietnam. It learns your background from your CV and code, suggests roles, scans job posts, looks up company reviews, and builds one local HTML table. Docs are in Vietnamese.*

Mỗi dòng trong bảng có: link tin, mô tả ngắn, độ khớp với CV và lý do, số năm, tiếng Anh, các vòng phỏng vấn, có live coding không, lương JD ghi, lương người ta kể, review công ty, link nguồn. Không tìm thấy thì ghi "chưa rõ", không đoán.

![Bảng việc làm IT: mỗi dòng một tin, có độ khớp, yêu cầu, phỏng vấn, lương, review và nguồn](docs/images/bang-viec-lam.png)

*Ảnh dùng dữ liệu ví dụ, không phải công ty thật.*

## Cài

Cần [Claude Code](https://claude.com/claude-code) và Python 3.9 trở lên. Không cần cài thêm thư viện.

```
/plugin marketplace add three-ball/job-scout-vietnam
/plugin install job-scout@job-scout-vietnam
```

## Dùng

| Lệnh | Việc |
|---|---|
| `/job-scout:profile` | Chạy một lần đầu. Đọc CV, xin scan code (Allow/Deny), hỏi khoảng 10 câu, gợi ý 3-5 role kèm số tin đang mở, bạn chọn tối đa 3 |
| `/job-scout:scan` | Chạy mỗi ngày. Quét tin mới, chấm độ khớp, tra công ty, rồi tự đưa ra bảng |
| `/job-scout:review <công ty>` | Tra riêng một công ty |
| `/job-scout:cv <link tin>` | So CV với JD, kiểm tra máy lọc (ATS) đọc được không, đề xuất sửa từng câu, bạn duyệt rồi xuất CV riêng cho tin đó |

Mỗi lượt quét tự đưa ra bảng. Claude Code của bạn có công cụ artifact thì bảng được đăng lên claude.ai ở chế độ riêng tư, các lượt sau cập nhật đè cùng một link. Không có thì mở file `~/.job-scout/index.html`. Lượt quét đầu mất vài phút, cộng thêm thời gian Claude chấm tin và tra công ty.

Hỗ trợ HCM, Hà Nội, Đà Nẵng và remote.

### Sửa CV theo tin

CV mới nằm ở `~/.job-scout/cv/`, file gốc giữ nguyên. Plugin chỉ thêm kỹ năng bạn xác nhận có làm, và không chấm "điểm ATS", vì mỗi công ty lọc một kiểu. Bản mới dùng mẫu một cột, không giữ giao diện CV cũ.

Xuất PDF cần Chrome, Chromium hoặc Edge; không có thì bạn tự in từ file HTML. Để kiểm tra chữ trong PDF như máy lọc, cài thêm `pdftotext` (gói poppler) hoặc `pypdf`.

## Nguồn

- **Tin tuyển dụng:** LinkedIn (trang công khai), VietnamWorks, [awesome-jobs/vietnam](https://github.com/awesome-jobs/vietnam). Có [Claude in Chrome](https://claude.com/chrome) thì thêm ITviec.
- **Review:** kết quả tìm kiếm web cho VOZ, Glassdoor, Indeed, NodeFlair, Reddit, levels.fyi; đọc thêm note8.vn và Viblo. Có Chrome thì thêm ITviec và nhóm Telegram bạn chỉ định.

Plugin không mở trang VOZ, vì `robots.txt` của họ cấm bot Claude. Bảng có link thread để bạn tự đọc.

## Dữ liệu của bạn

- Hồ sơ, tin và bảng nằm ở `~/.job-scout/` trên máy bạn. Plugin không có server. Bảng, gồm cả nhận xét độ khớp, được đăng lên tài khoản claude.ai của bạn nếu có công cụ artifact, và chỉ bạn xem được cho tới khi bạn chia sẻ. Không muốn thì bảo Claude "chỉ dùng HTML". Muốn xoá thì xoá thư mục đó.
- Chỉ scan code khi bạn chọn Allow và tự đưa đường dẫn. Claude được dặn chỉ đọc code, không mở `.env`, key hay file bí mật.
- CV và code bạn cho đọc **sẽ gửi tới model AI** qua Claude Code. Kiểm tra quy định công ty trước khi trỏ vào code công ty.
- CV đã sửa chứa số điện thoại và email nên chỉ nằm trên máy, không đăng lên artifact.
- Hồ sơ chỉ lưu kỹ năng và tiêu chí. Script từ chối lưu nếu thấy email hoặc số điện thoại.

## Cần biết trước

- Review, phỏng vấn, lương "người ta kể" là lời kể ẩn danh, chưa kiểm chứng.
- Các trang tuyển dụng có thể cấm đọc tự động trong điều khoản của họ. Plugin quét chậm và dừng khi bị chặn, nhưng bạn tự chịu trách nhiệm khi dùng. Đừng chạy liên tục.
- Trang đổi cấu trúc thì có thể đọc hỏng. Plugin sẽ in dòng `CẢNH BÁO`.
- Plugin không nộp hồ sơ, không nhắn HR, không đăng nhập thay bạn.

## Góp link review

[`data/company-links.json`](data/company-links.json) là danh sách công ty kèm link công khai. Chỉ nhận link, không nhận nội dung review. Thêm xong chạy kiểm tra rồi gửi PR:

```bash
python3 scripts/data.py --selftest
```

Sửa script thì chạy thêm `common.py`, `scan.py --selftest`, `build.py --selftest` và `cv.py --selftest`.

## Giấy phép

[MIT](LICENSE)
