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
You are an expert CFO, auditor and business consultant.

Analyse this business data.

Return:

1. Top 3 Risks
2. Top 3 Opportunities
3. Cash Flow Concerns
4. Missing Accounting Records
5. Immediate Recommendations

Business Data:

{business_data}
"""

response = model.generate_content(prompt)

print("\n========== AFOS RISK ANALYSIS ==========\n")

print(response.text)

conn.close()