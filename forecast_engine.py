import sqlite3

conn = sqlite3.connect("afos.db")

cursor = conn.cursor()

cursor.execute("""
SELECT SUM(balance_due)
FROM receivables
""")

incoming = cursor.fetchone()[0]

if incoming is None:
    incoming = 0

forecast_30 = incoming

forecast_90 = incoming * 3

forecast_365 = incoming * 12

print("\n========== FORECAST ==========\n")

print(f"30 Days : {forecast_30}")

print(f"90 Days : {forecast_90}")

print(f"365 Days : {forecast_365}")

conn.close()
