"""Unit tests toàn diện cho VPBankS NEO API Client, WebSocket, Storage Priority và Cross-Check (100% Mocked)."""
import asyncio
import json
import time
from datetime import datetime
from unittest.mock import MagicMock, AsyncMock, patch
from zoneinfo import ZoneInfo

import pandas as pd
import requests

from src.neo_api.client import (
    NeoAPIClient,
    NeoApiClient,
    RateLimiter,
    normalize_timestamp_vn,
    parse_neo_quotes_to_tick,
)
from src.neo_api.stream import NeoWebSocketHandler
from src.data.cross_check import cross_check_sources
from scripts.collect_live_data import clean_real_ticks_df, is_vn_trading_session


def _mock_response(status_code: int, json_data=None, text: str = ""):
    resp = MagicMock()
    resp.status_code = status_code
    resp.text = text or (json.dumps(json_data) if json_data is not None else "")
    resp.json.return_value = json_data if json_data is not None else {}
    return resp


def test_neo_client_read_only_and_missing_creds(tmp_path):
    assert NeoApiClient is NeoAPIClient
    client = NeoAPIClient(
        account_no="",
        password="",
        resilience_log_path=tmp_path / "resilience_log.jsonl",
    )
    assert client.READ_ONLY is True
    assert client.authenticate() is False
    status = client.get_status()
    assert status["read_only"] is True
    assert status["rate_limit_rps"] <= 5
    assert status["last_error"] is not None
    assert (tmp_path / "resilience_log.jsonl").exists()


def test_authenticate_and_bearer_header_injection(tmp_path):
    client = NeoAPIClient(
        account_no="116C000001",
        password="secret-password",
        base_url="https://mock.neo.local/neo-api",
        resilience_log_path=tmp_path / "resilience.jsonl",
    )
    client.rate_limiter = RateLimiter(max_per_second=5, min_interval=0.0)

    auth_resp = _mock_response(
        200,
        {
            "status": 1,
            "code": "IABNOT000",
            "message": "Thành công",
            "data": {
                "access_token": "jwt-token-123",
                "token_type": "Bearer",
                "refresh_token": "refresh-xyz",
                "expires_in": 10800,
            },
        },
    )
    idx_resp = _mock_response(
        200,
        {
            "status": 1,
            "data": {"indexCode": "VN30", "indexValue": 1355.2, "indexTime": "10:15:00"},
        },
    )
    fu_list_resp = _mock_response(
        200,
        {
            "status": 1,
            "data": {
                "content": [
                    {
                        "symbol": "41I1GC000",
                        "maturityDate": "2026-12-17",
                        "closePrice": 1360.5,
                        "bidPrice1": "1360.4",
                        "bidVol1": 20,
                        "askPrice1": "1360.6",
                        "askVol1": 15,
                        "totalTradingVolume": 5000,
                    }
                ]
            },
        },
    )

    with patch("src.neo_api.client.requests.post", return_value=auth_resp) as mock_post, patch(
        "src.neo_api.client.requests.get", side_effect=[idx_resp, fu_list_resp, fu_list_resp]
    ) as mock_get:
        assert client.authenticate() is True
        assert client.token == "jwt-token-123"

        # Kiểm tra payload gửi POST /auth/token khớp Docs 1.1
        _, post_kwargs = mock_post.call_args
        assert post_kwargs["json"] == {"username": "116C000001", "password": "secret-password"}

        idx_q = client.get_index_quote("VN30")
        fut_q = client.get_market_quote("VN30F1M")
        assert idx_q["indexValue"] == 1355.2
        assert fut_q["symbol"] == "41I1GC000"

        for call in mock_get.call_args_list:
            hdrs = call.kwargs["headers"]
            assert hdrs["Authorization"] == "Bearer jwt-token-123"
            assert "x-device" in hdrs and "x-devicetype" in hdrs


def test_auto_refresh_before_expiry_and_retry_once_on_401(tmp_path):
    client = NeoAPIClient(
        account_no="116C000001",
        password="secret",
        base_url="https://mock.neo.local/neo-api",
        resilience_log_path=tmp_path / "resilience.jsonl",
    )
    client.rate_limiter = RateLimiter(max_per_second=5, min_interval=0.0)

    # 1) Token còn dưới 15 phút (< 900s) -> tự động refresh trước khi GET
    client.token = "old-token"
    client._last_ttl = 10800
    client.token_expires_at = time.time() + 600  # còn 10 phút

    post_tok_1 = _mock_response(200, {"status": 1, "data": {"access_token": "refreshed-1", "expires_in": 10800}})
    post_tok_2 = _mock_response(200, {"status": 1, "data": {"access_token": "refreshed-2", "expires_in": 10800}})
    get_ok = _mock_response(200, {"status": 1, "data": {"indexCode": "VN30", "indexValue": 1350.0}})
    get_401 = _mock_response(401, text="Unauthorized")

    with patch("src.neo_api.client.requests.post", side_effect=[post_tok_1, post_tok_2]) as mock_post, patch(
        "src.neo_api.client.requests.get", side_effect=[get_ok, get_401, get_ok]
    ) as mock_get:
        res1 = client.get_index_quote("VN30")
        assert res1["indexValue"] == 1350.0
        assert client.token == "refreshed-1"
        assert mock_post.call_count == 1

        # 2) Giả lập gặp 401 khi GET -> tự refresh sang refreshed-2 và retry đúng 1 lần
        res2 = client.get_index_quote("VN30")
        assert res2["indexValue"] == 1350.0
        assert client.token == "refreshed-2"
        assert mock_post.call_count == 2
        assert mock_get.call_count == 3


def test_rate_limiter_clamps_to_max_5_rps_and_waits():
    rl = RateLimiter(max_per_second=20, min_interval=0.22)
    assert rl.max_per_second == 5
    assert rl.interval >= 0.22

    with patch("src.neo_api.client.time.sleep") as mock_sleep, patch(
        "src.neo_api.client.time.monotonic", side_effect=[10.0, 10.0, 10.05, 10.22]
    ):
        rl.wait()
        rl.wait()
        mock_sleep.assert_called_once()
        assert mock_sleep.call_args[0][0] >= 0.16


def test_handles_403_ip_whitelist_429_and_connection_errors(tmp_path):
    log_file = tmp_path / "resilience.jsonl"
    client = NeoAPIClient(
        account_no="116C000001",
        password="secret",
        base_url="https://mock.neo.local/neo-api",
        resilience_log_path=log_file,
    )
    client.rate_limiter = RateLimiter(max_per_second=5, min_interval=0.0)

    # 403 khi auth (IP chưa Whitelist)
    with patch("src.neo_api.client.requests.post", return_value=_mock_response(403, text="Forbidden")):
        assert client.authenticate() is False
        assert "HTTP_403_IP_WHITELIST" in (client.last_error or "")

    # ConnectionError khi auth
    with patch("src.neo_api.client.requests.post", side_effect=requests.exceptions.ConnectionError("Network down")):
        assert client.authenticate() is False
        assert "CONNECTION_ERROR" in (client.last_error or "")

    # 429 khi GET
    client.token = "valid-tok"
    client.token_expires_at = time.time() + 5000
    with patch("src.neo_api.client.requests.get", return_value=_mock_response(429, text="Too Many Requests")):
        res_429 = client.get_index_quote("VN30")
        assert res_429["error"] == "HTTP_429_RATE_LIMIT"

    assert client.disconnect_count >= 3
    lines = log_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) >= 3


def test_normalize_timestamp_and_parse_quotes():
    ts = normalize_timestamp_vn("2026-11-28 09:30:00")
    assert ts == "2026-11-28 09:30:00"

    fut_q = {
        "symbol": "41I1GC000",
        "closePrice": 1350.5,
        "bidPrice1": "1350.4",
        "bidVol1": 25,
        "askPrice1": "1350.6",
        "askVol1": 30,
        "totalTradingVolume": 1200,
        "timestamp": "2026-11-28 09:30:00",
    }
    idx_q = {"indexCode": "VN30", "indexValue": 1345.0, "timestamp": "2026-11-28 09:30:00"}
    tick = parse_neo_quotes_to_tick(fut_q, idx_q)
    assert tick is not None
    assert tick["futures_price"] == 1350.5
    assert tick["underlying_price"] == 1345.0
    assert tick["data_source"] == "NEO_API"
    assert tick["source"] == "NEO_API"
    assert tick["timestamp_vn"].endswith("+07:00")

    # Kiểm tra an toàn khi gặp giá ATO/ATC dạng chuỗi
    fut_ato = {
        "symbol": "41I1GC000",
        "closePrice": 1350.0,
        "bidPrice1": "ATO",
        "askPrice1": "ATC",
        "timestamp": "2026-11-28 09:00:05",
    }
    tick_ato = parse_neo_quotes_to_tick(fut_ato, idx_q)
    assert tick_ato is not None
    assert tick_ato["bid_price_1"] == 1350.0
    assert tick_ato["ask_price_1"] == 1350.0


def test_collect_live_data_cleaning_and_trading_hours():
    vn_tz = ZoneInfo("Asia/Ho_Chi_Minh")
    assert is_vn_trading_session(datetime(2026, 11, 30, 9, 30, tzinfo=vn_tz)) is True   # Thứ 2 sáng
    assert is_vn_trading_session(datetime(2026, 11, 30, 13, 30, tzinfo=vn_tz)) is True  # Thứ 2 chiều
    assert is_vn_trading_session(datetime(2026, 11, 30, 12, 0, tzinfo=vn_tz)) is False  # Nghỉ trưa
    assert is_vn_trading_session(datetime(2026, 11, 29, 10, 0, tzinfo=vn_tz)) is False  # Chủ nhật

    dirty = pd.DataFrame([
        {"timestamp": "2026-11-30 09:30:00", "session_date": "2026-11-30", "underlying_price": 1350.0, "futures_price": 1352.0, "bid_price_1": 1351.9, "ask_price_1": 1352.1, "bid_vol_1": 10, "ask_vol_1": 12, "matched_volume": 100},
        {"timestamp": "2026-11-30 09:30:00", "session_date": "2026-11-30", "underlying_price": 1350.5, "futures_price": 1352.5, "bid_price_1": 1352.4, "ask_price_1": 1352.6, "bid_vol_1": 15, "ask_vol_1": 12, "matched_volume": 120},  # trùng timestamp -> giữ bản mới nhất
        {"timestamp": "2026-11-30 09:31:00", "session_date": "2026-11-30", "underlying_price": 1350.0, "futures_price": 1352.0, "bid_price_1": 1353.0, "ask_price_1": 1351.0, "bid_vol_1": 10, "ask_vol_1": 10, "matched_volume": 50},   # Ask1 < Bid1 -> loại
        {"timestamp": "2026-11-30 09:32:00", "session_date": "2026-11-30", "underlying_price": -1.0, "futures_price": 1352.0, "bid_price_1": 1351.9, "ask_price_1": 1352.1, "bid_vol_1": 10, "ask_vol_1": 10, "matched_volume": 50},     # giá âm -> loại
        {"timestamp": "2026-11-30 09:33:00", "session_date": "2026-11-30", "underlying_price": None, "futures_price": 1352.0, "bid_price_1": 1351.9, "ask_price_1": 1352.1, "bid_vol_1": 10, "ask_vol_1": 10, "matched_volume": 50},     # NaN -> loại
    ])
    cleaned = clean_real_ticks_df(dirty)
    assert len(cleaned) == 1
    assert cleaned.iloc[0]["underlying_price"] == 1350.5
    assert cleaned.iloc[0]["source"] == "NEO_API"


def test_storage_prioritizes_neo_api_over_ssi(tmp_path, monkeypatch):
    import src.data.storage as storage_mod

    monkeypatch.setattr(storage_mod, "REAL_DATA_DIR", tmp_path)

    df_ssi = pd.DataFrame({
        "timestamp": ["2026-11-30 09:30:00", "2026-11-30 09:31:00"],
        "session_date": ["2026-11-30", "2026-11-30"],
        "underlying_price": [1350.0, 1351.0],
        "futures_price": [1351.0, 1352.0],
    })
    df_neo = pd.DataFrame({
        "timestamp": ["2026-11-30 09:30:00"],
        "timestamp_vn": ["2026-11-30 09:30:00+07:00"],
        "session_date": ["2026-11-30"],
        "underlying_price": [1350.2],
        "futures_price": [1351.8],
        "source": ["NEO_API"],
    })
    df_ssi.to_parquet(tmp_path / "vn30_real_sessions.parquet", index=False)
    df_neo.to_parquet(tmp_path / "vn30_neo_20261130.parquet", index=False)

    merged = storage_mod.load_all_real_sessions()
    assert len(merged) == 2
    row_0930 = merged[merged["timestamp"] == "2026-11-30 09:30:00"].iloc[0]
    assert row_0930["source"] == "NEO_API"
    assert row_0930["futures_price"] == 1351.8

    neo_only, ssi_only = storage_mod.load_real_sessions_by_source()
    assert len(neo_only) == 1
    assert len(ssi_only) == 2


def test_websocket_auth_subscribe_and_reconnect_backoff(tmp_path):
    client = NeoAPIClient(
        account_no="116C000001",
        password="secret",
        resilience_log_path=tmp_path / "ws_resilience.jsonl",
    )
    client.token = "ws-jwt-token"
    client._last_ttl = 10800
    client.token_expires_at = time.time() + 5000
    client._resolved_futures_symbol = "41I1GC000"

    received = []
    handler = NeoWebSocketHandler(
        ws_url="ws://mock.neo.local/stock-stream/broker",
        client=client,
        max_retries=2,
        base_backoff_seconds=0.1,
    )
    handler.register_callback(lambda msg: received.append(msg))

    fake_ws = AsyncMock()
    fake_ws.recv = AsyncMock(
        side_effect=[
            json.dumps({"indexCode": "VN30", "indexValue": 1350.0, "indexTime": "10:00:00"}),
            json.dumps({"symbol": "41I1GC000", "closePrice": 1355.0, "bidPrice1": "1354.9", "askPrice1": "1355.1"}),
            RuntimeError("Connection dropped"),
        ]
    )

    class _MockConnectCtx:
        def __init__(self, fail_first=False):
            self.fail_first = fail_first

        async def __aenter__(self):
            if self.fail_first:
                raise ConnectionError("Temporary WS failure")
            return fake_ws

        async def __aexit__(self, exc_type, exc, tb):
            return False

    attempt = {"n": 0}

    def _fake_connect(*args, **kwargs):
        attempt["n"] += 1
        if attempt["n"] == 1:
            return _MockConnectCtx(fail_first=True)
        if attempt["n"] == 2:
            return _MockConnectCtx(fail_first=False)
        handler.stop()
        return _MockConnectCtx(fail_first=True)

    with patch("websockets.connect", side_effect=_fake_connect), patch(
        "src.neo_api.stream.asyncio.sleep", new=AsyncMock()
    ):
        asyncio.run(handler.connect_and_listen(symbols=["VN30F1M"]))

    # Kiểm tra auth message + 2 subscribe messages đã được gửi
    sent_payloads = [json.loads(c.args[0]) for c in fake_ws.send.call_args_list]
    assert sent_payloads[0] == {"action": "auth", "data": "ws-jwt-token"}
    assert {"type": "sub", "channel": "marketInfo", "listId": ["VN30"]} in sent_payloads
    assert {"type": "sub", "channel": "stockInfo", "listId": ["41I1GC000"]} in sent_payloads

    assert len(received) == 2
    assert "normalized_tick" in received[1]
    assert received[1]["normalized_tick"]["futures_price"] == 1355.0
    assert handler.reconnect_count >= 1


def test_cross_check_sources():
    df_neo = pd.DataFrame({
        "timestamp": ["2026-11-28 09:30:00", "2026-11-28 09:31:00"],
        "futures_price": [1350.5, 1351.0],
        "underlying_price": [1345.0, 1345.2],
    })
    df_ssi = pd.DataFrame({
        "timestamp": ["2026-11-28 09:30:05", "2026-11-28 09:31:00"],
        "futures_price": [1350.4, 1351.0],
        "underlying_price": [1345.0, 1345.2],
    })
    res = cross_check_sources(df_neo, df_ssi)
    assert res["available"] is True
    assert res["matched_records"] == 2
    assert res["mean_abs_futures_diff"] >= 0.0
    assert res["mean_lag_seconds"] == 2.5
    assert res["cross_check_status"] == "PASS"

    empty_res = cross_check_sources(pd.DataFrame(), df_ssi)
    assert empty_res["available"] is False
