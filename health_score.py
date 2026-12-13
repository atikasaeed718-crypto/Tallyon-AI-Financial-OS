import sqlite3

conn = sqlite3.connect("afos.db")

cursor = conn.cursor()

cursor.execute("""
SELECT SUM(amount)
FROM transactions
""")

total_activity = cursor.fetchone()[0]

if total_activity is None:
    total_activity = 0

score = 50

if total_activity > 100000:
    score += 10

if total_activity > 200000:
    score += 10

if total_activity > 500000:
    score += 10

if score > 100:
    score = 100

print("\n========== BUSINESS HEALTH ==========\n")

print(f"Health Score: {score}/100")

if score >= 80:
    print("Status: Excellent")

elif score >= 60:
    print("Status: Good")

elif score >= 40:
    print("Status: Average")

else:
    print("Status: Weak")

conn.close()