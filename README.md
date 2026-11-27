# Pipeline thu thap va xu ly du lieu gia vang

Du an phuc vu **Bai A2 - Thu thap va xu ly du lieu Web**:

**Web/API -> Thu thap -> Lam sach -> Du lieu co cau truc -> CSV/JSON -> Doc lai -> Tim kiem/Sap xep -> Thong ke**

## Nguon du lieu

Chuong trinh lay gia hop dong tuong lai vang `GC=F` (USD/ounce) tu Yahoo Finance
Chart API cong khai. Du lieu duoc lay theo ngay trong khoang 1 thang gan nhat.
Can co ket noi Internet khi chay lan dau.

## Chay chuong trinh

```powershell
python gold_pipeline.py
```

Lenh tren mo truc tiep Web Dashboard tai `http://127.0.0.1:8050`. Hoac chay:

```powershell
python dash_app.py
```

Cai cac thu vien can thiet neu may chua co:

```powershell
python -m pip install dash plotly dash-bootstrap-components matplotlib
```

Dashboard tu mo trinh duyet. Chon khoang `1mo`, `3mo`, `6mo` hoac `1y` de cap
nhat du lieu; co the tim gia theo ngay va loc du lieu tren bieu do/bang. Moi lan
cap nhat cung luu bao cao thong ke vao `data/statistics_report.json`.

Ket qua duoc tao trong thu muc `data/`:

- `gold_prices.csv`: phu hop mo bang Excel.
- `gold_prices.json`: phu hop cho ung dung Python/API.
- `gold_prices_chart.png`: bieu do gia dong cua theo ngay, co duong trung binh
  va danh dau gia thap nhat/cao nhat.
- `statistics_report.json`: cac thong ke mo ta cua tap du lieu.

## Xu ly va kiem tra loi

- Loai bo ban ghi thieu gia, gia `null`, gia khong phai so, gia am/vo han.
- Chuyen Unix timestamp thanh ngay ISO `YYYY-MM-DD`.
- Loai trung ngay, sap xep tang dan theo ngay.
- Dung loi ro rang neu API loi, schema thay doi, mat mang, hoac con duoi 5 ban ghi.

## Thong ke

Chuong trinh tinh it nhat 3 thong ke co y nghia:

1. Gia trung binh, thap nhat va cao nhat.
2. Bien do gia va thay doi tu dau den cuoi ky.
3. Do lech chuan va muc thay doi trong ngay lon nhat.

Ham `plot_records()` dung chinh du lieu da doc lai tu CSV de tao bieu do PNG.
Tren bieu do, duong gia cho thay xu huong theo thoi gian; duong trung binh dung
de so sanh muc gia chung; hai diem danh dau cho biet khoang bien dong.

Trong code, ham `find_by_date()` minh hoa tim kiem theo ngay; danh sach sau khi
lam sach duoc sap xep tang dan trong `clean_records()`.

## Cau truc du lieu

Moi ban ghi la `GoldPrice` gom: `date`, `symbol`, `close_usd_per_ounce`, `source`.
Do la cau truc `dataclass`, giup du lieu ro rang va de chuyen sang CSV/JSON.

## Bao cao ngan

Xem [REPORT.md](REPORT.md) de co mo ta pipeline, ket qua mong doi va goi y noi
dung trinh bay/demo.
