import streamlit as st
import pandas as pd
from sqlalchemy import text
from datetime import date

def init_vault_and_role_tables(engine):
    with engine.begin() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS scanned_documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company_name TEXT,
                doc_title TEXT,
                doc_category TEXT,
                linked_ref TEXT,
                file_name TEXT,
                file_bytes BLOB,
                uploaded_by TEXT,
                upload_date TEXT
            )
        """))

def render_document_vault_and_roles(engine, active_company, username="admin", role="Owner"):
    init_vault_and_role_tables(engine)
    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

    with st.expander("Scanned Document / Receipt Vault & Role Permissions", expanded=False):
        tab_docs, tab_roles = st.tabs(["Receipt & Property Document Vault", "Role & Asset Manager Access"])

        # TAB 1: Upload & Download Scanned Receipts / Deeds
        with tab_docs:
            with st.form("doc_upload_form", clear_on_submit=True):
                c1, c2, c3 = st.columns(3)
                d_title = c1.text_input("Document Title", placeholder="e.g., Van Registration / LESCO Receipt")
                d_cat = c2.selectbox("Category", ["Purchase Receipt", "Property Deed / Registry", "Insurance Policy", "Tax / Audit Proof"])
                d_ref = c3.text_input("Linked Asset / Invoice Ref", placeholder="e.g., Delivery Van / INV-102")
                cam_photo = st.camera_input("Snap Photo Directly with Camera")
                uploaded_file = st.file_uploader("Or Upload Scanned File (PDF, PNG, JPG)", type=["pdf", "png", "jpg", "jpeg"])
                final_file = cam_photo if cam_photo is not None else uploaded_file

                if st.form_submit_button("Save Document to Vault", type="primary", use_container_width=True):
                    if d_title and final_file is not None:

                        with engine.begin() as conn:
                            conn.execute(text("""
                                INSERT INTO scanned_documents
                                (company_name, doc_title, doc_category, linked_ref, file_name, file_bytes, uploaded_by, upload_date)
                                VALUES (:c, :dt, :dc, :lr, :fn, :fb, :ub, :ud)
                            """), {
                                "c": active_company,
                                "dt": d_title,
                                "dc": d_cat,
                                "lr": d_ref or "General",
                                "fn": final_file.name,
                                "fb": uploaded_file.getvalue(),
                                "ub": username,
                                "ud": str(date.today())
                            })
                        st.success(f"Saved '{d_title}' ({uploaded_file.name}) to secure vault.")
                        st.rerun()
                    else:
                        st.warning("Please enter a Document Title and choose a file first.")

            with engine.connect() as conn:
                docs_df = pd.read_sql_query(
                    text("SELECT id, upload_date, doc_title, doc_category, linked_ref, file_name, file_bytes, uploaded_by FROM scanned_documents WHERE company_name = :c ORDER BY id DESC"),
                    conn, params={"c": active_company}
                )

            if docs_df.empty:
                st.info("No scanned receipts or property documents uploaded yet.")
            else:
                st.dataframe(
                    docs_df[["upload_date", "doc_title", "doc_category", "linked_ref", "file_name", "uploaded_by"]].rename(
                        columns={"upload_date": "Date", "doc_title": "Title", "doc_category": "Category", "linked_ref": "Reference", "file_name": "File", "uploaded_by": "Uploaded By"}
                    ),
                    use_container_width=True,
                    hide_index=True
                )
                sel_doc_id = st.selectbox(
                    "Select Document to Download / Inspect",
                    docs_df["id"].tolist(),
                    format_func=lambda x: f"#{x} - {docs_df[docs_df['id'] == x]['doc_title'].iloc[0]} ({docs_df[docs_df['id'] == x]['file_name'].iloc[0]})"
                )
                chosen = docs_df[docs_df["id"] == sel_doc_id].iloc[0]
                st.download_button(
                    label=f"Download '{chosen['file_name']}'",
                    data=bytes(chosen["file_bytes"]),
                    file_name=chosen["file_name"],
                    use_container_width=True
                )

        # TAB 2: Asset Manager Role Quick-Assign & Matrix
        with tab_roles:
            st.caption("Assign any user the 'Asset Manager' role (or Owner / Accountant / Auditor) for dedicated registry & inventory control.")
            with engine.connect() as conn:
                try:
                    users_df = pd.read_sql_query(text("SELECT username, role FROM users"), conn)
                except Exception:
                    users_df = pd.DataFrame()

            if not users_df.empty:
                st.dataframe(users_df, use_container_width=True, hide_index=True)
                if role == "Owner":
                    r1, r2 = st.columns(2)
                    target_u = r1.selectbox("Select User", users_df["username"].tolist())
                    new_r = r2.selectbox("Assign Role", ["Owner", "Accountant", "Auditor", "Asset Manager"])
                    if st.button("Update User Role", type="primary", use_container_width=True):
                        with engine.begin() as conn:
                            conn.execute(text("UPDATE users SET role = :r WHERE username = :u"), {"r": new_r, "u": target_u})
                        st.success(f"Updated '{target_u}' to {new_r}!")
                        st.rerun()
            else:
                st.info("Active Role Matrix: Owner (Full Access), Accountant (Books & Ops), Auditor (Read & Audit), Asset Manager (Assets, Legal Vault & Inventory).")
