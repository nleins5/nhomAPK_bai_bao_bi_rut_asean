"""Lop truu tuong NguonDuLieu va he thong ngoai le rieng cua du an."""

from abc import ABC, abstractmethod  # Tao lop truu tuong va phuong thuc bat buoc cai de
from pathlib import Path

import pandas as pd


class DuLieuThuMucError(Exception):
    """Ngoai le goc cho moi loi thuoc du an phan tich bai bao bi rut."""


class CauHinhError(DuLieuThuMucError):
    """Ngoai le khi tep cau_hinh.yaml thieu khoa hoac co gia tri khong hop le."""


class ThieuCotError(DuLieuThuMucError):
    """Ngoai le khi bang du lieu thieu mot hoac nhieu cot bat buoc."""


class DuLieuRongError(DuLieuThuMucError):
    """Ngoai le khi tep nguon hoac bang du lieu sau nap khong co dong nao."""


class LoiApiError(DuLieuThuMucError):
    """Ngoai le khi goi REST API hoac doc tep bo dem JSON that bai."""


class DuLieuKhongHopLeError(DuLieuThuMucError):
    """Ngoai le khi du lieu khong dat quy uoc phan tich."""


class CachDem(ABC):
    """Quy uoc gan trong so cho tung cap bai va quoc gia."""

    @abstractmethod
    def tinh(self, so_quoc_gia: pd.Series) -> pd.Series:
        """Tra trong so cua tung dong.
        Tham so:
            so_quoc_gia: so quoc gia khac nhau cua moi bai.
        Tra ve:
            Day trong so theo thu tu dau vao.
        """
        ...


class NguonDuLieu(ABC):
    """Lop truu tuong dinh nghia giao dien chung cho moi bo nap nguon du lieu."""

    def __init__(self, ten_nguon: str) -> None:
        """Khoi tao bo nap voi ten nguon mo ta.

        Tham so:
            ten_nguon: Ten dinh danh cua nguon du lieu.

        Ngoai le:
            DuLieuThuMucError: Khi ten_nguon la chuoi rong.
        """
        ten_sach = ten_nguon.strip()
        if not ten_sach:
            raise DuLieuThuMucError("Ten nguon du lieu khong duoc de trong.")
        self._ten_nguon = ten_sach

    @property
    def ten_nguon(self) -> str:
        """Ten dinh danh cua nguon du lieu.

        Tra ve:
            Chuoi ten nguon da duoc chuan hoa khoang trang hai dau.
        """
        return self._ten_nguon

    @abstractmethod
    def nap(self) -> pd.DataFrame:
        """Nap du lieu tu nguon va tra ve DataFrame tho.

        Tra ve:
            Bang du lieu pandas.DataFrame chua du lieu vua nap.

        Ngoai le:
            DuLieuThuMucError: Khi qua trinh doc nguon hoac kiem tra du lieu bi loi.
        """

    @staticmethod
    def kiem_tra_tep_ton_tai(duong_dan: str | Path, duoi_hop_le: str = "") -> Path:
        """Kiem tra tep ton tai tren dia va dung dinh dang duoi tep.

        Tham so:
            duong_dan: Duong dan tuong doi toi tep can kiem tra.
            duoi_hop_le: Duoi tep mong doi (vi du '.csv', '.json'); rong la khong ep duoi.

        Tra ve:
            Doi tuong Path tro toi tep hop le.

        Ngoai le:
            DuLieuThuMucError: Khi tep khong ton tai hoac sai duoi dinh dang.
        """
        tep = Path(duong_dan)
        if not tep.is_file():  # is_file(): kiem tra duong dan la tep that va dang ton tai
            raise DuLieuThuMucError(f"Khong tim thay tep du lieu: {tep}")
        if duoi_hop_le and tep.suffix.lower() != duoi_hop_le.lower():
            raise DuLieuThuMucError(
                f"Tep '{tep}' sai dinh dang: can '{duoi_hop_le}', nhan '{tep.suffix}'."
            )
        return tep

    @staticmethod
    def kiem_tra_bang_hop_le(
        df: pd.DataFrame,
        cot_bat_buoc: list[str],
        ten_nguon: str,
    ) -> None:
        """Kiem tra bang khong rong va co du tat ca cac cot bat buoc.

        Tham so:
            df: Bang du lieu can kiem tra.
            cot_bat_buoc: Danh sach ten cot bat buoc phai co trong df.
            ten_nguon: Ten nguon dung de ghi ro trong thong bao loi.

        Ngoai le:
            DuLieuRongError: Khi bang khong co dong du lieu nao.
            ThieuCotError: Khi thieu it nhat mot cot trong cot_bat_buoc.
        """
        if df.empty:
            raise DuLieuRongError(f"Bang du lieu rong tai nguon '{ten_nguon}'.")
        cot_thieu: list[str] = []
        for ten_cot in cot_bat_buoc:
            if ten_cot not in df.columns:
                cot_thieu.append(ten_cot)
        if cot_thieu:
            danh_sach = ", ".join(cot_thieu)
            raise ThieuCotError(f"Nguon '{ten_nguon}' thieu cot bat buoc: {danh_sach}.")

    def __repr__(self) -> str:
        """Chuoi bieu dien doi tuong bo nap theo dung ten lop con.

        Tra ve:
            Chuoi mo ta dang TenLop(ten_nguon='...').
        """
        return f"{type(self).__name__}(ten_nguon={self._ten_nguon!r})"
