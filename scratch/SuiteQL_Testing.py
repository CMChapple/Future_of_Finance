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


prompt = f"""SELECT accountsearchdisplayname, acctnumber, accttype FROM account WHERE UPPER(accountsearchdisplayname) LIKE '%TAX%' OR UPPER(accountsearchdisplayname) LIKE '%VAT%' ORDER BY accttype"""

output = query(prompt=prompt, limit=1000, page=0, getAll=False)



for entry in output:
    print(entry["accountsearchdisplayname"], sep=", ", end="\n")