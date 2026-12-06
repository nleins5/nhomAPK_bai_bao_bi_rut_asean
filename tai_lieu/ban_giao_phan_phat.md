# Ban giao phan phan tich

Sau khi lam sach, bang can co `Record ID`, `iso2`, `nam_rut`,
`so_quoc_gia_bai`, `nhom_ly_do` va `do_tre_thang`.
Ma nhom ly do duoc phan cach bang dau cham phay.
Truoc khi goi ham phan tich, gan bang OpenAlex day du vao
`df.attrs["openalex"]` va bang World Bank vao `df.attrs["worldbank"]`.
Gan sau khi doc lai CSV vi CSV khong luu attrs. OpenAlex can bao gom ca
nuoc-nam khong co bao cao rut bai de tinh dung mau so.

Chay `python -m pytest -q` tu thu muc goc. Kiem thu dung du lieu mau offline.
`ban_giao_phan_phat.py` co ham xuat bang, hinh va tong hop 13 khoa de tich
hop vao `chay.py` sau khi hai buoc nap va lam sach co san.
Ten va luoc do cac CSV trong cau hinh hien la dau ra tam cua phan Phat,
can thong nhat voi bang ket qua trong tu dien du lieu truoc khi gop.
