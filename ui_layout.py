import streamlit as st

def apply_enterprise_theme():
    light_mode = st.sidebar.toggle("White / Light Background", value=False, key="ui_light_mode")

    if light_mode:
        st.markdown("""
        <style>
            @import url('https://googleapis.com');
            html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

            .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
                background-color: #f8fafc !important;
                color: #0f172a !important;
            }
            .block-container { padding-top: 1.4rem; padding-bottom: 2.5rem; max-width: 1300px; }

            h1, h2, h3, h4, h5, h6, p, span, label, .stMarkdown, .stCaption {
                color: #0f172a;
            }

            /* Inputs & Dropdowns */
            input, textarea, select, div[data-baseweb="select"] > div, div[data-baseweb="input"] > div {
                background-color: #ffffff !important;
                color: #0f172a !important;
                border-color: #94a3b8 !important;
            }
            input::placeholder, textarea::placeholder { color: #64748b !important; opacity: 1 !important; }
            ul[role="listbox"], ul[role="listbox"] li { background-color: #ffffff !important; color: #0f172a !important; }

            /* Vibrant Multi-Color Hero Header (Light Mode) */
            .afos-banner {
                background: linear-gradient(120deg, #dbeafe 0%, #e0e7ff 50%, #d1fae5 100%) !important;
                border: 1px solid #93c5fd !important;
                border-left: 6px solid #2563eb !important;
                padding: 20px 26px; border-radius: 14px; margin-bottom: 22px;
                box-shadow: 0 4px 14px rgba(15, 23, 42, 0.06);
            }
            .afos-banner h1 { margin: 0 !important; font-size: 1.75rem !important; font-weight: 800 !important; color: #1e3a8a !important; }
            .afos-banner p { margin: 5px 0 0 0 !important; color: #334155 !important; font-size: 0.92rem !important; }

            /* 4-Color Semantic KPI Cards (Fixed Selectors for Streamlit Columns) */
            [data-testid="stHorizontalBlock"] > div:nth-child(1) [data-testid="stMetric"] {
                background: linear-gradient(180deg, #dbeafe 0%, #eff6ff 100%) !important;
                border: 1px solid #93c5fd !important; border-top: 5px solid #2563eb !important;
            }
            [data-testid="stHorizontalBlock"] > div:nth-child(2) [data-testid="stMetric"] {
                background: linear-gradient(180deg, #d1fae5 0%, #ecfdf5 100%) !important;
                border: 1px solid #6ee7b7 !important; border-top: 5px solid #059669 !important;
            }
            [data-testid="stHorizontalBlock"] > div:nth-child(3) [data-testid="stMetric"] {
                background: linear-gradient(180deg, #fef3c7 0%, #fffbeb 100%) !important;
                border: 1px solid #fcd34d !important; border-top: 5px solid #d97706 !important;
            }
            [data-testid="stHorizontalBlock"] > div:nth-child(4) [data-testid="stMetric"] {
                background: linear-gradient(180deg, #ffe4e6 0%, #fff1f2 100%) !important;
                border: 1px solid #fda4af !important; border-top: 5px solid #e11d48 !important;
            }
            [data-testid="stMetric"] {
                padding: 18px 20px; border-radius: 12px; box-shadow: 0 3px 12px rgba(0, 0, 0, 0.06);
            }
            [data-testid="stMetricLabel"], [data-testid="stMetricLabel"] p {
                font-size: 0.78rem !important; font-weight: 700 !important; text-transform: uppercase;
                letter-spacing: 0.06em; color: #1e293b !important;
            }
            [data-testid="stMetricValue"], [data-testid="stMetricValue"] div {
                font-size: 1.6rem !important; font-weight: 800 !important; color: #0f172a !important;
            }
            [data-testid="stMetricDelta"], [data-testid="stMetricDelta"] div {
                background-color: #a7f3d0 !important; color: #064e3b !important;
                padding: 2px 8px !important; border-radius: 6px !important; font-weight: 700 !important;
            }

            /* Fix Dark Alert / Info Boxes in Light Mode */
            [data-testid="stNotification"], [data-testid="stAlert"], .stAlert, .stAlert > div {
                background-color: #e0f2fe !important;
                border: 1px solid #7dd3fc !important;
                color: #0c4a6e !important;
                border-radius: 10px !important;
            }
            [data-testid="stNotification"] p, [data-testid="stAlert"] p {
                color: #0c4a6e !important; font-weight: 600 !important;
            }

            /* Rounded Pill Tabs Across ALL Pages */
            div[data-baseweb="tab-list"] { gap: 8px !important; border-bottom: none !important; margin-bottom: 14px !important; }
            div[data-baseweb="tab-highlight"] { display: none !important; }
            button[data-baseweb="tab"] {
                background: #e2e8f0 !important; border: 1px solid #cbd5e1 !important;
                border-radius: 9px !important; padding: 8px 16px !important;
            }
            button[data-baseweb="tab"] p, button[data-baseweb="tab"] span { color: #1e293b !important; font-weight: 600 !important; }
            button[data-baseweb="tab"][aria-selected="true"] {
                background: linear-gradient(90deg, #2563eb 0%, #0ea5e9 100%) !important; border-color: #2563eb !important;
            }
            button[data-baseweb="tab"][aria-selected="true"] p, button[data-baseweb="tab"][aria-selected="true"] span {
                color: #ffffff !important; font-weight: 700 !important;
            }

            /* Light Mode Sidebar & Prominent Tallyon Title */
            section[data-testid="stSidebar"] { background: #ffffff !important; border-right: 1px solid #cbd5e1 !important; }
            .tallyon-sidebar-brand, .afos-sidebar-brand {
                background: linear-gradient(135deg, #2563eb 0%, #4f46e5 55%, #059669 100%) !important;
                padding: 18px 20px; border-radius: 14px; margin-bottom: 16px;
                box-shadow: 0 6px 18px rgba(37, 99, 235, 0.25);
            }
            .tallyon-sidebar-brand h2, .afos-sidebar-brand h2,
.tallyon-sidebar-brand h3, .afos-sidebar-brand h3,
.tallyon-sidebar-brand div:first-child, .afos-sidebar-brand div:first-child {
    margin: 0 0 6px 0 !important; font-size: 2.4rem !important; font-weight: 800 !important;
    color: #ffffff !important; line-height: 1.15 !important; letter-spacing: 0.02em;
}

            .tallyon-sidebar-brand span, .afos-sidebar-brand span {
                font-size: 0.85rem !important; color: #e0f2fe !important; font-weight: 600 !important;
            }

            button[data-testid="stBaseButton-secondary"], button[kind="secondary"] {
                background: #f8fafc !important; border: 1px solid #cbd5e1 !important;
                color: #0f172a !important; font-weight: 600 !important; border-radius: 9px !important;
            }
            button[data-testid="stBaseButton-secondary"] p, button[kind="secondary"] p { color: #0f172a !important; }
            button[data-testid="stBaseButton-primary"], button[kind="primary"] {
                background: linear-gradient(90deg, #2563eb 0%, #0ea5e9 100%) !important;
                color: #ffffff !important; border: none !important; font-weight: 600 !important; border-radius: 9px !important;
            }
            button[data-testid="stBaseButton-primary"] p, button[kind="primary"] p { color: #ffffff !important; }

            #MainMenu {visibility: hidden;}
            footer {visibility: hidden;}
        </style>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <style>
            @import url('https://googleapis.com');
            html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

            .block-container { padding-top: 1.4rem; padding-bottom: 2.5rem; max-width: 1300px; }

            .afos-banner {
                background: linear-gradient(120deg, #0f172a 0%, #1e1b4b 45%, #064e3b 100%);
                border: 1px solid rgba(99, 102, 241, 0.4); border-left: 6px solid #38bdf8;
                padding: 20px 26px; border-radius: 14px; margin-bottom: 22px;
                box-shadow: 0 10px 28px rgba(0, 0, 0, 0.25);
            }
            .afos-banner h1 {
                margin: 0; font-size: 1.75rem; font-weight: 800;
                background: linear-gradient(90deg, #ffffff, #7dd3fc, #6ee7b7, #c4b5fd);
                -webkit-background-clip: text; -webkit-text-fill-color: transparent;
            }
            .afos-banner p { margin: 5px 0 0 0; color: #e2e8f0; font-size: 0.9rem; }

            /* 4-Color Semantic KPI Cards (Fixed Selectors for Dark Mode) */
            [data-testid="stHorizontalBlock"] > div:nth-child(1) [data-testid="stMetric"] {
                background: linear-gradient(180deg, rgba(59, 130, 246, 0.22) 0%, rgba(15, 23, 42, 0.9) 100%);
                border: 1px solid rgba(59, 130, 246, 0.45); border-top: 5px solid #3b82f6;
            }
            [data-testid="stHorizontalBlock"] > div:nth-child(2) [data-testid="stMetric"] {
                background: linear-gradient(180deg, rgba(16, 185, 129, 0.22) 0%, rgba(15, 23, 42, 0.9) 100%);
                border: 1px solid rgba(16, 185, 129, 0.45); border-top: 5px solid #10b981;
            }
            [data-testid="stHorizontalBlock"] > div:nth-child(3) [data-testid="stMetric"] {
                background: linear-gradient(180deg, rgba(245, 158, 11, 0.22) 0%, rgba(15, 23, 42, 0.9) 100%);
                border: 1px solid rgba(245, 158, 11, 0.45); border-top: 5px solid #f59e0b;
            }
            [data-testid="stHorizontalBlock"] > div:nth-child(4) [data-testid="stMetric"] {
                background: linear-gradient(180deg, rgba(244, 63, 94, 0.22) 0%, rgba(15, 23, 42, 0.9) 100%);
                border: 1px solid rgba(244, 63, 94, 0.45); border-top: 5px solid #f43f5e;
            }
            [data-testid="stMetric"] {
                padding: 18px 20px; border-radius: 12px; box-shadow: 0 4px 16px rgba(0, 0, 0, 0.25);
            }
            [data-testid="stMetricLabel"] {
                font-size: 0.78rem !important; font-weight: 600 !important; text-transform: uppercase;
                letter-spacing: 0.06em; color: #f1f5f9 !important;
            }
            [data-testid="stMetricValue"] { font-size: 1.6rem !important; font-weight: 800 !important; color: #ffffff !important; }

            /* Rounded Pill Tabs Across ALL Pages (Dark Mode) */
            div[data-baseweb="tab-list"] { gap: 8px !important; border-bottom: none !important; margin-bottom: 14px !important; }
            div[data-baseweb="tab-highlight"] { display: none !important; }
            button[data-baseweb="tab"] {
                background: rgba(30, 41, 59, 0.75) !important; border: 1px solid rgba(99, 102, 241, 0.35) !important;
                border-radius: 9px !important; padding: 8px 16px !important; color: #cbd5e1 !important;
            }
            button[data-baseweb="tab"][aria-selected="true"] {
                background: linear-gradient(90deg, #4f46e5 0%, #0ea5e9 100%) !important;
                border-color: #38bdf8 !important; color: #ffffff !important; font-weight: 700 !important;
            }

            section[data-testid="stSidebar"] {
                background: linear-gradient(180deg, #070b14 0%, #0f172a 60%, #111827 100%) !important;
                border-right: 1px solid rgba(99, 102, 241, 0.25);
            }
            .tallyon-sidebar-brand, .afos-sidebar-brand {
                background: linear-gradient(135deg, rgba(79, 70, 229, 0.35) 0%, rgba(16, 185, 129, 0.22) 100%);
                border: 1px solid rgba(129, 140, 248, 0.5);
                padding: 18px 20px; border-radius: 14px; margin-bottom: 16px;
            }
           .tallyon-sidebar-brand h2, .afos-sidebar-brand h2,
.tallyon-sidebar-brand h3, .afos-sidebar-brand h3,
.tallyon-sidebar-brand div:first-child, .afos-sidebar-brand div:first-child {
    margin: 0 0 6px 0 !important; font-size: 2.4rem !important; font-weight: 800 !important;
    color: #ffffff !important; line-height: 1.15 !important; letter-spacing: 0.02em;
}

            .tallyon-sidebar-brand span, .afos-sidebar-brand span { font-size: 0.85rem; color: #e2e8f0; }

            section[data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"],
            section[data-testid="stSidebar"] button[kind="secondary"] {
                background: rgba(30, 41, 59, 0.65) !important; border: 1px solid rgba(99, 102, 241, 0.25) !important;
                color: #e2e8f0 !important; font-weight: 500 !important; border-radius: 9px !important;
            }
            button[data-testid="stBaseButton-primary"], button[kind="primary"] {
                background: linear-gradient(90deg, #4f46e5 0%, #0ea5e9 55%, #10b981 100%) !important;
                border: none !important; color: #ffffff !important; font-weight: 600 !important; border-radius: 9px !important;
            }
            #MainMenu {visibility: hidden;}
            footer {visibility: hidden;}
        </style>
        """, unsafe_allow_html=True)

def render_page_header(title, subtitle):
    st.markdown(f"""
    <div class="afos-banner">
        <h1>{title}</h1>
        <p>{subtitle}</p>
    </div>
    """, unsafe_allow_html=True)

def render_sidebar_nav(allowed_pages):
    if "active_page" not in st.session_state or st.session_state.active_page not in allowed_pages:
        st.session_state.active_page = allowed_pages[0]
    for p_name in allowed_pages:
        btn_type = "primary" if st.session_state.active_page == p_name else "secondary"
        if st.button(p_name, key=f"nav_{p_name}", type=btn_type, use_container_width=True):
            st.session_state.active_page = p_name
            st.rerun()
    return st.session_state.active_page

CURRENCIES = {
    "PKR (Rs)": "Rs",
    "USD ($)": "$",
    "AED (Dirham)": "AED",
    "SAR (Riyal)": "SAR",
    "GBP (£)": "£",
    "EUR (€)": "€"
}


def get_currency_symbol():
    choice = st.sidebar.selectbox("Currency", list(CURRENCIES.keys()), key="curr_select")
    st.markdown("""
    <style>
    /* Rounded Pill Tabs Across All Pages */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: rgba(148, 163, 184, 0.14);
        padding: 6px;
        border-radius: 999px;
        border-bottom: none !important;
        flex-wrap: wrap;
    }
    .stTabs [data-baseweb="tab"] {
        height: 36px;
        border-radius: 999px !important;
        padding: 0 18px !important;
        font-weight: 600;
        border: none !important;
    }
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #4f46e5 0%, #10b981 100%) !important;
        color: #ffffff !important;
    }
    .stTabs [data-baseweb="tab-highlight"] {
        display: none !important;
    }

    /* Turn All Primary & Save/Submit Buttons into Brand Gradient */
    .stButton > button[kind="primary"],
    .stFormSubmitButton > button {
        background: linear-gradient(135deg, #4f46e5 0%, #10b981 100%) !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
    
        /* Force Tallyon Sidebar Logo Size */
    section[data-testid="stSidebar"] .stMarkdown div > div:first-child,
    section[data-testid="stSidebar"] .stMarkdown div > p:first-child,
    section[data-testid="stSidebar"] .stMarkdown div > strong:first-child,
    section[data-testid="stSidebar"] .stMarkdown div > h2,
    section[data-testid="stSidebar"] .stMarkdown div > h3 {
        font-size: 2.3rem !important;
        font-weight: 800 !important;
        line-height: 1.15 !important;
        margin-bottom: 6px !important;
    }

        /* === CALM, SPACIOUS FINTECH POLISH === */
    /* 1. Breathing room & cleaner max-width */
    .block-container {
        padding-top: 2.2rem !important;
        padding-bottom: 3.5rem !important;
        padding-left: 2.8rem !important;
        padding-right: 2.8rem !important;
        max-width: 1280px !important;
    }

    /* 2. Soften expanders into calm, airy cards */
    div[data-testid="stExpander"] {
        border: 1px solid rgba(148, 163, 184, 0.16) !important;
        border-radius: 14px !important;
        background-color: rgba(148, 163, 184, 0.04) !important;
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.04) !important;
        margin-bottom: 14px !important;
    }

    /* 3. Refine Metric Cards with subtle borders & softer contrast */
    div[data-testid="stMetric"] {
        border: 1px solid rgba(148, 163, 184, 0.18) !important;
        border-radius: 14px !important;
        padding: 18px 20px !important;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.06) !important;
    }

    /* 4. Softer horizontal dividers */
    hr {
        margin-top: 1.4rem !important;
        margin-bottom: 1.4rem !important;
        border-color: rgba(148, 163, 184, 0.14) !important;
    }

    /* 5. Cleaner, less cramped tables & inputs */
    div[data-testid="stDataFrame"] {
        border: 1px solid rgba(148, 163, 184, 0.16) !important;
        border-radius: 12px !important;
        overflow: hidden !important;
    }

    input, textarea, select, div[data-baseweb="select"] > div {
        border-radius: 10px !important;
    }
    </style>
    """, unsafe_allow_html=True)
    return CURRENCIES[choice]

