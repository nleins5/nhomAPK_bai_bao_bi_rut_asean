"""Lam sach 4 nhom khuyet tat va ghep 3 nguon du lieu cho phan tich."""

import logging
import re

import numpy as np
import pandas as pd

from .cau_hinh import CauHinhDuAn
from .lop_co_so import (
    DuLieuRongError,
    DuLieuThuMucError,
    NguonDuLieu,
    ThieuCotError,
)

_LOGGER = logging.getLogger(__name__)


class BoLamSach:
    """Xu ly 4 nhom khuyet tat tren ban sao bang Retraction Watch va no quoc gia."""

    def __init__(self, cau_hinh: CauHinhDuAn | None = None) -> None:
        """Khoi tao bo lam sach voi doi tuong cau hinh du an.

        Tham so:
            cau_hinh: doi tuong CauHinhDuAn chua quy tac lam sach va anh xa danh muc.
        """
        self._cau_hinh = cau_hinh if cau_hinh is not None else CauHinhDuAn()
        self._lam_sach_cfg = self._cau_hinh.lam_sach
        self._pham_vi_cfg = self._cau_hinh.pham_vi
        self._bieu_thuc_tach = re.compile(
            str(self._lam_sach_cfg["bieu_thuc_tach_danh_sach"])
        )
        self._tap_giu_cho_thieu = {
            str(gia_tri).strip().lower()
            for gia_tri in self._lam_sach_cfg["gia_tri_giu_cho_thieu"]
        }
        self._tu_dien_quoc_gia = self._tao_tu_dien_quoc_gia()
        self._tu_dien_ly_do = self._tao_tu_dien_ly_do()

    @property
    def cau_hinh(self) -> CauHinhDuAn:
        """Doi tuong cau hinh du an dang duoc bo lam sach su dung.

        Tra ve:
            Doi tuong CauHinhDuAn.
        """
        return self._cau_hinh

    def _tao_tu_dien_quoc_gia(self) -> dict[str, str | None]:
        """Hop nhat danh muc 217 ten World Bank va 40 ten lech chuan trong cau hinh."""
        tu_dien: dict[str, str | None] = {}
        try:
            muc_wb = self._cau_hinh.lay_muc("danh_muc_wb_ten_iso2")
        except DuLieuThuMucError:
            muc_wb = {}
        if isinstance(muc_wb, dict):
            for ten_wb, ma_iso in muc_wb.items():
                tu_dien[str(ten_wb).strip()] = str(ma_iso).strip().upper()
        for ten_lech, ma_iso in self._cau_hinh.anh_xa_quoc_gia.items():
            khoa = str(ten_lech).strip()
            if ma_iso is None:
                tu_dien[khoa] = None
            else:
                tu_dien[khoa] = str(ma_iso).strip().upper()
        return tu_dien

    def _tao_tu_dien_ly_do(self) -> dict[str, str]:
        """Dao nguoc bang anh_xa_ly_do thanh tu dien nhan Reason -> ma nhom."""
        tu_dien: dict[str, str] = {}
        for ma_nhom, danh_sach_nhan in self._cau_hinh.anh_xa_ly_do.items():
            if not isinstance(danh_sach_nhan, list):
                continue
            for nhan in danh_sach_nhan:
                tu_dien[str(nhan).strip()] = str(ma_nhom).strip()
        return tu_dien

    @staticmethod
    def _la_chuoi_thieu(gia_tri: object, tap_giu_cho_thieu: set[str]) -> bool:
        """Kiem tra mot o co phai gia tri thieu hoac chuoi giu cho thieu hay khong."""
        if pd.isna(gia_tri):
            return True
        chuoi = str(gia_tri).strip().lower()
        return chuoi in tap_giu_cho_thieu

    def _kiem_tra_dau_vao(self, df: pd.DataFrame) -> None:
        """Kiem tra bang khong rong, du cot bat buoc va khong co cot chinh toan thieu.

        Ngoai le:
            DuLieuRongError: khi bang dau vao khong co dong nao.
            ThieuCotError: khi thieu cot bat buoc trong lam_sach.cot_bat_buoc_rw.
            DuLieuThuMucError: khi mot cot chinh bat buoc toan gia tri thieu.
        """
        cot_bat_buoc = list(self._lam_sach_cfg["cot_bat_buoc_rw"])
        NguonDuLieu.kiem_tra_bang_hop_le(df, cot_bat_buoc, "Retraction Watch")

        cot_chinh = ("Record ID", "Country", "RetractionDate", "OriginalPaperDate", "Reason")
        for ten_cot in cot_chinh:
            day_thieu = df[ten_cot].map(
                lambda o: self._la_chuoi_thieu(o, self._tap_giu_cho_thieu)
            )
            if bool(day_thieu.all()):
                raise DuLieuThuMucError(
                    f"Cot bat buoc '{ten_cot}' chua toan gia tri thieu."
                )

    def _chuan_hoa_thieu_va_pubmed(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Doi cac chuoi giu cho thieu va ma PubMedID '0' sang NaN tren ban sao."""
        ket_qua = bang.copy()
        for ten_cot in self._lam_sach_cfg["cot_kiem_tra_thieu"]:
            if ten_cot not in ket_qua.columns or ten_cot == "Country":
                continue
            mat_na_thieu = ket_qua[ten_cot].map(
                lambda o: self._la_chuoi_thieu(o, self._tap_giu_cho_thieu)
            )
            ket_qua.loc[mat_na_thieu, ten_cot] = np.nan
            ket_qua.loc[~mat_na_thieu, ten_cot] = (
                ket_qua.loc[~mat_na_thieu, ten_cot].astype(str).str.strip()
            )

        tap_pubmed_sai = {
            str(gia_tri).strip()
            for gia_tri in self._lam_sach_cfg["gia_tri_pubmed_khong_hop_le"]
        }
        for ten_cot in self._lam_sach_cfg["cot_pubmed"]:
            if ten_cot not in ket_qua.columns:
                continue
            chuoi = ket_qua[ten_cot].where(ket_qua[ten_cot].notna(), "").astype(str).str.strip()
            mat_na_sai = ket_qua[ten_cot].isna() | (chuoi == "") | chuoi.isin(tap_pubmed_sai)
            ket_qua.loc[mat_na_sai, ten_cot] = np.nan
            ket_qua.loc[~mat_na_sai, ten_cot] = chuoi.loc[~mat_na_sai]

        return ket_qua

    def _loc_ban_chat_va_khu_trung(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Loc giu Retraction va khu trung 2 tang bao toan bai hoi thao chung DOI."""
        so_dau_vao = len(bang)
        ban_chat_giu = set(self._lam_sach_cfg["retraction_nature_giu"])
        chuoi_ban_chat = bang["RetractionNature"].astype(str).str.strip()
        bang_rut = bang[chuoi_ban_chat.isin(ban_chat_giu)].copy()
        so_sau_ban_chat = len(bang_rut)

        khoa_tang_1 = list(self._lam_sach_cfg["cot_khoa_khu_trung"])
        bang_tang_1 = bang_rut.drop_duplicates(subset=khoa_tang_1, keep="first").copy()
        so_trung_tang_1 = so_sau_ban_chat - len(bang_tang_1)

        cot_doi = str(self._lam_sach_cfg["cot_doi_khu_trung"])
        co_doi = bang_tang_1[cot_doi].notna()
        trung_tang_2 = co_doi & bang_tang_1.duplicated(
            subset=[cot_doi, "Title"], keep="first"
        )
        bang_sach_trung = bang_tang_1[~trung_tang_2].copy()
        so_trung_tang_2 = int(trung_tang_2.sum())

        _LOGGER.info(
            "Loc Retraction va khu trung: vao=%d, khong_phai_retraction=%d, "
            "trung_tang_1=%d, trung_tang_2=%d, con_lai=%d.",
            so_dau_vao,
            so_dau_vao - so_sau_ban_chat,
            so_trung_tang_1,
            so_trung_tang_2,
            len(bang_sach_trung),
        )
        return bang_sach_trung

    def _doi_kieu_ngay_va_loc_nam(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Chuyen kieu ngay, tinh do tre, loai ngay dao nguoc va loc giai doan nam."""
        dinh_dang = str(self._lam_sach_cfg["dinh_dang_ngay"])
        so_ngay_thang = float(self._lam_sach_cfg["so_ngay_mot_thang"])
        nam_dau = int(self._pham_vi_cfg["nam_bat_dau"])
        nam_cuoi = int(self._pham_vi_cfg["nam_ket_thuc"])

        ket_qua = bang.copy()
        ket_qua["ngay_rut"] = pd.to_datetime(
            ket_qua["RetractionDate"].astype(str).str.strip(),
            format=dinh_dang,
            errors="coerce",
        )
        ket_qua["ngay_dang"] = pd.to_datetime(
            ket_qua["OriginalPaperDate"].astype(str).str.strip(),
            format=dinh_dang,
            errors="coerce",
        )

        ngay_hop_le = (
            ket_qua["ngay_rut"].notna()
            & ket_qua["ngay_dang"].notna()
            & (ket_qua["ngay_rut"] >= ket_qua["ngay_dang"])
        )
        so_ngay_loi = int((~ngay_hop_le).sum())
        ket_qua = ket_qua[ngay_hop_le].copy()

        ket_qua["nam_rut"] = ket_qua["ngay_rut"].dt.year.astype("int64")
        ket_qua["nam_dang"] = ket_qua["ngay_dang"].dt.year.astype("int64")
        trong_khung_nam = ket_qua["nam_rut"].between(nam_dau, nam_cuoi)
        so_ngoai_nam = int((~trong_khung_nam).sum())
        ket_qua = ket_qua[trong_khung_nam].copy()

        ky_1_dau, ky_1_cuoi = self._pham_vi_cfg["ky_1"]
        ky_2_dau, ky_2_cuoi = self._pham_vi_cfg["ky_2"]
        nhan_ky_1 = f"{ky_1_dau}-{ky_1_cuoi}"
        nhan_ky_2 = f"{ky_2_dau}-{ky_2_cuoi}"
        ket_qua["ky"] = np.where(
            ket_qua["nam_rut"].between(int(ky_1_dau), int(ky_1_cuoi)),
            nhan_ky_1,
            nhan_ky_2,
        )

        ket_qua["do_tre_ngay"] = (
            (ket_qua["ngay_rut"] - ket_qua["ngay_dang"]).dt.days.astype("int64")
        )
        ket_qua["do_tre_thang"] = (
            ket_qua["do_tre_ngay"].to_numpy(dtype="float64") / so_ngay_thang
        )

        _LOGGER.info(
            "Chuyen kieu ngay va loc khung nam [%d, %d]: loai_ngay_loi=%d, "
            "loai_ngoai_khung_nam=%d, con_lai=%d.",
            nam_dau,
            nam_cuoi,
            so_ngay_loi,
            so_ngoai_nam,
            len(ket_qua),
        )
        return ket_qua

    def _gom_nhom_ly_do_mot_bai(self, chuoi_ly_do: object) -> str:
        """Tach chuoi Reason bang regex va anh xa sang tap ma nhom ly do duy nhat."""
        if pd.isna(chuoi_ly_do):
            return "thu_tuc_khong_ro"
        cac_nhan = self._bieu_thuc_tach.split(str(chuoi_ly_do))
        cac_nhom: list[str] = []
        da_gap: set[str] = set()
        for nhan_tho in cac_nhan:
            nhan_sach = nhan_tho.strip().lstrip("+").strip()
            if not nhan_sach:
                continue
            ma_nhom = self._tu_dien_ly_do.get(nhan_sach, "thu_tuc_khong_ro")
            if ma_nhom not in da_gap:
                da_gap.add(ma_nhom)
                cac_nhom.append(ma_nhom)
        if not cac_nhom:
            return "thu_tuc_khong_ro"
        return ";".join(cac_nhom)

    def _tach_quoc_gia_mot_bai(self, chuoi_quoc_gia: object) -> list[tuple[str, str]]:
        """Tach chuoi Country va anh xa sang danh sach cap (quoc_gia_goc, iso2) duy nhat."""
        if pd.isna(chuoi_quoc_gia):
            return []
        cac_ten = self._bieu_thuc_tach.split(str(chuoi_quoc_gia))
        ket_qua: list[tuple[str, str]] = []
        iso_da_gap: set[str] = set()
        for ten_tho in cac_ten:
            ten_sach = ten_tho.strip()
            if not ten_sach:
                continue
            if ten_sach in self._tu_dien_quoc_gia:
                ma_iso = self._tu_dien_quoc_gia[ten_sach]
            elif len(ten_sach) == 2 and ten_sach.isalpha():
                ma_iso = ten_sach.upper()
            else:
                ma_iso = None
            if ma_iso is not None and ma_iso not in iso_da_gap:
                iso_da_gap.add(ma_iso)
                ket_qua.append((ten_sach, ma_iso))
        return ket_qua

    def _chuan_hoa_danh_muc_va_no_quoc_gia(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Gom 112 nhan Reason thanh 7 nhom, dem k va explode moi bai-nuoc 1 dong."""
        ket_qua = bang.copy()
        ket_qua["nhom_ly_do"] = ket_qua["Reason"].map(self._gom_nhom_ly_do_mot_bai)

        danh_sach_cap = ket_qua["Country"].map(self._tach_quoc_gia_mot_bai)
        ket_qua["so_quoc_gia_bai"] = danh_sach_cap.map(len).astype("int64")

        co_quoc_gia = ket_qua["so_quoc_gia_bai"] > 0
        so_bai_khong_ro_nuoc = int((~co_quoc_gia).sum())
        ket_qua = ket_qua[co_quoc_gia].copy()
        ket_qua["_cap_quoc_gia"] = danh_sach_cap.loc[ket_qua.index]

        bang_no = ket_qua.explode("_cap_quoc_gia", ignore_index=True)
        bang_no["quoc_gia_goc"] = bang_no["_cap_quoc_gia"].map(lambda cap: cap[0])
        bang_no["iso2"] = bang_no["_cap_quoc_gia"].map(lambda cap: cap[1])
        bang_no = bang_no.drop(columns=["_cap_quoc_gia"])

        so_record_id = pd.to_numeric(bang_no["Record ID"], errors="coerce")
        if so_record_id.notna().all():
            bang_no["Record ID"] = so_record_id.astype("int64")

        cot_giu = [
            ten_cot
            for ten_cot in self._lam_sach_cfg["cot_giu_rw"]
            if ten_cot in bang_no.columns
        ]
        cot_dan_xuat = [
            "ngay_rut",
            "ngay_dang",
            "nam_rut",
            "nam_dang",
            "ky",
            "do_tre_ngay",
            "do_tre_thang",
            "quoc_gia_goc",
            "iso2",
            "so_quoc_gia_bai",
            "nhom_ly_do",
        ]
        bang_no = bang_no[cot_giu + cot_dan_xuat].copy()

        _LOGGER.info(
            "Chuan hoa quoc gia va explode: loai_bai_khong_ro_nuoc=%d, "
            "so_dong_bai_nuoc=%d.",
            so_bai_khong_ro_nuoc,
            len(bang_no),
        )
        return bang_no

    def lam_sach(self, df: pd.DataFrame) -> pd.DataFrame:
        """Thuc thi quy trinh lam sach tren ban sao bang Retraction Watch.

        Tham so:
            df: bang du lieu tho Retraction Watch (khong bi bien doi sau khi goi).

        Tra ve:
            Bang bai_nuoc da lam sach, moi dong la mot cap (bai rut hop le, ma iso2).

        Ngoai le:
            DuLieuRongError: khi bang dau vao rong hoac khong con dong hop le sau loc.
            ThieuCotError: khi bang dau vao thieu cot bat buoc.
            DuLieuThuMucError: khi cot bat buoc toan gia tri thieu.
        """
        self._kiem_tra_dau_vao(df)
        ban_sao = df.copy(deep=True)
        so_dong_vao = len(ban_sao)

        buoc_1 = self._chuan_hoa_thieu_va_pubmed(ban_sao)
        buoc_2 = self._loc_ban_chat_va_khu_trung(buoc_1)
        buoc_3 = self._doi_kieu_ngay_va_loc_nam(buoc_2)
        ket_qua = self._chuan_hoa_danh_muc_va_no_quoc_gia(buoc_3)

        if ket_qua.empty:
            raise DuLieuRongError(
                "Khong con ban ghi hop le nao sau khi lam sach Retraction Watch."
            )

        _LOGGER.info(
            "Hoan tat BoLamSach.lam_sach: dong_tho=%d -> dong_bai_nuoc=%d.",
            so_dong_vao,
            len(ket_qua),
        )
        return ket_qua

    def thong_ke(self, truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
        """Dem so luong 4 nhom khuyet tat da xu ly giua bang truoc va sau lam sach.

        Tham so:
            truoc: bang du lieu tho truoc khi lam sach.
            sau: bang du lieu sau khi chay lam_sach.

        Tra ve:
            Tu dien gom dung 4 khoa: 'gia_tri_thieu', 'ban_ghi_trung',
            'kieu_sai', 'danh_muc_chuan_hoa'.

        Ngoai le:
            DuLieuRongError: khi bang `truoc` hoac `sau` rong.
            ThieuCotError: khi bang `truoc` thieu cot bat buoc.
        """
        self._kiem_tra_dau_vao(truoc)
        if sau.empty:
            raise DuLieuRongError("Bang `sau` lam sach khong duoc rong.")

        gia_tri_thieu = 0
        for ten_cot in self._lam_sach_cfg["cot_kiem_tra_thieu"]:
            mat_na = truoc[ten_cot].map(
                lambda o: self._la_chuoi_thieu(o, self._tap_giu_cho_thieu)
            )
            gia_tri_thieu += int(mat_na.sum())

        ban_chat_giu = set(self._lam_sach_cfg["retraction_nature_giu"])
        bang_rut = truoc[
            truoc["RetractionNature"].astype(str).str.strip().isin(ban_chat_giu)
        ].copy()
        khoa_tang_1 = list(self._lam_sach_cfg["cot_khoa_khu_trung"])
        trung_tang_1 = bang_rut.duplicated(subset=khoa_tang_1, keep="first")
        bang_tang_1 = bang_rut[~trung_tang_1].copy()

        cot_doi = str(self._lam_sach_cfg["cot_doi_khu_trung"])
        doi_sach = bang_tang_1[cot_doi].map(
            lambda o: (
                np.nan
                if self._la_chuoi_thieu(o, self._tap_giu_cho_thieu)
                else str(o).strip()
            )
        )
        bang_tang_1["_doi_tam"] = doi_sach
        trung_tang_2 = bang_tang_1["_doi_tam"].notna() & bang_tang_1.duplicated(
            subset=["_doi_tam", "Title"], keep="first"
        )
        ban_ghi_trung = int(trung_tang_1.sum()) + int(trung_tang_2.sum())

        tap_pubmed_sai = {
            str(gia_tri).strip()
            for gia_tri in self._lam_sach_cfg["gia_tri_pubmed_khong_hop_le"]
        }
        kieu_sai = 0
        for ten_cot in self._lam_sach_cfg["cot_pubmed"]:
            chuoi = truoc[ten_cot].where(truoc[ten_cot].notna(), "").astype(str).str.strip()
            kieu_sai += int(chuoi.isin(tap_pubmed_sai).sum())

        dinh_dang = str(self._lam_sach_cfg["dinh_dang_ngay"])
        ngay_rut = pd.to_datetime(
            truoc["RetractionDate"].astype(str).str.strip(),
            format=dinh_dang,
            errors="coerce",
        )
        ngay_dang = pd.to_datetime(
            truoc["OriginalPaperDate"].astype(str).str.strip(),
            format=dinh_dang,
            errors="coerce",
        )
        ngay_dao_nguoc = ngay_rut.notna() & ngay_dang.notna() & (ngay_rut < ngay_dang)
        kieu_sai += int(ngay_rut.isna().sum())
        kieu_sai += int(ngay_dang.isna().sum())
        kieu_sai += int(ngay_dao_nguoc.sum())

        anh_xa_lech = self._cau_hinh.anh_xa_quoc_gia
        danh_muc_chuan_hoa = 0
        for gia_tri_country in truoc["Country"]:
            if pd.isna(gia_tri_country):
                continue
            for ten_tho in self._bieu_thuc_tach.split(str(gia_tri_country)):
                ten_sach = ten_tho.strip()
                if ten_sach and ten_sach in anh_xa_lech:
                    danh_muc_chuan_hoa += 1

        return {
            "gia_tri_thieu": gia_tri_thieu,
            "ban_ghi_trung": ban_ghi_trung,
            "kieu_sai": kieu_sai,
            "danh_muc_chuan_hoa": danh_muc_chuan_hoa,
        }

    def __repr__(self) -> str:
        """Chuoi bieu dien doi tuong BoLamSach kem pham vi nam cua cau hinh.

        Tra ve:
            Chuoi mo ta BoLamSach(nam_bat_dau=..., nam_ket_thuc=...).
        """
        nam_dau = self._pham_vi_cfg["nam_bat_dau"]
        nam_cuoi = self._pham_vi_cfg["nam_ket_thuc"]
        return f"{type(self).__name__}(nam_bat_dau={nam_dau}, nam_ket_thuc={nam_cuoi})"


class BoGhepNguon:
    """Kiem tra khoa duy nhat va ghep left merge OpenAlex, World Bank vao bai_nuoc."""

    def __init__(self, cau_hinh: CauHinhDuAn | None = None) -> None:
        """Khoi tao bo ghep nguon voi doi tuong cau hinh du an.

        Tham so:
            cau_hinh: doi tuong CauHinhDuAn chua danh sach ma ASEAN.
        """
        self._cau_hinh = cau_hinh if cau_hinh is not None else CauHinhDuAn()
        self._tap_asean = {
            str(ma).strip().upper()
            for ma in self._cau_hinh.pham_vi["asean_iso2"]
        }

    @staticmethod
    def _kiem_tra_khoa_duy_nhat(
        bang: pd.DataFrame,
        cac_cot_khoa: list[str],
        ten_nguon: str,
    ) -> None:
        """Dam bao cac cot khoa khong thieu va khong trung lap truoc khi merge.

        Ngoai le:
            DuLieuThuMucError: khi khoa chua gia tri thieu hoac co dong trung khoa.
        """
        if bang[cac_cot_khoa].isna().any().any():
            raise DuLieuThuMucError(
                f"Nguon '{ten_nguon}' co gia tri thieu tren khoa {cac_cot_khoa}."
            )
        if bool(bang.duplicated(subset=cac_cot_khoa).any()):
            raise DuLieuThuMucError(
                f"Nguon '{ten_nguon}' bi trung khoa {cac_cot_khoa}."
            )

    def _chuan_bi_openalex(self, openalex: pd.DataFrame) -> pd.DataFrame:
        """Kiem tra bang OpenAlex, doi ten nam -> nam_rut va xac nhan khoa duy nhat."""
        NguonDuLieu.kiem_tra_bang_hop_le(
            openalex, ["iso2", "nam", "tong_cong_bo"], "OpenAlex"
        )
        oa = openalex[["iso2", "nam", "tong_cong_bo"]].copy()
        oa["iso2"] = oa["iso2"].astype(str).str.strip().str.upper()

        so_nam = pd.to_numeric(oa["nam"], errors="coerce")
        if so_nam.isna().any() or ((so_nam % 1) != 0).any():
            raise DuLieuThuMucError("Cot 'nam' trong OpenAlex phai la so nguyen.")
        oa["nam_rut"] = so_nam.astype("int64")
        oa = oa.drop(columns=["nam"])

        so_cong_bo = pd.to_numeric(oa["tong_cong_bo"], errors="coerce")
        if so_cong_bo.isna().any() or (so_cong_bo < 0).any():
            raise DuLieuThuMucError(
                "Cot 'tong_cong_bo' trong OpenAlex phai la so khong am."
            )
        oa["tong_cong_bo"] = so_cong_bo.astype("int64")

        self._kiem_tra_khoa_duy_nhat(oa, ["iso2", "nam_rut"], "OpenAlex")
        return oa

    def _chuan_bi_worldbank(self, worldbank: pd.DataFrame) -> pd.DataFrame:
        """Kiem tra bang World Bank va xac nhan khoa iso2 duy nhat."""
        cot_wb = ["iso2", "ten_wb", "khu_vuc", "nhom_thu_nhap"]
        NguonDuLieu.kiem_tra_bang_hop_le(worldbank, cot_wb, "World Bank")
        wb = worldbank[cot_wb].copy()
        wb["iso2"] = wb["iso2"].astype(str).str.strip().str.upper()
        wb = wb[wb["iso2"] != ""].copy()
        if wb.empty:
            raise DuLieuRongError("Bang World Bank khong co ma iso2 hop le.")

        for ten_cot in ("ten_wb", "khu_vuc", "nhom_thu_nhap"):
            wb[ten_cot] = (
                wb[ten_cot].where(wb[ten_cot].notna(), "").astype(str).str.strip()
            )
        self._kiem_tra_khoa_duy_nhat(wb, ["iso2"], "World Bank")
        return wb

    def ghep(
        self,
        bai_nuoc: pd.DataFrame,
        openalex: pd.DataFrame,
        worldbank: pd.DataFrame,
    ) -> pd.DataFrame:
        """Ghep left merge OpenAlex va World Bank vao bang bai_nuoc, giu nguyen so dong.

        Tham so:
            bai_nuoc: bang bai rut da lam sach va no theo tung quoc gia.
            openalex: bang tong cong bo theo (iso2, nam) tu NapOpenAlex.
            worldbank: bang danh muc 217 nen kinh te tu NapWorldBank.

        Tra ve:
            Bang hoan chinh co du cot cua A, B, C kem co `la_asean` va hai bang
            tham chieu gan trong `attrs` ('openalex', 'worldbank').

        Ngoai le:
            DuLieuRongError: khi bat ky bang dau vao nao rong.
            ThieuCotError: khi thieu cot khoa can thiet de ghep.
            DuLieuThuMucError: khi khoa ben phai bi trung hoac so dong bi thay doi.
        """
        NguonDuLieu.kiem_tra_bang_hop_le(
            bai_nuoc, ["Record ID", "iso2", "nam_rut"], "bai_nuoc"
        )
        trai = bai_nuoc.copy(deep=True)
        trai["iso2"] = trai["iso2"].astype(str).str.strip().str.upper()
        so_nam_trai = pd.to_numeric(trai["nam_rut"], errors="coerce")
        if so_nam_trai.isna().any() or ((so_nam_trai % 1) != 0).any():
            raise DuLieuThuMucError("Cot 'nam_rut' trong bai_nuoc phai la so nguyen.")
        trai["nam_rut"] = so_nam_trai.astype("int64")

        oa = self._chuan_bi_openalex(openalex)
        wb = self._chuan_bi_worldbank(worldbank)

        so_dong_goc = len(trai)
        ghep_oa = trai.merge(
            oa,
            on=["iso2", "nam_rut"],
            how="left",
            validate="many_to_one",
        )
        if len(ghep_oa) != so_dong_goc:
            raise DuLieuThuMucError(
                "Phep left merge voi OpenAlex lam thay doi so dong bai_nuoc."
            )
        ghep_oa["tong_cong_bo"] = ghep_oa["tong_cong_bo"].astype("Int64")

        mat_na_thieu_oa = ghep_oa["tong_cong_bo"].isna()
        cap_thieu_oa = (
            ghep_oa.loc[mat_na_thieu_oa, ["iso2", "nam_rut"]]
            .drop_duplicates()
            .sort_values(["iso2", "nam_rut"])
            .to_dict("records")
        )
        _LOGGER.info(
            "Left merge bai_nuoc x OpenAlex: len_trai=%d, len_phai=%d, "
            "len_ket_qua=%d, so_dong_thieu_mau_so=%d, cap_thieu=%s.",
            so_dong_goc,
            len(oa),
            len(ghep_oa),
            int(mat_na_thieu_oa.sum()),
            cap_thieu_oa,
        )

        hoan_chinh = ghep_oa.merge(
            wb,
            on="iso2",
            how="left",
            validate="many_to_one",
        )
        if len(hoan_chinh) != so_dong_goc:
            raise DuLieuThuMucError(
                "Phep left merge voi World Bank lam thay doi so dong bai_nuoc."
            )

        mat_na_thieu_wb = hoan_chinh["ten_wb"].isna()
        ma_ngoai_wb = sorted(
            hoan_chinh.loc[mat_na_thieu_wb, "iso2"].dropna().unique().tolist()
        )
        _LOGGER.info(
            "Left merge (A+B) x World Bank: len_trai=%d, len_phai=%d, "
            "len_ket_qua=%d, so_dong_ngoai_wb=%d, so_ma_ngoai_wb=%d, ma=%s.",
            len(ghep_oa),
            len(wb),
            len(hoan_chinh),
            int(mat_na_thieu_wb.sum()),
            len(ma_ngoai_wb),
            ma_ngoai_wb,
        )

        hoan_chinh["la_asean"] = hoan_chinh["iso2"].isin(self._tap_asean)
        hoan_chinh.attrs["openalex"] = openalex.copy(deep=True)
        hoan_chinh.attrs["worldbank"] = worldbank.copy(deep=True)
        return hoan_chinh

    def __repr__(self) -> str:
        """Chuoi bieu dien doi tuong BoGhepNguon kem so nuoc ASEAN trong cau hinh.

        Tra ve:
            Chuoi mo ta BoGhepNguon(so_nuoc_asean=...).
        """
        return f"{type(self).__name__}(so_nuoc_asean={len(self._tap_asean)})"


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Ham vo mong lam sach bang Retraction Watch theo cau hinh mac dinh.

    Tham so:
        df: bang du lieu tho Retraction Watch.

    Tra ve:
        Bang bai_nuoc da lam sach, khong lam thay doi bang `df` truyen vao.

    Ngoai le:
        DuLieuRongError: khi bang dau vao rong hoac khong con dong hop le.
        ThieuCotError: khi bang thieu cot bat buoc.
        DuLieuThuMucError: khi cot bat buoc toan gia tri thieu.
    """
    return BoLamSach().lam_sach(df)


def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
    """Ham vo mong thong ke so luong 4 nhom khuyet tat da xu ly khi lam sach.

    Tham so:
        truoc: bang du lieu tho truoc khi lam sach.
        sau: bang du lieu sau khi lam sach.

    Tra ve:
        Tu dien co dung 4 khoa: 'gia_tri_thieu', 'ban_ghi_trung',
        'kieu_sai', 'danh_muc_chuan_hoa'.

    Ngoai le:
        DuLieuRongError: khi bang `truoc` hoac `sau` rong.
        ThieuCotError: khi bang `truoc` thieu cot bat buoc.
    """
    return BoLamSach().thong_ke(truoc, sau)
