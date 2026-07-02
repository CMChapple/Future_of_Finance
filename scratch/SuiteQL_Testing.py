if __name__ == "__main__":
    # Run directly (e.g. `python HealthCheck.py`) rather than imported via GUI.py,
    # so src/ isn't already on sys.path — add it so the API_Clients./Reports./etc
    # package-qualified imports below can resolve.
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    sys.path.append(sys.path[0].rstrip("/scratch") + "/src")

from API_Clients.NetSuiteClient import query
from pandas import DataFrame

d1 = "TO_DATE('01-01-2026','DD-MM-YYYY')"
d2 = "TO_DATE('07-01-2026','DD-MM-YYYY')"


prompt = f"""SELECT t.type, t.trandate, t.tranid, tal.amount FROM transactionaccountingline tal INNER JOIN account a ON tal.account = a.id INNER JOIN transaction t ON tal.transaction = t.id WHERE a.accttype = 'Bank'  AND t.trandate <= TO_DATE('31/07/2026','DD/MM/YYYY') AND t.trandate >= TO_DATE('01/01/2026','DD/MM/YYYY') AND a.accountsearchdisplayname = '1020 Current account Subsidiary 1' ORDER BY t.trandate, tal.amount"""

output = query(prompt=prompt, limit=1000, page=1, getAll=False)



for entry in output:
    print(entry["type"], entry["trandate"], entry["tranid"], entry["amount"], sep=", ", end="\n")