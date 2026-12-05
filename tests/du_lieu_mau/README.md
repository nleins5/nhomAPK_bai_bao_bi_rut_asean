# Dữ liệu mẫu kiểm thử (`tests/du_lieu_mau/`)

Toàn bộ tệp trong thư mục này đều là **dữ liệu tổng hợp giả lập (< 5 KB)**, không chứa tên tác giả thật (`Author = "N/A"`), mô phỏng đúng lược đồ cột và các khuyết tật thật của 3 nguồn dữ liệu để chạy `pytest -q` hoàn toàn offline không cần `data/`.

## 1. Các tệp mẫu

| Tệp | Mô phỏng nguồn | Đặc điểm cài sẵn |
| :--- | :--- | :--- |
| `retraction_watch_mau.csv` | Retraction Watch CSV (21 cột) | 11 dòng, có đủ cột `Author="N/A"`, cột rỗng thứ 21 do dấu phẩy cuối dòng, bản ghi trùng, `Expression of concern`, ngày đảo ngược, năm tương lai `2027`, chuỗi giữ chỗ `Unavailable`/`Unknown`/`"0"`, đa quốc gia `;`, tên nước lệch WB, lãnh thổ `Taiwan` không thuộc WB. |
| `openalex_mau.json` | OpenAlex `group_by=authorships.countries` | 5 năm (`2015, 2016, 2021, 2022, 2023`) với số tròn để tự tính tay tỷ lệ/10.000 công bố. |
| `worldbank_mau.json` | World Bank API phân trang (2 trang) | 12 bản ghi gồm 2 dòng tổng hợp (`region.id == "NA"`) phải loại bỏ, 10 nước ASEAN (có khoảng trắng thừa sau `"East Asia & Pacific "` ở `BN`), và cố tình không có `TW` để kiểm thử ghi nhật ký khoá không khớp. |

## 2. Đáp án tính tay cho kiểm thử bất biến (`test_thong_ke_lam_sach_bat_bien`)

Kiểm tra từng dòng trên 11 dòng của `retraction_watch_mau.csv` (sau khi `NapRetractionWatch` bỏ cột `Author` và `Unnamed: 20`):

| Record ID | Tình huống cài sẵn | Số phận sau `lam_sach` | `gia_tri_thieu` | `ban_ghi_trung` | `kieu_sai` | `danh_muc_chuan_hoa` |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: |
| `1001` | VN, kỳ 1, bình thường | Giữ (1 dòng: `VN`, `k=1`) | 0 | 0 | 0 | 1 (`Vietnam`) |
| `1002` | `Vietnam;Malaysia`, kỳ 2 | Giữ (2 dòng: `VN`, `MY`, `k=2`) | 0 | 0 | 0 | 1 (`Vietnam`) |
| `1003` | `Thailand;Laos;Brunei (...)`, 4 ô giữ chỗ, 2 PubMedID `"0"` | Giữ (3 dòng: `TH`, `LA`, `BN`, `k=3`) | 4 | 0 | 2 | 2 (`Laos`, `Brunei (...)`) |
| `1004` | `Singapore`, kỳ 1, khớp thẳng WB | Giữ (1 dòng: `SG`, `k=1`) | 0 | 0 | 0 | 0 |
| `1005` | `Indonesia;Myanmar (formerly Burma)`, kỳ 2 | Giữ (2 dòng: `ID`, `MM`, `k=2`) | 0 | 0 | 0 | 1 (`Myanmar (...)`) |
| `1006` | Trùng chặt `(Title, Journal, OriginalPaperDate)` & DOI với `1001` | **Loại (trùng)** | 0 | 1 | 0 | 1 (`Vietnam`) |
| `1007` | `Expression of concern` cho `1002` | **Loại (không phải `Retraction`)** | 0 | 0 | 0 | 1 (`Vietnam`) |
| `1008` | `RetractionDate < OriginalPaperDate` (2020 < 2021) | **Loại (lỗi ngày đảo ngược)** | 0 | 0 | 1 | 0 |
| `1009` | `RetractionDate` năm `2027` (ngoài 2010–2025) | **Loại (ngoài khung năm)** | 0 | 0 | 0 | 1 (`Vietnam`) |
| `1010` | `Country="Unknown"`, `OriginalPaperDOI=""`, `OriginalPaperPubMedID="0"` | **Loại (`iso2=None`)** | 2 | 0 | 1 | 1 (`Unknown`) |
| `1011` | `Country="Taiwan"` (`TW` không có trong WB) | Giữ (1 dòng: `TW`, `k=1`) | 0 | 0 | 0 | 1 (`Taiwan`) |
| **Tổng** | **11 dòng thô → 6 bài hợp lệ → 10 dòng nổ quốc gia** | **10 dòng sạch** | **6** | **1** | **4** | **10** |

### Đáp án kiểm chứng nhanh cho `DemNguyen` và `DemPhanSo` trên 10 dòng sạch

- Tổng trọng số `DemNguyen` = `10.0` (mỗi dòng `1.0`).
- Tổng trọng số `DemPhanSo` = `1/1 + 2*(1/2) + 3*(1/3) + 1/1 + 2*(1/2) + 1/1` = **`6.0`** (đúng bằng đúng 6 bài rút duy nhất!).
- Việt Nam (`VN`): `DemNguyen = 2.0` (`1.0` kỳ 1 + `1.0` kỳ 2), `DemPhanSo = 1.5` (`1.0` kỳ 1 + `0.5` kỳ 2).
- Tỷ lệ Việt Nam (đếm nguyên): kỳ 1 = `1 / 5.000 * 10.000 = 2,00` bài/10k; kỳ 2 = `1 / 10.000 * 10.000 = 1,00` bài/10k.
