import streamlit as st
from sqlalchemy import text
from datetime import date
import json
import google.generativeai as genai

try:
    API_KEY = st.secrets["API_KEY"]
except Exception:
    try:
        from config import API_KEY
    except Exception:
        API_KEY = ""

try:
    genai.configure(api_key=API_KEY)
    gemini_model = genai.GenerativeModel("gemini-3.5-flash-lite")
except Exception:
    gemini_model = None

def render_voice_entry_box(engine, active_company, curr="Rs"):
    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
    with st.expander("Voice-to-Ledger (Speak a Transaction via Microphone)", expanded=False):
        st.caption("Tap the microphone, speak your transaction (e.g., 'Received 50,000 rupees cash from Al-Fatah Traders'), and AI will post the journal entry.")
        audio_data = st.audio_input("Record Voice Transaction")

        if audio_data is not None:
            if st.button("Interpret & Post Voice Entry", type="primary", use_container_width=True):
                if not gemini_model:
                    st.error("Gemini API key not configured.")
                    return

                with st.spinner("Listening and generating double-entry accounting record..."):
                    try:
                        prompt = """
                        Listen to this spoken business transaction (in English or Urdu/Hindi) and extract the double-entry journal details.
                        Return ONLY raw valid JSON (no markdown fences) with these exact keys:
                        {
                          "statement": "short clear description",
                          "debit_account": "Account Name",
                          "debit_type": "Asset or Liability or Equity or Revenue or Expense",
                          "credit_account": "Account Name",
                          "credit_type": "Asset or Liability or Equity or Revenue or Expense",
                          "amount": 0
                        }
                        """
                        response = gemini_model.generate_content([
                            prompt,
                            {"mime_type": "audio/wav", "data": audio_data.getvalue()}
                        ])
                        raw = response.text.strip().replace("```json", "").replace("```", "").strip()
                        parsed = json.loads(raw)

                        amt = float(parsed.get("amount", 0))
                        if amt <= 0:
                            st.warning("Could not detect a valid amount from the audio. Please try speaking clearly again.")
                        else:
                            with engine.begin() as conn:
                                conn.execute(text("""
                                    INSERT INTO journal_entries
                                    (company_name, entry_date, statement, debit_account, debit_type, credit_account, credit_type, amount, is_adjusting)
                                    VALUES (:c, :dt, :st, :da, :dtype, :ca, :ctype, :amt, 0)
                                """), {
                                    "c": active_company,
                                    "dt": str(date.today()),
                                    "st": f"[Voice] {parsed['statement']}",
                                    "da": parsed["debit_account"],
                                    "dtype": parsed["debit_type"],
                                    "ca": parsed["credit_account"],
                                    "ctype": parsed["credit_type"],
                                    "amt": amt
                                })
                            st.success(f"Posted: {parsed['statement']} | Dr {parsed['debit_account']} / Cr {parsed['credit_account']} ({curr} {amt:,.0f})")
                            st.rerun()
                    except Exception as e:
                        st.error(f"Could not process voice note: {e}")
