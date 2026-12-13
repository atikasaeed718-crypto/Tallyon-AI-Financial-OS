import sqlite3

conn = sqlite3.connect("afos.db")

cursor = conn.cursor()

cursor.execute("""
SELECT debit_account, amount
FROM transactions
""")

records = cursor.fetchall()

assets = 0

print("\n========== BALANCE SHEET ==========\n")

print("ASSETS\n")

for account, amount in records:

    asset_accounts = [
        "Cash",
        "Furniture",
        "Equipment",
        "Inventory",
        "Building",
        "Land",
        "Machinery"
    ]

    if account in asset_accounts:

        assets += amount

        print(f"{account}: {amount}")

print("\n---------------------------")

print(f"Total Assets: {assets}")

print("\nLIABILITIES")
print("0")

print("\nOWNER'S EQUITY")
print(assets)

conn.close()