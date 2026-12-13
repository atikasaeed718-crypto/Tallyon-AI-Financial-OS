import json
import pandas as pd
import streamlit as st
from google import genai

def render_ai_fraud_auditor(api_key, active_company, curr, journal_df, payables_df, payroll_df, inv_df, audit_df):
    st.subheader("AI Fraud & Error Detection Engine")
    st.caption("Scans all journal entries, vendor bills, payroll, inventory, and staff logs to detect duplicates, anomalies, and accounting errors.")

    # --- RULE-BASED INSTANT CHECKS ---
    alerts = []

    if not journal_df.empty:
        # 1. Duplicate Journal Entries (Same amount & accounts)
        dups = journal_df[journal_df.duplicated(subset=["debit_account", "credit_account", "amount"], keep=False)]
        if not dups.empty:
            alerts.append(("HIGH RISK - Duplicate Journal Entries", f"Found {len(dups)} entries with identical accounts and amounts. Review for double-posting."))

        # 2. Round-Number Anomaly Check (Large exact multiples of 10,000)
        large_round = journal_df[(journal_df["amount"] >= 50000) & (journal_df["amount"] % 10000 == 0)]
        if len(large_round) >= 3:
            alerts.append(("MEDIUM RISK - Round-Number Pattern", f"{len(large_round)} large transactions are exact round multiples of 10,000 (common manual-override red flag)."))

        # 3. Accounting Equation Check
        rev = float(journal_df[journal_df["credit_type"] == "Revenue"]["amount"].sum())
        exp = float(journal_df[journal_df["debit_type"] == "Expense"]["amount"].sum())
        net_inc = rev - exp
        ast = float(journal_df[journal_df["debit_type"] == "Asset"]["amount"].sum() - journal_df[journal_df["credit_type"] == "Asset"]["amount"].sum())
        lia = float(journal_df[journal_df["credit_type"] == "Liability"]["amount"].sum() - journal_df[journal_df["debit_type"] == "Liability"]["amount"].sum())
        eq = float(journal_df[journal_df["credit_type"] == "Equity"]["amount"].sum() - journal_df[journal_df["debit_type"] == "Equity"]["amount"].sum()) + net_inc
        if abs(ast - (lia + eq)) > 1:
            alerts.append(("CRITICAL ERROR - Balance Sheet Out of Balance", f"Assets ({curr} {ast:,.0f}) do not equal Liabilities + Equity ({curr} {lia + eq:,.0f})."))

    if not payables_df.empty:
        # 4. Duplicate Vendor Bills
        dup_bills = payables_df[payables_df.duplicated(subset=["vendor_name", "amount_due"], keep=False)]
        if not dup_bills.empty:
            alerts.append(("HIGH RISK - Duplicate Vendor Bills", f"Vendor '{dup_bills.iloc[0]['vendor_name']}' has identical unpaid bills of {curr} {dup_bills.iloc[0]['amount_due']:,.0f}."))

    if not audit_df.empty:
        # 5. High Deletion Activity
        deletes = audit_df[audit_df["action"].str.contains("Deleted", na=False)]
        if len(deletes) >= 3:
            alerts.append(("WARNING - Frequent Record Deletions", f"Staff deleted {len(deletes)} records recently. Check Audit Trail for unauthorized removals."))

    if alerts:
        for title, desc in alerts:
            if "CRITICAL" in title or "HIGH" in title:
                st.error(f"**{title}:** {desc}")
            else:
                st.warning(f"**{title}:** {desc}")
    else:
        st.success("Automated Rule Scan Passed: No duplicate bills, duplicate entries, or balance sheet mismatches detected.")

    st.divider()
    if st.button("Run Deep AI Forensic Audit (Gemini)", type="primary"):
        with st.spinner("Running forensic accounting audit across all books..."):
            try:
                client = genai.Client(api_key=api_key)
                payload = {
                    "company": active_company,
                    "currency": curr,
                    "journal_entries": journal_df.tail(30).to_dict("records") if not journal_df.empty else [],
                    "unpaid_bills": payables_df.to_dict("records") if not payables_df.empty else [],
                    "payroll": payroll_df.to_dict("records") if not payroll_df.empty else [],
                    "inventory": inv_df.to_dict("records") if not inv_df.empty else [],
                    "recent_audit_logs": audit_df.head(20).to_dict("records") if not audit_df.empty else []
                }
                prompt = f"""
                You are a Forensic Accountant & Fraud Auditor auditing {active_company}.
                Analyze these live records for:
                1. Misclassified accounts (e.g., asset recorded as expense, wrong debit/credit nature).
                2. Potential fraud red flags (split invoices, duplicate vendors, ghost payroll, suspicious deletions).
                3. Cash leakage or tax compliance risks.

                Data: {json.dumps(payload, default=str)}

                Provide a structured audit report with:
                - **Integrity Score (0–100)**
                - **Detected Errors & Misclassifications**
                - **Fraud & Anomaly Red Flags**
                - **Recommended Corrective Actions**
                """
                report = client.models.generate_content(model="gemini-3.5-flash-lite", contents=prompt).text
                st.markdown(report)
            except Exception as e:
                st.error(f"AI Audit Error: {e}")
