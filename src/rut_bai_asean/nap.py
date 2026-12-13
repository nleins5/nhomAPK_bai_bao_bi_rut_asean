"""Cac lop nap du lieu tho va bo dem REST API cua du an."""

from collections.abc import Callable  # Kieu ham truyen vao tai_hoac_doc
import json  # Doc va ghi du lieu JSON cho bo dem API
import logging  # Ghi nhat ky nap du lieu thay cho print()
from pathlib import Path
import time  # Tam nghi giua cac lan goi API de tranh vuot gioi han tan suat

import pandas as pd
import requests  # Gui yeu cau HTTP GET toi REST API OpenAlex va World Bank

from .cau_hinh import CauHinhDuAn
from .lop_co_so import (
    DuLieuRongError,
    DuLieuThuMucError,
    LoiApiError,
    NguonDuLieu,
)

_LOGGER = logging.getLogger(__name__)


class BoDemAPI:
    """Quan ly goi REST API co thu lai, gioi han tan suat va bo dem JSON cuc bo."""

    def __init__(self, cau_hinh: CauHinhDuAn) -> None:
        """Khoi tao bo dem API tu cau hinh du an.

        Tham so:
            cau_hinh: Doi tuong CauHinhDuAn da duoc kiem tra hop le.
        """
        api_cfg = cau_hinh["api"] if "api" in cau_hinh else {}
        self._cho_phep_goi_mang: bool = bool(api_cfg.get("cho_phep_goi_mang", False))
        self._thoi_gian_cho: float = float(api_cfg.get("thoi_gian_cho_giay", 60))
        self._so_lan_thu_lai: int = max(1, int(api_cfg.get("so_lan_thu_lai", 3)))
        self._nghi_giay: float = float(api_cfg.get("nghi_giua_lan_goi_giay", 0.25))
        self._user_agent: str = str(
            api_cfg.get("user_agent", "rut-bai-asean/1.0")
        )

    def doc_bo_dem(self, tep_bo_dem: str | Path) -> object | None:
        """Doc du lieu JSON tu tep bo dem cuc bo neu da ton tai.

        Tham so:
            tep_bo_dem: Duong dan toi tep JSON bo dem.

        Tra ve:
            Doi tuong Python (dict hoac list) neu tep ton tai, nguoc lai tra ve None.

        Ngoai le:
            LoiApiError: Khi tep bo dem ton tai nhung bi hong hoac khong doc duoc.
        """
        duong_dan = Path(tep_bo_dem)
        if not duong_dan.is_file():
            return None
        try:
            with duong_dan.open("r", encoding="utf-8") as tep:
                return json.load(tep)  # json.load(): giai ma tep JSON thanh dict/list
        except (OSError, json.JSONDecodeError) as loi:
            raise LoiApiError(
                f"Khong the doc tep bo dem JSON '{duong_dan}': {loi}"
            ) from loi

    def luu_bo_dem(self, tep_bo_dem: str | Path, du_lieu: object) -> Path:
        """Luu du lieu JSON xuong tep bo dem cuc bo.

        Tham so:
            tep_bo_dem: Duong dan tep JSON dich.
            du_lieu: Doi tuong Python can tuan tu hoa sang JSON.

        Tra ve:
            Doi tuong Path tro toi tep vua ghi.

        Ngoai le:
            LoiApiError: Khi khong the ghi tep xuong dia.
        """
        duong_dan = Path(tep_bo_dem)
        try:
            # mkdir(parents=True, exist_ok=True): tao thu muc cha neu chua co
            duong_dan.parent.mkdir(parents=True, exist_ok=True)
            with duong_dan.open("w", encoding="utf-8") as tep:
                # json.dump(): ghi doi tuong Python thanh chuoi JSON dinh dang dep
                json.dump(du_lieu, tep, ensure_ascii=False, indent=2)
        except (OSError, TypeError) as loi:
            raise LoiApiError(
                f"Khong the luu tep bo dem JSON '{duong_dan}': {loi}"
            ) from loi
        return duong_dan

    def goi_get(
        self,
        url: str,
        tham_so: dict[str, object] | None = None,
    ) -> object:
        """Gui yeu cau HTTP GET voi co che thu lai va nghi giua cac lan goi.

        Tham so:
            url: Dia chi endpoint REST API.
            tham_so: Tu dien tham so truy van (query params), co the de None.

        Tra ve:
            Du lieu JSON da giai ma (dict hoac list).

        Ngoai le:
            LoiApiError: Khi tat mang trong cau hinh hoac goi API that bai sau so lan thu.
        """
        if not self._cho_phep_goi_mang:
            raise LoiApiError(
                "Che do offline (cho_phep_goi_mang=false) va chua co bo dem cuc bo."
            )

        tieu_de = {"User-Agent": self._user_agent}
        loi_cuoi: Exception | None = None
        for lan in range(self._so_lan_thu_lai):
            if lan > 0 and self._nghi_giay > 0:
                time.sleep(self._nghi_giay)  # Tam nghi truoc khi thu lai
            try:
                phan_hoi = requests.get(  # requests.get(): gui HTTP GET toi may chu
                    url,
                    params=tham_so,
                    headers=tieu_de,
                    timeout=self._thoi_gian_cho,
                )
                phan_hoi.raise_for_status()  # Nem loi neu ma trang thai HTTP >= 400
                du_lieu = phan_hoi.json()
                if self._nghi_giay > 0:
                    time.sleep(self._nghi_giay)
                return du_lieu
            except (requests.RequestException, ValueError) as loi:
                loi_cuoi = loi

        raise LoiApiError(
            f"Goi API '{url}' that bai sau {self._so_lan_thu_lai} lan thu: {loi_cuoi}"
        ) from loi_cuoi

    def tai_hoac_doc(
        self,
        url_hoac_ham: str | Callable[[], object],
        tep_bo_dem: str | Path,
        tham_so: dict[str, object] | None = None,
    ) -> object:
        """Uu tien doc tu bo dem; neu chua co thi tai du lieu va luu bo dem.

        Tham so:
            url_hoac_ham: Dia chi REST API hoac ham khong tham so de tai du lieu.
            tep_bo_dem: Duong dan tep bo dem JSON cuc bo.
            tham_so: Tu dien tham so truy van HTTP GET (neu truyen URL chuoi).

        Tra ve:
            Du lieu JSON da giai ma.

        Ngoai le:
            LoiApiError: Khi doc bo dem hoac goi API that bai.
        """
        du_lieu = self.doc_bo_dem(tep_bo_dem)
        if du_lieu is not None:
            return du_lieu
        if callable(url_hoac_ham):  # callable(): kiem tra doi tuong co goi nhu ham duoc khong
            du_lieu_moi = url_hoac_ham()
        else:
            du_lieu_moi = self.goi_get(url_hoac_ham, tham_so=tham_so)
        self.luu_bo_dem(tep_bo_dem, du_lieu_moi)
        return du_lieu_moi


class NapRetractionWatch(NguonDuLieu):
    """Bo nap tep CSV Retraction Watch va loai bo ngay cot nhay cam/rac."""

    def __init__(
        self,
        duong_dan: str | Path | CauHinhDuAn | None = None,
        cau_hinh: CauHinhDuAn | None = None,
    ) -> None:
        """Khoi tao bo nap Retraction Watch.

        Tham so:
            duong_dan: Duong dan tep CSV (hoac CauHinhDuAn neu dung duong dan mac dinh).
            cau_hinh: Doi tuong CauHinhDuAn chua danh sach cot va duong dan.
        """
        super().__init__("Retraction Watch")
        if isinstance(duong_dan, CauHinhDuAn):
            self._cau_hinh = duong_dan
            self._duong_dan = duong_dan.lay_duong_dan("retraction_watch_tho")
        else:
            self._cau_hinh = cau_hinh if cau_hinh is not None else CauHinhDuAn()
            self._duong_dan = (
                Path(duong_dan)
                if duong_dan is not None
                else self._cau_hinh.lay_duong_dan("retraction_watch_tho")
            )

    def nap(self) -> pd.DataFrame:
        """Doc CSV Retraction Watch, xoa cot Author/rac va kiem tra cot bat buoc.

        Tra ve:
            Bang pandas.DataFrame tho da loai bo cac cot trong cot_loai_bo_khi_nap.

        Ngoai le:
            DuLieuThuMucError: Khi tep khong ton tai, sai duoi hoac loi doc CSV.
            DuLieuRongError: Khi tep CSV khong co dong du lieu nao.
            ThieuCotError: Khi thieu cot bat buoc trong lam_sach.cot_bat_buoc_rw.
        """
        tep = self.kiem_tra_tep_ton_tai(self._duong_dan, duoi_hop_le=".csv")
        try:
            # dtype=str va keep_default_na=False de giu nguyen "0", "Unavailable", "Unknown"
            df = pd.read_csv(
                tep,
                dtype=str,
                keep_default_na=False,
                encoding="utf-8",
                low_memory=False,
            )
        except pd.errors.EmptyDataError as loi:
            raise DuLieuRongError(f"Tep CSV '{tep}' khong co du lieu.") from loi
        except (OSError, pd.errors.ParserError, UnicodeDecodeError) as loi:
            raise DuLieuThuMucError(f"Loi doc tep CSV '{tep}': {loi}") from loi

        cot_loai = list(self._cau_hinh["lam_sach"].get("cot_loai_bo_khi_nap", []))
        if "" not in cot_loai:
            cot_loai.append("")
        # errors='ignore' de bo qua an toan neu tep mau khong co cot rac Unnamed: 20
        df = df.drop(columns=cot_loai, errors="ignore")

        cot_bat_buoc = list(self._cau_hinh["lam_sach"]["cot_bat_buoc_rw"])
        self.kiem_tra_bang_hop_le(df, cot_bat_buoc, self.ten_nguon)
        _LOGGER.info("Da nap %d dong x %d cot tu '%s'.", len(df), len(df.columns), tep)
        return df


class NapOpenAlex(NguonDuLieu):
    """Bo nap va lam phang tong so cong bo theo quoc gia x nam tu OpenAlex."""

    def __init__(
        self,
        cau_hinh: CauHinhDuAn,
        duong_dan_tep: str | Path | None = None,
        bo_dem: BoDemAPI | None = None,
    ) -> None:
        """Khoi tao bo nap OpenAlex.

        Tham so:
            cau_hinh: Doi tuong CauHinhDuAn cua du an.
            duong_dan_tep: Duong dan tuy chon toi tep JSON bo dem OpenAlex.
            bo_dem: Doi tuong BoDemAPI dung chung (tu tao neu bo trong).
        """
        super().__init__("OpenAlex")
        self._cau_hinh = cau_hinh
        self._duong_dan = (
            Path(duong_dan_tep)
            if duong_dan_tep is not None
            else cau_hinh.lay_duong_dan("openalex_dem_json")
        )
        self._bo_dem = bo_dem if bo_dem is not None else BoDemAPI(cau_hinh)

    def _tai_tu_api(self) -> dict[str, object]:
        """Tai du lieu OpenAlex tung nam trong pham vi va luu vao bo dem."""
        oa_cfg = self._cau_hinh["api"]["openalex"]
        url = str(oa_cfg["url"])
        group_by = str(oa_cfg["group_by"])
        per_page = int(oa_cfg["per_page"])
        nam_dau = int(self._cau_hinh["pham_vi"]["nam_bat_dau"])
        nam_cuoi = int(self._cau_hinh["pham_vi"]["nam_ket_thuc"])

        ket_qua: dict[str, object] = {}
        for nam in range(nam_dau, nam_cuoi + 1):
            tham_so: dict[str, object] = {
                "filter": f"publication_year:{nam}",
                "group_by": group_by,
                "per_page": per_page,
            }
            ket_qua[str(nam)] = self._bo_dem.goi_get(url, tham_so=tham_so)

        return ket_qua

    def nap(self) -> pd.DataFrame:
        """Doc bo dem OpenAlex (hoac tai API) va lam phang thanh bang 3 cot.

        Tra ve:
            Bang DataFrame gom 3 cot: 'iso2', 'nam' (int64), 'tong_cong_bo' (int64).

        Ngoai le:
            LoiApiError: Khi doc bo dem, tai API hoac cau truc JSON khong hop le.
            DuLieuRongError: Khi khong trich xuat duoc dong du lieu hop le nao.
        """
        du_lieu = self._bo_dem.tai_hoac_doc(self._tai_tu_api, self._duong_dan)

        if not isinstance(du_lieu, dict):
            raise LoiApiError("Cau truc JSON OpenAlex phai la doi tuong dict theo nam.")

        cac_dong: list[dict[str, object]] = []
        for chuoi_nam, noi_dung in du_lieu.items():
            try:
                nam = int(chuoi_nam)
            except ValueError as loi:
                raise LoiApiError(
                    f"Khoa nam khong hop le trong OpenAlex: '{chuoi_nam}'."
                ) from loi

            if not isinstance(noi_dung, dict):
                continue
            nhom = noi_dung.get("group_by", [])
            if not isinstance(nhom, list):
                continue

            for muc in nhom:
                if not isinstance(muc, dict):
                    continue
                khoa_url = str(muc.get("key", "")).strip()
                # rsplit('/', 1)[-1]: tach ma ISO-2 o cuoi URL OpenAlex
                iso2 = khoa_url.rstrip("/").rsplit("/", 1)[-1].upper()
                if len(iso2) != 2 or not iso2.isalpha():
                    continue
                tong = int(muc.get("count", 0))
                cac_dong.append(
                    {"iso2": iso2, "nam": nam, "tong_cong_bo": tong}
                )

        df = pd.DataFrame(cac_dong)
        self.kiem_tra_bang_hop_le(
            df,
            ["iso2", "nam", "tong_cong_bo"],
            self.ten_nguon,
        )
        df["nam"] = df["nam"].astype("int64")
        df["tong_cong_bo"] = df["tong_cong_bo"].astype("int64")
        _LOGGER.info("Da nap %d dong OpenAlex tu '%s'.", len(df), self._duong_dan)
        return df


class NapWorldBank(NguonDuLieu):
    """Bo nap danh muc nen kinh te phan trang tu World Bank va loc dong tong hop."""

    def __init__(
        self,
        cau_hinh: CauHinhDuAn,
        duong_dan_tep: str | Path | None = None,
        bo_dem: BoDemAPI | None = None,
    ) -> None:
        """Khoi tao bo nap World Bank.

        Tham so:
            cau_hinh: Doi tuong CauHinhDuAn cua du an.
            duong_dan_tep: Duong dan tuy chon toi tep JSON bo dem World Bank.
            bo_dem: Doi tuong BoDemAPI dung chung (tu tao neu bo trong).
        """
        super().__init__("World Bank")
        self._cau_hinh = cau_hinh
        self._duong_dan = (
            Path(duong_dan_tep)
            if duong_dan_tep is not None
            else cau_hinh.lay_duong_dan("worldbank_dem_json")
        )
        self._bo_dem = bo_dem if bo_dem is not None else BoDemAPI(cau_hinh)

    def _tai_phan_trang(self) -> list[object]:
        """Tai toan bo cac trang quoc gia tu World Bank API va luu bo dem."""
        wb_cfg = self._cau_hinh["api"]["worldbank"]
        url = str(wb_cfg["url"])
        dinh_dang = str(wb_cfg.get("format", "json"))
        per_page = int(wb_cfg.get("per_page", 50))

        trang_dau = self._bo_dem.goi_get(
            url,
            tham_so={"format": dinh_dang, "per_page": per_page, "page": 1},
        )
        if not isinstance(trang_dau, list) or len(trang_dau) < 2:
            raise LoiApiError("Phan hoi trang 1 cua World Bank khong dung dinh dang.")

        meta = trang_dau[0]
        tong_trang = int(meta.get("pages", 1)) if isinstance(meta, dict) else 1
        tat_ca_trang: list[object] = [trang_dau]
        for so_trang in range(2, tong_trang + 1):
            trang_ke = self._bo_dem.goi_get(
                url,
                tham_so={
                    "format": dinh_dang,
                    "per_page": per_page,
                    "page": so_trang,
                },
            )
            tat_ca_trang.append(trang_ke)

        return tat_ca_trang

    def nap(self) -> pd.DataFrame:
        """Doc bo dem World Bank, loc bo dong tong hop khu vuc va lam phang.

        Tra ve:
            Bang DataFrame gom 4 cot: 'iso2', 'ten_wb', 'khu_vuc', 'nhom_thu_nhap'.

        Ngoai le:
            LoiApiError: Khi doc bo dem, tai API hoac cau truc JSON khong hop le.
            DuLieuRongError: Khi khong co ban ghi quoc gia hop le nao sau khi loc.
        """
        du_lieu = self._bo_dem.tai_hoac_doc(self._tai_phan_trang, self._duong_dan)

        if not isinstance(du_lieu, list):
            raise LoiApiError("Cau truc JSON World Bank phai la danh sach cac trang.")

        wb_cfg = self._cau_hinh["api"]["worldbank"]
        ma_khu_vuc_loai = str(wb_cfg.get("region_id_loai_bo", "NA")).strip()

        cac_dong: list[dict[str, str]] = []
        so_dong_bo_qua = 0
        for trang in du_lieu:
            if not isinstance(trang, list) or len(trang) < 2:
                continue
            danh_sach = trang[1]
            if not isinstance(danh_sach, list):
                continue

            for ban_ghi in danh_sach:
                if not isinstance(ban_ghi, dict):
                    continue
                khu_vuc_obj = ban_ghi.get("region") or {}
                if not isinstance(khu_vuc_obj, dict):
                    continue
                if str(khu_vuc_obj.get("id", "")).strip() == ma_khu_vuc_loai:
                    so_dong_bo_qua += 1
                    continue  # Bo qua cac dong tong hop khu vuc (Aggregates)

                iso2 = str(ban_ghi.get("iso2Code", "")).strip().upper()
                ten_wb = str(ban_ghi.get("name", "")).strip()
                khu_vuc = str(khu_vuc_obj.get("value", "")).strip()
                thu_nhap_obj = ban_ghi.get("incomeLevel") or {}
                nhom_thu_nhap = (
                    str(thu_nhap_obj.get("value", "")).strip()
                    if isinstance(thu_nhap_obj, dict)
                    else ""
                )
                if not iso2:
                    continue
                cac_dong.append(
                    {
                        "iso2": iso2,
                        "ten_wb": ten_wb,
                        "khu_vuc": khu_vuc,
                        "nhom_thu_nhap": nhom_thu_nhap,
                    }
                )

        df = pd.DataFrame(cac_dong)
        self.kiem_tra_bang_hop_le(
            df,
            ["iso2", "ten_wb", "khu_vuc", "nhom_thu_nhap"],
            self.ten_nguon,
        )
        _LOGGER.info(
            "Da bo %d dong tong hop khu vuc va nap %d dong World Bank tu '%s'.",
            so_dong_bo_qua,
            len(df),
            self._duong_dan,
        )
        return df


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Ham vo mong nap du lieu tho Retraction Watch tu duong dan tep CSV.

    Tham so:
        duong_dan: Duong dan toi tep CSV Retraction Watch.

    Tra ve:
        Bang pandas.DataFrame tho da loai bo cot Author va cot rac.

    Ngoai le:
        DuLieuThuMucError: Khi tep khong ton tai, sai dinh dang hoac thieu cot.
    """
    return NapRetractionWatch(duong_dan).nap()
