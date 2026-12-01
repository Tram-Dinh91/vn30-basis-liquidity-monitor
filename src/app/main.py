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

from datetime import datetime, time as dt_time
from html import escape
import pandas as pd
import pytz
import streamlit as st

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
import importlib
import os
import src.app.i18n as _i18n_mod
_i18n_mtime = os.path.getmtime(_i18n_mod.__file__)
if getattr(_i18n_mod, "_loaded_mtime", None) != _i18n_mtime:
    importlib.reload(_i18n_mod)
    _i18n_mod._loaded_mtime = _i18n_mtime
from src.app.i18n import t
import src.app.components as _comp_mod
_comp_mtime = os.path.getmtime(_comp_mod.__file__)
if getattr(_comp_mod, "_loaded_mtime", None) != _comp_mtime:
    importlib.reload(_comp_mod)
    _comp_mod._loaded_mtime = _comp_mtime
from src.app.components import (
    PLOTLY_CONFIG,
    get_tokens,
    render_html,
    inject_terminal_theme,
    get_market_session_status,
    get_primary_source_badge,
    render_topbar_inline,
    render_regime_banner,
    render_kpi_cards,
    render_basis_chart,
    render_orderbook_ladder_html,
    render_scatter_liquidity,
    render_themed_table,
    render_risk_alert_panel,
    render_tab4_methodology,
    render_academic_footer,
)

# 1. Cấu hình Trang & Khởi tạo State (Theme + Ngôn ngữ + Bộ lọc ổn định)
st.set_page_config(
    page_title="VN30 Basis & Liquidity Monitor",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

if "theme" not in st.session_state:
    st.session_state["theme"] = "Dark"
if "lang" not in st.session_state:
    st.session_state["lang"] = "vi"
if "filter_window" not in st.session_state:
    st.session_state["filter_window"] = "full"
if "filter_range_val" not in st.session_state:
    st.session_state["filter_range_val"] = "latest"
if "sim_side" not in st.session_state:
    st.session_state["sim_side"] = "BUY"
if "_w_sim_side" not in st.session_state:
    st.session_state["_w_sim_side"] = st.session_state["sim_side"]
if "sim_qty" not in st.session_state:
    st.session_state["sim_qty"] = 20
if "_w_lang" not in st.session_state:
    st.session_state["_w_lang"] = st.session_state["lang"]
if "_w_theme" not in st.session_state:
    st.session_state["_w_theme"] = st.session_state["theme"]
if "_w_win" not in st.session_state:
    st.session_state["_w_win"] = st.session_state["filter_window"]
if "_w_sim_qty" not in st.session_state:
    st.session_state["_w_sim_qty"] = st.session_state["sim_qty"]
if "auto_synced" not in st.session_state:
    st.session_state["sync_info"] = sync_latest_sessions(force=False)
    st.session_state["auto_synced"] = True
if "cfg_z" not in st.session_state:
    st.session_state["cfg_z"] = float(Z_SCORE_THRESHOLD)
if "cfg_obi" not in st.session_state:
    st.session_state["cfg_obi"] = float(OBI_EXTREME_THRESHOLD)
if "cfg_win" not in st.session_state:
    st.session_state["cfg_win"] = int(LOOKBACK_WINDOW_DAYS)
if "cfg_spread" not in st.session_state:
    st.session_state["cfg_spread"] = 0.08
if "cfg_sandbox" not in st.session_state:
    st.session_state["cfg_sandbox"] = False
if "cfg_default_qty" not in st.session_state:
    st.session_state["cfg_default_qty"] = 20


def _sync_pill(widget_key: str, state_key: str) -> None:
    """Ngăn segmented_control bị None khi bấm lại nút đang chọn."""
    val = st.session_state.get(widget_key)
    if val is None:
        st.session_state[widget_key] = st.session_state[state_key]
    else:
        st.session_state[state_key] = val


lang = st.session_state["lang"]
theme = st.session_state["theme"]
tk = get_tokens(theme)
inject_terminal_theme(theme=theme)

vn_tz = pytz.timezone(TIMEZONE)
now_vn = datetime.now(vn_tz)


@st.cache_data(ttl=60, show_spinner=False)
def load_cached_market_data(source_mode: str, fingerprint: tuple, api_disconnects: int = 0):
    """Đọc dữ liệu có cache-busting dựa trên chữ ký file thực tế trong data/real/."""
    return load_market_data_with_audit(
        source=source_mode,
        api_disconnects=api_disconnects,
    )


# 2. Đọc tham số từ session_state (cấu hình trong thanh lọc / Cài đặt phụ)
z_thresh = float(st.session_state["cfg_z"])
obi_thresh = float(st.session_state["cfg_obi"])
window_size = int(st.session_state["cfg_win"])
spread_shock_thresh = float(st.session_state["cfg_spread"])
sandbox_mode = bool(st.session_state["cfg_sandbox"])
default_sim_qty = int(st.session_state["cfg_default_qty"])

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

# Tính toán chỉ số trên toàn bộ chuỗi (giữ nguyên logic định lượng)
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

# Chuẩn hóa cột thời gian UTC+7
ts_vn = pd.to_datetime(full_df["timestamp_vn"] if "timestamp_vn" in full_df.columns else full_df["timestamp"])
if ts_vn.dt.tz is None:
    ts_vn = ts_vn.dt.tz_localize(TIMEZONE)
else:
    ts_vn = ts_vn.dt.tz_convert(TIMEZONE)
full_df["_ts_vn"] = ts_vn

available_dates = sorted(full_df["session_date"].unique(), reverse=True)

# ==================== ROW 1: TOPBAR 1 HÀNG (THÔNG TIN + SYNC + DARK/LIGHT + VI/EN) ====================
latest_global_ts = full_df["_ts_vn"].max() if not full_df.empty else None
market_status = get_market_session_status(
    latest_ts=latest_global_ts,
    is_live_connected=is_live_connected,
    lang=lang,
    theme=theme,
)
source_badge = get_primary_source_badge(
    sandbox_mode=sandbox_mode,
    is_live_connected=is_live_connected,
    has_neo_saved=has_neo_saved,
    is_real_data=is_real_data,
    lang=lang,
    theme=theme,
)

tp_info, tp_sync, tp_theme, tp_lang = st.columns([7.55, 1.00, 1.30, 0.90], vertical_alignment="center", gap="small")
with tp_info:
    render_topbar_inline(
        market_status=market_status,
        source_badge=source_badge,
        future_symbol=DEFAULT_FUTURE_SYMBOL,
        underlying_symbol=DEFAULT_UNDERLYING_SYMBOL,
        lang=lang,
    )
with tp_sync:
    sync_clicked = st.button(
        t("sync_btn", lang),
        width="stretch",
        help=t("sync_help", lang),
    )
with tp_theme:
    if hasattr(st, "segmented_control"):
        st.segmented_control(
            t("ctrl_theme", lang),
            options=["Dark", "Light"],
            format_func=lambda x: t("theme_dark", lang) if x == "Dark" else t("theme_light", lang),
            key="_w_theme",
            on_change=_sync_pill,
            args=("_w_theme", "theme"),
            label_visibility="collapsed",
        )
    else:
        st.selectbox(
            t("ctrl_theme", lang),
            options=["Dark", "Light"],
            format_func=lambda x: t("theme_dark", lang) if x == "Dark" else t("theme_light", lang),
            key="theme",
            label_visibility="collapsed",
        )
with tp_lang:
    if hasattr(st, "segmented_control"):
        st.segmented_control(
            t("ctrl_lang", lang),
            options=["vi", "en"],
            format_func=lambda x: x.upper(),
            key="_w_lang",
            on_change=_sync_pill,
            args=("_w_lang", "lang"),
            label_visibility="collapsed",
        )
    else:
        st.selectbox(
            t("ctrl_lang", lang),
            options=["vi", "en"],
            format_func=lambda x: x.upper(),
            key="lang",
            label_visibility="collapsed",
        )

if sync_clicked:
    with st.spinner(t("syncing_spinner", lang)):
        sync_res = sync_latest_sessions(force=True)
        st.session_state["sync_info"] = sync_res
        st.cache_data.clear()
        st.rerun()

# ==================== ROW 2: THANH LỌC GỌN & CÀI ĐẶT PHỤ / SANDBOX ====================
range_labels = {
    "latest": t("range_latest", lang),
    "last5": t("range_last5", lang),
    "all": t("range_all", lang),
    "date": t("range_date", lang),
}
window_labels = {
    "full": t("win_full", lang),
    "morning": t("win_morning", lang),
    "afternoon": t("win_afternoon", lang),
}

tb_range, tb_win, tb_thresh, tb_cfg = st.columns([1.80, 3.95, 3.75, 1.30], vertical_alignment="bottom", gap="small")

with tb_range:
    range_opts = ["latest", "last5", "all", "date"]
    range_w_key = f"_w_range_{lang}"
    if range_w_key not in st.session_state:
        st.session_state[range_w_key] = st.session_state["filter_range_val"]
    with st.container(key=f"range_wrap_{lang}"):
        st.selectbox(
            t("filter_range", lang),
            options=range_opts,
            format_func=lambda k: range_labels[k],
            key=range_w_key,
            on_change=_sync_pill,
            args=(range_w_key, "filter_range_val"),
        )
    session_range_key = st.session_state["filter_range_val"]

if session_range_key == "date":
    chosen_date = st.selectbox(t("filter_date", lang), available_dates, index=0, key="filter_chosen_date")
    selected_dates = [chosen_date]
else:
    selected_dates = (
        available_dates[:1]
        if session_range_key == "latest"
        else available_dates[:5]
        if session_range_key == "last5"
        else available_dates
    )

with tb_win:
    if hasattr(st, "segmented_control"):
        st.segmented_control(
            t("filter_window", lang),
            options=["full", "morning", "afternoon"],
            format_func=lambda k: window_labels[k],
            key="_w_win",
            on_change=_sync_pill,
            args=("_w_win", "filter_window"),
        )
    else:
        st.radio(
            t("filter_window", lang),
            options=["full", "morning", "afternoon"],
            format_func=lambda k: window_labels[k],
            horizontal=True,
            key="filter_window",
        )
window_key = st.session_state["filter_window"]

with tb_thresh:
    session_span = f"{selected_dates[-1]} → {selected_dates[0]}" if len(selected_dates) > 1 else str(selected_dates[0])
    render_html(
        f'<div class="dt-widget-micro-label">{escape(t("active_thresholds_label", lang))}</div>'
        f'<div class="dt-threshold-strip">'
        f'<span class="dt-threshold-chip">{escape(session_span)}</span>'
        f'<span class="dt-threshold-chip">Z: ±{z_thresh:.1f}σ</span>'
        f'<span class="dt-threshold-chip">Spread: {spread_shock_thresh:.2f}%</span>'
        f'<span class="dt-threshold-chip">OBI: ±{obi_thresh:.2f}</span>'
        f'</div>'
    )

with tb_cfg:
    with st.popover(t("settings_btn", lang), width="stretch"):
        st.markdown(f"**{t('settings_title', lang)}**")
        st.slider(
            t("sb_z_thresh", lang),
            1.5,
            3.0,
            value=float(st.session_state["cfg_z"]),
            step=0.1,
            key=f"_w_cfg_z_{lang}",
            on_change=_sync_pill,
            args=(f"_w_cfg_z_{lang}", "cfg_z"),
        )
        st.slider(
            t("sb_obi_thresh", lang),
            0.4,
            0.8,
            value=float(st.session_state["cfg_obi"]),
            step=0.05,
            key=f"_w_cfg_obi_{lang}",
            on_change=_sync_pill,
            args=(f"_w_cfg_obi_{lang}", "cfg_obi"),
        )
        st.slider(
            t("sb_window", lang),
            10,
            60,
            value=int(st.session_state["cfg_win"]),
            step=5,
            key=f"_w_cfg_win_{lang}",
            on_change=_sync_pill,
            args=(f"_w_cfg_win_{lang}", "cfg_win"),
        )
        st.slider(
            t("sb_spread_thresh", lang),
            0.03,
            0.20,
            value=float(st.session_state["cfg_spread"]),
            step=0.01,
            key=f"_w_cfg_spread_{lang}",
            on_change=_sync_pill,
            args=(f"_w_cfg_spread_{lang}", "cfg_spread"),
        )
        st.markdown("---")
        st.toggle(
            t("sb_sandbox_toggle", lang),
            value=bool(st.session_state["cfg_sandbox"]),
            key=f"_w_cfg_sandbox_{lang}",
            on_change=_sync_pill,
            args=(f"_w_cfg_sandbox_{lang}", "cfg_sandbox"),
            help=t("sb_sandbox_help", lang),
        )
        st.select_slider(
            t("sb_sim_qty", lang),
            options=[10, 20, 50, 100],
            value=int(st.session_state["cfg_default_qty"]),
            key=f"_w_cfg_default_qty_{lang}",
            on_change=_sync_pill,
            args=(f"_w_cfg_default_qty_{lang}", "cfg_default_qty"),
        )
        st.caption(t("sb_sandbox_note", lang))

# Dải trạng thái nguồn dữ liệu gọn 1 dòng
if not sandbox_mode and not is_real_data:
    render_html(
        f'<div class="dt-notice-strip" style="border-color:rgba(245,158,11,0.30);color:{tk["amber"]};">'
        f'<span>{t("notice_empty_real", lang)}</span>'
        f'<span class="dt-footer-mono">Fallback Mode</span></div>'
    )
elif not sandbox_mode and not is_live_connected and is_real_data:
    raw_err = str(neo_health.get("last_error") or t("err_default_neo", lang))
    short_err = raw_err.split(":")[0] if len(raw_err) > 72 else raw_err
    err_detail = escape(short_err)
    render_html(
        f'<div class="dt-notice-strip">'
        f'<span>{t("notice_fallback_real", lang, err=err_detail)}</span>'
        f'<span class="dt-footer-mono">ICT UTC+7</span></div>'
    )
elif sandbox_mode:
    render_html(
        f'<div class="dt-notice-strip" style="border-color:rgba(6,182,212,0.30);color:{tk["cyan"]};">'
        f'<span>{t("notice_sandbox_on", lang)}</span>'
        f'<span class="dt-footer-mono">Sandbox</span></div>'
    )

sync_info = st.session_state.get("sync_info")
if sync_info and sync_info.get("status") == "synced":
    st.toast(sync_info.get("message", t("sync_toast_default", lang)))

df_range = full_df[full_df["session_date"].isin(selected_dates)].copy()
t_series = df_range["_ts_vn"].dt.time
if window_key == "morning":
    df_session = df_range[(t_series >= dt_time(9, 0, 0)) & (t_series <= dt_time(11, 30, 0))].copy()
elif window_key == "afternoon":
    df_session = df_range[(t_series >= dt_time(13, 0, 0)) & (t_series <= dt_time(14, 45, 0))].copy()
else:
    df_session = df_range.copy()

if df_session.empty:
    st.warning(t("empty_session_warn", lang))
    render_academic_footer(lang=lang)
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

# ==================== 4 THẺ KPI GỌN + BANNER CẢNH BÁO TÁCH RIÊNG ====================
render_kpi_cards(
    basis=latest["basis"],
    z_basis=latest["z_basis"],
    spread=latest["relative_spread"],
    obi=latest["obi"],
    dte=dte,
    fair_basis=fair_basis,
    z_threshold=z_thresh,
    spread_threshold=spread_shock_thresh,
    obi_threshold=obi_thresh,
    lang=lang,
    theme=theme,
)
render_regime_banner(risk_eval, lang=lang, theme=theme)

# ==================== 4 TAB CHỨC NĂNG ====================
tab1, tab2, tab3, tab4 = st.tabs([
    t("tab1_title", lang),
    t("tab2_title", lang),
    t("tab3_title", lang),
    t("tab4_title", lang),
])

# ----------------- TAB 1: CHIA CỘT 7 : 3 -----------------
if hasattr(st, "dialog"):
    @st.dialog(t("expand_chart_title", lang), width="large")
    def _open_expanded_chart_dialog():
        fig_full = render_basis_chart(df_session, z_threshold=z_thresh, theme=theme, lang=lang, height=640)
        st.plotly_chart(fig_full, width="stretch", config=PLOTLY_CONFIG)

with tab1:
    col_left, col_right = st.columns([7, 3], gap="medium")

    with col_left:
        ch_head, ch_expand = st.columns([8.2, 1.8], vertical_alignment="center")
        with ch_head:
            render_html(
                f"""
<div class="dt-panel-header dt-chart-header-anchor">
<span class="dt-panel-title">{escape(t("chart_main_header", lang))}</span>
<span class="dt-panel-meta">{escape(t("chart_main_meta", lang, n=len(df_session), th=z_thresh))}</span>
</div>
"""
            )
        with ch_expand:
            expand_clicked = st.button(t("expand_chart_btn", lang), key="btn_expand_chart", width="stretch")

        fig_basis = render_basis_chart(df_session, z_threshold=z_thresh, theme=theme, lang=lang)
        st.plotly_chart(fig_basis, width="stretch", config=PLOTLY_CONFIG)

        if expand_clicked and hasattr(st, "dialog"):
            _open_expanded_chart_dialog()

    with col_right:
        render_html(
            f"""
<div class="dt-panel-header">
<span class="dt-panel-title">{escape(t("orderbook_header", lang))}</span>
<span class="dt-panel-meta">Level 1–3</span>
</div>
"""
        )
        render_orderbook_ladder_html(latest, theme=theme, lang=lang)

        render_html(
            f"""
<div class="dt-panel-header" style="margin-top:12px;margin-bottom:10px;padding-bottom:6px;">
<span class="dt-panel-title">{escape(t("sim_header", lang))}</span>
<span class="dt-panel-meta">{escape(t("sim_readonly", lang))}</span>
</div>
"""
        )
        side_labels = {"BUY": t("sim_side_buy", lang), "SELL": t("sim_side_sell", lang)}
        if hasattr(st, "segmented_control"):
            st.segmented_control(
                "Side",
                options=["BUY", "SELL"],
                format_func=lambda s: side_labels[s],
                label_visibility="collapsed",
                key="_w_sim_side",
                on_change=_sync_pill,
                args=("_w_sim_side", "sim_side"),
            )
            sim_side = st.session_state["sim_side"]
        else:
            sim_side = st.radio(
                "Side",
                options=["BUY", "SELL"],
                format_func=lambda s: side_labels[s],
                horizontal=True,
                label_visibility="collapsed",
                key="sim_side_key",
            )
        qty_options = [10, 20, 50, 100]
        qty_unit = t("sim_qty_unit", lang)
        if hasattr(st, "segmented_control"):
            st.segmented_control(
                "Qty",
                options=qty_options,
                format_func=lambda q: f"{q} {qty_unit}",
                label_visibility="collapsed",
                key="_w_sim_qty",
                on_change=_sync_pill,
                args=("_w_sim_qty", "sim_qty"),
            )
        else:
            st.selectbox(
                "Qty",
                options=qty_options,
                format_func=lambda q: f"{q} {qty_unit}",
                label_visibility="collapsed",
                key="sim_qty",
            )
        sim_qty = st.session_state["sim_qty"]

        sim_res = simulate_order_execution(
            side=sim_side,
            quantity=sim_qty,
            bid_prices=[latest["bid_price_1"], latest["bid_price_2"], latest["bid_price_3"]],
            bid_volumes=[latest["bid_vol_1"], latest["bid_vol_2"], latest["bid_vol_3"]],
            ask_prices=[latest["ask_price_1"], latest["ask_price_2"], latest["ask_price_3"]],
            ask_volumes=[latest["ask_vol_1"], latest["ask_vol_2"], latest["ask_vol_3"]],
        )
        slip_color = tk["amber"] if sim_res["slippage_points"] > 0 else tk["emerald"]
        render_html(
            f"""
<div class="dt-sim-box">
<div class="dt-sim-grid">
<div class="dt-sim-stat">
<div class="dt-sim-stat-label">{escape(sim_side)} · {sim_qty} {escape(qty_unit)}</div>
<div class="dt-sim-stat-val">{sim_res['avg_fill_price']:,.2f}</div>
<div class="dt-sim-stat-sub" style="color:{slip_color};">
{escape(t("sim_slippage_sub", lang, pts=sim_res['slippage_points'], pct=sim_res['slippage_pct']))}
</div>
</div>
<div class="dt-sim-stat">
<div class="dt-sim-stat-label">{escape(t("sim_cost_mid", lang))}</div>
<div class="dt-sim-stat-val">{sim_res['total_cost_vs_mid_points']:.2f} pt</div>
<div class="dt-sim-stat-sub">
{escape(t("sim_coverage_sub", lang, pct=sim_res['total_cost_vs_mid_pct'], cov=sim_res['depth_coverage_pct']))}
</div>
</div>
</div>
<div style="font-size:0.74rem;color:{tk['text_muted']};margin-top:8px;line-height:1.35;">
{escape(str(sim_res['note']))}
</div>
</div>
"""
        )

    with st.expander(t("expander_sim_alerts", lang), expanded=False):
        exp_c1, exp_c2 = st.columns([6.5, 3.5], gap="medium")
        with exp_c1:
            scenarios_df = simulate_slippage_scenarios(latest, quantities=[10, 20, 50, 100], side=sim_side)
            render_themed_table(
                scenarios_df,
                headers={
                    "Quy mô (HĐ)": t("col_qty", lang),
                    "Chiều lệnh": t("col_side", lang),
                    "Giá tham chiếu": t("col_ref_price", lang),
                    "Giá khớp TB dự kiến": t("col_avg_fill", lang),
                    "Trượt giá (điểm)": t("col_slip_pts", lang),
                    "Trượt giá (%)": t("col_slip_pct", lang),
                    "Chi phí vs Mid (điểm)": t("col_cost_mid", lang),
                    "Độ phủ 3 bước giá (%)": t("col_coverage", lang),
                    "Ghi chú": t("col_note", lang),
                },
                formats={
                    "Quy mô (HĐ)": "d",
                    "Giá tham chiếu": ",.2f",
                    "Giá khớp TB dự kiến": ",.2f",
                    "Trượt giá (điểm)": "+.2f",
                    "Trượt giá (%)": ".3f",
                    "Chi phí vs Mid (điểm)": ".2f",
                    "Độ phủ 3 bước giá (%)": ".0f",
                },
                numeric_cols={
                    "Quy mô (HĐ)",
                    "Giá tham chiếu",
                    "Giá khớp TB dự kiến",
                    "Trượt giá (điểm)",
                    "Trượt giá (%)",
                    "Chi phí vs Mid (điểm)",
                    "Độ phủ 3 bước giá (%)",
                },
            )
        with exp_c2:
            render_risk_alert_panel(risk_eval, lang=lang, theme=theme)

# ----------------- TAB 2: KIỂM CHỨNG NGOÀI MẪU & THỐNG KÊ -----------------
with tab2:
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
            st.metric(t("oos_train_test", lang), f"{oos['train_rows']:,} / {oos['test_rows']:,}", delta=t("oos_split_delta", lang))
        with o2:
            st.metric(t("oos_p95", lang), f"{oos['train_spread_p95']:.3f}%", delta=t("oos_p95_delta", lang, n=oos["oos_thin_liquidity_count"]))
        with o3:
            rev = f"{oos['oos_reversion_rate_pct']}%" if oos["oos_reversion_rate_pct"] is not None else "N/A"
            st.metric(t("oos_rev_rate", lang), rev, delta=t("oos_rev_delta", lang, n=oos["oos_signal_count"], th=z_thresh))
        with o4:
            clean_rev = f"{oos['clean_window_reversion_pct']}%" if oos["clean_window_reversion_pct"] is not None else "N/A"
            noisy_rev = f"{oos['noisy_window_reversion_pct']}%" if oos["noisy_window_reversion_pct"] is not None else "N/A"
            st.metric(t("oos_clean_noisy", lang), f"{clean_rev} / {noisy_rev}", delta=t("oos_clean_noisy_delta", lang))
        st.caption(f"{t('oos_reliability', lang)}: {oos['reliability_note']}")
    else:
        st.warning(oos.get("message", t("oos_not_enough", lang)))

    t2_col1, t2_col2 = st.columns([5.5, 4.5], gap="medium")
    with t2_col1:
        fig_scatter = render_scatter_liquidity(df_session, theme=theme, lang=lang)
        st.plotly_chart(fig_scatter, width="stretch", config=PLOTLY_CONFIG)
    with t2_col2:
        render_html(f'<div class="dt-panel-header"><span class="dt-panel-title">{escape(t("regime_dist_title", lang))}</span></div>')
        regime_counts = full_df["market_regime"].value_counts().reset_index()
        regime_counts.columns = [t("regime_col_name", lang), t("regime_col_count", lang)]
        render_themed_table(
            regime_counts,
            formats={t("regime_col_count", lang): ",d"},
            numeric_cols={t("regime_col_count", lang)},
        )

        render_html(f'<div class="dt-panel-header" style="margin-top:8px;"><span class="dt-panel-title">{escape(t("desc_stats_title", lang))}</span></div>')
        desc_df = calculate_descriptive_stats(full_df, ["basis", "relative_spread", "obi"])
        render_themed_table(desc_df, include_index=True)

    if oos.get("valid"):
        render_html(f'<div class="dt-panel-header" style="margin-top:4px;"><span class="dt-panel-title">{escape(t("oos_window_title", lang))}</span></div>')
        render_themed_table(oos["window_stats_df"])

# ----------------- TAB 3: ĐỐI CHIẾU NEO/SSI & NHẬT KÝ SỰ CỐ -----------------
with tab3:
    r1, r2, r3, r4, r5 = st.columns(5)
    with r1:
        st.metric(t("t3_quality", lang), resilience_log["reliability_status"], delta=f"{resilience_log['total_raw_rows']:,} raw rows")
    with r2:
        st.metric(t("t3_missing", lang), f"{resilience_log['missing_values_count']:,}")
    with r3:
        st.metric(t("t3_dup", lang), f"{resilience_log['duplicate_timestamps_count']:,}")
    with r4:
        st.metric(t("t3_book_err", lang), f"{resilience_log['crossed_book_count'] + resilience_log['negative_volume_count']:,}")
    with r5:
        fb_word = t("t3_yes", lang) if resilience_log["fallback_used"] else t("t3_no", lang)
        st.metric(t("t3_disconnect", lang), f"{resilience_log['api_disconnects']} / {fb_word}")

    if resilience_log["zero_l2_depth_count"] > 0:
        st.caption(t("t3_zero_l2_note", lang, z=resilience_log["zero_l2_depth_count"], tot=resilience_log["total_raw_rows"]))

    render_html(f'<div class="dt-panel-header"><span class="dt-panel-title">{escape(t("t3_cc_title", lang))}</span></div>')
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
        c1.metric(t("t3_cc_matched", lang), f"{cc_res['matched_records']:,}")
        c2.metric(t("t3_cc_fut_diff", lang), f"{cc_res['mean_abs_futures_diff']:.3f} pt")
        c3.metric(t("t3_cc_basis_diff", lang), f"{cc_res['mean_abs_basis_diff']:.3f} pt")
        c4.metric(t("t3_cc_lag", lang), f"{cc_res['mean_lag_seconds']:.1f} s")
    else:
        st.info(
            f"**{t('t3_cc_status', lang)}:** {cc_res['message']} "
            f"(NEO API Client: `Read-only={neo_health['read_only']}`, `RateLimit={neo_health['rate_limit_rps']} req/s`, "
            f"`LastError={neo_health['last_error'] or 'None'}`)."
        )

    resilience_events = load_resilience_events(limit=15)
    if resilience_events:
        with st.expander(t("t3_resilience_exp", lang), expanded=False):
            st.dataframe(pd.DataFrame(resilience_events[::-1]), width="stretch", hide_index=True)

    with st.expander(t("t3_raw_exp", lang), expanded=False):
        st.dataframe(
            df_session[[
                "timestamp", "intraday_window", "underlying_price", "futures_price",
                "basis", "z_basis", "relative_spread", "obi", "market_regime", "matched_volume",
            ]].tail(50),
            width="stretch",
            hide_index=True,
            column_config={
                "underlying_price": st.column_config.NumberColumn("VN30", format="%.2f"),
                "futures_price": st.column_config.NumberColumn("VN30F1M", format="%.2f"),
                "basis": st.column_config.NumberColumn("Basis (pt)", format="%+.2f"),
                "z_basis": st.column_config.NumberColumn("Z-Basis (σ)", format="%+.2f"),
                "relative_spread": st.column_config.NumberColumn("Spread (%)", format="%.3f%%"),
                "obi": st.column_config.NumberColumn("OBI", format="%+.2f"),
                "matched_volume": st.column_config.NumberColumn(t("col_matched_vol", lang), format="%d"),
            },
        )

# ----------------- TAB 4: PHƯƠNG PHÁP, GIỚI HẠN & MIỄN TRỪ -----------------
with tab4:
    render_tab4_methodology(lang=lang, theme=theme)
    with st.expander(t("tab4_title", lang), expanded=False):
        st.markdown(t("tab4_markdown", lang))

render_academic_footer(lang=lang)
