import pytest
from PIL import Image

from rut_bai_asean import ve_bieu_do
from rut_bai_asean.lop_co_so import ThieuCotError


def test_ve_bieu_do_bon_png(bai_nuoc, tmp_path, capsys):
    duong_dan = ve_bieu_do(bai_nuoc, tmp_path)
    assert len(duong_dan) == 4
    assert set(duong_dan) == set(tmp_path.iterdir())
    for tep in duong_dan:
        with Image.open(tep) as anh:
            assert anh.format == "PNG"
            assert anh.info["dpi"][0] >= 150
    assert capsys.readouterr().out == ""


def test_ve_bieu_do_thieu_do_tre(bai_nuoc, tmp_path):
    with pytest.raises(ThieuCotError, match="do_tre_thang"):
        ve_bieu_do(bai_nuoc.drop(columns="do_tre_thang"), tmp_path)
    assert not list(tmp_path.iterdir())


def test_bieu_do_dung_quy_uoc_truc(bai_nuoc, monkeypatch, tmp_path):
    import matplotlib.pyplot as plt
    from matplotlib.patches import Wedge

    from rut_bai_asean.bieu_do import VeBieuDo
    from rut_bai_asean.phan_tich import PhanTichRutBai, _cau_hinh_phan_tich

    def khong_show(*_, **__):
        raise AssertionError("Khong duoc goi plt.show()")

    monkeypatch.setattr(plt, "show", khong_show)
    ve_bieu_do(bai_nuoc, tmp_path)
    cau_hinh = _cau_hinh_phan_tich()
    phan_tich = PhanTichRutBai(cau_hinh)
    ve = VeBieuDo(cau_hinh, phan_tich)
    bang = phan_tich.cac_bang(bai_nuoc)
    truc_gia_tri = {"_h1": "x", "_h2": "y", "_h3": "x", "_h4": "x"}
    for ten, truc_so in truc_gia_tri.items():
        hinh = getattr(ve, ten)(bang)
        vi_tri = [tuple(truc.get_position().bounds) for truc in hinh.axes]
        assert len(vi_tri) == len(set(vi_tri)), f"{ten} co hai truc chong nhau"
        for truc in hinh.axes:
            assert not any(isinstance(p, Wedge) for p in truc.patches), ten
            if truc_so == "x":
                assert truc.get_xlim()[0] == 0 and truc.get_xlabel(), ten
            else:
                assert truc.get_ylim()[0] == 0 and truc.get_ylabel(), ten
        plt.close(hinh)
