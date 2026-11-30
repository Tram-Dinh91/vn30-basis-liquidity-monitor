"""
Module giao tiếp với VPBankS NEO API qua giao thức REST (100% Read-Only).
Tham chiếu tài liệu chính thức: https://neoinvest.vpbanks.com.vn/neo-openapi/docs/auth/token

Đặc điểm cốt lõi:
- Xác thực bằng Số tài khoản lưu ký & Mật khẩu qua POST /auth/token -> JWT (TTL 10.800s / 3 giờ)
- Tự động làm mới Token trước khi hết hạn 15 phút và retry đúng 1 lần khi gặp HTTP 401
- Giới hạn tần suất <= 5 yêu cầu/giây (khoảng nghỉ tối thiểu >= 0.22s giữa các request)
- Chế độ Read-Only tuyệt đối (chỉ gọi endpoint đọc dữ liệu thị trường VN30 & Phái sinh)
- Chuẩn hóa dấu thời gian về múi giờ Việt Nam (Asia/Ho_Chi_Minh, UTC+7)
- Ghi nhận sự cố kết nối / IP Whitelist (403) / Rate Limit (429) vào Resilience Log
"""
import json
import time
import threading
import logging
from pathlib import Path
from typing import Dict, Any, Optional, List, Tuple
from datetime import datetime
import requests
import pandas as pd

from src.config import (
    NEO_API_BASE_URL,
    NEO_AUTH_URL,
    NEO_AUTH_ENDPOINT,
    NEO_ACCOUNT_NO,
    NEO_PASSWORD,
    NEO_TOKEN_TTL_SECONDS,
    NEO_DEVICE_ID,
    NEO_DEVICE_TYPE,
    MAX_REQUESTS_PER_SECOND,
    TIMEZONE,
    RESILIENCE_LOG_PATH,
)

logger = logging.getLogger(__name__)

# ==============================================================================
# MAPPING TRƯỜNG JSON XÁC THỰC (ĐỐI CHIẾU 1-1 VỚI MỤC 1.1 TRÊN NEO API DOCS)
# Docs: https://neoinvest.vpbanks.com.vn/neo-openapi/docs/auth/token
# Request body chính thức: {"username": "<số lưu ký>", "password": "<mật khẩu>"}
# Response 200 chính thức: {"status": 1, "code": "IABNOT000", "data": {"access_token": "...", "expires_in": 10800}}
# ==============================================================================
AUTH_PAYLOAD_USERNAME_KEY = "username"
AUTH_PAYLOAD_PASSWORD_KEY = "password"


def normalize_timestamp_vn(ts: Any = None) -> str:
    """Chuẩn hóa dấu thời gian về chuỗi YYYY-MM-DD HH:MM:SS theo múi giờ Asia/Ho_Chi_Minh (UTC+7)."""
    if ts is None or (isinstance(ts, str) and not ts.strip()):
        dt = pd.Timestamp.now(tz=TIMEZONE)
    else:
        raw = str(ts).strip()
        # Nếu API chỉ trả về HH:MM:SS (ví dụ trường indexTime trong intradayMarketIndex)
        if len(raw) <= 8 and ":" in raw and "-" not in raw and "/" not in raw:
            today_str = pd.Timestamp.now(tz=TIMEZONE).strftime("%Y-%m-%d")
            raw = f"{today_str} {raw}"
        dt = pd.to_datetime(raw)
        if dt.tzinfo is None:
            dt = dt.tz_localize(TIMEZONE)
        else:
            dt = dt.tz_convert(TIMEZONE)
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def normalize_timestamp_vn_iso(ts: Any = None) -> str:
    """Chuẩn hóa dấu thời gian về chuỗi ISO kèm offset +07:00."""
    base_str = normalize_timestamp_vn(ts)
    dt = pd.to_datetime(base_str).tz_localize(TIMEZONE)
    return dt.isoformat()


def _safe_float(val: Any, default: float = 0.0) -> float:
    """Chuyển đổi an toàn giá/khối lượng sang float (xử lý được cả 'ATO', 'ATC', None)."""
    if val is None:
        return default
    if isinstance(val, (int, float)):
        return default if pd.isna(val) else float(val)
    text = str(val).strip().upper()
    if not text or text in {"ATO", "ATC", "MP", "MTL", "MOK", "MAK", "PLO", "N/A", "-"}:
        return default
    try:
        return float(text.replace(",", ""))
    except ValueError:
        return default


def _safe_int(val: Any, default: int = 0) -> int:
    return int(round(_safe_float(val, float(default))))


class RateLimiter:
    """Giới hạn tần suất gọi API tuân thủ quy định <= 5 req/s của VPBankS NEO API."""

    def __init__(self, max_per_second: int = 5, min_interval: float = 0.22):
        max_per_second = max(1, min(int(max_per_second), 5))
        self.max_per_second = max_per_second
        self.interval = max(1.0 / max_per_second, float(min_interval))
        self.last_call = 0.0
        self._lock = threading.Lock()

    def wait(self) -> None:
        with self._lock:
            now = time.monotonic()
            elapsed = now - self.last_call
            if self.last_call > 0 and elapsed < self.interval:
                time.sleep(self.interval - elapsed)
            self.last_call = time.monotonic()


class NeoAPIClient:
    """Client REST chỉ đọc (100% Read-only) cho VPBankS NEO API."""

    READ_ONLY = True
    REFRESH_MARGIN_SECONDS = 900  # Tự động làm mới token trước khi hết hạn 15 phút (~2h45m)

    def __init__(
        self,
        account_no: Optional[str] = None,
        password: Optional[str] = None,
        base_url: Optional[str] = None,
        auth_url: Optional[str] = None,
        auth_endpoint: Optional[str] = None,
        token_ttl_seconds: Optional[int] = None,
        device_id: Optional[str] = None,
        device_type: Optional[str] = None,
        resilience_log_path: Optional[Path] = None,
    ):
        self.account_no = (account_no if account_no is not None else NEO_ACCOUNT_NO).strip()
        self.password = password if password is not None else NEO_PASSWORD
        self.base_url = (base_url or NEO_API_BASE_URL).rstrip("/")
        self.auth_endpoint = "/" + (auth_endpoint or NEO_AUTH_ENDPOINT).lstrip("/")

        # Nếu caller truyền base_url tường minh (ví dụ mock server trong test), ưu tiên ghép với auth_endpoint
        if auth_url is not None:
            self.auth_url = auth_url.strip()
        elif base_url is not None:
            self.auth_url = f"{self.base_url}{self.auth_endpoint}"
        elif NEO_AUTH_URL:
            self.auth_url = NEO_AUTH_URL
        else:
            self.auth_url = f"{self.base_url}{self.auth_endpoint}"

        self.token_ttl_seconds = max(60, int(token_ttl_seconds or NEO_TOKEN_TTL_SECONDS))
        self.device_id = (device_id or NEO_DEVICE_ID).strip() or "vn30-basis-monitor"
        self.device_type = (device_type or NEO_DEVICE_TYPE).strip() or "chrome"
        self.resilience_log_path = Path(resilience_log_path) if resilience_log_path else RESILIENCE_LOG_PATH

        self.rate_limiter = RateLimiter(MAX_REQUESTS_PER_SECOND, min_interval=0.22)
        self.token: Optional[str] = None
        self.refresh_token: Optional[str] = None
        self.token_expires_at: float = 0.0
        self._last_ttl: int = self.token_ttl_seconds
        self.last_error: Optional[str] = None
        self.disconnect_count: int = 0
        self.error_log: List[Dict[str, Any]] = []
        self._resolved_futures_symbol: Optional[str] = None
        self._auth_lock = threading.Lock()

    @property
    def token_expiry(self) -> float:
        """Alias tương thích ngược cho token_expires_at."""
        return self.token_expires_at

    @token_expiry.setter
    def token_expiry(self, value: float) -> None:
        self.token_expires_at = float(value)

    def _write_resilience_event(self, code: str, detail: str, recovered: bool = False) -> None:
        event = {
            "timestamp": normalize_timestamp_vn(),
            "timezone": TIMEZONE,
            "provider": "NEO_API",
            "code": code,
            "detail": detail,
            "recovered": recovered,
        }
        self.error_log.append(event)
        if len(self.error_log) > 100:
            self.error_log = self.error_log[-100:]

        try:
            self.resilience_log_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.resilience_log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(event, ensure_ascii=False) + "\n")
        except OSError:
            pass

    def _record_error(self, code: str, detail: str, recovered: bool = False) -> None:
        self.last_error = f"{code}: {detail}"
        if code in {
            "CONNECTION_ERROR",
            "TIMEOUT",
            "AUTH_FAILED",
            "HTTP_403_IP_WHITELIST",
            "HTTP_429_RATE_LIMIT",
        }:
            self.disconnect_count += 1
        self._write_resilience_event(code=code, detail=detail, recovered=recovered)

    def _is_token_valid(self) -> bool:
        if not self.token or self.token_expires_at <= 0:
            return False
        effective_margin = (
            self.REFRESH_MARGIN_SECONDS
            if self._last_ttl > 1800
            else min(self.REFRESH_MARGIN_SECONDS, max(1, int(self._last_ttl * 0.1)))
        )
        return time.time() < (self.token_expires_at - effective_margin)

    @staticmethod
    def _extract_token_payload(resp_json: Dict[str, Any], default_ttl: int) -> Tuple[Optional[str], Optional[str], int]:
        """
        Trích xuất Access Token từ phản hồi JSON của NEO API.
        Hỗ trợ cấu trúc chính thức `data.access_token` và các biến thể `accessToken` / `data.token`.
        """
        if not isinstance(resp_json, dict):
            return None, None, default_ttl

        data_node = resp_json.get("data") if isinstance(resp_json.get("data"), dict) else {}
        token = (
            data_node.get("access_token")
            or data_node.get("accessToken")
            or data_node.get("token")
            or resp_json.get("access_token")
            or resp_json.get("accessToken")
            or resp_json.get("token")
        )
        refresh_tok = (
            data_node.get("refresh_token")
            or data_node.get("refreshToken")
            or resp_json.get("refresh_token")
            or resp_json.get("refreshToken")
        )
        raw_expires = (
            data_node.get("expires_in")
            or data_node.get("expiresIn")
            or resp_json.get("expires_in")
            or resp_json.get("expiresIn")
            or default_ttl
        )
        try:
            expires_in = max(60, int(raw_expires))
        except (TypeError, ValueError):
            expires_in = default_ttl

        return token, refresh_tok, expires_in

    def authenticate(self, force: bool = True) -> bool:
        """
        Xác thực lấy JWT Access Token từ NEO API bằng Số tài khoản lưu ký & Mật khẩu.
        Endpoint tham chiếu: POST https://external.vpbanks.com.vn/auth/token
        """
        if not force and self._is_token_valid():
            return True

        if not self.account_no or not self.password:
            self._record_error(
                "AUTH_MISSING_CREDENTIALS",
                "Thiếu NEO_ACCOUNT_NO hoặc NEO_PASSWORD trong file .env.",
            )
            return False

        with self._auth_lock:
            if not force and self._is_token_valid():
                return True

            payload = {
                AUTH_PAYLOAD_USERNAME_KEY: self.account_no,
                AUTH_PAYLOAD_PASSWORD_KEY: self.password,
            }
            headers = {
                "Content-Type": "application/json",
                "Accept": "application/json",
                "x-device": self.device_id,
                "x-devicetype": self.device_type,
            }

            try:
                self.rate_limiter.wait()
                response = requests.post(self.auth_url, json=payload, headers=headers, timeout=10)

                if response.status_code == 200:
                    resp_json = response.json()
                    if isinstance(resp_json, dict) and resp_json.get("status") == 0:
                        msg = resp_json.get("message") or resp_json.get("code") or "Từ chối xác thực"
                        self._record_error("AUTH_FAILED", f"HTTP 200 status=0: {msg}")
                        return False

                    token, refresh_tok, expires_in = self._extract_token_payload(
                        resp_json, self.token_ttl_seconds
                    )
                    if not token:
                        self._record_error(
                            "AUTH_INVALID_RESPONSE",
                            "HTTP 200 nhưng không tìm thấy access_token trong phản hồi JSON.",
                        )
                        return False

                    self.token = token
                    self.refresh_token = refresh_tok
                    self._last_ttl = expires_in
                    self.token_expires_at = time.time() + expires_in
                    self.last_error = None
                    self._write_resilience_event(
                        code="TOKEN_AUTHENTICATED",
                        detail=f"Cấp JWT thành công (TTL={expires_in}s).",
                        recovered=True,
                    )
                    return True

                if response.status_code == 403:
                    self._record_error(
                        "HTTP_403_IP_WHITELIST",
                        "HTTP 403 Forbidden: Địa chỉ IP hiện tại chưa được Whitelist trên VPBankS.",
                    )
                    return False

                if response.status_code == 429:
                    self._record_error(
                        "HTTP_429_RATE_LIMIT",
                        "HTTP 429 Too Many Requests: Vượt ngưỡng giới hạn 5 RPS.",
                    )
                    return False

                err_msg = response.text[:200]
                try:
                    err_json = response.json()
                    if isinstance(err_json, dict):
                        err_msg = f"{err_json.get('code', '')} {err_json.get('message', err_msg)}".strip()
                except ValueError:
                    pass
                self._record_error("AUTH_FAILED", f"HTTP {response.status_code}: {err_msg}")
                return False

            except requests.exceptions.Timeout as exc:
                self._record_error("TIMEOUT", f"Quá thời gian chờ xác thực: {exc}")
                return False
            except requests.exceptions.ConnectionError as exc:
                self._record_error("CONNECTION_ERROR", f"Lỗi kết nối máy chủ NEO API: {exc}")
                return False
            except requests.exceptions.RequestException as exc:
                self._record_error("CONNECTION_ERROR", str(exc))
                return False

    def _get_headers(self) -> Dict[str, str]:
        """Tạo header chuẩn theo mục Quy ước chung (/docs/getting-started/conventions)."""
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "x-device": self.device_id,
            "x-devicetype": self.device_type,
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def _request_get(self, path: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Gửi HTTP GET chỉ đọc tới NEO API với:
        - Tự động cấp/làm mới token trước khi hết hạn 15 phút
        - Rate Limiter <= 5 RPS
        - Tự động làm mới token & retry đúng 1 lần nếu gặp HTTP 401
        - Bắt riêng lỗi 403 (IP Whitelist), 429 (Rate Limit), Timeout, ConnectionError
        """
        if not self._is_token_valid() and not self.authenticate(force=True):
            return {
                "error": "AUTH_FAILED_OR_IP_NOT_WHITELISTED",
                "detail": self.last_error,
            }

        url = f"{self.base_url}/{path.lstrip('/')}"
        retried_after_401 = False

        while True:
            try:
                self.rate_limiter.wait()
                res = requests.get(url, headers=self._get_headers(), params=params, timeout=10)

                if res.status_code == 200:
                    payload = res.json()
                    if isinstance(payload, dict) and payload.get("status") == 0:
                        detail = f"{payload.get('code', '')} {payload.get('message', '')}".strip()
                        self._record_error("API_BUSINESS_ERROR", detail or "status=0")
                        return {"error": "API_BUSINESS_ERROR", "detail": detail, "raw": payload}
                    self.last_error = None
                    return payload

                if res.status_code == 401 and not retried_after_401:
                    retried_after_401 = True
                    self._write_resilience_event(
                        code="HTTP_401_REFRESHING",
                        detail="Nhận HTTP 401 Unauthorized; đang làm mới token và retry 1 lần.",
                        recovered=False,
                    )
                    if self.authenticate(force=True):
                        continue
                    return {"error": "HTTP_401", "detail": self.last_error or "Token hết hạn và làm mới thất bại."}

                if res.status_code == 401:
                    self._record_error("HTTP_401", "HTTP 401 Unauthorized sau khi đã retry làm mới token.")
                    return {"error": "HTTP_401", "detail": res.text[:200]}

                if res.status_code == 403:
                    self._record_error(
                        "HTTP_403_IP_WHITELIST",
                        "HTTP 403 Forbidden: IP chưa đăng ký Whitelist hoặc không có quyền truy cập.",
                    )
                    return {"error": "HTTP_403_IP_WHITELIST", "detail": res.text[:200]}

                if res.status_code == 429:
                    self._record_error("HTTP_429_RATE_LIMIT", "HTTP 429 Too Many Requests: Vượt giới hạn 5 RPS.")
                    return {"error": "HTTP_429_RATE_LIMIT", "detail": res.text[:200]}

                self._record_error(f"HTTP_{res.status_code}", res.text[:200])
                return {"error": f"HTTP_{res.status_code}", "detail": res.text[:200]}

            except requests.exceptions.Timeout as exc:
                self._record_error("TIMEOUT", str(exc))
                return {"error": "TIMEOUT", "detail": str(exc)}
            except requests.exceptions.ConnectionError as exc:
                self._record_error("CONNECTION_ERROR", str(exc))
                return {"error": "CONNECTION_ERROR", "detail": str(exc)}
            except requests.exceptions.RequestException as exc:
                self._record_error("CONNECTION_ERROR", str(exc))
                return {"error": "CONNECTION_ERROR", "detail": str(exc)}

    def resolve_active_futures_symbol(self, symbol: str = "VN30F1M") -> str:
        """
        Tự động ánh xạ mã quy ước 'VN30F1M' sang mã hợp đồng tương lai tháng gần nhất thực tế
        trên VPBankS NEO API (ví dụ VN30F2509 hoặc mã KRX như 41I1G8000).
        """
        sym = (symbol or "VN30F1M").strip()
        if sym.upper() != "VN30F1M":
            return sym
        if self._resolved_futures_symbol:
            return self._resolved_futures_symbol

        res = self._request_get("/stock/fuStockDetail", params={"stockType": "FUVN30"})
        if "error" not in res:
            content = self._unwrap_content_list(res)
            if content:
                # Ưu tiên mã có ngày đáo hạn gần nhất còn hiệu lực hoặc thanh khoản lớn nhất
                def _sort_key(item: Dict[str, Any]):
                    mat = str(item.get("maturityDate") or item.get("lastTradingDate") or "9999-12-31")
                    vol = -_safe_float(item.get("totalTradingVolume") or item.get("openInterest"), 0.0)
                    return (mat, vol)

                best = sorted(content, key=_sort_key)[0]
                resolved = str(best.get("symbol") or "").strip()
                if resolved:
                    self._resolved_futures_symbol = resolved
                    return resolved
        return sym

    @staticmethod
    def _unwrap_content_list(res: Dict[str, Any]) -> List[Dict[str, Any]]:
        if not isinstance(res, dict):
            return []
        data = res.get("data", res)
        if isinstance(data, dict) and isinstance(data.get("content"), list):
            return [x for x in data["content"] if isinstance(x, dict)]
        if isinstance(data, list):
            return [x for x in data if isinstance(x, dict)]
        if isinstance(data, dict) and ("symbol" in data or "indexCode" in data or "indexValue" in data):
            return [data]
        return []

    def get_market_quote(self, symbol: str = "VN30F1M") -> Dict[str, Any]:
        """
        Lấy thông tin giá khớp và sổ lệnh 3 bước giá của HĐTL VN30F1M (Read-only).
        Endpoint chính thức (mục 4.9): GET /stock/fuStockDetail?stockType=FUVN30&symbols=<symbol>
        """
        target_symbol = self.resolve_active_futures_symbol(symbol)
        res = self._request_get(
            "/stock/fuStockDetail",
            params={"stockType": "FUVN30", "symbols": target_symbol},
        )
        if "error" in res:
            return {**res, "symbol": target_symbol}

        content = self._unwrap_content_list(res)
        if content:
            item = dict(content[0])
            if "timestamp" not in item and "timestamp" in res:
                item["timestamp"] = res["timestamp"]
            item.setdefault("requestedSymbol", symbol)
            return item

        # Fallback read-only sang /stock/stockDetail nếu mã thuộc bảng cơ sở
        fallback_res = self._request_get("/stock/stockDetail", params={"symbols": target_symbol})
        if "error" in fallback_res:
            return {**fallback_res, "symbol": target_symbol}
        fb_content = self._unwrap_content_list(fallback_res)
        if fb_content:
            item = dict(fb_content[0])
            if "timestamp" not in item and "timestamp" in fallback_res:
                item["timestamp"] = fallback_res["timestamp"]
            return item

        return {"error": "EMPTY_DATA", "symbol": target_symbol, "detail": "Không có dữ liệu hợp đồng."}

    def get_index_quote(self, index_symbol: str = "VN30") -> Dict[str, Any]:
        """
        Lấy dữ liệu chỉ số cơ sở VN30 (Read-only).
        Endpoint chính thức (mục 4.2): GET /market/intradayMarketIndex?indexCode=VN30
        """
        res = self._request_get("/market/intradayMarketIndex", params={"indexCode": index_symbol})
        if "error" in res:
            return {**res, "index": index_symbol}

        data = res.get("data", res) if isinstance(res, dict) else {}
        if isinstance(data, list) and data:
            data = data[0]
        if isinstance(data, dict) and data:
            item = dict(data)
            if "timestamp" not in item and isinstance(res, dict) and "timestamp" in res:
                item["timestamp"] = res["timestamp"]
            return item

        return {"error": "EMPTY_DATA", "index": index_symbol, "detail": "Không có dữ liệu chỉ số."}

    def get_vn30_and_futures_snapshot(
        self,
        futures_symbol: str = "VN30F1M",
        underlying_symbol: str = "VN30",
    ) -> Optional[Dict[str, Any]]:
        """Lấy đồng thời VN30 & VN30F1M (Read-only) và chuẩn hóa về schema chung."""
        fut_q = self.get_market_quote(futures_symbol)
        idx_q = self.get_index_quote(underlying_symbol)
        return parse_neo_quotes_to_tick(
            fut_q,
            idx_q,
            futures_symbol=futures_symbol,
            underlying_symbol=underlying_symbol,
        )

    def get_status(self) -> Dict[str, Any]:
        """Trả về trạng thái kết nối, chế độ Read-only và nhật ký lỗi gần nhất."""
        return {
            "provider": "VPBankS NEO API",
            "read_only": self.READ_ONLY,
            "rate_limit_rps": self.rate_limiter.max_per_second,
            "timezone": TIMEZONE,
            "authenticated": self._is_token_valid(),
            "token_expires_at": self.token_expires_at,
            "resolved_futures_symbol": self._resolved_futures_symbol,
            "disconnect_count": self.disconnect_count,
            "last_error": self.last_error,
            "recent_errors": self.error_log[-5:],
        }


# Alias giữ tương thích ngược với code cũ
NeoApiClient = NeoAPIClient


def _unwrap_quote_dict(raw: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(raw, dict):
        return {}
    if "data" in raw and isinstance(raw["data"], dict):
        inner = raw["data"]
        if isinstance(inner.get("content"), list) and inner["content"]:
            merged = dict(inner["content"][0])
            if "timestamp" not in merged and "timestamp" in raw:
                merged["timestamp"] = raw["timestamp"]
            return merged
        merged = dict(inner)
        if "timestamp" not in merged and "timestamp" in raw:
            merged["timestamp"] = raw["timestamp"]
        return merged
    return raw


def parse_neo_quotes_to_tick(
    futures_quote: Dict[str, Any],
    index_quote: Dict[str, Any],
    futures_symbol: str = "VN30F1M",
    underlying_symbol: str = "VN30",
) -> Optional[Dict[str, Any]]:
    """
    Chuẩn hóa cặp phản hồi REST/WS từ NEO API về cấu trúc tick thống nhất (UTC+7) của src/data/.
    Trả về None nếu thiếu giá hợp lệ.
    """
    if not futures_quote or not index_quote:
        return None
    if "error" in futures_quote or "error" in index_quote:
        return None

    fq = _unwrap_quote_dict(futures_quote)
    iq = _unwrap_quote_dict(index_quote)

    f_price = (
        fq.get("closePrice")
        or fq.get("lastPrice")
        or fq.get("matchPrice")
        or fq.get("close")
    )
    u_price = (
        iq.get("indexValue")
        or iq.get("lastIndex")
        or iq.get("currentIndex")
        or iq.get("lastPrice")
        or iq.get("close")
    )
    f_val = _safe_float(f_price, 0.0)
    u_val = _safe_float(u_price, 0.0)
    if f_val <= 0 or u_val <= 0:
        return None

    ts_raw = fq.get("timestamp") or iq.get("timestamp") or iq.get("indexTime")
    ts_vn = normalize_timestamp_vn(ts_raw)
    ts_vn_iso = normalize_timestamp_vn_iso(ts_raw)
    session_date = ts_vn[:10]

    bid1 = _safe_float(fq.get("bidPrice1"), f_val) or f_val
    bid2 = _safe_float(fq.get("bidPrice2"), bid1) or bid1
    bid3 = _safe_float(fq.get("bidPrice3"), bid2) or bid2
    ask1 = _safe_float(fq.get("askPrice1"), f_val) or f_val
    ask2 = _safe_float(fq.get("askPrice2"), ask1) or ask1
    ask3 = _safe_float(fq.get("askPrice3"), ask2) or ask2

    matched_vol = _safe_int(
        fq.get("totalTradingVolume")
        or fq.get("totalVol")
        or fq.get("totalMatchVol")
        or fq.get("accumulatedVol")
        or fq.get("closeVol")
        or 0
    )

    actual_fut_symbol = str(fq.get("symbol") or futures_symbol)
    actual_und_symbol = str(iq.get("indexCode") or underlying_symbol)

    return {
        "timestamp": ts_vn,
        "timestamp_vn": ts_vn_iso,
        "session_date": session_date,
        "underlying_symbol": actual_und_symbol,
        "futures_symbol": actual_fut_symbol,
        "underlying_price": u_val,
        "futures_price": f_val,
        "bid_price_1": bid1,
        "bid_vol_1": _safe_float(fq.get("bidVol1"), 0.0),
        "bid_price_2": bid2,
        "bid_vol_2": _safe_float(fq.get("bidVol2"), 0.0),
        "bid_price_3": bid3,
        "bid_vol_3": _safe_float(fq.get("bidVol3"), 0.0),
        "ask_price_1": ask1,
        "ask_vol_1": _safe_float(fq.get("askVol1"), 0.0),
        "ask_price_2": ask2,
        "ask_vol_2": _safe_float(fq.get("askVol2"), 0.0),
        "ask_price_3": ask3,
        "ask_vol_3": _safe_float(fq.get("askVol3"), 0.0),
        "matched_volume": matched_vol,
        "data_source": "NEO_API",
        "source": "NEO_API",
    }
