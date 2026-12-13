import sqlite3
from datetime import datetime

conn = sqlite3.connect("afos.db")

cursor = conn.cursor()

cursor.execute("SELECT * FROM assets")

assets = cursor.fetchall()

print("\n========== ASSET RISK REPORT ==========\n")

today = datetime.now().year

for asset in assets:

    asset_name = asset[1]

    expiry_year = int(asset[12][:4])

    years_left = expiry_year - today

    if years_left <= 2:

        risk = "HIGH"

    elif years_left <= 5:

        risk = "MEDIUM"

    else:

        risk = "LOW"

    print(f"{asset_name} → Risk Level: {risk}")

conn.close()