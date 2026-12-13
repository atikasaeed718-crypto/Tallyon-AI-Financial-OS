import sqlite3

conn = sqlite3.connect("afos.db")

cursor = conn.cursor()

cursor.execute("""
SELECT id,
       asset_name,
       purchase_cost,
       useful_life,
       current_value
FROM assets
""")

assets = cursor.fetchall()

print("\n========== DEPRECIATION ENGINE ==========\n")

for asset in assets:

    asset_id = asset[0]
    asset_name = asset[1]
    purchase_cost = asset[2]
    useful_life = asset[3]
    current_value = asset[4]

    annual_depreciation = purchase_cost / useful_life

    new_value = current_value - annual_depreciation

    if new_value < 0:
        new_value = 0

    print(f"Asset: {asset_name}")
    print(f"Annual Depreciation: {annual_depreciation}")
    print(f"Old Value: {current_value}")
    print(f"New Value: {new_value}")

    print("-" * 40)

conn.close()