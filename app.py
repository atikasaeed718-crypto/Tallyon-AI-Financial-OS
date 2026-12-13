import sqlite3
import json
import google.generativeai as genai

from config import API_KEY

genai.configure(api_key=API_KEY)
model = genai.GenerativeModel("gemini-3.8-flash")

transaction = input("Enter Transaction: ")

prompt = f"""
You are an accounting expert.

Convert this transaction into JSON.

Transaction:
{transaction}

Return only JSON.

Example:

{{
    "debit_account":"Furniture",
    "credit_account":"Cash",
    "amount":50000
}}
"""

response = model.generate_content(prompt)

ai_result = response.text

print("\nAI Response:\n")
print(ai_result)

# Remove markdown if Gemini returns it

ai_result = ai_result.replace("```json", "")
ai_result = ai_result.replace("```", "")

data = json.loads(ai_result)

debit_account = data["debit_account"]
credit_account = data["credit_account"]
amount = data["amount"]

conn = sqlite3.connect("afos.db")

cursor = conn.cursor()

cursor.execute(
"""
INSERT INTO transactions
(description,debit_account,credit_account,amount)
VALUES(?,?,?,?)
""",
(
transaction,
debit_account,
credit_account,
amount
)
)

conn.commit()

conn.close()

print("\n✅ Transaction Saved Successfully")