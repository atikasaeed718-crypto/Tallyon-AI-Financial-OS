import streamlit as st
import pandas as pd
from sqlalchemy import text
from datetime import date
import os


def render_forecast_and_backup(engine, active_company, curr="Rs"):
    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

    with st.expander("30 / 90 / 365-Day Revenue & Expense Projections + Auto-Backup", expanded=False):
        tab_proj, tab_bonus, tab_bak = st.tabs([
            "30 / 90 / 365-Day Projections",
            "AI Bonus Pool Advisor",
            "Database Backup"
        ])

        with engine.connect() as conn:
            j_df = pd.read_sql_query(
                text("SELECT debit_type, credit_type, amount FROM journal_entries WHERE company_name = :c"),
                conn, params={"c": active_company}
            )
            emp_df = pd.read_sql_query(
                text("SELECT emp_name, role, monthly_salary FROM payroll WHERE company_name = :c"),
                conn, params={"c": active_company}
            )

        monthly_rev = float(j_df[j_df["credit_type"] == "Revenue"]["amount"].sum()) if not j_df.empty else 0.0
        monthly_exp = float(j_df[j_df["debit_type"] == "Expense"]["amount"].sum()) if not j_df.empty else 0.0
        net_profit = monthly_rev - monthly_exp

        # TAB 1: 30 / 90 / 365-Day Forecast
        with tab_proj:
            growth_pct = st.slider("Expected Monthly Growth Rate (%)", -20, 50, 5)
            g = 1 + (growth_pct / 100.0)

            proj_data = [
                {
                    "Horizon": "30 Days (1 Month)",
                    f"Projected Revenue ({curr})": round(monthly_rev * g, 0),
                    f"Projected Expenses ({curr})": round(monthly_exp * (1 + max(0, growth_pct) / 200.0), 0),
                    f"Net Cash Gain ({curr})": round((monthly_rev * g) - (monthly_exp * (1 + max(0, growth_pct) / 200.0)), 0)
                },
                {
                    "Horizon": "90 Days (1 Quarter)",
                    f"Projected Revenue ({curr})": round(monthly_rev * 3 * (g ** 1.5), 0),
                    f"Projected Expenses ({curr})": round(monthly_exp * 3 * (1 + max(0, growth_pct) / 150.0), 0),
                    f"Net Cash Gain ({curr})": round((monthly_rev * 3 * (g ** 1.5)) - (monthly_exp * 3 * (1 + max(0, growth_pct) / 150.0)), 0)
                },
                {
                    "Horizon": "365 Days (1 Year)",
                    f"Projected Revenue ({curr})": round(monthly_rev * 12 * (g ** 3), 0),
                    f"Projected Expenses ({curr})": round(monthly_exp * 12 * (1 + max(0, growth_pct) / 100.0), 0),
                    f"Net Cash Gain ({curr})": round((monthly_rev * 12 * (g ** 3)) - (monthly_exp * 12 * (1 + max(0, growth_pct) / 100.0)), 0)
                }
            ]
            st.dataframe(pd.DataFrame(proj_data), use_container_width=True, hide_index=True)

        # TAB 2: AI Smart Bonus Pool Advisor
        with tab_bonus:
            if emp_df.empty:
                st.info("Add staff members in Staff & Payroll to calculate AI bonus recommendations.")
            elif net_profit <= 0:
                st.warning(f"Current Net Profit is {curr} {net_profit:,.0f}. AI recommends pausing bonuses until operating profit turns positive.")
            else:
                share_pct = st.slider("Profit-Sharing Pool (% of Net Profit)", 5, 25, 10)
                bonus_pool = net_profit * (share_pct / 100.0)
                total_sal = float(emp_df["monthly_salary"].sum())

                st.metric("Recommended Safe Bonus Pool", f"{curr} {bonus_pool:,.0f} (from {curr} {net_profit:,.0f} Net Profit)")
                rec_rows = []
                for _, e in emp_df.iterrows():
                    weight = (float(e["monthly_salary"]) / total_sal) if total_sal > 0 else (1.0 / len(emp_df))
                    rec_rows.append({
                        "Employee": e["emp_name"],
                        "Role": e["role"],
                        "Base Salary": float(e["monthly_salary"]),
                        f"AI Suggested Bonus ({curr})": round(bonus_pool * weight, 0)
                    })
                st.dataframe(pd.DataFrame(rec_rows), use_container_width=True, hide_index=True)

        # TAB 3: One-Click Auto-Backup
        with tab_bak:
            st.write("Download a complete snapshot of your SQLite accounting database for safekeeping.")
            db_candidates = ["afos.db", "tallyon.db", "accounting.db"]
            found_db = next((f for f in db_candidates if os.path.exists(f)), None)

            if found_db:
                with open(found_db, "rb") as f:
                    db_bytes = f.read()
                st.download_button(
                    label=f"Download Full Database Backup ({found_db})",
                    data=db_bytes,
                    file_name=f"Tallyon_Backup_{date.today()}.db",
                    mime="application/octet-stream",
                    type="primary",
                    use_container_width=True
                )
            else:
                st.info("Database file will appear here once transactions are saved locally.")
