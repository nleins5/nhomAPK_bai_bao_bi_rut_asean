"""Tai tu dong 3 nguon du lieu tho ve data/raw/ cho may trang."""

import argparse  # Phan tich tham so dong lenh (--cau-hinh, --ghi-de, --nguon-goc, --chay-luon)
import hashlib  # Kiem tra ma bam SHA-256 dam bao dung ban chot tren Google Drive
import logging  # Ghi nhat ky qua trinh tai du lieu (khong dung print trong src/)
from pathlib import Path
import sys

import requests  # Tai tep bang HTTP GET (stream=True cho tep lon)

if __name__ == "__main__":
    _SRC_DIR = Path(__file__).resolve().parents[1]
    if str(_SRC_DIR) not in sys.path:
        sys.path.insert(0, str(_SRC_DIR))

from rut_bai_asean.cau_hinh import CauHinhDuAn
from rut_bai_asean.lop_co_so import DuLieuThuMucError, LoiApiError
from rut_bai_asean.nap import BoDemAPI, NapOpenAlex, NapWorldBank

_LOGGER = logging.getLogger(__name__)
URL_DRIVE_DOWNLOAD = "https://drive.usercontent.google.com/download"
URL_RETRACTION_WATCH_MAC_DINH = (
    "https://gitlab.com/crossref/retraction-watch-data/-/raw/main/retraction_watch.csv"
)

# Ban chot ngay 17/12/2026 luu tren Google Drive (folder raw: 1abo3hRkcnARfYDJ5H74y_C-bpu5QMqKS)
BAN_CHOT_DRIVE: dict[str, tuple[str, str]] = {
    "retraction_watch_tho": (
        "1REQkhR36-j4_LCC2g5rE5dRKui9fRKdO",
        "9e63ffa897f3020e9e8181f870ec90431be7f75410ae2354d44204d8a0842b25",
    ),
    "openalex_dem_json": (
        "1bsGidoyAg2SYU1PNfzU6KbjzK5HifIJ4",
        "bd5e10579f27d7d22666e5452411227f93e92c789d2be7c17735ad278fd103d0",
    ),
    "worldbank_dem_json": (
        "1nuU0Ilhya2_HBjF9CTMJjROFGvVLE8XU",
        "d93eb093393004abb87815aa3bcc5cdc3e0c513b6d2af18481021ac4767f166a",
    ),
}


def _tai_tep_stream(
    url: str,
    tep_dich: Path,
    user_agent: str,
    thoi_gian_cho: float,
    tham_so: dict[str, str] | None = None,
    sha256_ky_vong: str = "",
) -> Path:
    """Tai tep qua HTTP stream=True, ghi qua tep tam va doi chieu SHA-256 neu co."""
    tep_dich.parent.mkdir(parents=True, exist_ok=True)
    tep_tam = tep_dich.with_name(tep_dich.name + ".part")
    bam = hashlib.sha256()  # hashlib.sha256(): tinh ma bam kiem tra toan ven tep
    try:
        with requests.get(
            url,
            params=tham_so,
            headers={"User-Agent": user_agent},
            timeout=thoi_gian_cho,
            stream=True,
        ) as phan_hoi:
            phan_hoi.raise_for_status()
            with tep_tam.open("wb") as tep_ghi:
                for khoi in phan_hoi.iter_content(chunk_size=1024 * 1024):
                    if khoi:
                        tep_ghi.write(khoi)
                        bam.update(khoi)
        if sha256_ky_vong and bam.hexdigest() != sha256_ky_vong:
            raise LoiApiError(
                f"Tep '{tep_dich.name}' sai SHA-256: nhan {bam.hexdigest()}, "
                f"ky vong {sha256_ky_vong}."
            )
        tep_tam.replace(tep_dich)
    except (requests.RequestException, OSError) as loi:
        if tep_tam.is_file():
            tep_tam.unlink(missing_ok=True)
        raise LoiApiError(f"Khong the tai tep '{tep_dich.name}': {loi}") from loi
    return tep_dich


def tai_tu_google_drive(
    cau_hinh: CauHinhDuAn,
    ghi_de: bool = False,
) -> dict[str, Path]:
    """Tai 3 tep du lieu ban chot (17/12/2026) tu Google Drive ve data/raw/.

    Tham so:
        cau_hinh: Doi tuong CauHinhDuAn cua du an.
        ghi_de: Neu True thi tai lai ngay ca khi tep da ton tai.

    Tra ve:
        Tu dien anh xa khoa duong dan toi Path tep da luu.

    Ngoai le:
        LoiApiError: Khi tai tu Google Drive that bai hoac sai ma SHA-256.
    """
    api_cfg = cau_hinh["api"] if "api" in cau_hinh else {}
    thoi_gian_cho = float(api_cfg.get("thoi_gian_cho_giay", 60))
    user_agent = str(api_cfg.get("user_agent", "rut-bai-asean/1.0"))

    ket_qua: dict[str, Path] = {}
    for khoa, (file_id, sha256_chuan) in BAN_CHOT_DRIVE.items():
        tep_dich = cau_hinh.lay_duong_dan(khoa)
        if tep_dich.is_file() and not ghi_de:
            _LOGGER.info("Bo qua tai '%s' vi tep da ton tai.", tep_dich)
            ket_qua[khoa] = tep_dich
            continue
        _LOGGER.info("Dang tai '%s' tu Google Drive (id=%s)...", tep_dich.name, file_id)
        _tai_tep_stream(
            URL_DRIVE_DOWNLOAD,
            tep_dich,
            user_agent=user_agent,
            thoi_gian_cho=thoi_gian_cho,
            tham_so={"id": file_id, "export": "download", "confirm": "t"},
            sha256_ky_vong=sha256_chuan,
        )
        _LOGGER.info(
            "Da tai xong '%s' (%d bytes, SHA-256 khop).",
            tep_dich.name,
            tep_dich.stat().st_size,
        )
        ket_qua[khoa] = tep_dich
    return ket_qua


def tai_retraction_watch(
    cau_hinh: CauHinhDuAn,
    ghi_de: bool = False,
) -> Path:
    """Tai tep CSV Retraction Watch tu nguon goc GitLab Crossref.

    Tham so:
        cau_hinh: Doi tuong CauHinhDuAn cua du an.
        ghi_de: Neu True thi tai lai ngay ca khi tep da ton tai.

    Tra ve:
        Doi tuong Path tro toi tep retraction_watch.csv da luu.

    Ngoai le:
        LoiApiError: Khi tai tep qua HTTP that bai.
    """
    tep_dich = cau_hinh.lay_duong_dan("retraction_watch_tho")
    if tep_dich.is_file() and not ghi_de:
        _LOGGER.info("Bo qua tai Retraction Watch vi tep da ton tai: '%s'.", tep_dich)
        return tep_dich

    api_cfg = cau_hinh["api"] if "api" in cau_hinh else {}
    rw_cfg = api_cfg.get("retraction_watch", {}) if isinstance(api_cfg, dict) else {}
    url = str(rw_cfg.get("url", URL_RETRACTION_WATCH_MAC_DINH))
    thoi_gian_cho = float(api_cfg.get("thoi_gian_cho_giay", 60))
    user_agent = str(api_cfg.get("user_agent", "rut-bai-asean/1.0"))

    _LOGGER.info("Dang tai Retraction Watch tu '%s'...", url)
    _tai_tep_stream(
        url,
        tep_dich,
        user_agent=user_agent,
        thoi_gian_cho=thoi_gian_cho,
    )
    _LOGGER.info("Da tai xong Retraction Watch (%d bytes).", tep_dich.stat().st_size)
    return tep_dich


def tai_du_lieu_tho(
    duong_dan_cau_hinh: str | Path = "cau_hinh.yaml",
    ghi_de: bool = False,
    tu_nguon_goc: bool = False,
) -> dict[str, Path]:
    """Tai du 3 nguon du lieu tho vao data/raw/ (mac dinh lay ban chot Google Drive).

    Tham so:
        duong_dan_cau_hinh: Duong dan toi tep cau_hinh.yaml.
        ghi_de: Neu True thi tai lai ngay ca khi tep trong data/raw/ da ton tai.
        tu_nguon_goc: Neu True thi tai realtime tu GitLab/OpenAlex/World Bank thay vi Drive.

    Tra ve:
        Tu dien anh xa ten nguon toi Path tep da tai trong data/raw/.

    Ngoai le:
        DuLieuThuMucError: Khi cau hinh hoac qua trinh tai bi loi.
    """
    cau_hinh = CauHinhDuAn(duong_dan_cau_hinh)
    if not tu_nguon_goc:
        ket_qua = tai_tu_google_drive(cau_hinh, ghi_de=ghi_de)
        return {
            "retraction_watch": ket_qua["retraction_watch_tho"],
            "openalex": ket_qua["openalex_dem_json"],
            "worldbank": ket_qua["worldbank_dem_json"],
        }

    tep_rw = tai_retraction_watch(cau_hinh, ghi_de=ghi_de)
    tep_oa = cau_hinh.lay_duong_dan("openalex_dem_json")
    tep_wb = cau_hinh.lay_duong_dan("worldbank_dem_json")
    if ghi_de:
        tep_oa.unlink(missing_ok=True)
        tep_wb.unlink(missing_ok=True)

    bo_dem = BoDemAPI(cau_hinh)
    bo_dem._cho_phep_goi_mang = True  # Cho phep goi mang rieng trong tac vu tai du lieu
    df_oa = NapOpenAlex(cau_hinh, duong_dan_tep=tep_oa, bo_dem=bo_dem).nap()
    df_wb = NapWorldBank(cau_hinh, duong_dan_tep=tep_wb, bo_dem=bo_dem).nap()
    _LOGGER.info(
        "San sang du lieu tho realtime: RW='%s', OpenAlex=%d dong, WorldBank=%d dong.",
        tep_rw,
        len(df_oa),
        len(df_wb),
    )
    return {
        "retraction_watch": tep_rw,
        "openalex": tep_oa,
        "worldbank": tep_wb,
    }


def _tao_bo_phan_tich() -> argparse.ArgumentParser:
    """Tao bo phan tich tham so dong lenh cho tai_du_lieu."""
    parser = argparse.ArgumentParser(
        description="Tai 3 nguon du lieu tho vao data/raw/ cho du an."
    )
    parser.add_argument(
        "--cau-hinh",
        default="cau_hinh.yaml",
        help="Duong dan toi tep cau_hinh.yaml (mac dinh: cau_hinh.yaml).",
    )
    parser.add_argument(
        "--ghi-de",
        action="store_true",
        help="Tai lai toan bo du tep trong data/raw/ da ton tai.",
    )
    parser.add_argument(
        "--nguon-goc",
        action="store_true",
        help="Tai realtime tu GitLab/OpenAlex/World Bank thay vi ban chot Google Drive.",
    )
    parser.add_argument(
        "--chay-luon",
        action="store_true",
        help="Sau khi tai xong thi chay luon chay.py --giai-doan tat-ca.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Diem vao dong lenh de tai du lieu tho va tuy chon chay pipeline.

    Tham so:
        argv: Danh sach tham so dong lenh (mac dinh lay tu sys.argv).

    Tra ve:
        Ma thoat 0 neu thanh cong, 1 neu co loi.
    """
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )
    args = _tao_bo_phan_tich().parse_args(argv)
    try:
        tai_du_lieu_tho(
            args.cau_hinh,
            ghi_de=args.ghi_de,
            tu_nguon_goc=args.nguon_goc,
        )
        if args.chay_luon:
            goc_du_an = Path(args.cau_hinh).resolve().parent
            if str(goc_du_an) not in sys.path:
                sys.path.insert(0, str(goc_du_an))
            import chay  # Nap diem vao pipeline o thu muc goc khi duoc yeu cau

            return int(chay.main(["--giai-doan", "tat-ca", "--cau-hinh", args.cau_hinh]))
    except DuLieuThuMucError as loi:
        _LOGGER.error("Loi tai du lieu: %s", loi)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
