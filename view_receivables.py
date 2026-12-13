import sqlite3

conn = sqlite3.connect("afos.db")

cursor = conn.cursor()

cursor.execute("SELECT * FROM receivables")

records = cursor.fetchall()

print("\n========== ACCOUNTS RECEIVABLE ==========\n")

for row in records:

    print(f"Customer: {row[1]}")
    print(f"Invoice: {row[2]}")
    print(f"Received: {row[3]}")
    print(f"Outstanding: {row[4]}")

    print("-" * 40)

conn.close()