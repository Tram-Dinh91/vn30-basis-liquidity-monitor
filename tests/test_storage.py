"""Unit tests cho module tạo, đọc dữ liệu, auto-sync và Resilience Log."""
import pandas as pd
import numpy as np
from src.data.generator import generate_sample_session_data
from src.data.storage import (
    load_market_data,
    audit_data_resilience,
    load_market_data_with_audit,
    get_real_data_fingerprint,
    load_all_real_sessions,
    sync_latest_sessions,
)
from src.app.components import get_market_session_status


def test_generate_sample_session_data():
    df = generate_sample_session_data(num_days=2, ticks_per_day=50)
    assert len(df) == 100
    assert "futures_price" in df.columns
    assert "underlying_price" in df.columns
    assert "bid_price_1" in df.columns
    assert "ask_price_1" in df.columns


def test_load_market_data():
    df = load_market_data()
    assert not df.empty
    assert "timestamp" in df.columns
    assert df["futures_price"].isnull().sum() == 0
    assert df["underlying_price"].isnull().sum() == 0


def test_audit_data_resilience_detects_anomalies():
    raw = pd.DataFrame({
        "timestamp": ["2026-11-28 09:30:00", "2026-11-28 09:30:00", "2026-11-28 09:31:00"],
        "bid_price_1": [1300.5, 1300.0, 1300.0],
        "ask_price_1": [1300.0, 1300.2, np.nan],  # dòng 0 crossed book (Ask < Bid), dòng 2 NaN
        "bid_vol_1": [10, -5, 10],                # dòng 1 khối lượng âm
        "ask_vol_1": [10, 10, 10],
    })
    audit = audit_data_resilience(raw, source_label="real", fallback_used=True, api_disconnects=2)
    assert audit["duplicate_timestamps_count"] == 1
    assert audit["crossed_book_count"] == 1
    assert audit["negative_volume_count"] == 1
    assert audit["missing_values_count"] == 1
    assert audit["fallback_used"] is True
    assert audit["api_disconnects"] == 2
    assert audit["reliability_status"] == "DEGRADED"


def test_load_market_data_with_audit():
    df_clean, is_real, audit = load_market_data_with_audit(source="sample")
    assert not df_clean.empty
    assert is_real is False
    assert audit["total_clean_rows"] == len(df_clean)


def test_real_data_fingerprint_and_dynamic_load(tmp_path, monkeypatch):
    import src.data.storage as storage_mod

    monkeypatch.setattr(storage_mod, "REAL_DATA_DIR", tmp_path)
    assert get_real_data_fingerprint() == ()
    assert load_all_real_sessions().empty

    df1 = pd.DataFrame({
        "timestamp": ["2026-11-27 09:30:00", "2026-11-27 13:30:00"],
        "session_date": ["2026-11-27", "2026-11-27"],
        "underlying_price": [1750.0, 1752.0],
        "futures_price": [1751.0, 1753.0],
    })
    df2 = pd.DataFrame({
        "timestamp": ["2026-11-30 09:15:00", "2026-11-27 13:30:00"],
        "session_date": ["2026-11-30", "2026-11-27"],
        "underlying_price": [1760.0, 1752.5],
        "futures_price": [1761.0, 1753.5],
    })
    df1.to_parquet(tmp_path / "part1.parquet", index=False)
    df2.to_parquet(tmp_path / "part2.parquet", index=False)

    fp = get_real_data_fingerprint()
    assert len(fp) == 2

    merged = load_all_real_sessions()
    assert len(merged) == 3
    assert str(merged["timestamp_vn"].dt.tz) == "Asia/Ho_Chi_Minh"
    assert merged["timestamp_vn"].is_monotonic_increasing


def test_sync_latest_sessions_offline_safe(tmp_path, monkeypatch):
    import src.data.storage as storage_mod

    monkeypatch.setattr(storage_mod, "REAL_DATA_DIR", tmp_path)
    res = sync_latest_sessions(force=False)
    assert res["status"] in {"offline_fallback", "synced", "up_to_date"}
    assert "source" in res
    assert "message" in res


def test_get_market_session_status():
    from src.app.components import THEME_TOKENS

    ts = pd.Timestamp("2026-11-30 14:45:00", tz="Asia/Ho_Chi_Minh")
    status_vi = get_market_session_status(latest_ts=ts, is_live_connected=False, lang="vi", theme="Dark")
    assert status_vi["ts_label"] == "30/11 14:45 UTC+7"
    assert isinstance(status_vi["label"], str) and len(status_vi["label"]) > 0
    dark_tk = THEME_TOKENS["Dark"]
    assert status_vi["color"] in {dark_tk["emerald"], dark_tk["amber"], dark_tk["text_muted"]}

    status_en = get_market_session_status(latest_ts=ts, is_live_connected=False, lang="en", theme="Light")
    assert status_en["ts_label"] == "30/11 14:45 UTC+7"
    light_tk = THEME_TOKENS["Light"]
    assert status_en["color"] in {light_tk["emerald"], light_tk["amber"], light_tk["text_muted"]}
