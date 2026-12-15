# Phân công công việc nhóm

Số commit đếm bằng `git shortlog -sn main` (tính cả commit gộp nhánh), chốt ngày 15/12/2026.

| MSSV | Họ tên | Các mô-đun và lớp phụ trách | Số commit |
| :--- | :--- | :--- | :--- |
| 24280076 | Đặng Hoàng Khang | `src/rut_bai_asean/cau_hinh.py` (`CauHinhDuAn`, gồm `__getitem__`, `__contains__`); `src/rut_bai_asean/lop_co_so.py` (`NguonDuLieu`, các lớp ngoại lệ `DuLieuThuMucError`, `CauHinhError`, `ThieuCotError`, `DuLieuRongError`, `LoiApiError`); `src/rut_bai_asean/nap.py` (`BoDemAPI`, `NapRetractionWatch`, `NapOpenAlex`, `NapWorldBank`, `nap_du_lieu`); `tests/test_nap.py`; `data/raw/CACH_LAY_DU_LIEU.md` | 8 |
| 24280006 | Nguyễn Lan Anh | `src/rut_bai_asean/lam_sach.py` (`BoLamSach`, `BoGhepNguon`, `lam_sach`, `thong_ke_lam_sach`); `cau_hinh.yaml` (ánh xạ 217 nền kinh tế, 40 tên nước lệch, 112 nhãn lý do); `tests/test_lam_sach.py`, `tests/du_lieu_mau/`; `notebooks/1.0-khao-sat-ban-dau.ipynb`; `README.md`, `tai_lieu/tu_dien_du_lieu.md`; gộp các nhánh vào `main`. Sửa thêm trong mô-đun của Phát: đọc CSV trung gian giữ mã `NA` (`chay.py`), tính chuẩn nhóm thu nhập khi thiếu mẫu số (`PhanTichRutBai._gop_ty_le`) kèm kiểm thử, docstring các hàm khởi tạo | 29 (gồm 8 commit gộp nhánh) |
| 24280018 | Phạm Tiến Phát | `src/rut_bai_asean/lop_co_so.py` (`CachDem`, `DuLieuKhongHopLeError`); `src/rut_bai_asean/phan_tich.py` (`DemNguyen`, `DemPhanSo`, `PhanTichRutBai`, `tong_hop`, `tra_loi_cau_hoi`); `src/rut_bai_asean/bieu_do.py` (`VeBieuDo`, `ve_bieu_do`); `src/rut_bai_asean/__init__.py`; `chay.py` (`QuyTrinhDoAn`, `argparse`, `logging`); `tests/test_phan_tich.py`, `tests/test_bieu_do.py`, `tests/test_chay.py`, `tests/conftest.py`; `pyproject.toml` | 13 (gồm 2 commit gộp nhánh) |
