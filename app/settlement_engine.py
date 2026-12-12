from app.currency_utils import to_paise


def balances_for(expenses, members):
    balances = {member: 0 for member in members}
    for expense in expenses:
        amount_paise = to_paise(expense["amount"])
        participants = expense["participants"] or list(members)
        if not participants:
            continue
        whole_rupees, remaining_paise = divmod(amount_paise, 100)
        base_rupees, rupee_remainder = divmod(whole_rupees, len(participants))
        base_paise = base_rupees * 100
        cent_base, cent_remainder = divmod(remaining_paise, len(participants))
        balances[expense["payer"]] += amount_paise
        for index, person in enumerate(participants):
            share_paise = base_paise
            share_paise += 100 if index < rupee_remainder else 0
            share_paise += cent_base
            share_paise += 1 if index < cent_remainder else 0
            balances[person] -= share_paise
    return balances


def settle(expenses, members):
    balances = balances_for(expenses, members)
    debtors = [(abs(balance), name) for name in members if (balance := balances[name]) < 0]
    creditors = [(balance, name) for name in members if (balance := balances[name]) > 0]
    transfers = []
    i = 0
    j = 0
    while i < len(debtors) and j < len(creditors):
        owed, debtor = debtors[i]
        due, creditor = creditors[j]
        paid = min(owed, due)
        rendered = f"{paid // 100}.{paid % 100:02d}"
        transfers.append({"from": debtor, "to": creditor, "amount": rendered})
        owed -= paid
        due -= paid
        debtors[i] = (owed, debtor)
        creditors[j] = (due, creditor)
        if owed <= 0:
            i += 1
        if due <= 0:
            j += 1
    return transfers
