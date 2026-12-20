# Tỷ lệ và cơ cấu bài báo khoa học bị rút của Việt Nam trong khối ASEAN (2010-2025)

Đồ án cuối kỳ học phần **MTH10605 — Python cho Khoa học Dữ liệu** (Khoa Toán – Tin học, Trường Đại học Khoa học Tự nhiên, ĐHQG-HCM).
Lớp: `24KDL` · Nhóm: `APK` · Hướng **3.6 — Thư mục công bố khoa học qua REST API**.

## Câu hỏi phân tích

Trong giai đoạn 2010–2025, số bài báo bị rút trên **10.000 công bố** của 10 nước ASEAN thay đổi bao nhiêu lần giữa kỳ 2010–2017 và 2018–2025, Việt Nam đứng thứ mấy theo hai cách đếm (**đếm nguyên** và **đếm phân số**), và nhóm lý do rút nào tăng tỷ trọng nhanh nhất?

Kết quả đầu ra gồm bảng so sánh 10 nước ASEAN đặt cạnh mức trung bình theo nhóm thu nhập (World Bank), độ trễ trung vị từ lúc xuất bản đến lúc rút, và cơ cấu nhóm lý do rút bài giữa hai kỳ. Phạm vi chỉ gồm **thống kê mô tả** (không huấn luyện mô hình dự báo, không kiểm định giả thuyết).

## Nguồn dữ liệu

Chương trình hợp nhất **3 nguồn dữ liệu mở độc lập** có lược đồ cột khác nhau qua khoá mã quốc gia chuẩn ISO 3166-1 alpha-2 (`iso2`) và năm rút bài (`nam_rut`):

| Nguồn | Đường dẫn chính thức | Tệp lưu đệm trong `data/raw/` | Giấy phép | Quy mô thực đo |
| :--- | :--- | :--- | :--- | :--- |
| **A. Retraction Watch (Crossref)** | `https://gitlab.com/crossref/retraction-watch-data` | `data/raw/retraction_watch.csv` | Dữ liệu mở Crossref (từ 9/2023, yêu cầu trích dẫn) | 69,00 MB (`68.995.695` bytes), 74.766 dòng × 21 cột |
| **B. OpenAlex REST API** | `https://api.openalex.org/works` (`group_by=authorships.countries`) | `data/raw/openalex_quoc_gia_nam.json` | CC0 (Public Domain) | 16 năm (2010–2025), tổng công bố theo quốc gia × năm |
| **C. World Bank REST API** | `https://api.worldbank.org/v2/country` (`per_page=50`, 6 trang) | `data/raw/worldbank_quoc_gia_trang.json` | CC BY 4.0 | 296 bản ghi (6 trang phân trang) → 217 nền kinh tế |

Thời điểm chốt dữ liệu: cả ba tệp (Retraction Watch CSV, OpenAlex JSON và World Bank JSON) được tải chốt ngày **17/12/2026** (ngày rút muộn nhất trong Retraction Watch là `2026-12-07`). Các thông báo rút công bố hoặc cập nhật sau ngày 17/12/2026 chưa có trong phân tích.

Xem hướng dẫn tải chi tiết và mã băm SHA-256 kiểm chứng tại [data/raw/CACH_LAY_DU_LIEU.md](data/raw/CACH_LAY_DU_LIEU.md). Cột `Author` chứa tên cá nhân bị loại bỏ ngay khi nạp theo quy định bảo vệ thông tin định danh cá nhân (mục 3.11 của đề bài).

## Cách chạy

### 1. Chuẩn bị môi trường ảo và cài phụ thuộc

```bash
python3 -m venv .venv
source .venv/bin/activate        # Trên Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Đặt dữ liệu thô vào `data/raw/`

Thực hiện theo hướng dẫn tại `data/raw/CACH_LAY_DU_LIEU.md` để đặt đúng 3 tệp gốc/đệm vào `data/raw/` (nếu máy trắng chưa có tệp, giai đoạn `nap` của `chay.py` sẽ tự động gọi `tai_du_lieu.py` để tải đúng bản chốt ngày 17/12/2026 từ Google Drive và đối chiếu SHA-256; khi đã có sẵn tệp thì bỏ qua, chạy hoàn toàn offline):
- `data/raw/retraction_watch.csv`
- `data/raw/openalex_quoc_gia_nam.json`
- `data/raw/worldbank_quoc_gia_trang.json`

### 3. Chạy kiểm thử đơn vị (không cần mạng, không cần tệp trong `data/`)

```bash
pytest -q
```

### 4. Chạy chương trình chính (từng giai đoạn hoặc toàn bộ)

```bash
python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml

# Hoặc chạy riêng từng giai đoạn:
python chay.py --giai-doan nap
python chay.py --giai-doan lam-sach
python chay.py --giai-doan phan-tich
python chay.py --giai-doan bieu-do
```

Kết quả đầu ra nằm trong `ket_qua/` (`tom_tat.json`, `nhat_ky.log`, `bang/*.csv`, `hinh/*.png`).

## Cấu trúc thư mục

```text
nhomAPK_bai_bao_bi_rut_asean/
|-- README.md
|-- PHAN_CONG.md
|-- requirements.txt
|-- cau_hinh.yaml
|-- chay.py
|-- .gitignore
|-- data/
|   |-- raw/                  # Du lieu goc, CHI DOC, khong bao gio sua
|   |   `-- CACH_LAY_DU_LIEU.md
|   |-- external/             # Bang tra cuu nguon ngoai (neu bo sung)
|   |-- interim/              # Du lieu trung gian sinh ra tu ma
|   `-- processed/            # Du lieu sach va da ghep dung cho phan tich
|-- src/
|   `-- rut_bai_asean/
|       |-- __init__.py       # Xuat dung 6 ham cong khai bat buoc
|       |-- cau_hinh.py       # Doc va kiem tra cau_hinh.yaml
|       |-- lop_co_so.py      # Lop truu tuong va he thong ngoai le rieng
|       |-- nap.py            # Cac lop nap du lieu va bo dem REST API
|       |-- tai_du_lieu.py    # Tai ban chot 3 nguon tu Drive (kiem SHA-256) hoac nguon goc
|       |-- lam_sach.py       # Lam sach 4 khuyet tat va ghep 3 nguon
|       |-- phan_tich.py      # Cach dem, tong hop va tra loi cau hoi
|       `-- bieu_do.py        # Ve 4 bieu do PNG (>= 150 dpi)
|-- tests/
|   |-- du_lieu_mau/          # Tep mau nho < 100 KB cho pytest
|   |-- conftest.py           # Du lieu gia lap dung chung cho test phan tich
|   |-- test_nap.py
|   |-- test_lam_sach.py
|   |-- test_phan_tich.py
|   |-- test_bieu_do.py
|   `-- test_chay.py
|-- pyproject.toml            # Chi khai bao duong dan src/ cho pytest
|-- notebooks/
|   `-- 1.0-khao-sat-ban-dau.ipynb
|-- ket_qua/
|   |-- hinh/                 # Bieu do PNG
|   |-- bang/                 # Bang CSV ket qua
|   |-- tom_tat.json          # So lieu tong hop theo muc 5.4
|   `-- nhat_ky.log           # Nhat ky chay bang logging
`-- tai_lieu/
    `-- tu_dien_du_lieu.md    # Tu dien du lieu day du cot, don vi, mien gia tri
```

## Danh sách lớp

| Tên lớp | Tệp chứa | Trách nhiệm trong một câu |
| :--- | :--- | :--- |
| `CauHinhDuAn` | `src/rut_bai_asean/cau_hinh.py` | Đọc, kiểm tra tính hợp lệ và cung cấp toàn bộ tham số cấu hình từ `cau_hinh.yaml`. |
| `DuLieuThuMucError` | `src/rut_bai_asean/lop_co_so.py` | Làm lớp ngoại lệ gốc của dự án (cùng các lớp con `CauHinhError`, `ThieuCotError`, `DuLieuRongError`, `LoiApiError`, `DuLieuKhongHopLeError`). |
| `NguonDuLieu` | `src/rut_bai_asean/lop_co_so.py` | Định nghĩa giao diện trừu tượng (`ABC`) thống nhất cho mọi bộ nạp nguồn dữ liệu. |
| `CachDem` | `src/rut_bai_asean/lop_co_so.py` | Định nghĩa giao diện trừu tượng (`ABC`) cho các chiến lược tính trọng số đếm quốc gia. |
| `BoDemAPI` | `src/rut_bai_asean/nap.py` | Gửi truy vấn REST API có phân trang, giới hạn tần suất và quản lý bộ đệm JSON cục bộ. |
| `NapRetractionWatch` | `src/rut_bai_asean/nap.py` | Nạp tệp CSV Retraction Watch, loại ngay cột định danh cá nhân `Author` và cột rỗng thừa. |
| `NapOpenAlex` | `src/rut_bai_asean/nap.py` | Nạp và làm phẳng tổng số công bố theo quốc gia × năm từ OpenAlex (qua `BoDemAPI`). |
| `NapWorldBank` | `src/rut_bai_asean/nap.py` | Nạp danh mục nền kinh tế phân trang từ World Bank (qua `BoDemAPI`) và lọc bỏ dòng tổng hợp khu vực. |
| `BoLamSach` | `src/rut_bai_asean/lam_sach.py` | Xử lý đồng bộ 4 nhóm khuyết tật dữ liệu trên bản sao bảng đầu vào và tính `thong_ke_lam_sach`. |
| `BoGhepNguon` | `src/rut_bai_asean/lam_sach.py` | Ghép bảng bài rút với OpenAlex và World Bank bằng `left merge` có kiểm `many_to_one` và ghi nhật ký khoá không khớp. |
| `DemNguyen` | `src/rut_bai_asean/phan_tich.py` | Cài đặt cách đếm nguyên (mỗi quốc gia trên bài báo nhận trọng số `1.0`). |
| `DemPhanSo` | `src/rut_bai_asean/phan_tich.py` | Cài đặt cách đếm phân số cấp quốc gia (mỗi quốc gia trên bài có `k` nước nhận trọng số `1/k`). |
| `PhanTichRutBai` | `src/rut_bai_asean/phan_tich.py` | Tính tỷ lệ trên 10.000 công bố theo cả hai cách đếm (`DemNguyen`, `DemPhanSo`), xếp hạng ASEAN, cơ cấu lý do và độ trễ rút bài. |
| `VeBieuDo` | `src/rut_bai_asean/bieu_do.py` | Nhận một `PhanTichRutBai` qua `__init__` (quan hệ chứa) và vẽ 4 biểu đồ PNG (≥ 150 dpi, trục từ 0, một trục tung) vào thư mục đích. |
| `QuyTrinhDoAn` | `chay.py` | Điều phối 4 giai đoạn chạy một chiều, ghi nhật ký bằng `logging` và xuất `ket_qua/tom_tat.json`. |

## Quyết định làm sạch dữ liệu

| Khuyết tật gặp phải | Cách xử lý | Lý do chọn cách đó |
| :--- | :--- | :--- |
| **Cột định danh cá nhân và cột trống thừa**: `Author` chứa họ tên cá nhân; cột thứ 21 `Unnamed: 20` rỗng toàn bộ 74.766 ô do thừa dấu phẩy cuối dòng. | Loại bỏ `Author` và `Unnamed: 20` ngay khi đọc CSV trong `NapRetractionWatch`. | Tuân thủ quy định không dùng dữ liệu định danh cá nhân (mục 3.11) và loại cột rác gây sai lệch đếm ô thiếu. |
| **Giá trị thiếu và chuỗi giữ chỗ**: 5.956 `OriginalPaperDOI` trống/`Unavailable`, 4.686 `RetractionDOI` trống/`Unavailable`, 803 `Institution` trống/`Unavailable`/`Unknown`, 922 dòng `Country="Unknown"`, 227 `Paywalled="Unknown"`; tổng **12.594 ô** (= `gia_tri_thieu`). | Chuẩn hoá các chuỗi giữ chỗ về `NaN`; giữ lại các bài thiếu DOI/Institution (không làm mất mẫu); loại các token `Country` không xác định (`Unknown`, `U`) khi gán `iso2` và ghi nhật ký. | Xoá toàn bộ dòng thiếu DOI sẽ loại gần 6.000 bài rút vẫn đủ thông tin về quốc gia, năm rút và lý do (nhiều khả năng thuộc tạp chí khu vực/hội thảo), gây sai lệch tỷ lệ theo nước. |
| **Bản ghi trùng và thông báo không phải rút chính thức**: 5.490 bản ghi `Expression of concern`/`Correction`/`Reinstatement`; 5.670 dòng trùng `OriginalPaperDOI` (gồm 469 dòng khác tiêu đề dùng chung DOI kỷ yếu). Phần lớn là cặp `Expression of concern` → `Retraction` nên đã bị loại ở bước lọc bản chất; sau bước lọc chỉ còn **21 dòng trùng thật** (20 trùng `(Title, Journal, OriginalPaperDate)` + 1 trùng DOI cùng tiêu đề, = `ban_ghi_trung`). | Lọc giữ `RetractionNature == "Retraction"` (theo Candal-Pedreira et al. 2022), sau đó khử trùng theo `(Title, Journal, OriginalPaperDate)` trước rồi mới kiểm `OriginalPaperDOI` khác rỗng khi cùng tiêu đề. | Khử trùng mù theo DOI sau khi lọc `Retraction` sẽ xoá nhầm 151 bài khác tiêu đề dùng chung DOI kỷ yếu (469 dòng trên tệp gốc); giữ `Expression of concern` sẽ đếm kép bài cập nhật lên `Retraction`. |
| **Kiểu dữ liệu ngày/số sai và lỗi logic thời gian**: 74.766 chuỗi ngày kiểu Mỹ `%m/%d/%Y %H:%M`; 34.643 `OriginalPaperPubMedID="0"` và 35.675 `RetractionPubMedID="0"`; 1 dòng `RetractionDate < OriginalPaperDate` (`Record ID 73705`); `kieu_sai` = 34.643 + 35.675 + 1 = **70.319**. | Chuyển chuỗi ngày sang `datetime64`, đổi PubMedID `"0"` thành `NaN`, lọc `RetractionDate >= OriginalPaperDate` và năm rút trong `[2010, 2025]`. | Giữ ngày đảo ngược tạo độ trễ âm vô nghĩa; giữ năm ngoài 2010–2025 làm lệch khung thời gian so sánh hai kỳ 8 năm. |
| **Danh mục chưa chuẩn hoá**: 12.388 dòng đa quốc gia nối bằng `;`; 40/186 tên nước không khớp trực tiếp World Bank (gồm `Vietnam`, `Brunei (Brunei Darussalam)`, `Myanmar (formerly Burma)`, `Laos`); 112 nhãn `Reason` nối bằng `;` kèm dấu `;` cuối dòng; **12.310 lượt** tên nước được đổi qua bảng ánh xạ (= `danh_muc_chuan_hoa`). | Tách chuỗi bằng biểu thức chính quy `\s*;\s*`, ánh xạ toàn bộ 40 tên nước lệch sang ISO-2 và gom đủ 112 nhãn `Reason` thành 6 nhóm thực chất + 1 nhóm `thu_tuc_khong_ro` theo `cau_hinh.yaml`. | Không chuẩn hoá sẽ làm mất toàn bộ số liệu Việt Nam, Lào, Brunei, Myanmar khi ghép World Bank; gộp nhãn thủ tục (`Investigation by ...`) vào nhóm thực chất sẽ làm loãng tỷ trọng nguyên nhân thật (Fang et al. 2012). |

Bốn con số in đậm trùng với khoá `thong_ke_lam_sach` trong `ket_qua/tom_tat.json`. Sau làm sạch: 74.766 dòng thô → 62.682 bài rút hợp lệ 2010–2025 → 61.917 bài có quốc gia xác định (765 bài không xác định được nước bị loại và ghi nhật ký) → **77.203 dòng bài–nước** (trong đó 2.086 dòng thuộc 10 nước ASEAN).

## Kết quả chính

Số liệu lấy từ `ket_qua/tom_tat.json` của lần chạy `python chay.py --giai-doan tat-ca`; số thực làm tròn 2 chữ số (tệp JSON giữ đủ chữ số).

| Khoá trong `tom_tat.json["ket_qua"]` | Ý nghĩa | Giá trị |
| :--- | :--- | :--- |
| `hang_vn_dem_nguyen_ky_1` | Hạng Việt Nam trong 10 nước ASEAN, kỳ 2010–2017, đếm nguyên (1 = tỷ lệ cao nhất) | 6 |
| `hang_vn_dem_nguyen_ky_2` | Hạng Việt Nam, kỳ 2018–2025, đếm nguyên | 3 |
| `he_so_vn_dem_nguyen` | Hệ số thay đổi tỷ lệ của Việt Nam (kỳ 2 / kỳ 1), đếm nguyên (lần) | 3,11 |
| `hang_vn_dem_phan_so_ky_1` | Hạng Việt Nam, kỳ 2010–2017, đếm phân số | 6 |
| `hang_vn_dem_phan_so_ky_2` | Hạng Việt Nam, kỳ 2018–2025, đếm phân số | 3 |
| `he_so_vn_dem_phan_so` | Hệ số thay đổi tỷ lệ của Việt Nam (kỳ 2 / kỳ 1), đếm phân số (lần) | 1,88 |
| `ly_do_tang_nhat` | Nhóm lý do thực chất tăng tỷ trọng nhiều nhất ở ASEAN giữa hai kỳ | `thao_tung_phan_bien` (Thao túng phản biện & biên tập) |
| `muc_tang_diem_phan_tram` | Mức tăng tỷ trọng của nhóm đó (điểm phần trăm) | 35,23 |
| `he_so_asean_dem_nguyen` | Hệ số thay đổi tỷ lệ của cả khối ASEAN gộp (kỳ 2 / kỳ 1), đếm nguyên (lần) | 1,09 |
| `he_so_asean_dem_phan_so` | Hệ số thay đổi tỷ lệ của cả khối ASEAN gộp, đếm phân số (lần) | 0,75 |
| `do_tre_vn_trung_vi_thang_ky_1` | Độ trễ trung vị từ lúc đăng đến lúc rút của Việt Nam, kỳ 1 (tháng) | 3,09 |
| `do_tre_vn_trung_vi_ngay_ky_1` | Như trên, tính theo ngày | 94,00 |
| `do_tre_vn_trung_vi_thang_ky_2` | Độ trễ trung vị của Việt Nam, kỳ 2 (tháng) | 22,90 |
| `do_tre_vn_trung_vi_ngay_ky_2` | Như trên, tính theo ngày | 697,00 |

**Trả lời câu hỏi:** tỷ lệ bài rút trên 10.000 công bố của Việt Nam tăng 3,11 lần theo đếm nguyên (1,88 lần theo đếm phân số) giữa hai kỳ, trong khi cả khối ASEAN gộp tăng nhẹ (1,09 lần theo đếm nguyên, 0,75 lần theo đếm phân số); Việt Nam từ hạng 6 lên hạng 3 trong 10 nước theo cả hai cách đếm; nhóm lý do tăng nhanh nhất là thao túng phản biện & biên tập (+35,23 điểm phần trăm).

## Moi truong

- **Ngôn ngữ:** đã chạy toàn bộ chương trình và `pytest` trên Python `3.14.7`.
- **Hệ điều hành đã chạy thử:** macOS; mọi đường dẫn là đường dẫn tương đối, dùng `pathlib.Path`.
- **Thư viện chính:** `pandas`, `numpy`, `matplotlib`, `requests`, `PyYAML`, `pytest` (phiên bản ghim trong `requirements.txt`).


## Tài liệu nộp đồ án

- [Báo cáo cuối kỳ (PDF)](tai_lieu/BAO_CAO.pdf)
- [Slide thuyết trình (PDF)](tai_lieu/SLIDE.pdf)
- [Slide có thể chỉnh sửa (PPTX)](tai_lieu/SLIDE.pptx)
