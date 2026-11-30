"""
Cấu hình tập trung cho toàn bộ hệ thống VN30 Futures Basis & Liquidity Risk Monitor.
Đọc các biến môi trường từ .env nếu có, fallback về cấu hình mặc định an toàn.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Tìm thư mục gốc của project
BASE_DIR = Path(__file__).resolve().parent.parent

# Đường dẫn thư mục dữ liệu
SAMPLE_DATA_DIR = BASE_DIR / "data_sample"       # Dữ liệu mô phỏng 10 phiên kiểm chứng offline
REAL_DATA_DIR = BASE_DIR / "data" / "real"        # Dữ liệu thật thu thập từ NEO API
CACHE_DIR = BASE_DIR / "data" / "live_cache"      # Bộ đệm tick realtime trong phiên
DATA_DIR = SAMPLE_DATA_DIR                        # Tương thích ngược (alias)
RESILIENCE_LOG_PATH = REAL_DATA_DIR / "resilience_log.jsonl"

# Đảm bảo các thư mục tồn tại
SAMPLE_DATA_DIR.mkdir(parents=True, exist_ok=True)
REAL_DATA_DIR.mkdir(parents=True, exist_ok=True)
CACHE_DIR.mkdir(parents=True, exist_ok=True)

# Load file .env nếu tồn tại (chỉ ở môi trường local, không commit lên GitHub)
ENV_PATH = BASE_DIR / ".env"
if ENV_PATH.exists():
    load_dotenv(ENV_PATH)


def _safe_int(env_key: str, default: int) -> int:
    raw = os.getenv(env_key, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _safe_float(env_key: str, default: float) -> float:
    raw = os.getenv(env_key, "").strip()
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError:
        return default


# Thiết lập múi giờ Việt Nam chuẩn
TIMEZONE = os.getenv("TIMEZONE", "Asia/Ho_Chi_Minh").strip() or "Asia/Ho_Chi_Minh"

# Mã tài sản mặc định
DEFAULT_FUTURE_SYMBOL = os.getenv("DEFAULT_FUTURE_SYMBOL", "VN30F1M").strip() or "VN30F1M"
DEFAULT_UNDERLYING_SYMBOL = os.getenv("DEFAULT_UNDERLYING_SYMBOL", "VN30").strip() or "VN30"

# Tham số mô hình tài chính
LOOKBACK_WINDOW_DAYS = _safe_int("LOOKBACK_WINDOW_DAYS", 20)
Z_SCORE_THRESHOLD = _safe_float("Z_SCORE_THRESHOLD", 2.0)
SPREAD_SHOCK_PERCENTILE = _safe_float("SPREAD_SHOCK_PERCENTILE", 95.0)
OBI_EXTREME_THRESHOLD = _safe_float("OBI_EXTREME_THRESHOLD", 0.6)

# Cấu hình VPBankS NEO API (Read-only Market Data)
# Tham chiếu: https://neoinvest.vpbanks.com.vn/neo-openapi/docs/auth/token
MAX_REQUESTS_PER_SECOND = max(1, min(_safe_int("MAX_REQUESTS_PER_SECOND", 5), 5))
NEO_API_BASE_URL = (os.getenv("NEO_API_BASE_URL", "https://neoapi.vpbanks.com.vn/neo-api").strip() or "https://neoapi.vpbanks.com.vn/neo-api").rstrip("/")
NEO_AUTH_URL = os.getenv("NEO_AUTH_URL", "https://external.vpbanks.com.vn/auth/token").strip()
NEO_AUTH_ENDPOINT = os.getenv("NEO_AUTH_ENDPOINT", "/auth/token").strip() or "/auth/token"
NEO_WS_URL = os.getenv("NEO_WS_URL", "ws://neoapi.vpbanks.com.vn/stock-stream/broker").strip() or "ws://neoapi.vpbanks.com.vn/stock-stream/broker"
NEO_ACCOUNT_NO = os.getenv("NEO_ACCOUNT_NO", "").strip()
NEO_PASSWORD = os.getenv("NEO_PASSWORD", "").strip()
NEO_TOKEN_TTL_SECONDS = max(60, _safe_int("NEO_TOKEN_TTL_SECONDS", 10800))
NEO_DEVICE_ID = os.getenv("NEO_DEVICE_ID", "vn30-basis-monitor").strip() or "vn30-basis-monitor"
NEO_DEVICE_TYPE = os.getenv("NEO_DEVICE_TYPE", "chrome").strip() or "chrome"

# Cấu hình SSI FastConnect (Bổ trợ & Đối chiếu chéo)
SSI_CONSUMER_ID = os.getenv("SSI_CONSUMER_ID", "").strip()
SSI_CONSUMER_SECRET = os.getenv("SSI_CONSUMER_SECRET", "").strip()
SSI_API_BASE_URL = (os.getenv("SSI_API_BASE_URL", "https://fc-data.ssi.com.vn").strip() or "https://fc-data.ssi.com.vn").rstrip("/")
