import sqlite3

conn = sqlite3.connect("afos.db")

cursor = conn.cursor()

cursor.execute("""
SELECT debit_account, amount
FROM transactions
""")

records = cursor.fetchall()

total_expenses = 0

print("\n========== INCOME STATEMENT ==========\n")

for account, amount in records:

    if "Expense" in account:

        total_expenses += amount

        print(f"{account}: {amount}")

print("\n---------------------------")

print(f"Total Expenses: {total_expenses}")

print(f"Estimated Net Income: {-total_expenses}")

conn.close()