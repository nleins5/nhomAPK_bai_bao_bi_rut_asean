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
