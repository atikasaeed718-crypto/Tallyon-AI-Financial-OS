import datetime
import pandas as pd
import streamlit as st
from sqlalchemy import text

def render_recurring_bills_tab(engine, active_company, curr, username, log_audit_fn):
    st.subheader("Recurring Monthly Bills & Subscriptions")
    st.caption("Set up fixed monthly expenses (Rent, Internet, Software, Utilities) and generate upcoming bills in one click.")

    with engine.begin() as conn:
        pk = "SERIAL PRIMARY KEY" if "postgresql" in str(engine.url) else "INTEGER PRIMARY KEY AUTOINCREMENT"
        conn.execute(text(f"""
            CREATE TABLE IF NOT EXISTS recurring_bills (
                id {pk},
                company_name TEXT,
                vendor_name TEXT,
                amount REAL,
                day_of_month INTEGER
            )
        """))

    with st.form("add_recurring_form", clear_on_submit=True):
        c1, c2, c3 = st.columns([2, 1.2, 1])
        v_name = c1.text_input("Recurring Vendor / Expense", placeholder="e.g., Warehouse Rent, Fiber Internet")
        v_amt = c2.number_input(f"Monthly Amount ({curr})", min_value=0.0, step=1000.0)
        v_day = c3.number_input("Due Day of Month (1-28)", min_value=1, max_value=28, value=5, step=1)
        if st.form_submit_button("Save Recurring Rule", type="primary") and v_name:
            with engine.begin() as conn:
                conn.execute(
                    text("INSERT INTO recurring_bills (company_name, vendor_name, amount, day_of_month) VALUES (:c, :v, :a, :d)"),
                    {"c": active_company, "v": v_name.strip(), "a": v_amt, "d": int(v_day)}
                )
            log_audit_fn(engine, active_company, username, "Added Recurring Bill", f"{v_name} ({curr} {v_amt:,.0f}/mo)")
            st.rerun()

    rec_df = pd.read_sql_query(text("SELECT id, vendor_name, amount, day_of_month FROM recurring_bills WHERE company_name=:c"), engine, params={"c": active_company})

    if rec_df.empty:
        st.info(f"No recurring monthly bills configured for {active_company}.")
    else:
        disp = rec_df.copy()
        disp.columns = ["ID", "Vendor / Expense", f"Monthly Amount ({curr})", "Billing Day"]
        st.dataframe(disp, use_container_width=True, hide_index=True)

        c_gen, c_del = st.columns([1.5, 2])
        if c_gen.button("Generate This Month's Bills to Accounts Payable", type="primary", use_container_width=True):
            today = datetime.date.today()
            with engine.begin() as conn:
                for _, r in rec_df.iterrows():
                    due_dt = datetime.date(today.year, today.month, int(r["day_of_month"]))
                    conn.execute(
                        text("INSERT INTO payables (company_name, vendor_name, amount_due, due_date, status) VALUES (:c, :v, :a, :d, 'Unpaid')"),
                        {"c": active_company, "v": f"{r['vendor_name']} (Monthly)", "a": float(r["amount"]), "d": str(due_dt)}
                    )
            log_audit_fn(engine, active_company, username, "Generated Recurring Bills", f"Created {len(rec_df)} bills for {today.strftime('%B %Y')}")
            st.success(f"Generated {len(rec_df)} bills into Unpaid Bills!")
            st.rerun()

        with c_del:
            d_col1, d_col2 = st.columns([1, 1])
            del_id = d_col1.number_input("Rule ID to Delete", min_value=1, step=1, label_visibility="collapsed")
            if d_col2.button("Delete Rule", use_container_width=True):
                with engine.begin() as conn:
                    conn.execute(text("DELETE FROM recurring_bills WHERE id=:id AND company_name=:c"), {"id": del_id, "c": active_company})
                st.rerun()

def render_profit_analytics(curr, journal_df):
    st.divider()
    st.subheader("Revenue vs. Expenses & Profit Margin")

    if journal_df.empty:
        st.info("Post transactions in the Accounting Cycle to unlock Revenue vs. Expense charts and Profit Margin metrics.")
        return

    rev = float(journal_df[journal_df["credit_type"] == "Revenue"]["amount"].sum())
    exp = float(journal_df[journal_df["debit_type"] == "Expense"]["amount"].sum())
    net_profit = rev - exp
    margin = (net_profit / rev * 100.0) if rev > 0 else 0.0

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Book Revenue", f"{curr} {rev:,.0f}")
    c2.metric("Total Book Expenses", f"{curr} {exp:,.0f}")
    c3.metric("Net Profit Margin", f"{margin:.1f}%", delta=f"{curr} {net_profit:,.0f} Profit")

    chart_df = pd.DataFrame({
        "Category": ["Total Revenue", "Total Expenses", "Net Profit"],
        "Amount": [rev, exp, max(net_profit, 0.0)]
    }).set_index("Category")
    st.bar_chart(chart_df)
