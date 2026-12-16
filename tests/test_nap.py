"""Kiem thu don vi ngoai tuyen cho cau_hinh, lop_co_so va nap."""

from pathlib import Path
import sys

import pytest
import requests

THU_MUC_GOC = Path(__file__).resolve().parent.parent
if str(THU_MUC_GOC / "src") not in sys.path:
    sys.path.insert(0, str(THU_MUC_GOC / "src"))

from rut_bai_asean.cau_hinh import CauHinhDuAn
from rut_bai_asean.lop_co_so import (
    CauHinhError,
    DuLieuRongError,
    DuLieuThuMucError,
    LoiApiError,
    NguonDuLieu,
    ThieuCotError,
)
from rut_bai_asean.nap import (
    BoDemAPI,
    NapOpenAlex,
    NapWorldBank,
    nap_du_lieu,
)

THU_MUC_MAU = THU_MUC_GOC / "tests" / "du_lieu_mau"


def test_cau_hinh_hop_le(monkeypatch: pytest.MonkeyPatch) -> None:
    """Doc cau_hinh.yaml hop le va tra ve dung tham so du an."""
    monkeypatch.chdir(THU_MUC_GOC)
    cfg = CauHinhDuAn("cau_hinh.yaml")
    assert cfg.du_an["nhom"] == "APK"
    assert not cfg.lay_duong_dan("retraction_watch_tho").is_absolute()


def test_cau_hinh_getitem_va_contains(monkeypatch: pytest.MonkeyPatch) -> None:
    """Kiem tra toan tu [] (__getitem__) va in (__contains__) cua CauHinhDuAn."""
    monkeypatch.chdir(THU_MUC_GOC)
    cfg = CauHinhDuAn("cau_hinh.yaml")
    assert "api" in cfg
    assert "khong_ton_tai" not in cfg
    assert cfg["du_an"]["nhom"] == "APK"
    with pytest.raises(CauHinhError):
        _ = cfg["khong_ton_tai"]


def test_cau_hinh_thieu_tep(tmp_path: Path) -> None:
    """Nem CauHinhError khi tep cau hinh khong ton tai."""
    with pytest.raises(CauHinhError):
        CauHinhDuAn(tmp_path / "khong_ton_tai.yaml")


def test_cau_hinh_duong_dan_tuyet_doi(tmp_path: Path) -> None:
    """Nem CauHinhError khi duong_dan chua duong dan tuyet doi."""
    noi_dung = (THU_MUC_GOC / "cau_hinh.yaml").read_text(encoding="utf-8")
    noi_dung_sai = noi_dung.replace(
        'retraction_watch_tho: "data/raw/retraction_watch.csv"',
        'retraction_watch_tho: "C:/data/retraction_watch.csv"',
    )
    tep_sai = tmp_path / "cau_hinh_sai.yaml"
    tep_sai.write_text(noi_dung_sai, encoding="utf-8")
    with pytest.raises(CauHinhError):
        CauHinhDuAn(tep_sai)


def test_nap_du_lieu_csv_hop_le(monkeypatch: pytest.MonkeyPatch) -> None:
    """Nap tep mau Retraction Watch: du 11 dong, xoa Author/rac, giu chuoi '0'."""
    monkeypatch.chdir(THU_MUC_GOC)
    df = nap_du_lieu(THU_MUC_MAU / "retraction_watch_mau.csv")
    assert len(df) == 11
    assert "Author" not in df.columns
    assert "Unnamed: 20" not in df.columns
    assert "" not in df.columns
    assert "0" in set(df["OriginalPaperPubMedID"])


def test_nap_du_lieu_bang_rong(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Nem DuLieuRongError khi tep CSV chi co dong tieu de."""
    monkeypatch.chdir(THU_MUC_GOC)
    dong_tieu_de = (
        THU_MUC_MAU / "retraction_watch_mau.csv"
    ).read_text(encoding="utf-8").splitlines()[0]
    tep_rong = tmp_path / "rong.csv"
    tep_rong.write_text(dong_tieu_de + "\n", encoding="utf-8")

    with pytest.raises(DuLieuRongError):
        nap_du_lieu(tep_rong)


def test_nap_du_lieu_thieu_cot_bat_buoc(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Nem ThieuCotError khi tep CSV thieu mot cot bat buoc."""
    monkeypatch.chdir(THU_MUC_GOC)
    df = nap_du_lieu(THU_MUC_MAU / "retraction_watch_mau.csv")
    tep_thieu = tmp_path / "thieu_cot.csv"
    df.drop(columns=["Country"]).to_csv(tep_thieu, index=False)

    with pytest.raises(ThieuCotError):
        nap_du_lieu(tep_thieu)


def test_nap_du_lieu_khong_ton_tai_hoac_sai_duoi(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Nem DuLieuThuMucError khi tep khong ton tai hoac sai duoi .txt."""
    monkeypatch.chdir(THU_MUC_GOC)
    with pytest.raises(DuLieuThuMucError):
        nap_du_lieu(tmp_path / "khong_co.csv")

    tep_txt = tmp_path / "sai_duoi.txt"
    tep_txt.write_text("a,b\n1,2\n", encoding="utf-8")
    with pytest.raises(DuLieuThuMucError):
        nap_du_lieu(tep_txt)


def test_nap_openalex_mau(monkeypatch: pytest.MonkeyPatch) -> None:
    """Nap openalex_mau.json: dung 3 cot va gia tri VN nam 2015 bang 5000."""
    monkeypatch.chdir(THU_MUC_GOC)
    cfg = CauHinhDuAn("cau_hinh.yaml")
    df = NapOpenAlex(cfg, THU_MUC_MAU / "openalex_mau.json").nap()
    assert list(df.columns) == ["iso2", "nam", "tong_cong_bo"]
    dong_vn = df[(df["iso2"] == "VN") & (df["nam"] == 2015)]
    assert len(dong_vn) == 1
    assert int(dong_vn.iloc[0]["tong_cong_bo"]) == 5000


def test_nap_worldbank_mau(monkeypatch: pytest.MonkeyPatch) -> None:
    """Nap worldbank_mau.json: loc 2 dong NA, con 10 nuoc va cat khoang trang BN."""
    monkeypatch.chdir(THU_MUC_GOC)
    cfg = CauHinhDuAn("cau_hinh.yaml")
    df = NapWorldBank(cfg, THU_MUC_MAU / "worldbank_mau.json").nap()
    assert list(df.columns) == ["iso2", "ten_wb", "khu_vuc", "nhom_thu_nhap"]
    assert len(df) == 10
    assert "Aggregates" not in set(df["khu_vuc"])
    dong_bn = df[df["iso2"] == "BN"]
    assert dong_bn.iloc[0]["khu_vuc"] == "East Asia & Pacific"


def test_bo_dem_api_offline_khong_co_cache(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Nem LoiApiError ngay khi cho_phep_goi_mang=False va chua co bo dem."""
    monkeypatch.chdir(THU_MUC_GOC)
    cfg = CauHinhDuAn("cau_hinh.yaml")
    bo_dem = BoDemAPI(cfg)
    with pytest.raises(LoiApiError):
        bo_dem.tai_hoac_doc(
            "https://api.openalex.org/works",
            tmp_path / "chua_co_cache.json",
        )


def test_bo_dem_api_json_sai_cu_phap(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Nem LoiApiError khi tep bo dem JSON bi hong cu phap."""
    monkeypatch.chdir(THU_MUC_GOC)
    cfg = CauHinhDuAn("cau_hinh.yaml")
    bo_dem = BoDemAPI(cfg)
    tep_hong = tmp_path / "hong.json"
    tep_hong.write_text("{sai cu phap", encoding="utf-8")

    with pytest.raises(LoiApiError):
        bo_dem.doc_bo_dem(tep_hong)


def test_bo_dem_api_thu_lai_khi_loi_mang(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Thu lai khi requests.get loi lan dau va tra dung ket qua o lan sau."""
    noi_dung = (THU_MUC_GOC / "cau_hinh.yaml").read_text(encoding="utf-8")
    noi_dung_mang = noi_dung.replace(
        "cho_phep_goi_mang: false",
        "cho_phep_goi_mang: true",
    ).replace(
        "nghi_giua_lan_goi_giay: 0.25",
        "nghi_giua_lan_goi_giay: 0",
    )
    tep_cfg = tmp_path / "cau_hinh_mang.yaml"
    tep_cfg.write_text(noi_dung_mang, encoding="utf-8")

    class _PhanHoiGia:
        def raise_for_status(self) -> None:
            """Gia lap trang thai HTTP 200 thanh cong."""

        def json(self) -> dict[str, bool]:
            """Tra ve du lieu JSON gia lap."""
            return {"ok": True}

    so_lan = {"dem": 0}

    def _gia_get(*args: object, **kwargs: object) -> _PhanHoiGia:
        so_lan["dem"] += 1
        if so_lan["dem"] == 1:
            raise requests.ConnectionError("Loi mang tam thoi")
        return _PhanHoiGia()

    monkeypatch.setattr(requests, "get", _gia_get)
    bo_dem = BoDemAPI(CauHinhDuAn(tep_cfg))
    ket_qua = bo_dem.goi_get("https://api.openalex.org/works")
    assert ket_qua == {"ok": True}
    assert so_lan["dem"] == 2


def test_nap_openalex_khoa_nam_sai(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Nem LoiApiError khi tep bo dem OpenAlex co khoa nam khong phai so."""
    monkeypatch.chdir(THU_MUC_GOC)
    cfg = CauHinhDuAn("cau_hinh.yaml")
    tep_sai = tmp_path / "oa_khoa_sai.json"
    tep_sai.write_text('{"abc": {"group_by": []}}', encoding="utf-8")

    with pytest.raises(LoiApiError):
        NapOpenAlex(cfg, tep_sai).nap()


def test_cau_hinh_nam_khong_hop_le(tmp_path: Path) -> None:
    """Nem CauHinhError khi nam_bat_dau > nam_ket_thuc hoac la kieu bool."""
    noi_dung = (THU_MUC_GOC / "cau_hinh.yaml").read_text(encoding="utf-8")
    tep_dao = tmp_path / "nam_dao.yaml"
    tep_dao.write_text(
        noi_dung.replace("nam_bat_dau: 2010", "nam_bat_dau: 2026"),
        encoding="utf-8",
    )
    with pytest.raises(CauHinhError):
        CauHinhDuAn(tep_dao)

    tep_bool = tmp_path / "nam_bool.yaml"
    tep_bool.write_text(
        noi_dung.replace("nam_bat_dau: 2010", "nam_bat_dau: true"),
        encoding="utf-8",
    )
    with pytest.raises(CauHinhError):
        CauHinhDuAn(tep_bool)


def test_nguon_du_lieu_ten_rong_va_repr(monkeypatch: pytest.MonkeyPatch) -> None:
    """Kiem tra NguonDuLieu chan ten rong va sinh repr dung ten lop con."""
    class _NguonGia(NguonDuLieu):
        def nap(self):
            """Gia lap phuong thuc nap bat buoc."""
            return None

    with pytest.raises(DuLieuThuMucError):
        _NguonGia("   ")

    monkeypatch.chdir(THU_MUC_GOC)
    cfg = CauHinhDuAn("cau_hinh.yaml")
    bo_oa = NapOpenAlex(cfg, THU_MUC_MAU / "openalex_mau.json")
    assert repr(bo_oa) == "NapOpenAlex(ten_nguon='OpenAlex')"
