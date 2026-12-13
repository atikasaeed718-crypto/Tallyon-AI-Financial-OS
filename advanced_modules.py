import json
import datetime
import pandas as pd
import streamlit as st
from PIL import Image
from sqlalchemy import text
from google import genai

def log_audit(engine, company, username, action, details):
    try:
        with engine.begin() as conn:
            conn.execute(
                text("INSERT INTO audit_logs (company_name, timestamp, username, action, details) VALUES (:c, :ts, :u, :a, :d)"),
                {"c": company, "ts": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "u": username, "a": action, "d": details}
            )
    except Exception:
        pass

def render_sidebar_ai_cfo(api_key, active_company, curr, summary_dict):
    st.sidebar.divider()
    st.sidebar.markdown("### AI CFO Assistant")
    st.sidebar.caption(f"Ask any financial question about {active_company}.")

    if "sidebar_cfo_history" not in st.session_state:
        st.session_state.sidebar_cfo_history = []

    user_q = st.sidebar.text_input("Ask AI CFO...", key="sb_cfo_input", placeholder="e.g., What is my net cash runway?")
    if st.sidebar.button("Ask Advisor", type="primary", use_container_width=True) and user_q:
        with st.sidebar.status("Analyzing live books...", expanded=False):
            try:
                client = genai.Client(api_key=api_key)
                prompt = f"You are the AI CFO of {active_company}. Currency: {curr}. Snapshot: {json.dumps(summary_dict)}. Answer concisely (under 80 words): {user_q}"
                ans = client.models.generate_content(model="gemini-3.5-flash-lite", contents=prompt).text
                st.session_state.sidebar_cfo_history.insert(0, {"q": user_q, "a": ans})
            except Exception as e:
                st.sidebar.error(f"AI Error: {e}")

    for item in st.session_state.sidebar_cfo_history[:2]:
        with st.sidebar.expander(f"Q: {item['q'][:30]}...", expanded=True):
            st.write(item["a"])

def render_receipt_scanner(engine, active_company, api_key, curr, username):
    st.subheader("AI Receipt & Vendor Bill Scanner")
    st.caption("Upload a photo of a receipt or bill to automatically extract details and post to your books.")

    uploaded_img = st.file_uploader("Upload Receipt / Bill Image (JPG, PNG)", type=["jpg", "jpeg", "png"], key="receipt_up")
    if uploaded_img is not None:
        c1, c2 = st.columns([1, 1.5])
        img = Image.open(uploaded_img)
        c1.image(img, caption="Uploaded Document", use_container_width=True)

        with c2:
            post_target = st.selectbox("Target Record", ["General Journal (Paid Expense)", "Accounts Payable (Unpaid Bill)"])
            if st.button("Scan & Extract with AI", type="primary"):
                with st.spinner("Reading receipt..."):
                    try:
                        client = genai.Client(api_key=api_key)
                        prompt = 'Extract accounting details from this image. Return ONLY valid JSON: {"vendor_name": "...", "date": "YYYY-MM-DD", "description": "...", "debit_account": "...", "amount": 0}'
                        res = client.models.generate_content(model="gemini-3.5-flash-lite", contents=[prompt, img]).text
                        res = res.replace("```json", "").replace("```", "").strip()
                        st.session_state.scanned_receipt = json.loads(res)
                    except Exception as e:
                        st.error(f"Scan Error: {e}")

            if "scanned_receipt" in st.session_state:
                d = st.session_state.scanned_receipt
                st.json(d)
                if st.button("Confirm & Post to Books", type="primary"):
                    amt = float(d.get("amount", 0))
                    with engine.begin() as conn:
                        if post_target == "General Journal (Paid Expense)":
                            conn.execute(
                                text("INSERT INTO journal_entries (company_name, entry_date, statement, debit_account, debit_type, credit_account, credit_type, amount, is_adjusting) VALUES (:c, :dt, :st, :da, 'Expense', 'Cash', 'Asset', :amt, 0)"),
                                {"c": active_company, "dt": d.get("date", str(datetime.date.today())), "st": f"{d.get('vendor_name')} - {d.get('description')}", "da": d.get("debit_account", "General Expense"), "amt": amt}
                            )
                        else:
                            conn.execute(
                                text("INSERT INTO payables (company_name, vendor_name, amount_due, due_date, status) VALUES (:c, :v, :a, :d, 'Unpaid')"),
                                {"c": active_company, "v": d.get("vendor_name", "Vendor"), "a": amt, "d": d.get("date", str(datetime.date.today()))}
                            )
                    log_audit(engine, active_company, username, "AI Receipt Scan", f"Posted {curr} {amt:,.0f} from {d.get('vendor_name')}")
                    del st.session_state.scanned_receipt
                    st.rerun()

def render_tax_and_audit_page(engine, active_company, curr, assets, receivables, inv_value, payables, journal_df):
    tab_tax, tab_audit = st.tabs(["Tax & Zakat Estimator", "Staff Audit Trail"])

    with tab_tax:
        st.subheader("Automated Tax & Zakat Estimator")
        st.caption("Estimates annual Zakat (2.5% on net Zakatable wealth) and Income Tax based on recorded Income Statement profit.")

        net_profit = 0.0
        if not journal_df.empty:
            rev = journal_df[journal_df["credit_type"] == "Revenue"]["amount"].sum()
            exp = journal_df[journal_df["debit_type"] == "Expense"]["amount"].sum()
            net_profit = max(float(rev - exp), 0.0)

        tax_rate = st.slider("Estimated Corporate / Business Tax Rate (%)", 0, 45, 29)
        est_tax = net_profit * (tax_rate / 100.0)
        zakatable_wealth = max((receivables + inv_value) - payables, 0.0)
        est_zakat = zakatable_wealth * 0.025

        c1, c2, c3 = st.columns(3)
        c1.metric("Taxable Net Profit", f"{curr} {net_profit:,.0f}")
        c2.metric(f"Estimated Tax ({tax_rate}%)", f"{curr} {est_tax:,.0f}")
        c3.metric("Estimated Zakat (2.5%)", f"{curr} {est_zakat:,.0f}")

    with tab_audit:
        st.subheader("Staff Activity & Audit Log")
        st.caption("Tracks every creation, edit, and deletion across your organization.")
        try:
            logs_df = pd.read_sql_query(text("SELECT timestamp, username, action, details FROM audit_logs WHERE company_name=:c ORDER BY id DESC LIMIT 100"), engine, params={"c": active_company})
            if logs_df.empty:
                st.info("No audit events logged yet.")
            else:
                logs_df.columns = ["Timestamp", "User", "Action", "Details"]
                st.dataframe(logs_df, use_container_width=True, hide_index=True)
        except Exception:
            st.info("No audit events logged yet.")
