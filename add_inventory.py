import sqlite3

item = input("Item Name: ")

quantity = int(input("Quantity: "))

unit_cost = float(input("Unit Cost: "))

total = quantity * unit_cost

conn = sqlite3.connect("afos.db")

cursor = conn.cursor()

cursor.execute("""

INSERT INTO inventory
(item_name,quantity,unit_cost,total_value)

VALUES(?,?,?,?)

""",
(
item,
quantity,
unit_cost,
total
))

conn.commit()

conn.close()

print("✅ Inventory Added")