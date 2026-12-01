"""
Các thành phần giao diện (UI Components) cho Dashboard Streamlit — Dual-Theme Terminal (Dark / Light).
Áp dụng ui-ux-pro-max + ui-styling: hệ biến CSS shadcn-style, biểu đồ TradingView/Bloomberg rõ nét
không đè legend, tháp sổ lệnh HTML tabular-nums, bảng dữ liệu thích ứng Dark/Light 100%.
"""
from datetime import datetime, time
from html import escape
from typing import Any, Dict, Optional
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from src.app.i18n import t, translate_alert, translate_regime

VN_TZ = ZoneInfo("Asia/Ho_Chi_Minh")

THEME_TOKENS: Dict[str, Dict[str, str]] = {
    "Dark": {
        "bg_main": "#0B0F17",
        "bg_sidebar": "#0E1420",
        "bg_card": "#131A26",
        "bg_elevated": "#192231",
        "bg_hover": "#172132",
        "text_primary": "#F1F5F9",
        "text_muted": "#94A3B8",
        "text_dim": "#64748B",
        "border_color": "rgba(148, 163, 184, 0.14)",
        "border_strong": "rgba(148, 163, 184, 0.28)",
        "grid": "rgba(148, 163, 184, 0.08)",
        "hover_bg": "#0F172A",
        "hover_border": "rgba(148, 163, 184, 0.35)",
        "cyan": "#06B6D4",
        "cyan_bg": "rgba(6, 182, 212, 0.12)",
        "emerald": "#10B981",
        "emerald_bg": "rgba(16, 185, 129, 0.12)",
        "amber": "#F59E0B",
        "amber_bg": "rgba(245, 158, 11, 0.12)",
        "red": "#EF4444",
        "red_bg": "rgba(239, 68, 68, 0.12)",
        "ref_gray": "#94A3B8",
        "band_fill": "rgba(148, 163, 184, 0.07)",
        "plotly_template": "plotly_dark",
    },
    "Light": {
        "bg_main": "#F8FAFC",
        "bg_sidebar": "#F1F5F9",
        "bg_card": "#FFFFFF",
        "bg_elevated": "#EEF2F6",
        "bg_hover": "#F8FAFC",
        "text_primary": "#0F172A",
        "text_muted": "#475569",
        "text_dim": "#64748B",
        "border_color": "rgba(15, 23, 42, 0.12)",
        "border_strong": "rgba(15, 23, 42, 0.22)",
        "grid": "rgba(15, 23, 42, 0.08)",
        "hover_bg": "#FFFFFF",
        "hover_border": "rgba(15, 23, 42, 0.24)",
        "cyan": "#0284C7",
        "cyan_bg": "rgba(2, 132, 199, 0.10)",
        "emerald": "#059669",
        "emerald_bg": "rgba(5, 150, 105, 0.10)",
        "amber": "#D97706",
        "amber_bg": "rgba(217, 119, 6, 0.10)",
        "red": "#DC2626",
        "red_bg": "rgba(220, 38, 38, 0.10)",
        "ref_gray": "#64748B",
        "band_fill": "rgba(100, 116, 139, 0.08)",
        "plotly_template": "plotly_white",
    },
}

PLOTLY_CONFIG = {
    "displayModeBar": "hover",
    "displaylogo": False,
    "modeBarButtonsToRemove": [
        "lasso2d",
        "select2d",
        "autoScale2d",
        "toggleSpikelines",
        "hoverCompareCartesian",
    ],
}

_SVG_SHIELD = (
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>'
)
_SVG_ALERT = (
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/>'
    '<line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>'
)
_SVG_CHECK = (
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<polyline points="20 6 9 17 4 12"/></svg>'
)


def get_tokens(theme: str = "Dark") -> Dict[str, str]:
    """Trả về bảng token màu theo theme Dark hoặc Light."""
    return THEME_TOKENS.get(theme, THEME_TOKENS["Dark"])


def clean_html(raw_html: str) -> str:
    """Loại bỏ khoảng trắng đầu dòng để Markdown không hiểu nhầm HTML thành khối code."""
    return "\n".join(line.strip() for line in raw_html.splitlines() if line.strip())


def render_html(raw_html: str) -> None:
    """Render HTML sạch với unsafe_allow_html=True."""
    st.markdown(clean_html(raw_html), unsafe_allow_html=True)


def inject_terminal_theme(theme: str = "Dark") -> None:
    """Nạp CSS variables chuẩn cho Dark & Light Mode, đồng bộ toàn bộ Streamlit widgets & tables."""
    tk = get_tokens(theme)
    is_light = theme == "Light"
    color_scheme = "light" if is_light else "dark"
    header_bg = "rgba(248, 250, 252, 0.92)" if is_light else "rgba(11, 15, 23, 0.90)"
    input_bg = "#FFFFFF" if is_light else "#192231"
    disabled_bg = "#EEF2F6" if is_light else "#151D2B"
    seg_track_bg = "#E2E8F0" if is_light else "#192231"
    seg_active_bg = "#FFFFFF" if is_light else "#131A26"
    popover_bg = "#FFFFFF" if is_light else "#131A26"
    code_bg = "rgba(2, 132, 199, 0.10)" if is_light else "rgba(6, 182, 212, 0.14)"
    gdg_border = "#CBD5E1" if is_light else "#334155"
    shadow = "0 1px 2px rgba(15, 23, 42, 0.06), 0 1px 3px rgba(15, 23, 42, 0.04)" if is_light else "0 1px 2px rgba(0, 0, 0, 0.25)"

    css = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

:root {{
--bg-main: {tk['bg_main']};
--bg-sidebar: {tk['bg_sidebar']};
--bg-card: {tk['bg_card']};
--bg-elevated: {tk['bg_elevated']};
--bg-hover: {tk['bg_hover']};
--text-primary: {tk['text_primary']};
--text-muted: {tk['text_muted']};
--text-dim: {tk['text_dim']};
--border-color: {tk['border_color']};
--border-strong: {tk['border_strong']};
--dt-cyan: {tk['cyan']};
--dt-emerald: {tk['emerald']};
--dt-amber: {tk['amber']};
--dt-red: {tk['red']};
--dt-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
--dt-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
--dt-radius: 10px;
--dt-shadow: {shadow};
--text-color: {tk['text_primary']};
--background-color: {tk['bg_main']};
--secondary-background-color: {tk['bg_elevated']};
color-scheme: {color_scheme};
}}

html, body, .stApp {{
font-family: var(--dt-sans);
background-color: var(--bg-main) !important;
color: var(--text-primary) !important;
--text-color: {tk['text_primary']};
--background-color: {tk['bg_main']};
--secondary-background-color: {tk['bg_elevated']};
color-scheme: {color_scheme};
}}

.stMarkdown, .stMarkdown p, .stMarkdown li,
.stMarkdown h1, .stMarkdown h2, .stMarkdown h3, .stMarkdown h4 {{
color: var(--text-primary) !important;
}}

code, .stMarkdown code, .dt-notice-strip code {{
background-color: {code_bg} !important;
color: var(--dt-cyan) !important;
padding: 2px 6px !important;
border-radius: 4px !important;
font-family: var(--dt-mono) !important;
font-size: 0.84em !important;
border: 1px solid var(--border-color);
}}

.stMarkdown blockquote {{
border-left: 3px solid var(--dt-cyan);
background: var(--bg-card);
padding: 8px 12px;
border-radius: 0 8px 8px 0;
color: var(--text-muted) !important;
}}

header[data-testid="stHeader"] {{
background: transparent !important;
border-bottom: none !important;
height: 2.1rem !important;
}}

header[data-testid="stHeader"] button,
header[data-testid="stHeader"] svg {{
color: var(--text-primary) !important;
fill: currentColor;
}}

.block-container {{
padding-top: 1.45rem !important;
padding-bottom: 1.25rem !important;
max-width: 1480px;
}}

[data-testid="stVerticalBlock"] {{
gap: 0.48rem;
}}

/* Single-Row Unified Topbar Shell */
div[data-testid="stHorizontalBlock"]:has(.dt-topbar-anchor) {{
background: var(--bg-card);
border: 1px solid var(--border-color);
border-radius: var(--dt-radius);
padding: 7px 12px;
box-shadow: var(--dt-shadow);
gap: 0.4rem !important;
align-items: center !important;
}}

.dt-widget-micro-label {{
color: var(--text-muted);
font-size: 0.73rem;
font-weight: 600;
letter-spacing: 0.02em;
margin-bottom: 4px;
line-height: 1.2;
}}

/* Popover Button & Popover Body Dark/Light parity (Streamlit 1.65 React Aria) */
html body .stApp div[data-testid="stPopover"] button[data-testid="stPopoverButton"],
html body .stApp div[data-testid="stPopover"] button {{
background-color: var(--bg-card) !important;
color: var(--text-primary) !important;
border: 1px solid var(--border-strong) !important;
border-radius: 8px !important;
min-height: 36px !important;
font-size: 0.77rem !important;
font-weight: 600 !important;
white-space: nowrap !important;
box-shadow: var(--dt-shadow);
}}

html body .stApp div[data-testid="stPopover"] button[data-testid="stPopoverButton"] *,
html body .stApp div[data-testid="stPopover"] button * {{
color: inherit !important;
}}

html body .stApp div[data-testid="stPopover"] button[data-testid="stPopoverButton"]:hover,
html body .stApp div[data-testid="stPopover"] button:hover {{
border-color: var(--dt-cyan) !important;
color: var(--dt-cyan) !important;
background-color: {tk['cyan_bg']} !important;
}}

div[data-testid="stPopoverBody"],
div[data-testid="stPopoverBody"] > div {{
background-color: {popover_bg} !important;
color: var(--text-primary) !important;
border-color: var(--border-strong) !important;
border-radius: var(--dt-radius) !important;
}}

div[data-testid="stPopoverBody"] p,
div[data-testid="stPopoverBody"] span,
div[data-testid="stPopoverBody"] label,
div[data-testid="stSlider"] label p,
div[data-testid="stSlider"] [data-testid="stThumbValue"],
div[data-testid="stSlider"] [data-testid="stThumbValue"] *,
div[data-testid="stPopoverBody"] [data-testid="stSlider"] label,
div[data-testid="stPopoverBody"] [data-testid="stSlider"] span {{
color: var(--text-primary) !important;
}}

div[data-testid="stSlider"] [data-testid="stTickBarMin"],
div[data-testid="stSlider"] [data-testid="stTickBarMax"],
div[data-testid="stSlider"] [data-testid="stTickBarMin"] *,
div[data-testid="stSlider"] [data-testid="stTickBarMax"] * {{
color: var(--text-muted) !important;
}}

/* Toggle / Switch Track Dark/Light parity */
div[data-testid="stCheckbox"] label:has(input[role="switch"]) > div:first-of-type,
label[data-baseweb="checkbox"]:has(input[role="switch"]) > div:first-child {{
background-color: {"#CBD5E1" if is_light else "#334155"} !important;
border: 1px solid var(--border-strong) !important;
}}

div[data-testid="stCheckbox"] label:has(input[role="switch"]:checked) > div:first-of-type,
label[data-baseweb="checkbox"]:has(input[role="switch"]:checked) > div:first-child {{
background-color: var(--dt-cyan) !important;
border-color: var(--dt-cyan) !important;
}}

/* Dialog / Expanded Chart Modal & FullScreenFrame Dark/Light parity (portal sits outside .stApp) */
html body div[data-testid="stDialog"] > div,
html body div[data-testid="stDialog"] section[role="dialog"],
html body div[data-testid="stDialog"] div[role="dialog"],
html body div[data-testid="stDialog"] [role="dialog"] > div,
html body div[data-baseweb="modal"] [role="dialog"],
html body div[data-baseweb="modal"] [role="dialog"] > div,
html body [role="dialog"] header,
html body [role="dialog"] [data-testid="stDialogHeader"],
html body [data-testid="stFullScreenFrame"],
html body [data-testid="stFullScreenFrame"]:fullscreen,
html body [data-testid="stFullScreenFrame"]:-webkit-full-screen,
html body div:has(> [data-testid="stFullScreenFrame"]):fullscreen {{
background-color: {tk['bg_card']} !important;
color: {tk['text_primary']} !important;
border-color: {tk['border_strong']} !important;
}}

html body div[data-testid="stDialog"] > div,
html body [role="dialog"] {{
border: 1px solid {tk['border_strong']} !important;
border-radius: var(--dt-radius) !important;
box-shadow: var(--dt-shadow) !important;
}}

html body [role="dialog"] h1,
html body [role="dialog"] h2,
html body [role="dialog"] h3,
html body [role="dialog"] h4,
html body [role="dialog"] p,
html body [role="dialog"] span,
html body [role="dialog"] label {{
color: {tk['text_primary']} !important;
}}

html body [role="dialog"] button[aria-label="Close"],
html body [role="dialog"] button[aria-label="Close"] svg {{
color: {tk['text_muted']} !important;
stroke: {tk['text_muted']} !important;
fill: currentColor !important;
background: transparent !important;
}}

html body [role="dialog"] button[aria-label="Close"]:hover,
html body [role="dialog"] button[aria-label="Close"]:hover svg {{
color: {tk['text_primary']} !important;
stroke: {tk['text_primary']} !important;
}}

.dt-threshold-strip {{
display: flex;
flex-wrap: nowrap;
align-items: center;
gap: 5px;
min-height: 36px;
overflow-x: auto;
}}

.dt-threshold-chip {{
font-family: var(--dt-mono);
font-size: 0.68rem;
font-variant-numeric: tabular-nums;
color: var(--text-muted);
background: var(--bg-elevated);
border: 1px solid var(--border-color);
border-radius: 6px;
padding: 4px 6px;
white-space: nowrap;
}}

.dt-tab4-grid {{
display: grid;
grid-template-columns: repeat(3, minmax(0, 1fr));
gap: 12px;
margin-bottom: 10px;
}}

@media (max-width: 960px) {{
.dt-tab4-grid {{
grid-template-columns: 1fr;
}}
}}

.dt-tab4-card {{
background: var(--bg-card);
border: 1px solid var(--border-color);
border-radius: var(--dt-radius);
padding: 15px 16px;
box-shadow: var(--dt-shadow);
}}

.dt-tab4-title {{
font-size: 0.86rem;
font-weight: 700;
margin-bottom: 6px;
}}

.dt-tab4-body {{
font-size: 0.80rem;
color: var(--text-muted);
line-height: 1.5;
}}

/* Hide unused left sidebar completely so terminal claims 100% horizontal space */
section[data-testid="stSidebar"],
div[data-testid="stSidebarCollapsedControl"],
button[data-testid="stExpandSidebarButton"] {{
display: none !important;
}}

/* Selectbox & TextInput high-specificity overrides (Streamlit 1.65 React Aria + BaseWeb) */
html body .stApp div[data-testid="stSelectbox"] .react-aria-ComboBox > div[role="group"],
html body .stApp div[data-testid="stSelectbox"] div[data-baseweb="select"] > div,
html body .stApp div[data-testid="stSelectbox"] div[data-baseweb="select"] > div > div,
html body .stApp div[data-baseweb="select"] > div,
html body .stApp div[data-baseweb="select"] > div > div,
html body .stApp div[data-baseweb="input"],
html body .stApp div[data-baseweb="input"] > div,
html body .stApp div[data-baseweb="base-input"],
html body .stApp div[data-baseweb="base-input"] > div,
html body .stApp div[data-testid="stTextInputRootElement"],
html body .stApp div[data-testid="stTextInputRootElement"] > div {{
background-color: {input_bg} !important;
color: var(--text-primary) !important;
border-color: var(--border-strong) !important;
border-radius: 8px !important;
}}

html body .stApp div[data-testid="stSelectbox"] .react-aria-ComboBox > div[role="group"],
html body .stApp div[data-testid="stSelectbox"] div[data-baseweb="select"] > div,
html body .stApp div[data-testid="stTextInputRootElement"] {{
min-height: 36px !important;
border: 1px solid var(--border-strong) !important;
}}

html body .stApp div[data-testid="stSelectbox"] input,
html body .stApp div[data-baseweb="select"] span,
html body .stApp div[data-baseweb="select"] div,
html body .stApp div[data-baseweb="select"] input,
html body .stApp div[data-baseweb="input"] input,
html body .stApp div[data-testid="stTextInputRootElement"] input {{
color: var(--text-primary) !important;
-webkit-text-fill-color: var(--text-primary) !important;
background-color: transparent !important;
font-size: 0.80rem !important;
}}

html body .stApp div[data-testid="stSelectbox"] .react-aria-ComboBox button {{
background-color: transparent !important;
color: var(--text-muted) !important;
border: none !important;
}}

html body .stApp div[data-testid="stTextInputRootElement"]:has(input:disabled),
html body .stApp div[data-baseweb="base-input"]:has(input:disabled),
html body .stApp input:disabled {{
background-color: {disabled_bg} !important;
color: var(--text-primary) !important;
-webkit-text-fill-color: var(--text-primary) !important;
opacity: 1 !important;
}}

html body .stApp div[data-testid="stSelectbox"] svg,
html body .stApp div[data-baseweb="select"] svg {{
color: var(--text-muted) !important;
fill: currentColor !important;
}}

div.react-aria-Popover,
div[data-testid="stSelectboxVirtualDropdown"],
div[data-baseweb="popover"],
[role="listbox"] {{
background-color: {popover_bg} !important;
border: 1px solid var(--border-strong) !important;
border-radius: 8px !important;
}}

[role="listbox"] [role="option"],
[role="listbox"] [role="option"] * {{
color: var(--text-primary) !important;
background-color: {popover_bg} !important;
}}

[role="listbox"] [role="option"]:hover,
[role="listbox"] [role="option"][aria-selected="true"],
[role="listbox"] [role="option"][data-selected="true"],
[role="listbox"] [role="option"][aria-selected="true"] *,
[role="listbox"] [role="option"][data-selected="true"] * {{
background-color: {seg_track_bg} !important;
color: var(--dt-cyan) !important;
}}

label[data-testid="stWidgetLabel"] p,
.stRadio label,
.stCheckbox label {{
color: var(--text-muted) !important;
font-size: 0.73rem !important;
font-weight: 600 !important;
letter-spacing: 0.02em;
}}

div[role="radiogroup"] label p {{
color: var(--text-primary) !important;
font-size: 0.80rem !important;
}}

/* Segmented controls & Button Groups (keep outer wrapper clean; style ONLY inner radiogroup track) */
div[data-testid="stSegmentedControl"],
div[data-testid="stButtonGroup"] {{
background: transparent !important;
border: none !important;
padding: 0 !important;
width: 100% !important;
}}

div[data-testid="stSegmentedControl"] > div[role="radiogroup"],
div[data-testid="stButtonGroup"] > div[role="radiogroup"],
div[data-baseweb="button-group"] {{
background-color: {seg_track_bg} !important;
border: 1px solid var(--border-strong) !important;
border-radius: 8px !important;
padding: 3px !important;
gap: 3px !important;
display: flex !important;
flex-wrap: nowrap !important;
width: 100% !important;
}}

div[data-testid="stSegmentedControl"] button,
div[data-testid="stButtonGroup"] button,
div[data-baseweb="button-group"] button,
button[data-variant="segmented_control"],
button[data-testid="stBaseButton-segmented_control"] {{
background-color: transparent !important;
color: var(--text-muted) !important;
border: 1px solid transparent !important;
border-radius: 6px !important;
font-family: var(--dt-sans) !important;
font-size: 0.72rem !important;
font-weight: 600 !important;
padding: 3px 6px !important;
min-height: 28px !important;
flex: 1 1 auto !important;
min-width: fit-content !important;
white-space: nowrap !important;
}}

div[data-testid="stSegmentedControl"] button *,
div[data-testid="stButtonGroup"] button *,
div[data-baseweb="button-group"] button *,
button[data-variant="segmented_control"] *,
button[data-testid="stBaseButton-segmented_control"] * {{
color: inherit !important;
}}

div[data-testid="stSegmentedControl"] button:hover,
div[data-testid="stButtonGroup"] button:hover,
div[data-baseweb="button-group"] button:hover,
button[data-variant="segmented_control"]:hover,
button[data-testid="stBaseButton-segmented_control"]:hover {{
color: var(--text-primary) !important;
background-color: rgba(148, 163, 184, 0.14) !important;
}}

button[data-testid="stBaseButton-segmented_controlActive"],
div[data-testid="stSegmentedControl"] button[aria-checked="true"],
div[data-testid="stSegmentedControl"] button[aria-pressed="true"],
div[data-testid="stSegmentedControl"] button[data-selected="true"],
div[data-testid="stButtonGroup"] button[aria-checked="true"],
div[data-testid="stButtonGroup"] button[aria-pressed="true"],
div[data-testid="stButtonGroup"] button[data-selected="true"],
div[data-baseweb="button-group"] button[aria-checked="true"],
div[data-baseweb="button-group"] button[aria-pressed="true"] {{
background-color: {seg_active_bg} !important;
color: var(--dt-cyan) !important;
border: 1px solid var(--border-strong) !important;
box-shadow: var(--dt-shadow) !important;
border-radius: 6px !important;
}}

button[data-testid="stBaseButton-segmented_controlActive"] *,
div[data-testid="stButtonGroup"] button[aria-checked="true"] *,
div[data-testid="stButtonGroup"] button[data-selected="true"] * {{
color: var(--dt-cyan) !important;
}}

/* Standard Buttons */
.stButton > button,
button[data-testid="stBaseButton-secondary"] {{
background-color: var(--bg-card) !important;
color: var(--text-primary) !important;
border: 1px solid var(--border-strong) !important;
border-radius: 8px !important;
min-height: 36px !important;
font-family: var(--dt-mono) !important;
font-size: 0.77rem !important;
font-weight: 600 !important;
white-space: nowrap !important;
cursor: pointer;
box-shadow: var(--dt-shadow);
transition: border-color 150ms ease, background-color 150ms ease;
}}

.stButton > button *,
button[data-testid="stBaseButton-secondary"] * {{
color: var(--text-primary) !important;
}}

.stButton > button:hover,
button[data-testid="stBaseButton-secondary"]:hover {{
border-color: var(--dt-cyan) !important;
background-color: {tk['cyan_bg']} !important;
color: var(--dt-cyan) !important;
}}

.stButton > button:hover *,
button[data-testid="stBaseButton-secondary"]:hover * {{
color: var(--dt-cyan) !important;
}}

/* Expander Light/Dark parity */
html body .stApp div[data-testid="stExpander"],
html body .stApp div[data-testid="stExpander"] details,
html body .stApp div[data-testid="stExpander"] details > summary {{
background-color: var(--bg-card) !important;
color: var(--text-primary) !important;
border-color: var(--border-color) !important;
border-radius: var(--dt-radius) !important;
}}

html body .stApp div[data-testid="stExpander"] {{
border: 1px solid var(--border-color) !important;
box-shadow: var(--dt-shadow);
}}

html body .stApp div[data-testid="stExpander"] summary *,
html body .stApp div[data-testid="stExpander"] summary svg {{
color: var(--text-primary) !important;
fill: currentColor !important;
font-weight: 600;
font-size: 0.84rem;
}}

html body .stApp div[data-testid="stExpander"] summary:hover {{
background-color: var(--bg-elevated) !important;
}}

/* Tabs Light/Dark parity (Streamlit 1.65 div[data-testid="stTab"][role="tab"] + legacy button[role="tab"]) */
html body .stApp div[data-testid="stTabs"] [role="tablist"],
html body .stApp div[data-testid="stTabs"] [data-baseweb="tab-list"] {{
gap: 4px;
border-bottom: 1px solid var(--border-color);
background: transparent !important;
}}

html body .stApp div[data-testid="stTabs"] [role="tab"],
html body .stApp div[data-testid="stTabs"] [role="tab"] *,
html body .stApp div[data-testid="stTabs"] [data-testid="stTab"],
html body .stApp div[data-testid="stTabs"] [data-testid="stTab"] * {{
font-size: 0.80rem !important;
font-weight: 600 !important;
color: var(--text-muted) !important;
background: transparent !important;
}}

html body .stApp div[data-testid="stTabs"] [role="tab"] {{
padding: 8px 12px !important;
border-radius: 8px 8px 0 0;
border-bottom: 2px solid transparent !important;
transition: color 150ms ease, background-color 150ms ease, border-color 150ms ease;
}}

html body .stApp div[data-testid="stTabs"] [role="tab"]:hover,
html body .stApp div[data-testid="stTabs"] [role="tab"]:hover * {{
color: var(--text-primary) !important;
background-color: var(--bg-elevated) !important;
}}

html body .stApp div[data-testid="stTabs"] [role="tab"][aria-selected="true"],
html body .stApp div[data-testid="stTabs"] [role="tab"][aria-selected="true"] *,
html body .stApp div[data-testid="stTabs"] [role="tab"][data-selected="true"],
html body .stApp div[data-testid="stTabs"] [role="tab"][data-selected="true"] * {{
color: var(--dt-cyan) !important;
background: transparent !important;
}}

html body .stApp div[data-testid="stTabs"] [role="tab"][aria-selected="true"],
html body .stApp div[data-testid="stTabs"] [role="tab"][data-selected="true"] {{
border-bottom: 2px solid var(--dt-cyan) !important;
}}

html body .stApp div[data-testid="stTabs"] [data-baseweb="tab-highlight"] {{
background-color: var(--dt-cyan) !important;
}}

html body .stApp div[data-testid="stTabs"] button[aria-label*="Scroll"],
html body .stApp div[data-testid="stTabs"] button[aria-label*="scroll"] {{
background: var(--bg-main) !important;
color: var(--text-primary) !important;
}}

/* Glide Data Grid variables for large st.dataframe logs */
html body .stApp div[data-testid="stDataFrame"] {{
--gdg-bg-cell: {tk['bg_card']};
--gdg-bg-cell-medium: {tk['bg_elevated']};
--gdg-bg-header: {tk['bg_elevated']};
--gdg-bg-header-has-focus: {tk['bg_elevated']};
--gdg-bg-header-hovered: {tk['bg_hover']};
--gdg-text-dark: {tk['text_primary']};
--gdg-text-medium: {tk['text_muted']};
--gdg-text-light: {tk['text_dim']};
--gdg-text-header: {tk['text_primary']};
--gdg-border-color: {gdg_border};
--gdg-horizontal-border-color: {gdg_border};
border: 1px solid var(--border-color);
border-radius: 8px;
overflow: hidden;
}}

.dt-utility-tag {{
font-family: var(--dt-mono);
font-size: 0.73rem;
font-variant-numeric: tabular-nums;
color: var(--text-muted);
display: inline-flex;
align-items: center;
gap: 6px;
}}

/* Topbar */
.dt-topbar {{
display: flex;
flex-wrap: wrap;
align-items: center;
justify-content: space-between;
gap: 10px 14px;
background: var(--bg-card);
border: 1px solid var(--border-color);
border-radius: var(--dt-radius);
padding: 11px 16px;
box-shadow: var(--dt-shadow);
}}

.dt-topbar-left {{
display: flex;
flex-wrap: wrap;
align-items: center;
gap: 10px;
min-width: 0;
}}

.dt-brand-icon {{
display: inline-flex;
align-items: center;
justify-content: center;
width: 34px;
height: 34px;
border-radius: 8px;
background: {tk['cyan_bg']};
color: var(--dt-cyan);
border: 1px solid rgba(6, 182, 212, 0.28);
flex-shrink: 0;
}}

.dt-title-wrap {{
display: flex;
flex-direction: column;
gap: 2px;
min-width: 0;
}}

.dt-title {{
font-size: 1.00rem;
font-weight: 700;
color: var(--text-primary);
letter-spacing: -0.015em;
line-height: 1.25;
margin: 0;
}}

.dt-subtitle {{
font-size: 0.74rem;
color: var(--text-muted);
line-height: 1.25;
}}

.dt-ticker-pill {{
font-family: var(--dt-mono);
font-size: 0.73rem;
font-weight: 600;
font-variant-numeric: tabular-nums;
color: var(--dt-cyan);
background: {tk['cyan_bg']};
border: 1px solid rgba(6, 182, 212, 0.26);
border-radius: 6px;
padding: 4px 9px;
white-space: nowrap;
}}

.dt-badge {{
display: inline-flex;
align-items: center;
gap: 6px;
font-family: var(--dt-mono);
font-size: 0.72rem;
font-weight: 600;
font-variant-numeric: tabular-nums;
border-radius: 999px;
padding: 4px 10px;
white-space: nowrap;
border: 1px solid transparent;
}}

.dt-dot {{
width: 7px;
height: 7px;
border-radius: 50%;
display: inline-block;
flex-shrink: 0;
}}

.dt-topbar-right {{
display: flex;
flex-wrap: wrap;
align-items: center;
gap: 8px;
}}

.dt-tz-chip {{
font-family: var(--dt-mono);
font-size: 0.72rem;
font-variant-numeric: tabular-nums;
color: var(--text-muted);
background: var(--bg-elevated);
border: 1px solid var(--border-color);
border-radius: 999px;
padding: 4px 10px;
white-space: nowrap;
}}

.dt-notice-strip {{
display: flex;
flex-wrap: wrap;
align-items: center;
justify-content: space-between;
gap: 10px;
padding: 7px 12px;
border-radius: 8px;
font-size: 0.78rem;
line-height: 1.35;
border: 1px solid var(--border-color);
background: var(--bg-card);
color: var(--text-muted);
box-shadow: var(--dt-shadow);
}}

/* KPI Grid */
.dt-kpi-grid {{
display: grid;
grid-template-columns: repeat(4, minmax(0, 1fr));
gap: 12px;
margin: 2px 0;
}}

@media (max-width: 1024px) {{
.dt-kpi-grid {{
grid-template-columns: repeat(2, minmax(0, 1fr));
}}
}}

@media (max-width: 560px) {{
.dt-kpi-grid {{
grid-template-columns: 1fr;
}}
}}

.dt-kpi-card {{
background: var(--bg-card);
border: 1px solid var(--border-color);
border-radius: var(--dt-radius);
padding: 13px 14px;
box-shadow: var(--dt-shadow);
min-width: 0;
transition: border-color 150ms ease, background-color 150ms ease;
}}

.dt-kpi-card:hover {{
border-color: var(--border-strong);
background: var(--bg-hover);
}}

.dt-kpi-label {{
font-size: 0.70rem;
font-weight: 600;
letter-spacing: 0.05em;
text-transform: uppercase;
color: var(--text-muted);
margin-bottom: 5px;
white-space: nowrap;
overflow: hidden;
text-overflow: ellipsis;
}}

.dt-kpi-value {{
font-family: var(--dt-mono);
font-size: 1.54rem;
font-weight: 700;
font-variant-numeric: tabular-nums;
letter-spacing: -0.02em;
line-height: 1.15;
color: var(--text-primary);
margin-bottom: 8px;
white-space: nowrap;
}}

.dt-kpi-pill {{
display: inline-flex;
align-items: center;
gap: 6px;
max-width: 100%;
padding: 3px 9px;
border-radius: 999px;
font-family: var(--dt-sans);
font-size: 0.72rem;
font-weight: 600;
line-height: 1.3;
}}

.dt-kpi-pill-text {{
overflow: hidden;
text-overflow: ellipsis;
white-space: nowrap;
}}

/* Regime Banner */
.dt-regime-banner {{
display: flex;
flex-wrap: wrap;
align-items: center;
justify-content: space-between;
gap: 12px;
background: var(--bg-card);
border: 1px solid var(--border-color);
border-left-width: 4px;
border-radius: var(--dt-radius);
padding: 11px 16px;
box-shadow: var(--dt-shadow);
}}

.dt-regime-main {{
display: flex;
flex-direction: column;
gap: 3px;
min-width: 240px;
flex: 1 1 420px;
}}

.dt-regime-head {{
display: flex;
align-items: center;
flex-wrap: wrap;
gap: 8px;
}}

.dt-regime-kicker {{
font-size: 0.69rem;
font-weight: 700;
letter-spacing: 0.06em;
text-transform: uppercase;
color: var(--text-muted);
}}

.dt-regime-title {{
font-size: 0.96rem;
font-weight: 700;
line-height: 1.25;
}}

.dt-regime-desc {{
font-size: 0.80rem;
color: var(--text-muted);
line-height: 1.38;
}}

.dt-regime-metrics {{
display: flex;
align-items: center;
gap: 8px;
flex-wrap: wrap;
}}

.dt-score-pill {{
font-family: var(--dt-mono);
font-size: 0.77rem;
font-weight: 700;
font-variant-numeric: tabular-nums;
padding: 5px 11px;
border-radius: 999px;
background: var(--bg-elevated);
border: 1px solid var(--border-color);
white-space: nowrap;
}}

.dt-alert-row {{
display: flex;
flex-wrap: wrap;
gap: 8px;
margin-top: 4px;
width: 100%;
}}

.dt-alert-chip {{
display: inline-flex;
align-items: center;
gap: 6px;
font-size: 0.75rem;
line-height: 1.3;
padding: 4px 10px;
border-radius: 6px;
border: 1px solid transparent;
}}

/* Chart & Section Cards + Unclipped ElementToolbar / Fullscreen */
div[data-testid="stPlotlyChart"] {{
background: var(--bg-card);
border: 1px solid var(--border-color);
border-radius: var(--dt-radius);
padding: 10px 14px;
box-shadow: var(--dt-shadow);
overflow: visible !important;
position: relative;
}}

div[data-testid="stPlotlyChart"]:fullscreen,
div[data-testid="stPlotlyChart"]:-webkit-full-screen {{
background: var(--bg-card) !important;
padding: 18px !important;
width: 100vw !important;
height: 100vh !important;
}}

div[data-testid="stElementToolbar"] {{
background: var(--bg-elevated) !important;
border: 1px solid var(--border-strong) !important;
border-radius: 7px !important;
box-shadow: var(--dt-shadow) !important;
z-index: 30 !important;
top: 6px !important;
right: 8px !important;
}}

div[data-testid="stElementToolbar"] button,
div[data-testid="stElementToolbar"] svg {{
color: var(--text-primary) !important;
fill: currentColor !important;
background: transparent !important;
}}

div[data-testid="stElementToolbar"] button:hover {{
background: {tk['cyan_bg']} !important;
color: var(--dt-cyan) !important;
}}

.js-plotly-plot .plotly .modebar {{
top: 2px !important;
right: 6px !important;
background: transparent !important;
border: none !important;
padding: 0 !important;
overflow: visible !important;
}}

.js-plotly-plot .plotly .modebar-group {{
background: transparent !important;
overflow: visible !important;
}}

.js-plotly-plot .plotly .modebar-btn path {{
fill: var(--text-muted) !important;
}}

.js-plotly-plot .plotly .modebar-btn:hover path,
.js-plotly-plot .plotly .modebar-btn.active path {{
fill: var(--dt-cyan) !important;
}}

.dt-panel-header {{
display: flex;
flex-wrap: wrap;
align-items: center;
justify-content: space-between;
gap: 8px;
padding: 2px 2px 4px 2px;
margin-bottom: 2px;
position: relative;
z-index: 1;
}}

/* Compact Expand-Chart Button */
div[data-testid="stHorizontalBlock"]:has(.dt-chart-header-anchor) {{
align-items: center !important;
margin-bottom: 2px !important;
}}

div[data-testid="stHorizontalBlock"]:has(.dt-chart-header-anchor) .stButton > button {{
min-height: 28px !important;
padding: 2px 10px !important;
font-size: 0.73rem !important;
}}

.dt-panel-title {{
font-size: 0.86rem;
font-weight: 600;
color: var(--text-primary);
letter-spacing: -0.01em;
}}

.dt-panel-meta {{
font-family: var(--dt-mono);
font-size: 0.71rem;
font-variant-numeric: tabular-nums;
color: var(--text-muted);
}}

/* Order Book Ladder Card */
.dt-ob-card {{
background: var(--bg-card);
border: 1px solid var(--border-color);
border-radius: var(--dt-radius);
padding: 10px 12px;
box-shadow: var(--dt-shadow);
}}

.dt-ob-head {{
display: grid;
grid-template-columns: 36px 1fr 78px;
font-size: 0.69rem;
font-weight: 600;
text-transform: uppercase;
letter-spacing: 0.04em;
color: var(--text-muted);
padding-bottom: 5px;
border-bottom: 1px solid var(--border-color);
margin-bottom: 5px;
}}

.dt-ob-row {{
position: relative;
display: grid;
grid-template-columns: 36px 1fr 78px;
align-items: center;
padding: 4px 6px;
border-radius: 5px;
margin-bottom: 2px;
font-family: var(--dt-mono);
font-size: 0.77rem;
font-variant-numeric: tabular-nums;
overflow: hidden;
}}

.dt-ob-bar {{
position: absolute;
top: 0;
bottom: 0;
right: 0;
border-radius: 4px;
pointer-events: none;
z-index: 0;
}}

.dt-ob-cell {{
position: relative;
z-index: 1;
}}

.dt-ob-spread {{
display: flex;
align-items: center;
justify-content: space-between;
background: var(--bg-elevated);
border: 1px solid var(--border-color);
border-radius: 6px;
padding: 4px 8px;
margin: 5px 0;
font-family: var(--dt-mono);
font-size: 0.72rem;
font-variant-numeric: tabular-nums;
color: var(--text-muted);
}}

/* Simulator Card */
.dt-sim-box {{
background: var(--bg-card);
border: 1px solid var(--border-color);
border-radius: var(--dt-radius);
padding: 11px 13px;
box-shadow: var(--dt-shadow);
}}

.dt-sim-grid {{
display: grid;
grid-template-columns: repeat(2, minmax(0, 1fr));
gap: 8px;
}}

.dt-sim-stat {{
background: var(--bg-elevated);
border: 1px solid var(--border-color);
border-radius: 8px;
padding: 9px 10px;
min-width: 0;
}}

.dt-sim-stat-label {{
font-size: 0.68rem;
font-weight: 600;
color: var(--text-muted);
text-transform: uppercase;
letter-spacing: 0.03em;
margin-bottom: 3px;
white-space: nowrap;
overflow: hidden;
text-overflow: ellipsis;
}}

.dt-sim-stat-val {{
font-family: var(--dt-mono);
font-size: 0.96rem;
font-weight: 700;
font-variant-numeric: tabular-nums;
color: var(--text-primary);
white-space: nowrap;
}}

.dt-sim-stat-sub {{
font-family: var(--dt-mono);
font-size: 0.70rem;
font-variant-numeric: tabular-nums;
color: var(--text-muted);
margin-top: 2px;
line-height: 1.3;
}}

/* Themed HTML Table (replaces dark canvas st.dataframe on compact tables) */
.dt-table-wrap {{
background: var(--bg-card);
border: 1px solid var(--border-color);
border-radius: var(--dt-radius);
overflow-x: auto;
box-shadow: var(--dt-shadow);
}}

.dt-table {{
width: 100%;
border-collapse: collapse;
font-size: 0.79rem;
color: var(--text-primary);
}}

.dt-table th {{
background: var(--bg-elevated);
color: var(--text-muted);
font-size: 0.71rem;
font-weight: 600;
text-transform: uppercase;
letter-spacing: 0.03em;
text-align: left;
padding: 8px 10px;
border-bottom: 1px solid var(--border-color);
white-space: nowrap;
}}

.dt-table td {{
padding: 7px 10px;
border-bottom: 1px solid var(--border-color);
color: var(--text-primary);
}}

.dt-table tr:last-child td {{
border-bottom: none;
}}

.dt-table tr:hover td {{
background: var(--bg-hover);
}}

.dt-table td.dt-num,
.dt-table th.dt-num {{
font-family: var(--dt-mono);
font-variant-numeric: tabular-nums;
text-align: right;
white-space: nowrap;
}}

/* Native Streamlit metrics, alerts, focus */
html body .stApp div[data-testid="stMetric"] {{
background: var(--bg-card);
border: 1px solid var(--border-color);
border-radius: var(--dt-radius);
padding: 10px 12px;
box-shadow: var(--dt-shadow);
}}

html body .stApp [data-testid="stMetricLabel"],
html body .stApp [data-testid="stMetricLabel"] *,
html body .stApp [data-testid="stMetricLabel"] p {{
color: var(--text-muted) !important;
font-size: 0.75rem !important;
font-weight: 600 !important;
}}

html body .stApp [data-testid="stMetricValue"],
html body .stApp [data-testid="stMetricValue"] * {{
font-family: var(--dt-mono) !important;
font-variant-numeric: tabular-nums;
font-size: 1.48rem !important;
color: var(--text-primary) !important;
}}

html body .stApp div[data-testid="stAlert"] {{
background: var(--bg-card) !important;
border: 1px solid var(--border-color) !important;
border-radius: var(--dt-radius) !important;
color: var(--text-primary) !important;
}}

html body .stApp div[data-testid="stAlert"] p {{
color: var(--text-primary) !important;
}}

html body .stApp div[data-testid="stCaptionContainer"],
html body .stApp div[data-testid="stCaptionContainer"] * {{
color: var(--text-muted) !important;
}}

div[data-testid="stTabs"] button[role="tab"]:focus-visible,
button:focus-visible {{
outline: 2px solid var(--dt-cyan) !important;
outline-offset: 2px !important;
}}

.dt-footer {{
margin-top: 12px;
padding: 10px 14px;
border-top: 1px solid var(--border-color);
display: flex;
flex-wrap: wrap;
align-items: center;
justify-content: space-between;
gap: 8px;
font-size: 0.75rem;
color: var(--text-muted);
}}

.dt-footer-mono {{
font-family: var(--dt-mono);
font-variant-numeric: tabular-nums;
color: var(--text-dim);
}}

@media (prefers-reduced-motion: reduce) {{
*, *::before, *::after {{
transition-duration: 0.01ms !important;
animation-duration: 0.01ms !important;
}}
}}
</style>
"""
    render_html(css)


def get_market_session_status(
    latest_ts=None,
    is_live_connected: bool = False,
    lang: str = "vi",
    theme: str = "Dark",
) -> dict:
    """Xác định trạng thái phiên giao dịch Việt Nam (ICT / UTC+7) theo ngôn ngữ & theme."""
    tk = get_tokens(theme)
    now_vn = datetime.now(VN_TZ)
    is_weekday = now_vn.weekday() < 5
    cur_t = now_vn.time()
    in_morning = time(9, 0) <= cur_t <= time(11, 30)
    in_afternoon = time(13, 0) <= cur_t <= time(14, 45)
    is_trading_hours = is_weekday and (in_morning or in_afternoon)

    if in_morning:
        session_name = t("session_morning", lang)
    elif in_afternoon:
        session_name = t("session_afternoon", lang)
    else:
        session_name = t("session_closed", lang)

    ts_parsed = pd.to_datetime(latest_ts) if latest_ts is not None else None
    ts_str = (
        ts_parsed.strftime("%d/%m %H:%M UTC+7")
        if ts_parsed is not None and pd.notna(ts_parsed)
        else "N/A"
    )

    if is_trading_hours and is_live_connected:
        return {
            "label": f"LIVE · {session_name}",
            "ts_label": ts_str,
            "color": tk["emerald"],
            "bg": tk["emerald_bg"],
            "border": "rgba(16, 185, 129, 0.35)",
            "is_open": True,
        }
    if is_trading_hours and not is_live_connected:
        return {
            "label": f"CACHED · {session_name}",
            "ts_label": ts_str,
            "color": tk["amber"],
            "bg": tk["amber_bg"],
            "border": "rgba(245, 158, 11, 0.35)",
            "is_open": True,
        }
    return {
        "label": session_name,
        "ts_label": ts_str,
        "color": tk["text_muted"],
        "bg": tk["bg_elevated"],
        "border": tk["border_strong"],
        "is_open": False,
    }


def get_primary_source_badge(
    sandbox_mode: bool,
    is_live_connected: bool,
    has_neo_saved: bool,
    is_real_data: bool,
    lang: str = "vi",
    theme: str = "Dark",
) -> Dict[str, str]:
    """Trả về nhãn hiển thị nguồn dữ liệu chuẩn hóa trên Topbar Terminal."""
    tk = get_tokens(theme)
    if sandbox_mode:
        return {
            "text": t("source_sandbox", lang),
            "bg": tk["cyan_bg"],
            "fg": tk["cyan"],
            "border": "rgba(6, 182, 212, 0.35)",
        }
    if is_live_connected:
        return {
            "text": t("source_neo_live", lang),
            "bg": tk["emerald_bg"],
            "fg": tk["emerald"],
            "border": "rgba(16, 185, 129, 0.35)",
        }
    if has_neo_saved:
        return {
            "text": t("source_neo_cached", lang),
            "bg": tk["emerald_bg"],
            "fg": tk["emerald"],
            "border": "rgba(16, 185, 129, 0.30)",
        }
    if is_real_data:
        return {
            "text": t("source_ssi_fallback", lang),
            "bg": tk["amber_bg"],
            "fg": tk["amber"],
            "border": "rgba(245, 158, 11, 0.35)",
        }
    return {
        "text": t("source_sandbox_fallback", lang),
        "bg": tk["amber_bg"],
        "fg": tk["amber"],
        "border": "rgba(245, 158, 11, 0.35)",
    }


def render_topbar_inline(
    market_status: Dict[str, Any],
    source_badge: Dict[str, str],
    future_symbol: str = "VN30F1M",
    underlying_symbol: str = "VN30",
    lang: str = "vi",
) -> None:
    """Hiển thị phần thông tin của Topbar 1 hàng (nằm chung shell với Sync / Theme / Lang)."""
    html = f"""
<div class="dt-topbar-anchor" style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:4px 6px;width:100%;">
<div class="dt-topbar-left" style="gap:5px;flex-wrap:nowrap;">
<span class="dt-brand-icon" style="width:24px;height:24px;">{_SVG_SHIELD}</span>
<div class="dt-title" style="font-size:0.83rem;white-space:nowrap;" title="{escape(t('app_subtitle', lang))}">{escape(t("app_title", lang))}</div>
<span class="dt-ticker-pill" style="padding:2px 6px;font-size:0.66rem;">{escape(underlying_symbol)} / {escape(future_symbol)}</span>
<span class="dt-badge" style="padding:2px 7px;font-size:0.66rem;background:{source_badge['bg']};color:{source_badge['fg']};border-color:{source_badge['border']};">
<span class="dt-dot" style="background:{source_badge['fg']};"></span>
{escape(source_badge['text'])}
</span>
</div>
<div class="dt-topbar-right" style="gap:5px;flex-wrap:nowrap;">
<span class="dt-tz-chip" style="padding:2px 7px;font-size:0.66rem;">{escape(market_status['ts_label'])}</span>
<span class="dt-badge" style="padding:2px 7px;font-size:0.66rem;background:{market_status['bg']};color:{market_status['color']};border-color:{market_status['border']};">
<span class="dt-dot" style="background:{market_status['color']};"></span>
{escape(market_status['label'])}
</span>
</div>
</div>
"""
    render_html(html)


def render_topbar(
    market_status: Dict[str, Any],
    source_badge: Dict[str, str],
    future_symbol: str = "VN30F1M",
    underlying_symbol: str = "VN30",
    lang: str = "vi",
) -> None:
    """Hiển thị Topbar gọn 1 hàng."""
    html = f"""
<div class="dt-topbar">
<div class="dt-topbar-left">
<span class="dt-brand-icon">{_SVG_SHIELD}</span>
<div class="dt-title-wrap">
<div class="dt-title">{escape(t("app_title", lang))}</div>
<div class="dt-subtitle">{escape(t("app_subtitle", lang))}</div>
</div>
<span class="dt-ticker-pill">{escape(underlying_symbol)} / {escape(future_symbol)}</span>
<span class="dt-badge" style="background:{source_badge['bg']};color:{source_badge['fg']};border-color:{source_badge['border']};">
<span class="dt-dot" style="background:{source_badge['fg']};"></span>
{escape(source_badge['text'])}
</span>
</div>
<div class="dt-topbar-right">
<span class="dt-tz-chip">{escape(t("updated_prefix", lang))}: {escape(market_status['ts_label'])}</span>
<span class="dt-badge" style="background:{market_status['bg']};color:{market_status['color']};border-color:{market_status['border']};">
<span class="dt-dot" style="background:{market_status['color']};"></span>
{escape(market_status['label'])}
</span>
</div>
</div>
"""
    render_html(html)


def _normalize_semantic_color(raw_color: str, risk_score: float, theme: str = "Dark") -> str:
    """Ánh xạ màu sắc trạng thái về bảng màu ngữ nghĩa Dark / Light Terminal."""
    tk = get_tokens(theme)
    if risk_score >= 65:
        return tk["red"]
    if risk_score >= 35:
        return tk["amber"]
    c = (raw_color or "").lower()
    if c in {"#d32f2f", "#ff4b4b"}:
        return tk["red"]
    if c in {"#f57c00", "#ffa000", "#fbc02d", "#ffa500"}:
        return tk["amber"]
    return tk["emerald"]


def render_regime_banner(risk_eval: Dict[str, Any], lang: str = "vi", theme: str = "Dark") -> None:
    """Khối tách riêng hiển thị Market Regime, Risk Score và các chip cảnh báo."""
    tk = get_tokens(theme)
    score = float(risk_eval["risk_score"])
    sem_color = _normalize_semantic_color(risk_eval.get("regime_color", ""), score, theme=theme)
    reg_text = translate_regime(risk_eval, lang=lang)
    alerts = risk_eval.get("alerts") or []

    alert_chips_html = ""
    if alerts:
        chips = []
        for alert in alerts[:3]:
            is_high = alert.get("level") in ("CRITICAL", "HIGH")
            c_fg = tk["red"] if is_high else tk["amber"]
            c_bg = tk["red_bg"] if is_high else tk["amber_bg"]
            c_bd = "rgba(239, 68, 68, 0.28)" if is_high else "rgba(245, 158, 11, 0.28)"
            msg = translate_alert(alert, lang=lang)
            chips.append(
                f'<span class="dt-alert-chip" style="color:{c_fg};background:{c_bg};border-color:{c_bd};">'
                f'{_SVG_ALERT} <b>{escape(str(alert.get("type", "")))}</b>: {escape(msg)}'
                f"</span>"
            )
        alert_chips_html = f'<div class="dt-alert-row">{"".join(chips)}</div>'

    html = f"""
<div class="dt-regime-banner" style="border-left-color:{sem_color};">
<div class="dt-regime-main">
<div class="dt-regime-head">
<span class="dt-regime-kicker">{escape(t("regime_kicker", lang))}</span>
<span class="dt-regime-title" style="color:{sem_color};">{escape(reg_text["label"])}</span>
</div>
<div class="dt-regime-desc">{escape(reg_text["description"])} · <i>{escape(t("guidance_prefix", lang))}:</i> {escape(reg_text["guidance"])}</div>
</div>
<div class="dt-regime-metrics">
<span class="dt-score-pill" style="color:{sem_color};border-color:{sem_color}44;">
{escape(t("risk_score_label", lang))}: {score:.1f}/100
</span>
<span class="dt-score-pill" style="color:{tk['text_muted']};">
{escape(t("alerts_count_label", lang))}: {len(alerts)}
</span>
</div>
{alert_chips_html}
</div>
"""
    render_html(html)


def render_kpi_cards(
    basis: float,
    z_basis: float,
    spread: float,
    obi: float,
    dte: int,
    fair_basis: float,
    z_threshold: float = 2.0,
    spread_threshold: float = 0.08,
    obi_threshold: float = 0.6,
    lang: str = "vi",
    theme: str = "Dark",
) -> None:
    """4 thẻ KPI gọn kiểu shadcn Card: nhãn ngắn + số lớn tabular-nums + pill trạng thái 1 dòng."""
    tk = get_tokens(theme)

    if basis >= 0:
        basis_color, basis_bg = tk["emerald"], tk["emerald_bg"]
    else:
        basis_color, basis_bg = tk["amber"], tk["amber_bg"]
    basis_status = t("kpi_basis_status", lang, fair=fair_basis, dte=dte)

    abs_z = abs(z_basis)
    if abs_z >= z_threshold:
        z_color, z_bg = tk["red"], tk["red_bg"]
        z_status = t("kpi_z_extreme", lang, th=z_threshold)
    elif abs_z >= 1.5:
        z_color, z_bg = tk["amber"], tk["amber_bg"]
        z_status = t("kpi_z_stretch", lang)
    else:
        z_color, z_bg = tk["emerald"], tk["emerald_bg"]
        z_status = t("kpi_z_normal", lang)

    if spread >= spread_threshold:
        sp_color, sp_bg = tk["red"], tk["red_bg"]
        sp_status = t("kpi_spread_shock", lang)
    elif spread >= spread_threshold * 0.65:
        sp_color, sp_bg = tk["amber"], tk["amber_bg"]
        sp_status = t("kpi_spread_wide", lang)
    else:
        sp_color, sp_bg = tk["emerald"], tk["emerald_bg"]
        sp_status = t("kpi_spread_normal", lang)

    abs_obi = abs(obi)
    if abs_obi >= obi_threshold:
        obi_color, obi_bg = tk["red"], tk["red_bg"]
        obi_status = t("kpi_obi_buy_dom", lang) if obi > 0 else t("kpi_obi_sell_dom", lang)
    elif obi > 0.15:
        obi_color, obi_bg = tk["emerald"], tk["emerald_bg"]
        obi_status = t("kpi_obi_buy_tilt", lang)
    elif obi < -0.15:
        obi_color, obi_bg = tk["amber"], tk["amber_bg"]
        obi_status = t("kpi_obi_sell_tilt", lang)
    else:
        obi_color, obi_bg = tk["cyan"], tk["cyan_bg"]
        obi_status = t("kpi_obi_balanced", lang)

    cards = [
        (t("kpi_basis_label", lang), f"{basis:+.2f} pt", basis_status, basis_color, basis_bg),
        (t("kpi_z_label", lang), f"{z_basis:+.2f} σ", z_status, z_color, z_bg),
        (t("kpi_spread_label", lang), f"{spread:.3f}%", sp_status, sp_color, sp_bg),
        (t("kpi_obi_label", lang), f"{obi:+.2f}", obi_status, obi_color, obi_bg),
    ]

    html_cards = []
    for label, value, status, color, bg in cards:
        html_cards.append(
            f'<div class="dt-kpi-card">'
            f'<div class="dt-kpi-label">{escape(label)}</div>'
            f'<div class="dt-kpi-value">{escape(value)}</div>'
            f'<div class="dt-kpi-pill" style="color:{color};background:{bg};">'
            f'<span class="dt-dot" style="background:{color};"></span>'
            f'<span class="dt-kpi-pill-text">{escape(status)}</span>'
            f'</div>'
            f'</div>'
        )

    render_html(f'<div class="dt-kpi-grid">{"".join(html_cards)}</div>')


def _apply_plotly_theme(fig: go.Figure, height: int, theme: str = "Dark") -> go.Figure:
    """Đồng bộ template (plotly_dark / plotly_white), crosshair spikes và tương phản trục."""
    tk = get_tokens(theme)
    fig.update_layout(
        template=tk["plotly_template"],
        paper_bgcolor=tk["bg_card"],
        plot_bgcolor=tk["bg_card"],
        font=dict(family="Inter, sans-serif", color=tk["text_primary"], size=12),
        height=height,
        margin=dict(l=54, r=18, t=74, b=28),
        hoverlabel=dict(
            bgcolor=tk["hover_bg"],
            bordercolor=tk["hover_border"],
            font=dict(family="JetBrains Mono, monospace", size=12, color=tk["text_primary"]),
        ),
    )
    fig.update_xaxes(
        showgrid=True,
        gridcolor=tk["grid"],
        zeroline=False,
        linecolor=tk["border_color"],
        showspikes=True,
        spikemode="across",
        spikesnap="cursor",
        spikethickness=1,
        spikedash="dot",
        spikecolor=tk["border_strong"],
        title_font=dict(size=11, color=tk["text_muted"]),
        tickfont=dict(family="JetBrains Mono, monospace", size=11, color=tk["text_muted"]),
    )
    fig.update_yaxes(
        showgrid=True,
        gridcolor=tk["grid"],
        zeroline=False,
        linecolor=tk["border_color"],
        title_font=dict(size=11, color=tk["text_muted"]),
        tickfont=dict(family="JetBrains Mono, monospace", size=11, color=tk["text_muted"]),
    )
    return fig


def render_basis_chart(
    df: pd.DataFrame,
    z_threshold: float = 2.0,
    theme: str = "Dark",
    lang: str = "vi",
    height: int = 530,
) -> go.Figure:
    """
    Biểu đồ tài chính chuẩn TradingView/Bloomberg:
    - Legend tách hẳn phía trên (không đè lên tiêu đề subplot)
    - Trục & lưới rõ nét ở cả Dark và Light
    - Crosshair đồng bộ 2 tầng, vạch 0 pt, vùng tô Basis & điểm cực trị nổi bật
    """
    tk = get_tokens(theme)
    x_vals = df["_ts_vn"] if "_ts_vn" in df.columns else df["timestamp"]

    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.14,
        subplot_titles=(
            t("subplot_price", lang),
            t("subplot_basis", lang, th=z_threshold),
        ),
        row_heights=[0.54, 0.46],
    )

    fig.add_trace(
        go.Scatter(
            x=x_vals,
            y=df["underlying_price"],
            name="VN30",
            line=dict(color=tk["cyan"], width=2.2),
            hovertemplate="VN30: %{y:,.2f}<extra></extra>",
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=x_vals,
            y=df["futures_price"],
            name="VN30F1M",
            line=dict(color=tk["amber"], width=2.2),
            hovertemplate="VN30F1M: %{y:,.2f}<extra></extra>",
        ),
        row=1,
        col=1,
    )

    has_bands = "upper_2sigma" in df.columns and "lower_2sigma" in df.columns
    if has_bands:
        fig.add_trace(
            go.Scatter(
                x=x_vals,
                y=df["upper_2sigma"],
                name=f"+{z_threshold:.1f}σ",
                line=dict(color=tk["ref_gray"], width=1.15, dash="dash"),
                hovertemplate=f"+{z_threshold:.1f}σ: %{{y:+.2f}} pt<extra></extra>",
            ),
            row=2,
            col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=x_vals,
                y=df["lower_2sigma"],
                name=f"-{z_threshold:.1f}σ",
                line=dict(color=tk["ref_gray"], width=1.15, dash="dash"),
                fill="tonexty",
                fillcolor=tk["band_fill"],
                hovertemplate=f"-{z_threshold:.1f}σ: %{{y:+.2f}} pt<extra></extra>",
            ),
            row=2,
            col=1,
        )

    if "rolling_mean_basis" in df.columns:
        fig.add_trace(
            go.Scatter(
                x=x_vals,
                y=df["rolling_mean_basis"],
                name="Mean Basis",
                line=dict(color=tk["text_dim"], width=1.1, dash="dot"),
                hovertemplate="Mean: %{y:+.2f} pt<extra></extra>",
            ),
            row=2,
            col=1,
        )

    fig.add_trace(
        go.Scatter(
            x=x_vals,
            y=df["basis"],
            name="Basis (pt)",
            line=dict(color=tk["emerald"], width=2.2),
            fill="tozeroy",
            fillcolor=tk["emerald_bg"],
            hovertemplate="Basis: %{y:+.2f} pt<extra></extra>",
        ),
        row=2,
        col=1,
    )

    fig.add_hline(y=0, row=2, col=1, line_width=1, line_color=tk["border_strong"])

    if "z_basis" in df.columns:
        extreme_mask = df["z_basis"].abs() >= z_threshold
        if extreme_mask.any():
            ext_df = df[extreme_mask]
            ext_x = ext_df["_ts_vn"] if "_ts_vn" in ext_df.columns else ext_df["timestamp"]
            fig.add_trace(
                go.Scatter(
                    x=ext_x,
                    y=ext_df["basis"],
                    mode="markers",
                    name=t("legend_extreme", lang),
                    marker=dict(
                        color=tk["red"],
                        size=7,
                        symbol="diamond",
                        line=dict(width=1.2, color=tk["bg_card"]),
                    ),
                    customdata=ext_df["z_basis"],
                    hovertemplate="%{y:+.2f} pt (Z=%{customdata:+.2f}σ)<extra></extra>",
                ),
                row=2,
                col=1,
            )

    _apply_plotly_theme(fig, height=height, theme=theme)
    fig.update_layout(
        hovermode="x unified",
        margin=dict(l=56, r=20, t=112, b=30),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.065,
            xanchor="left",
            x=0,
            bgcolor="rgba(0,0,0,0)",
            font=dict(size=10.5, color=tk["text_muted"]),
            itemwidth=30,
        ),
    )
    fig.update_yaxes(title_text=t("yaxis_price", lang), tickformat=",.1f", row=1, col=1)
    fig.update_yaxes(title_text=t("yaxis_basis", lang), tickformat="+.1f", row=2, col=1)
    fig.update_xaxes(
        tickformat="%H:%M\n%d/%m",
        rangebreaks=[
            dict(bounds=["sat", "mon"]),
            dict(bounds=[11.5, 13], pattern="hour"),
            dict(bounds=[14.8, 9], pattern="hour"),
        ],
    )
    for idx, ann in enumerate(fig.layout.annotations):
        ann.font.size = 12
        ann.font.color = tk["text_primary"]
        ann.x = 0
        ann.xanchor = "left"
        if idx == 0:
            ann.y = 1.01
    return fig


def render_orderbook_ladder_html(
    row: pd.Series,
    theme: str = "Dark",
    lang: str = "vi",
) -> None:
    """Tháp sổ lệnh 3 bước giá bằng HTML/CSS tabular-nums: rõ nét cả khi L2=0 lẫn L2>0."""
    tk = get_tokens(theme)
    unit = t("orderbook_vol_unit", lang)
    ask_levels = [
        ("A3", float(row.get("ask_price_3", 0) or 0), float(row.get("ask_vol_3", 0) or 0)),
        ("A2", float(row.get("ask_price_2", 0) or 0), float(row.get("ask_vol_2", 0) or 0)),
        ("A1", float(row.get("ask_price_1", 0) or 0), float(row.get("ask_vol_1", 0) or 0)),
    ]
    bid_levels = [
        ("B1", float(row.get("bid_price_1", 0) or 0), float(row.get("bid_vol_1", 0) or 0)),
        ("B2", float(row.get("bid_price_2", 0) or 0), float(row.get("bid_vol_2", 0) or 0)),
        ("B3", float(row.get("bid_price_3", 0) or 0), float(row.get("bid_vol_3", 0) or 0)),
    ]

    all_vols = [v for _, _, v in ask_levels + bid_levels]
    max_vol = max(all_vols) if all_vols else 0.0

    best_bid = bid_levels[0][1]
    best_ask = ask_levels[-1][1]
    spread_pts = max(0.0, best_ask - best_bid) if best_bid > 0 and best_ask > 0 else 0.0
    mid = (best_ask + best_bid) / 2.0 if best_bid > 0 and best_ask > 0 else 0.0
    spread_pct = (spread_pts / mid * 100.0) if mid > 0 else 0.0

    rows_html = []
    for lvl, price, vol in ask_levels:
        pct = min(100.0, (vol / max_vol * 100.0)) if max_vol > 0 else 0.0
        rows_html.append(
            f'<div class="dt-ob-row">'
            f'<div class="dt-ob-bar" style="width:{pct:.1f}%;background:{tk["amber_bg"]};"></div>'
            f'<span class="dt-ob-cell" style="color:{tk["amber"]};font-weight:700;">{lvl}</span>'
            f'<span class="dt-ob-cell" style="color:{tk["text_primary"]};font-weight:600;">{price:,.1f}</span>'
            f'<span class="dt-ob-cell" style="text-align:right;color:{tk["text_muted"]};">{vol:,.0f} {escape(unit)}</span>'
            f'</div>'
        )

    l2_badge = (
        f'<span style="color:{tk["amber"]};font-weight:600;">{escape(t("orderbook_l2_na", lang))}</span>'
        if max_vol <= 0
        else f'<span>Mid {mid:,.1f}</span>'
    )
    rows_html.append(
        f'<div class="dt-ob-spread">'
        f'<span>Spread {spread_pts:.1f} pt ({spread_pct:.3f}%)</span>'
        f'{l2_badge}'
        f'</div>'
    )

    for lvl, price, vol in bid_levels:
        pct = min(100.0, (vol / max_vol * 100.0)) if max_vol > 0 else 0.0
        rows_html.append(
            f'<div class="dt-ob-row">'
            f'<div class="dt-ob-bar" style="width:{pct:.1f}%;background:{tk["emerald_bg"]};"></div>'
            f'<span class="dt-ob-cell" style="color:{tk["emerald"]};font-weight:700;">{lvl}</span>'
            f'<span class="dt-ob-cell" style="color:{tk["text_primary"]};font-weight:600;">{price:,.1f}</span>'
            f'<span class="dt-ob-cell" style="text-align:right;color:{tk["text_muted"]};">{vol:,.0f} {escape(unit)}</span>'
            f'</div>'
        )

    render_html(
        f"""
<div class="dt-ob-card">
<div class="dt-ob-head">
<span>{escape(t("orderbook_col_lvl", lang))}</span>
<span>{escape(t("orderbook_col_price", lang))}</span>
<span style="text-align:right;">{escape(t("orderbook_col_vol", lang))}</span>
</div>
{"".join(rows_html)}
</div>
"""
    )


def render_orderbook_ladder(
    row: pd.Series,
    theme: str = "Dark",
    lang: str = "vi",
) -> go.Figure:
    """Biểu đồ Plotly độ sâu sổ lệnh 3 bước giá (giữ tương thích API cũ với trục X tozero sạch)."""
    tk = get_tokens(theme)
    unit = t("orderbook_vol_unit", lang)
    bid_prices = [float(row.get("bid_price_3", 0) or 0), float(row.get("bid_price_2", 0) or 0), float(row.get("bid_price_1", 0) or 0)]
    bid_vols = [float(row.get("bid_vol_3", 0) or 0), float(row.get("bid_vol_2", 0) or 0), float(row.get("bid_vol_1", 0) or 0)]

    ask_prices = [float(row.get("ask_price_1", 0) or 0), float(row.get("ask_price_2", 0) or 0), float(row.get("ask_price_3", 0) or 0)]
    ask_vols = [float(row.get("ask_vol_1", 0) or 0), float(row.get("ask_vol_2", 0) or 0), float(row.get("ask_vol_3", 0) or 0)]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=[f"B{lvl} · {p:,.1f}" for lvl, p in zip([3, 2, 1], bid_prices)],
            x=bid_vols,
            name=t("orderbook_bid", lang),
            orientation="h",
            marker=dict(color="rgba(16, 185, 129, 0.82)", line=dict(color=tk["emerald"], width=1)),
            text=[f"{v:,.0f} {unit}" for v in bid_vols],
            textposition="auto",
            textfont=dict(family="JetBrains Mono, monospace", size=11),
            hovertemplate=f"%{{y}}<br>%{{x:,.0f}} {unit}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            y=[f"A{lvl} · {p:,.1f}" for lvl, p in zip([1, 2, 3], ask_prices)],
            x=ask_vols,
            name=t("orderbook_ask", lang),
            orientation="h",
            marker=dict(color="rgba(245, 158, 11, 0.82)", line=dict(color=tk["amber"], width=1)),
            text=[f"{v:,.0f} {unit}" for v in ask_vols],
            textposition="auto",
            textfont=dict(family="JetBrains Mono, monospace", size=11),
            hovertemplate=f"%{{y}}<br>%{{x:,.0f}} {unit}<extra></extra>",
        )
    )

    _apply_plotly_theme(fig, height=270, theme=theme)
    fig.update_layout(
        barmode="group",
        margin=dict(l=12, r=12, t=34, b=34),
        xaxis_title=t("orderbook_xaxis", lang),
        yaxis_title="",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            font=dict(size=11, color=tk["text_muted"]),
        ),
    )
    fig.update_xaxes(rangemode="tozero")
    fig.update_yaxes(showgrid=False)
    return fig


def render_scatter_liquidity(
    df: pd.DataFrame,
    theme: str = "Dark",
    lang: str = "vi",
) -> go.Figure:
    """Biểu đồ phân tán Spread (%) vs |Δ Giá HĐTL| đồng bộ theme & ngôn ngữ."""
    tk = get_tokens(theme)
    ts_col = df["_ts_vn"] if "_ts_vn" in df.columns else df["timestamp"]
    ts_labels = pd.to_datetime(ts_col).dt.strftime("%d/%m %H:%M UTC+7")
    price_delta = df["futures_price"].diff().abs().fillna(0.0)

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df["relative_spread"],
            y=price_delta,
            mode="markers",
            marker=dict(
                size=7,
                color=df["obi"],
                colorscale=[[0.0, tk["red"]], [0.5, tk["amber"]], [1.0, tk["emerald"]]],
                cmin=-1.0,
                cmax=1.0,
                showscale=True,
                colorbar=dict(
                    title=dict(text="OBI", font=dict(size=11, color=tk["text_muted"])),
                    tickfont=dict(family="JetBrains Mono, monospace", size=10, color=tk["text_muted"]),
                ),
                line=dict(width=0.5, color=tk["border_strong"]),
            ),
            customdata=list(zip(ts_labels, df["obi"])),
            hovertemplate=(
                "%{customdata[0]}<br>"
                "Spread: %{x:.3f}%<br>"
                "|Δ Price|: %{y:.2f} pt<br>"
                "OBI: %{customdata[1]:+.2f}<extra></extra>"
            ),
        )
    )

    _apply_plotly_theme(fig, height=340, theme=theme)
    fig.update_layout(
        margin=dict(l=54, r=18, t=44, b=40),
        title=dict(text=t("scatter_title", lang), font=dict(size=13, color=tk["text_primary"])),
        xaxis_title=t("scatter_xaxis", lang),
        yaxis_title=t("scatter_yaxis", lang),
    )
    fig.update_xaxes(tickformat=".3f", showspikes=False)
    fig.update_yaxes(tickformat=".2f")
    return fig


def render_themed_table(
    df: pd.DataFrame,
    headers: Optional[Dict[str, str]] = None,
    formats: Optional[Dict[str, str]] = None,
    numeric_cols: Optional[set] = None,
    include_index: bool = False,
) -> None:
    """Bảng HTML/CSS thích ứng 100% với Dark và Light Mode, số monospace thẳng hàng."""
    headers = headers or {}
    formats = formats or {}
    numeric_cols = numeric_cols or set()

    cols = list(df.columns)
    th_cells = []
    if include_index:
        th_cells.append("<th>#</th>")
    for c in cols:
        cls = ' class="dt-num"' if c in numeric_cols else ""
        th_cells.append(f"<th{cls}>{escape(str(headers.get(c, c)))}</th>")

    body_rows = []
    for idx, row in df.iterrows():
        tds = []
        if include_index:
            tds.append(f"<td><b>{escape(str(idx))}</b></td>")
        for c in cols:
            val = row[c]
            is_num = c in numeric_cols or pd.api.types.is_numeric_dtype(df[c])
            cls = ' class="dt-num"' if is_num else ""
            if c in formats and pd.notna(val):
                try:
                    cell_str = format(val, formats[c])
                except (ValueError, TypeError):
                    cell_str = str(val)
            elif isinstance(val, float) and pd.notna(val):
                cell_str = f"{val:,.4f}" if abs(val) < 1 else f"{val:,.2f}"
            else:
                cell_str = "" if pd.isna(val) else str(val)
            tds.append(f"<td{cls}>{escape(cell_str)}</td>")
        body_rows.append(f"<tr>{''.join(tds)}</tr>")

    render_html(
        f"""
<div class="dt-table-wrap">
<table class="dt-table">
<thead><tr>{"".join(th_cells)}</tr></thead>
<tbody>{"".join(body_rows)}</tbody>
</table>
</div>
"""
    )


def render_risk_alert_panel(risk_eval: Dict[str, Any], lang: str = "vi", theme: str = "Dark") -> None:
    """Bảng tóm tắt rủi ro & danh sách cảnh báo chi tiết cho khu vực mở rộng."""
    tk = get_tokens(theme)
    score = float(risk_eval["risk_score"])
    sem_color = _normalize_semantic_color(risk_eval.get("color", ""), score, theme=theme)
    alerts = risk_eval.get("alerts") or []

    status_key = "status_high" if score >= 65 else ("status_caution" if score >= 35 else "status_normal")
    status_label = t(status_key, lang)

    render_html(
        f"""
<div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:8px;">
<span style="font-size:0.86rem;font-weight:600;color:{sem_color};">{escape(status_label)}</span>
<span style="font-family:var(--dt-mono);font-size:0.84rem;font-weight:700;color:{tk['text_primary']};">{score:.1f} / 100</span>
</div>
"""
    )
    st.progress(min(100, int(score)))

    if alerts:
        for alert in alerts:
            is_high = alert.get("level") in ("CRITICAL", "HIGH")
            c_fg = tk["red"] if is_high else tk["amber"]
            c_bg = tk["red_bg"] if is_high else tk["amber_bg"]
            c_bd = "rgba(239, 68, 68, 0.28)" if is_high else "rgba(245, 158, 11, 0.28)"
            msg = translate_alert(alert, lang=lang)
            render_html(
                f"""
<div style="background:{c_bg};border:1px solid {c_bd};border-radius:8px;padding:8px 10px;margin-top:6px;font-size:0.80rem;color:{tk['text_primary']};">
<span style="color:{c_fg};font-weight:700;font-family:var(--dt-mono);">[{escape(str(alert.get("type", "")))}]</span>
{escape(msg)}
</div>
"""
            )
    else:
        render_html(
            f"""
<div style="background:{tk['emerald_bg']};border:1px solid rgba(16,185,129,0.28);border-radius:8px;padding:8px 10px;margin-top:6px;font-size:0.80rem;color:{tk['emerald']};">
{_SVG_CHECK} {escape(t("system_stable", lang))}
</div>
"""
        )


def render_tab4_methodology(lang: str = "vi", theme: str = "Dark") -> None:
    """Hiển thị 3 thẻ gọn cho phương pháp tính, giới hạn dữ liệu và miễn trừ học thuật ở Tab 4."""
    tk = get_tokens(theme)
    render_html(
        f"""
<div class="dt-tab4-grid">
<div class="dt-tab4-card">
<div class="dt-tab4-title" style="color:{tk['cyan']};">{escape(t("t4_card1_title", lang))}</div>
<div class="dt-tab4-body">{escape(t("t4_card1_body", lang))}</div>
</div>
<div class="dt-tab4-card">
<div class="dt-tab4-title" style="color:{tk['emerald']};">{escape(t("t4_card2_title", lang))}</div>
<div class="dt-tab4-body">{escape(t("t4_card2_body", lang))}</div>
</div>
<div class="dt-tab4-card" style="border-left:4px solid {tk['amber']};">
<div class="dt-tab4-title" style="color:{tk['amber']};">{escape(t("t4_card3_title", lang))}</div>
<div class="dt-tab4-body">{escape(t("t4_card3_body", lang))}</div>
</div>
</div>
"""
    )


def render_academic_footer(lang: str = "vi") -> None:
    """Chân trang tối giản hiển thị múi giờ chuẩn UTC+7 và lưu ý học thuật Read-only."""
    render_html(
        f"""
<div class="dt-footer">
<span>{t("footer_disclaimer", lang)}</span>
<span class="dt-footer-mono">{escape(t("footer_tz", lang))}</span>
</div>
"""
    )
