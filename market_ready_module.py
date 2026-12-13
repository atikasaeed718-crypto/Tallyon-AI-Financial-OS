import streamlit as st
import pandas as pd
from sqlalchemy import text
from datetime import date, datetime
from fpdf import FPDF
import urllib.parse

def init_market_ready_tables(engine):
    with engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS customer_khata_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company_name TEXT,
                customer_name TEXT,
                phone_number TEXT,
                entry_date TEXT,
                entry_type TEXT,
                description TEXT,
                amount REAL
            )
        """))
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS batch_barcode_stock (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company_name TEXT,
                barcode_sku TEXT,
                item_name TEXT,
                batch_no TEXT,
                expiry_date TEXT,
                sale_price REAL,
                stock_qty REAL
            )
        """))

def generate_80mm_thermal_pdf(company_name, curr, customer, items_text, total_amt, paid_amt):
    # 80mm width = ~80 units in FPDF mm mode
    pdf = FPDF(orientation="P", unit="mm", format=(80, 150))
    pdf.add_page()
    pdf.set_margins(4, 4, 4)

    pdf.set_font("Arial", "B", 11)
    pdf.cell(0, 5, company_name.upper(), ln=True, align="C")
    pdf.set_font("Arial", "", 8)
    pdf.cell(0, 4, f"Date: {date.today()} | Tallyon POS", ln=True, align="C")
    pdf.cell(0, 3, "-" * 42, ln=True, align="C")

    pdf.set_font("Arial", "B", 8)
    pdf.cell(0, 5, f"Customer: {customer}", ln=True)
    pdf.set_font("Arial", "", 8)
    safe_items = str(items_text).encode("latin-1", "replace").decode("latin-1")
    pdf.multi_cell(0, 4, safe_items)
    pdf.cell(0, 3, "-" * 42, ln=True, align="C")

    bal = max(0.0, total_amt - paid_amt)
    pdf.set_font("Arial", "B", 9)
    pdf.cell(0, 5, f"Total Bill:   {curr} {total_amt:,.0f}", ln=True, align="R")
    pdf.cell(0, 5, f"Cash Paid:    {curr} {paid_amt:,.0f}", ln=True, align="R")
    pdf.cell(0, 5, f"Balance Due:  {curr} {bal:,.0f}", ln=True, align="R")
    pdf.ln(3)
    pdf.set_font("Arial", "I", 7)
    pdf.cell(0, 4, "Thank you for your business!", ln=True, align="C")
    return bytes(pdf.output())

def render_khata_whatsapp_and_thermal(engine, active_company, curr="Rs"):
    init_market_ready_tables(engine)
    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

    with st.expander("Customer Khata Ledger, WhatsApp Reminders & 80mm Thermal POS Slip", expanded=False):
        tab_khata, tab_wa, tab_pos = st.tabs([
            "Customer Khata (Partial Payments)",
            "1-Click WhatsApp Reminder",
            "80mm Thermal POS Receipt"
        ])

        # TAB 1: Running Customer Khata Statement
        with tab_khata:
            with st.form("khata_entry_form", clear_on_submit=True):
                k1, k2, k3, k4 = st.columns(4)
                c_name = k1.text_input("Customer Name", placeholder="e.g., Al-Fatah Traders")
                c_phone = k2.text_input("WhatsApp Number", placeholder="e.g., 923001234567")
                k_type = k3.selectbox("Transaction Type", ["Credit Sale (Udhaar +)", "Partial Payment Received (-)"])
                k_amt = k4.number_input(f"Amount ({curr})", min_value=0.0, step=1000.0)
                k_desc = st.text_input("Bill / Receipt Note", placeholder="e.g., Invoice #104 or Cash received via JazzCash")

                if st.form_submit_button("Post to Customer Khata", type="primary", use_container_width=True) and c_name and k_amt > 0:
                    with engine.begin() as conn:
                        conn.execute(text("""
                            INSERT INTO customer_khata_logs
                            (company_name, customer_name, phone_number, entry_date, entry_type, description, amount)
                            VALUES (:c, :cn, :ph, :dt, :tp, :ds, :am)
                        """), {
                            "c": active_company, "cn": c_name.strip(), "ph": c_phone.strip(),
                            "dt": str(date.today()), "tp": k_type, "ds": k_desc or k_type, "am": k_amt
                        })
                    st.success(f"Updated Khata for {c_name}!")
                    st.rerun()

            with engine.connect() as conn:
                kdf = pd.read_sql_query(
                    text("SELECT * FROM customer_khata_logs WHERE company_name = :c ORDER BY id ASC"),
                    conn, params={"c": active_company}
                )

            if not kdf.empty:
                cust_list = sorted(kdf["customer_name"].unique().tolist())
                sel_cust = st.selectbox("View Customer Khata Statement", cust_list)
                sub = kdf[kdf["customer_name"] == sel_cust].copy()

                running = 0.0
                balances = []
                for _, row in sub.iterrows():
                    if "Credit Sale" in str(row["entry_type"]):
                        running += float(row["amount"])
                    else:
                        running -= float(row["amount"])
                    balances.append(running)
                sub["Running Balance"] = balances

                st.metric(f"Net Remaining Khata Balance ({sel_cust})", f"{curr} {running:,.0f}")
                st.dataframe(
                    sub[["entry_date", "entry_type", "description", "amount", "Running Balance"]].rename(
                        columns={"entry_date": "Date", "entry_type": "Type", "description": "Details", "amount": f"Amount ({curr})"}
                    ),
                    use_container_width=True,
                    hide_index=True
                )
            else:
                st.info("Record credit sales or partial payments above to generate running customer Khata statements.")
        # TAB 2: 1-Click WhatsApp Invoice & Balance Reminder
        with tab_wa:
            st.caption("Generates an instant WhatsApp message link with the customer's remaining balance-ready to send in 1 tap.")
            w1, w2, w3 = st.columns(3)
            wa_cust = w1.text_input("Customer Name", value="Valued Customer", key="wa_c")
            wa_num = w2.text_input("WhatsApp Number (with 92)", placeholder="923001234567", key="wa_n")
            wa_bal = w3.number_input(f"Balance Due ({curr})", min_value=0.0, step=500.0, key="wa_b")

            msg_text = (
                f"Assalam-o-Alaikum {wa_cust},\n"
                f"Here is a friendly reminder from *{active_company}*.\n"
                f"Your current outstanding balance is *{curr} {wa_bal:,.0f}*.\n"
                f"Thank you for your continued business!"
            )
            st.text_area("Message Preview", value=msg_text, height=110)
            clean_phone = "".join(ch for ch in wa_num if ch.isdigit())
            encoded_msg = urllib.parse.quote(msg_text)
            wa_url = f"https://wa.me{clean_phone}?text={encoded_msg}" if clean_phone else f"https://wa.me{encoded_msg}"
            st.link_button("Send Reminder on WhatsApp Now", wa_url, type="primary", use_container_width=True)

        # TAB 3: 80mm Thermal POS Receipt Generator
        with tab_pos:
            st.caption("Prints compact 80mm thermal counter slips for retail marts, pharmacies, and cafes.")
            t1, t2, t3 = st.columns(3)
            pos_cust = t1.text_input("Walk-in / Customer Name", value="Walk-in Customer")
            pos_tot = t2.number_input(f"Total Bill ({curr})", min_value=0.0, step=100.0, value=2500.0)
            pos_paid = t3.number_input(f"Cash Received ({curr})", min_value=0.0, step=100.0, value=2500.0)
            pos_items = st.text_area("Items Purchased (1 per line)", value="2x Panadol Extra  - Rs 400\n1x Milk Pack 1L    - Rs 350\n1x Cooking Oil 5L  - Rs 1,750", height=90)

            slip_bytes = generate_80mm_thermal_pdf(active_company, curr, pos_cust, pos_items, pos_tot, pos_paid)
            st.download_button(
                label="Download 80mm Thermal POS Receipt (PDF)",
                data=slip_bytes,
                file_name=f"POS_Slip_{date.today()}.pdf",
                mime="application/pdf",
                type="primary",
                use_container_width=True
            )

def render_barcode_and_batch_expiry(engine, active_company, curr="Rs"):
    init_market_ready_tables(engine)
    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

    with st.expander("Barcode / SKU Scanner & Batch Expiry Alerts (Pharmacies & Marts)", expanded=False):
        with st.form("barcode_batch_form", clear_on_submit=True):
            b1, b2, b3 = st.columns(3)
            sku = b1.text_input("Scan Barcode / SKU", placeholder="Scan or type barcode e.g. 89640012")
            b_item = b2.text_input("Product Name", placeholder="e.g., Augmentin 625mg / Olpers 1L")
            batch = b3.text_input("Batch / Lot No.", placeholder="e.g., B-2026-X9")

            b4, b5, b6 = st.columns(3)
            exp_dt = b4.date_input("Batch Expiry Date", value=date.today())
            s_price = b5.number_input(f"Retail Price ({curr})", min_value=0.0, step=50.0)
            s_qty = b6.number_input("Batch Quantity", min_value=0.0, step=1.0)

            if st.form_submit_button("Save Barcode & Batch Stock", type="primary", use_container_width=True) and b_item:
                with engine.begin() as conn:
                    conn.execute(text("""
                        INSERT INTO batch_barcode_stock
                        (company_name, barcode_sku, item_name, batch_no, expiry_date, sale_price, stock_qty)
                        VALUES (:c, :sk, :it, :bt, :ed, :sp, :sq)
                    """), {
                        "c": active_company, "sk": sku.strip(), "it": b_item.strip(),
                        "bt": batch.strip(), "ed": str(exp_dt), "sp": s_price, "sq": s_qty
                    })
                st.success(f"Added batch '{batch}' for {b_item}!")
                st.rerun()

        with engine.connect() as conn:
            bdf = pd.read_sql_query(
                text("SELECT * FROM batch_barcode_stock WHERE company_name = :c ORDER BY expiry_date ASC"),
                conn, params={"c": active_company}
            )

        if not bdf.empty:
            scan_q = st.text_input("Quick Barcode / Product Lookup", placeholder="Scan barcode here to check price & expiry...")
            if scan_q:
                bdf = bdf[
                    bdf["barcode_sku"].str.contains(scan_q, case=False, na=False) |
                    bdf["item_name"].str.contains(scan_q, case=False, na=False)
                ]

            today_d = date.today()
            for _, row in bdf.iterrows():
                try:
                    ed = datetime.strptime(str(row["expiry_date"]), "%Y-%m-%d").date()
                    d_left = (ed - today_d).days
                    if d_left < 0:
                        st.error(f"EXPIRED BATCH: {row['item_name']} (Batch {row['batch_no']}) expired {abs(d_left)} days ago!")
                    elif d_left <= 45:
                        st.warning(f"NEAR EXPIRY: {row['item_name']} (Batch {row['batch_no']}) expires in {d_left} days ({row['expiry_date']}).")
                except Exception:
                    pass

            st.dataframe(
                bdf[["barcode_sku", "item_name", "batch_no", "expiry_date", "sale_price", "stock_qty"]].rename(
                    columns={"barcode_sku": "Barcode/SKU", "item_name": "Product", "batch_no": "Batch", "expiry_date": "Expiry Date", "sale_price": f"Price ({curr})", "stock_qty": "Qty"}
                ),
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("Scan or add batch items above to track expiry dates and SKU barcodes.")
