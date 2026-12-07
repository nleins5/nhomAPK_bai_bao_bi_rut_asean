"""Ham tich hop cho chay.py cua nhom."""

import json
import platform
from pathlib import Path
from time import perf_counter

from rut_bai_asean.bieu_do import VeBieuDo
from rut_bai_asean.lop_co_so import DuLieuKhongHopLeError
from rut_bai_asean.phan_tich import PhanTichRutBai


def xuat_bang(cac_bang: dict, cau_hinh: dict) -> list[Path]:
    """Ghi cac bang thong ke ra CSV.
    Tham so:
        cac_bang: cac bang do PhanTichRutBai tao.
        cau_hinh: cau hinh cua lan chay.
    Tra ve:
        Danh sach duong dan CSV.
    Ngoai le:
        DuLieuKhongHopLeError: khi ten tep sai hoac khong ghi duoc.
    """
    duong_dan = cau_hinh["duong_dan"]
    thu_muc = Path(duong_dan["thu_muc_bang"])
    tep_ra = []
    try:
        thu_muc.mkdir(parents=True, exist_ok=True)
        for khoa, ten in cau_hinh["bang_phan_tich"].items():
            if Path(ten).name != ten or Path(ten).suffix != ".csv":
                raise DuLieuKhongHopLeError("Ten bang phai la ten tep CSV")
            tep = thu_muc / ten
            cac_bang[khoa].to_csv(tep, index=False, encoding="utf-8-sig")
            tep_ra.append(tep)
    except OSError as loi:
        raise DuLieuKhongHopLeError(f"Khong ghi duoc bang vao {thu_muc}: {loi}") from loi
    return tep_ra


def xuat_phan_phat(df, cau_hinh: dict, so_dong_tho: int, thong_ke_lam_sach: dict,
                  nguon_du_lieu: list[dict], *, bat_dau: float) -> dict:
    """Ghi bang, hinh va tom tat sau khi nhom da nap va lam sach.
    Tham so:
        df: bang bai-nuoc, kem attrs openalex va worldbank.
        cau_hinh: cau hinh duoc chay.py nap.
        so_dong_tho: so dong do giai doan nap ghi nhan.
        thong_ke_lam_sach: bon chi so cua buoc lam sach.
        nguon_du_lieu: danh sach mo ta ba nguon da dung.
        bat_dau: moc perf_counter luc bat dau chuong trinh.
    Tra ve:
        Noi dung tom_tat.json.
    Ngoai le:
        DuLieuThuMucError: khi dau vao hoac tep dau ra khong hop le.
    """
    cac_khoa = {"gia_tri_thieu", "ban_ghi_trung", "kieu_sai", "danh_muc_chuan_hoa"}
    if set(thong_ke_lam_sach) != cac_khoa:
        raise DuLieuKhongHopLeError("Thong ke lam sach phai co dung bon khoa")
    phan_tich = PhanTichRutBai(cau_hinh)
    ket_qua = phan_tich.tra_loi(df)
    bang = xuat_bang(phan_tich.cac_bang(df), cau_hinh)
    duong_dan = cau_hinh["duong_dan"]
    hinh = VeBieuDo(cau_hinh, phan_tich).ve(df, duong_dan["thu_muc_hinh"])
    return ghi_tom_tat(
        cau_hinh, so_dong_tho, len(df), thong_ke_lam_sach, nguon_du_lieu,
        ket_qua, hinh, bang, bat_dau=bat_dau,
    )


def ghi_tom_tat(cau_hinh: dict, so_dong_tho: int, so_dong_sach: int,
                thong_ke_lam_sach: dict, nguon_du_lieu: list[dict],
                ket_qua: dict, hinh: list[Path], bang: list[Path], *, bat_dau: float) -> dict:
    """Ghi ket qua cuoi theo khuon 13 khoa.
    Tham so:
        cau_hinh: cau hinh du an.
        so_dong_tho: so dong Retraction Watch luc nap.
        so_dong_sach: so dong cua bang phan tich.
        thong_ke_lam_sach: thong ke cua buoc lam sach.
        nguon_du_lieu: mo ta cac nguon da dung.
        ket_qua: cac so lieu tra loi cau hoi.
        hinh: danh sach duong dan PNG.
        bang: danh sach duong dan CSV.
        bat_dau: moc perf_counter luc bat dau lan chay.
    Tra ve:
        Noi dung tom tat da ghi.
    Ngoai le:
        DuLieuKhongHopLeError: khi so lieu hoac noi luu khong hop le.
    """
    duong_dan = cau_hinh["duong_dan"]
    cac_khoa = {"gia_tri_thieu", "ban_ghi_trung", "kieu_sai", "danh_muc_chuan_hoa"}
    if set(thong_ke_lam_sach) != cac_khoa:
        raise DuLieuKhongHopLeError("Thong ke lam sach phai co dung bon khoa")
    du_an = cau_hinh["du_an"]
    tom_tat = {
        "nhom": du_an["nhom"],
        "thanh_vien": du_an["thanh_vien"],
        "cau_hoi": du_an["cau_hoi"],
        "nguon_du_lieu": nguon_du_lieu,
        "so_dong_tho": int(so_dong_tho),
        "so_dong_sach": int(so_dong_sach),
        "thong_ke_lam_sach": {k: int(v) for k, v in thong_ke_lam_sach.items()},
        "ket_qua": ket_qua,
        "hinh": [p.as_posix() for p in hinh],
        "bang": [p.as_posix() for p in bang],
        "seed": du_an["seed"],
        "phien_ban_python": platform.python_version(),
        "thoi_gian_chay_giay": round(perf_counter() - bat_dau, 2),
    }
    tep = Path(duong_dan["tep_tom_tat"])
    try:
        tep.parent.mkdir(parents=True, exist_ok=True)
        tep.write_text(json.dumps(tom_tat, ensure_ascii=False, allow_nan=False, indent=2) + "\n",
                       encoding="utf-8")
    except OSError as loi:
        raise DuLieuKhongHopLeError(f"Khong ghi duoc {tep}: {loi}") from loi
    return tom_tat
