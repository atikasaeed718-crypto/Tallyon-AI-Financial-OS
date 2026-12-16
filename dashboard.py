import os
import json
import hashlib
import datetime
import pandas as pd
import streamlit as st
from fpdf import FPDF
from sqlalchemy import create_engine, text
from google import genai
from ui_layout import apply_enterprise_theme, render_page_header, render_sidebar_nav, get_currency_symbol
from enterprise_plugins import render_credit_scoring_tab, render_bulk_importer_tab
from advanced_modules import log_audit, render_sidebar_ai_cfo, render_receipt_scanner, render_tax_and_audit_page
from connected_pos import render_connected_pos_tab
from bank_reconciliation import render_bank_reconciliation
from recurring_and_analytics import render_recurring_bills_tab, render_profit_analytics
from financial_statements import render_financial_statements_tab
from ai_auditor import render_ai_fraud_auditor
from auth_ui import render_login_and_password_portal


st.set_page_config(page_title="Tallyon - AI Financial Operating System", layout="wide")
apply_enterprise_theme()
_orig_write = st.write
def _safe_write(*args, **kwargs):
    if len(args) == 1 and args[0] is None:
        return
    return _orig_write(*args, **kwargs)
st.write = _safe_write
_orig_df = st.dataframe
st.dataframe = lambda *a, **kw: (_orig_df(*a, **kw), None)[1]

try:
    API_KEY = st.secrets["API_KEY"]
except Exception:
    try:
        from config import API_KEY
    except Exception:
        API_KEY = os.getenv("API_KEY", "")

try:
    DB_URL = st.secrets["DATABASE_URL"]
except Exception:
    DB_URL = os.getenv("DATABASE_URL", "sqlite:///afos.db")

if DB_URL.startswith("postgres://"):
    DB_URL = DB_URL.replace("postgres://", "postgresql://", 1)

engine = create_engine(DB_URL)

def hash_pw(password):
    return hashlib.sha256(password.encode()).hexdigest()

def init_db():
    pk = "SERIAL PRIMARY KEY" if "postgresql" in DB_URL else "INTEGER PRIMARY KEY AUTOINCREMENT"
    with engine.begin() as conn:
        conn.execute(text(f"CREATE TABLE IF NOT EXISTS users (id {pk}, username TEXT UNIQUE, password_hash TEXT, role TEXT)"))
        conn.execute(text(f"CREATE TABLE IF NOT EXISTS companies (id {pk}, company_name TEXT UNIQUE)"))
        conn.execute(text(f"CREATE TABLE IF NOT EXISTS audit_logs (id {pk}, company_name TEXT, timestamp TEXT, username TEXT, action TEXT, details TEXT)"))
        conn.execute(text(f"CREATE TABLE IF NOT EXISTS assets (id {pk}, company_name TEXT DEFAULT 'Main Business', asset_name TEXT, current_value REAL, salvage_value REAL DEFAULT 0, useful_years INTEGER DEFAULT 5, expiry_date TEXT)"))
        conn.execute(text(f"CREATE TABLE IF NOT EXISTS receivables (id {pk}, company_name TEXT DEFAULT 'Main Business', customer_name TEXT, balance_due REAL)"))
        conn.execute(text(f"CREATE TABLE IF NOT EXISTS inventory (id {pk}, company_name TEXT DEFAULT 'Main Business', item_name TEXT, quantity INTEGER, unit_cost REAL, total_value REAL)"))
        conn.execute(text(f"CREATE TABLE IF NOT EXISTS payables (id {pk}, company_name TEXT DEFAULT 'Main Business', vendor_name TEXT, amount_due REAL, due_date TEXT, status TEXT)"))
        conn.execute(text(f"CREATE TABLE IF NOT EXISTS payroll (id {pk}, company_name TEXT DEFAULT 'Main Business', emp_name TEXT, role TEXT, monthly_salary REAL)"))
        conn.execute(text(f"CREATE TABLE IF NOT EXISTS journal_entries (id {pk}, company_name TEXT DEFAULT 'Main Business', entry_date TEXT, statement TEXT, debit_account TEXT, debit_type TEXT, credit_account TEXT, credit_type TEXT, amount REAL, is_adjusting INTEGER DEFAULT 0)"))
        if conn.execute(text("SELECT COUNT(*) FROM users")).scalar() == 0:
            conn.execute(text("INSERT INTO users (username, password_hash, role) VALUES ('admin', :p, 'Owner')"), {"p": hash_pw("afos123")})
        if conn.execute(text("SELECT COUNT(*) FROM companies")).scalar() == 0:
            conn.execute(text("INSERT INTO companies (company_name) VALUES ('Main Business')"))

init_db()

def build_pdf(title, company, lines):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=18)

    # 1. Executive Slate Navy Header Banner + Emerald Strip
    pdf.set_fill_color(15, 23, 42)
    pdf.rect(0, 0, 210, 32, "F")
    pdf.set_fill_color(16, 185, 129)
    pdf.rect(0, 32, 210, 2, "F")

    safe_comp = str(company).encode("latin-1", "replace").decode("latin-1")
    safe_title = str(title).encode("latin-1", "replace").decode("latin-1")

    pdf.set_xy(14, 8)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 15)
    pdf.cell(125, 8, safe_comp.upper(), ln=False)

    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(167, 243, 208)
    pdf.cell(57, 8, "TALLYON FINANCIAL OS", ln=True, align="R")

    pdf.set_x(14)
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_text_color(203, 213, 225)
    pdf.cell(125, 6, safe_title.upper(), ln=False)
    pdf.cell(57, 6, f"Generated: {datetime.date.today()}", ln=True, align="R")
    pdf.ln(14)

    # 2. Structured Zebra-Striped Table
    pdf.set_x(14)
    pdf.set_fill_color(30, 41, 59)
    pdf.set_text_color(255, 255, 255)
    pdf.set_draw_color(203, 213, 225)
    pdf.set_font("Helvetica", "B", 8.5)
    pdf.cell(182, 8, f"  {safe_title.upper()} - OFFICIAL RECORD", border=1, fill=True, ln=True)


    pdf.set_font("Helvetica", "", 8.5)
    for i, line in enumerate(lines):
        safe_line = str(line).encode("latin-1", "replace").decode("latin-1")
        if not safe_line.strip():
            pdf.ln(3)
            continue

        is_total = safe_line.startswith("===") or safe_line.startswith("---") or "TOTAL" in safe_line.upper() or "NET " in safe_line.upper()
        if is_total:
            pdf.set_fill_color(236, 253, 245)
            pdf.set_text_color(6, 95, 70)
            pdf.set_font("Helvetica", "B", 8.5)
        else:
            pdf.set_fill_color(248, 250, 252) if i % 2 == 1 else pdf.set_fill_color(255, 255, 255)
            pdf.set_text_color(15, 23, 42)
            pdf.set_font("Helvetica", "", 8.5)

        pdf.set_x(14)
        pdf.cell(182, 7.5, f"  {safe_line}", border="LRB", fill=True, ln=True)

    # 3. Official Sign-Off Footer
    pdf.ln(16)
    sig_y = pdf.get_y()
    pdf.set_draw_color(148, 163, 184)
    pdf.line(14, sig_y, 76, sig_y)
    pdf.line(134, sig_y, 196, sig_y)
    pdf.set_xy(14, sig_y + 2)
    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(100, 116, 139)
    pdf.cell(62, 5, "Prepared By (Accountant)", ln=False)
    pdf.set_x(134)
    pdf.cell(62, 5, "Verified By (Owner / Auditor)", ln=True, align="R")

    raw = pdf.output(dest="S")
    return raw.encode("latin-1") if isinstance(raw, str) else bytes(raw)
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.username = ""
    st.session_state.role = ""

from saas_auth_module import check_persistent_login, render_smart_login_portal
if not check_persistent_login(engine):
    render_smart_login_portal(engine, hash_pw)
    st.stop()

with st.sidebar:
    st.markdown(f"""
    <div class="tallyon-sidebar-brand">
        <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 8px;">
            <div style="
                width: 42px; height: 42px;
                background: rgba(255, 255, 255, 0.16);
                border: 1px solid rgba(255, 255, 255, 0.28);
                border-radius: 10px;
                display: flex; align-items: center; justify-content: center;
                flex-shrink: 0;
            ">
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#ffffff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M4 6h16" />
                    <path d="M12 6v13" />
                    <path d="M7 13l3 3 7-7" />
                </svg>
            </div>
            <div style="
                font-size: 2.2rem !important;
                font-weight: 800 !important;
                color: #ffffff !important;
                letter-spacing: -0.02em;
                line-height: 1 !important;
            ">Tallyon</div>
        </div>
        <span>{st.session_state.username} • {st.session_state.role}</span>
    </div>
    """, unsafe_allow_html=True)

    with engine.connect() as conn:
        comp_rows = conn.execute(text("SELECT company_name FROM companies ORDER BY id ASC")).fetchall()
        company_list = [r[0] for r in comp_rows] or ["Main Business"]
        active_company = st.selectbox("Active Entity / Branch", company_list)

    with st.expander("Add New Entity / Branch"):
        new_comp = st.text_input("Entity Name", placeholder="e.g., Lahore Branch")
        if st.button("Create Entity", use_container_width=True) and new_comp:
            try:
                with engine.begin() as conn:
                    conn.execute(text("INSERT INTO companies (company_name) VALUES (:c)"), {"c": new_comp.strip()})
                st.rerun()
            except Exception:
                st.error("Entity already exists.")

    curr = get_currency_symbol()
    st.divider()

    if st.session_state.role == "Owner":
        allowed_pages = [
            "Accounting Cycle",
            "Executive Overview",
            "Assets & Depreciation",
            "Receivables & POS",
            "Inventory",
            "Accounts Payable",
            "Staff & Payroll",
            "Cash Flow Forecast",
            "Tax, Zakat & Audit"
        ]
    elif st.session_state.role == "Accountant":
        allowed_pages = ["Accounting Cycle", "Assets & Depreciation", "Receivables & POS", "Inventory", "Accounts Payable", "Staff & Payroll"]
    else:
        allowed_pages = ["Accounting Cycle", "Executive Overview", "Cash Flow Forecast", "Tax, Zakat & Audit"]

    page = render_sidebar_nav(allowed_pages)
    st.divider()
    c_ref, c_out = st.columns(2)
    if c_ref.button("Refresh", use_container_width=True):
        st.rerun()
    if c_out.button("Sign Out", use_container_width=True):
        st.session_state.logged_in = False
        st.rerun()

    with st.expander("Entity Data Controls"):
        if st.button("Load Sample Business Data", type="primary", use_container_width=True):
            with engine.begin() as conn:
                conn.execute(text("INSERT INTO assets (company_name, asset_name, current_value, salvage_value, useful_years, expiry_date) VALUES (:c, 'Delivery Van', 1800000, 300000, 5, '2027-06-15'), (:c, 'Office Laptops', 450000, 50000, 3, '2027-01-10')"), {"c": active_company})
                conn.execute(text("INSERT INTO receivables (company_name, customer_name, balance_due) VALUES (:c, 'Al-Fatah Traders', 320000), (:c, 'Metro Mart', 185000)"), {"c": active_company})
                conn.execute(text("INSERT INTO inventory (company_name, item_name, quantity, unit_cost, total_value) VALUES (:c, 'Dell Latitude', 12, 85000, 1020000), (:c, 'Thermal Printer', 4, 18000, 72000)"), {"c": active_company})
                conn.execute(text("INSERT INTO payables (company_name, vendor_name, amount_due, due_date, status) VALUES (:c, 'LESCO Electricity', 45000, '2026-12-20', 'Unpaid'), (:c, 'Warehouse Rent', 90000, '2026-12-28', 'Unpaid')"), {"c": active_company})
                conn.execute(text("INSERT INTO payroll (company_name, emp_name, role, monthly_salary) VALUES (:c, 'Bilal Ahmed', 'Sales Lead', 75000), (:c, 'Sara Khan', 'Accountant', 65000)"), {"c": active_company})
                conn.execute(text("INSERT INTO journal_entries (company_name, entry_date, statement, debit_account, debit_type, credit_account, credit_type, amount, is_adjusting) VALUES (:c, '2026-12-01', 'Owner Capital Investment', 'Cash', 'Asset', 'Owner Capital', 'Equity', 2500000, 0), (:c, '2026-12-05', 'Monthly Consulting Revenue', 'Cash', 'Asset', 'Sales Revenue', 'Revenue', 640000, 0), (:c, '2026-12-10', 'Office Utility & Rent Expense', 'Operating Expense', 'Expense', 'Cash', 'Asset', 135000, 0)"), {"c": active_company})
            log_audit(engine, active_company, st.session_state.username, "Loaded Sample Data", "Populated demo records")
            st.rerun()
        if st.button("Reset Balances to 0", type="secondary", use_container_width=True):
            with engine.begin() as conn:
                for tbl in ["assets", "receivables", "inventory", "payables", "payroll", "journal_entries"]:
                    conn.execute(text(f"DELETE FROM {tbl} WHERE company_name=:c"), {"c": active_company})
            log_audit(engine, active_company, st.session_state.username, "Reset Entity", "Reset all balances to 0")
            st.rerun()

def load_table(query):
    try:
        return pd.read_sql_query(text(query), engine, params={"c": active_company})
    except Exception:
        return pd.DataFrame()


assets_df = load_table("SELECT id, asset_name, current_value, salvage_value, useful_years, expiry_date FROM assets WHERE company_name=:c")
assets = float(assets_df["current_value"].sum()) if not assets_df.empty else 0.0

receivables_df = load_table("SELECT id, customer_name, balance_due FROM receivables WHERE company_name=:c")
receivables = float(receivables_df["balance_due"].sum()) if not receivables_df.empty else 0.0

inv_df = load_table("SELECT id, item_name, quantity, unit_cost, total_value FROM inventory WHERE company_name=:c")
inv_value = float(inv_df["total_value"].sum()) if not inv_df.empty else 0.0

payables_df = load_table("SELECT id, vendor_name, amount_due, due_date, status FROM payables WHERE status='Unpaid' AND company_name=:c")
payables = float(payables_df["amount_due"].sum()) if not payables_df.empty else 0.0

payroll_df = load_table("SELECT id, emp_name, role, monthly_salary FROM payroll WHERE company_name=:c")
monthly_payroll = float(payroll_df["monthly_salary"].sum()) if not payroll_df.empty else 0.0

journal_df = load_table("SELECT * FROM journal_entries WHERE company_name=:c ORDER BY id ASC")

render_sidebar_ai_cfo(API_KEY, active_company, curr, {
    "assets": assets, "receivables": receivables, "inventory": inv_value,
    "unpaid_bills": payables, "monthly_payroll": monthly_payroll
})

def compute_trial_balance(df_entries):
    if df_entries.empty:
        return pd.DataFrame(columns=["Account", "Type", "Debit", "Credit"])
    accounts = {}
    for _, r in df_entries.iterrows():
        d_acc, d_type = r["debit_account"].strip(), r["debit_type"].strip()
        c_acc, c_type = r["credit_account"].strip(), r["credit_type"].strip()
        amt = float(r["amount"])
        accounts.setdefault(d_acc, {"Type": d_type, "Dr": 0.0, "Cr": 0.0})["Dr"] += amt
        accounts.setdefault(c_acc, {"Type": c_type, "Dr": 0.0, "Cr": 0.0})["Cr"] += amt
    rows = []
    for acc, vals in accounts.items():
        diff = vals["Dr"] - vals["Cr"]
        rows.append({"Account": acc, "Type": vals["Type"], "Debit": diff if diff > 0 else 0.0, "Credit": abs(diff) if diff < 0 else 0.0})
    return pd.DataFrame(rows)

PRETTY_LABELS = {
    "id": "ID", "asset_name": "Asset Name", "current_value": f"Cost / Value ({curr})",
    "salvage_value": f"Salvage ({curr})", "useful_years": "Life (Yrs)", "expiry_date": "Expiry / Renewal Date",
    "customer_name": "Customer Name", "balance_due": f"Balance Due ({curr})",
    "item_name": "Item Name", "quantity": "Qty", "unit_cost": f"Unit Cost ({curr})",
    "total_value": f"Total Value ({curr})", "vendor_name": "Vendor / Expense",
    "amount_due": f"Amount Due ({curr})", "due_date": "Due Date", "status": "Status",
    "emp_name": "Employee Name", "role": "Role", "monthly_salary": f"Monthly Salary ({curr})"
}

def render_editable_table(df, table_name, id_col="id", readonly_cols=None):
    if df.empty:
        st.info(f"No records yet for {active_company} (Balance: {curr} 0).")
        return
    edit_df = df.copy()
    edit_df.insert(0, "Delete", False)
    col_cfg = {col: st.column_config.Column(label) for col, label in PRETTY_LABELS.items() if col in edit_df.columns}
    edited = st.data_editor(edit_df, use_container_width=True, hide_index=True, column_config=col_cfg, disabled=readonly_cols or [id_col], key=f"editor_{table_name}_{active_company}")
    c1, c2, _ = st.columns([1.2, 1.2, 3])
    if c1.button("Save Changes", key=f"save_{table_name}", type="primary", use_container_width=True):
        with engine.begin() as conn:
            for _, row in edited.iterrows():
                if row["Delete"]:
                    conn.execute(text(f"DELETE FROM {table_name} WHERE {id_col}=:id"), {"id": int(row[id_col])})
                    log_audit(engine, active_company, st.session_state.username, f"Deleted {table_name}", f"Row ID {row[id_col]}")
                else:
                    cols = [c for c in df.columns if c != id_col]
                    if table_name == "inventory":
                        row["total_value"] = float(row["quantity"]) * float(row["unit_cost"])
                    set_clause = ", ".join([f"{c}=:{c}" for c in cols])
                    params = {c: row[c] for c in cols}
                    params["id"] = int(row[id_col])
                    conn.execute(text(f"UPDATE {table_name} SET {set_clause} WHERE {id_col}=:id"), params)
            log_audit(engine, active_company, st.session_state.username, f"Updated {table_name}", "Saved table edits")
        st.rerun()
    c2.download_button("Export CSV", df.to_csv(index=False), f"{active_company}_{table_name}.csv", "text/csv", key=f"dl_{table_name}", use_container_width=True)
if page == "Accounting Cycle":
    render_page_header(f"Accounting Cycle - {active_company}", "Automated double-entry bookkeeping from natural language statements, receipt scans, and bank reconciliation.")

    tab_entry, tab_bulk, tab_gj, tab_gl, tab_tb, tab_adj_tb, tab_fs, tab_recon = st.tabs([
        "New Entry", "Bulk & Scan", "Journal", "Ledger", "Trial Balance", "Adjusted TB", "Statements", "Bank Recon"
    ])

    with tab_entry:
        with st.container(border=True):
            c1, c2, c3 = st.columns([2.6, 1, 1.4])
            stmt_input = c1.text_input("Transaction Description", placeholder=f"e.g., Started business with {curr} 500,000 cash")
            entry_date = c2.date_input("Date", value=datetime.date.today())
            is_adj = c3.selectbox("Entry Type", ["Regular Entry", "Adjusting Entry"])

            if st.button("Post to Journal & Ledgers", type="primary") and stmt_input:
                with st.spinner("Processing double-entry..."):
                    try:
                        client = genai.Client(api_key=API_KEY)
                        prompt = f'Convert into double-entry JSON. Transaction: "{stmt_input}". debit_type and credit_type MUST be one of: "Asset", "Liability", "Equity", "Revenue", "Expense". Return ONLY valid JSON: {{"debit_account": "...", "debit_type": "...", "credit_account": "...", "credit_type": "...", "amount": 0}}'
                        raw = client.models.generate_content(model="gemini-3.5-flash-lite", contents=prompt).text.replace("```json", "").replace("```", "").strip()
                        parsed = json.loads(raw)
                        with engine.begin() as conn:
                            conn.execute(
                                text("INSERT INTO journal_entries (company_name, entry_date, statement, debit_account, debit_type, credit_account, credit_type, amount, is_adjusting) VALUES (:comp, :dt, :st, :da, :dtype, :ca, :ctype, :amt, :adj)"),
                                {"comp": active_company, "dt": str(entry_date), "st": stmt_input, "da": parsed["debit_account"], "dtype": parsed["debit_type"], "ca": parsed["credit_account"], "ctype": parsed["credit_type"], "amt": float(parsed["amount"]), "adj": 1 if is_adj == "Period-End Adjusting Entry" else 0}
                            )
                        log_audit(engine, active_company, st.session_state.username, "Journal Entry", f"Dr {parsed['debit_account']} / Cr {parsed['credit_account']} ({curr} {parsed['amount']})")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error: {e}")

    with tab_bulk:
        render_bulk_importer_tab(engine, active_company, API_KEY)
        st.divider()
        render_receipt_scanner(engine, active_company, API_KEY, curr, st.session_state.username)

    with tab_gj:
        if journal_df.empty:
            st.info(f"No journal entries recorded for {active_company}.")
        else:
            disp_gj = journal_df[["id", "entry_date", "statement", "debit_account", "credit_account", "amount", "is_adjusting"]].copy()
            disp_gj["is_adjusting"] = disp_gj["is_adjusting"].map({0: "Regular", 1: "Adjusting"})
            disp_gj.columns = ["ID", "Date", "Description", "Debit Account", "Credit Account", f"Amount ({curr})", "Type"]
            st.dataframe(disp_gj, use_container_width=True, hide_index=True)

            gj_lines = [f"{r['Date']} | Dr {r['Debit Account']} / Cr {r['Credit Account']} | {curr} {r[f'Amount ({curr})']:,.0f} ({r['Type']})" for _, r in disp_gj.iterrows()]
            st.download_button("Download General Journal (PDF)", build_pdf("General Journal", active_company, gj_lines), f"{active_company}_Journal.pdf", "application/pdf")

            del_id = st.number_input("Entry ID to Delete", min_value=1, step=1)
            if st.button("Delete Entry"):
                with engine.begin() as conn:
                    conn.execute(text("DELETE FROM journal_entries WHERE id=:id AND company_name=:c"), {"id": del_id, "c": active_company})
                log_audit(engine, active_company, st.session_state.username, "Deleted Journal Entry", f"ID {del_id}")
                st.rerun()

    with tab_gl:
        if journal_df.empty:
            st.info("No ledger entries available.")
        else:
            all_accs = sorted(list(set(journal_df["debit_account"].tolist() + journal_df["credit_account"].tolist())))
            sel_acc = st.selectbox("Select Ledger Account", all_accs)
            rows = []
            for _, r in journal_df.iterrows():
                if r["debit_account"] == sel_acc:
                    rows.append({"Date": r["entry_date"], "Particulars": f"To {r['credit_account']}", f"Debit ({curr})": r["amount"], f"Credit ({curr})": 0.0})
                if r["credit_account"] == sel_acc:
                    rows.append({"Date": r["entry_date"], "Particulars": f"By {r['debit_account']}", f"Debit ({curr})": 0.0, f"Credit ({curr})": r["amount"]})
            ldf = pd.DataFrame(rows)
            st.dataframe(ldf, use_container_width=True, hide_index=True)
            dr_s, cr_s = ldf[f"Debit ({curr})"].sum(), ldf[f"Credit ({curr})"].sum()
            bal_txt = f"Net Balance: {curr} {abs(dr_s - cr_s):,.0f} ({'Dr' if dr_s >= cr_s else 'Cr'})"
            st.write(f"**Debit:** {curr} {dr_s:,.0f} | **Credit:** {curr} {cr_s:,.0f} | **{bal_txt}**")

            gl_lines = [f"Account: {sel_acc}", "-" * 50] + [f"{r['Date']} | {r['Particulars']:<22} | Dr: {r[f'Debit ({curr})']:,.0f} | Cr: {r[f'Credit ({curr})']:,.0f}" for _, r in ldf.iterrows()] + ["-" * 50, bal_txt]
            st.download_button(f"Download {sel_acc} Ledger (PDF)", build_pdf(f"Ledger - {sel_acc}", active_company, gl_lines), f"{active_company}_Ledger_{sel_acc}.pdf", "application/pdf")

    with tab_tb:
        reg_df = journal_df[journal_df["is_adjusting"] == 0] if not journal_df.empty else pd.DataFrame()
        utb = compute_trial_balance(reg_df)
        if utb.empty:
            st.info("No regular transactions recorded.")
        else:
            st.dataframe(utb, use_container_width=True, hide_index=True)
            c1, c2 = st.columns(2)
            c1.metric("Total Debits", f"{curr} {utb['Debit'].sum():,.0f}")
            c2.metric("Total Credits", f"{curr} {utb['Credit'].sum():,.0f}")
            tb_lines = [f"{r['Account']:<25} ({r['Type']:<9}) | Dr: {r['Debit']:>10,.0f} | Cr: {r['Credit']:>10,.0f}" for _, r in utb.iterrows()] + ["-" * 65, f"TOTALS: Debit {curr} {utb['Debit'].sum():,.0f} | Credit {curr} {utb['Credit'].sum():,.0f}"]
            st.download_button("Download Unadjusted Trial Balance (PDF)", build_pdf("Unadjusted Trial Balance", active_company, tb_lines), f"{active_company}_Unadjusted_TB.pdf", "application/pdf")

    with tab_adj_tb:
        atb = compute_trial_balance(journal_df)
        if atb.empty:
            st.info("No entries recorded.")
        else:
            st.dataframe(atb, use_container_width=True, hide_index=True)
            c1, c2 = st.columns(2)
            c1.metric("Adjusted Debits", f"{curr} {atb['Debit'].sum():,.0f}")
            c2.metric("Adjusted Credits", f"{curr} {atb['Credit'].sum():,.0f}")
            atb_lines = [f"{r['Account']:<25} ({r['Type']:<9}) | Dr: {r['Debit']:>10,.0f} | Cr: {r['Credit']:>10,.0f}" for _, r in atb.iterrows()] + ["-" * 65, f"TOTALS: Debit {curr} {atb['Debit'].sum():,.0f} | Credit {curr} {atb['Credit'].sum():,.0f}"]
            st.download_button("Download Adjusted Trial Balance (PDF)", build_pdf("Adjusted Trial Balance", active_company, atb_lines), f"{active_company}_Adjusted_TB.pdf", "application/pdf")
    with tab_fs:
        render_financial_statements_tab(compute_trial_balance(journal_df), curr, active_company, build_pdf)
    with tab_recon:
     render_bank_reconciliation(engine, active_company, curr, st.session_state.username, journal_df, log_audit)

elif page == "Executive Overview":
    render_page_header(f"Executive Overview - {active_company}", "Real-time financial health, risk alerts, and multi-color executive analytics.")


    total_outflow = payables + monthly_payroll
    net_cash = receivables - total_outflow

    today = datetime.date.today()
    today_str = str(today)
    in_30_days = str(today + datetime.timedelta(days=30))

    if net_cash < 0:
        st.error(f"Cash Flow Alert: Monthly outflows ({curr} {total_outflow:,.0f}) exceed receivables ({curr} {receivables:,.0f}) by {curr} {abs(net_cash):,.0f}.")
    if not payables_df.empty and "due_date" in payables_df.columns:
        overdue = payables_df[payables_df["due_date"] < today_str]
        if not overdue.empty:
            st.warning(f"Overdue Bills: {len(overdue)} bill(s) past due totaling {curr} {overdue['amount_due'].sum():,.0f}.")
    if not inv_df.empty and "quantity" in inv_df.columns:
        low_stock = inv_df[inv_df["quantity"] <= 5]
        if not low_stock.empty:
            st.warning(f"Low Stock Alert: {', '.join(low_stock['item_name'].tolist())} (5 or fewer units left).")
    if not assets_df.empty and "expiry_date" in assets_df.columns:
        valid_exp = assets_df.dropna(subset=["expiry_date"])
        expiring = valid_exp[valid_exp["expiry_date"] <= in_30_days]
        for _, row in expiring.iterrows():
            if row["expiry_date"] < today_str:
                st.error(f"Expired Asset / Policy: {row['asset_name']} expired on {row['expiry_date']}.")
            else:
                st.warning(f"Asset Expiring Soon: {row['asset_name']} expires on {row['expiry_date']}.")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Assets", f"{curr} {assets:,.0f}")
    c2.metric("Receivables", f"{curr} {receivables:,.0f}")
    c3.metric("Inventory Value", f"{curr} {inv_value:,.0f}")
    c4.metric("Monthly Outflow", f"{curr} {total_outflow:,.0f}", delta=f"Net: {curr} {net_cash:,.0f}")

    ch1, ch2 = st.columns(2)
    with ch1:
        if not assets_df.empty:
            st.subheader("Asset Portfolio")
            st.bar_chart(assets_df.set_index("asset_name")["current_value"], color="#3b82f6")
    with ch2:
        if not receivables_df.empty:
            st.subheader("Customer Receivables")
            st.bar_chart(receivables_df.set_index("customer_name")["balance_due"], color="#10b981")

    render_profit_analytics(curr, journal_df)

elif page == "Assets & Depreciation":
    render_page_header(f"Assets & Depreciation - {active_company}", "Manage fixed assets, insurance expiry dates, and straight-line depreciation.")
    tab_a, tab_dep = st.tabs(["Asset Register & Expiry", "Depreciation Schedule"])
    with tab_a:
        with st.form("add_asset_form", clear_on_submit=True):
            c1, c2, c3, c4, c5 = st.columns(5)
            a_name = c1.text_input("Asset Name")
            a_val = c2.number_input(f"Cost ({curr})", min_value=0.0, step=5000.0)
            a_sal = c3.number_input(f"Salvage ({curr})", min_value=0.0, step=1000.0)
            a_yrs = c4.number_input("Useful Life (Yrs)", min_value=1, value=5, step=1)
            a_exp = c5.date_input("Expiry / Renewal Date", value=datetime.date.today() + datetime.timedelta(days=365))
            if st.form_submit_button("Save Asset", type="primary") and a_name:
                with engine.begin() as conn:
                    conn.execute(text("INSERT INTO assets (company_name, asset_name, current_value, salvage_value, useful_years, expiry_date) VALUES (:c, :n, :v, :s, :y, :e)"), {"c": active_company, "n": a_name, "v": a_val, "s": a_sal, "y": a_yrs, "e": str(a_exp)})
                log_audit(engine, active_company, st.session_state.username, "Added Asset", f"{a_name} ({curr} {a_val:,.0f})")
                st.rerun()
        render_editable_table(assets_df, "assets")
    with tab_dep:
        if assets_df.empty:
            st.info("Add assets first to compute depreciation.")
        else:
            dep_rows = []
            tot_monthly_dep = 0.0
            for _, r in assets_df.iterrows():
                cost = float(r["current_value"])
                salvage = float(r["salvage_value"] or 0.0)
                yrs = max(int(r["useful_years"] or 5), 1)
                ann_dep = max((cost - salvage) / yrs, 0.0)
                mon_dep = ann_dep / 12.0
                tot_monthly_dep += mon_dep
                dep_rows.append({"Asset": r["asset_name"], f"Cost ({curr})": cost, f"Salvage ({curr})": salvage, "Life (Yrs)": yrs, f"Annual Dep ({curr})": round(ann_dep, 2), f"Monthly Dep ({curr})": round(mon_dep, 2)})
            st.dataframe(pd.DataFrame(dep_rows), use_container_width=True, hide_index=True)
            c1, c2 = st.columns(2)
            c1.metric("Monthly Depreciation", f"{curr} {tot_monthly_dep:,.2f}")
            c2.metric("Annual Depreciation", f"{curr} {tot_monthly_dep * 12:,.2f}")
            if tot_monthly_dep > 0 and st.button("Post Monthly Depreciation Adjusting Entry", type="primary"):
                with engine.begin() as conn:
                    conn.execute(text("INSERT INTO journal_entries (company_name, entry_date, statement, debit_account, debit_type, credit_account, credit_type, amount, is_adjusting) VALUES (:c, :dt, :st, 'Depreciation Expense', 'Expense', 'Accumulated Depreciation', 'Asset', :amt, 1)"), {"c": active_company, "dt": str(datetime.date.today()), "st": "Monthly Straight-Line Asset Depreciation", "amt": round(tot_monthly_dep, 2)})
                log_audit(engine, active_company, st.session_state.username, "Depreciation Entry", f"Posted {curr} {tot_monthly_dep:,.2f}")
                st.success("Adjusting entry posted to Adjusted Trial Balance.")

elif page == "Receivables & POS":
    render_page_header(f"Receivables, POS Sales & Credit - {active_company}", "Create connected POS sales, track credit risk grades, and generate PDF invoices.")
    tab_pos, tab_r, tab_cred, tab_inv = st.tabs(["Connected POS Sale", "Customer Receivables", "Credit Score & Aging", "Quick Invoice"])
    with tab_pos:
        render_connected_pos_tab(engine, active_company, curr, st.session_state.username, inv_df, build_pdf, log_audit)
    with tab_r:
        with st.form("add_rec_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            c_name = c1.text_input("Customer Name")
            c_due = c2.number_input(f"Amount Due ({curr})", min_value=0.0, step=1000.0)
            if st.form_submit_button("Save Receivable", type="primary") and c_name:
                with engine.begin() as conn:
                    conn.execute(text("INSERT INTO receivables (company_name, customer_name, balance_due) VALUES (:c, :n, :d)"), {"c": active_company, "n": c_name, "d": c_due})
                log_audit(engine, active_company, st.session_state.username, "Added Receivable", f"{c_name} ({curr} {c_due:,.0f})")
                st.rerun()
        render_editable_table(receivables_df, "receivables")
    with tab_cred:
        render_credit_scoring_tab(engine, active_company, receivables_df)
    with tab_inv:
        if receivables_df.empty:
            st.info("Add a customer receivable first.")
        else:
            cust = st.selectbox("Customer", receivables_df["customer_name"].tolist())
            amt = float(receivables_df[receivables_df["customer_name"] == cust]["balance_due"].sum())
            inv_txt = f"INVOICE - {active_company}\nDate: {datetime.date.today()}\nBill To: {cust}\nAmount Due: {curr} {amt:,.0f}\nStatus: UNPAID"
            st.code(inv_txt)
            st.download_button("Download Invoice (PDF)", build_pdf(f"Invoice - {cust}", active_company, inv_txt.split("\n")), f"Invoice_{cust}.pdf", "application/pdf")

elif page == "Inventory":
    render_page_header(f"Inventory Management - {active_company}", "Track stock levels, unit costs, and total inventory valuation.")
    tab_stock, tab_add = st.tabs(["Stock Register", "Add New Stock"])
    with tab_stock:
        render_editable_table(inv_df, "inventory", readonly_cols=["id", "total_value"])
    with tab_add:
        with st.form("add_item_form", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            name = c1.text_input("Item Name")
            qty = c2.number_input("Quantity", min_value=1, step=1)
            cost = c3.number_input(f"Unit Cost ({curr})", min_value=0.0, step=100.0)
            if st.form_submit_button("Add Stock", type="primary") and name:
                with engine.begin() as conn:
                    conn.execute(text("INSERT INTO inventory (company_name, item_name, quantity, unit_cost, total_value) VALUES (:comp, :n, :q, :c, :t)"), {"comp": active_company, "n": name, "q": qty, "c": cost, "t": qty * cost})
                log_audit(engine, active_company, st.session_state.username, "Added Stock", f"{name} x{qty}")
                st.rerun()

elif page == "Accounts Payable":
    render_page_header(f"Accounts Payable - {active_company}", "Monitor unpaid vendor invoices, recurring bills, and payment due dates.")
    tab_bills, tab_new_bill, tab_rec_bill = st.tabs(["Unpaid Bills", "Record New Bill", "Recurring Monthly Bills"])
    with tab_bills:
        render_editable_table(payables_df, "payables")
    with tab_new_bill:
        with st.form("add_bill_form", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            vendor = c1.text_input("Vendor Name")
            amount = c2.number_input(f"Amount Due ({curr})", min_value=0.0, step=500.0)
            due_date = c3.date_input("Due Date")
            if st.form_submit_button("Save Bill", type="primary") and vendor:
                with engine.begin() as conn:
                    conn.execute(text("INSERT INTO payables (company_name, vendor_name, amount_due, due_date, status) VALUES (:c, :v, :a, :d, 'Unpaid')"), {"c": active_company, "v": vendor, "a": amount, "d": str(due_date)})
                log_audit(engine, active_company, st.session_state.username, "Added Bill", f"{vendor} ({curr} {amount:,.0f})")
                st.rerun()
    with tab_rec_bill:
        render_recurring_bills_tab(engine, active_company, curr, st.session_state.username, log_audit)

elif page == "Staff & Payroll":
    render_page_header(f"Staff & Payroll - {active_company}", "Manage employee directory, roles, and monthly payroll commitments.")
    tab_staff, tab_add_staff = st.tabs(["Employee Roster", "Add Employee"])
    with tab_staff:
        render_editable_table(payroll_df, "payroll")
    with tab_add_staff:
        with st.form("add_employee_form", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            emp_name = c1.text_input("Employee Name")
            role = c2.text_input("Role")
            salary = c3.number_input(f"Monthly Salary ({curr})", min_value=0.0, step=5000.0)
            if st.form_submit_button("Add Staff", type="primary") and emp_name:
                with engine.begin() as conn:
                    conn.execute(text("INSERT INTO payroll (company_name, emp_name, role, monthly_salary) VALUES (:c, :n, :r, :s)"), {"c": active_company, "n": emp_name, "r": role, "s": salary})
                log_audit(engine, active_company, st.session_state.username, "Added Staff", f"{emp_name} ({role})")
                st.rerun()

elif page == "Cash Flow Forecast":
    render_page_header(f"Cash Flow Forecast - {active_company}", "Project 30-day, 90-day, and annual net cash runway against business targets.")
    net_30 = receivables - (payables + monthly_payroll)
    c1, c2, c3 = st.columns(3)
    c1.metric("30-Day Net Cash", f"{curr} {net_30:,.0f}")
    c2.metric("90-Day Projection", f"{curr} {net_30 * 3:,.0f}")
    c3.metric("1-Year Run Rate", f"{curr} {net_30 * 12:,.0f}")
    goal = st.number_input(f"Target Net Worth Goal ({curr})", value=10000000, step=500000)
    total_wealth = assets + receivables + inv_value - payables
    st.progress(min(max(total_wealth / goal, 0.0), 1.0) if goal > 0 else 0.0)

elif page == "Tax, Zakat & Audit":
    render_page_header(f"Tax, Zakat & AI Fraud Auditor - {active_company}", "Automated tax & Zakat estimates, forensic fraud detection, and staff activity logs.")
    audit_df = load_table("SELECT timestamp, username, action, details FROM audit_logs WHERE company_name=:c ORDER BY id DESC LIMIT 100")
    render_ai_fraud_auditor(API_KEY, active_company, curr, journal_df, payables_df, payroll_df, inv_df, audit_df)
    st.divider()
    render_tax_and_audit_page(engine, active_company, curr, assets, receivables, inv_value, payables, journal_df)
if page == "Accounting Cycle":
    from closing_module import render_closing_and_post_closing
    render_closing_and_post_closing(engine, active_company, curr)
if page == "Assets & Depreciation":
    from legal_insurance_module import render_legal_and_insurance
    render_legal_and_insurance(engine, active_company, curr)
if page == "Inventory":
    from smart_ops_module import render_inventory_intelligence
    render_inventory_intelligence(engine, active_company, curr)

if page == "Accounts Payable":
    from smart_ops_module import render_payables_intelligence
    render_payables_intelligence(engine, active_company, curr)

if page == "Staff & Payroll":
    from smart_ops_module import render_payroll_intelligence
    render_payroll_intelligence(engine, active_company, curr)
if page in ["Cash Flow Forecast", "Tax, Zakat & Audit"]:
    from forecast_backup_module import render_forecast_and_backup
    render_forecast_and_backup(engine, active_company, curr)
if page in ["Assets & Depreciation", "Tax, Zakat & Audit"]:
    from vault_and_roles_module import render_document_vault_and_roles
    render_document_vault_and_roles(engine, active_company, st.session_state.username, st.session_state.role)
if page == "Accounting Cycle":
    from voice_accounting_module import render_voice_entry_box
    render_voice_entry_box(engine, active_company, curr)
if page in ["Accounting Cycle", "Executive Overview"]:
    from advanced_financial_engine import render_deep_cashflow_and_health
    render_deep_cashflow_and_health(engine, active_company, curr)
if page in ["Staff & Payroll", "Accounting Cycle"]:
    from enterprise_100_scale import render_enterprise_100_controls
    render_enterprise_100_controls(engine, active_company, st.session_state.username, st.session_state.role, curr)
if page == "Receivables & POS":
    from market_ready_module import render_khata_whatsapp_and_thermal
    render_khata_whatsapp_and_thermal(engine, active_company, curr)

if page == "Inventory":
    from market_ready_module import render_barcode_and_batch_expiry
    render_barcode_and_batch_expiry(engine, active_company, curr)
