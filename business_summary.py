import sqlite3
import google.generativeai as genai
from config import API_KEY

genai.configure(api_key=API_KEY)

model = genai.GenerativeModel("gemini-3.8-flash")

conn = sqlite3.connect("afos.db")

cursor = conn.cursor()

cursor.execute("""
SELECT description,
       debit_account,
       credit_account,
       amount
FROM transactions
""")

records = cursor.fetchall()

business_data = ""

for row in records:

    business_data += f"""

Transaction: {row[0]}
Debit: {row[1]}
Credit: {row[2]}
Amount: {row[3]}
"""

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

response = model.generate_content(prompt)

print("\n========== AFOS BUSINESS SUMMARY ==========\n")

print(response.text)

conn.close()