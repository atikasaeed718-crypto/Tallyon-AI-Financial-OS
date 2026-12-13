def classify_account(account):

    assets = [
        "Cash",
        "Accounts Receivable",
        "Inventory",
        "Prepaid Insurance",
        "Furniture",
        "Equipment",
        "Machinery",
        "Building",
        "Land"
    ]

    liabilities = [
        "Accounts Payable",
        "Notes Payable",
        "Loan Payable"
    ]

    equity = [
        "Owner Capital",
        "Owner Drawings"
    ]

    revenue = [
        "Sales Revenue",
        "Service Revenue"
    ]

    expenses = [
        "Rent Expense",
        "Insurance Expense",
        "Salary Expense",
        "Utilities Expense",
        "Depreciation Expense"
    ]

    if account in assets:
        return "Asset"

    elif account in liabilities:
        return "Liability"

    elif account in equity:
        return "Equity"

    elif account in revenue:
        return "Revenue"

    elif account in expenses:
        return "Expense"

    else:
        return "Unknown"