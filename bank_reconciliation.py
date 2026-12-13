import pandas as pd
import streamlit as st
from sqlalchemy import text

def render_bank_reconciliation(engine, active_company, curr, username, journal_df, log_audit_fn):
    st.subheader("Bank Statement Reconciliation")
    st.caption("Upload a bank statement CSV and compare deposits/withdrawals side-by-side with your AFOS Cash ledger entries.")

    c1, c2 = st.columns([1.3, 1])

    with c1:
        st.markdown("#### 1. Upload Bank Statement (CSV)")
        bank_file = st.file_uploader("Upload CSV (Columns: Date, Description, Amount)", type=["csv"], key="bank_csv_up")

        sample_csv = "Date,Description,Amount\n2026-12-01,Opening Deposit,500000\n2026-12-05,LESCO Bill Payment,-45000\n2026-12-10,Customer Transfer Metro Mart,185000\n"
        st.download_button("Download Sample Bank CSV Format", sample_csv, "sample_bank_statement.csv", "text/csv")

        bank_total = 0.0
        if bank_file is not None:
            try:
                bdf = pd.read_csv(bank_file)
                amt_col = next((col for col in bdf.columns if "amount" in col.lower()), None)
                if amt_col:
                    bdf["Reconciled"] = False
                    edited_bank = st.data_editor(bdf, use_container_width=True, hide_index=True, key="bank_recon_editor")
                    bank_total = float(edited_bank[amt_col].sum())
                    rec_count = int(edited_bank["Reconciled"].sum())
                    st.metric("Bank Statement Net Total", f"{curr} {bank_total:,.0f}", delta=f"{rec_count}/{len(edited_bank)} Matched")
                else:
                    st.error("CSV must contain an 'Amount' column (positive for deposits, negative for withdrawals).")
            except Exception as e:
                st.error(f"Could not read CSV: {e}")

    with c2:
        st.markdown("#### 2. AFOS Book Cash Entries")
        if journal_df.empty:
            st.info("No book entries recorded yet.")
            book_cash = 0.0
        else:
            cash_dr = journal_df[journal_df["debit_account"].str.lower().str.contains("cash|bank", na=False)]["amount"].sum()
            cash_cr = journal_df[journal_df["credit_account"].str.lower().str.contains("cash|bank", na=False)]["amount"].sum()
            book_cash = float(cash_dr - cash_cr)

            cash_txns = journal_df[
                journal_df["debit_account"].str.lower().str.contains("cash|bank", na=False) |
                journal_df["credit_account"].str.lower().str.contains("cash|bank", na=False)
            ][["entry_date", "statement", "debit_account", "credit_account", "amount"]]

            st.dataframe(cash_txns, use_container_width=True, hide_index=True)
            st.metric("AFOS Book Cash Balance", f"{curr} {book_cash:,.0f}")

        if bank_file is not None:
            diff = bank_total - book_cash
            st.divider()
            if abs(diff) < 1:
                st.success("Books & Bank Statement are 100% Reconciled!")
            else:
                st.warning(f"Unreconciled Difference: {curr} {diff:,.0f}")
                if st.button("Post Difference as Bank Fee / Adjustment", type="primary"):
                    with engine.begin() as conn:
                        if diff < 0:
                            conn.execute(
                                text("INSERT INTO journal_entries (company_name, entry_date, statement, debit_account, debit_type, credit_account, credit_type, amount, is_adjusting) VALUES (:c, DATE('now'), 'Bank Charges / Reconciliation Adjustment', 'Bank Charges Expense', 'Expense', 'Cash', 'Asset', :amt, 1)"),
                                {"c": active_company, "amt": abs(diff)}
                            )
                        else:
                            conn.execute(
                                text("INSERT INTO journal_entries (company_name, entry_date, statement, debit_account, debit_type, credit_account, credit_type, amount, is_adjusting) VALUES (:c, DATE('now'), 'Unrecorded Bank Deposit Adjustment', 'Cash', 'Asset', 'Other Revenue', 'Revenue', :amt, 1)"),
                                {"c": active_company, "amt": abs(diff)}
                            )
                    log_audit_fn(engine, active_company, username, "Bank Reconciliation", f"Adjusted difference of {curr} {diff:,.0f}")
                    st.rerun()
