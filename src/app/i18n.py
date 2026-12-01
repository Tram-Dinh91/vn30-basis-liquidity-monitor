"""
Từ điển song ngữ Anh – Việt (VI / EN) cho VN30 Basis & Liquidity Risk Monitor.
Dùng khóa chuẩn hóa để chuyển đổi ngôn ngữ tức thì mà không làm mất trạng thái bộ lọc.
"""
from typing import Dict

TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "vi": {
        "app_title": "VN30 Basis & Liquidity Risk Monitor",
        "app_subtitle": "Giám sát vi cấu trúc & rủi ro thanh khoản · Chỉ đọc (Read-only)",
        "updated_prefix": "Cập nhật",
        "sync_btn": "↻ Đồng bộ",
        "sync_help": "Đồng bộ phiên mới nhất từ NEO API / SSI FastConnect",
        "syncing_spinner": "Đang đồng bộ dữ liệu...",
        "sync_toast_default": "Đã đồng bộ dữ liệu mới nhất.",
        "theme_dark": "Tối",
        "theme_light": "Sáng",
        "ctrl_lang": "Ngôn ngữ",
        "ctrl_theme": "Giao diện",
        "session_morning": "Phiên sáng (09:00–11:30)",
        "session_afternoon": "Phiên chiều (13:00–14:45)",
        "session_closed": "Ngoài giờ",
        "source_sandbox": "SANDBOX · MÔ PHỎNG",
        "source_neo_live": "NEO API · LIVE",
        "source_neo_cached": "NEO API · CACHED",
        "source_ssi_fallback": "FALLBACK · SSI CACHED",
        "source_sandbox_fallback": "FALLBACK · SANDBOX",
        "notice_empty_real": "Thư mục <code>data/real/</code> đang trống — tự động dùng dữ liệu Sandbox mô phỏng để duy trì vận hành.",
        "notice_fallback_real": "<b>Graceful Fallback (Read-only):</b> NEO API chưa kết nối trực tiếp ({err}) — đang hiển thị dữ liệu thật gần nhất trong <code>data/real/</code>.",
        "notice_sandbox_on": "<b>Chế độ Sandbox:</b> Đang hiển thị 10 phiên mô phỏng kiểm thử offline (bật trong Cài đặt nâng cao).",
        "err_default_neo": "Ngoài giờ giao dịch hoặc IP chưa Whitelist",
        # Sidebar
        "sb_thresholds": "Ngưỡng Cảnh báo",
        "sb_z_thresh": "Ngưỡng Z-score (σ)",
        "sb_obi_thresh": "Ngưỡng Mất cân bằng OBI",
        "sb_window": "Cửa sổ Trượt (Quan sát)",
        "sb_spread_thresh": "Ngưỡng Sốc Spread (%)",
        "sb_advanced": "Cài đặt phụ / Sandbox",
        "settings_btn": "⚙️ Cài đặt",
        "settings_title": "Ngưỡng cảnh báo & Chế độ Sandbox",
        "active_thresholds_label": "Ngưỡng & Phiên đang chọn",
        "expand_chart_btn": "⤢ Phóng to",
        "expand_chart_title": "Biểu đồ Toàn màn hình · VN30F1M vs VN30 & Basis",
        "oos_window_title": "Tách riêng Khớp lệnh Liên tục vs ATO / ATC (Ngoài mẫu OOS)",
        "t4_card1_title": "1. Basis & Cost-of-Carry",
        "t4_card1_body": "Basis = F − S; giá trị hợp lý F* = S · [1 + (r − q) · DTE / 365]. Z-Basis chuẩn hóa trên cửa sổ trượt để phát hiện phân kỳ cực trị |Z| ≥ ngưỡng.",
        "t4_card2_title": "2. Relative Spread & OBI (3 bước giá)",
        "t4_card2_body": "Relative Spread (%) đo chi phí thanh khoản tại L1; OBI ∈ [−1, +1] tổng hợp khối lượng Bid/Ask 3 bước giá để nhận diện áp lực cung cầu ngắn hạn.",
        "t4_card3_title": "3. Giới hạn & Miễn trừ Trách nhiệm Học thuật",
        "t4_card3_body": "Sổ lệnh công khai giới hạn 3 bước giá (L1–L3), nến lịch sử 1m từ SSI không lưu L2, và khung ATO/ATC có nhiễu phi tuyến. Hệ thống 100% Read-Only phục vụ nghiên cứu học thuật, không phải khuyến nghị đầu tư.",
        "sb_sandbox_toggle": "Chế độ Sandbox (10 phiên mô phỏng)",
        "sb_sandbox_help": "Dùng để kiểm thử offline hoặc mô phỏng tình huống mất kết nối API.",
        "sb_sim_qty": "Quy mô mô phỏng mặc định (HĐ):",
        "sb_sandbox_note": "Chế độ Sandbox không sử dụng luồng dữ liệu thật từ NEO API / SSI.",
        "sb_infra_caption": "Nguồn: VPBankS NEO API (Read-only) · Đối chiếu: SSI FastConnect · Múi giờ: Asia/Ho_Chi_Minh (UTC+7)",
        # Filter bar
        "filter_range": "Phạm vi phiên giao dịch",
        "range_latest": "Phiên gần nhất",
        "range_last5": "5 phiên gần nhất",
        "range_all": "Tất cả phiên đã lưu",
        "range_date": "Chọn ngày cụ thể",
        "filter_date": "Ngày giao dịch (UTC+7)",
        "filter_active_sessions": "Phiên đang hiển thị",
        "filter_window": "Khung giờ nội ngày (UTC+7)",
        "win_full": "Toàn phiên",
        "win_morning": "09:00–11:30",
        "win_afternoon": "13:00–14:45",
        "empty_session_warn": "Không có dữ liệu cho bộ lọc đã chọn. Vui lòng chọn Toàn phiên hoặc bấm Đồng bộ.",
        # KPI Cards
        "kpi_basis_label": "Basis (F − S)",
        "kpi_basis_status": "Fair {fair:+.2f} · {dte}d",
        "kpi_z_label": "Z-Score Basis",
        "kpi_z_extreme": "Cực trị (|Z| ≥ {th:.1f})",
        "kpi_z_stretch": "Giãn nhẹ (1.5–2.0σ)",
        "kpi_z_normal": "Vùng cân bằng",
        "kpi_spread_label": "Relative Spread",
        "kpi_spread_shock": "Sốc thanh khoản",
        "kpi_spread_wide": "Spread hơi giãn",
        "kpi_spread_normal": "Thanh khoản ổn định",
        "kpi_obi_label": "OBI (3 bước giá)",
        "kpi_obi_buy_dom": "Mua áp đảo",
        "kpi_obi_sell_dom": "Bán áp đảo",
        "kpi_obi_buy_tilt": "Nghiêng lực Mua",
        "kpi_obi_sell_tilt": "Nghiêng lực Bán",
        "kpi_obi_balanced": "Sổ lệnh cân bằng",
        # Regime & Alerts
        "regime_kicker": "Chế độ Thị trường",
        "guidance_prefix": "Gợi ý",
        "risk_score_label": "Risk Score",
        "alerts_count_label": "Cảnh báo",
        "system_stable": "Hệ thống ổn định: Không phát hiện phân kỳ cực trị hoặc sốc thanh khoản.",
        "status_high": "RỦI RO CAO (HIGH RISK)",
        "status_caution": "CHÚ Ý THEO DÕI (CAUTION)",
        "status_normal": "BÌNH THƯỜNG (NORMAL)",
        # Tabs
        "tab1_title": "Giám sát Nội ngày & Mô phỏng Trượt giá",
        "tab2_title": "Kiểm chứng Ngoài mẫu & Thống kê",
        "tab3_title": "Đối chiếu NEO/SSI & Nhật ký Sự cố",
        "tab4_title": "Phương pháp, Giới hạn & Miễn trừ",
        # Tab 1 Panels & Charts
        "chart_main_header": "Diễn biến VN30F1M vs VN30 & Chuỗi Basis",
        "chart_main_meta": "{n:,} quan sát · Ngưỡng ±{th:.1f}σ · UTC+7",
        "subplot_price": "Diễn biến VN30F1M vs VN30 (UTC+7)",
        "subplot_basis": "Độ lệch Basis & Ngưỡng tham chiếu ±{th:.1f}σ",
        "yaxis_price": "Điểm chỉ số",
        "yaxis_basis": "Basis (pt)",
        "legend_extreme": "Cực trị |Z|≥ngưỡng",
        "orderbook_header": "Độ sâu Sổ lệnh 3 Bước giá",
        "orderbook_bid": "Dư Mua (Bid)",
        "orderbook_ask": "Dư Bán (Ask)",
        "orderbook_vol_unit": "HĐ",
        "orderbook_xaxis": "Khối lượng (HĐ)",
        "orderbook_col_lvl": "Mức",
        "orderbook_col_price": "Giá",
        "orderbook_col_vol": "KL",
        "orderbook_l2_na": "Nến 1m SSI không lưu KL L2",
        "sim_header": "Mô phỏng Trượt giá",
        "sim_readonly": "Read-only",
        "sim_side_buy": "MUA",
        "sim_side_sell": "BÁN",
        "sim_qty_unit": "HĐ",
        "sim_avg_fill": "Giá khớp TB ({side} · {qty} HĐ)",
        "sim_slippage_sub": "Trượt {pts:+.2f} pt ({pct:.3f}%)",
        "sim_cost_mid": "Chi phí vs Mid-price",
        "sim_coverage_sub": "{pct:.3f}% · Phủ {cov:.0f}% L1–L3",
        "expander_sim_alerts": "Bảng kịch bản trượt giá (10–100 HĐ) & Chi tiết cảnh báo",
        "col_qty": "Quy mô (HĐ)",
        "col_side": "Chiều lệnh",
        "col_ref_price": "Giá tham chiếu",
        "col_avg_fill": "Giá khớp TB dự kiến",
        "col_slip_pts": "Trượt giá (điểm)",
        "col_slip_pct": "Trượt giá (%)",
        "col_cost_mid": "Chi phí vs Mid (điểm)",
        "col_coverage": "Độ phủ 3 bước giá (%)",
        "col_note": "Ghi chú",
        # Tab 2
        "oos_train_test": "Tập Train / Test",
        "oos_split_delta": "Tách theo thời gian",
        "oos_p95": "Ngưỡng Spread P95 (Train)",
        "oos_p95_delta": "Test vượt ngưỡng: {n}",
        "oos_rev_rate": "Tỷ lệ Hội tụ OOS",
        "oos_rev_delta": "{n} tín hiệu |Z|≥{th:.1f}",
        "oos_clean_noisy": "Hội tụ Khớp liên tục / Nhiễu",
        "oos_clean_noisy_delta": "ATO/ATC tách riêng",
        "oos_reliability": "Độ tin cậy",
        "oos_not_enough": "Chưa đủ dữ liệu kiểm chứng ngoài mẫu.",
        "scatter_title": "Độ giãn Spread (%) vs Biên độ dao động giá",
        "scatter_xaxis": "Relative Bid-Ask Spread (%)",
        "scatter_yaxis": "|Δ Giá HĐTL| (điểm)",
        "regime_dist_title": "Phân bố Chế độ Thị trường (Toàn bộ phiên)",
        "regime_col_name": "Market Regime",
        "regime_col_count": "Số quan sát",
        "desc_stats_title": "Thống kê Mô tả Chuỗi Basis, Spread & OBI",
        "oos_window_expander": "Bảng phân tích nhiễu theo khung giờ giao dịch (OOS Test)",
        # Tab 3
        "t3_quality": "Trạng thái Chất lượng",
        "t3_missing": "Giá trị thiếu (NaN)",
        "t3_dup": "Bản ghi Trùng lặp",
        "t3_book_err": "Lỗi Sổ lệnh",
        "t3_disconnect": "API Disconnect / Fallback",
        "t3_yes": "Có",
        "t3_no": "Không",
        "t3_zero_l2_note": "Lưu ý L2: {z:,}/{tot:,} bản ghi không có khối lượng sổ lệnh L2 (đặc thù nến lịch sử OHLC 1m từ SSI FastConnect; mô phỏng trượt giá dùng ước lượng bảo thủ theo Spread).",
        "t3_cc_title": "Đối chiếu Chéo: VPBankS NEO API (Cốt lõi) vs SSI FastConnect (Bổ trợ)",
        "t3_cc_matched": "Số bản ghi khớp",
        "t3_cc_fut_diff": "Lệch giá HĐTL TB",
        "t3_cc_basis_diff": "Lệch Basis TB",
        "t3_cc_lag": "Độ trễ đồng bộ TB",
        "t3_cc_status": "Trạng thái đối chiếu",
        "t3_resilience_exp": "Nhật ký Sự cố Kết nối & Phục hồi NEO API (resilience_log.jsonl)",
        "t3_raw_exp": "Bảng dữ liệu nội ngày đã xử lý (50 bản ghi gần nhất · UTC+7)",
        "col_matched_vol": "KL Khớp",
        # Tab 4 & Footer
        "tab4_markdown": """
### 1. Kiến trúc Xử lý 5 Lớp (Read-only)
`Data Ingestion (NEO API / SSI) → Market Regime & Risk Scoring → Slippage Simulator (Read-only) → Out-of-sample Validation & Resilience Log → Dark/Light Terminal Flow`

### 2. Công thức Định lượng Cốt lõi
* **Basis & Cost-of-Carry:** $\\text{Basis}_t = F_t - S_t$, $F^* = S \\cdot [1 + (r - q) \\cdot \\frac{\\text{DTE}}{365}]$, $Z_{\\text{Basis}, t} = \\frac{\\text{Basis}_t - \\mu_w}{\\sigma_w}$.
* **Order Book Imbalance (3 bước giá):** $OBI_t = \\frac{\\sum_{i=1}^3 V_{\\text{Bid}, i} - \\sum_{i=1}^3 V_{\\text{Ask}, i}}{\\sum_{i=1}^3 V_{\\text{Bid}, i} + \\sum_{i=1}^3 V_{\\text{Ask}, i}} \\in [-1, 1]$.
* **Relative Spread:** $\\text{Spread}_t (\\%) = \\frac{\\text{Ask}_{1,t} - \\text{Bid}_{1,t}}{\\frac{1}{2}(\\text{Ask}_{1,t} + \\text{Bid}_{1,t})} \\times 100$.

### 3. Giới hạn Trung thực của Sản phẩm
* **Giới hạn nguồn dữ liệu:** VPBankS NEO API là trục kiến trúc cốt lõi (REST $\\le 5$ req/s + WebSocket, Read-only). Khi chưa cấp IP Whitelist trên máy cục bộ, hệ thống sử dụng dữ liệu thị trường thật từ SSI FastConnect v3 (nến 1 phút) làm nguồn bổ trợ hợp lệ; nến 1m không lưu độ sâu L2 nên khối lượng sổ lệnh bằng 0 và bộ mô phỏng trượt giá sử dụng ước lượng bảo thủ.
* **Khung giờ nhiễu:** Các phiên định kỳ ATO (08:45–09:15) và ATC (14:30–14:45) theo giờ `Asia/Ho_Chi_Minh` (UTC+7) có biến động vi cấu trúc phi tuyến, tín hiệu $Z$-score kém tin cậy hơn phiên khớp lệnh liên tục.

---
> **Tuyên bố Miễn trừ Trách nhiệm Học thuật:**  
> Công cụ phân tích học thuật, vận hành 100% ở chế độ **chỉ đọc (Read-only)**, không phải khuyến nghị đầu tư tài chính.
""",
        "footer_disclaimer": "<b>Lưu ý học thuật:</b> Công cụ phân tích học thuật, vận hành 100% ở chế độ <b>chỉ đọc (Read-only)</b>, không phải khuyến nghị đầu tư.",
        "footer_tz": "Múi giờ: Asia/Ho_Chi_Minh (UTC+7)",
    },
    "en": {
        "app_title": "VN30 Basis & Liquidity Risk Monitor",
        "app_subtitle": "Market Microstructure & Liquidity Risk Terminal · Read-only",
        "updated_prefix": "Updated",
        "sync_btn": "↻ Sync",
        "sync_help": "Sync latest sessions from NEO API / SSI FastConnect",
        "syncing_spinner": "Syncing market data...",
        "sync_toast_default": "Latest market data synchronized.",
        "theme_dark": "Dark",
        "theme_light": "Light",
        "ctrl_lang": "Language",
        "ctrl_theme": "Theme",
        "session_morning": "Morning Session (09:00–11:30)",
        "session_afternoon": "Afternoon Session (13:00–14:45)",
        "session_closed": "Off-Hours",
        "source_sandbox": "SANDBOX · SIMULATED",
        "source_neo_live": "NEO API · LIVE",
        "source_neo_cached": "NEO API · CACHED",
        "source_ssi_fallback": "FALLBACK · SSI CACHED",
        "source_sandbox_fallback": "FALLBACK · SANDBOX",
        "notice_empty_real": "<code>data/real/</code> is currently empty — automatically using simulated Sandbox data for continuity.",
        "notice_fallback_real": "<b>Graceful Fallback (Read-only):</b> NEO API is not directly connected ({err}) — displaying latest cached real market data from <code>data/real/</code>.",
        "notice_sandbox_on": "<b>Sandbox Mode:</b> Displaying 10 simulated offline test sessions (configured in Advanced Settings).",
        "err_default_neo": "Outside trading hours or IP not whitelisted",
        # Sidebar
        "sb_thresholds": "Alert Thresholds",
        "sb_z_thresh": "Z-score Threshold (σ)",
        "sb_obi_thresh": "OBI Imbalance Threshold",
        "sb_window": "Rolling Window (Bars)",
        "sb_spread_thresh": "Spread Shock Threshold (%)",
        "sb_advanced": "Settings / Sandbox",
        "settings_btn": "⚙️ Settings",
        "settings_title": "Alert Thresholds & Sandbox Mode",
        "active_thresholds_label": "Active Filters & Thresholds",
        "expand_chart_btn": "⤢ Expand",
        "expand_chart_title": "Full Chart View · VN30F1M vs VN30 & Basis",
        "oos_window_title": "Continuous Trading vs ATO / ATC Breakdown (OOS)",
        "t4_card1_title": "1. Basis & Cost-of-Carry",
        "t4_card1_body": "Basis = F − S; theoretical fair value F* = S · [1 + (r − q) · DTE / 365]. Rolling Z-Basis flags extreme divergence |Z| ≥ threshold.",
        "t4_card2_title": "2. Relative Spread & 3-Level OBI",
        "t4_card2_body": "Relative Spread (%) measures implicit L1 execution cost; OBI ∈ [−1, +1] aggregates 3-level Bid/Ask depth to detect short-term order pressure.",
        "t4_card3_title": "3. Data Limits & Academic Disclaimer",
        "t4_card3_body": "Public feed is capped at 3 price levels (L1–L3), 1m SSI historical candles lack L2 depth, and ATO/ATC auctions show non-linear jumps. 100% Read-Only academic tool, not investment advice.",
        "sb_sandbox_toggle": "Sandbox Mode (10 simulated sessions)",
        "sb_sandbox_help": "Use for offline testing or simulating API disconnection.",
        "sb_sim_qty": "Default Simulation Size (Contracts):",
        "sb_sandbox_note": "Sandbox mode does not pull live streams from NEO API / SSI.",
        "sb_infra_caption": "Primary: VPBankS NEO API (Read-only) · Cross-check: SSI FastConnect · Timezone: Asia/Ho_Chi_Minh (UTC+7)",
        # Filter bar
        "filter_range": "Session Range",
        "range_latest": "Latest Session",
        "range_last5": "Last 5 Sessions",
        "range_all": "All Saved Sessions",
        "range_date": "Specific Date",
        "filter_date": "Trading Date (UTC+7)",
        "filter_active_sessions": "Active Session(s)",
        "filter_window": "Intraday Window (UTC+7)",
        "win_full": "Full Session",
        "win_morning": "09:00–11:30",
        "win_afternoon": "13:00–14:45",
        "empty_session_warn": "No data available for the selected filter. Please switch to Full Session or click Sync.",
        # KPI Cards
        "kpi_basis_label": "Basis (F − S)",
        "kpi_basis_status": "Fair {fair:+.2f} · {dte}d",
        "kpi_z_label": "Basis Z-Score",
        "kpi_z_extreme": "Extreme (|Z| ≥ {th:.1f})",
        "kpi_z_stretch": "Stretched (1.5–2.0σ)",
        "kpi_z_normal": "Balanced Zone",
        "kpi_spread_label": "Relative Spread",
        "kpi_spread_shock": "Liquidity Shock",
        "kpi_spread_wide": "Slightly Wide",
        "kpi_spread_normal": "Stable Liquidity",
        "kpi_obi_label": "OBI (3-Level Book)",
        "kpi_obi_buy_dom": "Bid Dominant",
        "kpi_obi_sell_dom": "Ask Dominant",
        "kpi_obi_buy_tilt": "Bid Pressure",
        "kpi_obi_sell_tilt": "Ask Pressure",
        "kpi_obi_balanced": "Balanced Book",
        # Regime & Alerts
        "regime_kicker": "Market Regime",
        "guidance_prefix": "Guidance",
        "risk_score_label": "Risk Score",
        "alerts_count_label": "Alerts",
        "system_stable": "System stable: No extreme basis divergence or liquidity shock detected.",
        "status_high": "HIGH RISK",
        "status_caution": "CAUTION",
        "status_normal": "NORMAL",
        # Tabs
        "tab1_title": "Intraday Monitor & Slippage Simulator",
        "tab2_title": "Out-of-Sample Validation & Stats",
        "tab3_title": "NEO/SSI Cross-Check & Resilience Log",
        "tab4_title": "Methodology, Limits & Disclaimer",
        # Tab 1 Panels & Charts
        "chart_main_header": "VN30F1M vs VN30 & Basis Dynamics",
        "chart_main_meta": "{n:,} obs · Threshold ±{th:.1f}σ · UTC+7",
        "subplot_price": "VN30F1M Futures vs VN30 Spot Index (UTC+7)",
        "subplot_basis": "Basis Spread & Reference Band ±{th:.1f}σ",
        "yaxis_price": "Index Points",
        "yaxis_basis": "Basis (pt)",
        "legend_extreme": "Extreme |Z|≥threshold",
        "orderbook_header": "3-Level Order Book Depth",
        "orderbook_bid": "Bid Depth",
        "orderbook_ask": "Ask Depth",
        "orderbook_vol_unit": "cts",
        "orderbook_xaxis": "Volume (Contracts)",
        "orderbook_col_lvl": "Lvl",
        "orderbook_col_price": "Price",
        "orderbook_col_vol": "Vol",
        "orderbook_l2_na": "SSI 1m OHLC lacks L2 volume",
        "sim_header": "Slippage Simulator",
        "sim_readonly": "Read-only",
        "sim_side_buy": "BUY",
        "sim_side_sell": "SELL",
        "sim_qty_unit": "cts",
        "sim_avg_fill": "Est. Avg Fill ({side} · {qty} cts)",
        "sim_slippage_sub": "Slippage {pts:+.2f} pt ({pct:.3f}%)",
        "sim_cost_mid": "Cost vs Mid-price",
        "sim_coverage_sub": "{pct:.3f}% · {cov:.0f}% L1–L3 Depth",
        "expander_sim_alerts": "Slippage Scenarios (10–100 Contracts) & Detailed Risk Alerts",
        "col_qty": "Size (Contracts)",
        "col_side": "Side",
        "col_ref_price": "Reference Price",
        "col_avg_fill": "Est. Avg Fill",
        "col_slip_pts": "Slippage (pt)",
        "col_slip_pct": "Slippage (%)",
        "col_cost_mid": "Cost vs Mid (pt)",
        "col_coverage": "L1–L3 Coverage (%)",
        "col_note": "Note",
        # Tab 2
        "oos_train_test": "Train / Test Split",
        "oos_split_delta": "Chronological split",
        "oos_p95": "Spread P95 Threshold (Train)",
        "oos_p95_delta": "Test breaches: {n}",
        "oos_rev_rate": "OOS Reversion Rate",
        "oos_rev_delta": "{n} signals |Z|≥{th:.1f}",
        "oos_clean_noisy": "Continuous / Noisy Reversion",
        "oos_clean_noisy_delta": "ATO/ATC separated",
        "oos_reliability": "Reliability",
        "oos_not_enough": "Insufficient data for out-of-sample validation.",
        "scatter_title": "Relative Spread (%) vs Absolute Price Move",
        "scatter_xaxis": "Relative Bid-Ask Spread (%)",
        "scatter_yaxis": "|Δ Futures Price| (pt)",
        "regime_dist_title": "Market Regime Distribution (All Sessions)",
        "regime_col_name": "Market Regime",
        "regime_col_count": "Observations",
        "desc_stats_title": "Descriptive Statistics: Basis, Spread & OBI",
        "oos_window_expander": "Intraday Window Noise Breakdown (OOS Test)",
        # Tab 3
        "t3_quality": "Data Quality Status",
        "t3_missing": "Missing Values (NaN)",
        "t3_dup": "Duplicate Timestamps",
        "t3_book_err": "Order Book Errors",
        "t3_disconnect": "API Disconnect / Fallback",
        "t3_yes": "Yes",
        "t3_no": "No",
        "t3_zero_l2_note": "L2 Note: {z:,}/{tot:,} records lack L2 depth volumes (typical for 1m historical OHLC candles from SSI FastConnect; slippage simulator uses conservative spread-based estimates).",
        "t3_cc_title": "Cross-Check: VPBankS NEO API (Primary) vs SSI FastConnect (Secondary)",
        "t3_cc_matched": "Matched Records",
        "t3_cc_fut_diff": "Mean |Δ Futures|",
        "t3_cc_basis_diff": "Mean |Δ Basis|",
        "t3_cc_lag": "Mean Sync Lag",
        "t3_cc_status": "Cross-check Status",
        "t3_resilience_exp": "NEO API Connection & Recovery Log (resilience_log.jsonl)",
        "t3_raw_exp": "Processed Intraday Data Table (Latest 50 records · UTC+7)",
        "col_matched_vol": "Matched Vol",
        # Tab 4 & Footer
        "tab4_markdown": """
### 1. 5-Layer Processing Pipeline (Read-only)
`Data Ingestion (NEO API / SSI) → Market Regime & Risk Scoring → Slippage Simulator (Read-only) → Out-of-sample Validation & Resilience Log → Dark/Light Terminal Flow`

### 2. Core Quantitative Formulas
* **Basis & Cost-of-Carry:** $\\text{Basis}_t = F_t - S_t$, $F^* = S \\cdot [1 + (r - q) \\cdot \\frac{\\text{DTE}}{365}]$, $Z_{\\text{Basis}, t} = \\frac{\\text{Basis}_t - \\mu_w}{\\sigma_w}$.
* **Order Book Imbalance (3 Levels):** $OBI_t = \\frac{\\sum_{i=1}^3 V_{\\text{Bid}, i} - \\sum_{i=1}^3 V_{\\text{Ask}, i}}{\\sum_{i=1}^3 V_{\\text{Bid}, i} + \\sum_{i=1}^3 V_{\\text{Ask}, i}} \\in [-1, 1]$.
* **Relative Spread:** $\\text{Spread}_t (\\%) = \\frac{\\text{Ask}_{1,t} - \\text{Bid}_{1,t}}{\\frac{1}{2}(\\text{Ask}_{1,t} + \\text{Bid}_{1,t})} \\times 100$.

### 3. Honest Product Limitations
* **Data source scope:** VPBankS NEO API is the core architecture (REST $\\le 5$ req/s + WebSocket, Read-only). Without local IP whitelisting, the system uses real market 1-minute candles from SSI FastConnect v3 as a fallback; 1m OHLC lacks L2 book depth so depth volume defaults to 0 and slippage simulation falls back to conservative spread-based estimates.
* **Noisy auction windows:** Periodic call auctions ATO (08:45–09:15) and ATC (14:30–14:45) in `Asia/Ho_Chi_Minh` (UTC+7) exhibit non-linear microstructure jumps, making $Z$-score signals less reliable than continuous trading.

---
> **Academic Disclaimer:**  
> Academic analytical tool operating 100% in **Read-only** mode, not financial or investment advice.
""",
        "footer_disclaimer": "<b>Academic Disclaimer:</b> Academic analytical tool operating 100% in <b>Read-only</b> mode, not investment advice.",
        "footer_tz": "Timezone: Asia/Ho_Chi_Minh (UTC+7)",
    },
}

REGIME_EN: Dict[str, Dict[str, str]] = {
    "BASIS_EXTREME_ILLIQUID": {
        "label": "Extreme Basis Divergence + Liquidity Squeeze",
        "description": "Basis Z-score exceeds ±2σ while Bid-Ask Spread widens abnormally.",
        "guidance": "Avoid large aggressive positions; prefer limit orders (LO) over market orders.",
    },
    "LIQUIDITY_STRESS": {
        "label": "Liquidity Contraction / Wide Spread",
        "description": "Relative Spread exceeds historical shock threshold (95th percentile), elevating slippage risk.",
        "guidance": "Split hypothetical order size and inspect 3-level order book depth carefully.",
    },
    "BASIS_EXTREME": {
        "label": "Extreme Basis Divergence (±2σ)",
        "description": "Futures–Spot spread sits outside ±2σ historical band, raising mean-reversion volatility.",
        "guidance": "Monitor basis convergence pressure and VN30 underlying index moves.",
    },
    "ORDERBOOK_IMBALANCE_PRESSURE": {
        "label": "Severe Order Book Imbalance",
        "description": "3-level Order Book Imbalance |OBI| reached extreme threshold.",
        "guidance": "Short-term supply/demand is heavily skewed; watch for rapid price jumps.",
    },
    "BASIS_STRETCH": {
        "label": "Mild Basis Stretch (Watchlist)",
        "description": "Basis deviation is within 1.5σ–2.0σ; not extreme yet but warrants monitoring.",
        "guidance": "Track spread expansion speed and OBI shifts.",
    },
    "BALANCED_NORMAL": {
        "label": "Balanced Normal Regime",
        "description": "Basis, Spread, and OBI remain within normal historical distributions.",
        "guidance": "Stable microstructure conditions for pricing and standard hedging analysis.",
    },
}


def t(key: str, lang: str = "vi", **kwargs) -> str:
    """Tra cứu chuỗi song ngữ theo ngôn ngữ hiện tại và định dạng tham số (nếu có)."""
    bucket = TRANSLATIONS.get(lang, TRANSLATIONS["vi"])
    text = bucket.get(key, TRANSLATIONS["vi"].get(key, key))
    return text.format(**kwargs) if kwargs else text


def translate_regime(risk_eval: dict, lang: str = "vi") -> dict:
    """Trả về nhãn/mô tả/gợi ý của Market Regime theo ngôn ngữ đang chọn."""
    code = risk_eval.get("regime_code", "BALANCED_NORMAL")
    if lang == "en" and code in REGIME_EN:
        info = REGIME_EN[code]
        return {
            "label": info["label"],
            "description": info["description"],
            "guidance": info["guidance"],
        }
    return {
        "label": str(risk_eval.get("regime_label", risk_eval.get("status", ""))),
        "description": str(risk_eval.get("regime_description", "")),
        "guidance": str(risk_eval.get("action_guidance", "")),
    }


def translate_alert(alert: dict, lang: str = "vi") -> str:
    """Dịch thông điệp cảnh báo sang tiếng Anh khi người dùng chọn EN."""
    if lang != "en":
        return str(alert.get("message", ""))
    atype = alert.get("type", "")
    msg = str(alert.get("message", ""))
    if atype == "BASIS_DIVERGENCE":
        return "Extreme basis divergence detected (|Z-score| ≥ threshold). High convergence volatility risk."
    if atype == "BASIS_STRETCH":
        return "Basis is drifting outside the normal mean equilibrium band."
    if atype == "LIQUIDITY_SHOCK":
        return "Slippage warning: Relative Bid-Ask Spread widened beyond liquidity shock threshold."
    if atype == "ORDERBOOK_IMBALANCE":
        return "High-level 3-tier order book imbalance detected."
    return msg
