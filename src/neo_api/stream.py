"""
Module xử lý luồng dữ liệu thời gian thực (WebSocket Streaming, 100% Read-Only) từ VPBankS NEO API.
Tham chiếu tài liệu chính thức:
- https://neoinvest.vpbanks.com.vn/neo-openapi/docs/streaming/websocket-connection
- https://neoinvest.vpbanks.com.vn/neo-openapi/docs/streaming/market-stream

Tính năng:
- Xác thực WebSocket bằng JWT Token từ NeoAPIClient: {"action": "auth", "data": "<jwt>"}
- Đăng ký kênh marketInfo (VN30) và stockInfo (HĐTL VN30F1M) theo đúng chuẩn NEO API
- Chuẩn hóa dấu thời gian về múi giờ Asia/Ho_Chi_Minh (UTC+7)
- Tự động làm mới Token nếu phiên chạy vượt ngưỡng 3 giờ (trước hạn 15 phút)
- Auto-reconnect với Exponential Backoff (có giới hạn số lần thử) và ghi Resilience Log
"""
import asyncio
import json
import logging
from pathlib import Path
from typing import Callable, Optional, Dict, Any, List

from src.config import (
    NEO_WS_URL,
    TIMEZONE,
    DEFAULT_FUTURE_SYMBOL,
    DEFAULT_UNDERLYING_SYMBOL,
    RESILIENCE_LOG_PATH,
)
from src.neo_api.client import (
    NeoAPIClient,
    normalize_timestamp_vn,
    normalize_timestamp_vn_iso,
    parse_neo_quotes_to_tick,
)

logger = logging.getLogger(__name__)


class NeoWebSocketHandler:
    """WebSocket Market Streamer chỉ đọc (Read-only) cho VPBankS NEO API."""

    READ_ONLY = True

    def __init__(
        self,
        ws_url: Optional[str] = None,
        token: Optional[str] = None,
        client: Optional[NeoAPIClient] = None,
        max_retries: int = 10,
        base_backoff_seconds: float = 2.0,
        max_backoff_seconds: float = 60.0,
        resilience_log_path: Optional[Path] = None,
    ):
        self.ws_url = (ws_url or NEO_WS_URL).strip()
        self.client = client
        self.token = token
        self.max_retries = max(1, int(max_retries))
        self.base_backoff_seconds = max(0.1, float(base_backoff_seconds))
        self.max_backoff_seconds = max(self.base_backoff_seconds, float(max_backoff_seconds))
        self.resilience_log_path = Path(resilience_log_path) if resilience_log_path else (
            client.resilience_log_path if client is not None else RESILIENCE_LOG_PATH
        )

        self.is_running = False
        self.is_connected = False
        self.reconnect_count = 0
        self.last_error: Optional[str] = None
        self.last_message_at: Optional[str] = None
        self.callback: Optional[Callable[[Dict[str, Any]], Any]] = None
        self.events: List[Dict[str, Any]] = []

        self._latest_index_msg: Dict[str, Any] = {}
        self._latest_futures_msg: Dict[str, Any] = {}

    def register_callback(self, cb: Callable[[Dict[str, Any]], Any]) -> None:
        self.callback = cb

    def _log_event(self, code: str, detail: str, recovered: bool = False) -> None:
        event = {
            "timestamp": normalize_timestamp_vn(),
            "timezone": TIMEZONE,
            "provider": "NEO_WS",
            "code": code,
            "detail": detail,
            "recovered": recovered,
        }
        self.events.append(event)
        if len(self.events) > 100:
            self.events = self.events[-100:]

        if self.client is not None:
            self.client._write_resilience_event(code=code, detail=detail, recovered=recovered)
            return

        try:
            self.resilience_log_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.resilience_log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(event, ensure_ascii=False) + "\n")
        except OSError:
            pass

    def _get_valid_token(self, force_refresh: bool = False) -> Optional[str]:
        if self.client is not None:
            if force_refresh or not self.client._is_token_valid():
                ok = self.client.authenticate(force=True)
                if not ok:
                    self.last_error = self.client.last_error
                    return None
                if force_refresh:
                    self._log_event("WS_TOKEN_REFRESH", "Đã làm mới JWT Token cho luồng WebSocket.", recovered=True)
            self.token = self.client.token
            return self.token
        return self.token

    @staticmethod
    def build_auth_message(token: str) -> Dict[str, Any]:
        """Tạo gói tin xác thực theo mục 6.1/6.2 trên VPBankS NEO API Docs."""
        return {"action": "auth", "data": token}

    @staticmethod
    def build_subscribe_messages(
        index_symbols: Optional[List[str]] = None,
        futures_symbols: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Tạo gói tin subscribe kênh marketInfo và stockInfo theo mục 6.2 trên Docs."""
        msgs: List[Dict[str, Any]] = []
        if index_symbols:
            msgs.append({"type": "sub", "channel": "marketInfo", "listId": index_symbols})
        if futures_symbols:
            msgs.append({"type": "sub", "channel": "stockInfo", "listId": futures_symbols})
        return msgs

    def normalize_ws_message(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Chuẩn hóa timestamp UTC+7 và ghép tick VN30 + VN30F1M nếu đủ dữ liệu."""
        payload = dict(raw_data)
        ts_raw = payload.get("timestamp") or payload.get("indexTime") or payload.get("time")
        payload["timestamp_vn"] = normalize_timestamp_vn_iso(ts_raw)
        payload["timestamp"] = normalize_timestamp_vn(ts_raw)
        payload["source"] = "NEO_API"

        inner = payload.get("data") if isinstance(payload.get("data"), dict) else payload
        if isinstance(inner, dict):
            if "indexValue" in inner or inner.get("indexCode") == DEFAULT_UNDERLYING_SYMBOL:
                self._latest_index_msg = {**inner, "timestamp": payload["timestamp"]}
            elif "symbol" in inner or "closePrice" in inner or "bidPrice1" in inner:
                self._latest_futures_msg = {**inner, "timestamp": payload["timestamp"]}

        if self._latest_index_msg and self._latest_futures_msg:
            tick = parse_neo_quotes_to_tick(
                self._latest_futures_msg,
                self._latest_index_msg,
                futures_symbol=str(self._latest_futures_msg.get("symbol") or DEFAULT_FUTURE_SYMBOL),
                underlying_symbol=str(self._latest_index_msg.get("indexCode") or DEFAULT_UNDERLYING_SYMBOL),
            )
            if tick is not None:
                payload["normalized_tick"] = tick

        return payload

    async def connect_and_listen(
        self,
        symbols: Optional[List[str]] = None,
        index_symbols: Optional[List[str]] = None,
    ) -> None:
        """
        Lắng nghe luồng dữ liệu WebSocket (Read-only) và đẩy qua callback.
        Hỗ trợ làm mới Token sau 3h và Exponential Backoff có giới hạn số lần thử.
        """
        import websockets

        if symbols is None:
            symbols = [DEFAULT_FUTURE_SYMBOL]
        if index_symbols is None:
            index_symbols = [DEFAULT_UNDERLYING_SYMBOL]

        # Ánh xạ mã VN30F1M sang mã hợp đồng giao dịch thực tế nếu có NeoAPIClient
        resolved_futures = []
        for sym in symbols:
            if self.client is not None and sym.upper() == "VN30F1M":
                resolved_futures.append(self.client.resolve_active_futures_symbol(sym))
            else:
                resolved_futures.append(sym)

        self.is_running = True
        retry_delay = self.base_backoff_seconds
        consecutive_failures = 0

        while self.is_running:
            token = self._get_valid_token(force_refresh=False)
            if not token:
                consecutive_failures += 1
                self.reconnect_count += 1
                self.is_connected = False
                self._log_event(
                    "WS_AUTH_UNAVAILABLE",
                    f"Không có JWT Token hợp lệ ({self.last_error}). Thử lại lần {consecutive_failures}/{self.max_retries}.",
                )
                if consecutive_failures >= self.max_retries:
                    self.is_running = False
                    break
                await asyncio.sleep(retry_delay)
                retry_delay = min(retry_delay * 2, self.max_backoff_seconds)
                continue

            try:
                async with websockets.connect(self.ws_url, open_timeout=10) as ws:
                    # 1. Gửi thông điệp xác thực theo chuẩn VPBankS NEO Streaming
                    await ws.send(json.dumps(self.build_auth_message(token)))

                    # 2. Gửi yêu cầu subscribe marketInfo & stockInfo
                    for sub_msg in self.build_subscribe_messages(index_symbols, resolved_futures):
                        await ws.send(json.dumps(sub_msg))

                    logger.info("Đã kết nối và xác thực thành công tới NEO WebSocket.")
                    self.is_connected = True
                    self.last_error = None
                    if consecutive_failures > 0:
                        self._log_event(
                            "WS_RECONNECTED",
                            f"Kết nối lại NEO WebSocket thành công sau {consecutive_failures} lần thử.",
                            recovered=True,
                        )
                    consecutive_failures = 0
                    retry_delay = self.base_backoff_seconds

                    while self.is_running:
                        # Kiểm tra vòng đời token 3h trước khi hết hạn 15 phút
                        if self.client is not None and not self.client._is_token_valid():
                            self._log_event(
                                "WS_TOKEN_EXPIRED_REFRESH",
                                "Token sắp hết hạn 3h, chủ động ngắt và làm mới kết nối WebSocket.",
                            )
                            self._get_valid_token(force_refresh=True)
                            break

                        try:
                            raw_msg = await asyncio.wait_for(ws.recv(), timeout=30.0)
                        except asyncio.TimeoutError:
                            continue

                        data = json.loads(raw_msg)
                        if isinstance(data, dict) and data.get("type") == "auth" and data.get("status") == "error":
                            self.last_error = str(data.get("data") or "Invalid JWT token")
                            self._log_event("WS_AUTH_ERROR", self.last_error)
                            self._get_valid_token(force_refresh=True)
                            break

                        normalized = self.normalize_ws_message(data if isinstance(data, dict) else {"data": data})
                        self.last_message_at = normalized["timestamp"]
                        if self.callback:
                            self.callback(normalized)

            except Exception as exc:
                self.is_connected = False
                self.reconnect_count += 1
                consecutive_failures += 1
                self.last_error = f"{type(exc).__name__}: {exc}"
                self._log_event(
                    "WS_DISCONNECT",
                    f"Mất kết nối WebSocket ({self.last_error}). Thử lại {consecutive_failures}/{self.max_retries} sau {retry_delay:.1f}s.",
                )
                logger.warning(f"Mất kết nối WebSocket ({exc}). Thử lại sau {retry_delay:.1f}s...")
                if consecutive_failures >= self.max_retries:
                    self.is_running = False
                    break
                await asyncio.sleep(retry_delay)
                retry_delay = min(retry_delay * 2, self.max_backoff_seconds)

        self.is_connected = False

    def stop(self) -> None:
        self.is_running = False
        self.is_connected = False

    def get_status(self) -> Dict[str, Any]:
        return {
            "ws_url": self.ws_url,
            "read_only": self.READ_ONLY,
            "is_running": self.is_running,
            "is_connected": self.is_connected,
            "reconnect_count": self.reconnect_count,
            "last_message_at": self.last_message_at,
            "last_error": self.last_error,
        }
