"""
theme.py — the look of the app (one design system for every page)
-----------------------------------------------------------------
Colours, cards, page headers and empty states live ONLY here.
To change the design, change this file (and .streamlit/config.toml).

Colour palette
    Primary   indigo   #4F46E5        Text   #0F172A / muted #64748B
    Success   green    #16A34A        Warn   amber #D97706
    Danger    red      #DC2626        Cards  white, border #E2E8F0
"""

from datetime import date
from html import escape

import streamlit as st

import config
from services.llm import is_api_key_set

APP_NAME = "Smart Teacher Assistant"

# Soft background + strong colour for each card "tone"
_TONES = {
    "indigo": ("#EEF2FF", "#4F46E5"),
    "green": ("#DCFCE7", "#16A34A"),
    "red": ("#FEE2E2", "#DC2626"),
    "amber": ("#FEF3C7", "#D97706"),
    "sky": ("#E0F2FE", "#0284C7"),
    "slate": ("#F1F5F9", "#475569"),
}

_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="st-"], .stApp {font-family: 'Inter', 'Segoe UI', system-ui, sans-serif;}
/* keep the Material icon font working */
.material-symbols-rounded, [data-testid="stIconMaterial"],
[data-testid="stAlertDynamicIcon"], [data-testid="stAlertDynamicIcon"] span {font-family: 'Material Symbols Rounded' !important;}

.block-container {padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1240px;}
footer {visibility: hidden;}

/* ---------- Page header (the "top bar" of each page) ---------- */
.page-header {display: flex; align-items: center; justify-content: space-between;
              gap: 16px; flex-wrap: wrap; margin-bottom: 1.4rem;
              padding-bottom: 1rem; border-bottom: 1px solid #E2E8F0;}
.page-header .left {display: flex; align-items: center; gap: 14px;}
.page-header .badge {width: 46px; height: 46px; border-radius: 14px; background: #4F46E5; color: #fff;
                     display: flex; align-items: center; justify-content: center;
                     box-shadow: 0 6px 14px rgba(79, 70, 229, .28);}
.page-header .badge span {font-size: 26px;}
.page-header h1 {margin: 0; padding: 0; font-size: 1.65rem; font-weight: 800; letter-spacing: -.02em; color: #0F172A;}
.page-header p {margin: 2px 0 0 0; color: #64748B; font-size: .95rem;}
.page-header .right {display: flex; gap: 8px; align-items: center; flex-wrap: wrap;}
.pill {display: inline-flex; align-items: center; gap: 6px; padding: 6px 12px; border-radius: 999px;
       font-size: .8rem; font-weight: 600; background: #fff; border: 1px solid #E2E8F0; color: #475569;}
.pill .dot {width: 8px; height: 8px; border-radius: 50%; display: inline-block;}
.pill .dot.on {background: #16A34A;} .pill .dot.off {background: #DC2626;}

/* ---------- Stat cards ---------- */
.stat-card {background: #fff; border: 1px solid #E2E8F0; border-radius: 16px; padding: 18px 20px;
            box-shadow: 0 1px 2px rgba(15, 23, 42, .04); display: flex; gap: 14px; align-items: center;
            transition: box-shadow .15s ease, transform .15s ease; min-height: 108px; box-sizing: border-box;}
.stat-card:hover {box-shadow: 0 8px 20px rgba(15, 23, 42, .08); transform: translateY(-1px);}
.stat-icon {width: 46px; height: 46px; border-radius: 12px; display: flex; align-items: center;
            justify-content: center; flex-shrink: 0;}
.stat-icon span {font-size: 24px;}
.stat-label {font-size: .72rem; font-weight: 600; color: #64748B; text-transform: uppercase; letter-spacing: .04em;}
.stat-value {font-size: 1.7rem; font-weight: 800; color: #0F172A; line-height: 1.15;}
.stat-hint {font-size: .78rem; color: #94A3B8;}

/* ---------- Section titles ---------- */
.section-title {font-size: 1.05rem; font-weight: 700; color: #0F172A; margin: 1.6rem 0 .2rem 0;}
.section-sub {font-size: .88rem; color: #64748B; margin: 0 0 .7rem 0;}

/* ---------- Empty state ---------- */
.empty-state {text-align: center; padding: 38px 20px; background: #fff; border: 1.5px dashed #CBD5E1;
              border-radius: 16px; color: #64748B;}
.empty-state .icon {width: 56px; height: 56px; border-radius: 16px; background: #EEF2FF; color: #4F46E5;
                    display: inline-flex; align-items: center; justify-content: center; margin-bottom: 10px;}
.empty-state .icon span {font-size: 30px;}
.empty-state h4 {margin: 0 0 4px 0; color: #0F172A; font-size: 1.05rem; font-weight: 700;}
.empty-state p {margin: 0; font-size: .92rem;}

/* ---------- Cards made from Streamlit containers, buttons, tabs ---------- */
[data-testid="stVerticalBlockBorderWrapper"] {border-radius: 16px;}
div[data-testid="stForm"] {background: #fff; border: 1px solid #E2E8F0; border-radius: 16px; padding: 1.2rem 1.3rem;
                           box-shadow: 0 1px 2px rgba(15, 23, 42, .04);}
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button, [data-testid="stPageLink"] a {
    border-radius: 10px; font-weight: 600; transition: all .15s ease;}
[data-testid="stPageLink"] a {background: #fff; border: 1px solid #E2E8F0; justify-content: center; padding: .55rem .8rem;}
[data-testid="stPageLink"] a:hover {border-color: #4F46E5; color: #4F46E5; background: #EEF2FF;}
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {
    box-shadow: 0 4px 10px rgba(79, 70, 229, .25);}
.stButton > button:hover, .stDownloadButton > button:hover, .stFormSubmitButton > button:hover {
    transform: translateY(-1px);}
.stTabs [data-baseweb="tab-list"] {gap: 6px; border-bottom: 1px solid #E2E8F0;}
.stTabs [data-baseweb="tab"] {font-weight: 600; padding: 10px 16px; border-radius: 10px 10px 0 0;}
[data-testid="stDataFrame"] {border: 1px solid #E2E8F0; border-radius: 12px; overflow: hidden;}
[data-testid="stChatMessage"] {background: #fff; border: 1px solid #E2E8F0; border-radius: 16px; padding: 14px 16px;
                               box-shadow: 0 1px 2px rgba(15, 23, 42, .04);}
[data-testid="stChatInput"] {border-radius: 14px;}

/* ---------- Sidebar ---------- */
[data-testid="stSidebar"] [data-testid="stSidebarNav"] {padding-top: .4rem;}
[data-testid="stSidebarNavLink"] {border-radius: 10px; font-weight: 500;}
[data-testid="stSidebarNavSeparator"] {opacity: .5;}
.sidebar-status {font-size: .8rem; color: #94A3B8; padding: 4px 2px;}
.sidebar-status b {color: #E2E8F0;}
</style>
"""


def inject_css():
    """Add the shared design. Called once in Home.py (the entry file)."""
    st.markdown(_CSS, unsafe_allow_html=True)


def page_header(icon, title, subtitle=""):
    """Top bar of a page: icon badge + title on the left, date and AI status on the right.
    `icon` is the name of a Material icon, for example "groups"."""
    ai_on = is_api_key_set()
    status = (
        '<span class="pill"><span class="dot on"></span>AI connected</span>'
        if ai_on
        else '<span class="pill"><span class="dot off"></span>AI not connected</span>'
    )
    today = date.today().strftime("%a, %d %b %Y")
    sub = f"<p>{escape(subtitle)}</p>" if subtitle else ""
    st.markdown(
        f"""
        <div class="page-header">
          <div class="left">
            <div class="badge"><span class="material-symbols-rounded">{icon}</span></div>
            <div><h1>{escape(title)}</h1>{sub}</div>
          </div>
          <div class="right">
            <span class="pill"><span class="material-symbols-rounded" style="font-size:16px">calendar_today</span>{today}</span>
            {status}
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def section(title, subtitle=""):
    """A small heading above a group of things."""
    st.markdown(f'<div class="section-title">{escape(title)}</div>', unsafe_allow_html=True)
    if subtitle:
        st.markdown(f'<div class="section-sub">{escape(subtitle)}</div>', unsafe_allow_html=True)


def stat_card(label, value, icon, tone="indigo", hint=""):
    """A number card. `value` is shown as text, so use 'No data' when there is nothing yet."""
    soft, strong = _TONES.get(tone, _TONES["indigo"])
    hint_html = f'<div class="stat-hint">{escape(str(hint))}</div>' if hint else ""
    st.markdown(
        f"""
        <div class="stat-card">
          <div class="stat-icon" style="background:{soft};color:{strong}">
            <span class="material-symbols-rounded">{icon}</span></div>
          <div><div class="stat-label">{escape(str(label))}</div>
               <div class="stat-value">{escape(str(value))}</div>{hint_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def empty_state(icon, title, text):
    """A friendly box shown instead of an empty table."""
    st.markdown(
        f"""
        <div class="empty-state">
          <div class="icon"><span class="material-symbols-rounded">{icon}</span></div>
          <h4>{escape(title)}</h4><p>{escape(text)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def sidebar_footer():
    """Small status block at the bottom of the sidebar."""
    with st.sidebar:
        st.divider()
        model = config.CHAT_MODEL if is_api_key_set() else "not connected"
        st.markdown(
            f'<div class="sidebar-status">AI model<br><b>{escape(model)}</b></div>',
            unsafe_allow_html=True,
        )
