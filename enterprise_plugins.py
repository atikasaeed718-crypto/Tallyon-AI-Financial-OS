import json
import datetime
import pandas as pd
import streamlit as st
from sqlalchemy import text
from google import genai

def render_credit_scoring_tab(engine, active_company, receivables_df):
    st.subheader("Customer Credit Risk & Aging Analysis")
    st.caption("Evaluates customer creditworthiness based on outstanding balance and invoice aging.")

    with engine.begin() as conn:
        try:
            conn.execute(text("ALTER TABLE receivables ADD COLUMN invoice_date TEXT"))
        except Exception:
            pass

    if receivables_df.empty:
        st.info(f"No customer receivables recorded for {active_company}.")
        return

    full_rec = pd.read_sql_query(
        text("SELECT id, customer_name, balance_due, invoice_date FROM receivables WHERE company_name=:c"),
        engine,
        params={"c": active_company}
    )
    today = datetime.date.today()
    scored_rows = []
    for _, r in full_rec.iterrows():
        amt = float(r["balance_due"])
        inv_dt_str = r["invoice_date"] or str(today)
        try:
            inv_dt = datetime.date.fromisoformat(str(inv_dt_str))
        except Exception:
            inv_dt = today
        days_overdue = max((today - inv_dt).days, 0)

        score = 100 - min(days_overdue, 60) - (15 if amt > 200000 else 5 if amt > 50000 else 0)
        score = max(score, 10)
        rating = "Grade A - Low Risk" if score >= 80 else "Grade B - Monitor" if score >= 55 else "Grade C - High Risk"

        scored_rows.append({
            "Customer": r["customer_name"],
            "Balance Due (Rs)": amt,
            "Days Unpaid": days_overdue,
            "Credit Score": f"{score} / 100",
            "Risk Classification": rating
        })

    st.dataframe(pd.DataFrame(scored_rows), use_container_width=True, hide_index=True)

    with st.expander("Update Customer Invoice Dates"):
        c1, c2 = st.columns(2)
        sel_cust = c1.selectbox("Select Customer", full_rec["customer_name"].tolist(), key="age_cust")
        new_dt = c2.date_input("Invoice Issue Date", value=today - datetime.timedelta(days=35), key="age_dt")
        if st.button("Save Invoice Date"):
            with engine.begin() as conn:
                conn.execute(
                    text("UPDATE receivables SET invoice_date=:d WHERE customer_name=:n AND company_name=:c"),
                    {"d": str(new_dt), "n": sel_cust, "c": active_company}
                )
            st.success("Invoice date updated.")
            st.rerun()

def render_bulk_importer_tab(engine, active_company, api_key):
    st.subheader("Bulk Transaction & Bank Statement Importer")
    st.caption("Paste multiple daily transactions or bank statement entries (one per line) to post them to the General Journal and Ledgers in a single batch.")

    bulk_text = st.text_area(
        "Transaction Lines",
        height=160,
        placeholder="Sold goods for Rs 85,000 cash\nPaid LESCO electricity bill Rs 18,500\nBought office printer for Rs 42,000 cash\nReceived Rs 60,000 from Metro Mart"
    )
    batch_date = st.date_input("Posting Date", value=datetime.date.today(), key="bulk_dt")

    if st.button("Post Batch to Journal", type="primary") and bulk_text.strip():
        lines = [ln.strip() for ln in bulk_text.strip().split("\n") if ln.strip()]
        with st.spinner(f"Processing {len(lines)} entries..."):
            try:
                client = genai.Client(api_key=api_key)
                prompt = f"""
                Convert each line below into a double-entry JSON object.
                Transactions:
                {json.dumps(lines)}

                Rules:
                - Return ONLY a valid JSON array of objects, one per transaction.
                - Each object must have: "statement", "debit_account", "debit_type", "credit_account", "credit_type", "amount".
                - debit_type and credit_type MUST be strictly one of: "Asset", "Liability", "Equity", "Revenue", "Expense".
                """
                raw = client.models.generate_content(model="gemini-3.5-flash-lite", contents=prompt).text
                raw = raw.replace("```json", "").replace("```", "").strip()
                entries = json.loads(raw)

                with engine.begin() as conn:
                    for item in entries:
                        conn.execute(
                            text("""
                                INSERT INTO journal_entries (company_name, entry_date, statement, debit_account, debit_type, credit_account, credit_type, amount, is_adjusting)
                                VALUES (:comp, :dt, :st, :da, :dtype, :ca, :ctype, :amt, 0)
                            """),
                            {
                                "comp": active_company,
                                "dt": str(batch_date),
                                "st": item["statement"],
                                "da": item["debit_account"],
                                "dtype": item["debit_type"],
                                "ca": item["credit_account"],
                                "ctype": item["credit_type"],
                                "amt": float(item["amount"])
                            }
                        )
                st.success(f"Successfully posted {len(entries)} transactions to {active_company}.")
                st.rerun()
            except Exception as e:
                st.error(f"Batch Import Error: {e}")
