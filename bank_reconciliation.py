import sqlite3
from google import genai
import os
try:
    API_KEY = st.secrets["API_KEY"]
except Exception:
    try:
        from config import API_KEY
    except Exception:
        API_KEY = os.getenv("API_KEY", "")


client = genai.Client(api_key=API_KEY)

conn = sqlite3.connect("afos.db")
cursor = conn.cursor()

cursor.execute("""
    SELECT entry_date,
           statement,
           debit_account,
           credit_account,
           amount
    FROM journal_entries
""")
records = cursor.fetchall()
conn.close()

if not records:
    print("No journal entries found in afos.db.")
    exit()

business_data = "\n".join(
    f"Date: {r[0]} | Transaction: {r[1]} | Debit: {r[2]} | Credit: {r[3]} | Amount: {r[4]}"
    for r in records
)

prompt = f"""
You are a professional accountant and business advisor.
Analyse this business data and provide:
1. Business Summary
2. Assets Owned
3. Main Expenses
4. Risks
5. Suggestions

Business Data:
{business_data}
"""

response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents=prompt
)

print("\n========== AFOS BUSINESS SUMMARY ==========\n")
print(response.text)
