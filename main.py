while True:

    print("\n==========================")
    print("AFOS - AI FINANCIAL OPERATING SYSTEM")
    print("==========================")

    print("1. Add Transaction")
    print("2. View Transactions")
    print("3. General Ledger")
    print("4. Trial Balance")
    print("5. Income Statement")
    print("6. Balance Sheet")
    print("7. Business Summary")
    print("8. Risk Analysis")
    print("9. Ask AFOS")
    print("10. Exit")

    choice = input("\nChoose Option: ")

    if choice == "1":

        exec(open("app.py").read())

    elif choice == "2":

        exec(open("view_transactions.py").read())

    elif choice == "3":

        exec(open("ledger.py").read())

    elif choice == "4":

        exec(open("trial_balance.py").read())

    elif choice == "5":

        exec(open("income_statement.py").read())

    elif choice == "6":

        exec(open("balance_sheet.py").read())

    elif choice == "7":

        exec(open("business_summary.py").read())

    elif choice == "8":

        exec(open("risk_analysis.py").read())

    elif choice == "9":

        exec(open("ask_afos.py").read())

    elif choice == "10":

        print("\nGoodbye Atika!")
        break

    else:

        print("\nInvalid Option")