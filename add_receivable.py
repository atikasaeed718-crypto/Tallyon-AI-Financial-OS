import sqlite3

customer = input("Customer Name: ")

invoice = float(input("Invoice Amount: "))

received = float(input("Amount Received: "))

balance = invoice - received

conn = sqlite3.connect("afos.db")

cursor = conn.cursor()

cursor.execute("""

INSERT INTO receivables
(customer_name,invoice_amount,amount_received,balance_due)

VALUES(?,?,?,?)

""",
(
customer,
invoice,
received,
balance
))

conn.commit()

conn.close()

print("✅ Receivable Added")