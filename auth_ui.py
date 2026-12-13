import streamlit as st
from sqlalchemy import text

def render_login_and_password_portal(engine, hash_pw_fn):
    is_light = st.session_state.get("ui_light_mode", False)

    if is_light:
        hero_bg = "linear-gradient(135deg, #dbeafe 0%, #e0e7ff 50%, #d1fae5 100%)"
        hero_border = "#93c5fd"
        title_color = "#1d4ed8"
        sub_color = "#0f172a"
        desc_color = "#334155"
        card_bg = "#f8fafc"
        card_border = "#cbd5e1"
        card_h4 = "#0f172a"
        card_p = "#475569"
        extra_light_css = """
            button[data-baseweb="tab"] { color: #334155 !important; }
            button[data-baseweb="tab"][aria-selected="true"] { color: #1d4ed8 !important; font-weight: 700 !important; }
            label, .stTextInput label, .stSelectbox label { color: #0f172a !important; font-weight: 600 !important; }
            input { background-color: #ffffff !important; color: #0f172a !important; border: 1px solid #94a3b8 !important; }
        """
    else:
        hero_bg = "linear-gradient(135deg, rgba(79, 70, 229, 0.25) 0%, rgba(14, 165, 233, 0.18) 50%, rgba(16, 185, 129, 0.18) 100%)"
        hero_border = "rgba(99, 102, 241, 0.4)"
        title_color = "#38bdf8"
        sub_color = "#f8fafc"
        desc_color = "#cbd5e1"
        card_bg = "rgba(30, 41, 59, 0.55)"
        card_border = "rgba(99, 102, 241, 0.28)"
        card_h4 = "#f8fafc"
        card_p = "#94a3b8"
        extra_light_css = ""

    st.markdown(f"""
    <style>
        .tallyon-login-hero {{
            background: {hero_bg};
            border: 1px solid {hero_border};
            border-left: 5px solid #2563eb;
            padding: 22px 26px;
            border-radius: 14px;
            margin-bottom: 18px;
            box-shadow: 0 6px 20px rgba(0, 0, 0, 0.08);
        }}
        .tallyon-hero-title {{
            font-size: 3.3rem !important;
            font-weight: 800 !important;
            line-height: 1.15 !important;
            margin: 0 0 8px 0 !important;
            color: {title_color} !important;
        }}
        .tallyon-hero-sub {{
            font-size: 1.05rem;
            font-weight: 700;
            color: {sub_color} !important;
            margin: 0 0 4px 0;
        }}
        .tallyon-hero-desc {{
            font-size: 0.88rem;
            color: {desc_color} !important;
            margin: 0;
        }}
        .tallyon-feature-card {{
            background: {card_bg};
            border: 1px solid {card_border};
            border-left: 4px solid #2563eb;
            padding: 14px 18px;
            border-radius: 10px;
            margin-bottom: 12px;
        }}
        .tallyon-feature-card h4 {{ margin: 0 0 4px 0; font-size: 1rem; color: {card_h4} !important; }}
        .tallyon-feature-card p {{ margin: 0; font-size: 0.86rem; color: {card_p} !important; }}
        {extra_light_css}
    </style>
    """, unsafe_allow_html=True)

    st.write("")
    left_col, spacer, right_col = st.columns([1.2, 0.12, 1.1])

    with left_col:
        st.markdown("""
        <div class="tallyon-login-hero">
            <div class="tallyon-hero-title">Tallyon</div>
            <div class="tallyon-hero-sub">Autonomous AI Accounting &amp; Financial Operating System</div>
            <div class="tallyon-hero-desc">Built for modern businesses, retail stores, clinics, and accounting firms.</div>
        </div>
        <div class="tallyon-feature-card">
            <h4>Automated Double-Entry Bookkeeping</h4>
            <p>Type plain-English transactions or scan receipts-Tallyon updates Journals, Ledgers, Trial Balances, and PDF Statements automatically.</p>
        </div>
        <div class="tallyon-feature-card" style="border-left-color: #10b981;">
            <h4>Connected POS, Inventory &amp; Bank Reconciliation</h4>
            <p>Every sale updates stock, receivables, and cost of goods sold in one click, with side-by-side bank CSV matching.</p>
        </div>
        <div class="tallyon-feature-card" style="border-left-color: #8b5cf6;">
            <h4>Continuous AI Fraud Auditor &amp; CFO Advisor</h4>
            <p>Real-time anomaly detection, Zakat &amp; tax estimation, and an always-on AI financial advisor.</p>
        </div>
        """, unsafe_allow_html=True)

    with right_col:
        with st.container(border=True):
            st.markdown("### Account Access")
            tab_login, tab_reg, tab_pw = st.tabs(["Sign In", "Create Account", "Change Password"])

            with tab_login:
                u_in = st.text_input("Username", key="l_user", placeholder="Enter your username")
                p_in = st.text_input("Password", type="password", key="l_pass", placeholder="Enter your password")
                if st.button("Sign In to Tallyon", use_container_width=True, type="primary"):
                    with engine.connect() as conn:
                        row = conn.execute(
                            text("SELECT role FROM users WHERE username=:u AND password_hash=:p"),
                            {"u": u_in.strip(), "p": hash_pw_fn(p_in)}
                        ).fetchone()
                    if row:
                        st.session_state.logged_in = True
                        st.session_state.username = u_in.strip()
                        st.session_state.role = row[0]
                        st.rerun()
                    else:
                        st.error("Invalid username or password.")

            with tab_reg:
                new_u = st.text_input("Choose Username", key="r_user")
                new_p = st.text_input("Choose Password", type="password", key="r_pass")
                new_role = st.selectbox("Access Role", ["Owner", "Accountant", "Auditor"])
                if st.button("Register Account", use_container_width=True, type="primary") and new_u and new_p:
                    try:
                        with engine.begin() as conn:
                            conn.execute(
                                text("INSERT INTO users (username, password_hash, role) VALUES (:u, :p, :r)"),
                                {"u": new_u.strip(), "p": hash_pw_fn(new_p), "r": new_role}
                            )
                        st.success("Account registered. Switch to Sign In.")
                    except Exception:
                        st.error("Username already exists.")

            with tab_pw:
                cp_user = st.text_input("Username", key="cp_user")
                cp_old = st.text_input("Current Password", type="password", key="cp_old")
                cp_new = st.text_input("New Password", type="password", key="cp_new")
                if st.button("Update Password", use_container_width=True, type="primary") and cp_user and cp_old and cp_new:
                    with engine.begin() as conn:
                        valid = conn.execute(
                            text("SELECT id FROM users WHERE username=:u AND password_hash=:p"),
                            {"u": cp_user.strip(), "p": hash_pw_fn(cp_old)}
                        ).fetchone()
                        if valid:
                            conn.execute(
                                text("UPDATE users SET password_hash=:np WHERE username=:u"),
                                {"np": hash_pw_fn(cp_new), "u": cp_user.strip()}
                            )
                            st.success("Password updated successfully. You can now sign in.")
                        else:
                            st.error("Current username or password is incorrect.")
