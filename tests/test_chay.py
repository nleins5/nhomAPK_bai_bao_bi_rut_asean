import json
import warnings
from pathlib import Path
from types import SimpleNamespace

import pandas as pd

import chay


def test_chay_tat_ca_voi_du_lieu_mau(bai_nuoc, monkeypatch, tmp_path, capsys):
    cau_hinh = Path("cau_hinh.yaml").resolve()
    oa = bai_nuoc.attrs["openalex"]
    wb = bai_nuoc.attrs["worldbank"]
    sach = bai_nuoc.rename(columns={"ma_bai": "Record ID", "so_nuoc": "so_quoc_gia_bai"})
    sach["nhom_ly_do"] = sach["nhom_ly_do"].str.join(";")
    sach.attrs.clear()
    rw = pd.DataFrame({"Record ID": ["A", "B", "C", "D"]})
    nap = SimpleNamespace(
        nap_du_lieu=lambda _: rw,
        NapOpenAlex=lambda _: SimpleNamespace(nap=lambda: oa),
        NapWorldBank=lambda _: SimpleNamespace(nap=lambda: wb),
    )
    def lam_sach_co_canh_bao(rw):
        warnings.warn("canh bao thu", UserWarning)
        return sach

    lam_sach = SimpleNamespace(
        BoLamSach=lambda _: SimpleNamespace(lam_sach=lam_sach_co_canh_bao),
        thong_ke_lam_sach=lambda *_: dict(
            gia_tri_thieu=0, ban_ghi_trung=0, kieu_sai=0, danh_muc_chuan_hoa=0
        ),
        BoGhepNguon=lambda _: SimpleNamespace(ghep=lambda bang, oa, wb: bang),
    )
    tai_du_lieu = SimpleNamespace(tai_tu_google_drive=lambda *_: {})
    monkeypatch.setattr(chay, "_mo_mo_dun", lambda ten, _: {"nap": nap,
                                                          "lam_sach": lam_sach,
                                                          "tai_du_lieu": tai_du_lieu}[ten])
    monkeypatch.chdir(tmp_path)
    assert chay.main(["--giai-doan", "tat-ca", "--cau-hinh", str(cau_hinh)]) == 0
    ket_qua = capsys.readouterr()
    assert ket_qua.out.splitlines() == [
        "[xong] nap", "[xong] lam-sach", "[xong] phan-tich", "[xong] bieu-do",
    ]
    assert ket_qua.err == ""
    tep_tom_tat = Path("ket_qua/tom_tat.json")
    tom_tat = json.loads(tep_tom_tat.read_text(encoding="utf-8"))
    assert set(tom_tat) == {
        "nhom", "thanh_vien", "cau_hoi", "nguon_du_lieu", "so_dong_tho", "so_dong_sach",
        "thong_ke_lam_sach", "ket_qua", "hinh", "bang", "seed", "phien_ban_python",
        "thoi_gian_chay_giay",
    }
    assert tom_tat["so_dong_tho"] == 4
    assert len(tom_tat["hinh"]) == 4 and len(tom_tat["bang"]) == 7
    assert all(Path(tep).is_file() for tep in tom_tat["hinh"] + tom_tat["bang"])
    assert tom_tat["ket_qua"]["hang_vn_dem_nguyen_ky_1"] == 1
    log = Path("ket_qua/nhat_ky.log").read_text(encoding="utf-8")
    assert "Bat dau nap" in log and "dong vao=" in log
    assert "canh bao thu" in log


def test_chay_phan_tich_thieu_bang_sach(monkeypatch, tmp_path, capsys):
    cau_hinh = Path("cau_hinh.yaml").resolve()
    monkeypatch.chdir(tmp_path)
    assert chay.main(["--giai-doan", "phan-tich", "--cau-hinh", str(cau_hinh)]) == 1
    ket_qua = capsys.readouterr()
    assert ket_qua.out == ""
    assert "bai_rut_asean_sach.csv" in ket_qua.err
    assert "Traceback" not in ket_qua.err


def test_doc_csv_giu_ma_na_cua_namibia(tmp_path):
    tep = tmp_path / "bang.csv"
    chay._ghi_csv(tep, pd.DataFrame({"iso2": ["NA", "VN", None], "tong_cong_bo": [1, 2, None]}))
    bang = chay._doc_csv(tep)
    assert bang["iso2"].iloc[0] == "NA"
    assert pd.isna(bang["iso2"].iloc[2])
    assert pd.isna(bang["tong_cong_bo"].iloc[2])
