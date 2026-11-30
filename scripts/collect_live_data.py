"""
Script tự động thu thập & lưu trữ dữ liệu thật từ VPBankS NEO API (100% Read-Only).
Mục đích:
- Thu thập trong khung giờ giao dịch Việt Nam (Sáng 09:00–11:30, Chiều 13:00–14:45, UTC+7)
- Tuân thủ Rate Limit <= 5 RPS (chu kỳ lấy mẫu mặc định 5s/lần)
- Áp dụng bộ làm sạch dữ liệu (loại NaN, trùng lặp, Ask1 < Bid1, giá/khối lượng <= 0)
- Lưu theo từng phiên vào data/real/vn30_neo_YYYYMMDD.parquet (cột source="NEO_API")
"""
import argparse
import sys
import time
from datetime import datetime, time as dt_time
from pathlib import Path
from typing import Optional
from zoneinfo import ZoneInfo

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.config import (
    TIMEZONE,
    DEFAULT_FUTURE_SYMBOL,
    DEFAULT_UNDERLYING_SYMBOL,
)
from src.neo_api.client import NeoAPIClient, parse_neo_quotes_to_tick
from src.data.storage import save_real_ticks

VN_TZ = ZoneInfo(TIMEZONE)


def is_vn_trading_session(now_vn: Optional[datetime] = None) -> bool:
    """Kiểm tra thời điểm hiện tại có nằm trong phiên giao dịch VN (T2-T6, 09:00-11:30 & 13:00-14:45 ICT)."""
    dt = now_vn or datetime.now(VN_TZ)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=VN_TZ)
    else:
        dt = dt.astimezone(VN_TZ)

    if dt.weekday() >= 5:
        return False
    t = dt.time()
    in_morning = dt_time(9, 0, 0) <= t <= dt_time(11, 30, 0)
    in_afternoon = dt_time(13, 0, 0) <= t <= dt_time(14, 45, 0)
    return in_morning or in_afternoon


def clean_real_ticks_df(df: pd.DataFrame) -> pd.DataFrame:
    """
    Làm sạch dữ liệu tick thu thập từ NEO API:
    - Loại bỏ NaN ở timestamp / giá cơ sở / giá phái sinh
    - Loại bỏ bản ghi trùng lặp timestamp
    - Loại bỏ giá <= 0, khối lượng âm, hoặc sổ lệnh bất thường (ask_price_1 < bid_price_1)
    """
    if df is None or df.empty:
        return pd.DataFrame()

    cleaned = df.copy()
    required_cols = ["timestamp", "underlying_price", "futures_price"]
    for col in required_cols:
        if col not in cleaned.columns:
            return pd.DataFrame()

    cleaned = cleaned.dropna(subset=required_cols)
    cleaned = cleaned[(cleaned["underlying_price"] > 0) & (cleaned["futures_price"] > 0)]

    if "bid_price_1" in cleaned.columns and "ask_price_1" in cleaned.columns:
        valid_book = ~(
            (cleaned["bid_price_1"] > 0)
            & (cleaned["ask_price_1"] > 0)
            & (cleaned["ask_price_1"] < cleaned["bid_price_1"])
        )
        cleaned = cleaned[valid_book]

    vol_cols = [
        c for c in [
            "bid_vol_1", "bid_vol_2", "bid_vol_3",
            "ask_vol_1", "ask_vol_2", "ask_vol_3",
            "matched_volume",
        ]
        if c in cleaned.columns
    ]
    if vol_cols:
        cleaned = cleaned[(cleaned[vol_cols].fillna(0) >= 0).all(axis=1)]

    cleaned["source"] = "NEO_API"
    cleaned["data_source"] = "NEO_API"
    cleaned = cleaned.drop_duplicates(subset=["timestamp"], keep="last")
    return cleaned.sort_values("timestamp").reset_index(drop=True)


def flush_records(records: list) -> Optional[Path]:
    """Làm sạch và lưu nối tiếp batch ticks theo từng ngày giao dịch (UTC+7)."""
    if not records:
        return None
    raw_df = pd.DataFrame(records)
    clean_df = clean_real_ticks_df(raw_df)
    if clean_df.empty:
        return None

    last_saved = None
    for session_day, group_df in clean_df.groupby("session_date"):
        date_key = str(session_day).replace("-", "")
        last_saved = save_real_ticks(group_df.reset_index(drop=True), session_date=date_key, file_prefix="vn30_neo")
    return last_saved


def start_collector(
    interval_seconds: float = 5.0,
    max_records: int = 2000,
    ignore_trading_hours: bool = False,
) -> None:
    client = NeoAPIClient()
    if not client.authenticate():
        print(f"❌ Không thể xác thực NEO API ({client.last_error}). Hãy chạy scripts/test_neo_connection.py trước.")
        return

    print("📡 BẮT ĐẦU THU THẬP DỮ LIỆU THẬT TỪ VPBANKS NEO API (READ-ONLY)")
    print(f"⏱️ Chu kỳ lấy mẫu: {interval_seconds}s/lần | Lưu tại: data/real/vn30_neo_YYYYMMDD.parquet")
    print("🕒 Khung giờ chuẩn ICT (UTC+7): Sáng 09:00–11:30 | Chiều 13:00–14:45")
    print("🛑 Bấm Ctrl + C để dừng thu thập an toàn.\n")

    records = []
    count = 0
    sleep_interval = max(1.0, float(interval_seconds))

    try:
        while count < max_records:
            now_vn = datetime.now(VN_TZ)
            if not ignore_trading_hours and not is_vn_trading_session(now_vn):
                if records:
                    saved = flush_records(records)
                    records.clear()
                    if saved:
                        print(f"💾 Đã lưu batch trước giờ nghỉ vào: {saved}")
                print(f"[{now_vn.strftime('%H:%M:%S ICT')}] ◷ Ngoài giờ giao dịch (09:00–11:30, 13:00–14:45). Chờ 30s...")
                time.sleep(30)
                continue

            quote_f = client.get_market_quote(DEFAULT_FUTURE_SYMBOL)
            quote_s = client.get_index_quote(DEFAULT_UNDERLYING_SYMBOL)
            tick = parse_neo_quotes_to_tick(
                quote_f,
                quote_s,
                futures_symbol=DEFAULT_FUTURE_SYMBOL,
                underlying_symbol=DEFAULT_UNDERLYING_SYMBOL,
            )

            if tick:
                records.append(tick)
                count += 1
                basis = tick["futures_price"] - tick["underlying_price"]
                print(
                    f"[{tick['timestamp']} ICT] VN30: {tick['underlying_price']:.2f} | "
                    f"{tick['futures_symbol']}: {tick['futures_price']:.1f} | Basis: {basis:+.2f} | Ticks: {count}"
                )

                if len(records) >= 10:
                    flush_records(records)
                    records.clear()
            else:
                err_f = quote_f.get("error") if isinstance(quote_f, dict) else "N/A"
                err_s = quote_s.get("error") if isinstance(quote_s, dict) else "N/A"
                print(f"⚠️ Bỏ qua tick chưa hợp lệ (F={err_f}, S={err_s})")

            time.sleep(sleep_interval)

    except KeyboardInterrupt:
        print("\n⏹️ Đã dừng thu thập thủ công bởi người dùng.")
    finally:
        saved_path = flush_records(records)
        if saved_path:
            print(f"💾 Đã lưu phần dữ liệu còn lại vào: {saved_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Thu thập dữ liệu thật VN30 & VN30F1M từ VPBankS NEO API")
    parser.add_argument("--interval", type=float, default=5.0, help="Chu kỳ lấy mẫu (giây), mặc định 5s")
    parser.add_argument("--max-records", type=int, default=2000, help="Số tick tối đa mỗi lần chạy")
    parser.add_argument("--ignore-hours", action="store_true", help="Chạy cả ngoài khung giờ giao dịch (dùng khi test)")
    args = parser.parse_args()

    start_collector(
        interval_seconds=args.interval,
        max_records=args.max_records,
        ignore_trading_hours=args.ignore_hours,
    )
