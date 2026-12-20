# Hướng dẫn lấy dữ liệu thô (`data/raw/`)

Thư mục `data/raw/` là **chỉ đọc** (không bao giờ sửa tệp thô bằng tay hay bằng Excel) và được loại khỏi Git qua `.gitignore` để giữ kho GitHub dưới 50 MB (quy tắc 4.1 của đề bài). Khi chạy offline (`python chay.py --giai-doan tat-ca`), chương trình đọc trực tiếp từ 3 tệp dưới đây.

## 1. Bảng thông tin 3 nguồn dữ liệu

| Tệp trong `data/raw/` | Nguồn chính thức | Giấy phép | Kích thước tham chiếu | Mã băm SHA-256 (bản chốt của nhóm) |
| :--- | :--- | :--- | :--- | :--- |
| `retraction_watch.csv` | Crossref / Retraction Watch (`https://gitlab.com/crossref/retraction-watch-data`) | Dữ liệu mở Crossref (từ 9/2023; yêu cầu trích dẫn nguồn) | `68.995.695` bytes (~65,80 MiB / 69,00 MB; 74.766 dòng × 21 cột) | `9e63ffa897f3020e9e8181f870ec90431be7f75410ae2354d44204d8a0842b25` |
| `openalex_quoc_gia_nam.json` | OpenAlex REST API (`https://api.openalex.org/works?filter=publication_year:{NAM}&group_by=authorships.countries&per_page=200`) | CC0 1.0 (Public Domain) | `457.566` bytes (16 năm 2010–2025; mỗi năm 200 nước có nhiều công bố nhất, xem ghi chú mục 3) | `bd5e10579f27d7d22666e5452411227f93e92c789d2be7c17735ad278fd103d0` |
| `worldbank_quoc_gia_trang.json` | World Bank REST API (`https://api.worldbank.org/v2/country?format=json&per_page=50&page={1..6}`) | CC BY 4.0 | `209.942` bytes (6 trang, 296 bản ghi → 217 nền kinh tế) | `d93eb093393004abb87815aa3bcc5cdc3e0c513b6d2af18481021ac4767f166a` |

**Thời điểm chốt:** cả ba tệp (`retraction_watch.csv`, `openalex_quoc_gia_nam.json`, `worldbank_quoc_gia_trang.json`) được tải chốt ngày **17/12/2026** (ngày rút muộn nhất trong `retraction_watch.csv` là `2026-12-07`). Tải lại vào ngày khác sẽ cho tệp khác và mã SHA-256 khác.

## 2. Cách tải và kiểm chứng từng nguồn

### Nguồn A — Retraction Watch CSV

1. Tải tệp `retraction_watch.csv` từ kho GitLab chính thức của Crossref:
   `https://gitlab.com/crossref/retraction-watch-data/-/raw/main/retraction_watch.csv`
2. Lưu vào đúng đường dẫn `data/raw/retraction_watch.csv` (không mở và lưu lại bằng Excel vì sẽ làm hỏng mã hoá UTF-8 và định dạng ngày).
3. Kiểm tra toàn vẹn bằng SHA-256:
   - macOS / Linux: `shasum -a 256 data/raw/retraction_watch.csv`
   - Windows (PowerShell): `Get-FileHash data/raw/retraction_watch.csv -Algorithm SHA256`
4. Lưu ý bảo mật/đạo đức (mục 3.11): tệp gốc có cột `Author`, nhưng lớp `NapRetractionWatch` loại bỏ ngay cột này khi nạp để không lưu hay xử lý thông tin định danh cá nhân.

### Nguồn B — OpenAlex REST API (tổng số công bố theo quốc gia × năm)

- API công khai, không cần khoá bắt buộc (nên đặt biến môi trường `OPENALEX_MAILTO=<email>` để vào polite pool).
- Khi chạy lần đầu có mạng với `api.cho_phep_goi_mang: true` trong `cau_hinh.yaml` (hoặc truyền cờ tải đệm khi nhóm cài xong `BoDemAPI`), `NapOpenAlex` gọi tuần tự từng năm từ `2010` đến `2025` với độ trễ lịch sự `0.25s` và lưu JSON gộp vào `data/raw/openalex_quoc_gia_nam.json`.
- Lần chạy sau đặt lại `api.cho_phep_goi_mang: false` để chạy hoàn toàn offline.

### Nguồn C — World Bank REST API (khu vực & nhóm thu nhập)

- API phân trang thật: `per_page=50`, tổng `296` bản ghi chia làm `6` trang (`page=1..6`).
- `NapWorldBank` gọi qua `BoDemAPI` đủ 6 trang, lưu mảng JSON 6 phần tử `[[meta_p1, rows_p1], ...]` vào `data/raw/worldbank_quoc_gia_trang.json`, sau đó lọc bỏ 79 bản ghi tổng hợp (`region.id == "NA"`) để giữ đúng 217 nền kinh tế.

## 3. Lưu ý khi đóng gói bài nộp (mục 7)

Tổng dung lượng cả 3 tệp trong `data/raw/` vào khoảng **~69 MB** (< 200 MB), nên khi nén nộp `MTH10605_24KDL_NhomAPK.zip` có thể đóng gói kèm trực tiếp thư mục `data/raw/` (trong khi kho GitHub vẫn loại `data/` qua `.gitignore`). Trước khi nộp, cập nhật đầy đủ mã SHA-256 của cả 3 tệp vào bảng mục 1.


## 3. Ghi chú giới hạn của tệp đệm OpenAlex

Truy vấn `group_by=authorships.countries&per_page=200` trả về 200 nhóm quốc gia mỗi năm (trường `meta.groups_count = 200`), nên các nền kinh tế có rất ít công bố không có trong tệp đệm. Khi ghép, 7 cặp nước–năm trong các nhóm thu nhập World Bank thiếu mẫu số (Aruba, Belize, Comoros, Eritrea, St. Vincent & the Grenadines) và được bỏ khi tính chuẩn nhóm thu nhập (số cặp bị bỏ ghi trong `ket_qua/nhat_ky.log`). Cả 10 nước ASEAN đều có đủ mẫu số 16 năm.

Kiểm tra toàn vẹn cả 3 tệp:

```bash
shasum -a 256 data/raw/retraction_watch.csv data/raw/openalex_quoc_gia_nam.json data/raw/worldbank_quoc_gia_trang.json
```
