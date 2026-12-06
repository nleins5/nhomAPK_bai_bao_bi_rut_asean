from pathlib import Path
from textwrap import fill

import numpy as np
import pandas as pd
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from .lop_co_so import DuLieuKhongHopLeError
from .phan_tich import PhanTichRutBai, _cau_hinh_phan_tich


class VeBieuDo:
    """Xuat bon hinh cho cau hoi phan tich."""

    def __init__(self, cau_hinh: dict, phan_tich: PhanTichRutBai):
        self._cau_hinh = cau_hinh["bieu_do"]
        pham_vi = cau_hinh["pham_vi"]
        self._asean = pham_vi["asean_iso2"]
        self._ten = pham_vi["ten_hien_thi_asean"]
        self._vn = pham_vi["quoc_gia_trong_tam"]
        self._ky = [pham_vi["ky_1"], pham_vi["ky_2"]]
        self._ly_do = cau_hinh["ten_hien_thi_nhom_ly_do"]
        self._don_vi = f"Bài rút trên {pham_vi['he_so_ty_le']:,} công bố".replace(",", ".")
        self._mau = self._cau_hinh["bang_mau"]
        self._phan_tich = phan_tich

    def _hinh(self, rong, cao):
        hinh = Figure(figsize=(rong, cao), layout="constrained")
        FigureCanvasAgg(hinh)
        return hinh

    def _nhan_ky(self, ky):
        dau, cuoi = self._ky[ky - 1]
        return f"{dau}–{cuoi}"

    def _h1(self, bang):
        hinh = self._hinh(11, 7)
        cot = "ty_le_dem_nguyen"
        for ky, truc in enumerate(hinh.subplots(1, 2, sharex=True, sharey=True), 1):
            hang = bang["xep_hang"].query("ky == @ky").set_index("iso2").reindex(self._asean)
            wb = bang["quoc_gia"].set_index("iso2")["nhom_thu_nhap"]
            moc = bang["thu_nhap"].query("ky == @ky").set_index("nhom_thu_nhap")[cot]
            chuan = hang.index.map(wb).map(moc)
            truc.barh(range(len(hang)), hang[cot], color=self._mau[f"ky_{ky}"],
                      label="Tỷ lệ quốc gia")
            truc.scatter(chuan, range(len(hang)), marker="D", color=self._mau["nguong_wb"],
                         zorder=3, label="Chuẩn theo nhóm thu nhập")
            truc.set_yticks(range(len(hang)), [self._ten.get(ma, ma) for ma in hang.index])
            truc.set(xlim=(0, None), title=self._nhan_ky(ky), xlabel=self._don_vi)
            truc.legend(loc="best")
        hinh.suptitle("Tỷ lệ rút bài ở ASEAN và chuẩn nhóm thu nhập World Bank (đếm nguyên)")
        return hinh

    def _h2(self, bang):
        hinh = self._hinh(10, 5)
        truc = hinh.subplots()
        cot = "ty_le_dem_nguyen"
        for khoa, nhan, mau in (
            ("theo_nam_asean", "ASEAN (gồm Việt Nam)", self._mau["asean_khac"]),
            ("theo_nam_vn", "Việt Nam", self._mau["viet_nam"]),
        ):
            muc = bang[khoa]
            truc.plot(muc["nam_rut"], muc[cot], marker="o", label=nhan, color=mau)
        truc.axvline(self._ky[1][0] - 0.5, color="gray", linestyle="--", label="Ranh giới hai kỳ")
        truc.set(xlabel="Năm rút", ylabel=self._don_vi, ylim=(0, None),
                 title="Tỷ lệ rút bài theo năm (đếm nguyên)")
        truc.legend()
        return hinh

    def _h3(self, bang):
        hinh = self._hinh(10, 6)
        truc = hinh.subplots()
        ty_trong = bang["ly_do"].pivot(index="nhom_ly_do", columns="ky", values="ty_trong")
        ty_trong = ty_trong.reindex(columns=[1, 2])
        tang = (ty_trong[2] - ty_trong[1]).dropna()
        ten_tang = tang.idxmax() if not tang.empty and tang.max() > 0 else None
        vi_tri = np.arange(len(ty_trong))
        for ky, lech in ((1, -0.18), (2, 0.18)):
            truc.barh(vi_tri + lech, ty_trong[ky], height=0.35,
                      color=self._mau[f"ky_{ky}"], label=self._nhan_ky(ky))
        nhan = []
        for nhom in ty_trong.index:
            ten = fill(self._ly_do.get(nhom, nhom), 33)
            nhan.append(f"{ten} *" if nhom == ten_tang else ten)
        truc.set_yticks(vi_tri, nhan)
        truc.set(xlim=(0, 100), xlabel="% bài có ít nhất một lý do thực chất",
                 title="Sáu nhóm lý do rút bài ở ASEAN")
        truc.legend()
        ghi_chu = "Một bài có thể thuộc nhiều nhóm."
        if ten_tang is not None:
            ghi_chu += " * Nhóm tăng tỷ trọng mạnh nhất."
        truc.figure.supxlabel(ghi_chu)
        return hinh

    def _h4(self, bang):
        hinh = self._hinh(11, 7)
        tre = bang["do_tre"]
        for ky, truc in enumerate(hinh.subplots(1, 2, sharex=True, sharey=True), 1):
            vi_tri, cac_mau = [], []
            for i, ma in enumerate(self._asean):
                loc = (tre["ky"] == ky) & (tre["iso2"] == ma)
                mau = tre.loc[loc, "do_tre_thang"].to_numpy()
                if len(mau):
                    vi_tri.append(i)
                    cac_mau.append(mau)
            if cac_mau:
                truc.boxplot(cac_mau, positions=vi_tri, orientation="horizontal",
                             manage_ticks=False)
            truc.set_yticks(range(len(self._asean)), [self._ten.get(ma, ma) for ma in self._asean])
            truc.set(xlim=(0, None), ylim=(-0.5, len(self._asean) - 0.5),
                     xlabel="Tháng từ lúc đăng đến lúc rút", title=self._nhan_ky(ky))
        hinh.suptitle("Độ trễ rút bài ở ASEAN (vạch là trung vị, hộp là Q1–Q3)")
        return hinh

    def ve(self, df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
        """Tao bon bieu do PNG.
        Tham so:
            df: bang bai-nuoc va hai bang tham chieu.
            thu_muc_ra: thu muc chua cac PNG.
        Tra ve:
            Danh sach duong dan bon hinh.
        Ngoai le:
            DuAnError: khi du lieu hoac tep dau ra khong hop le.
        """
        bang = self._phan_tich.cac_bang(df)
        thu_muc = Path(thu_muc_ra)
        tep_ra = []
        try:
            thu_muc.mkdir(parents=True, exist_ok=True)
            for khoa, tao_hinh in (("h1", self._h1), ("h2", self._h2),
                                   ("h3", self._h3), ("h4", self._h4)):
                ten = self._cau_hinh["ten_tep"][khoa]
                if Path(ten).name != ten or Path(ten).suffix != ".png":
                    raise DuLieuKhongHopLeError("Ten hinh phai la ten tep PNG")
                tep = thu_muc / ten
                hinh = tao_hinh(bang)
                hinh.savefig(tep, dpi=max(150, self._cau_hinh["dpi"]))
                tep_ra.append(tep)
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
        DuAnError: khi dau vao hoac thu muc khong hop le.
    """
    cau_hinh = _cau_hinh_phan_tich()
    return VeBieuDo(cau_hinh, PhanTichRutBai(cau_hinh)).ve(df, thu_muc_ra)
