"""Diem vao chuong trinh phan tich bai bao bi rut."""

import argparse
import json
import logging
import random
import sys
from importlib import import_module
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd

if __name__ == "__main__":
    sys.path.insert(0, "src")

from ban_giao_phan_phat import ghi_tom_tat, xuat_bang
from rut_bai_asean.bieu_do import VeBieuDo
from rut_bai_asean.cau_hinh import CauHinhDuAn
from rut_bai_asean.lop_co_so import DuLieuThuMucError
from rut_bai_asean.phan_tich import PhanTichRutBai


def _mo_mo_dun(ten, giai_doan):
    duong_dan = f"rut_bai_asean.{ten}"
    try:
        return import_module(duong_dan)
    except ModuleNotFoundError as loi:
        if loi.name != duong_dan:
            raise
        raise DuLieuThuMucError(
            f"Giai doan {giai_doan} can src/rut_bai_asean/{ten}.py cua nhom."
        ) from loi


def _nap_nguon(cau_hinh):
    nap = _mo_mo_dun("nap", "nap")
    rw = nap.nap_du_lieu(cau_hinh.lay_duong_dan("retraction_watch_tho"))
    oa = nap.NapOpenAlex(cau_hinh).nap()
    wb = nap.NapWorldBank(cau_hinh).nap()
    return rw, oa, wb


def _lam_sach_va_ghep(cau_hinh, rw, oa, wb):
    sach = _mo_mo_dun("lam_sach", "lam-sach")
    bai_nuoc = sach.BoLamSach(cau_hinh).lam_sach(rw)
    thong_ke = sach.thong_ke_lam_sach(rw, bai_nuoc)
    bang = sach.BoGhepNguon(cau_hinh).ghep(bai_nuoc, oa, wb)
    if len(bang) != len(bai_nuoc):
        raise DuLieuThuMucError("So dong bai_nuoc bi thay doi sau khi ghep nguon.")
    return bang, thong_ke


def _doc_csv(tep, *, giu_chuoi=False):
    if not tep.is_file():
        raise DuLieuThuMucError(f"Thieu {tep}. Hay chay giai doan truoc.")
    kieu = str if giu_chuoi else {"iso2": "string"}
    try:
        return pd.read_csv(tep, encoding="utf-8", dtype=kieu, keep_default_na=not giu_chuoi)
    except (OSError, ValueError) as loi:
        raise DuLieuThuMucError(f"Khong doc duoc {tep}: {loi}") from loi


def _doc_json(tep):
    try:
        return json.loads(tep.read_text(encoding="utf-8"))
    except (OSError, ValueError) as loi:
        raise DuLieuThuMucError(f"Khong doc duoc {tep}: {loi}") from loi


def _ghi_csv(tep, bang):
    tep.parent.mkdir(parents=True, exist_ok=True)
    bang.to_csv(tep, index=False, encoding="utf-8")


def _ghi_json(tep, noi_dung):
    tep.parent.mkdir(parents=True, exist_ok=True)
    tep.write_text(json.dumps(noi_dung, ensure_ascii=False, allow_nan=False, indent=2) + "\n",
                   encoding="utf-8")


class QuyTrinhDoAn:
    """Dieu phoi cac giai doan va luu ket qua tu thu muc goc."""

    def __init__(self, cau_hinh: CauHinhDuAn) -> None:
        self._chung = cau_hinh
        cac_muc = ("du_an", "duong_dan", "pham_vi", "lam_sach", "bieu_do",
                   "bang_phan_tich", "ten_hien_thi_nhom_ly_do",
                   "nhom_ly_do_loai_tru_khi_xep_hang")
        self._cau_hinh = {muc: cau_hinh.lay_muc(muc) for muc in cac_muc}
        self._phan_tich = PhanTichRutBai(self._cau_hinh)
        self._ve = VeBieuDo(self._cau_hinh, self._phan_tich)
        self._bat_dau = perf_counter()
        self._log = logging.getLogger(__name__)

    def _tep(self, khoa):
        return self._chung.lay_duong_dan(khoa)

    def _nap(self):
        rw, oa, wb = _nap_nguon(self._chung)
        for khoa, bang in (("rw_interim", rw), ("openalex_interim", oa),
                           ("worldbank_interim", wb)):
            _ghi_csv(self._tep(khoa), bang)
        self._log.info("So dong nap: Retraction Watch=%s OpenAlex=%s World Bank=%s",
                       len(rw), len(oa), len(wb))
        return len(rw) + len(oa) + len(wb), len(rw) + len(oa) + len(wb), 0

    def _lam_sach(self):
        rw = _doc_csv(self._tep("rw_interim"), giu_chuoi=True)
        oa = _doc_csv(self._tep("openalex_interim"))
        wb = _doc_csv(self._tep("worldbank_interim"))
        bang, thong_ke = _lam_sach_va_ghep(self._chung, rw, oa, wb)
        _ghi_csv(self._tep("bai_rut_sach"), bang)
        thong_ke = {khoa: int(so) for khoa, so in thong_ke.items()}
        _ghi_json(self._tep("thong_ke_interim"), {
            "so_dong_tho": len(rw), "thong_ke_lam_sach": thong_ke,
        })
        self._log.info("Thong ke lam sach: %s", thong_ke)
        loai = len(rw) - bang["Record ID"].nunique() if "Record ID" in bang else None
        return len(rw), len(bang), loai

    def _doc_bang_sach(self):
        df = _doc_csv(self._tep("bai_rut_sach"))
        df.attrs["openalex"] = _doc_csv(self._tep("openalex_interim"))
        df.attrs["worldbank"] = _doc_csv(self._tep("worldbank_interim"))
        return df

    def _chay_phan_tich(self):
        df = self._doc_bang_sach()
        cac_bang = self._phan_tich.cac_bang(df)
        bang = xuat_bang(cac_bang, self._cau_hinh)
        ket_qua = self._phan_tich.tra_loi(df)
        _ghi_json(self._tep("phan_tich_interim"), {
            "ket_qua": ket_qua, "bang": [tep.as_posix() for tep in bang],
        })
        return len(df), sum(len(b) for k, b in cac_bang.items()
                            if k in self._cau_hinh["bang_phan_tich"]), 0

    def _bieu_do(self):
        df = self._doc_bang_sach()
        thong_ke = _doc_json(self._tep("thong_ke_interim"))
        phan_tich = _doc_json(self._tep("phan_tich_interim"))
        hinh = self._ve.ve(df, self._tep("thu_muc_hinh"))
        nguon = [
            {"ten": ten, "loai": loai, "duong_dan": self._tep(khoa).as_posix()}
            for ten, loai, khoa in (
                ("Retraction Watch", "csv", "retraction_watch_tho"),
                ("OpenAlex", "json", "openalex_dem_json"),
                ("World Bank", "json", "worldbank_dem_json"),
            )
        ]
        ghi_tom_tat(
            self._cau_hinh, thong_ke["so_dong_tho"], len(df),
            thong_ke["thong_ke_lam_sach"], nguon, phan_tich["ket_qua"], hinh,
            [Path(tep) for tep in phan_tich["bang"]], bat_dau=self._bat_dau,
        )
        self._log.info("So hinh xuat: %s", len(hinh))
        return len(df), len(df), 0

    def chay(self, giai_doan: str) -> None:
        """Chay mot giai doan hoac toan bo.
        Tham so:
            giai_doan: ten buoc can chay.
        Ngoai le:
            DuLieuThuMucError: khi giai doan hoac dau vao khong hop le.
        """
        cac_buoc = {
            "nap": self._nap, "lam-sach": self._lam_sach,
            "phan-tich": self._chay_phan_tich, "bieu-do": self._bieu_do,
        }
        if giai_doan != "tat-ca" and giai_doan not in cac_buoc:
            raise DuLieuThuMucError(f"Giai doan khong hop le: {giai_doan}")
        for ten in cac_buoc if giai_doan == "tat-ca" else [giai_doan]:
            self._log.info("Bat dau %s", ten)
            try:
                vao, ra, loai = cac_buoc[ten]()
            except Exception:
                self._log.exception("Loi giai doan %s", ten)
                raise
            self._log.info("Xong %s: dong vao=%s, dong ra=%s, dong loai=%s",
                           ten, vao, ra, loai)
            print(f"[xong] {ten}")


def main(argv: list[str] | None = None) -> int:
    """Doc tham so dong lenh va chay du an.
    Tham so:
        argv: tham so can doc, mac dinh lay tu dong lenh.
    Tra ve:
        Ma thoat 0 neu thanh cong, 1 neu co loi xu ly.
    """
    parser = argparse.ArgumentParser(description="Phan tich bai bao bi rut o ASEAN")
    parser.add_argument("--giai-doan", choices=("nap", "lam-sach", "phan-tich",
                                               "bieu-do", "tat-ca"), default="tat-ca")
    parser.add_argument("--cau-hinh", default="cau_hinh.yaml")
    args = parser.parse_args(argv)
    handler = None
    logger = logging.getLogger()
    muc_cu = logger.level
    try:
        cau_hinh = CauHinhDuAn(args.cau_hinh)
        tep_log = cau_hinh.lay_duong_dan("tep_nhat_ky")
        tep_log.parent.mkdir(parents=True, exist_ok=True)
        handler = logging.FileHandler(tep_log, mode="w", encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        seed = cau_hinh.du_an["seed"]
        random.seed(seed)
        np.random.seed(seed)
        QuyTrinhDoAn(cau_hinh).chay(args.giai_doan)
    except Exception as loi:
        print(f"[loi] {args.giai_doan} ({args.cau_hinh}): {loi}", file=sys.stderr)
        return 1
    finally:
        if handler is not None:
            logger.removeHandler(handler)
            handler.close()
        logger.setLevel(muc_cu)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
