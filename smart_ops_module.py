import streamlit as st
import pandas as pd
from sqlalchemy import text
from datetime import date, datetime
from fpdf import FPDF


def init_smart_ops_tables(engine):
    with engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS inventory_audits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company_name TEXT,
                item_name TEXT,
                system_qty REAL,
                physical_qty REAL,
                variance_qty REAL,
                loss_value REAL,
                audit_date TEXT,
                status_flag TEXT
            )
        """))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS supplier_rankings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company_name TEXT,
                vendor_name TEXT,
                priority_tier TEXT,
                reliability_score INTEGER,
                payment_terms TEXT
            )
        """))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS payroll_adjustments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company_name TEXT,
                emp_name TEXT,
                bonus_amount REAL,
                leaves_taken INTEGER,
                leave_deduction REAL,
                month_label TEXT
            )
        """))


def render_inventory_intelligence(engine, active_company, curr="Rs"):
    init_smart_ops_tables(engine)
    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

    with st.expander("Inventory Risk, Dead Stock & Theft / Shrinkage Audit", expanded=False):
        tab_risk, tab_theft = st.tabs(["Slow-Moving & Dead Stock Risk", "Physical Count & Theft Alert"])

        with engine.connect() as conn:
            inv_df = pd.read_sql_query(
                text("SELECT item_name, quantity, unit_cost, total_value FROM inventory WHERE company_name = :c"),
                conn, params={"c": active_company}
            )

        with tab_risk:
            if inv_df.empty:
                st.info("Add inventory items above to run slow-moving & dead stock diagnostics.")
            else:
                risk_rows = []
                dead_val = 0.0
                for _, r in inv_df.iterrows():
                    qty = float(r["quantity"])
                    val = float(r["total_value"])
                    if qty == 0:
                        status = "Out of Stock (Reorder Now)"
                    elif qty >= 20 and val >= 500000:
                        status = "High Capital Tie-Up (Slow-Moving Risk)"
                        dead_val += val
                    elif qty <= 5:
                        status = "Low Stock Warning"
                    else:
                        status = "Healthy Turnover"
                    risk_rows.append({
                        "Item": r["item_name"],
                        "Stock Qty": qty,
                        f"Total Value ({curr})": val,
                        "Risk Classification": status
                    })
                st.metric("Capital Tied in Slow-Moving Stock", f"{curr} {dead_val:,.0f}")
                st.dataframe(pd.DataFrame(risk_rows), use_container_width=True, hide_index=True)

        with tab_theft:
            if inv_df.empty:
                st.info("No stock items available for physical audit yet.")
            else:
                with st.form("shrinkage_audit_form", clear_on_submit=True):
                    c1, c2 = st.columns(2)
                    sel_item = c1.selectbox("Select Stock Item", inv_df["item_name"].tolist())
                    phys_qty = c2.number_input("Actual Physical Count on Shelf", min_value=0.0, step=1.0)
                    if st.form_submit_button("Verify Physical Count", use_container_width=True):
                        row_match = inv_df[inv_df["item_name"] == sel_item].iloc[0]
                        sys_qty = float(row_match["quantity"])
                        u_cost = float(row_match["unit_cost"])
                        diff = phys_qty - sys_qty
                        loss = abs(diff) * u_cost if diff < 0 else 0.0
                        flag = "THEFT / MISSING STOCK ALERT" if diff < 0 else ("Surplus Found" if diff > 0 else "Matched 100%")

                        with engine.begin() as conn:
                            conn.execute(text("""
                                INSERT INTO inventory_audits
                                (company_name, item_name, system_qty, physical_qty, variance_qty, loss_value, audit_date, status_flag)
                                VALUES (:c, :it, :sq, :pq, :vq, :lv, :dt, :fl)
                            """), {
                                "c": active_company, "it": sel_item, "sq": sys_qty,
                                "pq": phys_qty, "vq": diff, "lv": loss,
                                "dt": str(date.today()), "fl": flag
                            })
                        if diff < 0:
                            st.error(f"ALERT: {abs(diff):.0f} units missing for '{sel_item}' (Loss: {curr} {loss:,.0f})!")
                        else:
                            st.success(f"Audit logged for '{sel_item}': {flag}")
                        st.rerun()

                with engine.connect() as conn:
                    aud_df = pd.read_sql_query(
                        text("SELECT audit_date AS Date, item_name AS Item, system_qty AS 'System Qty', physical_qty AS 'Physical Qty', variance_qty AS Variance, loss_value AS 'Loss Value', status_flag AS Status FROM inventory_audits WHERE company_name = :c ORDER BY id DESC"),
                        conn, params={"c": active_company}
                    )
                if not aud_df.empty:
                    st.dataframe(aud_df, use_container_width=True, hide_index=True)


def render_payables_intelligence(engine, active_company, curr="Rs"):
    init_smart_ops_tables(engine)
    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

    with st.expander("Supplier Ranking, Payment Priorities & Late Alerts", expanded=False):
        with engine.connect() as conn:
            pay_df = pd.read_sql_query(
                text("SELECT vendor_name, amount_due, due_date, status FROM payables WHERE company_name = :c"),
                conn, params={"c": active_company}
            )

        if not pay_df.empty:
            today_dt = date.today()
            for _, b in pay_df.iterrows():
                if str(b["status"]).lower() == "unpaid":
                    try:
                        dd = datetime.strptime(str(b["due_date"]), "%Y-%m-%d").date()
                        if dd < today_dt:
                            st.error(f"OVERDUE BILL: {b['vendor_name']} - {curr} {float(b['amount_due']):,.0f} was due on {b['due_date']}!")
                    except Exception:
                        pass

        with st.form("supplier_rank_form", clear_on_submit=True):
            s1, s2, s3, s4 = st.columns(4)
            v_name = s1.text_input("Supplier / Vendor Name", placeholder="e.g., LESCO / Main Wholesaler")
            p_tier = s2.selectbox("Payment Priority", ["1 - Critical (Utilities/Rent)", "2 - High (Core Stock)", "3 - Flexible (General)"])
            rel_score = s3.slider("Reliability Score", 1, 100, 85)
            terms = s4.text_input("Credit Terms", placeholder="e.g., Net 30 Days")

            if st.form_submit_button("Save Supplier Ranking", use_container_width=True) and v_name:
                with engine.begin() as conn:
                    conn.execute(text("""
                        INSERT INTO supplier_rankings (company_name, vendor_name, priority_tier, reliability_score, payment_terms)
                        VALUES (:c, :vn, :pt, :rs, :tm)
                    """), {"c": active_company, "vn": v_name, "pt": p_tier, "rs": rel_score, "tm": terms})
                st.success(f"Saved ranking for '{v_name}'.")
                st.rerun()

        with engine.connect() as conn:
            rank_df = pd.read_sql_query(
                text("SELECT vendor_name AS Supplier, priority_tier AS 'Payment Priority', reliability_score AS 'Score (/100)', payment_terms AS Terms FROM supplier_rankings WHERE company_name = :c ORDER BY priority_tier ASC"),
                conn, params={"c": active_company}
            )
        if not rank_df.empty:
            st.dataframe(rank_df, use_container_width=True, hide_index=True)
        else:
            st.info("Rank your suppliers above to prioritize outgoing cash flow.")
def generate_payroll_pdf(company_name, curr, rows, total_net):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=18)

    # Top Brand Banner
    pdf.set_fill_color(15, 23, 42)
    pdf.rect(0, 0, 210, 32, "F")
    pdf.set_fill_color(79, 70, 229)
    pdf.rect(0, 32, 210, 2, "F")

    pdf.set_xy(14, 8)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Arial", "B", 15)
    safe_comp = str(company_name).encode("latin-1", "replace").decode("latin-1")
    pdf.cell(120, 8, f"{safe_comp.upper()} - PAYROLL REGISTER", ln=False)
    pdf.set_font("Arial", "B", 9)
    pdf.set_text_color(199, 210, 254)
    pdf.cell(62, 8, "TALLYON HR & PAYROLL", ln=True, align="R")

    pdf.set_x(14)
    pdf.set_font("Arial", "", 9)
    pdf.set_text_color(203, 213, 225)
    pdf.cell(120, 6, f"Total Staff Paid: {len(rows)} Employees", ln=False)
    pdf.cell(62, 6, f"Disbursement Date: {date.today()}", ln=True, align="R")
    pdf.ln(14)

    # Table Header
    pdf.set_x(14)
    pdf.set_fill_color(30, 41, 59)
    pdf.set_text_color(255, 255, 255)
    pdf.set_draw_color(203, 213, 225)
    pdf.set_font("Arial", "B", 8.5)
    pdf.cell(48, 9, "  EMPLOYEE NAME", border=1, fill=True)
    pdf.cell(32, 9, f"BASE ({curr})  ", border=1, fill=True, align="R")
    pdf.cell(32, 9, f"BONUS (+)  ", border=1, fill=True, align="R")
    pdf.cell(32, 9, f"DEDUCTION (-)  ", border=1, fill=True, align="R")
    pdf.cell(38, 9, f"NET PAY ({curr})  ", border=1, fill=True, align="R")
    pdf.ln()

    pdf.set_font("Arial", "", 8.5)
    for i, r in enumerate(rows):
        pdf.set_fill_color(248, 250, 252) if i % 2 == 1 else pdf.set_fill_color(255, 255, 255)
        pdf.set_text_color(15, 23, 42)
        safe_emp = str(r["Employee"]).encode("latin-1", "replace").decode("latin-1")
        pdf.set_x(14)
        pdf.cell(48, 8, f"  {safe_emp}", border="LRB", fill=True)
        pdf.cell(32, 8, f"{r['Base Salary']:,.0f}  ", border="LRB", fill=True, align="R")
        pdf.cell(32, 8, f"{r['Bonus']:,.0f}  ", border="LRB", fill=True, align="R")
        pdf.cell(32, 8, f"{r['Leave Deduction']:,.0f}  ", border="LRB", fill=True, align="R")
        pdf.set_font("Arial", "B", 8.5)
        pdf.cell(38, 8, f"{r['Net Payout']:,.0f}  ", border="LRB", fill=True, align="R")
        pdf.set_font("Arial", "", 8.5)
        pdf.ln()

    # Total Bar
    pdf.set_x(14)
    pdf.set_font("Arial", "B", 9.5)
    pdf.set_fill_color(238, 242, 255)
    pdf.set_text_color(55, 48, 163)
    pdf.cell(144, 9, "  TOTAL NET PAYROLL DISBURSEMENT", border=1, fill=True)
    pdf.cell(38, 9, f"{curr} {total_net:,.0f}  ", border=1, fill=True, align="R")
    pdf.ln(18)

    # Signature Line
    sig_y = pdf.get_y()
    pdf.set_draw_color(148, 163, 184)
    pdf.line(14, sig_y, 78, sig_y)
    pdf.line(132, sig_y, 196, sig_y)
    pdf.set_xy(14, sig_y + 2)
    pdf.set_font("Arial", "", 8)
    pdf.set_text_color(100, 116, 139)
    pdf.cell(64, 5, "HR / Payroll Officer Signature", ln=False)
    pdf.set_x(132)
    pdf.cell(64, 5, "Authorized Director Signature", ln=True, align="R")

    return bytes(pdf.output())



def render_payroll_intelligence(engine, active_company, curr="Rs"):
    init_smart_ops_tables(engine)
    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

    with st.expander("Bonuses, Leave Management & Monthly Payroll PDF Report", expanded=False):
        with engine.connect() as conn:
            emp_df = pd.read_sql_query(
                text("SELECT emp_name, role, monthly_salary FROM payroll WHERE company_name = :c"),
                conn, params={"c": active_company}
            )

        if emp_df.empty:
            st.info("Add staff members above first to track bonuses, leaves, and net payouts.")
            return

        with st.form("payroll_bonus_leave_form", clear_on_submit=True):
            p1, p2, p3, p4 = st.columns(4)
            sel_emp = p1.selectbox("Employee", emp_df["emp_name"].tolist())
            bonus = p2.number_input(f"Performance Bonus ({curr})", min_value=0.0, step=2000.0)
            leaves = p3.number_input("Unpaid Leaves (Days)", min_value=0, max_value=31, step=1)
            m_lbl = p4.text_input("Payroll Month", value=date.today().strftime("%B %Y"))

            if st.form_submit_button("Apply Bonus & Leave Adjustment", use_container_width=True):
                base_sal = float(emp_df[emp_df["emp_name"] == sel_emp]["monthly_salary"].iloc[0])
                per_day = base_sal / 30.0
                ded = round(leaves * per_day, 2)
                with engine.begin() as conn:
                    conn.execute(text("""
                        INSERT INTO payroll_adjustments
                        (company_name, emp_name, bonus_amount, leaves_taken, leave_deduction, month_label)
                        VALUES (:c, :en, :bn, :lv, :ld, :ml)
                    """), {"c": active_company, "en": sel_emp, "bn": bonus, "lv": leaves, "ld": ded, "ml": m_lbl})
                st.success(f"Updated bonus & leave record for {sel_emp}.")
                st.rerun()

        with engine.connect() as conn:
            adj_df = pd.read_sql_query(
                text("SELECT emp_name, SUM(bonus_amount) AS total_bonus, SUM(leaves_taken) AS total_leaves, SUM(leave_deduction) AS total_ded FROM payroll_adjustments WHERE company_name = :c GROUP BY emp_name"),
                conn, params={"c": active_company}
            )

        merged = pd.merge(emp_df, adj_df, on="emp_name", how="left").fillna(0)
        final_rows = []
        tot_net = 0.0
        for _, m in merged.iterrows():
            base = float(m["monthly_salary"])
            bn = float(m["total_bonus"])
            ded = float(m["total_ded"])
            net = max(0.0, base + bn - ded)
            tot_net += net
            final_rows.append({
                "Employee": m["emp_name"],
                "Role": m["role"],
                "Base Salary": base,
                "Bonus": bn,
                "Leaves (Days)": int(m["total_leaves"]),
                "Leave Deduction": round(ded, 0),
                "Net Payout": round(net, 0)
            })

        st.metric("Total Adjusted Net Payroll", f"{curr} {tot_net:,.0f}")
        st.dataframe(pd.DataFrame(final_rows), use_container_width=True, hide_index=True)

        pdf_bytes = generate_payroll_pdf(active_company, curr, final_rows, tot_net)
        st.download_button(
            label="Download Monthly Payroll Sheet (PDF)",
            data=pdf_bytes,
            file_name=f"{active_company.replace(' ', '_')}_Payroll_Report_{date.today()}.pdf",
            mime="application/pdf",
            type="primary",
            use_container_width=True
        )
