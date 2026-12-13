import json

import pandas as pd
import pytest

from rut_bai_asean import tong_hop, tra_loi_cau_hoi
from rut_bai_asean.lop_co_so import DuLieuKhongHopLeError, DuLieuRongError, ThieuCotError
from rut_bai_asean.phan_tich import PhanTichRutBai, _cau_hinh_phan_tich


def test_tong_hop_mau_so_khong_cong_lap(bai_nuoc):
    bang = tong_hop(bai_nuoc, ["iso2", "ky"]).set_index(["iso2", "ky"])
    vn = bang.loc[("VN", 1)]
    assert vn["tong_cong_bo"] == 800
    assert vn["dem_nguyen"] == 2
    assert vn["dem_phan_so"] == pytest.approx(1 + 1 / 3)
    assert vn["ty_le_dem_nguyen"] == 25
    assert bang.loc[("BN", 1), "ty_le_dem_nguyen"] == 0


def test_tong_hop_thieu_cot(bai_nuoc):
    with pytest.raises(ThieuCotError, match="so_nuoc"):
        tong_hop(bai_nuoc.drop(columns="so_nuoc"), ["iso2"])


def test_tong_hop_bang_rong(bai_nuoc):
    with pytest.raises(DuLieuRongError):
        tong_hop(bai_nuoc.iloc[:0], ["iso2"])


def test_tong_hop_khoa_openalex_trung(bai_nuoc):
    oa = bai_nuoc.attrs["openalex"]
    bai_nuoc.attrs["openalex"] = pd.concat([oa, oa.iloc[:1]])
    with pytest.raises(DuLieuKhongHopLeError, match="OpenAlex"):
        tong_hop(bai_nuoc, ["iso2", "ky"])


def test_tong_hop_khoa_worldbank_trung(bai_nuoc):
    wb = bai_nuoc.attrs["worldbank"]
    bai_nuoc.attrs["worldbank"] = pd.concat([wb, wb.iloc[:1]])
    with pytest.raises(DuLieuKhongHopLeError, match="World Bank"):
        tong_hop(bai_nuoc, ["iso2", "ky"])


def test_tra_loi_cau_hoi_xep_hang_va_ly_do(bai_nuoc):
    kq = tra_loi_cau_hoi(bai_nuoc)
    assert kq["hang_vn_dem_nguyen_ky_1"] == 1
    assert kq["hang_vn_dem_phan_so_ky_2"] == 1
    assert kq["he_so_asean_dem_nguyen"] == pytest.approx(2 / 3)
    assert kq["he_so_vn_dem_phan_so"] == pytest.approx(1.5)
    assert kq["ly_do_tang_nhat"] == "paper_mill_va_ai"
    assert kq["muc_tang_diem_phan_tram"] == 100
    assert kq["do_tre_vn_trung_vi_thang_ky_1"] == 11
    assert kq["do_tre_vn_trung_vi_ngay_ky_1"] == pytest.approx(11 * 30.4375)
    json.dumps(kq, allow_nan=False)
    p = PhanTichRutBai(_cau_hinh_phan_tich())
    bang = p.cac_bang(bai_nuoc)
    ly_do = bang["ly_do"].set_index(["ky", "nhom_ly_do"])
    assert ly_do.loc[(1, "gian_lan_du_lieu_hinh_anh"), "so_bai"] == 2
    assert bang["tom_tat_do_tre"].set_index(["iso2", "ky"]).loc[("VN", 1), "iqr_thang"] == 1


def test_tra_loi_cau_hoi_thieu_mau_so(bai_nuoc):
    oa = bai_nuoc.attrs["openalex"]
    bai_nuoc.attrs["openalex"] = oa[~((oa["iso2"] == "VN") & (oa["nam"] == 2010))]
    kq = tra_loi_cau_hoi(bai_nuoc)
    assert kq["he_so_vn_dem_nguyen"] is None
    assert kq["he_so_asean_dem_nguyen"] is None
    assert kq["hang_vn_dem_nguyen_ky_1"] is None


def test_tra_loi_cau_hoi_khong_sua_df(bai_nuoc, capsys):
    truoc = bai_nuoc.copy(deep=True)
    assert tra_loi_cau_hoi(bai_nuoc) == tra_loi_cau_hoi(bai_nuoc)
    pd.testing.assert_frame_equal(bai_nuoc, truoc)
    for khoa in ("openalex", "worldbank"):
        pd.testing.assert_frame_equal(bai_nuoc.attrs[khoa], truoc.attrs[khoa])
    assert capsys.readouterr().out == ""


def test_tra_loi_cau_hoi_theo_tu_dien_du_lieu(bai_nuoc):
    ket_qua = tra_loi_cau_hoi(bai_nuoc)
    bang_nhom = bai_nuoc.rename(columns={"ma_bai": "Record ID", "so_nuoc": "so_quoc_gia_bai"})
    bang_nhom["nhom_ly_do"] = bang_nhom["nhom_ly_do"].str.join("; ")
    assert tra_loi_cau_hoi(bang_nhom) == ket_qua


def test_tong_hop_ly_do_moi_bai_mot_lan(bai_nuoc):
    bang = tong_hop(bai_nuoc, ["ky", "nhom_ly_do"]).set_index(["ky", "nhom_ly_do"])
    gian_lan = bang.loc[(1, "gian_lan_du_lieu_hinh_anh")]
    assert gian_lan["dem_nguyen"] == 2
    assert gian_lan["dem_phan_so"] == pytest.approx(2)
    theo_nuoc = tong_hop(bai_nuoc, ["iso2", "nhom_ly_do"]).set_index(["iso2", "nhom_ly_do"])
    assert theo_nuoc.loc[("VN", "gian_lan_du_lieu_hinh_anh"), "dem_nguyen"] == 3


def test_tong_hop_khong_cong_trung_mau_so(bai_nuoc):
    truoc = tong_hop(bai_nuoc, ["iso2", "ky"])
    bang = bai_nuoc.copy()
    bang.attrs = {}
    bang = pd.concat([bang, bang.iloc[[0, 3]]], ignore_index=True)
    bang["tong_cong_bo"] = 100
    bang.attrs = bai_nuoc.attrs
    pd.testing.assert_frame_equal(tong_hop(bang, ["iso2", "ky"]), truoc)
    assert tra_loi_cau_hoi(bang) == tra_loi_cau_hoi(bai_nuoc)


def test_tong_hop_nhom_thu_nhap_bo_cap_thieu_mau(bai_nuoc):
    # Bo mau so OpenAlex cua Viet Nam nam 2019: nhom thu nhap van phai co ty le,
    # tinh tren 79 cap nuoc-nam con mau so; rieng Viet Nam ky 2 van de trong.
    oa = bai_nuoc.attrs["openalex"]
    bai_nuoc.attrs["openalex"] = oa[~((oa["iso2"] == "VN") & (oa["nam"] == 2019))]
    bang = PhanTichRutBai(_cau_hinh_phan_tich()).cac_bang(bai_nuoc)
    nhom = bang["thu_nhap"].set_index(["nhom_thu_nhap", "ky"]).loc[("Upper middle income", 2)]
    assert nhom["so_cap"] - nhom["so_cap_co_mau"] == 1
    assert nhom["tong_cong_bo"] == 7900
    # Chi bai D (2020) duoc tinh; bai C (2019) bi bo cung voi mau so cua no
    assert nhom["ty_le_dem_nguyen"] == pytest.approx(10000 / 7900)
    vn = bang["xep_hang"].set_index(["iso2", "ky"]).loc[("VN", 2)]
    assert pd.isna(vn["ty_le_dem_nguyen"])
