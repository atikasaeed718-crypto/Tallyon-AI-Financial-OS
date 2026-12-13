import google.generativeai as genai

genai.configure(
    api_key="from config import API_KEY"
)

model = genai.GenerativeModel("gemini-3.8-flash")

transaction = input("Enter Transaction: ")

prompt = f"""
You are an accounting expert.

Convert this transaction into JSON.

Transaction:
{transaction}

Return ONLY JSON.

Example:

{{
    "debit_account": "Furniture",
    "credit_account": "Cash",
    "amount": 50000
}}
"""

response = model.generate_content(prompt)

print(response.text)