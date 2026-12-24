import concurrent.futures
import datetime
import json
import os
import re
import threading
import time
import urllib.parse
import urllib.request
import numpy as np
import pandas as pd
import streamlit as st
import yfinance as yf

# 1. Page Configuration
st.set_page_config(
    page_title="The Investing Dean Heat Map",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# 2. Institutional Financial Typography Presets (Default: Modern Fintech Inter)
FONT_PRESETS = {
    "Modern Fintech (Inter)": {
        "family": "'Inter', -apple-system, BlinkMacSystemFont, sans-serif",
        "ticker_size": "1.35rem",
        "pct_size": "1.45rem",
        "price_size": "0.95rem",
        "ticker_weight": "800",
        "pct_weight": "700",
        "price_weight": "500",
        "letter_spacing": "-0.01em",
        "badge": "MODERN FINTECH",
        "desc": "The Silicon Valley benchmark used by Stripe and Robinhood. Crisp geometric neo-grotesque with balanced proportions and tabular numbers.",
    },
    "Oswald (Bloomberg Broadcast)": {
        "family": "'Oswald', sans-serif",
        "ticker_size": "1.45rem",
        "pct_size": "1.55rem",
        "price_size": "0.95rem",
        "ticker_weight": "700",
        "pct_weight": "700",
        "price_weight": "600",
        "letter_spacing": "0.5px",
        "badge": "FINANCIAL BROADCAST",
        "desc": "The CNBC & Bloomberg TV ticker standard. High-impact condensed with authoritative, clear numerals.",
    },
    "Roboto Condensed (Market Data)": {
        "family": "'Roboto Condensed', sans-serif",
        "ticker_size": "1.45rem",
        "pct_size": "1.55rem",
        "price_size": "0.95rem",
        "ticker_weight": "800",
        "pct_weight": "700",
        "price_weight": "600",
        "letter_spacing": "0.5px",
        "badge": "MARKET DATA",
        "desc": "Industry-standard condensed sans used across professional trading platforms, TradingView, and live data feeds.",
    },
    "Libre Franklin (Wall Street Press)": {
        "family": "'Libre Franklin', sans-serif",
        "ticker_size": "1.3rem",
        "pct_size": "1.4rem",
        "price_size": "0.95rem",
        "ticker_weight": "900",
        "pct_weight": "800",
        "price_weight": "700",
        "letter_spacing": "-0.2px",
        "badge": "WALL STREET PRESS",
        "desc": "Classic American financial press workhorse (Wall Street Journal editorial heritage). Heavy, serious, authoritative.",
    },
    "Barlow Semi Condensed (Exchange Floor)": {
        "family": "'Barlow Semi Condensed', sans-serif",
        "ticker_size": "1.45rem",
        "pct_size": "1.55rem",
        "price_size": "0.95rem",
        "ticker_weight": "800",
        "pct_weight": "700",
        "price_weight": "600",
        "letter_spacing": "0.5px",
        "badge": "EXCHANGE FLOOR",
        "desc": "Disciplined, geometric condensed market board typography optimized for high-density financial tickers.",
    },
    "IBM Plex Sans (Enterprise Tech)": {
        "family": "'IBM Plex Sans', sans-serif",
        "ticker_size": "1.3rem",
        "pct_size": "1.4rem",
        "price_size": "0.95rem",
        "ticker_weight": "700",
        "pct_weight": "700",
        "price_weight": "600",
        "letter_spacing": "0.2px",
        "badge": "ENTERPRISE TECH",
        "desc": "Engineered by IBM for mission-critical enterprise systems. Crisp, neutral, and mathematically balanced.",
    },
    "Manrope (Asset Management)": {
        "family": "'Manrope', sans-serif",
        "ticker_size": "1.3rem",
        "pct_size": "1.4rem",
        "price_size": "0.95rem",
        "ticker_weight": "800",
        "pct_weight": "700",
        "price_weight": "600",
        "letter_spacing": "-0.2px",
        "badge": "ASSET MANAGEMENT",
        "desc": "Modern corporate grotesque with open geometry and razor-sharp numeric distinction for wealth managers.",
    },
    "Source Sans 3 (Financial UI)": {
        "family": "'Source Sans 3', sans-serif",
        "ticker_size": "1.35rem",
        "pct_size": "1.45rem",
        "price_size": "0.95rem",
        "ticker_weight": "800",
        "pct_weight": "700",
        "price_weight": "600",
        "letter_spacing": "0px",
        "badge": "FINANCIAL UI",
        "desc": "Adobe's premier UI typeface built specifically for data density, tables, and financial dashboards.",
    },
    "Public Sans (Institutional Standard)": {
        "family": "'Public Sans', sans-serif",
        "ticker_size": "1.3rem",
        "pct_size": "1.4rem",
        "price_size": "0.95rem",
        "ticker_weight": "800",
        "pct_weight": "700",
        "price_weight": "600",
        "letter_spacing": "-0.1px",
        "badge": "INSTITUTIONAL",
        "desc": "US Federal design standard. Clean, neutral, high-trust institutional clarity with strong numbers.",
    },
    "Times Square Board (Bebas Neue)": {
        "family": "'Bebas Neue', Impact, sans-serif",
        "ticker_size": "1.65rem",
        "pct_size": "1.75rem",
        "price_size": "1.05rem",
        "ticker_weight": "400",
        "pct_weight": "400",
        "price_weight": "400",
        "letter_spacing": "1.5px",
        "badge": "TICKER BOARD",
        "desc": "All-caps tall condensed display board font from electronic stock exchange screens.",
    },
}

# 3. Session State Initialization
DEFAULT_TICKERS = [
    "NVDA",
    "TSLA",
    "PLTR",
    "AMD",
    "ARM",
    "AVGO",
    "ALAB",
    "ASML",
    "GOOG",
    "MRVL",
    "MU",
    "TSM",
    "MSFT",
    "AAPL",
    "SKHY",
    "META",
    "SMGB.L",
    "XNAQ.L",
    "SPCX",
    "QQQ",
    "VUAG.L",
    "VWRP.L",
    "VHVG.L",
]

if "available_options" not in st.session_state:
    st.session_state.available_options = sorted(
        list(
            set(
                DEFAULT_TICKERS
                + [
                    "SPY",
                    "SMH",
                    "SOXX",
                    "MSTR",
                    "BTC-USD",
                    "ETH-USD",
                    "SOL-USD",
                    "EQQQ.L",
                    "VUSA.L",
                    "IITU.L",
                    "VWRL.L",
                    "AAPL",
                    "MSFT",
                    "AMZN",
                    "META",
                    "SKHY",
                ]
            )
        )
    )

# Multi-User Private Profile & Watchlist Persistence
WATCHLISTS_FILE = "watchlists.json"

def get_current_profile_name() -> str:
    raw_user = st.query_params.get("user", "dean")
    if isinstance(raw_user, list):
        raw_user = raw_user[0] if raw_user else "dean"
    clean = re.sub(r"[^a-zA-Z0-9_\-]", "", str(raw_user)).strip().lower()
    return clean if clean else "dean"

def load_user_watchlist(profile: str, default_list: list) -> list:
    if os.path.exists(WATCHLISTS_FILE):
        try:
            with open(WATCHLISTS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if profile in data and isinstance(data[profile], list) and len(data[profile]) > 0:
                    return data[profile]
        except Exception:
            pass
    return list(default_list)

def save_user_watchlist(profile: str, tickers: list):
    data = {}
    if os.path.exists(WATCHLISTS_FILE):
        try:
            with open(WATCHLISTS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = {}
    data[profile] = list(tickers)
    try:
        with open(WATCHLISTS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except Exception:
        pass

current_profile = get_current_profile_name()

if "current_profile" not in st.session_state or st.session_state.current_profile != current_profile:
    st.session_state.current_profile = current_profile
    st.session_state.active_tickers = load_user_watchlist(current_profile, DEFAULT_TICKERS)
    for _t in st.session_state.active_tickers:
        if _t not in st.session_state.available_options:
            st.session_state.available_options.append(_t)

# Normalize any existing LSE tickers added without .L extension
if "active_tickers" in st.session_state:
    st.session_state.active_tickers = [
        f"{t}.L" if t in ["VWRP", "VWRL", "VUAG", "VHVG", "SMGB", "XNAQ", "EQQQ", "VUSA", "IITU"] else t
        for t in st.session_state.active_tickers
    ]
if "available_options" in st.session_state:
    st.session_state.available_options = sorted(
        list(
            set(
                [
                    f"{t}.L" if t in ["VWRP", "VWRL", "VUAG", "VHVG", "SMGB", "XNAQ", "EQQQ", "VUSA", "IITU"] else t
                    for t in st.session_state.available_options
                ]
            )
        )
    )

if "card_font" not in st.session_state:
    st.session_state.card_font = "Modern Fintech (Inter)"

active_font_config = FONT_PRESETS.get(
    st.session_state.card_font, FONT_PRESETS["Modern Fintech (Inter)"]
)

# 4. Complete Dark Mode & 3D CSS Injection
css_content = f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Barlow+Semi+Condensed:wght@600;700;800&family=Bebas+Neue&family=IBM+Plex+Sans:wght@600;700&family=Inter:wght@400;500;600;700;800&family=Libre+Franklin:wght@700;800;900&family=Manrope:wght@600;700;800&family=Oswald:wght@600;700&family=Public+Sans:wght@700;800&family=Roboto+Condensed:wght@600;700;800&family=Source+Sans+3:wght@600;700;800&display=swap');

    /* Global Background & Root Viewport Lock */
    html, body, .stApp {{
        background-color: #080808 !important;
        color: #FFFFFF !important;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        overflow-x: hidden !important;
        width: 100% !important;
    }}

    /* Hide default Streamlit header and GitHub icon on deployed app */
    header[data-testid="stHeader"] {{
        display: none !important;
        visibility: hidden !important;
        background: transparent !important;
    }}

    /* Ensure the top right toolbar (if any) doesn't force a white background */
    .stApp > header {{
        background-color: transparent !important;
    }}

    /* Push the main app container down slightly to space out the title */
    .block-container,
    div[data-testid="stAppViewBlockContainer"],
    section.main > div.block-container {{
        max-width: 1380px !important;
        width: 100% !important;
        padding-top: 3.5rem !important;
        padding-bottom: 3rem !important;
        padding-left: 20px !important;
        padding-right: 20px !important;
        margin-left: auto !important;
        margin-right: auto !important;
        box-sizing: border-box !important;
    }}
    
    /* Institutional Expander Container */
    [data-testid="stExpander"],
    .stExpander {{
        background-color: #0E0E10 !important;
        border: 1px solid #FACC15 !important;
        border-radius: 8px !important;
        box-shadow: 0 0 10px rgba(250, 204, 21, 0.16), 0 4px 14px rgba(0, 0, 0, 0.5) !important;
        transition: border-color 0.2s ease, box-shadow 0.2s ease !important;
        margin-bottom: 12px !important;
    }}
    [data-testid="stExpander"]:hover {{
        border-color: #FDE047 !important;
        box-shadow: 0 0 16px rgba(250, 204, 21, 0.28), 0 4px 14px rgba(0, 0, 0, 0.5) !important;
    }}
    [data-testid="stExpander"] details {{
        border: none !important;
        background-color: transparent !important;
        border-radius: 8px !important;
    }}
    [data-testid="stExpander"] summary {{
        background-color: #0E0E10 !important;
        color: #FFFFFF !important;
        font-size: 0.78rem !important;
        font-weight: 700 !important;
        letter-spacing: 1.2px !important;
        padding: 10px 16px !important;
        border-radius: 8px !important;
        transition: color 0.2s ease !important;
    }}
    [data-testid="stExpander"] summary:hover {{
        color: #FACC15 !important;
    }}
    [data-testid="stExpander"] summary svg {{
        color: #FACC15 !important;
        fill: #FACC15 !important;
        transition: color 0.2s ease, fill 0.2s ease !important;
    }}
    [data-testid="stExpander"] summary:hover svg {{
        color: #FACC15 !important;
        fill: #FACC15 !important;
    }}
    [data-testid="stExpander"] div[role="region"] {{
        background-color: #0E0E10 !important;
        color: #FFFFFF !important;
        padding: 14px 16px 18px 16px !important;
        border-top: 1px solid #1F1F23 !important;
    }}

    /* Tabs Styling Inside Expander */
    [data-testid="stTabs"] button[role="tab"] {{
        color: #888888 !important;
        font-weight: 700 !important;
        font-size: 0.8rem !important;
        letter-spacing: 0.5px !important;
        border: none !important;
        background: transparent !important;
        padding: 6px 14px !important;
    }}
    [data-testid="stTabs"] button[role="tab"][aria-selected="true"] {{
        color: #FACC15 !important;
        border-bottom: 2px solid #FACC15 !important;
    }}

    /* Multiselect Dropdown & Search Field Dark Theming */
    div[data-baseweb="select"] > div,
    [data-testid="stMultiSelect"] div[data-baseweb="select"] > div,
    [data-testid="stMultiSelect"] [data-testid="stMultiSelectTagsContainer"] {{
        background-color: #141416 !important;
        border: 1px solid #2E2E34 !important;
        color: #FFFFFF !important;
        border-radius: 6px !important;
    }}
    div[data-baseweb="select"] input,
    [data-testid="stMultiSelect"] input {{
        color: #FFFFFF !important;
    }}
    
    /* Multiselect Tag Overrides (Signature Snapshot Brand Yellow #FACC15) */
    [data-testid="stMultiSelect"] [data-tag],
    [data-testid="stMultiSelect"] span[data-tag],
    [data-testid="stMultiSelectTagsContainer"] [data-tag],
    [data-tag],
    span[data-tag],
    div[data-baseweb="tag"], 
    span[data-baseweb="tag"] {{
        background-color: #FACC15 !important;
        background: #FACC15 !important;
        color: #000000 !important;
        border: 1px solid #EAB308 !important;
        border-radius: 4px !important;
        font-weight: 700 !important;
        font-size: 0.80rem !important;
        line-height: 1.2 !important;
        padding-top: 2px !important;
        padding-bottom: 2px !important;
        margin: 3px 4px 3px 0 !important;
        max-width: 100% !important;
    }}
    [data-testid="stMultiSelect"] [data-tag] span,
    [data-testid="stMultiSelectTagsContainer"] [data-tag] span,
    [data-tag] span,
    span[data-tag] span,
    div[data-baseweb="tag"] span, 
    span[data-baseweb="tag"] span {{
        color: #000000 !important;
        font-weight: 700 !important;
        max-width: 250px !important;
        overflow: hidden !important;
        text-overflow: ellipsis !important;
        white-space: nowrap !important;
    }}
    [data-testid="stMultiSelect"] [data-tag] button,
    [data-testid="stMultiSelectTagsContainer"] [data-tag] button,
    [data-tag] button,
    div[data-baseweb="tag"] [role="button"],
    span[data-baseweb="tag"] [role="button"] {{
        color: #000000 !important;
        cursor: pointer !important;
    }}
    [data-testid="stMultiSelect"] [data-tag] svg,
    [data-testid="stMultiSelectTagsContainer"] [data-tag] svg,
    [data-tag] svg,
    div[data-baseweb="tag"] svg, 
    span[data-baseweb="tag"] svg {{
        fill: #000000 !important;
        color: #000000 !important;
    }}

    /* Disable Downward Arrow & Clunky Dropdown Pop-Up on Multiselect */
    .stExpander div[data-baseweb="select"] svg:not([data-baseweb="tag"] svg):not([data-tag] svg),
    details div[data-baseweb="select"] svg:not([data-baseweb="tag"] svg):not([data-tag] svg),
    [data-testid="stExpander"] div[data-baseweb="select"] svg:not([data-baseweb="tag"] svg):not([data-tag] svg),
    [data-testid="stMultiSelect"] svg:not([data-baseweb="tag"] svg):not([data-tag] svg),
    .stExpander div[data-baseweb="select"] > div > div:last-child,
    details div[data-baseweb="select"] > div > div:last-child,
    [data-testid="stExpander"] div[data-baseweb="select"] > div > div:last-child,
    [data-testid="stMultiSelect"] div[data-baseweb="select"] > div > div:last-child {{
        display: none !important;
        visibility: hidden !important;
        width: 0 !important;
        height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
        pointer-events: none !important;
    }}
    .stExpander div[data-baseweb="select"] input,
    details div[data-baseweb="select"] input,
    [data-testid="stMultiSelect"] input {{
        display: none !important;
        pointer-events: none !important;
        width: 0 !important;
        min-width: 0 !important;
        opacity: 0 !important;
        position: absolute !important;
    }}
    .stExpander div[data-baseweb="select"],
    details div[data-baseweb="select"],
    [data-testid="stMultiSelect"] div[data-baseweb="select"] {{
        cursor: default !important;
    }}
    div[data-baseweb="popover"]:has([aria-multiselectable="true"]),
    div[data-baseweb="popover"]:has(ul[role="listbox"][aria-multiselectable="true"]) {{
        display: none !important;
        visibility: hidden !important;
        pointer-events: none !important;
    }}

    /* Text Input Field Styling */
    [data-testid="stTextInput"] div[data-baseweb="input"],
    [data-testid="stTextInput"] div[data-baseweb="base-input"],
    [data-testid="stTextInput"] div[data-testid="stTextInputRootElement"],
    [data-testid="stTextInput"] > div > div,
    div[data-baseweb="input"] {{
        background-color: #141416 !important;
        background: #141416 !important;
        border: 1px solid #2E2E34 !important;
        border-radius: 6px !important;
    }}
    [data-testid="stTextInput"] input,
    div[data-baseweb="input"] input {{
        background-color: transparent !important;
        background: transparent !important;
        color: #FFFFFF !important;
        border: none !important;
    }}
    [data-testid="stTextInput"] input::placeholder {{
        color: #71717A !important;
    }}
    [data-testid="stTextInput"] div:focus-within,
    [data-testid="stMultiSelect"] div:focus-within {{
        border-color: #FACC15 !important;
        box-shadow: 0 0 10px rgba(250, 204, 21, 0.4) !important;
    }}

    /* Selectbox Dark Styling */
    div[data-testid="stSelectbox"] div[data-baseweb="select"] > div {{
        background-color: #141416 !important;
        border: 1px solid #2E2E34 !important;
        color: #FFFFFF !important;
        border-radius: 6px !important;
        height: 38px !important;
        font-size: 0.82rem !important;
        font-weight: 600 !important;
    }}
    div[data-testid="stSelectbox"] div[data-baseweb="select"] > div:hover {{
        border-color: #FACC15 !important;
    }}
    div[data-testid="stSelectbox"] div[data-baseweb="select"] span {{
        color: #FFFFFF !important;
    }}
    div[data-testid="stSelectbox"] svg {{
        fill: #A1A1AA !important;
    }}

    /* Dropdown Menu Popover */
    div[data-baseweb="popover"],
    div[data-baseweb="menu"],
    ul[role="listbox"] {{
        background-color: #141416 !important;
        border: 1px solid #2D2D32 !important;
    }}
    li[role="option"] {{
        background-color: #141416 !important;
        color: #E2E8F0 !important;
        font-size: 0.82rem !important;
    }}
    li[role="option"]:hover,
    li[role="option"][aria-selected="true"] {{
        background-color: #27272A !important;
        color: #FACC15 !important;
    }}

    /* =========================================================
       TIMEFRAME SWITCHER - PERFECT SYMMETRICAL DEAD-CENTERING
       ========================================================= */
    div[data-testid="stVerticalBlock"] > div:has(div[data-testid="stRadio"]),
    div[data-testid="stVerticalBlock"] > div:has(.stRadio),
    div[data-testid="stElementContainer"]:has(div[data-testid="stRadio"]),
    div[data-testid="stElementContainer"]:has(.stRadio),
    div.element-container:has(div[data-testid="stRadio"]),
    div.element-container:has(.stRadio),
    div[data-testid="stRadio"],
    div.stRadio {{
        width: 100% !important;
        display: flex !important;
        flex-direction: column !important;
        align-items: center !important;
        justify-content: center !important;
        margin-left: auto !important;
        margin-right: auto !important;
        text-align: center !important;
    }}

    /* Completely hide top widget label to eliminate ghost box on the left */
    div[data-testid="stRadio"] > label,
    div[data-testid="stRadio"] [data-testid="stWidgetLabel"],
    div[data-testid="stRadio"] label:not([data-testid="stRadioOption"]) {{
        display: none !important;
        width: 0 !important;
        height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
        border: none !important;
        position: absolute !important;
        left: -9999px !important;
        visibility: hidden !important;
    }}

    /* Radio group grid container (Centered 4x2 on all viewports) */
    div[data-testid="stRadioGroup"],
    div[data-testid="stRadio"] > div[role="radiogroup"],
    div.stRadio > div[role="radiogroup"] {{
        display: grid !important;
        grid-template-columns: repeat(4, 1fr) !important;
        grid-template-rows: repeat(2, auto) !important;
        gap: 6px !important;
        background-color: #121214 !important;
        padding: 6px !important;
        border-radius: 8px !important;
        border: 1px solid #26262B !important;
        width: 100% !important;
        max-width: 580px !important;
        margin-left: auto !important;
        margin-right: auto !important;
        margin-bottom: 14px !important;
        box-sizing: border-box !important;
    }}

    /* Individual option wrapper */
    div[data-testid="stRadioGroup"] > div {{
        display: flex !important;
        width: 100% !important;
        min-width: 0 !important;
        justify-content: center !important;
        margin: 0 !important;
        padding: 0 !important;
    }}

    /* Inactive State - The Pill */
    div[data-testid="stRadioOption"],
    div[data-testid="stRadioGroup"] label {{
        background-color: #18181B !important;
        border: 1px solid #2E2E34 !important;
        border-radius: 6px !important;
        padding: 8px 4px !important;
        margin: 0 !important;
        cursor: pointer !important;
        transition: all 0.2s ease-in-out !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        text-align: center !important;
        width: 100% !important;
        min-width: 0 !important;
        box-sizing: border-box !important;
    }}

    /* Typography inside the Pill */
    div[data-testid="stRadioOption"] [data-testid="stMarkdownContainer"],
    div[data-testid="stRadioOption"] p,
    div[data-testid="stRadioGroup"] label p {{
        color: #FFFFFF !important;
        font-weight: 700 !important;
        font-size: 0.78rem !important;
        white-space: nowrap !important;
        text-align: center !important;
        margin: 0 !important;
        padding: 0 !important;
        width: 100% !important;
    }}

    /* Completely hide radio circles, dots, marks, SVGs across BaseWeb/Streamlit versions */
    div[data-testid="stRadio"] div[class*="e1dm8mpf4"],
    div[data-testid="stRadio"] div[class*="e1dm8mpf5"],
    div[data-testid="stRadioOption"] > div > div:first-child:not([data-testid="stMarkdownContainer"]),
    div[data-testid="stRadioOption"] label > div:first-child:not([data-testid="stMarkdownContainer"]),
    div[data-testid="stRadioOption"] svg,
    div[data-testid="stRadioOption"] input[type="radio"],
    div[data-testid="stRadio"] input[type="radio"],
    div[data-testid="stRadio"] input[type="radio"] + div,
    div[data-testid="stRadio"] [aria-hidden="true"] {{
        display: none !important;
        width: 0 !important;
        height: 0 !important;
        opacity: 0 !important;
        visibility: hidden !important;
        margin: 0 !important;
        padding: 0 !important;
        border: none !important;
        position: absolute !important;
        left: -9999px !important;
        pointer-events: none !important;
    }}

    /* Active State (Signature Brand Yellow #FACC15) */
    div[data-testid="stRadioGroup"] > div:has(input:checked) [data-testid="stRadioOption"],
    div[data-testid="stRadioOption"]:has(input:checked),
    div[data-testid="stRadioGroup"] label:has(input:checked),
    div[data-testid="stRadioOption"][data-selected="true"] {{
        background-color: #FACC15 !important;
        background: #FACC15 !important;
        border-color: #EAB308 !important;
        box-shadow: 0 0 12px rgba(250, 204, 21, 0.45) !important;
    }}
    div[data-testid="stRadioGroup"] > div:has(input:checked) [data-testid="stRadioOption"] p,
    div[data-testid="stRadioOption"]:has(input:checked) p,
    div[data-testid="stRadioGroup"] label:has(input:checked) p,
    div[data-testid="stRadioOption"][data-selected="true"] p {{
        color: #000000 !important;
        font-weight: 800 !important;
    }}

    /* Native Action Buttons (Mobile Touch & iOS Safari Single-Tap Safe) */
    .stButton button {{
        background-color: #141416 !important;
        color: #FFFFFF !important;
        border: 1px solid #2E2E34 !important;
        border-radius: 6px !important;
        font-weight: 600 !important;
        min-height: 42px !important;
        touch-action: manipulation !important;
        -webkit-tap-highlight-color: rgba(250, 204, 21, 0.25) !important;
        user-select: none !important;
        cursor: pointer !important;
        transition: transform 0.1s ease, border-color 0.15s ease, background-color 0.15s ease !important;
    }}
    @media (hover: hover) and (pointer: fine) {{
        .stButton button:hover {{
            border-color: #FACC15 !important;
            color: #FACC15 !important;
        }}
    }}
    .stButton button:active {{
        border-color: #FACC15 !important;
        color: #FACC15 !important;
        background-color: #1F1F24 !important;
        transform: scale(0.98) !important;
    }}

    /* =========================================================
       EXTENDED HOURS TOGGLE - CLEAN TRANSPARENT WITH YELLOW SWITCH ONLY
       ========================================================= */
    div[data-testid="stToggle"],
    div[data-testid="stCheckbox"],
    div[class*="st-key-frag_toggle_ext"] {{
        display: flex !important;
        align-items: center !important;
        height: 100% !important;
        background: transparent !important;
        background-color: transparent !important;
        border: none !important;
        box-shadow: none !important;
    }}
    /* Label and text: strictly transparent background, crisp white readable text */
    div[data-testid="stToggle"] label,
    div[data-testid="stCheckbox"] label,
    div[class*="st-key-frag_toggle_ext"] label,
    div[data-testid="stWidgetLabel"] {{
        background: transparent !important;
        background-color: transparent !important;
        border: none !important;
        box-shadow: none !important;
        color: #E5E7EB !important;
        font-size: 0.82rem !important;
        font-weight: 600 !important;
        cursor: pointer !important;
    }}
    div[data-testid="stToggle"] label p,
    div[data-testid="stCheckbox"] label p,
    div[class*="st-key-frag_toggle_ext"] label p,
    div[data-testid="stWidgetLabel"] p,
    div[data-testid="stWidgetLabel"] span {{
        color: #FFFFFF !important;
        background: transparent !important;
        background-color: transparent !important;
    }}
    /* ONLY the small switch track (pill) turns yellow when checked */
    div[data-testid="stCheckbox"]:has(input:checked) div[class*="e1ap2qgk7"],
    div[data-testid="stToggle"]:has(input:checked) div[class*="e1ap2qgk7"],
    div[class*="st-key-frag_toggle_ext"]:has(input:checked) div[class*="e1ap2qgk7"],
    div[data-testid="stCheckbox"]:has(input:checked) label > div:first-of-type,
    div[data-testid="stToggle"]:has(input:checked) label > div:first-of-type,
    div[class*="st-key-frag_toggle_ext"]:has(input:checked) label > div:first-of-type {{
        background-color: #FACC15 !important;
        background: #FACC15 !important;
        border-color: #EAB308 !important;
        box-shadow: 0 0 10px rgba(250, 204, 21, 0.45) !important;
    }}
    /* The round sliding knob stays clean white */
    div[data-testid="stCheckbox"]:has(input:checked) div[class*="e1ap2qgk7"] > div,
    div[data-testid="stToggle"]:has(input:checked) div[class*="e1ap2qgk7"] > div,
    div[class*="st-key-frag_toggle_ext"]:has(input:checked) div[class*="e1ap2qgk7"] > div,
    div[data-testid="stCheckbox"]:has(input:checked) label > div:first-of-type > div,
    div[data-testid="stToggle"]:has(input:checked) label > div:first-of-type > div,
    div[class*="st-key-frag_toggle_ext"]:has(input:checked) label > div:first-of-type > div {{
        background-color: #FFFFFF !important;
        background: #FFFFFF !important;
    }}

    /* 6-to-a-Row Centered Grid Layout (Zero Overflow) */
    .heatmap-container {{
        width: 100% !important;
        max-width: 1340px !important;
        margin: 0 auto !important;
        padding: 0 !important;
        box-sizing: border-box !important;
    }}
    .section-container {{
        width: 100% !important;
        margin-bottom: 26px !important;
    }}
    .section-header {{
        display: flex;
        align-items: center;
        gap: 10px;
        margin-top: 18px;
        margin-bottom: 12px;
        padding-bottom: 8px;
        border-bottom: 1px solid #1E1E22;
    }}
    .section-title {{
        font-size: 0.82rem;
        font-weight: 800;
        letter-spacing: 1.6px;
        color: #E2E8F0;
        text-transform: uppercase;
    }}
    .section-badge {{
        font-size: 0.65rem;
        font-weight: 800;
        letter-spacing: 0.8px;
        color: #000000;
        background: #FACC15;
        padding: 2px 7px;
        border-radius: 4px;
        text-transform: uppercase;
    }}
    .heatmap-grid {{
        display: flex !important;
        flex-wrap: wrap !important;
        justify-content: center !important;
        gap: 10px !important;
        width: 100% !important;
        margin: 0 auto !important;
        box-sizing: border-box !important;
    }}
    @media (max-width: 1100px) and (min-width: 601px) {{
        .heatmap-grid {{
            display: flex !important;
            flex-wrap: wrap !important;
            justify-content: center !important;
            gap: 8px !important;
        }}
        .heatmap-card {{
            flex: 0 0 calc((100% - 16px) / 3) !important;
            max-width: calc((100% - 16px) / 3) !important;
            width: calc((100% - 16px) / 3) !important;
        }}
        .heatmap-card.sized-card {{
            flex: var(--card-grow, 1) 1 var(--card-basis-tablet, 180px) !important;
            max-width: var(--card-max-w, 340px) !important;
            width: auto !important;
        }}
    }}

    /* 3D Tactile Card Styling with Active Typography Injection */
    .heatmap-card {{
        font-family: {active_font_config['family']} !important;
        font-variant-numeric: tabular-nums;
        font-feature-settings: "tnum" 1;
        flex: 0 0 calc((100% - 50px) / 6) !important;
        max-width: calc((100% - 50px) / 6) !important;
        width: calc((100% - 50px) / 6) !important;
        min-height: 135px;
        min-width: 0 !important;
        box-sizing: border-box !important;
        border-radius: 8px;
        padding: 12px 6px 10px 6px;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        text-align: center;
        box-shadow: inset 1px 1px 1px rgba(255, 255, 255, 0.2), 
                    inset -1px -1px 2px rgba(0, 0, 0, 0.8), 
                    0 6px 12px rgba(0, 0, 0, 0.6);
        border: 1px solid rgba(255, 255, 255, 0.08);
        transition: transform 0.15s ease, box-shadow 0.15s ease;
        user-select: none;
        overflow: hidden !important;
        cursor: pointer !important;
        text-decoration: none !important;
        color: inherit !important;
    }}
    .heatmap-card:hover {{
        transform: translateY(-3px);
        box-shadow: inset 1px 1px 1px rgba(255, 255, 255, 0.3), 
                    0 8px 20px rgba(250, 204, 21, 0.25);
        border-color: rgba(250, 204, 21, 0.6);
        text-decoration: none !important;
    }}
    .heatmap-grid.sized-grid {{
        align-items: center !important;
    }}
    .heatmap-card.sized-card {{
        flex: var(--card-grow, 1) 1 var(--card-basis, 160px) !important;
        max-width: var(--card-max-w, 560px) !important;
        width: auto !important;
        min-height: var(--card-min-h, 125px) !important;
        padding: 14px 10px 12px 10px !important;
    }}
    .heatmap-card.sized-card .card-ticker {{
        font-size: calc(clamp(1.05rem, 1.35vw, {active_font_config['ticker_size']}) * var(--card-font-scale, 1)) !important;
    }}
    .heatmap-card.sized-card .card-pct {{
        font-size: calc(clamp(1.15rem, 1.45vw, {active_font_config['pct_size']}) * var(--card-font-scale, 1)) !important;
    }}
    .card-ticker {{
        font-family: {active_font_config['family']} !important;
        font-size: clamp(1.1rem, 1.35vw, {active_font_config['ticker_size']}) !important;
        font-weight: {active_font_config['ticker_weight']} !important;
        letter-spacing: {active_font_config['letter_spacing']} !important;
        color: #FACC15;
        margin-bottom: 1px;
        line-height: 1.1;
        text-shadow: 0 2px 4px rgba(0, 0, 0, 0.9);
        white-space: nowrap;
    }}
    .card-name {{
        font-family: {active_font_config['family']} !important;
        font-size: clamp(0.72rem, 0.82vw, 0.82rem) !important;
        color: #F1F5F9 !important;
        font-weight: 600 !important;
        letter-spacing: 0.2px !important;
        margin-bottom: 4px;
        line-height: 1.2;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        max-width: 95%;
        text-shadow: 0 1px 3px rgba(0, 0, 0, 0.95);
        opacity: 0.92;
    }}
    .card-pct {{
        font-family: {active_font_config['family']} !important;
        font-size: clamp(1.2rem, 1.45vw, {active_font_config['pct_size']}) !important;
        font-weight: {active_font_config['pct_weight']} !important;
        color: #FFFFFF;
        margin-bottom: 2px;
        text-shadow: 0 1px 3px rgba(0,0,0,0.8);
        line-height: 1.15;
        white-space: nowrap;
    }}
    .card-price {{
        font-family: {active_font_config['family']} !important;
        font-size: clamp(0.82rem, 0.95vw, {active_font_config['price_size']}) !important;
        color: #E2E8F0;
        font-weight: {active_font_config['price_weight']} !important;
        line-height: 1.1;
        white-space: nowrap;
    }}

    /* Institutional Extended Session (Pre/Post Market) Pill - Zero Emojis */
    .card-ext {{
        display: inline-flex;
        align-items: center;
        justify-content: center;
        gap: 4px;
        margin-top: 6px;
        padding: 2px 6px;
        border-radius: 4px;
        background: rgba(10, 10, 12, 0.75);
        border: 1px solid rgba(255, 255, 255, 0.1);
        font-size: clamp(0.66rem, 0.74vw, 0.74rem);
        letter-spacing: 0.1px;
        backdrop-filter: blur(4px);
        max-width: 96%;
        box-sizing: border-box;
        white-space: nowrap;
    }}
    .ext-metrics {{
        display: inline-flex;
        align-items: center;
        gap: 4px;
        white-space: nowrap;
    }}
    .ext-tag {{
        display: inline-flex;
        align-items: center;
        gap: 3.5px;
        font-weight: 800;
        font-size: 0.62rem;
        padding: 1.5px 5px;
        border-radius: 3px;
        letter-spacing: 0.8px;
        line-height: 1;
        text-transform: uppercase;
    }}
    .ext-dot {{
        width: 4px;
        height: 4px;
        border-radius: 50%;
        display: inline-block;
    }}
    .ext-pre {{
        background: rgba(245, 158, 11, 0.15);
        color: #FBBF24;
        border: 1px solid rgba(245, 158, 11, 0.4);
    }}
    .ext-pre .ext-dot {{
        background-color: #FBBF24;
        box-shadow: 0 0 4px #FBBF24;
    }}
    .ext-post {{
        background: rgba(56, 189, 248, 0.15);
        color: #38BDF8;
        border: 1px solid rgba(56, 189, 248, 0.4);
    }}
    .ext-post .ext-dot {{
        background-color: #38BDF8;
        box-shadow: 0 0 4px #38BDF8;
    }}
    @keyframes pulse-live {{
        0% {{ opacity: 1; transform: scale(1); }}
        50% {{ opacity: 0.45; transform: scale(0.85); }}
        100% {{ opacity: 1; transform: scale(1); }}
    }}
    .ext-live {{
        background: rgba(34, 197, 94, 0.15) !important;
        color: #4ADE80 !important;
        border: 1px solid rgba(34, 197, 94, 0.4) !important;
    }}
    .ext-live .ext-dot {{
        background-color: #4ADE80 !important;
        box-shadow: 0 0 5px #4ADE80 !important;
        animation: pulse-live 2s infinite ease-in-out !important;
    }}
    .ext-price {{
        color: #E2E8F0;
        font-weight: 600;
        font-size: 0.76rem;
    }}
    .ext-pct.positive {{
        color: #4ADE80;
        font-weight: 700;
        font-size: 0.76rem;
    }}
    .ext-pct.negative {{
        color: #F87171;
        font-weight: 700;
        font-size: 0.76rem;
    }}
    .ext-pct.neutral {{
        color: #9CA3AF;
        font-weight: 600;
        font-size: 0.76rem;
    }}

    /* Tablet & Medium Screens (Max-Width: 768px) - 4 Timeframes per row across 2 rows */
    @media (max-width: 768px) {{
        div[data-testid="stElementContainer"]:has(div[data-testid="stRadio"]),
        div[data-testid="stElementContainer"]:has(.stRadio),
        div.element-container:has(div[data-testid="stRadio"]),
        div.element-container:has(.stRadio) {{
            width: 100% !important;
            display: flex !important;
            flex-direction: column !important;
            align-items: center !important;
            justify-content: center !important;
        }}
        div[data-testid="stRadio"],
        div.stRadio {{
            width: 100% !important;
            display: flex !important;
            justify-content: center !important;
            align-items: center !important;
            margin-left: auto !important;
            margin-right: auto !important;
        }}
        div[data-testid="stRadioGroup"],
        div[data-testid="stRadio"] > div[role="radiogroup"],
        div.stRadio > div[role="radiogroup"] {{
            display: grid !important;
            grid-template-columns: repeat(4, 1fr) !important;
            grid-template-rows: repeat(2, auto) !important;
            gap: 5px !important;
            padding: 5px !important;
            width: 100% !important;
            max-width: 540px !important;
            margin-left: auto !important;
            margin-right: auto !important;
            box-sizing: border-box !important;
        }}
        div[data-testid="stRadioOption"],
        div[data-testid="stRadioGroup"] label {{
            width: 100% !important;
            min-width: 0 !important;
            padding: 7px 2px !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            text-align: center !important;
            box-sizing: border-box !important;
        }}
        div[data-testid="stRadioOption"] p,
        div[data-testid="stRadioGroup"] label p {{
            font-size: 0.70rem !important;
            font-weight: 700 !important;
            white-space: nowrap !important;
            text-align: center !important;
            margin: 0 !important;
        }}
    }}

    /* =========================================================
       MOBILE VIEWPORT OPTIMISATIONS (MAX-WIDTH: 600PX)
       Strict containment, 3-tiles per row, zero overlap
       ========================================================= */
    @media (max-width: 600px) {{
        .block-container,
        .stMainBlockContainer,
        div[data-testid="stAppViewBlockContainer"],
        section.main > div.block-container {{
            padding-left: 8px !important;
            padding-right: 8px !important;
            padding-top: 1.25rem !important;
        }}
        div[data-testid="stElementContainer"]:has(div[data-testid="stRadio"]),
        div[data-testid="stElementContainer"]:has(.stRadio),
        div.element-container:has(div[data-testid="stRadio"]),
        div.element-container:has(.stRadio) {{
            width: 100% !important;
            display: flex !important;
            flex-direction: column !important;
            align-items: center !important;
            justify-content: center !important;
        }}
        div[data-testid="stRadio"],
        div.stRadio {{
            margin-left: auto !important;
            margin-right: auto !important;
            width: 100% !important;
            display: flex !important;
            justify-content: center !important;
            align-items: center !important;
        }}
        div[data-testid="stRadioGroup"],
        div[data-testid="stRadio"] > div[role="radiogroup"],
        div.stRadio > div[role="radiogroup"] {{
            display: grid !important;
            grid-template-columns: repeat(4, 1fr) !important;
            grid-template-rows: repeat(2, auto) !important;
            gap: 4px !important;
            padding: 4px !important;
            width: 100% !important;
            max-width: 100% !important;
            margin-left: auto !important;
            margin-right: auto !important;
            box-sizing: border-box !important;
        }}
        div[data-testid="stRadioOption"],
        div[data-testid="stRadioGroup"] label {{
            width: 100% !important;
            min-width: 0 !important;
            padding: 7px 1px !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            text-align: center !important;
            box-sizing: border-box !important;
            border-radius: 5px !important;
        }}
        div[data-testid="stRadioOption"] p,
        div[data-testid="stRadioGroup"] label p {{
            font-size: clamp(0.55rem, 2.2vw, 0.67rem) !important;
            font-weight: 700 !important;
            white-space: nowrap !important;
            text-align: center !important;
            margin: 0 !important;
            letter-spacing: -0.2px !important;
        }}
        .heatmap-grid {{
            display: grid !important;
            grid-template-columns: repeat(3, minmax(0, 1fr)) !important;
            gap: 6px !important;
        }}
        .heatmap-grid.sized-grid {{
            grid-template-columns: repeat(6, minmax(0, 1fr)) !important;
            grid-auto-flow: dense !important;
            gap: 6px !important;
        }}
        .heatmap-card {{
            flex: initial !important;
            width: 100% !important;
            max-width: 100% !important;
            min-height: 130px !important;
            padding: 7px 4px 6px 4px !important;
            border-radius: 6px !important;
            display: flex !important;
            flex-direction: column !important;
            justify-content: center !important;
            align-items: center !important;
            overflow: hidden !important;
            box-sizing: border-box !important;
            cursor: pointer !important;
            text-decoration: none !important;
            color: inherit !important;
        }}
        .heatmap-card.sized-card {{
            grid-column: span var(--mobile-span, 2) !important;
            min-height: var(--mobile-min-h, 128px) !important;
            width: 100% !important;
            max-width: 100% !important;
        }}
        .card-ticker {{
            font-size: 0.94rem !important;
            margin-bottom: 0px !important;
            line-height: 1.05 !important;
        }}
        .card-name {{
            font-size: 0.58rem !important;
            margin-bottom: 2px !important;
            line-height: 1.15 !important;
            max-width: 95% !important;
            overflow: hidden !important;
            text-overflow: ellipsis !important;
            white-space: nowrap !important;
        }}
        .card-pct {{
            font-size: 1.00rem !important;
            margin-bottom: 1px !important;
            line-height: 1.1 !important;
        }}
        .card-price {{
            font-size: 0.72rem !important;
            line-height: 1.05 !important;
            margin-bottom: 0px !important;
        }}
        /* Mobile Extended Session Pill: Clean 2-Row Stack with FULL Price Visibility */
        .card-ext {{
            display: flex !important;
            flex-direction: column !important;
            align-items: center !important;
            justify-content: center !important;
            gap: 2px !important;
            margin-top: 3px !important;
            margin-bottom: 0px !important;
            padding: 2.5px 5px !important;
            border-radius: 4px !important;
            width: calc(100% - 6px) !important;
            max-width: 98% !important;
            box-sizing: border-box !important;
            background: rgba(10, 10, 12, 0.85) !important;
        }}
        .ext-tag {{
            font-size: 0.50rem !important;
            padding: 1px 4px !important;
            gap: 2px !important;
            letter-spacing: 0.5px !important;
            line-height: 1 !important;
        }}
        .ext-dot {{
            width: 3px !important;
            height: 3px !important;
        }}
        .ext-metrics {{
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            gap: 4px !important;
            width: 100% !important;
            white-space: nowrap !important;
        }}
        .ext-price {{
            font-size: 0.65rem !important;
            color: #F1F5F9 !important;
            font-weight: 600 !important;
            white-space: nowrap !important;
            overflow: visible !important;
            max-width: none !important;
            line-height: 1.1 !important;
        }}
        .ext-pct {{
            font-size: 0.65rem !important;
            font-weight: 700 !important;
            white-space: nowrap !important;
            line-height: 1.1 !important;
        }}
    }}

    /* Institutional Asset Modal Dialog Styling */
    div[data-testid="stDialog"],
    .stDialog {{
        background-color: rgba(0, 0, 0, 0.75) !important;
    }}
    section[role="dialog"],
    [data-testid="stDialog"] > div,
    [data-testid="stDialog"] section {{
        background-color: #0A0D14 !important;
        border: 1px solid #1E293B !important;
        border-radius: 16px !important;
        box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.9) !important;
        color: #FFFFFF !important;
    }}
    div[data-testid="stDialog"] header,
    section[role="dialog"] header,
    div[role="dialog"] header {{
        background: transparent !important;
        border-bottom: none !important;
    }}
    div[data-testid="stDialog"] header button,
    section[role="dialog"] header button,
    div[role="dialog"] header button {{
        color: #94A3B8 !important;
    }}
    div[data-testid="stDialog"] header button:hover,
    section[role="dialog"] header button:hover,
    div[role="dialog"] header button:hover {{
        color: #FACC15 !important;
    }}

    /* Modal Responsive Grids */
    .modal-fundamentals-grid {{
        display: grid !important;
        grid-template-columns: repeat(4, minmax(0, 1fr)) !important;
        gap: 8px !important;
        width: 100% !important;
        box-sizing: border-box !important;
    }}
    .modal-fundamentals-grid > div {{
        min-width: 0 !important;
        box-sizing: border-box !important;
    }}
    .modal-scorecard-grid {{
        display: grid !important;
        grid-template-columns: repeat(4, minmax(0, 1fr)) !important;
        gap: 8px !important;
        width: 100% !important;
        box-sizing: border-box !important;
    }}
    .modal-scorecard-grid > div {{
        min-width: 0 !important;
        box-sizing: border-box !important;
    }}
    .modal-lower-grid {{
        display: grid !important;
        grid-template-columns: 1fr 1fr !important;
        gap: 10px !important;
        margin-bottom: 16px !important;
        width: 100% !important;
        box-sizing: border-box !important;
    }}
    .modal-lower-grid > div {{
        min-width: 0 !important;
        box-sizing: border-box !important;
    }}

    /* Header Title & Subtitle */
    .main-title {{
        margin: 15px 0 0 0 !important;
        font-size: 2.3rem !important;
        font-weight: 800 !important;
        color: #FFFFFF !important;
        letter-spacing: -0.5px !important;
        line-height: 1.15 !important;
    }}
    .title-line-1 {{
        display: inline;
    }}
    .title-line-2 {{
        display: inline;
        margin-left: 0.25em;
    }}
    .main-subtitle {{
        margin: 4px 0 0 0 !important;
        color: #888888 !important;
        font-size: 0.82rem !important;
        letter-spacing: 2px !important;
        font-weight: 600 !important;
        line-height: 1.35 !important;
    }}
    .sub-line-1 {{
        display: inline;
    }}
    .sub-line-2 {{
        display: inline;
        margin-left: 0.35em;
    }}

    /* Mobile Modal & Viewport Lock */
    @media (max-width: 600px) {{
        html, body, .stApp, [data-testid="stAppViewContainer"], .main {{
            overflow-x: hidden !important;
            max-width: 100vw !important;
            width: 100vw !important;
        }}

        /* Force Title & Subtitle 2-line break on all mobile screens and fill screen */
        .main-title {{
            font-size: clamp(2.05rem, 9.8vw, 2.75rem) !important;
            line-height: 1.1 !important;
            letter-spacing: -0.6px !important;
            margin: 6px 0 0 0 !important;
        }}
        .title-line-1 {{
            display: block !important;
            white-space: nowrap !important;
        }}
        .title-line-2 {{
            display: block !important;
            white-space: nowrap !important;
            margin-left: 0 !important;
            margin-top: 3px !important;
        }}
        .main-subtitle {{
            font-size: clamp(0.68rem, 2.7vw, 0.78rem) !important;
            letter-spacing: 2px !important;
            margin-top: 6px !important;
            line-height: 1.35 !important;
        }}
        .sub-line-1 {{
            display: block !important;
            white-space: nowrap !important;
        }}
        .sub-line-2 {{
            display: block !important;
            white-space: nowrap !important;
            margin-left: 0 !important;
            margin-top: 1px !important;
        }}

        /* Fullscreen scrollable backdrop for mobile dialog */
        div[data-testid="stDialog"],
        .stDialog {{
            position: fixed !important;
            top: 0 !important;
            left: 0 !important;
            right: 0 !important;
            bottom: 0 !important;
            width: 100% !important;
            height: 100% !important;
            overflow-y: auto !important;
            overflow-x: hidden !important;
            -webkit-overflow-scrolling: touch !important;
            display: flex !important;
            justify-content: center !important;
            align-items: flex-start !important;
            padding: 10px 6px 36px 6px !important;
            margin: 0 !important;
            box-sizing: border-box !important;
            z-index: 999999 !important;
        }}

        /* Target ONLY the modal window frame */
        div[data-testid="stDialog"] > div,
        div[data-testid="stDialog"] div.ep9mgll1,
        div.stDialog > div,
        div.stDialog div.ep9mgll1,
        [data-testid="stDialog"] section,
        section[role="dialog"] {{
            width: 96vw !important;
            max-width: 96vw !important;
            min-width: 0 !important;
            margin: 8px auto 24px auto !important;
            position: relative !important;
            top: 0 !important;
            left: 0 !important;
            transform: none !important;
            box-sizing: border-box !important;
            border-radius: 14px !important;
        }}

        /* Dialog inner content wrapper padding */
        div[data-testid="stDialog"] section,
        section[role="dialog"],
        div[data-testid="stDialog"] .ep9mgll6 {{
            padding: 10px 8px !important;
            box-sizing: border-box !important;
            width: 100% !important;
            max-width: 100% !important;
        }}

        div[data-testid="stDialog"] header,
        section[role="dialog"] header,
        div[data-testid="stDialog"] h2 {{
            width: 100% !important;
            max-width: 100% !important;
            min-width: 0 !important;
            padding: 4px 6px 0 6px !important;
            box-sizing: border-box !important;
            font-size: 1.0rem !important;
        }}

        .modal-header-container {{
            flex-direction: column !important;
            align-items: flex-start !important;
            gap: 6px !important;
        }}
        .modal-header-price {{
            text-align: left !important;
        }}
        .modal-fundamentals-grid {{
            grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
            gap: 6px !important;
            width: 100% !important;
        }}
        .modal-fundamentals-grid > div {{
            width: 100% !important;
            min-width: 0 !important;
            padding: 8px 4px !important;
            box-sizing: border-box !important;
        }}
        .modal-scorecard-grid {{
            grid-template-columns: repeat(4, minmax(0, 1fr)) !important;
            gap: 4px !important;
            width: 100% !important;
        }}
        .modal-scorecard-grid > div {{
            width: 100% !important;
            min-width: 0 !important;
            padding: 6px 2px !important;
            box-sizing: border-box !important;
        }}
        .modal-lower-grid {{
            grid-template-columns: 1fr !important;
            gap: 8px !important;
            margin-bottom: 12px !important;
            width: 100% !important;
        }}
        .modal-lower-grid > div {{
            width: 100% !important;
            min-width: 0 !important;
            box-sizing: border-box !important;
        }}
    }}

    /* Instagram Brand Badge Button */
    .instagram-brand-btn {{
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        gap: 8px !important;
        background-color: #FACC15 !important;
        color: #0F172A !important;
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
        font-weight: 800 !important;
        font-size: 0.95rem !important;
        letter-spacing: -0.01em !important;
        padding: 8px 18px !important;
        border-radius: 8px !important;
        border: 1px solid #EAB308 !important;
        text-decoration: none !important;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.3) !important;
        transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1) !important;
    }}
    .instagram-brand-btn:hover {{
        background-color: #EAB308 !important;
        transform: translateY(-2px) !important;
        box-shadow: 0 6px 16px rgba(250, 204, 21, 0.45) !important;
        color: #000000 !important;
    }}
    .instagram-brand-btn svg {{
        stroke: #0F172A !important;
        transition: transform 0.2s ease !important;
    }}
    .instagram-brand-btn:hover svg {{
        stroke: #000000 !important;
        transform: scale(1.08) !important;
    }}
</style>
"""

st.markdown(css_content, unsafe_allow_html=True)


# 5. Colour Interpolation Logic (-5% to +5%)
def get_heat_color(pct):
    if pct is None or np.isnan(pct):
        return "#262626"

    # Clamp value between -5.0 and +5.0
    clamped = max(-5.0, min(5.0, pct))

    if clamped > 0:
        # Interpolate between Neutral Dark (#222222) and Vibrant Green (#15803d)
        ratio = clamped / 5.0
        r = int(34 + ratio * (21 - 34))
        g = int(34 + ratio * (128 - 34))
        b = int(34 + ratio * (61 - 34))
    else:
        # Interpolate between Neutral Dark (#222222) and Deep Red (#991b1b)
        ratio = abs(clamped) / 5.0
        r = int(34 + ratio * (153 - 34))
        g = int(34 + ratio * (27 - 34))
        b = int(34 + ratio * (27 - 34))

    return f"rgb({r}, {g}, {b})"


# Global Currency Mapping for Future Asset Additions
GLOBAL_CURRENCY_SYMBOLS = {
    "USD": "$",
    "GBP": "£",
    "GBp": "£",
    "GBX": "£",
    "EUR": "€",
    "JPY": "¥",
    "CHF": "CHF ",
    "CAD": "C$",
    "AUD": "A$",
    "HKD": "HK$",
    "SGD": "S$",
}

# Curated Asset Names for Beginner Clarity
KNOWN_ASSET_NAMES = {
    "NVDA": "NVIDIA",
    "TSLA": "Tesla",
    "PLTR": "Palantir",
    "AMD": "Advanced Micro Devices",
    "ARM": "Arm Holdings",
    "AVGO": "Broadcom",
    "ALAB": "Astera Labs",
    "ASML": "ASML",
    "GOOG": "Alphabet (Google)",
    "GOOGL": "Alphabet (Google)",
    "MRVL": "Marvell Technology",
    "MU": "Micron Technology",
    "TSM": "TSMC",
    "SMGB.L": "VanEck Semiconductor ETF",
    "XNAQ.L": "Xtrackers Nasdaq 100 ETF",
    "VWRP.L": "Vanguard FTSE All-World",
    "VWRL.L": "Vanguard FTSE All-World",
    "VWRD.L": "Vanguard FTSE All-World (USD)",
    "QQQ": "Invesco QQQ Trust",
    "SPY": "SPDR S&P 500 ETF",
    "SMH": "VanEck Semiconductor ETF",
    "SOXX": "iShares Semiconductor ETF",
    "MSTR": "MicroStrategy",
    "BTC-USD": "Bitcoin",
    "ETH-USD": "Ethereum",
    "SOL-USD": "Solana",
    "VUAG.L": "Vanguard S&P 500 ETF",
    "VHVG.L": "Vanguard Developed World",
    "EQQQ.L": "Invesco Nasdaq 100 ETF",
    "VUSA.L": "Vanguard S&P 500 ETF",
    "IITU.L": "iShares S&P 500 Info Tech",
    "SPCX": "SpaceX Holdings",
    "AAPL": "Apple",
    "MSFT": "Microsoft",
    "SKHY": "SK hynix",
    "AMZN": "Amazon",
    "META": "Meta Platforms",
    "RR.L": "Rolls-Royce Holdings",
    "BA.L": "BAE Systems",
    "AZN.L": "AstraZeneca",
    "SHEL.L": "Shell",
    "BP.L": "BP",
    "HSBA.L": "HSBC Holdings",
    "ULVR.L": "Unilever",
}

def format_display_name(ticker, info):
    t_up = ticker.upper()
    if t_up in KNOWN_ASSET_NAMES:
        return KNOWN_ASSET_NAMES[t_up]
    raw = info.get("shortName") or info.get("longName") or ""
    if not raw:
        return ticker
    # Clean verbose legal entity prefixes
    if raw.upper().startswith("VANGUARD FUNDS PLC "):
        raw = "Vanguard " + raw[19:]
    elif raw.upper().startswith("XTRACKERS (IE) PUBLIC LIMITED C"):
        raw = "Xtrackers " + raw[31:]
    # Clean verbose legal entity suffixes
    for suffix in [", Inc.", " Inc.", " Inc", ", LLC", " LLC", " Corporation", " Corp.", " Corp", " Co.", " plc", " PLC", " Public Limited Company"]:
        if raw.endswith(suffix):
            raw = raw[:-len(suffix)]
    return raw.strip()

# Curated Short Names for Watchlist Chips (Solution 1)
WATCHLIST_DISPLAY_NAMES = {
    # Tech Giants & US Equities
    "NVDA": "Nvidia (NVDA)",
    "TSLA": "Tesla (TSLA)",
    "PLTR": "Palantir (PLTR)",
    "AMD": "AMD (AMD)",
    "ARM": "Arm (ARM)",
    "AVGO": "Broadcom (AVGO)",
    "ALAB": "Astera Labs (ALAB)",
    "ASML": "ASML (ASML)",
    "GOOG": "Google (GOOG)",
    "GOOGL": "Google (GOOGL)",
    "MRVL": "Marvell (MRVL)",
    "MU": "Micron (MU)",
    "TSM": "TSMC (TSM)",
    "MSFT": "Microsoft (MSFT)",
    "AAPL": "Apple (AAPL)",
    "SKHY": "SK hynix (SKHY)",
    "AMZN": "Amazon (AMZN)",
    "META": "Meta (META)",
    "MSTR": "MicroStrategy (MSTR)",

    # Private Assets / Special (SpaceX - strictly confirmed)
    "SPCX": "SpaceX (SPCX)",

    # Crypto
    "BTC-USD": "Bitcoin (BTC)",
    "ETH-USD": "Ethereum (ETH)",
    "SOL-USD": "Solana (SOL)",

    # US ETFs
    "QQQ": "Nasdaq 100 (QQQ)",
    "SPY": "S&P 500 (SPY)",
    "SMH": "VanEck Semi (SMH)",
    "SOXX": "iShares Semi (SOXX)",

    # UK / London Stock Exchange ETFs & Equities
    "VWRP.L": "Vanguard All-World (VWRP)",
    "VWRL.L": "Vanguard All-World (VWRL)",
    "VWRD.L": "Vanguard All-World (VWRD)",
    "VUAG.L": "Vanguard S&P 500 (VUAG)",
    "VHVG.L": "Vanguard Dev World (VHVG)",
    "VUSA.L": "Vanguard S&P 500 (VUSA)",
    "SMGB.L": "VanEck Semi (SMGB)",
    "XNAQ.L": "Nasdaq 100 (XNAQ)",
    "EQQQ.L": "Invesco EQQQ (EQQQ)",
    "IITU.L": "iShares US Tech (IITU)",
    "RR.L": "Rolls-Royce (RR)",
    "BA.L": "BAE Systems (BA)",
    "AZN.L": "AstraZeneca (AZN)",
    "SHEL.L": "Shell (SHEL)",
    "BP.L": "BP (BP)",
    "HSBA.L": "HSBC (HSBA)",
    "ULVR.L": "Unilever (ULVR)",
}

def format_watchlist_chip(ticker: str) -> str:
    """Format active watchlist multiselect chips with clean brand names and ticker (Solution 1)."""
    t_clean = str(ticker).strip()
    t_up = t_clean.upper()
    if t_up in WATCHLIST_DISPLAY_NAMES:
        return WATCHLIST_DISPLAY_NAMES[t_up]
    if t_up in KNOWN_ASSET_NAMES:
        base = KNOWN_ASSET_NAMES[t_up]
        short_t = t_up.replace(".L", "")
        return f"{base} ({short_t})"
    return t_clean

# Interactive Ticker & Company Search Functionality
@st.cache_data(ttl=300)
def search_tickers(query: str):
    q_clean = query.strip()
    if not q_clean or len(q_clean) < 2:
        return []
    try:
        url = f"https://query2.finance.yahoo.com/v1/finance/search?q={urllib.parse.quote(q_clean)}&quotesCount=8&newsCount=0"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=3.5) as resp:
            data = json.loads(resp.read().decode())
            results = []
            for q in data.get("quotes", []):
                sym = q.get("symbol")
                if not sym:
                    continue
                qtype = q.get("quoteType", "")
                if qtype in ["EQUITY", "ETF", "MUTUALFUND", "CRYPTOCURRENCY"] or not qtype:
                    name = q.get("shortname") or q.get("longname") or sym
                    if sym.upper() in KNOWN_ASSET_NAMES:
                        display_name = KNOWN_ASSET_NAMES[sym.upper()]
                    else:
                        display_name = name
                    results.append({
                        "symbol": sym,
                        "name": display_name,
                        "type": qtype,
                        "exchange": q.get("exchDisp") or q.get("exchange") or "",
                    })
            return results
    except Exception:
        return []

# 6. Market Data Fetcher with Live Intraday 1m Chart, 15m Backfill & Parallel Execution
_FUNDAMENTALS_CACHE = {}
_FUNDAMENTALS_LOCK = threading.Lock()
_FUNDAMENTALS_TTL = 3600  # 1 hour cache for slow static fundamentals (market cap, P/E, sector)


def _get_cached_fundamentals(ticker: str, need_full_info: bool = False) -> dict:
    t_key = ticker.upper()
    now_ts = time.time()
    with _FUNDAMENTALS_LOCK:
        cached = _FUNDAMENTALS_CACHE.get(t_key)
        if cached and (now_ts - cached["ts"] < _FUNDAMENTALS_TTL):
            if not need_full_info or cached.get("has_full"):
                return cached["data"]

    data = {}
    try:
        t = yf.Ticker(ticker)
        if need_full_info:
            info = t.info if hasattr(t, "info") else {}
            if isinstance(info, dict):
                data.update(info)
        if not data.get("marketCap"):
            try:
                mc = getattr(t.fast_info, "market_cap", None) or t.fast_info.get("marketCap")
                if mc:
                    data["marketCap"] = float(mc)
            except Exception:
                pass
        if not data.get("currency"):
            try:
                curr = getattr(t.fast_info, "currency", None) or t.fast_info.get("currency")
                if curr:
                    data["currency"] = curr
            except Exception:
                pass
        if not data.get("quoteType"):
            try:
                qt = getattr(t.fast_info, "quote_type", None) or t.fast_info.get("quoteType")
                if qt:
                    data["quoteType"] = qt
            except Exception:
                pass
    except Exception:
        pass

    with _FUNDAMENTALS_LOCK:
        prev = _FUNDAMENTALS_CACHE.get(t_key, {}).get("data", {})
        merged = {**prev, **data}
        _FUNDAMENTALS_CACHE[t_key] = {
            "ts": now_ts,
            "has_full": need_full_info or _FUNDAMENTALS_CACHE.get(t_key, {}).get("has_full", False),
            "data": merged,
        }
        return merged


def _fetch_single_ticker_raw(ticker: str, need_full_info: bool = False):
    try:
        t = yf.Ticker(ticker)

        # 1. Fetch live 1D / 1m intraday chart + authoritative 1D metadata FIRST
        # (Yahoo's v8 chart endpoint is never blocked on Cloud IPs and updates tick-by-tick for LSE & US)
        hist_1d = pd.DataFrame()
        meta_1d = {}
        try:
            hist_1d = t.history(period="1d", interval="1m", prepost=True, auto_adjust=False)
            meta_1d = dict(t.get_history_metadata() or {})
        except Exception:
            meta_1d = {}

        # 2. Fetch 5Y daily history with nominal prices
        hist = t.history(period="5y", auto_adjust=False)
        if hist.empty and hist_1d.empty:
            return None

        # 3. Backfill missing recent daily sessions from 5d / 15m intraday bars
        # (Fixes Yahoo Finance's LSE ETF bug where recent trading days are missing or NaN in the 1d OHLCV table)
        try:
            hist_15m = t.history(period="5d", interval="15m", prepost=False, auto_adjust=False)
            if not hist_15m.empty and "Close" in hist_15m.columns:
                h15_valid = hist_15m.dropna(subset=["Close"])
                h15_valid = h15_valid[h15_valid["Close"] > 0]
                if not h15_valid.empty:
                    daily_15 = h15_valid.resample("1D").agg({
                        "Open": "first",
                        "High": "max",
                        "Low": "min",
                        "Close": "last",
                        "Volume": "sum",
                    }).dropna(subset=["Close"])
                    daily_15 = daily_15[daily_15["Close"] > 0]
                    if hist.empty:
                        hist = daily_15
                    else:
                        existing_dates = set(hist.dropna(subset=["Close"]).index.date)
                        missing_rows = [row for idx, row in daily_15.iterrows() if idx.date() not in existing_dates]
                        if missing_rows:
                            missing_df = pd.DataFrame(missing_rows)
                            if hist.index.tz is not None and missing_df.index.tz is not None:
                                missing_df.index = missing_df.index.tz_convert(hist.index.tz)
                            for col in hist.columns:
                                if col not in missing_df.columns:
                                    missing_df[col] = 0.0
                            hist = pd.concat([hist, missing_df[hist.columns]]).sort_index()
        except Exception:
            pass

        # Discard any incomplete or provisional rows where Close is missing or zero
        hist = hist.dropna(subset=["Close"])
        hist = hist[hist["Close"] > 0]
        if hist.empty:
            return None

        # 4. Anchor current_price and today's active session date from authoritative 1D metadata / 1m bars
        periods = meta_1d.get("currentTradingPeriod", {}) if meta_1d else {}
        now_utc = pd.Timestamp.now(tz="UTC")
        reg_info = periods.get("regular", {})
        pre_info = periods.get("pre", {})
        post_info = periods.get("post", {})

        is_reg_open = (reg_info.get("start") <= now_utc <= reg_info.get("end")) if (reg_info.get("start") and reg_info.get("end")) else False
        is_pre = (pre_info.get("start") <= now_utc < pre_info.get("end")) if (pre_info.get("start") and pre_info.get("end")) else False
        is_post = (post_info.get("start") <= now_utc <= post_info.get("end")) if (post_info.get("start") and post_info.get("end")) else False

        reg_p = meta_1d.get("regularMarketPrice")
        reg_t = meta_1d.get("regularMarketTime")

        # If regular session is currently open and 1m candles have an even newer regular print, check it
        if is_reg_open and not hist_1d.empty and "Close" in hist_1d.columns and reg_info.get("start") and reg_info.get("end"):
            try:
                reg_1m = hist_1d[(hist_1d.index >= reg_info["start"]) & (hist_1d.index <= reg_info["end"])]["Close"].dropna()
                if not reg_1m.empty and float(reg_1m.iloc[-1]) > 0:
                    if not reg_p or reg_1m.index[-1] > pd.Timestamp(reg_t):
                        reg_p = float(reg_1m.iloc[-1])
                        reg_t = reg_1m.index[-1]
            except Exception:
                pass

        ref_hist_close = float(hist["Close"].iloc[-1])
        reg_day_ts = None
        if reg_p and float(reg_p) > 0:
            cand_p = float(reg_p)
            # Align unit scale if metadata and history ever differ by 100x (GBp vs GBP)
            if 0.2 * ref_hist_close <= cand_p <= 5.0 * ref_hist_close:
                current_price = cand_p
            elif 0.2 * ref_hist_close <= (cand_p / 100.0) <= 5.0 * ref_hist_close:
                current_price = cand_p / 100.0
            elif 0.2 * ref_hist_close <= (cand_p * 100.0) <= 5.0 * ref_hist_close:
                current_price = cand_p * 100.0
            else:
                current_price = cand_p

            if reg_t is not None:
                try:
                    reg_dt = pd.Timestamp(reg_t)
                    if hist.index.tz is not None:
                        reg_dt = reg_dt.tz_convert(hist.index.tz) if reg_dt.tz is not None else reg_dt.tz_localize(hist.index.tz)
                    reg_day_ts = reg_dt.normalize()
                    last_hist_day = hist.index[-1].normalize()
                    if reg_day_ts > last_hist_day:
                        new_row = hist.iloc[[-1]].copy()
                        new_row.index = pd.DatetimeIndex([reg_day_ts])
                        new_row["Close"] = current_price
                        new_row["Open"] = current_price
                        new_row["High"] = float(meta_1d.get("regularMarketDayHigh") or current_price)
                        new_row["Low"] = float(meta_1d.get("regularMarketDayLow") or current_price)
                        if "Volume" in new_row.columns:
                            new_row["Volume"] = float(meta_1d.get("regularMarketVolume") or 0.0)
                        hist = pd.concat([hist, new_row]).sort_index()
                    elif reg_day_ts == last_hist_day:
                        hist.iloc[-1, hist.columns.get_loc("Close")] = current_price
                except Exception:
                    pass
        else:
            current_price = ref_hist_close

        if len(hist) < 2 and not (meta_1d.get("previousClose") or meta_1d.get("chartPreviousClose")):
            return None

        first_dt = hist.index[0]
        last_dt = hist.index[-1]
        listed_since = first_dt.strftime("%b '%y")

        def get_historical_close(target_dt, tolerance_days=10):
            past = hist[hist.index <= target_dt]
            if not past.empty:
                return float(past["Close"].iloc[-1])
            # Allow a small grace window for weekends/holidays at the boundary of 5Y history
            if first_dt <= target_dt + pd.Timedelta(days=tolerance_days):
                return float(hist["Close"].iloc[0])
            return None

        # 5. Exact 1D Previous Close: use authoritative 1D chart previousClose when regular session belongs to current period
        p_1d = None
        prev_c = meta_1d.get("previousClose") or meta_1d.get("chartPreviousClose")
        period_day_ts = None
        if reg_info.get("start"):
            try:
                p_dt = pd.Timestamp(reg_info["start"])
                if hist.index.tz is not None:
                    p_dt = p_dt.tz_convert(hist.index.tz) if p_dt.tz is not None else p_dt.tz_localize(hist.index.tz)
                period_day_ts = p_dt.normalize()
            except Exception:
                period_day_ts = None

        # Check if market hasn't opened today yet and Yahoo already rolled previousClose to yesterday's close
        rolled_pre_open = (
            reg_day_ts is not None
            and period_day_ts is not None
            and reg_day_ts < period_day_ts
            and prev_c is not None
            and abs(float(prev_c) - current_price) < 1e-4
        )
        if prev_c and float(prev_c) > 0 and not rolled_pre_open:
            pv = float(prev_c)
            if 0.2 * current_price <= pv <= 5.0 * current_price:
                p_1d = pv
            elif 0.2 * current_price <= (pv / 100.0) <= 5.0 * current_price:
                p_1d = pv / 100.0
            elif 0.2 * current_price <= (pv * 100.0) <= 5.0 * current_price:
                p_1d = pv * 100.0

        if p_1d is None:
            p_1d = float(hist["Close"].iloc[-2]) if len(hist) >= 2 else current_price

        # 1W: Return compared to 7 calendar days ago (closest trading session on or before)
        p_1w = get_historical_close(last_dt - pd.Timedelta(days=7))

        # 1M: Return compared to 1 calendar month ago (closest trading session on or before)
        p_1m = get_historical_close(last_dt - pd.DateOffset(months=1))

        # 3M: Return compared to 3 calendar months ago (closest trading session on or before)
        p_3m = get_historical_close(last_dt - pd.DateOffset(months=3))

        # 6M: Return compared to 6 calendar months ago (closest trading session on or before)
        p_6m = get_historical_close(last_dt - pd.DateOffset(months=6))

        # YTD: Return compared to the final close of the previous calendar year
        cur_year = last_dt.year
        prev_year_df = hist[hist.index.year < cur_year]
        if not prev_year_df.empty:
            p_ytd = float(prev_year_df["Close"].iloc[-1])
        elif first_dt <= pd.Timestamp(year=cur_year, month=1, day=10, tz=first_dt.tz):
            p_ytd = float(hist["Close"].iloc[0])
        else:
            p_ytd = None

        # 1Y: Return compared to 1 calendar year ago (closest trading session on or before)
        p_1y = get_historical_close(last_dt - pd.DateOffset(years=1))

        # 5Y: Return compared to 5 calendar years ago (closest trading session on or before)
        p_5y = get_historical_close(last_dt - pd.DateOffset(years=5))

        # 6. Cached Fundamentals & Currency Detection (no blocking t.info on grid refreshes)
        info = _get_cached_fundamentals(ticker, need_full_info=need_full_info)
        if meta_1d.get("shortName") and "shortName" not in info:
            info = {**info, "shortName": meta_1d.get("shortName"), "longName": meta_1d.get("longName")}

        raw_currency = meta_1d.get("currency") or info.get("currency", None)
        currency = GLOBAL_CURRENCY_SYMBOLS.get(raw_currency, "£" if ticker.upper().endswith(".L") else "$")

        is_pence = False
        if raw_currency in ["GBp", "GBX"]:
            is_pence = True
        elif raw_currency is None and ticker.upper().endswith(".L") and current_price > 800:
            is_pence = True

        # 7. Cloud-Resilient Pre-Market & Post-Market Extended Hours (meta_1d.fulldayPrice + 1m prepost bars)
        ext_data = None
        has_prepost = bool(meta_1d.get("hasPrePostMarketData", False)) or bool(info.get("preMarketPrice") or info.get("postMarketPrice"))
        if not is_reg_open and has_prepost:
            try:
                fullday_raw = meta_1d.get("fulldayPrice")
                raw_ext = None
                session_lbl = None

                if is_pre:
                    session_lbl = "PRE"
                    # Yahoo keeps hist_1d candles on yesterday's session until 09:30 ET, while updating meta_1d['fulldayPrice'] live in Pre-Market
                    if not hist_1d.empty and pre_info.get("start"):
                        pre_bars = hist_1d[hist_1d.index >= pre_info["start"]]["Close"].dropna()
                        if not pre_bars.empty and float(pre_bars.iloc[-1]) > 0:
                            raw_ext = float(pre_bars.iloc[-1])
                    if raw_ext is None and fullday_raw and float(fullday_raw) > 0:
                        raw_ext = float(fullday_raw)
                    if raw_ext is None and info.get("preMarketPrice") and float(info["preMarketPrice"]) > 0:
                        raw_ext = float(info["preMarketPrice"])
                else:
                    session_lbl = "POST"
                    # Active Post-Market (16:00-20:00 ET) or Overnight/Weekend After-Hours close recap
                    if is_post and fullday_raw and float(fullday_raw) > 0:
                        raw_ext = float(fullday_raw)
                    if raw_ext is None and not hist_1d.empty:
                        if post_info.get("start") and now_utc >= post_info.get("start"):
                            post_bars = hist_1d[hist_1d.index >= post_info["start"]]["Close"].dropna()
                            if not post_bars.empty and float(post_bars.iloc[-1]) > 0:
                                raw_ext = float(post_bars.iloc[-1])
                        elif reg_t is not None:
                            after_reg_bars = hist_1d[hist_1d.index > (pd.Timestamp(reg_t) + pd.Timedelta(minutes=1))]["Close"].dropna()
                            if not after_reg_bars.empty and float(after_reg_bars.iloc[-1]) > 0:
                                raw_ext = float(after_reg_bars.iloc[-1])
                    if raw_ext is None and fullday_raw and float(fullday_raw) > 0:
                        raw_ext = float(fullday_raw)
                    if raw_ext is None and info.get("postMarketPrice") and float(info["postMarketPrice"]) > 0:
                        raw_ext = float(info["postMarketPrice"])

                if raw_ext is not None and session_lbl and abs(raw_ext - current_price) > 1e-4:
                    # Align unit scale if needed
                    if not (0.2 * current_price <= raw_ext <= 5.0 * current_price):
                        if 0.2 * current_price <= (raw_ext / 100.0) <= 5.0 * current_price:
                            raw_ext = raw_ext / 100.0
                        elif 0.2 * current_price <= (raw_ext * 100.0) <= 5.0 * current_price:
                            raw_ext = raw_ext * 100.0
                    ext_price = raw_ext / 100.0 if is_pence else raw_ext
                    base_reg = current_price / 100.0 if is_pence else current_price
                    ext_pct = ((ext_price - base_reg) / base_reg) * 100.0 if base_reg > 0 else 0.0
                    ext_data = {"session": session_lbl, "price": ext_price, "pct": ext_pct}
            except Exception:
                ext_data = None

        # Convert pence (GBp) to pounds (GBP) ONLY when the feed quotes in pence
        def _scale_pence(val):
            return (val / 100.0) if (is_pence and val is not None) else val

        if is_pence:
            current_price = current_price / 100.0
            p_1d = _scale_pence(p_1d)
            p_1w = _scale_pence(p_1w)
            p_1m = _scale_pence(p_1m)
            p_3m = _scale_pence(p_3m)
            p_6m = _scale_pence(p_6m)
            p_ytd = _scale_pence(p_ytd)
            p_1y = _scale_pence(p_1y)
            p_5y = _scale_pence(p_5y)

        quote_type = meta_1d.get("instrumentType") or info.get("quoteType", "EQUITY") or "EQUITY"
        market_cap = float(info.get("marketCap", 0) or 0)

        daily_volume = float(meta_1d.get("regularMarketVolume") or (hist["Volume"].iloc[-1] if ("Volume" in hist.columns and not pd.isna(hist["Volume"].iloc[-1])) else 0.0) or 0.0)

        dt_1y = last_dt - pd.DateOffset(years=1)
        hist_1y = hist[hist.index >= dt_1y]
        fifty_two_week_high = float(meta_1d.get("fiftyTwoWeekHigh") or (hist_1y["High"].max() if not hist_1y.empty else hist["High"].max()))
        fifty_two_week_low = float(meta_1d.get("fiftyTwoWeekLow") or (hist_1y["Low"].min() if not hist_1y.empty else hist["Low"].min()))

        day_low = float(meta_1d.get("regularMarketDayLow") or (hist["Low"].iloc[-1] if ("Low" in hist.columns and not pd.isna(hist["Low"].iloc[-1])) else (current_price * 100.0 if is_pence else current_price)))
        day_high = float(meta_1d.get("regularMarketDayHigh") or (hist["High"].iloc[-1] if ("High" in hist.columns and not pd.isna(hist["High"].iloc[-1])) else (current_price * 100.0 if is_pence else current_price)))

        if is_pence:
            fifty_two_week_high = fifty_two_week_high / 100.0
            fifty_two_week_low = fifty_two_week_low / 100.0
            day_low = day_low / 100.0
            day_high = day_high / 100.0

        distance_from_high = (current_price / fifty_two_week_high) - 1.0 if fifty_two_week_high > 0 else -1.0

        avg_volume = float(info.get("averageVolume") or info.get("averageVolume10days") or (hist["Volume"].tail(30).mean() if "Volume" in hist.columns else 0.0) or 0.0)

        trailing_pe = info.get("trailingPE")
        forward_pe = info.get("forwardPE")
        div_yield = info.get("dividendYield") or info.get("trailingAnnualDividendYield")

        sector_str = info.get("sector")
        if not sector_str:
            sector_str = "ETF / Index Fund" if quote_type == "ETF" else ("Digital Asset" if quote_type == "CRYPTOCURRENCY" else "Equity")
        industry_str = info.get("industry") or info.get("category") or ("Index Basket" if quote_type == "ETF" else "")

        target_mean_price = info.get("targetMeanPrice") or info.get("targetMedianPrice")
        if target_mean_price is not None and is_pence and target_mean_price > 800:
            target_mean_price = target_mean_price / 100.0

        rec_key = info.get("recommendationKey")
        num_analysts = info.get("numberOfAnalystOpinions")

        if ticker.upper() == "SPCX":
            market_cap = 1_940_000_000_000.0
            sector_str = "Aerospace & Defense"
            industry_str = "Commercial Spaceflight & Satellite"

        def calc_return(past_price):
            if past_price is not None and past_price > 0 and not np.isnan(past_price):
                return ((current_price - past_price) / past_price) * 100.0
            return None

        r_1d = calc_return(p_1d)
        r_1w = calc_return(p_1w)
        r_1m = calc_return(p_1m)
        r_3m = calc_return(p_3m)
        r_6m = calc_return(p_6m)
        r_ytd = calc_return(p_ytd)
        r_1y = calc_return(p_1y)
        r_5y = calc_return(p_5y)

        return {
            "name": format_display_name(ticker, info),
            "ticker": ticker.upper(),
            "price": current_price,
            "currency": currency,
            "quote_type": str(quote_type).upper(),
            "listed_since": listed_since,
            "1D": r_1d,
            "1 Day": r_1d,
            "1W": r_1w,
            "1 Week": r_1w,
            "1M": r_1m,
            "1 Month": r_1m,
            "3M": r_3m,
            "3 Months": r_3m,
            "6M": r_6m,
            "6 Months": r_6m,
            "YTD": r_ytd,
            "Year to Date": r_ytd,
            "Year-to-Date": r_ytd,
            "1Y": r_1y,
            "1 Year": r_1y,
            "5Y": r_5y,
            "5 Year": r_5y,
            "5 Years": r_5y,
            "marketCap": market_cap,
            "volume": daily_volume,
            "avg_volume": avg_volume,
            "fifty_two_week_high": fifty_two_week_high,
            "fifty_two_week_low": fifty_two_week_low,
            "day_low": day_low,
            "day_high": day_high,
            "distance_from_high": distance_from_high,
            "trailing_pe": trailing_pe,
            "forward_pe": forward_pe,
            "dividend_yield": div_yield,
            "sector": sector_str,
            "industry": industry_str,
            "target_mean_price": target_mean_price,
            "recommendation_key": rec_key,
            "number_of_analysts": num_analysts,
            "ext": ext_data,
            "is_open": is_reg_open,
        }
    except Exception:
        return None


@st.cache_data(ttl=45, show_spinner=False)
def fetch_ticker_data(ticker: str, need_full_info: bool = False):
    return _fetch_single_ticker_raw(ticker, need_full_info=need_full_info)


@st.cache_data(ttl=45, show_spinner=False)
def fetch_watchlist_batch(tickers_tuple: tuple, refresh_nonce: int = 0) -> list:
    if not tickers_tuple:
        return []
    workers = min(8, max(1, len(tickers_tuple)))
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
        results = list(executor.map(lambda sym: _fetch_single_ticker_raw(sym, need_full_info=False), tickers_tuple))
    return [{"ticker": sym, "data": res} for sym, res in zip(tickers_tuple, results)]


# Helper Formatting Utilities for Asset Modal
def format_market_cap_str(mc, curr="$"):
    if not mc or mc <= 0 or np.isnan(mc):
        return "N/A"
    if mc >= 1e12:
        return f"{curr}{mc / 1e12:.2f}T"
    elif mc >= 1e9:
        return f"{curr}{mc / 1e9:.2f}B"
    elif mc >= 1e6:
        return f"{curr}{mc / 1e6:.2f}M"
    else:
        return f"{curr}{mc:,.0f}"


def format_volume_str(vol):
    if not vol or vol <= 0 or np.isnan(vol):
        return "N/A"
    if vol >= 1e9:
        return f"{vol / 1e9:.2f}B"
    elif vol >= 1e6:
        return f"{vol / 1e6:.2f}M"
    elif vol >= 1e3:
        return f"{vol / 1e3:.1f}K"
    else:
        return f"{vol:,.0f}"


def format_div_yield_str(val):
    if val is None or np.isnan(val) or val <= 0:
        return "N/A"
    if val < 0.05:
        return f"{val * 100:.2f}%"
    return f"{val:.2f}%"


# 6b. Asset Breakdown Modal Dialog (@st.dialog)
@st.dialog("Asset Overview", width="small")
def show_stock_breakdown_dialog(ticker: str):
    data = fetch_ticker_data(ticker, need_full_info=True)
    if not data:
        st.error(f"Unable to retrieve market data for {ticker}.")
        if st.button("✕ Close", key="close_modal_err", use_container_width=True):
            if "stock" in st.query_params:
                del st.query_params["stock"]
            st.rerun()
        return

    curr = data.get("currency", "$")
    price = data.get("price", 0.0)
    name = data.get("name", ticker)
    sector = data.get("sector", "")
    industry = data.get("industry", "")
    sec_ind = f"{sector} • {industry}" if (sector and industry) else (sector or industry)

    # 1D return
    raw_r_1d = data.get("1D")
    r_1d = float(raw_r_1d) if (raw_r_1d is not None and not np.isnan(raw_r_1d)) else 0.0
    sign_1d = "+" if r_1d > 0 else ""
    clr_1d = "#22C55E" if r_1d > 0 else ("#EF4444" if r_1d < 0 else "#94A3B8")

    # Ext session
    ext = data.get("ext")
    ext_html = ""
    if ext:
        sess = ext["session"]
        ep = ext["price"]
        epct = ext["pct"]
        esign = "+" if epct > 0 else ""
        eclr = "#22C55E" if epct > 0 else "#EF4444"
        ext_html = (
            f'<div style="font-size: 0.85rem; color: #94A3B8; margin-top: 3px;">'
            f'<span style="background: #EAB308; color: #000000; font-weight: 800; padding: 2px 6px; border-radius: 4px; font-size: 0.72rem; margin-right: 6px;">{sess}</span>'
            f'<span style="color: #FFFFFF; font-weight: 700;">{curr}{ep:,.2f}</span>'
            f'<span style="color: {eclr}; font-weight: 700; margin-left: 4px;">({esign}{epct:.2f}%)</span>'
            f'</div>'
        )

    # Asset Header Block
    header_block = (
        f'<div style="background: #11141A; border: 1px solid #1E293B; border-radius: 12px; padding: 14px 16px; margin-bottom: 10px;">'
        f'<div class="modal-header-container" style="display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 8px;">'
        f'<div>'
        f'<div style="display: flex; align-items: center; gap: 8px;">'
        f'<span style="font-size: 1.35rem; font-weight: 800; color: #FFFFFF; letter-spacing: -0.3px;">{name}</span>'
        f'<span style="background: #FACC15; color: #000000; font-weight: 800; padding: 2px 7px; border-radius: 4px; font-size: 0.80rem;">{ticker}</span>'
        f'</div>'
        f'<div style="color: #94A3B8; font-size: 0.76rem; font-weight: 600; margin-top: 3px;">{sec_ind}</div>'
        f'</div>'
        f'<div class="modal-header-price" style="text-align: right;">'
        f'<div style="font-size: 1.50rem; font-weight: 800; color: #FFFFFF; letter-spacing: -0.5px;">'
        f'{curr}{price:,.2f}'
        f'<span style="font-size: 0.90rem; font-weight: 700; color: {clr_1d}; margin-left: 6px;">{sign_1d}{r_1d:.2f}%</span>'
        f'</div>'
        f'{ext_html}'
        f'</div>'
        f'</div>'
        f'</div>'
    )
    st.markdown(header_block, unsafe_allow_html=True)

    # 1. 52-Week Range Progress Meter & Day Range
    low_52 = data.get("fifty_two_week_low", price)
    high_52 = data.get("fifty_two_week_high", price)
    day_l = data.get("day_low", price)
    day_h = data.get("day_high", price)
    span_52 = high_52 - low_52
    pct_pos = max(0.0, min(100.0, ((price - low_52) / span_52) * 100.0)) if span_52 > 0 else 50.0

    range_block = (
        f'<div style="background: #11141A; border: 1px solid #1E293B; border-radius: 12px; padding: 12px 14px; margin-bottom: 10px;">'
        f'<div style="display: flex; justify-content: space-between; align-items: center;">'
        f'<span style="font-size: 0.72rem; font-weight: 800; color: #94A3B8; letter-spacing: 0.8px; text-transform: uppercase;">52-Week Price Range</span>'
        f'<span style="font-size: 0.76rem; font-weight: 800; color: #FACC15;">{pct_pos:.0f}% of Range</span>'
        f'</div>'
        f'<div style="position: relative; width: 100%; height: 8px; background: #27272A; border-radius: 4px; margin: 10px 0 8px 0;">'
        f'<div style="position: absolute; left: 0; width: {pct_pos}%; height: 100%; background: linear-gradient(90deg, #EF4444 0%, #EAB308 50%, #22C55E 100%); border-radius: 4px;"></div>'
        f'<div style="position: absolute; left: {pct_pos}%; top: -5px; width: 18px; height: 18px; border-radius: 50%; background: #FFFFFF; border: 3px solid #FACC15; box-shadow: 0 0 8px rgba(250, 204, 21, 0.9); transform: translateX(-50%);"></div>'
        f'</div>'
        f'<div style="display: flex; justify-content: space-between; font-size: 0.74rem; color: #94A3B8; flex-wrap: wrap; gap: 4px;">'
        f'<div><span style="color: #64748B;">52W Low:</span> <strong style="color: #FFFFFF;">{curr}{low_52:,.2f}</strong></div>'
        f'<div><span style="color: #64748B;">Day Range:</span> <strong style="color: #FFFFFF;">{curr}{day_l:,.2f} – {curr}{day_h:,.2f}</strong></div>'
        f'<div><span style="color: #64748B;">52W High:</span> <strong style="color: #FFFFFF;">{curr}{high_52:,.2f}</strong></div>'
        f'</div>'
        f'</div>'
    )
    st.markdown(range_block, unsafe_allow_html=True)

    # 2. Valuation & Key Fundamentals (4 Tiles)
    mc_str = format_market_cap_str(data.get("marketCap"), curr)
    trailing_pe = data.get("trailing_pe")
    pe_str = f"{trailing_pe:.1f}x" if (trailing_pe and trailing_pe > 0 and not np.isnan(trailing_pe)) else "N/A"
    forward_pe = data.get("forward_pe")
    fwd_pe_str = f"{forward_pe:.1f}x" if (forward_pe and forward_pe > 0 and not np.isnan(forward_pe)) else "N/A"
    div_yield = data.get("dividend_yield")
    div_str = format_div_yield_str(div_yield)

    val_block = (
        f'<div style="background: #11141A; border: 1px solid #1E293B; border-radius: 12px; padding: 12px 14px; margin-bottom: 10px;">'
        f'<div style="font-size: 0.72rem; font-weight: 800; color: #94A3B8; letter-spacing: 0.8px; text-transform: uppercase; margin-bottom: 8px;">Valuation & Key Fundamentals</div>'
        f'<div class="modal-fundamentals-grid">'
        f'<div style="background: #181D26; padding: 8px 6px; border-radius: 8px; text-align: center; border: 1px solid #232B38;">'
        f'<div style="font-size: 0.66rem; color: #888888; font-weight: 700; text-transform: uppercase;">Market Cap</div>'
        f'<div style="font-size: 0.95rem; font-weight: 800; color: #FFFFFF; margin-top: 2px;">{mc_str}</div>'
        f'</div>'
        f'<div style="background: #181D26; padding: 8px 6px; border-radius: 8px; text-align: center; border: 1px solid #232B38;">'
        f'<div style="font-size: 0.66rem; color: #888888; font-weight: 700; text-transform: uppercase;">Trailing P/E</div>'
        f'<div style="font-size: 0.95rem; font-weight: 800; color: #FFFFFF; margin-top: 2px;">{pe_str}</div>'
        f'</div>'
        f'<div style="background: #181D26; padding: 8px 6px; border-radius: 8px; text-align: center; border: 1px solid #232B38;">'
        f'<div style="font-size: 0.66rem; color: #888888; font-weight: 700; text-transform: uppercase;">Forward P/E</div>'
        f'<div style="font-size: 0.95rem; font-weight: 800; color: #FFFFFF; margin-top: 2px;">{fwd_pe_str}</div>'
        f'</div>'
        f'<div style="background: #181D26; padding: 8px 6px; border-radius: 8px; text-align: center; border: 1px solid #232B38;">'
        f'<div style="font-size: 0.66rem; color: #888888; font-weight: 700; text-transform: uppercase;">Div Yield</div>'
        f'<div style="font-size: 0.95rem; font-weight: 800; color: #FFFFFF; margin-top: 2px;">{div_str}</div>'
        f'</div>'
        f'</div>'
        f'</div>'
    )
    st.markdown(val_block, unsafe_allow_html=True)

    # 3. Multi-Timeframe Return Scorecard (8 Tiles)
    tf_keys = [
        ("1D", "1 Day"),
        ("1W", "1 Week"),
        ("1M", "1 Month"),
        ("3M", "3 Months"),
        ("6M", "6 Months"),
        ("YTD", "Year to Date"),
        ("1Y", "1 Year"),
        ("5Y", "5 Year"),
    ]
    tf_tiles_html = []
    for short_lbl, full_key in tf_keys:
        val = data.get(full_key)
        if val is None or np.isnan(val):
            val_bg = "#222222"
            val_str = "N/A"
        else:
            val_bg = get_heat_color(val)
            v_sign = "+" if val > 0 else ""
            val_str = f"{v_sign}{val:.2f}%"
        tf_tiles_html.append(
            f'<div style="background-color: {val_bg}; padding: 7px 3px; border-radius: 6px; text-align: center; border: 1px solid rgba(255,255,255,0.08); box-shadow: inset 1px 1px 1px rgba(255,255,255,0.15), 0 3px 6px rgba(0,0,0,0.5);">'
            f'<div style="font-size: 0.65rem; font-weight: 800; color: #E2E8F0; letter-spacing: 0.5px;">{short_lbl}</div>'
            f'<div style="font-size: 0.85rem; font-weight: 800; color: #FFFFFF; margin-top: 2px;">{val_str}</div>'
            f'</div>'
        )
    scorecard_grid = "".join(tf_tiles_html)

    scorecard_block = (
        f'<div style="background: #11141A; border: 1px solid #1E293B; border-radius: 12px; padding: 12px 14px; margin-bottom: 10px;">'
        f'<div style="font-size: 0.72rem; font-weight: 800; color: #94A3B8; letter-spacing: 0.8px; text-transform: uppercase; margin-bottom: 8px;">Multi-Timeframe Return Scorecard</div>'
        f'<div class="modal-scorecard-grid">'
        f'{scorecard_grid}'
        f'</div>'
        f'</div>'
    )
    st.markdown(scorecard_block, unsafe_allow_html=True)

    # 4. Trading Volume & Activity
    d_vol = data.get("volume", 0.0)
    avg_vol = data.get("avg_volume", 0.0)
    d_vol_str = format_volume_str(d_vol)
    avg_vol_str = format_volume_str(avg_vol)
    rvol = (d_vol / avg_vol) if (avg_vol > 0 and d_vol > 0) else 1.0
    if rvol >= 1.25:
        rvol_badge = f'<span style="background: #15803D; color: #FFFFFF; font-weight: 800; padding: 2px 7px; border-radius: 4px; font-size: 0.70rem;">⚡ Elevated ({rvol:.2f}x)</span>'
    elif rvol <= 0.75 and rvol > 0:
        rvol_badge = f'<span style="background: #374151; color: #D1D5DB; font-weight: 800; padding: 2px 7px; border-radius: 4px; font-size: 0.70rem;">💤 Light ({rvol:.2f}x)</span>'
    else:
        rvol_badge = f'<span style="background: #1F2937; color: #9CA3AF; font-weight: 700; padding: 2px 7px; border-radius: 4px; font-size: 0.70rem;">Normal ({rvol:.2f}x)</span>'

    # 5. Wall Street / Analyst Consensus
    rec_key = data.get("recommendation_key")
    target_price = data.get("target_mean_price")
    num_analysts = data.get("number_of_analysts")
    quote_type = data.get("quote_type", "EQUITY")

    if target_price and target_price > 0 and price > 0:
        implied_upside = ((target_price - price) / price) * 100.0
        up_sign = "+" if implied_upside > 0 else ""
        up_clr = "#22C55E" if implied_upside > 0 else "#EF4444"
        up_str = f'<span style="color: {up_clr}; font-weight: 800;">{up_sign}{implied_upside:.1f}%</span>'
        target_display = f"{curr}{target_price:,.2f} ({up_str} Implied)"
    else:
        target_display = "N/A"

    if rec_key:
        rec_clean = str(rec_key).replace("_", " ").upper()
        if "BUY" in rec_clean:
            rec_pill = f'<span style="background: #15803D; color: #FFFFFF; font-weight: 800; padding: 2px 8px; border-radius: 4px; font-size: 0.72rem;">{rec_clean}</span>'
        elif "HOLD" in rec_clean:
            rec_pill = f'<span style="background: #854D0E; color: #FEF08A; font-weight: 800; padding: 2px 8px; border-radius: 4px; font-size: 0.72rem;">{rec_clean}</span>'
        else:
            rec_pill = f'<span style="background: #991B1B; color: #FFFFFF; font-weight: 800; padding: 2px 8px; border-radius: 4px; font-size: 0.72rem;">{rec_clean}</span>'
    else:
        rec_pill = '<span style="color: #64748B; font-weight: 600; font-size: 0.72rem;">N/A</span>'

    coverage_str = f"Based on {num_analysts} Wall Street analysts" if (num_analysts and num_analysts > 0) else ""

    # Combine 4 & 5 into an intuitive lower block
    lower_block = (
        f'<div class="modal-lower-grid">'
        f'<div style="background: #11141A; border: 1px solid #1E293B; border-radius: 12px; padding: 12px 14px;">'
        f'<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">'
        f'<span style="font-size: 0.70rem; font-weight: 800; color: #94A3B8; letter-spacing: 0.8px; text-transform: uppercase;">Volume & Liquidity</span>'
        f'{rvol_badge}'
        f'</div>'
        f'<div style="display: flex; justify-content: space-between; margin-top: 6px; font-size: 0.78rem;">'
        f'<div><span style="color: #64748B;">Today:</span> <strong style="color: #FFFFFF;">{d_vol_str}</strong></div>'
        f'<div><span style="color: #64748B;">3M Avg:</span> <strong style="color: #FFFFFF;">{avg_vol_str}</strong></div>'
        f'</div>'
        f'</div>'
        f'<div style="background: #11141A; border: 1px solid #1E293B; border-radius: 12px; padding: 12px 14px;">'
        f'<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">'
        f'<span style="font-size: 0.70rem; font-weight: 800; color: #94A3B8; letter-spacing: 0.8px; text-transform: uppercase;">Analyst Consensus</span>'
        f'{rec_pill}'
        f'</div>'
        f'<div style="font-size: 0.78rem; margin-top: 6px;">'
        f'<span style="color: #64748B;">12M Target:</span> <strong style="color: #FFFFFF;">{target_display}</strong>'
        f'</div>'
        f'<div style="color: #64748B; font-size: 0.66rem; margin-top: 3px;">{coverage_str if coverage_str else ("Broad Index Basket" if quote_type == "ETF" else "Private Asset" if ticker == "SPCX" else "")}</div>'
        f'</div>'
        f'</div>'
    )
    st.markdown(lower_block, unsafe_allow_html=True)

    if st.button("✕ Close Asset Breakdown", use_container_width=True, key="close_stock_modal_btn"):
        if "stock" in st.query_params:
            del st.query_params["stock"]
        st.rerun()


# Trigger Asset Breakdown Modal if a stock card was clicked
clicked_stock = st.query_params.get("stock")
if clicked_stock:
    del st.query_params["stock"]
    show_stock_breakdown_dialog(clicked_stock)


# 7. Header (UK English: REAL-TIME MULTI-ASSET TRACKER)
st.markdown(
    """
    <div style="text-align: center; margin-bottom: 16px;">
        <h1 class="main-title"><span class="title-line-1">The Investing Dean</span><span class="title-line-2">Heat Map</span></h1>
        <p class="main-subtitle"><span class="sub-line-1">REAL-TIME MULTI-ASSET</span><span class="sub-line-2">TRACKER</span></p>
    </div>
    """,
    unsafe_allow_html=True,
)

# 8. Institutional Collapsible Watchlist Manager
with st.expander("Customise Watchlist", expanded=False):
    col_input, col_btn = st.columns([4, 1])
    with col_input:
        new_ticker = st.text_input(
            "Search & Add Assets",
            placeholder="Search company or fund name (e.g. Rolls Royce, Vanguard All World, Microsoft, Apple, NVDA)...",
            label_visibility="collapsed",
            key="asset_search_input",
        )
    with col_btn:
        if st.button("Add Ticker", use_container_width=True):
            if new_ticker.strip():
                formatted_ticker = new_ticker.strip().upper()
                if formatted_ticker in ["VWRP", "VWRL", "VUAG", "VHVG", "SMGB", "XNAQ", "EQQQ", "VUSA", "IITU"]:
                    formatted_ticker = f"{formatted_ticker}.L"
                if formatted_ticker not in st.session_state.available_options:
                    st.session_state.available_options.append(formatted_ticker)
                if formatted_ticker not in st.session_state.active_tickers:
                    st.session_state.active_tickers.append(formatted_ticker)
                save_user_watchlist(st.session_state.current_profile, st.session_state.active_tickers)
                st.rerun()

    # Dynamic Search Suggestions for Beginners
    search_query = new_ticker.strip()
    if len(search_query) >= 2:
        suggestions = search_tickers(search_query)
        if suggestions:
            st.markdown(
                '<div style="font-size: 0.74rem; font-weight: 800; color: #FACC15; letter-spacing: 1px; margin: 10px 0 6px 0;">SEARCH SUGGESTIONS (CLICK TO ADD)</div>',
                unsafe_allow_html=True,
            )
            for idx, item in enumerate(suggestions[:5]):
                sym = item["symbol"]
                name = item["name"]
                qtype = item["type"]
                exch = item["exchange"]
                is_active = sym in st.session_state.active_tickers

                c_info, c_action = st.columns([4.2, 0.8])
                with c_info:
                    st.markdown(
                        f"""
                        <div style="background: #141416; border: 1px solid #27272A; border-radius: 6px; padding: 7px 12px; margin-bottom: 4px; display: flex; align-items: center; justify-content: space-between;">
                            <div style="display: flex; align-items: center; gap: 10px; overflow: hidden;">
                                <span style="font-weight: 800; color: #FACC15; font-size: 0.88rem; white-space: nowrap;">{sym}</span>
                                <span style="color: #FFFFFF; font-size: 0.82rem; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">{name}</span>
                            </div>
                            <div style="font-size: 0.70rem; color: #888888; background: #1F1F24; padding: 2px 7px; border-radius: 4px; white-space: nowrap; margin-left: 8px;">{exch} • {qtype}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                with c_action:
                    btn_label = "✓ Added" if is_active else "+ Add"
                    if st.button(
                        btn_label,
                        key=f"btn_add_sugg_{idx}_{sym}",
                        use_container_width=True,
                        disabled=is_active,
                    ):
                        if sym not in st.session_state.available_options:
                            st.session_state.available_options.append(sym)
                        if sym not in st.session_state.active_tickers:
                            st.session_state.active_tickers.append(sym)
                        save_user_watchlist(st.session_state.current_profile, st.session_state.active_tickers)
                        st.rerun()

    st.markdown(
        '<div style="font-size: 0.74rem; font-weight: 800; color: #A1A1AA; letter-spacing: 1px; margin: 14px 0 6px 0;">ACTIVE WATCHLIST ASSETS</div>',
        unsafe_allow_html=True,
    )
    selected = st.multiselect(
        "Active Watchlist Assets",
        options=st.session_state.active_tickers,
        default=st.session_state.active_tickers,
        format_func=format_watchlist_chip,
        label_visibility="collapsed",
    )
    if selected != st.session_state.active_tickers:
        st.session_state.active_tickers = selected
        save_user_watchlist(st.session_state.current_profile, selected)
        st.rerun()

    st.markdown(
        '<div style="font-size: 0.73rem; color: #71717A; margin-top: 6px;">Note: London Stock Exchange tickers (<code>.L</code>) automatically detect pence (GBp) vs pounds (GBP) and format with £.</div>',
        unsafe_allow_html=True,
    )

# 9. Timeframe Switcher (Symmetrically Centered: 4 per row on mobile, full word labels)
timeframe = st.radio(
    "Select Timeframe",
    options=["1 Day", "1 Week", "1 Month", "3 Months", "6 Months", "Year to Date", "1 Year", "5 Year"],
    horizontal=True,
    label_visibility="collapsed",
)

# 10. Asset Categorisation Definitions
KNOWN_ETFS = {"QQQ", "SPY", "SMH", "SOXX", "SMGB.L", "XNAQ.L", "VUAG.L", "VHVG.L", "EQQQ.L", "VUSA.L", "IITU.L", "VWRP.L", "VWRL.L"}
KNOWN_CRYPTO = {"BTC-USD", "ETH-USD", "SOL-USD"}

def get_ticker_category(ticker, data):
    t_up = ticker.upper()
    qt = data.get("quote_type", "EQUITY") if data else "EQUITY"
    if qt in ["ETF", "MUTUALFUND"] or t_up in KNOWN_ETFS:
        return "ETFS_FUNDS"
    elif qt == "CRYPTOCURRENCY" or t_up in KNOWN_CRYPTO or t_up.endswith("-USD"):
        return "CRYPTO"
    else:
        return "EQUITIES"

# 11. Asynchronous Fragment Rendering for Dynamic Heat Map Grid
def _trigger_live_refresh():
    fetch_ticker_data.clear()
    fetch_watchlist_batch.clear()
    st.session_state["refresh_nonce"] = st.session_state.get("refresh_nonce", 0) + 1
    st.session_state["just_refreshed_data"] = True


def _render_heatmap_grid_core(
    timeframe: str,
    card_font: str,
    active_tickers: list,
):
    if "refresh_nonce" not in st.session_state:
        st.session_state["refresh_nonce"] = 0

    # Action Bar inside Fragment: Clean 5-column layout with vertical alignment
    frag_c1, frag_c2, frag_c3, frag_c4, frag_c5 = st.columns([1.45, 1.35, 1.0, 0.95, 1.4], vertical_alignment="center")

    with frag_c1:
        if st.button(
            "🔄 Refresh Market Data",
            use_container_width=True,
            key="frag_refresh_btn",
        ):
            _trigger_live_refresh()
            st.rerun()

    just_refreshed = st.session_state.get("just_refreshed_data", False)
    if just_refreshed:
        st.session_state["just_refreshed_data"] = False

    with frag_c2:
        now_str = datetime.datetime.now().strftime("%b %d, %I:%M:%S %p")
        refreshed_pill = (
            '<span style="background: rgba(34,197,94,0.18); color: #4ADE80; border: 1px solid rgba(34,197,94,0.45); font-weight: 700; font-size: 0.68rem; padding: 1px 6px; border-radius: 4px;">✓ Live</span>'
            if just_refreshed
            else '<span style="color: #64748B; font-size: 0.68rem; margin-left: 2px;">(Auto 2m)</span>'
        )
        st.markdown(
            f"""
            <div style="display: flex; align-items: center; justify-content: center; height: 38px; gap: 6px; font-size: 0.78rem; color: #FFFFFF; white-space: nowrap;">
                <span style="background: #FACC15; color: #000000; font-weight: 800; padding: 2px 6px; border-radius: 4px;">SNAPSHOT</span>
                <span>{now_str}</span>
                {refreshed_pill}
            </div>
            """,
            unsafe_allow_html=True,
        )

    with frag_c3:
        show_ext = st.toggle(
            "Extended Hours",
            value=True,
            help="Toggle pre-market and post-market (after-hours) pricing on tiles",
            key="frag_toggle_ext",
        )

    with frag_c4:
        size_by_gain = st.toggle(
            "Size by Gain",
            value=False,
            help="Order and scale tile sizes by gain for the selected timeframe (bigger gains = larger tiles)",
            key="frag_toggle_size_by_gain",
        )

    with frag_c5:
        sort_by = st.selectbox(
            "Sort By",
            options=[
                "Alphabetical (A-Z)",
                "Biggest Gain",
                "Biggest Dip",
                "Biggest Market Cap",
                "Highest Daily Volume",
                "Closest to 52-Week High",
            ],
            index=0,
            label_visibility="collapsed",
            key="frag_sort_by",
            help="Sort heat map tiles dynamically",
        )

    if just_refreshed:
        st.toast("Live market data refreshed!", icon="✅")

    # Parallel Pre-fetch (~2 seconds across all 23+ assets)
    with st.spinner("Refreshing live market quotes..."):
        fetched_items = fetch_watchlist_batch(
            tuple(active_tickers),
            refresh_nonce=st.session_state.get("refresh_nonce", 0),
        )

    def get_sort_pct(x):
        d = x.get("data")
        if not d:
            return None
        # When Extended Hours is toggled ON and viewing 1 Day, rank by active Pre/Post market return
        if show_ext and timeframe in ["1 Day", "1D"] and d.get("ext"):
            ext_p = d["ext"].get("pct")
            if ext_p is not None and not np.isnan(ext_p):
                return float(ext_p)
        val = d.get(timeframe)
        if val is not None and not np.isnan(val):
            return float(val)
        return None

    effective_sort = "Biggest Gain" if (size_by_gain and sort_by == "Alphabetical (A-Z)") else sort_by

    if effective_sort == "Alphabetical (A-Z)":
        sorted_items = sorted(
            fetched_items,
            key=lambda x: (1 if x["data"] is None else 0, x["ticker"].upper()),
        )
    elif effective_sort == "Biggest Gain":
        sorted_items = sorted(
            fetched_items,
            key=lambda x: (
                1 if get_sort_pct(x) is not None else 0,
                get_sort_pct(x) if get_sort_pct(x) is not None else float("-inf"),
            ),
            reverse=True,
        )
    elif effective_sort == "Biggest Dip":
        sorted_items = sorted(
            fetched_items,
            key=lambda x: (
                0 if get_sort_pct(x) is not None else 1,
                get_sort_pct(x) if get_sort_pct(x) is not None else float("inf"),
            ),
        )
    elif effective_sort == "Biggest Market Cap":
        sorted_items = sorted(
            fetched_items,
            key=lambda x: (
                1 if (x["data"] and x["data"].get("marketCap", 0) > 0) else 0,
                x["data"].get("marketCap", 0) if x["data"] else 0,
            ),
            reverse=True,
        )
    elif effective_sort == "Highest Daily Volume":
        sorted_items = sorted(
            fetched_items,
            key=lambda x: (
                1 if (x["data"] and x["data"].get("volume", 0) > 0) else 0,
                x["data"].get("volume", 0) if x["data"] else 0,
            ),
            reverse=True,
        )
    elif effective_sort == "Closest to 52-Week High":
        sorted_items = sorted(
            fetched_items,
            key=lambda x: (
                1 if (x["data"] and x["data"].get("distance_from_high") is not None and not np.isnan(x["data"].get("distance_from_high"))) else 0,
                x["data"].get("distance_from_high", float("-inf")) if x["data"] else float("-inf"),
            ),
            reverse=True,
        )
    else:
        sorted_items = fetched_items

    # Pre-compute min/max percentages for proportional tile sizing when Size by Gain is enabled
    valid_pcts = []
    if size_by_gain:
        for _it in sorted_items:
            _d = _it.get("data")
            _p = _d.get(timeframe) if _d else None
            if _p is not None and not np.isnan(_p):
                valid_pcts.append(float(_p))
    max_pos_pct = max([p for p in valid_pcts if p > 0], default=0.0)
    min_neg_pct = min([p for p in valid_pcts if p <= 0], default=0.0)

    sections = {
        "EQUITIES": {"title": "Equities & Stocks", "cards": []},
        "ETFS_FUNDS": {"title": "ETFs & Index Funds", "cards": []},
        "CRYPTO": {"title": "Digital Assets & Crypto", "cards": []},
    }

    for item in sorted_items:
        ticker = item["ticker"]
        data = item["data"]
        if data:
            pct_val = data.get(timeframe)
            price_val = data.get("price")
            curr_symbol = data.get("currency", "$")

            if pct_val is None or np.isnan(pct_val):
                bg_color = "#222222"
                formatted_pct = "N/A"
                listed_since_str = data.get("listed_since")
                listed_note = f'<div style="font-size: 0.62rem; color: #94A3B8; font-weight: 600; margin-top: 2px;">Listed {listed_since_str}</div>' if listed_since_str else ""
            else:
                bg_color = get_heat_color(pct_val)
                prefix = "+" if pct_val > 0 else ""
                formatted_pct = f"{prefix}{pct_val:.2f}%"
                listed_note = ""

            if price_val is None or np.isnan(price_val):
                formatted_price = "Unavailable"
            else:
                formatted_price = f"{curr_symbol}{price_val:,.2f}"

            # High-Grade Pre-market, Post-market, or Live Regular Market Badge (Zero Emojis)
            ext_markup = ""
            ext_info = data.get("ext")
            is_open = data.get("is_open", False)

            if show_ext and ext_info:
                session_label = ext_info["session"]  # "PRE" or "POST"
                badge_class = "ext-pre" if session_label == "PRE" else "ext-post"
                ext_p = ext_info["price"]
                ext_pct = ext_info["pct"]
                ext_sign = "+" if ext_pct > 0 else ""
                pct_class = "positive" if ext_pct > 0 else "negative" if ext_pct < 0 else "neutral"

                ext_markup = (
                    f'<div class="card-ext">'
                    f'<span class="ext-tag {badge_class}"><span class="ext-dot"></span>{session_label}</span>'
                    f'<div class="ext-metrics">'
                    f'<span class="ext-price">{curr_symbol}{ext_p:,.2f}</span>'
                    f'<span class="ext-pct {pct_class}">{ext_sign}{ext_pct:.2f}%</span>'
                    f'</div>'
                    f'</div>'
                )
            elif is_open:
                ext_markup = (
                    f'<div class="card-ext">'
                    f'<span class="ext-tag ext-live"><span class="ext-dot"></span>LIVE</span>'
                    f'</div>'
                )
        else:
            bg_color = "#222222"
            formatted_pct = "N/A"
            formatted_price = "Unavailable"
            ext_markup = ""
            listed_note = ""

        asset_name = data.get("name") if data else KNOWN_ASSET_NAMES.get(ticker.upper(), ticker)

        card_cls = "heatmap-card sized-card" if size_by_gain else "heatmap-card"
        size_vars = ""
        if size_by_gain:
            p_num = data.get(timeframe) if data else None
            if p_num is None or np.isnan(p_num):
                norm = 0.0
            elif p_num > 0 and max_pos_pct > 0:
                # Nonlinear curve gives dramatic visual separation between 180%+ leaders and 20-35% gainers
                ratio = float(p_num) / max_pos_pct
                norm = 0.14 + 0.86 * (ratio ** 0.85)
            elif p_num <= 0 and min_neg_pct < 0:
                # Underwater assets stay compact at the bottom of the scale
                norm = 0.10 * (1.0 - (float(p_num) / min_neg_pct))
            else:
                norm = 0.10
            norm = max(0.0, min(1.0, norm))

            card_basis = int(118 + (norm ** 1.25) * 340)    # 118px (underwater) -> 458px (top leader)
            card_basis_tab = int(110 + (norm ** 1.2) * 260) # 110px -> 370px on tablet
            card_grow = round(0.5 + (norm ** 1.2) * 2.8, 2) # 0.50 -> 3.30
            card_max_w = int(card_basis * 1.35)             # Prevents small cards from over-stretching
            card_min_h = int(106 + (norm ** 1.15) * 124)    # 106px -> 230px
            font_scale = round(0.86 + norm * 0.54, 2)       # 0.86 -> 1.40
            if p_num is not None and not np.isnan(p_num) and p_num > 0:
                if norm >= 0.72:
                    mobile_span = 6
                elif norm >= 0.36:
                    mobile_span = 3
                else:
                    mobile_span = 2
            else:
                mobile_span = 2
            mobile_min_h = int(104 + norm * 66)             # 104px -> 170px
            size_vars = (
                f"--card-basis: {card_basis}px; "
                f"--card-basis-tablet: {card_basis_tab}px; "
                f"--card-grow: {card_grow}; "
                f"--card-max-w: {card_max_w}px; "
                f"--card-min-h: {card_min_h}px; "
                f"--card-font-scale: {font_scale}; "
                f"--mobile-span: {mobile_span}; "
                f"--mobile-min-h: {mobile_min_h}px; "
            )

        card_html = (
            f'<a href="?stock={ticker}" target="_self" class="{card_cls}" style="{size_vars}background-color: {bg_color}; text-decoration: none;">'
            f'<div class="card-ticker">{ticker}</div>'
            f'<div class="card-name" title="{asset_name}">{asset_name}</div>'
            f'<div class="card-pct">{formatted_pct}</div>'
            f'<div class="card-price">{formatted_price}</div>'
            f'{listed_note}'
            f'{ext_markup}'
            f'</a>'
        )

        cat = get_ticker_category(ticker, data)
        sections[cat]["cards"].append(card_html)

    section_blocks = []
    for cat_key, section_data in sections.items():
        cards = section_data["cards"]
        if cards:
            sec_title = section_data["title"]
            count = len(cards)
            count_label = "Asset" if count == 1 else "Assets"
            sec_header = (
                f'<div class="section-header">'
                f'<span class="section-title">{sec_title}</span>'
                f'<span class="section-badge">{count} {count_label}</span>'
                f'</div>'
            )
            grid_cls = "heatmap-grid sized-grid" if size_by_gain else "heatmap-grid"
            grid_markup = "".join(cards)
            section_blocks.append(
                f'<div class="section-container">{sec_header}<div class="{grid_cls}">{grid_markup}</div></div>'
            )

    all_sections_html = "".join(section_blocks)
    st.markdown(
        f'<div class="heatmap-container">{all_sections_html}</div>',
        unsafe_allow_html=True,
    )

    # Colour Scale Footer (UK English) & Creator Brand Link
    st.markdown(
        f"""
        <div style="text-align: center; margin-top: 14px; margin-bottom: 24px;">
            <div style="display: inline-block; width: 280px; height: 6px; background: linear-gradient(90deg, #991b1b 0%, #222222 50%, #15803d 100%); border-radius: 3px;"></div>
            <div style="display: flex; justify-content: space-between; width: 280px; margin: 4px auto 0 auto; font-size: 0.72rem; color: #888888;">
                <span>≤ -5%</span>
                <span>0%</span>
                <span>≥ +5%</span>
            </div>
            <p style="color: #666666; font-size: 0.75rem; margin-top: 6px; margin-bottom: 24px;">Full red to full green at -5% to +5% for {timeframe}. Grey = not available.</p>
            <div style="display: flex; justify-content: center; align-items: center; margin-top: 8px; margin-bottom: 12px;">
                <a href="https://www.instagram.com/theinvestingdean/" target="_blank" rel="noopener noreferrer" class="instagram-brand-btn" title="Follow @theinvestingdean on Instagram">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                        <rect x="2" y="2" width="20" height="20" rx="5" ry="5"></rect>
                        <path d="M16 11.37A4 4 0 1 1 12.63 8 4 4 0 0 1 16 11.37z"></path>
                        <line x1="17.5" y1="6.5" x2="17.51" y2="6.5"></line>
                    </svg>
                    <span>@theinvestingdean</span>
                </a>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

# 12. Unified Live Fragment Definition (Auto-refreshes every 2 mins on Desktop & Mobile)
@st.fragment(run_every=120)
def render_heatmap_live(timeframe: str, card_font: str, active_tickers: list):
    _render_heatmap_grid_core(timeframe, card_font, active_tickers)


# 13. Render Heatmap Fragment
render_heatmap_live(
    timeframe=timeframe,
    card_font=st.session_state.card_font,
    active_tickers=st.session_state.active_tickers,
)
