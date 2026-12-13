import logging
import re

import numpy as np
import pandas as pd

from .cau_hinh import CauHinhDuAn
from .lop_co_so import CachDem, DuLieuKhongHopLeError, DuLieuRongError, ThieuCotError

CAC_MUC_CAU_HINH = ["pham_vi", "lam_sach", "ten_hien_thi_nhom_ly_do",
                    "nhom_ly_do_loai_tru_khi_xep_hang", "bieu_do"]
# Nhom theo cac cot nay thi tinh duoc ty le (co mau so OpenAlex)
COT_CO_MAU_SO = ["iso2", "nam_rut", "ky", "nhom_thu_nhap"]
CAC_CACH_DEM = ["dem_nguyen", "dem_phan_so"]

log = logging.getLogger(__name__)


# =====================================================================
#  Ham phu
# =====================================================================
def _cau_hinh_phan_tich() -> dict:
    """Doc cac muc cau hinh ma phan tich va bieu do can dung."""
    cau_hinh = CauHinhDuAn()
    ket_qua = {}
    for muc in CAC_MUC_CAU_HINH:
        ket_qua[muc] = cau_hinh.lay_muc(muc)
    return ket_qua


def _kiem_tra_cot(df, cac_cot, ten_bang):
    """Bao ThieuCotError neu bang thieu cot nao trong cac_cot."""
    thieu = [cot for cot in cac_cot if cot not in df.columns]
    if len(thieu) > 0:
        raise ThieuCotError(f"{ten_bang} thieu cot: {', '.join(thieu)}")


def _khong_phai_so_nguyen(day):
    """True neu day co o thieu, gia tri vo cung hoac so co phan le."""
    return bool(day.isna().any() or (~np.isfinite(day)).any() or (day % 1 != 0).any())


def _chia(tu, mau, he_so=1):
    """Chia tung phan tu; mau so thieu hoac khong duong thi ket qua la NaN."""
    tu = np.array(tu, dtype=float)
    mau = np.array(mau, dtype=float)
    mau = np.where(mau > 0, mau, np.nan)
    return tu * he_so / mau


def _so_hoac_none(gia_tri, kieu=float):
    """Doi sang int/float de ghi JSON; gia tri thieu thi tra None."""
    if pd.isna(gia_tri):
        return None
    return kieu(gia_tri)


# =====================================================================
#  Hai cach dem
# =====================================================================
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


# =====================================================================
#  Lop phan tich
# =====================================================================
class PhanTichRutBai:
    """Tong hop bai rut, ty le, ly do va do tre theo cau hinh."""

    def __init__(self, cau_hinh: dict) -> None:
        """Khoi tao bo phan tich tu cac muc cau hinh.

        Tham so:
            cau_hinh: tu dien cac muc cua cau_hinh.yaml (pham_vi, lam_sach,
                ten_hien_thi_nhom_ly_do, nhom_ly_do_loai_tru_khi_xep_hang).

        Ngoai le:
            KeyError: khi tu dien cau_hinh thieu muc can dung.
        """
        pham_vi = cau_hinh["pham_vi"]
        self._pham_vi = pham_vi
        self._asean = pham_vi["asean_iso2"]
        self._vn = pham_vi["quoc_gia_trong_tam"]
        self._ky = [pham_vi["ky_1"], pham_vi["ky_2"]]
        self._he_so_ty_le = pham_vi["he_so_ty_le"]
        self._so_ngay_mot_thang = cau_hinh["lam_sach"]["so_ngay_mot_thang"]
        self._dau_tach_ly_do = cau_hinh["lam_sach"]["bieu_thuc_tach_danh_sach"]
        # Chi giu cac nhom ly do thuc chat
        loai_tru = cau_hinh["nhom_ly_do_loai_tru_khi_xep_hang"]
        self._nhom = [nhom for nhom in cau_hinh["ten_hien_thi_nhom_ly_do"]
                      if nhom not in loai_tru]

    # ------------------------------------------------------- doc dau vao
    def _bai_nuoc(self, df):
        """Kiem tra bang bai-nuoc va them hai cot trong so."""
        bai = df.rename(columns={"Record ID": "ma_bai", "so_quoc_gia_bai": "so_nuoc"})
        _kiem_tra_cot(bai, ["ma_bai", "iso2", "nam_rut", "so_nuoc"], "bai_nuoc")
        if len(bai) == 0:
            raise DuLieuRongError("bai_nuoc rong")
        bai = bai.copy()
        bai.attrs = {}

        bai["nam_rut"] = pd.to_numeric(bai["nam_rut"], errors="coerce")
        bai["so_nuoc"] = pd.to_numeric(bai["so_nuoc"], errors="coerce")
        if _khong_phai_so_nguyen(bai["nam_rut"]):
            raise DuLieuKhongHopLeError("nam_rut phai la so nguyen")
        if _khong_phai_so_nguyen(bai["so_nuoc"]) or (bai["so_nuoc"] < 1).any():
            raise DuLieuKhongHopLeError("so_nuoc phai la so nguyen duong")
        if bai["ma_bai"].isna().any() or bai["iso2"].isna().any():
            raise DuLieuKhongHopLeError("ma_bai va iso2 khong duoc thieu")
        bai["nam_rut"] = bai["nam_rut"].astype(int)

        # Mot bai chi co mot nam rut va mot so k
        theo_bai = bai.groupby("ma_bai").agg(so_nam=("nam_rut", "nunique"),
                                             so_k=("so_nuoc", "nunique"))
        if (theo_bai["so_nam"] > 1).any() or (theo_bai["so_k"] > 1).any():
            raise DuLieuKhongHopLeError("nam_rut hoac so_nuoc khong nhat quan theo ma_bai")

        bai["dem_nguyen"] = DemNguyen().tinh(bai["so_nuoc"])
        bai["dem_phan_so"] = DemPhanSo().tinh(bai["so_nuoc"])
        return bai

    def _them_ky(self, df):
        """Them cot ky (1 hoac 2) va bo cac dong nam ngoai hai ky."""
        df = df.copy()
        df["ky"] = 0
        for so_ky, (dau, cuoi) in enumerate(self._ky, start=1):
            df.loc[df["nam_rut"].between(dau, cuoi), "ky"] = so_ky
        return df[df["ky"] > 0].copy()

    def _tach_nhom_ly_do(self, bang):
        """Moi dong chi giu mot nhom ly do (bai co 3 nhom thanh 3 dong)."""
        bang = bang.reset_index(drop=True)
        vi_tri = []
        cac_nhom = []
        for i, gia_tri in zip(bang.index, bang["nhom_ly_do"]):
            if isinstance(gia_tri, str):
                danh_sach = [ten.strip() for ten in re.split(self._dau_tach_ly_do, gia_tri)]
                danh_sach = [ten for ten in danh_sach if ten != ""]
            elif isinstance(gia_tri, list):
                danh_sach = gia_tri
            else:
                danh_sach = []
            if len(danh_sach) == 0:
                danh_sach = [np.nan]
            for ten in danh_sach:
                vi_tri.append(i)
                cac_nhom.append(ten)
        ket_qua = bang.loc[vi_tri].copy()
        ket_qua["nhom_ly_do"] = cac_nhom
        return ket_qua

    def _doc_bang_tham_chieu(self, df):
        """Lay bang OpenAlex va World Bank tu df.attrs, kiem tra khoa."""
        oa = df.attrs.get("openalex")
        wb = df.attrs.get("worldbank")
        if not isinstance(oa, pd.DataFrame) or not isinstance(wb, pd.DataFrame):
            raise DuLieuKhongHopLeError("Can hai bang trong df.attrs: openalex, worldbank")
        _kiem_tra_cot(oa, ["iso2", "nam", "tong_cong_bo"], "OpenAlex")
        _kiem_tra_cot(wb, ["iso2", "nhom_thu_nhap"], "World Bank")

        oa = oa[["iso2", "nam", "tong_cong_bo"]].rename(columns={"nam": "nam_rut"}).copy()
        wb = wb[["iso2", "nhom_thu_nhap"]].copy()
        oa.attrs = {}
        wb.attrs = {}

        oa["nam_rut"] = pd.to_numeric(oa["nam_rut"], errors="coerce")
        if _khong_phai_so_nguyen(oa["nam_rut"]):
            raise DuLieuKhongHopLeError("OpenAlex co nam khong hop le")
        oa["nam_rut"] = oa["nam_rut"].astype(int)
        # Moi cap nuoc-nam chi co mot mau so, moi nuoc chi co mot nhom thu nhap
        if oa["iso2"].isna().any() or oa.duplicated(["iso2", "nam_rut"]).any():
            raise DuLieuKhongHopLeError("OpenAlex co khoa rong hoac trung: ['iso2', 'nam_rut']")
        if wb["iso2"].isna().any() or wb.duplicated(["iso2"]).any():
            raise DuLieuKhongHopLeError("World Bank co khoa rong hoac trung: ['iso2']")

        # Mau so phai la so duong; con lai coi nhu thieu
        so = pd.to_numeric(oa["tong_cong_bo"], errors="coerce")
        hop_le = np.isfinite(so) & (so > 0)
        if not hop_le.all():
            so = so.astype(float)
            so[~hop_le] = np.nan
        oa["tong_cong_bo"] = so
        return oa, wb

    # ------------------------------------------------------- bang nuoc-nam
    def _bang_nam(self, df, bai):
        """Bang moi dong la mot cap nuoc-nam: so bai rut, mau so, nhom thu nhap."""
        oa, wb = self._doc_bang_tham_chieu(df)
        khoa = ["iso2", "nam_rut"]

        # Dem bai: moi cap bai-nuoc chi tinh mot lan
        dem = bai.drop_duplicates(["ma_bai", "iso2"]).groupby(khoa, as_index=False).agg(
            dem_nguyen=("dem_nguyen", "sum"), dem_phan_so=("dem_phan_so", "sum"))

        # Du 10 nuoc ASEAN x 16 nam, ke ca nam khong co bai rut
        cac_dong = []
        for ma in self._asean:
            for nam in range(self._pham_vi["nam_bat_dau"], self._pham_vi["nam_ket_thuc"] + 1):
                cac_dong.append({"iso2": ma, "nam_rut": nam})
        luoi = pd.concat([pd.DataFrame(cac_dong), oa[khoa], dem[khoa]])
        luoi = luoi.drop_duplicates()

        bang = luoi.merge(oa, on=khoa, how="left")
        bang = self._them_ky(bang)
        bang = bang.merge(dem, on=khoa, how="left")
        bang["dem_nguyen"] = bang["dem_nguyen"].fillna(0).astype(int)
        bang["dem_phan_so"] = bang["dem_phan_so"].fillna(0)
        bang = bang.merge(wb, on="iso2", how="left")

        thieu_mau = bang["tong_cong_bo"].isna()
        log.info("Thieu mau so OpenAlex: %s", bang.loc[thieu_mau, khoa].to_dict("records"))
        thieu_wb = bang.loc[bang["nhom_thu_nhap"].isna(), "iso2"].unique().tolist()
        log.info("Ma khong co nhom thu nhap World Bank (%s): %s", len(thieu_wb), thieu_wb)
        return bang

    def _gop_ty_le(self, bang, theo, bo_cap_thieu_mau=False):
        """Cong so bai va mau so theo nhom roi tinh ty le tren 10.000 cong bo.

        bo_cap_thieu_mau=False: nhom thieu mau so o bat ky cap nuoc-nam nao thi ty le NaN
        (dung cho tung nuoc). True: bo cac cap thieu mau so roi tinh tren phan con lai
        (dung cho nhom thu nhap gom hang tram nuoc).
        """
        ket_qua = bang.groupby(theo, as_index=False, dropna=False).agg(
            dem_nguyen=("dem_nguyen", "sum"),
            dem_phan_so=("dem_phan_so", "sum"),
            tong_cong_bo=("tong_cong_bo", "sum"),
            so_cap=("tong_cong_bo", "size"),
            so_cap_co_mau=("tong_cong_bo", "count"),
        )
        thieu_mau = ket_qua["so_cap"] != ket_qua["so_cap_co_mau"]
        if not bo_cap_thieu_mau:
            ket_qua.loc[thieu_mau, "tong_cong_bo"] = np.nan
            for cach_dem in CAC_CACH_DEM:
                ket_qua[f"ty_le_{cach_dem}"] = _chia(ket_qua[cach_dem], ket_qua["tong_cong_bo"],
                                                     self._he_so_ty_le)
            return ket_qua
        # Tu so chi cong tren cac cap co mau so de ty le khong bi thoi phong
        co_mau = bang[bang["tong_cong_bo"].notna()]
        tu_so = co_mau.groupby(theo, as_index=False, dropna=False)[CAC_CACH_DEM].sum()
        ket_qua = ket_qua.merge(tu_so, on=theo, how="left", suffixes=("", "_co_mau"))
        so_cap_bo = int((ket_qua["so_cap"] - ket_qua["so_cap_co_mau"]).sum())
        logging.getLogger(__name__).info(
            "Gop theo %s: bo %d cap nuoc-nam thieu mau so khi tinh ty le", theo, so_cap_bo)
        for cach_dem in CAC_CACH_DEM:
            ket_qua[f"ty_le_{cach_dem}"] = _chia(ket_qua[f"{cach_dem}_co_mau"],
                                                 ket_qua["tong_cong_bo"], self._he_so_ty_le)
        return ket_qua.drop(columns=[f"{cach_dem}_co_mau" for cach_dem in CAC_CACH_DEM])

    def tong_hop(self, df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
        """Tong hop so lieu theo cac cot chi dinh.
        Tham so:
            df: bang bai-nuoc da lam sach va hai bang tham chieu.
            theo: danh sach cot nhom.
        Tra ve:
            Bang dem bai, kem ty le neu nhom theo khoa nuoc, nam, ky hoac thu nhap.
            Khi nhom theo nhom_ly_do, moi bai chi tinh mot lan trong moi nhom.
        Ngoai le:
            ThieuCotError: khi bang thieu cot.
            DuLieuRongError: khi bang bai-nuoc rong.
            DuLieuKhongHopLeError: khi du lieu khong hop le.
        """
        if len(theo) == 0 or len(theo) != len(set(theo)):
            raise DuLieuKhongHopLeError("theo phai co ten cot va khong trung")
        bai = self._them_ky(self._bai_nuoc(df))

        if all(cot in COT_CO_MAU_SO for cot in theo):
            return self._gop_ty_le(self._bang_nam(df, bai), theo)

        _kiem_tra_cot(bai, theo, "bai_nuoc")
        cot_khac = [cot for cot in theo if cot not in ("ma_bai", "iso2")]
        if "nhom_ly_do" in theo:
            bai = self._tach_nhom_ly_do(bai)
            bai = bai.drop_duplicates(["ma_bai", "iso2"] + cot_khac)
            # Gom ve moi bai mot dong trong moi nhom, de khong dem trung ly do
            khoa_bai = ["ma_bai"] + [cot for cot in theo if cot != "ma_bai"]
            bai = bai.groupby(khoa_bai, as_index=False, dropna=False).agg(
                dem_phan_so=("dem_phan_so", "sum"))
            bai["dem_nguyen"] = 1
        else:
            bai = bai.drop_duplicates(["ma_bai", "iso2"] + cot_khac)

        return bai.groupby(theo, as_index=False, dropna=False).agg(
            dem_nguyen=("dem_nguyen", "sum"), dem_phan_so=("dem_phan_so", "sum"))

    # ------------------------------------------------------- ly do, do tre
    def _ly_do(self, bai):
        """Ty trong cua sau nhom ly do thuc chat trong moi ky."""
        _kiem_tra_cot(bai, ["nhom_ly_do"], "bai_nuoc")
        ly_do = self._tach_nhom_ly_do(bai[["ma_bai", "ky", "nhom_ly_do"]])
        ly_do = ly_do[ly_do["nhom_ly_do"].isin(self._nhom)]
        ly_do = ly_do.drop_duplicates(["ma_bai", "ky", "nhom_ly_do"])

        # Mau so: so bai co it nhat mot ly do thuc chat trong ky
        so_bai_ky = ly_do.groupby("ky")["ma_bai"].nunique().to_dict()
        so_bai_nhom = ly_do.groupby(["ky", "nhom_ly_do"]).size().to_dict()
        cac_dong = []
        for ky in [1, 2]:
            for nhom in self._nhom:
                so_bai = so_bai_nhom.get((ky, nhom), 0)
                mau = so_bai_ky.get(ky, 0)
                ty_trong = 100 * so_bai / mau if mau > 0 else np.nan
                cac_dong.append({"ky": ky, "nhom_ly_do": nhom,
                                 "so_bai": so_bai, "ty_trong": ty_trong})
        return pd.DataFrame(cac_dong)

    def _do_tre(self, bai):
        """Do tre hop le cua tung cap bai-nuoc va bang trung vi, IQR."""
        _kiem_tra_cot(bai, ["do_tre_thang"], "bai_nuoc")
        tre = pd.to_numeric(bai["do_tre_thang"], errors="coerce")
        hop_le = bai.loc[np.isfinite(tre) & (tre >= 0), ["ma_bai", "iso2", "ky"]].copy()
        hop_le["do_tre_thang"] = tre[hop_le.index]
        hop_le = hop_le.drop_duplicates(["ma_bai", "iso2"])

        bang = hop_le.groupby(["iso2", "ky"], as_index=False).agg(
            so_bai=("do_tre_thang", "size"),
            trung_vi_thang=("do_tre_thang", "median"),
            q1_thang=("do_tre_thang", lambda x: x.quantile(0.25)),
            q3_thang=("do_tre_thang", lambda x: x.quantile(0.75)),
        )
        bang["iqr_thang"] = bang["q3_thang"] - bang["q1_thang"]
        return hop_le, bang

    # ------------------------------------------------------- dau ra
    def cac_bang(self, df: pd.DataFrame) -> dict[str, pd.DataFrame]:
        """Tao cac bang phuc vu bao cao va bieu do.
        Tham so:
            df: bang bai-nuoc va hai bang tham chieu.
        Tra ve:
            Cac bang ty le, xep hang, ly do va do tre.
        Ngoai le:
            DuLieuThuMucError: khi dau vao khong hop le.
        """
        bai = self._them_ky(self._bai_nuoc(df)).reset_index(drop=True)
        bang = self._bang_nam(df, bai)
        asean = bang[bang["iso2"].isin(self._asean)]
        bai_asean = bai[bai["iso2"].isin(self._asean)]

        # Xep hang trong tung ky (1 = ty le cao nhat) va he so ky 2 / ky 1
        xep_hang = self._gop_ty_le(asean, ["iso2", "ky"])
        thay_doi = pd.DataFrame({"iso2": xep_hang["iso2"].unique()})
        for cach_dem in CAC_CACH_DEM:
            cot = f"ty_le_{cach_dem}"
            hang = xep_hang.groupby("ky")[cot].rank(ascending=False, method="min")
            xep_hang[f"hang_{cach_dem}"] = hang.astype("Int64")
            hai_ky = xep_hang.pivot(index="iso2", columns="ky", values=cot)
            for ky in [1, 2]:
                if ky not in hai_ky.columns:
                    hai_ky[ky] = np.nan
            thay_doi[f"he_so_{cach_dem}"] = _chia(thay_doi["iso2"].map(hai_ky[2]),
                                                  thay_doi["iso2"].map(hai_ky[1]))

        do_tre, tom_tat_do_tre = self._do_tre(bai_asean)
        thu_nhap = bang[bang["nhom_thu_nhap"].notna()]
        return {
            "xep_hang": xep_hang,
            "thay_doi": thay_doi,
            "theo_nam_asean": self._gop_ty_le(asean, ["nam_rut"]),
            "theo_nam_vn": self._gop_ty_le(asean[asean["iso2"] == self._vn], ["nam_rut"]),
            "asean_theo_ky": self._gop_ty_le(asean, ["ky"]),
            "thu_nhap": self._gop_ty_le(thu_nhap, ["nhom_thu_nhap", "ky"],
                                         bo_cap_thieu_mau=True),
            "quoc_gia": bang[["iso2", "nhom_thu_nhap"]].drop_duplicates(),
            "ly_do": self._ly_do(bai_asean),
            "do_tre": do_tre,
            "tom_tat_do_tre": tom_tat_do_tre,
        }

    def tra_loi(self, df: pd.DataFrame) -> dict[str, object]:
        """Lay so lieu tra loi cau hoi cua nhom.
        Tham so:
            df: bang bai-nuoc va hai bang tham chieu.
        Tra ve:
            Cac gia tri co the ghi vao ket_qua cua tom_tat.json.
        Ngoai le:
            DuLieuThuMucError: khi dau vao khong hop le.
        """
        bang = self.cac_bang(df)
        xep_hang = bang["xep_hang"]
        vn_thay_doi = bang["thay_doi"][bang["thay_doi"]["iso2"] == self._vn]
        ket_qua = {}

        # Cau 1, 2: hang cua Viet Nam va he so thay doi, theo hai cach dem
        for cach_dem in CAC_CACH_DEM:
            for ky in [1, 2]:
                dong = xep_hang[(xep_hang["iso2"] == self._vn) & (xep_hang["ky"] == ky)]
                hang = dong[f"hang_{cach_dem}"].iloc[0] if len(dong) > 0 else np.nan
                ket_qua[f"hang_vn_{cach_dem}_ky_{ky}"] = _so_hoac_none(hang, int)
            he_so = vn_thay_doi[f"he_so_{cach_dem}"].iloc[0] if len(vn_thay_doi) > 0 else np.nan
            ket_qua[f"he_so_vn_{cach_dem}"] = _so_hoac_none(he_so)

        # Cau 3: nhom ly do tang ty trong manh nhat (chi xet nhom co tang)
        ly_do = bang["ly_do"].pivot(index="nhom_ly_do", columns="ky", values="ty_trong")
        muc_tang = (ly_do[2] - ly_do[1]).dropna()
        muc_tang = muc_tang[muc_tang > 0]
        if len(muc_tang) > 0:
            ket_qua["ly_do_tang_nhat"] = str(muc_tang.idxmax())
            ket_qua["muc_tang_diem_phan_tram"] = float(muc_tang.max())
        else:
            ket_qua["ly_do_tang_nhat"] = None
            ket_qua["muc_tang_diem_phan_tram"] = None

        # He so thay doi cua ca khoi ASEAN
        asean = bang["asean_theo_ky"]
        for cach_dem in CAC_CACH_DEM:
            ty_le = dict(zip(asean["ky"], asean[f"ty_le_{cach_dem}"]))
            he_so = _chia([ty_le.get(2, np.nan)], [ty_le.get(1, np.nan)])[0]
            ket_qua[f"he_so_asean_{cach_dem}"] = _so_hoac_none(he_so)

        # Cau 4: do tre trung vi cua Viet Nam
        do_tre = bang["do_tre"]
        for ky in [1, 2]:
            tre = do_tre.loc[(do_tre["iso2"] == self._vn) & (do_tre["ky"] == ky), "do_tre_thang"]
            if len(tre) > 0:
                ket_qua[f"do_tre_vn_trung_vi_thang_ky_{ky}"] = float(tre.median())
                ket_qua[f"do_tre_vn_trung_vi_ngay_ky_{ky}"] = (
                    float(tre.median()) * self._so_ngay_mot_thang)
            else:
                ket_qua[f"do_tre_vn_trung_vi_thang_ky_{ky}"] = None
                ket_qua[f"do_tre_vn_trung_vi_ngay_ky_{ky}"] = None
        return ket_qua


# =====================================================================
#  Hai ham cong khai
# =====================================================================
def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Tong hop so lieu theo cac cot duoc chi dinh.
    Tham so:
        df: bang du lieu da lam sach.
        theo: danh sach ten cot dung de nhom.
    Tra ve:
        Bang moi, moi dong la mot nhom, kem cac so lieu tong hop.
    Ngoai le:
        DuLieuThuMucError: khi du lieu hoac cau hinh khong hop le.
    """
    return PhanTichRutBai(_cau_hinh_phan_tich()).tong_hop(df, theo)


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """Tra loi cac cau hoi phan tich cua nhom.
    Tham so:
        df: bang du lieu da lam sach.
    Tra ve:
        Tu dien so lieu chinh.
    Ngoai le:
        DuLieuThuMucError: khi du lieu hoac cau hinh khong hop le.
    """
    return PhanTichRutBai(_cau_hinh_phan_tich()).tra_loi(df)
