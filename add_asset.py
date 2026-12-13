import sqlite3

asset_name = input("Asset Name: ")
asset_category = input("Asset Category: ")
location = input("Location: ")
purchased_from = input("Purchased From: ")
witness_1 = input("Witness 1: ")
witness_2 = input("Witness 2: ")
document_number = input("Document Number: ")
serial_number = input("Serial Number: ")
purchase_date = input("Purchase Date (YYYY-MM-DD): ")

purchase_cost = float(input("Purchase Cost: "))
useful_life = int(input("Useful Life (Years): "))

expiry_date = input("Expiry Date (YYYY-MM-DD): ")

current_value = float(input("Current Value: "))
market_value = float(input("Market Value: "))
salvage_value = float(input("Salvage Value: "))
replacement_cost = float(input("Replacement Cost: "))

yearly_reserve = float(input("Yearly Reserve: "))
monthly_reserve = float(input("Monthly Reserve: "))

insurance_expiry = input("Insurance Expiry: ")
warranty_expiry = input("Warranty Expiry: ")

conn = sqlite3.connect("afos.db")
cursor = conn.cursor()

cursor.execute("""
INSERT INTO assets VALUES (
NULL,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?
)
""",
(
asset_name,
asset_category,
location,
purchased_from,
witness_1,
witness_2,
document_number,
serial_number,
purchase_date,
purchase_cost,
useful_life,
expiry_date,
current_value,
market_value,
salvage_value,
replacement_cost,
yearly_reserve,
monthly_reserve,
insurance_expiry,
warranty_expiry
))

conn.commit()
conn.close()

print("✅ Asset Added Successfully")