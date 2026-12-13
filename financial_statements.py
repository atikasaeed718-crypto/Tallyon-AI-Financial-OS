import streamlit as st

def render_financial_statements_tab(atb, curr, active_company, build_pdf_fn):
    if atb.empty:
        st.info("Post transactions to generate financial statements.")
        return

    col_is, col_bs = st.columns(2)
    fs_lines = ["INCOME STATEMENT", "=" * 45]

    with col_is:
        st.subheader("Income Statement")
        rev_df = atb[atb["Type"] == "Revenue"]
        exp_df = atb[atb["Type"] == "Expense"]
        tot_rev = float((rev_df["Credit"] - rev_df["Debit"]).sum()) if not rev_df.empty else 0.0
        tot_exp = float((exp_df["Debit"] - exp_df["Credit"]).sum()) if not exp_df.empty else 0.0
        net_inc = tot_rev - tot_exp

        for _, r in rev_df.iterrows():
            val = r["Credit"] - r["Debit"]
            st.write(f"Revenue - {r['Account']}: {curr} {val:,.0f}")
            fs_lines.append(f"Revenue - {r['Account']}: {curr} {val:,.0f}")
        for _, r in exp_df.iterrows():
            val = r["Debit"] - r["Credit"]
            st.write(f"Expense - {r['Account']}: {curr} {val:,.0f}")
            fs_lines.append(f"Expense - {r['Account']}: {curr} {val:,.0f}")

        st.divider()
        st.metric("Net Income / (Loss)", f"{curr} {net_inc:,.0f}")
        fs_lines += ["-" * 45, f"NET INCOME: {curr} {net_inc:,.0f}", "", "BALANCE SHEET", "=" * 45]

    with col_bs:
        st.subheader("Balance Sheet")
        ast_df = atb[atb["Type"] == "Asset"]
        lia_df = atb[atb["Type"] == "Liability"]
        eq_df = atb[atb["Type"] == "Equity"]
        tot_ast = float((ast_df["Debit"] - ast_df["Credit"]).sum()) if not ast_df.empty else 0.0
        tot_lia = float((lia_df["Credit"] - lia_df["Debit"]).sum()) if not lia_df.empty else 0.0
        tot_eq = (float((eq_df["Credit"] - eq_df["Debit"]).sum()) if not eq_df.empty else 0.0) + net_inc

        for _, r in ast_df.iterrows():
            val = r["Debit"] - r["Credit"]
            st.write(f"Asset - {r['Account']}: {curr} {val:,.0f}")
            fs_lines.append(f"Asset - {r['Account']}: {curr} {val:,.0f}")
        st.write(f"**Total Assets: {curr} {tot_ast:,.0f}**")
        fs_lines.append(f"TOTAL ASSETS: {curr} {tot_ast:,.0f}")

        for _, r in lia_df.iterrows():
            val = r["Credit"] - r["Debit"]
            st.write(f"Liability - {r['Account']}: {curr} {val:,.0f}")
            fs_lines.append(f"Liability - {r['Account']}: {curr} {val:,.0f}")
        for _, r in eq_df.iterrows():
            val = r["Credit"] - r["Debit"]
            st.write(f"Equity - {r['Account']}: {curr} {val:,.0f}")
            fs_lines.append(f"Equity - {r['Account']}: {curr} {val:,.0f}")
        st.write(f"Net Income (Retained): {curr} {net_inc:,.0f}")
        st.divider()
        st.metric("Total Liabilities + Equity", f"{curr} {tot_lia + tot_eq:,.0f}")
        fs_lines += [f"Retained Net Income: {curr} {net_inc:,.0f}", "-" * 45, f"TOTAL LIABILITIES & EQUITY: {curr} {tot_lia + tot_eq:,.0f}"]

    st.download_button(
        "Download Financial Statements (PDF)",
        build_pdf_fn("Financial Statements", active_company, fs_lines),
        f"{active_company}_Statements.pdf",
        "application/pdf",
        type="primary"
    )
