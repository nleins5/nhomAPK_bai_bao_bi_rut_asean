import logging

import numpy as np
import pandas as pd

from .cau_hinh import CauHinhDuAn
from .lop_co_so import CachDem, DuLieuKhongHopLeError, DuLieuRongError, ThieuCotError


def _cau_hinh_phan_tich() -> dict:
    cau_hinh = CauHinhDuAn()
    cac_muc = ("pham_vi", "lam_sach", "ten_hien_thi_nhom_ly_do",
               "nhom_ly_do_loai_tru_khi_xep_hang", "bieu_do")
    return {muc: cau_hinh.lay_muc(muc) for muc in cac_muc}


def _kiem_tra_cot(df, cot, ten_bang):
    thieu = [ten for ten in cot if ten not in df.columns]
    if thieu:
        raise ThieuCotError(f"{ten_bang} thieu cot: {', '.join(thieu)}")


def _chia(an_so, mau_so, he_so=1):
    tu = np.asarray(an_so, dtype=float)
    mau = np.asarray(mau_so, dtype=float)
    ket_qua = np.full(tu.shape, np.nan)
    np.divide(tu * he_so, mau, out=ket_qua, where=np.isfinite(mau) & (mau > 0))
    return ket_qua


class DemNguyen(CachDem):
    """Ghi nhan mot bai cho moi quoc gia cua bai."""

    def tinh(self, so_quoc_gia: pd.Series) -> pd.Series:
        """Gan trong so 1.
        Tham so:
            so_quoc_gia: day so quoc gia cua tung bai.
        Tra ve:
            Day cac so 1 co cung chi so.
        """
        return pd.Series(1, index=so_quoc_gia.index)


class DemPhanSo(CachDem):
    """Chia moi bai deu cho cac quoc gia cua bai."""

    def tinh(self, so_quoc_gia: pd.Series) -> pd.Series:
        """Gan trong so 1/k.
        Tham so:
            so_quoc_gia: day so k cua tung bai, da kiem tra duong.
        Tra ve:
            Day trong so phan so.
        """
        return 1 / so_quoc_gia


class PhanTichRutBai:
    """Tong hop bai rut, ty le, ly do va do tre theo cau hinh."""

    def __init__(self, cau_hinh: dict):
        self._pham_vi = cau_hinh["pham_vi"]
        self._so_ngay_mot_thang = cau_hinh["lam_sach"]["so_ngay_mot_thang"]
        self._tach_ly_do = cau_hinh["lam_sach"]["bieu_thuc_tach_danh_sach"]
        self._asean = self._pham_vi["asean_iso2"]
        self._ky = [self._pham_vi["ky_1"], self._pham_vi["ky_2"]]
        self._nhom = [
            nhom for nhom in cau_hinh["ten_hien_thi_nhom_ly_do"]
            if nhom not in cau_hinh["nhom_ly_do_loai_tru_khi_xep_hang"]
        ]

    def _bai_nuoc(self, df):
        df = df.rename(columns={"Record ID": "ma_bai", "so_quoc_gia_bai": "so_nuoc"})
        cot = ["ma_bai", "iso2", "nam_rut", "so_nuoc"]
        _kiem_tra_cot(df, cot, "bai_nuoc")
        if df.empty:
            raise DuLieuRongError("bai_nuoc rong")
        bai = df.copy()
        bai.attrs.clear()
        nam = pd.to_numeric(bai["nam_rut"], errors="coerce")
        so_nuoc = pd.to_numeric(bai["so_nuoc"], errors="coerce")
        if (nam.isna() | ~np.isfinite(nam) | (nam % 1 != 0)).any():
            raise DuLieuKhongHopLeError("nam_rut phai la so nguyen")
        if (so_nuoc.isna() | ~np.isfinite(so_nuoc) | (so_nuoc < 1)
                | (so_nuoc % 1 != 0)).any():
            raise DuLieuKhongHopLeError("so_nuoc phai la so nguyen duong")
        if bai[["ma_bai", "iso2"]].isna().any().any():
            raise DuLieuKhongHopLeError("ma_bai va iso2 khong duoc thieu")
        bai["nam_rut"] = nam.astype(int)
        bai["so_nuoc"] = so_nuoc
        nhom = bai.groupby("ma_bai", dropna=False)
        khong_nhat_quan = (nhom[["nam_rut", "so_nuoc"]].nunique() > 1).any().any()
        if khong_nhat_quan:
            raise DuLieuKhongHopLeError("nam_rut hoac so_nuoc khong nhat quan theo ma_bai")
        bai["dem_nguyen"] = DemNguyen().tinh(so_nuoc)
        bai["dem_phan_so"] = DemPhanSo().tinh(so_nuoc)
        return bai

    def _tach_nhom_ly_do(self, bang):
        import re

        def tach(gia_tri):
            if isinstance(gia_tri, str):
                return [ten.strip() for ten in re.split(self._tach_ly_do, gia_tri)
                        if ten.strip()]
            return gia_tri

        bang = bang.copy()
        bang["nhom_ly_do"] = bang["nhom_ly_do"].map(tach)
        return bang.explode("nhom_ly_do")

    def _them_ky(self, df):
        df["ky"] = pd.Series(pd.NA, index=df.index, dtype="Int64")
        for i, (dau, cuoi) in enumerate(self._ky, start=1):
            df.loc[df["nam_rut"].between(dau, cuoi), "ky"] = i
        return df[df["ky"].notna()].copy()

    def _doc_bang_tham_chieu(self, df):
        oa = df.attrs.get("openalex")
        wb = df.attrs.get("worldbank")
        if not isinstance(oa, pd.DataFrame) or not isinstance(wb, pd.DataFrame):
            raise DuLieuKhongHopLeError("Can hai bang trong df.attrs: openalex, worldbank")
        _kiem_tra_cot(oa, ["iso2", "nam", "tong_cong_bo"], "OpenAlex")
        _kiem_tra_cot(wb, ["iso2", "nhom_thu_nhap"], "World Bank")
        oa = oa[["iso2", "nam", "tong_cong_bo"]].rename(columns={"nam": "nam_rut"}).copy()
        wb = wb[["iso2", "nhom_thu_nhap"]].copy()
        oa.attrs.clear()
        wb.attrs.clear()
        oa["nam_rut"] = pd.to_numeric(oa["nam_rut"], errors="coerce")
        nam = oa["nam_rut"]
        if (nam.isna() | ~np.isfinite(nam) | (nam % 1 != 0)).any():
            raise DuLieuKhongHopLeError("OpenAlex co nam khong hop le")
        oa["nam_rut"] = nam.astype(int)
        for bang, khoa, ten in ((oa, ["iso2", "nam_rut"], "OpenAlex"),
                                (wb, ["iso2"], "World Bank")):
            if bang[khoa].isna().any().any() or bang.duplicated(khoa).any():
                raise DuLieuKhongHopLeError(f"{ten} co khoa rong hoac trung: {khoa}")
        so = pd.to_numeric(oa["tong_cong_bo"], errors="coerce")
        oa["tong_cong_bo"] = so.where(np.isfinite(so) & (so > 0))
        return oa, wb

    def _bang_nam(self, df, bai):
        oa, wb = self._doc_bang_tham_chieu(df)
        khoa = ["iso2", "nam_rut"]
        dem = bai.drop_duplicates(["ma_bai", "iso2"]).groupby(khoa, as_index=False)[
            ["dem_nguyen", "dem_phan_so"]
        ].sum()
        nam = range(self._pham_vi["nam_bat_dau"], self._pham_vi["nam_ket_thuc"] + 1)
        luoi = pd.MultiIndex.from_product([self._asean, nam], names=khoa).to_frame(index=False)
        luoi = pd.concat([luoi, oa[khoa], dem[khoa]], ignore_index=True).drop_duplicates()
        bang = luoi.merge(oa, on=khoa, how="left", validate="one_to_one")
        bang = self._them_ky(bang)
        bang = bang.merge(dem, on=khoa, how="left", validate="one_to_one")
        bang[["dem_nguyen", "dem_phan_so"]] = bang[["dem_nguyen", "dem_phan_so"]].fillna(0)
        bang["dem_nguyen"] = bang["dem_nguyen"].astype(int)
        bang = bang.merge(wb, on="iso2", how="left", validate="many_to_one")
        log = logging.getLogger(__name__)
        thieu_mau = bang["tong_cong_bo"].isna()
        log.info("Thieu mau so OpenAlex: %s", bang.loc[thieu_mau, khoa].to_dict("records"))
        thieu_wb = bang.loc[bang["nhom_thu_nhap"].isna(), "iso2"].unique().tolist()
        log.info("Ma khong co nhom thu nhap World Bank (%s): %s", len(thieu_wb), thieu_wb)
        return bang

    def _gop_ty_le(self, bang, theo):
        nhom = bang.groupby(theo, as_index=False, dropna=False)
        ket_qua = nhom.agg(
            dem_nguyen=("dem_nguyen", "sum"),
            dem_phan_so=("dem_phan_so", "sum"),
            tong_cong_bo=("tong_cong_bo", "sum"),
            so_cap=("tong_cong_bo", "size"),
            so_cap_co_mau=("tong_cong_bo", "count"),
        )
        du_mau = ket_qua["so_cap"] == ket_qua["so_cap_co_mau"]
        ket_qua["tong_cong_bo"] = ket_qua["tong_cong_bo"].where(du_mau)
        for cach_dem in ("dem_nguyen", "dem_phan_so"):
            ket_qua[f"ty_le_{cach_dem}"] = _chia(
                ket_qua[cach_dem], ket_qua["tong_cong_bo"], self._pham_vi["he_so_ty_le"]
            )
        return ket_qua

    def tong_hop(self, df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
        """Tong hop so lieu theo cac cot chi dinh.
        Tham so:
            df: bang bai-nuoc da lam sach va hai bang tham chieu.
            theo: danh sach cot nhom.
        Tra ve:
            Bang dem bai, kem ty le neu nhom theo khoa nuoc, nam, ky hoac thu nhap.
        Ngoai le:
            ThieuCotError: khi bang thieu cot.
            DuLieuRongError: khi bang bai-nuoc rong.
            DuLieuKhongHopLeError: khi du lieu khong hop le.
        """
        if not theo or len(theo) != len(set(theo)):
            raise DuLieuKhongHopLeError("theo phai co ten cot va khong trung")
        bai = self._them_ky(self._bai_nuoc(df))
        cot_khoa = {"iso2", "nam_rut", "ky", "nhom_thu_nhap"}
        if set(theo) <= cot_khoa:
            return self._gop_ty_le(self._bang_nam(df, bai), theo)
        _kiem_tra_cot(bai, theo, "bai_nuoc")
        if "nhom_ly_do" in theo:
            bai = self._tach_nhom_ly_do(bai)
        bai = bai.drop_duplicates(list(dict.fromkeys(["ma_bai", "iso2", *theo])))
        return bai.groupby(theo, as_index=False, dropna=False)[
            ["dem_nguyen", "dem_phan_so"]
        ].sum()

    def _ly_do(self, bai):
        _kiem_tra_cot(bai, ["nhom_ly_do"], "bai_nuoc")
        ly_do = self._tach_nhom_ly_do(bai[["ma_bai", "ky", "nhom_ly_do"]])
        ly_do = ly_do[ly_do["nhom_ly_do"].isin(self._nhom)]
        ly_do = ly_do.drop_duplicates(["ma_bai", "ky", "nhom_ly_do"])
        mau = ly_do.groupby("ky")["ma_bai"].nunique()
        tu = ly_do.groupby(["ky", "nhom_ly_do"]).size()
        luoi = pd.MultiIndex.from_product([[1, 2], self._nhom], names=["ky", "nhom_ly_do"])
        bang = tu.reindex(luoi, fill_value=0).rename("so_bai").reset_index()
        bang["ty_trong"] = _chia(bang["so_bai"], bang["ky"].map(mau), 100)
        return bang

    def _do_tre(self, bai):
        _kiem_tra_cot(bai, ["do_tre_thang"], "bai_nuoc")
        tre = pd.to_numeric(bai["do_tre_thang"], errors="coerce")
        hop_le = bai.loc[np.isfinite(tre) & (tre >= 0), ["ma_bai", "iso2", "ky"]].copy()
        hop_le["do_tre_thang"] = tre.loc[hop_le.index].to_numpy()
        hop_le = hop_le.drop_duplicates(["ma_bai", "iso2"])
        nhom = hop_le.groupby(["iso2", "ky"])["do_tre_thang"]
        bang = nhom.agg(so_bai="size", trung_vi_thang="median").reset_index()
        q1 = nhom.quantile(0.25).rename("q1_thang").reset_index()
        q3 = nhom.quantile(0.75).rename("q3_thang").reset_index()
        bang = bang.merge(q1, on=["iso2", "ky"]).merge(q3, on=["iso2", "ky"])
        bang["iqr_thang"] = bang["q3_thang"] - bang["q1_thang"]
        return hop_le, bang

    def cac_bang(self, df: pd.DataFrame) -> dict[str, pd.DataFrame]:
        """Tao cac bang phuc vu bao cao va bieu do.
        Tham so:
            df: bang bai-nuoc va hai bang tham chieu.
        Tra ve:
            Cac bang ty le, xep hang, ly do va do tre.
        Ngoai le:
            DuAnError: khi dau vao khong hop le.
        """
        bai = self._them_ky(self._bai_nuoc(df)).reset_index(drop=True)
        bang = self._bang_nam(df, bai)
        asean = bang[bang["iso2"].isin(self._asean)]
        bai_asean = bai[bai["iso2"].isin(self._asean)]
        xep_hang = self._gop_ty_le(asean, ["iso2", "ky"])
        thay_doi = xep_hang[["iso2"]].drop_duplicates().set_index("iso2")
        for cach_dem in ("dem_nguyen", "dem_phan_so"):
            cot = f"ty_le_{cach_dem}"
            xep_hang[f"hang_{cach_dem}"] = xep_hang.groupby("ky")[cot].rank(
                ascending=False, method="min"
            ).astype("Int64")
            hai_ky = xep_hang.pivot(index="iso2", columns="ky", values=cot)
            hai_ky = hai_ky.reindex(index=thay_doi.index, columns=[1, 2])
            thay_doi[f"he_so_{cach_dem}"] = _chia(hai_ky[2], hai_ky[1])
        vn = self._pham_vi["quoc_gia_trong_tam"]
        do_tre, tom_tat = self._do_tre(bai_asean)
        thu_nhap = bang[bang["nhom_thu_nhap"].notna()]
        return {
            "xep_hang": xep_hang,
            "thay_doi": thay_doi.reset_index(),
            "theo_nam_asean": self._gop_ty_le(asean, ["nam_rut"]),
            "theo_nam_vn": self._gop_ty_le(asean[asean["iso2"] == vn], ["nam_rut"]),
            "asean_theo_ky": self._gop_ty_le(asean, ["ky"]),
            "thu_nhap": self._gop_ty_le(thu_nhap, ["nhom_thu_nhap", "ky"]),
            "quoc_gia": bang[["iso2", "nhom_thu_nhap"]].drop_duplicates(),
            "ly_do": self._ly_do(bai_asean),
            "do_tre": do_tre,
            "tom_tat_do_tre": tom_tat,
        }

    def tra_loi(self, df: pd.DataFrame) -> dict[str, object]:
        """Lay so lieu tra loi cau hoi cua nhom.
        Tham so:
            df: bang bai-nuoc va hai bang tham chieu.
        Tra ve:
            Cac gia tri co the ghi vao ket_qua cua tom_tat.json.
        Ngoai le:
            DuAnError: khi dau vao khong hop le.
        """
        bang = self.cac_bang(df)
        vn = self._pham_vi["quoc_gia_trong_tam"]
        hang = bang["xep_hang"].set_index(["iso2", "ky"])
        thay_doi = bang["thay_doi"].set_index("iso2")
        ly_do = bang["ly_do"].pivot(index="nhom_ly_do", columns="ky", values="ty_trong")
        muc_tang = (ly_do[2] - ly_do[1]).dropna()
        muc_tang = muc_tang[muc_tang > 0]
        ket_qua = {}
        for cach_dem in ("dem_nguyen", "dem_phan_so"):
            for ky in (1, 2):
                gia_tri = hang.loc[(vn, ky), f"hang_{cach_dem}"]
                ket_qua[f"hang_vn_{cach_dem}_ky_{ky}"] = (
                    int(gia_tri) if pd.notna(gia_tri) else None
                )
            gia_tri = thay_doi.loc[vn, f"he_so_{cach_dem}"]
            ket_qua[f"he_so_vn_{cach_dem}"] = float(gia_tri) if pd.notna(gia_tri) else None
        ket_qua["ly_do_tang_nhat"] = str(muc_tang.idxmax()) if not muc_tang.empty else None
        ket_qua["muc_tang_diem_phan_tram"] = (
            float(muc_tang.max()) if not muc_tang.empty else None
        )
        tre_vn = bang["do_tre"][bang["do_tre"]["iso2"] == vn]
        asean = bang["asean_theo_ky"].set_index("ky")
        for cach_dem in ("dem_nguyen", "dem_phan_so"):
            ty_le = asean[f"ty_le_{cach_dem}"].reindex([1, 2])
            he_so = _chia(ty_le.iloc[1:], ty_le.iloc[:1])[0]
            ket_qua[f"he_so_asean_{cach_dem}"] = float(he_so) if pd.notna(he_so) else None
        for ky in (1, 2):
            tre = tre_vn.loc[tre_vn["ky"] == ky, "do_tre_thang"]
            ket_qua[f"do_tre_vn_trung_vi_thang_ky_{ky}"] = (
                float(tre.median()) if not tre.empty else None
            )
            ket_qua[f"do_tre_vn_trung_vi_ngay_ky_{ky}"] = (
                None if tre.empty else float(tre.median()) * self._so_ngay_mot_thang
            )
        return ket_qua


def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Tong hop so lieu theo cac cot duoc chi dinh.
    Tham so:
        df: bang du lieu da lam sach.
        theo: danh sach ten cot dung de nhom.
    Tra ve:
        Bang moi, moi dong la mot nhom, kem cac so lieu tong hop.
    Ngoai le:
        DuAnError: khi du lieu hoac cau hinh khong hop le.
    """
    return PhanTichRutBai(_cau_hinh_phan_tich()).tong_hop(df, theo)


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """Tra loi cac cau hoi phan tich cua nhom.
    Tham so:
        df: bang du lieu da lam sach.
    Tra ve:
        Tu dien so lieu chinh.
    Ngoai le:
        DuAnError: khi du lieu hoac cau hinh khong hop le.
    """
    return PhanTichRutBai(_cau_hinh_phan_tich()).tra_loi(df)
