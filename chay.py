"""Diem vao chuong trinh phan tich bai bao bi rut."""

import argparse
import importlib
import json
import logging
import platform
import random
import sys
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd

if __name__ == "__main__":
    sys.path.insert(0, "src")

from rut_bai_asean.bieu_do import VeBieuDo
from rut_bai_asean.cau_hinh import CauHinhDuAn
from rut_bai_asean.lop_co_so import DuLieuKhongHopLeError, DuLieuThuMucError
from rut_bai_asean.phan_tich import PhanTichRutBai

CAC_GIAI_DOAN = ["nap", "lam-sach", "phan-tich", "bieu-do"]
CAC_MUC_CAU_HINH = ["du_an", "duong_dan", "pham_vi", "lam_sach", "bieu_do",
                    "bang_phan_tich", "ten_hien_thi_nhom_ly_do",
                    "nhom_ly_do_loai_tru_khi_xep_hang"]
CAC_KHOA_THONG_KE = ["gia_tri_thieu", "ban_ghi_trung", "kieu_sai", "danh_muc_chuan_hoa"]


# =====================================================================
#  Noi voi ma cua nhom (nap.py, lam_sach.py)
# =====================================================================
def _mo_mo_dun(ten, giai_doan):
    """Import nap.py hoac lam_sach.py cua nhom; thieu tep thi bao loi de hieu."""
    try:
        # Ham lam_sach trong __init__ trung ten mo dun nen phai nap theo duong dan
        mo_dun = importlib.import_module(f"rut_bai_asean.{ten}")
    except ModuleNotFoundError as loi:
        raise DuLieuThuMucError(
            f"Giai doan {giai_doan} can src/rut_bai_asean/{ten}.py cua nhom ({loi})."
        ) from loi
    return mo_dun


def _nap_nguon(cau_hinh):
    """Nap ba nguon bang ma cua nhom; thieu tep tho thi tai ban chot tu Drive."""
    tai = _mo_mo_dun("tai_du_lieu", "nap")
    tai.tai_tu_google_drive(cau_hinh)  # Tep da co trong data/raw/ thi bo qua, khong goi mang
    nap = _mo_mo_dun("nap", "nap")
    rw = nap.nap_du_lieu(cau_hinh.lay_duong_dan("retraction_watch_tho"))
    oa = nap.NapOpenAlex(cau_hinh).nap()
    wb = nap.NapWorldBank(cau_hinh).nap()
    return rw, oa, wb


def _lam_sach_va_ghep(cau_hinh, rw, oa, wb):
    """Lam sach Retraction Watch roi ghep voi OpenAlex va World Bank."""
    sach = _mo_mo_dun("lam_sach", "lam-sach")
    bai_nuoc = sach.BoLamSach(cau_hinh).lam_sach(rw)
    thong_ke = sach.thong_ke_lam_sach(rw, bai_nuoc)
    bang = sach.BoGhepNguon(cau_hinh).ghep(bai_nuoc, oa, wb)
    if len(bang) != len(bai_nuoc):
        raise DuLieuThuMucError("So dong bai_nuoc bi thay doi sau khi ghep nguon.")
    return bang, thong_ke


# =====================================================================
#  Doc, ghi tep trung gian
# =====================================================================
def _doc_csv(tep, giu_chuoi=False):
    """Doc CSV cua giai doan truoc; giu_chuoi=True thi doc moi cot la chuoi."""
    if not tep.is_file():
        raise DuLieuThuMucError(f"Thieu {tep}. Hay chay giai doan truoc.")
    try:
        if giu_chuoi:
            return pd.read_csv(tep, encoding="utf-8", dtype=str, keep_default_na=False)
        # Chi coi o rong la thieu: ma ISO-2 "NA" cua Namibia khong duoc doc thanh NaN
        return pd.read_csv(tep, encoding="utf-8", dtype={"iso2": "string"},
                           keep_default_na=False, na_values=[""])
    except (OSError, ValueError) as loi:
        raise DuLieuThuMucError(f"Khong doc duoc {tep}: {loi}") from loi


def _doc_json(tep):
    """Doc tep JSON cua giai doan truoc."""
    try:
        with open(tep, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError) as loi:
        raise DuLieuThuMucError(f"Khong doc duoc {tep}: {loi}") from loi


def _ghi_csv(tep, bang):
    """Ghi bang ra CSV, tao thu muc neu chua co."""
    tep.parent.mkdir(parents=True, exist_ok=True)
    bang.to_csv(tep, index=False, encoding="utf-8")


def _ghi_json(tep, noi_dung):
    """Ghi tu dien ra JSON, giu dau tieng Viet."""
    tep.parent.mkdir(parents=True, exist_ok=True)
    with open(tep, "w", encoding="utf-8") as f:
        json.dump(noi_dung, f, ensure_ascii=False, allow_nan=False, indent=2)
        f.write("\n")


# =====================================================================
#  Xuat bang va tom tat
# =====================================================================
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
    thu_muc = Path(cau_hinh["duong_dan"]["thu_muc_bang"])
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
    if sorted(thong_ke_lam_sach) != sorted(CAC_KHOA_THONG_KE):
        raise DuLieuKhongHopLeError("Thong ke lam sach phai co dung bon khoa")
    du_an = cau_hinh["du_an"]
    # Dung 13 khoa cap ngoai theo de
    tom_tat = {
        "nhom": du_an["nhom"],
        "thanh_vien": du_an["thanh_vien"],
        "cau_hoi": du_an["cau_hoi"],
        "nguon_du_lieu": nguon_du_lieu,
        "so_dong_tho": int(so_dong_tho),
        "so_dong_sach": int(so_dong_sach),
        "thong_ke_lam_sach": {khoa: int(so) for khoa, so in thong_ke_lam_sach.items()},
        "ket_qua": ket_qua,
        "hinh": [tep.as_posix() for tep in hinh],
        "bang": [tep.as_posix() for tep in bang],
        "seed": du_an["seed"],
        "phien_ban_python": platform.python_version(),
        "thoi_gian_chay_giay": round(perf_counter() - bat_dau, 2),
    }
    tep = Path(cau_hinh["duong_dan"]["tep_tom_tat"])
    try:
        tep.parent.mkdir(parents=True, exist_ok=True)
        with open(tep, "w", encoding="utf-8") as f:
            json.dump(tom_tat, f, ensure_ascii=False, allow_nan=False, indent=2)
            f.write("\n")
    except OSError as loi:
        raise DuLieuKhongHopLeError(f"Khong ghi duoc {tep}: {loi}") from loi
    return tom_tat


# =====================================================================
#  Quy trinh bon giai doan
# =====================================================================
class QuyTrinhDoAn:
    """Dieu phoi cac giai doan va luu ket qua tu thu muc goc."""

    def __init__(self, cau_hinh: CauHinhDuAn) -> None:
        """Khoi tao quy trinh: lay cac muc cau hinh, tao bo phan tich va bo ve bieu do.

        Tham so:
            cau_hinh: doi tuong CauHinhDuAn da doc tu cau_hinh.yaml.

        Ngoai le:
            CauHinhError: khi cau hinh thieu mot muc trong CAC_MUC_CAU_HINH.
        """
        self._chung = cau_hinh
        self._cau_hinh = {}
        for muc in CAC_MUC_CAU_HINH:
            self._cau_hinh[muc] = cau_hinh.lay_muc(muc)
        self._phan_tich = PhanTichRutBai(self._cau_hinh)
        self._ve = VeBieuDo(self._cau_hinh, self._phan_tich)
        self._bat_dau = perf_counter()
        self._log = logging.getLogger(__name__)

    def _tep(self, khoa):
        """Duong dan tep theo khoa trong muc duong_dan cua cau hinh."""
        return self._chung.lay_duong_dan(khoa)

    # Moi giai doan tra ve (so dong vao, so dong ra, so dong loai) de ghi nhat ky
    def _nap(self):
        rw, oa, wb = _nap_nguon(self._chung)
        _ghi_csv(self._tep("rw_interim"), rw)
        _ghi_csv(self._tep("openalex_interim"), oa)
        _ghi_csv(self._tep("worldbank_interim"), wb)
        self._log.info("So dong nap: Retraction Watch=%s OpenAlex=%s World Bank=%s",
                       len(rw), len(oa), len(wb))
        tong = len(rw) + len(oa) + len(wb)
        return tong, tong, 0

    def _lam_sach(self):
        rw = _doc_csv(self._tep("rw_interim"), giu_chuoi=True)
        oa = _doc_csv(self._tep("openalex_interim"))
        wb = _doc_csv(self._tep("worldbank_interim"))
        bang, thong_ke = _lam_sach_va_ghep(self._chung, rw, oa, wb)
        _ghi_csv(self._tep("bai_rut_sach"), bang)

        thong_ke = {khoa: int(so) for khoa, so in thong_ke.items()}
        _ghi_json(self._tep("thong_ke_interim"),
                  {"so_dong_tho": len(rw), "thong_ke_lam_sach": thong_ke})
        self._log.info("Thong ke lam sach: %s", thong_ke)
        so_loai = None
        if "Record ID" in bang.columns:
            so_loai = len(rw) - bang["Record ID"].nunique()
        return len(rw), len(bang), so_loai

    def _doc_bang_sach(self):
        """Doc bang sach va gan hai bang tham chieu vao attrs (CSV khong luu attrs)."""
        df = _doc_csv(self._tep("bai_rut_sach"))
        df.attrs["openalex"] = _doc_csv(self._tep("openalex_interim"))
        df.attrs["worldbank"] = _doc_csv(self._tep("worldbank_interim"))
        return df

    def _chay_phan_tich(self):
        df = self._doc_bang_sach()
        cac_bang = self._phan_tich.cac_bang(df)
        tep_bang = xuat_bang(cac_bang, self._cau_hinh)
        ket_qua = self._phan_tich.tra_loi(df)
        _ghi_json(self._tep("phan_tich_interim"),
                  {"ket_qua": ket_qua, "bang": [tep.as_posix() for tep in tep_bang]})
        so_dong_ra = 0
        for khoa in self._cau_hinh["bang_phan_tich"]:
            so_dong_ra += len(cac_bang[khoa])
        return len(df), so_dong_ra, 0

    def _bieu_do(self):
        df = self._doc_bang_sach()
        thong_ke = _doc_json(self._tep("thong_ke_interim"))
        phan_tich = _doc_json(self._tep("phan_tich_interim"))
        hinh = self._ve.ve(df, self._tep("thu_muc_hinh"))
        nguon = [
            {"ten": "Retraction Watch", "loai": "csv",
             "duong_dan": self._tep("retraction_watch_tho").as_posix()},
            {"ten": "OpenAlex", "loai": "json",
             "duong_dan": self._tep("openalex_dem_json").as_posix()},
            {"ten": "World Bank", "loai": "json",
             "duong_dan": self._tep("worldbank_dem_json").as_posix()},
        ]
        tep_bang = [Path(tep) for tep in phan_tich["bang"]]
        ghi_tom_tat(self._cau_hinh, thong_ke["so_dong_tho"], len(df),
                    thong_ke["thong_ke_lam_sach"], nguon, phan_tich["ket_qua"], hinh,
                    tep_bang, bat_dau=self._bat_dau)
        self._log.info("So hinh xuat: %s", len(hinh))
        return len(df), len(df), 0

    def chay(self, giai_doan: str) -> None:
        """Chay mot giai doan hoac toan bo.
        Tham so:
            giai_doan: ten buoc can chay.
        Ngoai le:
            DuLieuThuMucError: khi giai doan hoac dau vao khong hop le.
        """
        cac_buoc = {"nap": self._nap, "lam-sach": self._lam_sach,
                    "phan-tich": self._chay_phan_tich, "bieu-do": self._bieu_do}
        if giai_doan == "tat-ca":
            can_chay = CAC_GIAI_DOAN
        elif giai_doan in cac_buoc:
            can_chay = [giai_doan]
        else:
            raise DuLieuThuMucError(f"Giai doan khong hop le: {giai_doan}")

        for ten in can_chay:
            self._log.info("Bat dau %s", ten)
            try:
                vao, ra, loai = cac_buoc[ten]()
            except Exception:
                self._log.exception("Loi giai doan %s", ten)
                raise
            self._log.info("Xong %s: dong vao=%s, dong ra=%s, dong loai=%s",
                           ten, vao, ra, loai)
            print(f"[xong] {ten}")  # moi giai doan chi in dung dong nay


def main(argv: list[str] | None = None) -> int:
    """Doc tham so dong lenh va chay du an.
    Tham so:
        argv: tham so can doc, mac dinh lay tu dong lenh.
    Tra ve:
        Ma thoat 0 neu thanh cong, 1 neu co loi xu ly.
    """
    parser = argparse.ArgumentParser(description="Phan tich bai bao bi rut o ASEAN")
    parser.add_argument("--giai-doan", choices=CAC_GIAI_DOAN + ["tat-ca"], default="tat-ca")
    parser.add_argument("--cau-hinh", default="cau_hinh.yaml")
    args = parser.parse_args(argv)

    logger = logging.getLogger()
    muc_cu = logger.level
    handler = None
    try:
        cau_hinh = CauHinhDuAn(args.cau_hinh)
        # Nhat ky chi ghi vao tep, khong in ra man hinh
        tep_log = cau_hinh.lay_duong_dan("tep_nhat_ky")
        tep_log.parent.mkdir(parents=True, exist_ok=True)
        handler = logging.FileHandler(tep_log, mode="w", encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logging.captureWarnings(True)  # canh bao cung vao nhat ky

        seed = cau_hinh.du_an["seed"]
        random.seed(seed)
        np.random.seed(seed)
        QuyTrinhDoAn(cau_hinh).chay(args.giai_doan)
    except Exception as loi:
        print(f"[loi] {args.giai_doan} ({args.cau_hinh}): {loi}", file=sys.stderr)
        return 1
    finally:
        # Tra logger ve nhu cu de lan chay sau (hoac pytest) khong bi ghi chong
        logging.captureWarnings(False)
        if handler is not None:
            logger.removeHandler(handler)
            handler.close()
        logger.setLevel(muc_cu)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
