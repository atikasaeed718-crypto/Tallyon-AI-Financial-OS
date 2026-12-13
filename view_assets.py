import sqlite3

conn = sqlite3.connect("afos.db")

cursor = conn.cursor()

cursor.execute("SELECT * FROM assets")

records = cursor.fetchall()

print("\n========== AFOS ASSET REGISTRY ==========\n")

for row in records:

    print(f"ID: {row[0]}")
    print(f"Asset Name: {row[1]}")
    print(f"Category: {row[2]}")
    print(f"Location: {row[3]}")
    print(f"Purchased From: {row[4]}")
    print(f"Witness 1: {row[5]}")
    print(f"Witness 2: {row[6]}")
    print(f"Document Number: {row[7]}")
    print(f"Serial Number: {row[8]}")
    print(f"Purchase Date: {row[9]}")
    print(f"Purchase Cost: {row[10]}")
    print(f"Useful Life: {row[11]} Years")
    print(f"Expiry Date: {row[12]}")
    print(f"Current Value: {row[13]}")
    print(f"Market Value: {row[14]}")
    print(f"Salvage Value: {row[15]}")
    print(f"Replacement Cost: {row[16]}")
    print(f"Yearly Reserve: {row[17]}")
    print(f"Monthly Reserve: {row[18]}")
    print(f"Insurance Expiry: {row[19]}")
    print(f"Warranty Expiry: {row[20]}")

    print("-" * 60)

conn.close()
