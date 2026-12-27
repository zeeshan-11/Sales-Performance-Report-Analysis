"""VyaparDesk — Simple, Streamlit-deployable Sales, Stock & Khata app for Indian SMBs."""

from __future__ import annotations

import html
import io
from datetime import date, timedelta

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

import db
import reports
from translations import t
from utils import (
    EXPENSE_CATEGORIES,
    GST_SLABS,
    INDIAN_STATES,
    PAYMENT_MODES,
    PRODUCT_CATEGORIES,
    UNITS,
    build_whatsapp_bill_url,
    build_whatsapp_reminder_url,
    calculate_line_amounts,
    fmt_date,
    format_inr,
    format_inr_short,
    generate_receipt_html,
    get_financial_year,
    get_fy_options,
    hash_pin,
)

# ── PAGE SETUP & THEME ────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Apna business — Sales, Stock & Khata",
    page_icon="🏪",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── INITIALIZE DB & SESSION STATE ─────────────────────────────────────────────

db.init_db(seed_if_empty=True)

if "sale_cart" not in st.session_state:
    st.session_state["sale_cart"] = []
if "pur_cart" not in st.session_state:
    st.session_state["pur_cart"] = []
if "last_sale_id" not in st.session_state:
    st.session_state["last_sale_id"] = None
if "pin_unlocked" not in st.session_state:
    st.session_state["pin_unlocked"] = False
if "nav_page" not in st.session_state:
    st.session_state["nav_page"] = "home"

settings = db.get_settings()
lang = settings.get("language", "en")
theme_mode = settings.get("theme_mode", "light")
if theme_mode not in ("light", "dark"):
    theme_mode = "light"
is_dark = theme_mode == "dark"
gst_default_on = settings.get("gst_enabled", "1") == "1"
allow_neg_stock = settings.get("allow_negative_stock", "0") == "1"


def build_theme_css(dark: bool) -> str:
    """Return full Light/Dark Indigo Slate fintech CSS theme + premium sidebar styling."""
    if dark:
        v = {
            "app_bg": "radial-gradient(circle at 12% 0%, rgba(99, 102, 241, 0.14) 0%, transparent 42%), radial-gradient(circle at 92% 10%, rgba(16, 185, 129, 0.08) 0%, transparent 38%), #0b1120",
            "app_bg_solid": "#0b1120",
            "header_bg": "rgba(11, 17, 32, 0.85)",
            "surface": "#111827",
            "surface_2": "#1b2538",
            "surface_hover": "#24324a",
            "border": "#243047",
            "border_strong": "#334155",
            "text": "#f1f5f9",
            "text_soft": "#cbd5e1",
            "muted": "#94a3b8",
            "accent": "#6366f1",
            "accent_2": "#4f46e5",
            "accent_soft": "rgba(99, 102, 241, 0.16)",
            "accent_glow": "rgba(99, 102, 241, 0.34)",
            "btn_grad": "linear-gradient(135deg, #6366f1 0%, #4f46e5 60%, #4338ca 100%)",
            "btn_grad_hover": "linear-gradient(135deg, #818cf8 0%, #6366f1 60%, #4f46e5 100%)",
            "btn_border": "#6366f1",
            "sb_bg": "linear-gradient(180deg, #0f172a 0%, #090e1a 100%)",
            "sb_card": "radial-gradient(circle at 90% 15%, rgba(129, 140, 248, 0.35) 0%, transparent 50%), linear-gradient(135deg, #312e81 0%, #1e1b4b 58%, #0f172a 100%)",
            "sb_card_border": "1px solid rgba(129, 140, 248, 0.32)",
            "sb_card_text": "#f8fafc",
            "sb_card_sub": "rgba(224, 231, 255, 0.80)",
            "sb_icon_bg": "rgba(255, 255, 255, 0.14)",
            "sb_badge_bg": "rgba(255, 255, 255, 0.13)",
            "sb_pill_bg": "rgba(23, 33, 52, 0.85)",
            "sb_pill_border": "#243047",
            "hero_bg": "radial-gradient(circle at 92% 20%, rgba(16, 185, 129, 0.18) 0%, transparent 40%), linear-gradient(125deg, #1e1b4b 0%, #172554 55%, #0f172a 100%)",
            "hero_border": "1px solid rgba(99, 102, 241, 0.35)",
            "hero_text": "#f8fafc",
            "hero_sub": "#c7d2fe",
            "banner_bg": "rgba(79, 70, 229, 0.14)",
            "banner_border": "rgba(99, 102, 241, 0.35)",
            "banner_text": "#c7d2fe",
            "shadow": "0 8px 26px rgba(0, 0, 0, 0.35)",
            "shadow_hover": "0 14px 34px rgba(0, 0, 0, 0.48)",
            "chart_card_bg": "rgba(17, 24, 39, 0.72)",
            "sale_box_bg": "linear-gradient(145deg, rgba(16, 185, 129, 0.12) 0%, rgba(17, 24, 39, 0.96) 100%)",
            "sale_box_border": "rgba(16, 185, 129, 0.42)",
            "sale_box_text": "#34d399",
            "pur_box_bg": "linear-gradient(145deg, rgba(56, 189, 248, 0.12) 0%, rgba(17, 24, 39, 0.96) 100%)",
            "pur_box_border": "rgba(56, 189, 248, 0.40)",
            "pur_box_text": "#38bdf8",
            "focus_ring": "0 0 0 3px rgba(99, 102, 241, 0.30)",
            "tab_active_bg": "rgba(99, 102, 241, 0.14)",
            "scroll_thumb": "#334155",
            "info_bg": "#0d2538",
            "info_border": "#0284c7",
            "info_text": "#e0f2fe",
            "ok_bg": "#0c2a22",
            "ok_border": "#059669",
            "ok_text": "#d1fae5",
            "warn_bg": "#2e210a",
            "warn_border": "#d97706",
            "warn_text": "#fef3c7",
            "err_bg": "#30131d",
            "err_border": "#e11d48",
            "err_text": "#ffe4e6",
            "df_filter": "invert(0.92) hue-rotate(180deg) saturate(0.85)",
        }
    else:
        v = {
            "app_bg": "radial-gradient(circle at 8% 0%, rgba(79, 70, 229, 0.06) 0%, transparent 40%), radial-gradient(circle at 95% 6%, rgba(16, 185, 129, 0.05) 0%, transparent 36%), #f4f6fb",
            "app_bg_solid": "#f4f6fb",
            "header_bg": "rgba(244, 246, 251, 0.86)",
            "surface": "#ffffff",
            "surface_2": "#f8fafc",
            "surface_hover": "#eef2ff",
            "border": "#e2e8f0",
            "border_strong": "#cbd5e1",
            "text": "#0f172a",
            "text_soft": "#334155",
            "muted": "#64748b",
            "accent": "#4f46e5",
            "accent_2": "#3730a3",
            "accent_soft": "#eef2ff",
            "accent_glow": "rgba(79, 70, 229, 0.22)",
            "btn_grad": "linear-gradient(135deg, #6366f1 0%, #4f46e5 55%, #3730a3 100%)",
            "btn_grad_hover": "linear-gradient(135deg, #4f46e5 0%, #4338ca 60%, #312e81 100%)",
            "btn_border": "#4338ca",
            "sb_bg": "linear-gradient(180deg, #ffffff 0%, #f1f5f9 100%)",
            "sb_card": "radial-gradient(circle at 90% 15%, rgba(165, 180, 252, 0.35) 0%, transparent 52%), linear-gradient(135deg, #4338ca 0%, #312e81 60%, #1e1b4b 100%)",
            "sb_card_border": "1px solid #3730a3",
            "sb_card_text": "#ffffff",
            "sb_card_sub": "rgba(224, 231, 255, 0.86)",
            "sb_icon_bg": "rgba(255, 255, 255, 0.16)",
            "sb_badge_bg": "rgba(255, 255, 255, 0.16)",
            "sb_pill_bg": "#ffffff",
            "sb_pill_border": "#e2e8f0",
            "hero_bg": "radial-gradient(circle at 92% 18%, rgba(56, 189, 248, 0.22) 0%, transparent 42%), linear-gradient(125deg, #312e81 0%, #3730a3 52%, #1e1b4b 100%)",
            "hero_border": "1px solid #3730a3",
            "hero_text": "#ffffff",
            "hero_sub": "#e0e7ff",
            "banner_bg": "#eef2ff",
            "banner_border": "#c7d2fe",
            "banner_text": "#312e81",
            "shadow": "0 4px 18px rgba(15, 23, 42, 0.055)",
            "shadow_hover": "0 12px 28px rgba(79, 70, 229, 0.13)",
            "chart_card_bg": "#ffffff",
            "sale_box_bg": "linear-gradient(145deg, #ecfdf5 0%, #ffffff 100%)",
            "sale_box_border": "#6ee7b7",
            "sale_box_text": "#047857",
            "pur_box_bg": "linear-gradient(145deg, #f0f9ff 0%, #ffffff 100%)",
            "pur_box_border": "#7dd3fc",
            "pur_box_text": "#0369a1",
            "focus_ring": "0 0 0 3px rgba(79, 70, 229, 0.18)",
            "tab_active_bg": "#eef2ff",
            "scroll_thumb": "#cbd5e1",
            "info_bg": "#eff6ff",
            "info_border": "#93c5fd",
            "info_text": "#1e3a8a",
            "ok_bg": "#ecfdf5",
            "ok_border": "#6ee7b7",
            "ok_text": "#065f46",
            "warn_bg": "#fffbeb",
            "warn_border": "#fcd34d",
            "warn_text": "#78350f",
            "err_bg": "#fff1f2",
            "err_border": "#fda4af",
            "err_text": "#881337",
            "df_filter": "none",
        }

    return f"""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

  :root {{
    color-scheme: {'dark' if dark else 'light'};
    --vd-bg: {v['app_bg_solid']};
    --vd-surface: {v['surface']};
    --vd-surface-2: {v['surface_2']};
    --vd-border: {v['border']};
    --vd-text: {v['text']};
    --vd-text-soft: {v['text_soft']};
    --vd-muted: {v['muted']};
    --vd-accent: {v['accent']};
    --vd-shadow: {v['shadow']};
  }}

  html, body, [class*="css"] {{
    font-family: 'Plus Jakarta Sans', 'Inter', system-ui, -apple-system, sans-serif !important;
  }}

  /* ── Smooth Custom Scrollbar ── */
  ::-webkit-scrollbar {{ width: 8px; height: 8px; }}
  ::-webkit-scrollbar-track {{ background: transparent; }}
  ::-webkit-scrollbar-thumb {{ background: {v['scroll_thumb']}; border-radius: 99px; }}

  /* ── Main Canvas & Frosted Header ── */
  .stApp, [data-testid="stAppViewContainer"] {{
    background: {v['app_bg']} !important;
    color: {v['text']} !important;
  }}
  [data-testid="stHeader"] {{
    background: {v['header_bg']} !important;
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border-bottom: 1px solid {v['border']};
  }}
  [data-testid="stHeader"] button,
  [data-testid="stHeader"] a,
  [data-testid="stHeader"] span,
  [data-testid="stToolbar"] button,
  [data-testid="stToolbar"] a,
  [data-testid="stToolbar"] svg {{
    color: {v['text_soft']} !important;
    fill: currentColor !important;
  }}
  .stApp h1 {{
    font-weight: 800 !important;
    letter-spacing: -0.025em !important;
    color: {v['text']} !important;
  }}
  .stApp h2, .stApp h3 {{
    font-weight: 700 !important;
    letter-spacing: -0.015em !important;
    color: {v['text']} !important;
  }}
  .stApp h4, .stApp h5, .stApp h6,
  .stApp p, .stApp label, .stApp li, .stApp span,
  [data-testid="stMarkdownContainer"],
  [data-testid="stWidgetLabel"] label p {{
    color: {v['text']};
  }}
  [data-testid="stCaptionContainer"], .stApp small {{
    color: {v['muted']} !important;
  }}
  hr {{
    border-color: {v['border']} !important;
    opacity: 0.75;
  }}

  /* ── Hero Welcome Banner (Home) ── */
  .hero-banner {{
    background: {v['hero_bg']};
    border: {v['hero_border']};
    border-radius: 20px;
    padding: 22px 26px;
    margin-bottom: 18px;
    box-shadow: {v['shadow']};
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 14px;
  }}
  .hero-title {{
    font-size: 26px;
    font-weight: 800;
    color: {v['hero_text']} !important;
    letter-spacing: -0.025em;
    line-height: 1.2;
    margin: 0;
  }}
  .hero-sub {{
    font-size: 13.5px;
    color: {v['hero_sub']} !important;
    margin-top: 5px;
    font-weight: 500;
  }}
  .hero-pills {{
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
  }}
  .hero-pill {{
    background: rgba(255, 255, 255, 0.14);
    border: 1px solid rgba(255, 255, 255, 0.22);
    backdrop-filter: blur(8px);
    color: #ffffff !important;
    font-size: 12px;
    font-weight: 700;
    padding: 6px 13px;
    border-radius: 99px;
    letter-spacing: 0.015em;
  }}

  /* ── Inputs, Selectboxes, Date Pickers, Alerts, Forms, Expanders & Tabs ── */
  [data-testid="stForm"],
  [data-testid="stExpander"] {{
    background: {v['surface']} !important;
    border: 1px solid {v['border']} !important;
    border-radius: 16px !important;
    box-shadow: {v['shadow']};
  }}
  [data-testid="stExpander"] summary,
  [data-testid="stExpander"] summary span,
  [data-testid="stExpander"] summary p {{
    color: {v['text']} !important;
    font-weight: 600 !important;
    background: transparent !important;
  }}
  [data-testid="stExpander"] summary:hover,
  [data-testid="stExpander"] summary:focus,
  [data-testid="stExpander"] details[open] > summary {{
    background: {v['surface_hover']} !important;
    color: {v['text']} !important;
    border-radius: 14px !important;
  }}
  [data-testid="stExpander"] summary svg {{
    fill: {v['text_soft']} !important;
    color: {v['text_soft']} !important;
  }}

  /* Alerts (st.info / st.success / st.warning / st.error) — opaque single-box fix */
  [data-testid="stAlert"] {{
    border-radius: 13px !important;
    border: none !important;
    background: transparent !important;
    box-shadow: none !important;
    overflow: hidden !important;
  }}
  /* Reset EVERY intermediate Streamlit / BaseWeb alert wrapper so no white outer box bleeds through */
  [data-testid="stAlert"] > div,
  [data-testid="stAlert"] [data-testid="stAlertContainer"],
  [data-testid="stAlert"] [data-testid="stNotification"],
  [data-testid="stAlert"] div[role="alert"],
  [data-testid="stAlert"] div[data-baseweb="notification"],
  [data-testid="stAlertContentInfo"],
  [data-testid="stAlertContentSuccess"],
  [data-testid="stAlertContentWarning"],
  [data-testid="stAlertContentError"] {{
    background: transparent !important;
    background-color: transparent !important;
    border: none !important;
    box-shadow: none !important;
  }}
  [data-testid="stAlert"] [data-testid="stAlertContainer"],
  [data-testid="stAlert"] div[role="alert"],
  [data-testid="stAlert"] div[data-baseweb="notification"] {{
    border-radius: 13px !important;
  }}
  /* Info (st.info) */
  [data-testid="stAlert"]:has([data-testid="stAlertContentInfo"]),
  [data-testid="stAlert"]:has([data-testid="stAlertContentInfo"]) > div,
  [data-testid="stAlert"]:has([data-testid="stAlertContentInfo"]) div[role="alert"],
  [data-testid="stAlert"]:has([data-testid="stAlertContentInfo"]) [data-testid="stAlertContainer"],
  [data-testid="stAlert"]:has([data-testid="stAlertContentInfo"]) div[data-baseweb="notification"] {{
    background: {v['info_bg']} !important;
    background-color: {v['info_bg']} !important;
  }}
  [data-testid="stAlert"]:has([data-testid="stAlertContentInfo"]) {{
    border: 1px solid {v['info_border']} !important;
    border-left: 4px solid {'#38bdf8' if dark else '#0284c7'} !important;
    box-shadow: {v['shadow']} !important;
  }}
  [data-testid="stAlert"]:has([data-testid="stAlertContentInfo"]) p,
  [data-testid="stAlert"]:has([data-testid="stAlertContentInfo"]) div,
  [data-testid="stAlert"]:has([data-testid="stAlertContentInfo"]) span,
  [data-testid="stAlertContentInfo"],
  [data-testid="stAlertContentInfo"] p,
  [data-testid="stAlertContentInfo"] svg {{
    color: {v['info_text']} !important;
    fill: {v['info_text']} !important;
    -webkit-text-fill-color: {v['info_text']} !important;
  }}
  /* Success (st.success) */
  [data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]),
  [data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]) > div,
  [data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]) div[role="alert"],
  [data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]) [data-testid="stAlertContainer"],
  [data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]) div[data-baseweb="notification"] {{
    background: {v['ok_bg']} !important;
    background-color: {v['ok_bg']} !important;
  }}
  [data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]) {{
    border: 1px solid {v['ok_border']} !important;
    border-left: 4px solid {'#34d399' if dark else '#059669'} !important;
    box-shadow: {v['shadow']} !important;
  }}
  [data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]) p,
  [data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]) div,
  [data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]) span,
  [data-testid="stAlertContentSuccess"],
  [data-testid="stAlertContentSuccess"] p,
  [data-testid="stAlertContentSuccess"] svg {{
    color: {v['ok_text']} !important;
    fill: {v['ok_text']} !important;
    -webkit-text-fill-color: {v['ok_text']} !important;
  }}
  /* Warning (st.warning) */
  [data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]),
  [data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]) > div,
  [data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]) div[role="alert"],
  [data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]) [data-testid="stAlertContainer"],
  [data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]) div[data-baseweb="notification"] {{
    background: {v['warn_bg']} !important;
    background-color: {v['warn_bg']} !important;
  }}
  [data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]) {{
    border: 1px solid {v['warn_border']} !important;
    border-left: 4px solid {'#f59e0b' if dark else '#d97706'} !important;
    box-shadow: {v['shadow']} !important;
  }}
  [data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]) p,
  [data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]) div,
  [data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]) span,
  [data-testid="stAlertContentWarning"],
  [data-testid="stAlertContentWarning"] p,
  [data-testid="stAlertContentWarning"] svg {{
    color: {v['warn_text']} !important;
    fill: {v['warn_text']} !important;
    -webkit-text-fill-color: {v['warn_text']} !important;
  }}
  /* Error (st.error) */
  [data-testid="stAlert"]:has([data-testid="stAlertContentError"]),
  [data-testid="stAlert"]:has([data-testid="stAlertContentError"]) > div,
  [data-testid="stAlert"]:has([data-testid="stAlertContentError"]) div[role="alert"],
  [data-testid="stAlert"]:has([data-testid="stAlertContentError"]) [data-testid="stAlertContainer"],
  [data-testid="stAlert"]:has([data-testid="stAlertContentError"]) div[data-baseweb="notification"] {{
    background: {v['err_bg']} !important;
    background-color: {v['err_bg']} !important;
  }}
  [data-testid="stAlert"]:has([data-testid="stAlertContentError"]) {{
    border: 1px solid {v['err_border']} !important;
    border-left: 4px solid {'#fb7185' if dark else '#e11d48'} !important;
    box-shadow: {v['shadow']} !important;
  }}
  [data-testid="stAlert"]:has([data-testid="stAlertContentError"]) p,
  [data-testid="stAlert"]:has([data-testid="stAlertContentError"]) div,
  [data-testid="stAlert"]:has([data-testid="stAlertContentError"]) span,
  [data-testid="stAlertContentError"],
  [data-testid="stAlertContentError"] p,
  [data-testid="stAlertContentError"] svg {{
    color: {v['err_text']} !important;
    fill: {v['err_text']} !important;
    -webkit-text-fill-color: {v['err_text']} !important;
  }}
  /* Direct fallback for standalone BaseWeb / role="alert" containers */
  div[data-baseweb="notification"],
  div[role="alert"],
  [data-testid="stAlertContainer"] {{
    background: {v['info_bg']} !important;
    background-color: {v['info_bg']} !important;
    color: {v['info_text']} !important;
    border-radius: 13px !important;
  }}
  div[data-baseweb="notification"] p,
  div[role="alert"] p,
  [data-testid="stAlertContainer"] p {{
    color: {v['info_text']} !important;
    -webkit-text-fill-color: {v['info_text']} !important;
  }}

  /* All Input Wrappers (fixes white borders, white date box, white password box) */
  div[data-baseweb="input"],
  div[data-baseweb="base-input"],
  div[data-baseweb="textarea"],
  [data-testid="stTextInputRootElement"],
  [data-testid="stNumberInputContainer"],
  [data-testid="stDateInput"] > div > div,
  [data-testid="stDateInput"] div[data-baseweb="input"] {{
    background: {v['surface_2']} !important;
    border: 1px solid {v['border']} !important;
    border-radius: 11px !important;
    color: {v['text']} !important;
    box-shadow: none !important;
  }}
  div[data-baseweb="input"] > div,
  div[data-baseweb="base-input"] > div,
  [data-testid="stDateInput"] div[data-baseweb="input"] > div {{
    background: transparent !important;
    border: none !important;
  }}
  div[data-baseweb="input"]:focus-within,
  div[data-baseweb="textarea"]:focus-within,
  [data-testid="stNumberInputContainer"]:focus-within,
  [data-testid="stDateInput"] div[data-baseweb="input"]:focus-within {{
    border-color: {v['accent']} !important;
    box-shadow: {v['focus_ring']} !important;
  }}
  .stTextInput input,
  .stNumberInput input,
  .stDateInput input,
  .stTextArea textarea,
  [data-testid="stDateInput"] input,
  div[data-baseweb="input"] input,
  div[data-baseweb="base-input"] input {{
    background: transparent !important;
    color: {v['text']} !important;
    -webkit-text-fill-color: {v['text']} !important;
    caret-color: {v['text']} !important;
    border: none !important;
    box-shadow: none !important;
  }}
  input::placeholder,
  textarea::placeholder {{
    color: {v['muted']} !important;
    -webkit-text-fill-color: {v['muted']} !important;
    opacity: 0.92 !important;
  }}
  /* Number input +/- steppers & password eye button */
  [data-testid="stNumberInput"] button,
  [data-testid="stNumberInputStepDown"],
  [data-testid="stNumberInputStepUp"],
  [data-testid="stTextInput"] button,
  div[data-baseweb="input"] button {{
    background: {v['surface_2']} !important;
    color: {v['text']} !important;
    border: none !important;
    border-left: 1px solid {v['border']} !important;
  }}
  [data-testid="stNumberInput"] button:hover,
  [data-testid="stTextInput"] button:hover,
  div[data-baseweb="input"] button:hover {{
    background: {v['surface_hover']} !important;
    color: {v['accent']} !important;
  }}
  [data-testid="stNumberInput"] button svg,
  [data-testid="stTextInput"] button svg,
  [data-testid="stDateInput"] svg,
  div[data-baseweb="input"] svg {{
    fill: {v['text_soft']} !important;
    color: {v['text_soft']} !important;
  }}
  /* Date picker calendar icon & popup calendar */
  [data-testid="stDateInput"] button {{
    background: transparent !important;
    border: none !important;
  }}
  div[data-baseweb="calendar"],
  div[data-baseweb="datepicker"],
  [data-baseweb="calendar"] * {{
    background-color: {v['surface']} !important;
    color: {v['text']} !important;
  }}
  div[data-baseweb="calendar"] button {{
    background: transparent !important;
    color: {v['text']} !important;
  }}
  div[data-baseweb="calendar"] [aria-selected="true"] {{
    background: {v['accent']} !important;
    color: #ffffff !important;
    border-radius: 99px !important;
  }}

  /* Selectbox (main page + sidebar Language selector) */
  div[data-baseweb="select"],
  div[data-baseweb="select"] > div,
  div[data-baseweb="select"] > div > div {{
    background: {v['surface_2']} !important;
    color: {v['text']} !important;
    border-color: {v['border']} !important;
    border-radius: 11px !important;
  }}
  div[data-baseweb="select"] > div {{
    border: 1px solid {v['border']} !important;
  }}
  div[data-baseweb="select"] > div:focus-within {{
    border-color: {v['accent']} !important;
    box-shadow: {v['focus_ring']} !important;
  }}
  div[data-baseweb="select"] span,
  div[data-baseweb="select"] div,
  div[data-baseweb="select"] input {{
    color: {v['text']} !important;
    -webkit-text-fill-color: {v['text']} !important;
  }}
  div[data-baseweb="select"] svg {{
    fill: {v['text_soft']} !important;
    color: {v['text_soft']} !important;
  }}
  ul[role="listbox"],
  div[data-baseweb="popover"],
  div[data-baseweb="popover"] > div {{
    background: {v['surface']} !important;
    color: {v['text']} !important;
    border: 1px solid {v['border']} !important;
    border-radius: 12px !important;
    box-shadow: {v['shadow_hover']} !important;
  }}
  li[role="option"] {{
    background: {v['surface']} !important;
    color: {v['text']} !important;
  }}
  li[role="option"]:hover,
  li[role="option"][aria-selected="true"] {{
    background: {v['surface_hover']} !important;
    color: {v['text']} !important;
  }}

  /* Radio & Checkbox crisp contrast (dark-friendly unchecked checkbox box) */
  [data-testid="stRadio"] div[role="radiogroup"] label div:first-child {{
    background-color: {v['surface_2']} !important;
    border-color: {v['border_strong']} !important;
  }}
  [data-testid="stCheckbox"] label[data-baseweb="checkbox"]:not(:has(input:checked)) > span:first-of-type,
  [data-testid="stCheckbox"] label[data-baseweb="checkbox"] input:not(:checked) + span,
  [data-testid="stCheckbox"] label[data-baseweb="checkbox"] input:not(:checked) ~ span:first-of-type {{
    background-color: {v['surface_2']} !important;
    border: 1.5px solid {v['border_strong']} !important;
    border-radius: 5px !important;
  }}
  [data-testid="stRadio"] label span,
  [data-testid="stRadio"] label p,
  [data-testid="stCheckbox"] label span,
  [data-testid="stCheckbox"] label p {{
    color: {v['text']} !important;
  }}

  /* Metrics & Delta Pills (prevents white ovals & mid-value truncation) */
  [data-testid="stMetric"] {{
    background: {v['surface']};
    border: 1px solid {v['border']};
    border-top: 3px solid {v['accent']};
    border-radius: 16px;
    padding: 14px 15px;
    box-shadow: {v['shadow']};
    transition: transform 0.18s ease, box-shadow 0.18s ease;
  }}
  [data-testid="stMetric"]:hover {{
    transform: translateY(-2px);
    box-shadow: {v['shadow_hover']};
  }}
  [data-testid="stMetricLabel"] p {{
    color: {v['muted']} !important;
    font-weight: 700 !important;
    font-size: 11px !important;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    white-space: normal !important;
    line-height: 1.25 !important;
  }}
  [data-testid="stMetricValue"] div {{
    color: {v['text']} !important;
    font-weight: 800 !important;
    font-size: clamp(18px, 1.45vw, 24px) !important;
    font-variant-numeric: tabular-nums;
    white-space: nowrap !important;
    overflow: visible !important;
    text-overflow: clip !important;
  }}
  [data-testid="stMetricDelta"] {{
    background: {v['accent_soft']} !important;
    border: 1px solid {v['border']} !important;
    border-radius: 99px !important;
    padding: 2px 9px !important;
    width: fit-content !important;
    max-width: 100% !important;
  }}
  [data-testid="stMetricDelta"] div,
  [data-testid="stMetricDelta"] span,
  [data-testid="stMetricDelta"] svg {{
    color: {v['text_soft']} !important;
    fill: {v['text_soft']} !important;
    font-size: 11px !important;
    font-weight: 600 !important;
  }}

  /* DataFrames — dark-mode adaptive canvas so tables match Dark Mode cleanly */
  [data-testid="stDataFrame"] {{
    border: 1px solid {v['border']};
    border-radius: 14px;
    overflow: hidden;
    box-shadow: {v['shadow']};
    filter: {v['df_filter']};
  }}

  /* File Uploader */
  [data-testid="stFileUploader"] section {{
    background: {v['surface_2']} !important;
    border: 1.5px dashed {v['accent']} !important;
    border-radius: 14px !important;
  }}
  [data-testid="stFileUploader"] section span,
  [data-testid="stFileUploader"] section small,
  [data-testid="stFileUploader"] section div {{
    color: {v['text_soft']} !important;
  }}

  /* Tabs & Overflow Scroll Arrows */
  [data-baseweb="tab-list"] {{
    gap: 4px;
    border-bottom: 1px solid {v['border']} !important;
  }}
  button[data-baseweb="tab"] {{
    color: {v['muted']} !important;
    font-weight: 600 !important;
    border-radius: 10px 10px 0 0 !important;
    padding: 8px 12px !important;
    transition: all 0.15s ease !important;
    white-space: nowrap !important;
  }}
  button[data-baseweb="tab"]:hover {{
    color: {v['accent']} !important;
    background: {v['tab_active_bg']} !important;
  }}
  button[data-baseweb="tab"][aria-selected="true"] {{
    color: {v['accent']} !important;
    background: {v['tab_active_bg']} !important;
    font-weight: 700 !important;
  }}
  div[data-baseweb="tab-highlight"] {{
    background-color: {v['accent']} !important;
    height: 3px !important;
    border-radius: 99px !important;
  }}
  [data-testid="stTabs"] button[aria-label*="scroll"],
  [data-testid="stTabs"] div[data-baseweb="tab-list"] ~ button,
  [data-testid="stTabs"] button[kind="headerNoPadding"] {{
    background: {v['surface_2']} !important;
    color: {v['text']} !important;
    border: 1px solid {v['border']} !important;
    border-radius: 8px !important;
  }}
  [data-testid="stTabs"] button[aria-label*="scroll"] svg,
  [data-testid="stTabs"] div[data-baseweb="tab-list"] ~ button svg {{
    fill: {v['text']} !important;
    color: {v['text']} !important;
  }}

  [data-testid="stPlotlyChart"] {{
    background: {v['chart_card_bg']};
    border: 1px solid {v['border']};
    border-radius: 16px;
    padding: 8px 10px 4px 10px;
    box-shadow: {v['shadow']};
  }}

  /* ── Premium KPI Cards & Boxes ── */
  .kpi-card {{
    background: {v['surface']};
    border-radius: 18px;
    padding: 15px 16px;
    border: 1px solid {v['border']};
    border-left: 5px solid {v['accent']};
    box-shadow: {v['shadow']};
    margin-bottom: 12px;
    min-height: 138px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    position: relative;
    overflow: hidden;
    transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
  }}
  .kpi-card:hover {{
    transform: translateY(-3px);
    box-shadow: {v['shadow_hover']};
    border-color: {v['border_strong']};
  }}
  .kpi-top {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
  }}
  .kpi-label {{
    font-size: 10.5px;
    font-weight: 800;
    color: {v['muted']};
    text-transform: uppercase;
    letter-spacing: 0.05em;
    line-height: 1.25;
  }}
  .kpi-icon-chip {{
    width: 32px;
    height: 32px;
    border-radius: 10px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 15px;
    flex-shrink: 0;
  }}
  .kpi-value {{
    font-size: clamp(18px, 1.55vw, 24px);
    font-weight: 800;
    color: {v['text']};
    margin-top: 6px;
    line-height: 1.15;
    letter-spacing: -0.02em;
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }}
  .kpi-sub {{
    display: inline-block;
    align-self: flex-start;
    max-width: 100%;
    font-size: 11px;
    font-weight: 600;
    color: {v['text_soft']};
    background: {v['surface_2']};
    border: 1px solid {v['border']};
    padding: 3px 8px;
    border-radius: 8px;
    margin-top: 8px;
    line-height: 1.3;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}
  .status-banner {{
    background: {v['banner_bg']};
    border: 1px solid {v['banner_border']};
    color: {v['banner_text']};
    padding: 11px 16px;
    border-radius: 13px;
    font-size: 13px;
    font-weight: 600;
    margin-bottom: 14px;
  }}
  .section-box {{
    background: {v['surface']};
    border: 1px solid {v['border']};
    border-radius: 16px;
    padding: 18px;
    margin-bottom: 12px;
    color: {v['text']};
    box-shadow: {v['shadow']};
  }}
  .sale-summary-box {{
    background: {v['sale_box_bg']};
    border: 1.5px solid {v['sale_box_border']};
    border-radius: 16px;
    padding: 18px;
    margin-bottom: 12px;
    color: {v['text']};
    box-shadow: {v['shadow']};
    font-variant-numeric: tabular-nums;
  }}
  .sale-summary-box .grand-row {{
    color: {v['sale_box_text']};
  }}
  .pur-summary-box {{
    background: {v['pur_box_bg']};
    border: 1.5px solid {v['pur_box_border']};
    border-radius: 16px;
    padding: 18px;
    margin-bottom: 12px;
    color: {v['text']};
    box-shadow: {v['shadow']};
    font-variant-numeric: tabular-nums;
  }}
  .pur-summary-box .grand-row {{
    color: {v['pur_box_text']};
  }}

  /* ── Interactive Buttons (covers Streamlit 1.35+ primaryFormSubmit & link/upload buttons) ── */
  div.stButton > button,
  div.stDownloadButton > button,
  div.stFormSubmitButton > button,
  div.stLinkButton > a,
  [data-testid="stFileUploader"] button {{
    border-radius: 12px !important;
    font-weight: 600 !important;
    transition: all 0.17s ease !important;
    white-space: nowrap !important;
  }}
  /* All Primary Buttons (including form submit buttons!) */
  div.stButton > button[kind="primary"],
  div.stButton > button[data-testid="stBaseButton-primary"],
  div.stDownloadButton > button[kind="primary"],
  div.stDownloadButton > button[data-testid="stBaseButton-primary"],
  div.stLinkButton > a[kind="primary"],
  div.stLinkButton > a[data-testid="stBaseLinkButton-primary"],
  div.stFormSubmitButton > button[kind="primary"],
  div.stFormSubmitButton > button[kind="primaryFormSubmit"],
  div.stFormSubmitButton > button[data-testid="stBaseButton-primaryFormSubmit"],
  div.stFormSubmitButton > button[data-testid="baseButton-primaryFormSubmit"] {{
    background: {v['btn_grad']} !important;
    border: 1px solid {v['btn_border']} !important;
    color: #ffffff !important;
    box-shadow: 0 4px 14px {v['accent_glow']} !important;
  }}
  div.stButton > button[kind="primary"] *,
  div.stButton > button[data-testid="stBaseButton-primary"] *,
  div.stDownloadButton > button[kind="primary"] *,
  div.stDownloadButton > button[data-testid="stBaseButton-primary"] *,
  div.stLinkButton > a[kind="primary"] *,
  div.stLinkButton > a[data-testid="stBaseLinkButton-primary"] *,
  div.stFormSubmitButton > button[kind="primary"] *,
  div.stFormSubmitButton > button[kind="primaryFormSubmit"] *,
  div.stFormSubmitButton > button[data-testid="stBaseButton-primaryFormSubmit"] *,
  div.stFormSubmitButton > button[data-testid="baseButton-primaryFormSubmit"] * {{
    color: #ffffff !important;
    font-weight: 700 !important;
  }}
  div.stButton > button[kind="primary"]:hover,
  div.stDownloadButton > button[kind="primary"]:hover,
  div.stLinkButton > a[kind="primary"]:hover,
  div.stFormSubmitButton > button[kind="primaryFormSubmit"]:hover,
  div.stFormSubmitButton > button[data-testid="stBaseButton-primaryFormSubmit"]:hover {{
    background: {v['btn_grad_hover']} !important;
    transform: translateY(-1px);
    box-shadow: 0 7px 20px {v['accent_glow']} !important;
  }}
  /* All Secondary / Default Buttons, Form Submits, Links, Downloads & File Upload button */
  div.stButton > button[kind="secondary"],
  div.stButton > button[data-testid="stBaseButton-secondary"],
  div.stDownloadButton > button[kind="secondary"],
  div.stDownloadButton > button[data-testid="stBaseButton-secondary"],
  div.stFormSubmitButton > button[kind="secondary"],
  div.stFormSubmitButton > button[kind="secondaryFormSubmit"],
  div.stFormSubmitButton > button[data-testid="stBaseButton-secondaryFormSubmit"],
  div.stFormSubmitButton > button[data-testid="baseButton-secondaryFormSubmit"],
  div.stLinkButton > a[kind="secondary"],
  div.stLinkButton > a[data-testid="stBaseLinkButton-secondary"],
  div.stLinkButton > a:not([kind="primary"]):not([data-testid="stBaseLinkButton-primary"]),
  [data-testid="stFileUploader"] button {{
    background: {v['surface_2']} !important;
    color: {v['text']} !important;
    border: 1px solid {v['border_strong']} !important;
    box-shadow: 0 2px 6px rgba(15, 23, 42, {'0.24' if dark else '0.04'});
  }}
  div.stButton > button[kind="secondary"] *,
  div.stButton > button[data-testid="stBaseButton-secondary"] *,
  div.stDownloadButton > button[kind="secondary"] *,
  div.stDownloadButton > button[data-testid="stBaseButton-secondary"] *,
  div.stFormSubmitButton > button[kind="secondary"] *,
  div.stFormSubmitButton > button[kind="secondaryFormSubmit"] *,
  div.stFormSubmitButton > button[data-testid="stBaseButton-secondaryFormSubmit"] *,
  div.stFormSubmitButton > button[data-testid="baseButton-secondaryFormSubmit"] *,
  div.stLinkButton > a[kind="secondary"] *,
  div.stLinkButton > a[data-testid="stBaseLinkButton-secondary"] *,
  div.stLinkButton > a:not([kind="primary"]):not([data-testid="stBaseLinkButton-primary"]) *,
  [data-testid="stFileUploader"] button * {{
    color: {v['text']} !important;
  }}
  div.stButton > button[kind="secondary"]:hover,
  div.stDownloadButton > button[kind="secondary"]:hover,
  div.stFormSubmitButton > button[kind="secondaryFormSubmit"]:hover,
  div.stLinkButton > a[kind="secondary"]:hover,
  [data-testid="stFileUploader"] button:hover {{
    background: {v['surface_hover']} !important;
    border-color: {v['accent']} !important;
    transform: translateY(-1px);
  }}
  div.stLinkButton > a {{
    text-align: center !important;
    justify-content: center !important;
  }}

  /* ── PREMIUM INTERACTIVE SIDEBAR ── */
  @media (min-width: 768px) {{
    section[data-testid="stSidebar"][aria-expanded="true"] {{
      min-width: 295px !important;
      max-width: 310px !important;
      width: 300px !important;
    }}
    section[data-testid="stSidebar"][aria-expanded="false"] {{
      min-width: 0 !important;
      max-width: 0 !important;
      width: 0 !important;
      margin-left: 0 !important;
      padding: 0 !important;
      border-right: none !important;
      box-shadow: none !important;
      overflow: hidden !important;
    }}
  }}
  /* Let dashboard expand cleanly when sidebar is collapsed */
  .block-container {{
    max-width: 100% !important;
    padding-left: 1.4rem !important;
    padding-right: 1.4rem !important;
    padding-top: 2.2rem !important;
    transition: padding 0.2s ease;
  }}
  section[data-testid="stSidebar"] {{
    background: {v['sb_bg']} !important;
    border-right: 1px solid {v['border']} !important;
    box-shadow: {v['shadow']};
    transition: width 0.2s ease, min-width 0.2s ease, max-width 0.2s ease;
  }}
  section[data-testid="stSidebar"] > div:first-child {{
    padding: 1rem 0.95rem 1.4rem 0.95rem !important;
  }}
  .sb-brand {{
    background: {v['sb_card']};
    border: {v['sb_card_border']};
    border-radius: 18px;
    padding: 16px 16px 14px 16px;
    color: {v['sb_card_text']} !important;
    box-shadow: 0 10px 26px {v['accent_glow']};
    margin-bottom: 12px;
  }}
  .sb-brand-row {{
    display: flex;
    align-items: center;
    gap: 12px;
  }}
  .sb-icon-tile {{
    width: 46px;
    height: 46px;
    border-radius: 14px;
    background: {v['sb_icon_bg']};
    border: 1px solid rgba(255, 255, 255, 0.18);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 23px;
    flex-shrink: 0;
  }}
  .sb-shop-name {{
    font-size: 17.5px;
    font-weight: 800;
    color: {v['sb_card_text']} !important;
    line-height: 1.2;
    letter-spacing: -0.015em;
    word-break: break-word;
  }}
  .sb-shop-sub {{
    font-size: 11.5px;
    color: {v['sb_card_sub']} !important;
    margin-top: 2px;
  }}
  .sb-badges {{
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
    margin-top: 12px;
  }}
  .sb-badge {{
    background: {v['sb_badge_bg']};
    border: 1px solid rgba(255, 255, 255, 0.16);
    color: {v['sb_card_text']} !important;
    font-size: 11px;
    font-weight: 700;
    padding: 3px 10px;
    border-radius: 99px;
    letter-spacing: 0.02em;
  }}
  .sb-stats-row {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
    margin-bottom: 14px;
  }}
  .sb-stat-pill {{
    background: {v['sb_pill_bg']};
    border: 1px solid {v['sb_pill_border']};
    border-radius: 13px;
    padding: 10px 11px;
    text-align: left;
    box-shadow: 0 2px 8px rgba(15, 23, 42, {'0.24' if dark else '0.03'});
  }}
  .sb-stat-lbl {{
    font-size: 10px;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: {v['muted']} !important;
  }}
  .sb-stat-val {{
    font-size: 15px;
    font-weight: 800;
    color: {v['text']} !important;
    margin-top: 3px;
    font-variant-numeric: tabular-nums;
  }}
  .sb-section-lbl {{
    font-size: 10px;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.09em;
    color: {v['muted']} !important;
    margin: 13px 4px 6px 4px;
  }}
  /* Spacious left-aligned interactive nav buttons */
  section[data-testid="stSidebar"] div.stButton > button {{
    min-height: 44px !important;
    padding: 0.45rem 0.9rem !important;
    font-size: 14px !important;
    border-radius: 12px !important;
    margin-bottom: 3px !important;
    justify-content: flex-start !important;
    text-align: left !important;
  }}
  section[data-testid="stSidebar"] div.stButton > button p {{
    font-size: 14px !important;
    font-weight: 600 !important;
    margin: 0 !important;
  }}
  section[data-testid="stSidebar"] div.stButton > button[kind="primary"],
  section[data-testid="stSidebar"] div.stButton > button[data-testid="stBaseButton-primary"] {{
    background: {v['btn_grad']} !important;
    border: 1px solid {v['btn_border']} !important;
    color: #ffffff !important;
    box-shadow: 0 6px 16px {v['accent_glow']} !important;
  }}
  section[data-testid="stSidebar"] div.stButton > button[kind="primary"] *,
  section[data-testid="stSidebar"] div.stButton > button[data-testid="stBaseButton-primary"] * {{
    color: #ffffff !important;
    font-weight: 700 !important;
  }}
  section[data-testid="stSidebar"] div.stButton > button[kind="secondary"],
  section[data-testid="stSidebar"] div.stButton > button[data-testid="stBaseButton-secondary"] {{
    background: transparent !important;
    border: 1px solid transparent !important;
    color: {v['text_soft']} !important;
    box-shadow: none !important;
  }}
  section[data-testid="stSidebar"] div.stButton > button[kind="secondary"] *,
  section[data-testid="stSidebar"] div.stButton > button[data-testid="stBaseButton-secondary"] * {{
    color: {v['text_soft']} !important;
  }}
  section[data-testid="stSidebar"] div.stButton > button[kind="secondary"]:hover,
  section[data-testid="stSidebar"] div.stButton > button[data-testid="stBaseButton-secondary"]:hover {{
    background: {v['accent_soft']} !important;
    border-color: {v['border']} !important;
    transform: translateX(4px);
  }}
  section[data-testid="stSidebar"] div.stButton > button[kind="secondary"]:hover *,
  section[data-testid="stSidebar"] div.stButton > button[data-testid="stBaseButton-secondary"]:hover * {{
    color: {v['accent']} !important;
  }}
  /* Theme toggle buttons centered */
  section[data-testid="stSidebar"] div[data-testid="stHorizontalBlock"] div.stButton > button {{
    justify-content: center !important;
    text-align: center !important;
    min-height: 38px !important;
    font-size: 13px !important;
  }}
  .sb-footer-note {{
    background: {v['sb_pill_bg']};
    border: 1px solid {v['sb_pill_border']};
    border-radius: 13px;
    padding: 11px 12px;
    font-size: 11.5px;
    line-height: 1.5;
    color: {v['muted']} !important;
    margin-top: 12px;
  }}
</style>
"""


def style_plotly(fig: go.Figure, dark: bool) -> go.Figure:
    """Apply consistent premium Light/Dark fintech styling to Plotly charts."""
    font_color = "#e2e8f0" if dark else "#1e293b"
    muted_color = "#94a3b8" if dark else "#64748b"
    grid_color = "rgba(148, 163, 184, 0.14)" if dark else "rgba(148, 163, 184, 0.22)"
    hover_bg = "#1e293b" if dark else "#ffffff"
    hover_border = "#475569" if dark else "#cbd5e1"
    fig.update_layout(
        template="plotly_dark" if dark else "plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=font_color, family="Plus Jakarta Sans, Inter, sans-serif", size=12),
        xaxis=dict(gridcolor=grid_color, linecolor=grid_color, tickfont=dict(color=muted_color), zeroline=False),
        yaxis=dict(gridcolor=grid_color, linecolor=grid_color, tickfont=dict(color=muted_color), zeroline=False),
        hoverlabel=dict(
            bgcolor=hover_bg,
            bordercolor=hover_border,
            font=dict(color=font_color, family="Plus Jakarta Sans, Inter, sans-serif", size=12.5),
        ),
        legend_font=dict(color=font_color, size=12),
    )
    return fig


st.markdown(build_theme_css(is_dark), unsafe_allow_html=True)


def kpi_card(label: str, value: str, sub: str = "", color: str = "#4f46e5", icon: str = "") -> None:
    safe_color = html.escape(color)
    icon_html = (
        f'<div class="kpi-icon-chip" style="background:{safe_color}1f;border:1px solid {safe_color}40;">{html.escape(icon)}</div>'
        if icon
        else ""
    )
    st.markdown(
        f"""
        <div class="kpi-card" style="border-left-color:{safe_color};">
          <div class="kpi-top">
            <div class="kpi-label">{html.escape(label)}</div>
            {icon_html}
          </div>
          <div class="kpi-value">{html.escape(value)}</div>
          {f'<div class="kpi-sub">{html.escape(sub)}</div>' if sub else ''}
        </div>
        """,
        unsafe_allow_html=True,
    )


def go_to(page_key: str) -> None:
    st.session_state["nav_page"] = page_key
    st.rerun()


# ── OPTIONAL 4-DIGIT PIN LOCK ─────────────────────────────────────────────────

if settings.get("pin_enabled") == "1" and settings.get("pin_hash") and not st.session_state["pin_unlocked"]:
    st.title("🔒 " + (settings.get("shop_name") or "VyaparDesk"))
    st.caption("Enter your 4-digit shop PIN to open your records.")
    with st.form("pin_unlock_form"):
        entered = st.text_input("Shop PIN", type="password", max_chars=8)
        submitted = st.form_submit_button("Unlock App", type="primary")
        if submitted:
            if hash_pin(entered) == settings["pin_hash"]:
                st.session_state["pin_unlocked"] = True
                st.rerun()
            else:
                st.error("Incorrect PIN. Please try again.")
    st.stop()


# ── PREMIUM INTERACTIVE SIDEBAR ───────────────────────────────────────────────

fy_label, _, _ = get_financial_year()
_today_iso = date.today().isoformat()
_sb_today_sales_df = db.get_sales_df(_today_iso, _today_iso)
_sb_today_total = float(_sb_today_sales_df["total_amount"].sum()) if not _sb_today_sales_df.empty else 0.0
_sb_prods_df = db.list_products()
_sb_low_count = int((_sb_prods_df["stock_qty"] <= _sb_prods_df["low_stock_limit"]).sum()) if not _sb_prods_df.empty else 0
_cart_count = len(st.session_state["sale_cart"])
_pur_cart_count = len(st.session_state["pur_cart"])

NAV_SECTIONS = [
    (
        "DAILY OPERATIONS" if lang == "en" else "ROZANA KAAM",
        [
            ("home", f"🏠  {t(lang, 'nav_home')}"),
            ("billing", f"🧾  {t(lang, 'nav_billing')}" + (f"  •  {_cart_count}" if _cart_count else "")),
            ("purchase", f"📦  {t(lang, 'nav_purchase')}" + (f"  •  {_pur_cart_count}" if _pur_cart_count else "")),
        ],
    ),
    (
        "RECORDS & MONEY" if lang == "en" else "STOCK AUR HISAAB",
        [
            ("stock", f"📋  {t(lang, 'nav_stock')}" + (f"  •  {_sb_low_count}!" if _sb_low_count else "")),
            ("khata", f"📒  {t(lang, 'nav_khata')}"),
            ("expenses", f"💸  {t(lang, 'nav_expenses')}"),
        ],
    ),
    (
        "INSIGHTS & SYSTEM" if lang == "en" else "REPORTS AUR SETTINGS",
        [
            ("reports", f"📊  {t(lang, 'nav_reports')}"),
            ("settings", f"⚙️  {t(lang, 'nav_settings')}"),
        ],
    ),
]

with st.sidebar:
    # Branded Shop Header Card
    _shop_display = html.escape(settings.get("shop_name") or "Apna business")
    _sub_display = html.escape(t(lang, "app_subtitle"))
    st.markdown(
        f"""
        <div class="sb-brand">
          <div class="sb-brand-row">
            <div class="sb-icon-tile">🏪</div>
            <div>
              <div class="sb-shop-name">{_shop_display}</div>
              <div class="sb-shop-sub">{_sub_display}</div>
            </div>
          </div>
          <div class="sb-badges">
            <span class="sb-badge">📅 {html.escape(fy_label)}</span>
            <span class="sb-badge">{html.escape(fmt_date(date.today()))}</span>
          </div>
        </div>
        <div class="sb-stats-row">
          <div class="sb-stat-pill">
            <div class="sb-stat-lbl">{'Today Sales' if lang == 'en' else 'Aaj ki Bikri'}</div>
            <div class="sb-stat-val" style="color:{'#34d399' if is_dark else '#059669'} !important;">{html.escape(format_inr_short(_sb_today_total))}</div>
          </div>
          <div class="sb-stat-pill">
            <div class="sb-stat-lbl">{'Stock Alerts' if lang == 'en' else 'Maal Alert'}</div>
            <div class="sb-stat-val" style="color:{('#f59e0b' if is_dark else '#d97706') if _sb_low_count else ('#34d399' if is_dark else '#059669')} !important;">
              {f'⚠️ {_sb_low_count} Low' if _sb_low_count else '✅ All OK'}
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Interactive Grouped Navigation Buttons
    for section_title, items in NAV_SECTIONS:
        st.markdown(f"<div class='sb-section-lbl'>{html.escape(section_title)}</div>", unsafe_allow_html=True)
        for key, label in items:
            is_active = st.session_state["nav_page"] == key
            if st.button(
                label,
                key=f"sb_nav_{key}",
                type="primary" if is_active else "secondary",
                use_container_width=True,
            ):
                if not is_active:
                    st.session_state["nav_page"] = key
                    st.rerun()

    # Theme Mode Switcher (Dark / Light)
    st.markdown(
        f"<div class='sb-section-lbl' style='margin-top:16px;'>{'APPEARANCE' if lang == 'en' else 'DISPLAY MODE'}</div>",
        unsafe_allow_html=True,
    )
    tm1, tm2 = st.columns(2)
    with tm1:
        if st.button("☀️ Light", key="sb_theme_light", type="primary" if not is_dark else "secondary", use_container_width=True):
            if is_dark:
                db.update_settings({"theme_mode": "light"})
                st.rerun()
    with tm2:
        if st.button("🌙 Dark", key="sb_theme_dark", type="primary" if is_dark else "secondary", use_container_width=True):
            if not is_dark:
                db.update_settings({"theme_mode": "dark"})
                st.rerun()

    # Language Selector
    lang_choice = st.selectbox(
        "🌐 Language / भाषा",
        options=["en", "hi"],
        index=0 if lang == "en" else 1,
        format_func=lambda x: "English" if x == "en" else "English + Hinglish",
        key="sb_lang_select",
    )
    if lang_choice != lang:
        db.update_settings({"language": lang_choice})
        st.rerun()

    st.markdown(
        f"<div class='sb-footer-note'>💡 {html.escape(t(lang, 'cloud_note'))}</div>",
        unsafe_allow_html=True,
    )

if settings.get("is_demo_data") == "1":
    st.markdown(f"<div class='status-banner'>ℹ️ {t(lang, 'demo_banner')}</div>", unsafe_allow_html=True)

page = st.session_state["nav_page"]


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 1: HOME (TODAY'S DASHBOARD)
# ══════════════════════════════════════════════════════════════════════════════

if page == "home":
    _hero_shop = html.escape(settings.get("shop_name") or "Apna business")
    _hero_sub = html.escape(
        "Live sales, profit, stock & Udhar overview — ready for action."
        if lang == "en"
        else "Aaj ki bikri, munafa, stock aur udhar — sab ek jagah."
    )
    st.markdown(
        f"""
        <div class="hero-banner">
          <div>
            <div class="hero-title">✨ {_hero_shop}</div>
            <div class="hero-sub">{_hero_sub}</div>
          </div>
          <div class="hero-pills">
            <span class="hero-pill">📅 {html.escape(fy_label)}</span>
            <span class="hero-pill">🗓️ {html.escape(fmt_date(date.today()))}</span>
            <span class="hero-pill">{'🌙 Dark Mode' if is_dark else '☀️ Light Mode'}</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Quick action buttons (short labels prevent truncation on laptop screens)
    qa1, qa2, qa3, qa4 = st.columns(4)
    with qa1:
        if st.button("🧾 New Bill" if lang == "en" else "🧾 Naya Bill", type="primary", use_container_width=True):
            go_to("billing")
    with qa2:
        if st.button("📦 Restock" if lang == "en" else "📦 Khareed", use_container_width=True):
            go_to("purchase")
    with qa3:
        if st.button("💸 Expense" if lang == "en" else "💸 Kharcha", use_container_width=True):
            go_to("expenses")
    with qa4:
        if st.button("📒 Khata", use_container_width=True):
            go_to("khata")

    today_s = date.today().isoformat()
    month_start = date.today().replace(day=1).isoformat()

    cashbook = db.get_daily_cashbook(today_s)
    m_sales = db.get_sales_df(month_start, today_s)
    m_exp = db.get_expenses_df(month_start, today_s)
    prods = db.list_products()
    cust_bal = db.get_party_balances("customer")
    supp_bal = db.get_party_balances("supplier")

    month_rev = float(m_sales["total_amount"].sum()) if not m_sales.empty else 0.0
    month_gp = float(m_sales["gross_profit"].sum()) if not m_sales.empty else 0.0
    month_exp_tot = float(m_exp["amount"].sum()) if not m_exp.empty else 0.0
    month_net = month_gp - month_exp_tot
    stock_val = float((prods["stock_qty"] * prods["cost_price"]).sum()) if not prods.empty else 0.0
    low_stock_df = prods[prods["stock_qty"] <= prods["low_stock_limit"]] if not prods.empty else pd.DataFrame()
    tot_cust_due = float(cust_bal.loc[cust_bal["balance_due"] > 0, "balance_due"].sum()) if not cust_bal.empty else 0.0
    tot_supp_due = float(supp_bal.loc[supp_bal["balance_due"] > 0, "balance_due"].sum()) if not supp_bal.empty else 0.0

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        kpi_card(t(lang, "today_sales"), format_inr(cashbook["total_sales"]), f"{cashbook['bill_count']} {t(lang, 'bills')} | UPI: {format_inr(cashbook['upi_sales'])}", "#6366f1" if is_dark else "#4f46e5", "₹")
    with c2:
        kpi_card(t(lang, "today_profit"), format_inr(cashbook["net_profit"]), f"Expenses: {format_inr(cashbook['total_expenses'])}", ("#10b981" if is_dark else "#059669") if cashbook["net_profit"] >= 0 else ("#fb7185" if is_dark else "#e11d48"), "📈" if cashbook["net_profit"] >= 0 else "📉")
    with c3:
        kpi_card(t(lang, "month_sales"), format_inr(month_rev), f"{len(m_sales)} {t(lang, 'bills')} | {t(lang, 'month_profit')}: {format_inr(month_net)}", "#38bdf8" if is_dark else "#0284c7", "🗓️")
    with c4:
        kpi_card(t(lang, "cash_in_drawer"), format_inr(cashbook["expected_cash"]), f"Opening: {format_inr(cashbook['opening_cash'])}", "#a78bfa" if is_dark else "#7c3aed", "💵")

    c5, c6, c7, c8 = st.columns(4)
    with c5:
        kpi_card(t(lang, "stock_value"), format_inr(stock_val), f"{len(prods)} items in catalog", "#818cf8" if is_dark else "#6366f1", "📦")
    with c6:
        kpi_card(t(lang, "low_stock_alert"), f"{len(low_stock_df)} items", "Restock soon" if len(low_stock_df) else "Healthy inventory", ("#f59e0b" if is_dark else "#d97706") if len(low_stock_df) else ("#10b981" if is_dark else "#059669"), "⚠️" if len(low_stock_df) else "✅")
    with c7:
        kpi_card(t(lang, "customer_due"), format_inr(tot_cust_due), "Pending from customers", ("#fb7185" if is_dark else "#e11d48") if tot_cust_due > 0 else ("#10b981" if is_dark else "#059669"), "📒")
    with c8:
        kpi_card(t(lang, "supplier_due"), format_inr(tot_supp_due), "Payable to suppliers", ("#f59e0b" if is_dark else "#d97706") if tot_supp_due > 0 else ("#10b981" if is_dark else "#059669"), "🚚")

    st.divider()

    left, right = st.columns(2)
    with left:
        st.subheader(f"⚠️ {t(lang, 'low_stock_title')}")
        if low_stock_df.empty:
            st.success("All items are comfortably in stock! 🎉")
        else:
            disp = low_stock_df[["name", "stock_qty", "unit", "low_stock_limit"]].copy()
            disp["Status"] = disp["stock_qty"].apply(lambda q: "🔴 Out of Stock" if q <= 0 else "🟡 Low Stock")
            disp.columns = ["Item", "In Stock", "Unit", "Alert Limit", "Status"]
            st.dataframe(disp, hide_index=True, use_container_width=True)
            if st.button("📦 Restock Low Items", key="home_restock_btn"):
                go_to("purchase")

    with right:
        st.subheader(f"💰 {t(lang, 'udhar_title')}")
        due_df = cust_bal[cust_bal["balance_due"] > 0.01].copy() if not cust_bal.empty else pd.DataFrame()
        if due_df.empty:
            st.success("No pending customer Udhar! 🎉")
        else:
            for _, row in due_df.head(6).iterrows():
                r1, r2, r3 = st.columns([2.0, 1.5, 1.5])
                r1.markdown(f"**{html.escape(str(row['name']))}**  \n<small>{html.escape(str(row['phone'] or 'No phone'))}</small>", unsafe_allow_html=True)
                r2.markdown(f"<span style='color:{'#fb7185' if is_dark else '#e11d48'};font-weight:800;white-space:nowrap;'>{format_inr(row['balance_due'], 2)}</span>", unsafe_allow_html=True)
                wa_url = build_whatsapp_reminder_url(row["name"], row["phone"], float(row["balance_due"]), settings)
                r3.link_button("📲 Remind", wa_url, use_container_width=True)

    # Trend chart (last 30 days)
    st.divider()
    st.subheader("📈 Sales Trend (Last 30 Days)")
    last30_start = (date.today() - timedelta(days=29)).isoformat()
    s30 = db.get_sales_df(last30_start, today_s)
    if not s30.empty:
        daily = (
            s30.groupby("sale_date", as_index=False)
            .agg(Sales=("total_amount", "sum"), Gross_Profit=("gross_profit", "sum"))
            .sort_values("sale_date")
        )
        fig = go.Figure()
        fig.add_trace(go.Bar(
            x=daily["sale_date"],
            y=daily["Sales"],
            name="Sales (₹)",
            marker=dict(color="#6366f1" if is_dark else "#4f46e5", cornerradius=6),
            opacity=0.90,
            hovertemplate="₹%{y:,.0f}<extra>Sales</extra>",
        ))
        fig.add_trace(go.Scatter(
            x=daily["sale_date"],
            y=daily["Gross_Profit"],
            name="Gross Profit (₹)",
            mode="lines+markers",
            line=dict(color="#34d399" if is_dark else "#059669", width=3, shape="spline"),
            marker=dict(size=6, color="#34d399" if is_dark else "#059669"),
            fill="tozeroy",
            fillcolor="rgba(16, 185, 129, 0.14)" if is_dark else "rgba(5, 150, 105, 0.09)",
            hovertemplate="₹%{y:,.0f}<extra>Gross Profit</extra>",
        ))
        fig.update_layout(
            height=320,
            margin=dict(l=12, r=26, t=52, b=20),
            yaxis_title="₹",
            xaxis_title="",
            hovermode="x unified",
            legend=dict(orientation="h", yanchor="bottom", y=1.06, xanchor="left", x=0),
        )
        st.plotly_chart(style_plotly(fig, is_dark), use_container_width=True, config={"displayModeBar": False})
    else:
        st.info(t(lang, "no_data"))


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 2: NEW BILL / QUICK SALE ENTRY (AUTO-DEDUCT STOCK + WHATSAPP SHARE)
# ══════════════════════════════════════════════════════════════════════════════

elif page == "billing":
    st.title(f"🧾 {t(lang, 'nav_billing')}")
    st.caption("Save a bill → Stock is **automatically deducted** → Share on **WhatsApp** or **Print PDF**.")

    prods = db.list_products()
    customers = db.list_parties("customer")

    if prods.empty:
        st.warning("No items in your shop yet. Please add items in Stock / Inventory first.")
        if st.button("Go to Stock / Inventory"):
            go_to("stock")
        st.stop()

    col_left, col_right = st.columns([1.2, 1.0])

    # ── Add items to cart ──
    with col_left:
        st.markdown("### 1. Select Items")
        prod_map = {
            f"{r['name']}  |  {format_inr(r['selling_price'], 2)}  |  Stock: {float(r['stock_qty']):g} {r['unit']}": r
            for _, r in prods.iterrows()
        }
        chosen_label = st.selectbox("Item / Product", options=list(prod_map.keys()), key="sale_item_picker")
        chosen_prod = prod_map[chosen_label]
        with st.form(f"add_sale_item_form_{int(chosen_prod['id'])}", clear_on_submit=True):
            f1, f2, f3 = st.columns([1.0, 1.25, 1.0])
            qty = f1.number_input("Qty", min_value=0.1, value=1.0, step=1.0)
            rate = f2.number_input("Rate (₹)", min_value=0.0, value=float(chosen_prod["selling_price"]), step=10.0)
            disc_pct = f3.number_input("Disc (%)", min_value=0.0, max_value=100.0, value=0.0, step=1.0)
            add_clicked = st.form_submit_button("➕ Add to Bill", type="primary", use_container_width=True)
            if add_clicked:
                if not allow_neg_stock and qty > float(chosen_prod["stock_qty"]):
                    st.error(f"Only {float(chosen_prod['stock_qty']):g} {chosen_prod['unit']} available in stock!")
                else:
                    st.session_state["sale_cart"].append({
                        "product_id": int(chosen_prod["id"]),
                        "product_name": chosen_prod["name"],
                        "unit": chosen_prod["unit"],
                        "quantity": qty,
                        "unit_price": rate,
                        "discount_pct": disc_pct,
                        "gst_rate": float(chosen_prod["gst_rate"]),
                        "available": float(chosen_prod["stock_qty"]),
                    })
                    st.rerun()

        # Cart display
        st.markdown("### 2. Current Bill Items")
        gst_on = st.checkbox("Apply GST on this bill", value=gst_default_on, key="sale_gst_toggle")
        cart = st.session_state["sale_cart"]
        if not cart:
            st.info("Your bill is empty. Add items above.")
        else:
            totals_sub, totals_disc, totals_gst, totals_grand = 0.0, 0.0, 0.0, 0.0
            for idx, item in enumerate(cart):
                calc = calculate_line_amounts(item["quantity"], item["unit_price"], item["discount_pct"], item["gst_rate"], gst_on)
                totals_sub += calc["gross"]
                totals_disc += calc["discount_amount"]
                totals_gst += calc["gst_amount"]
                totals_grand += calc["line_total"]
                rc1, rc2, rc3, rc4 = st.columns([2.6, 1.1, 1.3, 0.6])
                rc1.markdown(f"**{html.escape(str(item['product_name']))}**  \n<small>{item['quantity']:g} {html.escape(str(item['unit']))} × {format_inr(item['unit_price'], 2)}" + (f" • Disc {item['discount_pct']:g}%" if item["discount_pct"] > 0 else "") + (f" • GST {item['gst_rate']:g}%" if gst_on else "") + "</small>", unsafe_allow_html=True)
                rc2.markdown(f"<small>GST: {format_inr(calc['gst_amount'], 2)}</small>" if gst_on else "<small>No GST</small>", unsafe_allow_html=True)
                rc3.markdown(f"**{format_inr(calc['line_total'], 2)}**")
                if rc4.button("🗑️", key=f"rm_sale_{idx}"):
                    cart.pop(idx)
                    st.rerun()

            if st.button("Clear Bill Cart", type="secondary"):
                st.session_state["sale_cart"] = []
                st.rerun()

    # ── Customer, Payment & Save ──
    with col_right:
        st.markdown("### 3. Customer & Payment")
        sale_date = st.date_input(t(lang, "date"), value=date.today(), key="sale_date_input")

        cust_options = {"walk_in": t(lang, "walk_in")}
        cust_lookup = {}
        for _, c in customers.iterrows():
            cust_options[str(c["id"])] = f"{c['name']} ({c['phone'] or 'No phone'})"
            cust_lookup[str(c["id"])] = c

        sel_cust_key = st.selectbox("Customer", options=list(cust_options.keys()), format_func=lambda k: cust_options[k])
        with st.expander("➕ Quick Add New Customer"):
            with st.form("quick_add_cust_sale", clear_on_submit=True):
                nc_name = st.text_input("Customer Name *")
                nc_phone = st.text_input("Mobile Number (for WhatsApp bill)")
                nc_state = st.selectbox("State", INDIAN_STATES, index=INDIAN_STATES.index(settings.get("state_name", "Rajasthan")) if settings.get("state_name") in INDIAN_STATES else 0)
                if st.form_submit_button("Save Customer"):
                    if nc_name.strip():
                        db.add_party(nc_name, "customer", nc_phone, "", "", nc_state, 0.0)
                        st.success(f"Added customer: {nc_name}")
                        st.rerun()
                    else:
                        st.error("Please enter customer name.")

        if sel_cust_key == "walk_in":
            cust_id, cust_name, cust_phone, cust_state = None, "Walk-in Customer", "", settings.get("state_name", "Rajasthan")
        else:
            cr = cust_lookup[sel_cust_key]
            cust_id = int(cr["id"])
            cust_name = str(cr["name"])
            cust_phone = str(cr["phone"] or "")
            cust_state = str(cr["state_name"] or settings.get("state_name", "Rajasthan"))

        supply_type = "intra"
        if gst_on:
            default_inter = cust_state.strip().lower() != (settings.get("state_name") or "").strip().lower()
            supply_type = st.radio(
                "GST Type",
                options=["intra", "inter"],
                index=1 if default_inter else 0,
                format_func=lambda x: "Same State (CGST + SGST)" if x == "intra" else "Other State (IGST)",
                horizontal=True,
            )

        # Calculate grand total preview
        sub_p, disc_p, gst_p, grand_p = 0.0, 0.0, 0.0, 0.0
        for item in st.session_state["sale_cart"]:
            c_l = calculate_line_amounts(item["quantity"], item["unit_price"], item["discount_pct"], item["gst_rate"], gst_on)
            sub_p += c_l["gross"]
            disc_p += c_l["discount_amount"]
            gst_p += c_l["gst_amount"]
            grand_p += c_l["line_total"]
        grand_p = round(grand_p, 2)

        st.markdown(
            f"""
            <div class="sale-summary-box">
              <div style="display:flex;justify-content:space-between;font-size:13px;"><span>Subtotal:</span><span>{format_inr(sub_p, 2)}</span></div>
              <div style="display:flex;justify-content:space-between;font-size:13px;"><span>Discount:</span><span>{f'-{format_inr(disc_p, 2)}' if disc_p > 0 else format_inr(0, 2)}</span></div>
              {f'<div style="display:flex;justify-content:space-between;font-size:13px;"><span>GST:</span><span>{format_inr(gst_p, 2)}</span></div>' if gst_on else ''}
              <hr style="margin:8px 0;"/>
              <div class="grand-row" style="display:flex;justify-content:space-between;font-size:20px;font-weight:800;"><span>Grand Total:</span><span>{format_inr(grand_p, 2)}</span></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        pmode = st.selectbox(t(lang, "payment_mode"), PAYMENT_MODES, index=1)
        cash_p = upi_p = card_p = bank_p = 0.0
        paid_now = grand_p
        adv_mode = "Cash"

        if pmode == "Udhar":
            uc1, uc2 = st.columns(2)
            paid_now = uc1.number_input("Advance / Partial Paid Now (₹)", min_value=0.0, max_value=max(0.0, grand_p), value=0.0, step=50.0)
            adv_mode = uc2.selectbox("Advance Mode", ["Cash", "UPI", "Card", "Bank Transfer"], key="sale_adv_mode")
            st.caption(f"Balance added to Customer Udhar: **{format_inr(max(0.0, grand_p - paid_now), 2)}**")
        elif pmode == "Split":
            sc1, sc2 = st.columns(2)
            cash_p = sc1.number_input("Cash Paid (₹)", min_value=0.0, value=0.0, step=50.0)
            upi_p = sc2.number_input("UPI Paid (₹)", min_value=0.0, value=0.0, step=50.0)
            card_p = sc1.number_input("Card Paid (₹)", min_value=0.0, value=0.0, step=50.0)
            bank_p = sc2.number_input("Bank Paid (₹)", min_value=0.0, value=0.0, step=50.0)
            split_tot = round(cash_p + upi_p + card_p + bank_p, 2)
            paid_now = min(grand_p, split_tot)
            if split_tot > grand_p + 0.01:
                st.warning(f"Split total ({format_inr(split_tot, 2)}) exceeds bill total ({format_inr(grand_p, 2)}). Please adjust before saving.")
            else:
                st.caption(f"Paid: **{format_inr(paid_now, 2)}** | Due (Udhar): **{format_inr(max(0.0, grand_p - paid_now), 2)}**")

        notes = st.text_input("Bill Note (optional)", placeholder="e.g., Warranty 1 year, Home delivery")

        if st.button(f"✅ {t(lang, 'save_bill')}", type="primary", use_container_width=True):
            try:
                sale_id, inv_no = db.create_sale(
                    items=st.session_state["sale_cart"],
                    sale_date=sale_date.isoformat(),
                    customer_id=cust_id,
                    customer_name=cust_name,
                    customer_phone=cust_phone,
                    payment_mode=pmode,
                    paid_amount=paid_now,
                    cash_paid=cash_p,
                    upi_paid=upi_p,
                    card_paid=card_p,
                    bank_paid=bank_p,
                    advance_mode=adv_mode,
                    gst_enabled=gst_on,
                    supply_type=supply_type,
                    notes=notes,
                    allow_negative_stock=allow_neg_stock,
                )
                st.session_state["sale_cart"] = []
                st.session_state["last_sale_id"] = sale_id
                st.success(f"Bill **{inv_no}** saved! Stock automatically deducted.")
                st.rerun()
            except ValueError as err:
                st.error(str(err))

    # ── Last Saved Bill Receipt & WhatsApp Share ──
    if st.session_state["last_sale_id"]:
        sale_rec, sale_items = db.get_sale_detail(int(st.session_state["last_sale_id"]))
        if sale_rec:
            st.divider()
            st.subheader(f"✅ Latest Bill: {sale_rec['invoice_no']} — {format_inr(sale_rec['total_amount'], 2)}")
            wa_url = build_whatsapp_bill_url(sale_rec, sale_items, settings)
            receipt_html = generate_receipt_html(sale_rec, sale_items, settings)

            b1, b2, b3 = st.columns(3)
            with b1:
                st.link_button(f"📲 {t(lang, 'share_whatsapp')}", wa_url, type="primary", use_container_width=True)
            with b2:
                st.download_button(
                    f"🖨️ {t(lang, 'download_receipt')}",
                    data=receipt_html.encode("utf-8"),
                    file_name=f"{sale_rec['invoice_no']}.html",
                    mime="text/html",
                    use_container_width=True,
                )
            with b3:
                if st.button("Dismiss Preview", use_container_width=True):
                    st.session_state["last_sale_id"] = None
                    st.rerun()

            with st.expander("Preview Invoice / Receipt", expanded=True):
                components.html(receipt_html, height=520, scrolling=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 3: PURCHASE / RESTOCK ENTRY (AUTO-ADD STOCK)
# ══════════════════════════════════════════════════════════════════════════════

elif page == "purchase":
    st.title(f"📦 {t(lang, 'nav_purchase')}")
    st.caption("Record incoming stock from suppliers → Stock is **automatically added** & cost price updated.")

    prods = db.list_products()
    suppliers = db.list_parties("supplier")

    if prods.empty:
        st.warning("Add your products in Stock / Inventory first, then record purchases here.")
        st.stop()

    col_l, col_r = st.columns([1.2, 1.0])
    with col_l:
        st.markdown("### 1. Add Restocked Items")
        prod_map = {
            f"{r['name']}  |  Stock: {float(r['stock_qty']):g} {r['unit']}  |  Cost: {format_inr(r['cost_price'], 2)}": r
            for _, r in prods.iterrows()
        }
        chosen_lbl = st.selectbox("Item to Restock", options=list(prod_map.keys()), key="pur_item_picker")
        cp = prod_map[chosen_lbl]
        with st.form(f"add_pur_item_form_{int(cp['id'])}", clear_on_submit=True):
            pc1, pc2 = st.columns(2)
            p_qty = pc1.number_input("Quantity Received", min_value=0.1, value=10.0, step=1.0)
            p_cost = pc2.number_input("Purchase Cost / Unit (₹)", min_value=0.0, value=float(cp["cost_price"]), step=10.0)
            if st.form_submit_button("➕ Add to Purchase Bill", type="primary", use_container_width=True):
                st.session_state["pur_cart"].append({
                    "product_id": int(cp["id"]),
                    "product_name": cp["name"],
                    "unit": cp["unit"],
                    "quantity": p_qty,
                    "unit_cost": p_cost,
                    "gst_rate": float(cp["gst_rate"]),
                })
                st.rerun()

        st.markdown("### 2. Purchase Items")
        pur_gst_on = st.checkbox("Supplier bill includes GST", value=gst_default_on, key="pur_gst_on")
        update_avg_cost = st.checkbox("Auto-update weighted average cost price", value=True)
        pur_cart = st.session_state["pur_cart"]
        p_sub, p_gst = 0.0, 0.0
        if not pur_cart:
            st.info("No items added yet.")
        else:
            for idx, it in enumerate(pur_cart):
                lsub = it["quantity"] * it["unit_cost"]
                lgst = (lsub * it["gst_rate"] / 100.0) if pur_gst_on else 0.0
                p_sub += lsub
                p_gst += lgst
                rc1, rc2, rc3 = st.columns([3.0, 1.5, 0.6])
                rc1.markdown(f"**{html.escape(str(it['product_name']))}**  \n<small>{it['quantity']:g} {html.escape(str(it['unit']))} × {format_inr(it['unit_cost'], 2)}" + (f" • GST {it['gst_rate']:g}%" if pur_gst_on else "") + "</small>", unsafe_allow_html=True)
                rc2.markdown(f"**{format_inr(lsub + lgst, 2)}**")
                if rc3.button("🗑️", key=f"rm_pur_{idx}"):
                    pur_cart.pop(idx)
                    st.rerun()

    with col_r:
        st.markdown("### 3. Supplier & Payment")
        pur_date = st.date_input("Purchase Date", value=date.today(), key="pur_date_in")
        sup_opts = {"cash_sup": "Cash / Local Supplier"}
        sup_lookup = {}
        for _, s in suppliers.iterrows():
            sup_opts[str(s["id"])] = f"{s['name']} ({s['phone'] or 'No phone'})"
            sup_lookup[str(s["id"])] = s

        sel_sup = st.selectbox("Supplier", options=list(sup_opts.keys()), format_func=lambda k: sup_opts[k])
        with st.expander("➕ Quick Add New Supplier"):
            with st.form("quick_add_sup", clear_on_submit=True):
                ns_name = st.text_input("Supplier Name *")
                ns_phone = st.text_input("Mobile Number")
                ns_gstin = st.text_input("GSTIN (optional)")
                if st.form_submit_button("Save Supplier"):
                    if ns_name.strip():
                        db.add_party(ns_name, "supplier", ns_phone, "", ns_gstin, settings.get("state_name", ""))
                        st.success(f"Added supplier: {ns_name}")
                        st.rerun()
                    else:
                        st.error("Enter supplier name.")

        if sel_sup == "cash_sup":
            sup_id, sup_name = None, "Cash Supplier"
        else:
            sr = sup_lookup[sel_sup]
            sup_id, sup_name = int(sr["id"]), str(sr["name"])

        sup_bill_no = st.text_input("Supplier Bill / Invoice No. (optional)", placeholder="e.g., WHL-204")
        p_grand = round(p_sub + p_gst, 2)

        st.markdown(
            f"""
            <div class="pur-summary-box">
              <div style="display:flex;justify-content:space-between;font-size:13px;"><span>Subtotal:</span><span>{format_inr(p_sub, 2)}</span></div>
              {f'<div style="display:flex;justify-content:space-between;font-size:13px;"><span>Input GST:</span><span>{format_inr(p_gst, 2)}</span></div>' if pur_gst_on else ''}
              <hr style="margin:8px 0;"/>
              <div class="grand-row" style="display:flex;justify-content:space-between;font-size:20px;font-weight:800;"><span>Total Purchase:</span><span>{format_inr(p_grand, 2)}</span></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        p_mode = st.selectbox("Payment Mode", ["Cash", "UPI", "Bank Transfer", "Card", "Udhar"], key="pur_pmode")
        p_paid = p_grand
        if p_mode == "Udhar":
            p_paid = st.number_input("Paid Now to Supplier (₹)", min_value=0.0, max_value=max(0.0, p_grand), value=0.0, step=100.0)
            st.caption(f"Added to Supplier Payable (Dena Hai): **{format_inr(max(0.0, p_grand - p_paid), 2)}**  \n<small>Tip: For exact Cash Galla tracking, leave Paid Now at ₹0 and log the cash/UPI payment in Party Khata → Suppliers.</small>", unsafe_allow_html=True)

        p_note = st.text_input("Note (optional)", key="pur_note")

        if st.button(f"✅ {t(lang, 'save_purchase')}", type="primary", use_container_width=True):
            try:
                _pid, bill_no = db.create_purchase(
                    items=st.session_state["pur_cart"],
                    purchase_date=pur_date.isoformat(),
                    supplier_id=sup_id,
                    supplier_name=sup_name,
                    supplier_bill_no=sup_bill_no,
                    payment_mode=p_mode,
                    paid_amount=p_paid,
                    gst_enabled=pur_gst_on,
                    update_cost_price=update_avg_cost,
                    notes=p_note,
                )
                st.session_state["pur_cart"] = []
                st.success(f"Purchase **{bill_no}** saved! Stock has been added automatically.")
                st.rerun()
            except ValueError as err:
                st.error(str(err))

    # Recent purchases
    st.divider()
    st.subheader("Recent Purchase Bills")
    p_df = db.get_purchases_df(include_cancelled=True)
    if p_df.empty:
        st.info(t(lang, "no_data"))
    else:
        st.dataframe(
            p_df[["bill_no", "supplier_bill_no", "purchase_date", "supplier_name", "total_amount", "paid_amount", "due_amount", "payment_mode", "status"]],
            hide_index=True,
            use_container_width=True,
        )
        active_p = p_df[p_df["status"] == "active"]
        if not active_p.empty:
            with st.expander("Cancel a Purchase Bill (reverses stock)"):
                cancel_opts = {int(r["id"]): f"{r['bill_no']} — {r['supplier_name']} ({format_inr(r['total_amount'], 2)})" for _, r in active_p.iterrows()}
                cp_id = st.selectbox("Select Purchase Bill", list(cancel_opts.keys()), format_func=lambda k: cancel_opts[k])
                if st.button("Cancel Selected Purchase", type="secondary"):
                    db.cancel_purchase(cp_id)
                    st.success("Purchase cancelled and stock reversed.")
                    st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 4: STOCK / INVENTORY MANAGEMENT
# ══════════════════════════════════════════════════════════════════════════════

elif page == "stock":
    st.title(f"📋 {t(lang, 'nav_stock')}")
    tab_list, tab_add, tab_edit, tab_adj, tab_log, tab_imp = st.tabs([
        "Stock", "➕ Add", "✏️ Edit", "🔄 Adjust", "📜 Log", "📤 Import"
    ])

    prods = db.list_products()

    with tab_list:
        if prods.empty:
            st.info("No items yet. Use the 'Add Item' tab or 'Import CSV/Excel'.")
        else:
            sc1, sc2, sc3 = st.columns([2, 1.2, 1.2])
            search = sc1.text_input("🔍 Search item or SKU")
            cat_filter = sc2.selectbox("Category", ["All"] + sorted(prods["category"].dropna().unique().tolist()))
            status_filter = sc3.selectbox("Stock Status", ["All", "Low Stock", "Out of Stock", "In Stock"])

            view = prods.copy()
            view["Stock Value"] = (view["stock_qty"] * view["cost_price"]).round(2)
            view["Margin %"] = view.apply(
                lambda r: round((r["selling_price"] - r["cost_price"]) / r["selling_price"] * 100, 1) if r["selling_price"] > 0 else 0.0,
                axis=1,
            )
            view["Status"] = view.apply(
                lambda r: "🔴 Out" if r["stock_qty"] <= 0 else ("🟡 Low" if r["stock_qty"] <= r["low_stock_limit"] else "🟢 OK"),
                axis=1,
            )
            if search.strip():
                q = search.strip().lower()
                view = view[view["name"].str.lower().str.contains(q, na=False) | view["sku"].fillna("").str.lower().str.contains(q, na=False)]
            if cat_filter != "All":
                view = view[view["category"] == cat_filter]
            if status_filter == "Low Stock":
                view = view[(view["stock_qty"] > 0) & (view["stock_qty"] <= view["low_stock_limit"])]
            elif status_filter == "Out of Stock":
                view = view[view["stock_qty"] <= 0]
            elif status_filter == "In Stock":
                view = view[view["stock_qty"] > view["low_stock_limit"]]

            m1, m2, m3 = st.columns(3)
            m1.metric("Items Shown", len(view))
            m2.metric("Total Units", f"{view['stock_qty'].sum():,.0f}")
            m3.metric("Stock Value (at Cost)", format_inr(view["Stock Value"].sum()))

            cols_show = ["name", "sku", "category", "stock_qty", "unit", "low_stock_limit", "cost_price", "selling_price", "Margin %", "gst_rate", "Stock Value", "Status"]
            st.dataframe(view[cols_show], hide_index=True, use_container_width=True)

    with tab_add:
        with st.form("add_product_form", clear_on_submit=True):
            a1, a2 = st.columns(2)
            p_name = a1.text_input("Item Name *")
            p_cat = a2.selectbox("Category", PRODUCT_CATEGORIES)
            p_unit = a1.selectbox("Unit", UNITS)
            p_sku = a2.text_input("SKU / Barcode (optional)")
            p_cost = a1.number_input("Purchase Cost (₹) *", min_value=0.0, step=10.0)
            p_sell = a2.number_input("Selling Price / MRP (₹) *", min_value=0.0, step=10.0)
            p_qty = a1.number_input("Opening Stock Qty", min_value=0.0, value=0.0, step=1.0)
            p_low = a2.number_input("Low Stock Alert Limit", min_value=0.0, value=5.0, step=1.0)
            p_gst = a1.selectbox("GST Rate (%)", GST_SLABS, index=3)
            p_hsn = a2.text_input("HSN Code (optional)")
            if st.form_submit_button(f"➕ {t(lang, 'add_item')}", type="primary"):
                if not p_name.strip():
                    st.error("Please enter an item name.")
                else:
                    db.add_product(p_name, p_cat, p_unit, p_cost, p_sell, p_qty, p_low, p_gst, p_hsn, p_sku)
                    st.success(f"Added **{p_name}** to inventory!")
                    st.rerun()

    with tab_edit:
        if prods.empty:
            st.info("No items to edit.")
        else:
            sel_id = st.selectbox("Select Item to Edit", prods["id"].tolist(), format_func=lambda i: prods.loc[prods["id"] == i, "name"].values[0])
            row = prods[prods["id"] == sel_id].iloc[0]
            with st.form("edit_prod_form"):
                e1, e2 = st.columns(2)
                e_name = e1.text_input("Item Name", value=str(row["name"]))
                e_cat = e2.selectbox("Category", PRODUCT_CATEGORIES, index=PRODUCT_CATEGORIES.index(row["category"]) if row["category"] in PRODUCT_CATEGORIES else len(PRODUCT_CATEGORIES) - 1)
                e_cost = e1.number_input("Purchase Cost (₹)", min_value=0.0, value=float(row["cost_price"]), step=10.0)
                e_sell = e2.number_input("Selling Price (₹)", min_value=0.0, value=float(row["selling_price"]), step=10.0)
                e_low = e1.number_input("Low Stock Alert Limit", min_value=0.0, value=float(row["low_stock_limit"]), step=1.0)
                gst_choices = list(GST_SLABS)
                cur_gst = float(row["gst_rate"] or 0)
                if cur_gst not in gst_choices:
                    gst_choices.append(cur_gst)
                    gst_choices.sort()
                e_gst = e2.selectbox("GST Rate (%)", gst_choices, index=gst_choices.index(cur_gst))
                e_hsn = e1.text_input("HSN Code", value=str(row["hsn_code"] or ""))
                e_sku = e2.text_input("SKU / Barcode", value=str(row["sku"] or ""))
                if st.form_submit_button("💾 Update Item", type="primary"):
                    db.update_product(int(sel_id), {
                        "name": e_name.strip(), "category": e_cat, "cost_price": e_cost,
                        "selling_price": e_sell, "low_stock_limit": e_low, "gst_rate": float(e_gst),
                        "hsn_code": e_hsn.strip(), "sku": e_sku.strip(),
                    })
                    st.success("Item updated!")
                    st.rerun()

    with tab_adj:
        if prods.empty:
            st.info("No items to adjust.")
        else:
            st.caption("Use this when stock is damaged, expired, returned, or physically recounted.")
            with st.form("adj_stock_form", clear_on_submit=True):
                adj_pid = st.selectbox("Item", prods["id"].tolist(), format_func=lambda i: f"{prods.loc[prods['id'] == i, 'name'].values[0]} (Current: {float(prods.loc[prods['id'] == i, 'stock_qty'].values[0]):g})")
                adj_type = st.selectbox("Adjustment Reason", ["ADJUST_IN (+ Add)", "ADJUST_OUT (− Remove)", "DAMAGED (− Remove)", "EXPIRED (− Remove)", "PERSONAL_USE (− Remove)", "RETURN (+ Add)"])
                adj_qty = st.number_input("Quantity", min_value=0.1, value=1.0, step=1.0)
                adj_note = st.text_input("Reason / Note", placeholder="e.g., Broken box during delivery")
                if st.form_submit_button("Apply Stock Adjustment", type="primary"):
                    code = adj_type.split(" ")[0]
                    signed = adj_qty if "+ Add" in adj_type else -adj_qty
                    new_q = db.adjust_stock(int(adj_pid), signed, code, adj_note)
                    st.success(f"Stock updated! New balance: **{new_q:g}**")
                    st.rerun()

    with tab_log:
        mov = db.get_stock_movements(limit=200)
        if mov.empty:
            st.info(t(lang, "no_data"))
        else:
            st.dataframe(
                mov[["movement_date", "product_name", "movement_type", "quantity_change", "balance_after", "ref_no", "notes"]],
                hide_index=True,
                use_container_width=True,
            )

    with tab_imp:
        st.caption("Upload an existing CSV or Excel file with columns: `name, category, unit, cost_price, selling_price, stock_qty, low_stock_limit, gst_rate, hsn_code, sku`.")
        sample_csv = (
            "name,category,unit,cost_price,selling_price,stock_qty,low_stock_limit,gst_rate,hsn_code,sku\n"
            "LED Tubelight 20W,Electrical,pcs,160,240,25,8,18,9405,EL-101\n"
            "Power Bank 10000mAh,Electronics & Accessories,pcs,650,1099,12,5,18,8507,EA-101\n"
        )
        st.download_button("📥 Download Sample CSV Template", sample_csv.encode("utf-8"), file_name="stock_import_template.csv", mime="text/csv")
        up = st.file_uploader("Upload CSV or Excel (.xlsx)", type=["csv", "xlsx"])
        if up is not None:
            try:
                imp_df = pd.read_csv(up) if up.name.lower().endswith(".csv") else pd.read_excel(up)
                st.dataframe(imp_df.head(10), use_container_width=True)
                if st.button("Import Items Now", type="primary"):
                    added, updated = db.bulk_import_products(imp_df)
                    st.success(f"Done! Added **{added}** new items, updated **{updated}** existing items.")
                    st.rerun()
            except Exception as err:
                st.error(f"Could not read file: {err}")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 5: PARTY KHATA (CUSTOMERS & SUPPLIERS UDHAR)
# ══════════════════════════════════════════════════════════════════════════════

elif page == "khata":
    st.title(f"📒 {t(lang, 'nav_khata')}")
    tab_cust, tab_sup, tab_addp = st.tabs(["👥 Customers", "🚚 Suppliers", "➕ Add Party"])

    for tab_obj, ptype, title_lbl, dir_lbl in [
        (tab_cust, "customer", "To Collect (Udhar)", "Receive Payment (Jama)"),
        (tab_sup, "supplier", "To Pay (Suppliers)", "Pay Supplier (Jama)"),
    ]:
        with tab_obj:
            bal_df = db.get_party_balances(ptype)
            if bal_df.empty:
                st.info("No parties added yet.")
            else:
                tot_due = float(bal_df.loc[bal_df["balance_due"] > 0, "balance_due"].sum())
                kpi_card(title_lbl, format_inr(tot_due, 2), f"{len(bal_df)} total {ptype}s", ("#fb7185" if is_dark else "#e11d48") if tot_due > 0 else ("#10b981" if is_dark else "#059669"), "📒" if ptype == "customer" else "🚚")

                st.dataframe(
                    bal_df[["name", "phone", "total_business", "payments_settled", "balance_due"]],
                    hide_index=True,
                    use_container_width=True,
                )

                st.markdown(f"#### {dir_lbl}")
                sel_pid = st.selectbox(
                    f"Select {ptype.title()}",
                    bal_df["id"].tolist(),
                    format_func=lambda i: f"{bal_df.loc[bal_df['id'] == i, 'name'].values[0]} (Due: {format_inr(bal_df.loc[bal_df['id'] == i, 'balance_due'].values[0], 2)})",
                    key=f"sel_party_{ptype}",
                )
                p_row = bal_df[bal_df["id"] == sel_pid].iloc[0]

                pc1, pc2 = st.columns([1.2, 1.0])
                with pc1:
                    with st.form(f"pay_form_{ptype}", clear_on_submit=True):
                        amt = st.number_input("Amount (₹)", min_value=1.0, value=max(1.0, float(p_row["balance_due"])), step=100.0)
                        pm = st.selectbox("Payment Mode", ["Cash", "UPI", "Bank Transfer", "Card"])
                        pdt = st.date_input("Date", value=date.today())
                        pnote = st.text_input("Note / Ref", placeholder="e.g., GPay ref or cash received")
                        if st.form_submit_button(f"💾 {t(lang, 'record_payment')}", type="primary", use_container_width=True):
                            db.record_payment(int(sel_pid), ptype, amt, pm, pdt.isoformat(), pnote)
                            st.success(f"Payment of {format_inr(amt, 2)} recorded!")
                            st.rerun()

                with pc2:
                    if ptype == "customer" and float(p_row["balance_due"]) > 0.01:
                        wa_rem = build_whatsapp_reminder_url(p_row["name"], p_row["phone"], float(p_row["balance_due"]), settings)
                        st.markdown("##### Remind Customer")
                        st.link_button(f"📲 {t(lang, 'send_reminder')}", wa_rem, type="primary", use_container_width=True)
                    ledger = db.get_party_ledger(int(sel_pid))
                    st.markdown(f"##### Ledger ({p_row['name']})")
                    if ledger:
                        st.dataframe(pd.DataFrame(ledger), hide_index=True, use_container_width=True)
                    else:
                        st.info("No transactions yet for this party.")

    with tab_addp:
        with st.form("add_party_full", clear_on_submit=True):
            pt = st.radio("Party Type", ["customer", "supplier"], horizontal=True, format_func=lambda x: "Customer (Lena Hai)" if x == "customer" else "Supplier (Dena Hai)")
            a1, a2 = st.columns(2)
            nm = a1.text_input("Name *")
            ph = a2.text_input("Mobile Number (WhatsApp)")
            addr = a1.text_input("Address / Area")
            st_nm = a2.selectbox("State", INDIAN_STATES, index=INDIAN_STATES.index(settings.get("state_name", "Rajasthan")) if settings.get("state_name") in INDIAN_STATES else 0)
            gstin_v = a1.text_input("GSTIN (optional)")
            op_bal = a2.number_input("Opening Due Balance (₹)", min_value=0.0, value=0.0, step=100.0)
            if st.form_submit_button(f"➕ {t(lang, 'add_party')}", type="primary"):
                if nm.strip():
                    db.add_party(nm, pt, ph, addr, gstin_v, st_nm, op_bal)
                    st.success(f"Added **{nm}**!")
                    st.rerun()
                else:
                    st.error("Please enter party name.")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 6: EXPENSES & DAILY CASHBOOK (KHARCHA / GALLA)
# ══════════════════════════════════════════════════════════════════════════════

elif page == "expenses":
    st.title(f"💸 {t(lang, 'nav_expenses')}")
    sel_day = st.date_input("Select Day for Cashbook (Galla)", value=date.today())
    cb = db.get_daily_cashbook(sel_day.isoformat())

    g1, g2, g3, g4 = st.columns(4)
    g1.metric("Expected Cash in Galla", format_inr(cb["expected_cash"], 2), f"Opening: {format_inr(cb['opening_cash'])}")
    g2.metric("Cash Sales + Jama In", format_inr(cb["cash_sales"] + cb["cash_jama_in"], 2))
    g3.metric("UPI / Card / Bank", format_inr(cb["upi_sales"] + cb["card_sales"] + cb["bank_sales"], 2), f"UPI Jama: {format_inr(cb['upi_jama_in'])}")
    g4.metric("Day Net Profit", format_inr(cb["net_profit"], 2), f"Expenses: {format_inr(cb['total_expenses'])}")

    st.caption(
        f"Formula: Opening Cash ({format_inr(cb['opening_cash'])}) + Cash Sales ({format_inr(cb['cash_sales'])}) "
        f"+ Cash Jama ({format_inr(cb['cash_jama_in'])}) − Cash Expenses ({format_inr(cb['cash_expenses'])}) "
        f"− Cash Purchases ({format_inr(cb['cash_purchases'])}) − Supplier Cash Paid ({format_inr(cb['cash_paid_supp'])})"
    )
    st.divider()

    col_e1, col_e2 = st.columns([1.0, 1.3])
    with col_e1:
        st.subheader(f"➕ {t(lang, 'add_expense')}")
        with st.form("add_expense_form", clear_on_submit=True):
            e_date = st.date_input("Date", value=sel_day)
            e_cat = st.selectbox("Category", EXPENSE_CATEGORIES)
            e_amt = st.number_input("Amount (₹)", min_value=1.0, step=50.0)
            e_mode = st.selectbox("Paid From", ["Cash", "UPI", "Bank Transfer", "Card"])
            e_desc = st.text_input("Description", placeholder="e.g., Shop chai, tempo bhada")
            if st.form_submit_button("Save Expense", type="primary", use_container_width=True):
                db.add_expense(e_cat, e_amt, e_mode, e_date.isoformat(), e_desc)
                st.success(f"Expense of {format_inr(e_amt, 2)} saved!")
                st.rerun()

    with col_e2:
        st.subheader("Recent Expenses (Last 30 Days)")
        e_start = (date.today() - timedelta(days=30)).isoformat()
        exp_df = db.get_expenses_df(e_start, date.today().isoformat())
        if exp_df.empty:
            st.info(t(lang, "no_data"))
        else:
            st.dataframe(exp_df[["expense_date", "category", "amount", "payment_mode", "description"]], hide_index=True, use_container_width=True)
            with st.expander("Delete an Expense Entry"):
                d_opts = {int(r["id"]): f"{r['expense_date']} • {r['category']} — {format_inr(r['amount'], 2)} ({r['description']})" for _, r in exp_df.iterrows()}
                del_id = st.selectbox("Select Entry", list(d_opts.keys()), format_func=lambda k: d_opts[k])
                if st.button("Delete Selected Expense"):
                    db.delete_expense(del_id)
                    st.success("Expense deleted.")
                    st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 7: REPORTS, GST SUMMARY, BILL HISTORY & EXCEL EXPORT
# ══════════════════════════════════════════════════════════════════════════════

elif page == "reports":
    st.title(f"📊 {t(lang, 'nav_reports')}")

    fy_opts = get_fy_options()
    fc1, fc2, fc3 = st.columns([1.4, 1, 1])
    range_mode = fc1.selectbox("Period", ["All Dates"] + list(fy_opts.keys()) + ["Custom Range"])
    if range_mode == "All Dates":
        r_start, r_end = None, None
    elif range_mode in fy_opts:
        s_d, e_d = fy_opts[range_mode]
        r_start, r_end = s_d.isoformat(), e_d.isoformat()
    else:
        r_start = fc2.date_input("From", value=date.today() - timedelta(days=30)).isoformat()
        r_end = fc3.date_input("To", value=date.today()).isoformat()

    excel_bytes = reports.generate_business_excel(r_start, r_end)
    st.download_button(
        f"📥 {t(lang, 'export_excel')}",
        data=excel_bytes,
        file_name=f"VyaparDesk_Report_{date.today().isoformat()}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        type="primary",
    )

    sales_df = db.get_sales_df(r_start, r_end, include_cancelled=True)
    active_sales = sales_df[sales_df["status"] == "active"] if not sales_df.empty else pd.DataFrame()
    sale_items_df = db.get_sale_items_df(r_start, r_end)
    exp_df = db.get_expenses_df(r_start, r_end)

    tot_rev = float(active_sales["total_amount"].sum()) if not active_sales.empty else 0.0
    tot_gp = float(active_sales["gross_profit"].sum()) if not active_sales.empty else 0.0
    tot_exp = float(exp_df["amount"].sum()) if not exp_df.empty else 0.0
    tot_net = tot_gp - tot_exp
    tot_gst = float(active_sales["cgst_amount"].sum() + active_sales["sgst_amount"].sum() + active_sales["igst_amount"].sum()) if not active_sales.empty else 0.0

    rk1, rk2, rk3, rk4 = st.columns(4)
    rk1.metric("Total Sales", format_inr(tot_rev), f"{len(active_sales)} active bills")
    rk2.metric("Gross Profit (ex-GST)", format_inr(tot_gp))
    rk3.metric("Total Expenses", format_inr(tot_exp))
    rk4.metric("Net Profit", format_inr(tot_net), f"GST Collected: {format_inr(tot_gst)}")

    rt1, rt2, rt3, rt4 = st.tabs(["📈 Trends", "🔄 Reorder & Dead", "🧾 Bills & Receipts", "🏛️ GST"])

    with rt1:
        if active_sales.empty:
            st.info(t(lang, "no_data"))
        else:
            df_t = active_sales.copy()
            df_t["month"] = df_t["sale_date"].str[:7]
            m_agg = df_t.groupby("month", as_index=False).agg(Sales=("total_amount", "sum"), Gross_Profit=("gross_profit", "sum"))
            if not exp_df.empty:
                e_t = exp_df.copy()
                e_t["month"] = e_t["expense_date"].str[:7]
                e_agg = e_t.groupby("month", as_index=False).agg(Expenses=("amount", "sum"))
                m_agg = m_agg.merge(e_agg, on="month", how="outer").fillna(0.0).sort_values("month")
            else:
                m_agg["Expenses"] = 0.0
            m_agg["Net_Profit"] = m_agg["Gross_Profit"] - m_agg["Expenses"]

            fig_m = go.Figure()
            fig_m.add_trace(go.Bar(
                x=m_agg["month"],
                y=m_agg["Sales"],
                name="Sales (₹)",
                marker=dict(color="#6366f1" if is_dark else "#4f46e5", cornerradius=6),
                hovertemplate="₹%{y:,.0f}<extra>Sales</extra>",
            ))
            fig_m.add_trace(go.Bar(
                x=m_agg["month"],
                y=m_agg["Expenses"],
                name="Expenses (₹)",
                marker=dict(color="#fb7185" if is_dark else "#e11d48", cornerradius=6),
                hovertemplate="₹%{y:,.0f}<extra>Expenses</extra>",
            ))
            fig_m.add_trace(go.Scatter(
                x=m_agg["month"],
                y=m_agg["Net_Profit"],
                name="Net Profit (₹)",
                mode="lines+markers",
                line=dict(color="#34d399" if is_dark else "#059669", width=3, shape="spline"),
                marker=dict(size=7, color="#34d399" if is_dark else "#059669"),
                hovertemplate="₹%{y:,.0f}<extra>Net Profit</extra>",
            ))
            fig_m.update_layout(
                barmode="group",
                height=350,
                margin=dict(l=12, r=32, t=54, b=28),
                yaxis_title="₹",
                hovermode="x unified",
                legend=dict(orientation="h", yanchor="bottom", y=1.06, xanchor="left", x=0),
            )
            st.plotly_chart(style_plotly(fig_m, is_dark), use_container_width=True, config={"displayModeBar": False})

            c_p1, c_p2 = st.columns(2)
            with c_p1:
                st.subheader("Payment Mode Split")
                pm_agg = active_sales.groupby("payment_mode", as_index=False)["total_amount"].sum()
                fintech_palette = ["#4f46e5", "#0ea5e9", "#10b981", "#f59e0b", "#f43f5e", "#8b5cf6"]
                fig_pm = px.pie(pm_agg, values="total_amount", names="payment_mode", hole=0.58, color_discrete_sequence=fintech_palette)
                fig_pm.update_traces(textposition="inside", textinfo="percent", hovertemplate="<b>%{label}</b><br>₹%{value:,.0f} (%{percent})<extra></extra>")
                fig_pm.add_annotation(
                    text=f"<b>{format_inr_short(pm_agg['total_amount'].sum())}</b><br>Total",
                    x=0.5, y=0.5, showarrow=False,
                    font=dict(size=14, color="#f1f5f9" if is_dark else "#0f172a"),
                )
                fig_pm.update_layout(
                    height=340,
                    margin=dict(l=12, r=12, t=24, b=62),
                    legend=dict(orientation="h", yanchor="top", y=-0.08, xanchor="center", x=0.5),
                )
                st.plotly_chart(style_plotly(fig_pm, is_dark), use_container_width=True, config={"displayModeBar": False})

            with c_p2:
                st.subheader(t(lang, "top_items_title"))
                if not sale_items_df.empty:
                    top_i = (
                        sale_items_df.groupby("product_name", as_index=False)
                        .agg(Qty=("quantity", "sum"), Revenue=("line_total", "sum"))
                        .sort_values("Revenue", ascending=False)
                        .head(8)
                    )
                    fig_top = px.bar(
                        top_i.sort_values("Revenue", ascending=True),
                        x="Revenue",
                        y="product_name",
                        orientation="h",
                        color="Revenue",
                        color_continuous_scale=["#818cf8", "#4f46e5", "#312e81"] if not is_dark else ["#312e81", "#6366f1", "#38bdf8"],
                        text_auto=".2s",
                    )
                    fig_top.update_traces(
                        marker_cornerradius=6,
                        textposition="outside",
                        cliponaxis=False,
                        hovertemplate="<b>%{y}</b><br>₹%{x:,.0f}<extra>Revenue</extra>",
                    )
                    fig_top.update_layout(
                        height=340,
                        margin=dict(l=16, r=52, t=20, b=24),
                        coloraxis_showscale=False,
                        xaxis_title="Revenue (₹)",
                        yaxis=dict(title="", automargin=True),
                    )
                    st.plotly_chart(style_plotly(fig_top, is_dark), use_container_width=True, config={"displayModeBar": False})
                    with st.expander("View Top Items Table"):
                        st.dataframe(top_i, hide_index=True, use_container_width=True)

    with rt2:
        st.subheader(f"📦 {t(lang, 'reorder_title')}")
        reord = db.get_reorder_suggestions(lookback_days=30, target_cover_days=21)
        if reord.empty:
            st.success("No urgent reorders needed right now! 🎉")
        else:
            st.caption("Based on your last 30 days of sales — suggested order qty covers ~3 weeks of demand.")
            st.dataframe(reord, hide_index=True, use_container_width=True)
            st.metric("Estimated Restock Budget", format_inr(reord["Est. Order Cost"].sum()))

        st.divider()
        st.subheader(f"🐢 {t(lang, 'dead_stock_title')}")
        dead = db.get_dead_stock(days=45)
        if dead.empty:
            st.success("Great! Every stocked item has sold in the last 45 days.")
        else:
            st.dataframe(dead, hide_index=True, use_container_width=True)

    with rt3:
        if sales_df.empty:
            st.info(t(lang, "no_data"))
        else:
            st.dataframe(
                sales_df[["invoice_no", "sale_date", "customer_name", "payment_mode", "total_amount", "paid_amount", "due_amount", "gross_profit", "status"]],
                hide_index=True,
                use_container_width=True,
            )
            sel_sid = st.selectbox(
                "Select a Bill to View Receipt / WhatsApp / Cancel",
                sales_df["id"].tolist(),
                format_func=lambda i: f"{sales_df.loc[sales_df['id'] == i, 'invoice_no'].values[0]} — {sales_df.loc[sales_df['id'] == i, 'customer_name'].values[0]} ({format_inr(sales_df.loc[sales_df['id'] == i, 'total_amount'].values[0], 2)}) [{sales_df.loc[sales_df['id'] == i, 'status'].values[0]}]",
            )
            s_rec, s_its = db.get_sale_detail(int(sel_sid))
            if s_rec:
                r_html = generate_receipt_html(s_rec, s_its, settings)
                w_url = build_whatsapp_bill_url(s_rec, s_its, settings)
                bc1, bc2, bc3 = st.columns(3)
                bc1.link_button("📲 WhatsApp Bill", w_url, use_container_width=True)
                bc2.download_button("🖨️ Download Bill", r_html.encode("utf-8"), f"{s_rec['invoice_no']}.html", "text/html", use_container_width=True)
                if s_rec["status"] == "active":
                    if bc3.button("❌ Cancel Bill", use_container_width=True):
                        db.cancel_sale(int(sel_sid))
                        st.success(f"Bill {s_rec['invoice_no']} cancelled and stock restored!")
                        st.rerun()
                with st.expander("Preview Invoice"):
                    components.html(r_html, height=460, scrolling=True)

    with rt4:
        st.caption("HSN & GST Slab Summary (share directly or via Excel export with your CA).")
        if sale_items_df.empty:
            st.info(t(lang, "no_data"))
        else:
            df_g = sale_items_df.copy()
            df_g["CGST"] = df_g.apply(lambda r: 0.0 if r["supply_type"] == "inter" else round(float(r["gst_amount"]) / 2, 2), axis=1)
            df_g["SGST"] = df_g.apply(lambda r: 0.0 if r["supply_type"] == "inter" else round(float(r["gst_amount"]) - r["CGST"], 2), axis=1)
            df_g["IGST"] = df_g.apply(lambda r: float(r["gst_amount"]) if r["supply_type"] == "inter" else 0.0, axis=1)
            gsum = (
                df_g.groupby(["gst_rate", "hsn_code"], dropna=False, as_index=False)
                .agg(Taxable=("taxable_amount", "sum"), CGST=("CGST", "sum"), SGST=("SGST", "sum"), IGST=("IGST", "sum"), Total_GST=("gst_amount", "sum"))
            )
            st.dataframe(gsum, hide_index=True, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 8: SETTINGS, PIN LOCK & BACKUP/RESTORE
# ══════════════════════════════════════════════════════════════════════════════

elif page == "settings":
    st.title(f"⚙️ {t(lang, 'nav_settings')}")

    st.subheader("Shop Profile & Invoice Settings")
    with st.form("shop_settings_form"):
        s1, s2 = st.columns(2)
        shop_name = s1.text_input("Shop / Business Name", value=settings.get("shop_name", ""))
        owner_name = s2.text_input("Owner Name", value=settings.get("owner_name", ""))
        shop_phone = s1.text_input("Shop Phone Number", value=settings.get("shop_phone", ""))
        upi_id = s2.text_input("UPI ID (for Bills & Udhar Reminders)", value=settings.get("upi_id", ""))
        shop_addr = st.text_input("Shop Address", value=settings.get("shop_address", ""))
        s3, s4 = st.columns(2)
        cur_state = settings.get("state_name", "Rajasthan")
        st_name = s3.selectbox("Home State", INDIAN_STATES, index=INDIAN_STATES.index(cur_state) if cur_state in INDIAN_STATES else 0)
        opening_cash = s4.number_input("Daily Opening Cash in Galla (₹)", min_value=0.0, value=float(settings.get("opening_cash") or 0), step=500.0)
        gst_en = s3.checkbox("Enable GST by default on bills", value=gst_default_on)
        gstin_val = s4.text_input("Shop GSTIN (optional)", value=settings.get("gstin", ""))
        inv_pref = s3.text_input("Invoice Prefix", value=settings.get("invoice_prefix", "INV"))
        allow_neg = s4.checkbox("Allow negative stock (bill at 0 qty)", value=allow_neg_stock)

        if st.form_submit_button("💾 Save Settings", type="primary"):
            db.update_settings({
                "shop_name": shop_name.strip(),
                "owner_name": owner_name.strip(),
                "shop_phone": shop_phone.strip(),
                "upi_id": upi_id.strip(),
                "shop_address": shop_addr.strip(),
                "state_name": st_name,
                "opening_cash": str(opening_cash),
                "gst_enabled": "1" if gst_en else "0",
                "gstin": gstin_val.strip(),
                "invoice_prefix": inv_pref.strip() or "INV",
                "allow_negative_stock": "1" if allow_neg else "0",
            })
            st.success("Shop settings saved!")
            st.rerun()

    st.divider()
    st.subheader("🔒 Optional Shop PIN Lock")
    with st.form("pin_settings_form"):
        pin_on = st.checkbox("Lock app with a PIN on open", value=settings.get("pin_enabled") == "1")
        new_pin = st.text_input("Set / Change 4-digit PIN (leave blank to keep current)", type="password", max_chars=8)
        if st.form_submit_button("Update PIN Settings"):
            upd = {"pin_enabled": "1" if pin_on else "0"}
            if new_pin.strip():
                upd["pin_hash"] = hash_pin(new_pin)
                db.update_settings(upd)
                st.session_state["pin_unlocked"] = True
                st.success("PIN settings updated!")
            elif pin_on and not settings.get("pin_hash"):
                st.error("Please enter a PIN before enabling PIN lock.")
            else:
                db.update_settings(upd)
                st.session_state["pin_unlocked"] = True
                st.success("PIN settings updated!")

    st.divider()
    st.subheader("💾 Backup & Restore Data")
    st.caption(t(lang, "cloud_note"))
    bk1, bk2 = st.columns(2)
    with bk1:
        backup_json = db.export_backup_json()
        st.download_button(
            f"⬇️ {t(lang, 'backup_data')}",
            data=backup_json.encode("utf-8"),
            file_name=f"VyaparDesk_Backup_{date.today().isoformat()}.json",
            mime="application/json",
            type="primary",
            use_container_width=True,
        )
    with bk2:
        restore_file = st.file_uploader(t(lang, "restore_data"), type=["json"])
        if restore_file is not None:
            if st.button("⚠️ Restore This Backup (replaces current data)", use_container_width=True):
                try:
                    counts = db.restore_backup_json(restore_file.getvalue().decode("utf-8"))
                    st.success(f"Backup restored! Records loaded: {sum(counts.values())}")
                    st.rerun()
                except Exception as err:
                    st.error(f"Restore failed: {err}")

    st.divider()
    st.subheader("🧹 Reset / Clear Sample Data")
    with st.expander("Clear all bills, stock, parties & expenses to start fresh"):
        st.warning("Download a Backup JSON above first if you want to keep any records!")
        confirm = st.checkbox("Yes, I want to permanently clear all current records and start fresh.")
        if st.button("Clear All Data Now", disabled=not confirm):
            db.clear_all_data(keep_settings=True)
            st.session_state["sale_cart"] = []
            st.session_state["pur_cart"] = []
            st.session_state["last_sale_id"] = None
            st.success("All records cleared! You can now add your real shop items and start billing.")
            st.rerun()
        if st.button("Load Sample Demo Data Again"):
            db.clear_all_data(keep_settings=True)
            db.seed_demo_data()
            st.success("Sample Indian shop data loaded!")
            st.rerun()
