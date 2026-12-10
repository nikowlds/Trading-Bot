from risk.balance import Balans

def Enter(client) -> float:
    konta = client.all_accounts()['accounts']
    for acc in konta:
        print(f"\n=== Konto: {acc['accountName']} ===")

        balans = Balans.from_dict(acc["balance"])
    return balans.available
