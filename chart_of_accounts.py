accounts = {

    "Assets": [
        "Cash",
        "Accounts Receivable",
        "Inventory",
        "Prepaid Insurance",
        "Furniture",
        "Equipment",
        "Machinery",
        "Building",
        "Land"
    ],

    "Liabilities": [
        "Accounts Payable",
        "Notes Payable",
        "Loan Payable"
    ],

    "Equity": [
        "Owner Capital",
        "Owner Drawings"
    ],

    "Revenue": [
        "Sales Revenue",
        "Service Revenue"
    ],

    "Expenses": [
        "Rent Expense",
        "Insurance Expense",
        "Salary Expense",
        "Utilities Expense",
        "Depreciation Expense"
    ]
}

for category, account_list in accounts.items():

    print(f"\n{category}")

    print("-" * 30)

    for account in account_list:

        print(account)