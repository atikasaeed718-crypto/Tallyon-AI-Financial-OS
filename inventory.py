import sqlite3

conn = sqlite3.connect("afos.db")

cursor = conn.cursor()

cursor.execute("""

CREATE TABLE IF NOT EXISTS inventory (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    item_name TEXT,

    quantity INTEGER,

    unit_cost REAL,

    total_value REAL

)

""")

conn.commit()

conn.close()

print("✅ Inventory System Ready")