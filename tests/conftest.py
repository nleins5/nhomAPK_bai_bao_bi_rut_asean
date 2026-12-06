import pandas as pd
import pytest

from rut_bai_asean.cau_hinh import CauHinhDuAn


@pytest.fixture
def bai_nuoc():
    pham_vi = CauHinhDuAn().pham_vi
    oa = []
    for ma in pham_vi["asean_iso2"]:
        for nam in range(2010, 2026):
            oa.append((ma, nam, 100))
    oa.append(("US", 2011, 100))
    wb = [(ma, "Upper middle income") for ma in pham_vi["asean_iso2"]]
    wb.append(("US", "High income"))
    gian_lan = "gian_lan_du_lieu_hinh_anh"
    paper_mill = "paper_mill_va_ai"
    df = pd.DataFrame([
        ("A", "VN", 2011, 3, [gian_lan, gian_lan], 10),
        ("A", "TH", 2011, 3, [gian_lan], 10),
        ("A", "US", 2011, 3, [gian_lan], 10),
        ("B", "VN", 2011, 1, [gian_lan], 12),
        ("C", "VN", 2019, 1, [paper_mill, gian_lan], 6),
        ("D", "VN", 2020, 1, ["thu_tuc_khong_ro"], 8),
    ], columns=["ma_bai", "iso2", "nam_rut", "so_nuoc", "nhom_ly_do", "do_tre_thang"])
    df.attrs["openalex"] = pd.DataFrame(oa, columns=["iso2", "nam", "tong_cong_bo"])
    df.attrs["worldbank"] = pd.DataFrame(wb, columns=["iso2", "nhom_thu_nhap"])
    return df
