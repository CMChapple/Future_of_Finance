if __name__ == "__main__":
    # Run directly (e.g. `python CashFlowStatement.py`) rather than imported via
    # GUI.py, so src/ isn't already on sys.path — add it so the package-qualified
    # imports below can resolve.
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pandas import DataFrame
from numpy import nan
from API_Clients.ClaudeClient import ask
from Reports.PDF_Creator import buildPDF
from Styles import COLORS, currency, percentage
import QueryHandler as q



def sumActivityCategory():
    print("")

def operatingActivities(start_date, end_date, subsidiaries):
    
    # for subsidiary in subsidiaries:
    #     data = DataFrame(q.cashflow1b(start_date, end_date, subsidiaries[subsidiary][0])[0])

    index = []

    opAc = DataFrame()
    for subsidiary in subsidiaries.keys():
        data = q.cashflow1b(start_date, end_date, subsidiaries[subsidiary][0])

        df = DataFrame(data=data)
        # for item in df["accountsearchdisplayname"]:
        #     if item not in index:
        #         index += [item]
        # print(index)
        # df.set_index(index)
        df.set_index("accountsearchdisplayname", drop=True, inplace=True) 
        df["amount"] = df["amount"].map(currency)
        opAc[subsidiary] = df["amount"]

    opAc = opAc.replace(nan, "-")
    print(opAc)
    


    # print(data)



    # df = DataFrame(data=data)

    # print(df)



def main(start_date:list = ["1","1","2026"], 
         end_date:list = ["31","5","2026"],
         subsidiaries:list = ["Consolidated", "Subsidiary 1", "Subsidiary 2"]):
    start_date = f"{start_date[0]}/{start_date[1]}/{start_date[2]}"
    end_date = f"{end_date[0]}/{end_date[1]}/{end_date[2]}"

    subsidiary_IDs = q.getSubsidiary(subsidiaries)

    operatingActivities(start_date, end_date, subsidiary_IDs)

if __name__ == "__main__":
    main()