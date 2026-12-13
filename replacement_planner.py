import sqlite3

conn = sqlite3.connect("afos.db")

cursor = conn.cursor()

cursor.execute("SELECT * FROM assets")

assets = cursor.fetchall()

print("\n========== REPLACEMENT PLANNER ==========\n")

for asset in assets:

    asset_name = asset[1]

    replacement_cost = asset[16]

    yearly_reserve = asset[17]

    monthly_reserve = asset[18]

    print(f"Asset: {asset_name}")
    print(f"Replacement Cost: {replacement_cost}")

    print(f"Save Yearly: {yearly_reserve}")

    print(f"Save Monthly: {monthly_reserve}")

    print("-" * 50)

conn.close()