# scripts/diagnose_sessions.py
from pathlib import Path
import pandas as pd

REAL_DIR = Path("data/real")


def diagnose():
    files = sorted(REAL_DIR.glob("*.parquet"))
    if not files:
        print("❌ Không tìm thấy file .parquet nào trong data/real/")
        return

    print(f"🔎 Tìm thấy {len(files)} file parquet trong {REAL_DIR}:")
    dfs = []
    for f in files:
        df = pd.read_parquet(f)
        print(f"\n--- File: {f.name} ({len(df)} dòng) ---")
        time_col = "timestamp_vn" if "timestamp_vn" in df.columns else df.columns[0]
        ts = pd.to_datetime(df[time_col])
        if ts.dt.tz is None:
            ts = ts.dt.tz_localize("Asia/Ho_Chi_Minh")
        else:
            ts = ts.dt.tz_convert("Asia/Ho_Chi_Minh")

        df["_ts"] = ts
        df["_date"] = ts.dt.date
        df["_hour"] = ts.dt.hour
        print(f"Khoảng thời gian: {ts.min()} -> {ts.max()}")
        print("Phân bố số dòng theo ngày & giờ (ICT):")
        pivot = df.pivot_table(
            index="_date", columns="_hour", values=time_col, aggfunc="count", fill_value=0
        )
        print(pivot)
        dfs.append(df)

    full = pd.concat(dfs, ignore_index=True)
    morning_rows = full[full["_hour"].isin([9, 10, 11])]
    afternoon_rows = full[full["_hour"].isin([13, 14])]
    print("\n=== TỔNG KẾT ===")
    print(f"Tổng dòng phiên sáng (09h-11h): {len(morning_rows)}")
    print(f"Tổng dòng phiên chiều (13h-14h): {len(afternoon_rows)}")
    if len(morning_rows) == 0:
        print("⚠️ CẢNH BÁO: 100% thiếu phiên sáng -> Lỗi nằm ở khâu kéo/phân trang API hoặc inner-join!")


if __name__ == "__main__":
    diagnose()
