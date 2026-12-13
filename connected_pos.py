import datetime
import streamlit as st
from sqlalchemy import text

def render_connected_pos_tab(engine, active_company, curr, username, inv_df, build_pdf_fn, log_audit_fn):
    st.subheader("Connected Sales & POS Invoicing")
    st.caption("Recording a sale automatically deducts Inventory, updates Customer Receivables, posts double-entry records to the General Journal, and generates a PDF invoice.")

    if inv_df.empty:
        st.info(f"Add items to Inventory first for {active_company} before creating a connected sales invoice.")
        return

    available_items = inv_df[inv_df["quantity"] > 0]
    if available_items.empty:
        st.warning("All inventory items currently have 0 stock. Restock in the Inventory tab first.")
        return

    c1, c2 = st.columns([1.2, 1])
    with c1:
        with st.form("connected_sale_form", clear_on_submit=True):
            cust_name = st.text_input("Customer Name", placeholder="e.g., Al-Fatah Traders")
            item_choice = st.selectbox("Select Inventory Item", available_items["item_name"].tolist())

            item_row = available_items[available_items["item_name"] == item_choice].iloc[0]
            max_qty = int(item_row["quantity"])
            unit_cost = float(item_row["unit_cost"])

            col_q, col_p = st.columns(2)
            sell_qty = col_q.number_input(f"Quantity (In Stock: {max_qty})", min_value=1, max_value=max_qty, value=1, step=1)
            sell_price = col_p.number_input(f"Selling Price per Unit ({curr})", min_value=0.0, value=round(unit_cost * 1.25, 2), step=100.0)

            pay_status = st.selectbox("Payment Status", ["Unpaid (Credit Sale)", "Paid (Cash / Bank)"])
            submitted = st.form_submit_button("Complete Sale & Post to Books", type="primary", use_container_width=True)

            if submitted and cust_name:
                total_sale = float(sell_qty) * float(sell_price)
                total_cogs = float(sell_qty) * unit_cost
                new_qty = max_qty - int(sell_qty)
                new_inv_val = new_qty * unit_cost
                today_str = str(datetime.date.today())

                with engine.begin() as conn:
                    # 1. Deduct from Inventory
                    conn.execute(
                        text("UPDATE inventory SET quantity=:q, total_value=:tv WHERE id=:id"),
                        {"q": new_qty, "tv": new_inv_val, "id": int(item_row["id"])}
                    )

                    # 2. Post Revenue Double-Entry + Update Receivables if Unpaid
                    if pay_status == "Unpaid (Credit Sale)":
                        conn.execute(
                            text("INSERT INTO receivables (company_name, customer_name, balance_due) VALUES (:c, :n, :d)"),
                            {"c": active_company, "n": cust_name.strip(), "d": total_sale}
                        )
                        debit_acc = "Accounts Receivable"
                    else:
                        debit_acc = "Cash"

                    conn.execute(
                        text("INSERT INTO journal_entries (company_name, entry_date, statement, debit_account, debit_type, credit_account, credit_type, amount, is_adjusting) VALUES (:c, :dt, :st, :da, 'Asset', 'Sales Revenue', 'Revenue', :amt, 0)"),
                        {"c": active_company, "dt": today_str, "st": f"POS Sale: {sell_qty}x {item_choice} to {cust_name}", "da": debit_acc, "amt": total_sale}
                    )

                    # 3. Post Cost of Goods Sold (COGS) Double-Entry
                    if total_cogs > 0:
                        conn.execute(
                            text("INSERT INTO journal_entries (company_name, entry_date, statement, debit_account, debit_type, credit_account, credit_type, amount, is_adjusting) VALUES (:c, :dt, :st, 'Cost of Goods Sold', 'Expense', 'Inventory', 'Asset', :amt, 0)"),
                            {"c": active_company, "dt": today_str, "st": f"COGS for {sell_qty}x {item_choice}", "amt": total_cogs}
                        )

                log_audit_fn(engine, active_company, username, "Connected POS Sale", f"Sold {sell_qty}x {item_choice} to {cust_name} ({curr} {total_sale:,.0f})")
                st.session_state.last_pos_invoice = {
                    "customer": cust_name.strip(),
                    "item": item_choice,
                    "qty": sell_qty,
                    "unit_price": sell_price,
                    "total": total_sale,
                    "status": "UNPAID" if "Unpaid" in pay_status else "PAID",
                    "date": today_str
                }
                st.rerun()

    with c2:
        st.markdown("#### Latest Generated Invoice")
        if "last_pos_invoice" in st.session_state:
            inv = st.session_state.last_pos_invoice
            inv_lines = [
                f"TAX / SALES INVOICE - {active_company.upper()}",
                f"Date: {inv['date']}",
                f"Bill To: {inv['customer']}",
                "-" * 42,
                f"Item: {inv['item']}  x {inv['qty']}",
                f"Unit Price: {curr} {inv['unit_price']:,.2f}",
                f"Total Amount: {curr} {inv['total']:,.2f}",
                f"Payment Status: {inv['status']}",
                "-" * 42,
                "Thank you for your business!"
            ]
            inv_text = "\n".join(inv_lines)
            st.code(inv_text, language="text")
            st.download_button(
                "Download Official Invoice (PDF)",
                build_pdf_fn(f"Invoice - {inv['customer']}", active_company, inv_lines),
                f"POS_Invoice_{inv['customer']}.pdf",
                "application/pdf",
                type="primary"
            )
        else:
            st.info("Complete a sale on the left to generate an instant PDF invoice and auto-update your Inventory, Receivables, and General Journal.")
