import sqlite3

conn = sqlite3.connect("afos.db")

cursor = conn.cursor()

cursor.execute("""

CREATE TABLE IF NOT EXISTS receivables (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    customer_name TEXT,

    invoice_amount REAL,

    amount_received REAL,

    balance_due REAL

)

""")

conn.commit()

conn.close()

print("✅ Accounts Receivable Ready")