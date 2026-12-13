import sqlite3
import google.generativeai as genai

from config import API_KEY

genai.configure(api_key=API_KEY)

model = genai.GenerativeModel("gemini-3.8-flash")

question = input("Ask AFOS: ")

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
Description: {row[0]}
Debit: {row[1]}
Credit: {row[2]}
Amount: {row[3]}
"""

prompt = f"""
You are an expert accountant.

Here is business data:

{business_data}

Answer this question:

{question}
"""

response = model.generate_content(prompt)

print("\nAFOS Response:\n")
print(response.text)

conn.close()