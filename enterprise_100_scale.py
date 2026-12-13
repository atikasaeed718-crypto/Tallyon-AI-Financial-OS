import streamlit as st
import pandas as pd
from sqlalchemy import text
from datetime import date

def init_enterprise_100_tables(engine):
    with engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS pending_approvals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company_name TEXT,
                department TEXT,
                submitted_by TEXT,
                description TEXT,
                debit_account TEXT,
                credit_account TEXT,
                amount REAL,
                status TEXT,
                created_at TEXT
            )
        """))

def render_enterprise_100_controls(engine, active_company, username="admin", role="Owner", curr="Rs"):
    init_enterprise_100_tables(engine)
    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

    with st.expander("100-Employee Scale: Maker-Checker Approvals & Bulk CSV Payroll", expanded=False):
        tab_app, tab_bulk = st.tabs(["Maker-Checker Expense Approvals", "100-Staff Bulk CSV Payroll & Departments"])

        # TAB 1: Maker-Checker Approval Workflow
        with tab_app:
            st.caption("For 100+ staff companies: Clerks submit expenses by department; Owners/Auditors approve before posting to the General Ledger.")
            with st.form("submit_approval_form", clear_on_submit=True):
                c1, c2, c3, c4 = st.columns(4)
                dept = c1.selectbox("Department", ["Operations", "Sales & Marketing", "IT & Engineering", "Logistics & Warehouse", "Admin & HR"])
                desc = c2.text_input("Expense / Bill Description", placeholder="e.g., Fleet Fuel / Server Hosting")
                d_acc = c3.text_input("Expense Account", value="Operating Expense")
                amt = c4.number_input(f"Amount ({curr})", min_value=0.0, step=5000.0)

                if st.form_submit_button("Submit for Manager Approval", use_container_width=True) and desc and amt > 0:
                    with engine.begin() as conn:
                        conn.execute(text("""
                            INSERT INTO pending_approvals
                            (company_name, department, submitted_by, description, debit_account, credit_account, amount, status, created_at)
                            VALUES (:c, :dp, :sb, :ds, :da, 'Cash', :am, 'Pending', :dt)
                        """), {
                            "c": active_company, "dp": dept, "sb": username,
                            "ds": desc, "da": d_acc, "am": amt, "dt": str(date.today())
                        })
                    st.success("Submitted to Approval Queue!")
                    st.rerun()

            with engine.connect() as conn:
                pend_df = pd.read_sql_query(
                    text("SELECT * FROM pending_approvals WHERE company_name = :c ORDER BY id DESC"),
                    conn, params={"c": active_company}
                )

            if pend_df.empty:
                st.info("No pending expense approvals.")
            else:
                st.dataframe(
                    pend_df[["id", "created_at", "department", "submitted_by", "description", "amount", "status"]],
                    use_container_width=True,
                    hide_index=True
                )
                waiting = pend_df[pend_df["status"] == "Pending"]
                if not waiting.empty and role in ["Owner", "Auditor"]:
                    sel_id = st.selectbox(
                        "Select Pending Request to Approve / Reject",
                        waiting["id"].tolist(),
                        format_func=lambda x: f"#{x} - {waiting[waiting['id'] == x]['department'].iloc[0]}: {waiting[waiting['id'] == x]['description'].iloc[0]} ({curr} {waiting[waiting['id'] == x]['amount'].iloc[0]:,.0f})"
                    )
                    b1, b2 = st.columns(2)
                    if b1.button("Approve & Post to Ledger", type="primary", use_container_width=True):
                        row_ok = waiting[waiting["id"] == sel_id].iloc[0]
                        with engine.begin() as conn:
                            conn.execute(text("UPDATE pending_approvals SET status = 'Approved' WHERE id = :id"), {"id": sel_id})
                            conn.execute(text("""
                                INSERT INTO journal_entries
                                (company_name, entry_date, statement, debit_account, debit_type, credit_account, credit_type, amount, is_adjusting)
                                VALUES (:c, :dt, :st, :da, 'Expense', :ca, 'Asset', :am, 0)
                            """), {
                                "c": active_company,
                                "dt": str(date.today()),
                                "st": f"[{row_ok['department']}] {row_ok['description']} (Approved by {username})",
                                "da": row_ok["debit_account"],
                                "ca": row_ok["credit_account"],
                                "am": float(row_ok["amount"])
                            })
                        st.success("Approved and posted to General Ledger!")
                        st.rerun()

                    if b2.button("Reject Request", use_container_width=True):
                        with engine.begin() as conn:
                            conn.execute(text("UPDATE pending_approvals SET status = 'Rejected' WHERE id = :id"), {"id": sel_id})
                        st.warning("Request rejected.")
                        st.rerun()

        # TAB 2: Bulk CSV Payroll Import for 100+ Employees
        with tab_bulk:
            st.caption("Upload a CSV sheet to import 100+ employees and calculate department payroll budgets in seconds.")
            sample_csv = "emp_name,department,role,monthly_salary\nAli Raza,Sales,Regional Manager,120000\nHina Tariq,IT,Backend Developer,140000\nZainab Malik,Operations,Logistics Lead,95000\n"
            st.download_button(
                "Download 100-Staff CSV Template",
                data=sample_csv,
                file_name="Tallyon_Bulk_Staff_Template.csv",
                mime="text/csv"
            )

            csv_file = st.file_uploader("Upload Completed Staff CSV", type=["csv"])
            if csv_file is not None:
                try:
                    up_df = pd.read_csv(csv_file)
                    st.dataframe(up_df.head(10), use_container_width=True, hide_index=True)

                    if "department" in up_df.columns and "monthly_salary" in up_df.columns:
                        dept_summary = up_df.groupby("department")["monthly_salary"].agg(["count", "sum"]).reset_index()
                        dept_summary.columns = ["Department", "Headcount", f"Monthly Cost ({curr})"]
                        st.write("**Departmental Cost Breakdown:**")
                        st.dataframe(dept_summary, use_container_width=True, hide_index=True)

                    if st.button(f"Import All {len(up_df)} Employees into Payroll", type="primary", use_container_width=True):
                        with engine.begin() as conn:
                            for _, emp in up_df.iterrows():
                                role_label = f"{emp.get('department', 'General')} - {emp.get('role', 'Staff')}"
                                conn.execute(text("""
                                    INSERT INTO payroll (company_name, emp_name, role, monthly_salary)
                                    VALUES (:c, :en, :rl, :ms)
                                """), {
                                    "c": active_company,
                                    "en": str(emp["emp_name"]),
                                    "rl": role_label,
                                    "ms": float(emp["monthly_salary"])
                                })
                        st.success(f"Successfully imported {len(up_df)} employees!")
                        st.rerun()
                except Exception as e:
                    st.error(f"Could not read CSV: {e}")
