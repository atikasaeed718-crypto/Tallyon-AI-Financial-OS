import streamlit as st
import pandas as pd
from sqlalchemy import text
from datetime import date, datetime


def init_legal_insurance_tables(engine):
    with engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS asset_legal_vault (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company_name TEXT,
                asset_name TEXT,
                asset_location TEXT,
                purchased_from TEXT,
                witness_1 TEXT,
                witness_2 TEXT,
                doc_registry_no TEXT,
                serial_no TEXT,
                purchase_date TEXT,
                warranty_expiry TEXT,
                replacement_cost REAL
            )
        """))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS insurance_policies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company_name TEXT,
                policy_no TEXT,
                provider_name TEXT,
                insured_item TEXT,
                coverage_amount REAL,
                annual_premium REAL,
                start_date TEXT,
                expiry_date TEXT,
                claims_notes TEXT
            )
        """))


def render_legal_and_insurance(engine, active_company, curr="Rs"):
    init_legal_insurance_tables(engine)
    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

    with st.expander("Legal Asset Vault, Replacement Reserves & Insurance Management", expanded=False):
        tab_legal, tab_reserve, tab_ins = st.tabs([
            "Legal & Witness Vault",
            "Replacement Reserve Planner",
            "Insurance & Prepaid Tracker"
        ])

        # TAB 1: Legal & Witness Records
        with tab_legal:
            with st.form("legal_asset_form", clear_on_submit=True):
                c1, c2, c3 = st.columns(3)
                a_name = c1.text_input("Asset / Property Name", placeholder="e.g., Commercial Plot / Delivery Van")
                a_loc = c2.text_input("Asset Location", placeholder="e.g., Main Boulevard, Lahore")
                a_vendor = c3.text_input("Purchased From", placeholder="e.g., Toyota Ravi Motors")

                c4, c5, c6 = st.columns(3)
                w1 = c4.text_input("Witness 1 (Name & CNIC)", placeholder="e.g., Usman Ali (35202-...)")
                w2 = c5.text_input("Witness 2 (Name & CNIC)", placeholder="e.g., Kamran Raza (35201-...)")
                reg_no = c6.text_input("Registry / Document No.", placeholder="e.g., REG-2026-8841")

                c7, c8, c9, c10 = st.columns(4)
                ser_no = c7.text_input("Serial / Chassis No.", placeholder="e.g., SN-994821")
                p_date = c8.date_input("Purchase Date", value=date.today())
                w_exp = c9.date_input("Warranty Expiry", value=date.today())
                rep_cost = c10.number_input(f"Replacement Cost ({curr})", min_value=0.0, step=10000.0)

                if st.form_submit_button("Save Legal & Ownership Record", use_container_width=True) and a_name:
                    with engine.begin() as conn:
                        conn.execute(text("""
                            INSERT INTO asset_legal_vault
                            (company_name, asset_name, asset_location, purchased_from, witness_1, witness_2,
                             doc_registry_no, serial_no, purchase_date, warranty_expiry, replacement_cost)
                            VALUES (:c, :an, :loc, :ven, :w1, :w2, :reg, :ser, :pd, :we, :rc)
                        """), {
                            "c": active_company, "an": a_name, "loc": a_loc, "ven": a_vendor,
                            "w1": w1, "w2": w2, "reg": reg_no, "ser": ser_no,
                            "pd": str(p_date), "we": str(w_exp), "rc": rep_cost
                        })
                    st.success(f"Legal & witness record saved for '{a_name}'.")
                    st.rerun()

            with engine.connect() as conn:
                legal_df = pd.read_sql_query(
                    text("SELECT asset_name AS Asset, asset_location AS Location, purchased_from AS Vendor, witness_1 AS 'Witness 1', witness_2 AS 'Witness 2', doc_registry_no AS 'Registry No.', serial_no AS 'Serial No.', warranty_expiry AS 'Warranty Expiry', replacement_cost AS 'Replacement Cost' FROM asset_legal_vault WHERE company_name = :c"),
                    conn, params={"c": active_company}
                )
            if not legal_df.empty:
                st.dataframe(legal_df, use_container_width=True, hide_index=True)
            else:
                st.info("No legal ownership or witness records saved yet.")

        # TAB 2: Monthly & Yearly Asset Replacement Reserve Planner
        with tab_reserve:
            with engine.connect() as conn:
                assets_main = pd.read_sql_query(
                    text("SELECT asset_name, current_value, salvage_value, useful_years FROM assets WHERE company_name = :c"),
                    conn, params={"c": active_company}
                )
            if assets_main.empty:
                st.info("Add assets above in the Asset Registry to calculate Monthly & Yearly Replacement Reserves.")
            else:
                res_rows = []
                tot_monthly = 0.0
                tot_yearly = 0.0
                for _, r in assets_main.iterrows():
                    yrs = max(1, int(r["useful_years"]))
                    net_cost = max(0.0, float(r["current_value"]) - float(r["salvage_value"]))
                    yearly_res = net_cost / yrs
                    monthly_res = yearly_res / 12.0
                    tot_yearly += yearly_res
                    tot_monthly += monthly_res
                    res_rows.append({
                        "Asset": r["asset_name"],
                        "Depreciable Base": net_cost,
                        "Useful Life (Yrs)": yrs,
                        f"Monthly Reserve ({curr})": round(monthly_res, 2),
                        f"Yearly Reserve ({curr})": round(yearly_res, 2)
                    })

                m1, m2 = st.columns(2)
                m1.metric("Recommended Monthly Sinking Fund", f"{curr} {tot_monthly:,.0f} / mo")
                m2.metric("Recommended Yearly Replacement Reserve", f"{curr} {tot_yearly:,.0f} / yr")
                st.dataframe(pd.DataFrame(res_rows), use_container_width=True, hide_index=True)

        # TAB 3: Insurance Management & Prepaid Allocation
        with tab_ins:
            with st.form("insurance_form", clear_on_submit=True):
                i1, i2, i3 = st.columns(3)
                pol_no = i1.text_input("Policy Number", placeholder="e.g., EFU-99201")
                prov = i2.text_input("Insurance Provider", placeholder="e.g., Jubilee / EFU General")
                item = i3.text_input("Covered Asset / Risk", placeholder="e.g., Delivery Van & Warehouse")

                i4, i5, i6, i7 = st.columns(4)
                cov = i4.number_input(f"Coverage Amount ({curr})", min_value=0.0, step=50000.0)
                prem = i5.number_input(f"Annual Premium ({curr})", min_value=0.0, step=5000.0)
                s_dt = i6.date_input("Policy Start Date", value=date.today())
                e_dt = i7.date_input("Policy Expiry Date", value=date.today())

                claims = st.text_input("Claims Record / Policy Notes", placeholder="e.g., Zero claims filed; comprehensive coverage")

                if st.form_submit_button("Save Insurance Policy", use_container_width=True) and pol_no:
                    with engine.begin() as conn:
                        conn.execute(text("""
                            INSERT INTO insurance_policies
                            (company_name, policy_no, provider_name, insured_item, coverage_amount,
                             annual_premium, start_date, expiry_date, claims_notes)
                            VALUES (:c, :pn, :pr, :it, :cov, :prem, :sd, :ed, :cl)
                        """), {
                            "c": active_company, "pn": pol_no, "pr": prov, "it": item,
                            "cov": cov, "prem": prem, "sd": str(s_dt), "ed": str(e_dt), "cl": claims
                        })
                    st.success(f"Insurance policy '{pol_no}' added.")
                    st.rerun()

            with engine.connect() as conn:
                ins_df = pd.read_sql_query(
                    text("SELECT * FROM insurance_policies WHERE company_name = :c"),
                    conn, params={"c": active_company}
                )

            if not ins_df.empty:
                today_dt = date.today()
                total_prepaid = 0.0
                monthly_exp = 0.0
                display_ins = []

                for _, p in ins_df.iterrows():
                    try:
                        exp_d = datetime.strptime(str(p["expiry_date"]), "%Y-%m-%d").date()
                        days_left = (exp_d - today_dt).days
                    except Exception:
                        days_left = 365

                    if days_left < 0:
                        st.error(f"EXPIRED POLICY: {p['policy_no']} ({p['insured_item']}) expired {abs(days_left)} days ago!")
                    elif days_left <= 30:
                        st.warning(f"EXPIRING SOON: Policy {p['policy_no']} ({p['insured_item']}) expires in {days_left} days.")

                    ann_prem = float(p["annual_premium"])
                    m_alloc = ann_prem / 12.0
                    prepaid_rem = max(0.0, min(ann_prem, ann_prem * (days_left / 365.0)))
                    total_prepaid += prepaid_rem
                    monthly_exp += m_alloc

                    display_ins.append({
                        "Policy No.": p["policy_no"],
                        "Provider": p["provider_name"],
                        "Insured Item": p["insured_item"],
                        "Coverage": p["coverage_amount"],
                        "Annual Premium": ann_prem,
                        "Monthly Expense": round(m_alloc, 2),
                        "Prepaid Remaining": round(prepaid_rem, 2),
                        "Expiry Date": p["expiry_date"],
                        "Claims Log": p["claims_notes"]
                    })

                k1, k2 = st.columns(2)
                k1.metric("Unexpired Prepaid Insurance Asset", f"{curr} {total_prepaid:,.0f}")
                k2.metric("Monthly Insurance Expense Allocation", f"{curr} {monthly_exp:,.0f} / mo")
                st.dataframe(pd.DataFrame(display_ins), use_container_width=True, hide_index=True)
            else:
                st.info("No active insurance policies tracked yet.")

