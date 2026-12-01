# VN30 Futures Basis & Liquidity Risk Monitor
### Hệ thống Giám sát Độ lệch Phái sinh – Cơ sở & Rủi ro Thanh khoản Hợp đồng Tương lai VN30

**Đồ án Cá nhân Cuối kỳ**  
**Học phần:** Gói phần mềm ứng dụng cho tài chính 1 (`261BFF401101`, `261BFF401102`)  
**Trường:** Đại học Kinh tế – Luật, Đại học Quốc gia TP.HCM (Khoa Tài chính – Ngân hàng)  
**Hạ tầng dữ liệu:** VPBankS NEO API (Read-Only) & SSI FastConnect v3 (Thị trường thật + Đối chiếu chéo)

---

## 1. Giới thiệu Tổng quan
Dự án giải quyết 3 bài toán vi cấu trúc thị trường phái sinh VN30:
1. **Phân kỳ Basis cực trị:** Nhận diện các giai đoạn thị trường hưng phấn hoặc hoảng loạn quá đà ($|Z_{\text{Basis}}| \ge 2.0$) và đối chiếu với *Fair Basis* theo mô hình *Cost-of-Carry*.
2. **Rủi ro Thanh khoản & Trượt giá (Slippage):** Theo dõi độ giãn nở của chênh lệch Mua – Bán tương đối (*Relative Bid-Ask Spread*) và mô phỏng khớp lệnh giả định qua 3 bước giá.
3. **Mất cân bằng Sổ lệnh (Order Book Imbalance - OBI):** Khai thác 3 bước giá mua – bán (`L1–L3`) để đo áp lực cung cầu ngắn hạn.

> ⚠️ **Tuân thủ quy định an toàn:** Sản phẩm vận hành **100% ở chế độ Read-Only / Monitoring / Risk Alert**, tuyệt đối không phát sinh lệnh giao dịch tiền thật.

---

## 2. Kiến trúc Thư mục Dự án

```text
vn30-basis-liquidity-monitor/
├── README.md                        # Hướng dẫn cài đặt, cấu hình, chạy & giới hạn
├── requirements.txt                 # Thư viện Python cần thiết
├── .env.example                     # Mẫu cấu hình biến môi trường (không chứa bí mật)
├── .gitignore                       # Bỏ qua .env, token, cache
├── .streamlit/config.toml           # Cấu hình giao diện Streamlit
├── data/real/                       # Dữ liệu thị trường thật (16 phiên SSI + Resilience Log)
├── data_sample/                     # Dữ liệu Sandbox kiểm chứng 10 phiên (đầy đủ L2)
├── docs/
│   ├── architecture.md              # Sơ đồ kiến trúc phân tầng
│   └── data_dictionary.md           # Từ điển dữ liệu chuẩn hóa
├── report/
│   └── BAO_CAO_CUOI_KY_TEMPLATE.md  # Báo cáo cuối kỳ hoàn chỉnh 10 phần
├── scripts/
│   ├── test_neo_connection.py       # Kiểm tra xác thực JWT & quote NEO API
│   ├── collect_live_data.py         # Thu thập & làm sạch tick live NEO API
│   ├── fetch_real_data_ssi.py       # Kéo chuỗi nến 1 phút thật từ SSI FastConnect v3
│   ├── test_ssi_connection.py       # Kiểm tra kết nối SSI FastConnect
│   ├── diagnose_sessions.py         # Thống kê số dòng theo ngày/giờ trong data/real/
│   └── package_submission.py        # Đóng gói mã nguồn sạch (.zip) loại bỏ .env
├── src/
│   ├── config.py                    # Đọc cấu hình môi trường an toàn
│   ├── neo_api/                     # Client REST (JWT, <=5 RPS, 401/403) & WebSocket
│   ├── data/                        # Storage ưu tiên nguồn, Cross-Check, SSI, Generator
│   ├── finance/                     # Basis, Z-Score, Cost-of-Carry, Spread, OBI, Slippage
│   ├── analytics/                   # Market Regime, Risk Score (0-100), OOS Validation
│   └── app/                         # Streamlit Dual-Theme (Dark/Light), Song ngữ (VI/EN)
└── tests/                           # Bộ kiểm thử tự động pytest (37/37 PASSED)
    ├── test_basis.py
    ├── test_liquidity.py
    ├── test_orderbook.py
    ├── test_risk.py
    ├── test_metrics_oos.py
    ├── test_storage.py
    └── test_neo_and_crosscheck.py
```

---

## 3. Hướng dẫn Cài đặt & Khởi chạy

### Bước 1: Di chuyển vào thư mục dự án
```powershell
cd "C:\Users\LENOVO\Downloads\gói 2 - giữa kì\vn30-basis-liquidity-monitor"
```

### Bước 2: Cài đặt Thư viện
```powershell
pip install -r requirements.txt
```

### Bước 3: Cấu hình Biến môi trường (Tuỳ chọn khi chạy kết nối API trực tiếp)
1. Sao chép tệp mẫu `.env.example` thành `.env`:
   ```powershell
   copy .env.example .env
   ```
2. Điền thông tin xác thực:
   - **VPBankS NEO API:** `NEO_ACCOUNT_NO`, `NEO_PASSWORD` (xác thực qua `POST https://external.vpbanks.com.vn/auth/token`, không dùng Client ID/Secret).
   - **SSI FastConnect v3:** `SSI_CONSUMER_ID`, `SSI_CONSUMER_SECRET`.

### Bước 4: Chạy Kiểm thử Tự động (Unit Tests)
```powershell
python -m pytest tests -v
```
*(Toàn bộ **37/37 test cases** chạy offline an toàn, không phụ thuộc kết nối mạng).*

### Bước 5: Khởi chạy Bảng điều khiển Streamlit
```powershell
python -m streamlit run src/app/main.py
```
*Truy cập bảng điều khiển trên trình duyệt tại: `http://localhost:8501`*

---

## 4. Dữ liệu Thật, Graceful Fallback & Chế độ Kiểm chứng (24/7)
Hệ thống hoạt động mượt mà 24/7 kể cả ngoài giờ giao dịch hoặc khi máy chưa được VPBankS cấp quyền NeoAPI / IP Whitelist:
- **Dữ liệu Thị trường Thật (`data/real/vn30_real_sessions.parquet`):** **3.100 bản ghi** nến 1 phút qua **16 phiên giao dịch liên tiếp** (`2026-11-09` → `2026-12-01`, gồm `1.871` dòng phiên sáng và `1.229` dòng phiên chiều, múi giờ `Asia/Ho_Chi_Minh`, `UTC+7`).
- **Dữ liệu Sandbox Đầy đủ Độ sâu L2 (`data_sample/vn30_futures_10sessions.parquet`):** **2.400 bản ghi** qua **10 phiên** đầy đủ 3 bước giá Mua/Bán (`bid_price_1..3`, `ask_price_1..3`, `bid_vol_1..3`, `ask_vol_1..3`) để kiểm chứng bộ tính `OBI`, `Micro-price` và mô phỏng trượt giá L2 walk.
- **Giao diện Dual-Theme & Song ngữ:** Hỗ trợ chuyển đổi tức thì giữa **Dark / Light** và **VI / EN**, phóng to biểu đồ toàn màn hình, điều chỉnh ngưỡng tham số trong Popover Cài đặt.
- Chi tiết xem tại [docs/data_dictionary.md](docs/data_dictionary.md).

---

## 5. Giới hạn Đã biết (Known Limitations)
1. **Độ sâu sổ lệnh giới hạn 3 bước giá:** Dữ liệu sổ lệnh công khai tại Việt Nam chỉ cung cấp 3 mức giá tốt nhất (`L1–L3`). Riêng dữ liệu lịch sử 1 phút từ SSI FastConnect không chứa khối lượng sổ lệnh L2 nên `OBI = 0` và bộ mô phỏng trượt giá sử dụng ước lượng bảo thủ theo Spread.
2. **Ràng buộc kích hoạt NeoAPI & IP Whitelist:** Cổng `external.vpbanks.com.vn/auth/token` cấp JWT thành công (HTTP 200), nhưng cổng dữ liệu `neoapi.vpbanks.com.vn` yêu cầu tài khoản được gán quyền NeoAPI và khớp IP Whitelist (`NEOINP000401` / `403`); hệ thống tự động ghi nhận vào `data/real/resilience_log.jsonl` và chuyển mượt sang dữ liệu thật đã lưu.
3. **Khung giờ nhiễu ATO/ATC & Hiệu ứng DTE:** Giai đoạn khớp lệnh định kỳ mở/đóng cửa có nhiễu phi tuyến và tuần đáo hạn (thứ Năm tuần thứ 3) Basis hội tụ về 0.
4. **Phạm vi Read-Only:** Chỉ giám sát, phân tích và mô phỏng chi phí thực thi, không đặt lệnh giao dịch thật.

---

## 6. Tuyên bố Miễn trừ Trách nhiệm
Toàn bộ mã nguồn, dữ liệu và tín hiệu trong đồ án này phục vụ mục đích nghiên cứu học thuật trong khuôn khổ môn học tại Trường ĐH Kinh tế – Luật. Mọi thông tin không cấu thành lời khuyên đầu tư tài chính.
