"""Pipeline thu thap va xu ly du lieu gia vang.

Nguon du lieu: Yahoo Finance Chart API, ma GC=F (hop dong tuong lai vang
theo USD/ounce). Chuong trinh co the chay truc tiep bang Python 3.9+.
"""

from __future__ import annotations

import csv
import json
import math
import statistics
import subprocess
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


SYMBOL = "GC=F"
API_URL = (
    "https://query1.finance.yahoo.com/v8/finance/chart/"
    f"{SYMBOL}?range=1mo&interval=1d"
)
DATA_DIR = Path("data")
CSV_PATH = DATA_DIR / "gold_prices.csv"
JSON_PATH = DATA_DIR / "gold_prices.json"
CHART_PATH = DATA_DIR / "gold_prices_chart.png"
REPORT_PATH = DATA_DIR / "statistics_report.json"


@dataclass(frozen=True)
class GoldPrice:
    date: str
    symbol: str
    close_usd_per_ounce: float
    source: str = "Yahoo Finance Chart API"


def fetch_json(url: str = API_URL) -> dict[str, Any]:
    """Lay JSON tu API va bao loi ro rang khi mang/schema khong hop le."""
    request = Request(url, headers={"User-Agent": "gold-price-student-project/1.0"})
    try:
        with urlopen(request, timeout=20) as response:
            if response.status != 200:
                raise RuntimeError(f"API tra ve HTTP {response.status}.")
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        raise RuntimeError(f"Khong the truy cap API (HTTP {exc.code}).") from exc
    except URLError as exc:
        raise RuntimeError(f"Loi ket noi API: {exc.reason}.") from exc
    except json.JSONDecodeError as exc:
        raise RuntimeError("API tra ve du lieu JSON khong hop le.") from exc


def build_api_url(period: str) -> str:
    """Tao URL API voi khoang thoi gian hop le."""
    allowed_periods = {"1mo", "3mo", "6mo", "1y"}
    if period not in allowed_periods:
        raise ValueError("Khoang thoi gian phai la 1mo, 3mo, 6mo hoac 1y.")
    return (
        "https://query1.finance.yahoo.com/v8/finance/chart/"
        f"{SYMBOL}?range={period}&interval=1d"
    )


def clean_records(payload: dict[str, Any]) -> list[GoldPrice]:
    """Chuyen response thô thanh danh sach ban ghi hop le, khong trung ngay."""
    try:
        result = payload["chart"]["result"][0]
        timestamps = result["timestamp"]
        closes = result["indicators"]["quote"][0]["close"]
    except (KeyError, IndexError, TypeError) as exc:
        raise ValueError("Thieu truong bat buoc trong response cua API.") from exc

    if not isinstance(timestamps, list) or not isinstance(closes, list):
        raise ValueError("Truong timestamp/close trong response khong phai danh sach.")

    records: dict[str, GoldPrice] = {}
    for timestamp, close in zip(timestamps, closes):
        if close is None:
            continue
        try:
            value = float(close)
            date = datetime.fromtimestamp(int(timestamp), tz=timezone.utc).date().isoformat()
        except (TypeError, ValueError, OverflowError):
            continue
        if not math.isfinite(value) or value <= 0:
            continue
        records[date] = GoldPrice(date, SYMBOL, round(value, 2))

    cleaned = sorted(records.values(), key=lambda item: item.date)
    if len(cleaned) < 5:
        raise ValueError(f"Chi con {len(cleaned)} ban ghi hop le; can toi thieu 5.")
    return cleaned


def save_records(records: list[GoldPrice]) -> None:
    """Luu cung mot tap du lieu da lam sach o ca CSV va JSON."""
    DATA_DIR.mkdir(exist_ok=True)
    with CSV_PATH.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=asdict(records[0]).keys())
        writer.writeheader()
        writer.writerows(asdict(record) for record in records)
    with JSON_PATH.open("w", encoding="utf-8") as file:
        json.dump([asdict(record) for record in records], file, ensure_ascii=False, indent=2)


def load_records(path: Path = CSV_PATH) -> list[GoldPrice]:
    """Doc lai CSV va kiem tra du lieu so truoc khi phan tich."""
    if not path.exists():
        raise FileNotFoundError(f"Khong tim thay file du lieu: {path}")
    with path.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    try:
        return [
            GoldPrice(row["date"], row["symbol"], float(row["close_usd_per_ounce"]), row["source"])
            for row in rows
        ]
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("CSV co cot thieu hoac gia tri khong dung dinh dang.") from exc


def plot_records(records: list[GoldPrice], output_path: Path = CHART_PATH) -> None:
    """Ve bieu do gia dong cua va luu thanh anh PNG."""
    if not records:
        raise ValueError("Khong co du lieu de ve bieu do.")

    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.dates as mdates
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise RuntimeError(
            "Chua cai matplotlib. Hay chay: python -m pip install matplotlib"
        ) from exc

    dates = [datetime.strptime(record.date, "%Y-%m-%d") for record in records]
    prices = [record.close_usd_per_ounce for record in records]
    average_price = statistics.mean(prices)
    minimum_index = prices.index(min(prices))
    maximum_index = prices.index(max(prices))

    output_path.parent.mkdir(exist_ok=True)
    figure, axis = plt.subplots(figsize=(11, 6))
    axis.plot(dates, prices, marker="o", linewidth=2, label="Gold closing price")
    axis.axhline(
        average_price,
        color="orange",
        linestyle="--",
        label=f"Average: {average_price:.2f} USD/ounce",
    )
    axis.scatter(
        dates[minimum_index],
        prices[minimum_index],
        color="red",
        zorder=3,
        label=f"Minimum: {prices[minimum_index]:.2f}",
    )
    axis.scatter(
        dates[maximum_index],
        prices[maximum_index],
        color="green",
        zorder=3,
        label=f"Maximum: {prices[maximum_index]:.2f}",
    )
    axis.set_title("Gold price evaluation")
    axis.set_xlabel("Date")
    axis.set_ylabel("USD per ounce")
    axis.grid(alpha=0.3)
    axis.legend()
    axis.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m-%d"))
    figure.autofmt_xdate()
    figure.tight_layout()
    figure.savefig(output_path, dpi=150)
    plt.close(figure)


def statistics_report(records: list[GoldPrice]) -> dict[str, float | int]:
    """Tinh ba nhom thong ke co y nghia: trung binh, bien do va bien dong."""
    prices = [record.close_usd_per_ounce for record in records]
    changes = [
        (current - previous) / previous * 100
        for previous, current in zip(prices, prices[1:])
        if previous
    ]
    return {
        "so_luong_ban_ghi": len(records),
        "gia_trung_binh_usd_ounce": round(statistics.mean(prices), 2),
        "gia_thap_nhat_usd_ounce": round(min(prices), 2),
        "gia_cao_nhat_usd_ounce": round(max(prices), 2),
        "bien_do_gia_usd_ounce": round(max(prices) - min(prices), 2),
        "thay_doi_tu_dau_den_cuoi_phan_tram": round((prices[-1] - prices[0]) / prices[0] * 100, 2),
        "do_lech_chuan_usd_ounce": round(statistics.stdev(prices), 2) if len(prices) > 1 else 0.0,
        "thay_doi_ngay_lon_nhat_phan_tram": round(max(changes, key=abs), 2) if changes else 0.0,
    }


def save_statistics_report(report: dict[str, float | int]) -> None:
    """Luu thong ke ra JSON de co the mo lai bang ung dung khac."""
    DATA_DIR.mkdir(exist_ok=True)
    with REPORT_PATH.open("w", encoding="utf-8") as file:
        json.dump(report, file, ensure_ascii=False, indent=2)


def find_by_date(records: list[GoldPrice], date: str) -> GoldPrice | None:
    """Tim kiem ban ghi theo ngay ISO YYYY-MM-DD."""
    return next((record for record in records if record.date == date), None)


def print_statistics(records: list[GoldPrice]) -> None:
    """In va luu thong ke cua tap du lieu."""
    report = statistics_report(records)
    print("Thong ke:")
    for key, value in report.items():
        print(f"   - {key}: {value}")
    save_statistics_report(report)
    print(f"Da luu bao cao: {REPORT_PATH}")


def update_data(period: str = "1mo") -> list[GoldPrice]:
    """Tai, lam sach va luu du lieu theo khoang thoi gian."""
    print(f"Thu thap du lieu {SYMBOL} trong {period}...")
    records = clean_records(fetch_json(build_api_url(period)))
    print(f"2. Lam sach: {len(records)} ban ghi hop le.")
    save_records(records)
    loaded = load_records()
    plot_records(loaded)
    print(f"Da luu: {CSV_PATH}, {JSON_PATH} va {CHART_PATH}")
    print_statistics(loaded)
    return loaded


if __name__ == "__main__":
    subprocess.run([sys.executable, "dash_app.py"])
