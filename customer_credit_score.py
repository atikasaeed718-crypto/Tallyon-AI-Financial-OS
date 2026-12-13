import sqlite3

conn = sqlite3.connect("afos.db")

cursor = conn.cursor()

cursor.execute("SELECT * FROM receivables")

customers = cursor.fetchall()

print("\n========== CUSTOMER CREDIT SCORES ==========\n")

for customer in customers:

    name = customer[1]

    invoice = customer[2]

    received = customer[3]

    balance = customer[4]

    paid_percentage = (received / invoice) * 100

    if paid_percentage >= 90:
        score = "A+"

    elif paid_percentage >= 75:
        score = "A"

    elif paid_percentage >= 50:
        score = "B"

    elif paid_percentage >= 25:
        score = "C"

    else:
        score = "D"

    print(f"{name}")
    print(f"Paid: {paid_percentage:.1f}%")
    print(f"Credit Score: {score}")
    print("-" * 40)

conn.close()