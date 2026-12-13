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

accounts = {}

for account, amount in debit_records:

    if account not in accounts:
        accounts[account] = {
            "debit": 0,
            "credit": 0
        }

    accounts[account]["debit"] += amount

for account, amount in credit_records:

    if account not in accounts:
        accounts[account] = {
            "debit": 0,
            "credit": 0
        }

    accounts[account]["credit"] += amount

total_debit = 0
total_credit = 0

print("\n========== TRIAL BALANCE ==========\n")

print(f"{'Account':25} {'Debit':15} {'Credit'}")
print("-" * 60)

for account, balance in accounts.items():

    debit = balance["debit"]
    credit = balance["credit"]

    total_debit += debit
    total_credit += credit

    print(f"{account:25} {debit:<15} {credit}")

print("-" * 60)

print(f"{'TOTAL':25} {total_debit:<15} {total_credit}")

if total_debit == total_credit:

    print("\n✅ Trial Balance Balanced")

else:

    print("\n❌ Trial Balance Not Balanced")

conn.close()