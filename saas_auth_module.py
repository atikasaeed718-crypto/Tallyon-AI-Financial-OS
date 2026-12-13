import streamlit as st
import hashlib
import secrets
import pandas as pd
from sqlalchemy import text
from datetime import date, timedelta

def init_saas_tables(engine):
    with engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS persistent_sessions (
                token TEXT PRIMARY KEY,
                username TEXT,
                role TEXT,
                expires_at TEXT
            )
        """))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS license_keys (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                license_code TEXT UNIQUE,
                plan_name TEXT,
                client_name TEXT,
                days_valid INTEGER,
                is_active INTEGER DEFAULT 1,
                created_at TEXT
            )
        """))

def check_persistent_login(engine):
    """Restores login automatically from URL token on page refresh."""
    init_saas_tables(engine)
    if st.session_state.get("logged_in"):
        return True

    token = st.query_params.get("session")
    if token:
        with engine.connect() as conn:
            row = conn.execute(
                text("SELECT username, role, expires_at FROM persistent_sessions WHERE token = :t"),
                {"t": token}
            ).fetchone()
        if row and str(row[2]) >= str(date.today()):
            st.session_state.logged_in = True
            st.session_state.username = row[0]
            st.session_state.role = row[1]
            return True
    return False

def create_persistent_token(engine, username, role):
    token = secrets.token_urlsafe(24)
    exp = str(date.today() + timedelta(days=30))
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO persistent_sessions (token, username, role, expires_at) VALUES (:t, :u, :r, :e)"),
            {"t": token, "u": username, "r": role, "e": exp}
        )
    st.query_params["session"] = token

def clear_persistent_token(engine):
    token = st.query_params.get("session")
    if token:
        with engine.begin() as conn:
            conn.execute(text("DELETE FROM persistent_sessions WHERE token = :t"), {"t": token})
        del st.query_params["session"]
def render_smart_login_portal(engine, hash_pw):
    init_saas_tables(engine)
    st.markdown("""
    <div style="text-align:center; padding: 24px 0 12px 0;">
        <h1 style="margin-bottom:4px;">Tallyon AI Financial OS</h1>
        <p style="opacity:0.75;">Enterprise Accounting, Voice Ledger, Legal Asset Vault & AI CFO</p>
    </div>
    """, unsafe_allow_html=True)

    col_spacer1, col_box, col_spacer2 = st.columns([1, 1.4, 1])
    with col_box:
        tab_in, tab_up = st.tabs(["Sign In", "Activate New Business (License Key)"])

        with tab_in:
            u_in = st.text_input("Username", key="smart_u")
            p_in = st.text_input("Password", type="password", key="smart_p")
            keep_logged = st.checkbox("Keep me signed in for 30 days (No login hassle on refresh)", value=True)

            c1, c2 = st.columns(2)
            if c1.button("Sign In", type="primary", use_container_width=True):
                with engine.connect() as conn:
                    row = conn.execute(
                        text("SELECT password_hash, role FROM users WHERE username = :u"),
                        {"u": u_in.strip()}
                    ).fetchone()
                if row and row[0] == hash_pw(p_in):
                    st.session_state.logged_in = True
                    st.session_state.username = u_in.strip()
                    st.session_state.role = row[1]
                    if keep_logged:
                        create_persistent_token(engine, u_in.strip(), row[1])
                    st.rerun()
                else:
                    st.error("Invalid username or password.")

            if c2.button("1-Click Instant Demo Login", use_container_width=True):
                st.session_state.logged_in = True
                st.session_state.username = "admin"
                st.session_state.role = "Owner"
                create_persistent_token(engine, "admin", "Owner")
                st.rerun()

        with tab_up:
            st.caption("Have a Tallyon Pro License Key? Activate your business account below (or leave blank for Free Trial).")
            new_u = st.text_input("Choose Username", key="reg_u")
            new_p = st.text_input("Choose Password", type="password", key="reg_p")
            new_r = st.selectbox("Account Role", ["Owner", "Accountant", "Auditor", "Asset Manager"])
            lic_key = st.text_input("License Key (Optional)", placeholder="e.g., TALLYON-PRO-XXXX")

            if st.button("Create Account & Activate", type="primary", use_container_width=True):
                if not new_u or not new_p:
                    st.warning("Please enter both a username and password.")
                else:
                    valid_lic = True
                    if lic_key.strip():
                        with engine.connect() as conn:
                            lrow = conn.execute(
                                text("SELECT is_active FROM license_keys WHERE license_code = :lc"),
                                {"lc": lic_key.strip()}
                            ).fetchone()
                        if not lrow or lrow[0] != 1:
                            valid_lic = False
                            st.error("Invalid or inactive License Key.")
                    if valid_lic:
                        try:
                            with engine.begin() as conn:
                                conn.execute(
                                    text("INSERT INTO users (username, password_hash, role) VALUES (:u, :p, :r)"),
                                    {"u": new_u.strip(), "p": hash_pw(new_p), "r": new_r}
                                )
                            st.success("Account activated! Switch to 'Sign In' to enter.")
                        except Exception:
                            st.error("Username already exists.")

def render_saas_license_manager(engine, role="Owner"):
    if role != "Owner":
        return
    init_saas_tables(engine)
    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
    with st.expander("SaaS Monetization: Client License Key Generator", expanded=False):
        st.caption("Generate paid activation keys to sell Tallyon subscriptions to clients via JazzCash, EasyPaisa, or Bank Transfer.")
        with st.form("gen_license_form", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            client = c1.text_input("Client / Business Name", placeholder="e.g., Al-Madina Pharmacy")
            plan = c2.selectbox("Subscription Plan", ["Starter (Rs 2,500/mo)", "Business Pro (Rs 5,000/mo)", "Annual Enterprise (Rs 45,000/yr)"])
            days = c3.number_input("Validity (Days)", min_value=7, max_value=3650, value=30)

            if st.form_submit_button("Generate Paid License Key", type="primary", use_container_width=True) and client:
                code = f"TALLYON-{secrets.token_hex(3).upper()}-{date.today().year}"
                with engine.begin() as conn:
                    conn.execute(text("""
                        INSERT INTO license_keys (license_code, plan_name, client_name, days_valid, is_active, created_at)
                        VALUES (:lc, :pl, :cl, :dv, 1, :ca)
                    """), {"lc": code, "pl": plan, "cl": client, "dv": days, "ca": str(date.today())})
                st.success(f"Generated Key for {client}: **{code}**")
                st.rerun()

        with engine.connect() as conn:
            ldf = pd.read_sql_query(
                text("SELECT created_at AS Created, client_name AS Client, plan_name AS Plan, license_code AS 'License Key', days_valid AS 'Days Valid' FROM license_keys ORDER BY id DESC"),
                conn
            )
        if not ldf.empty:
            st.dataframe(ldf, use_container_width=True, hide_index=True)
