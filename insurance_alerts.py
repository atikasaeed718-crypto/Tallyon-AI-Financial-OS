import sqlite3
from datetime import datetime

conn = sqlite3.connect("afos.db")

cursor = conn.cursor()

cursor.execute("SELECT * FROM assets")

assets = cursor.fetchall()

print("\n========== INSURANCE ALERTS ==========\n")

today = datetime.now()

for asset in assets:

    asset_name = asset[1]

    insurance_date = asset[19]

    print(f"{asset_name} | Insurance Expiry: {insurance_date}")

conn.close()