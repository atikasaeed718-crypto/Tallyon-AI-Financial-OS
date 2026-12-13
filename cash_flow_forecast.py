import sqlite3

conn = sqlite3.connect("afos.db")

cursor = conn.cursor()

cursor.execute("""
SELECT SUM(balance_due)
FROM receivables
""")

incoming_cash = cursor.fetchone()[0]

if incoming_cash is None:
    incoming_cash = 0

print("\n========== CASH FLOW FORECAST ==========\n")

print(f"Expected Incoming Cash: {incoming_cash}")

if incoming_cash > 100000:

    print("Cash Flow Status: Strong")

elif incoming_cash > 50000:

    print("Cash Flow Status: Moderate")

else:

    print("Cash Flow Status: Weak")

conn.close()