"""Kiem thu don vi ngoai tuyen cho BoLamSach, BoGhepNguon, lam_sach va thong_ke_lam_sach."""

import logging
from pathlib import Path
import sys

import pandas as pd
import pytest

THU_MUC_GOC = Path(__file__).resolve().parent.parent
if str(THU_MUC_GOC / "src") not in sys.path:
    sys.path.insert(0, str(THU_MUC_GOC / "src"))

from rut_bai_asean.cau_hinh import CauHinhDuAn
from rut_bai_asean.lam_sach import (
    BoGhepNguon,
    BoLamSach,
    lam_sach,
    thong_ke_lam_sach,
)
from rut_bai_asean.lop_co_so import (
    DuLieuRongError,
    DuLieuThuMucError,
    ThieuCotError,
)
from rut_bai_asean.nap import (
    NapOpenAlex,
    NapWorldBank,
    nap_du_lieu,
)

THU_MUC_MAU = THU_MUC_GOC / "tests" / "du_lieu_mau"


def _nap_mau_rw() -> pd.DataFrame:
    """Doc bang mau Retraction Watch 11 dong phuc vu kiem thu offline."""
    return nap_du_lieu(THU_MUC_MAU / "retraction_watch_mau.csv")


def test_lam_sach_khong_sua_bang_dau_vao(monkeypatch: pytest.MonkeyPatch) -> None:
    """lam_sach khong bien doi df truyen vao va goi 2 lan ra ket qua y het nhau."""
    monkeypatch.chdir(THU_MUC_GOC)
    df_goc = _nap_mau_rw()
    ban_sao_kiem_chung = df_goc.copy(deep=True)

    lan_1 = lam_sach(df_goc)
    lan_2 = lam_sach(df_goc)

    assert df_goc.equals(ban_sao_kiem_chung)
    assert lan_1.equals(lan_2)
    assert len(lan_1) == 10
    assert list(lan_1["iso2"]) == [
        "VN", "VN", "MY", "TH", "LA", "BN", "SG", "ID", "MM", "TW",
    ]
    assert set(lan_1["RetractionNature"]) == {"Retraction"}
    assert (lan_1["do_tre_thang"] >= 0.0).all()
    tong_phan_so = float((1.0 / lan_1["so_quoc_gia_bai"]).sum())
    assert tong_phan_so == pytest.approx(6.0)


def test_lam_sach_bang_rong(monkeypatch: pytest.MonkeyPatch) -> None:
    """Nem DuLieuRongError khi bang dau vao khong co dong du lieu nao."""
    monkeypatch.chdir(THU_MUC_GOC)
    df_rong = _nap_mau_rw().iloc[0:0].copy()
    with pytest.raises(DuLieuRongError):
        lam_sach(df_rong)


def test_lam_sach_thieu_cot_bat_buoc(monkeypatch: pytest.MonkeyPatch) -> None:
    """Nem ThieuCotError khi bang dau vao thieu mot cot bat buoc."""
    monkeypatch.chdir(THU_MUC_GOC)
    df_thieu = _nap_mau_rw().drop(columns=["Reason"])
    with pytest.raises(ThieuCotError):
        lam_sach(df_thieu)


def test_lam_sach_cot_toan_gia_tri_thieu(monkeypatch: pytest.MonkeyPatch) -> None:
    """Nem DuLieuThuMucError khi cot bat buoc Country chua toan gia tri thieu."""
    monkeypatch.chdir(THU_MUC_GOC)
    df_toan_thieu = _nap_mau_rw().copy()
    df_toan_thieu["Country"] = "Unavailable"
    with pytest.raises(DuLieuThuMucError):
        lam_sach(df_toan_thieu)


def test_lam_sach_bao_toan_bai_hoi_thao_chung_doi(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Khu trung tang 2 giu lai 2 bai khac tieu de nhung dung chung DOI ky yeu."""
    monkeypatch.chdir(THU_MUC_GOC)
    df_goc = _nap_mau_rw().iloc[[0, 3]].copy().reset_index(drop=True)
    df_goc["OriginalPaperDOI"] = "10.1000/proceedings.shared"

    ket_qua = lam_sach(df_goc)
    assert ket_qua["Record ID"].nunique() == 2


def test_thong_ke_lam_sach_bat_bien(monkeypatch: pytest.MonkeyPatch) -> None:
    """So khop chinh xac thong_ke_lam_sach voi dap an tinh tay (6, 1, 4, 10)."""
    monkeypatch.chdir(THU_MUC_GOC)
    df_truoc = _nap_mau_rw()
    df_sau = lam_sach(df_truoc)
    thong_ke = thong_ke_lam_sach(df_truoc, df_sau)

    assert thong_ke == {
        "gia_tri_thieu": 6,
        "ban_ghi_trung": 1,
        "kieu_sai": 4,
        "danh_muc_chuan_hoa": 10,
    }


def test_thong_ke_lam_sach_bang_rong(monkeypatch: pytest.MonkeyPatch) -> None:
    """Nem DuLieuRongError khi bang truoc hoac bang sau truyen vao thong_ke_lam_sach rong."""
    monkeypatch.chdir(THU_MUC_GOC)
    df_truoc = _nap_mau_rw()
    df_sau = lam_sach(df_truoc)

    with pytest.raises(DuLieuRongError):
        thong_ke_lam_sach(df_truoc.iloc[0:0].copy(), df_sau)
    with pytest.raises(DuLieuRongError):
        thong_ke_lam_sach(df_truoc, df_sau.iloc[0:0].copy())


def test_bo_ghep_nguon_giu_nguyen_so_dong_va_ghi_log(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """BoGhepNguon giu nguyen 10 dong bai_nuoc va ghi log ma TW khong thuoc WB."""
    monkeypatch.chdir(THU_MUC_GOC)
    cfg = CauHinhDuAn("cau_hinh.yaml")
    bai_nuoc = BoLamSach(cfg).lam_sach(_nap_mau_rw())
    oa = NapOpenAlex(cfg, THU_MUC_MAU / "openalex_mau.json").nap()
    wb = NapWorldBank(cfg, THU_MUC_MAU / "worldbank_mau.json").nap()

    with caplog.at_level(logging.INFO):
        bang_ghep = BoGhepNguon(cfg).ghep(bai_nuoc, oa, wb)

    assert len(bang_ghep) == len(bai_nuoc) == 10
    for ten_cot in ("tong_cong_bo", "ten_wb", "khu_vuc", "nhom_thu_nhap", "la_asean"):
        assert ten_cot in bang_ghep.columns
    dong_tw = bang_ghep[bang_ghep["iso2"] == "TW"]
    assert len(dong_tw) == 1
    assert dong_tw["ten_wb"].isna().all()
    assert not bool(dong_tw["la_asean"].iloc[0])
    assert int(bang_ghep["la_asean"].sum()) == 9
    assert "TW" in caplog.text


def test_bo_ghep_nguon_chan_khoa_trung(monkeypatch: pytest.MonkeyPatch) -> None:
    """Nem DuLieuThuMucError khi OpenAlex hoac World Bank bi trung khoa."""
    monkeypatch.chdir(THU_MUC_GOC)
    cfg = CauHinhDuAn("cau_hinh.yaml")
    bai_nuoc = BoLamSach(cfg).lam_sach(_nap_mau_rw())
    oa = NapOpenAlex(cfg, THU_MUC_MAU / "openalex_mau.json").nap()
    wb = NapWorldBank(cfg, THU_MUC_MAU / "worldbank_mau.json").nap()
    bo_ghep = BoGhepNguon(cfg)

    oa_trung = pd.concat([oa, oa.iloc[[0]]], ignore_index=True)
    with pytest.raises(DuLieuThuMucError):
        bo_ghep.ghep(bai_nuoc, oa_trung, wb)

    wb_trung = pd.concat([wb, wb.iloc[[0]]], ignore_index=True)
    with pytest.raises(DuLieuThuMucError):
        bo_ghep.ghep(bai_nuoc, oa, wb_trung)
