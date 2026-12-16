import os
import json
import datetime
import pandas as pd
import streamlit as st
from sqlalchemy import text
from google import genai

try:
    API_KEY = st.secrets["API_KEY"]
except Exception:
    try:
        from config import API_KEY
    except Exception:
        API_KEY = os.getenv("API_KEY", "")


def render_bank_reconciliation(engine, active_company, curr, username, journal_df, log_audit_fn):
    st.subheader("AI Bank Statement Reconciliation")
    st.caption(
        "Upload a bank statement CSV (or paste statement lines) to match entries against your Cash/Bank ledger "
        "and detect missing transactions or discrepancies."
    )

    # Extract Cash/Bank entries from the General Journal
    book_cash_df = pd.DataFrame()
    if not journal_df.empty:
        mask = (
            journal_df["debit_account"].str.contains("Cash|Bank", case=False, na=False)

            | journal_df["credit_account"].str.contains("Cash|Bank", case=False, na=False)
        )
        book_cash_df = journal_df[mask].copy()

    c1, c2 = st.columns([1.2, 1])
    with c1:
        uploaded_csv = st.file_uploader("Upload Bank Statement CSV", type=["csv"], key="bank_recon_csv")
        statement_text = st.text_area(
            "Or Paste Bank Statement Lines",
            height=130,
            placeholder="2026-12-10 | Opening Deposit | +500000\n2026-12-12 | Office Utility Bill | -15000\n2026-12-14 | Bank Service Charges | -1200",
        )

    with c2:
        st.markdown("#### Book Cash / Bank Entries")
        if book_cash_df.empty:
            st.info(f"No Cash or Bank entries recorded yet for {active_company}.")
        else:
            disp_book = book_cash_df[["entry_date", "statement", "debit_account", "credit_account", "amount"]].copy()
            disp_book.columns = ["Date", "Description", "Debit", "Credit", f"Amount ({curr})"]
            st.dataframe(disp_book, use_container_width=True, hide_index=True)

    bank_raw = ""
    if uploaded_csv is not None:
        try:
            bank_df = pd.read_csv(uploaded_csv)
            st.dataframe(bank_df.head(10), use_container_width=True, hide_index=True)
            bank_raw = bank_df.to_csv(index=False)
        except Exception as e:
            st.error(f"Could not read CSV: {e}")
    elif statement_text.strip():
        bank_raw = statement_text.strip()

    if st.button("Run AI Bank Reconciliation", type="primary", use_container_width=True):
        if not bank_raw:
            st.warning("Upload a bank statement CSV or paste statement lines first.")
            return
        if not API_KEY:
            st.error("API_KEY is missing in Streamlit Secrets.")
            return

        with st.spinner("Comparing bank statement against your books..."):
            try:
                client = genai.Client(api_key=API_KEY)
                books_summary = (
                    book_cash_df[["entry_date", "statement", "debit_account", "credit_account", "amount"]].to_dict(orient="records")
                    if not book_cash_df.empty
                    else []
                )
                prompt = f"""
                Compare the Bank Statement below against the Company Cash/Bank Ledger Entries ({curr}).
                Identify:
                1. Matched transactions
                2. Transactions on the bank statement missing from the books (e.g., bank fees, interest, unrecorded deposits)
                3. Book entries not yet cleared on the bank statement

                Bank Statement:
                {bank_raw}

                Company Book Cash/Bank Entries:
                {json.dumps(books_summary, default=str)}

                Keep the report clear, structured with bullet points, and concise.
                """
                response = client.models.generate_content(
                    model="gemini-2.5-flash-lite",
                    contents=prompt,
                )
                st.markdown("### Reconciliation Report")
                st.markdown(response.text)
                log_audit_fn(engine, active_company, username, "Bank Reconciliation", "Completed AI bank statement check")
            except Exception as e:
                st.error(f"Reconciliation Error: {e}")
