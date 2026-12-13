import sqlite3

conn = sqlite3.connect("afos.db")

cursor = conn.cursor()

cursor.execute("""
SELECT id,
       purchase_cost,
       useful_life,
       current_value
FROM assets
""")

assets = cursor.fetchall()

for asset in assets:

    asset_id = asset[0]
    purchase_cost = asset[1]
    useful_life = asset[2]
    current_value = asset[3]

    annual_depreciation = purchase_cost / useful_life

    new_value = current_value - annual_depreciation

    if new_value < 0:
        new_value = 0

    cursor.execute("""
    UPDATE assets
    SET current_value = ?
    WHERE id = ?
    """,
    (
    new_value,
    asset_id
    ))

conn.commit()

conn.close()

print("\n✅ Asset Values Updated")