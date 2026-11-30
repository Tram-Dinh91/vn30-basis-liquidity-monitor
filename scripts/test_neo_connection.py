"""
Script kiểm tra kết nối thực tế tới VPBankS NEO API (100% Read-Only).
Kiểm tra:
1. Cấu hình biến môi trường .env (che tuyệt đối mật khẩu & token)
2. Xác thực JWT qua POST /auth/token (hiệu lực 3 giờ / 10.800s)
3. Kiểm tra quyền IP Whitelist và kéo thử dữ liệu VN30 + VN30F1M
"""
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

# Thêm root vào sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.config import (
    NEO_ACCOUNT_NO,
    NEO_PASSWORD,
    NEO_API_BASE_URL,
    NEO_AUTH_URL,
    NEO_AUTH_ENDPOINT,
    DEFAULT_FUTURE_SYMBOL,
    DEFAULT_UNDERLYING_SYMBOL,
    TIMEZONE,
)
from src.neo_api.client import NeoAPIClient, parse_neo_quotes_to_tick


def _mask_secret(value: str, visible_prefix: int = 3, visible_suffix: int = 2) -> str:
    if not value:
        return "***"
    if len(value) <= visible_prefix + visible_suffix:
        return "*" * len(value)
    return f"{value[:visible_prefix]}***{value[-visible_suffix:]}"


def test_connection() -> bool:
    print("=" * 68)
    print("🚀 KIỂM TRA KẾT NỐI VPBANKS NEO API (READ-ONLY MARKET DATA)")
    print("=" * 68)

    # 1. Kiểm tra biến môi trường .env (không bao giờ in mật khẩu hoặc toàn bộ token)
    if (
        not NEO_ACCOUNT_NO
        or not NEO_PASSWORD
        or "your_" in NEO_ACCOUNT_NO.lower()
        or "your_" in NEO_PASSWORD.lower()
    ):
        print("❌ LỖI: Chưa điền NEO_ACCOUNT_NO hoặc NEO_PASSWORD hợp lệ trong .env!")
        print("👉 Hướng dẫn: Copy .env.example thành .env, sau đó điền số tài khoản lưu ký & mật khẩu VPBankS.")
        return False

    client = NeoAPIClient()
    print("✅ Đã tải cấu hình NEO API:")
    print(f"   - Base URL:    {NEO_API_BASE_URL}")
    print(f"   - Auth URL:    {client.auth_url} (Endpoint: {NEO_AUTH_ENDPOINT})")
    print(f"   - Tài khoản:   {_mask_secret(NEO_ACCOUNT_NO, 4, 2)}")
    print("   - Mật khẩu:    ******** (đã ẩn hoàn toàn)")

    # 2. Thử gọi POST /auth/token
    print("\n⏳ 1. Đang xác thực JWT qua POST /auth/token...")
    auth_success = client.authenticate(force=True)

    if not auth_success:
        print(f"❌ XÁC THỰC THẤT BẠI! Chi tiết: {client.last_error}")
        print("👉 Gợi ý khắc phục:")
        print("   1. Kiểm tra lại Số tài khoản lưu ký (NEO_ACCOUNT_NO) và Mật khẩu (NEO_PASSWORD).")
        print("   2. Đảm bảo máy tính đang kết nối từ địa chỉ IP đã đăng ký Whitelist với VPBankS.")
        print("   3. Đối chiếu tên trường JSON ('username' / 'password' và 'data.access_token') trên trang NEO API Docs (/docs/auth/token).")
        print("   4. Nếu gặp 404 tại Auth URL, kiểm tra lại NEO_AUTH_URL trong .env.")
        return False

    vn_tz = ZoneInfo(TIMEZONE)
    exp_str = datetime.fromtimestamp(client.token_expires_at, tz=vn_tz).strftime("%Y-%m-%d %H:%M:%S ICT")
    masked_token = _mask_secret(client.token or "", 10, 4)
    print("✅ XÁC THỰC THÀNH CÔNG (HTTP 200)!")
    print(f"   - Access Token: {masked_token}")
    print(f"   - Hết hạn lúc:  {exp_str} (TTL ~{client._last_ttl}s)")

    # 3. Kiểm tra Read-Only endpoint chỉ số VN30
    print(f"\n⏳ 2. Đang đọc dữ liệu chỉ số cơ sở {DEFAULT_UNDERLYING_SYMBOL} (Read-only)...")
    quote_s = client.get_index_quote(DEFAULT_UNDERLYING_SYMBOL)
    if "error" in quote_s:
        print(f"⚠️ Không lấy được dữ liệu {DEFAULT_UNDERLYING_SYMBOL}: {quote_s}")
    else:
        idx_val = quote_s.get("indexValue") or quote_s.get("lastIndex") or "N/A"
        print(f"✅ Đã nhận dữ liệu {DEFAULT_UNDERLYING_SYMBOL}: indexValue = {idx_val} | time = {quote_s.get('indexTime', 'N/A')}")

    # 4. Kiểm tra Read-Only endpoint HĐTL VN30F1M
    print(f"\n⏳ 3. Đang đọc dữ liệu HĐTL {DEFAULT_FUTURE_SYMBOL} (Read-only)...")
    quote_f = client.get_market_quote(DEFAULT_FUTURE_SYMBOL)
    if "error" in quote_f:
        print(f"⚠️ Không lấy được dữ liệu {DEFAULT_FUTURE_SYMBOL}: {quote_f}")
    else:
        print(f"✅ Đã nhận dữ liệu {quote_f.get('symbol', DEFAULT_FUTURE_SYMBOL)}:")
        print(f"   - Giá khớp (closePrice): {quote_f.get('closePrice', quote_f.get('lastPrice', 'N/A'))}")
        print(f"   - Mua 1 (bid1):          {quote_f.get('bidPrice1', 'N/A')} (KL: {quote_f.get('bidVol1', 'N/A')})")
        print(f"   - Bán 1 (ask1):          {quote_f.get('askPrice1', 'N/A')} (KL: {quote_f.get('askVol1', 'N/A')})")

    tick = parse_neo_quotes_to_tick(quote_f, quote_s, DEFAULT_FUTURE_SYMBOL, DEFAULT_UNDERLYING_SYMBOL)
    print("\n" + "=" * 68)
    if tick:
        basis = tick["futures_price"] - tick["underlying_price"]
        print(
            f"🎉 NỐI API THÀNH CÔNG 100%! [{tick['timestamp']}] "
            f"VN30={tick['underlying_price']:.2f} | {tick['futures_symbol']}={tick['futures_price']:.1f} | Basis={basis:+.2f}"
        )
    else:
        print("⚠️ Đã xác thực nhưng chưa đủ quote hợp lệ (có thể ngoài giờ giao dịch hoặc lệch mã hợp đồng).")
    print("=" * 68)
    return bool(auth_success)


if __name__ == "__main__":
    ok = test_connection()
    sys.exit(0 if ok else 1)
