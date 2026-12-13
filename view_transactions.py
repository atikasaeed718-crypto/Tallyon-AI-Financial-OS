import sqlite3

conn = sqlite3.connect("afos.db")

cursor = conn.cursor()

cursor.execute("""
SELECT id,
       description,
       debit_account,
       credit_account,
       amount
FROM transactions
""")

records = cursor.fetchall()

print("\n========== AFOS TRANSACTIONS ==========\n")

for row in records:

    print(f"ID: {row[0]}")
    print(f"Transaction: {row[1]}")
    print(f"Debit: {row[2]}")
    print(f"Credit: {row[3]}")
    print(f"Amount: {row[4]}")
    print("-" * 40)

conn.close()