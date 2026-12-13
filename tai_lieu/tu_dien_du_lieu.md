# Từ điển dữ liệu (`tu_dien_du_lieu.md`)

Tài liệu mô tả đầy đủ ý nghĩa, kiểu dữ liệu, đơn vị đo và miền giá trị thực đo của từng cột trên 3 nguồn dữ liệu thô, bảng dữ liệu sạch đã hợp nhất (`data/processed/bai_rut_asean_sach.csv`), và các bảng kết quả đầu ra (`ket_qua/bang/*.csv`).

---

## 1. Nguồn A — Retraction Watch CSV (`data/raw/retraction_watch.csv`)

- **Quy mô thực đo (bản chốt):** `74.070` dòng × `21` cột (`68.335.726` bytes; SHA-256: `6db839a1b0a8b213253ddff086a89f7a2f92189aa2c0ad8595599ed30c8a656a`). Sau khi `NapRetractionWatch` xoá cột `Author` và cột rỗng thứ 21, bảng thô còn **`74.070` dòng × `19` cột** kiểu `str`.
- **Quy tắc bảo mật (mục 3.11):** Cột `Author` chứa tên cá nhân được **loại bỏ ngay khi nạp** trong `NapRetractionWatch`. Cột thứ 21 `Unnamed: 20` (rỗng 100% do thừa dấu phẩy cuối dòng) cũng bị loại bỏ ngay khi nạp.

| STT | Tên cột gốc | Trạng thái sử dụng | Kiểu thô → Kiểu xử lý | Đơn vị | Ý nghĩa | Miền giá trị & tình trạng thực đo (74.070 dòng) |
| :-: | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `Record ID` | Giữ (khoá bài rút) | `str` → `int64` | Định danh (không đơn vị) | Mã định danh duy nhất của từng bản ghi thông báo trong CSDL Retraction Watch | Số nguyên dương `1` – `75.298`; 0 ô trống |
| 2 | `Title` | Giữ (khử trùng) | `str` → `str` | Văn bản | Tiêu đề bài báo khoa học bị rút / đính chính | Chuỗi văn bản khác rỗng; 0 ô trống |
| 3 | `Subject` | Giữ (tham khảo lĩnh vực) | `str` → `str` | Danh mục nối `;` | Lĩnh vực khoa học của bài báo theo phân loại Retraction Watch | Chuỗi mã nhóm + ngành nối bằng `;`, ví dụ `(PHY) Physics;(B/T) Technology;`; 0 ô trống |
| 4 | `Institution` | Giữ (chuẩn hoá thiếu) | `str` → `str / NA` | Văn bản nối `;` | Danh sách cơ quan công tác của các tác giả | 1 ô trống + 393 `"Unavailable"` + 408 `"Unknown"` = 802 ô thiếu/giữ chỗ |
| 5 | `Journal` | Giữ (khử trùng) | `str` → `str` | Văn bản | Tên tạp chí hoặc kỷ yếu hội thảo đăng bài gốc | Chuỗi văn bản khác rỗng; 0 ô trống |
| 6 | `Publisher` | Giữ (tham khảo) | `str` → `str` | Văn bản | Tên nhà xuất bản tạp chí | Chuỗi văn bản khác rỗng (Elsevier, Springer, Hindawi, IEEE...); 0 ô trống |
| 7 | `Country` | **Cột chính** (tách & chuẩn hoá ISO-2) | `str` → tách thành `quoc_gia_goc`, `iso2` | Tên quốc gia nối `;` | Quốc gia của các cơ quan tác giả liên kết với bài báo | 185 tên khác nhau; 12.187 dòng đa quốc gia nối bằng `;`; 919 dòng thuần `"Unknown"` (962 lượt token `"Unknown"`), 2 dòng lỗi `"U"` (`Record ID` `36123`, `35945`); 40/185 tên không khớp trực tiếp World Bank |
| 8 | `Author` | **LOẠI NGAY KHI NẠP** | Không lưu | Họ tên cá nhân | Danh sách tên tác giả bài báo | Chứa dữ liệu định danh cá nhân — cấm sử dụng và lưu trung gian theo mục 3.11 |
| 9 | `URLS` | Loại sau khi nạp | `str` | URL | Đường dẫn bài viết về vụ rút bài trên blog Retraction Watch | 33.550 ô trống; không phục vụ câu hỏi phân tích |
| 10 | `ArticleType` | Giữ (tham khảo) | `str` → `str` | Danh mục nối `;` | Loại hình ấn phẩm (Research Article, Review Article, Conference Abstract/Paper...) | Chuỗi nối bằng `;`; 0 ô trống |
| 11 | `RetractionDate` | **Cột chính** | `str` → `datetime64[ns]` (`ngay_rut`) | Ngày dương lịch (định dạng thô `%m/%d/%Y %H:%M`) | Ngày phát hành thông báo rút bài | 74.070/74.070 khớp `%m/%d/%Y %H:%M`; miền thô `1756-06-24` đến `2027-08-27` (1 dòng tương lai `Record ID 74922`, 2.752 dòng sau 2025, 1 dòng `< OriginalPaperDate` là `Record ID 73705`) |
| 12 | `RetractionDOI` | Giữ (chuẩn hoá thiếu) | `str` → `str / NA` | Mã DOI | Digital Object Identifier của thông báo rút bài | 479 ô trống + 4.193 `"Unavailable"` = 4.672 ô thiếu |
| 13 | `RetractionPubMedID` | Giữ (chuẩn hoá `"0"` → `NA`) | `str` → `str / NA` | Mã PubMed | Mã định danh PubMed của thông báo rút bài | 5.134 ô trống + 35.247 ghi chuỗi `"0"` không hợp lệ |
| 14 | `OriginalPaperDate` | **Cột chính** (tính độ trễ) | `str` → `datetime64[ns]` (`ngay_dang`) | Ngày dương lịch (định dạng thô `%m/%d/%Y %H:%M`) | Ngày xuất bản ban đầu của bài báo gốc | 74.070/74.070 khớp `%m/%d/%Y %H:%M`; miền thô `1753-01-01` đến `2026-11-01` |
| 15 | `OriginalPaperDOI` | Giữ (hỗ trợ khử trùng) | `str` → `str / NA` | Mã DOI | Digital Object Identifier của bài báo gốc | 2.522 ô trống + 3.430 `"Unavailable"` = 5.952 ô thiếu; 5.629 dòng dùng chung DOI (2.527 nhóm cùng tiêu đề + 24 nhóm kỷ yếu khác tiêu đề gồm 469 dòng) |
| 16 | `OriginalPaperPubMedID` | Giữ (chuẩn hoá `"0"` → `NA`) | `str` → `str / NA` | Mã PubMed | Mã định danh PubMed của bài báo gốc | 5.118 ô trống + 34.246 ghi chuỗi `"0"` không hợp lệ |
| 17 | `RetractionNature` | **Cột lọc chính** | `str` → `str` | Danh mục phân loại | Bản chất thông báo trong Retraction Watch | Đúng 4 giá trị: `Retraction` (68.607), `Expression of concern` (3.740), `Correction` (1.559), `Reinstatement` (164); chỉ giữ `Retraction` |
| 18 | `Reason` | **Cột chính** (tách & gom 7 nhóm) | `str` → tách & gom vào `nhom_ly_do` | Danh mục nối `;` | Các lý do dẫn tới việc rút bài do Retraction Watch gắn nhãn | Đúng 112 nhãn khác nhau, 100% dòng có dấu `;` thừa ở cuối; 0 ô trống; một bài có thể gắn nhiều nhãn |
| 19 | `Paywalled` | Giữ (chuẩn hoá thiếu) | `str` → `str / NA` | Nhị phân (`Yes` / `No` / `NA`) | Bài báo / thông báo rút có nằm sau tường thu phí hay không | `No` (72.197), `Yes` (1.646), `Unknown` (227 → chuẩn hoá thành `NA`) |
| 20 | `Notes` | Loại sau khi nạp | `str` | Văn bản tự do | Ghi chú bổ sung của biên tập viên Retraction Watch | 52.733 ô trống; không phục vụ câu hỏi phân tích |
| 21 | `Unnamed: 20` (tên thô `""`) | **LOẠI NGAY KHI NẠP** | Không lưu | Không có | Cột rỗng phát sinh do tệp CSV gốc thừa một dấu phẩy `,` cuối mọi dòng | 74.070/74.070 ô rỗng (100% trống) |

---

## 2. Nguồn B — OpenAlex REST API (`data/raw/openalex_quoc_gia_nam.json`)

Bảng phẳng sinh ra bởi `NapOpenAlex.nap()` từ cấu trúc JSON lồng `{ "<nam>": {"meta": ..., "group_by": [...]} }` (endpoint `https://api.openalex.org/works?filter=publication_year:{nam}&group_by=authorships.countries&per_page=200`).

| Tên cột | Kiểu dữ liệu | Đơn vị | Ý nghĩa | Miền giá trị |
| :--- | :--- | :--- | :--- | :--- |
| `iso2` | `str` | Mã ISO 3166-1 alpha-2 | Mã quốc gia 2 chữ cái in hoa trích từ URL `https://openalex.org/countries/{ISO2}` | Chuỗi 2 ký tự viết hoa (`VN`, `MY`, `SG`, `ID`, `TH`, `PH`, `KH`, `LA`, `MM`, `BN`, `US`, `CN`, `TW`...); kết hợp với `nam` tạo khoá chính duy nhất |
| `nam` | `int64` | Năm dương lịch | Năm xuất bản công bố khoa học truy vấn từ tham số `publication_year` | Số nguyên từ `2010` đến `2025` (16 năm) |
| `tong_cong_bo` | `int64` | Số bài báo (công bố) | Tổng số ấn phẩm được OpenAlex lập chỉ mục có ít nhất một tác giả liên kết với quốc gia `iso2` trong năm `nam` (cách đếm nguyên của OpenAlex) | Số nguyên không âm (`>= 0`); làm mẫu số chuẩn hoá tỷ lệ trên 10.000 công bố |

---

## 3. Nguồn C — World Bank REST API (`data/raw/worldbank_quoc_gia_trang.json`)

Bảng phẳng sinh ra bởi `NapWorldBank.nap()` từ 6 trang JSON phân trang (`per_page=50`, tổng `296` bản ghi), sau khi loại bỏ `79` bản ghi tổng hợp khu vực (`region.id == "NA"`) và cắt khoảng trắng thừa ở cuối chuỗi.

| Tên cột | Kiểu dữ liệu | Đơn vị | Ý nghĩa | Miền giá trị |
| :--- | :--- | :--- | :--- | :--- |
| `iso2` | `str` | Mã ISO 3166-1 alpha-2 | Mã nền kinh tế 2 chữ cái viết hoa (`iso2Code`) dùng làm khoá chính duy nhất | 217 mã duy nhất (gồm đủ 10 nước ASEAN: `BN`, `ID`, `KH`, `LA`, `MM`, `MY`, `PH`, `SG`, `TH`, `VN`) |
| `ten_wb` | `str` | Tên tiếng Anh chuẩn WB | Tên chính thức của nền kinh tế theo World Bank (`name`) | 217 tên chuẩn (vd. `Viet Nam`, `Brunei Darussalam`, `Lao PDR`, `Myanmar`, `Turkiye`) |
| `khu_vuc` | `str` | Danh mục khu vực địa lý | Khu vực địa lý World Bank (`region.value.strip()`) | Đúng 7 khu vực: `East Asia & Pacific`, `Europe & Central Asia`, `Latin America & Caribbean`, `Middle East, North Africa, Afghanistan & Pakistan`, `North America`, `South Asia`, `Sub-Saharan Africa` (không còn `Aggregates`) |
| `nhom_thu_nhap` | `str` | Danh mục phân tầng thu nhập | Phân loại nhóm thu nhập theo GNI/người của World Bank (`incomeLevel.value.strip()`) | 4 mức: `High income`, `Upper middle income`, `Lower middle income`, `Low income` (trong ASEAN: `BN`, `SG` thuộc `High income`; `ID`, `MY`, `PH`, `TH`, `VN` thuộc `Upper middle income`; `KH`, `LA`, `MM` thuộc `Lower middle income`) |

---

## 4. Bảng sạch đã hợp nhất (`data/processed/bai_rut_asean_sach.csv`)

Mỗi dòng đại diện cho **1 cặp (bài báo bị rút hợp lệ × 1 mã quốc gia `iso2` hợp lệ)** trong giai đoạn 2010–2025. Trên bộ dữ liệu thật, `BoLamSach.lam_sach()` trả về đúng **`77.129` dòng × `28` cột** (`bai_nuoc`), và sau hai phép `left merge` của `BoGhepNguon.ghep()` vẫn giữ nguyên đúng **`77.129` dòng × `33` cột** (trong đó có `2.081` dòng thuộc 10 nước ASEAN). Bảng giữ lại 17 cột cần thiết từ Nguồn A và bổ sung các cột dẫn xuất & cột ghép sau:

| Tên cột dẫn xuất / ghép | Nguồn tạo | Kiểu dữ liệu | Đơn vị | Ý nghĩa | Miền giá trị |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `ngay_rut` | `BoLamSach` (từ `RetractionDate`) | `datetime64[ns]` | Ngày dương lịch | Ngày phát hành thông báo rút bài đã chuẩn hoá | `2010-01-01` đến `2025-12-31`, luôn `>= ngay_dang` |
| `ngay_dang` | `BoLamSach` (từ `OriginalPaperDate`) | `datetime64[ns]` | Ngày dương lịch | Ngày xuất bản bài báo gốc đã chuẩn hoá | `<= ngay_rut` |
| `nam_rut` | `BoLamSach` (`ngay_rut.dt.year`) | `int64` | Năm dương lịch | Năm rút bài, dùng làm một nửa khoá ghép với OpenAlex | Số nguyên `[2010, 2025]` |
| `nam_dang` | `BoLamSach` (`ngay_dang.dt.year`) | `int64` | Năm dương lịch | Năm xuất bản bài gốc | Số nguyên `<= nam_rut` |
| `ky` | `BoLamSach` (theo `cau_hinh.yaml`) | `str` | Giai đoạn 8 năm | Phân kỳ so sánh hai giai đoạn | Đúng 2 giá trị: `"2010-2017"` hoặc `"2018-2025"` |
| `do_tre_ngay` | `BoLamSach` (`ngay_rut - ngay_dang`) | `int64` | Ngày | Số ngày từ lúc xuất bản đến lúc rút | Số nguyên không âm (`>= 0`) |
| `do_tre_thang` | `BoLamSach` (`do_tre_ngay / 30.4375`) | `float64` | Tháng | Độ trễ rút bài quy đổi sang tháng (trung bình 30,4375 ngày/tháng) | Số thực không âm (`>= 0.0`) |
| `quoc_gia_goc` | `BoLamSach` (tách `Country`) | `str` | Tên quốc gia | Tên quốc gia nguyên gốc (sau khi tách `;`) của dòng hiện tại | Chuỗi tên quốc gia hợp lệ từ RW |
| `iso2` | `BoLamSach` (tra WB + `anh_xa_quoc_gia`) | `str` | Mã ISO-2 | Mã quốc gia chuẩn 2 ký tự dùng để ghép và nhóm | 2 ký tự hoa (`VN`, `MY`, ..., `TW`...) |
| `so_quoc_gia_bai` | `BoLamSach` | `int64` | Quốc gia / bài | Số quốc gia hợp lệ **khác nhau** (`k`) của bài báo đó, dùng cho `DemPhanSo` (`1/k`) | Số nguyên dương (`>= 1`) |
| `nhom_ly_do` | `BoLamSach` (tra `anh_xa_ly_do`) | `str` | Danh mục nối `;` | Tập các nhóm lý do duy nhất của bài báo (1–7 nhóm) | Tổ hợp từ 7 mã nhóm: `paper_mill_va_ai`, `thao_tung_phan_bien`, `gian_lan_du_lieu_hinh_anh`, `dao_van_va_trung_lap`, `vi_pham_dao_duc_tac_quyen`, `sai_sot_khoa_hoc_va_nha_xuat_ban`, `thu_tuc_khong_ro` |
| `tong_cong_bo` | `BoGhepNguon` (từ Nguồn B) | `float64 / Int64` | Công bố / năm | Tổng công bố của nước `iso2` trong năm `nam_rut` (lặp lại trên các bài cùng nước–năm; phải khử trùng `(iso2, nam_rut)` trước khi cộng theo kỳ) | Số nguyên `>= 0` hoặc `NA` nếu khoá `(iso2, nam_rut)` không có trong OpenAlex |
| `ten_wb` | `BoGhepNguon` (từ Nguồn C) | `str / NA` | Tên chuẩn WB | Tên nền kinh tế theo World Bank | Chuỗi hoặc `NA` (với 5 lãnh thổ ngoài WB: `TW`, `GF`, `RE`, `AI`, `CK`) |
| `khu_vuc` | `BoGhepNguon` (từ Nguồn C) | `str / NA` | Khu vực địa lý | Khu vực World Bank | 7 khu vực hoặc `NA` |
| `nhom_thu_nhap` | `BoGhepNguon` (từ Nguồn C) | `str / NA` | Mức thu nhập | Phân tầng thu nhập World Bank | 4 mức thu nhập hoặc `NA` |
| `la_asean` | `BoGhepNguon` | `bool` | Nhị phân (`True`/`False`) | Đánh dấu bản ghi thuộc 10 quốc gia ASEAN trong `cau_hinh.yaml` | `True` (10 nước ASEAN) hoặc `False` |

---

## 5. Các bảng kết quả đầu ra (`ket_qua/bang/*.csv`)

Bảy bảng do `chay.py` ghi ra (tên tệp lấy từ mục `bang_phan_tich` trong `cau_hinh.yaml`), mã hoá `utf-8-sig`. Quy ước chung: `ky = 1` là 2010–2017, `ky = 2` là 2018–2025; `dem_nguyen` là số bài (mỗi nước trên bài được tính 1), `dem_phan_so` là số bài quy đổi (mỗi nước trên bài có `k` nước được tính `1/k`); `tong_cong_bo` là tổng công bố OpenAlex (bài); `ty_le_*` là bài rút trên 10.000 công bố; `so_cap` là số cặp nước–năm trong nhóm, `so_cap_co_mau` là số cặp có mẫu số OpenAlex.

| Tệp CSV | Một dòng là | Số dòng | Các cột kèm đơn vị |
| :--- | :--- | :-: | :--- |
| `b1_xep_hang_asean.csv` | 1 nước ASEAN × 1 kỳ | 20 | `iso2`, `ky`, `dem_nguyen` (bài), `dem_phan_so` (bài quy đổi), `tong_cong_bo` (bài), `so_cap`, `so_cap_co_mau` (cặp), `ty_le_dem_nguyen`, `ty_le_dem_phan_so` (bài/10.000 công bố), `hang_dem_nguyen`, `hang_dem_phan_so` (hạng `1`–`10`, 1 = tỷ lệ cao nhất) |
| `b2_thay_doi_giua_ky.csv` | 1 nước ASEAN | 10 | `iso2`, `he_so_dem_nguyen`, `he_so_dem_phan_so` (lần = tỷ lệ kỳ 2 / tỷ lệ kỳ 1; trống khi tỷ lệ kỳ 1 bằng 0, ví dụ Brunei, Lào) |
| `b3_chuan_nhom_thu_nhap.csv` | 1 nhóm thu nhập World Bank × 1 kỳ | 8 | `nhom_thu_nhap` (4 mức), `ky`, `dem_nguyen`, `dem_phan_so`, `tong_cong_bo`, `so_cap`, `so_cap_co_mau`, `ty_le_dem_nguyen`, `ty_le_dem_phan_so`. Tỷ lệ tính trên các cặp nước–năm có mẫu số; số cặp bị bỏ ghi trong `nhat_ky.log` |
| `b4_co_cau_ly_do.csv` | 1 nhóm lý do thực chất × 1 kỳ (ASEAN) | 12 | `ky`, `nhom_ly_do` (6 nhóm, không gồm `thu_tuc_khong_ro`), `so_bai` (bài, mỗi bài đếm 1 lần trong mỗi nhóm), `ty_trong` (% số bài có ít nhất một lý do thực chất; một bài có thể thuộc nhiều nhóm nên tổng có thể > 100) |
| `b5_do_tre.csv` | 1 nước ASEAN × 1 kỳ có bài rút | 18 | `iso2`, `ky`, `so_bai` (bài), `trung_vi_thang`, `q1_thang`, `q3_thang`, `iqr_thang` (tháng từ lúc đăng đến lúc rút) |
| `b6_asean_theo_nam.csv` | 1 năm rút, gộp 10 nước ASEAN | 16 | `nam_rut` (`2010`–`2025`), `dem_nguyen`, `dem_phan_so`, `tong_cong_bo`, `so_cap`, `so_cap_co_mau`, `ty_le_dem_nguyen`, `ty_le_dem_phan_so` |
| `b7_viet_nam_theo_nam.csv` | 1 năm rút, riêng Việt Nam | 16 | Cùng các cột như `b6` |
