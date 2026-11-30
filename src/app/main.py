"""
HỆ THỐNG GIÁM SÁT ĐỘ LỆCH PHÁI SINH – CƠ SỞ & RỦI RO THANH KHOẢN HỢP ĐỒNG TƯƠNG LAI VN30
(VN30 Futures Basis & Liquidity Risk Monitor)
Đồ án cuối kỳ môn: Gói phần mềm ứng dụng cho tài chính 1
Hạ tầng cốt lõi: VPBankS NEO API (Read-only) | Bổ trợ đối chiếu: SSI FastConnect
"""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st
import pandas as pd
from datetime import datetime, time as dt_time
import pytz

from src.config import (
    TIMEZONE,
    DEFAULT_FUTURE_SYMBOL,
    DEFAULT_UNDERLYING_SYMBOL,
    Z_SCORE_THRESHOLD,
    OBI_EXTREME_THRESHOLD,
    LOOKBACK_WINDOW_DAYS,
)
from src.data.storage import (
    load_market_data_with_audit,
    get_real_data_fingerprint,
    sync_latest_sessions,
    load_real_sessions_by_source,
    load_resilience_events,
)
from src.data.cross_check import cross_check_sources
from src.neo_api.client import NeoAPIClient, parse_neo_quotes_to_tick
from src.finance.basis import (
    calculate_basis_series,
    calculate_z_score,
    get_expiry_date,
    calculate_dte,
    calculate_fair_basis,
)
from src.finance.liquidity import calculate_relative_spread, simulate_slippage_scenarios
from src.finance.orderbook import calculate_obi, simulate_order_execution
from src.analytics.risk_engine import evaluate_system_risk, classify_regime_series
from src.analytics.metrics import (
    calculate_descriptive_stats,
    classify_intraday_window,
    evaluate_out_of_sample_signals,
)
from src.app.components import (
    get_market_session_status,
    get_primary_source_badge,
    render_regime_banner,
    render_kpi_cards,
    render_basis_chart,
    render_orderbook_ladder,
    render_scatter_liquidity,
    render_risk_alert_panel,
)

# 1. Cấu hình Trang Streamlit
st.set_page_config(
    page_title="VN30 Basis & Liquidity Monitor",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

vn_tz = pytz.timezone(TIMEZONE)
now_vn = datetime.now(vn_tz)


@st.cache_data(ttl=60, show_spinner=False)
def load_cached_market_data(source_mode: str, fingerprint: tuple, api_disconnects: int = 0):
    """Đọc dữ liệu có cache-busting dựa trên chữ ký file thực tế trong data/real/."""
    return load_market_data_with_audit(
        source=source_mode,
        api_disconnects=api_disconnects,
    )


# Tự động đồng bộ phiên mới nhất 1 lần khi mở phiên làm việc Web
if "auto_synced" not in st.session_state:
    st.session_state["sync_info"] = sync_latest_sessions(force=False)
    st.session_state["auto_synced"] = True

# 2. Sidebar - Bộ lọc & Tham số Phân tích (Gọn, chuẩn FinTech Terminal)
st.sidebar.title("🎛️ Bộ Điều Khiển Terminal")
st.sidebar.markdown("---")

st.sidebar.markdown("### 📅 Chế độ Xem Phiên")
session_view_mode = st.sidebar.selectbox(
    "Phạm vi phiên:",
    ["Phiên gần nhất", "5 phiên gần nhất", "Tất cả phiên đã lưu", "Chọn ngày cụ thể"],
    index=0,
)

st.sidebar.markdown("### ⚙️ Tham số Phân tích")
z_thresh = st.sidebar.slider("Ngưỡng Z-score Cực trị (σ)", 1.5, 3.0, Z_SCORE_THRESHOLD, 0.1)
obi_thresh = st.sidebar.slider("Ngưỡng Mất cân bằng OBI", 0.4, 0.8, OBI_EXTREME_THRESHOLD, 0.05)
window_size = st.sidebar.slider("Cửa sổ Trượt (Quan sát)", 10, 60, LOOKBACK_WINDOW_DAYS, 5)
spread_shock_thresh = st.sidebar.slider("Ngưỡng Sốc Spread (%)", 0.03, 0.20, 0.08, 0.01)
default_sim_qty = st.sidebar.select_slider(
    "Quy mô lệnh mô phỏng trượt giá (HĐ):",
    options=[10, 20, 30, 50, 75, 100],
    value=20,
)

st.sidebar.markdown("---")
st.sidebar.info(
    "📌 **Hạ tầng dữ liệu:**\n"
    "- **Cốt lõi:** VPBankS NEO API (Read-only)\n"
    "- **Bổ trợ:** SSI FastConnect v3\n"
    "- **Múi giờ:** Asia/Ho_Chi_Minh (UTC+7)"
)

with st.sidebar.expander("⚙️ Cài đặt nâng cao / Sandbox"):
    sandbox_mode = st.toggle(
        "Chế độ Sandbox (Dữ liệu mô phỏng 10 phiên)",
        value=False,
        help="Chỉ dùng để kiểm thử offline hoặc mô phỏng tình huống mất kết nối API.",
    )
    st.caption("Chỉ dùng để kiểm thử offline hoặc mô phỏng tình huống mất kết nối API.")

# 3. Chặng 1: Kiểm tra trạng thái NEO API & Tải dữ liệu (Smart Auto-Fallback)
neo_client = NeoAPIClient()
neo_live_df = pd.DataFrame()
is_live_connected = False
if not sandbox_mode:
    try:
        fut_q = neo_client.get_market_quote(DEFAULT_FUTURE_SYMBOL)
        idx_q = neo_client.get_index_quote(DEFAULT_UNDERLYING_SYMBOL)
        tick = parse_neo_quotes_to_tick(fut_q, idx_q, DEFAULT_FUTURE_SYMBOL, DEFAULT_UNDERLYING_SYMBOL)
        if tick:
            neo_live_df = pd.DataFrame([tick])
            is_live_connected = True
    except Exception:
        is_live_connected = False

neo_health = neo_client.get_status()
source_type = "sample" if sandbox_mode else "real"
fingerprint = get_real_data_fingerprint()
raw_df, is_real_data, resilience_log = load_cached_market_data(
    source_mode=source_type,
    fingerprint=fingerprint,
    api_disconnects=neo_health["disconnect_count"],
)
neo_saved_df, ssi_saved_df = load_real_sessions_by_source() if is_real_data else (pd.DataFrame(), pd.DataFrame())
has_neo_saved = not neo_saved_df.empty

# Tính toán chỉ số trên toàn bộ chuỗi (phục vụ OOS validation & thống kê đa phiên)
full_df = raw_df.copy()
full_df["basis"] = calculate_basis_series(full_df, "futures_price", "underlying_price")
full_df["z_basis"] = calculate_z_score(full_df["basis"], window=window_size)
full_df["relative_spread"] = [
    calculate_relative_spread(b, a) for b, a in zip(full_df["bid_price_1"], full_df["ask_price_1"])
]
full_df["obi"] = [
    calculate_obi([b1, b2, b3], [a1, a2, a3])
    for b1, b2, b3, a1, a2, a3 in zip(
        full_df["bid_vol_1"], full_df["bid_vol_2"], full_df["bid_vol_3"],
        full_df["ask_vol_1"], full_df["ask_vol_2"], full_df["ask_vol_3"],
    )
]
full_df["market_regime"] = classify_regime_series(
    full_df,
    z_threshold=z_thresh,
    spread_threshold=spread_shock_thresh,
    obi_threshold=obi_thresh,
)
full_df["intraday_window"] = classify_intraday_window(full_df["timestamp"])

# Chuẩn hóa cột thời gian UTC+7 để lọc Sáng / Chiều chính xác
ts_vn = pd.to_datetime(full_df["timestamp_vn"] if "timestamp_vn" in full_df.columns else full_df["timestamp"])
if ts_vn.dt.tz is None:
    ts_vn = ts_vn.dt.tz_localize(TIMEZONE)
else:
    ts_vn = ts_vn.dt.tz_convert(TIMEZONE)
full_df["_ts_vn"] = ts_vn

# Lọc phạm vi phiên
available_dates = sorted(full_df["session_date"].unique(), reverse=True)
if session_view_mode == "Phiên gần nhất":
    selected_dates = available_dates[:1]
elif session_view_mode == "5 phiên gần nhất":
    selected_dates = available_dates[:5]
elif session_view_mode == "Chọn ngày cụ thể":
    chosen_date = st.sidebar.selectbox("Chọn ngày giao dịch:", available_dates, index=0)
    selected_dates = [chosen_date]
else:
    selected_dates = available_dates

df_range = full_df[full_df["session_date"].isin(selected_dates)].copy()

# ==================== CHẶNG 1: TOP STATUS BAR (FINTECH TERMINAL HEADER) ====================
latest_global_ts = full_df["_ts_vn"].max() if not full_df.empty else None
market_status = get_market_session_status(latest_ts=latest_global_ts, is_live_connected=is_live_connected)
source_badge = get_primary_source_badge(
    sandbox_mode=sandbox_mode,
    is_live_connected=is_live_connected,
    has_neo_saved=has_neo_saved,
    is_real_data=is_real_data,
)
source_badge_text = source_badge["text"]
source_badge_bg = source_badge["bg"]
source_badge_fg = source_badge["fg"]

h_col1, h_col2, h_col3, h_col4 = st.columns([4, 2, 2, 1])
with h_col1:
    st.markdown("### 🛡️ VN30 Basis & Liquidity Risk Monitor")
    st.caption("Công cụ giám sát vi cấu trúc & rủi ro thanh khoản VN30F1M cho nghiên cứu định lượng (100% Read-only)")
with h_col2:
    st.markdown(
        f"""<div style="margin-top: 8px; padding: 6px 10px; border-radius: 6px;
        background-color: rgba(148,163,184,0.12); border: 1px solid {market_status['color']};
        color: {market_status['color']}; font-weight: 600; font-size: 0.85rem; text-align: center;">
        {market_status['label']}</div>""",
        unsafe_allow_html=True,
    )
with h_col3:
    st.markdown(
        f"""<div style="margin-top: 8px; padding: 6px 10px; border-radius: 6px;
        background-color: {source_badge_bg}; color: {source_badge_fg};
        font-weight: 600; font-size: 0.85rem; text-align: center;">
        {source_badge_text}</div>""",
        unsafe_allow_html=True,
    )
with h_col4:
    st.markdown("<div style='margin-top: 6px;'></div>", unsafe_allow_html=True)
    if st.button("↻ Sync", use_container_width=True, help="Đồng bộ phiên mới nhất từ NEO API / SSI FastConnect"):
        with st.spinner("Đang đồng bộ..."):
            sync_res = sync_latest_sessions(force=True)
            st.session_state["sync_info"] = sync_res
            st.cache_data.clear()
            st.rerun()

if not sandbox_mode and not is_real_data:
    st.warning("⚠️ Thư mục `data/real/` hiện đang trống — hệ thống tự động chuyển sang chế độ Sandbox mô phỏng để đảm bảo vận hành liên tục.")
elif not sandbox_mode and not is_live_connected and is_real_data:
    err_detail = neo_health.get("last_error") or "Ngoài giờ giao dịch hoặc IP chưa Whitelist"
    st.info(
        f"ℹ️ **Graceful Fallback (Read-only):** NEO API chưa kết nối trực tiếp ({err_detail}). "
        "Terminal đang hiển thị mượt mà dữ liệu thật gần nhất đã lưu trong `data/real/` (ICT UTC+7)."
    )
elif sandbox_mode:
    st.info("🧪 **Đang bật Chế độ Sandbox:** Dữ liệu hiển thị là 10 phiên mô phỏng dùng cho kiểm thử offline.")

sync_info = st.session_state.get("sync_info")
if sync_info and sync_info.get("status") == "synced":
    st.toast(sync_info.get("message", "Đã đồng bộ dữ liệu mới nhất."), icon="✅")

# Bộ lọc khung giờ nội ngày (Segmented Control / Pills)
session_options = ["Toàn phiên", "Phiên sáng (09:00–11:30)", "Phiên chiều (13:00–14:45)"]
if hasattr(st, "segmented_control"):
    window_filter = st.segmented_control(
        "Khung giờ nội ngày (ICT):",
        options=session_options,
        default="Toàn phiên",
    ) or "Toàn phiên"
else:
    window_filter = st.radio(
        "Khung giờ nội ngày (ICT):",
        options=session_options,
        index=0,
        horizontal=True,
    )

t_series = df_range["_ts_vn"].dt.time
if window_filter == "Phiên sáng (09:00–11:30)":
    df_session = df_range[(t_series >= dt_time(9, 0, 0)) & (t_series <= dt_time(11, 30, 0))].copy()
elif window_filter == "Phiên chiều (13:00–14:45)":
    df_session = df_range[(t_series >= dt_time(13, 0, 0)) & (t_series <= dt_time(14, 45, 0))].copy()
else:
    df_session = df_range.copy()

st.markdown("---")

if df_session.empty:
    st.warning(
        f"⚠️ Không có dữ liệu cho bộ lọc **{session_view_mode}** / **{window_filter}**. "
        "Vui lòng chuyển sang **Toàn phiên** hoặc bấm **↻ Sync** để cập nhật."
    )
    st.stop()

df_session = df_session.sort_values("_ts_vn").reset_index(drop=True)
df_session["rolling_mean_basis"] = df_session["basis"].rolling(window=window_size, min_periods=1).mean()
df_session["rolling_std_basis"] = df_session["basis"].rolling(window=window_size, min_periods=1).std().fillna(1.0)
df_session["upper_2sigma"] = df_session["rolling_mean_basis"] + z_thresh * df_session["rolling_std_basis"]
df_session["lower_2sigma"] = df_session["rolling_mean_basis"] - z_thresh * df_session["rolling_std_basis"]

latest = df_session.iloc[-1]
expiry = get_expiry_date(now_vn.year, now_vn.month)
dte = calculate_dte(now_vn.date(), expiry)
fair_basis = calculate_fair_basis(latest["underlying_price"], dte=dte)

risk_eval = evaluate_system_risk(
    basis=latest["basis"],
    z_basis=latest["z_basis"],
    relative_spread=latest["relative_spread"],
    obi=latest["obi"],
    spread_threshold=spread_shock_thresh,
    z_threshold=z_thresh,
    obi_threshold=obi_thresh,
)

# ==================== CHẶNG 2: CẢNH BÁO ƯU TIÊN & CHẾ ĐỘ THỊ TRƯỜNG ====================
render_regime_banner(risk_eval)
render_kpi_cards(
    basis=latest["basis"],
    z_basis=latest["z_basis"],
    spread=latest["relative_spread"],
    obi=latest["obi"],
    dte=dte,
    fair_basis=fair_basis,
)

st.markdown("---")

# ==================== CHẶNG 3: TRỰC QUAN HÓA, MÔ PHỎNG TRƯỢT GIÁ & KIỂM CHỨNG ====================
tab1, tab2, tab3, tab4 = st.tabs([
    "📊 Giám sát Nội ngày & Mô phỏng Trượt giá",
    "📈 Kiểm chứng Ngoài mẫu & Thống kê Đa phiên",
    "🔍 Đối chiếu NEO/SSI & Nhật ký Sự cố",
    "📖 Phương pháp, Giới hạn & Miễn trừ",
])

# ----------------- TAB 1 -----------------
with tab1:
    col_left, col_right = st.columns([6.6, 3.4])

    with col_left:
        st.subheader("Biểu đồ Giá và Vùng Cực trị Basis")
        fig_basis = render_basis_chart(df_session, z_threshold=z_thresh)
        st.plotly_chart(fig_basis, use_container_width=True)

    with col_right:
        st.subheader("Cảnh báo Rủi ro Chi tiết")
        render_risk_alert_panel(risk_eval)
        st.markdown("---")
        st.subheader("Cấu trúc Sổ lệnh 3 Bước giá")
        fig_ladder = render_orderbook_ladder(latest)
        st.plotly_chart(fig_ladder, use_container_width=True)

    st.markdown("---")
    st.subheader("🧮 Mô phỏng Chi phí Thực thi & Trượt giá Nội ngày (Read-only Simulator)")
    sim_c1, sim_c2, sim_c3, sim_c4 = st.columns([1.2, 1.5, 1.5, 2.0])
    with sim_c1:
        sim_side = st.radio("Chiều lệnh giả định:", ["BUY", "SELL"], horizontal=True)
    with sim_c2:
        sim_qty = st.select_slider("Quy mô (Hợp đồng):", options=[10, 20, 30, 50, 75, 100], value=default_sim_qty)
    sim_res = simulate_order_execution(
        side=sim_side,
        quantity=sim_qty,
        bid_prices=[latest["bid_price_1"], latest["bid_price_2"], latest["bid_price_3"]],
        bid_volumes=[latest["bid_vol_1"], latest["bid_vol_2"], latest["bid_vol_3"]],
        ask_prices=[latest["ask_price_1"], latest["ask_price_2"], latest["ask_price_3"]],
        ask_volumes=[latest["ask_vol_1"], latest["ask_vol_2"], latest["ask_vol_3"]],
    )
    with sim_c3:
        st.metric(
            "Giá khớp TB dự kiến",
            f"{sim_res['avg_fill_price']:.2f}",
            delta=f"Trượt {sim_res['slippage_points']:+.2f} pt ({sim_res['slippage_pct']:.3f}%)",
            delta_color="inverse" if sim_res["slippage_points"] > 0 else "normal",
        )
    with sim_c4:
        st.metric(
            "Chi phí vs Mid-price",
            f"{sim_res['total_cost_vs_mid_points']:.2f} pt ({sim_res['total_cost_vs_mid_pct']:.3f}%)",
            delta=f"Độ phủ 3 bước giá: {sim_res['depth_coverage_pct']:.0f}%",
        )
    st.caption(f"ℹ️ {sim_res['note']} *(Chỉ mô phỏng trên dữ liệu, tuyệt đối không phát sinh lệnh thật.)*")

    scenarios_df = simulate_slippage_scenarios(latest, quantities=[10, 20, 50, 100], side=sim_side)
    st.dataframe(scenarios_df, use_container_width=True, hide_index=True)

# ----------------- TAB 2 -----------------
with tab2:
    st.subheader("Kiểm chứng Ngoài mẫu (Out-of-sample Validation) & Thống kê Đa phiên")
    oos = evaluate_out_of_sample_signals(
        full_df,
        split_ratio=0.7,
        window=window_size,
        z_threshold=z_thresh,
        horizon_bars=5,
    )

    if oos.get("valid"):
        o1, o2, o3, o4 = st.columns(4)
        with o1:
            st.metric("Tập Train / Test", f"{oos['train_rows']} / {oos['test_rows']}", delta="Tách theo thời gian")
        with o2:
            st.metric("Ngưỡng Spread P95 (Train)", f"{oos['train_spread_p95']:.4f}%", delta=f"Test vượt ngưỡng: {oos['oos_thin_liquidity_count']}")
        with o3:
            rev = f"{oos['oos_reversion_rate_pct']}%" if oos["oos_reversion_rate_pct"] is not None else "N/A"
            st.metric("Tỷ lệ Hội tụ OOS", rev, delta=f"{oos['oos_signal_count']} tín hiệu |Z|≥{z_thresh:.1f}")
        with o4:
            clean_rev = f"{oos['clean_window_reversion_pct']}%" if oos["clean_window_reversion_pct"] is not None else "N/A"
            noisy_rev = f"{oos['noisy_window_reversion_pct']}%" if oos["noisy_window_reversion_pct"] is not None else "N/A"
            st.metric("Hội tụ Khớp liên tục vs Nhiễu", f"{clean_rev} / {noisy_rev}", delta="ATO/ATC/Mỏng tách riêng")

        st.info(f"📌 **Lưu ý độ tin cậy:** {oos['reliability_note']}")
        st.markdown("#### Phân tích Nhiễu Theo Khung Giờ Giao Dịch (Tập Test Ngoài mẫu)")
        st.dataframe(oos["window_stats_df"], use_container_width=True, hide_index=True)
    else:
        st.warning(oos.get("message", "Chưa đủ dữ liệu kiểm chứng ngoài mẫu."))

    st.markdown("---")
    t2_col1, t2_col2 = st.columns(2)
    with t2_col1:
        st.markdown("#### Phân tán: Độ giãn Spread vs Biến động Giá")
        fig_scatter = render_scatter_liquidity(df_session)
        st.plotly_chart(fig_scatter, use_container_width=True)
    with t2_col2:
        st.markdown("#### Bảng Thống kê Mô tả Chuỗi Basis, Spread & OBI (Toàn bộ phiên)")
        desc_df = calculate_descriptive_stats(full_df, ["basis", "relative_spread", "obi"])
        st.dataframe(desc_df, use_container_width=True)

        st.markdown("#### Phân bố Chế độ Thị trường (Market Regime)")
        regime_counts = full_df["market_regime"].value_counts().reset_index()
        regime_counts.columns = ["Market Regime", "Số quan sát"]
        st.dataframe(regime_counts, use_container_width=True, hide_index=True)

# ----------------- TAB 3 -----------------
with tab3:
    st.subheader("Nhật ký Sự cố Dữ liệu (Resilience Log) & Đối chiếu Chéo NEO API – SSI")

    r1, r2, r3, r4, r5 = st.columns(5)
    with r1:
        st.metric("Trạng thái Chất lượng", resilience_log["reliability_status"], delta=f"{resilience_log['total_raw_rows']} raw rows")
    with r2:
        st.metric("Giá trị thiếu (NaN)", resilience_log["missing_values_count"])
    with r3:
        st.metric("Bản ghi Trùng lặp", resilience_log["duplicate_timestamps_count"])
    with r4:
        st.metric("Lỗi Sổ lệnh (Ask<Bid / Âm)", resilience_log["crossed_book_count"] + resilience_log["negative_volume_count"])
    with r5:
        st.metric("Mất kết nối API / Fallback", f"{resilience_log['api_disconnects']} / {'Có' if resilience_log['fallback_used'] else 'Không'}")

    if resilience_log["zero_l2_depth_count"] > 0:
        st.warning(
            f"⚠️ Có **{resilience_log['zero_l2_depth_count']}/{resilience_log['total_raw_rows']}** bản ghi không có khối lượng sổ lệnh L2 "
            "(đặc thù của nến lịch sử OHLC 1m từ SSI FastConnect; mô phỏng trượt giá tự động dùng ước lượng bảo thủ theo Spread)."
        )

    st.markdown("#### Đối chiếu Chéo: VPBankS NEO API (Cốt lõi) vs SSI FastConnect (Bổ trợ)")
    if not neo_live_df.empty and not neo_saved_df.empty:
        neo_cc_df = pd.concat([neo_saved_df, neo_live_df], ignore_index=True)
    elif not neo_live_df.empty:
        neo_cc_df = neo_live_df
    else:
        neo_cc_df = neo_saved_df

    ssi_cc_df = ssi_saved_df if not ssi_saved_df.empty else (raw_df if is_real_data else None)
    cc_res = cross_check_sources(neo_cc_df, ssi_cc_df)
    if cc_res["available"]:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Số bản ghi khớp", cc_res["matched_records"])
        c2.metric("Lệch giá HĐTL TB", f"{cc_res['mean_abs_futures_diff']:.3f} pt")
        c3.metric("Lệch Basis TB", f"{cc_res['mean_abs_basis_diff']:.3f} pt")
        c4.metric("Độ trễ đồng bộ TB", f"{cc_res['mean_lag_seconds']:.1f} s")
    else:
        st.info(
            f"ℹ️ **Trạng thái đối chiếu:** {cc_res['message']} "
            f"(NEO API Client: `Read-only={neo_health['read_only']}`, `RateLimit={neo_health['rate_limit_rps']} req/s`, "
            f"`LastError={neo_health['last_error'] or 'None'}`)."
        )

    resilience_events = load_resilience_events(limit=15)
    if resilience_events:
        with st.expander("📜 Nhật ký Sự cố Kết nối & Phục hồi NEO API (Resilience Log)", expanded=False):
            st.dataframe(pd.DataFrame(resilience_events[::-1]), use_container_width=True, hide_index=True)

    st.markdown("#### Bảng Dữ liệu Nội ngày Đã Xử lý (50 bản ghi gần nhất)")
    st.dataframe(
        df_session[[
            "timestamp", "intraday_window", "underlying_price", "futures_price",
            "basis", "z_basis", "relative_spread", "obi", "market_regime", "matched_volume",
        ]].tail(50),
        use_container_width=True,
    )

# ----------------- TAB 4 (CHẶNG 4) -----------------
with tab4:
    st.subheader("Chặng 4: Cơ sở Lý thuyết, Nhật ký Giới hạn & Tuyên bố Miễn trừ")
    st.markdown("""
    ### 1. Chuỗi Xử lý Tích hợp 5 Lớp
    `Data Ingestion (NEO API / SSI) → Market Regime & Risk Scoring → Slippage Simulator (Read-only) → Out-of-sample Validation & Resilience Log → Streamlit Decision Flow`

    ### 2. Công thức Định lượng Cốt lõi
    * **Basis & Cost-of-Carry:** $\\text{Basis}_t = F_t - S_t$, $F^* = S \\cdot [1 + (r - q) \\cdot \\frac{\\text{DTE}}{365}]$, $Z_{\\text{Basis}, t} = \\frac{\\text{Basis}_t - \\mu_w}{\\sigma_w}$.
    * **Order Book Imbalance (3 bước giá):** $OBI_t = \\frac{\\sum_{i=1}^3 V_{\\text{Bid}, i} - \\sum_{i=1}^3 V_{\\text{Ask}, i}}{\\sum_{i=1}^3 V_{\\text{Bid}, i} + \\sum_{i=1}^3 V_{\\text{Ask}, i}} \\in [-1, 1]$.
    * **Relative Spread:** $\\text{Spread}_t (\\%) = \\frac{\\text{Ask}_{1,t} - \\text{Bid}_{1,t}}{\\frac{1}{2}(\\text{Ask}_{1,t} + \\text{Bid}_{1,t})} \\times 100$.

    ### 3. Giới hạn Trung thực của Sản phẩm
    * **Giới hạn nguồn dữ liệu:** VPBankS NEO API là trục kiến trúc cốt lõi (REST $\\le 5$ req/s + WebSocket, Read-only). Khi chưa cấp IP Whitelist trên máy cục bộ, hệ thống sử dụng dữ liệu thị trường thật từ SSI FastConnect v3 (nến 1 phút) làm nguồn bổ trợ hợp lệ; nến 1m không lưu độ sâu L2 nên khối lượng sổ lệnh bằng 0 và bộ mô phỏng trượt giá sử dụng ước lượng bảo thủ.
    * **Khung giờ nhiễu:** Các phiên định kỳ ATO (08:45–09:15) và ATC (14:30–14:45) có biến động vi cấu trúc phi tuyến, tín hiệu $Z$-score kém tin cậy hơn phiên khớp lệnh liên tục.

    ---
    > ⚠️ **Tuyên bố Miễn trừ Trách nhiệm Học thuật:**  
    > Công cụ phân tích vi cấu trúc phục vụ mục đích học thuật, không phải khuyến nghị đầu tư. Mọi chỉ số, chế độ thị trường và ước tính trượt giá chỉ mang tính chất nghiên cứu khoa học trong khuôn khổ môn học *Gói phần mềm ứng dụng cho tài chính 1*, vận hành 100% ở chế độ **chỉ đọc (Read-only)**.
    """)
