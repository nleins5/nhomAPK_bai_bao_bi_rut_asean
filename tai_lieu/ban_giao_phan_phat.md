# Ban giao phan phan tich

Sau khi lam sach, bang can co `Record ID`, `iso2`, `nam_rut`,
`so_quoc_gia_bai`, `nhom_ly_do` va `do_tre_thang`.
Ma nhom ly do duoc phan cach bang dau cham phay.
Truoc khi goi ham phan tich, gan bang OpenAlex day du vao
`df.attrs["openalex"]` va bang World Bank vao `df.attrs["worldbank"]`.
Gan sau khi doc lai CSV vi CSV khong luu attrs. OpenAlex can bao gom ca
nuoc-nam khong co bao cao rut bai de tinh dung mau so.

Chay `python -m pytest -q` tu thu muc goc. Kiem thu dung du lieu mau offline.
`chay.py` luu ba bang da nap vao `data/interim/`, luu bang sach vao
`data/processed/`, sau do phan tich va ve hinh. Neu chay rieng tung buoc,
chay theo thu tu `nap`, `lam-sach`, `phan-tich`, `bieu-do`.
`ban_giao_phan_phat.py` chua ham ghi bang va tom tat 13 khoa.

Hai diem noi voi ma cua nhom nam trong `_nap_nguon` va `_lam_sach_va_ghep`.
Can doi chieu cac chu ky tai hai diem nay va chay lai voi `nap.py` va
`lam_sach.py` that sau khi nhom dua chung len repo. Ca kiem thu quy trinh
hien dung bo nap va bo lam sach gia lap.
Ten va luoc do cac CSV trong cau hinh hien la dau ra tam cua phan Phat,
can thong nhat voi bang ket qua trong tu dien du lieu truoc khi gop.
