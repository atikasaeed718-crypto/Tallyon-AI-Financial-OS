import sqlite3

conn = sqlite3.connect("afos.db")

cursor = conn.cursor()

cursor.execute("PRAGMA table_info(assets)")

columns = cursor.fetchall()

print("\n========== ASSET TABLE STRUCTURE ==========\n")

for column in columns:
    print(column)

conn.close()
