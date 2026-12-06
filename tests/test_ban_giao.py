import json
from pathlib import Path
from time import perf_counter

from ban_giao_phan_phat import xuat_phan_phat
from rut_bai_asean.cau_hinh import CauHinhDuAn
from rut_bai_asean.phan_tich import _cau_hinh_phan_tich


def test_xuat_phan_phat_dung_cau_truc(bai_nuoc, tmp_path, monkeypatch, capsys):
    cau_hinh = _cau_hinh_phan_tich()
    chung = CauHinhDuAn()
    for muc in ('du_an', 'duong_dan', 'bang_phan_tich'):
        cau_hinh[muc] = chung.lay_muc(muc)
    monkeypatch.chdir(tmp_path)
    thong_ke = dict(gia_tri_thieu=0, ban_ghi_trung=0, kieu_sai=0, danh_muc_chuan_hoa=0)
    tom_tat = xuat_phan_phat(bai_nuoc, cau_hinh, 10, thong_ke, [], bat_dau=perf_counter())
    assert set(tom_tat) == {
        "nhom", "thanh_vien", "cau_hoi", "nguon_du_lieu", "so_dong_tho", "so_dong_sach",
        "thong_ke_lam_sach", "ket_qua", "hinh", "bang", "seed", "phien_ban_python",
        "thoi_gian_chay_giay",
    }
    assert tom_tat["nhom"] == cau_hinh["du_an"]["nhom"]
    assert len(tom_tat["hinh"]) == 4 and len(tom_tat["bang"]) == 7
    for tep in tom_tat["hinh"] + tom_tat["bang"]:
        assert Path(tep).is_file() and not Path(tep).is_absolute()
    doc_lai = json.loads(Path("ket_qua/tom_tat.json").read_text(encoding="utf-8"))
    assert doc_lai == tom_tat
    assert capsys.readouterr().out == ""
