# TỪ ĐIỂN DỮ LIỆU (DATA DICTIONARY)
### Dự án: VN30 Futures Basis & Liquidity Risk Monitor

Tài liệu này chuẩn hóa và định nghĩa chi tiết mọi biến dữ liệu thu thập từ **VPBankS NEO API** (nguồn cốt lõi / Primary, 100% Read-only), nguồn đối chiếu bổ trợ **SSI FastConnect v3** (Secondary), cũng như toàn bộ biến số tài chính, kiểm toán chất lượng và đối chiếu chéo trong mã nguồn (`src/`).

---

## 1. Dữ liệu Thị trường Chuẩn hóa (`src/neo_api/client.py`, `src/data/storage.py`)

### Nguồn & Endpoint chính thức
- **Xác thực JWT:** `POST https://external.vpbanks.com.vn/auth/token` (TTL mặc định `10.800s` = 3 giờ; header yêu cầu `Authorization: Bearer <token>`, `x-device`, `x-devicetype`).
- **Chỉ số cơ sở VN30 (REST):** `GET https://neoapi.vpbanks.com.vn/neo-api/market/intradayMarketIndex?indexCode=VN30`
- **Hợp đồng tương lai VN30 (REST):** `GET https://neoapi.vpbanks.com.vn/neo-api/stock/fuStockDetail?stockType=FUVN30&symbols=<resolved_symbol>` *(hàm `resolve_active_futures_symbol` tự động ánh xạ `VN30F1M` sang mã hợp đồng tháng gần nhất đang giao dịch trên sở như `VN30F2509` hoặc `41I1...`).*
- **Luồng thời gian thực (WebSocket):** `ws://neoapi.vpbanks.com.vn/stock-stream/broker` — xác thực `{"action": "auth", "data": "<jwt>"}`, đăng ký kênh `marketInfo` (`VN30`) và `stockInfo` (HĐTL).
- **Nguồn bổ trợ lịch sử & đối chiếu chéo:** SSI FastConnect v3 (`get_ohlc_1minute_historical`, nến 1 phút, không có độ sâu sổ lệnh L2 nên `bid_vol_1..3` và `ask_vol_1..3` quy ước bằng `0`).

### Bảng Định nghĩa Trường Dữ liệu Chuẩn (`vn30_neo_YYYYMMDD.parquet` / `vn30_real_sessions.parquet`)

| Tên biến | Kiểu dữ liệu | Đơn vị | Múi giờ / Định dạng | Mô tả kinh tế / kỹ thuật | Nguồn / Trường gốc |
| :--- | :---: | :---: | :---: | :--- | :--- |
| `timestamp` | String / Datetime | - | `YYYY-MM-DD HH:MM:SS` (`Asia/Ho_Chi_Minh`, `UTC+7`) | Dấu thời gian chuẩn hóa của tick/nến | `timestamp` / `indexTime` |
| `timestamp_vn` | Datetime (TZ) / ISO | - | `YYYY-MM-DD HH:MM:SS+07:00` (`Asia/Ho_Chi_Minh`) | Dấu thời gian có thông tin múi giờ phục vụ sắp xếp & `merge_asof` | Hệ thống (`normalize_timestamp_vn_iso`) |
| `session_date` | String | - | `YYYY-MM-DD` | Ngày phiên giao dịch theo giờ Việt Nam (`ICT`) | Trích từ `timestamp_vn` |
| `underlying_symbol` | String | - | `VN30` | Mã chỉ số cơ sở đại diện rổ 30 cổ phiếu vốn hóa lớn | `indexCode` |
| `underlying_price` | Float | Điểm | Số thực dương | Điểm chỉ số VN30 hiện tại | `indexValue` (NEO) / `close` (SSI) |
| `futures_symbol` | String | - | VD: `41I1GC000`, `VN30F2509`, `VN30F1M` | Mã hợp đồng tương lai VN30 tháng gần nhất | `symbol` (`/stock/fuStockDetail`) |
| `futures_price` | Float | Điểm | 1 chữ số thập phân | Giá khớp gần nhất của HĐTL VN30 | `closePrice` / `lastPrice` (NEO) / `close` (SSI) |
| `bid_price_1,2,3` | Float | Điểm | 1 chữ số thập phân | 3 mức giá đặt mua tốt nhất (Level 1–3; xử lý an toàn `"ATO"`/`"ATC"`) | `bidPrice1..3` |
| `bid_vol_1,2,3` | Float / Int | HĐ | $\ge 0$ | Khối lượng dư mua tại 3 bước giá tốt nhất (`0` nếu từ nến 1m SSI) | `bidVol1..3` |
| `ask_price_1,2,3` | Float | Điểm | 1 chữ số thập phân | 3 mức giá đặt bán tốt nhất (Level 1–3; xử lý an toàn `"ATO"`/`"ATC"`) | `askPrice1..3` |
| `ask_vol_1,2,3` | Float / Int | HĐ | $\ge 0$ | Khối lượng dư bán tại 3 bước giá tốt nhất (`0` nếu từ nến 1m SSI) | `askVol1..3` |
| `matched_volume` | Integer | HĐ | $\ge 0$ | Tổng khối lượng khớp lệnh tích lũy / theo nến | `totalTradingVolume` / `totalVol` |
| `source` / `data_source` | String | - | `NEO_API` hoặc `SSI_FASTCONNECT` | Nhãn phân biệt nguồn dữ liệu (`NEO_API` được ưu tiên khi trùng timestamp) | `parse_neo_quotes_to_tick` / `storage.py` |

*(Ghi chú: Dữ liệu nến lịch sử 1 phút từ `ssi_client.py` có thêm `f_high`, `f_low` biểu diễn giá cao nhất/thấp nhất trong phút của HĐTL).*

---

## 2. Các Biến số Phân tích Định lượng (`src/finance/`, `src/analytics/`)

| Tên biến | Công thức / Quy tắc trong code | Miền giá trị | Ý nghĩa tài chính & Ứng dụng |
| :--- | :--- | :---: | :--- |
| `basis` | $\text{Basis}_t = P_{\text{Futures}, t} - P_{\text{Underlying}, t}$ | $(-\infty, +\infty)$ (Điểm) | Độ lệch giá giữa phái sinh và cơ sở; phản ánh kỳ vọng thị trường và chi phí vốn ngắn hạn. |
| `z_basis` | $Z_{\text{Basis}, t} = \frac{\text{Basis}_t - \mu_w}{\sigma_w}$ (mặc định $w = 20$) | Chuẩn hóa $(\sigma)$ | Độ lệch chuẩn hóa trượt theo quá khứ; $\|Z\| \ge 2.0$ cảnh báo vùng phân kỳ cực trị. |
| `relative_spread` | $\text{Spread}_t(\%) = \frac{\text{Ask}_1 - \text{Bid}_1}{\frac{1}{2}(\text{Ask}_1 + \text{Bid}_1)} \times 100$ | $[0\%, +\infty)$ | Chi phí chênh lệch mua–bán tương đối; phát hiện thanh khoản co hẹp và sốc trượt giá. |
| `obi` | $OBI_t = \frac{\sum_{i=1}^3 V_{\text{Bid},i} - \sum_{i=1}^3 V_{\text{Ask},i}}{\sum_{i=1}^3 V_{\text{Bid},i} + \sum_{i=1}^3 V_{\text{Ask},i}}$ | $[-1.0, +1.0]$ | Mất cân bằng sổ lệnh 3 bước giá; $\|OBI\| \ge 0.6$ phản ánh áp lực mua/bán ngắn hạn áp đảo. |
| `micro_price` | $P_{\text{micro}} = \frac{P_{\text{Bid},1} \cdot V_{\text{Ask},1} + P_{\text{Ask},1} \cdot V_{\text{Bid},1}}{V_{\text{Bid},1} + V_{\text{Ask},1}}$ | Điểm | Giá vi mô có trọng số khối lượng tại Level 1 (`calculate_micro_price`). |
| `dte` | Thứ Năm tuần thứ 3 của tháng $-$ Ngày hiện tại | $[0, 31]$ (Ngày) | Số ngày còn lại đến đáo hạn HĐTL VN30F1M (`get_expiry_date`, `calculate_dte`). |
| `fair_basis` | $\text{FairBasis} = S \cdot (r - q) \cdot \frac{\text{DTE}}{365}$ (`r=0.05`, `q=0.015`) | Điểm | Basis lý thuyết theo mô hình Chi phí vốn nắm giữ (*Cost-of-Carry*). |
| `risk_score` | Thang điểm tổng hợp từ `10` (cơ sở) + Basis (`+15`/`+35`) + Spread (`+35`) + OBI (`+20`) | $[10, 100]$ | `<35`: Bình thường, `35–64`: Chú ý, `>=65`: Rủi ro cao (`evaluate_system_risk`). |
| `market_regime` | 6 trạng thái: `BALANCED_NORMAL`, `BASIS_STRETCH`, `ORDERBOOK_IMBALANCE_PRESSURE`, `BASIS_EXTREME`, `LIQUIDITY_STRESS`, `BASIS_EXTREME_ILLIQUID` | Enum (String) | Phân loại chế độ vi cấu trúc nội ngày theo thứ tự ưu tiên rủi ro (`classify_market_regime`). |
| `intraday_window` | `ATO (08:45-09:15)`, `Phiên Sáng (09:15-11:30)`, `Phiên Chiều (13:00-14:30)`, `ATC (14:30-14:45)` | Enum (String) | Tách khung giờ khớp lệnh định kỳ nhiễu cao khỏi khớp lệnh liên tục (`classify_intraday_window`). |
| `avg_fill_price` / `slippage_points` | Khớp giả định qua 3 bước giá (hoặc ước lượng bảo thủ theo Spread nếu không có L2) | Điểm / % | Đầu ra của bộ mô phỏng chi phí thực thi Read-only (`simulate_order_execution`). |

---

## 3. Biến số Đối chiếu Chéo & Nhật ký Sự cố (`src/data/cross_check.py`, `resilience_log.jsonl`)

| Tên biến | Mô tả |
| :--- | :--- |
| `matched_records` | Số cặp bản ghi khớp thời gian giữa **VPBankS NEO API** và **SSI FastConnect** trong ngưỡng $\pm 60\text{s}$ (`merge_asof`). |
| `mean_abs_futures_diff`, `max_abs_futures_diff` | Chênh lệch tuyệt đối trung bình / tối đa của giá HĐTL giữa 2 nguồn (điểm). |
| `mean_abs_underlying_diff`, `max_abs_underlying_diff` | Chênh lệch tuyệt đối trung bình / tối đa của chỉ số VN30 giữa 2 nguồn (điểm). |
| `mean_abs_basis_diff`, `max_abs_basis_diff` | Chênh lệch tuyệt đối trung bình / tối đa của Basis giữa 2 nguồn (điểm). |
| `mean_lag_seconds` | Độ trễ đồng bộ trung bình giữa timestamp hai nguồn (giây). |
| `cross_check_status` | `PASS` (khi `mean_abs_basis_diff <= 1.0`), `WARNING`, `NO_OVERLAP`, hoặc `N/A`. |
| `resilience_log` (`audit_data_resilience` & `resilience_log.jsonl`) | Theo dõi `missing_values_count`, `duplicate_timestamps_count`, `crossed_book_count` (`Ask1 < Bid1`), `negative_volume_count`, `zero_l2_depth_count`, `api_disconnects`, và các mã sự cố HTTP (`HTTP_401`, `HTTP_403_IP_WHITELIST`, `HTTP_429_RATE_LIMIT`, `TIMEOUT`, `CONNECTION_ERROR`, `WS_DISCONNECT`). |
