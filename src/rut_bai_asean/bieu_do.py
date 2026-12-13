from pathlib import Path
from textwrap import fill

import matplotlib

matplotlib.use("Agg")  # chi luu tep PNG, khong mo cua so

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .lop_co_so import DuLieuKhongHopLeError
from .phan_tich import PhanTichRutBai, _cau_hinh_phan_tich


class VeBieuDo:
    """Xuat bon hinh cho cau hoi phan tich."""

    def __init__(self, cau_hinh: dict, phan_tich: PhanTichRutBai) -> None:
        """Khoi tao bo ve bieu do.

        Tham so:
            cau_hinh: tu dien cac muc cua cau_hinh.yaml (pham_vi, bieu_do, ...).
            phan_tich: doi tuong PhanTichRutBai dung de tinh cac bang truoc khi ve.

        Ngoai le:
            KeyError: khi tu dien cau_hinh thieu muc can dung.
        """
        pham_vi = cau_hinh["pham_vi"]
        self._cau_hinh = cau_hinh["bieu_do"]
        self._mau = self._cau_hinh["bang_mau"]
        self._asean = pham_vi["asean_iso2"]
        self._ten_nuoc = pham_vi["ten_hien_thi_asean"]
        self._ky = [pham_vi["ky_1"], pham_vi["ky_2"]]
        self._ten_ly_do = cau_hinh["ten_hien_thi_nhom_ly_do"]
        he_so = f"{pham_vi['he_so_ty_le']:,}".replace(",", ".")
        self._don_vi = f"Bài rút trên {he_so} công bố"
        self._phan_tich = phan_tich

    def _nhan_ky(self, ky):
        """Nhan cua ky, vi du 2010–2017."""
        dau, cuoi = self._ky[ky - 1]
        return f"{dau}–{cuoi}"

    def _ten_cac_nuoc(self, cac_ma=None):
        """Ten hien thi cua cac nuoc, mac dinh theo thu tu cau hinh."""
        if cac_ma is None:
            cac_ma = self._asean
        return [self._ten_nuoc.get(ma, ma) for ma in cac_ma]

    def _thu_tu_theo_ty_le(self, xep_hang, cot):
        """Xep nuoc theo ty le ky 2 tang dan (cao nhat nam tren cung hinh)."""
        ky_2 = xep_hang[xep_hang["ky"] == 2].set_index("iso2")[cot]
        ky_2 = ky_2.reindex(self._asean)
        return ky_2.sort_values(na_position="first", kind="stable").index.tolist()

    def _h1(self, bang):
        """Hinh 1: ty le tung nuoc canh chuan nhom thu nhap, moi ky mot o."""
        fig, cac_truc = plt.subplots(1, 2, figsize=(11, 7), sharex=True, sharey=True,
                                     layout="constrained")
        cot = "ty_le_dem_nguyen"
        nhom_cua_nuoc = dict(zip(bang["quoc_gia"]["iso2"], bang["quoc_gia"]["nhom_thu_nhap"]))
        vi_tri = np.arange(len(self._asean))
        thu_tu = self._thu_tu_theo_ty_le(bang["xep_hang"], cot)
        for ky, truc in zip([1, 2], cac_truc):
            xep_hang = bang["xep_hang"][bang["xep_hang"]["ky"] == ky]
            ty_le = dict(zip(xep_hang["iso2"], xep_hang[cot]))
            thu_nhap = bang["thu_nhap"][bang["thu_nhap"]["ky"] == ky]
            chuan_nhom = dict(zip(thu_nhap["nhom_thu_nhap"], thu_nhap[cot]))

            ty_le_nuoc = [ty_le.get(ma, np.nan) for ma in thu_tu]
            chuan = [chuan_nhom.get(nhom_cua_nuoc.get(ma), np.nan) for ma in thu_tu]
            truc.barh(vi_tri, ty_le_nuoc, color=self._mau[f"ky_{ky}"], label="Tỷ lệ quốc gia")
            truc.scatter(chuan, vi_tri, marker="D", color=self._mau["nguong_wb"], zorder=3,
                         label="Chuẩn theo nhóm thu nhập")
            truc.set_yticks(vi_tri, self._ten_cac_nuoc(thu_tu))
            truc.set_xlim(0, None)
            truc.set_xlabel(self._don_vi)
            truc.set_title(self._nhan_ky(ky))
        # Chu giai dat ngoai o ve de khong che diem chuan
        cac_hinh_ve, cac_nhan = cac_truc[0].get_legend_handles_labels()
        fig.legend(cac_hinh_ve, cac_nhan, loc="outside lower center", ncols=2)
        fig.suptitle("Tỷ lệ rút bài ở ASEAN và chuẩn nhóm thu nhập World Bank "
                     "(đếm nguyên)")
        return fig

    def _h2(self, bang):
        """Hinh 2: ty le theo nam cua ca ASEAN va cua Viet Nam."""
        fig, truc = plt.subplots(figsize=(10, 5), layout="constrained")
        cot = "ty_le_dem_nguyen"
        asean = bang["theo_nam_asean"]
        vn = bang["theo_nam_vn"]
        truc.plot(asean["nam_rut"], asean[cot], marker="o", label="ASEAN (gồm Việt Nam)",
                  color=self._mau["asean_khac"])
        truc.plot(vn["nam_rut"], vn[cot], marker="o", label="Việt Nam",
                  color=self._mau["viet_nam"])
        nam_dau_ky_2 = self._ky[1][0]
        truc.axvline(nam_dau_ky_2 - 0.5, color="gray", linestyle="--", label="Ranh giới hai kỳ")
        truc.set_ylim(0, None)
        truc.set_xlabel("Năm rút")
        truc.set_ylabel(self._don_vi)
        truc.set_title("Tỷ lệ rút bài theo năm (đếm nguyên)")
        truc.legend()
        return fig

    def _h3(self, bang):
        """Hinh 3: ty trong sau nhom ly do o hai ky."""
        fig, truc = plt.subplots(figsize=(10, 6), layout="constrained")
        ty_trong = bang["ly_do"].pivot(index="nhom_ly_do", columns="ky", values="ty_trong")
        muc_tang = (ty_trong[2] - ty_trong[1]).dropna()
        nhom_tang_nhat = None
        if len(muc_tang) > 0 and muc_tang.max() > 0:
            nhom_tang_nhat = muc_tang.idxmax()

        vi_tri = np.arange(len(ty_trong))
        truc.barh(vi_tri - 0.18, ty_trong[1], height=0.35, color=self._mau["ky_1"],
                  label=self._nhan_ky(1))
        truc.barh(vi_tri + 0.18, ty_trong[2], height=0.35, color=self._mau["ky_2"],
                  label=self._nhan_ky(2))
        nhan = []
        for nhom in ty_trong.index:
            ten = fill(self._ten_ly_do.get(nhom, nhom), 33)
            if nhom == nhom_tang_nhat:
                ten = ten + " *"
            nhan.append(ten)
        truc.set_yticks(vi_tri, nhan)
        truc.set_xlim(0, 100)
        truc.set_xlabel("% bài có ít nhất một lý do thực chất")
        truc.set_title("Sáu nhóm lý do rút bài ở ASEAN")
        truc.legend()
        ghi_chu = "Một bài có thể thuộc nhiều nhóm."
        if nhom_tang_nhat is not None:
            ghi_chu = ghi_chu + " * Nhóm tăng tỷ trọng mạnh nhất."
        fig.supxlabel(ghi_chu)
        return fig

    def _h4(self, bang):
        """Hinh 4: hop phan bo do tre cua tung nuoc, moi ky mot o."""
        fig, cac_truc = plt.subplots(1, 2, figsize=(11, 7), sharex=True, sharey=True,
                                     layout="constrained")
        do_tre = bang["do_tre"]
        for ky, truc in zip([1, 2], cac_truc):
            vi_tri = []
            cac_day = []
            for i, ma in enumerate(self._asean):
                loc = (do_tre["ky"] == ky) & (do_tre["iso2"] == ma)
                day = do_tre.loc[loc, "do_tre_thang"].to_numpy()
                if len(day) > 0:  # nuoc khong co bai thi bo trong
                    vi_tri.append(i)
                    cac_day.append(day)
            if len(cac_day) > 0:
                truc.boxplot(cac_day, positions=vi_tri, orientation="horizontal",
                             manage_ticks=False)
            truc.set_yticks(range(len(self._asean)), self._ten_cac_nuoc())
            truc.set_xlim(0, None)
            truc.set_ylim(-0.5, len(self._asean) - 0.5)
            truc.set_xlabel("Tháng từ lúc đăng đến lúc rút")
            truc.set_title(self._nhan_ky(ky))
        fig.suptitle("Độ trễ rút bài ở ASEAN (vạch là trung vị, hộp là Q1–Q3)")
        return fig

    def ve(self, df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
        """Tao bon bieu do PNG.
        Tham so:
            df: bang bai-nuoc va hai bang tham chieu.
            thu_muc_ra: thu muc chua cac PNG.
        Tra ve:
            Danh sach duong dan bon hinh.
        Ngoai le:
            DuLieuThuMucError: khi du lieu hoac tep dau ra khong hop le.
        """
        bang = self._phan_tich.cac_bang(df)
        thu_muc = Path(thu_muc_ra)
        cac_hinh = {"h1": self._h1, "h2": self._h2, "h3": self._h3, "h4": self._h4}
        dpi = max(150, self._cau_hinh["dpi"])
        tep_ra = []
        try:
            thu_muc.mkdir(parents=True, exist_ok=True)
            for khoa, ham_ve in cac_hinh.items():
                ten = self._cau_hinh["ten_tep"][khoa]
                if Path(ten).name != ten or Path(ten).suffix != ".png":
                    raise DuLieuKhongHopLeError("Ten hinh phai la ten tep PNG")
                fig = ham_ve(bang)
                fig.savefig(thu_muc / ten, dpi=dpi)
                plt.close(fig)
                tep_ra.append(thu_muc / ten)
        except OSError as loi:
            raise DuLieuKhongHopLeError(f"Khong ghi duoc hinh vao {thu_muc}: {loi}") from loi
        return tep_ra


def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    """Ve cac bieu do tra loi cau hoi cua nhom.
    Tham so:
        df: bang bai-nuoc va hai bang tham chieu.
        thu_muc_ra: thu muc chua bieu do.
    Tra ve:
        Danh sach duong dan PNG.
    Ngoai le:
        DuLieuThuMucError: khi dau vao hoac thu muc khong hop le.
    """
    cau_hinh = _cau_hinh_phan_tich()
    return VeBieuDo(cau_hinh, PhanTichRutBai(cau_hinh)).ve(df, thu_muc_ra)
