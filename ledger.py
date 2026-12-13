import sqlite3

conn = sqlite3.connect("afos.db")

cursor = conn.cursor()

cursor.execute("""
SELECT debit_account, amount
FROM transactions
""")

debit_records = cursor.fetchall()

cursor.execute("""
SELECT credit_account, amount
FROM transactions
""")

credit_records = cursor.fetchall()

ledger = {}

for account, amount in debit_records:

    if account not in ledger:
        ledger[account] = {"debit": 0, "credit": 0}

    ledger[account]["debit"] += amount

for account, amount in credit_records:

    if account not in ledger:
        ledger[account] = {"debit": 0, "credit": 0}

    ledger[account]["credit"] += amount

print("\n========== GENERAL LEDGER ==========\n")

for account, balances in ledger.items():

    print(f"\n{account}")
    print("-" * 30)

    print(f"Debit  : {balances['debit']}")
    print(f"Credit : {balances['credit']}")

conn.close()