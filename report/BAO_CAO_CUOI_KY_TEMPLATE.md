# BÁO CÁO ĐỒ ÁN CUỐI KỲ HỌC PHẦN
## GÓI PHẦN MỀM ỨNG DỤNG CHO TÀI CHÍNH 1 (`261BFF401101` / `261BFF401102`)

**ĐỀ TÀI:**  
### HỆ THỐNG GIÁM SÁT ĐỘ LỆCH PHÁI SINH – CƠ SỞ & RỦI RO THANH KHOẢN HỢP ĐỒNG TƯƠNG LAI VN30
*(VN30 Futures Basis & Liquidity Risk Monitor)*

* **Sinh viên thực hiện:** Đinh Quỳnh Trâm
* **Mã số sinh viên:** K244141702
* **Giảng viên hướng dẫn:** Th.S Ngô Phú Thanh
* **Khoa:** Tài chính – Ngân hàng, Trường Đại học Kinh tế – Luật (ĐHQG TP.HCM)
* **Thời gian thực hiện:** Học kỳ 1, Năm học 2026 – 2027

---

## 1. TÓM TẮT ĐIỀU HÀNH (EXECUTIVE SUMMARY)
Hợp đồng tương lai chỉ số VN30 (tháng gần nhất, ký hiệu quy ước `VN30F1M`) là công cụ phòng vệ rủi ro (*hedging*) và giao dịch ngắn hạn có thanh khoản cao trên thị trường chứng khoán phái sinh Việt Nam. Tuy nhiên, nhà đầu tư thường đối mặt với hai rủi ro vi cấu trúc lớn: **phân kỳ Basis cực trị** (giá phái sinh bị đẩy lệch xa chỉ số cơ sở VN30 vượt quá cân bằng thống kê) và **chi phí trượt giá ẩn (slippage)** khi sổ lệnh co hẹp thanh khoản.

Đồ án xây dựng hệ thống FinTech vận hành **100% ở chế độ chỉ đọc (Read-only)** sử dụng **VPBankS NEO API** làm hạ tầng dữ liệu cốt lõi (Primary Source — REST $\le 5\text{ RPS}$ + WebSocket Streaming), kết hợp **SSI FastConnect v3** làm nguồn dữ liệu lịch sử bổ trợ và đối chiếu chéo (Cross-check / Secondary Source). Hệ thống cung cấp chuỗi xử lý định lượng khép kín từ thu thập, làm sạch, tính toán 4 nhóm chỉ báo vi cấu trúc (`Basis`, `Z-Basis / Fair Basis`, `Relative Spread`, `OBI 3 bước giá`), chấm điểm rủi ro theo 6 chế độ thị trường (`Market Regime`), mô phỏng trượt giá giả định (*Read-only Simulator*), kiểm chứng ngoài mẫu (*Out-of-sample Validation*) tách riêng khung giờ nhiễu ATO/ATC, đến bảng điều khiển tương tác trên **Streamlit + Plotly**.

---

## 2. VẤN ĐỀ VÀ NHU CẦU NGƯỜI DÙNG (PROBLEM & USER NEEDS)

### 2.1. Bối cảnh và Khó khăn Thực tế
* **Nhiễu tâm lý từ biến động tức thời:** Người giao dịch chỉ quan sát giá khớp gần nhất sẽ khó đánh giá độ lệch $\text{Basis}_t = P_{\text{Futures}, t} - P_{\text{VN30}, t}$ đang ở vùng cân bằng hay đã chạm ngưỡng phân kỳ cực trị ($|Z_{\text{Basis}}| \ge 2.0$) và đang lệch bao nhiêu so với giá trị lý thuyết *Cost-of-Carry* ($F^*$).
* **Rủi ro thanh khoản ẩn (Slippage):** Giá khớp cuối không phản ánh độ mỏng của sổ lệnh 3 bước giá. Khi *Relative Bid-Ask Spread* giãn rộng hoặc *Order Book Imbalance (OBI)* lệch cực đoan, lệnh quy mô lớn dễ bị khớp xuyên nhiều bước giá với chi phí thực thi cao hơn kỳ vọng.
* **Yêu cầu an toàn & kiểm chứng thực nghiệm:** Đề tài bắt buộc khai thác **VPBankS NEO API** làm trục dữ liệu chính, tuyệt đối **không** phát sinh lệnh giao dịch tiền thật (100% Read-only), chuẩn hóa múi giờ `Asia/Ho_Chi_Minh` (`UTC+7`) và có cơ chế lưu trữ – phục hồi khi lỗi mạng hoặc IP Whitelist.

### 2.2. Đối tượng Người dùng Mục tiêu
1. **Nhà giao dịch phái sinh cá nhân:** Nhận diện vùng Basis căng cực trị và kiểm tra trước chi phí trượt giá giả định theo quy mô hợp đồng (`10`, `20`, `30`, `50`, `75`, `100` HĐ).
2. **Nhà đầu tư nắm giữ danh mục cổ phiếu VN30:** Xác định thời điểm phòng hộ rủi ro (*hedging*) với mức chênh lệch Basis hợp lý so với *Fair Basis* theo số ngày đến đáo hạn (`DTE`).
3. **Chuyên viên phân tích / quản trị rủi ro định lượng:** Theo dõi nhật ký sự cố dữ liệu (*Resilience Log*), kiểm chứng ngoài mẫu và đối chiếu độ tin cậy giữa hai nhà cung cấp dữ liệu thị trường.

---

## 3. THIẾT KẾ SẢN PHẨM & SƠ ĐỒ KIẾN TRÚC (SYSTEM ARCHITECTURE)

Hệ thống tuân thủ chuỗi xử lý **5 lớp tích hợp xuyên suốt** (100% Read-only):

`Data Ingestion (VPBankS NEO API / SSI) -> Market Regime & Risk Scoring -> Slippage Simulator (Read-only) -> Out-of-sample Validation & Resilience Log -> Streamlit Decision Flow`

*(Xem chi tiết sơ đồ phân tầng trong [`docs/architecture.md`](../docs/architecture.md))*

* **Công nghệ sử dụng:** Python `3.14.6`, `pandas`, `numpy`, `pyarrow` (Parquet), `requests`, `websockets`, `python-dotenv`, `ssi-sdk`, `streamlit`, `plotly`, `pytest`.
* **Cấu trúc module hóa:**
  * `src/neo_api/`: `client.py` (`NeoAPIClient`, `RateLimiter`, chuẩn hóa UTC+7) & `stream.py` (`NeoWebSocketHandler` với Exponential Backoff & tự làm mới JWT).
  * `src/data/`: `storage.py` (quét động Parquet, ưu tiên `NEO_API`, kiểm toán chất lượng), `cross_check.py`, `ssi_client.py`, `generator.py`.
  * `src/finance/`: `basis.py`, `liquidity.py`, `orderbook.py` (tách biệt hoàn toàn khỏi UI để kiểm thử đơn vị).
  * `src/analytics/`: `risk_engine.py`, `metrics.py`.
  * `src/app/`: `main.py`, `components.py`.
* **Cơ chế bảo mật & đóng gói:** Toàn bộ thông tin nhạy cảm (`NEO_ACCOUNT_NO`, `NEO_PASSWORD`, `SSI_CONSUMER_ID`, `SSI_CONSUMER_SECRET`) lưu độc lập trong `.env` (nằm trong `.gitignore`). Script `scripts/package_submission.py` tự động loại trừ `.env*` (trừ `.env.example`), `*.token`, `jwt_token.json`, `.git`, `.venv`, `__pycache__` khi nén bài nộp.

---

## 4. TÍCH HỢP VPBANKS NEO API & KỸ THUẬT DỮ LIỆU (DATA ENGINEERING)

### 4.1. Đặc tả Kết nối Chính thức VPBankS NEO API (Read-Only)
1. **Xác thực JWT Token (`POST /auth/token`):**
   * Gọi `POST https://external.vpbanks.com.vn/auth/token` với body `{"username": "<Số TK lưu ký>", "password": "<Mật khẩu>"}` (qua biến môi trường `NEO_ACCOUNT_NO`, `NEO_PASSWORD`).
   * Nhận `data.access_token` có thời hạn `10.800 giây` (03 giờ). Mọi request đọc dữ liệu đều đính kèm `Authorization: Bearer <access_token>`, `x-device`, `x-devicetype`.
   * **Auto-Refresh:** Tự động xin cấp lại token trước khi hết hạn `15 phút` (`REFRESH_MARGIN_SECONDS = 900`, sau ~2 giờ 45 phút) và tự động refresh + retry đúng `1` lần nếu gặp HTTP `401 Unauthorized`.
2. **Endpoint Dữ liệu Thị trường (REST, Base URL `https://neoapi.vpbanks.com.vn/neo-api`):**
   * **Chỉ số cơ sở `VN30`:** `GET /market/intradayMarketIndex?indexCode=VN30`.
   * **HĐTL `VN30F1M` & Sổ lệnh 3 bước giá:** `GET /stock/fuStockDetail?stockType=FUVN30&symbols=<symbol>` (tự động ánh xạ `VN30F1M` sang mã hợp đồng tháng gần nhất đang niêm yết như `VN30F2509` / `41I1...`; xử lý an toàn cả giá `"ATO"` / `"ATC"`).
3. **Luồng Thời gian thực WebSocket:**
   * Kết nối `ws://neoapi.vpbanks.com.vn/stock-stream/broker`, gửi gói xác thực `{"action": "auth", "data": "<jwt_token>"}` và đăng ký 2 kênh `marketInfo` (`VN30`) + `stockInfo` (HĐTL).
   * Tích hợp **Reconnect with Exponential Backoff** (khởi điểm `2s`, nhân đôi tối đa `60s`, giới hạn `max_retries`) và chủ động làm mới kết nối khi token chạm ngưỡng 3 giờ.
4. **Quản trị Tần suất & Nhật ký Sự cố (Rate Limit & Resilience Log):**
   * `RateLimiter` khóa cứng $\le 5\text{ RPS}$ với khoảng nghỉ tối thiểu `0.22s` giữa các REST request.
   * Phân loại và ghi nhận JSONL vào `data/real/resilience_log.jsonl` cho các nhóm lỗi: `HTTP_401`, `HTTP_403_IP_WHITELIST` (IP chưa đăng ký Whitelist), `HTTP_429_RATE_LIMIT`, `TIMEOUT`, `CONNECTION_ERROR`, `WS_DISCONNECT`, kèm cơ chế **Graceful Fallback** chuyển mượt sang dữ liệu đã lưu trong `data/real/` mà không làm treo ứng dụng.

### 4.2. Quy trình Làm sạch, Lưu trữ & Đối chiếu Chéo
* **Chuẩn hóa thời gian & Làm sạch (`scripts/collect_live_data.py`):** Thu thập trong giờ giao dịch Việt Nam (**09:00–11:30** và **13:00–14:45** `Asia/Ho_Chi_Minh`, `UTC+7`), lọc bỏ `NaN`, khử trùng lặp `timestamp`, loại bỏ bản ghi có `ask_price_1 < bid_price_1` hoặc giá/khối lượng $\le 0$, lưu nối tiếp theo phiên vào `data/real/vn30_neo_YYYYMMDD.parquet` với nhãn `source="NEO_API"`.
* **Ưu tiên nguồn dữ liệu (`src/data/storage.py`):** Khi quét động `data/real/*.parquet`, hệ thống tự động chuẩn hóa cột `timestamp_vn` (`UTC+7`) và ưu tiên giữ bản ghi `source="NEO_API"` làm nguồn chính nếu trùng mốc thời gian với `SSI_FASTCONNECT`.
* **Hiện trạng dữ liệu đã tích lũy trong dự án:**
  * **Nguồn dữ liệu thị trường thật (SSI FastConnect v3, `data/real/vn30_real_sessions.parquet`):** Đã thu thập **3.100 bản ghi** nến 1 phút qua **16 phiên giao dịch liên tiếp** (`2026-11-09` $\rightarrow$ `2026-12-01`), gồm `1.871` dòng phiên sáng (`09h–11h`) và `1.229` dòng phiên chiều (`13h–14h`).
  * **Nguồn VPBankS NEO API & Nhật ký Sự cố (`data/real/resilience_log.jsonl`):** Đã kiểm chứng xác thực `POST https://external.vpbanks.com.vn/auth/token` thành công (`HTTP 200`, cấp JWT Token thật), đồng thời ghi nhận phản hồi `NEOINP000401` / `403` do tài khoản/IP chưa kích hoạt quyền NeoAPI trên máy chủ VPBankS; hệ thống tự động kích hoạt **Graceful Fallback** sang chuỗi dữ liệu thật đã lưu trong `data/real/`.
  * **Bộ dữ liệu kiểm chứng Sandbox có L2 (`data_sample/vn30_futures_10sessions.parquet`):** **2.400 bản ghi** mô phỏng **10 phiên** (`2026-11-10` $\rightarrow$ `2026-11-23`), đầy đủ độ sâu L2 3 bước giá để kiểm chứng khi thị trường đóng cửa và đánh giá mô phỏng trượt giá L2 walk.

---

## 5. PHƯƠNG PHÁP TÀI CHÍNH VÀ MÔ HÌNH PHÂN TÍCH

Hệ thống triển khai 6 trụ cột định lượng tách biệt hoàn toàn với tầng giao diện (xem chi tiết công thức tại [`docs/data_dictionary.md`](../docs/data_dictionary.md)):

1. **Basis & Định giá *Cost-of-Carry*:**
   $$\text{Basis}_t = P_{\text{Futures}, t} - P_{\text{VN30}, t}, \qquad F^* = S \cdot \left[1 + (r - q) \cdot \frac{\text{DTE}}{365}\right]$$
   *(với mặc định trong code `risk_free_rate = 0.05`, `dividend_yield = 0.015`, và `DTE` tính tới thứ Năm tuần thứ 3 của tháng đáo hạn).*
2. **Chuẩn hóa Thống kê Trượt ($Z_{\text{Basis}}$):**
   $$Z_{\text{Basis}, t} = \frac{\text{Basis}_t - \mu_{w}}{\sigma_{w}} \quad (w = 20 \text{ quan sát})$$
   Ngưỡng cảnh báo cực trị mặc định $|Z| \ge 2.0$.
3. **Mất cân bằng Sổ lệnh 3 bước giá (*Order Book Imbalance — OBI*):**
   $$OBI_t = \frac{\sum_{i=1}^3 V_{\text{Bid}, i} - \sum_{i=1}^3 V_{\text{Ask}, i}}{\sum_{i=1}^3 V_{\text{Bid}, i} + \sum_{i=1}^3 V_{\text{Ask}, i}} \in [-1.0, +1.0]$$
4. **Độ giãn Chênh lệch Mua – Bán Tương đối (*Relative Bid-Ask Spread*):**
   $$\text{Spread}_t(\%) = \frac{\text{Ask}_1 - \text{Bid}_1}{\frac{1}{2}(\text{Ask}_1 + \text{Bid}_1)} \times 100$$
5. **Phân loại Chế độ Thị trường & Điểm Rủi ro (`src/analytics/risk_engine.py`):**
   Kết hợp 3 chiều chỉ báo để gán nhãn 6 chế độ (`BALANCED_NORMAL`, `BASIS_STRETCH`, `ORDERBOOK_IMBALANCE_PRESSURE`, `BASIS_EXTREME`, `LIQUIDITY_STRESS`, `BASIS_EXTREME_ILLIQUID`) và chấm điểm rủi ro thang `10–100` (Bình thường `< 35`, Chú ý `35–64`, Rủi ro cao $\ge 65$).
6. **Mô phỏng Trượt giá (*Read-only Simulator*) & Kiểm chứng Ngoài mẫu (*Out-of-sample*):**
   * Mô phỏng khớp lệnh giả định `BUY` / `SELL` qua 3 bước giá để đo `avg_fill_price`, `slippage_points`, `total_cost_vs_mid_points` và `depth_coverage_pct` (khi dữ liệu là nến 1m chưa có độ sâu L2, hàm tự động dùng ước lượng bảo thủ theo nửa Spread và bước giá `0.1` điểm).
   * Chia chuỗi thời gian `70% Train / 30% Test` (*causal rolling*, không *look-ahead bias*) để học ngưỡng Spread P95 trên Train và đánh giá tỷ lệ hội tụ (*mean-reversion*) trên Test sau `horizon_bars = 5`, tách riêng khung giờ nhiễu `ATO (08:45–09:15)` và `ATC (14:30–14:45)`.

---

## 6. TRIỂN KHAI SẢN PHẨM & TRẢI NGHIỆM GIAO DIỆN (UI/UX)

Giao diện `src/app/main.py` (`components.py`, `i18n.py`) được thiết kế theo chuẩn **FinTech Terminal hiện đại** hỗ trợ **Dual-Theme (Dark / Light)** và **Song ngữ tức thì (VI / EN)**:
* **Topbar Một Hàng & Trạng thái Phiên:**
  * Hiển thị rõ nguồn dữ liệu đang dùng (`NEO API · LIVE` / `NEO API · CACHED` / `FALLBACK · SSI CACHED` / `SANDBOX · MÔ PHỎNG`), trạng thái phiên (`LIVE` / `CACHED` / `Ngoài giờ`) và mốc cập nhật gần nhất theo giờ `UTC+7`.
  * Nút `↻ Đồng bộ` chủ động tải phiên mới nhất, cùng nút chuyển giao diện **Tối / Sáng**, **VI / EN** và Popover `⚙️ Cài đặt` (chỉnh ngưỡng $Z$-score, OBI, cửa sổ trượt, Spread shock, bật tắt Sandbox).
* **4 Tab Chức năng:**
  1. **Giám sát Nội ngày & Mô phỏng Trượt giá:** 4 thẻ KPI, Banner Market Regime, biểu đồ 2 trục Plotly (hỗ trợ nút `⤢ Phóng to` toàn màn hình), tháp sổ lệnh 3 bước giá dạng bảng trực quan và bộ mô phỏng trượt giá giả định (`10, 20, 30, 50, 75, 100` HĐ).
  2. **Kiểm chứng Ngoài mẫu & Thống kê:** Kết quả Train/Test `70/30`, bảng phân tách khung giờ `ATO/ATC` vs khớp lệnh liên tục, biểu đồ phân tán Spread vs $|\Delta P|$ và bảng thống kê mô tả.
  3. **Đối chiếu NEO/SSI & Nhật ký Sự cố:** Kiểm toán chất lượng dữ liệu thô (`NaN`, trùng lặp, `Ask1 < Bid1`, `zero_l2_depth_count`), kết quả đối chiếu chéo `cross_check_sources` và bảng nhật ký sự cố thực tế đọc từ `data/real/resilience_log.jsonl`.
  4. **Phương pháp, Giới hạn & Miễn trừ:** Minh bạch công thức, giới hạn dữ liệu và tuyên bố miễn trừ trách nhiệm học thuật.

---

## 7. KIỂM THỬ VÀ KẾT QUẢ THỰC NGHIỆM (TESTING & RESULTS)

### 7.1. Kiểm thử Tự động (`pytest`)
Toàn bộ bộ kiểm thử tự động đạt **37/37 PASSED (100%)** (chạy offline với `unittest.mock`, không gọi mạng thật):
* `tests/test_basis.py` (6 tests): `calculate_basis`, `calculate_basis_series`, `calculate_z_score`, `get_expiry_date`, `calculate_dte`, `calculate_fair_basis`.
* `tests/test_liquidity.py` (4 tests): `calculate_relative_spread`, `calculate_market_depth`, `detect_spread_shock`, `simulate_slippage_scenarios`.
* `tests/test_orderbook.py` (5 tests): `calculate_obi`, `calculate_micro_price`, `classify_obi_signal`, `simulate_order_execution` (cả L2 walk và fallback khi không có độ sâu L2).
* `tests/test_risk.py` (3 tests): `evaluate_system_risk` (Normal/Critical), `classify_market_regime` (6 chế độ).
* `tests/test_metrics_oos.py` (2 tests): `classify_intraday_window`, `evaluate_out_of_sample_signals`.
* `tests/test_storage.py` (7 tests): sinh dữ liệu mẫu, kiểm toán anomaly (`Ask < Bid`, khối lượng âm, `NaN`, trùng lặp), `get_real_data_fingerprint`, `load_all_real_sessions`, `sync_latest_sessions` offline-safe, `get_market_session_status`.
* `tests/test_neo_and_crosscheck.py` (10 tests): xác thực `POST /auth/token` & chèn header `Authorization: Bearer` + `x-device`/`x-devicetype`, auto-refresh trước 15 phút & retry đúng 1 lần khi `401`, `RateLimiter <= 5 RPS`, xử lý an toàn `403`/`429`/`ConnectionError`, parse giá `"ATO"`/`"ATC"`, `clean_real_ticks_df` & khung giờ giao dịch VN, ưu tiên `NEO_API` trong `storage.py`, WebSocket auth/subscribe/exponential backoff và `cross_check_sources`.

### 7.2. Kết quả Thực nghiệm (Đo trực tiếp trên Dữ liệu Dự án)

#### A. Dữ liệu Thị trường Thật (`data/real/vn30_real_sessions.parquet` — 16 phiên SSI 1m, 3.100 bản ghi)
* **Phạm vi thời gian:** `2026-11-09 09:15:00+07:00` $\rightarrow$ `2026-12-01 14:45:00+07:00` (`1.871` dòng phiên sáng + `1.229` dòng phiên chiều).
* **Kiểm toán chất lượng:** `missing_values_count = 0`, `duplicate_timestamps_count = 0`, `crossed_book_count = 0`, `negative_volume_count = 0`, trạng thái `GOOD` (`zero_l2_depth_count = 3.100` do đặc thù nến OHLC 1m).
* **Thống kê mô tả (`basis` & `relative_spread`):**

| Chỉ số | Số lượng | Mean | Std | Min | 25% | Median | 75% | Max |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `basis` (điểm) | 3.100 | -0.6350 | 3.2855 | -16.5500 | -2.2400 | -0.1150 | 1.6225 | 9.7000 |
| `relative_spread` (%) | 3.100 | 0.0111 | 0.0002 | 0.0107 | 0.0109 | 0.0112 | 0.0113 | 0.0115 |

* **Kiểm chứng Ngoài mẫu (`split_ratio = 0.7`, `window = 20`, `z_threshold = 2.0`, `horizon_bars = 5`):**
  * Tập Train / Test: **2.170 / 930** bản ghi | Ngưỡng Spread P95 (Train): `0.0113%`.
  * Số tín hiệu cực trị $|Z| \ge 2.0$ trên tập Test: **67 tín hiệu** | Tỷ lệ hội tụ chung: **70.1%**.
  * Tách khung giờ nhiễu: Khớp lệnh liên tục **64.3%** so với khung nhiễu ATO/ATC/thanh khoản mỏng **71.7%**.

#### B. Dữ liệu Kiểm chứng Sandbox có Đầy đủ Độ sâu L2 (`data_sample/vn30_futures_10sessions.parquet` — 10 phiên, 2.400 bản ghi)
* **Thống kê mô tả:** `basis` Mean `1.2027` (Std `9.1426`, Min `-7.9300`, Max `29.3100`); `relative_spread` Mean `0.0162%` (Max `0.0799%`); `obi` Mean `0.0039` (Std `0.3035`, Min `-0.8133`, Max `0.8584`).
* **Kiểm chứng Ngoài mẫu (`70/30`):** Train / Test **1.680 / 720** | Ngưỡng Spread P95 (Train): `0.016%` | **86 tín hiệu** | Tỷ lệ hội tụ chung **45.3%** (Khớp liên tục **42.1%**, Nhiễu **70.0%**).

#### C. Bằng chứng Kết nối Thực tế NEO API & Cơ chế Phục hồi (Resilience Log)
* **Kiểm tra xác thực (`scripts/test_neo_connection.py`):** Gọi `POST https://external.vpbanks.com.vn/auth/token` thành công (**HTTP 200**), nhận JWT Bearer Token hợp lệ.
* **Xử lý giới hạn quyền/IP & Graceful Fallback:** Khi gọi endpoint thị trường `neoapi.vpbanks.com.vn/neo-api`, máy chủ trả mã `NEOINP000401` / `403` do tài khoản chưa kích hoạt quyền NeoAPI trên server; toàn bộ sự cố được ghi lại tự động trong `data/real/resilience_log.jsonl` và hệ thống chuyển mượt sang nguồn dữ liệu thị trường thật đã lưu (`3.100` bản ghi, 16 phiên) mà không làm gián đoạn giao diện người dùng.

*(Chèn ảnh chụp màn hình: kết quả `pytest` 37/37, terminal chạy `test_neo_connection.py`, và giao diện Dark/Light 4 Tab của Streamlit Dashboard tại đây)*

---

## 8. HẠN CHẾ VÀ SỬ DỤNG CÓ TRÁCH NHIỆM (LIMITATIONS & ETHICS)
* **Giới hạn nguồn dữ liệu:** Sổ lệnh công khai tại Việt Nam chỉ cung cấp tối đa **3 bước giá** (Level 1–3), chưa phản ánh toàn bộ độ sâu thị trường (*Full L3 order book*). Riêng dữ liệu lịch sử 1 phút từ nguồn bổ trợ SSI FastConnect không chứa khối lượng sổ lệnh L2 nên OBI mặc định bằng `0` và mô phỏng trượt giá dùng ước lượng bảo thủ theo Spread.
* **Hành vi khung giờ nhiễu:** Các phiên khớp lệnh định kỳ **ATO (08:45–09:15)** và **ATC (14:30–14:45)** có biến động phi tuyến do cơ chế khớp lệnh tập trung; tín hiệu $Z$-score ở các khung giờ này cần được diễn giải thận trọng hơn phiên khớp lệnh liên tục.
* **Ràng buộc an toàn & miễn trừ trách nhiệm:** Ứng dụng hoạt động **100% Read-only**, tuyệt đối không đặt/sửa/hủy lệnh giao dịch thật, không lưu mật khẩu hay token trong mã nguồn Git. Mọi chỉ số, cảnh báo *Market Regime* và mô phỏng trượt giá chỉ phục vụ mục đích nghiên cứu học thuật, **không phải khuyến nghị đầu tư tài chính**.

---

## 9. HƯỚNG PHÁT TRIỂN TIẾP THEO
* Mở rộng thu thập đồng thời các hợp đồng kỳ hạn xa (`VN30F2M`, `VN30F1Q`) qua `/stock/fuStockDetail?stockType=FUVN30` để phân tích cấu trúc kỳ hạn (*Futures Term Structure*).
* Tích hợp luồng WebSocket thời gian thực trực tiếp vào bộ đệm `data/live_cache/` để tính chỉ số tần suất cao dưới 1 giây và đồng bộ tự động vào giao diện Streamlit.
* Bổ sung kiểm định thống kê sai số dự báo độ lệch giá và đánh giá trượt giá thực nghiệm trên chuỗi tick L2 dài hơn từ VPBankS NEO API.

---

## 10. KẾT LUẬN
Đồ án đã giải quyết trọn vẹn bài toán đặt ra: xuất phát từ rủi ro phân kỳ Basis và chi phí trượt giá thực tế trên thị trường phái sinh VN30, xây dựng thành công hạ tầng dữ liệu lấy **VPBankS NEO API** làm cốt lõi (Read-only, tuân thủ giới hạn $\le 5\text{ RPS}$, quản lý vòng đời JWT 3 giờ, WebSocket reconnect và Graceful Fallback), kết hợp các mô hình định lượng có cơ sở học thuật vững chắc cùng bộ kiểm thử tự động `37/37` tests đạt chuẩn.

---

## PHỤ LỤC
1. **Từ điển dữ liệu chi tiết:** [`docs/data_dictionary.md`](../docs/data_dictionary.md)
2. **Sơ đồ kiến trúc hệ thống:** [`docs/architecture.md`](../docs/architecture.md)
3. **Hướng dẫn chạy & đóng gói bài nộp:** [`README.md`](../README.md) và [`scripts/package_submission.py`](../scripts/package_submission.py)
4. **Mã nguồn & Video demo:** `[Chèn link GitHub Repository và Video Demo tại đây]`
