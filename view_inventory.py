import sqlite3

conn = sqlite3.connect("afos.db")

cursor = conn.cursor()

cursor.execute("SELECT * FROM inventory")

items = cursor.fetchall()

print("\n========== INVENTORY ==========\n")

for item in items:

    print(f"Item: {item[1]}")
    print(f"Quantity: {item[2]}")
    print(f"Unit Cost: {item[3]}")
    print(f"Value: {item[4]}")

    print("-" * 40)

conn.close()
