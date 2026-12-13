import sqlite3
import google.generativeai as genai
from config import API_KEY

genai.configure(api_key=API_KEY)

model = genai.GenerativeModel("gemini-3.8-flash")

conn = sqlite3.connect("afos.db")

cursor = conn.cursor()

cursor.execute("SELECT * FROM transactions")
transactions = cursor.fetchall()

cursor.execute("SELECT * FROM assets")
assets = cursor.fetchall()

cursor.execute("SELECT * FROM receivables")
receivables = cursor.fetchall()

prompt = f"""
You are a world-class CFO.

Business Transactions:
{transactions}

Assets:
{assets}

Receivables:
{receivables}

Provide:

1. Financial Health Score (0-100)
2. Top Risks
3. Top Opportunities
4. Cash Flow Assessment
5. Action Plan For Next 30 Days

Keep it concise.
"""

response = model.generate_content(prompt)

print("\n========== AFOS CFO DASHBOARD ==========\n")

print(response.text)

conn.close()