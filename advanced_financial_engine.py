import streamlit as st
import pandas as pd
from sqlalchemy import text

def render_deep_cashflow_and_health(engine, active_company, curr="Rs"):
    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

    with st.expander("CPA Indirect Cash Flow Statement & 4-Pillar Financial Health Score", expanded=False):
        tab_cf, tab_hs = st.tabs(["Indirect Cash Flow Statement", "4-Pillar Health Score Breakdown"])

        with engine.connect() as conn:
            j_df = pd.read_sql_query(
                text("SELECT debit_account, debit_type, credit_account, credit_type, amount FROM journal_entries WHERE company_name = :c"),
                conn, params={"c": active_company}
            )
            a_df = pd.read_sql_query(
                text("SELECT current_value, salvage_value, useful_years FROM assets WHERE company_name = :c"),
                conn, params={"c": active_company}
            )
            r_df = pd.read_sql_query(
                text("SELECT balance_due FROM receivables WHERE company_name = :c"),
                conn, params={"c": active_company}
            )
            i_df = pd.read_sql_query(
                text("SELECT total_value FROM inventory WHERE company_name = :c"),
                conn, params={"c": active_company}
            )
            p_df = pd.read_sql_query(
                text("SELECT amount_due, status FROM payables WHERE company_name = :c"),
                conn, params={"c": active_company}
            )

        # Core ledger totals
        rev = float(j_df[j_df["credit_type"] == "Revenue"]["amount"].sum()) if not j_df.empty else 0.0
        exp = float(j_df[j_df["debit_type"] == "Expense"]["amount"].sum()) if not j_df.empty else 0.0
        net_income = rev - exp

        cash_in = float(j_df[j_df["debit_account"].str.contains("Cash|Bank", case=False, na=False)]["amount"].sum()) if not j_df.empty else 0.0
        cash_out = float(j_df[j_df["credit_account"].str.contains("Cash|Bank", case=False, na=False)]["amount"].sum()) if not j_df.empty else 0.0
        cash_balance = max(0.0, cash_in - cash_out)

        owner_cap = float(j_df[j_df["credit_type"] == "Equity"]["amount"].sum()) if not j_df.empty else 0.0
        owner_draw = float(j_df[j_df["debit_account"].str.contains("Drawing|Withdrawal", case=False, na=False)]["amount"].sum()) if not j_df.empty else 0.0

        # Operational sub-ledger totals
        rec_due = float(r_df["balance_due"].sum()) if not r_df.empty else 0.0
        inv_val = float(i_df["total_value"].sum()) if not i_df.empty else 0.0
        pay_due = float(p_df[p_df["status"].str.lower() == "unpaid"]["amount_due"].sum()) if not p_df.empty else 0.0

        monthly_dep = 0.0
        fixed_assets = 0.0
        if not a_df.empty:
            fixed_assets = float(a_df["current_value"].sum())
            for _, r in a_df.iterrows():
                yrs = max(1, int(r["useful_years"]))
                monthly_dep += max(0.0, float(r["current_value"]) - float(r["salvage_value"])) / (yrs * 12.0)

        # TAB 1: Indirect Cash Flow Statement
        with tab_cf:
            operating_cf = net_income + monthly_dep - rec_due - inv_val + pay_due
            investing_cf = -fixed_assets
            financing_cf = owner_cap - owner_draw
            net_change = operating_cf + investing_cf + financing_cf

            cf_rows = [
                {"Section": "Operating Activities", "Line Item": "Net Income (Profit / Loss)", f"Amount ({curr})": round(net_income, 0)},
                {"Section": "Operating Activities", "Line Item": "(+) Non-Cash Monthly Depreciation", f"Amount ({curr})": round(monthly_dep, 0)},
                {"Section": "Operating Activities", "Line Item": "(-) Uncollected Customer Receivables", f"Amount ({curr})": round(-rec_due, 0)},
                {"Section": "Operating Activities", "Line Item": "(-) Cash Tied in Unsold Inventory", f"Amount ({curr})": round(-inv_val, 0)},
                {"Section": "Operating Activities", "Line Item": "(+) Unpaid Supplier Bills (Cash Retained)", f"Amount ({curr})": round(pay_due, 0)},
                {"Section": "Operating Activities", "Line Item": "Net Cash from Operating Activities", f"Amount ({curr})": round(operating_cf, 0)},
                {"Section": "Investing Activities", "Line Item": "(-) Capital Expenditure on Fixed Assets", f"Amount ({curr})": round(investing_cf, 0)},
                {"Section": "Financing Activities", "Line Item": "(+) Owner Capital / Equity Injections", f"Amount ({curr})": round(owner_cap, 0)},
                {"Section": "Financing Activities", "Line Item": "(-) Owner Drawings / Withdrawals", f"Amount ({curr})": round(-owner_draw, 0)},
                {"Section": "Summary", "Line Item": "Net Cash Position Impact", f"Amount ({curr})": round(net_change, 0)},
            ]

            c1, c2, c3 = st.columns(3)
            c1.metric("Operating Cash Flow", f"{curr} {operating_cf:,.0f}")
            c2.metric("Investing Cash Flow", f"{curr} {investing_cf:,.0f}")
            c3.metric("Financing Cash Flow", f"{curr} {financing_cf:,.0f}")
            st.dataframe(pd.DataFrame(cf_rows), use_container_width=True, hide_index=True)

        # TAB 2: 4-Pillar Financial Health Score (0 - 100)
        with tab_hs:
            current_assets = cash_balance + rec_due + inv_val
            current_liab = max(1.0, pay_due)
            current_ratio = current_assets / current_liab
            profit_margin = (net_income / rev * 100.0) if rev > 0 else 0.0
            runway_months = (cash_balance / exp) if exp > 0 else 12.0
            debt_to_asset = (pay_due / max(1.0, current_assets + fixed_assets)) * 100.0

            # Weighted scoring (25 pts each = 100 total)
            s_liq = min(25, round((min(current_ratio, 2.5) / 2.5) * 25))
            s_prof = min(25, max(0, round((min(profit_margin, 30.0) / 30.0) * 25)))
            s_run = min(25, round((min(runway_months, 6.0) / 6.0) * 25))
            s_solv = min(25, max(0, round(((100.0 - min(debt_to_asset, 100.0)) / 100.0) * 25)))
            total_score = s_liq + s_prof + s_run + s_solv

            st.metric("Composite CPA Health Score", f"{total_score} / 100")

            pillar_df = pd.DataFrame([
                {"Pillar": "1. Liquidity (Current Ratio)", "Actual Metric": f"{current_ratio:.2f}x", "Target Benchmark": ">= 2.00x", "Points Earned": f"{s_liq} / 25"},
                {"Pillar": "2. Profitability (Net Margin)", "Actual Metric": f"{profit_margin:.1f}%", "Target Benchmark": ">= 25.0%", "Points Earned": f"{s_prof} / 25"},
                {"Pillar": "3. Cash Runway (Months)", "Actual Metric": f"{runway_months:.1f} mos", "Target Benchmark": ">= 6.0 mos", "Points Earned": f"{s_run} / 25"},
                {"Pillar": "4. Solvency (Debt-to-Assets)", "Actual Metric": f"{debt_to_asset:.1f}%", "Target Benchmark": "<= 20.0%", "Points Earned": f"{s_solv} / 25"},
            ])
            st.dataframe(pillar_df, use_container_width=True, hide_index=True)
