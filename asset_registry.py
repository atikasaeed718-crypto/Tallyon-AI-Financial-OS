import sqlite3

conn = sqlite3.connect("afos.db")

cursor = conn.cursor()

cursor.execute("""

CREATE TABLE IF NOT EXISTS assets (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    asset_name TEXT,

    asset_category TEXT,

    location TEXT,

    purchased_from TEXT,

    witness_1 TEXT,

    witness_2 TEXT,

    document_number TEXT,

    serial_number TEXT,

    purchase_date TEXT,

    purchase_cost REAL,

    useful_life INTEGER,

    expiry_date TEXT,

    current_value REAL,

    market_value REAL,

    salvage_value REAL,

    replacement_cost REAL,

    yearly_reserve REAL,

    monthly_reserve REAL,

    insurance_expiry TEXT,

    warranty_expiry TEXT

)

""")

conn.commit()

conn.close()

print("✅ AFOS Asset Registry V3 Ready")