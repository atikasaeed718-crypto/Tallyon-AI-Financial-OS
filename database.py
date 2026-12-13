import sqlite3

conn = sqlite3.connect("afos.db")

cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    description TEXT,
    debit_account TEXT,
    credit_account TEXT,
    amount REAL
)
""")

conn.commit()
conn.close()

print("Database Created Successfully!")