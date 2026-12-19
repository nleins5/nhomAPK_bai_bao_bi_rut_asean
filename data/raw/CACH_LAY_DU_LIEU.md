# Hướng dẫn lấy dữ liệu thô (`data/raw/`)

Tài liệu này mô tả nguồn gốc, đường dẫn tải, kích thước và mã băm SHA-256 của 3 tệp dữ liệu thô dùng cho đồ án, phục vụ tái lập môi trường offline theo quy tắc mục 4.1 và mục 7 của đề bài.

> **Lưu ý:** Không sửa trực tiếp bất kỳ tệp nào trong `data/raw/` (kể cả mở bằng Excel rồi lưu lại). Cột `Author` trong `retraction_watch.csv` bị loại bỏ ngay khi nạp.

---

## 1. Danh sách 3 tệp trong `data/raw/`

| Tệp | Nguồn chính thức | Giấy phép | Kích thước (bytes) | Mã băm SHA-256 |
| :--- | :--- | :--- | ---: | :--- |
| `retraction_watch.csv` | `https://gitlab.com/crossref/retraction-watch-data/-/raw/main/retraction_watch.csv` | Dữ liệu mở Crossref (từ 9/2023, yêu cầu trích dẫn) | `68.995.695` | `9e63ffa897f3020e9e8181f870ec90431be7f75410ae2354d44204d8a0842b25` |
| `openalex_quoc_gia_nam.json` | `https://api.openalex.org/works?filter=publication_year:{nam}&group_by=authorships.countries&per_page=200` (`2010`–`2025`) | CC0 (Public Domain) | `457.566` | `bd5e10579f27d7d22666e5452411227f93e92c789d2be7c17735ad278fd103d0` |
| `worldbank_quoc_gia_trang.json` | `https://api.worldbank.org/v2/country?format=json&per_page=50&page={1..6}` | CC BY 4.0 | `209.942` | `d93eb093393004abb87815aa3bcc5cdc3e0c513b6d2af18481021ac4767f166a` |

---

## 2. Cách tải lại trên máy trắng

### A. Tải tệp `retraction_watch.csv`
Tải trực tiếp tệp CSV từ kho dữ liệu mở Crossref và đặt đúng vào `data/raw/retraction_watch.csv`:

```bash
curl -L -o data/raw/retraction_watch.csv https://gitlab.com/crossref/retraction-watch-data/-/raw/main/retraction_watch.csv
```

### B. Tạo bộ đệm JSON từ OpenAlex và World Bank
Chạy chương trình với tuỳ chọn `api.cho_phep_goi_mang: true` trong `cau_hinh.yaml` (chỉ cần ở lần tải đầu tiên để ghi bộ đệm vào `data/raw/openalex_quoc_gia_nam.json` và `data/raw/worldbank_quoc_gia_trang.json`), sau đó đặt lại `cho_phep_goi_mang: false` để các lần chạy tiếp theo hoàn toàn offline.

---

## 3. Lệnh kiểm tra mã băm SHA-256

Trên Windows PowerShell:

```powershell
Get-FileHash data\raw\retraction_watch.csv -Algorithm SHA256
Get-FileHash data\raw\openalex_quoc_gia_nam.json -Algorithm SHA256
Get-FileHash data\raw\worldbank_quoc_gia_trang.json -Algorithm SHA256
```

Trên macOS / Linux:

```bash
sha256sum data/raw/retraction_watch.csv data/raw/openalex_quoc_gia_nam.json data/raw/worldbank_quoc_gia_trang.json
```
