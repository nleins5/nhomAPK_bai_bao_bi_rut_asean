"""Doc va kiem tra tinh hop le cua tep cau hinh cau_hinh.yaml."""

from pathlib import Path

import yaml  # Thu vien PyYAML doc noi dung tep YAML thanh dict

from .lop_co_so import CauHinhError


class CauHinhDuAn:
    """Quan ly toan bo tham so, duong dan va quy tac cua du an tu cau_hinh.yaml."""

    MUC_BAT_BUOC = ("du_an", "duong_dan", "pham_vi", "api", "lam_sach")

    def __init__(self, duong_dan: str | Path = "cau_hinh.yaml") -> None:
        """Nap va kiem tra tinh hop le cua tep cau hinh YAML.

        Tham so:
            duong_dan: Duong dan tuong doi toi tep cau_hinh.yaml.

        Ngoai le:
            CauHinhError: Khi tep khong ton tai, sai cu phap YAML hoac thieu tham so bat buoc.
        """
        tep = Path(duong_dan)
        if not tep.is_file():  # is_file(): kiem tra tep ton tai tren dia
            raise CauHinhError(f"Khong tim thay tep cau hinh: {tep}")

        try:
            noi_dung = tep.read_text(encoding="utf-8")
            du_lieu = yaml.safe_load(noi_dung)  # safe_load(): doc YAML an toan thanh dict
        except yaml.YAMLError as loi:  # YAMLError: loi cu phap ben trong tep YAML
            raise CauHinhError(f"Tep cau hinh '{tep}' loi cu phap YAML: {loi}") from loi

        if not isinstance(du_lieu, dict):
            raise CauHinhError(f"Noi dung tep cau hinh '{tep}' phai la mot anh xa (dict).")

        self._duong_dan_tep = tep
        self._du_lieu = du_lieu
        self._kiem_tra_hop_le()

    def _kiem_tra_hop_le(self) -> None:
        """Kiem tra cac muc bat buoc, duong dan tuong doi va khoang nam hop le.

        Ngoai le:
            CauHinhError: Khi thieu muc bat buoc hoac gia tri khong dung quy dinh.
        """
        for ten_muc in self.MUC_BAT_BUOC:
            if ten_muc not in self._du_lieu or not isinstance(self._du_lieu[ten_muc], dict):
                raise CauHinhError(f"Thieu hoac sai kieu muc bat buoc '{ten_muc}' trong cau hinh.")

        self._kiem_tra_duong_dan_tuong_doi()
        self._kiem_tra_pham_vi_va_cot()

    def _kiem_tra_duong_dan_tuong_doi(self) -> None:
        """Dam bao moi gia tri trong muc duong_dan la duong dan tuong doi.

        Ngoai le:
            CauHinhError: Khi co duong dan rong hoac duong dan tuyet doi (D:\\..., /home/...).
        """
        muc_duong_dan = self._du_lieu["duong_dan"]
        for khoa, gia_tri in muc_duong_dan.items():
            if not isinstance(gia_tri, str) or not gia_tri.strip():
                raise CauHinhError(f"Duong dan '{khoa}' khong duoc de trong.")
            chuoi = gia_tri.strip()
            if Path(chuoi).is_absolute() or chuoi.startswith(("/", "\\")) or ":" in chuoi:
                raise CauHinhError(
                    f"Duong dan '{khoa}' phai la duong dan tuong doi, nhan: {gia_tri}"
                )

    def _kiem_tra_pham_vi_va_cot(self) -> None:
        """Kiem tra khoang nam phan tich va danh sach cot bat buoc.

        Ngoai le:
            CauHinhError: Khi nam khong hop le hoac danh sach cot bat buoc bi rong.
        """
        pham_vi = self._du_lieu["pham_vi"]
        nam_dau = pham_vi.get("nam_bat_dau")
        nam_cuoi = pham_vi.get("nam_ket_thuc")
        # Loai tru bool vi trong Python bool la lop con cua int
        la_nam_hop_le = (
            isinstance(nam_dau, int)
            and isinstance(nam_cuoi, int)
            and not isinstance(nam_dau, bool)
            and not isinstance(nam_cuoi, bool)
            and nam_dau <= nam_cuoi
        )
        if not la_nam_hop_le:
            raise CauHinhError(
                f"Khoang nam khong hop le trong pham_vi: {nam_dau} -> {nam_cuoi}."
            )

        cot_bat_buoc = self._du_lieu["lam_sach"].get("cot_bat_buoc_rw")
        if not isinstance(cot_bat_buoc, list) or not cot_bat_buoc:
            raise CauHinhError("Thieu danh sach 'lam_sach.cot_bat_buoc_rw' trong cau hinh.")

    @property
    def duong_dan_tep(self) -> Path:
        """Duong dan toi tep YAML da nap.

        Tra ve:
            Doi tuong Path cua tep cau hinh.
        """
        return self._duong_dan_tep

    @property
    def du_an(self) -> dict:
        """Thong tin chung cua du an (nhom, ma lop, seed).

        Tra ve:
            Tu dien muc 'du_an' trong cau hinh.
        """
        return dict(self._du_lieu["du_an"])

    @property
    def duong_dan(self) -> dict:
        """Cac duong dan tuong doi cua du lieu va ket qua.

        Tra ve:
            Tu dien muc 'duong_dan' trong cau hinh.
        """
        return dict(self._du_lieu["duong_dan"])

    @property
    def pham_vi(self) -> dict:
        """Pham vi nam, ky so sanh va danh sach ASEAN.

        Tra ve:
            Tu dien muc 'pham_vi' trong cau hinh.
        """
        return dict(self._du_lieu["pham_vi"])

    @property
    def api(self) -> dict:
        """Tham so ket noi va bo dem REST API.

        Tra ve:
            Tu dien muc 'api' trong cau hinh.
        """
        return dict(self._du_lieu["api"])

    @property
    def lam_sach(self) -> dict:
        """Quy tac va danh sach cot cho buoc nap va lam sach.

        Tra ve:
            Tu dien muc 'lam_sach' trong cau hinh.
        """
        return dict(self._du_lieu["lam_sach"])

    @property
    def bieu_do(self) -> dict:
        """Tham so ve bieu do (dpi, co chu, bang mau).

        Tra ve:
            Tu dien muc 'bieu_do' trong cau hinh (rong neu chua khai bao).
        """
        return dict(self._du_lieu.get("bieu_do", {}))

    @property
    def anh_xa_quoc_gia(self) -> dict:
        """Bang anh xa ten quoc gia lech chuan sang ma ISO-2.

        Tra ve:
            Tu dien muc 'anh_xa_quoc_gia' trong cau hinh.
        """
        return dict(self._du_lieu.get("anh_xa_quoc_gia", {}))

    @property
    def anh_xa_ly_do(self) -> dict:
        """Bang gom 112 nhan Reason thanh 7 nhom ly do.

        Tra ve:
            Tu dien muc 'anh_xa_ly_do' trong cau hinh.
        """
        return dict(self._du_lieu.get("anh_xa_ly_do", {}))

    def lay_muc(self, ten_muc: str) -> object:
        """Lay gia tri cua mot muc cap mot trong cau_hinh.yaml.

        Tham so:
            ten_muc: Ten khoa cap mot can truy xuat.

        Tra ve:
            Gia tri tuong ung trong tep cau hinh.

        Ngoai le:
            CauHinhError: Khi khong tim thay ten_muc trong cau hinh.
        """
        if ten_muc not in self._du_lieu:
            raise CauHinhError(f"Khong tim thay muc '{ten_muc}' trong cau hinh.")
        return self._du_lieu[ten_muc]

    def lay_duong_dan(self, ten_khoa: str) -> Path:
        """Lay doi tuong Path tuong doi theo ten khoa trong muc duong_dan.

        Tham so:
            ten_khoa: Ten khoa trong muc duong_dan (vi du 'retraction_watch_tho').

        Tra ve:
            Doi tuong Path tuong doi tro toi tep hoac thu muc tuong ung.

        Ngoai le:
            CauHinhError: Khi ten_khoa khong ton tai trong muc duong_dan.
        """
        muc = self._du_lieu["duong_dan"]
        if ten_khoa not in muc:
            raise CauHinhError(f"Khong tim thay khoa duong dan '{ten_khoa}' trong cau hinh.")
        return Path(muc[ten_khoa])

    def __getitem__(self, ten_muc: str) -> object:
        """Truy cap nhanh mot muc cap mot bang cu phap cau_hinh[ten_muc].

        Tham so:
            ten_muc: Ten khoa cap mot trong cau_hinh.yaml.

        Tra ve:
            Gia tri cua muc tuong ung trong tep cau hinh.

        Ngoai le:
            CauHinhError: Khi khong tim thay ten_muc trong cau hinh.
        """
        return self.lay_muc(ten_muc)

    def __contains__(self, ten_muc: object) -> bool:
        """Kiem tra muc cap mot co ton tai trong cau hinh hay khong ('muc' in cfg).

        Tham so:
            ten_muc: Ten khoa can kiem tra.

        Tra ve:
            True neu ten_muc la chuoi co trong cau hinh, nguoc lai False.
        """
        return isinstance(ten_muc, str) and ten_muc in self._du_lieu

    def __repr__(self) -> str:
        """Chuoi mo ta tom tat doi tuong cau hinh du an.

        Tra ve:
            Chuoi dang CauHinhDuAn(nhom='...', duong_dan_tep='...').
        """
        nhom = self._du_lieu["du_an"].get("nhom", "")
        return f"{type(self).__name__}(nhom={nhom!r}, duong_dan_tep={str(self._duong_dan_tep)!r})"
